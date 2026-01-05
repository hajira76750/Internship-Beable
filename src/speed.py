#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from matplotlib import cm, pyplot as plt
import scipy.signal as signal
from scipy.signal import savgol_filter, find_peaks, peak_widths
from typing import Dict, List, Optional, Any
from calculate_metrics import calculate_metrics

def process_speed_detrended(df,window_size=1.0):
    """
    Process the DataFrame to extract time_counter and speed up to time_counter <= 75,
    compute smoothed speed, rolling baseline, detrended speed, and detect peaks.
    Creates and returns a DataFrame with all processed values.

    Parameters:
    df (pd.DataFrame): Input DataFrame with 'time_counter' and 'speed' columns.

    Returns:
    pd.DataFrame: df_detrended_speed with columns: time_counter, speed_raw, speed_smoothed, speed_rolling, speed_detrended, is_peak
    """
    # Filter data up to time_counter <= 75
    mask = df['time_counter'] <= 75
    time_series = df.loc[mask, 'time_counter'].to_numpy()
    speed_series = df.loc[mask, 'speed'].to_numpy()

    # 1) Smooth: Savitzky-Golay filter
    window_length = 11 if len(speed_series) > 11 else 5
    smoothed = savgol_filter(speed_series, window_length=window_length, polyorder=2)

    # 2) Baseline removal using rolling median
    roll = pd.Series(smoothed).rolling(window=window_size, center=True, min_periods=1).median().to_numpy()
    detrended = smoothed - roll

    # 3) Adaptive thresholds for peak detection
    noise_std = np.std(detrended)
    noise_mean = np.mean(detrended)
    k = 1.0
    height_adaptive = noise_mean + k * noise_std

    # Expected parameters for peak separation and width
    expected_sigma_samples = 5
    min_distance = int(expected_sigma_samples * 1.5)
    prom = noise_std * 0.8

    # 4) Find initial peaks
    peaks, props = find_peaks(
        detrended,
        height=height_adaptive,
        distance=min_distance,
        prominence=prom,
        width=3
    )

    # 5) Compute widths at half-prominence and filter peaks
    results_half = peak_widths(detrended, peaks, rel_height=0.5)
    widths = results_half[0]
    min_width = expected_sigma_samples * 0.8
    max_width = expected_sigma_samples * 8
    valid = (widths >= min_width) & (widths <= max_width)
    peaks = peaks[valid]

    # Create DataFrame with all output values
    df_detrended_speed = pd.DataFrame({
        'time_counter': time_series,
        'speed_raw': speed_series,
        'speed_smoothed': smoothed,
        'speed_rolling': roll,
        'speed_detrended': detrended
    })
    df_detrended_speed['is_peak'] = 0
    df_detrended_speed.loc[peaks, 'is_peak'] = 1

    return df_detrended_speed

# Call the function
#df_detrended_speed = process_speed_detrended(df_with_metrics,window_size=40)



def add_smoothed_speed_to_df(df,prominence_factor=0.3, window_size=0):   #smooth_speed function

    if 'time_counter' in df.columns:
        time_vals = df['time_counter'].values
        if np.all(np.diff(time_vals) >= 0):
            cum_time = time_vals
            df['cum_time'] = cum_time  # Ensure column is set
            print("Using 'time_counter' as cumulative time (monotonic).")
        else:
            raise ValueError("'time_counter' must be monotonically increasing.")
    elif 'cum_time' in df.columns:
        cum_time = df['cum_time'].values
        if not np.all(np.diff(cum_time) >= 0):
            raise ValueError("'cum_time' must be monotonically increasing.")
    else:
        if 'delta_time' not in df.columns:
            raise ValueError("DataFrame must have 'delta_time', 'cum_time', or 'time_counter' column.")
        # Compute cum_time, but fix non-positive deltas
        delta_time = df['delta_time'].values
        df['cum_time'] = np.cumsum(delta_time)
        cum_time = df['cum_time'].values
        print("Computed 'cum_time' from 'delta_time' with fixes for monotonicity.")

    speed = df['speed'].values # Or adjust column name if different, e.g., 'Speed'
    # Ensure cum_time is monotonically increasing (post-fix check)
    if not np.all(np.diff(cum_time) >= 0):
        raise ValueError("Computed cum_time is still not monotonically increasing after fixes.")
    # Apply Moving Average (Rolling Mean) on raw speed
    speed_smoothed = pd.Series(speed).rolling(window=window_size, center=True, min_periods=1).mean().values

    # Add smoothed speed to the DataFrame
    df['speed_smoothed'] = speed_smoothed
    print(f"Added 'speed_smoothed' column to DataFrame (window_size={window_size}).")


    return df

# Usage example 
#df_smooth_speed = add_smoothed_speed_to_df(df_with_metrics, window_size=70)

