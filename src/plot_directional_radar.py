#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from direction_categories import DIRECTION_CATEGORIES
def plot_directional_radar(summary_table, *metrics):
    """
    Simple radar plot for one metric across directions.
    """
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
    for metric in metrics:
        values = summary_table.set_index('direction').loc[directions, metric].values
   
        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=directions,
            fill='toself',
            name=metric,
            line_color='blue'
        ))
        unit = units.get(metric, '')
        #max_r = np.max(values)
        #radial_range = [0, max_r * 1.1] if max_r > 0 else [0, 1]
        fig.update_layout(
            width=500,
            height=500,
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    #range=radial_range,
                    tickangle=0
                ),
                angularaxis=dict(
                    rotation=90,  
                    direction='clockwise'
                )
            ),
            showlegend=True,
            title=f"Radar: {metric}{unit} by Direction"
        )
       
        fig.show()

# Example usage 
#plot_directional_radar(summary_table, 'total_duration', 'total_distance', 'avg_speed','no_movement_count')

