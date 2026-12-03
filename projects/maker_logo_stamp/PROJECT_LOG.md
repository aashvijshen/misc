# Project: Maker Logo Ink Stamp & Test Swatch (`maker_logo_stamp`)

## 1. Goal & Requirements
- **Purpose**:
  1. Vectorize the custom circuit-inspired hand-drawn Maker Logo (open terminal rings `○`, peak & trough junction nodes `●`, symmetric connected diagonal capacitor bars `─||─`, and smooth S-loop trace) into a clean master SVG (`maker_logo.svg`) and nozzle-safe parametric FreeCAD geometry.
  2. Build a **100% Standard-PLA-engineered Ink Stamp Assembly** (`46.0 × 18.1 mm` active impression) for stamping gift boxes and envelopes without requiring TPU or support material.
  3. Provide a **6-Minute Maker's Mark Preview Swatch Coin** (`swatch_coin.stl`, `~2.5 g` PLA) + ready-to-drop Bambu Studio bottom negative-part modifier (`modifier_bottom_25mm.stl`) so the physical appearance of both debossed and embossed marks can be evaluated before adding the logo across existing 3D print projects.
- **Key Dimensions / Envelopes**:
  - **Active Stamp Impression**: `46.00 × 18.06 mm` (`~2.54 : 1` aspect ratio; `1.33 mm` trace width, `Ø1.43 mm` terminal ring holes, `1.76 mm` capacitor plate air gap).
  - **Assembled Stamp Envelope**: `54.43 × 26.84 × 38.80 mm` (`2.80 mm` anti-smudge clearance between ink plane and lowest handle skirt).
  - **Self-Leveling Cushion Stroke**: `0.00 .. 1.00 mm` vertical travel backed by either the side-printed 2-wall PLA leaf-spring (`flex_insert.stl`) or an optional `44 × 15 × 3 mm` household foam pad.
  - **Preview Swatch Coin**: `38.00 × 19.00 × 3.60 mm` (`28.0 mm` wide `0.40 mm` mirrored `Z=0` bottom deboss + `28.0 mm` wide `0.40 mm` upright top emboss).
  - **Single-Plate Bambu A1 Print Layout (`model.stl`)**: `119.71 × 58.92 × 36.00 mm` (`100%` zero-support flat `Z=0` bed contact across all 4 parts).
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, Textured or Smooth PEI plate, **0 supports**).
- **Target Material**: **Standard PLA** (optimized for 15-second `600`-grit wet-sanding coplanar micro-tooth + compliant backing cushion).

## 2. Component Breakdown
- [x] **Part 1 (`stamp_handle`)**: `54.43 × 26.84 × 36.00 mm` (`31.12 cm³`) — Ergonomic hourglass *hanko*-style handle with a tactile front (`-Y`) thumb rest bevel, an **upright `0.40 mm` debossed logo preview** on the top medallion (`Z_print = 0.00` bed face), an open skyward stadium die socket (zero pocket bridging), and planar-wall compliant snap keeper tabs (`0.35 mm` per-side retention lock).
- [x] **Part 2 (`stamp_die`)**: `49.00 × 21.40 × 5.10 mm` (`2.57 cm³`) — Coplanar PLA relief die featuring a `1.50 mm` pure vertical (`0°`) ink land (so wet-sanding preserves exact stroke width), a `1.40 mm` `45°` contour-hugging anti-smudge pedestal moat (`2.90 mm` total pad clearance), and a flat `Z = 0` stadium carrier plate.
- [x] **Part 3 (`flex_insert`)**: `42.00 × 3.06 × 14.60 mm` (`0.52 cm³`) — Side-printed `0.84 mm` (exact 2 continuous perimeter walls) dual-wave PLA leaf spring that sits behind `stamp_die` inside the handle pocket to provide pitch/roll self-leveling compliance on cardboard gift boxes.
- [x] **Part 4 (`swatch_coin`)**: `38.00 × 19.00 × 3.60 mm` (`2.05 cm³`) — Quick `~6 min` test tile with a `0.40 mm` (2-layer) mirrored underside deboss on `Z = 0` and a `0.40 mm` upright emboss on top.
- [x] **Bonus Slicer Asset (`parts/modifier_bottom_25mm.stl`)**: `26.12 × 9.80 × 0.60 mm` pre-mirrored Bambu Studio Negative-Part modifier mesh for `Z = 0` bottom engraving.

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` | `0.40 mm` | Standard Bambu A1 nozzle |
| `line_width` | `0.42 mm` | Default Bambu Studio wall extrusion width |
| `wall_2p` / `wall_3p` / `wall_4p` | `0.84 / 1.26 / 1.68 mm` | Exact multiples of `0.42 mm` line width (2, 3, and 4 solid walls) |
| `sliding_clearance` | `0.20 mm` | Smooth radial fit (`49.0 × 21.4 mm` die in `49.4 × 21.8 mm` socket) |
| `snap_interference` | `0.35 mm` | Per-side planar keeper tab retention (`0.70 mm` total click-lock) |
| `cushion_stroke_max` | `1.00 mm` | Compliant self-leveling axial travel inside handle pocket |
| `relief_vertical_h` | `1.50 mm` | Pure `0°` vertical top ink land so `600`-grit flat sanding never alters stroke width |
| `pedestal_bevel_h` | `1.40 mm` | Contour-trimmed `45°` moat giving `2.90 mm` total pad clearance |

## 4. Current Status
- **Current Phase**: Ready to Preview & Test-Print (100% Watertight & Collision-Verified; Standalone — zero changes made to existing projects or `GEMINI.md`)
- **Active Files**:
  - Master Vector: `maker_logo.svg`
  - Script: `design.py`
  - FreeCAD Model: `model.FCStd`
  - Slicer Files: `model.stl` (4-part single plate) + `parts/*.stl`
  - Previews: `previews/logo_vector_comparison.png`, `previews/diagnostic_views.png`, `previews/diagnostic_views_assembly.png`, `previews/diagnostic_views_die.png`, `previews/diagnostic_views_swatch.png`

## 5. Iteration Log & Learnings
<!-- Any agent modifying this project must add an entry here before concluding work -->

### Iteration 1.0 - 2026-11-26
- **Changes Made**:
  - Extracted exact normalized node, terminal ring, `45°` capacitor plate, and C1 cubic Bezier S-loop coordinates directly from the user's hand-drawn photo, connecting the 2nd diagonal capacitor bar cleanly as requested (`maker_logo.svg`).
  - Engineered a 100% Standard-PLA-ready modular ink stamp (`stamp_handle`, `stamp_die`, `flex_insert`) plus a 6-minute dual-sided preview `swatch_coin` and Bambu Studio `Z = 0` negative-part modifier (`modifier_bottom_25mm.stl`) in `design.py`.
- **Verification & Slicer / Post-Processing Recipe**:
  - **OpenCASCADE Boolean Collision Audit**: `0.000000 mm³` interference across all 3 mating pairs (`stamp_handle <-> stamp_die`, `stamp_handle <-> flex_insert`, `stamp_die <-> flex_insert`) at `dz = 0.00, 0.25, 0.50, 0.75, 1.00 mm`.
  - **Blender `bmesh` Manifold Audit**: `0` non-manifold edges (`100% Watertight`) across `model.stl` (`17,336` facets) and all 6 `parts/*.stl` files.
  - **Recommended Bambu Studio Settings (`0.20 mm` Standard PLA, 0 Supports)**:
    - Enable **Arachne** wall generator and **Top Surface Ironing** (`Top Surfaces`, `30 mm/s`, `22%` flow) so `stamp_die`'s ink face prints glass-flat.
    - **15-Second PLA Ink-Tooth Prep**: Lay a sheet of wet `600`-grit waterproof sandpaper on a flat counter and rub `stamp_die` face-down in gentle figure-8 circles for 15 seconds before clicking it into `stamp_handle`. This guarantees `< 0.02 mm` coplanarity and gives PLA a fine matte micro-tooth so water-based stamp-pad ink wets evenly instead of beading up.
    - **Stamping Tip**: Drop `flex_insert` (or a `44 × 15 × 3 mm` rectangle of cosmetic makeup sponge / EVA craft foam) into the handle socket before clicking `stamp_die` in; place a mousepad or magazine under paper envelopes for crisp bookstore-grade impressions.
- **Learnings & Next Steps**:
  - Print `parts/swatch_coin.stl` first (`~6 mins`, `~2.5 g` PLA) if you want to inspect the physical `28 mm` underside deboss and top emboss before printing the full stamp plate (`model.stl`).
  - Once happy with the physical mark proportions, we can promote `build_logo_shapely` into a shared `tools/maker_mark.py` utility or apply it to specific projects on request.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `maker_logo_stamp_a1_plates.3mf` (2 plates (P1 stamp handle/die/flex insert, P2 6-min swatch coin, 0 supports)).
