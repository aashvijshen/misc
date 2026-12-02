#!/usr/bin/env python3
"""Shared Snapscape Hardware Standards & FreeCAD Parametric Primitives (v2 Petite).

Single source of truth for Bambu Lab A1 tolerances, 8x3 mm internal rear-skin
neodymium magnet pockets/cartridges, 35x45 mm Mini & 54x86 mm Instax Mini photo
envelopes, Ø8.4 mm dried-floral vase bores, and 8 mm gravity marble-pinch geometry.
"""

import math
import os
import sys

for _fc_dir in ("/usr/lib/freecad/lib", "/usr/lib/freecad-python3/lib"):
    if os.path.isdir(_fc_dir) and _fc_dir not in sys.path:
        sys.path.append(_fc_dir)

import FreeCAD as App
import Part

# ==============================================================================
# 1. BAMBU LAB A1 PRINTING CONSTANTS
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42
LAYER_HEIGHT = 0.20

WALL_2 = 2 * LINE_WIDTH      # 0.84 mm
WALL_3 = 3 * LINE_WIDTH      # 1.26 mm
WALL_4 = 4 * LINE_WIDTH      # 1.68 mm

FIT_CLEARANCE = 0.20         # Sliding / lift-out clearance
SNAP_CLEARANCE = 0.15        # Snug snap-fit / registration pin clearance
FUZZY_SLED_CLEARANCE = 0.25  # Extra clearance inside upright sled channels (contour fuzzy-skin safe)
BED_CHAMFER = 0.50           # 45-deg elephant's-foot bed chamfer

# ==============================================================================
# 2. STANDARDIZED SNAPSCAPE HARDWARE CONSTANTS (v2 — 8x3 mm N52)
# ==============================================================================
MAGNET_DIA = 8.00
MAGNET_THICK = 3.00
MAGNET_DIA_CLEAR = 0.25
MAGNET_THICK_CLEAR = 0.25
MAGNET_POCKET_DIA = MAGNET_DIA + MAGNET_DIA_CLEAR         # 8.25 mm
MAGNET_POCKET_DEPTH = MAGNET_THICK + MAGNET_THICK_CLEAR   # 3.25 mm

# Integral anti-scratch rear PLA skin (zero silicone dots, zero mid-print pauses!)
REAR_SKIN_HORIZ = 0.40       # 2 layers @ 0.20 mm on flat Z=0 printed backplates
REAR_SKIN_VERT = 0.42        # 1 solid outer perimeter on upright vase backs

# Standard Passport / 4-Up Mini Rectangular Photo (Box 01 v2 Default)
MINI_PHOTO_W = 35.00
MINI_PHOTO_H = 45.00
MINI_PHOTO_THICK = 0.40
MINI_SLOT_W = 36.20          # +1.20 mm smooth slide-in width
MINI_SLOT_H = 46.20          # +1.20 mm seating allowance
MINI_SLOT_T = 1.30           # Easy top insert even with thick photo stock
MINI_WIN_W = 30.00           # 2.50 mm solid retention lip on left & right
MINI_WIN_H = 40.00           # 2.50 mm solid retention lip on top & bottom

# Fujifilm Instax Mini Film Dimensions (retained for future larger frames)
INSTAX_W = 54.00
INSTAX_H = 86.00
INSTAX_THICK = 0.40
INSTAX_SLOT_W = 55.00
INSTAX_SLOT_H = 87.20
INSTAX_SLOT_T = 1.30
INSTAX_WIN_W = 48.00
INSTAX_WIN_H = 72.00

# Petite Dried-Floral Bud Vase Bore (optimized for dried baby's breath & chamomile, no glass vial)
VASE_BORE_DIA = 8.40

# Gravity Marble-Pinch Ball Bearing (fits 8.0 mm steel/glass balls & 5/16" = 7.94 mm cycle balls)
STEEL_BALL_DIA = 8.00


# ==============================================================================
# 3. REUSABLE FREECAD SOLID HELPERS
# ==============================================================================
def make_dummy_magnet(center_xyz, axis=(0, 0, 1)):
    """Return a solid cylinder representing an exact physical 8x3 mm N52 magnet for collision checks."""
    ax = App.Vector(*axis)
    ax.normalize()
    base = App.Vector(*center_xyz) - ax * (0.5 * MAGNET_THICK)
    return Part.makeCylinder(0.5 * MAGNET_DIA, MAGNET_THICK, base, ax)


def make_flat_magnet_pocket(cx, cy, z_bottom=REAR_SKIN_HORIZ, extra_top=0.40):
    """Vertical blind pocket cut from top down to z_bottom (leaves z_bottom integral Z=0 skin)."""
    h = MAGNET_POCKET_DEPTH + extra_top
    return Part.makeCylinder(
        0.5 * MAGNET_POCKET_DIA,
        h,
        App.Vector(cx, cy, z_bottom),
        App.Vector(0, 0, 1),
    )


def make_vase_sled_channel_cut(
    channel_w=12.20,
    channel_d=4.00,
    straight_h=26.80,
    rear_skin=REAR_SKIN_VERT,
    y_back=0.0,
):
    """Self-supporting internal vertical magnet-sled channel open at Z=0 with a 45-deg roof peak."""
    half_w = 0.5 * channel_w
    peak_h = straight_h + half_w  # 45-deg gable roof -> 0 supports on Bambu A1
    pts = [
        App.Vector(-half_w, y_back + rear_skin, -0.5),
        App.Vector(half_w, y_back + rear_skin, -0.5),
        App.Vector(half_w, y_back + rear_skin, straight_h),
        App.Vector(0.0, y_back + rear_skin, peak_h),
        App.Vector(-half_w, y_back + rear_skin, straight_h),
        App.Vector(-half_w, y_back + rear_skin, -0.5),
    ]
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, channel_d, 0))


def build_vase_magnet_sled(
    channel_w=12.20,
    channel_d=4.00,
    sled_len=26.30,
    magnet_z_positions=(8.2, 20.0),
    clearance=FUZZY_SLED_CLEARANCE,
):
    """Build compact print-flat 2-magnet slide-in sled for 8x3 mm N52 discs (Z=0 flat)."""
    sled_w = channel_w - 2.0 * clearance           # 11.70 mm
    sled_t = channel_d - clearance                 # 3.75 mm
    spine_t = sled_t - MAGNET_POCKET_DEPTH         # 0.50 mm solid backing spine

    assert sled_w >= MAGNET_POCKET_DIA + 2.4, f"Sled too narrow ({sled_w:.2f} mm) for {MAGNET_POCKET_DIA:.2f} mm pocket!"
    assert spine_t >= 0.40, f"Sled spine too thin ({spine_t:.2f} mm)!"

    body = Part.makeBox(sled_w, sled_len, sled_t, App.Vector(-0.5 * sled_w, 0.0, 0.0))

    # 45-deg top lead-in chamfers for effortless insertion
    c_sz = 1.4
    for sx in (-1.0, 1.0):
        tri = Part.Face(Part.makePolygon([
            App.Vector(sx * (0.5 * sled_w - c_sz), sled_len + 0.2, -0.2),
            App.Vector(sx * (0.5 * sled_w + 0.2), sled_len + 0.2, -0.2),
            App.Vector(sx * (0.5 * sled_w + 0.2), sled_len - c_sz, -0.2),
            App.Vector(sx * (0.5 * sled_w - c_sz), sled_len + 0.2, -0.2),
        ])).extrude(App.Vector(0, 0, sled_t + 0.4))
        body = body.cut(tri)

    # 2x open-top 8x3 mm magnet pockets
    for zm in magnet_z_positions:
        pkt = Part.makeCylinder(
            0.5 * MAGNET_POCKET_DIA,
            MAGNET_POCKET_DEPTH + 0.6,
            App.Vector(0.0, zm, spine_t),
            App.Vector(0, 0, 1),
        )
        body = body.cut(pkt)

    # Tiny fingernail extraction notch at Y=0
    notch = Part.makeBox(3.4, 1.4, 1.2, App.Vector(-1.7, -0.2, -0.2))
    body = body.cut(notch)

    # Subtle side friction nubs near bottom (0.13 mm nominal clearance -> zero collision!)
    for sx in (-1.0, 1.0):
        nub = Part.makeCylinder(
            0.60,
            sled_t - 0.6,
            App.Vector(sx * (0.5 * sled_w - 0.48), 3.2, 0.3),
            App.Vector(0, 0, 1),
        )
        body = body.fuse(nub)

    assert body.isValid(), "Vase magnet sled B-Rep invalid!"
    return body, {
        "sled_w": sled_w,
        "sled_t": sled_t,
        "sled_len": sled_len,
        "spine_t": spine_t,
        "magnet_z_positions": list(magnet_z_positions),
    }


def sled_to_installed_transform(shape_print, channel_d=4.00, rear_skin=REAR_SKIN_VERT, y_back=0.0):
    """Transform print-flat sled into installed vertical pose inside a vase channel."""
    bb = shape_print.BoundBox
    sled_t = bb.ZLength
    s = shape_print.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    y_center_target = y_back + rear_skin + 0.5 * channel_d
    y_shift = y_center_target - (-0.5 * sled_t)
    s.translate(App.Vector(0.0, y_shift, 0.0))
    return s


def build_stem_frog(
    bore_dia=VASE_BORE_DIA,
    clearance=FIT_CLEARANCE,
    plug_depth=10.5,
    flange_dia=10.2,
    flange_h=0.90,
):
    """Compact 3-hole dried-flower stem frog for Ø8.4 mm petite bud vases (prints flange down at Z=0)."""
    plug_r = 0.5 * (bore_dia - 2.0 * clearance)  # 4.00 mm radius (8.00 mm OD)
    flange_r = 0.5 * flange_dia

    flange = Part.makeCylinder(flange_r, flange_h, App.Vector(0, 0, 0), App.Vector(0, 0, 1))
    plug_main = Part.makeCylinder(plug_r, plug_depth - 1.1, App.Vector(0, 0, flange_h), App.Vector(0, 0, 1))
    tip = Part.makeCone(
        plug_r, plug_r - 0.9, 1.1, App.Vector(0, 0, flange_h + plug_depth - 1.1), App.Vector(0, 0, 1)
    )
    body = flange.fuse(plug_main).fuse(tip)

    total_h = flange_h + plug_depth
    # 3x Ø2.20 mm stem holes arranged in an equilateral ring at r=1.95 mm (inter-hole web 1.18 mm, outer wall 0.95 mm)
    for k in range(3):
        ang = math.radians(90.0 + 120.0 * k)
        hx, hy = 1.95 * math.cos(ang), 1.95 * math.sin(ang)
        cyl = Part.makeCylinder(1.10, total_h + 2.0, App.Vector(hx, hy, -1.0), App.Vector(0, 0, 1))
        body = body.cut(cyl)

    assert body.isValid(), "Mini stem frog B-Rep invalid!"
    return body, {"plug_od": 2.0 * plug_r, "flange_od": flange_dia, "flange_h": flange_h, "total_h": total_h}
