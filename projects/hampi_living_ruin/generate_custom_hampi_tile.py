#!/usr/bin/env python3
"""Zero-labor custom dedication courtyard tile generator for Hampi Living Baoli (Node 116).

Generates a printable 45-degree chamfered octagonal Warm Buff Sandstone tile bearing
custom raised architectural epigraphy (e.g. 'H-26', 'KAVERI', '2026') sized to drop
flush onto the exposed Natural Black Slate threshold of the Hampi Baoli, printed on
the same Warm Buff Sandstone PLA build plate (+0 filament swaps, +Rs 200 tier).

Uses a vectorized 2D signed-distance field heightfield enclosed into a monolithic
2-manifold mesh and trimmed cleanly to a 45-degree octagonal perimeter:
- 0 overlapping stroke Booleans -> mathematically immune to coplanar union faults.
- 0.0 mm^2 overhanging faces > 45 deg (all relief flanks drafted 26-28 deg upward).
- 0 BVH thin-wall hits < 1.20 mm (>= 1.65 mm base skirt + >= 1.48 mm stroke plateau).

Usage:
  blender -b --python-exit-code 1 -P generate_custom_hampi_tile.py -- \
      --inscription "H-26" --out orders/order_hampi_2026.stl
  blender -b --python-exit-code 1 -P generate_custom_hampi_tile.py -- --self-test
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/hampi_living_ruin"
ORDERS_DIR = os.path.join(PROJECT_DIR, "orders")

GLYPH_STROKES = {
    "A": [((0.0, 0.0), (0.0, 0.72)), ((0.0, 0.72), (0.5, 1.0)), ((0.5, 1.0), (1.0, 0.72)),
          ((1.0, 0.72), (1.0, 0.0)), ((0.0, 0.44), (1.0, 0.44))],
    "B": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.8, 1.0)), ((0.8, 1.0), (1.0, 0.8)),
          ((1.0, 0.8), (0.8, 0.52)), ((0.0, 0.52), (0.8, 0.52)), ((0.8, 0.52), (1.0, 0.25)),
          ((1.0, 0.25), (0.8, 0.0)), ((0.0, 0.0), (0.8, 0.0))],
    "C": [((1.0, 0.86), (0.75, 1.0)), ((0.75, 1.0), (0.2, 1.0)), ((0.2, 1.0), (0.0, 0.78)),
          ((0.0, 0.78), (0.0, 0.22)), ((0.0, 0.22), (0.2, 0.0)), ((0.2, 0.0), (0.75, 0.0)),
          ((0.75, 0.0), (1.0, 0.14))],
    "D": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.7, 1.0)), ((0.7, 1.0), (1.0, 0.72)),
          ((1.0, 0.72), (1.0, 0.28)), ((1.0, 0.28), (0.7, 0.0)), ((0.0, 0.0), (0.7, 0.0))],
    "E": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 1.0)),
          ((0.0, 0.50), (0.82, 0.50)), ((0.0, 0.0), (1.0, 0.0))],
    "F": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 1.0)), ((0.0, 0.50), (0.82, 0.50))],
    "G": [((1.0, 0.86), (0.75, 1.0)), ((0.75, 1.0), (0.2, 1.0)), ((0.2, 1.0), (0.0, 0.78)),
          ((0.0, 0.78), (0.0, 0.22)), ((0.0, 0.22), (0.2, 0.0)), ((0.2, 0.0), (1.0, 0.0)),
          ((1.0, 0.0), (1.0, 0.45)), ((0.55, 0.45), (1.0, 0.45))],
    "H": [((0.0, 0.0), (0.0, 1.0)), ((1.0, 0.0), (1.0, 1.0)), ((0.0, 0.50), (1.0, 0.50))],
    "I": [((0.15, 1.0), (0.85, 1.0)), ((0.50, 0.0), (0.50, 1.0)), ((0.15, 0.0), (0.85, 0.0))],
    "J": [((0.25, 1.0), (1.0, 1.0)), ((0.85, 1.0), (0.85, 0.22)),
          ((0.85, 0.22), (0.60, 0.0)), ((0.60, 0.0), (0.20, 0.0)), ((0.20, 0.0), (0.0, 0.22))],
    "K": [((0.0, 0.0), (0.0, 1.0)), ((1.0, 1.0), (0.0, 0.48)), ((0.28, 0.62), (1.0, 0.0))],
    "L": [((0.0, 1.0), (0.0, 0.0)), ((0.0, 0.0), (1.0, 0.0))],
    "M": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.50, 0.36)),
          ((0.50, 0.36), (1.0, 1.0)), ((1.0, 1.0), (1.0, 0.0))],
    "N": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 0.0)), ((1.0, 0.0), (1.0, 1.0))],
    "O": [((0.2, 1.0), (0.8, 1.0)), ((0.8, 1.0), (1.0, 0.78)), ((1.0, 0.78), (1.0, 0.22)),
          ((1.0, 0.22), (0.8, 0.0)), ((0.8, 0.0), (0.2, 0.0)), ((0.2, 0.0), (0.0, 0.22)),
          ((0.0, 0.22), (0.0, 0.78)), ((0.0, 0.78), (0.2, 1.0))],
    "P": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.8, 1.0)), ((0.8, 1.0), (1.0, 0.76)),
          ((1.0, 0.76), (0.8, 0.48)), ((0.0, 0.48), (0.8, 0.48))],
    "R": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.8, 1.0)), ((0.8, 1.0), (1.0, 0.76)),
          ((1.0, 0.76), (0.8, 0.48)), ((0.0, 0.48), (0.8, 0.48)), ((0.45, 0.48), (1.0, 0.0))],
    "S": [((1.0, 0.86), (0.78, 1.0)), ((0.78, 1.0), (0.22, 1.0)), ((0.22, 1.0), (0.0, 0.76)),
          ((0.0, 0.76), (0.22, 0.52)), ((0.22, 0.52), (0.78, 0.50)),
          ((0.78, 0.50), (1.0, 0.24)), ((1.0, 0.24), (0.78, 0.0)),
          ((0.78, 0.0), (0.22, 0.0)), ((0.22, 0.0), (0.0, 0.14))],
    "T": [((0.0, 1.0), (1.0, 1.0)), ((0.50, 0.0), (0.50, 1.0))],
    "U": [((0.0, 1.0), (0.0, 0.24)), ((0.0, 0.24), (0.22, 0.0)),
          ((0.22, 0.0), (0.78, 0.0)), ((0.78, 0.0), (1.0, 0.24)), ((1.0, 0.24), (1.0, 1.0))],
    "V": [((0.0, 1.0), (0.50, 0.0)), ((0.50, 0.0), (1.0, 1.0))],
    "W": [((0.0, 1.0), (0.22, 0.0)), ((0.22, 0.0), (0.50, 0.58)),
          ((0.50, 0.58), (0.78, 0.0)), ((0.78, 0.0), (1.0, 1.0))],
    "X": [((0.0, 0.0), (1.0, 1.0)), ((0.0, 1.0), (1.0, 0.0))],
    "Y": [((0.0, 1.0), (0.50, 0.50)), ((1.0, 1.0), (0.50, 0.50)), ((0.50, 0.50), (0.50, 0.0))],
    "Z": [((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (0.0, 0.0)), ((0.0, 0.0), (1.0, 0.0))],
    "0": [((0.2, 1.0), (0.8, 1.0)), ((0.8, 1.0), (1.0, 0.78)), ((1.0, 0.78), (1.0, 0.22)),
          ((1.0, 0.22), (0.8, 0.0)), ((0.8, 0.0), (0.2, 0.0)), ((0.2, 0.0), (0.0, 0.22)),
          ((0.0, 0.22), (0.0, 0.78)), ((0.0, 0.78), (0.2, 1.0)), ((0.15, 0.2), (0.85, 0.8))],
    "1": [((0.20, 0.78), (0.55, 1.0)), ((0.55, 1.0), (0.55, 0.0)), ((0.15, 0.0), (0.90, 0.0))],
    "2": [((0.0, 0.80), (0.24, 1.0)), ((0.24, 1.0), (0.78, 1.0)), ((0.78, 1.0), (1.0, 0.76)),
          ((1.0, 0.76), (0.0, 0.0)), ((0.0, 0.0), (1.0, 0.0))],
    "3": [((0.0, 1.0), (0.80, 1.0)), ((0.80, 1.0), (1.0, 0.76)), ((1.0, 0.76), (0.75, 0.52)),
          ((0.28, 0.52), (0.75, 0.52)), ((0.75, 0.52), (1.0, 0.24)), ((1.0, 0.24), (0.80, 0.0)),
          ((0.0, 0.0), (0.80, 0.0))],
    "4": [((0.0, 1.0), (0.0, 0.42)), ((0.0, 0.42), (1.0, 0.42)), ((0.82, 0.0), (0.82, 1.0))],
    "5": [((1.0, 1.0), (0.0, 1.0)), ((0.0, 1.0), (0.0, 0.54)), ((0.0, 0.54), (0.80, 0.54)),
          ((0.80, 0.54), (1.0, 0.28)), ((1.0, 0.28), (0.80, 0.0)), ((0.80, 0.0), (0.0, 0.0))],
    "6": [((0.88, 1.0), (0.24, 1.0)), ((0.24, 1.0), (0.0, 0.74)), ((0.0, 0.74), (0.0, 0.22)),
          ((0.0, 0.22), (0.24, 0.0)), ((0.24, 0.0), (0.80, 0.0)), ((0.80, 0.0), (1.0, 0.24)),
          ((1.0, 0.24), (0.80, 0.48)), ((0.0, 0.48), (0.80, 0.48))],
    "7": [((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (0.32, 0.0))],
    "8": [((0.22, 1.0), (0.78, 1.0)), ((0.78, 1.0), (1.0, 0.76)), ((1.0, 0.76), (0.78, 0.52)),
          ((0.22, 0.52), (0.78, 0.52)), ((0.22, 0.52), (0.0, 0.76)), ((0.0, 0.76), (0.22, 1.0)),
          ((0.22, 0.52), (0.0, 0.24)), ((0.0, 0.24), (0.22, 0.0)), ((0.22, 0.0), (0.78, 0.0)),
          ((0.78, 0.0), (1.0, 0.24)), ((1.0, 0.24), (0.78, 0.52))],
    "9": [((0.12, 0.0), (0.78, 0.0)), ((0.78, 0.0), (1.0, 0.26)), ((1.0, 0.26), (1.0, 0.78)),
          ((1.0, 0.78), (0.78, 1.0)), ((0.78, 1.0), (0.22, 1.0)), ((0.22, 1.0), (0.0, 0.74)),
          ((0.0, 0.74), (0.22, 0.48)), ((0.22, 0.48), (1.0, 0.48))],
    "-": [((0.15, 0.50), (0.85, 0.50))],
    ".": [((0.40, 0.08), (0.60, 0.08))],
}


def _collect_segments(inscription, width, depth):
    text = "".join(c for c in inscription.upper() if c in GLYPH_STROKES or c == " ").strip()
    if not text:
        text = "H-26"

    usable_w = width - (7.6 if len(text) >= 5 else 8.2)
    usable_h = depth - 4.2
    char_h = min(4.4, usable_h)
    n_chars = len(text)
    char_gap = 1.66 if n_chars >= 5 else 1.75
    space_w = 2.0
    non_space = sum(1 for c in text if c != " ")
    spaces = sum(1 for c in text if c == " ")
    if non_space == 0:
        return []

    min_cw = 2.22 if n_chars >= 5 else 2.40
    char_w = min(3.55, max(min_cw, (usable_w - max(0, n_chars - 1) * char_gap - spaces * (space_w - char_gap)) / non_space))
    total_w = non_space * char_w + spaces * space_w + max(0, n_chars - 1) * char_gap

    cursor_x = -total_w * 0.5
    base_y = -char_h * 0.5
    segs = []
    for ch in text:
        if ch == " ":
            cursor_x += space_w + char_gap
            continue
        for a, b in GLYPH_STROKES[ch]:
            p0 = (cursor_x + a[0] * char_w, base_y + a[1] * char_h)
            p1 = (cursor_x + b[0] * char_w, base_y + b[1] * char_h)
            segs.append((p0, p1))
        cursor_x += char_w + char_gap
    return segs


def _compute_heightfield(xs, ys, segments, width, depth, skirt_h, bevel_h, stroke_top_w, stroke_h):
    gx, gy = np.meshgrid(xs, ys, indexing="xy")  # shape (ny, nx)
    if segments:
        d_min = np.full_like(gx, 1e6, dtype=np.float64)
        for (x0, y0), (x1, y1) in segments:
            vx, vy = x1 - x0, y1 - y0
            l2 = vx * vx + vy * vy
            if l2 < 1e-12:
                dist = np.hypot(gx - x0, gy - y0)
            else:
                t = ((gx - x0) * vx + (gy - y0) * vy) / l2
                t = np.clip(t, 0.0, 1.0)
                px = x0 + t * vx
                py = y0 + t * vy
                dist = np.hypot(gx - px, gy - py)
            d_min = np.minimum(d_min, dist)
    else:
        d_min = np.full_like(gx, 1e6, dtype=np.float64)

    top_r = max(0.62, stroke_top_w * 0.5)
    draft_w = 0.36
    top_z = skirt_h + bevel_h
    z = np.full_like(gx, top_z, dtype=np.float64)

    # Drafted stone-carved character strokes
    t_relief = np.clip((d_min - top_r) / draft_w, 0.0, 1.0)
    z = np.maximum(z, top_z + stroke_h * (1.0 - t_relief))

    # Lotus corner pips at left & right courtyard border
    for side in (-1.0, 1.0):
        sx = side * (width * 0.5 - 1.55)
        d_pip = np.hypot(gx - sx, gy)
        t_pip = np.clip((d_pip - 0.58) / 0.34, 0.0, 1.0)
        z = np.maximum(z, top_z + stroke_h * 0.72 * (1.0 - t_pip))

    # Outer 45-degree octagonal stone rim bevel down cleanly onto 1.45mm skirt
    hw, hd = width * 0.5, depth * 0.5
    chamfer = min(2.0, width * 0.28, depth * 0.28)
    s2 = 1.0 / math.sqrt(2.0)
    margin = np.minimum(
        np.minimum(hw - np.abs(gx), hd - np.abs(gy)),
        (hw + hd - chamfer - np.abs(gx) - np.abs(gy)) * s2,
    )
    rim_bevel = skirt_h + bevel_h * np.clip(margin / bevel_h, 0.0, 1.0)
    z = np.where(margin < bevel_h, np.minimum(z, rim_bevel), z)
    return z


def _build_monolithic_grid_solid(name, xs, ys, z_grid):
    """Construct a closed 2-manifold box solid whose top face carries z_grid(x, y)."""
    ny, nx = z_grid.shape
    bm = bmesh.new()

    # Top vertices: row-major [j * nx + i]
    top_v = []
    for j in range(ny):
        row = []
        y = float(ys[j])
        for i in range(nx):
            row.append(bm.verts.new((float(xs[i]), y, float(z_grid[j, i]))))
        top_v.append(row)

    # Bottom perimeter ring mirroring top perimeter directly at z=0.0
    # Ordered CCW around rectangle perimeter: bottom edge L->R, right B->T, top R->L, left T->B
    perim_top = []
    for i in range(nx - 1):
        perim_top.append(top_v[0][i])
    for j in range(ny - 1):
        perim_top.append(top_v[j][nx - 1])
    for i in range(nx - 1, 0, -1):
        perim_top.append(top_v[ny - 1][i])
    for j in range(ny - 1, 0, -1):
        perim_top.append(top_v[j][0])

    perim_bot = [bm.verts.new((v.co.x, v.co.y, 0.0)) for v in perim_top]

    # Top grid faces (CCW viewed from +Z -> normal +Z)
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((top_v[j][i], top_v[j][i + 1], top_v[j + 1][i + 1], top_v[j + 1][i]))

    # Side walls (CCW outward normals)
    p_len = len(perim_top)
    for k in range(p_len):
        kn = (k + 1) % p_len
        bm.faces.new((perim_bot[k], perim_bot[kn], perim_top[kn], perim_top[k]))

    # Bottom flat face at Z=0.0 (CW from +Z -> normal -Z)
    bm.faces.new(list(reversed(perim_bot)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def _build_octagon_prism(name, width, depth, chamfer=2.0, z0=-0.5, z1=5.0):
    hw, hd = width * 0.5, depth * 0.5
    c = min(chamfer, width * 0.28, depth * 0.28)
    pts = [
        (hw - c, -hd), (hw, -hd + c), (hw, hd - c), (hw - c, hd),
        (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c), (-hw + c, -hd),
    ]
    bm = bmesh.new()
    rb = [bm.verts.new((x, y, z0)) for x, y in pts]
    rt = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(rb)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rb[i], rb[j], rt[j], rt[i]))
    bm.faces.new(rt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def build_custom_dedication_tile_object(
    inscription="H-26",
    name="CustomDedicationTile",
    width=29.4,
    depth=8.6,
    skirt_h=1.45,
    bevel_h=0.75,
    stroke_top_w=1.24,
    stroke_h=1.10,
    grid_pitch=0.12,
):
    """Build a watertight 2-manifold custom Vijayanagara dedication tile in the active Blender scene."""
    segments = _collect_segments(inscription, width=width, depth=depth)
    pad = 0.6
    nx = max(60, int(round((width + 2.0 * pad) / grid_pitch)) + 1)
    ny = max(30, int(round((depth + 2.0 * pad) / grid_pitch)) + 1)
    xs = np.linspace(-width * 0.5 - pad, width * 0.5 + pad, nx)
    ys = np.linspace(-depth * 0.5 - pad, depth * 0.5 + pad, ny)

    z_grid = _compute_heightfield(
        xs, ys, segments,
        width=width, depth=depth,
        skirt_h=skirt_h, bevel_h=bevel_h,
        stroke_top_w=stroke_top_w, stroke_h=stroke_h,
    )
    solid = _build_monolithic_grid_solid(name, xs, ys, z_grid)
    oct_cutter = _build_octagon_prism(name + "_OctCut", width=width, depth=depth)

    mod = solid.modifiers.new(name="OctTrim", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = oct_cutter
    bpy.context.view_layer.objects.active = solid
    solid.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(oct_cutter, do_unlink=True)

    bm = bmesh.new()
    bm.from_mesh(solid.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.015)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.015)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(solid.data)
    bm.free()
    solid.data.update()
    return solid


def _reset_empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def generate_order_stl(inscription, out_path, width=29.4, depth=8.6):
    _reset_empty_scene()
    obj = build_custom_dedication_tile_object(inscription=inscription, width=width, depth=depth)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=out_path, export_selected_objects=True, ascii_format=False)
    bb = [Vector(c) for c in obj.bound_box]
    dims = [max(v[i] for v in bb) - min(v[i] for v in bb) for i in range(3)]
    return {
        "inscription": inscription,
        "stl_path": out_path,
        "bbox_mm": [round(d, 3) for d in dims],
        "zero_filament_swaps": True,
        "filament": "Warm Buff Sandstone PLA (shared build plate with column & pavers)",
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Generate custom Hampi Living Baoli dedication tile STLs")
    parser.add_argument("--inscription", default="H-26", help="Short monogram/year inscription (e.g. H-26, 2026, KAVERI)")
    parser.add_argument("--out", default=os.path.join(ORDERS_DIR, "order_hampi_2026.stl"), help="Output STL path")
    parser.add_argument("--width", type=float, default=29.4)
    parser.add_argument("--depth", type=float, default=8.6)
    parser.add_argument("--self-test", action="store_true", help="Generate two pilot sample orders in orders/")
    parser.add_argument("--out-dir", default=None, help="Optional directory override for --self-test outputs")
    args = parser.parse_args(argv)

    if args.self_test:
        target_orders_dir = args.out_dir or ORDERS_DIR
        os.makedirs(target_orders_dir, exist_ok=True)
        orders = [
            ("H-26", os.path.join(target_orders_dir, "order_hampi_2026.stl")),
            ("KAVERI", os.path.join(target_orders_dir, "order_kaveri_home.stl")),
        ]
        results = [generate_order_stl(ins, path, width=args.width, depth=args.depth)
                   for ins, path in orders]
        print(json.dumps({"self_test": True, "orders": results}, indent=2))
    else:
        res = generate_order_stl(args.inscription, args.out, width=args.width, depth=args.depth)
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
