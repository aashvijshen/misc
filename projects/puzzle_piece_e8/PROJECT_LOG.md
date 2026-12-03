# Project: Replacement Puzzle Piece E8 (`puzzle_piece_e8`)

## 1. Goal & Requirements
- **Purpose**: 3D-printable replica of a 2.50 mm thick laser-cut cardboard/MDF puzzle piece (`E8`) whose top central locking tab (`5.00 × 2.50 mm`) broke off.
- **Key Dimensions / Envelopes**:
  - Overall Bounding Box: `19.405 mm (X) × 17.500 mm (Y) × 2.500 mm (Z)`
  - Main body height (`#10`): `15.00 mm` + reconstructed top tab (`#13`): `2.50 mm` = `17.50 mm`
  - Top tab width (`#12`): `5.00 mm` flanked by two `7.20 mm` shoulders (`#11`)
  - Stepped interior cutout (`#1`–`#9`): Symmetric 4-tier stepped arch leaving a `3.77 mm` solid bridge beneath the top shoulders
- **Target Printer**: Bambu Lab A1 (0.4 mm nozzle, smooth or textured PEI plate)
- **Target Material**: PLA / PLA+ or PETG (printed flat on the XY bed so continuous perimeter loops reinforce the top tab)

## 2. Component Breakdown
- [x] **Main Part (`PuzzlePieceE8`)**: Single-piece monolithic replacement part with solid bottom legs (per user preference), `R = 1.90 mm` outer shoulder fillets, `R = 0.30 mm` lead-in fillets on the reconstructed top tab, and a `0.20 mm × 45°` bottom bed chamfer to eliminate first-layer elephant's foot.
- [x] **Hardware / Fasteners**: None (press/slot-fit puzzle piece).

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `d1_foot_width` | `2.78 mm` | Bottom horizontal foot width of each leg (`2.7775 mm` reconciled) |
| `d2_riser_1` | `3.58 mm` | 1st inner vertical riser height |
| `d3_step_1` | `0.80 mm` | 1st inner horizontal step width |
| `d4_riser_2` | `2.60 mm` | 2nd inner vertical riser height |
| `d5_step_2` | `3.00 mm` | 2nd inner horizontal step width |
| `d6_riser_3` | `2.20 mm` | 3rd inner vertical riser height |
| `d7_step_3` | `1.85 mm` | 3rd inner horizontal step width |
| `d8_riser_4` | `2.85 mm` | 4th inner vertical riser height (central slot side wall) |
| `d9_central_slot_w` | `2.55 mm` | Central inner slot top horizontal width |
| `d10_body_height` | `15.00 mm` | Main body height from leg bottoms to top shoulders |
| `d11_shoulder_width` | `7.20 mm` | Top shoulder width on each side (`7.2025 mm` reconciled) |
| `d12_top_tab_width` | `5.00 mm` | Reconstructed top tab width |
| `d13_top_tab_height` | `2.50 mm` | Reconstructed top tab height above shoulders |
| `thickness` | `2.50 mm` | Uniform Z thickness matching puzzle board stock |
| `shoulder_fillet_r` | `1.90 mm` | Photogrammetrically matched outer shoulder corner radius |
| `tab_corner_r` | `0.30 mm` | Lead-in radius on top tab corners for smooth slot insertion |
| `bed_chamfer` | `0.20 mm` | `45°` bottom perimeter chamfer to counteract first-layer squish |
| `xy_fit_offset` | `0.00 mm` | Tunable 2D contour offset if physical slot test needs tighter/looser fit |
| `enable_leg_slits` | `False` | Solid legs selected for maximum FDM durability |

## 4. Current Status
- **Current Phase**: Ready to Print
- **Active Files**:
  - Script: `design.py`
  - FreeCAD Model: `model.FCStd`
  - Slicer Files: `model.stl`
  - Previews: `previews/diagnostic_views.png`

## 5. Iteration Log & Learnings

### Iteration 1.0 - 2026-11-12
- **Changes Made**:
  - Derived symmetric 2D coordinates from all 13 caliper measurements; horizontal closure between bottom steps (`19.41 mm`) and top shoulders + tab (`19.40 mm`) agreed to `0.01 mm` (`0.0025 mm` per-side midpoint reconciliation at `±9.7025 mm`).
  - Modeled parametric solid in FreeCAD (`design.py`) with `Spreadsheet::Sheet` (`Parameters`), `R = 1.90 mm` outer shoulder fillets, `R = 0.30 mm` tab lead-in fillets, solid legs, and `0.20 mm × 45°` bed-side chamfer.
  - Verified OpenCASCADE solid validity (`Volume = 496.96 mm³`) and 100% watertight 2-manifold STL topology.
- **Physical Test / Slicer Observations**:
  - **Recommended Bambu Studio Slicer Settings (Bambu Lab A1, 0.4 mm nozzle)**:
    - **Layer Height**: Use **`0.10 mm` High Quality** (25 layers = exact `2.50 mm` Z thickness) OR **`0.20 mm` Standard with Initial Layer Height = `0.10 mm`** (`0.10 + 12 × 0.20 = 2.50 mm`). Avoid `0.20 mm` initial + `0.20 mm` layers, which rounds Z height to `2.40 mm` or `2.60 mm`.
    - **Wall Loops**: `4` walls (`1.68 mm` per side) or `100%` rectilinear infill so the `5.00 × 2.50 mm` tab and `2.78 mm` legs print completely solid.
    - **Wall Generator**: **Arachne** enabled so fine step corners (`0.80 mm` step `#3`) resolve cleanly.
    - **Supports / Brim**: `None` (prints completely flat on bed in ~3 minutes, ~0.6 g filament).
- **Learnings & Next Steps**:
  - After test-fitting into the puzzle:
    - If the fit is slightly too tight in the mating slots, set `xy_fit_offset = -0.05` (or `-0.08`) in `design.py` and re-run.
    - If the bottom legs need inward flex to click past a retention lip, set `enable_leg_slits = True` in `design.py`.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `puzzle_piece_e8_a1_plates.3mf` (1 plate (0.10 mm High Quality, 4 walls, 100% infill, 0 supports)).
