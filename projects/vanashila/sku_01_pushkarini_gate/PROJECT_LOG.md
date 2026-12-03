# VanaShila SKU 01 — Pushkarini Gate (`PROJECT_LOG.md`)

> **Product Line:** **VanaShila** (*Vana* Forest + *Shila* Stone) — Architectural Living-Moss Ruin Series
> **SKU:** `SKU 01 — Pushkarini Gate` (Compact Shelf Edition, `162 × 153 × 112 mm` assembled jagged basalt slab)
> **Status:** **v2.0 Organic Weathering, Jagged Split-Basalt *Suiban* & Restored Twin *Nandi* Bull Reliefs — Post-Mark Exact-Boolean Verified (16/16 = `0.000000 mm³`), Cycles Rendered & Bambu A1 `.3mf` Packed — Ready for First Physical Test Print**

---

## 1. Goal & Product Requirements

Redesign the legacy `hampi_living_ruin` proof-of-concept into a genuinely sellable, museum-grade passive botanical architectural sculpture inspired by Deccan / Vijayanagara *Pushkarini* stepped temple tanks and Lotus-Mahal cusped gateways (avoiding the name "Hampi" on this SKU since it does not depict the Stone Chariot).

- **Assembled Footprint:** `162.0 × 153.1 × 111.7 mm` (Option A Chiseled-Slab Jagged Split-Basalt Compact Shelf Edition; inner water pool `142.8 × 132.8 mm` unchanged).
- **Passive Open-Air Hydration System:** Watertight chiseled charcoal-slate *Suiban* tray (`~130 mL` working capacity at carved inner `MAX` water line `Z = 14.60 mm`) feeding **`5×` braided cotton capillary wicks** (`Ø4.0–4.5 mm`) through `5× Ø5.6 mm` riser shafts into **`3×` removable perforated capillary moss baskets** (`Left`, `Right`, `Rear` portal trench). Supports instant dry-shippable Chia/*Sabja* microgreen gel sprouting (3–5 days) as well as live cushion moss, Baby's Tears, Creeping Fig, and mini ferns (see [BOTANICAL_GUIDE.md](../BOTANICAL_GUIDE.md)).
- **Zero-AMS, Zero-Support, Zero-Glue Manufacturing:** 11 modular parts across 3 single-color Bambu Lab A1 build plates (Charcoal Basalt, Aged Terracotta/Laterite, Weathered Buff Granite) with keyed dry press-fit mortise/tenon joints (`0.25–0.35 mm` radial clearance engineered to absorb `0.10–0.12 mm` Fuzzy Skin).
- **Roadmap (v2 Upgrade):** After physical print & botanical fit testing of this Concept 1A passive edition, v2 will add a dry concealed rear `2200K` warm twilight uplight & taller flanking pillars (Concept 1B).

---

## 2. Canonical Source Files & Deliverables

- **Shared Compact Shelf Platform:** [suiban_platform.py](../shared/suiban_platform.py) (`build_suiban_slate_tray`, `build_capillary_moss_basket`)
- **Parametric CAD Builder & Auditor:** [build_pushkarini_gate.py](build_pushkarini_gate.py) (Blender 5.0+ headless Python)
- **Bambu Lab A1 `.3mf` Packager:** [export_3mf.py](export_3mf.py) → **[pushkarini_gate_a1_plates.3mf](pushkarini_gate_a1_plates.3mf)** (`2.51 MiB`, 3 plates, 11 unique meshes, verified)
- **Product-Line Docs:** [README.md](../README.md) | [BOTANICAL_GUIDE.md](../BOTANICAL_GUIDE.md) | [PRINT_AND_SETUP_GUIDE.md](../PRINT_AND_SETUP_GUIDE.md)
- **Visual Previews:**
  - [architectural_dry_hero.png](previews/architectural_dry_hero.png) (honest unplanted 3D-printed product)
  - [studio_daylight_hero.png](previews/studio_daylight_hero.png) (living moss, maidenhair ferns & dark mirror pool)
  - [craft_closeup.png](previews/craft_closeup.png) (macro 7-lobed cusped arch, spandrel lotus medallions & carved pillars)
  - [diagnostic_views.png](previews/diagnostic_views.png) (4-view orthographic & isometric sheet)
  - [a1_3mf_plates_sheet.png](previews/a1_3mf_plates_sheet.png) (3-plate Bambu Lab A1 build-plate layout)
  - Approved concept art archived in `previews/concepts/`

---

## 3. Component Breakdown & Verified Mesh Audit (v2.0)

All 11 parts were audited post-Maker's-Mark via headless Blender `bmesh` checks (`nm = 0` non-manifold edges, `bd = 0` boundary edges, zero supports required across all 11 parts).

| # | Part (`parts/*.stl`) | Plate & Material | Print BBox (`X × Y × Z` mm) | Tris | Solid Vol (`cm³`) | Bed Contact (`mm²`) | Overhang `>46°` (`mm²`) | Manifold |
| :-: | :--- | :--- | :---: | ---: | ---: | ---: | ---: | :---: |
| 1 | `suiban_slate_tray` *(+ Maker's Mark)* | P1 — Charcoal Basalt PETG/PLA | `162.04 × 153.13 × 22.37` | `26,580` | `140.87` | `22,944.1` | `1.93` | PASS |
| 2 | `moss_basket_left` | P1 — Charcoal Basalt PETG/PLA | `31.30 × 35.30 × 9.20` | `862` | `3.29` | `1,045.2` | `0.00` | PASS |
| 3 | `moss_basket_right` | P1 — Charcoal Basalt PETG/PLA | `31.30 × 34.30 × 7.60` | `768` | `2.95` | `1,013.9` | `0.00` | PASS |
| 4 | `moss_basket_rear` | P1 — Charcoal Basalt PETG/PLA | `48.30 × 10.30 × 8.80` | `662` | `1.98` | `467.6` | `0.00` | PASS |
| 5 | `laterite_terrace_base` | P2 — Aged Terracotta Matte PLA | `117.08 × 101.13 × 30.80` | `41,472` | `200.92` | `10,781.3` | `0.00` | PASS |
| 6 | `arch_brick_crest` | P2 — Aged Terracotta Matte PLA | `53.00 × 25.60 × 12.54` | `14,394` | `6.05` | `580.2` | `0.00` | PASS |
| 7 | `pushkarini_stair_insert` | P3 — Buff Granite Matte PLA | `45.44 × 65.44 × 25.80` | `39,980` | `36.27` | `2,341.2` | `0.00` | PASS |
| 8 | `vijay_gateway_arch` *(back-down)* | P3 — Buff Granite Matte PLA | `80.00 × 69.40 × 20.60` | `112,382` | `54.33` | `3,296.2` | `0.00` | PASS |
| 9 | `pillar_left_broken` | P3 — Buff Granite Matte PLA | `14.20 × 14.20 × 31.75` | `3,870` | `2.87` | `166.7` | `0.03` | PASS |
| 10 | `pillar_right_broken` | P3 — Buff Granite Matte PLA | `14.60 × 14.60 × 39.19` | `3,870` | `3.85` | `177.9` | `0.03` | PASS |
| 11 | `fallen_column_drum` | P3 — Buff Granite Matte PLA | `22.11 × 11.00 × 10.20` | `386` | `1.51` | `72.4` | `0.03` | PASS |
| — | **Total (11 Parts, 3 Plates)** | **~210–235 g est. filament** | **`162.0 × 153.1 × 111.7` asm** | **`245,226`** | **`454.89`** | **0 Brim** | **0 Supports** | **11/11** |

---

## 4. Maker's Mark & Post-Mark Collision Audit

- **Maker's Mark (`tools/maker_mark.py`):** Applied in `subtractive` mode (`26.0 mm` width, `0.40 mm` depth, `face = bottom`) centered on the dry `Z = 0` underside of `suiban_slate_tray.stl` (framed cleanly by `4× Ø10.4 × 0.40 mm` silicone foot recesses, leaving `2.20 mm` of solid watertight basin floor above both the mark and foot pockets). Applied **before** manifold and Exact Boolean collision audits.
- **Post-Mark Exact Boolean Collision Matrix (16 Mating Pairs):**
  - `suiban_slate_tray ∩ laterite_terrace_base` = **`0.000000 mm³`**
  - `suiban_slate_tray ∩ pushkarini_stair_insert` = **`0.000000 mm³`**
  - `laterite_terrace_base ∩ moss_basket_{left,right,rear}` = **`0.000000 mm³`** (all 3)
  - `laterite_terrace_base ∩ pushkarini_stair_insert` = **`0.000000 mm³`**
  - `laterite_terrace_base ∩ vijay_gateway_arch` = **`0.000000 mm³`**
  - `laterite_terrace_base ∩ {pillar_left_broken, pillar_right_broken, fallen_column_drum}` = **`0.000000 mm³`** (all 3)
  - `vijay_gateway_arch ∩ {arch_brick_crest, pushkarini_stair_insert, moss_basket_rear}` = **`0.000000 mm³`** (all 3)
  - `pushkarini_stair_insert ∩ {fallen_column_drum, pillar_left_broken}` = **`0.000000 mm³`** (both)
  - `pillar_right_broken ∩ fallen_column_drum` = **`0.000000 mm³`**
  - **Result:** **16 / 16 PASS (`0.000000 mm³` interference)**.

---

## 5. Printer, Slicer & Clearance Profile (Bambu Lab A1)

- **Printer:** Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, Textured PEI Plate).
- **Key Parametric Clearances:**
  - `FIT_CLEAR = 0.25 mm` (`0.28–0.35 mm` on Fuzzy-Skin stone joints: stairs, arch mortises, crest tabs, pillar/drum conical sockets).
  - `BASKET_CLEAR = 0.35 mm` (drop-in slip fit for removable perforated capillary baskets).
- **Manual Bambu Studio Fuzzy Skin Note:** Embedded in [pushkarini_gate_a1_plates.3mf](pushkarini_gate_a1_plates.3mf) AND documented for manual per-object verification in [PRINT_AND_SETUP_GUIDE.md](../PRINT_AND_SETUP_GUIDE.md) (`OFF` on Plate 1; `Contour`, `0.35 mm` point distance, `0.12 mm` thickness on Plate 2 & Plate 3 stairs/pillars/drum; `0.10 mm` thickness on `Vijay_Gateway_Arch`; `Fuzzy skin on first layer = OFF`).

---

## 6. Iteration Log & Learnings

### Iteration 1.0 (Initial Parametric Build & Audit Debugging)
- **Replaced radial-fan bottom/floor caps on `suiban_slate_tray`** with clean central planar quads (`136 × 126 mm` underside & `92 × 72 mm` basin floor) and removed destructive post-Boolean `delete(FACES_ONLY)` cleanup; fixed `3` non-manifold edges so `maker_mark.py` applied cleanly (`0` non-manifold edges).
- **Reduced underside silicone foot recess depth** from `0.80 mm` to `0.40 mm` (`2` layers), dropping tray overhang from `337.6 mm²` to `0.00 mm²` while increasing solid watertight floor thickness above every foot recess to `2.20 mm`.
- **Rebuilt `laterite_terrace_base` brick mortar cuts** using strictly disjoint horizontal (`bm_h`) and vertical (`bm_v`) `41°` V-groove cutters (extending exterior slope linearly so `OH46 = 0.00 mm²`), upgraded tray lug sockets to `43°` hipped-pyramid roofs (zero bridges), and steepened underside cotton-wick intake gables to `40.1°`.
- **Reordered `vijay_gateway_arch` Booleans** (tenons & `41.8°`-gabled crest slots before star-convex polar-fan cusped portal cut), eliminating `nm = 676` non-manifold edges and `72.24 mm²` crest-slot ceiling overhang (`nm = 0, bd = 0, OH46 = 0.00 mm²`).
- **Resolved all 4 Exact Boolean collisions** found by the 16-pair matrix: verticalized the back wall of the arch mortise pocket to match the back-down arch tenon (`44.10 mm³ → 0.000000 mm³`), lengthened pillar/drum `21°` conical sockets to clear boss tops (`8.05 mm³ / 1.95 mm³ → 0.000000 mm³`), and shifted/yawed `fallen_column_drum` (`(+28.5, +12.2)`, `52°`) clear of the stairs (`8.65 mm³ → 0.000000 mm³`).

### Iteration 1.1 (Visual Render Inspection & Craft Polish)
- **Arch refinement:** Replaced hard archivolt step thresholds with smooth `0.55–0.65 mm` beveled transitions (eliminating diagonal voxel stair-stepping), bridged the spandrel web cleanly between engaged jamb columns and doorway jambs (closing a vertical shadow gap spotted in `craft_closeup.png`), and deepened the 8-petal lotus spandrel medallions.
- **Sculptural craft upgrades:** Replaced the symmetric `arch_brick_crest` pyramid with an authentic 4-course asymmetric ruined terracotta brick core; added recessed carved Mandapa side panels (`34.5°` beveled sills) & fluted octagonal waists to both freestanding broken pillars; added longitudinal fluting + double-stepped capital collar to `fallen_column_drum`; carved `45°` top coping stone V-joints across the terrace ledges of `laterite_terrace_base`.
- **Studio lighting fix:** Switched Cycles key lighting to a distance-independent raking `SUN` lamp + mm-scaled `AREA` fill/rim lights over a light travertine plinth so every architectural relief, cleft-slate rim facet, and water reflection renders accurately.
### Iteration 2.0 (Organic Weathering, Option A Jagged Basalt Tank & Restored Twin *Nandi* Bull Reliefs)
- **Option A Jagged Split-Basalt *Suiban* Tray (`suiban_slate_tray`):** Widened nominal rock wall (`8.10 mm`, inner pool unchanged at `142.8 × 132.8 mm`) and sculpted `3–4 mm` deep Voronoi rock cleavage planes, stepped basalt strata, chipped corners, and an irregular split-stone top rim (`19.2–22.6 mm`), constrained via a **3-neighbor bottom-up `≤ 35°` support-cone clamp** so it prints with zero supports while keeping `≥ 3.9 mm` watertight basin walls and a clean flat underside for the Maker's Mark.
- **Weathered & Crumbled Laterite Brick Terrace (`laterite_terrace_base`):** Replaced ruler-straight box walls with a unified `128 × 110` eroded top heightfield + `24`-ring per-brick proud/recessed running-bond exterior masonry (`OH46 = 0.00 mm²`), crumbling organically down toward the front-right water moat while keeping the 4 mechanical seating pads (arch, 2 pillars, drum) mathematically planar. Lowered the 3 capillary baskets (`9.2 / 7.6 / 8.8 mm`) so their dark rims stay completely hidden below the crumbled brick parapets.
- **Worn, Chipped & Sunken *Pushkarini* Stairs (`pushkarini_stair_insert`):** Rebuilt as a `94 × 132` L-shaped weathered granite heightfield (`OH46 = 0.00 mm²`) with skewed stone risers, central footstep wear hollows, chipped front nosings, 3 distinct corner stone bite-outs, sunken individual slabs, and wide winding moss-catching cracks.
- **Restored Doorway Reliefs & Cascading Ruined Brick Crest (`vijay_gateway_arch` + `arch_brick_crest`):** Raised arch height to `64.0 mm` (`232 × 186` sculpting pitch) and sculpted mirrored raised-relief **twin sacred *Nandi* bulls** (horns, hump, head, barrel torso, 4 legs, tail; `≥ 0.90 mm` strokes printed face-up) inside framed spandrel panels, plus a central Kirtimukha apex finial and `16` beaded dentils. Rebuilt `arch_brick_crest` as a weathered brick-course heightfield stepping cleanly along horizontal brick courses and cascading down the broken upper-right arch shoulder, with hidden recessed `41.8°`-gabled mortise slots.
- **Verified:** **11/11 watertight (`nm = 0, bd = 0`), 0 supports, 16/16 post-mark Exact Booleans = `0.000000 mm³`**, and repacked [pushkarini_gate_a1_plates.3mf](pushkarini_gate_a1_plates.3mf) (`2.51 MiB`).
- **Next Step:** Physical Bambu Lab A1 test print (24-hour watertight paper-towel test on Plate 1 + dry-fit tolerance check with Fuzzy Skin enabled on Plates 2 & 3 + first Chia/moss capillary test), then design v2 twilight uplight upgrade (Concept 1B).
