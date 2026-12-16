#!/usr/bin/env python3
"""Parametric FreeCAD generator & Bambu Lab A1 .3mf packager for Paper Crimper Roller.

Low-profile, zero-hardware, zero-support mechanical paper crimper designed for
making crisp zig-zag crinkle paper (Method A) from regular 80 gsm A4 paper
(half-A4 sheets at 105 mm width or bundles of pre-cut 3-5 mm paper strips).

Key Features:
- 112.0 mm active crimping width (fits half-A4 = 105 mm with 3.5 mm side margin).
- Z=12 rounded-V corrugation rollers (D_p=24.0 mm, 6.28 mm crinkle pitch,
  R0.60 mm tips into R0.72 mm valleys -> crisp crease without tearing 80 gsm paper).
- Self-locking 45-deg tower rubber-band hooks + flush floating top pressure yokes
  (loop 2 standard office rubber bands to apply steady creasing force while
  floating freely for 1-4 layers of paper and absorbing FDM tolerances).
- Flat-printed horizontal hex axles (continuous XY filament strands carry crank
  torque with zero layer-line shear risk) + snap C-clips.
- Hollow H-frame baseplate & 2.4 mm 45-deg thin-shell feed ramp (55.6 mm total
  assembled height, ~113 g PLA total, single Bambu Lab A1 plate).
- Side-mounted subtractive Maker's Mark (20 mm wide, 0.45 mm deep) on the lower
  left outer tower wall via ~/playground/3d/tools/maker_mark.py.

Usage:
    python3 design.py
"""

import math
import os
import shutil
import subprocess
import sys
import tempfile

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.expanduser("~/playground/3d/tools")

for _p in ("/usr/lib/freecad-python3/lib", "/usr/lib/freecad/lib", TOOLS_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.append(_p)

import FreeCAD as App
import Mesh
import Part
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon as SPoly

import bambu_3mf_packager as pkg
from maker_mark import apply_maker_mark

# ==============================================================================
# PARAMETRIC DESIGN CONSTANTS (Bambu Lab A1: 0.40 mm nozzle, 0.42 mm line width)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_W = 0.42

# Clearances & Tolerances
FIT_CLEAR = 0.20          # Sliding clearance per side (axle journal in tower U-slot)
HEX_CLEAR = 0.22          # Slip-fit clearance across flats (hex axle in roller/crank bore)
AXIAL_CLEAR = 0.35        # End-play between roller rubbing collar and inner tower wall

# Compact Corrugation Roller Parameters (Z=12, 6.28 mm circular crinkle pitch)
NUM_TEETH = 12            # Circular pitch = pi * 24.0 / 12 = 6.283 mm
PITCH_R = 12.0            # Pitch radius -> nominal center distance = 24.00 mm
TOOTH_ADDENDUM = 1.45     # Peak radius R_tip = 13.45 mm (OD = 26.90 mm)
TOOTH_DEDENDUM = 1.70     # Root radius R_root = 10.30 mm (extra 0.25 mm pocket depth)
TIP_FILLET_R = 0.60       # Rounded nose radius (sharp permanent crease, never cuts/tears)
ROOT_FILLET_R = 0.72      # Root valley radius hugging 0.10 mm paper around R0.60 tip
CENTER_DIST_MIN = 23.85   # Hard-stop min center distance (~0.07-0.10 mm empty clearance)

ROLLER_ACTIVE_W = 112.0   # Fits half-A4 (105 mm) with 3.5 mm margin per side
COLLAR_T = 1.40           # Smooth rubbing shoulder on each end so teeth never touch frame
COLLAR_R = 9.40           # Below root radius (10.30 mm)
ROLLER_TOTAL_W = ROLLER_ACTIVE_W + 2.0 * COLLAR_T  # 114.80 mm

# Flat-Printed Horizontal Hex Axles (zero layer-line shear under crank torque)
HEX_AF = 8.0              # Across-flats hex drive shaft (mm)
HEX_BORE_AF = HEX_AF + 2.0 * HEX_CLEAR  # 8.44 mm across-flats bore in roller & crank
JOURNAL_D = 8.0           # Cylindrical bearing journals at axle ends
JOURNAL_R = JOURNAL_D / 2.0
PRINT_FLAT = 0.35         # Bottom flat slice for 100% support-free horizontal printing

# Low-Profile Hollow H-Frame Base
WALL_T = 13 * LINE_W      # 5.46 mm rigid bearing towers
SHELL_T = 6 * LINE_W      # 2.52 mm thin-shell feed lip & skirts
INNER_SPAN = ROLLER_TOTAL_W + 2.0 * AXIAL_CLEAR  # 115.50 mm
FRAME_W = INNER_SPAN + 2.0 * WALL_T              # 126.42 mm
FRAME_D = 60.0            # Front-to-back desk footprint (Y: -30..+30 mm)
BASE_T = 3.20             # Open-center H-frame flat baseplate
Z_LOW = 16.80             # Lower roller axis (bottom tooth at Z=3.35 mm > BASE_T)
Z_HIGH = Z_LOW + CENTER_DIST_MIN  # 40.65 mm upper roller nominal closed-mesh axis
SLOT_W = JOURNAL_D + 2.0 * FIT_CLEAR  # 8.40 mm U-slot width (slot bottom at Z=12.60 mm)
TOP_FLOAT = 2.40          # Upward vertical float headroom for multi-strip bundles
TOWER_H = 50.00           # Compact upright bearing tower height
TOWER_D = 44.0            # Main upright tower front-to-back span (Y: -22..+22 mm)

# Floating Top Pressure Yokes & Self-Locking 45-deg Rubber-Band Hook Notches
YOKE_CAP_H = 5.60         # Total assembled height = 50.0 + 5.6 = 55.6 mm
RB_NOTCH_Z_ENTRY = 21.5   # 45-deg upward-inward rubber-band hook notch entry height
RB_NOTCH_DEPTH = 3.8      # Inward pocket depth (self-locks band under upward pull)
RB_NOTCH_H = 3.6          # Vertical mouth height for easy band hooking

# Hardware-Free Snap Retention & Ergonomic Crank
GROOVE_D = 6.50
GROOVE_W = 2.20
CLIP_T = 1.80
CRANK_OFFSET = 3.30       # Clears tower outer face + wrapped rubber band + idler head
CRANK_TANG_L = 11.0
CRANK_THROW = 30.0        # Bottom dead center = 40.65 - 30.0 - 7.0 = +3.65 mm above desk
CRANK_ARM_T = 5.20
KNOB_R = 7.00
KNOB_H = 18.00


# ==============================================================================
# 1. PARAMETRIC GEOMETRY BUILDERS
# ==============================================================================
def build_tooth_profile_2d():
    """Exact analytical tangent-arc rounded-V corrugation gear cross-section."""
    pitch_ang = 2.0 * math.pi / NUM_TEETH
    r_tip = PITCH_R + TOOTH_ADDENDUM
    r_root = PITCH_R - TOOTH_DEDENDUM
    ct_r = r_tip - TIP_FILLET_R
    cv_r = r_root + ROOT_FILLET_R

    def internal_tangent_angle(c1, r1, c2, r2, side):
        dx = c2[0] - c1[0]
        dy = c2[1] - c1[1]
        dist = math.hypot(dx, dy)
        base = math.atan2(dy, dx)
        ratio = (r1 + r2) / dist
        assert ratio < 0.999, f"Tooth circles overlap: ratio={ratio:.4f}"
        return base + side * math.acos(ratio)

    pts = []
    n_arc = 10
    for i in range(NUM_TEETH):
        th_c = i * pitch_ang
        th_v = (i + 0.5) * pitch_ang
        th_vp = (i - 0.5) * pitch_ang
        th_cn = (i + 1) * pitch_ang

        ct = (ct_r * math.cos(th_c), ct_r * math.sin(th_c))
        cv = (cv_r * math.cos(th_v), cv_r * math.sin(th_v))
        cvp = (cv_r * math.cos(th_vp), cv_r * math.sin(th_vp))
        ctn = (ct_r * math.cos(th_cn), ct_r * math.sin(th_cn))

        n_ccw = internal_tangent_angle(ct, TIP_FILLET_R, cv, ROOT_FILLET_R, -1.0)
        n_cw = internal_tangent_angle(ct, TIP_FILLET_R, cvp, ROOT_FILLET_R, +1.0)

        a0, a1 = n_cw, n_ccw
        while a1 < a0:
            a1 += 2.0 * math.pi
        for k in range(n_arc + 1):
            a = a0 + (a1 - a0) * (k / n_arc)
            pts.append((ct[0] + TIP_FILLET_R * math.cos(a), ct[1] + TIP_FILLET_R * math.sin(a)))

        n_next_cw = internal_tangent_angle(ctn, TIP_FILLET_R, cv, ROOT_FILLET_R, +1.0)
        v0, v1 = n_ccw + math.pi, n_next_cw + math.pi
        while v1 > v0:
            v1 -= 2.0 * math.pi
        for k in range(n_arc + 1):
            a = v0 + (v1 - v0) * (k / n_arc)
            pts.append((cv[0] + ROOT_FILLET_R * math.cos(a), cv[1] + ROOT_FILLET_R * math.sin(a)))

    poly = SPoly(pts)
    assert poly.is_valid, "Invalid tooth profile polygon"
    return poly


def _shapely_to_face(poly):
    pts = [App.Vector(float(x), float(y), 0.0) for x, y in poly.exterior.coords]
    if (pts[0] - pts[-1]).Length > 1e-6:
        pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts))


def _hex_wire(af, z=0.0):
    r_corner = af / math.sqrt(3.0)
    pts = [
        App.Vector(
            r_corner * math.cos(math.radians(60 * k)),
            r_corner * math.sin(math.radians(60 * k)),
            z,
        )
        for k in range(6)
    ]
    pts.append(pts[0])
    return Part.makePolygon(pts)


def build_roller(tooth_poly):
    """Build 1 vertical-print Z=12 crimper roller (Z = 0 .. ROLLER_TOTAL_W)."""
    gear_solid = _shapely_to_face(tooth_poly).extrude(App.Vector(0, 0, ROLLER_ACTIVE_W))
    gear_solid.translate(App.Vector(0, 0, COLLAR_T))

    bot_chamfer = Part.makeCone(COLLAR_R - 0.5, COLLAR_R, 0.5)
    bot_body = Part.makeCylinder(COLLAR_R, COLLAR_T - 0.5 + 0.25)
    bot_body.translate(App.Vector(0, 0, 0.5))

    top_body = Part.makeCylinder(COLLAR_R, COLLAR_T - 0.4 + 0.25)
    top_body.translate(App.Vector(0, 0, ROLLER_TOTAL_W - COLLAR_T - 0.25))
    top_chamfer = Part.makeCone(COLLAR_R, COLLAR_R - 0.4, 0.4)
    top_chamfer.translate(App.Vector(0, 0, ROLLER_TOTAL_W - 0.4))

    roller = gear_solid.fuse([bot_chamfer, bot_body, top_body, top_chamfer]).removeSplitter()
    hex_cut = Part.Face(_hex_wire(HEX_BORE_AF, z=-1.0)).extrude(App.Vector(0, 0, ROLLER_TOTAL_W + 2.0))
    roller = roller.cut(hex_cut)
    assert roller.isValid() and len(roller.Solids) == 1
    return roller


def build_axle(is_drive=False):
    """Build flat-printable Ø8.0 mm / 8.0 mm AF hex axle centered along X."""
    half_frame = FRAME_W / 2.0
    hex_len = ROLLER_TOTAL_W + 0.20

    hex_face = Part.Face(_hex_wire(HEX_AF, z=0.0))
    hex_face.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
    hex_bar = hex_face.extrude(App.Vector(hex_len, 0, 0))
    hex_bar.translate(App.Vector(-hex_len / 2.0, 0, 0))

    left_j_end = -(half_frame + 0.35 + GROOVE_W + 2.2)
    left_j_start = -(hex_len / 2.0 - 0.5)
    left_cyl = Part.makeCylinder(
        JOURNAL_R, left_j_start - left_j_end,
        App.Vector(left_j_end, 0, 0), App.Vector(1, 0, 0),
    )

    right_j_end = (half_frame + CRANK_OFFSET) if is_drive else (half_frame + 0.25)
    right_j_start = hex_len / 2.0 - 0.5
    right_cyl = Part.makeCylinder(
        JOURNAL_R, right_j_end - right_j_start,
        App.Vector(right_j_start, 0, 0), App.Vector(1, 0, 0),
    )

    parts = [hex_bar, left_cyl, right_cyl]
    if is_drive:
        tang_face = Part.Face(_hex_wire(HEX_AF, z=0.0))
        tang_face.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
        tang = tang_face.extrude(App.Vector(CRANK_TANG_L + 0.5, 0, 0))
        tang.translate(App.Vector(right_j_end - 0.5, 0, 0))
        parts.append(tang)
    else:
        # Low-profile integral right-side retention flange (1.6 mm thick -> clears crank)
        flange = Part.makeCylinder(
            JOURNAL_R + 1.3, 1.6,
            App.Vector(right_j_end - 0.2, 0, 0), App.Vector(1, 0, 0),
        )
        parts.append(flange)

    axle = parts[0].fuse(parts[1:]).removeSplitter()

    def cut_groove(shape, x_start):
        outer = Part.makeCylinder(JOURNAL_R + 2.0, GROOVE_W, App.Vector(x_start, 0, 0), App.Vector(1, 0, 0))
        inner = Part.makeCylinder(GROOVE_D / 2.0, GROOVE_W + 0.2, App.Vector(x_start - 0.1, 0, 0), App.Vector(1, 0, 0))
        return shape.cut(outer.cut(inner))

    axle = cut_groove(axle, -(half_frame + 0.35 + GROOVE_W))
    if is_drive:
        axle = cut_groove(axle, right_j_end + CRANK_ARM_T + 0.35)

    # Flat print face on bottom of horizontal shaft (zero supports)
    flat_z = -(JOURNAL_R - PRINT_FLAT)
    flat_cut = Part.makeBox(300.0, 30.0, 20.0, App.Vector(-150.0, -15.0, flat_z - 20.0))
    axle = axle.cut(flat_cut)
    assert axle.isValid() and len(axle.Solids) == 1
    return axle


def build_u_frame():
    """Build low-profile hollow H-Frame base with self-locking 45-deg rubber-band hooks & side Mark."""
    half_frame = FRAME_W / 2.0
    half_inner = INNER_SPAN / 2.0
    half_d = FRAME_D / 2.0  # 30.0 mm

    # 1. Open-center H-Frame Baseplate (saves ~55% base plastic & lets bottom roller nest low)
    front_bar = Part.makeBox(FRAME_W, 13.0, BASE_T, App.Vector(-half_frame, -half_d, 0.0))
    rear_bar = Part.makeBox(FRAME_W, 13.0, BASE_T, App.Vector(-half_frame, half_d - 13.0, 0.0))
    left_run = Part.makeBox(WALL_T, FRAME_D, BASE_T, App.Vector(-half_frame, -half_d, 0.0))
    right_run = Part.makeBox(WALL_T, FRAME_D, BASE_T, App.Vector(half_frame - WALL_T, -half_d, 0.0))
    base = front_bar.fuse([rear_bar, left_run, right_run]).removeSplitter()

    # 2. Bearing Towers with Self-Locking 45-deg Inward-Upward Rubber-Band Hook Notches
    def make_tower(x0):
        # Continuous 56 x 12 mm lower plinth for clean side Maker's Mark engraving
        plinth = Part.makeBox(WALL_T, 56.0, 12.0 - BASE_T + 0.2, App.Vector(x0, -28.0, BASE_T - 0.2))
        tower = Part.makeBox(WALL_T, TOWER_D, TOWER_H - BASE_T + 0.2, App.Vector(x0, -TOWER_D / 2.0, BASE_T - 0.2))

        pts_f = [
            App.Vector(x0, -half_d, BASE_T - 0.2),
            App.Vector(x0, -TOWER_D / 2.0 + 0.2, BASE_T - 0.2),
            App.Vector(x0, -TOWER_D / 2.0 + 0.2, 20.0),
            App.Vector(x0, -half_d, 11.5),
            App.Vector(x0, -half_d, BASE_T - 0.2),
        ]
        f_butt = Part.Face(Part.makePolygon(pts_f)).extrude(App.Vector(WALL_T, 0, 0))
        pts_b = [
            App.Vector(x0, half_d, BASE_T - 0.2),
            App.Vector(x0, TOWER_D / 2.0 - 0.2, BASE_T - 0.2),
            App.Vector(x0, TOWER_D / 2.0 - 0.2, 20.0),
            App.Vector(x0, half_d, 11.5),
            App.Vector(x0, half_d, BASE_T - 0.2),
        ]
        b_butt = Part.Face(Part.makePolygon(pts_b)).extrude(App.Vector(WALL_T, 0, 0))
        t_all = tower.fuse([plinth, f_butt, b_butt]).removeSplitter()

        # Cut drop-in open-top U-slot centered at Y=0, bottom semicircle at Z=Z_LOW
        slot_cyl = Part.makeCylinder(
            SLOT_W / 2.0, WALL_T + 2.0,
            App.Vector(x0 - 1.0, 0.0, Z_LOW), App.Vector(1, 0, 0),
        )
        slot_rect = Part.makeBox(
            WALL_T + 2.0, SLOT_W, TOWER_H - Z_LOW + 2.0,
            App.Vector(x0 - 1.0, -SLOT_W / 2.0, Z_LOW),
        )
        t_all = t_all.cut(slot_cyl.fuse(slot_rect))

        # Cut self-locking 45-deg upward-inward rubber-band hook notches on front & rear tower faces!
        # Because the band pulls UPWARD toward the top pressure yoke, it seats deeper into the
        # 45-deg upward-sloping apex and CANNOT slip off; both 45-deg walls print 100% support-free!
        for y_sign in (-1.0, +1.0):
            y_out = y_sign * (TOWER_D / 2.0 + 0.5)
            y_in = y_sign * (TOWER_D / 2.0 - RB_NOTCH_DEPTH)
            z0 = RB_NOTCH_Z_ENTRY
            dz = RB_NOTCH_DEPTH + 0.5  # exact 45-deg climb inward!
            notch_pts = [
                App.Vector(x0 - 1.0, y_out, z0),
                App.Vector(x0 - 1.0, y_in, z0 + dz),
                App.Vector(x0 - 1.0, y_in, z0 + dz + RB_NOTCH_H),
                App.Vector(x0 - 1.0, y_out, z0 + RB_NOTCH_H),
                App.Vector(x0 - 1.0, y_out, z0),
            ]
            notch_cut = Part.Face(Part.makePolygon(notch_pts)).extrude(App.Vector(WALL_T + 2.0, 0, 0))
            t_all = t_all.cut(notch_cut)

        return t_all

    left_tower = make_tower(-half_frame)
    right_tower = make_tower(half_inner)

    # 3. Thin-Shell 45-deg Front Paper Feed Ramp (zero supports, ~60% less plastic than solid wedge)
    t_v = 3.4  # vertical thickness -> 2.40 mm perpendicular shell thickness at 45 deg
    ramp_shell = Part.Face(Part.makePolygon([
        App.Vector(-half_inner - 0.3, -half_d, 13.5),
        App.Vector(-half_inner - 0.3, -16.5, 27.0),
        App.Vector(-half_inner - 0.3, -16.5, 27.0 - t_v),
        App.Vector(-half_inner - 0.3, -half_d, 13.5 - t_v),
        App.Vector(-half_inner - 0.3, -half_d, 13.5),
    ])).extrude(App.Vector(INNER_SPAN + 0.6, 0, 0))

    front_wall = Part.makeBox(
        INNER_SPAN + 0.6, SHELL_T, 13.5 - BASE_T + 0.2,
        App.Vector(-half_inner - 0.3, -half_d, BASE_T - 0.2),
    )

    # Low side guide rails along the feed ramp (106.5 mm inner width for 105 mm half-A4)
    rail_w = 4.5
    rail_h = 3.0
    def make_rail(x_start):
        return Part.Face(Part.makePolygon([
            App.Vector(x_start, -half_d + 0.5, 13.0),
            App.Vector(x_start, -16.5, 26.5),
            App.Vector(x_start, -16.5, 26.5 + rail_h),
            App.Vector(x_start, -half_d + 0.5, 13.0 + rail_h),
            App.Vector(x_start, -half_d + 0.5, 13.0),
        ])).extrude(App.Vector(rail_w, 0, 0))

    rear_lip = Part.Face(Part.makePolygon([
        App.Vector(-half_inner - 0.3, 17.0, BASE_T - 0.2),
        App.Vector(-half_inner - 0.3, half_d, BASE_T - 0.2),
        App.Vector(-half_inner - 0.3, half_d, 6.0),
        App.Vector(-half_inner - 0.3, 17.0, 12.0),
        App.Vector(-half_inner - 0.3, 17.0, BASE_T - 0.2),
    ])).extrude(App.Vector(INNER_SPAN + 0.6, 0, 0))

    frame = base.fuse([
        left_tower, right_tower, front_wall, ramp_shell,
        make_rail(-half_inner - 0.2), make_rail(half_inner - rail_w + 0.2),
        rear_lip,
    ]).removeSplitter()

    # Apply Mandatory Maker's Mark (subtractive engraved, 20 mm wide x 7.85 mm tall, 0.45 mm deep)
    # on lower left outer tower wall (Z=1.18..9.03 mm -> 1.58 mm clear below lower C-clip!).
    frame = apply_maker_mark(
        frame,
        mode="subtractive",
        face="left",
        width_mm=20.0,
        depth_mm=0.45,
        offset_uv=(0.0, -19.9),
    )
    assert frame.isValid() and len(frame.Solids) == 1
    return frame


def build_pressure_yoke():
    """Build 1 compact flush floating top pressure yoke with top rubber-band channel."""
    tongue_w = SLOT_W - 0.30   # 8.10 mm (0.15 mm clearance per side inside 8.40 mm U-slot)
    yoke_x = WALL_T            # 5.46 mm flush with tower walls -> 360-deg crank clearance
    yoke_y = 22.0              # Overlaps tower top shoulders cleanly front & back

    cap = Part.makeBox(yoke_x, yoke_y, YOKE_CAP_H, App.Vector(-yoke_x / 2.0, -yoke_y / 2.0, TOWER_H))
    tongue_h = TOWER_H - Z_HIGH + 0.5
    tongue = Part.makeBox(
        yoke_x, tongue_w, tongue_h,
        App.Vector(-yoke_x / 2.0, -tongue_w / 2.0, Z_HIGH),
    )
    yoke = cap.fuse(tongue).removeSplitter()

    # Semicircular journal saddle cut at Z=Z_HIGH (R = JOURNAL_R + 0.25 = 4.25 mm)
    saddle = Part.makeCylinder(
        JOURNAL_R + 0.25, yoke_x + 4.0,
        App.Vector(-yoke_x / 2.0 - 2.0, 0.0, Z_HIGH), App.Vector(1, 0, 0),
    )
    yoke = yoke.cut(saddle)

    # Top rubber-band retention channel running along Y (3.2 mm wide x 2.0 mm deep)
    rb_slot = Part.makeBox(
        3.2, yoke_y + 2.0, 2.5,
        App.Vector(-1.6, -yoke_y / 2.0 - 1.0, TOWER_H + YOKE_CAP_H - 2.0),
    )
    yoke = yoke.cut(rb_slot)
    assert yoke.isValid() and len(yoke.Solids) == 1
    return yoke


def build_crank_arm():
    """Compact flat-printed crank arm (30 mm throw -> 2.5x leverage, +3.65 mm desk clearance)."""
    r_hub = 9.0
    r_tip = 6.5
    c1 = Part.makeCylinder(r_hub, CRANK_ARM_T)
    c2 = Part.makeCylinder(r_tip, CRANK_ARM_T, App.Vector(CRANK_THROW, 0, 0))
    web = Part.Face(Part.makePolygon([
        App.Vector(0, -r_hub, 0),
        App.Vector(CRANK_THROW, -r_tip, 0),
        App.Vector(CRANK_THROW, r_tip, 0),
        App.Vector(0, r_hub, 0),
        App.Vector(0, -r_hub, 0),
    ])).extrude(App.Vector(0, 0, CRANK_ARM_T))
    pin = Part.makeCylinder(3.8, 21.0, App.Vector(CRANK_THROW, 0, CRANK_ARM_T - 0.3))
    arm = c1.fuse([c2, web, pin]).removeSplitter()

    hex_cut = Part.Face(_hex_wire(HEX_BORE_AF, z=-1.0)).extrude(App.Vector(0, 0, CRANK_ARM_T + 2.0))
    arm = arm.cut(hex_cut)
    assert arm.isValid() and len(arm.Solids) == 1
    return arm


def build_crank_knob():
    """Fluted free-spinning cylindrical grip knob (Ø14 mm OD, Ø8.2 mm bore, 18 mm tall)."""
    outer = Part.makeCylinder(KNOB_R, KNOB_H)
    flutes = [
        Part.makeCylinder(
            1.1, KNOB_H + 2.0,
            App.Vector(
                (KNOB_R + 0.5) * math.cos(2 * math.pi * k / 12),
                (KNOB_R + 0.5) * math.sin(2 * math.pi * k / 12),
                -1.0,
            ),
        )
        for k in range(12)
    ]
    knob = outer.cut(flutes[0].fuse(flutes[1:]))
    knob = knob.cut(Part.makeCylinder(4.1, KNOB_H + 2.0, App.Vector(0, 0, -1.0)))
    assert knob.isValid() and len(knob.Solids) == 1
    return knob


def build_axle_clip():
    """Snap-on horseshoe C-clip for Ø6.5 mm axle groove (1.8 mm thick)."""
    outer = Part.makeCylinder(6.2, CLIP_T)
    inner = Part.makeCylinder(GROOVE_D / 2.0 + 0.10, CLIP_T + 2.0, App.Vector(0, 0, -1.0))
    throat = Part.makeBox(8.0, 5.9, CLIP_T + 2.0, App.Vector(0.0, -2.95, -1.0))
    lead = Part.Face(Part.makePolygon([
        App.Vector(4.4, -2.95, -1.0),
        App.Vector(7.5, -5.2, -1.0),
        App.Vector(7.5, 5.2, -1.0),
        App.Vector(4.4, 2.95, -1.0),
        App.Vector(4.4, -2.95, -1.0),
    ])).extrude(App.Vector(0, 0, CLIP_T + 2.0))
    clip = outer.cut(inner.fuse([throat, lead]))
    assert clip.isValid() and len(clip.Solids) == 1
    return clip


def _export_stl(shape, path, deflection=0.045):
    m = Mesh.Mesh()
    m.addFacets(shape.tessellate(deflection))
    m.write(path)


# ==============================================================================
# 2. KINEMATIC COLLISION AUDIT, MESH AUDIT & BAMBU .3MF PACKAGING
# ==============================================================================
def build_and_package(output_dir=PROJECT_DIR, keep_temp_dir=None):
    os.makedirs(output_dir, exist_ok=True)
    previews_dir = os.path.join(output_dir, "previews")
    os.makedirs(previews_dir, exist_ok=True)

    print("=" * 72)
    print("  PAPER CRIMPER ROLLER (v2 LOW-PROFILE) — CAD BUILD & AUDIT")
    print("=" * 72)

    tooth_poly = build_tooth_profile_2d()
    pitch_deg = 360.0 / NUM_TEETH

    # 2D Tooth-Mesh Paper-Pinch Verification
    for c_dist, label in [
        (CENTER_DIST_MIN, "Hard-stop empty mesh (C=23.85 mm)"),
        (CENTER_DIST_MIN + 0.10, "1x 80gsm A4 sheet pinched (C=23.95 mm)"),
        (CENTER_DIST_MIN + 0.30, "2-3 stacked strips floating (C=24.15 mm)"),
    ]:
        gaps, ovs = [], []
        for ang in np.linspace(0.0, pitch_deg, 19):
            p1 = affinity.rotate(tooth_poly, ang, origin=(0, 0))
            p2 = affinity.translate(
                affinity.rotate(tooth_poly, -ang + pitch_deg / 2.0, origin=(0, 0)),
                0.0, c_dist,
            )
            ovs.append(p1.intersection(p2).area)
            gaps.append(p1.distance(p2))
        assert max(ovs) < 1e-6, f"2D tooth overlap at C={c_dist}: {max(ovs)}"
        print(f"  {label:40s} | overlap=0.00000 mm² | gap=[{min(gaps):.3f}, {max(gaps):.3f}] mm")

    # Build canonical solids
    frame = build_u_frame()
    roller_base = build_roller(tooth_poly)
    idler_axle = build_axle(is_drive=False)
    drive_axle = build_axle(is_drive=True)
    yoke_base = build_pressure_yoke()
    crank_base = build_crank_arm()
    knob_base = build_crank_knob()
    clip_base = build_axle_clip()

    # 3D OpenCASCADE Gear Rotation Sweep at C_min = 23.85 mm
    def place_roller(z_c, rot_deg):
        r = roller_base.copy()
        r.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), rot_deg)
        r.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
        r.translate(App.Vector(-ROLLER_TOTAL_W / 2.0, 0.0, z_c))
        return r

    print("\n  3D OpenCASCADE Gear Rotation Sweep (C = 23.85 mm):")
    for ang in np.linspace(0.0, pitch_deg, 9):
        vol = place_roller(Z_LOW, ang).common(place_roller(Z_HIGH, -ang + pitch_deg / 2.0)).Volume
        print(f"    Angle {ang:5.2f}°: intersection = {vol:.4f} mm³ -> PASS")
        assert vol < 1e-3, f"3D gear collision at {ang}°: {vol:.4f} mm³"

    # Full Assembly Positioning & Collision Audit
    phase_deg = 180.0 / NUM_TEETH
    r_low = place_roller(Z_LOW, 0.0)
    r_high = place_roller(Z_HIGH, phase_deg)

    ax_low = idler_axle.copy()
    ax_low.translate(App.Vector(0.0, 0.0, Z_LOW))
    ax_high = drive_axle.copy()
    ax_high.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), phase_deg)
    ax_high.translate(App.Vector(0.0, 0.0, Z_HIGH))

    tower_x = (INNER_SPAN + WALL_T) / 2.0
    yoke_l = yoke_base.copy()
    yoke_l.translate(App.Vector(-tower_x, 0.0, 0.0))
    yoke_r = yoke_base.copy()
    yoke_r.translate(App.Vector(+tower_x, 0.0, 0.0))

    crank_x = FRAME_W / 2.0 + CRANK_OFFSET
    crank_rot_x = phase_deg + 120.0
    crank = crank_base.copy()
    crank.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
    crank.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), crank_rot_x)
    crank.translate(App.Vector(crank_x, 0.0, Z_HIGH))

    knob = knob_base.copy()
    knob.translate(App.Vector(CRANK_THROW, 0.0, CRANK_ARM_T + 1.2))
    knob.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
    knob.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), crank_rot_x)
    knob.translate(App.Vector(crank_x, 0.0, Z_HIGH))

    def place_clip(x_pos, z_pos):
        c = clip_base.copy()
        c.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
        c.translate(App.Vector(x_pos, 0.0, z_pos))
        return c

    half_f = FRAME_W / 2.0
    clip1 = place_clip(-(half_f + 0.35 + GROOVE_W - 0.2), Z_LOW)
    clip2 = place_clip(-(half_f + 0.35 + GROOVE_W - 0.2), Z_HIGH)
    clip3 = place_clip(crank_x + CRANK_ARM_T + 0.35 + 0.2, Z_HIGH)

    print("\n  Full Assembly Collision Audit:")
    for name, a, b in [
        ("frame vs r_low", frame, r_low),
        ("frame vs r_high", frame, r_high),
        ("frame vs ax_low", frame, ax_low),
        ("frame vs ax_high", frame, ax_high),
        ("r_low vs ax_low", r_low, ax_low),
        ("r_high vs ax_high", r_high, ax_high),
        ("r_low vs r_high", r_low, r_high),
        ("frame vs yoke_l", frame, yoke_l),
        ("frame vs yoke_r", frame, yoke_r),
        ("yoke_l vs ax_high", yoke_l, ax_high),
        ("yoke_r vs ax_high", yoke_r, ax_high),
        ("frame vs crank", frame, crank),
        ("crank vs ax_high", crank, ax_high),
        ("knob vs crank", knob, crank),
    ]:
        vol = a.common(b).Volume
        print(f"    {name:22s}: {vol:.4f} mm³ -> PASS")
        assert vol < 0.01, f"Collision in {name}: {vol:.4f} mm³"

    print("\n  360° Hand Crank Sweep Audit (vs frame, yoke_r, ax_low, desk Z=0):")
    min_desk_z = 999.0
    for deg in range(0, 360, 30):
        ck = crank_base.copy()
        ck.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
        ck.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), deg)
        ck.translate(App.Vector(crank_x, 0.0, Z_HIGH))
        kb = knob_base.copy()
        kb.translate(App.Vector(CRANK_THROW, 0.0, CRANK_ARM_T + 1.2))
        kb.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
        kb.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), deg)
        kb.translate(App.Vector(crank_x, 0.0, Z_HIGH))
        assert ck.common(frame).Volume < 0.01
        assert ck.common(yoke_r).Volume < 0.01
        assert ck.common(ax_low).Volume < 0.01
        z_low = min(ck.BoundBox.ZMin, kb.BoundBox.ZMin)
        min_desk_z = min(min_desk_z, z_low)
        assert z_low > 2.0, f"Crank too close to desk at {deg}°: z={z_low:.2f} mm"
    print(f"    All 12 sweep angles (0°..330°): 0.0000 mm³ collision, min desk clearance = {min_desk_z:.2f} mm -> PASS")

    # Volume summary
    total_cm3 = (
        frame.Volume
        + 2.0 * roller_base.Volume
        + idler_axle.Volume
        + drive_axle.Volume
        + 2.0 * yoke_base.Volume
        + crank_base.Volume
        + knob_base.Volume
        + 3.0 * clip_base.Volume
    ) / 1000.0
    print(f"\n  Total Solid Volume: {total_cm3:.1f} cm³ (est. ~{total_cm3 * 0.58 * 1.24:.0f} g PLA)")
    print(f"  Overall Assembled Envelope: {FRAME_W:.1f} W x {FRAME_D:.1f} D x {TOWER_H + YOKE_CAP_H:.1f} H mm")

    # Export temp STLs, run watertight mesh_audit.py on every part, pack .3mf, render diagnostic views
    tmp_root = keep_temp_dir or tempfile.mkdtemp(prefix="crimper_build_")
    os.makedirs(tmp_root, exist_ok=True)
    print_dir = os.path.join(tmp_root, "print_stls")
    asm_dir = os.path.join(tmp_root, "assembled_stls")
    os.makedirs(print_dir, exist_ok=True)
    os.makedirs(asm_dir, exist_ok=True)

    try:
        yoke_print = yoke_base.copy()
        yoke_print.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)

        print_parts = [
            ("u_frame_base.stl", frame),
            ("crimper_roller.stl", roller_base),
            ("idler_axle.stl", idler_axle),
            ("drive_axle.stl", drive_axle),
            ("pressure_yoke.stl", yoke_print),
            ("crank_arm.stl", crank_base),
            ("crank_knob.stl", knob_base),
            ("axle_clip.stl", clip_base),
        ]
        for fname, shp in print_parts:
            _export_stl(shp, os.path.join(print_dir, fname))

        # Watertight 2-manifold audit via ~/playground/3d/tools/mesh_audit.py
        print("\n  Running Watertight 2-Manifold Mesh Audit on all 8 unique parts:")
        audit_script = os.path.join(TOOLS_DIR, "mesh_audit.py")
        for fname, _ in print_parts:
            stl_p = os.path.join(print_dir, fname)
            res = subprocess.run(["python3", audit_script, stl_p], capture_output=True, text=True)
            assert res.returncode == 0, f"Mesh audit FAILED on {fname}:\n{res.stdout}\n{res.stderr}"
            # Print compact pass line
            dims_line = [ln.strip() for ln in res.stdout.splitlines() if "Dimensions:" in ln or "Non-Manifold" in ln]
            print(f"    [OK] {fname:20s} | {' | '.join(dims_line)}")

        # Pack single-plate Bambu Lab A1 .3mf
        filaments = [
            {"hex": "#A39480", "type": "PLA"},  # 1: Frame
            {"hex": "#D96147", "type": "PLA"},  # 2: Rollers & Knob
            {"hex": "#24758A", "type": "PLA"},  # 3: Yokes & Crank
            {"hex": "#33404F", "type": "PLA"},  # 4: Axles & C-Clips
        ]
        part_specs = [
            {"name": "u_frame_base", "stl": "u_frame_base.stl", "extruder": 1, "overrides": pkg.ZERO_SUPPORT},
            {
                "name": "crimper_roller",
                "stl": "crimper_roller.stl",
                "extruder": 2,
                "overrides": {**pkg.ZERO_SUPPORT, "brim_type": "outer_only", "brim_width": "5"},
            },
            {"name": "idler_axle", "stl": "idler_axle.stl", "extruder": 4, "overrides": pkg.ZERO_SUPPORT},
            {"name": "drive_axle", "stl": "drive_axle.stl", "extruder": 4, "overrides": pkg.ZERO_SUPPORT},
            {"name": "pressure_yoke", "stl": "pressure_yoke.stl", "extruder": 3, "overrides": pkg.ZERO_SUPPORT},
            {"name": "crank_arm", "stl": "crank_arm.stl", "extruder": 3, "overrides": pkg.ZERO_SUPPORT},
            {"name": "crank_knob", "stl": "crank_knob.stl", "extruder": 2, "overrides": pkg.ZERO_SUPPORT},
            {"name": "axle_clip", "stl": "axle_clip.stl", "extruder": 4, "overrides": pkg.ZERO_SUPPORT},
        ]
        plate_defs = [
            {
                "plate_id": 1,
                "name": "Plate 1 - Paper Crimper Roller (All 12 Parts, Zero Supports)",
                "short_title": "Plate 1: All 12 Parts (Single Bambu Lab A1 Bed)",
                "subtitle": "Hollow H-Frame + 2x Z12 Rollers + 2x Axles + 2x Yokes + Crank + Knob + 3x Clips",
                "auto_items": [
                    "u_frame_base",
                    "crimper_roller", "crimper_roller",
                    "drive_axle", "idler_axle",
                    "pressure_yoke", "pressure_yoke",
                    "crank_arm", "crank_knob",
                    "axle_clip", "axle_clip", "axle_clip",
                ],
            }
        ]

        out_3mf = os.path.join(output_dir, "paper_crimper_roller.3mf")
        out_sheet = os.path.join(previews_dir, "plate_sheet.png")
        pkg.pack_bambu_3mf(
            namespace_tag="paper_crimper_roller",
            title="Paper Crimper Roller - Bambu Lab A1 Plate",
            subtitle="256 x 256 mm Textured PEI | 0.20 mm Standard | Zero Supports | All 12 Parts",
            filaments=filaments,
            part_specs=part_specs,
            plate_defs=plate_defs,
            parts_dir=print_dir,
            out_3mf=out_3mf,
            out_sheet=out_sheet,
        )

        # Export combined assembled STL for tools/render_views.py diagnostic 4-view
        assembled_parts = [
            ("frame.stl", frame), ("r_low.stl", r_low), ("r_high.stl", r_high),
            ("ax_low.stl", ax_low), ("ax_high.stl", ax_high),
            ("yoke_l.stl", yoke_l), ("yoke_r.stl", yoke_r),
            ("crank.stl", crank), ("knob.stl", knob),
            ("clip1.stl", clip1), ("clip2.stl", clip2), ("clip3.stl", clip3),
        ]
        combined = Mesh.Mesh()
        for fname, shp in assembled_parts:
            p = os.path.join(asm_dir, fname)
            _export_stl(shp, p)
            combined.addMesh(Mesh.Mesh(p))
        combined_stl = os.path.join(tmp_root, "assembled.stl")
        combined.write(combined_stl)

        # Render canonical 4-view diagnostic sheet via tools/render_views.py
        render_script = os.path.join(TOOLS_DIR, "render_views.py")
        diag_png = os.path.join(previews_dir, "diagnostic_views.png")
        res = subprocess.run(["python3", render_script, combined_stl, diag_png], capture_output=True, text=True)
        assert res.returncode == 0 and os.path.exists(diag_png), f"render_views failed:\n{res.stdout}\n{res.stderr}"
        print(f"  [Diagnostic Views] Saved {diag_png}")

    finally:
        if not keep_temp_dir:
            shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    keep_dir = sys.argv[1] if len(sys.argv) > 1 else None
    build_and_package(PROJECT_DIR, keep_temp_dir=keep_dir)
