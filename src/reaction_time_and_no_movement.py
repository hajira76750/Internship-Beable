#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import numpy as np
import re
from direction_categories import DIRECTION_CATEGORIES
from calculate_metrics import calculate_metrics
current_filename = None

def reaction_time_and_no_movement(one_row_summary, df_with_metrics, segments_df,mask_no_movement,actual_distance=None, vel_percent=0.05, disp_thresh=1.0):
    """
    Adds reaction_time, no_movement_duration, and no_movement_percentage columns to the one-row-per-segment summary.
    Parameters:
    - one_row_summary: DataFrame from summarize_segments_to_one_row (with 'segment_id', 'subtype', metrics...).
    - df_with_metrics: Raw DataFrame with pre-computed metrics, 'x', 'y', 'speed', 'delta_time', 'displacement'.
    - segments_df: DataFrame from target_segments with 'segment_id', 'start_idx', 'end_idx', 'subtype'.
    - vel_percent, disp_thresh: Parameters for reaction time threshold (defaults: 0.05, 1.0).
    
    """
    #level trail and date
    file = current_filename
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
        print("Warning: No filename set (use reaction_time_and_no_movement.current_filename = 'your_file.csv' in main script).")
    
    date_value = df_with_metrics['modified_date'].iloc[0] if 'modified_date' in df_with_metrics.columns else 'Unknown'

    
    # Compute both reaction_time and no-movement stats for each segment using raw data
    segment_stats = []
    for _, segment in segments_df.iterrows():
        seg_id = segment['segment_id']
        start_idx = segment['start_idx']
        end_idx = segment['end_idx']
        #subtype = segment['subtype']
        direction = segment['direction']
        phase = segment['Phase']
        
        # Extract start position directly from DF at start_idx
        start_x = df_with_metrics.iloc[start_idx]['x']
        start_y = df_with_metrics.iloc[start_idx]['y']
        
        # Extract segment raw data
        seg_df = df_with_metrics.iloc[start_idx:end_idx].copy()
        
        # Compute cumulative time (segment-relative, starts at 0)
        seg_df['total_seconds'] = seg_df['delta_time'].cumsum()
        
        # Compute displacement from segment start position
        seg_df['disp_from_start'] = np.sqrt((seg_df['x'] - start_x)**2 + (seg_df['y'] - start_y)**2)
        
        # Velocity threshold (using 'speed' as 'velocity')
        max_velocity = seg_df['speed'].max()
        vel_thresh = vel_percent * max_velocity
        
        # Mask for reaction: speed > thresh AND disp > thresh
        mask_reaction = (seg_df['speed'] > vel_thresh) & (seg_df['disp_from_start'] > disp_thresh)
        if mask_reaction.any():
            first_time = seg_df.loc[mask_reaction, 'total_seconds'].min()
            reaction_time = first_time - seg_df['total_seconds'].iloc[0]
        else:
            reaction_time = np.nan
        
        # No-movement mask (no movement stats)
        seg_mask_no_movement = mask_no_movement.iloc[start_idx:end_idx]
        
        # No-movement duration
        no_movement_duration = round(seg_df.loc[mask_no_movement, 'duration'].sum(), 3)
        
        # Total duration for the segment
        total_duration = round(seg_df['duration'].sum(), 3)
        
        # No-movement percentage
        no_movement_percentage = round((no_movement_duration / total_duration * 100) if total_duration > 0 else 0.0, 3)
        
        segment_stats.append({
            'segment_id': seg_id,
            #'subtype': subtype,
            'direction': direction,
            'phase': phase,
            'reaction_time': reaction_time,
            'no_movement_duration': no_movement_duration,
            'no_movement_percentage': no_movement_percentage,
            'max_speed': round(max_velocity, 3)
        })
    
    stats_df = pd.DataFrame(segment_stats)
    cols_to_drop = [col for col in ['direction', 'Phase','subtype'] if col in one_row_summary.columns]
    one_row_summary = one_row_summary.drop(columns=cols_to_drop, errors='ignore')

    if 'segment_id' in one_row_summary.columns:
        seg_id_loc = one_row_summary.columns.get_loc('segment_id')
        one_row_summary.insert(seg_id_loc, 'Level', level)
        one_row_summary.insert(seg_id_loc + 1, 'Trial', trial)
        one_row_summary.insert(seg_id_loc + 2, 'date', date_value)
    
    if 'segment_id' in one_row_summary.columns:
        seg_id_loc = one_row_summary.columns.get_loc('segment_id')
        # Insert 'direction' at pos 1
        if 'direction' in stats_df.columns:
            one_row_summary.insert(seg_id_loc + 1, 'direction', stats_df['direction'].values)
        # Insert 'Phase' at pos 2 (adjusted)
        phase_loc = one_row_summary.columns.get_loc('segment_id') + 2
        if 'phase' in stats_df.columns:
            one_row_summary.insert(phase_loc, 'phase', stats_df['phase'].values)

    if 'total_duration' in one_row_summary.columns:
        total_dur_loc = one_row_summary.columns.get_loc('total_duration')
        insert_idx = total_dur_loc + 1
        for col in ['no_movement_duration', 'no_movement_percentage', 'reaction_time']:
            if col in stats_df.columns and col not in one_row_summary.columns:
                one_row_summary.insert(insert_idx, col, stats_df[col].values)
                insert_idx += 1

    if 'avg_speed' in one_row_summary.columns and 'max_speed' not in one_row_summary.columns:
        avg_speed_loc = one_row_summary.columns.get_loc('avg_speed')
        one_row_summary.insert(avg_speed_loc, 'max_speed', stats_df['max_speed'].values)


    #path_straightness column
    if 'total_distance' in one_row_summary.columns and 'path_straightness' not in one_row_summary.columns:
        # Compute: 15 / total_distance (net displacement = 15 cm), handle zero division
        path_straightness_values = np.where(
            one_row_summary['total_distance'] > 0,
            round(actual_distance / one_row_summary['total_distance'], 3),
            np.nan
        )
        std_dist_loc = one_row_summary.columns.get_loc('std_distance')
        one_row_summary.insert(std_dist_loc + 1, 'path_straightness', path_straightness_values)
    
   
    pd.set_option('display.max_columns', None)
    #display(one_row_summary)
    
    return one_row_summary
#one_row_per_segment = reaction_time_and_no_movement(one_row_summary, df_with_metrics, segments_df)