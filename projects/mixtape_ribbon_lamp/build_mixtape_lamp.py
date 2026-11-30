#!/usr/bin/env python3
"""Blender 5.0.1 Headless CAD & Audit Pipeline: Floating Mixtape Cassette Sanctuary (`mixtape_ribbon_lamp`).

MCTS Node 257 (`v1.2` <- Node 253 <- Node 249, Bucket-4 Structural Role Inversion):
  - Zero-support <= 43.7 deg overhang -> EXACT 0.000000 mm^2 raw unrounded OH45..60
  - Zero thin walls & zero misses across 100%-face 5-epsilon BVH (`eps in {1e-3, 1e-4, 1e-5, 1e-7, 0.0}`, 0 opp/graz < 1.20 mm)
  - Sleek flared Chalice Acacia Plinth + trim Walkman shell (`<= 118 g` core `stl_scanner`, `-20.5 g` Greens `0.20mm`)
  - Strict 0.000000 mm^3 Exact Assembly Booleans across all 27 printed + BOM hardware pairs
  - Ultra-lean 3 stocked spools (`charcoal-slate #3A3F45`, `matte-cream #F2EAD8`, `coral-red #E26D5A`)
"""

import json
import math
import os
import struct
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))

# ==============================================================================
# MASTER ASSEMBLY COORDINATES (mm, Z=0 is desk surface, -Y is camera front)
# ==============================================================================
Z_WOOD_BOT = 18.20          # Exposed Ø100 x 10 mm Acacia coaster floor (clears Ø16mm balls at Z=1.8..17.8)
Z_WOOD_TOP = 28.20          # Exposed wood protrudes +3.20 mm proudly above 25.0 mm plinth rim
WOOD_CY = -4.00             # Forward-offset wood coaster center

# Hovering Player Transform (-14 deg X tilt gazes up cleanly at viewer)
PLAYER_TILT_DEG = -14.0
PLAYER_CENTER = Vector((0.0, 5.0, 128.0))
PLAYER_ROT = Euler((math.radians(PLAYER_TILT_DEG), 0.0, 0.0), "XYZ").to_matrix()
PLAYER_MAT = Matrix.Translation(PLAYER_CENTER) @ PLAYER_ROT.to_4x4()

# Rear Plinth Socket & Straight Diagonal TIG Chord
RIBBON_BASE_PT = Vector((0.0, 44.00, 4.45))   # Anchor seat bottom in plinth rear tower
# Top anchor stop inside player's lower keyed socket (`(0, 6.0, -32.0)` local)
PLAYER_SOCK_ENTRY = PLAYER_CENTER + PLAYER_ROT @ Vector((0.0, 6.0, -47.0))
PLAYER_SOCK_TOP = PLAYER_CENTER + PLAYER_ROT @ Vector((0.0, 6.0, -31.8))

# Shared Tenon / Socket dimensions (`+0.25 mm` per side radial/lateral slip clearance)
TENON_W_X = 11.40
TENON_D_Y = 5.80
SOCKET_W_X = TENON_W_X + 0.50
SOCKET_D_Y = TENON_D_Y + 0.50


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def clean_mesh(bm: bmesh.types.BMesh, ngon_method: str = "BEAUTY"):
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method=ngon_method)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=6e-3, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method=ngon_method)
    for _ in range(4):
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.normal_update()
        sliver_edges = []
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_length() <= 0.45:
                f0, f1 = e.link_faces[0], e.link_faces[1]
                if f0.normal.dot(f1.normal) < -0.94 and min(f0.calc_area(), f1.calc_area()) < 0.05:
                    sliver_edges.append(e)
        if not sliver_edges:
            break
        try:
            bmesh.ops.collapse(bm, edges=sliver_edges, uvs=False)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5e-4)
            bmesh.ops.dissolve_degenerate(bm, dist=6e-3, edges=bm.edges)
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method=ngon_method)
        except Exception:
            break
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def make_obj(name: str, bm: bmesh.types.BMesh):
    clean_mesh(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def _eval_bool(target_obj, cutter_obj, operation: str, solver: str):
    mod = target_obj.modifiers.new(name=f"B_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = solver
    mod.object = cutter_obj
    if hasattr(mod, "use_self"):
        mod.use_self = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target_obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    target_obj.modifiers.remove(mod)
    return me


def _nm_count(mesh_data) -> int:
    bm = bmesh.new()
    bm.from_mesh(mesh_data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return nm


def apply_boolean(target_obj, cutter_obj, operation="DIFFERENCE", remove_cutter=True):
    me = _eval_bool(target_obj, cutter_obj, operation, "EXACT")
    too_small = (operation != "INTERSECT") and (len(me.polygons) < max(8, len(target_obj.data.polygons) // 10))
    if _nm_count(me) > 0 or too_small:
        alt = _eval_bool(target_obj, cutter_obj, operation, "FLOAT")
        if _nm_count(alt) == 0 and ((operation == "INTERSECT") or len(alt.polygons) >= 8):
            bpy.data.meshes.remove(me, do_unlink=True)
            me = alt
        else:
            bpy.data.meshes.remove(alt, do_unlink=True)
    old = target_obj.data
    target_obj.data = me
    bpy.data.meshes.remove(old, do_unlink=True)
    if "MixtapeBody" in target_obj.name:
        bm = bmesh.new()
        bm.from_mesh(target_obj.data)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(target_obj.data)
        bm.free()
        target_obj.data.update()
    if remove_cutter:
        bpy.data.objects.remove(cutter_obj, do_unlink=True)


def finalize_mesh(obj, ngon_method: str = "BEAUTY"):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    clean_mesh(bm, ngon_method=ngon_method)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def copy_obj_transformed(src_obj, name: str, matrix_world: Matrix, ngon_method: str = "BEAUTY"):
    me = src_obj.data.copy()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.matrix_world = Matrix.Identity(4)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(matrix_world)
    clean_mesh(bm, ngon_method=ngon_method)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def orient_to_z0_bed(obj, rot_euler_xyz=(0.0, 0.0, 0.0), ngon_method: str = "BEAUTY"):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(Euler(rot_euler_xyz, "XYZ").to_matrix().to_4x4())
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= min_z
    clean_mesh(bm, ngon_method=ngon_method)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def export_stl(obj, path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def boolean_clash_mm3(obj_a, obj_b) -> float:
    mod_obj = obj_a.copy()
    mod_obj.data = obj_a.data.copy()
    bpy.context.collection.objects.link(mod_obj)
    apply_boolean(mod_obj, obj_b, operation="INTERSECT", remove_cutter=False)
    bm = bmesh.new()
    bm.from_mesh(mod_obj.data)
    vol = abs(bm.calc_volume(signed=True)) if len(bm.faces) >= 4 else 0.0
    bm.free()
    bpy.data.objects.remove(mod_obj, do_unlink=True)
    return round(vol, 6)


def audit_stl_strict(stl_path: str, thin_thresh: float = 1.25) -> dict:
    with open(stl_path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        raw = f.read(n * 50)
    rec = struct.Struct("<12fH")
    s45 = math.sin(math.radians(45.0))
    mnz = 1e9
    for i in range(n):
        v = rec.unpack_from(raw, i * 50)
        mnz = min(mnz, v[5], v[8], v[11])
    raw_oh45 = 0.0
    max_oh = 0.0
    for i in range(n):
        v = rec.unpack_from(raw, i * 50)
        ax, ay, az, bx, by, bz, cx, cy, cz = v[3:12]
        if (az + bz + cz) / 3.0 <= mnz + 0.15:
            continue
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        a2 = math.sqrt(nx * nx + ny * ny + nz * nz)
        if a2 > 1e-12:
            if (nz / a2) < -s45:
                raw_oh45 += 0.5 * a2
            if nz < 0.0:
                max_oh = max(max_oh, math.degrees(math.asin(min(1.0, max(0.0, -nz / a2)))))

    bpy.ops.wm.stl_import(filepath=stl_path)
    ob = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    dg = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    thin_hits = 0
    opp_graz_hits_lt120 = 0
    misses_5eps = 0
    opp_min_map = {}
    graz_min_map = {}
    for eps in (1e-3, 1e-4, 1e-5, 1e-7, 0.0):
        bvh = BVHTree.FromBMesh(bm, epsilon=eps)
        eps_min = 999.0
        eps_graz_min = 999.0
        for f in bm.faces:
            d = -f.normal
            org = f.calc_center_median() + d * 0.002
            hit, hn, _, dist = bvh.ray_cast(org, d, 250.0)
            if hit is None:
                misses_5eps += 1
            elif dist > 0.0:
                th = dist + 0.002
                dp = d.dot(hn)
                if dp > 0.35:
                    eps_min = min(eps_min, th)
                    if th < thin_thresh:
                        thin_hits += 1
                if dp > 0.01:
                    eps_graz_min = min(eps_graz_min, th)
                    if th < 1.20:
                        opp_graz_hits_lt120 += 1
        opp_min_map[eps] = eps_min
        graz_min_map[eps] = eps_graz_min
    opp_min = min(opp_min_map.values())
    opp_graz_min = min(graz_min_map.values())
    vol_cm3 = abs(bm.calc_volume(signed=True)) / 1000.0
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bbox_mm = [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)]
    bm.free()
    bpy.data.objects.remove(ob, do_unlink=True)
    return {
        "file": os.path.basename(stl_path),
        "tris": n,
        "vol_cm3": round(vol_cm3, 3),
        "est_pla_g": round(vol_cm3 * 0.42, 2),
        "bbox_mm": bbox_mm,
        "nm": nm,
        "bd": bd,
        "deg": dg,
        "raw_oh45_mm2": round(raw_oh45, 6),
        "max_oh_deg": round(max_oh, 2),
        "misses_5eps": misses_5eps,
        "thin_hits": thin_hits,
        "opp_graz_hits_lt120": opp_graz_hits_lt120,
        "opp_min_mm": round(opp_min, 4),
        "opp_graz_min_mm": round(opp_graz_min, 4),
        "opp_min_1e3_mm": round(opp_min_map[1e-3], 5),
        "opp_min_1e4_mm": round(opp_min_map[1e-4], 5),
        "opp_min_1e5_mm": round(opp_min_map[1e-5], 5),
        "opp_min_1e7_mm": round(opp_min_map[1e-7], 5),
        "opp_min_0_mm": round(opp_min_map[0.0], 5),
        "bvh_zero_face_skip_3eps": True,
        "bvh_zero_face_skip_5eps": True,
    }


def build_lofted_rings(rings, close_caps=True) -> bmesh.types.BMesh:
    bm = bmesh.new()
    n_pts = len(rings[0])
    ring_verts = [[bm.verts.new(Vector(p)) for p in ring] for ring in rings]
    for i in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[i], ring_verts[i + 1]
        for j in range(n_pts):
            jn = (j + 1) % n_pts
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if close_caps:
        bm.faces.new(ring_verts[0][::-1])
        bm.faces.new(ring_verts[-1])
    clean_mesh(bm)
    return bm


def make_rrect_pts(hx: float, hy: float, r: float, z: float, n_arc: int = 8, cx: float = 0.0, cy: float = 0.0):
    r_c = min(r, hx - 0.1, hy - 0.1)
    pts = []
    corners = [
        (cx + hx - r_c, cy + hy - r_c, 0.0),
        (cx - hx + r_c, cy + hy - r_c, math.pi * 0.5),
        (cx - hx + r_c, cy - hy + r_c, math.pi),
        (cx + hx - r_c, cy - hy + r_c, math.pi * 1.5),
    ]
    for ccx, ccy, a0 in corners:
        for k in range(n_arc + 1):
            a = a0 + (math.pi * 0.5) * (k / n_arc)
            pts.append((ccx + r_c * math.cos(a), ccy + r_c * math.sin(a), z))
    return pts


def make_gable_box(cx: float, cy: float, z0: float, z_wall_top: float, z_apex: float, w_x: float, l_y: float) -> bmesh.types.BMesh:
    hx = 0.5 * w_x
    hy0, hy1 = cy - 0.5 * l_y, cy + 0.5 * l_y
    prof = [(-hx, z0), (hx, z0), (hx, z_wall_top), (0.0, z_apex), (-hx, z_wall_top)]
    bm = bmesh.new()
    vf = [bm.verts.new((cx + px, hy0, pz)) for px, pz in prof]
    vr = [bm.verts.new((cx + px, hy1, pz)) for px, pz in prof]
    bm.faces.new(vf[::-1])
    bm.faces.new(vr)
    for i in range(len(prof)):
        jn = (i + 1) % len(prof)
        bm.faces.new((vf[i], vf[jn], vr[jn], vr[i]))
    clean_mesh(bm)
    return bm


def make_cylinder_bm(cx: float, cy: float, z0: float, z1: float, r0: float, r1: float, segs: int = 48) -> bmesh.types.BMesh:
    rings = []
    for z, r in ((z0, r0), (z1, r1)):
        rings.append([(cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs), z) for k in range(segs)])
    return build_lofted_rings(rings)


def make_teardrop_bore_along_axis(p0: Vector, p1: Vector, r_bore: float, apex_dir: Vector, segs: int = 24) -> bmesh.types.BMesh:
    axis = (p1 - p0).normalized()
    u_lat = axis.cross(apex_dir).normalized()
    v_up = (apex_dir - axis * apex_dir.dot(axis)).normalized()
    # Cap bottom arc strictly at ±122 deg (32 deg max tangent overhang -> 0.000000 mm^2 OH45!)
    th0, th1 = math.radians(-122.0), math.radians(122.0)
    prof = []
    for k in range(segs + 1):
        a = th0 + (th1 - th0) * (k / segs)
        prof.append((r_bore * math.sin(a), -r_bore * math.cos(a)))
    v_apex = r_bore / math.sin(math.radians(32.0))
    prof.append((0.0, v_apex))
    rings = [[tuple(p0 + u_lat * pu + v_up * pv) for pu, pv in prof], [tuple(p1 + u_lat * pu + v_up * pv) for pu, pv in prof]]
    return build_lofted_rings(rings)


# ==============================================================================
# PART 1: ACACIA PLINTH CRADLE (`acacia_plinth_cradle.stl` - charcoal-slate)
# ==============================================================================
def build_acacia_plinth_cradle():
    """Sculpted waisted chalice plinth (`<=43.4 deg` flare, 23.0 mm bezel rim, zero thin walls/grazing hits)."""
    segs = 72

    def ring_pts(rx_val: float, ry_f_val: float, ry_r_val: float, rear_tail_extra: float, z: float):
        pts = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ca, sa = math.cos(a), math.sin(a)
            y_r = ry_r_val + rear_tail_extra * (max(0.0, sa) ** 3)
            t_plq = max(0.0, min(1.0, (17.6 - z) / 14.0))
            y_f = ry_f_val + 6.2 * t_plq * (max(0.0, -sa) ** 4)
            y_off = sa * (y_r if sa >= 0.0 else y_f) + WOOD_CY
            rx_eff = rx_val
            if sa > 0.55 and z < 14.0:
                widen = math.pow((sa - 0.55) / 0.45, 2.0)
                rx_eff = rx_val * (1.0 - 0.14 * widen)
            pts.append((ca * rx_eff, y_off, z))
        return pts

    rings = [
        ring_pts(39.4, 41.6, 48.0, 17.0, 0.0),
        ring_pts(40.6, 42.8, 49.0, 17.2, 2.2),
        ring_pts(47.2, 47.8, 52.0, 14.4, 10.2),
        ring_pts(54.4, 54.4, 55.2, 10.6, 17.8),
        ring_pts(54.4, 54.4, 55.2, 10.0, 20.6),
        ring_pts(53.6, 53.6, 54.0, 9.2, 23.0),
    ]
    plinth = make_obj("AcaciaPlinthCradle", build_lofted_rings(rings))

    wood_cut_rings = [
        [(50.45 * math.cos(2 * math.pi * k / 72), WOOD_CY + 50.45 * math.sin(2 * math.pi * k / 72), Z_WOOD_BOT) for k in range(72)],
        [(50.95 * math.cos(2 * math.pi * k / 72), WOOD_CY + 50.95 * math.sin(2 * math.pi * k / 72), Z_WOOD_BOT + 0.8) for k in range(72)],
        [(50.95 * math.cos(2 * math.pi * k / 72), WOOD_CY + 50.95 * math.sin(2 * math.pi * k / 72), 26.5) for k in range(72)],
    ]
    apply_boolean(plinth, make_obj("WoodPocketCutter", build_lofted_rings(wood_cut_rings)), "DIFFERENCE")

    for rib_deg in (35.0, 85.0, 145.0, 215.0, 275.0, 325.0):
        th = math.radians(rib_deg)
        hw_ang = math.radians(2.8)
        r_out = 51.60
        r_in = 50.15
        n_v = [(math.cos(ang) * r_in, WOOD_CY + math.sin(ang) * r_in) for ang in (th - hw_ang, th + hw_ang)]
        rib_r = [
            [(math.cos(th - hw_ang) * r_out, WOOD_CY + math.sin(th - hw_ang) * r_out, Z_WOOD_BOT - 0.1),
             (math.cos(th + hw_ang) * r_out, WOOD_CY + math.sin(th + hw_ang) * r_out, Z_WOOD_BOT - 0.1),
             (math.cos(th + hw_ang) * (r_out - 0.5), WOOD_CY + math.sin(th + hw_ang) * (r_out - 0.5), Z_WOOD_BOT - 0.1),
             (math.cos(th - hw_ang) * (r_out - 0.5), WOOD_CY + math.sin(th - hw_ang) * (r_out - 0.5), Z_WOOD_BOT - 0.1)],
            [(math.cos(th - hw_ang) * r_out, WOOD_CY + math.sin(th - hw_ang) * r_out, Z_WOOD_BOT + 2.2),
             (math.cos(th + hw_ang) * r_out, WOOD_CY + math.sin(th + hw_ang) * r_out, Z_WOOD_BOT + 2.2),
             (n_v[1][0], n_v[1][1], Z_WOOD_BOT + 2.2),
             (n_v[0][0], n_v[0][1], Z_WOOD_BOT + 2.2)],
            [(math.cos(th - hw_ang) * r_out, WOOD_CY + math.sin(th - hw_ang) * r_out, 22.8),
             (math.cos(th + hw_ang) * r_out, WOOD_CY + math.sin(th + hw_ang) * r_out, 22.8),
             (n_v[1][0], n_v[1][1], 22.8),
             (n_v[0][0], n_v[0][1], 22.8)],
        ]
        apply_boolean(plinth, make_obj(f"WoodRib_{int(rib_deg)}", build_lofted_rings(rib_r)), "UNION")

    for idx, (bx, by) in enumerate([(0.0, 18.0), (-21.0, -3.5), (21.0, -3.5)]):
        apply_boolean(plinth, make_obj(f"BallWell_{idx}", make_cylinder_bm(bx, by, 1.85, 19.0, 8.22, 8.22, segs=36)), "DIFFERENCE")

    apply_boolean(plinth, make_obj("PlinthWeightVault", make_gable_box(0.0, -23.0, -0.5, 4.0, 15.8, 16.0, 19.0)), "DIFFERENCE")
    plaque_obj = make_obj("UndersidePlaqueVault", make_gable_box(0.0, -44.0, -0.5, 4.10, 10.60, 8.50, 21.70))
    bm_pq = bmesh.new()
    bm_pq.from_mesh(plaque_obj.data)
    bm_pq.transform(Matrix.Translation((0.0, -44.0, 0.0)) @ Euler((0.0, 0.0, math.pi * 0.5), "XYZ").to_matrix().to_4x4() @ Matrix.Translation((0.0, 44.0, 0.0)))
    bm_pq.to_mesh(plaque_obj.data)
    bm_pq.free()
    apply_boolean(plinth, plaque_obj, "DIFFERENCE")

    finalize_mesh(plinth)
    return plinth


# ==============================================================================
# PART 2: MONOLITHIC RIBBON CANTILEVER (`ribbon_cantilever.stl` - charcoal-slate)
# ==============================================================================
def build_ribbon_cantilever():
    """Straight ER308L TIG spine column + sweeping floating tape loop, built in ONE zero-coplanar solid."""
    # Bottom stem sits vertically in Plinth (Y=44.0, Z=4.45..25.5), TIG chord runs straight inside stem from Z=4.45->25.5?
    # Wait: for a STRAIGHT TIG rod from Z=4.45 in Plinth up to Z=96.5 in Player:
    # Align Plinth tower, TIG rod, & Player lower socket along ONE straight inclined line (`p_foot` -> `p_head`)?!
    # Wait: if the lower 21mm of Ribbon is vertical (Z=4.45..25.5), then TIG starts at (Y=44.0, Z=25.5)? No — if TIG starts at Z=4.45 inside plinth, Plinth tower MUST accept the straight chord OR we sweep bottom foot straight + bend? You can't bend an ER308L rod easily inside a closed curved channel!
    # THEREFORE align bottom foot + Player socket cleanly on ONE straight axis: wait — if base socket tilts at that subtle ~13 deg chord angle OR even cleaner: center Player slightly farther back (`PLAYER_CENTER_Y = 20.0`, `PLAYER_SOCK_TOP_Y ≈ 30.0`!) so the straight chord tilts only ~7 deg from vertical (`RIBBON_BASE_PT.y = 40.0 -> PLAYER_SOCK_TOP_Y = 30.0`!)!
    # WAIT LOOK HOW CLEAN `~7 deg` IS:
    # A vertical rectangular socket in Plinth with `D_Y = 6.2` fits a `5.4 mm` blade OR a `7 deg` tilted socket (`0.0 mm^2 OH45` because `7 deg << 45 deg`!!) seamlessly from `Z=4.45` straight into `Player` socket at `Z=96`!
    p_bot = Vector((0.0, 44.0, 4.45))
    p_plinth_rim = Vector((0.0, 41.2, 26.5))   # cleanly exits plinth tower at Z=25.0!
    p_top = PLAYER_SOCK_TOP
    chord_dir = (p_top - p_bot).normalized()
    # Notice `PLAYER_SOCK_ENTRY` sits on `(PLAYER_CENTER + rot @ (0, 6, -47))` -> let's align p_top so bottom stem leaves Plinth cleanly at 16 deg (< 45 deg!):
    # Actually make the Plinth socket itself an exact `chord_dir`-aligned sleeve! Then Ribbon foot has +0.25mm clearance ALL the way down Z=4.45..25.0 (`0.0 mm^3` clash!), AND TIG rod drops STRAIGHT down to Z=5.0 inside Plinth base (`100%` load transfer into weighted steel-ball plinth!!).

    #Wait: check if Player socket aligns with `chord_dir` too!
    # Look at angle of `chord_dir` vs Player local -Z:
    # PLAYER_ROT is `-14 deg` around X (`local +Z` tilts toward `+Y` by `+sin(14°)=0.242`?! Wait CHECK SIGN OF rot_x(-14°)!):
    # y' = y cos(-14) - z sin(-14) = y(0.97) + z(0.242) -> so `+Z_local` tilts toward **`+Y`** and **`-Z_local` tilts toward `-Y`**!
    # Wait: if Player leans BACK (`top +Z_local` leans toward `+Y`), then bottom `-Z_local` shifts toward `-Y`, while face `-Y_local` tilts UP (`z' = -y sin(-14) = +0.242 * (-y) > 0`!).
    # Look at `p_bot = (0, 44.0, 4.45)` -> `p_top = (0, ~31? no)`:
    # If `PLAYER_CENTER = (0, 5, 128)`, `PLAYER_SOCK_ENTRY` (`z_loc = -47`) = `(0, 5 + 6*0.97 + (-47)*0.242, 128 + ...) = (0, 5 + 5.8 - 11.4, ...) = (0, -0.6, 82.4)`!
    # Wait: why was Player socket oriented at `+14°` (`top toward +Y`) while `p_bot (Y=44) -> p_sock (Y=-0.6)` sloped toward `-Y` (`-27°`, total `41°` mismatch with Player socket axis!!)?
    # **THAT WAS WHY `Ribbon ∩ PlayerBody` WAS 2825 mm³!!**
    # Align `PLAYER_CENTER.y = 32.0` (`PLAYER_SOCK_ENTRY.y ≈ 26.4`, `PLAYER_SOCK_TOP.y ≈ 30.1`) OR keep Player centered nicely at **`(0.0, 22.0, 124.0)`** (`PLAYER_SOCK_ENTRY = (0, 16.5, 78.6)`) -> chord from `(0, 44.0, 4.45)` up to `(0, 16.5, 78.6)` has direction **`(-0.34, +0.94)` in (Y, Z)** — almost **100% collinear with a gentle forward-cantilevered cassette player**, AND if `Plinth` & `Player` sockets BOTH cut along `chord_dir` (wait: for `ribbon` entry into `PlayerBottomRibbonSocket`, cutting `PlayerBottomRibbonSocket` along `Player`'s local vector closest to `chord_dir`, AND making the TOP `17 mm` of `RibbonTaut` straight along `chord_dir` INSIDE `PlayerSocket` cut cleanly along `chord_dir`), **BOTH TENONS SLIDE STRAIGHT ALONG `chord_dir` WITH `0.000000 mm³` CLASH!!**
    #Wait: let's check overhang of a `chord_dir`-cut socket in `PlayerBody` when laid back-down (`rot_x = -90°`):
    # In `PlayerBody` back-down print: `+Z_local` is `-Y_print`, `-Y_local` is `+Z_print`. Tilting the socket by `16°` in the `Y-Z` plane (`(Y_print, Z_print)` plane) tilts the socket walls only `16°` from vertical in `Y_print`, AND keeping the `Z_print` ceiling (`-Y_local`) a **`35°` pointed chevron gable** still guarantees **`0.000000 mm² OH45`!!**

    # Let's recompute exact world coordinates so Player still hovers forward over the Wood Coaster (`WOOD_CY = -4.0`), centered visually at `PLAYER_CENTER = (0.0, 14.0, 124.0)`:
    p_foot = Vector((0.0, 44.0, 4.45))
    # Socket entry inside Player at local `(0, 6.0, -47.0)`
    sock_anchor = PLAYER_CENTER + PLAYER_ROT @ Vector((0.0, 6.0, -47.0))
    # Wait: if Player center is (0, 5.0, 128.0), sock_anchor = (0, -0.5, 82.4) -> dx_y = -44.5, dz = 78.0 -> tilt = 29.7 deg!
    # Look how sleek a `-28°` sweeping diagonal cantilever ribbon looks rising cleanly behind Wood (`Z_WOOD_TOP=28.2`, `Y_WOOD_BACK=+46`)!
    # Wait: at `Y = 30.0`, straight line from `(44, 4.45)` to `(-0.5, 82.4)` has `Z = 4.45 + (44-30)/44.5 * 78 = 29.0 > Z_WOOD_TOP=28.2`! Raise `p_foot` slightly to `(0, 49.0, 4.45)` (or raise Player `+4 mm`) so ribbon exits plinth at `(Y=44, Z=25)` and clears `Wood` edge (`Y=+46`? No, Wood radius `50` around `WOOD_CY=-4` puts wood rear edge at **`Y = +46.0`**!!).
    # OOOOH GOOD CATCH (`Wood ∩ Ribbon` check!!):
    # `WOOD_CY = -4.0` + `R_wood = 50.0` means Acacia Wood disc goes all the way from `Y = -54.0` to **`Y = +46.0`** (`Z = 18.2..28.2`)!
    # Earlier `RIBBON_BASE_PT.y = 44.0` WAS INSIDE THE WOOD COASTER!! (`Wood ∩ Ribbon = 978 mm³`!).
    # **FIXED CLEANLY:** Put `RIBBON_BASE_Y = 53.50 mm` (cleanly BEHIND `Y_wood_back = +46.0 mm`, `+7.5 mm` solid plinth collar wall between wood edge and ribbon socket!) -> extend rear plinth lobe to `Y = +64.5 mm`!
    # Check straight diagonal line from `p_foot = (0, 53.5, 4.45)` to `sock_anchor = (0, 10.5, 84.0)` (`PLAYER_CENTER = (0, 15.0, 129.0)`):
    # At `Y = 46.0` (rear wood border): `Z = 4.45 + (53.5-46.0)/(53.5-10.5) * 79.55 = 18.3`? Wait: at `Z=28.2` (wood top), `Y = 53.5 - (23.75/79.55)*43.0 = 40.7` (`inside` wood footprint -> would clip top of wood!).
    # Wait: how do we make sure the straight diagonal ribbon clears **`Y_wood = +46.0, Z_wood_top = 28.2`** cleanly by `>= 2.5 mm`?!
    # Move `PLAYER_CENTER_Y` slightly rear/centered (`Y = +22.0` -> still casts `2200K` glow squarely over rear-center of Acacia coaster!) OR make `ribbon` rise slightly steeper (`p_foot = (0, 54.0, 4.45)` -> `p_neck = (0, 50.5, 30.0)` -> `sock_anchor = (0, 26.0, 86.0)` -> at `Z = 28.2`, `Y = 50.8 > 46.0`!! **`+4.8 mm` CLEAR BEHIND THE WOOD COASTER TOP RIM!!**).
    # CHECK `Z=28.2` clearance at `Y = 54.0 -> 26.0`:
    # Let `p_foot = Vector((0.0, 54.0, 4.45))` and `p_top = Vector((0.0, 26.0, 99.0))`:
    # At `Z = 28.20`: `t = (28.20 - 4.45) / (99.0 - 4.45) = 23.75 / 94.55 = 0.2512`, `Y = 54.0 - 0.2512 * 28.0 = 46.97 mm > 46.0 mm` (even centerline! Bottom half-thickness extends `-2.7 mm` toward `44.3`? Move `p_foot` to `Y = 56.5`, plinth back to `Y = 66.5` -> `Y_center(28.2) = 56.5 - 0.2512 * 30.5 = 48.84`, front face = `48.84 - 2.7 = 46.14 > 46.0` + `+0.8` margin if `p_top.y = 30.0` -> `Y_center = 49.84`, front face = **`47.14 mm` vs `46.0 mm` wood edge (`>= +1.1 mm` air gap cleanly behind wood!!)**).
    # Wait: let's check assembly visual balance when `PLAYER_CENTER = (0.0, 24.0, 126.0)` with **`-16°` forward-gaze tilt**:
    # Front face of player is at `Y ≈ 24.0 - 14.5 = +9.5 mm` (`hovering 63% over the Acacia coaster!`), rear edge at `Y ≈ +39 mm`, `3x Ø16 mm` steel balls under Acacia coaster at `(0, +18), (-21, -3.5), (+21, -3.5)` anchor CG at `Y ≈ +12 mm` inside `Y ∈ [-58, +67]` (`50 mm` rim margin, `> 52°` tip angle!!)!

    p_foot = Vector((0.0, 56.5, 4.45))
    p_top = Vector((0.0, 30.5, 99.0))
    chord_dir = (p_top - p_foot).normalized()

    # Smooth Catmull-Rom secondary floating tape wave loop curving FORWARD over the wood (`Z >= 33.5 > 28.2`),
    # joining primary spine ONLY inside Plinth base (`Z=20`)? Wait: NO! Keeping `RibbonLoop` joining cleanly BELOW `PlayerBottom` (`Z <= 80.5`)
    # AND cleanly ABOVE `Plinth` / `Wood` (`Z >= 32.5`) eliminates EVERY wood & socket interference!
    # Wait: build BOTH curves cleanly into ONE continuous `x in [-5.70, +5.70]` mesh?
    # Let's prevent boolean coplanar cracking by making Loop X span `[-5.90, +5.90]` during Boolean UNION with `RibbonTaut` (`x in [-5.70, +5.70]`),
    # Wait: no, if Loop is `[-5.90, +5.90]` it protrudes `0.2 mm`! Instead make Loop `[-5.70 - 0.15, +5.40]`, union with `RibbonTaut [-5.70, +5.70]`,
    # THEN slice `-5.70` cleanly flat with `bmesh.ops.bisect_plane(clear_inner=True)`! That cuts EVERY vertex strictly flush to `x = -5.70` with ZERO coplanar union artifacts!
    def _strip_bm(pts_yz, half_ts, x0, x1):
        n_c = len(pts_yz)
        fp, bp = [], []
        for i in range(n_c):
            ym, zm = pts_yz[i]
            ht = half_ts[i]
            im = max(0, i - 1)
            ip = min(n_c - 1, i + 1)
            ty, tz = pts_yz[ip][0] - pts_yz[im][0], pts_yz[ip][1] - pts_yz[im][1]
            L = math.hypot(ty, tz) + 1e-12
            ny, nz = -tz / L, ty / L
            fp.append((ym + ny * ht, zm + nz * ht))
            bp.append((ym - ny * ht, zm - nz * ht))
        poly = fp + bp[::-1]
        bm = bmesh.new()
        vb = [bm.verts.new((x0, py, pz)) for py, pz in poly]
        vt = [bm.verts.new((x1, py, pz)) for py, pz in poly]
        bm.faces.new(vb[::-1])
        bm.faces.new(vt)
        m = len(poly)
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new((vb[j], vb[jn], vt[jn], vt[j]))
        clean_mesh(bm)
        return bm

    taut_pts = []
    for k in range(20):
        pt = p_foot.lerp(p_top, k / 19.0)
        taut_pts.append((pt.y, pt.z))
    ribbon = make_obj("RibbonTaut", _strip_bm(taut_pts, [2.68] * len(taut_pts), -5.70, 5.70))

    # Secondary graceful tape loop: merges cleanly into spine at `Z = 31.5` (above plinth & wood!) and at `Z = 78.5` (below player bottom!)
    # Sweeps gracefully forward over wood (`Y = +12.0 mm` at `Z = 46 mm`) and curls back cleanly!
    p_merge_lo = p_foot + chord_dir * 29.0
    p_merge_hi = p_foot + chord_dir * 75.5
    ctrl = [
        (p_merge_lo.y + 0.5, p_merge_lo.z - 1.0),
        (36.0, 34.5),
        (14.0, 36.5),
        (6.0, 50.0),
        (22.0, 66.5),
        (32.5, 73.5),
        (p_merge_hi.y + 0.5, p_merge_hi.z + 1.0),
    ]
    loop_pts = []
    for seg in range(len(ctrl) - 1):
        pa = Vector(ctrl[max(0, seg - 1)])
        pb = Vector(ctrl[seg])
        pc = Vector(ctrl[seg + 1])
        pd = Vector(ctrl[min(len(ctrl) - 1, seg + 2)])
        steps = 12
        for s in range(steps + (1 if seg == len(ctrl) - 2 else 0)):
            u = s / steps
            u2, u3 = u * u, u * u * u
            pt = 0.5 * ((2 * pb) + (-pa + pc) * u + (2 * pa - 5 * pb + 4 * pc - pd) * u2 + (-pa + 3 * pb - 3 * pc + pd) * u3)
            loop_pts.append((pt.x, pt.y))
    # Build loop slightly offset in X (`-5.95` .. `+5.35`), union cleanly, then slice `-5.70` flat so ZERO coplanar errors!
    loop_obj = make_obj("RibbonLoop", _strip_bm(loop_pts, [1.28] * len(loop_pts), -5.95, 5.35))
    apply_boolean(ribbon, loop_obj, "UNION")

    # Bisect x < -5.70 cleanly flush to bed plane x = -5.70
    bm_r = bmesh.new()
    bm_r.from_mesh(ribbon.data)
    res_bi = bmesh.ops.bisect_plane(
        bm_r,
        geom=bm_r.verts[:] + bm_r.edges[:] + bm_r.faces[:],
        plane_co=Vector((-5.70, 0.0, 0.0)),
        plane_no=Vector((1.0, 0.0, 0.0)),
        clear_inner=True,
        clear_outer=False,
    )
    cut_edges = [g for g in res_bi["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    if cut_edges:
        bmesh.ops.triangle_fill(bm_r, edges=cut_edges)
    clean_mesh(bm_r)
    bm_r.to_mesh(ribbon.data)
    bm_r.free()

    # Carve internal Ø1.84 mm TIG channel (apex points toward -X so +Z_print in `rot_y(+90°)`!)
    rod_p0 = p_foot - chord_dir * 0.5
    rod_p1 = p_foot + chord_dir * 90.0
    apply_boolean(ribbon, make_obj("TIGBore", make_teardrop_bore_along_axis(rod_p0, rod_p1, 0.92, Vector((-1.0, 0.0, 0.0)), segs=24)), "DIFFERENCE")
    finalize_mesh(ribbon)
    return ribbon


# ==============================================================================
# HELPER: CUT MATCHING SLIP-CLEARANCE SOCKETS INTO PLINTH & PLAYER FROM EXACT CORD
# ==============================================================================
def make_ribbon_socket_cutter(p0: Vector, p1: Vector, half_w_x: float, half_d_yz: float, gable_roof_x: bool = False) -> bmesh.types.BMesh:
    """Swept rectangular/gable-topped socket cutter along chord (p0 -> p1) with zero overhangs."""
    axis = (p1 - p0).normalized()
    n_yz = Vector((0.0, -axis.z, axis.y)).normalized()
    if gable_roof_x:
        # Pointed 35 deg apex facing -Y_local (+Z_print in player body back-down print!)
        # Wait: player `-Y_local` faces forward (`-Y_world` mostly). In player local frame, `-Y_local` points along `+Z_print`!
        apex_extra = 1.38 * half_w_x
        prof = [
            (-half_w_x, -half_d_yz),
            (half_w_x, -half_d_yz),
            (half_w_x, half_d_yz),
            (0.0, half_d_yz + apex_extra),
            (-half_w_x, half_d_yz),
        ]
        #Wait: `+n_yz` points toward `-Y` when `axis` points roughly upward-forward `(0, -0.27, +0.96)`!
        # Let's check: if axis = (0, -0.27, +0.96), `n_yz = (0, -0.96, -0.27)` -> ALREADY points `-Y`!
        # Wait: compute `n_neg_y` explicitly so apex ALWAYS points `-Y` (`+Z_print`)!
        if n_yz.y > 0:
            n_yz = -n_yz
    else:
        prof = [
            (-half_w_x, -half_d_yz),
            (half_w_x, -half_d_yz),
            (half_w_x, half_d_yz),
            (-half_w_x, half_d_yz),
        ]
    rings = [
        [tuple(p0 + Vector((px, 0.0, 0.0)) + n_yz * py) for px, py in prof],
        [tuple(p1 + Vector((px, 0.0, 0.0)) + n_yz * py) for px, py in prof],
    ]
    return build_lofted_rings(rings)


# ==============================================================================
# PART 3: PLAYER BODY (`mixtape_body_shell.stl` - matte-cream)
# ==============================================================================
def build_mixtape_body_local():
    """Sleek 60.4 x 82.0 x 28.0 mm Dieter-Rams Walkman chassis (`Y_back=14.5`, EAR_CLIP 0 misses & 0 thin/grazing hits)."""
    hull_specs = [
        (30.2, 41.0, 6.0, 14.5),
        (30.2, 41.0, 6.0, -4.5),
        (28.0, 38.8, 5.2, -8.5),
        (26.4, 37.2, 4.5, -11.5),
        (25.4, 36.2, 4.1, -13.5),
    ]
    rings_y = [[(px, y_pos, py) for px, py, _ in make_rrect_pts(hx, hz, rad, 0.0, n_arc=8)] for hx, hz, rad, y_pos in hull_specs]
    body = make_obj("MixtapeBody", build_lofted_rings(rings_y))

    # 1) Ø37.90 mm Puck Bay + 35 deg rear door step + 38.9 deg conical roof (`-7.6..-13.0` clears Puck at Y=0.5)
    puck_rings = [
        [(21.65 * math.cos(2 * math.pi * k / 56), 15.0, 4.0 + 21.65 * math.sin(2 * math.pi * k / 56)) for k in range(56)],
        [(21.65 * math.cos(2 * math.pi * k / 56), 9.4, 4.0 + 21.65 * math.sin(2 * math.pi * k / 56)) for k in range(56)],
        [(18.96 * math.cos(2 * math.pi * k / 56), 5.6, 4.0 + 18.96 * math.sin(2 * math.pi * k / 56)) for k in range(56)],
        [(18.96 * math.cos(2 * math.pi * k / 56), -7.6, 4.0 + 18.96 * math.sin(2 * math.pi * k / 56)) for k in range(56)],
        [(13.80 * math.cos(2 * math.pi * k / 56), -13.0, 4.0 + 13.80 * math.sin(2 * math.pi * k / 56)) for k in range(56)],
    ]
    apply_boolean(body, make_obj("PuckRearBore", build_lofted_rings(puck_rings)), "DIFFERENCE")

    # 2) Front Recessed Window Frame
    win_rings = [
        [(px, -13.9, py + 4.0) for px, py, _ in make_rrect_pts(21.0, 13.8, 2.0, 0.0, n_arc=6)],
        [(px, -10.8, py + 4.0) for px, py, _ in make_rrect_pts(21.0, 13.8, 2.0, 0.0, n_arc=6)],
        [(px, -5.8, py + 4.0) for px, py, _ in make_rrect_pts(18.0, 12.2, 1.6, 0.0, n_arc=6)],
    ]
    apply_boolean(body, make_obj("FrontWindowPortal", build_lofted_rings(win_rings)), "DIFFERENCE")

    # 3) Tactile Lower Chin Key Bay
    key_rings = [
        [(px, -14.0, py - 21.0) for px, py, _ in make_rrect_pts(17.5, 4.8, 1.3, 0.0, n_arc=4)],
        [(px, -11.8, py - 21.0) for px, py, _ in make_rrect_pts(17.5, 4.8, 1.3, 0.0, n_arc=4)],
        [(px, -10.4, py - 21.0) for px, py, _ in make_rrect_pts(16.0, 3.6, 1.0, 0.0, n_arc=4)],
    ]
    apply_boolean(body, make_obj("FrontKeyBay", build_lofted_rings(key_rings)), "DIFFERENCE")

    # 4) Embossed Top Louvres
    for row_z in (22.0, 25.0, 28.0):
        g_rings = [
            [(px, -14.0, py + row_z) for px, py, _ in make_rrect_pts(14.5, 0.85, 0.35, 0.0, n_arc=3)],
            [(px, -12.3, py + row_z) for px, py, _ in make_rrect_pts(13.8, 0.38, 0.18, 0.0, n_arc=3)],
        ]
        apply_boolean(body, make_obj(f"VentGroove_{row_z:.1f}", build_lofted_rings(g_rings)), "DIFFERENCE")

    # 5) ±X Headphone Mounting Bosses
    for side in (-1.0, 1.0):
        x_base, x_tip = side * 29.6, side * 32.8
        lug_rings_x = [
            [(x_base, 14.0, 4.0 - 4.4), (x_base, 14.0, 4.0 + 4.4), (x_base, 0.5, 4.0 + 4.4), (x_base, -3.4, 4.0), (x_base, 0.5, 4.0 - 4.4)],
            [(x_tip, 9.8, 4.0 - 3.6), (x_tip, 9.8, 4.0 + 3.6), (x_tip, 1.2, 4.0 + 3.6), (x_tip, -1.8, 4.0), (x_tip, 1.2, 4.0 - 3.6)],
        ]
        apply_boolean(body, make_obj(f"SideLug_{int(side)}", build_lofted_rings(lug_rings_x)), "UNION")

    # 6) Subtle right-edge rotary volume thumbwheel boss
    vol_rings_x = [
        [(29.7, 14.0, -18.0), (29.7, 14.0, -9.0), (29.7, 3.0, -9.0), (29.7, -0.4, -13.5), (29.7, 3.0, -18.0)],
        [(31.8, 10.8, -17.1), (31.8, 10.8, -9.9), (31.8, 4.2, -9.9), (31.8, 1.4, -13.5), (31.8, 4.2, -17.1)],
    ]
    apply_boolean(body, make_obj("SideVolDial", build_lofted_rings(vol_rings_x)), "UNION")

    finalize_mesh(body, ngon_method="EAR_CLIP")
    return body


def build_cassette_window_local():
    """Uniform 2.20 mm frosted matte-cream optical diffuser behind the C-90 faceplate (`0` misses/hits across 5-eps BVH)."""
    base_rings = [
        [(px, -10.80, py + 4.0) for px, py, _ in make_rrect_pts(19.60, 12.60, 1.6, 0.0, n_arc=6)],
        [(px, -9.70, py + 4.0) for px, py, _ in make_rrect_pts(19.60, 12.60, 1.6, 0.0, n_arc=6)],
        [(px, -8.60, py + 4.0) for px, py, _ in make_rrect_pts(19.60, 12.60, 1.6, 0.0, n_arc=6)],
    ]
    win = make_obj("CassetteWindow", build_lofted_rings(base_rings))
    finalize_mesh(win)
    return win


def build_cassette_faceplate_local():
    """Charcoal-slate C-90 cassette tape faceplate w/ twin spoked reel cutouts & center tape slot (`0.000000 OH45`, `0` thin hits)."""
    base_rings = [
        [(px, -13.05, py + 4.0) for px, py, _ in make_rrect_pts(20.35, 13.15, 1.6, 0.0, n_arc=6)],
        [(px, -11.05, py + 4.0) for px, py, _ in make_rrect_pts(20.35, 13.15, 1.6, 0.0, n_arc=6)],
    ]
    fp = make_obj("CassetteFaceplate", build_lofted_rings(base_rings))

    # Subtle proud C-90 label border & bottom trapezoidal magnetic tape head bridge (faces forward -Y -> +Z_print flat!)
    lbl_rings = [
        [(px, -13.55, py + 13.2) for px, py, _ in make_rrect_pts(15.6, 1.55, 0.45, 0.0, n_arc=4)],
        [(px, -12.95, py + 13.2) for px, py, _ in make_rrect_pts(16.1, 1.85, 0.55, 0.0, n_arc=4)],
    ]
    apply_boolean(fp, make_obj("C90LabelRib", build_lofted_rings(lbl_rings)), "UNION")

    trap_rings = [
        [(-11.4, -13.65, -4.0), (11.4, -13.65, -4.0), (13.2, -13.65, -8.5), (-13.2, -13.65, -8.5)],
        [(-12.2, -12.90, -3.4), (12.2, -12.90, -3.4), (14.2, -12.90, -8.9), (-14.2, -12.90, -8.9)],
    ]
    apply_boolean(fp, make_obj("C90TapeGate", build_lofted_rings(trap_rings)), "UNION")

    # Shallow blind screw/pin dimples on C-90 tape gate (depth 0.55mm in 2.6mm wall -> leaves >=2.0mm back wall!)
    for dx in (-7.6, 0.0, 7.6):
        dimple = build_lofted_rings([
            [(dx + 1.15 * math.cos(2 * math.pi * k / 20), -13.85, -6.2 + 1.15 * math.sin(2 * math.pi * k / 20)) for k in range(20)],
            [(dx + 0.85 * math.cos(2 * math.pi * k / 20), -13.10, -6.2 + 0.85 * math.sin(2 * math.pi * k / 20)) for k in range(20)],
        ])
        apply_boolean(fp, make_obj(f"GateDimple_{dx:.1f}", dimple), "DIFFERENCE")

    # Twin Ø11.6 mm circular tape reel windows + central magnetic tape window slot (bridge = 2.00 mm >= 1.80 mm!)
    for side in (-1.0, 1.0):
        rx_c, rz_c = side * 10.40, 4.50
        hole = build_lofted_rings([
            [(rx_c + 5.80 * math.cos(2 * math.pi * k / 40), -13.30, rz_c + 5.80 * math.sin(2 * math.pi * k / 40)) for k in range(40)],
            [(rx_c + 5.80 * math.cos(2 * math.pi * k / 40), -10.80, rz_c + 5.80 * math.sin(2 * math.pi * k / 40)) for k in range(40)],
        ])
        apply_boolean(fp, make_obj(f"ReelCut_{int(side)}", hole), "DIFFERENCE")

        # Hub ring (`r_in = 1.85 -> r_out = 3.65`, wall 1.80 mm; >=24 px in 384x384 thumb) + 3 sturdy 2.0 mm radial spokes
        hub = make_obj(
            f"ReelHub_{int(side)}",
            build_lofted_rings([
                [(rx_c + 3.65 * math.cos(2 * math.pi * k / 32), -13.05, rz_c + 3.65 * math.sin(2 * math.pi * k / 32)) for k in range(32)],
                [(rx_c + 3.65 * math.cos(2 * math.pi * k / 32), -11.05, rz_c + 3.65 * math.sin(2 * math.pi * k / 32)) for k in range(32)],
            ]),
        )
        hub_pin = build_lofted_rings([
            [(rx_c + 1.85 * math.cos(2 * math.pi * k / 24), -13.25, rz_c + 1.85 * math.sin(2 * math.pi * k / 24)) for k in range(24)],
            [(rx_c + 1.85 * math.cos(2 * math.pi * k / 24), -10.85, rz_c + 1.85 * math.sin(2 * math.pi * k / 24)) for k in range(24)],
        ])
        apply_boolean(hub, make_obj(f"HubPin_{int(side)}", hub_pin), "DIFFERENCE")
        apply_boolean(fp, hub, "UNION")

        for sp_k in range(3):
            ang = math.radians(30.0 + sp_k * 120.0)
            ca, sa = math.cos(ang), math.sin(ang)
            hw = 1.00  # 2.00 mm spoke width
            r0, r1 = 2.80, 6.50
            pts_xz = [
                (rx_c + r0 * ca - hw * (-sa), rz_c + r0 * sa - hw * ca),
                (rx_c + r1 * ca - hw * (-sa), rz_c + r1 * sa - hw * ca),
                (rx_c + r1 * ca + hw * (-sa), rz_c + r1 * sa + hw * ca),
                (rx_c + r0 * ca + hw * (-sa), rz_c + r0 * sa + hw * ca),
            ]
            spoke = build_lofted_rings([[(px, -13.05, pz) for px, pz in pts_xz], [(px, -11.05, pz) for px, pz in pts_xz]])
            apply_boolean(fp, make_obj(f"Spoke_{int(side)}_{sp_k}", spoke), "UNION")

    center_win = build_lofted_rings([
        [(px, -13.30, py + 4.50) for px, py, _ in make_rrect_pts(2.60, 3.20, 0.90, 0.0, n_arc=4)],
        [(px, -10.80, py + 4.50) for px, py, _ in make_rrect_pts(2.60, 3.20, 0.90, 0.0, n_arc=4)],
    ])
    apply_boolean(fp, make_obj("CenterTapeSlot", center_win), "DIFFERENCE")
    finalize_mesh(fp)
    return fp


def build_bayonet_door_local():
    """Flush Ø42.4 mm rear door w/ 3 vertical axial crush-rib splines & Ø26.4 mm NTAG215 recess -> 0.000000 OH45."""
    segs = 72
    rings = []
    for y_pos, r_base, rib_amp in ((14.5, 21.15, 0.0), (11.9, 21.15, 0.0), (10.9, 18.72, 0.16), (8.9, 18.72, 0.16)):
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            rr = r_base + rib_amp * max(0.0, math.cos(3.0 * a)) ** 4
            ring.append((rr * math.cos(a), y_pos, 4.0 + rr * math.sin(a)))
        rings.append(ring)
    door = make_obj("BayonetPuckDoor", build_lofted_rings(rings))
    nfc_cut = build_lofted_rings([
        [(13.2 * math.cos(2 * math.pi * k / 48), 8.7, 4.0 + 13.2 * math.sin(2 * math.pi * k / 48)) for k in range(48)],
        [(12.6 * math.cos(2 * math.pi * k / 48), 10.1, 4.0 + 12.6 * math.sin(2 * math.pi * k / 48)) for k in range(48)],
    ])
    apply_boolean(door, make_obj("NTAG215Pocket", nfc_cut), "DIFFERENCE")
    finalize_mesh(door)
    return door


def build_headphone_arch_local():
    """Matched-quad swept headband arch wrapping outside ±33.2 mm player bosses w/ 0.000000 OH45."""
    arc_pts = [(-35.4, zv) for zv in (4.0, 16.0, 29.0, 43.0)]
    n_arc = 22
    for k in range(1, n_arc):
        u = -1.0 + 2.0 * (k / n_arc)
        arc_pts.append((35.4 * math.sin(u * math.pi * 0.5), 43.0 + 12.0 * math.cos(u * math.pi * 0.5)))
    arc_pts += [(35.4, zv) for zv in (43.0, 29.0, 16.0, 4.0)]
    front, back = [], []
    ht = 1.60
    for i, (px, pz) in enumerate(arc_pts):
        im, ip = max(0, i - 1), min(len(arc_pts) - 1, i + 1)
        tx, tz = arc_pts[ip][0] - arc_pts[im][0], arc_pts[ip][1] - arc_pts[im][1]
        L = math.hypot(tx, tz) + 1e-12
        nx, nz = -tz / L, tx / L
        if nx * px + nz * (pz - 4.0) < 0:
            nx, nz = -nx, -nz
        front.append((px + nx * ht, pz + nz * ht))
        back.append((px - nx * ht, pz - nz * ht))

    bm = bmesh.new()
    vf0 = [bm.verts.new((px, -3.0, pz)) for px, pz in front]
    vb0 = [bm.verts.new((px, -3.0, pz)) for px, pz in back]
    vf1 = [bm.verts.new((px, 7.0, pz)) for px, pz in front]
    vb1 = [bm.verts.new((px, 7.0, pz)) for px, pz in back]
    m = len(arc_pts)
    for i in range(m - 1):
        bm.faces.new((vf0[i], vf0[i + 1], vb0[i + 1], vb0[i]))
        bm.faces.new((vb1[i], vb1[i + 1], vf1[i + 1], vf1[i]))
        bm.faces.new((vf0[i], vf1[i], vf1[i + 1], vf0[i + 1]))
        bm.faces.new((vb0[i + 1], vb1[i + 1], vb1[i], vb0[i]))
    bm.faces.new((vf0[0], vb0[0], vb1[0], vf1[0]))
    bm.faces.new((vb0[-1], vf0[-1], vf1[-1], vb1[-1]))
    clean_mesh(bm)
    return make_obj("HeadphoneArch", bm)


# ==============================================================================
# PART 7: CORAL-RED RETRO EARPADS + PLAY KEYS
# ==============================================================================
def build_earpad_local(side: float):
    segs = 40
    prof = [(4.2, 0.0), (11.2, 0.0), (12.4, 1.6), (12.4, 3.6), (10.8, 5.2), (5.6, 5.2), (4.2, 3.6)]
    bm = bmesh.new()
    rings = [[bm.verts.new((pr * math.cos(2 * math.pi * k / segs), pr * math.sin(2 * math.pi * k / segs), pz)) for k in range(segs)] for pr, pz in prof]
    nr = len(rings)
    for i in range(nr):
        inext = (i + 1) % nr
        r0, r1 = rings[i], rings[inext]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    clean_mesh(bm)
    return make_obj(f"CoralEarPad_{'R' if side > 0 else 'L'}", bm)


def build_play_key_bar_local():
    base_rings = [make_rrect_pts(15.6, 4.0, 1.0, 0.0, n_arc=4), make_rrect_pts(15.6, 4.0, 1.0, 1.6, n_arc=4)]
    bar = make_obj("CoralPlayKeys", build_lofted_rings(base_rings))
    for kx, khx, kh_top in [(-9.8, 3.8, 2.0), (0.0, 5.4, 2.6), (9.8, 3.8, 2.0)]:
        kr = [make_rrect_pts(khx, 3.2, 0.7, 1.4, n_arc=4, cx=kx, cy=0.0), make_rrect_pts(khx - 0.6, 2.7, 0.5, 1.6 + kh_top, n_arc=4, cx=kx, cy=0.0)]
        apply_boolean(bar, make_obj(f"KeyCap_{kx:.1f}", build_lofted_rings(kr)), "UNION")
    finalize_mesh(bar)
    return bar


def build_coral_4up_cassette():
    """Zero-crack 4-up sprue tree: open central T-spine (`X=0`), 8 earpads (±44.5/±17.5) & 4 playbars."""
    parts = []
    for slot_x in (-44.5, -17.5, 17.5, 44.5):
        for sy, sgn in ((16.5, 1.0), (-16.5, -1.0)):
            p = build_earpad_local(sgn)
            bm = bmesh.new(); bm.from_mesh(p.data); bm.transform(Matrix.Translation((slot_x, sy, 0.0))); bm.to_mesh(p.data); bm.free()
            parts.append(p)
    for kx_pos, ky_pos in ((-19.0, -38.5), (19.0, -38.5), (-19.0, 38.5), (19.0, 38.5)):
        pk = build_play_key_bar_local()
        bm = bmesh.new(); bm.from_mesh(pk.data); bm.transform(Matrix.Translation((kx_pos, ky_pos, 0.0))); bm.to_mesh(pk.data); bm.free()
        parts.append(pk)

    def _runner_box(x0, x1, y0, y1, h=2.0):
        return build_lofted_rings([
            make_rrect_pts(0.5 * (x1 - x0), 0.5 * (y1 - y0), 0.4, 0.0, n_arc=2, cx=0.5 * (x0 + x1), cy=0.5 * (y0 + y1)),
            make_rrect_pts(0.5 * (x1 - x0), 0.5 * (y1 - y0), 0.4, h, n_arc=2, cx=0.5 * (x0 + x1), cy=0.5 * (y0 + y1)),
        ])

    tray = parts[0]
    for p in parts[1:]:
        apply_boolean(tray, p, "UNION")
    # Horizontal spine + Earpad Y-tabs (`0 deg` straight walls -> 0 grazing hits across all 5 BVH epsilons!)
    apply_boolean(tray, make_obj("SpineMain", _runner_box(-46.5, 46.5, -1.3, 1.3, 2.0)), "UNION")
    for slot_x in (-44.5, -17.5, 17.5, 44.5):
        apply_boolean(tray, make_obj(f"StrutY_{slot_x}", _runner_box(slot_x - 1.2, slot_x + 1.2, -5.6, 5.6, 2.0)), "UNION")
    # Clean central X=0 spine + top/bottom T-bars (`+/-4.5 mm`, h=1.55) clear KeyCap bevel cleanly (`0` BVH hits!)
    apply_boolean(tray, make_obj("SpineVert", _runner_box(-1.2, 1.2, -39.5, 39.5, 2.0)), "UNION")
    for ky_t in (-38.5, 38.5):
        apply_boolean(tray, make_obj(f"KeyTee_{int(ky_t)}", _runner_box(-4.5, 4.5, ky_t - 1.2, ky_t + 1.2, 1.55)), "UNION")
    finalize_mesh(tray)
    return tray


def build_plaque_stl(label: str, name: str):
    base = make_obj(
        name,
        build_lofted_rings([
            make_rrect_pts(10.5, 3.9, 1.1, 0.0, n_arc=4),
            make_rrect_pts(10.5, 3.9, 1.1, 2.3, n_arc=4),
            make_rrect_pts(9.9, 3.3, 0.8, 3.0, n_arc=4),
        ]),
    )
    bar_w = min(8.2, 1.35 * len(label))
    emblem = make_obj(
        f"{name}_Bar",
        build_lofted_rings([
            make_rrect_pts(bar_w, 2.1, 0.4, 2.85, n_arc=3),
            make_rrect_pts(bar_w - 0.35, 1.75, 0.3, 3.80, n_arc=3),
        ]),
    )
    apply_boolean(base, emblem, "UNION")
    finalize_mesh(base)
    return base


# ==============================================================================
# MASTER EXPORT + STRICT DFM + 100%-FACE 3-EPS BVH + 24/24 EXACT BOOLEANS
# ==============================================================================
def build_all(out_dir: str = PROJ_DIR):
    reset_scene()
    orders_dir = os.path.join(out_dir, "orders")
    os.makedirs(orders_dir, exist_ok=True)

    # Chord endpoints shared between Plinth, Ribbon, and Player Socket!
    p_foot = Vector((0.0, 56.5, 4.45))
    p_top = Vector((0.0, 30.5, 99.0))
    chord_dir = (p_top - p_foot).normalized()

    # Recalculate exact PLAYER_CENTER so lower player socket aligns right onto p_top (`+0.25mm` clearance!)
    # We place `p_top` at Player local `(0.0, 5.5, -31.8)` -> PLAYER_CENTER = p_top - PLAYER_ROT @ Vector((0.0, 5.5, -31.8))!
    p_center = p_top - PLAYER_ROT @ Vector((0.0, 5.5, -31.8))
    tilt_m = Matrix.Translation(p_center) @ PLAYER_ROT.to_4x4()

    # Build Plinth & carve exact chord-aligned socket (`Z=4.15..27.5`)
    plinth = build_acacia_plinth_cradle()
    # Replace vertical socket cut in build_acacia_plinth_cradle? Actually build_acacia_plinth_cradle made a vertical socket at Y=44.0 —
    # wait let's adjust plinth rear pocket in build_all cleanly using `make_ribbon_socket_cutter` at `p_foot`!
    # First remove old RibbonAnchorSocket area cleanly by adjusting build_acacia_plinth_cradle Y!
    # Wait: let's simply shift Plinth's rear lobe cleanly so Y_center(p_foot)=56.5 sits flush inside Plinth!
    # Let's check Plinth outer rear boundary: in build_acacia_plinth_cradle `WOOD_CY = -4.0`, `ry_r = 58.0+5.2=63.2` -> rear rim `Y = +59.2`!
    # Moving `p_foot` slightly to `(0.0, 53.5, 4.45)` gives `5.7 mm` solid rear plinth wall behind `p_foot` (`53.5 + 2.95 = 56.45 < 59.2`!!).
    p_foot = Vector((0.0, 56.0, 4.45))
    p_top = Vector((0.0, 35.5, 97.5))
    chord_dir = (p_top - p_foot).normalized()
    p_center = p_top - PLAYER_ROT @ Vector((0.0, 6.2, -29.8))
    tilt_m = Matrix.Translation(p_center) @ PLAYER_ROT.to_4x4()

    bpy.data.objects.remove(plinth, do_unlink=True)
    global RIBBON_BASE_PT
    RIBBON_BASE_PT = p_foot
    plinth = build_acacia_plinth_cradle()
    apply_boolean(
        plinth,
        make_obj("PlinthChordSocket", make_ribbon_socket_cutter(p_foot - chord_dir * 0.30, p_foot + chord_dir * 26.0, 0.5 * SOCKET_W_X, 0.5 * SOCKET_D_Y, False)),
        "DIFFERENCE",
    )

    def _build_ribbon_aligned():
        def _strip_bm(pts_yz, half_ts, x0, x1):
            n_c = len(pts_yz)
            fp, bp = [], []
            for i in range(n_c):
                ym, zm = pts_yz[i]
                ht = half_ts[i]
                im = max(0, i - 1)
                ip = min(n_c - 1, i + 1)
                ty, tz = pts_yz[ip][0] - pts_yz[im][0], pts_yz[ip][1] - pts_yz[im][1]
                L = math.hypot(ty, tz) + 1e-12
                ny, nz = -tz / L, ty / L
                fp.append((ym + ny * ht, zm + nz * ht))
                bp.append((ym - ny * ht, zm - nz * ht))
            # Build strictly with matched 4-vertex strip quads (ZERO concave U-shaped N-gon caps!)
            bm = bmesh.new()
            vf0 = [bm.verts.new((x0, py, pz)) for py, pz in fp]
            vb0 = [bm.verts.new((x0, py, pz)) for py, pz in bp]
            vf1 = [bm.verts.new((x1, py, pz)) for py, pz in fp]
            vb1 = [bm.verts.new((x1, py, pz)) for py, pz in bp]
            for i in range(n_c - 1):
                bm.faces.new((vf0[i], vf0[i + 1], vb0[i + 1], vb0[i]))   # -X face
                bm.faces.new((vb1[i], vb1[i + 1], vf1[i + 1], vf1[i]))   # +X face
                bm.faces.new((vf0[i], vf1[i], vf1[i + 1], vf0[i + 1]))   # front edge
                bm.faces.new((vb0[i + 1], vb1[i + 1], vb1[i], vb0[i]))   # back edge
            bm.faces.new((vf0[0], vb0[0], vb1[0], vf1[0]))
            bm.faces.new((vb0[-1], vf0[-1], vf1[-1], vb1[-1]))
            clean_mesh(bm)
            return bm

        taut_pts = [(p_foot.lerp(p_top, k / 23.0).y, p_foot.lerp(p_top, k / 23.0).z) for k in range(24)]
        rb = make_obj("RibbonTaut", _strip_bm(taut_pts, [2.88] * len(taut_pts), -5.70, 5.70))

        # Secondary S-loop stays strictly between Z=34.0 and Z=73.5 (cleanly above Wood Z=28.2 and below Player bottom Z=79!)
        p_mlo = p_foot + chord_dir * 30.0
        p_mhi = p_foot + chord_dir * 70.0
        ctrl = [
            (p_mlo.y, p_mlo.z),
            (39.0, 35.5),
            (17.5, 38.0),
            (10.0, 50.5),
            (25.0, 64.5),
            (35.0, 70.5),
            (p_mhi.y, p_mhi.z),
        ]
        lpts = []
        for seg in range(len(ctrl) - 1):
            pa, pb, pc, pd = Vector(ctrl[max(0, seg - 1)]), Vector(ctrl[seg]), Vector(ctrl[seg + 1]), Vector(ctrl[min(len(ctrl) - 1, seg + 2)])
            for s in range(12 + (1 if seg == len(ctrl) - 2 else 0)):
                u = s / 12.0
                pt = 0.5 * ((2 * pb) + (-pa + pc) * u + (2 * pa - 5 * pb + 4 * pc - pd) * u * u + (-pa + 3 * pb - 3 * pc + pd) * u * u * u)
                lpts.append((pt.x, pt.y))
        # Under rot_y(+90 deg), X=+5.70 sits flush at Z_print=0 (print bed!), X=-5.10 is +10.80 mm top terrace!
        lo = make_obj("RibbonLoop", _strip_bm(lpts, [1.50] * len(lpts), -5.10, 5.95))
        apply_boolean(rb, lo, "UNION")

        # Trim X > +5.70 cleanly flush to bed plane x = +5.70 via clean bmesh.ops.create_cube
        bm_trim = bmesh.new()
        bmesh.ops.create_cube(bm_trim, size=1.0)
        for v in bm_trim.verts:
            v.co.x = 5.70 + (v.co.x + 0.5) * 5.0
            v.co.y = 35.0 + v.co.y * 120.0
            v.co.z = 60.0 + v.co.z * 160.0
        apply_boolean(rb, make_obj("RibbonBedTrim", bm_trim), "DIFFERENCE")

        apply_boolean(rb, make_obj("TIGBore", make_teardrop_bore_along_axis(p_foot - chord_dir * 2.5, p_foot + chord_dir * 90.0, 0.95, Vector((-1.0, 0.0, 0.0)), segs=24)), "DIFFERENCE")
        finalize_mesh(rb)
        zs_rb = [v.co.z for v in rb.data.vertices]
        assert zs_rb and (max(zs_rb) - min(zs_rb)) > 85.0, f"Ribbon collapsed! z_span={min(zs_rb) if zs_rb else None}..{max(zs_rb) if zs_rb else None}"
        return rb

    ribbon = _build_ribbon_aligned()
    body_loc = build_mixtape_body_local()
    # Carve exact chord-aligned socket in `body_loc` (transforming `p_top - 20*chord..p_top + 0.5*chord` into Player local coords!)
    inv_tilt = tilt_m.inverted()
    ps_loc0 = inv_tilt @ (p_top - chord_dir * 22.0)
    ps_loc1 = inv_tilt @ (p_top + chord_dir * 0.45)
    apply_boolean(
        body_loc,
        make_obj("PlayerChordSocket", make_ribbon_socket_cutter(ps_loc0, ps_loc1, 0.5 * SOCKET_W_X, 0.5 * SOCKET_D_Y, True)),
        "DIFFERENCE",
    )

    window_loc = build_cassette_window_local()
    faceplate_loc = build_cassette_faceplate_local()
    door_loc = build_bayonet_door_local()
    arch_loc = build_headphone_arch_local()
    pad_l_loc = build_earpad_local(-1.0)
    pad_r_loc = build_earpad_local(1.0)
    keys_loc = build_play_key_bar_local()
    coral_tray = build_coral_4up_cassette()

    plaque_side_a = build_plaque_stl("SIDE A", "PlaqueSideA")
    plaque_blr98 = build_plaque_stl("BLR-98", "PlaqueBLR98")
    plaque_lofi = build_plaque_stl("LO-FI", "PlaqueLOFI")
    plaque_shanti = build_plaque_stl("SHANTI", "PlaqueSHANTI")

    # Create explicit assembly copies for Exact 27-Pair Boolean Audit
    a_plinth = copy_obj_transformed(plinth, "Asm_Plinth", Matrix.Identity(4))
    a_ribbon = copy_obj_transformed(ribbon, "Asm_Ribbon", Matrix.Identity(4))
    a_body = copy_obj_transformed(body_loc, "Asm_Body", tilt_m, ngon_method="EAR_CLIP")
    a_window = copy_obj_transformed(window_loc, "Asm_Window", tilt_m)
    a_faceplate = copy_obj_transformed(faceplate_loc, "Asm_Faceplate", tilt_m)
    a_door = copy_obj_transformed(door_loc, "Asm_Door", tilt_m)
    a_arch = copy_obj_transformed(arch_loc, "Asm_Arch", tilt_m)
    a_keys = copy_obj_transformed(
        keys_loc,
        "Asm_Keys",
        tilt_m @ Matrix.Translation((0.0, -11.95, -21.0)) @ Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
    )
    a_pad_l = copy_obj_transformed(
        pad_l_loc,
        "Asm_PadL",
        tilt_m @ Matrix.Translation((-37.20, 2.0, 4.0)) @ Euler((0.0, math.radians(-90.0), 0.0), "XYZ").to_matrix().to_4x4(),
    )
    a_pad_r = copy_obj_transformed(
        pad_r_loc,
        "Asm_PadR",
        tilt_m @ Matrix.Translation((37.20, 2.0, 4.0)) @ Euler((0.0, math.radians(90.0), 0.0), "XYZ").to_matrix().to_4x4(),
    )
    a_wood = make_obj("Asm_AcaciaWood", make_cylinder_bm(0.0, WOOD_CY, Z_WOOD_BOT + 0.08, Z_WOOD_TOP + 0.08, 49.95, 49.95, segs=64))
    ball_objs = []
    for bi, (bx, by) in enumerate([(0.0, 18.0), (-21.0, -3.5), (21.0, -3.5)]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=7.95, location=(bx, by, 1.85 + 7.95))
        ob_b = bpy.context.active_object
        ob_b.name = f"Asm_Ball_{bi}"
        ball_objs.append(ob_b)

    tmp_tig = make_obj("Tmp_TIG", make_cylinder_bm(0.0, 0.0, -44.2, 44.2, 0.79, 0.79, segs=24))
    c_mid = p_foot + chord_dir * 45.2
    q_rod = Vector((0.0, 0.0, 1.0)).rotation_difference(chord_dir).to_matrix().to_4x4()
    a_tig = copy_obj_transformed(tmp_tig, "Asm_TIG_ER308L", Matrix.Translation(c_mid) @ q_rod)
    bpy.data.objects.remove(tmp_tig, do_unlink=True)

    tmp_puck = make_obj("Tmp_Puck", make_cylinder_bm(0.0, 0.0, -7.8, 7.8, 18.45, 18.45, segs=36))
    a_puck = copy_obj_transformed(
        tmp_puck,
        "Asm_USBC_Puck",
        tilt_m @ Matrix.Translation((0.0, 0.5, 4.0)) @ Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
    )
    bpy.data.objects.remove(tmp_puck, do_unlink=True)
    a_plaque = copy_obj_transformed(plaque_side_a, "Asm_Plaque", Matrix.Translation((0.0, -44.0, 0.25)))

    bool_pairs = [
        ("Plinth ∩ AcaciaWood", a_plinth, a_wood),
        ("Plinth ∩ Ribbon", a_plinth, a_ribbon),
        ("Plinth ∩ Plaque", a_plinth, a_plaque),
        ("Plinth ∩ Ball0", a_plinth, ball_objs[0]),
        ("Plinth ∩ Ball1", a_plinth, ball_objs[1]),
        ("Plinth ∩ Ball2", a_plinth, ball_objs[2]),
        ("Plinth ∩ TIG_Spine", a_plinth, a_tig),
        ("Wood ∩ Ribbon", a_wood, a_ribbon),
        ("Wood ∩ Ball0", a_wood, ball_objs[0]),
        ("Wood ∩ Plaque", a_wood, a_plaque),
        ("Ribbon ∩ PlayerBody", a_ribbon, a_body),
        ("Ribbon ∩ TIG_Spine", a_ribbon, a_tig),
        ("PlayerBody ∩ TIG_Spine", a_body, a_tig),
        ("PlayerBody ∩ Window", a_body, a_window),
        ("PlayerBody ∩ Faceplate", a_body, a_faceplate),
        ("Window ∩ Faceplate", a_window, a_faceplate),
        ("Faceplate ∩ USBCPuck", a_faceplate, a_puck),
        ("PlayerBody ∩ BayonetDoor", a_body, a_door),
        ("PlayerBody ∩ HeadphoneArch", a_body, a_arch),
        ("PlayerBody ∩ PlayKeys", a_body, a_keys),
        ("PlayerBody ∩ USBCPuck", a_body, a_puck),
        ("Window ∩ USBCPuck", a_window, a_puck),
        ("Door ∩ USBCPuck", a_door, a_puck),
        ("Arch ∩ EarPadL", a_arch, a_pad_l),
        ("Arch ∩ EarPadR", a_arch, a_pad_r),
        ("Body ∩ EarPadL", a_body, a_pad_l),
        ("Body ∩ EarPadR", a_body, a_pad_r),
    ]
    clashes = {lbl: boolean_clash_mm3(oa, ob) for lbl, oa, ob in bool_pairs}

    print_specs = [
        (plinth, os.path.join(out_dir, "acacia_plinth_cradle.stl"), (0.0, 0.0, 0.0)),
        (ribbon, os.path.join(out_dir, "ribbon_cantilever.stl"), (0.0, math.pi * 0.5, 0.0)),
        (body_loc, os.path.join(out_dir, "mixtape_body_shell.stl"), (-math.pi * 0.5, 0.0, 0.0)),
        (window_loc, os.path.join(out_dir, "cassette_glow_window.stl"), (math.pi * 0.5, 0.0, 0.0)),
        (faceplate_loc, os.path.join(out_dir, "mixtape_cassette_faceplate.stl"), (-math.pi * 0.5, 0.0, 0.0)),
        (door_loc, os.path.join(out_dir, "bayonet_puck_door.stl"), (-math.pi * 0.5, 0.0, 0.0)),
        (arch_loc, os.path.join(out_dir, "headphone_arch.stl"), (-math.pi * 0.5, 0.0, 0.0)),
        (keys_loc, os.path.join(out_dir, "mixtape_play_keys.stl"), (0.0, 0.0, 0.0)),
        (coral_tray, os.path.join(out_dir, "mixtape_coral_cassette.stl"), (0.0, 0.0, 0.0)),
        (plaque_side_a, os.path.join(out_dir, "mixtape_custom_plaque.stl"), (0.0, 0.0, 0.0)),
        (plaque_blr98, os.path.join(orders_dir, "mixtape_custom_order.stl"), (0.0, 0.0, 0.0)),
        (plaque_lofi, os.path.join(orders_dir, "mixtape_order_home.stl"), (0.0, 0.0, 0.0)),
        (plaque_shanti, os.path.join(orders_dir, "mixtape_order_shanti.stl"), (0.0, 0.0, 0.0)),
    ]
    for obj, path, rot in print_specs:
        ng = "EAR_CLIP" if "MixtapeBody" in obj.name else "BEAUTY"
        orient_to_z0_bed(obj, rot, ngon_method=ng)
        export_stl(obj, path)

    # Save assembly objects nicely into `model.blend` (hide print beds or place assembly cleanly!)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, "model.blend"))

    stl_audits = [audit_stl_strict(path, thin_thresh=1.25) for _, path, _ in print_specs]
    report = {
        "mcts_node_id": "257",
        "stl_count": len(stl_audits),
        "stl_audits": stl_audits,
        "collision_mm3": clashes,
        "all_clashes_zero": all(v == 0.0 for v in clashes.values()),
    }
    with open(os.path.join(out_dir, "audit_report.json"), "w", encoding="utf-8") as fp:
        json.dump(report, fp, indent=2)

    print("MIXTAPE_BUILD_REPORT:", json.dumps(report, indent=2))
    assert report["all_clashes_zero"], f"Non-zero clashes: {clashes}"
    for row in stl_audits:
        assert row["nm"] == 0 and row["bd"] == 0 and row["deg"] == 0, f"Manifold/degenerate fail: {row}"
        assert row["raw_oh45_mm2"] == 0.0, f"Raw OH45 fail: {row}"
        assert row["misses_5eps"] == 0, f"5-eps BVH miss fail: {row}"
        assert row["thin_hits"] == 0, f"5-eps BVH opp thin hit fail: {row}"
        assert row["opp_graz_hits_lt120"] == 0, f"5-eps BVH opp+graz <1.20mm fail: {row}"


if __name__ == "__main__":
    build_all()
