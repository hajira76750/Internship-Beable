#!/usr/bin/env python
# coding: utf-8

import pandas as pd
from directional_summary_metrics import directional_summary_metrics
def compute_target_segments(df_with_metrics, segments_df):
    """
    Analyze each target segment by extracting the slice from df_with_metrics and computing directional_summary_metrics.
    No row-wise recomputation— uses pre-calculated metrics.
    
    Parameters:
    - df_with_metrics: DataFrame with pre-computed metrics and 'direction' column from calculate_metrics.
    - segments_df: DataFrame from target_segments with 'segment_id', 'start_idx', 'end_idx', 'subtype'.
    
    Returns:
    - pd.DataFrame: Concatenated summary table for all segments, with 'segment_id' and 'subtype' columns added.
    """
    segment_summaries = []
    
    for _, segment in segments_df.iterrows():
        seg_id = segment['segment_id']
        start_idx = segment['start_idx']
        end_idx = segment['end_idx']
        direction = segment['direction']
        phase = segment['Phase']          #UPDATE
        subtype = f"{direction} {phase}"
        
        # Extract the segment slice 
        segment_slice = df_with_metrics.iloc[start_idx:end_idx].copy()
        
        # Compute summary metrics for this segment slice
        seg_summary = directional_summary_metrics(segment_slice)  # Passes the slice as full df internally
        
        # Add segment metadata to the summary table (constant across all rows)
        seg_summary.insert(0, 'segment_id', seg_id)
        seg_summary.insert(2, 'Phase', phase)          # NEW: Insert Phase (Out/Return)
        seg_summary.insert(3, 'subtype', subtype)
        
        # Display this segment summary before appending
        #display(seg_summary)  
        segment_summaries.append(seg_summary)
    
    # Concatenate all segment summaries into one big table before returning
    return  pd.concat(segment_summaries, ignore_index=True)

# Example Usage 
#all_segments_summary = compute_target_segments(df_with_metrics, segments_df)