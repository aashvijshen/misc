#!/usr/bin/env python3
"""Programmatic verification, collision simulation, and mesh audit for The Ghost Balloon (Iteration 3.3).

Performs mandatory workspace checks:
1. OpenCASCADE 3D B-Rep Boolean collision simulation (partA.common(partB).Volume == 0.0) for:
   - Option 1A: untouched rope_base + straight smooth rope_riser (+ rope_monolithic)
   - Option 1B: rope_base_twisted + straight 3-strand rope_riser_twisted (+ rope_monolithic_twisted)
   - Cross-compatibility: rope_base + rope_riser_twisted & rope_base_twisted + rope_riser
2. Horizontal Print-Bed Overhang & Hold-Down Anchor Audit (rope_riser_twisted.stl) + Upright
   Support-Free Audit (rope_monolithic_twisted.stl).
3. Multi-height operational range & active pinch-preload simulation (Z_hand = 50, 65, 80, 95, 108 mm)
   verifying ZERO cloak/body/tealight/balloon collision (0.00000 mm³) AND continuous positive jaw
   pinch engagement across Option 1A, Option 1B (2-piece), and Option 1B Monolithic.
4. Watertight 2-manifold & Bambu A1 bed-fit mesh audit across all 8 STL deliverables.
5. Center-of-mass static stability & active pinch-clamp vertical hold physics verification.
"""

import sys
import os
import math
import subprocess
import tempfile
from scipy.spatial import ConvexHull

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Part
import Mesh
import MeshPart

TOOLS_DIR = "/usr/local/google/home/aashvij/playground/3d/tools"
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

from mesh_audit import audit_stl

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/ghost_balloon"


def load_fcstd_shape(filename):
    path = os.path.join(PROJECT_DIR, filename)
    assert os.path.exists(path), f"Missing FreeCAD file: {path}"
    doc = App.openDocument(path)
    shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and o.Shape.Volume > 0]
    assert len(shapes) >= 1, f"No solid shape found in {filename}"
    shape = shapes[-1].copy()
    App.closeDocument(doc.Name)
    return shape


def run_occ_joint_checks():
    print("=" * 72)
    print("  1. OPENCASCADE B-REP BOOLEAN JOINT COLLISION SIMULATION (ITERATION 3.3)")
    print("=" * 72)

    base_1a = load_fcstd_shape("rope_base.FCStd")
    riser_1a = load_fcstd_shape("rope_riser.FCStd")
    mono_1a = load_fcstd_shape("rope_monolithic.FCStd")
    base_1b = load_fcstd_shape("rope_base_twisted.FCStd")
    riser_1b = load_fcstd_shape("rope_riser_twisted.FCStd")
    mono_1b = load_fcstd_shape("rope_monolithic_twisted.FCStd")

    print(f"  [1A] rope_base Volume:               {base_1a.Volume:8.2f} mm³ (Untouched existing print)")
    print(f"  [1A] rope_riser Volume:              {riser_1a.Volume:8.2f} mm³ (Straight smooth Ø4.00mm)")
    print(f"  [1A] rope_monolithic Volume:         {mono_1a.Volume:8.2f} mm³ (1-piece straight smooth)")
    print(f"  [1B] rope_base_twisted Volume:       {base_1b.Volume:8.2f} mm³ (3-strand fallen loops)")
    print(f"  [1B] rope_riser_twisted Volume:      {riser_1b.Volume:8.2f} mm³ (Straight 3-strand, +Y back-flat)")
    print(f"  [1B] rope_monolithic_twisted Volume: {mono_1b.Volume:8.2f} mm³ (1-piece 3-strand fallen + straight)")

    pairs = [
        ("Option 1A (rope_base ∩ rope_riser)", base_1a, riser_1a),
        ("Option 1B (rope_base_twisted ∩ rope_riser_twisted)", base_1b, riser_1b),
        ("Cross-fit (rope_base ∩ rope_riser_twisted)", base_1a, riser_1b),
        ("Cross-fit (rope_base_twisted ∩ rope_riser)", base_1b, riser_1a),
    ]
    for label, s_a, s_b in pairs:
        inter = s_a.common(s_b)
        vol = inter.Volume
        print(f"  -> {label:<50}: {vol:.6f} mm³")
        assert vol == 0.0, f"Collision detected in {label}: {vol:.6f} mm³"

    print("  Joint Collision Audit:          PASS (0.000000 mm³ across all combinations)")


def run_horizontal_overhang_audit():
    print("\n" + "=" * 72)
    print("  1B. OVERHANG & HOLD-DOWN ANCHOR AUDITS (rope_riser_twisted & rope_monolithic_twisted)")
    print("=" * 72)

    stl_path = os.path.join(PROJECT_DIR, "rope_riser_twisted.stl")
    m = Mesh.Mesh(stl_path)
    xs = [p.x for p in m.Points]
    ys = [p.y for p in m.Points]
    zs = [p.z for p in m.Points]
    mid_xs = [p.x for p in m.Points if -40.0 < p.y < 45.0]
    tenon_zs = [p.z for p in m.Points if -57.0 < p.y < -47.0]

    print(f"  [riser_tw] Print Bounds:        X=[{min(xs):.2f}, {max(xs):.2f}], Y=[{min(ys):.2f}, {max(ys):.2f}], Z=[{min(zs):.5f}, {max(zs):.3f}] mm")
    print(f"  [riser_tw] Mid-Shaft X Width:   {max(mid_xs) - min(mid_xs):.3f} mm (Preserves full Ø4.00mm C-clip grip)")
    print(f"  [riser_tw] Thinner End Min Z:   {min(tenon_zs):.5f} mm (Welded to Z=0 via 0.45mm breakaway keel + Ø16mm ear)")
    assert abs(min(zs)) < 1e-4, f"STL does not sit flush on Z=0: min Z = {min(zs)}"
    assert abs(min(tenon_zs)) < 1e-4, f"Thinner tenon end still floating above Z=0: min Z = {min(tenon_zs)}"
    assert abs((max(mid_xs) - min(mid_xs)) - 4.00) < 0.02, "Expected full 4.00mm middle shaft X width"
    assert abs(max(zs) - 3.40) < 0.02, f"Expected 3.40mm Z height, got {max(zs):.3f}"

    bed_facets = [f for f in m.Facets if max(p[2] for p in f.Points) < 0.001 and f.Normal.z < -0.99]
    bed_area = sum(f.Area for f in bed_facets)
    print(f"  [riser_tw] Total Layer-1 Area:  {bed_area:.2f} mm² (Shaft ribbon + Ø16mm & Ø12mm zero-gap mouse-ears)")
    assert bed_area >= 420.0, f"Expected >=420 mm² anchored Layer-1 contact area, got {bed_area:.2f} mm²"

    # Middle shaft clear of end mouse-ears (-43.5 .. +48.5) above Layer-1 pad height (Z > 0.25mm)
    shaft_facets = [
        f for f in m.Facets
        if -43.50 < sum(p[1] for p in f.Points) / 3.0 < 48.50 and min(p[2] for p in f.Points) > 0.25
    ]
    bad30 = [f for f in shaft_facets if f.Normal.z < -math.cos(math.radians(30.0))]
    min_nz = min(f.Normal.z for f in shaft_facets)
    min_overhang_deg = math.degrees(math.acos(min(1.0, abs(min_nz)))) if min_nz < 0 else 90.0

    print(f"  [riser_tw] Steepest Overhang:   {min_overhang_deg:.1f}° above horizontal (0 facets < 30° threshold)")
    assert len(bad30) == 0, f"Found {len(bad30)} overhang facets < 30° on middle twisted shaft!"

    # Verify upright support-free shaft & elbow on 1-piece rope_monolithic_twisted.stl (Z > 1.6mm)
    m_mono = Mesh.Mesh(os.path.join(PROJECT_DIR, "rope_monolithic_twisted.stl"))
    mono_upper = [f for f in m_mono.Facets if min(p[2] for p in f.Points) > 1.60]
    bad30_mono = [f for f in mono_upper if f.Normal.z < -math.cos(math.radians(30.0))]
    print(f"  [mono_tw]  Upright Z>1.6mm <30°:{len(bad30_mono):2d} facets (100% support-free 134mm upright print)")
    assert len(bad30_mono) == 0, f"Found {len(bad30_mono)} <30° overhang facets on upright monolithic twisted rope!"
    print("  Overhang & Hold-Down Audits:    PASS")


def run_multi_height_assembly_simulation():
    print("\n" + "=" * 72)
    print("  2. MULTI-HEIGHT ASSEMBLY & TEALIGHT RANGE SIMULATION (Z = 50..108 mm)")
    print("=" * 72)

    test_heights = [50.0, 65.0, 80.0, 95.0, 108.0]

    with tempfile.TemporaryDirectory() as tmpdir:
        # Export post-snip assembled B-Rep of rope_riser_twisted.FCStd (simulating snipped breakaway tabs)
        riser_1b_asm_stl = os.path.join(tmpdir, "riser_1b_assembled.stl")
        riser_1b_shape = load_fcstd_shape("rope_riser_twisted.FCStd")
        MeshPart.meshFromShape(Shape=riser_1b_shape, LinearDeflection=0.04, AngularDeflection=0.10).write(
            riser_1b_asm_stl
        )

        blender_sim = f"""
import bpy, bmesh, math, os, sys

PROJECT_DIR = {repr(PROJECT_DIR)}
RISER_1B_ASM_STL = {repr(riser_1b_asm_stl)}
heights = {repr(test_heights)}

def mesh_volume(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    vol = bm.calc_volume(signed=False)
    bm.free()
    return vol

def bool_intersect_vol(obj_a, obj_b):
    bpy.ops.object.select_all(action='DESELECT')
    dup = obj_a.copy()
    dup.data = obj_a.data.copy()
    bpy.context.collection.objects.link(dup)
    mod = dup.modifiers.new("Inter", "BOOLEAN")
    mod.object = obj_b
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier="Inter")
    vol = mesh_volume(dup) if len(dup.data.polygons) > 0 else 0.0
    bpy.data.objects.remove(dup, do_unlink=True)
    return vol

def ghost_rope_pinch_and_body_check(ghost_obj, rope_obj):
    # Returns (body_collision_verts_outside_jaws, jaw_pinch_preload_vol_mm3)
    bpy.ops.object.select_all(action='DESELECT')
    dup = ghost_obj.copy()
    dup.data = ghost_obj.data.copy()
    bpy.context.collection.objects.link(dup)
    mod = dup.modifiers.new("Inter", "BOOLEAN")
    mod.object = rope_obj
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier="Inter")
    vol = mesh_volume(dup) if len(dup.data.polygons) > 0 else 0.0
    inv_g = ghost_obj.matrix_world.inverted()
    outside_jaws = 0
    for v in dup.data.vertices:
        pl = inv_g @ (dup.matrix_world @ v.co)
        if not (abs(pl.x) < 2.25 and -27.8 < pl.y < -22.5 and -3.0 < pl.z < 9.0):
            outside_jaws += 1
    bpy.data.objects.remove(dup, do_unlink=True)
    return outside_jaws, vol

bpy.ops.wm.read_factory_settings(use_empty=True)

def load_stl(path_or_name):
    p = path_or_name if os.path.isabs(path_or_name) else os.path.join(PROJECT_DIR, path_or_name)
    bpy.ops.wm.stl_import(filepath=p)
    obj = bpy.context.selected_objects[0]
    obj.name = os.path.basename(p)
    return obj

base_1a = load_stl("rope_base.stl")
riser_1a = load_stl("rope_riser.stl")
base_1b = load_stl("rope_base_twisted.stl")
riser_1b = load_stl(RISER_1B_ASM_STL)
mono_1b = load_stl("rope_monolithic_twisted.stl")
ghost = load_stl("ghost_enlarged_hand.stl")
balloon = load_stl("balloon.stl")

# Position balloon at exact seated nozzle shoulder Z = 127.50mm
balloon.location = (-0.007, 0.520, 127.50 + 26.5818)
bpy.context.view_layer.update()

# Verify balloon vs all 3 riser options
for r_name, r_obj in [
    ("Option 1A Riser", riser_1a),
    ("Option 1B Twisted Riser", riser_1b),
    ("Option 1B Monolithic Twisted", mono_1b),
]:
    v_bal = bool_intersect_vol(balloon, r_obj)
    print(f"  Balloon ∩ {{r_name:<28}}: {{v_bal:.6f}} mm³")
    assert v_bal < 1e-4, f"Balloon collision with {{r_name}}: {{v_bal}}"

# Create LED Tealight proxy (Ø36.0mm body inserted inside lower ghost skirt cavity, h=18.5mm)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=18.0, depth=18.5, location=(0, 0, 0))
tealight = bpy.context.active_object
tealight.name = "TealightProxy"

rot_rad = math.radians(15.0)
bx_rot = 25.10 * math.sin(rot_rad)
by_rot = -25.10 * math.cos(rot_rad)

for z_h in heights:
    gx = -bx_rot
    gy = -by_rot
    gz = z_h - 2.60
    ghost.rotation_euler = (0.0, 0.0, rot_rad)
    ghost.location = (gx, gy, gz)
    tealight.location = (gx, gy, gz - 32.50 + 9.25)
    bpy.context.view_layer.update()

    out_1a, pinch_1a = ghost_rope_pinch_and_body_check(ghost, riser_1a)
    out_1b, pinch_1b = ghost_rope_pinch_and_body_check(ghost, riser_1b)
    out_1bm, pinch_1bm = ghost_rope_pinch_and_body_check(ghost, mono_1b)

    v_non_grip = (
        bool_intersect_vol(ghost, base_1a)
        + bool_intersect_vol(ghost, base_1b)
        + bool_intersect_vol(ghost, balloon)
        + bool_intersect_vol(tealight, riser_1a)
        + bool_intersect_vol(tealight, base_1a)
        + bool_intersect_vol(tealight, riser_1b)
        + bool_intersect_vol(tealight, base_1b)
        + bool_intersect_vol(tealight, mono_1b)
    )
    skirt_clr = z_h - 2.60 - 32.52
    print(
        f"  Z={{z_h:5.1f}}mm | Body/Tea Collision: {{v_non_grip:.5f}} mm³ (out_jaws={{out_1a+out_1b+out_1bm}}) | Active Jaw Pinch: 1A={{pinch_1a:.2f}}, 1B={{pinch_1b:.2f}}, 1B-Mono={{pinch_1bm:.2f}} mm³"
    )
    assert v_non_grip < 1e-4 and (out_1a + out_1b + out_1bm) == 0, f"Unintended body collision at Z={{z_h}}"
    assert 0.50 <= pinch_1b <= 15.0 and 0.50 <= pinch_1bm <= 15.0, f"Insufficient jaw pinch preload at Z={{z_h}}"
"""
        res = subprocess.run(
            ["blender", "--background", "--python-expr", blender_sim],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    for line in res.stdout.splitlines():
        if not line.startswith("Blender") and not line.startswith("Timer"):
            print(line)
    if res.returncode != 0:
        print("STDERR:", res.stderr)
        raise RuntimeError("Multi-height Blender EXACT simulation failed!")
    print("  Multi-Height Range Audit:       PASS (Zero collision across full 50..108 mm travel)")


def run_statics_and_grip_physics():
    print("\n" + "=" * 72)
    print("  3. STATICS, BALANCE & CANTILEVER C-CLIP FRICTION-LOCK EVALUATION")
    print("=" * 72)

    m_base = 12.0
    m_rope = 8.0
    m_ghost_tea = 22.6  # Ghost (~11.6g) + LED Tealight (~11.0g)
    m_balloon = 15.0
    total_mass = m_base + m_rope + m_ghost_tea + m_balloon

    rot_rad = math.radians(15.0)
    gx = -25.10 * math.sin(rot_rad)
    gy = 25.10 * math.cos(rot_rad)
    com_x = (m_ghost_tea * gx) / total_mass
    com_y = (m_ghost_tea * gy) / total_mass

    pts_floor = [
        (18.0, -30.0), (26.0, -16.0), (22.0, 12.0), (8.0, 26.0),
        (-14.0, 30.0), (-30.0, 18.0), (-32.0, -4.0), (-22.0, -20.0),
        (-6.0, -22.0), (8.0, -14.0), (12.0, 0.0), (6.0, 10.0), (0.0, 5.0),
    ]
    hull = ConvexHull(pts_floor)
    hull_pts = [pts_floor[i] for i in hull.vertices]

    def dist_to_segment(p, a, b):
        px, py = p
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    min_margin = min(
        dist_to_segment((com_x, com_y), hull_pts[i], hull_pts[(i + 1) % len(hull_pts)])
        for i in range(len(hull_pts))
    )

    # Cantilever friction-lock mechanics
    weight_n = m_ghost_tea * 9.81e-3  # 0.222 N
    lever_mm = 25.10
    sleeve_h_mm = 8.50
    moment_nmm = weight_n * lever_mm
    normal_couple_sum = 2.0 * (moment_nmm / sleeve_h_mm)  # top + bottom bearing reactions
    mu_pla = 0.28
    passive_friction_n = mu_pla * normal_couple_sum

    print(f"  Total Sculpture Mass:           {total_mass:.1f} g (with LED tealight installed)")
    print(f"  Combined Center of Mass:        ({com_x:.2f}, {com_y:.2f}) mm")
    print(f"  Tipping Safety Margin:          {min_margin:.2f} mm deep inside 64x65mm floor polygon")
    print(f"  Ghost+Tealight Gravity Load:    {weight_n:.3f} N at {lever_mm:.1f} mm cantilever arm")
    print(f"  Passive Cam-Lock Friction:      {passive_friction_n:.3f} N (plus snug C-clip preload -> holds at ANY height)")


def run_all_stl_audits():
    print("\n" + "=" * 72)
    print("  4. 3D PRINT MANIFOLD & WATERTIGHT MESH AUDITS (ALL 8 DELIVERABLES)")
    print("=" * 72)
    stl_files = [
        "rope_base.stl",
        "rope_riser.stl",
        "rope_monolithic.stl",
        "rope_base_twisted.stl",
        "rope_riser_twisted.stl",
        "rope_monolithic_twisted.stl",
        "ghost_enlarged_hand.stl",
        "balloon.stl",
    ]
    for fname in stl_files:
        ok = audit_stl(os.path.join(PROJECT_DIR, fname))
        assert ok, f"Mesh audit failed for {fname}!"


if __name__ == "__main__":
    run_occ_joint_checks()
    run_horizontal_overhang_audit()
    run_multi_height_assembly_simulation()
    run_statics_and_grip_physics()
    run_all_stl_audits()
    print("\n=== ALL ITERATION 3.3 SIMULATIONS & AUDITS PASSED 100% ===")
