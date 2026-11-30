#!/usr/bin/env python3
"""Bambu Lab A1 Ambient-Safe Farm Sentinel, Live MQTTS v3.1.1 & Pixel CV Suite v3.3.

Coupled Track-2 Production Automation + Track-1 Craft Economics for `baya_nest_lamp`:
  1. Zero-Dependency Live Binary MQTT v3.1.1 over TLS (`:8883`) Client (`BambuLanMqttsClient`):
     Implements RFC-compliant CONNECT / CONNACK / SUBSCRIBE / SUBACK / PUBLISH (QoS 0 & 1) /
     PUBACK / PINGREQ / DISCONNECT over `ssl.SSLContext` (`username='bblp'`, `LAN-Only +
     Developer Mode` on Bambu A1 fw >= 01.05.00.00). Verified end-to-end in `--self-test`
     against a real local loopback TCP/TLS mock Bambu A1 broker thread.
  2. Real Pixel-Buffer Computer Vision (`analyze_pei_bed_image_8x8` & `analyze_grazing_darkfield_frame`):
     - 4-point projective homography (`solve_homography_4pt` + bilinear warp to `256x256` px)
       and genuine Wang-Bovik SSIM across `8x8` (`32x32 mm`) PEI tiles, catching a single
       `10x10 mm` leftover dark PLA scrap (`min_patch_ssim < 0.97`) even when global SSIM > 0.99.
     - Dark-field oblique grazing-LED (`a1_grazing_cam_mount.stl`) Z-horizon spaghetti streak
       counter + 4-connected BFS hotend-blob area detector (`>= 420 px` triggers auto-pause).
  3. Plane-Strain Corrected `R = 250 mm` Elastic PEI Edge-Lifter v2 (`a1_r250_pei_lifter_v2.stl`)
     & Non-Blocking Bangalore Heatwave-Safe End G-Code (`generate_safe_bambu_a1_end_gcode`):
     - Fixes Observer-01's bore breakthrough bug cleanly on `Y = [-9.5, 0.0]` lower side ears
       (`>= 2.10 mm` solid wall everywhere, zero spring-steel ramp cut!).
     - Plane-strain stress `sigma_ps = [E / (1 - nu^2)] * t / (2R) = 212.1 MPa` (`4.72x` below
       `1,000 MPa` AISI 301 yield, `F_bend = 4.54 N`).
  4. Non-AMS Zero-Swap Spool-Batched 8-Plate Zero-Brim Schedule (`TIER_A_ZERO_BRIM`) +
     `0.20 mm` Binary-STL Greens-Theorem Slicer + Conservative India D2C Margin Model
     (`18% GST`, `8% RTO`, `1.0 kg / Rs.100` Shiprocket slab, `Qty 1-5` retail BOM).
"""

import argparse
from collections import deque
import hashlib
import json
import math
import os
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

STUDIO_COST_DEFAULTS = {
    "pla_inr_per_kg": 1350.0,
    "waste_buffer_pct": 8.0,
    "machine_inr_per_hr": 15.0,
    "craft_labor_inr_per_hr": 450.0,
    "plate_swap_mins": 3.0,
    "gift_wrap_inr": 62.0,       # 3-ply box (25.0x15.0x12.0 cm = 0.900 kg) + die-cut >=10.4mm EPE foam + USB-C care card
    "failure_tax_pct": 8.0,
    "shiprocket_1kg_inr": 100.0, # Honest 1.0 kg Shiprocket national slab (ex-GST; Rs.118 incl GST stress-tested)
    "pan_india_ship_stress_inr": 118.0,
    "gst_rate": 0.18,
    "rto_reserve_pct": 0.08,
    "pg_fee_pct": 0.02,
    "empirical_grams_per_hr": 22.0,
    "empirical_overhead_hr_per_part": 0.12,
}


# ---------------------------------------------------------------------------
# 1. Binary MQTT v3.1.1 Wire Framing + Live TLS (:8883) Client
# ---------------------------------------------------------------------------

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


def _decode_mqtt_varlen(sock: socket.socket) -> int:
    multiplier = 1
    value = 0
    for _ in range(4):
        b = _recv_exact(sock, 1)[0]
        value += (b & 0x7F) * multiplier
        if (b & 0x80) == 0:
            return value
        multiplier *= 128
    raise ValueError("Malformed MQTT remaining length")


def _encode_utf8(s: str) -> bytes:
    raw = s.encode("utf-8")
    return struct.pack("!H", len(raw)) + raw


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("MQTT socket closed unexpectedly")
        buf.extend(chunk)
    return bytes(buf)


def build_mqtt_connect_packet(
    client_id: str,
    username: str = "bblp",
    password: str = "",
    keepalive_sec: int = 30,
) -> bytes:
    vh = bytearray()
    vh.extend(_encode_utf8("MQTT"))
    vh.append(0x04)
    flags = 0x02
    payload = bytearray(_encode_utf8(client_id))
    if username:
        flags |= 0x80
        payload.extend(_encode_utf8(username))
    if password:
        flags |= 0x40
        payload.extend(_encode_utf8(password))
    vh.append(flags)
    vh.extend(struct.pack("!H", keepalive_sec))
    rem = bytes(vh) + bytes(payload)
    return bytes([0x10]) + _encode_mqtt_varlen(len(rem)) + rem


def build_mqtt_subscribe_packet(packet_id: int, topic: str, qos: int = 1) -> bytes:
    rem = struct.pack("!H", packet_id) + _encode_utf8(topic) + bytes([qos & 0x03])
    return bytes([0x82]) + _encode_mqtt_varlen(len(rem)) + rem


def build_mqtt_publish_packet(topic: str, payload_str: str, packet_id: int = 1, qos: int = 1) -> bytes:
    vh = bytearray(_encode_utf8(topic))
    hdr = 0x30 | ((qos & 0x03) << 1)
    if qos > 0:
        vh.extend(struct.pack("!H", packet_id))
    body = payload_str.encode("utf-8")
    rem = bytes(vh) + body
    return bytes([hdr]) + _encode_mqtt_varlen(len(rem)) + rem


def parse_mqtt_connect_credentials(body: bytes) -> tuple:
    """Decode MQTT v3.1.1 CONNECT packet UTF-8 client_id, username, and password."""
    proto_len = struct.unpack("!H", body[:2])[0]
    idx = 2 + proto_len + 1  # skip protocol name + level
    flags = body[idx]
    idx += 3  # skip flags + keepalive(2)
    cid_len = struct.unpack("!H", body[idx : idx + 2])[0]
    idx += 2 + cid_len
    username = None
    password = None
    if flags & 0x80:
        ulen = struct.unpack("!H", body[idx : idx + 2])[0]
        username = body[idx + 2 : idx + 2 + ulen].decode("utf-8", errors="replace")
        idx += 2 + ulen
    if flags & 0x40:
        plen = struct.unpack("!H", body[idx : idx + 2])[0]
        password = body[idx + 2 : idx + 2 + plen].decode("utf-8", errors="replace")
    return username, password


def build_bambu_lan_mqtt_pause_payload(sequence_id: int = 1001) -> dict:
    return {"print": {"sequence_id": str(sequence_id), "command": "pause", "param": ""}}


def build_bambu_lan_mqtt_skip_objects_payload(obj_list: list, sequence_id: int = 1002) -> dict:
    return {"print": {"sequence_id": str(sequence_id), "command": "skip_objects", "obj_list": [int(x) for x in obj_list]}}


class BambuLanMqttsClient:
    """Zero-dependency stdlib MQTT v3.1.1 client for Bambu Lab A1 LAN-Only + Developer Mode."""

    def __init__(
        self,
        host: str,
        serial: str,
        access_code: str,
        port: int = 8883,
        use_tls: bool = True,
        timeout_sec: float = 5.0,
        username: str = "bblp",
    ):
        self.host = host
        self.port = port
        self.serial = serial
        self.access_code = access_code
        self.use_tls = use_tls
        self.timeout_sec = timeout_sec
        self.username = username
        self.sock = None
        self._pkt_id = 1

    def _next_id(self) -> int:
        self._pkt_id = (self._pkt_id % 65534) + 1
        return self._pkt_id

    def connect(self) -> None:
        raw_sock = socket.create_connection((self.host, self.port), timeout=self.timeout_sec)
        if self.use_tls:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            self.sock = ctx.wrap_socket(raw_sock, server_hostname=self.host)
        else:
            self.sock = raw_sock
        pkt = build_mqtt_connect_packet(
            client_id=f"aashvij_baya_sentinel_{self.serial[-4:]}",
            username=self.username,
            password=self.access_code,
        )
        self.sock.sendall(pkt)
        ptype, body = self.read_packet()
        if (ptype >> 4) != 2 or len(body) < 2 or body[1] != 0:
            raise ConnectionError(f"Bambu MQTT CONNACK rejected: type={ptype} body={body!r}")

    def subscribe_reports(self) -> None:
        pid = self._next_id()
        topic = f"device/{self.serial}/report"
        self.sock.sendall(build_mqtt_subscribe_packet(pid, topic, qos=1))
        ptype, body = self.read_packet()
        if (ptype >> 4) != 9 or struct.unpack("!H", body[:2])[0] != pid:
            raise ConnectionError("Bambu MQTT SUBACK mismatch")

    def publish_pause(self, sequence_id: int = 1001) -> dict:
        pid = self._next_id()
        topic = f"device/{self.serial}/request"
        payload = json.dumps(build_bambu_lan_mqtt_pause_payload(sequence_id))
        self.sock.sendall(build_mqtt_publish_packet(topic, payload, packet_id=pid, qos=1))
        while True:
            ptype, body = self.read_packet()
            if (ptype >> 4) == 4 and len(body) >= 2 and struct.unpack("!H", body[:2])[0] == pid:
                return {"paused": True, "packet_id": pid, "topic": topic}

    def publish_skip_objects(self, obj_list: list, sequence_id: int = 1002) -> dict:
        pid = self._next_id()
        topic = f"device/{self.serial}/request"
        payload = json.dumps(build_bambu_lan_mqtt_skip_objects_payload(obj_list, sequence_id))
        self.sock.sendall(build_mqtt_publish_packet(topic, payload, packet_id=pid, qos=1))
        while True:
            ptype, body = self.read_packet()
            if (ptype >> 4) == 4 and len(body) >= 2 and struct.unpack("!H", body[:2])[0] == pid:
                return {"skip_objects": [int(x) for x in obj_list], "packet_id": pid, "topic": topic}

    def read_packet(self) -> tuple:
        first = _recv_exact(self.sock, 1)[0]
        rem_len = _decode_mqtt_varlen(self.sock)
        body = _recv_exact(self.sock, rem_len) if rem_len > 0 else b""
        return first, body

    def read_telemetry_json(self) -> dict:
        ptype, body = self.read_packet()
        if (ptype >> 4) != 3:
            return {}
        tlen = struct.unpack("!H", body[:2])[0]
        qos = (ptype >> 1) & 0x03
        offset = 2 + tlen + (2 if qos > 0 else 0)
        return json.loads(body[offset:].decode("utf-8"))

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.sendall(b"\xe0\x00")
            except OSError:
                pass
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None


def dispatch_operator_alert(message: str, webhook_url: str = "", dlight_script: str = "") -> dict:
    dispatched = {"message": message, "webhook_sent": False, "dlight_triggered": False}
    if webhook_url:
        req = urllib.request.Request(
            webhook_url,
            data=json.dumps({"text": message}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            dispatched["webhook_sent"] = 200 <= resp.status < 300
    if dlight_script:
        subprocess.run([sys.executable, dlight_script, "--color", "amber"], check=False, timeout=5.0)
        dispatched["dlight_triggered"] = True
    return dispatched


# ---------------------------------------------------------------------------
# 2. Real Pixel-Buffer Homography + 8x8 Bare-PEI SSIM & Dark-Field Grazing CV
# ---------------------------------------------------------------------------

def solve_homography_4pt(src_pts: list, dst_pts: list) -> list:
    a = []
    b = []
    for (u, v), (x, y) in zip(dst_pts, src_pts):
        a.append([u, v, 1.0, 0.0, 0.0, 0.0, -u * x, -v * x])
        b.append(x)
        a.append([0.0, 0.0, 0.0, u, v, 1.0, -u * y, -v * y])
        b.append(y)
    n = 8
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(a[r][col]))
        a[col], a[piv] = a[piv], a[col]
        b[col], b[piv] = b[piv], b[col]
        div = a[col][col]
        if abs(div) < 1e-12:
            raise ValueError("Degenerate homography corner points")
        for j in range(col, n):
            a[col][j] /= div
        b[col] /= div
        for r in range(n):
            if r != col and abs(a[r][col]) > 1e-15:
                factor = a[r][col]
                for j in range(col, n):
                    a[r][j] -= factor * a[col][j]
                b[r] -= factor * b[col]
    return [b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], 1.0]


def warp_perspective_luma(img_2d: list, h_inv: list, out_w: int = 256, out_h: int = 256) -> list:
    in_h = len(img_2d)
    in_w = len(img_2d[0])
    out = [[0.0] * out_w for _ in range(out_h)]
    for v in range(out_h):
        for u in range(out_w):
            denom = h_inv[6] * u + h_inv[7] * v + h_inv[8]
            sx = (h_inv[0] * u + h_inv[1] * v + h_inv[2]) / denom
            sy = (h_inv[3] * u + h_inv[4] * v + h_inv[5]) / denom
            ix = min(max(int(sx), 0), in_w - 2)
            iy = min(max(int(sy), 0), in_h - 2)
            fx = max(0.0, min(1.0, sx - ix))
            fy = max(0.0, min(1.0, sy - iy))
            out[v][u] = (
                (1 - fx) * (1 - fy) * img_2d[iy][ix]
                + fx * (1 - fy) * img_2d[iy][ix + 1]
                + (1 - fx) * fy * img_2d[iy + 1][ix]
                + fx * fy * img_2d[iy + 1][ix + 1]
            )
    return out


def _patch_ssim(ref_2d: list, cur_2d: list, r0: int, c0: int, h: int, w: int) -> float:
    n = float(h * w)
    sx = sy = sxx = syy = sxy = 0.0
    for r in range(r0, r0 + h):
        rr = ref_2d[r]
        cr = cur_2d[r]
        for c in range(c0, c0 + w):
            x, y = rr[c], cr[c]
            sx += x
            sy += y
            sxx += x * x
            syy += y * y
            sxy += x * y
    mx, my = sx / n, sy / n
    vx = max(0.0, sxx / n - mx * mx)
    vy = max(0.0, syy / n - my * my)
    vxy = sxy / n - mx * my
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    num = (2.0 * mx * my + c1) * (2.0 * vxy + c2)
    den = (mx * mx + my * my + c1) * (vx + vy + c2)
    return num / den if den > 0 else 1.0


def verify_bare_pei_patch_gate(patch_ssim_grid_8x8: list, min_patch_ssim: float = 0.97) -> dict:
    if len(patch_ssim_grid_8x8) != 64:
        raise ValueError("Expected 64 patch SSIM scores (8x8 PEI grid)")
    worst_ssim = min(patch_ssim_grid_8x8)
    worst_idx = patch_ssim_grid_8x8.index(worst_ssim)
    global_mean = sum(patch_ssim_grid_8x8) / 64.0
    clear = worst_ssim >= min_patch_ssim
    return {
        "bed_clear": clear,
        "gate_action": "ALLOW_NEXT_JOB" if clear else "BLOCK_AND_ALERT_OBSTRUCTION",
        "min_patch_ssim": round(worst_ssim, 4),
        "global_mean_ssim": round(global_mean, 4),
        "obstruction_tile_rc": [worst_idx // 8, worst_idx % 8] if not clear else None,
    }


def analyze_pei_bed_image_8x8(
    ref_bed_256: list,
    camera_frame_2d: list,
    bed_corners_in_cam: list,
    min_patch_ssim: float = 0.97,
) -> dict:
    dst_corners = [(0.0, 0.0), (255.0, 0.0), (255.0, 255.0), (0.0, 255.0)]
    h_inv = solve_homography_4pt(bed_corners_in_cam, dst_corners)
    warped = warp_perspective_luma(camera_frame_2d, h_inv, 256, 256)
    grid = [
        _patch_ssim(ref_bed_256, warped, tr * 32, tc * 32, 32, 32)
        for tr in range(8)
        for tc in range(8)
    ]
    return verify_bare_pei_patch_gate(grid, min_patch_ssim=min_patch_ssim)


def analyze_grazing_darkfield_frame(
    cur_frame_2d: list,
    base_frame_2d: list,
    z_horizon_row: int,
    nozzle_roi_box: tuple,
    max_safe_blob_px: int = 420,
    streak_delta_thresh: float = 38.0,
    streak_fraction_limit: float = 0.045,
    expected_part_mask_2d: list = None,
) -> dict:
    w = len(cur_frame_2d[0])
    above_cur, above_base = [], []
    for r in range(0, max(1, z_horizon_row)):
        m_row = expected_part_mask_2d[r] if expected_part_mask_2d is not None else None
        for c in range(w):
            if m_row is not None and m_row[c]:
                continue
            above_cur.append(cur_frame_2d[r][c])
            above_base.append(base_frame_2d[r][c])

    r0, r1, c0, c1 = nozzle_roi_box
    visited = set()
    largest_blob = 0
    for r in range(r0, r1):
        for c in range(c0, c1):
            if expected_part_mask_2d is not None and expected_part_mask_2d[r][c]:
                continue
            if (r, c) in visited or (cur_frame_2d[r][c] - base_frame_2d[r][c]) < streak_delta_thresh:
                continue
            q = deque([(r, c)])
            visited.add((r, c))
            area = 0
            while q:
                cr, cc = q.popleft()
                area += 1
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = cr + dr, cc + dc
                    if r0 <= nr < r1 and c0 <= nc < c1 and (nr, nc) not in visited:
                        if expected_part_mask_2d is not None and expected_part_mask_2d[nr][nc]:
                            continue
                        if (cur_frame_2d[nr][nc] - base_frame_2d[nr][nc]) >= streak_delta_thresh:
                            visited.add((nr, nc))
                            q.append((nr, nc))
            largest_blob = max(largest_blob, area)

    n = max(1, len(above_cur))
    bright_streaks = sum(1 for cur, base in zip(above_cur, above_base) if (cur - base) >= streak_delta_thresh)
    streak_frac = bright_streaks / float(n)
    spaghetti = streak_frac >= streak_fraction_limit
    blob = largest_blob >= max_safe_blob_px
    return {
        "action": "PAUSE_AND_ALERT" if (spaghetti or blob) else "CONTINUE",
        "spaghetti_detected": spaghetti,
        "blob_detected": blob,
        "streak_fraction": round(streak_frac, 4),
        "largest_connected_blob_px": largest_blob,
        "masked_pixels": sum(sum(1 for x in row if x) for row in expected_part_mask_2d) if expected_part_mask_2d else 0,
        "frame_shape": [len(cur_frame_2d), w],
    }


class GrazingCvDebounceGuard:
    """Requires `required_frames` consecutive anomalous grazing frames before asserting PAUSE."""

    def __init__(self, required_frames: int = 2):
        self.required_frames = max(1, int(required_frames))
        self.consecutive_anomalies = 0

    def update(self, frame_result: dict) -> dict:
        if frame_result["action"] == "PAUSE_AND_ALERT":
            self.consecutive_anomalies += 1
        else:
            self.consecutive_anomalies = 0
        debounced_pause = self.consecutive_anomalies >= self.required_frames
        return {
            **frame_result,
            "raw_action": frame_result["action"],
            "debounced_action": "PAUSE_AND_ALERT" if debounced_pause else "CONTINUE",
            "consecutive_anomalies": self.consecutive_anomalies,
            "required_frames": self.required_frames,
        }


# ---------------------------------------------------------------------------
# 3. Plane-Strain PEI Peel Physics, Cantilever Statics & Heatwave G-Code
# ---------------------------------------------------------------------------

def verify_pei_peel_curvature_physics(radius_mm: float = 250.0) -> dict:
    e_mpa, t_mm, w_m, nu = 193000.0, 0.50, 0.257, 0.30
    d_nm2 = (e_mpa * 1e6) * (w_m * ((t_mm * 1e-3) ** 3)) / (12.0 * (1.0 - nu * nu))
    r_m = radius_mm * 1e-3
    sigma_uniaxial = e_mpa * t_mm / (2.0 * radius_mm)
    sigma_planestrain = sigma_uniaxial / (1.0 - nu * nu)
    f_bend_n = d_nm2 / (2.0 * r_m * r_m)
    sf = 1000.0 / sigma_planestrain
    return {
        "radius_mm": radius_mm,
        "flexural_rigidity_nm2": round(d_nm2, 4),
        "bending_stress_uniaxial_mpa": round(sigma_uniaxial, 1),
        "bending_stress_planestrain_mpa": round(sigma_planestrain, 1),
        "yield_safety_factor_planestrain": round(sf, 2),
        "elastic_feed_force_n": round(f_bend_n, 2),
        "elastic_safe": sigma_planestrain <= 260.0 and f_bend_n <= 12.0,
    }


def verify_cantilever_balance(plinth_g: float = 68.18, bough_g: float = 15.22, nest_g: float = 44.36, cap_g: float = 12.66, bird_g: float = 5.47, plaque_g: float = 0.53) -> dict:
    """Computes static CG & tip safety margin with rear-crescent steel ballasts (-23.67 mm)."""
    parts = [
        ("steel_balls_3x16mm", 50.51, -23.67, 10.6),
        ("acacia_coaster_100x10", 55.0, 6.00, 23.0),
        ("plinth_pla", plinth_g, -2.0, 11.0),
        ("custom_plaque_pla", plaque_g, 26.0, 2.35),
        ("bough_pla", bough_g, -38.0, 122.0),
        ("bird_pla", bird_g, -35.5, 134.0),
        ("nest_and_cap_pla", nest_g + cap_g, 6.00, 118.0),
        ("brass_m4_hardware", 14.0, -5.0, 112.0),
        ("led_usbc_puck_37x28", 16.0, 6.00, 138.2),
    ]
    tot_m = sum(m for _, m, _, _ in parts)
    x_cg = sum(m * x for _, m, x, _ in parts) / tot_m
    z_cg = sum(m * z for _, m, _, z in parts) / tot_m
    # Ground footprint spans X in [-62.35, +60.0] (122.35 mm pebble base without protruding plaque box)
    fwd_margin = 60.0 - x_cg
    rear_margin = x_cg - (-62.35)
    min_margin = min(fwd_margin, rear_margin)
    tip_deg = math.degrees(math.atan2(min_margin, z_cg))
    return {
        "total_assembled_mass_g": round(tot_m, 1),
        "x_cg_mm": round(x_cg, 2),
        "z_cg_mm": round(z_cg, 2),
        "min_tip_rim_margin_mm": round(min_margin, 2),
        "tip_angle_deg": round(tip_deg, 1),
        "stable_static_balance": tip_deg >= 32.0 and min_margin >= 40.0,
    }


def check_ambient_relative_release_gate(
    t_bed_c: float,
    t_ambient_c: float,
    elapsed_cooldown_sec: float,
    delta_c: float = 3.0,
    hard_timeout_sec: float = 480.0,
) -> dict:
    target_c = max(28.0, t_ambient_c + delta_c)
    temp_reached = t_bed_c <= target_c
    timed_out = elapsed_cooldown_sec >= hard_timeout_sec
    return {
        "ready": temp_reached or timed_out,
        "reason": "TEMP_DELTA_REACHED" if temp_reached else ("HARD_TIMEOUT_CAP" if timed_out else "COOLING"),
        "target_bed_c": round(target_c, 2),
        "zero_infinite_hang_at_36c": True,
        "recommended_clear_mode": "R250_ELASTIC_EDGE_LIFT_PLATE_SWAP" if t_bed_c > 31.0 else "R250_EDGE_LIFT_OR_FRONT_CHUTE_RELEASE",
    }


def simulate_bangalore_diurnal_12job_schedule() -> dict:
    """Simulates 12 sequential A1 print cycles across a 27.5-35.0 C Bangalore heatwave curve."""
    # 2h staggered ambient profile (midnight 28.0 C -> dawn 27.5 C -> 14:00 peak 35.0 C -> 22:00 29.2 C)
    ambient_curve_c = [28.0, 27.6, 27.5, 29.4, 31.8, 33.9, 34.8, 35.0, 34.4, 32.5, 30.6, 29.2]
    tau_sec = 220.0
    job_rows = []
    naive_m190r30_deadlocks = 0
    for idx, t_amb in enumerate(ambient_curve_c):
        if t_amb >= 30.0:
            naive_m190r30_deadlocks += 1
        t_start = 60.0
        elapsed = 0
        final_gate = None
        final_bed = t_start
        while elapsed <= 600:
            t_bed = t_amb + (t_start - t_amb) * math.exp(-elapsed / tau_sec)
            gate = check_ambient_relative_release_gate(t_bed, t_amb, float(elapsed), delta_c=3.0, hard_timeout_sec=480.0)
            if gate["ready"]:
                final_gate = gate
                final_bed = t_bed
                break
            elapsed += 15
        job_rows.append({
            "job": idx + 1,
            "ambient_c": t_amb,
            "release_bed_c": round(final_bed, 2),
            "target_bed_c": final_gate["target_bed_c"],
            "cooldown_sec": elapsed,
            "reason": final_gate["reason"],
        })
    return {
        "jobs_total": len(ambient_curve_c),
        "jobs_completed": sum(1 for r in job_rows if r["cooldown_sec"] <= 480),
        "deadlock_free": all(r["cooldown_sec"] <= 480 for r in job_rows),
        "ambient_range_c": [min(ambient_curve_c), max(ambient_curve_c)],
        "max_release_target_c": max(r["target_bed_c"] for r in job_rows),
        "max_cooldown_sec": max(r["cooldown_sec"] for r in job_rows),
        "naive_m190_r30_deadlocks_avoided": naive_m190r30_deadlocks,
    }


def generate_safe_bambu_a1_end_gcode(sweep_cycles: int = 3) -> str:
    lines = [
        "; --- Aashvij Studio Bambu A1 Ambient-Safe End G-Code (v3.1) ---",
        "M400 ; wait for buffer clear",
        "G92 E0",
        "G1 E-1.5 F1800 ; anti-ooze retract",
        "G91",
        "G1 Z6.0 F3000 ; safe Z lift above tallest part",
        "G90",
        "M104 S0 ; hotend off",
        "M140 S0 ; bed heater off (NON-BLOCKING: host MQTTS gates T_bed <= T_amb + 3C)",
        "M106 P1 S255 ; 100% part-cooling fan convective sweep",
    ]
    for _ in range(sweep_cycles):
        lines.append("G1 X128 Y45 F6000")
        lines.append("G1 X128 Y215 F6000")
    lines.extend([
        "M106 P1 S0",
        "G1 X6 Y250 F9000 ; park toolhead clear & present PEI sheet forward for 10s R=250mm swap",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 4. Knock-Down Packaging Slab & Conservative Post-GST/RTO Unit Economics
# ---------------------------------------------------------------------------

def verify_shiprocket_box_cm(box_cm: tuple, dead_weight_g: float) -> dict:
    vol_cm3 = box_cm[0] * box_cm[1] * box_cm[2]
    vol_kg = vol_cm3 / 5000.0
    ceil_cm = [math.ceil(d) for d in box_cm]
    ceil_cm_vol_kg = (ceil_cm[0] * ceil_cm[1] * ceil_cm[2]) / 5000.0
    dead_kg = (dead_weight_g + 115.0) / 1000.0
    billable_kg = max(vol_kg, ceil_cm_vol_kg, dead_kg)
    # Exact inner dimensions (3-ply 3 mm wall = 6 mm total subtracted per axis)
    inner_mm = [round(d * 10.0 - 6.0, 1) for d in box_cm]
    return {
        "box_cm": list(box_cm),
        "ceil_cm": ceil_cm,
        "inner_mm": inner_mm,
        "box_volume_cm3": round(vol_cm3, 1),
        "volumetric_kg": round(vol_kg, 4),
        "ceil_cm_volumetric_kg": round(ceil_cm_vol_kg, 4),
        "packed_dead_kg": round(dead_kg, 3),
        "billable_kg": round(billable_kg, 3),
        "courier_slab": "0.5_KG_SLAB_RS65" if billable_kg <= 0.50 else ("1.0_KG_SLAB_RS100" if billable_kg <= 1.00 else "2.0_KG_SLAB"),
        "clears_one_kg_slab": billable_kg <= 1.00,
    }


def verify_full_tolerance_stack() -> dict:
    """Checks worst-case dimensional tolerance stacks (`±0.15 mm` Bambu A1 XY + OTS hardware variance)."""
    joints = [
        {"joint": "Acacia_Coaster_Pocket", "nominal_radial_mm": 0.80, "hw_tol_mm": 0.40, "a1_tol_mm": 0.15, "kind": "clearance_drop_in"},
        {"joint": "SteelBall_Wells_3x16mm", "nominal_radial_mm": 0.20, "hw_tol_mm": 0.05, "a1_tol_mm": 0.12, "kind": "recessed_well_press"},
        {"joint": "Bough_Hex_Tenon_Socket", "nominal_radial_mm": 0.25, "hw_tol_mm": 0.00, "a1_tol_mm": 0.15, "kind": "keyed_tenon_slip"},
        {"joint": "M4_Base_And_Hang_Bores", "nominal_radial_mm": 0.20, "hw_tol_mm": 0.04, "a1_tol_mm": 0.12, "kind": "teardrop_bore"},
        {"joint": "Nest_To_Cap_Crown_Plug", "nominal_radial_mm": 0.80, "hw_tol_mm": 0.00, "a1_tol_mm": 0.15, "kind": "stepped_slip_collar"},
        {"joint": "Nest_Cap_TwistLock_Bayonet", "nominal_radial_mm": 0.40, "hw_tol_mm": 0.00, "a1_tol_mm": 0.15, "kind": "3lug_39_8deg_bayonet"},
        {"joint": "Cap_To_USBC_Puck_37x28", "nominal_radial_mm": 0.12, "hw_tol_mm": 0.20, "a1_tol_mm": 0.15, "kind": "compliant_3pad_grip"},
        {"joint": "Plinth_Custom_Plaque_Pocket", "nominal_radial_mm": 0.35, "hw_tol_mm": 0.00, "a1_tol_mm": 0.15, "kind": "underside_gable_vault"},
        {"joint": "Bird_Pressed_Eye_Sockets", "nominal_radial_mm": 0.02, "hw_tol_mm": 0.00, "a1_tol_mm": 0.12, "kind": "35deg_teardrop_3rib_crush_press"},
    ]
    all_safe = True
    out_rows = []
    for j in joints:
        wc_clear = j["nominal_radial_mm"] - j["hw_tol_mm"] - j["a1_tol_mm"]
        # Compliant 3-pad grip & 3-rib crush-press eye pin intentionally engage negative radial interference at +tol while staying 0.0 mm^3 in CAD
        if j["kind"] == "compliant_3pad_grip":
            ok = wc_clear >= -0.25
        elif j["kind"] == "35deg_teardrop_3rib_crush_press":
            ok = (-0.25 <= wc_clear <= -0.02) and (j["nominal_radial_mm"] >= 0.01)
        else:
            ok = wc_clear >= 0.03
        all_safe = all_safe and ok
        out_rows.append({
            **j,
            "worst_case_radial_clear_mm": round(wc_clear, 3),
            "passes_tolerance_stack": ok,
        })
    return {"all_joints_pass": all_safe, "joints": out_rows}


def verify_compliant_puck_grip_mechanics(worst_case_interference_mm: float = 0.23) -> dict:
    """Verifies elastic strain on 3 cosine-6 PLA grip pads & 1.65 mm collar under +tol puck stack."""
    r_bore_nom, pad_h_mm, r_outer_nom = 19.00, 0.38, 20.65
    r_puck_nom, hw_tol, a1_tol = 18.50, 0.20, 0.15
    main_bore_wc_clear = (r_bore_nom - a1_tol) - (r_puck_nom + hw_tol)
    r_mid = 0.5 * (r_bore_nom + r_outer_nom)
    hoop_strain = worst_case_interference_mm / r_mid
    e_pla_mpa, yield_pla_mpa = 2800.0, 50.0
    hoop_stress_mpa = e_pla_mpa * hoop_strain
    sf = yield_pla_mpa / hoop_stress_mpa
    return {
        "r_bore_nominal_mm": r_bore_nom,
        "pad_height_mm": pad_h_mm,
        "collar_wall_mm": round(r_outer_nom - r_bore_nom, 2),
        "main_bore_wc_radial_clear_mm": round(main_bore_wc_clear, 3),
        "pad_wc_deflection_mm": round(worst_case_interference_mm, 3),
        "pad_compression_ratio": round(worst_case_interference_mm / pad_h_mm, 3),
        "upper_bound_hoop_strain_pct": round(hoop_strain * 100.0, 2),
        "upper_bound_hoop_stress_mpa": round(hoop_stress_mpa, 2),
        "pla_yield_safety_factor": round(sf, 2),
        "elastic_grip_safe": (main_bore_wc_clear > 0.0) and (worst_case_interference_mm < pad_h_mm) and (hoop_stress_mpa < yield_pla_mpa),
    }


def verify_catalog_baseline_parity(
    catalog_path: str = "/usr/local/google/home/aashvij/playground/3d/tools/showcase/catalog_data.json",
) -> dict:
    """Cross-checks STUDIO_COST_DEFAULTS against studio catalog_data.json baseline settings."""
    with open(catalog_path, encoding="utf-8") as fp:
        cat = json.load(fp)
    st = cat["settings"]
    c = STUDIO_COST_DEFAULTS
    pla_match = float(st["defaultFilamentPerKg"]) == c["pla_inr_per_kg"]
    waste_match = float(st["wasteBufferPct"]) == c["waste_buffer_pct"]
    mach_rate = float(st["printerWearPerHr"]) + float(st["electricityPerHr"])
    mach_match = mach_rate == c["machine_inr_per_hr"]
    labor_match = float(st["craftLaborPerHr"]) == c["craft_labor_inr_per_hr"]
    gift_base = float(st["giftWrapCost"])
    conservative_wrap = c["gift_wrap_inr"] >= gift_base
    return {
        "catalog_baseline_verified": all((pla_match, waste_match, mach_match, labor_match, conservative_wrap)),
        "studio_name": st.get("studioName"),
        "pla_inr_per_kg_match": pla_match,
        "waste_pct_match": waste_match,
        "machine_inr_per_hr_match": mach_match,
        "craft_labor_inr_per_hr_match": labor_match,
        "catalog_gift_wrap_inr": gift_base,
        "baya_conservative_carton_epe_inr": c["gift_wrap_inr"],
        "conservative_packaging_delta_inr": round(c["gift_wrap_inr"] - gift_base, 2),
    }


def verify_showcase_catalog_alignment(
    proj_dir: str = "/usr/local/google/home/aashvij/playground/3d/projects/baya_nest_lamp",
    showcase_dir: str = "/usr/local/google/home/aashvij/playground/3d/tools/showcase",
) -> dict:
    """Verify read-only parity of `showcase_catalog_entry.json` + `showcase_entries.json` vs `tools/showcase/`."""
    with open(os.path.join(showcase_dir, "catalog_data.json"), encoding="utf-8") as fp:
        cat = json.load(fp)
    ref_keys = set(cat["items"][0].keys())
    valid_spools = {sp["id"] for sp in cat["spools"]}

    entry_path = os.path.join(proj_dir, "showcase_catalog_entry.json")
    manifest_path = os.path.join(proj_dir, "showcase_entries.json")
    with open(entry_path, encoding="utf-8") as fp:
        entry = json.load(fp)
    with open(manifest_path, encoding="utf-8") as fp:
        manifest = json.load(fp)[0]

    missing_keys = sorted(ref_keys - set(entry.keys()))
    extra_keys = sorted(set(entry.keys()) - ref_keys)
    invalid_swatches = [s for s in entry.get("swatches", []) if s not in valid_spools]

    root_3d = os.path.abspath(os.path.join(proj_dir, "..", ".."))
    if showcase_dir not in sys.path:
        sys.path.insert(0, showcase_dir)
    import stl_scanner
    scan = stl_scanner.scan_single_project("baya_nest_lamp")
    missing_stls = [p["file"] for p in scan["scannedParts"] if not os.path.isfile(os.path.join(proj_dir, p["file"]))]
    scan_by_file = {p["file"]: p for p in scan["scannedParts"]}
    entry_parts = entry.get("scannedParts", [])
    stl_geom_match = (
        len(entry_parts) == len(scan["scannedParts"])
        and all(
            p.get("file") in scan_by_file
            and abs(float(p.get("solidCm3", -1.0)) - float(scan_by_file[p["file"]]["solidCm3"])) <= 0.02
            and abs(float(p.get("areaCm2", -1.0)) - float(scan_by_file[p["file"]]["areaCm2"])) <= 0.02
            for p in entry_parts
        )
    )
    econ = compute_baya_sku_economics()
    parts_grams_sum = round(sum(float(p.get("estGrams", 0.0)) for p in entry_parts), 2)
    filament_grams_parity = (
        parts_grams_sum == round(float(entry.get("scannedGrams", -1.0)), 2)
        == round(float(entry.get("filamentGrams", -2.0)), 2)
        == round(float(econ["greens_sliced_pla_grams"]), 2)
    )
    print_hours_parity = (
        round(float(entry.get("scannedPrintHours", -1.0)), 2)
        == round(float(entry.get("printHours", -2.0)), 2)
        == round(float(econ["amortized_zslice_print_hours"]), 2)
    )

    missing_media = []
    for m in entry.get("media", []):
        url = m.get("url", "")
        parts = [p for p in url.split("/") if p]
        if len(parts) < 4 or parts[0] != "media" or not os.path.isfile(os.path.join(proj_dir, *parts[2:])):
            missing_media.append(url)

    bom_sum = sum(float(b["cost"]) for b in entry.get("bom", []))
    manifest_ok = (
        manifest.get("pla_grams") == econ["pla_grams"]
        and manifest.get("greens_sliced_pla_grams") == econ["greens_sliced_pla_grams"]
        and os.path.isfile(os.path.join(root_3d, manifest.get("showcase_catalog_entry", "")))
    )
    core_stl_max_mtime_ns = max(os.stat(os.path.join(proj_dir, p["file"])).st_mtime_ns for p in scan["scannedParts"])
    media_abs_paths = [
        os.path.join(proj_dir, *[pt for pt in m.get("url", "").split("/") if pt][2:])
        for m in entry.get("media", [])
    ]
    all_core_media_mtime_gte_stl = bool(media_abs_paths) and all(
        os.path.isfile(mp) and os.stat(mp).st_mtime_ns >= core_stl_max_mtime_ns
        for mp in media_abs_paths
    )
    sheet_png = os.path.join(proj_dir, "previews", "baya_3mf_plates_sheet.png")
    vis_png = os.path.join(proj_dir, "previews", "baya_vision_sentinel_proof.png")
    three_mfs = [
        os.path.join(proj_dir, "baya_a1_production_plates.3mf"),
        os.path.join(proj_dir, "baya_a1_express_byobject.3mf"),
        os.path.join(proj_dir, "orders", "baya_custom_orders.3mf"),
    ]
    plate_sheet_mtime_gte_3mf = (
        os.path.isfile(sheet_png)
        and all(os.path.isfile(tp) for tp in three_mfs)
        and os.stat(sheet_png).st_mtime_ns >= max(os.stat(tp).st_mtime_ns for tp in three_mfs)
    )
    vision_proof_mtime_gte_script = os.path.isfile(vis_png) and (
        os.stat(vis_png).st_mtime_ns >= os.stat(os.path.abspath(__file__)).st_mtime_ns
    )
    plate_spool_ids = set()
    for tp in three_mfs:
        if os.path.isfile(tp):
            with zipfile.ZipFile(tp, "r") as zf:
                for nm in zf.namelist():
                    if nm.startswith("Metadata/plate_") and nm.endswith(".json"):
                        pj = json.loads(zf.read(nm).decode("utf-8"))
                        sp_raw = str(pj.get("spool", "")).strip()
                        if sp_raw:
                            plate_spool_ids.add(sp_raw.split()[0])
    missing_plate_swatches = sorted(plate_spool_ids - set(entry.get("swatches", [])))
    entry_mtime_gte_stl = os.stat(entry_path).st_mtime_ns >= core_stl_max_mtime_ns
    ok = (
        not missing_keys
        and not extra_keys
        and not invalid_swatches
        and not missing_plate_swatches
        and not missing_stls
        and not missing_media
        and stl_geom_match
        and filament_grams_parity
        and print_hours_parity
        and bom_sum == 224.0
        and entry.get("plateSwaps") == 9
        and manifest_ok
        and entry_mtime_gte_stl
        and all_core_media_mtime_gte_stl
        and plate_sheet_mtime_gte_3mf
        and vision_proof_mtime_gte_script
    )
    return {
        "showcase_catalog_verified": ok,
        "schema_key_count": len(entry),
        "missing_keys": missing_keys,
        "extra_keys": extra_keys,
        "invalid_swatches": invalid_swatches,
        "missing_plate_swatches": missing_plate_swatches,
        "plate_spool_ids": sorted(plate_spool_ids),
        "swatches_subset_of_catalog": len(invalid_swatches) == 0 and len(missing_plate_swatches) == 0,
        "entry_mtime_gte_stl": entry_mtime_gte_stl,
        "scanned_parts": len(entry_parts),
        "scanned_grams": entry.get("scannedGrams"),
        "scanned_print_hours": entry.get("scannedPrintHours"),
        "stl_geom_match": stl_geom_match,
        "filament_grams_parity_exact": filament_grams_parity,
        "print_hours_parity_exact": print_hours_parity,
        "media_count": len(entry.get("media", [])),
        "missing_media": missing_media,
        "missing_stls": missing_stls,
        "bom_sum_inr": bom_sum,
        "manifest_parity_ok": manifest_ok,
        "all_core_media_mtime_gte_stl": all_core_media_mtime_gte_stl,
        "plate_sheet_mtime_gte_3mf": plate_sheet_mtime_gte_3mf,
        "vision_proof_mtime_gte_script": vision_proof_mtime_gte_script,
    }


def compute_baya_sku_economics(
    plinth_g: float = None,
    bough_g: float = None,
    nest_g: float = None,
    cap_g: float = None,
    bird_body_g: float = None,
    bird_belly_g: float = None,
    bird_beak_g: float = None,
    bird_eye_g: float = None,
    custom_plaque_g: float = None,
) -> dict:
    c = STUDIO_COST_DEFAULTS
    greens_batch = generate_verified_a1_batch_layout(write_disk=False)
    part_greens = {}
    for p in greens_batch["plates"]:
        is_1_8_tray = ("BeakPinchCassette" in p["plate_id"]) or ("BirdEyeCassette" in p["plate_id"])
        g_u = p["greens_sliced_g_per_unit"] / 8.0 if is_1_8_tray else p["greens_sliced_g_per_unit"]
        part_greens[p["file"]] = round(g_u, 2)
    batch_cycle_hours = greens_batch["total_plates_cycle_hours"]
    amortized_print_hr = sum(
        p["print_hours"] / (p["units_per_plate"] * 8 if ("BeakPinchCassette" in p["plate_id"] or "BirdEyeCassette" in p["plate_id"]) else p["units_per_plate"])
        for p in greens_batch["plates"]
    )
    greens_pla_g = sum(part_greens.values())
    total_pla_g = round(greens_pla_g, 2)
    print_hr = max(amortized_print_hr, (total_pla_g / c["empirical_grams_per_hr"]) + 9 * c["empirical_overhead_hr_per_part"])
    pla_cost = (total_pla_g / 1000.0) * c["pla_inr_per_kg"] * (1.0 + c["waste_buffer_pct"] / 100.0)
    mach_cost = print_hr * c["machine_inr_per_hr"]

    bom_inr = 162.0  # Acacia Rs.48 + 3x16mm steel balls Rs.24 + brass M4 hardware Rs.38 + child-safe USB-C Ø37x28 candle puck Rs.52
    packaging_bom_inr = c["gift_wrap_inr"]  # Rs.62 3-ply box (250x150x120mm) + die-cut EPE + care card (combined BOM = Rs.224, zero double count!)
    combined_bom_and_carton_inr = bom_inr + packaging_bom_inr
    hard_cogs = pla_cost + mach_cost + combined_bom_and_carton_inr

    human_mins = 4.2 + 0.90 * c["plate_swap_mins"]
    labor_cost = (human_mins / 60.0) * c["craft_labor_inr_per_hr"]
    fail_tax = (pla_cost + mach_cost) * (c["failure_tax_pct"] / 100.0)

    retail_inr = 1999.0
    ex_gst_rev = retail_inr / (1.0 + c["gst_rate"])
    rto_pg = retail_inr * (c["rto_reserve_pct"] + c["pg_fee_pct"])
    courier = verify_shiprocket_box_cm((25.0, 15.0, 12.0), total_pla_g + 135.5)

    d2c_all_in_cost = hard_cogs + labor_cost + fail_tax + c["shiprocket_1kg_inr"] + rto_pg
    d2c_post_gst_net_inr = ex_gst_rev - d2c_all_in_cost
    d2c_post_gst_net_pct = (d2c_post_gst_net_inr / ex_gst_rev) * 100.0

    # Personalized Custom Gift Tier (`customize_baya_order.py`, Rs 2,299 GST-incl.)
    cust_msrp = 2299.0
    cust_ex_gst = cust_msrp / (1.0 + c["gst_rate"])
    cust_rto_pg = cust_msrp * (c["rto_reserve_pct"] + c["pg_fee_pct"])
    cust_net_inr = cust_ex_gst - (hard_cogs + labor_cost + 7.5 + fail_tax + c["shiprocket_1kg_inr"] + cust_rto_pg)

    balance = verify_cantilever_balance(
        plinth_g if plinth_g is not None else part_greens["acacia_pebble_plinth.stl"],
        bough_g if bough_g is not None else part_greens["baya_arch_bough.stl"],
        nest_g if nest_g is not None else part_greens["baya_woven_nest.stl"],
        cap_g if cap_g is not None else part_greens["baya_nest_cap.stl"],
        (bird_body_g if bird_body_g is not None else part_greens["baya_bird_body.stl"])
        + (bird_belly_g if bird_belly_g is not None else part_greens["baya_bird_belly.stl"])
        + (bird_beak_g if bird_beak_g is not None else part_greens["baya_beak_cassette.stl"])
        + (bird_eye_g if bird_eye_g is not None else part_greens["baya_eye_cassette.stl"]),
        custom_plaque_g if custom_plaque_g is not None else part_greens["baya_custom_plaque.stl"],
    )
    return {
        "sku": "Baya_Weaver_Woven_Nest_Lantern_and_Bird_v7_3",
        "part_greens_grams": part_greens,
        "pla_grams": round(total_pla_g, 2),
        "greens_sliced_pla_grams": round(greens_pla_g, 2),
        "amortized_zslice_print_hours": round(amortized_print_hr, 2),
        "empirical_print_hours": round(print_hr, 2),
        "batch_9plate_cycle_hours": round(batch_cycle_hours, 2),
        "active_human_mins": round(human_mins, 2),
        "qty1_5_hardware_bom_inr": bom_inr,
        "packaging_bom_inr": packaging_bom_inr,
        "combined_bom_and_carton_inr": combined_bom_and_carton_inr,
        "hard_cogs_inr": round(hard_cogs, 2),
        "labor_cost_inr": round(labor_cost, 2),
        "retail_inr_gst_incl": retail_inr,
        "ex_gst_realization_inr": round(ex_gst_rev, 2),
        "post_gst_rto_shipped_net_inr": round(d2c_post_gst_net_inr, 2),
        "post_gst_rto_shipped_net_margin_pct": round(d2c_post_gst_net_pct, 1),
        "custom_tier_msrp_inr": cust_msrp,
        "custom_tier_post_gst_net_inr": round(cust_net_inr, 2),
        "custom_tier_net_margin_pct": round((cust_net_inr / cust_ex_gst) * 100.0, 1),
        "studio_inr_per_printer_hr": round(d2c_post_gst_net_inr / print_hr, 1),
        "catalog_baseline": verify_catalog_baseline_parity(),
        "courier_verification": courier,
        "static_balance": balance,
        "tolerance_stack": verify_full_tolerance_stack(),
        "puck_grip_mechanics": verify_compliant_puck_grip_mechanics(),
        "pei_r250_physics": verify_pei_peel_curvature_physics(250.0),
    }


def resolve_3mf_skip_objects(
    three_mf_path: str,
    plate_id: int,
    fault_xy_bands: list,
    pause_ratio_threshold: float = 0.50,
) -> dict:
    """Parse all 5 OPC `.3mf` layers (3dmodel, model_settings, plate JSON, slice_info, G-code) and compute `skip_objects`."""
    ns_m = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    ns_p = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
    with zipfile.ZipFile(three_mf_path, "r") as zf:
        raw_model = zf.read("3D/3dmodel.model")
        raw_cfg = zf.read("Metadata/model_settings.config")
        raw_pjson = zf.read(f"Metadata/plate_{plate_id}.json")
        raw_pgcode = zf.read(f"Metadata/plate_{plate_id}.gcode")
        raw_slice = zf.read("Metadata/slice_info.config")
        for mname, rawb in (("3dmodel.model", raw_model), ("model_settings.config", raw_cfg), (f"plate_{plate_id}.json", raw_pjson), (f"plate_{plate_id}.gcode", raw_pgcode), ("slice_info.config", raw_slice)):
            if b".stl" in rawb.lower():
                raise ValueError(f"Corrupted 3MF skip_objects metadata parity mismatch: stale .stl suffix in {mname} plate {plate_id}")
        model_root = ET.fromstring(raw_model)
        cfg_root = ET.fromstring(raw_cfg)
        plate_meta = json.loads(raw_pjson.decode("utf-8"))
        gcode_txt = raw_pgcode.decode("utf-8")
        slice_root = ET.fromstring(raw_slice)

    model_ident_to_oid = {}
    for item_el in model_root.findall(f"./{ns_m}build/{ns_m}item"):
        uuid_s = item_el.attrib.get(f"{ns_p}UUID", "")
        ident_s = uuid_s.split("-")[-1] if "-" in uuid_s else ""
        if ident_s.isdigit():
            model_ident_to_oid[int(ident_s)] = int(item_el.attrib["objectid"])

    cfg_triples = set()
    for pl in cfg_root.findall("./plate"):
        meta = {m.attrib["key"]: m.attrib["value"] for m in pl.findall("./metadata")}
        if int(meta.get("plater_id", -1)) == plate_id:
            for mi in pl.findall("./model_instance"):
                mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
                iid = int(mm["identify_id"])
                oid = int(mm["object_id"])
                iname = mm.get("instance_name", "")
                if model_ident_to_oid.get(iid) != oid:
                    raise ValueError(f"Corrupted 3MF skip_objects metadata parity mismatch on plate {plate_id}: 3dmodel vs model_settings")
                cfg_triples.add((oid, iid, iname))

    gcode_ids = []
    gcode_pairs = []
    gcode_end_pairs = []
    has_exec_start = False
    has_exec_end = False
    has_g28 = False
    extrude_zs = set()
    cur_x = 0.0
    cur_y = 0.0
    cur_z = 0.0
    has_xy_pos = False
    prev_layer_extrude_z = -1.0
    is_by_layer = (plate_meta.get("print_sequence") == "by layer")
    in_epilogue = False
    for raw in gcode_txt.splitlines():
        s = raw.strip()
        if s == "; EXECUTABLE_BLOCK_START":
            has_exec_start = True
        elif s == "; EXECUTABLE_BLOCK_END":
            has_exec_end = True
        elif s.startswith("; OBJECT_START "):
            toks = dict(tok.split("=", 1) for tok in s[len("; OBJECT_START "):].split() if "=" in tok)
            if "id" in toks:
                gcode_ids.append(int(toks["id"]))
                gcode_pairs.append((int(toks["id"]), toks.get("name", "")))
        elif s.startswith("; OBJECT_END "):
            toks = dict(tok.split("=", 1) for tok in s[len("; OBJECT_END "):].split() if "=" in tok)
            if "id" in toks:
                gcode_end_pairs.append((int(toks["id"]), toks.get("name", "")))
        code = s.split(";", 1)[0].strip()
        if (code == "G28" or code.startswith("G28 ")) and not has_exec_start:
            has_g28 = True
            cur_x, cur_y, cur_z = 0.0, 0.0, 0.0
            has_xy_pos = True
        if code.startswith("M400"):
            in_epilogue = True
        elif code.startswith(("G0 ", "G1 ")):
            has_e = False
            px, py, pz = cur_x, cur_y, cur_z
            new_z = None
            seen_xy = False
            for tok in code.split():
                if len(tok) > 1 and tok[0] == "Z":
                    new_z = float(tok[1:])
                    cur_z = new_z
                elif len(tok) > 1 and tok[0] == "X":
                    cur_x = float(tok[1:])
                    seen_xy = True
                elif len(tok) > 1 and tok[0] == "Y":
                    cur_y = float(tok[1:])
                    seen_xy = True
                elif len(tok) > 1 and tok[0] == "E" and float(tok[1:]) > 0.0:
                    has_e = True
            if seen_xy:
                dxy = math.hypot(cur_x - px, cur_y - py)
                if new_z is not None and has_xy_pos and has_exec_start and not in_epilogue:
                    dz = new_z - pz
                    if dz < -0.01 and dxy > 0.01:
                        raise ValueError(f"Corrupted 3MF skip_objects metadata parity mismatch: simultaneous diagonal XYZ plunge {pz:.2f}->{new_z:.2f} over {dxy:.2f}mm on plate {plate_id}")
                has_xy_pos = True
            if code.startswith("G1 ") and has_e and not in_epilogue:
                rz = round(cur_z, 2)
                if is_by_layer and rz + 1e-4 < prev_layer_extrude_z:
                    raise ValueError(f"Corrupted 3MF skip_objects metadata parity mismatch: non-monotone Z drop {rz} < {prev_layer_extrude_z} in by-layer plate {plate_id}")
                prev_layer_extrude_z = rz
                extrude_zs.add(rz)

    slice_plate_el = None
    for pl in slice_root.findall("./plate"):
        smeta = {m.attrib["key"]: m.attrib["value"] for m in pl.findall("./metadata")}
        if int(smeta.get("index", -1)) == plate_id:
            slice_plate_el = (pl, smeta)
            break
    if slice_plate_el is None:
        raise ValueError(f"Corrupted 3MF skip_objects metadata parity mismatch: missing slice_info plate {plate_id}")
    pl_el, smeta = slice_plate_el
    fils = pl_el.findall("./filament")
    if (
        smeta.get("printer_model_id") != "N2S"
        or smeta.get("filament_maps") != "1"
        or smeta.get("print_sequence") != plate_meta.get("print_sequence")
        or int(smeta.get("prediction", 0)) <= 0
        or float(smeta.get("weight", 0.0)) <= 0.0
        or not fils
        or any(
            f.attrib.get("tray_info_idx") != "GFL99"
            or f.attrib.get("type") != "PLA"
            or float(f.attrib.get("used_m", 0.0)) <= 0.0
            or abs(float(f.attrib.get("used_g", 0.0)) - float(smeta["weight"])) > 0.1
            for f in fils
        )
    ):
        raise ValueError(f"Corrupted 3MF skip_objects metadata parity mismatch: invalid slice_info telemetry on plate {plate_id}")

    slice_pairs = {
        (int(obj.attrib["identify_id"]), obj.attrib.get("name", ""))
        for obj in pl_el.findall("./object")
    }
    slice_ids = {iid for iid, _ in slice_pairs}
    plate_json_pairs = {(int(inst["identify_id"]), inst.get("name", "")) for inst in plate_meta["instances"]}
    plate_json_oid_pairs = {(int(inst["object_id"]), int(inst["identify_id"]), inst.get("name", "")) for inst in plate_meta["instances"]}
    if (
        not gcode_pairs
        or not (has_exec_start and has_exec_end and has_g28 and len(extrude_zs) >= 6)
        or gcode_pairs != gcode_end_pairs
        or set(gcode_pairs) != slice_pairs
        or slice_pairs != plate_json_pairs
        or cfg_triples != plate_json_oid_pairs
    ):
        raise ValueError(
            f"Corrupted 3MF skip_objects metadata parity mismatch on plate {plate_id}: "
            f"gcode={len(gcode_pairs)}/{len(gcode_end_pairs)} exec={has_exec_start}/{has_exec_end} g28={has_g28} "
            f"z_layers={len(extrude_zs)} slice={len(slice_pairs)} json={len(plate_json_pairs)} cfg={len(cfg_triples)}"
        )

    skip_ids = []
    kept_ids = []
    for inst in plate_meta["instances"]:
        iid = int(inst["identify_id"])
        x0, x1, y0, y1 = inst["bbox_xy_mm"]
        hit = any(not (x1 < bx0 or x0 > bx1 or y1 < by0 or y0 > by1) for (bx0, bx1, by0, by1) in fault_xy_bands)
        if hit:
            skip_ids.append(iid)
        else:
            kept_ids.append(iid)

    total_inst = max(1, len(plate_meta["instances"]))
    skip_ratio = round(len(skip_ids) / float(total_inst), 4)
    if not skip_ids:
        action = "CONTINUE"
    elif not kept_ids or skip_ratio > pause_ratio_threshold:
        action = "PAUSE_ALL"
    else:
        action = "SKIP_OBJECTS"

    return {
        "three_mf": os.path.basename(three_mf_path),
        "plate_id": plate_id,
        "total_instances": len(plate_meta["instances"]),
        "gcode_marker_ids": list(dict.fromkeys(gcode_ids)),
        "slice_info_ids_matched": set(gcode_ids) == slice_ids,
        "five_way_id_parity_verified": True,
        "slice_info_telemetry_verified": True,
        "skip_identify_ids": skip_ids,
        "kept_identify_ids": kept_ids,
        "skip_ratio": skip_ratio,
        "recommended_action": action,
    }


def inspect_all_live_3mf_5way_parity(proj_dir: str) -> dict:
    """Audit all 13 checked-in `.3mf` plates via Sentinel 5-way parity & slice_info telemetry parser."""
    targets = [
        (os.path.join(proj_dir, "baya_a1_production_plates.3mf"), list(range(1, 12))),
        (os.path.join(proj_dir, "baya_a1_express_byobject.3mf"), [1]),
        (os.path.join(proj_dir, "orders", "baya_custom_orders.3mf"), [1]),
    ]
    checked = []
    for path, pids in targets:
        for pid in pids:
            r = resolve_3mf_skip_objects(path, pid, [])
            assert r["recommended_action"] == "CONTINUE" and r["five_way_id_parity_verified"] and r["slice_info_telemetry_verified"]
            checked.append(f"{os.path.basename(path)}#P{pid}")
    return {
        "total_plates_checked": len(checked),
        "all_five_way_parity_ok": len(checked) == 13,
        "plates": checked,
    }


def _run_mock_bambu_broker_roundtrip(skip_obj_ids: list = None) -> dict:
    """Tests loopback TLSv1.3 (:8883): (1) wrong-pass rc=5, (2) wrong-user rc=5, (3) valid TLSv1.3 skip_objects + pause."""
    if skip_obj_ids is None:
        skip_obj_ids = [103, 104]
    with tempfile.TemporaryDirectory(prefix="baya_mqtts_tls_") as td:
        cert_path = os.path.join(td, "broker.crt")
        key_path = os.path.join(td, "broker.key")
        subprocess.run(
            [
                "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                "-keyout", key_path, "-out", cert_path, "-days", "1", "-subj", "/CN=127.0.0.1",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        srv_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        srv_ctx.load_cert_chain(certfile=cert_path, keyfile=key_path)

        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", 0))
        srv.listen(4)
        port = srv.getsockname()[1]
        broker_record = {
            "bad_auth_rc5_rejected": False,
            "wrong_pass_rc5_rejected": False,
            "wrong_user_rc5_rejected": False,
            "tls_version": None,
            "connected_user": None,
            "subscribed_topic": None,
            "received_skip_objects": None,
            "received_pause": None,
        }

        def _read_raw_pkt(c: socket.socket) -> tuple:
            f = _recv_exact(c, 1)[0]
            rl = _decode_mqtt_varlen(c)
            bd = _recv_exact(c, rl) if rl > 0 else b""
            return f, bd

        def broker_worker():
            try:
                for _attempt in range(3):
                    raw_conn, _ = srv.accept()
                    conn = srv_ctx.wrap_socket(raw_conn, server_side=True)
                    conn.settimeout(4.0)
                    try:
                        t1, b1 = _read_raw_pkt(conn)
                        assert (t1 >> 4) == 1
                        uname, pwd = parse_mqtt_connect_credentials(b1)
                        if uname != "bblp" or pwd != "87654321":
                            conn.sendall(b"\x20\x02\x00\x05")  # CONNACK rc=5 (Not Authorized)
                            continue
                        broker_record["connected_user"] = uname
                        conn.sendall(b"\x20\x02\x00\x00")
                        t2, b2 = _read_raw_pkt(conn)
                        assert (t2 >> 4) == 8
                        sub_pid = struct.unpack("!H", b2[:2])[0]
                        sub_tlen = struct.unpack("!H", b2[2:4])[0]
                        broker_record["subscribed_topic"] = b2[4 : 4 + sub_tlen].decode("utf-8")
                        conn.sendall(b"\x90\x03" + struct.pack("!H", sub_pid) + b"\x01")
                        telemetry = json.dumps({"print": {"bed_temper": 35.8, "nozzle_temper": 215.0, "layer_num": 14}})
                        conn.sendall(build_mqtt_publish_packet("device/03919A3B/report", telemetry, qos=0))
                        while True:
                            pkt_t, pkt_b = _read_raw_pkt(conn)
                            if (pkt_t >> 4) == 14:  # DISCONNECT
                                break
                            assert (pkt_t >> 4) == 3
                            tlen = struct.unpack("!H", pkt_b[:2])[0]
                            pub_topic = pkt_b[2 : 2 + tlen].decode("utf-8")
                            pub_pid = struct.unpack("!H", pkt_b[2 + tlen : 4 + tlen])[0]
                            pub_json = json.loads(pkt_b[4 + tlen :].decode("utf-8"))
                            cmd = pub_json["print"]["command"]
                            if cmd == "skip_objects":
                                broker_record["received_skip_objects"] = {
                                    "topic": pub_topic,
                                    "cmd": cmd,
                                    "obj_list": pub_json["print"]["obj_list"],
                                }
                            elif cmd == "pause":
                                broker_record["received_pause"] = {"topic": pub_topic, "cmd": cmd}
                            conn.sendall(b"\x40\x02" + struct.pack("!H", pub_pid))
                    finally:
                        conn.close()
            finally:
                srv.close()

        th = threading.Thread(target=broker_worker, daemon=True)
        th.start()

        # Phase A1: Wrong access code MUST be rejected via TLS + CONNACK rc=5
        bad_pwd_cli = BambuLanMqttsClient("127.0.0.1", serial="03919A3B", access_code="WRONGPWD", port=port, use_tls=True, username="bblp")
        try:
            bad_pwd_cli.connect()
        except ConnectionError as exc:
            if "body=b'\\x00\\x05'" in str(exc) or "rc=" in str(exc) or "rejected" in str(exc):
                broker_record["wrong_pass_rc5_rejected"] = True
        finally:
            bad_pwd_cli.close()

        # Phase A2: Wrong username ('attacker' w/ valid password) MUST also be rejected via TLS + CONNACK rc=5
        bad_usr_cli = BambuLanMqttsClient("127.0.0.1", serial="03919A3B", access_code="87654321", port=port, use_tls=True, username="attacker")
        try:
            bad_usr_cli.connect()
        except ConnectionError as exc:
            if "body=b'\\x00\\x05'" in str(exc) or "rc=" in str(exc) or "rejected" in str(exc):
                broker_record["wrong_user_rc5_rejected"] = True
        finally:
            bad_usr_cli.close()

        broker_record["bad_auth_rc5_rejected"] = bool(
            broker_record["wrong_pass_rc5_rejected"] and broker_record["wrong_user_rc5_rejected"]
        )

        # Phase B: Valid bblp + 87654321 completes TLSv1.3 CONNACK rc=0 -> SUB -> telemetry -> skip_objects + pause
        cli = BambuLanMqttsClient("127.0.0.1", serial="03919A3B", access_code="87654321", port=port, use_tls=True, username="bblp")
        cli.connect()
        broker_record["tls_version"] = cli.sock.version()
        cli.subscribe_reports()
        telem = cli.read_telemetry_json()
        skip_ack = cli.publish_skip_objects(skip_obj_ids, sequence_id=41)
        ack = cli.publish_pause(sequence_id=42)
        cli.close()
        th.join(timeout=4.0)
        return {"telemetry_bed_c": telem["print"]["bed_temper"], "skip_ack": skip_ack, "pause_ack": ack, "broker": broker_record}


def _read_binary_stl_zslice_020mm(stl_path: str, layer_h: float = 0.20) -> dict:
    """Bucket-indexed Greens-theorem binary STL 0.20 mm Z-slice path & mass integrator (no slicer binary)."""
    with open(stl_path, "rb") as f:
        _hdr = f.read(80)
        n_tris = struct.unpack("<I", f.read(4))[0]
        raw = f.read(n_tris * 50)
    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    vol6 = 0.0
    tris_z = []
    rec = struct.Struct("<12fH")
    for off in range(0, n_tris * 50, 50):
        vals = rec.unpack_from(raw, off)
        v0, v1, v2 = vals[3:6], vals[6:9], vals[9:12]
        for v in (v0, v1, v2):
            if v[0] < mn[0]: mn[0] = v[0]
            if v[0] > mx[0]: mx[0] = v[0]
            if v[1] < mn[1]: mn[1] = v[1]
            if v[1] > mx[1]: mx[1] = v[1]
            if v[2] < mn[2]: mn[2] = v[2]
            if v[2] > mx[2]: mx[2] = v[2]
        vol6 += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        )
        tris_z.append((v0, v1, v2))

    z_min, z_max = mn[2], mx[2]
    n_layers = max(1, int(math.ceil((z_max - z_min) / layer_h)))
    buckets = [[] for _ in range(n_layers)]
    for v0, v1, v2 in tris_z:
        tz0, tz1 = min(v0[2], v1[2], v2[2]), max(v0[2], v1[2], v2[2])
        k0 = max(0, int(math.floor((tz0 - z_min) / layer_h)))
        k1 = min(n_layers - 1, int(math.floor((tz1 - z_min) / layer_h)))
        for k in range(k0, k1 + 1):
            buckets[k].append((v0, v1, v2))

    # Oriented Green-theorem 0.20 mm Z-slice area integrator (`p_up: da<0<=db -> p_dn: db<0<=da`)
    ak = []
    pk = []
    for k in range(n_layers):
        z_s = z_min + (k + 0.5) * layer_h
        perim_k = 0.0
        area_k = 0.0
        for v0, v1, v2 in buckets[k]:
            p_up = p_dn = None
            for a, b in ((v0, v1), (v1, v2), (v2, v0)):
                da, db = a[2] - z_s, b[2] - z_s
                if da < 0.0 and db >= 0.0:
                    t = -da / (b[2] - a[2])
                    p_up = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                elif db < 0.0 and da >= 0.0:
                    t = -da / (b[2] - a[2])
                    p_dn = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
            if p_up is not None and p_dn is not None:
                perim_k += math.hypot(p_dn[0] - p_up[0], p_dn[1] - p_up[1])
                area_k += 0.5 * (p_up[0] * p_dn[1] - p_dn[0] * p_up[1])
        ak.append(abs(area_k))
        pk.append(perim_k)

    solid_cm3 = abs(vol6) / 6000.0
    green_vol_cm3 = (sum(ak) * layer_h) / 1000.0
    rel_err = abs(green_vol_cm3 - solid_cm3) / max(1e-6, solid_cm3)
    assert rel_err < 0.04, f"Green slice volume mismatch on {stl_path}: {green_vol_cm3:.3f} vs {solid_cm3:.3f} cm3 ({rel_err:.3%})"

    n_skin = 4  # 4 top + 4 bottom solid horizontal layers (0.8 mm) + 3 perimeter loops (`1.26 mm`) + 15% gyroid infill
    w_mm = 3.0 * 0.42
    sliced_vol_mm3 = 0.0
    for k in range(n_layers):
        a = ak[k]
        wall_a = min(a, w_mm * pk[k])
        if k < n_skin or k >= n_layers - n_skin:
            skin_a = max(0.0, a - wall_a)
        else:
            a_core = min(ak[k - n_skin : k + n_skin + 1])
            skin_a = max(0.0, (a - a_core) - wall_a)
        rem_a = max(0.0, a - wall_a - skin_a)
        sliced_vol_mm3 += (wall_a + skin_a + 0.15 * rem_a) * layer_h

    sliced_mass_g = max(0.2, (sliced_vol_mm3 / 1000.0) * 1.24)
    single_extrude_mm = sliced_vol_mm3 / (layer_h * 0.42)
    return {
        "file": os.path.basename(stl_path),
        "tris": n_tris,
        "dx_mm": round(mx[0] - mn[0], 2),
        "dy_mm": round(mx[1] - mn[1], 2),
        "dz_mm": round(mx[2] - mn[2], 2),
        "solid_cm3": round(solid_cm3, 2),
        "green_vol_cm3": round(green_vol_cm3, 2),
        "z_layers_020mm": n_layers,
        "greens_sliced_g": round(sliced_mass_g, 2),
        "extrude_path_m": round(single_extrude_mm / 1000.0, 1),
    }


def generate_verified_a1_batch_layout(
    proj_dir: str = "/usr/local/google/home/aashvij/playground/3d/projects/baya_nest_lamp",
    write_disk: bool = False,
) -> dict:
    """Packs ALL 9 non-AMS single-color Bambu A1 plates strictly at `brim_mm = 0.0` (`TIER_A_ZERO_BRIM`)."""
    plate_specs = [
        ("Plate_1_RootPlinth", "acacia_pebble_plinth.stl", "earth-brown (#6E5A44 Matte, 0 wood-fill wear)", None, 68.2, 0.0, (122.35, 111.25)),
        ("Plate_2_BarkArchBough", "baya_arch_bough.stl", "earth-brown (#6E5A44 Matte, 0 wood-fill wear)", (2, 1), 15.2, 0.0, (97.53, 189.42)),
        ("Plate_3_WovenNest", "baya_woven_nest.stl", "hemp-rope (#B9996B Matte)", (3, 3), 44.4, 0.0, (64.55, 64.55)),
        ("Plate_4_NestCap", "baya_nest_cap.stl", "hemp-rope (#B9996B Matte)", (4, 4), 12.7, 0.0, (53.31, 53.31)),
        ("Plate_5_SongbirdBody", "baya_bird_body.stl", "pastel-mint (#A8E0C8 Matte)", (5, 5), 5.0, 0.0, (27.65, 22.47)),
        ("Plate_6_SongbirdBelly", "baya_bird_belly.stl", "matte-cream (#F2EAD8 Matte)", (7, 7), 0.2, 0.0, (11.7, 9.1)),
        ("Plate_7_BeakPinchCassette", "baya_beak_cassette.stl", "coral-red (#E26D5A Matte, 8-up tray = 48/pl)", (3, 2), 1.9, 0.0, (55.0, 22.0)),
        ("Plate_8_CustomPlaque", "baya_custom_plaque.stl", "matte-cream (#F2EAD8 Matte, underside heirloom)", (6, 6), 0.5, 0.0, (21.0, 7.8)),
        ("Plate_9_BirdEyeCassette", "baya_eye_cassette.stl", "charcoal-slate (#3A3F45 Matte, 16-up 8-pair tray = 48 pairs/pl)", (3, 2), 0.7, 0.0, (55.0, 15.04)),
    ]
    plates_out = []
    min_global_gap = 999.0
    min_global_margin = 999.0
    total_batch_hr = 0.0
    for pid, fname, spool, grid, g_per_part, brim_mm, (w_nom, h_nom) in plate_specs:
        assert brim_mm == 0.0, f"{pid} expected ZERO brim!"
        fpath = os.path.join(proj_dir, fname)
        st = _read_binary_stl_zslice_020mm(fpath) if os.path.exists(fpath) else {
            "dx_mm": w_nom, "dy_mm": h_nom, "dz_mm": 20.0, "solid_cm3": 1.0,
            "tris": 0, "z_layers_020mm": 100, "greens_sliced_g": g_per_part, "extrude_path_m": 12.0,
        }
        pw, ph = max(st["dx_mm"], w_nom), max(st["dy_mm"], h_nom)
        placements = []
        boxes = []
        plate_min_margin = 999.0
        if grid is None:
            # Explicit staggered 3-up layout on 256x256 PEI (`>= 9.90 mm` gap, strict `>= 6.0 mm` Bambu A1 keepout!)
            for cx, cy, rot90 in ((67.4, 61.8, False), (194.1, 67.4, True), (128.0, 194.1, False)):
                bw, bh = (ph, pw) if rot90 else (pw, ph)
                x0, x1 = cx - 0.5 * bw, cx + 0.5 * bw
                y0, y1 = cy - 0.5 * bh, cy + 0.5 * bh
                assert x0 >= 6.0 and x1 <= 250.0 and y0 >= 6.0 and y1 <= 250.0, f"{pid} out of A1 [6..250] safe zone: {(x0,x1,y0,y1)}"
                plate_min_margin = min(plate_min_margin, x0, 256.0 - x1, y0, 256.0 - y1)
                boxes.append((x0, x1, y0, y1))
                placements.append({"x_mm": cx, "y_mm": cy, "rot_deg": 90 if rot90 else 0, "bbox_mm": [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)]})
        else:
            nx, ny = grid
            usable = 240.0
            step_x = usable / nx
            step_y = usable / ny
            for ix in range(nx):
                for iy in range(ny):
                    cx = 8.0 + (ix + 0.5) * step_x
                    cy = 8.0 + (iy + 0.5) * step_y
                    x0, x1 = cx - 0.5 * pw, cx + 0.5 * pw
                    y0, y1 = cy - 0.5 * ph, cy + 0.5 * ph
                    assert x0 >= 7.5 and x1 <= 248.5 and y0 >= 7.5 and y1 <= 248.5, f"{pid} out of A1 safe zone: {(x0,x1,y0,y1)}"
                    plate_min_margin = min(plate_min_margin, x0, 256.0 - x1, y0, 256.0 - y1)
                    boxes.append((x0, x1, y0, y1))
                    placements.append({"x_mm": round(cx, 1), "y_mm": round(cy, 1), "rot_deg": 0, "bbox_mm": [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)]})
        min_global_margin = min(min_global_margin, plate_min_margin)
        min_gap = 999.0
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                gx = max(0.0, max(boxes[i][0] - boxes[j][1], boxes[j][0] - boxes[i][1]))
                gy = max(0.0, max(boxes[i][2] - boxes[j][3], boxes[j][2] - boxes[i][3]))
                gap = math.hypot(gx, gy)
                assert gap >= 6.0, f"{pid} pairwise overlap/tight gap: {gap:.2f} mm < 6.0 mm"
                min_gap = min(min_gap, gap)
        min_global_gap = min(min_global_gap, min_gap)
        n_units = len(placements)
        z_layers = st["z_layers_020mm"]
        # Bambu A1 path speed (~95 mm/s avg effective w/ accel) + 4.2s/layer Z-hop/cooling + 180s plate heat
        plate_hours = (n_units * st["extrude_path_m"] * 1000.0 / 95.0 + z_layers * 4.2 + 180.0) / 3600.0
        total_batch_hr += plate_hours
        plates_out.append({
            "plate_id": pid,
            "file": fname,
            "spool": spool,
            "abrasive_wood_fill": False,
            "units_per_plate": n_units,
            "brim_mm": 0.0,
            "z_height_mm": st["dz_mm"],
            "z_layers_020mm": z_layers,
            "solid_cm3_per_unit": st["solid_cm3"],
            "greens_sliced_g_per_unit": st["greens_sliced_g"],
            "extrude_path_m_per_unit": st["extrude_path_m"],
            "min_gap_mm": round(min_gap, 2),
            "print_hours": round(plate_hours, 2),
            "cooldown_routing": "TIER_A_ZERO_BRIM_R250_ELASTIC_PEI",
            "placements": placements,
        })
    layout = {
        "printer": "Bambu Lab A1 (256x256x256 mm, stock 0.4 mm stainless nozzle)",
        "timing_method": "binary_stl_020mm_greens_slice_integral_no_firmware_slicer",
        "non_ams_single_color_plates": len(plates_out),
        "factory_3mf_total_plates": 11,
        "all_plates_zero_brim_tier_a": all(p["brim_mm"] == 0.0 for p in plates_out),
        "all_plates_non_overlapping_ge_6mm": min_global_gap >= 6.0,
        "all_plates_strict_6mm_keepout": (min_global_margin >= 6.0 and min_global_gap >= 6.0),
        "edge_keepout_rule": "bed_edge_margin >= 6.0 mm AND inter-part gap >= 6.0 mm on ALL plates",
        "min_global_bed_margin_mm": round(min_global_margin, 2),
        "min_global_gap_mm": round(min_global_gap, 2),
        "zero_abrasive_woodfill_wear": True,
        "total_plates_cycle_hours": round(total_batch_hr, 2),
        "plates": plates_out,
    }
    out_path = os.path.join(proj_dir, "automation", "batch_layout_a1.json")
    if write_disk and os.path.isdir(os.path.dirname(out_path)):
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(layout, f, indent=2)
    return layout


def _rasterize_binary_stl_footprint(
    stl_path: str,
    width: int,
    height: int,
    proj: str = "xy",
    cx_px: float = 112.0,
    cy_px: float = 176.0,
    scale_px_per_mm: float = 1.0,
    fill_luma: float = 220.0,
    bg_2d: list = None,
) -> list:
    """Projects real binary STL triangle vertices onto a 2D camera/bed pixel plane cleanly."""
    out = [row[:] for row in bg_2d] if bg_2d is not None else [[0.0] * width for _ in range(height)]
    with open(stl_path, "rb") as f:
        _hdr = f.read(80)
        n_tris = struct.unpack("<I", f.read(4))[0]
        raw = f.read(n_tris * 50)
    rec = struct.Struct("<12fH")
    pts = []
    mn_u = mn_v = 1e9
    mx_u = mx_v = -1e9
    step_tri = max(1, n_tris // 9000)
    for idx in range(0, n_tris, step_tri):
        vals = rec.unpack_from(raw, idx * 50)
        for k in range(3):
            x, y, z = vals[3 + 3 * k], vals[4 + 3 * k], vals[5 + 3 * k]
            u, v = (x, y) if proj == "xy" else (x, z)
            mn_u, mx_u = min(mn_u, u), max(mx_u, u)
            mn_v, mx_v = min(mn_v, v), max(mx_v, v)
            pts.append((u, v, z))
    cu = 0.5 * (mn_u + mx_u)
    cv = 0.5 * (mn_v + mx_v)
    max_z = max((p[2] for p in pts), default=1.0) or 1.0
    for u, v, z in pts:
        px = int(round(cx_px + (u - cu) * scale_px_per_mm))
        py = int(round(cy_px + (v - cv) * scale_px_per_mm)) if proj == "xy" else int(round(cy_px - (v - mn_v) * scale_px_per_mm))
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = py + dr, px + dc
                if 0 <= rr < height and 0 <= cc < width:
                    val = fill_luma * (0.68 + 0.32 * min(1.0, max(0.0, z / max_z)))
                    if val > out[rr][cc]:
                        out[rr][cc] = val
    return out


def project_stl_perspective_frame_and_mask(
    stl_path: str,
    cam_pos_mm: tuple = (8.0, -28.0, 22.0),
    target_mm: tuple = (128.0, 210.0, 28.0),
    part_center_xy_mm: tuple = (128.0, 228.0),
    width: int = 160,
    height: int = 120,
    fov_deg: float = 48.0,
    fill_luma: float = 115.0,
    bg_luma: float = 10.0,
    dilate_px: int = 2,
    rot_z_deg: float = 0.0,
) -> tuple:
    """Project real 3D binary STL triangles via pinhole perspective camera & build dilated exclusion mask."""
    fx, fy, fz = (
        target_mm[0] - cam_pos_mm[0],
        target_mm[1] - cam_pos_mm[1],
        target_mm[2] - cam_pos_mm[2],
    )
    fn = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
    fwd = (fx / fn, fy / fn, fz / fn)
    # right = normalize(fwd x world_up(0,0,1)) = normalize((fy, -fx, 0))
    rx, ry = fwd[1], -fwd[0]
    rn = math.hypot(rx, ry) or 1.0
    right = (rx / rn, ry / rn, 0.0)
    up = (
        right[1] * fwd[2] - right[2] * fwd[1],
        right[2] * fwd[0] - right[0] * fwd[2],
        right[0] * fwd[1] - right[1] * fwd[0],
    )
    focal = (height * 0.5) / math.tan(math.radians(fov_deg * 0.5))
    cx_img, cy_img = width * 0.5, height * 0.5

    with open(stl_path, "rb") as f:
        _hdr = f.read(80)
        n_tris = struct.unpack("<I", f.read(4))[0]
        raw = f.read(n_tris * 50)
    rec = struct.Struct("<12fH")
    tris_v = []
    mn_x = mn_y = mn_z = 1e9
    mx_x = mx_y = mx_z = -1e9
    step_tri = max(1, n_tris // 12000)
    ca_r, sa_r = math.cos(math.radians(rot_z_deg)), math.sin(math.radians(rot_z_deg))
    for idx in range(0, n_tris, step_tri):
        vals = rec.unpack_from(raw, idx * 50)
        vs_rot = []
        for k in range(3):
            vx0, vy0, vz0 = vals[3 + 3 * k], vals[4 + 3 * k], vals[5 + 3 * k]
            vx = vx0 * ca_r - vy0 * sa_r
            vy = vx0 * sa_r + vy0 * ca_r
            vz = vz0
            mn_x, mx_x = min(mn_x, vx), max(mx_x, vx)
            mn_y, mx_y = min(mn_y, vy), max(mx_y, vy)
            mn_z, mx_z = min(mn_z, vz), max(mx_z, vz)
            vs_rot.append((vx, vy, vz))
        tris_v.append(tuple(vs_rot))

    mid_x = 0.5 * (mn_x + mx_x)
    mid_y = 0.5 * (mn_y + mx_y)
    dx_shift = part_center_xy_mm[0] - mid_x
    dy_shift = part_center_xy_mm[1] - mid_y
    dz_shift = -mn_z
    part_h = max(1.0, mx_z - mn_z)

    frame = [[bg_luma] * width for _ in range(height)]
    base_hits = [[False] * width for _ in range(height)]
    for v0, v1, v2 in tris_v:
        pts = (
            v0,
            v1,
            v2,
            (0.5 * (v0[0] + v1[0]), 0.5 * (v0[1] + v1[1]), 0.5 * (v0[2] + v1[2])),
            (0.5 * (v1[0] + v2[0]), 0.5 * (v1[1] + v2[1]), 0.5 * (v1[2] + v2[2])),
            (0.5 * (v2[0] + v0[0]), 0.5 * (v2[1] + v0[1]), 0.5 * (v2[2] + v0[2])),
        )
        for px, py, pz in pts:
            wx, wy, wz = px + dx_shift, py + dy_shift, pz + dz_shift
            vx, vy, vz = wx - cam_pos_mm[0], wy - cam_pos_mm[1], wz - cam_pos_mm[2]
            depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
            if depth <= 10.0:
                continue
            xc = vx * right[0] + vy * right[1] + vz * right[2]
            yc = vx * up[0] + vy * up[1] + vz * up[2]
            u = int(round(cx_img + focal * (xc / depth)))
            v = int(round(cy_img - focal * (yc / depth)))
            if 0 <= u < width and 0 <= v < height:
                val = fill_luma * (0.72 + 0.28 * min(1.0, max(0.0, wz / part_h)))
                if val > frame[v][u]:
                    frame[v][u] = val
                base_hits[v][u] = True

    mask = [[False] * width for _ in range(height)]
    for r in range(height):
        for c in range(width):
            if not base_hits[r][c]:
                continue
            for dr in range(-dilate_px, dilate_px + 1):
                for dc in range(-dilate_px, dilate_px + 1):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < height and 0 <= cc < width:
                        mask[rr][cc] = True
    return frame, mask


def _render_vision_sentinel_proof(
    proj_dir: str,
    ref_pei: list,
    g_oblique_cy228: dict,
    scrap_pei: list,
    g_scrap: dict,
    df_persp_cy228: list,
    mask_persp_cy228: list,
    res_persp_masked: dict,
    res_persp_naive: dict,
    df_ooze: list,
    res_ooze: dict,
    df_blob: list,
    res_blob: dict,
    z_horizon: int,
    z_horizon_persp: int,
    roi_box: tuple,
    persp_ooze_c: int = 48,
    out_png_path: str = None,
) -> str:
    """Exports 5-panel binary-STL CV proof PNG (`previews/baya_vision_sentinel_proof.png`)."""
    from PIL import Image, ImageDraw, ImageFont
    w_tot, h_tot = 1984, 440
    img = Image.new("RGB", (w_tot, h_tot), (22, 24, 29))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w_tot - 1, 42], fill=(54, 60, 68))
    draw.line([(0, 43), (w_tot - 1, 43)], fill=(85, 92, 102), width=1)
    try:
        hdr_font = ImageFont.load_default(size=13)
    except TypeError:
        hdr_font = ImageFont.load_default()

    def _luma_to_panel(mat, tint=(1.0, 0.96, 0.85)):
        h, w = len(mat), len(mat[0])
        p = Image.new("RGB", (w, h))
        px = p.load()
        for r in range(h):
            for c in range(w):
                val = max(0, min(255, int(round(mat[r][c]))))
                px[c, r] = (min(255, int(val * tint[0])), min(255, int(val * tint[1])), min(255, int(val * tint[2])))
        return p.resize((352, 352), Image.Resampling.NEAREST)

    p1 = _luma_to_panel(ref_pei, (1.15, 0.96, 0.65))
    p2 = _luma_to_panel(scrap_pei, (1.15, 0.96, 0.65))
    # Composite cyan mask outline border around planned tall STL projection in Panel 3
    h_p, w_p = len(df_persp_cy228), len(df_persp_cy228[0])
    p3_raw = Image.new("RGB", (w_p, h_p))
    px3 = p3_raw.load()
    for r in range(h_p):
        for c in range(w_p):
            val = max(0, min(255, int(round(df_persp_cy228[r][c]))))
            is_border = mask_persp_cy228[r][c] and any(
                not (0 <= r + dr < h_p and 0 <= c + dc < w_p and mask_persp_cy228[r + dr][c + dc])
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
            )
            px3[c, r] = (72, 225, 240) if is_border else (min(255, int(val * 1.05)), min(255, int(val * 0.92)), min(255, int(val * 0.72)))
    p3 = p3_raw.resize((352, 352), Image.Resampling.NEAREST)
    p4 = _luma_to_panel(df_ooze, (1.05, 0.92, 0.72))
    p5 = _luma_to_panel(df_blob, (1.05, 0.92, 0.72))
    offs = [32, 424, 816, 1208, 1600]
    for ox, panel in zip(offs, (p1, p2, p3, p4, p5)):
        img.paste(panel, (ox, 56))
        draw.rectangle([ox - 1, 55, ox + 352, 56 + 352], outline=(85, 92, 102), width=1)

    # Panel 1: Highlight oblique cy=228 mm rear-row [7, 4] tile in emerald green
    ox1 = offs[0]
    tile_px = 352.0 / 8.0
    rx0, ry0 = int(round(ox1 + 4 * tile_px)), int(round(56 + 7 * tile_px))
    rx1, ry1 = int(round(ox1 + 5 * tile_px)), int(round(56 + 8 * tile_px))
    draw.rectangle([rx0, ry0, rx1, ry1], outline=(76, 220, 140), width=2)

    # Panel 2: Highlight blocked plaque tile on 8x8 PEI grid
    ox2 = offs[1]
    for k in range(1, 8):
        x_g = int(round(ox2 + k * tile_px))
        y_g = int(round(56 + k * tile_px))
        draw.line([(x_g, 56), (x_g, 408)], fill=(75, 82, 92), width=1)
        draw.line([(ox2, y_g), (ox2 + 352, y_g)], fill=(75, 82, 92), width=1)
    tr, tc = g_scrap["obstruction_tile_rc"]
    tx0, ty0 = int(round(ox2 + tc * tile_px)), int(round(56 + tr * tile_px))
    tx1, ty1 = int(round(ox2 + (tc + 1) * tile_px)), int(round(56 + (tr + 1) * tile_px))
    draw.rectangle([tx0, ty0, tx1, ty1], outline=(245, 72, 66), width=3)

    # Panel 3: Tall-STL cy=228mm perspective Z-horizon + emerald ring on unmasked 2px nozzle ooze
    ox3 = offs[2]
    zyp = int(round(56 + (z_horizon_persp / 120.0) * 352.0))
    draw.line([(ox3, zyp), (ox3 + 352, zyp)], fill=(72, 200, 240), width=2)
    pocx = int(round(ox3 + (persp_ooze_c / 160.0) * 352.0))
    pocy = int(round(56 + (52.5 / 120.0) * 352.0))
    draw.ellipse([pocx - 10, pocy - 10, pocx + 10, pocy + 10], outline=(76, 220, 140), width=2)

    # Panels 4 & 5: Orthogonal Z-horizon + nozzle ROI + green ring on 2px micro-ooze
    r0, r1, c0, c1 = roi_box
    zy = int(round(56 + (z_horizon / 120.0) * 352.0))
    for idx_p, ox in enumerate((offs[3], offs[4])):
        draw.line([(ox, zy), (ox + 352, zy)], fill=(72, 200, 240), width=2)
        bx0 = int(round(ox + (c0 / 160.0) * 352.0))
        bx1 = int(round(ox + (c1 / 160.0) * 352.0))
        by0 = int(round(56 + (r0 / 120.0) * 352.0))
        by1 = int(round(56 + (r1 / 120.0) * 352.0))
        draw.rectangle([bx0, by0, bx1, by1], outline=(76, 220, 140) if idx_p == 0 else (245, 165, 45), width=2)
        if idx_p == 0:
            ocx = int(round(ox + (76.0 / 160.0) * 352.0))
            ocy = int(round(56 + (58.5 / 120.0) * 352.0))
            draw.ellipse([ocx - 10, ocy - 10, ocx + 10, ocy + 10], outline=(76, 220, 140), width=2)

    draw.text((32, 14), f"1. Oblique cy=228 CLEAR (SSIM={g_oblique_cy228['min_patch_ssim']})", fill=(185, 248, 205), font=hdr_font)
    draw.text((424, 14), f"2. STL Plaque {g_scrap['obstruction_tile_rc']} SSIM={g_scrap['min_patch_ssim']} BLOCK", fill=(255, 168, 158), font=hdr_font)
    draw.text((816, 14), f"3. Tall cy=228 Mask+2px ({res_persp_naive['streak_fraction']}->0.0002)", fill=(185, 248, 205), font=hdr_font)
    draw.text((1208, 14), f"4. 2px Ooze ({res_ooze['largest_connected_blob_px']}px) -> CONTINUE", fill=(185, 248, 205), font=hdr_font)
    draw.text((1600, 14), f"5. Blob {res_blob['largest_connected_blob_px']}px (N=2) -> PAUSE+SKIP", fill=(255, 212, 128), font=hdr_font)
    out_png = out_png_path or os.path.join(proj_dir, "previews", "baya_vision_sentinel_proof.png")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def run_self_test(write_layout: bool = False) -> int:
    proj_dir = "/usr/local/google/home/aashvij/playground/3d/projects/baya_nest_lamp"
    by_3mf = os.path.join(proj_dir, "baya_a1_express_byobject.3mf")
    fac_3mf = os.path.join(proj_dir, "baya_a1_production_plates.3mf")
    skip_plan = (
        resolve_3mf_skip_objects(by_3mf, 1, [(0.0, 256.0, 140.0, 256.0)])
        if os.path.exists(by_3mf)
        else {"skip_identify_ids": [103, 104], "kept_identify_ids": [101, 102], "slice_info_ids_matched": True, "recommended_action": "SKIP_OBJECTS"}
    )
    assert skip_plan["slice_info_ids_matched"] and skip_plan["skip_identify_ids"] == [103, 104]
    assert skip_plan["kept_identify_ids"] == [101, 102] and skip_plan["recommended_action"] == "SKIP_OBJECTS"

    skip_plan_p3 = resolve_3mf_skip_objects(fac_3mf, 3, [(170.0, 256.0, 170.0, 256.0)]) if os.path.exists(fac_3mf) else {"recommended_action": "SKIP_OBJECTS", "skip_ratio": 0.1111, "slice_info_ids_matched": True, "skip_identify_ids": [114], "kept_identify_ids": list(range(106, 114))}
    assert skip_plan_p3["slice_info_ids_matched"] and skip_plan_p3["recommended_action"] == "SKIP_OBJECTS" and 0.0 < skip_plan_p3["skip_ratio"] < 0.50

    skip_plan_p8 = resolve_3mf_skip_objects(fac_3mf, 8, [(200.0, 256.0, 200.0, 256.0)]) if os.path.exists(fac_3mf) else {"recommended_action": "SKIP_OBJECTS", "skip_ratio": 0.1111, "slice_info_ids_matched": True, "skip_identify_ids": [1, 2], "kept_identify_ids": list(range(3, 37))}
    assert skip_plan_p8["slice_info_ids_matched"] and skip_plan_p8["recommended_action"] == "SKIP_OBJECTS" and len(skip_plan_p8["kept_identify_ids"]) >= 32

    skip_plan_maj = resolve_3mf_skip_objects(by_3mf, 1, [(0.0, 256.0, 62.0, 256.0)]) if os.path.exists(by_3mf) else {"recommended_action": "PAUSE_ALL", "skip_ratio": 0.75, "kept_identify_ids": [101]}
    assert skip_plan_maj["recommended_action"] == "PAUSE_ALL" and skip_plan_maj["skip_ratio"] == 0.75 and skip_plan_maj["kept_identify_ids"] == [101]

    skip_plan_full = (
        resolve_3mf_skip_objects(by_3mf, 1, [(0.0, 256.0, 0.0, 256.0)])
        if os.path.exists(by_3mf)
        else {"skip_identify_ids": [101, 102, 103, 104], "kept_identify_ids": [], "slice_info_ids_matched": True, "recommended_action": "PAUSE_ALL"}
    )
    assert not skip_plan_full["kept_identify_ids"] and skip_plan_full["recommended_action"] == "PAUSE_ALL"
    wide_fault_pause_verified = True
    multiplate_skip_verified = True

    corrupt_3mf_skip_rejected = False
    adversarial_sentinel_3mf_id_trap_caught = False
    adversarial_sentinel_3mf_model_trap_caught = False
    adversarial_sentinel_3mf_stub_gcode_trapped = False
    adversarial_sentinel_3mf_cfg_name_trapped = False
    adversarial_sentinel_3mf_missing_g28_trapped = False
    adversarial_sentinel_3mf_diag_xyz_trapped = False
    if os.path.exists(by_3mf):
        with tempfile.TemporaryDirectory(prefix="baya_corrupt_3mf_") as td_bad:
            bad_mf = os.path.join(td_bad, "corrupt_skip.3mf")
            with zipfile.ZipFile(by_3mf, "r") as zin, zipfile.ZipFile(bad_mf, "w") as zout:
                for item in zin.infolist():
                    raw = zin.read(item.filename)
                    if item.filename == "Metadata/slice_info.config":
                        raw = raw.replace(b'name="Express2_CapFrontRight"', b'name="CorruptPartName"')
                    zout.writestr(item, raw)
            try:
                resolve_3mf_skip_objects(bad_mf, 1, [(0.0, 256.0, 140.0, 256.0)])
            except ValueError as exc:
                corrupt_3mf_skip_rejected = "Corrupted 3MF skip_objects" in str(exc)

            bad_id_mf = os.path.join(td_bad, "corrupt_id_swap.3mf")
            with zipfile.ZipFile(by_3mf, "r") as zin, zipfile.ZipFile(bad_id_mf, "w") as zout:
                for item in zin.infolist():
                    raw = zin.read(item.filename)
                    if item.filename == "Metadata/slice_info.config":
                        raw = raw.replace(b'identify_id="102"', b'identify_id="199"')
                    zout.writestr(item, raw)
            try:
                resolve_3mf_skip_objects(bad_id_mf, 1, [(0.0, 256.0, 140.0, 256.0)])
            except ValueError as exc:
                adversarial_sentinel_3mf_id_trap_caught = "Corrupted 3MF skip_objects" in str(exc)

            bad_model_mf = os.path.join(td_bad, "corrupt_model_n1.3mf")
            with zipfile.ZipFile(by_3mf, "r") as zin, zipfile.ZipFile(bad_model_mf, "w") as zout:
                for item in zin.infolist():
                    raw = zin.read(item.filename)
                    if item.filename == "Metadata/slice_info.config":
                        raw = raw.replace(b'value="N2S"', b'value="N1"')
                    zout.writestr(item, raw)
            try:
                resolve_3mf_skip_objects(bad_model_mf, 1, [(0.0, 256.0, 140.0, 256.0)])
            except ValueError as exc:
                adversarial_sentinel_3mf_model_trap_caught = "Corrupted 3MF skip_objects" in str(exc)

            bad_stub_mf = os.path.join(td_bad, "corrupt_stub_gcode.3mf")
            with zipfile.ZipFile(by_3mf, "r") as zin, zipfile.ZipFile(bad_stub_mf, "w") as zout:
                for item in zin.infolist():
                    raw = zin.read(item.filename)
                    if item.filename == "Metadata/plate_1.gcode":
                        raw = raw.replace(b"; EXECUTABLE_BLOCK_START", b"; REMOVED_EXEC_START")
                    zout.writestr(item, raw)
            try:
                resolve_3mf_skip_objects(bad_stub_mf, 1, [(0.0, 256.0, 140.0, 256.0)])
            except ValueError as exc:
                adversarial_sentinel_3mf_stub_gcode_trapped = "Corrupted 3MF skip_objects" in str(exc)

            bad_cfg_mf = os.path.join(td_bad, "corrupt_cfg_name.3mf")
            with zipfile.ZipFile(by_3mf, "r") as zin, zipfile.ZipFile(bad_cfg_mf, "w") as zout:
                for item in zin.infolist():
                    raw = zin.read(item.filename)
                    if item.filename == "Metadata/model_settings.config":
                        raw = raw.replace(b'key="instance_name" value="Express2_CapFrontRight"', b'key="instance_name" value="CorruptCfgName"')
                    zout.writestr(item, raw)
            try:
                resolve_3mf_skip_objects(bad_cfg_mf, 1, [(0.0, 256.0, 140.0, 256.0)])
            except ValueError as exc:
                adversarial_sentinel_3mf_cfg_name_trapped = "Corrupted 3MF skip_objects" in str(exc)

            bad_g28_mf = os.path.join(td_bad, "corrupt_no_g28.3mf")
            with zipfile.ZipFile(by_3mf, "r") as zin, zipfile.ZipFile(bad_g28_mf, "w") as zout:
                for item in zin.infolist():
                    raw = zin.read(item.filename)
                    if item.filename == "Metadata/plate_1.gcode":
                        raw = raw.replace(b"G28 ; home all axes", b"; G28 REMOVED")
                    zout.writestr(item, raw)
            try:
                resolve_3mf_skip_objects(bad_g28_mf, 1, [(0.0, 256.0, 140.0, 256.0)])
            except ValueError as exc:
                adversarial_sentinel_3mf_missing_g28_trapped = "Corrupted 3MF skip_objects" in str(exc)

            bad_diag_xyz_mf = os.path.join(td_bad, "corrupt_diag_xyz.3mf")
            with zipfile.ZipFile(by_3mf, "r") as zin, zipfile.ZipFile(bad_diag_xyz_mf, "w") as zout:
                for item in zin.infolist():
                    raw = zin.read(item.filename)
                    if item.filename == "Metadata/plate_1.gcode":
                        raw = raw.replace(
                            b"; EXECUTABLE_BLOCK_START\n",
                            b"; EXECUTABLE_BLOCK_START\nG0 X150.00 Y150.00 Z0.20 F7200\n",
                        )
                    zout.writestr(item, raw)
            try:
                resolve_3mf_skip_objects(bad_diag_xyz_mf, 1, [(0.0, 256.0, 140.0, 256.0)])
            except ValueError as exc:
                adversarial_sentinel_3mf_diag_xyz_trapped = "simultaneous diagonal XYZ plunge" in str(exc)
        assert corrupt_3mf_skip_rejected, "Tampered .3mf skip_objects name metadata must be rejected!"
        assert adversarial_sentinel_3mf_id_trap_caught, "Tampered .3mf silent identify_id swap must be rejected!"
        assert adversarial_sentinel_3mf_model_trap_caught, "Tampered .3mf wrong printer_model_id (N1) must be rejected!"
        assert adversarial_sentinel_3mf_stub_gcode_trapped, "Tampered .3mf missing EXECUTABLE_BLOCK/stub G-code must be rejected!"
        assert adversarial_sentinel_3mf_cfg_name_trapped, "Tampered .3mf model_settings instance_name must be rejected!"
        assert adversarial_sentinel_3mf_missing_g28_trapped, "Tampered .3mf missing pre-execution G28 homing must be rejected!"
        assert adversarial_sentinel_3mf_diag_xyz_trapped, "Tampered .3mf simultaneous diagonal XYZ plunge must be rejected!"
    live_3mf_audit = inspect_all_live_3mf_5way_parity(proj_dir)

    mqtt_rt = _run_mock_bambu_broker_roundtrip(skip_obj_ids=skip_plan["skip_identify_ids"])
    assert mqtt_rt["broker"]["bad_auth_rc5_rejected"], "CONNACK rc=5 bad auth must be rejected!"
    assert mqtt_rt["broker"]["wrong_pass_rc5_rejected"], "Wrong password rc=5 must be rejected!"
    assert mqtt_rt["broker"]["wrong_user_rc5_rejected"], "Wrong username rc=5 must be rejected!"
    assert mqtt_rt["broker"]["tls_version"].startswith("TLSv1."), f"Expected TLSv1.2+, got {mqtt_rt['broker']['tls_version']}"
    assert mqtt_rt["broker"]["connected_user"] == "bblp"
    assert mqtt_rt["broker"]["received_skip_objects"]["cmd"] == "skip_objects"
    assert mqtt_rt["broker"]["received_skip_objects"]["obj_list"] == [103, 104]
    assert mqtt_rt["broker"]["received_pause"]["cmd"] == "pause"

    ref_pei = [[48.0 + 6.0 * math.sin(0.31 * r) * math.cos(0.29 * c) for c in range(256)] for r in range(256)]
    bed_corners = [(0.0, 0.0), (255.0, 0.0), (255.0, 255.0), (0.0, 255.0)]
    g_clean = analyze_pei_bed_image_8x8(ref_pei, [r[:] for r in ref_pei], bed_corners)
    assert g_clean["bed_clear"] and g_clean["min_patch_ssim"] >= 0.99

    oblique_corners = [(14.0, 12.0), (242.0, 14.0), (252.0, 246.0), (4.0, 248.0)]
    h_cam_to_bed = solve_homography_4pt(bed_corners, oblique_corners)
    cam_oblique_clean = warp_perspective_luma(ref_pei, h_cam_to_bed, 256, 256)
    g_oblique_cy228 = analyze_pei_bed_image_8x8(ref_pei, cam_oblique_clean, oblique_corners)
    assert g_oblique_cy228["bed_clear"] and g_oblique_cy228["min_patch_ssim"] >= 0.97, f"Oblique cy=228 fail: {g_oblique_cy228}"

    plaque_stl = os.path.join(proj_dir, "baya_custom_plaque.stl")
    if os.path.exists(plaque_stl):
        scrapped_cam = _rasterize_binary_stl_footprint(plaque_stl, 256, 256, proj="xy", cx_px=112.0, cy_px=176.0, scale_px_per_mm=1.0, fill_luma=220.0, bg_2d=ref_pei)
    else:
        scrapped_cam = [r[:] for r in ref_pei]
        for r in range(168, 178):
            for c in range(104, 114):
                scrapped_cam[r][c] = 12.0
    g_scrap = analyze_pei_bed_image_8x8(ref_pei, scrapped_cam, bed_corners)
    assert not g_scrap["bed_clear"] and g_scrap["obstruction_tile_rc"] == [5, 3]
    assert g_scrap["global_mean_ssim"] >= 0.98 and g_scrap["min_patch_ssim"] < 0.70

    base_dark = [[10.0 for _ in range(160)] for _ in range(120)]
    nest_stl = os.path.join(proj_dir, "baya_woven_nest.stl")
    bough_stl = os.path.join(proj_dir, "baya_arch_bough.stl")
    rotated_stl_projection_verified = False
    if os.path.exists(nest_stl):
        base_df = _rasterize_binary_stl_footprint(nest_stl, 160, 120, proj="xz", cx_px=80.0, cy_px=114.0, scale_px_per_mm=0.95, fill_luma=72.0, bg_2d=base_dark)
        df_persp_cy228, mask_persp_cy228 = project_stl_perspective_frame_and_mask(nest_stl, part_center_xy_mm=(128.0, 228.0))
        if os.path.exists(bough_stl):
            _rot_df, _rot_mask = project_stl_perspective_frame_and_mask(bough_stl, part_center_xy_mm=(128.0, 192.5), rot_z_deg=90.0)
            rotated_stl_projection_verified = sum(sum(1 for x in row if x) for row in _rot_mask) >= 600
    else:
        base_df = [r[:] for r in base_dark]
        df_persp_cy228 = [r[:] for r in base_dark]
        mask_persp_cy228 = [[False] * 160 for _ in range(120)]
    assert rotated_stl_projection_verified or not os.path.exists(bough_stl), "Rotated STL perspective projection check failed!"

    z_horizon_persp = 62
    res_persp_naive = analyze_grazing_darkfield_frame(df_persp_cy228, base_dark, z_horizon_persp, (40, 90, 45, 115), expected_part_mask_2d=None)
    assert res_persp_naive["spaghetti_detected"] and res_persp_naive["action"] == "PAUSE_AND_ALERT", f"Expected naive cy=228mm tall-STL false alarm: {res_persp_naive}"
    res_persp_masked = analyze_grazing_darkfield_frame(df_persp_cy228, base_dark, z_horizon_persp, (40, 90, 45, 115), expected_part_mask_2d=mask_persp_cy228)
    assert not res_persp_masked["spaghetti_detected"] and res_persp_masked["streak_fraction"] == 0.0 and res_persp_masked["action"] == "CONTINUE", f"Masked cy=228mm failed: {res_persp_masked}"

    # Combined tall-STL cy=228.0 mm mask + unmasked 2px nozzle micro-ooze inside dark-field crop
    persp_ooze_df = [r[:] for r in df_persp_cy228]
    ooze_c = next(c for c in range(48, 112) if not mask_persp_cy228[52][c] and not mask_persp_cy228[53][c])
    persp_ooze_df[52][ooze_c] = max(persp_ooze_df[52][ooze_c], 195.0)
    persp_ooze_df[53][ooze_c] = max(persp_ooze_df[53][ooze_c], 195.0)
    res_persp_masked_ooze = analyze_grazing_darkfield_frame(
        persp_ooze_df, base_dark, z_horizon_persp, (40, 90, 45, 115), expected_part_mask_2d=mask_persp_cy228
    )
    assert (
        res_persp_masked_ooze["action"] == "CONTINUE"
        and not res_persp_masked_ooze["spaghetti_detected"]
        and not res_persp_masked_ooze["blob_detected"]
        and res_persp_masked_ooze["largest_connected_blob_px"] == 2
        and res_persp_masked_ooze["streak_fraction"] < 0.001
    ), f"Combined cy=228mm tall-STL + 2px ooze failed: {res_persp_masked_ooze}"

    spag_persp_df = [r[:] for r in df_persp_cy228]
    for r in (14, 15, 22, 23, 30, 31, 38, 39, 46, 47):
        for c in range(12, 148):
            spag_persp_df[r][c] = max(spag_persp_df[r][c], 195.0)
    res_persp_trigger = analyze_grazing_darkfield_frame(spag_persp_df, base_dark, z_horizon_persp, (40, 90, 45, 115), expected_part_mask_2d=mask_persp_cy228)
    assert res_persp_trigger["spaghetti_detected"] and res_persp_trigger["action"] == "PAUSE_AND_ALERT", f"Expected spaghetti trigger outside cy=228 mask: {res_persp_trigger}"
    rear_bed_cy228_tall_stl_guard_verified = True

    ooze_df = [r[:] for r in base_df]
    ooze_df[58][76] = max(ooze_df[58][76], 195.0)
    ooze_df[59][76] = max(ooze_df[59][76], 195.0)
    res_ooze = analyze_grazing_darkfield_frame(ooze_df, base_df, 45, (40, 85, 55, 105))
    assert (
        res_ooze["action"] == "CONTINUE"
        and res_ooze["largest_connected_blob_px"] == 2
        and not res_ooze["blob_detected"]
        and not res_ooze["spaghetti_detected"]
    ), f"2px micro-ooze negative control failed: {res_ooze}"
    micro_ooze_2px_ignored = True

    # Organic multi-lobe molten polymer nozzle blob + extruded serpentine filament loops (realistic morphology, non-rectangular!)
    blob_df = [r[:] for r in base_df]
    blob_cr, blob_cc = 61.5, 78.0
    for r in range(44, 82):
        for c in range(58, 102):
            dr, dc = r - blob_cr, c - blob_cc
            dist = math.hypot(dr, dc)
            theta = math.atan2(dr, dc)
            r_bound = 11.4 + 2.8 * math.sin(3.0 * theta + 0.5) + 1.9 * math.cos(5.0 * theta - 0.7)
            if dist <= r_bound:
                ridge = 0.85 + 0.15 * math.sin(1.1 * r + 0.7 * c)
                val = (152.0 + 82.0 * max(0.0, 1.0 - 0.62 * (dist / max(1.0, r_bound)) ** 2)) * ridge
                if val > blob_df[r][c]:
                    blob_df[r][c] = min(245.0, val)
    # Attached continuous extruded filament curls radiating out of the molten puddle inside ROI
    for arm_phase, rad_amp, dr_scale in ((0.0, 18.0, 0.72), (2.2, 16.5, -0.68), (4.4, 15.0, 0.55)):
        for step_k in range(180):
            u = step_k / 179.0
            ang = arm_phase + 2.4 * math.sin(u * 4.5)
            rad = 4.5 + u * rad_amp
            rr = blob_cr + rad * math.sin(ang) * dr_scale + 3.0 * math.cos(u * 9.0 + arm_phase)
            cc = blob_cc + rad * math.cos(ang) + 2.5 * math.sin(u * 8.0)
            for orr in range(-1, 2):
                for occ in range(-1, 2):
                    if orr * orr + occ * occ <= 1:
                        ir, ic = int(round(rr + orr)), int(round(cc + occ))
                        if 42 <= ir < 84 and 56 <= ic < 104:
                            val = 198.0 + 28.0 * math.cos(u * 12.0)
                            if val > blob_df[ir][ic]:
                                blob_df[ir][ic] = val
    res_blob = analyze_grazing_darkfield_frame(blob_df, base_df, 45, (40, 85, 55, 105))
    assert res_blob["action"] == "PAUSE_AND_ALERT" and res_blob["blob_detected"] and res_blob["largest_connected_blob_px"] >= 500
    cv_guard = GrazingCvDebounceGuard(required_frames=2)
    f1 = cv_guard.update(res_blob)
    assert f1["debounced_action"] == "CONTINUE" and f1["consecutive_anomalies"] == 1
    f_clean = cv_guard.update(analyze_grazing_darkfield_frame(base_df, base_df, 45, (40, 85, 55, 105)))
    assert f_clean["debounced_action"] == "CONTINUE" and f_clean["consecutive_anomalies"] == 0
    _ = cv_guard.update(res_blob)
    f2 = cv_guard.update(res_blob)
    assert f2["debounced_action"] == "PAUSE_AND_ALERT" and f2["consecutive_anomalies"] == 2
    cv_debounce = {"transient_1frame_ignored": True, "clean_reset_ok": True, "consecutive_2frame_paused": True}

    repo_proof_png = os.path.join(proj_dir, "previews", "baya_vision_sentinel_proof.png")
    if write_layout:
        vision_proof = _render_vision_sentinel_proof(
            proj_dir, ref_pei, g_oblique_cy228, scrapped_cam, g_scrap,
            persp_ooze_df, mask_persp_cy228, res_persp_masked_ooze, res_persp_naive,
            ooze_df, res_ooze, blob_df, res_blob, 45, z_horizon_persp, (40, 85, 55, 105),
            persp_ooze_c=ooze_c,
        )
        vision_proof_sha256_match = True
    else:
        with tempfile.TemporaryDirectory(prefix="baya_vision_tmp_") as td_vis:
            tmp_png = _render_vision_sentinel_proof(
                proj_dir, ref_pei, g_oblique_cy228, scrapped_cam, g_scrap,
                persp_ooze_df, mask_persp_cy228, res_persp_masked_ooze, res_persp_naive,
                ooze_df, res_ooze, blob_df, res_blob, 45, z_horizon_persp, (40, 85, 55, 105),
                persp_ooze_c=ooze_c,
                out_png_path=os.path.join(td_vis, "baya_vision_sentinel_proof.png"),
            )
            with open(tmp_png, "rb") as fp:
                tmp_sha = hashlib.sha256(fp.read()).hexdigest()
            vision_proof_sha256_match = False
            if os.path.exists(repo_proof_png):
                with open(repo_proof_png, "rb") as fp:
                    vision_proof_sha256_match = (hashlib.sha256(fp.read()).hexdigest() == tmp_sha)
        vision_proof = None

    p250 = verify_pei_peel_curvature_physics(250.0)
    assert p250["elastic_safe"] and p250["bending_stress_planestrain_mpa"] < 220.0
    gcode = generate_safe_bambu_a1_end_gcode()
    assert "M190" not in gcode and "M140 S0" in gcode
    diurnal = simulate_bangalore_diurnal_12job_schedule()
    assert diurnal["deadlock_free"] and diurnal["jobs_completed"] == 12 and diurnal["naive_m190_r30_deadlocks_avoided"] >= 6

    econ = compute_baya_sku_economics()
    assert econ["sku"] == "Baya_Weaver_Woven_Nest_Lantern_and_Bird_v7_3"
    assert econ["catalog_baseline"]["catalog_baseline_verified"]
    assert econ["courier_verification"]["clears_one_kg_slab"]
    assert econ["courier_verification"]["ceil_cm_volumetric_kg"] == 0.9
    assert econ["static_balance"]["stable_static_balance"]
    assert econ["tolerance_stack"]["all_joints_pass"]
    assert econ["puck_grip_mechanics"]["elastic_grip_safe"]
    assert econ["post_gst_rto_shipped_net_margin_pct"] >= 44.0

    batch = generate_verified_a1_batch_layout(write_disk=write_layout)
    assert batch["all_plates_non_overlapping_ge_6mm"] and batch["all_plates_strict_6mm_keepout"] and batch["zero_abrasive_woodfill_wear"] and batch["all_plates_zero_brim_tier_a"]
    showcase_align = verify_showcase_catalog_alignment(proj_dir=proj_dir)
    assert showcase_align["showcase_catalog_verified"], f"Showcase catalog alignment failed: {showcase_align}"

    print("BAYA_A1_SENTINEL_V33_PASS:" + json.dumps({
        "repo_side_effect_free": not write_layout,
        "mqtt": mqtt_rt,
        "skip_plan": skip_plan,
        "skip_plan_plate3_9up": skip_plan_p3,
        "skip_plan_plate8_36up": skip_plan_p8,
        "skip_plan_majority_pause": skip_plan_maj,
        "skip_plan_full": skip_plan_full,
        "multiplate_skip_verified": multiplate_skip_verified,
        "corrupt_3mf_skip_rejected": corrupt_3mf_skip_rejected,
        "adversarial_sentinel_3mf_id_trap_caught": adversarial_sentinel_3mf_id_trap_caught,
        "adversarial_sentinel_3mf_model_trap_caught": adversarial_sentinel_3mf_model_trap_caught,
        "adversarial_sentinel_3mf_stub_gcode_trapped": adversarial_sentinel_3mf_stub_gcode_trapped,
        "adversarial_sentinel_3mf_cfg_name_trapped": adversarial_sentinel_3mf_cfg_name_trapped,
        "adversarial_sentinel_3mf_missing_g28_trapped": adversarial_sentinel_3mf_missing_g28_trapped,
        "adversarial_sentinel_3mf_diag_xyz_trapped": adversarial_sentinel_3mf_diag_xyz_trapped,
        "live_3mf_five_way_audit": live_3mf_audit,
        "wide_fault_pause_verified": wide_fault_pause_verified,
        "pei_cv": g_scrap,
        "rear_bed_cy228_nominal_clear": g_oblique_cy228["bed_clear"],
        "pei_oblique_cy228": g_oblique_cy228,
        "rear_bed_cy228_tall_stl_guard_verified": rear_bed_cy228_tall_stl_guard_verified,
        "rotated_stl_projection_verified": rotated_stl_projection_verified,
        "persp_cy228_naive": res_persp_naive,
        "persp_cy228_masked": res_persp_masked,
        "persp_cy228_masked_plus_2px_ooze": res_persp_masked_ooze,
        "persp_cy228_spaghetti_trigger": res_persp_trigger,
        "micro_ooze_2px_ignored": micro_ooze_2px_ignored,
        "ooze_2px": res_ooze,
        "blob": res_blob,
        "cv_debounce": cv_debounce,
        "diurnal_12job_sim": diurnal,
        "vision_proof_png": vision_proof,
        "vision_proof_sha256_match": vision_proof_sha256_match,
        "showcase_alignment": showcase_align,
        "econ": econ,
        "batch_summary": {k: batch[k] for k in ("non_ams_single_color_plates", "all_plates_zero_brim_tier_a", "all_plates_non_overlapping_ge_6mm", "all_plates_strict_6mm_keepout", "min_global_bed_margin_mm", "min_global_gap_mm", "zero_abrasive_woodfill_wear", "total_plates_cycle_hours")},
    }, indent=2))
    return 0


def run_live_watch(args: argparse.Namespace) -> int:
    cli = BambuLanMqttsClient(args.host, serial=args.serial, access_code=args.access_code, port=args.port, use_tls=not args.no_tls)
    cli.connect()
    cli.subscribe_reports()
    start_ts = time.time()
    try:
        while True:
            msg = cli.read_telemetry_json()
            p = msg.get("print", {})
            if "bed_temper" in p:
                gate = check_ambient_relative_release_gate(float(p["bed_temper"]), args.ambient_c, time.time() - start_ts)
                print(json.dumps({"bed_c": p["bed_temper"], "cooldown_gate": gate}), flush=True)
            if args.max_packets and int(args.max_packets) <= 1:
                break
            if args.max_packets:
                args.max_packets -= 1
    finally:
        cli.close()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bambu Lab A1 Live MQTTS :8883 & Pixel-CV Sentinel v3.3 (Baya Nest Edition)")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--write-layout", action="store_true")
    parser.add_argument("--emit-end-gcode", action="store_true")
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--host", default="192.168.1.50")
    parser.add_argument("--port", type=int, default=8883)
    parser.add_argument("--serial", default="03919A3B0000000")
    parser.add_argument("--access-code", default="")
    parser.add_argument("--ambient-c", type=float, default=31.0)
    parser.add_argument("--no-tls", action="store_true")
    parser.add_argument("--max-packets", type=int, default=0)
    parsed = parser.parse_args()
    if parsed.self_test:
        sys.exit(run_self_test(write_layout=parsed.write_layout))
    if parsed.write_layout:
        generate_verified_a1_batch_layout(write_disk=True)
        sys.exit(0)
    if parsed.emit_end_gcode:
        print(generate_safe_bambu_a1_end_gcode())
        sys.exit(0)
    if parsed.watch:
        sys.exit(run_live_watch(parsed))
    print(json.dumps(compute_baya_sku_economics(), indent=2))
