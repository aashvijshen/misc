# Project: Atelier Tambour & Arch 4-Zone Desk Organizer (`zephyr_laptop_dock`)

## 1. Goal & Requirements
- **Purpose**: A cohesive, Mid-Century architectural 4-zone desk organizer (`237.85 × 162.10 × 108.00 mm` overall — fits a single Bambu Lab A1 plate with `>= 18 mm` margin) tailored to the end-user's exact desk workflow:
  1. **BACK ROW — Full-Width Front-Facing Vertical Laptop Cradle (`19.00 mm` clear slot)**: Turned `90°` so the laptop faces straight toward the user, with a crowned backrest crest (`108.0 → 95.0 mm`), elevated `14.0 mm` saddle, and open left/right ends above `28.0 mm` so 13", 14", and 16" laptops dock effortlessly.
  2. **FULL-WIDTH MIDDLE ROW — Sweeping S-Wave Bookcase Gallery (`229.2 × 38.0 mm` clear)**: Spans the **exact full width of the laptop stand** directly in front of it, with closed left & right bookcase end walls (`82.0 mm` shoulders) and a calligraphic S-wave front dip (`82.0 → 56.5 mm`) behind the cable vault so book covers display cleanly and grab easily.
  3. **FRONT-LEFT — MacBook-Charger-Ready Removable Tambour Cable Vault (`145.6 × 91.0 × 64.5 mm` outer / `141.4 × 86.8 × 51.4 mm` clear interior)**: Nests flush on an open-front recessed docking deck (`Z = 4.60 mm` floor + left alignment curb; 100% backwards-compatible with Iteration 2.0/3.0 chassis & vault prints). Fits an **Apple 70W, 96W, or 140W USB-C MacBook Power Brick with AC duckhead plug attached PLUS a coiled 2m braided MagSafe 3 cord** — or up to 4–6 individual cables via **3 interchangeable slide-in scalloped dividers**. Features a **continuous `1.75 mm` PLA filament-pin barrel hinge (`Ø 2.10 mm` teardrop bores, `0°–108°` book-cover swing)**, a **front-right XY-plane horizontal-flex snap-latch with thumb-release tab**, **2× anti-wiggle tapered rim locator lugs**, a **sunken `7.5 mm` EDC valet dish** on top of the lid, a rear-right `6.5 mm` cord-exit slot, lower convex **tambour reeding**, and the signature **Maker's Mark `cartouche`** medallion on the upper-front frieze.
  4. **FRONT-RIGHT — Streamlined Twin Cascade Pen & Brush Holders (`85.0 × 92.8 mm`)**: Two deep side-by-side cups (`38.1 × 89.4 mm` clear each, 10–14 pen/brush capacity) cascading smoothly from `78.5 mm` at the bookcase front wall down to `64.0 mm` at the front lip, wrapped in convex tambour reeding and elevated on floating Mid-Century colonnade arch feet.
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, textured PEI plate).

---

## 2. Component Breakdown & Verified Mesh Audit (Iteration 4.0)

*(All 5 sliceable parts lie 100% flat on `Z = 0` and are bundled into the 3-plate Bambu Studio deliverable [`zephyr_laptop_dock_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/zephyr_laptop_dock_a1_plates.3mf). Plates 2 & 3 print with **0 supports**; Plate 1 (`zephyr_dock_base`) uses minimal build-plate Tree Slim supports only under the `2.2–6.5 mm` colonnade arch feet. `.stl`/`.FCStd` are local-only/gitignored per [`GEMINI.md`](file:///usr/local/google/home/aashvij/playground/3d/GEMINI.md).)*

| # | Part Name | Plate (`.3mf`) | Slice Plate BBox ($X \times Y \times Z$) | Suggested PLA | Triangles | Solid Vol ($\text{cm}^3$) | Non-Manifold Edges |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **4-Zone Atelier Chassis (Full-Width Bookcase + Twin Front Pen Cups)** | Plate 1 | $237.20 \times 161.20 \times 108.00\text{ mm}$ | **Warm Travertine / Ivory** | `17,754` | `587.32` | **`0` (PASS)** |
| **2** | **Mac-Charger Removable Tambour Cable Vault Tub (Barrel Hinge + Catch Post + Rim Lugs)** | Plate 2 | $150.25 \times 92.15 \times 60.80\text{ mm}$ | **Terracotta / Accent** | `12,888` | `86.72` | **`0` (PASS)** |
| **3** | **Sunken EDC Valet-Dish Hinged Lid (Barrel Knuckle + XY-Flex Snap-Latch)** | Plate 2 | $149.80 \times 94.40 \times 10.50\text{ mm}$ | **Terracotta / Accent** | `1,584` | `69.89` | **`0` (PASS)** |
| **4** | **Glue-On Retrofit Snap-Catch Post (For Existing v3.0/v3.1 Tubs)** | Plate 2 | $18.80 \times 3.10 \times 18.00\text{ mm}$ | **Terracotta / Accent** | `52` | `0.66` | **`0` (PASS)** |
| **5** | **Interchangeable Scalloped Slide-In Dividers (`×3`)** | Plate 3 | $86.32 \times 155.60 \times 1.68\text{ mm}$ | **Warm Travertine / Ivory** | `468` | `16.87` | **`0` (PASS)** |
| **Asm** | **Full 6-Body Docked Assembly** | *(All)* | $237.85 \times 163.10 \times 108.00\text{ mm}$ | *(Multi-Part)* | `32,704` | `760.80` | **`0` (PASS)** |

---

## 3. Parametric Design Variables & Maker's Mark

| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `W_TOT × D_TOT` | `236.0 × 160.0 mm` | Single-plate Bambu A1 fit (`256 × 256 mm` bed) with `>= 18 mm` margin |
| `LAP_Y0..LAP_Y1` | `19.00 mm` clear | Front-facing vertical clamshell slot with open ends above `Z = 28 mm` for 13"–16" laptops |
| `BOOK_CAVITY` | `229.2 × 38.0 mm` | Full-width bookcase matching laptop stand span; closed left/right end walls + S-wave front dip |
| `PEN_CUPS (×2)` | `38.1 × 89.4 mm` each | Two deep cascade-sloped front cups (`78.5 → 64.0 mm`), holding 10–14 pens & brushes |
| `VAULT_INTERIOR` | `141.4 × 86.8 × 51.4 mm` | Fits Apple 70W / 96W / 140W USB-C power brick + AC plug + coiled 2m MagSafe 3 cord |
| `WALL_4P` / `WALL_5P` | `1.68 mm` / `2.10 mm` | Exact multiples of `0.42 mm` Bambu A1 line width (4–5 solid perimeters) |
| `HINGE_PIN_BORE_D` / `AXIAL_GAP` | `Ø 2.10 mm` teardrop / `0.25 mm/side` | Continuous `1.75 mm` PLA filament-pin barrel hinge (`0°–108°` leftward swing, 0 supports, 1:1 v3.0/v3.1 axis) |
| `LATCH_X` / `SNAP_UNDERCUT` | `+47.50 mm` / `0.65 mm` | Front-right XY-plane horizontal-flex snap-latch (`5.25 mm` clear of `+34 mm` divider track) |
| **Primary Maker's Mark** | `cartouche`, `front`, `24.0 × 0.60 mm` | Flush raised emblem inside recessed stadium badge on smooth upper-front frieze of `multi_cable_tub` |
| **Secondary Maker's Mark** | `subtractive`, `bottom`, `26.0 × 0.40 mm` | Crisp 2-layer debossed signature on flat `Z = 0` underside pier of `zephyr_dock_base` |

---

## 4. Mandatory Post-Mark Kinematic & Collision Verification

Verified via [`build_zephyr.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/build_zephyr.py) **after** applying both Maker's Marks:
1. **Static Seated Assembly (15 Pairwise Checks)**: `0.000000 mm³` interference across all 6 bodies.
2. **Left Book-Cover Lid Hinge Sweep (`0°, 5°, 10°, 15°, 30°, 45°, 60°, 75°, 90°, 105°`)**: `0.000000 mm³` interference against `multi_cable_tub`, `zephyr_dock_base`, and all 3 dividers.
3. **Positive Snap-Latch Retention Test (`@ 1.2°` lid lift)**: `12.197 mm³` active barb-to-lip engagement (`> 5.0 mm³` required — confirms positive mechanical retention against springy cables).
4. **Removable Vault Extraction Sweeps**: `0.000000 mm³` across forward slide (`0 → -80 mm`) AND vertical lift (`+5 → +30 mm`).
5. **Slide-In Divider Extraction Sweep (`0 → +45 mm`)**: `0.000000 mm³` across all 3 track stations (`X = -34, 0, +34 mm`).

---

## 5. Previews & Deliverables
- [3-Plate Bambu Lab A1 Slicer File (`zephyr_laptop_dock_a1_plates.3mf`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/zephyr_laptop_dock_a1_plates.3mf)
- [Bambu A1 3-Plate Contact Sheet (`a1_3mf_plates_sheet.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/previews/a1_3mf_plates_sheet.png)
- [3D Color Studio Render (`studio_render.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/previews/studio_render.png)
- [Full Assembly 4-View Diagnostic (`diagnostic_views.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/previews/diagnostic_views.png)
- [4-Zone Atelier Chassis Diagnostic (`diagnostic_dock_base.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/previews/diagnostic_dock_base.png)
- [Mac-Charger Tambour Vault Tub Diagnostic (`diagnostic_cable_tub.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/previews/diagnostic_cable_tub.png)
- [Sunken Valet-Dish Lid Diagnostic (`diagnostic_cable_lid.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/previews/diagnostic_cable_lid.png)
- [Interchangeable Slide-In Dividers Diagnostic (`diagnostic_dividers.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/previews/diagnostic_dividers.png)

---

## 6. Iteration Log & Learnings
- **2026-12-08 — Iteration 4.0 (`1.75 mm` Filament-Pin Barrel Hinge + XY-Plane Horizontal-Flex Snap-Latch + Retrofit Catch Post)**:
  - **Physical Fit Learning (from printed v3.1 cable box)**: Conical `1.40 mm` hinge nubs combined with `0.60 mm/side` axial gaps left only `0.80 mm` effective pin engagement, allowing the lid to skate in 2D and pop off; additionally, springy coiled cables inside a nearly full box pushed the unlatched flat lid upward.
  - **Hinge Upgrade**: Replaced conical nubs on `multi_cable_tub` and `multi_cable_lid` with a continuous **`Ø 2.10 mm` teardrop-topped horizontal through-bore** (`0.25 mm/side` axial gap, exact `1:1` axis match with v3.0/v3.1 tubs!) assembled with a `54 mm` snippet of `1.75 mm` PLA filament.
  - **Positive Snap-Latch & Anti-Wiggle Registration**: Added a rigid `45°` barbed catch post (`X = +47.5 mm`, clear of the `+34 mm` divider track) on `multi_cable_tub` locking positively (`0.65 mm` mechanical undercut) into a **horizontal XY-plane compliant spring beam + thumb-release pull tab** built into `multi_cable_lid` (bends along continuous XY perimeters — zero layer-line breakage, 0 supports!), plus two `2.3 mm` tapered anti-wiggle rim locator lugs & matching lid underside pockets.
  - **Zero-Reprint Tub Retrofit**: Added `< 1 g` `Retrofit_Snap_Catch_Post` on Plate 2 of [`zephyr_laptop_dock_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/zephyr_laptop_dock_a1_plates.3mf) so already-printed v3.0/v3.1 tubs can be upgraded in 2 minutes (drill `Ø 2.0 mm` through existing hinge ears + superglue retrofit post flush inside front-right rim) and paired directly with the newly printed lid!
- **2026-12-06 — Iteration 3.1 (Fast `.3mf` Slicer Profile Optimization — `zephyr_laptop_dock_a1_plates.3mf`)**:
  - Updated [`export_3mf.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/export_3mf.py) and repacked [`zephyr_laptop_dock_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/zephyr_laptop_dock/zephyr_laptop_dock_a1_plates.3mf) after noticing the default object overrides (`wall_loops=4`, `15% gyroid`, `outer_wall_speed=55 mm/s`) forced `14h / 475g` even under `0.28mm Extra Draft`.
  - Tuned `Zephyr_Dock_Base_Chassis` object overrides to **`wall_loops=2`, `5% gyroid`, `top_shell_layers=5`, `outer_wall_speed=160 mm/s`** (with `0.24mm Draft @BBL A1` project default), keeping `3` walls & `120 mm/s` on the MacBook Cable Vault + Valet Lid for crisp Maker's Mark cartouche & `45°` conical hinge detail.
- **2026-11-30 — Iteration 3.0 (Full-Width Bookcase Gallery + Streamlined Twin Front Pen Cups)**:
  - Removed the rear pen cup and expanded the S-wave Bookcase Gallery to the full `229.2 × 38.0 mm` span matching the laptop stand directly behind it (with closed left & right bookcase end walls and the signature calligraphic S-wave dip preserved).
  - Replaced the 3-cup pen stand with two spacious `38.1 × 89.4 mm` front cascade-sloped cups (`78.5 → 64.0 mm`), keeping the colonnade arch feet, convex tambour reeding, dual Maker's Marks, and 100% backwards-compatibility with Iteration 2.0's `multi_cable_tub`, `multi_cable_lid`, and `cable_dividers`.
  - Verified `0.000000 mm³` interference across all 15 static pairs & 3 kinematic sweeps and `0` non-manifold edges across all 5 STLs (`zephyr_dock_base.stl` trimmed `-19 cm³` down to `587.32 cm³`).
- **2026-11-28 — Iteration 2.0 ("Atelier Tambour & Arch" Complete 4-Zone Redesign + MacBook Charger Vault)**:
  - Reoriented vertical laptop stand `90°` along the back row, added Mid-Century tambour reeding, colonnade arch feet, MacBook charger vault (`145.6 × 91 × 64.5 mm`) with sunken EDC valet-dish lid, and dual Maker's Marks.
- **2026-11-24 — Iteration 1.0 (Initial Sideways "Zephyr Skeletal Crest" Prototype)**:
  - Initial sideways wave-fin laptop dock with side-clipped gullwing cable pod and 10-brush Calla amphitheater.

### Bambu A1 `.3mf` Packaging — 2026-12-08
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `zephyr_laptop_dock_a1_plates.3mf` (3 plates: P1 Ivory dock chassis w/ Tree Slim arch feet, P2 Terracotta vault tub + barrel-hinge snap-latch lid + `< 1 g` glue-on retrofit catch post, P3 Ivory 3× dividers).
