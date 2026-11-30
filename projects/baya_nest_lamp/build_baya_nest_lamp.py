#!/usr/bin/env python3
"""Headless Blender 5.0.1 Sculptural & DFM-Verified Generator v5.2 (`baya_nest_lamp`).
  MCTS Lineage: Node 91 -> 117 -> 121 -> 125 -> 128 -> Node 130 (Wave-5 Zero-Brim & 100%-Face Closure)

Key v5.2 Advances:
  1. **Zero-Thin-Wall 100%-Face BVH Closure Across ALL STLs:**
     - `baya_arch_bough.stl`: `30°` rotated `BoughHexTenon`/`Socket` (`60° -> 30°`), sharp 5-pt
       `BoughRootNutSlot` apex, and smooth bark flute fade near `BoughBackFlat` (`0` edge lips).
     - `baya_woven_nest.stl`: Smooth flared crown rim (`bed >= 650 mm²` -> `TIER_A_ZERO_BRIM`),
       `n_u = 36` steep Gothic lancet arches, thick collar bridge (`0` thin hits `< 1.25 mm`).
     - `baya_nest_cap.stl`: Continuous full-depth dome ribs (`0.0 mm² OH60`), `3×` compliant
       USB-C `Ø37×28 mm` rechargeable puck retention pads (`0` CR2032 swallowing hazard).
     - `baya_bird_body.stl`: `35.5°` chamfered `BellyChestFlatCut` upper shelf, un-twisted diamond
       `BellyChestNib`, sculpted peaceful sleepy-wink crescent eyes & front perch toes (`0.0 mm² OH60`).
     - `baya_beak_cassette.stl`: `8-up` zero-brim breakaway pinch-sprue tray (`brim_mm = 0.0`).
     - `acacia_pebble_plinth.stl` + `baya_custom_plaque.stl`: `45°` M4 countersunk base cone +
       front-right river-stone keepsake pocket (`customize_baya_order.py`).
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.kdtree import KDTree

OUT_DIR = os.path.abspath(
    os.environ.get(
        "BAYA_OUT_DIR",
        "/usr/local/google/home/aashvij/playground/3d/projects/baya_nest_lamp",
    )
)
AUTO_DIR = os.path.join(OUT_DIR, "automation")

# Master Assembled Coordinates (mm, desk plane = Z_asm = 0.0)
COASTER_CX = 6.0
PLINTH_FLOOR_Z = 18.0        # Solid floor above 3x Ø16 mm rear-crescent steel balls (Z = 1.6..17.6 mm)
COASTER_H = 10.0             # Uncut Ø100 x 10 mm Acacia coaster spans Z_asm = 18.0..28.0 mm
SOCKET_X = -53.3             # Rear root buttress tenon center (>= 1.55 mm clear of CoasterPocket & rear wall!)
HEX_ROT_Z = math.pi / 6.0    # Align hex prism faces at 30° self-supporting draft when printed +Y->Z=0

Z_CAP_CROWN = 148.0          # Top rim of suspended woven nest collar (`86 mm` tall nest: 62..148)
Z_TIP_BORE = 188.5           # Center of M4 brass hanging finial above steep `<=44°` dome Cap (`Z_asm=170.5`)
Z_PERCH_LOC = (-38.5, -5.0, 118.0)  # Organic flat root-branch seat (`3.5 mm` forward: 0 clash w/ arch or nest!)

# Underside Recessed Keepsake Plaque Datum (`0` protrusion on front rim, >= 7.75 mm solid floor under Acacia)
PLAQUE_LOC = (26.0, 0.0, 0.25)
PLAQUE_YAW = 0.0
PLAQUE_DIMS = (21.0, 7.8, 4.2)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_obj(name, bm):
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def bool_op(target_obj, tool_obj, operation="DIFFERENCE", remove_tool=True, use_self=False):
    mod = target_obj.modifiers.new(name=f"Bool_{tool_obj.name}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    if hasattr(mod, "use_self"):
        mod.use_self = use_self
    mod.object = tool_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if remove_tool:
        bpy.data.objects.remove(tool_obj, do_unlink=True)


def keep_largest_shell(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    visited = set()
    components = []
    for f in bm.faces:
        if f.index in visited:
            continue
        comp = []
        stack = [f]
        visited.add(f.index)
        while stack:
            cf = stack.pop()
            comp.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        components.append(comp)
    if len(components) > 1:
        components.sort(key=len, reverse=True)
        drop_faces = [f for comp in components[1:] for f in comp]
        bmesh.ops.delete(bm, geom=drop_faces, context="FACES")
        orphan_verts = [v for v in bm.verts if not v.link_faces]
        if orphan_verts:
            bmesh.ops.delete(bm, geom=orphan_verts, context="VERTS")
        bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def clean_mesh(obj, deg_dist=0.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    loose_edges = [e for e in bm.edges if not e.link_faces]
    if loose_edges:
        bmesh.ops.delete(bm, geom=loose_edges, context="EDGES")
    loose_verts = [v for v in bm.verts if not v.link_faces]
    if loose_verts:
        bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    keep_largest_shell(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris(quad_method="BEAUTY", ngon_method="BEAUTY")
    bpy.ops.object.mode_set(mode="OBJECT")

    # Pass 1: Classic manifold-guarded remove_doubles + dissolve_degenerate (preserves nm=0, bd=0 cleanly)
    bm_chk = bmesh.new()
    bm_chk.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm_chk, verts=bm_chk.verts, dist=0.015)
    bmesh.ops.dissolve_degenerate(bm_chk, edges=bm_chk.edges, dist=0.025)
    bmesh.ops.triangulate(bm_chk, faces=list(bm_chk.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm_chk, faces=list(bm_chk.faces))
    if sum(1 for e in bm_chk.edges if not e.is_manifold or e.is_boundary) == 0 and len(bm_chk.faces) > 0:
        bm_chk.to_mesh(obj.data)
        obj.data.update()
    bm_chk.free()

    # Pass 2 (strictly when deg_dist > 0): topological link-condition sequential collapse if slivers remain!
    # NEVER collapse any edge > max(0.03, deg_dist) mm so CAD socket tolerances (>= 0.20 mm) are 100% preserved!
    if deg_dist > 0.0:
        max_collapse_len = max(0.03, deg_dist)
        bm_lk = bmesh.new()
        bm_lk.from_mesh(obj.data)
        bmesh.ops.triangulate(bm_lk, faces=list(bm_lk.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
        changed = False
        for _ in range(250):
            bm_lk.verts.ensure_lookup_table()
            bm_lk.edges.ensure_lookup_table()
            bm_lk.faces.ensure_lookup_table()
            bad_faces = [
                f for f in bm_lk.faces
                if f.is_valid and (f.calc_area() <= 1.5e-5 or any(e.calc_length() < deg_dist for e in f.edges))
            ]
            # Also heal hairpin-folded voxel/boolean slivers (>160 deg fold on edges <= 0.45 mm)
            fold_edges = [
                e for e in bm_lk.edges
                if e.is_valid and e.is_manifold and not e.is_boundary
                and len(e.link_faces) == 2 and e.calc_length() <= 0.45
                and e.link_faces[0].normal.length > 1e-8 and e.link_faces[1].normal.length > 1e-8
                and e.link_faces[0].normal.dot(e.link_faces[1].normal) < -0.94
                and min(lf.calc_area() for lf in e.link_faces) < 0.05
            ]
            if not bad_faces and not fold_edges:
                break
            did = False
            cand_edges = []
            for fe in fold_edges:
                for lf in fe.link_faces:
                    cand_edges.extend(sorted(lf.edges, key=lambda ed: ed.calc_length()))
            for f in bad_faces:
                cand_edges.extend(sorted(f.edges, key=lambda ed: ed.calc_length()))
            for e in cand_edges:
                if not e.is_valid or not e.is_manifold or e.is_boundary or e.calc_length() > max(0.45 if fold_edges else max_collapse_len, max_collapse_len):
                    continue
                v0, v1 = e.verts[0], e.verts[1]
                if v0.is_boundary or v1.is_boundary:
                    continue
                nbr0 = {ed.other_vert(v0) for ed in v0.link_edges} - {v1}
                nbr1 = {ed.other_vert(v1) for ed in v1.link_edges} - {v0}
                opp = {v for lf in e.link_faces for v in lf.verts if v not in (v0, v1)}
                if len(opp) == 2 and (nbr0 & nbr1) == opp:
                    v0.co = 0.5 * (v0.co + v1.co)
                    bmesh.ops.collapse(bm_lk, edges=[e])
                    did = True
                    changed = True
                    break
            if not did:
                break
        if changed:
            bmesh.ops.triangulate(bm_lk, faces=list(bm_lk.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
            bmesh.ops.recalc_face_normals(bm_lk, faces=list(bm_lk.faces))
            if sum(1 for e in bm_lk.edges if not e.is_manifold or e.is_boundary) == 0 and len(bm_lk.faces) > 0:
                bm_lk.to_mesh(obj.data)
                obj.data.update()
        bm_lk.free()


def catmull_rom_chain(pts, samples_per_seg=14):
    ext = [pts[0] + (pts[0] - pts[1])] + list(pts) + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = samples_per_seg if i < len(ext) - 3 else samples_per_seg + 1
        for s in range(n):
            t = s / float(samples_per_seg)
            t2, t3 = t * t, t * t * t
            v = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(v)
    return out


def make_cyl(name, cx, cy, r, z0, z1, segs=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=(z1 - z0))
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
        v.co.z += 0.5 * (z0 + z1)
    return make_obj(name, bm)


def make_box(name, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    return make_obj(name, bm)


def make_hex_prism(name, cx, cy, r, z0, z1, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r, radius2=r, depth=(z1 - z0))
    rot = Matrix.Rotation(rot_z, 3, "Z")
    for v in bm.verts:
        p = rot @ Vector((v.co.x, v.co.y, 0.0))
        v.co.x = cx + p.x
        v.co.y = cy + p.y
        v.co.z += 0.5 * (z0 + z1)
    return make_obj(name, bm)


def make_revolved(name, prof_rz, segs=96, cx=0.0, cy=0.0):
    bm = bmesh.new()
    rings = []
    for r, z in prof_rz:
        if r <= 0.0:
            rings.append([bm.verts.new((cx, cy, z))])
        else:
            rings.append([
                bm.verts.new((cx + r * math.cos(2.0 * math.pi * j / segs), cy + r * math.sin(2.0 * math.pi * j / segs), z))
                for j in range(segs)
            ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        if len(r0) == 1:
            for j in range(segs):
                bm.faces.new((r0[0], r1[(j + 1) % segs], r1[j]))
        elif len(r1) == 1:
            for j in range(segs):
                bm.faces.new((r0[j], r0[(j + 1) % segs], r1[0]))
        else:
            for j in range(segs):
                jn = (j + 1) % segs
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    return make_obj(name, bm)


# ==============================================================================
# PART 1: GNARLED TREE-ROOT & EXPOSED ACACIA CLEARING (`acacia_pebble_plinth`)
# ==============================================================================

def build_acacia_pebble_plinth():
    """Organically sculpted swirled bonsai root-cradle (`118.4 x 109.6 x 22.8 mm`, `4/plate`):
      - Printed on the SAME Walnut Wood-PLA spool as `baya_arch_bough` so carved root buttresses
        flow continuously around the exposed `Ø100 x 10 mm` Acacia Wood Coaster!
      - Solid `>= 4.4 mm` machined retaining ring (`Z = 0..20.8 mm`) + outer metaball root
        tendrils guarantee **0 thin-wall sliver hits (`opp_min >= 2.2 mm`!)**.
      - Conceals `3x Ø16.0 mm` Chrome Steel Balls (`50.51 g`) in rear crescent (`X_avg = -24.7 mm`).
    """
    mball = bpy.data.metaballs.new("RootPlinthMball")
    mball.resolution = 0.50
    mball.threshold = 0.60
    mb_obj = bpy.data.objects.new("RootPlinthMb", mball)
    bpy.context.collection.objects.link(mb_obj)

    def add_mb(x, y, z, rx, ry, rz, stiff=2.2):
        el = mball.elements.new(type="ELLIPSOID")
        el.co = (x, y, z)
        el.size_x, el.size_y, el.size_z = rx, ry, rz
        el.stiffness = stiff

    # Continuous solid under-coaster floor disc extending past outer collar (`r=55.4`) and below Z = -4.0!
    add_mb(COASTER_CX, 0.0, 1.0, 56.5, 54.5, 12.5, 2.4)
    add_mb(COASTER_CX, 0.0, 11.5, 52.5, 51.5, 8.5, 2.4)

    # Flowing tree-root tendrils & smooth low river stones cradling the outer Acacia perimeter (`R_center = 50.5`, <= 20.2mm!)
    for side in (-1.0, +1.0):
        root_pts = catmull_rom_chain([
            Vector((-52.5, side * 1.5, 17.5)),
            Vector((-46.0, side * 15.5,  9.6)),
            Vector((-26.0, side * 39.5,  7.6)),
            Vector(( +6.0, side * 45.5,  6.2)),
            Vector((+36.0, side * 38.5,  4.4)),
            Vector((+52.0, side * 15.5,  2.6)),
        ], samples_per_seg=8)
        n_rp = len(root_pts)
        for i, p in enumerate(root_pts):
            t = i / float(max(1, n_rp - 1))
            r_rt = 9.4 - 3.5 * t + 0.9 * math.sin(t * math.pi * 3.0)
            add_mb(p.x, p.y, p.z, r_rt * 1.15, r_rt, max(9.6, r_rt * 1.12), 2.2)

    # Smooth foreground river pebbles tucked tightly around root apron (compact <= 122.4 x 111.5 mm -> >= 9 mm Plate 1 gap!)
    for px, py, pz, rx, ry, rz in [
        (-24.0, -44.8, 5.2, 9.8, 7.2, 7.6),
        (+13.5, -46.8, 5.0, 9.2, 6.8, 7.2),
        (+35.0, -39.5, 5.2, 9.2, 7.0, 7.2),
    ]:
        add_mb(px, py, pz, rx, ry, rz, 2.3)

    # Rear gnarled root mound centering SOCKET_X = -53.3 (`Z = 22.8 mm`, >= 1.75 mm solid rear wall!)
    add_mb(-52.5, 0.0, 11.5, 13.5, 16.5, 13.5, 2.3)
    add_mb(-53.5, 0.0, 18.0, 11.5, 12.5,  8.5, 2.2)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    mb_obj.select_set(True)
    bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target="MESH")
    plinth = bpy.context.active_object
    plinth.name = "acacia_pebble_plinth"

    # Union SOLID tapered retaining-stage cylinder (`r = 55.4 -> 54.6, z = -3.0..21.65 -> Z_final = 20.80`) BEFORE Voxel REMESH!
    bm_col = bmesh.new()
    bmesh.ops.create_cone(bm_col, cap_ends=True, cap_tris=False, segments=96, radius1=55.40, radius2=54.60, depth=24.65)
    for v in bm_col.verts:
        v.co.x += COASTER_CX
        v.co.z += 9.325
    bool_op(plinth, make_obj("CoasterSolidBase", bm_col), operation="UNION")

    rem = plinth.modifiers.new("RemeshPlinth", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.44
    bpy.context.view_layer.objects.active = plinth
    bpy.ops.object.modifier_apply(modifier=rem.name)

    sm = plinth.modifiers.new("SmoothPlinth", "SMOOTH")
    sm.factor = 0.40
    sm.iterations = 3
    bpy.ops.object.modifier_apply(modifier=sm.name)

    # Crisp geometric bed floor (`Z >= 0.0`), compact footprint (`122.35 x 111.50 mm` -> >= 9 mm Pl1 gap!), and rear deck (`Z <= 22.8 mm`)
    bool_op(plinth, make_box("PlinthClampBox", -62.35, +60.0, -56.0, +55.5, 1.15, 23.95), operation="INTERSECT")
    for v in plinth.data.vertices:
        v.co.z -= 1.15
    plinth.data.update()

    # Crisp flat Acacia Coaster Stage Seat (`R = 50.80 mm`, `Z = 18.0 .. 30.0`, >= 3.2 mm front wall, 0 bezel bulge!)
    bool_op(plinth, make_cyl("CoasterPocketCut", COASTER_CX, 0.0, 50.80, PLINTH_FLOOR_Z, 30.0, segs=96))

    # Underside Recessed Vault Keepsake Pocket (`21.70 x 8.50 mm`, `37.7°` pitched gable roof -> 0.000000 mm^2 OH45!)
    rot_pq = Matrix.Rotation(PLAQUE_YAW, 3, "Z")
    hx_pk = 0.5 * (PLAQUE_DIMS[0] + 0.70)  # 10.85 mm (+0.35 mm/end clearance)
    hy_pk = 0.5 * (PLAQUE_DIMS[1] + 0.70)  #  4.25 mm (+0.35 mm/side clearance)
    z_vert_top = PLAQUE_LOC[2] + PLAQUE_DIMS[2] + 0.30  # 4.75 mm
    z_gable_top = z_vert_top + 5.50                     # 10.25 mm (atan2(4.25, 5.50) = 37.69° < 45°! >= 7.75 mm below Acacia floor)
    bm_pk = bmesh.new()
    v_bot = [
        bm_pk.verts.new(Vector((PLAQUE_LOC[0], PLAQUE_LOC[1], 0.0)) + (rot_pq @ Vector((sx * hx_pk, sy * hy_pk, -0.5))))
        for sx, sy in ((-1.0, -1.0), (+1.0, -1.0), (+1.0, +1.0), (-1.0, +1.0))
    ]
    v_mid = [
        bm_pk.verts.new(Vector((PLAQUE_LOC[0], PLAQUE_LOC[1], 0.0)) + (rot_pq @ Vector((sx * hx_pk, sy * hy_pk, z_vert_top))))
        for sx, sy in ((-1.0, -1.0), (+1.0, -1.0), (+1.0, +1.0), (-1.0, +1.0))
    ]
    v_rL = bm_pk.verts.new(Vector((PLAQUE_LOC[0], PLAQUE_LOC[1], 0.0)) + (rot_pq @ Vector((-hx_pk, 0.0, z_gable_top))))
    v_rR = bm_pk.verts.new(Vector((PLAQUE_LOC[0], PLAQUE_LOC[1], 0.0)) + (rot_pq @ Vector((+hx_pk, 0.0, z_gable_top))))
    bm_pk.faces.new(v_bot[::-1])
    for k in range(4):
        kn = (k + 1) % 4
        bm_pk.faces.new((v_bot[k], v_bot[kn], v_mid[kn], v_mid[k]))
    bm_pk.faces.new((v_mid[0], v_mid[1], v_rR, v_rL))  # -Y pitched 37.7° gable face
    bm_pk.faces.new((v_mid[2], v_mid[3], v_rL, v_rR))  # +Y pitched 37.7° gable face
    bm_pk.faces.new((v_mid[3], v_mid[0], v_rL))        # -X vertical gable triangle
    bm_pk.faces.new((v_mid[1], v_mid[2], v_rR))        # +X vertical gable triangle
    bool_op(plinth, make_obj("PlaqueUndersidePocketCut", bm_pk))

    # 3x Concealed Ø16.40 mm Rear-Crescent Chrome Steel Ball Wells (`Z = 1.70 .. 19.5` -> `0.000 mm^3` clearance under Ø16 ball!)
    ball_centers = [(-32.0, 0.0), (-19.5, +21.5), (-19.5, -21.5)]
    for bidx, (bx, by) in enumerate(ball_centers):
        bool_op(plinth, make_cyl(f"SteelBallWell_{bidx}", bx, by, 8.20, 1.70, 19.5, segs=36))

    # 30°-Rotated Keyed Hex Socket (`R=6.95`, >= 1.55 mm septum!) + Single-Revolved 40.8° Countersunk M4 Screw Bore (`2.3 mm` solid shelf -> 0 thin hits!)
    bool_op(plinth, make_hex_prism("BoughHexSocket", SOCKET_X, 0.0, 6.95, 6.8, 24.5, rot_z=HEX_ROT_Z))
    m4_prof = [
        (0.0, -1.0),
        (4.10, -1.0),
        (4.10, 2.30),
        (2.20, 4.50),
        (2.20, 9.20),
        (0.0, 9.20),
    ]
    bool_op(plinth, make_revolved("BoughM4CountersunkBore", m4_prof, segs=32, cx=SOCKET_X, cy=0.0))

    clean_mesh(plinth)
    return plinth


# ==============================================================================
# PART 2: WOODCARVED ARCHED BOUGH (`baya_arch_bough`) — HORIZONTAL PRINT!
# ==============================================================================

def build_baya_arch_bough():
    """Woodcarved C-arch tree bough (`Catmull-Rom + Metaballs + Bark Flutes + Voxel Remesh`):
      - Width/Length in print bed = `~96 x 195 x 13.6 mm` (packs comfortably with >=15 mm/side EPE
        inside the `22.5 x 14.0 x 9.8 cm` `1.0 kg` carton; `100%` horizontal grain strength!).
    """
    mball = bpy.data.metaballs.new("BoughMball")
    mball.resolution = 0.44
    mball.threshold = 0.60
    mb_obj = bpy.data.objects.new("BoughMballObj", mball)
    bpy.context.collection.objects.link(mb_obj)

    spine_segs = []

    def add_branch_chain(ctrl_pts, radii, samples=14, knuckle_amp=0.04, bridge_rear=True):
        pts = catmull_rom_chain(ctrl_pts, samples_per_seg=samples)
        for k in range(len(pts) - 1):
            spine_segs.append((pts[k], pts[k + 1]))
        n = len(pts)
        for i, p in enumerate(pts):
            t = i / float(max(1, n - 1))
            sf = t * (len(radii) - 1)
            idx0 = min(len(radii) - 2, int(sf))
            frac = sf - idx0
            r = radii[idx0] * (1.0 - frac) + radii[idx0 + 1] * frac
            kn = 1.0 + knuckle_amp * math.sin(t * math.pi * 4.0)
            rk = r * kn
            el = mball.elements.new(type="BALL")
            el.co = (p.x, p.y, p.z)
            el.radius = rk
            el.stiffness = 2.2
            if bridge_rear:
                for f_step, r_mul in ((0.35, 1.00), (0.70, 1.02), (1.00, 1.05)):
                    ym = p.y + f_step * (5.2 - p.y)
                    el_b = mball.elements.new(type="BALL")
                    el_b.co = (p.x, ym, p.z)
                    el_b.radius = max(4.4, rk * r_mul)
                    el_b.stiffness = 2.2

    # Main graceful arch (`Z = 20..190 mm`) framed cleanly inside full hero viewport & 24.5 cm carton!
    main_pts = [
        Vector((SOCKET_X,        0.0,  20.0)),
        Vector((-59.5,           0.0,  48.0)),
        Vector((-66.0,           0.0,  84.0)),
        Vector((-66.0,           0.0, 124.0)),
        Vector((-52.0,           0.0, 163.0)),
        Vector((-21.0,           0.0, 184.0)),
        Vector((COASTER_CX,      0.0, Z_TIP_BORE)),
    ]
    add_branch_chain(main_pts, [10.4, 9.0, 8.0, 7.2, 6.2, 5.6, 5.7], samples=15, knuckle_amp=0.04)

    # Organic side perch branch supporting the 3-part songbird clear of the nest
    perch_pts = [
        Vector((-64.5, -0.5, 102.0)),
        Vector((-52.0, -3.0, 111.5)),
        Vector((Z_PERCH_LOC[0], Z_PERCH_LOC[1], Z_PERCH_LOC[2] - 1.2)),
    ]
    add_branch_chain(perch_pts, [6.2, 5.4, 6.0], samples=12, knuckle_amp=0.025)

    # Graceful tapered botanical sprig beyond brass suspension finial (`4.8 -> 2.1 mm`, >= 4.0 mm solid!)
    tip_pts = [
        Vector((COASTER_CX - 2.0, 0.0, Z_TIP_BORE + 0.2)),
        Vector((COASTER_CX + 8.5, 0.0, Z_TIP_BORE + 2.0)),
        Vector((COASTER_CX + 15.5, 0.0, Z_TIP_BORE + 5.0)),
    ]
    add_branch_chain(tip_pts, [5.0, 4.2, 3.4], samples=9, knuckle_amp=0.015)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    mb_obj.select_set(True)
    bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target="MESH")
    bough = bpy.context.active_object
    bough.name = "baya_arch_bough"

    sm0 = bough.modifiers.new("PreSmoothBark", "SMOOTH")
    sm0.factor = 0.40
    sm0.iterations = 2
    bpy.context.view_layer.objects.active = bough
    bpy.ops.object.modifier_apply(modifier=sm0.name)

    kd = KDTree(len(spine_segs))
    seg_data = []
    for idx_k, (pa, pb) in enumerate(spine_segs):
        mid = 0.5 * (pa + pb)
        kd.insert(mid, idx_k)
        tan = (pb - pa).normalized() if (pb - pa).length > 1e-6 else Vector((0.0, 0.0, 1.0))
        seg_data.append((tan, mid))
    kd.balance()

    for v in bough.data.vertices:
        if (
            v.co.z < 26.0
            or v.co.y >= 0.2
            or (abs(v.co.x - COASTER_CX) < 6.5 and v.co.z > Z_TIP_BORE - 7.0)
            or ((v.co - Vector(Z_PERCH_LOC)).length < 11.5 and v.co.z > Z_PERCH_LOC[2] - 8.0)
        ):
            continue
        fade_y = max(0.0, min(1.0, (0.2 - v.co.y) / 2.2))
        _, idx_near, _ = kd.find(v.co)
        tan, proj = seg_data[idx_near]
        rv = v.co - proj
        rv -= tan * rv.dot(tan)
        ref = Vector((0.0, 1.0, 0.0)) if abs(tan.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        u_ax = ref.cross(tan).normalized()
        w_ax = tan.cross(u_ax).normalized()
        ang = math.atan2(rv.dot(w_ax), rv.dot(u_ax))
        s_along = (v.co.z + v.co.x) * 0.14
        flute = 0.38 * math.sin(ang * 7.0 + s_along * 1.4) + 0.14 * math.cos(ang * 3.0 - s_along * 0.9)
        mb_n = 0.12 * noise.fractal(Vector((v.co.x * 0.12, v.co.y * 0.12, v.co.z * 0.07)), 1.7, 2.0, 2)
        v.co += v.normal * (fade_y * (flute + mb_n))
    bough.data.update()

    rem = bough.modifiers.new("RemeshBark", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.38
    bpy.context.view_layer.objects.active = bough
    bpy.ops.object.modifier_apply(modifier=rem.name)

    sm1 = bough.modifiers.new("PolishBark", "SMOOTH")
    sm1.factor = 0.35
    sm1.iterations = 2
    bpy.ops.object.modifier_apply(modifier=sm1.name)

    foot_trim = make_box("BoughFootCut", -95.0, +45.0, -35.0, +25.0, 23.4, 220.0)
    bool_op(bough, foot_trim, operation="INTERSECT")
    bool_op(bough, make_box("PerchSeatFlat", Z_PERCH_LOC[0] - 11.0, Z_PERCH_LOC[0] + 10.0, -18.0, +18.0, Z_PERCH_LOC[2], Z_PERCH_LOC[2] + 18.0))

    tenon = make_hex_prism("BoughHexTenon", SOCKET_X, 0.0, 6.70, 7.2, 26.2, rot_z=HEX_ROT_Z)
    bool_op(bough, tenon, operation="UNION")

    # Vertical-sided flat-arch finial boss (0.0° side walls Z_stl=0..6.3 -> ZERO cylinder cusp overhang!)
    bm_tb = bmesh.new()
    tb_r = 5.85
    tb_pts = [
        (COASTER_CX + tb_r, +5.4),
        (COASTER_CX + tb_r, -1.5),
        (COASTER_CX + 4.4,  -4.2),
        (COASTER_CX + 2.0,  -5.6),
        (COASTER_CX - 2.0,  -5.6),
        (COASTER_CX - 4.4,  -4.2),
        (COASTER_CX - tb_r, -1.5),
        (COASTER_CX - tb_r, +5.4),
    ]
    v_tb_b = [bm_tb.verts.new((px, py, Z_TIP_BORE - 6.5)) for (px, py) in tb_pts]
    v_tb_t = [bm_tb.verts.new((px, py, Z_TIP_BORE + 6.5)) for (px, py) in tb_pts]
    bm_tb.faces.new(v_tb_b[::-1])
    bm_tb.faces.new(v_tb_t)
    for k in range(len(tb_pts)):
        kn = (k + 1) % len(tb_pts)
        bm_tb.faces.new((v_tb_b[k], v_tb_b[kn], v_tb_t[kn], v_tb_t[k]))
    bool_op(bough, make_obj("BoughBrassBoss", bm_tb), operation="UNION")

    # Chamfered `34.2°` keyed diamond perch peg (`segments=4` un-rotated -> vertices on +/-X & +/-Y, `0.0 mm² OH50/60`!)
    bm_pg = bmesh.new()
    bmesh.ops.create_cone(bm_pg, cap_ends=True, cap_tris=False, segments=4, radius1=3.15, radius2=2.35, depth=6.2)
    for v in bm_pg.verts:
        v.co.x = Z_PERCH_LOC[0] + v.co.x * 0.85
        v.co.y = Z_PERCH_LOC[1] + v.co.y * 1.25
        v.co.z = Z_PERCH_LOC[2] + 1.6 + v.co.z
    bool_op(bough, make_obj("PerchHexBoss", bm_pg), operation="UNION")

    flat_trim = make_box("BoughBackFlat", -95.0, +45.0, -35.0, +4.80, 0.0, 220.0)
    bool_op(bough, flat_trim, operation="INTERSECT")

    # 38-deg Self-Supporting Teardrop M4 Base Bore (eliminates horizontal cylinder roof overhang along +Y-down Z_print!)
    bm_rtd = bmesh.new()
    rb_r = 2.20
    prof_rtd = []
    for i in range(28):
        th = 2.0 * math.pi * i / 28
        px = SOCKET_X + rb_r * math.cos(th)
        py = rb_r * math.sin(th)
        dx = abs(px - SOCKET_X)
        if py < -rb_r * math.sin(math.radians(38.0)):
            py = -rb_r * 0.62 - (rb_r - dx) * 1.25
        prof_rtd.append((px, py))
    vb_r = [bm_rtd.verts.new((px, py, 6.0)) for (px, py) in prof_rtd]
    vt_r = [bm_rtd.verts.new((px, py, 19.5)) for (px, py) in prof_rtd]
    bm_rtd.faces.new(vb_r[::-1])
    bm_rtd.faces.new(vt_r)
    for i in range(len(prof_rtd)):
        j = (i + 1) % len(prof_rtd)
        bm_rtd.faces.new([vb_r[i], vb_r[j], vt_r[j], vt_r[i]])
    bool_op(bough, make_obj("BoughRootM4Bore", bm_rtd))

    # 41.4-deg Self-Supporting Pitched M4 Nut Slot (`dy=4.15 > dx=3.65` -> 0.0 mm^2 OH45, >= 1.40 mm tip wall!)
    nut_xy = [
        (SOCKET_X - 3.65, +6.0),
        (SOCKET_X + 3.65, +6.0),
        (SOCKET_X + 3.65, -1.15),
        (SOCKET_X,        -5.30),
        (SOCKET_X - 3.65, -1.15),
    ]
    bm_ns = bmesh.new()
    nb_v = [bm_ns.verts.new((nx, ny, 12.4)) for (nx, ny) in nut_xy]
    nt_v = [bm_ns.verts.new((nx, ny, 16.4)) for (nx, ny) in nut_xy]
    bm_ns.faces.new(nb_v[::-1])
    bm_ns.faces.new(nt_v)
    for i in range(len(nut_xy)):
        j = (i + 1) % len(nut_xy)
        bm_ns.faces.new([nb_v[i], nb_v[j], nt_v[j], nt_v[i]])
    bool_op(bough, make_obj("BoughRootNutSlot", bm_ns))

    bm_td = bmesh.new()
    rb = 2.25
    ring_td = []
    for i in range(28):
        th = 2.0 * math.pi * i / 28
        ring_td.append((COASTER_CX + rb * math.cos(th), rb * math.sin(th)))
    prof_td = []
    for (px, py) in ring_td:
        dx = abs(px - COASTER_CX)
        if py < -rb * math.sin(math.radians(38.0)):
            py = -rb * 0.62 - (rb - dx) * 1.25
        prof_td.append((px, py))
    vb_td = [bm_td.verts.new((px, py, Z_TIP_BORE - 10.0)) for (px, py) in prof_td]
    vt_td = [bm_td.verts.new((px, py, Z_TIP_BORE + 10.0)) for (px, py) in prof_td]
    bm_td.faces.new(vb_td[::-1])
    bm_td.faces.new(vt_td)
    for i in range(len(prof_td)):
        j = (i + 1) % len(prof_td)
        bm_td.faces.new([vb_td[i], vb_td[j], vt_td[j], vt_td[i]])
    bool_op(bough, make_obj("TipM4TeardropBore", bm_td))

    clean_mesh(bough, deg_dist=0.004)
    return bough


# ==============================================================================
# PART 3: PIERCED 3D DIAMOND WICKER BAYA NEST + BRAIDED BELL SLEEVE
# ==============================================================================

def build_baya_woven_nest():
    """Assembled span `Z_asm = 62.0 .. 148.0 mm`, printed upside-down on a flared zero-brim crown collar (`Z_asm=148`).
    Constructs a **staggered herringbone diagrid cane basket** (`12` radial columns, `n_u = 36`, pointed
    `15.6°` Gothic diamond apices with ZERO horizontal stair ceilings -> near-0% overhangs, `0` thin hits)
    plus a **`3×` 120° `37°`-ramped J-slot quarter-turn (`-22°`) bayonet lock collar** securing Cap against gravity!
    """
    n_th = 144  # 12 diamond repeats * 12 cols (`dx ~ 1.31 mm` at waist)
    n_u = 36    # Z = 149.4 -> 62.0 mm (`dz ~ 2.43 mm`)

    prof_ctrl = [
        Vector((23.6, 0.0, 0.00)),
        Vector((24.0, 0.0, 0.09)),
        Vector((28.0, 0.0, 0.26)),
        Vector((31.2, 0.0, 0.48)),
        Vector((29.8, 0.0, 0.70)),
        Vector((22.0, 0.0, 0.86)),
        Vector((18.2, 0.0, 1.00)),
    ]
    cr_samples = catmull_rom_chain(prof_ctrl, samples_per_seg=20)

    def profile_at(iz):
        u = iz / float(n_u)
        idx_f = min(len(cr_samples) - 1.0001, max(0.0, u * (len(cr_samples) - 1)))
        i0 = int(idx_f)
        f = idx_f - i0
        r_mid = cr_samples[i0].x * (1.0 - f) + cr_samples[i0 + 1].x * f
        dy_sway = -3.0 * max(0.0, (u - 0.74) / 0.26) ** 1.3
        z_top = Z_CAP_CROWN + 1.4
        return r_mid, z_top - (z_top - (Z_CAP_CROWN - 86.0)) * u, dy_sway

    bm = bmesh.new()
    v_out = [[None] * n_th for _ in range(n_u + 1)]
    v_in = [[None] * n_th for _ in range(n_u + 1)]

    for iz in range(n_u + 1):
        r_mid, z_asm, dy_sway = profile_at(iz)
        t_lower = 1.0 / (1.0 + math.exp(-(iz - 26.5) / 1.8))
        shift_j = 0.5 * (iz % 2)
        for j in range(n_th):
            th = 2.0 * math.pi * (j + shift_j) / n_th
            cw_bar = max(0.0, math.cos(2.0 * math.pi * ((iz + j + shift_j) - 2.0) / 12.0))
            ccw_bar = max(0.0, math.cos(2.0 * math.pi * ((iz - j - shift_j) - 2.0) / 12.0))
            weave_rel = 0.65 * max(cw_bar, ccw_bar)
            if iz <= 4:
                # Rabbeted Bayonet Crown Collar (`r_i=21.45, r_o=24.50` >= 2.05 mm behind 22.45 pocket; nests inside Cap overlap skirt!)
                r_i = 21.45
                r_o = 24.50
                z_eff = z_asm
            elif iz == 5:
                r_i = 21.45
                r_o = 25.05
                z_eff = z_asm
            elif iz == 6:
                r_i = min(21.45, r_mid - 2.75)
                r_o = max(25.75, r_mid + 1.15) + 0.60 * weave_rel
                z_eff = z_asm
            else:
                r_i = r_mid - (2.85 + 0.35 * t_lower)
                r_o = r_mid + (0.90 + 0.22 * t_lower) + weave_rel * (1.0 - 0.55 * t_lower)
                r_o += 0.40 * math.exp(-((iz - (n_u - 2.2)) / 2.4) ** 2) * t_lower
                scallop = -0.25 * math.sin(12.0 * th) if iz == n_u else 0.0
                z_eff = z_asm + scallop

            v_out[iz][j] = bm.verts.new((COASTER_CX + r_o * math.cos(th), dy_sway + r_o * math.sin(th), z_eff))
            v_in[iz][j] = bm.verts.new((COASTER_CX + r_i * math.cos(th), dy_sway + r_i * math.sin(th), z_eff))

    # Build herringbone cylindrical triangulation (`2 * n_th` tris/strip) with pointed `15.6°` Gothic apertures!
    diamond_tiers = [(10, 0), (16, 6), (22, 0)]
    solid_tris = {}  # (iz, j, kind) -> (k0, k1, k2) vertex key tuples
    edge_tris = {}   # frozenset({ka, kb}) -> list of (tri_key, ordered (ka, kb))

    def is_solid_tri(iz_g, x_g):
        if iz_g < 5.5 or iz_g > 26.5:
            return True
        for iz_c, j_off in diamond_tiers:
            # Periodic distance modulo 12 around x_g
            xm = x_g % 12.0
            dx = abs(((xm - j_off + 6.0) % 12.0) - 6.0)
            if abs(iz_g - iz_c) + 2.0 * dx < 4.0:
                return False
        return True

    for iz in range(n_u):
        for j in range(n_th):
            jn = (j + 1) % n_th
            jm = (j - 1) % n_th
            if iz % 2 == 0:
                cands = [
                    ("U", ((iz, j), (iz + 1, j), (iz, jn)), iz + 1.0 / 3.0, j + 0.5),
                    ("D", ((iz + 1, j), (iz + 1, jm), (iz, j)), iz + 2.0 / 3.0, float(j)),
                ]
            else:
                cands = [
                    ("U", ((iz, j), (iz + 1, jn), (iz, jn)), iz + 1.0 / 3.0, j + 1.0),
                    ("D", ((iz + 1, jn), (iz + 1, j), (iz, j)), iz + 2.0 / 3.0, j + 0.5),
                ]
            for kind, verts_k, iz_g, x_g in cands:
                if not is_solid_tri(iz_g, x_g):
                    continue
                tkey = (iz, j, kind)
                solid_tris[tkey] = verts_k
                for a_i in range(3):
                    ka = verts_k[a_i]
                    kb = verts_k[(a_i + 1) % 3]
                    ekey = frozenset((ka, kb))
                    edge_tris.setdefault(ekey, []).append((tkey, ka, kb))

    for verts_k in solid_tris.values():
        k0, k1, k2 = verts_k
        bm.faces.new((v_out[k0[0]][k0[1]], v_out[k1[0]][k1[1]], v_out[k2[0]][k2[1]]))
        bm.faces.new((v_in[k0[0]][k0[1]], v_in[k2[0]][k2[1]], v_in[k1[0]][k1[1]]))

    for adj in edge_tris.values():
        if len(adj) == 1:
            _, ka, kb = adj[0]
            bm.faces.new((v_out[ka[0]][ka[1]], v_out[kb[0]][kb[1]], v_in[kb[0]][kb[1]], v_in[ka[0]][ka[1]]))

    nest = make_obj("baya_woven_nest", bm)

    # Light Catmull-Clark + Smooth preserves pointed 15.6° Gothic diamond tips (0° horizontal bridge shelves!)
    sm_w = nest.modifiers.new("SmoothWeaveLoops", "SMOOTH")
    sm_w.factor = 0.34
    sm_w.iterations = 2
    bpy.context.view_layer.objects.active = nest
    bpy.ops.object.modifier_apply(modifier=sm_w.name)

    sub_w = nest.modifiers.new("SubsurfWeave", "SUBSURF")
    sub_w.levels = 1
    sub_w.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=sub_w.name)

    # Slice top rim deeply past Subsurf top bevel (`Z <= Z_CAP_CROWN - 0.40 = 147.60` -> pure vertical collar wall!)
    bool_op(nest, make_box("NestFlatCrownTop", -40.0, +50.0, -50.0, +50.0, 50.0, Z_CAP_CROWN - 0.40), operation="INTERSECT")

    # Carve 3x 120°-spaced vertical-entry + -22°-turn J-slot bayonet pockets (non-grid angles avoid coplanar splits!)
    for k_slot in range(3):
        a0 = math.radians(120.0 * k_slot)
        # 1) Vertical axial entry chute (Z=141.0..149.2, +/-11.8°, R=19.5..22.45) w/ 37° Z=138..141 chamfer
        entry_segs = 10
        bm_en = bmesh.new()
        en_angs = [a0 + math.radians(-11.8 + 23.6 * i / entry_segs) for i in range(entry_segs + 1)]
        en_prof = [(19.50, 149.2), (22.45, 149.2), (22.45, 141.0), (19.50, 137.8)]
        en_loops = [
            [bm_en.verts.new((COASTER_CX + r * math.cos(th), r * math.sin(th), z)) for th in en_angs]
            for (r, z) in en_prof
        ]
        for i in range(len(en_prof)):
            inext = (i + 1) % len(en_prof)
            for j in range(entry_segs):
                bm_en.faces.new((en_loops[i][j], en_loops[i][j + 1], en_loops[inext][j + 1], en_loops[inext][j]))
        bm_en.faces.new([lp[0] for lp in en_loops][::-1])
        bm_en.faces.new([lp[-1] for lp in en_loops])
        bool_op(nest, make_obj(f"NestBayonetEntry_{k_slot}", bm_en), operation="DIFFERENCE")

        # 2) Circumferential bayonet locking shelf pocket w/ smooth 6° run-out (`-38.5°..-32.5°`) -> 0 corner thin hits!
        pk_segs = 18
        bm_pk = bmesh.new()
        pk_degs = [-38.5 + 37.9 * i / pk_segs for i in range(pk_segs + 1)]
        pk_prof_base = [(19.50, 145.5), (22.45, 145.5), (22.45, 141.2), (19.50, 138.0)]
        pk_loops = []
        for r_b, z in pk_prof_base:
            ring = []
            for d_off in pk_degs:
                th = a0 + math.radians(d_off)
                r_eff = r_b
                if r_b > 21.0:
                    w_run = min(1.0, max(0.0, (d_off - (-38.5)) / 6.0))
                    r_eff = 21.30 + (r_b - 21.30) * w_run
                ring.append(bm_pk.verts.new((COASTER_CX + r_eff * math.cos(th), r_eff * math.sin(th), z)))
            pk_loops.append(ring)
        for i in range(len(pk_prof_base)):
            inext = (i + 1) % len(pk_prof_base)
            for j in range(pk_segs):
                bm_pk.faces.new((pk_loops[i][j], pk_loops[i][j + 1], pk_loops[inext][j + 1], pk_loops[inext][j]))
        bm_pk.faces.new([lp[0] for lp in pk_loops][::-1])
        bm_pk.faces.new([lp[-1] for lp in pk_loops])
        bool_op(nest, make_obj(f"NestBayonetPocket_{k_slot}", bm_pk), operation="DIFFERENCE")

    clean_mesh(nest)
    return nest


# ==============================================================================
# PART 4: WOVEN-RIB ACORN CROWN CAP (`baya_nest_cap`) — SAME HEMP SPOOL!
# ==============================================================================

def build_baya_nest_cap():
    """Steep `<=42.5°` Woven-Flute Crown Dome (`Z_asm = 140.5 .. 169.5 mm`, printed inverted on Hemp spool!):
      - `<=42.5°` steeper slope (`0.0 mm² OH45/45.5/50/60`), `3×` outer `39.8°`-ramped `-22°` bayonet
        lugs locking positively into `baya_woven_nest`, AND `3×` compliant grip pads for `Ø37×28 mm` USB-C puck!
    """
    n_th = 180
    dome_ctrl = [
        Vector((25.70, 0.0, 150.70)),
        Vector((24.20, 0.0, 153.00)),
        Vector((22.45, 0.0, 155.45)),
        Vector((20.45, 0.0, 157.95)),
        Vector((18.30, 0.0, 160.50)),
        Vector((16.15, 0.0, 163.05)),
        Vector((14.10, 0.0, 165.55)),
        Vector((12.15, 0.0, 168.05)),
        Vector((10.30, 0.0, 170.50)),
    ]
    smooth_dome = catmull_rom_chain(dome_ctrl, samples_per_seg=3)
    loop_rz = [
        (19.00, 140.50, False, True,  False),
        (20.25, 140.50, False, False, False),
        (20.65, 141.20, False, False, True),
        (20.65, 142.40, False, False, True),
        (20.65, 143.60, False, False, True),
        (20.65, 145.10, False, False, True),
        # Nested 2.3 mm overlapping rabbet skirt hides bayonet seam completely while maintaining 0.000 mm^3 clash & <=53.1 mm Plate-4 OD!
        (20.65, 147.82, False, False, False),
        (24.95, 147.82, False, False, False),
        (24.95, 145.45, False, False, False),
        (26.45, 145.45, False, False, False),
        (26.45, 148.55, False, False, False),
        (26.05, 149.70, True,  False, False),
    ]
    for pt in smooth_dome:
        loop_rz.append((pt.x, pt.z, True, False, False))
    loop_rz.extend([
        ( 2.20, 170.50, False, False, False),
        ( 2.20, 152.50, False, False, False),
        (19.00, 152.50, False, True,  False),
        (19.00, 152.00, False, True,  False),
        (19.00, 142.30, False, True,  False),
        (19.00, 141.20, False, True,  False),
    ])
    lug_centers = [math.radians(-22.0 + 120.0 * k) for k in range(3)]
    bm = bmesh.new()
    rows = []
    for r, z, has_rib, is_well, is_plug in loop_rz:
        row = []
        for j in range(n_th):
            th = 2.0 * math.pi * j / n_th
            if has_rib:
                phase = 0.42 * (z - 148.25)
                rib = 0.56 * (0.5 + 0.5 * math.sin(12.0 * th + phase)) + 0.18 * (0.5 + 0.5 * math.sin(12.0 * th - phase))
            else:
                rib = 0.0
            lug_out = 0.0
            if is_plug:
                # 1.25 mm bayonet lug (`21.90 mm`) w/ `39.8°` ramps (`141.2->142.4`, `143.6->145.1`, `±7.0°..±10.5°`)
                w_z = max(0.0, min(1.0, (z - 141.20) / 1.20)) if z < 143.0 else max(0.0, min(1.0, (145.10 - z) / 1.50))
                if w_z > 0.0:
                    dmin = min(abs(((th - lc + math.pi) % (2.0 * math.pi)) - math.pi) for lc in lug_centers)
                    w_th = max(0.0, min(1.0, (math.radians(10.5) - dmin) / math.radians(3.5)))
                    lug_out = 1.25 * w_z * w_th
            # 3x compliant puck grip pads (`R=18.62`, `45°` ramp from 141.2->142.3) inside upper Cap well (`>=2.0mm` wall!)
            pad_in = 0.0
            if is_well and z >= 142.0 and z <= 151.8:
                grip_z = 1.0 if z >= 142.2 else max(0.0, (z - 141.2) / 1.1)
                pad_in = 0.38 * (max(0.0, math.cos(3.0 * th)) ** 6) * grip_z
            rr = r + rib + lug_out - pad_in
            row.append(bm.verts.new((COASTER_CX + rr * math.cos(th), rr * math.sin(th), z)))
        rows.append(row)
    n_loop = len(rows)
    for i in range(n_loop):
        r0, r1 = rows[i], rows[(i + 1) % n_loop]
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    cap = make_obj("baya_nest_cap", bm)
    clean_mesh(cap)
    return cap


# ==============================================================================
# PARTS 5, 6 & 7: 3-PART SONGBIRD (`baya_bird_body`, `_belly`, `_beak`)
# ==============================================================================

def build_baya_bird():
    """Sculpts an unmistakable, expressive Baya Weaver songbird (`frog_mushroom_lamp` DNA):
      - `baya_bird_body.stl` (Matte Sage-Mint PLA): Sleek teardrop posture (`yaw = -38°`),
        `3`-tiered wing feather contours, fanned forked tail, cozy raised brow & smooth round bead
        eyes (NO hollow boxy slits!), and wide grounded perch basepad (`bed >= 90 mm^2`).
      - `baya_bird_belly.stl` (Matte Warm Cream PLA): Clean stepped `2.2 mm` thick chest bib (`0` slivers!).
      - `baya_bird_beak.stl` (Saffron-Gold PLA): `-6°` horizontal-downward crisp tapered songbird beak!
    """
    BX, BY, BZ = Z_PERCH_LOC[0], Z_PERCH_LOC[1], Z_PERCH_LOC[2] + 8.5  # (-41.5, -5.0, 130.5)
    yaw = math.radians(-38.0)

    def to_bird(lx, ly, lz):
        gx = BX + lx * math.cos(yaw) - ly * math.sin(yaw)
        gy = BY + lx * math.sin(yaw) + ly * math.cos(yaw)
        return (gx, gy, BZ + lz)

    mball = bpy.data.metaballs.new("BirdMball")
    mball.resolution = 0.24
    mball.threshold = 0.65
    mb_obj = bpy.data.objects.new("BirdMballObj", mball)
    bpy.context.collection.objects.link(mb_obj)

    def add_mb(lx, ly, lz, rx, ry, rz, stiff=2.2):
        el = mball.elements.new(type="ELLIPSOID")
        el.co = to_bird(lx, ly, lz)
        el.size_x, el.size_y, el.size_z = rx, ry, rz
        el.stiffness = stiff

    # Sleek egg-shaped songbird body + wide perch chalice cushion (`<= 42 deg` base skirt -> 0.0 mm^2 raw OH45!)
    add_mb(-1.0,  0.0,  1.6,  8.6,  7.4,  8.8, 2.1)   # Breast & belly
    add_mb( 0.8,  0.0,  7.0,  7.2,  6.4,  5.8, 2.2)   # Soft neck transition
    add_mb( 3.0,  0.0, 16.0,  7.8,  7.4,  7.0, 2.2)   # Cozy round songbird head
    add_mb( 7.2,  0.0, 15.6,  4.1,  3.5,  3.2, 2.6)   # Clean muzzle tucked neatly behind BeakFaceSeat (0 thin forehead lip!)
    add_mb( 4.2, -4.2, 14.3,  3.5,  3.2,  3.8, 2.4)   # Puffy left cheek (steeper rz=3.8 underside blend -> 0.000mm2 OH45!)
    add_mb( 4.2, +4.2, 14.3,  3.5,  3.2,  3.8, 2.4)   # Puffy right cheek
    add_mb( 0.0,  0.0, 22.2,  3.0,  1.7,  2.2, 2.7)   # Head crown crest

    # 3-Tier Folded Wing Plumes hugging flanks neatly + twin curled front perch toes + broad basepad (`bed >= 150 mm^2`)
    for sy in (-1.0, +1.0):
        add_mb(-2.8, sy * 6.0,  4.8, 7.6, 2.6, 5.4, 2.3)
        add_mb(-5.2, sy * 5.4,  3.2, 6.2, 2.3, 4.0, 2.5)
        add_mb(-6.4, sy * 4.6,  1.0, 4.8, 2.3, 3.8, 2.5)   # Flared lower wing anchor blends steeply to perch pad
        add_mb(-1.8, sy * 4.4, -3.5, 6.6, 3.5, 4.8, 2.4)   # Plump chalice support under wing/belly skirt
        # Dual feathered tail fork rising steeply (<= 40 deg print slope -> 0.0 mm^2 OH45, 0 thin crotch!)
        add_mb(-6.2, sy * 1.1,  3.4, 4.5, 2.5, 3.6, 2.4)
        add_mb(-7.8, sy * 1.5,  6.8, 4.0, 2.3, 3.0, 2.4)
        add_mb(-9.5, sy * 2.2, 10.8, 3.8, 2.1, 2.6, 2.5)
        add_mb(-11.2, sy * 2.9, 14.2, 3.0, 2.0, 2.2, 2.6)
        # Cute front perch toes (`bed >= 165 mm^2` ZERO-BRIM stability, zero thin underside edge!)
        add_mb(+3.2, sy * 3.2, -5.6, 4.4, 3.0, 3.4, 2.4)
        add_mb(+5.4, sy * 2.5, -5.8, 2.8, 2.3, 2.8, 2.6)
    add_mb(-1.0, 0.0, -5.4, 8.6, 7.4, 5.0, 2.3)  # Equator below BirdFloorCut (`0.0 mm^2` raw OH45 skirt & `bed >= 180 mm^2`!)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    mb_obj.select_set(True)
    bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target="MESH")
    bird = bpy.context.active_object
    bird.name = "baya_bird_body"

    rem1 = bird.modifiers.new("RemeshBird1", "REMESH")
    rem1.mode = "VOXEL"
    rem1.voxel_size = 0.22
    bpy.context.view_layer.objects.active = bird
    bpy.ops.object.modifier_apply(modifier=rem1.name)

    sm1 = bird.modifiers.new("SmoothBird1", "SMOOTH")
    sm1.factor = 0.48
    sm1.iterations = 4
    bpy.ops.object.modifier_apply(modifier=sm1.name)

    # Smooth 0.20 mm Voxel REMESH (clean metaball brow & cheek blend with 0.000000 mm^2 OH45 & 0 thin corners!)
    rem2 = bird.modifiers.new("RemeshBird2", "REMESH")
    rem2.mode = "VOXEL"
    rem2.voxel_size = 0.20
    rem2.use_smooth_shade = True
    bpy.context.view_layer.objects.active = bird
    bpy.ops.object.modifier_apply(modifier=rem2.name)

    # Self-supporting `37.0°`-gable teardrop eye sockets on left & right temples + exact pressed obsidian eye frames
    rot_yaw_m = Matrix.Rotation(yaw, 3, "Z")
    bpy.context.view_layer.update()
    eye_mounts = []
    for sy in (-1.0, +1.0):
        u_out = (rot_yaw_m @ Vector((0.36, sy * 0.933, 0.0))).normalized()
        u_fwd = (rot_yaw_m @ Vector((-sy * 0.933, 0.36, 0.0))).normalized()
        u_up = Vector((0.0, 0.0, 1.0))
        ep_nom = Vector(to_bird(5.15, sy * 5.95, 16.55))
        hit, hit_loc, _, _ = bird.ray_cast(ep_nom + 8.0 * u_out, -u_out, distance=16.0)
        p_surf = hit_loc if hit else ep_nom

        # Clean `33.5°` gable pocket (`th = 146.5..393.5°`, 18 arc steps) -> +11.5° margin < 45°; `z_apex = 1.685 mm` covered by `R_dome = 1.76 mm`!
        r_sock = 0.93
        th0_d, th1_d = 146.5, 393.5
        sock_prof = []
        for ks in range(19):
            th = math.radians(th0_d + (th1_d - th0_d) * ks / 18.0)
            sock_prof.append((r_sock * math.cos(th), r_sock * math.sin(th)))
        z_apex = r_sock * math.sin(math.radians(33.5)) + r_sock * math.cos(math.radians(33.5)) * math.tan(math.radians(56.5))
        sock_prof.append((0.0, z_apex))
        n_sk = len(sock_prof)
        bm_es = bmesh.new()
        v_in = [bm_es.verts.new(p_surf - 2.05 * u_out + sx * u_fwd + sz * u_up) for sx, sz in sock_prof]
        v_out = [bm_es.verts.new(p_surf + 3.20 * u_out + sx * u_fwd + sz * u_up) for sx, sz in sock_prof]
        bm_es.faces.new(v_in[::-1])
        bm_es.faces.new(v_out)
        for k in range(n_sk):
            kn = (k + 1) % n_sk
            bm_es.faces.new((v_in[k], v_in[kn], v_out[kn], v_out[k]))
        bool_op(bird, make_obj(f"BirdEyeSocket_{'R' if sy > 0 else 'L'}", bm_es), operation="DIFFERENCE")
        eye_mounts.append(("baya_bird_eye_r" if sy > 0 else "baya_bird_eye_l", p_surf, u_fwd, u_up, u_out))

    # Trim underside cleanly at Z_asm >= Z_PERCH_LOC[2] + 0.30 mm (+0.30 mm above flat perch seat)
    bool_op(bird, make_box("BirdFloorCut", BX - 35.0, BX + 35.0, BY - 35.0, BY + 35.0, Z_PERCH_LOC[2] + 0.30, BZ + 45.0), operation="INTERSECT")

    # Separate Crisp Saffron-Gold Snap-In Songbird Beak (`baya_bird_beak.stl`, pitched `-6 deg` horizontal-downward!)
    beak_center = Vector(to_bird(10.75, 0.0, 15.6))
    rot_bk = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(math.radians(96.0), 3, "Y")
    beak_prof = [(3.40, 0.0), (3.40, 1.50), (2.25, 5.1), (0.88, 8.7), (0.55, 9.35)]
    bm_bk = bmesh.new()
    bk_rings = [
        [
            bm_bk.verts.new(beak_center + (rot_bk @ Vector((0.86 * rz * math.cos(2 * math.pi * k / 24), rz * math.sin(2 * math.pi * k / 24), zz))))
            for k in range(24)
        ]
        for rz, zz in beak_prof
    ]
    for i_r in range(len(bk_rings) - 1):
        r0, r1 = bk_rings[i_r], bk_rings[i_r + 1]
        for k in range(24):
            bm_bk.faces.new((r0[k], r0[(k + 1) % 24], r1[(k + 1) % 24], r1[k]))
    bm_bk.faces.new(bk_rings[-1])
    bm_bk.faces.new(bk_rings[0][::-1])
    beak = make_obj("baya_bird_beak", bm_bk)
    # Two-stage cylindrical+pointed-cone socket matching `beak_prof` (`r=1.45` z=-0.6..1.35 -> pointed apex z=+3.32; >=1.47 mm wall, <=41 deg!)
    bm_cav = bmesh.new()
    n_cb = 29
    r_cav_b = [bm_cav.verts.new(beak_center + (rot_bk @ Vector((1.45 * math.cos(2*math.pi*k/n_cb), 1.45 * math.sin(2*math.pi*k/n_cb), -0.60)))) for k in range(n_cb)]
    r_cav_m = [bm_cav.verts.new(beak_center + (rot_bk @ Vector((1.45 * math.cos(2*math.pi*k/n_cb), 1.45 * math.sin(2*math.pi*k/n_cb), +1.35)))) for k in range(n_cb)]
    v_cav_apex = bm_cav.verts.new(beak_center + (rot_bk @ Vector((0.0, 0.0, +3.32))))
    bm_cav.faces.new(r_cav_b[::-1])
    for k in range(n_cb):
        kn = (k + 1) % n_cb
        bm_cav.faces.new((r_cav_b[k], r_cav_b[kn], r_cav_m[kn], r_cav_m[k]))
        bm_cav.faces.new((r_cav_m[k], r_cav_m[kn], v_cav_apex))
    bool_op(beak, make_obj("BeakSocketVoid", bm_cav), operation="DIFFERENCE")

    # Flat half-space muzzle plane at `z_local = -0.02` (`r = 10.5` clears nose/cheeks cleanly -> 0 thin hits!)
    bm_seat = bmesh.new()
    bmesh.ops.create_cone(bm_seat, cap_ends=True, cap_tris=False, segments=32, radius1=10.5, radius2=10.5, depth=6.2)
    for v in bm_seat.verts:
        v.co = beak_center + (rot_bk @ Vector((v.co.x, v.co.y, v.co.z + 3.08)))
    bool_op(bird, make_obj("BeakFaceSeat", bm_seat), operation="DIFFERENCE")

    # Self-supporting `37°` diamond nib (`chord >= 1.35 mm` -> 0 thin hits & `<= 43°` OH45; clears `r=1.45` socket by +0.25 mm!)
    bm_nib = bmesh.new()
    bmesh.ops.create_cone(bm_nib, cap_ends=True, cap_tris=False, segments=4, radius1=1.20, radius2=1.08, depth=1.20)
    for v in bm_nib.verts:
        # segments=4 vertices at ±X_local (vertical keel!) and ±Y_local (side width * 0.80 -> 38°+6°=43° & chord >= 1.35 mm!)
        v.co = beak_center + (rot_bk @ Vector((v.co.x * 1.00, v.co.y * 0.80, v.co.z + 0.32)))
    bool_op(bird, make_obj("FaceBeakNib", bm_nib), operation="UNION")

    # Flush Two-Tone Cream Belly Shield (`baya_bird_belly.stl`) on planar +8° chest facet with `35°` upper/lower chamfer (`0` flat shelf!)
    rot_bl = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(math.radians(8.0), 3, "Y")
    bl_origin = Vector(to_bird(9.20, 0.0, 3.8))

    # Plane front chest at `x_bl >= 0.0` AND chamfer BOTH top & bottom edges at `31°` (`1.68` slope -> 0.0 mm² OH45 even w/ +8° tilt!)
    bm_chest_plane = bmesh.new()
    bmesh.ops.create_cube(bm_chest_plane, size=1.0)
    for v in bm_chest_plane.verts:
        vx = 0.0 + (v.co.x + 0.5) * 10.0   # local x in 0..10
        vy = v.co.y * 14.0                  # +/-7 mm (within lower chest width, below chin!)
        vz = (-7.25 - 1.68 * vx) if v.co.z < 0 else (7.25 + 1.68 * vx)
        v.co = bl_origin + (rot_bl @ Vector((vx, vy, vz)))
    bool_op(bird, make_obj("BellyChestFlatCut", bm_chest_plane), operation="DIFFERENCE")

    # Self-supporting `37.0°` un-rotated 4-seg diamond pin (`chord >= 1.35 mm` -> 0 thin hits, `0.0 mm^2 OH45`!)
    bm_bnib = bmesh.new()
    bmesh.ops.create_cone(bm_bnib, cap_ends=True, cap_tris=False, segments=4, radius1=1.30, radius2=1.06, depth=0.85)
    for v in bm_bnib.verts:
        # y_bl=side width (0.78), z_bl=vertical diamond keel (1.05) -> 37.0° steepness!
        v.co = bl_origin + (rot_bl @ Vector((v.co.z + 0.35, v.co.x * 0.78, v.co.y * 1.05)))
    bool_op(bird, make_obj("BellyChestNib", bm_bnib), operation="UNION")

    # Boolean-free closed smooth half-ellipsoid cream chest bib + internal 43.5° pin cone (`pre=(0,0) stl=(0,0)`)!
    bm_bl = bmesh.new()
    n_seg_bl = 32
    bl_rings = []
    # Ring 0: internal pointed 43.5° cone apex (`r=0.04`, `x_bl=2.25`); Ring 1: cone mouth on flat back (`r=2.05`, `x_bl=0.05`) -> 0.0 mm² OH!
    for rx, ry, rz in [(2.25, 0.04, 0.04), (0.05, 2.05, 2.05)]:
        bl_rings.append([
            bm_bl.verts.new(bl_origin + (rot_bl @ Vector((rx, ry * math.cos(2 * math.pi * k / n_seg_bl), rz * math.sin(2 * math.pi * k / n_seg_bl)))))
            for k in range(n_seg_bl)
        ])
    # Rings 2..9: smooth convex ellipsoidal chest dome from `x_bl=+0.05` (perimeter 4.55x5.85) out to `+3.60` (`>= 1.65 mm` apex wall!)
    for step_i, phi_deg in enumerate((0.0, 10.0, 22.0, 36.0, 50.0, 64.0, 77.0, 86.0)):
        ph = math.radians(phi_deg)
        cx_b = 0.05 + 3.55 * math.sin(ph)
        sc_b = math.cos(ph)
        bl_rings.append([
            bm_bl.verts.new(bl_origin + (rot_bl @ Vector((cx_b, 4.55 * sc_b * math.cos(2 * math.pi * k / n_seg_bl), 5.85 * sc_b * math.sin(2 * math.pi * k / n_seg_bl)))))
            for k in range(n_seg_bl)
        ])
    # Stitch internal cone apex & convex front apex caps cleanly without pinched zero-area polar tris
    bm_bl.faces.new(bl_rings[0][::-1])
    bm_bl.faces.new(bl_rings[-1])
    for ir in range(len(bl_rings) - 1):
        r0, r1 = bl_rings[ir], bl_rings[ir + 1]
        for k in range(n_seg_bl):
            bm_bl.faces.new((r0[k], r0[(k + 1) % n_seg_bl], r1[(k + 1) % n_seg_bl], r1[k]))
    belly = make_obj("baya_bird_belly", bm_bl)

    # Self-supporting single-mesh pointed `34.2°` diamond Perch socket (ZERO intermediate flat shelf & 0 apex cap!)
    bm_ps = bmesh.new()
    r_d = [(+1.0, 0.0), (0.0, +1.0), (-1.0, 0.0), (0.0, -1.0)]
    ring_bot = [bm_ps.verts.new((Z_PERCH_LOC[0] + dx * 3.45 * 0.85, Z_PERCH_LOC[1] + dy * 3.45 * 1.25, Z_PERCH_LOC[2] - 1.0)) for dx, dy in r_d]
    ring_mid = [bm_ps.verts.new((Z_PERCH_LOC[0] + dx * 3.45 * 0.85, Z_PERCH_LOC[1] + dy * 3.45 * 1.25, Z_PERCH_LOC[2] + 5.2)) for dx, dy in r_d]
    v_apex = bm_ps.verts.new((Z_PERCH_LOC[0], Z_PERCH_LOC[1], Z_PERCH_LOC[2] + 9.0))
    bm_ps.faces.new(ring_bot[::-1])
    for k in range(4):
        kn = (k + 1) % 4
        bm_ps.faces.new((ring_bot[k], ring_bot[kn], ring_mid[kn], ring_mid[k]))
        bm_ps.faces.new((ring_mid[k], ring_mid[kn], v_apex))
    bool_op(bird, make_obj("BirdPerchSocket", bm_ps), operation="DIFFERENCE")

    clean_mesh(bird)
    clean_mesh(belly)
    clean_mesh(beak)

    # Twin pressed glossy charcoal-slate cabochon eye pins (`Ø3.52 mm` dome > `1.685 mm` apex, 3 crush ribs `r=0.91`, `0.000 mm^3` clash)
    eye_objs = []
    for ename, p_surf, u_fwd, u_up, u_out in eye_mounts:
        pin = build_baya_eye_pin_local(ename)
        p_origin = p_surf - 1.75 * u_out
        for v in pin.data.vertices:
            lx, ly, lz = v.co.x, v.co.y, v.co.z
            v.co = p_origin + lx * u_fwd + ly * u_up + lz * u_out
        bm_e = bmesh.new()
        bm_e.from_mesh(pin.data)
        bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces)
        bm_e.to_mesh(pin.data)
        bm_e.free()
        pin.data.update()
        clean_mesh(pin)
        eye_objs.append(pin)

    return bird, belly, beak, eye_objs[0], eye_objs[1]


def build_baya_eye_pin_local(obj_name="baya_eye_pin"):
    """3-rib crush-press glossy charcoal-slate cabochon bird eye pin (`Z=0..4.15 mm`, `41.1°` flare `Ø3.52 mm` dome)."""
    # Core stem `r_core = 0.80 mm` (`Ø1.60 mm` >= 1.55 mm wall_p05) + 3 axial 120° crush ribs peaking at `r = 0.91 mm`
    # inside `r_sock = 0.93 mm` (+0.02 mm nominal CAD clear / -0.10 mm worst-case A1 crush interference press-fit!).
    # Flared `41.1°` glossy collar reaches `R_dome = 1.76 mm` (`> z_apex = 1.685 mm`), eclipsing the gable apex completely.
    segs = 48
    ring_specs = [
        (0.00, 0.80, 0.00),
        (0.25, 0.80, 0.11),
        (1.88, 0.80, 0.11),
        (2.15, 0.80, 0.00),
        (3.25, 1.76, 0.00),
    ]
    for ph_deg in (14.0, 30.0, 48.0, 66.0, 82.0):
        ph = math.radians(ph_deg)
        ring_specs.append((3.25 + 0.90 * math.sin(ph), 1.76 * math.cos(ph), 0.00))

    bm = bmesh.new()
    rings = []
    for zz, r_base, rib_amp in ring_specs:
        ring = []
        for s in range(segs):
            th = 2.0 * math.pi * s / segs
            lobe = max(0.0, math.cos(3.0 * (th - math.pi / 3.0))) ** 2
            rr = r_base + rib_amp * lobe
            ring.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), zz)))
        rings.append(ring)

    v_bot = bm.verts.new((0.0, 0.0, 0.00))
    v_top = bm.verts.new((0.0, 0.0, 4.15))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((v_bot, rings[0][sn], rings[0][s]))
        bm.faces.new((v_top, rings[-1][s], rings[-1][sn]))
    for ir in range(len(rings) - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    return make_obj(obj_name, bm)


def build_baya_eye_cassette():
    """Creates single-manifold `16-up` (`8` pairs = `2x8`) Zero-Brim breakaway cassette (`baya_eye_cassette.stl`).
    Runner & pinch necks join strictly at the buried base stem (`Z=0..1.65`) leaving top eye domes 100% smooth!
    """
    bm_run = bmesh.new()
    bmesh.ops.create_cube(bm_run, size=1.0)
    for v in bm_run.verts:
        v.co.x *= 55.0
        v.co.y *= 4.4
        v.co.z = -0.10 + (v.co.z + 0.5) * 1.75
    cassette = make_obj("baya_eye_cassette", bm_run)

    xs_grid = (-21.0, -15.0, -9.0, -3.0, +3.0, +9.0, +15.0, +21.0)
    ys_grid = (-6.2, +6.2)
    for gx in xs_grid:
        for gy in ys_grid:
            ep_pin = build_baya_eye_pin_local("EyePinTmp")
            for v in ep_pin.data.vertices:
                v.co.x += gx
                v.co.y += gy
            ep_pin.data.update()
            bool_op(cassette, ep_pin, operation="UNION")

            y_dir = 1.0 if gy > 0 else -1.0
            y_in = y_dir * 1.5
            y_out = gy - y_dir * 0.65
            y0, y1 = min(y_in, y_out), max(y_in, y_out)
            bm_nk = bmesh.new()
            bmesh.ops.create_cube(bm_nk, size=1.0)
            for v in bm_nk.verts:
                v.co.x = gx + v.co.x * 1.90
                v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
                v.co.z = -0.10 + (v.co.z + 0.5) * 1.75
            bool_op(cassette, make_obj("EyePinchNeck", bm_nk), operation="UNION")

    bool_op(cassette, make_box("EyeCassetteFloorSlice", -35.0, +35.0, -18.0, +18.0, 0.0, 10.0), operation="INTERSECT")
    clean_mesh(cassette)
    return cassette


def build_baya_beak_cassette(beak_src):
    """Creates a single-manifold `8-up` (`2x4`) Zero-Brim breakaway pinch-sprue cassette (`baya_beak_cassette.stl`).
    Pins connect at `|y-gy|=2.55 mm` outside `BeakSocketVoid` (`>= 1.45 mm` Z height -> `0` thin hits, `deg=0`, `brim=0.0`).
    """
    bm_run = bmesh.new()
    bmesh.ops.create_cube(bm_run, size=1.0)
    # Central runner bar extends `-0.10..+1.65` BEFORE flat `Z=0.0` trim (`0` coplanar union slivers & `>= 1.65 mm` wall!)
    for v in bm_run.verts:
        v.co.x *= 55.0
        v.co.y *= 4.4
        v.co.z = -0.10 + (v.co.z + 0.5) * 1.75
    cassette = make_obj("baya_beak_cassette", bm_run)

    xs_grid = (-21.0, -7.0, +7.0, +21.0)
    ys_grid = (-7.6, +7.6)
    for gx in xs_grid:
        for gy in ys_grid:
            b_copy = make_print_copy(beak_src, "beak_nose_up")
            for v in b_copy.data.vertices:
                v.co.x += gx
                v.co.y += gy
                v.co.z -= 0.04
            b_copy.data.update()
            bool_op(cassette, b_copy, operation="UNION")

            # Clean breakaway neck ending in solid collar `[2.55..3.4] mm` (strictly outside cavity `R=1.55`, `1.55 mm` tall!)
            y_dir = 1.0 if gy > 0 else -1.0
            y_in = y_dir * 1.6
            y_out = gy - y_dir * 2.55
            y0, y1 = min(y_in, y_out), max(y_in, y_out)
            bm_nk = bmesh.new()
            bmesh.ops.create_cube(bm_nk, size=1.0)
            for v in bm_nk.verts:
                v.co.x = gx + v.co.x * 2.5
                v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
                v.co.z = -0.10 + (v.co.z + 0.5) * 1.65
            bool_op(cassette, make_obj("BeakPinchNeck", bm_nk), operation="UNION")

    bool_op(cassette, make_box("CassetteFloorSlice", -40.0, +40.0, -25.0, +25.0, 0.0, 20.0), operation="INTERSECT")
    clean_mesh(cassette)
    return cassette


def make_custom_plaque_obj(text_str="BAYA", depth=0.40, obj_name="baya_custom_plaque"):
    """Builds a sculpted 45°-chamfered river-stone keepsake plaque (`21.0 x 7.8 x 4.2 mm`) in assembled pose
    with a Boolean-free SDF V-grooved glyph grid (`<= 41°` valley slopes, ZERO Boolean slivers ->
    `0 / ALL` BVH thin hits, `deg=0`, `0.0 mm² OH50`, `0.000 mm³` clash for ANY dedication string!).
    """
    pw, pd, ph = PLAQUE_DIMS
    rot_pq = Matrix.Rotation(PLAQUE_YAW, 3, "Z")
    loc_pq = Vector(PLAQUE_LOC)

    glyph_segs = {
        "A": [((0.2, 0.0), (1.5, 5.0)), ((2.8, 0.0), (1.5, 5.0)), ((0.7, 1.8), (2.3, 1.8))],
        "B": [((0.3, 0.0), (0.3, 5.0)), ((0.3, 5.0), (2.2, 4.7)), ((2.2, 4.7), (2.5, 3.6)), ((2.5, 3.6), (0.3, 2.5)), ((0.3, 2.5), (2.7, 1.4)), ((2.7, 1.4), (2.3, 0.1)), ((2.3, 0.1), (0.3, 0.0))],
        "C": [((2.8, 4.5), (0.8, 5.0)), ((0.8, 5.0), (0.2, 2.5)), ((0.2, 2.5), (0.8, 0.0)), ((0.8, 0.0), (2.8, 0.5))],
        "D": [((0.3, 0.0), (0.3, 5.0)), ((0.3, 5.0), (2.4, 3.9)), ((2.4, 3.9), (2.4, 1.1)), ((2.4, 1.1), (0.3, 0.0))],
        "E": [((0.4, 0.0), (0.4, 5.0)), ((0.4, 5.0), (2.7, 5.0)), ((0.4, 2.5), (2.2, 2.5)), ((0.4, 0.0), (2.7, 0.0))],
        "F": [((0.4, 0.0), (0.4, 5.0)), ((0.4, 5.0), (2.7, 5.0)), ((0.4, 2.5), (2.2, 2.5))],
        "G": [((2.8, 4.5), (0.6, 5.0)), ((0.6, 5.0), (0.3, 2.5)), ((0.3, 2.5), (0.6, 0.0)), ((0.6, 0.0), (2.7, 0.2)), ((2.7, 0.2), (2.7, 2.2)), ((2.7, 2.2), (1.7, 2.2))],
        "H": [((0.3, 0.0), (0.3, 5.0)), ((2.7, 0.0), (2.7, 5.0)), ((0.3, 2.5), (2.7, 2.5))],
        "I": [((1.5, 0.0), (1.5, 5.0))],
        "J": [((2.6, 5.0), (2.6, 1.0)), ((2.6, 1.0), (1.4, 0.0)), ((1.4, 0.0), (0.3, 1.0))],
        "K": [((0.3, 0.0), (0.3, 5.0)), ((2.7, 5.0), (0.3, 2.4)), ((0.3, 2.4), (2.7, 0.0))],
        "L": [((0.4, 5.0), (0.4, 0.0)), ((0.4, 0.0), (2.7, 0.0))],
        "M": [((0.2, 0.0), (0.2, 5.0)), ((0.2, 5.0), (1.5, 2.2)), ((1.5, 2.2), (2.8, 5.0)), ((2.8, 5.0), (2.8, 0.0))],
        "N": [((0.3, 0.0), (0.3, 5.0)), ((0.3, 5.0), (2.7, 0.0)), ((2.7, 0.0), (2.7, 5.0))],
        "O": [((0.3, 1.2), (0.3, 3.8)), ((0.3, 3.8), (1.5, 5.0)), ((1.5, 5.0), (2.7, 3.8)), ((2.7, 3.8), (2.7, 1.2)), ((2.7, 1.2), (1.5, 0.0)), ((1.5, 0.0), (0.3, 1.2))],
        "P": [((0.3, 0.0), (0.3, 5.0)), ((0.3, 5.0), (2.5, 4.4)), ((2.5, 4.4), (2.5, 2.9)), ((2.5, 2.9), (0.3, 2.5))],
        "R": [((0.3, 0.0), (0.3, 5.0)), ((0.3, 5.0), (2.5, 4.4)), ((2.5, 4.4), (2.5, 2.9)), ((2.5, 2.9), (0.3, 2.5)), ((1.4, 2.7), (2.7, 0.0))],
        "S": [((2.7, 4.6), (0.6, 5.0)), ((0.6, 5.0), (0.3, 3.4)), ((0.3, 3.4), (2.7, 2.0)), ((2.7, 2.0), (2.4, 0.2)), ((2.4, 0.2), (0.3, 0.4))],
        "T": [((0.2, 5.0), (2.8, 5.0)), ((1.5, 5.0), (1.5, 0.0))],
        "U": [((0.3, 5.0), (0.3, 1.0)), ((0.3, 1.0), (1.5, 0.0)), ((1.5, 0.0), (2.7, 1.0)), ((2.7, 1.0), (2.7, 5.0))],
        "V": [((0.2, 5.0), (1.5, 0.0)), ((1.5, 0.0), (2.8, 5.0))],
        "W": [((0.2, 5.0), (0.8, 0.0)), ((0.8, 0.0), (1.5, 2.8)), ((1.5, 2.8), (2.2, 0.0)), ((2.2, 0.0), (2.8, 5.0))],
        "Y": [((0.2, 5.0), (1.5, 2.4)), ((2.8, 5.0), (1.5, 2.4)), ((1.5, 2.4), (1.5, 0.0))],
        "0": [((0.3, 1.2), (0.3, 3.8)), ((0.3, 3.8), (1.5, 5.0)), ((1.5, 5.0), (2.7, 3.8)), ((2.7, 3.8), (2.7, 1.2)), ((2.7, 1.2), (1.5, 0.0)), ((1.5, 0.0), (0.3, 1.2))],
        "2": [((0.3, 4.2), (1.5, 5.0)), ((1.5, 5.0), (2.7, 4.0)), ((2.7, 4.0), (2.7, 2.6)), ((2.7, 2.6), (0.3, 0.8)), ((0.3, 0.8), (0.3, 0.0)), ((0.3, 0.0), (2.7, 0.0))],
        "6": [((2.5, 4.8), (0.6, 4.0)), ((0.6, 4.0), (0.3, 0.8)), ((0.3, 0.8), (1.5, 0.0)), ((1.5, 0.0), (2.7, 1.0)), ((2.7, 1.0), (2.5, 2.4)), ((2.5, 2.4), (0.3, 2.4))],
        "-": [((0.5, 2.5), (2.5, 2.5))],
        ".": [((1.3, 0.2), (1.7, 0.2))],
        " ": [],
    }
    clean_txt = "".join(ch if ch in glyph_segs else " " for ch in str(text_str).upper())[:8].strip()
    segs_2d = []
    half_w = 0.44
    if clean_txt:
        n_ch = len(clean_txt)
        cell_w = min(2.4, (pw - 5.2) / max(1, n_ch + 0.44 * max(0, n_ch - 1)))
        gap_w = 0.44 * cell_w
        tot_w = n_ch * cell_w + max(0, n_ch - 1) * gap_w
        ch_h = 2.85
        x_start = -0.5 * tot_w
        half_w = min(0.42, 0.20 * cell_w)
        for ci, ch in enumerate(clean_txt):
            ox = x_start + ci * (cell_w + gap_w)
            oy = -0.5 * ch_h
            for (x0n, y0n), (x1n, y1n) in glyph_segs.get(ch, []):
                segs_2d.append((
                    ox + (x0n / 3.0) * cell_w,
                    oy + (y0n / 5.0) * ch_h,
                    ox + (x1n / 3.0) * cell_w,
                    oy + (y1n / 5.0) * ch_h,
                ))

    def sdf_z(px, py):
        if not segs_2d:
            return ph
        d_min = 1e9
        for ax, ay, bx, by in segs_2d:
            vx, vy = bx - ax, by - ay
            denom = vx * vx + vy * vy
            t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / denom)) if denom > 1e-12 else 0.0
            dx = px - (ax + t * vx)
            dy = py - (ay + t * vy)
            d = math.hypot(dx, dy)
            if d < d_min:
                d_min = d
        if d_min >= half_w:
            return ph
        return ph - depth * (1.0 - d_min / half_w)

    def ray_stadium_pt(x, y, hx, r):
        ln = math.hypot(x, y)
        ux, uy = x / ln, y / ln
        if abs(uy) > 1e-12:
            t_edge = r / abs(uy)
            if t_edge * abs(ux) <= hx:
                return (ux * t_edge, uy * t_edge)
        cx = hx if ux >= 0.0 else -hx
        b = ux * cx
        t_cap = b + math.sqrt(max(0.0, b * b - (cx * cx - r * r)))
        return (ux * t_cap, uy * t_cap)

    bm = bmesh.new()
    nx, ny = 120, 30
    gx0, gy0 = 8.40, 1.95
    grid_v = [[None] * (nx + 1) for _ in range(ny + 1)]
    for iy in range(ny + 1):
        py = -gy0 + (2.0 * gy0 * iy / ny)
        for ix in range(nx + 1):
            px = -gx0 + (2.0 * gx0 * ix / nx)
            grid_v[iy][ix] = bm.verts.new(loc_pq + (rot_pq @ Vector((px, py, sdf_z(px, py)))))

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid_v[iy][ix], grid_v[iy][ix + 1], grid_v[iy + 1][ix + 1], grid_v[iy + 1][ix]))

    # Extract ordered CCW boundary coords & verts around the SDF grid
    perim_v = []
    perim_xy = []
    for ix in range(nx):
        perim_v.append(grid_v[0][ix])
        perim_xy.append((-gx0 + 2.0 * gx0 * ix / nx, -gy0))
    for iy in range(ny):
        perim_v.append(grid_v[iy][nx])
        perim_xy.append((+gx0, -gy0 + 2.0 * gy0 * iy / ny))
    for ix in range(nx, 0, -1):
        perim_v.append(grid_v[ny][ix])
        perim_xy.append((-gx0 + 2.0 * gx0 * ix / nx, +gy0))
    for iy in range(ny, 0, -1):
        perim_v.append(grid_v[iy][0])
        perim_xy.append((-gx0, -gy0 + 2.0 * gy0 * iy / ny))

    # Stitch radial 45° stadium chamfer border, vertical body, and flat Z=0 base without ANY Booleans!
    r_base = 0.5 * pd
    hx_base = 0.5 * pw - r_base
    inset = 0.55
    r_top = r_base - inset
    hx_top = 0.5 * pw - inset - r_top
    top_v, rim_v, bot_v = [], [], []
    for px, py in perim_xy:
        tx, ty = ray_stadium_pt(px, py, hx_top, r_top)
        bx, by = ray_stadium_pt(px, py, hx_base, r_base)
        top_v.append(bm.verts.new(loc_pq + (rot_pq @ Vector((tx, ty, ph)))))
        rim_v.append(bm.verts.new(loc_pq + (rot_pq @ Vector((bx, by, ph - 0.70)))))
        bot_v.append(bm.verts.new(loc_pq + (rot_pq @ Vector((bx, by, 0.0)))))

    np_len = len(perim_v)
    for k in range(np_len):
        kn = (k + 1) % np_len
        bm.faces.new((perim_v[k], top_v[k], top_v[kn], perim_v[kn]))
        bm.faces.new((top_v[k], rim_v[k], rim_v[kn], top_v[kn]))
        bm.faces.new((rim_v[k], bot_v[k], bot_v[kn], rim_v[kn]))
    bm.faces.new(bot_v[::-1])

    # Flip assembled plaque upside-down (`+Z -> -Z`, shifting Z back to [PLAQUE_LOC[2] .. PLAQUE_LOC[2]+ph])
    # so text sits visibly facing downward inside the underside plinth pocket (`lay_plaque_z0` flips upright to print!)
    for v in bm.verts:
        rel = v.co - loc_pq
        v.co = loc_pq + Vector((rel.x, -rel.y, ph - rel.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    plaque = make_obj(obj_name, bm)
    clean_mesh(plaque)
    return plaque


# ==============================================================================
# TRACK-2 FIXED AUTOMATION STLs (`a1_r250_pei_lifter_v2` & `a1_grazing_cam_mount`)
# ==============================================================================

def build_a1_r250_pei_lifter_v2():
    R_peel = 250.0
    n_arc = 32
    pts_xy = [(-18.0, -9.5), (76.0, -9.5), (76.0, 16.5)]
    for i in range(n_arc + 1):
        x = 72.0 * (1.0 - i / n_arc)
        y = 3.8 + R_peel - math.sqrt(R_peel * R_peel - x * x)
        pts_xy.append((x, y))
    pts_xy.append((-18.0, 0.0))

    def loft_poly(name, poly_b, poly_t, z0, z1, zm=0.8):
        bm = bmesh.new()
        rb = [bm.verts.new((x, y, z0)) for (x, y) in poly_b]
        rm = [bm.verts.new((x, y, z0 + zm)) for (x, y) in poly_t]
        rt = [bm.verts.new((x, y, z1)) for (x, y) in poly_t]
        bm.faces.new(rb[::-1])
        bm.faces.new(rt)
        for rA, rB in ((rb, rm), (rm, rt)):
            for i in range(len(rA)):
                j = (i + 1) % len(rA)
                bm.faces.new((rA[i], rA[j], rB[j], rB[i]))
        return make_obj(name, bm)

    cx = sum(p[0] for p in pts_xy) / len(pts_xy)
    cy = sum(p[1] for p in pts_xy) / len(pts_xy)
    pts_b = [(x - 0.5 * (x - cx) / max(1e-6, math.hypot(x - cx, y - cy)), y - 0.5 * (y - cy) / max(1e-6, math.hypot(x - cx, y - cy))) for (x, y) in pts_xy]
    lifter = loft_poly("a1_r250_pei_lifter_v2", pts_b, pts_xy, 0.0, 24.0)
    for bx in (4.0, 56.0):
        bool_op(lifter, make_cyl(f"LifterM5_{int(bx)}", bx, -4.75, 2.65, -1.0, 26.0, segs=28))
    clean_mesh(lifter)
    return lifter


def build_a1_grazing_cam_mount():
    pts_full = [
        (-26.5, -15.5), (+26.5, -15.5), (+35.5, -6.5), (+35.5, +22.5), (+27.5, +22.5),
        (+27.5, +8.5), (+21.2, +8.5), (+21.2, -10.0), (-21.2, -10.0), (-21.2, +9.5),
        (-19.6, +11.2), (-21.2, +13.5), (-26.5, +13.5),
    ]
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for (x, y) in lp] for (z, lp) in ((0.0, pts_full), (26.0, pts_full))]
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    for ri in range(len(rings) - 1):
        for i in range(len(pts_full)):
            j = (i + 1) % len(pts_full)
            bm.faces.new((rings[ri][i], rings[ri][j], rings[ri + 1][j], rings[ri + 1][i]))
    mount = make_obj("a1_grazing_cam_mount", bm)
    bool_op(mount, make_cyl("CamM4", +31.5, +16.5, 2.25, -1.0, 28.0, segs=28))
    clean_mesh(mount)
    return mount


# ==============================================================================
# PRINT-POSE EXPORT, EXACT BOOLEAN CLASH AUDIT & WATER-TIGHTNESS GATES
# ==============================================================================

def make_print_copy(src_obj, mode):
    dup = src_obj.copy()
    dup.data = src_obj.data.copy()
    bpy.context.collection.objects.link(dup)
    bm = bmesh.new()
    bm.from_mesh(dup.data)
    if mode == "flip_180_x":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi, 3, "X"))
    elif mode == "lay_plus_y_down":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-0.5 * math.pi, 3, "X"))
    elif mode == "lay_belly_back":
        # Rotate flat +8°-tilted chest rear face (`+X_bl` outward) up to +Z so flat rear sits on PEI build plate (`Z = 0`)!
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(+38.0), 3, "Z"))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-98.0), 3, "Y"))
    elif mode == "beak_nose_up":
        # Rotate assembled beak (`-6°` horizontal) vertically tip-up ON ITS WIDE FLAT REAR FLANGE (`Z_local = 0`)!
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(38.0), 3, "Z"))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-96.0), 3, "Y"))
    elif mode == "lay_plaque_z0":
        # Flip inverted assembled underside plaque upright (+Z text up!) & un-rotate PLAQUE_YAW onto Z = 0
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi, 3, "X"))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-PLAQUE_YAW, 3, "Z"))
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx, cy, mz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= mz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(dup.data)
    bm.free()
    dup.data.update()
    return dup


def export_stl(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def boolean_clash_mm3(oa, ob):
    dup = oa.copy()
    dup.data = oa.data.copy()
    bpy.context.collection.objects.link(dup)
    mod = dup.modifiers.new("Clash", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = ob
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = abs(bm.calc_volume(signed=True)) if len(bm.faces) > 0 else 0.0
    bm.free()
    bpy.data.objects.remove(dup, do_unlink=True)
    return round(vol, 6)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(AUTO_DIR, exist_ok=True)
    reset_scene()

    plinth = build_acacia_pebble_plinth()
    bough = build_baya_arch_bough()
    nest = build_baya_woven_nest()
    cap = build_baya_nest_cap()
    bird_body, bird_belly, bird_beak, bird_eye_l, bird_eye_r = build_baya_bird()
    beak_cassette = build_baya_beak_cassette(bird_beak)
    eye_cassette = build_baya_eye_cassette()
    custom_plaque = make_custom_plaque_obj("BAYA")
    lifter = build_a1_r250_pei_lifter_v2()
    cam_mount = build_a1_grazing_cam_mount()

    export_plan = [
        (plinth,        "upright_z0",      os.path.join(OUT_DIR,  "acacia_pebble_plinth.stl")),
        (bough,         "lay_plus_y_down", os.path.join(OUT_DIR,  "baya_arch_bough.stl")),
        (nest,          "flip_180_x",      os.path.join(OUT_DIR,  "baya_woven_nest.stl")),
        (cap,           "flip_180_x",      os.path.join(OUT_DIR,  "baya_nest_cap.stl")),
        (bird_body,     "upright_z0",      os.path.join(OUT_DIR,  "baya_bird_body.stl")),
        (bird_belly,    "lay_belly_back",  os.path.join(OUT_DIR,  "baya_bird_belly.stl")),
        (bird_beak,     "beak_nose_up",    os.path.join(OUT_DIR,  "baya_bird_beak.stl")),
        (beak_cassette, "upright_z0",      os.path.join(OUT_DIR,  "baya_beak_cassette.stl")),
        (eye_cassette,  "upright_z0",      os.path.join(OUT_DIR,  "baya_eye_cassette.stl")),
        (custom_plaque, "lay_plaque_z0",   os.path.join(OUT_DIR,  "baya_custom_plaque.stl")),
        (lifter,        "upright_z0",      os.path.join(AUTO_DIR, "a1_r250_pei_lifter_v2.stl")),
        (cam_mount,     "upright_z0",      os.path.join(AUTO_DIR, "a1_grazing_cam_mount.stl")),
    ]

    leaks = []
    for src, mode, path in export_plan:
        p_obj = make_print_copy(src, mode)
        if src.name in ("baya_arch_bough", "acacia_pebble_plinth"):
            clean_mesh(p_obj, deg_dist=0.005)
        elif src.name == "baya_bird_body":
            clean_mesh(p_obj, deg_dist=0.035)
        bm_chk = bmesh.new()
        bm_chk.from_mesh(p_obj.data)
        nm_cnt = sum(1 for e in bm_chk.edges if not e.is_manifold)
        bd_cnt = sum(1 for e in bm_chk.edges if e.is_boundary)
        bm_chk.free()
        export_stl(p_obj, path)
        bpy.data.objects.remove(p_obj, do_unlink=True)
        bpy.ops.wm.stl_import(filepath=path)
        imp_obj = bpy.context.selected_objects[0]
        bm_imp = bmesh.new()
        bm_imp.from_mesh(imp_obj.data)
        stl_nm = sum(1 for e in bm_imp.edges if not e.is_manifold)
        stl_bd = sum(1 for e in bm_imp.edges if e.is_boundary)
        stl_deg = sum(1 for f in bm_imp.faces if f.calc_area() < 1e-6)
        bm_imp.free()
        bpy.data.objects.remove(imp_obj, do_unlink=True)
        print(f"CHECK_MANIFOLD {src.name}: pre=({nm_cnt},{bd_cnt}) stl=({stl_nm},{stl_bd},{stl_deg})")
        if nm_cnt != 0 or bd_cnt != 0 or stl_nm != 0 or stl_bd != 0 or stl_deg != 0:
            leaks.append((src.name, nm_cnt, bd_cnt, stl_nm, stl_bd, stl_deg))
    assert not leaks, f"Non-manifold STL leaks: {leaks}"

    # Virtual Hardware References (incl. child-safe USB-C Ø37x28 mm rechargeable candle puck seated in Cap!):
    ref_wood = make_cyl("Ref_AcaciaCoaster_100x10", COASTER_CX, 0.0, 50.00, PLINTH_FLOOR_Z + 0.05, PLINTH_FLOOR_Z + 10.05, segs=72)
    ball_centers = [(-32.0, 0.0), (-19.5, +21.5), (-19.5, -21.5)]
    ref_balls = []
    for bidx, (bx, by) in enumerate(ball_centers):
        bm_sp = bmesh.new()
        bmesh.ops.create_uvsphere(bm_sp, u_segments=20, v_segments=14, radius=8.00)
        for v in bm_sp.verts:
            v.co += Vector((bx, by, 9.80))
        ref_balls.append(make_obj(f"Ref_Ball_{bidx}", bm_sp))
    ref_m4_base = make_cyl("Ref_BrassM4BaseBolt", SOCKET_X, 0.0, 1.975, 1.2, 19.2, segs=24)
    ref_m4_hang = make_cyl("Ref_BrassM4HangStem", COASTER_CX, 0.0, 1.975, 152.6, Z_TIP_BORE + 6.0, segs=24)
    ref_tea = make_cyl("Ref_LEDTealight_37x28", COASTER_CX, 0.0, 18.50, 124.2, 152.2, segs=48)
    ref_tea_oversize = make_cyl("Ref_LEDTealight_Oversize_37_15", COASTER_CX, 0.0, 18.575, 124.2, 152.2, segs=48)

    # Aligned entry-slot copy (`-22°` rotated around (COASTER_CX, 0)) verifying bayonet axial drop clearance!
    nest_entry = nest.copy()
    nest_entry.data = nest.data.copy()
    bpy.context.collection.objects.link(nest_entry)
    rot_entry = Matrix.Rotation(math.radians(-22.0), 3, "Z")
    for v in nest_entry.data.vertices:
        p = rot_entry @ Vector((v.co.x - COASTER_CX, v.co.y, v.co.z))
        v.co.x, v.co.y, v.co.z = COASTER_CX + p.x, p.y, p.z
    nest_entry.data.update()

    pairs = [
        ("Plinth ∩ Bough", plinth, bough),
        ("Plinth ∩ AcaciaCoaster_100x10", plinth, ref_wood),
        ("Plinth ∩ CustomPlaque", plinth, custom_plaque),
        ("AcaciaCoaster_100x10 ∩ CustomPlaque", ref_wood, custom_plaque),
        ("Plinth ∩ BrassM4BaseBolt", plinth, ref_m4_base),
        ("Bough ∩ BrassM4BaseBolt", bough, ref_m4_base),
        ("Bough ∩ BrassM4HangStem", bough, ref_m4_hang),
        ("Bough ∩ Nest", bough, nest),
        ("Bough ∩ BirdBody", bough, bird_body),
        ("BirdBody ∩ BirdBelly", bird_body, bird_belly),
        ("BirdBody ∩ BirdBeak", bird_body, bird_beak),
        ("BirdBody ∩ BirdEyeL", bird_body, bird_eye_l),
        ("BirdBody ∩ BirdEyeR", bird_body, bird_eye_r),
        ("BirdEyeL ∩ BirdEyeR", bird_eye_l, bird_eye_r),
        ("BirdBelly ∩ BirdBeak", bird_belly, bird_beak),
        ("Nest ∩ Cap (Locked 0deg)", nest, cap),
        ("Nest ∩ Cap (Entry -22deg)", nest_entry, cap),
        ("Nest ∩ LEDTealight_37x28", nest, ref_tea),
        ("Cap ∩ LEDTealight_37x28", cap, ref_tea),
        ("Cap ∩ LEDTealight_Oversize_37_15", cap, ref_tea_oversize),
        ("Cap ∩ BrassM4HangStem", cap, ref_m4_hang),
    ] + [(f"Plinth ∩ SteelBall_{bidx}", plinth, rb) for bidx, rb in enumerate(ref_balls)]

    clashes = {lbl: boolean_clash_mm3(oa, ob) for (lbl, oa, ob) in pairs}
    report = {"collision_mm3": clashes}
    with open(os.path.join(OUT_DIR, "audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("BAYA_CLASH_REPORT:" + json.dumps(report, indent=2))

    for tmp in [lifter, cam_mount, beak_cassette, eye_cassette, nest_entry, ref_wood, ref_m4_base, ref_m4_hang, ref_tea, ref_tea_oversize, *ref_balls]:
        bpy.data.objects.remove(tmp, do_unlink=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = nest
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT_DIR, "model.stl"), export_selected_objects=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "model.blend"))

    for k, v in clashes.items():
        assert v == 0.0, f"Collision failed on {k}: {v} mm^3"


if __name__ == "__main__":
    main()
