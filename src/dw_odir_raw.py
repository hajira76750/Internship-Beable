#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from get_subjects import get_subjects
from process_sessions import process_sessions

#new
def dw_odir_raw(group_results):
    """
    Concatenates directional summaries into master DataFrames for each group in the pipeline.
    
    INPUT:
    - group_results: list[tuple[list[pd.DataFrame], list[pd.DataFrame]]] 
      (from process_sessions: outer list = groups, inner tuple = (all_summaries, all_segment_summaries) per group)
   
    OUTPUT:
    - master_summaries_list: list[pd.DataFrame] — one concatenated summary DF per group
    """
    if not group_results:
        print("No group results available.")
        return []
    
    master_summaries_list = []
    
    for group_idx, (all_summaries, _) in enumerate(group_results):  # Ignore segments
        print(f"\n{'='*60}")
        print(f"Processing Master Directional Tables for Group {group_idx + 1}")
        print(f"{'='*60}")
        
        if not all_summaries:
            print(f"Group {group_idx + 1}: No directional summaries available.")
            master_summary_df = pd.DataFrame()
        else:
            # Validate enrichment (ensure all have subject/date columns)
            valid_summaries = []
            for i, summary in enumerate(all_summaries):
                if 'processed_subject' not in summary.columns or 'processed_date' not in summary.columns:
                    print(f"Warning: Summary {i} in Group {group_idx + 1} missing enrichment columns; skipping append.")
                    continue
                valid_summaries.append(summary)
            
            # Concatenate valid ones
            master_summary_df = pd.concat(valid_summaries, ignore_index=True) if valid_summaries else pd.DataFrame()
        
        # Set pandas display options
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        
        # Display master summary
        if not master_summary_df.empty:
            subjects_in_group = master_summary_df['processed_subject'].unique().tolist()
            print(f"\n{'='*50} Master Directional Summary for Group {group_idx + 1} (Subjects: {subjects_in_group}) {'='*50}")
            display(master_summary_df)
        else:
            print(f"Group {group_idx + 1}: No valid directional summaries to display.")
        
        master_summaries_list.append(master_summary_df)
    
    print(f"\nDirectional aggregation complete: {len(master_summaries_list)} groups processed.")
    return master_summaries_list

#master_summaries_list = dw_odir_raw(group_results)