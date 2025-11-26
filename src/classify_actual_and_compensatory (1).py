#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np

def classify_actual_and_compensatory(muscle_csv_path, segment_df, merged_df):
    # load muscle.csv
    muscle_df = pd.read_csv(muscle_csv_path)
    muscle_df.columns = muscle_df.columns.str.strip()
    for col in muscle_df.columns:
        muscle_df[col] = muscle_df[col].astype(str).str.strip()
    
    # Normalize muscle_df 
    muscle_df['direction_norm'] = muscle_df['Direction'].apply(lambda key: '' if pd.isna(key) else ' '.join(key.strip().lower().title().split()))
    muscle_df['phase_norm'] = muscle_df['Phase'].apply(lambda x: x.strip().lower() if pd.notna(x) else '')
    
    # Extract unique muscle names
    muscle_columns = [col for col in muscle_df.columns if col not in ['Direction', 'Phase']]
    known_non_muscles = {'Backward', 'Backward-Left', 'Backward-Right', 'Forward', 'Forward-Left', 'Forward-Right', 'Left', 'out', 'return'}  # Excludes directions/non-muscles
    unique_muscles = set()
    for _, row in muscle_df.iterrows():
        for col in muscle_columns:
            if pd.notna(row[col]) and row[col] != '':
                muscles_str = str(row[col]).replace(' and ', '|').replace(' | ', '|')
                muscles = [m.strip() for m in muscles_str.split('|') if m.strip()]
                unique_muscles.update(m for m in muscles if m not in known_non_muscles)
    unique_muscles = sorted(list(unique_muscles))
    
    # intialize muscle columns with 0 
    updated_df = segment_df.copy()
    original_cols = list(updated_df.columns)
    for muscle in unique_muscles:
        updated_df[muscle] = 0
    muscle_cols_sorted = sorted([col for col in updated_df.columns if col not in original_cols])
    updated_df = updated_df[original_cols + muscle_cols_sorted]
    
    # Flag muscles with 1
    unmatched = []
    for idx, row in updated_df.iterrows():
        if row.get('movement_count', 0) == 0:
            continue
        row_dir_norm = '' if pd.isna(row['direction']) else ' '.join(row['direction'].strip().lower().title().split())
        row_phase_norm = row['Phase'].strip().lower() if pd.notna(row['Phase']) else ''
        match = muscle_df[(muscle_df['direction_norm'] == row_dir_norm) &
                          (muscle_df['phase_norm'] == row_phase_norm)]
        if not match.empty:
            matched_row = match.iloc[0]
            for col in muscle_columns:
                if pd.notna(matched_row[col]) and matched_row[col] != '':
                    muscles_str = str(matched_row[col]).replace(' and ', '|').replace(' | ', '|')
                    muscles = [m.strip() for m in muscles_str.split('|') if m.strip()]
                    for muscle in [m for m in muscles if m not in known_non_muscles]:
                        if muscle in updated_df.columns:
                            updated_df.at[idx, muscle] = 1
        else:
            unmatched.append((row['direction'], row['Phase']))
    if unmatched:
        print("Unmatched rows:", unmatched)
    
    # Aggregate and merge
    muscle_cols = sorted(unique_muscles)
    aggregated_muscles = updated_df.groupby('segment_id')[muscle_cols].max().reset_index()
    if 'segment_id' not in merged_df.columns:
        raise ValueError("merged_df must have a 'segment_id' column for merging.")
    aggregated_merged_df = pd.merge(merged_df, aggregated_muscles, on='segment_id', how='left', suffixes=('', '_agg'))
    for col in muscle_cols:
        if col in aggregated_merged_df.columns:
            aggregated_merged_df[col] = aggregated_merged_df[col].fillna(0).astype(int)
    original_merged_cols = [col for col in aggregated_merged_df.columns if col not in muscle_cols]
    aggregated_merged_df = aggregated_merged_df[original_merged_cols + muscle_cols]
    unmatched_segments = set(merged_df['segment_id']) - set(aggregated_muscles['segment_id'])
    if unmatched_segments:
        print(f"Unmatched segments in merged_df (set to 0): {unmatched_segments}")
    
    # Classify actual and compensatory 
    for idx, row in aggregated_merged_df.iterrows():
        if row.get('movement_count', 0) == 0:
            aggregated_merged_df.at[idx, 'actual_muscles'] = ''
            aggregated_merged_df.at[idx, 'compensatory_muscles'] = ''
            continue
        row_dir_norm = '' if pd.isna(row['direction']) else ' '.join(row['direction'].strip().lower().title().split())
        row_phase_norm = row['phase'].strip().lower() if pd.notna(row['phase']) else ''
        match = muscle_df[(muscle_df['direction_norm'] == row_dir_norm) &
                          (muscle_df['phase_norm'] == row_phase_norm)]
        if match.empty:
            print(f"No match for direction '{row['direction']}' and phase '{row['phase']}' in muscle.csv for segment_id {row['segment_id']}")
            aggregated_merged_df.at[idx, 'actual_muscles'] = ''
            aggregated_merged_df.at[idx, 'compensatory_muscles'] = ''
            continue
        matched_row = match.iloc[0]
        actual_muscles_set = set()
        for col in muscle_columns:
            if pd.notna(matched_row[col]) and matched_row[col] != '':
                muscles_str = str(matched_row[col]).replace(' and ', '|').replace(' | ', '|')
                muscles = [m.strip() for m in muscles_str.split('|') if m.strip()]
                actual_muscles_set.update(m for m in muscles if m not in known_non_muscles)
        triggered_muscles = [col for col in muscle_cols if row[col] == 1]
        triggered_set = set(triggered_muscles)
        actual_list = sorted(list(actual_muscles_set))
        aggregated_merged_df.at[idx, 'actual_muscles'] = ','.join(actual_list)
        compensatory_set = triggered_set - actual_muscles_set
        compensatory_list = sorted(list(compensatory_set))
        aggregated_merged_df.at[idx, 'compensatory_muscles'] = ','.join(compensatory_list) if compensatory_list else ''
    
    #  reorder
    muscle_df.drop(['direction_norm', 'phase_norm'], axis=1, inplace=True, errors='ignore')
    existing_cols = [col for col in aggregated_merged_df.columns if col not in ['actual_muscles', 'compensatory_muscles']]
    aggregated_merged_df = aggregated_merged_df[existing_cols + ['actual_muscles', 'compensatory_muscles']]
    
    return aggregated_merged_df, updated_df, unique_muscles

# Example usage:
#aggregated_merged_df, updated_df, unique_muscles = classify_actual_and_compensatory('Muscle.csv', all_segments_summary, merged_df)
#display(aggregated_merged_df)

