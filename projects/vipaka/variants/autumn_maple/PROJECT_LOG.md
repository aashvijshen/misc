# Project Log: Autumn Woodland Vipaka v3.5.1 — Option A (`projects/vipaka/variants/autumn_maple`)

## 1. Goal, Micro-Story & Requirements
- **Seasonal Series**: **Variant 1 (Autumn)** of the **Global Four-Seasons Vipaka Bonsai Ritual Sculpture** (`projects/vipaka/variants/autumn_maple`), engineered from the ground up as a completely distinct non-Sakura **Algonquin 3-Tree Maple Grove** while inheriting every flagship **v3.3.2** printability, tolerance, and zero-AMS standard.
- **Micro-Story (*Algonquin Timber Crossing*)**:
  > *Along an Algonquin logging trail where three sinuous red and sugar maples lean over a cool woodland creek, hand-hewn cedar logs bound with riveted iron straps frame an earthy bed of forest loam. A vaulted timber footbridge spans the rippling sky-blue creek toward a hollowed cedar stump bowl — where a smiling woodland squirrel cradles its harvested acorn beside today's waiting maple leaves, golden ginkgo fans, and serrated paper birch leaves.*
- **Target Printer**: **Bambu Lab A1** (`0.40 mm` nozzle, `0.42 mm` line width, `0.20 mm` Standard layer height, Textured PEI plate, Zero-AMS 1-color-per-plate workflow).
- **Locked Option A (v3.5) Architecture (Zero Sakura Clichés!)**:
  1. **Pot `L1` (Algonquin Stacked Round-Log Crib + Vertical Riveted Iron Straps — Plate 1)**: Engineered specifically for **Bambu Studio Fuzzy Skin (`Contour` / `external`, `0.25 mm` thickness, `0.65 mm` point distance)** so the exterior timber logs print with a coarse, hand-hewn woody bark feel (`OH50 = 0.09%`, `OH60 = 0.06%`, zero supports), paired with a **4-Quadrant Bento Vault (`~155 cm³` — 1 bay per token type)**, rear Poka-Yoke alignment lug, and recessed **`Z = 0` subtractive Maker's Mark** (`tools/maker_mark.py`, `26.0 mm` wide × `0.50 mm` deep).
  2. **Smooth-Wall Woodland Creek & Log-Step Floor Lid (`Plate 2`)**: Smooth walls (`0.45 mm` radial slip fit inside Pot `L1` shelf), diagonal sunken creek channel (`0.22 mm` drop-in fit), 5 carved sawn-log stepping rounds, 3 **uniquely sized & clocked Poka-Yoke trunk hex bosses** (`6.28 / 5.05 / 4.10 mm` at `0° / 15° / 30°` — impossible to swap!), and tight `0.20 mm` pockets cut directly from the final 3 trunks, bridge, and cedar stump squirrel.
  3. **Non-Rock Timber Sanctuary (`Plate 3` — 2 Zero-Support Wooden Pieces, ZERO Grey Rock!)**:
     - **Vaulted Timber Footbridge (`plate3a`)**: `43.7°` gabled arch (`OH50 = 0.24%`, `OH60 = 0.24%`, zero supports) spanning cleanly across the diagonal blue creek (`+0.55 mm` min clearance at edges, `+7.1 mm` arch apex daylight), carved deck planks, solid parapet curbs, and 6 corner/midpoint timber bollard posts.
     - **Hollowed Sawn Cedar Stump Bowl + Netsuke Squirrel (`plate3b`)**: Buttressed cedar stump (`Ø21.2 mm`) with concave top staging bowl + concentric tree-ring grooves holding today's tokens, seamlessly joined to a mossy root shelf cradling a Netsuke-grade sitting woodland squirrel holding a 3D acorn (`OH50 = 0.76%`, `OH60 = 0.43%`, zero supports).
  4. **3-Tree *Yose-ue* Algonquin Maple Grove (`Plate 4` — 3 Separate Zero-Support Trunks)**:
     - **T1 Elder Maple** (`r_hex = 6.45 mm`, `0°`, `135.3 mm` tall) — graceful sinuous bonsai S-curve carrying Decks `2, 5, 7`.
     - **T2 Companion Maple** (`r_hex = 5.22 mm`, `15°`, `115.3 mm` tall) — sweeping S-curve across the creek carrying Decks `3, 4, 6`.
     - **T3 Shoreline Sapling** (`r_hex = 4.27 mm`, `30°`, `49.8 mm` tall) — playful leaning sapling carrying Deck `1`.
     - All 3 feature maple bark flutes, spreading *nebari* roots, `<= 42.2°` support-free curved boughs, spur-free `r = 4.55 mm` collars, and clocked `6.35 mm` hex tenons (`15°` steps).
  5. **7× Sleek Horizontally Layered Pagoda Maple-Bough Decks (`Plate 5`)**: Architectural 2-tier scalloped horizontal maple-shingle decks (`~15.6–16.3 mm` total height including grounded hub — dramatically flatter and sleeker than Sakura's tall round clouds!), pre-configured inside `autumn_maple_a1_plates.3mf` with **`Tree (Auto)`**, **`On build plate only`**, **`Top Z = 0.25 mm`**, hidden **`1..7` underside hub ID pips**, crater-free proud bud crowns, `0.050 mm` angle-compensated bores, and **`100 / 100` EASY (`Ø31 mm` two-finger pinch-clear)** sockets (**`0` GOOD, `0` DIFFICULT**).
  6. **100× Universal 3-Rib Reusable Autumn Leaf Tokens (`Plate 6`)**: `25×` **11-Point Canadian Sugar Maple** + `25×` **7-Lobe Red Maple Leaf** + `25×` **Golden Ginkgo Fan Leaf** + `25×` **Serrated Algonquin Paper Birch Leaf** arranged in **4 neat `5 × 5` quadrants** (`OH50 = 0.00–0.14%`, `Ø3.12 mm` shaft + `3× 0.11 mm` ribs = `Ø3.34 mm` crest — **100% all-leaf botanical set, 100% cross-swappable with Spring Sakura!**).
  7. **Drop-In Sky-Blue Woodland Creek Ribbon (`Plate 7`)**: 10-minute flat zero-support print (`OH50 = 0.00%`, `2.27 mm` tall with sinusoidal flowing water ripples) that slots straight into the diagonal woodland channel right under the vaulted Timber Footbridge.

---

## 2. All-in-One Deliverable & 7-Plate Breakdown (`autumn_maple_a1_plates.3mf`)

All 7 ready-to-slice Bambu Lab A1 plates are consolidated into **`autumn_maple_a1_plates.3mf` (`23.87 MiB`)** using the native Bambu Studio `3 × 3` plate grid (`19` unique meshes, `115` total build instances, `38 / 38` globally unique object/wrapper IDs; local preview `model.stl` = `30.01 MiB`):

| Plate | Component | Dimensions (`X × Y × Z mm`) | Triangles | Recommended PLA Filament | Pre-Configured Slicer Overrides |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Plate 1** | **Algonquin Logger Crib Pot (`L1`)** | `155.7 × 111.7 × 24.4` | `17,342` | Matte Cedar / Walnut Brown | **0 Supports** · **Fuzzy Skin: Contour (`external`)**, `0.25 mm` thickness, `0.65 mm` point dist |
| **Plate 2** | **Woodland Creek & Log-Step Floor Lid** | `128.5 × 85.1 × 10.9` | `261,974` | Woodland Loam / Olive Earth | **0 Supports** · Smooth Walls (`0.20–0.22 mm` pockets + `3` unique Poka-Yoke hex locks) |
| **Plate 3** | **Timber Bridge + Cedar Stump Squirrel** | `15.0×30.4×14.9` & `31.4×24.8×19.6` | `1,216` + `149,706` | Warm Birch / Cedar Wood | **0 Supports** · Zero Grey Rock (`43.7°` vaulted arch + hollowed stump bowl) |
| **Plate 4** | **3-Tree *Yose-ue* Algonquin Maple Grove** | `T1 48×45×135` · `T2 50×58×115` · `T3 30×26×50` | `571,830` total | Dark Mahogany / Maple Bark | **0 Supports** (`<= 42.2°` S-curve trunks & boughs, `3` distinct base hex sizes) |
| **Plate 5** | **7× Sleek Pagoda Maple-Bough Decks** | `212.4 × 167.6 × 16.3` (pack) | `990,660` | **Turning Golden-Olive (`#B2A038`)** | **`Tree (Auto)`**, **`On build plate only`**, **`Top Z = 0.25 mm`**, `15%` Gyroid |
| **Plate 6** | **100× Universal 3-Rib Autumn Leaf Tokens** | `4× (5×5)` quadrants (`149 mm`) | `4` instanced meshes | Crimson · Burnt Orange · Gold · Amber | **0 Supports** · `25×` Sugar Maple, `25×` Red Maple, `25×` Ginkgo Fan, `25×` Paper Birch |
| **Plate 7** | **Sky-Blue Woodland Creek Ribbon** | `127.7 × 49.8 × 2.3` | `770` | Sky Blue / Translucent Aqua | **0 Supports** · 10-min flat print, drops cleanly under vaulted Footbridge |

### 3-Tree Grove & 7-Deck Assembly Key (Count Underside Hub Pips `1..7`)
See [`previews/canopy_assembly_guide.png`](previews/canopy_assembly_guide.png):
- **Deck 1 (1 pip)** → **T3 Shoreline Sapling** (`4.27 mm` hex): `Deck1_SaplingLowFL` (`12` sockets)
- **Deck 2 (2 pips)** → **T1 Elder Maple** (`6.45 mm` hex): `Deck2_ElderMidLeft` (`14` sockets)
- **Deck 3 (3 pips)** → **T2 Companion Maple** (`5.22 mm` hex): `Deck3_CompFrontRight` (`14` sockets)
- **Deck 4 (4 pips)** → **T2 Companion Maple** (`5.22 mm` hex): `Deck4_CompBackRight` (`13` sockets)
- **Deck 5 (5 pips)** → **T1 Elder Maple** (`6.45 mm` hex): `Deck5_ElderBackLeft` (`14` sockets)
- **Deck 6 (6 pips)** → **T2 Companion Maple** (`5.22 mm` hex): `Deck6_CompSubCrown` (`15` sockets)
- **Deck 7 (7 pips)** → **T1 Elder Maple** (`6.45 mm` hex): `Deck7_ElderCrownApex` (`18` sockets)

---

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Nozzle / Line Width / Layer Height**: `0.40 mm` nozzle, `0.42 mm` line width, `0.20 mm` Standard layer height (`2` wall loops, `15%` Gyroid infill, Textured PEI `65°C`, PLA `220°C`).
- **Calibrated Clearances**:
  - **Pot ↔ Smooth Creek Floor Lid**: `0.45 mm` radial slip fit (`64.70 × 43.00` inner shelf vs `64.25 × 42.55` lid), `+0.35 mm` rear Poka-Yoke lug clearance.
  - **Floor Lid ↔ Creek / Bridge / Stump / 3 Trunks**: `0.22 mm` creek channel slip fit; `0.20 mm` `+Z`-swept pockets cut from final meshes.
  - **3 Poka-Yoke Grove Trunk Locks**: `T1 = 6.28 / 6.45 mm (0°)`, `T2 = 5.05 / 5.22 mm (15°)`, `T3 = 4.10 / 4.27 mm (30°)` (`0.17 mm` radial clearance).
  - **Canopy Deck Hex Joints**: `r_hex = 3.85 mm` tenon in `4.02 mm` blind socket (`0.15 mm` flat-to-flat), `0.14 mm` axial shoulder clearance, clocked at `15°` steps.
  - **Universal 3-Rib Token Interface**: `Ø3.12 mm` shaft + `3× 0.11 mm` longitudinal ribs (`Ø3.34 mm` crest over `2.30 mm`) in `0.050 mm` angle-compensated bores (`Z_TOKEN_FRONT_OFFSET = 2.80 mm`).

---

## 4. Programmatic Verification & Collision Audit Results (Post-Maker's-Mark)
- **Maker's Mark (`tools/maker_mark.py`)**: Applied (`subtractive`, `Z = 0` bottom plinth, `26.0 mm` wide × `0.50 mm` deep) **prior** to all manifold, overhang, and Boolean collision checks.
- **Manifold & Watertightness**: `0` non-manifold edges across all 13 unique meshes (`Blender` + `FreeCAD Mesh.isSolid() == True` & `hasNonManifolds() == False` + `tools/mesh_audit.py` **100% PASS**; `ZMin = 0.0000 mm` on all plates).
- **Overhang Verification (Zero-Support Plates)**:
  - `pot_base` (`L1` + Maker's Mark): **`OH50 = 0.09%`**, **`OH60 = 0.06%`**
  - `creek_ribbon`: **`OH50 = 0.00%`**, **`OH60 = 0.00%`**
  - `timber_bridge` (`43.7°` vaulted arch): **`OH50 = 0.24%`**, **`OH60 = 0.24%`**
  - `stump_squirrel` (Cedar Stump Bowl + Netsuke Squirrel): **`OH50 = 0.76%`**, **`OH60 = 0.43%`**
  - Tokens: `sugar_maple 0.00%` | `red_maple 0.00%` | `ginkgo_fan 0.14%` | `paper_birch 0.00%`
- **Canopy Open-Sky Overlap (`<= 7.0%` target)**:
  - `Deck1`: `0.6%` | `Deck2`: `1.9%` | `Deck3`: `5.9%` | `Deck4`: `6.1%` | `Deck5`: `5.4%` | `Deck6`: `3.6%` | `Deck7`: `0.0%`
- **100-Socket 3D Two-Finger Pinch Reachability Audit (`Ø31 mm` EASY / `Ø27 mm` GOOD + `+Z` overhead)**:
  - **`100 / 100` EASY (`Ø31 mm`)**, **`0` GOOD**, **`0` DIFFICULT** (`max_tilt = 41.0°`, `min_bottom_lip = 2.25 mm`, `min_base_dist = 10.39 mm`, `min_token_dist = 11.29 mm > 2 × 5.63 mm` → **every Autumn token fits every hole at any spin angle!**).
- **Kinematic `-Z` Drop-In Simulation (`dz = 0.0..10.0 mm`)**: **`0.000000 mm³`** across all 7 decks onto 3 trunks AND creek, bridge, stump/squirrel, and 3 trunks into smooth-wall woodland lid.
- **Exact 3D Boolean Collision Matrix (Seated `0°`, Post-Maker's-Mark)**:
  - **ALL 18 assembly pairs** + pairwise decks + pairwise trunks + pairwise 100 tokens: **`0.000000 mm³`**.
- **Anti-Rotation `30°` Hex Locks**: `8.84 mm³` on all 7 decks (`Deck1..Deck7`); `151.17 mm³` (`T1 Elder`), `188.78 mm³` (`T2 Companion`), `140.11 mm³` (`T3 Sapling`).
- **3MF Round-Trip Verification (`export_autumn_3mf.py`)**: `23.87 MiB`, `7` plates in `3 × 3` Bambu grid, `38 / 38` globally unique IDs, `19` unique meshes, `115` total build instances verified within A1 bed bounds.

---

## 5. Iteration Log & Learnings
- **Iteration 1.0 (2026-11-12)**: Initial v2.5 Tokoname tray + flat puddle + 100 5-point maple leaves (`~140 MiB` legacy STLs).
- **Iteration 2.0 / v3.4 (2026-12-02)**: Upgraded to Logger Crib Pot `L1` (Fuzzy Skin `0.25 mm`), 4 locked `25×` Autumn tokens, Netsuke Squirrel Sanctuary, single `.3mf`, and legacy cleanup. User reviewed renders and noted that everything above Pot `L1` still echoed Sakura's silhouette (single central tree, grey rock pad, green moss, tall round puffs).
- **Iteration 3.0 / v3.5 — Option A: Algonquin 3-Tree Maple Grove (2026-12-03)**:
  - Complete non-Sakura sculptural reinvention above Pot `L1`: replaced single central trunk with **3 separate Poka-Yoke *Yose-ue* S-curve Maple Trunks**, replaced tall round cloud puffs with **7 sleek horizontally layered 2-tier Pagoda Maple-Bough Decks**, replaced green Kyoto moss with earthy woodland loam + **5 sawn-log stepping rounds** + **diagonal Sky-Blue Woodland Creek Ribbon (`Plate 7`)**, and eliminated grey rock completely in favor of a **43.7° Vaulted Timber Footbridge** + **Hollowed Sawn Cedar Stump Staging Bowl + Netsuke Squirrel (`Plate 3`)**.
- **Iteration 3.1 / v3.5.1 — Paper Birch 4th Leaf & G1 Turning Golden-Olive Canopy (2026-12-03)**:
  - Replaced the Orange Mum blossom token with the serrated, chevron-veined **Algonquin Paper Birch Leaf** (`token_paper_birch`, `9.1 × 10.4 × 5.6 mm`, `OH50 = 0.00%`, `r_max = 5.45 mm`), unifying all 100 Autumn tokens into an authentic 100% woodland leaf quartet (`25×` each).
  - Shifted the 7 Pagoda Maple Decks from Harvest Ochre (`#D48832`) to **G1 Turning Golden-Olive (`#B2A038`)** in both studio previews and Plate 5 `.3mf` filament metadata so all 4 warm red/orange/gold leaves pop crisply against the turning-autumn canopy.
  - Re-verified `0.000000 mm³` collision across all 18 pairs + 100 tokens, `FreeCAD isSolid()`, `tools/mesh_audit.py`, and 7-plate `.3mf` (`23.87 MiB`).
  - **Key CAD Learnings**:
    1. *Avoiding Coplanar Bottom Booleans & Buried Ring Grooves*: Staggering the cedar stump (`z_bot - 0.80`) and root shelf (`z_bot - 0.60`) before unioning + slicing cleanly at `z_bot`, and placing concentric tree-ring torus grooves at the exact concave bowl floor height `z_bowl(r)`, eliminated 85 non-manifold edges cleanly (`0` non-manifold edges, `OH50 = 0.76%`).
    2. *Sleek Pagoda Deck Packing Without Step-Wall Moats*: Keeping the upper pagoda tier as a crisp `+2.6 mm` architectural step (rather than a `5.5 mm` vertical cliff that trips `ok_air` across the lower terrace) paired with **KDTree-accelerated Hex-Lattice-Guided Packing** unlocked `104+` pinch-clear capacity (`100 / 100 EASY Ø31 mm`, `max_tilt = 41.0°`, `<= 6.1%` XY roof overlap).
    3. *Vaulted Bridge Arch vs Diagonal Creek Skew*: Accounting for the creek's diagonal slope across the `11.3 mm` bridge width (`half_arch = 7.40 mm`, `arch_rise = 7.75 mm` → `43.7°`) eliminated a `0.62 mm³` north abutment graze and guaranteed `+0.55..+7.1 mm` clearance over the blue water at `OH50 = 0.24%`.
    4. *Organic S-Curve Grove Silhouette*: Replacing straight vertical trunk segments with sinuous bonsai S-curves (`<= 42.2°` max slope) and bowed mid-elbows transformed the 3-tree grove from stiff verticals into a harmonious museum-grade Algonquin canopy while keeping all 7 deck mounts and `0.000000 mm³` clearances intact.
