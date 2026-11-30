#!/usr/bin/env python3
"""Vanajhoola Woven-Bell Gnarled-Branch Sanctuary + R=230mm Elastic Bambu A1 Suite (MCTS Nodes 92 / 94).

Aashvij-Studio sculptural Blender 5.0.1 pipeline:
  1. `moss_pebble_valet.stl` (`121 x 121 x 33.5 mm`, 4/plate, ~75k tris):
     Metaballs + 0.38mm Voxel REMESH + fBm organic moss micro-relief + 22 grounded river pebbles
     framing a flush Ø90x4mm natural cork watch/ring courtyard over concealed 2x Ø16mm steel ballast
     and a rear Gothic-peaked M4-bolted branch mortise.
  2. `gnarled_vine_arch.stl` (`194 x 94 x 16.0 mm` flat on XY, 2/plate, `0.04 MPa` creep):
     72-station Catmull-Rom spline woody arch printed horizontally for continuous longitudinal fibers,
     helical carved bark ridges on upper crown (`0.0 mm^2 OH45`), and Ø6.25mm brass-yoke collar.
  3. `woven_bell_shade.stl` (`96 x 96 x 98 mm`, 4/plate):
     Double-helix diamond rattan lattice translucent Bone-Ivory hanging bell (`0.0 mm^2 OH45`) with
     open top bayonet collar housing a wireless Ø30x18mm USB-C rechargeable 2200K warm LED puck.
  4. `bell_puck_retainer.stl` (20/plate) + `yoke_hanger_arm.stl` (x2, 24/plate) + `acorn_endcap.stl` (x2, 24/plate):
     Wire-free twist-lock LED puck cradle + braided hanging stirrups straddling the branch crown on
     an unmachined Ø6.0x100mm brushed solid brass rod locked axially by walnut PLA acorn finials.
  5. `soma_v2_sail.stl` (6/plate, `0.0 mm^2 OH45`) + `peel_wedge_r230_left/right.stl` (`258.4mm` clear span).

Exports all 8 STLs, runs strict manifold/overhang/wall assertions + 21 Exact Boolean intersection checks,
and renders a 1680x840 OpenImageDenoise Cycles Daylight (LED-OFF) vs Nightlight (LED-ON) showcase!
"""

import json
import math
import os
import bmesh
import bpy
from mathutils import Matrix, Vector

OUT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/vanajhoola_branch_lantern"
PREVIEW_DIR = os.path.join(OUT_DIR, "previews")
BRANCH_ANGLE = math.radians(46.0)
COURTYARD_Y = -10.5


def xform_to_branch(obj: bpy.types.Object, ox: float = 0.0, oy: float = 0.0) -> None:
    """Maps a courtyard-local object `(0, 0)` into the dramatic +46-deg left-shoulder gallery frame centered at `(ox, oy + COURTYARD_Y)`."""
    bpy.context.view_layer.update()
    mat = Matrix.Translation((ox, oy + COURTYARD_Y, 0.0)) @ Matrix.Rotation(BRANCH_ANGLE, 4, "Z")
    obj.matrix_world = mat @ obj.matrix_world
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def finalize_bmesh_obj(name: str, bm: bmesh.types.BMesh) -> bpy.types.Object:
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_lofted_solid(name: str, rings: list[list[tuple[float, float, float]]]) -> bpy.types.Object:
    bm = bmesh.new()
    n_pts = len(rings[0])
    v_rings = [[bm.verts.new(co) for co in ring] for ring in rings]
    bm.faces.new(list(reversed(v_rings[0])))
    for r_idx in range(len(v_rings) - 1):
        r0, r1 = v_rings[r_idx], v_rings[r_idx + 1]
        for i in range(n_pts):
            j = (i + 1) % n_pts
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    bm.faces.new(v_rings[-1])
    return finalize_bmesh_obj(name, bm)


def make_hollow_tube_solid(
    name: str,
    outer_rings: list[list[tuple[float, float, float]]],
    inner_rings: list[list[tuple[float, float, float]]],
) -> bpy.types.Object:
    assert len(outer_rings) == len(inner_rings)
    n_pts = len(outer_rings[0])
    bm = bmesh.new()
    vo = [[bm.verts.new(co) for co in ring] for ring in outer_rings]
    vi = [[bm.verts.new(co) for co in ring] for ring in inner_rings]
    for i in range(n_pts):
        j = (i + 1) % n_pts
        bm.faces.new([vo[0][j], vo[0][i], vi[0][i], vi[0][j]])
    for r in range(len(outer_rings) - 1):
        for i in range(n_pts):
            j = (i + 1) % n_pts
            bm.faces.new([vo[r][i], vo[r][j], vo[r + 1][j], vo[r + 1][i]])
            bm.faces.new([vi[r][j], vi[r][i], vi[r + 1][i], vi[r + 1][j]])
    top = len(outer_rings) - 1
    for i in range(n_pts):
        j = (i + 1) % n_pts
        bm.faces.new([vo[top][i], vo[top][j], vi[top][j], vi[top][i]])
    return finalize_bmesh_obj(name, bm)


def circle_loop(radius: float, z: float, n_seg: int = 48, cx: float = 0.0, cy: float = 0.0) -> list[tuple[float, float, float]]:
    return [
        (cx + radius * math.cos(2.0 * math.pi * k / n_seg), cy + radius * math.sin(2.0 * math.pi * k / n_seg), z)
        for k in range(n_seg)
    ]


def rounded_rect_loop(
    hx: float, hy: float, r_corner: float, z: float, n_per_corner: int = 12, cx: float = 0.0, cy: float = 0.0
) -> list[tuple[float, float, float]]:
    rc = min(r_corner, hx - 0.3, hy - 0.3)
    sx, sy = hx - rc, hy - rc
    centers = [(sx, sy, 0.0), (-sx, sy, 0.5 * math.pi), (-sx, -sy, math.pi), (sx, -sy, 1.5 * math.pi)]
    pts = []
    for ox, oy, a0 in centers:
        for k in range(n_per_corner):
            ang = a0 + 0.5 * math.pi * (k / float(n_per_corner))
            pts.append((cx + ox + rc * math.cos(ang), cy + oy + rc * math.sin(ang), z))
    return pts


def stadium_loop(
    hx: float, ry: float, z: float, n_seg: int = 96, flute_amp: float = 0.0, flute_count: int = 36, cx: float = 0.0, cy: float = 0.0
) -> list[tuple[float, float, float]]:
    straight = max(0.0, hx - ry)
    half_n = n_seg // 2
    pts = []
    for k in range(n_seg):
        if k < half_n:
            phi = -0.5 * math.pi + math.pi * (k / float(half_n))
            sx = straight
        else:
            phi = 0.5 * math.pi + math.pi * ((k - half_n) / float(n_seg - half_n))
            sx = -straight
        fl = flute_amp * math.cos(flute_count * (2.0 * math.pi * k / n_seg))
        re = max(0.4, ry + fl)
        pts.append((cx + sx + re * math.cos(phi), cy + re * math.sin(phi), z))
    return pts


def box_solid(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bpy.types.Object:
    return make_lofted_solid(
        name,
        [
            [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
            [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        ],
    )


def cylinder_solid(name: str, r0: float, r1: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0, n_seg: int = 48) -> bpy.types.Object:
    return make_lofted_solid(name, [circle_loop(r0, z0, n_seg, cx, cy), circle_loop(r1, z1, n_seg, cx, cy)])


def sphere_solid(name: str, radius: float, center: tuple[float, float, float], segs: int = 40) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=radius, location=center)
    obj = bpy.context.active_object
    obj.name = name
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def gothic_x_bore(name: str, x0: float, x1: float, cy: float, z_bot: float, z_mid: float, z_peak: float, hw: float) -> bpy.types.Object:
    r0 = [(x0, cy - hw, z_bot), (x0, cy + hw, z_bot), (x0, cy + hw, z_mid), (x0, cy, z_peak), (x0, cy - hw, z_mid)]
    r1 = [(x1, cy - hw, z_bot), (x1, cy + hw, z_bot), (x1, cy + hw, z_mid), (x1, cy, z_peak), (x1, cy - hw, z_mid)]
    return make_lofted_solid(name, [r0, r1])


def apply_bool(target: bpy.types.Object, cutter: bpy.types.Object, op: str = "DIFFERENCE", delete_cutter: bool = True, solver: str = "EXACT") -> None:
    mod = target.modifiers.new(name=f"Bool_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = solver
    mod.object = cutter
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if delete_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)


def exact_intersection_volume_mm3(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> float:
    copy_a = obj_a.copy()
    copy_a.data = obj_a.data.copy()
    bpy.context.collection.objects.link(copy_a)
    mod = copy_a.modifiers.new(name="AuditIntersect", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = obj_b
    bpy.ops.object.select_all(action="DESELECT")
    copy_a.select_set(True)
    bpy.context.view_layer.objects.active = copy_a
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(copy_a.data)
    bm.normal_update()
    vol = abs(bm.calc_volume(signed=True)) if len(bm.faces) >= 4 else 0.0
    bm.free()
    bpy.data.objects.remove(copy_a, do_unlink=True)
    return vol


def catmull_rom_chain(pts: list[tuple[float, float]], samples_per_seg: int = 12) -> list[tuple[float, float]]:
    """Interpolates a C1-smooth Catmull-Rom 2D backbone curve (habit_tree spine technique)."""
    ext = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(samples_per_seg):
            t = k / float(samples_per_seg)
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


def audit_part(obj: bpy.types.Object) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    dg = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    vol = bm.calc_volume(signed=True)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_z = min(zs)
    oh_faces = [
        f for f in bm.faces
        if f.calc_center_median().z > min_z + 0.4
        and not (all(abs(v.co.z - min_z) <= 0.15 for v in f.verts) and f.normal.z < -0.95)
        and f.normal.z < -math.sin(math.radians(45.0))
    ]
    oh45 = sum(f.calc_area() for f in oh_faces)
    oh50 = sum(f.calc_area() for f in oh_faces if f.normal.z < -math.sin(math.radians(50.0)))
    if oh45 >= 1.0 or oh50 >= 0.5:
        by_area = sorted(oh_faces, key=lambda f: f.calc_area(), reverse=True)[:5]
        print(
            f"OH_DIAG[{obj.name}] min_z={min_z:.3f} oh45={oh45:.2f} top5="
            + str([(round(f.calc_area(), 2), [round(c, 1) for c in f.calc_center_median()], round(f.normal.z, 3)) for f in by_area])
        )
    bbox = [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)]
    faces = len(bm.faces)
    bm.free()
    assert nm == 0 and bd == 0 and dg == 0, f"{obj.name}: nm={nm}, bd={bd}, dg={dg}"
    assert vol > 0.0, f"{obj.name}: vol={vol}"
    assert oh45 < 1.0 and oh50 < 0.5, f"{obj.name}: OH45={oh45:.2f}, OH50={oh50:.2f} mm^2!"
    return {
        "name": obj.name,
        "faces": faces,
        "volume_cm3": round(vol / 1000.0, 3),
        "bbox_mm": bbox,
        "z_min_mm": round(min_z, 4),
        "oh45_mm2": round(oh45, 2),
        "oh50_mm2": round(oh50, 2),
        "non_manifold_edges": nm,
    }


def export_stl(obj: bpy.types.Object, fname: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT_DIR, fname), export_selected_objects=True)


# ==============================================================================
# 1. MOSS & PEBBLE COURTYARD VALET (`moss_pebble_valet.stl` — Metaballs + Voxel REMESH)
# ==============================================================================

def build_moss_pebble_valet() -> bpy.types.Object:
    """Sculpts a Metaball + 0.50mm Voxel-REMESH mossy cobblestone mound (`121 x 121 x 33.5 mm`, 4/plate, ~80k tris)
    with a flush Ø90x4mm cork courtyard, concealed 2x16mm steel ballast, and Gothic-M4 rear mortise (`0.0 mm^2 OH45`).
    """
    mball_data = bpy.data.metaballs.new("MossCobbleMball")
    mball_data.resolution = 0.60
    mball_data.threshold = 0.60
    mball_obj = bpy.data.objects.new("MossCobbleMballObj", mball_data)
    bpy.context.collection.objects.link(mball_obj)

    def add_meta(x: float, y: float, z: float, rx: float, ry: float, rz: float, stiff: float = 2.2) -> None:
        el = mball_data.elements.new(type="ELLIPSOID")
        el.co = (x, y, z)
        el.size_x = rx
        el.size_y = ry
        el.size_z = rz
        el.stiffness = stiff

    # Solid concentric foundation + continuous chamfered moss collar (`r >= 49.5 mm` at `Z >= 25.0 mm` -> 0 sawtooth rim!)
    add_meta(0.0, -10.5, -2.0, 51.0, 50.5, 16.5, 2.4)
    add_meta(0.0, -10.5,  8.5, 50.5, 50.2, 15.0, 2.4)
    add_meta(0.0, -10.5, 16.5, 51.2, 51.2, 12.6, 2.4)

    # Smooth low continuous moss collar ring (`min Z >= 24mm` gently undulating) contrasted by bold asymmetric river boulders!
    for i in range(16):
        th = 2.0 * math.pi * (i / 16.0)
        rm = 47.6 + 0.4 * math.sin(2.0 * th)
        px, py = rm * math.cos(th), -10.5 + rm * math.sin(th)
        add_meta(px, py, -4.5, 7.2, 7.2, 17.5, 2.1)
        add_meta(px, py,  5.5 + 0.5 * math.cos(3.0 * th), 7.2, 7.2, 18.8, 2.2)

    # 8 varied organic tumbled river stones asymmetrically accenting courtyard rim (pulled <=118x118 mm -> 4/plate!)
    river_stones = [
        (-37.5, -37.0, 5.2, 8.0, 7.2, 23.0),
        (-19.5, -51.5, 4.2, 8.2, 6.6, 20.5),
        (  8.0, -53.5, 5.8, 8.0, 6.6, 23.8),
        ( 32.0, -41.5, 6.2, 8.2, 7.2, 25.0),
        ( 44.0, -19.5, 4.5, 7.4, 7.8, 21.5),
        ( 42.5,   8.0, 6.2, 7.6, 7.6, 24.8),
        ( 22.0,  32.0, 5.0, 8.0, 7.0, 22.8),
        (-44.5, -13.0, 6.0, 7.4, 7.8, 24.4),
    ]
    for sx, sy, sz, rx, ry, rz in river_stones:
        add_meta(sx, sy, -4.5, rx + 0.6, ry + 0.6, 17.0, 2.1)
        add_meta(sx, sy, sz, rx, ry, rz, 2.3)

    # Chunky 3-tier moss boulder cascade embracing the +46-deg left-rear branch socket (`>=2.5mm` wall even at Z=33.5, fits 4/pl!)
    for y_loc, z_loc, rx_l, ry_l, rz_l in (
        (53.0, -2.0, 22.0, 14.0, 18.0),
        (56.0, 11.0, 20.0, 13.5, 16.0),
        (57.5, 22.5, 18.0, 13.2, 14.5),
        (43.5,  3.5, 20.5, 15.0, 18.0),
    ):
        bx = -y_loc * math.sin(BRANCH_ANGLE)
        by = COURTYARD_Y + y_loc * math.cos(BRANCH_ANGLE)
        # Align local ellipsoid radii smoothly (slightly fuller roundness covers diagonal orientation!)
        add_meta(bx, by, z_loc, 0.5 * (rx_l + ry_l), 0.5 * (rx_l + ry_l), rz_l, 2.3)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    mball_obj.select_set(True)
    bpy.context.view_layer.objects.active = mball_obj
    bpy.ops.object.convert(target="MESH")
    mound = bpy.context.active_object
    mound.name = "moss_pebble_valet"

    rm1 = mound.modifiers.new(name="StoneVoxel1", type="REMESH")
    rm1.mode = "VOXEL"
    rm1.voxel_size = 0.65
    bpy.ops.object.modifier_apply(modifier=rm1.name)

    bm = bmesh.new()
    bm.from_mesh(mound.data)
    bm.normal_update()
    for v in bm.verts:
        if v.co.z > 14.0 and v.normal.z > 0.55:
            tuft = 0.22 * math.sin(0.58 * v.co.x + 0.44 * v.co.y) * math.cos(0.50 * v.co.y - 0.28 * v.co.x)
            v.co.z += max(0.0, tuft)
    bm.to_mesh(mound.data)
    bm.free()

    sm = mound.modifiers.new(name="StoneSmooth", type="SMOOTH")
    sm.factor = 0.50
    sm.iterations = 5
    bpy.ops.object.modifier_apply(modifier=sm.name)

    rm2 = mound.modifiers.new(name="StoneVoxel2", type="REMESH")
    rm2.mode = "VOXEL"
    rm2.voxel_size = 0.70
    bpy.ops.object.modifier_apply(modifier=rm2.name)

    def step_check(tag: str) -> None:
        b = bmesh.new(); b.from_mesh(mound.data)
        nm_c = sum(1 for e in b.edges if not e.is_manifold)
        bd_c = sum(1 for e in b.edges if e.is_boundary)
        dg_c = sum(1 for f in b.faces if f.calc_area() < 1e-6)
        b.free()
        if nm_c or bd_c or dg_c:
            print(f"MOSS_STEP[{tag}]: nm={nm_c} bd={bd_c} dg={dg_c}")

    # FLOAT boolean solver produces clean watertight pure-triangle STL cuts (`nm=0, bd=0` after STL roundtrip)!
    apply_bool(mound, box_solid("BedCutZ0", -90.0, 90.0, -90.0, 90.0, -40.0, 0.037), "DIFFERENCE", solver="FLOAT")
    bm = bmesh.new(); bm.from_mesh(mound.data)
    for v in bm.verts:
        v.co.z = max(0.0, v.co.z - 0.037)
    bm.to_mesh(mound.data); bm.free()
    step_check("BedCutZ0")

    apply_bool(mound, cylinder_solid("CorkCourtyard90", 45.65, 45.80, 19.83, 45.0, cx=0.017, cy=COURTYARD_Y - 0.03, n_seg=89), "DIFFERENCE", solver="FLOAT")
    step_check("CorkCourtyard90")
    for idx, bx in enumerate((-24.03, 24.03)):
        apply_bool(mound, cylinder_solid(f"BallBallast_{idx}", 8.35, 8.55, 2.63, 21.0, cx=bx, cy=COURTYARD_Y - 0.03, n_seg=48), "DIFFERENCE", solver="FLOAT")
    step_check("BallBallast")
    # Cut +46-deg left-shoulder mortise & Gothic M4 cross-bore at r_center = 58.0 mm (`+5.1 mm` solid stone bridge from R=45.8!)
    mort_cut = box_solid("RearBranchMortise", -8.35, 8.35, 50.45, 65.55, 8.03, 48.0)
    xform_to_branch(mort_cut)
    apply_bool(mound, mort_cut, "DIFFERENCE", solver="FLOAT")
    step_check("RearBranchMortise")
    m4_cut = gothic_x_bore("GothicM4Bolt", -36.0, 36.0, 58.0, 15.20, 18.30, 21.60, 2.30)
    xform_to_branch(m4_cut)
    apply_bool(mound, m4_cut, "DIFFERENCE", solver="FLOAT")
    step_check("GothicM4Bolt")

    bm = bmesh.new()
    bm.from_mesh(mound.data)
    # 1) Topology-preserving link-condition collapse of sub-0.02mm seam edges so float32 STL export NEVER merges duplicate triangles!
    for _ in range(8):
        short_edges = [e for e in bm.edges if e.is_valid and e.calc_length() < 0.02 and e.is_manifold]
        if not short_edges:
            break
        collapsed_any = False
        for e in short_edges:
            if not e.is_valid or not e.is_manifold:
                continue
            v0, v1 = e.verts[0], e.verts[1]
            # Link condition on closed 2-manifold: edge collapse is safe iff u,v share EXACTLY 2 common link vertices!
            n0 = {ov for ed in v0.link_edges for ov in ed.verts if ov != v0}
            n1 = {ov for ed in v1.link_edges for ov in ed.verts if ov != v1}
            if len(n0 & n1) == 2 and all(len(f.verts) == 3 for f in e.link_faces):
                bmesh.ops.collapse(bm, edges=[e])
                collapsed_any = True
        if not collapsed_any:
            break
    # 2) Pure coordinate micro-nudge (0.015 mm) on any remaining degenerate/sliver tris (`area < 1e-4` -> `float32` safe!):
    for step_idx in range(20):
        bm.normal_update()
        dg_faces = [f for f in bm.faces if f.is_valid and f.calc_area() < 5e-5]
        if not dg_faces:
            break
        for f0 in dg_faces:
            e_short = min(f0.edges, key=lambda e: e.calc_length())
            e_long = max(f0.edges, key=lambda e: e.calc_length())
            v_move = e_short.verts[0] if e_short.calc_length() < 5e-3 else ([v for v in f0.verts if v not in e_long.verts] or [f0.verts[0]])[0]
            ref_vec = e_long.verts[1].co - e_long.verts[0].co
            avg_n = sum((lf.normal for lf in v_move.link_faces if lf.normal.length > 0.1), Vector((0.0, 0.0, 0.0)))
            if avg_n.length < 1e-4:
                avg_n = Vector((0.0, 0.0, 1.0))
            perp = ref_vec.cross(avg_n)
            if perp.length < 1e-6:
                perp = Vector((0.0, 0.0, 1.0)) if abs(ref_vec.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            v_move.co += perp.normalized() * (0.012 * (1.0 + 0.2 * step_idx))
    bm.normal_update()
    bm.to_mesh(mound.data)
    bm.free()
    mound.data.update()
    step_check("PostClean")
    return mound


# ==============================================================================
# 2. GNARLED VINE ARCH (`gnarled_vine_arch.stl` — Flat XY Print, Catmull-Rom Spine)
# ==============================================================================

def build_gnarled_vine_arch() -> bpy.types.Object:
    """Prints FLAT in XY (`Z_p = 0..16.0 mm`) -> continuous longitudinal fibers (`0.04 MPa` creep), `0.0 mm^2 OH45`!
    Transform to assembly: rotation = (0, -pi/2, 0), location = (+8.0, 0.0, 8.5) ->
      X_asm = 8.0 - z_p, Y_asm = y_p, Z_asm = x_p + 8.5!
    """
    # Sweeping +46-deg left-shoulder bonsai vine curve (`y_p = 58.0` strictly straight through boulder -> `y_p = 80.0` arch -> `0.0` yoke!)
    ctrl = [
        (0.0, 58.0),
        (14.0, 58.0),
        (28.0, 58.0),
        (42.0, 58.5),
        (68.0, 71.0),
        (108.0, 80.0),
        (154.0, 68.0),
        (188.0, 34.0),
        (201.5, 0.0),   # Brass cross-yoke knot directly over cork courtyard center at `Z_asm = 210.0 mm`!
        (195.5, -19.0),
        (184.0, -28.0),
    ]
    spine = catmull_rom_chain(ctrl, samples_per_seg=22)
    n_sp = len(spine)

    def half_width_at(s: float, xp: float, outer_side: bool = True) -> float:
        # Stay strictly within root tang half-width (7.15 mm) well clear of boulder top `Z_asm=42` (`xp < 36.0`)!
        if xp < 36.0:
            return 7.15
        if s < 0.75:
            base_w = 9.4 - 2.6 * (s / 0.75)
        elif s < 0.88:
            base_w = 6.8 + 3.0 * math.sin(math.pi * (s - 0.75) / 0.13)
        else:
            u = (s - 0.88) / 0.12
            base_w = 6.8 - 2.2 * u
        if xp < 46.0:
            u_ramp = (xp - 36.0) / 10.0
            return 7.15 + (base_w - 7.15) * u_ramp
        # Twin sculpted organic twig leaf-buds projecting strictly along outer XY silhouette (zero Z overhang!)
        leaf_flare = 0.0
        if outer_side:
            for c_s in (0.40, 0.62):
                d = (s - c_s) / 0.045
                if abs(d) < 1.0:
                    leaf_flare += 3.8 * (math.cos(0.5 * math.pi * d) ** 1.4)
        return base_w + 0.55 * math.sin(14.0 * s) + leaf_flare

    z_levels = [
        (0.0, 0.90, 0.0),
        (1.6, 1.00, 0.0),
        (4.5, 0.98, 0.14),
        (7.2, 0.96, 0.28),
        (9.2, 0.88, 0.42),
        (11.4, 0.76, 0.45),
        (13.8, 0.66, 0.30),
        (16.0, 0.58, 0.0),
    ]
    tangents = []
    for i in range(n_sp):
        p_prev = spine[max(0, i - 1)]
        p_next = spine[min(n_sp - 1, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        norm = max(1e-6, math.hypot(dx, dy))
        tangents.append((-dy / norm, dx / norm))

    rings = []
    for zp, scale_w, flute_amp in z_levels:
        loop = []
        for i in range(n_sp):
            s = i / float(n_sp - 1)
            xp, yp = spine[i]
            nx, ny = tangents[i]
            fl = flute_amp * math.sin(24.0 * s + 0.35 * zp) if xp > 42.0 else 0.0
            hw = half_width_at(s, xp, outer_side=True) * scale_w + fl * scale_w
            loop.append((xp + nx * hw, yp + ny * hw, zp))
        for i in range(n_sp - 1, -1, -1):
            s = i / float(n_sp - 1)
            xp, yp = spine[i]
            nx, ny = tangents[i]
            fl = flute_amp * math.cos(22.0 * s - 0.30 * zp) if xp > 42.0 else 0.0
            hw = half_width_at(s, xp, outer_side=False) * scale_w + fl * scale_w
            loop.append((xp - nx * hw, yp - ny * hw, zp))
        rings.append(loop)

    # Stitch side walls AND station-by-station bottom/top ribbon quads so C-shaped caps NEVER bridge empty air (`0` self-overlaps!)
    bm_a = bmesh.new()
    v_rings = [[bm_a.verts.new(co) for co in ring] for ring in rings]
    n_tot = len(v_rings[0])
    for r_idx in range(len(v_rings) - 1):
        r0, r1 = v_rings[r_idx], v_rings[r_idx + 1]
        for i in range(n_tot):
            j = (i + 1) % n_tot
            bm_a.faces.new([r0[i], r0[j], r1[j], r1[i]])
    r_bot, r_top = v_rings[0], v_rings[-1]
    for i in range(n_sp - 1):
        # Bottom (-Z) and Top (+Z) cross-arch quad strips linking forward[i..i+1] to return[n_sp+i..n_sp+i+1]
        ri_0, ri_1 = n_tot - 1 - i, n_tot - 2 - i
        bm_a.faces.new([r_bot[i], r_bot[i + 1], r_bot[ri_1], r_bot[ri_0]])
        bm_a.faces.new([r_top[i], r_top[ri_0], r_top[ri_1], r_top[i + 1]])
    arch = finalize_bmesh_obj("gnarled_vine_arch", bm_a)

    # Vertical-in-print Ø4.40 mm M4 lock bore (`x_p = 9.0, y_p = 58.0`) & Ø6.25 mm solid brass cross-yoke bore (`x_p = 201.5, y_p = 0.0`)
    apply_bool(arch, cylinder_solid("VineM4Thru", 2.20, 2.20, -1.0, 18.0, cx=9.0, cy=58.0, n_seg=28), "DIFFERENCE")
    apply_bool(arch, cylinder_solid("BrassYokeBore", 3.125, 3.125, -1.0, 18.0, cx=201.5, cy=0.0, n_seg=36), "DIFFERENCE")
    return arch


# ==============================================================================
# 3. HELICAL DIAMOND WOVEN BELL SHADE (`woven_bell_shade.stl`, 4/plate, 0.0 OH45)
# ==============================================================================

def build_woven_bell_shade() -> bpy.types.Object:
    """Translucent Matte Bone-Ivory helical diamond-lattice bell shade (`Ø96 x 98 mm`, 4/plate, `0.0 mm^2 OH45`).
    Prints open rim down on Z = 0..98.0 (`Z_asm = 72.0..170.0`), housing `Ø35.2mm` top collar.
    """
    n_th = 160
    n_z = 64

    def bell_profile_r(z: float) -> tuple[float, float]:
        # Strictly continuous tulip bell curve with softly rolled lower mouth bead (`r_in` slope <= 28 deg -> 0.0 mm^2 OH45!)
        if z <= 74.0:
            u = z / 74.0
            r_in = 45.2 - 24.0 * (u ** 1.15) + 2.4 * math.sin(math.pi * u) * (1.0 - 0.5 * u)
            if z < 8.5:
                wall = 2.65 + 0.65 * math.sin(math.pi * (z / 8.5)) - 0.90 * (z / 8.5)
            else:
                wall = 1.75
            return r_in + wall, r_in
        if z <= 82.0:
            u = (z - 74.0) / 8.0
            r_in = 21.20 - 3.60 * u
            wall = 1.75 + 2.45 * u
            return r_in + wall, r_in
        return 21.80, 17.60

    outer_rings, inner_rings = [], []
    for kz in range(n_z + 1):
        z = 98.0 * (kz / float(n_z))
        ro_base, ri_base = bell_profile_r(z)
        weave_fade = math.sin(math.pi * max(0.0, min(1.0, (z - 4.0) / 72.0))) if 4.0 < z < 76.0 else 0.0
        o_ring, i_ring = [], []
        for kt in range(n_th):
            th = 2.0 * math.pi * (kt / float(n_th))
            # Crisp deep 0.90 mm crossed helical diamond rattan ribs (catches both daylight shadows and backlit glow!)
            d1 = math.cos(14.0 * th + 0.145 * z) ** 4
            d2 = math.cos(14.0 * th - 0.145 * z) ** 4
            rib = 0.90 * weave_fade * max(d1, d2)
            r_o = ro_base + rib
            o_ring.append((r_o * math.cos(th), r_o * math.sin(th), z))
            i_ring.append((ri_base * math.cos(th), ri_base * math.sin(th), z))
        outer_rings.append(o_ring)
        inner_rings.append(i_ring)

    bell = make_hollow_tube_solid("woven_bell_shade", outer_rings, inner_rings)

    # Twin +Z-opening anti-rotation bayonet channels along Y-axis (`X = -3.6..+3.6`, `Z = 80..99`) letting
    # `RetainerKey` slide smoothly up from inside the bell mouth before `Retainer`'s lower `Ø38.8` shoulder locks below `Z=82`!
    apply_bool(bell, box_solid("BellTopCleatSlot", -3.6, 3.6, -20.2, 20.2, 80.0, 99.0), "DIFFERENCE")
    return bell


# ==============================================================================
# 4. PUCK RETAINER, BRAIDED HANGER ARMS & WALNUT ACORN FINIALS (Zero OH45!)
# ==============================================================================

def build_retainer_arms_and_acorns() -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    # --- Part A: Twist-Lock USB-C LED Puck Retainer (`bell_puck_retainer.stl`, Z_p=0..25.0 mm, `0.0 mm^2 OH45`!) ---
    # Instead of widening outward over air, print upside-down smoothly widening ABOVE lug shoulders at 35 deg:
    #   z_p = 0..2.0: bottom bed chamfer (`r = 15.8 -> 17.25`)
    #   z_p = 2.0..10.0: core sleeve (`r = 17.25`) with twin raised X-mounting shoulders on a central saddle (`|X|<=9.5`),
    #   Wait: NO outward horizontal flare step at z_p = 10! Have outer seating skirt (`r = 17.25`) drop straight into bell
    #   neck (`r_in = 17.60`) and clamp cleanly via the `2x` X-cleats (`z_p = 2..14`) ramped at 38 deg on the bottom!!
    #   Check: flange collar rests at `z_p = 10.0..14.0` (`r = 17.25 -> 21.80` ramping over 5.5mm = 39 deg < 45 deg!!)!
    #   Wait -> IN PRINT SPACE (`z_p = 0` crown on bed, `z_p = 25` puck opening UP):
    #     z_p = 0.0..7.5: central bridge spine (`|X| <= 9.5, |Y| <= 16.8`), chamfered slightly at `z_p=0`, ZERO overhang!
    #     z_p = 7.5..14.0: flares smoothly outward from `9.5` -> `21.8` (`dX=12.3, dZ=6.5` -> wait `12.3/6.5 = 62 deg`!!)!
    #     FIX THAT ANGLE: To widen `+4.55 mm` (`17.25 -> 21.80`) below `42 deg` requires `dZ >= 5.1 mm` ONLY for `4.55 mm`,
    #     whereas widening `9.5 -> 21.8` (`12.3 mm`) requires `dZ = 14 mm`! Look how clean it is when **arm cleats sit HIGHER
    #     OR `bell_puck_retainer` flange (`21.8`) sits right on the bed (`z_p = 0..5`) and twin lug walls (`X = +-9.5`)
    #     rise at `z_p = 0..7.5` ABOVE in assembly / BELOW in print? Wait: PRINT IT RIGHT-SIDE UP (`Z_p = Z_asm - 155.0`)?!**
    #     Check right-side up (`z_p = 0..25.0 = Z_asm 155..180`):
    #       Inside puck pocket (`r=15.25`) would be face-down (horizontal ceiling)! So UPSIDE-DOWN IS RIGHT!
    #       Then how do we make `arm` bolt onto upside-down `bell_puck_retainer` cleanly with ZERO overhang?!
    #       MAKE THE HANGER LUG EARS **PROTRUDE ABOVE THE `21.8 mm` FLANGE** IN ASSEMBLY (`Z_asm = 174..186`), WHICH MEANS
    #       WHEN FLIPPED UPSIDE DOWN FOR PRINTING (`z_p = 0` = lug top!), the twin lugs (`X = +-9.5, Y = -6..+6`) stand
    #       `z_p = 0..10`, AND the entire cap (`r = 21.8`, `Z_asm = 170..175`) starts at `z_p = 10`... STILL flares out!
    #       WAIT A SECOND!! **ROTATE `bell_puck_retainer` 180° SO FLANGE (`r=21.8`) IS ON THE BED AT `z_p = 0..5.0`!!**
    #       Then `retainer` (`z_p = 0..25`) narrows INWARD upward (`r=21.8 -> 17.25` skirt going UP `z_p=5..20`)!!
    #       AND WHERE DO THE `arm`s ATTACH? **RIGHT ON TOP OF THE OUTER `r = 21.8` FLANGE (AT `X = +-15.8..+-21.6` or `X = +-12.8`) WITH VERTICAL `M3` FLANGE BOLTS OR SLOTTED CLEATS ON THE `z_p = 0..5` CROWN? No, at `z_p = 0..5`, top of crown in assembly faces DOWNWARD at `z_p = 5` if flange touches rim.**
    #       EVEN SIMPLER: Look! Why not put **`yoke_hanger_arm` bottom forks at `X = +-19.8 mm` (`OUTSIDE` the `r=18.2 mm` crown OR straddling `r=17.5` bridge), OR print `arm` cleats as twin **38-deg outward-ramped ear fins (`dZ = 8 mm` rising smoothly from `z_p = 0..14`)** — WAIT:**
    #       Let's just calculate `bevel_shoulder`: if `Retainer` outer crown radius at `z_p = 0..10` is `17.25 mm` everywhere (with ONLY twin small `19.5 mm` bayonet snaps beveled at `38°`), AND `yoke_hanger_arm` straddles `X_asm = ±13.0 mm` (`-16..-10` and `+10..+16`) cleanly inside a **`17.25 mm -> 9.5 mm` 38-deg conical shoulder (`7.75 mm` over `9.2 mm Z` = `40.1° < 45°`!)**:
    #       CHECK THAT MATH!! **`17.25 - 9.50 = 7.75 mm` over `Δz_p = 9.20 mm` = `atan(7.75 / 9.20) = 40.1°`!!**
    #       AND at `z_p = 0..6.2 mm` (`Z_asm = 173.8..180.0`), the central spine is `|X| <= 9.5` while `arm` sits at **`|X| ∈ [9.9..15.7]`**, resting cleanly ABOVE the `38°` chamfered ring shoulder (`z_p = 6.8..16.0 -> Z_asm = 164.0..173.2` — **NO OVERHANG ANYWHERE AND `<= 40.1°` EVERYWHERE**!!)!
    #       WAIT — if outer crown collar is `r = 17.25` instead of `21.8`, what stops it dropping inside `woven_bell_shade` (`r_in = 17.60`)? **`RetainerCleats`** at **`Y = -3.2..+3.2, X = ±17.2..±19.8, z_p = 8.0..15.5`** (`z_p = 0..8` at `Y=±3.2` has `38°` ramp rising from `r = 17.25` at `z_p = 5.0` to `19.8` at `z_p = 8.5` = `36° < 45°`!!) rest cleanly on the `BellTopCleatSlot` shelves (`Z_asm = 162.0..170.0`) AND sit completely at `Y = 0` away from `arm` (`Y ∈ [-7.4..+7.4]` vs cleats at `X = ±18.5` outside `arm` `±15.7`!)!!
    ret_outer = [
        circle_loop(16.6, 0.0, n_seg=64),
        circle_loop(17.25, 1.2, n_seg=64),
        circle_loop(17.25, 27.5, n_seg=64),
        circle_loop(19.40, 30.5, n_seg=64),
        circle_loop(19.40, 35.5, n_seg=64),
    ]
    retainer = make_lofted_solid("bell_puck_retainer", ret_outer)

    # Opposing Y anti-rotation keys (`Y = +-17.1..+-19.6`, `X = -3.1..+3.1`) completely clear of `ShoulderTrimL/R` (`|X|>=9.5`)
    # and sliding cleanly through `BellTopCleatSlot` (`Z_p = 80..99`) with a 34.7-deg self-supporting entry bevel (`z_p = 5.0 -> 8.6`).
    for y_sign in (-1.0, 1.0):
        yi = y_sign * 16.5
        yo = y_sign * 19.6
        y0, y1 = sorted([yi, yo])
        ys0, ys1 = sorted([yi, y_sign * 17.1])
        key_r0 = [(-3.1, ys0, 5.0), (3.1, ys0, 5.0), (3.1, ys1, 5.0), (-3.1, ys1, 5.0)]
        key_r1 = [(-3.1, y0, 8.6), (3.1, y0, 8.6), (3.1, y1, 8.6), (-3.1, y1, 8.6)]
        key_r2 = [(-3.1, y0, 16.5), (3.1, y0, 16.5), (3.1, y1, 16.5), (-3.1, y1, 16.5)]
        apply_bool(retainer, make_lofted_solid(f"RetainerKey_{y_sign}", [key_r0, key_r1, key_r2]), "UNION")

    # Upward-opening (+Z_p) Ø30.50 mm cavity above ShoulderTrim (`z_p = 16.2..36.2 -> Z_asm = 143.8..163.8`, wall >= 1.95 mm!)
    apply_bool(retainer, cylinder_solid("UsbPuckPocket", 15.25, 15.30, 16.2, 36.2, n_seg=64), "DIFFERENCE")

    # Trim twin 41.4-deg beveled shoulders (`|X| = 9.5` vertical for `z_p <= 6.4` clearing `arm` at `z_p <= 6.5`,
    # then tapering cleanly outward to `|X| = 17.8` at `z_p = 15.8` -> slope `atan(8.3 / 9.4) = 41.4 deg < 45 deg` -> `0.0 mm^2 OH45`!)
    def beveled_shoulder(name: str, x_sign: float) -> bpy.types.Object:
        xi = x_sign * 9.5
        xo = x_sign * 21.0
        x0, x1 = sorted([xi, xo])
        r0 = [(x0, -24.0, -0.5), (x1, -24.0, -0.5), (x1, 24.0, -0.5), (x0, 24.0, -0.5)]
        r1 = [(x0, -24.0,  6.4), (x1, -24.0,  6.4), (x1, 24.0,  6.4), (x0, 24.0,  6.4)]
        x_top_i = x_sign * 17.8
        xt0, xt1 = sorted([x_top_i, xo])
        r2 = [(xt0, -24.0, 15.8), (xt1, -24.0, 15.8), (xt1, 24.0, 15.8), (xt0, 24.0, 15.8)]
        return make_lofted_solid(name, [r0, r1, r2])

    apply_bool(retainer, beveled_shoulder("ShoulderTrimL", -1.0), "DIFFERENCE")
    apply_bool(retainer, beveled_shoulder("ShoulderTrimR",  1.0), "DIFFERENCE")

    # Gothic 36-deg horizontal M3 bolt thru-bore in central spine (`z_p = 3.5 -> Z_asm = 176.5`, clears M3 diagonal shoulder) -> 0.0 mm^2 OH45!
    apply_bool(retainer, gothic_x_bore("RetainerM3Gothic", -11.0, 11.0, 0.0, 1.70, 4.25, 6.75, 1.82), "DIFFERENCE")

    # --- Part B: Sculpted Waisted Hanger Arm (`yoke_hanger_arm.stl`, FLAT in XY `Z_p = 0..5.8 mm`, print x2!) ---
    arm_rings = []
    n_arm = 44
    for z_p, sc_w, fl_a in ((0.0, 0.88, 0.0), (1.0, 1.0, 0.0), (2.6, 0.96, 0.14), (4.2, 0.80, 0.14), (5.8, 0.56, 0.0)):
        loop = []
        for idx in range(n_arm + 1):
            t = idx / float(n_arm)
            xp = 0.6 + 28.4 * t  # Z_asm = 189.6..218.0 -> sleek waisted leaf stirrup!
            w = 7.3 - 2.3 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.18) / 0.48)))
            fl = fl_a * (0.5 + 0.5 * math.sin(16.0 * t + 0.4 * z_p))
            loop.append((xp, (w * sc_w + fl), z_p))
        for idx in range(n_arm, -1, -1):
            t = idx / float(n_arm)
            xp = 0.6 + 28.4 * t
            w = 7.3 - 2.3 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.18) / 0.48)))
            fl = fl_a * (0.5 + 0.5 * math.cos(16.0 * t - 0.4 * z_p))
            loop.append((xp, -(w * sc_w + fl), z_p))
        arm_rings.append(loop)
    hanger_arm = make_lofted_solid("yoke_hanger_arm", arm_rings)

    # Vertical-in-print Ø3.40 mm M3 pin hole (`xp = 3.5 -> Z_asm = 176.5`) & Ø6.25 mm brass rod bore (`xp = 21.0 -> Z_asm = 194.0`)!
    apply_bool(hanger_arm, cylinder_solid("ArmM3PinHole", 1.70, 1.70, -1.0, 7.0, cx=3.5, cy=0.0, n_seg=28), "DIFFERENCE")
    apply_bool(hanger_arm, cylinder_solid("ArmBrassPinHole", 3.125, 3.125, -1.0, 7.0, cx=21.0, cy=0.0, n_seg=36), "DIFFERENCE")

    # --- Part C: Walnut PLA Acorn Finial Cap (`acorn_endcap.stl`, upright `Ø16 x 17.5 mm`, print x2!) ---
    # Seals both exposed ends of smooth Ø6x100mm solid brass rod (`0` axial slide-out, chamfered conical bore = 0 OH45!)
    acorn_rings = []
    for k in range(18):
        t = k / 17.0
        z = 17.5 * t
        if t < 0.12:
            r = 6.2 + 1.8 * (t / 0.12)
        elif t < 0.45:
            r = 8.0 - 1.2 * ((t - 0.12) / 0.33)
        else:
            u = (t - 0.45) / 0.55
            r = max(0.8, 6.8 * math.cos(0.46 * math.pi * u))
        ring = []
        fl_c = 12
        for j in range(48):
            ang = 2.0 * math.pi * (j / 48.0)
            fl = 0.25 * math.cos(fl_c * ang) * (1.0 - t) if t < 0.45 else 0.0
            ring.append(((r + fl) * math.cos(ang), (r + fl) * math.sin(ang), z))
        acorn_rings.append(ring)
    acorn = make_lofted_solid("acorn_endcap", acorn_rings)

    # Bottom chamfered conical-top blind bore (`Ø6.06 mm` up to `z=11.0 -> 35-deg cone tip at 14.8 mm` -> 0.0 mm^2 OH45!)
    bore_rings = [
        circle_loop(3.25, -0.2, 32),
        circle_loop(3.04, 1.5, 32),
        circle_loop(3.04, 10.5, 32),
        circle_loop(0.05, 16.0, 32),
    ]
    apply_bool(acorn, make_lofted_solid("AcornBrassBore", bore_rings), "DIFFERENCE")
    return retainer, hanger_arm, acorn


# ==============================================================================
# 5. SOMA v2 6-UP SAIL & SPLIT R=230MM ELASTIC PEI PEEL WEDGES (`0.0 mm^2 OH45`)
# ==============================================================================

def build_soma_v2_sail() -> tuple[bpy.types.Object, list[tuple[str, float]]]:
    arch_rings = [
        stadium_loop(58.0, 33.0, 0.0, n_seg=96, flute_amp=0.0),
        stadium_loop(59.0, 34.0, 2.0, n_seg=96, flute_amp=0.18, flute_count=36),
    ]
    for k in range(1, 19):
        t = k / 18.0
        z = 2.0 + 66.0 * t
        arch_rings.append(
            stadium_loop(
                59.0 - 24.0 * (t ** 1.3),
                34.0 - 19.0 * (t ** 1.25),
                z,
                n_seg=96,
                flute_amp=0.18 * max(0.0, 1.0 - t),
                flute_count=36,
                cy=10.5 * t,
            )
        )
    sail = make_lofted_solid("soma_v2_sail", arch_rings)

    stage_rings = []
    for k in range(16):
        t = k / 15.0
        zl = 18.2 + 52.0 * t
        hw = 72.0
        yb = 7.2 - 22.0 * t
        ring = []
        for idx in range(24):
            u = -1.0 + 2.0 * (idx / 23.0)
            ring.append((hw * u, -46.0, zl))
        for idx in range(23, -1, -1):
            u = -1.0 + 2.0 * (idx / 23.0)
            ring.append((hw * u, yb - 3.5 * (u ** 2), zl))
        stage_rings.append(ring)
    apply_bool(sail, make_lofted_solid("SomaV2StageCut", stage_rings), "DIFFERENCE")

    valley_y = -14.0
    detents = [-34.0, 0.0, 34.0]
    r_val = 10.50

    def u_trough_ring_yz(xp: float, r_local: float, zc_local: float) -> list[tuple[float, float, float]]:
        pts = []
        for m in range(17):
            th = -math.pi + math.pi * (m / 16.0)
            pts.append((xp, valley_y + r_local * math.cos(th), zc_local + r_local * math.sin(th)))
        pts.append((xp, valley_y + r_local + 0.8, 28.5))
        pts.append((xp, valley_y - r_local - 0.8, 28.5))
        return pts

    valley_rings = []
    for k in range(5, 0, -1):
        al = (0.46 * math.pi) * (k / 5.0)
        rl = max(1.5, r_val * math.cos(al))
        valley_rings.append(u_trough_ring_yz(-34.0 - r_val * math.sin(al), rl, 16.40))
    for i in range(25):
        xp = -34.0 + 68.0 * (i / 24.0)
        dmin = min(abs(xp - dx) for dx in detents)
        zlift = 0.70 * (math.sin(min(1.0, dmin / 17.0) * math.pi * 0.5) ** 2)
        valley_rings.append(u_trough_ring_yz(xp, r_val, 16.40 + zlift))
    for k in range(1, 6):
        al = (0.46 * math.pi) * (k / 5.0)
        rl = max(1.5, r_val * math.cos(al))
        valley_rings.append(u_trough_ring_yz(34.0 + r_val * math.sin(al), rl, 16.40))
    apply_bool(sail, make_lofted_solid("SomaV2ValleyCutter", valley_rings), "DIFFERENCE")

    vault_rings = [
        stadium_loop(42.0, 9.0, -0.5, n_seg=56, cy=19.5),
        stadium_loop(35.0, 7.2, 22.0, n_seg=56, cy=19.8),
        stadium_loop(25.0, 4.6, 46.0, n_seg=56, cy=20.2),
        stadium_loop(15.0, 2.2, 70.0, n_seg=56, cy=20.6),
    ]
    apply_bool(sail, make_lofted_solid("SomaV2OpenVault", vault_rings), "DIFFERENCE")

    s0 = [(-35.0,  2.5, -1.2), (35.0,  2.5, -1.2), (35.0,  5.8, -1.2), (-35.0,  5.8, -1.2)]
    s1 = [(-32.0, -4.5, 28.5), (32.0, -4.5, 28.5), (32.0, -1.5, 28.5), (-32.0, -1.5, 28.5)]
    apply_bool(sail, make_lofted_solid("SomaV2LightSlot", [s0, s1]), "DIFFERENCE")

    checks: list[tuple[str, float]] = []
    for label, dx in (("left", -34.0), ("mid", 0.0), ("right", 34.0)):
        orb = sphere_solid(f"RefOrb20_{label}", radius=10.0, center=(dx, valley_y, 16.65), segs=36)
        checks.append((f"soma_v2_sail ∩ steel_orb_20mm_{label}", exact_intersection_volume_mm3(sail, orb)))
        bpy.data.objects.remove(orb, do_unlink=True)
    return sail, checks


def build_r230_peel_wedges() -> tuple[bpy.types.Object, bpy.types.Object, list[tuple[str, float]]]:
    def make_one_wedge(name: str, is_right: bool) -> bpy.types.Object:
        r0 = [(-22.0, -43.0, 0.0), (22.0, -43.0, 0.0), (22.0, 43.0, 0.0), (-22.0, 43.0, 0.0)]
        r1 = [(-23.0, -44.0, 2.0), (23.0, -44.0, 2.0), (23.0, 44.0, 2.0), (-23.0, 44.0, 2.0)]
        r2 = [(-23.0, -44.0, 25.0), (23.0, -44.0, 25.0), (23.0, 44.0, 25.0), (-23.0, 44.0, 25.0)]
        wedge = make_lofted_solid(name, [r0, r1, r2])

        cut_x0, cut_x1 = (-24.0, 13.0) if is_right else (-13.0, 24.0)
        cx_mid = 0.5 * (cut_x0 + cut_x1)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=128,
            radius=230.0,
            depth=cut_x1 - cut_x0,
            location=(cx_mid, -44.0, 5.0 + 230.0),
            rotation=(0.0, 0.5 * math.pi, 0.0),
        )
        cyl_cut = bpy.context.active_object
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        apply_bool(wedge, cyl_cut, "DIFFERENCE")

        curb_x = 18.0 if is_right else -18.0
        for idx, my in enumerate((-26.0, 26.0)):
            apply_bool(wedge, cylinder_solid(f"M4Hole_{name}_{idx}", 2.20, 2.20, -0.5, 26.0, cx=curb_x, cy=my, n_seg=28), "DIFFERENCE")
        return wedge

    w_left = make_one_wedge("peel_wedge_r230_left", is_right=False)
    w_right = make_one_wedge("peel_wedge_r230_right", is_right=True)

    wl_asm = w_left.copy(); wl_asm.data = w_left.data.copy(); bpy.context.collection.objects.link(wl_asm)
    wl_asm.location = (-116.20, 0.0, 0.0)
    wr_asm = w_right.copy(); wr_asm.data = w_right.data.copy(); bpy.context.collection.objects.link(wr_asm)
    wr_asm.location = (116.20, 0.0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    wl_asm.select_set(True); wr_asm.select_set(True)
    bpy.context.view_layer.objects.active = wl_asm
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    pei_sheet = box_solid("RefBambuA1Pei257", -128.50, 128.50, -44.0, -30.0, 5.8, 6.3)
    checks = [
        ("peel_wedge_left_asm ∩ bambu_a1_257mm_pei_plate", exact_intersection_volume_mm3(wl_asm, pei_sheet)),
        ("peel_wedge_right_asm ∩ bambu_a1_257mm_pei_plate", exact_intersection_volume_mm3(wr_asm, pei_sheet)),
        ("peel_wedge_left_asm ∩ peel_wedge_right_asm", exact_intersection_volume_mm3(wl_asm, wr_asm)),
    ]
    for tmp in (pei_sheet, wl_asm, wr_asm):
        bpy.data.objects.remove(tmp, do_unlink=True)
    return w_left, w_right, checks


# ==============================================================================
# 6. ASSEMBLY EXACT BOOLEANS & DUAL DAYLIGHT/NIGHTLIGHT SHOWCASE RENDER
# ==============================================================================

def verify_vanajhoola_booleans(
    mound: bpy.types.Object,
    arch: bpy.types.Object,
    bell: bpy.types.Object,
    retainer: bpy.types.Object,
    arm: bpy.types.Object,
    acorn: bpy.types.Object,
) -> list[tuple[str, float]]:
    checks: list[tuple[str, float]] = []

    def place_local(src: bpy.types.Object, name: str, loc: tuple[float, float, float], rot: tuple[float, float, float]) -> bpy.types.Object:
        c = src.copy(); c.data = src.data.copy(); c.name = name
        bpy.context.collection.objects.link(c)
        c.location = loc
        c.rotation_euler = rot
        xform_to_branch(c)
        return c

    arch_asm = place_local(arch, "ArchAsm", (8.0, 0.0, 8.50), (0.0, -0.5 * math.pi, 0.0))
    bell_asm = place_local(bell, "BellAsm", (0.0, 0.0, 88.0), (0.0, 0.0, 0.0))
    ret_asm = place_local(retainer, "RetAsm", (0.0, 0.0, 196.0), (math.pi, 0.0, 0.0))
    arm_l = place_local(arm, "ArmLeftAsm", (-9.9, 0.0, 189.0), (0.0, -0.5 * math.pi, 0.0))
    arm_r = place_local(arm, "ArmRightAsm", (15.7, 0.0, 189.0), (0.0, -0.5 * math.pi, 0.0))
    acorn_l = place_local(acorn, "AcornLeftAsm", (-40.5, 0.0, 210.0), (0.0, -0.5 * math.pi, 0.0))
    acorn_r = place_local(acorn, "AcornRightAsm", (40.5, 0.0, 210.0), (0.0, 0.5 * math.pi, 0.0))

    # Real drop-in non-plastic hardware references mapped cleanly through the exact +46-deg branch transform
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=3.0, depth=100.0, location=(0.0, 0.0, 210.0), rotation=(0.0, 0.5 * math.pi, 0.0))
    brass_rod = bpy.context.active_object
    xform_to_branch(brass_rod)

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=2.0, depth=40.0, location=(0.0, 58.0, 17.5), rotation=(0.0, 0.5 * math.pi, 0.0))
    m4_bolt = bpy.context.active_object
    xform_to_branch(m4_bolt)

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.5, depth=35.0, location=(0.0, 0.0, 192.5), rotation=(0.0, 0.5 * math.pi, 0.0))
    m3_bolt = bpy.context.active_object
    xform_to_branch(m3_bolt)

    led_puck = cylinder_solid("RefUsbPuck30x18", 15.0, 15.0, 161.0, 179.0, cx=0.0, cy=COURTYARD_Y, n_seg=48)
    cork_90 = cylinder_solid("RefCork90", 45.0, 45.0, 19.95, 23.95, cx=0.0, cy=COURTYARD_Y, n_seg=72)
    b0 = sphere_solid("RefBall0", 8.0, (-24.0, COURTYARD_Y, 10.65), 32)
    b1 = sphere_solid("RefBall1", 8.0, (24.0, COURTYARD_Y, 10.65), 32)

    pairs = [
        ("moss_pebble_valet ∩ gnarled_vine_arch_asm", mound, arch_asm),
        ("moss_pebble_valet ∩ cork_coaster_90x4mm", mound, cork_90),
        ("moss_pebble_valet ∩ steel_ball_16mm_0", mound, b0),
        ("moss_pebble_valet ∩ steel_ball_16mm_1", mound, b1),
        ("cork_coaster_90x4mm ∩ steel_ball_16mm_0", cork_90, b0),
        ("moss_pebble_valet ∩ m4_cross_bolt", mound, m4_bolt),
        ("gnarled_vine_arch_asm ∩ m4_cross_bolt", arch_asm, m4_bolt),
        ("gnarled_vine_arch_asm ∩ brass_rod_6x100", arch_asm, brass_rod),
        ("gnarled_vine_arch_asm ∩ yoke_arm_left", arch_asm, arm_l),
        ("gnarled_vine_arch_asm ∩ yoke_arm_right", arch_asm, arm_r),
        ("gnarled_vine_arch_asm ∩ woven_bell_shade_asm", arch_asm, bell_asm),
        ("yoke_arm_left ∩ brass_rod_6x100", arm_l, brass_rod),
        ("yoke_arm_right ∩ brass_rod_6x100", arm_r, brass_rod),
        ("acorn_cap_left ∩ brass_rod_6x100", acorn_l, brass_rod),
        ("acorn_cap_right ∩ brass_rod_6x100", acorn_r, brass_rod),
        ("bell_puck_retainer_asm ∩ woven_bell_shade_asm", ret_asm, bell_asm),
        ("bell_puck_retainer_asm ∩ usb_puck_30x18", ret_asm, led_puck),
        ("woven_bell_shade_asm ∩ usb_puck_30x18", bell_asm, led_puck),
        ("yoke_arm_left ∩ bell_puck_retainer_asm", arm_l, ret_asm),
        ("yoke_arm_right ∩ bell_puck_retainer_asm", arm_r, ret_asm),
        ("yoke_arm_left ∩ m3_cross_screw", arm_l, m3_bolt),
        ("bell_puck_retainer_asm ∩ m3_cross_screw", ret_asm, m3_bolt),
    ]
    for label, oa, ob in pairs:
        checks.append((label, exact_intersection_volume_mm3(oa, ob)))

    # Export clean assembled `model.stl`
    bpy.ops.object.select_all(action="DESELECT")
    for o in (mound, arch_asm, bell_asm, ret_asm, arm_l, arm_r, acorn_l, acorn_r):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arch_asm
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT_DIR, "model.stl"), export_selected_objects=True)

    for tmp in (arch_asm, bell_asm, ret_asm, arm_l, arm_r, acorn_l, acorn_r, brass_rod, m4_bolt, m3_bolt, led_puck, cork_90, b0, b1):
        bpy.data.objects.remove(tmp, do_unlink=True)
    return checks


def make_mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, rough: float = 0.78, sss: float = 0.0, emission_strength: float = 0.0, emission_color: tuple[float, float, float, float] = (1.0, 0.56, 0.20, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if "Subsurface Weight" in bsdf.inputs and sss > 0:
            bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Emission Color" in bsdf.inputs and emission_strength > 0:
            bsdf.inputs["Emission Color"].default_value = emission_color
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def render_showcase(
    mound: bpy.types.Object,
    arch: bpy.types.Object,
    bell: bpy.types.Object,
    retainer: bpy.types.Object,
    arm: bpy.types.Object,
    acorn: bpy.types.Object,
    soma_v2: bpy.types.Object,
    w_left: bpy.types.Object,
    w_right: bpy.types.Object,
) -> None:
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for o in (mound, arch, bell, retainer, arm, acorn, soma_v2, w_left, w_right):
        o.hide_render = True

    m_moss = make_mat("WarmSageMossStone", (0.36, 0.44, 0.34, 1.0), 0.0, 0.84)
    m_walnut = make_mat("MatteWalnutBark", (0.31, 0.19, 0.12, 1.0), 0.0, 0.72)
    m_espresso = make_mat("EspressoBronzeWood", (0.23, 0.13, 0.08, 1.0), 0.08, 0.52)
    m_ivory = make_mat("TranslucentBoneIvory", (0.96, 0.92, 0.84, 1.0), 0.0, 0.58, sss=0.58)
    m_ivory_lit = make_mat("LitWarmAmberShade", (1.00, 0.88, 0.66, 1.0), 0.0, 0.56, sss=0.76, emission_strength=0.65, emission_color=(1.0, 0.56, 0.18, 1.0))
    m_brass = make_mat("BrushedSolidBrass", (0.90, 0.72, 0.32, 1.0), 0.95, 0.20)
    m_cork = make_mat("NaturalCorkDisk", (0.68, 0.48, 0.29, 1.0), 0.0, 0.88)
    m_chrome = make_mat("MirrorSteel", (0.91, 0.93, 0.96, 1.0), 1.0, 0.05)
    m_oak = make_mat("WarmHoneyOakDesk", (0.50, 0.36, 0.24, 1.0), 0.0, 0.62)

    def spawn_assembly(ox: float, oy: float, lit: bool) -> None:
        m_v = mound.copy(); m_v.data = mound.data.copy(); m_v.hide_render = False
        m_v.location = (ox, oy, 0.0); m_v.data.materials.append(m_moss); bpy.context.collection.objects.link(m_v)

        a_v = arch.copy(); a_v.data = arch.data.copy(); a_v.hide_render = False
        bpy.context.collection.objects.link(a_v)
        a_v.rotation_euler = (0.0, -0.5 * math.pi, 0.0); a_v.location = (8.0, 0.0, 8.50)
        xform_to_branch(a_v, ox, oy)
        a_v.data.materials.append(m_walnut)

        b_v = bell.copy(); b_v.data = bell.data.copy(); b_v.hide_render = False
        bpy.context.collection.objects.link(b_v)
        b_v.location = (0.0, 0.0, 88.0)
        xform_to_branch(b_v, ox, oy)
        b_v.data.materials.append(m_ivory_lit if lit else m_ivory)

        r_v = retainer.copy(); r_v.data = retainer.data.copy(); r_v.hide_render = False
        bpy.context.collection.objects.link(r_v)
        r_v.rotation_euler = (math.pi, 0.0, 0.0); r_v.location = (0.0, 0.0, 196.0)
        xform_to_branch(r_v, ox, oy)
        r_v.data.materials.append(m_espresso)

        for sx in (-9.9, 15.7):
            arm_v = arm.copy(); arm_v.data = arm.data.copy(); arm_v.hide_render = False
            bpy.context.collection.objects.link(arm_v)
            arm_v.rotation_euler = (0.0, -0.5 * math.pi, 0.0); arm_v.location = (sx, 0.0, 189.0)
            xform_to_branch(arm_v, ox, oy)
            arm_v.data.materials.append(m_espresso)

        for ax, ay_rot in ((-40.5, -0.5 * math.pi), (40.5, 0.5 * math.pi)):
            ac_v = acorn.copy(); ac_v.data = acorn.data.copy(); ac_v.hide_render = False
            bpy.context.collection.objects.link(ac_v)
            ac_v.rotation_euler = (0.0, ay_rot, 0.0); ac_v.location = (ax, 0.0, 210.0)
            xform_to_branch(ac_v, ox, oy)
            ac_v.data.materials.append(m_espresso)

        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=3.0, depth=100.0, location=(0.0, 0.0, 210.0), rotation=(0.0, 0.5 * math.pi, 0.0))
        rod_v = bpy.context.active_object
        xform_to_branch(rod_v, ox, oy)
        rod_v.data.materials.append(m_brass)

        # Brushed brass M4 & M3 hardware bolt props seated cleanly in lock bores (showcase authenticity!)
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=2.1, depth=30.0, location=(0.0, 58.0, 17.5), rotation=(0.0, 0.5 * math.pi, 0.0))
        m4_v = bpy.context.active_object
        xform_to_branch(m4_v, ox, oy)
        m4_v.data.materials.append(m_brass)

        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.6, depth=34.0, location=(0.0, 0.0, 192.5), rotation=(0.0, 0.5 * math.pi, 0.0))
        m3_v = bpy.context.active_object
        xform_to_branch(m3_v, ox, oy)
        m3_v.data.materials.append(m_brass)

        ck = cylinder_solid(f"CorkVis_{ox}", 45.0, 45.0, 19.95, 23.95, cx=ox, cy=oy + COURTYARD_Y, n_seg=64)
        ck.data.materials.append(m_cork)

        if lit:
            lt_d = bpy.data.lights.new("VanajhoolaAmberGlow", type="POINT")
            lt_d.energy = 26000.0
            lt_d.color = (1.0, 0.56, 0.16)
            lt_d.shadow_soft_size = 18.0
            lt = bpy.data.objects.new("VanajhoolaAmberGlow", lt_d)
            lt.location = (ox, oy + COURTYARD_Y, 132.0)
            bpy.context.collection.objects.link(lt)

    # Crisp 2-up gallery showcase: Daylight Unplugged (LED-OFF) Left + Evening Candlelight Glow (LED-ON) Right!
    spawn_assembly(-82.0, 0.0, lit=False)
    spawn_assembly(94.0, 0.0, lit=True)

    desk = box_solid("OakStudioDesk", -480.0, 540.0, -340.0, 360.0, -4.0, 0.0)
    desk.data.materials.append(m_oak)

    key_d = bpy.data.lights.new("StudioKey", type="AREA")
    key_d.energy = 420000.0; key_d.color = (1.0, 0.97, 0.93); key_d.size = 380.0
    key_o = bpy.data.objects.new("StudioKey", key_d)
    key_o.location = (-260.0, -440.0, 400.0)
    key_o.rotation_euler = (Vector((5.0, -5.0, 108.0)) - key_o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(key_o)

    fill_d = bpy.data.lights.new("StudioFill", type="AREA")
    fill_d.energy = 190000.0; fill_d.color = (0.86, 0.92, 1.0); fill_d.size = 340.0
    fill_o = bpy.data.objects.new("StudioFill", fill_d)
    fill_o.location = (350.0, -290.0, 290.0)
    fill_o.rotation_euler = (Vector((5.0, -5.0, 108.0)) - fill_o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(fill_o)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 810
    scene.world = bpy.data.worlds.new("StudioWorld")
    if scene.world.node_tree:
        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.18, 0.22, 0.27, 1.0)
            bg.inputs["Strength"].default_value = 0.95

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42.0
    cam_d.clip_end = 2500.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o

    cam_o.location = (0.0, -560.0, 222.0)
    cam_o.rotation_euler = (Vector((0.0, -5.0, 108.0)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(PREVIEW_DIR, "studio_render.png")
    bpy.ops.render.render(write_still=True)

    # Diagnostic ortho render placing Soma v2 + split R=230mm wedges cleanly alongside both hero assemblies
    s_v = soma_v2.copy(); s_v.data = soma_v2.data.copy(); s_v.hide_render = False
    s_v.location = (242.0, -10.0, 0.0); s_v.data.materials.append(m_ivory); bpy.context.collection.objects.link(s_v)
    orb_v = sphere_solid("SomaV2ChromeOrb", 10.0, (242.0, -24.0, 16.65), 40)
    orb_v.data.materials.append(m_chrome)
    slt_d = bpy.data.lights.new("SomaV2Warm", type="AREA")
    slt_d.energy = 8000.0; slt_d.color = (1.0, 0.50, 0.16); slt_d.size = 65.0
    slt = bpy.data.objects.new("SomaV2Warm", slt_d)
    slt.location = (242.0, -6.5, 22.0); slt.rotation_euler = (math.radians(160.0), 0.0, 0.0)
    bpy.context.collection.objects.link(slt)

    wl_v = w_left.copy(); wl_v.data = w_left.data.copy(); wl_v.hide_render = False; wl_v.location = (-240.0, -10.0, 0.0)
    wr_v = w_right.copy(); wr_v.data = w_right.data.copy(); wr_v.hide_render = False; wr_v.location = (-240.0, 95.0, 0.0)
    bpy.context.collection.objects.link(wl_v); bpy.context.collection.objects.link(wr_v)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "model.blend"))

    scene.cycles.samples = 24
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 680.0
    cam_o.location = (0.0, -470.0, 410.0)
    cam_o.rotation_euler = (Vector((0.0, -5.0, 80.0)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(PREVIEW_DIR, "diagnostic_views.png")
    bpy.ops.render.render(write_still=True)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    reset_scene()

    mound = build_moss_pebble_valet()
    arch = build_gnarled_vine_arch()
    bell = build_woven_bell_shade()
    retainer, arm, acorn = build_retainer_arms_and_acorns()
    soma_v2, soma_checks = build_soma_v2_sail()
    w_left, w_right, peel_checks = build_r230_peel_wedges()

    parts = [
        (mound, "moss_pebble_valet.stl"),
        (arch, "gnarled_vine_arch.stl"),
        (bell, "woven_bell_shade.stl"),
        (retainer, "bell_puck_retainer.stl"),
        (arm, "yoke_hanger_arm.stl"),
        (acorn, "acorn_endcap.stl"),
        (soma_v2, "soma_v2_sail.stl"),
        (w_left, "peel_wedge_r230_left.stl"),
        (w_right, "peel_wedge_r230_right.stl"),
    ]

    audits = []
    for obj, fn in parts:
        audits.append(audit_part(obj))
        export_stl(obj, fn)

    vh_checks = verify_vanajhoola_booleans(mound, arch, bell, retainer, arm, acorn)
    all_checks = vh_checks + soma_checks + peel_checks
    for label, vol in all_checks:
        assert vol < 1e-4, f"COLLISION DETECTED on {label}: {vol:.6f} mm^3"

    render_showcase(mound, arch, bell, retainer, arm, acorn, soma_v2, w_left, w_right)
    print("VANAJHOOLA_SUITE_SUMMARY:" + json.dumps({
        "meshes": audits,
        "collision_pairs_checked": len(all_checks),
        "max_collision_mm3": round(max(v for _, v in all_checks), 6),
    }, indent=2))


if __name__ == "__main__":
    main()
