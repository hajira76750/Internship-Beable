#!/usr/bin/env python
# coding: utf-8

# In[ ]:


from plotly.subplots import make_subplots
import xml.etree.ElementTree as ET
import base64
import re
import plotly.graph_objects as go
import pandas as pd
import numpy as np 



def create_animation(df_with_metrics, segments_df, muscle_csv_path="Muscle.csv",svg_path="renamed_muscles.svg",
    title: str = "Movement Trajectory & Muscle Activation", width: int = 1800, height: int = 800, frame_duration_ms: int = 80
):
    """
    Merged animation with trajectory (left) and muscle activation (right).
    Single Play/Pause button controls both animations simultaneously.
    """

    # ========== TRAJECTORY DATA PREPARATION ==========
    df = df_with_metrics.copy()
    df["cumulative_distance"] = df["displacement"].cumsum()

    x = df["x"].values
    y = df["y"].values
    t = df["time_counter"].values
    speed = df["speed"].fillna(0).values
    dist = df["cumulative_distance"].fillna(0).values
    direction = df["direction"].fillna("").astype(str).values

    customdata = np.column_stack((t, speed, dist, direction))
    hover_template = (
        "Time: %{customdata[0]:.2f}s<br>"
        "Speed: %{customdata[1]:.2f} cm/s<br>"
        "Distance: %{customdata[2]:.2f} cm<br>"
        "Direction: %{customdata[3]}"
    )

    # ========== MUSCLE DATA PREPARATION ==========
    data = df_with_metrics[['time_counter', 'direction']].copy()
    data['Phase'] = pd.NA

    if not segments_df.empty:
        for _, seg in segments_df.iterrows():
            start = seg['start_idx']
            end = min(seg['end_idx'] + 1, len(data))
            if start < len(data):
                data.iloc[start:end, data.columns.get_loc('Phase')] = seg['Phase']

    data['Phase'] = data['Phase'].fillna('Undefined')

    # Load and normalize Muscle.csv
    muscle_df = pd.read_csv(muscle_csv_path)
    muscle_df.columns = muscle_df.columns.str.strip()
    for col in muscle_df.select_dtypes(include='object').columns:
        muscle_df[col] = muscle_df[col].astype(str).str.strip()

    muscle_df['direction_norm'] = muscle_df['Direction'].apply(
        lambda x: ' '.join(str(x).strip().lower().title().split())
        if pd.notna(x) and str(x).lower() not in ['nan', ''] else ''
    )
    muscle_df['phase_norm'] = muscle_df['Phase'].apply(
        lambda x: str(x).strip().lower() if pd.notna(x) and str(x).lower() not in ['nan', ''] else ''
    )
    muscle_df['merge_key'] = list(zip(muscle_df['direction_norm'], muscle_df['phase_norm']))

    exclude_cols = {'Direction', 'Phase', 'direction_norm', 'phase_norm', 'merge_key'}
    muscle_columns = [c for c in muscle_df.columns if c not in exclude_cols]

    # Combine all muscles per row
    combined_muscles = []
    for _, row in muscle_df.iterrows():
        muscles = set()
        for col in muscle_columns:
            cell = str(row[col])
            if cell and cell.lower() not in ['nan', 'none', '']:
                parts = [p.strip() for p in cell.split('|') if p.strip()]
                muscles.update(parts)
        combined_muscles.append(', '.join(sorted(muscles)) if muscles else 'Not Defined')

    muscle_df['muscles_combined'] = combined_muscles
    muscle_mapping = dict(zip(muscle_df['merge_key'], muscle_df['muscles_combined']))

    # Map muscles to main data
    data['direction_norm'] = data['direction'].astype(str).apply(
        lambda x: ' '.join(x.strip().lower().title().split()) if pd.notna(x) else ''
    )
    data['phase_norm'] = data['Phase'].astype(str).str.strip().str.lower()
    data['merge_key'] = list(zip(data['direction_norm'], data['phase_norm']))
    data['muscles'] = data['merge_key'].map(muscle_mapping).fillna('Not Defined')

    df_with_phase = data[['time_counter', 'direction', 'Phase', 'muscles']].reset_index(drop=True)

    # ========== SVG PREPARATION ==========
    tree = ET.parse(svg_path)
    root = tree.getroot()
    viewbox = root.get("viewBox")
    vb = [0, 0, 1000, 1200] if not viewbox else [float(x) for x in viewbox.split()]
    vb_x, vb_y, vb_w, vb_h = vb

    with open(svg_path, "r", encoding="utf-8") as f:
        svg_uri = f"data:image/svg+xml;base64,{base64.b64encode(f.read().encode()).decode()}"

    # Extract muscle paths
    muscle_paths = {}
    ns = {'svg': 'http://www.w3.org/2000/svg'}
    keywords = ["Deltoid", "Biceps", "Triceps", "Pectoralis", "Lattisimus", "Teres", "Flexor", "Extensor", "Carpi"]
    for path in root.findall(".//svg:path", ns):
        path_id = path.get("id")
        path_d = path.get("d")
        if path_id and path_d and any(k in path_id for k in keywords):
            muscle_paths[path_id.strip()] = path_d

    # Flip Y-coordinates
    flip_pattern = re.compile(r'([-\d.]+)[ ,]([-\d.]+)')
    def flip_y(d):
        def repl(m):
            x = float(m.group(1))
            y = float(m.group(2))
            return f"{x:.3f},{vb_h - y + 2*vb_y:.3f}"
        return flip_pattern.sub(repl, d)

    flipped_paths = {name: flip_y(d) for name, d in muscle_paths.items()}

    # Pre-build reusable shape templates
    reusable_shapes = {
        name: dict(
            type="path",
            path=path_d,
            xref="x2", yref="y2",
            fillcolor="#00ff00",
            line=dict(color="#cc0033", width=0.5),
            opacity=0.5,
            layer="above"
        )
        for name, path_d in flipped_paths.items()
    }

    # ========== CREATE SUBPLOTS ==========
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Movement Trajectory", "Muscle Activation"),
        column_widths=[0.5, 0.5],
        horizontal_spacing=0.08
    )

    # Add trajectory trace
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines+markers",
            line=dict(color="#1f77b4", width=3),
            marker=dict(size=6, color="#e74c3c"),
            hovertemplate=hover_template,
            customdata=customdata,
            name="Path",
            visible=True
        ),
        row=1, col=1
    )

    # Add background SVG to muscle plot
    fig.add_layout_image(
        source=svg_uri,
        xref="x2", yref="y2",
        x=vb_x, y=vb_y + vb_h,
        sizex=vb_w, sizey=vb_h,
        sizing="contain", opacity=1, layer="below",
        xanchor="left", yanchor="top",
        row=1, col=2
    )

    # ========== BUILD SYNCHRONIZED FRAMES ==========
    frames = []
    current_shapes = []
    last_active_set = None

    for i in range(len(df)):
        # Trajectory data for this frame
        visible_x = x[:i + 1].tolist()
        visible_y = y[:i + 1].tolist()
        visible_custom = customdata[:i + 1]

        # Muscle data for this frame
        row = df_with_phase.iloc[i]
        time_val = row['time_counter']
        active_muscles = {
            m.strip() for m in row['muscles'].split(',')
            if m.strip() and m.strip() != 'Not Defined'
        }

        # Rebuild shapes only if muscle set changed
        if active_muscles != last_active_set:
            current_shapes = []
            for muscle in active_muscles:
                for svg_name, template in reusable_shapes.items():
                    if muscle in svg_name or svg_name in muscle:
                        current_shapes.append(template.copy())
                        break
            last_active_set = active_muscles

        # Create frame with both trajectory and muscle data
        frames.append(
            go.Frame(
                name=str(i),
                data=[
                    go.Scatter(
                        x=visible_x,
                        y=visible_y,
                        customdata=visible_custom,
                        hovertemplate=hover_template
                    )
                ],
                layout=go.Layout(
                    shapes=current_shapes,
                    annotations=[
                        # Trajectory time annotation
                        dict(
                            x=0.02, y=0.98,
                            xref="paper", yref="paper",
                            text=f"<b>Elapsed: {t[i]:.2f} s</b>",
                            showarrow=False,
                            font=dict(size=14),
                            bgcolor="rgba(255,255,255,0.85)",
                            bordercolor="black",
                            borderwidth=1
                        ),
                        # Muscle time annotation
                        dict(
                            x=0.52, y=0.98,
                            xref="paper", yref="paper",
                            text=f"<b>Time: {time_val:.2f}s</b>",
                            showarrow=False,
                            font=dict(size=14, color="black"),
                            bgcolor="rgba(255,255,255,0.92)",
                            borderpad=8
                        )
                    ]
                )
            )
        )

    # ========== FINAL LAYOUT ==========
    fig.update_layout(
        title=title,
        width=width,
        height=height,
        showlegend=False,
        paper_bgcolor="white",
        plot_bgcolor="white",
        updatemenus=[
            dict(
                type="buttons",
                direction="left",
                x=0.45, y=1.15,
                xanchor="center",
                showactive=False,
                buttons=[
                    dict(
                        label="▶ Play",
                        method="animate",
                        args=[None, dict(
                            frame=dict(duration=frame_duration_ms, redraw=True),
                            fromcurrent=True,
                            mode="immediate"
                        )]
                    ),
                    dict(
                        label="⏸ Pause",
                        method="animate",
                        args=[[None], dict(mode="immediate")]
                    ),
                    dict(
                        label="⏮ Reset",
                        method="animate",
                        args=[None, dict(
                            frame=dict(duration=0, redraw=True),
                            fromcurrent=False,
                            mode="immediate"
                        )]
                    )
                ]
            )
        ]
    )

    # Update trajectory subplot
    fig.update_xaxes(
        title="X (cm)",
        range=[x.min()-1, x.max()+1],
        row=1, col=1
    )
    fig.update_yaxes(
        title="Y (cm)",
        range=[y.min()-1, y.max()+1],
        scaleanchor="x",
        scaleratio=1,
        row=1, col=1
    )

    # Update muscle subplot
    fig.update_xaxes(
        range=[vb_x, vb_x + vb_w],
        visible=False,
        row=1, col=2
    )
    fig.update_yaxes(
        range=[vb_y, vb_y + vb_h],
        visible=False,
        scaleanchor="x2",
        scaleratio=1,
        row=1, col=2
    )

    # Assign frames
    fig.frames = frames

    # Set initial state
    if frames:
        fig.layout.shapes = frames[0].layout.shapes or []
        fig.layout.annotations = frames[0].layout.annotations or []

    print(f"✓ Animation ready with {len(frames)} synchronized frames")
    return fig


# Usage:
#fig = create_animation(
#     df_with_metrics,
#     segments_df,
#     muscle_csv_path=muscle_csv_path,
#     svg_path="renamed_muscles.svg",
#     title="Synchronized Movement & Muscle Analysis",frame_duration_ms: int = 80
# )
#fig.show()

