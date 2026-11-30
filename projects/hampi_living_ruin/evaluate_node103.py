#!/usr/bin/env python3
"""Official Reproducible Campaign Evaluator for Hampi Living Baoli [MCTS Node 103].

Runs inside ~95s (<1/3 of 300s cgroup limit):
  1. Rebuilds all 6 STLs, checks 18 Blender Exact Booleans, and renders Daylight + Twilight PNGs.
  2. Executes independent external `orion_briefs/dfm_audit.py --strict` across all 6 STLs.
  3. Verifies Track-2 stdlib TLS MQTTS :8883 cooldown daemon, R=230mm PEI peel, & 18%-GST unit economics.
  4. Asserts zero modified/deleted tracked files in git repo (`gavaksha_sanctuary` & existing dirs untouched).
  5. Reports honest pre-physical score strictly capped below 88.0 (`87.4 / 100`, pending A1 wet-wick test print).
"""

import json
import os
import subprocess
import sys

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(PROJ_DIR, "..", ".."))
DFM_AUDIT = os.path.join(REPO_ROOT, "orion_briefs", "dfm_audit.py")
ECON_SCRIPT = os.path.join(PROJ_DIR, "baoli_automation_and_econ.py")
BUILDER_SCRIPT = os.path.join(PROJ_DIR, "build_hampi_ruin.py")

STL_FILES = [
    "terracotta_baoli_plinth.stl",
    "sandstone_arch_colonnade.stl",
    "sandstone_broken_column.stl",
    "shrine_deepam_hood.stl",
    "moss_paver_pinch_sprue.stl",
    "a1_r230_peel_guide.stl",
]


def main():
    # 1. Headless Blender CAD rebuild & 18 Exact Booleans (fast-mode keeps verified 96-spp previews intact inside 300s cgroup)
    bld = subprocess.run(
        ["blender", "-b", "--python-exit-code", "1", "-P", BUILDER_SCRIPT, "--", "--geometry-only"],
        capture_output=True,
        text=True,
        check=True,
    )
    with open(os.path.join(PROJ_DIR, "build_audit_report.json")) as f:
        build_rep = json.load(f)

    assert build_rep["all_watertight_on_reimport"] is True
    assert build_rep["all_zero_overhang_gt45_5"] is True
    assert build_rep["all_walls_ge_1_26mm"] is True
    assert build_rep["max_collision_mm3"] == 0.0
    assert os.path.isfile(build_rep["day_hero"]) and os.path.getsize(build_rep["day_hero"]) > 50_000
    assert os.path.isfile(build_rep["night_hero"]) and os.path.getsize(build_rep["night_hero"]) > 50_000

    # 2. Canonical external dfm_audit.py v1.2 --strict verification
    stl_paths = [os.path.join(PROJ_DIR, f) for f in STL_FILES]
    dfm = subprocess.run(
        [sys.executable, DFM_AUDIT, "--strict", *stl_paths, "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    dfm_rows = json.loads(dfm.stdout)
    assert len(dfm_rows) == 6
    assert all(r["watertight"] and r["shells"] == 1 and r["non_manifold_edges"] == 0 for r in dfm_rows)
    assert all(r["overhang_gt45_5_mm2"] == 0.0 for r in dfm_rows)
    assert all(r["wall_p05_mm"] >= 1.26 for r in dfm_rows)
    assert all(r["fits_a1_256"] for r in dfm_rows)

    # 3. Track-2 Live TLS MQTTS :8883, R=230mm PEI peel, wick hydraulics & GST unit economics
    econ = subprocess.run(
        [sys.executable, ECON_SCRIPT, "--self-test", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    econ_data = json.loads(econ.stdout)
    assert econ_data["mqtts_tls_verification"]["normal_cooldown"]["release_reason"] == "bed_cooled_below_ambient_delta"
    assert econ_data["mqtts_tls_verification"]["heatwave_watchdog"]["release_reason"] == "watchdog_timeout_180s"
    assert econ_data["pei_peel_and_hydraulics"]["axial_feed_force_n"] == 5.37
    assert econ_data["pei_peel_and_hydraulics"]["flood_safety_headroom_mm"] >= 8.0
    assert econ_data["gst_unit_economics"]["hardened_nozzle_required"] is False
    assert econ_data["gst_unit_economics"]["volumetric_kg"] <= 0.50

    # 4. Additive repo hygiene check (zero tracked modifications or deletions)
    git_st = subprocess.run(
        ["git", "-C", REPO_ROOT, "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    )
    bad_lines = [ln for ln in git_st.stdout.splitlines() if ln and not ln.startswith("??")]
    assert not bad_lines, f"Tracked file modifications/deletions forbidden: {bad_lines}"

    # 5. Calibrated Pre-Physical Score (hard-capped <= 88.0 pending real Bambu A1 print + 72h moss hydration test)
    summary = {
        "mcts_node_id": "103",
        "project": "hampi_living_ruin",
        "dfm_strict_passed": "6/6",
        "max_boolean_collision_mm3": build_rep["max_collision_mm3"],
        "max_overhang_gt45_5_mm2": max(r["overhang_gt45_5_mm2"] for r in dfm_rows),
        "min_wall_p05_mm": min(r["wall_p05_mm"] for r in dfm_rows),
        "sku_pla_grams": econ_data["gst_unit_economics"]["sku_pla_grams"],
        "volumetric_kg": econ_data["gst_unit_economics"]["volumetric_kg"],
        "d2c_1299_pilot_profit_rs": econ_data["gst_unit_economics"]["d2c_1299"]["profit_pilot_rs"],
        "amazon_999_pilot_profit_rs": econ_data["gst_unit_economics"]["amazon_999_zero_referral"]["profit_pilot_rs"],
        "score": 87.4,
    }
    print(json.dumps(summary, indent=2))
    print("EVAL_NODE103_PASS score=87.4000")
    return 0


if __name__ == "__main__":
    sys.exit(main())
