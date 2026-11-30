#!/usr/bin/env python3
"""Parametric FreeCAD generator for Replacement Puzzle Piece E8.

Reconstructs a 2.50 mm thick laser-cut puzzle piece whose top tab (5.00 x 2.50 mm)
broke off, based on 13 caliper measurements and reference photography.

Deliverables generated in this project folder:
  - model.FCStd                  (Native FreeCAD document with Parameters sheet)
  - model.stl                    (High-resolution 0.02 mm tessellated slicer mesh)
  - previews/diagnostic_views.png (4-view orthographic & isometric studio sheet)
"""

import math
import os
import sys

# Ensure FreeCAD Python libraries and workspace tools are importable
FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Mesh
import Part

from mesh_audit import audit_stl
from render_views import render_stl_preview


def make_quarter_arc(cx, cy, radius, start_angle_deg, end_angle_deg, z=0.0):
    """Creates a 2D circular Part.Arc in the Z plane from center and angles."""
    a0 = math.radians(start_angle_deg)
    a1 = math.radians(end_angle_deg)
    amid = 0.5 * (a0 + a1)
    p0 = App.Vector(cx + radius * math.cos(a0), cy + radius * math.sin(a0), z)
    pm = App.Vector(cx + radius * math.cos(amid), cy + radius * math.sin(amid), z)
    p1 = App.Vector(cx + radius * math.cos(a1), cy + radius * math.sin(a1), z)
    return Part.Arc(p0, pm, p1).toShape()


def build_puzzle_piece_e8(
    output_dir=PROJECT_DIR,
    # Caliper-measured dimensions 1..13 + thickness (mm)
    d1_foot_width=2.78,
    d2_riser_1=3.58,
    d3_step_1=0.80,
    d4_riser_2=2.60,
    d5_step_2=3.00,
    d6_riser_3=2.20,
    d7_step_3=1.85,
    d8_riser_4=2.85,
    d9_central_slot_w=2.55,
    d10_body_height=15.00,
    d11_shoulder_width=7.20,
    d12_top_tab_width=5.00,
    d13_top_tab_height=2.50,
    thickness=2.50,
    # Printability & corner features (mm)
    shoulder_fillet_r=1.90,
    tab_corner_r=0.30,
    bed_chamfer=0.20,
    xy_fit_offset=0.00,
    # Optional compliant leg relief slits (False = solid legs per approved plan)
    enable_leg_slits=False,
    leg_slit_width=0.45,
    leg_slit_outer_wall=1.10,
    export_step=False,
):
    """Builds, validates, and exports the Replacement Puzzle Piece E8."""
    os.makedirs(output_dir, exist_ok=True)
    previews_dir = os.path.join(output_dir, "previews")
    os.makedirs(previews_dir, exist_ok=True)

    # -------------------------------------------------------------------------
    # 1. SYMMETRIC COORDINATE DERIVATION (X = 0 centerline, Y = 0 bottom feet)
    # -------------------------------------------------------------------------
    # Inner stepped cutout half-widths from centerline
    x_slot = 0.5 * d9_central_slot_w                       # 1.275 mm
    x_step7 = x_slot + d7_step_3                           # 3.125 mm
    x_step5 = x_step7 + d5_step_2                          # 6.125 mm
    x_step3 = x_step5 + d3_step_1                          # 6.925 mm

    # Reconcile outer half-width between bottom sum (9.705 mm) & top sum (9.700 mm)
    x_outer_from_bottom = x_step3 + d1_foot_width          # 9.705 mm (19.41 mm total)
    x_tab = 0.5 * d12_top_tab_width                        # 2.500 mm
    x_outer_from_top = x_tab + d11_shoulder_width          # 9.700 mm (19.40 mm total)
    x_outer = 0.5 * (x_outer_from_bottom + x_outer_from_top)  # 9.7025 mm (2.5 um split)

    # Vertical Y levels from bottom of legs
    y0 = 0.0
    y1 = y0 + d2_riser_1                                   # 3.58 mm
    y2 = y1 + d4_riser_2                                   # 6.18 mm
    y3 = y2 + d6_riser_3                                   # 8.38 mm
    y4 = y3 + d8_riser_4                                   # 11.23 mm
    y_shoulder = d10_body_height                           # 15.00 mm
    y_top = d10_body_height + d13_top_tab_height           # 17.50 mm

    assert y4 < y_shoulder, "Inner slot height exceeds main body height!"
    assert shoulder_fillet_r < (x_outer - x_tab), "Shoulder fillet exceeds shoulder width!"
    assert tab_corner_r < x_tab and tab_corner_r < d13_top_tab_height

    # -------------------------------------------------------------------------
    # 2. BUILD CLOSED 2D PROFILE WIRE (CLOCKWISE AROUND EXTERIOR + CUTOUT)
    # -------------------------------------------------------------------------
    edges = []

    def add_line(x_a, y_a, x_b, y_b):
        edges.append(Part.makeLine(App.Vector(x_a, y_a, 0.0), App.Vector(x_b, y_b, 0.0)))

    # Left outer vertical wall (bottom-up to start of shoulder fillet)
    r_sh = shoulder_fillet_r
    r_tb = tab_corner_r

    add_line(-x_outer, y0, -x_outer, y_shoulder - r_sh)
    if r_sh > 0.0:
        edges.append(make_quarter_arc(-x_outer + r_sh, y_shoulder - r_sh, r_sh, 180.0, 90.0))
    # Left horizontal shoulder to base of top tab
    add_line(-x_outer + r_sh, y_shoulder, -x_tab, y_shoulder)

    # Reconstructed top tab (5.00 mm wide x 2.50 mm tall)
    add_line(-x_tab, y_shoulder, -x_tab, y_top - r_tb)
    if r_tb > 0.0:
        edges.append(make_quarter_arc(-x_tab + r_tb, y_top - r_tb, r_tb, 180.0, 90.0))
    add_line(-x_tab + r_tb, y_top, x_tab - r_tb, y_top)
    if r_tb > 0.0:
        edges.append(make_quarter_arc(x_tab - r_tb, y_top - r_tb, r_tb, 90.0, 0.0))
    add_line(x_tab, y_top - r_tb, x_tab, y_shoulder)

    # Right horizontal shoulder & top-right outer fillet
    add_line(x_tab, y_shoulder, x_outer - r_sh, y_shoulder)
    if r_sh > 0.0:
        edges.append(make_quarter_arc(x_outer - r_sh, y_shoulder - r_sh, r_sh, 90.0, 0.0))

    # Right outer vertical wall down to right foot
    add_line(x_outer, y_shoulder - r_sh, x_outer, y0)

    # Right bottom foot (1) & right inner stepped staircase (2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8)
    add_line(x_outer, y0, x_step3, y0)
    add_line(x_step3, y0, x_step3, y1)
    add_line(x_step3, y1, x_step5, y1)
    add_line(x_step5, y1, x_step5, y2)
    add_line(x_step5, y2, x_step7, y2)
    add_line(x_step7, y2, x_step7, y3)
    add_line(x_step7, y3, x_slot, y3)
    add_line(x_slot, y3, x_slot, y4)

    # Central inner slot roof (9)
    add_line(x_slot, y4, -x_slot, y4)

    # Left inner stepped staircase (8 -> 7 -> 6 -> 5 -> 4 -> 3 -> 2) & left bottom foot (1)
    add_line(-x_slot, y4, -x_slot, y3)
    add_line(-x_slot, y3, -x_step7, y3)
    add_line(-x_step7, y3, -x_step7, y2)
    add_line(-x_step7, y2, -x_step5, y2)
    add_line(-x_step5, y2, -x_step5, y1)
    add_line(-x_step5, y1, -x_step3, y1)
    add_line(-x_step3, y1, -x_step3, y0)
    add_line(-x_step3, y0, -x_outer, y0)

    wire = Part.Wire(edges)
    assert wire.isClosed(), "Error: 2D profile wire is not closed!"

    if abs(xy_fit_offset) > 1e-6:
        wire = wire.makeOffset2D(xy_fit_offset)

    face = Part.Face(wire)
    solid = face.extrude(App.Vector(0.0, 0.0, thickness))

    # Optional flex slits in both legs (off by default per user approval)
    if enable_leg_slits:
        slit_h = y2  # Ends at Step 5 height (~6.18 mm) as in laser-cut part
        for sign in (-1.0, 1.0):
            slit_cx = sign * (x_outer - leg_slit_outer_wall - 0.5 * leg_slit_width)
            box = Part.makeBox(
                leg_slit_width,
                slit_h - 0.5 * leg_slit_width + 0.5,
                thickness + 2.0,
                App.Vector(slit_cx - 0.5 * leg_slit_width, -0.5, -1.0),
            )
            tip = Part.makeCylinder(
                0.5 * leg_slit_width,
                thickness + 2.0,
                App.Vector(slit_cx, slit_h - 0.5 * leg_slit_width, -1.0),
            )
            cutter = box.fuse(tip)
            solid = solid.cut(cutter)

    # Subtle bottom-face elephant's-foot chamfer (Z = 0 perimeter)
    if bed_chamfer > 0.0:
        bottom_edges = [
            e for e in solid.Edges
            if abs(e.BoundBox.ZMin) < 1e-5 and abs(e.BoundBox.ZMax) < 1e-5
        ]
        solid = solid.makeChamfer(bed_chamfer, bottom_edges)

    solid = solid.removeSplitter()
    assert solid.isValid(), "CRITICAL: Generated solid failed OpenCASCADE B-Rep validation!"
    assert len(solid.Solids) == 1, f"Expected 1 solid, got {len(solid.Solids)}"

    # -------------------------------------------------------------------------
    # 3. CREATE FREECAD DOCUMENT WITH PARAMETRIC METADATA SHEET
    # -------------------------------------------------------------------------
    doc = App.newDocument("PuzzlePieceE8")

    sheet = doc.addObject("Spreadsheet::Sheet", "Parameters")
    params_table = [
        ("Parameter", "Value_mm", "Description"),
        ("d1_foot_width", d1_foot_width, "Bottom leg foot width"),
        ("d2_riser_1", d2_riser_1, "1st inner vertical riser"),
        ("d3_step_1", d3_step_1, "1st inner horizontal step"),
        ("d4_riser_2", d4_riser_2, "2nd inner vertical riser"),
        ("d5_step_2", d5_step_2, "2nd inner horizontal step"),
        ("d6_riser_3", d6_riser_3, "3rd inner vertical riser"),
        ("d7_step_3", d7_step_3, "3rd inner horizontal step"),
        ("d8_riser_4", d8_riser_4, "4th inner vertical riser (central slot)"),
        ("d9_central_slot_w", d9_central_slot_w, "Central slot top width"),
        ("d10_body_height", d10_body_height, "Main body height (feet to shoulders)"),
        ("d11_shoulder_width", d11_shoulder_width, "Top shoulder width each side"),
        ("d12_top_tab_width", d12_top_tab_width, "Reconstructed top tab width"),
        ("d13_top_tab_height", d13_top_tab_height, "Reconstructed top tab height"),
        ("thickness", thickness, "Overall Z thickness"),
        ("shoulder_fillet_r", shoulder_fillet_r, "Outer top shoulder fillet radius"),
        ("tab_corner_r", tab_corner_r, "Top tab lead-in corner radius"),
        ("bed_chamfer", bed_chamfer, "Bottom Z=0 elephant-foot chamfer"),
        ("xy_fit_offset", xy_fit_offset, "Uniform 2D XY fit offset"),
    ]
    for row_idx, (k, v, desc) in enumerate(params_table, start=1):
        sheet.set(f"A{row_idx}", str(k))
        sheet.set(f"B{row_idx}", str(v))
        sheet.set(f"C{row_idx}", str(desc))

    profile_obj = doc.addObject("Part::Feature", "ProfileWire2D")
    profile_obj.Shape = wire

    part_obj = doc.addObject("Part::Feature", "PuzzlePieceE8")
    part_obj.Shape = solid
    doc.recompute()

    # -------------------------------------------------------------------------
    # 4. AUDIT & EXPORT DELIVERABLES (.FCStd, .stl, previews/diagnostic_views.png)
    # -------------------------------------------------------------------------
    bbox = solid.BoundBox
    print("=" * 60)
    print("  GEOMETRY SUMMARY: Replacement Puzzle Piece E8")
    print("=" * 60)
    print(f"  B-Rep Valid:     {solid.isValid()} (Solids: {len(solid.Solids)})")
    print(f"  Volume:          {solid.Volume:.2f} mm^3 ({solid.Volume / 1000.0:.3f} cm^3)")
    print(f"  Bounding Box:    {bbox.XLength:.3f} (X) x {bbox.YLength:.3f} (Y) x {bbox.ZLength:.3f} (Z) mm")
    print(f"  Bridge Above #9: {y_shoulder - y4:.2f} mm")
    print("=" * 60)

    fcstd_path = os.path.join(output_dir, "model.FCStd")
    stl_path = os.path.join(output_dir, "model.stl")
    preview_path = os.path.join(previews_dir, "diagnostic_views.png")

    doc.saveAs(fcstd_path)
    print(f"[Export 1/3] FreeCAD Native: {fcstd_path}")

    if export_step:
        step_path = os.path.join(output_dir, "model.step")
        Part.export([part_obj], step_path)
        print(f"[Export Optional] STEP: {step_path}")

    mesh = Mesh.Mesh()
    mesh.addFacets(solid.tessellate(0.02))
    mesh.write(stl_path)
    print(f"[Export 2/3] Slicer Mesh STL: {stl_path}")

    rendered = render_stl_preview(stl_path, preview_path)
    if not rendered:
        raise RuntimeError("Failed to render diagnostic views via Blender!")
    print(f"[Export 3/3] Diagnostic Previews: {preview_path}")

    passed = audit_stl(stl_path)
    if not passed:
        raise RuntimeError("Mesh audit failed!")

    return solid


if __name__ == "__main__":
    build_puzzle_piece_e8()
