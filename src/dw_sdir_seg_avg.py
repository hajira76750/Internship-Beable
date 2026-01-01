#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from datetime import datetime
from dw_sdir_raw import dw_sdir_raw

#  dw_sdir_seg_avg with muscle engagement
def dw_sdir_seg_avg(master_segments_list, *metrics):
    """
    Computes aggregated statistics (means, variances, stds) for specified metrics per unique
    date-direction-phase combination, for each group.
    INPUT:
    - master_segments_list: list[pd.DataFrame] (from dw_sdir_raw: one master segment DF per group)
    - *metrics: str (column names for aggregation)
    
    OUTPUT:
    - avg_dfs_list: list[pd.DataFrame] — one aggregated DF per group
    """
    import pandas as pd
   
    if not master_segments_list:
        print("master_segments_list is empty.")
        return []
   
    metrics_list = list(metrics)
    if not metrics_list:
        print("No metrics provided.")
        return []
   
    avg_dfs_list = []
   
    for group_idx, df in enumerate(master_segments_list):
        print(f"\n{'='*60}")
        print(f"Processing Segment Averages for Group {group_idx + 1}")
        print(f"{'='*60}")
        
        # Input Validation (per group)
        if df.empty:
            print(f"Group {group_idx + 1}: Invalid df: Empty DataFrame.")
            avg_df = pd.DataFrame()
        else:
            required_cols = ['processed_subject', 'date', 'direction', 'phase']
            missing_required = [col for col in required_cols if col not in df.columns]
            if missing_required:
                print(f"Group {group_idx + 1}: Invalid df: Missing required columns {missing_required}.")
                avg_df = pd.DataFrame()
            else:
                # Filter metrics
                missing_metrics = [m for m in metrics_list if m not in df.columns]
                if missing_metrics:
                    print(f"Group {group_idx + 1}: Warning: Missing metrics in df: {missing_metrics}. Skipping them.")
                    metrics_list_filtered = [m for m in metrics_list if m in df.columns]
                else:
                    metrics_list_filtered = metrics_list
                
                if not metrics_list_filtered:
                    print(f"Group {group_idx + 1}: No valid metrics after validation.")
                    avg_df = pd.DataFrame()
                else:
                    # Separate muscle metrics from regular metrics
                    muscle_metrics = ['actual_muscles', 'compensatory_muscles']
                    muscle_metrics_present = [m for m in metrics_list_filtered if m in muscle_metrics]
                    regular_metrics = [m for m in metrics_list_filtered if m not in muscle_metrics]
                    
                    # intended_direction
                    group_cols = ['processed_subject', 'date', 'direction', 'phase']
                    intended_col = 'intended_direction'
                    include_intended = (intended_col in df.columns) and (intended_col not in metrics_list_filtered)
                    
                    # Select relevant columns
                    needed_cols = group_cols + metrics_list_filtered
                    if include_intended:
                        needed_cols.append(intended_col)
                    df_gp = df[needed_cols].copy()
                    
                    # Convert ONLY regular metrics to numeric (not muscle metrics)
                    for m in regular_metrics:
                        df_gp[m] = pd.to_numeric(df_gp[m], errors='coerce')
                    
                    # Avg for all REGULAR metrics (with renaming)
                    means_df = None
                    if regular_metrics:
                        means_dict = {m: 'mean' for m in regular_metrics}
                        means_df = df_gp.groupby(group_cols).agg(means_dict).reset_index()
                        # Rename prefix non-'avg' metrics with 'avg_'
                        mean_rename = {m: f'avg_{m}' if 'avg' not in m else m for m in regular_metrics}
                        means_df = means_df.rename(columns=mean_rename)
                    
                    # Peak speed
                    peak_df = None
                    if 'max_speed' in regular_metrics:
                        peak_dict = {'max_speed': 'max'}
                        peak_df = df_gp.groupby(group_cols).agg(peak_dict).reset_index()
                        peak_df = peak_df.rename(columns={'max_speed': 'peak_speed'})
                    
                    # Variances and stds for all REGULAR metrics
                    var_df = None
                    std_df = None
                    if regular_metrics:
                        var_dict = {m: 'var' for m in regular_metrics}
                        std_dict = {m: 'std' for m in regular_metrics}
                        var_df = df_gp.groupby(group_cols).agg(var_dict).reset_index()
                        var_rename = {m: f'var_{m}' for m in regular_metrics}
                        var_df = var_df.rename(columns=var_rename)
                        std_df = df_gp.groupby(group_cols).agg(std_dict).reset_index()
                        std_rename = {m: f'std_{m}' for m in regular_metrics}
                        std_df = std_df.rename(columns=std_rename)
                    
                    # Aggregation for muscle
                    muscle_dfs = {}
                    for muscle_metric in muscle_metrics_present:
                        # Group by subject,date, direction, phase
                        grouped = df_gp.groupby(group_cols)[muscle_metric]
                       
                        # Process each group
                        aggregated_rows = []
                        for group_key, group_series in grouped:
                            muscle_totals = {}
                           
                            # Iterate through each entry in the group
                            for entry in group_series:
                                if pd.isna(entry) or entry == '':
                                    continue
                               
                                # Parse the muscle string
                                pairs = str(entry).split(',')
                                for pair in pairs:
                                    if ':' not in pair:
                                        continue
                                    muscle_name, value_str = pair.rsplit(':', 1)
                                    muscle_name = muscle_name.strip()
                                    try:
                                        value = int(value_str.strip())
                                        muscle_totals[muscle_name] = muscle_totals.get(muscle_name, 0) + value
                                    except ValueError:
                                        continue
                           
                            # Reconstruct the string
                            if not muscle_totals:
                                result_str = ''
                            else:
                                result_str = ','.join([f'{muscle}:{value}' for muscle, value in sorted(muscle_totals.items())])
                           
                            # Build row with group keys and result
                            row_dict = dict(zip(group_cols, group_key))
                            row_dict[muscle_metric] = result_str
                            aggregated_rows.append(row_dict)
                       
                        # Create dataframe for this muscle metric
                        muscle_dfs[muscle_metric] = pd.DataFrame(aggregated_rows)
                    
                    # Intended direction assigning
                    intended_df = None
                    if include_intended:
                        intended_df = df_gp.groupby(group_cols)[intended_col].first().reset_index()
                    
                    # Merge All Components
                    result_df = means_df.copy() if means_df is not None else df_gp[group_cols].drop_duplicates().reset_index(drop=True)
                    # Merge var and std
                    if var_df is not None:
                        result_df = result_df.merge(var_df, on=group_cols, how='left')
                    if std_df is not None:
                        result_df = result_df.merge(std_df, on=group_cols, how='left')
                    # Merge peak_speed
                    if peak_df is not None:
                        result_df = result_df.merge(peak_df, on=group_cols, how='left')
                    # Merge muscle dataframes
                    for muscle_metric, muscle_df in muscle_dfs.items():
                        result_df = result_df.merge(muscle_df, on=group_cols, how='left')
                    # Merge intended_direction
                    if intended_df is not None:
                        result_df = result_df.merge(intended_df, on=group_cols, how='left')
                    
                    # Reorder Columns
                    reordered_cols = group_cols.copy()
                    if include_intended:
                        reordered_cols.append(intended_col)
                    # Map original metric to its mean column name (for regular metrics)
                    if regular_metrics:
                        mean_rename = {m: f'avg_{m}' if 'avg' not in m else m for m in regular_metrics}
                        orig_to_mean = {m: mean_rename.get(m, m) for m in regular_metrics}
                        # Add triplets per metric in input order
                        for m in regular_metrics:
                            mean_col = orig_to_mean[m]
                            var_col = f'var_{m}'
                            std_col = f'std_{m}'
                            # Append if columns exist
                            if mean_col in result_df.columns:
                                reordered_cols.append(mean_col)
                            if var_col in result_df.columns:
                                reordered_cols.append(var_col)
                            if std_col in result_df.columns:
                                reordered_cols.append(std_col)
                            # Append peak_speed after max_speed's triplet
                            if m == 'max_speed' and 'peak_speed' in result_df.columns:
                                reordered_cols.append('peak_speed')
                    # Add muscle metrics at the end
                    for muscle_metric in muscle_metrics_present:
                        if muscle_metric in result_df.columns:
                            reordered_cols.append(muscle_metric)
                    # Apply reordering
                    result_df = result_df.reindex(columns=reordered_cols)
                    
                    # Sorting dates
                    result_df['date'] = pd.to_datetime(result_df['date'])
                    result_df = result_df.sort_values(group_cols).reset_index(drop=True)
                    
                    avg_df = result_df
        
        # Display first 18 rows for this group (as in example)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        
        if not avg_df.empty:
            subjects_in_group = avg_df['processed_subject'].unique().tolist()
            print(f"\nSegment Averages for Group {group_idx + 1} (Subjects: {subjects_in_group})")
            display(avg_df.iloc[0:18])
        else:
            print(f"Group {group_idx + 1}: No valid segment averages to display.")
        
        avg_dfs_list.append(avg_df)
    
    print(f"\nSegment averages aggregation complete: {len(avg_dfs_list)} groups processed.")
    return avg_dfs_list

# Example usage in pipeline
# Assuming 'master_segments_list' from dw_sdir_raw
#avg_dfs_list = dw_sdir_seg_avg(
#    master_segments_list,
#    'total_distance', 'total_duration', 'avg_speed',
#    'avg_acceleration', 'avg_jerk', 'path_straightness', 'no_movement_duration',
#    'no_movement_percentage', 'reaction_time', 'max_speed',
#    'movement_count_in_intended_direction', 'duration_in_intended_direction',
#    'duration_percentage_in_intended_direction', 'displacement_in_intended_direction',
#    'actual_muscles', 'compensatory_muscles'
#)

# Access example: Group 1 averages = avg_dfs_list[0]