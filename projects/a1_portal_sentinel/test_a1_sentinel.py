#!/usr/bin/env python3
"""Automated Unit Tests for `a1_sentinel.py` (MCTS Node 57 / 55)."""

import re
import unittest
from a1_sentinel import (
    _encode_mqtt_varlen,
    build_bambu_lan_dev_mqtt_pause_payload,
    build_mqtt311_connect_packet,
    build_mqtt311_publish_qos0_packet,
    connack_accepted,
    detect_parked_layer_spaghetti_or_blob,
    evaluate_ambient_delta_cooldown,
    generate_zero_nozzle_load_portal_sweep_gcode,
    publish_over_stream,
    verify_empty_bed_interlock,
)


class FakeStream:
    """Stands in for the TLS socket: replays one canned broker reply and records what was written."""

    def __init__(self, reply: bytes):
        self.reply = reply
        self.written = []

    def sendall(self, data: bytes):
        self.written.append(bytes(data))

    def recv(self, _n: int) -> bytes:
        return self.reply


def make_grid(w: int, h: int, base: float = 0.22) -> list:
    return [[base + 0.01 * ((x + y) % 3) for x in range(w)] for y in range(h)]


class TestA1PortalSentinel(unittest.TestCase):
    def test_bangalore_34c_summer_never_deadlocks(self):
        # At 34.0 C Bangalore summer afternoon, naive <31 C waits hang forever,
        # whereas Ambient-Delta targets 38.0 C and clears cleanly once bed hits 37.6 C!
        wait_state = evaluate_ambient_delta_cooldown(t_bed_c=43.0, t_amb_est_c=34.0, elapsed_s=120.0)
        self.assertFalse(wait_state.ready_to_sweep)
        self.assertAlmostEqual(wait_state.target_bed_c, 38.0)

        ready_state = evaluate_ambient_delta_cooldown(t_bed_c=37.6, t_amb_est_c=34.0, elapsed_s=235.0)
        self.assertTrue(ready_state.ready_to_sweep)
        self.assertFalse(ready_state.used_timeout_fallback)

    def test_timeout_fallback_near_asymptote(self):
        fallback = evaluate_ambient_delta_cooldown(t_bed_c=35.5, t_amb_est_c=31.0, elapsed_s=485.0)
        self.assertTrue(fallback.ready_to_sweep)
        self.assertTrue(fallback.used_timeout_fallback)

    def test_empty_bed_ssim_interlock_blocks_stuck_remnant(self):
        bare_pei = make_grid(32, 32, 0.20)
        clean_after = make_grid(32, 32, 0.202)
        ok_res = verify_empty_bed_interlock(bare_pei, clean_after)
        self.assertTrue(ok_res["bed_clear"])
        self.assertEqual(ok_res["action"], "DISPATCH_NEXT_PLATE")

        # Simulate a small un-ejected dark PLA remnant stuck in center of Textured PEI
        stuck_after = make_grid(32, 32, 0.20)
        for y in range(12, 20):
            for x in range(12, 20):
                stuck_after[y][x] = 0.68
        blocked_res = verify_empty_bed_interlock(bare_pei, stuck_after)
        self.assertFalse(blocked_res["bed_clear"])
        self.assertEqual(blocked_res["action"], "HOLD_QUEUE_AND_FLASH_DLIGHT_RED")

    def test_spaghetti_detection_and_lan_dev_mqtts_payload(self):
        expected = make_grid(24, 24, 0.18)
        normal_frame = make_grid(24, 24, 0.182)
        ok = detect_parked_layer_spaghetti_or_blob(expected, normal_frame, above_nozzle_band_energy=0.012)
        self.assertFalse(ok["anomaly_detected"])
        self.assertEqual(ok["recommended_mqtt_command"], "continue")

        spaghetti_frame = make_grid(24, 24, 0.18)
        for y in range(4, 18, 2):
            for x in range(3, 21):
                spaghetti_frame[y][x] = 0.75
        bad = detect_parked_layer_spaghetti_or_blob(expected, spaghetti_frame, above_nozzle_band_energy=0.082)
        self.assertTrue(bad["anomaly_detected"])
        self.assertEqual(bad["recommended_mqtt_command"], "pause")

        mqtt_spec = build_bambu_lan_dev_mqtt_pause_payload(sequence_id=42)
        self.assertEqual(mqtt_spec["broker_port"], 8883)
        self.assertTrue(mqtt_spec["tls_required"])
        self.assertEqual(mqtt_spec["username"], "bblp")
        self.assertTrue(mqtt_spec["requires_lan_only_and_developer_mode"])
        self.assertEqual(mqtt_spec["payload"]["print"]["command"], "pause")

    def test_wide_part_refused_and_sloth_footprint_accepted_zero_nozzle_load(self):
        with self.assertRaises(ValueError):
            # rotating_organizer Ø250mm must never be swept!
            generate_zero_nozzle_load_portal_sweep_gcode(max_part_xy_mm=250.0, part_height_mm=68.0)

        # Sloth Hydro-Propagator body (62.5 mm XY, 84.0 mm Z) passes cleanly with toolhead parked at Z=99mm
        # AND sweeps strictly from Y=254 -> Y=4/Y=2 so parts eject off the Y=0 FRONT edge (away from rear cable)!
        gcode = generate_zero_nozzle_load_portal_sweep_gcode(max_part_xy_mm=62.5, part_height_mm=84.0)
        joined = "\n".join(gcode)
        self.assertIn("G1 Z99.0", joined)
        self.assertLess(joined.index("G1 X0 Y254"), joined.index("G1 Y4"))
        self.assertIn("G1 Y2 ", joined)

    def test_sweep_never_lowers_the_gantry_into_printed_parts(self):
        # Regression: a draft of this routine drove `G1 Z2.0` with 84 mm parts still on the bed to
        # "carry" a blade that has no carrier in CAD. Every Z move must stay above the parts.
        part_h = 84.0
        gcode = generate_zero_nozzle_load_portal_sweep_gcode(max_part_xy_mm=62.5, part_height_mm=part_h)
        z_moves = [float(m.group(1)) for line in gcode for m in [re.match(r"G1 Z([0-9.]+)", line)] if m]
        self.assertTrue(z_moves, "expected at least one Z park move")
        self.assertGreaterEqual(min(z_moves), part_h + 15.0)

    def test_mqtt311_packets_match_hand_derived_spec_vectors(self):
        # Vectors written out from the MQTT 3.1.1 packet layouts, independent of the encoder.
        self.assertEqual(
            build_mqtt311_connect_packet("c", "u", "p", keepalive_s=60),
            bytes.fromhex("10 13 0004 4d515454 04 c2 003c 0001 63 0001 75 0001 70"),
        )
        self.assertEqual(build_mqtt311_publish_qos0_packet("a/b", b"hi"), bytes.fromhex("30 07 0003 612f62 6869"))
        for length, encoded in ((0, "00"), (127, "7f"), (128, "8001"), (16383, "ff7f"), (16384, "808001")):
            self.assertEqual(_encode_mqtt_varlen(length), bytes.fromhex(encoded))

    def test_publish_reports_sent_only_after_broker_accepts(self):
        self.assertTrue(connack_accepted(bytes.fromhex("20020000")))
        for bad in ("20020005", "20020004", "2002", "", "30020000"):
            self.assertFalse(connack_accepted(bytes.fromhex(bad)), bad)

        ok = FakeStream(bytes.fromhex("20020000"))
        res = publish_over_stream(ok, "12345678", "device/SN/request", b"{}")
        self.assertTrue(res["sent"])
        self.assertFalse(res["delivery_confirmed"])
        self.assertEqual([w[0] for w in ok.written], [0x10, 0x30, 0xE0])

        refused = FakeStream(bytes.fromhex("20020005"))  # return code 5 = not authorised (wrong access code)
        res = publish_over_stream(refused, "wrong", "device/SN/request", b"{}")
        self.assertFalse(res["sent"])
        self.assertEqual([w[0] for w in refused.written], [0x10], "must not publish after a refused CONNECT")


if __name__ == "__main__":
    unittest.main()
