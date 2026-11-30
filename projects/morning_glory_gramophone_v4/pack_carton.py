#!/usr/bin/env python3
"""Knock-down shipping carton + die-cut EPE inserts for the Morning-Glory Gramophone (Ideator-05, Node 260).

Blender 5.0.1, headless:  blender --background --python pack_carton.py

Layout (3-ply kraft RSC, 3 mm walls, all EPE = die-cut 25 kg/m3 sheets laminated to height):
  Tier 1  base assembly as shipped from the bench: acacia coaster + VHB + movement + drum, record pressed on,
          neck pressed into its deck seat.            EPE: bottom pad / O102.5 ring layer / neck-hull layer
          with top-opening pockets for the tonearm (chrome ball fitted) and the Ipomoea heart-leaf clip.
  Sep     3 mm corrugated separator.
  Tier 2  horn mouth-down on a support sheet, held by a collar (horn mouth hull) and a top cap (blind socket
          pocket: a ring sheet with the socket hole under a solid roof sheet).

Checks: closed-state Exact Booleans for every part vs every EPE piece and the box wall shell, EPE vs EPE,
EPE manifoldness, then ceil-cm volumetric weight for the Shiprocket / Delhivery slab (L x W x H / 5000).
v4.4b (Critic-03 notes): the top cap is a ring sheet + solid roof sheet, so the horn socket pocket is blind; a
foam-web audit measures the thinnest EPE between every pocket and the box wall, between pockets cut from the same
sheet, under every pocket floor and over the horn (all must be >= MIN_FOAM), plus every part's clearance to the
box walls/floor/lid; the leaf pocket moved 2.5 mm inboard. The blind pockets are expressed as the laminated
through-cut sheets a converter would die-cut, exported as epe_dielines.svg + epe_dielines.dxf.
Writes carton_audit.json, epe_dielines.svg/.dxf, previews/carton_pack.png (cutaway) and
previews/carton_plan_tier1.png (tier-1 plan view). Both editions are audited.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
WALL = 3.0
INNER_XY = 125.0                     # inner cavity; the horn's widest bead is 113.4 mm
PAD = 5.0                            # bottom EPE pad
Z_LIFT = 5.9                         # assembled frame has the coaster bottom at z = -0.90 -> sits on the pad
CLEAR = 1.0                          # EPE pocket clearance (EPE also compresses ~0.5 mm)
SEP = 3.0
SUPPORT = 3.0
COLLAR_H = 20.0
CAP_H = 10.0
CAP_OVER = 5.0                       # cap rises 5 mm above the horn's socket end
MIN_FOAM = 2.0                       # every die-cut web, floor and roof must keep >= 2 mm of EPE (Critic-03)
LEAF_POCKET = (-58.5, 7.0, -3.4, 38.0)   # x0, y0, x1, y1 of the heart-leaf pocket (v4.4b: 2.5 mm inboard -> 4 mm wall web)
HULLS = {}                           # 2D pocket outlines by cutter name (foam-web audit + die-line export)
SHARED = {"leaf_h": None}            # leaf height measured in the Ipomoea pass, reused for the Classic insert


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def poly_gap(P, Q):
    """Minimum foam web between two convex pocket outlines; 0.0 if they overlap (separating-axis test)."""
    def axes(R):
        return [(R[i][1] - R[(i + 1) % len(R)][1], R[(i + 1) % len(R)][0] - R[i][0]) for i in range(len(R))]
    separated = False
    for ax, ay in axes(P) + axes(Q):
        pp = [x * ax + y * ay for x, y in P]
        qq = [x * ax + y * ay for x, y in Q]
        if max(pp) < min(qq) or max(qq) < min(pp):
            separated = True
            break
    if not separated:
        return 0.0
    d = min(seg_dist(p, Q[i], Q[(i + 1) % len(Q)]) for p in P for i in range(len(Q)))
    return min(d, min(seg_dist(q, P[i], P[(i + 1) % len(P)]) for q in Q for i in range(len(P))))


def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def box(name, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x0 + (v.co.x + 0.5) * (x1 - x0), y0 + (v.co.y + 0.5) * (y1 - y0),
                       z0 + (v.co.z + 0.5) * (z1 - z0)))
    return mesh_obj(name, bm)


def cylinder(name, cx, cy, r, z0, z1, segs=96):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=z1 - z0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, 0.5 * (z0 + z1)))
    return mesh_obj(name, bm)


def hull_prism(name, pts2d, z0, z1, offset):
    """Vertical prism over the convex hull of 2D points, grown outward by `offset` (Minkowski with a circle)."""
    grown = []
    for (x, y) in pts2d:
        for k in range(12):
            a = 2.0 * math.pi * k / 12
            grown.append((x + offset * math.cos(a), y + offset * math.sin(a)))
    # Andrew monotone-chain convex hull
    P = sorted(set((round(x, 4), round(y, 4)) for x, y in grown))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in P:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(P):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    HULLS[name] = hull                  # kept for the foam-web audit and the die-line export
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for (x, y) in hull]
    top = [bm.verts.new((x, y, z1)) for (x, y) in hull]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(hull)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return mesh_obj(name, bm)


def world_verts(ob):
    return [ob.matrix_world @ v.co for v in ob.data.vertices]


def boolean(target, cutter, op):
    mod = target.modifiers.new(name="b", type="BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)


def cut(target, cutter):
    boolean(target, cutter, "DIFFERENCE")
    bpy.data.objects.remove(cutter, do_unlink=True)


def volume(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    v = bm.calc_volume(signed=False)
    bm.free()
    return v


def intersection_volume(a, b):
    tmp = a.copy()
    tmp.data = a.data.copy()
    bpy.context.collection.objects.link(tmp)
    tmp.data.transform(tmp.matrix_world)
    tmp.matrix_world = Matrix.Identity(4)
    cb = b.copy()
    cb.data = b.data.copy()
    bpy.context.collection.objects.link(cb)
    cb.data.transform(cb.matrix_world)
    cb.matrix_world = Matrix.Identity(4)
    boolean(tmp, cb, "INTERSECT")
    v = volume(tmp) if len(tmp.data.polygons) else 0.0
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.objects.remove(cb, do_unlink=True)
    return v


def non_manifold_edges(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    n = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return n


def load_parts(blend, names, rename_prefix):
    with bpy.data.libraries.load(os.path.join(HERE, blend), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    out = {}
    for o in dst.objects:
        bpy.context.collection.objects.link(o)
        o.name = rename_prefix + o.name
        out[o.name[len(rename_prefix):]] = o
    return out


def import_stl(path, name):
    bpy.ops.wm.stl_import(filepath=path)
    ob = bpy.context.selected_objects[0]
    ob.name = name
    return ob


def pack(edition):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ipo = edition == "ipomoea"
    blend = "model_ipomoea.blend" if ipo else "model.blend"
    pre = "ipo_" if ipo else ""
    want = [pre + n for n in ("cabinet_drum", "swan_neck", "record_platter", "tonearm", "chrome_ball")]
    if ipo:
        want.append("heart_leaf_clip")
    parts = load_parts(blend, set(want), "pk_")
    cab, neck, rec = parts[pre + "cabinet_drum"], parts[pre + "swan_neck"], parts[pre + "record_platter"]
    arm, ball = parts[pre + "tonearm"], parts[pre + "chrome_ball"]
    coaster = cylinder("pk_acacia_coaster", 0.0, 0.0, 50.45, -0.90, 9.10, 160)
    tier1 = [coaster, cab, neck, rec]
    for o in tier1:
        o.location.z += Z_LIFT
    bpy.context.view_layer.update()
    neck_top = max(v.z for v in world_verts(neck))
    t1 = neck_top + 2.0                                      # top of tier-1 EPE
    zb = PAD + 41.3 + 1.2                                    # coaster + drum + record stack height + clearance

    epe = []
    epe.append(box("epe_pad", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, 0.0, PAD - 0.05))
    layer_b = box("epe_ring_layer", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, PAD, zb - 0.05)
    cut(layer_b, cylinder("cut_base", 0.0, 0.0, 50.45 + 0.8, PAD - 1.0, zb + 1.0, 160))
    epe.append(layer_b)
    layer_c = box("epe_neck_layer", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, zb, t1)
    neck_pts = [(v.x, v.y) for v in world_verts(neck) if v.z >= zb - 0.5]
    cut(layer_c, hull_prism("cut_neck", neck_pts, zb - 1.0, t1 + 1.0, 1.5))
    # Tonearm (chrome ball fitted) and leaf ride in top-opening pockets in the free left half of the layer.
    arm_v = world_verts(arm) + world_verts(ball)
    ax0, ay0, az0 = min(v.x for v in arm_v), min(v.y for v in arm_v), min(v.z for v in arm_v)
    ax1, ay1, az1 = max(v.x for v in arm_v), max(v.y for v in arm_v), max(v.z for v in arm_v)
    arm_h = az1 - az0
    d_arm = Vector((-58.0 - ax0, -50.0 - ay0, (t1 - CLEAR - arm_h) - az0))
    for o in (arm, ball):
        o.location += d_arm
    bpy.context.view_layer.update()
    arm_pts = [(v.x, v.y) for v in world_verts(arm) + world_verts(ball)]
    cut(layer_c, hull_prism("cut_arm", arm_pts, t1 - CLEAR - arm_h - CLEAR, t1 + 1.0, CLEAR))
    pocket_items = [arm, ball]
    # One die-cut insert for both editions: the leaf pocket is always cut (empty in the Classic box), at the same
    # depth - main() packs the Ipomoea box first and hands its real leaf height to the Classic pass.
    lp_x0, lp_y0, lp_x1, lp_y1 = LEAF_POCKET
    leaf_h = SHARED["leaf_h"]
    leaf = parts.get("heart_leaf_clip")
    if leaf is not None:
        # Undo the 15-deg mounting angle so the leaf lies square in its pocket.
        lv = world_verts(leaf)
        cx = sum(v.x for v in lv) / len(lv)
        cy = sum(v.y for v in lv) / len(lv)
        leaf.data.transform(Matrix.Translation((cx, cy, 0.0)) @ Matrix.Rotation(math.radians(-15.0), 4, "Z")
                            @ Matrix.Translation((-cx, -cy, 0.0)))
        lv = world_verts(leaf)
        lx0, ly0, lz0 = min(v.x for v in lv), min(v.y for v in lv), min(v.z for v in lv)
        leaf_h = max(v.z for v in lv) - lz0
        SHARED["leaf_h"] = leaf_h
        leaf.location += Vector((lp_x0 + 1.0 - lx0, lp_y0 + 1.0 - ly0, (t1 - CLEAR - leaf_h) - lz0))
        bpy.context.view_layer.update()
        lv = world_verts(leaf)
        assert max(v.x for v in lv) <= lp_x1 - 0.5 and max(v.y for v in lv) <= lp_y1 - 0.5, "leaf pocket too small"
        pocket_items.append(leaf)
    assert leaf_h is not None, "pack the Ipomoea edition first so the shared leaf pocket depth is known"
    lp = box("cut_leaf", lp_x0, lp_x1, lp_y0, lp_y1, t1 - CLEAR - leaf_h - CLEAR, t1 + 1.0)
    cut(layer_c, lp)
    epe.append(layer_c)

    z_sep = t1 + 0.05
    sep = box("corrugated_separator", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, z_sep, z_sep + SEP)
    support = box("epe_support_sheet", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2,
                  z_sep + SEP + 0.05, z_sep + SEP + SUPPORT)
    z_mouth = z_sep + SEP + SUPPORT + 0.05
    bloom = import_stl(os.path.join(HERE, "ipomoea_bloom.stl" if ipo else "morning_glory_bloom.stl"), "pk_bloom")
    bloom.location = (0.0, 0.0, z_mouth)
    bpy.context.view_layer.update()
    bv = world_verts(bloom)
    z_top_bloom = max(v.z for v in bv)
    collar = box("epe_collar", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, z_mouth, z_mouth + COLLAR_H)
    cut(collar, hull_prism("cut_mouth", [(v.x, v.y) for v in bv if v.z <= z_mouth + COLLAR_H + 0.5],
                           z_mouth - 1.0, z_mouth + COLLAR_H + 1.0, 0.8))
    z_cap0 = z_top_bloom - (CAP_H - CAP_OVER)
    # v4.4b (Critic-03): the cap is two laminated die-cut sheets so the socket pocket is BLIND - a ring sheet holds
    # the horn's small end with 1 mm clearance and a solid roof sheet keeps EPE between the spigot and the lid.
    z_roof0 = z_top_bloom + CLEAR
    cap = box("epe_top_cap_ring", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, z_cap0, z_roof0)
    cut(cap, hull_prism("cut_socket", [(v.x, v.y) for v in bv if v.z >= z_cap0 - 0.5], z_cap0 - 1.0,
                        z_roof0 + 1.0, 0.8))
    roof = box("epe_top_cap_roof", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, z_roof0 + 0.05,
               z_cap0 + CAP_H)
    epe += [sep, support, collar, cap, roof]
    inner_h = z_cap0 + CAP_H + 0.05

    outer = box("kraft_rsc_outer", -INNER_XY / 2 - WALL, INNER_XY / 2 + WALL, -INNER_XY / 2 - WALL,
                INNER_XY / 2 + WALL, -WALL, inner_h + WALL)
    shell = outer
    cut(shell, box("cavity", -INNER_XY / 2, INNER_XY / 2, -INNER_XY / 2, INNER_XY / 2, 0.0, inner_h))
    shell.name = "kraft_rsc_wall_shell"

    products = tier1 + [bloom] + pocket_items
    pairs = [(p, e) for p in products for e in epe + [shell]]
    pairs += [(e1, e2) for i, e1 in enumerate(epe) for e2 in epe[i + 1:]]
    pairs += [(e, shell) for e in epe]
    pairs += [(p1, p2) for i, p1 in enumerate(products) for p2 in products[i + 1:]
              if not ({p1.name, p2.name} & {cab.name, neck.name, rec.name, coaster.name}
                      and {p1.name, p2.name} <= {cab.name, neck.name, rec.name, coaster.name})
              and not {p1.name, p2.name} == {arm.name, ball.name}]
    worst, worst_pair = 0.0, ""
    for a, b in pairs:
        v = intersection_volume(a, b)
        if v > worst:
            worst, worst_pair = v, f"{a.name} x {b.name}"
    nm = sum(non_manifold_edges(e) for e in epe)
    # Foam-web audit (Critic-03 v4.4 note): thinnest EPE between every pocket and the box wall, between pockets cut
    # from the same sheet, under every pocket floor and over the horn socket; every value must be >= MIN_FOAM.
    hw = INNER_XY / 2
    ring = [(51.25 * math.cos(2 * math.pi * k / 160), 51.25 * math.sin(2 * math.pi * k / 160)) for k in range(160)]
    leaf_rect = [(lp_x0, lp_y0), (lp_x1, lp_y0), (lp_x1, lp_y1), (lp_x0, lp_y1)]
    # The neck layer's blind pockets are made the way EPE converters make them: laminated through-cut sheets,
    # split at each pocket floor (the neck hull runs through every sheet).
    arm_floor, leaf_floor = t1 - CLEAR - arm_h - CLEAR, t1 - CLEAR - leaf_h - CLEAR
    neck_pk = [("neck_hull", HULLS["cut_neck"], zb), ("tonearm_pocket", HULLS["cut_arm"], arm_floor),
               ("leaf_pocket", leaf_rect, leaf_floor)]
    levels = sorted(set(round(z, 3) for z in (zb, arm_floor, leaf_floor, t1)))
    neck_sheets = [(f"epe_neck_layer_{'abcd'[k]}", z0, z1, [(n, p) for n, p, f in neck_pk if f <= z0 + 1e-3])
                   for k, (z0, z1) in enumerate(zip(levels[:-1], levels[1:]))]
    sheets = ([("epe_pad", 0.0, PAD - 0.05, []),
               ("epe_ring_layer", PAD, zb - 0.05, [("base_ring", ring)])]
              + neck_sheets
              + [("epe_support_sheet", z_sep + SEP + 0.05, z_sep + SEP + SUPPORT, []),
                 ("epe_collar", z_mouth, z_mouth + COLLAR_H, [("horn_mouth", HULLS["cut_mouth"])]),
                 ("epe_top_cap_ring", z_cap0, z_roof0, [("horn_socket", HULLS["cut_socket"])]),
                 ("epe_top_cap_roof", z_roof0 + 0.05, z_cap0 + CAP_H, [])])
    webs = {}
    for sname, _, _, pk in sheets:
        for pname, poly in pk:
            webs[f"{sname}: {pname} <-> box wall"] = round(min(min(hw - abs(x), hw - abs(y)) for x, y in poly), 2)
        for i in range(len(pk)):
            for j in range(i + 1, len(pk)):
                webs[f"{sname}: {pk[i][0]} <-> {pk[j][0]}"] = round(poly_gap(pk[i][1], pk[j][1]), 2)
    floors = {"epe_pad under the acacia base": round(PAD - 0.05, 2),
              "epe_neck_layer under the tonearm pocket": round(arm_floor - zb, 2),
              "epe_neck_layer under the leaf pocket": round(leaf_floor - zb, 2),
              "epe_support_sheet under the horn mouth": round(SUPPORT - 0.05, 2),
              "epe_top_cap_roof over the horn socket": round(z_cap0 + CAP_H - (z_roof0 + 0.05), 2)}
    margins = {}
    for p in products:
        vs = world_verts(p)
        margins[p.name] = {"to_side_walls_mm": round(min(min(hw - abs(v.x), hw - abs(v.y)) for v in vs), 2),
                           "to_floor_mm": round(min(v.z for v in vs), 2),
                           "to_lid_mm": round(inner_h - max(v.z for v in vs), 2)}
    min_web = min(list(webs.values()) + list(floors.values()))
    min_margin = min(min(m.values()) for m in margins.values())
    foam_ok = min_web >= MIN_FOAM and min_margin >= MIN_FOAM
    dielines = [{"sheet": s, "thickness_mm": round(z1 - z0, 2),
                 "pockets": [{"name": n, "outline_xy_mm": [[round(x, 3), round(y, 3)] for x, y in poly]}
                             for n, poly in pk]} for s, z0, z1, pk in sheets]
    outer_mm = [INNER_XY + 2 * WALL, INNER_XY + 2 * WALL, round(inner_h + 2 * WALL, 1)]
    ceil_cm = [math.ceil(d / 10.0) for d in outer_mm]
    vol_kg = ceil_cm[0] * ceil_cm[1] * ceil_cm[2] / 5000.0
    slab = 0.5 * math.ceil(vol_kg / 0.5 - 1e-9)
    res = {
        "edition": edition, "outer_box_mm": outer_mm, "inner_cavity_mm": [INNER_XY, INNER_XY, round(inner_h, 1)],
        "ceil_cm": ceil_cm, "ceil_cm_volumetric_kg": round(vol_kg, 3), "chargeable_slab_kg": slab,
        "tier1_top_mm": round(t1, 1), "closed_state_pairs_checked": len(pairs),
        "max_closed_boolean_clash_mm3": round(worst, 6), "worst_pair": worst_pair,
        "all_closed_booleans_zero": worst < 1e-3, "epe_pieces": len(epe), "epe_non_manifold_edges": nm,
        "min_foam_required_mm": MIN_FOAM, "foam_webs_mm": webs, "foam_floors_and_roof_mm": floors,
        "part_margins_mm": margins, "min_foam_web_mm": round(min_web, 2), "min_part_margin_mm": round(min_margin, 2),
        "foam_ok": foam_ok,
    }
    print(f"CARTON[{edition}] outer {outer_mm} mm, ceil-cm {ceil_cm} -> {vol_kg:.3f} kg volumetric -> "
          f"{slab:.1f} kg slab; {len(pairs)} closed-state pairs, max clash {worst:.6f} mm3 ({worst_pair or 'none'}); "
          f"EPE non-manifold edges {nm}; thinnest foam {min_web:.2f} mm, closest part-to-wall {min_margin:.2f} mm "
          f"({'OK' if foam_ok else 'FAIL'} vs {MIN_FOAM} mm)")
    for k, v in list(webs.items()) + list(floors.items()):
        print(f"   foam  {v:7.2f} mm  {k}")
    return res, products, epe, shell, dielines


def render(products, epe, shell, out_png, plan_png=None):
    """Cutaway: the front half (y < 0) of the box and EPE is removed so every nested part is visible.
    plan_png (optional): orthographic top view of tier 1 with tier 2 hidden, rendered before the cutaway."""
    def mat(name, rgba, rough, metal=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        return m
    kraft = mat("Kraft", (0.48, 0.33, 0.19, 1.0), 0.85)
    foam = mat("EPE", (0.85, 0.86, 0.87, 1.0), 0.9)
    colors = {"coaster": ((0.42, 0.24, 0.10, 1.0), 0.4, 0.0), "cabinet": ((0.86, 0.80, 0.68, 1.0), 0.58, 0.0),
              "neck": ((0.80, 0.58, 0.27, 1.0), 0.3, 0.9), "bloom": ((0.80, 0.58, 0.27, 1.0), 0.3, 0.9),
              "record": ((0.03, 0.03, 0.035, 1.0), 0.3, 0.0), "tonearm": ((0.80, 0.58, 0.27, 1.0), 0.3, 0.9),
              "ball": ((0.92, 0.92, 0.94, 1.0), 0.06, 1.0), "leaf": ((0.15, 0.34, 0.22, 1.0), 0.6, 0.0)}
    ipo = any("ipo_" in p.name for p in products)
    if ipo:
        colors.update({"neck": ((0.147, 0.342, 0.223, 1.0), 0.6, 0.0), "bloom": ((0.905, 0.457, 0.552, 1.0), 0.55, 0.0),
                       "record": ((0.042, 0.050, 0.060, 1.0), 0.45, 0.0),
                       "tonearm": ((0.485, 0.319, 0.147, 1.0), 0.55, 0.0)})
    for p in products:
        key = next((k for k in colors if k in p.name), "cabinet")
        c, r, m = colors[key]
        p.data.materials.clear()
        p.data.materials.append(mat("M_" + p.name, c, r, m))
        for f in p.data.polygons:
            f.use_smooth = key in ("bloom", "neck", "ball", "leaf", "coaster")
    for e in epe + [shell]:
        e.data.materials.clear()
        e.data.materials.append(kraft if e is shell or "separator" in e.name else foam)
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -WALL - 0.1))
    bpy.context.active_object.data.materials.append(mat("Floor", (0.62, 0.57, 0.50, 1.0), 0.8))
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.93, 0.90, 0.85, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    if plan_png:
        # Plan view of tier 1 as the packer sees it before the separator goes in: every part seated in its pocket
        # (no cutaway, so nothing appears to float outside the foam).
        tier2 = [o for o in products + epe if "bloom" in o.name or o.name.startswith(("corrugated", "epe_support",
                                                                                    "epe_collar", "epe_top_cap"))]
        tier2.append(shell)             # the RSC lid would hide everything from above
        for o in tier2:
            o.hide_render = True
        top = bpy.data.lights.new("Top", "AREA")
        top.energy, top.size = 350000.0, 400.0
        top_o = bpy.data.objects.new("Top", top)
        bpy.context.collection.objects.link(top_o)
        top_o.location = (-60.0, -90.0, 600.0)
        top_o.rotation_euler = (Vector((0, 0, 0)) - top_o.location).to_track_quat("-Z", "Y").to_euler()
        pc = bpy.data.cameras.new("PlanCam")
        pc.type, pc.ortho_scale, pc.clip_start, pc.clip_end = "ORTHO", 142.0, 1.0, 50000.0
        pco = bpy.data.objects.new("PlanCam", pc)
        bpy.context.collection.objects.link(pco)
        pco.location = (0.0, 0.0, 900.0)
        pco.rotation_euler = (0.0, 0.0, 0.0)
        sc.camera = pco
        sc.render.resolution_x = sc.render.resolution_y = 1000
        sc.render.filepath = plan_png
        bpy.ops.render.render(write_still=True)
        print("Rendered:", plan_png)
        for o in tier2:
            o.hide_render = False
        bpy.data.objects.remove(top_o, do_unlink=True)
    for e in epe + [shell]:
        cut(e, box("half_" + e.name, -400, 400, -400, 0.0, -100, 600))
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1200
    for nm, loc, en in (("Key", (-300, -420, 460), 700000.0), ("Fill", (380, -260, 220), 250000.0)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.size = en, 300.0
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 110)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.clip_start, cam_d.clip_end, cam_d.lens = 1.0, 50000.0, 50.0
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    cam.location = (210.0, -520.0, 330.0)
    cam.rotation_euler = (Vector((0.0, 0.0, 118.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print("Rendered:", out_png)


def write_dielines(dielines, svg_path, dxf_path):
    """Vendor die-line files for the one shared EPE insert set: every sheet's 125 x 125 mm outline plus its pocket
    cut paths (mm, origin at the sheet centre). SVG for review/quotes, ASCII DXF R12 (closed POLYLINEs, one layer per
    sheet) for the die-maker. Generated from the same outlines the Boolean and foam-web audits use."""
    hw = INNER_XY / 2
    pitch, cols = INNER_XY + 30.0, 4
    rows = math.ceil(len(dielines) / cols)
    W, H = cols * pitch + 10.0, rows * (pitch + 14.0) + 24.0
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}mm" height="{H:.0f}mm" viewBox="0 0 {W:.1f} {H:.1f}">',
           f'<rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="#ffffff"/>',
           f'<text x="10" y="12" font-family="Helvetica" font-size="6">Morning-Glory Gramophone (Node 260) - EPE 25 kg/m3 '
           f'die-lines, mm, 1:1. Red = through-cut pocket. Outer box {INNER_XY + 2 * WALL:.0f} x {INNER_XY + 2 * WALL:.0f} mm '
           f'3-ply RSC.</text>']
    dxf = ["0", "SECTION", "2", "ENTITIES"]

    def dxf_poly(layer, pts, ox, oy):
        dxf.extend(["0", "POLYLINE", "8", layer, "66", "1", "70", "1"])
        for x, y in pts:
            dxf.extend(["0", "VERTEX", "8", layer, "10", f"{x + ox:.3f}", "20", f"{y + oy:.3f}"])
        dxf.extend(["0", "SEQEND", "8", layer])
    for i, d in enumerate(dielines):
        cx = 5.0 + (i % cols) * pitch + pitch / 2
        cy = 24.0 + (i // cols) * (pitch + 14.0) + pitch / 2
        svg.append(f'<rect x="{cx - hw:.2f}" y="{cy - hw:.2f}" width="{INNER_XY:.2f}" height="{INNER_XY:.2f}" '
                   f'fill="#eef0f2" stroke="#000" stroke-width="0.35"/>')
        svg.append(f'<text x="{cx - hw:.1f}" y="{cy + hw + 7:.1f}" font-family="Helvetica" font-size="5">'
                   f'{i + 1}. {d["sheet"]} - t {d["thickness_mm"]:.2f} mm</text>')
        layer = d["sheet"].upper()
        dxf_poly(layer, [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)], i * pitch, 0.0)
        for pk in d["pockets"]:
            pts = pk["outline_xy_mm"]
            svg.append('<polygon points="' + " ".join(f"{cx + x:.3f},{cy - y:.3f}" for x, y in pts)
                       + '" fill="#ffffff" stroke="#d00" stroke-width="0.35"/>')
            dxf_poly(layer, pts, i * pitch, 0.0)
    svg.append("</svg>")
    dxf.extend(["0", "ENDSEC", "0", "EOF"])
    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(svg) + "\n")
    with open(dxf_path, "w", encoding="ascii") as fh:
        fh.write("\n".join(dxf) + "\n")


def main():
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    audit_only = "--audit-only" in argv          # verifier mode: no render, audit JSON written to the given path
    out_json = argv[argv.index("--audit-only") + 1] if audit_only else os.path.join(HERE, "carton_audit.json")
    out_dir = os.path.dirname(os.path.abspath(out_json))
    results, per_ed = {}, {}
    for ed in ("ipomoea", "classic"):          # Ipomoea first: it measures the shared leaf-pocket depth
        res, products, epe, shell, dl = pack(ed)
        results[ed], per_ed[ed] = res, dl
        if ed == "ipomoea" and not audit_only:
            render(products, epe, shell, os.path.join(HERE, "previews", "carton_pack.png"),
                   os.path.join(HERE, "previews", "carton_plan_tier1.png"))
    results = {ed: results[ed] for ed in ("classic", "ipomoea")}
    # One shared insert set: sheets that are identical in both editions are cut once; the horn collar and cap ring
    # follow each horn's own outline, so those two sheets get a Classic and an Ipomoea die.
    dielines = []
    for dc, di in zip(per_ed["classic"], per_ed["ipomoea"]):
        if dc == di:
            dielines.append(dict(dc, editions="both"))
        else:
            dielines.append(dict(dc, sheet=dc["sheet"] + " (classic)", editions="classic"))
            dielines.append(dict(di, sheet=di["sheet"] + " (ipomoea)", editions="ipomoea"))
    write_dielines(dielines, os.path.join(out_dir, "epe_dielines.svg"), os.path.join(out_dir, "epe_dielines.dxf"))
    ok = all(r["all_closed_booleans_zero"] and r["epe_non_manifold_edges"] == 0 and r["foam_ok"]
             for r in results.values())
    summary = {
        "mcts_node_id": "260",
        "outer_box_mm": results["ipomoea"]["outer_box_mm"],
        "inner_cavity_mm": results["ipomoea"]["inner_cavity_mm"],
        "ceil_cm_volumetric_kg": max(r["ceil_cm_volumetric_kg"] for r in results.values()),
        "chargeable_slab_kg": max(r["chargeable_slab_kg"] for r in results.values()),
        "clears_one_kg_shiprocket_slab": max(r["ceil_cm_volumetric_kg"] for r in results.values()) <= 1.0,
        "closed_state_pairs_checked": sum(r["closed_state_pairs_checked"] for r in results.values()),
        "max_closed_boolean_clash_mm3": max(r["max_closed_boolean_clash_mm3"] for r in results.values()),
        "all_closed_booleans_zero": all(r["all_closed_booleans_zero"] for r in results.values()),
        "epe_non_manifold_edges": sum(r["epe_non_manifold_edges"] for r in results.values()),
        "min_foam_web_mm": min(r["min_foam_web_mm"] for r in results.values()),
        "min_part_margin_mm": min(r["min_part_margin_mm"] for r in results.values()),
        "foam_ok": all(r["foam_ok"] for r in results.values()),
        "dielines": {"svg": "epe_dielines.svg", "dxf": "epe_dielines.dxf", "sheets": len(dielines),
                     "lamination": [{"sheet": d["sheet"], "thickness_mm": d["thickness_mm"], "editions": d["editions"],
                                     "pockets": [p["name"] for p in d["pockets"]]} for d in dielines]},
        "editions": results,
    }
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print("CARTON AUDIT", "PASSED" if ok else "FAILED", json.dumps({k: v for k, v in summary.items() if k != "editions"}))
    assert ok


if __name__ == "__main__":
    main()
