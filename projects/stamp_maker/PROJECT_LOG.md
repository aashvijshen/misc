# Project: Stamp Maker (`stamp_maker`)

## 1. Goal & Requirements
- **Purpose**: Variable-size postage stamp perforator and punch press capable of punching crisp philatelic perforations into paper (80–120 gsm) and thin cardboard / cardstock (160–240 gsm) across any square or rectangular stamp dimension from **`15×15 mm` to `40×40 mm`**.
- **Key Dimensions / Envelopes**:
  - **Stamp Size Range**: `15.0 × 15.0 mm` to `40.0 × 40.0 mm` in `2.50 mm` corner-synchronized steps (`15, 17.5, 20, 22.5, 25, 27.5, 30, 32.5, 35, 37.5, 40 mm`), supporting both squares and rectangles (e.g., `15×25`, `20×30`, `25×40 mm`).
  - **Perforation Gauge**: `2.50 mm` center-to-center pitch (Philatelic Gauge 8), `19` active teeth (`45.0 mm` total punch span), regular octagonal shear profile (`1.48 mm` across flats / `1.60 mm` corner diameter, leaving ~`0.94 mm` tear bridges).
  - **Dual Operating Modes**:
    1. **Sheet Perforate & Tear Mode**: Through-throat pin-indexed punching (`15–40 mm` flush-top sliding fence + `90°` corner-sync side pegs at `X = -20.0 mm`, `Y = -7.5 / -12.5 mm` + front `45°` cardstock tear-off bevel lip).
    2. **Pre-Cut Blank Edge-Scallop Mode**: Flipping `stripper_bridge` `180°` upside-down engages an internal `Y = +0.98 mm` centerline stop + `X = -20.88 mm` left squaring shoulder inside the paper slot to notch half-circle stamp teeth directly onto pre-cut blanks.
  - **Assembled Envelope**: `100.7 mm (X) × 85.0 mm (Y) × 56.5 mm (Z)`.
  - **Single-Plate Print Layout**: `191.9 mm (X) × 230.7 mm (Y) × 48.0 mm (Z)` (fits comfortably on one `256 × 256 mm` Bambu Lab A1 build plate).
- **Target Printer**: Bambu Lab A1 (`0.4 mm` nozzle, textured/smooth PEI plate, **zero support material required** across all 12 parts).
- **Target Material**: PLA+ or PETG (PLA recommended for rigid `base_frame`, `die_plate`, and crisp `punch_comb`; PETG or PLA+ recommended for `bow_spring_L/R` and snap-pins).

## 2. Component Breakdown
- [x] **Part 1 (`base_frame`)**: `87.6 × 79.1 × 48.0 mm` (`72.56 cm³`) — Rigid press bed with vertical ram guide stanchions, `45°` dovetail slots for die & stripper inserts, calibrated `15–40 mm` (`2.5 mm` step) detent Y-rail, fixed `90°` corner-sync side pegs (`X = -20.0 mm`, `Y = -7.5 / -12.5 mm`), front `45°` cardstock tear-off bevel, and vaulted under-bed drawer bay.
- [x] **Part 2 (`die_plate`)**: `61.2 × 27.5 × 4.6 mm` (`6.40 cm³`) — Lower shear die insert (`19` matched octagonal `0.90 mm` shear lands at `1.64 mm` flat width + downward conical slug-relief bores). Prints upside-down so the smooth PEI bed face becomes the razor-sharp shearing surface.
- [x] **Part 3 (`stripper_bridge`)**: `61.0 × 10.8 × 3.9 mm` (`1.80 cm³`) — Reversible paper hold-down & 19-hole tooth guide bridge (`1.50 mm` paper throat). Ridge-up gives open through-feed for full sheets; ridge-down engages the `0 mm` Edge-Scallop stop.
- [x] **Part 4 (`punch_comb`)**: `54.0 × 14.0 × 3.2 mm` (`0.84 cm³`) — Replaceable flat-printed 19-tooth shear comb (`1.48 mm` octagonal profile, `23°` swallowtail lancet tips, `0.80 mm` V-wave stagger to cut peak hand force by ~80%, L-keyed header spine).
- [x] **Part 5 (`punch_ram`)**: `86.2 × 11.4 × 20.6 mm` (`7.03 cm³`) — Vertical linear guide carriage with L-keyed `punch_comb` lock, Scotch-Yoke drive slot, and `45°`-gusseted spring T-ears with V-groove seats.
- [x] **Part 6 (`lever_handle`)**: `56.0 × 75.3 × 24.5 mm` (`16.53 cm³`) — `5.5:1` mechanical-advantage ergonomic cam handle driving `punch_ram` both downward (shear stroke) and positively upward (cardstock stripping). Prints upside-down flat on its top face.
- [x] **Part 7 (`pivot_pin` & `cam_pin`)**: `Ø8.0 mm × 82.8 mm` (`3.42 cm³`) & `Ø7.0 mm × 49.3 mm` (`1.52 cm³`) — Horizontal D-profile printed snap-pins in double shear with split compliant retention barbs and full-length `Ø3.20 mm` M3 screw fallback bores.
- [x] **Part 8 (`bow_spring_L` & `bow_spring_R`)**: `11.5 × 23.3 × 5.6 mm` (`0.34 cm³` each) — Flat-printed outward dual-leaf `1.26 mm` (3-wall) chevron return springs.
- [x] **Part 9 (`size_fence` & `chad_drawer`)**: `22.2 × 6.0 × 7.5 mm` (`0.44 cm³`) flush-top click-detent Y-shuttle (`15–40 mm` in `2.5 mm` steps) with `Ø1.42 mm` registration pegs (`X = -20.0, -10.0 mm`), plus `53.5 × 75.0 × 8.0 mm` (`9.36 cm³`) under-bed confetti tray.

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` | `0.40 mm` | Standard Bambu A1 nozzle |
| `line_width` | `0.42 mm` | Default Bambu Studio outer/inner wall width |
| `wall_8p` / `wall_4p` / `wall_3p` | `3.36 / 1.68 / 1.26 mm` | Exact multiples of `0.42 mm` line width (8, 4, and 3 solid walls) |
| `sliding_clearance` | `0.20 mm` | Smooth linear fit for ram ways, `45°` dovetails, and drawer |
| `pin_clearance` | `0.20 mm` | Radial clearance (`0.40 mm` diametral) for `Ø8.0` and `Ø7.0 mm` snap-pins |
| `shear_clearance` | `0.08 mm` | Tight per-side punch-to-die clearance (`1.48 mm` tooth in `1.64 mm` die land) |
| `stripper_clearance` | `0.12 mm` | Per-side tooth guide clearance inside `stripper_bridge` (`1.72 mm` holes) |
| `perf_pitch` | `2.50 mm` | Philatelic Gauge 8 — exact integer divisor of both `15.0 mm` ($6p$) and `40.0 mm` ($16p$) |
| `m3_fallback_bore` | `3.20 mm` | Center through-bore inside snap-pins for direct M3 bolt + nut conversion |

## 4. Current Status
- **Current Phase**: Ready to Print (100% Kinematic Collision-Free & Manifold Audited)
- **Active Files**:
  - Script: `design.py`
  - FreeCAD Model: `model.FCStd`
  - Slicer Files: `model.stl` (complete 12-part Bambu A1 plate) + `parts/*.stl`
  - Previews: `previews/diagnostic_views.png` (print plate), `previews/diagnostic_views_assembly.png` (assembled mechanism)

## 5. Iteration Log & Learnings
<!-- Any agent modifying this project must add an entry here before concluding work -->

### Iteration 1.0 - 2026-11-24
- **Changes Made**:
  - Modeled complete 12-part variable-size (`15×15 mm` to `40×40 mm`) cam-lever postage stamp perforator in FreeCAD (`design.py`).
  - Engineered flat-printed replaceable 19-tooth octagonal `punch_comb` (`0.80 mm` V-wave progressive shear + swallowtail lancet tips) paired with upside-down printed `die_plate` (`0.08 mm` shear clearance + conical chad relief) and reversible `stripper_bridge`.
  - Refined `lever_handle` cam hub contour, outward dual-leaf `bow_spring_L/R`, and `45°` support-free gussets + V-groove seats under `punch_ram`'s T-ears after orthographic visual inspection.
- **Verification & Mesh Audit Observations**:
  - **OpenCASCADE Boolean Collision Audit**: `0.00000 mm³` interference across all 66 part pairs at `0°, 4°, 8°, 12°, 16°, 20°, 24°` lever stroke (`0.00` to `-5.41 mm` vertical ram stroke; shortest center tooth pierces `2.81 mm` below `Z = 18.00 mm` bed, clearing the `Z = 17.10 mm` shear land), both `stripper_bridge` modes, all 11 size detents (`15.0..40.0 mm`), and `0..45 mm` drawer travel.
  - **Blender `bmesh` Manifold Audit**: `0` non-manifold edges (`100% Watertight`) on `model.stl` (`191.87 × 230.70 × 48.00 mm`, `64,576` facets) and all individual `parts/*.stl`. Zero support material required.
- **Learnings & Next Steps**:
  - Print `punch_comb` and `die_plate` at `0.16 mm` layer height (3–4 wall loops, Arachne wall generator enabled) for maximum tooth edge crispness; print main plate at `0.20 mm` Standard Bambu A1 profile with 0 supports.
  - Physical test note: evaluate `Ø8.0 mm` and `Ø7.0 mm` split-barb snap-pins under repeated cardstock punching; if axial barb creep occurs, use the built-in `Ø3.20 mm` center bores with M3 screws + locknuts.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `stamp_maker_a1_plates.3mf` (2 plates (all 12 printable parts seated flat on Z=0; P2 0.16 mm die/comb + springs; 0 supports)).
