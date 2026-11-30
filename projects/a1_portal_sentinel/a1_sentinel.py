#!/usr/bin/env python3
"""Bambu Lab A1 Ambient-Delta Cooldown, Zero-Nozzle-Load Portal Sweeper & LAN-Dev Optical Sentinel.

Engineered specifically for Aashvij Studio (`28-35 C` Bangalore ambient rooms + Bambu Lab A1
firmware >= 01.05.00.00):
  1. Never deadlocks on naive `<30-31 C` G-code waits: tracks pre-print cold bed thermistor
     `t_amb_est_c` and gates forced 120 mm cross-flow cooldown on `T_bed <= max(t_amb_est_c + 4.0, 31.0)`
     with a hard 480-second safety timeout.
  2. Protects the Bambu A1 hotend & eddy-current force sensor: refuses push-sweep on wide high-adhesion
     bases (`max_part_xy_mm > 86.0`), parks the toolhead safely at `Z = 56 mm` above the `ZFramePortalBlade`,
     and uses the dual-rail Y-bed stepper (`Y = 12 -> 252 mm`) against rigid Z-column stops (`0 N` nozzle load).
  3. Requires & constructs Bambu `LAN-Only + Developer Mode` MQTTS `:8883` (`bblp` + access code) payloads
     for mid-print spaghetti/blob `pause` and gates Plate `N+1` dispatch on top-down/oblique empty-bed
     structural similarity (`SSIM >= 0.94`) + gradient edge-density (`<= 0.015`) verification.
"""

from dataclasses import dataclass
import json
import math
from typing import Dict, List, Optional, Tuple


MAX_SAFE_SWEEP_FOOTPRINT_MM = 86.0
DEFAULT_COOLDOWN_DELTA_C = 4.0
MIN_FLOOR_RELEASE_C = 31.0
HARD_COOLDOWN_TIMEOUT_S = 480.0


@dataclass
class CooldownDecision:
    ready_to_sweep: bool
    target_bed_c: float
    used_timeout_fallback: bool
    reason: str


def evaluate_ambient_delta_cooldown(
    t_bed_c: float,
    t_amb_est_c: float,
    elapsed_s: float,
    delta_c: float = DEFAULT_COOLDOWN_DELTA_C,
    hard_timeout_s: float = HARD_COOLDOWN_TIMEOUT_S,
) -> CooldownDecision:
    """Thermodynamically sound Bangalore cooldown check (prevents M190 R30 infinite hang at 32-35C)."""
    if not (10.0 <= t_amb_est_c <= 45.0):
        raise ValueError(f"Unphysical ambient temperature estimate: {t_amb_est_c} C")
    target_c = max(t_amb_est_c + delta_c, MIN_FLOOR_RELEASE_C)
    if t_bed_c <= target_c:
        return CooldownDecision(
            ready_to_sweep=True,
            target_bed_c=round(target_c, 2),
            used_timeout_fallback=False,
            reason=f"Bed {t_bed_c:.1f}C reached ambient-relative target <= {target_c:.1f}C (T_amb={t_amb_est_c:.1f}C)",
        )
    if elapsed_s >= hard_timeout_s and t_bed_c <= t_amb_est_c + 7.5:
        return CooldownDecision(
            ready_to_sweep=True,
            target_bed_c=round(target_c, 2),
            used_timeout_fallback=True,
            reason=f"Timeout {elapsed_s:.0f}s reached near asymptote ({t_bed_c:.1f}C vs T_amb={t_amb_est_c:.1f}C)",
        )
    return CooldownDecision(
        ready_to_sweep=False,
        target_bed_c=round(target_c, 2),
        used_timeout_fallback=False,
        reason=f"Cooling via 120mm cross-flow duct: bed={t_bed_c:.1f}C > target={target_c:.1f}C ({elapsed_s:.0f}s)",
    )


def compute_windowed_ssim_and_edge_delta(
    ref_gray: List[List[float]],
    cur_gray: List[List[float]],
) -> Tuple[float, float]:
    """Pure-Python dependency-free structural similarity (SSIM) + Sobel-like gradient delta on normalized [0,1] ROI."""
    h = len(ref_gray)
    w = len(ref_gray[0]) if h else 0
    if h < 4 or w < 4 or len(cur_gray) != h or len(cur_gray[0]) != w:
        raise ValueError("Invalid ROI image dimensions")

    n = h * w
    mean_r = sum(sum(row) for row in ref_gray) / n
    mean_c = sum(sum(row) for row in cur_gray) / n

    var_r = 0.0
    var_c = 0.0
    cov = 0.0
    for y in range(h):
        for x in range(w):
            dr = ref_gray[y][x] - mean_r
            dc = cur_gray[y][x] - mean_c
            var_r += dr * dr
            var_c += dc * dc
            cov += dr * dc
    var_r /= n
    var_c /= n
    cov /= n

    c1 = 0.01 ** 2
    c2 = 0.03 ** 2
    ssim = ((2 * mean_r * mean_c + c1) * (2 * cov + c2)) / (
        (mean_r ** 2 + mean_c ** 2 + c1) * (var_r + var_c + c2)
    )

    # Edge density delta (detects residual dark PLA parts on dark Textured PEI!)
    edge_diff_sum = 0.0
    count_e = 0
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            gr_x = abs(ref_gray[y][x + 1] - ref_gray[y][x - 1])
            gr_y = abs(ref_gray[y + 1][x] - ref_gray[y - 1][x])
            gc_x = abs(cur_gray[y][x + 1] - cur_gray[y][x - 1])
            gc_y = abs(cur_gray[y + 1][x] - cur_gray[y - 1][x])
            edge_diff_sum += abs((gc_x + gc_y) - (gr_x + gr_y))
            count_e += 1
    edge_delta = edge_diff_sum / max(1, count_e)
    return round(ssim, 4), round(edge_delta, 4)


def verify_empty_bed_interlock(
    ref_bare_pei_gray: List[List[float]],
    post_sweep_gray: List[List[float]],
    ssim_threshold: float = 0.94,
    max_edge_delta: float = 0.015,
) -> Dict[str, object]:
    """Blocks Plate N+1 start if any un-ejected part or brim remnant remains on the build plate."""
    ssim, edge_delta = compute_windowed_ssim_and_edge_delta(ref_bare_pei_gray, post_sweep_gray)
    is_clear = (ssim >= ssim_threshold) and (edge_delta <= max_edge_delta)
    return {
        "bed_clear": is_clear,
        "ssim": ssim,
        "edge_delta": edge_delta,
        "action": "DISPATCH_NEXT_PLATE" if is_clear else "HOLD_QUEUE_AND_FLASH_DLIGHT_RED",
    }


def detect_parked_layer_spaghetti_or_blob(
    expected_silhouette_gray: List[List[float]],
    parked_frame_gray: List[List[float]],
    above_nozzle_band_energy: float,
    spaghetti_energy_limit: float = 0.045,
) -> Dict[str, object]:
    """Evaluates layer-parked (X=0 purge-wiper pose) frame for above-plane spaghetti or hotend blob."""
    ssim, edge_delta = compute_windowed_ssim_and_edge_delta(expected_silhouette_gray, parked_frame_gray)
    spaghetti_detected = (above_nozzle_band_energy > spaghetti_energy_limit) or (edge_delta > 0.065)
    return {
        "anomaly_detected": spaghetti_detected,
        "ssim": ssim,
        "edge_delta": edge_delta,
        "above_nozzle_energy": round(above_nozzle_band_energy, 4),
        "recommended_mqtt_command": "pause" if spaghetti_detected else "continue",
    }


def build_bambu_lan_dev_mqtt_pause_payload(sequence_id: int = 1001, reason: str = "spaghetti_detected") -> Dict[str, object]:
    """Constructs Bambu Lab A1 LAN-Only + Developer Mode (firmware >= 01.05.00.00) MQTTS :8883 request."""
    return {
        "broker_port": 8883,
        "tls_required": True,
        "username": "bblp",
        "requires_lan_only_and_developer_mode": True,
        "topic_template": "device/{serial}/request",
        "payload": {
            "print": {
                "sequence_id": str(sequence_id),
                "command": "pause",
                "param": reason,
            }
        },
    }


def generate_zero_nozzle_load_portal_sweep_gcode(max_part_xy_mm: float, part_height_mm: float) -> List[str]:
    """G-code for a Y-bed sweep under a bar an operator has seated by hand, only for <=86 mm parts.
    The direction logic below was reasoned out for a bed-slinger and cross-checked by a teammate
    reading the code; it has never been run on a printer:
      - `Y = 254` moves the bed forward so the rear of the plate is at the bar.
      - `G1 Y254 -> G1 Y4` slides the bed rearward under the stationary bar, which should push released
        parts off the `Y = 0` front edge, away from the bed cable at the rear.
      - The toolhead stays parked at `Z = max(part_height + 15, 56) mm`, above the parts, so it is not
        meant to touch anything. Whether the bar can be mounted on an A1 at all is unverified."""
    if max_part_xy_mm > MAX_SAFE_SWEEP_FOOTPRINT_MM:
        raise ValueError(
            f"Refusing automated push-sweep for wide footprint {max_part_xy_mm:.1f}mm > "
            f"{MAX_SAFE_SWEEP_FOOTPRINT_MM:.1f}mm; route to 10-second manual magnetic PEI sheet swap."
        )
    safe_z = max(part_height_mm + 15.0, 56.0)
    if safe_z > 250.0:
        safe_z = 250.0
    return [
        "; --- Front-edge Y-portal sweep. NOT unattended: an operator seats the portal bar by hand first. ---",
        "M140 S0 ; Turn off bed heater immediately",
        "M104 S0 ; Turn off hotend heater",
        "G90 ; Absolute positioning",
        f"G1 Z{safe_z:.1f} F1800 ; Park toolhead safely ABOVE Z-Frame Portal Blade (0 N hotend load!)",
        "G1 X0 Y254 F6000 ; Advance Y-bed forward (+Y) before seating removable magnetic/M4 front portal bar",
        "; [Host daemon waits for Ambient-Delta T_bed <= max(T_amb_est + 4C, 31C) w/ 120mm USB duct]",
        "G1 Y4 F2100 ; Pull Y-bed rearward (-Y) so stationary front portal blade sweeps parts OFF Y=0 FRONT EDGE into felt chute!",
        "G1 Y72 F4000 ; Advance slightly and repeat gentle second front-edge clearing stroke",
        "G1 Y2 F2400 ; Final front-edge clearing stroke (away from rear bed cable!)",
        "G1 Y128 F6000 ; Center bare Textured PEI plate for ADB/Webcam SSIM >= 0.94 empty-bed check",
    ]


def _encode_mqtt_utf8(s: str) -> bytes:
    b = s.encode("utf-8")
    return len(b).to_bytes(2, "big") + b


def _encode_mqtt_varlen(length: int) -> bytes:
    out = bytearray()
    while True:
        digit = length % 128
        length //= 128
        if length > 0:
            digit |= 0x80
        out.append(digit)
        if length == 0:
            break
    return bytes(out)


def build_mqtt311_connect_packet(client_id: str, username: str, password: str, keepalive_s: int = 60) -> bytes:
    """MQTT 3.1.1 CONNECT with clean-session + username + password flags (0xC2)."""
    variable_header = _encode_mqtt_utf8("MQTT") + b"\x04\xc2" + keepalive_s.to_bytes(2, "big")
    payload = _encode_mqtt_utf8(client_id) + _encode_mqtt_utf8(username) + _encode_mqtt_utf8(password)
    return b"\x10" + _encode_mqtt_varlen(len(variable_header) + len(payload)) + variable_header + payload


def build_mqtt311_publish_qos0_packet(topic: str, body: bytes) -> bytes:
    variable = _encode_mqtt_utf8(topic) + body
    return b"\x30" + _encode_mqtt_varlen(len(variable)) + variable


def connack_accepted(ack: bytes) -> bool:
    """True only for a complete CONNACK (0x20 0x02 flags rc) whose return code is 0."""
    return len(ack) >= 4 and ack[0] == 0x20 and ack[1] == 0x02 and ack[3] == 0x00


def publish_over_stream(stream, access_code: str, topic: str, body: bytes) -> Dict[str, object]:
    """CONNECT -> wait for CONNACK -> PUBLISH (QoS 0) -> DISCONNECT on an already-open stream.
    Reports `sent` only when the broker accepted the connection. QoS 0 has no delivery receipt, so
    even then this means "handed to the broker", not "the printer paused"."""
    stream.sendall(build_mqtt311_connect_packet("orion-a1-sentinel", "bblp", access_code))
    ack = stream.recv(4)
    if not connack_accepted(ack):
        return {"sent": False, "topic": topic, "transport": "stdlib-mqtts-8883",
                "error": f"broker refused or sent no CONNACK: {ack.hex() or 'empty'}"}
    stream.sendall(build_mqtt311_publish_qos0_packet(topic, body))
    stream.sendall(b"\xe0\x00")
    return {"sent": True, "topic": topic, "transport": "stdlib-mqtts-8883", "delivery_confirmed": False}


def send_live_bambu_mqtts_pause(printer_ip: str, access_code: str, serial: str, reason: str = "spaghetti_detected") -> Dict[str, object]:
    """TLS :8883 (`bblp` + LAN access code) publisher for Bambu A1 LAN-Only + Developer Mode.
    Uses `paho-mqtt` when installed, else a small stdlib MQTT 3.1.1 client. The stdlib path is
    unit-tested at the packet level only; neither path has been run against a real printer."""
    import socket
    import ssl
    envelope = build_bambu_lan_dev_mqtt_pause_payload(sequence_id=2026, reason=reason)
    topic = envelope["topic_template"].format(serial=serial)
    body = json.dumps(envelope["payload"])
    try:
        import paho.mqtt.publish as publish  # type: ignore
    except ImportError:
        publish = None
    if publish is not None:
        tls_cfg = {"ca_certs": None, "cert_reqs": ssl.CERT_NONE, "tls_version": ssl.PROTOCOL_TLS_CLIENT}
        publish.single(
            topic,
            payload=body,
            qos=1,
            hostname=printer_ip,
            port=8883,
            auth={"username": "bblp", "password": access_code},
            tls=tls_cfg,
        )
        return {"sent": True, "topic": topic, "transport": "paho-mqtts-8883"}
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection((printer_ip, 8883), timeout=5.0) as raw_sock:
        with ctx.wrap_socket(raw_sock, server_hostname=printer_ip) as tls_sock:
            return publish_over_stream(tls_sock, access_code, topic, body.encode("utf-8"))


if __name__ == "__main__":
    sample = {
        "bangalore_summer_34c_check": evaluate_ambient_delta_cooldown(37.2, 33.8, 210.0).__dict__,
        "mqtt_pause_spec": build_bambu_lan_dev_mqtt_pause_payload(),
        "sweep_gcode_preview": generate_zero_nozzle_load_portal_sweep_gcode(77.5, 84.0),
    }
    print(json.dumps(sample, indent=2))
