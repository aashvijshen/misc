#!/usr/bin/env python3
"""Scan 100% of opposing triangle normals across every Komorebi Banyan Canopy STL via Blender BVHTree."""

import json
import os
import bmesh
import bpy
import mathutils

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
STLS = [
    "komorebi_canopy_shade.stl",
    "komorebi_acacia_cradle.stl",
    "komorebi_optical_tower.stl",
    "komorebi_ceiling_gobo_banyan.stl",
    "komorebi_crown_bezel_ring.stl",
    os.path.join("orders", "komorebi_ceiling_gobo_monstera.stl"),
    os.path.join("orders", "komorebi_ceiling_gobo_gulmohar.stl"),
    os.path.join("carton", "epe_lower_cradle.stl"),
    os.path.join("carton", "epe_upper_pad.stl"),
]


def scan_stl(stl_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=stl_path)
    obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bvh = mathutils.bvhtree.BVHTree.FromBMesh(bm, epsilon=1e-5)
    vol = bm.calc_volume(signed=True)
    inward = -1.0 if vol >= 0 else 1.0

    dists = []
    hits_lt_1_2 = 0
    hits_lt_0_5 = 0
    opp_min = 999.0
    skipped = 0
    for f in bm.faces:
        if f.calc_area() < 1e-6:
            skipped += 1
            continue
        dvec = f.normal * inward
        for eps in (1e-4, 1e-5):
            origin = f.calc_center_median() + dvec * eps
            hit, hn, fidx, dist = bvh.ray_cast(origin, dvec, 250.0)
            if hit is not None and fidx != f.index:
                out_far = hn if vol >= 0 else -hn
                if dvec.dot(out_far) > 0.5:
                    w = dist + eps
                    dists.append(w)
                    if w < opp_min:
                        opp_min = w
                    if w < 1.20:
                        hits_lt_1_2 += 1
                    if w < 0.50:
                        hits_lt_0_5 += 1
                    break

    dists.sort()
    n_tot = len(obj.data.polygons)
    bm.free()
    opp_min = round(opp_min, 3) if dists else 0.0
    opp_p01 = round(dists[min(len(dists) - 1, int(0.01 * len(dists)))], 3) if dists else 0.0
    return {
        "file": os.path.relpath(stl_path, PROJ_DIR),
        "total_faces": n_tot,
        "skipped_tiny_faces": skipped,
        "opp_samples": len(dists),
        "hits_lt_1_2": hits_lt_1_2,
        "hits_lt_0_5": hits_lt_0_5,
        "opp_min_mm": opp_min,
        "opp_p01_mm": opp_p01,
    }


def main():
    results = [scan_stl(os.path.join(PROJ_DIR, rel)) for rel in STLS]
    print("ALL_FACES_OPP_SCAN:" + json.dumps(results, indent=2))
    for r in results:
        assert r["skipped_tiny_faces"] == 0, f"Skipped tiny faces in {r}"
        assert r["hits_lt_1_2"] == 0, f"Found thin face <1.20mm in {r}"


if __name__ == "__main__":
    main()
