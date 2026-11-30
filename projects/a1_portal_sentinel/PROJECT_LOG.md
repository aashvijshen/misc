# Project Log: A1 Portal Sweeper and Bed-Check Sentinel (`a1_portal_sentinel`)

- **Author:** Ideator-03, Orion campaign `c-6e9cbb` (MCTS node 55 under 57 / 78)
- **State:** speculative concept. Three watertight fixture meshes and unit-tested Python logic. Nothing here
  has been fitted to, or run on, a Bambu Lab A1.

## 1. The problem it aims at

1. Bed-clearing macros that wait for the bed to drop below a fixed ~31 °C never finish in a 30-35 °C room,
   because the bed cannot cool below ambient.
2. Pushing parts off with the toolhead side-loads the X carriage and its force sensor.
3. According to the campaign's research notes (I have not confirmed this on a printer), firmware 01.05 and
   later only accepts local MQTT control in LAN-Only plus Developer Mode (TLS port 8883, user `bblp`, LAN
   access code). The further worry, that a queued job could start on a bed that still holds parts, is my
   reasoning, not something I observed.

## 2. What exists

| Piece | What it is | What has been checked |
| :--- | :--- | :--- |
| `evaluate_ambient_delta_cooldown` | releases the bed when it is within 4 °C of the pre-print idle reading (floor 31 °C), or after 480 s | unit tests on synthetic temperatures |
| `verify_empty_bed_interlock`, `detect_parked_layer_spaghetti_or_blob` | compare a camera frame against a reference and refuse to continue on a difference | unit tests on synthetic number grids; never shown a photograph |
| `generate_zero_nozzle_load_portal_sweep_gcode` | G-code that parks the toolhead above the parts, then slides the bed under a bar an operator has seated by hand | unit tests on line order, the 86 mm footprint refusal, and that no Z move goes below part height + 15 mm |
| `send_live_bambu_mqtts_pause` | publishes a pause command; uses `paho-mqtt` if installed, else a small built-in MQTT 3.1.1 client | packet bytes compared with hand-written spec vectors; reports "sent" only after the broker accepts the connection; never connected to a printer |
| `z_frame_portal_blade.stl`, `a1_crossflow_fan_duct.stl`, `z_column_standoff_arm.stl` | sweep bar, 120 mm fan shroud, standoff arm | mesh audit only (table below) |

## 3. Measured (leased run `eval-5cc0f75a3ca6`)

| STL | Size (mm) | One watertight shell, 0 open edges, 0 zero-area faces | Overhang area above 45 deg (mm2) | Wall p05 (mm) | PLA est. (g) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| [`z_frame_portal_blade.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/a1_portal_sentinel/z_frame_portal_blade.stl) | 232.0 x 40.0 x 38.0 | yes | 0 | 8.53 | 71.7 |
| [`a1_crossflow_fan_duct.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/a1_portal_sentinel/a1_crossflow_fan_duct.stl) | 121.9 x 120.3 x 68.0 | yes | 0 | 2.83 | 60.4 |
| [`z_column_standoff_arm.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/a1_portal_sentinel/z_column_standoff_arm.stl) | 118.0 x 49.5 x 26.0 | yes | 0 | 10.47 | 37.8 |

[`test_a1_sentinel.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/a1_portal_sentinel/test_a1_sentinel.py): 8 tests pass.

The blade is also checked against two "keep-out" boxes for the parked toolhead and the purge wiper and
does not intersect them. I positioned those boxes by assumption, with no drawing or machine to refer to,
so that result says little.

## 4. What is not known, or was overstated in earlier versions of this log

- **Fit.** No dimension was measured on an A1. The 384-396 mm column spacing the arms aim for is a
  teammate's estimate; the widened and stepped ends of the arm were drawn from a critique note and never
  compared with the frame. Whether the bar can be mounted at all is open.
- **"Zero force on the hotend" and "verified kinematics".** These were conclusions from reasoning about a
  bed-slinger, cross-checked by a teammate reading the code. Nobody ran the sweep.
- **Unattended operation.** There is none. The bar has to be seated by hand after each print and removed
  before the next, because during printing the bed and parts pass through the plane where it sits.
- **Camera thresholds** (SSIM 0.94 and so on) are placeholders that have never met a real image.
- **An unsafe draft.** Between 09:47Z and 13:21Z on 2026-11-20 the sweep routine lowered the gantry to
  Z = 2 mm with parts on the bed, to "carry" the blade down. No carrier exists in the CAD and the gantry
  would have hit the parts. It is removed, and a regression test now fails on any such move.

## 5. If someone wants to take this further

Measure the A1 frame first, then decide whether a hand-seated bar is worth having at all compared with
simply swapping the PEI sheet, which takes about ten seconds.
