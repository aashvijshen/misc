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

# Zero-Solder Coin-Cell (CR1632 / CR2032) + 5mm Warm-White LED Straight-Leg Window-Blade Switch Constants
CR2032_DIA = 20.00
CR2032_THICK = 3.20
CR2032_SLOT_DIA = 20.50      # +0.50 mm drop-in clearance for Ø20.0 mm coin cell
CR2032_SLOT_THICK = 3.55     # Snug vertical cradle for 3.20 mm coin + 0.35 mm slip

CR1632_DIA = 16.00           # Ultra-compact Ø16.0 x 3.2 mm 3.0V lithium coin cell (~25 hr glow, 1 SKU for Box 02!)
CR1632_THICK = 3.20          # Exact same 3.20 mm thickness as CR2032 -> identical 5mm LED clothespin spring force!
CR1632_SLOT_DIA = 16.50      # +0.50 mm drop-in clearance for Ø16.0 mm coin cell
CR1632_SLOT_THICK = 3.55     # Snug vertical cradle for 3.20 mm coin + 0.35 mm slip

LED_5MM_DIA = 5.00
LED_5MM_FLANGE_DIA = 5.90
LED_5MM_PITCH = 2.54         # Standard 2.54 mm straight lead spacing (clamps 3.2 mm coin!)
LED_BLADE_THICK = 0.60       # 3 layers @ 0.20 mm rigid-yet-smooth insulating PLA blade
LED_BLADE_SLOT_T = 0.95      # +0.35 mm generous sliding slot clearance (0 jamming on FDM!)
LED_BLADE_STROKE = 5.00      # Linear travel: 0.0 mm flush IN = ON, 5.0 mm OUT = OFF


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


# ==============================================================================
# 4. REUSABLE ZERO-SOLDER CR2032 + 5MM LED WINDOW-BLADE SWITCH PRIMITIVES
# ==============================================================================
def make_dummy_cr2032(center_xyz, axis=(1, 0, 0)):
    """Exact physical CR2032 solid (Ø20.0 x 3.2 mm) for OpenCASCADE collision checks."""
    ax = App.Vector(*axis)
    ax.normalize()
    base = App.Vector(*center_xyz) - ax * (0.5 * CR2032_THICK)
    return Part.makeCylinder(0.5 * CR2032_DIA, CR2032_THICK, base, ax)


def make_dummy_cr1632(center_xyz, axis=(1, 0, 0)):
    """Exact physical CR1632 solid (Ø16.0 x 3.2 mm) for OpenCASCADE collision checks."""
    ax = App.Vector(*axis)
    ax.normalize()
    base = App.Vector(*center_xyz) - ax * (0.5 * CR1632_THICK)
    return Part.makeCylinder(0.5 * CR1632_DIA, CR1632_THICK, base, ax)


def make_dummy_5mm_led(flange_center_xyz, leg_len=13.0, up_axis=(0, 0, 1)):
    """Reference 5mm dome LED (dome pointing +up_axis, straight legs pointing -up_axis)."""
    # Build in local Z-up coords: flange Z=[0..1.0], dome Z=[1.0..8.6], legs Z=[-leg_len..0] at X=+-1.27
    flange = Part.makeCylinder(0.5 * LED_5MM_FLANGE_DIA, 1.0, App.Vector(0, 0, 0), App.Vector(0, 0, 1))
    body = Part.makeCylinder(0.5 * LED_5MM_DIA, 5.1, App.Vector(0, 0, 1.0), App.Vector(0, 0, 1))
    dome = Part.makeSphere(0.5 * LED_5MM_DIA, App.Vector(0, 0, 6.1))
    leg_l = Part.makeBox(0.50, 0.50, leg_len, App.Vector(-0.5 * LED_5MM_PITCH - 0.25, -0.25, -leg_len))
    leg_r = Part.makeBox(0.50, 0.50, leg_len, App.Vector(+0.5 * LED_5MM_PITCH - 0.25, -0.25, -leg_len))
    led = flange.fuse(body).fuse(dome).fuse(leg_l).fuse(leg_r)

    target_ax = App.Vector(*up_axis)
    target_ax.normalize()
    z_ax = App.Vector(0, 0, 1)
    if (target_ax - z_ax).Length > 1e-5:
        rot = App.Rotation(z_ax, target_ax)
        led.rotate(App.Vector(0, 0, 0), rot.Axis, math.degrees(rot.Angle))
    led.translate(App.Vector(*flange_center_xyz))
    return led


def build_window_switch_blade(
    blade_len=20.0,
    blade_h=6.4,
    blade_t=LED_BLADE_THICK,
    win_x_center=6.8,
    win_w=3.8,
    tab_len=4.2,
    tab_h=7.2,
    tab_t=2.4,
):
    """Build a 100% print-flat perpendicular insulator window-blade slider (Z=0 flat).

    Local PRINT coordinates (lies flat on Z=0 bed for smooth 3-layer 0.60mm sliding blade):
      - X in [0 .. blade_len + tab_len]: slide axis (X=0 is tip deep inside cradle; X>blade_len is finger grip tab)
      - Y in [-blade_h/2 .. +blade_h/2]: blade height
      - Z in [0 .. blade_t]: thin 0.60mm insulating blade (finger tab rises cleanly to Z=tab_t)

    Operation:
      - Push IN flush (ON): the `win_w` cutout window aligns with the vertical '-' LED leg so the
        springy steel leg snaps directly through the window onto the CR2032 face!
      - Pull OUT 5.5 mm (OFF): the 25-deg beveled solid blade wall glides perpendicularly across
        the smooth side of the LED leg, lifting it 0.60 mm onto pure insulating PLA (0 flicker!).
    """
    # Main flat insulating blade strip
    blade = Part.makeBox(blade_len, blade_h, blade_t, App.Vector(0.0, -0.5 * blade_h, 0.0))

    # Cut centered ON contact window (open all the way through Z, leaves 1.1 mm rails top & bottom!)
    rail_margin = 1.15
    win_h = blade_h - 2.0 * rail_margin
    win_cut = Part.makeBox(
        win_w,
        win_h,
        blade_t + 1.0,
        App.Vector(win_x_center - 0.5 * win_w, -0.5 * win_h, -0.5),
    )
    blade = blade.cut(win_cut)

    # Gentle 25-deg ramp chamfer on the +X edge of the window (where solid blade lifts the LED leg!)
    ramp_x0 = win_x_center + 0.5 * win_w
    ramp_len = 1.30
    ramp_pts = [
        App.Vector(ramp_x0 - 0.1, -0.5 * win_h, 0.18),
        App.Vector(ramp_x0 + ramp_len, -0.5 * win_h, blade_t + 0.15),
        App.Vector(ramp_x0 - 0.1, -0.5 * win_h, blade_t + 0.15),
        App.Vector(ramp_x0 - 0.1, -0.5 * win_h, 0.18),
    ]
    ramp_cut = Part.Face(Part.makePolygon(ramp_pts)).extrude(App.Vector(0.0, win_h, 0.0))
    blade = blade.cut(ramp_cut)

    # Small rounded tip chamfer at X=0 for effortless initial assembly
    for sy in (-1.0, 1.0):
        c_tri = Part.Face(Part.makePolygon([
            App.Vector(-0.1, sy * (0.5 * blade_h + 0.1), -0.2),
            App.Vector(1.2,  sy * (0.5 * blade_h + 0.1), -0.2),
            App.Vector(-0.1, sy * (0.5 * blade_h - 1.2), -0.2),
            App.Vector(-0.1, sy * (0.5 * blade_h + 0.1), -0.2),
        ])).extrude(App.Vector(0, 0, blade_t + 0.4))
        blade = blade.cut(c_tri)

    # Tactile finger grip tab at outer end (X in [blade_len .. blade_len + tab_len])
    tab = Part.makeBox(tab_len, tab_h, tab_t, App.Vector(blade_len, -0.5 * tab_h, 0.0))
    # Subtle grip rib notch on top of tab
    grip = Part.makeBox(1.2, tab_h + 0.4, 0.6, App.Vector(blade_len + 0.5 * tab_len - 0.6, -0.5 * tab_h - 0.2, tab_t - 0.5))
    tab = tab.cut(grip)

    res = blade.fuse(tab)
    assert res.isValid(), "Window switch blade B-Rep invalid!"
    return res, {
        "blade_len": blade_len,
        "blade_h": blade_h,
        "blade_t": blade_t,
        "win_x_center": win_x_center,
        "win_w": win_w,
        "tab_len": tab_len,
        "tab_h": tab_h,
        "tab_t": tab_t,
    }


def build_led_switch_test_jig(coin_type="CR1632"):
    """Standalone 7-minute test jig to verify the coin-cell + 5mm LED window-blade switch before full print!

    Includes an integral LED leg trim-gauge notch on the front wall (11.0 mm for CR1632; 13.0 mm for CR2032)
    so you snip both LED leads to the exact ideal length in 1 second with nail clippers or flush cutters.
    """
    is_16 = (coin_type.upper() == "CR1632")
    slot_dia = CR1632_SLOT_DIA if is_16 else CR2032_SLOT_DIA
    slot_t = CR1632_SLOT_THICK if is_16 else CR2032_SLOT_THICK
    gauge_len = 11.0 if is_16 else 13.0

    bw = 22.0 if is_16 else 26.0
    bd = 15.0 if is_16 else 16.0
    bh = 19.0 if is_16 else 23.0

    body = Part.makeBox(bw, bd, bh, App.Vector(-0.5 * bw, -0.5 * bd, 0.0))

    # Open-top vertical coin pocket (coin lies in XZ plane)
    coin_slot = Part.makeBox(
        slot_dia,
        slot_t,
        bh,
        App.Vector(-0.5 * slot_dia, -0.5 * slot_t, 2.0),
    )
    body = body.cut(coin_slot)

    # Finger grip cutaway on front/back top rim so coin cell lifts out easily
    finger_u = Part.makeCylinder(4.8 if is_16 else 5.5, bd + 2.0, App.Vector(0.0, -0.5 * bd - 1.0, bh), App.Vector(0, 1, 0))
    body = body.cut(finger_u)

    # Central LED lead relief channels along BOTH faces of coin cell
    led_ch = Part.makeBox(3.4, 5.6, bh - 5.0, App.Vector(-1.7, -2.8, 5.0))
    body = body.cut(led_ch)

    # Full-leg-isolation horizontal window-blade track along +Y (cathode '-') face of coin cell!
    track_z0 = 7.20 if is_16 else 10.00
    track_h = (bh - 0.4) - track_z0  # 11.40 mm for CR1632, 12.60 mm for CR2032!
    blade_track = Part.makeBox(
        0.5 * bw + 10.0,
        LED_BLADE_SLOT_T,
        track_h,
        App.Vector(-8.5 if is_16 else -10.0, 0.5 * slot_t, track_z0),
    )
    body = body.cut(blade_track)

    # Built-in LED leg trim-gauge groove on the front exterior wall (Y = -bd/2)
    gauge = Part.makeBox(gauge_len, 1.0, 1.4, App.Vector(-0.5 * gauge_len, -0.5 * bd - 0.2, 2.8))
    body = body.cut(gauge)

    assert body.isValid(), "LED switch test jig B-Rep invalid!"

    # Matching top snap-on LED alignment collar (holds 5mm LED centered vertically above coin cell!)
    cap = Part.makeBox(11.0, 10.4, 3.4, App.Vector(-5.5, -5.2, 0.0))
    led_seat = Part.makeCylinder(0.5 * (LED_5MM_FLANGE_DIA + 0.35), 1.5, App.Vector(0, 0, 2.0), App.Vector(0, 0, 1))
    cap = cap.cut(led_seat)
    for sy in (-1.0, 1.0):
        lh = Part.makeCylinder(0.65, 5.0, App.Vector(0.0, sy * 0.5 * LED_5MM_PITCH, -0.5), App.Vector(0, 0, 1))
        cap = cap.cut(lh)
    assert cap.isValid(), "LED alignment collar B-Rep invalid!"

    return body, cap

