#!/usr/bin/env python
# coding: utf-8

# In[4]:


import pandas as pd
import numpy as np
import math
from coordinate_directions import COORDINATE_DIRECTIONS
def target_segments(df,filename=None):
### Check Origin and Target Flags from CSV and Convert to Segment --> TARGET BASED SEGMENT 
# return  seg_id, start idx, end idx , subtype in a df  [this df is passed to (compute_target_segments)]
    df = df.copy()

    # assigning origin based on the input file 
    origin_x, origin_y = (0.0, 0.0) if "ab" in filename.lower() else (0.0, 23.0)
    
    if 'target_reached' not in df.columns or 'origin_reached' not in df.columns:
        return pd.DataFrame(columns=['segment_id', 'start_idx', 'end_idx', 'subtype'])
    
    events = df[df['target_reached'] | df['origin_reached']]
    if events.empty:
        return pd.DataFrame(columns=['segment_id', 'start_idx', 'end_idx', 'subtype'])
    
    # Extract event details 
    event_indices = events.index.tolist()
    event_types = np.where(events['target_reached'], 'target', 'origin').tolist()
    
    # loop over the lists
    
    segments = []  #segments list 
    segment_id = 1
    segment_start = 0  # Start from beginning
    last_event_type = None
    last_direction = None
    
    for i, (idx, event_type) in enumerate(zip(event_indices, event_types)):
        if event_type == 'origin':
            if last_event_type == "target" and segment_start is not None:
                # Target to origin segment
                phase = "Return"
                direction = last_direction
                subtype = f"{last_direction} to origin"
                segments.append({
                    "segment_id": segment_id,
                    "start_idx": segment_start,
                    "end_idx": idx,
                    #"subtype": subtype,
                    "direction": direction,
                    "Phase": phase,
                })
                segment_id += 1
            # Prepare for next origin-to-target
            segment_start = idx + 1
            last_event_type = "origin"
        elif event_type == 'target':
            # Get target position
            target_x = df.at[idx, 'x']
            target_y = df.at[idx, 'y']
            
            # Find closest direction by Euclidean distance
            min_dist = float('inf')
            closest_dir = 'unknown'
            for coord, direction in COORDINATE_DIRECTIONS.items():
                fixed_x, fixed_y = coord
                dist = math.sqrt((target_x - fixed_x)**2 + (target_y - fixed_y)**2)
                if dist < min_dist:
                    min_dist = dist
                    closest_dir = direction
            last_direction = closest_dir
            
            if last_event_type == "origin" and segment_start is not None:
                # Origin to target segment
                phase = "Out"
                direction = last_direction
                subtype = f"origin to {last_direction}"
                segments.append({
                    "segment_id": segment_id,
                    "start_idx": segment_start,
                    "end_idx": idx,
                    #"subtype": subtype,
                    "direction": direction,
                    "Phase":phase
                })
                segment_id += 1
            # Prepare for return after target
            segment_start = idx + 1
            last_event_type = "target"
    
    segments_df = pd.DataFrame(segments)
    #print(segments_df)
    return segments_df

# For testing call
#segments_df = target_segments(df)

