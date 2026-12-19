# Venera Monument #02 — Kyoto 5-Tier Pagoda (`Gojunoto`) Heritage Lantern & Table Lamp

## 1. Goal & Requirements
- **Product Line**: **Venera** Heritage Monument Architectural Lighting & Decor Line (`Monument #02`)
- **Two Hot-Swappable Editions on One Universal Pagoda Body (`v3.1`)**:
  1. **Spire Edition** ([`kyoto_pagoda_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/kyoto_pagoda_a1_plates.3mf)): Authentic Kyoto 5-tier *Gojunoto* temple lantern crowned with the slender pierced-openwork 9-ring *Sorin* bronze spire (`254.6 mm` tall).
  2. **Lampshade Edition — Option A Combo Universal Mount** ([`kyoto_pagoda_lampshade_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/kyoto_pagoda_lampshade_a1_plates.3mf)): Swaps **only** `Pagoda_Sorin_Spire` on Plate 2 for the turned antique-bronze **`Pagoda_Lamp_Neck`** (`44.0 mm` tall, `Ø47.2 mm` flared lotus gallery cup) that supports **both**:
     - **Day-1 Zero-Wiring Mode**: Recessed `Ø39.8 mm × 7.8 mm` drop-in standard LED tealight / `5V` USB puck cradle + `Ø42.4 mm` centering step & `3×` `120°` radial spider-wire notches for a lightweight real oatmeal linen/*Washi* tapered drum shade (`~Ø210 × Ø164 × 142 mm`, bringing total table-lamp height to `~374 mm`).
     - **Retail Wired `E27`/`E14` Upgrade Mode**: Centered `Ø10.4 mm` (`M10 × 1.0`) threaded brass lamp-rod bore + flat internal locknut deck at `Z = 36.2 mm` feeding straight through Roof 5's `40.3°`-tapered `Ø10.8 mm` conduit, down the open center of the diffuser core, and cleanly out the Plinth's widened `6.8 mm` gabled rear fabric-cord channel!
  - Because `Pagoda_Roof_5` uses `4×` universal corner lugs at `(±6.6, ±6.6)` clearing the central `Ø10.8 mm` conduit, **`Pagoda_Sorin_Spire` and `Pagoda_Lamp_Neck` hot-swap tool-free on the exact same printed pagoda body** (and `Sorin`'s solid *Roban* base seals all upward light when mounted).
- **Architectural Inspiration**: Traditional Japanese five-story wooden pagoda (*Gojunoto*, inspired by Kyoto's *Yasaka* / *Toji* pagodas) featuring **true upward-bending swan-neck *Sori* eaves**, **4 bold multi-tiered *Kudari-mune* diagonal corner hip ridges crowned by tapered upturned *Onigawara* finials**, deep semicircular *Kawara* barrel tiles with overlapping *Hiragawara* horizontal courses and round *Nokimaru* eave-end medallions, `20×` hanging bronze *Futaku* corner wind-bells, 3-bay (*San-ken*) timber stories with open crossed-*Koran* verandahs, multi-pane *Kumiko* *Shoji* lattice grids, deep 3-tier corbelled *Tokyou / Kumimono* eaves bracket galleries, and a 3-tier molded Kyoto granite *Kidan* foundation with running-bond ashlar masonry and 5 ceremonial front stairs.
- **Colorway & Lighting**:
  - **Authentic 3-Tone + Warm Ivory** single-extruder 4-plate architecture (zero AMS, zero nozzle swaps, **zero loose alignment pins**):
    - **Dark Walnut / Roasted Cedar Matte PLA**: Sleek `118 × 118 × 13 mm` beveled gallery plinth and all 5 detailed *Shoji* timber stories.
    - **Matte Charcoal / Antique Bronze PLA**: All 5 **UPRIGHT** true-*Sori* *Kawara* roofs (printed at `0.08 mm Extra Fine` with integral top alignment lugs!), either the openwork 9-ring *Sorin* spire OR the Option A Combo `Pagoda_Lamp_Neck`, and `24×` micro snap-in bronze *Futaku* corner wind-bells (`20` installed + `4` spares).
    - **Kyoto Granite / Matte Stone Grey PLA**: 3-tier molded *Kidan* stone foundation with staggered running-bond ashlar blocks, 5-step temple stairs & proud Rear (`+Y`) Maker's Mark seal tablet.
    - **Warm Ivory / Bone White PLA**: Continuous `1.26 mm` 32-flute tapered *Shoji* diffuser core illuminating all 5 stories evenly (open-topped so braided lamp cords pass down invisibly).
  - **Lighting Hardware**: Standard `Ø37.5 mm` warm LED tealight seated in an underside-accessible `Ø39.8 mm` drop-in well (`Ø26.0 mm` finger switch port), plus a widened `6.8 mm` rear `45°` gabled cord channel fitting both `5V` USB cables and braided textile `2-core` lamp cords.
- **Assembled Dimensions**: `118.0 × 118.0 mm` footprint × **`254.6 mm`** (Spire Edition) or **`247.6 mm`** to lotus gallery rim / **`~374 mm`** with a `Ø210 → Ø164 × 142 mm` oatmeal linen/*Washi* shade (tallest printed part is the `174.5 mm` diffuser core — easily fits the `256 mm` Bambu Lab A1 Z envelope).
- **Mandatory Maker's Mark**: Flush recessed `cartouche` emblem (`18.0 mm` wide × `0.55 mm` deep) centered on a dedicated proud Rear (`+Y`) granite seal tablet on `Pagoda_Stone_Base` via `tools/maker_mark.py`, applied strictly before manifold, floating-island, overhang, and Boolean collision audits.

---

## 2. Component Breakdown (16 Unique Parametric STLs / 38 Printed Instances per Edition — Zero Loose Pins!)

| # | Part File | Qty | Filament / Plate | BBox (mm) | Print Orientation | Alignment & Key Features |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `pagoda_plinth_base.stl` | 1 | Dark Walnut (P1) | `118.0 × 118.0 × 15.6` | Upright | Sleek `13 mm` beveled octagonal plinth, `Ø39.8 mm` tealight well, `Ø26 mm` switch port, widened `6.8 mm` rear `45°` USB/braided-cord slot, 3 concealed ballast wells, 4 integral top lugs |
| 2 | `pagoda_stone_base.stl` | 1 | Kyoto Granite (P3) | `92.0 × 102.2 × 15.0` | Upright | 3-tier molded granite *Kidan* w/ staggered running-bond ashlar joints, 5-step front temple stairs, proud Rear `+Y` `cartouche` Maker's Mark tablet, 4 underside sockets + 4 top lugs |
| 3 | `pagoda_story_1.stl` | 1 | Roasted Cedar (P1) | `70.2 × 70.2 × 25.4` | Upright | Tall ground-floor 3-bay sanctuary (`3`-row central *Kumiko* double-door portal + `2`-row side bays, `<= 3.4 mm` bridges), open crossed-*Koran* verandah w/ stair opening, 3-tier *Tokyou* brackets |
| 4 | `pagoda_story_2.stl` | 1 | Roasted Cedar (P1) | `61.0 × 61.0 × 19.0` | Upright | 3-bay `2`-row *Kumiko* *Shoji* grid (`<= 3.0 mm` bridges), open crossed-*Koran* balcony, proud *Nageshi* lintel, 3-tier *Tokyou* brackets |
| 5 | `pagoda_story_3.stl` | 1 | Roasted Cedar (P1) | `53.5 × 53.5 × 18.0` | Upright | 3-bay `2`-row *Kumiko* *Shoji* grid (`<= 2.7 mm` bridges), open crossed-*Koran* balcony, 3-tier *Tokyou* brackets |
| 6 | `pagoda_story_4.stl` | 1 | Roasted Cedar (P1) | `46.5 × 46.5 × 16.8` | Upright | 3-bay `2`-row *Kumiko* *Shoji* grid (`<= 3.2 mm` bridges), open crossed-*Koran* balcony, 3-tier *Tokyou* brackets |
| 7 | `pagoda_story_5.stl` | 1 | Roasted Cedar (P1) | `40.5 × 40.5 × 15.8` | Upright | Top 3-bay `2`-row *Kumiko* *Shoji* grid (`<= 2.9 mm` bridges), open crossed-*Koran* balcony, 3-tier *Tokyou* brackets |
| 8 | `pagoda_roof_1.stl` | 1 | Charcoal/Bronze (P2) | `98.4 × 98.4 × 20.8` | **UPRIGHT (`0.08 mm`)** | True upward-curling swan-neck *Sori* wingtips, 4 bold raised *Kudari-mune* hip ridges + upturned *Onigawara* finials, `21` *Kawara* tiles/side + *Nokimaru* medallions, integral top lugs, `4×` peaked bell sockets, `OH60 = 0.00 mm²` (`58.3°`) |
| 9 | `pagoda_roof_2.stl` | 1 | Charcoal/Bronze (P2) | `88.2 × 88.2 × 19.7` | **UPRIGHT (`0.08 mm`)** | True-Sori upturned corners + 4 *Kudari-mune* hip ridges + *Onigawara* crests, `19` *Kawara* tiles/side, integral top lugs, `OH60 = 0.00 mm²` (`58.7°`) |
| 10 | `pagoda_roof_3.stl` | 1 | Charcoal/Bronze (P2) | `79.0 × 79.0 × 18.5` | **UPRIGHT (`0.08 mm`)** | True-Sori upturned corners + 4 *Kudari-mune* hip ridges + *Onigawara* crests, `17` *Kawara* tiles/side, integral top lugs, `OH60 = 0.00 mm²` (`58.3°`) |
| 11 | `pagoda_roof_4.stl` | 1 | Charcoal/Bronze (P2) | `70.4 × 70.4 × 17.5` | **UPRIGHT (`0.08 mm`)** | True-Sori upturned corners + 4 *Kudari-mune* hip ridges + *Onigawara* crests, `15` *Kawara* tiles/side, integral top lugs, `OH60 = 0.00 mm²` (`58.3°`) |
| 12 | `pagoda_roof_5.stl` | 1 | Charcoal/Bronze (P2) | `62.8 × 62.8 × 25.2` | **UPRIGHT (`0.08 mm`)** | Universal *Hogyo* crown (`w_top = 21.6 mm`) w/ `4×` corner top lugs `(±6.6, ±6.6)` + smooth `40.3°`-tapered central `Ø10.8 mm` M10 wiring conduit — accepts BOTH Sorin & Lamp Neck tool-free! `OH60 = 0.00 mm²` (`57.1°`) |
| 13a | `pagoda_sorin_spire.stl` | 1 *(Spire)* | Charcoal/Bronze (P2) | `19.6 × 19.6 × 51.0` | Upright (`0.08 mm`) | Slender *Roban* (`4×` corner lug sockets matching Roof 5) + *Fukubachi* dome, 9 crisp wide *Kurin* rings, 4 pierced-openwork *Suien* flame-scroll fins, *Hoju* lotus jewel, `OH46 = 0.00 mm²` (`42.8°`) |
| 13b | `pagoda_lamp_neck.stl` | 1 *(Shade)* | Charcoal/Bronze (P2) | `47.1 × 47.1 × 44.0` | Upright (`0.08 mm`) | **Option A Combo Universal Mount**: matching `19.6 mm` *Roban* (`4×` corner lug sockets) + turned lotus riser stem + `40.6°` flared `Ø47.2 mm` lotus gallery cup (`3.4 mm` solid wall) w/ `Ø39.8 mm × 7.8 mm` tealight/puck well, `Ø10.4 mm` M10 brass lamp-rod bore, `Ø42.4 mm` centering step & `3×` `120°` spider-wire notches, `OH46 = 0.00 mm²` (`42.8°`) |
| 14 | `pagoda_diffuser_core.stl` | 1 | Warm Ivory (P4) | `43.6 × 43.6 × 174.5` | Upright (`0.16 mm`) | Continuous 32-flute tapered translucent light column (`Ø43.6 → Ø20.4 mm`, `1.26 mm` = `3` solid perimeters, open center passes lamp cords invisibly), `OH46 = 0.00 mm²` (`3.8°`) |
| 15 | `pagoda_wind_bell.stl` | 24 | Charcoal/Bronze (P2) | `4.4 × 4.4 × 6.2` | Upright (`0.08 mm`) | Octagonal bronze *Futaku* temple wind-bells (`20` installed under all 20 upturned roof corners + `4` spares), `Ø1.28 mm` snap-in stem, `OH46 = 0.00 mm²` (`14.9°`) |

---

## 3. Printer, Tolerances & 4-Plate Bambu Lab A1 Profiles (Lean Quality-First)
- **Dedicated Print & Overnight Combining Guide**: See **[`PRINT_SETTINGS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/PRINT_SETTINGS.md)** for full per-plate slicer presets, overnight multi-plate combining recipes, and assembly steps.
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` Textured PEI plate, single-extruder `0.40 mm` nozzle, `0.42 mm` line width, **0 supports across all 4 plates**).
- **Parameterized Clearances**:
  - `fit_clear = 0.22 mm` — slip-fit clearance for every tier's integral tapered alignment lugs and `45°` peaked sockets (zero loose pins required!).
  - `bell_clear = 0.14 mm` — radial slip clearance (`Ø1.28 mm` octagonal bell stem into `1.56 × 1.56 mm` `42°`-peaked corner socket; secure with a micro-drop of CA glue).
  - `diffuser_wall = 1.26 mm` (`3 × 0.42 mm` solid translucent perimeters; `>= 0.8 mm` radial gap at every tier).
  - `m10_conduit_r = 5.4 mm` (`Ø10.8 mm` Roof 5 conduit) / `m10_pipe_r = 5.2 mm` (`Ø10.4 mm` `Pagoda_Lamp_Neck` M10 × 1.0 threaded brass rod bore).
- **Two Verified Standalone 4-Plate `.3mf` Deliverables** (both `min_margin = 10.8 mm`, `min_gap = 7.3 mm`, `38` instances):
  - **Spire Edition**: [`kyoto_pagoda_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/kyoto_pagoda_a1_plates.3mf) (`~285 g` PLA, **~32% less filament & ~45–50% faster** vs v3.0!)
  - **Lampshade Edition**: [`kyoto_pagoda_lampshade_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/kyoto_pagoda_lampshade_a1_plates.3mf) (`~300 g` PLA)
  - **Plate 1 (Dark Walnut / Roasted Cedar PLA — `0.16 mm Optimal`, `10%` Gyroid, `100–120 mm/s`, `Arachne`, `~112 g`)**: Plinth Base (ironing OFF — covered by Stone Base; real weight in ballast wells!) + Stories 1–5 (`6` clean monolithic parts, zero loose pins!).
  - **Plate 2 (Matte Charcoal / Antique Bronze PLA — `0.08 mm Extra Fine`, `10%` Gyroid, `100 mm/s` outer wall + `25–30 mm/s` overhang slowdown, `Inner/Outer` + `Arachne`, `~135–150 g`)**: All 5 **UPRIGHT** true-*Sori* roofs (`<= 58.7°` soffit -> `0` supports; lighter roofs lower CG!) + `Pagoda_Sorin_Spire` **OR** `Pagoda_Lamp_Neck` + `24×` *Futaku* wind-bells.
  - **Plate 3 (Kyoto Granite / Matte Stone PLA — `0.20 mm Standard`, `10%` Gyroid, `120 mm/s`, `3` walls + `Arachne`, `~37 g`)**: 3-tier molded `Pagoda_Stone_Base` w/ 5 stairs & proud Rear Maker's Mark plaque.
  - **Plate 4 (Warm Ivory PLA — `0.24 mm Draft`, `3` solid walls `1.26 mm` / `0%` infill, `120 mm/s`, Aligned seam, `5 mm` outer brim, `~23 g`)**: `Pagoda_Diffuser_Core`.
- **Ballast & Tabletop Heft**: `+100–150 g` steel M8/M10 nuts or washers inside the 3 concealed plinth wells brings tabletop weight to **`~410–460 g`** with a much lower center of gravity than heavy plastic roof infill.
- **Shared Bambu A1 Rules**: Follow [BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md) (`No cooling first 1 layer`, `100%` cooling from Layer 2 onward, `Inner/Outer`, `Arachne`, `Fuzzy Skin = OFF`).

---

## 4. Current Status & Verification Summary
- **Status**: **Iteration 3.1 Spire + Lampshade (Option A Combo Universal Mount) CAD, Shared Overhang/Conduit Polish, Post-Mark Manifold/DFM Audit (16/16 Parts), Dual 29-Pair EXACT Boolean Collision Suites, Cycles Previews, and BOTH Verified 4-Plate `.3mf` Files COMPLETE** (ready for user review, commit/push, and printing).
- **Manifold & Floating-Island Gate (Post-Mark)**: **16/16 unique STLs PASSED** (`non_manifold = 0`, `boundary = 0`, `floating_islands = 0`).
- **Strict Overhang & Bridge Gate**:
  - **All 5 Upright True-*Sori* Roofs (`Pagoda_Roof_1..5`)**: **`OH60 = 0.00 mm²`** (`max = 57.1°–58.7°`, `+1.3°–2.9°` safety margin below `60°` -> `>= 69%` extrusion overlap at `0.08 mm Extra Fine` with `0` supports!).
  - **`Pagoda_Sorin_Spire`** (`42.8°`), **`Pagoda_Lamp_Neck`** (`42.8°`), **`Pagoda_Wind_Bell`** (`14.9°`), **`Pagoda_Diffuser_Core`** (`3.8°`): **`OH46 = 0.00 mm²`**.
  - **`Pagoda_Story_1..5`**: Every open *Koran* balustrade gap (`<= 3.3 mm`) and multi-pane *Kumiko* *Shoji* window bridge (`<= 3.4 mm`) prints glass-flat with zero supports (`fl = 0`).
- **Programmatic 3D Boolean Collision Simulation (`Blender EXACT`)**:
  - **Spire Edition**: **29/29 mating pairs = `0.000000 mm³`** (`verification_report.json`).
  - **Lampshade Edition**: **29/29 mating pairs = `0.000000 mm³`** (`verification_report_lampshade.json`).

---

## 5. Iteration Log & Learnings

### Iteration 3.1 (Hot-Swappable Lampshade Edition — Option A Combo Universal Mount + Shared CAD Polish in Both Editions)
- **Shared CAD Polish Applied to BOTH Editions**:
  1. **Added Overhang Safety Margin on All 5 Upright Roofs**: Lifted `z_bot_mid` / `z_bot_cor` by `+0.3–0.4 mm` across Roofs 1–5, pulling worst-case underside overhangs down from `58.3°–60.0°` to **`57.1°–58.7°`** (`OH60 = 0.00 mm²`, `>= 69%` extrusion overlap at `0.08 mm Extra Fine`!).
  2. **Universal Hot-Swappable Roof 5 Top (`4×` Corner Lugs + `Ø10.8 mm` M10 Conduit)**: Widened Roof 5's top deck slightly (`w_roof_top = 21.6 mm`, shared `Roban` width `19.6 mm`) with `4×` integral corner lugs at `(±6.6, ±6.6)` clearing a smooth `40.3°`-tapered central `Ø10.8 mm` wiring conduit. Both `Pagoda_Sorin_Spire` and `Pagoda_Lamp_Neck` drop onto the exact same printed pagoda body interchangeably with zero tools.
  3. **Braided Lamp-Cord Ready Plinth Slot**: Widened `RearCordSlot` from `6.0 × 3.2 mm` to `6.8 × 4.2 mm` (still `45°` gabled, `0` supports) so both `5V` USB cables and thick `2-core` braided textile lamp cords pass cleanly without pinching.
- **New `Pagoda_Lamp_Neck` (Option A Combo Universal Mount)**:
  - Revolved antique-bronze stepped *Roban* pedestal + turned lotus riser stem + `40.6°`-flared `Ø47.2 mm` lotus gallery cup (`44.0 mm` tall, `maxOH = 42.8°`, `OH46 = 0.00 mm²`, `3.4 mm` radial cup wall).
  - Unifies Day-1 zero-wiring LED tealight/puck + spider-fitter linen/*Washi* shade support (`Ø39.8 mm × 7.8 mm` cradle, `Ø42.4 mm` centering seat, `3×` `120°` spider-wire notches) with a centered `Ø10.4 mm` (`M10 × 1.0`) threaded brass lamp-rod bore for full retail wired `E27`/`E14` upgrades.
- **Explicit Balanced Plate 2 Packing**: Replaced greedy row packing on Plate 2 with an explicit balanced 3-row layout so both `kyoto_pagoda_a1_plates.3mf` and `kyoto_pagoda_lampshade_a1_plates.3mf` remain clean **4-plate** projects with **`10.8 mm` minimum edge margin** and **`7.3 mm` minimum gap**.
- **Design Check Caught Before First Run**: Verified radial wall thickness of `UpperTealightWell` (`r = 19.9 mm`) against the flared lotus cup's outer profile and raised the cradle floor to `Z = 36.2 mm` (`lamp_neck_h = 44.0 mm`), ensuring a tank-solid `3.4 mm` (`8`-perimeter) outer gallery wall around the tealight cradle.

### Iteration 3.0 (True Upright *Sori* Roofs, Bold Multi-Tiered *Kudari-mune* Hip Ridges, Tapered *Onigawara* Crests & Zero Loose Pins)
- **Architectural Breakthrough (Why Upright Unlocked the Real Kyoto Pagoda Silhouette)**:
  - Printing inverted (v1–v2) mathematically forbade true skyward-curling wingtips (an upward curl becomes a downward mid-air hook when flipped!) and prevented sculpting proud diagonal hip ridges on top.
  - Flipping all 5 roofs **UPRIGHT** at `0.08 mm Extra Fine` made the entire upper roof **100% face-up (`0°` overhang)** — unlocking genuine **swan-neck upward-curling corners** (`+3.8–4.1 mm` corner rise + `-1.25 mm` concave saddle hook), **4 bold multi-tiered *Kudari-mune* diagonal hip ridge beams** (*Noshigawara* stepped ledges + *Kanmurigawara* crest + tapered upturned *Onigawara* corner finials), **round *Nokimaru* eave-end medallions**, **overlapping *Hiragawara* tile courses**, AND **integral top alignment lugs on every roof (eliminating all 18 loose alignment pins!)**.
- **Key Geometry & DFM Refinements Caught During v3.0 Verification**:
  1. **Roof Underside Slimming (`10.6 → 7.5 mm`)**: First v3.0 render had a slightly chunky `10.6 mm` dark underside belly; widening the story's 3-tier Cedar *Tokyou* bracket crown (`w_roof_base = 65.4 mm`) and slimming the underside soffit by ~30% created a sleek, floating Kyoto temple eave profile while giving vertical breathing room back to the glowing stories.
  2. **Axis-Aligned Corner Wind-Bell Sockets (`fl = 0`)**: On a square pyramid corner (`z ~ max(|x|, |y|)`), a circular vertical socket created `4` tiny `0.077 mm` local-minimum vertices on the diagonal crease; switching to axis-aligned `42°`-peaked square sockets (`1.56 × 1.56 mm`) aligned monotonically with square iso-Z contours (`fl = 0` on all 5 roofs!).
  3. **Continuous `36°` V-Keeled *Onigawara* Nose**: Keeping the *Kudari-mune* root continuous across `d_eave` (`0.42 mm` inside the corner soffit) and rising cleanly at `35.9°` with a tapered V-keel eliminated every corner overhang sliver (`OH60 = 0.00 mm²` across all 5 roofs!).
  4. **Roof 5 Vaulted Internal Light-Trap Cone**: Topped Roof 5's upright blind diffuser chamber with a `41°` conical vault (`apex = 20.85 mm < h_roof = 23.2 mm`) for zero internal ceiling overhang.
- **Assembly Order (Zero Loose Pins!)**:
  1. Drop a standard `Ø37.5 mm` LED tealight into `Pagoda_Plinth_Base` (optional: add M8/M10 steel nuts to the 3 concealed plinth wells for extra tabletop heft).
  2. Seat `Pagoda_Stone_Base` onto the Plinth's 4 corner lugs (5-step stairs facing front `-Y`; Maker's Mark tablet centered at Rear `+Y` above the USB cord channel).
  3. Stand `Pagoda_Diffuser_Core` centrally on the Plinth deck (surrounding the tealight well).
  4. *(Recommended)* Dab a micro-drop of CA glue onto `20×` `Pagoda_Wind_Bell` stems and seat them straight up into the `4×` underside corner sockets of `Pagoda_Roof_1..5` (`4` spare bells included on Plate 2).
  5. Stack `Story_1 → Roof_1 → Story_2 → Roof_2 → Story_3 → Roof_3 → Story_4 → Roof_4 → Story_5 → Roof_5 → Sorin_Spire` sequentially over the diffuser core — every single tier self-locks with integral tapered lugs (leave `Plinth ↔ Stone` dry-fit for instant tealight swaps).

### Iteration 2.0 (Open *Koran* Verandahs, Multi-Pane *Kumiko* Grids, 3-Tier Granite *Kidan*, Openwork *Sorin* & Wind-Bells)
- Replaced solid box verandahs with open vertical-baluster *Koran* railings + protruding crossed corner ears, upgraded windows to multi-pane `2`-row / `3`-row *Kumiko* *Shoji* grids, added 3-tier running-bond Kyoto granite stonework + proud Rear Maker's Mark plaque, pierced openwork *Suien* fins on the *Sorin* spire, and introduced the `20×` bronze *Futaku* corner wind-bells.

### Iteration 1.0 → 1.1 (Initial Prototype & Baseline Lessons)
- Established Blender 5.0 `EXACT` Boolean discipline and mandatory 3D collision auditing (catching and fixing a `1.02 mm³` diffuser pinch at `Story_5`).
