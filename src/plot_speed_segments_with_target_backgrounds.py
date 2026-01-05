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
from target_segments import target_segments
# Generalized speed segments vs time plot
def plot_speed_segments_with_target_backgrounds(df_segmented, target_segments, speed_col='speed_detrended', time_source='time_counter', zoom_start=1, zoom_end=5, title=None):
    """
    Generalized plotting of speed segments (detrended or smoothed) over target segments.

    Parameters:
    - df_segmented: DataFrame with segmented data, including 'segment_id', 'cum_time' or time_source column, and speed_col.
    - target_segments: List of dicts or DataFrame with target segment info.
    - speed_col: Column name for the speed data to plot (e.g., 'speed_detrended' or 'speed_smoothed').
    - time_source: Source for cumulative time ('time_counter' or 'delta_time'). Defaults to 'time_counter'.
    - zoom_start, zoom_end: Time range for zoom.
    - title: Optional custom title; if None, auto-generated based on speed_col.
    """
    if title is None:
        speed_type = 'Detrended' if 'detrended' in speed_col.lower() else 'Smoothed'
        title = f'{speed_type} Speed with Target Backgrounds'

    # Compute cum_time if missing
    if 'cum_time' not in df_segmented.columns:
        if time_source == 'time_counter':
            if 'time_counter' not in df_segmented.columns:
                print(f"Error: 'time_counter' column missing for time_source='{time_source}'.")
                return
            df_segmented['cum_time'] = df_segmented['time_counter']
        elif time_source == 'delta_time':
            if 'delta_time' not in df_segmented.columns:
                print(f"Error: 'delta_time' column missing for time_source='{time_source}'.")
                return
            df_segmented['cum_time'] = df_segmented['delta_time'].cumsum()
        else:
            print(f"Error: Unsupported time_source='{time_source}'. Use 'time_counter' or 'delta_time'.")
            return
    # Prepare target_segments
    if isinstance(target_segments, pd.DataFrame):
        if target_segments.empty:
            print("Error: Target segments DataFrame is empty.")
            return
        # Map columns to required format if using our table_df structure
        if 'Start Index' in target_segments.columns:
            target_segments = target_segments.rename(columns={
                'ID': 'segment_id',
                'Start Index': 'start_idx',
                'End Index': 'end_idx'
            })

        # Create subtype from direction + phase if both columns exist
        if 'direction' in target_segments.columns and 'Phase' in target_segments.columns:
            #target_segments['subtype'] = target_segments['direction'] + target_segments['phase']
            target_segments['subtype'] = (
            target_segments['direction'].fillna('').astype(str) + 
            target_segments['Phase'].fillna('').astype(str)
        )

        else:
            target_segments['subtype'] = 'unknown'
        required_cols = ['segment_id', 'start_idx', 'end_idx', 'subtype']
        if any(col not in target_segments.columns for col in required_cols):
            missing_cols = [col for col in required_cols if col not in target_segments.columns]
            print(f"Error: Missing columns after mapping: {missing_cols}.")
            return
        target_segments = target_segments.to_dict('records')
    if not target_segments:
        print("Error: No target segments provided.")
        return
    # Check if speed_col exists
    if speed_col not in df_segmented.columns:
        print(f"Error: Speed column '{speed_col}' not found in DataFrame.")
        return
    # Get all velocity segments
    all_velocity_segments = sorted([seg for seg in df_segmented['segment_id'].unique() if seg != -1])
    # Velocity segments data within zoom range
    visible_velocity_segments = []
    for seg in all_velocity_segments:
        mask = df_segmented['segment_id'] == seg
        seg_time = df_segmented.loc[mask, 'cum_time']
        if not seg_time.empty and seg_time.min() <= zoom_end and seg_time.max() >= zoom_start:
            visible_velocity_segments.append(seg)
    # Target segments data within zoom range
    visible_target_segments = []
    for target in target_segments:
        start_idx = target.get('start_idx')
        end_idx = target.get('end_idx')
        if start_idx is None or end_idx is None or start_idx >= end_idx:
            continue
        # Convert indices to time
        start_time = df_segmented.iloc[start_idx]['cum_time']
        end_time = df_segmented.iloc[end_idx]['cum_time']
        if start_time <= zoom_end and end_time >= zoom_start:
            target['start_time'] = start_time # Add for vrect
            target['end_time'] = end_time
            visible_target_segments.append(target)
    if not visible_velocity_segments and not visible_target_segments:
        print("No visible segments in the zoom range.")
        return
    # Create figure
    fig = go.Figure()
    # Add vrects for visible target segments (background spans)
    colors_target = ['#1f77b4', '#d62728'] # alternating
    for i, target in enumerate(visible_target_segments):
        start_time = target['start_time']
        end_time = target['end_time']
        seg_type = target.get('subtype', 'unknown')
        seg_id = target.get('segment_id', 'unknown')

        # Add vrect
        fig.add_vrect(
            x0=start_time,
            x1=end_time,
            fillcolor=colors_target[i % 2],
            opacity=0.2,
            layer='below',
            line_width=0,
            annotation_text=f"T{seg_id} ({seg_type})",
            annotation_position="top left"
        )

        # Add invisible hover trace for target
        fig.add_trace(go.Scatter(
            x=[start_time, end_time],
            y=[0, 0],
            mode='lines',
            line=dict(color='rgba(0,0,0,0)'),
            hovertemplate=f"Target {seg_id}<br>Start: {start_time:.2f}s<br>End: {end_time:.2f}s<br>Type: {seg_type}<extra></extra>",
            showlegend=False
        ))
    # Colors for visible velocity segments
    velocity_color_cycle = cycle(px.colors.qualitative.Set1)
    velocity_colors = [next(velocity_color_cycle) for _ in range(len(visible_velocity_segments))]
    # Derive labels based on speed_col
    speed_label = 'Detrended Speed' if 'detrended' in speed_col.lower() else 'Smoothed Speed'
    trace_name_prefix = 'Detrended Speed Segment' if 'detrended' in speed_col.lower() else 'Smoothed Velocity Segment'
    hover_y_label = f'{speed_label}: %{{y:.2f}}'
    # Plot visible velocity segments (lines + fill) using the specified speed_col
    for i, seg in enumerate(visible_velocity_segments):
        mask = df_segmented['segment_id'] == seg
        seg_time = df_segmented.loc[mask, 'cum_time']
        seg_speed = df_segmented.loc[mask, speed_col] # Use specified speed column
        color = velocity_colors[i]

        # Line trace (no fill)
        fig.add_trace(go.Scatter(
            x=list(seg_time) + [seg_time.iloc[-1]],
            y=list(seg_speed) + [0],
            mode='lines',
            line=dict(color=color, width=2),
            name=f'{trace_name_prefix} {seg}',
            showlegend=True,
            hovertemplate=f"<b>Segment {seg}</b><br>Time: %{{x:.2f}}s<br><b>{hover_y_label}</b><extra></extra>",
            fill=None # No fill here
        ))

    # Update layout
    fig.update_layout(
        title=title,
        xaxis_title='Cumulative Time (s)',
        yaxis_title=speed_label,
        xaxis=dict(range=[zoom_start, zoom_end]),
        height=500,
        width=1200,
        margin=dict(l=60, r=60, t=80, b=60),
        hovermode='x unified',
        legend=dict(
            x=1.02,
            y=0.5,
            xanchor='left',
            yanchor='middle'
        )
    )
    fig.show()
# Usage examples:
# For detrended
#plot_speed_segments_with_target_backgrounds(df_detrended_speed_segments, segments_df, speed_col='speed_detrended', time_source='time_counter', zoom_start=0, zoom_end=75)
# For smoothed (using delta_time cumsum)
#plot_speed_segments_with_target_backgrounds(df_smooth_speed_segments, segments_df, speed_col='speed_smoothed', time_source='delta_time', zoom_start=0, zoom_end=75)

