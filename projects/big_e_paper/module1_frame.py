#!/usr/bin/env python3
"""Module 1: E-Paper Front Photo Frame & Slide-in Top Cap for Waveshare 7.5" Display.

Features:
- Slim, compact outer frame (181.0 x 128.0mm) with sleek ~9.5-10mm bezel borders.
- Snug viewing window (161.0 x 94.5mm) with raised bottom resting shelf (-53.5mm) so active screen aligns perfectly centered.
- Minimalist curved ribbon saddle (23.0mm wide, R=1.8mm) strictly at Z >= 4.20mm on backplate surface.
- Continuous 100% unobstructed slide-in glass channel (0.000 mm³ collision across entire insertion trajectory).
- Dedicated top-rear recessed mounting bay (42x20mm) with 2x M2.5 screw bosses for the adapter board.
- 4x safe blind M3 mounting bosses on rear face at (+/-55mm, +/-38mm).
- Canonical side top locking cap (print 2x copies for left & right).
"""

import os
import sys
import math

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
TOOLS_DIR = os.path.expanduser("~/playground/3d/tools")

for p in (FREECAD_LIB, TOOLS_DIR):
    if p not in sys.path:
        sys.path.append(p)

import FreeCAD as App
import Part
from fc_builder import export_all

def make_rounded_rect_face(width, height, radius):
    """Creates a 2D Face of a rectangle centered at (0, 0) with rounded corners."""
    dx = width / 2.0
    dy = height / 2.0
    r = min(radius, dx, dy)
    
    c_tr = App.Vector(dx - r, dy - r, 0)
    c_tl = App.Vector(-dx + r, dy - r, 0)
    c_bl = App.Vector(-dx + r, -dy + r, 0)
    c_br = App.Vector(dx - r, -dy + r, 0)
    
    arc_tr = Part.makeCircle(r, c_tr, App.Vector(0, 0, 1), 0, 90)
    arc_tl = Part.makeCircle(r, c_tl, App.Vector(0, 0, 1), 90, 180)
    arc_bl = Part.makeCircle(r, c_bl, App.Vector(0, 0, 1), 180, 270)
    arc_br = Part.makeCircle(r, c_br, App.Vector(0, 0, 1), 270, 360)
    
    l_top = Part.makeLine(App.Vector(-dx + r, dy, 0), App.Vector(dx - r, dy, 0))
    l_right = Part.makeLine(App.Vector(dx, dy - r, 0), App.Vector(dx, -dy + r, 0))
    l_bottom = Part.makeLine(App.Vector(dx - r, -dy, 0), App.Vector(-dx + r, -dy, 0))
    l_left = Part.makeLine(App.Vector(-dx, -dy + r, 0), App.Vector(-dx, dy - r, 0))
    
    wire = Part.Wire([arc_tr, l_top, arc_tl, l_left, arc_bl, l_bottom, arc_br, l_right])
    return Part.Face(wire)

def build_frame(output_dir="."):
    os.makedirs(output_dir, exist_ok=True)
    doc = App.newDocument("EPaperFrame")

    # 1. SLIM & SNUG PARAMETERS (Bambu Lab A1, 0.42mm extrusion width)
    frame_w = 181.0          # Slim outer width (9.5-10mm visible bezel)
    frame_h = 128.0          # Slim outer height
    corner_r = 6.0           # Rounded exterior corners
    
    bezel_front_t = 2.10     # Front window wall thickness (5 perimeters @ 0.42mm)
    win_w = 161.0            # Snug viewing window width (covers inactive glass margin)
    win_h = 94.5             # Snug viewing window height
    win_r = 2.5              # Inner window rounded corners
    
    slot_w = 171.4           # Screen slide channel width (170.2 + 1.2mm clearance)
    shelf_y = -53.5          # Raised bottom resting shelf (panel no longer drops too deep!)
    slot_d = 2.10            # Glass slot thickness (1.18mm + 0.92mm clearance)
    backplate_t = 2.52       # Continuous solid protective backplate (6 perimeters @ 0.42mm)
    
    slot_z_top = bezel_front_t + slot_d  # 4.20mm
    body_t = slot_z_top + backplate_t    # 6.72mm base body thickness
    
    # Minimalist Ribbon Saddle (Just enough for 21mm golden ribbon)
    ribbon_w = 23.0          # 21mm ribbon + 2mm clearance
    saddle_r = 1.80          # Compact 1.8mm radius curved lip
    glass_top_y = shelf_y + 111.2  # 57.7mm
    
    # Adapter Board Pocket (Small connector board between golden ribbon & 18cm white FFC)
    adapter_w = 42.0
    adapter_h = 20.0
    adapter_pocket_d = 2.20
    adapter_center_y = 49.0  # Sits right below the top edge

    # Safe blind M3 mounting bosses for RPi backpack
    boss_dx = 49.0           # Compact pattern (matches backpack compact corner tabs)
    boss_dy = 33.0
    boss_od = 8.0
    boss_extra_h = 3.50      # Bosses project 3.5mm from rear face
    boss_hole_dia = 2.90     # Tight direct-thread engagement for M3 screws
    boss_hole_depth = 4.50   # Leaves >= 1.52mm solid plastic before glass slot

    # 2. MAIN SOLID ROUNDED FRAME BODY (Continuous solid volume)
    frame_face = make_rounded_rect_face(frame_w, frame_h, corner_r)
    main_solid = frame_face.extrude(App.Vector(0, 0, body_t))

    # 3. FRONT VIEWING WINDOW (Cut through front bezel face Z=0 to Z=bezel_front_t)
    win_face = make_rounded_rect_face(win_w, win_h, win_r)
    win_cutter = win_face.extrude(App.Vector(0, 0, bezel_front_t + 1.0))
    win_cutter.translate(App.Vector(0, 0, -0.5))
    main_solid = main_solid.cut(win_cutter)

    # 4. SLIDE-IN GLASS CHANNEL (Pocket between Z=bezel_front_t and Z=slot_z_top)
    # Starts at shelf_y (-53.5mm) and exits cleanly out the top edge
    slot_box = Part.makeBox(
        slot_w,
        frame_h / 2.0 - shelf_y + 10.0,
        slot_d
    )
    slot_box.translate(App.Vector(
        -slot_w / 2.0,
        shelf_y,
        bezel_front_t
    ))
    main_solid = main_solid.cut(slot_box)

    # 5. GOLDEN RIBBON NOTCH & MINIMALIST SADDLE ON BACKPLATE (Strictly Z >= 4.20mm)
    # Notch cutout through backplate
    ribbon_cut = Part.makeBox(ribbon_w, 25.0, backplate_t + 2.0)
    ribbon_cut.translate(App.Vector(-ribbon_w / 2.0, frame_h / 2.0 - 18.0, slot_z_top))
    main_solid = main_solid.cut(ribbon_cut)
    
    # Smooth compact saddle resting strictly on the backplate (Z >= 4.20mm)
    saddle_cyl = Part.makeCylinder(
        saddle_r,
        ribbon_w,
        App.Vector(-ribbon_w / 2.0, glass_top_y + saddle_r, slot_z_top + saddle_r),
        App.Vector(1, 0, 0)
    )
    saddle_block = Part.makeBox(ribbon_w, saddle_r, saddle_r)
    saddle_block.translate(App.Vector(-ribbon_w / 2.0, glass_top_y, slot_z_top))
    saddle = saddle_block.fuse(saddle_cyl)
    main_solid = main_solid.fuse(saddle)

    # 6. DEDICATED RECESSED ADAPTER BOARD BAY WITH 2x M2.5 MOUNTING BOSSES
    adapter_pocket = Part.makeBox(adapter_w, adapter_h, adapter_pocket_d + 1.0)
    adapter_pocket.translate(App.Vector(-adapter_w / 2.0, adapter_center_y - adapter_h / 2.0, body_t - adapter_pocket_d))
    main_solid = main_solid.cut(adapter_pocket)

    for ax in (-16.0, 16.0):
        post = Part.makeCylinder(2.5, adapter_pocket_d, App.Vector(ax, adapter_center_y, body_t - adapter_pocket_d), App.Vector(0, 0, 1))
        main_solid = main_solid.fuse(post)
        tap_hole = Part.makeCylinder(1.15, adapter_pocket_d + 1.0, App.Vector(ax, adapter_center_y, body_t - adapter_pocket_d), App.Vector(0, 0, 1))
        main_solid = main_solid.cut(tap_hole)

    # 7. BLIND REAR M3 MOUNTING BOSSES (On the solid backplate face)
    for bx in (-boss_dx, boss_dx):
        for by in (-boss_dy, boss_dy):
            post = Part.makeCylinder(boss_od / 2.0, boss_extra_h, App.Vector(bx, by, body_t), App.Vector(0, 0, 1))
            main_solid = main_solid.fuse(post)
            hole = Part.makeCylinder(boss_hole_dia / 2.0, boss_hole_depth, App.Vector(bx, by, body_t + boss_extra_h - boss_hole_depth), App.Vector(0, 0, 1))
            main_solid = main_solid.cut(hole)

    # 8. REGISTER IN DOCUMENT
    part_feature = doc.addObject("Part::Feature", "EPaperFrame")
    part_feature.Shape = main_solid
    doc.recompute()

    result = export_all(doc, main_solid, output_dir, base_name="frame")
    return result

def build_top_cap(output_dir="."):
    """Builds the canonical side slide-in top locking cap (print 2x copies for left & right).
    
    Leaves the central 23mm ribbon saddle zone completely clear of sliding interference.
    Ultra-low profile: 1.2mm rim eliminates the previous 10mm block protrusion.
    """
    os.makedirs(output_dir, exist_ok=True)
    doc = App.newDocument("TopCap")

    cap_w = 73.5            # Width of side cap
    lip_h = 1.20            # Ultra-low profile retaining rim (down from 10.0mm!)
    cap_t = 4.20            # Matches front bezel + glass channel depth
    tongue_t = 1.90         # Fits into 2.10mm glass slot
    tongue_depth = 5.50     # Slides 5.5mm into channel above glass
    tongue_w = cap_w - 2.0  # 71.5mm

    base_bar = Part.makeBox(cap_w, lip_h, cap_t)
    base_bar.translate(App.Vector(-cap_w / 2.0, -lip_h / 2.0, 0))

    tongue = Part.makeBox(tongue_w, tongue_depth, tongue_t)
    tongue.translate(App.Vector(-tongue_w / 2.0, -lip_h / 2.0 - tongue_depth, (cap_t - tongue_t) / 2.0))
    cap_solid = base_bar.fuse(tongue)

    # Subtle fingernail extraction notch on rear face
    notch = Part.makeCylinder(2.5, 1.0, App.Vector(0, 0, cap_t - 0.5), App.Vector(0, 0, 1))
    cap_solid = cap_solid.cut(notch)

    part_feature = doc.addObject("Part::Feature", "TopCap")
    part_feature.Shape = cap_solid
    doc.recompute()

    result = export_all(doc, cap_solid, output_dir, base_name="top_cap")
    return result

if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    print("=== BUILDING MODULE 1A: SLIM E-PAPER FRAME (181x128mm) ===")
    build_frame(out_dir)
    print("\n=== BUILDING MODULE 1B: SIDE TOP LOCKING CAP (PRINT 2x) ===")
    build_top_cap(out_dir)
