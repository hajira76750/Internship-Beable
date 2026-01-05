#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from matplotlib import cm, pyplot as plt
import scipy.signal as signal
from scipy.signal import savgol_filter, find_peaks, peak_widths
from typing import Dict, List, Optional, Any
from itertools import cycle


#adjust target indices
def adjust_target_end_indices(df_segmented: pd.DataFrame, target_segments: pd.DataFrame, peaks: Optional[Dict[int, int]] = None,speed_type: str = 'general'  ) -> List[Dict[str, Any]]:
    """
    Adjusts the start_idx and end_idx of each target segment sequentially to avoid overlaps and assign full speed segments
    Parameters:
    - df_segmented: pd.DataFrame with 'segment_id' column (speed segments) and sequential row indices starting from 0.
    - target_segments: pd.DataFrame with 'segment_id', 'start_idx', 'end_idx' columns (and optionally 'subtype').
    - peaks:dict of speed seg_id to peak index (from segmentation triplets).
    - speed_type: Optional str for speed variant ('smoothed', 'detrended', or 'general'); currently unused but extensible.
    Returns: Updated list of dicts with modified 'start_idx' and 'end_idx' for each entry.
    """

    # Validate inputs
    required_cols = ['segment_id', 'start_idx', 'end_idx']
    missing = [col for col in required_cols if col not in target_segments.columns]
    if missing:
        print(f"Missing columns in target_segments: {missing}")
        return []

    target_segments = target_segments.copy().to_dict('records')
    if not target_segments:
        print("No target segments to adjust.")
        return []

    # Sort by start_idx to process sequentially
    target_segments = sorted(target_segments, key=lambda t: t.get('start_idx', 0))

    # Validate df_segmented
    if 'segment_id' not in df_segmented.columns:
        print("Error: 'segment_id' column missing in df_segmented.")
        return target_segments

    # Extract speed segment info: dict of seg_id -> (start_idx, end_idx)
    speed_segs = sorted([seg for seg in df_segmented['segment_id'].unique() if seg != -1])
    speed_info = {}
    for seg in speed_segs:
        mask = df_segmented['segment_id'] == seg
        if mask.any():
            start_idx = df_segmented.loc[mask].index.min()
            end_idx = df_segmented.loc[mask].index.max()
            speed_info[seg] = (int(start_idx), int(end_idx))  # Ensure int for consistency

    # Adjustment logic
    assigned = set()
    previous_end = -1
    is_first = True

    for target in target_segments:
        original_start = target.get('start_idx')
        original_end = target.get('end_idx')
        if original_start is None or original_end is None or original_start >= original_end:
            print(f"Skipping invalid target segment {target.get('segment_id', 'unknown')}")
            continue

        # Set current_start: 1 for first, or after previous_end
        if is_first:
            current_start = 0  # Adjusted to 0-based indexing for generality
            is_first = False
        else:
            current_start = max(int(original_start), previous_end + 1)

        temp_end = int(original_end)

        # Find candidate speed segments that overlap [current_start, temp_end] and are unassigned
        candidates = []
        for seg, (seg_start, seg_end) in speed_info.items():
            if seg in assigned:
                continue
            if seg_start > temp_end or seg_end < current_start:
                continue  # No overlap

            overlap_start = max(seg_start, current_start)
            overlap_end = min(seg_end, temp_end)
            if overlap_start > overlap_end:
                continue
            overlap_len = overlap_end - overlap_start + 1
            speed_len = seg_end - seg_start + 1
            percent_overlap = overlap_len / speed_len

            include = percent_overlap > 0.5  # Majority overlap threshold

            # Extension logic for partials at end (generalized; could vary by speed_type if needed)
            if seg_end > temp_end and seg_start >= current_start:
                if peaks and seg in peaks and peaks[seg] <= temp_end:
                    include = True  # Peak within current end
                elif overlap_len > 20:  # Arbitrary threshold for significant overlap
                    include = True
                # Future: elif speed_type == 'detrended' and some_condition: include = True

            if include:
                candidates.append(seg)

        if candidates:
            candidates.sort()  # Maintain sequential order
            min_start = min(speed_info[seg][0] for seg in candidates)
            max_end = max(speed_info[seg][1] for seg in candidates)
            target['start_idx'] = min(current_start, min_start)
            target['end_idx'] = max_end
            # Optional: print(f"Adjusted {speed_type} target segment {target.get('segment_id', 'unknown')}: [{original_start}, {original_end}] -> [{target['start_idx']}, {target['end_idx']}] with speeds {candidates}")
            for seg in candidates:
                assigned.add(seg)
            previous_end = max_end
        else:
            # Fallback: Use adjusted start and original end
            print(f"No candidates for {speed_type} target {target.get('segment_id', 'unknown')}; keeping [{current_start}, {original_end}]")
            target['start_idx'] = current_start
            target['end_idx'] = original_end
            previous_end = max(original_end, previous_end)

    print(f"All {speed_type} target segments adjusted.")
    return target_segments

