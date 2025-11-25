#!/usr/bin/env python
# coding: utf-8

# In[1]:


import pandas as pd
import numpy as np

def calculate_metrics(df, start=None, end=None):
    """
    Calculate core kinematic metrics (displacement, duration, speed, acceleration, jerk)
    and direction for a DataFrame slice or the entire DataFrame.
    
    Parameters:
    - df: DataFrame with 'x', 'y', 'delta_time' columns.
    - start, end: Optional indices to slice the DataFrame.
    
    Returns:
    - Sliced or full DataFrame with added columns: dx, dy, displacement, duration, vx, vy, speed,
      ax, ay, acceleration, jx, jy, jerk, angle, direction.
    """
    if start is not None and end is not None:
        df_slice = df.iloc[start:end].copy()
    else:
        df_slice = df.copy()
    
    # Calculate Displacement
    df_slice['dx'] = df_slice['x'].diff().fillna(0)
    df_slice['dy'] = df_slice['y'].diff().fillna(0)
    df_slice['displacement'] = np.sqrt(df_slice['dx']**2 + df_slice['dy']**2).fillna(0)

    # Calculate Duration
    df_slice['duration'] = df_slice['delta_time']
    
    # Calculate Velocity components
    df_slice['vx'] = df_slice['dx'] / df_slice['delta_time']
    df_slice['vy'] = df_slice['dy'] / df_slice['delta_time']
    df_slice['speed'] = np.sqrt(df_slice['vx']**2 + df_slice['vy']**2).fillna(0)

    # Calculate Acceleration
    df_slice['ax'] = df_slice['vx'].diff().fillna(0) / df_slice['delta_time']
    df_slice['ay'] = df_slice['vy'].diff().fillna(0) / df_slice['delta_time']
    df_slice['acceleration'] = np.sqrt(df_slice['ax']**2 + df_slice['ay']**2).fillna(0)
    
    # Calculate Jerk
    df_slice['jx'] = df_slice['ax'].diff().fillna(0) / df_slice['delta_time']
    df_slice['jy'] = df_slice['ay'].diff().fillna(0) / df_slice['delta_time']
    df_slice['jerk'] = np.sqrt(df_slice['jx']**2 + df_slice['jy']**2).fillna(0)
    
    # Calculate angle for all rows
    df_slice['angle'] = np.degrees(np.arctan2(df_slice['dy'], df_slice['dx']))
    
    # Fix negative angles
    df_slice['angle'] = df_slice['angle'].apply(lambda x: x + 360 if x < 0 else x)

    
    # Initialize direction column
    df_slice['direction'] = 'no movement'
    mask_no_movement = df_slice['displacement'] < 1e-6
    df_slice.loc[mask_no_movement, 'direction'] = 'no movement' # old
    
    
    # For rows with movement, determine direction based on angle
    mask_right = ((df_slice['angle'] >= 337.5) | (df_slice['angle'] < 22.5)) & (~mask_no_movement)
    mask_oblique_up_right = ((df_slice['angle'] >= 22.5) & (df_slice['angle'] < 67.5)) & (~mask_no_movement)
    mask_upward = ((df_slice['angle'] >= 67.5) & (df_slice['angle'] < 112.5)) & (~mask_no_movement)
    mask_oblique_up_left = ((df_slice['angle'] >= 112.5) & (df_slice['angle'] < 157.5)) & (~mask_no_movement)
    mask_left = ((df_slice['angle'] >= 157.5) & (df_slice['angle'] < 202.5)) & (~mask_no_movement)
    mask_oblique_down_left = ((df_slice['angle'] >= 202.5) & (df_slice['angle'] < 247.5)) & (~mask_no_movement)
    mask_downward = ((df_slice['angle'] >= 247.5) & (df_slice['angle'] < 292.5)) & (~mask_no_movement)
    mask_oblique_down_right = ((df_slice['angle'] >= 292.5) & (df_slice['angle'] < 337.5)) & (~mask_no_movement)

    # Update rows with direction info
    df_slice.loc[mask_right, 'direction'] = 'Right'
    df_slice.loc[mask_oblique_up_right, 'direction'] = 'Forward-Right'
    df_slice.loc[mask_upward, 'direction'] = 'Forward'
    df_slice.loc[mask_oblique_up_left, 'direction'] = 'Forward-Left'
    df_slice.loc[mask_left, 'direction'] = 'Left'
    df_slice.loc[mask_oblique_down_left, 'direction'] ='Backward-Left'
    df_slice.loc[mask_downward, 'direction'] = 'Backward'
    df_slice.loc[mask_oblique_down_right, 'direction'] = 'Backward-Right'

  
    return df_slice, mask_no_movement
# Example usage
#df_with_metrics,  mask_no_movement= calculate_metrics(df)
#display(df_with_metrics.head(20))

