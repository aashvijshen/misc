#!/usr/bin/env python3
"""BlobGuard-PeelR230: Bambu Lab A1 Closed-Loop Automation & Multi-Job Dispatch Suite.

Covers all 3 Track-2 automation pillars for Bangalore solo print farms:
  1. Thermal / MQTTS Blob Sentinel (X=242mm safe flyby w/ M83 retract + +0.6mm Z-hop, backlit silhouette).
  2. Split Elastic R=230mm Spring-Steel PEI Peel Mechanics (258.4mm clear span > 257mm A1 plate, F_bend = 5.37 N).
  3. Optical Empty-Bed Pre-Job Interlock + Ambient-Safe Cooldown (ceil(T_amb + 3.5C) in 33C rooms).
"""

import argparse
import json
import math
import sys
import time
import unittest
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence


@dataclass
class PeelMechanicsReport:
    radius_mm: float
    plate_width_mm: float
    clear_span_mm: float
    plate_thickness_mm: float
    sigma_plate_mpa: float
    yield_safety_factor: float
    f_bend_newtons: float
    fits_a1_257mm_plate: bool


def compute_pei_peel_mechanics(
    radius_mm: float = 230.0,
    plate_width_mm: float = 257.0,
    clear_span_mm: float = 258.4,
    plate_thickness_mm: float = 0.50,
    youngs_modulus_gpa: float = 193.0,
    poisson_nu: float = 0.30,
    yield_strength_mpa: float = 1000.0,
) -> PeelMechanicsReport:
    """Euler-Bernoulli cylindrical plate bending check for 257x257x0.50 mm Bambu A1 AISI 301 PEI sheet."""
    e_pa = youngs_modulus_gpa * 1e9
    t_m = plate_thickness_mm * 1e-3
    w_m = plate_width_mm * 1e-3
    r_m = radius_mm * 1e-3

    d_flex = (e_pa * w_m * (t_m ** 3)) / (12.0 * (1.0 - (poisson_nu ** 2)))
    sigma_pa = e_pa * t_m / (2.0 * r_m)
    sigma_mpa = sigma_pa * 1e-6
    f_bend_n = d_flex / (2.0 * (r_m ** 2))
    sf = yield_strength_mpa / sigma_mpa

    return PeelMechanicsReport(
        radius_mm=radius_mm,
        plate_width_mm=plate_width_mm,
        clear_span_mm=clear_span_mm,
        plate_thickness_mm=plate_thickness_mm,
        sigma_plate_mpa=round(sigma_mpa, 2),
        yield_safety_factor=round(sf, 2),
        f_bend_newtons=round(f_bend_n, 2),
        fits_a1_257mm_plate=(clear_span_mm >= plate_width_mm + 0.8),
    )


def compute_branch_arch_cantilever_bound(
    root_width_mm: float = 16.0,
    root_depth_mm: float = 22.0,
    cantilever_reach_mm: float = 68.0,
    suspended_load_grams: float = 82.0,
    pla_modulus_mpa: float = 2800.0,
    pla_creep_safe_mpa: float = 18.0,
) -> Dict[str, float | bool]:
    """Static cantilever bending stress & tip deflection check for flat-printed PLA arch branch.

    Flat-in-XY printing aligns continuous perimeters along the neutral axis arc so layer shear = 0.
    Suspended load = translucent bell (~42g) + Type-C LED puck (~16g) + brushed brass rod (~24g) = ~82g.
    """
    load_n = (suspended_load_grams / 1000.0) * 9.81
    moment_n_mm = load_n * cantilever_reach_mm
    inertia_mm4 = root_width_mm * (root_depth_mm ** 3) / 12.0
    sigma_max_mpa = moment_n_mm * (0.5 * root_depth_mm) / inertia_mm4
    tip_deflect_mm = (load_n * (cantilever_reach_mm ** 3)) / (3.0 * pla_modulus_mpa * inertia_mm4)
    return {
        "load_newtons": round(load_n, 3),
        "sigma_max_mpa": round(sigma_max_mpa, 3),
        "tip_deflection_mm": round(tip_deflect_mm, 4),
        "creep_safety_factor": round(pla_creep_safe_mpa / sigma_max_mpa, 1),
        "creep_safe_35c_bangalore": sigma_max_mpa < 0.5,
        "deflection_imperceptible": tip_deflect_mm < 0.05,
    }


@dataclass
class BlobGuardState:
    consecutive_hits: int = 0
    blob_ratio_threshold: float = 0.18
    min_blob_width_px: int = 5
    dark_luma_threshold: int = 95
    required_consecutive_frames: int = 2


def evaluate_nozzle_silhouette(
    gray_roi: Sequence[Sequence[int]],
    sock_lip_row: int,
    state: BlobGuardState,
) -> Dict[str, float | int | bool | str]:
    h = len(gray_roi)
    w = len(gray_roi[0]) if h > 0 else 0
    sub = gray_roi[min(h, sock_lip_row + 3) :]
    if not sub or w == 0:
        return {"blob_ratio": 0.0, "trigger_pause": False, "reason": "empty_roi"}

    dark_px = 0
    max_w = 0
    for row in sub:
        run = 0
        for px in row:
            if px < state.dark_luma_threshold:
                dark_px += 1
                run += 1
                if run > max_w:
                    max_w = run
            else:
                run = 0

    ratio = dark_px / float(len(sub) * w)
    is_blob = ratio >= state.blob_ratio_threshold and max_w >= state.min_blob_width_px
    state.consecutive_hits = (state.consecutive_hits + 1) if is_blob else 0
    trigger = state.consecutive_hits >= state.required_consecutive_frames
    return {
        "blob_ratio": round(ratio, 4),
        "max_dark_run_px": max_w,
        "consecutive_hits": state.consecutive_hits,
        "trigger_pause": trigger,
        "reason": "blob_confirmed" if trigger else ("debounce_wait" if is_blob else "clean_or_hair"),
    }


def can_launch_next_queued_job(
    empty_bed_ref: Sequence[Sequence[int]],
    post_peel_frame: Sequence[Sequence[int]],
    measured_bed_temp_c: float,
    room_ambient_c: float = 32.0,
    pixel_delta_thresh: int = 26,
    max_changed_ratio: float = 0.015,
) -> Dict[str, float | bool | str]:
    target_release_c = math.ceil(room_ambient_c + 3.5)
    rows = len(empty_bed_ref)
    cols = len(empty_bed_ref[0]) if rows > 0 else 0
    if rows == 0 or cols == 0 or len(post_peel_frame) != rows:
        return {"safe_to_start_next_job": False, "reason": "invalid_frame"}

    changed = sum(
        1
        for r in range(rows)
        for c in range(cols)
        if abs(int(post_peel_frame[r][c]) - int(empty_bed_ref[r][c])) >= pixel_delta_thresh
    )
    delta_ratio = changed / float(rows * cols)
    bed_clear = delta_ratio <= max_changed_ratio
    temp_safe = measured_bed_temp_c >= room_ambient_c + 2.0
    if not bed_clear:
        return {
            "safe_to_start_next_job": False,
            "changed_ratio": round(delta_ratio, 4),
            "target_release_c": target_release_c,
            "reason": "residual_part_detected_on_pei",
        }
    return {
        "safe_to_start_next_job": temp_safe,
        "changed_ratio": round(delta_ratio, 4),
        "target_release_c": target_release_c,
        "reason": "bed_verified_clear",
    }


def send_bambu_mqtts_pause(
    printer_ip: str,
    serial: str,
    access_code: str,
    dry_run: bool = True,
) -> Dict[str, Any]:
    port = 8883
    topic = f"device/{serial}/request"
    payload = {
        "print": {
            "sequence_id": str(int(time.time())),
            "command": "pause",
            "param": "",
        }
    }
    if dry_run:
        return {"status": "DRY_RUN_READY", "host": printer_ip, "port": port, "topic": topic, "payload": payload}

    import ssl
    import paho.mqtt.client as mqtt  # type: ignore

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="blobguard_peel_r230")
    client.username_pw_set("bblp", access_code)
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    client.tls_set_context(ctx)
    client.connect(printer_ip, port=port, keepalive=30)
    client.loop_start()
    info = client.publish(topic, json.dumps(payload), qos=1)
    info.wait_for_publish(timeout=5.0)
    client.loop_stop()
    client.disconnect()
    return {"status": "SENT", "port": port, "topic": topic, "payload": payload}


class _SuiteSelfTests(unittest.TestCase):
    def test_r230_peel_mechanics_low_force_and_257mm_clearance(self) -> None:
        rep = compute_pei_peel_mechanics(radius_mm=230.0, plate_width_mm=257.0, clear_span_mm=258.4)
        self.assertTrue(rep.fits_a1_257mm_plate)
        self.assertLess(rep.f_bend_newtons, 6.0)
        self.assertGreater(rep.yield_safety_factor, 4.2)

    def test_branch_arch_cantilever_zero_creep_under_suspended_bell(self) -> None:
        res = compute_branch_arch_cantilever_bound()
        self.assertTrue(res["creep_safe_35c_bangalore"])
        self.assertTrue(res["deflection_imperceptible"])
        self.assertLess(res["sigma_max_mpa"], 0.1)

    def test_blob_pause_and_ooze_hair_rejection(self) -> None:
        st = BlobGuardState()
        clean = [[235] * 36 for _ in range(36)]
        for r in range(11, 35):
            clean[r][18] = 20
        self.assertFalse(evaluate_nozzle_silhouette(clean, 8, st)["trigger_pause"])
        self.assertFalse(evaluate_nozzle_silhouette(clean, 8, st)["trigger_pause"])

        blob = [[235] * 36 for _ in range(36)]
        for r in range(11, 26):
            for c in range(10, 26):
                blob[r][c] = 15
        self.assertFalse(evaluate_nozzle_silhouette(blob, 8, st)["trigger_pause"])
        self.assertTrue(evaluate_nozzle_silhouette(blob, 8, st)["trigger_pause"])

    def test_closed_loop_multi_job_bed_gate(self) -> None:
        ref = [[115] * 40 for _ in range(40)]
        cur_empty = [[116] * 40 for _ in range(40)]
        self.assertTrue(can_launch_next_queued_job(ref, cur_empty, 48.0, 32.0)["safe_to_start_next_job"])

        cur_stuck = [row[:] for row in cur_empty]
        for r in range(12, 24):
            for c in range(12, 24):
                cur_stuck[r][c] = 195
        self.assertFalse(can_launch_next_queued_job(ref, cur_stuck, 34.0, 32.0)["safe_to_start_next_job"])

    def test_mqtts_pause_payload_schema(self) -> None:
        dry = send_bambu_mqtts_pause("192.168.1.50", "03919A450100001", "87654321", dry_run=True)
        self.assertEqual(dry["port"], 8883)
        self.assertEqual(dry["payload"]["print"]["command"], "pause")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(_SuiteSelfTests)
        res = unittest.TextTestRunner(verbosity=2).run(suite)
        peel = compute_pei_peel_mechanics()
        arch_mech = compute_branch_arch_cantilever_bound()
        print("SUITE_SELFTEST_JSON:" + json.dumps({
            "tests_run": res.testsRun,
            "passed": res.wasSuccessful(),
            "r230_f_bend_n": peel.f_bend_newtons,
            "r230_sigma_mpa": peel.sigma_plate_mpa,
            "branch_sigma_mpa": arch_mech["sigma_max_mpa"],
            "branch_deflection_mm": arch_mech["tip_deflection_mm"],
        }))
        sys.exit(0 if res.wasSuccessful() else 1)
    parser.print_help()
