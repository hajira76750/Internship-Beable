#!/usr/bin/env python
# coding: utf-8


# In[ ]:


import pandas as pd
import numpy as np
import importlib 
import os 
import sys
import directional_summary_metrics
import reaction_time_and_no_movement
from datetime import datetime
from datetime import datetime
from direction_categories import DIRECTION_CATEGORIES
from coordinate_directions import COORDINATE_DIRECTIONS
from timestamp_to_time_counter_seconds import timestamp_to_time_counter_seconds
from target_segments import target_segments
from calculate_metrics import calculate_metrics
from classify_actual_and_compensatory import classify_actual_and_compensatory
from plot_directional_radar import plot_directional_radar
from compute_no_movement_stats import compute_no_movement_stats
from compute_target_segments import compute_target_segments
from summarize_segments_to_one_row import summarize_segments_to_one_row
from movement_accuracy_analysis_per_segment import movement_accuracy_analysis_per_segment
from plot_trajectory import plot_trajectory
from plot_segment_directional_radar import plot_segment_directional_radar
import os
# Try common locations for the Muscles CSV (supports different capitalizations)
_try_paths = [
     os.path.join("..", "Muscles", "Muscle.csv"),   
]

muscle_csv_path = _try_paths[0]
if not os.path.exists(muscle_csv_path):
    raise FileNotFoundError(f"Muscle.csv not found in {os.getcwd()}. Place it in the script directory.")
    
# HELPING FUNCTION
def compute_session(df_raw, session_key, date_str=None):
    """
    Processes a single session: cleans data, computes overall/segment metrics, generates summaries,
    """
    # Extract subject from session_key
    subject = session_key.split('_')[0]
   
    # Extract date_str from df_raw
    if date_str is None:
        if df_raw.empty or 'modified_date' not in df_raw.columns:
            raise ValueError(f"Invalid session data: Empty DF or missing 'modified_date' in {session_key}")
        date_str = pd.to_datetime(df_raw['modified_date'].iloc[0]).strftime('%Y-%m-%d')
   
    # Define filename
    filename = session_key
   
    # Set filename
    directional_summary_metrics.current_filename = filename
    reaction_time_and_no_movement.current_filename = filename
   
    print(f"Set filename: {directional_summary_metrics.current_filename}")
   
    # Dropping Time duplicate rows & resetting Indices
    df = df_raw.drop_duplicates().reset_index(drop=True)
    # Renaming columns
    df.rename(columns={'x-axis': 'x', 'y-axis': 'y'}, inplace=True)
   
    # computations
    df = timestamp_to_time_counter_seconds(df, 'time_stamp')
    df_with_metrics, mask_no_movement = calculate_metrics(df)
    stats = compute_no_movement_stats(df_with_metrics, mask_no_movement)
    #fig = plot_trajectory(df_with_metrics, title=f"Trajectory – {subject}_{filename}")
   
    # Directional summary
    summary_table = directional_summary_metrics.directional_summary_metrics(df_with_metrics)
    print(f"================== Summary table for {subject}_{filename} ==================")
    display(summary_table)
   
    # add subject/date
    summary_table['processed_subject'] = subject
    summary_table['processed_date'] = date_str
   
    plot_directional_radar(summary_table)
   
    # Segment processing
    segments_df = target_segments(df, filename)
    if segments_df.empty:
        print(f"No target segments found for {subject}_{filename}. Skipping segment processing.")
        merged_df = pd.DataFrame()
        aggregated_merged_df = pd.DataFrame()
    else:
        all_segments_summary = compute_target_segments(df_with_metrics, segments_df)
        one_row_summary = summarize_segments_to_one_row(all_segments_summary, segments_df)
        one_row_per_segment = reaction_time_and_no_movement.reaction_time_and_no_movement(
            one_row_summary, df_with_metrics, segments_df, mask_no_movement, actual_distance=15
        )
        summarized_segments = movement_accuracy_analysis_per_segment(df_with_metrics, mask_no_movement, segments_df)
        merged_df = pd.merge(one_row_per_segment, summarized_segments, on='segment_id', how='left')
       
        # add subject/date
        merged_df['processed_subject'] = subject
        merged_df['processed_date'] = date_str

        aggregated_merged_df, updated_df, unique_muscles = classify_actual_and_compensatory(muscle_csv_path, all_segments_summary, merged_df)
        display(aggregated_merged_df)
   
    if not merged_df.empty:
        plot_segment_directional_radar(merged_df)
   
    return summary_table, merged_df

