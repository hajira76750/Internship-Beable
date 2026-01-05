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

def plot_overlapping_speed_segments(df_raw, df_detrended, df_smooth_segments, df_detrended_segments, target_segments, zoom_start=0, zoom_end=75,
                                   title='Overlapping Raw, Smoothed, and Detrended Speed Segments with Target Backgrounds'):
    """
    Plots raw speed (full purple line), smoothed speed segments (black/red alternating),
    and detrended speed segments (color cycle) over target segment backgrounds (blue/red alternating spans).

    Time alignment: Raw and detrended use 'time_counter'; smoothed uses 'cum_time' (from delta_time).
    Target times converted using detrended 'time_counter' as reference.

    Parameters:
    - df_raw: DataFrame for raw speed (e.g., df_with_metrics) with 'speed' and 'time_counter'.
    - df_detrended: DataFrame for detrended speed reference (full line if desired; provides time_counter for targets).
    - df_smooth_segments: DataFrame with smoothed speed segments ('speed_smoothed', 'segment_id', time col).
    - df_detrended_segments: DataFrame with detrended speed segments ('speed_detrended', 'segment_id', time col).
    - target_segments: DataFrame or list of dicts with 'segment_id', 'start_idx', 'end_idx', 'subtype'.
    - zoom_start, zoom_end: Time range for x-axis.
    - title: Custom plot title.
    """
    # Prepare raw speed (full line)
    if 'time_counter' not in df_raw.columns or 'speed' not in df_raw.columns:
        print("Error: df_raw missing 'time_counter' or 'speed'.")
        return
    time_raw = df_raw['time_counter'].values
    speed_raw = df_raw['speed'].values

    # Prepare detrended reference time (for targets and optional full line)
    if 'time_counter' not in df_detrended.columns:
        print("Error: df_detrended missing 'time_counter'.")
        return
    time_detrended_ref = df_detrended['time_counter'].values

    # For smoothed segments time col
    time_col_smoothed = 'cum_time' if 'cum_time' in df_smooth_segments.columns else 'time_counter'
    if time_col_smoothed not in df_smooth_segments.columns:
        print(f"Error: df_smooth_segments missing '{time_col_smoothed}'.")
        return

    # For detrended segments time col (assume time_counter)
    time_col_detrended = 'time_counter'
    if time_col_detrended not in df_detrended_segments.columns:
        print(f"Error: df_detrended_segments missing '{time_col_detrended}'.")
        return

    # Check speed columns
    if 'speed_smoothed' not in df_smooth_segments.columns:
        print("Error: df_smooth_segments missing 'speed_smoothed'.")
        return
    if 'speed_detrended' not in df_detrended_segments.columns:
        print("Error: df_detrended_segments missing 'speed_detrended'.")
        return

    # Prepare target_segments
    if isinstance(target_segments, pd.DataFrame):
        if target_segments.empty:
            print("Error: Target segments DataFrame is empty.")
            return
        # Map columns if using speed segment table format
        if 'Start Index' in target_segments.columns:
            target_segments = target_segments.rename(columns={
                'ID': 'segment_id',
                'Start Index': 'start_idx',
                'End Index': 'end_idx'
            })
        # Create subtype from direction + phase if both columns exist
        if 'direction' in target_segments.columns and 'Phase' in target_segments.columns:
            target_segments['subtype'] = target_segments['direction'] + target_segments['Phase']
        else:
            target_segments['subtype'] = 'unknown'
        required_cols = ['segment_id', 'start_idx', 'end_idx', 'subtype']
        missing_cols = [col for col in required_cols if col not in target_segments.columns]
        if missing_cols:
            print(f"Error: Missing columns in target_segments: {missing_cols}.")
            return
        target_segments_list = target_segments.to_dict('records')
    else:
        target_segments_list = target_segments

    if not target_segments_list:
        print("Error: No target segments provided.")
        return

    # Convert target indices to times using detrended reference
    visible_target_segments = []
    for target in target_segments_list:
        start_idx = target.get('start_idx')
        end_idx = target.get('end_idx')
        if start_idx is None or end_idx is None or start_idx >= end_idx:
            continue
        if start_idx < len(time_detrended_ref) and end_idx <= len(time_detrended_ref):
            start_time = time_detrended_ref[start_idx]
            end_time = time_detrended_ref[end_idx]
            if start_time <= zoom_end and end_time >= zoom_start:
                target['start_time'] = start_time
                target['end_time'] = end_time
                visible_target_segments.append(target)

    # Get visible smoothed segments
    all_smoothed_segs = sorted([seg for seg in df_smooth_segments['segment_id'].unique() if seg != -1])
    visible_smoothed_segs = []
    for seg in all_smoothed_segs:
        mask = df_smooth_segments['segment_id'] == seg
        if mask.any():
            seg_time_min = df_smooth_segments.loc[mask, time_col_smoothed].min()
            seg_time_max = df_smooth_segments.loc[mask, time_col_smoothed].max()
            if seg_time_min <= zoom_end and seg_time_max >= zoom_start:
                visible_smoothed_segs.append(seg)

    # Get visible detrended segments
    all_detrended_segs = sorted([seg for seg in df_detrended_segments['segment_id'].unique() if seg != -1])
    visible_detrended_segs = []
    for seg in all_detrended_segs:
        mask = df_detrended_segments['segment_id'] == seg
        if mask.any():
            seg_time_min = df_detrended_segments.loc[mask, time_col_detrended].min()
            seg_time_max = df_detrended_segments.loc[mask, time_col_detrended].max()
            if seg_time_min <= zoom_end and seg_time_max >= zoom_start:
                visible_detrended_segs.append(seg)

    if not visible_target_segments and not visible_smoothed_segs and not visible_detrended_segs:
        print("No visible segments in the zoom range.")
        return

    # Create figure
    fig = go.Figure()

    # 0. Add vrects for visible target segments (blue/red alternating backgrounds)
    colors_target = ['#1f77b4', '#d62728'] # Blue, red
    for i, target in enumerate(visible_target_segments):
        start_time = target['start_time']
        end_time = target['end_time']
        seg_type = target.get('subtype', 'unknown')
        seg_id = target.get('segment_id', 'unknown')

        fig.add_vrect(
            x0=start_time,
            x1=end_time,
            fillcolor=colors_target[i % len(colors_target)],
            opacity=0.2,
            layer='below',
            line_width=0,
            annotation_text=f"T{seg_id} ({seg_type})",
            annotation_position="top left"
        )

        # Invisible hover trace for target (fixed template for line points)
        fig.add_trace(go.Scatter(
            x=[start_time, end_time],
            y=[0, 0],
            mode='lines',
            line=dict(color='rgba(0,0,0,0)'),
            #hovertemplate=f"Target {seg_id}<br>Start: {{x:.2f}}s<br>End: {{x:.2f}}s<br>Type: {seg_type}<extra></extra>",
            showlegend=False,
            hoverinfo='skip' # Avoid double-hover on endpoints
        ))

    # 1. Plot full raw speed as purple line
    fig.add_trace(go.Scatter(
        x=time_raw,
        y=speed_raw,
        mode='lines',
        line=dict(color='purple', width=1.5),
        name='Raw Speed (Full)',
        opacity=0.3,
        #hovertemplate="<b>Raw Speed</b><br>Time: {{x:.2f}}s<br>Speed: {{y:.2f}}<extra></extra>"
    ))

    # 2. Plot visible smoothed segments (black/red alternating, width=2)
    colors_smoothed = ['black', 'red']
    smoothed_color_cycle = cycle(colors_smoothed)
    for i, seg in enumerate(visible_smoothed_segs):
        mask = df_smooth_segments['segment_id'] == seg
        seg_time = df_smooth_segments.loc[mask, time_col_smoothed].values
        seg_speed = df_smooth_segments.loc[mask, 'speed_smoothed'].values
        color = next(smoothed_color_cycle)

        fig.add_trace(go.Scatter(
            x=seg_time,
            y=seg_speed,
            mode='lines',
            line=dict(color=color, width=2),
            name=f'Smoothed Segment {seg}',
            showlegend=True,
            #hovertemplate="<b>Smoothed Segment {}</b><br>Time: {{x:.2f}}s<br>Speed: {{y:.2f}}<extra></extra>".format(seg)
        ))

    # 3. Plot visible detrended segments (color cycle, width=1)
    detrended_color_cycle = cycle(px.colors.qualitative.Plotly)
    for i, seg in enumerate(visible_detrended_segs):
        mask = df_detrended_segments['segment_id'] == seg
        seg_time = df_detrended_segments.loc[mask, time_col_detrended].values
        seg_speed = df_detrended_segments.loc[mask, 'speed_detrended'].values
        color = next(detrended_color_cycle)

        fig.add_trace(go.Scatter(
            x=seg_time,
            y=seg_speed,
            mode='lines',
            line=dict(color=color, width=1.5),
            name=f'Detrended Segment {seg}',
            showlegend=True,
            #hovertemplate="<b>Detrended Segment {}</b><br>Time: {{x:.2f}}s<br>Speed: {{y:.2f}}<extra></extra>".format(seg)
        ))

    # Update layout
    fig.update_layout(
        title=title,
        xaxis_title='Cumulative Time (s)',
        yaxis_title='Speed',
        xaxis=dict(range=[zoom_start, zoom_end]),
        height=500,
        width=1200,
        margin=dict(l=60, r=60, t=80, b=60),
        #hovermode='x unified',
        legend=dict(
            x=1.02,
            y=0.5,
            xanchor='left',
            yanchor='middle'
        )
    )

    fig.show()
# Usage example (integrated into pipeline)
#plot_overlapping_speed_segments(df_with_metrics, df_detrended_speed, df_smooth_speed_segments, df_detrended_speed_segments, segments_df, zoom_start=0, zoom_end=75)

