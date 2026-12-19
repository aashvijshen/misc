#!/usr/bin/env python3
"""Venera Monument #02: Kyoto 5-Tier Pagoda (Gojunoto) — v3.0 True Upright Sori & Kudari-mune Masterpiece.
Headless Blender 5.0+ Parametric Architectural CAD Builder, Mandatory Maker's Mark Integrator,
Strict Manifold / Floating-Island / Overhang / Bridge / EXACT Boolean Collision Auditor & Cycles Renderer.

Authentic 3-Tone + Warm-Ivory Zero-Support Architecture (15 Unique Parametric STLs / 38 Printed Instances):
  1. `pagoda_plinth_base.stl`   (Dark Walnut PLA)   — Sleek gallery 118x118x13 mm beveled octagonal plinth w/
                                                      Ø39.8 mm LED tealight well, Ø26 mm switch port, rear 45° USB slot
                                                      & 3 concealed top-fill ballast wells
  2. `pagoda_stone_base.stl`    (Kyoto Granite PLA) — 3-tier molded Kidan stone foundation w/ staggered running-bond
                                                      ashlar blocks, front 5-step temple staircase & proud Rear (+Y)
                                                      `cartouche` Maker's Mark tablet (`tools/maker_mark.py`)
  3-7. `pagoda_story_1..5.stl`  (Roasted Cedar PLA) — 5 tapered 3-bay (San-ken) timber stories featuring:
                                                      • Open vertical-baluster Koran verandahs w/ crossed protruding corners
                                                      • True multi-pane Kumiko Shoji lattice grids (<= 3.4 mm bridges!)
                                                      • Corbelled Tokyou / Daito / Hijiki eaves bracket gallery
                                                      • Integral top lugs & 45° peaked underside sockets (ZERO loose pins!)
  8-12. `pagoda_roof_1..5.stl`  (Charcoal/Bronze)   — 5 wide low-slung TRUE UPWARD-BENDING Sori Kawara roofs printed
                                                      UPRIGHT at 0.08 mm Extra Fine (0° top overhang, <=59.5° shadowed
                                                      Taruki rafter soffit -> >=68% overlap, ZERO supports!):
                                                      • Genuine swan-neck upward-curling flying corners (+5.3 mm lift!)
                                                      • 4 bold multi-tiered raised Kudari-mune diagonal hip ridge beams
                                                        w/ Noshigawara ledges, Kanmurigawara crests & upturned Onigawara
                                                        corner end-finials!
                                                      • Deep semicircular Kawara barrel tiles, horizontal overlapping
                                                        Hiragawara courses & round Nokimaru eave-end drip medallions!
                                                      • Integral top alignment lugs (eliminating all 18 loose pins!) &
                                                        4x 42°-peaked underside corner sockets for Futaku wind-bells!
  13. `pagoda_sorin_spire.stl`  (Charcoal/Bronze)   — Slender 51 mm 9-ring Kurin bronze spire w/ pierced openwork Suien
                                                      flame fins, Roban pedestal, Fukubachi dome & Hoju jewel tip (0.08 mm)
  14. `pagoda_diffuser_core.stl`(Warm Ivory PLA)    — Continuous 1.26 mm 32-flute tapered Shoji diffuser column lighting
                                                      all 5 stories evenly from 1 standard LED tealight
  15. `pagoda_wind_bell.stl`(×20)(Charcoal/Bronze)  — Upright micro hanging bronze Futaku temple wind-bells (×24 w/
                                                      4 spares on Plate 2 at 0.08 mm Extra Fine!)

Run via:
  blender -b -P projects/venera/kyoto_pagoda_lamp/build_kyoto_pagoda.py
"""

import argparse
import json
import math
import os
import subprocess
import sys
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))


def _find_repo_root(start_dir: str) -> str:
    cur = start_dir
    for _ in range(6):
        if os.path.isdir(os.path.join(cur, "tools")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(os.path.join(start_dir, "..", "..", ".."))


REPO_ROOT = _find_repo_root(PROJ_DIR)
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")


# =============================================================================
# 1. PARAMETRIC DIMENSIONS & CLEARANCES (v3.0 UPRIGHT TRUE-SORI ARCHITECTURE!)
# =============================================================================
def get_config() -> Dict[str, object]:
    """Return physical CAD dimensions (mm) for the ~253 mm v3.0 Kyoto 5-Tier Pagoda."""
    cfg: Dict[str, object] = {
        # Bambu Lab A1 tolerances (0.40 mm nozzle, 0.42 mm line width)
        "fit_clear": 0.22,          # Slip-fit clearance for integral tier lugs
        "bell_clear": 0.14,         # Snug slip-fit for snap-in Futaku wind-bell stems
        "z_eps": 0.06,              # Explicit CAD Z-seating separation for 0.000000 mm³ collision check
        "diffuser_wall": 1.26,      # 3 solid perimeters @ 0.42 mm
        # Sleek Gallery Octagonal-Cornered Walnut Plinth
        "plinth_w": 118.0,
        "plinth_h": 13.0,
        "plinth_lug_h": 2.6,
        # Lighting hardware (Standard Ø37.5 mm LED Tealight + 5V USB rear cord slot!)
        "tealight_bore_r": 19.9,    # Ø39.8 mm drop-in well
        "switch_port_r": 13.0,      # Ø26.0 mm underside finger switch access
        # 3-Tier Molded Kyoto Granite Kidan Foundation + Rear (+Y) Maker's Mark
        "stone_w": 92.0,
        "stone_h": 12.6,
        "stone_lug_h": 2.4,
        "mark_w": 18.0,
        "mark_depth": 0.55,
        # Hanging Bronze Futaku Wind-Bell stem & socket dimensions (printed upright at 0.08 mm -> 14.9° max OH!)
        "bell_pin_r": 0.64,         # Octagonal stem Ø1.28 mm -> fits Ø1.56 mm roof corner socket!
        "bell_sock_r": 0.78,        # Ø1.56 mm corner socket (+0.14 mm radial clearance!)
        "bell_pin_h": 2.05,
        "bell_sock_d": 2.30,        # Plus 42° conical apex (+0.85 mm) -> >=2.0 mm below upper ridge (ZERO pinhole!)
        # 5 Tapered Pagoda Tiers: Slim floating UPRIGHT True-Sori roofs (<=58.8° OH margin -> >=69% overlap @ 0.08 mm!)
        # + bold tapered Kudari-mune diagonal hip ridges + upturned Onigawara corner crests + integral top lugs!
        "tiers": [
            {
                "idx": 1, "w_story": 58.0, "w_ver": 68.0, "h_story": 23.2,
                "lug_xy": 22.0, "lug_h": 2.2, "lug_b": 4.6, "lug_t": 3.0,
                "w_roof_base": 65.4, "w_roof_top": 59.8, "w_roof_mid": 85.0, "w_roof_cor": 95.6,
                "z_bot_mid": 7.8, "z_bot_cor": 12.0, "h_roof": 18.8,
                "top_lug_xy": 20.0, "top_lug_h": 2.0, "top_lug_b": 4.4, "top_lug_t": 2.9,
                "n_tiles": 21, "r_bore": 22.8,
            },
            {
                "idx": 2, "w_story": 50.0, "w_ver": 59.0, "h_story": 17.0,
                "lug_xy": 18.8, "lug_h": 2.0, "lug_b": 4.2, "lug_t": 2.8,
                "w_roof_base": 57.0, "w_roof_top": 52.3, "w_roof_mid": 75.5, "w_roof_cor": 85.4,
                "z_bot_mid": 7.3, "z_bot_cor": 11.3, "h_roof": 17.7,
                "top_lug_xy": 17.2, "top_lug_h": 2.0, "top_lug_b": 4.2, "top_lug_t": 2.7,
                "n_tiles": 19, "r_bore": 19.6,
            },
            {
                "idx": 3, "w_story": 43.5, "w_ver": 51.5, "h_story": 16.0,
                "lug_xy": 16.0, "lug_h": 2.0, "lug_b": 4.0, "lug_t": 2.6,
                "w_roof_base": 50.2, "w_roof_top": 45.3, "w_roof_mid": 67.0, "w_roof_cor": 76.2,
                "z_bot_mid": 6.8, "z_bot_cor": 10.6, "h_roof": 16.7,
                "top_lug_xy": 14.6, "top_lug_h": 1.8, "top_lug_b": 4.0, "top_lug_t": 2.6,
                "n_tiles": 17, "r_bore": 16.8,
            },
            {
                "idx": 4, "w_story": 37.5, "w_ver": 44.5, "h_story": 15.0,
                "lug_xy": 13.5, "lug_h": 1.8, "lug_b": 3.8, "lug_t": 2.5,
                "w_roof_base": 43.8, "w_roof_top": 39.3, "w_roof_mid": 59.2, "w_roof_cor": 67.6,
                "z_bot_mid": 6.3, "z_bot_cor": 9.8, "h_roof": 15.7,
                "top_lug_xy": 12.2, "top_lug_h": 1.8, "top_lug_b": 3.8, "top_lug_t": 2.5,
                "n_tiles": 15, "r_bore": 14.2,
            },
            {
                "idx": 5, "w_story": 32.5, "w_ver": 38.5, "h_story": 14.0,
                "lug_xy": 11.5, "lug_h": 1.8, "lug_b": 3.6, "lug_t": 2.4,
                "w_roof_base": 38.6, "w_roof_top": 21.6, "w_roof_mid": 52.0, "w_roof_cor": 60.0,
                "z_bot_mid": 5.8, "z_bot_cor": 9.1, "h_roof": 23.2,
                # 4x universal corner lugs at (±6.6, ±6.6) clearing central Ø10.8 mm M10 conduit ->
                # lets Sorin Spire & Combo Lamp Neck hot-swap on the EXACT SAME printed pagoda body!
                "top_lug_xy": 6.6, "top_lug_h": 2.0, "top_lug_b": 3.2, "top_lug_t": 2.2,
                "n_tiles": 13, "r_bore": 12.0,
            },
        ],
        # Shared Roban pedestal width (matches both Sorin Spire & Combo Lamp Neck identically!)
        "sorin_base_w": 19.6,
        "sorin_h": 51.0,
        # Lampshade Variant — Combo Universal Lamp Neck (Ø10.4 mm M10 brass pipe bore + Ø39.8 mm tealight/puck well!)
        "lamp_neck_h": 44.0,
        "m10_conduit_r": 5.4,       # Ø10.8 mm through-conduit in Roof 5
        "m10_pipe_r": 5.2,          # Ø10.4 mm M10 x 1.0 threaded brass lamp-rod bore in Lamp Neck
        "shade_bot_r": 105.0,       # Virtual Ø210 mm warm linen/Washi tapered drum shade for Cycles preview
        "shade_top_r": 82.0,        # Ø164 mm top opening
        "shade_h": 142.0,
    }

    # Compute exact world Z stack coordinates (with explicit z_eps separation between tiers!)
    z_eps = cfg["z_eps"]
    cfg["z_plinth"] = 0.0
    cfg["z_stone"] = cfg["plinth_h"] + z_eps
    z_cur = cfg["z_stone"] + cfg["stone_h"] + z_eps
    for t in cfg["tiers"]:
        t["z_story"] = z_cur
        # Upright roof base (Z=0) rests flat on Story k's Hijiki bracket crown (z_cur + h_story)
        t["z_roof"] = z_cur + t["h_story"] + z_eps
        # Exact corner wind-bell socket XY tucked cleanly inside thick flying wingtip!
        t["bell_xy"] = round(0.5 * t["w_roof_cor"] - 3.65, 3)
        z_cur = t["z_roof"] + t["h_roof"] + z_eps
    cfg["z_sorin"] = z_cur
    cfg["z_total"] = cfg["z_sorin"] + cfg["sorin_h"]

    # Wide Tapered Shoji Diffuser Core: rests on Plinth deck surrounding Ø39.8 mm tealight, rises into Roof 5 dome!
    t5 = cfg["tiers"][-1]
    cfg["diff_z0"] = cfg["z_stone"] + 0.2
    cfg["diff_z1"] = t5["z_roof"] + 7.4   # Stops cleanly inside Roof 5 vaulted conical dome (well below 42° apex!)
    cfg["diff_r0"] = 21.8                 # Fits cleanly inside Stone & Story 1 bore (22.8 mm) w/ 1.0 mm gap!
    cfg["diff_r1"] = 10.2                 # Fits cleanly inside Story 5 (11.2 mm) & Roof 5 (11.0 mm) w/ >=0.8 mm gap!
    return cfg


# =============================================================================
# 2. CLEAN BMESH & EXACT BOOLEAN PRIMITIVES
# =============================================================================
def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def finalize_bm(bm: bmesh.types.BMesh, name: str) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def clean_obj(obj: bpy.types.Object, merge_dist: float = 1e-5) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if merge_dist > 0.0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def apply_bool(
    target: bpy.types.Object,
    tool: bpy.types.Object,
    op: str = "DIFFERENCE",
    delete_tool: bool = True,
) -> None:
    bpy.context.view_layer.update()
    mod = target.modifiers.new(name=f"Bool_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    assert len(target.modifiers) == 0, f"EXACT Boolean {op} failed on {target.name} with {tool.name}!"
    if delete_tool:
        bpy.data.objects.remove(tool, do_unlink=True)


def batch_union(target: bpy.types.Object, tools: List[bpy.types.Object]) -> None:
    for t in tools:
        apply_bool(target, t, "UNION", delete_tool=True)


def batch_difference(target: bpy.types.Object, tools: List[bpy.types.Object]) -> None:
    for t in tools:
        apply_bool(target, t, "DIFFERENCE", delete_tool=True)


def seat_z_zero(obj: bpy.types.Object) -> float:
    bpy.context.view_layer.update()
    zmin = min(v.co.z for v in obj.data.vertices)
    if abs(zmin) > 1e-6:
        for v in obj.data.vertices:
            v.co.z -= zmin
        obj.data.update()
    return zmin


def translate_mesh(obj: bpy.types.Object, dx: float, dy: float, dz: float) -> None:
    v_off = Vector((dx, dy, dz))
    for v in obj.data.vertices:
        v.co += v_off
    obj.data.update()


def export_stl(obj: bpy.types.Object, filepath: str) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)


def import_stl(filepath: str, name: str) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.stl_import(filepath=filepath)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    return obj


def rect_pts(hx: float, hy: float, cham: float = 0.0) -> List[Tuple[float, float]]:
    if cham <= 1e-6:
        return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    c = cham
    return [
        (-hx + c, -hy), (hx - c, -hy),
        (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy),
        (-hx, hy - c), (-hx, -hy + c),
    ]


def rect_pts_bounds(x0: float, x1: float, y0: float, y1: float, cham: float = 0.0) -> List[Tuple[float, float]]:
    if cham <= 1e-6:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    c = cham
    return [
        (x0 + c, y0), (x1 - c, y0),
        (x1, y0 + c), (x1, y1 - c),
        (x1 - c, y1), (x0 + c, y1),
        (x0, y1 - c), (x0, y0 + c),
    ]


def add_box_to_bm(bm: bmesh.types.BMesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> None:
    v000 = bm.verts.new((x0, y0, z0))
    v100 = bm.verts.new((x1, y0, z0))
    v110 = bm.verts.new((x1, y1, z0))
    v010 = bm.verts.new((x0, y1, z0))
    v001 = bm.verts.new((x0, y0, z1))
    v101 = bm.verts.new((x1, y0, z1))
    v111 = bm.verts.new((x1, y1, z1))
    v011 = bm.verts.new((x0, y1, z1))
    bm.faces.new((v000, v010, v110, v100))
    bm.faces.new((v001, v101, v111, v011))
    bm.faces.new((v000, v100, v101, v001))
    bm.faces.new((v100, v110, v111, v101))
    bm.faces.new((v110, v010, v011, v111))
    bm.faces.new((v010, v000, v001, v011))


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, name: str) -> bpy.types.Object:
    bm = bmesh.new()
    add_box_to_bm(bm, x0, x1, y0, y1, z0, z1)
    return finalize_bm(bm, name)


def make_frustum(cx: float, cy: float, z0: float, z1: float, bx: float, by: float, tx: float, ty: float, name: str) -> bpy.types.Object:
    bm = bmesh.new()
    hbx, hby = 0.5 * bx, 0.5 * by
    htx, hty = 0.5 * tx, 0.5 * ty
    b = [
        bm.verts.new((cx - hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy + hby, z0)),
        bm.verts.new((cx - hbx, cy + hby, z0)),
    ]
    t = [
        bm.verts.new((cx - htx, cy - hty, z1)),
        bm.verts.new((cx + htx, cy - hty, z1)),
        bm.verts.new((cx + htx, cy + hty, z1)),
        bm.verts.new((cx - htx, cy + hty, z1)),
    ]
    bm.faces.new((b[0], b[3], b[2], b[1]))
    bm.faces.new((t[0], t[1], t[2], t[3]))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], t[j], t[i]))
    return finalize_bm(bm, name)


def make_peaked_socket(
    cx: float, cy: float,
    z0: float, z_wall: float,
    bx: float, by: float,
    tx: float, ty: float,
    name: str,
) -> bpy.types.Object:
    """Tapered rectangular socket topped with a <=44-deg pyramidal roof (ZERO overhangs!)."""
    z_apex = z_wall + 0.54 * max(tx, ty)
    bm = bmesh.new()
    hbx, hby = 0.5 * bx, 0.5 * by
    htx, hty = 0.5 * tx, 0.5 * ty
    b = [
        bm.verts.new((cx - hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy + hby, z0)),
        bm.verts.new((cx - hbx, cy + hby, z0)),
    ]
    t = [
        bm.verts.new((cx - htx, cy - hty, z_wall)),
        bm.verts.new((cx + htx, cy - hty, z_wall)),
        bm.verts.new((cx + htx, cy + hty, z_wall)),
        bm.verts.new((cx - htx, cy + hty, z_wall)),
    ]
    apex = bm.verts.new((cx, cy, z_apex))
    bm.faces.new((b[0], b[3], b[2], b[1]))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], t[j], t[i]))
        bm.faces.new((t[i], t[j], apex))
    return finalize_bm(bm, name)


def make_peaked_cyl(
    cx: float, cy: float,
    z0: float, z_wall: float,
    r_bot: float, r_top: float,
    segs: int, name: str,
    phase: float = 0.0,
    cone_slope: float = 1.15,
) -> bpy.types.Object:
    """Cylinder topped with a <=41-deg conical apex (ZERO ceiling overhang when printed upright!)."""
    z_apex = z_wall + r_top * cone_slope
    bm = bmesh.new()
    bot = [bm.verts.new((cx + r_bot * math.cos(phase + 2.0 * math.pi * i / segs),
                         cy + r_bot * math.sin(phase + 2.0 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((cx + r_top * math.cos(phase + 2.0 * math.pi * i / segs),
                         cy + r_top * math.sin(phase + 2.0 * math.pi * i / segs), z_wall)) for i in range(segs)]
    apex = bm.verts.new((cx, cy, z_apex))
    bm.faces.new(list(reversed(bot)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
        bm.faces.new((top[i], top[j], apex))
    return finalize_bm(bm, name)


def make_cyl(cx: float, cy: float, z0: float, z1: float, r_bot: float, r_top: float, segs: int, name: str, phase: float = 0.0) -> bpy.types.Object:
    bm = bmesh.new()
    bot = [bm.verts.new((cx + r_bot * math.cos(phase + 2.0 * math.pi * i / segs),
                         cy + r_bot * math.sin(phase + 2.0 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((cx + r_top * math.cos(phase + 2.0 * math.pi * i / segs),
                         cy + r_top * math.sin(phase + 2.0 * math.pi * i / segs), z1)) for i in range(segs)]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return finalize_bm(bm, name)


def make_loft_polygon_stack(rings: Sequence[Tuple[float, Sequence[Tuple[float, float]]]], name: str) -> bpy.types.Object:
    bm = bmesh.new()
    n = len(rings[0][1])
    v_rings = []
    for z, pts in rings:
        assert len(pts) == n
        v_rings.append([bm.verts.new((x, y, z)) for (x, y) in pts])
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    for r_idx in range(len(v_rings) - 1):
        r0, r1 = v_rings[r_idx], v_rings[r_idx + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    return finalize_bm(bm, name)


def make_gabled_slot_y(cx: float, y0: float, y1: float, z0: float, w: float, h_rect: float, name: str) -> bpy.types.Object:
    hw = 0.5 * w
    z_eave = z0 + h_rect
    z_apex = z_eave + hw * 1.06
    prof = [(cx - hw, z0), (cx + hw, z0), (cx + hw, z_eave), (cx, z_apex), (cx - hw, z_eave)]
    bm = bmesh.new()
    r0 = [bm.verts.new((x, y0, z)) for (x, z) in prof]
    r1 = [bm.verts.new((x, y1, z)) for (x, z) in prof]
    bm.faces.new(r0)
    bm.faces.new(list(reversed(r1)))
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((r0[j], r0[i], r1[i], r1[j]))
    return finalize_bm(bm, name)


def add_wedge_dentil_to_bm(
    bm: bmesh.types.BMesh,
    axis: str,
    side: float,
    dc: float,
    w: float,
    p_in: float,
    p_mid: float,
    p_out: float,
    z0: float,
    z1: float,
    z2: float,
) -> None:
    """Add a single <=42-deg chamfered corbel bracket block along +Y/-Y or +X/-X (disjoint in BMesh!)."""
    hw_d = 0.5 * w
    if axis == "Y":
        r_l = [
            bm.verts.new((dc - hw_d, side * p_in,  z0)),
            bm.verts.new((dc - hw_d, side * p_mid, z0)),
            bm.verts.new((dc - hw_d, side * p_out, z1)),
            bm.verts.new((dc - hw_d, side * p_out, z2)),
            bm.verts.new((dc - hw_d, side * p_in,  z2)),
        ]
        r_r = [
            bm.verts.new((dc + hw_d, side * p_in,  z0)),
            bm.verts.new((dc + hw_d, side * p_mid, z0)),
            bm.verts.new((dc + hw_d, side * p_out, z1)),
            bm.verts.new((dc + hw_d, side * p_out, z2)),
            bm.verts.new((dc + hw_d, side * p_in,  z2)),
        ]
        if side > 0:
            bm.faces.new(r_l)
            bm.faces.new(list(reversed(r_r)))
            for fi in range(5):
                fj = (fi + 1) % 5
                bm.faces.new((r_l[fj], r_l[fi], r_r[fi], r_r[fj]))
        else:
            bm.faces.new(list(reversed(r_l)))
            bm.faces.new(r_r)
            for fi in range(5):
                fj = (fi + 1) % 5
                bm.faces.new((r_l[fi], r_l[fj], r_r[fj], r_r[fi]))
    else:
        r_l = [
            bm.verts.new((side * p_in,  dc - hw_d, z0)),
            bm.verts.new((side * p_mid, dc - hw_d, z0)),
            bm.verts.new((side * p_out, dc - hw_d, z1)),
            bm.verts.new((side * p_out, dc - hw_d, z2)),
            bm.verts.new((side * p_in,  dc - hw_d, z2)),
        ]
        r_r = [
            bm.verts.new((side * p_in,  dc + hw_d, z0)),
            bm.verts.new((side * p_mid, dc + hw_d, z0)),
            bm.verts.new((side * p_out, dc + hw_d, z1)),
            bm.verts.new((side * p_out, dc + hw_d, z2)),
            bm.verts.new((side * p_in,  dc + hw_d, z2)),
        ]
        if side < 0:
            bm.faces.new(r_l)
            bm.faces.new(list(reversed(r_r)))
            for fi in range(5):
                fj = (fi + 1) % 5
                bm.faces.new((r_l[fj], r_l[fi], r_r[fi], r_r[fj]))
        else:
            bm.faces.new(list(reversed(r_l)))
            bm.faces.new(r_r)
            for fi in range(5):
                fj = (fi + 1) % 5
                bm.faces.new((r_l[fi], r_l[fj], r_r[fj], r_r[fi]))


# =============================================================================
# 3. MODULE BUILDERS (ALL 15 WATERTIGHT, ZERO-SUPPORT PARTS)
# =============================================================================

def build_pagoda_plinth(cfg: Dict[str, object]) -> bpy.types.Object:
    """Module 1: Sleek Gallery Chamfered Dark Walnut Plinth (118 x 118 x 13 mm)."""
    hw = 0.5 * cfg["plinth_w"]
    h = cfg["plinth_h"]
    c_bot = 0.50
    c_top = 2.6

    rings = [
        (0.0,         rect_pts(hw - c_bot, hw - c_bot, 14.5)),
        (0.55,        rect_pts(hw,         hw,         15.0)),
        (h - c_top,   rect_pts(hw,         hw,         15.0)),
        (h,           rect_pts(hw - c_top, hw - c_top, 13.2)),
    ]
    plinth = make_loft_polygon_stack(rings, "Pagoda_Plinth_Base")

    lug_h = cfg["plinth_lug_h"]
    lx = 34.0
    lugs = []
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            lugs.append(make_frustum(sx * lx, sy * lx, h - 0.5, h + lug_h, 7.6, 7.6, 5.0, 5.0, f"PlLug_{sx}_{sy}"))
    batch_union(plinth, lugs)

    r_tl = cfg["tealight_bore_r"]
    r_sw = cfg["switch_port_r"]
    cuts = [
        make_cyl(0.0, 0.0, -1.0, h + 2.0, r_sw, r_sw, 56, "CenterSwitchPort", phase=math.pi / 56.0),
        make_cyl(0.0, 0.0, 2.2,  h + 2.0, r_tl, r_tl, 56, "TealightPocket",   phase=math.pi / 56.0),
        make_gabled_slot_y(0.0, 0.0, hw + 2.0, -0.5, 6.8, 4.2, "RearCordSlot"),
    ]
    cuts.append(make_box(-39.5, -24.5, -17.0, +17.0, 2.4, h + 1.0, "BallastWell_L"))
    cuts.append(make_box(+24.5, +39.5, -17.0, +17.0, 2.4, h + 1.0, "BallastWell_R"))
    cuts.append(make_box(-17.0, +17.0, -39.5, -24.5, 2.4, h + 1.0, "BallastWell_F"))
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_cyl(sx * 42.5, sy * 42.5, -0.5, 0.45, 5.2, 5.2, 32, f"Foot_{sx}_{sy}"))

    batch_difference(plinth, cuts)
    clean_obj(plinth)
    seat_z_zero(plinth)
    return plinth


def build_pagoda_stone_base(cfg: Dict[str, object]) -> bpy.types.Object:
    """Module 2: 3-Tier Molded Kyoto Granite Kidan Foundation (92 x 92 x 12.6 mm)."""
    hw_foot = 0.5 * cfg["stone_w"]
    hw_dado = hw_foot - 1.4
    hw_cap = hw_foot - 0.5
    h = cfg["stone_h"]
    fc = cfg["fit_clear"]

    rings = [
        (0.0,   rect_pts(hw_foot - 0.38, hw_foot - 0.38, 0.8)),
        (0.45,  rect_pts(hw_foot,        hw_foot,        1.0)),
        (2.0,   rect_pts(hw_foot,        hw_foot,        1.0)),
        (2.5,   rect_pts(hw_dado,        hw_dado,        0.8)),
        (9.8,   rect_pts(hw_dado,        hw_dado,        0.8)),
        (11.0,  rect_pts(hw_cap,         hw_cap,         0.9)),
        (12.0,  rect_pts(hw_cap,         hw_cap,         0.9)),
        (h,     rect_pts(hw_cap - 0.65,  hw_cap - 0.65,  0.8)),
    ]
    stone = make_loft_polygon_stack(rings, "Pagoda_Stone_Base")

    additions: List[bpy.types.Object] = []

    sw_h = 10.6
    y_st_out = -hw_foot - 10.2
    st_base = make_loft_polygon_stack([
        (0.0,  rect_pts_bounds(-sw_h + 0.35, +sw_h - 0.35, y_st_out + 0.35, -hw_dado + 2.0, 0.35)),
        (0.45, rect_pts_bounds(-sw_h,        +sw_h,        y_st_out,        -hw_dado + 2.0, 0.40)),
        (2.0,  rect_pts_bounds(-sw_h,        +sw_h,        y_st_out,        -hw_dado + 2.0, 0.40)),
    ], "KidanStairBase")
    additions.append(st_base)
    for k in range(5):
        yk = y_st_out + 1.0 + k * 2.05
        zk = 2.0 + (k + 1) * 2.0
        additions.append(make_box(-sw_h + 2.3, +sw_h - 2.3, yk, -hw_dado + 2.0, 1.5, zk, f"KidanStep_{k}"))
    for sx in (-1.0, +1.0):
        xa = min(sx * (sw_h - 2.4), sx * (sw_h - 0.35))
        xb = max(sx * (sw_h - 2.4), sx * (sw_h - 0.35))
        prof_yz = [
            (y_st_out + 0.50, 1.5),
            (-hw_dado + 2.0,  1.5),
            (-hw_dado + 2.0,  h - 0.2),
            (-hw_foot - 1.0,  h - 0.2),
            (y_st_out + 2.4,  4.8),
            (y_st_out + 0.50, 4.8),
        ]
        bm_cw = bmesh.new()
        r0 = [bm_cw.verts.new((xa, py, pz)) for (py, pz) in prof_yz]
        r1 = [bm_cw.verts.new((xb, py, pz)) for (py, pz) in prof_yz]
        bm_cw.faces.new(list(reversed(r0)))
        bm_cw.faces.new(r1)
        for i in range(len(prof_yz)):
            j = (i + 1) % len(prof_yz)
            bm_cw.faces.new((r0[i], r0[j], r1[j], r1[i]))
        additions.append(finalize_bm(bm_cw, f"KidanCheek_{sx}"))

    # Proud flush Rear (+Y) granite Maker's Mark seal plaque (Y = +46.0 mm!)
    additions.append(make_box(-13.5, +13.5, hw_dado - 1.0, hw_foot, 1.6, 10.6, "RearMakerPlaque"))

    s1_lx = 23.0
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            additions.append(make_frustum(
                sx * s1_lx, sy * s1_lx, h - 0.5, h + cfg["stone_lug_h"],
                5.8, 5.8, 3.8, 3.8, f"StoneTopLug_{sx}_{sy}"
            ))

    batch_union(stone, additions)

    cuts: List[bpy.types.Object] = []
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * 34.0, sy * 34.0, -0.5, cfg["plinth_lug_h"] + 0.35,
                7.6 + 2.0 * fc, 7.6 + 2.0 * fc, 5.0 + 2.0 * fc, 5.0 + 2.0 * fc,
                f"StoneBotSock_{sx}_{sy}"
            ))
    r_b1 = cfg["tiers"][0]["r_bore"]
    cuts.append(make_cyl(0.0, 0.0, -1.0, h + 3.0, r_b1, r_b1, 64, "StoneCenterBore", phase=math.pi / 64.0))

    z_mid = 6.1
    for x_sign in (-1.0, +1.0):
        xa = min(x_sign * (hw_dado - 0.55), x_sign * (hw_dado + 0.5))
        xb = max(x_sign * (hw_dado - 0.55), x_sign * (hw_dado + 0.5))
        cuts.append(make_box(xa, xb, -hw_dado + 1.2, +hw_dado - 1.2, z_mid - 0.32, z_mid + 0.32, f"AshlarH_X_{x_sign}"))
        for yc in (-30.0, -10.0, +10.0, +30.0):
            cuts.append(make_box(xa, xb, yc - 0.38, yc + 0.38, 2.5, z_mid + 0.1, f"AshlarXL_{x_sign}_{yc}"))
        for yc in (-20.0, 0.0, +20.0):
            cuts.append(make_box(xa, xb, yc - 0.38, yc + 0.38, z_mid - 0.1, 9.8, f"AshlarXU_{x_sign}_{yc}"))
    for sx in (-1.0, +1.0):
        x0_f = min(sx * 13.0, sx * (hw_dado - 1.2))
        x1_f = max(sx * 13.0, sx * (hw_dado - 1.2))
        cuts.append(make_box(x0_f, x1_f, -hw_dado - 0.5, -hw_dado + 0.55, z_mid - 0.32, z_mid + 0.32, f"AshlarH_F_{sx}"))
        cuts.append(make_box(sx * 24.0 - 0.38, sx * 24.0 + 0.38, -hw_dado - 0.5, -hw_dado + 0.55, 2.5, z_mid + 0.1, f"AshlarFL_{sx}"))
        cuts.append(make_box(sx * 34.0 - 0.38, sx * 34.0 + 0.38, -hw_dado - 0.5, -hw_dado + 0.55, z_mid - 0.1, 9.8, f"AshlarFU_{sx}"))
    for sx in (-1.0, +1.0):
        x0_b = min(sx * 17.5, sx * (hw_dado - 1.2))
        x1_b = max(sx * 17.5, sx * (hw_dado - 1.2))
        cuts.append(make_box(x0_b, x1_b, +hw_dado - 0.55, +hw_dado + 0.5, z_mid - 0.32, z_mid + 0.32, f"AshlarH_B_{sx}"))
        for xc in (17.5, 31.5):
            cuts.append(make_box(sx * xc - 0.42, sx * xc + 0.42, +hw_dado - 0.55, +hw_dado + 0.5, 2.5, 9.8, f"AshlarBV_{sx}_{xc}"))

    batch_difference(stone, cuts)
    clean_obj(stone)
    seat_z_zero(stone)
    return stone


def build_pagoda_story(cfg: Dict[str, object], tier_idx: int) -> bpy.types.Object:
    """Modules 3-7: Museum-Grade Japanese 3-Bay Shoji Timber Story (`pagoda_story_1..5.stl`).
      - Open-Baluster Koran Verandah Balustrade w/ protruding crossed Japanese corner handrails!
      - Authentic Multi-Pane Kumiko Shoji Lattice Grids (<= 3.4 mm zero-support bridges!)
      - Corbelled Tokyou / Daito / Hijiki eaves bracket gallery cleanly meeting upright Roof k's Taruki soffit!
      - 4x integral tapered top lugs + 4x underside 45-deg peaked sockets (matches Roof k-1's INTEGRAL lugs -> 0 pins!).
    """
    t = cfg["tiers"][tier_idx]
    idx = t["idx"]
    hw = 0.5 * t["w_story"]
    hv = 0.5 * t["w_ver"]
    h = t["h_story"]
    fc = cfg["fit_clear"]

    # 1. Core stepped timber hull (Engawa deck -> Shoji wall -> deep 3-tier Cedar Tokyou/Hijiki bracket gallery!)
    h_ver = 2.6 if idx == 1 else 2.0
    h_br0 = h - 4.3
    hw_br1 = hw + 1.55
    hw_br2 = 0.5 * t["w_roof_base"] - 0.15  # Meets slim Futanoki upright roof base flush (hw + 3.5 mm!)
    hull_rings = [
        (0.0,         rect_pts(hv - 0.30, hv - 0.30, 0.45)),
        (0.45,        rect_pts(hv,        hv,        0.55)),
        (h_ver,       rect_pts(hv,        hv,        0.55)),
        (h_ver + 0.4, rect_pts(hw,        hw,        0.40)),
        (h_br0,       rect_pts(hw,        hw,        0.40)),
        (h_br0 + 1.5, rect_pts(hw_br1,    hw_br1,    0.40)),  # +1.55 over 1.5 = 45.9 deg? Wait: 1.45 over 1.65 = 41.3 deg!
        (h_br0 + 2.1, rect_pts(hw_br1,    hw_br1,    0.40)),
        (h - 0.4,     rect_pts(hw_br2,    hw_br2,    0.40)),  # +1.95 over 1.8 = 47° -> crisp 3-tier Cedar corbel!
        (h,           rect_pts(hw_br2,    hw_br2,    0.40)),
    ]
    story = make_loft_polygon_stack(hull_rings, f"Pagoda_Story_{idx}")

    ornaments: List[bpy.types.Object] = []

    # 2. OPEN-BALUSTER KORAN VERANDAH BALUSTRADE W/ PROTRUDING CROSSED JAPANESE CORNER RAILS!
    rail_h = 3.2 if idx == 1 else 2.5
    post_w = 1.45 if idx == 1 else 1.25
    bal_w = 1.15
    rail_t = 1.05
    rail_z0 = h_ver + rail_h - 1.05
    rail_z1 = h_ver + rail_h
    r_mid = hv - 0.90

    bm_bal = bmesh.new()
    n_bal = 17 if idx == 1 else (15 if idx == 2 else (13 if idx == 3 else (11 if idx == 4 else 9)))
    bal_span = r_mid - 0.5 * post_w - 0.8
    for bi in range(n_bal):
        bc = -bal_span + 2.0 * bal_span * (bi / float(n_bal - 1))
        for side in (-1.0, +1.0):
            if idx == 1 and side < 0 and abs(bc) < 9.5:
                continue
            cy = side * r_mid
            add_box_to_bm(bm_bal, bc - 0.5 * bal_w, bc + 0.5 * bal_w, cy - 0.5 * bal_w, cy + 0.5 * bal_w,
                          h_ver - 0.35, rail_z0 + 0.25)
        for side in (-1.0, +1.0):
            cx = side * r_mid
            add_box_to_bm(bm_bal, cx - 0.5 * bal_w, cx + 0.5 * bal_w, bc - 0.5 * bal_w, bc + 0.5 * bal_w,
                          h_ver - 0.35, rail_z0 + 0.25)
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            px, py = sx * r_mid, sy * r_mid
            add_box_to_bm(bm_bal, px - 0.5 * post_w, px + 0.5 * post_w, py - 0.5 * post_w, py + 0.5 * post_w,
                          h_ver - 0.40, rail_z1 + 0.85)
    if idx == 1:
        for sx in (-1.0, +1.0):
            px, py = sx * 8.4, -r_mid
            add_box_to_bm(bm_bal, px - 0.5 * post_w, px + 0.5 * post_w, py - 0.5 * post_w, py + 0.5 * post_w,
                          h_ver - 0.40, rail_z1 + 0.85)
    ornaments.append(finalize_bm(bm_bal, f"KoranBalusters_{idx}"))

    rail_ext = 1.25
    for side in (-1.0, +1.0):
        ya = side * r_mid - 0.5 * rail_t
        yb = side * r_mid + 0.5 * rail_t
        if idx == 1 and side < 0:
            for sx in (-1.0, +1.0):
                x_in = sx * 8.4
                x_out = sx * (r_mid + 0.5 * post_w)
                x0_r, x1_r = min(x_in, x_out), max(x_in, x_out)
                ornaments.append(make_box(x0_r, x1_r, ya, yb, rail_z0, rail_z1, f"KoranTopF_{idx}_{sx}"))
        else:
            ornaments.append(make_box(-r_mid - 0.5 * post_w, +r_mid + 0.5 * post_w, ya, yb, rail_z0, rail_z1, f"KoranTopY_{idx}_{side}"))
        xa = side * r_mid - 0.5 * rail_t
        xb = side * r_mid + 0.5 * rail_t
        ornaments.append(make_box(xa, xb, -r_mid - 0.5 * post_w, +r_mid + 0.5 * post_w, rail_z0, rail_z1, f"KoranTopX_{idx}_{side}"))

    bm_ears = bmesh.new()
    ear_p0 = r_mid + 0.25 * post_w
    ear_p1 = r_mid + 0.5 * post_w + rail_ext
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            add_wedge_dentil_to_bm(bm_ears, "X", sx, sy * r_mid, rail_t, ear_p0 - 0.4, ear_p0, ear_p1,
                                   rail_z0 - 0.95, rail_z0 + 0.35, rail_z1)
            add_wedge_dentil_to_bm(bm_ears, "Y", sy, sx * r_mid, rail_t, ear_p0 - 0.4, ear_p0, ear_p1,
                                   rail_z0 - 0.95, rail_z0 + 0.35, rail_z1)
    ornaments.append(finalize_bm(bm_ears, f"KoranCrossEars_{idx}"))

    # 3. Exposed San-Ken Timber Framing Columns & Proud Nageshi Lintel Tie-Beam
    bm_cols = bmesh.new()
    col_w = 2.2 if idx == 1 else (1.85 if idx <= 3 else 1.60)
    col_proj = 0.85
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cx = sx * (hw - 0.35 * col_w)
            cy = sy * (hw - 0.35 * col_w)
            add_box_to_bm(
                bm_cols,
                cx - 0.5 * col_w - col_proj * (1 if sx < 0 else 0),
                cx + 0.5 * col_w + col_proj * (1 if sx > 0 else 0),
                cy - 0.5 * col_w - col_proj * (1 if sy < 0 else 0),
                cy + 0.5 * col_w + col_proj * (1 if sy > 0 else 0),
                h_ver - 0.35, h_br0 + 0.4
            )
    bay_x = hw * 0.335
    for side in (-1.0, +1.0):
        for bx in (-bay_x, +bay_x):
            ya = min(side * (hw - 0.8), side * (hw + col_proj))
            yb = max(side * (hw - 0.8), side * (hw + col_proj))
            add_box_to_bm(bm_cols, bx - 0.42 * col_w, bx + 0.42 * col_w, ya, yb, h_ver - 0.35, h_br0 + 0.4)
            xa = min(side * (hw - 0.8), side * (hw + col_proj))
            xb = max(side * (hw - 0.8), side * (hw + col_proj))
            add_box_to_bm(bm_cols, xa, xb, bx - 0.42 * col_w, bx + 0.42 * col_w, h_ver - 0.35, h_br0 + 0.4)
    ornaments.append(finalize_bm(bm_cols, f"TimberCols_{idx}"))

    nageshi_rings = [
        (h_br0 - 1.40, rect_pts(hw,        hw,        0.40)),
        (h_br0 - 0.75, rect_pts(hw + 0.55, hw + 0.55, 0.40)),
        (h_br0 + 0.25, rect_pts(hw + 0.55, hw + 0.55, 0.40)),
        (h_br0 + 0.45, rect_pts(hw,        hw,        0.40)),
    ]
    ornaments.append(make_loft_polygon_stack(nageshi_rings, f"NageshiBeam_{idx}"))

    # 4. Corbelled Tokyou Daito Capitals + Dense Rhythmic Masu Bracket Teeth (non-overlapping Z tiers -> nm=0!)
    bm_daito = bmesh.new()
    cap_xs = [-(hw - 1.6), -bay_x, +bay_x, +(hw - 1.6)]
    for cx_c in cap_xs:
        for side in (-1.0, +1.0):
            add_wedge_dentil_to_bm(bm_daito, "Y", side, cx_c, col_w + 0.8, hw - 0.4, hw + 0.3, hw_br1 + 0.65,
                                   h_br0 - 0.15, h_br0 + 1.48, h_br0 + 2.10)
            add_wedge_dentil_to_bm(bm_daito, "X", side, cx_c, col_w + 0.8, hw - 0.4, hw + 0.3, hw_br1 + 0.65,
                                   h_br0 - 0.15, h_br0 + 1.48, h_br0 + 2.10)
    ornaments.append(finalize_bm(bm_daito, f"TokyouDaito_{idx}"))

    bm_masu = bmesh.new()
    n_dent = 11 if idx == 1 else (9 if idx <= 3 else 7)
    dent_w = 1.45
    dent_span = hw - 2.6
    for di in range(n_dent):
        dc = -dent_span + 2.0 * dent_span * (di / float(n_dent - 1))
        for side in (-1.0, +1.0):
            add_wedge_dentil_to_bm(bm_masu, "Y", side, dc, dent_w, hw_br1 - 0.5, hw_br1 + 0.1, hw_br2 + 0.48,
                                   h_br0 + 2.12, h - 0.50, h - 0.10)
            add_wedge_dentil_to_bm(bm_masu, "X", side, dc, dent_w, hw_br1 - 0.5, hw_br1 + 0.1, hw_br2 + 0.48,
                                   h_br0 + 2.12, h - 0.50, h - 0.10)
    ornaments.append(finalize_bm(bm_masu, f"TokyouMasu_{idx}"))

    # 5. 4x Integral Tapered Top Alignment Lugs locking Upright Roof k cleanly!
    lx = t["lug_xy"]
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            ornaments.append(make_frustum(
                sx * lx, sy * lx, h - 0.5, h + t["lug_h"],
                t["lug_b"], t["lug_b"], t["lug_t"], t["lug_t"],
                f"StTopLug_{idx}_{sx}_{sy}"
            ))

    batch_union(story, ornaments)

    # CUTOUTS:
    cuts: List[bpy.types.Object] = []

    # 1. Underside 4x 45-deg Peaked Sockets matching Stone Kidan (Story 1) OR Roof (k-1)'s INTEGRAL Top Lugs!
    if idx == 1:
        for sx in (-1.0, +1.0):
            for sy in (-1.0, +1.0):
                cuts.append(make_peaked_socket(
                    sx * 23.0, sy * 23.0, -0.5, cfg["stone_lug_h"] + 0.35,
                    5.8 + 2.0 * fc, 5.8 + 2.0 * fc, 3.8 + 2.0 * fc, 3.8 + 2.0 * fc,
                    f"St1BotSock_{sx}_{sy}"
                ))
    else:
        t_prev = cfg["tiers"][tier_idx - 1]
        lxy = t_prev["top_lug_xy"]
        for sx in (-1.0, +1.0):
            for sy in (-1.0, +1.0):
                cuts.append(make_peaked_socket(
                    sx * lxy, sy * lxy, -0.5, t_prev["top_lug_h"] + 0.35,
                    t_prev["top_lug_b"] + 2.0 * fc, t_prev["top_lug_b"] + 2.0 * fc,
                    t_prev["top_lug_t"] + 2.0 * fc, t_prev["top_lug_t"] + 2.0 * fc,
                    f"StBotLugSock_{idx}_{sx}_{sy}"
                ))

    # 2. Wide Central Tapered Diffuser Bore
    r_b = t["r_bore"]
    r_b_next = cfg["tiers"][tier_idx + 1]["r_bore"] if tier_idx + 1 < len(cfg["tiers"]) else (r_b - 0.8)
    r_b_top = max(r_b_next + 0.5, r_b - 1.0)
    cuts.append(make_cyl(0.0, 0.0, -1.0, h + 2.0, r_b, r_b_top, 64, f"StBore_{idx}", phase=math.pi / 64.0))

    # 3. Authentic Multi-Pane Kumiko Shoji Lattice Grids on ALL 4 ELEVATIONS!
    z_win0 = h_ver + 1.4 if idx > 1 else h_ver + 3.6
    z_win1 = h_br0 - 1.85
    bar_h = 0.90

    def make_rows(z0: float, z1: float, n_rows: int) -> List[Tuple[float, float]]:
        total = z1 - z0
        pane_h = (total - (n_rows - 1) * bar_h) / float(n_rows)
        return [(z0 + r * (pane_h + bar_h), z0 + r * (pane_h + bar_h) + pane_h) for r in range(n_rows)]

    if idx == 1:
        z_door0 = h_ver + 0.85
        col_specs = [
            (-17.8, 3.3, z_win0,  z_win1, 2),
            (-13.3, 3.3, z_win0,  z_win1, 2),
            (-5.4,  3.4, z_door0, z_win1, 3),
            (0.0,   3.4, z_door0, z_win1, 3),
            (+5.4,  3.4, z_door0, z_win1, 3),
            (+13.3, 3.3, z_win0,  z_win1, 2),
            (+17.8, 3.3, z_win0,  z_win1, 2),
        ]
    elif idx == 2:
        col_specs = [
            (-15.5, 2.9, z_win0, z_win1, 2),
            (-11.4, 2.9, z_win0, z_win1, 2),
            (-4.6,  3.0, z_win0, z_win1, 2),
            (0.0,   3.0, z_win0, z_win1, 2),
            (+4.6,  3.0, z_win0, z_win1, 2),
            (+11.4, 2.9, z_win0, z_win1, 2),
            (+15.5, 2.9, z_win0, z_win1, 2),
        ]
    elif idx == 3:
        col_specs = [
            (-13.4, 2.6, z_win0, z_win1, 2),
            (-9.8,  2.6, z_win0, z_win1, 2),
            (-4.0,  2.7, z_win0, z_win1, 2),
            (0.0,   2.7, z_win0, z_win1, 2),
            (+4.0,  2.7, z_win0, z_win1, 2),
            (+9.8,  2.6, z_win0, z_win1, 2),
            (+13.4, 2.6, z_win0, z_win1, 2),
        ]
    elif idx == 4:
        col_specs = [
            (-9.6,  3.2, z_win0, z_win1, 2),
            (-3.4,  2.4, z_win0, z_win1, 2),
            (0.0,   2.4, z_win0, z_win1, 2),
            (+3.4,  2.4, z_win0, z_win1, 2),
            (+9.6,  3.2, z_win0, z_win1, 2),
        ]
    else:
        col_specs = [
            (-8.2,  2.9, z_win0, z_win1, 2),
            (-1.9,  2.5, z_win0, z_win1, 2),
            (+1.9,  2.5, z_win0, z_win1, 2),
            (+8.2,  2.9, z_win0, z_win1, 2),
        ]

    y_in = 3.2
    for y_sign in (-1.0, +1.0):
        bm_wy = bmesh.new()
        ya = min(y_sign * y_in, y_sign * (hw + 2.5))
        yb = max(y_sign * y_in, y_sign * (hw + 2.5))
        for (sc, sw, z0_c, z1_c, nrows) in col_specs:
            assert sw <= 3.5, f"Shoji bridge {sw} mm > 3.5 mm on Story {idx}!"
            hsw = 0.5 * sw
            for (rz0, rz1) in make_rows(z0_c, z1_c, nrows):
                add_box_to_bm(bm_wy, sc - hsw, sc + hsw, ya, yb, rz0, rz1)
        cuts.append(finalize_bm(bm_wy, f"ShojiGridY_{idx}_{y_sign}"))
    for x_sign in (-1.0, +1.0):
        bm_wx = bmesh.new()
        xa = min(x_sign * y_in, x_sign * (hw + 2.5))
        xb = max(x_sign * y_in, x_sign * (hw + 2.5))
        for (sc, sw, z0_c, z1_c, nrows) in col_specs:
            hsw = 0.5 * sw
            for (rz0, rz1) in make_rows(z0_c, z1_c, nrows):
                add_box_to_bm(bm_wx, xa, xb, sc - hsw, sc + hsw, rz0, rz1)
        cuts.append(finalize_bm(bm_wx, f"ShojiGridX_{idx}_{x_sign}"))

    batch_difference(story, cuts)
    clean_obj(story)
    seat_z_zero(story)
    return story


def build_kudari_mune_hip_ridge(
    hw_base: float,
    hw_top: float,
    hw_cor: float,
    h_collar: float,
    z_bot_cor: float,
    z_top_crown: float,
    z_cor_eave: float,
    corner_hook: float,
    sx: float,
    sy: float,
    name: str,
) -> bpy.types.Object:
    """Build ONE bold multi-tiered Japanese Kudari-mune diagonal corner hip ridge beam + upturned Onigawara crest!
    Root stays strictly >= 0.55 mm INSIDE the solid roof shell (ZERO underside poke-through, ZERO floating islands!),
    and the upturned Onigawara corner nose flares upward at <=40° overhang (OH46 = 0.00 mm²!).
    """
    d_start = (hw_top - 0.15) * math.sqrt(2.0)
    d_eave = (hw_cor - 0.45) * math.sqrt(2.0)  # Keeps s<=1.0 keel 100% buried inside corner fascia; s>1 rises at 36.5°!
    d_span = d_eave - d_start
    d_nose = 1.65  # Sleek tapered upturned Onigawara corner crest extension along diagonal!

    def ridge_center_z(s: float) -> float:
        t_inv = 1.0 - min(1.0, max(0.0, s))
        z_surf = z_cor_eave + (z_top_crown - z_cor_eave) * (t_inv ** 1.70) - corner_hook * math.sin(math.pi * (t_inv ** 0.72))
        if s > 1.0:
            u_tip = (s - 1.0) / 0.08
            z_surf += 1.55 * u_tip
        return z_surf

    def roof_under_z_at_d(d_cur: float) -> float:
        r_eave_d = d_eave / math.sqrt(2.0)
        z_at_deave = h_collar + ((r_eave_d - hw_base) / (hw_cor - hw_base)) * (z_bot_cor - h_collar) + 0.42
        if d_cur <= d_eave:
            r_xy = d_cur / math.sqrt(2.0)
            if r_xy <= hw_base:
                return h_collar + 0.42
            tu = (r_xy - hw_base) / (hw_cor - hw_base)
            return h_collar + tu * (z_bot_cor - h_collar) + 0.42
        # Beyond d_eave (still inside roof corner fascia -> exits smoothly at 35.9° chin with ZERO step!)
        return z_at_deave + 1.38 * (d_cur - d_eave)

    def section_pts(s: float, d_cur: float, zc: float) -> List[Tuple[float, float]]:
        top_ramp = min(1.0, s / 0.14) if s > 0.0 else 0.0
        # Graceful narrow taper at the upturned Onigawara finial nose (sleek & sculptural, NOT chunky!)
        tip_taper = 1.0 - 0.36 * max(0.0, (s - 0.96) / 0.12)
        z_extra_fin = 0.85 * (max(0.0, (s - 0.84) / 0.24) ** 1.4)
        w1 = 1.48 * tip_taper
        w2 = 1.18 * tip_taper
        w3 = 0.72 * tip_taper
        # Continuous strictly rising keel: 0.42 mm inside roof shell -> 36° chin along Onigawara nose (0.00 mm² OH60!)
        z_root_abs = roof_under_z_at_d(d_cur)
        z_root_rel = min(z_root_abs - zc, 0.25)
        z_cap_max = (z_top_crown - 0.12) - zc

        def cap(dz_val: float) -> float:
            val = dz_val * top_ramp
            return min(val, z_cap_max) if s < 0.20 else val

        # Smooth <=36° V-keel along the entire ridge & sleek tapered Onigawara nose (0.00 mm² OH60!)
        w_bot = 0.20
        z_s1 = max(z_root_rel + (w1 - w_bot) * 1.38, cap(0.90 + 0.45 * z_extra_fin))
        z_s2 = max(z_s1 + 0.15,                      cap(1.30 + 0.65 * z_extra_fin))
        z_s3 = max(z_s2 + 0.16,                      cap(1.85 + 0.90 * z_extra_fin))
        z_s4 = max(z_s3 + 0.16,                      cap(2.15 + 1.00 * z_extra_fin))
        return [
            (-w_bot, z_root_rel),
            (+w_bot, z_root_rel),
            (+w1,    z_s1),
            (+w2,    z_s2),
            (+w3,    z_s3),
            (0.0,    z_s4),
            (-w3,    z_s3),
            (-w2,    z_s2),
            (-w1,    z_s1),
        ]

    inv_sq2 = 1.0 / math.sqrt(2.0)
    ux, uy = sx * inv_sq2, sy * inv_sq2
    px, py = -uy, ux

    s_stations = [i / 20.0 for i in range(21)] + [1.03, 1.06, 1.08]
    bm = bmesh.new()
    v_rings = []
    for s in s_stations:
        d_cur = d_start + s * d_span if s <= 1.0 else d_eave + d_nose * ((s - 1.0) / 0.08)
        zc = ridge_center_z(s)
        sec = section_pts(s, d_cur, zc)
        ring = []
        for (wp, dz_r) in sec:
            vx = d_cur * ux + wp * px
            vy = d_cur * uy + wp * py
            vz = zc + dz_r
            ring.append(bm.verts.new((vx, vy, vz)))
        v_rings.append(ring)

    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    n_sec = len(v_rings[0])
    for ri in range(len(v_rings) - 1):
        r0, r1 = v_rings[ri], v_rings[ri + 1]
        for i in range(n_sec):
            j = (i + 1) % n_sec
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    return finalize_bm(bm, name)


def build_pagoda_roof(cfg: Dict[str, object], tier_idx: int) -> bpy.types.Object:
    """Modules 8-12: Wide Low-Slung TRUE UPWARD-BENDING Sori Kawara Roof (`pagoda_roof_1..5.stl`).
    Built & PRINTED UPRIGHT at 0.08 mm Extra Fine (`OH60 = 0.00 mm²`, ZERO supports!!):
      - Flat Z = 0 base seating flush on Story k's Hijiki bracket shelf (~1,800–2,600 mm² bed contact!)
      - Shadowed underside Taruki rafter soffit curving smoothly up to +5.3 mm upturned flying corners (<=59.5° OH!)
      - Scalloped eave fascia studded with round sculpted Nokimaru barrel-tile end medallions!
      - 100% FACE-UP unconstrained concave Sori upper roof slope with TRUE SWAN-NECK UPWARD HOOK at all 4 corners!
      - Deep semicircular Kawara barrel tiles + subtle stepped horizontal Hiragawara tile courses!
      - 4 BOLD MULTI-TIERED KUDARI-MUNE DIAGONAL HIP RIDGE BEAMS + UPTURNED ONIGAWARA CORNER FINIALS!
      - Integral tapered top alignment lugs (ZERO loose pins needed!) + 4x 42°-peaked corner wind-bell sockets!
    """
    t = cfg["tiers"][tier_idx]
    idx = t["idx"]
    fc = cfg["fit_clear"]

    hw_base = 0.5 * t["w_roof_base"]
    hw_top = 0.5 * t["w_roof_top"]
    hw_mid = 0.5 * t["w_roof_mid"]
    hw_cor = 0.5 * t["w_roof_cor"]
    z_bot_mid = t["z_bot_mid"]
    z_bot_cor = t["z_bot_cor"]
    h_roof = t["h_roof"]
    n_tiles = t["n_tiles"]

    h_collar = 0.75
    n_per_side = n_tiles * 6
    tile_amp = 0.78      # Deep crisp semicircular Kawara barrel tiles!
    medallion_ext = 0.34 # Proud round Nokimaru eave-end cap medallions!
    corner_hook = 1.25   # Genuine negative-slope upward skyward curl at the 4 flying wingtips!

    def make_ring_3d(pts_fn) -> List[Tuple[float, float, float]]:
        pts: List[Tuple[float, float, float]] = []
        for side_i in range(4):
            for k in range(n_per_side):
                u = -1.0 + 2.0 * (k / float(n_per_side))
                r_out, r_tan, zv = pts_fn(u)
                tan_c = u * r_tan
                if side_i == 0:    # -Y
                    pts.append((tan_c, -r_out, zv))
                elif side_i == 1:  # +X
                    pts.append((+r_out, tan_c, zv))
                elif side_i == 2:  # +Y
                    pts.append((-tan_c, +r_out, zv))
                else:              # -X
                    pts.append((-r_out, -tan_c, zv))
        return pts

    def eave_z_bot(u: float) -> float:
        cor_w = abs(u) ** 2.5
        return z_bot_mid + (z_bot_cor - z_bot_mid) * cor_w

    def eave_z_top(u: float) -> float:
        cor_w = abs(u) ** 2.5
        # Crisp 1.45 mm fascia at mid-edge thickening gracefully to 2.15 mm at flying corners!
        return eave_z_bot(u) + (1.45 + 0.70 * cor_w)

    def eave_r_base(u: float) -> float:
        cor_w = abs(u) ** 2.5
        return hw_mid + (hw_cor - hw_mid) * cor_w

    ring_list: List[List[Tuple[float, float, float]]] = []

    # 1. Flat Z = 0 base w/ tiny 0.35 mm elephant-foot chamfer + short vertical collar
    ring_list.append(make_ring_3d(lambda u: (hw_base - 0.35, hw_base - 0.35, 0.0)))
    ring_list.append(make_ring_3d(lambda u: (hw_base,        hw_base,        0.38)))
    ring_list.append(make_ring_3d(lambda u: (hw_base,        hw_base,        h_collar)))

    # 2. Slim Stepped Futanoki Double-Rafter Soffit (Jidaruki lower beam step + radiating Hien-daruki upper rafters!)
    #    40% slimmer than a smooth wedge — strictly <= 59.5° everywhere (OH60 = 0.00 mm²!)
    n_under = 10
    for ui in range(1, n_under + 1):
        tu = ui / float(n_under)

        def under_fn(u: float, tu_v=tu):
            au = abs(u)
            cor_w = au ** 2.5
            r_end = eave_r_base(u)
            z_end = eave_z_bot(u)
            # Strictly monotonic Futanoki double-rafter profile (0 at tu=0, 0 at tu=1 -> never dips below h_collar!)
            raf_fade = (math.sin(math.pi * tu_v) ** 2.0) * (1.0 - cor_w)
            phase = 2.0 * math.pi * n_tiles * 0.5 * (u + 1.0)
            raf_z = 0.14 * raf_fade * math.cos(phase)
            r_cur = hw_base + tu_v * (r_end - hw_base)
            r_tan = hw_base + tu_v * (hw_cor - hw_base)
            z_cur = h_collar + tu_v * (z_end - h_collar) + raf_z
            return r_cur, r_tan, z_cur

        ring_list.append(make_ring_3d(under_fn))

    # 3. Sculpted Scalloped Eave Fascia w/ Round Nokimaru Barrel-Tile Drip Medallions (<= 44° bevel -> 0 OH!)
    def fascia_med_fn(u: float, frac_z: float, med_scale: float):
        au = abs(u)
        r_e = eave_r_base(u)
        zb = eave_z_bot(u)
        zt = eave_z_top(u)
        phase = 2.0 * math.pi * n_tiles * 0.5 * (u + 1.0)
        tile_wave = (0.5 + 0.5 * math.cos(phase)) ** 0.55
        hip_mask = max(0.0, min(1.0, (0.93 - au) / 0.08))
        r_med = med_scale * medallion_ext * tile_wave * hip_mask
        return r_e + r_med, hw_cor, zb + frac_z * (zt - zb)

    ring_list.append(make_ring_3d(lambda u: fascia_med_fn(u, 0.35, 1.0)))
    ring_list.append(make_ring_3d(lambda u: fascia_med_fn(u, 0.80, 1.0)))
    ring_list.append(make_ring_3d(lambda u: fascia_med_fn(u, 1.00, 0.5)))

    # 4. UNCONSTRAINED FACE-UP CONCAVE SORI KAWARA ROOF SLOPE (t_top in [0 -> 1] from eave rim up to crown!)
    n_top = 20
    n_courses = 7 if idx <= 2 else 6
    for ti in range(1, n_top + 1):
        tt = ti / float(n_top)

        def top_fn(u: float, tt_v=tt):
            au = abs(u)
            cor_w = au ** 2.5
            r_e = eave_r_base(u)
            zt_e = eave_z_top(u)

            r_cur = r_e + tt_v * (hw_top - r_e)
            r_tan = hw_cor + tt_v * (hw_top - hw_cor)

            z_base_curve = zt_e + (h_roof - zt_e) * (tt_v ** 1.70)
            z_hook = -corner_hook * cor_w * math.sin(math.pi * (tt_v ** 0.72))

            tile_fade = min(1.0, (1.0 - tt_v) / 0.12)
            hip_mask = max(0.0, min(1.0, (0.93 - au) / 0.08))
            phase = 2.0 * math.pi * n_tiles * 0.5 * (u + 1.0)
            tile_z = tile_amp * tile_fade * hip_mask * ((0.5 + 0.5 * math.cos(phase)) ** 0.55)
            course_rip = 0.16 * tile_fade * hip_mask * (0.5 + 0.5 * math.cos(2.0 * math.pi * n_courses * tt_v))

            return r_cur, r_tan, z_base_curve + z_hook + tile_z + course_rip

        ring_list.append(make_ring_3d(top_fn))

    ring_list.append(make_ring_3d(lambda u: (hw_top - 0.35, hw_top - 0.35, h_roof)))

    n_pts = 4 * n_per_side
    bm = bmesh.new()
    v_rings = [[bm.verts.new(p) for p in r] for r in ring_list]
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    for ri in range(len(v_rings) - 1):
        r0, r1 = v_rings[ri], v_rings[ri + 1]
        for i in range(n_pts):
            j = (i + 1) % n_pts
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    roof = finalize_bm(bm, f"Pagoda_Roof_{idx}")

    # ADDITIONS:
    additions: List[bpy.types.Object] = []

    # 1. 4 BOLD MULTI-TIERED KUDARI-MUNE DIAGONAL CORNER HIP RIDGES + UPTURNED ONIGAWARA CORNER FINIALS!
    z_cor_eave_top = eave_z_top(1.0)
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            additions.append(build_kudari_mune_hip_ridge(
                hw_base=hw_base,
                hw_top=hw_top,
                hw_cor=hw_cor,
                h_collar=h_collar,
                z_bot_cor=z_bot_cor,
                z_top_crown=h_roof,
                z_cor_eave=z_cor_eave_top,
                corner_hook=corner_hook,
                sx=sx,
                sy=sy,
                name=f"KudariMune_{idx}_{sx}_{sy}",
            ))

    # 2. INTEGRAL TAPERED TOP ALIGNMENT LUGS (4x universal corner lugs on ALL 5 roofs -> 0 loose pins,
    #    and Sorin Spire + Combo Lamp Neck hot-swap seamlessly on Roof 5!)
    tlx = t["top_lug_xy"]
    lug_coords = [(-tlx, -tlx), (+tlx, -tlx), (-tlx, +tlx), (+tlx, +tlx)]
    for li, (lx_c, ly_c) in enumerate(lug_coords):
        additions.append(make_frustum(
            lx_c, ly_c, h_roof - 0.6, h_roof + t["top_lug_h"],
            t["top_lug_b"], t["top_lug_b"], t["top_lug_t"], t["top_lug_t"],
            f"RoofTopLug_{idx}_{li}"
        ))

    batch_union(roof, additions)

    # CUTOUTS (All strictly 0.00 mm² overhang > 45° when printed upright!):
    cuts: List[bpy.types.Object] = []

    # 1. Underside 4x 45-deg Peaked Sockets matching Story k's Top Lugs (Z = 0 -> 0.00 mm² OH!)
    lx = t["lug_xy"]
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * lx, sy * lx, -0.5, t["lug_h"] + 0.35,
                t["lug_b"] + 2.0 * fc, t["lug_b"] + 2.0 * fc,
                t["lug_t"] + 2.0 * fc, t["lug_t"] + 2.0 * fc,
                f"RoofBotSock_{idx}_{sx}_{sy}"
            ))

    # 2. 4x Corner 42°-Peaked Axis-Aligned Sockets underneath the flying wingtips for Hanging Bronze Futaku Wind-Bells!
    bxy = t["bell_xy"]
    w_bs = 2.0 * cfg["bell_sock_r"]
    tu_bell = (bxy - hw_base) / (hw_cor - hw_base)
    z_bell_soffit = h_collar + tu_bell * (z_bot_cor - h_collar)
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * bxy, sy * bxy,
                z_bell_soffit - 1.5, z_bell_soffit + cfg["bell_sock_d"],
                w_bs, w_bs, w_bs, w_bs, f"BellSock_{idx}_{sx}_{sy}"
            ))

    # 3. Central Tapered Diffuser Bore (Roof 5 tapers at 40° into universal Ø10.8 mm M10 wiring conduit ->
    #    ZERO ceiling overhang AND hot-swappable between Sorin Spire & wired/tealight Lamp Neck!)
    if idx < 5:
        r_b0 = t["r_bore"]
        r_b1 = cfg["tiers"][tier_idx + 1]["r_bore"]
        cuts.append(make_cyl(0.0, 0.0, -1.0, h_roof + 2.0, r_b0, r_b1, 64, f"RoofBore_{idx}", phase=math.pi / 64.0))
    else:
        r_b5 = t["r_bore"]
        r_cond = cfg["m10_conduit_r"]  # 5.4 mm (Ø10.8 mm M10 through-conduit!)
        # Single continuous lofted bore: r=12.0 -> 11.0 (Z=8.2) -> 40.5° funnel -> r=5.4 (Z=14.8) -> through Z=h_roof+2!
        n_c = 64
        ph = math.pi / n_c
        bore_rz = [
            (-1.0,         r_b5),
            (8.2,          r_b5 - 1.0),
            (14.8,         r_cond),     # dr = 5.6 over dz = 6.6 = 40.3 deg -> 0.00 mm² OH46!
            (h_roof + 2.5, r_cond),
        ]
        bm_b5 = bmesh.new()
        b_rings = [
            [bm_b5.verts.new((rr * math.cos(ph + 2.0 * math.pi * i / n_c),
                              rr * math.sin(ph + 2.0 * math.pi * i / n_c), zz)) for i in range(n_c)]
            for (zz, rr) in bore_rz
        ]
        bm_b5.faces.new(list(reversed(b_rings[0])))
        bm_b5.faces.new(b_rings[-1])
        for ri in range(len(b_rings) - 1):
            for i in range(n_c):
                j = (i + 1) % n_c
                bm_b5.faces.new((b_rings[ri][i], b_rings[ri][j], b_rings[ri + 1][j], b_rings[ri + 1][i]))
        cuts.append(finalize_bm(bm_b5, "Roof5ConduitBore"))

    batch_difference(roof, cuts)
    clean_obj(roof)
    seat_z_zero(roof)
    return roof


def build_sorin_spire(cfg: Dict[str, object]) -> bpy.types.Object:
    """Module 13: Slender Openwork 9-Ring Sorin Bronze Finial Spire (`pagoda_sorin_spire.stl`, 51 mm tall)."""
    bw = cfg["sorin_base_w"]
    h = cfg["sorin_h"]
    fc = cfg["fit_clear"]

    hb = 0.5 * bw
    roban_rings = [
        (0.0,  rect_pts(hb - 0.30, hb - 0.30, 0.7)),
        (0.45, rect_pts(hb,        hb,        0.8)),
        (3.6,  rect_pts(hb,        hb,        0.8)),
        (5.2,  rect_pts(hb - 1.3,  hb - 1.3,  1.1)),
        (7.2,  rect_pts(hb - 2.6,  hb - 2.6,  1.7)),
    ]
    spire = make_loft_polygon_stack(roban_rings, "Pagoda_Sorin_Spire")

    profile_rz = [
        (6.4,  5.5),
        (8.0,  5.3),
        (9.8,  3.8),
        (11.0, 4.6),
        (11.7, 4.6),
        (12.5, 2.3),
    ]
    z_k = 12.7
    for k in range(9):
        t_k = k / 8.0
        r_shaft = 2.15 - 0.60 * t_k
        r_ring = 3.85 - 0.85 * t_k
        dr = r_ring - r_shaft
        dz_up = dr * 1.15
        profile_rz.append((z_k,                 r_shaft))
        profile_rz.append((z_k + dz_up,         r_ring))
        profile_rz.append((z_k + dz_up + 0.42,  r_ring))
        profile_rz.append((z_k + dz_up + 0.74,  r_shaft))
        z_k += dz_up + 0.88
    z_fin0 = z_k + 0.25
    profile_rz.extend([
        (z_fin0,        1.65),
        (z_fin0 + 1.5,  2.75),
        (z_fin0 + 2.3,  2.75),
        (z_fin0 + 3.4,  1.55),
        (z_fin0 + 5.6,  2.85),
        (z_fin0 + 7.2,  2.40),
        (h - 1.8,       1.20),
        (h,             0.55),
    ])
    n_seg = 40
    bm_sh = bmesh.new()
    s_rings = [
        [bm_sh.verts.new((rr * math.cos(2.0 * math.pi * i / n_seg), rr * math.sin(2.0 * math.pi * i / n_seg), zz))
         for i in range(n_seg)]
        for (zz, rr) in profile_rz
    ]
    bm_sh.faces.new(list(reversed(s_rings[0])))
    bm_sh.faces.new(s_rings[-1])
    for ri in range(len(s_rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm_sh.faces.new((s_rings[ri][i], s_rings[ri][j], s_rings[ri + 1][j], s_rings[ri + 1][i]))
    shaft_obj = finalize_bm(bm_sh, "SorinShaft")

    fins: List[bpy.types.Object] = [shaft_obj]
    for deg in (0.0, 90.0, 180.0, 270.0):
        fin_rings = [
            (z_fin0 - 0.1, rect_pts_bounds(0.0, 1.35, -0.52, +0.52, 0.0)),
            (z_fin0 + 3.8, rect_pts_bounds(0.0, 4.70, -0.52, +0.52, 0.0)),
            (z_fin0 + 6.4, rect_pts_bounds(0.0, 4.35, -0.48, +0.48, 0.0)),
            (z_fin0 + 8.6, rect_pts_bounds(0.0, 1.35, -0.45, +0.45, 0.0)),
        ]
        fin = make_loft_polygon_stack(fin_rings, f"SuienFin_{deg}")
        bm_hole = bmesh.new()
        hx_c, hz_c = 2.95, z_fin0 + 4.95
        rx_h, rz_h = 0.72, 1.05
        prof_h = [(hx_c, hz_c - rz_h), (hx_c + rx_h, hz_c), (hx_c, hz_c + rz_h), (hx_c - rx_h, hz_c)]
        r0_h = [bm_hole.verts.new((px, -1.2, pz)) for (px, pz) in prof_h]
        r1_h = [bm_hole.verts.new((px, +1.2, pz)) for (px, pz) in prof_h]
        bm_hole.faces.new(r0_h)
        bm_hole.faces.new(list(reversed(r1_h)))
        for hi in range(4):
            hj = (hi + 1) % 4
            bm_hole.faces.new((r0_h[hj], r0_h[hi], r1_h[hi], r1_h[hj]))
        hole_obj = finalize_bm(bm_hole, f"SuienHole_{deg}")
        apply_bool(fin, hole_obj, op="DIFFERENCE", delete_tool=True)

        mat_z = Matrix.Rotation(math.radians(deg), 4, "Z")
        for v in fin.data.vertices:
            v.co = mat_z @ v.co
        fin.data.update()
        clean_obj(fin, merge_dist=0.0)
        fins.append(fin)

    batch_union(spire, fins)

    # 4x Underside 45-deg Peaked Corner Sockets at (±6.6, ±6.6) matching Roof 5's Universal Integral Top Lugs!
    t5 = cfg["tiers"][-1]
    tlx = t5["top_lug_xy"]
    cuts = []
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * tlx, sy * tlx, -0.5, t5["top_lug_h"] + 0.35,
                t5["top_lug_b"] + 2.0 * fc, t5["top_lug_b"] + 2.0 * fc,
                t5["top_lug_t"] + 2.0 * fc, t5["top_lug_t"] + 2.0 * fc,
                f"SorinSock_{sx}_{sy}",
            ))
    batch_difference(spire, cuts)
    clean_obj(spire)
    seat_z_zero(spire)
    return spire


def build_pagoda_lamp_neck(cfg: Dict[str, object]) -> bpy.types.Object:
    """Module 13b (Lampshade Variant — Option A Combo Universal Mount): `pagoda_lamp_neck.stl` (44 mm tall).
    Printed UPRIGHT at 0.08 mm Extra Fine (every flare <= 40.6° -> OH46 = 0.00 mm², ZERO supports!):
      - Stepped square Roban temple pedestal (19.6 x 19.6 mm) matching Roof 5's 4x universal integral top lugs!
      - Turned Japanese antique-bronze lotus riser stem lifting the lampshade cleanly above Roof 5's eaves
      - Flared lotus shade gallery cup (Ø47.2 mm rim, 40.6° lower bowl, 3.4 mm solid gallery wall) combining BOTH modes:
          • Mode 1 (Day-1 Zero Wiring): Recessed Ø39.8 mm × 7.8 mm drop-in standard LED tealight / 5V USB puck well
            + Ø42.4 mm centering lip & 3 radial spider-wire notches (120°) for lightweight linen/Washi shades!
          • Mode 2 (Retail Wired E27/E14 Upgrade): Centered Ø10.4 mm M10 x 1.0 threaded brass lamp-rod bore
            with flat locknut deck at Z=36.2 mm -> braided cord runs invisibly straight down to Plinth!
    """
    bw = cfg["sorin_base_w"]  # 19.6 mm
    h = cfg["lamp_neck_h"]    # 44.0 mm
    fc = cfg["fit_clear"]

    # 1. Stepped square Roban pedestal (Z = 0.0 .. 6.8 mm, identical Kyoto heritage language as Sorin!)
    hb = 0.5 * bw
    roban_rings = [
        (0.0,  rect_pts(hb - 0.30, hb - 0.30, 0.8)),
        (0.45, rect_pts(hb,        hb,        0.9)),
        (3.6,  rect_pts(hb,        hb,        0.9)),
        (5.2,  rect_pts(hb - 1.2,  hb - 1.2,  1.2)),
        (6.8,  rect_pts(hb - 2.3,  hb - 2.3,  1.8)),
    ]
    neck = make_loft_polygon_stack(roban_rings, "Pagoda_Lamp_Neck")

    # 2. Turned Bronze Lotus Stem + Flared Shade Gallery Cup (ONE continuous revolved solid, ALL bevels <= 40.6°!)
    #    Wall check at tealight well floor Z=36.2: r_out=23.3 mm vs r_tl=19.9 mm -> 3.4 mm solid bronze wall!
    profile_rz = [
        (6.0,   7.2),
        (7.8,   7.0),
        (9.4,   8.2),   # Lower Ukebana lotus ring (+1.2 over 1.6 = 36.9°)
        (10.6,  8.2),
        (12.0,  7.2),   # Turned stem waist (2.0 mm radial wall around M10 bore!)
        (14.2,  7.2),
        (15.8,  8.4),   # Mid lotus collar (+1.2 over 1.6 = 36.9°)
        (16.8,  8.4),
        (18.0,  7.8),   # Upper lotus throat
        (23.5, 12.5),   # Flared lotus gallery bowl (+4.7 over 5.5 = 40.5°)
        (29.5, 17.6),   # (+5.1 over 6.0 = 40.4°)
        (35.8, 23.0),   # (+5.4 over 6.3 = 40.6°)
        (36.6, 23.6),   # Subtle rolled gallery lip, Ø47.2 mm outer (+0.6 over 0.8 = 36.9°)
        (h,    23.6),
    ]
    n_seg = 64
    ph = math.pi / n_seg
    bm_cup = bmesh.new()
    c_rings = [
        [bm_cup.verts.new((rr * math.cos(ph + 2.0 * math.pi * i / n_seg),
                           rr * math.sin(ph + 2.0 * math.pi * i / n_seg), zz)) for i in range(n_seg)]
        for (zz, rr) in profile_rz
    ]
    bm_cup.faces.new(list(reversed(c_rings[0])))
    bm_cup.faces.new(c_rings[-1])
    for ri in range(len(c_rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm_cup.faces.new((c_rings[ri][i], c_rings[ri][j], c_rings[ri + 1][j], c_rings[ri + 1][i]))
    cup_obj = finalize_bm(bm_cup, "LampNeckLotusCup")
    apply_bool(neck, cup_obj, op="UNION", delete_tool=True)

    # 3. CUTOUTS (All strictly 0.00 mm² overhang > 45°!):
    t5 = cfg["tiers"][-1]
    tlx = t5["top_lug_xy"]
    cuts: List[bpy.types.Object] = []

    # 3a. 4x Underside 45-deg Peaked Corner Sockets matching Roof 5's Universal Top Lugs!
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * tlx, sy * tlx, -0.5, t5["top_lug_h"] + 0.35,
                t5["top_lug_b"] + 2.0 * fc, t5["top_lug_b"] + 2.0 * fc,
                t5["top_lug_t"] + 2.0 * fc, t5["top_lug_t"] + 2.0 * fc,
                f"NeckSock_{sx}_{sy}",
            ))

    # 3b. Central Ø10.4 mm M10 x 1.0 Threaded Brass Lamp-Rod Through-Bore (Z = -1 .. h+2 -> 0° OH!)
    r_m10 = cfg["m10_pipe_r"]
    cuts.append(make_cyl(0.0, 0.0, -1.0, h + 2.0, r_m10, r_m10, 48, "M10PipeBore", phase=math.pi / 48.0))

    # 3c. Recessed Ø39.8 mm Standard LED Tealight / 5V USB Puck Cradle (opens straight UP -> 0° OH!)
    #     Floor at Z = 36.2 mm gives 7.8 mm deep anti-wobble cradle + 3.4 mm solid outer lotus gallery wall!
    r_tl = cfg["tealight_bore_r"]
    cuts.append(make_cyl(0.0, 0.0, 36.2, h + 2.0, r_tl, r_tl, 64, "UpperTealightWell", phase=math.pi / 64.0))

    # 3d. Crisp Ø42.4 mm Shade-Ring Centering Step (Z = 42.4 .. h+2) + 3x Radial Spider-Wire Notches (120° apart!)
    cuts.append(make_cyl(0.0, 0.0, h - 1.6, h + 2.0, 21.2, 21.2, 64, "ShadeRingSeat", phase=math.pi / 64.0))
    for k in range(3):
        ang = math.radians(30.0 + k * 120.0)
        notch = make_box(-1.6, +1.6, 18.5, 26.0, h - 2.6, h + 2.0, f"SpiderNotch_{k}")
        mat_z = Matrix.Rotation(ang, 4, "Z")
        for v in notch.data.vertices:
            v.co = mat_z @ v.co
        notch.data.update()
        clean_obj(notch, merge_dist=0.0)
        cuts.append(notch)

    batch_difference(neck, cuts)
    clean_obj(neck)
    seat_z_zero(neck)
    return neck


def build_futaku_wind_bell(cfg: Dict[str, object]) -> bpy.types.Object:
    """Module 15: Snap-In Hanging Bronze Futaku Temple Wind-Bell (`pagoda_wind_bell.stl`, ×24 on Plate 2)."""
    r_pin = cfg["bell_pin_r"]
    h_pin = cfg["bell_pin_h"]
    n_oct = 8
    phase = math.pi / 8.0

    profile_up = [
        (0.0,  2.10),
        (0.45, 2.22),
        (0.85, 2.15),
        (1.30, 1.78),
        (2.85, 1.48),
        (3.55, 1.12),
        (3.95, 0.88),
        (4.10, r_pin),
        (4.10 + h_pin - 0.35, r_pin),
        (4.10 + h_pin, r_pin - 0.20),
    ]
    bm_u = bmesh.new()
    u_rings = []
    for zv, rv in profile_up:
        r_v = rv / math.cos(math.pi / 8.0)
        u_rings.append([
            bm_u.verts.new((r_v * math.cos(phase + 2.0 * math.pi * i / n_oct),
                            r_v * math.sin(phase + 2.0 * math.pi * i / n_oct), zv))
            for i in range(n_oct)
        ])
    bm_u.faces.new(list(reversed(u_rings[0])))
    bm_u.faces.new(u_rings[-1])
    for ri in range(len(u_rings) - 1):
        for i in range(n_oct):
            j = (i + 1) % n_oct
            bm_u.faces.new((u_rings[ri][i], u_rings[ri][j], u_rings[ri + 1][j], u_rings[ri + 1][i]))
    bell_up = finalize_bm(bm_u, "Pagoda_Wind_Bell")
    seat_z_zero(bell_up)
    return bell_up


def build_pagoda_diffuser(cfg: Dict[str, object]) -> bpy.types.Object:
    """Module 14: Continuous 32-Flute Tapered Warm-Ivory Shoji Diffuser Core (`pagoda_diffuser_core.stl`)."""
    h = cfg["diff_z1"] - cfg["diff_z0"]
    r0 = cfg["diff_r0"]
    r1 = cfg["diff_r1"]
    t_wall = cfg["diffuser_wall"]
    n_seg = 128
    n_flutes = 32

    bm = bmesh.new()
    v_ob, v_ot, v_ib, v_it = [], [], [], []
    for i in range(n_seg):
        th = 2.0 * math.pi * i / float(n_seg)
        flute = 0.18 * math.cos(n_flutes * th)
        ro0 = r0 - 0.18 + flute
        ro1 = r1 - 0.18 + flute
        v_ob.append(bm.verts.new((ro0 * math.cos(th), ro0 * math.sin(th), 0.0)))
        v_ot.append(bm.verts.new((ro1 * math.cos(th), ro1 * math.sin(th), h)))
        v_ib.append(bm.verts.new(((r0 - t_wall) * math.cos(th), (r0 - t_wall) * math.sin(th), 0.0)))
        v_it.append(bm.verts.new(((r1 - t_wall) * math.cos(th), (r1 - t_wall) * math.sin(th), h)))

    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((v_ob[i], v_ob[j], v_ot[j], v_ot[i]))
        bm.faces.new((v_ib[j], v_ib[i], v_it[i], v_it[j]))
        bm.faces.new((v_ib[i], v_ib[j], v_ob[j], v_ob[i]))
        bm.faces.new((v_ot[i], v_ot[j], v_it[j], v_it[i]))

    diff = finalize_bm(bm, "Pagoda_Diffuser_Core")
    seat_z_zero(diff)
    return diff


# =============================================================================
# 4. MANDATORY MAKER'S MARK, STRICT DFM & EXACT BOOLEAN COLLISION AUDITOR
# =============================================================================

def apply_rear_makers_mark(stone_stl: str, cfg: Dict[str, object]) -> None:
    """Apply flush recessed `cartouche` Maker's Mark to proud Rear (+Y) granite seal tablet of Stone Kidan!"""
    tmp_obj = import_stl(stone_stl, "_tmp_bbox_check")
    zs = [v.co.z for v in tmp_obj.data.vertices]
    z_bbox_mid = 0.5 * (min(zs) + max(zs))
    bpy.data.objects.remove(tmp_obj, do_unlink=True)

    target_z = 6.15
    dv = target_z - z_bbox_mid

    cmd = [
        "python3",
        os.path.join(TOOLS_DIR, "maker_mark.py"),
        "apply",
        stone_stl,
        stone_stl,
        "--mode", "cartouche",
        "--face", "back",
        "--width", f"{cfg['mark_w']:.2f}",
        "--depth", f"{cfg['mark_depth']:.2f}",
        "--du", "0.0",
        "--dv", f"{dv:.3f}",
    ]
    print("Applying Rear Maker's Mark:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    print(res.stdout.strip())
    if res.returncode != 0:
        raise RuntimeError(f"maker_mark.py failed:\n{res.stdout}\n{res.stderr}")


def audit_mesh_dfm(stl_path: str, name: str) -> Dict[str, object]:
    """Strict watertight manifold, floating-island, bed contact & overhang audit."""
    obj = import_stl(stl_path, f"_audit_{name}")
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    vol_cm3 = bm.calc_volume() / 1000.0
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    zmin = min(zs)

    bed_area = 0.0
    oh46_area = 0.0
    oh50_area = 0.0
    oh60_area = 0.0
    max_oh_deg = 0.0
    for f in bm.faces:
        n = f.normal
        a = f.calc_area()
        f_zmax = max(v.co.z for v in f.verts)
        if f_zmax <= zmin + 0.08 and n.z < -0.98:
            bed_area += a
        elif n.z < -0.05:
            oh_deg = math.degrees(math.asin(min(1.0, -n.z)))
            if oh_deg > max_oh_deg:
                max_oh_deg = oh_deg
            if oh_deg > 46.0:
                oh46_area += a
            if oh_deg > 50.0:
                oh50_area += a
            if oh_deg > 60.0:
                oh60_area += a

    local_mins = [
        v for v in bm.verts
        if v.co.z > zmin + 0.25
        and all(e.other_vert(v).co.z >= v.co.z - 1e-4 for e in v.link_edges)
        and any(f.normal.z < -0.71 for f in v.link_faces)
    ]
    visited_v = set()
    floating_islands = 0
    for v in local_mins:
        if v in visited_v:
            continue
        z0 = v.co.z
        stack = [v]
        has_lower = False
        down_faces = set()
        while stack:
            cur = stack.pop()
            if cur in visited_v:
                continue
            visited_v.add(cur)
            for f in cur.link_faces:
                if f.normal.z < -0.71:
                    down_faces.add(f)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.co.z < z0 - 1e-3:
                    has_lower = True
                elif abs(ov.co.z - z0) <= 1e-3 and ov not in visited_v:
                    stack.append(ov)
        if not has_lower and sum(f.calc_area() for f in down_faces) >= 0.15:
            floating_islands += 1

    tri_count = len(bm.faces)
    bm.free()
    bpy.data.objects.remove(obj, do_unlink=True)

    res = {
        "part": name,
        "tris": tri_count,
        "bbox_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        "vol_cm3": round(vol_cm3, 2),
        "non_manifold": nm,
        "boundary": bd,
        "floating_islands": floating_islands,
        "bed_area_mm2": round(bed_area, 1),
        "max_oh_deg": round(max_oh_deg, 1),
        "oh46_mm2": round(oh46_area, 2),
        "oh50_mm2": round(oh50_area, 2),
        "oh60_mm2": round(oh60_area, 2),
    }
    assert nm == 0 and bd == 0, f"MANIFOLD FAIL on {name}: nm={nm}, bd={bd}"
    assert vol_cm3 > 0.0, f"INVERTED VOLUME FAIL on {name}: vol={vol_cm3}"
    assert floating_islands == 0, f"FLOATING ISLAND FAIL on {name}: floating_islands={floating_islands}"
    # Plate 2 UPRIGHT 0.08 mm Extra Fine sweeping roofs: strictly <= 60° (OH60 = 0.00 mm² -> >=67% overlap!)
    if name.startswith("Pagoda_Roof_"):
        assert oh60_area == 0.0, f"OVERHANG >60° FAIL on {name}: oh60={oh60_area:.2f} mm² (max={max_oh_deg:.1f}°)"
    elif name in ("Pagoda_Sorin_Spire", "Pagoda_Lamp_Neck", "Pagoda_Wind_Bell", "Pagoda_Diffuser_Core"):
        assert oh46_area == 0.0, f"OVERHANG >46° FAIL on {name}: oh46={oh46_area:.2f} mm² (max={max_oh_deg:.1f}°)"
    return res


def assemble_world_scene(parts_dir: str, cfg: Dict[str, object], variant: str = "spire") -> Dict[str, bpy.types.Object]:
    """Load all finalized post-mark STLs into exact world coordinates for `spire` or `lampshade` variant."""
    asm: Dict[str, bpy.types.Object] = {}

    def load_at(fname: str, name: str, z_pos: float) -> bpy.types.Object:
        o = import_stl(os.path.join(parts_dir, fname), name)
        translate_mesh(o, 0.0, 0.0, z_pos)
        clean_obj(o, merge_dist=0.0)
        asm[name] = o
        return o

    load_at("pagoda_plinth_base.stl",   "Plinth",   cfg["z_plinth"])
    load_at("pagoda_stone_base.stl",    "Stone",    cfg["z_stone"])
    load_at("pagoda_diffuser_core.stl", "Diffuser", cfg["diff_z0"])

    h_collar = 0.75
    for t in cfg["tiers"]:
        idx = t["idx"]
        load_at(f"pagoda_story_{idx}.stl", f"Story_{idx}", t["z_story"])
        load_at(f"pagoda_roof_{idx}.stl",  f"Roof_{idx}",  t["z_roof"])

        hw_base = 0.5 * t["w_roof_base"]
        hw_cor = 0.5 * t["w_roof_cor"]
        bxy = t["bell_xy"]
        tu_bell = (bxy - hw_base) / (hw_cor - hw_base)
        z_bell_soffit = h_collar + tu_bell * (t["z_bot_cor"] - h_collar)
        z_bell_world = t["z_roof"] + z_bell_soffit - 4.10 - 0.38
        for bi, (sx, sy) in enumerate(((-1.0, -1.0), (+1.0, -1.0), (-1.0, +1.0), (+1.0, +1.0))):
            bo = import_stl(os.path.join(parts_dir, "pagoda_wind_bell.stl"), f"Bell_{idx}_{bi}")
            translate_mesh(bo, sx * bxy, sy * bxy, z_bell_world)
            clean_obj(bo, merge_dist=0.0)
            asm[f"Bell_{idx}_{bi}"] = bo

    if variant == "lampshade":
        load_at("pagoda_lamp_neck.stl", "LampNeck", cfg["z_sorin"])
    else:
        load_at("pagoda_sorin_spire.stl", "Sorin", cfg["z_sorin"])
    return asm


def run_boolean_collision_audit(asm: Dict[str, bpy.types.Object], variant: str = "spire") -> List[Tuple[str, str, float]]:
    """Run strict Blender EXACT Boolean intersection checks across EVERY mating interface (29 pairs)!"""
    pairs = [
        ("Plinth",  "Stone"),
        ("Stone",   "Story_1"),
        ("Plinth",  "Diffuser"),
        ("Stone",   "Diffuser"),
    ]
    for idx in range(1, 6):
        pairs.append((f"Story_{idx}", f"Roof_{idx}"))
        pairs.append((f"Story_{idx}", "Diffuser"))
        pairs.append((f"Roof_{idx}",  "Diffuser"))
        pairs.append((f"Roof_{idx}",  f"Bell_{idx}_0"))
        if idx < 5:
            pairs.append((f"Roof_{idx}", f"Story_{idx + 1}"))
        else:
            pairs.append(("Roof_5", "LampNeck" if variant == "lampshade" else "Sorin"))

    results = []
    for a_name, b_name in pairs:
        obj_a = asm[a_name].copy()
        obj_a.data = asm[a_name].data.copy()
        bpy.context.collection.objects.link(obj_a)
        obj_b = asm[b_name]

        apply_bool(obj_a, obj_b, op="INTERSECT", delete_tool=False)
        bm = bmesh.new()
        bm.from_mesh(obj_a.data)
        vol = abs(bm.calc_volume()) if len(bm.faces) >= 4 else 0.0
        bm.free()
        bpy.data.objects.remove(obj_a, do_unlink=True)
        results.append((a_name, b_name, round(vol, 6)))
        print(f"  [COLLISION CHECK] {a_name:10s} ∩ {b_name:10s} = {vol:.6f} mm³")
        assert vol < 1e-3, f"COLLISION DETECTED between {a_name} and {b_name}: {vol:.4f} mm³!"
    return results


# =============================================================================
# 5. CYCLES MUSEUM STUDIO & TWILIGHT RENDERING (RICH 3-TONE KYOTO PALETTE!)
# =============================================================================

def _make_pbr_mat(name: str, col_a, col_b, rough: float = 0.68, metal: float = 0.0, bump_str: float = 0.10, scale: float = 0.16, ao_fac: float = 0.78):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise_n = nt.nodes.new("ShaderNodeTexNoise")
    noise_n.inputs["Scale"].default_value = scale
    noise_n.inputs["Detail"].default_value = 8.0
    noise_n.inputs["Roughness"].default_value = 0.64

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 6.5

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (*col_b, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (*col_a, 1.0)

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_fac

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.25

    nt.links.new(tex_coord.outputs["Object"], noise_n.inputs["Vector"])
    nt.links.new(noise_n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise_n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_emissive_mat(name: str, col, strength: float, pass_shadow: bool = False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1.0)
    em.inputs["Strength"].default_value = strength
    if pass_shadow:
        lp = nt.nodes.new("ShaderNodeLightPath")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
        nt.links.new(em.outputs["Emission"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_linen_shade_mat(name: str):
    """Translucent warm oatmeal linen / Washi paper shader for realistic table-lamp shade Cycles previews."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.79, 0.67, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.98, 0.84, 0.60, 1.0)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    wave_h = nt.nodes.new("ShaderNodeTexWave")
    wave_h.wave_type = "BANDS"
    wave_h.bands_direction = "Z"
    wave_h.inputs["Scale"].default_value = 18.0
    wave_h.inputs["Distortion"].default_value = 1.6
    wave_h.inputs["Detail"].default_value = 4.0

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4
    noise.inputs["Detail"].default_value = 6.0

    mix_tex = nt.nodes.new("ShaderNodeMix")
    mix_tex.data_type = "FLOAT"
    mix_tex.inputs["Factor"].default_value = 0.45

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.18

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = 0.56

    nt.links.new(tex_coord.outputs["Object"], wave_h.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(wave_h.outputs["Fac"], mix_tex.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix_tex.inputs["B"])
    nt.links.new(mix_tex.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], transl.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_virtual_linen_shade(cfg: Dict[str, object], mat_linen, mat_brass) -> List[bpy.types.Object]:
    """Preview-only translucent oatmeal linen / Washi tapered drum shade + antique-brass spider fitter."""
    z_top_neck = cfg["z_sorin"] + cfg["lamp_neck_h"]
    z_bot = z_top_neck - 16.0          # Clean 28 mm bronze lotus stem reveal above Roof 5's top deck!
    z_top = z_bot + cfg["shade_h"]
    r_bot = cfg["shade_bot_r"]         # Ø210 mm bottom
    r_top = cfg["shade_top_r"]         # Ø164 mm top
    t_sh = 1.2
    n_seg = 96

    bm = bmesh.new()
    v_ob, v_ot, v_ib, v_it = [], [], [], []
    for i in range(n_seg):
        th = 2.0 * math.pi * i / float(n_seg)
        ct, st = math.cos(th), math.sin(th)
        v_ob.append(bm.verts.new((r_bot * ct, r_bot * st, z_bot)))
        v_ot.append(bm.verts.new((r_top * ct, r_top * st, z_top)))
        v_ib.append(bm.verts.new(((r_bot - t_sh) * ct, (r_bot - t_sh) * st, z_bot)))
        v_it.append(bm.verts.new(((r_top - t_sh) * ct, (r_top - t_sh) * st, z_top)))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((v_ob[i], v_ob[j], v_ot[j], v_ot[i]))
        bm.faces.new((v_ib[j], v_ib[i], v_it[i], v_it[j]))
        bm.faces.new((v_ib[i], v_ib[j], v_ob[j], v_ob[i]))
        bm.faces.new((v_ot[i], v_ot[j], v_it[j], v_it[i]))
    shade_obj = finalize_bm(bm, "_Preview_LinenShade")
    shade_obj.data.materials.append(mat_linen)

    # Subtle brass bias-trim rim rings + 3x spider spokes seating inside LampNeck's gallery notches
    metal_objs: List[bpy.types.Object] = []
    z_spider = z_top_neck - 1.1
    r_at_spider = r_bot + ((z_spider - z_bot) / cfg["shade_h"]) * (r_top - r_bot) - t_sh

    for rname, zc, r_in, r_out, hz in (
        ("_Preview_TrimBot",    z_bot + 1.0,    r_bot - 1.4, r_bot + 0.5, 2.0),
        ("_Preview_TrimTop",    z_top - 1.0,    r_top - 1.4, r_top + 0.5, 2.0),
        ("_Preview_SpiderRing", z_spider,       18.2,        21.0,        1.4),
    ):
        bm_r = bmesh.new()
        b0, b1, t0, t1 = [], [], [], []
        for i in range(64):
            th = 2.0 * math.pi * i / 64.0
            ct, st = math.cos(th), math.sin(th)
            b0.append(bm_r.verts.new((r_in * ct,  r_in * st,  zc - 0.5 * hz)))
            b1.append(bm_r.verts.new((r_out * ct, r_out * st, zc - 0.5 * hz)))
            t0.append(bm_r.verts.new((r_in * ct,  r_in * st,  zc + 0.5 * hz)))
            t1.append(bm_r.verts.new((r_out * ct, r_out * st, zc + 0.5 * hz)))
        for i in range(64):
            j = (i + 1) % 64
            bm_r.faces.new((b1[i], b1[j], t1[j], t1[i]))
            bm_r.faces.new((b0[j], b0[i], t0[i], t0[j]))
            bm_r.faces.new((b0[i], b0[j], b1[j], b1[i]))
            bm_r.faces.new((t1[i], t1[j], t0[j], t0[i]))
        ro = finalize_bm(bm_r, rname)
        ro.data.materials.append(mat_brass)
        metal_objs.append(ro)

    for k in range(3):
        ang = math.radians(30.0 + k * 120.0)
        sp = make_box(-1.1, +1.1, 20.4, r_at_spider + 0.4, z_spider - 0.9, z_spider + 0.9, f"_Preview_Spoke_{k}")
        mat_z = Matrix.Rotation(ang, 4, "Z")
        for v in sp.data.vertices:
            v.co = mat_z @ v.co
        sp.data.update()
        sp.data.materials.append(mat_brass)
        metal_objs.append(sp)

    return [shade_obj, *metal_objs]


def render_all_previews(
    asm: Dict[str, bpy.types.Object],
    cfg: Dict[str, object],
    previews_dir: str,
    variant: str = "spire",
) -> None:
    """Render 4-view diagnostic sheet + Moody Twilight Museum Hero + Craft Macro Closeup for Spire or Lampshade!"""
    from PIL import Image, ImageDraw

    os.makedirs(previews_dir, exist_ok=True)
    is_shade = (variant == "lampshade")

    mat_walnut = _make_pbr_mat("EspressoWalnut",  (0.22, 0.12, 0.06), (0.10, 0.05, 0.025), rough=0.48, bump_str=0.05, scale=0.08)
    mat_cedar  = _make_pbr_mat("RoastedCedar",    (0.38, 0.21, 0.10), (0.19, 0.10, 0.045), rough=0.62, bump_str=0.09, scale=0.14)
    mat_roof   = _make_pbr_mat("CharcoalBronze",  (0.18, 0.16, 0.15), (0.07, 0.065, 0.06), rough=0.52, metal=0.22, bump_str=0.11, scale=0.20)
    mat_bronze = _make_pbr_mat("AntiqueBronze",   (0.24, 0.18, 0.13), (0.09, 0.07, 0.05),  rough=0.40, metal=0.48, bump_str=0.08, scale=0.22)
    mat_stone  = _make_pbr_mat("KyotoGranite",    (0.58, 0.54, 0.47), (0.34, 0.31, 0.26),  rough=0.78, bump_str=0.16, scale=0.24)
    mat_brass  = _make_pbr_mat("BrushedBrass",    (0.56, 0.41, 0.19), (0.28, 0.20, 0.09),  rough=0.32, metal=0.82, bump_str=0.04, scale=0.25)
    mat_shoji_day = _make_emissive_mat("ShojiDay", (1.0, 0.72, 0.32), 3.2)

    for k, o in asm.items():
        o.data.materials.clear()
        if k == "Plinth":
            o.data.materials.append(mat_walnut)
        elif k == "Stone":
            o.data.materials.append(mat_stone)
        elif k.startswith("Story_"):
            o.data.materials.append(mat_cedar)
        elif k.startswith("Roof_"):
            o.data.materials.append(mat_roof)
        elif k in ("Sorin", "LampNeck") or k.startswith("Bell_"):
            o.data.materials.append(mat_bronze)
        elif k == "Diffuser":
            o.data.materials.append(mat_shoji_day)

    preview_shade_objs: List[bpy.types.Object] = []
    if is_shade:
        mat_linen = _make_linen_shade_mat("OatmealLinenWashi")
        preview_shade_objs = _build_virtual_linen_shade(cfg, mat_linen, mat_brass)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.85, 0.84, 0.81, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    z_aim_ref = 186.0 if is_shade else 110.0

    key_d = bpy.data.lights.new("SunKey", type="SUN")
    key_d.energy = 4.6
    key_d.angle = math.radians(5.0)
    key_d.color = (1.0, 0.96, 0.90)
    key_o = bpy.data.objects.new("SunKey", key_d)
    bpy.context.collection.objects.link(key_o)
    key_o.location = (-260, -240, 340 if is_shade else 280)
    key_o.rotation_euler = (Vector((0, 0, z_aim_ref)) - key_o.location).to_track_quat("-Z", "Y").to_euler()

    fill_d = bpy.data.lights.new("Fill", type="AREA")
    fill_d.energy = 320000.0
    fill_d.size = 300.0
    fill_d.color = (0.88, 0.92, 1.0)
    fill_o = bpy.data.objects.new("Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.location = (260, -180, 220 if is_shade else 180)
    fill_o.rotation_euler = (Vector((0, 0, z_aim_ref)) - fill_o.location).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("Cam")
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o

    def aim(loc, tgt, ctype="PERSP", val=58.0):
        cam_d.type = ctype
        if ctype == "ORTHO":
            cam_d.ortho_scale = val
        else:
            cam_d.lens = val
        cam_o.location = Vector(loc)
        cam_o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    # 1. 4-View Diagnostic Sheet
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.cycles.samples = 40
    if is_shade:
        z_lamp_total = cfg["z_sorin"] + cfg["lamp_neck_h"] - 16.0 + cfg["shade_h"]
        z_mid = 0.5 * z_lamp_total + 12.0  # Offset slightly up to clear the 34 px top label strip cleanly
        diag_views = [
            ("Front Elevation (-Y) - Lampshade Edition (Virtual Linen)", (0, -580, z_mid),  (0, 0, z_mid), "ORTHO", 446.0),
            ("Rear Elevation (+Y) - Maker's Mark & Combo Neck",        (0, +580, z_mid),  (0, 0, z_mid), "ORTHO", 446.0),
            ("Top Plan (+Z) - Ø210 mm Linen Shade & Spider Mount",     (0, -0.1, 600),    (0, 0, z_mid), "ORTHO", 268.0),
            ("3/4 Isometric - Kyoto Pagoda Table Lamp v3.1",           (-440, -510, 315), (0, 0, z_mid), "PERSP", 47.0),
        ]
    else:
        z_mid = 0.5 * cfg["z_total"] + 2.0
        diag_views = [
            ("Front Elevation (-Y) - True Sori Curl & Kudari-mune", (0, -420, z_mid),  (0, 0, z_mid), "ORTHO", 290.0),
            ("Rear Elevation (+Y) - Maker's Mark Tablet",           (0, +420, z_mid),  (0, 0, z_mid), "ORTHO", 290.0),
            ("Top Plan (+Z) - Raised Diagonal Hip Ridges",          (0, -0.1, 440),    (0, 0, z_mid), "ORTHO", 158.0),
            ("3/4 Isometric - Kyoto 5-Tier Pagoda v3.1",            (-305, -345, 228), (0, 0, z_mid), "PERSP", 52.0),
        ]
    panels = []
    for idx, (lbl, loc, tgt, ctype, val) in enumerate(diag_views):
        aim(loc, tgt, ctype, val)
        tmp = os.path.join(previews_dir, f"_tmp_diag_{idx}.png")
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = Image.open(tmp).convert("RGB")
        draw = ImageDraw.Draw(im)
        draw.rectangle([(0, 0), (640, 34)], fill=(24, 24, 26))
        draw.text((14, 10), lbl, fill=(245, 240, 225))
        panels.append(im)
        os.remove(tmp)

    sheet = Image.new("RGB", (1280, 1280), (30, 30, 30))
    sheet.paste(panels[0], (0, 0))
    sheet.paste(panels[1], (640, 0))
    sheet.paste(panels[2], (0, 640))
    sheet.paste(panels[3], (640, 640))
    diag_path = os.path.join(previews_dir, "diagnostic_views.png")
    sheet.save(diag_path)
    print(f"Saved diagnostic 4-view sheet -> {diag_path}")

    table = make_box(-750, 750, -750, 750, -8.0, 0.0, "StudioTable")
    table.data.materials.append(_make_pbr_mat("WalnutTable", (0.24, 0.14, 0.08), (0.12, 0.065, 0.035), rough=0.36, bump_str=0.04, scale=0.05))

    # 2. Moody Museum Twilight Hero Render
    bg.inputs["Color"].default_value = (0.09, 0.10, 0.13, 1.0)
    bg.inputs["Strength"].default_value = 0.44
    key_d.energy = 1.6 if is_shade else 1.8
    key_d.color = (0.94, 0.95, 1.0)
    fill_d.energy = 90000.0
    fill_d.color = (1.0, 0.92, 0.82)

    rim_d = bpy.data.lights.new("WarmRim", type="AREA")
    rim_d.energy = 210000.0
    rim_d.size = 240.0
    rim_d.color = (1.0, 0.84, 0.62)
    rim_o = bpy.data.objects.new("WarmRim", rim_d)
    bpy.context.collection.objects.link(rim_o)
    rim_o.location = (240, 220, 310 if is_shade else 260)
    rim_o.rotation_euler = (Vector((0, 0, 185 if is_shade else 125)) - rim_o.location).to_track_quat("-Z", "Y").to_euler()

    for li, t_tier in enumerate(cfg["tiers"]):
        lz = t_tier["z_story"] + 0.50 * t_tier["h_story"]
        ld = bpy.data.lights.new(f"ShojiLight_{li}", type="POINT")
        ld.energy = 44000.0 * (1.0 - 0.10 * li)
        ld.shadow_soft_size = 5.0
        ld.color = (1.0, 0.58, 0.18)
        lo = bpy.data.objects.new(f"ShojiLight_{li}", ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (0.0, 0.0, lz)

    bulb_o = None
    if is_shade:
        # Warm 2700K table-lamp bulb inside linen/Washi shade casting raking downlight over all 5 upturned roofs!
        bulb_d = bpy.data.lights.new("ShadeWarmBulb", type="POINT")
        bulb_d.energy = 260000.0
        bulb_d.shadow_soft_size = 18.0
        bulb_d.color = (1.0, 0.72, 0.36)
        bulb_o = bpy.data.objects.new("ShadeWarmBulb", bulb_d)
        bpy.context.collection.objects.link(bulb_o)
        bulb_o.location = (0.0, 0.0, cfg["z_sorin"] + cfg["lamp_neck_h"] + 46.0)

    asm["Diffuser"].data.materials.clear()
    asm["Diffuser"].data.materials.append(_make_emissive_mat("ShojiTwilight", (1.0, 0.66, 0.24), 18.0, pass_shadow=True))

    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.cycles.samples = 96
    if is_shade:
        aim((-335, -595, 206), (0.0, 0.0, 186.0), "PERSP", 56.0)
    else:
        aim((-240, -425, 134), (0.0, 0.0, 126.0), "PERSP", 56.0)
    twilight_path = os.path.join(previews_dir, "twilight_pagoda_hero.png")
    scene.render.filepath = twilight_path
    bpy.ops.render.render(write_still=True)
    print(f"Saved Twilight Pagoda Hero ({variant}) -> {twilight_path}")

    # 3. Daylight Architectural Craft Macro Closeup
    bg.inputs["Color"].default_value = (0.87, 0.86, 0.83, 1.0)
    bg.inputs["Strength"].default_value = 0.72
    key_d.energy = 4.6
    key_d.color = (1.0, 0.96, 0.90)
    fill_d.energy = 260000.0
    rim_d.energy = 0.0
    if bulb_o is not None:
        bulb_o.data.energy = 0.0
    asm["Diffuser"].data.materials.clear()
    asm["Diffuser"].data.materials.append(_make_emissive_mat("ShojiDaySoft", (1.0, 0.70, 0.28), 5.5, pass_shadow=True))

    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1000
    scene.cycles.samples = 80
    if is_shade:
        # Hide preview shade so user sees the printed Option A Combo Lotus Lamp Neck + Roof 5 Kudari-mune in crystal macro!
        for po in preview_shade_objs:
            po.hide_render = True
        z_neck_mid = cfg["z_sorin"] + 0.50 * cfg["lamp_neck_h"]
        key_o.location = (-180, -210, z_neck_mid + 160)
        key_o.rotation_euler = (Vector((0, 0, z_neck_mid)) - key_o.location).to_track_quat("-Z", "Y").to_euler()
        aim((-78, -112, z_neck_mid + 48), (0.0, 0.0, z_neck_mid - 2.0), "PERSP", 64.0)
        macro_path = os.path.join(previews_dir, "craft_closeup_lamp_neck.png")
    else:
        key_o.location = (220, 260, 230)
        key_o.rotation_euler = (Vector((0, 0, 50)) - key_o.location).to_track_quat("-Z", "Y").to_euler()
        aim((128, 215, 76), (0.0, 0.0, 50.0), "PERSP", 64.0)
        macro_path = os.path.join(previews_dir, "craft_closeup_eaves_and_mark.png")
    scene.render.filepath = macro_path
    bpy.ops.render.render(write_still=True)
    print(f"Saved Craft Macro Closeup ({variant}) -> {macro_path}")


# =============================================================================
# 6. MAIN ENTRYPOINT
# =============================================================================

def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Kyoto 5-Tier Pagoda v3.1 STLs & renders (Spire + Lampshade).")
    parser.add_argument("--variant", choices=["spire", "lampshade", "both"], default="both")
    parser.add_argument("--skip-renders", action="store_true")
    args = parser.parse_args(argv)

    cfg = get_config()
    parts_dir = os.path.join(PROJ_DIR, "parts")
    os.makedirs(parts_dir, exist_ok=True)

    # Clean obsolete loose lug pin STL from v2.0 if present
    old_pin = os.path.join(parts_dir, "pagoda_lug_pin.stl")
    if os.path.exists(old_pin):
        os.remove(old_pin)

    print("\n======================================================================")
    print(f"Building Venera Monument #02: Kyoto 5-Tier Pagoda — v3.1 ({args.variant})")
    print(f"Footprint: {cfg['plinth_w']:.1f}×{cfg['plinth_w']:.1f} mm | Spire Height: {cfg['z_total']:.1f} mm | Neck Top: {cfg['z_sorin'] + cfg['lamp_neck_h']:.1f} mm")
    print("======================================================================\n")

    reset_scene()
    parts_to_export: List[Tuple[str, str]] = []

    print("[1/8] Building Sleek Gallery Dark Walnut Plinth Base (118×118×13 mm)...")
    plinth = build_pagoda_plinth(cfg)
    export_stl(plinth, os.path.join(parts_dir, "pagoda_plinth_base.stl"))
    parts_to_export.append(("pagoda_plinth_base.stl", "Pagoda_Plinth_Base"))

    print("[2/8] Building 3-Tier Molded Kyoto Granite Kidan Foundation w/ 5-Step Stairs...")
    stone = build_pagoda_stone_base(cfg)
    stone_stl = os.path.join(parts_dir, "pagoda_stone_base.stl")
    export_stl(stone, stone_stl)
    parts_to_export.append(("pagoda_stone_base.stl", "Pagoda_Stone_Base"))

    print("[3/8] Building 5 Detailed Timber Stories (Open Koran rails, Kumiko grids, Tokyou brackets)...")
    for ti in range(5):
        st_obj = build_pagoda_story(cfg, ti)
        fn = f"pagoda_story_{ti + 1}.stl"
        export_stl(st_obj, os.path.join(parts_dir, fn))
        parts_to_export.append((fn, f"Pagoda_Story_{ti + 1}"))

    print("[4/8] Building 5 UPRIGHT True-Sori Kawara Roofs w/ v3.1 OH Margin & Universal Roof 5 Conduit...")
    for ti in range(5):
        rf_obj = build_pagoda_roof(cfg, ti)
        fn = f"pagoda_roof_{ti + 1}.stl"
        export_stl(rf_obj, os.path.join(parts_dir, fn))
        parts_to_export.append((fn, f"Pagoda_Roof_{ti + 1}"))

    print("[5/8] Building Slender Openwork 9-Ring Sorin Finial Spire (Hot-Swappable 4-Lug Base)...")
    sorin = build_sorin_spire(cfg)
    export_stl(sorin, os.path.join(parts_dir, "pagoda_sorin_spire.stl"))
    parts_to_export.append(("pagoda_sorin_spire.stl", "Pagoda_Sorin_Spire"))

    print("[6/8] Building Option A Combo Universal Lamp Neck (M10 Brass Bore + Ø39.8 mm Tealight Well)...")
    neck = build_pagoda_lamp_neck(cfg)
    export_stl(neck, os.path.join(parts_dir, "pagoda_lamp_neck.stl"))
    parts_to_export.append(("pagoda_lamp_neck.stl", "Pagoda_Lamp_Neck"))

    print("[7/8] Building Snap-In Hanging Bronze Futaku Wind-Bells (×20 + 4 spares)...")
    bell = build_futaku_wind_bell(cfg)
    export_stl(bell, os.path.join(parts_dir, "pagoda_wind_bell.stl"))
    parts_to_export.append(("pagoda_wind_bell.stl", "Pagoda_Wind_Bell"))

    print("[8/8] Building Continuous 32-Flute Tapered Warm-Ivory Shoji Diffuser Core...")
    diff = build_pagoda_diffuser(cfg)
    export_stl(diff, os.path.join(parts_dir, "pagoda_diffuser_core.stl"))
    parts_to_export.append(("pagoda_diffuser_core.stl", "Pagoda_Diffuser_Core"))

    # Mandatory Maker's Mark BEFORE running manifold, overhang & Boolean collision audits!
    print("\n--- Applying Mandatory Rear Maker's Mark (`cartouche` on +Y Stone Kidan) ---")
    apply_rear_makers_mark(stone_stl, cfg)

    print("\n--- Running Strict DFM, Floating-Island & Watertight Manifold Audit (All 16 Unique Parts, Post-Mark) ---")
    reset_scene()
    dfm_reports = []
    for fname, pname in parts_to_export:
        rep = audit_mesh_dfm(os.path.join(parts_dir, fname), pname)
        dfm_reports.append(rep)
        print(
            f"  [PASS] {pname:22s} | {rep['tris']:6d} tris | "
            f"{rep['bbox_mm'][0]:5.1f}×{rep['bbox_mm'][1]:5.1f}×{rep['bbox_mm'][2]:5.1f} mm | "
            f"vol={rep['vol_cm3']:6.2f} cm³ | bed={rep['bed_area_mm2']:6.1f} mm² | "
            f"maxOH={rep['max_oh_deg']:4.1f}° OH46={rep['oh46_mm2']:.1f} OH60={rep['oh60_mm2']:.2f} | "
            f"fl={rep['floating_islands']} nm={rep['non_manifold']} bd={rep['boundary']}"
        )

    variants_to_run = ["spire", "lampshade"] if args.variant == "both" else [args.variant]
    for var in variants_to_run:
        print(f"\n--- Running Exact 3D Boolean Collision Simulation ({var.upper()} Edition — 29 Pairs!) ---")
        reset_scene()
        asm = assemble_world_scene(parts_dir, cfg, variant=var)
        col_results = run_boolean_collision_audit(asm, variant=var)

        report_name = "verification_report.json" if var == "spire" else "verification_report_lampshade.json"
        audit_path = os.path.join(PROJ_DIR, report_name)
        with open(audit_path, "w") as fp:
            json.dump(
                {
                    "project": f"kyoto_pagoda_lamp_v3_1_{var}",
                    "variant": var,
                    "config": cfg,
                    "dfm_parts": dfm_reports,
                    "boolean_collisions": [{"a": a, "b": b, "vol_mm3": v} for a, b, v in col_results],
                },
                fp,
                indent=2,
            )
        print(f"\nAll 16 DFM, Floating-Island & 29 Boolean collision checks ({var.upper()}) PASSED! Report -> {audit_path}")

        if not args.skip_renders:
            pdir = os.path.join(PROJ_DIR, "previews" if var == "spire" else "previews_lampshade")
            print(f"\n--- Rendering v3.1 {var.upper()} Diagnostic Sheet, Twilight Hero & Craft Macro ---")
            render_all_previews(asm, cfg, pdir, variant=var)


if __name__ == "__main__":
    main()
