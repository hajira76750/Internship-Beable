#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from datetime import datetime
from dw_odir_raw import dw_odir_raw

def dw_sdir_summary_avg(df, *metrics):
    """
    Computes the mean (average) of specified metrics per unique date from the input DataFrame.
    INPUT:
    - df: pd.DataFrame (e.g., df2 from dw_sdir_raw; must have 'processed_date' and metric columns)
    - *metrics: variable str (column names to average; pass as args or a list)
    OUTPUT:
    - avg_per_date_df: pd.DataFrame
    """
   
    group_col = 'date'
    if group_col not in df.columns:
        print("Invalid df: Empty or missing 'date' column.")
        return pd.DataFrame()
   
    metrics_list = list(metrics)
    if not metrics_list:
        print("No metrics provided.")
        return pd.DataFrame()
   
    # Validate metrics exist in df
    missing_metrics = [m for m in metrics_list if m not in df.columns]
    if missing_metrics:
        print(f"Warning: Missing metrics in df: {missing_metrics}. Skipping them.")
        metrics_list = [m for m in metrics_list if m in df.columns]
   
    if not metrics_list:
        print("No valid metrics after validation.")
        return pd.DataFrame()
   
    # Select only necessary columns for efficiency
    df_group = df[[group_col] + metrics_list].copy()
    # Ensure metrics are numeric
    for m in metrics_list:
        df_group[m] = pd.to_numeric(df_group[m], errors='coerce')
   
    # Group by 'date' and compute mean for each metric
    avg_per_date_df = df_group.groupby(group_col)[metrics_list].mean().reset_index()
    # Rename columns: Add 'avg_' prefix if not already present
    renamed_columns = {col: f'avg_{col}' if 'avg' not in col.lower() else col for col in metrics_list}
    avg_per_date_df.rename(columns=renamed_columns, inplace=True)
   
    # Sort by date
    avg_per_date_df[group_col] = pd.to_datetime(avg_per_date_df[group_col])
    avg_per_date_df = avg_per_date_df.sort_values(group_col).reset_index(drop=True)
   
    # Set display options
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
   
    #display(avg_per_date_df)
   
    return avg_per_date_df
#avg_df = compute_average_metrics_per_date(dw_sdir_raw, 'movement_count', 'total_distance', 'avg_speed','avg_acceleration','avg_jerk')
#display(avg_df)

