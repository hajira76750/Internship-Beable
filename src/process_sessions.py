#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from datetime import datetime
from get_subjects import get_subjects
from filter_sessions import filter_sessions
from compute_session import compute_session

def process_sessions(filtered_sessions, subjects_list, data):
    """
    Processes all sessions in filtered_sessions by fetching DFs from data and calling compute_session for each.   
    INPUT:
    - filtered_sessions: dict (subject → [session_key])
    - subjects_list: 
    - data: global dataset, to fetch  DFs
    OUTPUT:
    - all_summaries = combined list of overall directional summaries from all sessions
    - all_segment_summaries = combined list of segment summaries from every session
    """
    all_summaries = []
    all_segment_summaries = []
   
    for subject in subjects_list:
        if subject not in filtered_sessions:
            print(f"Skipping subject '{subject}': Not in filtered_sessions.")
            continue
       
        session_keys = filtered_sessions[subject]
        if not session_keys:
            print(f"No sessions for subject '{subject}.")
            continue
       
        for session_key in session_keys:
            df_raw = data[subject]['Sessions'][session_key]
            if 'modified_date' not in df_raw.columns:
                print(f"Skipping session '{session_key}' for '{subject}': missing 'modified_date'.")
                continue
           
            date_str = pd.to_datetime(df_raw['modified_date'].iloc[0]).strftime('%Y-%m-%d')
            print(f"\n--- Processing Session: {subject}/{session_key} on {date_str} ---")
           
            # Process single session (pass date_str to avoid recomputation)
            summary_table, aggregated_merged_df = compute_session(df_raw, session_key, date_str)
           
            # Append results
            all_summaries.append(summary_table)
            all_segment_summaries.append(aggregated_merged_df)
   
    if not all_summaries:
        print("No summaries generated: Check filtered_sessions or data.")
   
    return all_summaries, all_segment_summaries
#all_summaries, all_segment_summaries=process_sessions(sessions, subjects, data)

