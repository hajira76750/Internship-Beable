#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def plot_trajectory(df,frame_step: int | None = None,title: str = "Movement Trajectory ", width: int = 900, height: int = 600):
   
    """
    Plot an animated trajectory using metrics from a DataFrame.
    Automatically computes metrics via calculate_metrics if necessary.
    """
    df_work = df
    df_work['cumulative_distance'] = df_work['displacement'].cumsum()
    # Extract columns 
    x = df_work['x'].to_numpy(dtype=np.float64)
    y = df_work['y'].to_numpy(dtype=np.float64)
    t = df_work['time_counter'].to_numpy(dtype=np.float64)
    velocity = df_work['speed'].fillna(0).to_numpy(dtype=np.float64)
    distance = df_work['cumulative_distance'].fillna(0).to_numpy(dtype=np.float64)
    direction = df_work['direction'].fillna("").astype(str).to_numpy(dtype=str)
    
    customdata = np.column_stack((t, velocity, distance, direction))
    hover_template = (
        "Time: %{customdata[0]:.2f}s<br>"
        "Vel: %{customdata[1]:.2f} cm/s<br>"
        "Dist: %{customdata[2]:.2f} cm<br>"
        "Dir: %{customdata[3]}"
    )
    
    if frame_step is None:
        frame_step = max(1, len(t) // 80)
    
    # Frames
    frames = [
        go.Frame(
            data=[
                go.Scatter(
                    x=x[:i + 1], y=y[:i + 1], mode="lines+markers",
                    line=dict(width=3, color="#1f77b4"),
                    marker=dict(size=6, color="#e74c3c"),
                    customdata=customdata[:i + 1], hovertemplate=hover_template, name="Path",
                )
            ],
            layout=go.Layout(
                annotations=[
                    dict(
                        x=0.02, y=0.98, xref="paper", yref="paper",
                        text=f"<b>Elapsed: {t[i]:.2f} s</b>", showarrow=False,
                        font=dict(size=14), bgcolor="rgba(255,255,255,0.85)",
                        bordercolor="black", borderwidth=1,
                    )
                ]
            ),
        )
        for i in range(0, len(t), frame_step)
    ]
    
    x_range = [x.min() - 1, x.max() + 1]
    y_range = [y.min() - 1, y.max() + 1]
    
    # Figure
    fig = go.Figure(
        data=[
            go.Scatter(
                x=[x[0]], y=[y[0]], mode="markers",
                marker=dict(size=9, color="#e74c3c"),
                customdata=customdata[:1], hovertemplate=hover_template, name="Start",
            )
        ],
        layout=go.Layout(
            title=title,
            xaxis=dict(title="X (cm)", range=x_range),
            yaxis=dict(title="Y (cm)", range=y_range),
            width=width, height=height, hovermode="closest",
            updatemenus=[
                dict(
                    type="buttons", direction="left", x=0.0, y=1.15, showactive=False,
                    buttons=[
                        dict(label="Play", method="animate",
                             args=[None, dict(frame=dict(duration=80, redraw=True),
                                              fromcurrent=True, mode="immediate")]),
                        dict(label="Pause", method="animate",
                             args=[None, dict(frame=dict(duration=0, redraw=False), mode="immediate")]),
                        dict(label="Reset", method="animate",
                             args=[None, dict(frame=dict(duration=0, redraw=True), mode="immediate")]),
                    ],
                )
            ],
            annotations=[
                dict(
                    x=0.02, y=0.98, xref="paper", yref="paper",
                    text="<b>Elapsed: 0.00 s</b>", showarrow=False,
                    font=dict(size=14), bgcolor="rgba(255,255,255,0.85)",
                    bordercolor="black", borderwidth=1,
                )
            ],
        ),
        frames=frames,
    )
    
    fig.show()
    return fig
#fig = plot_trajectory(df_with_metrics, title=f"Trajectory – {filename}")