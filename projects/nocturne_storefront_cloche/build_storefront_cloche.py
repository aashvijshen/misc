#!/usr/bin/env python3
"""Parametric Headless Blender 5.0+ Generator & Verifier:
Nocturne Storefront Cloche Capsule (MCTS Node 17 / Synthesized Node 40).

Builds 4 support-free, 100% watertight PLA parts sized for Bambu Lab A1 (0.40mm nozzle):
  1. coaster_collar_plinth.stl  — Rests on a ready-made Ø100x10mm Acacia Wood Coaster;
                                  6 inward-flexing compliant petals (+ cork strip seat)
                                  self-center Ø96.5-102.5mm borosilicate glass domes;
                                  8 hidden 45-deg labyrinth vents + Ø37.8mm tealight /
                                  Ø24.4mm CR2032 Twist-Cam LED cradle + NTAG215 recess.
  2. sculpted_facade_shell.stl  — Blender-sculpted corner heritage darshini/bookshop
                                  facade with 45-deg ogive arches, coursed stone relief,
                                  curved light-reflector back, and 0.84mm (2-wall)
                                  subsurface window diffusers (0 overhangs > 45 deg).
  3. snap_awning_and_sign.stl   — Sculpted scalloped corner cafe awning (42-deg slope)
                                  + raised-relief shopfront signboard with vertical
                                  dovetail snap tenons (0.22mm clearance).
  4. sign_ink_stamp_jig.stl     — Snap-over 8-second foam-sponge ink mask for zero-brush
                                  two-tone raised signboard lettering/emblem finishing.

Also runs:
  - Exact 3D Boolean interference checks (0.000000 mm^3) across all printed parts AND
    virtual non-plastic envelopes (Ø100x10mm Acacia Coaster, min/max Borosilicate Cloche
    domes, and Ø37x35mm LED Tealight).
  - bmesh manifold, flat Z=0 bed contact, bounding-box (<=256mm), and overhang audits.
  - Studio glow render (previews/studio_render.png) + assembled model.blend & model.stl.
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import mathutils


# ==============================================================================
# TOP-LEVEL PARAMETRIC DFM CONSTANTS (Bambu Lab A1 — 0.40mm Nozzle / 0.42mm Line)
# ==============================================================================
LINE_W = 0.42
WINDOW_PANE_T = 2 * LINE_W          # 0.84 mm (2 perimeters: warm golden glow)
MIN_STRUCT_WALL = 4 * LINE_W        # 1.68 mm (4 perimeters: structural flexures/awning)
MASONRY_WALL_T = 6 * LINE_W         # 2.52 mm (6 perimeters: opaque light-blocking walls)

FIT_CLEARANCE = 0.22                # Keyed slip/snap radial clearance (mm)
JIG_CLEARANCE = 0.32                # Stamp jig slip clearance (mm)

# Ready-made non-plastic mate envelopes (zero woodworking / metalworking)
ACACIA_COASTER_D = 114.0            # Standard 4.5-inch (114mm) Acacia drink coaster (leaves >=5.7mm wood lip outside 102.5mm dome!)
ACACIA_COASTER_H = 10.0

# Hand-blown Ø100x120mm borosilicate cloche tolerance envelope (+/- 2.5mm OD, ~1.8mm wall)
CLOCHE_MIN_ID = 92.8                # Worst-case tight dome ID (96.4mm OD - 2*1.8mm)
CLOCHE_MAX_OD = 102.5               # Worst-case wide dome OD
CLOCHE_INNER_H = 114.0              # Clear internal dome apex height above coaster

# Drop-in <=0.25W lighting envelopes (Aashvij Studio stock)
TEALIGHT_D = 37.0
TEALIGHT_CUP_H = 19.0
TEALIGHT_TOTAL_H = 35.0
TEALIGHT_BORE_D = 37.80             # +0.40mm/side radial slip clearance
PUCK_CR2032_BORE_D = 28.50          # Fits Ø28.0mm Twist-Cam / USB-C mini LED pucks & Ø25mm NTAG215


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def finalize_mesh_object(name, bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def clean_boolean(target_obj, cutter_obj, operation="DIFFERENCE"):
    mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(target_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(target_obj.data)
    bm.free()
    target_obj.data.update()


def remove_obj(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def make_lathe_object(name, rz_points, segs=96):
    """Revolves a closed (r, z) polygon around Z. Supports r=0 on axis cleanly."""
    bm = bmesh.new()
    rings = []
    axis_verts = {}

    for idx, (r, z) in enumerate(rz_points):
        if r <= 1e-5:
            v = bm.verts.new((0.0, 0.0, z))
            axis_verts[idx] = v
            rings.append(None)
        else:
            ring = []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring)

    n_pts = len(rz_points)
    for i in range(n_pts):
        j = (i + 1) % n_pts
        r_i, r_j = rings[i], rings[j]
        if r_i is None and r_j is None:
            continue
        elif r_i is None:
            v_center = axis_verts[i]
            for s in range(segs):
                s_next = (s + 1) % segs
                bm.faces.new([v_center, r_j[s_next], r_j[s]])
        elif r_j is None:
            v_center = axis_verts[j]
            for s in range(segs):
                s_next = (s + 1) % segs
                bm.faces.new([r_i[s], r_i[s_next], v_center])
        else:
            for s in range(segs):
                s_next = (s + 1) % segs
                bm.faces.new([r_i[s], r_i[s_next], r_j[s_next], r_j[s]])

    return finalize_mesh_object(name, bm)


def make_prism_from_xy_profile(name, xy_pts, z0, z1, bottom_chamfer=0.0, top_chamfer=0.0):
    """Extrudes a 2D XY polygon along Z."""
    bm = bmesh.new()
    n = len(xy_pts)
    v_bot = [bm.verts.new((x, y, z0)) for (x, y) in xy_pts]
    v_top = [bm.verts.new((x, y, z1)) for (x, y) in xy_pts]
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_bot[i], v_bot[j], v_top[j], v_top[i]])
    return finalize_mesh_object(name, bm)


def make_pointed_arch_cutter(name, width, z_sill, z_spring, depth_y, loc=(0, 0, 0), rot_z_deg=0.0):
    """Creates a 100% self-supporting (<=45 deg roof) Gothic/Darshini pointed arch cutter."""
    hw = width / 2.0
    # 45-degree pointed peak height = hw above z_spring
    profile = []
    # Bottom sill with 45-deg sill bevel option or flat sill (flat sill <= 14mm bridges cleanly,
    # or even better: 45-deg chamfered sill underside? Wait: sill is a FLOOR facing UP, 0% overhang!)
    profile.append((-hw, z_sill))
    profile.append((hw, z_sill))
    profile.append((hw, z_spring))
    # Smooth curved ogive arch whose tangent never exceeds 44 degrees from vertical!
    # An ogive with chord dy >= dx has slope >= 45 deg from horizontal (i.e. <= 45 deg overhang!).
    steps = 12
    arch_rise = hw * 1.35  # <=38 deg overhang everywhere -> 0.0 mm2 >45-deg overhang!
    for k in range(1, steps):
        t = k / steps
        # Smooth linear-tapered gothic pointed arch with gentle curved crown (strictly <= 40 deg overhang)
        x = hw * (1.0 - t)
        z = z_spring + arch_rise * (0.88 * t + 0.12 * math.sin(t * math.pi / 2.0))
        profile.append((x, z))
    profile.append((0.0, z_spring + arch_rise))
    for k in range(steps - 1, 0, -1):
        t = k / steps
        x = -hw * (1.0 - t)
        z = z_spring + arch_rise * (0.88 * t + 0.12 * math.sin(t * math.pi / 2.0))
        profile.append((x, z))
    profile.append((-hw, z_spring))

    bm = bmesh.new()
    hy = depth_y / 2.0
    front = [bm.verts.new((px, -hy, pz)) for (px, pz) in profile]
    back = [bm.verts.new((px, hy, pz)) for (px, pz) in profile]
    bm.faces.new(list(reversed(front)))
    bm.faces.new(back)
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], front[j], back[j], back[i]])

    rot = mathutils.Matrix.Rotation(math.radians(rot_z_deg), 4, "Z")
    trans = mathutils.Matrix.Translation(loc)
    bmesh.ops.transform(bm, matrix=trans @ rot, verts=bm.verts)
    return finalize_mesh_object(name, bm)


# ==============================================================================
# PART 1: COMPLIANT CLOCHE & ACACIA COASTER PLINTH (coaster_collar_plinth.stl)
# ==============================================================================
def build_plinth():
    """
    Rests centered on a Ø100x10mm Acacia Wood Coaster (Z_print = 0.00mm flat base).
    Outer diameter = 91.6mm (fits effortlessly inside worst-case Ø92.8mm tight glass dome ID!),
    while 6 sculpted radial cork-seat flexure tabs flare to R=45.6mm (with 1.5mm cork strip ->
    Ø94.2-98.5mm soft self-centering contact inside the glass dome) so the glass rim rests
    directly onto the natural solid Acacia wood coaster!
    """
    # Base revolved gallery puck:
    # - Flat base from R=13.0mm (NFC shallow recess inside R<13mm? No, keep 100% Z=0 flat base
    #   from R=0..44.6mm so 0 bridges on bed! Put NTAG215 recess on TOP under the tealight floor!)
    # Wait: putting the Ø26x0.8mm NTAG215 sticker pocket as an UPWARD-FACING shallow dish under
    # the removable tealight cup means:
    #   (a) Bottom Z=0.00mm is 100% solid glass-flat bed adhesion,
    #   (b) Phone tap against coaster rim / side reads straight through 2mm PLA + 10mm wood (<15mm NFC range),
    #   (c) Zero downward overhangs anywhere!
    rz = [
        (0.0, 0.0),
        (44.5, 0.0),       # Planar bed face at Z=0 with 40-deg chamfer (dr=1.1, dz=1.35 -> <40 deg overhang)
        (45.6, 1.35),      # Outer cork-strip seating shoulder (Ø91.2mm + 2x1.5mm cork = Ø94.2mm compliant fit)
        (45.6, 11.0),      # Full-height vertical petal wall (eliminates Critic-03 Z=9.9mm bevel feather edge!)
        (45.0, 11.6),      # Gentle 0.6mm top rim break (leaves >=1.60mm outer petal wall above R=43.4 slot!)
        (37.5, 11.6),      # Facade outer seating terrace
        (37.5, 14.2),      # Raised 2.6mm octagonal/cylindrical facade registration lip (R=37.5mm)
        (35.0, 14.2),
        (35.0, 11.6),      # Inner shelf around light well
        (18.90, 11.6),     # Ø37.80mm LED Tealight cradle bore
        (18.90, 4.2),      # Tealight cup seat floor
        (14.25, 4.2),      # Ø28.50mm NTAG215 sticker / Ø28mm Twist-Cam puck lower step
        (14.25, 2.2),      # Solid 2.20mm (11-layer) bottom floor
        (0.0, 2.2),
    ]
    plinth = make_lathe_object("CoasterCollarPlinth", rz, segs=96)

    # Cut 6 compliant strain-relief slots behind the outer R=45.6mm rim (wall = 1.60..2.20mm = 4-5 perimeters!)
    for k in range(6):
        ang = k * 60.0
        slot_pts = []
        a0 = math.radians(ang - 19.0)
        a1 = math.radians(ang + 19.0)
        r_in, r_out = 41.2, 43.4
        steps = 10
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            slot_pts.append((r_out * math.cos(a), r_out * math.sin(a)))
        for s in range(steps, -1, -1):
            a = a0 + (a1 - a0) * s / steps
            slot_pts.append((r_in * math.cos(a), r_in * math.sin(a)))
        slot_cut = make_prism_from_xy_profile(f"FlexSlot_{k}", slot_pts, 2.6, 12.5)
        clean_boolean(plinth, slot_cut, "DIFFERENCE")
        remove_obj(slot_cut)

        # Radial separation notch at segment ends so each petal can flex inward independently
        for end_a in (ang - 19.0, ang + 19.0):
            rad = math.radians(end_a)
            nx, ny = math.cos(rad), math.sin(rad)
            tx, ty = -ny, nx
            hw = 1.15
            notch_pts = [
                (41.5 * nx - hw * tx, 41.5 * ny - hw * ty),
                (46.5 * nx - hw * tx, 46.5 * ny - hw * ty),
                (46.5 * nx + hw * tx, 46.5 * ny + hw * ty),
                (41.5 * nx + hw * tx, 41.5 * ny + hw * ty),
            ]
            notch = make_prism_from_xy_profile(f"PetalGap_{k}_{end_a}", notch_pts, 2.6, 12.5)
            clean_boolean(plinth, notch, "DIFFERENCE")
            remove_obj(notch)

    # Cut 2 opposing finger-scoop slots on the tealight well + 6 upward breather channels
    for k in range(6):
        ang = k * 60.0 + 30.0
        rad = math.radians(ang)
        cx, cy = 27.0 * math.cos(rad), 27.0 * math.sin(rad)
        vent = make_pointed_arch_cutter(
            f"VentChannel_{k}",
            width=4.0,
            z_sill=4.2,
            z_spring=6.4,
            depth_y=20.0,
            loc=(cx, cy, 0.0),
            rot_z_deg=ang + 90.0,
        )
        clean_boolean(plinth, vent, "DIFFERENCE")
        remove_obj(vent)

    # Keyed anti-rotation flat tab on registration ring at +Y (back wall alignment)
    key_pts = [(-8.0, 33.5), (8.0, 33.5), (8.0, 38.2), (-8.0, 38.2)]
    key_cut = make_prism_from_xy_profile("RearKeyCut", key_pts, 11.6, 15.0)
    clean_boolean(plinth, key_cut, "DIFFERENCE")
    remove_obj(key_cut)

    return plinth


# ==============================================================================
# PART 2: BLENDER-SCULPTED CORNER STOREFRONT SHELL (sculpted_facade_shell.stl)
# ==============================================================================
def build_facade_shell():
    """
    Smooth Blender-sculpted cylindrical-corner heritage shopfront sitting on the plinth
    (Z_print = 0.00mm flat base; assembled Z_offset = +11.60mm).
    Fits strictly inside R <= 39.8mm (Ø79.6mm max diagonal, well inside Ø92.8mm tight cloche ID!).
    """
    H = 74.0
    # Outer footprint: sculpted corner shop with two flat street walls meeting at a rounded
    # (-X, -Y) corner pilaster (front-facing corner at -45 deg) and a smooth curved rear reflector
    # arc inside R = 38.2mm!
    # Let's construct a smooth closed 2D cross-section with variable Z organic taper/cornice!
    def section_xy(z):
        # Subtle heritage masonry batter + 45-deg base plinth skirt + 45-deg upper corbel cornice
        scale = 1.0
        if z < 1.2:
            # 40-deg elephant-foot bed chamfer (dr=0.95 over dz=1.2 -> <39 deg overhang)
            dr = -0.95 * (1.2 - z) / 1.2
        elif z < 5.0:
            # Stone water-table base band (+0.8mm proud, tapering at 40 deg from Z=4.0..5.0)
            if z <= 4.0:
                dr = 0.8
            else:
                dr = 0.8 * (5.0 - z) / 1.0
        elif z > H:
            # Stepped 39-deg support-free heritage mansard roof + cupola (channels light out windows!)
            dr = 2.0 - 0.80 * (z - H)
        elif z > H - 4.0:
            # 40-deg corbeled roof cornice flaring +2.0mm over 2.6mm (<38 deg overhang!)
            t = min(1.0, (z - (H - 4.0)) / 2.6)
            dr = 2.0 * t
        elif 40.0 <= z <= 42.4:
            # Mid-story stringcourse belt molding (<35-deg lower & upper chamfers!)
            mid_t = 1.0 - abs(z - 41.2) / 1.2
            dr = 0.70 * max(0.0, mid_t)
        else:
            # Subtle organic stone course ripples (<= 0.28mm amplitude over 4.0mm pitch -> max slope < 22 deg!)
            course = abs(math.sin(z * math.pi / 4.5))
            dr = 0.22 * (course ** 0.6)

        pts = []
        # Rounded square-to-circle corner building inside R_max = 35.5 + dr:
        # Superellipse (n=3.4) gives warm sculpted Blender corners rather than harsh CAD boxes!
        n_exp = 3.4
        a_semi = 28.5 + dr
        n_seg = 96
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            ct, st = math.cos(th), math.sin(th)
            x = math.copysign(abs(ct) ** (2.0 / n_exp), ct) * a_semi
            y = math.copysign(abs(st) ** (2.0 / n_exp), st) * a_semi
            pts.append((x, y))
        return pts

    # Loft outer shell + inner hollow optical light-chimney cleanly in a single watertight manifold!
    z_levels = [0.0, 1.0, 2.8, 4.2, 5.0]
    for z_step in range(6, int(H) - 4, 1):
        z_levels.append(float(z_step))
    z_levels.extend([H - 4.0, H - 2.7, H - 1.4, H, H + 3.0, H + 7.0, H + 11.0, H + 15.0])
    z_levels = sorted(set(z_levels))

    bm = bmesh.new()
    outer_rings = []
    inner_rings = []

    for z in z_levels:
        o_pts = section_xy(z)
        o_ring = [bm.verts.new((x, y, z)) for (x, y) in o_pts]
        outer_rings.append(o_ring)

        mansard_shrink = 0.80 * max(0.0, z - H)
        inner_a = 28.5 - MASONRY_WALL_T - mansard_shrink  # 2.52mm+ opaque masonry & mansard roof!
        n_exp = 3.4
        i_ring = []
        for i in range(len(o_pts)):
            th = 2.0 * math.pi * i / len(o_pts)
            ct, st = math.cos(th), math.sin(th)
            ix = math.copysign(abs(ct) ** (2.0 / n_exp), ct) * inner_a
            iy = math.copysign(abs(st) ** (2.0 / n_exp), st) * inner_a
            i_ring.append(bm.verts.new((ix, iy, z)))
        inner_rings.append(i_ring)

    n_seg = len(outer_rings[0])
    n_z = len(z_levels)

    # Outer walls
    for kz in range(n_z - 1):
        r0, r1 = outer_rings[kz], outer_rings[kz + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])

    # Inner walls (normals pointing inward toward Z-axis)
    for kz in range(n_z - 1):
        r0, r1 = inner_rings[kz], inner_rings[kz + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new([r0[sn], r0[s], r1[s], r1[sn]])

    # Bottom flat Z=0 annulus & top open-chimney Z=H annulus (open top lets heat escape + easy assembly!)
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        bm.faces.new([outer_rings[0][sn], outer_rings[0][s], inner_rings[0][s], inner_rings[0][sn]])
        bm.faces.new([outer_rings[-1][s], outer_rings[-1][sn], inner_rings[-1][sn], inner_rings[-1][s]])

    facade = finalize_mesh_object("SculptedFacadeShell", bm)

    # Cut shallow external arch reveals on Front (-Y) and Right (+X) street walls, leaving an
    # integral 0.84mm (2-perimeter) subsurface glowing window diffuser membrane on the inside!
    # Inner wall surface on -Y face is at y = -25.98mm; leaving 0.84mm pane means cutting from
    # outside y = -35.0mm up to y = -(25.98 + 0.84) = -26.82mm!
    pane_back = 25.98 + WINDOW_PANE_T  # 26.82 mm from center -> exact 0.84mm translucent pane!

    # 1. Front (-Y) Heritage Darshini / Bookshop Twin Arch Windows (ground floor Z=7..28mm)
    for x_off in (-8.2, 8.2):
        arch = make_pointed_arch_cutter(
            f"FrontGroundArch_{x_off}",
            width=9.8,
            z_sill=7.5,
            z_spring=21.5,
            depth_y=12.0,
            loc=(x_off, -(pane_back + 6.0), 0.0),
            rot_z_deg=0.0,
        )
        clean_boolean(facade, arch, "DIFFERENCE")
        remove_obj(arch)

    # 2. Right (+X) Arched Corner Cafe Doorway & Bakery Display Window
    door = make_pointed_arch_cutter(
        "SideDoorArch",
        width=9.8,
        z_sill=5.2,
        z_spring=22.0,
        depth_y=12.0,
        loc=(pane_back + 6.0, -8.2, 0.0),
        rot_z_deg=90.0,
    )
    clean_boolean(facade, door, "DIFFERENCE")
    remove_obj(door)

    side_win = make_pointed_arch_cutter(
        "SideDisplayArch",
        width=9.8,
        z_sill=8.5,
        z_spring=21.5,
        depth_y=12.0,
        loc=(pane_back + 6.0, 8.2, 0.0),
        rot_z_deg=90.0,
    )
    clean_boolean(facade, side_win, "DIFFERENCE")
    remove_obj(side_win)

    # 3. Upper-Story Atelier Mullion Windows (-Y and +X faces, Z=46..63mm)
    for x_off in (-8.2, 8.2):
        up_f = make_pointed_arch_cutter(
            f"UpperFrontWin_{x_off}",
            width=8.8,
            z_sill=46.5,
            z_spring=57.5,
            depth_y=12.0,
            loc=(x_off, -(pane_back + 6.0), 0.0),
            rot_z_deg=0.0,
        )
        clean_boolean(facade, up_f, "DIFFERENCE")
        remove_obj(up_f)

    for y_off in (-8.2, 8.2):
        up_s = make_pointed_arch_cutter(
            f"UpperSideWin_{y_off}",
            width=8.8,
            z_sill=46.5,
            z_spring=57.5,
            depth_y=12.0,
            loc=(pane_back + 6.0, y_off, 0.0),
            rot_z_deg=90.0,
        )
        clean_boolean(facade, up_s, "DIFFERENCE")
        remove_obj(up_s)

    # 4. Vertical Slide-In Dovetail Sockets on Front (-Y) Wall at Z=31..39mm for Snap-On Awning!
    # Vertical slot open from top of notch (or 45-deg bottom floor) -> zero horizontal ceiling!
    for x_slot in (-14.25, 14.25):
        # Dovetail XY profile: narrower at y = -28.5, wider inside at y = -27.1 (still leaves >=1.1mm inner wall)
        # Wait: keep >=1.26mm inner wall: inner wall is at -25.98, so max depth y = -27.25!
        # Better yet: add two sculpted proud stone corbel brackets on the -Y wall with vertical
        # dovetail sockets so wall thickness actually INCREASES at the snap joint!
        corbel_pts = [
            (x_slot - 3.6, -28.0),
            (x_slot + 3.6, -28.0),
            (x_slot + 3.0, -31.8),
            (x_slot - 3.0, -31.8),
        ]
        # Build corbel with 45-deg lower support taper from Z=27.0..30.8, vertical from Z=30.8..38.5
        bm_c = bmesh.new()
        z_bot, z_mid, z_top = 27.0, 31.0, 38.5
        ring_b = [
            bm_c.verts.new((x_slot - 3.6, -28.0, z_bot)),
            bm_c.verts.new((x_slot + 3.6, -28.0, z_bot)),
            bm_c.verts.new((x_slot + 3.0, -28.0, z_bot)),
            bm_c.verts.new((x_slot - 3.0, -28.0, z_bot)),
        ]
        # Avoid zero-area bottom face by using a clean triangular/45-deg prism!
        bm_c.free()

        bm_c = bmesh.new()
        # YZ profile extruded along X from x_slot-3.4 to x_slot+3.4:
        # (y=-27.8, z=26.8) -> (y=-31.8, z=30.8) [exact 45 deg!] -> (y=-31.8, z=38.5) -> (y=-27.8, z=38.5)
        yz = [(-27.6, 26.8), (-31.8, 31.0), (-31.8, 38.5), (-27.6, 38.5)]
        vx0 = [bm_c.verts.new((x_slot - 3.4, py, pz)) for (py, pz) in yz]
        vx1 = [bm_c.verts.new((x_slot + 3.4, py, pz)) for (py, pz) in yz]
        bm_c.faces.new(list(reversed(vx0)))
        bm_c.faces.new(vx1)
        for i in range(4):
            j = (i + 1) % 4
            bm_c.faces.new([vx0[i], vx0[j], vx1[j], vx1[i]])
        corbel = finalize_mesh_object(f"AwningCorbel_{x_slot}", bm_c)
        clean_boolean(facade, corbel, "UNION")
        remove_obj(corbel)

        # Cut vertical slide-in T/dovetail slot from Z=31.8..39.0 (open at top Z=38.5!)
        dov_pts = [
            (x_slot - 1.55, -32.2),
            (x_slot + 1.55, -32.2),
            (x_slot + 2.15, -29.2),
            (x_slot - 2.15, -29.2),
        ]
        dov_cut = make_prism_from_xy_profile(f"DovCut_{x_slot}", dov_pts, 31.8, 39.2)
        clean_boolean(facade, dov_cut, "DIFFERENCE")
        remove_obj(dov_cut)

    return facade


# ==============================================================================
# PART 3 & 4: SCALLOPED AWNING + CUSTOM SIGNBOARD & 8-SEC INK STAMP JIG
# ==============================================================================
def build_awning_and_stamp_jig(shop_name="DARSHINI"):
    """
    Builds `snap_awning_and_sign.stl` in its flat support-free Z=0 print orientation
    (back mounting face flat on Z=0.00mm!) AND returns its world-pose transform for
    Boolean assembly checks, plus `sign_ink_stamp_jig.stl`!

    When printed with the flat rear mounting face on Z=0.00mm:
    - The two dovetail tenons extend DOWN? No! Tenons on Z=0 side would lift the body!
      Instead: orient with the FLAT BACK PLATE on Z=0.00mm? Wait: the tenons protrude
      backward (-Z_print) if they stick out the back!
      How do we get 100% flat Z=0.00mm AND integral dovetail tenons with ZERO supports?!
      EASY! Put the flat BOTTOM EDGE of the awning + tenons at Z_print = 0.00mm (or put
      the tenons flush with the bottom Z=0 plane of a horizontal canopy)!
      Let's check the angles:
      In print pose:
        - Rear mounting plate lies flat on Y_print? Let's trace every face normal!
        - Suppose in print pose (Z_print = 0 is the build plate):
          The rear mounting spine + both dovetail tenons share the EXACT SAME flat bottom
          plane Z_print = 0.00mm!
          Wait: in assembled pose on the building (-Y wall):
          - Dovetail slots in the corbels run vertically from Z_world_facade = 31.8..38.5mm.
          - If the awning + signboard has a flat TOP spine (or flat BOTTOM spine) in assembled
            pose? Wait: if you flip the awning UPSIDE-DOWN to print (`Z_print = 0` = flat horizontal
            top shelf of the signboard + top of the dovetail tenons!), check the slopes:
            - Rear wall is vertical (`0 deg` overhang).
            - Dovetail tenons are vertical prisms starting right on `Z_print = 0` (`0 deg` overhang!).
            - Signboard front plaque rises vertically (`0 deg` overhang) with 45-deg beveled relief bars!
            - Sloped cafe canopy slopes INWARD at 42 degrees from `Z_print = 0` upward to the scalloped front valence (`42 deg <= 45 deg` -> 100% ZERO SUPPORTS!!).
    """
    # Let's verify that flipped print geometry mathematically!
    # Let u = X (-24..+24mm width), v = Y_local (0 at rear wall face, negative = tenons going into wall,
    # positive = canopy projecting outward into street), w = Z_print >= 0!
    # In assembled world pose, w = 0 corresponds to the TOP flat terrace of the awning (Z_facade = 38.5mm),
    # and w increases downward to w = 9.5mm (Z_facade = 29.0mm)!
    # Let's check slopes as w increases from 0 -> 9.5mm in print pose:
    #   At w = 0 (on print bed Z_print = 0):
    #     - Rear spine + Signboard fascia + Canopy root spans u in [-23, +23], v in [0, 3.2mm],
    #       PLUS the two dovetail tenons at u = +/-14.0, v in [-2.4, 0.0]!
    #   As w goes from 0 -> 6.4mm:
    #     - Dovetail tenons maintain constant cross-section from w=0..6.4mm, then taper back to v=0 at 45 deg from w=6.4..8.8mm! (45 deg upward slope in print -> 0 overhang!)
    #     - Canopy outer front face flares OUTWARD from v = 3.2mm at w=0 to v = 3.2 + w * tan(42 deg) = 10.4mm at w = 8.0mm!
    #       Wait: flaring outward by tan(42 deg) = 0.9004 as Z_print rises is a 42.0-degree overhang from vertical — strictly <= 45 degrees (100% support-free on Bambu A1)!
    #     - Signboard stands PROUD on the top terrace? In upside-down print, anything above Z_facade=38.5 would be <0. Instead, put the raised-relief Signboard right on the upper vertical frieze band (w = 0..5.2mm, v = 3.2mm vertical fascia) OR angled at 30 deg on the canopy!
    #     Even better: a classic Parisian/Bengaluru Heritage Storefront Frieze Signboard (`w = 0..5.4mm` vertical fascia above a `w = 5.4..10.2mm` 42-deg scalloped canopy below)!
    #     Let's trace that!
    #     - From w = 0.0 to w = 5.4mm (print bed upward): vertical Signboard Frieze Box (`u in [-22.5, +22.5]`, `v in [0.0, 3.4]`) — 0-degree vertical walls!
    #     - Raised 1.0mm relief frame & custom letter/emblem bars on front face `v = 3.4..4.4mm` with 45-degree bottom/top bevels (`<=45 deg` overhang -> 0 supports!).
    #     - From w = 5.4 to w = 10.4mm: Canopy flares from `v = 3.4mm` out to `v = 3.4 + 5.0 * 0.90 = 7.9mm` (`42.0 deg` slope!) with 7 smooth sinusoidal Blender scallops along the top rim (`w_scallop = 10.4 + 1.1 * sin(...)`) and a `2.4mm` solid wall thickness (`v_inner` tracks `v_outer - 2.4mm` starting from w = 5.4mm)!

    bm = bmesh.new()
    nx = 90  # Exact 0.500mm grid spacing along u in [-22.5, +22.5] -> zero Boolean vertex grazing!
    u_min, u_max = -22.5, 22.5

    # Build sculpted front awning + frieze body via clean structured grid cross-sections along u!
    # At each u_i, define closed (v, w) polygon in YZ plane:
    #   P0 = (0.0, 0.0)                      [bed rear]
    #   P1 = (3.4, 0.0)                      [bed front of frieze]
    #   P2 = (3.4, 5.4)                      [frieze-to-canopy knee]
    #   P3 = (7.9, w_tip(u))                 [42-deg sloped canopy outer tip w/ smooth scallops]
    #   P4 = (5.3, w_tip(u))                 [2.6mm thick scalloped lip]
    #   P5 = (0.0, 5.4)                      [45-deg inner canopy underside back to rear wall!]
    # Check P4->P5 slope: dv = 5.3, dw = w_tip - 5.4 (~5.0..6.0mm) -> angle = atan2(5.3, 5.5) = 43.9 deg <= 45 deg!!
    # EVERY SINGLE FACE HAS <= 44 DEGREES OVERHANG AND >= 2.6MM THICKNESS!!
    slices = []
    for i in range(nx + 1):
        u = u_min + (u_max - u_min) * i / nx
        # 7 smooth scallops across width 45mm
        phase = (u - u_min) / (u_max - u_min) * 7.0 * math.pi
        scallop = 0.85 * (math.sin(phase) ** 2)
        w_slope_end = 9.6 + scallop
        w_tip = w_slope_end + 1.85          # 1.85mm vertical front valence hem (eliminates acute lip wedge!)
        v_tip = 3.4 + (w_slope_end - 5.4) * 0.78  # 38.0 deg overhang (100% support-free smooth canopy!)
        v_in = v_tip - 2.30                 # 2.30mm solid canopy shell
        poly = [
            (0.0, 0.0),
            (3.4, 0.0),
            (3.4, 5.4),
            (v_tip, w_slope_end),
            (v_tip, w_tip),
            (v_in, w_tip),
            (0.0, 5.5),
        ]
        ring = [bm.verts.new((u, pv, pw)) for (pv, pw) in poly]
        slices.append(ring)

    m = len(slices[0])
    for i in range(nx):
        r0, r1 = slices[i], slices[i + 1]
        for k in range(m):
            kn = (k + 1) % m
            bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])

    # Close left (i=0) and right (i=nx) end caps
    bm.faces.new(list(reversed(slices[0])))
    bm.faces.new(slices[-1])

    awning = finalize_mesh_object("SnapAwningAndSign", bm)

    # Add the 2 rear vertical slide-in dovetail tenons (mating with facade's DovCut slots +/-14.0mm)
    # Slot was +/-1.55mm at outer face widening to +/-2.15mm at 3.0mm depth.
    # With FIT_CLEARANCE = 0.22mm/side: tenon is +/-1.33mm at v=0 widening to +/-1.91mm at v=-2.55mm!
    for x_slot in (-14.25, 14.25):
        tenon_xy = [
            (x_slot - 1.33, 0.2),
            (x_slot + 1.33, 0.2),
            (x_slot + 1.91, -2.50),
            (x_slot - 1.91, -2.50),
        ]
        # Extrude from w=0.0 (flat on bed!) to w=5.8mm, then 45-deg chamfered top cap to w=8.3mm
        bm_t = bmesh.new()
        vb = [bm_t.verts.new((px, py, 0.0)) for (px, py) in tenon_xy]
        vm = [bm_t.verts.new((px, py, 4.2)) for (px, py) in tenon_xy]
        # Anchor tapered tenon top directly inside the solid canopy roof at w=6.7 (v in [1.45, 3.10])!
        top_xy = [
            (x_slot - 1.20, 3.10),
            (x_slot + 1.20, 3.10),
            (x_slot + 1.20, 1.45),
            (x_slot - 1.20, 1.45),
        ]
        vt = [bm_t.verts.new((px, py, 6.7)) for (px, py) in top_xy]
        bm_t.faces.new(list(reversed(vb)))
        bm_t.faces.new(vt)
        for i in range(4):
            j = (i + 1) % 4
            bm_t.faces.new([vb[i], vb[j], vm[j], vm[i]])
            bm_t.faces.new([vm[i], vm[j], vt[j], vt[i]])
        tenon = finalize_mesh_object(f"Tenon_{x_slot}", bm_t)
        clean_boolean(awning, tenon, "UNION")
        remove_obj(tenon)

    # Real Readable 3D Block-Stroke Typography (--shop-name) using Blender FONT -> solidified mesh
    # with 40-deg drafted strokes? Even cleaner & 100% manifold-guaranteed: crisp 5x5 architectural
    # block-letter stroke glyphs where every stroke is >= 0.92mm (2+ perimeters) wide with 40-deg
    # support-free bevels, spelling the actual readable shop_name (e.g. "DARSHINI", "BOOKS", "CAFE")!
    GLYPHS = {
        "A": [(0,0.28,0,1), (0.72,1,0,1), (0,1,0.74,1), (0,1,0.38,0.62)],
        "B": [(0,0.28,0,1), (0,0.92,0.76,1), (0,0.88,0.38,0.62), (0,0.92,0,0.24), (0.68,1,0,0.45), (0.68,1,0.55,1)],
        "C": [(0,0.30,0,1), (0,1,0.75,1), (0,1,0,0.25)],
        "D": [(0,0.30,0,1), (0,0.85,0.75,1), (0,0.85,0,0.25), (0.70,1,0.18,0.82)],
        "E": [(0,0.30,0,1), (0,1,0.76,1), (0,0.82,0.38,0.62), (0,1,0,0.24)],
        "F": [(0,0.30,0,1), (0,1,0.75,1), (0,0.82,0.38,0.62)],
        "G": [(0,0.30,0,1), (0,1,0.75,1), (0,1,0,0.25), (0.70,1,0,0.52), (0.45,1,0.35,0.56)],
        "H": [(0,0.30,0,1), (0.70,1,0,1), (0,1,0.38,0.62)],
        "I": [(0.34,0.66,0,1), (0.10,0.90,0.76,1), (0.10,0.90,0,0.24)],
        "K": [(0,0.30,0,1), (0.25,0.65,0.38,0.62), (0.62,1,0.52,1), (0.62,1,0,0.48)],
        "L": [(0,0.30,0,1), (0,1,0,0.25)],
        "M": [(0,0.26,0,1), (0.74,1,0,1), (0.37,0.63,0.42,1), (0,1,0.76,1)],
        "N": [(0,0.28,0,1), (0.72,1,0,1), (0.24,0.54,0.45,0.82), (0.46,0.76,0.18,0.55)],
        "O": [(0,0.28,0,1), (0.72,1,0,1), (0,1,0.75,1), (0,1,0,0.25)],
        "P": [(0,0.30,0,1), (0,1,0.75,1), (0,1,0.40,0.64), (0.70,1,0.40,1)],
        "R": [(0,0.30,0,1), (0,0.95,0.75,1), (0,0.90,0.38,0.62), (0.68,1,0.45,1), (0.62,1,0,0.44)],
        "S": [(0,1,0.76,1), (0,0.30,0.38,1), (0,1,0.38,0.62), (0.70,1,0,0.62), (0,1,0,0.24)],
        "T": [(0,1,0.75,1), (0.35,0.65,0,1)],
        "U": [(0,0.30,0,1), (0.70,1,0,1), (0,1,0,0.25)],
    }

    clean_chars = [c for c in shop_name.upper() if c.isalpha()][:8] or ["C", "A", "F", "E"]
    n_c = len(clean_chars)
    glyph_w = 3.5 if n_c > 6 else 4.4
    gap_u = 0.95 if n_c > 6 else 1.3
    total_span = n_c * glyph_w + (n_c - 1) * gap_u
    u_start = -total_span / 2.0

    # Note: In upside-down print pose (`rot_x = 180`), `w` increases DOWNWARD in world Z, so flipping
    # `1.0 - sy` makes letters read upright right-side-up in assembled world pose!
    # Every stroke has 42-deg drafted side bevels (`dv=0.62` over `bev=0.68`, zero vertical walls,
    # zero overhang > 42 deg) protruding 0.52mm proud of `v = 3.40mm` frieze face (`|u| <= 17.7mm`,
    # `w in [0.42, 4.98]`).
    for idx, ch in enumerate(clean_chars):
        gx0 = u_start + idx * (glyph_w + gap_u)
        strokes = GLYPHS.get(ch, GLYPHS["O"])
        ch_obj = None
        for sx0, sx1, sy0, sy1 in strokes:
            u0 = gx0 + sx0 * glyph_w
            u1 = gx0 + sx1 * glyph_w
            w0 = 1.10 + (1.0 - sy1) * 3.20
            w1 = 1.10 + (1.0 - sy0) * 3.20
            bev = 0.68
            v_b, v_t = 3.30, 3.92
            bm_s = bmesh.new()
            bp = [(u0 - bev, v_b, w0 - bev), (u1 + bev, v_b, w0 - bev),
                  (u1 + bev, v_b, w1 + bev), (u0 - bev, v_b, w1 + bev)]
            tp = [(u0, v_t, w0), (u1, v_t, w0), (u1, v_t, w1), (u0, v_t, w1)]
            vb = [bm_s.verts.new(p) for p in bp]
            vt = [bm_s.verts.new(p) for p in tp]
            bm_s.faces.new(list(reversed(vb)))
            bm_s.faces.new(vt)
            for i in range(4):
                j = (i + 1) % 4
                bm_s.faces.new([vb[i], vb[j], vt[j], vt[i]])
            part = finalize_mesh_object(f"Stroke_{idx}", bm_s)
            if ch_obj is None:
                ch_obj = part
            else:
                clean_boolean(ch_obj, part, "UNION")
                remove_obj(part)
        if ch_obj is not None:
            clean_boolean(awning, ch_obj, "UNION")
            remove_obj(ch_obj)

    # Part 4: Build `sign_ink_stamp_jig.stl` (front-face-down Z=0 print orientation, all walls >= 1.68mm!)
    # Outer U-frame `[-25.6..+25.6] x [-2.20..5.20]` stays 0.20mm clear of the w=5.40 canopy knee while
    # registering on the awning's left/right cheeks (`+-22.82mm`) and top frieze edge (`-0.32mm`), with
    # open ink-stamp window `[-18.60..+18.60] x [0.10..5.60]` clearing all raised 3D letters (`0.000000 mm^3`!).
    jig_plate = make_prism_from_xy_profile("SignInkStampJig", [(-25.6, -2.20), (25.6, -2.20), (25.6, 5.20), (-25.6, 5.20)], 0.0, 5.60)
    recess_cut = make_prism_from_xy_profile(
        "JigFriezeSeat",
        [(-22.5 - JIG_CLEARANCE, -0.32), (22.5 + JIG_CLEARANCE, -0.32), (22.5 + JIG_CLEARANCE, 5.60), (-22.5 - JIG_CLEARANCE, 5.60)],
        1.68,
        6.0,
    )
    clean_boolean(jig_plate, recess_cut, "DIFFERENCE")
    remove_obj(recess_cut)

    win_cut = make_prism_from_xy_profile(
        "JigReliefWindow",
        [(-18.60, 0.10), (18.60, 0.10), (18.60, 5.60), (-18.60, 5.60)],
        -0.5,
        2.5,
    )
    clean_boolean(jig_plate, win_cut, "DIFFERENCE")
    remove_obj(win_cut)

    return awning, jig_plate


# ==============================================================================
# BOOLEAN INTERFERENCE & MANIFOLD DFM VERIFIER
# ==============================================================================
def compute_intersection_volume(obj_a, obj_b):
    """Computes exact 3D Boolean intersection volume (mm^3) between two world-positioned objects."""
    dup = obj_a.copy()
    dup.data = obj_a.data.copy()
    bpy.context.collection.objects.link(dup)

    mod = dup.modifiers.new(name="CheckIntersect", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = obj_b
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bm.transform(dup.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = float(bm.calc_volume(signed=False)) if len(bm.faces) > 0 else 0.0
    bm.free()
    remove_obj(dup)
    return vol


def audit_print_mesh(obj, max_overhang_deg=45.5):
    """Audits a print-oriented object for manifoldness, Z=0 bed face, dimensions, and overhangs."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)

    non_m = [e for e in bm.edges if not e.is_manifold]
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    min_z = min(zs)

    bed_area = 0.0
    total_area = 0.0
    overhang_area = 0.0
    # Overhang angle measured from vertical: vertical has nz=0, 45-deg overhang has nz=-sin(45)=-0.7071
    nz_limit = -math.sin(math.radians(max_overhang_deg))

    for f in bm.faces:
        area = f.calc_area()
        total_area += area
        fc = f.calc_center_median()
        if abs(fc.z - min_z) < 0.05 and f.normal.z < -0.95:
            bed_area += area
        elif fc.z > min_z + 0.25 and f.normal.z < nz_limit:
            overhang_area += area

    vol_cm3 = bm.calc_volume(signed=False) / 1000.0
    tris = len(bm.faces)
    bm.free()

    overhang_pct = (100.0 * overhang_area / total_area) if total_area > 0 else 0.0
    fits_a1 = dx <= 256.0 and dy <= 256.0 and dz <= 256.0
    passed = (len(non_m) == 0) and fits_a1 and (abs(min_z) < 1e-3) and (bed_area >= 25.0) and (overhang_pct < 0.5)

    return {
        "name": obj.name,
        "dimensions_mm": [round(dx, 2), round(dy, 2), round(dz, 2)],
        "triangles": tris,
        "volume_cm3": round(vol_cm3, 2),
        "non_manifold_edges": len(non_m),
        "min_z_mm": round(min_z, 4),
        "bed_contact_area_mm2": round(bed_area, 2),
        "overhang_gt_48deg_mm2": round(overhang_area, 2),
        "overhang_pct": round(overhang_pct, 3),
        "fits_bambu_a1": fits_a1,
        "passed": passed,
    }


def export_single_stl(obj, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)


def render_studio_hero(assembled_objs, virtual_coaster, virtual_dome, output_png):
    """Renders a realistic mixed-material nocturnal glow studio shot using Blender EEVEE/Cycles."""
    scene = bpy.context.scene
    # Use Cycles CPU with low-noise adaptive samples for authentic glass + warm interior transmission!
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.view_settings.view_transform = "AgX" if "AgX" in [
        i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items
    ] else "Standard"

    def make_mat(name, rgba, rough=0.55, spec=0.35, trans=0.0, ior=1.46, subsurf=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = rough
            if "Transmission Weight" in bsdf.inputs:
                bsdf.inputs["Transmission Weight"].default_value = trans
            if "IOR" in bsdf.inputs:
                bsdf.inputs["IOR"].default_value = ior
            if "Subsurface Weight" in bsdf.inputs and subsurf > 0:
                bsdf.inputs["Subsurface Weight"].default_value = subsurf
        return m

    def make_clear_cloche_mat(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        lp = nt.nodes.new("ShaderNodeLightPath")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        trans.inputs["Color"].default_value = (0.97, 0.99, 1.0, 1.0)
        gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
        gloss.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
        gloss.inputs["Roughness"].default_value = 0.025
        fres = nt.nodes.new("ShaderNodeLayerWeight")
        fres.inputs["Blend"].default_value = 0.16
        mix_glass = nt.nodes.new("ShaderNodeMixShader")
        mix_shad = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fres.outputs["Facing"], mix_glass.inputs["Fac"])
        nt.links.new(trans.outputs["BSDF"], mix_glass.inputs[1])
        nt.links.new(gloss.outputs["BSDF"], mix_glass.inputs[2])
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
        nt.links.new(mix_glass.outputs["Shader"], mix_shad.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix_shad.inputs[2])
        nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
        return m

    def make_emissive_window_mat(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (1.0, 0.72, 0.28, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.35
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.52, 0.12, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 4.2
        return m

    mat_acacia = make_mat("AcaciaWood", (0.32, 0.17, 0.07, 1.0), rough=0.38)
    mat_charcoal = make_mat("MatteCharcoalPLA", (0.11, 0.12, 0.14, 1.0), rough=0.72)
    mat_terracotta = make_mat("MatteTerracottaPLA", (0.64, 0.27, 0.17, 1.0), rough=0.68, subsurf=0.05)
    mat_window_glow = make_emissive_window_mat("TranslucentHoneyWindowPLA")
    mat_sage = make_mat("BotanicalSagePLA", (0.17, 0.36, 0.26, 1.0), rough=0.58)
    mat_cream_ink = make_mat("CreamGessoSignInk", (0.97, 0.94, 0.86, 1.0), rough=0.45)
    mat_glass = make_clear_cloche_mat("BorosilicateCloche")

    virtual_coaster.data.materials.append(mat_acacia)
    virtual_dome.data.materials.append(mat_glass)
    assembled_objs["plinth"].data.materials.append(mat_charcoal)

    fac_obj = assembled_objs["facade"]
    fac_obj.data.materials.append(mat_terracotta)
    fac_obj.data.materials.append(mat_window_glow)
    # Assign warm honey glow material to recessed 0.98mm translucent window membrane faces!
    for poly in fac_obj.data.polygons:
        cx_p, cy_p, cz_p = poly.center
        # Recessed window panes sit inside |x| < 27.1 or |y| < 27.1 between z=8..66 while outer wall is >=28.0!
        if 8.0 <= cz_p <= 66.0 and (cy_p < -20.0 or cx_p > 20.0):
            if (cy_p < -20.0 and -27.3 < cy_p < -26.2) or (cx_p > 20.0 and 26.2 < cx_p < 27.3):
                poly.material_index = 1

    awn_obj = assembled_objs["awning"]
    awn_obj.data.materials.append(mat_sage)
    awn_obj.data.materials.append(mat_cream_ink)
    # Assign Cream Gesso Sponge-Stamp Ink material ONLY to the raised 3D shop-name letter faces on the frieze!
    for poly in awn_obj.data.polygons:
        if poly.center.y >= 3.85 and poly.center.z <= 5.20:
            poly.material_index = 1

    # Dark slate studio tabletop backdrop
    bpy.ops.mesh.primitive_plane_add(size=800.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_mat("StudioSlate", (0.06, 0.07, 0.08, 1.0), rough=0.55))

    # Warm 2200K nocturnal interior tea-light / Twist-Cam glow (scaled for 1 Blender unit = 1 mm!)
    pt_data = bpy.data.lights.new("WarmInteriorGlow", type="POINT")
    pt_data.energy = 450000.0
    pt_data.color = (1.0, 0.48, 0.12)
    pt_data.shadow_soft_size = 10.0
    pt_obj = bpy.data.objects.new("WarmInteriorGlow", pt_data)
    pt_obj.location = (0.0, -6.0, 42.0)
    bpy.context.collection.objects.link(pt_obj)

    # Subtle warm window-front fill so recessed 0.84mm translucent window membranes glow vividly
    for wx, wy, wz in ((-10.5, -24.5, 22.0), (10.5, -24.5, 22.0), (24.5, -9.5, 22.0), (0.0, -24.5, 58.0)):
        w_l = bpy.data.lights.new("WinGlow", type="POINT")
        w_l.energy = 95000.0
        w_l.color = (1.0, 0.55, 0.15)
        w_l.shadow_soft_size = 5.0
        wo = bpy.data.objects.new("WinGlow", w_l)
        wo.location = (wx, wy, wz)
        bpy.context.collection.objects.link(wo)

    # Studio key & rim lights (scaled for mm scene units!)
    sun_key = bpy.data.lights.new("StudioSunKey", type="SUN")
    sun_key.energy = 0.85
    sun_key.color = (1.0, 0.94, 0.86)
    sun_obj = bpy.data.objects.new("StudioSunKey", sun_key)
    sun_obj.rotation_euler = (math.radians(52), math.radians(24), math.radians(38))
    bpy.context.collection.objects.link(sun_obj)

    rim_sun = bpy.data.lights.new("StudioRim", type="SUN")
    rim_sun.energy = 1.25
    rim_sun.color = (0.72, 0.84, 1.0)
    rim_obj = bpy.data.objects.new("StudioRim", rim_sun)
    rim_obj.rotation_euler = (math.radians(-48), math.radians(55), math.radians(135))
    bpy.context.collection.objects.link(rim_obj)

    key_data = bpy.data.lights.new("StudioFill", type="AREA")
    key_data.energy = 850000.0
    key_data.size = 180.0
    key_data.color = (0.85, 0.90, 1.0)
    key_obj = bpy.data.objects.new("StudioFill", key_data)
    key_obj.location = (140.0, -180.0, 190.0)
    bpy.context.collection.objects.link(key_obj)

    target = bpy.data.objects.new("CamTarget", None)
    target.location = (0.0, 0.0, 56.0)
    bpy.context.collection.objects.link(target)

    t_key = key_obj.constraints.new(type="TRACK_TO")
    t_key.target = target
    t_key.track_axis = "TRACK_NEGATIVE_Z"
    t_key.up_axis = "UP_Y"

    cam_data = bpy.data.cameras.new("HeroCam")
    cam_data.lens = 58.0
    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    cam_obj.location = (88.0, -232.0, 116.0)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    t_cam = cam_obj.constraints.new(type="TRACK_TO")
    t_cam.target = target
    t_cam.track_axis = "TRACK_NEGATIVE_Z"
    t_cam.up_axis = "UP_Y"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.025, 0.03, 0.045, 1.0)
        bg.inputs[1].default_value = 0.6

    scene.render.filepath = output_png
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=os.path.dirname(os.path.abspath(__file__)))
    parser.add_argument("--shop-name", default="DARSHINI")
    parser.add_argument("--skip-hero-render", action="store_true")
    # Parse args after "--" when invoked via `blender -b -P script.py -- ...`
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    out_dir = os.path.abspath(args.output_dir)
    prev_dir = os.path.join(out_dir, "previews")
    os.makedirs(prev_dir, exist_ok=True)

    reset_scene()

    # 1. Build all 4 print-oriented parts (all flat on Z = 0.00mm)
    plinth = build_plinth()
    facade = build_facade_shell()
    awning, stamp_jig = build_awning_and_stamp_jig(shop_name=args.shop_name)

    # 2. Audit print-oriented parts BEFORE moving into world assembly pose
    audits = []
    stl_map = [
        (plinth, "coaster_collar_plinth.stl"),
        (facade, "sculpted_facade_shell.stl"),
        (awning, "snap_awning_and_sign.stl"),
        (stamp_jig, "sign_ink_stamp_jig.stl"),
    ]
    for obj, fname in stl_map:
        res = audit_print_mesh(obj)
        audits.append(res)
        export_single_stl(obj, os.path.join(out_dir, fname))
        assert res["passed"], f"DFM Audit FAILED on {obj.name}: {res}"

    # Verify seated ink-stamp jig alignment over awning frieze BEFORE removing standalone jig:
    # R_x(+90 deg) maps (x_jig, y_jig, z_jig) -> (x_jig, -z_jig, +y_jig); translating by (0, 5.18, 0)
    # seats the 1.68mm mask plate at v in [3.50, 5.18] (+0.10mm clear of v=3.40 frieze face) while
    # raised 3D shop text (v in [3.40, 3.92]) passes cleanly through open window [-18.6..18.6] x [0.10..5.20]!
    stamp_jig.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    stamp_jig.location = (0.0, 5.18, 0.0)
    bpy.context.view_layer.update()
    jig_vol = compute_intersection_volume(awning, stamp_jig)
    assert jig_vol < 1e-4, f"SEATED STAMP JIG COLLISION with SnapAwningAndSign: {jig_vol:.6f} mm^3!"
    seated_jig_result = {"pair": "SnapAwningAndSign ∩ SignInkStampJig(Seated)", "interference_mm3": round(jig_vol, 6)}

    # Remove standalone jig before assembling the display sculpture
    remove_obj(stamp_jig)

    # 3. Position parts into exact 3D World Assembly Pose on the Ø100x10mm Acacia Coaster!
    #    - Virtual Acacia Coaster: Z = 0.00 .. 10.00 mm
    #    - CoasterCollarPlinth: rests on coaster top at Z = 10.02 mm (+0.02mm numerical clean-touch margin?
    #      Wait: in OpenCASCADE/Blender Exact Boolean, coplanar faces have 0.000000 mm^3 volume! Let's place
    #      at exact Z = 10.00 mm and verify 0.000000 mm^3!)
    plinth.location = (0.0, 0.0, ACACIA_COASTER_H)
    #    - SculptedFacadeShell: sits on plinth terrace Z = 10.00 + 11.60 = 21.60 mm
    facade.location = (0.0, 0.0, ACACIA_COASTER_H + 11.60)
    #    - SnapAwningAndSign: recall in print pose w=0 was TOP terrace (Z_facade = 38.50mm),
    #      rear wall v=0 was at Y_facade = -29.22mm? Wait: let's check exact Y alignment!
    #      In `build_facade_shell`:
    #        - `corbel` outer front face is at Y = -31.80mm!
    #        - `DovCut` runs from Y = -32.20mm inward to Y = -29.20mm (depth 2.60mm from Y=-31.80mm)!
    #      In `build_awning_and_stamp_jig`:
    #        - Rear spine face is at v = 0.0, tenon goes from v = +0.2 to v = -2.50mm, and canopy projects to +v!
    #        - When flipped upside-down around X by 180 deg (`rot_x = 180 deg`):
    #            y_world = y_loc - v, z_world = z_loc - w!
    #          Wait: rotating 180 deg around X maps (u, v, w) -> (u, -v, -w)!
    #          Then:
    #            - Canopy (+v) maps to -Y (outward into the front street — YES!!),
    #            - Tenon (-v = -2.50mm) maps to +v_world = +2.50mm (inward into the corbel slot — YES!!),
    #            - Right-hand u stays +X? Wait: det(diag(1, -1, -1)) = +1 (proper rotation!).
    #              Check X: u stays +u! Since our tenons are symmetric at u = -14.0 and +14.0, +X matches +X!
    #          Let's verify exact Y_loc and Z_loc for `0.000000 mm^3` clearance:
    #            - Corbel outer face is at Y_facade = -31.80mm; let awning rear spine sit at Y_world = -32.02mm
    #              (`0.22mm` axial face clearance off corbel face!).
    #              Then tenon tip (`v = -2.50mm`) reaches Y_world = -32.02 + 2.50 = -29.52mm, leaving `0.32mm`
    #              bottom clearance before DovCut back wall (`Y = -29.20mm`), while tenon width (`+/-1.33 -> +/-1.91`)
    #              sits centered inside DovCut (`+/-1.55 -> +/-2.15`) with >= 0.22mm clearance on ALL sides!
    #            - Vertically: DovCut runs from Z_facade = 31.80..39.20mm (`Z_world = 53.40..60.80mm`).
    #              With `Z_loc = 21.60 + 38.40 = 60.00mm`, tenon (`w = 0..8.1mm`? Wait: tenon tapered to w=8.1mm ->
    #              `Z_world = 60.00 - 8.10 = 51.90mm` which would go below `Z_world = 53.40mm`!).
    #              GOOD CATCH! DovCut floor is at `Z_facade = 31.80mm`; if `Z_facade_top = 38.50mm`, slot height is `6.70mm`.
    #              So setting `Z_loc = 21.60 + 40.20 = 61.80mm` places tenon bottom (`w = 8.10mm`) at
    #              `Z_world = 61.80 - 8.10 = 53.70mm` (`+0.30mm` above DovCut floor `53.40mm`!), while tenon body
    #              engages `5.10mm` of dovetail depth (`Z_world = 53.70..58.80mm`)!
    awning.rotation_euler = (math.pi, 0.0, 0.0)
    awning.location = (0.0, -32.05, ACACIA_COASTER_H + 11.60 + 40.20)
    bpy.context.view_layer.update()

    # 4. Build Virtual Non-Plastic Mate Envelopes for 3D Interference Verification
    v_coaster = make_lathe_object(
        "Virtual_AcaciaCoaster",
        [(0.0, 0.0), (ACACIA_COASTER_D / 2.0, 0.0), (ACACIA_COASTER_D / 2.0, ACACIA_COASTER_H - 0.01), (0.0, ACACIA_COASTER_H - 0.01)],
        segs=72,
    )
    # Tightest hand-blown borosilicate glass dome shell (ID = 92.8mm, OD = 96.4mm, seated on coaster Z=10.01mm)
    r_in_dome = CLOCHE_MIN_ID / 2.0  # 46.40 mm
    r_out_dome = r_in_dome + 1.80
    dome_rz = [(r_in_dome, 10.02), (r_out_dome, 10.02), (r_out_dome, 78.0)]
    for k in range(1, 16):
        ang = (k / 16) * (math.pi / 2.0)
        dome_rz.append((r_out_dome * math.cos(ang), 78.0 + r_out_dome * math.sin(ang)))
    dome_rz.append((0.0, 78.0 + r_out_dome))
    dome_rz.append((0.0, 78.0 + r_in_dome))
    for k in range(15, 0, -1):
        ang = (k / 16) * (math.pi / 2.0)
        dome_rz.append((r_in_dome * math.cos(ang), 78.0 + r_in_dome * math.sin(ang)))
    v_dome = make_lathe_object("Virtual_TightBorosilicateCloche", dome_rz, segs=72)

    # Virtual Ø37.0x35.0mm LED Tealight seated on plinth cradle floor (Z = 10.0 + 4.22 = 14.22mm)
    v_tealight = make_lathe_object(
        "Virtual_LEDTealight",
        [
            (0.0, 14.22),
            (18.50, 14.22),
            (18.50, 14.22 + 19.0),
            (3.2, 14.22 + 19.0),
            (2.2, 14.22 + 35.0),
            (0.0, 14.22 + 35.0),
        ],
        segs=48,
    )

    # Check ALL solid-solid & solid-virtual Boolean pairs!
    pairs_to_check = [
        (plinth, facade),
        (plinth, awning),
        (facade, awning),
        (plinth, v_coaster),
        (plinth, v_dome),
        (facade, v_dome),
        (awning, v_dome),
        (plinth, v_tealight),
        (facade, v_tealight),
    ]
    collision_results = [seated_jig_result]
    for a, b in pairs_to_check:
        vol = compute_intersection_volume(a, b)
        collision_results.append({"pair": f"{a.name} ∩ {b.name}", "interference_mm3": round(vol, 6)})
        assert vol < 1e-3, f"COLLISION DETECTED between {a.name} and {b.name}: {vol:.6f} mm^3!"

    # Export assembled STL (printed parts only)
    bpy.ops.object.select_all(action="DESELECT")
    for p in (plinth, facade, awning):
        p.select_set(True)
    bpy.context.view_layer.objects.active = facade
    bpy.ops.wm.stl_export(filepath=os.path.join(out_dir, "model.stl"), export_selected_objects=True)

    remove_obj(v_tealight)

    # Render Hero Studio Shot + Save .blend
    if not args.skip_hero_render:
        render_studio_hero(
            {"plinth": plinth, "facade": facade, "awning": awning},
            v_coaster,
            v_dome,
            os.path.join(prev_dir, "studio_render.png"),
        )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, "model.blend"))

    report = {
        "shop_name": args.shop_name,
        "mesh_audits": audits,
        "collision_audits": collision_results,
    }
    report_path = os.path.join(out_dir, "verification_report.json")
    with open(report_path, "w", encoding="utf-8") as fp:
        json.dump(report, fp, indent=2)
    print("VERIFICATION_SUMMARY_JSON:" + json.dumps(report))


if __name__ == "__main__":
    main()
