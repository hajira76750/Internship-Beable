#!/usr/bin/env python
# coding: utf-8

# In[ ]:
import os
import tempfile
import shutil
import datetime
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from scipy import ndimage
from matplotlib.path import Path
from PIL import Image as PilImage
from IPython.display import SVG, display
try:
    from cairosvg import svg2png
    SVG_AVAILABLE = True
except ImportError:
    SVG_AVAILABLE = False
    print("Warning: cairosvg not installed")
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, HRFlowable, Image as ReportLabImage,KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.graphics.shapes import Circle, Rect
import xml.etree.ElementTree as ET
from reportlab.lib.units import inch
import cairosvg 
import plotly.io as pio
from plot_directional_radar import plot_directional_radar, _ALL_FIGS
from compute_target_segments import compute_target_segments
from summarize_segments_to_one_row import summarize_segments_to_one_row
from reaction_time_and_no_movement import *
from movement_accuracy_analysis_per_segment import movement_accuracy_analysis_per_segment
from classify_actual_and_compensatory import classify_actual_and_compensatory
from plot_trajectory import plot_trajectory
from plot_segment_directional_radar import plot_segment_directional_radar, _FIGS
from muscle_pipeline import png_to_svg, rename_existing_svg, create_highlighted_svg_for_segment
from direction_categories import DIRECTION_CATEGORIES
from coordinate_directions import COORDINATE_DIRECTIONS
#import xml.etree.ElementTree as ET



"""header footer code for each page
this is a helper function called inside the generate_movement_report_pdf_complete function """
def draw_header_footer(c: canvas.Canvas, doc_obj,logo='logo_1_fixed.png',Name=" "):
    page_width, page_height = c._pagesize
    # Header (top): Black rounded rect with bottom corners rounded
    header_height = 0.75*inch
    header_y = page_height - header_height
    header_width = page_width
    header_x = 0
    bottom_radius = 0.2*inch
    # Draw black rounded rectangle for header
    c.setFillColor(colors.HexColor('#404040'))  # Dark grey
    c.setStrokeColor(colors.HexColor('#404040'))
    # Draw straight top rectangle + rounded bottom part
    c.rect(header_x, header_y + bottom_radius, header_width, header_height - bottom_radius, fill=1, stroke=0)
    # Bottom part (rounded)
    c.roundRect(header_x, header_y, header_width, bottom_radius * 2, radius=bottom_radius, fill=1, stroke=0)
    
    # White rounded rect left  - more visible
    c.setFillColor(HexColor('#FFFFFF'))
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.5)
    left_rect_width = 1*inch
    left_rect_height = 0.45*inch
    left_rect_x = 0.5*inch
    left_rect_y = page_height - header_height/2
    c.roundRect(left_rect_x, left_rect_y - left_rect_height / 2, left_rect_width, left_rect_height, radius=0.1*inch, fill=1, stroke=1)
    c.setFillColor(colors.black)
    c.setFont('Helvetica-Bold', 10)
    box_text = Name # Change this to your desired text
    text_width = c.stringWidth(box_text, 'Helvetica-Bold', 10)
    text_x = left_rect_x + (left_rect_width - text_width) / 2
    text_y = left_rect_y - 3  # Centered vertically
    c.drawString(text_x, text_y, box_text)


    # "Progress Report" in middle (white text)
    c.setFillColor(HexColor('#FFFFFF'))
    c.setFont('Helvetica-Bold', 20)
    text = "Progress Report"
    text_width = c.stringWidth(text, 'Helvetica-Bold', 20)
    x_pos = (page_width - text_width) / 2
    c.drawString(x_pos, page_height - header_height/2 - 3, text)

    # Footer (bottom): Black rounded rect with top corners rounded
    # === FOOTER ===
    footer_height = 0.5 * inch
    footer_y = 0
    top_radius = 0.2 * inch

    c.setFillColor(HexColor('#404040'))
    c.setStrokeColor(HexColor('#404040'))

    # Bottom straight
    c.rect(0, footer_y, page_width, footer_height - top_radius, fill=1, stroke=0)
    # Top rounded
    c.roundRect(0, footer_height - top_radius * 2, page_width, top_radius * 2,
                radius=top_radius, fill=1, stroke=0)
    # === Logo ===
    logo_width = 0.5 * inch
    logo_height = 0.2 * inch
    logo_x = 0.5 * inch # position from left
    logo_y = (footer_height - logo_height) / 2

    if logo and os.path.exists(logo):
        try:
            c.drawImage(logo, logo_x, logo_y,
                        width=logo_width, height=logo_height,
                        mask='auto', preserveAspectRatio=True)
        except Exception as e:
            print(f"Warning: Failed to load logo {logo}: {e}")
    else:
        pass 

    # === Powered by beone text===
    c.setFillColor(HexColor('#FFFFFF'))
    c.setFont('Helvetica', 10)
    powered_x = logo_x + logo_width + 0.5 * inch  # position safe start after logo
    c.drawString(powered_x, footer_height / 2 - 5, "Powered by ")
    c.setFillColor(HexColor('#FF8C00'))
    c.setFont('Helvetica-Bold', 10)
    c.drawString(powered_x + c.stringWidth("Powered by ", 'Helvetica', 10),
                 footer_height / 2 - 5, "beone")
    # === Page number ===
    c.setFillColor(HexColor('#FFFFFF'))
    c.setFont('Helvetica', 10)
    c.drawRightString(page_width - 0.6 * inch, footer_height / 2 - 5, str(doc_obj.page))

"""badge for each page and orange box
this is a helper function called inside all pages """
class BadgeHeading(Flowable):
    def __init__(self, text, width=5.75*inch, height=0.4*inch, corner_radius=0.16*inch, shadow_offset=4,shadow_color=HexColor("#EEEEEE"), 
                 badge_color=HexColor("#333333"),font_name="Helvetica-Bold", font_size=12, text_color=HexColor('#FFFFFF'), align='CENTER'):
        Flowable.__init__(self)
        self.text = text
        self.badge_width = width
        self.badge_height = height
        self.corner_radius = corner_radius
        self.shadow_offset = shadow_offset
        self.shadow_color = shadow_color
        self.badge_color = badge_color
        self.font_name = font_name
        self.font_size = font_size
        self.text_color = text_color
        self.align = align.upper()
        #  Set width to badge_width for LEFT alignment
        if self.align == 'LEFT':
            self.width = width  
        else:
            self.width = width  # For CENTER/RIGHT

        self.height = height + shadow_offset + 10

    def draw(self):
        c = self.canv
        # positions for all based on alignment
        if self.align == 'LEFT':
            x_start = 0
        elif self.align == 'RIGHT':
            x_start = self.width - self.badge_width
        else:  # CENTER (default)
            x_start = (self.width - self.badge_width) / 2

        y_center = self.height / 2

        # Draw shadow
        c.setFillColor(self.shadow_color)
        c.setStrokeColor(self.shadow_color)
        c.roundRect(
            x_start + self.shadow_offset, 
            y_center - self.badge_height/2 - self.shadow_offset, 
            self.badge_width, 
            self.badge_height, 
            self.corner_radius, 
            fill=1, 
            stroke=0
        )
        # Draw badge
        c.setFillColor(self.badge_color)
        c.setStrokeColor(self.badge_color)
        c.roundRect(
            x_start, 
            y_center - self.badge_height/2, 
            self.badge_width, 
            self.badge_height, 
            self.corner_radius, 
            fill=1, 
            stroke=0
        )
        # Draw text
        c.setFillColor(self.text_color)
        c.setFont(self.font_name, self.font_size)
        text_x = x_start + 30  # 30 points padding from left edge of badge
        text_y = y_center - self.font_size / 2 + 4
        c.drawString(text_x, text_y, self.text)

# Helper function for easier use

def create_badge_heading(text, **kwargs):
    """Convenience function to create a BadgeHeading"""
    return BadgeHeading(text, **kwargs)



"""muscle png inside a rounded rect output a png 
this is a helper function called inside the page 4 function """
def create_framed_muscle_svg(canvas_obj, x, y, seg_id, df, template_svg="renamed_muscles.svg",
                             rect_width_inches=3.75, rect_height_inches=2.5, temp_dir=None):
    """
    Draw a rounded rectangle frame with a muscle SVG (converted to PNG) inside on a ReportLab PDF canvas.
    Ensures white background, black border, high-res PNG for clarity. Crops bottom 2cm of PNG after creation
    """
    from pathlib import Path
    # Convert inches to points (72 points per inch for PDF)
    rect_width = rect_width_inches * 72
    rect_height = rect_height_inches * 72
    radius = 20  # Rounded corner radius in points
    padding = -21  
    img_width = rect_width - 2 * padding
    img_height_full = rect_height - 2 * padding  # Full available height for image
    dpi = 300 
    # Use  temp paths
    temp_dir = Path(temp_dir) if temp_dir is not None else Path.cwd()
    bottom_crop_points = 1 * 72 / 2.54 
    img_height_cropped = img_height_full - bottom_crop_points
    temp_svg_path = temp_dir / f"temp_segment_{seg_id}.svg"
    temp_png_path = temp_dir / f"temp_segment_{seg_id}.png"

    # Draw the rounded rectangle 
    canvas_obj.setStrokeColorRGB(0, 0, 0)  # Black border line
    canvas_obj.setLineWidth(1.5)
    canvas_obj.setFillColorRGB(1, 1, 1) # White fill
    canvas_obj.roundRect(x, y, rect_width, rect_height, radius, stroke=1, fill=1)  
    print("y2")

    try:
        # Generate muscle SVG using existing function 
        create_highlighted_svg_for_segment(seg_id=seg_id, df=df, template_svg=template_svg, output_path=str(temp_svg_path))
        # Parse to lxml tree (bypasses all path strings)
        tree = ET.parse(temp_svg_path)
        px_width = int(rect_width * (dpi / 72))  # Full width in pixels
        px_height_full = int((rect_height * (dpi / 72)))  # Full height in pixels (before crop)
        cairosvg.svg2png(url=str(temp_svg_path), write_to=str(temp_png_path),  
                         output_width=px_width, output_height=px_height_full,
                         background_color='white') 
        # Crop the bottom of the PNG
        img = PilImage.open(temp_png_path)  
        print("y5")
        left_crop_cm = 0.9
        top_crop_cm = 0
        right_crop_cm = 1.
        bottom_crop_cm = 2.5
        dpi = 300
        # Force float conversion 
        #left_crop_cm = float(left_crop_cm)
        #top_crop_cm = float(top_crop_cm)
        #right_crop_cm = float(right_crop_cm)
        #bottom_crop_cm = float(bottom_crop_cm)
        #dpi = float(dpi)
        
        # Convert cm to pixels
        left_crop_px = int((left_crop_cm / 2.54) * dpi)
        top_crop_px = int((top_crop_cm / 2.54) * dpi)
        right_crop_px = int((right_crop_cm / 2.54) * dpi)
        bottom_crop_px = int((bottom_crop_cm / 2.54) * dpi)

        # Crop: (left, top, right, bottom)
        cropped_img = img.crop((
            left_crop_px,                      
            top_crop_px,                       
            img.width - right_crop_px,         
            img.height - bottom_crop_px        
        ))
        cropped_img.save(temp_png_path) 
        cropped_img.close()
        img.close()
        canvas_obj.saveState()
        
        # Create rounded rectangle clipping path for the image 
        p = canvas_obj.beginPath()
        p.moveTo(x + radius, y)
        p.lineTo(x + rect_width - radius, y)
        p.arcTo(x + rect_width - 2*radius, y, x + rect_width, y + 2*radius, startAng=270, extent=90)
        p.lineTo(x + rect_width, y + rect_height - radius)
        p.arcTo(x + rect_width - 2*radius, y + rect_height - 2*radius, x + rect_width, y + rect_height, startAng=0, extent=90)
        p.lineTo(x + radius, y + rect_height)
        p.arcTo(x, y + rect_height - 2*radius, x + 2*radius, y + rect_height, startAng=90, extent=90)
        p.lineTo(x, y + radius)
        p.arcTo(x, y, x + 2*radius, y + 2*radius, startAng=180, extent=90)
        p.close()

        # Clip to rounded rectangle
        canvas_obj.clipPath(p, stroke=0, fill=0)
        img_reader = ImageReader(str(temp_png_path))
        canvas_obj.drawImage(img_reader, x + padding, y + padding, width=img_width, height=img_height_cropped, mask=None)

        # Restore canvas state after each segment png is created 
        canvas_obj.restoreState()

    except Exception as e:
        canvas_obj.setFillColorRGB(0.5, 0.5, 0.5)  # Gray text
        canvas_obj.setFont("Helvetica", 12)
        text_x = x + rect_width / 2
        text_y = y + rect_height / 2
        canvas_obj.drawCentredString(text_x, text_y, f"Error: Segment {seg_id}")

    finally:
        # Clean up temporary files
        for temp_path in [temp_svg_path, temp_png_path]:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except:
                    pass

class MuscleMapFlowable(Flowable):
    """
    Flowable wrapper for muscle map visualization
    """
    def __init__(self, seg_id, df, create_highlighted_svg_for_segment, temp_dir, 
                 rect_width_inches=3.75, rect_height_inches=2.5, template_svg='renamed_muscles.svg'):
        Flowable.__init__(self)
        self.seg_id = seg_id
        self.df = df
        self.create_highlighted_svg_for_segment = create_highlighted_svg_for_segment
        self.temp_dir = temp_dir
        self.template_svg = template_svg
        self.rect_width_inches = rect_width_inches
        self.rect_height_inches = rect_height_inches
        self.width = rect_width_inches * inch
        self.height = rect_height_inches * inch

    def draw(self):
        """Draw the muscle map on the canvas"""
        c = self.canv
        # Draw relative to flowable box (0,0 = bottom-left of allocated space)
        x = 0
        y = 0

        try:
            # Call the function to draw framed muscle SVG
            create_framed_muscle_svg(c, x, y, self.seg_id, self.df, self.template_svg,
                                     self.rect_width_inches, self.rect_height_inches, temp_dir=self.temp_dir)
            print("2")
        except Exception as e:
            print(f"Muscle map draw failed for seg {self.seg_id}: {e}")
            # Fallback: Simple rounded rect + text
            c.saveState()
            radius = 15
            rect_width = self.width
            rect_height = self.height

            c.setStrokeColorRGB(0, 0, 0)  # Black border
            c.setLineWidth(1.5)
            c.setFillColorRGB(1, 1, 1)  # White fill
            c.roundRect(x, y, rect_width, rect_height, radius, stroke=1, fill=1)

            c.setFont("Helvetica", 12)
            c.setFillColorRGB(0.5, 0.5, 0.5)  # Gray text
            # Use drawCentredString (British spelling) - this is the correct ReportLab method
            text_x = x + rect_width / 2
            text_y = y + rect_height / 2
            c.drawCentredString(text_x, text_y, "Muscle Map N/A")
            c.restoreState()


"""Metric box  for metric in segment building page
this is a helper function called inside paer 4 function  """
class MetricsBoxFlowable(Flowable):
    """
    Flowable that draws 7 metric boxes:
    - Row 1: 3 boxes (Duration, Distance, Path st ,speed)
    - Row 2: 3 boxes (Acceleration, Jerk, Reaction Time)
    """

    def __init__(self, metrics_data, available_width=7.27*inch):

        Flowable.__init__(self)
        self.metrics_data = metrics_data
        self.available_width = available_width
        # Calculate dimensions
        self.margin = 0.2 * inch  # Left and right margins
        self.usable_width = self.available_width - (2 * self.margin)
        # Box dimensions (adjusted to fit in available space)
        self.box_width = 1.5 * inch  # Reduced from 180px
        self.box_height = 1.2 * inch  # Reduced from 120px
        # Badge dimensions
        self.badge_width = 1.3 * inch
        self.badge_height = 0.35 * inch
        # Calculate spacing between boxes
        self.h_spacing = (self.usable_width - (4 * self.box_width)) / 3
        # Vertical spacing between rows
        self.v_spacing = 0.35 * inch
        # Total height needed
        self.total_height = (2 * self.box_height) + self.v_spacing

    def wrap(self, availWidth, availHeight):
        """Return the space required """
        return (self.available_width, self.total_height)

    def draw(self):
        canvas = self.canv

        # Starting position (bottom-left of the flowable)
        start_x = self.margin
        row1_y = self.total_height - self.box_height  # Top row
        row2_y = 0  # Bottom row

        # Row 1: Boxes 0, 1, 2, 3
        for i in range(4):
            x = start_x + (i * (self.box_width + self.h_spacing))
            label, value, unit = self.metrics_data[i]
            self._draw_single_box(canvas, x, row1_y, label, value, unit)

        # Row 2: Boxes  4, 5,6,7
        for i in range(4):
            x = start_x + (i * (self.box_width + self.h_spacing))
            label, value, unit = self.metrics_data[i + 4]
            self._draw_single_box(canvas, x, row2_y, label, value, unit)

    def _draw_single_box(self, c, x, y, label, value, unit):
        """Draw a single info box with label, value, and unit"""

        # Colors
        white_box_color = HexColor('#FFFFFF')
        badge_color = HexColor('#2D2D2D')
        value_color = HexColor('#0066FF')
        shadow_color = HexColor('#CCCCCC')

        # Dimensions
        box_radius = 8
        badge_radius = 8
        badge_x = x - 0.05 * inch
        badge_y = y + self.box_height - (0.25 * inch)
        shadow_offset = 2
        badge_shadow_offset = 2

        # 1. Draw white box shadows (blur effect)
        c.setFillColor(HexColor('#E5E5E5'))
        c.setStrokeColor(HexColor('#E5E5E5'))
        c.roundRect(x + (shadow_offset + 1), y - (shadow_offset + 1), 
                    self.box_width, self.box_height, box_radius, fill=1, stroke=0)

        c.setFillColor(HexColor('#D5D5D5'))
        c.roundRect(x + shadow_offset, y - shadow_offset, 
                    self.box_width, self.box_height, box_radius, fill=1, stroke=0)

        c.setFillColor(shadow_color)
        c.roundRect(x + (shadow_offset - 1), y - (shadow_offset - 1), 
                    self.box_width, self.box_height, box_radius, fill=1, stroke=0)

        # 2. Draw white box
        c.setFillColor(white_box_color)
        c.setStrokeColor(white_box_color)
        c.roundRect(x, y, self.box_width, self.box_height, box_radius, fill=1, stroke=0)

        # 3. Draw badge shadow
        c.setFillColor(shadow_color)
        c.roundRect(badge_x + badge_shadow_offset, badge_y - badge_shadow_offset,
                    self.badge_width, self.badge_height, badge_radius, fill=1, stroke=0)

        # 4. Draw black badge
        c.setFillColor(badge_color)
        c.roundRect(badge_x, badge_y, self.badge_width, self.badge_height, 
                    badge_radius, fill=1, stroke=0)

        # 5. Draw badge text (LEFT ALIGNED)
        c.setFillColor(HexColor('#FFFFFF'))
        c.setFont("Helvetica-Bold", 10)
        text_x = badge_x + 0.1 * inch
        text_y = badge_y + (self.badge_height / 2) - 0.03 * inch
        c.drawString(text_x, text_y, label)

        # 6. Draw value text (CENTERED)
        c.setFillColor(value_color)

        # Format value
        val_str = str(round(float(value), 3)) if value not in (None, '', '—') else "—"

        # Auto-adjust font size based on value length
        if len(val_str) <= 6:
            val_fontsize = 18
        elif len(val_str) <= 8:
            val_fontsize = 14
        else:
            val_fontsize = 11

        c.setFont("Helvetica-Bold", val_fontsize)
        value_width = c.stringWidth(val_str, "Helvetica-Bold", val_fontsize)
        value_x = x + (self.box_width - value_width) / 2
        value_y = y + (self.box_height * 0.45)
        c.drawString(value_x, value_y, val_str)

        # 7. Draw unit text (CENTERED, below value)
        c.setFont("Helvetica", 10)
        unit_width = c.stringWidth(unit, "Helvetica", 10)
        unit_x = x + (self.box_width - unit_width) / 2
        unit_y = y + (self.box_height * 0.2)
        c.drawString(unit_x, unit_y, unit)


#page 1 og
# ===================================================================
# PAGE 1: Patient Metadata + Overall Trajectory
# ===================================================================
# Custom Flowable for rounded box with text overlay
class RoundedBoxWithText(Flowable):
    def __init__(self, paragraph, width=7.5*inch, radius=0.25*inch, bg_color=HexColor('#FFFFFF'), border_color=colors.black):
        Flowable.__init__(self)
        self.paragraph = paragraph
        self.width = width
        self.radius = radius
        self.bg_color = bg_color
        self.border_color = border_color
        self.height = None                  # Calculated in wrap()

    def wrap(self, avail_width, avail_height):
        # Calculate needed height: Paragraph wrap + padding
        pad_left_right = 0.4 * inch
        pad_top_bottom = 0.2 * inch
        inner_width = self.width - pad_left_right
        w, h = self.paragraph.wrap(inner_width, avail_height)
        self.height = h + pad_top_bottom
        return self.width, self.height

    def draw(self):
        # Draw rounded rect background and border
        x = 0
        y = 0
        self.canv.setFillColor(self.bg_color)
        self.canv.setStrokeColor(self.border_color)
        self.canv.setLineWidth(1)
        self.canv.roundRect(
            x, y,
            self.width, self.height,
            self.radius, # Corner radius
            stroke=1, # Draw border
            fill=1 # Fill background
        )

        # Draw paragraph 
        self.paragraph.wrapOn(self.canv, self.width - 0.4*inch, self.height)
        self.paragraph.drawOn(self.canv, x + 0.2*inch, y + 0.1*inch) 

# build_page_1_cover_and_trajectory function:
def build_page_1_cover_and_trajectory(
    patient_metadata,
    df_with_metrics,
    temp_dir,
    table_png_path='armable.png',  
    #session_filename=None,
    session_date=None,
    #filename=None
):
    """
    Returns a list of flowables for Page 1 of the report.
    Includes:
      - Patient metadata (now in true rounded rectangle)
      - Overall movement trajectory plot overlaid on table PNG
    """
    styles = getSampleStyleSheet()
    # Custom styles (unchanged, including leading=18 for line spacing if you added that)
    metadata_style = ParagraphStyle(
        'PatientMeta',
        parent=styles['Normal'],
        fontSize=11,
        leftIndent=30,
        spaceAfter=20,
        leading=18 # Or your preferred value for line spacing
    )
    story = []

    # 1. Patient Metadata wrapped in Rounded Rectangle
    metadata_text = (
        "• <b>Name</b>: {Name}&nbsp;&nbsp;| &nbsp;&nbsp;<b>Age</b>: {Age}&nbsp;&nbsp;| &nbsp;&nbsp;<b>Gender</b>: {Gender}&nbsp;&nbsp;| &nbsp;&nbsp;<b>Group</b>: {Group}<br/>"
        "• <b>Stroke Type</b>: {stroke_type}&nbsp;&nbsp;| &nbsp;&nbsp;<b>Stroke Site</b>: {stroke_site}&nbsp;&nbsp;| &nbsp;&nbsp;<b>Stroke Side</b>: {stroke_side}<br/>"
        #"• <b>Session Date</b>: {session_date}&nbsp;&nbsp;| &nbsp;&nbsp;<b>Session File</b>: {session_filename}"
    ).format(
        Name=patient_metadata.get('Name', 'N/A'),
        Age=patient_metadata.get('Age', 'N/A'),
        Gender=patient_metadata.get('Gender', 'N/A'),
        Group=patient_metadata.get('Group', 'N/A'),
        stroke_type=patient_metadata.get('stroke_type', 'N/A'),
        stroke_site=patient_metadata.get('stroke_site', 'N/A'),
        stroke_side=patient_metadata.get('stroke_side', 'N/A'),
        #session_date=session_date or 'N/A',
        #session_filename=session_filename or 'N/A'
    )
    metadata_para = Paragraph(metadata_text, metadata_style)

    # Create the rounded box (replaces the old create_rounded_metadata_box call)
    metadata_box = RoundedBoxWithText(
        metadata_para,
        width=7.5*inch,
        radius=0.25*inch, # Adjust for rounder/sharper corners
        bg_color=HexColor('#FFFFFF'), # White background
        border_color=colors.black # Black border
    )

    # Space above the box (as you added earlier)
    story.append(Spacer(1, 0.15 * inch))
    story.append(metadata_box)

    story.append(Spacer(1, 0.1 * inch)) # Small space after box

    # 2. Section Heading Badge 
    story.append(Spacer(1, 0.01 * inch))
    story.append(create_badge_heading(
        "Overall Movement Trajectory",
        width=7.5*inch,
        height=0.5*inch,
        badge_color=HexColor("#333333"),
        font_size=16,
        corner_radius=0.25*inch,
        shadow_offset=6
    ))
    story.append(Spacer(1, 0.2 * inch))

    # 3. Trajectory Plot with Table Overlay
    composite_png = None
    if df_with_metrics is not None and 'x' in df_with_metrics.columns and 'y' in df_with_metrics.columns:
        try:
            # Step 1: Load table PNG if provided
            if table_png_path and os.path.exists(table_png_path):
                table_img = PilImage.open(table_png_path)
                table_width_px, table_height_px = table_img.size  # Get actual table PNG dimensions
                # Define inner table area offsets and sizes based on table dimensions (customize % or fixed for your PNG)
                # Example: Assume 20% frame on sides/top/bottom; adjust these fractions for exact fit
                frame_fraction = 0.25  # 15% of dimensions for frame
                paste_x = int(table_width_px * frame_fraction / 2)  # Center offset for left frame
                paste_y = int(table_height_px * frame_fraction / 2)  # Center offset for top frame
                inner_width_px = int(table_width_px * (1 - frame_fraction))  # Inner width = total - frames
                inner_height_px = int(table_height_px * (1 - frame_fraction))  # Inner height = total - frames
            else:
                # Fallback: No table, use fixed dimensions for original plot
                table_img = None
                inner_width_px, inner_height_px = 600, 450  # Arbitrary fallback

            # Step 2: Generate transparent trajectory plot fitted to inner/table dimensions
            # Set figsize to match inner dimensions (dpi=100 for px-to-inch conversion)
            #fig, ax = plt.subplots(figsize=(inner_width_px / 100, inner_height_px / 100))
            fig, ax = plt.subplots(figsize=(27,26))
            x = df_with_metrics['x']
            y = df_with_metrics['y']
            ax.plot(x, y, color='#B3B3B3', linewidth=4.5, alpha=0.9, label='Path')
            ax.plot(x, y, 'o', color='black', markersize=3.5, alpha=0.6)
            ax.plot(x[0], y[0], 'o', color='#004CFF', markersize=20, markeredgecolor='black', markeredgewidth=3, label='Start')
            ax.plot(x.iloc[-1], y.iloc[-1], 'o', color='#FF8C00', markersize=20, markeredgecolor='black', markeredgewidth=3, label='End')
            ax.set_xlabel('X Coordinate (cm)', fontsize=33, fontweight='bold')
            ax.set_ylabel('Y Coordinate (cm)', fontsize=33, fontweight='bold')
            ax.xaxis.labelpad = 30 # increase number = more space (try 15, 20, 25, 30)
            ax.yaxis.labelpad = 30 
            ax.grid(True, color='gray', linewidth=1, alpha=0.9, linestyle='-')
            ax.axis('equal')
            ax.tick_params(axis='both', labelsize=28, width=2)
            ax.legend(loc='upper right',frameon=False,fontsize=25, markerscale=2.0,handlelength=3.0, handletextpad=2.7, borderpad=0.8)
            fig.patch.set_alpha(0.0)  # Transparent figure bg
            ax.patch.set_alpha(0.0)   # Transparent axes bg

            # Save transparent trajectory PNG
            trajectory_png = os.path.join(temp_dir, "trajectory_transparent.png")
            plt.savefig(trajectory_png, dpi=100, bbox_inches='tight', transparent=True, facecolor='none')
            plt.close()
            traj_img = PilImage.open(trajectory_png)

            # Step 3: Overlay on table, fitting exactly to inner dimensions
            if table_img:
                # Ensure traj_img matches inner size exactly
                traj_img = traj_img.resize((inner_width_px, inner_height_px), PilImage.Resampling.LANCZOS)
                # Paste precisely at inner position to fill the blank area
                table_img.paste(traj_img, (paste_x, paste_y), traj_img)  # Use alpha mask for transparency
                composite_path = os.path.join(temp_dir, "trajectory_with_table.png")
                table_img.save(composite_path)
                composite_png = composite_path
            else:
                composite_png = trajectory_png  # Fallback

        except Exception as e:
            print(f"Warning: Could not generate composite trajectory: {e}")
            # Fallback to original non-transparent plot (add back if needed)
            pass
    else:
        story.append(Paragraph("<i>No trajectory data available.</i>", styles['Normal']))
        return story  # Early return if no data

    # Add composite image to PDF
    if composite_png and os.path.exists(composite_png):
        img = ReportLabImage(composite_png, width=6.5*inch, height=4.5*inch)
        img.hAlign = 'CENTER'
        story.append(img)
    else:
        story.append(Paragraph("<i>Composite plot could not be generated.</i>", styles['Normal']))

    #sumaary# === Summary Section ===
    """story.append(Spacer(1, 0.5 * inch))
    summary_style = ParagraphStyle(
        'SummaryHeading',
        parent=styles['Heading3'],
        fontSize=12,
        textColor=HexColor("#003366"),
        fontName='Helvetica-Bold',
        spaceAfter=0,
        spaceBefore=0
    )

    story.append(Paragraph("Summary", summary_style))
    story.append(Spacer(1, 0.1 * inch))

    # Generate dynamic summary (adapted for overall trajectory; compute basic metrics)


    summary_text = f"
    The overall movement demonstrated  directional control with % of movements occurring in the intended direction.
    The average speed was  cm/s with a reaction time of  seconds.Overall trajectory smoothness was,
    indicating motor control throughout the session.
    indicating motor control throughout the session.  motor control throughout the session.
    indicating motor control throughout the session.  motor control throughout the session.
    The trajectory consisted of  data points covering a total distance of  cm.
    "
    summary_para_style = ParagraphStyle(
        'SummaryBody',
        parent=styles['Normal'],
        fontSize=9,
        leading=14,
        textColor=HexColor("#333333"),
        alignment=TA_JUSTIFY
    )

    story.append(Paragraph(summary_text.strip(), summary_para_style))
    story.append(Spacer(1, 0.05 * inch))"""

    return story   


# ===================================================================
# PAGE 2+page 3  using currently +: Directional Radar Charts (3 metrics per page, repeating header)
# ===================================================================

def build_pages_segment_radars(one_row_per_segment, temp_dir, summary_table):
    metric_display = {
    'total_duration': 'Total Duration (s)',
    'total_distance': 'Total Distance (cm)',
    'avg_speed': 'Avg Speed (cm/s)',
    'avg_acceleration': 'Avg Acceleration (cm/s²)',
    'avg_jerk': 'Avg Jerk (cm/s³)',
    'reaction_time': 'Reaction Time (s)'
    }
    story = []

    # === Generate overall radar plots (1 per metric, 5 total) ===
    metrics_list = ['total_duration', 'total_distance', 'avg_speed', 'avg_acceleration', 'avg_jerk']
    overall_radar_pngs = []

    print("\nGenerating overall radar plots...")
    for metric in metrics_list:
        if metric in summary_table.columns:
            try:
                fig = plot_directional_radar(summary_table, metric)
                png_path = os.path.join(temp_dir, f"radar_overall_{metric}.png")
                pio.write_image(fig, png_path, width=500, height=500, scale=2)
                overall_radar_pngs.append(png_path)
                print(f" Generated overall: {metric}")
            except Exception as e:
                print(f" Failed overall {metric}: {e}")
                overall_radar_pngs.append(None)
        else:
            print(f" Missing column: {metric}")
            overall_radar_pngs.append(None)

    # === Generate segment radar plots  ===
    segment_metrics = ['total_duration', 'total_distance', 'avg_speed',
                       'avg_acceleration', 'avg_jerk', 'reaction_time']
    segment_radar_pngs = []  

    if one_row_per_segment is not None and not one_row_per_segment.empty:
        try:
            print("\nGenerating segment radar plots...")
            figs = plot_segment_directional_radar(one_row_per_segment, *segment_metrics)
            print("Number of figures returned:", len(figs))

            for i, fig in enumerate(figs):
                metric_idx = i // 2
                direction = "return" if i % 2 == 0 else "outbound"
                metric = segment_metrics[metric_idx]
                png_path = os.path.join(temp_dir, f"segment_radar_{metric}_{direction}.png")
                if fig is not None:
                    pio.write_image(fig, png_path, width=600, height=600, scale=2)
                    segment_radar_pngs.append(png_path)
                    print(f" Generated segment: {metric} - {direction}")
                else:
                    segment_radar_pngs.append(None)
        except Exception as e:
            print(f"Failed to generate segment radars: {e}")
            segment_radar_pngs = [None] * 12
    else:
        print("No segment data available for radar plots.")
        segment_radar_pngs = [None] * 12

    # No data case
    if not overall_radar_pngs and all(p is None for p in segment_radar_pngs):
        story.append(Spacer(1, 0.2 * inch))
        story.append(Paragraph("<i>No radar data available.</i>", getSampleStyleSheet()['Normal']))
        return story

    # === Build pages: 3 metrics per page ===
    blocks_per_page = 2
    total_metrics = len(metrics_list)  # 5

    for page_start in range(0, total_metrics, blocks_per_page):
        if page_start > 0:
            story.append(PageBreak())

        # === Header on every page ===
        story.append(Spacer(1, 0.01 * inch))
        story.append(create_badge_heading(
            "Directional Radar Analysis of Movement",
            width=7.5*inch,
            height=0.5*inch,
            badge_color=HexColor("#333333"),
            font_size=16,
            corner_radius=0.25*inch,
            shadow_offset=6
        ))
        story.append(Spacer(1, 0.15 * inch))

        # === Add up to 3 metric blocks ===
        for idx in range(page_start, min(page_start + blocks_per_page, total_metrics)):
            metric = metrics_list[idx]
            display_name = metric_display[metric]
            orange_box = create_badge_heading(
                #metric.replace('_', ' ').title(),
                display_name,
                width=3.75*inch,
                height=0.5*inch,
                badge_color=HexColor('#F7931E'),
                text_color=HexColor("#333333"),
                font_size=18,
                corner_radius=0.2*inch,
                shadow_offset=4,
                shadow_color=HexColor('#CCCCCC'),
                font_name="Helvetica-Bold",
                align='LEFT'
            )

            # Radars: overall (1) + segment return & outbound (2)
            overall_path = overall_radar_pngs[idx] if idx < len(overall_radar_pngs) else None
            segment_start = idx * 2
            segment_paths = segment_radar_pngs[segment_start:segment_start + 2]

            images = []
            for path in [overall_path] + segment_paths:
                if path and os.path.exists(path):
                    img = ReportLabImage(path, width=2.6*inch, height=2.6*inch)
                    img.hAlign = 'CENTER'
                    images.append(img)
                else:
                    images.append(Paragraph("No Data", getSampleStyleSheet()['Normal']))

            radar_table = Table([images], colWidths=[2.5*inch]*3)
            radar_table.setStyle(TableStyle([
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('LEFTPADDING', (0,0), (-1,-1), 0),
                ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ]))

            block = Table([[orange_box], [radar_table]], colWidths=[7.5*inch])
            block.setStyle(TableStyle([
                #('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('VALIGN', (0,0), (-1,-1), 'CENTER'),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ]))

            story.append(block)
            story.append(Spacer(1, 0.1 * inch))
            story.append(HRFlowable(
                width="100%", thickness=0.5, color=HexColor("#333333"),
                spaceBefore=10, spaceAfter=15, hAlign='CENTER'
            ))

        # === If this is the last page, add Reaction Time ===
        if page_start + blocks_per_page >= total_metrics:
            story.append(Spacer(1, 0.25 * inch))

            rt_orange = create_badge_heading(
                "Reaction Time (s)",
                width=3.5*inch,
                height=0.5*inch,
                badge_color=HexColor('#F7931E'),
                text_color=HexColor("#333333"),
                font_size=18,
                corner_radius=0.2*inch,
                shadow_offset=4,
                shadow_color=HexColor('#CCCCCC'),
                font_name="Helvetica-Bold",
                align='LEFT'
            )

            rt_paths = segment_radar_pngs[-2:]  # last 2 = reaction time return + outbound

            rt_images = []
            for path in rt_paths:
                if path and os.path.exists(path):
                    img = ReportLabImage(path, width=3.0*inch, height=3.0*inch)
                    img.hAlign = 'CENTER'
                    rt_images.append(img)
                else:
                    rt_images.append(Paragraph("No Data", getSampleStyleSheet()['Normal']))

            rt_table = Table([rt_images], colWidths=[3.5*inch, 3.5*inch])
            rt_table.setStyle(TableStyle([
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('LEFTPADDING', (0,0), (-1,-1), 20),
                ('RIGHTPADDING', (0,0), (-1,-1), 20),
            ]))

            rt_block = Table([[rt_orange], [rt_table]], colWidths=[7.5*inch])
            rt_block.setStyle(TableStyle([
                #('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('VALIGN', (0,0), (-1,-1), 'CENTER'),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ]))

            story.append(rt_block)
            story.append(Spacer(1, 0.2 * inch))

    return story


#page 4 
def build_pages_per_segment_details(patient_metadata, segment_df, aggregated_df, df_with_metrics, temp_dir, template_svg='renamed_muscles.svg',create_highlighted_svg_for_segment=None):
    styles = getSampleStyleSheet()
    seg_title_style = ParagraphStyle(
        'SegTitle', parent=styles['Heading2'], fontSize=16, spaceAfter=8,
        textColor=HexColor("#003366"), alignment=TA_CENTER, fontName='Helvetica-Bold'
    )
    from matplotlib.patches import Circle
    story = []

    # Fixed trajectory bounds
    GLOBAL_X_MIN, GLOBAL_X_MAX = -18.63, 19.56
    GLOBAL_Y_MIN, GLOBAL_Y_MAX = 3.38, 41.57
    #IMG_SIZE_INCHES = 2.5
    DPI = 110
    ORIGIN = (0, 23)
    DIRECTION_COORDINATES = {v: k for k, v in COORDINATE_DIRECTIONS.items()}

    # Muscle dimensions (10cm x 5.9cm converted to inches)
    MUSCLE_WIDTH_CM = 9.25
    MUSCLE_HEIGHT_CM = 5.9
    MUSCLE_WIDTH_INCHES = MUSCLE_WIDTH_CM / 2.54  # = 3.937"
    MUSCLE_HEIGHT_INCHES = MUSCLE_HEIGHT_CM / 2.54  # = 2.323"

    unique_segments = sorted(segment_df['segment_id'].unique())

    for seg_id in unique_segments:
        page_content = []

        # === Get Data ===
        agg_row = aggregated_df[aggregated_df['segment_id'] == seg_id]
        if agg_row.empty:
            print(f"No data for segment {seg_id}")
            continue

        seg_agg = agg_row.iloc[0]
        direction = seg_agg.get('direction', 'Unknown')
        phase = seg_agg.get('phase', 'Unknown')

        seg_row = segment_df[segment_df['segment_id'] == seg_id]
        start_idx = end_idx = None
        if not seg_row.empty:
            info = seg_row.iloc[0]
            start_idx = int(info.get('start_idx', 0))
            end_idx = int(info.get('end_idx', 0))

        # === Title/Badge Heading ===
        page_content.append(Spacer(1, 0.01 * inch))
        page_content.append(create_badge_heading(
            f"Segment {seg_id} – {direction.title()} ({phase})"
        ))
        page_content.append(Spacer(1, 0.1 * inch))

        # === Generate Trajectory PNG ===
        trajectory_png = None
        if start_idx is not None:
            try:
                seg_data = df_with_metrics.iloc[start_idx:end_idx+1]
                if len(seg_data) > 1:
                    traj_path = os.path.join(temp_dir, f"traj_{seg_id}.png")
                    fig, ax = plt.subplots(figsize=(2.5, 2.5), dpi=DPI)

                    x, y = seg_data['x'].values, seg_data['y'].values
                    ax.plot(x, y, color='#B3B3B3', linewidth=2.5, alpha=0.95, label='Actual Path')
                    ax.plot(x, y, 'o', color='black', markersize=1.5, alpha=0.4)

                    ax.plot(x[0], y[0], 'o', color='#004CFF', markersize=4.5,
                            markeredgecolor='black', markeredgewidth=0.5, label='Start')
                    ax.plot(x[-1], y[-1], 'o', color='#FF8C00', markersize=4.5,
                            markeredgecolor='black', markeredgewidth=0.5, label='End')

                    # Intended direction line
                    if direction in DIRECTION_COORDINATES:
                        tx, ty = DIRECTION_COORDINATES[direction]
                        ax.plot([ORIGIN[0], tx], [ORIGIN[1], ty],
                                color='#FF0000', linewidth=1, linestyle='-', 
                                alpha=0.6, label='Ideal Path')

                    ax.set_xlim(GLOBAL_X_MIN, GLOBAL_X_MAX)
                    ax.set_ylim(GLOBAL_Y_MIN, GLOBAL_Y_MAX)
                    ax.set_aspect('equal', 'box')
                    ax.set_xlabel('X coordinate (cm)', fontsize=9,fontweight='bold')
                    ax.set_ylabel('Y coordinate (cm)', fontsize=9,fontweight='bold')
                    ax.grid(True, alpha=0.4)
                    ax.legend(loc='upper right', fontsize=4.5, framealpha=0.8,
                             fancybox=False, edgecolor='gray', handlelength=1,
                             handletextpad=0.5, labelspacing=0.3)

                    fig.savefig(traj_path, dpi=DPI, bbox_inches='tight', 
                               pad_inches=0.04, facecolor='white')
                    plt.close(fig)
                    trajectory_png = traj_path
            except Exception as e:
                print(f"Trajectory generation failed for seg {seg_id}: {e}")

        # === Side-by-Side: Muscle PNG + Trajectory ===
        items = []

        # Left: Muscle Map Flowable with NEW dimensions (10cm x 5.9cm)
        muscle_flowable = MuscleMapFlowable(
            seg_id=seg_id,
            df=aggregated_df,
            create_highlighted_svg_for_segment=create_highlighted_svg_for_segment,
            temp_dir=temp_dir,
            rect_width_inches=MUSCLE_WIDTH_INCHES,   # 10cm = 3.937"
            rect_height_inches=MUSCLE_HEIGHT_INCHES, # 5.9cm = 2.323"
            template_svg=template_svg
        )
        items.append(muscle_flowable)

        # Right: Trajectory Image (scale to match muscle height)
        if trajectory_png and os.path.exists(trajectory_png):
            # Scale trajectory to same height as muscle map
            traj_img = ReportLabImage(trajectory_png, 
                           width=3.1 * inch , 
                           height=2.5 * inch)
            items.append(traj_img)
        else:
            items.append(Paragraph("Trajectory N/A", styles["Normal"]))

        # Calculate column widths
        muscle_width = MUSCLE_WIDTH_INCHES * inch
        traj_width = 3.1 * inch   # Square trajectory
        gap = 0.3 * inch  # Minimal gap between them

        # Create side-by-side table
        side_table = Table([items], colWidths=[muscle_width, traj_width])
        side_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, 0), 'CENTER'),      # Muscle left-aligned
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),      # Trajectory left-aligned
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),    # Top-aligned vertically
            ('LEFTPADDING', (0, 0), (-1, -1), 0),   # No left padding
            ('RIGHTPADDING', (0, 0), (0, 0), gap),  # Gap after muscle
            ('RIGHTPADDING', (1, 0), (1, 0), 0),    # No padding after trajectory
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))

        page_content.append(side_table)
        page_content.append(Spacer(1, 0.2 * inch))  # Space after side-by-side

        # === (tables, metrics, etc.) ===
        agg_row = aggregated_df[aggregated_df['segment_id'] == seg_id]
        if not agg_row.empty:
            seg_agg = agg_row.iloc[0]

            # Prepare metrics data
            metrics = [
                ('Duration', seg_agg.get('total_duration', 0), 's'),
                ('Distance', seg_agg.get('total_distance', 0), 'cm'),
                ('Reaction Time', seg_agg.get('reaction_time', 0), 's'),
                ('Path Straigthness', seg_agg.get('path_straightness', 0)*100,'%'),
                ('Peak Speed', seg_agg.get('max_speed', 0), 'cm/s'),
                ('Speed', seg_agg.get('avg_speed', 0), 'cm/s'),
                ('Acceleration', seg_agg.get('avg_acceleration', 0), 'cm/s²'),
                ('Jerk', seg_agg.get('avg_jerk', 0), 'cm/s³'),

            ]

            # Create and add the metrics flowable
            metrics_flowable = MetricsBoxFlowable(metrics, available_width=7.27*inch)
            page_content.append(metrics_flowable)
            page_content.append(Spacer(1, 0.2 * inch))
        # ... your existing code for metrics tables, charts, etc.
        page_content.append(Spacer(1, 0.1 * inch))


        # Pie chart definitions
        # Pie chart definitions (single-line titles for uniformity)
        pie_definitions = [
            ("Segment Duration",
             seg_agg.get('no_movement_duration', 0),
             seg_agg.get('total_duration', 0) - seg_agg.get('no_movement_duration', 0) or 0,
             ["No Move", "Move"]),
            ("Movement Direction",
             seg_agg.get('movement_count_in_intended_direction', 0),
             seg_agg.get('movement_count', 0) - seg_agg.get('movement_count_in_intended_direction', 0) or 0,
             ["Intended", "Other"]),
            ("Movement Duration",
             seg_agg.get('duration_in_intended_direction', 0),
             seg_agg.get('total_duration', 0) - seg_agg.get('duration_in_intended_direction', 0) or 0,
             ["Intended", "Other"]),
            ("Movement Distance",
             seg_agg.get('displacement_in_intended_direction', 0),
             seg_agg.get('total_distance', 0) - seg_agg.get('displacement_in_intended_direction', 0) or 0,
             ["Intended", "Other"]),
        ]

        pie_images = []
        for j, (title, v1, v2, _) in enumerate(pie_definitions):
            v1 = max(0, float(v1 or 0))  # Blue/No Move/In-Axis/etc.
            v2 = max(0, float(v2 or 0))
            sizes = [v1,v2]  # [blue, orange]
            total = sum(sizes)
            if total == 0:
                sizes = [1, 0]

            # Create pie chart with buffer for labels
            fig, ax = plt.subplots(figsize=(1.7, 1.7), dpi=110)  # Slight increase to match new Image size
            ax.axis('equal')

            # Draw pie (blue first)
            wedges, texts, autotexts = ax.pie(sizes, colors=['#40403F', '#FF8C00'], startangle=90,
                                  wedgeprops={'edgecolor': 'black', 'linewidth': 0.5},
                                  autopct='%1.0f%%', textprops={'color': 'white', 'size': 8, 'weight': 'bold'})
            if len(autotexts) > 0:
                autotexts[0].set_color('white')  # Blue slice percentage in white
            if len(autotexts) > 1:
                autotexts[1].set_color('black')  # Orange slice percentage in black

            # Black circle border (unchanged)
            ax.add_patch(Circle((0, 0), radius=1, color='black', fill=False, lw=0.5))

            # Title (single-line, uniform)
            ax.text(-0.65, -1.35, title, ha='left', va='center', fontsize=7, color='black', weight='medium', transform=ax.transData)
            ax.set_title('')

            # Fixed extents to prevent clipping (wider for labels)
            ax.set_xlim(-1.85, 1.65)
            ax.set_ylim(-1.6, 1.2)

            # Orange leader/label (CORRECTED: full blue offset + half orange, like original)
            blue_full_angle = sizes[0] * 360 / total
            orange_slice_angle = 90 + (blue_full_angle + (sizes[1] * 180 / total))
            orange_slice_rad = np.radians(orange_slice_angle)
            line_start_x = 0.85 * np.cos(orange_slice_rad)
            line_start_y = 0.85 * np.sin(orange_slice_rad)
            orange_rad = np.radians(45)  # Fixed end
            line_end_x = 1.3 * np.cos(orange_rad)
            line_end_y = 1.3 * np.sin(orange_rad)
            ax.plot([line_start_x, line_end_x], [line_start_y, line_end_y], color='#FF8C00', linewidth=1, solid_capstyle='round')

            # Orange label
            orange_labels = ["Movt", "Off-axis", "Off-Axis", "Off-Axis"]
            label_text = orange_labels[j] if j < len(orange_labels) else "Other"
            label_x = line_end_x + (0.15 if line_end_x > 0 else -0.15)
            label_ha = 'left' if line_end_x > 0 else 'right'
            ax.text(label_x, line_end_y, label_text, ha=label_ha, va='center',
                    fontsize=5.7, color='black', weight='medium')

            # Blue leader/label (unchanged, already correct)
            blue_slice_angle = 90 + (sizes[0] / 2) * 360 / total
            blue_slice_rad = np.radians(blue_slice_angle)
            line_start_x = 0.85 * np.cos(blue_slice_rad)
            line_start_y = 0.85 * np.sin(blue_slice_rad)
            blue_rad = np.radians(135)  # Fixed end
            line_end_x = 1.3 * np.cos(blue_rad)
            line_end_y = 1.3 * np.sin(blue_rad)
            ax.plot([line_start_x, line_end_x], [line_start_y, line_end_y], color='#40403F', linewidth=1, solid_capstyle='round')

            blue_labels = ["No Movt", "In-Axis", "In-Axis", "In-Axis"]
            label_text = blue_labels[j] if j < len(blue_labels) else "Other"
            label_x = line_end_x + (0.15 if line_end_x > 0 else -0.15)
            label_ha = 'left' if line_end_x > 0 else 'right'
            ax.text(label_x, line_end_y, label_text, ha=label_ha, va='center',
                    fontsize=5.7, color='black', weight='medium')

            # Save full square figure (no tight bbox)
            p = os.path.join(temp_dir, f"pie_{seg_id}_{j}.png")
            fig.savefig(p, dpi=110, facecolor='white', pad_inches=0.1, bbox_inches=None)
            plt.close(fig)

            pie_images.append(ReportLabImage(p, width=1.65*inch, height=1.65*inch))

        # Table: Wider cols to fill page, zero padding on ends
        pie_width = 1.65 * inch
        pie_table = Table([pie_images], colWidths=[pie_width] * 4)
        pie_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (0, 0), 0),       # Zero left on first
            ('LEFTPADDING', (1, 0), (3, 0), 8),       # 8pt left on 2nd-4th
            ('RIGHTPADDING', (0, 0), (2, 0), 8),      # 8pt right on 1st-3rd
            ('RIGHTPADDING', (3, 0), (3, 0), 0),      # Zero right on last
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        page_content.append(pie_table)
        page_content.append(Spacer(1, 0.1 * inch))

        # === Summary Section ===
        """summary_style = ParagraphStyle(
            'SummaryHeading',
            parent=styles['Heading3'],
            fontSize=12,
            textColor=HexColor("#003366"),
            fontName='Helvetica-Bold',
            spaceAfter=0,
            spaceBefore=0
        )

        page_content.append(Paragraph("Summary", summary_style))

        # Generate dynamic summary (at least 5 lines)
        direction_accuracy = seg_agg.get('movement_count_in_intended_direction', 0) / max(seg_agg.get('movement_count', 1), 1) * 100
        reaction_time = seg_agg.get('reaction_time', 0)
        avg_speed = seg_agg.get('avg_speed', 0)

        summary_text = f"
        The movement segment demonstrated {'good' if direction_accuracy > 70 else 'moderate'} directional control 
        with {direction_accuracy:.1f}% of movements occurring in the intended direction. 
        The average speed was {avg_speed:.2f} cm/s with a reaction time of {reaction_time:.3f} seconds. 
        Overall trajectory smoothness was {'within acceptable limits' if seg_agg.get('avg_jerk', 0) < 100 else 'variable'}, 
        indicating {'consistent' if seg_agg.get('avg_jerk', 0) < 100 else 'moderately inconsistent'} motor control throughout the segment.
        "

        summary_para_style = ParagraphStyle(
            'SummaryBody',
            parent=styles['Normal'],
            fontSize=9,
            leading=14,
            textColor=HexColor("#333333"),
            alignment=TA_JUSTIFY
        )

        page_content.append(Paragraph(summary_text.strip(), summary_para_style))
        page_content.append(Spacer(1, 0.05 * inch))"""
        #from reportlab.platypus import KeepTogether
        #story.append(KeepTogether(page_content))
        story.extend(page_content)
        story.append(PageBreak())

    return story




"""generation of pdf with header and footer"""
def generate_movement_report_pdf_complete(
    patient_metadata, summary_table, df_with_metrics, one_row_per_segment,
    segment_df, aggregated_df, session_filename, session_date,
    logo_path=None, output_dir='./reports/',
    template_svg=None,
    create_highlighted_svg_for_segment=None
):
    """
    Main PDF generator – now super clean and modular.
    Calls one function per page/section → perfect readability and maintainability.
    """
    
    os.makedirs(output_dir, exist_ok=True)
    #session_name = Path(session_filename).stem
    pdf_path = os.path.join(output_dir, f"movement_report_complete.pdf")
    
    # ====================== PDF DOCUMENT SETUP ======================
    doc = BaseDocTemplate(
        pdf_path,
        pagesize=A4,
        topMargin=0.01*inch,
        leftMargin=0.5*inch,
        rightMargin=0.5*inch,
        bottomMargin=.01*inch,
    )
    temp_dir = tempfile.mkdtemp()
    
    portrait_frame = Frame(
        doc.leftMargin, 
        doc.bottomMargin + 0.75*inch,
        doc.width, 
        doc.height - 1.5*inch,
        id='portrait_frame'
    )
    
    # Create page template with imported header/footer function
    portrait_template = PageTemplate(
        id='Portrait', 
        frames=[portrait_frame], 
        onPage=lambda c, d: draw_header_footer(
                c, d,
                logo=logo_path))
    
    # Add template to document
    doc.addPageTemplates([portrait_template])
    
    # Rest of your code...
    story = []

    # Page 1 – Cover + Trajectory
    story.extend(build_page_1_cover_and_trajectory(
        patient_metadata=patient_metadata,
        df_with_metrics=df_with_metrics,
        temp_dir=temp_dir,
        table_png_path='armable.png',
        #session_filename=session_filename,
        session_date=session_date,
        #filename=filename
    ))
    story.append(PageBreak())
    
    # Pages 3+ – Segment Radars (4 per page)
    story.extend(build_pages_segment_radars(
        one_row_per_segment=one_row_per_segment,
        temp_dir=temp_dir,summary_table=summary_table
    ))
    story.append(PageBreak())
    
    # Pages N+ – One full page per segment
    story.extend(build_pages_per_segment_details(
        patient_metadata=patient_metadata,
        segment_df=segment_df,
        aggregated_df=aggregated_df,
        df_with_metrics=df_with_metrics,
        temp_dir=temp_dir,
        template_svg='renamed_muscles.svg',
        create_highlighted_svg_for_segment=create_highlighted_svg_for_segment
    ))

    # ====================== GENERATE PDF ======================
    try:
        doc.build(story)
        print(f"\nPDF Report generated successfully!")
        print(f"   → {pdf_path}")
    except Exception as e:
        print(f"\nError building PDF: {e}")
        raise
    finally:
        # Always clean up temp files
        if os.makedirs(temp_dir, exist_ok=True):  # in case of error
            shutil.rmtree(temp_dir, ignore_errors=True)

    return pdf_path

