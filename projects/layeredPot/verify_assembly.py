#!/usr/bin/env python3
"""Programmatic 3D CAD Multi-Part Collision, Tolerance, Manifold & Drainage Audit for layeredPot."""

import math
import os
import subprocess
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Mesh
import Part

from design import PARAMS, PROJECT_DIR, seat_step_offset


def load_shape(name):
    fcstd_path = os.path.join(PROJECT_DIR, f"{name}.FCStd")
    doc = App.openDocument(fcstd_path)
    shape = doc.Objects[0].Shape.copy()
    App.closeDocument(doc.Name)
    return shape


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
    print(f"  [Collision Check] {label:56s} -> {status}", flush=True)
    assert vol < tol, f"Mechanical interference in '{label}': {vol:.4f} mm³"


def audit_stl_manifold():
    """Audits every exported printable STL for exact mesh dimensions and 2-manifold watertightness."""
    print("\n1. STL MESH DIMENSIONS & 2-MANIFOLD WATERTIGHTNESS AUDIT:")
    for name in ["reservoir_base", "middle_tier", "planter_bowl", "full_assembly"]:
        stl_path = os.path.join(PROJECT_DIR, f"{name}.stl")
        m = Mesh.Mesh(stl_path)
        bb = m.BoundBox
        is_solid = m.isSolid()
        has_non_manifolds = m.hasNonManifolds()
        print(
            f"  [{name:14s}] Facets={m.CountFacets:6d} | "
            f"Exact Dim={bb.XLength:6.2f} x {bb.YLength:6.2f} x {bb.ZLength:6.2f} mm "
            f"(Zmin={bb.ZMin:+.3f}) | Solid={is_solid} | NonManifold={has_non_manifolds}"
        )
        assert is_solid and not has_non_manifolds, f"Mesh {name}.stl is NOT watertight 2-manifold!"
        if name != "full_assembly":
            assert abs(bb.ZMin) < 1e-3, f"Mesh {name}.stl does not lie flat on Z=0!"


def main():
    print("=" * 84)
    print("  3D CAD COLLISION, STACKING & DRAINAGE SIMULATION — layeredPot")
    print("=" * 84, flush=True)

    audit_stl_manifold()

    base = load_shape("reservoir_base")
    mid = load_shape("middle_tier")
    bowl = load_shape("planter_bowl")

    # 2. 2-Tier Configuration (Reservoir Base + Planter Bowl)
    print("\n2. 2-TIER CONFIGURATION (Reservoir Base + Planter Bowl):")
    z_bowl_on_base = seat_step_offset(PARAMS["base_total_h"])
    z_bowl_tight = seat_step_offset(PARAMS["base_total_h"], clearance=0.02)
    z_bowl_overpress = seat_step_offset(PARAMS["base_total_h"], clearance=-0.25)

    for rot in [0, 40, 90, 120, 180, 275]:
        assert_clear(
            base,
            placed(bowl, z=z_bowl_on_base, rot_z=rot),
            f"2-Tier Base ∩ Bowl @ nominal Z={z_bowl_on_base:.2f}mm (rot={rot:3d}°)",
        )
    assert_clear(
        base,
        placed(bowl, z=z_bowl_tight, rot_z=0),
        f"2-Tier Base ∩ Bowl @ tight gravity rest +0.02mm (Z={z_bowl_tight:.2f}mm)",
    )
    stop_vol = base.common(placed(bowl, z=z_bowl_overpress)).Volume
    print(
        f"  [Positive Stop]   Base ∩ Bowl @ -0.25mm past seat -> {stop_vol:.2f} mm³ (>0 = SOLID STOP!)"
    )
    assert stop_vol > 50.0, "Failed positive mechanical seating stop check!"

    # 3. 3-Tier Configuration (Reservoir Base + Middle Tier + Planter Bowl)
    print("\n3. 3-TIER CONFIGURATION (Reservoir Base + Middle Tier + Planter Bowl):")
    z_mid1 = seat_step_offset(PARAMS["base_total_h"])
    z_bowl_3t = z_mid1 + seat_step_offset(PARAMS["mid_total_h"])

    mid1 = placed(mid, z=z_mid1)
    bowl_3t = placed(bowl, z=z_bowl_3t)

    assert_clear(base, mid1, f"3-Tier Base ∩ MiddleTier @ Z={z_mid1:.2f}mm")
    assert_clear(
        base,
        placed(mid, z=seat_step_offset(PARAMS["base_total_h"], clearance=0.02)),
        "3-Tier Base ∩ MiddleTier @ tight +0.02mm clearance",
    )
    assert_clear(mid1, bowl_3t, f"3-Tier MiddleTier ∩ PlanterBowl @ Z={z_bowl_3t:.2f}mm")
    assert_clear(
        mid1,
        placed(bowl, z=z_mid1 + seat_step_offset(PARAMS["mid_total_h"], clearance=0.02)),
        "3-Tier MiddleTier ∩ PlanterBowl @ tight +0.02mm clearance",
    )
    assert_clear(base, bowl_3t, "3-Tier Base ∩ PlanterBowl non-interference")

    # 4. 4-Tier Multi-Stack Configuration (Base + MiddleTier 1 + MiddleTier 2 + Bowl)
    print("\n4. 4-TIER MULTI-STACK MODULARITY CHECK (Base + 2x MiddleTier + PlanterBowl):")
    z_mid2 = z_mid1 + seat_step_offset(PARAMS["mid_total_h"])
    z_bowl_4t = z_mid2 + seat_step_offset(PARAMS["mid_total_h"])
    mid2 = placed(mid, z=z_mid2)
    bowl_4t = placed(bowl, z=z_bowl_4t)

    assert_clear(mid1, mid2, f"4-Tier MiddleTier_1 ∩ MiddleTier_2 @ Z={z_mid2:.2f}mm")
    assert_clear(mid2, bowl_4t, f"4-Tier MiddleTier_2 ∩ PlanterBowl @ Z={z_bowl_4t:.2f}mm")
    assert_clear(base, mid2, "4-Tier Base ∩ MiddleTier_2 non-interference")
    print(f"  [Envelope Check]  4-Tier Total Stacked Height = {z_bowl_4t + PARAMS['bowl_total_h']:.2f} mm")

    # 5. Functional Drainage & Water Capacity Verification
    print("\n5. DRAINAGE FUNNEL & RESERVOIR CAPACITY VERIFICATION:")
    max_drain_outer_r = (PARAMS["drain_bolt_circle_dia"] + PARAMS["drain_hole_dia"]) / 2.0
    spout_inner_r = PARAMS["mid_spout_id"] / 2.0
    radial_drip_margin = spout_inner_r - max_drain_outer_r
    print(
        f"  [Drainage Alignment] Bowl drain outer R={max_drain_outer_r:.1f}mm vs "
        f"MiddleTier spout inner R={spout_inner_r:.1f}mm -> +{radial_drip_margin:.1f}mm drip margin (PASS)"
    )
    assert radial_drip_margin >= 5.0, "Insufficient drip clearance inside middle_tier!"

    # Compute exact water volume inside reservoir_base up to Z = z_bowl_on_base - 5.0 mm (5mm air gap below bowl foot)
    safe_water_z = z_bowl_on_base - 5.0
    z_floor = PARAMS["base_floor_t"]
    z_eq = PARAMS["base_equator_z"]
    r_in_eq = PARAMS["max_dia"] / 2.0 - PARAMS["wall_thickness"]
    r_in_floor = r_in_eq - (z_eq - z_floor)
    # Volume of lower internal frustum (z_floor -> z_eq) + partial upper frustum (z_eq -> safe_water_z)
    h1 = z_eq - z_floor
    v1 = (math.pi * h1 / 3.0) * (r_in_floor**2 + r_in_floor * r_in_eq + r_in_eq**2)
    r_throat = PARAMS["socket_throat_dia"] / 2.0
    z_throat = PARAMS["base_total_h"] - PARAMS["socket_lip_h"] - (
        (PARAMS["socket_rim_in_dia"] - PARAMS["socket_throat_dia"]) / 2.0
    )
    r_at_water = r_in_eq - (r_in_eq - r_throat) * ((safe_water_z - z_eq) / (z_throat - z_eq))
    h2 = safe_water_z - z_eq
    v2 = (math.pi * h2 / 3.0) * (r_in_eq**2 + r_in_eq * r_at_water + r_at_water**2)
    water_ml = (v1 + v2) / 1000.0
    print(
        f"  [Water Reservoir]    Safe fill height Z={safe_water_z:.1f}mm (5mm air gap below bowl) -> "
        f"{water_ml:.0f} mL capacity!"
    )
    assert water_ml >= 400.0

    print("\n" + "=" * 84)
    print("  ALL COLLISION, STACKING, MANIFOLD & DRAINAGE CHECKS PASSED (0.000 mm³)!")
    print("=" * 84)


if __name__ == "__main__":
    main()
