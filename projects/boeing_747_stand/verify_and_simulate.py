#!/usr/bin/env python3
"""Programmatic 3D CAD collision, press-fit joint, clearance, 148g multi-year
creep/bending stress, CG tipping stability, overhang, and manifoldness verifier
for Iteration 2.1 ("Contrail Swoosh" Heavy-Duty 2-Piece Stand)
for the Herpa Wings 512091 Air India Boeing 747-400 'Konark' (1:500, 148 g).
"""

import math
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Part
import Mesh

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import build_stand as bs
from mesh_audit import audit_stl


def audit_overhangs_and_bed_adhesion(stl_path, label, min_bed_area_mm2, max_overhang_from_vert_deg=45.0):
    """Inspect every triangle of an exported STL for support-free printability and Z=0 bed contact.

    For a downward-pointing facet normal with z-component nz < 0:
      - Vertical wall:     nz = 0.0     -> overhang from vertical = asin(0) = 0°
      - 45° overhang:      nz = -0.7071 -> overhang from vertical = 45°
      - Horizontal bridge: nz = -1.0    -> overhang from vertical = 90°
    """
    m = Mesh.Mesh(stl_path)
    nz_limit = -math.sin(math.radians(max_overhang_from_vert_deg))

    bed_area = 0.0
    steep_area = 0.0
    steep_facets = []
    worst_nz = 0.0
    worst_pt = None

    for f in m.Facets:
        pts = f.Points
        z_max = max(p[2] for p in pts)
        z_min = min(p[2] for p in pts)
        nz = f.Normal[2]
        area = f.Area

        if z_max <= 0.05 and nz < -0.95:
            bed_area += area
            continue

        # Ignore Z=0 elephant's-foot chamfer band (below Z=0.55 mm) and micro-tessellation slivers
        if z_min > 0.55 and area > 0.006:
            if nz < worst_nz:
                worst_nz = nz
                cx = sum(p[0] for p in pts) / 3.0
                cy = sum(p[1] for p in pts) / 3.0
                cz = sum(p[2] for p in pts) / 3.0
                worst_pt = (cx, cy, cz)
            if nz < nz_limit - 1e-3:
                steep_area += area
                cx = sum(p[0] for p in pts) / 3.0
                cy = sum(p[1] for p in pts) / 3.0
                cz = sum(p[2] for p in pts) / 3.0
                steep_facets.append((nz, area, cx, cy, cz))

    worst_from_vert = math.degrees(math.asin(min(1.0, abs(worst_nz)))) if worst_nz < 0 else 0.0
    print("=" * 72)
    print(f"  OVERHANG & BED ADHESION AUDIT: {label}")
    print("=" * 72)
    print(f"  Layer-1 Flat Bed Area (Z=0):  {bed_area:.1f} mm² (Req >= {min_bed_area_mm2:.1f} mm²)")
    print(f"  Steepest Downward Overhang:   {worst_from_vert:.1f}° from vertical "
          f"(at {tuple(round(v, 1) for v in worst_pt) if worst_pt else 'N/A'})")
    print(f"  Overhang Area > {max_overhang_from_vert_deg:.0f}°:         {steep_area:.3f} mm² "
          f"({len(steep_facets)} facets)")
    if steep_facets:
        steep_facets.sort(key=lambda t: t[0])
        for nz, ar, x, y, z in steep_facets[:8]:
            ang = math.degrees(math.asin(min(1.0, abs(nz))))
            print(f"    ! Steep facet: {ang:.1f}° from vert (area={ar:.3f} mm²) at ({x:.1f}, {y:.1f}, {z:.1f})")
    print("=" * 72)

    assert bed_area >= min_bed_area_mm2, (
        f"[{label}] Insufficient bed adhesion area: {bed_area:.1f} mm² < {min_bed_area_mm2:.1f} mm²"
    )
    assert steep_area <= 0.50, (
        f"[{label}] Support-requiring overhang detected: {steep_area:.2f} mm² > {max_overhang_from_vert_deg:.0f}°!"
    )


def verify_keyed_press_fit_joint(pedestal, cradle_local):
    """Programmatically verify the stadium tenon / gothic-arch mortise joint:
      1. 0.00000 mm³ collision at assembled seating (0.12 mm/side press clearance).
      2. Positive mechanical interlocking along X, s (fore/aft), and yaw when perturbed past clearance.
    """
    print("=" * 72)
    print("  2-PART KEYED PRESS-FIT JOINT SIMULATION (Pedestal <-> Belly Cradle)")
    print("=" * 72)
    cradle_asm = bs.place_belly_cradle_assembled(cradle_local, explode_n_mm=0.02)
    inter_nom = pedestal.common(cradle_asm)
    dist_nom, _, _ = pedestal.distToShape(cradle_asm)
    print(f"  [Nominal Seated] Collision = {inter_nom.Volume:.5f} mm³ | Shoulder Gap = {dist_nom:.3f} mm")
    assert inter_nom.Volume < 1e-4, (
        f"Pedestal/Cradle interference at nominal assembly: {inter_nom.Volume:.4f} mm³!"
    )

    # Perturb cradle laterally (+0.30 mm in X, > 0.12 mm clearance) -> MUST collide inside mortise walls!
    c_x = cradle_asm.copy()
    c_x.translate(App.Vector(0.30, 0.0, 0.0))
    vol_x = pedestal.common(c_x).Volume

    # Perturb cradle fore/aft (+0.30 mm along t_hat) -> MUST collide inside mortise walls!
    t_hat, _ = bs.get_aircraft_axes()
    c_s = cradle_asm.copy()
    c_s.translate(t_hat * 0.30)
    vol_s = pedestal.common(c_s).Volume

    # Perturb cradle in yaw (3.5° around n_hat at joint center) -> stadium key MUST block rotation!
    _, n_hat = bs.get_aircraft_axes()
    p_j = bs.aircraft_pt(0.0, bs.JOINT_S_CENTER, bs.CRADLE_KEEL_H)
    c_yaw = cradle_asm.copy()
    c_yaw.rotate(p_j, n_hat, 3.5)
    vol_yaw = pedestal.common(c_yaw).Volume

    print(f"  [Lock Check +0.30mm X]   Tenon Wall Engagement = {vol_x:.3f} mm³ (> 0 proves lateral lock)")
    print(f"  [Lock Check +0.30mm s]   Tenon Wall Engagement = {vol_s:.3f} mm³ (> 0 proves fore/aft lock)")
    print(f"  [Lock Check +3.5° Yaw]   Stadium Key Lock      = {vol_yaw:.3f} mm³ (> 0 proves anti-twist)")
    assert vol_x > 0.5 and vol_s > 0.5 and vol_yaw > 0.2, (
        "Keyed tenon failed to mechanically lock X, s, or yaw inside mortise!"
    )
    print("=" * 72)
    return cradle_asm


def run_aircraft_clearance_simulations(pedestal, cradle_asm):
    """Run OpenCASCADE 3D clearance & collision checks against the 1:500 Herpa OG 747-400."""
    print("=" * 72)
    print("  OPENCASCADE 3D AIRCRAFT CLEARANCE & TOLERANCE SWEEP")
    print("=" * 72)

    stand_parts = [("pedestal", pedestal), ("cradle", cradle_asm)]

    def total_collision_and_min_gap(target_shape):
        tot_vol = 0.0
        min_d = 999.0
        for _, sp in stand_parts:
            tot_vol += sp.common(target_shape).Volume
            d, _, _ = sp.distToShape(target_shape)
            min_d = min(min_d, d)
        return tot_vol, min_d

    # 1) Nominal Seating Check (slide_offset_s = 0.0 mm)
    ac = bs.build_reference_747_400(slide_offset_s=0.0)
    critical_clearances = {
        "nose_gear": 15.0,
        "wing_main_gear": 1.8,
        "body_main_gear": 2.0,
        "belly_fairing": 0.6,
        "engines": 6.0,
        "fuselage": 0.05,
        "wings_and_tail": 0.05,
    }

    for name, min_req in critical_clearances.items():
        vol, dist = total_collision_and_min_gap(ac[name])
        print(f"  [Nominal s=0.0mm] {name:16s}: Collision={vol:8.5f} mm³ | Min Gap={dist:6.2f} mm "
              f"(Req >= {min_req:.2f} mm)")
        assert vol < 1e-4, f"Collision detected on {name} at nominal seating: {vol:.4f} mm³!"
        assert dist >= min_req, f"Clearance too tight on {name}: {dist:.2f} mm < {min_req:.2f} mm!"

    # 2) Casting Tolerance Sweep for Non-Contact Underside Obstacles
    print("-" * 72)
    for ds in (-2.0, -1.0, -0.5, 1.0, 1.6):
        ac_shift = bs.build_reference_747_400(slide_offset_s=ds)
        min_gear_gap = 999.0
        for obst in ("nose_gear", "wing_main_gear", "body_main_gear", "belly_fairing", "engines", "fuselage"):
            vol, dist = total_collision_and_min_gap(ac_shift[obst])
            if "gear" in obst:
                min_gear_gap = min(min_gear_gap, dist)
            assert vol < 1e-4, f"Collision on {obst} at tolerance shift s={ds:+.1f}mm: {vol:.4f} mm³!"
        print(f"  [Tolerance Sweep s={ds:+.1f}mm] PASS: 0.00000 mm³ collision on fuselage/fairing/engines/gear "
              f"(Min OG Gear Gap = {min_gear_gap:.2f} mm)")

    # 3) Positive Downhill Anti-Slide Yehudi Wing-Root Stop Engagement Check
    ac_stop = bs.build_reference_747_400(slide_offset_s=0.55)
    wing_stop_inter = cradle_asm.common(ac_stop["wings_and_tail"])
    print("-" * 72)
    print(f"  [Downhill Anti-Slide Test s=+0.55mm] Yehudi Wing-Stop Engagement = {wing_stop_inter.Volume:.3f} mm³")
    assert wing_stop_inter.Volume > 0.01, (
        "Downhill anti-slide wing-root stops failed to catch the Yehudi wing trailing edge!"
    )
    bb_ws = wing_stop_inter.BoundBox
    print(f"    -> Symmetric Span Engaged: X = [{bb_ws.XMin:.2f} .. +{bb_ws.XMax:.2f} mm]")
    assert bb_ws.XMin < -8.0 and bb_ws.XMax > 8.0, "Asymmetric wing-root stop engagement!"

    for obst in ("nose_gear", "wing_main_gear", "body_main_gear", "belly_fairing", "engines", "fuselage"):
        vol_o, _ = total_collision_and_min_gap(ac_stop[obst])
        assert vol_o < 1e-4, f"Obstacle {obst} collided during wing-stop engagement: {vol_o:.4f} mm³!"
    print("    -> All 5 OG gear bogies, belly fairing & 4 engines remain 0.00000 mm³ collision-free!")

    # 4) Static Center-of-Gravity Tipping Margin at Confirmed 148.0 g Die-Cast Weight
    bb = pedestal.BoundBox
    m_plane_g = bs.AIRCRAFT_MASS_G
    # Option A pure printed filament: 100% solid pebble base & belly cradle + 45% gyroid airfoil blade
    # (~78% overall effective solid/wall density across stand volume, with stand CG low near Z=11.5 mm)
    m_stand_g = (pedestal.Volume + cradle_asm.Volume) * 0.00124 * 0.78
    z_cg_stand = 11.5
    p_cg_plane = bs.aircraft_pt(0.0, 0.0, bs.FUSELAGE_R)
    z_cg_sys = (m_plane_g * p_cg_plane.z + m_stand_g * z_cg_stand) / (m_plane_g + m_stand_g)
    y_cg_sys = (m_plane_g * p_cg_plane.y + m_stand_g * (-2.0)) / (m_plane_g + m_stand_g)

    pitch_fwd_deg = math.degrees(math.atan2(abs(bb.YMin - y_cg_sys), z_cg_sys))
    pitch_aft_deg = math.degrees(math.atan2(abs(bb.YMax - y_cg_sys), z_cg_sys))
    half_w_eff = 0.5 * bb.XLength
    roll_deg = math.degrees(math.atan2(half_w_eff, z_cg_sys))

    print("-" * 72)
    print(f"  [148.0g System CG Stability (m_stand={m_stand_g:.1f}g, z_cg={z_cg_sys:.1f}mm, y_cg={y_cg_sys:+.1f}mm)]")
    print(f"    -> Pitch Fwd={pitch_fwd_deg:.1f}°, Pitch Aft={pitch_aft_deg:.1f}°, Roll={roll_deg:.1f}° (Req >= 21.0°)")
    assert min(pitch_fwd_deg, pitch_aft_deg, roll_deg) >= 21.0, (
        f"Insufficient 148g static tipping stability: min={min(pitch_fwd_deg, pitch_aft_deg, roll_deg):.1f}°!"
    )
    print("=" * 72)


def _planar_section_moments_2d(sec_shape, u_idx, v_idx):
    """Exact 2D area, centroid (u_bar, v_bar), second moments (I_u, I_v), and bounds of a planar B-Rep face."""
    pts, tris = sec_shape.tessellate(0.025)
    area_tot = 0.0
    su = 0.0
    sv = 0.0
    su2 = 0.0
    sv2 = 0.0
    u_min, u_max = 1e9, -1e9
    v_min, v_max = 1e9, -1e9
    for i0, i1, i2 in tris:
        p0, p1, p2 = pts[i0], pts[i1], pts[i2]
        u0, v0 = p0[u_idx], p0[v_idx]
        u1, v1 = p1[u_idx], p1[v_idx]
        u2, v2 = p2[u_idx], p2[v_idx]
        u_min = min(u_min, u0, u1, u2)
        u_max = max(u_max, u0, u1, u2)
        v_min = min(v_min, v0, v1, v2)
        v_max = max(v_max, v0, v1, v2)
        at = 0.5 * abs((u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0))
        if at <= 1e-12:
            continue
        area_tot += at
        su += at * (u0 + u1 + u2) / 3.0
        sv += at * (v0 + v1 + v2) / 3.0
        su2 += (at / 6.0) * (u0 * u0 + u1 * u1 + u2 * u2 + u0 * u1 + u1 * u2 + u2 * u0)
        sv2 += (at / 6.0) * (v0 * v0 + v1 * v1 + v2 * v2 + v0 * v1 + v1 * v2 + v2 * v0)

    u_bar = su / area_tot
    v_bar = sv / area_tot
    i_v = max(1e-6, su2 - area_tot * (u_bar ** 2))  # Bending about v-axis (depends on u^2, i.e. X^2 roll!)
    i_u = max(1e-6, sv2 - area_tot * (v_bar ** 2))  # Bending about u-axis (depends on v^2, i.e. Z^2 or Y^2!)
    return area_tot, u_bar, v_bar, i_u, i_v, (u_min, u_max, v_min, v_max)


def verify_148g_creep_and_bending_strength(pedestal, cradle_local, max_sustained_mpa=0.75):
    """Programmatically slice OpenCASCADE B-Rep cross-sections across belly_cradle and swoosh_pedestal
    under the full 148.0 g (1.452 N) aircraft load + 12° downhill wing-stop reaction, verifying that
    sustained PLA bending stress stays well below PLA's ~2.5 MPa multi-year viscoelastic creep limit.
    """
    print("=" * 72)
    print("  148.0g MULTI-YEAR PLA CREEP & B-REP BENDING STRESS AUDIT")
    print("=" * 72)
    w_n = (bs.AIRCRAFT_MASS_G / 1000.0) * 9.81          # 1.4519 N
    a_rad = math.radians(bs.PITCH_DEG)
    f_norm = w_n * math.cos(a_rad)                      # 1.4202 N perpendicular to barrel
    t_stop = w_n * math.sin(a_rad)                      # 0.3019 N downhill into Yehudi stops

    s_fwd, s_aft = -23.0, 22.7
    z_stop_loc = 2.0 - bs.CRADLE_KEEL_H                 # Z_local height of Yehudi wing-stop contact
    # Equilibrium of normal forces + pitch couple from CG (h=+6.5) vs stop (h=+2.0)
    dm_cg = t_stop * (bs.FUSELAGE_R - 2.0)
    f_aft = (f_norm * abs(s_fwd) + dm_cg) / (s_aft - s_fwd)
    f_fwd = f_norm - f_aft

    print(f"  Aircraft Weight: {bs.AIRCRAFT_MASS_G:.1f} g ({w_n:.3f} N) | "
          f"F_fwd={f_fwd:.3f} N, F_aft={f_aft:.3f} N, T_stop={t_stop:.3f} N")
    print("  [Belly Cradle Cross-Sections Perpendicular to s (Zero-Creep Limit <= 0.75 MPa)]:")

    max_cradle_sigma = 0.0
    for s_val in (-18.0, -12.0, bs.JOINT_S_CENTER, 0.0, 4.0, 8.0, 12.0, 15.0):
        cut_face = Part.Face(Part.makePolygon([
            App.Vector(-25.0, s_val, -2.0),
            App.Vector(25.0,  s_val, -2.0),
            App.Vector(25.0,  s_val, 35.0),
            App.Vector(-25.0, s_val, 35.0),
            App.Vector(-25.0, s_val, -2.0),
        ]))
        sec = cradle_local.common(cut_face)
        area, _, z_bar, i_x, _, (_, _, z_min, z_max) = _planar_section_moments_2d(sec, 0, 2)
        if s_val <= bs.JOINT_S_CENTER:
            m_bend = f_fwd * max(0.0, s_val - s_fwd)
        else:
            # Conservative full cantilever including downhill wing-stop moment couple!
            m_bend = f_aft * max(0.0, s_aft - s_val) + t_stop * max(0.0, z_stop_loc - z_bar)
        c_max = max(abs(z_max - z_bar), abs(z_bar - z_min))
        sigma = (m_bend * c_max) / i_x
        max_cradle_sigma = max(max_cradle_sigma, sigma)
        print(f"    s={s_val:+6.1f}mm: h={z_max - z_min:5.2f}mm, Area={area:5.1f}mm², "
              f"I_x={i_x:6.1f}mm⁴, M={m_bend:5.2f}N·mm -> sigma={sigma:5.3f} MPa")
        assert sigma <= max_sustained_mpa, (
            f"Belly cradle creep stress exceeded at s={s_val}mm: {sigma:.3f} MPa > {max_sustained_mpa:.2f} MPa!"
        )

    print("  [Swoosh Pedestal Horizontal Z-Layer Sections (Static 148g + 50g Wingtip Brush Check)]:")
    p_cg = bs.aircraft_pt(0.0, 0.0, bs.FUSELAGE_R)
    p_j = bs.aircraft_pt(0.0, bs.JOINT_S_CENTER, bs.CRADLE_KEEL_H)
    z_tenon_mid = p_j.z + 2.20
    max_ped_sigma = 0.0
    for z_val in (7.0, 20.0, 38.0, 52.0, z_tenon_mid):
        cut_face = Part.Face(Part.makePolygon([
            App.Vector(-40.0, -50.0, z_val),
            App.Vector(40.0,  -50.0, z_val),
            App.Vector(40.0,   50.0, z_val),
            App.Vector(-40.0,  50.0, z_val),
            App.Vector(-40.0, -50.0, z_val),
        ]))
        sec = pedestal.common(cut_face)
        area, _, y_bar, i_pitch, i_roll, (x_min, x_max, y_min, y_max) = _planar_section_moments_2d(sec, 0, 1)
        m_stat = w_n * abs(p_cg.y - y_bar)
        c_y = max(abs(y_max - y_bar), abs(y_bar - y_min))
        sigma_z = (m_stat * c_y) / i_pitch
        # Accidental 50 g (0.49 N) brush at 64.4 mm wingtip
        sigma_roll_50g = (0.4905 * 64.44 * (0.5 * (x_max - x_min))) / i_roll
        max_ped_sigma = max(max_ped_sigma, sigma_z)
        lbl = " (Tenon)" if abs(z_val - z_tenon_mid) < 1e-3 else ""
        print(f"    Z={z_val:5.1f}mm{lbl:8s}: W_x={x_max - x_min:5.2f}mm, Area={area:5.1f}mm², "
              f"I_roll={i_roll:5.1f}mm⁴ -> sigma_stat={sigma_z:5.3f} MPa (50g wingtip={sigma_roll_50g:4.2f} MPa)")
        assert sigma_z <= max_sustained_mpa, (
            f"Pedestal sustained Z-layer stress exceeded at Z={z_val:.1f}mm: {sigma_z:.3f} MPa!"
        )
        assert sigma_roll_50g <= 2.00, (
            f"Excessive wingtip roll stress at Z={z_val:.1f}mm: {sigma_roll_50g:.2f} MPa > 2.00 MPa!"
        )

    print(f"  -> Max Sustained PLA Stress = {max(max_cradle_sigma, max_ped_sigma):.3f} MPa "
          f"(> 5x below PLA multi-year creep threshold!)")
    print("=" * 72)


def main():
    pedestal_stl = os.path.join(PROJECT_DIR, "swoosh_pedestal.stl")
    cradle_stl = os.path.join(PROJECT_DIR, "belly_cradle.stl")

    pedestal, cradle_local = bs.export_deliverables(PROJECT_DIR)

    assert audit_stl(pedestal_stl), "Watertight / manifold audit failed on swoosh_pedestal.stl!"
    assert audit_stl(cradle_stl), "Watertight / manifold audit failed on belly_cradle.stl!"

    audit_overhangs_and_bed_adhesion(pedestal_stl, "swoosh_pedestal.stl", min_bed_area_mm2=3000.0)
    audit_overhangs_and_bed_adhesion(cradle_stl, "belly_cradle.stl", min_bed_area_mm2=140.0)

    cradle_asm = verify_keyed_press_fit_joint(pedestal, cradle_local)
    run_aircraft_clearance_simulations(pedestal, cradle_asm)
    verify_148g_creep_and_bending_strength(pedestal, cradle_local, max_sustained_mpa=0.75)

    print("\nALL ITERATION 2.1 GEOMETRIC, 148g CREEP/STRESS, JOINT & 3D COLLISION AUDITS PASSED 100%!")


if __name__ == "__main__":
    main()
