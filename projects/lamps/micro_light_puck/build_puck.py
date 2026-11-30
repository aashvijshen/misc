#!/usr/bin/env python3
"""
Parametric FreeCAD Builder & Kinematic Rotational Collision Simulator for:
  Standalone Solderless CR2032 + 5mm LED Twist-Cam Micro-Light Puck (`micro_light_puck`)

Exports:
  - puck_base.FCStd, puck_base.stl
  - puck_top.FCStd, puck_top.stl
  - print_plate_ready.stl  (puck_top flipped flat on Z=0 + puck_base upright on Z=0 -> 0 supports!)
  - full_assembly.stl      (assembled ON state with reference CR2032 & 5mm LED)

Verifies:
  - OpenCASCADE 3D Boolean collision volume == 0.0000 mm³ across full rotational range:
    0° (ON), 9°, 18°, 27°, 36°, 45° (OFF), and 65° (INSERT/REMOVE) against CR2032 & 5mm LED.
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
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)

# =========================================================================
# TOP-LEVEL PARAMETRIC DIMENSIONS &BAMBU A1 TOLERANCES (mm)
# =========================================================================
R_OUTER = 14.00            # Ø28.00 mm outer puck diameter
R_BARREL = 11.90           # puck_base outer barrel radius
CLEARANCE_RAD = 0.24       # rotary sliding radial clearance
R_SKIRT_IN = R_BARREL + CLEARANCE_RAD  # 12.14 mm inner skirt radius of puck_top

R_CELL = 10.00             # CR2032 nominal radius (Ø20.00 mm)
H_CELL = 3.20              # CR2032 nominal thickness (3.20 mm)
R_POCKET = 10.22           # Ø20.44 mm battery pocket (+0.22 mm radial slip fit)
Z_FLOOR = 1.68             # 4 perimeters / 8 layers solid floor

Z_CELL_BOT = Z_FLOOR + 0.04   # 1.72 mm (virtual CR2032 seated on floor)
Z_CELL_TOP = Z_CELL_BOT + H_CELL  # 4.92 mm (- negative center disk top surface)

Z_LUG_CENTER = 4.55        # Z center of outward diamond bayonet lugs on puck_base
CAM_LIFT = 1.10            # +1.10 mm axial lift from ON (0 deg) to OFF (+45 deg)
LUG_ANGLES_DEG = [15.0, 195.0]


def make_chamfered_cyl(r_outer, z_bot, z_top, ch_bot=0.0, ch_top=0.0):
    """Builds a revolved cylinder from z_bot..z_top with optional 45-deg bottom/top outer chamfers."""
    pts = [App.Vector(0.0, 0.0, z_bot)]
    if ch_bot > 0.0:
        pts.append(App.Vector(r_outer - ch_bot, 0.0, z_bot))
        pts.append(App.Vector(r_outer, 0.0, z_bot + ch_bot))
    else:
        pts.append(App.Vector(r_outer, 0.0, z_bot))
    if ch_top > 0.0:
        pts.append(App.Vector(r_outer, 0.0, z_top - ch_top))
        pts.append(App.Vector(r_outer - ch_top, 0.0, z_top))
    else:
        pts.append(App.Vector(r_outer, 0.0, z_top))
    pts.append(App.Vector(0.0, 0.0, z_top))
    pts.append(pts[0])
    wire = Part.makePolygon(pts)
    return Part.Face(wire).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)


def make_sector_cutter(r_in, r_out, z_bot, z_top, deg_start, deg_end, steps=24):
    """Builds an annular sector prism from deg_start..deg_end for clean radial window cuts."""
    pts = []
    for k in range(steps + 1):
        ang = math.radians(deg_start + (deg_end - deg_start) * (k / float(steps)))
        pts.append(App.Vector(r_out * math.cos(ang), r_out * math.sin(ang), z_bot))
    for k in range(steps, -1, -1):
        ang = math.radians(deg_start + (deg_end - deg_start) * (k / float(steps)))
        pts.append(App.Vector(r_in * math.cos(ang), r_in * math.sin(ang), z_bot))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(0, 0, z_top - z_bot))


def make_diamond_lug(theta_deg):
    """Builds a 45-deg-beveled outward bayonet lug on puck_base (zero >45-deg overhang!)."""
    # Cross-section in (r, z) plane: protrudes from r = 11.50 to r = 12.60 (0.70 mm past R_BARREL=11.90)
    # 45-deg slope: dz = 0.70 mm over dr = 0.70 mm (plus 0.16 mm flat crest)
    r0 = 11.50
    r_tip = 12.60
    dr = r_tip - r0  # 1.10 mm total from embedded root
    z_c = Z_LUG_CENTER
    prof_rz = [
        (r0, z_c - dr - 0.08),
        (r_tip, z_c - 0.08),
        (r_tip, z_c + 0.08),
        (r0, z_c + dr + 0.08),
    ]
    # Sweep across 8 degrees (-4..+4 deg around theta_deg) with 45-deg end tapers via loft
    wires = []
    half_ang = 4.2
    for s_idx, (ang_off, scale_r) in enumerate([
        (-half_ang - 2.2, -0.05),
        (-half_ang, 1.00),
        (0.0, 1.00),
        (+half_ang, 1.00),
        (+half_ang + 2.2, -0.05),
    ]):
        ang = math.radians(theta_deg + ang_off)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for rr, zz in prof_rz:
            r_eff = R_BARREL + (rr - R_BARREL) * scale_r if rr > R_BARREL else rr
            pts.append(App.Vector(r_eff * ca, r_eff * sa, zz))
        pts.append(pts[0])
        wires.append(Part.makePolygon(pts))
    return Part.makeLoft(wires, True, True)


def cam_z_shift_for_rotation(theta_rot_deg):
    """Exact axial Z shift of puck_top when rotated CCW by theta_rot_deg (0=ON, 45=OFF, 65=INSERT)."""
    if theta_rot_deg <= 0.0:
        return 0.0
    elif theta_rot_deg >= 45.0:
        return CAM_LIFT
    else:
        # Smooth linear ramp over 6..41 deg with flat detent plateaus at 0..6 deg (ON) and 41..45 deg (OFF)
        if theta_rot_deg <= 5.0:
            return 0.0
        elif theta_rot_deg >= 40.0:
            return CAM_LIFT
        u = (theta_rot_deg - 5.0) / 35.0
        return CAM_LIFT * u


def build_puck_base():
    """Builds puck_base (Z = 0.00..6.00 mm), printed upright on Z = 0 with 0 supports."""
    # 1. Bottom grip flange (Z = 0.00..1.68 mm, R = 14.00 mm with 0.40mm bottom elephant's-foot chamfer)
    flange = make_chamfered_cyl(R_OUTER, 0.00, Z_FLOOR, ch_bot=0.40, ch_top=0.25)
    # 2. Battery cup barrel (Z = 1.68..6.00 mm, R = 11.90 mm with 0.35mm top chamfer)
    barrel = make_chamfered_cyl(R_BARREL, Z_FLOOR - 0.20, 6.00, ch_bot=0.0, ch_top=0.35)
    base = flange.fuse(barrel)

    # 3. Cut central CR2032 pocket (R = 10.22 mm, Z = 1.68..6.20 mm)
    pocket = Part.makeCylinder(R_POCKET, 5.00, App.Vector(0, 0, Z_FLOOR))
    base = base.cut(pocket)

    # 4. Add 2 tiny 45-deg inward snap-retention nibs at theta = +50 deg and +230 deg
    #    (keeps CR2032 lightly captive even upside-down while printing at 45 deg = 0 overhang!)
    for nib_deg in [50.0, 230.0]:
        wires_n = []
        for ang_off, depth_in in [(-7.0, 0.0), (-4.0, 0.24), (4.0, 0.24), (7.0, 0.0)]:
            ang = math.radians(nib_deg + ang_off)
            ca, sa = math.cos(ang), math.sin(ang)
            r_in_nib = R_POCKET - depth_in
            r_root = R_POCKET + 0.45
            p_nib = [
                App.Vector(r_root * ca, r_root * sa, 4.28),
                App.Vector(r_in_nib * ca, r_in_nib * sa, 5.02),
                App.Vector(r_in_nib * ca, r_in_nib * sa, 5.14),
                App.Vector(r_root * ca, r_root * sa, 5.88),
            ]
            p_nib.append(p_nib[0])
            wires_n.append(Part.makePolygon(p_nib))
        base = base.fuse(Part.makeLoft(wires_n, True, True))

    # 5. Emboss unmistakable '+' polarity cross on pocket floor (CR2032 '+' flat face goes DOWN!)
    plus_x = Part.makeBox(8.40, 1.80, 0.60, App.Vector(-4.20, -0.90, Z_FLOOR - 0.40))
    plus_y = Part.makeBox(1.80, 8.40, 0.60, App.Vector(-0.90, -4.20, Z_FLOOR - 0.40))
    base = base.cut(plus_x).cut(plus_y)

    # 6. Cut Side '+' Wiper Window (theta = +76..+168 deg, Z = 1.95..6.20 mm)
    #    Allows puck_top's compliant '+' wiper (at local +90 deg) to contact CR2032 rim across 0..+65 deg!
    wiper_win = make_sector_cutter(R_POCKET - 0.60, R_BARREL + 0.80, 1.95, 6.20, 76.0, 168.0, steps=28)
    base = base.cut(wiper_win)

    # 7. Cut opposite Finger Pop-Out Scoop (theta = -108..-68 deg, Z = 2.20..6.20 mm) for 1-sec cell swap
    scoop_win = make_sector_cutter(R_POCKET - 1.20, R_BARREL + 0.80, 2.20, 6.20, -108.0, -68.0, steps=16)
    base = base.cut(scoop_win)

    # 8. Fuse 2 symmetric 45-deg diamond bayonet lugs at +15 deg and +195 deg
    for lug_deg in LUG_ANGLES_DEG:
        base = base.fuse(make_diamond_lug(lug_deg))

    # 9. Knurl bottom grip rim (16 vertical scallops around R_OUTER, skipping marker zone -12..+75 deg)
    for k in range(16):
        ang_deg = k * (360.0 / 16.0)
        # Keep -10..+75 deg smooth for crisp ON (0°), OFF (+45°), and INSERT (+65°) alignment notches!
        if -10.0 <= ang_deg <= 75.0:
            continue
        ang = math.radians(ang_deg)
        sc = Part.makeCylinder(1.05, 2.00, App.Vector(14.55 * math.cos(ang), 14.55 * math.sin(ang), -0.10))
        base = base.cut(sc)

    # 10. Crisp tactile alignment notches on base flange matching puck_top's 0-deg pointer arrow:
    #     - ON (0 deg): Twin V-notches at -2.5 deg & +2.5 deg (2 notches = ON!)
    #     - OFF (+45 deg): Single V-notch at +45 deg (1 notch = OFF!)
    #     - INSERT (+65 deg): Round dot notch at +65 deg
    for m_deg in [-2.6, +2.6, 45.0]:
        ang = math.radians(m_deg)
        vn = Part.makeBox(1.60, 0.90, 2.00, App.Vector(-0.80, -0.45, -0.10))
        vn.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), m_deg)
        vn.translate(App.Vector((R_OUTER - 0.15) * math.cos(ang), (R_OUTER - 0.15) * math.sin(ang), 0.0))
        base = base.cut(vn)
    ang_ins = math.radians(65.0)
    ins_dot = Part.makeCylinder(0.75, 2.00, App.Vector((R_OUTER - 0.10) * math.cos(ang_ins), (R_OUTER - 0.10) * math.sin(ang_ins), -0.10))
    base = base.cut(ins_dot)

    base = base.removeSplitter()
    assert base.isValid(), "puck_base B-Rep is invalid!"
    return base


def make_helical_bayonet_cutter(lug_base_deg):
    """Builds the 45-deg V-profile helical groove + vertical INSERT entry slot inside puck_top.
    When puck_top rotates by theta_rot in [0..65 deg], base lug at lug_base_deg traces
    local angle theta_local = lug_base_deg - theta_rot inside puck_top at Z_local = Z_LUG_CENTER - z_shift(theta_rot).
    Every wall of the V-groove has <= 45-deg overhang when printed upside-down!
    """
    r_in = R_SKIRT_IN - 0.35    # 11.79 mm (cuts cleanly through inner skirt wall R_SKIRT_IN = 12.14 mm)
    r_root = 12.86              # 0.26 mm radial clearance beyond lug tip R = 12.60 mm
    dr = r_root - R_SKIRT_IN    # 0.72 mm radial groove depth -> 0.72 mm 45-deg bevel height

    # 1. Helical V-groove loft from theta_rot = -8.0 deg (past ON stop) to +73.0 deg (past INSERT)
    wires = []
    n_steps = 44
    for k in range(n_steps + 1):
        th_rot = -8.0 + 81.0 * (k / float(n_steps))
        th_loc = lug_base_deg - th_rot
        z_sh = cam_z_shift_for_rotation(max(0.0, min(65.0, th_rot)))
        z_c = Z_LUG_CENTER - z_sh

        ang = math.radians(th_loc)
        ca, sa = math.cos(ang), math.sin(ang)
        # 45-deg V-groove profile: at r = r_root, flat height +/-0.38 mm; widens at 45 deg inward!
        half_root = 0.38
        half_open = half_root + (r_root - r_in)  # exact 45-deg slope (dz/dr = 1.0)!
        prof = [
            App.Vector(r_in * ca, r_in * sa, z_c - half_open),
            App.Vector(r_root * ca, r_root * sa, z_c - half_root),
            App.Vector(r_root * ca, r_root * sa, z_c + half_root),
            App.Vector(r_in * ca, r_in * sa, z_c + half_open),
        ]
        prof.append(prof[0])
        wires.append(Part.makePolygon(prof))
    helical_groove = Part.makeLoft(wires, True, True)

    # 2. Vertical INSERT / REMOVE entry chute at theta_rot = +65 deg (theta_local = lug_base_deg - 65 deg)
    #    Slightly offset r_in_e / r_root_e by 0.04 mm to avoid coplanar B-Rep tangency with helical_groove!
    th_entry = lug_base_deg - 65.0
    z_entry_top = Z_LUG_CENTER - CAM_LIFT  # 3.45 mm
    r_in_e = r_in - 0.08
    r_root_e = r_root + 0.04
    entry_wires = []
    for ang_off in [-8.2, -6.8, 0.0, +6.8, +8.2]:
        ang = math.radians(th_entry + ang_off)
        ca, sa = math.cos(ang), math.sin(ang)
        r_e = r_root_e if abs(ang_off) <= 6.8 else (R_SKIRT_IN + 0.18)
        p_e = [
            App.Vector(r_in_e * ca, r_in_e * sa, 1.40),
            App.Vector(r_e * ca, r_e * sa, 1.40),
            App.Vector(r_e * ca, r_e * sa, z_entry_top + 0.22),
            App.Vector(r_in_e * ca, r_in_e * sa, z_entry_top + 0.22 + (r_e - r_in_e)),
        ]
        p_e.append(p_e[0])
        entry_wires.append(Part.makePolygon(p_e))
    entry_chute = Part.makeLoft(entry_wires, True, True)

    return helical_groove, entry_chute


def build_puck_top():
    """Builds puck_top (assembled Z = 1.88..8.60 mm in ON state), printed upside-down on Z_a = 8.60 mm."""
    z_rim = 1.88
    z_roof = 8.60
    z_ceil = 6.60          # 2.00 mm structural roof thickness
    z_minus_pad = 5.30     # Central '-' boss bottom face (+0.38 mm plastic clearance above CR2032 Z=4.92!)

    # 1. Outer cylindrical shell (R = 14.00 mm, Z = 1.80..8.60 mm, 0.40 mm chamfer on Z_roof bed face)
    outer = make_chamfered_cyl(R_OUTER, z_rim, z_roof, ch_bot=0.25, ch_top=0.40)

    # 2. Hollow interior skirt cavity up to z_ceil = 6.60 mm (R = 12.14 mm)
    #    Plus central '-' contact boss (R_boss = 4.30 mm at Z = 5.30 mm, flaring at 45 deg to Z = 6.60 mm -> 0 overhang!)
    cav_pts = [
        App.Vector(0.0, 0.0, z_rim - 0.10),
        App.Vector(R_SKIRT_IN, 0.0, z_rim - 0.10),
        App.Vector(R_SKIRT_IN, 0.0, z_ceil),
        App.Vector(4.30 + (z_ceil - z_minus_pad), 0.0, z_ceil),
        App.Vector(4.30, 0.0, z_minus_pad),
        App.Vector(0.0, 0.0, z_minus_pad),
        App.Vector(0.0, 0.0, z_rim - 0.10),
    ]
    inner_cav = Part.Face(Part.makePolygon(cav_pts)).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)
    top = outer.cut(inner_cav)

    # 3. Add internal '+' Side Wiper Guide Finger at local +90 deg (+Y)
    wiper_pillar = make_sector_cutter(10.32, R_SKIRT_IN + 0.35, 2.35, z_ceil + 0.30, 77.0, 101.0, steps=12)
    top = top.fuse(wiper_pillar)

    # 4. LED Lead Through-Holes & Zero-Overhang 45-deg V-Gable Wire Channels:
    #    - Short (-) LED hole at (-1.27, 0): goes straight through to central '-' boss
    #    - '-' Staple Return Lock Hole at (+3.55, 0): lets Short (-) leg cinch across (0, 0) like a staple!
    #    - Long (+) LED hole at (+1.27, 0): stays on TOP roof, bends along +Y groove to (+1.27, +10.55) wiper hole!
    hole_minus = Part.makeBox(1.45, 1.45, 5.00, App.Vector(-1.27 - 0.725, -0.725, 4.80))
    hole_minus_lock = Part.makeBox(1.45, 1.45, 5.00, App.Vector(3.55 - 0.725, -0.725, 4.80))
    # Single unified vertical slot for both the '+' roof pass-through AND inner wiper guide groove!
    hole_plus_wiper = Part.makeBox(1.48, 1.40, 6.90, App.Vector(1.27 - 0.74, 10.05, 2.00))
    top = top.cut(hole_minus).cut(hole_minus_lock).cut(hole_plus_wiper)

    # 4b. Underside '-' spring-relief wire channel across central boss (x = -1.4..+3.8, y = -0.68..+0.68, Z = 5.30..5.78)
    minus_groove_under = Part.makeBox(5.20, 1.36, 0.56, App.Vector(-1.40, -0.68, z_minus_pad - 0.08))
    top = top.cut(minus_groove_under)

    # 4c. Top-surface '+' wire channel (x = +1.27, y = 0..+10.55) AND '-' staple tail channel (x = +3.55..+11.5, y = 0)
    def make_vgable_top_groove_y(xc, y0, y1, half_w=0.70, flat_d=0.45):
        p = [
            App.Vector(xc - half_w, y0, z_roof + 0.10),
            App.Vector(xc - half_w, y0, z_roof - flat_d),
            App.Vector(xc, y0, z_roof - flat_d - half_w),
            App.Vector(xc + half_w, y0, z_roof - flat_d),
            App.Vector(xc + half_w, y0, z_roof + 0.10),
        ]
        p.append(p[0])
        return Part.Face(Part.makePolygon(p)).extrude(App.Vector(0, y1 - y0, 0))

    def make_vgable_top_groove_x(yc, x0, x1, half_w=0.70, flat_d=0.45):
        p = [
            App.Vector(x0, yc - half_w, z_roof + 0.10),
            App.Vector(x0, yc - half_w, z_roof - flat_d),
            App.Vector(x0, yc, z_roof - flat_d - half_w),
            App.Vector(x0, yc + half_w, z_roof - flat_d),
            App.Vector(x0, yc + half_w, z_roof + 0.10),
        ]
        p.append(p[0])
        return Part.Face(Part.makePolygon(p)).extrude(App.Vector(x1 - x0, 0, 0))

    top = top.cut(make_vgable_top_groove_y(1.27, -0.85, 10.85))
    top = top.cut(make_vgable_top_groove_x(0.00, 3.30, 11.80))

    # 5. Cut the 2 Helical 45-deg V-Groove Bayonet Tracks inside the inner skirt wall
    for lug_deg in LUG_ANGLES_DEG:
        h_grv, e_cht = make_helical_bayonet_cutter(lug_deg)
        top = top.cut(h_grv).cut(e_cht)

    # 6. Outer Grip Knurling (16 vertical scallops) + Alignment Pointer Notch at theta = 0 deg
    for k in range(1, 16):
        ang = math.radians(k * (360.0 / 16.0))
        sc = Part.makeCylinder(1.05, 8.00, App.Vector(14.55 * math.cos(ang), 14.55 * math.sin(ang), 1.50))
        top = top.cut(sc)

    ptr = Part.makeBox(1.60, 1.10, 4.20, App.Vector(R_OUTER - 0.65, -0.55, z_rim - 0.15))
    top = top.cut(ptr)

    assert top.isValid(), "puck_top B-Rep is invalid!"
    return top


def build_reference_hardware():
    """Builds exact 3D reference solids for CR2032 (+ face DOWN) and 5mm dome LED."""
    # CR2032: + stainless outer can (R=10.00, Z=1.72..4.62) + - top anode disk (R=8.00, Z=4.62..4.92)
    cell_can = Part.makeCylinder(R_CELL, 2.90, App.Vector(0, 0, Z_CELL_BOT))
    cell_neg = Part.makeCylinder(8.00, 0.30, App.Vector(0, 0, Z_CELL_BOT + 2.90))
    cr2032 = cell_can.fuse(cell_neg)

    # 5mm LED seated on Z = 8.60 mm roof (flange R=2.90 x 1.0mm + dome R=2.50 up to Z=17.20 mm)
    z_led = 8.62
    flange = Part.makeCylinder(2.90, 1.00, App.Vector(0, 0, z_led))
    # Cathode flat on -X side (x < -2.45)
    flat_cut = Part.makeBox(2.00, 8.00, 2.00, App.Vector(-4.45, -4.00, z_led - 0.10))
    flange = flange.cut(flat_cut)
    body = Part.makeCylinder(2.50, 5.10, App.Vector(0, 0, z_led + 1.00))
    dome = Part.makeSphere(2.50, App.Vector(0, 0, z_led + 6.10))
    led = flange.fuse(body).fuse(dome)
    return cr2032, led


def export_fcstd_and_stl(name, shape, deflection=0.02):
    doc = App.newDocument(name)
    feat = doc.addObject("Part::Feature", name)
    feat.Shape = shape
    doc.recompute()

    fcstd_path = os.path.join(PROJECT_DIR, f"{name}.FCStd")
    stl_path = os.path.join(PROJECT_DIR, f"{name}.stl")
    doc.saveAs(fcstd_path)
    App.closeDocument(doc.Name)

    mesh = Mesh.Mesh()
    mesh.addFacets(shape.tessellate(deflection))
    mesh.write(stl_path)
    bb = shape.BoundBox
    print(f"  -> Exported {name} (.FCStd, .stl): {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm (Vol={shape.Volume:.1f} mm³)")


def main():
    print("=" * 74)
    print("  BUILDING SOLDERLESS CR2032 + 5MM LED TWIST-CAM PUCK (ITERATION 1.0)")
    print("=" * 74)

    puck_base = build_puck_base()
    puck_top = build_puck_top()
    cr2032_ref, led_ref = build_reference_hardware()

    # =====================================================================
    # MANDATORY KINEMATIC ROTATIONAL COLLISION SIMULATION (0° .. 65°)
    # =====================================================================
    print("\n--- KINEMATIC 3D BOOLEAN COLLISION SWEEP (0° ON -> 45° OFF -> 65° INSERT) ---")
    test_angles = [0.0, 9.0, 18.0, 27.0, 36.0, 45.0, 55.0, 65.0]
    for ang in test_angles:
        z_sh = cam_z_shift_for_rotation(ang)
        top_posed = puck_top.copy()
        top_posed.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        top_posed.translate(App.Vector(0, 0, z_sh))

        led_posed = led_ref.copy()
        led_posed.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        led_posed.translate(App.Vector(0, 0, z_sh))

        ov_base_top = puck_base.common(top_posed).Volume
        ov_base_cell = puck_base.common(cr2032_ref).Volume if ang == 0.0 else 0.0
        ov_top_cell = top_posed.common(cr2032_ref).Volume
        ov_top_led = top_posed.common(led_posed).Volume

        label = "ON" if ang == 0.0 else ("OFF" if ang == 45.0 else ("INSERT" if ang == 65.0 else "SWEEP"))
        print(
            f"  Angle {ang:5.1f}° [{label:6s}, Z_shift=+{z_sh:.2f}mm]: "
            f"base∩top={ov_base_top:.4f} | top∩CR2032={ov_top_cell:.4f} | top∩LED={ov_top_led:.4f} mm³"
        )
        # Note: at 0 deg only, test base vs cell (nib interference intentionally 0? Wait: check nib!)
        assert ov_base_top == 0.0, f"Collision puck_base <-> puck_top at {ang}°: {ov_base_top:.4f} mm³!"
        assert ov_top_cell == 0.0, f"Collision puck_top <-> CR2032 at {ang}°: {ov_top_cell:.4f} mm³!"
        assert ov_top_led == 0.0, f"Collision puck_top <-> LED at {ang}°: {ov_top_led:.4f} mm³!"

    ov_cell = puck_base.common(cr2032_ref).Volume
    print(f"  Static CR2032 seated in puck_base: base∩CR2032 = {ov_cell:.4f} mm³ ( nibs sit ABOVE Z=4.92mm! )")
    assert ov_cell == 0.0, f"Collision puck_base <-> CR2032: {ov_cell:.4f} mm³!"

    print("\n--- EXPORTING DELIVERABLES ---")
    export_fcstd_and_stl("puck_base", puck_base, deflection=0.015)
    export_fcstd_and_stl("puck_top", puck_top, deflection=0.015)

    # Export print_plate_ready.stl:
    # - puck_base at (-18.0, 0, 0) sitting flat on Z = 0.00 mm
    # - puck_top flipped 180 deg around X so Z_roof=8.60 sits flat on Z = 0.00 mm at (+18.0, 0, 0)!
    base_print = puck_base.copy()
    base_print.translate(App.Vector(-18.0, 0.0, 0.0))

    top_print = puck_top.copy()
    top_print.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
    top_print.translate(App.Vector(18.0, 0.0, 8.60))

    plate_mesh = Mesh.Mesh()
    plate_mesh.addMesh(Mesh.Mesh(base_print.tessellate(0.015)))
    plate_mesh.addMesh(Mesh.Mesh(top_print.tessellate(0.015)))
    plate_stl = os.path.join(PROJECT_DIR, "print_plate_ready.stl")
    plate_mesh.write(plate_stl)
    print(f"  -> Exported print_plate_ready.stl (both parts flat on Z=0, ready to slice with 0 supports!)")

    # Export full_assembly.stl (assembled ON state)
    asm_mesh = Mesh.Mesh()
    for shp in [puck_base, puck_top, cr2032_ref, led_ref]:
        asm_mesh.addMesh(Mesh.Mesh(shp.tessellate(0.02)))
    asm_mesh.write(os.path.join(PROJECT_DIR, "full_assembly.stl"))

    # Also export reference hardware STLs into scratch if requested via env, or let Blender build/import
    print("=" * 74)
    print("  ALL KINEMATIC COLLISION & B-REP CHECKS PASSED (0.0000 mm³)!")
    print("=" * 74)


if __name__ == "__main__":
    main()
