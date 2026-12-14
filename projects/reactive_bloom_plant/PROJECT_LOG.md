# Project Log: BloomCore v2 Modular Reactive Blooming Plant (`reactive_bloom_plant`)

> **Companion Guide**: See [`BOM_AND_SETUP.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/BOM_AND_SETUP.md) for the complete India Bill of Materials (Robu.in / Meckeys / Amazon.in links), `ESP32-C3 SuperMini` wiring map, 90° servo calibration, snap-fit assembly walkthrough, and product sellability roadmap.

## 1. Product Vision, Goal & Platform Architecture
**BloomCore v2** transforms the original single-plant prototype into a **commercial-grade, modular desk-companion hardware platform** designed for Bambu Lab A1 printability, effortless snap-fit assembly, and future SKU expansion across swappable plant toppers, pot shells, and interactive soil props.

### Single-Actuator 4-Way Synchronized Expression (`dz = -5.0 mm` to `+5.0 mm`)
- **Thriving / Goal Satisfied (`dz = +5.0 mm`)**:
  1. **Reactive Kawaii Pot Eyes (`eye_slider` + `eye_faceplate`)**: Rise inside beveled eye sockets to show bright happy **`^ w ^`** arches.
  2. **Lotus v2 Topper (`3x petal_inner` + `3x petal_outer` + `stamen_crown`)**: Blooms smoothly outward ($67.7^\circ$ total sweep, $+34.5^\circ$ open) around a warm-glowing `WS2812B` NeoPixel stamen crown.
  3. **Concealed Cradling Stem Leaves (`leaf_slider` + `2x stem_leaf`)**: Perk upward ($+47.5^\circ$ tip posture) around the bloom with **zero visible yellow blocks** (mechanism is 100% hidden inside the sculpted botanical stipule sheath).
  4. **Auxiliary Soil Companion (`baby_sprout`)**: Pops proudly $+10.0\text{ mm}$ out of its mossy burrow.
- **Wilted / Timer Expired / Sleepy (`dz = -5.0 mm`)**:
  - Pot eyelids droop into sleepy **`u w u`** eyes, petals nest into a tight lotus bud ($-33.2^\circ$), cradling leaves wilt downward ($-23.5^\circ$ clearing the toadstool cap), and the baby sprout tucks back into its moss nest.

### Standardized Product-Line Expansion Interfaces ("BloomCore Standard")
1. **Interface 1 — Swappable Plant Topper Bayonet (`Z = 68 mm`)**: $\varnothing 16.10\text{ mm}$ quarter-turn twist-lock stem socket on `soil_lid` + quick-release horizontal T-slot coupler on `bottom_plunger` + central `5V / GND / NeoPixel / I2C` wire duct. Supports future toppers (*Venus Flytrap, Shy Mimosa, TPU Nodding Sunflower, Succulent*) with zero base changes.
2. **Interface 2 — Universal Pot Shell Bore (`Ø85.00 mm`)**: Drop-in `core_cartridge` (`Ø84.10 mm`) fits `pot_base` (Kawaii Mochi Shell) and future minimalist stoneware/terracotta shells (`eye_slider` unclips cleanly from `bottom_plunger`'s front C-jaw).
3. **Interface 3 — Dual Modular Soil Bays**:
   - **Left Input Bay (`Ø18.40 mm`)**: Houses `switch_carrier` (supports **both** a standard `14×14 mm` MX Mechanical Keyswitch *and* a `6×6 mm` tactile button / `TTP223`) topped by a 2-piece bouncy `sensor_toadstool` + 1-click pop-through `toadstool_spots`. Pre-wired for future EC11 rotary encoders or I2C Mini OLED "Garden Signposts" (`GPIO8/GPIO9`).
   - **Right Companion Bay (`Ø10.00 mm` nest / `Ø5.70 mm` bore)**: Drives `baby_sprout` or future peek-a-boo soil companions.
4. **Interface 4 — Slide-In Actuator Sled**: `actuator_sled_sg90` slides into vertical T-slot rails inside `core_cartridge`, allowing a drop-in swap to a silent N20/15mm linear lead-screw stepper sled later without reprinting the cartridge or shell.

---

## 2. Printer & Slicer Profile (Bambu Lab A1)
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, `0.16–0.20 mm` layer height)
- **Zero-AMS Multi-Color Architecture**: Every color accent (`blush_cheek`, `cat_mouth`, `eye_slider`, `eye_faceplate`, `moss_inlay`, `toadstool_spots`) is a separate single-color snap/press-fit part—**zero AMS purge waste**.
- **Key Parametric Clearances**:
  - Multi-color snap/press inlays: `0.16–0.18 mm` radial
  - Universal `core_cartridge` inside `pot_base`: `0.45 mm` radial (`Ø84.10 mm` in `Ø85.00 mm`)
  - Sliding `bottom_plunger` / `stamen_hub` bores: `0.35–0.40 mm` radial
  - C-clip snap knuckles (`stem_leaf` & `petal_inner/outer`): `Ø2.70–2.75 mm` integral shafts snapping through `2.44–2.45 mm` elastic throats into `Ø3.10 mm` bearing bores (**zero hand-cut filament pins!**)

---

## 3. Component Breakdown & Verification Status (22 Unique Parts / 27 Instances)

| # | Part File | Qty | Role | Bounding Box ($X \times Y \times Z\text{ mm}$) | Triangles | Volume ($\text{mm}^3$) | Non-Manifold |
|---|---|---|---|---|---|---|---|
| 1 | [`pot_base.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/pot_base.stl) | 1 | Kawaii Mochi Outer Shell (`Ø85mm` bore, eye windows, USB-C arch, 4 pad recesses) | $106.17 \times 104.35 \times 66.00$ | $239,674$ | $149,023.2$ | `0` |
| 2 | [`eye_slider.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/eye_slider.stl) | 1 | Espresso-Brown Reactive Eye Carrier (`u u` sleepy & `^ ^` happy 3D glyphs) | $43.11 \times 7.15 \times 27.00$ | $5,012$ | $1,361.0$ | `0` |
| 3 | [`eye_faceplate.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/eye_faceplate.stl) | 1 | Matte-Peach Stencil Mask on `eye_slider` | $43.61 \times 6.23 \times 26.00$ | $5,896$ | $786.6$ | `0` |
| 4 | [`blush_cheek.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/blush_cheek.stl) | 2 | Symmetric Snap-In Rosy Cheek Pill Inlay (fits Left & Right) | $10.65 \times 7.12 \times 7.67$ | $576$ | $192.4$ | `0` |
| 5 | [`cat_mouth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/cat_mouth.stl) | 1 | Symmetric Snap-In `w` Cat Smile + Button Nose Inlay | $13.90 \times 4.60 \times 6.51$ | $23,072$ | $185.5$ | `0` |
| 6 | [`core_cartridge.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/core_cartridge.stl) | 1 | Universal Drop-In Core (`ESP32-C3 SuperMini` cradle, 2 ballast cups, sled T-rail) | $84.10 \times 84.10 \times 52.20$ | $2,196$ | $52,190.2$ | `0` |
| 7 | [`actuator_sled_sg90.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/actuator_sled_sg90.stl) | 1 | Removable Slide-In SG90/MG90S Servo Mount with Screw Pillars | $23.45 \times 28.35 \times 37.00$ | $392$ | $10,830.6$ | `0` |
| 8 | [`soil_lid.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/soil_lid.stl) | 1 | Billowy Soil Plate (`Ø16mm` Twist-Lock Bayonet, Sensor & Sprout Bays, Guide) | $90.90 \times 88.90 \times 37.38$ | $48,634$ | $48,481.0$ | `0` |
| 9 | [`moss_inlay.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/moss_inlay.stl) | 1 | Snap-In Meadow-Green Moss Cushion Ring | $44.36 \times 29.56 \times 4.63$ | $32,074$ | $2,432.5$ | `0` |
| 10 | [`switch_carrier.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/switch_carrier.stl) | 1 | Universal Switch Adapter (`14×14mm` MX Keyswitch + `6×6mm` Tactile Pocket) | $20.70 \times 20.70 \times 10.20$ | $748$ | $1,196.0$ | `0` |
| 11 | [`sensor_toadstool.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/sensor_toadstool.stl) | 1 | Red Toadstool Cap Shell with 7 Vertical Polka-Dot Apertures | $27.72 \times 27.72 \times 12.81$ | $57,420$ | $1,795.0$ | `0` |
| 12 | [`toadstool_spots.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/toadstool_spots.stl) | 1 | 1-Piece Cream Stem + Inner Spider + 7 Pop-Through Spots + MX Cross Socket | $21.70 \times 21.70 \times 18.15$ | $8,852$ | $3,481.7$ | `0` |
| 13 | [`bottom_plunger.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/bottom_plunger.stl) | 1 | Linear Plunger (Scotch-Yoke Tower, T-Slot Coupler, C-Jaw Eye Clip, Sprout Arm) | $29.20 \times 45.75 \times 35.20$ | $968$ | $4,195.0$ | `0` |
| 14 | [`pushrod.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/pushrod.stl) | 1 | Flat-Printed Rigid PETG Beam (`3.2×3.2mm` shaft + Indexed T-Collars, zero glue) | $5.40 \times 3.20 \times 86.25$ | $180$ | $925.0$ | `0` |
| 15 | [`baby_sprout.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/baby_sprout.stl) | 1 | Pop-Up 2-Leaf Kawaii Sprout with Central Heart Bud | $21.33 \times 7.99 \times 40.67$ | $25,902$ | $996.7$ | `0` |
| 16 | [`flower_stem.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/flower_stem.stl) | 1 | Compact Stem (`82.3mm`, Twist-Lock Base, Concealing Stipule, 6 C-Clip Calyx) | $44.93 \times 53.20 \times 82.33$ | $117,768$ | $15,995.6$ | `0` |
| 17 | [`leaf_slider.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/leaf_slider.stl) | 1 | Internal Pushrod-Mounted Leaf Cam Slider (100% hidden inside stipule!) | $28.20 \times 7.70 \times 5.10$ | $214$ | $336.4$ | `0` |
| 18 | [`stem_leaf.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/stem_leaf.stl) | 2 | Wide Cradling Botanical Leaf with Integral `Ø2.70mm` C-Clip Snap Pivot | $49.44 \times 24.42 \times 15.40$ | $43,662$ | $1,518.1$ | `0` |
| 19 | [`stamen_hub.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/stamen_hub.stl) | 1 | Lower Guided Umbrella Cam Hub with 6 Open-Top Radial Grooves | $19.02 \times 19.90 \times 16.25$ | $1,350$ | $1,184.9$ | `0` |
| 20 | [`stamen_crown.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/stamen_crown.stl) | 1 | Snap-On Translucent Golden Nectar Cap + Skirt + `WS2812B` LED Pocket | $19.33 \times 19.60 \times 14.13$ | $30,982$ | $1,440.0$ | `0` |
| 21 | [`petal_inner.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/petal_inner.stl) | 3 | Inner Cupped Lotus Petal (`0°, 120°, 240°`) with `Ø2.75mm` C-Clip Knuckle | $31.60 \times 23.53 \times 42.30$ | $49,260$ | $1,182.9$ | `0` |
| 22 | [`petal_outer.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant/petal_outer.stl) | 3 | Outer Staggered Lotus Petal (`60°, 180°, 300°`) with `Ø2.75mm` C-Clip Knuckle | $34.00 \times 28.78 \times 44.05$ | $61,286$ | $1,488.5$ | `0` |

---

## 4. Single-Color Bambu Lab A1 Print Plate Guide (Zero AMS Required)

| Plate / Color | Parts to Slice Together | Recommended Material | Print Orientation & Support Notes |
|---|---|---|---|
| **Plate 1 — Matte Peach** | `1x pot_base`, `1x eye_faceplate` | Matte Peach / Terracotta Cream PLA (optional `0.15mm` Fuzzy Skin on exterior) | Flat on $Z=0$ / upright bottom edge; **zero supports needed** |
| **Plate 2 — Espresso Brown** | `1x soil_lid`, `1x eye_slider`, `1x cat_mouth` | Matte Dark Espresso Brown PLA | Tree supports (build plate only) under `soil_lid` center guide |
| **Plate 3 — Botanical Greens** | `1x flower_stem`, `2x stem_leaf`, `1x baby_sprout`, `1x moss_inlay` | Matte Meadow / Spring Green PLA | Minimal tree supports under sepal tips & leaf blades |
| **Plate 4 — Structural PETG / Gold** | `1x core_cartridge`, `1x actuator_sled_sg90`, `1x bottom_plunger`, `1x pushrod`, `1x leaf_slider`, `1x switch_carrier`, `1x stamen_hub` | Tough PETG (lay `pushrod` **flat on its $3.2\text{ mm}$ side**!) | Flat primary faces; minimal support under plunger arms |
| **Plate 5 — Translucent Gold & White** | `1x stamen_crown` (Warm Yellow/Gold), `1x toadstool_spots` (Cream/White) | Translucent Warm Gold PLA + Matte Cream PLA | Flat bottom faces; **zero supports** |
| **Plate 6 — Blossom & Accents** | `3x petal_inner`, `3x petal_outer`, `2x blush_cheek`, `1x sensor_toadstool` | Matte Blush Pink / Sakura Coral + Berry Red PLA | Print cheeks & cap flat; petals at $45^\circ$ with brim |

---

## 5. Iteration Log & Learnings
- **2026-10-16 to 2026-10-29 — Prototype v1**:
  - Built initial 16-part concept driven by a NodeMCU (ESP8266) and $1.75\text{ mm}$ raw filament Bowden core (`245 mm` tall).
- **2026-11-24 — Product v2 ("BloomCore" Modular Ecosystem Redesign)**:
  - **Product & Industrial Design**: Lowered total height ~26% (`~180 mm` compact plush proportions), eliminated all exposed yellow blocks by enclosing `leaf_slider` inside a sculpted botanical stipule sheath, and coupled a synchronized **`u w u` $\leftrightarrow$ `^ w ^` reactive eye slider** to the front of `bottom_plunger`.
  - **Mechanical Reliability Fixes**:
    - Replaced v1's unverified dogbone link with a **Scotch-Yoke tower** on `bottom_plunger` driven by an $R = 14.50\text{ mm}$ SG90 horn ($\pm 20.17^\circ \rightarrow \pm 5.0\text{ mm}$), verified against a full 3D rotating SG90 + horn CAD model (`0.0000 mm³` interference).
    - Replaced slipping/curling raw filament and glue bores with a **flat-printed `3.2×3.2 mm` PETG `pushrod`** featuring indexed T-collars (zero glue, calibrated timing, disassembles in seconds).
    - Eliminated all 9 cut-filament pins and v1's "ship in a bottle" stamen assembly by introducing **$\varnothing 2.75\text{ mm}$ C-clip snap knuckles** and a 2-piece **`stamen_hub` (open-top U-grooves) + `stamen_crown` (snap cap + `WS2812B` LED pocket)**.
    - Converted all vertex-painted colors into **separate single-color snap-in parts** (`blush_cheek`, `cat_mouth`, `eye_faceplate`, `moss_inlay`, and a 1-piece pop-through `toadstool_spots` spider insert).
  - **Collision Simulation Learnings**:
    - Caught and resolved 4 real physical interferences before printing: (1) `0.20 mm³` overlap between `actuator_sled_sg90` and the `ESP32-C3 SuperMini` rail; (2) `eye_slider` drive-lug grip converted to a bi-directional C-jaw; (3) mid-stem leaf lever adjusted ($L = 8.60\text{ mm}$, $+19^\circ$ posture) so wilted leaves clear `sensor_toadstool` (`183 mm³` $\rightarrow$ `0.0000 mm³`) and perked leaves clear `petal_outer_180` (`0.58 mm³` $\rightarrow$ `0.0000 mm³`); (4) widened `stamen_crown` inner swan-neck notches (`0.018 mm³` $\rightarrow$ `0.0000 mm³`).
  - **Firmware & Web Companion (`firmware/reactive_bloom.ino`)**:
    - Upgraded to `ESP32-C3 SuperMini` USB-C pinout with exact inverse-sine Scotch-Yoke linearization, standalone multi-click toadstool rituals (`1x` feed/start, `2x` cycle timer preset, `hold` sleep), discrete silent-detach wilting steps, selectable **Plant Personality Profiles** (*Graceful Lotus, Snappy Flytrap, Shy Mimosa*), I2C expansion bus, and an embedded mobile Web UI (`http://bloom.local`).

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `reactive_bloom_plant_a1_plates.3mf` (6 Zero-AMS color plates (all 22 unique parts / 28 instances re-oriented flat on Z=0 incl. flat pushrod)).

### Bambu A1 `.3mf` Fast Sanity Plate & Orientation Upgrade — 2026-12-14
- Rebuilt [`export_3mf.py`](export_3mf.py) and [`reactive_bloom_plant_a1_plates.3mf`](reactive_bloom_plant_a1_plates.3mf) (+ contact sheet [`previews/a1_3mf_plates_sheet.png`](previews/a1_3mf_plates_sheet.png)): **7 plates, 30 unique meshes, 36 instances, `12.12 MiB`**, min margin `17.3 mm`, min gap `12.0 mm`, `0` fake `.gcode`.
- **Added Plate 1 (`P1_FAST_SANITY_TEST_PETG`)**: Single-spool PETG/Tough-PLA fast sanity test (~60–75 min, zero electronics) bundling `1× flower_stem`, `1× pushrod` (flat), `1× leaf_slider`, `1× stem_leaf`, `1× stamen_hub` (inverted, 0 supports), `1× stamen_crown`, `1× petal_inner`, and `1× petal_outer` to verify pushrod glide, concealed leaf linkage, C-clip snaps, and hand-driven `67.7°` bloom sweep first.
- **Orientation & Adhesion Fixes (Plates 2–7)**: Aligned `blush_cheek` and `cat_mouth` mathematically onto their planar back faces (`Z = 0`, zero supports), laid `baby_sprout` and `pushrod` flat for stem/beam strength, inverted `stamen_hub` (`0` supports), added bedslinger brims on tall/narrow parts (`flower_stem`, `soil_lid`, `bottom_plunger`, `stamen_crown`, petals, leaves, upright eye strips), and enabled build-plate-only slim tree support inside `sensor_toadstool`.

### Forensic Single-Solid, Slicer Overhang & Plate 1 Speed Fixes — 2026-12-14
- **Triggered by Bambu Studio slicing check** on Plate 1 (`Sanity_Leaf_Slider` floating-region warning, `Sanity_Flower_Stem` `"On build plate only"` warning, `3h 26m` print time). Ran a full connected-shell, manifold, multi-pose Boolean, and oriented overhang/self-occlusion audit across **all 22 STLs and 30 `.3mf` meshes** and fixed every real CAD & slicer defect found:
  1. **`leaf_slider` (`build_step4_stem_and_leaves.py`)**: Fixed 3 disconnected shells (severed cheeks) and floating open-ended cam forks by replacing them with a single 180°-Z symmetric solid featuring **closed `4.40 × 2.75 mm` bridged cam windows** (`1.20 mm` outer posts, **zero supports**) and strengthened the center pushrod U-slot cheeks from `0.47 mm` to **`1.17 mm`** (tuning `X_LEAF_PIVOT = 4.55`, `L_LEAF_LEVER = 8.45`, `+20°` leaf bias; `stem_leaf` cam pin now extends on the driven side only).
  2. **`flower_stem` (`build_step4_stem_and_leaves.py`)**: Fixed 5 disconnected shells (2 detached rear stipule ears + 2 voxel sepal specks + vanished floating `rear_piv_boss`) and eliminated the `142.6 mm²` self-occluded chamber roof (`"On build plate only"` warning). Unified the stipule cavity and both 45° side-exit windows into one clean symmetric Boolean cut with an `ensure_manifold` pass before cutting, steepened the internal gable roof (`Z = 108.0 -> 120.2 mm`, ~45° self-supporting), and rooted `rear_piv_boss` into the lower stem via a 45° self-supporting corbel (`94` verts in socket + `273` root verts, `1` solid).
  3. **`soil_lid` (`build_step2_soil_and_toadstool.py`)**: Fixed 2 disconnected shells (bayonet socket `st_cut` had severed `p_guide` with a `4.65 mm` air gap) by building the plunger guide + 45° flared collar (`R = 7.60 -> 11.80 mm`) as one clean revolved solid, stopping `st_cut`/`bay_lock` at `Z = 60.80 mm`, capping `slot_px` at `Z = 54.8 mm`, and adding a **45° chamfer roof** on `bay_lock` (`Z = 63.80 -> 65.55 mm`) so self-occluded overhang dropped from `82.4 mm²` to **`0.0 mm²`**.
  4. **`core_cartridge` (`build_step2_soil_and_toadstool.py`)**: Fixed 3 disconnected shells by sinking both ballast washer cup outer walls `1.0 mm` into the cartridge floor (`Z = 6.92..19.42 mm`) so Exact Boolean merges them into `1` solid.
  5. **Slicer Orientation & Support Fixes (`export_3mf.py`)**: Rotated `Actuator_Sled_SG90` `+90° X` (servo pocket facing up, `0.0 mm²` self-occlusion down from `323.4 mm²`), enabled `TREE_SLIM_PLATE_ONLY` on `Switch_Carrier` (`80.7 mm²` horizontal outer rim) and `Toadstool_Spots` (`215.0 mm²` `79.4°` spider flare + `4 mm` brim), and added a `4 mm` brim to `Baby_Sprout_Flat`.
  6. **Plate 1 Speed Optimization (`export_3mf.py`)**: Replaced the `55 mm/s` outer wall / `0.16 mm` aesthetic defaults on `Sanity_*` parts with fast functional test overrides (`0.20 mm` layers, `180 mm/s` outer walls, `250 mm/s` inner walls, `2` walls / `10%` infill; keeping `4` walls + `100%` infill on `Sanity_Pushrod_Flat` and `3` walls on `Sanity_Leaf_Slider`).
- **Verification**: All **22/22 individual STLs = `1` single solid, `0` non-manifold/open/flipped edges**; all static & 5-pose full-plant Boolean collision checks (Steps 2–6) = **`0.0000 mm³`**; regenerated [`reactive_bloom_plant_a1_plates.3mf`](reactive_bloom_plant_a1_plates.3mf) (`12.06 MiB`, 7 plates, 30 unique meshes, 36 instances, min margin `17.4 mm`, min gap `12.0 mm`) and visually verified [`previews/diagnostic_views.png`](previews/diagnostic_views.png), [`previews/part4_stem_and_leaves_views.png`](previews/part4_stem_and_leaves_views.png), and [`previews/a1_3mf_plates_sheet.png`](previews/a1_3mf_plates_sheet.png).
