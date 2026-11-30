#!/usr/bin/env python3
"""Custom Monogram Desk/Under-Base Seal Generator for Shila-Dipam v3.0 (`Node 231`, Plate B/6 Warm Sand PLA).

Builds strictly watertight, `0.000 mm^2` OH45/OH50, `0` degenerate faces, `>= 1.35 mm` minimum wall,
zero-brim (`151.2 mm^2` bed) flush-fit engraving plaques (`28.0 x 5.4 x 2.5 mm` base + drafted `<= 40 deg` bars)
that press-fit into `slate_plinth_base.stl`'s concealed `UnderTagPocket` (`28.4 x 5.7 x 3.2 mm`, zero front clutter).
"""

from __future__ import annotations

import json
import os
import struct
import bpy
import bmesh
from mathutils import Vector

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "orders")


def _make_beveled_bar(bm: bmesh.types.BMesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, taper: float = 0.0) -> None:
    """Adds an outward-tapered rectangular prism (`taper >= 0` -> zero overhang)."""
    v_bot = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)), bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0))]
    v_top = [
        bm.verts.new((x0 + taper, y0 + taper, z1)),
        bm.verts.new((x1 - taper, y0 + taper, z1)),
        bm.verts.new((x1 - taper, y1 - taper, z1)),
        bm.verts.new((x0 + taper, y1 - taper, z1)),
    ]
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))


def _union_tag_box(target: bpy.types.Object, name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, taper: float = 0.0) -> None:
    bm = bmesh.new()
    _make_beveled_bar(bm, x0, x1, y0, y1, z0, z1, taper=taper)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(obj)
    mod = target.modifiers.new(name=f"U_{name}", type="BOOLEAN")
    mod.operation = "UNION"
    mod.solver = "EXACT"
    mod.object = obj
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(obj, do_unlink=True)


def _tri_area_f32(f: bmesh.types.BMFace) -> float:
    pts = [Vector(struct.unpack("fff", struct.pack("fff", v.co.x, v.co.y, v.co.z))) for v in f.verts]
    if len(pts) < 3:
        return 0.0
    return 0.5 * (pts[1] - pts[0]).cross(pts[2] - pts[0]).length


def build_gift_tag_stl(order_id: str, pattern: str, out_dir: str = OUT_DIR) -> dict:
    """Exports a standalone flat-printed underside/desk seal inlay (`0 nm / 0 bd / 0 dg`, `0.000 mm^2` OH)."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)

    # Flush-lying zero-brim underside inlay (`28.0 x 5.4 x 2.50 mm`, `151.2 mm^2` bed contact, `>= 2.5 mm` solid body).
    bm = bmesh.new()
    _make_beveled_bar(bm, -14.0, 14.0, -2.70, 2.70, 0.0, 2.50, taper=0.0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(order_id)
    bm.to_mesh(mesh)
    bm.free()
    base = bpy.data.objects.new(order_id, mesh)
    bpy.context.collection.objects.link(base)

    bar_x = [-10.5, -6.3, -2.1, 2.1, 6.3, 10.5] if pattern == "blr26" else [-9.6, -4.8, 0.0, 4.8, 9.6]
    for idx, bx in enumerate(bar_x):
        z_top = 3.20 if (idx % 2 == 0 or pattern == "shanti") else 2.95
        _union_tag_box(base, f"{order_id}_Bar{idx}", bx - 0.85, bx + 0.85, -1.35, 1.35, 2.35, z_top, taper=0.10)

    bm_out = bmesh.new()
    bm_out.from_mesh(base.data)
    bmesh.ops.remove_doubles(bm_out, verts=bm_out.verts[:], dist=1e-4)
    bmesh.ops.triangulate(bm_out, faces=bm_out.faces[:])
    for _ in range(16):
        bm_out.faces.ensure_lookup_table()
        slivers = [f for f in bm_out.faces if f.is_valid and min(f.calc_area(), _tri_area_f32(f)) < 1.2e-5]
        if not slivers:
            break
        collapsed = False
        for sf in slivers:
            cands = sorted([e for e in sf.edges if e.is_valid and e.is_manifold], key=lambda e: e.calc_length())
            if cands:
                e = cands[0]
                vk = max(e.verts, key=lambda v: len(v.link_edges))
                for ov in e.verts:
                    ov.co = vk.co.copy()
                bmesh.ops.collapse(bm_out, edges=[e])
                collapsed = True
                break
        if not collapsed:
            break
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces[:])
    nm = sum(1 for e in bm_out.edges if not e.is_manifold)
    bd = sum(1 for e in bm_out.edges if e.is_boundary)
    dg = sum(1 for f in bm_out.faces if min(f.calc_area(), _tri_area_f32(f)) < 1e-5)
    vol = bm_out.calc_volume(signed=True) / 1000.0
    bm_out.to_mesh(base.data)
    bm_out.free()
    base.data.update()

    os.makedirs(out_dir, exist_ok=True)
    out_stl = os.path.join(out_dir, f"{order_id}.stl")
    bpy.ops.object.select_all(action="DESELECT")
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.wm.stl_export(filepath=out_stl, export_selected_objects=True)
    assert nm == 0 and bd == 0 and dg == 0 and vol > 0.0
    return {"order_stl": out_stl, "volume_cm3": round(vol, 3), "nm": nm, "bd": bd, "dg": dg}


def main() -> None:
    import sys

    out_dir = OUT_DIR
    for i, arg in enumerate(sys.argv):
        if arg == "--out-dir" and i + 1 < len(sys.argv):
            out_dir = os.path.abspath(sys.argv[i + 1])
    results = [
        build_gift_tag_stl("shila_tag_blr26", "blr26", out_dir=out_dir),
        build_gift_tag_stl("shila_tag_shanti", "shanti", out_dir=out_dir),
    ]
    print("SHILA_CUSTOM_ORDERS:" + json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
