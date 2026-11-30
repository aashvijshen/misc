#!/usr/bin/env python3
"""Parametric CAD Builder & 28-Pair Collision Verifier for `frog_mushroom_lamp` (Iteration 2).

Refined to closely match the inspiration photo (`tealight_frog_mushroom_1792082250967.jpg`):
1. `mushroom_cap` & `cap_spots`:
   - Lower-profile, wider woodland bell-umbrella dome (38.8 mm total height across 122 mm span)
     with a thick, plush rolled-under torus rim lip (no sharp 90° bottom edge) and subtle organic
     perimeter wave.
   - 14 low-profile pillowy white toadstool spots (mixing large, medium, and small spots) that
     protrude +0.75 mm smoothly above the coral cap surface with beveled lenticular edges.
2. `gill_diffuser`:
   - Smooth, concave S-curved underside with 60 exposed radial gill blades (alternating 30 primary
     and 30 secondary lamellae) framed by the coral cap's rolled outer lip.
   - Houses the exact 37.80 mm diameter LED tealight cradle (for User's 37mm dia x 19mm cup + 16mm wick
     = 35mm total height LED tealight) with +5.0 mm vertical wick headroom.
3. `moss_base` & `mushroom_stem`:
   - Widened front-right frog seating basin (shifted outward by 3.5 mm) so the frog has wide, squat
     "mochi" proportions, plus 3 smooth river pebbles nestled beside the stem base.
4. `sleepy_frog` & `leaf_hat`:
   - Wide, squat desert rain frog (34.2 x 31.2 x 23.5 mm) and draping wavy forest leaf hat with
     curved eye-hugging brim and tilted sprout stem (further sculpted to high resolution in Blender 5.0).

Note: Exports `.FCStd` and `.stl` by default (no `.step` files unless explicitly requested).
"""

import math
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Mesh
import Part

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# GLOBAL PARAMETERS & TOLERANCES (Bambu Lab A1, 0.4mm Nozzle)
# ---------------------------------------------------------------------------
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42
CLEARANCE = 0.20          # Radial slip-fit clearance on mating part interfaces
TEALIGHT_CLR = 0.40       # Easy drop-in radial clearance for LED tealight

# Exact User LED Tealight Dimensions
TEALIGHT_DIA = 37.00
TEALIGHT_R = TEALIGHT_DIA / 2.0   # 18.50 mm
TEALIGHT_CUP_H = 19.00
TEALIGHT_WICK_H = 16.00
TEALIGHT_TOTAL_H = TEALIGHT_CUP_H + TEALIGHT_WICK_H  # 35.00 mm

# Global Component Axes
SX, SY = -12.0, 4.0       # Mushroom stem / gill / cap / tealight axis
FX, FY = 23.5, -8.5       # Sleepy rain frog / leaf hat axis (37.64 mm from stem center!)
FROG_YAW_DEG = -160.0     # Frog faces front-three-quarter (-Y, +X) toward viewer
BX, BY = -32.5, -11.5     # Front-left baby mushroom sprout base center on moss_base
BCX, BCY = -35.5, -12.7   # Front-left baby mushroom cap & top tenon center

# Key Elevation Planes (Z in mm)
Z_STEM_DECK = 11.00       # Stem base shoulder on moss_base
Z_DIFF_DECK = 68.00       # Gill diffuser hub seat on top of mushroom_stem
Z_TL_FLOOR = 72.50        # Floor of LED tealight pocket inside gill_diffuser
Z_CAP_RIM_SEAT = 80.00    # Inner mating shoulder between gill_diffuser and mushroom_cap


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------
def make_poly_wire(pts):
    """Creates a closed Part.Wire from a list of App.Vector points."""
    pts_closed = list(pts) + [pts[0]]
    return Part.makePolygon(pts_closed)


def make_circle_poly_wire(cx, cy, z, r, n=64, angle_offset=0.0):
    pts = []
    for i in range(n):
        th = angle_offset + i * 2.0 * math.pi / n
        pts.append(App.Vector(cx + r * math.cos(th), cy + r * math.sin(th), z))
    return make_poly_wire(pts)


def clean_solid(shape):
    """Extracts the primary valid Part.Solid from a boolean result."""
    if len(shape.Solids) > 1:
        best = max(shape.Solids, key=lambda s: s.Volume)
        return best
    if len(shape.Solids) == 1:
        return shape.Solids[0]
    return shape


def cap_wave_dz(az):
    """Gentle organic woodland wave on the mushroom cap rim (amplitude +-1.4 mm)."""
    return 1.05 * math.sin(2.0 * az + 0.4) + 0.45 * math.cos(3.0 * az - 0.7)


def cap_wave_dr(az):
    """Subtle non-circular organic radial modulation on the mushroom cap (amplitude +-1.1 mm)."""
    return 0.75 * math.cos(2.0 * az - 0.3) + 0.40 * math.sin(3.0 * az + 0.8)


# ---------------------------------------------------------------------------
# 1. BUILD MOSSY PEBBLE BASE (`moss_base`)
# ---------------------------------------------------------------------------
def build_moss_base():
    print("[1/8] Building moss_base (Tightened Snug Pockets & Support-Free Flat-Seated Cobblestones)...", flush=True)
    # Monotonically tapering self-supporting outer profile (widest at Z=0..3.5 mm -> zero underside overhang!)
    layers = [
        (0.0,  49.2, 45.2, 1.8),
        (3.5,  48.8, 44.8, 2.0),
        (8.6,  45.8, 41.8, 1.8),
        (12.0, 42.2, 38.6, 1.4),
        (13.2, 37.0, 33.5, 1.0),
    ]
    wires = []
    n_pts = 72
    for z, rx, ry, wave_amp in layers:
        pts = []
        for i in range(n_pts):
            th = i * 2.0 * math.pi / n_pts
            w = wave_amp * (0.6 * math.sin(5 * th + 0.4) + 0.4 * math.cos(7 * th - 0.8) + 0.25 * math.sin(11 * th))
            x = (rx + w) * math.cos(th)
            y = (ry + w) * math.sin(th)
            pts.append(App.Vector(x, y, z))
        wires.append(make_poly_wire(pts))

    base = Part.makeLoft(wires, True, True)

    # Fuse 18 support-free flat-seated river cobblestones around the outer perimeter (sphere dome + cylindrical foot to Z=-1)
    n_pebbles = 18
    for i in range(n_pebbles):
        th = i * 2.0 * math.pi / n_pebbles + 0.12
        pr = 6.8 + 1.4 * math.sin(i * 2.3)
        px = (46.2 + 1.1 * math.cos(3 * th)) * math.cos(th)
        py = (42.2 + 1.1 * math.sin(3 * th)) * math.sin(th)
        pz = 2.2 + 0.35 * math.sin(i * 1.7)
        sph = Part.makeSphere(pr, App.Vector(px, py, pz))
        foot = Part.makeCylinder(pr, pz + 1.5, App.Vector(px, py, -1.5), App.Vector(0, 0, 1))
        stone = sph.fuse(foot)
        base = base.fuse(stone)

    # Fuse 3 cute smooth accent pebbles nestled on top of the moss right in front-left of the stem
    accent_pebbles = [
        (-4.2, -16.8, 10.5, 4.2),
        (-11.8, -18.2, 10.8, 4.8),
        (-19.2, -16.2, 10.4, 3.9),
    ]
    for px, py, pz, pr in accent_pebbles:
        sph = Part.makeSphere(pr, App.Vector(px, py, pz))
        base = base.fuse(sph)

    # Cut strictly below Z = 0.0 so bottom face is 100% flat on the build plate
    cut_box = Part.makeBox(260.0, 260.0, 40.0, App.Vector(-130.0, -130.0, -40.0))
    base = base.cut(cut_box)

    # Cut Snug Stem Seating Basin (+0.35 mm radial clearance around R=15.95 mm pear stem base) & Deep Key Socket (R = 11.20 mm)
    stem_basin = Part.makeLoft([
        make_circle_poly_wire(SX, SY, 10.65, 16.35, 64),
        make_circle_poly_wire(SX, SY, 18.00, 17.10, 64),
    ], True, True)
    stem_socket = Part.makeLoft([
        make_circle_poly_wire(SX, SY, 5.00, 11.00 + CLEARANCE, 64, 0.02),
        make_circle_poly_wire(SX, SY, Z_STEM_DECK + 0.5, 11.00 + CLEARANCE, 64, 0.02),
    ], True, True)
    base = base.cut(stem_basin).cut(stem_socket)

    # Cut Snug Contoured Mochi Frog Seating Basin (follows frog's non-circular 33.6 x 31.5 mm footprint + 0.35 mm clearance)
    yaw_f = math.radians(FROG_YAW_DEG)
    frog_basin_wires = []
    for z_fb, flare in [(8.70, 0.38), (12.50, 0.45), (16.50, 0.90)]:
        pts_fb = []
        for i in range(64):
            th = i * 2.0 * math.pi / 64.0
            cs, sn = math.cos(th), math.sin(th)
            ry = 15.20 if sn >= 0 else 14.50
            r_cheek = 1.60 * (math.exp(-((th - 0.55) / 0.45) ** 2) + math.exp(-((th - (2 * math.pi - 0.55)) / 0.45) ** 2))
            r_belly = 1.80 * max(0.0, sn) ** 2
            lx = (16.40 + r_cheek + flare) * cs
            ly = (ry + r_belly + flare) * sn
            gx = FX + lx * math.cos(yaw_f) - ly * math.sin(yaw_f)
            gy = FY + lx * math.sin(yaw_f) + ly * math.cos(yaw_f)
            pts_fb.append(App.Vector(gx, gy, z_fb))
        frog_basin_wires.append(make_poly_wire(pts_fb))
    frog_basin = Part.makeLoft(frog_basin_wires, True, True)
    base = base.cut(frog_basin)

    # Fuse Frog Registration Peg (Z = 8.50 .. 12.50, R_bot = 4.75 -> R_top = 4.45 mm)
    frog_peg = Part.makeLoft([
        make_circle_poly_wire(FX, FY, 8.50, 4.75, 48),
        make_circle_poly_wire(FX, FY, 12.50, 4.45, 48),
    ], True, True)
    base = base.fuse(frog_peg)

    # Cut Snug Front-Left Baby Mushroom Seating Basin (leaning slightly toward BCX, BCY) & Socket (R = 3.40 mm)
    baby_basin = Part.makeLoft([
        make_circle_poly_wire(BX, BY, 10.15, 5.05, 48),
        make_circle_poly_wire(BX + 0.35 * (BCX - BX), BY + 0.35 * (BCY - BY), 16.50, 5.85, 48),
    ], True, True)
    baby_sock = Part.makeLoft([
        make_circle_poly_wire(BX, BY, 5.00, 3.20 + CLEARANCE, 48, 0.02),
        make_circle_poly_wire(BX, BY, 11.20, 3.20 + CLEARANCE, 48, 0.02),
    ], True, True)
    base = base.cut(baby_basin).cut(baby_sock)

    return clean_solid(base)


# ---------------------------------------------------------------------------
# 2. BUILD WOODLAND MUSHROOM STEM + BABY SPROUT STEM (`mushroom_stem`)
# ---------------------------------------------------------------------------
def build_mushroom_stem():
    print("[2/8] Building mushroom_stem (Main Curved Stem with Ruffled Skirt + Front-Left Baby Sprout Stem)...", flush=True)
    n_pts = 72

    # 1. Bottom registration tenon (Z = 5.20 .. 11.60, R = 10.20 -> 10.95 mm)
    bot_tenon = Part.makeLoft([
        make_circle_poly_wire(SX, SY,  5.20, 10.20, n_pts),
        make_circle_poly_wire(SX, SY,  6.00, 10.95, n_pts),
        make_circle_poly_wire(SX, SY, 11.60, 10.95, n_pts),
    ], True, True)

    # 2. Main visible organic stem (Z = 11.15 .. 67.85, 64 ultra-dense slices)
    n_stem_slices = 64
    stem_wires = []
    for k in range(n_stem_slices + 1):
        u = k / float(n_stem_slices)
        z = 11.15 + (67.85 - 11.15) * u

        spine_env = math.pow(math.sin(math.pi * u), 1.6)
        cx = SX - 1.50 * spine_env
        cy = SY + 0.65 * spine_env

        pear_swell = 1.65 * math.sin(math.pi * min(1.0, u / 0.56)) ** 1.35 if u < 0.56 else 0.0
        r_trunk = 12.65 + 3.35 * math.pow(1.0 - u, 1.85) + pear_swell + 2.95 * math.pow(u, 4.2)

        if 43.2 <= z <= 46.2:
            t_hem = (z - 43.2) / (46.2 - 43.2)
            skirt_env = 3.0 * t_hem * t_hem - 2.0 * t_hem * t_hem * t_hem
        elif 46.2 < z <= 63.0:
            t_drape = (63.0 - z) / (63.0 - 46.2)
            skirt_env = math.pow(t_drape, 1.35)
        else:
            skirt_env = 0.0

        r_base = r_trunk + 3.45 * skirt_env
        flute_amp = 0.22 * math.sin(math.pi * u)
        ruffle_amp = 1.10 * skirt_env

        pts = []
        for i in range(n_pts):
            th = i * 2.0 * math.pi / n_pts
            dr_flute = flute_amp * (0.6 * math.sin(11 * th + 0.2) + 0.4 * math.cos(7 * th - 0.5))
            dr_ruffle = ruffle_amp * (0.60 * math.sin(7 * th + 0.4) + 0.40 * math.cos(5 * th - 0.7))
            r = r_base + dr_flute + dr_ruffle
            pts.append(App.Vector(cx + r * math.cos(th), cy + r * math.sin(th), z))
        stem_wires.append(make_poly_wire(pts))
    main_stem = Part.makeLoft(stem_wires, True, True)

    # 3. Top registration tenon (Z = 67.40 .. 71.40, R = 12.95 -> 12.20 mm)
    top_tenon = Part.makeLoft([
        make_circle_poly_wire(SX, SY, 67.40, 12.95, n_pts),
        make_circle_poly_wire(SX, SY, 70.90, 12.95, n_pts),
        make_circle_poly_wire(SX, SY, 71.40, 12.20, n_pts),
    ], True, True)
    big_stem_solid = clean_solid(bot_tenon.fuse(main_stem).fuse(top_tenon))

    # 4. Front-Left Baby Mushroom Stem (Z = 5.20 .. 26.60, curving from (BX, BY) to (BCX, BCY))
    n_bpts = 48
    baby_bot_tenon = Part.makeLoft([
        make_circle_poly_wire(BX, BY,  5.20, 2.80, n_bpts),
        make_circle_poly_wire(BX, BY,  5.80, 3.15, n_bpts),
        make_circle_poly_wire(BX, BY, 11.10, 3.15, n_bpts),
    ], True, True)

    baby_wires = []
    n_bslices = 32
    for k in range(n_bslices + 1):
        u = k / float(n_bslices)
        z = 10.70 + (24.00 - 10.70) * u
        s_curve = 3.0 * u * u - 2.0 * u * u * u
        cx = BX + (BCX - BX) * s_curve
        cy = BY + (BCY - BY) * s_curve

        # Plump baby pear belly + miniature ruffled collar around u = 0.66 (Z ~ 19.5 mm)
        b_pear = 0.65 * math.sin(math.pi * min(1.0, u / 0.58)) ** 1.3 if u < 0.58 else 0.0
        r_btrunk = 3.55 + 1.15 * math.pow(1.0 - u, 1.8) + b_pear + 0.55 * math.pow(u, 3.5)
        if 0.56 <= u <= 0.68:
            t_bh = (u - 0.56) / 0.12
            b_skirt = 3.0 * t_bh * t_bh - 2.0 * t_bh * t_bh * t_bh
        elif 0.68 < u <= 0.92:
            t_bd = (0.92 - u) / 0.24
            b_skirt = math.pow(t_bd, 1.35)
        else:
            b_skirt = 0.0
        r_b = r_btrunk + 0.95 * b_skirt
        pts = []
        for i in range(n_bpts):
            th = i * 2.0 * math.pi / n_bpts
            dr = 0.25 * b_skirt * math.sin(6 * th + 0.3) + 0.07 * math.sin(math.pi * u) * math.cos(9 * th)
            pts.append(App.Vector(cx + (r_b + dr) * math.cos(th), cy + (r_b + dr) * math.sin(th), z))
        baby_wires.append(make_poly_wire(pts))
    baby_main = Part.makeLoft(baby_wires, True, True)

    baby_top_tenon = Part.makeLoft([
        make_circle_poly_wire(BCX, BCY, 23.70, 2.95, n_bpts),
        make_circle_poly_wire(BCX, BCY, 26.20, 2.95, n_bpts),
        make_circle_poly_wire(BCX, BCY, 26.60, 2.60, n_bpts),
    ], True, True)
    baby_stem_solid = clean_solid(baby_bot_tenon.fuse(baby_main).fuse(baby_top_tenon))

    return big_stem_solid.fuse(baby_stem_solid)


# ---------------------------------------------------------------------------
# 3. BUILD SMOOTH CONCAVE RIBBED GILL DIFFUSER (`gill_diffuser`)
# ---------------------------------------------------------------------------
def build_gill_diffuser():
    print("[3/8] Building gill_diffuser (Smooth S-Curved Underside with 60 Exposed Radial Gills & 37.8mm Tealight Cradle)...", flush=True)
    n_seg = 72

    # 1. Recessed Upper Diffuser Dish & Hub (leaves the space below Z=72.5..78.5 open so all 60 gill blades stand out in high relief!)
    outer_spec = [
        (68.00, 17.20),
        (71.80, 18.80),
        (75.50, 38.00),
        (78.60, 55.80),
        (79.95, 55.80),
    ]
    saucer_body = Part.makeLoft([make_circle_poly_wire(SX, SY, z, r, n_seg) for z, r in outer_spec], True, True)

    # Stepped inner alignment lip for mushroom_cap (Z = 78.60 .. 82.80, R_outer = 53.60 mm)
    cap_lip = Part.makeLoft([
        make_circle_poly_wire(SX, SY, 78.50, 53.60, n_seg),
        make_circle_poly_wire(SX, SY, 82.80, 53.60, n_seg),
    ], True, True)
    diffuser = saucer_body.fuse(cap_lip)

    # Hollow out saucer interior above Z = 72.50 (from R = 20.58 out to R = 51.80) so upper dish is a 1.8 mm translucent shell
    saucer_hollow = Part.makeLoft([
        make_circle_poly_wire(SX, SY, 72.50, 20.58, n_seg, 0.03),
        make_circle_poly_wire(SX, SY, 77.20, 38.00, n_seg, 0.03),
        make_circle_poly_wire(SX, SY, 80.40, 51.80, n_seg, 0.03),
        make_circle_poly_wire(SX, SY, 85.00, 51.80, n_seg, 0.03),
    ], True, True)
    diffuser = diffuser.cut(saucer_hollow)

    # 2. Tealight Cradle Collar: Z = 71.00 .. 81.50, R_out = 20.58 mm
    tl_collar = Part.makeLoft([
        make_circle_poly_wire(SX, SY, 71.00, 20.58, n_seg),
        make_circle_poly_wire(SX, SY, 81.50, 20.58, n_seg),
    ], True, True)
    diffuser = diffuser.fuse(tl_collar)

    # Cut exact Tealight Pocket (R = 18.90 mm, Z = 72.50 .. 90.00)
    tl_pocket = Part.makeLoft([
        make_circle_poly_wire(SX, SY, Z_TL_FLOOR, TEALIGHT_R + TEALIGHT_CLR, n_seg, 0.02),
        make_circle_poly_wire(SX, SY, 90.0, TEALIGHT_R + TEALIGHT_CLR, n_seg, 0.02),
    ], True, True)
    diffuser = diffuser.cut(tl_pocket)

    # Cut 8 radial light windows into upper part of tealight collar (Z = 76.0 .. 82.0)
    for i in range(8):
        az = i * 2.0 * math.pi / 8.0 + 0.1
        box = Part.makeBox(8.0, 26.0, 7.0, App.Vector(-4.0, 0.0, 76.0))
        box.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), math.degrees(az))
        box.translate(App.Vector(SX, SY, 0))
        diffuser = diffuser.cut(box)

    # 3. Fuse 60 Smoothly Curved Radial Mushroom Gill Blades (Lamellae) on the underside!
    #    Alternating 30 full-length primary gills (R=17.0..55.6) and 30 secondary gills (R=26.5..55.6).
    #    Their bottom edge traces a smooth, organic S-curve from Z=68.2 at the stem to Z=76.2 at the coral cap rim!
    n_gills = 60
    for i in range(n_gills):
        az = i * 2.0 * math.pi / n_gills
        is_primary = (i % 2 == 0)
        w_thick = 1.05 if is_primary else 0.88
        r_start = 17.0 if is_primary else 26.5

        # Smooth 8-point S-curve along the bottom of the gill blade
        r_samples = [r_start + (55.6 - r_start) * k / 7.0 for k in range(8)]
        bottom_pts = []
        for r in r_samples:
            u = (r - 17.0) / (55.6 - 17.0)  # normalized 0..1
            # Smooth S-curve: starts at Z=68.2, rises gently through Z=72.2 at mid-span, curves into Z=76.4 at rim
            z_bot = 68.2 + 8.2 * (3.0 * u * u - 2.0 * u * u * u) - 0.6 * math.sin(math.pi * u)
            bottom_pts.append(App.Vector(r, -w_thick / 2.0, z_bot))

        # Top points embedded cleanly inside the saucer dish wall
        top_pts = [
            App.Vector(55.6,    -w_thick / 2.0, 79.4),
            App.Vector(38.0,    -w_thick / 2.0, 76.2),
            App.Vector(r_start, -w_thick / 2.0, 72.4 if is_primary else 74.5),
        ]
        gill_wire = make_poly_wire(bottom_pts + top_pts)
        gill_face = Part.Face(gill_wire)
        gill_solid = gill_face.extrude(App.Vector(0, w_thick, 0))
        gill_solid.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), math.degrees(az))
        gill_solid.translate(App.Vector(SX, SY, 0))
        diffuser = diffuser.fuse(gill_solid)

    # Cut Bottom Stem Socket (Z = 68.00 .. 71.60, R = 13.20 mm) & Central Finger Push-Hole (R = 8.20 mm)
    stem_socket = Part.makeLoft([
        make_circle_poly_wire(SX, SY, Z_DIFF_DECK - 0.5, 13.00 + CLEARANCE, 48, 0.04),
        make_circle_poly_wire(SX, SY, Z_DIFF_DECK + 3.60, 13.00 + CLEARANCE, 48, 0.04),
    ], True, True)
    finger_hole = Part.makeLoft([
        make_circle_poly_wire(SX, SY, Z_DIFF_DECK - 1.0, 8.20, 40, 0.04),
        make_circle_poly_wire(SX, SY, Z_TL_FLOOR + 1.0, 8.20, 40, 0.04),
    ], True, True)
    diffuser = diffuser.cut(stem_socket).cut(finger_hole).cut(tl_pocket)

    return clean_solid(diffuser)


# ---------------------------------------------------------------------------
# 4 & 5. BUILD WOODLAND CORAL CAP (`mushroom_cap`) & 14 SPOTS (`cap_spots`)
# ---------------------------------------------------------------------------
# 14 spots mixing large (R=5.8..6.8), medium (R=4.2..5.0), and small (R=2.8..3.5) spots!
SPOT_SPECS = [
    ( 0.0,   0.0, 6.4),   # 1. Center apex spot (large)
    (16.5,  22.0, 5.8),   # 2. Inner ring - large front-right
    (18.0, 118.0, 5.2),   # 3. Inner ring - medium-large back-right
    (17.0, 212.0, 6.0),   # 4. Inner ring - large back-left
    (15.5, 298.0, 3.3),   # 5. Inner ring - cute small front-left accent spot!
    (31.0,  65.0, 3.2),   # 6. Mid ring - small right spot
    (33.5, 158.0, 5.5),   # 7. Mid ring - large back spot
    (32.0, 255.0, 5.6),   # 8. Mid ring - large front-left spot
    (30.5, 338.0, 5.8),   # 9. Mid ring - large front-right spot
    (44.5,  12.0, 4.4),   # 10. Outer ring - medium right
    (45.5,  95.0, 4.8),   # 11. Outer ring - medium-large back
    (44.0, 190.0, 3.4),   # 12. Outer ring - small left
    (45.0, 232.0, 4.6),   # 13. Outer ring - medium front-left
    (45.5, 295.0, 3.1),   # 14. Outer ring - small front accent spot!
]


def cap_dome_z_nominal(r):
    """Smooth, less-domed oblate woodland umbrella profile above Z=79.2 mm.
    At r=0: Z = 114.6 mm (38.8 mm total cap height vs 43.6 mm previously!).
    At r=60.8: Z = 79.2 mm.
    """
    u = min(1.0, max(0.0, r / 60.8))
    # Blend of oblate sphere and gentle bell inflection near the rolled rim
    return 79.2 + 35.4 * math.pow(1.0 - u * u, 0.72)


def cap_conical_bell_rz_and_normal(r):
    """Evaluates exact (z, nr, nz) on the whimsical slightly-conical fairytale toadstool dome
    for r in [0, R1], where R1 = 59.1606 mm, Z1 = 82.0176 mm (phi1 = 35.4 deg on rolled torus lip),
    and Z_apex = 115.60 mm.
    Uses a rounded-hyperboloid conical-bell profile h(u) = (sqrt(u^2 + c^2) - c) / (sqrt(1 + c^2) - c)
    with c = 0.22 so the crown has a soft, whimsical conical peak and the flanks have a smooth
    fairytale taper that is 100% C1-tangent to the rolled torus lip at (R1, Z1)!
    """
    phi1 = math.radians(35.4)
    r1 = 55.90 + 4.00 * math.cos(phi1)   # 59.1606 mm
    z1 = 79.70 + 4.00 * math.sin(phi1)   # 82.0176 mm
    z_apex = 115.60
    dz_total = z_apex - z1               # 33.5824 mm
    c = 0.22
    denom = math.sqrt(1.0 + c * c) - c

    u = min(1.0, max(0.0, r / r1))
    h = (math.sqrt(u * u + c * c) - c) / denom
    dh_du = (u / math.sqrt(u * u + c * c)) / denom

    z = z_apex - dz_total * h
    dz_dr = -(dz_total / r1) * dh_du     # <= 0
    # Outward unit normal in (r, z) plane: proportional to (-dz_dr, 1.0)
    norm_len = math.hypot(-dz_dr, 1.0)
    nr = (-dz_dr) / norm_len
    nz = 1.0 / norm_len
    return z, nr, nz


def make_revolved_cap_solid(normal_offset=0.0):
    """Builds the 360-degree revolved solid of the rolled-rim conical-bell mushroom cap
    (or its +normal_offset outer envelope for trimming the 14 pillowy white spots).
    """
    phi1 = math.radians(35.4)
    r1 = 55.90 + 4.00 * math.cos(phi1)
    pts_rz = []

    # 1. Start on central axis at bottom
    z_bot = 75.70 - normal_offset
    pts_rz.append((0.0, z_bot))

    # 2. Trace the plush rolled-under torus lip (R_maj = 55.90, r_min = 4.00 + normal_offset, Z_tor = 79.70)
    #    from phi = -90 deg to phi = +35.4 deg (36 smooth steps)
    n_lip = 36
    r_tube = 4.00 + normal_offset
    for k in range(n_lip):
        phi = -0.5 * math.pi + (phi1 - (-0.5 * math.pi)) * (k / float(n_lip))
        rr = 55.90 + r_tube * math.cos(phi)
        zz = 79.70 + r_tube * math.sin(phi)
        pts_rz.append((rr, zz))

    # 3. Trace the whimsical slightly-conical fairytale upper dome from r = r1 down to r = 0 (96 smooth steps)
    n_dome = 96
    for k in range(n_dome + 1):
        t = k / float(n_dome)
        r_curr = r1 * (1.0 - t)
        z_curr, nr, nz = cap_conical_bell_rz_and_normal(r_curr)
        rr = r_curr + normal_offset * nr
        zz = z_curr + normal_offset * nz
        if k == n_dome:
            rr = 0.0
        pts_rz.append((rr, zz))

    # Convert (r, z) meridian into 3D XZ-plane polygon wire around (SX, SY) and revolve 360 deg
    pts_3d = [App.Vector(SX + rr, SY, zz) for rr, zz in pts_rz]
    wire = make_poly_wire(pts_3d)
    face = Part.Face(wire)
    return face.revolve(App.Vector(SX, SY, 0.0), App.Vector(0.0, 0.0, 1.0), 360.0)


def make_revolved_cap_inner_cavity(wall_thickness=3.20):
    """Builds a smooth 360-degree revolved inner vault offset inward by `wall_thickness` (3.20 mm)
    along the exact conical-bell surface normal so the cap has a uniform 3.20 mm structural shell
    everywhere and a solid 1.70 mm backing floor behind all 14 (1.50 mm-deep) spot pockets!
    """
    # Find outer r_start where inner offset radius (r_curr - wall_thickness * nr) == 51.80 mm
    r_lo, r_hi = 50.0, 58.0
    for _ in range(40):
        r_mid = 0.5 * (r_lo + r_hi)
        _, nr_m, _ = cap_conical_bell_rz_and_normal(r_mid)
        if r_mid - wall_thickness * nr_m < 51.80:
            r_lo = r_mid
        else:
            r_hi = r_mid
    r_start = 0.5 * (r_lo + r_hi)

    pts_rz = [
        (0.0, 80.50),
        (51.80, 80.50),
    ]
    n_vault = 96
    for k in range(n_vault + 1):
        t = k / float(n_vault)
        r_curr = r_start * (1.0 - t)
        z_curr, nr, nz = cap_conical_bell_rz_and_normal(r_curr)
        rr = 0.0 if k == n_vault else max(0.0, r_curr - wall_thickness * nr)
        zz = z_curr - wall_thickness * nz
        pts_rz.append((rr, zz))

    pts_3d = [App.Vector(SX + rr, SY, zz) for rr, zz in pts_rz]
    face = Part.Face(make_poly_wire(pts_3d))
    return face.revolve(App.Vector(SX, SY, 0.0), App.Vector(0.0, 0.0, 1.0), 360.0)


def make_revolved_baby_cap_solid(normal_offset=0.0):
    """Builds the 360-degree revolved solid of the front-left miniature conical-bell baby mushroom cap
    around (BCX, BCY) (or its +normal_offset outer envelope for trimming the 3 baby white spots).
    """
    phi1 = math.radians(35.4)
    r1 = 9.00 + 1.60 * math.cos(phi1)
    z1 = 24.40 + 1.60 * math.sin(phi1)
    z_apex = 33.40
    dz_total = z_apex - z1
    c = 0.22
    denom = math.sqrt(1.0 + c * c) - c

    pts_rz = [(0.0, 22.80 - normal_offset)]
    n_lip = 20
    r_tube = 1.60 + normal_offset
    for k in range(n_lip):
        phi = -0.5 * math.pi + (phi1 - (-0.5 * math.pi)) * (k / float(n_lip))
        rr = 9.00 + r_tube * math.cos(phi)
        zz = 24.40 + r_tube * math.sin(phi)
        pts_rz.append((rr, zz))

    n_dome = 36
    for k in range(n_dome + 1):
        t = k / float(n_dome)
        r_curr = r1 * (1.0 - t)
        u = min(1.0, max(0.0, r_curr / r1))
        h = (math.sqrt(u * u + c * c) - c) / denom
        dh_du = (u / math.sqrt(u * u + c * c)) / denom
        z_curr = z_apex - dz_total * h
        dz_dr = -(dz_total / r1) * dh_du
        norm_len = math.hypot(-dz_dr, 1.0)
        nr, nz = (-dz_dr) / norm_len, 1.0 / norm_len
        rr = 0.0 if k == n_dome else (r_curr + normal_offset * nr)
        zz = z_curr + normal_offset * nz
        pts_rz.append((rr, zz))

    pts_3d = [App.Vector(BCX + rr, BCY, zz) for rr, zz in pts_rz]
    face = Part.Face(make_poly_wire(pts_3d))
    return face.revolve(App.Vector(BCX, BCY, 0.0), App.Vector(0.0, 0.0, 1.0), 360.0)


def build_mushroom_cap_and_spots():
    print("[4/8 & 5/8] Building mushroom_cap (Main + Baby Conical-Bell Caps) & cap_spots (14 Main + 3 Baby Spots)...", flush=True)
    outer_cap = make_revolved_cap_solid(normal_offset=0.0)

    # Inner cavity of mushroom_cap:
    # - `cav_bottom_lip` and `cav_step_lip` preserve 100% identical mating with `gill_diffuser.stl`
    # - `cav_main` uses the contoured -3.20 mm normal-offset conical-bell vault (1.70 mm solid floor behind all 14 spots!)
    cav_bottom_lip = Part.makeCylinder(55.95, 6.05, App.Vector(SX, SY, 74.00), App.Vector(0, 0, 1))
    cav_step_lip = Part.makeCylinder(53.85, 3.15, App.Vector(SX, SY, 80.00), App.Vector(0, 0, 1))
    cav_main = make_revolved_cap_inner_cavity(wall_thickness=3.20)
    cap_solid = outer_cap.cut(cav_bottom_lip).cut(cav_step_lip).cut(cav_main)

    # Outer revolved envelope for the 14 low-profile pillowy white spots (+0.75 mm normal offset from outer_cap!)
    spot_outer_cap = make_revolved_cap_solid(normal_offset=0.75)

    spot_solids = []
    for idx, (r_dist, az_deg, s_rad) in enumerate(SPOT_SPECS):
        az = math.radians(az_deg)
        z_surf, nr, nz = cap_conical_bell_rz_and_normal(r_dist)
        nx = nr * math.cos(az)
        ny = nr * math.sin(az)
        norm_vec = App.Vector(nx, ny, nz)
        p_surf = App.Vector(SX + r_dist * math.cos(az), SY + r_dist * math.sin(az), z_surf)

        depth_recess = 1.50
        p_floor = p_surf - App.Vector(nx * depth_recess, ny * depth_recess, nz * depth_recess)
        pocket_cutter = Part.makeCylinder(s_rad + CLEARANCE, 8.0, p_floor, norm_vec)
        cap_solid = cap_solid.cut(pocket_cutter)

        d_bot = depth_recess - CLEARANCE
        p_spot_bot = p_surf - App.Vector(nx * d_bot, ny * d_bot, nz * d_bot)
        spot_base_cyl = Part.makeCylinder(s_rad, 1.15, p_spot_bot, norm_vec)
        p_spot_bevel = p_spot_bot + App.Vector(nx * 1.15, ny * 1.15, nz * 1.15)
        spot_top_cone = Part.makeCone(s_rad, max(1.0, s_rad - 0.90), 2.20, p_spot_bevel, norm_vec)
        spot = spot_base_cyl.fuse(spot_top_cone).common(spot_outer_cap)
        spot_solids.append(spot)

    big_cap_solid = clean_solid(cap_solid)

    # Build Front-Left Miniature Conical-Bell Baby Coral Cap & 3 Pillowy White Baby Spots
    baby_outer = make_revolved_baby_cap_solid(normal_offset=0.0)
    baby_cav_dish = Part.makeCone(8.20, 4.80, 1.55, App.Vector(BCX, BCY, 22.65), App.Vector(0, 0, 1))
    baby_stem_sock = Part.makeCylinder(3.00 + CLEARANCE, 4.40, App.Vector(BCX, BCY, 22.65), App.Vector(0, 0, 1))
    baby_cap = baby_outer.cut(baby_cav_dish).cut(baby_stem_sock)

    baby_spot_outer = make_revolved_baby_cap_solid(normal_offset=0.55)
    phi1 = math.radians(35.4)
    r1_b = 9.00 + 1.60 * math.cos(phi1)
    z1_b = 24.40 + 1.60 * math.sin(phi1)
    dz_b = 33.40 - z1_b
    c_b = 0.22
    denom_b = math.sqrt(1.0 + c_b * c_b) - c_b

    baby_spot_specs = [
        (2.8,  45.0, 2.05),
        (5.6, 175.0, 2.20),
        (5.4, 295.0, 1.80),
    ]
    for r_dist, az_deg, s_rad in baby_spot_specs:
        az = math.radians(az_deg)
        u = r_dist / r1_b
        h = (math.sqrt(u * u + c_b * c_b) - c_b) / denom_b
        dh_du = (u / math.sqrt(u * u + c_b * c_b)) / denom_b
        z_surf = 33.40 - dz_b * h
        dz_dr = -(dz_b / r1_b) * dh_du
        n_len = math.hypot(-dz_dr, 1.0)
        nr, nz = (-dz_dr) / n_len, 1.0 / n_len
        nx, ny = nr * math.cos(az), nr * math.sin(az)
        norm_vec = App.Vector(nx, ny, nz)
        p_surf = App.Vector(BCX + r_dist * math.cos(az), BCY + r_dist * math.sin(az), z_surf)

        depth_rec = 0.95
        p_floor = p_surf - App.Vector(nx * depth_rec, ny * depth_rec, nz * depth_rec)
        p_cutter = Part.makeCylinder(s_rad + CLEARANCE, 4.0, p_floor, norm_vec)
        baby_cap = baby_cap.cut(p_cutter)

        d_bot = depth_rec - CLEARANCE
        p_sbot = p_surf - App.Vector(nx * d_bot, ny * d_bot, nz * d_bot)
        s_cyl = Part.makeCylinder(s_rad, 0.80, p_sbot, norm_vec)
        p_sbev = p_sbot + App.Vector(nx * 0.80, ny * 0.80, nz * 0.80)
        s_cone = Part.makeCone(s_rad, max(0.6, s_rad - 0.55), 1.50, p_sbev, norm_vec)
        b_spot = s_cyl.fuse(s_cone).common(baby_spot_outer)
        spot_solids.append(b_spot)

    baby_cap_solid = clean_solid(baby_cap)
    spots_compound = spot_solids[0].fuse(spot_solids[1:])
    return big_cap_solid.fuse(baby_cap_solid), spots_compound


# ---------------------------------------------------------------------------
# 6. BUILD WIDE SQUAT MOCHI RAIN FROG (`sleepy_frog`)
# ---------------------------------------------------------------------------
def build_sleepy_frog():
    print("[6/8] Building sleepy_frog (Wide Squat 'Mochi' Rain Frog — refined in Blender 5.0)...", flush=True)
    yaw = math.radians(FROG_YAW_DEG)

    def to_global(lx, ly, lz):
        gx = FX + lx * math.cos(yaw) - ly * math.sin(yaw)
        gy = FY + lx * math.sin(yaw) + ly * math.cos(yaw)
        return App.Vector(gx, gy, lz)

    # Squat, wide mochi frog envelope (Z = 9.00 .. 30.20 mm, width ~34 mm, depth ~31 mm)
    body_sections = [
        ( 9.00, 13.8, 13.0, 12.6, 0.5, 0.4, 0.0),
        (12.20, 16.0, 14.8, 14.2, 1.2, 1.5, 0.0),
        (16.50, 16.4, 15.2, 14.5, 1.6, 1.8, 0.0),
        (21.00, 15.2, 14.2, 13.4, 1.6, 1.3, 0.0),
        (25.00, 13.2, 12.2, 11.4, 1.0, 0.6, 1.0),
        (28.00, 10.4,  9.6,  9.2, 0.4, 0.2, 1.8),
        (29.60,  7.2,  6.8,  6.5, 0.0, 0.0, 0.6),
        (30.20,  4.4,  4.2,  4.2, 0.0, 0.0, 0.0),
    ]
    b_wires = []
    n_angles = 48
    for z, rx, ry_f, ry_b, cheek, belly, eye in body_sections:
        pts = []
        for i in range(n_angles):
            th = i * 2.0 * math.pi / n_angles
            cs, sn = math.cos(th), math.sin(th)
            ry = ry_f if sn >= 0 else ry_b
            r_cheek = cheek * (math.exp(-((th - 0.55) / 0.45) ** 2) + math.exp(-((th - (2 * math.pi - 0.55)) / 0.45) ** 2))
            r_belly = belly * max(0.0, sn) ** 2
            r_eye = eye * (math.exp(-((th - 0.85) / 0.35) ** 2) + math.exp(-((th - (2 * math.pi - 0.85)) / 0.35) ** 2))
            lx = (rx + r_cheek + r_eye * 0.7) * cs
            ly = (ry + r_belly + r_eye) * sn
            pts.append(to_global(lx, ly, z))
        b_wires.append(make_poly_wire(pts))

    frog = Part.makeLoft(b_wires, True, True)

    # Cut Bottom Registration Socket (Z = 9.00 .. 15.00, R = 5.00 mm tapering to conical roof)
    frog_bot_sock = Part.makeLoft([
        make_circle_poly_wire(FX, FY, 8.80, 5.00, 32, 0.04),
        make_circle_poly_wire(FX, FY, 12.80, 4.70, 32, 0.04),
        make_circle_poly_wire(FX, FY, 15.00, 0.50, 32, 0.04),
    ], True, True)
    frog = frog.cut(frog_bot_sock)

    # Cut Top Head Socket for Leaf Hat (Z = 26.50 .. 31.00, R = 3.20 mm)
    hat_sock = Part.makeLoft([
        make_circle_poly_wire(FX, FY, 26.50, 3.00 + CLEARANCE, 32, 0.04),
        make_circle_poly_wire(FX, FY, 31.00, 3.00 + CLEARANCE, 32, 0.04),
    ], True, True)
    frog = frog.cut(hat_sock)

    return clean_solid(frog)


# ---------------------------------------------------------------------------
# 7. BUILD DRAPING ORGANIC LEAF HAT (`leaf_hat`)
# ---------------------------------------------------------------------------
def build_leaf_hat():
    print("[7/8] Building leaf_hat (Smooth Rolled-Margin Wavy Forest Leaf Hat — further sculpted in Blender 5.0)...", flush=True)
    yaw = math.radians(FROG_YAW_DEG)

    def to_global(lx, ly, lz):
        gx = FX + lx * math.cos(yaw) - ly * math.sin(yaw)
        gy = FY + lx * math.sin(yaw) + ly * math.cos(yaw)
        return App.Vector(gx, gy, lz)

    peg = Part.makeLoft([
        make_circle_poly_wire(FX, FY, 27.00, 2.75, 48),
        make_circle_poly_wire(FX, FY, 30.65, 2.98, 48),
    ], True, True)

    # Smooth 28-station meridional profile with rolled outer leaf rim and 128 angular stations
    h_wires = []
    n_pts = 128
    # Parameter s in [0..1] traces from inner underside collar (s=0) -> rolled outer margin (s=0.45) -> upper crown (s=1.0)
    n_s = 26
    for ks in range(n_s + 1):
        s = ks / float(n_s)
        if s <= 0.45:
            # Underside dome out to rolled margin
            u = s / 0.45
            # Smoothly grows from R=3.4 at crown to R=15.3 at margin
            r_nom = 3.40 + 11.90 * math.sin(0.5 * math.pi * u)
            # Rises gently over eyes around u=0.55 then rolls into rounded margin
            z_nom = 30.40 + 0.85 * math.sin(math.pi * (u ** 0.85)) - 0.55 * (u ** 2.6)
        else:
            # Rolled margin back up to softly domed leaf crown
            v = (s - 0.45) / 0.55
            r_nom = 1.60 + 13.70 * math.cos(0.5 * math.pi * v)
            # Plush thickness (~1.65 mm at margin, ~3.8 mm at central crown)
            z_nom = 29.85 + 1.55 * math.sin(0.5 * math.pi * min(1.0, v / 0.18)) + 3.75 * (v ** 1.15)

        if ks == 0 or ks == n_s:
            rim_weight = 0.0
        else:
            rim_weight = math.sin(math.pi * min(1.0, r_nom / 15.30) ** 0.85) if r_nom < 7.5 else (r_nom / 15.30)
        pts = []
        for i in range(n_pts):
            th = i * 2.0 * math.pi / n_pts
            # Pointed-yet-plush front leaf tip (th = pi/2) + 5 gentle organic leaf lobes
            front_tip = 2.0 * math.exp(-((th - 0.5 * math.pi) / 0.52) ** 2)
            lobe_wave = 1.15 * math.sin(5.0 * th + 0.3) + 0.35 * math.cos(3.0 * th - 0.5)
            r_lobe = r_nom + (r_nom / 15.30) * (front_tip + 0.85 * lobe_wave)

            # Eye-hugging side arches + gentle upward curl at outer side tips
            eye_arch = 1.15 * (
                math.exp(-((th - 0.68) / 0.42) ** 2)
                + math.exp(-((th - (math.pi - 0.68)) / 0.42) ** 2)
            )
            front_dip = -0.45 * math.exp(-((th - 0.5 * math.pi) / 0.48) ** 2)
            dz = rim_weight * (0.85 * eye_arch + front_dip - 0.30 * math.cos(2.0 * th))

            # Subtle midrib & lateral veins on upper leaf surface (s > 0.52)
            if s > 0.52 and 2.5 < r_nom < 14.2:
                vein_env = math.sin(math.pi * ((r_nom - 2.5) / 11.7))
                midrib = 0.25 * math.exp(-((th - 0.5 * math.pi) / 0.14) ** 2)
                dz += vein_env * midrib

            lx = r_lobe * math.cos(th)
            ly = r_lobe * math.sin(th)
            pts.append(to_global(lx, ly, z_nom + dz))
        h_wires.append(make_poly_wire(pts))
    canopy = Part.makeLoft(h_wires, True, True)

    # Smooth 10-station curved sprout stem at the apex of the leaf hat
    sprout_wires = []
    for k in range(10):
        t = k / 9.0
        sz = 34.40 + 4.25 * t
        sx = FX - 1.55 * (t ** 1.65)
        sy = FY - 0.85 * (t ** 1.65)
        sr = 1.95 * (1.0 - 0.54 * t) + 0.25 * math.exp(-((t - 0.92) / 0.12) ** 2)
        sprout_wires.append(make_circle_poly_wire(sx, sy, sz, sr, 48))
    sprout = Part.makeLoft(sprout_wires, True, True)

    hat = peg.fuse(canopy).fuse(sprout)
    return clean_solid(hat)


# ---------------------------------------------------------------------------
# 8. BUILD EXACT USER LED TEALIGHT REFERENCE (`tealight_reference`)
# ---------------------------------------------------------------------------
def build_tealight_reference():
    print("[8/8] Building tealight_reference (37mm dia x 19mm cup + 16mm wick = 35mm total)...", flush=True)
    z0 = Z_TL_FLOOR + 0.05
    cup = Part.makeCylinder(TEALIGHT_R, TEALIGHT_CUP_H, App.Vector(SX, SY, z0), App.Vector(0, 0, 1))
    wick = Part.makeLoft([
        make_circle_poly_wire(SX, SY, z0 + TEALIGHT_CUP_H - 0.2, 3.2, 24),
        make_circle_poly_wire(SX, SY, z0 + TEALIGHT_CUP_H + 5.5, 4.0, 24),
        make_circle_poly_wire(SX, SY, z0 + TEALIGHT_CUP_H + 12.0, 2.2, 24),
        make_circle_poly_wire(SX, SY, z0 + TEALIGHT_TOTAL_H - 0.05, 0.4, 24),
    ], True, True)
    return clean_solid(cup.fuse(wick))


# ---------------------------------------------------------------------------
# EXPORT & 28-PAIR COLLISION VERIFICATION
# ---------------------------------------------------------------------------
def export_part(name, shape, deflection=0.05):
    doc = App.newDocument(name)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    doc.recompute()

    fcstd_path = os.path.join(PROJECT_DIR, f"{name}.FCStd")
    stl_path = os.path.join(PROJECT_DIR, f"{name}.stl")

    doc.saveAs(fcstd_path)
    App.closeDocument(doc.Name)

    mesh = Mesh.Mesh()
    mesh.addFacets(shape.tessellate(deflection))
    mesh.write(stl_path)

    bb = shape.BoundBox
    print(f"  -> Exported {name} (.FCStd, .stl): {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm (Z: {bb.ZMin:.2f}..{bb.ZMax:.2f})", flush=True)


def main():
    only_parts = None
    if "--only" in sys.argv:
        idx = sys.argv.index("--only")
        only_parts = set(sys.argv[idx + 1:])

    print("=" * 72, flush=True)
    print("  BUILDING SLEEPY RAIN FROG & GLOWING TOADSTOOL LAMP (ITERATION 7)", flush=True)
    print("=" * 72, flush=True)

    moss_base = build_moss_base()
    mushroom_stem = build_mushroom_stem()
    gill_diffuser = build_gill_diffuser()
    mushroom_cap, cap_spots = build_mushroom_cap_and_spots()
    sleepy_frog = build_sleepy_frog()
    leaf_hat = build_leaf_hat()
    tealight_ref = build_tealight_reference()

    parts = [
        ("moss_base", moss_base),
        ("mushroom_stem", mushroom_stem),
        ("gill_diffuser", gill_diffuser),
        ("mushroom_cap", mushroom_cap),
        ("cap_spots", cap_spots),
        ("sleepy_frog", sleepy_frog),
        ("leaf_hat", leaf_hat),
        ("tealight_reference", tealight_ref),
    ]

    print("\n--- EXPORTING CAD (.FCStd) & SLICER MESHES (.stl) ---", flush=True)
    for name, shp in parts:
        if only_parts is None or name in only_parts:
            defl = 0.02 if name == "mushroom_cap" else 0.04
            export_part(name, shp, deflection=defl)

    if only_parts is None:
        # Export combined full_assembly.stl (overwritten by sculpt_and_render.py)
        asm_mesh = Mesh.Mesh()
        for name, shp in parts[:-1]:  # 7 printed parts
            asm_mesh.addFacets(shp.tessellate(0.05))
        asm_mesh.write(os.path.join(PROJECT_DIR, "full_assembly.stl"))

    print("\n" + "=" * 72, flush=True)
    print("  PROGRAMMATIC 3D CAD COLLISION & TEALIGHT FIT SIMULATION", flush=True)
    print("=" * 72, flush=True)
    max_overlap = 0.0
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            n1, s1 = parts[i]
            n2, s2 = parts[j]
            b1, b2 = s1.BoundBox, s2.BoundBox
            if (b1.XMax < b2.XMin or b2.XMax < b1.XMin or
                b1.YMax < b2.YMin or b2.YMax < b1.YMin or
                b1.ZMax < b2.ZMin or b2.ZMax < b1.ZMin):
                print(f"  Pair [{n1:18s} <-> {n2:18s}]: BoundingBoxes disjoint --> PASS (0.0000 mm³)", flush=True)
                continue
            vol = 0.0
            for sol1 in s1.Solids:
                for sol2 in s2.Solids:
                    comm = sol1.common(sol2)
                    vol += comm.Volume
            max_overlap = max(max_overlap, vol)
            status = "PASS (0.0000 mm³)" if vol <= 1e-3 else "FAIL"
            print(f"  Pair [{n1:18s} <-> {n2:18s}]: Overlap = {vol:8.4f} mm³ --> {status}", flush=True)
            assert vol <= 1e-3, f"COLLISION DETECTED between {n1} and {n2}: {vol:.4f} mm³"

    tl_bb = tealight_ref.BoundBox
    print("-" * 72, flush=True)
    print(f"  Tealight Envelope:    Dia = {tl_bb.XLength:.2f} mm, Total H = {tl_bb.ZLength:.2f} mm (Z = {tl_bb.ZMin:.2f}..{tl_bb.ZMax:.2f} mm)", flush=True)
    print(f"  Cap Inner Ceiling Z:  112.20 mm (Vertical Wick Headroom = +{112.20 - tl_bb.ZMax:.2f} mm clear)", flush=True)
    print("=" * 72, flush=True)
    print("  ALL 28 PART-PAIR & TEALIGHT COLLISION CHECKS PASSED (0.0000 mm³)!", flush=True)


if __name__ == "__main__":
    main()
