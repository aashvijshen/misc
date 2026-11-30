# Project: Flagship 100-Day Sakura Vipaka Bonsai Ritual Sculpture (`vipaka`)

## 1. Goal & Requirements
- **Brand & Meaning**: Renamed from `habit_tree` to **Vipaka** (*Sanskrit: ripening / organic growth of intentional daily actions*; legacy `tools/habitree` deleted). Engineered as an heirloom-cute, museum-grade **100-Day Multi-Habit Sakura Bonsai Ritual Sculpture** with **100% glue-free snap assembly** and **reusable 3-rib tactile blossoms**.
- **Locked Flagship Architecture (v3.3 — Option C *Suiban & Geta* + 1-Piece Clouds + Tightened 3-Rib Fit)**:
  - **Option C Chiseled-Slate Zen *Suiban* on Arched *Geta* Runners + Maker's Mark (`Plate 1` — `pot_base.stl`, `0` Supports)**:
    - Replaces the previous rounded oval tray ("bathtub" silhouette) with a crisp **`145.4 × 101.9 × 22.8 mm` rectangular Kyoto temple stone *Suiban*** featuring 3 stepped *Nomi-bori* split-slate wall bands (`<= 39°` slope), a smooth honed top gallery rim, a `41.5°` dark shadow undercut (`OH50 = 0.5%`, `OH60 = 0.1%`), and twin recessed arched ***Geta* trestle runners** (`X = ±38.5 mm`).
    - Houses a **`~148 cm³` 4-Quadrant Multi-Habit Bento Vault (`~370` blossoms = `~92` per quadrant)** with `1.85 mm` cross-divider ribs, rear Poka-Yoke alignment key lug, and a recessed `Z = 0` subtractive **Maker's Mark** (`tools/maker_mark.py`, `26.0 mm` width, `0.45 mm` depth).
  - **Synced Rectangular Velvet Kyoto Moss Lid + Sleeping Kitsune Sanctuary (`Plates 2 & 3`, `0` Supports)**:
    - `moss_lid.stl` (`Plate 2`) fills the rectangular *Suiban* gallery shelf (`0.45 mm` radial clearance + rear Poka-Yoke key notch) with pillowy moss mounds extending into all 4 corners.
    - `garden_stones.stl` (`Plate 3`) combines a weathered *Suiseki* rock, hollowed ***Tsukubai* 7-day blossom staging dish**, and `0.15 mm`-voxel **Curled Sleeping Shrine Kitsune** (ready for single-color printing and optional post-print acrylic painting).
  - **S-Zig-Zagging *Moyogi* Trunk + `6.35 mm` 1-Piece Hex Tenons (`Plate 4` — `bonsai_trunk.stl`, `0` Supports)**:
    - Bold crooked S-curve central trunk (`<= 43.9°` overhang, `0` supports) with 8 gnarled *nebari* roots, pure `0°` vertical collar entries (`r <= 4.55 mm` — zero exposed wooden spurs), and `6.35 mm` hexagonal `WoodTenon`s (`8.84 mm³` solid hex anti-rotation lock on every cloud).
  - **6 Seamless One-Piece Billowing Clouds (`Plate 5` — `plate5_canopy_pads.stl`, Tree Supports `On build plate only`)**:
    - Eliminates 2-half clamshells, `16` biscuit splines, and glue (`28` parts → **`6` one-piece clouds** packed in **`185.8 × 97.3 × 22.3 mm`**, saving `~25 g` of filament and cutting assembly time to `~5 min`!).
    - Each cloud grounds its sleek central `r = 5.45 mm` branch-collar hub flat at `Z = 0.00 mm` on the PEI bed (engraved with `1..6` hidden hemispherical ID pips) while undulating outer underside lobes hover at `Z = +1.70..+5.0 mm` for clean `Top Z = 0.24–0.26 mm` tree-support release.
    - Features `100` crater-free 3-sepal *Gaku* spring buds and botanical *Umbel* cheek clusters cascading down to `64.2°` (`<= 65.0°`).
  - **Tightened 3-Rib Reusable Sakura Blossoms (`Plate 6` — `plate6_100_blossoms.stl`, `0` Supports)**:
    - Upgraded from physical test-print feedback: all 4 flower morphologies (`25×` Buds, `45×` *Somei-Yoshino*, `25×` *Yaezakura*, `5×` *Mankai* Crowns) now use a `Ø3.12 mm` core stem with **3 slicer-resolvable `0.11 mm` longitudinal friction ribs (`Ø3.34 mm` outer crest over `2.30 mm` / `12` layers)** paired with **`CLR_FLOWER_RAD = 0.050 mm`** nominal bore clearance so flowers grip snugly at `65°` without plopping out yet pull out smoothly across 100-day resets.

---

## 2. Printer & Slicer Profile (Bambu Lab A1 — `0.40 mm` Nozzle, `0.42 mm` Line Width)

- **Plates 1, 2, 3, 4, 6 (`100%` Zero-Support)**:
  - `0.20 mm` Standard profile, **Supports = OFF**, Textured PEI plate (`Zero-AMS` 1 color per plate).
  - Optional **Fuzzy Skin** (`Contour`, `0.25 mm` distance, `0.18 mm` thickness) on `Plate 2` (`moss_lid`).
- **Plate 5 (`plate5_canopy_pads.stl`) & `test_cloud.stl` (1-Piece Billowing Clouds — Tree Supports ON)**:
  - **Enable Support**: `ON` → **Type**: `Tree (Auto)` (`Tree Slim` / `Organic`)
  - **`[x] On build plate only`**: **`ENABLED` (Critical!)** — Supports grow *only* from the PEI plate to the cloud underside billows and **never** enter the `48°–65°` side flower bores (whose `42°` micro-crowned arches self-bridge cleanly).
  - **Top Z distance**: `0.24 mm` – `0.26 mm` (`3` Top interface layers, `0.0 mm` concentric interface spacing) for effortless snap-off on the shadowed underside.
  - **Infill**: `12–15%` Gyroid or Lightning + **Adaptive Layer Height** for smooth upper domes.

---

## 3. Single-File Deliverable & Bambu A1 Plate Breakdown (Iteration 3.3 — Sakura Vipaka)

- **Single All-In-One Bambu Studio Project**: **`sakura_vipaka_a1_plates.3mf`** (`29.59 MiB` compressed — open **1 file** in Bambu Studio and pick any of the **7 pre-arranged plates** arranged on Bambu Studio's 3-column $N \times N$ grid with `34/34` globally unique mesh/wrapper IDs; `previews/a1_3mf_plates_sheet.png`).
- **Full Assembled Reference**: `model.FCStd`, `model.stl`, `previews/diagnostic_views.png`, and `previews/kitsune_macro_closeup.png` (22 redundant standalone part/plate STLs & per-part `.FCStd` files removed).

| Plate in `sakura_vipaka_a1_plates.3mf` | Bambu Grid Origin (`X, Y mm`) | Objects on Plate | Footprint (`X × Y × Z mm`) | Unique Meshes / Instances | Overhang (`OH50` / `OH60`) | Est. Mass | Pre-Configured Support Mode |
| :--- | :---: | :--- | :---: | :---: | :---: | ---: | :---: |
| **Plate 1: Suiban Bento Pot** | `(0.0, 0.0)` | `Suiban_Bento_Pot` *(with `Z=0` Maker's Mark)* | `145.4 × 101.9 × 22.8` | `1 / 1` | `0.5%` / `0.1%` (**PASS**) | `~70.0 g` | **None (0 Supports)** |
| **Plate 2: Kyoto Moss Lid** | `(307.2, 0.0)` | `Kyoto_Velvet_Moss_Lid` *(0.20mm snug root & stone pockets)* | `134.8 × 91.2 × 12.7` | `1 / 1` | `0.8%` / `0.7%` (**PASS**) | `~47.5 g` | **None (0 Supports)** |
| **Plate 3: Kitsune Sanctuary** | `(614.4, 0.0)` | `Kitsune_Sanctuary` *(Netsuke Kitsune + Vertical Seating Collar + Suiseki)* | `48.8 × 39.6 × 18.5` | `1 / 1` | `0.84%` / `0.10%` (**PASS**) | `~6.2 g` | **None (0 Supports)** |
| **Plate 4: Moyogi S-Trunk** | `(0.0, -307.2)` | `Moyogi_Bonsai_Trunk` | `79.1 × 60.3 × 125.7` | `1 / 1` | `0.6%` / `0.3%` (**PASS**) | `~20.0 g` | **None (0 Supports)** |
| **Plate 5: 6× Foliage Clouds** | `(307.2, -307.2)` | `Cloud_1` (`18`)..`Cloud_6` (`19`) *(100/100 Ø27–31mm finger-open!)* | `186.4 × 98.8 × 22.5` | `6 / 6` | *(1-pc cloud belly)* | `~64.5 g` | **Tree (`On Build Plate Only`, `Top Z=0.25`)** |
| **Plate 6: 100× 3-Rib Blossoms** | `(614.4, -307.2)` | `25` Buds + `45` Classic + `25` Yaezakura + `5` Crowns | `138.6 × 137.6 × 5.6` | `4 / 100` | `0.0%` / `0.0%` (**PASS**) | `~12.7 g` | **None (0 Supports)** |
| **Plate 7: Quick-Fit Test Kit** | `(0.0, -614.4)` | `QuickTest_Cloud_12Socket` + `Branch_Stub` + `Netsuke_Kitsune` + `8×` Blooms | `157.9 × 77.8 × 29.4` | `3 + 4 / 11` | *(1-pc test cloud)* | `~28.0 g` | **Tree (`On Build Plate Only` on cloud only)** |

---

## 4. Programmatic 3D Manifold, Maker's Mark, Kinematic & Exact Boolean Verification

| Verification Check | Measured Result | Status |
| :--- | ---: | :---: |
| Watertight 2-Manifold Audit (`bmesh` + FreeCAD `Mesh.isSolid()`, all parts & all 7 plates) | `0` non-manifold edges, `Z_min = 0.0000 mm` | **PASS** |
| Maker's Mark (`tools/maker_mark.py` subtractive `26.0 × 0.45 mm` on `pot_base` `Z=0` plinth) | `0` non-manifold edges, `PASS --strict` | **PASS** |
| Kinematic `-Z` 1-Piece Cloud Drop-In Simulation (`dz = 0.0, 2.0, 4.0, 6.5, 9.0 mm`) | `0.000000 mm³` collision across all 6 clouds | **PASS** |
| Open-Sky Canopy Roof Shading Audit (`Pad 1..6`, target `<= 7.0%`) | `0.6%, 1.7%, 3.1%, 2.7%, 0.7%, 0.0%` | **PASS** |
| Tightened 3-Rib Clustered Cheek Socket Audit (`100 / 100` sockets, `<= 65.0°` max tilt) | `max_cheek_tilt = 64.2°`, `min_bottom_lip = 2.25 mm`, `min_petal_d = 9.87 mm` | **PASS** |
| 100 Clustered Lifecycle Blossoms Pairwise Exact Boolean Check (`4,950` pairs) | `0.000000 mm³` | **PASS** |
| All 9 Core Assembly Pairs (`pot_base`, `moss_lid`, `garden_stones`, `bonsai_trunk`, `canopy_pads`, `100_blossoms`) | **`0.000000 mm³` across all 9 pairs** | **PASS** |
| Mechanical Hex Anti-Rotation Lock (`30°` Twist: `Pad 1..6` / `TrunkBase`) | `8.84 mm³` / `900+ mm³` solid hex interference | **PASS** |
| 12-Socket (`10°/30°/48°/65°` × `0.02/0.05/0.08 mm`) 1-Piece Cloud Coupon (`build_quick_test.py`) | `0.000000 mm³` across all 12 simultaneous angles & `Z=0` plate | **PASS** |

---

## 5. Current Status
- **Current Phase**: **Iteration 3.3 Complete & Verified (`projects/vipaka/`) + Tightened 3-Rib 1-Piece Cloud Coupon (`build_quick_test.py`)**.
- **Next Optional Phase**:
  1. Print `plates/plate_quick_fit_test.stl` (`~27.6 g`, with `Tree Auto` + `[x] On build plate only` + `Top Z = 0.24–0.26 mm`) to confirm your favorite snug column among `0.02 mm` (1 pip), `0.05 mm` (2 pips — flagship default), and `0.08 mm` (3 pips) and verify tree-support peel quality on the 1-piece cloud underside.
  2. Propagate the locked v3.3 architecture to the seasonal variants (`variants/summer_yuzu`, `variants/autumn_maple`, `variants/winter_pine`).

---

## 6. Iteration Log & Learnings

### Iteration 3.3.2 - 2026-11-28 (100/100 Finger-Pinch Reachable Canopy & Trench-Free `0.20 mm` Smooth-Wall Moss Pockets)
- **Ergonomic & Fit Audit Findings Resolved**:
  - **24/100 Difficult Interior Holes**: Auditing all 100 sockets against a finite-radius human two-finger pinch cylinder (`Ø24–30 mm` out to `55 mm` along `n_sock`) revealed 24 blocked holes tucked into the inner shadow ring facing the trunk/higher clouds (down to `0.4 mm` radial clearance).
  - **Moss-Lid Root & Stone Trenches**: Cutting `moss_lid` from smooth `core_trunk` at `0.48 mm` and sweeping sloping roots/stones vertically through taller moss pillows left `2.03 mm` median (`4.38 mm` p90) canyons around the 8 *nebari* roots and a visible moat around the stone rim.
- **Changes Made & Verified**:
  - **True 3D Finger-Pinch Cylinder Solver (`0` Difficult Holes)**: Upgraded `build_canopy_pads_and_mounts()` to enforce a finite-radius pinch corridor (`Ø31 mm` EASY primary / `Ø27 mm` GOOD secondary) + overhead `+Z` cylinder clearance against all 5 neighboring clouds and trunk, and rebalanced cloud counts to unobstructed dome area (`[18, 16, 13, 17, 17, 19] = 100`). Post-fix audit: **`94` EASY (`≥ Ø30.6 mm`) + `6` GOOD (`Ø27.2–29.6 mm`) + `0` DIFFICULT**, `100/100` clear overhead (`90 mm`) and `0` direct axis hits.
  - **Trench-Free `0.20 mm` Smooth-Wall Moss Pockets**: Moved `build_moss_lid()` after `build_woodcarved_bonsai_trunk()` so both pockets cut directly from the final fluted trunk & stones at `0.20 mm`, added a pure-vertical lower seating collar on `garden_stones`, graded the moss organically around both aprons, and tightened pot-to-moss rim fit (`0.52 mm` → `0.37 mm` radial). Post-fix audit: tree root wall gap **`0.26 mm` median**, stone rim gap **`0.22 mm` median**, **`0.000000 mm³` kinematic `-Z` drop-in interference** (`dz = 0..10 mm`).

### Iteration 3.3.1 - 2026-11-28 (Netsuke-Grade Sleeping Kitsune Sculpt, Layered Kurama *Suiseki* Rock & Bambu Studio 3-Column `.3mf` Plate Grid)
- **User Inspection Findings Addressed**:
  - **Bambu Studio `.3mf` Multi-Plate Grid**: Bambu Studio's `PartPlateList` arranges $M$ plates in an $N \times N$ square grid (`cols = ceil(sqrt(M))` = `3` columns for `7` plates, stride `307.2 mm`). Using `4` columns had placed Plate 4 (Trunk) off-plate at `(921.6, 0)` and shifted Plates 5–7 onto Bambu Studio's Plates 4–6, leaving Plate 7 empty.
  - **Kitsune Detail Fidelity**: The previous Kitsune used 5 overlapping tail spheres ("garlic-clove" lobes) that partially buried the snout, straight-cone ears, shallow washed-out eye grooves, and a low-poly `subdivisions=2` backdrop rock.
- **Changes Made & Verified**:
  - **Netsuke-Grade Sleeping Kitsune (`20.2 × 18.8 × 15.3 mm`, `OH50 = 0.84%`, `OH60 = 0.10%`, `0` Supports)**: Rebuilt with a continuous $C^\infty$ swept fluted brush tail cradling the chin as a pillow, smooth curled torso, ivory-smooth `subdiv=5` cranium, swept two-tier flared cheek ruffs, tapered fox muzzle & button nose, organic curved concave leaf ears, tucked paws with toe grooves, and **BVH surface-snapped crescent sleeping eyes** + smile cleft carved at `0.10 mm` voxel resolution (`336,404` tris Sanctuary, `212,264` tris Quick-Test Kitsune; `0` non-manifold edges, `0.000000 mm³` collision across all 9 assembly pairs).
  - **Refined Kurama Slate *Suiseki* Rock**: Upgraded backdrop stone to `subdivisions=4` layered horizontal slate strata (`0.24 mm` voxel) matching the Option C *Suiban* pot.
  - **Exact 3-Column Bambu Studio `.3mf` Layout & Verification**: Updated `export_vipaka_3mf.py` to `cols = ceil(sqrt(num_plates))` (`P1..P3` Row 0, `P4..P6` Row 1, `P7` Row 2) with strict world-coordinate & `34/34` globally unique ID assertions (`sakura_vipaka_a1_plates.3mf` = `29.12 MiB`).

### Iteration 3.3 - 2026-11-27 (Physical Coupon Calibration: Tightened 3-Rib Flower Pegs, 1-Piece Billowing Clouds & Option C Chiseled-Slate *Suiban* on *Geta* Runners)
- **Physical Print Findings Addressed**:
  - **v3.2 Fit Feedback**: On the physical Bambu A1 test print, `0.12 / 0.15 / 0.18 mm` radial clearances with a `0.04 mm` (`3`-layer) bump allowed flowers to plop out easily (`~0.30 mm` effective diametral play after small-pin PLA cooling shrinkage & slicer contour smoothing).
  - **Product Feedback**: The white rounded-oval pot with rolled lip and 4 splayed corner feet resembled a miniature clawfoot bathtub; user also preferred printing 1-piece foliage clouds with `Top Z`-tuned supports over gluing 2-half clamshells.
- **Changes Made**:
  - **Tightened 3-Rib Tactile Pegs + `0.02 / 0.05 / 0.08 mm` Matrix**: Upgraded all flower stems to a `Ø3.12 mm` shaft carrying **3 slicer-resolvable `0.11 mm` longitudinal friction ribs (`Ø3.34 mm` crest over `2.30 mm` / `12` layers)** and shifted coupon columns to `0.02 / 0.05 / 0.08 mm` (flagship set to `0.05 mm`).
  - **1-Piece Billowing Foliage Clouds (`6` Shells on `Plate 5`, `0` Glue)**: Replaced 2-half clamshells and `16` biscuit splines with `6` seamless 1-piece clouds whose `r = 5.45 mm` central bough-collar hubs ground flat at `Z = 0.00 mm` (with `1..6` hidden ID pips) while undulating outer underside lobes hover at `Z >= +1.70 mm` for clean `On build plate only` tree supports—saving `~25 g` of filament and eliminating all glue/biscuit assembly.
  - **Option C Chiseled-Slate *Suiban* on Arched *Geta* Runners + Maker's Mark (`pot_base` + `moss_lid`)**: Replaced the oval bowl with a `145.4 × 101.9 × 22.8 mm` stepped split-slate rectangular *Suiban* (`OH50 = 0.5%`, `OH60 = 0.1%`, `0` supports) featuring twin arched *Geta* trestle runners, a `~148 cm³` (`~370`-blossom) 4-Quadrant Bento Vault, rear Poka-Yoke key lug, subtractive `Z = 0` Maker's Mark, and matching rectangular Kyoto `moss_lid`.

### Iterations 3.0 – 3.2 - 2026-11-25 to 2026-11-26
- **Summary**: Renamed `habit_tree` → `vipaka`, deleted `tools/habitree`, locked Option A Sleeping Kitsune + *Tsukubai* staging dish, S-zig-zagging *Moyogi* trunk with spur-free recessed collars, crater-free 3-sepal *Gaku* buds, cascading `10°–65°` *Umbel* cheek clusters, and 4-Quadrant Multi-Habit Bento Vault.
