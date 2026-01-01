#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage
from pathlib import Path
import xml.etree.ElementTree as ET
from IPython.display import SVG, display


def png_to_svg(png_path,output_svg="muscles_numbered.svg",alpha_threshold=0.5):
    """
    Complete pipeline:
    1. Load PNG with alpha 2. Extract & clean muscle regions 3. Convert to SVG paths 4. Save as clean SVG with muscle-0, muscle-1, ... IDs
    5. Verify IDs are correct 6. Display in Jupyter
    Returns: svg_paths, width, height, output_file_path """
    # === 1. Load image ===
    img = plt.imread(png_path)
    #print(f"Loaded: {png_path} → {img.shape}, {img.dtype}")

    # === 2. Extract alpha & threshold ===
    alpha = img[..., 3] if img.shape[2] == 4 else img[..., -1]
    thresh = 50 if img.dtype == np.uint8 else alpha_threshold
    mask = alpha > thresh
    #print(f"Pixels above threshold ({thresh}): {mask.sum():,}")

    # === 3. Clean mask ===
    mask = ndimage.binary_closing(mask, structure=np.ones((2, 2)))
    mask = ndimage.binary_opening(mask, structure=np.ones((3, 3)))
    labels, num_features = ndimage.label(mask)
    print(f"Found {num_features} connected components")

    height, width = mask.shape
    svg_paths = []

    # === 4. Extract contours ===
    fig, ax = plt.subplots(figsize=(12, 12))
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")

    for i in range(1, num_features + 1):
        component = (labels == i).astype(float)
        cs = ax.contour(component, levels=[0.5])
        for contour in cs.allsegs[0]:
            if len(contour) < 3:
                continue
            parts = [f"M {contour[0][0]:.2f} {contour[0][1]:.2f}"]
            for pt in contour[1:]:
                parts.append(f"L {pt[0]:.2f} {pt[1]:.2f}")
            parts.append("Z")
            svg_paths.append(" ".join(parts))
        ax.cla()

    plt.close(fig)
    print(f"Extracted {len(svg_paths)} SVG paths")

    # === 5. Save with.. IDs ===
    header = f'''<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}"
     xmlns="http://www.w3.org/2000/svg">
<style>path {{ fill: #D3D3D3; stroke: none; opacity: 0.8; }}</style>
'''
    body = "\n".join(f' <path d="{d}" id="muscle-{i}" />' for i, d in enumerate(svg_paths))
    full_svg = header + body + "\n</svg>"

    Path(output_svg).write_text(full_svg, encoding="utf-8")
    print(f"\nSaved numbered SVG as {output_svg}")

    # === 6. Verify IDs are correct this is an optional part===
    '''try:
        tree = ET.parse(output_svg)
        real_ids = [p.get("id") for p in tree.findall(".//{http://www.w3.org/2000/svg}path")]
        print(f"Verification: Found {len(real_ids)} paths")
        print("First 5 IDs:", real_ids[:5])
        print("Last 5 IDs: ", real_ids[-5:])
        if real_ids and real_ids[0] == "muscle-0":
            print("IDs ARE CORRECT → ready for renaming!")
        else:
            print("WARNING: ID mismatch!")
    except Exception as e:
        print("Parse error:", e)'''

    return svg_paths, width, height, output_svg

#svg_paths, w, h, svg_file = png_to_svg(png_path="all_upper.png",output_svg="muscles_back_all.svg")
#svg_paths, w, h, file = png_to_svg(png_path="all_upper.png",output_svg="muscles_regions.svg",alpha_threshold=0.5  )




def rename_existing_svg(svg_filepath, final_filepath="upper_all_NAMED.svg"):
    RENAME_MAP = {
        'muscle-10':  'Left Anterior Deltoid',
        'muscle-11': 'Right Anterior Deltoid',
        'muscle-12': 'Left Posterior Deltoid',
        'muscle-13': 'Right Posterior Deltoid',
        'muscle-14': 'Left Pectoralis Major',
        'muscle-15': 'Right Pectoralis Major',
        'muscle-18': 'Left Teres Major',
        'muscle-19': 'Right Teres Major',
        'muscle-20':  'Left Triceps',
        'muscle-21': 'Right Triceps',
        'muscle-22': 'Left Biceps',
        'muscle-23': 'Right Biceps',
        'muscle-24':  'Left Lattisimus Dorsi',
        'muscle-25': 'Right Lattisimus Dorsi',
        'muscle-26': 'Left Biceps',
        'muscle-27': 'Right Biceps',
        'muscle-30': 'Left Triceps',
        'muscle-31':  'Right Triceps',
        'muscle-36': 'Left Triceps',
        'muscle-37': 'Right Triceps',
        'muscle-50': 'Left Flexor Digitorum',
        'muscle-51': 'Right Flexor Digitorum',
        'muscle-52':  'Left Extensor Carpi Ulnaris',
        'muscle-53': 'Right Extensor Carpi Ulnaris',
        'muscle-60': 'Left Extensor Carpi Ulnaris',
        'muscle-61': 'Right Extensor Carpi Ulnaris',
        'muscle-62':  'Left Flexor Carpi Ulnaris',
        'muscle-63':  'Right Flexor Carpi Ulnaris',
        'muscle-64': 'Left Extensor Carpi Ulnaris',
        'muscle-65': 'Right Extensor Carpi Ulnaris',
        'muscle-66': 'Left Extensor Carpi Ulnaris',
        'muscle-67': 'Right Extensor Carpi Ulnaris',

        #unsed muscles in list
        'muscle-0': 'left',
        'muscle-1': 'right',
        'muscle-2': 'left',
        'muscle-3': 'right',
        'muscle-4': 'left',
        'muscle-5': 'right',
        'muscle-6': 'left',
        'muscle-7': 'right',
        'muscle-8': 'left',
        'muscle-9': 'right',
        'muscle-16': 'minor-left',
        'muscle-17': 'minor-right',
        'muscle-28': 'minor-left',
        'muscle-29': 'right',      
        'muscle-32': 'left',
        'muscle-33': 'right',
        'muscle-34': 'left',
        'muscle-35': 'right',
        'muscle-38': 'eft',
        'muscle-39': 'right',
        'muscle-40': 'left',
        'muscle-41': 'right',
        'muscle-42': '-left',
        'muscle-43': 'right',
        'muscle-44': '-left',
        'muscle-45': '-right',
        'muscle-46': 'left',
        'muscle-47': '-right',
        'muscle-48': 'left',
        'muscle-49': '-right',
        'muscle-54': 'left',
        'muscle-55': 'pronator-teres-right',
        'muscle-56': 'extensor-carpi-radialis-longus-left',
        'muscle-57': 'extensor-carpi-radialis-longus-right',
        'muscle-58': 'extensor-carpi-radialis-brevis-left',
        'muscle-59': 'extensor-carpi-radialis-brevis-right',
        'muscle-68': 'thenar-muscles-left',
        'muscle-69': 'thenar-muscles-right',
        'muscle-70': 'hypothenar-muscles-left',
        'muscle-71': 'hypothenar-muscles-right',
        'muscle-72': 'interossei-dorsal-left-right',
        'muscle-73': 'interossei-dorsal-left-right',



    }

    tree = ET.parse(svg_filepath)
    root = tree.getroot()
    ns = {'svg': 'http://www.w3.org/2000/svg'}
    paths = root.findall(".//svg:path", ns)
    renamed = 0

    for path in paths:
        old_id = path.get("id")
        if old_id in RENAME_MAP:
            path.set("id", RENAME_MAP[old_id])
            renamed += 1
            #print(f"  {old_id} → {RENAME_MAP[old_id]}")

    tree.write(final_filepath, encoding="utf-8", xml_declaration=True)
    #print(f"\nRenamed {renamed} paths → {final_filepath}")
    #display(SVG(final_filepath))
#renamed_muscles_svg=rename_existing_svg("muscles_regions.svg", "renamed_muscles.svg")




from pathlib import Path
from IPython.display import SVG, display
import xml.etree.ElementTree as ET

def create_highlighted_svg_for_segment(seg_id=None, actual_muscles=None, compensatory_muscles=None,
                                       direction=None, phase=None,
                                       movement_count_in_intended_direction=None, movement_count=None,
                                       df=None, template_svg="renamed_muscles.svg", output_path=None):
    
    if seg_id is not None and actual_muscles is None:
        row = df[df['segment_id'] == seg_id].iloc[0]
        actual_muscles = {m.strip().split(':')[0].strip() for m in row['actual_muscles'].split(',') if m.strip()}
        compensatory_muscles = {m.strip().split(':')[0].strip() for m in row['compensatory_muscles'].split(',') if m.strip()}
        direction = row['direction']
        phase = row['phase']
        intended =float( row['movement_count_in_intended_direction'])
        total =float( row['movement_count'])
    else:
        intended =float( movement_count_in_intended_direction or 0)
        total = float(movement_count or 0)

    actual_pct = 0.0 if total == 0 else (intended / total) * 100
    comp_pct = 100.0 - actual_pct
    actual_ratio = actual_pct / 100.0
    comp_ratio = comp_pct / 100.0

    FADED = "fill:#D3D3D3; opacity:0.3;"

    tree = ET.parse(template_svg)
    root = tree.getroot()
    viewbox = root.get("viewBox") or f"0 0 {root.get('width', 1920)} {root.get('height', 1920)}"
    
    out = ET.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg",
        "viewBox": viewbox,
        "width": "900", "height": "700"
    })
    ns = {'svg': 'http://www.w3.org/2000/svg'}

    # Color muscles
    for path in root.findall(".//svg:path", ns):
        muscle_id = path.get("id")
        if not muscle_id:
            continue
        new_path = ET.SubElement(out, "path")
        new_path.set("d", path.get("d"))
        new_path.set("id", muscle_id)
        if muscle_id in actual_muscles:
            new_path.set("style", f"fill:#00ff00; fill-opacity:{actual_ratio:.2f}; stroke:#004400; stroke-width:2;")
        elif muscle_id in compensatory_muscles:
            new_path.set("style", f"fill:#c000ff; fill-opacity:{comp_ratio:.2f}; stroke:#8000a0; stroke-width:2;")
        else:
            new_path.set("style", FADED)
        
    # ============================= TWO GRADIENT BARS SIDE BY SIDE =============================
    legend_y = 60
    bar_y = legend_y + 50
    bar_height = 50
    bar_width = 360
    gap = 200  # space between the two bars
    left_bar_x = 70
    right_bar_x = left_bar_x + bar_width + gap

    defs = ET.SubElement(out, "defs")

    # --- Actual Bar (White → Green) ---
    grad_act = ET.SubElement(defs, "linearGradient", {"id": "gradAct", "x1": "0%", "y1": "0%", "x2": "100%", "y2": "0%"})
    ET.SubElement(grad_act, "stop", {"offset": "0%", "stop-color": "#ffffff"})
    ET.SubElement(grad_act, "stop", {"offset": "100%", "stop-color": "#00ff00"})

    ET.SubElement(out, "rect", {
        "x": str(left_bar_x), "y": str(bar_y),
        "width": str(bar_width), "height": str(bar_height),
        "fill": "url(#gradAct)", "stroke": "#004400", "stroke-width": "4", "rx": "20", "ry": "20"
    })

    # Title above Actual bar
    ET.SubElement(out, "text", {"x": str(left_bar_x + bar_width//2), "y": str(legend_y),
                                "font-size": "26", "font-weight": "bold", "text-anchor": "middle", "fill": "#004400"}).text = "Actual Movement Purity"

    # Actual marker and percentage BELOW the bar
    marker_x_act = left_bar_x + (bar_width * actual_ratio)
    ET.SubElement(out, "line", {
        "x1": str(marker_x_act), "y1": str(bar_y - 10),
        "x2": str(marker_x_act), "y2": str(bar_y + bar_height + 10),
        "stroke": "#000000", "stroke-width": "5"
    })
    ET.SubElement(out, "text", {
        "x": str(marker_x_act), "y": str(bar_y + bar_height + 35),
        "font-size": "32", "font-weight": "bold", "text-anchor": "middle", "fill": "#00aa00"
    }).text = f"{actual_pct:.1f}%"

    # 0% and 100% for Actual
    ET.SubElement(out, "text", {"x": str(left_bar_x - 10), "y": str(bar_y + bar_height//2 + 8),
                                "font-size": "20", "font-weight": "bold", "fill": "#004400", "text-anchor": "end"}).text = "0%"
    ET.SubElement(out, "text", {"x": str(left_bar_x + bar_width + 10), "y": str(bar_y + bar_height//2 + 8),
                                "font-size": "20", "font-weight": "bold", "fill": "#004400", "text-anchor": "start"}).text = "100%"

    # --- Compensatory Bar (White → Purple) ---
    grad_comp = ET.SubElement(defs, "linearGradient", {"id": "gradComp", "x1": "0%", "y1": "0%", "x2": "100%", "y2": "0%"})
    ET.SubElement(grad_comp, "stop", {"offset": "0%", "stop-color": "#ffffff"})
    ET.SubElement(grad_comp, "stop", {"offset": "100%", "stop-color": "#c000ff"})

    ET.SubElement(out, "rect", {
        "x": str(right_bar_x), "y": str(bar_y),
        "width": str(bar_width), "height": str(bar_height),
        "fill": "url(#gradComp)", "stroke": "#8000a0", "stroke-width": "4", "rx": "20", "ry": "20"
    })

    # Title above Compensatory bar
    ET.SubElement(out, "text", {"x": str(right_bar_x + bar_width//2), "y": str(legend_y),
                                "font-size": "26", "font-weight": "bold", "text-anchor": "middle", "fill": "#8000a0"}).text = "Compensatory Movement"

    # Compensatory marker and percentage BELOW the bar
    marker_x_comp = right_bar_x + (bar_width * comp_ratio)
    ET.SubElement(out, "line", {
        "x1": str(marker_x_comp), "y1": str(bar_y - 10),
        "x2": str(marker_x_comp), "y2": str(bar_y + bar_height + 10),
        "stroke": "#000000", "stroke-width": "5"
    })
    ET.SubElement(out, "text", {
        "x": str(marker_x_comp), "y": str(bar_y + bar_height + 35),
        "font-size": "32", "font-weight": "bold", "text-anchor": "middle", "fill": "#c000c0"
    }).text = f"{comp_pct:.1f}%"

    # 
    ET.SubElement(out, "text", {"x": str(right_bar_x - 10), "y": str(bar_y + bar_height//2 + 8),
                                "font-size": "20", "font-weight": "bold", "fill": "#8000a0", "text-anchor": "end"}).text = "0%"
    ET.SubElement(out, "text", {"x": str(right_bar_x + bar_width + 10), "y": str(bar_y + bar_height//2 + 8),
                                "font-size": "20", "font-weight": "bold", "fill": "#8000a0", "text-anchor": "start"}).text = "100%"

    # ============================= TITLE =============================
    title_text = f"Segment {seg_id}: {direction} – {phase}"
    title_y = bar_y + bar_height + 100
    ET.SubElement(out, "rect", {"x":"40", "y":str(title_y-50), "width":"820", "height":"70",
                                "fill":"white", "opacity":"0.95", "rx":"20"})
    ET.SubElement(out, "text", {"x":"60", "y":str(title_y+10), "font-size":"36",
                                "font-weight":"bold", "fill":"#1a1a1a"}).text = title_text

    # ============================= SAVE & DISPLAY =============================
    if output_path is None:
        safe_dir = direction.replace(" ", "_").replace("-", "_")
        safe_phase = phase.replace(" ", "_")
        output_path = f"Segment_{seg_id}_{safe_dir}_{safe_phase}.svg"

    final_xml = '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(out, encoding="unicode")
    Path(output_path).write_text(final_xml, encoding="utf-8")
    display(SVG(final_xml))
    #print(f"Saved: {output_path}\n")

# Test 
#create_highlighted_svg_for_segment(5)

