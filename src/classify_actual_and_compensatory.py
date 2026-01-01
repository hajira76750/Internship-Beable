#!/usr/bin/env python
# coding: utf-8

# In[ ]:


#new [counting muscles rather then 0&1 flags]
import pandas as pd
import numpy as np

def classify_actual_and_compensatory(muscle_csv_path, segment_df, merged_df, df_with_metrics, segments_df):
    """
    Classifies actual and compensatory muscles based on directional movement analysis.
    Each direction that occurs adds +1 to muscles (not frame count).
    
    Parameters:
    -----------
    muscle_csv_path : str
        Path to Muscle.csv file
    segment_df : DataFrame
        Contains segment details with direction, phase, movement_count (all_segments_summary)
    merged_df : DataFrame
        Contains segment_id and other metadata to merge with
    df_with_metrics : DataFrame
        The full kinematic data with 'direction' column for the session
    segments_df : DataFrame
        Contains segment_id, start_idx, end_idx, direction, phase
        
    Returns:
    --------
    tuple: (aggregated_merged_df, updated_df, unique_muscles)
    """
    
    # Load muscle.csv
    muscle_df = pd.read_csv(muscle_csv_path)
    muscle_df.columns = muscle_df.columns.str.strip()
    for col in muscle_df.columns:
        muscle_df[col] = muscle_df[col].astype(str).str.strip()
    
    # Normalize muscle_df 
    muscle_df['direction_norm'] = muscle_df['Direction'].apply(
        lambda key: '' if pd.isna(key) else ' '.join(key.strip().lower().title().split())
    )
    muscle_df['phase_norm'] = muscle_df['Phase'].apply(
        lambda x: x.strip().lower() if pd.notna(x) else ''
    )
    
    # Extract unique muscle names
    muscle_columns = [col for col in muscle_df.columns if col not in ['Direction', 'Phase', 'direction_norm', 'phase_norm']]
    known_non_muscles = {
        'Backward', 'Backward-Left', 'Backward-Right', 
        'Forward', 'Forward-Left', 'Forward-Right', 
        'Left', 'Right', 'out', 'return'
    }
    
    unique_muscles = set()
    for _, row in muscle_df.iterrows():
        for col in muscle_columns:
            if pd.notna(row[col]) and row[col] != '':
                muscles_str = str(row[col]).replace(' and ', '|').replace(' | ', '|')
                muscles = [m.strip() for m in muscles_str.split('|') if m.strip()]
                unique_muscles.update(m for m in muscles if m not in known_non_muscles)
    
    unique_muscles = sorted(list(unique_muscles))
    
    # Initialize muscle columns with 0
    updated_df = segment_df.copy()
    original_cols = list(updated_df.columns)
    for muscle in unique_muscles:
        updated_df[muscle] = 0
    
    muscle_cols_sorted = sorted([col for col in updated_df.columns if col not in original_cols])
    updated_df = updated_df[original_cols + muscle_cols_sorted]
    
    # Count muscle occurrences based on ACTUAL directional movements
    unmatched = []
    
    for idx, row in updated_df.iterrows():
        # SKIP rows with zero movement count
        if row.get('movement_count', 0) == 0:
            continue
        
        segment_id = row.get('segment_id', 'unknown')
        intended_direction = row['direction']
        phase = row['Phase']
        
        # Normalize intended direction
        intended_dir_norm = '' if pd.isna(intended_direction) else ' '.join(
            intended_direction.strip().lower().title().split()
        )
        phase_norm = phase.strip().lower() if pd.notna(phase) else ''
        
        # Get start and end indices from segments_df
        segment_info = segments_df[segments_df['segment_id'] == segment_id]
        
        if segment_info.empty:
            unmatched.append((segment_id, intended_direction, phase))
            continue
        
        start_idx = int(segment_info['start_idx'].iloc[0])
        end_idx = int(segment_info['end_idx'].iloc[0])
        
        # Validate indices
        if start_idx >= len(df_with_metrics) or end_idx > len(df_with_metrics):
            unmatched.append((segment_id, intended_direction, phase))
            continue
        
        # Extract segment data from df_with_metrics
        segment_data = df_with_metrics.iloc[start_idx:end_idx]
        
        if segment_data.empty:
            unmatched.append((segment_id, intended_direction, phase))
            continue
        
        # Check if 'direction' column exists
        if 'direction' not in segment_data.columns:
            unmatched.append((segment_id, intended_direction, phase))
            continue
        
        # COUNT ACTUAL DIRECTIONS MOVED
        direction_counts = segment_data['direction'].value_counts().to_dict()
        
        # Process EACH direction that actually occurred
        for actual_direction, count in direction_counts.items():
            # Skip "No Movement"
            if actual_direction in ["No Movement", "no_movement", "None", None, "NoMovement", ""]:
                continue
            
            # Skip zero counts
            if count == 0:
                continue
            
            # Normalize actual direction
            actual_dir_norm = '' if pd.isna(actual_direction) else ' '.join(
                actual_direction.strip().lower().title().split()
            )
            
            # Look up muscles for THIS actual direction + phase
            match = muscle_df[
                (muscle_df['direction_norm'] == actual_dir_norm) &
                (muscle_df['phase_norm'] == phase_norm)
            ]
            
            if not match.empty:
                matched_row = match.iloc[0]
                
                # Extract muscles for this direction
                for col in muscle_columns:
                    if pd.notna(matched_row[col]) and matched_row[col] != '':
                        muscles_str = str(matched_row[col]).replace(' and ', '|').replace(' | ', '|')
                        muscles = [m.strip() for m in muscles_str.split('|') if m.strip()]
                        
                        for muscle in [m for m in muscles if m not in known_non_muscles]:
                            if muscle in updated_df.columns:
                                # KEY CHANGE: Add +1 (not the frame count)
                                updated_df.at[idx, muscle] += 1
    
    if unmatched:
        print("Unmatched rows:", unmatched)
    
    # Aggregate by summing counts
    muscle_cols = sorted(unique_muscles)
    aggregated_muscles = updated_df.groupby('segment_id')[muscle_cols].sum().reset_index()
    
    if 'segment_id' not in merged_df.columns:
        raise ValueError("merged_df must have a 'segment_id' column for merging.")
    
    # Merge with merged_df
    aggregated_merged_df = pd.merge(
        merged_df, 
        aggregated_muscles, 
        on='segment_id', 
        how='left', 
        suffixes=('', '_agg')
    )
    
    for col in muscle_cols:
        if col in aggregated_merged_df.columns:
            aggregated_merged_df[col] = aggregated_merged_df[col].fillna(0).astype(int)
    
    original_merged_cols = [col for col in aggregated_merged_df.columns if col not in muscle_cols]
    aggregated_merged_df = aggregated_merged_df[original_merged_cols + muscle_cols]
    
    unmatched_segments = set(merged_df['segment_id']) - set(aggregated_muscles['segment_id'])
    if unmatched_segments:
        print(f"Unmatched segments in merged_df (set to 0): {unmatched_segments}")
    
    # Classify actual and compensatory muscles
    for idx, row in aggregated_merged_df.iterrows():
        # SKIP rows with zero movement count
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
        
        # Get muscles with non-zero counts
        triggered_muscles_with_counts = {col: int(row[col]) for col in muscle_cols if row[col] > 0}
        triggered_set = set(triggered_muscles_with_counts.keys())
        
        # Actual muscles with their counts
        actual_with_counts = {}
        for muscle in actual_muscles_set:
            if muscle in triggered_muscles_with_counts:
                actual_with_counts[muscle] = triggered_muscles_with_counts[muscle]
        
        # Format "muscle:count"
        actual_list = sorted(actual_with_counts.items())
        aggregated_merged_df.at[idx, 'actual_muscles'] = ','.join([f"{m}:{count}" for m, count in actual_list]) if actual_list else ''
        
        # Compensatory muscles with their counts
        compensatory_set = triggered_set - actual_muscles_set
        compensatory_with_counts = {}
        for muscle in compensatory_set:
            if muscle in triggered_muscles_with_counts:
                compensatory_with_counts[muscle] = triggered_muscles_with_counts[muscle]
        
        # Format as comma-separated "muscle:count"
        compensatory_list = sorted(compensatory_with_counts.items())
        aggregated_merged_df.at[idx, 'compensatory_muscles'] = ','.join([f"{m}:{count}" for m, count in compensatory_list]) if compensatory_list else ''
    
    # Reorder
    muscle_df.drop(['direction_norm', 'phase_norm'], axis=1, inplace=True, errors='ignore')
    existing_cols = [col for col in aggregated_merged_df.columns if col not in ['actual_muscles', 'compensatory_muscles']]
    aggregated_merged_df = aggregated_merged_df[existing_cols + ['actual_muscles', 'compensatory_muscles']]
    
    return aggregated_merged_df, updated_df, unique_muscles

# Usage in compute_session:
# aggregated_merged_df, updated_df, unique_muscles = classify_actual_and_compensatory(
#     'Muscle.csv', all_segments_summary, merged_df, df_with_metrics, segments_df
# )

