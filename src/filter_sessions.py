#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from get_subjects import get_subjects

def filter_sessions(data, subjects_list):
    """
    Filters sessions matching subjects, collecting session keys(basically filnames) (no DataFrames).
    INPUT:
    - data: dict (global dataset)
    - subjects_list: list of str (from Step 1)
    OUTPUT:
    - filtered_sessions: dict of list[str] (subject → list of session_keys)
    """
    filtered_sessions = {s: [] for s in subjects_list}
    total_found = 0
  
    for subject in subjects_list:
        if subject not in data:
            print(f"Warning: Subject '{subject}' not found.")
            continue
      
        subject_data = data[subject]
        sessions = subject_data['Sessions']
      
        # Use list comprehension for efficiency
        non_empty_sessions = [session_key for session_key, df_raw in sessions.items() if not df_raw.empty]
        filtered_sessions[subject] = non_empty_sessions
        total_found += len(non_empty_sessions)
      
        if not filtered_sessions[subject]:
            print(f"No sessions found for {subject}.")
  
    if total_found == 0:
        print("No sessions found for specified subjects.")
  
    #display( filtered_sessions)
    return filtered_sessions
# Call the function (only uses subjects; returns session lists)
#sessions = filter_sessions_by_date(data, subjects)

