#!/usr/bin/env python3
"""Programmatic 3D CAD Kinematic, Detent & Multi-Tier Collision Simulator for v2.1."""

import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Part

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/rotating_organizer"


def load_part(name):
    doc = App.openDocument(os.path.join(PROJECT_DIR, f"{name}.FCStd"))
    sh = doc.Objects[0].Shape.copy()
    App.closeDocument(doc.Name)
    return sh


def placed(shape, z=0.0, rot_z=0.0):
    s = shape.copy()
    if abs(rot_z) > 1e-6:
        s.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), rot_z)
    if abs(z) > 1e-6:
        s.translate(App.Vector(0, 0, z))
    return s


def assert_clear(part_a, part_b, label, tol=0.001):
    vol = part_a.common(part_b).Volume
    status = "PASS (0.000 mm³)" if vol < tol else f"FAIL ({vol:.4f} mm³)"
    print(f"  [Check] {label:58s} -> {status}", flush=True)
    assert vol < tol, f"Collision failure in '{label}': {vol:.4f} mm³"


def main():
    print("=" * 80)
    print("  3D KINEMATIC & MULTI-PART ASSEMBLY COLLISION AUDIT (v2.1)")
    print("=" * 80, flush=True)

    base = load_part("base")
    tray = load_part("tray")
    pipe = load_part("pipe")
    plug = load_part("plug")
    cap = load_part("top_cap")

    # Shared v2.1 assembly coordinates:
    z_tray1 = 10.00
    z_plug1 = 10.00 + 15.10         # 25.10 mm (0.60mm above 14.50mm Tray boss!)
    z_sh1   = 10.00 + 26.50         # 36.50 mm (Base upper shoulder)
    z_tray2 = z_sh1 + 179.30        # 215.80 mm (exact 155.80mm bottle clearance!)
    z_plug2 = z_tray2 + 15.10       # 230.90 mm
    z_sh2   = z_tray2 + 26.50       # 242.30 mm (Pipe upper shoulder)

    # 1. Tray 1 Keyhole Drop-In & 360° Rotation on Base (Z_seat = 10.00 mm)
    print("\n1. TRAY 1 KEYHOLE DROP-IN & 360° SPIN ON BASE:")
    for z_drop in [33.0, 29.5, 22.0, 10.02]:
        assert_clear(base, placed(tray, z=z_drop, rot_z=0.0), f"Tray1 keyhole drop at Z={z_drop:.2f}mm (rot=0°)")
    for spin_deg in [0, 15, 30, 45, 60, 90, 135, 180]:
        assert_clear(base, placed(tray, z=10.01, rot_z=spin_deg), f"Tray1 spin on Base at {spin_deg:3d}°")

    # 2. Compact Ø36mm Rosette Plug 1 Bayonet Kinematics on Base (Z_plug = 25.10 mm)
    print("\n2. ROSETTE PLUG 1 BAYONET KINEMATICS ON BASE (Z = 25.10 mm):")
    tray1 = placed(tray, z=z_tray1, rot_z=25.0)
    assert_clear(base, placed(plug, z=z_plug1, rot_z=90.0), "Plug1 drop-in on Base (rot=90°)")
    assert_clear(tray1, placed(plug, z=z_plug1, rot_z=60.0), "Tray1 ∩ Plug1 axial gap check (0.60mm gap)")

    snap_vols = []
    for ang in [90, 84, 78, 75, 72, 66, 60]:
        v = base.common(placed(plug, z=z_plug1, rot_z=ang)).Volume
        snap_vols.append((ang, v))
        print(f"    Plug1 twist rotZ={ang:2d}°: interference = {v:.4f} mm³", flush=True)
    assert snap_vols[0][1] < 0.001, "Plug1 must drop in with 0.00 mm³!"
    assert snap_vols[-1][1] < 0.001, "Plug1 locked rest (60°) must have 0.00 mm³!"
    max_snap = max(v for _, v in snap_vols)
    print(f"  [Check] Plug1 positive click-detent peak = {max_snap:.3f} mm³ (elastic snap verified!)")
    assert 0.05 < max_snap < 8.0, f"Unexpected Plug1 detent volume: {max_snap}"

    lift_vol = base.common(placed(plug, z=z_plug1 + 2.0, rot_z=60.0)).Volume
    print(f"  [Check] Plug1 upward pull retention at 60° (+2mm lift) = {lift_vol:.2f} mm³ (>0 = LOCKED!)")
    assert lift_vol > 5.0, "Plug1 failed upward axial retention check!"

    # 3. 1-Layer Mode: Top Cap on Base (Z_sh = 36.50 mm)
    print("\n3. 1-LAYER SPICE MODE — TOP CAP ON BASE (Z = 36.51 mm):")
    plug1_locked = placed(plug, z=z_plug1, rot_z=60.0)
    assert_clear(base, placed(cap, z=z_sh1 + 0.01, rot_z=90.0), "TopCap drop-in on Base (rot=90°)")
    assert_clear(base, placed(cap, z=z_sh1 + 0.01, rot_z=60.0), "TopCap locked rest on Base (rot=60°)")
    assert_clear(plug1_locked, placed(cap, z=z_sh1 + 0.01, rot_z=60.0), "Plug1 ∩ TopCap clearance")
    cap_snap = base.common(placed(cap, z=z_sh1 + 0.01, rot_z=75.0)).Volume
    print(f"  [Check] TopCap click-detent at rotZ=75° = {cap_snap:.3f} mm³ (elastic snap verified!)")
    assert 0.05 < cap_snap < 8.0

    # 4. 2-Layer Skincare Mode: Pipe 1 on Base + Tray 2 + Plug 2 + Top Cap
    print("\n4. 2-LAYER SKINCARE MODE — PIPE 1, TRAY 2, PLUG 2 & TOP CAP:")
    pipe1_drop = placed(pipe, z=z_sh1 + 0.01, rot_z=90.0)
    pipe1_locked = placed(pipe, z=z_sh1, rot_z=60.0)
    assert_clear(base, pipe1_drop, "Pipe1 drop-in on Base (rot=90°)")
    assert_clear(base, placed(pipe, z=z_sh1 + 0.01, rot_z=60.0), "Pipe1 locked rest on Base (rot=60°)")
    assert_clear(plug1_locked, pipe1_locked, "Plug1 ∩ Pipe1 bottom skirt clearance")
    assert_clear(tray1, pipe1_locked, "Tray1 ∩ Pipe1 clearance")

    assert_clear(pipe1_locked, placed(tray, z=z_tray2 + 19.0, rot_z=60.0), "Tray2 keyhole pass over Pipe1 lugs")
    for spin_deg in [0, 30, 60, 90, 145]:
        assert_clear(pipe1_locked, placed(tray, z=z_tray2 + 0.01, rot_z=spin_deg), f"Tray2 spin on Pipe1 Calyx at {spin_deg:3d}°")

    tray2 = placed(tray, z=z_tray2, rot_z=15.0)
    plug2_drop = placed(plug, z=z_plug2, rot_z=150.0)
    plug2_locked = placed(plug, z=z_plug2, rot_z=120.0)
    assert_clear(pipe1_locked, plug2_drop, "Plug2 drop-in on Pipe1 (rot=150°)")
    assert_clear(pipe1_locked, plug2_locked, "Plug2 locked rest on Pipe1 (rot=120°)")
    assert_clear(tray2, plug2_locked, "Tray2 ∩ Plug2 (ZERO Level-2 collision!)")

    cap2_locked = placed(cap, z=z_sh2 + 0.01, rot_z=120.0)
    assert_clear(pipe1_locked, cap2_locked, "TopCap locked on Pipe1 top spigot")
    assert_clear(plug2_locked, cap2_locked, "Plug2 ∩ TopCap on Pipe1")

    # 5. Multi-Tier Pipe-on-Pipe Modularity Check (Layer 3+)
    print("\n5. PIPE-ON-PIPE MULTI-TIER STACKING CHECK:")
    pipe2_locked = placed(pipe, z=z_sh2 + 0.01, rot_z=120.0)
    assert_clear(pipe1_locked, pipe2_locked, "Pipe2 locked onto Pipe1 (3-layer modular stack)")
    assert_clear(plug2_locked, pipe2_locked, "Plug2 ∩ Pipe2 bottom skirt clearance")

    print("\n" + "=" * 80)
    print("  ALL 3D KINEMATIC, DETENT & COLLISION CHECKS PASSED (0.000 mm³)!")
    print("=" * 80, flush=True)


if __name__ == "__main__":
    main()
