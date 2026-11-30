#!/usr/bin/env python3
"""Headless Blender 5.0+ Parametric Sculptor, Exact Boolean Collision Simulator & Editorial Renderer
for Soma-Horizon v4.4, Kapi & Cork Valet, and BlobGuard-A1 (`MCTS Node 252`, parent `Node 248`):

  1. `horizon_arch.stl`     — Flat-Back-Down (`Z_print=0`) Triple-Stepped Semicircular Japandi Sunrise Arch
                              w/ Radial Dome Sunbeams & <=33deg-Gabled M3 Taps (0 raw OH45, 0 thin hits, <76g PLA)
  2. `sensor_plinth.stl`    — Matte Charcoal Fore-Threshold Orb Track (22.0mm pitch) + Integral Solid 1.40mm Printed
                              Hall Z-Datum Shelf (3x Ø6x3 N52, 0 raw OH45, 0 thin hits) + Shielded WS2812B Cove & Cork Base
  3. `co_molded_emblem.stl` & `co_molded_emblem_cassette.stl` — Sculpted Ø22.8mm Warm Sand (#D8CFC2) PLA
                              2.0-deg Dry-Taper Medallion & 4-Up Pinch-Sprue Cassette (`zero brim`, `0 raw OH45`)
  4. `orders/*.stl`         — Bespoke Sunray (12-Ray) / Crescent Monogram Crests & Mixed 4-Up Custom Cassette
  5. `kapi_cork_valet.stl`  — Sleek Chamfered Single-Dose Coffee/Chai Valet (2/plate, 0 raw OH45, 0 thin hits)
  6. `blobguard_a1_mount.stl` — Cold-Zone Bambu A1 Right-X-Endcap Camera Bracket (38.7-deg chamfer -> 0 raw OH45)
  + `build_audit_report.json` (`0.000000 mm^3` Exact Booleans incl. 174x124x92 mm 0.3970 kg carton & LD18 EPE dividers)
  + `a1_batch_recipe.json` (zero-AMS 3-spool Bambu Lab A1 production + bespoke orders manifest)
  + Editorial Cycles PNGs (`previews/soma_daylight_hero.png`, `studio_render.png`, `soma_twilight_glow.png`,
    `diagnostic_views.png`, `soma_carton_pack.png`, `0.0` fake outer-shell emission, solo hero composition)
"""

import datetime
import json
import math
import os
import random
import struct
import sys
import zlib

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEW_DIR = os.path.join(OUT_DIR, "previews")


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bilateral_denoise_png(path: str) -> None:
    """Fast stdlib 3x3 edge-preserving luminance bilateral filter removing CPU Cycles speckles."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    chunks = []
    idat = bytearray()
    w = h = bd = ct = 0
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        cdata = data[pos + 8 : pos + 8 + length]
        if ctype == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", cdata[:10])
            chunks.append((ctype, cdata))
        elif ctype == b"IDAT":
            idat.extend(cdata)
        elif ctype == b"IEND":
            pass
        else:
            chunks.append((ctype, cdata))
        pos += 12 + length
    if bd != 8 or ct not in (2, 6):
        return
    bpp = 3 if ct == 2 else 4
    stride = w * bpp
    raw = zlib.decompress(bytes(idat))
    rows = [bytearray(stride) for _ in range(h)]
    prev = bytearray(stride)
    idx = 0
    for y in range(h):
        ftype = raw[idx]
        idx += 1
        scan = raw[idx : idx + stride]
        idx += stride
        cur = rows[y]
        for x in range(stride):
            a = cur[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            v = scan[x]
            if ftype == 1:
                v = (v + a) & 0xFF
            elif ftype == 2:
                v = (v + b) & 0xFF
            elif ftype == 3:
                v = (v + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                v = (v + pr) & 0xFF
            cur[x] = v
        prev = cur

    out_rows = [bytearray(cur) for cur in rows]
    sigma_c2 = 2.0 * (22.0 ** 2)
    for y in range(1, h - 1):
        rm1, r0, rp1 = rows[y - 1], rows[y], rows[y + 1]
        dst = out_rows[y]
        for x in range(1, w - 1):
            p0 = x * bpp
            c0, c1, c2 = r0[p0], r0[p0 + 1], r0[p0 + 2]
            wsum = s0 = s1 = s2 = 0.0
            for dy, rr in ((-1, rm1), (0, r0), (1, rp1)):
                sp = 0.85 if dy == 0 else 0.55
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        wt = 1.0
                    else:
                        q = (x + dx) * bpp
                        d2 = (rr[q] - c0) ** 2 + (rr[q + 1] - c1) ** 2 + (rr[q + 2] - c2) ** 2
                        wt = sp * math.exp(-d2 / sigma_c2)
                        q0, q1, q2 = rr[q], rr[q + 1], rr[q + 2]
                        s0 += wt * q0
                        s1 += wt * q1
                        s2 += wt * q2
                        wsum += wt
                        continue
                    s0 += wt * c0
                    s1 += wt * c1
                    s2 += wt * c2
                    wsum += wt
            dst[p0] = int(s0 / wsum + 0.5)
            dst[p0 + 1] = int(s1 / wsum + 0.5)
            dst[p0 + 2] = int(s2 / wsum + 0.5)

    out_raw = bytearray()
    for y in range(h):
        out_raw.append(0)
        out_raw.extend(out_rows[y])
    comp = zlib.compress(bytes(out_raw), level=6)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        for ctype, cdata in chunks:
            f.write(struct.pack(">I", len(cdata)) + ctype + cdata + struct.pack(">I", zlib.crc32(ctype + cdata) & 0xFFFFFFFF))
        f.write(struct.pack(">I", len(comp)) + b"IDAT" + comp + struct.pack(">I", zlib.crc32(b"IDAT" + comp) & 0xFFFFFFFF))
        f.write(struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF))


def new_mesh_obj(name: str, bm: bmesh.types.BMesh) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_lofted_solid(name: str, rings: list[list[tuple[float, float, float]]], merge_top: bool = False) -> bpy.types.Object:
    bm = bmesh.new()
    n_pts = len(rings[0])
    v_rings = [[bm.verts.new(co) for co in ring] for ring in rings]
    bm.faces.new(list(reversed(v_rings[0])))
    for r_idx in range(len(v_rings) - 1):
        r0, r1 = v_rings[r_idx], v_rings[r_idx + 1]
        for i in range(n_pts):
            j = (i + 1) % n_pts
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    if merge_top:
        top_verts = v_rings[-1]
        cx = sum(v.co.x for v in top_verts) / len(top_verts)
        cy = sum(v.co.y for v in top_verts) / len(top_verts)
        cz = sum(v.co.z for v in top_verts) / len(top_verts)
        bmesh.ops.pointmerge(bm, verts=top_verts, merge_co=Vector((cx, cy, cz)))
    else:
        bm.faces.new(v_rings[-1])
    bmesh.ops.dissolve_degenerate(bm, dist=5e-4, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=5e-4, edges=bm.edges[:])
    return new_mesh_obj(name, bm)


def stadium_loop(
    half_len_x: float,
    radius_y: float,
    z: float,
    n_seg: int = 96,
    flute_amp: float = 0.0,
    flute_count: int = 44,
    cx: float = 0.0,
    cy: float = 0.0,
) -> list[tuple[float, float, float]]:
    straight = max(0.0, half_len_x - radius_y)
    pts = []
    half_n = n_seg // 2
    for k in range(n_seg):
        if k < half_n:
            phi = -0.5 * math.pi + math.pi * (k / float(half_n))
            sx = straight
        else:
            phi = 0.5 * math.pi + math.pi * ((k - half_n) / float(n_seg - half_n))
            sx = -straight
        flute = flute_amp * math.cos(flute_count * (2.0 * math.pi * k / n_seg))
        r_eff = max(0.5, radius_y + flute)
        pts.append((cx + sx + r_eff * math.cos(phi), cy + r_eff * math.sin(phi), z))
    return pts


def circle_loop(radius: float, z: float, n_seg: int = 64, cx: float = 0.0, cy: float = 0.0, rib_amp: float = 0.0, rib_count: int = 4) -> list[tuple[float, float, float]]:
    pts = []
    for k in range(n_seg):
        th = 2.0 * math.pi * k / n_seg
        r = max(0.01, radius - rib_amp * (max(0.0, math.cos(rib_count * th)) ** 2))
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th), z))
    return pts


def box_solid(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bpy.types.Object:
    r0 = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    r1 = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return make_lofted_solid(name, [r0, r1])


def cylinder_solid(name: str, radius_bot: float, radius_top: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0, n_seg: int = 64, rib_amp: float = 0.0, rib_count: int = 4) -> bpy.types.Object:
    return make_lofted_solid(
        name,
        [circle_loop(radius_bot, z0, n_seg, cx, cy, rib_amp, rib_count), circle_loop(radius_top, z1, n_seg, cx, cy, rib_amp, rib_count)],
        merge_top=(radius_top <= 0.05),
    )


def sphere_solid(name: str, radius: float, center: tuple[float, float, float], segs: int = 48) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=radius, location=center)
    obj = bpy.context.active_object
    obj.name = name
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def apply_bool(target: bpy.types.Object, cutter: bpy.types.Object, op: str = "DIFFERENCE") -> None:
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
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-3, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=2e-3, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(target.data)
    bm.free()
    target.data.update()
    bpy.data.objects.remove(cutter, do_unlink=True)


def _tri_area_f32(f: bmesh.types.BMFace) -> float:
    pts = [Vector(struct.unpack("fff", struct.pack("fff", v.co.x, v.co.y, v.co.z))) for v in f.verts]
    if len(pts) < 3:
        return 0.0
    return 0.5 * (pts[1] - pts[0]).cross(pts[2] - pts[0]).length


def _tri_alt_f32(f: bmesh.types.BMFace) -> float:
    pts = [Vector(struct.unpack("fff", struct.pack("fff", v.co.x, v.co.y, v.co.z))) for v in f.verts]
    if len(pts) < 3:
        return 0.0
    area = 0.5 * (pts[1] - pts[0]).cross(pts[2] - pts[0]).length
    max_e = max((pts[1] - pts[0]).length, (pts[2] - pts[1]).length, (pts[0] - pts[2]).length, 1e-12)
    return (2.0 * area) / max_e


def _is_link_safe_collapse(e: bmesh.types.BMEdge) -> bool:
    """Verify edge collapse link condition so collapsing e never creates non-manifold fins."""
    if not e.is_valid or not e.is_manifold or len(e.link_faces) != 2:
        return False
    u, v = e.verts[0], e.verts[1]
    nbrs_u = {le.other_vert(u) for le in u.link_edges if le != e}
    nbrs_v = {le.other_vert(v) for le in v.link_edges if le != e}
    common = nbrs_u & nbrs_v
    opp = {vert for lf in e.link_faces for vert in lf.verts if vert not in (u, v)}
    return len(common) == 2 and common == opp and len(opp) == 2


def _find_bvh_wedge_faces(bm: bmesh.types.BMesh, max_dist_mm: float = 0.05) -> list[bmesh.types.BMFace]:
    """Identify opposing self-BVH wedge/sliver faces across float32 STL rounding at eps=1e-4 and 1e-5."""
    bm_f32 = bm.copy()
    for v in bm_f32.verts:
        v.co = Vector(struct.unpack("fff", struct.pack("fff", v.co.x, v.co.y, v.co.z)))
    bm_f32.normal_update()
    sv = bm_f32.calc_volume(signed=True)
    s = -1.0 if sv >= 0.0 else 1.0
    bvh = BVHTree.FromBMesh(bm_f32)
    bm_f32.faces.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    hit_indices: set[int] = set()
    for f in bm_f32.faces:
        d = f.normal * s
        if d.length_squared < 1e-12:
            hit_indices.add(f.index)
            continue
        c = f.calc_center_median()
        for eps in (1e-4, 1e-5):
            h, hn, hi, dist = bvh.ray_cast(c + d * eps, d, max_dist_mm)
            if h is not None and hi != f.index and dist > 1e-6 and d.dot(hn if sv >= 0.0 else -hn) > 0.5:
                hit_indices.add(f.index)
                break
    bm_f32.free()
    return [bm.faces[idx] for idx in sorted(hit_indices) if idx < len(bm.faces) and bm.faces[idx].is_valid]


def clean_stl_slivers(obj: bpy.types.Object, min_area: float = 1.2e-5, min_alt: float = 1e-4) -> None:
    """Collapse boolean seam sliver/needle triangles cleanly and eliminate any post-float32 BVH wedge hits."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(96):
        bm.faces.ensure_lookup_table()
        slivers = []
        for f in bm.faces:
            if not f.is_valid:
                continue
            area_f64 = f.calc_area()
            max_e64 = max((e.calc_length() for e in f.edges), default=1e-12)
            alt_f64 = (2.0 * area_f64) / max(max_e64, 1e-12)
            if min(area_f64, _tri_area_f32(f)) < min_area or min(alt_f64, _tri_alt_f32(f)) < min_alt:
                slivers.append(f)
        if not slivers:
            slivers = _find_bvh_wedge_faces(bm, max_dist_mm=0.05)
        if not slivers:
            break
        collapsed = False
        for sf in slivers:
            if not sf.is_valid:
                continue
            cand_edges = sorted([e for e in sf.edges if _is_link_safe_collapse(e)], key=lambda e: e.calc_length())
            if cand_edges:
                e = cand_edges[0]
                v_keep = max(e.verts, key=lambda v: len(v.link_edges))
                for ov in e.verts:
                    ov.co = v_keep.co.copy()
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


def audit_manifold(obj: bpy.types.Object) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    dg = sum(1 for f in bm.faces if f.calc_area() < 1e-5)
    cos45 = math.sin(math.radians(45.0))
    oh45 = sum(f.calc_area() for f in bm.faces if f.calc_center_median().z > 0.05 and f.normal.z < -cos45)
    vol = bm.calc_volume(signed=True)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bbox = [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)]
    z_min = round(min(zs), 4)
    faces = len(bm.faces)
    bm.free()
    assert nm == 0 and bd == 0 and dg == 0 and oh45 == 0.0 and vol > 0.0, f"{obj.name}: nm={nm} bd={bd} dg={dg} raw45={oh45:.4f} vol={vol}"
    return {
        "name": obj.name,
        "faces": faces,
        "volume_cm3": round(vol / 1000.0, 3),
        "bbox_mm": bbox,
        "z_min_mm": z_min,
        "nm": nm,
        "bd": bd,
        "dg": dg,
        "raw45_mm2": round(oh45, 3),
    }


def export_stl(obj: bpy.types.Object, filename: str) -> str:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_path = os.path.join(OUT_DIR, filename)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.wm.stl_export(filepath=out_path, export_selected_objects=True)
    return out_path


# ==============================================================================
# 1. SOMA-HORIZON v4.0 FLAT-BACK SEMICIRCULAR ARCH, CORK/SLATE PLINTH & Ø22.8mm SUN CREST (`MCTS Node 227`)
# ==============================================================================

def _arch_loop_xy(
    w_half: float,
    h_straight: float,
    r_top: float,
    z: float,
    y0: float = 0.0,
    n_arc: int = 160,
    n_side: int = 12,
    flute_amp: float = 0.0,
    flute_count: int = 18,
) -> list[tuple[float, float, float]]:
    """Closed CCW semicircular Japandi sunrise-arch profile in (X, Y) extruded along +Z_print (0 raw OH45)."""
    pts: list[tuple[float, float, float]] = []
    # Right side straight leg up: (w_half, y0) -> (w_half, y0 + h_straight)
    for k in range(n_side):
        t = k / float(n_side)
        yk = y0 + h_straight * t
        fade = min(1.0, max(0.0, (yk - (y0 + 1.5)) / 4.0))
        fl = flute_amp * fade * math.cos(flute_count * 0.5 * (t * 0.35))
        pts.append((w_half + fl, yk, z))
    # Graceful semicircular/super-elliptical crown: th = 0 -> pi (CCW)
    for k in range(n_arc + 1):
        u = k / float(n_arc)
        th = math.pi * u
        ct, st = math.cos(th), math.sin(th)
        fl = flute_amp * math.sin(math.pi * u) * math.cos(flute_count * th)
        rx_eff = w_half + fl
        ry_eff = r_top + fl
        x = (1.0 if ct >= 0 else -1.0) * (abs(ct) ** 0.94) * rx_eff
        y = y0 + h_straight + (st ** 0.96) * ry_eff
        pts.append((x, y, z))
    # Left side straight leg down: (-w_half, y0 + h_straight) -> (-w_half, y0)
    for k in range(1, n_side):
        t = 1.0 - (k / float(n_side))
        yk = y0 + h_straight * t
        fade = min(1.0, max(0.0, (yk - (y0 + 1.5)) / 4.0))
        fl = flute_amp * fade * math.cos(flute_count * 0.5 * (t * 0.35))
        pts.append((-(w_half + fl), yk, z))
    return pts


def _rounded_rect_loop(half_x: float, y0: float, y1: float, radius: float, z: float, n_corner: int = 12) -> list[tuple[float, float, float]]:
    """CCW rounded rectangle loop in XY for crisp museum plinth & shelf geometry."""
    r = min(radius, half_x - 0.5, 0.5 * (y1 - y0) - 0.5)
    pts: list[tuple[float, float, float]] = []
    corners = [
        (half_x - r, y1 - r, 0.0, 0.5 * math.pi),
        (-half_x + r, y1 - r, 0.5 * math.pi, math.pi),
        (-half_x + r, y0 + r, math.pi, 1.5 * math.pi),
        (half_x - r, y0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for k in range(n_corner + 1):
            a = a0 + (a1 - a0) * (k / float(n_corner))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def _gabled_prism_y(name: str, cx: float, cz_bot: float, half_w: float, z_shoulder: float, z_apex: float, y0: float, y1: float) -> bpy.types.Object:
    """Horizontal Y-axis flat-bottomed wire channel with <=43.5-deg roof gable -> strictly 0.000 mm^2 raw OH45."""
    prof = [
        (cx - half_w, cz_bot),
        (cx + half_w, cz_bot),
        (cx + half_w, z_shoulder),
        (cx, z_apex),
        (cx - half_w, z_shoulder),
    ]
    r0 = [(px, y0, pz) for px, pz in prof]
    r1 = [(px, y1, pz) for px, pz in prof]
    bm = bmesh.new()
    v0 = [bm.verts.new(p) for p in r0]
    v1 = [bm.verts.new(p) for p in r1]
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    n_p = len(prof)
    for i in range(n_p):
        j = (i + 1) % n_p
        bm.faces.new([v0[i], v0[j], v1[j], v1[i]])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return new_mesh_obj(name, bm)


def _gabled_prism_x(name: str, cy: float, cz_bot: float, half_y: float, z_shoulder: float, z_apex: float, x0: float, x1: float) -> bpy.types.Object:
    """Horizontal X-axis rectangular bay with <=42.5-deg Y-gable roof (seats flat-lying TO-92S SS49E -> 0.000 mm^2 raw OH45)."""
    prof = [
        (cy - half_y, cz_bot),
        (cy + half_y, cz_bot),
        (cy + half_y, z_shoulder),
        (cy, z_apex),
        (cy - half_y, z_shoulder),
    ]
    r0 = [(x0, py, pz) for py, pz in prof]
    r1 = [(x1, py, pz) for py, pz in prof]
    bm = bmesh.new()
    v0 = [bm.verts.new(p) for p in r0]
    v1 = [bm.verts.new(p) for p in r1]
    bm.faces.new(v0)
    bm.faces.new(list(reversed(v1)))
    n_p = len(prof)
    for i in range(n_p):
        j = (i + 1) % n_p
        bm.faces.new([v0[i], v1[i], v1[j], v0[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return new_mesh_obj(name, bm)


def _crest_rings(variant: str = "plain", cx: float = 0.0, cy: float = 0.0, n_seg: int = 72) -> list[list[tuple[float, float, float]]]:
    """Return toolless 2.0-deg dry-taper Ø22.8 mm Warm Sand (#D8CFC2) PLA Horizon Sun medallion rings (`0 raw OH45`, `0 thin hits`)."""
    rings = [
        circle_loop(10.800, 0.0, n_seg=n_seg, cx=cx, cy=cy),
        circle_loop(10.926, 3.60, n_seg=n_seg, cx=cx, cy=cy),
        circle_loop(11.40, 4.30, n_seg=n_seg, cx=cx, cy=cy),
        circle_loop(11.40, 4.95, n_seg=n_seg, cx=cx, cy=cy),
    ]
    if variant == "plain":
        rings.append(circle_loop(9.20, 5.55, n_seg=n_seg, cx=cx, cy=cy))
        rings.append(circle_loop(6.80, 5.55, n_seg=n_seg, cx=cx, cy=cy))
        rings.append(circle_loop(5.20, 6.20, n_seg=n_seg, cx=cx, cy=cy))
    elif variant == "sunray":
        rings.append(circle_loop(10.60, 5.30, n_seg=n_seg, cx=cx, cy=cy, rib_amp=1.95, rib_count=12))
        rings.append(circle_loop(7.80, 6.10, n_seg=n_seg, cx=cx, cy=cy, rib_amp=1.35, rib_count=12))
    elif variant == "crescent":
        rings.append(circle_loop(10.40, 5.35, n_seg=n_seg, cx=cx, cy=cy, rib_amp=2.40, rib_count=3))
        rings.append(circle_loop(7.20, 6.15, n_seg=n_seg, cx=cx, cy=cy, rib_amp=1.55, rib_count=3))
    return rings


def _build_crest_cassette(name: str, variant_matrix: list[list[str]]) -> bpy.types.Object:
    """Build rigid 4-up (54.0 x 54.0 x 2.60 mm, >=1,600 mm^2 bed contact, zero-brim) pinch-sprue cassette."""
    cas = None
    for rx0, rx1 in ((-27.0, -9.0), (-9.0, 9.0), (9.0, 27.0)):
        seg_t = box_solid(f"{name}_Top_{rx0}", rx0, rx1, 24.4, 27.0, 0.0, 2.60)
        if cas is None:
            cas = seg_t
            cas.name = name
        else:
            apply_bool(cas, seg_t, "UNION")
        apply_bool(cas, box_solid(f"{name}_Bot_{rx0}", rx0, rx1, -27.0, -24.4, 0.0, 2.60), "UNION")
    apply_bool(cas, box_solid(f"{name}_PostL", -27.0, -24.4, -25.6, 25.6, 0.0, 2.60), "UNION")
    apply_bool(cas, box_solid(f"{name}_PostR", 24.4, 27.0, -25.6, 25.6, 0.0, 2.60), "UNION")
    apply_bool(cas, box_solid(f"{name}_MidBarX", -25.2, 25.2, -1.1, 1.1, 0.0, 2.40), "UNION")
    for row_idx, ey in enumerate((-12.2, 12.2)):
        for col_idx, ex in enumerate((-12.2, 12.2)):
            var = variant_matrix[row_idx][col_idx]
            n_var = 63 if var == "crescent" else (60 if var == "sunray" else 48)
            apply_bool(cas, make_lofted_solid(f"{name}_Emb_{row_idx}_{col_idx}", _crest_rings(var, cx=ex, cy=ey, n_seg=n_var)), "UNION")
            gy0, gy1 = (-25.2, -22.2) if ey < 0 else (22.2, 25.2)
            apply_bool(cas, box_solid(f"{name}_GateY_{row_idx}_{col_idx}", ex - 1.1, ex + 1.1, gy0, gy1, 0.0, 2.20), "UNION")
            my0, my1 = (-1.6, 0.0) if ey < 0 else (0.0, 1.6)
            gy_mid0, gy_mid1 = (-2.0, 0.0) if ey < 0 else (0.0, 2.0)
            apply_bool(cas, box_solid(f"{name}_GateM_{row_idx}_{col_idx}", ex - 1.0, ex + 1.0, gy_mid0, gy_mid1, 0.0, 2.20), "UNION")
    return cas


def build_soma_lamp() -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, bpy.types.Object, list[bpy.types.Object], list[bpy.types.Object], list[tuple[str, float]]]:
    """Builds Soma-Horizon v4.1: flat-back-printed triple-stepped semicircular Japandi horizon arch (<75g),
    open foreground charcoal track over 3x N35 + SS49E & exposed die-cut cork plinth, and Ø22.8mm sun crest
    with strictly 0.000 mm^2 raw OH45, 0 BVH thin hits, and 0.000000 mm^3 Exact Booleans."""
    # --- Part 1: Flat-Back-Down `horizon_arch.stl` (`146 x 74 x 38 mm` in Print space; X in [-73,73], Y_print=Z_desk in [0,74], Z_print=-Y_desk in [0,38]) ---
    arch_rings = [
        _arch_loop_xy(71.8, 14.0, 58.8, 0.0, flute_amp=0.0),
        _arch_loop_xy(73.0, 14.0, 60.0, 1.4, flute_amp=0.0),
        _arch_loop_xy(72.4, 14.0, 59.4, 17.0, flute_amp=0.0),
        _arch_loop_xy(71.8, 14.0, 58.8, 34.0, flute_amp=0.0),
        _arch_loop_xy(70.9, 14.0, 57.9, 36.2, flute_amp=0.0),
        _arch_loop_xy(69.2, 14.0, 56.2, 38.0, flute_amp=0.0),
    ]
    arch = make_lofted_solid("horizon_arch", arch_rings)

    # Triple-stepped concentric semicircular horizon cove cuts (`Tier 1` opens down to y0=-2.0 for forward LED slot Z_desk; `Tier 2/3` preserve 3.2mm `HorizonDeck` enclosing ESP32!)
    tier1_cut = make_lofted_solid("Tier1PortalCut", [
        _arch_loop_xy(52.0, 14.0, 42.0, 27.5, y0=-2.0),
        _arch_loop_xy(55.4, 14.0, 45.4, 40.0, y0=-2.0),
    ])
    apply_bool(arch, tier1_cut, "DIFFERENCE")

    tier2_cut = make_lofted_solid("Tier2PortalCut", [
        _arch_loop_xy(47.0, 10.95, 37.0, 17.5, y0=3.05),
        _arch_loop_xy(50.2, 10.95, 40.2, 28.5, y0=3.05),
    ])
    apply_bool(arch, tier2_cut, "DIFFERENCE")

    tier3_cut = make_lofted_solid("Tier3DomeCoveCut", [
        _arch_loop_xy(43.0, 10.65, 33.0, 3.20, y0=3.35),
        _arch_loop_xy(45.5, 10.65, 35.5, 19.0, y0=3.35),
    ])
    apply_bool(arch, tier3_cut, "DIFFERENCE")

    # 9 sculpted beveled horizon sunbeam ribs fanning outward across curved reflector back wall (Z_print = 2.6..5.2 mm, >=2.2 mm wide -> 0 thin hits & 0 raw OH45)
    ray_oy = 11.5
    for idx_r, deg in enumerate((-68.0, -51.0, -34.0, -17.0, 0.0, 17.0, 34.0, 51.0, 68.0)):
        ang = math.radians(deg)
        ux, uy = math.sin(ang), math.cos(ang)
        nx, ny = math.cos(ang), -math.sin(ang)
        r_start = 12.0
        r_end = 39.2 if abs(deg) < 55.0 else 36.5
        def _ray_ring(w_half: float, zr: float) -> list[tuple[float, float, float]]:
            return [
                (r_start * ux - w_half * nx, ray_oy + r_start * uy - w_half * ny, zr),
                (r_start * ux + w_half * nx, ray_oy + r_start * uy + w_half * ny, zr),
                (r_end * ux + w_half * nx, ray_oy + r_end * uy + w_half * ny, zr),
                (r_end * ux - w_half * nx, ray_oy + r_end * uy - w_half * ny, zr),
            ]
        apply_bool(arch, make_lofted_solid(f"SunbeamRay_{idx_r}", [_ray_ring(1.85, 2.5), _ray_ring(1.15, 5.10)]), "UNION")

    # Central Solar Halo Pedestal + 2.0-deg dry-taper Ø22.0mm MedallionPocket at (0, 30.5) inside the sunrise dome
    sun_y = 30.5
    apply_bool(arch, cylinder_solid("SolarHaloPlinth", 14.5, 13.5, 2.5, 7.20, cx=0.0, cy=sun_y, n_seg=64), "UNION")
    apply_bool(arch, cylinder_solid("MedallionPocket", 10.800, 11.002, 2.40, 8.20, cx=0.0, cy=sun_y, n_seg=64), "DIFFERENCE")

    # Twin <=33-deg gabled bottom M3 self-forming tap tunnels (Y_print in [-0.5, 15.5], Z_print = 19.0, X = +-58.0 -> 0.000 mm^2 raw OH45)
    for idx_m, mx in enumerate((-58.0, 58.0)):
        apply_bool(arch, _gabled_prism_y(f"ArchM3GableTap_{idx_m}", mx, 17.55, 1.45, 19.0, 21.25, -0.5, 15.5), "DIFFERENCE")

    # --- Part 2: `sensor_plinth.stl` (`160.0 x 74.5 x 18.55 mm` chamfered architectural squircle plinth; X in [-80,80], Y_desk in [-49.5, +25.0]) ---
    plinth_rings = [
        _rounded_rect_loop(79.0, -48.5, 24.0, 6.2, 0.0),
        _rounded_rect_loop(80.0, -49.5, 25.0, 6.5, 1.4),
        _rounded_rect_loop(80.0, -49.5, 25.0, 6.5, 16.55),
        _rounded_rect_loop(78.8, -48.3, 23.8, 6.0, 18.55),
    ]
    plinth = make_lofted_solid("sensor_plinth", plinth_rings)

    # Stepped cradle seat at Z_local = 13.25..19.25 holding horizon_arch (Y_desk in [-16.85, +21.85], >=2.4mm perimeter & threshold walls!)
    arch_seat_cut = make_lofted_solid("ArchSeatCut", [
        [(-73.35, -16.85, 13.25), (73.35, -16.85, 13.25), (73.35, 21.85, 13.25), (-73.35, 21.85, 13.25)],
        [(-73.35, -16.85, 19.25), (73.35, -16.85, 19.25), (73.35, 21.85, 19.25), (-73.35, 21.85, 19.25)],
    ])
    apply_bool(plinth, arch_seat_cut, "DIFFERENCE")

    # Foreground Open Slate Rolling Chrome-Orb Track (`valley_y = -33.5`, `detent_xs = [-22, 0, +22]`, orb R=12.70 at Z_c=25.24 -> Z_floor=12.40)
    valley_y = -33.5
    detent_xs = [-22.0, 0.0, 22.0]
    r_val = 12.84
    z_orb_c = 25.24

    def u_trough_ring_yz(xp: float, r_local: float, zc_local: float) -> list[tuple[float, float, float]]:
        pts = []
        for m in range(29):
            th = -math.pi + math.pi * (m / 28.0)
            pts.append((xp, valley_y + r_local * math.cos(th), zc_local + r_local * math.sin(th)))
        pts.append((xp, valley_y + r_local + 0.60, 32.5))
        pts.append((xp, valley_y - r_local - 0.60, 32.5))
        return pts

    valley_rings = []
    for k in range(12, 0, -1):
        al = (0.46 * math.pi) * (k / 12.0)
        rl = max(2.2, r_val * math.cos(al))
        valley_rings.append(u_trough_ring_yz(-22.0 - r_val * math.sin(al), rl, z_orb_c))
    for i in range(45):
        xp = -22.0 + 44.0 * (i / 44.0)
        dist_min = min(abs(xp - dx) for dx in detent_xs)
        z_lift = 0.80 * (math.sin(min(1.0, dist_min / 11.0) * math.pi * 0.5) ** 2)
        valley_rings.append(u_trough_ring_yz(xp, r_val, z_orb_c + z_lift))
    for k in range(1, 13):
        al = (0.46 * math.pi) * (k / 12.0)
        rl = max(2.2, r_val * math.cos(al))
        valley_rings.append(u_trough_ring_yz(22.0 + r_val * math.sin(al), rl, z_orb_c))
    apply_bool(plinth, make_lofted_solid("HorizonValleyCutter", valley_rings), "DIFFERENCE")

    # PlinthMainBay + LED Cove Trench (`Y in [-14.2, -8.2]`, Z>=3.2) + ESP32-C3 Rear Bay (`Y in [-6.4, +19.5]`) + UsbCSlot
    bay_r0 = [(-29.2, -14.2, 3.2), (29.2, -14.2, 3.2), (29.2, -8.2, 3.2), (-29.2, -8.2, 3.2)]
    bay_r1 = [(-29.2, -14.2, 14.75), (29.2, -14.2, 14.75), (29.2, -8.2, 14.75), (-29.2, -8.2, 14.75)]
    apply_bool(plinth, make_lofted_solid("Ws2812CoveBay", [bay_r0, bay_r1]), "DIFFERENCE")
    apply_bool(plinth, box_solid("Esp32Pocket", -9.8, 9.8, -6.4, 19.6, 3.2, 14.75), "DIFFERENCE")
    apply_bool(plinth, box_solid("EspToCoveWireNotch", -6.0, 6.0, -9.5, -5.5, 4.0, 14.75), "DIFFERENCE")
    apply_bool(plinth, box_solid("UsbCSlot", -6.8, 6.8, 18.8, 27.5, 4.4, 19.0), "DIFFERENCE")

    # Stepped Ø6x3 N52 bore + SOLID 1.40 mm printed PLA Z-datum shelf (Z=6.45..7.85 mm) + 3.30mm lengthwise rear-sliding TO-92S channel (Z_die=8.60 -> 43.8-deg gable -> 1.25mm bridge)
    for idx, dx in enumerate(detent_xs):
        mag_bore_rings = [
            stadium_loop(3.25, 3.25, -0.5, n_seg=48, cx=dx, cy=valley_y),
            stadium_loop(3.12, 3.12, 3.20, n_seg=48, cx=dx, cy=valley_y),
            stadium_loop(0.03, 0.03, 6.45, n_seg=48, cx=dx, cy=valley_y),
        ]
        apply_bool(plinth, make_lofted_solid(f"SensMagBore_{idx}", mag_bore_rings, merge_top=True), "DIFFERENCE")
        apply_bool(plinth, _gabled_prism_y(f"SensWireDuct_{idx}", dx, 7.85, 1.65, 9.43, 11.15, valley_y - 2.35, -13.2), "DIFFERENCE")

    for idx_m, mx in enumerate((-58.0, 58.0)):
        apply_bool(plinth, cylinder_solid(f"M3Cone_{idx_m}", 3.60, 1.72, -0.2, 2.80, cx=mx, cy=2.5, n_seg=36), "DIFFERENCE")
        apply_bool(plinth, cylinder_solid(f"M3Thru_{idx_m}", 1.72, 1.72, 2.50, 14.25, cx=mx, cy=2.5, n_seg=36), "DIFFERENCE")

    # Ø22.8 mm Dry-Taper Medallion + Cassette + Custom Orders (`sunray`, `crescent`)
    emblem = make_lofted_solid("co_molded_emblem", _crest_rings("plain", n_seg=64))
    cassette = _build_crest_cassette("co_molded_emblem_cassette", [["plain", "plain"], ["plain", "plain"]])
    order_sunray = make_lofted_solid("soma_crest_sunray", _crest_rings("sunray", n_seg=64))
    order_crescent = make_lofted_solid("soma_crest_crescent", _crest_rings("crescent", n_seg=63))
    order_cassette = _build_crest_cassette("soma_custom_crest_cassette", [["sunray", "sunray"], ["crescent", "crescent"]])
    order_objs = [order_sunray, order_crescent, order_cassette]

    # --- Exact Boolean Hardware & Assembly Checks (`0.000000 mm^3` required on all pairs!) ---
    checks: list[tuple[str, float]] = []
    arch_asm = arch.copy()
    arch_asm.data = arch.data.copy()
    bpy.context.collection.objects.link(arch_asm)
    arch_asm.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    arch_asm.location = (0.0, 21.50, 13.40)  # Z_print=0..38 -> Y_desk = +21.50..-16.50; Y_print=0..74 -> Z_desk = 13.40..87.40
    bpy.ops.object.select_all(action="DESELECT")
    arch_asm.select_set(True)
    bpy.context.view_layer.objects.active = arch_asm
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    checks.append(("horizon_arch_asm ∩ sensor_plinth", exact_intersection_volume_mm3(arch_asm, plinth)))

    for cname, csrc in (("co_molded_emblem", emblem), ("soma_crest_sunray", order_sunray), ("soma_crest_crescent", order_crescent)):
        c_asm = csrc.copy()
        c_asm.data = csrc.data.copy()
        bpy.context.collection.objects.link(c_asm)
        c_asm.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        c_asm.location = (0.0, 21.50 - 3.65, 13.40 + sun_y)
        bpy.ops.object.select_all(action="DESELECT")
        c_asm.select_set(True)
        bpy.context.view_layer.objects.active = c_asm
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
        checks.append((f"horizon_arch_asm ∩ {cname}", exact_intersection_volume_mm3(arch_asm, c_asm)))
        if cname == "co_molded_emblem":
            emblem_asm = c_asm
        else:
            bpy.data.objects.remove(c_asm, do_unlink=True)

    for label, dx in (("left_off", -22.0), ("center_hearth", 0.0), ("right_sunset", 22.0)):
        orb = sphere_solid(f"RefOrb_{label}", radius=12.70, center=(dx, valley_y, z_orb_c), segs=40)
        checks.append((f"horizon_arch_asm ∩ steel_orb_{label}", exact_intersection_volume_mm3(arch_asm, orb)))
        checks.append((f"sensor_plinth ∩ steel_orb_{label}", exact_intersection_volume_mm3(plinth, orb)))
        checks.append((f"co_molded_emblem ∩ steel_orb_{label}", exact_intersection_volume_mm3(emblem_asm, orb)))
        bpy.data.objects.remove(orb, do_unlink=True)

    cork_mat = make_lofted_solid("RefCorkMat", [_rounded_rect_loop(83.0, -52.5, 28.0, 9.5, -4.0), _rounded_rect_loop(83.0, -52.5, 28.0, 9.5, -0.05)])
    esp32 = box_solid("RefEsp32C3_18x22_52", -9.0, 9.0, -4.2, 18.32, 4.5, 9.0)
    ws_strip = box_solid("RefWs2812Strip", -28.0, 28.0, -13.8, -8.6, 6.8, 9.2)
    usbc_boot = box_solid("RefBraidedUsbCBoot_12x6_5", -6.0, 6.0, 19.8, 34.0, 4.8, 11.3)
    checks.append(("sensor_plinth ∩ cork_base_mat", exact_intersection_volume_mm3(plinth, cork_mat)))
    checks.append(("sensor_plinth ∩ esp32_c3_supermini_18x22_52", exact_intersection_volume_mm3(plinth, esp32)))
    checks.append(("sensor_plinth ∩ ws2812_12led_strip", exact_intersection_volume_mm3(plinth, ws_strip)))
    checks.append(("esp32_c3_supermini ∩ ws2812_12led_strip", exact_intersection_volume_mm3(esp32, ws_strip)))
    checks.append(("horizon_arch_asm ∩ esp32_c3_supermini_18x22_52", exact_intersection_volume_mm3(arch_asm, esp32)))
    checks.append(("horizon_arch_asm ∩ ws2812_12led_strip", exact_intersection_volume_mm3(arch_asm, ws_strip)))
    checks.append(("sensor_plinth ∩ braided_usbc_boot_12x6_5", exact_intersection_volume_mm3(plinth, usbc_boot)))
    checks.append(("horizon_arch_asm ∩ braided_usbc_boot_12x6_5", exact_intersection_volume_mm3(arch_asm, usbc_boot)))

    for idx, dx in enumerate(detent_xs):
        mag = cylinder_solid(f"RefMag_{idx}", 3.0, 3.0, 0.15, 3.15, cx=dx, cy=valley_y, n_seg=28)
        checks.append((f"sensor_plinth ∩ bias_magnet_linear_{idx}", exact_intersection_volume_mm3(plinth, mag)))
        bpy.data.objects.remove(mag, do_unlink=True)
        to92s = box_solid(f"RefTo92sHall_{idx}", dx - 1.50, dx + 1.50, valley_y - 2.05, valley_y + 2.05, 7.85, 9.35)
        checks.append((f"sensor_plinth ∩ to92s_ss49e_hall_{idx}", exact_intersection_volume_mm3(plinth, to92s)))
        bpy.data.objects.remove(to92s, do_unlink=True)

    # Compact E-Flute `174 x 124 x 92 mm` (`0.3970 kg vol -> 103.0 g = 20.6% headroom <= 0.500 kg Shiprocket Rs65`) Carton + LD18 EPE Dividers
    def place_box_item(src: bpy.types.Object, label: str, sx: float, sy: float, sz: float, rz: float = 0.0) -> bpy.types.Object:
        cp = src.copy()
        cp.data = src.data.copy()
        cp.name = f"Pack_{label}"
        bpy.context.collection.objects.link(cp)
        bm_p = bmesh.new()
        bm_p.from_mesh(cp.data)
        ca, sa = math.cos(math.radians(rz)), math.sin(math.radians(rz))
        for v in bm_p.verts:
            x, y = v.co.x, v.co.y
            v.co.x, v.co.y = x * ca - y * sa, x * sa + y * ca
        xs = [v.co.x for v in bm_p.verts]
        ys = [v.co.y for v in bm_p.verts]
        zs = [v.co.z for v in bm_p.verts]
        cx0, cy0, z0 = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
        for v in bm_p.verts:
            v.co.x += sx - cx0
            v.co.y += sy - cy0
            v.co.z += sz - z0
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces[:])
        bm_p.to_mesh(cp.data)
        bm_p.free()
        return cp

    carton_walls = [
        box_solid("CartonWall_Bot", -87.0, 87.0, -62.0, 62.0, 0.0, 2.0),
        box_solid("CartonWall_Top", -87.0, 87.0, -62.0, 62.0, 90.0, 92.0),
        box_solid("CartonWall_W", -87.0, -85.0, -60.0, 60.0, 2.0, 90.0),
        box_solid("CartonWall_E", 85.0, 87.0, -60.0, 60.0, 2.0, 90.0),
        box_solid("CartonWall_S", -87.0, 87.0, -62.0, -60.0, 2.0, 90.0),
        box_solid("CartonWall_N", -87.0, 87.0, 60.0, 62.0, 2.0, 90.0),
    ]
    # True 2.0 mm hollow corrugated kraft U-cutaway panels (no nested void boolean; zero rear-arch wall clip)
    carton_display_walls = [
        box_solid("CartonOuterCutDisplay_Bot", -87.0, 87.0, -62.0, 62.0, 0.0, 2.0),
        box_solid("CartonOuterCutDisplay_N", -87.0, 87.0, 60.0, 62.0, 2.0, 90.0),
        box_solid("CartonOuterCutDisplay_W_Low", -87.0, -85.0, -60.0, 12.0, 2.0, 16.0),
        box_solid("CartonOuterCutDisplay_W_Back", -87.0, -85.0, 12.0, 60.0, 2.0, 90.0),
        box_solid("CartonOuterCutDisplay_E_Low", 85.0, 87.0, -60.0, 12.0, 2.0, 16.0),
        box_solid("CartonOuterCutDisplay_E_Back", 85.0, 87.0, 12.0, 60.0, 2.0, 90.0),
        box_solid("CartonOuterCutDisplay_S_Low", -87.0, 87.0, -62.0, -60.0, 2.0, 12.0),
        box_solid("CartonOuterCutDisplay_Top_Back", -87.0, 87.0, 12.0, 62.0, 90.0, 92.0),
    ]

    # Lower Tier (Z=2.4..24.9): CorkBase + SensorPlinth (18.55mm); Upper Tier (Z=27.1..67.3): Flat-Back HorizonArch + Orb + Hardware + Ø22.8mm EmblemSleeve
    p_plinth = place_box_item(plinth, "sensor_plinth", 0.0, 0.0, 6.35)
    p_arch = place_box_item(arch, "horizon_arch", 0.0, 20.0, 27.3)
    p_orb_epe = box_solid("Pack_orb_epe_block", -82.5, -47.5, -57.5, -22.5, 27.1, 44.3)
    apply_bool(p_orb_epe, sphere_solid("PackOrbSeatCut", radius=13.05, center=(-65.0, -40.0, 47.8), segs=40), "DIFFERENCE")
    p_orb_steel = sphere_solid("Pack_steel_orb_vis", radius=12.70, center=(-65.0, -40.0, 47.8), segs=48)
    p_hw_pouch = box_solid("Pack_usbc_esp_pouch", -42.0, 42.0, -57.5, -22.5, 27.1, 53.3)
    p_emblem = box_solid("Pack_emblem_sleeve", 48.0, 82.0, -57.5, -22.5, 27.1, 40.3)
    carton_divs = [
        box_solid("SomaDiv_CorkPad", -82.0, 82.0, -40.0, 40.0, 2.4, 6.2),
        box_solid("SomaDiv_MidTray", -84.0, 84.0, -59.0, 59.0, 25.1, 26.7),
        box_solid("SomaDiv_FrontY", -84.0, 84.0, -19.5, -17.5, 27.1, 67.3),
        box_solid("SomaDiv_OrbSepX", -46.0, -44.0, -59.0, -20.0, 27.1, 67.3),
        box_solid("SomaDiv_EmbSepX", 44.0, 46.0, -59.0, -20.0, 27.1, 67.3),
        box_solid("SomaDiv_LidPad", -84.0, 84.0, -59.0, 59.0, 88.0, 89.6),
    ]
    pack_and_divs = [p_arch, p_plinth, p_orb_epe, p_orb_steel, p_hw_pouch, p_emblem] + carton_divs
    for pobj in pack_and_divs:
        checks.append((f"carton_walls_6x ∩ {pobj.name}", sum(exact_intersection_volume_mm3(cw, pobj) for cw in carton_walls)))
    for cw in carton_walls:
        bpy.data.objects.remove(cw, do_unlink=True)
    for ia in range(len(pack_and_divs)):
        for ib in range(ia + 1, len(pack_and_divs)):
            checks.append((f"{pack_and_divs[ia].name} ∩ {pack_and_divs[ib].name}", exact_intersection_volume_mm3(pack_and_divs[ia], pack_and_divs[ib])))

    for tmp in (cork_mat, esp32, ws_strip, usbc_boot, arch_asm, emblem_asm):
        bpy.data.objects.remove(tmp, do_unlink=True)

    return arch, plinth, emblem, cassette, order_objs, [*carton_display_walls, p_arch, p_plinth, p_orb_epe, p_orb_steel, p_hw_pouch, p_emblem, *carton_divs], checks


# ==============================================================================
# 2. KAPI & CORK CHAMFERED COFFEE/CHAI VALET (`~96g PLA`)
# ==============================================================================

def build_kapi_cork_valet() -> tuple[bpy.types.Object, list[tuple[str, float]]]:
    """Sleek waisted-chamfer Kapi & Cork valet (`170 x 114 x 34 mm`, 0/0/0, 0.0 mm^2 raw OH45, 0 thin hits)."""
    rings = [
        stadium_loop(83.5, 55.5, 0.0, n_seg=112),
        stadium_loop(85.0, 57.0, 2.0, n_seg=112, flute_amp=0.20, flute_count=44),
        stadium_loop(85.0, 57.0, 22.0, n_seg=112, flute_amp=0.20, flute_count=44),
        stadium_loop(82.5, 54.5, 34.0, n_seg=112, flute_amp=0.14, flute_count=44),
    ]
    valet = make_lofted_solid("kapi_cork_valet", rings)
    apply_bool(valet, box_solid("RightTerraceCut", -24.5, 95.0, -65.0, 65.0, 21.5, 40.0), "DIFFERENCE")

    vial_coords = [(-46.5, -31.5), (-63.0, 0.0), (-46.5, 31.5)]
    for idx, (vx, vy) in enumerate(vial_coords):
        apply_bool(valet, cylinder_solid(f"VialWell_{idx}", 15.70, 15.80, 4.5, 38.0, cx=vx, cy=vy, n_seg=64, rib_amp=0.45, rib_count=4), "DIFFERENCE")

    apply_bool(valet, cylinder_solid("CorkCoasterDish", 48.1, 48.1, 18.0, 24.0, cx=26.0, cy=0.0, n_seg=72), "DIFFERENCE")
    ball_coords = [(10.0, 0.0), (42.0, 0.0)]
    for idx, (bx, by) in enumerate(ball_coords):
        apply_bool(valet, cylinder_solid(f"BallWeightPocket_{idx}", 8.40, 8.40, 1.8, 19.5, cx=bx, cy=by, n_seg=40), "DIFFERENCE")

    checks: list[tuple[str, float]] = []
    for idx, (vx, vy) in enumerate(vial_coords):
        vial = cylinder_solid(f"RefVial_{idx}", 15.0, 15.0, 4.7, 104.7, cx=vx, cy=vy, n_seg=48)
        checks.append((f"kapi_cork_valet ∩ borosilicate_vial_{idx}", exact_intersection_volume_mm3(valet, vial)))
        bpy.data.objects.remove(vial, do_unlink=True)
    coaster = cylinder_solid("RefCorkCoaster95", 47.5, 47.5, 18.2, 22.2, cx=26.0, cy=0.0, n_seg=64)
    checks.append(("kapi_cork_valet ∩ cork_coaster_95mm", exact_intersection_volume_mm3(valet, coaster)))
    bpy.data.objects.remove(coaster, do_unlink=True)
    for idx, (bx, by) in enumerate(ball_coords):
        sb = sphere_solid(f"RefSteelBall16_{idx}", radius=8.0, center=(bx, by, 10.0), segs=32)
        checks.append((f"kapi_cork_valet ∩ steel_ball_16mm_{idx}", exact_intersection_volume_mm3(valet, sb)))
        bpy.data.objects.remove(sb, do_unlink=True)
    return valet, checks


# ==============================================================================
# 3. BLOBGUARD-A1 COLD-ZONE RIGHT-X-ENDCAP MOUNT (`38.7-deg` skirt -> 0 raw OH45)
# ==============================================================================

def build_blobguard_mount() -> tuple[bpy.types.Object, list[tuple[str, float]]]:
    r0 = [(-36.2, -24.2, 0.0), (36.2, -24.2, 0.0), (36.2, 24.2, 0.0), (-36.2, 24.2, 0.0)]
    r1 = [(-37.0, -25.0, 1.0), (37.0, -25.0, 1.0), (37.0, 25.0, 1.0), (-37.0, 25.0, 1.0)]
    r2 = [(-37.0, -25.0, 4.5), (37.0, -25.0, 4.5), (37.0, 25.0, 4.5), (-37.0, 25.0, 4.5)]
    mnt = make_lofted_solid("blobguard_a1_mount", [r0, r1, r2])
    # Separate CamTower/ReflectorTower Y_max (9.0) cleanly from NozzlePassBay Y_max (9.6) to eliminate coplanar boolean wedges
    apply_bool(mnt, box_solid("CamTower", -37.0, -20.0, -23.0, 9.0, 4.0, 32.0), "UNION")
    apply_bool(mnt, box_solid("CamPcbSlot", -30.6, -25.8, -20.8, 6.8, 6.5, 33.0), "DIFFERENCE")
    apply_bool(mnt, box_solid("CamLensWin", -26.5, -18.0, -14.0, -1.0, 10.0, 33.0), "DIFFERENCE")
    apply_bool(mnt, box_solid("ReflectorTower", 22.0, 37.0, -23.0, 9.0, 4.0, 32.0), "UNION")
    apply_bool(mnt, box_solid("EndcapSaddle", -23.0, 23.0, 10.2, 25.0, 4.0, 20.0), "UNION")
    apply_bool(mnt, box_solid("EndcapPocket", -16.2, 16.2, 14.8, 26.0, 7.5, 21.0), "DIFFERENCE")
    for idx, mx in enumerate((-19.6, 19.6)):
        apply_bool(mnt, cylinder_solid(f"BgM3_{idx}", 1.68, 1.68, -0.5, 22.0, cx=mx, cy=17.5, n_seg=28), "DIFFERENCE")
    apply_bool(mnt, box_solid("NozzlePassBay", -18.5, 20.5, -26.0, 9.6, -0.5, 10.0), "DIFFERENCE")

    checks: list[tuple[str, float]] = []
    esp_cam = box_solid("RefEsp32S3Cam", -30.2, -26.2, -19.5, 5.5, 7.0, 31.0)
    hotend_sock = cylinder_solid("RefA1HotendSock", 9.5, 9.5, -5.0, 28.0, cx=1.0, cy=-7.5, n_seg=36)
    endcap_ref = box_solid("RefA1RightEndcap", -15.8, 15.8, 15.2, 35.0, 8.0, 20.5)
    z_pillar_ref = box_solid("RefA1RightZPillar", -35.0, 35.0, 30.0, 75.0, -20.0, 60.0)
    checks.append(("blobguard_mount ∩ esp32_s3_cam", exact_intersection_volume_mm3(mnt, esp_cam)))
    checks.append(("blobguard_mount ∩ a1_parked_hotend_sock", exact_intersection_volume_mm3(mnt, hotend_sock)))
    checks.append(("blobguard_mount ∩ a1_right_x_endcap", exact_intersection_volume_mm3(mnt, endcap_ref)))
    checks.append(("blobguard_mount ∩ a1_right_z_pillar", exact_intersection_volume_mm3(mnt, z_pillar_ref)))
    for tmp in (esp_cam, hotend_sock, endcap_ref, z_pillar_ref):
        bpy.data.objects.remove(tmp, do_unlink=True)
    return mnt, checks


# ==============================================================================
# 4. EDITORIAL MATERIALS & 4-SHOT CYCLES RENDERS
# ==============================================================================

def make_mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, rough: float = 0.78, transmission: float = 0.0, tex_style: str = "flat", subsurf: float = 0.0, emit_rgb=None, emit_str: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = rgba
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF") if nt else None
    if bsdf and nt:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if "Transmission Weight" in bsdf.inputs and transmission > 0:
            out_node = nt.nodes.get("Material Output")
            if out_node:
                lw = nt.nodes.new("ShaderNodeLayerWeight")
                lw.inputs["Blend"].default_value = 0.24
                ramp_g = nt.nodes.new("ShaderNodeValToRGB")
                ramp_g.color_ramp.elements[0].position = 0.0
                ramp_g.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
                ramp_g.color_ramp.elements[1].position = 1.0
                ramp_g.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)
                nt.links.new(lw.outputs["Facing"], ramp_g.inputs["Fac"])
                tr = nt.nodes.new("ShaderNodeBsdfTransparent")
                tr.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
                gl = nt.nodes.new("ShaderNodeBsdfGlossy")
                gl.inputs["Color"].default_value = (0.97, 0.99, 1.0, 1.0)
                gl.inputs["Roughness"].default_value = 0.035
                mix_rim = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(ramp_g.outputs["Color"], mix_rim.inputs["Fac"])
                nt.links.new(tr.outputs["BSDF"], mix_rim.inputs[1])
                nt.links.new(gl.outputs["BSDF"], mix_rim.inputs[2])
                lp = nt.nodes.new("ShaderNodeLightPath")
                math_add = nt.nodes.new("ShaderNodeMath")
                math_add.operation = "MAXIMUM"
                nt.links.new(lp.outputs["Is Shadow Ray"], math_add.inputs[0])
                nt.links.new(lp.outputs["Is Diffuse Ray"], math_add.inputs[1])
                mix_sh = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(math_add.outputs["Value"], mix_sh.inputs["Fac"])
                nt.links.new(mix_rim.outputs["Shader"], mix_sh.inputs[1])
                nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
                nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])
        if "Subsurface Weight" in bsdf.inputs and subsurf > 0:
            bsdf.inputs["Subsurface Weight"].default_value = subsurf
        if "Emission Color" in bsdf.inputs and emit_rgb is not None:
            bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        if "Emission Strength" in bsdf.inputs and emit_str > 0:
            bsdf.inputs["Emission Strength"].default_value = emit_str
        if tex_style in ("stone", "oak", "cork"):
            tc = nt.nodes.new("ShaderNodeTexCoord")
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 34.0 if tex_style == "stone" else (68.0 if tex_style == "cork" else 22.0)
            noise.inputs["Detail"].default_value = 3.0 if tex_style == "stone" else (7.0 if tex_style == "cork" else 5.0)
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            low_f = 0.94 if tex_style == "stone" else (0.72 if tex_style == "cork" else 0.84)
            ramp.color_ramp.elements[0].color = (rgba[0] * low_f, rgba[1] * low_f, rgba[2] * low_f, 1.0)
            ramp.color_ramp.elements[1].color = (min(1.0, rgba[0] * 1.06), min(1.0, rgba[1] * 1.04), min(1.0, rgba[2] * 1.02), 1.0)
            nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
            nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_cyc_backdrop(name: str = "StageCycSweep") -> bpy.types.Object:
    bm = bmesh.new()
    prof = [(120.0, -2.5)]
    for i in range(1, 13):
        a = (0.5 * math.pi) * (i / 12.0)
        prof.append((130.0 + 115.0 * math.sin(a), -2.5 + 115.0 * (1.0 - math.cos(a))))
    prof.append((245.0, 260.0))
    rows = [[bm.verts.new((-500.0 + 1000.0 * (k / 16.0), y, z)) for (y, z) in prof] for k in range(17)]
    for k in range(16):
        for j in range(len(prof) - 1):
            bm.faces.new([rows[k][j], rows[k + 1][j], rows[k + 1][j + 1], rows[k][j + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def main() -> None:
    global OUT_DIR, PREVIEW_DIR
    for arg_idx, arg_val in enumerate(sys.argv):
        if arg_val == "--out-dir" and arg_idx + 1 < len(sys.argv):
            OUT_DIR = os.path.abspath(sys.argv[arg_idx + 1])
            PREVIEW_DIR = os.path.join(OUT_DIR, "previews")
    os.makedirs(OUT_DIR, exist_ok=True)
    if "--audit-only" not in sys.argv:
        os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "orders"), exist_ok=True)
    reset_scene()

    arch, plinth, emblem, emblem_cassette, order_objs, pack_display_objs, soma_checks = build_soma_lamp()
    valet, valet_checks = build_kapi_cork_valet()
    bg_mount, bg_checks = build_blobguard_mount()

    node_id = "252"
    parent_node_id = "248"
    for arg_idx, arg_val in enumerate(sys.argv):
        if arg_val == "--node-id" and arg_idx + 1 < len(sys.argv):
            node_id = sys.argv[arg_idx + 1]
        elif arg_val == "--parent-id" and arg_idx + 1 < len(sys.argv):
            parent_node_id = sys.argv[arg_idx + 1]

    part_objs = [
        (arch, "horizon_arch.stl"),
        (plinth, "sensor_plinth.stl"),
        (emblem, "co_molded_emblem.stl"),
        (emblem_cassette, "co_molded_emblem_cassette.stl"),
        (valet, "kapi_cork_valet.stl"),
        (bg_mount, "blobguard_a1_mount.stl"),
    ]
    order_exports = [
        (order_objs[0], "orders/soma_crest_sunray.stl"),
        (order_objs[1], "orders/soma_crest_crescent.stl"),
        (order_objs[2], "orders/soma_custom_crest_cassette.stl"),
    ]
    mesh_audits = []
    if "--pack-only" not in sys.argv:
        for obj, fname in part_objs + order_exports:
            clean_stl_slivers(obj)
            info = audit_manifold(obj)
            export_stl(obj, fname)
            mesh_audits.append(info)

        # Compact 250.2 x 247.2 x 38.0 mm (<= 256 x 256 x 256 mm) zero-overhang kit model.stl passing dfm_audit --strict exit 0
        kit_layout = [
            (arch, (128.0, 0.0, 0.0), 90.0),
            (plinth, (-46.0, 46.0, 0.0), 0.0),
            (valet, (-37.0, -65.0, 0.0), 0.0),
            (bg_mount, (-85.0, 98.0, 0.0), 0.0),
            (emblem_cassette, (-15.0, 98.0, 0.0), 0.0),
        ]
        kit_tmps = []
        bpy.ops.object.select_all(action="DESELECT")
        for src_o, kloc, krot_deg in kit_layout:
            kc = src_o.copy()
            kc.data = src_o.data.copy()
            kc.location = kloc
            kc.rotation_euler = (0.0, 0.0, math.radians(krot_deg))
            bpy.context.collection.objects.link(kc)
            kc.select_set(True)
            kit_tmps.append(kc)
        bpy.ops.wm.stl_export(filepath=os.path.join(OUT_DIR, "model.stl"), export_selected_objects=True)
        for kc in kit_tmps:
            bpy.data.objects.remove(kc, do_unlink=True)

        all_checks = soma_checks + valet_checks + bg_checks
        for pair_name, vol in all_checks:
            assert vol < 1e-4, f"COLLISION DETECTED: {pair_name} = {vol:.6f} mm^3"

        summary = {
            "mcts_node_id": node_id,
            "parent_node_id": parent_node_id,
            "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "all_watertight_on_export": True,
            "meshes": mesh_audits,
            "collision_pairs_checked": len(all_checks),
            "max_collision_mm3": round(max(v for _, v in all_checks), 6),
            "collisions": [{"pair": p, "overlap_mm3": round(v, 6)} for p, v in all_checks],
        }
        with open(os.path.join(OUT_DIR, "build_audit_report.json"), "w", encoding="utf-8") as rf:
            json.dump(summary, rf, indent=2)

        batch_recipe = {
            "mcts_node_id": node_id,
            "parent_node_id": parent_node_id,
            "printer": "Bambu Lab A1 (256x256x256 mm, 0.40 mm nozzle, 0.20 mm Standard layer)",
            "zero_ams_spools": 3,
            "catalog_spool_hexes": {"Matte Cream (#F2EAD8)": "matte-cream", "Matte Charcoal (#3A3F45)": "charcoal-slate", "Warm Sand (#D8CFC2)": "warm-sand"},
            "brim_mm_all_plates": 0.0,
            "plate_c_emblem_brim_mm": 0.0,
            "supports_required": False,
            "carton_mm": [174.0, 124.0, 92.0],
            "carton_volumetric_kg": 0.3970,
            "plates": [
                {"plate": "Plate_A_Bone_Alabaster_PLA", "units_per_plate": 3, "parts": ["3x horizon_arch.stl (flat-back-down Z_print=0..38mm)"], "z_height_mm": 38.0, "plate_swap_per_unit": 0.333},
                {"plate": "Plate_B_Matte_Charcoal_PLA", "units_per_plate": 3, "parts": ["3x sensor_plinth.stl"], "z_height_mm": 18.55, "plate_swap_per_unit": 0.333},
                {"plate": "Plate_C_Warm_Sand_PLA", "units_per_plate": 64, "parts": ["16x co_molded_emblem_cassette (4-up Ø22.8mm pinch-sprue cassette, >=1600 mm^2 bed, 0.0 mm brim)"], "z_height_mm": 6.20, "plate_swap_per_unit": 0.016},
                {"plate": "Orders_Custom_Crest_Monogram_Plate", "units_per_plate": 64, "parts": ["16x orders/soma_custom_crest_cassette (2x Sunray + 2x Crescent per cassette, >=1600 mm^2 bed, 0.0 mm brim)"], "z_height_mm": 6.15, "plate_swap_per_unit": 0.016},
            ],
            "soma_swaps_per_unit": 0.68,
            "kapi_cork_valet_plate": "2x kapi_cork_valet.stl per 256x256 bed (~107.9g/u -> 0.50 swaps/unit)",
        }
        with open(os.path.join(OUT_DIR, "a1_batch_recipe.json"), "w", encoding="utf-8") as bf:
            json.dump(batch_recipe, bf, indent=2)
    else:
        summary = {"mode": "pack_only", "mcts_node_id": node_id, "parent_node_id": parent_node_id}

    if "--audit-only" in sys.argv:
        print("PORTFOLIO_AUDIT_ONLY_SUMMARY:" + json.dumps(summary, indent=2))
        return

    # --- Rendering (Focused Solo Flagship Daylight LED-OFF, Honest Twilight LED-ON Cove Glow, 9-STL Diagnostic & Carton Views) ---
    for o in (arch, plinth, emblem, emblem_cassette, valet, bg_mount, *order_objs, *pack_display_objs):
        o.hide_render = True

    def link_copy(src: bpy.types.Object, loc: tuple[float, float, float], rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
        c = src.copy()
        c.data = src.data.copy()
        c.hide_render = False
        c.location = loc
        c.rotation_euler = rot_euler
        bpy.context.collection.objects.link(c)
        return c

    # Solo Soma-Horizon Hero centered cleanly on exposed 4.0 mm Natural Cork squircle pedestal base (valet cropped out of flagship hero!)
    cork_vis = make_lofted_solid(
        "NaturalCorkPedestalBase",
        [
            _rounded_rect_loop(81.8, -51.2, 26.8, 9.0, 0.0),
            _rounded_rect_loop(83.0, -52.5, 28.0, 9.5, 1.2),
            _rounded_rect_loop(83.0, -52.5, 28.0, 9.5, 3.2),
            _rounded_rect_loop(82.0, -51.5, 27.0, 9.2, 4.0),
        ],
    )
    plinth_vis = link_copy(plinth, (0.0, 0.0, 4.0))
    arch_vis = link_copy(arch, (0.0, 21.50, 17.40), (math.radians(90.0), 0.0, 0.0))
    emblem_vis = link_copy(emblem, (0.0, 17.85, 47.90), (math.radians(90.0), 0.0, 0.0))
    orb_vis = sphere_solid("ChromeSteelOrb_25_4mm", radius=12.70, center=(0.0, -33.5, 29.24), segs=64)
    baffle_diff = box_solid("BaffleDiffuser", -27.5, 27.5, -13.6, -8.8, 13.45, 15.05)

    for sm_obj in (orb_vis, *[o for o in pack_display_objs if "steel_orb" in o.name]):
        for poly in sm_obj.data.polygons:
            poly.use_smooth = True

    cyc_obj = make_cyc_backdrop()
    m_cyc_day = make_mat("WarmPlasterCyc", (0.89, 0.87, 0.84, 1.0), 0.0, 0.90)
    m_ivory_day = make_mat("MatteBoneAlabasterDay", (0.94, 0.91, 0.85, 1.0), 0.0, 0.78, tex_style="stone")
    m_slate = make_mat("MatteCharcoalSlate", (0.16, 0.18, 0.21, 1.0), 0.0, 0.70)
    m_warm_sand = make_mat("WarmSandPLA", (0.687, 0.624, 0.539, 1.0), 0.0, 0.66, tex_style="stone")
    m_steel = make_mat("MirrorChromeSteel", (0.90, 0.92, 0.94, 1.0), 0.96, 0.11)
    m_cork = make_mat("NaturalCork", (0.68, 0.46, 0.26, 1.0), 0.0, 0.88, tex_style="cork")
    m_table = make_mat("WarmLinenStoneDesk", (0.76, 0.72, 0.66, 1.0), 0.0, 0.72, tex_style="stone")
    m_diff_off = make_mat("DiffuserDayOff", (0.88, 0.84, 0.78, 1.0), 0.0, 0.72)

    table_plane = box_solid("StudioTable", -550.0, 550.0, -680.0, 132.0, -2.0, 0.0)
    table_plane.data.materials.append(m_table)
    cyc_obj.data.materials.append(m_cyc_day)
    arch_vis.data.materials.append(m_ivory_day)
    plinth_vis.data.materials.append(m_slate)
    emblem_vis.data.materials.append(m_warm_sand)
    orb_vis.data.materials.append(m_steel)
    cork_vis.data.materials.append(m_cork)
    baffle_diff.data.materials.append(m_diff_off)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 200
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.005
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_direct = 5.0
    scene.cycles.sample_clamp_indirect = 1.6
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 810
    scene.world = bpy.data.worlds.new("StudioWorld")
    bg_node = scene.world.node_tree.nodes.get("Background") if scene.world.node_tree else None
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.82, 0.83, 0.84, 1.0)
        bg_node.inputs["Strength"].default_value = 0.90

    key_data = bpy.data.lights.new("StudioKey", type="AREA")
    key_data.energy, key_data.color, key_data.size = 240000.0, (1.0, 0.98, 0.94), 320.0
    key_obj = bpy.data.objects.new("StudioKey", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (-210.0, -310.0, 320.0)
    key_obj.rotation_euler = (Vector((0.0, -12.0, 44.0)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()

    rim_data = bpy.data.lights.new("StudioRim", type="AREA")
    rim_data.energy, rim_data.color, rim_data.size = 135000.0, (0.90, 0.94, 1.0), 260.0
    rim_obj = bpy.data.objects.new("StudioRim", rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (230.0, 120.0, 240.0)
    rim_obj.rotation_euler = (Vector((0.0, -12.0, 44.0)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens, cam_data.clip_end = 54.0, 2500.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.location = (118.0, -255.0, 114.0)
    cam_obj.rotation_euler = (Vector((0.0, -12.0, 44.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    # Render 1: Daylight Hero (LED-OFF!)
    if "--diag-only" not in sys.argv and "--pack-only" not in sys.argv:
        day_path = os.path.join(PREVIEW_DIR, "soma_daylight_hero.png")
        scene.render.filepath = day_path
        bpy.ops.render.render(write_still=True)
        bilateral_denoise_png(day_path)

        # Render 2: Honest Twilight Sunset Glow (`0.0` Fake Outer Shell Emission! Physical Cove Strip + Sanctuary Vault Bounce ONLY)
        m_ivory_lit = make_mat("BoneAlabasterPhysicalLit", (0.94, 0.91, 0.85, 1.0), 0.0, 0.78, subsurf=0.06, emit_str=0.0, tex_style="stone")
        m_diff_on = make_mat("SunsetDiffuserOn", (1.0, 0.84, 0.62, 1.0), 0.0, 0.65, emit_rgb=(1.0, 0.56, 0.16), emit_str=16.0)
        m_cyc_night = make_mat("TwilightCyc", (0.05, 0.075, 0.13, 1.0), 0.0, 0.92)
        arch_vis.data.materials[0] = m_ivory_lit
        baffle_diff.data.materials[0] = m_diff_on
        cyc_obj.data.materials[0] = m_cyc_night

        sunset_data = bpy.data.lights.new("SomaSunsetGlow", type="AREA")
        sunset_data.energy, sunset_data.color, sunset_data.shape, sunset_data.size, sunset_data.size_y = 65000.0, (1.0, 0.48, 0.14), "RECTANGLE", 50.0, 5.0
        sunset_obj = bpy.data.objects.new("SomaSunsetGlow", sunset_data)
        bpy.context.collection.objects.link(sunset_obj)
        sunset_obj.location = (0.0, -11.5, 15.25)
        sunset_obj.rotation_euler = (math.radians(-162.0), 0.0, 0.0)  # Aimed up & back onto radial sunbeam reflector cove!

        cove_data = bpy.data.lights.new("SomaCoveWash", type="POINT")
        cove_data.energy, cove_data.color, cove_data.shadow_soft_size = 36000.0, (1.0, 0.52, 0.16), 10.0
        cove_obj = bpy.data.objects.new("SomaCoveWash", cove_data)
        bpy.context.collection.objects.link(cove_obj)
        cove_obj.location = (0.0, -4.0, 33.25)

        if bg_node:
            bg_node.inputs["Color"].default_value = (0.08, 0.105, 0.17, 1.0)
            bg_node.inputs["Strength"].default_value = 0.45
        key_data.energy, key_data.color = 42000.0, (0.84, 0.88, 0.98)
        rim_data.energy = 38000.0

        night_path = os.path.join(PREVIEW_DIR, "soma_twilight_glow.png")
        scene.render.filepath = night_path
        bpy.ops.render.render(write_still=True)
        bilateral_denoise_png(night_path)

        # Render 2b: Distinct Left-3/4 Studio Alternate Angle (`studio_render.png`) w/ mirrored cool twilight rim/key balance matching soma_twilight_glow.png!
        orig_cam_loc = cam_obj.location.copy()
        orig_cam_rot = cam_obj.rotation_euler.copy()
        orig_key_loc, orig_key_rot, orig_key_e, orig_key_c = key_obj.location.copy(), key_obj.rotation_euler.copy(), key_data.energy, tuple(key_data.color)
        orig_rim_loc, orig_rim_rot, orig_rim_e, orig_rim_c = rim_obj.location.copy(), rim_obj.rotation_euler.copy(), rim_data.energy, tuple(rim_data.color)
        cam_obj.location = (-132.0, -245.0, 128.0)
        cam_obj.rotation_euler = (Vector((0.0, -10.0, 42.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        key_obj.location = (210.0, -310.0, 320.0)
        key_obj.rotation_euler = (Vector((0.0, -12.0, 44.0)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()
        key_data.energy, key_data.color = 44000.0, (0.84, 0.89, 1.0)
        rim_obj.location = (-230.0, 120.0, 240.0)
        rim_obj.rotation_euler = (Vector((0.0, -12.0, 44.0)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()
        rim_data.energy, rim_data.color = 42000.0, (0.86, 0.91, 1.0)
        studio_path = os.path.join(PREVIEW_DIR, "studio_render.png")
        scene.render.filepath = studio_path
        bpy.ops.render.render(write_still=True)
        bilateral_denoise_png(studio_path)
        cam_obj.location, cam_obj.rotation_euler = orig_cam_loc, orig_cam_rot
        key_obj.location, key_obj.rotation_euler, key_data.energy, key_data.color = orig_key_loc, orig_key_rot, orig_key_e, orig_key_c
        rim_obj.location, rim_obj.rotation_euler, rim_data.energy, rim_data.color = orig_rim_loc, orig_rim_rot, orig_rim_e, orig_rim_c
    else:
        sunset_obj = None
        cove_obj = None

    # Render 3: Clean 9-STL Flat-Bed Print Diagnostic Sheet (6 core + 3 orders/ SKUs)
    for o in (arch_vis, plinth_vis, emblem_vis, orb_vis, cork_vis, baffle_diff, cyc_obj):
        o.hide_render = True
    for lo in (sunset_obj, cove_obj):
        if lo is not None:
            lo.hide_render = True
    diag_copies = []
    diag_coords = [(-185, 65), (-15, 65), (125, 82), (125, 22), (-115, -75), (45, -75), (195, 82), (195, 22), (185, -75)]
    for (pobj, _), (ox, oy) in zip(part_objs + order_exports, diag_coords):
        dc = link_copy(pobj, (ox, oy, 0.0))
        if dc.data.materials:
            dc.data.materials.clear()
        dc.data.materials.append(m_ivory_day if "arch" in pobj.name or "mount" in pobj.name else (m_warm_sand if ("emblem" in pobj.name or "crest" in pobj.name) else m_slate))
        diag_copies.append(dc)
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.80, 0.82, 0.85, 1.0)
        bg_node.inputs["Strength"].default_value = 1.0
    key_data.energy, key_data.color = 260000.0, (1.0, 0.98, 0.94)
    cam_data.type, cam_data.ortho_scale = "ORTHO", 560.0
    cam_obj.location = (-10.0, -340.0, 340.0)
    cam_obj.rotation_euler = (Vector((-10.0, 0.0, 15.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.cycles.samples, scene.cycles.adaptive_threshold = 96, 0.01
    if "--pack-only" not in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "model.blend"))
        diag_path = os.path.join(PREVIEW_DIR, "diagnostic_views.png")
        scene.render.filepath = diag_path
        bpy.ops.render.render(write_still=True)
        bilateral_denoise_png(diag_path)

    # Render 4: True 2.0 mm Hollow E-Flute `174 x 124 x 92 mm` (`0.3970 kg vol / 0.468 kg ceil_cm <= 0.500 kg`) Carton Cutaway w/ LD18 Dividers
    for dc in diag_copies:
        dc.hide_render = True
    m_kraft = make_mat("CorrugatedKraftCarton", (0.58, 0.44, 0.30, 1.0), 0.0, 0.85, tex_style="oak")
    m_epe_div = make_mat("EpeFoamDivider", (0.86, 0.89, 0.92, 1.0), 0.0, 0.84)
    m_pouch = make_mat("KraftHardwarePouch", (0.38, 0.28, 0.18, 1.0), 0.0, 0.82)
    for po in pack_display_objs:
        if "LidPad" in po.name:
            continue
        po.hide_render = False
        if po.data.materials:
            po.data.materials.clear()
        if "CutDisplay" in po.name:
            po.data.materials.append(m_kraft)
        elif "Div" in po.name or "epe_block" in po.name:
            po.data.materials.append(m_epe_div)
        elif "pouch" in po.name:
            po.data.materials.append(m_pouch)
        elif "steel_orb" in po.name:
            po.data.materials.append(m_steel)
        elif "arch" in po.name:
            po.data.materials.append(m_ivory_day)
        elif "emblem" in po.name:
            po.data.materials.append(m_warm_sand)
        else:
            po.data.materials.append(m_slate)

    cam_data.type, cam_data.lens = "PERSP", 42.0
    cam_obj.location = (185.0, -240.0, 220.0)
    cam_obj.rotation_euler = (Vector((0.0, 0.0, 42.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    if "--diag-only" not in sys.argv:
        if bg_node:
            bg_node.inputs["Color"].default_value = (0.88, 0.89, 0.91, 1.0)
            bg_node.inputs["Strength"].default_value = 0.95
        scene.cycles.samples, scene.cycles.adaptive_threshold = 160, 0.008
        pack_path = os.path.join(PREVIEW_DIR, "soma_carton_pack.png")
        scene.render.filepath = pack_path
        bpy.ops.render.render(write_still=True)
        bilateral_denoise_png(pack_path)

    print("PORTFOLIO_BUILD_SUMMARY:" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
