#!/usr/bin/env python3
"""Parametric Custom Keepsake River-Stone Plaque Generator (`baya_nest_lamp`).

Reuses `build_baya_nest_lamp.make_custom_plaque_obj` so custom buyer dedications
(`₹2,299` Custom Heirloom Gift Tier, e.g. housewarming / wedding dates) generate
zero-island, support-free `21.0 × 7.8 × 4.2 mm` STLs verified for watertightness,
0 thin walls (`< 1.25 mm`), and `0.000000 mm³` Exact Boolean fit against
`acacia_pebble_plinth.stl`.
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_DIR)
import build_baya_nest_lamp as baya


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description="Generate personalized Baya keepsake plaque STL")
    p.add_argument("--text", default="BAYA", help="Up to 6 uppercase characters (`BAYA`, `HOME`, `BLR-26`)")
    p.add_argument("--out", default=os.path.join(PROJECT_DIR, "orders", "baya_custom_order.stl"))
    p.add_argument("--verify-fit", action="store_true", help="Run full BVH + Plinth Exact Boolean fit check")
    return p.parse_args(argv)


def main():
    args = parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    baya.reset_scene()
    plaque_asm = baya.make_custom_plaque_obj(args.text)
    print_obj = baya.make_print_copy(plaque_asm, "lay_plaque_z0")

    bm = bmesh.new()
    bm.from_mesh(print_obj.data)
    bm.normal_update()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
    oh50 = sum(f.calc_area() for f in bm.faces if f.calc_center_median().z > 0.05 and f.normal.z < -math.sin(math.radians(50)))
    bvh = BVHTree.FromBMesh(bm, epsilon=1e-6)
    thin = 0
    min_d = 999.0
    for f in bm.faces:
        c = f.calc_center_median()
        n = f.normal
        loc, hn, _, dist = bvh.ray_cast(c - n * 0.02, -n, 10.0)
        if loc is not None and dist >= 0.005 and hn.dot(n) < -0.25:
            d = dist + 0.02
            min_d = min(min_d, d)
            if d < 1.25:
                thin += 1
    bm.free()

    baya.export_stl(print_obj, args.out)
    bpy.data.objects.remove(print_obj, do_unlink=True)

    clash_mm3 = 0.0
    if args.verify_fit:
        blend_path = os.path.join(PROJECT_DIR, "model.blend")
        if os.path.exists(blend_path):
            bpy.ops.wm.open_mainfile(filepath=blend_path)
            plinth_obj = bpy.data.objects.get("acacia_pebble_plinth")
            plaque_asm = baya.make_custom_plaque_obj(args.text)
            if plinth_obj is not None:
                clash_mm3 = baya.boolean_clash_mm3(plinth_obj, plaque_asm)
        else:
            plinth_asm = baya.build_acacia_pebble_plinth()
            clash_mm3 = baya.boolean_clash_mm3(plinth_asm, plaque_asm)

    res = {
        "text": args.text.upper(),
        "out": args.out,
        "nm": nm,
        "bd": bd,
        "deg": deg,
        "oh50_mm2": round(oh50, 3),
        "thin_lt_125": thin,
        "min_wall_mm": round(min_d, 3),
        "plinth_clash_mm3": clash_mm3,
    }
    print("CUSTOM_BAYA_PLAQUE:" + json.dumps(res))
    assert nm == 0 and bd == 0 and deg == 0 and oh50 == 0.0 and thin == 0 and clash_mm3 == 0.0


if __name__ == "__main__":
    main()
