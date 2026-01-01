#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from datetime import datetime
from get_subjects import get_subjects
from filter_sessions import filter_sessions
from compute_session import compute_session

def process_sessions(sessions_groups, data,display_tables=True):
    """
    Processes sessions across multiple groups, where sessions_groups is a list of dicts (one per group).
    For each group, fetches DFs from data and calls compute_session for each session.
    
    INPUT:
    - sessions_groups: list[dict[str, list[str]]] (from filter_sessions: outer list = groups, inner dict = subject → [session_keys])
    - data: global dataset, to fetch DFs
    
    OUTPUT:
    - group_results: list[tuple[list, list]]
      - Each item = (all_summaries, all_segment_summaries) for one group
      - all_summaries = list of overall directional summaries from sessions in that group
      - all_segment_summaries = list of segment summaries from sessions in that group
    """
    group_results = []
    
    for group_idx, filtered_sessions in enumerate(sessions_groups):
        print(f"\n{'='*60}")
        print(f"Processing Group {group_idx + 1} ({len(filtered_sessions)} subjects)")
        print(f"{'='*60}")
        
        all_summaries = []
        all_segment_summaries = []
        
        subjects_processed = 0
        sessions_processed = 0
        
        for subject, session_keys in filtered_sessions.items():
            if not session_keys:
                print(f"No sessions for subject '{subject}' in Group {group_idx + 1}.")
                continue
            
            subjects_processed += 1
            
            for session_key in session_keys:
                df_raw = data.get(subject, {}).get('Sessions', {}).get(session_key)
                if df_raw is None or df_raw.empty:
                    print(f"Skipping session '{session_key}' for '{subject}': DF missing or empty.")
                    continue
                
                if 'modified_date' not in df_raw.columns:
                    print(f"Skipping session '{session_key}' for '{subject}': missing 'modified_date'.")
                    continue
                
                date_str = pd.to_datetime(df_raw['modified_date'].iloc[0]).strftime('%Y-%m-%d')
                print(f"\n--- Processing Session: {subject}/{session_key} on {date_str} (Group {group_idx + 1}) ---")
                
                # Process single session
                summary_table, aggregated_merged_df = compute_session(df_raw, session_key, date_str)
                
                # Append to this group's results
                all_summaries.append(summary_table)
                all_segment_summaries.append(aggregated_merged_df)
                sessions_processed += 1
                # display table comment this part if display is not required 
                if display_tables:
                    print(f"\nSummary Table for {subject}/{session_key}:")
                    from IPython.display import display  # Jupyter-specific
                    display(summary_table)
                    
                    if not aggregated_merged_df.empty:
                        print(f"\nSegment Table for {subject}/{session_key}:")
                        display(aggregated_merged_df)
                    else:
                        print(f"No segment data for {subject}/{session_key}.")
        
        if subjects_processed == 0:
            print(f"Group {group_idx + 1}: No subjects with sessions to process.")
        else:
            print(f"Group {group_idx + 1}: Processed {subjects_processed} subjects, {sessions_processed} sessions → {len(all_summaries)} summaries generated.")
        
        if not all_summaries:
            print(f"Group {group_idx + 1}: No summaries generated.")
        
        group_results.append((all_summaries, all_segment_summaries))
    
    if not any(summaries for summaries, _ in group_results):
        print("No summaries generated across all groups: Check sessions_groups or data.")
    
    print(f"\nPipeline complete: {len(group_results)} groups processed.")
    return group_results

# Example usage in pipeline
#group_results = process_sessions(sessions_groups, data)
#print(group_results)