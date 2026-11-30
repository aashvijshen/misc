#!/usr/bin/env python3
"""
BloomCore v3 — Universal Slim 3-Puck Chassis + Atelier Slim Lotus (SKU A1)
Parametric FreeCAD 1.1 Builder, Multi-Pose OpenCASCADE Collision Verifier & Diagnostic Renderer.

Architecture Highlights (Bambu Lab A1 · Zero AMS · 0.4mm + 0.2mm Nozzle Batching):
  - Slim Stoneware Vessel (`vessel_atelier`): Ø76-80 x 76 mm (46% smaller desk footprint than v2!),
    smooth NURBS amphora profile, debossed Maker's Mark on bottom, invisible inner TTP223 touch pocket.
  - 3-Puck Vertical Stack inside Universal Ø69.0 mm Bore:
      * Puck 1A (`puck1_usbc_ballast`): ~140g steel washer ballast + rear USB-C pass-through.
      * Puck 1B (`puck1_battery_lipo`): 103450/603450 3.7V LiPo + TP4056 + MT3608 cordless puck.
      * Puck 2  (`puck2_electronics_tray`): ESP32-C3/S3 SuperMini + ULN2003/DRV8833 + I2C bay
                                            (1-for-1 drop-in envelope for future Ø65mm JLCPCB PCB).
      * Puck 3  (`puck3_mech_cartridge`): universal actuator bay accepting whisper-quiet `28BYJ-48`
                                          (`sled_28byj48` + `cam_28byj48`) OR fast `MG90S` (`sled_mg90s`)
                                          driving a Ø1.0mm straight stainless steel push-pull rod.
  - Ultra-Sleek Topper:
      * Off-the-shelf Ø6.0mm OD x Ø4.0mm ID hollow carbon/brass stem (7.5x slimmer than v2!).
      * Seamless Ø23.8mm smooth chalice calyx (`calyx_chalice`) hiding all 6 micro-pivots inside.
      * 6 razor-thin 0.2mm-nozzle doubly-curved frosted lotus petals (`3x petal_inner` + `3x petal_outer`)
        sweeping 60.0 deg around a warm-glowing alabaster pearl dome (`diffuser_dome` + `led_piston`).
      * Optional sculptural minimal stem leaf accent (`stem_leaf_accent`).

Usage:
  python3 build_bloomcore_v3.py [optional_output_dir]
"""

import math
import os
import sys
import traceback

sys.path = [p for p in sys.path if "google3" not in p and p != ""]
for _d in (
    "/usr/lib/freecad/lib",
    "/usr/lib/freecad-python3/lib",
    "/usr/local/google/home/aashvij/playground/3d/tools",
):
    if os.path.isdir(_d) and _d not in sys.path:
        sys.path.append(_d)

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import FreeCAD as App
import MeshPart
import Part
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from maker_mark import apply_maker_mark

PROJECT_DIR = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "/usr/local/google/home/aashvij/playground/3d/projects/bloomcore_slim_lotus"
)
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)


# ==============================================================================
# MASTER PARAMETRIC CONSTANTS (Bambu Lab A1: 0.40mm / 0.20mm nozzles)
# ==============================================================================
# Vessel & Universal 3-Puck Standard
VESSEL_H = 76.0
VESSEL_FLOOR_Z = 3.0
BORE_DIA = 69.00
BORE_R = BORE_DIA / 2.0            # 34.50 mm
LID_SEAT_Z = 71.0
LID_SEAT_R = 36.00                 # Ø72.00 mm upper shelf
PUCK_CLEARANCE = 0.30              # 0.30 mm radial slip clearance
PUCK_R = BORE_R - PUCK_CLEARANCE   # 34.20 mm (Ø68.40 mm)

# Vertical 3-Puck Stack Z Bounds (0.20 mm axial clearance between pucks)
P1_Z0, P1_Z1 = 3.20, 24.80         # Height 21.60 mm (USB-C Ballast OR 103450 LiPo)
P2_Z0, P2_Z1 = 25.00, 41.00        # Height 16.00 mm (ESP32-C3 + ULN2003/DRV8833 + I2C)
P3_Z0, P3_Z1 = 41.20, 70.80        # Height 29.60 mm (28BYJ-48 / MG90S Sled + Push Carriage)

# Mechanical Drive Kinematics (Bi-directional Ø1.0mm Stainless Push-Pull Wire)
STEM_OD = 6.00
STEM_ID = 4.00
STEM_COLLET_BORE = 6.15            # Calibrated via coupon_04mm_collet_gauge
STEM_Z0 = 63.20                    # Clamped inside pebble_tray_lid's concealed collet
STEM_Z1 = 164.50                   # Socketed 6.5mm into Calyx base (total tube cut length ~101.3 mm)
WIRE_DIA = 1.00

DZ_MAX = 2.50                      # Stroke dz in [-2.50, +2.50] mm (5.00 mm total)
Z_CAM_MID = 66.50                  # Neutral height of helical cam track & follower pin

# Calyx & 6-Petal Micro-Pivot Kinematics (100% concealed inside Ø23.8mm Chalice)
Z_CALYX_BASE = 158.00
Z_CALYX_RIM = 174.80
Z_PIVOT = 172.50
R_PIVOT = 9.00
L_CAM = 5.00                       # Lever arm inward to cam pin -> +/-30.0 deg (60.0 deg total bloom!)
R_CAM0 = R_PIVOT - L_CAM           # 4.00 mm radial position at neutral (dz=0)
PIN_DIA = 1.80                     # Integral petal pivot shaft (0.2mm nozzle)
SOCKET_BORE = 2.10                 # Calibrated via coupon_02mm_hinge_and_glow
CAM_PIN_DIA = 1.36


def vessel_outer_radius(z):
    """Smooth stoneware amphora outer profile (Ø71 base -> Ø80 belly -> Ø76 rim)."""
    t = max(0.0, min(1.0, (z - 0.8) / (VESSEL_H - 0.8)))
    return 36.2 + 3.8 * math.sin(math.pi * (t ** 0.82)) + 1.8 * t


def build_vessel_atelier():
    """Minimalist stoneware outer vessel (0.4mm nozzle + Fuzzy Skin on exterior)."""
    curve_pts = []
    n_seg = 16
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        z = 0.8 + t * (VESSEL_H - 0.8)
        curve_pts.append(App.Vector(vessel_outer_radius(z), 0.0, z))
    bs = Part.BSplineCurve()
    bs.interpolate(curve_pts)
    e_outer = bs.toShape()

    p0 = App.Vector(0.0, 0.0, 0.0)
    p1 = App.Vector(35.4, 0.0, 0.0)          # 0.8mm x 45 deg elephant-foot chamfer
    p2 = curve_pts[0]
    p3 = curve_pts[-1]                       # (38.0, 0, 76.0)
    p4 = App.Vector(LID_SEAT_R, 0.0, VESSEL_H)
    p5 = App.Vector(LID_SEAT_R, 0.0, LID_SEAT_Z)
    p6 = App.Vector(BORE_R, 0.0, LID_SEAT_Z)
    p7 = App.Vector(BORE_R, 0.0, VESSEL_FLOOR_Z)
    p8 = App.Vector(0.0, 0.0, VESSEL_FLOOR_Z)

    wire = Part.Wire([
        Part.makeLine(p0, p1),
        Part.makeLine(p1, p2),
        e_outer,
        Part.makeLine(p3, p4),
        Part.makeLine(p4, p5),
        Part.makeLine(p5, p6),
        Part.makeLine(p6, p7),
        Part.makeLine(p7, p8),
        Part.makeLine(p8, p0),
    ])
    vessel = Part.Face(wire).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)

    # Rear (+Y) USB-C cable pass-through arch (11.0 wide x 7.5 tall, Z = 3.0..10.5)
    usb_rect = Part.makeBox(11.0, 14.0, 5.0, App.Vector(-5.5, 31.0, 3.0))
    usb_arch = Part.makeCylinder(
        5.5, 14.0, App.Vector(0.0, 31.0, 8.0), App.Vector(0.0, 1.0, 0.0)
    )
    vessel = vessel.cut(usb_rect.fuse(usb_arch))

    # Rear (+Y) vertical anti-rotation alignment rib inside bore (Z = 14..70)
    key_rib = Part.makeBox(2.2, 2.4, 55.0, App.Vector(-1.1, BORE_R - 1.4, 14.0))
    vessel = vessel.fuse(key_rib)

    # Front (-Y) internal TTP223 touch-sensor snap rails (flush against inner wall, Z = 25.4..40.8)
    rail_l = Part.makeBox(2.0, 3.8, 13.6, App.Vector(-9.8, -BORE_R - 0.8, 27.2))
    rail_r = Part.makeBox(2.0, 3.8, 13.6, App.Vector(7.8, -BORE_R - 0.8, 27.2))
    ledge = Part.makeBox(19.6, 3.8, 1.8, App.Vector(-9.8, -BORE_R - 0.8, 25.4))
    bore_clip = Part.makeCylinder(BORE_R + 0.8, VESSEL_H - 4.0, App.Vector(0, 0, 3.0))
    touch_rails = rail_l.fuse(rail_r).fuse(ledge).common(bore_clip)
    ttp_slot = Part.makeBox(15.6, 2.4, 16.0, App.Vector(-7.8, -BORE_R - 0.2, 27.2))
    touch_rails = touch_rails.cut(ttp_slot)
    vessel = vessel.fuse(touch_rails)

    # Subtle external tactile touch dimple on front (-Y) outer wall at Z = 34.0 mm
    r_front = vessel_outer_radius(34.0)
    dimple = Part.makeCylinder(
        1.25, 4.0, App.Vector(0.0, -r_front - 3.35, 34.0), App.Vector(0.0, 1.0, 0.0)
    )
    vessel = vessel.cut(dimple)

    # 3 recessed Ø10.4 x 0.9 mm silicone bumper foot pockets on underside (Z = 0)
    for k in range(3):
        ang = math.radians(30.0 + k * 120.0)
        fx, fy = 24.5 * math.cos(ang), 24.5 * math.sin(ang)
        foot = Part.makeCylinder(5.2, 1.4, App.Vector(fx, fy, -0.5))
        vessel = vessel.cut(foot)

    # Canonical workspace Maker's Mark debossed cleanly on underside (Z = 0)
    vessel = apply_maker_mark(
        vessel, mode="subtractive", face="bottom", width_mm=24.0, depth_mm=0.40
    )
    assert vessel.isValid(), "vessel_atelier invalid!"
    return vessel


def cut_puck_keyway(puck, z0, h):
    """Cut matching rear (+Y) anti-rotation notch for vessel key rib (2.8 x 2.0 mm clearance)."""
    notch = Part.makeBox(2.8, 3.0, h + 2.0, App.Vector(-1.4, PUCK_R - 2.0, z0 - 1.0))
    return puck.cut(notch)


def build_puck1_usbc_ballast():
    """Puck 1A (USB-C Tethered): Twin ~140g steel-washer ballast cups + rear USB-C channel."""
    h = P1_Z1 - P1_Z0
    body = Part.makeCylinder(PUCK_R, h, App.Vector(0, 0, P1_Z0))
    for sx in (-16.2, 16.2):
        cup = Part.makeCylinder(13.5, h - 2.4, App.Vector(sx, -2.5, P1_Z0 + 2.4))
        body = body.cut(cup)
    trench = Part.makeBox(15.0, 24.0, h + 2.0, App.Vector(-7.5, 13.0, P1_Z0 + 2.4))
    rear_exit = Part.makeBox(12.0, 14.0, h + 2.0, App.Vector(-6.0, 22.0, P1_Z0 - 1.0))
    mid = Part.makeCylinder(8.0, h - 2.4, App.Vector(0.0, 2.0, P1_Z0 + 2.4))
    body = body.cut(trench).cut(rear_exit).cut(mid)
    body = cut_puck_keyway(body, P1_Z0, h)
    assert body.isValid(), "puck1_usbc_ballast invalid!"
    return body


def build_puck1_battery_lipo():
    """Puck 1B (Cordless Rechargeable): Identical Ø68.4mm puck for 103450 LiPo + TP4056 + MT3608."""
    h = P1_Z1 - P1_Z0
    body = Part.makeCylinder(PUCK_R, h, App.Vector(0, 0, P1_Z0))
    # Main flat LiPo pouch pocket: 51.0 x 35.0 mm (fits 103450 2000mAh or 603450 1100mAh)
    lipo_bay = Part.makeBox(51.0, 35.0, h, App.Vector(-25.5, -24.5, P1_Z0 + 2.0))
    # Rear (+Y) TP4056 USB-C charger bay aligned with vessel's rear USB-C arch
    tp_bay = Part.makeBox(18.2, 24.0, h, App.Vector(-9.1, 10.5, P1_Z0 + 2.0))
    # Side bay on +X rear for MT3608 5V boost + MOSFET gate wire routing
    wire_slot = Part.makeBox(14.0, 14.0, h, App.Vector(10.0, 11.0, P1_Z0 + 2.0))
    rear_entry = Part.makeBox(12.0, 10.0, 12.0, App.Vector(-6.0, 26.0, P1_Z0 - 0.5))
    body = body.cut(lipo_bay).cut(tp_bay).cut(wire_slot).cut(rear_entry)
    body = cut_puck_keyway(body, P1_Z0, h)
    assert body.isValid(), "puck1_battery_lipo invalid!"
    return body


def build_puck2_electronics_tray():
    """Puck 2 (Universal Electronics Tray -> future Ø65mm JLCPCB PCB envelope)."""
    h = P2_Z1 - P2_Z0  # 16.0 mm
    base_floor = 2.0
    ring = Part.makeCylinder(PUCK_R, h, App.Vector(0, 0, P2_Z0))
    inner = Part.makeCylinder(PUCK_R - 2.6, h - base_floor + 1.0, App.Vector(0, 0, P2_Z0 + base_floor))
    tray = ring.cut(inner)

    # Front (-Y) clearance cutout for vessel's internal TTP223 rails
    front_relief = Part.makeBox(22.4, 8.0, h + 2.0, App.Vector(-11.2, -PUCK_R - 1.0, P2_Z0 - 1.0))
    # Rear (+Y) USB-C cable vertical chute
    rear_chute = Part.makeBox(14.0, 10.0, h + 2.0, App.Vector(-7.0, PUCK_R - 8.5, P2_Z0 - 1.0))
    tray = tray.cut(front_relief).cut(rear_chute)

    for hx, hy in [(0.0, 21.0), (-20.0, 14.0), (20.0, -10.0)]:
        hole = Part.makeCylinder(4.0, base_floor + 2.0, App.Vector(hx, hy, P2_Z0 - 1.0))
        tray = tray.cut(hole)

    floor_mask = Part.makeCylinder(PUCK_R - 1.8, h, App.Vector(0, 0, P2_Z0))

    # Snap-in ESP32-C3/S3 SuperMini cradle (18.6 x 23.2 mm board) on +X side
    mcu_w, mcu_l = 18.6, 23.2
    mcu_cx, mcu_cy = 16.5, 4.5
    mcu_outer = Part.makeBox(
        mcu_w + 3.2, mcu_l + 3.2, 5.2,
        App.Vector(mcu_cx - mcu_w / 2.0 - 1.6, mcu_cy - mcu_l / 2.0 - 1.6, P2_Z0 + base_floor - 0.2),
    )
    mcu_inner = Part.makeBox(
        mcu_w, mcu_l, 7.0,
        App.Vector(mcu_cx - mcu_w / 2.0, mcu_cy - mcu_l / 2.0, P2_Z0 + base_floor + 0.8),
    )
    tray = tray.fuse(mcu_outer.cut(mcu_inner).common(floor_mask))

    # Driver locating clips on -X side (fits ULN2003 28x32mm OR DRV8833/TMC2208)
    drv_cx, drv_cy = -11.5, -1.0
    drv_w, drv_l = 28.4, 32.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            clip = Part.makeBox(
                2.2, 2.2, 5.5,
                App.Vector(
                    drv_cx + sx * (drv_w / 2.0 + 1.2) - 1.1,
                    drv_cy + sy * (drv_l / 2.0 + 1.2) - 1.1,
                    P2_Z0 + base_floor - 0.2,
                ),
            )
            tray = tray.fuse(clip.common(floor_mask))

    tray = cut_puck_keyway(tray, P2_Z0, h)
    assert tray.isValid(), "puck2_electronics_tray invalid!"
    return tray


def build_puck3_system():
    """
    Constructs Puck 3 universal cartridge, Sled A (28BYJ-48), Helical Barrel Cam,
    Sled B (MG90S drop-in), Push Carriage, and reference hardware envelopes
    for strict 0.0000 mm^3 OpenCASCADE collision verification across dz in [-2.5, +2.5] mm!
    """
    h = P3_Z1 - P3_Z0  # 29.60 mm (Z = 41.20 .. 70.80)
    floor_t = 2.00
    z_floor_top = P3_Z0 + floor_t  # 43.20 mm

    # --- 1. Puck 3 Universal Cartridge (`puck3_mech_cartridge.stl`) ---
    outer = Part.makeCylinder(PUCK_R, h, App.Vector(0, 0, P3_Z0))
    cavity = Part.makeCylinder(PUCK_R - 2.2, h - floor_t + 1.0, App.Vector(0, 0, z_floor_top))
    cart = outer.cut(cavity)
    inner_mask = Part.makeCylinder(PUCK_R - 0.1, h, App.Vector(0, 0, P3_Z0))

    # Twin vertical guide rails on +X side guiding `push_carriage` strictly along Z
    r_front = Part.makeBox(4.4, 2.4, 26.6, App.Vector(6.2, -8.6, z_floor_top - 0.2))
    r_back = Part.makeBox(4.4, 2.4, 26.6, App.Vector(6.2, 6.2, z_floor_top - 0.2))
    r_tie = Part.makeBox(23.6, 17.2, 3.0, App.Vector(10.6, -8.6, 66.8)).common(inner_mask)
    cart = cart.fuse(r_front).fuse(r_back).fuse(r_tie)

    # Sled drop-in alignment cleats on floor (outside ear pillars Y=+/-21.0, fits both sleds)
    for sy in (-23.4, 21.6):
        cleat = Part.makeBox(12.0, 1.8, 4.0, App.Vector(-21.0, sy, z_floor_top - 0.2)).common(inner_mask)
        cart = cart.fuse(cleat)

    wire_hole = Part.makeCylinder(5.0, floor_t + 2.0, App.Vector(19.0, 14.0, P3_Z0 - 1.0))
    cart = cart.cut(wire_hole)
    cart = cut_puck_keyway(cart, P3_Z0, h)
    assert cart.isValid(), "puck3_mech_cartridge invalid!"

    # --- 2. Sled A: Whisper-Quiet `28BYJ-48` Stepper Sled (`sled_28byj48.stl`) ---
    z_m0 = 43.60
    z_m1 = z_m0 + 19.00       # 62.60 mm (top of 28BYJ-48 motor face)
    mx, my = -15.50, 0.00
    sx_shaft, sy_shaft = mx - 8.00, 0.00  # (-23.50, 0.00)

    sled_base = Part.makeBox(20.0, 39.2, 2.0, App.Vector(-25.5, -19.6, z_floor_top + 0.15))
    # Continuous semicircular back C-strap (R=14.25..15.65) tying both ear pillars into 1 solid cradle!
    c_strap = Part.makeCylinder(15.65, 3.6, App.Vector(mx, my, z_floor_top + 0.15))
    c_strap = c_strap.cut(Part.makeBox(20.0, 40.0, 6.0, App.Vector(mx, -20.0, z_floor_top)))
    sled_base = sled_base.fuse(c_strap).common(Part.makeCylinder(PUCK_R - 2.6, h, App.Vector(0, 0, P3_Z0)))
    ear_p1 = Part.makeCylinder(3.5, 18.0, App.Vector(mx, -17.5, z_floor_top + 0.15))
    ear_p2 = Part.makeCylinder(3.5, 18.0, App.Vector(mx, 17.5, z_floor_top + 0.15))
    sled_a = sled_base.fuse(ear_p1).fuse(ear_p2)
    m_relief = Part.makeCylinder(14.25, 22.0, App.Vector(mx, my, z_m0 - 0.4))
    h1 = Part.makeCylinder(1.45, 10.0, App.Vector(mx, -17.5, z_m1 - 9.0))
    h2 = Part.makeCylinder(1.45, 10.0, App.Vector(mx, 17.5, z_m1 - 9.0))
    sled_a = sled_a.cut(m_relief).cut(h1).cut(h2)
    assert sled_a.isValid(), "sled_28byj48 invalid!"

    # --- 3. Captured Sinusoidal Barrel Cam (`cam_28byj48.stl`) ---
    # Snaps onto 28BYJ-48 Ø5.0mm double-D shaft at (sx_shaft=-23.5, sy_shaft=0.0, Z=62.7..70.3)
    # Max track slope = atan(2.5 / 5.4) = 24.8 deg < 45 deg -> 100% zero-support printable!
    cam_r = 6.40
    cam_body = Part.makeCylinder(cam_r, 7.6, App.Vector(sx_shaft, sy_shaft, Z_CAM_MID - 3.8))
    shaft_bore = Part.makeCylinder(2.60, 6.2, App.Vector(sx_shaft, sy_shaft, Z_CAM_MID - 4.0))
    d_flat1 = Part.makeBox(8.0, 2.0, 6.4, App.Vector(sx_shaft - 4.0, sy_shaft + 1.65, Z_CAM_MID - 4.1))
    d_flat2 = Part.makeBox(8.0, 2.0, 6.4, App.Vector(sx_shaft - 4.0, sy_shaft - 3.65, Z_CAM_MID - 4.1))
    cam_body = cam_body.cut(shaft_bore.cut(d_flat1).cut(d_flat2))

    # 48-sample smooth sinusoidal circumferential cam track (2.60mm tall groove for Ø1.84mm pin!)
    track_cutters = []
    n_cam = 48
    for i in range(n_cam):
        phi = 2.0 * math.pi * i / float(n_cam)
        zc = Z_CAM_MID + DZ_MAX * math.sin(phi)
        dx, dy = math.cos(phi), math.sin(phi)
        p_in = App.Vector(sx_shaft + 3.9 * dx, sy_shaft + 3.9 * dy, zc)
        c_pin = Part.makeCylinder(1.32, 3.4, p_in, App.Vector(dx, dy, 0.0))
        track_cutters.append(c_pin)
    track_union = track_cutters[0]
    for tc in track_cutters[1:]:
        track_union = track_union.fuse(tc)
    cam_28byj48 = cam_body.cut(track_union)
    assert cam_28byj48.isValid(), "cam_28byj48 invalid!"

    # --- 4. Drop-In Sled B: Fast `MG90S` Servo Sled (`sled_mg90s.stl`) ---
    sled_b_base = Part.makeBox(20.0, 39.2, 2.0, App.Vector(-25.5, -19.6, z_floor_top + 0.15))
    sled_b_base = sled_b_base.common(Part.makeCylinder(PUCK_R - 2.6, h, App.Vector(0, 0, P3_Z0)))
    mg_cradle = Part.makeBox(16.0, 31.0, 21.0, App.Vector(-24.5, -15.5, z_floor_top + 1.8))
    mg_pocket = Part.makeBox(12.6, 23.2, 23.0, App.Vector(-22.8, -11.6, z_floor_top + 2.5))
    mg_wire_ch = Part.makeBox(10.0, 6.0, 8.0, App.Vector(-22.0, 10.0, z_floor_top + 2.5))
    mg_screw1 = Part.makeCylinder(0.95, 10.0, App.Vector(-16.5, -13.9, z_floor_top + 14.0))
    mg_screw2 = Part.makeCylinder(0.95, 10.0, App.Vector(-16.5, 13.9, z_floor_top + 14.0))
    sled_b = sled_b_base.fuse(mg_cradle).cut(mg_pocket).cut(mg_wire_ch).cut(mg_screw1).cut(mg_screw2)
    assert sled_b.isValid(), "sled_mg90s invalid!"

    # --- 5. Push Carriage (`push_carriage.stl`, neutral pose dz = 0.0) ---
    # Spine glides cleanly inside rails at X=[6.2,10.6], Y=+/-6.2 with 0.50mm clearance!
    spine = Part.makeBox(3.7, 11.4, 16.5, App.Vector(6.4, -5.7, 49.0))
    # Lower Ø1.0mm stainless push-wire clamp block reaching to (X = 0, Y = 0, Z = 50.2..56.2)
    lower_clamp = Part.makeBox(8.2, 6.4, 6.0, App.Vector(-1.1, -3.2, 50.2))
    # Upper sweeping follower arm clears BOTH stem collet (R=5.2) AND r_front rail (X>=6.2, Y<=-6.2)!
    arm_link = Part.makeBox(2.4, 2.5, 2.6, App.Vector(4.8, -5.7, Z_CAM_MID - 2.9))
    arm_out = Part.makeBox(2.6, 7.6, 2.6, App.Vector(3.2, -12.2, Z_CAM_MID - 2.9))
    arm_step = Part.makeBox(2.6, 3.0, 4.3, App.Vector(3.2, -12.2, Z_CAM_MID - 2.9))
    arm_across = Part.makeBox(21.0, 2.8, 2.8, App.Vector(-15.2, -12.2, Z_CAM_MID - 1.4))
    arm_in = Part.makeBox(3.4, 13.8, 2.8, App.Vector(-15.2, -12.2, Z_CAM_MID - 1.4))
    # Follower pin (Ø1.84mm, R=0.92mm -> 0.40mm clearance in 2.64mm cam track!)
    f_pin = Part.makeCylinder(
        0.92, 4.0, App.Vector(-18.8, 0.0, Z_CAM_MID), App.Vector(1.0, 0.0, 0.0)
    )
    carriage = (
        spine.fuse(lower_clamp)
        .fuse(arm_link)
        .fuse(arm_out)
        .fuse(arm_step)
        .fuse(arm_across)
        .fuse(arm_in)
        .fuse(f_pin)
    )

    w_bore = Part.makeCylinder(0.65, 8.0, App.Vector(0.0, 0.0, 49.2))
    m2_set = Part.makeCylinder(0.95, 12.0, App.Vector(0.0, 0.0, 53.2), App.Vector(1.0, 0.0, 0.0))
    carriage = carriage.cut(w_bore).cut(m2_set)
    assert carriage.isValid(), "push_carriage invalid!"

    # --- Reference Off-The-Shelf Hardware Envelopes (for collision checks & X-ray) ---
    ref_28byj = Part.makeCylinder(14.0, 19.0, App.Vector(mx, my, z_m0))
    ref_28byj_ears = Part.makeBox(7.0, 42.0, 0.8, App.Vector(mx - 3.5, -21.0, z_m1 - 0.8))
    ref_28byj_shaft = Part.makeCylinder(2.5, 8.0, App.Vector(sx_shaft, sy_shaft, z_m1))
    ref_28byj = ref_28byj.fuse(ref_28byj_ears).fuse(ref_28byj_shaft)

    ref_esp32 = Part.makeBox(18.0, 22.5, 4.5, App.Vector(16.5 - 9.0, 4.5 - 11.25, P2_Z0 + 3.0))
    ref_uln = Part.makeBox(27.0, 31.0, 9.5, App.Vector(-11.5 - 13.5, -1.0 - 15.5, P2_Z0 + 2.5))
    ref_lipo = Part.makeBox(50.0, 34.0, 10.0, App.Vector(-25.0, -24.0, P1_Z0 + 2.2))

    return {
        "puck3": cart,
        "sled_28byj48": sled_a,
        "cam_28byj48": cam_28byj48,
        "sled_mg90s": sled_b,
        "push_carriage": carriage,
        "ref_28byj": ref_28byj,
        "ref_esp32": ref_esp32,
        "ref_uln": ref_uln,
        "ref_lipo": ref_lipo,
        "cam_center": App.Vector(sx_shaft, sy_shaft, Z_CAM_MID),
    }


def build_pebble_tray_lid():
    """
    Minimalist recessed stoneware pebble tray (`pebble_tray_lid.stl`) with integrated
    concealed Ø6.15mm split stem collet extending down to Z = 63.0 mm!
    """
    r_lid = LID_SEAT_R - 0.25  # 35.75 mm (Ø71.50 mm in Ø72.00 mm vessel shoulder)
    outer_disk = Part.makeCylinder(r_lid, 5.0, App.Vector(0, 0, LID_SEAT_Z))
    dish_cut = Part.makeCylinder(r_lid - 2.2, 3.6, App.Vector(0, 0, 72.8))
    lid = outer_disk.cut(dish_cut)

    # Central concealed stem collet extending down to Z = 63.0 mm (clears 28BYJ-48 at 62.6!)
    collet = Part.makeCylinder(5.2, 12.2, App.Vector(0.0, 0.0, 63.0))
    taper = Part.makeCone(6.0, 5.2, 1.3, App.Vector(0.0, 0.0, 69.7))
    lid = lid.fuse(collet).fuse(taper)

    stem_bore = Part.makeCylinder(STEM_COLLET_BORE / 2.0, 14.0, App.Vector(0.0, 0.0, 62.5))
    lid = lid.cut(stem_bore)
    for ang in (0, 90, 180, 270):
        slot = Part.makeBox(0.9, 12.0, 6.0, App.Vector(-0.45, 0.0, 62.8))
        slot.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        lid = lid.cut(slot)

    # Subtle rear (+Y) Ø5.2mm pinhole for optional LDR sunset photoresistor
    ldr_hole = Part.makeCylinder(2.6, 4.0, App.Vector(0.0, 26.5, 70.0))
    lid = lid.cut(ldr_hole)

    assert lid.isValid(), "pebble_tray_lid invalid!"
    return lid


def build_calyx_and_piston():
    """
    Ultra-sleek Ø23.8mm Smooth Botanical Chalice Calyx (`calyx_chalice.stl`, 0.2mm nozzle)
    + Internal Guided Cam Piston (`led_piston.stl`) + Frosted Alabaster Pearl Dome (`diffuser_dome.stl`).
    100% of petal pivots and cam pins stay hidden inside the smooth unbroken chalice rim!
    """
    # Smooth seamless outer chalice flaring from Ø9.0mm at stem to Ø24.4mm rim (wall >= 1.5mm everywhere!)
    pts = [
        App.Vector(4.5, 0.0, Z_CALYX_BASE),
        App.Vector(5.4, 0.0, 163.0),
        App.Vector(8.8, 0.0, 167.4),
        App.Vector(11.8, 0.0, 170.2),
        App.Vector(12.2, 0.0, 173.2),
        App.Vector(12.0, 0.0, Z_CALYX_RIM),
    ]
    bs = Part.BSplineCurve()
    bs.interpolate(pts)
    p_bot_in = App.Vector(STEM_COLLET_BORE / 2.0, 0.0, Z_CALYX_BASE)
    p_stem_stop_in = App.Vector(STEM_COLLET_BORE / 2.0, 0.0, STEM_Z1)
    p_bore_in = App.Vector(3.80, 0.0, STEM_Z1)
    p_piston_floor = App.Vector(3.80, 0.0, 167.8)
    p_piston_wall = App.Vector(7.50, 0.0, 167.8)
    p_cheek_ledge = App.Vector(7.50, 0.0, 169.8)
    p_cup_wall = App.Vector(10.30, 0.0, 169.8)
    p_rim_in = App.Vector(10.30, 0.0, Z_CALYX_RIM)

    wire = Part.Wire([
        Part.makeLine(p_bot_in, pts[0]),
        bs.toShape(),
        Part.makeLine(pts[-1], p_rim_in),
        Part.makeLine(p_rim_in, p_cup_wall),
        Part.makeLine(p_cup_wall, p_cheek_ledge),
        Part.makeLine(p_cheek_ledge, p_piston_wall),
        Part.makeLine(p_piston_wall, p_piston_floor),
        Part.makeLine(p_piston_floor, p_bore_in),
        Part.makeLine(p_bore_in, p_stem_stop_in),
        Part.makeLine(p_stem_stop_in, p_bot_in),
    ])
    calyx = Part.Face(wire).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)

    # 6 internal concealed micro-pivot C-clip cheeks rooted cleanly on the Z=169.8 ledge & R=10.3 wall!
    for k in range(6):
        ang = k * 60.0
        c_left = Part.makeBox(3.1, 1.4, 4.4, App.Vector(7.6, -3.15, 169.6))
        c_right = Part.makeBox(3.1, 1.4, 4.4, App.Vector(7.6, 1.75, 169.6))
        cheeks = c_left.fuse(c_right)
        bore = Part.makeCylinder(
            SOCKET_BORE / 2.0, 8.0, App.Vector(R_PIVOT, -4.0, Z_PIVOT), App.Vector(0.0, 1.0, 0.0)
        )
        throat = Part.makeBox(1.55, 8.0, 4.0, App.Vector(R_PIVOT - 0.775, -4.0, Z_PIVOT))
        cheeks = cheeks.cut(bore).cut(throat)
        # Outer rim petal sweep scallop (strictly between cheeks: Y in [-1.62,+1.62], never slices cheeks!)
        rim_notch = Part.makeBox(5.6, 3.24, 5.2, App.Vector(9.40, -1.62, 171.8))
        cheeks.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        rim_notch.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        calyx = calyx.fuse(cheeks).cut(rim_notch)

    assert calyx.isValid() and len(calyx.Solids) == 1, f"calyx_chalice invalid! solids={len(calyx.Solids)}"

    # --- 2. Internal Guided Cam Piston (`led_piston.stl`, at dz = 0.0) ---
    shank = Part.makeCylinder(3.45, 5.0, App.Vector(0.0, 0.0, 167.5))
    flange = Part.makeCylinder(5.10, 3.0, App.Vector(0.0, 0.0, 171.2))
    piston = shank.fuse(flange)

    for k in range(6):
        ang = k * 60.0
        groove = Part.makeBox(3.4, 1.72, 4.0, App.Vector(2.8, -0.86, Z_PIVOT - 0.88))
        relief = Part.makeBox(1.5, 1.72, 2.0, App.Vector(4.6, -0.86, Z_PIVOT - 1.50))
        groove = groove.fuse(relief)
        groove.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        piston = piston.cut(groove)

    wire_socket = Part.makeCylinder(0.62, 5.2, App.Vector(0.0, 0.0, 167.0))
    wire_lock = Part.makeBox(3.8, 1.35, 1.4, App.Vector(0.0, -0.675, 169.8))
    led_ch = Part.makeBox(2.0, 1.8, 8.0, App.Vector(-1.0, 1.9, 167.0))
    piston = piston.cut(wire_socket).cut(wire_lock).cut(led_ch)
    assert piston.isValid(), "led_piston invalid!"

    # --- 3. Translucent Alabaster Pearl Diffuser Dome (`diffuser_dome.stl`, 0.2mm nozzle) ---
    dome_pts = [
        App.Vector(6.4, 0.0, 174.15),
        App.Vector(6.7, 0.0, 176.2),
        App.Vector(5.9, 0.0, 179.4),
        App.Vector(3.6, 0.0, 181.9),
        App.Vector(0.0, 0.0, 182.8),
    ]
    bs_d = Part.BSplineCurve()
    bs_d.interpolate(dome_pts)
    p_d0 = App.Vector(0.0, 0.0, 181.2)
    p_d1 = App.Vector(4.6, 0.0, 180.0)
    p_d2 = App.Vector(5.25, 0.0, 174.9)
    p_d3 = App.Vector(5.25, 0.0, 174.15)
    d_wire = Part.Wire([
        Part.makeLine(dome_pts[-1], p_d0),
        Part.makeLine(p_d0, p_d1),
        Part.makeLine(p_d1, p_d2),
        Part.makeLine(p_d2, p_d3),
        Part.makeLine(p_d3, dome_pts[0]),
        bs_d.toShape(),
    ])
    dome = Part.Face(d_wire).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)
    for k in range(6):
        ang = k * 60.0
        # Stepped cam-retention tooth: pin-keeper over R=3.3..4.55 + high bridge into dome skirt (R=4.3..5.9)
        keeper = Part.makeBox(1.25, 1.50, 2.00, App.Vector(3.30, -0.75, Z_PIVOT + 1.12))
        bridge = Part.makeBox(1.70, 1.50, 1.30, App.Vector(4.25, -0.75, 174.55))
        cap = keeper.fuse(bridge)
        cap.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        dome = dome.fuse(cap)
    assert dome.isValid() and len(dome.Solids) == 1, f"diffuser_dome invalid! solids={len(dome.Solids)}"

    return calyx, piston, dome


def build_sculpted_petal(is_outer=False):
    """
    Ultra-delicate doubly-curved lotus petal (`0.2mm` nozzle, ~0.90 mm thin alabaster shell!)
    Multi-section smooth loft + concealed micro-pivot heel tucked cleanly inside Ø23.8mm chalice.
    """
    r_offset = 3.6 if is_outer else 0.0
    length = 47.0 if is_outer else 44.0
    max_half_w = 10.6 if is_outer else 9.2
    shell_t = 0.90

    sections = []
    n_sec = 7
    for idx in range(n_sec):
        s = idx / float(n_sec - 1)
        tilt = math.radians(22.5 + (3.2 if is_outer else 0.0))
        bow = 4.0 * math.sin(math.pi * (s ** 0.9)) - 1.3 * (s ** 2.2)
        xc = R_PIVOT + 1.6 + r_offset + s * length * math.sin(tilt) + bow * math.cos(tilt)
        zc = Z_PIVOT + (5.0 if is_outer else 4.4) + s * length * math.cos(tilt) - bow * math.sin(tilt)

        hw = max(0.75, max_half_w * (math.sin(math.pi * (s ** 0.72)) ** 0.88))
        cup = (3.2 if is_outer else 2.8) * math.sin(math.pi * s) * (hw / max_half_w)
        thk = shell_t * (1.15 - 0.35 * s)

        ys = [-hw, -0.52 * hw, 0.0, 0.52 * hw, hw]
        outer_pts, inner_pts = [], []
        for y in ys:
            yn = y / hw
            dx_cup = -cup * (yn * yn)
            outer_pts.append(App.Vector(xc + dx_cup + thk * 0.5, y, zc))
            inner_pts.append(App.Vector(xc + dx_cup - thk * 0.5, y, zc))
        ring = outer_pts + list(reversed(inner_pts[1:-1])) + [outer_pts[0]]
        sections.append(Part.makePolygon(ring))

    blade = Part.makeLoft(sections, True, False)

    # Slim concealed neck connecting blade base to pivot pin (2.70mm wide -> clears +/-1.75mm cheeks!)
    neck_pts = [
        App.Vector(R_PIVOT - 0.8, -1.35, Z_PIVOT - 0.8),
        App.Vector(R_PIVOT + 2.0 + r_offset, -1.35, Z_PIVOT + 3.6),
        App.Vector(R_PIVOT + 2.5 + r_offset, -1.35, Z_PIVOT + 5.2),
        App.Vector(R_PIVOT + 0.8 + r_offset, -1.35, Z_PIVOT + 5.2),
        App.Vector(R_PIVOT - 0.8, -1.35, Z_PIVOT + 0.8),
        App.Vector(R_PIVOT - 0.8, -1.35, Z_PIVOT - 0.8),
    ]
    neck = Part.Face(Part.makePolygon(neck_pts)).extrude(App.Vector(0.0, 2.70, 0.0))

    # Integral Ø1.80mm pivot pin snapping straight down into chalice cheeks (clears R=10.30 bowl wall!)
    pivot_pin = Part.makeCylinder(
        PIN_DIA / 2.0, 5.40, App.Vector(R_PIVOT, -2.70, Z_PIVOT), App.Vector(0.0, 1.0, 0.0)
    )

    # Slender inward cam arm (1.10mm tall, 1.25mm wide) + Ø1.36mm cam pin at R_CAM0 = 4.00
    cam_arm = Part.makeBox(
        L_CAM + 0.3, 1.24, 1.08, App.Vector(R_CAM0, -0.62, Z_PIVOT - 0.54)
    )
    cam_pin = Part.makeCylinder(
        CAM_PIN_DIA / 2.0, 1.48, App.Vector(R_CAM0, -0.74, Z_PIVOT), App.Vector(0.0, 1.0, 0.0)
    )

    petal = blade.fuse(neck).fuse(pivot_pin).fuse(cam_arm).fuse(cam_pin)
    assert petal.isValid(), f"petal(outer={is_outer}) invalid!"
    return petal


def build_stem_leaf_accent():
    """Optional sleek sculptural minimalist leaf pair friction-clipping onto the Ø6.0mm stem."""
    z0 = 110.0
    collar = Part.makeCylinder(4.3, 9.0, App.Vector(0.0, 0.0, z0))
    bore = Part.makeCylinder(STEM_COLLET_BORE / 2.0, 12.0, App.Vector(0.0, 0.0, z0 - 1.5))
    split = Part.makeBox(1.2, 6.0, 12.0, App.Vector(-0.6, 0.0, z0 - 1.5))
    body = collar.cut(bore).cut(split)

    for z_off, l_leaf, ang_deg in [(2.0, 38.0, 15.0), (5.0, 31.0, 195.0)]:
        secs = []
        for idx in range(6):
            s = idx / 5.0
            r = 3.8 + s * l_leaf * 0.76
            z = z0 + z_off + s * l_leaf * 0.65 - 4.2 * (s ** 2.3)
            hw = max(0.55, 6.2 * math.sin(math.pi * (s ** 0.72)))
            thk = 1.05 - 0.35 * s
            pts = [
                App.Vector(r, -hw, z + 0.9 * (hw / 6.2)),
                App.Vector(r, 0.0, z - 0.2),
                App.Vector(r, hw, z + 0.9 * (hw / 6.2)),
                App.Vector(r, 0.0, z - thk),
                App.Vector(r, -hw, z + 0.9 * (hw / 6.2)),
            ]
            secs.append(Part.makePolygon(pts))
        leaf = Part.makeLoft(secs, True, False)
        leaf.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang_deg)
        body = body.fuse(leaf)

    assert body.isValid(), "stem_leaf_accent invalid!"
    return body


def petal_moved(shape, dz, psi_deg):
    """Exact rigid-body kinematic transform of a petal at push-wire displacement dz and azimuth psi."""
    alpha_deg = math.degrees(math.asin(max(-1.0, min(1.0, dz / L_CAM))))
    s = shape.copy()
    s.rotate(App.Vector(R_PIVOT, 0.0, Z_PIVOT), App.Vector(0.0, 1.0, 0.0), alpha_deg)
    if psi_deg != 0.0:
        s.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(0.0, 0.0, 1.0), psi_deg)
    return s


def cam_rotated(shape, dz, cam_center):
    """Rotate barrel cam by -phi so the track point Z(phi) = Z_CAM_MID + dz meets the +X follower pin."""
    phi_deg = math.degrees(math.asin(max(-1.0, min(1.0, dz / DZ_MAX))))
    s = shape.copy()
    s.rotate(cam_center, App.Vector(0.0, 0.0, 1.0), -phi_deg)
    return s


def shifted(shape, dz):
    s = shape.copy()
    s.translate(App.Vector(0.0, 0.0, dz))
    return s


def export_stl(shape, path, deflection=0.04, single_solid=True):
    if single_solid:
        assert len(shape.Solids) == 1, f"Expected 1 solid for {path}, got {len(shape.Solids)}"
    mesh = MeshPart.meshFromShape(
        Shape=shape, LinearDeflection=deflection, AngularDeflection=0.16, Relative=False
    )
    assert mesh.isSolid() and not mesh.hasNonManifolds(), f"Non-watertight mesh detected: {path}"
    mesh.write(path)
    return mesh.CountFacets


def shape_to_tris(shape, deflection=0.07):
    mesh = MeshPart.meshFromShape(
        Shape=shape, LinearDeflection=deflection, AngularDeflection=0.20, Relative=False
    )
    pts, fcs = mesh.Topology
    v = np.array([[p.x, p.y, p.z] for p in pts])
    f = np.array(fcs)
    tris = v[f]
    e1 = tris[:, 1] - tris[:, 0]
    e2 = tris[:, 2] - tris[:, 0]
    n = np.cross(e1, e2)
    n_len = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.divide(n, np.maximum(n_len, 1e-9))
    return tris, n


def render_scene(ax, part_specs, elev_deg, azim_deg, title):
    el, az = math.radians(elev_deg), math.radians(azim_deg)
    cam_dir = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    fwd = -cam_dir
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(fwd, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    up /= np.linalg.norm(up)

    all_t, all_n, all_rgb = [], [], []
    for tris, normals, color_fn in part_specs:
        if len(tris) == 0:
            continue
        facing = (normals @ cam_dir) > -0.05
        tv, nv = tris[facing], normals[facing]
        if len(tv) == 0:
            continue
        cv = tv.mean(axis=1)
        all_t.append(tv)
        all_n.append(nv)
        all_rgb.append(color_fn(cv))

    t_vis = np.concatenate(all_t, axis=0)
    n_vis = np.concatenate(all_n, axis=0)
    base_rgb = np.concatenate(all_rgb, axis=0)

    order = np.argsort(t_vis.mean(axis=1) @ cam_dir)
    t_vis, n_vis, base_rgb = t_vis[order], n_vis[order], base_rgb[order]

    px, py = t_vis @ right, t_vis @ up
    polys = np.stack([px, py], axis=-1)

    l_key = cam_dir * 0.55 + right * 0.48 + up * 0.62
    l_key /= np.linalg.norm(l_key)
    l_fill = cam_dir * 0.62 - right * 0.52 + up * 0.22
    l_fill /= np.linalg.norm(l_fill)
    d1 = np.clip(n_vis @ l_key, 0.0, 1.0)
    d2 = np.clip(n_vis @ l_fill, 0.0, 1.0)
    rim = np.clip(1.0 - np.abs(n_vis @ cam_dir), 0.0, 1.0) ** 2.4

    shade = 0.34 + 0.48 * d1[:, None] + 0.22 * d2[:, None] + 0.12 * rim[:, None]
    fc = np.clip(base_rgb * shade, 0.0, 1.0)
    ax.add_collection(PolyCollection(polys, facecolors=fc, edgecolors="none", antialiased=False))

    pad = 8.0
    ax.set_xlim(px.min() - pad, px.max() + pad)
    ax.set_ylim(py.min() - pad, py.max() + pad)
    ax.set_aspect("equal")
    ax.set_facecolor("#F1F3F5")
    ax.set_title(title, fontsize=10.2, fontweight="bold", color="#111827", pad=8)
    ax.axis("off")


def main():
    print("Building BloomCore v3 Slim Lotus (Atelier Line)...")
    vessel = build_vessel_atelier()
    puck1a = build_puck1_usbc_ballast()
    puck1b = build_puck1_battery_lipo()
    puck2 = build_puck2_electronics_tray()
    p3_dict = build_puck3_system()
    puck3 = p3_dict["puck3"]
    sled_a = p3_dict["sled_28byj48"]
    cam_a = p3_dict["cam_28byj48"]
    sled_b = p3_dict["sled_mg90s"]
    carriage = p3_dict["push_carriage"]
    cam_center = p3_dict["cam_center"]
    lid = build_pebble_tray_lid()
    calyx, piston, dome = build_calyx_and_piston()
    petal_in = build_sculpted_petal(is_outer=False)
    petal_out = build_sculpted_petal(is_outer=True)
    leaf_accent = build_stem_leaf_accent()

    stem_tube = Part.makeCylinder(STEM_OD / 2.0, STEM_Z1 - STEM_Z0, App.Vector(0, 0, STEM_Z0)).cut(
        Part.makeCylinder(STEM_ID / 2.0, STEM_Z1 - STEM_Z0 + 2.0, App.Vector(0, 0, STEM_Z0 - 1.0))
    )
    push_wire = Part.makeCylinder(WIRE_DIA / 2.0, 170.5 - 50.5, App.Vector(0, 0, 50.5))

    # ==========================================================================
    # MANDATORY MULTI-POSE OPENCASCADE COLLISION VERIFICATION (0.0000 mm^3!)
    # ==========================================================================
    print("\n--- Running OpenCASCADE Boolean Interference Checks ---")
    static_pairs = [
        ("vessel ^ puck1_usbc", vessel, puck1a),
        ("vessel ^ puck1_lipo", vessel, puck1b),
        ("vessel ^ puck2", vessel, puck2),
        ("vessel ^ puck3", vessel, puck3),
        ("vessel ^ lid", vessel, lid),
        ("puck1_usbc ^ puck2", puck1a, puck2),
        ("puck1_lipo ^ puck2", puck1b, puck2),
        ("puck2 ^ puck3", puck2, puck3),
        ("puck3 ^ sled_28byj48", puck3, sled_a),
        ("puck3 ^ sled_mg90s", puck3, sled_b),
        ("puck3 ^ lid", puck3, lid),
        ("sled_28byj48 ^ ref_28byj", sled_a, p3_dict["ref_28byj"]),
        ("puck3 ^ ref_28byj", puck3, p3_dict["ref_28byj"]),
        ("lid ^ ref_28byj", lid, p3_dict["ref_28byj"]),
        ("cam_28byj48 ^ puck3", cam_a, puck3),
        ("cam_28byj48 ^ lid", cam_a, lid),
        ("puck2 ^ ref_esp32", puck2, p3_dict["ref_esp32"]),
        ("puck2 ^ ref_uln", puck2, p3_dict["ref_uln"]),
        ("puck1_lipo ^ ref_lipo", puck1b, p3_dict["ref_lipo"]),
        ("lid ^ stem_tube", lid, stem_tube),
        ("calyx ^ stem_tube", calyx, stem_tube),
        ("leaf_accent ^ stem_tube", leaf_accent, stem_tube),
    ]
    for label, a, b in static_pairs:
        ov = a.common(b).Volume
        print(f"  [Static] {label:28s} = {ov:.4f} mm^3")
        assert ov < 1e-4, f"STATIC COLLISION in {label}: {ov:.4f} mm^3"

    # Kinematic sweep across 5 poses: dz in [-2.50, -1.25, 0.00, +1.25, +2.50] mm
    for dz in (-2.50, -1.25, 0.00, 1.25, 2.50):
        carr_d = shifted(carriage, dz)
        cam_d = cam_rotated(cam_a, dz, cam_center)
        pist_d = shifted(piston, dz)
        dome_d = shifted(dome, dz)
        pi0 = petal_moved(petal_in, dz, 0.0)
        po1 = petal_moved(petal_out, dz, 60.0)
        pi2 = petal_moved(petal_in, dz, 120.0)

        kin_pairs = [
            ("carriage ^ puck3", carr_d, puck3),
            ("carriage ^ lid", carr_d, lid),
            ("carriage ^ ref_28byj", carr_d, p3_dict["ref_28byj"]),
            ("carriage ^ cam_rot", carr_d, cam_d),
            ("piston ^ calyx", pist_d, calyx),
            ("dome ^ calyx", dome_d, calyx),
            ("petal_in0 ^ calyx", pi0, calyx),
            ("petal_out60 ^ calyx", po1, calyx),
            ("petal_in0 ^ petal_out60", pi0, po1),
            ("petal_in0 ^ petal_in120", pi0, pi2),
            ("petal_in0 ^ piston", pi0, pist_d),
            ("petal_in0 ^ dome", pi0, dome_d),
        ]
        for label, a, b in kin_pairs:
            ov = a.common(b).Volume
            if ov >= 1e-4:
                print(f"  [FAIL dz={dz:+5.2f}] {label} = {ov:.4f} mm^3")
            assert ov < 1e-4, f"KINEMATIC COLLISION at dz={dz:+.2f} in {label}: {ov:.4f} mm^3"
        print(f"  [Pose dz={dz:+5.2f} mm] ALL {len(kin_pairs)} checks = 0.0000 mm^3 PASS")

    # ==========================================================================
    # EXPORT INDIVIDUAL STLs, MASTER model.stl & NATIVE model.FCStd
    # ==========================================================================
    print("\n--- Exporting Watertight Print-Ready STLs & model.FCStd ---")
    part_catalog = [
        ("vessel_atelier.stl", vessel, 0.04),
        ("puck1_usbc_ballast.stl", puck1a, 0.04),
        ("puck1_battery_lipo.stl", puck1b, 0.04),
        ("puck2_electronics_tray.stl", puck2, 0.04),
        ("puck3_mech_cartridge.stl", puck3, 0.04),
        ("sled_28byj48.stl", sled_a, 0.04),
        ("cam_28byj48.stl", cam_a, 0.03),
        ("sled_mg90s.stl", sled_b, 0.04),
        ("push_carriage.stl", carriage, 0.03),
        ("pebble_tray_lid.stl", lid, 0.04),
        ("calyx_chalice.stl", calyx, 0.03),
        ("led_piston.stl", piston, 0.03),
        ("diffuser_dome.stl", dome, 0.03),
        ("petal_inner.stl", petal_in, 0.03),
        ("petal_outer.stl", petal_out, 0.03),
        ("stem_leaf_accent.stl", leaf_accent, 0.03),
    ]
    for fname, shp, defl in part_catalog:
        tris = export_stl(shp, os.path.join(PROJECT_DIR, fname), deflection=defl)
        bb = shp.BoundBox
        print(
            f"  {fname:28s} | {bb.XLength:6.2f} x {bb.YLength:6.2f} x {bb.ZLength:6.2f} mm | "
            f"Vol={shp.Volume:9.1f} mm^3 | Tris={tris}"
        )

    dz_asm = +2.50
    asm_shapes = [
        ("Vessel_Atelier", vessel),
        ("Puck1_USBC_Ballast", puck1a),
        ("Puck2_Electronics_Tray", puck2),
        ("Puck3_Mech_Cartridge", puck3),
        ("Sled_28BYJ48", sled_a),
        ("Cam_28BYJ48", cam_rotated(cam_a, dz_asm, cam_center)),
        ("Push_Carriage", shifted(carriage, dz_asm)),
        ("Pebble_Tray_Lid", lid),
        ("Stem_Tube_6mm_Ref", stem_tube),
        ("Stem_Leaf_Accent", leaf_accent),
        ("Calyx_Chalice", calyx),
        ("LED_Piston", shifted(piston, dz_asm)),
        ("Diffuser_Dome", shifted(dome, dz_asm)),
    ]
    for k in range(3):
        asm_shapes.append((f"Petal_Inner_{k}", petal_moved(petal_in, dz_asm, k * 120.0)))
        asm_shapes.append((f"Petal_Outer_{k}", petal_moved(petal_out, dz_asm, k * 120.0 + 60.0)))

    doc = App.newDocument("BloomCoreV3SlimLotus")
    for name, shp in asm_shapes:
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shp
    for alt_name, alt_shp in [("Alt_Puck1_Battery_LiPo", puck1b), ("Alt_Sled_MG90S", sled_b)]:
        obj = doc.addObject("Part::Feature", alt_name)
        obj.Shape = alt_shp
    doc.recompute()
    doc.saveAs(os.path.join(PROJECT_DIR, "model.FCStd"))

    export_stl(
        Part.Compound([s for _, s in asm_shapes]),
        os.path.join(PROJECT_DIR, "model.stl"),
        deflection=0.05,
        single_solid=False,
    )

    # ==========================================================================
    # RENDER 4-PANEL STUDIO & X-RAY DIAGNOSTIC SHEET
    # ==========================================================================
    print("\n--- Rendering 4-Panel Diagnostic Preview ---")
    t_ves, n_ves = shape_to_tris(vessel, 0.06)
    t_p1a, n_p1a = shape_to_tris(puck1a, 0.08)
    t_p2, n_p2 = shape_to_tris(puck2, 0.08)
    t_p3, n_p3 = shape_to_tris(puck3, 0.08)
    t_sa, n_sa = shape_to_tris(sled_a, 0.08)
    t_lid, n_lid = shape_to_tris(lid, 0.06)
    t_stem, n_stem = shape_to_tris(stem_tube, 0.06)
    t_leaf, n_leaf = shape_to_tris(leaf_accent, 0.06)
    t_cal, n_cal = shape_to_tris(calyx, 0.05)
    t_ref_m, n_ref_m = shape_to_tris(p3_dict["ref_28byj"], 0.08)
    t_ref_e, n_ref_e = shape_to_tris(p3_dict["ref_esp32"], 0.08)
    t_ref_u, n_ref_u = shape_to_tris(p3_dict["ref_uln"], 0.08)

    c_stone = lambda cv: np.tile(np.array([0.87, 0.82, 0.75]), (len(cv), 1))
    c_pebble = lambda cv: np.tile(np.array([0.36, 0.35, 0.34]), (len(cv), 1))
    c_carbon = lambda cv: np.tile(np.array([0.18, 0.20, 0.22]), (len(cv), 1))
    c_sage = lambda cv: np.tile(np.array([0.29, 0.42, 0.34]), (len(cv), 1))
    c_puck_dark = lambda cv: np.tile(np.array([0.26, 0.30, 0.36]), (len(cv), 1))
    c_puck_mid = lambda cv: np.tile(np.array([0.46, 0.54, 0.62]), (len(cv), 1))
    c_brass = lambda cv: np.tile(np.array([0.82, 0.68, 0.34]), (len(cv), 1))
    c_motor = lambda cv: np.tile(np.array([0.72, 0.75, 0.79]), (len(cv), 1))
    c_pcb = lambda cv: np.tile(np.array([0.16, 0.48, 0.36]), (len(cv), 1))
    c_wire = lambda cv: np.tile(np.array([0.85, 0.87, 0.90]), (len(cv), 1))

    def c_glow(cv):
        zn = np.clip((cv[:, 2] - 173.0) / 10.0, 0.0, 1.0)[:, None]
        return np.array([1.00, 0.84, 0.48]) * (1.0 - zn) + np.array([1.00, 0.96, 0.82]) * zn

    def c_petal_in(cv):
        zn = np.clip((cv[:, 2] - 172.0) / 45.0, 0.0, 1.0)[:, None]
        return np.array([1.00, 0.92, 0.78]) * (1.0 - zn) + np.array([0.98, 0.97, 0.94]) * zn

    def c_petal_out(cv):
        zn = np.clip((cv[:, 2] - 172.0) / 47.0, 0.0, 1.0)[:, None]
        return np.array([0.98, 0.88, 0.76]) * (1.0 - zn) + np.array([0.95, 0.93, 0.89]) * zn

    def make_scene(dz, cutaway=False):
        t_car, n_car = shape_to_tris(shifted(carriage, dz), 0.06)
        t_cam, n_cam = shape_to_tris(cam_rotated(cam_a, dz, cam_center), 0.06)
        t_pis, n_pis = shape_to_tris(shifted(piston, dz), 0.05)
        t_dom, n_dom = shape_to_tris(shifted(dome, dz), 0.05)
        t_wir, n_wir = shape_to_tris(shifted(push_wire, dz), 0.06)

        specs = []
        if cutaway:
            for (tt, nn, cf) in [
                (t_ves, n_ves, c_stone),
                (t_p1a, n_p1a, c_puck_dark),
                (t_p2, n_p2, c_puck_mid),
                (t_p3, n_p3, c_puck_dark),
                (t_lid, n_lid, c_pebble),
                (t_stem, n_stem, c_carbon),
                (t_cal, n_cal, c_sage),
            ]:
                mask = tt[:, :, 1].mean(axis=1) > -1.0
                specs.append((tt[mask], nn[mask], cf))
            specs.extend([
                (t_sa, n_sa, c_brass),
                (t_cam, n_cam, c_brass),
                (t_car, n_car, c_brass),
                (t_ref_m, n_ref_m, c_motor),
                (t_ref_e, n_ref_e, c_pcb),
                (t_ref_u, n_ref_u, c_pcb),
                (t_wir, n_wir, c_wire),
                (t_pis, n_pis, c_brass),
                (t_dom, n_dom, c_glow),
            ])
        else:
            specs.extend([
                (t_ves, n_ves, c_stone),
                (t_lid, n_lid, c_pebble),
                (t_stem, n_stem, c_carbon),
                (t_leaf, n_leaf, c_sage),
                (t_cal, n_cal, c_sage),
                (t_dom, n_dom, c_glow),
            ])

        for k in range(3):
            tpi, npi = shape_to_tris(petal_moved(petal_in, dz, k * 120.0), 0.05)
            specs.append((tpi, npi, c_petal_in))
            psi_o = k * 120.0 + 60.0
            if cutaway and psi_o == 300.0:
                continue
            tpo, npo = shape_to_tris(petal_moved(petal_out, dz, psi_o), 0.05)
            specs.append((tpo, npo, c_petal_out))
        return specs

    fig, axes = plt.subplots(2, 2, figsize=(14.0, 13.5), dpi=150, facecolor="#F8FAFC")
    fig.suptitle(
        "BloomCore v3 — Atelier Slim Lotus (Ø76-81mm Stoneware Vessel · Ø6mm Carbon/Brass Stem · Ø24.4mm Smooth Chalice)\n"
        "43% Smaller Desk Footprint | Whisper-Quiet 28BYJ-48 Helical Cam | Dual USB-C/LiPo Puck | 0.0000 mm³ Interference",
        fontsize=11.8, fontweight="bold", color="#111827", y=0.97,
    )
    render_scene(
        axes[0, 0], make_scene(dz=-2.50, cutaway=False), 14.0, -78.0,
        "1. Daytime / Sleep State (dz = -2.50 mm):\nTight Sculptural Alabaster Bud + Seamless Stoneware Vessel",
    )
    render_scene(
        axes[0, 1], make_scene(dz=+2.50, cutaway=False), 14.0, -78.0,
        "2. Night-Lamp / Thriving Bloom (dz = +2.50 mm):\n60° Backlit Petal Sweep + Warm 2400K Pearl Core",
    )
    render_scene(
        axes[1, 0], make_scene(dz=+2.50, cutaway=False), 34.0, -64.0,
        "3. Studio 3/4 Gallery View (Zero Exposed Mechanisms):\n0.2mm-Nozzle Frosted Petals + Hidden Wall Touch Dimple",
    )
    render_scene(
        axes[1, 1], make_scene(dz=+1.25, cutaway=True), 14.0, -86.0,
        "4. Cutaway 3-Puck X-Ray (dz = +1.25 mm):\nBallast/LiPo -> ESP32/ULN2003 -> 28BYJ-48 Cam -> Ø1mm Rod",
    )

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.93])
    out_png = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
    plt.savefig(out_png, dpi=150)
    print("Saved master BloomCore v3 Slim Lotus preview:", out_png)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc(file=sys.stdout)
        sys.exit(1)
