#!/usr/bin/env python3
"""Parametric FreeCAD 3D Builder & Kinematic Verifier for `zephyr_laptop_dock` (Iteration 4.0).

"Atelier Tambour & Arch" — 4-Zone Stepped Desk Organizer (Full-Width Front-Facing Laptop Stand +
Full-Width S-Wave Bookcase Gallery + Mac-Charger-Ready Removable Tambour Cable Vault w/ Filament-Pin
Barrel Hinge & Positive XY-Flex Snap-Latch + Twin Front Cascade Pen & Brush Holders):

  1. `zephyr_dock_base.FCStd` / `.stl` (237.2 x 161.2 x 108.0 mm, prints flat on Z=0):
     - BACK ROW: Crowned front-facing vertical laptop stand (19.0 mm clear slot, open ends above Z=28 mm).
     - FULL-WIDTH MIDDLE ROW: Sweeping S-wave bookcase & notebook gallery (229.2 x 38.0 mm clear).
     - FRONT-LEFT: Open-front recessed docking deck (Z=4.6 mm floor + left alignment curb).
     - FRONT-RIGHT: Streamlined twin cascade-sloped Pen & Brush Holders (2x 38.1 x 89.4 mm deep cups),
       wrapped in convex tambour reeding & elevated on floating colonnade arch feet.
     - Maker's Mark: Subtractive deboss (`26.0 x 0.40 mm`) on the flat `Z=0` underside.

  2. `multi_cable_tub.FCStd` / `.stl` (145.6 x 91.0 x 60.8 mm outer / 141.4 x 86.8 x 51.4 mm clear):
     - Holds Apple 70W, 96W, or 140W MacBook USB-C power brick + AC plug + coiled 2m MagSafe 3 cord.
     - True 1.75 mm Filament-Pin Barrel Hinge ears (`Ø 2.10 mm` teardrop bore, `|Y| = 17.05..26.50 mm`).
     - Rigid 45-deg barbed Snap-Catch Post at front-right (`X = +47.5 mm`) + 2 anti-wiggle rim lugs.
     - Lower convex tambour reeding + upper front frieze Maker's Mark `cartouche` (`24.0 x 0.60 mm`).

  3. `multi_cable_lid.FCStd` / `.stl` (145.6 x 91.0 x 10.5 mm, prints flat on Z=0, 0 supports):
     - Flat 3.0 mm solid underside deck + 7.5 mm deep sunken EDC valet dish on top.
     - 1.75 mm Filament-Pin center knuckle (`|Y| <= 16.80 mm`, `Ø 2.10 mm` teardrop bore; 1:1 backwards-
       compatible with Iteration 3.0 tubs after drilling `Ø 2.0 mm` through the existing hinge ears!).
     - Front-Right XY-Plane Horizontal-Flex Snap-Latch Clasp + Thumb-Release Tab (locks positively
       against springy coiled cables with 0.65 mm mechanical undercut & zero layer-line delamination).
     - Matching underside anti-wiggle locator pockets (zero 2D lid drift).

  4. `cable_dividers.FCStd` / `.stl` (3 interchangeable 1.68 mm scalloped slide-in cards) +
     `retrofit_catch_post.stl` (optional <1g glue-on catch post for upgrading already-printed v3.0 tubs!).

  5. `model.FCStd` / `.stl`:
     - Full 6-body standing assembly verified with 0.000000 mm^3 OpenCASCADE Boolean interference!
"""

import argparse
import math
import os
import subprocess
import sys
import tempfile

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

REPO_TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
if REPO_TOOLS not in sys.path:
    sys.path.append(REPO_TOOLS)

import FreeCAD as App
import Mesh
import MeshPart
import Part
from maker_mark import apply_maker_mark


# ==============================================================================
# TOP-LEVEL PARAMETRIC VARIABLES & BAMBU A1 TOLERANCES (mm)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42
WALL_4P = 4 * LINE_WIDTH          # 1.68 mm (4 perimeters — slide-in dividers)
WALL_5P = 5 * LINE_WIDTH          # 2.10 mm (5 perimeters — vault hull & inner pen walls)
WALL_8P = 8 * LINE_WIDTH          # 3.36 mm (8 perimeters — outer architectural chassis walls)

FIT_CLEARANCE = 0.24              # Smooth slip clearance on divider tracks
HINGE_RADIAL_CLEAR = 0.30         # Captive 45-deg conical hinge clearance

# Overall Organizer Footprint (Fits Bambu A1 256 x 256 mm Bed with >= 20 mm Margin!)
W_TOT = 236.00                    # X in [-118.0 .. +118.0]
D_TOT = 160.00                    # Y in [-80.0 .. +80.0]
R_OUTER = 18.00                   # Architectural corner radius

# Zone Boundaries
LAP_Y0 = 57.50                    # 19.00 mm clear vertical laptop slot (Y = 57.50 .. 76.50)
LAP_Y1 = 76.50
LAP_FLOOR_Z = 14.00
LAP_OPEN_END_Z = 28.00            # Open left/right ends above Z=28mm for 13"-16" laptops

X_PEN_LEFT = 33.00                # Right Pen & Brush Stand spans X in [+33.00 .. +118.00] (85mm wide)
BOOK_FRONT_Y = 12.80              # Book Gallery front wall starts at Y = +12.80 (cavity Y = +16.0..+54.0)
TRAY_FLOOR_Z = 4.60               # Front-left docking deck floor height

# Removable Mac-Charger-Ready Cable Vault (Centered in Front-Left Bay!)
VAULT_W = 145.60                  # X-span = 145.60 mm (141.40 mm clear interior!)
VAULT_D = 91.00                   # Y-span = 91.00 mm (86.80 mm clear interior!)
VAULT_R = 13.50                   # Rounded vault corner radius
TUB_H = 54.00                     # Tub height (51.40 mm clear height — easily clears 28.6mm Apple bricks + cords!)
TUB_FLOOR_Z = 2.60
VAULT_CX = -41.20                 # World X center -> base spans [-114.00 .. +31.60] (1.0mm clear left curb, 1.4mm clear pen wall!)
VAULT_CY = -34.20                 # World Y center -> base spans [-79.70 .. +11.30] (1.5mm clear book wall, flush front!)

# Left-Edge 1.75 mm Filament-Pin Barrel Hinge (Vault-Local Coords; 1:1 axis match with v3.0 tubs!)
LID_RIM_Z = TUB_H + 0.35          # 54.35 mm (0.35 mm axial gap above tub rim)
LID_H = 10.50                     # Flat 3.0mm base deck + 7.5mm sunken EDC valet dish on top!
HINGE_R = 3.00                    # Lid barrel radius (bottom tangent to LID_RIM_Z -> 100% flat on Z=0!)
HINGE_EAR_R = 3.45                # Tub ear barrel radius
HINGE_BORE_R = 1.05               # Ø 2.10 mm teardrop through-bore for 1.75 mm PLA filament pin!
HINGE_LOCAL_X = -VAULT_W / 2.0 - 1.20   # -74.00 mm (exact v3.0 axis!)
HINGE_LOCAL_Z = LID_RIM_Z + HINGE_R     # 57.35 mm (exact v3.0 axis!)
HINGE_KNUCKLE_HY = 16.80                # Lid knuckle spans Y in [-16.80 .. +16.80] (0.25mm/side gap!)
HINGE_EAR_Y0 = 17.05                    # Tub ears span |Y| in [17.05 .. 26.50]
HINGE_EAR_Y1 = 26.50

# Front-Right XY-Plane Horizontal-Flex Snap-Latch Coordinates (clear of +34mm divider track & corner curve!)
LATCH_X = 47.50                   # Center of 13mm rigid barbed catch post (X = 41.0..54.0 mm)
LATCH_POST_HW = 6.50              # 13.0 mm post width

# Modular Interchangeable Slide-In Divider Stations (Vault-Local X)
DIVIDER_SLOTS_X = (-34.00, 0.00, +34.00)
DIVIDER_THICK = WALL_4P           # 1.68 mm


# ==============================================================================
# GEOMETRIC HELPERS
# ==============================================================================
def sample_rounded_rect_xy(cx, cy, w, d, r, n_arc=12):
    r = min(r, 0.48 * min(w, d))
    hx, hy = w / 2.0 - r, d / 2.0 - r
    corners = [
        (cx + hx, cy + hy, 0.0),
        (cx - hx, cy + hy, 0.5 * math.pi),
        (cx - hx, cy - hy, math.pi),
        (cx + hx, cy - hy, 1.5 * math.pi),
    ]
    pts = []
    for ox, oy, a0 in corners:
        for i in range(n_arc + 1):
            ang = a0 + 0.5 * math.pi * i / n_arc
            pts.append((ox + r * math.cos(ang), oy + r * math.sin(ang)))
    return pts


def make_closed_wire_xy(pts, z0=0.0):
    cleaned = []
    for x, y in pts:
        if not cleaned or math.hypot(x - cleaned[-1][0], y - cleaned[-1][1]) > 0.02:
            cleaned.append((x, y))
    if math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) > 0.02:
        cleaned.append(cleaned[0])
    else:
        cleaned[-1] = cleaned[0]
    return Part.makePolygon([App.Vector(x, y, z0) for x, y in cleaned])


def extrude_xy_poly(pts, z0, z1):
    return Part.Face(make_closed_wire_xy(pts, z0)).extrude(App.Vector(0, 0, z1 - z0))


def extrude_yz_poly(pts_yz, x0, x1):
    cleaned = []
    for y, z in pts_yz:
        if not cleaned or math.hypot(y - cleaned[-1][0], z - cleaned[-1][1]) > 0.02:
            cleaned.append((y, z))
    if math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) > 0.02:
        cleaned.append(cleaned[0])
    else:
        cleaned[-1] = cleaned[0]
    w = Part.makePolygon([App.Vector(x0, y, z) for y, z in cleaned])
    return Part.Face(w).extrude(App.Vector(x1 - x0, 0, 0))


def extrude_xz_poly(pts_xz, y0, y1):
    cleaned = []
    for x, z in pts_xz:
        if not cleaned or math.hypot(x - cleaned[-1][0], z - cleaned[-1][1]) > 0.02:
            cleaned.append((x, z))
    if math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) > 0.02:
        cleaned.append(cleaned[0])
    else:
        cleaned[-1] = cleaned[0]
    w = Part.makePolygon([App.Vector(x, y0, z) for x, z in cleaned])
    return Part.Face(w).extrude(App.Vector(0, y1 - y0, 0))


def make_colonnade_arch_xz(xc, half_w, z_top, y0, y1, n_seg=22):
    """Self-supporting catenary arch cutter extruded along Y (max roof overhang <= 40 deg)."""
    pts = [(xc - half_w, -1.0), (xc + half_w, -1.0)]
    for i in range(n_seg + 1):
        ang = math.pi * i / n_seg
        pts.append((xc + half_w * math.cos(ang), z_top * (math.sin(ang) ** 0.85)))
    return extrude_xz_poly(pts, y0, y1)


def make_colonnade_arch_yz(yc, half_w, z_top, x0, x1, n_seg=22):
    pts = [(yc - half_w, -1.0), (yc + half_w, -1.0)]
    for i in range(n_seg + 1):
        ang = math.pi * i / n_seg
        pts.append((yc + half_w * math.cos(ang), z_top * (math.sin(ang) ** 0.85)))
    return extrude_yz_poly(pts, x0, x1)


def build_tambour_reed_belt(cx, cy, w, d, r, z_bot, z_top, reed_amp=1.20, reed_pitch=4.20, filter_fn=None, clip_box=None):
    """Builds a watertight, 45-deg self-supporting convex Mid-Century 'Tambour Reed' decorative belt
    wrapping smoothly around selected faces of a rounded rectangle!
    Uses a 4-section loft (bottom 45-deg ramp -> vertical convex reeds -> top 45-deg bevel) so it
    prints with ZERO supports, zero tangent slivers, and executes fast in OpenCASCADE!
    """
    base_pts = sample_rounded_rect_xy(cx, cy, w, d, r, n_arc=14)
    cum = [0.0]
    n_b = len(base_pts)
    for i in range(n_b):
        p0 = base_pts[i]
        p1 = base_pts[(i + 1) % n_b]
        cum.append(cum[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    total_len = cum[-1]
    n_reeds = max(12, int(round(total_len / reed_pitch)))
    n_samples = n_reeds * 6  # 6 crisp vertices per convex reed arch

    def _sample_at_s(s_val):
        s_val = s_val % total_len
        lo, hi = 0, n_b - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if cum[mid] <= s_val:
                lo = mid
            else:
                hi = mid - 1
        p0 = base_pts[lo]
        p1 = base_pts[(lo + 1) % n_b]
        seg_l = max(1e-6, cum[lo + 1] - cum[lo])
        u = (s_val - cum[lo]) / seg_l
        x = p0[0] + u * (p1[0] - p0[0])
        y = p0[1] + u * (p1[1] - p0[1])
        nx = (p1[1] - p0[1]) / seg_l
        ny = -(p1[0] - p0[0]) / seg_l
        return x, y, nx, ny

    samples = [_sample_at_s(total_len * i / n_samples) for i in range(n_samples)]
    raw_mask = [1.0 if (filter_fn is None or filter_fn(x, y)) else 0.0 for x, y, _, _ in samples]
    mask = []
    for i in range(n_samples):
        acc = sum(raw_mask[(i + k) % n_samples] for k in range(-2, 3)) / 5.0
        mask.append(acc)

    def _ring_pts(scale_amp, inset_root=0.80):
        pts = []
        for i, (x, y, nx, ny) in enumerate(samples):
            phase = (n_reeds * i) / float(n_samples)
            arch = abs(math.sin(math.pi * phase)) ** 0.72
            off = -inset_root + mask[i] * (inset_root + scale_amp * arch)
            pts.append((x + off * nx, y + off * ny))
        return pts

    ramp = max(1.30, reed_amp * 1.15)
    w0 = make_closed_wire_xy(_ring_pts(0.0, inset_root=0.85), z_bot)
    w1 = make_closed_wire_xy(_ring_pts(reed_amp, inset_root=0.85), z_bot + ramp)
    w2 = make_closed_wire_xy(_ring_pts(reed_amp, inset_root=0.85), z_top - ramp)
    w3 = make_closed_wire_xy(_ring_pts(0.0, inset_root=0.85), z_top)

    belt_outer = Part.makeLoft([w0, w1, w2, w3], True, True)
    inner_cut = extrude_xy_poly(
        sample_rounded_rect_xy(cx, cy, w - 3.6, d - 3.6, max(2.0, r - 1.8), n_arc=12),
        z_bot - 1.0,
        z_top + 1.0,
    )
    belt = belt_outer.cut(inner_cut)
    if clip_box is not None:
        belt = belt.common(clip_box)
    return belt


# ==============================================================================
# PART 1: `zephyr_dock_base` (236 x 160 x 108 mm 4-Zone Atelier Desk Chassis)
# ==============================================================================
def build_zephyr_dock_base():
    """Builds Part 1 (`zephyr_dock_base`) on Z=0 with zero supports and bottom subtractive Maker's Mark."""
    outer_pts = sample_rounded_rect_xy(0.0, 0.0, W_TOT, D_TOT, R_OUTER, n_arc=16)
    body = extrude_xy_poly(outer_pts, 0.0, 110.0)

    # 1. Crowned Sweeping Laptop Backrest Crest (`Y in [+54 .. +80]`, peaking gracefully at 108mm -> 95mm shoulders)
    crown_xz = [(-130.0, 130.0), (130.0, 130.0)]
    for i in reversed(range(61)):
        xx = -125.0 + 250.0 * i / 60.0
        zh = 95.0 + 13.0 * (math.cos(0.5 * math.pi * min(1.0, abs(xx) / 118.0)) ** 1.4)
        crown_xz.append((xx, zh))
    body = body.cut(extrude_xz_poly(crown_xz, 53.8, 90.0))

    # 2. Full-Width Sweeping S-Wave Bookcase Profile (`X in [-118 .. +118]`, `Y in [+12.8 .. +54.0]`):
    #    Matches the full 236mm width of the Laptop Stand behind it, with 82.0mm closed left & right bookcase
    #    shoulders dipping gracefully to 56.5mm behind the Cable Vault so book covers showcase cleanly!
    book_xz = [(-130.0, 130.0), (130.0, 130.0)]
    for i in reversed(range(73)):
        xx = -124.0 + 248.0 * i / 72.0
        dip = 25.5 * math.exp(-((xx + 42.5) / 42.0) ** 2)
        book_xz.append((xx, 82.0 - dip))
    body = body.cut(extrude_xz_poly(book_xz, BOOK_FRONT_Y - 0.1, 54.2))

    # 3. Front-Right Twin Pen & Brush Stand Cascade Slope (`X >= X_PEN_LEFT = +33.0`, `Y in [-80.0 .. +12.80]`):
    #    Sweeps gracefully from 78.5mm at the bookcase front wall down to 64.0mm at the front lip!
    pen_yz = [(-88.0, 130.0), (BOOK_FRONT_Y + 0.05, 130.0)]
    for i in reversed(range(41)):
        yy = -84.0 + (BOOK_FRONT_Y + 0.05 - (-84.0)) * i / 40.0
        t = max(0.0, min(1.0, (yy - (-80.0)) / (BOOK_FRONT_Y - (-80.0))))
        zh = 64.0 + 14.5 * (t ** 1.18 - 0.08 * math.sin(2.0 * math.pi * t))
        pen_yz.append((yy, zh))
    body = body.cut(extrude_yz_poly(pen_yz, X_PEN_LEFT - 0.1, 130.0))

    # 4. Front-Left Mac-Charger Vault Docking Bay (`X < +33.0`, `Y < BOOK_FRONT_Y = +12.80`):
    #    Step everything above `Z = 11.20 mm` away, leaving a sturdy 3.0mm left alignment curb (`X = -118..-115`)
    #    and an open-front `Z = TRAY_FLOOR_Z = 4.60 mm` deck!
    bay_air = Part.makeBox(160.0, 100.0, 120.0, App.Vector(-127.0, -87.2, 11.20))
    body = body.cut(bay_air)

    tray_cut = Part.makeBox(
        X_PEN_LEFT - (-115.0),
        BOOK_FRONT_Y - (-90.0),
        20.0,
        App.Vector(-115.0, -90.0, TRAY_FLOOR_Z),
    )
    body = body.cut(tray_cut)
    curb_front_ramp = extrude_yz_poly(
        [(-85.0, TRAY_FLOOR_Z), (-60.0, TRAY_FLOOR_Z), (-52.0, 14.0), (-85.0, 14.0)],
        -122.0,
        -113.0,
    )
    body = body.cut(curb_front_ramp)

    # 5. Carve the 3 Functional Interior Compartments:
    #    A) BACK FRONT-FACING LAPTOP SLOT (`Y in [57.5 .. 76.5]` = 19.0mm wide, `Z >= 14.0mm`, open ends above Z=28mm!)
    lap_cav = extrude_xy_poly(
        sample_rounded_rect_xy(0.0, 67.0, 228.0, LAP_Y1 - LAP_Y0, 5.5, n_arc=10),
        LAP_FLOOR_Z,
        130.0,
    )
    body = body.cut(lap_cav)
    lap_open_ends = Part.makeBox(260.0, LAP_Y1 - LAP_Y0, 120.0, App.Vector(-130.0, LAP_Y0, LAP_OPEN_END_Z))
    body = body.cut(lap_open_ends)

    #    B) FULL-WIDTH BOOKCASE GALLERY (`X in [-114.6 .. +114.6]` = 229.2mm wide — matches laptop stand width!,
    #       `Y in [16.0 .. 54.0]` = 38.0mm deep, closed bookcase end walls on both left & right!)
    book_cav = extrude_xy_poly(
        sample_rounded_rect_xy(0.0, 35.0, 229.2, 38.0, 8.5, n_arc=10),
        9.0,
        130.0,
    )
    body = body.cut(book_cav)

    #    C) FRONT-RIGHT TWIN PEN & BRUSH HOLDERS (`X in [+36.2 .. +114.6]`, `Y in [-76.6 .. +12.8]`, `Z >= 9.0mm`):
    #       Two deep side-by-side cups (`38.1 x 89.4 mm` clear each — comfortably holds 10-14 pens & brushes!)
    for cx, cy, cw, cd in [
        (55.25, -31.90, 38.10, 89.40),
        (95.55, -31.90, 38.10, 89.40),
    ]:
        cup = extrude_xy_poly(sample_rounded_rect_xy(cx, cy, cw, cd, 10.0, n_arc=10), 9.0, 130.0)
        body = body.cut(cup)

    # 5. PERSONALITY FEATURE 1 — Floating Mid-Century Colonnade Arch Feet (self-supporting, 0 supports!)
    body = body.cut(make_colonnade_arch_xz(xc=75.40, half_w=23.0, z_top=6.5, y0=-85.0, y1=-68.0))
    body = body.cut(make_colonnade_arch_xz(xc=-41.20, half_w=44.0, z_top=2.2, y0=-85.0, y1=-70.0))
    body = body.cut(make_colonnade_arch_yz(yc=-38.0, half_w=22.0, z_top=6.5, x0=104.0, x1=125.0))
    body = body.cut(make_colonnade_arch_yz(yc=+24.0, half_w=22.0, z_top=6.5, x0=104.0, x1=125.0))

    # 6. PERSONALITY FEATURE 2 — Convex Mid-Century Tambour Reeding Belt wrapping ONLY the Right Pen Stand flank!
    #    Clipped strictly to X in [38.0 .. 125.0], Y in [-85.0 .. 52.0] so it embeds cleanly into solid Pen Stand walls!
    pen_clip = Part.makeBox(88.0, 138.0, 60.0, App.Vector(38.0, -86.0, 10.0))
    pen_reeds = build_tambour_reed_belt(
        0.0, 0.0, W_TOT, D_TOT, R_OUTER,
        z_bot=12.0, z_top=56.0,
        reed_amp=1.20, reed_pitch=4.50,
        filter_fn=lambda x, y: (x > 41.0 and y < 50.0),
        clip_box=pen_clip,
    )
    body = body.fuse(pen_reeds).removeSplitter()
    assert len(body.Solids) >= 1 and body.Volume > 100000.0, f"Dock base invalid after tambour fuse: vol={body.Volume}"

    # 7. MANDATORY MAKER'S MARK (Secondary Subtractive Deboss on wide flat Z=0 underside under Pen Stand!)
    body = apply_maker_mark(
        body,
        mode="subtractive",
        face="bottom",
        width_mm=26.0,
        depth_mm=0.40,
        origin=(75.40, -10.0, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
    )
    return body.removeSplitter()


# ==============================================================================
# PART 2: `multi_cable_tub` (Mac-Charger-Ready 145.6 x 91.0 x 54.0 mm Tambour Vault)
# ==============================================================================
def make_teardrop_bore_y(cx, cz, r, y0, y1, n_arc=24):
    """Builds a self-supporting 45-deg teardrop-topped horizontal bore extruded along Y (0 roof sag!)."""
    pts_xz = []
    # Lower 270-deg circular arc from +45 deg clockwise around bottom to +135 deg
    # Parametrize angle from -135 deg (-3*pi/4) counter-clockwise to +45 deg (+pi/4)? Wait:
    # From +45 deg (pi/4) -> +135 deg (3*pi/4) is the top 90-deg quadrant where roof sags!
    # So keep angles from +135 deg (3*pi/4) CCW through 180, 270, 360 to +405 deg (9*pi/4)!
    for i in range(n_arc + 1):
        ang = math.radians(135.0 + 270.0 * i / n_arc)
        pts_xz.append((cx + r * math.cos(ang), cz + r * math.sin(ang)))
    # 45-deg tangent crown apex directly above cx at z = cz + r * sqrt(2)
    pts_xz.append((cx, cz + r * math.sqrt(2.0)))
    return extrude_xz_poly(pts_xz, y0, y1)


def build_snap_catch_post_local(z_base=TUB_H, retrofit=False):
    """Builds the rigid 45-deg barbed Snap-Catch Post at `X = LATCH_X`, `Y = -VAULT_D/2 + WALL_5P`.
    When `retrofit=True`, adds an 18 x 12 x 1.68 mm glue-on backing plate with rim-alignment steps
    so it superglues cleanly inside an already-printed Iteration 3.0 tub!
    """
    y_out = -VAULT_D / 2.0 + WALL_5P   # -43.40 mm (inner face of front tub wall)
    y_back = y_out + 2.20              # -41.20 mm
    y_barb = y_out - 0.90              # -44.30 mm (0.90 mm outward 45-deg barb!)

    z_bot = (z_base - 12.0) if retrofit else (z_base - 4.0)
    pts_yz = [
        (y_out, z_bot),
        (y_back, z_bot),
        (y_back, z_base + 6.80),
        (y_out + 0.35, z_base + 6.80),
        (y_out + 0.35, z_base + 6.40),
        (y_barb, z_base + 5.15),       # 45-deg top lead-in ramp!
        (y_barb, z_base + 4.35),       # Flat barb land
        (y_out, z_base + 3.45),        # Crisp 45-deg LOWER LOCKING UNDERCUT!
    ]
    post = extrude_yz_poly(pts_yz, LATCH_X - LATCH_POST_HW, LATCH_X + LATCH_POST_HW)
    if not retrofit:
        # Blend root cleanly into front tub wall (`Y = -45.2 .. -43.4`, `Z = 50.0 .. 54.0`)
        root_tie = Part.makeBox(
            2.0 * LATCH_POST_HW, 1.80, 4.00,
            App.Vector(LATCH_X - LATCH_POST_HW, y_out - 1.50, z_base - 4.0),
        )
        post = post.fuse(root_tie)
    else:
        # Wide 18 x 12 x 1.68 mm backing flange flush with `y_out` (superglues to inner front tub wall!)
        flange = Part.makeBox(
            18.0, 1.68, 12.0,
            App.Vector(LATCH_X - 9.0, y_out, z_base - 12.0),
        )
        post = post.fuse(flange)
        # Re-orient flat on Z=0 for effortless 2-minute zero-support printing (lie on +Y back face or side!)
        # Lying on side (X-normal flat on Z=0): rotate -90 deg around Y -> maps (x, y, z) -> (-z, y, x)!
        # Even better: rotating -90 around Y lays the ENTIRE 2D (Y, Z) barb profile flat in XY on Z=0 (100% sharp XY barb)!
        post.rotate(App.Vector(LATCH_X, y_out, z_base), App.Vector(0, 1, 0), -90.0)
        bb = post.BoundBox
        post.translate(App.Vector(-0.5 * (bb.XMin + bb.XMax), -0.5 * (bb.YMin + bb.YMax), -bb.ZMin))
    return post.removeSplitter()


def build_multi_cable_tub():
    """Builds Part 2 (`multi_cable_tub`) in vault-local coordinates on Z = 0..TUB_H with
    1.75 mm Filament-Pin Barrel Hinge ears, front-right barbed Snap-Catch Post, 2 rim locator lugs,
    lower tambour reeding, and front `cartouche` Maker's Mark!
    """
    outer_pts = sample_rounded_rect_xy(0.0, 0.0, VAULT_W, VAULT_D, VAULT_R, n_arc=16)
    inner_pts = sample_rounded_rect_xy(0.0, 0.0, VAULT_W - 2 * WALL_5P, VAULT_D - 2 * WALL_5P, VAULT_R - WALL_5P, n_arc=16)

    tub = extrude_xy_poly(outer_pts, 0.0, TUB_H).cut(
        extrude_xy_poly(inner_pts, TUB_FLOOR_Z, TUB_H + 5.0)
    )

    # 1. Convex Mid-Century Tambour Reeding Belt along Lower Front (`Z = 7.0 .. 31.5 mm`)
    vault_reeds = build_tambour_reed_belt(
        0.0, 0.0, VAULT_W, VAULT_D, VAULT_R,
        z_bot=7.0, z_top=31.5,
        reed_amp=1.15, reed_pitch=4.00,
        filter_fn=lambda x, y: (y < -28.0 and x < (VAULT_W / 2.0 - 8.0) and x > (-VAULT_W / 2.0 + 8.0)),
    )
    tub = tub.fuse(vault_reeds)

    # 2. Rear-Right Discreet Cord Pass-Through U-Notch (`6.5 mm` wide at `X = +48 mm`, `Y = +45.5 mm`)
    u_box = Part.makeBox(6.50, 12.0, 15.0, App.Vector(48.0 - 3.25, VAULT_D / 2.0 - 6.0, 42.5))
    u_cyl = Part.makeCylinder(3.25, 12.0, App.Vector(48.0, VAULT_D / 2.0 - 6.0, 42.5), App.Vector(0, 1, 0))
    tub = tub.cut(u_box.fuse(u_cyl))

    # 3. 3 Pairs of Vertical Slide-In Divider Guide Tracks at `X = -34.0, 0.0, +34.0 mm`
    y_in = VAULT_D / 2.0 - WALL_5P  # 43.40 mm
    rib_depth_y = 1.90
    rib_w_x = 1.35
    rib_half_gap = (DIVIDER_THICK + 2.0 * FIT_CLEARANCE) / 2.0
    for slot_x in DIVIDER_SLOTS_X:
        for sy in (-1.0, +1.0):
            for side_x in (-1.0, +1.0):
                xc_rib = slot_x + side_x * (rib_half_gap + rib_w_x / 2.0)
                y0 = (-y_in - 0.30) if sy < 0 else (y_in - rib_depth_y)
                rib = Part.makeBox(
                    rib_w_x,
                    rib_depth_y + 0.30,
                    47.50,
                    App.Vector(xc_rib - rib_w_x / 2.0, y0, TUB_FLOOR_Z),
                )
                tub = tub.fuse(rib)

    # 4. Left-Edge (`-X`) 1.75 mm Filament-Pin Barrel Hinge Ears (`|Y| in [17.05 .. 26.50]`)
    x_wall_left = -VAULT_W / 2.0  # -72.80 mm
    inner_mouth_keepout = extrude_xy_poly(inner_pts, TUB_FLOOR_Z, TUB_H + 18.0)
    for sy_sign in (-1.0, +1.0):
        y_a = HINGE_EAR_Y0 if sy_sign > 0 else -HINGE_EAR_Y1
        y_b = HINGE_EAR_Y1 if sy_sign > 0 else -HINGE_EAR_Y0
        ear_xz = [
            (x_wall_left + 1.2, 44.50),
            (x_wall_left, 44.50),
            (HINGE_LOCAL_X - HINGE_EAR_R, HINGE_LOCAL_Z - 1.2),
            (HINGE_LOCAL_X - HINGE_EAR_R, HINGE_LOCAL_Z),
            (HINGE_LOCAL_X, HINGE_LOCAL_Z + HINGE_EAR_R),
            (x_wall_left + 1.2, TUB_H),
        ]
        ear_bracket = extrude_xz_poly(ear_xz, y_a, y_b)
        ear_cyl = Part.makeCylinder(
            HINGE_EAR_R,
            y_b - y_a,
            App.Vector(HINGE_LOCAL_X, y_a, HINGE_LOCAL_Z),
            App.Vector(0, 1, 0),
        )
        ear = ear_bracket.fuse(ear_cyl).cut(inner_mouth_keepout)
        # Continuous Ø 2.10 mm teardrop-topped through-bore for 1.75 mm PLA filament pin!
        bore = make_teardrop_bore_y(HINGE_LOCAL_X, HINGE_LOCAL_Z, HINGE_BORE_R, y_a - 1.0, y_b + 1.0)
        ear = ear.cut(bore)
        tub = tub.fuse(ear)

    # 5. Rigid Front-Right 45-deg Barbed Snap-Catch Post (`X = LATCH_X = +47.5 mm`)
    tub = tub.fuse(build_snap_catch_post_local(z_base=TUB_H, retrofit=False))

    # 6. Two Subtle 2.3 mm Tapered Anti-Wiggle Locator Lugs on Right (`X=+71.75`) & Front-Left (`X=-48.5`) Rim
    for lx, ly, lw, ld in [
        (VAULT_W / 2.0 - WALL_5P / 2.0, 0.0, 1.60, 15.0),
        (-48.50, -VAULT_D / 2.0 + WALL_5P / 2.0, 14.0, 1.60),
    ]:
        w0 = make_closed_wire_xy(sample_rounded_rect_xy(lx, ly, lw, ld, 0.60, n_arc=6), TUB_H - 0.8)
        w1 = make_closed_wire_xy(sample_rounded_rect_xy(lx, ly, lw, ld, 0.60, n_arc=6), TUB_H + 1.5)
        w2 = make_closed_wire_xy(sample_rounded_rect_xy(lx, ly, lw - 0.60, ld - 1.0, 0.35, n_arc=6), TUB_H + 2.3)
        tub = tub.fuse(Part.makeLoft([w0, w1, w2], True, True))

    # 7. MANDATORY MAKER'S MARK (Primary Flush Raised `cartouche` Medallion on Front Upper Frieze!)
    tub = apply_maker_mark(
        tub.removeSplitter(),
        mode="cartouche",
        face="front",
        width_mm=24.0,
        depth_mm=0.60,
        origin=(0.0, -VAULT_D / 2.0, 42.5),
        normal=(0.0, -1.0, 0.0),
        up_dir=(0.0, 0.0, 1.0),
    )
    return tub.removeSplitter()


# ==============================================================================
# PART 3: `multi_cable_lid` (Valet-Dish Lid + Filament-Pin Barrel + XY-Flex Snap-Latch)
# ==============================================================================
def build_multi_cable_lid_assembled_local():
    """Builds `multi_cable_lid` in closed vault-local coordinates (`z >= LID_RIM_Z = 54.35 mm`).
    100% flat underside on `Z = LID_RIM_Z` -> prints FLAT on Z=0 with ZERO supports!
    """
    outer_pts = sample_rounded_rect_xy(0.0, 0.0, VAULT_W, VAULT_D, VAULT_R, n_arc=16)
    lid_slab = extrude_xy_poly(outer_pts, LID_RIM_Z, LID_RIM_Z + LID_H)

    # Sculpted Sunken EDC Valet Dish on Top (pulled back cleanly from front-right snap-latch flex slot!)
    dish_bot = make_closed_wire_xy(
        sample_rounded_rect_xy(0.0, 3.0, VAULT_W - 18.0, VAULT_D - 24.0, max(4.0, VAULT_R - 7.0), n_arc=14),
        LID_RIM_Z + 3.20,
    )
    dish_top = make_closed_wire_xy(
        sample_rounded_rect_xy(0.0, 3.0, VAULT_W - 10.0, VAULT_D - 16.0, max(5.0, VAULT_R - 4.0), n_arc=14),
        LID_RIM_Z + LID_H + 1.50,
    )
    lid = lid_slab.cut(Part.makeLoft([dish_bot, dish_top], True, False))

    # Notch clearance pockets on -X edge around the two tub hinge ears (`|Y| in [16.85 .. 27.10]`)
    x_wall_left = -VAULT_W / 2.0
    for sy_sign in (-1.0, +1.0):
        y0 = 16.85 if sy_sign > 0 else -27.10
        ear_clear = Part.makeBox(8.50, 27.10 - 16.85, 14.0, App.Vector(x_wall_left - 5.0, y0, LID_RIM_Z - 1.0))
        lid = lid.cut(ear_clear)

    # Fuse Central 1.75 mm Filament-Pin Hinge Knuckle (`Y in [-16.80 .. +16.80]`) + Bridge Web + Ø 2.10 mm Bore!
    knuckle = Part.makeCylinder(
        HINGE_R,
        2.0 * HINGE_KNUCKLE_HY,
        App.Vector(HINGE_LOCAL_X, -HINGE_KNUCKLE_HY, HINGE_LOCAL_Z),
        App.Vector(0, 1, 0),
    )
    bridge = Part.makeBox(
        4.60,
        2.0 * HINGE_KNUCKLE_HY,
        2.0 * HINGE_R - 0.6,
        App.Vector(HINGE_LOCAL_X, -HINGE_KNUCKLE_HY, LID_RIM_Z),
    )
    kn_bore = make_teardrop_bore_y(HINGE_LOCAL_X, HINGE_LOCAL_Z, HINGE_BORE_R, -HINGE_KNUCKLE_HY - 1.0, HINGE_KNUCKLE_HY + 1.0)
    lid = lid.fuse(knuckle).fuse(bridge).cut(kn_bore)

    # ==========================================================================
    # FRONT-RIGHT XY-PLANE HORIZONTAL-FLEXING SNAP-LATCH CLASP (X = LATCH_X = +47.5 mm)
    # ==========================================================================
    # 1. Local outer reinforcement band (+0.80 mm forward to Y = -46.30) + ergonomic Thumb-Release Pull Tab
    #    so the flexing spring beam keeps a full 1.75 mm (4-perimeter) wall even behind the barb nest!
    y_front = -VAULT_D / 2.0  # -45.50 mm
    beam_rib_pts = [
        (LATCH_X - 13.5, y_front + 1.0),
        (LATCH_X - 11.5, y_front - 0.85),
        (LATCH_X + 11.5, y_front - 0.85),
        (LATCH_X + 13.5, y_front + 1.0),
    ]
    lid = lid.fuse(extrude_xy_poly(beam_rib_pts, LID_RIM_Z, LID_RIM_Z + LID_H))

    tab_pts = [
        (LATCH_X - 10.5, y_front + 0.5),
        (LATCH_X - 8.2,  y_front - 3.4),
        (LATCH_X + 8.2,  y_front - 3.4),
        (LATCH_X + 10.5, y_front + 0.5),
    ]
    lid = lid.fuse(extrude_xy_poly(tab_pts, LID_RIM_Z, LID_RIM_Z + 4.20))

    # 2. Through-slot flex relief pocket behind the horizontal spring beam (`X = 34.5 .. 60.5`, `Y = -43.65 .. -40.80`)
    #    leaves `0.25 mm` clearance to tub post front (`-43.40`) and `0.40 mm` clearance to post back (`-41.20`)!
    flex_slot = extrude_xy_poly(
        sample_rounded_rect_xy(LATCH_X, 0.5 * (-43.65 + -40.80), 26.0, abs(-43.65 - -40.80), 0.90, n_arc=6),
        LID_RIM_Z - 1.0,
        LID_RIM_Z + LID_H + 3.0,
    )
    lid = lid.cut(flex_slot)

    # 3. 45-deg self-supporting Barb-Nest Recess in the spring beam (`X = LATCH_X +/- 6.90 mm`):
    #    - Catch ledge below barb (`Z = 54.35 .. 57.15 mm`) sits at `Y = -43.65 mm` -> locks 0.65 mm UNDER the
    #      tub post's `-44.30 mm` barb!
    #    - Barb nest (`Z = 58.05 .. 59.45 mm`) steps forward to `Y = -44.55 mm` (`0.25 mm` clear of barb tip `-44.30`!)
    #      with a 45-deg self-supporting top roof (`Z = 59.45 -> 60.45 mm`)!
    barb_nest_yz = [
        (-43.65, LID_RIM_Z - 1.0),
        (-40.80, LID_RIM_Z - 1.0),
        (-40.80, LID_RIM_Z + 7.40),
        (-43.55, LID_RIM_Z + 7.40),
        (-44.55, LID_RIM_Z + 5.10),   # 45-deg self-supporting ceiling (Z = 59.45 mm)!
        (-44.55, LID_RIM_Z + 3.70),   # Barb nest (Z = 58.05 .. 59.45 mm; tub barb sits at 58.35..59.15)!
        (-43.65, LID_RIM_Z + 2.80),   # 45-deg LOCKING LEDGE (Z = 57.15 mm -> locks under barb's 57.45mm ramp!)
    ]
    barb_nest = extrude_yz_poly(barb_nest_yz, LATCH_X - (LATCH_POST_HW + 0.40), LATCH_X + (LATCH_POST_HW + 0.40))
    lid = lid.cut(barb_nest)

    # 4. Matching Underside Anti-Wiggle Locator Pockets (`2.9 mm` deep, 45-deg chamfered ceiling -> 0 supports!)
    for lx, ly, lw, ld in [
        (VAULT_W / 2.0 - WALL_5P / 2.0, 0.0, 2.30, 15.8),
        (-48.50, -VAULT_D / 2.0 + WALL_5P / 2.0, 14.8, 2.30),
    ]:
        p0 = make_closed_wire_xy(sample_rounded_rect_xy(lx, ly, lw, ld, 0.70, n_arc=6), LID_RIM_Z - 0.5)
        p1 = make_closed_wire_xy(sample_rounded_rect_xy(lx, ly, lw, ld, 0.70, n_arc=6), LID_RIM_Z + 2.1)
        p2 = make_closed_wire_xy(sample_rounded_rect_xy(lx, ly, 0.80, ld - 1.5, 0.30, n_arc=6), LID_RIM_Z + 2.9)
        lid = lid.cut(Part.makeLoft([p0, p1, p2], True, True))

    return lid.removeSplitter()


def build_multi_cable_lid_flat():
    lid = build_multi_cable_lid_assembled_local()
    lid.translate(App.Vector(0.0, 0.0, -LID_RIM_Z))
    return lid


# ==============================================================================
# PART 4: `cable_dividers` (3 Identical Interchangeable Slide-In Wave Cards)
# ==============================================================================
def build_single_divider_upright_local():
    """Builds ONE 1.68mm scalloped wave divider upright in vault-local coords (`X in [-0.84..+0.84]`, spanning Y)."""
    half_d = (VAULT_D / 2.0 - WALL_5P) - FIT_CLEARANCE  # 43.40 - 0.24 = 43.16 mm (86.32mm span!)
    z_bot = TUB_FLOOR_Z + 0.30                          # 2.90 mm

    pts_yz = [
        (-half_d + 1.5, z_bot),
        (+half_d - 1.5, z_bot),
        (+half_d, z_bot + 1.5),
    ]
    ny = 36
    for iy in reversed(range(ny)):
        fy = iy / (ny - 1)
        yy = -half_d + fy * (2.0 * half_d)
        # Twin ergonomic finger scallops + raised central pinch crest (peaks at 51.0mm, cleanly below LID_RIM_Z=54.35!)
        pinch = 7.2 * math.exp(-((yy / 8.5) ** 2))
        scallop = -9.5 * math.sin(math.pi * fy) + pinch
        pts_yz.append((yy, 46.5 + scallop))
    pts_yz.append((-half_d, z_bot + 1.5))

    return extrude_yz_poly(pts_yz, -DIVIDER_THICK / 2.0, +DIVIDER_THICK / 2.0).removeSplitter()


def build_dividers_flat_plate():
    """Returns 3 identical `cable_dividers` laid flat on `Z = 0..1.68 mm`."""
    cards = []
    for y_off in (-56.0, 0.0, +56.0):
        c = build_single_divider_upright_local()
        # Rotate +90 deg around Y: maps (x in [-0.84..+0.84], y, z) -> (z, y, -x) -> shift Z so Z in [0..1.68]!
        c.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
        # Rotate +90 around Z so long axis runs along X and 3 cards stack cleanly along Y!
        c.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 90.0)
        bb = c.BoundBox
        c.translate(App.Vector(-0.5 * (bb.XMin + bb.XMax), y_off - 0.5 * (bb.YMin + bb.YMax), -bb.ZMin))
        cards.append(c)
    return cards


# ==============================================================================
# EXPORT & STUDIO RENDERER
# ==============================================================================
def save_shape_files(shape_or_list, name, fcstd_path, stl_path):
    solids_list = shape_or_list if isinstance(shape_or_list, list) else list(shape_or_list.Solids)
    doc = App.newDocument(name)
    for idx, sol in enumerate(solids_list):
        feat = doc.addObject("Part::Feature", f"{name}_{idx+1}")
        feat.Shape = sol
    doc.recompute()
    doc.saveAs(fcstd_path)

    asm_mesh = Mesh.Mesh()
    for sol in solids_list:
        m = MeshPart.meshFromShape(Shape=sol, LinearDeflection=0.03, AngularDeflection=0.18, Relative=False)
        asm_mesh.addMesh(m)
    asm_mesh.write(stl_path)
    bb = asm_mesh.BoundBox
    vol = sum(s.Volume for s in solids_list)
    print(f"[Exported] {os.path.basename(stl_path)} | BBox: {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm | Vol: {vol/1000.0:.2f} cm^3")
    return asm_mesh


def render_studio_preview(out_dir, dock_base, tub_world, lid_world, divs_world):
    """Renders `previews/studio_render.png` directly from the verified FreeCAD B-Rep solids."""
    with tempfile.TemporaryDirectory() as tmpd:
        paths = {}
        for key, sh_list in [
            ("dock", [dock_base]),
            ("pod", [tub_world, lid_world]),
            ("divs", divs_world),
        ]:
            p = os.path.join(tmpd, f"{key}.stl")
            mm = Mesh.Mesh()
            for sh in sh_list:
                for sol in sh.Solids:
                    mm.addMesh(MeshPart.meshFromShape(Shape=sol, LinearDeflection=0.025, AngularDeflection=0.15, Relative=False))
            mm.write(p)
            paths[key] = p

        out_png = os.path.join(out_dir, "previews", "studio_render.png")
        b_script = f"""
import bpy, math

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 72
scene.cycles.use_denoising = False
scene.render.resolution_x = 1360
scene.render.resolution_y = 940
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.74, 0.73, 0.70, 1.0)
bg.inputs["Strength"].default_value = 0.44

def make_mat(name, rgba, rough=0.38):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    return m

mats = {{
    "dock": make_mat("WarmTravertinePLA", (0.85, 0.80, 0.72, 1.0), 0.40),
    "pod": make_mat("TerracottaPLA", (0.68, 0.24, 0.15, 1.0), 0.36),
    "divs": make_mat("IvoryPLA", (0.86, 0.81, 0.73, 1.0), 0.40),
}}

for k, stl_p in {repr(paths)}.items():
    bpy.ops.wm.stl_import(filepath=stl_p)
    obj = bpy.context.selected_objects[0]
    obj.data.materials.append(mats[k])
    bpy.context.view_layer.objects.active = obj
    if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32.0))

mat_bg = make_mat("Floor", (0.61, 0.59, 0.56, 1.0), 0.85)
bpy.ops.mesh.primitive_plane_add(size=12000, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(mat_bg)

def add_sun(name, rot_deg, energy, angle_deg):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.collection.objects.link(lo)

add_sun("KeySun", (50, 14, -34), 1.50, 10.5)
add_sun("FillSun", (62, -16, 48), 0.50, 28.0)
add_sun("RimSun", (-40, 22, 146), 0.80, 15.0)

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 48
cam = bpy.data.objects.new("Cam", cam_d)
cam.location = (115.0, -455.0, 225.0)
bpy.context.collection.objects.link(cam)
scene.camera = cam

aim = bpy.data.objects.new("Aim", None)
aim.location = (0.0, -4.0, 46.0)
bpy.context.collection.objects.link(aim)
tr = cam.constraints.new(type='TRACK_TO')
tr.target = aim
tr.track_axis = 'TRACK_NEGATIVE_Z'
tr.up_axis = 'UP_Y'

scene.render.filepath = {repr(out_png)}
bpy.ops.render.render(write_still=True)
"""
        res = subprocess.run(["blender", "-b", "--python-expr", b_script], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            print(f"[Warning] Studio render stderr: {res.stderr[-400:]}")
        else:
            print(f"[Rendered] {out_png}")


def main():
    parser = argparse.ArgumentParser(description="Build & Verify Atelier Tambour & Arch 4-Zone Desk Organizer")
    parser.add_argument("--render-previews", action="store_true", help="Render 4-view orthographic diagnostics & Cycles studio preview")
    args = parser.parse_args()

    out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(out_dir, "previews"), exist_ok=True)

    print("1. Building Part 1: zephyr_dock_base (with bottom subtractive Maker's Mark)...")
    dock_base = build_zephyr_dock_base()
    assert dock_base.isValid() and len(dock_base.Solids) >= 1 and dock_base.Volume > 100000.0, f"zephyr_dock_base invalid! Vol={dock_base.Volume}"

    print("2. Building Part 2: multi_cable_tub (with front cartouche Maker's Mark)...")
    tub_local = build_multi_cable_tub()
    assert tub_local.isValid() and len(tub_local.Solids) >= 1 and tub_local.Volume > 50000.0, f"multi_cable_tub invalid! Vol={tub_local.Volume}"

    print("3. Building Part 3: multi_cable_lid (flat on Z=0 + assembled pose)...")
    lid_local_asm = build_multi_cable_lid_assembled_local()
    lid_flat = build_multi_cable_lid_flat()
    assert lid_flat.isValid() and len(lid_flat.Solids) >= 1 and lid_flat.Volume > 20000.0, f"multi_cable_lid invalid! Vol={lid_flat.Volume}"

    print("4. Building Part 4: cable_dividers x3 (flat plate on Z=0 + upright poses)...")
    div_upright_local = build_single_divider_upright_local()
    divs_flat_plate = build_dividers_flat_plate()
    assert div_upright_local.isValid(), "cable_divider B-Rep invalid!"

    # Position assembled components in World Coordinates (Vault sits cleanly on Z = TRAY_FLOOR_Z = 4.60 mm!)
    vault_offset = App.Vector(VAULT_CX, VAULT_CY, TRAY_FLOOR_Z)
    tub_world = tub_local.copy()
    tub_world.translate(vault_offset)

    lid_world = lid_local_asm.copy()
    lid_world.translate(vault_offset)

    divs_world = []
    for sx in DIVIDER_SLOTS_X:
        dv = div_upright_local.copy()
        dv.translate(vault_offset + App.Vector(sx, 0.0, 0.0))
        divs_world.append(dv)

    # ==========================================================================
    # MANDATORY POST-MARK STATIC & KINEMATIC OPENCASCADE BOOLEAN COLLISION CHECKS
    # ==========================================================================
    print("\n5A. Static Seated Assembly Pairwise Boolean Collision Check (15 pairs)...")
    parts_named = [
        ("zephyr_dock_base", dock_base),
        ("multi_cable_tub", tub_world),
        ("multi_cable_lid", lid_world),
        ("divider_left", divs_world[0]),
        ("divider_center", divs_world[1]),
        ("divider_right", divs_world[2]),
    ]
    for i in range(len(parts_named)):
        for j in range(i + 1, len(parts_named)):
            n1, s1 = parts_named[i]
            n2, s2 = parts_named[j]
            vol = s1.common(s2).Volume
            print(f"   Collision({n1} vs {n2}) = {vol:.6f} mm^3")
            assert vol == 0.0, f"Seated collision between {n1} and {n2}: {vol:.6f} mm^3!"

    print("\n5B. Kinematic Sweep 1 — Left Book-Cover Lid Hinge Rotation (0 deg locked + 5..105 deg free swing)...")
    hinge_origin_world = vault_offset + App.Vector(HINGE_LOCAL_X, 0.0, HINGE_LOCAL_Z)
    for ang_deg in (0, 5, 10, 15, 30, 45, 60, 75, 90, 105):
        lid_rot = lid_world.copy()
        lid_rot.rotate(hinge_origin_world, App.Vector(0, 1, 0), -float(ang_deg))
        v_tub = lid_rot.common(tub_world).Volume
        v_dock = lid_rot.common(dock_base).Volume
        v_divs = sum(lid_rot.common(dv).Volume for dv in divs_world)
        print(f"   Lid Angle {ang_deg:3d} deg | vs tub={v_tub:.6f}, vs dock={v_dock:.6f}, vs dividers={v_divs:.6f} mm^3")
        assert v_tub == 0.0 and v_dock == 0.0 and v_divs == 0.0, f"Hinge collision at {ang_deg} deg!"
    # Verify positive mechanical snap-barb retention right at 1.2 deg (~2.5mm lift at X=+47.5mm, R=121.5mm!)
    lid_snap_test = lid_world.copy()
    lid_snap_test.rotate(hinge_origin_world, App.Vector(0, 1, 0), -1.2)
    v_snap = lid_snap_test.common(tub_world).Volume
    print(f"   Snap-Barb Positive Retention Check @ 1.2 deg = {v_snap:.3f} mm^3 (>5 mm^3 confirms solid snap lock!)")
    assert v_snap > 5.0, f"Snap-barb engagement too weak: {v_snap:.4f} mm^3!"

    print("\n5C. Kinematic Sweep 2 — Removable Vault Front-Slide (-Y) & Vertical-Lift (+Z) Removal...")
    for y_slide in (0.0, -15.0, -30.0, -50.0, -80.0):
        t_s = tub_world.copy(); t_s.translate(App.Vector(0.0, y_slide, 0.0))
        l_s = lid_world.copy(); l_s.translate(App.Vector(0.0, y_slide, 0.0))
        v1, v2 = t_s.common(dock_base).Volume, l_s.common(dock_base).Volume
        print(f"   Vault Forward Slide {y_slide:5.1f} mm | tub_vs_dock={v1:.6f}, lid_vs_dock={v2:.6f} mm^3")
        assert v1 == 0.0 and v2 == 0.0, f"Forward slide collision at {y_slide} mm!"

    for z_lift in (5.0, 15.0, 30.0):
        t_l = tub_world.copy(); t_l.translate(App.Vector(0.0, 0.0, z_lift))
        l_l = lid_world.copy(); l_l.translate(App.Vector(0.0, 0.0, z_lift))
        v1, v2 = t_l.common(dock_base).Volume, l_l.common(dock_base).Volume
        print(f"   Vault Vertical Lift +{z_lift:4.1f} mm | tub_vs_dock={v1:.6f}, lid_vs_dock={v2:.6f} mm^3")
        assert v1 == 0.0 and v2 == 0.0, f"Vertical lift collision at +{z_lift} mm!"

    print("\n5D. Kinematic Sweep 3 — Modular Divider Vertical Extraction across all 3 Tracks...")
    for z_slide in (0.0, 15.0, 30.0, 45.0):
        for idx, dv in enumerate(divs_world):
            dv_s = dv.copy(); dv_s.translate(App.Vector(0.0, 0.0, z_slide))
            v_div = dv_s.common(tub_world).Volume
            assert v_div == 0.0, f"Divider #{idx+1} slide collision at +{z_slide} mm: {v_div:.6f} mm^3!"
        print(f"   Dividers Z-Slide +{z_slide:4.1f} mm | vs tub = 0.000000 mm^3 across all 3 stations")

    print("\nALL POST-MARK STATIC & KINEMATIC COLLISION CHECKS PASSED (0.000000 mm^3)!\n")

    # ==========================================================================
    # EXPORT DELIVERABLES (NO .step FILES PER GEMINI.md)
    # ==========================================================================
    save_shape_files(
        dock_base, "AtelierDockBase",
        os.path.join(out_dir, "zephyr_dock_base.FCStd"),
        os.path.join(out_dir, "zephyr_dock_base.stl"),
    )
    save_shape_files(
        tub_local, "MacCableVaultTub",
        os.path.join(out_dir, "multi_cable_tub.FCStd"),
        os.path.join(out_dir, "multi_cable_tub.stl"),
    )
    save_shape_files(
        lid_flat, "MacCableVaultLid",
        os.path.join(out_dir, "multi_cable_lid.FCStd"),
        os.path.join(out_dir, "multi_cable_lid.stl"),
    )
    save_shape_files(
        divs_flat_plate, "CableDividers",
        os.path.join(out_dir, "cable_dividers.FCStd"),
        os.path.join(out_dir, "cable_dividers.stl"),
    )
    retrofit_post = build_snap_catch_post_local(z_base=TUB_H, retrofit=True)
    assert retrofit_post.isValid() and len(retrofit_post.Solids) >= 1
    save_shape_files(
        retrofit_post, "RetrofitCatchPost",
        os.path.join(out_dir, "retrofit_catch_post.FCStd"),
        os.path.join(out_dir, "retrofit_catch_post.stl"),
    )

    doc = App.newDocument("AtelierDeskDockAssembly")
    for pname, pshape in parts_named:
        ft = doc.addObject("Part::Feature", pname)
        ft.Shape = pshape
    doc.recompute()
    doc.saveAs(os.path.join(out_dir, "model.FCStd"))

    asm_mesh = Mesh.Mesh()
    for _, pshape in parts_named:
        for sol in pshape.Solids:
            asm_mesh.addMesh(MeshPart.meshFromShape(Shape=sol, LinearDeflection=0.03, AngularDeflection=0.18, Relative=False))
    asm_mesh.write(os.path.join(out_dir, "model.stl"))
    bb = asm_mesh.BoundBox
    tot_cm3 = sum(s.Volume for _, p in parts_named for s in p.Solids) / 1000.0
    print(f"[Exported] model.FCStd & model.stl | Assembled BBox: {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm | Total Solid Vol: {tot_cm3:.2f} cm^3")

    if args.render_previews:
        repo_root = os.path.abspath(os.path.join(out_dir, "..", ".."))
        rv_script = os.path.join(repo_root, "tools", "render_views.py")
        subprocess.run([sys.executable, rv_script, os.path.join(out_dir, "model.stl"), os.path.join(out_dir, "previews", "diagnostic_views.png")], check=True)
        subprocess.run([sys.executable, rv_script, os.path.join(out_dir, "zephyr_dock_base.stl"), os.path.join(out_dir, "previews", "diagnostic_dock_base.png")], check=True)
        subprocess.run([sys.executable, rv_script, os.path.join(out_dir, "multi_cable_tub.stl"), os.path.join(out_dir, "previews", "diagnostic_cable_tub.png")], check=True)
        subprocess.run([sys.executable, rv_script, os.path.join(out_dir, "multi_cable_lid.stl"), os.path.join(out_dir, "previews", "diagnostic_cable_lid.png")], check=True)
        subprocess.run([sys.executable, rv_script, os.path.join(out_dir, "cable_dividers.stl"), os.path.join(out_dir, "previews", "diagnostic_dividers.png")], check=True)
        render_studio_preview(out_dir, dock_base, tub_world, lid_world, divs_world)

    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
