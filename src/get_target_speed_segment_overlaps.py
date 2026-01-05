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

#overlap with target segmented (unshifted)
def get_target_speed_segment_overlaps(df_segmented, target_segments):
    """
    Compute overlaps between target segments and speed segments.
    Returns: Dict like {1: [1, 2], 2: [3]} – target ID to list of speed IDs.
    """
    if isinstance(target_segments, list):
        if not target_segments:
            print("Error: Target segments list is empty.")
            return {}
        target_segments = pd.DataFrame(target_segments)

    if target_segments.empty:
        print("Error: Target segments DataFrame is empty.")
        return {}

    if 'segment_id' not in df_segmented.columns:
        print("Error: 'segment_id' column missing in df_segmented.")
        return {}

    overlaps = {}
    for _, target in target_segments.iterrows():
        seg_id = target['segment_id']
        start_idx = target['start_idx']
        end_idx = target['end_idx']

        if start_idx >= end_idx:
            print(f"Warning: Invalid indices for target {seg_id}")
            continue

        try:
            overlapping_mask = df_segmented.iloc[start_idx:end_idx]
            overlapping_segments = sorted([int(seg) for seg in overlapping_mask['segment_id'].unique() if seg != -1])
            overlaps[seg_id] = overlapping_segments
        except IndexError:
            print(f"Error: Index out of bounds for target {seg_id}")
            continue

    # Print summary
    print("Target segment overlaps with speed segments:")
    for seg_id in sorted(overlaps.keys()):
        print(f"target segment {seg_id} consists of speed segments {overlaps[seg_id]}")

    return overlaps

