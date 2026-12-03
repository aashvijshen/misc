# Project: Herpa Wings 512091 Boeing 747-400 (1:500) Display Stand

## 1. Goal & Requirements
- **Purpose**: Sleek, sculpted, zero-support, creep-proof 3D-printed display stand for the **Herpa Wings `512091` Air India Boeing 747-437 (`VT-ESM`, *"Konark"*, 1:500 scale)** collectible die-cast model airplane.
- **Core Mechanical, Structural & Aesthetic Requirements**:
  - Pre-2015 Herpa `512091` is a heavy solid cast-metal release (**`148.0 g` confirmed weight**) with **no belly mounting slot** and fixed **Old-Generation (OG) landing gear** (`1` nose gear + `4` chunky rolling main gear bogies clustered under the wing box).
  - Must cradle the **`148.0 g` (`1.452 N`)** painted die-cast model securely for **multi-year continuous display** in a **`12.0°` nose-up takeoff climb** using smooth bare-PLA contact (`+0.15 mm/side`) without scratching paint, touching any landing gear or engine nacelles, sliding down the incline, or sagging due to long-term PLA viscoelastic creep (`sigma_sustained <= 0.75 MPa`).
  - **Option A (Pure 3D Print — Zero Hardware)**: Completely flat `Z = 0` underside, smooth sculpted river-pebble dome (`58.0 × 78.0 × 6.2 mm`, `> 22°` tipping margin under `148 g`), subtle `+0.40 mm` conformal raised micro-typography, and a swept NACA airfoil blade—printing on `Z = 0` with **zero slicer supports**.
- **Target Printer**: Bambu Lab A1 (`0.4 mm` nozzle, `0.42 mm` line width, Textured PEI or Smooth PEI plate)

## 2. Component Breakdown (Iteration 2.2 — Physical Fit-Tested Drop-In Belly Cradle)
- [x] **Part 1: Contrail Swoosh Pedestal (`swoosh_pedestal.FCStd` / `swoosh_pedestal.stl`)** *(Unchanged from Iteration 2.1 — physical press-fit confirmed perfect!)*:
  - **Smooth Domed River-Pebble Base (`58.00 × 78.00 × 6.20 mm`)**: Analytic $C^\infty$ smooth dome, `R = 0.85 mm` bullnose rim, conformal `+0.40 mm` micro-typography (`BOEING 747-400` / `AIR INDIA • KONARK`), `6.8–7.2 mm` NACA airfoil blade, and `11.60 × 3.80 × 5.50 mm` stadium tenon (`13.9°` max overhang, zero supports).
- [x] **Part 2: Wide-`X` Low-Profile Pillow-Rimmed Belly Cradle (`belly_cradle.FCStd` / `belly_cradle.stl`)** *(Updated in Iteration 2.3)*:
  - **Wider Side-to-Side `R = 8.60 mm` (`16.54 mm` Opening) Low-Profile U-Saddles (`SADDLE_WRAP_HEIGHT = 4.35 mm`)**: Broad `X`-axis U-cradles (`~22.9 mm` outer saddle span across both Forward and Aft saddles!) with `R = 1.25 mm` inner & `R = 1.40 mm` outer continuous toroidal pillow rims at a sleek `4.35 mm` cheek height—allowing a `13.5–16.0 mm` wide forward fuselage/belly fairing to settle right to the bottom of the curve without climbing too high up the fuselage sides.
  - **Deeper `-5.05 mm` Central Wing-Box Valley**: Clears the chunky pre-2015 Herpa OG central wheel-well block while maintaining the `5.39 mm` creep-proof spine (`I_x = 114–138 mm⁴`, `0.425 MPa` max stress under `148 g`).
  - **Monolithic Flared Wing-Stop Buttresses (`22.89 mm` span)**: Integrated directly into the main `BSpline` hull loft (`207.3 mm²` flat `Z = 0` keel, `39.7°` max overhang, **slice with Supports OFF**).

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `NOZZLE_DIA` / `LINE_WIDTH` | `0.40 mm` / `0.42 mm` | Standard Bambu Lab A1 profile |
| `AIRCRAFT_MASS_G` | `148.0 g` (`1.452 N`) | User-confirmed solid die-cast weight of pre-2015 Herpa `512091` |
| `PRESS_CLEARANCE` | `0.12 mm` per side | **Physically verified perfect fit** between `11.60×3.80` tenon & `11.84×4.04` mortise |
| `SADDLE_R` / `WRAP_HEIGHT` | `8.60 mm` / `4.35 mm` | Wide `16.54 mm` `X`-axis opening + sleek `4.35 mm` low-profile pillow cheeks |
| `PITCH_DEG` / `ROLL_DEG` | `12.0°` / `0.0°` | Classic takeoff climb, wings level (`CG_HEIGHT_Z = 71.0 mm`) |
| `CRADLE_KEEL_H` | `-15.60 mm` | Preserves 100% drop-in compatibility with printed `swoosh_pedestal` |
| `TESSELLATION_DEFLECTION` | `0.022 mm` | Ultra-fine facet smoothness (`94,440` + `17,922` facets) |

## 4. Current Status
- **Current Phase**: Iteration 2.3 Verified & Ready for Drop-In Reprint of `belly_cradle.stl` ONLY (`swoosh_pedestal` unchanged!)
- **Deliverables**:
  - `swoosh_pedestal.FCStd` & `swoosh_pedestal.stl` (`22,440.8 mm³`, `58.00 × 78.00 × 63.31 mm`, `94,440` facets — unchanged)
  - `belly_cradle.FCStd` & `belly_cradle.stl` (`4,383.1 mm³`, `22.89 × 51.94 × 20.00 mm`, `17,922` facets — Iteration 2.3)
  - Previews: `previews/diagnostic_views.png`, `previews/exploded_view.png`, `previews/assembly_preview.png`

## 5. Iteration Log & Learnings

### Iteration 2.3 - 2026-11-10 (Wide `X`-Axis Low-Profile Pillow Saddles)
- **User Feedback Addressed**: Kept Iteration 2.2's smooth pillow-rimmed finish and monolithic buttresses, reduced saddle depth back down from `7.20 mm` to a sleek **`4.35 mm`**, and widened the saddles **side-to-side along the `X`-axis** (`SADDLE_R = 8.60 mm`, `16.54 mm` lip-to-lip opening, plus forward `X`-flare eliminating nose-prow narrowing so both Forward and Aft saddles span `~22.9 mm` externally).
- **Verification Results (`verify_and_simulate.py` — 100% PASS)**: `0` non-manifold edges, `207.3 mm²` flat bed area, `39.7°` max overhang (`0.000 mm² > 45°`), `0.00000 mm³` aircraft collision across `s = -2.0..+1.6 mm`, `0.425 MPa` max stress under `148.0 g`.

### Iteration 2.2 - 2026-11-10 (Physical Fit-Test Refinement of `belly_cradle`)
- **Physical Print Test Findings**:
  1. **Tenon/Mortise Press-Fit (`0.12 mm/side`)**: Fit **perfectly** into `swoosh_pedestal` on the first print! Kept `100%` unchanged so only `belly_cradle.stl` (`~4 g`) needs reprinting.
  2. **Back Ears Snapped Off During Support Removal**: `vault_center` and `fairing_clear` had undercut behind the Yehudi wing-stop tabs to a `~1.0 mm` sliver neck, and auto-supports in the slicer grabbed and broke them during removal.
  3. **Shallow Saddle Curves (Especially Front)**: `SADDLE_WRAP_HEIGHT = 3.85 mm` plus `trim_fwd` (`-2.4 mm`) left only a `1.75 mm` front dish, while `-3.0 mm` central fairing clearance risked high-centering on the OG plastic wheel-well block.
  4. **Sharp Edges**: Unfilleted polygonal box cuts looked too angular.
- **Changes Made in Iteration 2.2**:
  - Replaced floating tabs with **monolithic flared aft buttresses** built directly into `make_sculpted_pod_wire_local` (`185.4 mm²` `Z = 0` keel flaring smoothly at `<= 18°`, zero undercuts, **slice with Supports OFF!**).
  - Removed `trim_fwd` and raised both Forward (`9.8 mm` long) and Aft (`9.4 mm` long) U-saddles to **`7.20 mm` full-equator height** (`+5.96 mm` circular contact + `R = 1.35 mm` rolled lips), while deepening the central wing-box valley to **`-5.05 mm`**.
  - Replaced polygonal box cuts with smooth `BSpline` curves + bounded 3D OpenCASCADE fillets (`14,408` facets).
- **Verification Results (`verify_and_simulate.py` — 100% PASS)**:
  - `0` non-manifold edges; `38.0°` steepest overhang (`0.000 mm² > 45°`); `0.00000 mm³` collision across nominal & `±2.0 mm` sweeps (`belly_fairing = 1.63 mm`, `wing_main_gear = 1.95 mm`, `body_main_gear = 2.43 mm`); `0.455 MPa` max sustained stress at `148.0 g`.

### Iteration 2.1 - 2026-11-05 (`148 g` Heavy-Duty Creep-Proof Upgrade — Option A)
- Upgraded spine, tenon (`11.6 × 3.8 × 5.5 mm`), `6.8 mm` NACA blade, and `58 × 78 × 6.2 mm` river-pebble base for `148 g` die-cast weight.

### Iteration 2.0 & 1.0 - 2026-11-04 (Superseded)
- V2.0 introduced 2-piece Contrail Swoosh architecture; V1.0 monolithic Y-fork superseded.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `boeing_747_stand_a1_plates.3mf` (1 plate (`swoosh_pedestal` + `belly_cradle` v2.3, 0 supports)).
