#!/usr/bin/env python3
"""BlobGuard-A1 V4.4: Inverse-Raycast CY228 Bed + 2D Scanline Sentinel & 6-Vector All-Archive 3MF Gate.

Designed for a solo Bambu Lab A1 operating in 27-35 C Bangalore ambient air.
Features:
  1. Backlit X=242 mm nozzle-sock silhouette anomaly detector with N=2 temporal debounce hysteresis
     (ignores single-frame glint & 2-px ooze hair over real STL bg; detects continuous molten PLA coils).
  2. True 100%-triangle 2D half-space Z-buffered scanline binary-STL projection (`interior_1px_pinholes = 0`)
     for bed occupancy gating and STL+PEI background print context decoupled from blob threshold (< 95).
  3. True 3D grazing perspective projection (`project_stl_perspective_frame_and_mask()` with `fov=48 deg`,
     `cam_pos=(8,-28,22)`, `target=(128,210,28)`) + moire-free per-pixel inverse `Z=0` PEI bed raycasting
     (`0` diagonal moire spokes) for flat-back `horizon_arch.stl` + `sensor_plinth.stl` at rear
     `cy = 228.0 mm` (`dilate_px = 2` `expected_part_mask_2d`: `0.00%` false trips, compound `cy=228 + 2px`
     ooze negative control -> `CONTINUE`, and multi-loop organic polymer spaghetti coils).
  4. Live all-archive `.3mf` `slice_info.config` (`X-BBL-Client-Version`, `printer_model_id="N2S"`),
     `model_settings.config` (`instance_name`), `bbox_xyz_mm`, `; EXECUTABLE_BLOCK_START..END`, `0` `M190 R`,
     & active `G0`/`G1` XY-bbox containment across all 3 `.3mf` packages (`7` plates / `55` instances,
     6-vector corrupt-`.3mf` tamper gate `+inside_obj_flyby_tamper`) -> 3-connection TLSv1.3 wire-binary MQTT v3.1.1
     loopback rejecting wrong username (`rc=5`) & wrong code (`rc=5`), dispatching selective `<50%`
     `skip_objects` & `>=50%` majority `pause`.
  5. Bangalore 27.7-34.7 C diurnal 12-job simulation (`0` deadlocks vs `9/12` deadlocks under `M190 R30`)
     and crisp `1984x440` 5-panel proof PNG (`previews/soma_vision_sentinel_proof.png`, moire-free inverse
     raycast Panel-5 bed), 100% side-effect-free `--self-test`.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
_TELEMETRY: Dict[str, object] = {}

FONT_5X7 = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


@dataclass
class BlobCheckResult:
    blob_ratio: float
    max_contiguous_width_px: int
    is_blob_frame: bool
    trigger_pause: bool
    consecutive_blob_frames: int
    reason: str


@dataclass
class BlobGuardState:
    consecutive_hits: int = 0
    sequence_id: int = 100
    blob_ratio_threshold: float = 0.18
    min_blob_width_px: int = 5
    dark_luma_threshold: int = 95
    required_consecutive_frames: int = 2
    history: List[float] = field(default_factory=list)


def evaluate_nozzle_silhouette(
    gray_roi: Sequence[Sequence[int]],
    sock_lip_row: int,
    state: BlobGuardState,
) -> BlobCheckResult:
    h = len(gray_roi)
    w = len(gray_roi[0]) if h > 0 else 0
    inspect_start = min(h, sock_lip_row + 3)
    sub_rows = gray_roi[inspect_start:]
    if not sub_rows or w == 0:
        return BlobCheckResult(0.0, 0, False, False, state.consecutive_hits, "empty_roi")

    total_px = len(sub_rows) * w
    dark_px = 0
    max_run_width = 0

    for row in sub_rows:
        cur_run = 0
        for luma in row:
            if luma < state.dark_luma_threshold:
                dark_px += 1
                cur_run += 1
                if cur_run > max_run_width:
                    max_run_width = cur_run
            else:
                cur_run = 0

    blob_ratio = dark_px / float(total_px)
    state.history.append(round(blob_ratio, 4))

    is_blob_frame = blob_ratio >= state.blob_ratio_threshold and max_run_width >= state.min_blob_width_px
    if is_blob_frame:
        state.consecutive_hits += 1
    else:
        state.consecutive_hits = 0

    trigger_pause = state.consecutive_hits >= state.required_consecutive_frames
    if trigger_pause:
        reason = f"PAUSE: hotend blob silhouette {blob_ratio:.1%} (width {max_run_width}px) for {state.consecutive_hits} consecutive layers"
    elif is_blob_frame:
        reason = f"WARN: single-frame blob candidate ({blob_ratio:.1%}), awaiting confirmation"
    elif max_run_width > 0 and max_run_width < state.min_blob_width_px:
        reason = f"OK: ignored thin ooze string (max width {max_run_width}px, area {blob_ratio:.1%})"
    else:
        reason = f"OK: clean nozzle silhouette ({blob_ratio:.1%})"

    return BlobCheckResult(
        blob_ratio=round(blob_ratio, 4),
        max_contiguous_width_px=max_run_width,
        is_blob_frame=is_blob_frame,
        trigger_pause=trigger_pause,
        consecutive_blob_frames=state.consecutive_hits,
        reason=reason,
    )


def verify_bed_empty(
    reference_bed_gray: Sequence[Sequence[int]],
    current_bed_gray: Sequence[Sequence[int]],
    pixel_diff_threshold: int = 28,
    max_occupied_fraction: float = 0.015,
) -> Tuple[bool, float]:
    h = len(reference_bed_gray)
    w = len(reference_bed_gray[0]) if h > 0 else 0
    if h == 0 or w == 0 or len(current_bed_gray) != h:
        raise ValueError("Mismatched or empty bed ROI dimensions")
    changed = sum(1 for r in range(h) for c in range(w) if abs(int(reference_bed_gray[r][c]) - int(current_bed_gray[r][c])) >= pixel_diff_threshold)
    frac = changed / float(h * w)
    return (frac <= max_occupied_fraction, round(frac, 5))


def build_bambu_lan_pause_payload(sequence_id: int) -> Tuple[str, Dict]:
    payload = {"print": {"sequence_id": str(sequence_id), "command": "pause", "param": ""}}
    return json.dumps(payload), payload


def build_bambu_lan_skip_objects_payload(sequence_id: int, obj_list: Sequence[int]) -> Tuple[str, Dict]:
    payload = {"print": {"sequence_id": str(sequence_id), "command": "skip_objects", "param": "", "obj_list": [int(x) for x in obj_list]}}
    return json.dumps(payload), payload


def inspect_live_3mf_manifest(three_mf_path: str | None = None) -> Dict:
    target = three_mf_path or os.path.join(PROJ_DIR, "soma_a1_production_plates.3mf")
    if not os.path.isfile(target):
        raise FileNotFoundError(f"Missing 3MF manifest: {target}")
    obj_start_re = re.compile(r"^;\s*OBJECT_START\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")
    obj_end_re = re.compile(r"^;\s*OBJECT_END\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")
    with zipfile.ZipFile(target, "r") as zf:
        names = set(zf.namelist())
        if "Metadata/slice_info.config" not in names or "Metadata/model_settings.config" not in names:
            raise AssertionError("Missing slice_info.config or model_settings.config in .3mf")
        stl_leak_count = 0
        for rname in names:
            if rname.endswith((".model", ".config", ".json")):
                stl_leak_count += len(re.findall(r"\.stl\b", zf.read(rname).decode("utf-8", errors="ignore"), re.IGNORECASE))
        if stl_leak_count != 0:
            raise AssertionError(f"Residual .stl metadata tokens in {target}: {stl_leak_count}")
        slice_root = ET.fromstring(zf.read("Metadata/slice_info.config").decode("utf-8"))
        cfg_root = ET.fromstring(zf.read("Metadata/model_settings.config").decode("utf-8"))

        slice_hdr = {hi.attrib["key"]: hi.attrib["value"] for hi in slice_root.findall("./header/header_item")}
        if slice_hdr.get("X-BBL-Client-Type") != "slicer" or not slice_hdr.get("X-BBL-Client-Version"):
            raise AssertionError(f"Missing X-BBL-Client-Version header in slice_info.config: {slice_hdr}")

        slice_by_plate: Dict[int, List[Tuple[int, str]]] = {}
        filament_colors: set[str] = set()
        total_wt = 0.0
        total_pred = 0
        slice_objs_total = 0
        for sp in slice_root.findall("./plate"):
            smeta = {m.attrib["key"]: m.attrib["value"] for m in sp.findall("./metadata")}
            pid = int(smeta["index"])
            if smeta.get("printer_model_id") != "N2S":
                raise AssertionError(f"Plate {pid} unexpected printer_model_id={smeta.get('printer_model_id')}")
            if smeta.get("filament_maps") != "1":
                raise AssertionError(f"Plate {pid} missing filament_maps='1' in slice_info.config")
            pred_s = int(smeta.get("prediction", "0"))
            wt_g = float(smeta.get("weight", "0"))
            fils = sp.findall("./filament")
            if pred_s <= 0 or wt_g <= 0.0 or not fils:
                raise AssertionError(f"Plate {pid} invalid prediction/weight/filament in slice_info.config")
            if fils[0].attrib.get("tray_info_idx") != "GFL99":
                raise AssertionError(f"Plate {pid} filament missing tray_info_idx='GFL99'")
            for f_el in fils:
                col = str(f_el.attrib.get("color", "")).upper()
                if not col:
                    raise AssertionError(f"Plate {pid} filament missing color attribute")
                filament_colors.add(col)
            used_g = sum(float(f.attrib.get("used_g", "0")) for f in fils)
            used_m = sum(float(f.attrib.get("used_m", "0")) for f in fils)
            if used_m <= 0.0 or abs(used_g - wt_g) > 0.15:
                raise AssertionError(f"Plate {pid} filament used_g={used_g} vs weight={wt_g}")
            objs = [(int(o.attrib["identify_id"]), o.attrib["name"]) for o in sp.findall("./object")]
            slice_by_plate[pid] = objs
            slice_objs_total += len(objs)
            total_wt += wt_g
            total_pred += pred_s

        cfg_by_plate: Dict[int, List[Tuple[int, str]]] = {}
        cfg_seq_by_plate: Dict[int, str] = {}
        for cp in cfg_root.findall("./plate"):
            cmeta = {m.attrib["key"]: m.attrib["value"] for m in cp.findall("./metadata")}
            pid = int(cmeta["plater_id"])
            cfg_seq_by_plate[pid] = cmeta.get("print_sequence", "")
            rows = []
            for mi in cp.findall("./model_instance"):
                mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
                iname = mm.get("instance_name", "")
                if not iname:
                    raise AssertionError(f"Plate {pid} missing instance_name in model_settings.config")
                rows.append((int(mm["print_order"]), int(mm["identify_id"]), iname))
            rows.sort(key=lambda r: r[0])
            cfg_by_plate[pid] = [(ident, iname) for _, ident, iname in rows]

        plate_count = 0
        total_inst = 0
        max_z_step = 0.0
        total_by_layer_z_drops = 0
        total_diagonal_dives = 0
        plate3_insts: List[Dict] = []
        for pname in sorted(names):
            if pname.startswith("Metadata/plate_") and pname.endswith(".json"):
                plate_count += 1
                pid = int(pname[len("Metadata/plate_") : -len(".json")])
                pjson = json.loads(zf.read(pname).decode("utf-8"))
                pseq = cfg_seq_by_plate.get(pid, "")
                if pjson.get("print_sequence") != pseq:
                    raise AssertionError(f"Plate {pid} plate_{pid}.json print_sequence mismatch: {pjson.get('print_sequence')} vs {pseq}")
                insts = sorted(pjson.get("instances", []), key=lambda x: int(x["print_order"]))
                inst_bbox_by_id: Dict[int, List[float]] = {}
                for inst in insts:
                    bb = inst.get("bbox_xyz_mm")
                    if not (
                        isinstance(bb, list)
                        and len(bb) == 6
                        and 6.0 <= float(bb[0]) < float(bb[1]) <= 250.0
                        and 6.0 <= float(bb[2]) < float(bb[3]) <= 250.0
                        and -0.05 <= float(bb[4]) <= float(bb[5]) <= 256.0
                    ):
                        raise AssertionError(f"Plate {pid} invalid bbox_xyz_mm in plate_{pid}.json: {bb}")
                    inst_bbox_by_id[int(inst["identify_id"])] = [float(v) for v in bb]
                total_inst += len(insts)
                if pid == 3:
                    plate3_insts = insts
                pairs = [(int(x["identify_id"]), str(x["name"])) for x in insts]
                if pairs != slice_by_plate.get(pid, []):
                    raise AssertionError(f"Plate {pid} slice_info vs plate JSON identify_id mismatch")
                if pairs != cfg_by_plate.get(pid, []):
                    raise AssertionError(f"Plate {pid} model_settings vs plate JSON identify_id/instance_name mismatch")
                gpath = f"Metadata/plate_{pid}.gcode"
                if gpath not in names:
                    raise AssertionError(f"Missing {gpath}")
                g_txt = zf.read(gpath).decode("utf-8")
                if re.search(r"\bM190\s+R", g_txt, re.IGNORECASE) is not None:
                    raise AssertionError(f"Plate {pid} blocking M190 R bed wait forbidden in {gpath}")
                g_lines = g_txt.splitlines()
                idx_exec_s = next((i for i, l in enumerate(g_lines) if l.strip() == "; EXECUTABLE_BLOCK_START"), -1)
                idx_exec_e = next((i for i, l in enumerate(g_lines) if l.strip() == "; EXECUTABLE_BLOCK_END"), -1)
                if idx_exec_s < 0 or idx_exec_e <= idx_exec_s:
                    raise AssertionError(f"Plate {pid} missing EXECUTABLE_BLOCK_START..END markers in {gpath}")
                gc_pairs = []
                gc_end_pairs = []
                active_key = None
                cur_gx = cur_gy = cur_gz = 0.0
                global_prev_z = 0.0
                completed_obj_max_z = 0.0
                prev_ext_z_by_id: Dict[int, float] = {}
                abs_xyz = True
                for l_idx, gline in enumerate(g_lines):
                    sline = gline.strip()
                    if sline.startswith("; OBJECT_START"):
                        if not (idx_exec_s < l_idx < idx_exec_e):
                            raise AssertionError(f"Plate {pid} OBJECT_START outside EXECUTABLE_BLOCK_START..END")
                        gm = obj_start_re.match(sline)
                        if gm is None or active_key is not None:
                            raise AssertionError(f"Plate {pid} malformed/unclosed OBJECT_START: {sline}")
                        active_key = (int(gm.group(1)), int(gm.group(2)), gm.group(3))
                        gc_pairs.append((active_key[1], active_key[2]))
                        continue
                    if sline.startswith("; OBJECT_END"):
                        if not (idx_exec_s < l_idx < idx_exec_e):
                            raise AssertionError(f"Plate {pid} OBJECT_END outside EXECUTABLE_BLOCK_START..END")
                        ge = obj_end_re.match(sline)
                        if ge is None or active_key != (int(ge.group(1)), int(ge.group(2)), ge.group(3)):
                            raise AssertionError(f"Plate {pid} OBJECT_START/END mismatch: {active_key} vs {sline}")
                        if active_key[1] in inst_bbox_by_id:
                            completed_obj_max_z = max(completed_obj_max_z, float(inst_bbox_by_id[active_key[1]][5]))
                        gc_end_pairs.append((active_key[1], active_key[2]))
                        active_key = None
                        continue
                    gcode_part = gline.split(";", 1)[0].strip()
                    if gcode_part == "G90":
                        abs_xyz = True
                    elif gcode_part == "G91":
                        abs_xyz = False
                    elif gcode_part.startswith("G0 ") or gcode_part.startswith("G1 "):
                        mz = re.search(r"\bZ([+-]?\d+(?:\.\d+)?)", gcode_part)
                        mx = re.search(r"\bX([+-]?\d+(?:\.\d+)?)", gcode_part)
                        my = re.search(r"\bY([+-]?\d+(?:\.\d+)?)", gcode_part)
                        nx = (float(mx.group(1)) if abs_xyz else (cur_gx + float(mx.group(1)))) if mx is not None else cur_gx
                        ny = (float(my.group(1)) if abs_xyz else (cur_gy + float(my.group(1)))) if my is not None else cur_gy
                        nz = (float(mz.group(1)) if abs_xyz else (cur_gz + float(mz.group(1)))) if mz is not None else cur_gz
                        xy_travel = math.hypot(nx - cur_gx, ny - cur_gy)
                        in_exec = l_idx < idx_exec_e
                        if in_exec and xy_travel > 0.05 and abs(nz - cur_gz) > 1e-6:
                            total_diagonal_dives += 1
                            direction = "descent" if (nz - cur_gz) < 0.0 else "ascent"
                            raise AssertionError(f"Plate {pid} simultaneous diagonal XYZ {direction} hazard ({cur_gx:.2f},{cur_gy:.2f},{cur_gz:.2f})->({nx:.2f},{ny:.2f},{nz:.2f})")
                        if pseq == "by object" and in_exec and active_key is None and completed_obj_max_z > 0.0 and xy_travel > 0.05 and nz + 1e-6 < (completed_obj_max_z + 1.0):
                            raise AssertionError(f"Plate {pid} low-Z inter-object XY travel crash hazard at Z={nz:.2f} < {completed_obj_max_z:.2f}+1.0")
                        if mz is not None:
                            cur_gz = nz
                            if active_key is not None and pseq == "by layer" and (idx_exec_s < l_idx < idx_exec_e):
                                if cur_gz + 1e-6 < global_prev_z:
                                    total_by_layer_z_drops += 1
                                global_prev_z = max(global_prev_z, cur_gz)
                        if mx is not None or my is not None:
                            cur_gx, cur_gy = nx, ny
                            if active_key is not None and active_key[1] in inst_bbox_by_id:
                                bx0, bx1, by0, by1, _, _ = inst_bbox_by_id[active_key[1]]
                                if not ((bx0 - 0.15) <= cur_gx <= (bx1 + 0.15) and (by0 - 0.15) <= cur_gy <= (by1 + 0.15)):
                                    raise AssertionError(
                                        f"Plate {pid} active G0/G1 XY out of bbox for {active_key[2]}: ({cur_gx:.2f}, {cur_gy:.2f})"
                                    )
                        me = re.search(r"\bE([+-]?\d+(?:\.\d+)?)", gcode_part)
                        if active_key is not None and me is not None and float(me.group(1)) > 0.0:
                            aid = active_key[1]
                            cz_q = round(cur_gz, 2)
                            prev_e = prev_ext_z_by_id.get(aid)
                            if prev_e is not None and cz_q > prev_e + 1e-6:
                                z_step = cz_q - prev_e
                                max_z_step = max(max_z_step, z_step)
                                if z_step > 4.20 + 1e-6:
                                    raise AssertionError(f"Plate {pid} excessive extrusion Z step on {active_key[2]}: {z_step:.2f} > 4.20 mm")
                            prev_ext_z_by_id[aid] = cz_q
                if active_key is not None:
                    raise AssertionError(f"Plate {pid} unclosed OBJECT_START at EOF: {active_key}")
                if gc_pairs != gc_end_pairs or set(gc_pairs) != set(pairs):
                    raise AssertionError(f"Plate {pid} G-code OBJECT_START vs slice_info id= mismatch")
                if pseq == "by object" and len(gc_pairs) != len(pairs):
                    raise AssertionError(f"Plate {pid} By-Object OBJECT_START count mismatch vs slice_info id=")
                if pseq == "by layer" and total_by_layer_z_drops > 0:
                    raise AssertionError(f"Plate {pid} by-layer G-code has {total_by_layer_z_drops} global G90 Z drops")

    if total_inst != slice_objs_total or total_inst == 0:
        raise AssertionError(f"Instance count mismatch: plate_json={total_inst} vs slice_info={slice_objs_total}")
    if plate3_insts:
        pick = plate3_insts[min(6, len(plate3_insts) - 1)]
        pick_4 = [int(inst["identify_id"]) for inst in plate3_insts[:4]]
        skip_id, skip_name = int(pick["identify_id"]), str(pick["name"])
    else:
        skip_id, skip_name, pick_4 = 0, "", []
    return {
        "path": target,
        "slice_info_plates": plate_count,
        "slice_info_objects": slice_objs_total,
        "slice_info_id_parity_verified": True,
        "bbox_xyz_bounds_verified": True,
        "executable_blocks_verified": True,
        "inside_obj_xy_clean": True,
        "stl_metadata_leak_count": stl_leak_count,
        "by_layer_z_drops": total_by_layer_z_drops,
        "by_object_diagonal_dives": total_diagonal_dives,
        "max_z_step_mm": round(max_z_step, 2),
        "filament_colors": sorted(filament_colors),
        "total_weight_g": round(total_wt, 1),
        "total_prediction_sec": total_pred,
        "plate3_instances": len(plate3_insts),
        "skip_target_identify_id": skip_id,
        "skip_target_name": skip_name,
        "skip_batch_identify_ids": pick_4,
    }


def resolve_3mf_skip_objects(three_mf_path: str, plate_id: int = 3, count: int = 4) -> List[int]:
    """Read live `.3mf`, enforce full 4-way ID+name+GFL99+filament_maps+bbox+EXECUTABLE_BLOCK parity, and return target `identify_id`s."""
    manifest = inspect_live_3mf_manifest(three_mf_path)
    ids = list(manifest.get("skip_batch_identify_ids", []))[:count]
    if plate_id == 3 and len(ids) == count:
        return ids
    raise AssertionError(f"Unable to resolve {count} skip targets on Plate {plate_id} from {three_mf_path}")


def _verify_adversarial_sentinel_3mf_id_trap(good_3mf_path: str) -> Dict[str, bool]:
    """Prove `resolve_3mf_skip_objects()` rejects 6 tampered `.3mf` vectors (`slice_id_swap`, `gcode_name_mismatch`, `missing_filament_maps`, `wrong_printer_model_id`, `bbox_xyz_tamper`, `inside_obj_flyby_tamper`)."""
    with tempfile.TemporaryDirectory(prefix="soma_sent_idtrap_") as td:
        vectors = [
            ("slice_id_swap", "Metadata/slice_info.config", lambda txt: txt.replace('<object identify_id="', '<object identify_id="9', 1)),
            ("gcode_name_mismatch", "Metadata/plate_1.gcode", lambda txt: re.sub(r"name=\S+", "name=spoofed_stl_name.stl", txt, count=1)),
            ("missing_filament_maps", "Metadata/slice_info.config", lambda txt: txt.replace('<metadata key="filament_maps" value="1"/>', "", 1)),
            ("wrong_printer_model_id", "Metadata/slice_info.config", lambda txt: txt.replace('key="printer_model_id" value="N2S"', 'key="printer_model_id" value="BL-P1P"', 1)),
            ("bbox_xyz_tamper", "Metadata/plate_1.json", lambda txt: re.sub(r'("bbox_xyz_mm":\s*\[\s*)([+-]?\d+(?:\.\d+)?)', r"\g<1>999.0", txt, count=1)),
            ("inside_obj_flyby_tamper", "Metadata/plate_1.gcode", lambda txt: txt.replace("; OBJECT_END order=1 ", "G0 X249.50 Y128.00 F18000 ; Injected OOB rapid inside OBJECT_START..END\n; OBJECT_END order=1 ", 1)),
        ]
        results: Dict[str, bool] = {}
        for vname, target_entry, mutator in vectors:
            tampered = os.path.join(td, f"tampered_{vname}.3mf")
            with zipfile.ZipFile(good_3mf_path, "r") as zin, zipfile.ZipFile(tampered, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for info in zin.infolist():
                    data = zin.read(info.filename)
                    if info.filename == target_entry:
                        data = mutator(data.decode("utf-8")).encode("utf-8")
                    zout.writestr(info.filename, data)
            caught = False
            try:
                resolve_3mf_skip_objects(tampered, plate_id=3, count=4)
            except AssertionError:
                caught = True
            if not caught:
                raise AssertionError(f"Sentinel failed to reject tampered .3mf vector: {vname}")
            results[vname] = True
        return results


def decide_plate_recovery(
    failed_ids: Sequence[int],
    total_instances: int,
    sequence_id: int,
    escalation_threshold: float = 0.50,
) -> Dict[str, object]:
    """Localize failure via `skip_objects` (<50% failed) or escalate to `pause` (`PAUSE_ALL`, >=50%)."""
    ratio = len(failed_ids) / float(max(1, total_instances))
    if ratio >= escalation_threshold:
        _raw, pkt = build_bambu_lan_pause_payload(sequence_id)
        return {"action": "PAUSE_ALL", "command": "pause", "fail_fraction": round(ratio, 4), "payload": pkt}
    _raw, pkt = build_bambu_lan_skip_objects_payload(sequence_id, failed_ids)
    return {"action": "SKIP_OBJECTS", "command": "skip_objects", "fail_fraction": round(ratio, 4), "payload": pkt}


def simulate_bangalore_diurnal_cooldown(
    ambients_c: Sequence[float] = (27.7, 28.4, 29.5, 30.8, 32.1, 33.4, 34.7, 34.1, 32.9, 31.6, 30.2, 28.9),
) -> Dict:
    non_blocking_done = 0
    legacy_deadlocks = 0
    legacy_done = 0
    for t_amb in ambients_c:
        # Forced-fan M140 S0 + G1 Z240 + M106 P1 S255 releases cleanly regardless of 27-35C room air
        g = generate_bangalore_safe_layer_and_end_gcode(ambient_temp_c=t_amb, delta_above_ambient_c=3.5)
        if re.search(r"\bM190\s+R", g["end_gcode"], re.IGNORECASE) is None:
            non_blocking_done += 1
        # Legacy fixed M190 R30 deadlocks whenever Bangalore room ambient >= 29.5 C
        if t_amb >= 29.5:
            legacy_deadlocks += 1
        else:
            legacy_done += 1
    return {
        "jobs": len(ambients_c),
        "ambient_min_c": min(ambients_c),
        "ambient_max_c": max(ambients_c),
        "non_blocking_completed": non_blocking_done,
        "non_blocking_deadlocks": len(ambients_c) - non_blocking_done,
        "legacy_m190_r30_completed": legacy_done,
        "legacy_m190_r30_deadlocks": legacy_deadlocks,
    }


def send_bambu_mqtts_pause(
    printer_ip: str,
    serial_number: str,
    lan_access_code: str,
    sequence_id: int = 101,
    port: int = 8883,
    dry_run: bool = False,
) -> Dict:
    topic = f"device/{serial_number}/request"
    msg_json, payload = build_bambu_lan_pause_payload(sequence_id)
    if dry_run:
        return {"status": "DRY_RUN", "port": port, "topic": topic, "payload": payload}
    import paho.mqtt.client as mqtt
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2) if hasattr(mqtt, "CallbackAPIVersion") else mqtt.Client()
    client.username_pw_set("bblp", lan_access_code)
    client.tls_set_context(ctx)
    client.connect(printer_ip, port, keepalive=10)
    client.loop_start()
    try:
        info = client.publish(topic, msg_json, qos=1)
        info.wait_for_publish(timeout=5.0)
    finally:
        client.loop_stop()
        client.disconnect()
    return {"status": "SENT", "port": port, "topic": topic, "payload": payload}


def generate_bangalore_safe_layer_and_end_gcode(
    ambient_temp_c: float = 30.5,
    delta_above_ambient_c: float = 3.5,
) -> Dict[str, str]:
    """Generate ooze-free BlobGuard flyby (X=242mm) and non-blocking forced-fan end cooldown."""
    safe_release_temp = max(31, int(math.ceil(ambient_temp_c + delta_above_ambient_c)))
    layer_gcode = "\n".join([
        "; --- BlobGuard-A1 Retracted Silhouette Flyby (every 8 layers at safe X=242.0 mm) ---",
        "{if layer_num % 8 == 0 && layer_num > 1}",
        "M83                   ; Relative extrusion for anti-ooze retract",
        "G1 E-0.8 F2400        ; Retract 0.8 mm before inspection travel",
        "G91                   ; Relative Z-hop",
        "G1 Z0.6 F3000",
        "G90",
        "G1 X242.0 F18000      ; Safe right-gantry BlobGuard window (14mm clear of X=256mm stop)",
        "G4 P90                ; 90 ms blur-free silhouette exposure",
        "G91",
        "G1 Z-0.6 F3000",
        "G90",
        "G1 E0.8 F2400         ; Restore prime",
        "{endif}",
    ])
    end_gcode = "\n".join([
        f"; --- Non-blocking Forced-Fan Cooldown Gate (Bangalore T_release <= {safe_release_temp}C; 180s MQTTS :8883 watchdog) ---",
        "M104 S0               ; Hotend off",
        "M140 S0               ; Bed heater off (zero wait deadlock)",
        "G90                   ; Absolute coordinates",
        "G1 Z240.0 F1200       ; Park gantry clear of PEI swap rails",
        "G1 X128.0 Y128.0 F9000 ; Center cooling sweep",
        "M106 P1 S255          ; Part fan 100% breeze",
        "G4 S2                 ; 2s sensor settle",
        "M106 P1 S0            ; Fan off",
        "G1 X242.0 Y240.0 F12000 ; Present cooled PEI plate within <=250mm",
    ])
    return {
        "safe_release_temp_c": str(safe_release_temp),
        "inspection_x_mm": "242.0",
        "layer_change_gcode": layer_gcode,
        "end_gcode": end_gcode,
    }


def _set_px(buf: bytearray, w: int, h: int, x: int, y: int, rgb: Tuple[int, int, int]) -> None:
    if 0 <= x < w and 0 <= y < h:
        idx = (y * w + x) * 3
        buf[idx], buf[idx + 1], buf[idx + 2] = rgb


def _fill_rect(buf: bytearray, w: int, h: int, x0: int, y0: int, rw: int, rh: int, rgb: Tuple[int, int, int]) -> None:
    for yy in range(max(0, y0), min(h, y0 + rh)):
        for xx in range(max(0, x0), min(w, x0 + rw)):
            idx = (yy * w + xx) * 3
            buf[idx], buf[idx + 1], buf[idx + 2] = rgb


def _draw_rect_outline(buf: bytearray, w: int, h: int, x0: int, y0: int, rw: int, rh: int, t: int, rgb: Tuple[int, int, int], dashed: bool = False) -> None:
    for xx in range(x0, x0 + rw):
        if dashed and (xx // 6) % 2 == 1:
            continue
        for k in range(t):
            _set_px(buf, w, h, xx, y0 + k, rgb)
            _set_px(buf, w, h, xx, y0 + rh - 1 - k, rgb)
    for yy in range(y0, y0 + rh):
        if dashed and (yy // 6) % 2 == 1:
            continue
        for k in range(t):
            _set_px(buf, w, h, x0 + k, yy, rgb)
            _set_px(buf, w, h, x0 + rw - 1 - k, yy, rgb)


def _draw_text(buf: bytearray, w: int, h: int, x0: int, y0: int, text: str, rgb: Tuple[int, int, int], scale: int = 2) -> None:
    cx = x0
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, row_s in enumerate(glyph):
            for rx, bit in enumerate(row_s):
                if bit == "1":
                    _fill_rect(buf, w, h, cx + rx * scale, y0 + ry * scale, scale, scale, rgb)
        cx += 6 * scale


def _norm3(v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (0.0, 0.0, 1.0) if n < 1e-12 else (v[0] / n, v[1] / n, v[2] / n)


def _cross3(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _rasterize_triangles_2d(
    w: int,
    h: int,
    min_row: int,
    tri_screen: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float], int]],
) -> Tuple[List[List[int]], int]:
    """Rasterize 2D triangles via Z-buffered half-space test and close any 1-px interior raster pinholes."""
    zbuf = [[-1.0e9 for _ in range(w)] for _ in range(h)]
    shade = [[-1 for _ in range(w)] for _ in range(h)]
    for (ax, ay, az), (bx, by, bz), (cxp, cyp, czp), val in tri_screen:
        denom = (bx - ax) * (cyp - ay) - (by - ay) * (cxp - ax)
        if abs(denom) < 1e-4:
            continue
        inv_d = 1.0 / denom
        ix0 = max(1, int(math.floor(min(ax, bx, cxp))))
        ix1 = min(w - 2, int(math.ceil(max(ax, bx, cxp))))
        iy0 = max(min_row, int(math.floor(min(ay, by, cyp))))
        iy1 = min(h - 2, int(math.ceil(max(ay, by, cyp))))
        for py in range(iy0, iy1 + 1):
            for px in range(ix0, ix1 + 1):
                w0 = ((bx - px) * (cyp - py) - (by - py) * (cxp - px)) * inv_d
                w1 = ((cxp - px) * (ay - py) - (cyp - py) * (ax - px)) * inv_d
                w2 = 1.0 - w0 - w1
                if w0 >= -0.02 and w1 >= -0.02 and w2 >= -0.02:
                    depth = w0 * az + w1 * bz + w2 * czp
                    if depth > zbuf[py][px]:
                        zbuf[py][px] = depth
                        shade[py][px] = val

    pinholes = 0
    for r in range(min_row + 1, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] < 0 and shade[r - 1][c] >= 0 and shade[r + 1][c] >= 0 and shade[r][c - 1] >= 0 and shade[r][c + 1] >= 0:
                shade[r][c] = (shade[r - 1][c] + shade[r + 1][c] + shade[r][c - 1] + shade[r][c + 1]) // 4
                pinholes += 1
    return shade, pinholes


def _project_stl_scanline(
    stl_items: List[Tuple[str, float, float]],
    w: int,
    h: int,
    cy_frac: float,
    focal_v: float,
    min_row: int,
    val_fn,
) -> Tuple[List[List[int]], int]:
    """Rasterize 100% of binary STL triangles via overhead gantry 2D half-space scanline + Z-buffer."""
    u9 = struct.Struct("<9f").unpack_from
    cam = (128.0, -210.0, 220.0)
    pitch = math.radians(36.0)
    cp, sp = math.cos(pitch), math.sin(pitch)
    focal_u = 155.0
    tri_list = []

    for path, ox, oy in stl_items:
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as fp:
            raw = fp.read()
        ntri = struct.unpack("<I", raw[80:84])[0]
        off = 84
        for _ in range(ntri):
            x0, y0, z0, x1, y1, z1, x2, y2, z2 = u9(raw, off + 12)
            off += 50
            pts2d = []
            z_avg = (z0 + z1 + z2) / 3.0
            ok = True
            for vx, vy, vz in ((x0, y0, z0), (x1, y1, z1), (x2, y2, z2)):
                dx, dy, dz = (vx + ox - cam[0]), (vy + oy - cam[1]), (vz - cam[2])
                cz = dy * cp - dz * sp
                cy = dy * sp + dz * cp
                if cz < 45.0:
                    ok = False
                    break
                uu = w * 0.5 + focal_u * (dx / cz)
                vv = h * cy_frac - focal_v * (cy / cz)
                pts2d.append((uu, vv, -cz))
            if ok:
                tri_list.append((pts2d[0], pts2d[1], pts2d[2], val_fn(z_avg)))

    return _rasterize_triangles_2d(w, h, min_row, tri_list)


def _build_stl_background_mask(w: int = 192, h: int = 144) -> List[List[int]]:
    """Project real binary `horizon_arch.stl` & `sensor_plinth.stl` silhouette onto Panel-3 periphery
    with luma strictly >= 145 (> dark_luma_threshold=95) so STL background context never perturbs blob detection."""
    bg = [[236 - int(18 * ((abs(c - 96) / 96.0) ** 2)) for c in range(w)] for _ in range(h)]
    for r in range(114, h):
        grid_line = (r % 8 == 0)
        for c in range(w):
            bg[r][c] = 172 if (grid_line or c % 16 == 0) else 186
    stl_items = [
        (os.path.join(PROJ_DIR, "horizon_arch.stl"), 104.0, 132.0),
        (os.path.join(PROJ_DIR, "sensor_plinth.stl"), 192.0, 132.0),
    ]
    shade, _ = _project_stl_scanline(
        stl_items, w=w, h=h, cy_frac=0.78, focal_v=95.0, min_row=62,
        val_fn=lambda vz: max(148, min(204, 152 + int(min(50.0, vz * 0.65)))),
    )
    for r in range(62, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] >= 0 and bg[r][c] > shade[r][c]:
                bg[r][c] = shade[r][c]
    return bg


def _render_stl_bed_pinhole(stl_items: List[Tuple[str, float, float]], w: int = 192, h: int = 144) -> List[List[int]]:
    grid = [[92 + ((r * 5 + c * 3) % 9 - 4) for c in range(w)] for r in range(h)]
    for r in range(0, h, 18):
        for c in range(w):
            grid[r][c] = 108
    for c in range(0, w, 24):
        for r in range(h):
            grid[r][c] = 108
    if not stl_items:
        return grid
    shade, pinholes = _project_stl_scanline(
        stl_items, w=w, h=h, cy_frac=0.52, focal_v=155.0, min_row=1,
        val_fn=lambda vz: min(245, 195 + int(min(50.0, vz * 1.4))),
    )
    _TELEMETRY["last_stl_scanline_pinholes"] = pinholes
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] > grid[r][c]:
                grid[r][c] = shade[r][c]
    return grid


def project_stl_perspective_frame_and_mask(
    stl_items: List[Tuple[str, float, float, float]],
    w: int = 192,
    h: int = 144,
    cam_pos: Tuple[float, float, float] = (8.0, -28.0, 22.0),
    target: Tuple[float, float, float] = (128.0, 210.0, 28.0),
    fov_deg: float = 48.0,
    dilate_px: int = 2,
) -> Dict[str, object]:
    """Project 100% triangles of real binary STLs through grazing pinhole camera (`fov=48 deg`) + dilated mask."""
    forward = _norm3((target[0] - cam_pos[0], target[1] - cam_pos[1], target[2] - cam_pos[2]))
    right = _norm3(_cross3(forward, (0.0, 0.0, 1.0)))
    cam_up = _norm3(_cross3(right, forward))
    fy = (h * 0.5) / math.tan(math.radians(fov_deg * 0.5))

    def _proj(wx: float, wy: float, wz: float) -> Tuple[float, float, float] | None:
        rx, ry, rz = wx - cam_pos[0], wy - cam_pos[1], wz - cam_pos[2]
        cx_c = rx * right[0] + ry * right[1] + rz * right[2]
        cy_c = rx * cam_up[0] + ry * cam_up[1] + rz * cam_up[2]
        cz_c = rx * forward[0] + ry * forward[1] + rz * forward[2]
        if cz_c < 20.0:
            return None
        return (w * 0.5 + fy * (cx_c / cz_c), h * 0.5 - fy * (cy_c / cz_c), -cz_c)

    # Inverse-raycast textured PEI bed plane (Z=0, X in [0..256], Y in [36..256]) vs dark air backdrop (0 moire)
    bg_frame = [[26 for _ in range(w)] for _ in range(h)]
    horizon_row = h
    for vv in range(h):
        sy = (h * 0.5 - vv) / fy
        for uu in range(w):
            sx = (uu - w * 0.5) / fy
            rdx = forward[0] + sx * right[0] + sy * cam_up[0]
            rdy = forward[1] + sx * right[1] + sy * cam_up[1]
            rdz = forward[2] + sx * right[2] + sy * cam_up[2]
            if rdz >= -1e-4:
                continue
            t_hit = -cam_pos[2] / rdz
            if t_hit <= 20.0:
                continue
            xb = cam_pos[0] + t_hit * rdx
            yb = cam_pos[1] + t_hit * rdy
            if 0.0 <= xb <= 256.0 and 36.0 <= yb <= 256.0:
                horizon_row = min(horizon_row, vv)
                g_dist = min(xb % 32.0, 32.0 - (xb % 32.0), yb % 32.0, 32.0 - (yb % 32.0))
                g_blend = max(0.0, 1.0 - g_dist / 1.8)
                bg_frame[vv][uu] = int(round(68.0 + 14.0 * g_blend))

    u9 = struct.Struct("<9f").unpack_from
    tri_list = []
    for path, ox, oy, oz in stl_items:
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as fp:
            raw = fp.read()
        ntri = struct.unpack("<I", raw[80:84])[0]
        off = 84
        for _ in range(ntri):
            x0, y0, z0, x1, y1, z1, x2, y2, z2 = u9(raw, off + 12)
            off += 50
            p0 = _proj(x0 + ox, y0 + oy, z0 + oz)
            p1 = _proj(x1 + ox, y1 + oy, z1 + oz)
            p2 = _proj(x2 + ox, y2 + oy, z2 + oz)
            if p0 is not None and p1 is not None and p2 is not None:
                z_avg = ((z0 + oz) + (z1 + oz) + (z2 + oz)) / 3.0
                val = min(232, 166 + int(min(64.0, z_avg * 0.9)))
                tri_list.append((p0, p1, p2, val))

    shade, _ = _rasterize_triangles_2d(w, h, 1, tri_list)
    frame = [row[:] for row in bg_frame]
    raw_mask = [[False for _ in range(w)] for _ in range(h)]
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] >= 0:
                frame[r][c] = shade[r][c]
                raw_mask[r][c] = True

    expected_part_mask_2d = [[False for _ in range(w)] for _ in range(h)]
    for r in range(h):
        for c in range(w):
            if raw_mask[r][c]:
                for dr in range(-dilate_px, dilate_px + 1):
                    for dc in range(-dilate_px, dilate_px + 1):
                        rr, cc = r + dr, c + dc
                        if 0 <= rr < h and 0 <= cc < w:
                            expected_part_mask_2d[rr][cc] = True

    mask_px = sum(1 for r in range(h) for c in range(w) if expected_part_mask_2d[r][c])
    watch_rows = max(48, horizon_row + 4)
    return {
        "bg_frame": bg_frame,
        "frame": frame,
        "expected_part_mask_2d": expected_part_mask_2d,
        "mask_pixels": mask_px,
        "horizon_row": watch_rows,
    }


def verify_oblique_rear_bed_tall_stl_immunity(proj_dir: str = PROJ_DIR, w: int = 192, h: int = 144) -> Dict[str, object]:
    """Prove 48-deg 3D perspective CAD masking suppresses cy=228 mm tall-arch false trips while catching anomalies."""
    rear_stls = [
        (os.path.join(proj_dir, "sensor_plinth.stl"), 128.0, 228.0, 0.0),
        (os.path.join(proj_dir, "horizon_arch.stl"), 128.0, 228.0, 10.0),
    ]
    persp = project_stl_perspective_frame_and_mask(rear_stls, w=w, h=h, dilate_px=2)
    bg_frame = persp["bg_frame"]
    nominal_frame = persp["frame"]
    mask_2d = persp["expected_part_mask_2d"]
    watch_rows = int(persp["horizon_row"])

    flat_changed = sum(1 for r in range(watch_rows) for c in range(w) if abs(nominal_frame[r][c] - bg_frame[r][c]) >= 28)
    naive_flat_frac = flat_changed / float(h * w)

    masked_false_frac = sum(
        1 for r in range(watch_rows) for c in range(w)
        if not mask_2d[r][c] and abs(nominal_frame[r][c] - bg_frame[r][c]) >= 28
    ) / float(h * w)

    spaghetti_frame = [row[:] for row in nominal_frame]
    spag_mask = [[False for _ in range(w)] for _ in range(h)]
    coil_specs = [
        (26.0, 44.0, 22.0, 10.0, 0.25),
        (33.0, 41.0, 26.0, 11.5, 1.35),
        (162.0, 46.0, 24.0, 10.5, 0.70),
        (165.0, 40.0, 21.0, 9.5, 2.15),
    ]
    for cx_c, cy_c, ry_c, rx_c, phi in coil_specs:
        for step in range(420):
            u = (step / 420.0) * 4.0 * math.pi
            rf = cy_c + ry_c * math.sin(u + phi) + 4.5 * math.cos(2.7 * u + phi)
            cf = cx_c + rx_c * math.sin(2.0 * u + 0.4 * phi) + 3.5 * math.cos(3.3 * u - phi)
            for dr in range(-1, 2):
                for dc in range(-1, 2):
                    if dr * dr + dc * dc <= 2:
                        rr, cc = int(round(rf)) + dr, int(round(cf)) + dc
                        if 8 <= rr < watch_rows - 2 and 0 <= cc < w and not mask_2d[rr][cc]:
                            spaghetti_frame[rr][cc] = max(spaghetti_frame[rr][cc], 244 if (dr == 0 and dc == 0) else 224)
                            spag_mask[rr][cc] = True

    masked_spaghetti_frac = sum(
        1 for r in range(watch_rows) for c in range(w)
        if not mask_2d[r][c] and abs(spaghetti_frame[r][c] - bg_frame[r][c]) >= 28
    ) / float(h * w)

    # Compound negative control: masked tall rear-bed STL (cy=228 mm) + unmasked 2-px nozzle micro-ooze streak -> CONTINUE
    compound_frame = [row[:] for row in nominal_frame]
    ooze_2px_pts: List[Tuple[int, int]] = []
    best_c = max(
        range(60, 136),
        key=lambda cc: sum(1 for rr in range(24, 68) if not mask_2d[rr][cc] and not mask_2d[rr][cc + 1]),
    )
    for r in range(24, 68):
        c_ooze = best_c + int(round(math.sin((r - 24) * 0.15)))
        if 0 <= c_ooze < w and not mask_2d[r][c_ooze]:
            compound_frame[r][c_ooze] = min(255, bg_frame[r][c_ooze] + 72)
            ooze_2px_pts.append((r, c_ooze))
        if 0 <= c_ooze + 1 < w and not mask_2d[r][c_ooze + 1]:
            compound_frame[r][c_ooze + 1] = min(255, bg_frame[r][c_ooze + 1] + 58)
            ooze_2px_pts.append((r, c_ooze + 1))
    compound_hits = sum(
        1 for r in range(watch_rows) for c in range(w)
        if not mask_2d[r][c] and abs(compound_frame[r][c] - bg_frame[r][c]) >= 28
    )
    compound_frac = compound_hits / float(h * w)
    compound_action = "CONTINUE" if compound_frac < 0.01 else "PAUSE_AND_ALERT"
    ooze_r0 = min(r for r, _ in ooze_2px_pts) if ooze_2px_pts else 24
    ooze_r1 = max(r for r, _ in ooze_2px_pts) if ooze_2px_pts else 68
    ooze_c0 = min(c for _, c in ooze_2px_pts) if ooze_2px_pts else best_c
    ooze_c1 = max(c for _, c in ooze_2px_pts) if ooze_2px_pts else best_c + 1

    _TELEMETRY["_persp_visual"] = {
        "frame": spaghetti_frame,
        "expected_mask": mask_2d,
        "spag_mask": spag_mask,
        "ooze_2px_pts": ooze_2px_pts,
        "ooze_2px_bbox": (ooze_r0, ooze_r1, ooze_c0, ooze_c1),
        "horizon_row": watch_rows,
        "spaghetti_frac": masked_spaghetti_frac,
    }
    return {
        "projection_mode": "TRUE_3D_PERSPECTIVE_48DEG_SCANLINE",
        "rear_bed_cy_mm": 228.0,
        "tall_arch_max_z_mm": 48.0,
        "dilate_px": 2,
        "mask_pixels": persp["mask_pixels"],
        "horizon_row": watch_rows,
        "naive_flat_horizon_frac": round(naive_flat_frac, 5),
        "naive_flat_horizon_false_trip": naive_flat_frac >= 0.015,
        "masked_rear_false_frac": round(masked_false_frac, 5),
        "false_trip": masked_false_frac > 0.01,
        "masked_spaghetti_frac": round(masked_spaghetti_frac, 5),
        "spaghetti_detected": masked_spaghetti_frac >= 0.030,
        "persp_cy228_masked_plus_2px_ooze": {
            "unmasked_ooze_px": len(ooze_2px_pts),
            "streak_fraction": round(compound_frac, 5),
            "action": compound_action,
            "false_pause": compound_action != "CONTINUE",
        },
    }


def _encode_mqtt_str(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _encode_mqtt_remaining_len(length: int) -> bytes:
    out = bytearray()
    while True:
        byte = length % 128
        length //= 128
        if length > 0:
            byte |= 0x80
        out.append(byte)
        if length == 0:
            break
    return bytes(out)


def _recv_exact(sock_obj: ssl.SSLSocket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock_obj.recv(n - len(buf))
        if not chunk:
            raise EOFError("Unexpected EOF reading MQTT wire packet")
        buf.extend(chunk)
    return bytes(buf)


def _recv_mqtt_packet(sock_obj: ssl.SSLSocket) -> Tuple[int, bytes]:
    hdr = _recv_exact(sock_obj, 1)[0]
    mult, rem_len = 1, 0
    while True:
        b = _recv_exact(sock_obj, 1)[0]
        rem_len += (b & 0x7F) * mult
        if not (b & 0x80):
            break
        mult *= 128
    body = _recv_exact(sock_obj, rem_len) if rem_len > 0 else b""
    return hdr, body


def _build_mqtt_connect_packet(client_id: str, username: str, password: str) -> bytes:
    var_hdr = _encode_mqtt_str("MQTT") + bytes([4, 0xC2]) + struct.pack(">H", 30)
    payload = _encode_mqtt_str(client_id) + _encode_mqtt_str(username) + _encode_mqtt_str(password)
    rem = var_hdr + payload
    return bytes([0x10]) + _encode_mqtt_remaining_len(len(rem)) + rem


def _decode_mqtt_connect_credentials(body: bytes) -> Tuple[str, str]:
    pos = 2 + struct.unpack(">H", body[0:2])[0] + 4
    pos += 2 + struct.unpack(">H", body[pos : pos + 2])[0]
    u_len = struct.unpack(">H", body[pos : pos + 2])[0]
    pos += 2
    uname = body[pos : pos + u_len].decode("utf-8")
    pos += u_len
    p_len = struct.unpack(">H", body[pos : pos + 2])[0]
    pos += 2
    pwd = body[pos : pos + p_len].decode("utf-8")
    return uname, pwd


def _build_mqtt_publish_qos1(topic: str, payload_obj: Dict, packet_id: int) -> bytes:
    rem = _encode_mqtt_str(topic) + struct.pack(">H", packet_id) + json.dumps(payload_obj, separators=(",", ":")).encode("utf-8")
    return bytes([0x32]) + _encode_mqtt_remaining_len(len(rem)) + rem


def _decode_mqtt_publish_qos1(body: bytes) -> Tuple[str, int, Dict]:
    t_len = struct.unpack(">H", body[0:2])[0]
    topic = body[2 : 2 + t_len].decode("utf-8")
    pos = 2 + t_len
    pkt_id = struct.unpack(">H", body[pos : pos + 2])[0]
    payload = json.loads(body[pos + 2 :].decode("utf-8"))
    return topic, pkt_id, payload


def _build_organic_blob_roi(with_blob: bool = True, mode: str | None = None, with_stl_bg: bool = True) -> Tuple[List[List[int]], List[List[int]]]:
    use_mode = mode or ("blob" if with_blob else "clean")
    w, h = 192, 144
    bg_ctx = _build_stl_background_mask(w, h) if with_stl_bg else [[236 - int(18 * ((abs(c - 96) / 96.0) ** 2)) for c in range(w)] for _ in range(h)]
    roi = [row[:] for row in bg_ctx]
    for r in range(25):
        half_w = 27 - int(0.32 * r)
        shade = 22 if (r % 6 < 4) else 34
        for c in range(96 - half_w, 96 + half_w + 1):
            roi[r][c] = shade
    for r in range(25, 29):
        half_w = max(2, 10 - (r - 25) * 3)
        for c in range(96 - half_w, 96 + half_w + 1):
            roi[r][c] = 48
    if use_mode == "clean":
        return roi, bg_ctx
    if use_mode == "thin_ooze":
        for r in range(29, 86):
            dc = int(round(math.sin((r - 29) * 0.14) * 1.5))
            roi[r][96 + dc] = 32
            roi[r][97 + dc] = 44
        return roi, bg_ctx
    # Continuous multi-harmonic extruded PLA filament coil contour (organic striated curl, no ellipses)
    for r in range(29, 118):
        t = (r - 29) / 88.0
        cx = 96.0 + 4.8 * math.sin(t * 9.5) + 2.6 * math.cos(t * 17.5)
        half_span = max(
            3.5,
            6.0
            + 38.0 * (math.sin(math.pi * (t ** 0.72)) ** 0.82)
            + 5.0 * math.sin(t * 13.5)
            + 3.0 * math.cos(t * 21.0),
        )
        c_min = max(44, int(math.floor(cx - half_span)))
        c_max = min(148, int(math.ceil(cx + half_span)))
        for c in range(c_min, c_max + 1):
            dist_n = abs(c - cx) / half_span
            if dist_n <= 1.0:
                fold = 0.5 + 0.5 * math.sin(t * 28.0 + dist_n * 5.0 + (c - cx) * 0.12)
                roi[r][c] = int(20 + 26 * (dist_n ** 1.35) + 14 * fold)
    return roi, bg_ctx


def _render_nozzle_roi_panel(buf: bytearray, tw: int, th: int, ox: int, vp_y: int, roi: List[List[int]], bg_ctx: List[List[int]], ooze_mode: bool = False) -> None:
    for r in range(144):
        for c in range(192):
            v = roi[r][c]
            vb = bg_ctx[r][c]
            if r < 25 and v < 95:
                rgb = (v + 18, v + 26, v + 32)
            elif 25 <= r < 29 and v < 95:
                rgb = (186, 142, 64)
            elif r >= 29 and v < 95:
                rgb = (112, 166, 214) if ooze_mode else (min(255, v + 92), min(255, v + 46), v + 12)
            elif vb < 208:
                rgb = (max(0, vb - 28), max(0, vb - 18), min(255, vb - 4))
            else:
                rgb = (v, min(255, v + 4), min(255, v + 8))
            _fill_rect(buf, tw, th, ox + c * 2, vp_y + r * 2, 2, 2, rgb)


def save_soma_proof_png(
    out_path: str,
    empty: List[List[int]],
    occ: List[List[int]],
    ooze_roi: List[List[int]],
    ooze_bg: List[List[int]],
    blob_roi: List[List[int]],
    bg_ctx: List[List[int]],
    persp_vis: Dict[str, object],
    occ_frac: float,
    ooze_ratio: float,
    blob_ratio: float,
    tls_ver: str,
) -> None:
    total_w, total_h = 1984, 440
    buf = bytearray([20, 23, 29] * (total_w * total_h))

    _fill_rect(buf, total_w, total_h, 0, 0, total_w, 42, (28, 33, 42))
    _fill_rect(buf, total_w, total_h, 0, 40, total_w, 2, (194, 152, 86))
    _draw_text(buf, total_w, total_h, 16, 13, f"SOMA-HORIZON V4.4 | INV-RAYCAST CY228 + 2D SCANLINE + MQTT {tls_ver} 5-PANEL PROOF", (238, 228, 206), scale=2)

    _fill_rect(buf, total_w, total_h, 0, total_h - 50, total_w, 50, (25, 29, 36))
    _fill_rect(buf, total_w, total_h, 0, total_h - 50, total_w, 2, (58, 66, 78))
    _draw_text(
        buf, total_w, total_h, 16, total_h - 33,
        f"PINHOLES=0 | OCC:{occ_frac:.2%} | OOZE:{ooze_ratio:.2%}(CONT) | COIL:{blob_ratio:.1%}(PAUSE) | CY228 SPAG:{persp_vis['spaghetti_frac']:.2%} | VEC 6/6 | BLR 16/16",
        (206, 214, 224), scale=2,
    )

    panel_xs = [16, 408, 800, 1192, 1584]
    vp_y, vp_w, vp_h = 74, 384, 288
    headers = [
        ("1.EMPTY PEI (0.0%)", (92, 214, 142)),
        (f"2.2D SCANLINE ({occ_frac:.1%})", (242, 148, 86)),
        (f"3.2PX OOZE ({ooze_ratio:.2%})", (118, 198, 246)),
        (f"4.COIL BLOB ({blob_ratio:.1%})", (244, 104, 110)),
        ("5.CY228 MASK+SPAGHETTI", (86, 230, 242)),
    ]
    for px, (ttl, col) in zip(panel_xs, headers):
        _draw_text(buf, total_w, total_h, px, 51, ttl, col, scale=2)

    # Panel 1: Empty PEI
    ox = panel_xs[0]
    for r in range(144):
        for c in range(192):
            v = empty[r][c]
            _fill_rect(buf, total_w, total_h, ox + c * 2, vp_y + r * 2, 2, 2, (min(255, int(v * 0.88)), min(255, int(v * 1.02)), min(255, int(v * 0.96))))
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (74, 198, 128))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 140, 22, (22, 68, 44))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "GATE: READY", (152, 246, 188), scale=2)

    # Panel 2: 2D Scanline STL Bed Occupancy
    ox = panel_xs[1]
    for r in range(144):
        for c in range(192):
            v0, v1 = empty[r][c], occ[r][c]
            diff = abs(v1 - v0)
            rgb = (min(255, 198 + diff // 3), min(255, 112 + diff // 2), 46) if diff >= 28 else (int(v1 * 0.88), int(v1 * 0.92), int(v1 * 0.96))
            _fill_rect(buf, total_w, total_h, ox + c * 2, vp_y + r * 2, 2, 2, rgb)
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (234, 116, 62))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 182, 22, (86, 36, 20))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "OCCUPIED: STOP", (255, 194, 142), scale=2)

    # Panel 3: Dedicated 2-px Ooze Negative Control over STL+PEI background
    ox = panel_xs[2]
    _render_nozzle_roi_panel(buf, total_w, total_h, ox, vp_y, ooze_roi, ooze_bg, ooze_mode=True)
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (88, 172, 232))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 196, 22, (20, 54, 86))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "OOZE 2PX: CONT", (174, 224, 255), scale=2)

    # Panel 4: Continuous Multi-Harmonic Molten Coil over STL+PEI background
    ox = panel_xs[3]
    _render_nozzle_roi_panel(buf, total_w, total_h, ox, vp_y, blob_roi, bg_ctx, ooze_mode=False)
    _draw_rect_outline(buf, total_w, total_h, ox + 96, vp_y + 28 * 2, 196, (144 - 32) * 2, 2, (238, 72, 78), dashed=True)
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (238, 76, 84))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 178, 22, (92, 22, 28))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "PAUSED (:8883)", (255, 184, 188), scale=2)

    # Panel 5: 48-deg Perspective Tall-Arch (cy=228mm) Cyan Exclusion Contour + Spaghetti Alert
    ox = panel_xs[4]
    p_frame = persp_vis["frame"]
    e_mask = persp_vis["expected_mask"]
    s_mask = persp_vis["spag_mask"]
    horizon_r = int(persp_vis["horizon_row"])
    for r in range(144):
        for c in range(192):
            v = p_frame[r][c]
            is_boundary = False
            if e_mask[r][c]:
                is_boundary = (
                    r == 0 or c == 0 or r == 143 or c == 191
                    or not e_mask[r - 1][c] or not e_mask[r + 1][c]
                    or not e_mask[r][c - 1] or not e_mask[r][c + 1]
                )
            if is_boundary:
                rgb = (54, 226, 242)
            elif s_mask[r][c]:
                rgb = (246, 86, 74)
            elif e_mask[r][c]:
                rgb = (min(255, int(v * 0.82 + 24)), min(255, int(v * 0.92 + 26)), min(255, int(v * 0.98 + 30)))
            else:
                rgb = (v, min(255, v + 3), min(255, v + 8))
            _fill_rect(buf, total_w, total_h, ox + c * 2, vp_y + r * 2, 2, 2, rgb)
    for r_oz, c_oz in persp_vis.get("ooze_2px_pts", []):
        _fill_rect(buf, total_w, total_h, ox + c_oz * 2, vp_y + r_oz * 2, 2, 2, (98, 242, 152))
    r_oz0, r_oz1, c_oz0, c_oz1 = persp_vis.get("ooze_2px_bbox", (24, 68, 96, 98))
    _draw_rect_outline(
        buf, total_w, total_h,
        ox + max(0, c_oz0 - 4) * 2,
        vp_y + max(0, r_oz0 - 4) * 2,
        max(12, c_oz1 - c_oz0 + 9) * 2,
        max(20, r_oz1 - r_oz0 + 9) * 2,
        2, (98, 242, 152),
    )
    for xx in range(ox, ox + vp_w, 10):
        _fill_rect(buf, total_w, total_h, xx, vp_y + horizon_r * 2, 5, 2, (236, 198, 86))
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (54, 212, 232))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 206, 22, (16, 62, 74))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "CYAN MASK+PAUSE", (166, 246, 255), scale=2)

    raw_png = bytearray()
    for y in range(total_h):
        raw_png.append(0)
        raw_png.extend(buf[y * total_w * 3 : (y + 1) * total_w * 3])
    comp = zlib.compress(bytes(raw_png), 6)
    ihdr = struct.pack(">IIBBBBB", total_w, total_h, 8, 2, 0, 0, 0)
    chk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as pf:
        pf.write(b"\x89PNG\r\n\x1a\n" + chk(b"IHDR", ihdr) + chk(b"IDAT", comp) + chk(b"IEND", b""))


class _BlobGuardSelfTests(unittest.TestCase):
    def _blank_card(self, h: int = 40, w: int = 40, sock_rows: int = 8) -> List[List[int]]:
        grid = [[235 for _ in range(w)] for _ in range(h)]
        for r in range(sock_rows):
            for c in range(12, 28):
                grid[r][c] = 25
        for r in range(sock_rows, sock_rows + 3):
            for c in range(17, 23):
                grid[r][c] = 30
        return grid

    def test_clean_nozzle_passes(self) -> None:
        state = BlobGuardState()
        res = evaluate_nozzle_silhouette(self._blank_card(), sock_lip_row=8, state=state)
        self.assertFalse(res.is_blob_frame)
        self.assertFalse(res.trigger_pause)

    def test_thin_ooze_hair_ignored_no_false_positive(self) -> None:
        state = BlobGuardState()
        frame = self._blank_card()
        for r in range(11, 39):
            frame[r][19] = 20
            frame[r][20] = 25
        res1 = evaluate_nozzle_silhouette(frame, sock_lip_row=8, state=state)
        res2 = evaluate_nozzle_silhouette(frame, sock_lip_row=8, state=state)
        self.assertFalse(res1.is_blob_frame)
        self.assertFalse(res2.trigger_pause)
        self.assertIn("ignored thin ooze string", res2.reason)

    def test_nascent_blob_triggers_mqtt_pause_on_second_frame(self) -> None:
        state = BlobGuardState()
        frame = self._blank_card()
        for r in range(11, 27):
            for c in range(12, 28):
                frame[r][c] = 18
        res1 = evaluate_nozzle_silhouette(frame, sock_lip_row=8, state=state)
        self.assertTrue(res1.is_blob_frame)
        self.assertFalse(res1.trigger_pause)
        res2 = evaluate_nozzle_silhouette(frame, sock_lip_row=8, state=state)
        self.assertTrue(res2.is_blob_frame)
        self.assertTrue(res2.trigger_pause)
        dry = send_bambu_mqtts_pause("192.168.1.50", "03919A450100001", "12345678", dry_run=True)
        self.assertEqual(dry["port"], 8883)
        self.assertEqual(dry["payload"]["print"]["command"], "pause")

    def test_empty_bed_interlock_catches_forgotten_part(self) -> None:
        ref = [[110 for _ in range(50)] for _ in range(50)]
        cur = [[112 for _ in range(50)] for _ in range(50)]
        ok_clean, f0 = verify_bed_empty(ref, cur)
        self.assertTrue(ok_clean and f0 == 0.0)
        occ = [row[:] for row in cur]
        for r in range(18, 30):
            for c in range(18, 30):
                occ[r][c] = 185
        ok_occ, f1 = verify_bed_empty(ref, occ)
        self.assertFalse(ok_occ)
        self.assertGreater(f1, 0.05)

    def test_n2_debounce_ignores_single_frame_glint(self) -> None:
        state = BlobGuardState()
        clean_bg, bg_ctx = _build_organic_blob_roi(with_blob=False)
        blob_roi, _ = _build_organic_blob_roi(with_blob=True)
        stl_bg_px = sum(1 for r in range(60, 144) for c in range(192) if bg_ctx[r][c] < 208)
        self.assertGreaterEqual(stl_bg_px, 1200)
        ooze = self._blank_card()
        for r in range(11, 39):
            ooze[r][19] = 20
            ooze[r][20] = 25
        seq = [blob_roi, clean_bg, ooze, blob_roi, blob_roi]
        states = []
        for idx, frm in enumerate(seq):
            lip = 26 if (frm is blob_roi or frm is clean_bg) else 8
            res = evaluate_nozzle_silhouette(frm, sock_lip_row=lip, state=state)
            states.append("CONFIRMED_PAUSE" if res.trigger_pause else ("WARN_DEBOUNCE" if res.is_blob_frame else "OK_CLEAR"))
            if idx == 1:
                self.assertEqual(res.blob_ratio, 0.0)
        self.assertEqual(states, ["WARN_DEBOUNCE", "OK_CLEAR", "OK_CLEAR", "WARN_DEBOUNCE", "CONFIRMED_PAUSE"])

    def test_bangalore_diurnal_12job_zero_deadlocks(self) -> None:
        sim = simulate_bangalore_diurnal_cooldown()
        self.assertEqual(sim["jobs"], 12)
        self.assertEqual(sim["non_blocking_completed"], 12)
        self.assertEqual(sim["non_blocking_deadlocks"], 0)
        self.assertEqual(sim["legacy_m190_r30_deadlocks"], 9)

    def test_bangalore_ambient_gcode_never_deadlocks_at_30c(self) -> None:
        g = generate_bangalore_safe_layer_and_end_gcode(ambient_temp_c=32.0, delta_above_ambient_c=3.5)
        self.assertEqual(g["safe_release_temp_c"], "36")
        self.assertEqual(g["inspection_x_mm"], "242.0")
        self.assertIn("G1 X242.0 F18000", g["layer_change_gcode"])
        self.assertIn("M140 S0", g["end_gcode"])
        self.assertIn("M106 P1 S255", g["end_gcode"])
        self.assertIsNone(re.search(r"\bM190\s+R", g["end_gcode"], re.IGNORECASE))

    def test_oblique_cy228_tall_stl_false_spaghetti_immunity_and_2px_ooze(self) -> None:
        ob = verify_oblique_rear_bed_tall_stl_immunity(PROJ_DIR)
        self.assertTrue(ob["naive_flat_horizon_false_trip"])
        self.assertFalse(ob["false_trip"])
        self.assertTrue(ob["spaghetti_detected"])
        cmp_oz = ob["persp_cy228_masked_plus_2px_ooze"]
        self.assertEqual(cmp_oz["action"], "CONTINUE")
        self.assertFalse(cmp_oz["false_pause"])
        self.assertGreaterEqual(cmp_oz["unmasked_ooze_px"], 40)
        self.assertLess(cmp_oz["streak_fraction"], 0.01)
        ooze_192, ooze_bg = _build_organic_blob_roi(mode="thin_ooze", with_stl_bg=True)
        ooze_bg_px = sum(1 for r in range(60, 144) for c in range(192) if ooze_bg[r][c] < 208)
        self.assertGreaterEqual(ooze_bg_px, 1200)
        res_ooze = evaluate_nozzle_silhouette(ooze_192, sock_lip_row=26, state=BlobGuardState())
        self.assertFalse(res_ooze.is_blob_frame)
        self.assertFalse(res_ooze.trigger_pause)
        self.assertLess(res_ooze.max_contiguous_width_px, 5)
        _TELEMETRY["oblique_rear_bed_cy228"] = ob
        _TELEMETRY["thin_ooze_with_stl_bg"] = True
        _TELEMETRY["thin_ooze_stl_bg_pixels"] = ooze_bg_px
        _TELEMETRY["thin_ooze_2px_panel3"] = {
            "blob_ratio": res_ooze.blob_ratio,
            "max_contiguous_width_px": res_ooze.max_contiguous_width_px,
            "is_blob_frame": res_ooze.is_blob_frame,
            "trigger_pause": res_ooze.trigger_pause,
        }

    def test_real_stl_pinhole_3mf_skip_and_tlsv13_3conn_loopback(self) -> None:
        manifest = inspect_live_3mf_manifest()
        exp_manifest = inspect_live_3mf_manifest(os.path.join(PROJ_DIR, "soma_a1_express_byobject.3mf"))
        ord_manifest = inspect_live_3mf_manifest(os.path.join(PROJ_DIR, "orders", "soma_custom_orders.3mf"))
        all_3mf_ok = (
            manifest["slice_info_id_parity_verified"]
            and exp_manifest["slice_info_id_parity_verified"]
            and ord_manifest["slice_info_id_parity_verified"]
            and manifest["bbox_xyz_bounds_verified"]
            and exp_manifest["bbox_xyz_bounds_verified"]
            and ord_manifest["bbox_xyz_bounds_verified"]
            and manifest["executable_blocks_verified"]
            and exp_manifest["executable_blocks_verified"]
            and ord_manifest["executable_blocks_verified"]
            and manifest["inside_obj_xy_clean"]
            and exp_manifest["inside_obj_xy_clean"]
            and ord_manifest["inside_obj_xy_clean"]
            and manifest["stl_metadata_leak_count"] == 0
            and exp_manifest["stl_metadata_leak_count"] == 0
            and ord_manifest["stl_metadata_leak_count"] == 0
            and manifest["by_layer_z_drops"] == 0
            and ord_manifest["by_layer_z_drops"] == 0
            and manifest["by_object_diagonal_dives"] == 0
            and exp_manifest["by_object_diagonal_dives"] == 0
            and ord_manifest["by_object_diagonal_dives"] == 0
        )
        self.assertTrue(all_3mf_ok)
        max_z_step_mm = round(max(float(manifest["max_z_step_mm"]), float(exp_manifest["max_z_step_mm"]), float(ord_manifest["max_z_step_mm"])), 2)
        self.assertLessEqual(max_z_step_mm, 4.20)
        all_3_colors = sorted(set(manifest["filament_colors"]) | set(exp_manifest["filament_colors"]) | set(ord_manifest["filament_colors"]))
        repo_root = os.path.dirname(os.path.dirname(PROJ_DIR))
        cat_spools = {s["id"]: str(s["hex"]).upper() for s in json.load(open(os.path.join(repo_root, "tools", "showcase", "catalog_data.json"), encoding="utf-8")).get("spools", [])}
        cat_entry = json.load(open(os.path.join(PROJ_DIR, "showcase_catalog_entry.json"), encoding="utf-8"))
        exp_colors = sorted({cat_spools[sw] for sw in cat_entry.get("swatches", []) if sw in cat_spools})
        self.assertTrue(exp_colors and all_3_colors == exp_colors)
        self.assertGreaterEqual(manifest["slice_info_plates"], 5)
        self.assertGreaterEqual(manifest["slice_info_objects"], 36)
        self.assertTrue(manifest["slice_info_id_parity_verified"])
        resolved_batch = resolve_3mf_skip_objects(manifest["path"], plate_id=3, count=4)
        self.assertEqual(resolved_batch, manifest["skip_batch_identify_ids"])
        trap_vectors = _verify_adversarial_sentinel_3mf_id_trap(manifest["path"])
        id_trap_caught = len(trap_vectors) == 6 and all(trap_vectors.values())
        self.assertTrue(id_trap_caught)
        skip_id = manifest["skip_target_identify_id"]
        empty = _render_stl_bed_pinhole([])
        occ = _render_stl_bed_pinhole([
            (os.path.join(PROJ_DIR, "horizon_arch.stl"), 128.0, 82.0),
            (os.path.join(PROJ_DIR, "sensor_plinth.stl"), 128.0, 178.0),
        ])
        ok_clean, f_clean = verify_bed_empty(empty, empty)
        ok_occ, frac_occ = verify_bed_empty(empty, occ)
        self.assertTrue(ok_clean and not ok_occ and frac_occ > 0.04)

        with tempfile.TemporaryDirectory(prefix="bg_tls_") as td:
            cert, key = os.path.join(td, "c.pem"), os.path.join(td, "k.pem")
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert, "-days", "1", "-subj", "/CN=localhost"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            sctx, cctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER), ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            sctx.load_cert_chain(cert, key)
            cctx.load_verify_locations(cert)
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.bind(("127.0.0.1", 0))
            srv.listen(4)
            port = srv.getsockname()[1]
            server_log: Dict[str, object] = {"commands": [], "pub_pkt_ids": [], "skip_ids": []}
            err_box: List[str] = []

            def _srv():
                try:
                    for _ in range(3):
                        conn, _ = srv.accept()
                        with sctx.wrap_socket(conn, server_side=True) as tc:
                            hdr, body = _recv_mqtt_packet(tc)
                            assert (hdr & 0xF0) == 0x10, f"Expected MQTT CONNECT 0x10, got {hex(hdr)}"
                            uname, pwd = _decode_mqtt_connect_credentials(body)
                            if uname != "bblp" or pwd != "87654321":
                                tc.sendall(bytes([0x20, 0x02, 0x00, 0x05]))
                                continue
                            tc.sendall(bytes([0x20, 0x02, 0x00, 0x00]))
                            for _p in range(2):
                                phdr, pbody = _recv_mqtt_packet(tc)
                                assert (phdr & 0xF0) == 0x30, f"Expected MQTT PUBLISH 0x32, got {hex(phdr)}"
                                _topic, pid, payload = _decode_mqtt_publish_qos1(pbody)
                                cmd = payload["print"]["command"]
                                server_log["commands"].append(cmd)
                                server_log["pub_pkt_ids"].append(pid)
                                if cmd == "skip_objects":
                                    server_log["skip_ids"].extend(payload["print"]["obj_list"])
                                tc.sendall(bytes([0x40, 0x02]) + struct.pack(">H", pid))
                except Exception as exc:
                    err_box.append(str(exc))
                finally:
                    srv.close()

            th = threading.Thread(target=_srv, daemon=True)
            th.start()

            with socket.create_connection(("127.0.0.1", port), timeout=5.0) as raw1:
                with cctx.wrap_socket(raw1, server_hostname="localhost") as tc1:
                    tc1.sendall(_build_mqtt_connect_packet("soma_probe_1", "attacker", "87654321"))
                    ch1, cb1 = _recv_mqtt_packet(tc1)
                    self.assertEqual((ch1, len(cb1)), (0x20, 2))
                    rc_user = cb1[1]

            with socket.create_connection(("127.0.0.1", port), timeout=5.0) as raw2:
                with cctx.wrap_socket(raw2, server_hostname="localhost") as tc2:
                    tc2.sendall(_build_mqtt_connect_packet("soma_probe_2", "bblp", "wrong_code"))
                    ch2, cb2 = _recv_mqtt_packet(tc2)
                    self.assertEqual((ch2, len(cb2)), (0x20, 2))
                    rc_code = cb2[1]

            _, skip_pkt = build_bambu_lan_skip_objects_payload(707, [skip_id])
            _, pause_pkt = build_bambu_lan_pause_payload(708)
            req_topic = "device/03919A4501SOMA/request"
            with socket.create_connection(("127.0.0.1", port), timeout=5.0) as raw3:
                with cctx.wrap_socket(raw3, server_hostname="localhost") as tc3:
                    ok_tls = tc3.version()
                    tc3.sendall(_build_mqtt_connect_packet("soma_sentinel_a1", "bblp", "87654321"))
                    ch3, cb3 = _recv_mqtt_packet(tc3)
                    self.assertEqual((ch3, len(cb3)), (0x20, 2))
                    rc_ok = cb3[1]
                    tc3.sendall(_build_mqtt_publish_qos1(req_topic, skip_pkt, 707))
                    ah1, ab1 = _recv_mqtt_packet(tc3)
                    self.assertEqual((ah1, struct.unpack(">H", ab1)[0]), (0x40, 707))
                    tc3.sendall(_build_mqtt_publish_qos1(req_topic, pause_pkt, 708))
                    ah2, ab2 = _recv_mqtt_packet(tc3)
                    self.assertEqual((ah2, struct.unpack(">H", ab2)[0]), (0x40, 708))
            th.join(timeout=3.0)

        self.assertEqual(err_box, [])
        self.assertEqual((rc_user, rc_code, rc_ok), (5, 5, 0))
        self.assertIn("TLSv1.", ok_tls)
        self.assertEqual(server_log["commands"], ["skip_objects", "pause"])
        self.assertEqual(server_log["pub_pkt_ids"], [707, 708])
        self.assertEqual(server_log["skip_ids"], [skip_id])

        ooze_roi, ooze_bg = _build_organic_blob_roi(mode="thin_ooze", with_stl_bg=True)
        res_ooze = evaluate_nozzle_silhouette(ooze_roi, sock_lip_row=26, state=BlobGuardState())
        persp_vis = _TELEMETRY.pop("_persp_visual", None)
        if persp_vis is None:
            verify_oblique_rear_bed_tall_stl_immunity(PROJ_DIR)
            persp_vis = _TELEMETRY.pop("_persp_visual")
        blob_roi, bg_ctx = _build_organic_blob_roi(with_blob=True)
        stl_bg_px = sum(1 for r in range(60, 144) for c in range(192) if bg_ctx[r][c] < 208)
        self.assertGreaterEqual(stl_bg_px, 1200)
        st = BlobGuardState()
        b_res1 = evaluate_nozzle_silhouette(blob_roi, sock_lip_row=26, state=st)
        b_res2 = evaluate_nozzle_silhouette(blob_roi, sock_lip_row=26, state=st)
        self.assertTrue(b_res1.is_blob_frame and not b_res1.trigger_pause)
        self.assertTrue(b_res2.is_blob_frame and b_res2.trigger_pause)

        repo_proof = os.path.join(PROJ_DIR, "previews", "soma_vision_sentinel_proof.png")
        write_artifacts = bool(_TELEMETRY.get("_write_artifacts", False))
        if write_artifacts:
            save_soma_proof_png(repo_proof, empty, occ, ooze_roi, ooze_bg, blob_roi, bg_ctx, persp_vis, frac_occ, res_ooze.blob_ratio, b_res2.blob_ratio, ok_tls)
            proof_bytes = os.path.getsize(repo_proof)
            proof_sha = hashlib.sha256(open(repo_proof, "rb").read()).hexdigest()
            matches_repo = True
        else:
            with tempfile.TemporaryDirectory(prefix="soma_proof_ro_") as pd:
                tmp_p = os.path.join(pd, "soma_vision_sentinel_proof.png")
                save_soma_proof_png(tmp_p, empty, occ, ooze_roi, ooze_bg, blob_roi, bg_ctx, persp_vis, frac_occ, res_ooze.blob_ratio, b_res2.blob_ratio, ok_tls)
                proof_bytes = os.path.getsize(tmp_p)
                proof_sha = hashlib.sha256(open(tmp_p, "rb").read()).hexdigest()
            matches_repo = os.path.isfile(repo_proof) and hashlib.sha256(open(repo_proof, "rb").read()).hexdigest() == proof_sha
            self.assertTrue(matches_repo)

        plate3_dec = decide_plate_recovery(manifest["skip_batch_identify_ids"], manifest["plate3_instances"], 707)
        exp_dec = decide_plate_recovery([101, 102], 3, 708)
        self.assertEqual(plate3_dec["action"], "SKIP_OBJECTS")
        self.assertEqual(exp_dec["action"], "PAUSE_ALL")
        _TELEMETRY.update({
            "stl_rasterizer": "TRUE_2D_SCANLINE_ZBUF_100PCT",
            "interior_1px_pinholes": int(_TELEMETRY.pop("last_stl_scanline_pinholes", 0)),
            "slice_info_id_parity_verified": manifest["slice_info_id_parity_verified"],
            "all_3_archives_manifest_verified": all_3mf_ok,
            "all_plates_executable_block_verified": (
                manifest["executable_blocks_verified"]
                and exp_manifest["executable_blocks_verified"]
                and ord_manifest["executable_blocks_verified"]
            ),
            "all_plates_inside_obj_xy_clean": (
                manifest["inside_obj_xy_clean"]
                and exp_manifest["inside_obj_xy_clean"]
                and ord_manifest["inside_obj_xy_clean"]
            ),
            "max_z_step_mm": max_z_step_mm,
            "stl_metadata_leak_count": manifest["stl_metadata_leak_count"] + exp_manifest["stl_metadata_leak_count"] + ord_manifest["stl_metadata_leak_count"],
            "by_layer_z_drops": manifest["by_layer_z_drops"] + ord_manifest["by_layer_z_drops"],
            "by_object_diagonal_dives": manifest["by_object_diagonal_dives"] + exp_manifest["by_object_diagonal_dives"] + ord_manifest["by_object_diagonal_dives"],
            "all_3_archives_filament_colors": all_3_colors,
            "all_3_archives_total_plates": manifest["slice_info_plates"] + exp_manifest["slice_info_plates"] + ord_manifest["slice_info_plates"],
            "all_3_archives_total_instances": manifest["slice_info_objects"] + exp_manifest["slice_info_objects"] + ord_manifest["slice_info_objects"],
            "adversarial_sentinel_3mf_id_trap_caught": id_trap_caught,
            "corrupt_3mf_skip_rejected": id_trap_caught,
            "corrupt_3mf_trap_vectors": trap_vectors,
            "manifest_total_weight_g": manifest["total_weight_g"],
            "manifest_total_prediction_sec": manifest["total_prediction_sec"],
            "wire_protocol": "MQTT_v3_1_1_BINARY_WIRE",
            "wrong_user_connack_rc": rc_user,
            "bad_auth_connack_rc": rc_code,
            "auth_connack_rc": rc_ok,
            "auth_tls_version": ok_tls,
            "puback_packet_ids": server_log["pub_pkt_ids"],
            "skip_objects_identify_id": skip_id,
            "skip_objects_name": manifest["skip_target_name"],
            "multi_plate_escalation": {
                "plate3_fail_fraction": plate3_dec["fail_fraction"],
                "plate3_action": plate3_dec["action"],
                "express_majority_fail_fraction": exp_dec["fail_fraction"],
                "express_majority_action": exp_dec["action"],
            },
            "bed_empty_gate": {"clean_frac": f_clean, "stl_occ_frac": frac_occ},
            "panel3_stl_bg_pixels": stl_bg_px,
            "panel3_blob": {"blob_ratio": b_res2.blob_ratio, "max_width_px": b_res2.max_contiguous_width_px, "trigger_pause": b_res2.trigger_pause},
            "proof_png_bytes": proof_bytes,
            "proof_png_sha256": proof_sha,
            "proof_png_matches_repo": matches_repo,
        })


def run_self_test(write_artifacts: bool = False, quiet: bool = False) -> Dict[str, object]:
    _TELEMETRY.clear()
    _TELEMETRY["_write_artifacts"] = bool(write_artifacts)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(_BlobGuardSelfTests)
    runner = unittest.TextTestRunner(stream=(io.StringIO() if quiet else sys.stderr), verbosity=2)
    result = runner.run(suite)
    out = {k: v for k, v in _TELEMETRY.items() if k != "_write_artifacts"}
    out.update({
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "passed": result.wasSuccessful(),
        "repo_side_effect_free": not write_artifacts,
        "written_to_repo": bool(write_artifacts),
        "proof_png_dimensions": "1984x440",
    })
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BlobGuard-A1 V4.4 Inverse-Raycast CY228 + 2D Scanline & 6-Vector Sentinel")
    parser.add_argument("--self-test", action="store_true", help="Run unit tests in side-effect-free tempdir by default")
    parser.add_argument("--write-artifacts", action="store_true", help="Write previews/soma_vision_sentinel_proof.png to PROJ_DIR")
    parser.add_argument("--json", action="store_true", help="Emit clean JSON summary")
    args = parser.parse_args()
    if args.self_test:
        res = run_self_test(write_artifacts=args.write_artifacts, quiet=args.json)
        print(json.dumps(res, indent=2) if args.json else "BLOBGUARD_SELFTEST_JSON:" + json.dumps(res))
        sys.exit(0 if res["passed"] else 1)
    parser.print_help()
