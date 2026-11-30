#!/usr/bin/env python3
"""Module 2: Raspberry Pi 3B+ Backpack Enclosure with Ports & Hinge Clevis.

Features:
- Micro-USB power port (18x12mm rounded slot) on the TOP wall (+Y) at X=-31.9mm, Z=20.5mm.
  Cutter stops at the inner wall face, leaving the M2.5 standoff 100% intact and undamaged.
- Completely open USB-A / Ethernet right wall (56x24mm) for easy slide-in & full access.
- Mating rim ribbon safety tunnel (30x2.5mm) on top edge so case never pinches white FFC ribbon against frame.
- Top FFC ribbon slot cleanly cutting through top wall.
- MicroSD card slot aligned to underside of PCB (Z=25.0mm) with outer thumb scoop.
- Completely flush interior cavity (ears fused BEFORE cutting cavity, zero internal bumps).
- Organic rounded mounting ears with M3 clearance holes.
- Asymmetrical RPi 3B+ mounting standoffs (-39.0mm / +19.0mm offset).
- Rear dual clevis hinge lugs for kiosk tilt stand.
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

def make_cut_box_y(width_x, depth_y, height_z, r):
    """Creates a rounded cutter that penetrates along the Y axis."""
    f = make_rounded_rect_face(width_x, height_z, r)
    s = f.extrude(App.Vector(0, 0, depth_y))
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90)
    s.translate(App.Vector(0, -depth_y / 2.0, 0))
    return s

def build_backpack(output_dir="."):
    os.makedirs(output_dir, exist_ok=True)
    doc = App.newDocument("RPiBackpack")

    # 1. PARAMETERS
    cavity_w = 87.0          # X: 85.0 + 2.0mm clearance
    cavity_h = 58.0          # Y: 56.0 + 2.0mm clearance
    cavity_depth = 28.0      # Z: RPi (17mm) + HAT (10mm) + clearance
    wall_t = 2.52            # 6 perimeters @ 0.42mm
    corner_r = 6.0
    
    box_w = cavity_w + 2 * wall_t  # 92.04 mm
    box_h = cavity_h + 2 * wall_t  # 63.04 mm
    box_depth = cavity_depth + wall_t  # 30.52 mm

    # Frame Mounting Ears (Matches frame bosses at +/-49mm, +/-33mm)
    mount_dx = 49.0
    mount_dy = 33.0
    ear_radius = 5.50
    ear_t = 3.50
    m3_hole_dia = 3.60       # Generous clearance for M3 screws

    # True Asymmetrical RPi 3B+ Standoffs (PCB: 85x56mm)
    rpi_x_left = -39.0
    rpi_x_right = 19.0
    rpi_y_offset = 24.5
    rpi_standoff_h = 4.0
    rpi_standoff_od = 6.0
    rpi_hole_dia = 2.40      # Pilot hole for M2.5 screws

    # Hinge Clevis Lugs (on rear face Z = box_depth, aligned along X for landscape tilt)
    clevis_spacing = 16.0
    clevis_lug_t = 6.0
    clevis_height = 24.0     # 24mm provides generous clearance for 0-90 deg tilt
    clevis_radius = 11.0     # 11mm radius eliminates collision with stand
    clevis_hole_dia = 5.20   # M5 bolt clearance

    # 2. MAIN ENCLOSURE BODY
    outer_face = make_rounded_rect_face(box_w, box_h, corner_r)
    outer_solid = outer_face.extrude(App.Vector(0, 0, box_depth))

    # 3. FUSE SLEEK COMPACT CORNER MOUNTING TABS ONTO OUTER SOLID FIRST
    # (Doing this BEFORE cutting the cavity ensures zero internal protrusions inside the container!)
    for ex in (-mount_dx, mount_dx):
        for ey in (-mount_dy, mount_dy):
            sign_x = 1 if ex > 0 else -1
            sign_y = 1 if ey > 0 else -1
            
            ear_eye = Part.makeCylinder(ear_radius, ear_t, App.Vector(ex, ey, 0), App.Vector(0, 0, 1))
            
            body_corner_x = sign_x * (box_w / 2.0 - 2.0)
            body_corner_y = sign_y * (box_h / 2.0 - 2.0)
            gw = abs(ex - body_corner_x) + ear_radius
            gh = abs(ey - body_corner_y) + ear_radius
            gcx = (ex + body_corner_x) / 2.0
            gcy = (ey + body_corner_y) / 2.0
            gface = make_rounded_rect_face(gw, gh, 3.0)
            gusset = gface.extrude(App.Vector(0, 0, ear_t))
            gusset.translate(App.Vector(gcx, gcy, 0))
            
            outer_solid = outer_solid.fuse(ear_eye).fuse(gusset)

    # 4. HOLLOW INTERIOR (Cuts completely flush, eliminating any internal ear protrusion)
    inner_face = make_rounded_rect_face(cavity_w, cavity_h, max(1.0, corner_r - wall_t))
    inner_cutter = inner_face.extrude(App.Vector(0, 0, cavity_depth + 1.0))
    inner_cutter.translate(App.Vector(0, 0, -0.5))
    enclosure = outer_solid.cut(inner_cutter)

    # 5. DRILL M3 THROUGH-HOLES IN MOUNTING EARS
    for ex in (-mount_dx, mount_dx):
        for ey in (-mount_dy, mount_dy):
            thru_hole = Part.makeCylinder(m3_hole_dia / 2.0, ear_t + 2.0, App.Vector(ex, ey, -1.0), App.Vector(0, 0, 1))
            enclosure = enclosure.cut(thru_hole)

    # 6. INTERNAL RPi 3B+ MOUNTING STANDOFFS (Asymmetrical Pattern)
    back_floor_z = cavity_depth
    for sx in (rpi_x_left, rpi_x_right):
        for sy in (-rpi_y_offset, rpi_y_offset):
            post = Part.makeCylinder(rpi_standoff_od / 2.0, rpi_standoff_h, App.Vector(sx, sy, back_floor_z - rpi_standoff_h), App.Vector(0, 0, 1))
            enclosure = enclosure.fuse(post)
            hole = Part.makeCylinder(rpi_hole_dia / 2.0, rpi_standoff_h + 1.0, App.Vector(sx, sy, back_floor_z - rpi_standoff_h - 0.5), App.Vector(0, 0, 1))
            enclosure = enclosure.cut(hole)

    # 7. PORTS & SLIDE-IN ACCESS OPENINGS
    # A. MicroSD Card Slot (Left wall x = -box_w/2, underside of PCB at Z=22.5 to 27.5mm)
    f_sd = make_rounded_rect_face(5.5, 20.0, 2.0)
    c_sd = f_sd.extrude(App.Vector(0, 0, 25.0))
    c_sd.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90)
    c_sd.translate(App.Vector(-box_w / 2.0 - 5.0, 0, 25.0))
    enclosure = enclosure.cut(c_sd)
    
    # Outer thumb scoop for SD card removal
    scoop = Part.makeCylinder(9.0, wall_t + 2.0, App.Vector(-box_w / 2.0, 0, 25.0), App.Vector(-1, 0, 0))
    enclosure = enclosure.cut(scoop)

    # B. Micro-USB Power Cutout (On TOP wall +Y, perfectly calibrated to penetrate only wall thickness)
    # Wall is at Y = +31.52mm; cutter spans Y in [28.9, 34.1mm] stopping before standoff at Y=24.5mm
    pwr_x = -31.9
    c_pwr = make_cut_box_y(18.0, 5.2, 12.0, 2.5)
    c_pwr.translate(App.Vector(pwr_x, box_h / 2.0, 20.5))
    enclosure = enclosure.cut(c_pwr)

    # C. COMPLETELY OPEN USB-A / ETHERNET SIDE (Right wall x = +box_w/2)
    # Creates an open 56x24mm bay allowing the RPi to slide in/out and 100% free port access
    f_usb_open = make_rounded_rect_face(24.0, 56.0, 3.0)
    c_usb = f_usb_open.extrude(App.Vector(0, 0, 30.0))
    c_usb.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90)
    c_usb.translate(App.Vector(box_w / 2.0 - 15.0, 0, 12.0))
    enclosure = enclosure.cut(c_usb)

    # D. Top White FFC Cable Pass-through Slot (Top wall y = +box_h/2, centered at X=0)
    c_ffc = make_cut_box_y(28.0, 6.0, 10.0, 2.0)
    c_ffc.translate(App.Vector(0, box_h / 2.0, 8.0))
    enclosure = enclosure.cut(c_ffc)

    # E. MATING RIM RIBBON SAFETY TUNNEL (Top front rim at Z=0)
    # Dedicated 30mm wide x 2.5mm deep indent so the case never pinches the white FFC ribbon against the frame
    ribbon_tunnel = Part.makeBox(30.0, 20.0, 2.5)
    ribbon_tunnel.translate(App.Vector(-15.0, box_h / 2.0 - 10.0, -0.5))
    enclosure = enclosure.cut(ribbon_tunnel)

    # 8. REAR HINGE CLEVIS (Mates with Kiosk Stand in Landscape Mode along X axis)
    for side in (-1, 1):
        lug_x = side * (clevis_spacing / 2.0 + clevis_lug_t / 2.0)
        lug_box = Part.makeBox(clevis_lug_t, 2 * clevis_radius, clevis_height)
        lug_box.translate(App.Vector(lug_x - clevis_lug_t / 2.0, -clevis_radius, box_depth))
        
        cyl = Part.makeCylinder(clevis_radius, clevis_lug_t, App.Vector(lug_x - clevis_lug_t / 2.0, 0, box_depth + clevis_height), App.Vector(1, 0, 0))
        lug = lug_box.fuse(cyl)
        
        pivot_hole = Part.makeCylinder(clevis_hole_dia / 2.0, clevis_lug_t + 2.0, App.Vector(lug_x - clevis_lug_t / 2.0 - 1.0, 0, box_depth + clevis_height), App.Vector(1, 0, 0))
        lug = lug.cut(pivot_hole)
        enclosure = enclosure.fuse(lug)

    part_feature = doc.addObject("Part::Feature", "RPiBackpack")
    part_feature.Shape = enclosure
    doc.recompute()

    result = export_all(doc, enclosure, output_dir, base_name="backpack")
    return result

if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    print("=== REBUILDING MODULE 2: RPi 3B+ BACKPACK ENCLOSURE (POWER ON +Y WALL & INTACT STANDOFFS) ===")
    build_backpack(out_dir)
