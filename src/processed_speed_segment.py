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
from itertools import cycle
from speed import process_speed_detrended,add_smoothed_speed_to_df
def processed_speed_segment(df, prominence_factor=1.0, speed_col='speed_smoothed'):
    """
    Extracts speed segments using peaks and valleys on the specified speed column.

    Generalized: Works for 'speed_smoothed' or 'speed_detrended' via speed_col param.
    Computes 'cum_time' from df's own 'delta_time' if missing (fixes global ref bug).

    Parameters:
    - df: DataFrame with speed_col, optional 'cum_time'/'delta_time'/'time_counter'.
    - prominence_factor: float for peak prominence scaling.
    - speed_col: str, column for speed data ('speed_smoothed' or 'speed_detrended').

    Returns:
    - df with 'segment_id' added.
    - segments: List of (min1, peak, min2) triplets.
    """
    # Compute cum_time if missing (fix: use df's delta_time, not global df_with_metrics)
    if 'cum_time' not in df.columns:
        if 'time_counter' in df.columns:
            time_vals = df['time_counter'].values
            if np.all(np.diff(time_vals) >= 0):
                df['cum_time'] = time_vals
                print("Using 'time_counter' as cum_time (monotonic).")
            else:
                raise ValueError("'time_counter' must be monotonically increasing.")
        elif 'delta_time' in df.columns:
            delta_time = df['delta_time'].values
            df['cum_time'] = np.cumsum(delta_time)
            print("Computed 'cum_time' from 'delta_time'.")
        else:
            raise ValueError("Need 'cum_time', 'time_counter', or 'delta_time' for time computations.")

    # Validate and extract speed
    if speed_col not in df.columns:
        raise ValueError(f"speed_col '{speed_col}' not in df columns.")
    speed_data = df[speed_col].values
    n = len(speed_data)
    prominence = prominence_factor * np.std(speed_data)

    # Find peaks
    peaks, _ = signal.find_peaks(speed_data, prominence=prominence)

    # Find valleys
    neg_speed = -speed_data
    valleys, _ = signal.find_peaks(neg_speed, prominence=prominence)

    # Sort
    valleys = sorted(valleys)
    peaks = sorted(peaks)

    # Extract triplets
    segments = []
    i, j = 0, 0
    while i < len(valleys) - 1 and j < len(peaks):
        min1 = valleys[i]
        while j < len(peaks) and peaks[j] <= min1:
            j += 1
        if j >= len(peaks):
            break
        peak = peaks[j]
        next_min_idx = i + 1
        while next_min_idx < len(valleys) and valleys[next_min_idx] < peak:
            next_min_idx += 1
        if next_min_idx < len(valleys):
            min2 = valleys[next_min_idx]
            segments.append((min1, peak, min2))
            i = next_min_idx
            j += 1
        else:
            break

    # Add segment_id
    df = df.copy()
    df['segment_id'] = -1
    for seg_id, (min1, peak, min2) in enumerate(segments, start=1):
        df.iloc[min1:min2+1, df.columns.get_loc('segment_id')] = seg_id

    # Generate table
    segment_info = []
    unique_segs = sorted(df['segment_id'].unique())
    for seg_id in unique_segs:
        if seg_id != -1:
            seg_mask = df['segment_id'] == seg_id
            start_idx = df[seg_mask].index.min()
            end_idx = df[seg_mask].index.max()
            start_time = df.loc[start_idx, 'cum_time']
            end_time = df.loc[end_idx, 'cum_time']
            duration = end_time - start_time
            segment_info.append({
                'ID': int(seg_id),
                'Start Index': int(start_idx),
                'End Index': int(end_idx),
                'Duration (s)': duration
            })

    table_df = pd.DataFrame(segment_info)
    print(len(table_df))
    return df, segments

