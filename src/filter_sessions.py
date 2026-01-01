#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from get_subjects import get_subjects

def filter_sessions(data, groups):
    """
    Filters sessions for groups of subjects, where groups is a list of lists of subject names.
    
    INPUT:
    - data: dict (global dataset)
    - groups: list[list[str]] (from get_subjects: outer list = groups, inner = subjects per group)
    
    OUTPUT:
    - filtered_sessions: list[dict[str, list[str]]] 
      - Each outer item = one group
      - Inner dict = {subject: [session_keys]} for subjects in that group
      - Collects only non-empty session keys (filenames)
    """
    result = []
    total_found = 0
    
    for i, subjects_list in enumerate(groups):
        if not subjects_list:
            print(f"Group {i+1}: Empty subjects list → skipping")
            result.append({})
            continue
        
        group_sessions = {s: [] for s in subjects_list}
        group_found = 0
        
        for subject in subjects_list:
            if subject not in data:
                print(f"Warning: Subject '{subject}' not found in group {i+1}.")
                continue
            
            subject_data = data[subject]
            sessions = subject_data.get('Sessions', {})
            
            # List comprehension for non-empty sessions
            non_empty_sessions = [session_key for session_key, df_raw in sessions.items() if not df_raw.empty]
            group_sessions[subject] = non_empty_sessions
            group_found += len(non_empty_sessions)
            
            if not non_empty_sessions:
                print(f"No sessions found for {subject} in group {i+1}.")
        
        result.append(group_sessions)
        total_found += group_found
        
        if group_found == 0:
            print(f"Group {i+1} ({len(subjects_list)} subjects): No sessions found.")
        else:
            print(f"Group {i+1} ({len(subjects_list)} subjects): Found {group_found} sessions")
        
        # Display this group's sessions
        display(group_sessions)
    
    if total_found == 0:
        print("No sessions found across all groups.")
    
    return result

# Example usage in pipeline
#sessions_groups = filter_sessions(data, result)


