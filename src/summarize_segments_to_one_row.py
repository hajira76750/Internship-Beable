#!/usr/bin/env python
# coding: utf-8
import pandas as pd
import numpy as np
from target_segments import target_segments
'''def summarize_segments_to_one_row(all_segments_summary, segments_df):
    """
    Summarizes the concatenated segment summaries (with multiple rows per segment for directions)
    into a single-row-per-segment DataFrame.
    
    Aggregations:
    - Totals (e.g., total_movement_count, total_distance, total_duration): Sum across directions.
    - Averages (e.g., avg_speed, avg_acceleration, avg_jerk): Simple mean across directions.
    - Variances and std devs (e.g., var_distance, std_distance): Simple mean across directions.
    
    Parameters:
    - all_segments_summary: Concatenated DataFrame from analyze_target_segments (with 'segment_id', 'subtype', 'direction', metrics...).
    
    Returns:
    - pd.DataFrame with one row per segment, aggregated metrics as columns.
    """
    if isinstance(all_segments_summary, list):
        all_segments_summary = pd.concat(all_segments_summary, ignore_index=True)
    elif not isinstance(all_segments_summary, pd.DataFrame):
        raise ValueError("Input must be a pandas DataFrame or a list of DataFrames.")
        
    # Group by agg on all_segments_summary
    summary_agg = all_segments_summary.groupby(['segment_id', 'subtype']).agg({
        # Totals count
        'movement_count': 'sum',
        # distance 
        'total_distance': 'sum',
        'var_distance': 'mean',
        'std_distance': 'mean',
        #duration
        'total_duration': 'sum',
        'var_duration': 'mean',
        'std_duration': 'mean',
        
        # speed
        'avg_speed': 'mean',
        'var_speed': 'mean',
        'std_speed': 'mean',
        #acceleration
        'avg_acceleration': 'mean',
         'var_acceleration': 'mean',
        'std_acceleration': 'mean',
        #jerk
        'avg_jerk': 'mean',
        'var_jerk': 'mean',
        'std_jerk': 'mean'
    }).round(3)  # Round to 3
    
    # Flatten multi-index columns if any
    if isinstance(summary_agg.columns, pd.MultiIndex):
        summary_agg.columns = summary_agg.columns.droplevel(0)
     # Reset index to make segment_id and subtype columns
    summary_agg.reset_index(inplace=True)

    merge_keys = ['segment_id']
    # Ensure segments_df is unique per segment_id (drop duplicates if any)
    segments_unique = segments_df[merge_keys + ['direction', 'Phase']].drop_duplicates(subset=merge_keys)
    summary_agg = summary_agg.merge(
        segments_unique,
        on=merge_keys,
        how='left'
    )

    return summary_agg'''
    
def summarize_segments_to_one_row(all_segments_summary, segments_df):
    if isinstance(all_segments_summary, list):
        all_segments_summary = pd.concat(all_segments_summary, ignore_index=True)
    elif not isinstance(all_segments_summary, pd.DataFrame):
        raise ValueError("Input must be a pandas DataFrame or a list of DataFrames.")

    summary_agg = all_segments_summary.groupby(['segment_id', 'subtype']).agg(
        movement_count=('movement_count', 'sum'),

        total_distance=('total_distance', 'sum'),
        var_distance=('total_distance', lambda x: x.var(ddof=0)),
        std_distance=('total_distance', lambda x: x.std(ddof=0)),

        total_duration=('total_duration', 'sum'),
        var_duration=('total_duration', lambda x: x.var(ddof=0)),
        std_duration=('total_duration', lambda x: x.std(ddof=0)),

        avg_speed=('avg_speed', 'mean'),
        var_speed=('avg_speed', lambda x: x.var(ddof=0)),
        std_speed=('avg_speed', lambda x: x.std(ddof=0)),

        avg_acceleration=('avg_acceleration', 'mean'),
        var_acceleration=('avg_acceleration', lambda x: x.var(ddof=0)),
        std_acceleration=('avg_acceleration', lambda x: x.std(ddof=0)),

        avg_jerk=('avg_jerk', 'mean'),
        var_jerk=('avg_jerk', lambda x: x.var(ddof=0)),
        std_jerk=('avg_jerk', lambda x: x.std(ddof=0)),
    ).round(3).reset_index()

    # Merge Phase info
    segments_unique = segments_df[['segment_id', 'Phase']].drop_duplicates()
    summary_agg = summary_agg.merge(segments_unique, on='segment_id', how='left')

    return summary_agg
# example usage
#one_row_summary = summarize_segments_to_one_row(all_segments_summary)