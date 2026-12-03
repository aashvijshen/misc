# Project: Modular Rotating Organizer — v2.1 (Cohesive Botanical Edition)

## 1. Goal & Requirements
- **Purpose**: A modular, multi-tier lazy-Susan rotating organizer designed for two primary household configurations (and infinitely stackable beyond):
  1. **1-Layer Kitchen Spice Holder**: `Base + Tray 1 + Plug 1 + Top Cap`
  2. **2-Layer Makeup / Skincare Organizer**: `Base + Tray 1 + Plug 1 + Pipe + Tray 2 + Plug 2 + Top Cap` (preserving a full `155.80 mm` vertical bottle/hand clearance window for tall pump bottles and lotions, plus `50.00 mm` tall tray walls so tall items never tip overboard).
- **Key Dimensions / Envelopes & Verified Volumes (v2.1)**:
  - **Tray (`tray`)**: `249.89 × 249.89 × 50.00 mm` (`Vol = 253.27 cm³`; `Ø248.20 mm` base cylinder + `0.86 mm` lush multi-branch botanical relief, `2.60 mm` hoop-stiff groove-free wall $\rightarrow$ **`Ø243.00 mm` usable interior diameter**, `103.50 mm` radial shelf depth from Plug to wall, `3.05 mm` clear bed margin per side on Bambu Lab A1).
  - **Base (`base`)**: `200.00 × 199.96 × 46.30 mm` (`Vol = 160.41 cm³`; 6-petal-arch spoked wheel with `100.0 mm` tipping radius in all directions vs. `46.7 mm` in v1, raised `R = 27.0 mm` thrust rail, slimmed `Ø22.00 mm` journal).
  - **Extension Pipe (`pipe`)**: `64.80 × 64.80 × 215.60 mm` (`Vol = 110.33 cm³`; sleek `Ø24.40 mm` 16-flute reed column flaring at `≤43.5°` into a wide `Ø64.80 mm` support-free Petal-Calyx upper tray seat at `Z = 179.30 mm`, with `Ø29.60 mm` solid-bottom bed-adhesion skirt).
  - **Rosette Retaining Plug (`plug`)**: `36.00 × 36.00 × 8.80 mm` (`Vol = 3.76 cm³`; compact 8-petal rosette lock ring — `-12.8 mm` slimmer than v2.0, only **1 plug per tray** needed).
  - **Lotus-Bud Top Cap (`top_cap`)**: `31.04 × 31.04 × 23.50 mm` (`Vol = 5.84 cm³`; compact 8-lobed finial crown sealing the top bayonet spigot).
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` build volume, `0.40 mm` nozzle, textured PEI plate, **0% support material required** across all 5 parts).
- **Target Material**: Matte PLA or PETG (e.g., two-tone Warm Cream / Sand Ceramic trays + Botanical Sage Green structural stem, base, rosette plugs, and lotus finial).

---

## 2. Component Breakdown
- [x] **`base`** (`base.FCStd`, `base.stl`): `Ø200 mm` 6-petal-arch wheel base with `2.4 mm × 45°` floating lower shadow bevel, `6×` optional `Ø14.0 × 0.40 mm` bottom silicone bumper target recesses, raised low-friction `R = 27.0 mm` thrust rail (`Z = 10.00 mm`), `Ø22.00 mm` solid journal, Plug-1 bayonet lugs, and solid sealed `Ø17.60 mm` top spigot.
- [x] **`tray`** (`tray.FCStd`, `tray.stl`): `Ø249.89 mm` × `50.00 mm` botanical dish (`2.60 mm` wall, `Ø243.00 mm` ID) featuring dual `0.48 mm` ceramic framing beads, a 12-period undulating primary vine branch (`0.68 mm` proud) with **`24` curved forked offshoot branches (`0.56 mm` proud), `120` two-facet midrib-veined leaves (`0.80–0.86 mm` proud), and `48` berries (`0.64–0.66 mm` proud)**, comfort-rolled `R = 1.30 mm` top rim, `3` concentric `0.38 mm` floor ripple rings (`R = 46, 76, 105 mm`), and a compact anti-wobble `Ø22.40 mm` central bore (`Ø30.40 × 14.50 mm` boss) with opposing `4.80 mm` lug-pass keyholes.
- [x] **`pipe`** (`pipe.FCStd`, `pipe.stl`): `215.60 mm` tall modular extension stem featuring an enclosed `45°`-roofed click-detent female bayonet socket at `Z = 0`, `Ø29.60 mm` solid-bottom root skirt (`~688 mm²` bed contact), sleek `Ø24.40 mm` 16-flute botanical reed shaft, integrated `≤43.5°` 8-scalloped `Ø64.80 mm` Petal-Calyx upper tray collar + raised `R = 27.0 mm` thrust rail (`Z = 179.30 mm`), upper `Ø22.00 mm` journal, Plug-2 lugs, and sealed top spigot.
- [x] **`plug`** (`plug.FCStd`, `plug.stl`): Compact sculpted 8-petal rosette twist-lock ring (`Ø36.00 × 8.80 mm`) with `45°` self-supporting internal bayonet ramps, `0.32 mm` elastic click-detents, and `0.60 mm` axial spin clearance above the Tray hub.
- [x] **`top_cap`** (`top_cap.FCStd`, `top_cap.stl`): Compact sculpted 8-lobed closed Lotus/Leaf-Bud finial (`Ø31.04 × 23.50 mm`) with matching click-detent female bayonet socket (`Z = 0`) that crowns either the Base (1-layer mode) or the topmost Pipe (2+ layer mode).
- [x] **Optional Hardware**: `6×` stick-on `Ø10–12 mm` silicone/rubber bumper dots under the Base (recesses are `0.40 mm` shallow so the Base sits 100% flat bare on any countertop if bumpers are omitted).

---

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` | `0.40 mm` | Standard Bambu Lab A1 nozzle |
| `line_width` | `0.42 mm` | Standard Bambu Studio perimeter width |
| `tray_wall_t` | `2.60 mm` | `6` solid perimeters (`6 × 0.42 mm`) — high circular hoop stiffness without groove cutouts |
| `radial_sliding_clearance` | `0.20 mm` | `Ø22.40 mm` tray bore on `Ø22.00 mm` shaft (`0.40 mm` diametral gap; eliminates v1's `6.50 mm` slop & tilt) |
| `plug_bore_clearance` | `0.22 mm` | `Ø22.44 mm` rosette plug bore for effortless drop-in |
| `spigot_bore_clearance` | `0.22 mm` | `Ø18.04 mm` female socket on `Ø17.60 mm` spigot for crisp multi-tier alignment |
| `axial_tray_clearance` | `0.60 mm` | Free vertical clearance (`3` layers at `0.20 mm`) between `14.50 mm` Tray hub and `Z_seat + 15.10 mm` locked Plug |
| `bayonet_detent_interference` | `0.32 mm` | Tactile mid-twist (`rotZ ≈ 75°`) elastic snap bump inside Plug, Pipe, and Top Cap (`0.000 mm³` interference at `60°` locked rest) |
| `relief_depth` | `0.48 – 0.86 mm` | Tactile ceramic-like botanical relief (`1–2` line widths) with `≤42°` beveled flanks in all directions (`0%` supports) |

---

## 4. Current Status
- **Current Phase**: Ready to Print (All 5 v2.1 CAD solids generated, 100% manifold/watertight verified, 3D kinematic & collision simulations passed at `0.000 mm³`, diagnostic + studio assembly renders completed).
- **Active Files**:
  - Original v1 History: Preserved in Git commit `8e5ad63`
  - Parametric Generator: `build_organizer_v2.py`
  - Kinematic & Collision Simulator: `verify_assembly_v2.py`
  - FreeCAD Native Models: `model.FCStd` (2-tier assembly), `base.FCStd`, `tray.FCStd`, `pipe.FCStd`, `plug.FCStd`, `top_cap.FCStd`
  - Slicer Meshes: `model.stl` (2-tier assembly), `base.stl`, `tray.stl`, `pipe.stl`, `plug.stl`, `top_cap.stl`
  - Diagnostic Orthographic Sheets:
    - `previews/diagnostic_views.png` (2-tier assembly)
    - `previews/diagnostic_views_base.png`
    - `previews/diagnostic_views_tray.png`
    - `previews/diagnostic_views_pipe.png`
    - `previews/diagnostic_views_plug.png`
    - `previews/diagnostic_views_top_cap.png`
  - Assembled Studio Previews:
    - `previews/assembled_2layer_skincare.png`
    - `previews/assembled_1layer_spice.png`
    - `previews/closeup_botanical_details.png`

---

## 5. Iteration Log & Learnings

### Iteration 1.0 (v1 Baseline Audit) — 2026-11-01
- **Observed Physical & CAD Issues**:
  - **2nd-Layer Tray Tilting**: Tray center hole was `Ø36.50 mm` around a `Ø30.00 mm` shaft (`6.50 mm` play) resting on a narrow `Ø46.0 mm` lower Plug flange (`only 1.25 mm` worst-case ledge overlap when shifted).
  - **Whole-Unit Sliding & Tipping**: `3`-arm Base had a `46.70 mm` minimum tipping radius (`2.71×` tray overhang), low mass (`~48 g`), and broad flat rubbing friction out to `R = 78 mm`.
  - **Open `Ø15 mm` Central Tube**: Allowed small makeup items, spices, and crumbs to fall down inside the hollow shaft.
  - **Bed Margin & Grip Grooves**: `Ø253.0 mm` tray left only `1.5 mm` margin per side on the `256 mm` Bambu A1 bed; `264` sharp V-grooves were dust traps and harsh to touch; Pipe had only `~255 mm²` annular bed contact; bayonet locks lacked click-detents so reverse tray friction could back them out.
  - **Slicer Layer-Quantization Discovery**: Nominally v1 Level-2 `Plug B` overlapped Tray 2's floor by `-0.25 mm` in CAD (`Z = 189.95` vs `190.20 mm`), but standard `0.20 mm` layer slicing quantized the `2.75 mm` floor down to `2.60 mm` and `192.70 mm` shoulder up to `192.80 mm`, turning a CAD crash into a `0.00 mm` line-on-line rub in physical prints.

### Iteration 2.0 (Cohesive Botanical Redesign) — 2026-11-01
- **Changes Made**:
  - Integrated `≤43.5°` support-free `Ø64.8 mm` 8-scalloped Petal-Calyx collar + `R = 27.0 mm` thrust rail onto `Pipe` (`1` plug per tray instead of `2`).
  - Added keyhole anti-tilt Tray hub (`0.20 mm` radial clearance) + sealed solid shafts on `Base` and `Pipe`.
  - Widened `Base` to `Ø200 mm` 6-petal-arch spoked wheel with `2.4 mm × 45°` shadow bevel and `6×` `0.40 mm` shallow stopper recesses.
  - Replaced V-grooves with initial 12-wave (`48`-leaf) botanical frieze + 16-flute reed Pipe + 8-Petal Rosette Plug + 8-Lobed Lotus-Bud Top Cap with `0.32 mm` click-detents.

### Iteration 2.1 (Maximized Real Estate + Lush 24-Branch / 120-Leaf Foliage) — 2026-11-01
- **Changes Made**:
  - **Expanded Tray & Thinned Groove-Free Wall**: Expanded Tray max OD to **`249.89 mm`** (`3.05 mm` safe margin per side on the `256 mm` Bambu A1 bed; print with Skirt/Brim = OFF) and thinned the outer wall from `3.80 mm` to **`2.60 mm`** (`6` perimeters), boosting usable interior diameter from `232.40 mm` to **`243.00 mm` (`+10.6 mm`)** while *reducing* filament usage by `29 cm³`.
  - **Slimmed Center Column & Hardware**: Reduced solid shaft from `Ø30.0 → Ø22.0 mm`, spigot from `Ø24.0 → Ø17.6 mm`, Tray boss from `Ø45.0 → Ø32.8 mm` (with fillet), Rosette Plug from `Ø48.8 → Ø36.0 mm`, Fluted Pipe stem from `Ø30.6 → Ø24.4 mm`, and Lotus Finial from `Ø40.2 → Ø31.0 mm`—while keeping the wide **`Ø54.0 mm` (`R = 27.0 mm`) thrust rail and `Ø64.8 mm` Petal-Calyx collar underneath the tray floor** so anti-tilt stability stays 100% rock-solid. Radial bottle-standing width jumped from `91.8 mm` to **`103.50 mm` (`+12.0%` usable floor area)** so two concentric rows of jars/bottles fit side-by-side.
  - **Lush Multi-Branch Botanical Garland**: Added **`24` quadratic-Bézier curved secondary offshoot branches (`0.56 mm` proud)** forking off the undulating primary vine, bearing **`72` sprig leaflets** (`3`-leaf terminal + lateral clusters) alongside **`48` main-vine leaves** (**`120` two-facet midrib-veined leaves total**, `2.5×` v2.0) and **`48` beveled berry buds**, all `≤42°` overhang (`0%` supports).
- **Slicer Recommendations (Bambu Lab A1)**:
  - `0.20 mm Standard` (or `0.16 mm Optimal` on `tray`, `plug`, and `top_cap`), `3` wall loops (`1.26 mm`), `15%` Gyroid infill, **Supports: OFF** on all 5 parts.
  - For `tray.stl` (`249.89 mm` OD): set **Skirt Loops = `0`** and **Brim Type = `No-brim`** so it centers cleanly with `>3 mm` margin on all sides of the `256 × 256 mm` A1 PEI plate.
  - For `pipe.stl` (`215.60 mm` tall): enable an `8 mm` **Outer Brim only** for rock-solid tall-print insurance on the bed-slinger A1.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `rotating_organizer_a1_plates.3mf` (3 plates (P1 250 mm tray, P2 200 mm base, P3 pipe + 2x plugs + cap; 0 supports)).
