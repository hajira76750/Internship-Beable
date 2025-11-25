#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from get_subjects import get_subjects
from process_sessions import process_sessions


def dw_sdir_raw(all_segment_summaries, data, subjects_list):
    """
    Concatenates segment summaries into a DataFrame, merging subject-specific metadata up to 'ARAT_T4'.
    
    OUTPUT:
    - df2: pd.DataFrame (concatenated + metadata merged; reset index, full columns displayed)
    """
    if not all_segment_summaries:
        print(f"No segment summaries available for selected subjects: {subjects_list}.")
        return pd.DataFrame()
    
    # Concatenate first
    df2 = pd.concat(all_segment_summaries, ignore_index=True)
    
    if df2.empty:
        print("Concatenated df2 is empty.")
        return df2
    
    # Build metadata DataFrame for selected subjects (rows: subjects, columns: keys)
    metadata_dict = {}
    for subject in subjects_list:
        if subject in data:
            metadata = data[subject]['metadata']
            # Limit to keys up to 'ARAT_T4'
            metadata_keys_ordered = list(metadata.keys())
            try:
                cutoff_index = next(i for i, key in enumerate(metadata_keys_ordered) if key == 'ARAT_T4')
                relevant_metadata = {k: metadata[k] for k in metadata_keys_ordered[:cutoff_index + 1]}
            except StopIteration:
                print(f"Warning: 'ARAT_T4' not found in metadata for '{subject}'; adding all keys.")
                relevant_metadata = metadata
            metadata_dict[subject] = relevant_metadata
        else:
            print(f"Warning: Metadata for '{subject}' not found in data.")
    
    if not metadata_dict:
        print("No metadata available; skipping addition.")
    else:
        metadata_df = pd.DataFrame.from_dict(metadata_dict, orient='index')
        
        # Add relevant metadata columns to df2, mapping by 'processed_subject'
        for key in metadata_df.columns:
            if key in df2.columns:
                print(f"Warning: Metadata key '{key}' already exists in df2; skipping to avoid overwrite.")
                continue
            df2[key] = df2['processed_subject'].map(metadata_df[key])
    
    # Set pandas display options
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
    
    #print(f"\n{'='*50} Master Segments Summary  for Subjects {subjects_list} {'='*50}")
    #display(df2)
    
    return df2

#dw_sdir_raw=dw_sdir_raw(all_segment_summaries, data, subjects)

