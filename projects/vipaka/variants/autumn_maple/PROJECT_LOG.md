# Project Log: Autumn Crimson *Momiji* Maple (`habit_tree/variants/autumn_maple`)

## 1. Goal & Requirements
- **Seasonal Theme**: Autumn *Sōkan* (Twin-Trunk Mother & Pond-Leaning Daughter) Crimson *Momiji* Maple — part of the **Four Seasons Heirloom Collection** nested inside `habit_tree/variants/`.
- **Core Requirement**: 100% bespoke seasonal geometry across all 6 modular components, featuring a **flush, completely level forest-loam lid** (zero angling), a **large (`64.07 × 35.91 mm`), organic, shapeless sky-blue rainwater puddle** with dual concentric raindrop ripples, a twin-trunk maple architecture with 7 star-scalloped pagoda fans, and 100 5-pointed *Momiji* maple leaves for Zero-AMS support-free printing on the **Bambu Lab A1**.
- **Assembly Envelope**: `180.67 × 138.35 × 176.44 mm` (`1,437,572` triangles, `414,553.0 mm³` total solid volume).

## 2. Component Breakdown & Print Plates
| Plate | Component | File (`.FCStd` / `.stl` / Plate) | Dimensions (`X × Y × Z mm`) | Recommended Filament | Key Architectural Details |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Plate 1** | *Tokoname* 8-Faceted Tray | `pot_base.*` / `plates/plate1_pot_base.stl` | `143.84 × 102.74 × 29.00` | Dark Charcoal / Slate Stoneware PLA | 8-faceted chamfered octagonal-oval bonsai tray, angular bracket feet, `+Y` poka-yoke keyway, `~110 cm³` internal leaf vault |
| **Plate 2** | Level Forest-Loam Lid | `soil_lid.*` / `plates/plate2_soil_lid.stl` | `124.38 × 87.59 × 10.20` | Olive Moss / Forest Loam Matte PLA | **Flush, completely level** soil bed (`Z ≈ 30.8–31.8 mm`, zero angling) with custom shoreline basin & `r = 6.28 mm` hex trunk boss |
| **Plate 3** | Shapeless Rainwater Puddle | `zen_puddle.*` / `plates/plate3_zen_puddle.stl` | `64.07 × 35.91 × 2.71` | Sky-Blue / Translucent Aqua Silk PLA | Large, irregular, organic rainwater puddle wrapping naturally below the leaning daughter trunk with dual concentric raindrop ripples |
| **Plate 4** | *Sōkan* Twin-Trunk Maple | `bonsai_trunk.*` / `plates/plate4_bonsai_trunk.stl` | `98.66 × 74.24 × 128.85` | Warm Mahogany / Red-Bark Brown PLA | Tall Mother trunk + pond-leaning Daughter trunk splitting from shared *nebari* (`(-24.5, 3.5)`), smooth maple woodgrain flutes, 4 contoured Y-forks (`<= 49.6°` support-free) |
| **Plate 5** | 7 Pagoda Maple Leaf Fans | `canopy_pads.*` / `plates/plate5_canopy_pads.stl` | `178.36 × 134.40 × 97.96` | Amber Gold / Ochre Autumn PLA | 7 star-scalloped 10-lobe pagoda maple fans (`17 + 17 + 13 + 15 + 14 + 11 + 13 = 100` `360°`-round finger-open sockets) laid flat at `Z = 0` |
| **Plate 6** | 100 *Momiji* Maple Leaves | `maple_leaf.*` / `plates/plate6_100_maple_leaves.stl` | `8.58 × 8.05 × 5.05` (×100) | Crimson Scarlet / Vermilion Red PLA | Peg-up `Z = 0` 5-pointed palmate *Momiji* maple leaves with raised veins, stem tab & `Ø3.24 mm` solid peg (`10 × 10` grid) |

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Nozzle / Line Width / Layer Height**: `0.40 mm` nozzle, `0.42 mm` line width, `0.20 mm` Standard layer height (`0.16 mm` Optional Fine on Plate 6 maple leaves).
- **Supports**: **NONE (`0%` support material across all 6 plates)**.
- **Calibrated Clearances**:
  - Structural Hex Joints (`Trunk <-> Lid`, `Canopy <-> Trunk`): `0.15 mm` radial flat-to-flat clearance (`r_hex = 3.85 mm` tenon in `4.02 mm` socket; `6.28 mm` base boss in `6.45 mm` socket), `0.14 mm` axial shoulder clearance.
  - Daily Leaf Sockets: `Ø3.24 mm` peg in `360°`-closed `Ø3.54 mm` round cylindrical bore (`0.15 mm` radial clearance, `Z_TOKEN_FRONT_OFFSET = 2.35 mm`).
  - Lid & Rainwater-Puddle Drop-In Pockets: `0.25–0.28 mm` radial `+Z`-swept clearance.

## 4. Programmatic Verification & Collision Audit Results
- **Manifold & Watertightness**: `0` non-manifold edges across all 6 parts (`Blender` + `FreeCAD Mesh.isSolid() == True` and `hasNonManifolds() == False` across all `.FCStd` parts and `plate1..6_*.stl` plates; `Z_min = 0.0000 mm` on every plate).
- **Open-Sky Canopy Overlap (`<= 7.0%` target)**:
  - `Pad1_MotherLowLeft`: `4.3%` | `Pad2_DaughterLowFront`: `5.3%` | `Pad3_DaughterBackRight`: `3.3%` | `Pad4_MotherMidBackLeft`: `2.6%` | `Pad5_MotherBackCenter`: `0.0%` | `Pad6_DaughterSubCrown`: `2.3%` | `Pad7_MotherCrownApex`: `0.0%`.
- **100-Socket `360°` Round Bore & Finger Pinch-Cone Audit**:
  - `100 / 100` sockets verified `360°` closed (`min_bottom_lip = 2.25 mm >= 1.80 mm`), `>= 38 mm` `12.5°` pinch-cone clear, `>= 32 mm` `+Z` sky clear, `min_base = 12.65 mm`, `min_petal = 13.11 mm`.
- **Kinematic Drop-In Simulation (`dz = 0.0, 1.5, 3.0, 4.5, 6.0 mm`)**: `0.000000 mm³` interference across entire vertical seating path.
- **Exact 3D Boolean Collision Matrix (Seated `0°`)**:
  - `pot_base <-> soil_lid`: `0.000000 mm³`
  - `pot_base <-> zen_puddle`: `0.000000 mm³`
  - `pot_base <-> bonsai_trunk`: `0.000000 mm³`
  - `soil_lid <-> zen_puddle`: `0.000000 mm³`
  - `soil_lid <-> bonsai_trunk`: `0.000000 mm³`
  - `zen_puddle <-> bonsai_trunk`: `0.000000 mm³`
  - `bonsai_trunk <-> canopy_pads`: `0.000000 mm³`
  - `canopy_pads <-> all_100_tokens`: `0.000000 mm³`
  - `bonsai_trunk <-> all_100_tokens`: `0.000000 mm³`
- **Anti-Rotation `30°` Hex Lock Verification**: `6.37 mm³` interference across all 7 canopy pads (`Pad1..Pad7`); `715.97 mm³` on trunk base.

## 5. Iteration Log & Learnings
- **Iteration 1.0 (2026-11-12)**:
  - Designed and built complete Autumn Crimson *Momiji* Maple architecture via `build_autumn_maple.py` + `../seasonal_engine.py`, featuring a flush, level forest-loam lid and an enlarged (`64.07 × 35.91 mm`), organic, shapeless rippled rainwater puddle per user feedback.
  - **Key CAD Learnings**:
    1. *Blender 5.0 Voxel Remesh Parity*: Joining overlapping closed icospheres before `VOXEL` remesh can create internal hollow bubbles at even-overlap depths (`Depth = 2`); calling `ensure_manifold(..., check_single_island=True)` post-remesh removes internal void shells, and boolean-unioning (`EXACT`) underside hex-seat cushions post-remesh guarantees dense `360°` hex walls.
    2. *Post-Inflate Tenon-Zone Protection*: Subtracting `r = 13.5 mm` socket-seat protection cylinders from `tr_clr` *after* `make_inflated_cutter(core_trunk)` (rather than before `DISPLACE` + `VOXEL`) prevents voxel remesh from refilling boolean cavities and ensures `6.37 mm³` `30°` hex locks across all 7 pads.
