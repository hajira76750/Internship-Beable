#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
import pandas as pd  # If needed for any DF ops, but not here

def get_subjects(data, conditions=None):
    """
    Filters subjects dynamically.
    
    New behavior:
    - If exactly one condition and value is a list → returns [list1, list2, ...]
      where each inner list contains subjects matching one value from the input list.
    - Otherwise → returns single sorted list of all matching subjects.
    """
    all_subjects = sorted(data.keys())
    
    if conditions is None or not conditions:
        print(f"No conditions → returning all {len(all_subjects)} subjects")
        return [all_subjects]  # Wrapped for consistency
    
    # Split case: single condition with list → [list1, list2, ...]
    if len(conditions) == 1:
        key, values = next(iter(conditions.items()))
        if isinstance(values, (list, tuple, set)) and len(values) > 1:
            result_lists = []
            for val in values:
                temp_cond = {key: val}
                matched = get_subjects(data, temp_cond)  # Recursive → gets [[...]] or [...]
                # Unwrap to inner list (handle empty)
                inner = matched[0] if isinstance(matched, list) and len(matched) > 0 else []
                result_lists.append(sorted(inner))  # Sort each
            print(f"Split by '{key}' → {len(result_lists)} lists: {[len(l) for l in result_lists]} subjects each")
            return result_lists
    
    # Normal mode: apply filters sequentially → single list
    subjects_list = all_subjects.copy()
    print(f"Starting with {len(subjects_list)} subjects")
    
    for key, value in conditions.items():
        filtered = []
        
        if key == 'name':
            target_names = [value] if isinstance(value, str) else value
            target_names = [str(n).strip().lower() for n in target_names]  # Lower for case-insens
            for s in subjects_list:
                if str(s).strip().lower() in target_names:
                    filtered.append(s)
            print(f"Filtered by exact name(s) {target_names} → {len(filtered)} subjects")
            
        elif key == 'name_contains':
            pattern = str(value).lower()
            for s in subjects_list:
                if pattern in str(s).lower():
                    filtered.append(s)
            print(f"Filtered by name contains '{value}' → {len(filtered)} subjects")
            
        else:
            # Metadata filter (FIXED: Case-insensitive + strip for matching)
            for s in subjects_list:
                if s not in data:
                    continue
                metadata = data[s].get('metadata', {})
                if key not in metadata:
                    continue  # Skip if key missing
                
                meta_val = str(metadata[key]).strip().lower()  # Normalize: str, strip, lower
                
                if isinstance(value, (list, tuple, set)):
                    target_vals = [str(v).strip().lower() for v in value]  # Normalize targets
                    if meta_val in target_vals:
                        filtered.append(s)
                elif callable(value):
                    # For lambdas, pass original meta_val (not lowered)
                    orig_meta = metadata[key]
                    if value(orig_meta):
                        filtered.append(s)
                else:
                    target = str(value).strip().lower()
                    if meta_val == target:
                        filtered.append(s)
        
        subjects_list = filtered
        
        if not subjects_list:
            print(f"After filtering by '{key}': {value} → No subjects left! Available subjects: {all_subjects}")
            print("Debug: Sample metadata for first subject:", data[all_subjects[0]].get('metadata', {}).get(key, 'MISSING'))
            return []  # No raise—just return empty (add raise if you want)
    
    print(f"Final selected subjects ({len(subjects_list)}): {subjects_list}")
    return [subjects_list]  # Wrapped

