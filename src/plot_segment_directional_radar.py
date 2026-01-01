#!/usr/bin/env python
# coding: utf-8
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from direction_categories import DIRECTION_CATEGORIES
_FIGS=[]
def plot_segment_directional_radar(one_row_per_segment, *metrics,collect_only=False):
    """
    Updated to generate separate radar plots for 'Out' and 'Return' phases across 8 directions.
    For each metric, creates two plots: one for all 'Out' segments (aggregated by direction),
    and one for all 'Return' segments (aggregated by direction).
    
    Assumes 'one_row_per_segment' has columns: 'direction' (lowercased, e.g., 'forward', 'forward left'),
    'Phase' ('Out' or 'Return'), and the metric columns.
    Directions are ordered clockwise for consistent radar layout.
    """
    # Define the 8 directions in clockwise order (lowercased, space-separated)
    global _FIGS
    created_figures = []
    direction_order = DIRECTION_CATEGORIES

    PRETTY_NAMES = {
        'movement_count': 'Movement Count',
        'total_duration': 'Duration',
        'total_distance': 'Distance',
        'distance': 'Distance',                    
        'avg_speed': 'Average Speed',
        'peak_speed': 'Peak Speed',
        'avg_acceleration': 'Average Acceleration',
        'avg_jerk': 'Average Jerk',
        'reaction_time': 'Reaction Time',
        'no_movement_percentage': 'No-Movement %',
        'smoothness': 'Smoothness',
        # add more if needed
    }

    UNITS = {
        'movement_count': '',
        'total_duration': ' (s)',
        'total_distance': ' (cm)',
        'distance': ' (cm)',                        # new
        'avg_speed': ' (cm/s)',
        'peak_speed': ' (cm/s)',
        'avg_acceleration': ' (cm/s²)',
        'avg_jerk': ' (cm/s³)',
        'reaction_time': ' (s)',
        'no_movement_percentage': ' (%)',
        'smoothness': '',
    }
    
    for metric in metrics:
        nice_name = PRETTY_NAMES.get(metric, metric.replace('_', ' ').title())
        unit = UNITS.get(metric, '')
        # Filter for 'Out' phase
        out_segments = one_row_per_segment[one_row_per_segment['phase'] == 'Out'].copy()
        if not out_segments.empty:
            # Aggregate metric values by direction (mean if multiple; assumes ~1 per dir)
            out_values = []
            for dir_name in direction_order:
                match = out_segments[out_segments['direction'] == dir_name]
                val = match[metric].mean() if not match.empty else 0.0
                out_values.append(val)
            
            # Create radar plot for Out
            max_r_out = np.max(out_values) if np.max(out_values) > 0 else 1
            fig_out = go.Figure()
            fig_out.add_trace(go.Scatterpolar(
                r=out_values,
                theta=direction_order,
                fill='toself',
                name=metric,
                line_color='blue'
            ))
            fig_out.update_layout(
                width=500,
                height=500,
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, max_r_out],
                        tickangle=0
                    ),
                    angularaxis=dict(
                        rotation=90,
                        direction='clockwise'
                    )
                ),
                showlegend=False,
                #title=f"<b>{nice_name}{unit}</b><br>Out Phase – by Direction"
            )
            fig_out.add_annotation(
                text="Out",
                xref="paper",
                yref="paper",
                x=0.5,
                y=-0.15,  # Positions it below the plot (adjust y if needed)
                showarrow=False,
                font=dict(size=18, family="Arial", color="black"),
                align="center"
            )
            
            
            #fig_out.show()
            _FIGS.append(fig_out)
            if not collect_only:
                fig_out.show()
            created_figures.append(fig_out)
        
        # Filter for 'Return' phase
        return_segments = one_row_per_segment[one_row_per_segment['phase'] == 'Return'].copy()
        if not return_segments.empty:
            # Aggregate metric values by direction (mean if multiple; assumes ~1 per dir)
            return_values = []
            for dir_name in direction_order:
                match = return_segments[return_segments['direction'] == dir_name]
                val = match[metric].mean() if not match.empty else 0.0
                return_values.append(val)
            
            # Create radar plot for Return
            max_r_return = np.max(return_values) if np.max(return_values) > 0 else 1
            fig_return = go.Figure()
            fig_return.add_trace(go.Scatterpolar(
                r=return_values,
                theta=direction_order,
                fill='toself',
                name=metric,
                line_color='red'  # Different color for Return to distinguish
            ))
            fig_return.update_layout(
                width=500,
                height=500,
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, max_r_return],
                        tickangle=0
                    ),
                    angularaxis=dict(
                        rotation=90,
                        direction='clockwise'
                    )
                ),
                showlegend=False,
                #title=f"<b>{nice_name}{unit}</b><br>Return Phase – by Direction"
            )
            fig_return.add_annotation(
                text="Return",
                xref="paper",
                yref="paper",
                x=0.5,
                y=-0.15,  # Positions it below the plot (adjust y if needed)
                showarrow=False,
                font=dict(size=18, family="Arial", color="black"),
                align="center"
            )
            
            #fig_return.show()
            _FIGS.append(fig_return)
            if not collect_only:
                fig_return.show()
            created_figures.append(fig_return)
    return created_figures
   

# Example usage (now plots 4 figures: 2 metrics x 2 phases)
#plot_segment_directional_radar(one_row_per_segment, 'no_movement_percentage', 'reaction_time')
# For distance: plot_segment_directional_radar(one_row_per_segment, 'distance')