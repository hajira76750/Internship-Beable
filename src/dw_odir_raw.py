#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from get_subjects import get_subjects
from process_sessions import process_sessions

def dw_odir_raw(all_summaries, subjects_list):
    """
    Concatenates directional summaries into a single master DataFrame for the pipeline.
    INPUT:
    - all_summaries: list of pd.DataFrame (from process_session_pipeline)
    - subjects_list
    
    OUTPUT:
    - df1
    """
    if not all_summaries:
        print(f"No directional summaries available for selected subjects: {subjects_list}.")
        return pd.DataFrame()
    
    # Validate enrichment (optional: ensure all have subject/date columns)
    for i, summary in enumerate(all_summaries):
        if 'processed_subject' not in summary.columns or 'processed_date' not in summary.columns:
            print(f"Warning: Summary {i} missing enrichment columns; skipping append.")
            continue
    
    # Concatenate
    df1 = pd.concat(all_summaries, ignore_index=True)
    
    # Set pandas display options (global, but scoped here)
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
    
    #print(f"\n{'='*50} Master Directional Summary for Subjects {subjects_list} {'='*50}")
    #display(df1)
    
    return df1
#dw_odir_raw(all_summaries, subjects)

