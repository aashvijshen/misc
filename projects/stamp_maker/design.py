#!/usr/bin/env python3
"""Parametric 3D CAD builder & kinematic collision simulator for the Stamp Maker.

Designs a 100% 3D-printed variable-size postage stamp perforator press (15x15mm
to 40x40mm in 2.5mm corner-synchronized steps) optimized for Bambu Lab A1 (0.4mm
nozzle, 0.42mm line width, zero support material).

Deliverables generated:
  - model.FCStd: Full multi-body FreeCAD assembly document
  - model.stl: Complete single-plate Bambu A1 print layout (<= 256x256mm)
  - parts/*.stl: Individual print-oriented STL files for every component
  - assembly_display.stl: Assembled state mesh for multi-view diagnostic rendering
"""

import math
import os
import sys

for _fc_dir in ("/usr/lib/freecad/lib", "/usr/lib/freecad-python3/lib"):
    if os.path.isdir(_fc_dir) and _fc_dir not in sys.path:
        sys.path.append(_fc_dir)

TOOLS_DIR = os.path.expanduser("~/playground/3d/tools")
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Mesh
import Part


# ==============================================================================
# 1. TOP-LEVEL PARAMETRIC VARIABLES (Bambu Lab A1 Profile)
# ==============================================================================
PARAMS = {
    # Printer & Slicer
    "nozzle_dia": 0.40,
    "line_width": 0.42,
    "wall_8p": 3.36,               # 8 perimeters: structural towers & frame
    "wall_4p": 1.68,               # 4 perimeters: trays & housings
    "wall_3p": 1.26,               # 3 perimeters: compliant bow springs

    # Clearances & Tolerances
    "sliding_clearance": 0.20,     # Linear guides, dovetails, drawer
    "pin_clearance": 0.20,         # Radial clearance on Ø8.0 & Ø7.0 snap-pins
    "shear_clearance": 0.08,       # Tight per-side punch-to-die shear clearance
    "stripper_clearance": 0.12,    # Per-side tooth guide clearance in stripper
    "m3_fallback_bore": 3.20,      # Center bore in snap-pins for M3 screw option

    # Philatelic Perforation Geometry (Gauge 8: 2.50mm pitch)
    "perf_pitch": 2.50,            # 6*2.5=15.0mm min, 16*2.5=40.0mm max
    "num_teeth": 19,               # i = -9..+9 -> 45.0mm active span
    "tooth_flat": 1.48,            # Regular octagon flat-to-flat width
    "stagger_amp": 0.80,           # V-wave progressive shear height stagger

    # Elevation Stackup (Z)
    "bed_z": 18.00,                # Main paper working surface Z
    "throat_gap": 1.50,            # Paper insertion slot height (18.00..19.50)
    "stripper_h": 2.90,            # Stripper bridge thickness (19.50..22.40)

    # Scotch-Yoke Cam Kinematics
    "piv_y": 12.86,                # Main handle axle Y
    "piv_z": 41.00,                # Main handle axle Z
    "cam_r": 13.00,                # Eccentric crank radius (5.5:1 leverage)
    "cam_alpha0_deg": 12.0,        # Rest crank angle above horizontal (+12 deg)
    "max_stroke_deg": 24.0,        # Full press handle rotation (0..24 deg -> 5.41mm stroke)
    "piv_pin_dia": 8.00,           # Main axle pin nominal diameter
    "cam_pin_dia": 7.00,           # Cam cross-pin nominal diameter
}


# ==============================================================================
# 2. GEOMETRIC PRIMITIVE HELPERS
# ==============================================================================
def make_octagon_prism(cx, cy, z0, height, flat_width):
    """Creates an exact vertical regular octagonal prism centered at (cx, cy)."""
    a = flat_width / 2.0
    b = a * math.tan(math.radians(22.5))
    pts = [
        App.Vector(cx + a, cy - b, z0),
        App.Vector(cx + a, cy + b, z0),
        App.Vector(cx + b, cy + a, z0),
        App.Vector(cx - b, cy + a, z0),
        App.Vector(cx - a, cy + b, z0),
        App.Vector(cx - a, cy - b, z0),
        App.Vector(cx - b, cy - a, z0),
        App.Vector(cx + b, cy - a, z0),
        App.Vector(cx + a, cy - b, z0),
    ]
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    return face.extrude(App.Vector(0, 0, height))


def make_poly_extrude_xz(xz_pts, y0, dy):
    """Extrudes a closed 2D polygon defined in (X, Z) along +Y from y0 by dy."""
    pts = [App.Vector(x, y0, z) for (x, z) in xz_pts]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(0, dy, 0))


def make_poly_extrude_yz(yz_pts, x0, dx):
    """Extrudes a closed 2D polygon defined in (Y, Z) along +X from x0 by dx."""
    pts = [App.Vector(x0, y, z) for (y, z) in yz_pts]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(dx, 0, 0))


def make_teardrop_bore_x(x0, dx, cy, cz, radius, peak_up=True):
    """Creates a horizontal X-axis bore with a 45-degree printable teardrop crown."""
    cyl = Part.makeCylinder(radius, dx, App.Vector(x0, cy, cz), App.Vector(1, 0, 0))
    s = radius / math.sqrt(2.0)
    z_tip = cz + radius * math.sqrt(2.0) if peak_up else cz - radius * math.sqrt(2.0)
    z_sec = cz + s if peak_up else cz - s
    roof = make_poly_extrude_yz(
        [(cy - s, z_sec), (cy + s, z_sec), (cy, z_tip)],
        x0,
        dx,
    )
    return cyl.fuse(roof).removeSplitter()


def make_reg_peg(cx, cy, z_base, dia=1.42, shaft_h=1.90, cone_h=0.70):
    """Builds a precision registration peg with tapered lead-in cone (embedded 0.2mm)."""
    r = dia / 2.0
    shaft = Part.makeCylinder(r, shaft_h + 0.20, App.Vector(cx, cy, z_base - 0.20))
    cone = Part.makeCone(r, 0.35, cone_h, App.Vector(cx, cy, z_base + shaft_h))
    return shaft.fuse(cone).removeSplitter()


def cam_kinematics(theta_deg, p=PARAMS):
    """Returns (y_cam, z_cam, ram_dz) for a given handle press angle theta_deg."""
    alpha0 = math.radians(p["cam_alpha0_deg"])
    alpha = math.radians(p["cam_alpha0_deg"] - theta_deg)
    R = p["cam_r"]
    y_cam = p["piv_y"] - R * math.cos(alpha)
    z_cam = p["piv_z"] + R * math.sin(alpha)
    z_cam0 = p["piv_z"] + R * math.sin(alpha0)
    ram_dz = z_cam - z_cam0
    return y_cam, z_cam, ram_dz


# ==============================================================================
# 3. COMPONENT BUILDERS (Built in Nominal Assembled Rest Coordinates)
# ==============================================================================
def build_die_plate(p=PARAMS):
    """Part 2: Lower shear die insert (19 octagonal shear lands + conical relief).

    Assembled Z: 13.40 .. 18.00 mm (4.60 mm thick), Y: -6.50 .. +18.50 mm.
    45-deg dovetail flanks on X: top [-26.00, +26.00], bottom [-30.60, +30.60].
    """
    z_top = p["bed_z"]          # 18.00
    h = 4.60
    z_bot = z_top - h           # 13.40
    y0, y1 = -5.50, 18.50

    # Main 45-deg dovetail body along Y
    xz = [
        (-26.00, z_top),
        (26.00, z_top),
        (26.00 + h, z_bot),
        (-26.00 - h, z_bot),
    ]
    body = make_poly_extrude_xz(xz, y0, y1 - y0)

    # Rear grip tab (Y = 18.50 .. 22.00, narrower X = -14..+14, Z = 13.40..17.60)
    tab = Part.makeBox(28.0, 3.50, 4.20, App.Vector(-14.0, 18.50, z_bot))
    # Grip grooves on tab
    body = body.fuse(tab)

    # Cut 19 octagonal shear lands + downward conical slug-relief bores
    die_flat = p["tooth_flat"] + 2.0 * p["shear_clearance"]  # 1.64 mm
    land_h = 0.90
    cone_h = h - land_h + 0.10
    half_n = p["num_teeth"] // 2
    cutters = []
    for i in range(-half_n, half_n + 1):
        xi = i * p["perf_pitch"]
        land = make_octagon_prism(xi, 0.0, z_top - land_h, land_h + 0.10, die_flat)
        # Conical relief widening downward from Ø1.84 at Z=17.10 to Ø2.12 at Z=13.40
        cone = Part.makeCone(
            1.06, 0.92, cone_h,
            App.Vector(xi, 0.0, z_bot - 0.05),
        )
        cutters.append(land.fuse(cone))

    body = body.cut(Part.makeCompound(cutters)).removeSplitter()
    return body


def build_stripper_bridge(p=PARAMS):
    """Part 3: Reversible hold-down & tooth guide bridge + 0mm Scallop Stop ridge.

    Assembled (Sheet Mode): main plate Z = 19.50 .. 22.40 (2.90mm), Y = -6.20 .. +6.20.
    Symmetric V-tongues on X ends (center Z = 20.95) allow flipping 180 deg upside-down
    to engage the Scallop Stop ridge inside the paper slot!
    """
    z0 = p["bed_z"] + p["throat_gap"]   # 19.50
    h = p["stripper_h"]                 # 2.90 -> z1 = 22.40
    z1 = z0 + h
    zm = 0.5 * (z0 + h + z0)            # 20.95
    vt = h / 2.0                        # 1.45 -> 45-deg symmetric V-tongue!

    # Symmetric hexagonal XZ cross-section: flat inner [-29.05, +29.05], V-tips at +-30.50
    xz = [
        (-29.05, z1),
        (29.05, z1),
        (29.05 + vt, zm),
        (29.05, z0),
        (-29.05, z0),
        (-29.05 - vt, zm),
    ]
    body = make_poly_extrude_xz(xz, -5.40, 10.80)

    # Scallop-Mode 0mm Stop Ridge on TOP face (in Sheet Mode points UP Z=22.40..23.55;
    # when flipped 180 deg around Y-axis, points DOWN Z=18.35..19.50 inside paper throat!)
    # Positioned at Y = +0.98..+2.50 so paper fed from -Y stops right at punch holes,
    # plus squaring shoulder at X = +20.88..+21.62 (flips to X = -21.62..-20.88 on left!)
    ridge_back = Part.makeBox(45.24, 1.52, 1.15, App.Vector(-23.62, 0.98, z1 - 0.15))
    ridge_side = Part.makeBox(0.74, 7.60, 1.15, App.Vector(20.88, -5.10, z1 - 0.15))
    body = body.fuse(ridge_back).fuse(ridge_side)

    # Cut 19 octagonal guide holes
    guide_flat = p["tooth_flat"] + 2.0 * p["stripper_clearance"]  # 1.72 mm
    half_n = p["num_teeth"] // 2
    holes = [
        make_octagon_prism(i * p["perf_pitch"], 0.0, z0 - 0.50, h + 2.00, guide_flat)
        for i in range(-half_n, half_n + 1)
    ]
    body = body.cut(Part.makeCompound(holes)).removeSplitter()
    return body


def build_punch_comb(p=PARAMS):
    """Part 4: Flat-printed 19-tooth progressive-wave shear comb.

    Prints flat on its Y = -0.74 face!
    Teeth: regular octagon (1.48mm across flats), swallowtail 23-deg lancet tips,
    0.80mm V-wave height stagger (outer teeth i=+-9 longest at Z=19.80, center Z=20.60).
    L-header spine: X in [-27.0, +27.0], Z in [31.20, 36.20], Y in [-0.74, +2.46]
    locks positively into punch_ram for both downward pierce & upward stripping!
    """
    a = p["tooth_flat"] / 2.0   # 0.74 mm
    z_spine_bot = 30.10
    z_spine_top = 33.80

    # Upper spine base (1.48mm thick, Y in [-0.74, +0.74]) + L-flange (+0.74..+2.46)
    spine = Part.makeBox(54.0, p["tooth_flat"], z_spine_top - z_spine_bot,
                         App.Vector(-27.0, -a, z_spine_bot))
    flange = Part.makeBox(54.0, 1.72, 2.40,
                          App.Vector(-27.0, a, z_spine_top - 2.40))
    comb = spine.fuse(flange)

    # Center X-key notch on top of flange to lock X=0 alignment inside punch_ram
    key_cut = Part.makeBox(4.40, 4.00, 1.30, App.Vector(-2.20, -1.0, z_spine_top - 1.20))
    comb = comb.cut(key_cut)

    half_n = p["num_teeth"] // 2
    teeth = []
    tip_notches = []
    for i in range(-half_n, half_n + 1):
        xi = i * p["perf_pitch"]
        stagger = p["stagger_amp"] * (1.0 - abs(i) / float(half_n))
        z_tip = 19.80 + stagger
        tooth_h = (z_spine_bot + 0.40) - z_tip
        t_prism = make_octagon_prism(xi, 0.0, z_tip, tooth_h, p["tooth_flat"])
        teeth.append(t_prism)

        # Swallowtail V-notch on tip (outer edges pierce first, slices inward at ~23 deg)
        v_notch = make_poly_extrude_xz(
            [(xi - a - 0.05, z_tip - 0.05),
             (xi + a + 0.05, z_tip - 0.05),
             (xi, z_tip + 0.34)],
            -a - 0.20,
            2.0 * a + 0.40,
        )
        tip_notches.append(v_notch)

    comb = comb.fuse(Part.makeCompound(teeth))
    comb = comb.cut(Part.makeCompound(tip_notches)).removeSplitter()
    return comb


def build_punch_ram(p=PARAMS):
    """Part 5: Vertical guided Punch Ram with L-keyed comb slot & Scotch-Yoke drive.

    Assembled rest Z: 29.60 .. 50.20 mm.
    Prints upright on flat Z = 29.60 bottom face with zero supports.
    """
    z_bot = 29.60
    # Lower blade-holder bar: X in [-30.40, +30.40], Y in [-4.60, +4.80], Z in [29.60, 34.40]
    bar = Part.makeBox(60.80, 9.40, 4.80, App.Vector(-30.40, -4.60, z_bot))

    # Left & Right vertical guide tongues: X in [-34.40, +34.40] (cut open at +-14.6..+-30.4 above 34.40!)
    guide_l = Part.makeBox(4.00, 7.20, 20.20, App.Vector(-34.40, -3.60, z_bot))
    guide_r = Part.makeBox(4.00, 7.20, 20.20, App.Vector(30.40, -3.60, z_bot))

    # Top spring T-ears with 45-deg support-free gussets (|X|=34.40, Z=42.50 -> |X|=38.50, Z=46.60)
    ear_l = make_poly_extrude_xz(
        [(-30.40, 42.50), (-34.40, 42.50), (-38.50, 46.60), (-43.10, 46.60), (-43.10, 49.80), (-30.40, 49.80)],
        -3.60,
        7.20,
    )
    ear_r = make_poly_extrude_xz(
        [(30.40, 42.50), (34.40, 42.50), (38.50, 46.60), (43.10, 46.60), (43.10, 49.80), (30.40, 49.80)],
        -3.60,
        7.20,
    )

    # Central Scotch-Yoke boss: X in [-14.60, +14.60], Y in [-5.60, +5.80], Z in [34.00, 50.20]
    yoke = Part.makeBox(29.20, 11.40, 16.20, App.Vector(-14.60, -5.60, 34.00))

    ram = bar.fuse(guide_l).fuse(guide_r).fuse(ear_l).fuse(ear_r).fuse(yoke)

    # Cut 45-deg upward V-groove spring seats across ear undersides (zero horizontal overhang!)
    vseat_l = make_poly_extrude_xz([(-43.00, 46.55), (-38.60, 46.55), (-40.80, 48.75)], -3.80, 7.60)
    vseat_r = make_poly_extrude_xz([(38.60, 46.55), (43.00, 46.55), (40.80, 48.75)], -3.80, 7.60)
    ram = ram.cut(vseat_l).cut(vseat_r)

    # Cut L-channel for punch_comb (with 0.20mm clearance on all faces!)
    cl = p["sliding_clearance"]
    a_c = p["tooth_flat"] / 2.0 + cl  # 0.94 mm
    slot_stem = Part.makeBox(
        62.0,                         # open through X ends for side insertion (-31..+31)
        2.0 * a_c,
        (33.80 + cl) - (z_bot - 0.50),
        App.Vector(-31.0, -a_c, z_bot - 0.50),
    )
    slot_flange = Part.makeBox(
        62.0,
        1.72 + 2 * cl,
        2.40 + 2 * cl,
        App.Vector(-31.0, p["tooth_flat"] / 2.0 - cl, 33.80 - 2.40 - cl),
    )
    comb_slot = slot_stem.fuse(slot_flange)
    # Restore center X-alignment key lug (X in [-1.95, +1.95], clears comb's [-2.20, +2.20] notch by 0.25mm!)
    key_lug = Part.makeBox(
        3.90,
        2.60,
        1.00,
        App.Vector(-1.95, 0.60, 33.80 - 1.00 + cl),
    )
    comb_slot = comb_slot.cut(key_lug)
    ram = ram.cut(comb_slot)

    # Cut Scotch-Yoke horizontal cam slot through X in [-15.0, +15.0]
    _, z_cam0, _ = cam_kinematics(0.0, p)   # 43.703 mm
    r_cam_cl = p["cam_pin_dia"] / 2.0 + p["pin_clearance"]  # 3.70 mm
    # Slot Y in [-4.20, +4.20], Z in [z_cam0 - 3.70, z_cam0 + 3.70] + 45-deg rooftop peak at Y=0
    sy_pts = [
        (-4.20, z_cam0 - r_cam_cl),
        (4.20, z_cam0 - r_cam_cl),
        (4.20, z_cam0 + r_cam_cl - 0.80),
        (3.40, z_cam0 + r_cam_cl),
        (0.80, z_cam0 + r_cam_cl),
        (0.00, z_cam0 + r_cam_cl + 0.80),
        (-0.80, z_cam0 + r_cam_cl),
        (-3.40, z_cam0 + r_cam_cl),
        (-4.20, z_cam0 + r_cam_cl - 0.80),
    ]
    sy_cut = make_poly_extrude_yz(sy_pts, -15.0, 30.0)
    ram = ram.cut(sy_cut).removeSplitter()
    return ram


def build_bow_spring(cx, total_height, p=PARAMS):
    """Part 7c: Flat-printed outward dual-leaf chevron return spring.

    Both 1.26mm (3-wall) parallel chevron leaves flex strictly OUTWARD away from
    the X = +-38.16mm tower walls across the entire 5.41mm compression stroke!
    """
    s = -1.0 if cx < 0.0 else 1.0
    w_y = 5.60
    t = p["wall_3p"]   # 1.26 mm (3 solid perimeters)
    cap_h = 1.80
    z0 = 24.55         # 0.15mm axial clearance above Z=24.40 frame seat
    z1 = z0 + total_height
    z_mid = 0.5 * (z0 + z1)

    flex_h = total_height - 2.0 * cap_h
    half_h = flex_h / 2.0
    leg_len = 11.80
    dx = math.sqrt(max(leg_len * leg_len - half_h * half_h, 1.0))

    # Cap spans cx - s*2.00 (|X|=38.80, clear of 38.50 gusset) to cx + s*2.00 (|X|=42.80)
    x_in = cx - s * 2.00
    x_out = cx + s * 2.00

    outer_xz = [
        (x_in, z0),
        (x_out, z0),
        (x_out, z0 + cap_h),
        (x_out + s * dx, z_mid),
        (x_out, z1 - cap_h),
        (x_out, z1),
        (x_in, z1),
        (x_in, z1 - cap_h),
        (x_in + s * dx - s * t, z_mid),
        (x_in, z0 + cap_h),
    ]
    # Window between the two parallel 1.26mm chevron leaves
    win_xz = [
        (x_in + s * t, z0 + cap_h),
        (x_out - s * t, z0 + cap_h),
        (x_out - s * t + s * dx, z_mid),
        (x_out - s * t, z1 - cap_h),
        (x_in + s * t, z1 - cap_h),
        (x_in + s * dx, z_mid),
    ]
    body = make_poly_extrude_xz(outer_xz, -w_y / 2.0, w_y)
    cavity = make_poly_extrude_xz(win_xz, -w_y / 2.0 - 0.5, w_y + 1.0)
    body = body.cut(cavity)

    # Bottom locating socket (fits base_frame Ø3.50mm nub) + Top full-width 45-deg V-ridge (prints flat in XY!)
    bot_sock = Part.makeCylinder(1.98, 1.15, App.Vector(cx, 0.0, z0 - 0.05))
    top_pin = make_poly_extrude_xz(
        [(cx - 1.65, z1 - 0.10), (cx + 1.65, z1 - 0.10), (cx, z1 + 1.55)],
        -w_y / 2.0,
        w_y,
    )
    body = body.cut(bot_sock).fuse(top_pin).removeSplitter()
    return body


def build_lever_handle(p=PARAMS):
    """Part 6: 5.5:1 Mechanical-Advantage Ergonomic Cam Lever Handle.

    Flat top plane at Z = 56.50 mm so when flipped upside-down on the print bed,
    both fork arms and the wide ergonomic palm bar print 100% flat with 0 supports!
    """
    z_top = 56.50
    y_piv, z_piv = p["piv_y"], p["piv_z"]          # (12.86, 41.00)
    y_cam0, z_cam0, _ = cam_kinematics(0.0, p)     # (0.144, 43.703)

    # Side arm profile in YZ (from rear hub Y=+20.20 forward to palm grip Y=-55.00)
    # Contoured cam hub clears punch_ram Z=34.40+dz bar by >2.5mm across 0..24 deg while
    # keeping >2.5mm (6+ walls) solid thickness beneath both printable teardrop bores!
    arm_yz = [
        (y_piv + 7.40, z_top),
        (-55.00, z_top),
        (-55.00, 50.80),
        (-42.00, 50.80),
        (-9.00, 44.50),
        (y_cam0 - 5.50, z_cam0 - 4.20),
        (y_cam0 - 1.80, z_cam0 - 7.80),
        (y_cam0 + 2.80, z_cam0 - 7.80),
        (y_piv - 3.80, z_piv - 9.00),
        (y_piv + 4.80, z_piv - 9.00),
        (y_piv + 7.40, z_piv - 3.50),
    ]
    left_arm = make_poly_extrude_yz(arm_yz, -21.40, 6.30)   # X in [-21.40, -15.10]
    right_arm = make_poly_extrude_yz(arm_yz, 15.10, 6.30)   # X in [+15.10, +21.40]

    # Front ergonomic palm bar connecting left & right arms (X in [-28.0, +28.0], Y in [-55.0, -40.0], Z in [50.80, 56.50])
    palm = Part.makeBox(56.00, 15.00, 5.70, App.Vector(-28.00, -55.00, 50.80))
    # Mid stiffening bridge ahead of punch_ram (X in [-21.40, +21.40], Y in [-24.0, -16.0], Z in [49.50, 56.50])
    bridge = Part.makeBox(42.80, 8.00, 7.00, App.Vector(-21.40, -24.00, 49.50))

    handle = left_arm.fuse(right_arm).fuse(palm).fuse(bridge)

    # Teardrop bores (pointing TOWARD Z_top=56.50? Wait: when flipped upside-down for printing,
    # -Z becomes UP on the print bed! So peak_up=False points the 45-deg teardrop UP during printing!)
    r_piv_bore = p["piv_pin_dia"] / 2.0 + p["pin_clearance"]  # 4.20 mm
    r_cam_bore = p["cam_pin_dia"] / 2.0 + p["pin_clearance"]  # 3.70 mm
    piv_bore = make_teardrop_bore_x(-25.0, 50.0, y_piv, z_piv, r_piv_bore, peak_up=False)
    cam_bore = make_teardrop_bore_x(-25.0, 50.0, y_cam0, z_cam0, r_cam_bore, peak_up=False)

    handle = handle.cut(piv_bore).cut(cam_bore).removeSplitter()
    return handle


def build_snap_pin(x_left, x_right, cy, cz, nom_dia, p=PARAMS):
    """Builds a heavy-duty horizontal D-profile snap-pin with M3 screw fallback bore.

    Shaft spans [x_left, x_right] between outer boss faces, with a hex head on left
    and compliant split-barb snap latch on right. Flat chord on bottom (-Z) prints
    horizontally on the bed with zero supports.
    """
    r = nom_dia / 2.0
    head_r = r + 2.20
    head_w = 2.80
    gap = 0.25  # Axial end-play so head & barbs have 0.000mm^3 CAD interference

    # Shaft from x_left - gap to x_right + gap + 3.20
    shaft_len = (x_right - x_left) + 2.0 * gap + 3.20
    shaft = Part.makeCylinder(r, shaft_len, App.Vector(x_left - gap, cy, cz), App.Vector(1, 0, 0))

    # Flange head on left
    head = Part.makeCylinder(head_r, head_w, App.Vector(x_left - gap - head_w, cy, cz), App.Vector(1, 0, 0))

    # Snap barb ring on right (45-deg ramp in & retention shoulder at x_right + gap)
    barb_x = x_right + gap
    barb1 = Part.makeCone(r + 0.65, r - 0.20, 2.20, App.Vector(barb_x + 1.00, cy, cz), App.Vector(1, 0, 0))
    barb2 = Part.makeCone(r, r + 0.65, 1.00, App.Vector(barb_x, cy, cz), App.Vector(1, 0, 0))

    pin = shaft.fuse(head).fuse(barb1).fuse(barb2)

    # Flat bottom print facet at z_local = -0.82*r so it prints flat on PEI bed
    flat_z = cz - 0.82 * r
    cut_bot = Part.makeBox(
        shaft_len + head_w + 6.0,
        2.0 * head_r + 4.0,
        head_r,
        App.Vector(x_left - gap - head_w - 1.0, cy - head_r - 2.0, flat_z - head_r),
    )
    pin = pin.cut(cut_bot)

    # Compliant split slot on right end (flexes inward during insertion)
    slot_len = 10.0
    split_slot = Part.makeBox(
        slot_len + 1.0,
        1.20,
        2.0 * head_r,
        App.Vector(barb_x + 3.20 - slot_len, cy - 0.60, cz - head_r),
    )
    pin = pin.cut(split_slot)

    # Full-length Ø3.20mm M3 screw fallback bore through center
    m3_bore = Part.makeCylinder(
        p["m3_fallback_bore"] / 2.0,
        shaft_len + head_w + 4.0,
        App.Vector(x_left - gap - head_w - 1.0, cy, cz),
        App.Vector(1, 0, 0),
    )
    pin = pin.cut(m3_bore).removeSplitter()
    return pin


def build_size_fence(p=PARAMS):
    """Part 8a: Flush-top click-detent Y-indexing shuttle (15..40mm in 2.5mm steps).

    Built at nominal setting D = 25.0mm (pegs at Y = -25.0mm, X = -20.0 & -10.0mm).
    Top face sits dead-flush at Z = 18.00mm so cardstock stays 100% flat!
    """
    z_top = p["bed_z"]       # 18.00
    h = 3.50                 # Z = 14.50 .. 18.00 (track floor at Z = 14.20 -> 0.30mm clearance)
    z_bot = z_top - h
    y_peg = -25.00
    y0, y1 = y_peg - 4.80, y_peg + 1.20   # length 6.00mm; at 15mm setting front is -13.80 (clears -12.50 peg!)

    # 45-deg dovetail shuttle centered at X = -15.00: top width 14.60 [-22.30, -7.70],
    # bottom width 14.60 + 2*3.50 = 21.60 [-25.80, -4.20]
    xz = [
        (-22.30, z_top),
        (-7.70, z_top),
        (-7.70 + h, z_bot),
        (-22.30 - h, z_bot),
    ]
    shuttle = make_poly_extrude_xz(xz, y0, y1 - y0)

    # Finger grip tab on rear half (Y = y_peg - 4.80 .. y_peg - 1.80, X = -17.50 .. -12.50, Z = 18.00 .. 22.00)
    grip = Part.makeBox(5.00, 3.00, 4.00, App.Vector(-17.50, y0, z_top))
    # Pointer witness arrow on right top edge at exact Y = y_peg pointing to bed ruler!
    ptr = make_poly_extrude_xz([(-8.80, z_top), (-7.70, z_top), (-8.25, z_top + 0.60)], y_peg - 0.60, 1.20)
    shuttle = shuttle.fuse(grip).fuse(ptr)

    # Relief cut behind right dovetail flank to create a compliant click-detent beam
    flex_slot = Part.makeBox(1.10, 4.40, h + 1.0, App.Vector(-7.20, y0 + 0.80, z_bot - 0.5))
    shuttle = shuttle.cut(flex_slot)

    # Semicircular click-detent tooth at (X = -4.20, Y = y_peg, Z = 14.50..16.20)
    # Engages R=0.95mm notches in base_frame track wall with 0.20mm radial clearance!
    tooth = Part.makeCylinder(0.75, 1.60, App.Vector(-4.35, y_peg, z_bot))
    shuttle = shuttle.fuse(tooth)

    # Two Ø1.42mm Pin-Index Registration Pegs at X = -20.00 and X = -10.00, Y = y_peg
    peg1 = make_reg_peg(-20.00, y_peg, z_top)
    peg2 = make_reg_peg(-10.00, y_peg, z_top)
    shuttle = shuttle.fuse(peg1).fuse(peg2).removeSplitter()
    return shuttle


def build_chad_drawer(p=PARAMS):
    """Part 8b: Under-bed slide-out confetti / chad catcher tray.

    Assembled Z: 2.65 .. 10.65 mm (8.00mm tall), X: [-26.75, +26.75] (53.50mm wide),
    Y: [-58.00, +12.00] (70.00mm deep) + front pull handle at Y = [-63.00, -58.00].
    """
    w = 53.50
    d = 70.00
    h = 8.00
    z0 = 2.65
    wall = p["wall_4p"]  # 1.68 mm

    outer = Part.makeBox(w, d, h, App.Vector(-w / 2.0, -58.00, z0))
    inner = Part.makeBox(w - 2 * wall, d - 2 * wall, h, App.Vector(-w / 2.0 + wall, -58.00 + wall, z0 + 1.60))
    tray = outer.cut(inner)

    # Ergonomic front pull lip (45-deg bottom chamfer so it prints flat)
    lip_yz = [
        (-58.00, z0 + 1.60),
        (-63.00, z0 + 4.60),
        (-63.00, z0 + h),
        (-58.00, z0 + h),
    ]
    lip = make_poly_extrude_yz(lip_yz, -16.00, 32.00)
    tray = tray.fuse(lip).removeSplitter()
    return tray


def build_base_frame(p=PARAMS):
    """Part 1: Rigid Press Bed, Guide Towers, Detent Rail & Tear-Off Lip.

    Prints flat on Z = 0.00 with 100% <=45-deg overhangs (zero support material).
    """
    z_bed = p["bed_z"]   # 18.00
    y_front = -58.00
    y_back = 18.50

    # 1. Main bed block: X in [-38.16, +38.16], Y in [-58.00, +18.50], Z in [0.00, 18.00]
    bed = Part.makeBox(76.32, y_back - y_front, z_bed, App.Vector(-38.16, y_front, 0.0))

    # Front 45-deg sharp cardstock Tear-Off Bevel Lip along Y = -58.00.. -60.60 at Z = 15.40..18.00
    tear_lip = make_poly_extrude_yz(
        [(-58.00, 15.40), (-60.60, 18.00), (-58.00, 18.00)],
        -28.00,
        56.00,
    )
    bed = bed.fuse(tear_lip)

    # 2. Outer Spring Seat Steps on Left & Right: X in [-43.80, -38.16] & [+38.16, +43.80],
    #    Y in [-6.50, +6.50], Z in [0.00, 24.40] (with 45-deg outer base stability foot)
    step_l = Part.makeBox(5.64, 13.00, 24.40, App.Vector(-43.80, -6.50, 0.0))
    step_r = Part.makeBox(5.64, 13.00, 24.40, App.Vector(38.16, -6.50, 0.0))
    snub_l = Part.makeCylinder(1.75, 1.00, App.Vector(-40.80, 0.0, 24.40))
    snub_r = Part.makeCylinder(1.75, 1.00, App.Vector(40.80, 0.0, 24.40))
    bed = bed.fuse(step_l).fuse(step_r).fuse(snub_l).fuse(snub_r)

    # 3. Left & Right Vertical Guide Stanchions (X in [+-30.80, +-38.16], Y in [-7.20, +18.50], Z in [18.00, 36.80])
    tw_l = Part.makeBox(7.36, 25.70, 18.80, App.Vector(-38.16, -7.20, z_bed))
    tw_r = Part.makeBox(7.36, 25.70, 18.80, App.Vector(30.80, -7.20, z_bed))

    # 4. Rear Pivot Towers (X in [+-21.80, +-38.16], Y in [+6.80, +18.50], Z in [18.00, 48.00])
    piv_l = Part.makeBox(16.36, 11.70, 30.00, App.Vector(-38.16, 6.80, z_bed))
    piv_r = Part.makeBox(16.36, 11.70, 30.00, App.Vector(21.80, 6.80, z_bed))
    frame = bed.fuse(tw_l).fuse(tw_r).fuse(piv_l).fuse(piv_r)

    # 5. Cut Under-Bed Chad Drawer Tunnel (X in [-27.05, +27.05], Y in [-58.50, +13.00], Z in [2.40, 12.60])
    #    with 45-deg upper ceiling vault chamfers + central bridge-support rib from Y=-58.5 to Y=-4.0
    #    (above Z=10.95, leaving full unobstructed tray space Z=2.40..10.95!)
    dr_xz = [
        (-27.05, 2.40),
        (27.05, 2.40),
        (27.05, 10.60),
        (25.05, 12.60),
        (-25.05, 12.60),
        (-27.05, 10.60),
    ]
    drawer_cut = make_poly_extrude_xz(dr_xz, -58.50, 71.50)
    # Keep a 2.0mm ceiling support rib at X in [-1.0, +1.0], Y in [-58.0, -4.5], Z in [11.00, 12.60]
    # so maximum flat bridge span is only 24mm (zero sag on Bambu A1, clears Z<=10.65 drawer by 0.35mm!)
    rib_keep = Part.makeBox(2.00, 53.50, 1.65, App.Vector(-1.00, -58.00, 11.00))
    drawer_cut = drawer_cut.cut(rib_keep)
    frame = frame.cut(drawer_cut)

    # 6. Cut Chad Drop Window connecting die pocket to drawer bay (X in [-24.50, +24.50], Y in [-2.60, +2.60], Z in [11.50, 14.00])
    chad_slot = Part.makeBox(49.00, 5.20, 3.00, App.Vector(-24.50, -2.60, 11.50))
    frame = frame.cut(chad_slot)

    # 7. Cut Die Plate 45-deg Dovetail Pocket (slides in from rear +Y; Z = 13.15 .. 18.00, Y = -5.75 .. +19.0)
    #    Clearance: floor 13.15 (0.25mm below 13.40), X widened by +0.25mm per side -> [-26.25, +26.25] at Z=18.00
    h_dp = 18.00 - 13.15  # 4.85
    dp_xz = [
        (-26.25, 18.05),
        (26.25, 18.05),
        (26.25 + h_dp, 13.15),
        (-26.25 - h_dp, 13.15),
    ]
    dp_cut = make_poly_extrude_xz(dp_xz, -5.75, 25.00)
    frame = frame.cut(dp_cut)

    # 8. Cut Stripper Bridge symmetric V-grooves in Left & Right Stanchions (slides in from front -Y; Y = -8.0 .. +5.65)
    #    Clearance: +0.22mm around stripper_bridge's Z=19.50..22.40, X=+-29.05..+-30.50
    z_sb0, z_sb1, z_sbm = 19.28, 22.62, 20.95
    vt_c = (z_sb1 - z_sb0) / 2.0  # 1.67
    sb_xz = [
        (-29.27, z_sb1),
        (29.27, z_sb1),
        (29.27 + vt_c, z_sbm),
        (29.27, z_sb0),
        (-29.27, z_sb0),
        (-29.27 - vt_c, z_sbm),
    ]
    sb_cut = make_poly_extrude_xz(sb_xz, -8.00, 13.65)
    frame = frame.cut(sb_cut)

    # 9. Cut Vertical Guide Channels for Punch Ram in Left & Right Stanchions
    #    Punch ram guides are X in [-34.40, +34.40], Y in [-3.60, +3.60]; slot X in [-34.70, +34.70], Y in [-3.85, +3.85], Z = 23.00 .. 45.00
    ram_guide_cut = Part.makeBox(69.40, 7.70, 24.00, App.Vector(-34.70, -3.85, 23.00))
    frame = frame.cut(ram_guide_cut)

    # 10. Cut Teardrop Bores in Rear Pivot Towers for Ø8.00mm pivot_pin (r_bore = 4.20mm, peak_up=True!)
    r_piv_bore = p["piv_pin_dia"] / 2.0 + p["pin_clearance"]  # 4.20 mm
    piv_bore = make_teardrop_bore_x(-40.0, 80.0, p["piv_y"], p["piv_z"], r_piv_bore, peak_up=True)
    frame = frame.cut(piv_bore)

    # 11. Cut Front Calibrated Y-Fence 45-deg Dovetail Track (Y = -58.50 .. -13.55, Z = 14.20 .. 18.00)
    #     Shuttle is X in [-22.30, -7.70] at Z=18.00; track is [-22.55, -7.45] at Z=18.00, h_tr=3.80 -> [-26.35, -3.65] at Z=14.20
    h_tr = 3.80
    tr_xz = [
        (-22.55, 18.05),
        (-7.45, 18.05),
        (-7.45 + h_tr, 14.20),
        (-22.55 - h_tr, 14.20),
    ]
    tr_cut = make_poly_extrude_xz(tr_xz, -58.50, 44.95)
    frame = frame.cut(tr_cut)

    # Cut 11 click-detent semicircular pockets along right track wall (X = -4.35, R = 0.95mm)
    # for stamp sizes D = 15.0, 17.5, ..., 40.0 mm, plus engraved scale ticks on bed at X = -7.0..-3.5!
    detents = []
    for k in range(11):
        d_val = 15.0 + k * 2.50
        yk = -d_val
        detents.append(Part.makeCylinder(0.95, 2.20, App.Vector(-4.35, yk, 14.15)))
        # Scale tick groove on bed deck (major 5mm ticks longer than 2.5mm half-ticks)
        tick_len = 5.50 if (k % 2 == 0) else 3.00
        detents.append(Part.makeBox(tick_len, 0.50, 0.45, App.Vector(-7.20, yk - 0.25, 17.60)))
    frame = frame.cut(Part.makeCompound(detents))

    # 12. Fuse Fixed 90-deg Corner-Sync Side Registration Pegs at X = -20.00, Y = -7.50 (3p) & Y = -12.50 (5p)
    speg1 = make_reg_peg(-20.00, -7.50, z_bed)
    speg2 = make_reg_peg(-20.00, -12.50, z_bed)
    frame = frame.fuse(speg1).fuse(speg2)

    # 13. Cut 0.5mm x 45-deg elephant's-foot chamfer around outer perimeter of Z=0 base
    #     (Left X=-38.16/-43.80, Right X=+38.16/+43.80, Front Y=-58.00, Back Y=+18.50)
    ef_cuts = [
        make_poly_extrude_xz([(-44.0, -0.1), (-43.2, -0.1), (-44.0, 0.7)], -7.0, 14.0),
        make_poly_extrude_xz([(43.2, -0.1), (44.0, -0.1), (44.0, 0.7)], -7.0, 14.0),
        make_poly_extrude_yz([(-58.1, -0.1), (-57.4, -0.1), (-58.1, 0.6)], -45.0, 90.0),
        make_poly_extrude_yz([(17.9, -0.1), (18.6, -0.1), (18.6, 0.6)], -45.0, 90.0),
    ]
    frame = frame.cut(Part.makeCompound(ef_cuts)).removeSplitter()
    return frame


# ==============================================================================
# 4. BUILD ALL NOMINAL PARTS & ASSEMBLE AT ARBITRARY KINEMATIC STATE
# ==============================================================================
def build_nominal_parts(p=PARAMS):
    """Builds and returns all nominal solid shapes in rest coordinates."""
    y_cam0, z_cam0, _ = cam_kinematics(0.0, p)
    parts = {
        "base_frame": build_base_frame(p),
        "die_plate": build_die_plate(p),
        "stripper_bridge": build_stripper_bridge(p),
        "punch_comb": build_punch_comb(p),
        "punch_ram": build_punch_ram(p),
        "lever_handle": build_lever_handle(p),
        "pivot_pin": build_snap_pin(-38.16, 38.16, p["piv_y"], p["piv_z"], p["piv_pin_dia"], p),
        "cam_pin": build_snap_pin(-21.40, 21.40, y_cam0, z_cam0, p["cam_pin_dia"], p),
        "size_fence": build_size_fence(p),
        "chad_drawer": build_chad_drawer(p),
    }
    return parts


def assemble_state(
    nom_parts,
    theta_deg=0.0,
    fence_dist=25.0,
    drawer_pull=0.0,
    scallop_mode=False,
    p=PARAMS,
):
    """Transforms all components to an exact operational kinematic state."""
    y_cam0, z_cam0, _ = cam_kinematics(0.0, p)
    y_cam, z_cam, ram_dz = cam_kinematics(theta_deg, p)

    state = {}
    state["base_frame"] = nom_parts["base_frame"].copy()
    state["die_plate"] = nom_parts["die_plate"].copy()
    state["pivot_pin"] = nom_parts["pivot_pin"].copy()

    # Stripper bridge: Sheet Mode (ridge UP) or flipped 180 deg around (X=0, Z=20.95) for Scallop Mode (ridge DOWN)
    sb = nom_parts["stripper_bridge"].copy()
    if scallop_mode:
        sb.rotate(App.Vector(0, 0, 20.95), App.Vector(0, 1, 0), 180.0)
    state["stripper_bridge"] = sb

    # Ram & Punch Comb translate strictly vertically by ram_dz
    ram = nom_parts["punch_ram"].copy()
    ram.translate(App.Vector(0, 0, ram_dz))
    state["punch_ram"] = ram

    comb = nom_parts["punch_comb"].copy()
    comb.translate(App.Vector(0, 0, ram_dz))
    state["punch_comb"] = comb

    # Lever Handle rotates by +theta_deg around X-axis at (0, piv_y, piv_z)
    handle = nom_parts["lever_handle"].copy()
    if abs(theta_deg) > 1e-9:
        handle.rotate(App.Vector(0, p["piv_y"], p["piv_z"]), App.Vector(1, 0, 0), theta_deg)
    state["lever_handle"] = handle

    # Cam Pin orbits with handle (rotates around pivot or translates with cam center)
    cpin = nom_parts["cam_pin"].copy()
    cpin.translate(App.Vector(0, y_cam - y_cam0, z_cam - z_cam0))
    state["cam_pin"] = cpin

    # Compliant Bow Springs deform elastically between Z=24.55 and Z=46.30 + ram_dz
    spring_h = (46.30 + ram_dz) - 24.55
    state["bow_spring_L"] = build_bow_spring(-40.80, spring_h, p)
    state["bow_spring_R"] = build_bow_spring(40.80, spring_h, p)

    # Size Fence translates along Y from nominal 25.0mm setting to fence_dist
    fence = nom_parts["size_fence"].copy()
    fence.translate(App.Vector(0, 25.0 - fence_dist, 0))
    state["size_fence"] = fence

    # Chad Drawer pulls forward (-Y) by drawer_pull
    drawer = nom_parts["chad_drawer"].copy()
    drawer.translate(App.Vector(0, -drawer_pull, 0))
    state["chad_drawer"] = drawer

    return state


# ==============================================================================
# 5. PRINT-ORIENTED PART TRANSFORMS & SINGLE-PLATE LAYOUT
# ==============================================================================
def place_flat_on_bed(shape, rot_axis=None, rot_deg=0.0):
    """Rotates shape if requested, centers XY at (0,0), and sets min_Z = 0.00."""
    s = shape.copy()
    if rot_axis is not None and abs(rot_deg) > 1e-6:
        s.rotate(App.Vector(0, 0, 0), rot_axis, rot_deg)
    bb = s.BoundBox
    s.translate(App.Vector(-(bb.XMin + bb.XMax) / 2.0, -(bb.YMin + bb.YMax) / 2.0, -bb.ZMin))
    return s


def build_print_parts_and_plate(nom_parts, p=PARAMS):
    """Generates zero-support print-oriented shapes and a plated Bambu A1 layout."""
    spring_rest_l = build_bow_spring(-40.80, 46.30 - 24.55, p)
    spring_rest_r = build_bow_spring(40.80, 46.30 - 24.55, p)

    printable = {
        # Upright on flat Z=0 bottom
        "base_frame": place_flat_on_bed(nom_parts["base_frame"]),
        # Flipped 180 deg around X so flat Z=18.00 shear surface rests on smooth PEI bed!
        "die_plate": place_flat_on_bed(nom_parts["die_plate"], App.Vector(1, 0, 0), 180.0),
        # Flat on bottom face (Scallop Stop ridge points UP)
        "stripper_bridge": place_flat_on_bed(nom_parts["stripper_bridge"]),
        # Rotated -90 deg around X so flat Y=-0.74 face lies completely flat on bed!
        "punch_comb": place_flat_on_bed(nom_parts["punch_comb"], App.Vector(1, 0, 0), -90.0),
        # Upright on flat Z=29.60 bottom face
        "punch_ram": place_flat_on_bed(nom_parts["punch_ram"]),
        # Flipped 180 deg around X so flat Z=56.50 top face rests completely flat on bed!
        "lever_handle": place_flat_on_bed(nom_parts["lever_handle"], App.Vector(1, 0, 0), 180.0),
        # Horizontal D-pins with bottom chord on Z=0
        "pivot_pin": place_flat_on_bed(nom_parts["pivot_pin"]),
        "cam_pin": place_flat_on_bed(nom_parts["cam_pin"]),
        # Flat in XY (rotated 90 deg around X so continuous perimeters run around chevron!)
        "bow_spring_L": place_flat_on_bed(spring_rest_l, App.Vector(1, 0, 0), 90.0),
        "bow_spring_R": place_flat_on_bed(spring_rest_r, App.Vector(1, 0, 0), 90.0),
        # Upright on flat bottom faces
        "size_fence": place_flat_on_bed(nom_parts["size_fence"]),
        "chad_drawer": place_flat_on_bed(nom_parts["chad_drawer"]),
    }

    # Arrange cleanly on a single Bambu A1 256x256mm build plate (target <= 215x215mm)
    placements = {
        "base_frame": (-48.0, 42.0),
        "lever_handle": (52.0, 46.0),
        "chad_drawer": (-52.0, -45.0),
        "punch_ram": (48.0, -28.0),
        "die_plate": (48.0, -72.0),
        "stripper_bridge": (-52.0, -96.0),
        "punch_comb": (48.0, -104.0),
        "size_fence": (-4.0, -96.0),
        "pivot_pin": (0.0, 98.0),
        "cam_pin": (0.0, 114.0),
        "bow_spring_L": (-95.0, -40.0),
        "bow_spring_R": (-95.0, -68.0),
    }

    plated_shapes = []
    for name, shp in printable.items():
        px, py = placements[name]
        s_copy = shp.copy()
        s_copy.translate(App.Vector(px, py, 0.0))
        plated_shapes.append((name, s_copy))

    # Verify zero 2D XY bounding-box overlap on the print plate
    for idx_a in range(len(plated_shapes)):
        na, sa = plated_shapes[idx_a]
        ba = sa.BoundBox
        for idx_b in range(idx_a + 1, len(plated_shapes)):
            nb, sb = plated_shapes[idx_b]
            bb = sb.BoundBox
            overlap_x = min(ba.XMax, bb.XMax) - max(ba.XMin, bb.XMin)
            overlap_y = min(ba.YMax, bb.YMax) - max(ba.YMin, bb.YMin)
            if overlap_x > -2.0 and overlap_y > -2.0:
                raise RuntimeError(
                    f"Print plate XY spacing too tight between {na} and {nb}!"
                )

    plate_compound = Part.makeCompound([s for _, s in plated_shapes])
    return printable, plate_compound


# ==============================================================================
# 6. MANDATORY MULTI-PART KINEMATIC COLLISION & PIERCE SIMULATION
# ==============================================================================
def check_state_intersections(state, label):
    """Checks all 66 unique pairs of components in `state` for Boolean collisions."""
    names = list(state.keys())
    max_vol = 0.0
    worst_pair = None
    for i in range(len(names)):
        na, sa = names[i], state[names[i]]
        ba = sa.BoundBox
        for j in range(i + 1, len(names)):
            nb, sb = names[j], state[names[j]]
            bb = sb.BoundBox
            # Fast AABB pre-filter
            if (
                ba.XMax <= bb.XMin or bb.XMax <= ba.XMin
                or ba.YMax <= bb.YMin or bb.YMax <= ba.YMin
                or ba.ZMax <= bb.ZMin or bb.ZMax <= ba.ZMin
            ):
                continue
            inter = sa.common(sb)
            vol = inter.Volume
            if vol > max_vol:
                max_vol = vol
                worst_pair = (na, nb)
            if vol >= 1e-3:
                print(f"  [FAIL] {label}: {na} <-> {nb} collision = {vol:.4f} mm³")
    return (max_vol < 1e-3), max_vol, worst_pair


def run_full_simulation(nom_parts, p=PARAMS):
    """Simulates full press stroke, both stripper modes, all fence sizes & drawer."""
    print("=" * 72)
    print("  3D KINEMATIC COLLISION, SHEAR PIERCE & MULTI-PART ASSEMBLY AUDIT")
    print("=" * 72)

    # 1. Validate individual B-Rep solid integrity
    print("\n[1/4] Validating B-Rep Solid Integrity (12 Components):")
    rest_state = assemble_state(nom_parts, theta_deg=0.0, fence_dist=25.0, p=p)
    for name, shp in rest_state.items():
        valid = shp.isValid() and len(shp.Solids) == 1 and shp.Volume > 0.0
        bb = shp.BoundBox
        print(
            f"  - {name:16s}: Valid={valid} | Solids={len(shp.Solids)} | "
            f"Vol={shp.Volume:8.1f} mm³ | BBox={bb.XLength:5.1f}x{bb.YLength:5.1f}x{bb.ZLength:5.1f} mm"
        )
        assert valid, f"Invalid B-Rep solid generated for {name}!"

    # 2. Simulate full press stroke (0 to 24 deg) in Sheet Mode
    print("\n[2/4] Simulating Cam-Lever Press Stroke (0° -> 24° | 0.00 -> 5.41 mm):")
    stroke_angles = [0, 4, 8, 12, 16, 20, 24]
    for ang in stroke_angles:
        _, _, dz = cam_kinematics(ang, p)
        st = assemble_state(nom_parts, theta_deg=ang, fence_dist=25.0, scallop_mode=False, p=p)
        ok, mvol, _ = check_state_intersections(st, f"Stroke {ang}°")
        comb_zmin = st["punch_comb"].BoundBox.ZMin
        print(
            f"  Angle {ang:2d}° (Ram dZ = {dz:+6.2f} mm, Tooth Z_min = {comb_zmin:5.2f} mm): "
            f"Max Inter = {mvol:.5f} mm³ -> {'PASS' if ok else 'FAIL'}"
        )
        assert ok, f"Collision detected at press angle {ang}°!"

    # Verify full-stroke pierce depth below Z=18.00 bed and Z=17.10 shear land
    st_full = assemble_state(nom_parts, theta_deg=24.0, p=p)
    _, _, dz_full = cam_kinematics(24.0, p)
    shortest_tooth_z = 19.80 + p["stagger_amp"] + dz_full
    print(
        f"  -> Full-Stroke Pierce Check: Shortest center tooth reaches Z = {shortest_tooth_z:.2f} mm "
        f"(Pierces {18.00 - shortest_tooth_z:.2f} mm below Z=18.00 bed, clearing Z=17.10 shear land!)"
    )
    assert shortest_tooth_z < 17.10, "Shortest tooth did not fully clear die shear land!"

    # 3. Simulate Reversible Edge-Scallop Mode (0° and 24°)
    print("\n[3/4] Simulating Reversible Edge-Scallop Mode (Flipped Stripper Bridge):")
    for ang in [0, 12, 24]:
        st_sc = assemble_state(nom_parts, theta_deg=ang, fence_dist=15.0, scallop_mode=True, p=p)
        ok, mvol, _ = check_state_intersections(st_sc, f"Scallop Mode {ang}°")
        print(f"  Scallop Mode @ {ang:2d}°: Max Inter = {mvol:.5f} mm³ -> {'PASS' if ok else 'FAIL'}")
        assert ok, f"Collision in Edge-Scallop Mode at {ang}°!"

    # 4. Simulate all 11 Stamp Size Detents (15.0 .. 40.0 mm) & Chad Drawer Slide
    print("\n[4/4] Simulating Size Fence Detents (15.0..40.0 mm) & Chad Drawer Travel:")
    for k in range(11):
        d_mm = 15.0 + k * 2.50
        st_f = assemble_state(nom_parts, theta_deg=24.0, fence_dist=d_mm, p=p)
        ok, mvol, _ = check_state_intersections(st_f, f"Fence {d_mm:.1f}mm @ Full Press")
        print(f"  Size Detent {d_mm:4.1f} mm (@ 24° Full Press): Max Inter = {mvol:.5f} mm³ -> {'PASS' if ok else 'FAIL'}")
        assert ok, f"Collision at fence setting {d_mm} mm!"

    for pull in [0.0, 20.0, 45.0]:
        st_d = assemble_state(nom_parts, theta_deg=0.0, fence_dist=25.0, drawer_pull=pull, p=p)
        ok, mvol, _ = check_state_intersections(st_d, f"Drawer pull {pull:.0f}mm")
        print(f"  Chad Drawer Pull {pull:4.1f} mm: Max Inter = {mvol:.5f} mm³ -> {'PASS' if ok else 'FAIL'}")
        assert ok, f"Collision at drawer pull {pull} mm!"

    print("\n" + "=" * 72)
    print("  ALL KINEMATIC, COLLISION & PIERCE SIMULATIONS PASSED (0.000 mm³)!")
    print("=" * 72)


# ==============================================================================
# 7. EXPORT DELIVERABLES (.FCStd, .stl, parts/*.stl)
# ==============================================================================
def write_stl(shape, path, deflection=0.04):
    mesh = Mesh.Mesh()
    mesh.addFacets(shape.tessellate(deflection))
    mesh.write(path)


def build_and_export(output_dir=None):
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(output_dir, exist_ok=True)
    parts_dir = os.path.join(output_dir, "parts")
    previews_dir = os.path.join(output_dir, "previews")
    os.makedirs(parts_dir, exist_ok=True)
    os.makedirs(previews_dir, exist_ok=True)

    nom_parts = build_nominal_parts(PARAMS)
    run_full_simulation(nom_parts, PARAMS)

    # 1. Create Native FreeCAD Document (Assembled State with Individual Objects)
    doc = App.newDocument("StampMaker")
    assembled = assemble_state(nom_parts, theta_deg=0.0, fence_dist=25.0, p=PARAMS)
    for name, shp in assembled.items():
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shp
    doc.recompute()

    fcstd_path = os.path.join(output_dir, "model.FCStd")
    doc.saveAs(fcstd_path)
    print(f"\n[Export] Native FreeCAD Assembly: {fcstd_path}")

    # 2. Export Individual Print-Oriented STLs & Combined Single-Plate model.stl
    printable, plate_compound = build_print_parts_and_plate(nom_parts, PARAMS)
    for name, shp in printable.items():
        part_stl = os.path.join(parts_dir, f"{name}.stl")
        write_stl(shp, part_stl, deflection=0.035)

    plate_stl = os.path.join(output_dir, "model.stl")
    write_stl(plate_compound, plate_stl, deflection=0.04)
    pbb = plate_compound.BoundBox
    print(
        f"[Export] Bambu A1 Print Plate STL: {plate_stl} "
        f"({pbb.XLength:.1f} x {pbb.YLength:.1f} x {pbb.ZLength:.1f} mm <= 256x256x256 mm)"
    )

    # 3. Export Assembled STL inside parts/ for 4-view assembly diagnostic sheet
    asm_compound = Part.makeCompound(list(assembled.values()))
    asm_stl = os.path.join(parts_dir, "assembly_reference.stl")
    write_stl(asm_compound, asm_stl, deflection=0.04)
    abb = asm_compound.BoundBox
    print(
        f"[Export] Assembled Reference STL: {asm_stl} "
        f"({abb.XLength:.1f} x {abb.YLength:.1f} x {abb.ZLength:.1f} mm)"
    )


if __name__ in ("__main__", "design") and os.environ.get("STAMP_NO_AUTORUN") != "1":
    try:
        build_and_export()
    except Exception:
        import traceback
        traceback.print_exc()
        os._exit(1)
