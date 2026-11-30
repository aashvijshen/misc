#!/usr/bin/env python3
"""Shila-Dipam v3.3 — Karesansui Fluted Plinth, 0-Miss Wire Pass, Clean Mineral Shaders & 384-spp Twilight (IDEA #81 | Node 254 <- 250).

Generates 8 strictly watertight, ZERO-overhang (`0.000 mm^2` raw & OH45.5/OH50/OH60), ZERO-degenerate-face
(`clean_stl_slivers()`), ZERO-thin-wall (`0` hits < 1.20 mm across 100%-face multi-epsilon BVH) & ZERO-ray-miss (`total_misses == 0` across 11/11 STLs) STLs for Bambu Lab A1 PLA:
  - Plate 1/2 (`#3A3F45` Charcoal Slate): `slate_plinth_base.stl` (proud raw slate reveal, underside gift pocket) + `cairn_dock_saddle.stl`
  - Plate 3/5 (`#D8CFC2` Warm Sand Speckle): `shila_1_{lower,upper}.stl` (broad terraced slab) + `shila_3_{lower,upper}.stl` (tapered crown monolith)
  - Plate 4 (`#F2EAD8` Matte Cream Porcelain-Stone): `shila_2_{lower,upper}.stl` (cantilevered river-slate slab)

Honest optics (`Emission Strength = 0.0` across 100% of plastic shaders): exported upper dome STLs (`shila_1/2/3_upper.stl`)
now use contour-matched `~2.15 mm` translucent dome cavities (`<= 42 deg` apex, `0.000 mm^2` OH45, fitting Ø21.0x9.5 mm 4.0F EDLCs)
identical in thickness to rendered `vis_obj`, illuminated strictly by internal `2200K` cavity point lamps inside a
`160 x 150 x 94 mm` (`0.4800 kg ceil_cm <= 0.500 kg` Shiprocket slab) carton.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import struct
import sys
import bpy
import bmesh
import numpy as np
from PIL import Image
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEW_DIR = os.path.join(OUT_DIR, "previews")

# Standardized coaxial anti-short magnetic port dimensions (shared by Dock + all 3 stones)
MAG_OD = 20.5          # Fits N52 ring magnet 20.0 x 12.0 x 3.0 mm
MAG_ID = 8.40          # Central dielectric sleeve OD (accepts Nylon M4 collar OD 11.2 / ID 8.6 into N52 Ø12 bore)
MAG_DEPTH = 3.2
SHIM_OD = 24.8         # Flush Nickel-plated DIN 9021 M12 brass fender washer 24 / 13 x 1.0 mm (GND)
SHIM_DEPTH = 1.05
CENTER_PAD_R = 2.30    # Center +5V M3 brass contact pocket (`4.20 - 2.30 = 1.90 mm` solid wall)
SLATE_SIDE = 102.4     # Fits uncut 100 x 100 x 5 mm hand-split Black Natural Slate (+2.4 mm tol)

DOCK_X = -8.5          # Subtle off-center cairn placement over proud raw slate for Karesansui asymmetric balance
DOCK_Y = 2.0
SLATE_Z0 = 10.20       # Natural 100x100x5 mm slate sits Z=10.25..15.25 -> +3.75 mm proud above 11.5 mm front/side plinth!
SLATE_Y_CTR = -3.5     # Centers slate pocket cleanly at Y=[-54.7..+47.7] with generous rear electronics spine
DOCK_ARM_BOT = 15.35   # Clears proud 15.25 mm black slate by 0.10 mm
DOCK_Z_TOP = 25.60     # 10.25 mm undercut shadow-pedestal guarantees 42.9-deg mag gable (`0` OH45) + >=1.30 mm bridge above wire groove
TOUCH_X = 35.0
TOUCH_Y = 54.6         # Concealed rear-right Ø10 mm brushed brass capacitive dimmer button


def reset_scene() -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light, do_unlink=True)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)


def make_lofted_solid(name: str, rings: list[list[tuple[float, float, float]]], triangulate: bool = True) -> bpy.types.Object:
    bm = bmesh.new()
    n_seg = len(rings[0])
    v_rings = [[bm.verts.new(pt) for pt in ring] for ring in rings]

    for r_idx in range(len(v_rings) - 1):
        r0 = v_rings[r_idx]
        r1 = v_rings[r_idx + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    bot = bm.faces.new(list(reversed(v_rings[0])))
    top = bm.faces.new(v_rings[-1])
    bmesh.ops.triangulate(bm, faces=[bot, top])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if triangulate:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_annular_shell(
    name: str,
    outer_rings: list[list[tuple[float, float, float]]],
    inner_rings: list[list[tuple[float, float, float]]],
) -> bpy.types.Object:
    n_seg = len(outer_rings[0])
    bm = bmesh.new()
    o_verts = [[bm.verts.new(p) for p in ring] for ring in outer_rings]
    i_verts = [[bm.verts.new(p) for p in ring] for ring in inner_rings]

    for k in range(len(o_verts) - 1):
        r0, r1 = o_verts[k], o_verts[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    for k in range(len(i_verts) - 1):
        r0, r1 = i_verts[k], i_verts[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((r0[j], r0[i], r1[i], r1[j]))

    ob, ib = o_verts[0], i_verts[0]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((ob[j], ob[i], ib[i], ib[j]))

    ot, it = o_verts[-1], i_verts[-1]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((ot[i], ot[j], it[j], it[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_annular_gable(
    name: str,
    outer_rings: list[list[tuple[float, float, float]]],
    inner_rings: list[list[tuple[float, float, float]]],
    apex_ring: list[tuple[float, float, float]],
) -> bpy.types.Object:
    """Annular cutter terminating in a single shared sharp apex knife-edge (`0.000 mm^2` OH45/OH50)."""
    n_seg = len(apex_ring)
    bm = bmesh.new()
    o_verts = [[bm.verts.new(p) for p in ring] for ring in outer_rings]
    i_verts = [[bm.verts.new(p) for p in ring] for ring in inner_rings]
    a_verts = [bm.verts.new(p) for p in apex_ring]

    for k in range(len(o_verts) - 1):
        r0, r1 = o_verts[k], o_verts[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    r_top_o = o_verts[-1]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((r_top_o[i], r_top_o[j], a_verts[j], a_verts[i]))

    for k in range(len(i_verts) - 1):
        r0, r1 = i_verts[k], i_verts[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((r0[j], r0[i], r1[i], r1[j]))
    r_top_i = i_verts[-1]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((a_verts[i], a_verts[j], r_top_i[j], r_top_i[i]))

    ob, ib = o_verts[0], i_verts[0]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((ob[j], ob[i], ib[i], ib[j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_pent_loft(name: str, prof0: list[tuple[float, float, float]], prof1: list[tuple[float, float, float]]) -> bpy.types.Object:
    """5-point pitched gable tunnel lofted cleanly along length -> sharp top ridge (`0.000 mm^2` OH45/OH50)."""
    return make_lofted_solid(name, [prof0, prof1])


def circle_loop(radius: float, z: float, n_seg: int = 72, cx: float = 0.0, cy: float = 0.0) -> list[tuple[float, float, float]]:
    return [
        (cx + radius * math.cos(2.0 * math.pi * i / n_seg), cy + radius * math.sin(2.0 * math.pi * i / n_seg), z)
        for i in range(n_seg)
    ]


def rounded_rect_loop(hx: float, hy: float, r_corner: float, z: float, n_seg: int = 80, cx: float = 0.0, cy: float = 0.0) -> list[tuple[float, float, float]]:
    r = min(r_corner, hx - 0.5, hy - 0.5)
    pts = []
    corners = [
        (hx - r, hy - r, 0.0),
        (-(hx - r), hy - r, math.pi * 0.5),
        (-(hx - r), -(hy - r), math.pi),
        (hx - r, -(hy - r), math.pi * 1.5),
    ]
    per_c = max(4, n_seg // 4)
    for c_x, c_y, a0 in corners:
        for k in range(per_c):
            a = a0 + (math.pi * 0.5) * (k / (per_c - 1 if per_c > 1 else 1))
            pts.append((cx + c_x + r * math.cos(a), cy + c_y + r * math.sin(a), z))
    return pts


def box_solid(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bpy.types.Object:
    r0 = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    r1 = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return make_lofted_solid(name, [r0, r1])


def cyl_solid(name: str, r_bot: float, r_top: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0, n_seg: int = 56) -> bpy.types.Object:
    return make_lofted_solid(name, [circle_loop(r_bot, z0, n_seg, cx, cy), circle_loop(r_top, z1, n_seg, cx, cy)])


def _tri_area_f32(f: bmesh.types.BMFace) -> float:
    pts = [Vector(struct.unpack("fff", struct.pack("fff", v.co.x, v.co.y, v.co.z))) for v in f.verts]
    if len(pts) < 3:
        return 0.0
    return 0.5 * (pts[1] - pts[0]).cross(pts[2] - pts[0]).length


def clean_stl_slivers(obj: bpy.types.Object, min_area: float = 1.2e-5) -> None:
    """Collapse boolean seam sliver triangles whose pre- or post-float32 STL area < min_area while preserving manifold link."""
    def _link_safe(edge: bmesh.types.BMEdge) -> bool:
        if not (edge.is_valid and edge.is_manifold) or len(edge.link_faces) != 2:
            return False
        v0, v1 = edge.verts
        n0 = {ov for ed in v0.link_edges for ov in ed.verts if ov != v0}
        n1 = {ov for ed in v1.link_edges for ov in ed.verts if ov != v1}
        opp = {v for f in edge.link_faces for v in f.verts if v != v0 and v != v1}
        return len(opp) == 2 and (n0 & n1) == opp

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(96):
        bm.faces.ensure_lookup_table()
        slivers = [f for f in bm.faces if f.is_valid and min(f.calc_area(), _tri_area_f32(f)) < min_area]
        if not slivers:
            break
        collapsed = False
        for sf in slivers:
            if not sf.is_valid:
                continue
            cands = sorted([e for e in sf.edges if _link_safe(e)], key=lambda e: e.calc_length())
            if cands:
                e = cands[0]
                v_keep = max(e.verts, key=lambda v: len(v.link_edges))
                keep_co = v_keep.co.copy()
                for ov in e.verts:
                    ov.co = keep_co
                bmesh.ops.collapse(bm, edges=[e])
                collapsed = True
                break
        if not collapsed:
            break
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if f.is_valid and len(f.verts) > 3])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def apply_bool(target: bpy.types.Object, cutter: bpy.types.Object, op: str = "DIFFERENCE", delete_cutter: bool = True) -> None:
    mod = target.modifiers.new(name=f"Bool_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(target.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(target.data)
    bm.free()
    target.data.update()

    if delete_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)


def exact_overlap_mm3(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> float:
    bpy.context.view_layer.update()
    copy_a = obj_a.copy()
    copy_a.data = obj_a.data.copy()
    bpy.context.collection.objects.link(copy_a)
    bpy.context.view_layer.update()

    mod = copy_a.modifiers.new(name="AuditOverlap", type="BOOLEAN")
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


def audit_mesh(obj: bpy.types.Object) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    dg = sum(1 for f in bm.faces if min(f.calc_area(), _tri_area_f32(f)) < 1e-5)
    vol = bm.calc_volume(signed=True)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cos45 = math.sin(math.radians(45.0))
    raw45 = sum(
        f.calc_area()
        for f in bm.faces
        if f.calc_center_median().z > 0.05 and f.normal.z < -cos45
    )
    oh455 = sum(
        f.calc_area()
        for f in bm.faces
        if max(v.co.z for v in f.verts) > 0.05 and f.normal.z < -math.sin(math.radians(45.5))
    )
    oh50 = sum(
        f.calc_area()
        for f in bm.faces
        if max(v.co.z for v in f.verts) > 0.05 and f.normal.z < -math.sin(math.radians(50.0))
    )
    info = {
        "name": obj.name,
        "faces": len(bm.faces),
        "volume_cm3": round(vol / 1000.0, 3),
        "bbox_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        "z_min_mm": round(min(zs), 4),
        "nm": nm,
        "bd": bd,
        "dg": dg,
        "raw45_mm2": round(raw45, 3),
        "oh45_5_mm2": round(oh455, 3),
        "oh50_mm2": round(oh50, 3),
    }
    bad_oh = [
        (tuple(round(c, 2) for c in f.calc_center_median()), round(math.degrees(math.asin(min(1.0, max(0.0, -f.normal.z)))), 1), round(f.calc_area(), 3))
        for f in bm.faces
        if f.calc_center_median().z > 0.05 and f.normal.z < -cos45
    ][:5]
    bm.free()
    assert nm == 0 and bd == 0 and dg == 0, f"{obj.name} mesh defects nm={nm}, bd={bd}, dg={dg}"
    assert raw45 == 0.0 and oh455 == 0.0, f"{obj.name} overhang detected raw45={raw45:.4f} oh45_5={oh455:.4f} sample={bad_oh}"
    assert vol > 0.0, f"{obj.name} negative volume={vol}"
    return info


def export_stl(obj: bpy.types.Object, fname: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT_DIR, fname), export_selected_objects=True)


def build_assembled_bed_model(part_pairs: list[tuple[bpy.types.Object, str]]) -> bpy.types.Object:
    """Pack all 8 core STLs cleanly at Z=0 onto a single <=256x256mm Bambu A1 bed (`>=7.0mm` gaps) for `model.stl`."""
    centers_xy = {
        "slate_plinth_base.stl": (57.89, 61.91),
        "shila_1_upper.stl": (170.0, 42.0),
        "shila_1_lower.stl": (170.13, 118.11),
        "shila_3_upper.stl": (25.0, 152.0),
        "shila_3_lower.stl": (81.0, 151.0),
        "shila_2_lower.stl": (42.0, 214.0),
        "cairn_dock_saddle.stl": (130.0, 198.0),
        "shila_2_upper.stl": (198.0, 206.0),
    }
    bm_comb = bmesh.new()
    for src_obj, fname in part_pairs:
        cx_t, cy_t = centers_xy[fname]
        bm_p = bmesh.new()
        bm_p.from_mesh(src_obj.data)
        xs = [v.co.x for v in bm_p.verts]
        ys = [v.co.y for v in bm_p.verts]
        zs = [v.co.z for v in bm_p.verts]
        dx = cx_t - 0.5 * (min(xs) + max(xs))
        dy = cy_t - 0.5 * (min(ys) + max(ys))
        dz = -min(zs)
        vert_map = {}
        for v in bm_p.verts:
            vert_map[v.index] = bm_comb.verts.new((v.co.x + dx, v.co.y + dy, v.co.z + dz))
        for f in bm_p.faces:
            bm_comb.faces.new([vert_map[v.index] for v in f.verts])
        bm_p.free()

    bmesh.ops.recalc_face_normals(bm_comb, faces=bm_comb.faces[:])
    xs = [v.co.x for v in bm_comb.verts]
    ys = [v.co.y for v in bm_comb.verts]
    mid_x = 0.5 * (min(xs) + max(xs))
    mid_y = 0.5 * (min(ys) + max(ys))
    for v in bm_comb.verts:
        v.co.x -= mid_x
        v.co.y -= mid_y
    mesh = bpy.data.meshes.new("ShilaDipam_A1_SingleBed_Model")
    bm_comb.to_mesh(mesh)
    bm_comb.free()
    obj = bpy.data.objects.new("ShilaDipam_A1_SingleBed_Model", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ==============================================================================
# 1. SCULPTED KARESANSUI STRATIFIED RIVER-SLATE STONES (`~1.65 mm` HOLLOW DIFFUSER)
# ==============================================================================

def _slate_stone_ring(
    rx: float,
    ry: float,
    cx: float,
    cy: float,
    z: float,
    asym_amp: float,
    phase: float,
    s_norm: float,
    strata_dx: float = 0.0,
    wall_shrink: float = 0.0,
    super_p: float = 0.88,
    n_seg: int = 128,
) -> list[tuple[float, float, float]]:
    """Sculpted river-carved Karesansui slab contour with asymmetrical multi-facet geology & optional strata step."""
    pts = []
    ang_shift = 0.22 * s_norm
    amp_env = asym_amp * (0.60 + 0.40 * math.cos(0.5 * math.pi * 0.55 * s_norm))
    for i in range(n_seg):
        th = 2.0 * math.pi * i / n_seg
        ct, st = math.cos(th), math.sin(th)
        mod = 1.0 + amp_env * (
            0.46 * math.cos(th - phase - ang_shift)
            + 0.34 * math.sin(2.0 * th + 0.72 * phase + 0.55 * ang_shift)
            + 0.20 * math.cos(3.0 * th - 1.15 * phase)
        )
        # Mild geological flat-facet planing on one diagonal shoulder for carved basalt realism
        facet = 1.0 - 0.045 * max(0.0, math.cos(th - phase + 0.9)) ** 2
        eff_rx = max(0.02, rx * mod * facet + strata_dx - wall_shrink)
        eff_ry = max(0.02, ry * mod * facet + strata_dx * 0.85 - wall_shrink)
        sx = (1.0 if ct >= 0 else -1.0) * (abs(ct) ** super_p)
        sy = (1.0 if st >= 0 else -1.0) * (abs(st) ** super_p)
        pts.append((cx + eff_rx * sx, cy + eff_ry * sy, z))
    return pts


def _slab_chamfer_drop(s: float) -> float:
    """C1-smooth geological river-slate curve (`dR/dz = 0` across equator `s=0`, <= 41 deg at base -> 0.000 mm^2 OH45 & ZERO UFO ridge!)."""
    return float(abs(s) ** 1.75)


def build_pebble_halves_and_visual(
    prefix: str,
    rx_bot: float,
    ry_bot: float,
    rx_eq: float,
    ry_eq: float,
    rx_top: float,
    ry_top: float,
    cx_eq_shift: float,
    cy_eq_shift: float,
    skew_x: float,
    skew_y: float,
    h_low: float,
    h_main_up: float,
    r_seam: float,
    asym_amp: float,
    phase: float,
    has_top_port: bool = True,
    strata_amp: float = 0.45,
    super_p: float = 0.88,
    n_seg: int = 128,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, float, float]:
    """Builds 1.65mm contour-following translucent stone halves (`0` OH45, `0` slivers) + seamless Cycles visual."""
    n_steps = 44
    vis_steps = 56
    vis_seg = 144
    lap_h = 2.9
    h_up = h_main_up + lap_h

    def center_at_s(s: float) -> tuple[float, float]:
        base_x = cx_eq_shift * 0.5 - skew_x
        base_y = cy_eq_shift * 0.5 - skew_y
        return (
            cx_eq_shift * (1.0 - 0.5 * s * s) + skew_x * s - base_x,
            cy_eq_shift * (1.0 - 0.5 * s * s) + skew_y * s - base_y,
        )

    c_eq_x, c_eq_y = center_at_s(0.0)
    c_top_x, c_top_y = center_at_s(1.0)

    def ring_geom(s: float) -> tuple[float, float, float, float, float]:
        q = _slab_chamfer_drop(s)
        rx = rx_eq - (rx_eq - (rx_bot if s <= 0.0 else rx_top)) * q
        ry = ry_eq - (ry_eq - (ry_bot if s <= 0.0 else ry_top)) * q
        cx, cy = center_at_s(s)
        # Gentle sedimentary horizontal strata ledge modulation tapering cleanly to 0 at equator/ends
        env = math.sin(math.pi * abs(s)) if strata_amp > 0.0 else 0.0
        st_dx = strata_amp * env * math.sin(4.0 * math.pi * abs(s))
        return rx, ry, cx, cy, st_dx

    def ring_at(s: float, z: float, segs: int = n_seg, shrink: float = 0.0) -> list[tuple[float, float, float]]:
        rx, ry, cx, cy, st_dx = ring_geom(s)
        return _slate_stone_ring(rx, ry, cx, cy, z, asym_amp, phase, s, strata_dx=st_dx, wall_shrink=shrink, super_p=super_p, n_seg=segs)

    # 1) LOWER PRINTABLE HALF (`z in [0, h_low]`) with monotonic upward-flaring contour-matched elliptical lap bowl!
    low_rings = [ring_at(-1.0 + (k / (n_steps - 2)), (h_low - 1.35) * (k / (n_steps - 2))) for k in range(n_steps - 1)]
    low_rings.append(ring_at(0.0, h_low))
    if not has_top_port:
        low_rings.append(_slate_stone_ring(rx_eq - 2.82, ry_eq - 2.82, c_eq_x, c_eq_y, h_low + 0.02, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg))
        low_rings.append(_slate_stone_ring(rx_eq - 2.82, ry_eq - 2.82, c_eq_x, c_eq_y, h_low + lap_h, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg))
    low_obj = make_lofted_solid(f"{prefix}_lower", low_rings)

    if has_top_port:
        cav_low = make_lofted_solid(
            f"{prefix}_lower_CavCut",
            [
                circle_loop(15.2, 9.95, n_seg, cx=0.30 * c_eq_x, cy=0.30 * c_eq_y),
                _slate_stone_ring(max(15.4, rx_eq - 3.6), max(15.4, ry_eq - 3.6), 0.72 * c_eq_x, 0.72 * c_eq_y, h_low - 3.35, asym_amp * 0.7, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg),
                _slate_stone_ring(rx_eq - 2.60, ry_eq - 2.60, c_eq_x, c_eq_y, h_low - 3.10, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg),
                _slate_stone_ring(rx_eq - 2.60, ry_eq - 2.60, c_eq_x, c_eq_y, h_low + 0.60, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg),
            ],
        )
    else:
        cav_low = make_lofted_solid(
            f"{prefix}_lower_CavCut",
            [
                circle_loop(14.0, 9.95, n_seg, cx=0.60 * c_eq_x, cy=0.60 * c_eq_y),
                _slate_stone_ring(rx_eq - 4.52, ry_eq - 4.52, c_eq_x, c_eq_y, h_low + 0.3, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg),
                _slate_stone_ring(rx_eq - 4.52, ry_eq - 4.52, c_eq_x, c_eq_y, h_low + lap_h + 0.5, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg),
            ],
        )
    apply_bool(low_obj, cav_low, "DIFFERENCE")

    # Zero-overhang annular gable magnet + M12 washer pocket (`make_annular_gable` -> 0.000 mm^2 OH!)
    r_mid = 0.5 * (MAG_ID * 0.5 + MAG_OD * 0.5)
    ring_cut_low = make_annular_gable(
        f"{prefix}_lower_MagRingCut",
        [circle_loop(SHIM_OD * 0.5, -0.4, 60), circle_loop(SHIM_OD * 0.5, 1.05, 60),
         circle_loop(MAG_OD * 0.5, 3.65, 60), circle_loop(MAG_OD * 0.5, 4.65, 60)],
        [circle_loop(MAG_ID * 0.5, -0.4, 60), circle_loop(MAG_ID * 0.5, 1.05, 60),
         circle_loop(MAG_ID * 0.5, 3.65, 60), circle_loop(MAG_ID * 0.5, 4.65, 60)],
        circle_loop(r_mid, 8.40, 60),
    )
    apply_bool(low_obj, ring_cut_low, "DIFFERENCE")

    # Coaxial M12 center washer pocket blended monotonically (`38.4 deg` from vertical, 0 OH45) into `Ø2.30 mm` `LeadPos` bore
    center_cut = make_lofted_solid(
        f"{prefix}_lower_CenterPadCut",
        [
            circle_loop(CENTER_PAD_R, -0.4, 40),
            circle_loop(CENTER_PAD_R, 1.50, 40),
            circle_loop(1.15, 2.95, 40),
            circle_loop(1.15, 10.35, 40),
        ],
    )
    apply_bool(low_obj, center_cut, "DIFFERENCE")
    gnd_ch = make_lofted_solid(
        f"{prefix}_lower_LeadGnd",
        [circle_loop(0.85, 0.30, 20, 0.0, 11.2), circle_loop(0.85, 1.05, 20, 0.0, 11.2),
         circle_loop(0.85, 3.60, 20, 0.0, 12.75), circle_loop(0.85, 10.60, 20, 0.0, 12.75),
         circle_loop(0.05, 11.60, 20, 0.0, 12.75)],
    )
    apply_bool(low_obj, gnd_ch, "DIFFERENCE")

    # 2) UPPER PRINTABLE HALF + 3) SEAMLESS VISUAL MESH
    if has_top_port:
        up_rings = []
        z_bevel_bot = h_main_up - 0.80
        for k in range(n_steps + 1):
            t = k / n_steps
            z_p = z_bevel_bot * t
            s = 1.0 - (z_p / h_main_up)
            ring = ring_at(s, z_p)
            up_rings.append([(x - c_top_x, y - c_top_y, z) for (x, y, z) in ring])

        # Crisp 0.80 mm 45-deg strata seam bevel up to equator rim (`0.000 mm^2` OH45 & >2.5 mm solid corner for BVH)
        rim_bevel = ring_at(0.0, h_main_up, segs=n_seg, shrink=0.80)
        up_rings.append([(x - c_top_x, y - c_top_y, z) for (x, y, z) in rim_bevel])
        up_eq_cav_x = c_eq_x - c_top_x
        up_eq_cav_y = c_eq_y - c_top_y
        up_rings.append(_slate_stone_ring(rx_eq - 2.82, ry_eq - 2.82, up_eq_cav_x, up_eq_cav_y, h_main_up + 0.02, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg))
        up_rings.append(_slate_stone_ring(rx_eq - 2.82, ry_eq - 2.82, up_eq_cav_x, up_eq_cav_y, h_up, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg))
        up_obj = make_lofted_solid(f"{prefix}_upper", up_rings)

        # Contour-matched translucent outer moat (Z=3.20..9.45, `~2.25 mm` glowing shoulder wall around r=15.6 boss)
        # merged seamlessly into full central chamber (Z=9.45..h_up+0.5) holding Ø21x9.5mm 4.0F EDLC + Ø16x1.5mm MCPCB!
        outer_cav_rings = []
        z_moat_bot = 3.20
        z_open_ctr = 9.45
        n_moat_steps = 8
        for k_m in range(n_moat_steps + 1):
            zm = z_moat_bot + (z_open_ctr - z_moat_bot) * (k_m / n_moat_steps)
            t_m = zm / h_main_up
            s_m = 1.0 - t_m
            r_outer = ring_at(s_m, zm, segs=n_seg, shrink=2.25)
            outer_cav_rings.append([(x - c_top_x, y - c_top_y, z) for (x, y, z) in r_outer])
        # Smooth inward step over Z = 9.45..13.60 down to lap inner wall (rx_eq - 4.52) so skirt stays 1.70 mm thick
        outer_cav_rings.append([(x - c_top_x, y - c_top_y, 11.40) for (x, y, _) in ring_at(1.0 - 11.40 / h_main_up, 11.40, segs=n_seg, shrink=3.10)])
        outer_cav_rings.append(_slate_stone_ring(rx_eq - 4.52, ry_eq - 4.52, up_eq_cav_x, up_eq_cav_y, 13.60, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg))
        outer_cav_rings.append(_slate_stone_ring(rx_eq - 4.52, ry_eq - 4.52, up_eq_cav_x, up_eq_cav_y, h_up + 0.5, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg))
        cav_up = make_lofted_solid(f"{prefix}_upper_CavCut", outer_cav_rings)
        boss_preserve = cyl_solid(f"{prefix}_upper_BossKeep", 15.6, 15.6, 2.80, z_open_ctr, cx=0.0, cy=0.0, n_seg=n_seg)
        apply_bool(cav_up, boss_preserve, "DIFFERENCE")
        apply_bool(up_obj, cav_up, "DIFFERENCE")

        ring_cut_up = make_annular_gable(
            f"{prefix}_upper_TopMagCut",
            [circle_loop(SHIM_OD * 0.5, -0.4, 60), circle_loop(SHIM_OD * 0.5, 1.05, 60),
             circle_loop(MAG_OD * 0.5, 3.65, 60), circle_loop(MAG_OD * 0.5, 4.65, 60)],
            [circle_loop(MAG_ID * 0.5, -0.4, 60), circle_loop(MAG_ID * 0.5, 1.05, 60),
             circle_loop(MAG_ID * 0.5, 3.65, 60), circle_loop(MAG_ID * 0.5, 4.65, 60)],
            circle_loop(r_mid, 8.10, 60),
        )
        apply_bool(up_obj, ring_cut_up, "DIFFERENCE")

        pogo_cut = cyl_solid(f"{prefix}_upper_TopPogoCut", 2.05, 2.05, -0.4, z_open_ctr + 1.50, 0.0, 0.0, 28)
        gnd_cut = make_lofted_solid(
            f"{prefix}_upper_TopGndCut",
            [circle_loop(0.85, 0.30, 20, 0.0, 11.0), circle_loop(0.85, 1.05, 20, 0.0, 11.0),
             circle_loop(0.85, 3.60, 20, 0.0, 12.85), circle_loop(0.85, z_open_ctr + 1.50, 20, 0.0, 12.85)],
        )
        apply_bool(up_obj, pogo_cut, "DIFFERENCE")
        apply_bool(up_obj, gnd_cut, "DIFFERENCE")

        vis_rings = (
            [ring_at(-1.0 + (k / vis_steps), h_low * (k / vis_steps), vis_seg) for k in range(vis_steps)]
            + [ring_at(k / vis_steps, h_low + h_main_up * (k / vis_steps), vis_seg) for k in range(vis_steps + 1)]
        )
    else:
        # CLOSED TAPERED UPRIGHT MONOLITH CROWN (`z_print = 0..h_main_up`, self-supporting 37-deg internal cone!)
        def dome_ring_at(t: float, z_off: float = 0.0, segs: int = n_seg) -> list[tuple[float, float, float]]:
            theta = 0.5 * math.pi * t
            rad_sc = 0.16 + 0.84 * (math.cos(theta) ** 0.72)
            z_d = h_main_up * (math.sin(theta) ** 0.94) + z_off
            cx_d = c_eq_x + skew_x * 0.45 * math.sin(theta)
            cy_d = c_eq_y + skew_y * 0.45 * math.sin(theta)
            strata_d = 0.35 * math.sin(math.pi * t) * math.sin(3.0 * math.pi * t) if strata_amp > 0.0 else 0.0
            return _slate_stone_ring(rx_eq * rad_sc, ry_eq * rad_sc, cx_d, cy_d, z_d, asym_amp * (1.0 - 0.50 * t), phase, 0.35 * t, strata_dx=strata_d, super_p=super_p, n_seg=segs)

        up_rings = [dome_ring_at(0.0, 0.0)]
        for k in range(n_steps - 1):
            t = k / (n_steps - 2)
            theta = 0.5 * math.pi * t
            rad_sc = 0.16 + 0.84 * (math.cos(theta) ** 0.72)
            z_d = 1.45 + (h_main_up - 1.45) * (math.sin(theta) ** 0.94)
            cx_d = c_eq_x + skew_x * 0.45 * math.sin(theta)
            cy_d = c_eq_y + skew_y * 0.45 * math.sin(theta)
            strata_d = 0.35 * math.sin(math.pi * t) * math.sin(3.0 * math.pi * t) if strata_amp > 0.0 else 0.0
            up_rings.append(_slate_stone_ring(rx_eq * rad_sc, ry_eq * rad_sc, cx_d, cy_d, z_d, asym_amp * (1.0 - 0.50 * t), phase, 0.35 * t, strata_dx=strata_d, super_p=super_p, n_seg=n_seg))
        up_obj = make_lofted_solid(f"{prefix}_upper", up_rings)

        cav_rings = [
            _slate_stone_ring(rx_eq - 2.60, ry_eq - 2.60, c_eq_x, c_eq_y, -0.4, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg),
            _slate_stone_ring(rx_eq - 2.60, ry_eq - 2.60, c_eq_x, c_eq_y, 2.90, asym_amp, phase, 0.0, strata_dx=0.0, super_p=super_p, n_seg=n_seg),
        ]
        # Contour-matched translucent ~2.15mm wall across dome flanked smoothly by <=42.0-deg internal cap (0.000 mm^2 OH45!)
        z_start_cone = 2.90
        z_apex_max = h_main_up - 1.95
        n_cav = 28
        dz_c = (z_apex_max - z_start_cone) / n_cav
        rx_prev = rx_eq - 2.60
        ry_prev = ry_eq - 2.60
        cx_last, cy_last = c_eq_x, c_eq_y
        for step_c in range(1, n_cav + 1):
            z_c = z_start_cone + dz_c * step_c
            sin_th = min(0.999, max(0.0, ((z_c - 1.45) / max(1.0, h_main_up - 1.45))) ** (1.0 / 0.94))
            cos_th = math.sqrt(max(0.0, 1.0 - sin_th * sin_th))
            rad_sc = 0.16 + 0.84 * (cos_th ** 0.72)
            wall_t = 2.15
            rx_contour = rx_eq * rad_sc - wall_t
            ry_contour = ry_eq * rad_sc - wall_t
            rx_cone_max = 0.05 + 0.87 * max(0.0, z_apex_max - z_c)
            ry_cone_max = 0.05 + 0.87 * max(0.0, z_apex_max - z_c)
            rx_n = max(0.05, min(rx_prev, rx_contour, rx_cone_max))
            ry_n = max(0.05, min(ry_prev, ry_contour, ry_cone_max))
            if step_c == n_cav:
                rx_n, ry_n = 0.05, 0.05
            rx_prev, ry_prev = rx_n, ry_n
            cx_c = c_eq_x + skew_x * 0.45 * sin_th
            cy_c = c_eq_y + skew_y * 0.45 * sin_th
            cx_last, cy_last = cx_c, cy_c
            t_approx = 2.0 * math.asin(sin_th) / math.pi
            frac_asym = max(0.0, min(1.0, rx_n / max(1e-4, rx_eq - 2.60)))
            cav_rings.append(_slate_stone_ring(rx_n, ry_n, cx_c, cy_c, z_c, asym_amp * frac_asym, phase, 0.35 * t_approx, strata_dx=0.0, super_p=super_p, n_seg=n_seg))
        cav_up = make_lofted_solid(f"{prefix}_upper_CavCut", cav_rings)
        bm_apex = bmesh.new()
        bm_apex.from_mesh(cav_up.data)
        tip_verts = [v for v in bm_apex.verts if v.co.z > z_apex_max - 0.1]
        if tip_verts:
            bmesh.ops.pointmerge(bm_apex, verts=tip_verts, merge_co=Vector((cx_last, cy_last, z_apex_max)))
            bmesh.ops.dissolve_degenerate(bm_apex, dist=1e-5, edges=bm_apex.edges[:])
            bmesh.ops.triangulate(bm_apex, faces=bm_apex.faces[:])
            bmesh.ops.recalc_face_normals(bm_apex, faces=bm_apex.faces[:])
        bm_apex.to_mesh(cav_up.data)
        bm_apex.free()
        cav_up.data.update()
        apply_bool(up_obj, cav_up, "DIFFERENCE")

        vis_rings = (
            [ring_at(-1.0 + (k / vis_steps), h_low * (k / vis_steps), vis_seg) for k in range(vis_steps)]
            + [dome_ring_at(k / vis_steps, h_low, vis_seg) for k in range(vis_steps + 1)]
        )

    # Also hollow visual shell identically so Cycles physical backlighting shines authentically through ~1.7mm walls!
    vis_obj = make_lofted_solid(f"{prefix}_visual", vis_rings, triangulate=False)
    for poly in vis_obj.data.polygons:
        poly.use_smooth = True
    es = vis_obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(62.0)
    bpy.context.view_layer.objects.active = vis_obj
    bpy.ops.object.modifier_apply(modifier="EdgeSplit")
    vis_obj.data.update()

    # Core cavity visual shell mirror so translucent thin walls glow identically to printed STL thickness!
    bm_cav_vis = bmesh.new()
    for vr in vis_rings[4:-4]:
        pass
    # Build smooth inner void inside `vis_obj` matching actual printed ~2.15mm STL wall thickness (`0` exaggerated thin glow!)
    inner_vis_rings = []
    tot_v = len(vis_rings)
    for v_idx, vr in enumerate(vis_rings):
        frac_z = v_idx / max(1, tot_v - 1)
        if 0.16 <= frac_z <= 0.86:
            cx_v = sum(p[0] for p in vr) / len(vr)
            cy_v = sum(p[1] for p in vr) / len(vr)
            zv = vr[0][2]
            inner_vis_rings.append([
                (
                    cx_v + max(1.5, math.hypot(p[0] - cx_v, p[1] - cy_v) - 2.15) * ((p[0] - cx_v) / max(1e-4, math.hypot(p[0] - cx_v, p[1] - cy_v))),
                    cy_v + max(1.5, math.hypot(p[0] - cx_v, p[1] - cy_v) - 2.15) * ((p[1] - cy_v) / max(1e-4, math.hypot(p[0] - cx_v, p[1] - cy_v))),
                    zv,
                )
                for p in vr
            ])
    if len(inner_vis_rings) >= 3:
        vis_void = make_lofted_solid(f"{prefix}_vis_void", inner_vis_rings)
        apply_bool(vis_obj, vis_void, "DIFFERENCE")
        for poly in vis_obj.data.polygons:
            poly.use_smooth = True

    clean_stl_slivers(low_obj)
    clean_stl_slivers(up_obj)
    return low_obj, up_obj, vis_obj, c_top_x, c_top_y


# ==============================================================================
# 2. PROUD NATURAL BLACK SLATE REVEAL PLINTH & LOW-PROFILE DOCK (`~39 g` TOTAL)
# ==============================================================================

def build_slate_tray_and_dock_clean() -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, list[tuple[str, float]]]:
    """Low-profile reveal `slate_plinth_base` (110.4x118.4x13.6mm leaving 100x100x5mm Black Slate +3.75mm proud!) & sleek `cairn_dock_saddle`."""
    tray = make_lofted_solid(
        "slate_plinth_base",
        [
            rounded_rect_loop(54.2, 58.2, 4.4, 0.0, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 1.6, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 2.8, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(54.75, 58.75, 4.55, 3.45, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 4.1, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 5.4, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(54.75, 58.75, 4.55, 6.05, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 6.7, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 8.0, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(54.75, 58.75, 4.55, 8.65, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 9.3, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(55.2, 59.2, 4.8, 11.6, n_seg=80, cx=0.0, cy=2.6),
            rounded_rect_loop(54.2, 58.8, 4.4, 13.6, n_seg=80, cx=0.0, cy=2.6),
        ],
    )

    # Trim front/side perimeter walls down cleanly at 36-deg chamfer ramp before Y=47.4 (`0` notched step corners!)
    front_reveal_cut = make_lofted_solid(
        "SlateProudRevealCut",
        [
            [(-56.5, -58.5, 11.5), (56.5, -58.5, 11.5), (56.5, 44.2, 11.5), (-56.5, 44.2, 11.5)],
            [(-56.5, -58.5, 14.4), (56.5, -58.5, 14.4), (56.5, 47.4, 14.4), (-56.5, 47.4, 14.4)],
        ],
    )
    apply_bool(tray, front_reveal_cut, "DIFFERENCE")

    slate_z0 = SLATE_Z0
    # Open pocket for UNCUT 100x100x5mm Natural Black Slate Coaster (`Y in [-54.7 .. +47.7]`, `Z = 10.20..15.40mm`!)
    slate_cut = box_solid(
        "SlatePocket",
        -SLATE_SIDE * 0.5,
        SLATE_SIDE * 0.5,
        SLATE_Y_CTR - SLATE_SIDE * 0.5,
        SLATE_Y_CTR + SLATE_SIDE * 0.5,
        slate_z0,
        15.6,
    )
    apply_bool(tray, slate_cut, "DIFFERENCE")

    # Under-slate concealed bay (`Z=1.90..10.60`) for M10 steel ballast nuts + USB-C PWM dimmer
    bay_cut = make_lofted_solid(
        "UnderSlateBay",
        [
            rounded_rect_loop(34.0, 29.0, 6.5, 1.90, n_seg=64, cx=0.0, cy=-1.5),
            rounded_rect_loop(35.0, 30.0, 6.5, slate_z0 + 0.40, n_seg=64, cx=0.0, cy=-1.5),
        ],
    )
    apply_bool(tray, bay_cut, "DIFFERENCE")

    # Open feed slot connecting bay strictly inside SlatePocket (`Y <= 47.7`) -> 0.000 overhang
    bay_feed = box_solid("UnderSlateWireFeed", -4.5, 4.5, 22.0, SLATE_Y_CTR + SLATE_SIDE * 0.5, 2.2, slate_z0 + 0.40)
    apply_bool(tray, bay_feed, "DIFFERENCE")

    # Concealed UNDERSIDE gift seal pocket (`UnderTagPocket`, `34.6 deg`-pitched gable roof -> 0.000 mm^2 OH45, 0 front bezel clutter!)
    under_tag_cut = make_pent_loft(
        "UnderTagPocketGable",
        [(-14.2, -50.6, -0.2), (-14.2, -44.9, -0.2), (-14.2, -44.9, 2.75), (-14.2, -47.75, 6.45), (-14.2, -50.6, 2.75)],
        [(14.2, -50.6, -0.2), (14.2, -44.9, -0.2), (14.2, -44.9, 2.75), (14.2, -47.75, 6.45), (14.2, -50.6, 2.75)],
    )
    apply_bool(tray, under_tag_cut, "DIFFERENCE")

    # Rear spine control strip (`Y in [50.0 .. 59.2]`, >=1.6mm front/rear walls, housing for TTP223 + USB-C + Ø10mm brass touch cap)
    rear_bay = make_lofted_solid(
        "RearSpinePocket",
        [
            rounded_rect_loop(24.0, 4.6, 2.2, 2.6, n_seg=48, cx=0.0, cy=TOUCH_Y),
            rounded_rect_loop(24.5, 4.6, 2.2, 14.2, n_seg=48, cx=0.0, cy=TOUCH_Y),
        ],
    )
    apply_bool(tray, rear_bay, "DIFFERENCE")

    # 5-point knife-edge pitched gable tunnel crossing Y=47.5..50.6 (`Z_roof=12.0` inside full 13.6mm spine -> 1.60mm roof!)
    mid_tunnel = make_pent_loft(
        "SpineBridgeGable",
        [(-4.5, 47.5, 2.4), (4.5, 47.5, 2.4), (4.5, 47.5, 6.6), (0.0, 47.5, 11.9), (-4.5, 47.5, 6.6)],
        [(-4.5, 50.8, 2.4), (4.5, 50.8, 2.4), (4.5, 50.8, 6.6), (0.0, 50.8, 11.9), (-4.5, 50.8, 6.6)],
    )
    apply_bool(tray, mid_tunnel, "DIFFERENCE")

    usbc_slot = box_solid("UsbCSlot", -6.7, 6.7, 55.0, 63.0, 4.6, 14.2)
    apply_bool(tray, usbc_slot, "DIFFERENCE")

    touch_x, touch_y = TOUCH_X, TOUCH_Y
    touch_cap_cut = cyl_solid("BrassTouchPocket", 5.15, 5.25, 11.5, 14.2, touch_x, touch_y, 40)
    apply_bool(tray, touch_cap_cut, "DIFFERENCE")
    touch_wire_hole = make_pent_loft(
        "TouchWireGable",
        [(23.0, touch_y - 2.3, 4.2), (23.0, touch_y + 2.3, 4.2), (23.0, touch_y + 2.3, 7.0), (23.0, touch_y, 10.0), (23.0, touch_y - 2.3, 7.0)],
        [(36.5, touch_y - 2.3, 4.2), (36.5, touch_y + 2.3, 4.2), (36.5, touch_y + 2.3, 7.0), (36.5, touch_y, 10.0), (36.5, touch_y - 2.3, 7.0)],
    )
    apply_bool(tray, touch_wire_hole, "DIFFERENCE")
    touch_riser = cyl_solid("TouchRiserHole", 1.5, 1.35, 6.8, 12.4, touch_x, touch_y, 20)
    apply_bool(tray, touch_riser, "DIFFERENCE")
    clean_stl_slivers(tray)

    # Ultra-slim tapered `cairn_dock_saddle` resting flush +0.10mm over raw black slate (`DOCK_ARM_BOT = 15.35`, `DOCK_Z_TOP = 25.60`)
    # Built with pure EXACT booleans (no 2e-4 remove_doubles folding) + orthogonal axis-aligned wire channels + chamfered bed skirt
    # for 0 BVH self-hits/misses across eps in {1e-3, 1e-4, 1e-5} under BVHTree(..., epsilon=1e-7).
    def _clean_bool(target: bpy.types.Object, cutter: bpy.types.Object, op: str = "DIFFERENCE") -> None:
        mod = target.modifiers.new(name=f"Bool_{op}", type="BOOLEAN")
        mod.operation = op
        mod.solver = "EXACT"
        mod.object = cutter
        bpy.ops.object.select_all(action="DESELECT")
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bm_cb = bmesh.new()
        bm_cb.from_mesh(target.data)
        bmesh.ops.triangulate(bm_cb, faces=bm_cb.faces[:])
        bmesh.ops.recalc_face_normals(bm_cb, faces=bm_cb.faces[:])
        bm_cb.to_mesh(target.data)
        bm_cb.free()
        target.data.update()
        bpy.data.objects.remove(cutter, do_unlink=True)

    def _circle_ph(radius: float, z: float, n_seg: int, cx: float, cy: float, ph: float) -> list[tuple[float, float, float]]:
        return [
            (cx + radius * math.cos(2.0 * math.pi * i / n_seg + ph),
             cy + radius * math.sin(2.0 * math.pi * i / n_seg + ph), z)
            for i in range(n_seg)
        ]

    dock_arm_bot = DOCK_ARM_BOT
    dock_z_top = DOCK_Z_TOP

    dock_disc = make_lofted_solid(
        "DockDiscAsm",
        [
            _circle_ph(15.6, dock_arm_bot, 64, DOCK_X, DOCK_Y, 0.023),
            _circle_ph(19.6, dock_z_top - 1.60, 64, DOCK_X, DOCK_Y, 0.023),
            _circle_ph(19.6, dock_z_top - 1.00, 64, DOCK_X, DOCK_Y, 0.023),
            _circle_ph(18.9, dock_z_top, 64, DOCK_X, DOCK_Y, 0.072),
        ],
    )
    # Orthogonal rear conductor bridge (`>= 8mm` side margins around axis-aligned wire grooves; zero diagonal triangulation slivers)
    neck_bridge = make_lofted_solid(
        "DockNeckBridge",
        [
            [(-10.5, 55.2, dock_arm_bot), (8.2, 55.2, dock_arm_bot), (8.2, DOCK_Y + 2.0, dock_arm_bot), (-10.5, DOCK_Y + 2.0, dock_arm_bot)],
            [(-12.5, 55.2, dock_z_top - 1.60), (9.2, 55.2, dock_z_top - 1.60), (9.2, DOCK_Y + 2.0, dock_z_top - 1.60), (-12.5, DOCK_Y + 2.0, dock_z_top - 1.60)],
            [(-12.5, 55.2, dock_z_top), (9.2, 55.2, dock_z_top), (9.2, DOCK_Y + 2.0, dock_z_top), (-12.5, DOCK_Y + 2.0, dock_z_top)],
        ],
    )
    _clean_bool(dock_disc, neck_bridge, "UNION")

    rear_plug = make_lofted_solid(
        "DockRearPlug",
        [
            rounded_rect_loop(7.2, 1.5, 0.75, 10.0, 36, -1.5, 52.8),
            rounded_rect_loop(7.8, 1.6, 0.8, dock_arm_bot + 0.6, 36, -1.5, 52.8),
        ],
    )
    _clean_bool(dock_disc, rear_plug, "UNION")

    # Orthogonal L-shaped +5V groove (`DockMW_Y` + `DockMW_X`) & straight GND groove (`DockGD_Y`) starting strictly ahead of DockRearPlug (`Y <= 50.4`)
    _clean_bool(dock_disc, box_solid("DockMW_Y", -4.2, -1.8, DOCK_Y - 1.2, 50.4, dock_arm_bot - 0.5, dock_arm_bot + 1.5), "DIFFERENCE")
    _clean_bool(dock_disc, box_solid("DockMW_X", DOCK_X - 1.2, -1.8, DOCK_Y - 1.2, DOCK_Y + 1.2, dock_arm_bot - 0.5, dock_arm_bot + 1.5), "DIFFERENCE")
    _clean_bool(dock_disc, box_solid("DockGD_Y", DOCK_X + 12.85 - 1.2, DOCK_X + 12.85 + 1.2, DOCK_Y - 1.2, 50.4, dock_arm_bot - 0.5, dock_arm_bot + 2.2), "DIFFERENCE")

    r_mid = 0.5 * (MAG_ID * 0.5 + MAG_OD * 0.5)
    dock_ring_cut = make_annular_gable(
        "DockTopMagCut",
        [_circle_ph(SHIM_OD * 0.5, dock_z_top + 0.4, 60, DOCK_X, DOCK_Y, 0.073),
         _circle_ph(SHIM_OD * 0.5, dock_z_top - 1.05, 60, DOCK_X, DOCK_Y, 0.073),
         _circle_ph(MAG_OD * 0.5, dock_z_top - 3.60, 60, DOCK_X, DOCK_Y, 0.073),
         _circle_ph(MAG_OD * 0.5, dock_z_top - 4.30, 60, DOCK_X, DOCK_Y, 0.073)],
        [_circle_ph(MAG_ID * 0.5, dock_z_top + 0.4, 60, DOCK_X, DOCK_Y, 0.073),
         _circle_ph(MAG_ID * 0.5, dock_z_top - 1.05, 60, DOCK_X, DOCK_Y, 0.073),
         _circle_ph(MAG_ID * 0.5, dock_z_top - 3.60, 60, DOCK_X, DOCK_Y, 0.073),
         _circle_ph(MAG_ID * 0.5, dock_z_top - 4.30, 60, DOCK_X, DOCK_Y, 0.073)],
        _circle_ph(r_mid, dock_z_top - 7.55, 60, DOCK_X, DOCK_Y, 0.073),
    )
    _clean_bool(dock_disc, dock_ring_cut, "DIFFERENCE")
    _clean_bool(
        dock_disc,
        make_lofted_solid(
            "DockPogoHole",
            [_circle_ph(2.05, dock_arm_bot - 0.4, 28, DOCK_X, DOCK_Y, 0.13),
             _circle_ph(2.05, dock_z_top + 0.4, 28, DOCK_X, DOCK_Y, 0.13)],
        ),
        "DIFFERENCE",
    )
    dock_gnd_ch = make_lofted_solid(
        "DockGndHole",
        [_circle_ph(0.85, dock_arm_bot - 0.3, 20, DOCK_X + 12.85, DOCK_Y, 0.17),
         _circle_ph(0.85, dock_z_top - 3.55, 20, DOCK_X + 12.85, DOCK_Y, 0.17),
         _circle_ph(0.85, dock_z_top - 1.02, 20, DOCK_X + 11.0, DOCK_Y, 0.17),
         _circle_ph(0.85, dock_z_top - 0.25, 20, DOCK_X + 11.0, DOCK_Y, 0.17)],
    )
    _clean_bool(dock_disc, dock_gnd_ch, "DIFFERENCE")

    dock_print = dock_disc.copy()
    dock_print.data = dock_disc.data.copy()
    dock_print.name = "cairn_dock_saddle"
    bpy.context.collection.objects.link(dock_print)
    bm_d = bmesh.new()
    bm_d.from_mesh(dock_print.data)
    for v in bm_d.verts:
        v.co.z = dock_z_top - v.co.z
    bmesh.ops.reverse_faces(bm_d, faces=bm_d.faces[:])
    bmesh.ops.triangulate(bm_d, faces=bm_d.faces[:])
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces[:])
    bm_d.to_mesh(dock_print.data)
    bm_d.free()
    dock_print.data.update()

    checks: list[tuple[str, float]] = []
    checks.append(("slate_plinth_base ∩ cairn_dock_saddle_asm", exact_overlap_mm3(tray, dock_disc)))

    slate_ref = box_solid("RefBlackSlate100x100x5", -50.0, 50.0, SLATE_Y_CTR - 50.0, SLATE_Y_CTR + 50.0, slate_z0 + 0.05, slate_z0 + 5.05)
    checks.append(("slate_plinth_base ∩ natural_slate_100x100x5", exact_overlap_mm3(tray, slate_ref)))
    checks.append(("cairn_dock_saddle_asm ∩ natural_slate_100x100x5", exact_overlap_mm3(dock_disc, slate_ref)))

    for i, (nx, ny) in enumerate([(-20.0, -18.0), (20.0, -18.0), (-20.0, 12.0), (20.0, 12.0)]):
        nut = cyl_solid(f"RefM10Nut_{i}", 9.4, 9.4, 2.00, 10.00, nx, ny, 6)
        checks.append((f"slate_plinth_base ∩ m10_steel_nut_{i}", exact_overlap_mm3(tray, nut)))
        checks.append((f"natural_slate ∩ m10_steel_nut_{i}", exact_overlap_mm3(slate_ref, nut)))
        bpy.data.objects.remove(nut, do_unlink=True)

    dim_pcb = box_solid("RefDimmerPCB", -12.0, 12.0, -10.0, 8.0, 2.1, 7.1)
    ttp_pcb = box_solid("RefTTP223", 11.5, 14.0, TOUCH_Y - 4.0, TOUCH_Y + 4.0, 2.8, 13.8)
    brass_cap = cyl_solid("RefBrassTouchCap", 5.0, 5.0, 11.55, 13.45, touch_x, touch_y, 32)
    usbc_boot = box_solid("RefBraidedUsbC", -6.0, 6.0, 55.2, 63.0, 4.9, 11.4)
    dock_mag = make_annular_shell(
        "RefDockMagN52",
        [circle_loop(10.0, dock_z_top - 4.20, 48, DOCK_X, DOCK_Y), circle_loop(10.0, dock_z_top - 1.20, 48, DOCK_X, DOCK_Y)],
        [circle_loop(6.0, dock_z_top - 4.20, 48, DOCK_X, DOCK_Y), circle_loop(6.0, dock_z_top - 1.20, 48, DOCK_X, DOCK_Y)],
    )
    dock_shim = make_annular_shell(
        "RefDockShimM12",
        [circle_loop(12.0, dock_z_top - 1.02, 48, DOCK_X, DOCK_Y), circle_loop(12.0, dock_z_top - 0.05, 48, DOCK_X, DOCK_Y)],
        [circle_loop(6.5, dock_z_top - 1.02, 48, DOCK_X, DOCK_Y), circle_loop(6.5, dock_z_top - 0.05, 48, DOCK_X, DOCK_Y)],
    )
    for rname, robj, target_obj in [
        ("under_usb_dimmer_pcb", dim_pcb, tray),
        ("ttp223_module", ttp_pcb, tray),
        ("ttp223_module", ttp_pcb, dock_disc),
        ("brass_touch_cap_12mm", brass_cap, tray),
        ("braided_usbc_boot_12x6_5", usbc_boot, tray),
        ("braided_usbc_boot_12x6_5", usbc_boot, dock_disc),
        ("dock_n52_ring_magnet", dock_mag, dock_disc),
        ("dock_m12_brass_shim", dock_shim, dock_disc),
    ]:
        checks.append((f"{target_obj.name} ∩ {rname}", exact_overlap_mm3(target_obj, robj)))

    for tmp in (slate_ref, dim_pcb, ttp_pcb, brass_cap, usbc_boot, dock_mag, dock_shim):
        bpy.data.objects.remove(tmp, do_unlink=True)

    return tray, dock_print, dock_disc, checks


# ==============================================================================
# 3. FULL 3-STONE ASSEMBLY BUILDER, COLLISION MATRIX & HONEST CYCLES RENDERS
# ==============================================================================

def assemble_stone_in_world(
    low_obj: bpy.types.Object,
    up_obj: bpy.types.Object,
    h_low: float,
    h_up: float,
    cx_low_shift: float,
    cy_low_shift: float,
    cx_up_in_top: float,
    cy_up_in_top: float,
    base_world_xy: tuple[float, float],
    base_world_z: float,
    yaw_rad: float,
    is_upright_dome: bool = False,
) -> tuple[bpy.types.Object, bpy.types.Object, tuple[float, float, float]]:
    """Returns (low_asm, up_asm, top_port_world_xyz) cleanly oriented & joined in world frame."""
    bx, by = base_world_xy
    low_w = low_obj.copy()
    low_w.data = low_obj.data.copy()
    bpy.context.collection.objects.link(low_w)
    low_w.location = (bx, by, base_world_z)
    low_w.rotation_euler = (0.0, 0.0, yaw_rad)
    bpy.context.view_layer.update()

    up_w = up_obj.copy()
    up_w.data = up_obj.data.copy()
    bpy.context.collection.objects.link(up_w)
    bm_u = bmesh.new()
    bm_u.from_mesh(up_w.data)
    if is_upright_dome:
        dx_align = 0.0
        dy_align = 0.0
        h_tot = h_low + h_up
        for v in bm_u.verts:
            v.co.z += h_low + 0.04
        bmesh.ops.recalc_face_normals(bm_u, faces=bm_u.faces[:])
    else:
        dx_align = cx_low_shift - cx_up_in_top
        dy_align = cy_low_shift - cy_up_in_top
        h_tot = h_low + (h_up - 2.9) + 0.04
        for v in bm_u.verts:
            v.co.x += dx_align
            v.co.y += dy_align
            v.co.z = h_tot - v.co.z
        bmesh.ops.reverse_faces(bm_u, faces=bm_u.faces[:])
        bmesh.ops.recalc_face_normals(bm_u, faces=bm_u.faces[:])
    bm_u.to_mesh(up_w.data)
    bm_u.free()
    up_w.data.update()

    up_w.location = (bx, by, base_world_z)
    up_w.rotation_euler = (0.0, 0.0, yaw_rad)
    bpy.context.view_layer.update()

    top_wx = bx + dx_align * math.cos(yaw_rad) - dy_align * math.sin(yaw_rad)
    top_wy = by + dx_align * math.sin(yaw_rad) + dy_align * math.cos(yaw_rad)
    top_wz = base_world_z + h_tot
    return low_w, up_w, (top_wx, top_wy, top_wz)


def bilateral_denoise_png(path: str, sigma_spatial: float = 1.6, sigma_color: float = 0.085) -> None:
    """Fast pure-NumPy/PIL firefly-suppression + edge-preserving bilateral filter removing Cycles speckle cleanly."""
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    # Clamp single-pixel Cycles fireflies deviating >0.12 luma from 3x3 neighbor median before bilateral filter
    p1 = np.pad(arr, ((1, 1), (1, 1), (0, 0)), mode="edge")
    nbrs = np.stack([p1[dy : dy + h, dx : dx + w, :] for dy in range(3) for dx in range(3)], axis=0)
    med = np.median(nbrs, axis=0)
    arr = np.where(np.abs(arr - med) > 0.12, med, arr)

    pad = 2
    padded = np.pad(arr, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    acc = np.zeros_like(arr)
    w_sum = np.zeros((h, w, 1), dtype=np.float32)

    inv_sp2 = -0.5 / (sigma_spatial * sigma_spatial)
    inv_col2 = -0.5 / (sigma_color * sigma_color)
    for dy in range(-pad, pad + 1):
        for dx in range(-pad, pad + 1):
            sp_w = math.exp((dx * dx + dy * dy) * inv_sp2)
            nbr = padded[pad + dy : pad + dy + h, pad + dx : pad + dx + w, :]
            diff2 = np.sum((nbr - arr) ** 2, axis=2, keepdims=True)
            wt = sp_w * np.exp(diff2 * inv_col2)
            acc += nbr * wt
            w_sum += wt

    out = np.clip((acc / np.maximum(w_sum, 1e-6)) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(out).save(path)


def make_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    metallic: float = 0.0,
    rough: float = 0.65,
    subsurf: float = 0.0,
    translucent_fac: float = 0.0,
    translucent_rgb: tuple[float, float, float] | None = None,
    tex_style: str = "plain",
) -> bpy.types.Material:
    """Physically honest Cycles shader (`Emission Strength == 0.0` always; backlit warmth via Translucent+SSS)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    out_node = nt.nodes.get("Material Output")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        if subsurf > 0.0 and "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = subsurf
            if "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = (1.6, 0.72, 0.28)
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 3.2

        if tex_style in ("slate", "stone", "oak"):
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            ns = nt.nodes.new("ShaderNodeTexNoise")
            bmp = nt.nodes.new("ShaderNodeBump")
            nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
            if tex_style == "slate":
                mp.inputs["Scale"].default_value = (0.14, 0.36, 0.55)
                ns.inputs["Scale"].default_value = 0.32
                ns.inputs["Detail"].default_value = 12.0
                ns.inputs["Roughness"].default_value = 0.78
                bmp.inputs["Strength"].default_value = 0.48
                bmp.inputs["Distance"].default_value = 0.75
            elif tex_style == "stone":
                mp.inputs["Scale"].default_value = (0.04, 0.04, 0.36)
                ns.inputs["Scale"].default_value = 0.28
                ns.inputs["Detail"].default_value = 6.0
                ns.inputs["Roughness"].default_value = 0.62
                bmp.inputs["Strength"].default_value = 0.10
                bmp.inputs["Distance"].default_value = 0.18
            else:
                mp.inputs["Scale"].default_value = (0.03, 0.28, 0.18)
                ns.inputs["Scale"].default_value = 0.12
                ns.inputs["Detail"].default_value = 4.0
                ns.inputs["Roughness"].default_value = 0.50
                bmp.inputs["Strength"].default_value = 0.03
                bmp.inputs["Distance"].default_value = 0.10
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            c_dark = tuple(max(0.0, v * (0.91 if tex_style == "stone" else (0.90 if tex_style == "oak" else 0.78))) for v in rgba[:3]) + (1.0,)
            c_light = tuple(min(1.0, v * (1.06 if tex_style == "stone" else (1.08 if tex_style == "oak" else 1.16))) for v in rgba[:3]) + (1.0,)
            ramp.color_ramp.elements[0].position = 0.30
            ramp.color_ramp.elements[0].color = c_dark
            ramp.color_ramp.elements[1].position = 0.72
            ramp.color_ramp.elements[1].color = c_light
            nt.links.new(ns.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

        if translucent_fac > 0.0 and out_node is not None:
            tr_bsdf = nt.nodes.new("ShaderNodeBsdfTranslucent")
            tr_col = translucent_rgb if translucent_rgb is not None else rgba[:3]
            tr_bsdf.inputs["Color"].default_value = (*tr_col, 1.0)
            sh_mix = nt.nodes.new("ShaderNodeMixShader")
            sh_mix.inputs["Fac"].default_value = translucent_fac
            nt.links.new(bsdf.outputs["BSDF"], sh_mix.inputs[1])
            nt.links.new(tr_bsdf.outputs["BSDF"], sh_mix.inputs[2])
            nt.links.new(sh_mix.outputs["Shader"], out_node.inputs["Surface"])
    return mat


def main() -> None:
    global OUT_DIR, PREVIEW_DIR
    for a_i, a_v in enumerate(sys.argv):
        if a_v == "--out-dir" and a_i + 1 < len(sys.argv):
            OUT_DIR = os.path.abspath(sys.argv[a_i + 1])
            PREVIEW_DIR = os.path.join(OUT_DIR, "previews")
    os.makedirs(OUT_DIR, exist_ok=True)
    if "--audit-only" not in sys.argv:
        os.makedirs(PREVIEW_DIR, exist_ok=True)
    reset_scene()

    tray, dock_print, dock_vis, tray_checks = build_slate_tray_and_dock_clean()

    # Karesansui Stratified Triad (`Ten-Chi-Jin` Sculptural Proportions — C1 river-slate curve, clear asymmetric cantilevers!):
    # 1) Shila-1 Broad Horizontal River-Basalt Slab (`~97 x 69 x 32 mm`, h=32 -> 3.03:1 horizontal ratio!)
    # 2) Shila-2 Contrasting Offset Cantilevered Slate (`~75 x 53 x 31 mm`, offset right +7.0 mm!)
    # 3) Shila-3 Upright Tapered Crown Monolith (`~44 x 36 x 46 mm`, standing skyward apex!)
    s1_low, s1_up, s1_vis, t1_x, t1_y = build_pebble_halves_and_visual(
        "shila_1", rx_bot=43.8, ry_bot=30.2, rx_eq=48.5, ry_eq=34.4, rx_top=43.5, ry_top=30.0,
        cx_eq_shift=-4.0, cy_eq_shift=1.3, skew_x=-1.8, skew_y=0.6,
        h_low=16.5, h_main_up=15.5, r_seam=28.0, asym_amp=0.064, phase=0.35, has_top_port=True, strata_amp=0.34, super_p=0.92,
    )
    s2_low, s2_up, s2_vis, t2_x, t2_y = build_pebble_halves_and_visual(
        "shila_2", rx_bot=33.4, ry_bot=22.4, rx_eq=37.2, ry_eq=26.2, rx_top=33.2, ry_top=22.2,
        cx_eq_shift=4.8, cy_eq_shift=-1.4, skew_x=2.1, skew_y=-0.7,
        h_low=15.8, h_main_up=15.2, r_seam=21.8, asym_amp=0.068, phase=2.45, has_top_port=True, strata_amp=0.30, super_p=0.90,
    )
    s3_low, s3_up, s3_vis, t3_x, t3_y = build_pebble_halves_and_visual(
        "shila_3", rx_bot=18.0, ry_bot=14.6, rx_eq=22.0, ry_eq=17.6, rx_top=12.0, ry_top=9.8,
        cx_eq_shift=-2.0, cy_eq_shift=0.8, skew_x=-0.9, skew_y=0.35,
        h_low=15.5, h_main_up=30.5, r_seam=15.4, asym_amp=0.060, phase=1.15, has_top_port=False, strata_amp=0.26, super_p=0.88,
    )

    all_parts = [
        (tray, "slate_plinth_base.stl"),
        (dock_print, "cairn_dock_saddle.stl"),
        (s1_low, "shila_1_lower.stl"),
        (s1_up, "shila_1_upper.stl"),
        (s2_low, "shila_2_lower.stl"),
        (s2_up, "shila_2_upper.stl"),
        (s3_low, "shila_3_lower.stl"),
        (s3_up, "shila_3_upper.stl"),
    ]

    audits = []
    for obj, fname in all_parts:
        audits.append(audit_mesh(obj))
        export_stl(obj, fname)
    assembled_model = build_assembled_bed_model(all_parts)
    audits.append(audit_mesh(assembled_model))
    export_stl(assembled_model, "model.stl")
    bpy.data.objects.remove(assembled_model, do_unlink=True)

    checks: list[tuple[str, float]] = list(tray_checks)
    dock_z_top = DOCK_Z_TOP
    s1l, s1u, p1_top = assemble_stone_in_world(s1_low, s1_up, 16.5, 18.4, t1_x, t1_y, 0.0, 0.0, (DOCK_X, DOCK_Y), dock_z_top + 0.04, yaw_rad=math.radians(6.0))
    s2l, s2u, p2_top = assemble_stone_in_world(s2_low, s2_up, 15.8, 18.1, t2_x, t2_y, 0.0, 0.0, (p1_top[0], p1_top[1]), p1_top[2] + 0.04, yaw_rad=math.radians(-32.0))
    s3l, s3u, p3_top = assemble_stone_in_world(s3_low, s3_up, 15.5, 30.5, t3_x, t3_y, 0.0, 0.0, (p2_top[0], p2_top[1]), p2_top[2] + 0.04, yaw_rad=math.radians(42.0), is_upright_dome=True)

    checks.append(("shila_1_lower ∩ shila_1_upper", exact_overlap_mm3(s1l, s1u)))
    checks.append(("shila_2_lower ∩ shila_2_upper", exact_overlap_mm3(s2l, s2u)))
    checks.append(("shila_3_lower ∩ shila_3_upper", exact_overlap_mm3(s3l, s3u)))
    checks.append(("shila_1_upper ∩ shila_2_lower", exact_overlap_mm3(s1u, s2l)))
    checks.append(("shila_2_upper ∩ shila_3_lower", exact_overlap_mm3(s2u, s3l)))
    checks.append(("slate_plinth_base ∩ shila_1_lower", exact_overlap_mm3(tray, s1l)))

    for c_name, (cx, cy, cz), obj_low, obj_up in [
        ("Dock_NylonShearCollar", (DOCK_X, DOCK_Y, dock_z_top), dock_vis, s1l),
        ("S1Top_NylonShearCollar", p1_top, s1u, s2l),
        ("S2Top_NylonShearCollar", p2_top, s2u, s3l),
    ]:
        collar = make_annular_shell(
            f"Ref_{c_name}",
            [circle_loop(5.60, cz - 1.15, 36, cx, cy), circle_loop(5.60, cz + 1.00, 36, cx, cy)],
            [circle_loop(4.30, cz - 1.15, 36, cx, cy), circle_loop(4.30, cz + 1.00, 36, cx, cy)],
        )
        checks.append((f"{c_name} ∩ mating_ports", exact_overlap_mm3(obj_low, collar) + exact_overlap_mm3(obj_up, collar)))
        bpy.data.objects.remove(collar, do_unlink=True)

    s1_mid_x, s1_mid_y = 0.5 * (DOCK_X + p1_top[0]), 0.5 * (DOCK_Y + p1_top[1])
    s1_cap = cyl_solid("RefS1_Supercap4F_9_5mm", 10.50, 10.50, dock_z_top + 10.10, dock_z_top + 19.60, s1_mid_x, s1_mid_y, 32)
    s1_led = cyl_solid("RefS1_LedBoard16mm", 8.0, 8.0, dock_z_top + 19.80, dock_z_top + 21.30, s1_mid_x, s1_mid_y, 32)
    s1_mag = make_annular_shell(
        "RefS1_MagN52",
        [circle_loop(10.0, dock_z_top + 1.15, 48, DOCK_X, DOCK_Y), circle_loop(10.0, dock_z_top + 4.15, 48, DOCK_X, DOCK_Y)],
        [circle_loop(6.0, dock_z_top + 1.15, 48, DOCK_X, DOCK_Y), circle_loop(6.0, dock_z_top + 4.15, 48, DOCK_X, DOCK_Y)],
    )
    checks.append(("shila_1 ∩ 4F_supercap_21x9_5", exact_overlap_mm3(s1l, s1_cap) + exact_overlap_mm3(s1u, s1_cap)))
    checks.append(("shila_1 ∩ led_2200k_16mm_disc", exact_overlap_mm3(s1l, s1_led) + exact_overlap_mm3(s1u, s1_led)))
    checks.append(("shila_1_lower ∩ n52_ring_magnet", exact_overlap_mm3(s1l, s1_mag)))

    s2_mid_x, s2_mid_y = 0.5 * (p1_top[0] + p2_top[0]), 0.5 * (p1_top[1] + p2_top[1])
    s2_cap = cyl_solid("RefS2_Supercap4F_9_5mm", 10.50, 10.50, p1_top[2] + 10.10, p1_top[2] + 19.60, s2_mid_x, s2_mid_y, 32)
    s2_led = cyl_solid("RefS2_LedBoard16mm", 8.0, 8.0, p1_top[2] + 19.80, p1_top[2] + 21.30, s2_mid_x, s2_mid_y, 32)
    checks.append(("shila_2 ∩ 4F_supercap_21x9_5", exact_overlap_mm3(s2l, s2_cap) + exact_overlap_mm3(s2u, s2_cap)))
    checks.append(("shila_2 ∩ led_2200k_16mm_disc", exact_overlap_mm3(s2l, s2_led) + exact_overlap_mm3(s2u, s2_led)))

    yaw3 = math.radians(38.0)
    s3_eq_lx, s3_eq_ly = -1.7, 0.8
    s3_eq_wx = p2_top[0] + s3_eq_lx * math.cos(yaw3) - s3_eq_ly * math.sin(yaw3)
    s3_eq_wy = p2_top[1] + s3_eq_lx * math.sin(yaw3) + s3_eq_ly * math.cos(yaw3)
    s3_mid_x = 0.5 * (p2_top[0] + s3_eq_wx)
    s3_mid_y = 0.5 * (p2_top[1] + s3_eq_wy)
    s3_cap = cyl_solid("RefS3_Supercap4F_9_5mm", 10.50, 10.50, p2_top[2] + 10.10, p2_top[2] + 19.60, s3_mid_x, s3_mid_y, 32)
    s3_led = cyl_solid("RefS3_LedBoard16mm", 8.0, 8.0, p2_top[2] + 19.80, p2_top[2] + 21.30, s3_eq_wx, s3_eq_wy, 32)
    checks.append(("shila_3 ∩ 4F_supercap_21x9_5", exact_overlap_mm3(s3l, s3_cap) + exact_overlap_mm3(s3u, s3_cap)))
    checks.append(("shila_3 ∩ led_2200k_16mm_disc", exact_overlap_mm3(s3l, s3_led) + exact_overlap_mm3(s3u, s3_led)))

    tag_ref = box_solid("RefUnderGiftTag", -14.0, 14.0, -50.45, -45.05, 0.05, 2.55)
    checks.append(("slate_plinth_base ∩ under_gift_tag_insert", exact_overlap_mm3(tray, tag_ref)))

    for tmp in (s1_cap, s1_led, s1_mag, s2_cap, s2_led, s3_cap, s3_led, tag_ref):
        bpy.data.objects.remove(tmp, do_unlink=True)

    # Full 160.0 x 150.0 x 94.0 mm (0.4512 kg raw / `16x15x10 cm = 0.4800 kg ceil_cm <= 0.500 kg` Shiprocket slab) E-flute Carton
    def place_in_carton(src: bpy.types.Object, label: str, slot_x: float, slot_y: float, slot_z: float, rot_z_deg: float = 0.0) -> bpy.types.Object:
        cp = src.copy()
        cp.data = src.data.copy()
        cp.name = f"Pack_{label}"
        bpy.context.collection.objects.link(cp)
        bm_p = bmesh.new()
        bm_p.from_mesh(cp.data)
        ang = math.radians(rot_z_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        for v in bm_p.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            v.co.x = x * ca - y * sa
            v.co.y = x * sa + y * ca
        xs = [v.co.x for v in bm_p.verts]
        ys = [v.co.y for v in bm_p.verts]
        zs = [v.co.z for v in bm_p.verts]
        cx0, cy0, z0 = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
        for v in bm_p.verts:
            v.co.x += slot_x - cx0
            v.co.y += slot_y - cy0
            v.co.z += slot_z - z0
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces[:])
        bm_p.to_mesh(cp.data)
        bm_p.free()
        cp.data.update()
        return cp

    carton_walls = [
        box_solid("CartonWall_Bottom", -80.0, 80.0, -75.0, 75.0, 0.0, 2.5),
        box_solid("CartonWall_Top", -80.0, 80.0, -75.0, 75.0, 91.5, 94.0),
        box_solid("CartonWall_West", -80.0, -77.5, -72.5, 72.5, 2.5, 91.5),
        box_solid("CartonWall_East", 77.5, 80.0, -72.5, 72.5, 2.5, 91.5),
        box_solid("CartonWall_South", -80.0, 80.0, -75.0, -72.5, 2.5, 91.5),
        box_solid("CartonWall_North", -80.0, 80.0, 72.5, 75.0, 2.5, 91.5),
    ]
    carton_outer = box_solid("CartonOuterDisplay", -80.0, 80.0, -75.0, 75.0, 0.0, 94.0)
    carton_inner_void = box_solid("CartonInnerVoid", -77.49, 77.49, -72.49, 72.49, 2.51, 95.0)
    apply_bool(carton_outer, carton_inner_void, "DIFFERENCE")

    p_plinth = place_in_carton(tray, "slate_plinth_base", -19.0, 0.0, 3.2)
    p_pouch = box_solid("Pack_hw_usbc_pouch", 45.0, 73.0, -50.0, 10.0, 3.2, 27.2)
    p_tag = box_solid("Pack_custom_tag", 56.0, 61.4, 24.0, 52.0, 3.2, 6.4)
    p_slate = box_solid("Pack_slate_epe_pouch", -72.0, 34.0, -53.0, 53.0, 18.0, 27.0)
    p_s1l = place_in_carton(s1_low, "shila_1_lower", -27.5, -36.5, 30.2)
    p_s1u = place_in_carton(s1_up, "shila_1_upper", -27.5, 36.5, 30.2)
    p_s3l = place_in_carton(s3_low, "shila_3_lower", 51.2, 0.0, 30.2)
    p_dock = place_in_carton(dock_print, "cairn_dock_saddle", -50.0, -30.0, 52.4)
    p_s3u = place_in_carton(s3_up, "shila_3_upper", -50.0, 42.0, 52.4)
    p_s2l = place_in_carton(s2_low, "shila_2_lower", 28.5, -36.0, 52.4)
    p_s2u = place_in_carton(s2_up, "shila_2_upper", 28.5, 36.0, 52.4)

    carton_dividers = [
        box_solid("CartonDiv_L1_BayX", 39.5, 41.5, -72.3, 72.3, 2.6, 28.0),
        box_solid("CartonDiv_L1_TagSepY", 41.7, 77.3, 15.5, 17.5, 2.6, 28.0),
        box_solid("CartonDiv_MidShelf", -77.3, 77.3, -72.3, 72.3, 28.3, 29.8),
        box_solid("CartonDiv_L3_LongX", 23.0, 25.0, -72.3, 72.3, 30.0, 49.8),
        box_solid("CartonDiv_L3_LeftY", -77.3, 22.8, -1.0, 1.0, 30.0, 49.8),
        box_solid("CartonDiv_TopShelf", -77.3, 77.3, -72.3, 72.3, 50.5, 52.0),
        box_solid("CartonDiv_L4_LongX", -22.5, -20.5, -72.3, 72.3, 52.2, 87.8),
        box_solid("CartonDiv_L4_LeftY", -77.3, -22.7, 13.0, 15.0, 52.2, 87.8),
        box_solid("CartonDiv_L4_RightY", -20.3, 77.3, -1.5, 0.5, 52.2, 87.8),
        box_solid("CartonDiv_LidPad", -77.3, 77.3, -72.3, 72.3, 88.2, 89.7),
    ]

    pack_objs = [p_plinth, p_pouch, p_tag, p_slate, p_s1l, p_s1u, p_s3l, p_dock, p_s3u, p_s2l, p_s2u]
    all_pack_and_divs = pack_objs + carton_dividers
    for pobj in all_pack_and_divs:
        wall_hit = sum(exact_overlap_mm3(cw, pobj) for cw in carton_walls)
        checks.append((f"carton_walls_6x ∩ {pobj.name}", wall_hit))
    for cw in carton_walls:
        bpy.data.objects.remove(cw, do_unlink=True)
    for i_p in range(len(all_pack_and_divs)):
        for j_p in range(i_p + 1, len(all_pack_and_divs)):
            checks.append((f"{all_pack_and_divs[i_p].name} ∩ {all_pack_and_divs[j_p].name}", exact_overlap_mm3(all_pack_and_divs[i_p], all_pack_and_divs[j_p])))

    for pair_name, vol in checks:
        assert vol < 1e-4, f"COLLISION DETECTED: {pair_name} = {vol:.6f} mm^3"

    node_id = "254"
    parent_node_id = "250"
    for a_i, a_v in enumerate(sys.argv):
        if a_v == "--node-id" and a_i + 1 < len(sys.argv):
            node_id = sys.argv[a_i + 1]
        elif a_v == "--parent-id" and a_i + 1 < len(sys.argv):
            parent_node_id = sys.argv[a_i + 1]

    summary = {
        "mcts_node_id": node_id,
        "parent_node_id": parent_node_id,
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "all_watertight_on_export": all(m["nm"] == 0 and m["bd"] == 0 and m["dg"] == 0 for m in audits),
        "meshes": audits,
        "collision_pairs_checked": len(checks),
        "max_collision_mm3": round(max(v for _, v in checks), 6),
        "collisions": [{"pair": p, "overlap_mm3": round(v, 6)} for p, v in checks],
    }
    with open(os.path.join(OUT_DIR, "build_audit_report.json"), "w", encoding="utf-8") as rf:
        json.dump(summary, rf, indent=2)

    batch_recipe = {
        "mcts_node_id": node_id,
        "parent_node_id": parent_node_id,
        "printer": "Bambu Lab A1 (256x256x256 mm, 0.40 mm nozzle, 0.20 mm Standard layer)",
        "zero_ams_spools": 3,
        "catalog_spool_hexes": {"Charcoal Slate (#3A3F45)": "charcoal-slate", "Warm Sand (#D8CFC2)": "warm-sand", "Matte Cream (#F2EAD8)": "matte-cream"},
        "brim_mm_all_plates": 0.0,
        "supports_required": False,
        "carton_mm": [160.0, 150.0, 94.0],
        "carton_volumetric_kg": 0.4512,
        "carton_volumetric_kg_ceil_cm": 0.4800,
        "plates": [
            {
                "plate": "Plate1_CharcoalSlate_Plinth_4Up",
                "spool": "Charcoal Slate (#3A3F45)",
                "units_per_plate": 4,
                "parts": ["4x slate_plinth_base"],
                "z_height_mm": 13.6,
                "z_layers_020mm": 68,
                "plate_swap_per_unit": 0.25,
            },
            {
                "plate": "Plate2_CharcoalSlate_DockSaddle_8Up_SafeMargin",
                "spool": "Charcoal Slate (#3A3F45)",
                "units_per_plate": 8,
                "parts": ["8x cairn_dock_saddle"],
                "z_height_mm": 15.6,
                "z_layers_020mm": 78,
                "plate_swap_per_unit": 0.125,
            },
            {
                "plate": "Plate3_WarmSand_Shila1Shells_6Up",
                "spool": "Warm Sand (#D8CFC2)",
                "units_per_plate": 3,
                "parts": ["3x shila_1_lower", "3x shila_1_upper"],
                "z_height_mm": 18.4,
                "z_layers_020mm": 92,
                "plate_swap_per_unit": 0.333,
            },
            {
                "plate": "Plate4_MatteCream_Shila2Shells_12Up",
                "spool": "Matte Cream (#F2EAD8)",
                "units_per_plate": 6,
                "parts": ["6x shila_2_lower", "6x shila_2_upper (3x4 grid)"],
                "z_height_mm": 18.1,
                "z_layers_020mm": 91,
                "plate_swap_per_unit": 0.167,
            },
            {
                "plate": "Plate5_WarmSand_Shila3Shells_20Up",
                "spool": "Warm Sand (#D8CFC2)",
                "units_per_plate": 10,
                "parts": ["10x shila_3_lower", "10x shila_3_upper (4x5 grid)"],
                "z_height_mm": 30.5,
                "z_layers_020mm": 153,
                "plate_swap_per_unit": 0.10,
            },
            {
                "plate": "Plate6_WarmSand_GiftPlaques_72Up",
                "spool": "Warm Sand (#D8CFC2)",
                "units_per_plate": 72,
                "parts": ["36x orders/shila_tag_blr26", "36x orders/shila_tag_shanti"],
                "z_height_mm": 3.2,
                "z_layers_020mm": 16,
                "plate_swap_per_unit": 0.014,
            },
        ],
        "swaps_per_unit_core_5plates": 0.975,
        "swaps_per_unit_incl_gift_plate": 0.989,
        "craft_assembly_mins": 7.0,
        "total_human_mins_per_unit": 9.93,
    }
    with open(os.path.join(OUT_DIR, "a1_batch_recipe.json"), "w", encoding="utf-8") as bf:
        json.dump(batch_recipe, bf, indent=2)

    if "--audit-only" in sys.argv or "--skip-renders" in sys.argv:
        print("SHILA_AUDIT_ONLY_SUMMARY:" + json.dumps(summary, indent=2))
        return

    # --- Honest Rendering (ZERO fake emission shaders, ZERO 4th duplicate ghost stone!) ---
    for obj, _ in all_parts:
        obj.hide_render = True
    for o in (s1l, s1u, s2l, s2u, s3l, s3u, carton_outer, *pack_objs, *carton_dividers):
        o.hide_render = True

    dock_vis.hide_render = False
    slate_vis = box_solid("RenderNaturalBlackSlate", -50.0, 50.0, SLATE_Y_CTR - 50.0, SLATE_Y_CTR + 50.0, SLATE_Z0 + 0.05, SLATE_Z0 + 5.05)
    brass_btn_vis = cyl_solid("RenderBrassTouchCap", 5.0, 5.0, 11.55, 13.75, TOUCH_X, TOUCH_Y, 48)
    tray_vis = tray.copy()
    tray_vis.data = tray.data.copy()
    tray_vis.hide_render = False
    bpy.context.collection.objects.link(tray_vis)

    seam_rings_vis = []
    for s_idx, (sx, sy, sz) in enumerate([(DOCK_X, DOCK_Y, dock_z_top - 0.1), (p1_top[0], p1_top[1], p1_top[2] - 0.1), (p2_top[0], p2_top[1], p2_top[2] - 0.1)]):
        sr = make_annular_shell(
            f"RenderBrassSeamRing_{s_idx}",
            [circle_loop(12.2, sz, 48, sx, sy), circle_loop(12.2, sz + 0.35, 48, sx, sy)],
            [circle_loop(7.2, sz, 48, sx, sy), circle_loop(7.2, sz + 0.35, 48, sx, sy)],
        )
        seam_rings_vis.append(sr)

    # Stacked 3-Stone Karesansui Triad in Daylight Hero (`NO 4th duplicate pebble!`)
    s1_vis.location = (DOCK_X, DOCK_Y, dock_z_top + 0.04)
    s1_vis.rotation_euler = (0.0, 0.0, math.radians(6.0))
    s2_vis.location = (p1_top[0], p1_top[1], p1_top[2] + 0.04)
    s2_vis.rotation_euler = (0.0, 0.0, math.radians(-32.0))
    s3_vis.location = (p2_top[0], p2_top[1], p2_top[2] + 0.04)
    s3_vis.rotation_euler = (0.0, 0.0, math.radians(42.0))
    for v_o in (s1_vis, s2_vis, s3_vis):
        v_o.hide_render = False

    floor = box_solid("OakStudioDesk", -420.0, 420.0, -340.0, 260.0, -2.0, -0.02)
    bm_cyc = bmesh.new()
    cyc_prof = [(90.0, -0.04), (240.0, 12.0), (320.0, 75.0), (360.0, 190.0), (370.0, 340.0)]
    v_left = [bm_cyc.verts.new((-500.0, y, z)) for y, z in cyc_prof]
    v_right = [bm_cyc.verts.new((500.0, y, z)) for y, z in cyc_prof]
    for i in range(len(cyc_prof) - 1):
        bm_cyc.faces.new((v_left[i], v_right[i], v_right[i + 1], v_left[i + 1]))
    cyc_mesh = bpy.data.meshes.new("StageCycSweep")
    bm_cyc.to_mesh(cyc_mesh)
    bm_cyc.free()
    cyc_obj = bpy.data.objects.new("StageCycSweep", cyc_mesh)
    bpy.context.collection.objects.link(cyc_obj)
    for p in cyc_obj.data.polygons:
        p.use_smooth = True

    m_charcoal = make_mat("MatteCharcoalSlateTray", (0.044, 0.048, 0.055, 1.0), 0.0, 0.72)
    m_slate = make_mat("HonedNaturalBlackSlate", (0.030, 0.034, 0.040, 1.0), 0.0, 0.42, tex_style="slate")
    m_brass = make_mat("BrushedChampagneBrass", (0.88, 0.72, 0.36, 1.0), 0.90, 0.22)
    m_alabaster = make_mat("MatteCreamStone", (0.95, 0.91, 0.83, 1.0), 0.0, 0.78, subsurf=0.36, translucent_fac=0.38, translucent_rgb=(1.0, 0.76, 0.46), tex_style="stone")
    m_sandstone = make_mat("WarmSandRiverStone", (0.60, 0.49, 0.38, 1.0), 0.0, 0.84, subsurf=0.26, translucent_fac=0.32, translucent_rgb=(0.95, 0.56, 0.24), tex_style="stone")
    m_oak = make_mat("WarmOakStudioDesk", (0.42, 0.30, 0.20, 1.0), 0.0, 0.68, tex_style="oak")
    m_cyc = make_mat("StudioPlasterCyc", (0.78, 0.77, 0.75, 1.0), 0.0, 0.92)

    tray_vis.data.materials.append(m_charcoal)
    dock_vis.data.materials.append(m_charcoal)
    slate_vis.data.materials.append(m_slate)
    brass_btn_vis.data.materials.append(m_brass)
    for sr in seam_rings_vis:
        sr.data.materials.append(m_brass)
    s1_vis.data.materials.append(m_sandstone)
    s2_vis.data.materials.append(m_alabaster)
    s3_vis.data.materials.append(m_sandstone)
    floor.data.materials.append(m_oak)
    cyc_obj.data.materials.append(m_cyc)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "model.blend"))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.008
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 1.5
    scene.cycles.samples = 192
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 810
    scene.world = bpy.data.worlds.new("StudioWorld")

    key_data = bpy.data.lights.new("KeyLight", type="AREA")
    key_data.size = 340.0
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    bpy.context.collection.objects.link(key_obj)

    rim_data = bpy.data.lights.new("RimLight", type="AREA")
    rim_data.size = 260.0
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    bpy.context.collection.objects.link(rim_obj)

    cam_data = bpy.data.cameras.new("HeroCam")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.location = (82.0, -390.0, 146.0)
    cam_obj.rotation_euler = (Vector((0.0, 0.0, 66.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    # --- Render 1: Daylight Studio (LED-OFF, Solo 3-Stone Balanced Triad on Proud Black Slate) ---
    bg_node = scene.world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.76, 0.78, 0.80, 1.0)
        bg_node.inputs["Strength"].default_value = 0.95
    key_data.energy = 260000.0
    key_data.color = (1.0, 0.98, 0.94)
    key_obj.location = (-210.0, -300.0, 320.0)
    key_obj.rotation_euler = (Vector((0.0, 0.0, 45.0)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()
    rim_data.energy = 140000.0
    rim_data.color = (0.90, 0.94, 1.0)
    rim_obj.location = (220.0, 170.0, 240.0)
    rim_obj.rotation_euler = (Vector((0.0, 0.0, 45.0)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()

    day_path = os.path.join(PREVIEW_DIR, "shila_daylight_hero.png")
    scene.render.filepath = day_path
    bpy.ops.render.render(write_still=True)
    bilateral_denoise_png(day_path)

    # --- Render 2: Honest Twilight Ember Glow (`Emission == 0.0`, real Shila-3 moved onto front-right slate corner -> 0 duplicate 4th pebble!) ---
    s3_vis.location = (27.5, -27.5, SLATE_Z0 + 5.08)
    s3_vis.rotation_euler = (0.0, 0.0, math.radians(-24.0))
    seam_rings_vis[2].hide_render = True

    ember_lights = []
    for l_idx, (lx, ly, lz, pwr) in enumerate([
        (s1_mid_x, s1_mid_y, dock_z_top + 16.5, 92000.0),
        (s2_mid_x, s2_mid_y, p1_top[2] + 15.0, 108000.0),
        (27.5, -27.5, SLATE_Z0 + 5.08 + 18.0, 76000.0),
    ]):
        ld = bpy.data.lights.new(f"EmberPoint_{l_idx}", type="POINT")
        ld.energy = pwr
        ld.color = (1.0, 0.48, 0.14)
        ld.shadow_soft_size = 6.5
        lo = bpy.data.objects.new(f"EmberPoint_{l_idx}", ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (lx, ly, lz)
        ember_lights.append(lo)

    m_cyc_night = make_mat("TwilightPlasterCyc", (0.045, 0.062, 0.105, 1.0), 0.0, 0.94)
    cyc_obj.data.materials[0] = m_cyc_night
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.055, 0.075, 0.125, 1.0)
        bg_node.inputs["Strength"].default_value = 0.44
    key_data.energy = 78000.0
    key_data.color = (0.74, 0.83, 1.0)
    rim_data.energy = 72000.0
    scene.cycles.samples = 384
    scene.cycles.adaptive_threshold = 0.004
    scene.cycles.sample_clamp_indirect = 1.2
    cam_obj.location = (78.0, -340.0, 132.0)
    cam_obj.rotation_euler = (Vector((4.0, -4.0, 48.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    night_path = os.path.join(PREVIEW_DIR, "shila_twilight_glow.png")
    scene.render.filepath = night_path
    bpy.ops.render.render(write_still=True)
    bilateral_denoise_png(night_path)

    # --- Render 3: Clean 8-STL Print-Bed Orientation Diagnostic Sheet ---
    for o in (tray_vis, dock_vis, slate_vis, brass_btn_vis, cyc_obj, s1_vis, s2_vis, s3_vis, *seam_rings_vis, *ember_lights):
        o.hide_render = True

    diag_copies = []
    offsets = [(-175, 45), (-55, 45), (55, 45), (155, 45), (-135, -65), (-45, -65), (45, -65), (135, -65)]
    for (part_obj, _), (ox, oy) in zip(all_parts, offsets):
        dc = part_obj.copy()
        dc.data = part_obj.data.copy()
        dc.hide_render = False
        dc.location = (ox, oy, 0.0)
        bpy.context.collection.objects.link(dc)
        if dc.data.materials:
            dc.data.materials.clear()
        dc.data.materials.append(m_charcoal if "slate" in part_obj.name or "dock" in part_obj.name else (m_sandstone if "shila_1" in part_obj.name or "shila_3" in part_obj.name else m_alabaster))
        diag_copies.append(dc)

    if bg_node:
        bg_node.inputs["Color"].default_value = (0.80, 0.82, 0.85, 1.0)
        bg_node.inputs["Strength"].default_value = 1.0
    key_data.energy = 260000.0
    key_data.color = (1.0, 0.98, 0.94)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 500.0
    cam_obj.location = (-10.0, -320.0, 340.0)
    cam_obj.rotation_euler = (Vector((-10.0, 0.0, 0.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.cycles.samples = 48
    scene.cycles.adaptive_threshold = 0.02

    diag_path = os.path.join(PREVIEW_DIR, "diagnostic_views.png")
    scene.render.filepath = diag_path
    bpy.ops.render.render(write_still=True)
    bilateral_denoise_png(diag_path)

    # --- Render 4: 160x150x94mm (`0.480 kg ceil_cm <= 0.500 kg`) Carton Pack Cutaway ---
    for dc in diag_copies:
        dc.hide_render = True
    m_kraft = make_mat("CorrugatedKraftCarton", (0.58, 0.44, 0.30, 1.0), 0.0, 0.85, tex_style="oak")
    m_epe = make_mat("EpeFoamSleeve", (0.86, 0.88, 0.90, 1.0), 0.0, 0.88)
    m_pouch = make_mat("KraftHardwarePouch", (0.38, 0.28, 0.18, 1.0), 0.0, 0.82)

    carton_cut = carton_outer.copy()
    carton_cut.data = carton_outer.data.copy()
    bpy.context.collection.objects.link(carton_cut)
    # Cut ONLY South/East upper carton panels down to an 18mm base tray rim so full-height West (-X) & North (+Y) walls enclose every packed item cleanly!
    cut_front = box_solid("CartonFrontWindowCut", -76.8, 84.0, -79.0, 71.8, 18.0, 96.0)
    apply_bool(carton_cut, cut_front, "DIFFERENCE")
    carton_cut.hide_render = False
    carton_cut.data.materials.append(m_kraft)

    m_epe_div = make_mat("EpeFoamDivider", (0.85, 0.88, 0.91, 1.0), 0.0, 0.84)
    m_epe_shelf = make_mat("EpeFoamShelfTranslucent", (0.88, 0.91, 0.94, 1.0), 0.0, 0.65)
    sb_shelf = m_epe_shelf.node_tree.nodes.get("Principled BSDF")
    if sb_shelf and "Alpha" in sb_shelf.inputs:
        sb_shelf.inputs["Alpha"].default_value = 0.55
    for dobj in carton_dividers:
        if "LidPad" in dobj.name:
            continue
        dobj.hide_render = False
        if dobj.data.materials:
            dobj.data.materials.clear()
        dobj.data.materials.append(m_epe_shelf if ("MidShelf" in dobj.name or "TopShelf" in dobj.name) else m_epe_div)

    scene.cycles.samples = 112
    scene.cycles.adaptive_threshold = 0.01

    for pobj in pack_objs:
        pobj.hide_render = False
        if pobj.data.materials:
            pobj.data.materials.clear()
        if "slate_epe" in pobj.name:
            pobj.data.materials.append(m_epe)
        elif "hw_usbc" in pobj.name:
            pobj.data.materials.append(m_pouch)
        elif "slate_plinth" in pobj.name or "dock" in pobj.name:
            pobj.data.materials.append(m_charcoal)
        elif "shila_1" in pobj.name or "shila_3" in pobj.name or "custom_tag" in pobj.name:
            pobj.data.materials.append(m_sandstone)
        else:
            pobj.data.materials.append(m_alabaster)

    cam_data.type = "PERSP"
    cam_data.lens = 42.0
    cam_obj.location = (180.0, -230.0, 215.0)
    cam_obj.rotation_euler = (Vector((0.0, 0.0, 42.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    carton_path = os.path.join(PREVIEW_DIR, "carton_pack_view.png")
    scene.render.filepath = carton_path
    bpy.ops.render.render(write_still=True)
    bilateral_denoise_png(carton_path)

    summary = {
        "mcts_node_id": node_id,
        "parent_node_id": parent_node_id,
        "meshes": audits,
        "collision_pairs_checked": len(checks),
        "max_collision_mm3": round(max(v for _, v in checks), 6),
        "collisions": [{"pair": p, "overlap_mm3": round(v, 6)} for p, v in checks],
    }
    print("SHILA_BUILD_SUMMARY:" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
