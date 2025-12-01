#!/usr/bin/env python
# coding: utf-8
import pandas as pd
def compute_no_movement_stats(df_slice):
    """
    Parameters:
    - df_slice: DataFrame with 'duration' column from calculate_metrics.
    - mask_no_movement: Boolean mask for no-movement rows from calculate_metrics.
    
    Returns:
    - Dict with 'no_movement_count', 'no_movement_duration', 'no_movement_percentage'.
    """
    # Number of rows with no movement
    no_movement_count = df_slice['no_movement'].sum()
    
    # Sum of durations for no-movement rows
    no_movement_duration =df_slice.loc[df_slice['no_movement'] == True, 'duration'].sum()
    
    # Total duration 
    total_duration = round(df_slice['duration'].sum(), 3)
    
    # No movement percentage
    no_movement_percentage =round((no_movement_duration / total_duration * 100) if total_duration > 0 else 0.0, 3)

    print(f"Total Duration in seconds: {total_duration}")
    print(f"No Movement Duration in seconds: {no_movement_duration}")
    print(f"No Movement Percentage: {no_movement_percentage}%")
    
    return {
        'no_movement_duration': no_movement_duration,
        'no_movement_percentage': no_movement_percentage
    }

# Example Usage (after calculate_metrics):
#stats = compute_no_movement_stats(df_with_metrics, mask_no_movement)