# Project: `layeredPot` — Modular Angular Ceramic-Style Planter

## 1. Goal & Requirements
- **Purpose**: A modular, infinitely stackable biconical ("angular") indoor planter and integrated water-reservoir system inspired by Aaron Weeks (`@aaron.ceramics`, [Instagram Reel `DfLAQT7SHZB`](https://www.instagram.com/reel/DfLAQT7SHZB/)).
  - Supports **2-Tier Mode** (`Reservoir Base + Planter Bowl`), **3-Tier Mode** (`Reservoir Base + Middle Tier + Planter Bowl`), or **N-Tier Multi-Stack Mode** (`Reservoir Base + N × Middle Tier + Planter Bowl`) in mix-and-match filament colors (e.g., Warm Cream / Sand Ceramic + Matte Terracotta or Charcoal).
- **Key Dimensions / Envelopes & Verified Volumes (v1.0)**:
  - **Reservoir Base (`reservoir_base`)**: `178.85 × 178.85 × 107.00 mm` (`Vol = 221.62 cm³`, `82,862` facets; `Ø180 mm` nominal equator softened with `R = 1.80 mm` ceramic fillet, `Ø58.00 mm` stable flat foot, `Ø112.00 mm` universal female top socket, **`989 mL` safe water drainage capacity** with a `5 mm` air gap below the nested bowl).
  - **Stackable Middle Tier (`middle_tier`)**: `158.61 × 158.61 × 76.00 mm` (`Vol = 281.56 cm³`, `74,146` facets; `Ø160 mm` nominal equator softened with `R = 1.80 mm` ceramic fillet, `52.28 mm` exposed stacked height, `Ø48.00 mm` internal central drip spout so drained water falls straight into the base without touching the stacked seam).
  - **Planter Bowl (`planter_bowl`)**: `177.35 × 177.34 × 72.00 mm` (`Vol = 143.69 cm³`, `44,972` facets; `Ø180 mm` nominal top rim with `R = 1.30 mm` bullnose lip, `48.28 mm` exposed stacked height, `Ø66.00 mm` flat bottom foot, `3 × Ø8.00 mm` chamfered drainage holes on a `Ø26.00 mm` circle).
  - **Assembled Envelopes**:
    - **2-Tier (`Base + Bowl`)**: `178.85 × 178.85 × 155.28 mm` (`H/D = 0.868`, matching the video's `0.859` within `1.0%`).
    - **3-Tier (`full_assembly` / `model`)**: `178.85 × 178.85 × 207.57 mm` (`H/D = 1.161`, matching the video's `1.168` within `0.6%`).
    - **4-Tier (`Base + 2× Middle + Bowl`)**: `178.85 × 178.85 × 259.85 mm`.
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` build volume, `0.40 mm` nozzle, textured PEI plate, **0% support material required** across all 3 parts).
- **Target Material**: PETG or Matte PLA (recommended: 4–6 wall loops + `0.16–0.20 mm` layer height for 100% watertight reservoir basin).

---

## 2. Component Breakdown
- [x] **`reservoir_base`** (`reservoir_base.FCStd`, `reservoir_base.stl`): Watertight biconical bottom basin with `45.00°` lower overhang, `36.47°` upper inward taper, `43.28°` support-free interior ceiling, `4.20 mm` leak-proof floor, and universal `45.0°` internal female conical seat.
- [x] **`middle_tier`** (`middle_tier.FCStd`, `middle_tier.stl`): Optional / infinitely stackable biconical riser module (`44.50°` lower flare, `43.26°` upper taper, `43.53°` internal ceiling) sharing the exact universal male nesting cone at the bottom and universal female `45.0°` socket at the top, plus an internal `Ø48.00 mm` drip-funnel spout.
- [x] **`planter_bowl`** (`planter_bowl.FCStd`, `planter_bowl.stl`): Wide `37.32°` conical planter bowl with `R = 1.30 mm` bullnose ceramic lip, universal `45.0°` male seating bevel hidden below the rim line, and `3 × Ø8.00 mm` double-chamfered drainage holes (`120°` apart).
- [x] **Hardware / Fasteners**: None required — 100% gravity-seated self-centering conical modularity.

---

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` | `0.40 mm` | Standard Bambu Lab A1 nozzle |
| `line_width` | `0.42 mm` | Default Bambu Studio perimeter width |
| `wall_thickness` | `3.36 mm` | `8` solid perimeters (`8 × 0.42 mm`) for handmade ceramic rigidity & leak-proof walls |
| `base_floor_t` | `4.20 mm` | `21` solid layers (`@ 0.20 mm`) for 100% watertight bottom reservoir |
| `bowl_floor_t` | `4.00 mm` | `20` solid layers (`@ 0.20 mm`) around the `3 × Ø8.0 mm` chamfered drain holes |
| `fit_clearance` | `0.20 mm` | Perpendicular clearance on the `45.0°` conical seat (`0.283 mm` axial offset in CAD) |
| `bed_chamfer` | `0.60 mm` | `45°` first-layer chamfer on all `Z = 0` bases to eliminate elephant's foot |
| `max_overhang_angle` | `45.00°` | Every external & internal slope strictly `≤ 45.00°` (`0%` support material) |

---

## 4. Current Status
- **Current Phase**: Ready for Visual & Assembly Review (v1.0)
- **Active Files**:
  - Parametric Generator: `design.py`
  - Collision, Manifold & Drainage Audit: `verify_assembly.py`
  - Studio & Cutaway Renderer: `render_studio.py`
  - Native FreeCAD Models: `full_assembly.FCStd`, `model.FCStd`, `reservoir_base.FCStd`, `middle_tier.FCStd`, `planter_bowl.FCStd`
  - Slicer Meshes: `full_assembly.stl`, `model.stl`, `reservoir_base.stl`, `middle_tier.stl`, `planter_bowl.stl`
  - Diagnostic & Studio Previews:
    - `previews/diagnostic_views.png` (and `previews/diagnostic_views_full_assembly.png`)
    - `previews/diagnostic_views_reservoir_base.png`
    - `previews/diagnostic_views_middle_tier.png`
    - `previews/diagnostic_views_planter_bowl.png`
    - `previews/studio_2tier_and_3tier.png`
    - `previews/cutaway_cross_section.png`

---

## 5. Iteration Log & Learnings

### Iteration 1.0 (Initial Parametric Build & Multi-Tier Audit) — 2026-11-02
- **Changes Made**:
  - Extracted proportion ratios directly from `@aaron.ceramics` reel (`DfLAQT7SHZB`) and parameterized all 3 modular vessels around a shared universal `45.0°` hidden internal conical seat (`Ø97–106 mm` inside `Ø112 mm` rim).
  - Replaced raw cone-on-rim wedging with a matched `45.0°` conical bevel seat hidden `1.5 mm` below the circular rim shadow gap, preventing hoop-stress rim splitting while maintaining a seamless exterior silhouette.
  - Capped `middle_tier`'s internal cavity radius at `R = 67.50 mm` (`43.53°` internal ceiling) and `reservoir_base`'s internal ceiling at `43.28°`, guaranteeing **0% supports** inside and out across all 3 parts.
  - Added an internal `Ø48.00 mm` (`R = 24.0 mm`) central drip spout to `middle_tier` surrounding `planter_bowl`'s `R = 17.0 mm` outer drain perimeter (`+7.0 mm` radial margin) so drained water falls straight into `reservoir_base` without ever wetting the modular joint.
- **Verification & Collision Audit (`verify_assembly.py`)**:
  - **2-Manifold & Watertightness**: `100%` solid / `0` non-manifold edges across `reservoir_base.stl`, `middle_tier.stl`, `planter_bowl.stl`, and `full_assembly.stl`.
  - **Boolean Interference Simulation**: `0.000 mm³` collision across **2-Tier** (`Base + Bowl`), **3-Tier** (`Base + Middle + Bowl`), and **4-Tier** (`Base + 2× Middle + Bowl`) stacks, both at nominal `0.20 mm` clearance and tight `+0.02 mm` gravity seating rest, with `389.33 mm³` positive mechanical stop verified at `-0.25 mm` over-press.
  - **Learnings**: Initial `1.00 mm` vertical inner lip above the `45°` female seat grazed `middle_tier`'s `44.5°` lower biconical flare (`32.78 mm³` interference); extending the `45.0°` conical seat cleanly to `Z_top` (`Ø97.0 → Ø108.0 mm`) eliminated the lip graze completely (`0.000 mm³`) while preserving the recessed ceramic shadow line.
- **Recommended Bambu Studio Slicer Settings (Bambu Lab A1)**:
  - Layer Height: `0.16 mm Optimal` or `0.20 mm Standard`
  - Wall Loops: **`5` or `6` walls** on `reservoir_base` (with `Seam Position = Random` or `Scarf Joint Seam`) to ensure 100% watertight hydro-sealing; `3–4` walls on `middle_tier` and `planter_bowl`.
  - Bottom Shell Layers: **`6` layers** (`≥ 1.2 mm`) on `reservoir_base`.
  - Infill: `15%` Gyroid.
  - Supports: **OFF** on all parts (`0 g` support waste).

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `layeredPot_a1_plates.3mf` (3 plates (base, middle tier, planter bowl; 6 watertight walls, 0 supports)).
