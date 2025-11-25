#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pandas as pd
import numpy as np
from target_segments import target_segments
from calculate_metrics import calculate_metrics

RETURN_DIRECTION_MAP = {
    'Forward': 'Backward',
    'Backward': 'Forward',
    'Right': 'Left',
    'Left': 'Right',
    'Forward-Right': 'Backward-Left',
    'Backward-Left': 'Forward-Right',
    'Forward-Left': 'Backward-Right',
    'Backward-Right': 'Forward-Left'
}

def movement_accuracy_analysis_per_segment(df_with_metrics, mask_no_movement, segments_df):
    """
    Per-segment direction analysis USING intended direction + phase logic:
        - Out phase  → expected_micro = intended direction
        - Return phase → expected_micro = RETURN_DIRECTION_MAP[intended direction]
    
    Computes ONLY the metrics for frames where actual_micro_direction == expected_micro.
    """
    results = []
    
    for _, seg in segments_df.iterrows():
        segment_id = seg['segment_id']
        start, end = int(seg['start_idx']), int(seg['end_idx'])

        # Intended direction from segment table
        intended_dir = seg['direction']
        phase = seg['Phase']

        # Slice segment frames
        seg_df = df_with_metrics.iloc[start:end].copy()
        seg_mask_no_move = mask_no_movement.iloc[start:end]

        # Keep movement-only frames
        movement_mask = ~seg_mask_no_move
        seg_movement_df = seg_df[movement_mask]

       
        if phase == 'Out':
            expected_micro = intended_dir
        elif phase == 'Return':
            expected_micro = RETURN_DIRECTION_MAP.get(intended_dir, None)
        else:
            expected_micro = None

        # If we cannot determine expected direction → empty result
        if expected_micro is None:
            results.append({
                'segment_id': segment_id,
                'intended_direction': expected_micro,
                'movement_count_in_intended_direction': 0,
                'duration_in_intended_direction': 0,
                'duration_percentage_in_intended_direction': 0,
                'displacement_in_intended_direction': 0,
                'displacement_percentage_in_intended_direction': 0
            })
            continue
        
        # Filter movement frames to ONLY frames matching expected micro-direction
        seg_expected_df = seg_movement_df[seg_movement_df['direction'] == expected_micro]

        # total duration and displacement of movement frames
        total_movement_duration = seg_movement_df['duration'].sum()
        total_displacement = seg_movement_df['displacement'].sum()

        movement_count = len(seg_expected_df)
        duration = seg_expected_df['duration'].sum()
        displacement = seg_expected_df['displacement'].sum()

        percent_time = (duration / total_movement_duration * 100) if total_movement_duration > 0 else 0
        percent_displacement = (displacement / total_displacement * 100) if total_displacement > 0 else 0

        results.append({
            'segment_id': segment_id,
            'intended_direction': expected_micro,
            'movement_count_in_intended_direction': movement_count,
            'duration_in_intended_direction': round(duration, 3),
            'duration_percentage_in_intended_direction': round(percent_time, 2),
            'displacement_in_intended_direction': round(displacement, 3),
            'displacement_percentage_in_intended_direction': round(percent_displacement, 2)
        })

    return pd.DataFrame(results)
    

#summary_example = movement_accuracy_analysis_per_segment(df_with_metrics, mask_no_movement, segments_df)
#display(summary_example)

