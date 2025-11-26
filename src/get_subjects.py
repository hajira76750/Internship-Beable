#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
def get_subjects(data, conditions=None):
    """
    filters subjects from the dataset using name or metadata conditions.
    INPUT:
    - data: dict (global dataset with subject keys)
    - conditions: {'age': lambda x: x > 25} for metadata)
    OUTPUT:
    - subjects_list: list of str (filtered subject names, sorted)
    """
    
    all_subjects = sorted(list(data.keys()))
    #print(f"Available subjects: {all_subjects}")
    
    if conditions is None:
        subjects_list = all_subjects
    else:
        subjects_list = all_subjects.copy()
        
        # Apply name filters first
        for key, value in conditions.items():
            if key == 'name':
                # Exact match
                subjects_list = [s for s in subjects_list if s == value]
                print(f"Filtered subjects by exact name: {value} -> {subjects_list}")
            elif key == 'name_contains':
                # Partial match (case-insensitive)
                subjects_list = [s for s in subjects_list if value.lower() in s.lower()]
                print(f"Filtered subjects by name contains: {value} -> {subjects_list}")
        
        # Apply metadata filters (skip name keys)
        for key, value in conditions.items():
            if key not in ['name', 'name_contains']:
                filtered = []
                for s in subjects_list:
                    if s not in data:
                        continue
                    subject_data = data[s]
                    metadata = subject_data['metadata']
                    
                    if key in metadata:
                        meta_val = metadata[key]
                        if callable(value):
                            if value(meta_val):
                                filtered.append(s)
                        elif meta_val == value:
                            filtered.append(s)
                subjects_list = filtered
                print(f"Filtered subjects by metadata '{key}': {value} -> {subjects_list}")
        
        if not subjects_list:
            raise ValueError(f"No subjects match conditions. Available: {all_subjects}")
    
    print(f"Selected subjects: {subjects_list}")
    return subjects_list

#conditions = {'name': 'Bhaskar A'}  
#conditions = {'Age': lambda x: x == 55}
#subjects = get_subjects(data, conditions)
#print(subjects)

