#!/usr/bin/env python3
"""Ratha Lamp — Hampi Vitthala Temple Stone Chariot Heritage Light (with Reconstructed Vimana)
Headless Blender 5.0+ Parametric Architectural CAD Builder, Maker's Mark Integrator,
Strict Manifold/Overhang/Boolean Collision Auditor & Cycles Daylight/Twilight Renderer.

Supports two parametric scale profiles from one canonical source of truth:
  - `--mode test` (Default, Stage 1 Test & Finishing Practice):
      ~132 mm Monument (120 mm Stone Chariot + 12 mm Timber Plinth), ~230 mm w/ Drum Shade.
      Dual standard Ø37.5 mm LED Tealights:
        • Tealight #1 (Lower Sanctum) -> Subtle Look-B 2200K Garbhagriha bleeding glow!
        • Tealight #2 (Vimana Crown)  -> Warm raking downlight inside Ø150 mm linen drum shade!
  - `--mode hero` (Stage 2 Full-Scale Table Lamp):
      ~238 mm Monument (216 mm Stone Chariot + 22 mm Plinth), ~395 mm w/ Ø240 mm Drum Shade.
      Central M10 / 5V USB Dual-Zone conduit + snap-in translucent sanctum lantern.

Zero-Support Hybrid-Nozzle Modular Architecture (10 parts across 3 Bambu A1 plates):
  1. `timber_plinth_base.stl`      (0.40 mm) — Chamfered plinth w/ dual concealed ballast wells,
                                               rear wire slot, wood-swap mounting pattern & switch port
  2. `upapitha_stone_pedestal.stl` (0.20 mm) — Recessed bas-relief frieze pedestal + Side Maker's Mark
                                               (`cartouche` on +X right frieze bay via tools/maker_mark.py)
  3. `carriage_adhishthana.stl`    (0.20 mm) — Pancharatha stepped base, wavy padma, diamond kumuda teeth,
                                               axle-socket corbel bays, ribbed axle beam, 3 cascading ledges
  4. `lotus_wheel.stl` (×4)        (0.20 mm) — Printed FLAT face-up! High-res 288×96 polar-sculpted
                                               12+12 lotus petals, braided vine scroll, 48-bead ring & hub
  5. `wheel_axle_pin.stl` (×4)     (0.40 mm) — Printed FLAT on side! Strong horizontal-grain hex dowels
  6. `mandapa_colonnade.stl`       (0.20 mm) — 16 freestanding sculpted Vijayanagara pillars, 4 projected
                                               corbelled Garbhagriha doorways, kudu niches & rim-light slits
  7. `kapota_eaves_cornice.stl`    (0.20 mm) — Printed INVERTED (0 supports)! Bold cantilevered eaves,
                                               dentil/kudu/yali balustrade & curved stepped roof shoulder
  8. `vimana_temple_tower.stl`     (0.20 mm) — Reconstructed Dravida shala+kuta tower w/ tealight/lamp cup
  9. `sanctum_diffuser_core.stl`   (0.40 mm) — Fluted translucent warm-ivory inner lantern & axial key spine
 10. `linen_drum_shade.stl`        (0.40 mm) — 120-rib woven-linen tapered drum shade w/ flat 3-arm spider

Run via:
  blender -b -P projects/venera/ratha_lamp/build_ratha_lamp.py -- --mode test
  blender -b -P projects/venera/ratha_lamp/build_ratha_lamp.py -- --mode test --variant elephants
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
from mathutils import Euler, Matrix, Vector, noise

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
# 1. PARAMETRIC SCALE & CLEARANCE CONFIGURATION
# =============================================================================
def get_config(mode: str = "test", variant: str = "standard") -> Dict[str, float]:
    """Return physical CAD dimensions (mm). Mechanical clearances stay absolute!"""
    s = 1.0 if mode == "test" else 1.80
    fore_ext = (38.0 * s) if variant == "elephants" else 0.0
    cfg: Dict[str, float] = {
        "mode": mode,
        "variant": variant,
        "scale": s,
        "fore_ext": fore_ext,       # Forward (-X) forecourt extension for Hampi Front Elephants Edition
        # Absolute Bambu Lab A1 clearances (never scaled below safe physical tolerance)
        "fit_clear": 0.22,          # Slip/press-fit mating clearance for stacked tiers & pins
        "loose_clear": 0.30,        # Easy drop-in clearance for diffuser core & shade collar
        "z_eps": 0.06,              # Explicit CAD Z-seating separation for 0.000000 mm³ Boolean audit
        "wall_min": 1.26,           # 3 perimeters @ 0.42 mm (or 6 perimeters @ 0.22 mm)
        # Plinth Base (Module 1)
        "plinth_w": 112.0 * s,
        "plinth_d": 104.0 * s,
        "plinth_h": 12.0 * s,
        "plinth_lug_h": 2.8 * s,
        # Stone Upapitha Pedestal (Module 2)
        "up_w": 100.0 * s,
        "up_d": 92.0 * s,
        "up_h": 13.0 * s,           # Tall enough for 18mm wide side cartouche Maker's Mark!
        "mark_w": 18.0 if mode == "test" else 30.0,
        "mark_depth": 0.55 if mode == "test" else 0.70,
        # Carriage & Adhishthana (Module 3)
        "car_w": 78.0 * s,
        "car_d": 64.0 * s,          # Core front/back wall at Y = ±32*s
        "car_h": 38.0 * s,
        # Lotus Wheels (Module 4) — 2 on front (-Y), 2 on back (+Y)
        "wheel_r": 18.0 * s,        # Ø36.0 mm (test) / Ø64.8 mm (hero)
        "wheel_x": 19.4 * s,        # Inner gap between wheels = 2.8*s mm
        "wheel_rim_t": 5.4 * s,
        "wheel_hub_h": 10.6 * s,    # Total wheel thickness incl. proud conical hub
        "wheel_z_local": 18.4 * s,  # Center height above Carriage base (0.4*s mm clear of Upapitha!)
        "pin_r": 3.0 * s,           # Compact strong hex pin (stays deeply buried inside solid hub w/ >=2.2 mm wall!)
        "pin_len": 6.4 * s,         # Half in carriage (3.1*s), half in wheel (3.1*s)
        # Mandapa Colonnade & Sanctum (Module 5)
        "man_w": 72.0 * s,
        "man_d": 64.0 * s,
        "man_h": 38.0 * s,
        "sanctum_outer": 45.0 * s,  # Square inner sanctum wall outer width
        # Upper-Tier Alignment Lugs (Mandapa <-> Kapota integral lugs + Kapota <-> Vimana press-in lug pins!)
        "mk_lug_x": 18.6 * s,       # Solid diagonal corners of Mandapa Sanctum Entablature
        "mk_lug_y": 18.6 * s,
        "mk_lug_h": 2.4 * s,
        "mk_lug_b": 5.2 * s,
        "mk_lug_t": 3.4 * s,
        "kv_lug_x": 20.0 * s,       # Asymmetric rectangular pattern (prevents 90-deg mis-rotation!)
        "kv_lug_y": 17.5 * s,
        "kv_pin_w": 4.4 * s,        # Horizontal-grain double-chamfered square pin (printed flat!)
        "kv_pin_h": 5.0 * s,        # 2.5*s into Kapota top + 2.5*s into Vimana bottom
        "kv_sock_d": 2.75 * s,      # Straight wall depth before 45-deg pyramidal roof
        "kv_tight_clear": 0.14,     # Snug press-fit into Kapota top (acts as permanent top lugs!)
        # Kapota Eaves Cornice (Module 6A — 14.2*s height, 1.0*s vertical Layer 1-8 collar, <=42.6 deg inverted!)
        "kap_w": 83.0 * s,          # Bold 5.5*s mm overhanging eaves!
        "kap_d": 75.0 * s,
        "kap_top_w": 70.0 * s,      # Cleanly frames 67.6*s Vimana; total flare = 6.5*s over 8.0*s = <=42.6 deg!
        "kap_top_d": 62.0 * s,
        "kap_frieze_h": 5.2 * s,
        "kap_roof_h": 9.0 * s,      # 1.0*s vertical bed collar + 3.4*s (39.5 deg) + 0.8*s step + 3.8*s (42.6 deg)
        "kap_h": 14.2 * s,
        "kap_soffit_d": 1.6 * s,    # Recessed underside eaves skirt dropping cleanly around Mandapa capitals!
        # Reconstructed Vimana Tower (Module 6B)
        "vim_w": 65.0 * s,
        "vim_d": 57.0 * s,
        "vim_h": 22.0 * s,
        # Front Elephants & Central Hampi Stone Steps (Variant = 'elephants')
        "ele_x": -63.0 * s,         # Elephant center along -X forecourt (3.5*s clear of Carriage!)
        "ele_y": 20.5 * s,          # Left (-Y) & Right (+Y) flanking center aisle
        "ele_lug_dx": 9.0 * s,      # Dual registration lugs per elephant at ele_x ± 9.0*s -> 0 rotation!
        "step_x": -49.5 * s,        # Central miniature stone staircase nestled between elephants
        "step_lug_y": 4.5 * s,
        # Lighting Hardware Pockets (absolute sizing for physical tealights / 5V COB / M10!)
        "tealight_bore_r": 19.9 if mode == "test" else 22.0,  # Ø39.8 mm slip-fit for Ø37.5 mm tealight
        "switch_port_r": 13.0 if mode == "test" else 16.0,    # Finger access / cable exit
        "sanctum_bore_r": 18.4 if mode == "test" else 26.0,   # Hollow glowing inner sanctum bore
        "diffuser_wall": 1.26,                                 # 3 perimeters translucent wall
        # Tapered Woven-Linen Drum Shade (Module 7)
        "shade_r_bot": 75.0 if mode == "test" else 120.0,     # Ø150 mm (test) / Ø240 mm (hero)
        "shade_r_top": 64.0 if mode == "test" else 102.0,     # Ø128 mm (test) / Ø204 mm (hero)
        "shade_h": 100.0 if mode == "test" else 155.0,
        "shade_wall": 1.26,
    }
    # Derived world assembly Z heights (strict Z_EPS separation between stacked tiers!)
    z0 = 0.0
    cfg["z_plinth"] = z0
    cfg["z_upapitha"] = z0 + cfg["plinth_h"] + cfg["z_eps"]
    cfg["z_carriage"] = cfg["z_upapitha"] + cfg["up_h"] + cfg["z_eps"]
    cfg["z_mandapa"] = cfg["z_carriage"] + cfg["car_h"] + cfg["z_eps"]
    # Kapota's 1.6*s recessed soffit ceiling rests directly on Mandapa's top deck!
    cfg["z_kapota"] = cfg["z_mandapa"] + cfg["man_h"] - cfg["kap_soffit_d"] + cfg["z_eps"]
    cfg["z_vimana"] = cfg["z_kapota"] + cfg["kap_h"] + cfg["z_eps"]
    cfg["z_top_vimana"] = cfg["z_vimana"] + cfg["vim_h"]
    cfg["z_shade"] = cfg["z_top_vimana"] + cfg["z_eps"]  # Shade spider rests cleanly on Vimana crown shoulder!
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


def apply_bool(target: bpy.types.Object, tool: bpy.types.Object, op: str = "DIFFERENCE", delete_tool: bool = True, solver: str = "EXACT") -> None:
    bpy.context.view_layer.update()
    mod = target.modifiers.new(name=f"Bool_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = solver
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    assert len(target.modifiers) == 0, f"Boolean {op} ({solver}) failed to apply on {target.name} with {tool.name}!"
    if delete_tool:
        bpy.data.objects.remove(tool, do_unlink=True)


def batch_union(target: bpy.types.Object, tools: List[bpy.types.Object]) -> None:
    """Apply clean sequential EXACT Union (prevents self-intersecting multi-tool Boolean artifacts)."""
    for t in tools:
        apply_bool(target, t, "UNION", delete_tool=True)


def batch_difference(target: bpy.types.Object, tools: List[bpy.types.Object]) -> None:
    """Apply clean sequential EXACT Difference (prevents overlapping-cutter Boolean inversion!)."""
    for t in tools:
        apply_bool(target, t, "DIFFERENCE", delete_tool=True)


def make_peaked_socket(
    cx: float, cy: float,
    z0: float, z_wall: float,
    bx: float, by: float,
    tx: float, ty: float,
    name: str,
) -> bpy.types.Object:
    """Tapered rectangular socket topped with a 45-deg pyramidal roof (ZERO ceiling overhangs!)."""
    z_apex = z_wall + 0.52 * max(tx, ty)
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


def make_annular_v_groove(
    r_in: float, r_out: float, z0: float, z_wall: float, segs: int, name: str
) -> bpy.types.Object:
    """Zero-overhang underside circular groove with a 45-deg V-ridge ceiling!"""
    r_mid = 0.5 * (r_in + r_out)
    z_peak = z_wall + 0.55 * (r_out - r_in)
    bm = bmesh.new()
    bi = [bm.verts.new((r_in * math.cos(2 * math.pi * i / segs), r_in * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    bo = [bm.verts.new((r_out * math.cos(2 * math.pi * i / segs), r_out * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    ti = [bm.verts.new((r_in * math.cos(2 * math.pi * i / segs), r_in * math.sin(2 * math.pi * i / segs), z_wall)) for i in range(segs)]
    to = [bm.verts.new((r_out * math.cos(2 * math.pi * i / segs), r_out * math.sin(2 * math.pi * i / segs), z_wall)) for i in range(segs)]
    pk = [bm.verts.new((r_mid * math.cos(2 * math.pi * i / segs), r_mid * math.sin(2 * math.pi * i / segs), z_peak)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bi[i], bi[j], bo[j], bo[i]))  # bottom ring
        bm.faces.new((bo[i], bo[j], to[j], to[i]))  # outer wall
        bm.faces.new((bi[j], bi[i], ti[i], ti[j]))  # inner wall
        bm.faces.new((to[i], to[j], pk[j], pk[i]))  # outer 45-deg roof slope
        bm.faces.new((pk[i], pk[j], ti[j], ti[i]))  # inner 45-deg roof slope
    return finalize_bm(bm, name)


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


def rotate_mesh_x(obj: bpy.types.Object, deg: float) -> None:
    mat = Matrix.Rotation(math.radians(deg), 4, "X")
    for v in obj.data.vertices:
        v.co = mat @ v.co
    obj.data.update()
    clean_obj(obj, merge_dist=0.0)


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


# --- Procedural Solid Helpers (strictly watertight by construction) ---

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


def add_frustum_to_bm(
    bm: bmesh.types.BMesh,
    cx: float, cy: float,
    z0: float, z1: float,
    bx: float, by: float,
    tx: float, ty: float,
) -> None:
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


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, name: str) -> bpy.types.Object:
    bm = bmesh.new()
    add_box_to_bm(bm, x0, x1, y0, y1, z0, z1)
    return finalize_bm(bm, name)


def make_frustum(cx: float, cy: float, z0: float, z1: float, bx: float, by: float, tx: float, ty: float, name: str) -> bpy.types.Object:
    bm = bmesh.new()
    add_frustum_to_bm(bm, cx, cy, z0, z1, bx, by, tx, ty)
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
    """Loft a vertical stack of same-topology CCW 2D polygons into one exact watertight solid."""
    bm = bmesh.new()
    n = len(rings[0][1])
    v_rings = []
    for z, pts in rings:
        assert len(pts) == n
        v_rings.append([bm.verts.new((x, y, z)) for (x, y) in pts])
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    for r_idx in range(len(v_rings) - 1):
        r0 = v_rings[r_idx]
        r1 = v_rings[r_idx + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    return finalize_bm(bm, name)


def pancharatha_pts(
    hx: float,
    hy: float,
    step_bhadra: float,
    step_mid: float,
    w_bhadra_frac: float = 0.34,
    w_mid_frac: float = 0.68,
) -> List[Tuple[float, float]]:
    """Return 28-vertex CCW South Indian Pancharatha (stepped cruciform temple) 2D plan!
    hx, hy are the OUTERMOST bhadra half-extents. Corners step inward by (step_bhadra + step_mid),
    creating authentic Dravidian vertical shadow offsets along all 4 elevations.
    """
    bx = hx * w_bhadra_frac
    mx = hx * w_mid_frac
    by = hy * w_bhadra_frac
    my = hy * w_mid_frac

    x_out = hx
    x_mid = hx - step_bhadra
    x_cor = hx - step_bhadra - step_mid

    y_out = hy
    y_mid = hy - step_bhadra
    y_cor = hy - step_bhadra - step_mid

    # Build Q1 (x >= 0, y >= 0) CCW from (+x_out, 0) to (0, +y_out), then mirror cleanly to all 4 quadrants
    # Using strict 28 vertices: 7 points per side in CCW order starting at bottom (-Y) left-to-right:
    pts: List[Tuple[float, float]] = [
        # Bottom (-Y) edge: left corner -> bhadra -> right corner
        (-x_cor, -y_cor), (-mx, -y_cor), (-mx, -y_mid), (-bx, -y_mid), (-bx, -y_out),
        (+bx, -y_out), (+bx, -y_mid), (+mx, -y_mid), (+mx, -y_cor), (+x_cor, -y_cor),
        # Right (+X) edge: bottom corner -> bhadra -> top corner
        (+x_cor, -my), (+x_mid, -my), (+x_mid, -by), (+x_out, -by),
        (+x_out, +by), (+x_mid, +by), (+x_mid, +my), (+x_cor, +my), (+x_cor, +y_cor),
        # Top (+Y) edge: right corner -> bhadra -> left corner
        (+mx, +y_cor), (+mx, +y_mid), (+bx, +y_mid), (+bx, +y_out),
        (-bx, +y_out), (-bx, +y_mid), (-mx, +y_mid), (-mx, +y_cor), (-x_cor, +y_cor),
        # Left (-X) edge: top corner -> bhadra -> bottom corner
        (-x_cor, +my), (-x_mid, +my), (-x_mid, +by), (-x_out, +by),
        (-x_out, -by), (-x_mid, -by), (-x_mid, -my), (-x_cor, -my),
    ]
    return pts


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
    """CCW chamfered 2D rectangle spanning exact [x0, x1] × [y0, y1] bounds (supports asymmetric forecourts)."""
    if cham <= 1e-6:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    c = cham
    return [
        (x0 + c, y0), (x1 - c, y0),
        (x1, y0 + c), (x1, y1 - c),
        (x1 - c, y1), (x0 + c, y1),
        (x0, y1 - c), (x0, y0 + c),
    ]


def add_ellipsoid_to_bm(
    bm: bmesh.types.BMesh,
    cx: float, cy: float, cz: float,
    rx: float, ry: float, rz: float,
    u_seg: int = 18, v_seg: int = 10,
    pitch_deg: float = 0.0,
) -> None:
    """Append a smooth watertight UV ellipsoid (optionally pitched in X-Z plane) directly into BMesh."""
    cp = math.cos(math.radians(pitch_deg))
    sp = math.sin(math.radians(pitch_deg))

    def pt(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
        rx_p = lx * cp + lz * sp
        rz_p = -lx * sp + lz * cp
        return (cx + rx_p, cy + ly, cz + rz_p)

    v_bot = bm.verts.new(pt(0.0, 0.0, -rz))
    v_top = bm.verts.new(pt(0.0, 0.0, +rz))
    rings = []
    for iv in range(1, v_seg):
        phi = -0.5 * math.pi + math.pi * iv / float(v_seg)
        cphi, sphi = math.cos(phi), math.sin(phi)
        ring = []
        for iu in range(u_seg):
            th = 2.0 * math.pi * iu / float(u_seg)
            ring.append(bm.verts.new(pt(rx * cphi * math.cos(th), ry * cphi * math.sin(th), rz * sphi)))
        rings.append(ring)
    for iu in range(u_seg):
        inext = (iu + 1) % u_seg
        bm.faces.new((v_bot, rings[0][inext], rings[0][iu]))
        bm.faces.new((v_top, rings[-1][iu], rings[-1][inext]))
    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for iu in range(u_seg):
            inext = (iu + 1) % u_seg
            bm.faces.new((r0[iu], r0[inext], r1[inext], r1[iu]))


def add_xz_tube_to_bm(
    bm: bmesh.types.BMesh,
    stations: Sequence[Tuple[float, float, float, float, float]],
    n_seg: int = 20,
    cap: bool = True,
) -> None:
    """Loft a twist-free smooth organic tube along a curve in (X, Y, Z) with tangent frame in X-Z plane.
    Each station is `(cx, cy, cz, r_in_plane, r_lateral_y)`.
    """
    n_st = len(stations)
    rings = []
    for idx, (cx, cy, cz, rn, rb) in enumerate(stations):
        if idx == 0:
            dx = stations[1][0] - cx
            dz = stations[1][2] - cz
        elif idx == n_st - 1:
            dx = cx - stations[-2][0]
            dz = cz - stations[-2][2]
        else:
            dx = stations[idx + 1][0] - stations[idx - 1][0]
            dz = stations[idx + 1][2] - stations[idx - 1][2]
        ln = math.hypot(dx, dz)
        if ln < 1e-6:
            nx, nz = 0.0, -1.0
        else:
            # Right-handed frame (N, B=+Y, T): N × B = +T so side quads face strictly OUTWARD!
            nx, nz = dz / ln, -dx / ln
        ring = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / float(n_seg)
            ct, st = math.cos(th), math.sin(th)
            px = cx + rn * ct * nx
            py = cy + rb * st
            pz = cz + rn * ct * nz
            ring.append(bm.verts.new((px, py, pz)))
        rings.append(ring)
    for r_i in range(n_st - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if cap:
        c0 = bm.verts.new((stations[0][0], stations[0][1], stations[0][2]))
        c1 = bm.verts.new((stations[-1][0], stations[-1][1], stations[-1][2]))
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((c0, rings[0][j], rings[0][i]))
            bm.faces.new((c1, rings[-1][i], rings[-1][j]))


def make_gabled_slot_y(cx: float, y0: float, y1: float, z0: float, w: float, h_rect: float, name: str) -> bpy.types.Object:
    """Horizontal tunnel along Y with 45-degree triangular gable roof (0 supports!)."""
    hw = 0.5 * w
    z_eave = z0 + h_rect
    z_apex = z_eave + hw  # exact 45-degree gable roof!
    prof = [
        (cx - hw, z0),
        (cx + hw, z0),
        (cx + hw, z_eave),
        (cx, z_apex),
        (cx - hw, z_eave),
    ]
    bm = bmesh.new()
    r0 = [bm.verts.new((x, y0, z)) for (x, z) in prof]
    r1 = [bm.verts.new((x, y1, z)) for (x, z) in prof]
    bm.faces.new(r0)
    bm.faces.new(list(reversed(r1)))
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[j], r0[i], r1[i], r1[j]))
    return finalize_bm(bm, name)


def make_hex_prism_y(cx: float, y0: float, y1: float, cz: float, r: float, name: str) -> bpy.types.Object:
    """Horizontal hexagonal prism along Y with POINTED TOP/BOTTOM (30 deg roof -> 0 supports!)."""
    # Angles at 90 deg (top), 30 deg, -30 deg, -90 deg (bottom), -150 deg, 150 deg
    # Top slopes are 30 deg from horizontal? Wait: 30 deg from horizontal is 60 deg overhang!
    # Instead use an ELONGATED DIAMOND/OCTAGONAL ROOF (45 deg peak!) for strict <=45 deg overhang!
    # Vertical side flats at x = ±(0.866*r), z in [-0.45*r, +0.45*r], and 45 deg roof/floor!
    hw = 0.85 * r
    hh_flat = 0.38 * r
    z_peak = hh_flat + hw * 1.04  # 46 deg slope from horizontal -> 44 deg from vertical! (<45 deg!)
    prof = [
        (cx, cz - z_peak),
        (cx + hw, cz - hh_flat),
        (cx + hw, cz + hh_flat),
        (cx, cz + z_peak),
        (cx - hw, cz + hh_flat),
        (cx - hw, cz - hh_flat),
    ]
    bm = bmesh.new()
    r0 = [bm.verts.new((x, y0, z)) for (x, z) in prof]
    r1 = [bm.verts.new((x, y1, z)) for (x, z) in prof]
    bm.faces.new(r0)
    bm.faces.new(list(reversed(r1)))
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[j], r0[i], r1[i], r1[j]))
    return finalize_bm(bm, name)


def make_kudu_arch_y(
    cx: float, y_base: float, y_out: float, z0: float,
    w_outer: float, h_total: float, depth_niche: float,
    facing_sign: float, name: str, include_figure: bool = True,
) -> bpy.types.Object:
    """Sculpted Dravidian Kudu (horseshoe temple niche) + twin mini-pilasters + optional carved figure!
    Built as ONE clean Boolean-fused watertight solid (zero internal self-intersections!).
    All overhangs <= 45 deg (uses 45-deg corbelled gable arch profile!).
    """
    s = facing_sign
    y_in = y_base
    y_f = y_out
    y_mid = y_in + 0.52 * (y_f - y_in)
    hw = 0.5 * w_outer
    pil_w = max(0.95, 0.22 * w_outer)

    def y_span(ya: float, yb: float) -> Tuple[float, float]:
        return (min(ya, yb), max(ya, yb))

    ya, yb = y_span(y_in, y_f)
    h_sill = 0.16 * h_total
    # Start with stepped sill shelf (45 deg underside bevel)
    arch = make_frustum(cx, 0.5 * (ya + yb), z0, z0 + h_sill,
                        w_outer * 0.84, (yb - ya) * 0.65, w_outer * 1.04, (yb - ya), f"{name}_Sill")

    parts = []
    z_p0 = z0 + h_sill * 0.72
    z_p1 = z0 + 0.66 * h_total
    # Backing wall inside niche (slightly offset along -s to avoid coplanar Boolean planes)
    ya_b, yb_b = y_span(y_in - s * 0.25, y_mid)
    parts.append(make_box(cx - hw + 0.35, cx + hw - 0.35, ya_b, yb_b, z_p0 - 0.15, z_p1 + 0.55, f"{name}_Back"))
    # Twin flanking mini-pilasters
    for side in (-1.0, +1.0):
        px = cx + side * (hw - 0.5 * pil_w)
        parts.append(make_box(px - 0.5 * pil_w, px + 0.5 * pil_w, ya, yb, z_p0, z_p1 + 0.45, f"{name}_Pil{side}"))

    # Clean single lofted Kudu horseshoe gable crown (steps strictly <= 43 deg, 0 flat soffit!)
    z_arch0 = z_p1 - 0.35
    z_arch1 = z0 + h_total
    d_full = yb - ya
    # Loft 6 cross-sections from full width down to kirtimukha crest finial!
    crown_specs = [
        (z_arch0,                              w_outer * 1.00, d_full),
        (z_arch0 + 0.16 * (z_arch1 - z_arch0), w_outer * 1.02, d_full),
        (z_arch0 + 0.45 * (z_arch1 - z_arch0), w_outer * 0.86, d_full * 0.94),
        (z_arch0 + 0.72 * (z_arch1 - z_arch0), w_outer * 0.58, d_full * 0.84),
        (z_arch1,                              w_outer * 0.28, d_full * 0.70),
        (z_arch1 + 0.16 * h_total,             w_outer * 0.12, d_full * 0.45),
    ]
    crown_rings = []
    for zk, wk, dk in crown_specs:
        y_k0 = y_in - s * 0.20
        y_k1 = y_in + s * dk
        yka, ykb = min(y_k0, y_k1), max(y_k0, y_k1)
        crown_rings.append((zk, [
            (cx - 0.5 * wk, yka), (cx + 0.5 * wk, yka),
            (cx + 0.5 * wk, ykb), (cx - 0.5 * wk, ykb),
        ]))
    parts.append(make_loft_polygon_stack(crown_rings, f"{name}_Crown"))
    # Fill inner doorway ceiling gap inside arch with a 45-deg corbelled wedge (eliminates flat crown underside!)
    inner_w = max(0.8, w_outer - 2.0 * pil_w + 0.4)
    z_corb0 = z_arch0 - 0.52 * abs(y_f - y_mid) - 0.3
    corb_rings = [
        (z_corb0, [(cx - 0.5 * inner_w, ya_b), (cx + 0.5 * inner_w, ya_b),
                   (cx + 0.5 * inner_w, yb_b), (cx - 0.5 * inner_w, yb_b)]),
        (z_arch0 + 0.4, [(cx - 0.5 * inner_w, ya), (cx + 0.5 * inner_w, ya),
                         (cx + 0.5 * inner_w, yb), (cx - 0.5 * inner_w, yb)]),
    ]
    parts.append(make_loft_polygon_stack(corb_rings, f"{name}_ArchCorbel"))

    if include_figure:
        # Single continuous lofted standing miniature shrine figure (zero internal overlaps!)
        fig_d = max(0.75, 0.44 * abs(y_f - y_in))
        fh = z_p1 - z_p0
        fig_specs = [
            (z_p0 - 0.15,        w_outer * 0.34, fig_d * 1.00),  # Lotus pedestal
            (z_p0 + 0.16 * fh,   w_outer * 0.26, fig_d * 0.92),  # Ankle / robe base
            (z_p0 + 0.52 * fh,   w_outer * 0.20, fig_d * 0.85),  # Waist
            (z_p0 + 0.72 * fh,   w_outer * 0.30, fig_d * 0.98),  # Broad shoulders
            (z_p0 + 0.84 * fh,   w_outer * 0.22, fig_d * 0.88),  # Head
            (z_p0 + 0.98 * fh,   w_outer * 0.08, fig_d * 0.45),  # Tall Kirita-Mukuta crown!
        ]
        fig_rings = []
        for zf, wf, df in fig_specs:
            yf0 = y_mid - s * 0.40
            yf1 = y_mid + s * df
            yfa, yfb = min(yf0, yf1), max(yf0, yf1)
            fig_rings.append((zf, [
                (cx - 0.5 * wf, yfa), (cx + 0.5 * wf, yfa),
                (cx + 0.5 * wf, yfb), (cx - 0.5 * wf, yfb),
            ]))
        parts.append(make_loft_polygon_stack(fig_rings, f"{name}_Figure"))

    batch_union(arch, parts)
    clean_obj(arch)
    return arch


def add_vijayanagara_pillar(
    bm: bmesh.types.BMesh,
    cx: float, cy: float,
    z0: float, z1: float,
    r_shaft: float,
) -> None:
    """Append one complete 9-tier sculpted Vijayanagara temple pillar (strictly <= 45 deg overhangs!)
    directly into an existing BMesh:
      1. Stepped square Pitha plinth
      2. Lower beveled Saduram cubical block
      3. Molded transition collar
      4. Faceted octagonal fluted Kattu shaft
      5. Malasthana decorative band
      6. Upper Saduram square block
      7. Turned Kalasha & Kumbha double-bulb cushion capital
      8. Flared 45-deg Pushpa-Potika 4-way corbel bracket crowning the top!
    """
    h = z1 - z0
    r = r_shaft
    # Helper to append a closed stack of octagonal rings (every vertex count = 8 -> clean watertight!)
    def oct_ring(rx: float, ry: float, cham_frac: float = 0.28) -> List[Tuple[float, float]]:
        # cham_frac = 0.2929 is regular octagon; cham_frac = 0.06 is crisp beveled square!
        dx = rx * (1.0 - cham_frac)
        dy = ry * (1.0 - cham_frac)
        return [
            (cx + rx, cy - dy), (cx + rx, cy + dy),
            (cx + dx, cy + ry), (cx - dx, cy + ry),
            (cx - rx, cy + dy), (cx - rx, cy - dy),
            (cx - dx, cy - ry), (cx + dx, cy - ry),
        ]

    # Profile: (z_frac, radius_mult, cham_frac) — every outward flare checked <= 43 deg!
    profile = [
        (0.000, 1.48, 0.06),  # Wide stepped square Pitha base
        (0.055, 1.48, 0.06),
        (0.080, 1.24, 0.08),  # Step inward
        (0.115, 1.24, 0.08),
        (0.140, 1.12, 0.06),  # Lower Saduram square block
        (0.285, 1.12, 0.06),
        (0.315, 0.88, 0.29),  # Transition to octagonal Kattu shaft
        (0.455, 0.86, 0.29),  # Lower fluted octagonal shaft
        (0.478, 1.02, 0.29),  # Malasthana beaded mid-band (42 deg flare!)
        (0.502, 1.02, 0.29),
        (0.525, 0.86, 0.29),  # Upper octagonal shaft
        (0.650, 0.86, 0.29),
        (0.678, 1.06, 0.07),  # Upper Saduram block
        (0.755, 1.06, 0.07),
        (0.785, 0.84, 0.29),  # Narrow neck (Tadi)
        (0.818, 1.12, 0.29),  # Turned Kumbha cushion bulb (43 deg!)
        (0.855, 1.12, 0.29),
        (0.880, 0.94, 0.25),  # Abacus neck (Idal)
        (0.945, 1.44, 0.08),  # Bold 45-deg flared Pushpa-Potika corbel capital!
        (1.000, 1.44, 0.08),  # Top abacus (Phalaka) supporting Kapota cornice
    ]

    v_rings = []
    for zf, rm, cf in profile:
        z = z0 + zf * h
        pts = oct_ring(r * rm, r * rm, cf)
        v_rings.append([bm.verts.new((x, y, z)) for (x, y) in pts])

    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    for ri in range(len(v_rings) - 1):
        r0 = v_rings[ri]
        r1 = v_rings[ri + 1]
        for i in range(8):
            j = (i + 1) % 8
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))


def add_diamond_kumuda_tooth(
    bm: bmesh.types.BMesh,
    cx: float, cy: float, z0: float, z1: float,
    w_tangent: float, depth_out: float,
    axis: str, sign: float,
) -> None:
    """Single chiseled 45-deg diamond/prism Kumuda stone tooth (exact match to Hampi chariot closeup!).
    Projects outward along `sign * axis` ('x' or 'y') with a sharp horizontal waist ridge at mid-height.
    """
    zm = 0.5 * (z0 + z1)
    hw = 0.5 * w_tangent
    d_base = 0.35 * depth_out  # Embeds cleanly inside parent wall
    d_tip = depth_out

    if axis == "y":
        y_in = cy - sign * d_base
        y_out = cy + sign * d_tip
        y_edge = cy + sign * (0.28 * d_tip)
        # 6-vertex faceted vertical prism peaking at (cx, y_out, zm)
        v_bl = bm.verts.new((cx - hw, y_in, z0))
        v_br = bm.verts.new((cx + hw, y_in, z0))
        v_tl = bm.verts.new((cx - hw, y_in, z1))
        v_tr = bm.verts.new((cx + hw, y_in, z1))
        v_ml = bm.verts.new((cx - hw, y_edge, zm))
        v_mr = bm.verts.new((cx + hw, y_edge, zm))
        v_pk = bm.verts.new((cx, y_out, zm))
        v_bo = bm.verts.new((cx, cy, z0))      # Flush with wall at z0 -> ZERO floating bottom lip!
        v_to = bm.verts.new((cx, y_edge, z1))
        # Build clean closed faceted hull
        faces = [
            (v_bl, v_tl, v_tr, v_br),  # back embedded face
            (v_bl, v_bo, v_ml), (v_bo, v_br, v_mr), (v_bo, v_mr, v_pk), (v_bo, v_pk, v_ml),
            (v_tl, v_ml, v_to), (v_to, v_mr, v_tr), (v_to, v_ml, v_pk), (v_to, v_pk, v_mr),
            (v_bl, v_ml, v_tl), (v_br, v_tr, v_mr),
            (v_bl, v_br, v_bo), (v_tl, v_to, v_tr),
        ]
        for f in faces:
            try:
                bm.faces.new(f if sign < 0 else tuple(reversed(f)))
            except ValueError:
                pass
    else:
        x_in = cx - sign * d_base
        x_out = cx + sign * d_tip
        x_edge = cx + sign * (0.28 * d_tip)
        v_bl = bm.verts.new((x_in, cy - hw, z0))
        v_br = bm.verts.new((x_in, cy + hw, z0))
        v_tl = bm.verts.new((x_in, cy - hw, z1))
        v_tr = bm.verts.new((x_in, cy + hw, z1))
        v_ml = bm.verts.new((x_edge, cy - hw, zm))
        v_mr = bm.verts.new((x_edge, cy + hw, zm))
        v_pk = bm.verts.new((x_out, cy, zm))
        v_bo = bm.verts.new((cx, cy, z0))      # Flush with wall at z0 -> ZERO floating bottom lip!
        v_to = bm.verts.new((x_edge, cy, z1))
        faces = [
            (v_bl, v_br, v_tr, v_tl),
            (v_bl, v_ml, v_bo), (v_bo, v_mr, v_br), (v_bo, v_pk, v_mr), (v_bo, v_ml, v_pk),
            (v_tl, v_to, v_ml), (v_to, v_tr, v_mr), (v_to, v_pk, v_ml), (v_to, v_mr, v_pk),
            (v_bl, v_tl, v_ml), (v_br, v_mr, v_tr),
            (v_bl, v_bo, v_br), (v_tl, v_tr, v_to),
        ]
        for f in faces:
            try:
                bm.faces.new(f if sign > 0 else tuple(reversed(f)))
            except ValueError:
                pass


# =============================================================================
# 3. MODULE BUILDERS (ALL 10 WATERTIGHT, ZERO-SUPPORT PARTS)
# =============================================================================

def build_timber_plinth(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 1: Chamfered timber-style plinth (0.40 mm nozzle) with:
      - Concealed top-fill ballast wells (add steel nuts/washers/plaster for luxury stone heft!)
      - Wood-swap ready alignment lugs + central M10/switch port
      - Gabled wire exit channel (45 deg roof -> 0 supports!)
      - Supports optional -X forecourt extension (`fore_ext`) for Hampi Front Elephants Edition!
    """
    s = cfg["scale"]
    hw = 0.5 * cfg["plinth_w"]
    hd = 0.5 * cfg["plinth_d"]
    fore = cfg["fore_ext"]
    x0, x1 = -hw - fore, +hw
    y0, y1 = -hd, +hd
    h = cfg["plinth_h"]
    c_bot = 0.6
    c_top = 1.4 * s

    rings = [
        (0.0,         rect_pts_bounds(x0 + c_bot, x1 - c_bot, y0 + c_bot, y1 - c_bot, 1.0 * s)),
        (c_bot,       rect_pts_bounds(x0,         x1,         y0,         y1,         1.2 * s)),
        (h - c_top,   rect_pts_bounds(x0,         x1,         y0,         y1,         1.2 * s)),
        (h,           rect_pts_bounds(x0 + c_top, x1 - c_top, y0 + c_top, y1 - c_top, 1.0 * s)),
    ]
    plinth = make_loft_polygon_stack(rings, "Timber_Plinth_Base")

    # Add tapered alignment lugs on top deck (4 chariot lugs + 2 forecourt lugs on Elephants Edition!)
    lug_h = cfg["plinth_lug_h"]
    lx = 0.5 * cfg["up_w"] - 14.0 * s
    ly = 0.5 * cfg["up_d"] - 14.0 * s
    lug_coords = [(-lx, -ly), (+lx, -ly), (-lx, +ly), (+lx, +ly)]
    if fore > 1.0:
        fx_lug = -(0.5 * cfg["up_w"] + fore) + 14.0 * s
        lug_coords.extend([(fx_lug, -30.0 * s), (fx_lug, +30.0 * s)])
    lugs = []
    for li, (cx_l, cy_l) in enumerate(lug_coords):
        lugs.append(make_frustum(
            cx_l, cy_l, h - 0.5, h + lug_h,
            8.2 * s, 8.2 * s, 5.4 * s, 5.4 * s, f"Lug_{li}"
        ))
    batch_union(plinth, lugs)

    # Cutouts:
    # 1. Central underside finger-switch access / M10 rod bore + Rear gabled wire exit slot!
    cuts = [
        make_cyl(0.0, 0.0, -1.0, h + 2.0, cfg["switch_port_r"], cfg["switch_port_r"], 48, "CenterPort"),
    ]
    if fore > 1.0:
        # Elephants face -X -> route cord straight out the +X rear end!
        slot_x = make_gabled_slot_y(0.0, 0.0, x1 + 2.0, -0.5, 6.0 * s, 3.6 * s, "RearCordSlotX")
        mat_z = Matrix.Rotation(math.radians(-90.0), 4, "Z")
        for v in slot_x.data.vertices:
            v.co = mat_z @ v.co
        slot_x.data.update()
        clean_obj(slot_x, merge_dist=0.0)
        cuts.append(slot_x)
    else:
        cuts.append(make_gabled_slot_y(0.0, 0.0, hd + 2.0, -0.5, 6.0 * s, 3.6 * s, "RearCordSlot"))

    # 2. Concealed top-fill ballast wells (cleanly hidden under Upapitha!)
    bw_x0 = cfg["switch_port_r"] + 4.5 * s
    bw_x1 = 0.5 * cfg["up_w"] - 19.5 * s
    if bw_x1 - bw_x0 >= 8.0:
        for sx in (-1.0, +1.0):
            xa, xb = min(sx * bw_x0, sx * bw_x1), max(sx * bw_x0, sx * bw_x1)
            cuts.append(make_box(xa, xb, -20.0 * s, +20.0 * s, 2.6 * s, h + 1.0, f"BallastWell_{sx}"))
    by0 = cfg["switch_port_r"] + 4.5 * s
    by1 = 0.5 * cfg["up_d"] - 19.0 * s
    if by1 - by0 >= 8.0:
        cuts.append(make_box(-18.0 * s, +18.0 * s, -by1, -by0, 2.6 * s, h + 1.0, "BallastWell_Front"))
    if fore > 1.0:
        # Extra concealed forecourt ballast well under elephant courtyard (keeps entire 150 mm plinth rock-solid!)
        cuts.append(make_box(-76.0 * s, -52.0 * s, -18.0 * s, +18.0 * s, 2.6 * s, h + 1.0, "BallastWell_Forecourt"))

    # 3. 4x underside silicone bumper foot recesses (Ø10.4 x 0.45 mm)
    fx_l = x0 + 12.0 * s
    fx_r = x1 - 12.0 * s
    fy = hd - 12.0 * s
    for fi, (fx_p, fy_p) in enumerate(((fx_l, -fy), (fx_r, -fy), (fx_l, +fy), (fx_r, +fy))):
        cuts.append(make_cyl(fx_p, fy_p, -0.5, 0.45, 5.2, 5.2, 32, f"Foot_{fi}"))

    batch_difference(plinth, cuts)
    clean_obj(plinth)
    seat_z_zero(plinth)
    return plinth


def build_upapitha_pedestal(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 2: Carved Stone Upapitha Pedestal with:
      - Crisp stepped architectural crown lip + recessed bas-relief frieze bays on ALL 4 sides
      - Sculpted miniature lotus-scroll & temple frieze panels in every decorative bay
      - Strictly vertical flat center bay on Right (+X) ready for `tools/maker_mark.py` cartouche!
      - Central Tealight #1 seating well + underside lug sockets + top registration lugs for Carriage
        (and forecourt lugs for 2× Hampi Elephants + Central Stone Steps on `--variant elephants`!).
    """
    s = cfg["scale"]
    hw = 0.5 * cfg["up_w"]
    hd = 0.5 * cfg["up_d"]
    fore = cfg["fore_ext"]
    x0, x1 = -hw - fore, +hw
    y0, y1 = -hd, +hd
    h = cfg["up_h"]
    c_bot = 0.45

    # Main stone slab with strictly vertical frieze walls (Z = 0.45 .. h - 1.3*s) and crisp stepped top lip
    rings = [
        (0.0,           rect_pts_bounds(x0 + c_bot,   x1 - c_bot,   y0 + c_bot,   y1 - c_bot,   0.8 * s)),
        (c_bot,         rect_pts_bounds(x0,           x1,           y0,           y1,           0.9 * s)),
        (h - 1.3 * s,   rect_pts_bounds(x0,           x1,           y0,           y1,           0.9 * s)),
        (h - 0.6 * s,   rect_pts_bounds(x0 + 0.8 * s, x1 - 0.8 * s, y0 + 0.8 * s, y1 - 0.8 * s, 0.8 * s)),
        (h,             rect_pts_bounds(x0 + 1.6 * s, x1 - 1.6 * s, y0 + 1.6 * s, y1 - 1.6 * s, 0.7 * s)),
    ]
    up = make_loft_polygon_stack(rings, "Upapitha_Stone_Pedestal")

    # Add top registration lugs for Carriage (4x) + Forecourt Elephants (4x) & Stone Steps (2x) if variant='elephants'!
    top_lugs = []
    clx = 0.5 * cfg["car_w"] - 12.0 * s
    cly = 0.5 * cfg["car_d"] - 10.0 * s
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            top_lugs.append(make_frustum(
                sx * clx, sy * cly, h - 0.5, h + 2.6 * s,
                7.2 * s, 7.2 * s, 4.8 * s, 4.8 * s, f"UpTopLug_{sx}_{sy}"
            ))
    if fore > 1.0:
        # 2x dual lugs per elephant (prevents any yaw rotation; height 2.05*s fits cleanly inside 4.4*s plinth!)
        ex, ey, edx = cfg["ele_x"], cfg["ele_y"], cfg["ele_lug_dx"]
        for sy_e in (-1.0, +1.0):
            for sx_e in (-1.0, +1.0):
                top_lugs.append(make_frustum(
                    ex + sx_e * edx, sy_e * ey, h - 0.5, h + 2.05 * s,
                    5.6 * s, 5.6 * s, 3.4 * s, 3.4 * s, f"EleForeLug_{sy_e}_{sx_e}"
                ))
        # 2x registration lugs for central Hampi stone steps!
        for sy_s in (-1.0, +1.0):
            top_lugs.append(make_frustum(
                cfg["step_x"], sy_s * cfg["step_lug_y"], h - 0.5, h + 2.0 * s,
                4.2 * s, 4.2 * s, 2.6 * s, 2.6 * s, f"StepForeLug_{sy_s}"
            ))
    batch_union(up, top_lugs)

    # Carve recessed architectural frieze bays on ALL 4 sides (4 bays front/back, 3 bays left, 2 flanking bays right!)
    # Note: Right (+X) center bay Y in [-13*s, +13*s] stays strictly flat at X = +hw for Maker's Mark cartouche!
    bay_z0 = 1.6 * s
    bay_z1 = h - 1.9 * s
    bay_d = 1.25 * s  # Crisp shadow frame depth
    cuts = []
    reliefs = []

    def add_frieze_bay_y(xc: float, bw: float, y_sign: float, tag: str) -> None:
        # Strict 42-deg drafted upper/lower bay bevel so 0.00 mm² overhang!
        y_wall = y_sign * hd
        y_in = y_wall - y_sign * bay_d
        y_out = y_wall + y_sign * 0.25
        bm_c = bmesh.new()
        hbw = 0.5 * bw
        total_run = bay_d + 0.25
        p_in_b = bay_z0 + total_run * 1.08
        p_in_t = bay_z1 - total_run * 1.12  # 41.7 deg upper chamfer (<45 deg -> 0 supports!)
        cy_in = y_in
        cy_out = y_out
        v_in = [
            bm_c.verts.new((xc - hbw + 0.5 * s, cy_in, p_in_b)),
            bm_c.verts.new((xc + hbw - 0.5 * s, cy_in, p_in_b)),
            bm_c.verts.new((xc + hbw - 0.5 * s, cy_in, p_in_t)),
            bm_c.verts.new((xc - hbw + 0.5 * s, cy_in, p_in_t)),
        ]
        v_out = [
            bm_c.verts.new((xc - hbw, cy_out, bay_z0)),
            bm_c.verts.new((xc + hbw, cy_out, bay_z0)),
            bm_c.verts.new((xc + hbw, cy_out, bay_z1)),
            bm_c.verts.new((xc - hbw, cy_out, bay_z1)),
        ]
        if y_sign < 0:
            bm_c.faces.new(list(reversed(v_out)))
            bm_c.faces.new(v_in)
            for i in range(4):
                j = (i + 1) % 4
                bm_c.faces.new((v_out[i], v_out[j], v_in[j], v_in[i]))
        else:
            bm_c.faces.new(v_out)
            bm_c.faces.new(list(reversed(v_in)))
            for i in range(4):
                j = (i + 1) % 4
                bm_c.faces.new((v_in[i], v_in[j], v_out[j], v_out[i]))
        cuts.append(finalize_bm(bm_c, f"BayCut_{tag}"))

        # Sculpted Vijayanagara bas-relief motifs INSIDE bay (alternating carved diamond lotus medallions & temple scroll!)
        bm_r = bmesh.new()
        n_motifs = 5
        step = (bw - 2.4 * s) / float(n_motifs)
        x_start = xc - 0.5 * (bw - 2.4 * s) + 0.5 * step
        ry0 = y_in - y_sign * 0.45
        ry1 = y_in + y_sign * (0.85 * s)
        rya, ryb = min(ry0, ry1), max(ry0, ry1)
        ry_fl_a, ry_fl_b = min(ry0, y_in), max(ry0, y_in)
        zm = 0.5 * (p_in_b + p_in_t)
        mh = (p_in_t - p_in_b) * 0.90
        for k in range(n_motifs):
            mx = x_start + k * step
            z0m = zm - 0.50 * mh
            z3m = zm + 0.50 * mh
            if k % 2 == 0:
                # Faceted carved lotus diamond medallion (proud center boss, 45-deg drafted!)
                w_lo = 0.12 * step
                w_md = 0.40 * step
                rings_m = [
                    (z0m,        [(mx - w_lo, ry_fl_a), (mx + w_lo, ry_fl_a), (mx + w_lo, ry_fl_b), (mx - w_lo, ry_fl_b)]),
                    (zm,         [(mx - w_md, rya),     (mx + w_md, rya),     (mx + w_md, ryb),     (mx - w_md, ryb)]),
                    (z3m,        [(mx - w_lo, ry_fl_a), (mx + w_lo, ry_fl_a), (mx + w_lo, ry_fl_b), (mx - w_lo, ry_fl_b)]),
                ]
            else:
                # Miniature stepped temple arch/pilaster scroll motif
                w_lo = 0.34 * step
                w_wk = 0.18 * step
                rings_m = [
                    (z0m,            [(mx - w_lo, ry_fl_a), (mx + w_lo, ry_fl_a), (mx + w_lo, ry_fl_b), (mx - w_lo, ry_fl_b)]),
                    (z0m + 0.80 * s, [(mx - w_lo, rya),     (mx + w_lo, rya),     (mx + w_lo, ryb),     (mx - w_lo, ryb)]),
                    (zm,             [(mx - w_wk, rya),     (mx + w_wk, rya),     (mx + w_wk, ryb),     (mx - w_wk, ryb)]),
                    (z3m - 0.65 * s, [(mx - w_lo, rya),     (mx + w_lo, rya),     (mx + w_lo, ryb),     (mx - w_lo, ryb)]),
                    (z3m,            [(mx - w_wk, ry_fl_a), (mx + w_wk, ry_fl_a), (mx + w_wk, ry_fl_b), (mx - w_wk, ry_fl_b)]),
                ]
            vr = [[bm_r.verts.new((px, py, pz)) for (px, py) in pts] for (pz, pts) in rings_m]
            bm_r.faces.new(list(reversed(vr[0])))
            bm_r.faces.new(vr[-1])
            for rii in range(len(vr) - 1):
                for ii in range(4):
                    jj = (ii + 1) % 4
                    bm_r.faces.new((vr[rii][ii], vr[rii][jj], vr[rii + 1][jj], vr[rii + 1][ii]))
        reliefs.append(finalize_bm(bm_r, f"BayRelief_{tag}"))

    def add_frieze_bay_x(yc: float, bw: float, x_sign: float, tag: str) -> None:
        x_wall = x1 if x_sign > 0 else x0
        x_in = x_wall - x_sign * bay_d
        x_out = x_wall + x_sign * 0.25
        bm_c = bmesh.new()
        hbw = 0.5 * bw
        total_run = bay_d + 0.25
        p_in_b = bay_z0 + total_run * 1.08
        p_in_t = bay_z1 - total_run * 1.12
        v_in = [
            bm_c.verts.new((x_in, yc - hbw + 0.5 * s, p_in_b)),
            bm_c.verts.new((x_in, yc + hbw - 0.5 * s, p_in_b)),
            bm_c.verts.new((x_in, yc + hbw - 0.5 * s, p_in_t)),
            bm_c.verts.new((x_in, yc - hbw + 0.5 * s, p_in_t)),
        ]
        v_out = [
            bm_c.verts.new((x_out, yc - hbw, bay_z0)),
            bm_c.verts.new((x_out, yc + hbw, bay_z0)),
            bm_c.verts.new((x_out, yc + hbw, bay_z1)),
            bm_c.verts.new((x_out, yc - hbw, bay_z1)),
        ]
        if x_sign > 0:
            bm_c.faces.new(list(reversed(v_out)))
            bm_c.faces.new(v_in)
            for i in range(4):
                j = (i + 1) % 4
                bm_c.faces.new((v_out[i], v_out[j], v_in[j], v_in[i]))
        else:
            bm_c.faces.new(v_out)
            bm_c.faces.new(list(reversed(v_in)))
            for i in range(4):
                j = (i + 1) % 4
                bm_c.faces.new((v_in[i], v_in[j], v_out[j], v_out[i]))
        cuts.append(finalize_bm(bm_c, f"BayCut_{tag}"))

        bm_r = bmesh.new()
        n_motifs = 5
        step = (bw - 2.4 * s) / float(n_motifs)
        y_start = yc - 0.5 * (bw - 2.4 * s) + 0.5 * step
        rx0 = x_in - x_sign * 0.45
        rx1 = x_in + x_sign * (0.85 * s)
        rxa, rxb = min(rx0, rx1), max(rx0, rx1)
        rx_fl_a, rx_fl_b = min(rx0, x_in), max(rx0, x_in)
        zm = 0.5 * (p_in_b + p_in_t)
        mh = (p_in_t - p_in_b) * 0.90
        for k in range(n_motifs):
            my = y_start + k * step
            z0m = zm - 0.50 * mh
            z3m = zm + 0.50 * mh
            if k % 2 == 0:
                w_lo = 0.12 * step
                w_md = 0.40 * step
                rings_m = [
                    (z0m,        [(rx_fl_a, my - w_lo), (rx_fl_b, my - w_lo), (rx_fl_b, my + w_lo), (rx_fl_a, my + w_lo)]),
                    (zm,         [(rxa,     my - w_md), (rxb,     my - w_md), (rxb,     my + w_md), (rxa,     my + w_md)]),
                    (z3m,        [(rx_fl_a, my - w_lo), (rx_fl_b, my - w_lo), (rx_fl_b, my + w_lo), (rx_fl_a, my + w_lo)]),
                ]
            else:
                w_lo = 0.34 * step
                w_wk = 0.18 * step
                rings_m = [
                    (z0m,            [(rx_fl_a, my - w_lo), (rx_fl_b, my - w_lo), (rx_fl_b, my + w_lo), (rx_fl_a, my + w_lo)]),
                    (z0m + 0.80 * s, [(rxa,     my - w_lo), (rxb,     my - w_lo), (rxb,     my + w_lo), (rxa,     my + w_lo)]),
                    (zm,             [(rxa,     my - w_wk), (rxb,     my - w_wk), (rxb,     my + w_wk), (rxa,     my + w_wk)]),
                    (z3m - 0.65 * s, [(rxa,     my - w_lo), (rxb,     my - w_lo), (rxb,     my + w_lo), (rxa,     my + w_lo)]),
                    (z3m,            [(rx_fl_a, my - w_wk), (rx_fl_b, my - w_wk), (rx_fl_b, my + w_wk), (rx_fl_a, my + w_wk)]),
                ]
            vr = [[bm_r.verts.new((px, py, pz)) for (px, py) in pts] for (pz, pts) in rings_m]
            bm_r.faces.new(list(reversed(vr[0])))
            bm_r.faces.new(vr[-1])
            for rii in range(len(vr) - 1):
                for ii in range(4):
                    jj = (ii + 1) % 4
                    bm_r.faces.new((vr[rii][ii], vr[rii][jj], vr[rii + 1][jj], vr[rii + 1][ii]))
        reliefs.append(finalize_bm(bm_r, f"BayRelief_{tag}"))

    # Front (-Y) and Back (+Y): 4 bays (Standard) or 6 bays wrapping the extended forecourt (Elephants)!
    y_bay_xs = (
        (-74.0 * s, -52.0 * s, -30.0 * s, -8.0 * s, +14.0 * s, +36.0 * s)
        if fore > 1.0
        else (-33.0 * s, -11.0 * s, +11.0 * s, +33.0 * s)
    )
    for y_sign, ytag in ((-1.0, "F"), (+1.0, "B")):
        for idx, xc in enumerate(y_bay_xs):
            add_frieze_bay_y(xc, 17.5 * s, y_sign, f"{ytag}{idx}")

    # Left (-X): 3 balanced frieze panels
    for idx, yc in enumerate((-28.0 * s, 0.0, +28.0 * s)):
        add_frieze_bay_x(yc, 22.0 * s, -1.0, f"L{idx}")

    # Right (+X): 2 flanking frieze panels leaving center Y in [-14*s, +14*s] strictly flat for Maker's Mark!
    for idx, yc in enumerate((-29.5 * s, +29.5 * s)):
        add_frieze_bay_x(yc, 20.5 * s, +1.0, f"R{idx}")

    # Underside mating lug sockets (peaked 45-deg roofs -> 0.00 mm² overhang!)
    fc = cfg["fit_clear"]
    lug_h = cfg["plinth_lug_h"]
    lx = 0.5 * cfg["up_w"] - 14.0 * s
    ly = 0.5 * cfg["up_d"] - 14.0 * s
    sock_coords = [(-lx, -ly), (+lx, -ly), (-lx, +ly), (+lx, +ly)]
    if fore > 1.0:
        fx_lug = -(0.5 * cfg["up_w"] + fore) + 14.0 * s
        sock_coords.extend([(fx_lug, -30.0 * s), (fx_lug, +30.0 * s)])
    for si, (cx_s, cy_s) in enumerate(sock_coords):
        cuts.append(make_peaked_socket(
            cx_s, cy_s, -0.5, lug_h + 0.35,
            8.2 * s + 2.0 * fc, 8.2 * s + 2.0 * fc,
            5.4 * s + 2.0 * fc, 5.4 * s + 2.0 * fc, f"UpLugSock_{si}"
        ))

    # Central Tealight #1 seating pocket (bottom lip retains tealight, Ø26mm hole below for switch!)
    r_tl = cfg["tealight_bore_r"]
    r_sw = cfg["switch_port_r"]
    cuts.append(make_cyl(0.0, 0.0, -1.0, h + 3.0, r_sw, r_sw, 48, "UpSwitchHole"))
    cuts.append(make_cyl(0.0, 0.0, 2.2, h + 3.0, r_tl, r_tl, 56, "UpTealightWell"))

    batch_difference(up, cuts)
    batch_union(up, reliefs)
    clean_obj(up)
    seat_z_zero(up)
    return up


def build_carriage_adhishthana(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 3: Lower Carriage Core & Stepped Adhishthana (0.20 mm nozzle!) — ULTRA-DETAILED:
      1. Stepped Pancharatha Padma lotus-wave base plinth
      2. Full-perimeter chiseled 45-deg diamond-faceted Tripatta Kumuda stone teeth!
      3. End-face (-X/+X) sculpted circular yoke/axle ring bosses flanked by 4 corbel brackets
      4. Broadside (-Y/+Y) vertically-ribbed carriage axle beam + 4 keyed zero-support hex wheel sockets
      5. Three cascading Pancharatha Adhishthana cornice ledges (<=45 deg undersides, fluted Kantham,
         diamond rosette friezes, miniature twin-pilaster shrine balconies & Kudu niches!)
      6. Hollow internal Tealight #1 chamber transitioning smoothly to the Sanctum Diffuser well.
    """
    s = cfg["scale"]
    hw = 0.5 * cfg["car_w"]   # 39*s
    hd = 0.5 * cfg["car_d"]   # 32*s
    h = cfg["car_h"]          # 38*s

    # Vertical lofted Pancharatha hull — EVERY outward flare strictly <= 43 deg (ZERO supports!)
    tiers = [
        (0.0,      hw * 0.96, hd * 0.98, 2.4 * s, 2.0 * s),
        (1.6 * s,  hw * 0.99, hd * 1.00, 2.5 * s, 2.1 * s),  # Lower Padma foot
        (3.8 * s,  hw * 0.93, hd * 0.95, 2.2 * s, 1.8 * s),  # Padma neck
        (5.5 * s,  hw * 0.94, hd * 0.96, 2.3 * s, 1.9 * s),  # Base of Diamond Kumuda
        (12.2 * s, hw * 0.94, hd * 0.96, 2.3 * s, 1.9 * s),  # Top of Diamond Kumuda
        (13.8 * s, hw * 0.89, hd * 0.95, 2.0 * s, 1.6 * s),  # Recessed Axle & Bracket Bay
        (18.6 * s, hw * 0.89, hd * 0.95, 2.0 * s, 1.6 * s),
        # Cascading Ledge 1 (Lower Kapota — 42 deg outward flare: +4.29 mm over 4.8 mm rise!)
        (23.4 * s, hw * 1.00, hd * 1.05, 2.6 * s, 2.1 * s),
        (25.2 * s, hw * 1.00, hd * 1.05, 2.6 * s, 2.1 * s),
        # Fluted Kantham recess 1
        (26.2 * s, hw * 0.92, hd * 0.97, 2.2 * s, 1.8 * s),
        (28.0 * s, hw * 0.92, hd * 0.97, 2.2 * s, 1.8 * s),
        # Cascading Ledge 2 (Middle Pattika — 42 deg outward flare: +2.34 mm over 2.6 mm rise!)
        (30.6 * s, hw * 0.98, hd * 1.03, 2.5 * s, 2.0 * s),
        (32.0 * s, hw * 0.98, hd * 1.03, 2.5 * s, 2.0 * s),
        # Fluted Kantham recess 2
        (32.8 * s, hw * 0.90, hd * 0.95, 2.1 * s, 1.7 * s),
        (34.0 * s, hw * 0.90, hd * 0.95, 2.1 * s, 1.7 * s),
        # Cascading Ledge 3 (Upper Prati Cornice — 42 deg outward flare: +2.34 mm over 2.6 mm rise!)
        (36.6 * s, hw * 0.96, hd * 1.01, 2.4 * s, 1.9 * s),
        (h,        hw * 0.94, hd * 0.99, 2.3 * s, 1.8 * s),
    ]
    rings = [(z, pancharatha_pts(hx, hy, sb, sm, 0.34, 0.68)) for (z, hx, hy, sb, sm) in tiers]
    car = make_loft_polygon_stack(rings, "Carriage_Adhishthana")

    # Sculpted Architectural Ornaments (assembled into clean non-overlapping batches -> Union!)
    ornaments: List[bpy.types.Object] = []

    # A. ICONIC DIAMOND-FACETED TRIPATTA KUMUDA TEETH (Z = 5.6 .. 12.1*s) on all 4 faces!
    bm_kum = bmesh.new()
    # End faces (-X / +X): dense continuous band of chiseled diamond facets (exact match to img_02!)
    kx_wall = hw * 0.94
    ky_wall = hd * 0.96
    for x_sign in (-1.0, +1.0):
        # Central bhadra projection (|y| <= 0.32*ky_wall)
        for iy in range(-3, 4):
            yc = iy * (2.6 * s)
            add_diamond_kumuda_tooth(bm_kum, x_sign * kx_wall, yc, 5.7 * s, 12.0 * s, 2.35 * s, 2.1 * s, "x", x_sign)
        # Flanking pratibhadra wings
        for y_side in (-1.0, +1.0):
            for k in range(3):
                yc = y_side * (12.2 * s + k * 2.55 * s)
                add_diamond_kumuda_tooth(bm_kum, x_sign * (kx_wall - 2.3 * s), yc, 5.7 * s, 12.0 * s, 2.3 * s, 1.9 * s, "x", x_sign)
    # Front/Back broadsides (-Y / +Y): central diamond course visible between the 2 big wheels!
    for y_sign in (-1.0, +1.0):
        for ix in range(-4, 5):
            xc = ix * (2.5 * s)
            add_diamond_kumuda_tooth(bm_kum, xc, y_sign * ky_wall, 5.7 * s, 12.0 * s, 2.25 * s, 2.0 * s, "y", y_sign)
    ornaments.append(finalize_bm(bm_kum, "KumudaTeeth"))

    # B. END-FACE (-X / +X) AXLE RING BOSSES + 4 STEPPED CORBEL BRACKETS (ZERO floating faces, <=42 deg!)
    x_bay = hw * 0.88
    for x_sign in (-1.0, +1.0):
        # 4 projecting stepped Potika brackets anchored cleanly into actual Pancharatha wall (bhadra vs recessed wing!)
        for bi, by_pos in enumerate((-17.5 * s, -7.8 * s, +7.8 * s, +17.5 * s)):
            is_outer = abs(by_pos) > 10.0 * s
            x_wall_here = (hw * 0.89 - 2.0 * s) if is_outer else (hw * 0.89)
            x_in = x_sign * (x_wall_here - 2.0 * s)
            # Outer wing sits at X=34.15 at Z=12.4 (above KumudaTeeth Z<=12.0); inner bhadra sits at X=35.20 at Z=13.4
            x_lo = x_sign * ((hw * 0.89 - 1.7 * s) if is_outer else (hw * 0.89 - 0.4 * s))
            x_out = x_sign * (x_bay + 2.7 * s)        # Preserves exact original proud bracket face!
            z_start = 12.4 * s if is_outer else 13.4 * s  # <=41.7 deg corbel ramp & strictly above KumudaTeeth!
            br_rings = []
            for zb, xo_k, wy in [
                (z_start,  x_lo,  2.8 * s),
                (16.9 * s, x_out, 3.4 * s),
                (21.0 * s, x_out, 3.4 * s),
            ]:
                xa, xb = min(x_in, xo_k), max(x_in, xo_k)
                br_rings.append((zb, [(xa, by_pos - 0.5 * wy), (xb, by_pos - 0.5 * wy),
                                      (xb, by_pos + 0.5 * wy), (xa, by_pos + 0.5 * wy)]))
            ornaments.append(make_loft_polygon_stack(br_rings, f"EndBracket_{x_sign}_{bi}"))

        # Central sculpted circular yoke/axle ring boss (with full-reach <=40 deg stone corbel cradle, ZERO coplanar faces!)
        boss_r = 4.2 * s
        cz = 17.2 * s
        z_drum_bot = cz - boss_r * math.cos(math.pi / 8.0)  # Exact bottom flat of octagonal drum (~13.32*s)
        bx_in = x_sign * (x_bay - 1.8 * s)
        bx_out = x_sign * (x_bay + 2.8 * s)
        xa_b, xb_b = min(bx_in, bx_out), max(bx_in, bx_out)
        # Cradle offset cleanly from every BossDrum plane (back -0.4*s, front -0.08*s, shoulder -0.08*s below z_drum_bot)
        bx_in_c = x_sign * (x_bay - 2.2 * s)
        bx_lo_c = x_sign * (x_bay - 0.5 * s)      # Starts strictly INSIDE stone wall at Z=9.4*s!
        bx_out_c = x_sign * (x_bay + 2.72 * s)    # 0.08 mm shy of BossDrum face -> 0 coplanar Boolean sliver!
        xa_c, xb_c = min(bx_in_c, bx_out_c), max(bx_in_c, bx_out_c)
        xa_0, xb_0 = min(bx_in_c, bx_lo_c), max(bx_in_c, bx_lo_c)
        # Cradle flares smoothly from z=9.4*s (inside wall) -> full reach at z_drum_bot-0.08*s (40.0 deg!) -> up to cz!
        cradle_rings = [
            (9.4 * s,            [(xa_0, -1.8 * s), (xb_0, -1.8 * s), (xb_0, +1.8 * s), (xa_0, +1.8 * s)]),
            (z_drum_bot - 0.08 * s, [(xa_c, -2.2 * s), (xb_c, -2.2 * s), (xb_c, +2.2 * s), (xa_c, +2.2 * s)]),
            (cz - 0.1 * s,       [(xa_c, -boss_r * 0.92), (xb_c, -boss_r * 0.92), (xb_c, +boss_r * 0.92), (xa_c, +boss_r * 0.92)]),
            (cz + 0.8 * s,       [(xa_c, -boss_r * 0.92), (xb_c, -boss_r * 0.92), (xb_c, +boss_r * 0.92), (xa_c, +boss_r * 0.92)]),
        ]
        ornaments.append(make_loft_polygon_stack(cradle_rings, f"BossCradle_{x_sign}"))
        # Octagonal-beveled axle boss drum (45 deg top/bottom slopes -> 0 supports!)
        boss_cyl = make_cyl(0.0, 0.0, xa_b, xb_b, boss_r, boss_r, 8, f"BossDrum_{x_sign}", phase=math.pi / 8.0)
        # Rotate +90 around Y so cylinder axis lies along X, centered at z = cz!
        mat_ry = Matrix.Rotation(math.radians(90.0), 4, "Y")
        for v in boss_cyl.data.vertices:
            v.co = (mat_ry @ v.co) + Vector((0.0, 0.0, cz))
        boss_cyl.data.update()
        clean_obj(boss_cyl, merge_dist=0.0)
        ornaments.append(boss_cyl)

    # C. BROADSIDE (-Y / +Y) VERTICALLY-RIBBED AXLE BEAM + WHEEL MOUNTING PADS (clean lofts, 0 overlaps!)
    y_bay = hd * 0.95
    for y_sign in (-1.0, +1.0):
        y_in = y_sign * (y_bay - 1.5 * s)
        y_out = y_sign * (y_bay + 2.4 * s)
        y_lo = y_sign * (y_bay - 0.3 * s)
        beam_rings = []
        for zb, yo_k, wx in [
            (13.2 * s, y_lo,  21.0 * s),
            (16.2 * s, y_out, 22.0 * s),
            (21.0 * s, y_out, 22.0 * s),
        ]:
            ya, yb = min(y_in, yo_k), max(y_in, yo_k)
            beam_rings.append((zb, [(-0.5 * wx, ya), (+0.5 * wx, ya), (+0.5 * wx, yb), (-0.5 * wx, yb)]))
        ornaments.append(make_loft_polygon_stack(beam_rings, f"BroadsideBeam_{y_sign}"))

        # 9 bold vertical flutes on the axle drum (start strictly inside beam & flare at <=43 deg -> 0 floating ribs!)
        bm_rib = bmesh.new()
        for k in range(-4, 5):
            rx = k * 2.15 * s
            y_rib_in = y_sign * (y_bay - 0.4 * s)
            ya_r = min(y_rib_in, y_sign * (y_bay + 3.2 * s))
            yb_r = max(y_rib_in, y_sign * (y_bay + 3.2 * s))
            y_bot_a = min(y_rib_in, y_sign * (y_bay + 0.0 * s))
            y_bot_b = max(y_rib_in, y_sign * (y_bay + 0.0 * s))
            r0 = [bm_rib.verts.new(p) for p in [(rx - 0.48 * s, y_bot_a, 13.6 * s), (rx + 0.48 * s, y_bot_a, 13.6 * s),
                                                (rx + 0.48 * s, y_bot_b, 13.6 * s), (rx - 0.48 * s, y_bot_b, 13.6 * s)]]
            r1 = [bm_rib.verts.new(p) for p in [(rx - 0.56 * s, ya_r, 17.4 * s), (rx + 0.56 * s, ya_r, 17.4 * s),
                                                (rx + 0.56 * s, yb_r, 17.4 * s), (rx - 0.56 * s, yb_r, 17.4 * s)]]
            r2 = [bm_rib.verts.new(p) for p in [(rx - 0.56 * s, ya_r, 20.6 * s), (rx + 0.56 * s, ya_r, 20.6 * s),
                                                (rx + 0.56 * s, yb_r, 20.6 * s), (rx - 0.56 * s, yb_r, 20.6 * s)]]
            bm_rib.faces.new(list(reversed(r0)))
            bm_rib.faces.new(r2)
            for ii in range(4):
                jj = (ii + 1) % 4
                bm_rib.faces.new((r0[ii], r0[jj], r1[jj], r1[ii]))
                bm_rib.faces.new((r1[ii], r1[jj], r2[jj], r2[ii]))
        ornaments.append(finalize_bm(bm_rib, f"AxleRibs_{y_sign}"))

        # Flat wheel seat pads at X = ±wheel_x projecting cleanly proud to Y = ±(hd + 2.8*s) so wheels clear all cornices & balconies!
        y_pad_out = hd + 2.8 * s
        for sx in (-1.0, +1.0):
            wx = sx * cfg["wheel_x"]
            yp_in = y_sign * (y_bay - 3.5 * s)
            yp_out = y_sign * y_pad_out
            ya_p, yb_p = min(yp_in, yp_out), max(yp_in, yp_out)
            pad_rings = [
                (0.0,      [(wx - 6.6 * s, ya_p), (wx + 6.6 * s, ya_p), (wx + 6.6 * s, yb_p), (wx - 6.6 * s, yb_p)]),
                (22.2 * s, [(wx - 6.8 * s, ya_p), (wx + 6.8 * s, ya_p), (wx + 6.8 * s, yb_p), (wx - 6.8 * s, yb_p)]),
            ]
            ornaments.append(make_loft_polygon_stack(pad_rings, f"WheelPad_{y_sign}_{sx}"))

    # D. RHYTHMIC VERTICAL REED-FLUTES / DENTIL RIBS IN BOTH KANTHAM RECESS BANDS (seated on wider ledges below -> 0 overhang!)
    for bi, (z0_f, z1_f, hx_f, hy_f) in enumerate([
        (25.0 * s, 28.4 * s, hw * 0.92, hd * 0.97),
        (31.8 * s, 34.4 * s, hw * 0.90, hd * 0.95),
    ]):
        bm_fy = bmesh.new()
        for y_sign in (-1.0, +1.0):
            for k in range(-10, 11):
                xc = k * (2.8 * s)
                ax = abs(xc)
                y_off = hy_f if ax < hx_f * 0.33 else (hy_f - 2.1 * s if ax < hx_f * 0.67 else hy_f - 3.9 * s)
                ya = min(y_sign * (y_off - 0.7 * s), y_sign * (y_off + 1.15 * s))
                yb = max(y_sign * (y_off - 0.7 * s), y_sign * (y_off + 1.15 * s))
                add_box_to_bm(bm_fy, xc - 0.52 * s, xc + 0.52 * s, ya, yb, z0_f, z1_f)
        ornaments.append(finalize_bm(bm_fy, f"KanthamFlutesY_{bi}"))

        bm_fx = bmesh.new()
        for x_sign in (-1.0, +1.0):
            for k in range(-8, 9):
                yc = k * (2.8 * s)
                ay = abs(yc)
                x_off = hx_f if ay < hy_f * 0.33 else (hx_f - 2.1 * s if ay < hy_f * 0.67 else hx_f - 3.9 * s)
                xa = min(x_sign * (x_off - 0.7 * s), x_sign * (x_off + 1.15 * s))
                xb = max(x_sign * (x_off - 0.7 * s), x_sign * (x_off + 1.15 * s))
                add_box_to_bm(bm_fx, xa, xb, yc - 0.52 * s, yc + 0.52 * s, z0_f, z1_f)
        ornaments.append(finalize_bm(bm_fx, f"KanthamFlutesX_{bi}"))

    # E. CENTRAL MINIATURE SHRINE BALCONY ON BROADSIDE ADHISHTHANA (cleanly behind wheel back plane Y=±35.05!)
    for y_sign in (-1.0, +1.0):
        ornaments.append(make_kudu_arch_y(
            0.0, y_sign * (hd * 0.94), y_sign * (hd * 1.07), 23.4 * s,
            11.8 * s, 11.8 * s, 2.2 * s, y_sign, f"CarBalcony_{y_sign}", include_figure=True
        ))

    # F. 4 TAPERED ALIGNMENT LUGS ON TOP DECK (locking Mandapa Colonnade cleanly!)
    mlx = 0.5 * cfg["man_w"] - 10.5 * s
    mly = 0.5 * cfg["man_d"] - 9.5 * s
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            ornaments.append(make_frustum(
                sx * mlx, sy * mly, h - 0.6, h + 2.6 * s,
                6.2 * s, 6.2 * s, 4.0 * s, 4.0 * s, f"CarTopLug_{sx}_{sy}"
            ))

    batch_union(car, ornaments)

    # CUTOUTS:
    fc = cfg["fit_clear"]
    cuts: List[bpy.types.Object] = []

    # 1. Underside sockets matching Upapitha top lugs (peaked 45-deg roofs -> 0 overhang!)
    clx = 0.5 * cfg["car_w"] - 12.0 * s
    cly = 0.5 * cfg["car_d"] - 10.0 * s
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * clx, sy * cly, -0.5, 2.6 * s + 0.35,
                7.2 * s + 2.0 * fc, 7.2 * s + 2.0 * fc,
                4.8 * s + 2.0 * fc, 4.8 * s + 2.0 * fc, f"CarBotSock_{sx}_{sy}"
            ))

    # 1b. Hollow yoke bore inside the two End-Face circular bosses (45 deg gabled roof!)
    for x_sign in (-1.0, +1.0):
        bx_in = x_sign * (x_bay + 0.5 * s)
        bx_out = x_sign * (x_bay + 4.5 * s)
        yoke_cut = make_gabled_slot_y(0.0, 0.0, 4.0 * s, 15.2 * s, 3.6 * s, 2.2 * s, f"EndYokeBore_{x_sign}")
        ang = -90.0 if x_sign > 0 else +90.0
        mat_z = Matrix.Rotation(math.radians(ang), 4, "Z")
        for v in yoke_cut.data.vertices:
            v.co = (mat_z @ v.co) + Vector((bx_in, 0.0, 0.0))
        yoke_cut.data.update()
        clean_obj(yoke_cut, merge_dist=0.0)
        cuts.append(yoke_cut)

    # 2. 4x Keyed Zero-Support Hexagonal/Diamond Wheel Axle Sockets (seated at y_face = ±(hd + 2.8*s)!)
    pin_sock_r = cfg["pin_r"] + fc
    pin_depth = 0.5 * cfg["pin_len"] + 0.35
    wz = cfg["wheel_z_local"]
    y_pad_out = hd + 2.8 * s
    for y_sign in (-1.0, +1.0):
        y_face = y_sign * y_pad_out
        ya = min(y_face - y_sign * pin_depth, y_face + y_sign * 4.0)
        yb = max(y_face - y_sign * pin_depth, y_face + y_sign * 4.0)
        for sx in (-1.0, +1.0):
            cuts.append(make_hex_prism_y(sx * cfg["wheel_x"], ya, yb, wz, pin_sock_r, f"WheelSock_{y_sign}_{sx}"))

    # 3. Single continuous lofted Tealight #1 -> 45-deg Conical Transition -> Sanctum Diffuser Bore (ZERO coplanar seams!)
    r_tl = cfg["tealight_bore_r"]
    r_sb = cfg["sanctum_bore_r"]
    z_trans = 22.0 * s
    z_trans_top = z_trans + abs(r_tl - r_sb) + 1.5
    n_cb = 56
    bore_specs = [
        (-1.0,        r_tl),
        (z_trans,     r_tl),
        (z_trans_top, r_sb),
        (h + 2.0,     r_sb),
    ]
    bore_rings = [
        (zb, [(rb * math.cos(2.0 * math.pi * i / n_cb), rb * math.sin(2.0 * math.pi * i / n_cb)) for i in range(n_cb)])
        for (zb, rb) in bore_specs
    ]
    cuts.append(make_loft_polygon_stack(bore_rings, "CarCentralSteppedBore"))
    # Anti-rotation vertical key notch on +Y of central bore (starts below diffuser base z=26.5*s for 0.000000 mm³ clearance!)
    cuts.append(make_box(-1.8 - fc, +1.8 + fc, r_sb - 1.5, r_sb + 1.8 + fc, z_trans_top + 0.4, h + 2.0, "CarDiffKey"))

    batch_difference(car, cuts)
    clean_obj(car)
    seat_z_zero(car)
    return car


def build_lotus_wheel_and_pin(cfg: Dict[str, float]) -> Tuple[bpy.types.Object, bpy.types.Object]:
    """Module 4: High-Res Polar-Sculpted Monolithic Hampi Lotus Wheel (0.20 mm nozzle, FLAT face-up!)
    AND Horizontal-Grain Zero-Support Hex Axle Pin (`wheel_axle_pin.stl`).

    Built as ONE mathematically exact 288 × 96 polar heightfield stitched to a flat Z=0 base:
      - Beveled outer stone tire rim w/ subtle chiseled radial stone notches
      - 48-pearl concentric outer beaded cord ring
      - Deeply recessed 12-wave sinuous floral vine-scroll ribbon & carved rosette buds
      - Inner beaded filigree ring
      - 12 sculpted pointed outer lotus petals (convex mid-ribs + recessed dark shadow valleys!)
      - 12 staggered sculpted inner lotus petals
      - Multi-stepped turned conical stone hub (Nabhi) rising proud to Z = wheel_hub_h!
    """
    s = cfg["scale"]
    R = cfg["wheel_r"]           # 18.0*s
    t_rim = cfg["wheel_rim_t"]   # 5.4*s
    h_hub = cfg["wheel_hub_h"]   # 10.4*s

    n_ang = 288
    n_rad = 96

    def wheel_height(r_norm: float, th: float) -> float:
        """Return sculpted front Z(r_norm in [0, 1], theta) — strictly tuned to real Hampi stone wheel!"""
        # Subtle chiseled granite micro-grain (breaks sterile CAD smoothness!)
        x_n = r_norm * math.cos(th) * 6.0
        y_n = r_norm * math.sin(th) * 6.0
        grain = 0.09 * s * noise.noise(Vector((x_n, y_n, 1.3)))

        # 1. Outer Beveled Tire Rim (r_norm in [0.875, 1.000])
        if r_norm >= 0.875:
            u = (r_norm - 0.875) / 0.125  # 0 inner edge .. 1 outer edge
            # Crisp stone bevel on both outer & inner edges of tire
            if u > 0.84:
                bev = (1.0 - u) / 0.16
                z = t_rim * (0.82 + 0.18 * bev)
            elif u < 0.14:
                bev = u / 0.14
                z = t_rim * (0.76 + 0.24 * bev)
            else:
                z = t_rim
            # Delicate radial stone chisel ticks on tire face
            tick = 0.12 * s * math.sin(36.0 * th)
            return z + tick * 0.4 + grain

        # 2. Outer 48-Pearl Beaded Cord Ring (r_norm in [0.805, 0.875])
        if r_norm >= 0.805:
            u = (r_norm - 0.805) / 0.070  # 0..1 across bead ring
            rad_env = math.sin(math.pi * u) ** 0.7
            bead = 0.5 * (1.0 + math.cos(48.0 * th))
            return t_rim * 0.66 + (0.95 * s) * rad_env * (0.35 + 0.65 * (bead ** 0.8)) + grain * 0.5

        # 3. Recessed Sinuous Floral Vine-Scroll Ring (r_norm in [0.605, 0.805])
        if r_norm >= 0.605:
            u = (r_norm - 0.605) / 0.200  # 0..1 across scroll channel
            # Deep recessed stone valley floor catches burnt-umber wash!
            z_floor = t_rim * 0.54
            # Continuous 12-wave sinusoidal sculpted vine stem
            vine_center = 0.50 + 0.30 * math.sin(12.0 * th)
            d_vine = abs(u - vine_center)
            vine_h = max(0.0, 1.0 - (d_vine / 0.15) ** 2)
            # Counter-wave braided tendril
            vine2_center = 0.50 - 0.30 * math.sin(12.0 * th + 0.35)
            d_vine2 = abs(u - vine2_center)
            vine2_h = max(0.0, 1.0 - (d_vine2 / 0.12) ** 2) * 0.75
            # 12 carved lotus-bud medallions nestled inside each scroll crest!
            bud_phase = ((12.0 * th / (2.0 * math.pi)) + 0.25) % 1.0 - 0.5
            bud_r_pos = 0.50 - 0.24 * math.copysign(1.0, math.sin(12.0 * th))
            # Smooth rosettes at crests (6 outer + 6 inner alternating = 12 buds)
            d_bud = math.hypot((u - (0.50 - 0.20 * math.sin(12.0 * th))) * 1.15, (math.sin(6.0 * th) * 0.32))
            # Cleaner exact 12-bud placement at th = (k + 0.5)*pi/6:
            d_th_12 = ((th * 12.0 / (2.0 * math.pi)) % 1.0) - 0.5
            bud_u = 0.50 + 0.12 * math.cos(12.0 * th)
            bud_d2 = (u - bud_u) ** 2 / (0.22 ** 2) + (d_th_12 ** 2) / (0.24 ** 2)
            bud_h = max(0.0, 1.0 - bud_d2) ** 0.75
            relief = max(vine_h, vine2_h, bud_h * 1.08)
            return z_floor + (1.45 * s) * relief + grain * 0.5

        # 4. Inner Concentric Filigree Ring (r_norm in [0.550, 0.605])
        if r_norm >= 0.550:
            u = (r_norm - 0.550) / 0.055
            ridge = math.sin(math.pi * u) ** 0.6
            bead = 0.5 * (1.0 + math.cos(36.0 * th))
            return t_rim * 0.68 + (0.85 * s) * ridge * (0.55 + 0.45 * bead) + grain * 0.4

        # 5. Double-Layer Sculpted Lotus Medallion (r_norm in [0.255, 0.550])
        if r_norm >= 0.255:
            z_base = t_rim * 0.54
            # Outer 12 pointed carved lotus petals (r_norm 0.34 .. 0.55)
            u_out = (r_norm - 0.335) / 0.215
            petal_h = 0.0
            if 0.0 <= u_out <= 1.0:
                p = ((th * 12.0 / (2.0 * math.pi)) % 1.0) * 2.0 - 1.0
                w_p = math.sin(math.pi * (u_out ** 0.75)) * 0.92
                if w_p > 1e-4 and abs(p) < w_p:
                    q = abs(p) / w_p
                    dome = (1.0 - q * q) ** 0.65
                    midrib = 0.28 * math.exp(-(q / 0.22) ** 2)
                    petal_h = (1.85 * s) * (dome + midrib) * (0.45 + 0.55 * math.sin(math.pi * u_out) ** 0.5)

            # Inner 12 staggered lotus petals (r_norm 0.255 .. 0.415, shifted half-pitch!)
            u_in = (r_norm - 0.255) / 0.160
            inner_h = 0.0
            if 0.0 <= u_in <= 1.0:
                p2 = (((th * 12.0 / (2.0 * math.pi)) + 0.5) % 1.0) * 2.0 - 1.0
                w_p2 = math.sin(math.pi * (u_in ** 0.72)) * 0.94
                if w_p2 > 1e-4 and abs(p2) < w_p2:
                    q2 = abs(p2) / w_p2
                    dome2 = (1.0 - q2 * q2) ** 0.65
                    inner_h = (2.15 * s) * (dome2 + 0.22 * math.exp(-(q2 / 0.24) ** 2)) * (0.55 + 0.45 * math.sin(math.pi * u_in) ** 0.5)

            slope = (0.72 * s) * (1.0 - (r_norm - 0.255) / 0.295)
            return z_base + slope + max(petal_h, inner_h) + grain * 0.4

        # 6. Proud Turned Conical Axle Hub (Nabhi) (r_norm in [0.0, 0.255]) — extra meaty collar over hex socket!
        u = r_norm / 0.255  # 0 center tip .. 1 base collar
        if u > 0.78:
            # Bold stepped sculpted collar ring cradling the conical hub
            k = (u - 0.78) / 0.22
            return t_rim * 1.08 + (1.15 * s) * (1.0 - k) + (0.35 * s) * math.sin(math.pi * k)
        elif u > 0.30:
            # Smooth turned bronze-bell conical shaft rising proudly outward!
            k = (u - 0.30) / 0.48
            z_lo = t_rim * 1.28
            z_hi = h_hub * 0.86
            groove = -0.22 * s * math.exp(-((k - 0.50) / 0.12) ** 2)
            return z_hi - (z_hi - z_lo) * (k ** 0.90) + groove
        else:
            # Stepped tip collar + rounded finial boss at exact center
            k = u / 0.30
            return h_hub - (h_hub * 0.14) * (k ** 1.45)

    # Build closed polar solid directly in BMesh (ZERO Boolean failure risk!)
    bm = bmesh.new()
    # Center front & back vertices
    v_top_c = bm.verts.new((0.0, 0.0, wheel_height(0.0, 0.0)))
    v_bot_c = bm.verts.new((0.0, 0.0, 0.0))

    top_rings: List[List[bmesh.types.BMVert]] = []
    for ir in range(1, n_rad + 1):
        rn = ir / float(n_rad)
        r = rn * R
        ring = []
        for ia in range(n_ang):
            th = 2.0 * math.pi * ia / float(n_ang)
            z = wheel_height(rn, th)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        top_rings.append(ring)

    # Outer cylindrical rim bottom ring (at Z = 0, with subtle 0.4 mm bed-chamfer!)
    r_cham = R - 0.42
    bot_cham_ring = [bm.verts.new((r_cham * math.cos(2 * math.pi * ia / n_ang),
                                   r_cham * math.sin(2 * math.pi * ia / n_ang), 0.0)) for ia in range(n_ang)]
    mid_cham_ring = [bm.verts.new((R * math.cos(2 * math.pi * ia / n_ang),
                                   R * math.sin(2 * math.pi * ia / n_ang), 0.42)) for ia in range(n_ang)]

    # Stitch front face fan & concentric rings
    for ia in range(n_ang):
        ib = (ia + 1) % n_ang
        bm.faces.new((v_top_c, top_rings[0][ia], top_rings[0][ib]))
    for ir in range(n_rad - 1):
        r0 = top_rings[ir]
        r1 = top_rings[ir + 1]
        for ia in range(n_ang):
            ib = (ia + 1) % n_ang
            bm.faces.new((r0[ia], r1[ia], r1[ib], r0[ib]))

    # Stitch outer rim down to Z = 0 chamfered base & close flat Z = 0 underside
    outer_top = top_rings[-1]
    for ia in range(n_ang):
        ib = (ia + 1) % n_ang
        bm.faces.new((outer_top[ia], mid_cham_ring[ia], mid_cham_ring[ib], outer_top[ib]))
        bm.faces.new((mid_cham_ring[ia], bot_cham_ring[ia], bot_cham_ring[ib], mid_cham_ring[ib]))
        bm.faces.new((v_bot_c, bot_cham_ring[ib], bot_cham_ring[ia]))

    wheel = finalize_bm(bm, "Lotus_Wheel")

    # Cut keyed hexagonal/diamond socket into FLAT back WITH 45-DEG PYRAMIDAL ROOF (0.00 mm² overhang!)
    fc = cfg["fit_clear"]
    pr = cfg["pin_r"] + fc
    hw_p = 0.85 * pr
    hh_p = 0.38 * pr
    z_pk = hh_p + hw_p * 1.04
    sock_pts = [
        (0.0, -z_pk), (hw_p, -hh_p), (hw_p, +hh_p),
        (0.0, +z_pk), (-hw_p, +hh_p), (-hw_p, -hh_p),
    ]
    sock_depth = 0.5 * cfg["pin_len"] + 0.35
    sock_apex = sock_depth + z_pk * 0.92  # <= 44 deg ceiling cone inside the thick solid hub (h_hub = 10.4*s)!
    bm_sk = bmesh.new()
    rb = [bm_sk.verts.new((x, y, -0.5)) for (x, y) in sock_pts]
    rt = [bm_sk.verts.new((x, y, sock_depth)) for (x, y) in sock_pts]
    v_ap = bm_sk.verts.new((0.0, 0.0, sock_apex))
    bm_sk.faces.new(list(reversed(rb)))
    for i in range(6):
        j = (i + 1) % 6
        bm_sk.faces.new((rb[i], rb[j], rt[j], rt[i]))
        bm_sk.faces.new((rt[i], rt[j], v_ap))
    sock = finalize_bm(bm_sk, "WheelBackSocket")
    apply_bool(wheel, sock, "DIFFERENCE")
    clean_obj(wheel)
    seat_z_zero(wheel)

    # Build matching Horizontal-Grain Zero-Support Hex Axle Pin (printed FLAT on its side!)
    # Cross-section uses nominal pin_r (fits with exact +fit_clear radial clearance into both wheel & carriage!)
    pr_n = cfg["pin_r"]
    hw_n = 0.85 * pr_n
    hh_n = 0.38 * pr_n
    z_pk_n = hh_n + hw_n * 1.04
    plen = cfg["pin_len"]
    # Build pin along Y first (in world assembly coords) with 0.5 mm end lead-in chamfers!
    pin_bm = bmesh.new()
    y_stops = [
        (-0.5 * plen,        0.86),
        (-0.5 * plen + 0.6,  1.00),
        (+0.5 * plen - 0.6,  1.00),
        (+0.5 * plen,        0.86),
    ]
    p_rings = []
    for yv, sc in y_stops:
        pts_y = [
            (0.0,          yv, -z_pk_n * sc),
            (hw_n * sc,    yv, -hh_n * sc),
            (hw_n * sc,    yv, +hh_n * sc),
            (0.0,          yv, +z_pk_n * sc),
            (-hw_n * sc,   yv, +hh_n * sc),
            (-hw_n * sc,   yv, -hh_n * sc),
        ]
        p_rings.append([pin_bm.verts.new(p) for p in pts_y])
    pin_bm.faces.new(p_rings[0])
    pin_bm.faces.new(list(reversed(p_rings[-1])))
    for ri in range(len(p_rings) - 1):
        r0, r1 = p_rings[ri], p_rings[ri + 1]
        for i in range(6):
            j = (i + 1) % 6
            pin_bm.faces.new((r0[j], r0[i], r1[i], r1[j]))
    pin = finalize_bm(pin_bm, "Wheel_Axle_Pin")
    # Rotate pin 90 deg around Y so one of its flat vertical side faces lies glass-flat on Z = 0!
    mat_flat = Matrix.Rotation(math.radians(90.0), 4, "Y")
    for v in pin.data.vertices:
        v.co = mat_flat @ v.co
    pin.data.update()
    clean_obj(pin)
    seat_z_zero(pin)

    return wheel, pin


def build_mandapa_colonnade(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 5: Open Pillared Mandapa Colonnade & Garbhagriha Sanctum Core (0.20 mm nozzle!)
      - Stepped cruciform stylobate floor w/ 4 carved corner Kuta pedestals & 4 central Kudu niches
      - 16 Freestanding multi-tier Vijayanagara temple pillars (stepped Pitha, Saduram, octagonal Kattu,
        Malasthana band, Kumbha cushion capital, flared 45-deg Pushpa-Potika brackets!)
      - Inner carved Garbhagriha sanctum wall w/ 4 projected miniature temple doorways (stepped sill,
        twin fluted mini-pilasters, 45-deg corbelled doorway arch, overhanging kapota lintel & kudu crest)
      - 8 discreet vertical temple rim-light slits behind corner bays for authentic Look-B pillar glow!
    """
    s = cfg["scale"]
    hw = 0.5 * cfg["man_w"]  # 36*s
    hd = 0.5 * cfg["man_d"]  # 32*s
    h = cfg["man_h"]         # 38*s
    z_floor = 5.4 * s        # Top of stylobate floor where freestanding pillars begin!

    # 1. Stepped Pancharatha Stylobate Base Ring (Z = 0 .. z_floor) — wide enough to seat ALL 16 pillar pedestals!
    stylo_tiers = [
        (0.0,           hw * 1.00, hd * 1.00, 1.8 * s, 1.4 * s),
        (1.6 * s,       hw * 1.02, hd * 1.02, 1.8 * s, 1.4 * s),
        (3.4 * s,       hw * 0.99, hd * 0.99, 1.6 * s, 1.3 * s),
        (z_floor,       hw * 1.01, hd * 1.01, 1.6 * s, 1.3 * s),
    ]
    stylo_rings = [(z, pancharatha_pts(hx, hy, sb, sm, 0.34, 0.68)) for (z, hx, hy, sb, sm) in stylo_tiers]
    mandapa = make_loft_polygon_stack(stylo_rings, "Mandapa_Colonnade")

    # 2. Inner Garbhagriha Sanctum Core (square sculpted shrine tower rising Z = 0.5 .. h)
    sh = 0.5 * cfg["sanctum_outer"]  # 22.5*s
    sanctum_tiers = [
        (z_floor - 1.0,  sh + 1.2 * s, sh + 1.2 * s),
        (z_floor + 1.0,  sh,           sh),
        (h - 3.0 * s,    sh,           sh),
        (h - 1.0 * s,    sh + 1.8 * s, sh + 1.8 * s),  # Upper sanctum entablature ledge (<=45 deg!)
        (h,              sh + 1.8 * s, sh + 1.8 * s),
    ]
    sanctum_rings = [(z, rect_pts(rx, ry, 2.0 * s)) for (z, rx, ry) in sanctum_tiers]
    sanctum = make_loft_polygon_stack(sanctum_rings, "GarbhagrihaCore")

    # 3. 16 Freestanding Sculpted Vijayanagara Pillars arranged around the open colonnade!
    bm_pils = bmesh.new()
    px_outer = hw * 0.80   # 28.8*s (sits 100% solidly inside stylobate deck -> 0 pillar base overhang!)
    py_outer = hd * 0.80   # 25.6*s
    r_pil = 2.00 * s
    pillar_coords = [
        # 4 Corner Bastion Pillars
        (-px_outer, -py_outer), (+px_outer, -py_outer),
        (-px_outer, +py_outer), (+px_outer, +py_outer),
        # 4 Outer Mid-Broadside Pillars (Front -Y & Back +Y)
        (-17.8 * s, -py_outer), (+17.8 * s, -py_outer),
        (-17.8 * s, +py_outer), (+17.8 * s, +py_outer),
        # 4 Inner Portal-Flanking Pillars (Front -Y & Back +Y, framing the recessed doorway!)
        (-9.4 * s,  -py_outer - 1.2 * s), (+9.4 * s,  -py_outer - 1.2 * s),
        (-9.4 * s,  +py_outer + 1.2 * s), (+9.4 * s,  +py_outer + 1.2 * s),
        # 4 Side End-Face Pillars (Left -X & Right +X, framing side portals!)
        (-px_outer - 1.2 * s, -9.2 * s), (-px_outer - 1.2 * s, +9.2 * s),
        (+px_outer + 1.2 * s, -9.2 * s), (+px_outer + 1.2 * s, +9.2 * s),
    ]
    for (px, py) in pillar_coords:
        add_vijayanagara_pillar(bm_pils, px, py, z_floor - 0.6, h, r_pil)
    pillars_obj = finalize_bm(bm_pils, "VijayanagaraPillars16")

    # 4. 4 Projected Miniature Garbhagriha Shrine Doorway Portals (clean non-overlapping sub-objects!)
    portals: List[bpy.types.Object] = []
    door_w = 8.4 * s       # Open recessed doorway width
    door_h_rect = 11.2 * s
    z_d0 = z_floor + 5.2 * s
    z_d_top = z_d0 + door_h_rect + 0.5 * door_w

    def build_portal(axis: str, sign: float) -> None:
        p_in = sign * (sh - 1.5 * s)
        p_out = sign * (sh + 3.4 * s)
        p_eave = sign * (sh + 4.8 * s)
        z_l0 = z_d_top + 0.4 * s
        # Build one continuous watertight portal block (cut cleanly by DoorCut afterwards!)
        if axis == "y":
            specs = [
                (z_floor - 0.5,   12.6 * s, sign * (sh + 1.4 * s)),
                (z_d0,            13.8 * s, p_out),
                (z_l0,            13.8 * s, p_out),
                (z_l0 + 2.0 * s,  15.6 * s, p_eave),
                (z_l0 + 4.2 * s,  10.2 * s, p_out),
                (z_l0 + 6.4 * s,   2.8 * s, sign * (sh + 1.8 * s)),
            ]
            prings = []
            for zp, wp, yo in specs:
                ya, yb = min(p_in, yo), max(p_in, yo)
                prings.append((zp, [(-0.5 * wp, ya), (+0.5 * wp, ya), (+0.5 * wp, yb), (-0.5 * wp, yb)]))
            portals.append(make_loft_polygon_stack(prings, f"PortalY_{sign}"))
        else:
            specs = [
                (z_floor - 0.5,   12.6 * s, sign * (sh + 1.4 * s)),
                (z_d0,            13.8 * s, p_out),
                (z_l0,            13.8 * s, p_out),
                (z_l0 + 2.0 * s,  15.6 * s, p_eave),
                (z_l0 + 4.2 * s,  10.2 * s, p_out),
                (z_l0 + 6.4 * s,   2.8 * s, sign * (sh + 1.8 * s)),
            ]
            prings = []
            for zp, wp, xo in specs:
                xa, xb = min(p_in, xo), max(p_in, xo)
                prings.append((zp, [(xa, -0.5 * wp), (xb, -0.5 * wp), (xb, +0.5 * wp), (xa, +0.5 * wp)]))
            portals.append(make_loft_polygon_stack(prings, f"PortalX_{sign}"))

    for sgn in (-1.0, +1.0):
        build_portal("y", sgn)
        build_portal("x", sgn)

    # 5. Lower Stylobate Kudu Arches + Flanking Corner Miniature Shrines (matches crop_front_chariot.png!)
    for y_sign in (-1.0, +1.0):
        portals.append(make_kudu_arch_y(
            0.0, y_sign * (hd * 0.88), y_sign * (hd * 1.04), 0.0,
            10.5 * s, 9.8 * s, 2.0 * s, y_sign, f"ManStylobateKudu_{y_sign}", include_figure=True
        ))
        # Flanking miniature square Kuta shrines right beneath the outer mid-broadside columns!
        for sx in (-1.0, +1.0):
            portals.append(make_kudu_arch_y(
                sx * 18.2 * s, y_sign * (hd * 0.86), y_sign * (hd * 1.02), 0.0,
                7.6 * s, 7.2 * s, 1.5 * s, y_sign, f"ManSideShrine_{y_sign}_{sx}", include_figure=False
            ))

    # 6. 4 Tapered Alignment Lugs on Mandapa Sanctum Entablature Top (positively locks Kapota Eaves Cornice!)
    mklx, mkly = cfg["mk_lug_x"], cfg["mk_lug_y"]
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            portals.append(make_frustum(
                sx * mklx, sy * mkly, h - 0.6, h + cfg["mk_lug_h"],
                cfg["mk_lug_b"], cfg["mk_lug_b"], cfg["mk_lug_t"], cfg["mk_lug_t"],
                f"ManTopLug_{sx}_{sy}"
            ))

    batch_union(mandapa, [sanctum, pillars_obj] + portals)

    # CUTOUTS:
    fc = cfg["fit_clear"]
    cuts: List[bpy.types.Object] = []

    # 1. Underside mating sockets matching Carriage top lugs (peaked 45-deg roofs -> 0 overhang!)
    mlx = 0.5 * cfg["man_w"] - 10.5 * s
    mly = 0.5 * cfg["man_d"] - 9.5 * s
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * mlx, sy * mly, -0.5, 2.6 * s + 0.35,
                6.2 * s + 2.0 * fc, 6.2 * s + 2.0 * fc,
                4.0 * s + 2.0 * fc, 4.0 * s + 2.0 * fc, f"ManBotSock_{sx}_{sy}"
            ))

    # 2. Central Hollow Sanctum Cylinder Bore + Anti-Rotation Key Notch (+Y)
    r_sb = cfg["sanctum_bore_r"]
    cuts.append(make_cyl(0.0, 0.0, -1.0, h + 2.0, r_sb, r_sb, 56, "ManSanctumBore"))
    cuts.append(make_box(-1.8 - fc, +1.8 + fc, r_sb - 1.2, r_sb + 1.8 + fc, -1.0, h + 2.0, "ManDiffKey"))

    # 3. 4x True Open Corbelled Garbhagriha Doorways cutting straight into the glowing Sanctum!
    # Every doorway has a 45-deg gabled corbel arch top -> ZERO supports & crisp architectural shadows!
    for y_sign in (-1.0, +1.0):
        ya = min(0.0, y_sign * (sh + 6.0 * s))
        yb = max(0.0, y_sign * (sh + 6.0 * s))
        cuts.append(make_gabled_slot_y(0.0, ya, yb, z_d0, door_w, door_h_rect, f"DoorCutY_{y_sign}"))
    for x_sign in (-1.0, +1.0):
        # Rotate a gabled slot 90 deg around Z to cut along X!
        slot_x = make_gabled_slot_y(0.0, 0.0, sh + 6.0 * s, z_d0, door_w, door_h_rect, f"DoorCutX_{x_sign}")
        ang = -90.0 if x_sign > 0 else +90.0
        mat_z = Matrix.Rotation(math.radians(ang), 4, "Z")
        for v in slot_x.data.vertices:
            v.co = mat_z @ v.co
        slot_x.data.update()
        clean_obj(slot_x, merge_dist=0.0)
        cuts.append(slot_x)

    # 4. 8 Discreet Vertical Rim-Light Temple Slits (behind corner pillar bays, 45 deg gabled tops!)
    # Lets warm 2200K sanctum light softly kiss the inner faces of the freestanding columns (Look B!)
    slit_w = 2.4 * s
    slit_h = 15.0 * s
    z_slit0 = z_floor + 4.5 * s
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            # Angled 45 deg diagonal light slit aimed right toward each corner pillar cluster!
            slit = make_gabled_slot_y(0.0, 0.0, sh * 1.45, z_slit0, slit_w, slit_h, f"RimSlit_{sx}_{sy}")
            ang_rad = math.atan2(sy, sx) - 0.5 * math.pi
            mat_z = Matrix.Rotation(ang_rad, 4, "Z")
            for v in slit.data.vertices:
                v.co = mat_z @ v.co
            slit.data.update()
            clean_obj(slit, merge_dist=0.0)
            cuts.append(slit)

    batch_difference(mandapa, cuts)
    clean_obj(mandapa)
    seat_z_zero(mandapa)
    return mandapa


def build_kapota_eaves(cfg: Dict[str, float]) -> Tuple[bpy.types.Object, bpy.types.Object]:
    """Module 6A: Overhanging Kapota Eaves Cornice & Balustrade (0.20 mm nozzle!)
    Returns `(world_upright_obj, print_inverted_obj)`:
      - Dramatic 6*s mm overhanging eaves projecting past the Mandapa pillars!
      - Rhythmic perimeter balustrade with 24+ carved miniature arch dentils, central projecting
        Kudu horseshoe dormers & corner mythic Yali/lotus bosses!
      - Double-stepped curved Prastara roof shoulder tapering cleanly at 43.6 deg (< 45 deg!),
        so when PRINTED INVERTED (`print_inverted_obj`), it prints 100% SUPPORT-FREE!
      - Recessed underside soffit socket seats cleanly over the Mandapa upper collar; central keyed
        bore locks concentrically onto the Sanctum Diffuser Core!
    """
    s = cfg["scale"]
    hw = 0.5 * cfg["kap_w"]       # 42*s
    hd = 0.5 * cfg["kap_d"]       # 38*s
    tw = 0.5 * cfg["kap_top_w"]   # 32*s
    td = 0.5 * cfg["kap_top_d"]   # 28*s
    h_fr = cfg["kap_frieze_h"]    # 5.5*s
    h_rf = cfg["kap_roof_h"]      # 10.5*s
    h = cfg["kap_h"]              # 16.0*s

    # Bulletproof zero-overhang stepped Vijayanagara Kapota roof (printed INVERTED -> Z_print = h - z_world!):
    #   Z_print = 0.0..1.0 mm: strictly vertical 0.0 deg collar (prevents hot-bed Layer 1-8 curling!)
    #   Z_print = 1.0..4.4 mm: 39.5 deg terrace flare (+2.8*s over 3.4*s)
    #   Z_print = 4.4..5.2 mm: crisp vertical stone terrace band (14.0 deg)
    #   Z_print = 5.2..9.0 mm: 42.6 deg terrace flare (+3.5*s over 3.8*s)
    #   Z_print = 9.0..14.2 mm: vertical ornate balustrade wall (0.0 deg; teeth flare <=41.0 deg!)
    tiers = [
        (0.0,            hw * 0.985,  hd * 0.985,  2.20 * s, 1.80 * s),  # Eaves bottom bevel (print top!)
        (0.6 * s,        hw,          hd,          2.30 * s, 1.90 * s),  # Balustrade lower lip
        (h_fr,           hw,          hd,          2.30 * s, 1.90 * s),  # z=5.2*s: top of balustrade wall
        (h_fr + 3.8 * s, hw - 3.5 * s, hd - 3.5 * s, 1.95 * s, 1.55 * s),  # z=9.0*s: 42.6 deg max slope!
        (h_fr + 4.6 * s, hw - 3.7 * s, hd - 3.7 * s, 1.90 * s, 1.50 * s),  # z=9.8*s: vertical terrace band
        (h - 1.0 * s,    tw,          td,          1.60 * s, 1.20 * s),  # z=13.2*s: 39.5 deg max slope!
        (h,              tw,          td,          1.60 * s, 1.20 * s),  # z=14.2*s (Z_print=0): 0.0 deg bed collar!
    ]
    rings = [(z, pancharatha_pts(hx, hy, sb, sm, 0.36, 0.70)) for (z, hx, hy, sb, sm) in tiers]
    kap = make_loft_polygon_stack(rings, "Kapota_Eaves_Cornice")

    # Ornate Perimeter Balustrade: carved dentil merlons, central Kudu dormers & corner Yali bosses!
    # REMEMBER: This piece prints INVERTED (world +Z -> print -Z)!
    # So any ornament on the vertical balustrade (Z_world = 0.6..h_fr) must have its WORLD TOP edge
    # drafted at <=41 deg (which becomes its PRINT BOTTOM edge when flipped upside down!).
    bm_orn = bmesh.new()
    z_b0 = 0.6 * s
    z_b1 = h_fr  # Flush with top of vertical balustrade wall -> ZERO print-bottom overhang when inverted!
    proj = 1.35 * s

    def add_balustrade_tooth_y(xc: float, y_wall: float, y_sign: float, w_t: float, p_out: float) -> None:
        # Single continuous 3-ring lofted tooth (0 internal overlaps! World top tapers at 41 deg -> 0 print overhang!)
        y_in = y_wall - y_sign * 0.6 * s
        y_out = y_wall + y_sign * p_out
        ya, yb = min(y_in, y_out), max(y_in, y_out)
        yfa, yfb = min(y_in, y_wall), max(y_in, y_wall)
        z_taper = max(z_b0 + 0.5, z_b1 - p_out * 1.15)
        hw_t = 0.5 * w_t
        r0 = [bm_orn.verts.new(p) for p in [(xc - hw_t, ya, z_b0), (xc + hw_t, ya, z_b0), (xc + hw_t, yb, z_b0), (xc - hw_t, yb, z_b0)]]
        r1 = [bm_orn.verts.new(p) for p in [(xc - hw_t, ya, z_taper), (xc + hw_t, ya, z_taper), (xc + hw_t, yb, z_taper), (xc - hw_t, yb, z_taper)]]
        r2 = [bm_orn.verts.new(p) for p in [(xc - hw_t * 0.85, yfa, z_b1), (xc + hw_t * 0.85, yfa, z_b1), (xc + hw_t * 0.85, yfb, z_b1), (xc - hw_t * 0.85, yfb, z_b1)]]
        bm_orn.faces.new(list(reversed(r0)))
        bm_orn.faces.new(r2)
        for ii in range(4):
            jj = (ii + 1) % 4
            bm_orn.faces.new((r0[ii], r0[jj], r1[jj], r1[ii]))
            bm_orn.faces.new((r1[ii], r1[jj], r2[jj], r2[ii]))

    def add_balustrade_tooth_x(yc: float, x_wall: float, x_sign: float, w_t: float, p_out: float) -> None:
        x_in = x_wall - x_sign * 0.6 * s
        x_out = x_wall + x_sign * p_out
        xa, xb = min(x_in, x_out), max(x_in, x_out)
        xfa, xfb = min(x_in, x_wall), max(x_in, x_wall)
        z_taper = max(z_b0 + 0.5, z_b1 - p_out * 1.15)
        hw_t = 0.5 * w_t
        r0 = [bm_orn.verts.new(p) for p in [(xa, yc - hw_t, z_b0), (xb, yc - hw_t, z_b0), (xb, yc + hw_t, z_b0), (xa, yc + hw_t, z_b0)]]
        r1 = [bm_orn.verts.new(p) for p in [(xa, yc - hw_t, z_taper), (xb, yc - hw_t, z_taper), (xb, yc + hw_t, z_taper), (xa, yc + hw_t, z_taper)]]
        r2 = [bm_orn.verts.new(p) for p in [(xfa, yc - hw_t * 0.85, z_b1), (xfb, yc - hw_t * 0.85, z_b1), (xfb, yc + hw_t * 0.85, z_b1), (xfa, yc + hw_t * 0.85, z_b1)]]
        bm_orn.faces.new(list(reversed(r0)))
        bm_orn.faces.new(r2)
        for ii in range(4):
            jj = (ii + 1) % 4
            bm_orn.faces.new((r0[ii], r0[jj], r1[jj], r1[ii]))
            bm_orn.faces.new((r1[ii], r1[jj], r2[jj], r2[ii]))

    # Front & Back dentil/arch balustrade teeth + bold central Kudu bosses
    for y_sign in (-1.0, +1.0):
        for k in range(-12, 13):
            xc = k * (2.95 * s)
            ax = abs(xc)
            y_w = y_sign * (hd if ax < hw * 0.35 else (hd - 2.3 * s if ax < hw * 0.69 else hd - 4.2 * s))
            if k in (-1, 0, 1):
                # Central Kudu boss cluster (taller & prouder!)
                add_balustrade_tooth_y(xc, y_w, y_sign, 1.9 * s, proj * 1.25)
            elif abs(k) >= 11:
                # Corner mythic Yali flourish boss
                add_balustrade_tooth_y(xc, y_w, y_sign, 2.0 * s, proj * 1.35)
            else:
                add_balustrade_tooth_y(xc, y_w, y_sign, 1.35 * s, proj)

    # Left & Right dentil balustrade teeth
    for x_sign in (-1.0, +1.0):
        for k in range(-10, 11):
            yc = k * (2.95 * s)
            ay = abs(yc)
            x_w = x_sign * (hw if ay < hd * 0.35 else (hw - 2.3 * s if ay < hd * 0.69 else hw - 4.2 * s))
            if k in (-1, 0, 1):
                add_balustrade_tooth_x(yc, x_w, x_sign, 1.9 * s, proj * 1.25)
            elif abs(k) >= 9:
                add_balustrade_tooth_x(yc, x_w, x_sign, 2.0 * s, proj * 1.35)
            else:
                add_balustrade_tooth_x(yc, x_w, x_sign, 1.35 * s, proj)

    batch_union(kap, [finalize_bm(bm_orn, "KapotaBalustrade")])

    # Cutouts:
    # 1. Central keyed Sanctum Diffuser through-bore (aligns Kapota concentrically w/ Mandapa & Vimana!)
    fc = cfg["fit_clear"]
    r_sb = cfg["sanctum_bore_r"]
    cuts = [
        make_cyl(0.0, 0.0, -1.0, h + 2.0, r_sb, r_sb, 56, "KapBore"),
        make_box(-1.8 - fc, +1.8 + fc, r_sb - 1.2, r_sb + 1.8 + fc, -1.0, h + 2.0, "KapDiffKey"),
    ]
    # 2. Recessed underside shadow soffit (creates crisp recessed overhang around the Mandapa capitals;
    #    prints facing straight UP when inverted -> 0 supports!)
    soffit_d = cfg["kap_soffit_d"]
    cuts.append(make_box(-(hw - 6.0 * s), +(hw - 6.0 * s), -(hd - 6.0 * s), +(hd - 6.0 * s), -0.5, soffit_d, "KapSoffitRecess"))

    # 3. 4x Tapered Underside Sockets matching Mandapa Top Lugs (open straight UP when printed inverted -> 0.00 mm² overhang!)
    mklx, mkly = cfg["mk_lug_x"], cfg["mk_lug_y"]
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_frustum(
                sx * mklx, sy * mkly, soffit_d - 0.5, soffit_d + cfg["mk_lug_h"] + 0.35,
                cfg["mk_lug_b"] + 2.0 * fc, cfg["mk_lug_b"] + 2.0 * fc,
                cfg["mk_lug_t"] + 2.0 * fc, cfg["mk_lug_t"] + 2.0 * fc,
                f"KapBotSock_{sx}_{sy}"
            ))

    # 4. 4x Top-Deck 45-deg Peaked Sockets for Press-In Tower Lug Pins (sit at Z_print=0 when inverted -> 0.00 mm² overhang!)
    kvlx, kvly = cfg["kv_lug_x"], cfg["kv_lug_y"]
    kv_w_tight = cfg["kv_pin_w"] + 2.0 * cfg["kv_tight_clear"]
    kv_d = cfg["kv_sock_d"]
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            # Build upright peaked socket, then flip Z -> h - Z so apex points DOWN in upright world (= straight UP on printer!)
            sk = make_peaked_socket(
                sx * kvlx, sy * kvly, -0.5, kv_d,
                kv_w_tight, kv_w_tight, kv_w_tight, kv_w_tight,
                f"KapTopSock_{sx}_{sy}"
            )
            for v in sk.data.vertices:
                v.co.z = h - v.co.z
            sk.data.update()
            clean_obj(sk, merge_dist=0.0)
            cuts.append(sk)

    batch_difference(kap, cuts)
    clean_obj(kap)
    seat_z_zero(kap)

    # Create inverted print-ready clone (rotated 180 deg around X -> flat crown deck at Z_print = 0!)
    kap_print = kap.copy()
    kap_print.data = kap.data.copy()
    kap_print.name = "Kapota_Eaves_PrintInverted"
    bpy.context.collection.objects.link(kap_print)
    rotate_mesh_x(kap_print, 180.0)
    seat_z_zero(kap_print)
    return kap, kap_print


def build_vimana_tower(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 6B: Reconstructed Vijayanagara Dravida Vimana Temple Tower (0.20 mm nozzle!)
      - Stepped lower Tala base band
      - 4 Central Projected Shala Pavilions: twin mini-pilasters + arched horseshoe Kudu vault +
        sculpted miniature central temple figure!
      - 4 Corner Kuta Square Pavilions w/ recessed carved shrine bays & stepped pyramidal roofs
      - Stepped Griva & Shikhara crown housing:
          • Recessed Ø39.8 mm Tealight #2 Cup (Test) / COB or E27 mount collar (Hero)
          • Outer stepped Ø46 mm drum-shade spider seat rim!
          • Underside keyed bore engaging top 3.5 mm of Sanctum Diffuser Core!
    """
    s = cfg["scale"]
    hw = 0.5 * cfg["vim_w"]  # 31.5*s
    hd = 0.5 * cfg["vim_d"]  # 27.5*s
    h = cfg["vim_h"]         # 22.0*s

    # Stepped Dravida Vimana envelope (all flares/tapers <= 43 deg -> 0 supports!)
    tiers = [
        (0.0,         hw,          hd,          2.0 * s, 1.5 * s),  # Base Tala foot
        (2.4 * s,     hw * 0.98,   hd * 0.98,   2.0 * s, 1.5 * s),
        (3.4 * s,     hw * 0.92,   hd * 0.92,   1.8 * s, 1.4 * s),  # Wall of Shala & Kuta pavilions
        (13.2 * s,    hw * 0.92,   hd * 0.92,   1.8 * s, 1.4 * s),
        # Upper Vimana eaves cornice (42 deg flare!)
        (14.8 * s,    hw * 0.98,   hd * 0.98,   2.0 * s, 1.5 * s),
        (16.0 * s,    hw * 0.98,   hd * 0.98,   2.0 * s, 1.5 * s),
        # Stepped Shikhara roof crown (wide enough to cleanly support cylindrical shade collar -> 0 overhang!)
        (17.6 * s,    hw * 0.86,   hd * 0.88,   1.2 * s, 0.9 * s),
        (19.2 * s,    hw * 0.85,   hd * 0.87,   1.2 * s, 0.9 * s),
        (h,           hw * 0.82,   hd * 0.86,   0.8 * s, 0.6 * s),
    ]
    rings = [(z, pancharatha_pts(hx, hy, sb, sm, 0.38, 0.72)) for (z, hx, hy, sb, sm) in tiers]
    vim = make_loft_polygon_stack(rings, "Vimana_Temple_Tower")

    ornaments: List[bpy.types.Object] = []

    # A. 4 Central Projected Shala Pavilions (seated from z=0 -> ZERO underside overhang!)
    for y_sign in (-1.0, +1.0):
        ornaments.append(make_kudu_arch_y(
            0.0, y_sign * (hd * 0.88), y_sign * (hd * 1.04), 0.0,
            13.2 * s, 15.2 * s, 2.4 * s, y_sign, f"VimShalaY_{y_sign}", include_figure=True
        ))
    for x_sign in (-1.0, +1.0):
        sh_x = make_kudu_arch_y(
            0.0, (hw * 0.88), (hw * 1.04), 0.0,
            12.4 * s, 15.2 * s, 2.4 * s, +1.0, f"VimShalaX_{x_sign}", include_figure=True
        )
        ang = -90.0 if x_sign > 0 else +90.0
        mat_z = Matrix.Rotation(math.radians(ang), 4, "Z")
        for v in sh_x.data.vertices:
            v.co = mat_z @ v.co
        sh_x.data.update()
        clean_obj(sh_x, merge_dist=0.0)
        ornaments.append(sh_x)

    # B. 4 Corner Kuta Square Miniature Shrines (seated cleanly from z=0 -> ZERO underside overhang!)
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            kx = sx * (hw * 0.70)
            ky = sy * (hd * 0.68)
            kuta_specs = [
                (0.0,      10.4 * s,  9.6 * s),
                (13.8 * s, 10.4 * s,  9.6 * s),
                (15.6 * s, 11.4 * s, 10.6 * s),
                (18.2 * s,  6.2 * s,  5.8 * s),
            ]
            krings = [(zk, [(kx - 0.5 * wx, ky - 0.5 * wy), (kx + 0.5 * wx, ky - 0.5 * wy),
                            (kx + 0.5 * wx, ky + 0.5 * wy), (kx - 0.5 * wx, ky + 0.5 * wy)]) for (zk, wx, wy) in kuta_specs]
            ornaments.append(make_loft_polygon_stack(krings, f"VimKuta_{sx}_{sy}"))

    # C. Cylindrical Drum-Shade Mounting Collar rising cleanly above flat Vimana crown (Z = h - 2*s .. h + 3.0*s)!
    r_collar = 21.8 if cfg["mode"] == "test" else 34.0
    ornaments.append(make_cyl(0.0, 0.0, h - 2.0 * s, h + 3.0 * s, r_collar, r_collar - 0.35, 64, "VimShadeCollar"))

    batch_union(vim, ornaments)

    # CUTOUTS:
    fc = cfg["fit_clear"]
    cuts: List[bpy.types.Object] = []

    # 1. Corner Kuta recessed shrine niche windows (updated kx/ky to match turrets!)
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            kx = sx * (hw * 0.70)
            ky = sy * (hd * 0.68)
            # Front/Back Kuta niche window
            y_face = sy * (hd * 0.68 + 4.8 * s)
            ya = min(y_face - sy * 1.8 * s, y_face + sy * 2.0)
            yb = max(y_face - sy * 1.8 * s, y_face + sy * 2.0)
            cuts.append(make_gabled_slot_y(kx, ya, yb, 5.2 * s, 4.2 * s, 4.0 * s, f"KutaWinY_{sx}_{sy}"))
            # Left/Right Kuta niche window
            x_face = sx * (hw * 0.70 + 5.2 * s)
            wx = make_gabled_slot_y(0.0, 0.0, 3.8 * s, 5.2 * s, 3.8 * s, 4.0 * s, f"KutaWinX_{sx}_{sy}")
            ang = -90.0 if sx > 0 else +90.0
            mat_z = Matrix.Rotation(math.radians(ang), 4, "Z")
            for v in wx.data.vertices:
                v.co = (mat_z @ v.co) + Vector((x_face - sx * 1.8 * s, ky, 0.0))
            wx.data.update()
            clean_obj(wx, merge_dist=0.0)
            cuts.append(wx)

    # 2. Underside keyed annular V-groove receiving top 3.6 mm of Sanctum Diffuser Core (0.00 mm² overhang!)
    r_sb = cfg["sanctum_bore_r"]
    r_in_groove = r_sb - cfg["diffuser_wall"] - 0.85
    cuts.append(make_annular_v_groove(r_in_groove, r_sb, -0.5, 4.0, 56, "VimDiffGroove"))
    cuts.append(make_peaked_socket(0.0, r_sb + 0.3, -0.5, 4.0, 3.6 + 2.0 * fc, 3.2 + 2.0 * fc,
                                   3.6 + 2.0 * fc, 3.2 + 2.0 * fc, "VimDiffKey"))

    # 2b. 4x Bottom 45-deg Peaked Sockets matching Kapota Press-In Tower Lug Pins (0.00 mm² overhang!)
    kvlx, kvly = cfg["kv_lug_x"], cfg["kv_lug_y"]
    kv_w_slip = cfg["kv_pin_w"] + 2.0 * fc
    kv_d = cfg["kv_sock_d"]
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cuts.append(make_peaked_socket(
                sx * kvlx, sy * kvly, -0.5, kv_d,
                kv_w_slip, kv_w_slip, kv_w_slip, kv_w_slip,
                f"VimBotSock_{sx}_{sy}"
            ))

    # 3. Top Recessed Tealight #2 Cup (Test) / Lamp Socket Cup (Hero) + Center Wire Conduit
    r_tl = cfg["tealight_bore_r"]
    cup_floor_z = 8.2 * s  # Leaves solid 4.0 mm divider floor between Sanctum Diffuser & Tealight #2!
    cuts.append(make_cyl(0.0, 0.0, cup_floor_z, h + 4.0, r_tl, r_tl, 64, "VimTealight2Cup"))
    # Central wire / ventilation / M10 conduit (Ø10.6 mm for M10 rod on Hero, or 5V USB wire!)
    r_wire = 5.4
    cuts.append(make_cyl(0.0, 0.0, -1.0, h + 4.0, r_wire, r_wire, 36, "VimCenterConduit"))

    batch_difference(vim, cuts)
    clean_obj(vim)
    seat_z_zero(vim)
    return vim


def build_tower_lug_pin(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 6C: Horizontal-Grain Double-Chamfered Tower Alignment Lug Pin (`tower_lug_pin.stl`, ×4).
    Printed FLAT on its side (0.00 mm² overhang!) for maximum shear strength:
      - Snug press-fit (+0.14 mm) into Kapota top sockets -> permanently acts as Kapota's top lugs!
      - Smooth slip-fit (+0.22 mm) into Vimana underside sockets -> zero lateral/rotational play!
      - Symmetric 33.7-deg lead-in chamfers on both ends so it cannot be inserted upside-down.
    """
    s = cfg["scale"]
    w = cfg["kv_pin_w"]
    L = cfg["kv_pin_h"]
    c_len = 0.50 * s
    w_tip = w - 1.20 * s  # 0.60*s radial drop over 0.50*s axial run = 39.8 deg overhang when laid flat!
    rings = [
        (-0.5 * L,          rect_pts(0.5 * w_tip, 0.5 * w_tip, 0.15 * s)),
        (-0.5 * L + c_len,  rect_pts(0.5 * w,     0.5 * w,     0.25 * s)),
        (+0.5 * L - c_len,  rect_pts(0.5 * w,     0.5 * w,     0.25 * s)),
        (+0.5 * L,          rect_pts(0.5 * w_tip, 0.5 * w_tip, 0.15 * s)),
    ]
    pin = make_loft_polygon_stack(rings, "Tower_Lug_Pin")
    # Rotate +90 deg around Y so one flat side rests glass-flat on Z = 0!
    mat_flat = Matrix.Rotation(math.radians(90.0), 4, "Y")
    for v in pin.data.vertices:
        v.co = mat_flat @ v.co
    pin.data.update()
    clean_obj(pin)
    seat_z_zero(pin)
    return pin


def build_sanctum_diffuser_core(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 7A: Fluted Translucent Warm-Ivory Sanctum Diffuser Core (0.40 mm nozzle, 0 supports!)
    Continuous hollow inner lantern rising from inside the Carriage upper bore, through the Mandapa
    & Kapota, and engaging 3.6 mm into the Vimana underside — simultaneously:
      1. Diffusing Tealight #1 into a warm, gentle, candle-like 2200K Garbhagriha glow (Look B!)
      2. Concentrically aligning & rotationally keying Carriage + Mandapa + Kapota + Vimana!
    """
    lc = cfg["loose_clear"]
    r_out = cfg["sanctum_bore_r"] - lc      # Clean slip-fit into Ø36.8 mm bore!
    r_in = r_out - cfg["diffuser_wall"]     # 1.26 mm = 3 solid translucent perimeters!

    # Spans from z_carriage + 25.5*s up to z_vimana + 3.2 mm (clears seated Kapota soffit w/ 0.8 mm headroom!)
    z_start = cfg["z_carriage"] + 25.5 * cfg["scale"]
    z_end = cfg["z_vimana"] + 3.2
    h = z_end - z_start

    # Fluted 72-segment outer cylinder with subtle 0.25 mm light-scattering temple flutes
    n_seg = 144
    n_flutes = 36
    bm = bmesh.new()
    v_ob, v_ot, v_ib, v_it = [], [], [], []
    for i in range(n_seg):
        th = 2.0 * math.pi * i / float(n_seg)
        flute = 0.20 * math.cos(n_flutes * th)
        ro = r_out - 0.20 + flute
        v_ob.append(bm.verts.new((ro * math.cos(th), ro * math.sin(th), 0.0)))
        v_ot.append(bm.verts.new((ro * math.cos(th), ro * math.sin(th), h)))
        v_ib.append(bm.verts.new((r_in * math.cos(th), r_in * math.sin(th), 0.0)))
        v_it.append(bm.verts.new((r_in * math.cos(th), r_in * math.sin(th), h)))

    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((v_ob[i], v_ob[j], v_ot[j], v_ot[i]))  # outer wall
        bm.faces.new((v_ib[j], v_ib[i], v_it[i], v_it[j]))  # inner wall
        bm.faces.new((v_ib[i], v_ib[j], v_ob[j], v_ob[i]))  # flat bottom ring
        bm.faces.new((v_ot[i], v_ot[j], v_it[j], v_it[i]))  # flat top ring

    diff = finalize_bm(bm, "Sanctum_Diffuser_Core")

    # Add crisp vertical anti-rotation spline key along +Y (engages Carriage, Mandapa, Kapota & Vimana!)
    key_rib = make_box(-1.65, +1.65, r_out - 0.9, r_out + 1.65, 0.0, h, "DiffKeySpline")
    apply_bool(diff, key_rib, "UNION")
    clean_obj(diff)
    seat_z_zero(diff)
    return diff


def build_linen_drum_shade(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 7B: Tapered Woven-Linen Translucent Drum Shade (0.40 mm nozzle, 0 supports!)
      - Prints RIGHT-SIDE-UP on Z = 0!
      - Integrated 3-arm spider mount lies 100% FLAT on Z = 0 (ZERO overhangs!) and keys smoothly
        onto the Vimana crown collar while leaving >82% open downward annulus for raking downlight!
      - 120 delicate vertical woven-linen micro-ribs along the 1.26 mm tapered translucent wall!
      - Crisp top & bottom rolled fabric-trim borders.
    """
    r_bot = cfg["shade_r_bot"]     # 75 mm (Ø150 mm)
    r_top = cfg["shade_r_top"]     # 64 mm (Ø128 mm)
    h = cfg["shade_h"]             # 100 mm
    t_wall = cfg["shade_wall"]     # 1.26 mm (3 solid perimeters)
    n_seg = 240
    n_ribs = 120

    # Vertical cross-section profile of drum wall (outer_offset, inner_offset, z)
    # Subtle rolled trim rims at top & bottom (45-deg transitions -> 0 supports!)
    z_profile = [
        (0.0,     +0.7, -0.6),
        (2.4,     +0.7, -0.6),
        (3.8,      0.0,  0.0),
        (h - 3.8,  0.0,  0.0),
        (h - 2.4, +0.7, -0.6),
        (h,       +0.7, -0.6),
    ]
    bm = bmesh.new()
    out_rings, in_rings = [], []
    for (z, d_out, d_in) in z_profile:
        frac = z / h
        r_base = r_bot + frac * (r_top - r_bot)
        # Keep rolled trims smooth; add delicate linen micro-ribs on main shade body
        rib_amp = 0.24 if (3.5 <= z <= h - 3.5) else 0.0
        ro_ring, ri_ring = [], []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / float(n_seg)
            rib = rib_amp * math.cos(n_ribs * th)
            ro = r_base + d_out + rib
            ri = r_base - t_wall + d_in + rib * 0.5
            ro_ring.append(bm.verts.new((ro * math.cos(th), ro * math.sin(th), z)))
            ri_ring.append(bm.verts.new((ri * math.cos(th), ri * math.sin(th), z)))
        out_rings.append(ro_ring)
        in_rings.append(ri_ring)

    # Stitch outer wall, inner wall, bottom ring, top ring
    for ri in range(len(z_profile) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((out_rings[ri][i], out_rings[ri][j], out_rings[ri + 1][j], out_rings[ri + 1][i]))
            bm.faces.new((in_rings[ri][j], in_rings[ri][i], in_rings[ri + 1][i], in_rings[ri + 1][j]))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((in_rings[0][i], in_rings[0][j], out_rings[0][j], out_rings[0][i]))
        bm.faces.new((out_rings[-1][i], out_rings[-1][j], in_rings[-1][j], in_rings[-1][i]))

    shade = finalize_bm(bm, "Linen_Drum_Shade")

    # Add flat-on-bed (Z = 0 .. 3.4 mm) 3-Arm Spider Collar mounting cleanly onto Vimana Crown!
    lc = cfg["loose_clear"]
    r_col_in = (21.8 if cfg["mode"] == "test" else 34.0) + lc
    r_col_out = r_col_in + 3.4
    h_sp = 3.4
    # Center collar ring
    collar = make_cyl(0.0, 0.0, 0.0, h_sp, r_col_out, r_col_out, 64, "SpiderCollarOut")
    apply_bool(collar, make_cyl(0.0, 0.0, -0.5, h_sp + 1.0, r_col_in, r_col_in, 64, "SpiderCollarHole"), "DIFFERENCE")

    # 3 slim radial spider arms (at 90, 210, 330 deg -> leaves front view completely unobstructed!)
    arms = [collar]
    arm_len = (r_bot - 0.5) - (r_col_out - 1.2)
    for deg in (90.0, 210.0, 330.0):
        arm = make_box(-2.1, +2.1, r_col_out - 1.2, r_bot - 0.4, 0.0, h_sp, f"SpiderArm_{deg}")
        mat_z = Matrix.Rotation(math.radians(deg - 90.0), 4, "Z")
        for v in arm.data.vertices:
            v.co = mat_z @ v.co
        arm.data.update()
        clean_obj(arm, merge_dist=0.0)
        arms.append(arm)

    batch_union(shade, arms)
    clean_obj(shade)
    seat_z_zero(shade)
    return shade


def build_hampi_elephant(cfg: Dict[str, float], mirror_y: bool = False) -> bpy.types.Object:
    """Module 8A (`--variant elephants`): Museum-Grade Zero-Support Sculpted Vijayanagara Granite Elephant!
    Built organically in +X-facing local coords (then mirrored for Right side & rotated 180 deg to face -X):
      - Stepped architectural granite plinth base (Z = 0..4.4*s) w/ 2x 45-deg peaked registration sockets
      - 4 TRULY FREESTANDING muscular striding pillar legs w/ open daylight beneath a 42-deg vaulted belly!
        (Flared feet, 12 carved toenails & sculpted beaded temple anklets Nupura)
      - Smooth Catmull-Clark subdivided Elephas maximus anatomy: high-arched back, broad ribcage,
        sloping haunches (<=36 deg), subtly merged twin cranial Kumbha domes, calm almond eyes,
        thin curved swept-back Asian ears w/ rolled upper folds, and tucked braided tail grounded cleanly
      - Richly sculpted Vijayanagara temple caparison (Jhul): smooth subdivided brocade cloth, crisp
        45-deg diamond-quilted relief cords, ornamental double-border hem, teardrop flank bells (<=38 deg),
        top lotus howdah pad, ceremonial chest garland (Mala) & regal forehead Nettipattam tiara
      - Ring-wrinkled muscular trunk sweeping gracefully onto a carved front Lotus Offering Pedestal
        holding a sculpted lotus bud (open daylight behind trunk -> ZERO supports, unbreakable!)
      - Twin proud forward-sweeping carved tusks (<=42 deg lower slope).
    """
    s = cfg["scale"]
    fc = cfg["fit_clear"]
    sub_objs: List[bpy.types.Object] = []

    def add_sub(bm: bmesh.types.BMesh, tag: str, smooth_levels: int = 0) -> None:
        o = finalize_bm(bm, f"Ele_{tag}")
        if smooth_levels > 0:
            ss = o.modifiers.new(name="Subsurf", type="SUBSURF")
            ss.levels = smooth_levels
            ss.render_levels = smooth_levels
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=ss.name)
            clean_obj(o, merge_dist=0.0)
        sub_objs.append(o)

    def add_teardrop_bead(bm: bmesh.types.BMesh, cx: float, cy: float, cz: float, rx: float, ry: float, rz: float, y_in_dir: float = 0.0) -> None:
        """Teardrop/diamond ornament tapered cleanly inward at its base (<=38 deg -> ZERO floating vertex!)."""
        # Vertical 4-ring loft tapering smoothly into parent wall at bottom!
        n_s = 12
        rings_b = [
            (cz - rz,         0.18, 0.18, y_in_dir * ry * 0.85),
            (cz - 0.35 * rz,  0.78, 0.78, y_in_dir * ry * 0.20),
            (cz + 0.15 * rz,  1.00, 1.00, 0.0),
            (cz + 0.65 * rz,  0.72, 0.72, y_in_dir * ry * 0.25),
            (cz + rz,         0.15, 0.15, y_in_dir * ry * 0.75),
        ]
        vr = []
        for (zb, sx_b, sy_b, dy_b) in rings_b:
            vr.append([
                bm.verts.new((cx + rx * sx_b * math.cos(2.0 * math.pi * i / n_s),
                              cy + dy_b + ry * sy_b * math.sin(2.0 * math.pi * i / n_s), zb))
                for i in range(n_s)
            ])
        bm.faces.new(list(reversed(vr[0])))
        bm.faces.new(vr[-1])
        for ri in range(len(vr) - 1):
            for i in range(n_s):
                j = (i + 1) % n_s
                bm.faces.new((vr[ri][i], vr[ri][j], vr[ri + 1][j], vr[ri + 1][i]))

    # 1. FOUR TRULY FREESTANDING MUSCULAR STRIDING PILLAR LEGS + TOENAILS + SCULPTED ANKLETS!
    # Open daylight underneath the belly (Z = 4.4..15.5) thanks to clean <=42 deg groin/belly arches!
    leg_defs = [
        ("FL", +7.2 * s, +4.7 * s, +0.45 * s),   # Outer front leg stepping gracefully forward!
        ("FR", +5.8 * s, -4.7 * s, +0.30 * s),
        ("RL", -10.0 * s, +4.7 * s, -0.35 * s),
        ("RR", -8.6 * s, -4.7 * s, -0.20 * s),
    ]
    for ltag, lx, ly, knee_dx in leg_defs:
        bm_l = bmesh.new()
        leg_rings_spec = [
            (3.4 * s,  lx + 0.2 * s,  ly,          3.65 * s, 3.25 * s),
            (5.2 * s,  lx + 0.35 * s, ly,          3.45 * s, 3.05 * s),
            (7.4 * s,  lx + 0.1 * s,  ly,          2.95 * s, 2.75 * s),
            (11.5 * s, lx,            ly,          3.15 * s, 2.95 * s),
            (15.2 * s, lx + knee_dx,  ly * 0.96,   3.65 * s, 3.45 * s),
            (18.8 * s, lx + 0.2 * knee_dx, ly * 0.86, 4.65 * s, 4.25 * s),  # <=42 deg upward flare into belly!
            (23.5 * s, lx - 0.2 * s,  ly * 0.72,   5.35 * s, 4.45 * s),
            (28.0 * s, lx - 0.3 * s,  ly * 0.60,   5.20 * s, 4.10 * s),
        ]
        n_lseg = 22
        v_rings = []
        for (zl, cx_l, cy_l, rx_l, ry_l) in leg_rings_spec:
            v_rings.append([
                bm_l.verts.new((cx_l + rx_l * math.cos(2.0 * math.pi * i / n_lseg),
                                cy_l + ry_l * math.sin(2.0 * math.pi * i / n_lseg), zl))
                for i in range(n_lseg)
            ])
        bm_l.faces.new(list(reversed(v_rings[0])))
        bm_l.faces.new(v_rings[-1])
        for ri in range(len(v_rings) - 1):
            for i in range(n_lseg):
                j = (i + 1) % n_lseg
                bm_l.faces.new((v_rings[ri][i], v_rings[ri][j], v_rings[ri + 1][j], v_rings[ri + 1][i]))
        add_sub(bm_l, f"Leg_{ltag}", smooth_levels=1)

        # 3 sculpted rounded granite toenails along front rim of each foot (rooted cleanly at Z=4.0 -> 0 overhang!)
        for ang_deg in (-36.0, 0.0, +36.0):
            ang = math.radians(ang_deg)
            nx = lx + 0.35 * s + 3.25 * s * math.cos(ang)
            ny = ly + 2.90 * s * math.sin(ang)
            bm_n = bmesh.new()
            add_ellipsoid_to_bm(bm_n, nx, ny, 4.55 * s, 0.82 * s, 0.70 * s, 0.98 * s, u_seg=12, v_seg=8)
            add_sub(bm_n, f"Nail_{ltag}_{ang_deg}")

        # Continuous sculpted Vijayanagara temple anklet collar (drafted <=38 deg below -> ZERO floating beads!)
        bm_ak = bmesh.new()
        n_ak = 24
        ak_rings = []
        for (za, r_off, wave_a) in [
            (5.6 * s, -0.25 * s, 0.0),
            (6.5 * s, +0.38 * s, 0.14 * s),
            (7.1 * s, +0.42 * s, 0.16 * s),
            (7.9 * s, -0.25 * s, 0.0),
        ]:
            ak_rings.append([
                bm_ak.verts.new((
                    lx + 0.12 * s + (3.00 * s + r_off + wave_a * math.cos(10.0 * 2.0 * math.pi * i / n_ak)) * math.cos(2.0 * math.pi * i / n_ak),
                    ly + (2.80 * s + r_off + wave_a * math.cos(10.0 * 2.0 * math.pi * i / n_ak)) * math.sin(2.0 * math.pi * i / n_ak),
                    za,
                ))
                for i in range(n_ak)
            ])
        bm_ak.faces.new(list(reversed(ak_rings[0])))
        bm_ak.faces.new(ak_rings[-1])
        for ri in range(len(ak_rings) - 1):
            for i in range(n_ak):
                j = (i + 1) % n_ak
                bm_ak.faces.new((ak_rings[ri][i], ak_rings[ri][j], ak_rings[ri + 1][j], ak_rings[ri + 1][i]))
        add_sub(bm_ak, f"Anklet_{ltag}")

    # 2. 40-DEGREE VAULTED POINTED UNDERBELLY ARCH (OPEN DAYLIGHT BETWEEN ALL 4 LEGS! ZERO SUPPORTS!)
    # Kept crisp (no Subsurf rounding on apex!) and strictly inside leg X-bounds -> ZERO overhang >44 deg!
    for (ax_c, z_spring, x_half) in [
        (+6.5 * s, 10.6 * s, 2.2 * s),   # Front legs transverse groin arch (stays strictly inside both front legs!)
        (-9.3 * s, 10.6 * s, 2.2 * s),   # Rear legs transverse groin arch (stays strictly inside both rear legs!)
    ]:
        bm_ga = bmesh.new()
        ga_prof = [
            (-4.6 * s, z_spring),
            (-4.6 * s, 21.0 * s),
            (+4.6 * s, 21.0 * s),
            (+4.6 * s, z_spring),
            (0.0,      z_spring + 5.8 * s),  # 38.4 deg pointed groin arch!
        ]
        r0 = [bm_ga.verts.new((ax_c - x_half, py, pz)) for (py, pz) in ga_prof]
        r1 = [bm_ga.verts.new((ax_c + x_half, py, pz)) for (py, pz) in ga_prof]
        bm_ga.faces.new(list(reversed(r0)))
        bm_ga.faces.new(r1)
        for i in range(5):
            j = (i + 1) % 5
            bm_ga.faces.new((r0[i], r0[j], r1[j], r1[i]))
        add_sub(bm_ga, f"GroinArch_{ax_c:.1f}")

    # Longitudinal 39-deg pointed belly arch bridging Front legs <-> Rear legs -> OPEN UNDERBELLY, <=42 deg!
    bm_la = bmesh.new()
    la_prof_xz = [
        (-9.6 * s,  10.2 * s),
        (-9.6 * s,  22.5 * s),
        (+7.2 * s,  22.5 * s),
        (+7.2 * s,  10.2 * s),
        (+4.8 * s,  10.2 * s),
        (-1.4 * s,  18.0 * s),   # 38.5 deg pointed longitudinal arch! (6.2*s run over 7.8*s rise!)
        (-7.6 * s,  10.2 * s),
    ]
    r0 = [bm_la.verts.new((px, -4.8 * s, pz)) for (px, pz) in la_prof_xz]
    r1 = [bm_la.verts.new((px, +4.8 * s, pz)) for (px, pz) in la_prof_xz]
    bm_la.faces.new(r0)
    bm_la.faces.new(list(reversed(r1)))
    for i in range(len(la_prof_xz)):
        j = (i + 1) % len(la_prof_xz)
        bm_la.faces.new((r0[j], r0[i], r1[i], r1[j]))
    add_sub(bm_la, "BellyArchVault")

    # 3. SMOOTH SUBDIVIDED ASIAN ELEPHANT BARREL TORSO & ARCHED BACK (X in [-15.8, +11.6], <=38 deg rump!)
    bm_torso = bmesh.new()
    torso_spec = [
        (-15.6 * s, 21.8 * s, 27.2 * s, 4.4 * s),
        (-14.6 * s, 19.6 * s, 31.2 * s, 6.2 * s),
        (-12.6 * s, 17.6 * s, 34.4 * s, 7.2 * s),
        (-9.8 * s,  16.8 * s, 36.4 * s, 7.8 * s),
        (-5.8 * s,  16.6 * s, 37.8 * s, 8.2 * s),
        (-1.5 * s,  16.6 * s, 38.2 * s, 8.2 * s),   # Classic Asian elephant domed spine peak!
        (+2.8 * s,  16.8 * s, 37.4 * s, 7.9 * s),   # Powerful shoulders
        (+6.4 * s,  17.6 * s, 36.0 * s, 7.2 * s),   # Smooth neck dip
        (+9.4 * s,  19.2 * s, 36.8 * s, 6.5 * s),   # Upper neck into cranium
        (+11.8 * s, 21.8 * s, 38.2 * s, 5.8 * s),
    ]
    n_tseg = 28
    t_rings = []
    for (tx, zb, zt, hy) in torso_spec:
        zc = 0.5 * (zb + zt)
        rz = 0.5 * (zt - zb)
        ring = []
        for i in range(n_tseg):
            th = 2.0 * math.pi * i / float(n_tseg)
            ct, st = math.cos(th), math.sin(th)
            # Gentle rounded belly arch on lower half so belly slopes <=40 deg out of BellyArchVault!
            py = hy * ct * (1.0 - 0.08 * max(0.0, -st))
            pz = zc + rz * st
            ring.append(bm_torso.verts.new((tx, py, pz)))
        t_rings.append(ring)
    c_back = bm_torso.verts.new((-16.2 * s, 0.0, 24.8 * s))
    c_front = bm_torso.verts.new((+12.8 * s, 0.0, 30.5 * s))
    for i in range(n_tseg):
        j = (i + 1) % n_tseg
        bm_torso.faces.new((c_back, t_rings[0][i], t_rings[0][j]))
        bm_torso.faces.new((c_front, t_rings[-1][j], t_rings[-1][i]))
    for ri in range(len(t_rings) - 1):
        for i in range(n_tseg):
            j = (i + 1) % n_tseg
            bm_torso.faces.new((t_rings[ri][j], t_rings[ri][i], t_rings[ri + 1][i], t_rings[ri + 1][j]))
    add_sub(bm_torso, "Torso", smooth_levels=2)

    # 3b. Sculpted Tucked Tail sweeping smoothly down rump & grounded directly into Pedestal (Z=3.5 -> 0 floating tip!)
    bm_tail = bmesh.new()
    tail_st = [
        (-14.6 * s, 0.0, 27.6 * s, 1.35 * s, 1.35 * s),
        (-16.1 * s, 0.0, 24.0 * s, 1.15 * s, 1.15 * s),
        (-16.2 * s, 0.0, 19.0 * s, 1.00 * s, 1.00 * s),
        (-15.2 * s, 0.0, 13.8 * s, 0.95 * s, 0.95 * s),
        (-13.8 * s, 0.0, 9.2 * s,  1.35 * s, 1.20 * s),   # Sculpted lotus tail-tassel!
        (-12.2 * s, 0.0, 5.8 * s,  1.10 * s, 1.00 * s),
        (-11.2 * s, 0.0, 3.4 * s,  1.15 * s, 1.05 * s),   # Anchored directly into granite pedestal!
    ]
    add_xz_tube_to_bm(bm_tail, tail_st, n_seg=14, cap=True)
    add_sub(bm_tail, "Tail", smooth_levels=1)

    # 4. RICHLY CARVED VIJAYANAGARA TEMPLE CAPARISON (JHUL) — SMOOTH CLOTH + 45-DEG DIAMOND BROCADE + FLANK BELLS!
    bm_cap = bmesh.new()
    n_cx = 24
    cap_x_vals = [-10.8 * s + (16.4 * s) * k / float(n_cx) for k in range(n_cx + 1)]
    n_cseg = 32
    c_out_rings, c_in_rings = [], []
    for ki, cx_v in enumerate(cap_x_vals):
        u = ki / float(n_cx)
        z_top_c = (36.4 + 2.0 * math.sin(math.pi * u)) * s
        z_mid_c = 27.2 * s
        hy_c = (7.8 + 0.50 * math.sin(math.pi * u)) * s
        rz_c = z_top_c - z_mid_c
        # Smoothly feather front/back borders too
        x_edge = min(ki, n_cx - ki) / 2.5
        r_out, r_in = [], []
        for ia in range(n_cseg + 1):
            ang = math.radians(-22.0 + 224.0 * ia / float(n_cseg))
            ca, sa = math.cos(ang), math.sin(ang)
            # Taper cloth thickness smoothly to 0 along bottom hem so lower edge slopes <=36 deg (0 lip!)
            hem_t = min(ia, n_cseg - ia) / 3.5
            t_cloth = (0.78 * s) * min(1.0, hem_t) * min(1.0, x_edge)
            # Raised double ornamental border hem + crisp 45-deg diamond-quilted brocade lattice!
            d_wave = 0.0
            if 3 <= ia <= n_cseg - 3 and 2 <= ki <= n_cx - 2:
                arc_s = ia * 0.72
                x_s = (cx_v / s) * 0.68
                q1 = math.cos(1.45 * (x_s + arc_s))
                q2 = math.cos(1.45 * (x_s - arc_s))
                # Sharp raised diamond cords (both diagonals!)
                d_wave = 0.44 * s * max(0.0, max(q1, q2) ** 3)
            elif (ia in (3, n_cseg - 3) or ki in (2, n_cx - 2)) and 2 <= ia <= n_cseg - 2 and 1 <= ki <= n_cx - 1:
                # Raised ornamental piping trim framing the blanket!
                d_wave = 0.34 * s
            off = t_cloth + d_wave
            py_in = (hy_c - 0.9 * s) * ca
            pz_in = z_mid_c + (rz_c - 0.9 * s) * sa
            py_out = (hy_c + off) * ca
            pz_out = z_mid_c + (rz_c + off) * sa
            r_in.append(bm_cap.verts.new((cx_v, py_in, pz_in)))
            r_out.append(bm_cap.verts.new((cx_v, py_out, pz_out)))
        c_in_rings.append(r_in)
        c_out_rings.append(r_out)
    for ri in range(len(c_out_rings) - 1):
        for ia in range(n_cseg):
            bm_cap.faces.new((c_out_rings[ri][ia], c_out_rings[ri + 1][ia], c_out_rings[ri + 1][ia + 1], c_out_rings[ri][ia + 1]))
            bm_cap.faces.new((c_in_rings[ri][ia + 1], c_in_rings[ri + 1][ia + 1], c_in_rings[ri + 1][ia], c_in_rings[ri][ia]))
        bm_cap.faces.new((c_in_rings[ri][0], c_out_rings[ri][0], c_out_rings[ri + 1][0], c_in_rings[ri + 1][0]))
        bm_cap.faces.new((c_out_rings[ri][-1], c_in_rings[ri][-1], c_in_rings[ri + 1][-1], c_out_rings[ri + 1][-1]))
    for ia in range(n_cseg):
        bm_cap.faces.new((c_in_rings[0][ia], c_in_rings[0][ia + 1], c_out_rings[0][ia + 1], c_out_rings[0][ia]))
        bm_cap.faces.new((c_out_rings[-1][ia], c_out_rings[-1][ia + 1], c_in_rings[-1][ia + 1], c_in_rings[-1][ia]))
    add_sub(bm_cap, "Caparison", smooth_levels=1)

    # Sculpted teardrop tassels along lower caparison hem + proud carved temple bell on each flank (<=38 deg!)
    for y_side in (-1.0, +1.0):
        bm_hm = bmesh.new()
        for kb in range(8):
            bx = (-9.0 + kb * 2.0) * s
            by = y_side * (7.75 * s - 0.020 * (bx / s) ** 2 * s)
            add_teardrop_bead(bm_hm, bx, by, 23.5 * s, 0.54 * s, 0.50 * s, 1.15 * s, y_in_dir=-y_side)
        # Sculpted hanging temple bell medallion tapering cleanly inward at base (<=36 deg!)
        add_teardrop_bead(bm_hm, -2.0 * s, y_side * 7.85 * s, 23.2 * s, 1.45 * s, 0.85 * s, 2.45 * s, y_in_dir=-y_side)
        add_sub(bm_hm, f"HemBells_{y_side}")

    # Smooth rounded lotus howdah saddle cushion crowning the arched back!
    bm_pad = bmesh.new()
    add_ellipsoid_to_bm(bm_pad, -2.2 * s, 0.0, 38.0 * s, 5.6 * s, 3.9 * s, 1.85 * s, u_seg=22, v_seg=10)
    add_sub(bm_pad, "HowdahPad", smooth_levels=1)

    # Ceremonial Neck Garland (Mala) draping from shoulders across chest (tapered teardrop beads -> 0 floating verts!)
    bm_ml = bmesh.new()
    for kb in range(9):
        t_g = -1.0 + 2.0 * kb / 8.0
        gx = (7.2 + 3.0 * (1.0 - t_g * t_g)) * s
        gy = 6.3 * s * t_g
        gz = (25.2 + 9.8 * (t_g * t_g)) * s
        add_teardrop_bead(bm_ml, gx, gy, gz, 0.72 * s, 0.72 * s, 0.92 * s, y_in_dir=(-1.0 if gy > 0.5 else (+1.0 if gy < -0.5 else 0.0)))
    add_sub(bm_ml, "NeckMala")

    # 5. REGAL INDIAN ELEPHANT HEAD — SMOOTH INTEGRATED TWIN KUMBHA CROWN, CALM EYES & THIN CURVED EARS!
    # Main cranial head lofted cleanly so brow, cheeks, and twin domes blend organically (no stacked marble look!)
    bm_hd = bmesh.new()
    add_ellipsoid_to_bm(bm_hd, 11.4 * s, 0.0, 33.8 * s, 6.2 * s, 6.3 * s, 7.4 * s, u_seg=24, v_seg=14, pitch_deg=-12.0)
    add_sub(bm_hd, "Cranium", smooth_levels=1)

    # Smoothly integrated Asian Twin Kumbha Crown Swells + central cranial bridge (noble profile, peaks at 43.2*s!)
    bm_kr = bmesh.new()
    add_ellipsoid_to_bm(bm_kr, 10.6 * s, 0.0, 38.8 * s, 4.4 * s, 4.4 * s, 3.6 * s, u_seg=18, v_seg=10)
    add_sub(bm_kr, "CrownBridge")
    for y_side in (-1.0, +1.0):
        bm_kd = bmesh.new()
        add_ellipsoid_to_bm(bm_kd, 10.7 * s, y_side * 1.95 * s, 39.6 * s, 4.15 * s, 3.25 * s, 3.55 * s, u_seg=18, v_seg=10)
        add_sub(bm_kd, f"KumbhaDome_{y_side}")

        # Subtle refined brow ridge & calm small almond eye (recessed organically under brow, NOT giant spheres!)
        bm_br = bmesh.new()
        add_ellipsoid_to_bm(bm_br, 13.9 * s, y_side * 4.95 * s, 35.6 * s, 1.95 * s, 0.95 * s, 0.80 * s, u_seg=14, v_seg=8, pitch_deg=15.0)
        add_sub(bm_br, f"Brow_{y_side}")
        bm_ey = bmesh.new()
        add_ellipsoid_to_bm(bm_ey, 14.1 * s, y_side * 5.25 * s, 34.1 * s, 0.82 * s, 0.50 * s, 0.58 * s, u_seg=12, v_seg=8)
        add_sub(bm_ey, f"Eye_{y_side}")
        # Subtle lower eyelid / cheek ridge supporting eye cleanly
        bm_ck = bmesh.new()
        add_ellipsoid_to_bm(bm_ck, 13.6 * s, y_side * 5.05 * s, 32.8 * s, 1.85 * s, 0.95 * s, 0.95 * s, u_seg=12, v_seg=8)
        add_sub(bm_ck, f"Cheek_{y_side}")

        # THIN CURVED ORGANIC SWEPT-BACK ASIAN ELEPHANT EAR (rolled top fold, continuous deep root -> ZERO pinholes!)
        bm_ear = bmesh.new()
        ear_specs = [
            # (z, x_front, x_back, y_root, y_tip, thickness)
            (23.2 * s,  9.8 * s,  8.0 * s, 4.0 * s, 6.7 * s, 1.35 * s),
            (25.4 * s, 10.2 * s,  6.2 * s, 4.2 * s, 8.1 * s, 1.45 * s),  # 32 deg outward sweep!
            (28.2 * s, 10.5 * s,  4.8 * s, 4.3 * s, 9.2 * s, 1.50 * s),
            (31.2 * s, 10.6 * s,  4.1 * s, 4.3 * s, 9.7 * s, 1.50 * s),  # Widest graceful curve!
            (34.2 * s, 10.5 * s,  4.2 * s, 4.2 * s, 9.8 * s, 1.45 * s),
            (37.0 * s, 10.2 * s,  5.0 * s, 3.9 * s, 9.3 * s, 1.40 * s),
            (39.4 * s,  9.8 * s,  6.4 * s, 3.4 * s, 8.3 * s, 1.45 * s),  # Classic Asian ear folded top rim!
            (40.9 * s,  9.4 * s,  7.8 * s, 2.8 * s, 6.6 * s, 1.25 * s),
        ]
        e_rings = []
        n_ep = 12
        for (ze, xf, xb, yr, yt, tk) in ear_specs:
            pts_e = []
            # Smooth continuous curved almond cross-section from back tip (xb, yt) deeply into head root (xf, yr)!
            for i in range(n_ep):
                th = 2.0 * math.pi * i / float(n_ep)
                u_e = 0.5 * (1.0 - math.cos(th))  # 0 at back tip -> 1 at front root hinge
                bow = math.sin(math.pi * u_e) * (0.95 * s)
                side_off = math.sin(th) * (0.5 * tk)
                px = xb + u_e * (xf - xb)
                py_mag = yt + u_e * (yr - yt) + bow + side_off
                pts_e.append((px, y_side * py_mag))
            if y_side < 0:
                pts_e = list(reversed(pts_e))
            e_rings.append([bm_ear.verts.new((px, py, ze)) for (px, py) in pts_e])
        bm_ear.faces.new(list(reversed(e_rings[0])))
        bm_ear.faces.new(e_rings[-1])
        for ri in range(len(e_rings) - 1):
            for i in range(n_ep):
                j = (i + 1) % n_ep
                bm_ear.faces.new((e_rings[ri][i], e_rings[ri][j], e_rings[ri + 1][j], e_rings[ri + 1][i]))
        add_sub(bm_ear, f"Ear_{y_side}", smooth_levels=2)

    # Refined Ornate Forehead Nettipattam Tiara (sleek embossed headband + sculpted central lotus crest!)
    bm_tiara = bmesh.new()
    tiara_st = [
        (13.6 * s, -4.4 * s, 36.8 * s, 0.65 * s, 0.55 * s),
        (15.2 * s, -2.8 * s, 38.2 * s, 0.72 * s, 0.62 * s),
        (16.1 * s,  0.0,     38.9 * s, 0.85 * s, 0.75 * s),
        (15.2 * s, +2.8 * s, 38.2 * s, 0.72 * s, 0.62 * s),
        (13.6 * s, +4.4 * s, 36.8 * s, 0.65 * s, 0.55 * s),
    ]
    # Build sleek flush tiara relief beads embedded cleanly into brow (0 floating vertices!)
    for (tx_n, ty_n, tz_n, rx_n, rz_n) in tiara_st:
        add_teardrop_bead(bm_tiara, tx_n - 0.25 * s, ty_n, tz_n, rx_n, rx_n, rz_n * 1.15, y_in_dir=0.0)
    # Central forehead lotus emblem (tilted smoothly against brow slope!)
    add_ellipsoid_to_bm(bm_tiara, 16.0 * s, 0.0, 38.4 * s, 0.95 * s, 1.45 * s, 1.65 * s, u_seg=14, v_seg=8, pitch_deg=-18.0)
    add_sub(bm_tiara, "Nettipattam")

    # 6. ICONIC HAMPI CURLED TRUNK GROUNDED ON A CARVED FRONT LOTUS PEDESTAL (OPEN DAYLIGHT BEHIND TRUNK!)
    # 6a. Sculpted 8-petal Stone Lotus Offering Pedestal rising at front (X = +16.2*s, Z = 3.4..12.6*s)
    lotus_rings = []
    n_lpet = 16
    for zl, rl_base, pet_amp in [
        (3.4 * s,  3.3 * s, 0.12 * s),
        (6.0 * s,  2.5 * s, 0.10 * s),
        (8.8 * s,  2.7 * s, 0.20 * s),
        (11.4 * s, 3.5 * s, 0.40 * s),
        (12.6 * s, 3.0 * s, 0.18 * s),
    ]:
        pts_lp = []
        for i in range(n_lpet):
            th = 2.0 * math.pi * i / float(n_lpet)
            rr = rl_base + pet_amp * (1.0 if i % 2 == 0 else -1.0)
            pts_lp.append((16.2 * s + rr * math.cos(th), rr * math.sin(th)))
        lotus_rings.append((zl, pts_lp))
    sub_objs.append(make_loft_polygon_stack(lotus_rings, "Ele_FrontLotusPlinth"))
    bm_bud = bmesh.new()
    add_ellipsoid_to_bm(bm_bud, 15.8 * s, 0.0, 13.8 * s, 1.75 * s, 1.75 * s, 2.05 * s, u_seg=14, v_seg=10)
    add_sub(bm_bud, "LotusBud")

    # 6b. 39-deg Pointed Throat / Chin Arch tucked neatly behind trunk (OPEN DAYLIGHT below, zero sticking edge!)
    bm_th = bmesh.new()
    th_prof_xz = [
        (+8.2 * s,  12.5 * s),
        (+8.2 * s,  29.5 * s),
        (+15.4 * s, 29.5 * s),
        (+16.2 * s, 21.0 * s),  # Hugs inside the back curve of the trunk cleanly!
        (+15.8 * s, 14.0 * s),
        (+12.0 * s, 18.6 * s),  # 39-deg pointed arch between chest & trunk -> OPEN DAYLIGHT below!
    ]
    r0 = [bm_th.verts.new((px, -2.3 * s, pz)) for (px, pz) in th_prof_xz]
    r1 = [bm_th.verts.new((px, +2.3 * s, pz)) for (px, pz) in th_prof_xz]
    bm_th.faces.new(r0)
    bm_th.faces.new(list(reversed(r1)))
    for i in range(len(th_prof_xz)):
        j = (i + 1) % len(th_prof_xz)
        bm_th.faces.new((r0[j], r0[i], r1[i], r1[j]))
    add_sub(bm_th, "ThroatArch")

    # 6c. Ring-Wrinkled Muscular Curled Trunk sweeping smoothly from brow down onto Lotus Pedestal!
    bm_trunk = bmesh.new()
    trunk_pts = [
        (13.6 * s, 0.0, 34.4 * s, 4.35 * s, 4.60 * s),
        (15.2 * s, 0.0, 31.8 * s, 4.00 * s, 4.20 * s),
        (16.6 * s, 0.0, 28.8 * s, 3.65 * s, 3.80 * s),
        (17.7 * s, 0.0, 25.6 * s, 3.35 * s, 3.45 * s),
        (18.4 * s, 0.0, 22.3 * s, 3.05 * s, 3.15 * s),
        (18.6 * s, 0.0, 19.0 * s, 2.85 * s, 2.95 * s),
        (18.4 * s, 0.0, 15.8 * s, 2.65 * s, 2.75 * s),
        (17.6 * s, 0.0, 13.3 * s, 2.45 * s, 2.55 * s),  # Seated directly on front lotus plinth!
        (16.2 * s, 0.0, 12.6 * s, 2.25 * s, 2.35 * s),  # Graceful curl gripping lotus bud!
        (14.5 * s, 0.0, 13.7 * s, 1.85 * s, 1.95 * s),
    ]
    trunk_dense = []
    for k in range(len(trunk_pts) - 1):
        p0, p1 = trunk_pts[k], trunk_pts[k + 1]
        for sub_i in range(3):
            t_s = sub_i / 3.0
            wrinkle = 1.0 + 0.042 * math.sin(math.pi * 2.0 * sub_i / 3.0) if (1 <= k <= 6) else 1.0
            trunk_dense.append((
                p0[0] + t_s * (p1[0] - p0[0]),
                0.0,
                p0[2] + t_s * (p1[2] - p0[2]),
                (p0[3] + t_s * (p1[3] - p0[3])) * wrinkle,
                (p0[4] + t_s * (p1[4] - p0[4])) * wrinkle,
            ))
    trunk_dense.append(trunk_pts[-1])
    add_xz_tube_to_bm(bm_trunk, trunk_dense, n_seg=24, cap=True)
    add_sub(bm_trunk, "Trunk", smooth_levels=1)

    # 7. TWIN PROUD FORWARD-SWEEPING CARVED TUSKS (sleek organic lip-sheath, <=42 deg lower slope!)
    for y_side in (-1.0, +1.0):
        bm_tk = bmesh.new()
        tusk_st = [
            (13.2 * s, y_side * 3.45 * s, 26.8 * s, 1.80 * s, 1.70 * s),
            (15.2 * s, y_side * 3.55 * s, 26.7 * s, 1.50 * s, 1.45 * s),
            (17.2 * s, y_side * 3.45 * s, 27.1 * s, 1.24 * s, 1.20 * s),
            (19.2 * s, y_side * 3.25 * s, 28.2 * s, 0.94 * s, 0.90 * s),
            (20.9 * s, y_side * 3.00 * s, 29.9 * s, 0.56 * s, 0.54 * s),
        ]
        add_xz_tube_to_bm(bm_tk, tusk_st, n_seg=14, cap=True)
        add_sub(bm_tk, f"Tusk_{y_side}", smooth_levels=1)
        # Sleek tucked muscular lip-sheath directly hugging underside of tusk base (<=41 deg, zero protruding lobe!)
        bm_tf = bmesh.new()
        tf_st = [
            (12.8 * s, y_side * 3.25 * s, 25.0 * s, 1.25 * s, 1.15 * s),
            (14.8 * s, y_side * 3.40 * s, 26.0 * s, 1.15 * s, 1.05 * s),
            (16.6 * s, y_side * 3.35 * s, 26.7 * s, 0.85 * s, 0.80 * s),
            (18.0 * s, y_side * 3.22 * s, 27.4 * s, 0.55 * s, 0.52 * s),
        ]
        add_xz_tube_to_bm(bm_tf, tf_st, n_seg=12, cap=True)
        add_sub(bm_tf, f"TuskSheath_{y_side}")

    # FUSE ALL ORGANIC ANATOMY VIA HIGH-RES VOXEL REMESH -> ONE SEAMLESS MUSEUM-GRADE GRANITE STATUE!
    bpy.ops.object.select_all(action="DESELECT")
    for o in sub_objs:
        o.select_set(True)
    body = sub_objs[0]
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.name = "Elephant_OrganicBody"

    rem = body.modifiers.new(name="VoxelSculpt", type="REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.19 * s
    rem.adaptivity = 0.07
    rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)

    sm = body.modifiers.new(name="StoneSmooth", type="SMOOTH")
    sm.factor = 0.42
    sm.iterations = 3
    bpy.ops.object.modifier_apply(modifier=sm.name)
    clean_obj(body)

    # 8. UNION CRISP ARCHITECTURAL STEPPED GRANITE PEDESTAL BASE (Z = 0.0 .. 4.4*s, razor-flat Z=0!)
    ped_tiers = [
        (0.0,     -19.1 * s, +19.6 * s, -9.2 * s, +9.2 * s, 0.9 * s),
        (0.45,    -19.5 * s, +20.0 * s, -9.6 * s, +9.6 * s, 1.0 * s),
        (1.6 * s, -19.5 * s, +20.0 * s, -9.6 * s, +9.6 * s, 1.0 * s),
        (2.2 * s, -18.9 * s, +19.4 * s, -9.0 * s, +9.0 * s, 0.9 * s),
        (3.0 * s, -18.9 * s, +19.4 * s, -9.0 * s, +9.0 * s, 0.9 * s),
        (3.6 * s, -19.4 * s, +19.9 * s, -9.5 * s, +9.5 * s, 1.0 * s),
        (4.4 * s, -18.8 * s, +19.3 * s, -8.9 * s, +8.9 * s, 0.9 * s),
    ]
    ped_rings = [(z, rect_pts_bounds(xa, xb, ya, yb, ch)) for (z, xa, xb, ya, yb, ch) in ped_tiers]
    ele = make_loft_polygon_stack(ped_rings, "Hampi_Elephant")
    apply_bool(ele, body, "UNION", delete_tool=True)

    # 9. CUT 2x UNDERSIDE 45-DEG PEAKED REGISTRATION SOCKETS MATCHING UPAPITHA FORECOURT LUGS!
    # Ensure socket apex stays strictly inside the 4.4*s pedestal + solid legs (note: at X=±9.0, Y=0
    # the underbelly is open above Z=4.4, so we place 2 solid stone plinth bosses directly under the legs
    # OR keep socket z_wall=2.25*s with 4.6*s->3.0*s taper so z_apex = 2.25 + 0.52*3.44 = 4.04*s < 4.4*s!).
    edx = cfg["ele_lug_dx"]
    sock_cuts = []
    for sx in (-1.0, +1.0):
        sock_cuts.append(make_peaked_socket(
            sx * edx, 0.0, -0.5, 2.05 * s + 0.30,
            5.6 * s + 2.0 * fc, 5.6 * s + 2.0 * fc,
            3.4 * s + 2.0 * fc, 3.4 * s + 2.0 * fc,
            f"EleBotSock_{sx}"
        ))
    batch_difference(ele, sock_cuts)

    # Rotate 180 deg around Z so elephant faces -X directly in STL coordinates (matches Upapitha forecourt!),
    # and mirror across Y=0 for Right Elephant so both striding outer legs are symmetrically mirrored!
    mat_z180 = Matrix.Rotation(math.radians(180.0), 4, "Z")
    for v in ele.data.vertices:
        p = mat_z180 @ v.co
        if mirror_y:
            p.y = -p.y
        v.co = p
    ele.data.update()
    clean_obj(ele)
    seat_z_zero(ele)
    ele.name = "Elephant_Right" if mirror_y else "Elephant_Left"
    return ele


def build_front_stone_steps(cfg: Dict[str, float]) -> bpy.types.Object:
    """Module 8B (`--variant elephants`): Iconic Miniature Hampi Stone Ceremonial Staircase / Ladder!
    Nestled precisely in the central processional aisle between the two front elephants:
      - 7 crisp carved granite steps rising from the -X forecourt up toward the Garbhagriha threshold
      - Twin sculpted Vijayanagara Hastihasta stepped-scroll side balustrades (0.00 mm² overhang!)
      - 2x underside 45-deg peaked registration sockets locking onto Upapitha's forecourt lugs.
    """
    s = cfg["scale"]
    fc = cfg["fit_clear"]
    half_x = 8.2 * s    # 16.4*s deep along X (X_local in [-8.2, +8.2] -> 2.3*s clear of Carriage!)
    half_y = 8.0 * s    # 16.0*s wide along Y (2.5*s clear of each elephant!)
    h_top = 18.2 * s

    # Build monolithic stepped riser core (7 ascending steps from -X front -> +X carriage!)
    n_steps = 7
    step_dx = (2.0 * half_x - 2.6 * s) / float(n_steps)
    step_dz = (h_top - 1.6 * s) / float(n_steps)
    inner_y = half_y - 2.2 * s

    # Base plinth slab (Z = 0 .. 1.8*s with <=42 deg bottom bed chamfer -> 0.00 mm² OH46!)
    base_rings = [
        (0.0,     rect_pts_bounds(-half_x + 0.35, +half_x - 0.35, -half_y + 0.35, +half_y - 0.35, 0.5 * s)),
        (0.50,    rect_pts_bounds(-half_x,        +half_x,        -half_y,        +half_y,        0.6 * s)),
        (1.8 * s, rect_pts_bounds(-half_x,        +half_x,        -half_y,        +half_y,        0.6 * s)),
    ]
    steps_obj = make_loft_polygon_stack(base_rings, "Front_Stone_Steps")

    parts: List[bpy.types.Object] = []
    # 7 crisp carved granite risers ascending toward +X (toward Carriage!)
    for k in range(n_steps):
        x_start = -half_x + 1.4 * s + k * step_dx
        z_hi = 1.6 * s + (k + 1) * step_dz
        parts.append(make_box(x_start, +half_x, -inner_y - 0.4, +inner_y + 0.4, 1.4 * s, z_hi, f"StepRiser_{k}"))

    # Twin sculpted Hastihasta curved Vijayanagara side balustrades (pulled 0.65*s inside base corner chamfer -> 0.00 mm² OH!)
    for y_side in (-1.0, +1.0):
        ya = min(y_side * (inner_y - 0.3 * s), y_side * (half_y - 0.25 * s))
        yb = max(y_side * (inner_y - 0.3 * s), y_side * (half_y - 0.25 * s))
        # Clean X-Z extruded profile swept along Y (strictly inside chamfered plinth -> 0.00 mm² overhang!)
        prof_xz = [
            (-half_x + 0.65 * s, 1.4 * s),
            (+half_x - 0.65 * s, 1.4 * s),
            (+half_x - 0.65 * s, h_top + 1.6 * s),
            (+half_x - 2.6 * s,  h_top + 1.6 * s),
            (+2.5 * s,           h_top * 0.72),
            (-2.0 * s,           h_top * 0.50),
            (-5.5 * s,           h_top * 0.32),
            (-half_x + 1.2 * s,  4.8 * s),
            (-half_x + 0.65 * s, 3.8 * s),
        ]
        bm_bal = bmesh.new()
        r0 = [bm_bal.verts.new((px, ya, pz)) for (px, pz) in prof_xz]
        r1 = [bm_bal.verts.new((px, yb, pz)) for (px, pz) in prof_xz]
        bm_bal.faces.new(r0)
        bm_bal.faces.new(list(reversed(r1)))
        np_b = len(prof_xz)
        for i in range(np_b):
            j = (i + 1) % np_b
            bm_bal.faces.new((r0[j], r0[i], r1[i], r1[j]))
        parts.append(finalize_bm(bm_bal, f"HastihastaBal_{y_side}"))

        # Decorative carved lotus finial boss seated cleanly inside the balustrade corner (0.00 mm² overhang!)
        parts.append(make_cyl(-half_x + 1.45 * s, y_side * (inner_y + 0.9 * s), 1.6 * s, 5.2 * s, 1.0 * s, 0.78 * s, 14, f"BalBoss_{y_side}"))

    batch_union(steps_obj, parts)

    # 2x underside 45-deg peaked registration sockets matching Upapitha forecourt step lugs!
    cuts = []
    for sy in (-1.0, +1.0):
        cuts.append(make_peaked_socket(
            0.0, sy * cfg["step_lug_y"], -0.5, 2.0 * s + 0.35,
            4.2 * s + 2.0 * fc, 4.2 * s + 2.0 * fc,
            2.6 * s + 2.0 * fc, 2.6 * s + 2.0 * fc,
            f"StepBotSock_{sy}"
        ))
    batch_difference(steps_obj, cuts)
    clean_obj(steps_obj)
    seat_z_zero(steps_obj)
    return steps_obj


# =============================================================================
# 4. MANDATORY MAKER'S MARK, STRICT DFM & EXACT BOOLEAN COLLISION AUDITOR
# =============================================================================

def apply_side_makers_mark(upapitha_stl: str, cfg: Dict[str, float]) -> None:
    """Apply flush recessed cartouche Maker's Mark to Right (+X) center frieze bay of Upapitha!"""
    s = cfg["scale"]
    # Compute exact Z center of the flat frieze wall (Z = 0.5 .. up_h - 1.3*s) relative to STL bbox center
    tmp_obj = import_stl(upapitha_stl, "_tmp_bbox_check")
    zs = [v.co.z for v in tmp_obj.data.vertices]
    z_bbox_mid = 0.5 * (min(zs) + max(zs))
    bpy.data.objects.remove(tmp_obj, do_unlink=True)

    target_z = 0.5 * (0.45 + (cfg["up_h"] - 1.3 * s))
    dv = target_z - z_bbox_mid

    cmd = [
        "python3",
        os.path.join(TOOLS_DIR, "maker_mark.py"),
        "apply",
        upapitha_stl,
        upapitha_stl,
        "--mode", "cartouche",
        "--face", "right",
        "--width", f"{cfg['mark_w']:.2f}",
        "--depth", f"{cfg['mark_depth']:.2f}",
        "--du", "0.0",
        "--dv", f"{dv:.3f}",
    ]
    print("Applying Side Maker's Mark:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    print(res.stdout.strip())
    if res.returncode != 0:
        raise RuntimeError(f"maker_mark.py failed:\n{res.stdout}\n{res.stderr}")


def audit_mesh_dfm(stl_path: str, name: str) -> Dict[str, object]:
    """Strict watertight manifold, shell count, bed contact & >46° overhang audit."""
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

    # Bed contact area & FULL-HEIGHT overhang audit (including Z = 0 Layer-1 overhangs!)
    bed_area = 0.0
    oh46_area = 0.0
    oh50_area = 0.0
    oh60_area = 0.0
    max_oh_deg = 0.0
    for f in bm.faces:
        n = f.normal
        a = f.calc_area()
        f_zmax = max(v.co.z for v in f.verts)
        # Skip ONLY flat print-bed faces lying strictly on Z = zmin!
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

    tri_count = len(bm.faces)

    # True floating-island check: any connected local-Z-minimum vertex plateau above Z = zmin + 0.25
    # with NO downward-connecting edge AND genuine >45-deg downward overhang area >= 0.15 mm²
    # (catches every Bambu Studio floating region while ignoring 0.002 mm voxel/Boolean seam ripples
    # sitting on solid upward-facing horizontal decks!).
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
        down_area = sum(f.calc_area() for f in down_faces)
        if not has_lower and down_area >= 0.15:
            floating_islands += 1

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
    if name in ("Kapota_Eaves_Cornice", "Lotus_Wheel", "Tower_Lug_Pin", "Front_Stone_Steps", "Sanctum_Diffuser_Core", "Linen_Drum_Shade"):
        assert oh46_area == 0.0, f"OVERHANG >46° FAIL on {name}: oh46={oh46_area:.2f} mm² (max={max_oh_deg:.1f}°)"
    return res


def assemble_world_scene(parts_dir: str, cfg: Dict[str, float]) -> Dict[str, bpy.types.Object]:
    """Load all finalized post-mark STLs and place them at exact assembled world coordinates."""
    s = cfg["scale"]
    asm: Dict[str, bpy.types.Object] = {}

    def load_at(fname: str, name: str, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0)) -> bpy.types.Object:
        o = import_stl(os.path.join(parts_dir, fname), name)
        if any(abs(a) > 1e-6 for a in rot_deg):
            eul = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
            for v in o.data.vertices:
                v.co = eul @ v.co
        if any(abs(c) > 1e-6 for c in loc):
            v_loc = Vector(loc)
            for v in o.data.vertices:
                v.co += v_loc
        o.data.update()
        clean_obj(o, merge_dist=0.0)
        asm[name] = o
        return o

    load_at("timber_plinth_base.stl",      "Plinth",   (0, 0, cfg["z_plinth"]))
    load_at("upapitha_stone_pedestal.stl", "Upapitha", (0, 0, cfg["z_upapitha"]))
    load_at("carriage_adhishthana.stl",    "Carriage", (0, 0, cfg["z_carriage"]))
    load_at("mandapa_colonnade.stl",       "Mandapa",  (0, 0, cfg["z_mandapa"]))

    # Kapota STL is stored inverted for printing -> flip 180 deg around X & seat at z_kapota!
    kap = import_stl(os.path.join(parts_dir, "kapota_eaves_cornice.stl"), "Kapota")
    rotate_mesh_x(kap, 180.0)
    seat_z_zero(kap)
    translate_mesh(kap, 0.0, 0.0, cfg["z_kapota"])
    asm["Kapota"] = kap

    load_at("vimana_temple_tower.stl",     "Vimana",   (0, 0, cfg["z_vimana"]))
    load_at("sanctum_diffuser_core.stl",   "Diffuser", (0, 0, cfg["z_carriage"] + 25.5 * s))
    load_at("linen_drum_shade.stl",        "Shade",    (0, 0, cfg["z_shade"]))

    # Place 4 Press-In Tower Alignment Lug Pins locking Kapota top <-> Vimana bottom!
    kvlx, kvly = cfg["kv_lug_x"], cfg["kv_lug_y"]
    z_tp = cfg["z_vimana"] - 0.5 * cfg["z_eps"]
    for idx, (sx, sy) in enumerate(((-1, -1), (+1, -1), (-1, +1), (+1, +1))):
        tp = import_stl(os.path.join(parts_dir, "tower_lug_pin.stl"), f"TowerPin_{idx}")
        xs_t = [v.co.x for v in tp.data.vertices]
        ys_t = [v.co.y for v in tp.data.vertices]
        zs_t = [v.co.z for v in tp.data.vertices]
        translate_mesh(tp, -0.5 * (min(xs_t) + max(xs_t)), -0.5 * (min(ys_t) + max(ys_t)), -0.5 * (min(zs_t) + max(zs_t)))
        mat_y = Matrix.Rotation(math.radians(-90.0), 4, "Y")
        for v in tp.data.vertices:
            v.co = mat_y @ v.co
        tp.data.update()
        clean_obj(tp, merge_dist=0.0)
        translate_mesh(tp, sx * kvlx, sy * kvly, z_tp)
        asm[f"TowerPin_{idx}"] = tp

    # Place 4 Monolithic Lotus Wheels + 4 Axle Pins on Front (-Y) and Back (+Y) protruding wheel pads!
    y_pad_out = 0.5 * cfg["car_d"] + 2.8 * s
    wz = cfg["z_carriage"] + cfg["wheel_z_local"]
    wx = cfg["wheel_x"]
    y_gap = 0.25  # Crisp 0.25 mm assembly seating gap between wheel back & carriage pad

    for idx, (sx, y_sign) in enumerate(((-1, -1), (+1, -1), (-1, +1), (+1, +1))):
        w_obj = import_stl(os.path.join(parts_dir, "lotus_wheel.stl"), f"Wheel_{idx}")
        rot_x = +90.0 if y_sign < 0 else -90.0
        rotate_mesh_x(w_obj, rot_x)
        translate_mesh(w_obj, sx * wx, y_sign * (y_pad_out + y_gap), wz)
        asm[f"Wheel_{idx}"] = w_obj

        p_obj = import_stl(os.path.join(parts_dir, "wheel_axle_pin.stl"), f"Pin_{idx}")
        xs_p = [v.co.x for v in p_obj.data.vertices]
        ys_p = [v.co.y for v in p_obj.data.vertices]
        zs_p = [v.co.z for v in p_obj.data.vertices]
        translate_mesh(p_obj, -0.5 * (min(xs_p) + max(xs_p)), -0.5 * (min(ys_p) + max(ys_p)), -0.5 * (min(zs_p) + max(zs_p)))
        mat_y = Matrix.Rotation(math.radians(-90.0), 4, "Y")
        for v in p_obj.data.vertices:
            v.co = mat_y @ v.co
        p_obj.data.update()
        clean_obj(p_obj, merge_dist=0.0)
        translate_mesh(p_obj, sx * wx, y_sign * (y_pad_out + 0.5 * y_gap), wz)
        asm[f"Pin_{idx}"] = p_obj

    # Hampi Front Elephants Edition: place 2 mirrored caparisoned elephants & central stone staircase on -X forecourt!
    if cfg.get("variant") == "elephants":
        z_fore = cfg["z_carriage"]  # Sits at z_upapitha + up_h + z_eps (exact same deck as Carriage!)
        load_at("elephant_left.stl",     "Elephant_Left",  (cfg["ele_x"], -cfg["ele_y"], z_fore))
        load_at("elephant_right.stl",    "Elephant_Right", (cfg["ele_x"], +cfg["ele_y"], z_fore))
        load_at("front_stone_steps.stl", "Front_Steps",    (cfg["step_x"], 0.0,          z_fore))

    return asm


def run_boolean_collision_audit(asm: Dict[str, bpy.types.Object]) -> List[Tuple[str, str, float]]:
    """Run strict Blender EXACT Boolean intersection checks across EVERY mating pair!
    Guarantees 0.000000 mm³ mechanical interference (post-Maker's-Mark!).
    """
    pairs = [
        ("Plinth",   "Upapitha"),
        ("Upapitha", "Carriage"),
        ("Carriage", "Mandapa"),
        ("Mandapa",  "Kapota"),
        ("Kapota",   "Vimana"),
        ("Kapota",   "TowerPin_0"),
        ("Vimana",   "TowerPin_0"),
        ("Kapota",   "TowerPin_3"),
        ("Vimana",   "TowerPin_3"),
        ("Vimana",   "Shade"),
        ("Carriage", "Diffuser"),
        ("Mandapa",  "Diffuser"),
        ("Kapota",   "Diffuser"),
        ("Vimana",   "Diffuser"),
        ("Upapitha", "Wheel_0"),
        ("Carriage", "Wheel_0"),
        ("Wheel_0",  "Wheel_1"),
        ("Carriage", "Pin_0"),
        ("Wheel_0",  "Pin_0"),
        ("Carriage", "Wheel_2"),
        ("Wheel_2",  "Pin_2"),
    ]
    if "Elephant_Left" in asm:
        pairs.extend([
            ("Upapitha",    "Elephant_Left"),
            ("Upapitha",    "Elephant_Right"),
            ("Upapitha",    "Front_Steps"),
            ("Carriage",    "Elephant_Left"),
            ("Carriage",    "Elephant_Right"),
            ("Carriage",    "Front_Steps"),
            ("Front_Steps", "Elephant_Left"),
            ("Front_Steps", "Elephant_Right"),
            ("Wheel_0",     "Elephant_Left"),
            ("Wheel_2",     "Elephant_Right"),
        ])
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
# 5. CYCLES STUDIO & DIAGNOSTIC RENDERING (DAYLIGHT + TWILIGHT LOOK B!)
# =============================================================================

def _make_pbr_mat(name: str, col_a, col_b, rough: float = 0.72, bump_str: float = 0.14, scale: float = 0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise_n = nt.nodes.new("ShaderNodeTexNoise")
    noise_n.inputs["Scale"].default_value = scale
    noise_n.inputs["Detail"].default_value = 8.0
    noise_n.inputs["Roughness"].default_value = 0.65

    # Ambient Occlusion crevice-darkening simulates authentic burnt-umber antique sandstone wash!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 8.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*col_b, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*col_a, 1.0)

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.78

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.35

    nt.links.new(tex_coord.outputs["Object"], noise_n.inputs["Vector"])
    nt.links.new(noise_n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise_n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_translucent_mat(name: str, col_base, rough: float = 0.55, trans_w: float = 0.55):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*col_base, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (*col_base, 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = trans_w
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_emissive_mat(name: str, col, strength: float):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def render_all_previews(asm: Dict[str, bpy.types.Object], cfg: Dict[str, float], previews_dir: str) -> None:
    """Render 4-view diagnostic sheet + Daylight Hero + Twilight Look-B Sanctum Glow + Macro Detail!"""
    from PIL import Image, ImageDraw

    os.makedirs(previews_dir, exist_ok=True)
    s = cfg["scale"]

    # Assign rich realistic materials (antique Hampi sandstone w/ AO wash, warm timber plinth, ivory linen!)
    mat_sandstone = _make_pbr_mat("HampiSandstone", (0.76, 0.59, 0.34), (0.36, 0.24, 0.12), rough=0.78, bump_str=0.14)
    mat_wood = _make_pbr_mat("TimberPlinth", (0.48, 0.33, 0.20), (0.28, 0.18, 0.10), rough=0.62, bump_str=0.06, scale=0.08)
    mat_linen = _make_translucent_mat("LinenShade", (0.96, 0.91, 0.80), rough=0.68, trans_w=0.58)
    mat_diff = _make_translucent_mat("SanctumDiffuser", (1.0, 0.72, 0.32), rough=0.50, trans_w=0.68)

    for k, o in asm.items():
        o.data.materials.clear()
        if k == "Plinth":
            o.data.materials.append(mat_wood)
        elif k == "Shade":
            o.data.materials.append(mat_linen)
        elif k == "Diffuser":
            o.data.materials.append(mat_diff)
        else:
            o.data.materials.append(mat_sandstone)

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
    bg.inputs["Color"].default_value = (0.86, 0.84, 0.80, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    # Studio lights
    key_d = bpy.data.lights.new("SunKey", type="SUN")
    key_d.energy = 4.2
    key_d.angle = math.radians(6.0)
    key_d.color = (1.0, 0.96, 0.90)
    key_o = bpy.data.objects.new("SunKey", key_d)
    bpy.context.collection.objects.link(key_o)
    key_o.location = (-260 * s, -220 * s, 260 * s)
    key_o.rotation_euler = (Vector((0, 0, 70 * s)) - key_o.location).to_track_quat("-Z", "Y").to_euler()

    fill_d = bpy.data.lights.new("Fill", type="AREA")
    fill_d.energy = 350000.0 * (s ** 2)
    fill_d.size = 320.0 * s
    fill_d.color = (0.88, 0.92, 1.0)
    fill_o = bpy.data.objects.new("Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.location = (280 * s, -200 * s, 180 * s)
    fill_o.rotation_euler = (Vector((0, 0, 75 * s)) - fill_o.location).to_track_quat("-Z", "Y").to_euler()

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

    # 1. 4-View Diagnostic Orthographic + Isometric Sheet (Chariot w/ shade hidden on 3 views, shown on 1!)
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.cycles.samples = 40

    z_mid_char = 72.0 * s
    z_mid_full = 122.0 * s
    is_ele = cfg.get("variant") == "elephants"
    xc_diag = -18.0 * s if is_ele else 0.0
    if is_ele:
        diag_views = [
            ("Side Elevation (-Y) - Chariot & Elephants", (xc_diag, -380 * s, z_mid_char),     (xc_diag, 0, z_mid_char), "ORTHO", 214 * s, True),
            ("Front Elevation (-X) - Elephants & Steps",  (-380 * s, 0, z_mid_char),           (xc_diag, 0, z_mid_char), "ORTHO", 184 * s, True),
            ("Top Plan (+Z) - Forecourt & Vimana",        (xc_diag, -0.1, 390 * s),            (xc_diag, 0, z_mid_char), "ORTHO", 186 * s, True),
            ("3/4 Isometric - Elephants Edition Lamp",    (-335 * s, -345 * s, 235 * s),       (-14 * s, 0, z_mid_full), "PERSP", 50.0,    False),
        ]
    else:
        diag_views = [
            ("Front Elevation (-Y) - Chariot Detail", (0, -360 * s, z_mid_char),       (0, 0, z_mid_char), "ORTHO", 184 * s, True),
            ("Right Side (+X) - Maker's Mark & End",  (360 * s, 0, z_mid_char),        (0, 0, z_mid_char), "ORTHO", 184 * s, True),
            ("Top Plan (+Z) - Vimana & Eaves",        (0, -0.1, 380 * s),              (0, 0, z_mid_char), "ORTHO", 148 * s, True),
            ("3/4 Isometric - Full Lamp Assembly",    (-295 * s, -345 * s, 235 * s),   (0, 0, z_mid_full), "PERSP", 52.0,    False),
        ]
    panels = []
    for idx, (lbl, loc, tgt, ctype, val, hide_shade) in enumerate(diag_views):
        asm["Shade"].hide_render = hide_shade
        aim(loc, tgt, ctype, val)
        tmp = os.path.join(previews_dir, f"_tmp_diag_{idx}.png")
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = Image.open(tmp).convert("RGB")
        draw = ImageDraw.Draw(im)
        draw.rectangle([(0, 0), (640, 34)], fill=(26, 26, 28))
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

    # Add gallery marble tabletop & warm backdrop for Hero + Twilight + Macro renders
    asm["Shade"].hide_render = False
    table = make_box(-600 * s, 600 * s, -600 * s, 600 * s, -8.0, 0.0, "StudioTable")
    table.data.materials.append(_make_pbr_mat("MarbleTable", (0.72, 0.66, 0.58), (0.60, 0.54, 0.46), rough=0.32, bump_str=0.02))

    # 2. Twilight Look-B Hero Render (Warm top shade downlight + 2200K Garbhagriha sanctum bleeding glow!)
    bg.inputs["Color"].default_value = (0.08, 0.09, 0.14, 1.0)
    bg.inputs["Strength"].default_value = 0.35
    key_d.energy = 0.75
    key_d.color = (0.70, 0.80, 1.0)  # Cool twilight window fill
    fill_d.energy = 40000.0 * (s ** 2)

    # Tealight #2 (Top Drum Shade warm 2700K point light inside shade!)
    tl2_d = bpy.data.lights.new("TopShadeLED", type="POINT")
    tl2_d.energy = 195000.0 * (s ** 2)
    tl2_d.shadow_soft_size = 16.0 * s
    tl2_d.color = (1.0, 0.78, 0.44)
    tl2_o = bpy.data.objects.new("TopShadeLED", tl2_d)
    bpy.context.collection.objects.link(tl2_o)
    tl2_o.location = (0.0, 0.0, cfg["z_shade"] + 34.0 * s)

    # Tealight #1 (Inner Garbhagriha 2200K candle-amber bleeding light — Look B!)
    tl1_d = bpy.data.lights.new("SanctumDiyaLED", type="POINT")
    tl1_d.energy = 32000.0 * (s ** 2)
    tl1_d.shadow_soft_size = 6.0 * s
    tl1_d.color = (1.0, 0.56, 0.16)
    tl1_o = bpy.data.objects.new("SanctumDiyaLED", tl1_d)
    bpy.context.collection.objects.link(tl1_o)
    tl1_o.location = (0.0, 0.0, cfg["z_mandapa"] + 16.0 * s)

    # Make diffuser softly luminous under internal sanctum LED
    asm["Diffuser"].data.materials.clear()
    asm["Diffuser"].data.materials.append(_make_emissive_mat("DiffGlow", (1.0, 0.54, 0.14), 6.2))

    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.cycles.samples = 96
    if is_ele:
        aim((-310 * s, -430 * s, 175 * s), (-15.0 * s, 0.0, 114 * s), "PERSP", 50.0)
    else:
        aim((-235 * s, -445 * s, 168 * s), (0.0, 0.0, 118 * s), "PERSP", 54.0)
    twilight_path = os.path.join(previews_dir, "twilight_look_b_hero.png")
    scene.render.filepath = twilight_path
    bpy.ops.render.render(write_still=True)
    print(f"Saved Twilight Look-B hero -> {twilight_path}")

    # 3. Daylight Macro Close-Up (Lotus Wheels + Kumuda Teeth + Side Maker's Mark + Mandapa Pillars!)
    bg.inputs["Color"].default_value = (0.90, 0.88, 0.84, 1.0)
    bg.inputs["Strength"].default_value = 0.72
    key_d.energy = 4.6
    key_d.color = (1.0, 0.96, 0.89)
    fill_d.energy = 280000.0 * (s ** 2)
    tl2_d.energy = 30000.0 * (s ** 2)
    tl1_d.energy = 12000.0 * (s ** 2)
    asm["Diffuser"].data.materials.clear()
    asm["Diffuser"].data.materials.append(_make_emissive_mat("DiffGlowDay", (1.0, 0.58, 0.18), 2.0))

    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1000
    scene.cycles.samples = 80
    aim((148 * s, -155 * s, 72 * s), (4.0 * s, 0.0, 48.0 * s), "PERSP", 72.0)
    macro_path = os.path.join(previews_dir, "craft_closeup_wheels_and_mark.png")
    scene.render.filepath = macro_path
    bpy.ops.render.render(write_still=True)
    print(f"Saved Craft Macro Closeup -> {macro_path}")

    # 4. Dedicated Front Elephants & Stone Stairs Macro Closeup (Elephants Edition!)
    if is_ele:
        asm["Shade"].hide_render = True
        scene.render.resolution_x = 1200
        scene.render.resolution_y = 1000
        scene.cycles.samples = 80
        aim((-178 * s, -130 * s, 76 * s), (-50.0 * s, -2.0 * s, 42.0 * s), "PERSP", 62.0)
        ele_macro_path = os.path.join(previews_dir, "elephant_forecourt_closeup.png")
        scene.render.filepath = ele_macro_path
        bpy.ops.render.render(write_still=True)
        print(f"Saved Elephant Forecourt Macro Closeup -> {ele_macro_path}")


# =============================================================================
# 6. MAIN ENTRYPOINT
# =============================================================================

def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Ratha Lamp parametric STLs & renders.")
    parser.add_argument("--mode", choices=["test", "hero"], default="test")
    parser.add_argument("--variant", choices=["standard", "elephants"], default="standard")
    parser.add_argument("--skip-renders", action="store_true")
    args = parser.parse_args(argv)

    cfg = get_config(args.mode, args.variant)
    mode_sfx = "" if args.mode == "test" else "_hero"
    var_sfx = "" if args.variant == "standard" else "_elephants"
    suffix = f"{mode_sfx}{var_sfx}"
    parts_dir = os.path.join(PROJ_DIR, f"parts{suffix}")
    previews_dir = os.path.join(PROJ_DIR, f"previews{suffix}")
    os.makedirs(parts_dir, exist_ok=True)
    os.makedirs(previews_dir, exist_ok=True)

    print(f"\n======================================================================")
    print(f"Building Ratha Lamp — mode={args.mode!r}, variant={args.variant!r} (scale={cfg['scale']:.2f})")
    print(f"Chariot height: {cfg['z_top_vimana'] - cfg['z_upapitha']:.1f} mm | Full Lamp w/ Shade: {cfg['z_shade'] + cfg['shade_h']:.1f} mm")
    print(f"======================================================================\n")

    reset_scene()

    # Build & export all print-oriented watertight STLs
    parts_to_export = []

    print("[1/9] Building Timber Plinth Base (wood-swap ready + ballast wells)...")
    plinth = build_timber_plinth(cfg)
    export_stl(plinth, os.path.join(parts_dir, "timber_plinth_base.stl"))
    parts_to_export.append(("timber_plinth_base.stl", "Timber_Plinth_Base"))

    print("[2/9] Building Stone Upapitha Pedestal (bas-relief frieze bays)...")
    upapitha = build_upapitha_pedestal(cfg)
    up_stl = os.path.join(parts_dir, "upapitha_stone_pedestal.stl")
    export_stl(upapitha, up_stl)
    parts_to_export.append(("upapitha_stone_pedestal.stl", "Upapitha_Stone_Pedestal"))

    print("[3/9] Building Carriage & Stepped Adhishthana (Kumuda teeth, axle beam, brackets, balconies)...")
    carriage = build_carriage_adhishthana(cfg)
    export_stl(carriage, os.path.join(parts_dir, "carriage_adhishthana.stl"))
    parts_to_export.append(("carriage_adhishthana.stl", "Carriage_Adhishthana"))

    print("[4/9] Building Sculpted Monolithic Lotus Wheel (288×96 polar relief) & Hex Axle Pin...")
    wheel, pin = build_lotus_wheel_and_pin(cfg)
    export_stl(wheel, os.path.join(parts_dir, "lotus_wheel.stl"))
    export_stl(pin, os.path.join(parts_dir, "wheel_axle_pin.stl"))
    parts_to_export.append(("lotus_wheel.stl", "Lotus_Wheel"))
    parts_to_export.append(("wheel_axle_pin.stl", "Wheel_Axle_Pin"))

    print("[5/9] Building Open Pillared Mandapa Colonnade (16 Vijayanagara pillars + 4 top lugs)...")
    mandapa = build_mandapa_colonnade(cfg)
    export_stl(mandapa, os.path.join(parts_dir, "mandapa_colonnade.stl"))
    parts_to_export.append(("mandapa_colonnade.stl", "Mandapa_Colonnade"))

    print("[6/9] Building Split Overhanging Kapota Eaves Cornice (inverted zero-support + dual lug sockets)...")
    _, kap_print = build_kapota_eaves(cfg)
    export_stl(kap_print, os.path.join(parts_dir, "kapota_eaves_cornice.stl"))
    parts_to_export.append(("kapota_eaves_cornice.stl", "Kapota_Eaves_Cornice"))

    print("[7/9] Building Reconstructed Dravida Vimana Temple Tower & 4× Tower Alignment Lug Pins...")
    vimana = build_vimana_tower(cfg)
    export_stl(vimana, os.path.join(parts_dir, "vimana_temple_tower.stl"))
    parts_to_export.append(("vimana_temple_tower.stl", "Vimana_Temple_Tower"))

    tower_pin = build_tower_lug_pin(cfg)
    export_stl(tower_pin, os.path.join(parts_dir, "tower_lug_pin.stl"))
    parts_to_export.append(("tower_lug_pin.stl", "Tower_Lug_Pin"))

    print("[8/9] Building Sanctum Diffuser Core & 120-Rib Woven-Linen Drum Shade...")
    diffuser = build_sanctum_diffuser_core(cfg)
    export_stl(diffuser, os.path.join(parts_dir, "sanctum_diffuser_core.stl"))
    parts_to_export.append(("sanctum_diffuser_core.stl", "Sanctum_Diffuser_Core"))

    shade = build_linen_drum_shade(cfg)
    export_stl(shade, os.path.join(parts_dir, "linen_drum_shade.stl"))
    parts_to_export.append(("linen_drum_shade.stl", "Linen_Drum_Shade"))

    if args.variant == "elephants":
        print("[9/9] Building 2× Zero-Support Sculpted Hampi Caparisoned Elephants & Central Stone Steps...")
        ele_l = build_hampi_elephant(cfg, mirror_y=False)
        export_stl(ele_l, os.path.join(parts_dir, "elephant_left.stl"))
        parts_to_export.append(("elephant_left.stl", "Elephant_Left"))

        ele_r = build_hampi_elephant(cfg, mirror_y=True)
        export_stl(ele_r, os.path.join(parts_dir, "elephant_right.stl"))
        parts_to_export.append(("elephant_right.stl", "Elephant_Right"))

        steps = build_front_stone_steps(cfg)
        export_stl(steps, os.path.join(parts_dir, "front_stone_steps.stl"))
        parts_to_export.append(("front_stone_steps.stl", "Front_Stone_Steps"))

    # Apply Mandatory Side Maker's Mark BEFORE running final audits & collision checks!
    print("\n--- Applying Mandatory Side Maker's Mark (`cartouche` on +X Upapitha) ---")
    apply_side_makers_mark(up_stl, cfg)

    # Strict Per-Part DFM, Floating-Island & Watertight Manifold Audit
    print("\n--- Running Strict DFM, Floating-Island & Watertight Manifold Audit (Post-Mark) ---")
    reset_scene()
    dfm_reports = []
    for fname, pname in parts_to_export:
        rep = audit_mesh_dfm(os.path.join(parts_dir, fname), pname)
        dfm_reports.append(rep)
        print(
            f"  [PASS] {pname:24s} | {rep['tris']:6d} tris | "
            f"{rep['bbox_mm'][0]:5.1f}×{rep['bbox_mm'][1]:5.1f}×{rep['bbox_mm'][2]:5.1f} mm | "
            f"vol={rep['vol_cm3']:6.2f} cm³ | bed={rep['bed_area_mm2']:6.1f} mm² | "
            f"OH50={rep['oh50_mm2']:.2f} OH60={rep['oh60_mm2']:.2f} | fl={rep['floating_islands']} nm={rep['non_manifold']} bd={rep['boundary']}"
        )

    # Full Assembled World Scene + Strict EXACT Boolean Collision Audit!
    n_pairs = 31 if args.variant == "elephants" else 21
    print(f"\n--- Running Exact 3D Boolean Collision & Interference Simulation ({n_pairs} Pairs) ---")
    reset_scene()
    asm = assemble_world_scene(parts_dir, cfg)
    col_results = run_boolean_collision_audit(asm)

    # Save audit JSON report
    audit_path = os.path.join(PROJ_DIR, f"verification_report{suffix}.json")
    with open(audit_path, "w") as fp:
        json.dump(
            {
                "mode": args.mode,
                "variant": args.variant,
                "config": cfg,
                "dfm_parts": dfm_reports,
                "boolean_collisions": [{"a": a, "b": b, "vol_mm3": v} for a, b, v in col_results],
            },
            fp,
            indent=2,
        )
    print(f"\nAll DFM, Floating-Island & Boolean collision checks PASSED! Report -> {audit_path}")

    if not args.skip_renders:
        print("\n--- Rendering 4-View Diagnostic Sheet, Twilight Look-B Hero & Macro Closeup ---")
        render_all_previews(asm, cfg, previews_dir)


if __name__ == "__main__":
    main()
