#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import numpy as np
import re
#from collections import Counter,defaultdict
from direction_categories import DIRECTION_CATEGORIES
current_filename = None
def directional_summary_metrics(df_with_metrics, start=None, end=None):
    """
    Compute directional summary metrics (totals, averages, variances, std devs) for a DataFrame slice or entire DataFrame.
    Assumes input has columns from calculate_metrics (displacement, duration, speed, etc., direction).
    Parameters:
    - df_with_metrics: DataFrame with required columns.
    - start, end: Optional indices to slice the DataFrame.  
    Returns:
    - pd.DataFrame with directions as rows and metrics as columns (e.g., movement_count, total_distance, avg_speed, etc.).
    """

    #extract level and trial from filename 
    file = current_filename
    #file = file.replace("\\", "/")  
    if file:
        match = re.search(r'Level_(\d+)_(\d+)', file)
        if match:
            level = match.group(1)
            trial = match.group(2)
        else:
            level = 'Unknown'
            trial = 'Unknown'
            print(f"Warning: No 'Level_X_Y' pattern found in filename '{file}'.")
    else:
        level = 'Unknown'
        trial = 'Unknown'
        print("Warning: No filename set (use directional_summary_metrics.current_filename = 'your_file.csv' in main script).")

    
    if start is not None and end is not None:
        df_slice = df_with_metrics.iloc[start:end].copy()
    else:
        df_slice = df_with_metrics.copy()

    date_value = df_slice['modified_date'].iloc[0]
    total_movement_count = {direction: 0 for direction in DIRECTION_CATEGORIES}
    dist_direction_list = {direction: 0 for direction in DIRECTION_CATEGORIES}
    dur_direction_list = {direction: 0 for direction in DIRECTION_CATEGORIES}
    avg_speed_direction = {direction: 0 for direction in DIRECTION_CATEGORIES}
    avg_acceleration_direction = {direction: 0 for direction in DIRECTION_CATEGORIES}
    avg_jerk_direction = {direction: 0 for direction in DIRECTION_CATEGORIES}

    # define metrics 
    metrics = ['displacement', 'duration', 'speed', 'acceleration', 'jerk']

    # Inline initialization without nested function
    var_direction = {metric: {direction: 0 for direction in DIRECTION_CATEGORIES} for metric in metrics}
    std_direction = {metric: {direction: 0 for direction in DIRECTION_CATEGORIES} for metric in metrics}

    # Convert the movement count to a dictionary with the same keys as other dictionaries
    count_dict = df_slice['direction'].value_counts().to_dict() #old
    
    for direction in DIRECTION_CATEGORIES:
        direction_df = df_slice[df_slice['direction'] == direction] #old
        
        # Calculate directional displacement for each direction
        dist_direction_list[direction] = direction_df['displacement'].sum()

        # Calculate directional duration for each direction
        dur_direction_list[direction] = direction_df['duration'].sum()
        
        # Calculate average metrics for each direction
        avg_speed_direction[direction] = direction_df['speed'].mean() if not direction_df.empty else 0
        avg_acceleration_direction[direction] = direction_df['acceleration'].mean() if not direction_df.empty else 0
        avg_jerk_direction[direction] = direction_df['jerk'].mean() if not direction_df.empty else 0
        total_movement_count[direction] = count_dict.get(direction, 0) #old
        
    
        
        # Calculate variance and std for each metric per direction (excluding movement count)
        var_direction['displacement'][direction] = direction_df['displacement'].var() if not direction_df.empty else 0
        var_direction['duration'][direction] = direction_df['duration'].var() if not direction_df.empty else 0
        var_direction['speed'][direction] = direction_df['speed'].var() if not direction_df.empty else 0
        var_direction['acceleration'][direction] = direction_df['acceleration'].var() if not direction_df.empty else 0
        var_direction['jerk'][direction] = direction_df['jerk'].var() if not direction_df.empty else 0
        
        std_direction['displacement'][direction] = direction_df['displacement'].std() if not direction_df.empty else 0
        std_direction['duration'][direction] = direction_df['duration'].std() if not direction_df.empty else 0
        std_direction['speed'][direction] = direction_df['speed'].std() if not direction_df.empty else 0
        std_direction['acceleration'][direction] = direction_df['acceleration'].std() if not direction_df.empty else 0
        std_direction['jerk'][direction] = direction_df['jerk'].std() if not direction_df.empty else 0
    
    # Flatten into a summary DataFrame for easy tabular output
    summary_data = []
    for direction in DIRECTION_CATEGORIES:
        row = {
            'level': level,
            'trial': trial,
            'date': date_value,
            'direction': direction,
            'movement_count': total_movement_count[direction], #old 
            'total_distance': dist_direction_list[direction],
            'var_distance': var_direction['displacement'][direction],
            'std_distance': std_direction['displacement'][direction],
            'total_duration': dur_direction_list[direction],
            'var_duration': var_direction['duration'][direction],
            'std_duration': std_direction['duration'][direction],
            'avg_speed': avg_speed_direction[direction],
            'var_speed': var_direction['speed'][direction],
            'std_speed': std_direction['speed'][direction],
            'avg_acceleration': avg_acceleration_direction[direction],
            'var_acceleration': var_direction['acceleration'][direction],
            'std_acceleration': std_direction['acceleration'][direction],
            'avg_jerk': avg_jerk_direction[direction],
            'var_jerk': var_direction['jerk'][direction],
            'std_jerk': std_direction['jerk'][direction]
        }
        summary_data.append(row)
        
    return pd.DataFrame(summary_data)

#summary_table = directional_summary_metrics(df_with_metrics)  # Processes entire df_with_metrics