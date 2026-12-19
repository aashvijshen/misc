# VanaShila SKU 02 — Colosseum (`PROJECT_LOG.md`)

> **Product Line:** **VanaShila** (*Vana* Forest + *Shila* Stone) — Architectural Living-Moss Ruin Series
> **SKU:** `SKU 02 — Colosseum` (Compact Shelf Edition, `162 × 153 × 82.3 mm` assembled on shared jagged split-basalt *Suiban* tray)
> **Status:** **v3.0 Retail Polish & 4-Wick Funnel Edition — Dual Maker's Marks Applied, 10/10 Watertight, 0 Cantilever Overhangs, 16/16 Post-Mark Exact Booleans = `0.000000 mm³`, Cycles Rendered, Bambu A1 `.3mf` Packed & Full Production/Painting/Shipping Guide Complete — Ready for First Physical Test Print**

---

## 1. Goal & Product Requirements

Build a museum-grade, sellable Roman **Colosseum** botanical ruin in the **VanaShila** Compact Shelf product line faithful down to every architectural detail of the approved `v1` concept render ([colosseum_v1_approved_concept.jpg](previews/concepts/colosseum_v1_approved_concept.jpg)).

- **100% Shared *Suiban* Platform Compatibility:** Drops straight onto the exact same `162.0 × 153.1 mm` Option A jagged split-basalt *Suiban* tray and twin tapered floor lugs (`(±30.0, +12.0)`) from [shared/suiban_platform.py](../shared/suiban_platform.py). Unlocks both a Full Kit SKU and a lower-cost **"Ruin Refill Pack"** for existing SKU 01 owners!
- **Monumental `1.50:1` Elliptical 3-Tier Roman Architecture (`123 mm` major × `106 mm` minor × `~82 mm` peak):**
  - **Ground Tier:** Drop-in 13-arch curved inner ground-floor Roman colonnade (`colosseum_inner_arcade`) with crisp decoupled columns, archivolts, double-stepped coping parapet, and course-stepped broken front ends; flanked by **recessed** weathered Roman red-brick vaulted ruins (`colosseum_arena_plinth`) and a slender architectural broken front colonnade (`shattered_front_colonnade`: `5.2 mm` sculpted broken Roman arches, `4` slender pilastered pier stubs, a subdivided chiseled fallen Roman entablature beam with carved cornice grooves, half-submerged ashlar rubble, and low inner waterline curbstones completely hiding the arena basket & submerged plinth rim).
  - **Grand 2nd-Story Open Roman Arcade:** Wide, sun-drenched **true semicircular Roman arches** framed by laser-crisp engaged classical half-columns, stepped pedestals, flared impost capitals, raised curved stone archivolts with keystones, and bold triple-stepped stringcourse cornices sculpted on **both concave interior and convex exterior faces**.
  - **Monumental Colosseum Attic Wall:** Flat Corinthian pilasters on every `15°` bay on **both faces**, recessed weathered wall panels with hairline ashlar joints & putlog pits, alternating crisp **square Roman Attic windows** (`3.9 × 4.0 mm` with molded sills & headers), `3×` crisp *velarium* mast corbel brackets per bay, weathered ashlar top rim joints, laser-horizontal crowning cornice sliced cleanly by the jagged V-breach & stepped broken Attic shoulders, and **recessed** exposed upper Roman red-brick cores (`brick_core_left_upper` / `brick_core_right_upper`).
- **Consumer-Friendly 4-Wick Funnel Capillary System (`Ø4.0–4.5 mm` Braided Cotton Wicks):**
  - **`2×` Central Oval Arena Wicks (`Ø6.6 mm` shafts):** Feed the low-profile sunken oval `arena_moss_basket` (`h = 5.4 mm`, rim hidden at `World Z = 15.1 mm`, `0.5 mm` above `MAX_WATER_Z = 14.6 mm`).
  - **`2×` Concealed Vertical Pier Wicks (`1` Left @ `135°`, `1` Right @ `45°`):** Rise through wide `Ø6.6 mm` shafts equipped with **flared `Ø9.0 mm` (`31°`) bottom entry funnels** inside `colosseum_outer_shell` for effortless bare-finger threading up into `gallery_basket_left` & `gallery_basket_right` (`World Z = 30.15 mm`, only `15.5 mm` capillary lift above waterline!).
- **Zero-AMS, Zero-Support, Zero-Glue Manufacturing:** 10 modular watertight parts across 3 single-color Bambu Lab A1 plates (`~115–125 g` total filament with lean profile, or `~58–65 g` without the shared tray).

---

## 2. Canonical Source Files & Deliverables

- **Shared Compact Shelf Platform:** [suiban_platform.py](../shared/suiban_platform.py)
- **Parametric CAD Builder & Auditor:** [build_colosseum.py](build_colosseum.py) (Blender 5.0+ headless Python)
- **Bambu Lab A1 `.3mf` Packager:** [export_3mf.py](export_3mf.py) → **[colosseum_a1_plates.3mf](colosseum_a1_plates.3mf)** (`2.30 MiB`, 3 plates, 10 unique meshes, `min margin 17.7 mm`, `min gap 11.0 mm`)
- **Quick Print & Manual Fuzzy Skin Sheet:** **[PRINT_SETTINGS.md](PRINT_SETTINGS.md)**
- **Production, Filament, Painting, Setup & Shipping Guide:** **[PRODUCTION_AND_SETUP_GUIDE.md](PRODUCTION_AND_SETUP_GUIDE.md)**
- **Product-Line Docs:** [README.md](../README.md) | [BOTANICAL_GUIDE.md](../BOTANICAL_GUIDE.md) | [PRINT_AND_SETUP_GUIDE.md](../PRINT_AND_SETUP_GUIDE.md)
- **Visual Previews:**
  - [architectural_dry_hero.png](previews/architectural_dry_hero.png) (honest unplanted 3D print showing sunken arena & 4-wick system)
  - [studio_daylight_hero.png](previews/studio_daylight_hero.png) (living moss arena, elevated 2nd-story moss, trailing creeping fig & dark mirror pool)
  - [craft_closeup.png](previews/craft_closeup.png) (macro decoupled classical orders, recessed red brick, stepped broken ends & chiseled fallen entablature beam)
  - [diagnostic_views.png](previews/diagnostic_views.png) (4-view orthographic & isometric sheet)
  - [a1_3mf_plates_sheet.png](previews/a1_3mf_plates_sheet.png) (3-plate Bambu Lab A1 build-plate layout)
  - Approved concept art: [colosseum_v1_approved_concept.jpg](previews/concepts/colosseum_v1_approved_concept.jpg)

---

## 3. Component Breakdown & Verified Mesh Audit (v3.0)

All 10 parts were audited post-Maker's-Mark via headless Blender `bmesh` checks (`nm = 0` non-manifold edges, `bd = 0` boundary edges, `cantOH = 0.00 mm²` cantilever overhang on all 10 parts; all round arch crowns & square Attic windows bridge cleanly in `<= 5.7 mm` with zero supports).

| # | Part (`parts/*.stl`) | Plate & Material | Print BBox (`X × Y × Z` mm) | Tris | Solid Vol (`cm³`) | Bed Contact (`mm²`) | Max Bridge (`mm`) | Cantilever `>46°` (`mm²`) | Manifold |
| :-: | :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 1 | `suiban_slate_tray` *(+ Maker's Mark)* | P1 — Charcoal Basalt PETG/PLA | `162.04 × 153.13 × 22.37` | `26,592` | `140.87` | `22,944.1` | `1.1` | `0.00` | PASS |
| 2 | `arena_moss_basket` | P1 — Charcoal Basalt PETG/PLA | `71.30 × 54.30 × 5.40` | `1,260` | `6.43` | `2,956.3` | `0.0` | `0.00` | PASS |
| 3 | `gallery_basket_left` | P1 — Charcoal Basalt PETG/PLA | `40.00 × 33.13 × 7.00` | `848` | `1.42` | `410.1` | `0.0` | `0.00` | PASS |
| 4 | `gallery_basket_right` | P1 — Charcoal Basalt PETG/PLA | `40.00 × 33.13 × 7.00` | `848` | `1.42` | `410.1` | `0.0` | `0.00` | PASS |
| 5 | `colosseum_arena_plinth` *(+ Maker's Mark)* | P2 — Aged Terracotta Matte PLA | `122.20 × 105.20 × 35.47` | `16,770` | `86.52` | `9,095.9` | `4.2` | `0.00` | PASS |
| 6 | `brick_core_left_upper` | P2 — Aged Terracotta Matte PLA | `9.20 × 9.71 × 22.20` | `3,380` | `0.68` | `34.2` *(4mm brim)* | `0.2` | `0.00` | PASS |
| 7 | `brick_core_right_upper` | P2 — Aged Terracotta Matte PLA | `9.20 × 9.71 × 22.20` | `3,380` | `0.68` | `34.2` *(4mm brim)* | `0.2` | `0.00` | PASS |
| 8 | `colosseum_outer_shell` | P3 — Roman Travertine / Marble PLA | `122.50 × 50.42 × 67.03` | `88,072` | `74.09` | `1,280.6` | `5.7` | `0.00` | PASS |
| 9 | `colosseum_inner_arcade` | P3 — Roman Travertine / Marble PLA | `84.00 × 41.60 × 22.93` | `27,778` | `8.40` | `186.3` | `4.4` | `0.00` | PASS |
| 10 | `shattered_front_colonnade` | P3 — Roman Travertine / Marble PLA | `112.22 × 37.18 × 25.65` | `17,946` | `11.22` | `1,017.3` | `4.5` | `0.00` | PASS |
| — | **Total (10 Parts, 3 Plates)** | **~115–125 g est. (~58–65 g w/o tray)** | **`162.0 × 153.1 × 82.3` asm** | **`186,874`** | **`331.73`** | **4mm Brim P2 cores** | **<= 5.7 mm** | **0 Supports** | **10/10** |

---

## 4. Dual Maker's Marks & Post-Mark Exact Boolean Audit

- **Dual Underside Maker's Marks (`tools/maker_mark.py`):** Applied in `subtractive` mode (`face = bottom`, `0.40 mm` depth) **before** manifold and Exact Boolean audits on:
  1. `suiban_slate_tray.stl` (`26.0 mm` width, centered on dry underside; `2.20 mm` solid watertight floor above mark).
  2. `colosseum_arena_plinth.stl` (`20.0 mm` width, centered on the flat central `Z = 0` underside quad strictly clear of both tray lug sockets and all `4` wick channels — preserves branding even when sold as a tray-free Ruin Refill Pack!).
- **Post-Mark Exact Boolean Collision Matrix (16 Mating Pairs):**
  - `suiban_slate_tray ∩ {colosseum_arena_plinth, shattered_front_colonnade, colosseum_outer_shell}` = **`0.000000 mm³`** (all 3)
  - `colosseum_arena_plinth ∩ {arena_moss_basket, colosseum_outer_shell, colosseum_inner_arcade, shattered_front_colonnade}` = **`0.000000 mm³`** (all 4)
  - `colosseum_outer_shell ∩ {colosseum_inner_arcade, gallery_basket_left, gallery_basket_right, brick_core_left_upper, brick_core_right_upper}` = **`0.000000 mm³`** (all 5)
  - `colosseum_inner_arcade ∩ {gallery_basket_left, gallery_basket_right, arena_moss_basket, shattered_front_colonnade}` = **`0.000000 mm³`** (all 4)
  - **Result:** **16 / 16 PASS (`0.000000 mm³` interference)**.

---

## 5. Printer, Slicer & Assembly Profile (Bambu Lab A1)

See **[PRINT_SETTINGS.md](PRINT_SETTINGS.md)** for the 1-page Bambu Studio lean slicer & manual Fuzzy Skin checklist, and **[PRODUCTION_AND_SETUP_GUIDE.md](PRODUCTION_AND_SETUP_GUIDE.md)** for recommended Marble/Terracotta/Basalt spools, 2-minute acrylic patina wash recipe, 4-wick bare-finger assembly instructions, retail BOM, and flat-pack shipping guide.

- **Key Clearances:** `FIT_CLEAR = 0.30 mm` on stone-to-stone keyed joints & sockets; `BASKET_CLEAR = 0.38 mm` on removable capillary baskets.
- **Lean Fast Settings (Baked into `colosseum_a1_plates.3mf`):**
  - **Tray:** `6` walls, `6` bottom, `5` top, **`10%` Gyroid**, **Ironing OFF**, **`150 mm/s`**, Fuzzy OFF *(field-validated 100% leak-free on SKU 01)*.
  - **Baskets:** `2` walls, `5%` Grid, **`200 mm/s`**, Fuzzy OFF.
  - **Plinth & Brick Cores:** `2` walls, `5%` Gyroid, **`150 / 120 mm/s`**, `0.20–0.24 mm`, `4 mm` brim on upper cores, Fuzzy `0.12 / 0.35 mm`.
  - **Travertine Stonework:** `2` walls, `5–8%` Gyroid, **`120–140 mm/s`**, `0.20 mm` Standard, Fuzzy `0.10–0.12 / 0.35 mm`.

---

## 6. Iteration Log & Learnings

### Iteration 1.0 (Initial 4-Story Elliptical Build & Audit Verification)
- Built all 10 modular parts with dual underside Maker's Marks and 16/16 Exact Booleans = `0.000000 mm³`.
- Visual inspection caught 4 major gaps vs `v1`: concave interior bowl lacked relief, `42°` pointed arches looked Gothic, 4-story height (`95 mm`) felt too tall/narrow, and the `8 mm` arena basket wall stuck up visibly in front.

### Iteration 2.0 & 2.1 (Monumental Double-Sided Classical Sculpture)
- Rescaled to `v1`'s stately `1.50:1` 3-tier monumental proportions (`123 × 82 mm`), added double-sided classical sculpture (concave + convex), switched to true semicircular Roman arches + square Attic windows (`maxBr <= 5.7 mm`, `cantOH = 0.00 mm²`), kept the Attic crown laser-horizontal with a post-sculpt Boolean V-breach, rebuilt both basket types directly as cavity-free `bmesh` troughs, and converted the front fallen lintel from a chevron into a self-supporting diagonal beam.

### Iteration 3.0 (Retail Product Polish, 4-Wick Funnels & Production Handbook)
- **Decoupled Classical Orders vs. Wall Weathering:** Separated architectural moldings (half-columns, pedestals, impost capitals, archivolts w/ keystones, triple-stepped cornices, Attic pilasters, window sills/headers, velarium corbels) from recessed ashlar wall noise (`<= ±0.06 mm` micro-grain on orders) and carved weathered ashlar block joints across top wall rims.
- **Stepped Broken Ends & Recessed Brick Cores:** Replaced flat 90° cut-offs on `colosseum_inner_arcade` front tips, Attic shoulders, and Story-2 flanks with stepped course-by-course ashlar fractures; recessed both lower Roman brick flanks (`dr_out = 1.85 mm`) and upper brick cores (`dr_o = 1.45 mm`) behind the travertine outer skin for authentic shadow reveals.
- **Refined Foreground & Zero Visible Rim:** Slimmed front broken arches (`5.2 mm` wall), replaced the flat lintel prism with a subdivided, chiseled fallen Roman entablature beam (carved cornice grooves + chipped edges), dropped the front arena plinth lip below `MAX_WATER_Z` (`World Z = 13.05 mm`), and added low half-submerged inner waterline curbstones so zero orange plinth or black basket rim shows in front of the moss.
- **Consumer-Friendly 4-Wick Funnel System:** Simplified from `8` fiddly wicks down to **`4` wide `Ø6.6 mm` shafts** (`2` arena + `2` gallery at `45°/135°`) with **flared `Ø9.0 mm` (`31°`) bottom entry funnels** inside `colosseum_outer_shell` for bare-finger threading.
- **Lean Print Profile Pass (`v3.1`):** Replaced the packager's slow `50–55 mm/s / 3-wall / 15%` defaults with lean per-object settings (`2` walls, `5–8%` Gyroid, `120–200 mm/s` outer walls, `0.20 mm` Standard / optional `0.24 mm` Plate 2, and `no_ironing` on the hidden tray floor), cutting filament to `~115–125 g` (`~58–65 g` tray-free) and print time by ~45–55%. Added standalone [PRINT_SETTINGS.md](PRINT_SETTINGS.md) for manual Bambu Studio Fuzzy Skin verification.
