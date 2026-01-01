#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from direction_categories import DIRECTION_CATEGORIES
_ALL_FIGS = []
def plot_directional_radar(summary_table, *metrics,collect_only=False):
    """Your function – unchanged behaviour + automatic PDF with 4 plots per page"""
    global _ALL_FIGS
    PRETTY_NAMES = {
        'movement_count': 'Movement Count',
        'total_duration': 'Duration',
        'total_distance': 'Distance',
        'avg_speed': 'Average Speed',
        'avg_acceleration': 'Average Acceleration',
        'avg_jerk': 'Average Jerk',
        'reaction_time': 'Reaction Time',
        'no_movement_percentage': 'No-Movement Percentage',
        # add more here if needed
    }       

    units = {
        'movement_count': '',
        'total_duration': ' (seconds)',
        'total_distance': ' (cm)',
        'avg_speed': ' (cm/s)',
        'avg_acceleration': '(cm/s²)',
        'avg_jerk': '(cm/s³)',
        'reaction_time': '(seconds)',
        'no_movement_percentage': ''
    }
    directions = DIRECTION_CATEGORIES
    #fig = go.Figure()
    for metric in metrics:
        values = summary_table.set_index('direction').loc[directions, metric].values

        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=directions,
            fill='toself',
            name=metric,
            line_color='deepskyblue',
            fillcolor='rgba(135,206,250,0.3)'
        ))

        unit = units.get(metric, '')
        nice_name = PRETTY_NAMES.get(metric, metric.replace('_', ' ').title())
        fig.update_layout(
            width=600,
            height=600,
            polar=dict(
                radialaxis=dict(visible=True, tickangle=0),
                angularaxis=dict(rotation=90, direction='clockwise')
            ),
            #title=dict(text=f"{nice_name}", x=0.5),
            margin=dict(t=80, b=80)
        )
        # Add common "session" title below the radar plot as an annotation
        fig.add_annotation(
            text="Session Analysis",
            xref="paper",
            yref="paper",
            x=0.5,
            y=-0.15,  # Positions it below the plot (adjust y if needed)
            showarrow=False,
            font=dict(size=18, family="Arial", color="black"),
            align="center"
        )
        _ALL_FIGS.append(fig)

        if not collect_only:
            fig.show()    
    return fig                
        