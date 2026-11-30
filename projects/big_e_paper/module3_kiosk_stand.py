#!/usr/bin/env python3
"""Module 3: Kiosk Tilt Stand & Weighted Elliptical Base with M5 Friction Clamp."""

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

def make_ellipse_face(r_major, r_minor):
    """Creates a 2D Face of an ellipse centered at (0, 0)."""
    e = Part.Ellipse()
    e.MajorRadius = float(max(r_major, r_minor))
    e.MinorRadius = float(min(r_major, r_minor))
    edge = e.toShape()
    wire = Part.Wire([edge])
    return Part.Face(wire)

def build_kiosk_stand(output_dir="."):
    os.makedirs(output_dir, exist_ok=True)
    doc = App.newDocument("KioskStand")

    # 1. PARAMETERS
    base_major_r = 70.0      # 140mm major axis (X)
    base_minor_r = 55.0      # 110mm minor axis (Y)
    base_t = 10.0            # Base plate thickness
    
    pillar_w = 32.0          # Pillar width (X)
    pillar_d = 22.0          # Pillar depth (Y)
    pillar_h = 75.0          # Riser pillar height
    
    # Hinge Tongue (mates into the 16.0mm gap between the backpack lugs)
    tongue_t = 15.60         # 16.0mm - 0.40mm clearance
    tongue_r = 11.0          # Matching 11.0mm radius
    neck_h = 24.0            # 24mm neck provides generous clearance above pillar shoulder
    pivot_hole_dia = 5.20    # M5 bolt clearance

    # Cable pass-through channel down the rear spine
    wire_ch_w = 8.0
    wire_ch_d = 7.0

    # 2. ELLIPTICAL BASE PLATE
    base_face = make_ellipse_face(base_major_r, base_minor_r)
    base_solid = base_face.extrude(App.Vector(0, 0, base_t))

    # Top bevel/chamfer on the base (subtracted cone/slope)
    top_bevel_face = make_ellipse_face(base_major_r - 2.5, base_minor_r - 2.5)
    bevel_solid = top_bevel_face.extrude(App.Vector(0, 0, 3.0))
    bevel_solid.translate(App.Vector(0, 0, base_t - 3.0))

    # 3. VERTICAL RISER PILLAR
    # Rounded rectangular pillar angled slightly backwards (5 degrees) for sleek stance
    p_face = Part.makeCircle(pillar_d / 2.0, App.Vector(-pillar_w/2.0 + pillar_d/2.0, 0, 0))
    p_box = Part.makeBox(pillar_w - pillar_d, pillar_d, pillar_h)
    p_box.translate(App.Vector(-(pillar_w - pillar_d) / 2.0, -pillar_d / 2.0, base_t))
    
    # Pillar rounded ends
    cyl1 = Part.makeCylinder(pillar_d / 2.0, pillar_h, App.Vector(-(pillar_w - pillar_d)/2.0, 0, base_t), App.Vector(0, 0, 1))
    cyl2 = Part.makeCylinder(pillar_d / 2.0, pillar_h, App.Vector((pillar_w - pillar_d)/2.0, 0, base_t), App.Vector(0, 0, 1))
    pillar = p_box.fuse(cyl1).fuse(cyl2)
    
    stand = base_solid.fuse(pillar)

    # 4. HINGE TONGUE (Top of pillar, hole elevated 24mm above shoulder, aligned along X for landscape tilt)
    tongue_center_z = base_t + pillar_h + neck_h
    # Center neck block (width tongue_t along X, depth 2*tongue_r along Y)
    t_box = Part.makeBox(tongue_t, 2 * tongue_r, neck_h)
    t_box.translate(App.Vector(-tongue_t / 2.0, -tongue_r, base_t + pillar_h))
    # Cylinder head with axis along X
    t_cyl = Part.makeCylinder(tongue_r, tongue_t, App.Vector(-tongue_t / 2.0, 0, tongue_center_z), App.Vector(1, 0, 0))
    tongue = t_box.fuse(t_cyl)
    
    # M5 Pivot Hole through the tongue along X
    p_hole = Part.makeCylinder(pivot_hole_dia / 2.0, tongue_t + 4.0, App.Vector(-tongue_t / 2.0 - 2.0, 0, tongue_center_z), App.Vector(1, 0, 0))
    tongue = tongue.cut(p_hole)
    
    stand = stand.fuse(tongue)

    # 5. REAR SPINE CABLE CHANNEL
    # Routes the micro-USB cable down the back of the pillar into the base
    cable_cut = Part.makeBox(wire_ch_w, wire_ch_d + 5.0, pillar_h)
    cable_cut.translate(App.Vector(-wire_ch_w / 2.0, pillar_d / 2.0 - wire_ch_d, base_t))
    stand = stand.cut(cable_cut)

    # Cable exit groove on underside of the base
    base_groove = Part.makeBox(wire_ch_w + 2.0, base_minor_r, 4.0)
    base_groove.translate(App.Vector(-(wire_ch_w + 2.0) / 2.0, 0, -1.0))
    stand = stand.cut(base_groove)

    # 6. UNDERSIDE RUBBER FEET POCKETS (4x 10mm circular recesses, 1.5mm deep)
    for fx in (-45.0, 45.0):
        for fy in (-32.0, 32.0):
            foot_pocket = Part.makeCylinder(5.2, 2.0, App.Vector(fx, fy, -0.5), App.Vector(0, 0, 1))
            stand = stand.cut(foot_pocket)

    part_feature = doc.addObject("Part::Feature", "KioskStand")
    part_feature.Shape = stand
    doc.recompute()

    result = export_all(doc, stand, output_dir, base_name="kiosk_stand")
    return result

def build_thumb_knob(output_dir="."):
    """Builds an ergonomic knurled thumb knob holding an M5 hex nut for friction adjustment."""
    os.makedirs(output_dir, exist_ok=True)
    doc = App.newDocument("ThumbKnob")

    knob_dia = 26.0
    knob_h = 10.0
    m5_nut_w = 8.20          # M5 hex nut flat-to-flat (8.0mm + 0.2mm clearance)
    m5_nut_depth = 4.50
    m5_hole_dia = 5.30

    # Base cylinder
    body = Part.makeCylinder(knob_dia / 2.0, knob_h)

    # Fluted / knurled grip cuts around perimeter
    for i in range(12):
        angle = math.radians(i * 30)
        gx = (knob_dia / 2.0) * math.cos(angle)
        gy = (knob_dia / 2.0) * math.sin(angle)
        groove = Part.makeCylinder(2.2, knob_h + 2.0, App.Vector(gx, gy, -1.0), App.Vector(0, 0, 1))
        body = body.cut(groove)

    # Center M5 through-hole
    center_hole = Part.makeCylinder(m5_hole_dia / 2.0, knob_h + 2.0, App.Vector(0, 0, -1.0), App.Vector(0, 0, 1))
    body = body.cut(center_hole)

    # Captive M5 Hex Nut Socket
    r = m5_nut_w / math.sqrt(3.0)
    pts = []
    for i in range(6):
        a = math.radians(60 * i + 30)
        pts.append(App.Vector(r * math.cos(a), r * math.sin(a), 0))
    pts.append(pts[0])
    hex_wire = Part.makePolygon(pts)
    hex_face = Part.Face(hex_wire)
    hex_prism = hex_face.extrude(App.Vector(0, 0, m5_nut_depth + 1.0))
    hex_prism.translate(App.Vector(0, 0, knob_h - m5_nut_depth))
    body = body.cut(hex_prism)

    part_feature = doc.addObject("Part::Feature", "M5ThumbKnob")
    part_feature.Shape = body
    doc.recompute()

    result = export_all(doc, body, output_dir, base_name="thumb_knob")
    return result

if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    print("=== BUILDING MODULE 3A: KIOSK STAND & ELLIPTICAL BASE ===")
    build_kiosk_stand(out_dir)
    print("\n=== BUILDING MODULE 3B: M5 FRICTION THUMB KNOB ===")
    build_thumb_knob(out_dir)
