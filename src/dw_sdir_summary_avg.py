#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from datetime import datetime
from dw_odir_raw import dw_odir_raw

#new 
def dw_sdir_summary_avg(master_summaries_list, master_segments_list, *metrics):
    """
    Computes daily averages PER SEGMENT per subject, for each group.
    
    Steps (per group):
    1. From master summary DF: sum metrics across directions → total per subject per day
    2. From master segment DF: count number of segments per subject per day
    3. Merge and compute: avg_per_seg = total / n_segments
   
    Output: List of DFs, one per group (one row per subject per day)
    """
    import pandas as pd
   
    if not master_summaries_list or not master_segments_list:
        print("master_summaries_list or master_segments_list is empty.")
        return []
    
    if len(master_summaries_list) != len(master_segments_list):
        print("Mismatch in number of groups between summaries and segments.")
        return []
    
    metrics_list = list(metrics)
    if not metrics_list:
        print("No metrics provided.")
        return []
    
    group_results = []
    
    for group_idx in range(len(master_summaries_list)):
        dw_odir_raw = master_summaries_list[group_idx]
        all_segment_summaries = [master_segments_list[group_idx]]  # Wrap as list for concat logic
        
        print(f"\n{'='*60}")
        print(f"Processing Daily Averages for Group {group_idx + 1}")
        print(f"{'='*60}")
        
        if dw_odir_raw.empty:
            print(f"Group {group_idx + 1}: dw_odir_raw is empty.")
            group_result = pd.DataFrame()
        else:
            if not all_segment_summaries or all_segment_summaries[0].empty:
                print(f"Group {group_idx + 1}: all_segment_summaries is empty or None.")
                group_result = pd.DataFrame()
            else:
                # --- 1. Aggregate dw_odir_raw: sum metrics across directions per subject-day ---
                df_totals = dw_odir_raw.copy()
                df_totals['processed_date'] = pd.to_datetime(df_totals['processed_date']).dt.date
               
                # Ensure metrics are numeric
                for m in metrics_list:
                    df_totals[m] = pd.to_numeric(df_totals[m], errors='coerce')
               
                # Sum across directions (one row per subject-date)
                daily_totals = (
                    df_totals
                    .groupby(['processed_subject', 'processed_date'])[metrics_list]
                    .sum()
                    .reset_index()
                )
               
                # --- 2. Get segment counts from all_segment_summaries ---
                all_segments_df = pd.concat(all_segment_summaries, ignore_index=True)
                all_segments_df['processed_date'] = pd.to_datetime(all_segments_df['processed_date']).dt.date
               
                segment_counts = (
                    all_segments_df
                    .groupby(['processed_subject', 'processed_date'])
                    .size()
                    .rename('n_segments')
                    .reset_index()
                )
               
                # --- 3. Merge totals with segment counts ---
                result = pd.merge(
                    daily_totals,
                    segment_counts,
                    on=['processed_subject', 'processed_date'],
                    how='left'
                )
               
                # Handle missing segment counts
                result['n_segments'] = result['n_segments'].fillna(0).astype(int)
               
                if (result['n_segments'] == 0).any():
                    print(f"Warning: Some subject-dates in Group {group_idx + 1} have 0 segments → averages will be NaN/inf.")
               
                # --- 4. Compute average per segment ---
                for metric in metrics_list:
                    result[f'avg_{metric}_per_seg'] = result[metric] / result['n_segments']
                    # Clean up inf/NaN from division by zero
                    result[f'avg_{metric}_per_seg'] = result[f'avg_{metric}_per_seg'].replace([float('inf'), -float('inf')], pd.NA)
               
                # Optional: add avg_duration_per_seg if total_duration exists
                if 'total_duration' in result.columns:
                    result['avg_duration_per_seg'] = result['total_duration'] / result['n_segments']
                    result['avg_duration_per_seg'] = result['avg_duration_per_seg'].replace([float('inf'), -float('inf')], pd.NA)
               
                # --- 5. Final ordering and cleanup ---
                avg_cols = [f'avg_{m}_per_seg' for m in metrics_list]
                extra_avgs = ['avg_duration_per_seg'] if 'total_duration' in result.columns else []
               
                cols_order = [
                    'processed_subject', 'processed_date', 'n_segments',
                    *avg_cols, *extra_avgs,
                    #*metrics_list
                ]
                # Keep only existing columns
                cols_order = [c for c in cols_order if c in result.columns]
                result = result[cols_order]
               
                result = result.rename(columns={'processed_date': 'date'})
                result = result.sort_values(['processed_subject', 'date']).reset_index(drop=True)
               
                # Round
                numeric_cols = result.select_dtypes(include='number').columns
                result[numeric_cols] = result[numeric_cols].round(3)
               
                group_result = result
        
        # Display for this group
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.float_format', '{:.3f}'.format)
       
        if not group_result.empty:
            subjects_in_group = group_result['processed_subject'].unique().tolist()
            print(f"\n=== Daily Averages Per Segment for Group {group_idx + 1} (Subjects: {subjects_in_group}) ===")
            print("Totals from dw_odir_raw (summed across directions) / Segment count")
            display(group_result)
        else:
            print(f"Group {group_idx + 1}: No valid daily averages to display.")
        
        group_results.append(group_result)
    
    print(f"\nDaily averages aggregation complete: {len(group_results)} groups processed.")
    return group_results

# Example usage in pipeline
# Assuming 'master_summaries_list' and 'master_segments_list' from prior steps
#avg_per_group_list = dw_sdir_summary_avg(
#    master_summaries_list,
#    master_segments_list,
#    'movement_count',
#    'total_distance',
#    'avg_speed',
#    'avg_acceleration',
#    'avg_jerk'
#)
