# Project Log: Summer Indian Courtyard Vipaka v3.5 — Concept N-A + Pot V1 (`projects/vipaka/variants/summer_courtyard`)

## 1. Goal, Micro-Story & Requirements
- **Seasonal Series**: **Variant 2 (Summer)** of the **Global Four-Seasons Vipaka Ritual Sculpture** (`projects/vipaka/variants/summer_courtyard`, renamed from legacy `summer_yuzu` during the v3.5 reinvention), engineered from the ground up as a **100% non-tree architectural Indian courtyard garden** (zero visual overlap with Spring Sakura or Autumn Maple!) while sharing the exact flagship **v3.3.2+** tolerance standard and universal cross-swappable 3-rib token interface.
- **Micro-Story (*Monsoon Mandapa Courtyard*)**:
  > *Inside an heirloom 12-petal terracotta-bronze temple Urli cauldron, warm Jaipur sandstone flagstones radiate around a cool sunken turquoise lotus pool with floating lily pads. At the center stands a carved Indian teakwood Mandapa pergola — complete with stepped lotus plinths, scalloped ogee arch corbels, and a 3-tier Chhajja rafter-tail cornice — draped overhead in a sun-drenched, sweeping bower of blooming bougainvillea. Flanking asymmetric jasmine and hibiscus garden shrubs embrace the pool while sheltering a cheerful baby Indian elephant beside a 16-flute brass Urli dish cradling today's waiting lotus, marigold, jasmine, and sacred peepal tokens.*
- **Target Printer**: **Bambu Lab A1** (`0.40 mm` nozzle, `0.42 mm` line width, `0.20 mm` Standard layer height, Textured PEI plate, Zero-AMS 1-color-per-plate workflow).
- **Locked Concept N-A + Pot V1 (v3.5) Architecture (Zero Tree / Zero Sakura / Zero Autumn Clichés!)**:
  1. **Pot `V1` — Heirloom Circular 12-Petal Lotus Urli Cauldron (`Plate 1`)**: Circular `Ø150.6 mm` (`167.0 mm` across twin `<= 42.7°` pointed temple ear-loop handles, `33.15 mm` tall) with scalloped 12-petal Indian lotus fluting, **`0` supports (`OH50 = 0.96%`, `OH60 = 0.01%`)**, circular **4-Slice Cruciform Bento Vault (`~170 cm³` — 1 pie bay per Summer token)**, rear Poka-Yoke angular alignment lug, and recessed **`Z = 0` subtractive Maker's Mark** (`tools/maker_mark.py`, `26.0 mm` wide × `0.50 mm` deep) applied **before** all audits.
  2. **Circular Jaipur Sandstone Courtyard Flagstone Lid (`Plate 2`)**: `Ø127.5 mm` (`0.45 mm` radial slip fit inside Pot `V1` shelf), concentric & non-crossing radial sandstone flagstone grooves, rear Poka-Yoke alignment & finger-lift notch, sunken front Lotus Pool recess (`0.22 mm` slip fit), asymmetric Poka-Yoke pergola mortises, 2 uniquely sized & clocked shrub hex bosses (`5.45 mm @ 0°`, `4.55 mm @ 20°`), and tight `0.20 mm` drop-in pockets (`OH50 = 0.00%`, `0` supports).
  3. **Indian Courtyard Sanctuary (`Plate 3` — 2 Zero-Support Sculpted Pieces Side-by-Side, Zero Grey Rock!)**:
     - **Refined E1-B Dumbo-Chibi Baby Indian Elephant (`plate3a`)**: `1.12×` hero scale (`20.1 × 17.0 × 20.0 mm`), `5°` curious head tilt, soft continuous `C²` rounded plush Dumbo ears, wide-set lower-third glossy kawaii button eyes, upward baby crown cowlick swirl, lump-free smooth upturned baby trunk, golden forehead tilak, festive saddle blanket, and splayed chubby front paws with sculpted rounded toes resting proudly above a crisp `0.65 mm` custom sandstone seating nest (`OH50 = 4.65%`, `OH60 = 1.09%`, `0` supports).
     - **Heirloom 16-Flute Brass Urli Staging Dish (`plate3b`)**: `Ø23.5 × 6.4 mm` concave traditional South Indian staging bowl holding today's waiting tokens right beside the Baby Elephant (`OH50 = 0.00%`, `0` supports).
  4. **Carved Indian Teak *Mandapa* Pergola (`Plate 4` — 3 Zero-Support Flat-Bed Joinery Parts!)**:
     - **`pergola_left` & `pergola_right` (`plate4a`, `plate4b`)**: Twin-pillar carved temple side arches with 2-tier lotus plinths, twin mid-shaft temple collar rings, 2-tier lotus capitals, scalloped Indian *Ogee* arch corbels, and **flat-bed flush asymmetric Poka-Yoke base & top tenons** (exported rotated `±90°` around `Y` so every surface prints **100% flat on the PEI bed** with `OH50 = 0.00%` and maximum lengthwise wood-grain strength!).
     - **`pergola_trellis` (`plate4c`)**: 3-tier stepped Indian *Chhajja* eaves cornice (`<= 40.3°` flares), 5 pairs of carved front/back rafter-tail brackets (`<= 41.4°`), 3 open skylight bays, 4 blind `43°` pyramidal-capped underside mortises, and 2 uniquely sized top Poka-Yoke hex tenons (`4.60 mm @ 0°`, `3.85 mm @ 15°`; `OH50 = 0.07%`, `0` supports).
  5. **3× Asymmetric Sculpted Botanical Shrub & Bougainvillea Bower Canopies (`Plate 5`)**:
     - **`Shrub1_LeftJasmine` (`25` sockets, `1` hub pip)**: Taller 3-tier cascading jasmine bush rising gracefully beside the left teak pillar (`60.1 × 55.1 × 43.3 mm`, `5.62 mm @ 0°` hex).
     - **`Shrub2_RightHibiscus` (`25` sockets, `2` hub pips)**: Slightly lower, broader rambling hibiscus bush framing the Brass Urli & Lotus Pool (`61.6 × 58.7 × 40.2 mm`, `4.72 mm @ 20°` hex).
     - **`Shrub3_BougainvilleaRoof` (`50` sockets, `3` hub pips)**: Sweeping, asymmetric 3-crest cascading bougainvillea bower blanketing the carved Mandapa roof (`125.7 × 58.7 × 38.4 mm`, dual Poka-Yoke hex locks).
     - Pre-configured inside `summer_courtyard_a1_plates.3mf` with **`Tree (Auto)`**, **`On build plate only`**, **`Top Z = 0.25 mm`**, proud sculpted 5-sepal budding flower calyxes, multi-scale botanical leaf-tuft sculpting, **`0.0%` Open-Sky XY overlap**, and **`100 / 100` EASY (`Ø31 mm` two-finger pinch-clear)** sockets!
  6. **100× Universal 3-Rib Summer Tokens (`Plate 6`)**: `25×` **Sacred Indian Lotus** + `25×` **Festive Indian Marigold (*Genda Phool*)** + `25×` **Night-Blooming Jasmine Star (*Mogra*)** + `25×` **Sacred Peepal Heart Leaf (`Ficus religiosa`)** in **4 neat `5 × 5` quadrants** (`OH50 = 0.00%`, `Ø3.12 mm` shaft + `3× 0.11 mm` ribs = `Ø3.34 mm` crest — **100% cross-swappable with Spring Sakura & Autumn Maple!**).
  7. **Drop-In Turquoise Courtyard Lotus Pool Tile (`Plate 7`)**: `Ø33.2 × 2.34 mm` flat zero-support water inlay with concentric surface ripples and 2 sculpted floating lily-pad reliefs (`OH50 = 0.00%`, 8-min print).

---

## 2. All-in-One Deliverable & 7-Plate Breakdown (`summer_courtyard_a1_plates.3mf`)

All 7 ready-to-slice Bambu Lab A1 plates are consolidated into **`summer_courtyard_a1_plates.3mf` (`12.44 MiB`)** using the native Bambu Studio `3 × 3` plate grid (`15` unique meshes, `111` total build instances, `30 / 30` globally unique object/wrapper IDs; local preview `model.stl` = `18.71 MiB`):

| Plate | Component | Dimensions (`X × Y × Z mm`) | Triangles | Recommended PLA Filament | Pre-Configured Slicer Overrides |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Plate 1** | **Circular Lotus Urli Pot (`V1`)** | `167.0 × 150.6 × 33.15` | `4,738` | Heirloom Terracotta / Bronze | **0 Supports** · 12-Petal Lotus Fluting · 4-Slice Bento Vault · Z=0 Maker's Mark |
| **Plate 2** | **Sandstone Courtyard Flagstone Lid** | `127.5 × 127.2 × 11.55` | `199,690` | Jaipur Warm Sandstone | **0 Supports** · Flagstone Grooves · Pool Basin · Poka-Yoke Mortises & Hex Bosses |
| **Plate 3** | **Baby Indian Elephant (`E1-B`) + Brass Urli** | `20.1×17.0×20.0` & `23.5×23.5×6.4` | `231,490` + `1,296` | Dove Stone / Metallic Brass | **0 Supports** · Refined E1-B Dumbo-Chibi (`5°` head tilt) + 16-Flute Staging Bowl |
| **Plate 4** | **Carved Teak *Mandapa* Pergola (3 parts)** | `54.9×39.2×6.8` (×2) & `79.6×45.8×13.4` | `3,328` total | Dark Carved Indian Teak | **0 Supports** · Left & Right Arches Laid Flat + Stepped *Chhajja* Roof Trellis |
| **Plate 5** | **3× Lush Botanical Shrub Canopies** | `60×55×43`, `62×59×40`, `126×59×38` | `541,056` total | Monsoon Emerald Green (`#3B8642`) | **`Tree (Auto)`**, **`On build plate only`**, **`Top Z = 0.25 mm`**, `15%` Gyroid |
| **Plate 6** | **100× Universal 3-Rib Summer Tokens** | `4× (5×5)` quadrants (`149 mm`) | `4` instanced meshes | Rose Pink · Saffron · Ivory · Leaf Green | **0 Supports** · `25×` Lotus, `25×` Marigold, `25×` Jasmine Star, `25×` Peepal Leaf |
| **Plate 7** | **Turquoise Courtyard Lotus Pool Tile** | `33.2 × 33.2 × 2.34` | `2,002` | Courtyard Turquoise / Aqua | **0 Supports** · 8-min flat drop-in pool with concentric ripples & 2 lily pads |

### *Mandapa* Pergola & 3-Shrub Assembly Key (Count Underside Hub Pips `1..3`)
See [`previews/canopy_assembly_guide.png`](previews/canopy_assembly_guide.png):
1. **Pergola Left (`P-L`) & Right (`P-R`)**: Snap asymmetric bottom tenons (front `5.8 mm` vs back `4.2 mm`, mirrored X offset) straight down into the Sandstone Courtyard Lid mortises.
2. **Pergola Roof Trellis (`Trellis`)**: Drop the 4 blind underside mortises cleanly onto the 4 top pillar tenons.
3. **Shrub 1 (1 hub pip)** → **Left Jasmine Bush** (`Ø11.2 mm` hex @ `0°`): `25` EASY sockets.
4. **Shrub 2 (2 hub pips)** → **Right Hibiscus Bush** (`Ø9.4 mm` hex @ `20°`): `25` EASY sockets.
5. **Shrub 3 (3 hub pips)** → **Bougainvillea Pergola Roof** (dual `Ø9.5 / Ø8.0 mm` hexes @ `0° / 15°`): `50` EASY sockets.

---

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Nozzle / Line Width / Layer Height**: `0.40 mm` nozzle, `0.42 mm` line width, `0.20 mm` Standard layer height (`2` wall loops, `15%` Gyroid infill, Textured PEI `65°C`, PLA `220°C`).
- **Calibrated Clearances**:
  - **Pot `V1` ↔ Circular Sandstone Courtyard Lid**: `0.45 mm` radial slip fit (`r = 64.20` shelf vs `63.75` lid), `+0.38 mm` rear Poka-Yoke lug/finger-lift notch clearance.
  - **Courtyard Lid ↔ Pool / Elephant / Urli / Pergola / Shrubs**: `0.22 mm` pool recess; `0.18 mm` pergola mortises; `0.20 mm` `+Z`-swept pockets cut directly from final meshes.
  - **Pergola Roof Trellis ↔ Side Arches**: `0.18 mm` mortise radial clearance, `0.14 mm` axial shoulder clearance, `43°` pyramidal blind mortise ceiling (`0` supports).
  - **3 Poka-Yoke Shrub Hex Locks**: `Shrub1 = 5.45 / 5.62 mm (0°)`, `Shrub2 = 4.55 / 4.72 mm (20°)`, `Shrub3 = 4.60 / 4.77 mm (0°)` + `3.85 / 4.02 mm (15°)` (`0.17 mm` radial clearance).
  - **Universal 3-Rib Token Interface**: `Ø3.12 mm` shaft + `3× 0.11 mm` longitudinal ribs (`Ø3.34 mm` crest over `2.30 mm`) in `0.050 mm` 5-bin angle-compensated bores (`Z_TOKEN_FRONT_OFFSET = 2.80 mm`).

---

## 4. Programmatic Verification & Collision Audit Results (Post-Maker's-Mark)
- **Maker's Mark (`tools/maker_mark.py`)**: Applied (`subtractive`, `Z = 0` pole-free bottom pedestal foot, `26.0 mm` wide × `0.50 mm` deep) **prior** to all manifold, overhang, and Boolean collision checks.
- **Manifold & Watertightness**: `0` non-manifold edges across all 15 unique meshes (`Blender` + `FreeCAD Mesh.isSolid() == True` & `hasNonManifolds() == False` + `tools/mesh_audit.py` **100% PASS**; `ZMin = 0.0000 mm` on all plates).
- **Overhang Verification (Zero-Support Plates)**:
  - `pot_base` (`V1` + Maker's Mark): **`OH50 = 0.96%`**, **`OH60 = 0.01%`**
  - `courtyard_lid`: **`OH50 = 0.00%`**, **`OH60 = 0.00%`**
  - `lotus_pool`: **`OH50 = 0.00%`**, **`OH60 = 0.00%`**
  - `baby_elephant` (Refined E1-B): **`OH50 = 4.65%`**, **`OH60 = 1.09%`**
  - `brass_urli`: **`OH50 = 0.00%`**, **`OH60 = 0.00%`**
  - `perg_left` / `perg_right` (flat bed): **`OH50 = 0.00%`**, **`OH60 = 0.00%`**
  - `perg_trellis`: **`OH50 = 0.07%`**, **`OH60 = 0.07%`**
  - All 4 Tokens (`sacred_lotus`, `indian_marigold`, `jasmine_star`, `peepal_leaf`): **`OH50 = 0.00%`**, **`OH60 = 0.00%`** (`r_max = 5.43–5.53 mm`)
- **Canopy Open-Sky Overlap (`<= 7.0%` target)**:
  - `Shrub1_LeftJasmine`: **`0.0%`** | `Shrub2_RightHibiscus`: **`0.0%`** | `Shrub3_BougainvilleaRoof`: **`0.0%`**
- **100-Socket 3D Two-Finger Pinch Reachability Audit (`Ø31 mm` EASY / `Ø27 mm` GOOD + `+Z` overhead)**:
  - **`100 / 100` EASY (`Ø31 mm`)**, **`0` GOOD**, **`0` DIFFICULT** (`max_tilt = 74.9°`, `min_bottom_lip = 6.84 mm`, `min_base_dist = 9.45 mm`, `min_token_dist = 11.32 mm > 2 × 5.53 mm` → **every Summer token fits every hole at any spin angle!**).
- **Kinematic `-Z` Drop-In Simulation (`dz = 0.0..10.0 mm`)**: **`0.000000 mm³`** across all 7 courtyard pieces into `courtyard_lid`, `perg_trellis` onto `perg_left`/`perg_right`, and `shrub_roof` onto `perg_trellis`.
- **Exact 3D Boolean Collision Matrix (Seated `0°`, Post-Maker's-Mark)**:
  - **ALL 55 static structural pairs** + `3_shrubs <-> all_100_tokens` + `mandapa_pergola <-> all_100_tokens` + all 100 pairwise tokens: **`0.000000 mm³`**.
- **Anti-Rotation `30°` Hex Locks**: `239.06 mm³` (`Shrub1`), `199.09 mm³` (`Shrub2`), `21.31 mm³` (`Shrub3`).
- **3MF Round-Trip Verification (`export_summer_3mf.py`)**: `12.44 MiB`, `7` plates in `3 × 3` Bambu grid, `30 / 30` globally unique IDs, `15` unique meshes, `111` total build instances verified within Bambu A1 bed bounds.

---

## 5. Iteration Log & Learnings
- **Iteration 1.0 (2026-11-12 — Legacy `summer_yuzu` v2.5)**: Initial single-tree yuzu citrus tree on rectangular pot with flat puddle (`~103 MiB` legacy STLs — purged during v3.5 upgrade).
- **Iteration 2.0 / v3.5 — Concept Exploration & Complete Reinvention (2026-12-03)**:
  - User approved the redesigned ultra-cute chibi-Netsuke **Baby Indian Elephant** and locked the 4 Indian Summer tokens (**Sacred Lotus**, **Indian Marigold**, **Jasmine Star**, **Sacred Peepal Heart Leaf `T4A`**), then asked to explore **non-tree (shrub) architectures** and **brand-new non-boxy heirloom pots**.
  - Rendered 3 non-tree courtyard concepts (`N-A` Mandapa Pergola Bower, `N-B` Stepped Terraced Plinths, `N-C` Jharokha Garden Wall) and 4 brand-new pot silhouettes (`V1` Circular Lotus Urli Cauldron, `V2` Octagonal Charbagh Fountain Basin, `V3` Terracotta Jali Planter, `V4` Pedestal Veranda Planter); user selected **Concept N-A + Pot V1** and approved renaming `variants/summer_yuzu/` → **`variants/summer_courtyard/`**.
- **Iteration 2.1 / v3.5 Final Polish (2026-12-03)**:
  - Upgraded the Mandapa pergola from plain rectangular beams into **carved multi-tier Indian temple architecture** (2-tier lotus plinths, mid-pillar collar rings, scalloped *Ogee* arch corbels, 3-tier *Chhajja* eaves cornice, and 5 pairs of carved rafter-tail brackets — all `0.00%–0.07%` overhang!).
  - Sculpted asymmetric multi-billow botanical silhouettes (`Shrub1` tall 3-tier jasmine, `Shrub2` broad rambling hibiscus, `Shrub3` sweeping 3-crest bougainvillea roof) with tactile leaf-tuft relief, proud 5-sepal budding flower calyxes, tightened crater-free socket clearance bells, crisp 12-petal Urli lotus fluting, and `1.24×` hero Baby Elephant with festive marigold garland.
- **Iteration 2.2 / v3.5.1 — Refined E1-B Ultra-Cute Baby Indian Elephant (2026-12-03)**:
  - Per user review ("can we try to make it cuter?"), sculpted and visually evaluated 3 brand-new chibi plushie candidates (`E1`, `E2`, `E3`) in both diorama preview and raw single-color Dove-Grey Matte PLA, then refined **Option E1-B** to eliminate the under-trunk chest bump completely, sculpt infinitely smooth `C²` rounded Dumbo ears, add a sweet `5°` curious head tilt + zero-overhang upward crown hair swirl, and lower the courtyard pocket depth to a crisp `0.65 mm` (`Z_ELE_BOT = 27.95`) so all splayed chubby front paws & sculpted toes rest proudly on top of the Jaipur sandstone flagstones.
  - Re-verified `0.000000 mm³` collision across all 55 static pairs + 100 tokens + `-Z` drop-in joints, `100/100 EASY` sockets, `FreeCAD isSolid()`, `tools/mesh_audit.py`, and re-packed `summer_courtyard_a1_plates.3mf` (`12.44 MiB`).
  - **Key CAD Learnings**:
    1. *Pole-Free `Z = 0` Bottoms for `maker_mark.py`*: Revolved circular pots have a 120-ray needle-triangle pinwheel at `(0, 0, 0)` that collides with SVG logo engraving; extending the base `-0.35 mm` below `Z = 0` and slicing cleanly with a planar cube `INTERSECT` yields a pole-free bottom face (`0` non-manifold edges after `maker_mark.py`).
    2. *Flat-Bed Flush Poka-Yoke Tenons (`OH50 = 0.00%`)*: Making both base and top pergola tenons flush with the bed-contact face (`x_c ± hx`) with lead-in chamfers strictly on the 3 non-bed faces allows `pergola_left` and `pergola_right` to print 100% flat on PEI with `0.00%` overhang while remaining physically unswappable.
    3. *True Radial Dome Normals on 3D Botanical Shrubs*: Unlike flat bonsai pagoda decks, rounded 3D flowering shrubs need true radial dome normals (`n_sock.z >= 0.26`) paired with 5-bin angle-compensated bores so the entire sunlit front and outer cheeks bloom freely (`100 / 100 EASY Ø31 mm`).
    4. *Sub-Micron Sliver Preservation in `ensure_manifold`*: Aggressive `round(..., 4)` micro-face deletion after Exact Booleans can delete 1 valid sliver triangle and open a 3-edge pinhole; tightening weld/dissolve tolerance to `0.0002 mm` and only pruning exact duplicate stacked faces keeps all 15 meshes 100% watertight in Blender, FreeCAD `isSolid()`, and `mesh_audit.py`.
