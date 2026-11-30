#!/usr/bin/env python3
"""Parametric FreeCAD generator for 'layeredPot' — Modular Angular Ceramic-Style Planter.

Inspired by Aaron Weeks (@aaron.ceramics) modular wheel-thrown biconical planter:
  1. reservoir_base : Watertight biconical bottom water basin with universal 45° female top seat
  2. middle_tier    : Optional / infinitely stackable biconical riser ring with internal drip spout
  3. planter_bowl   : Conical top planter bowl with 3 chamfered bottom drainage holes
  4. full_assembly  : 3-tier stacked assembly (also exported as model.FCStd / model.stl)

All components are engineered for 100% support-free FDM 3D printing (<= 45.0 deg overhangs)
on the Bambu Lab A1 (256 x 256 x 256 mm build volume, 0.40 mm nozzle, 0.42 mm line width).
"""

import math
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

TOOLS_DIR = os.path.expanduser("~/playground/3d/tools")
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Part
import Mesh
from render_views import render_stl_preview

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# ==============================================================================
# TOP-LEVEL PARAMETRIC DESIGN VARIABLES (mm)
# ==============================================================================
PARAMS = {
    # Bambu Lab A1 Slicer Profile
    "nozzle_dia": 0.40,
    "line_width": 0.42,
    "wall_thickness": 3.36,        # 8 solid perimeters (8 * 0.42 mm) for ceramic heft & watertightness
    "base_floor_t": 4.20,          # 21 layers @ 0.20 mm for leak-proof reservoir floor
    "bowl_floor_t": 4.00,          # 20 layers @ 0.20 mm sturdy planter floor
    "fit_clearance": 0.20,         # Perpendicular clearance on 45° self-centering conical seat
    "bed_chamfer": 0.60,           # 45° first-layer elephant's-foot chamfer at Z = 0

    # Global Aesthetic & Envelope Proportions (matches @aaron.ceramics reel within ~1%)
    "max_dia": 180.00,             # Reservoir equator OD & Planter Bowl top rim OD (R = 90.0 mm)
    "mid_equator_dia": 160.00,     # Middle Tier equator OD (R = 80.0 mm, 88.9% of max_dia)
    "mouth_od": 112.00,            # Universal female top rim OD on Base & Middle Tier (R = 56.0 mm)
    "socket_rim_in_dia": 108.00,   # Top inner edge of 45° female seat at Z_top (R = 54.0 mm)
    "socket_throat_dia": 97.00,    # Bottom of 45° female seat (R = 48.5 mm, 5.5 mm deep at exact 45°)
    "socket_lip_h": 0.00,          # Continuous 45° seat all the way to Z_top (zero inner lip graze)

    # Universal Male Nesting Profile (shared by planter_bowl and middle_tier)
    "male_foot_od": 66.00,         # Flat bottom OD of Bowl & Middle Tier (R = 33.0 mm)
    "male_guide_top_z": 17.50,     # End of 39.6° lower guide cone
    "male_guide_top_od": 95.00,    # R = 47.5 mm (1.0 mm radial clearance inside R = 48.5 mm throat)
    "male_seat_top_z": 21.50,      # End of 45.0° male seating bevel (4.0 mm tall at exact 45.0°)
    "male_seat_top_od": 103.00,    # R = 51.5 mm

    # Component Heights
    "base_foot_od": 58.00,         # R = 29.0 mm -> exact 45.0° lower overhang to R = 90.0 at Z = 61.0
    "base_equator_z": 61.00,       # Lower frustum height (dR = 61.0 mm, dZ = 61.0 mm -> 45.00°)
    "base_total_h": 107.00,        # Upper frustum height = 46.0 mm (36.47° inward taper)

    "mid_equator_z": 50.50,        # R = 51.5 -> 80.0 over 29.0 mm -> 44.50° (< 45° support-free)
    "mid_total_h": 76.00,          # R = 80.0 -> 56.0 over 25.5 mm -> 43.26° (< 45° support-free)
    "mid_spout_id": 48.00,         # Central drain funnel bore (R = 24.0 mm >> R = 13.0 mm drain circle)
    "mid_cavity_max_r": 67.50,     # Caps internal ceiling slope to 43.53° (< 45° support-free!)

    "bowl_total_h": 72.00,         # R = 51.5 -> 90.0 over 50.5 mm -> 37.32° (< 45° support-free)
    "drain_hole_count": 3,         # 3 evenly spaced bottom drain holes (120° apart)
    "drain_hole_dia": 8.00,        # Clean free-flowing drainage aperture
    "drain_bolt_circle_dia": 26.00,# R = 13.0 mm center-to-hole radius
    "drain_chamfer": 0.80,         # 45° top & bottom drip-break chamfers on drain holes
}


def seat_step_offset(lower_top_z, clearance=None):
    """Computes exact Z placement of an upper module resting in a lower module's socket.

    Exact geometric contact occurs at: Z_offset = lower_top_z - 24.00 mm.
    Adding clearance * sqrt(2) shifts the 45° male cone upward to create an exact
    `clearance` perpendicular gap in nominal CAD assemblies.
    """
    if clearance is None:
        clearance = PARAMS["fit_clearance"]
    socket_throat_z = lower_top_z - PARAMS["socket_lip_h"] - (
        (PARAMS["socket_rim_in_dia"] - PARAMS["socket_throat_dia"]) / 2.0
    )  # lower_top_z - 5.50
    r_throat = PARAMS["socket_throat_dia"] / 2.0  # 48.50
    r_male_start = PARAMS["male_guide_top_od"] / 2.0  # 47.50
    z_male_start = PARAMS["male_guide_top_z"]  # 17.50
    # Contact condition: r_male_start + (z - z_male_start) == r_throat + (Z_offset + z - socket_throat_z)
    z_contact = socket_throat_z + (r_male_start - z_male_start - r_throat)
    return z_contact + clearance * math.sqrt(2.0)


def make_revolved_solid(points_rz):
    """Builds a watertight solid by revolving a closed XZ polygon wire 360° around Z."""
    vecs = [App.Vector(float(r), 0.0, float(z)) for r, z in points_rz]
    edges = []
    for i in range(len(vecs)):
        p1 = vecs[i]
        p2 = vecs[(i + 1) % len(vecs)]
        if (p2 - p1).Length > 1e-6:
            edges.append(Part.makeLine(p1, p2))
    wire = Part.Wire(edges)
    face = Part.Face(wire)
    solid = face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)
    return solid.removeSplitter()


def try_fillet_at_point(solid, target_r, target_z, radius, tol=0.25):
    """Applies a fillet of `radius` to circular edges matching `(target_r, target_z)`."""
    matched = []
    for edge in solid.Edges:
        curve = edge.Curve
        if isinstance(curve, Part.Circle):
            c = curve.Center
            if abs(curve.Radius - target_r) < tol and abs(c.z - target_z) < tol:
                matched.append(edge)
    if not matched:
        return solid
    filleted = solid.makeFillet(radius, matched)
    if filleted.isValid() and filleted.Volume > 0:
        return filleted
    return solid


def build_reservoir_base():
    """Part 1: Watertight biconical bottom water reservoir base."""
    p = PARAMS
    r_foot = p["base_foot_od"] / 2.0           # 29.00
    r_eq = p["max_dia"] / 2.0                  # 90.00
    z_eq = p["base_equator_z"]                 # 61.00
    z_top = p["base_total_h"]                  # 107.00
    r_mouth_out = p["mouth_od"] / 2.0          # 56.00
    r_mouth_in = p["socket_rim_in_dia"] / 2.0  # 53.00
    r_throat = p["socket_throat_dia"] / 2.0    # 48.50
    z_seat_top = z_top - p["socket_lip_h"]     # 106.00
    z_throat = z_seat_top - (r_mouth_in - r_throat)  # 101.50

    wt = p["wall_thickness"]                   # 3.36
    ft = p["base_floor_t"]                     # 4.20
    ch = p["bed_chamfer"]                      # 0.60

    # Inner cavity points (strictly <= 45° overhangs everywhere)
    r_in_eq = r_eq - wt                        # 86.64
    # Lower inner wall rises at 45.0° from Z = ft up to Z = z_eq
    r_in_floor = r_in_eq - (z_eq - ft)         # 86.64 - 56.80 = 29.84

    pts = [
        (0.0, 0.0),
        (r_foot - ch, 0.0),
        (r_foot, ch),
        (r_eq, z_eq),
        (r_mouth_out, z_top),
        (r_mouth_in, z_top),
        (r_mouth_in, z_seat_top),
        (r_throat, z_throat),
        (r_in_eq, z_eq),
        (r_in_floor, ft),
        (0.0, ft),
    ]
    solid = make_revolved_solid(pts)

    # Ceramic softening fillets on key circular edges
    solid = try_fillet_at_point(solid, r_eq, z_eq, 1.80)             # Softened ceramic equator ridge
    solid = try_fillet_at_point(solid, r_in_eq, z_eq, 2.50)          # Smooth interior equator
    solid = try_fillet_at_point(solid, r_in_floor, ft, 3.00)         # Easy-clean interior floor cove
    solid = try_fillet_at_point(solid, r_mouth_out, z_top, 0.75)     # Comfort-rounded outer top lip
    solid = try_fillet_at_point(solid, r_mouth_in, z_top, 0.75)      # Smooth inner top lip

    assert solid.isValid(), "reservoir_base B-Rep is invalid!"
    return solid


def build_middle_tier():
    """Part 2: Stackable biconical riser tier with universal socket & central drip spout."""
    p = PARAMS
    r_foot_out = p["male_foot_od"] / 2.0       # 33.00
    r_spout_in = p["mid_spout_id"] / 2.0       # 24.00
    r_guide_top = p["male_guide_top_od"] / 2.0 # 47.50
    z_guide_top = p["male_guide_top_z"]        # 17.50
    r_seat_top = p["male_seat_top_od"] / 2.0   # 51.50
    z_seat_top_m = p["male_seat_top_z"]        # 21.50

    r_eq = p["mid_equator_dia"] / 2.0          # 80.00
    z_eq = p["mid_equator_z"]                  # 50.50
    z_top = p["mid_total_h"]                   # 76.00

    r_mouth_out = p["mouth_od"] / 2.0          # 56.00
    r_mouth_in = p["socket_rim_in_dia"] / 2.0  # 53.00
    r_throat = p["socket_throat_dia"] / 2.0    # 48.50
    z_f_seat_top = z_top - p["socket_lip_h"]   # 75.00
    z_throat = z_f_seat_top - (r_mouth_in - r_throat)  # 70.50

    r_cav_max = p["mid_cavity_max_r"]          # 67.50 (gives 43.53° upper internal ceiling!)
    ch = p["bed_chamfer"]                      # 0.60

    pts = [
        (r_spout_in + ch, 0.0),
        (r_foot_out - ch, 0.0),
        (r_foot_out, ch),
        (r_guide_top, z_guide_top),
        (r_seat_top, z_seat_top_m),
        (r_eq, z_eq),
        (r_mouth_out, z_top),
        (r_mouth_in, z_top),
        (r_mouth_in, z_f_seat_top),
        (r_throat, z_throat),
        (r_cav_max, z_eq),
        (r_spout_in, ch),
    ]
    solid = make_revolved_solid(pts)

    # Ceramic softening fillets
    solid = try_fillet_at_point(solid, r_eq, z_eq, 1.80)             # Softened ceramic equator ridge
    solid = try_fillet_at_point(solid, r_cav_max, z_eq, 2.50)        # Smooth internal cavity transition
    solid = try_fillet_at_point(solid, r_mouth_out, z_top, 0.75)     # Comfort-rounded outer top lip
    solid = try_fillet_at_point(solid, r_mouth_in, z_top, 0.75)      # Smooth inner top lip

    assert solid.isValid(), "middle_tier B-Rep is invalid!"
    return solid


def build_planter_bowl():
    """Part 3: Top conical planter bowl with universal male nesting base & 3 chamfered drain holes."""
    p = PARAMS
    r_foot_out = p["male_foot_od"] / 2.0       # 33.00
    r_guide_top = p["male_guide_top_od"] / 2.0 # 47.50
    z_guide_top = p["male_guide_top_z"]        # 17.50
    r_seat_top = p["male_seat_top_od"] / 2.0   # 51.50
    z_seat_top_m = p["male_seat_top_z"]        # 21.50

    r_top_out = p["max_dia"] / 2.0             # 90.00
    z_top = p["bowl_total_h"]                  # 72.00
    wt = p["wall_thickness"]                   # 3.36
    ft = p["bowl_floor_t"]                     # 4.00
    ch = p["bed_chamfer"]                      # 0.60

    r_top_in = r_top_out - wt                  # 86.64
    # Smooth continuous interior bowl wall tapering from r_top_in at z_top to floor at z = ft
    r_floor_in = r_foot_out - wt + 0.80        # 30.44 -> ~37.9° smooth conical interior

    pts = [
        (0.0, 0.0),
        (r_foot_out - ch, 0.0),
        (r_foot_out, ch),
        (r_guide_top, z_guide_top),
        (r_seat_top, z_seat_top_m),
        (r_top_out, z_top),
        (r_top_in, z_top),
        (r_floor_in, ft),
        (0.0, ft),
    ]
    solid = make_revolved_solid(pts)

    # Ceramic bullnose top rim & smooth soil-cavity floor fillet
    solid = try_fillet_at_point(solid, r_top_out, z_top, 1.30)
    solid = try_fillet_at_point(solid, r_top_in, z_top, 1.30)
    solid = try_fillet_at_point(solid, r_floor_in, ft, 3.00)

    # Cut 3 chamfered circular drainage holes (120° apart)
    n_holes = p["drain_hole_count"]
    hole_r = p["drain_hole_dia"] / 2.0
    bc_r = p["drain_bolt_circle_dia"] / 2.0
    d_ch = p["drain_chamfer"]

    # Build a single revolved hole cutter with built-in 45° top & bottom chamfers
    cutter_pts = [
        (0.0, -1.0),
        (hole_r + d_ch + 1.0, -1.0),
        (hole_r + d_ch, 0.0),
        (hole_r, d_ch),
        (hole_r, ft - d_ch),
        (hole_r + d_ch, ft),
        (hole_r + d_ch + 1.0, ft + 1.0),
        (0.0, ft + 1.0),
    ]
    base_cutter = make_revolved_solid(cutter_pts)

    for i in range(n_holes):
        angle_rad = math.radians(i * (360.0 / n_holes) + 90.0)
        cx = bc_r * math.cos(angle_rad)
        cy = bc_r * math.sin(angle_rad)
        c_inst = base_cutter.copy()
        c_inst.translate(App.Vector(cx, cy, 0.0))
        solid = solid.cut(c_inst)

    solid = solid.removeSplitter()
    assert solid.isValid(), "planter_bowl B-Rep is invalid!"
    return solid


def save_single_part(shape, base_name, obj_label, deflection=0.03):
    """Saves native .FCStd, high-res .stl, and 4-view diagnostic preview PNG."""
    os.makedirs(PROJECT_DIR, exist_ok=True)
    previews_dir = os.path.join(PROJECT_DIR, "previews")
    os.makedirs(previews_dir, exist_ok=True)

    assert shape.isValid(), f"{base_name} failed B-Rep validity check!"

    doc = App.newDocument(obj_label)
    feat = doc.addObject("Part::Feature", obj_label)
    feat.Shape = shape
    doc.recompute()

    fcstd_path = os.path.join(PROJECT_DIR, f"{base_name}.FCStd")
    stl_path = os.path.join(PROJECT_DIR, f"{base_name}.stl")
    preview_path = os.path.join(previews_dir, f"diagnostic_views_{base_name}.png")

    doc.saveAs(fcstd_path)
    App.closeDocument(doc.Name)

    mesh = Mesh.Mesh()
    mesh.addFacets(shape.tessellate(deflection))
    mesh.write(stl_path)

    bbox = mesh.BoundBox
    print(
        f"[{base_name}] Valid=True | Vol={shape.Volume/1000.0:.2f} cm³ | "
        f"Exact Dim={bbox.XLength:.2f} x {bbox.YLength:.2f} x {bbox.ZLength:.2f} mm "
        f"(Zmin={bbox.ZMin:.3f})",
        flush=True,
    )
    assert abs(bbox.ZMin) < 1e-3, f"{base_name} does not sit flush on Z=0 (ZMin={bbox.ZMin})!"
    assert bbox.XLength <= 256.0 and bbox.YLength <= 256.0 and bbox.ZLength <= 256.0, (
        f"{base_name} exceeds Bambu A1 build volume!"
    )

    render_stl_preview(stl_path, preview_path)
    return fcstd_path, stl_path, preview_path


def save_assembly(base_shape, mid_shape, bowl_shape, deflection=0.03):
    """Builds and saves the 3-tier stacked assembly as both full_assembly.* and model.*."""
    previews_dir = os.path.join(PROJECT_DIR, "previews")
    os.makedirs(previews_dir, exist_ok=True)

    z_mid = seat_step_offset(PARAMS["base_total_h"])
    z_bowl = z_mid + seat_step_offset(PARAMS["mid_total_h"])

    mid_placed = mid_shape.copy()
    mid_placed.translate(App.Vector(0, 0, z_mid))

    bowl_placed = bowl_shape.copy()
    bowl_placed.translate(App.Vector(0, 0, z_bowl))

    asm_mesh = Mesh.Mesh()
    for sh in [base_shape, mid_placed, bowl_placed]:
        sub_m = Mesh.Mesh()
        sub_m.addFacets(sh.tessellate(deflection))
        asm_mesh.addMesh(sub_m)

    bbox = asm_mesh.BoundBox
    print(
        f"[full_assembly] Z_mid={z_mid:.3f} mm | Z_bowl={z_bowl:.3f} mm | "
        f"Exact Dim={bbox.XLength:.2f} x {bbox.YLength:.2f} x {bbox.ZLength:.2f} mm",
        flush=True,
    )

    for idx, asm_name in enumerate(["full_assembly", "model"]):
        doc = App.newDocument(f"LayeredPotAssembly_{idx}")
        f_base = doc.addObject("Part::Feature", "ReservoirBase")
        f_base.Shape = base_shape
        f_mid = doc.addObject("Part::Feature", "MiddleTier")
        f_mid.Shape = mid_placed
        f_bowl = doc.addObject("Part::Feature", "PlanterBowl")
        f_bowl.Shape = bowl_placed
        doc.recompute()

        fcstd_path = os.path.join(PROJECT_DIR, f"{asm_name}.FCStd")
        stl_path = os.path.join(PROJECT_DIR, f"{asm_name}.stl")
        doc.saveAs(fcstd_path)
        App.closeDocument(doc.Name)
        asm_mesh.write(stl_path)

    # Render standard 4-view diagnostic sheets for full_assembly / model
    diag_main = os.path.join(previews_dir, "diagnostic_views.png")
    diag_full = os.path.join(previews_dir, "diagnostic_views_full_assembly.png")
    render_stl_preview(os.path.join(PROJECT_DIR, "full_assembly.stl"), diag_main)
    import shutil
    shutil.copyfile(diag_main, diag_full)


def main():
    print("=" * 72)
    print("  Building 'layeredPot' Parametric 3D Models (FreeCAD OpenCASCADE)")
    print("=" * 72)

    base_shape = build_reservoir_base()
    mid_shape = build_middle_tier()
    bowl_shape = build_planter_bowl()

    save_single_part(base_shape, "reservoir_base", "ReservoirBase")
    save_single_part(mid_shape, "middle_tier", "MiddleTier")
    save_single_part(bowl_shape, "planter_bowl", "PlanterBowl")
    save_assembly(base_shape, mid_shape, bowl_shape)

    print("\nAll CAD models, slicer STLs, and diagnostic 4-view sheets generated successfully!")


if __name__ == "__main__":
    main()
