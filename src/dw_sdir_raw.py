#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from get_subjects import get_subjects
from process_sessions import process_sessions


#new
def dw_sdir_raw(group_results, data):
    """
    Concatenates segment summaries into master DataFrames for each group, merging subject-specific metadata up to 'ARAT_T4'.
    
    INPUT:
    - group_results: list[tuple[list[pd.DataFrame], list[pd.DataFrame]]] 
      (from process_sessions: outer list = groups, inner tuple = (all_summaries, all_segment_summaries) per group)
    - data: global dataset (for metadata merging)
   
    OUTPUT:
    - master_segments_list: list[pd.DataFrame] — one concatenated + metadata-merged segment DF per group
    """
    if not group_results:
        print("No group results available.")
        return []
    
    master_segments_list = []
    
    for group_idx, (_, all_segment_summaries) in enumerate(group_results):  # Ignore summaries
        print(f"\n{'='*60}")
        print(f"Processing Master Segment Tables for Group {group_idx + 1}")
        print(f"{'='*60}")
        
        if not all_segment_summaries:
            print(f"Group {group_idx + 1}: No segment summaries available.")
            master_segment_df = pd.DataFrame()
        else:
            # Concatenate first
            df2 = pd.concat(all_segment_summaries, ignore_index=True)
            
            if df2.empty:
                print(f"Group {group_idx + 1}: Concatenated df2 is empty.")
                master_segment_df = pd.DataFrame()
            else:
                # Extract subjects from this group's data (no need for separate subjects_list)
                subjects_list = df2['processed_subject'].unique().tolist()
                
                # Metadata DataFrame (limit to keys up to 'ARAT_T4')
                metadata_dict = {}
                for subject in subjects_list:
                    if subject in data:
                        metadata = data[subject]['metadata']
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
                    print(f"Group {group_idx + 1}: No metadata available; skipping addition.")
                else:
                    metadata_df = pd.DataFrame.from_dict(metadata_dict, orient='index')
                   
                    # Add relevant metadata columns to df2, mapping by 'processed_subject'
                    for key in metadata_df.columns:
                        if key in df2.columns:
                            print(f"Warning: Metadata key '{key}' already exists in df2 for Group {group_idx + 1}; skipping to avoid overwrite.")
                            continue
                        df2[key] = df2['processed_subject'].map(metadata_df[key])
                
                master_segment_df = df2
        
        # Set pandas display options
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        
        # Display master segment (head(20) as in old code)
        if not master_segment_df.empty:
            subjects_in_group = master_segment_df['processed_subject'].unique().tolist()
            print(f"\n{'='*50} Master Segments Summary for Group {group_idx + 1} (Subjects: {subjects_in_group}) {'='*50}")
            display(master_segment_df.head(20))
        else:
            print(f"Group {group_idx + 1}: No valid segment summaries to display.")
        
        master_segments_list.append(master_segment_df)
    
    print(f"\nSegment aggregation complete: {len(master_segments_list)} groups processed.")
    return master_segments_list

# Example usage in pipeline
# Assuming 'group_results' from process_sessions
#master_segments_list = dw_sdir_raw(group_results, data)