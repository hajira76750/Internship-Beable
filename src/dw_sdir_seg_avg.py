#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from datetime import datetime
from dw_sdir_raw import dw_sdir_raw

def dw_sdir_seg_avg(df, *metrics):
    """
    Computes aggregated statistics (means, variances, stds) for specified metrics per unique
    date-direction-phase combination.
    INPUT: - df:( from dw_sdir_raw) - *metrics: str (column names for aggregation)
    """
    #  Input Validation
    if df.empty:
        print("Invalid df: Empty DataFrame.")
        return pd.DataFrame()

    required_cols = ['date', 'direction', 'phase']
    missing_required = [col for col in required_cols if col not in df.columns]
    if missing_required:
        print(f"Invalid df: Missing required columns {missing_required}.")
        return pd.DataFrame()

    metrics_list = list(metrics)
    if not metrics_list:
        print("No metrics provided.")
        return pd.DataFrame()

    #  filter metrics
    missing_metrics = [m for m in metrics_list if m not in df.columns]
    if missing_metrics:
        print(f"Warning: Missing metrics in df: {missing_metrics}. Skipping them.")
        metrics_list = [m for m in metrics_list if m in df.columns]

    if not metrics_list:
        print("No valid metrics after validation.")
        return pd.DataFrame()

    # intended_direction
    group_cols = ['date', 'direction', 'phase']
    intended_col = 'intended_direction'
    include_intended = (intended_col in df.columns) and (intended_col not in metrics_list)

    # Select relevant columns
    needed_cols = group_cols + metrics_list
    if include_intended:
        needed_cols.append(intended_col)
    df_gp = df[needed_cols].copy()

    # Convert metrics to numeric 
    for m in metrics_list:
        df_gp[m] = pd.to_numeric(df_gp[m], errors='coerce')

    # Avg for all metrics (with renaming)
    means_dict = {m: 'mean' for m in metrics_list}
    means_df = df_gp.groupby(group_cols).agg(means_dict).reset_index()

    # Rename prefix non-'avg' metrics with 'avg_'
    mean_rename = {m: f'avg_{m}' if 'avg' not in m else m for m in metrics_list}
    means_df = means_df.rename(columns=mean_rename)

    #  Peak speed
    peak_df = None
    if 'max_speed' in metrics_list:
        peak_dict = {'max_speed': 'max'}
        peak_df = df_gp.groupby(group_cols).agg(peak_dict).reset_index()
        peak_df = peak_df.rename(columns={'max_speed': 'peak_speed'})

    # Variances and stds for all metrics
    var_df = None
    std_df = None
    if metrics_list:
        var_dict = {m: 'var' for m in metrics_list}
        std_dict = {m: 'std' for m in metrics_list}

        var_df = df_gp.groupby(group_cols).agg(var_dict).reset_index()
        var_rename = {m: f'var_{m}' for m in metrics_list}
        var_df = var_df.rename(columns=var_rename)

        std_df = df_gp.groupby(group_cols).agg(std_dict).reset_index()
        std_rename = {m: f'std_{m}' for m in metrics_list}
        std_df = std_df.rename(columns=std_rename)

    # Intended direction assigning
    intended_df = None
    if include_intended:
        intended_df = df_gp.groupby(group_cols)[intended_col].first().reset_index()

    # Merge All Components
    result_df = means_df.copy()

    # Merge var and std
    if var_df is not None:
        result_df = result_df.merge(var_df, on=group_cols, how='left')
    if std_df is not None:
        result_df = result_df.merge(std_df, on=group_cols, how='left')

    # Merge peak_speed
    if peak_df is not None:
        result_df = result_df.merge(peak_df, on=group_cols, how='left')

    # Merge intended_direction
    if intended_df is not None:
        result_df = result_df.merge(intended_df, on=group_cols, how='left')

    #  Reorder Columns
    reordered_cols = group_cols.copy()
    if include_intended:
        reordered_cols.append(intended_col)

    # Map original metric to its mean column name
    orig_to_mean = {m: mean_rename.get(m, m) for m in metrics_list}

    # Add triplets per metric in input order
    for m in metrics_list:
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

    # Apply reordering
    result_df = result_df.reindex(columns=reordered_cols)
    #sorting dates
    result_df['date'] = pd.to_datetime(result_df['date'])
    result_df = result_df.sort_values(group_cols).reset_index(drop=True)
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)

    return result_df

# Example usage 
#avg_df = dw_sdir_seg_avg(dw_sdir_raw,'total_distance', 'total_duration', 'avg_speed', 'avg_acceleration', 'avg_jerk','path_straightness', 'no_movement_duration', 
#                         'no_movement_percentage', 'reaction_time','max_speed', 'movement_count_in_intended_direction', 'duration_in_intended_direction','duration_percentage_in_intended_direction', 'displacement_in_intended_direction'
#)
#display(avg_df)