# Project Log: Summer Golden *Yuzu* Citrus Grove (`habit_tree/variants/summer_yuzu`)

## 1. Goal & Requirements
- **Seasonal Theme**: Summer *Hōkidachi* (Broom/Goblet-Style) Golden *Yuzu* Citrus Grove — part of the **Four Seasons Heirloom Collection** nested inside `habit_tree/variants/`.
- **Core Requirement**: 100% bespoke seasonal geometry across all 6 modular components (zero shared meshes with Spring Sakura), preserving the calibrated mechanical interfaces, `100`-day press-fit habit tracking ritual, hidden `~110 cm³` pot storage vault, flush level lid, and Zero-AMS split-by-color support-free printing on the **Bambu Lab A1**.
- **Assembly Envelope**: `162.52 × 112.87 × 174.12 mm` (`1,278,176` triangles, `426,580.5 mm³` total solid volume).

## 2. Component Breakdown & Print Plates
| Plate | Component | File (`.FCStd` / `.stl` / Plate) | Dimensions (`X × Y × Z mm`) | Recommended Filament | Key Architectural Details |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Plate 1** | Mediterranean *Cotto* Planter | `pot_base.*` / `plates/plate1_pot_base.stl` | `150.89 × 105.22 × 29.00` | Matte Terracotta PLA | 16-flute scalloped belly, corded waist band, rolled lip, 4 round bun feet, `+Y` poka-yoke keyway, `~110 cm³` internal vault |
| **Plate 2** | Level Raked *Karesansui* Lid | `soil_lid.*` / `plates/plate2_soil_lid.stl` | `128.65 × 87.77 × 10.20` | Warm Ivory / Cream Matte PLA | Flush, completely level Zen sand bed (`Z ≈ 30.2–31.3 mm`, zero angling), concentric raked gravel waves, `r = 6.28 mm` hex trunk boss |
| **Plate 3** | 5-Stone Curved Stepping Path | `stepping_stones.*` / `plates/plate3_stepping_stones.stl` | `70.54 × 24.46 × 3.80` | Charcoal Slate Matte PLA | Single-piece connected sub-sand plinth + 5 proud beveled flagstones curving in front of the root flare |
| **Plate 4** | *Hōkidachi* Twisted Trunk | `bonsai_trunk.*` / `plates/plate4_bonsai_trunk.stl` | `83.06 × 47.14 × 121.35` | Warm Olivewood / Chestnut PLA | Central goblet trunk (`TRUNK_BASE_XY = (2.0, 5.0)`), spirally-twisted orchard woodgrain flutes, 4+1 goblet boughs + 6 contoured Y-forks (`<= 49°` support-free) |
| **Plate 5** | 5 Clustered Rosette Domes | `canopy_pads.*` / `plates/plate5_canopy_pads.stl` | `156.83 × 101.37 × 82.52` | Deep Citrus Leaf Green PLA | 5 lush 16-rosette topiary domes (`20 + 20 + 19 + 19 + 22 = 100` `360°`-round finger-open sockets) laid flat at `Z = 0` |
| **Plate 6** | 100 Golden *Yuzu* Fruits | `yuzu_fruit.*` / `plates/plate6_100_yuzu_fruits.stl` | `9.88 × 9.88 × 5.45` (×100) | Sunshine Yellow / Mandarin Silk PLA | Peg-up `Z = 0` 8-fluted plump 3D citrus orbs with blossom-end dimple & `Ø3.24 mm` solid peg (`10 × 10` grid) |

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Nozzle / Line Width / Layer Height**: `0.40 mm` nozzle, `0.42 mm` line width, `0.20 mm` Standard layer height (`0.16 mm` Optional Fine on Plate 6 fruits).
- **Supports**: **NONE (`0%` support material across all 6 plates)**.
- **Calibrated Clearances**:
  - Structural Hex Joints (`Trunk <-> Lid`, `Canopy <-> Trunk`): `0.15 mm` radial flat-to-flat clearance (`r_hex = 3.85 mm` tenon in `4.02 mm` socket; `6.28 mm` base boss in `6.45 mm` socket), `0.14 mm` axial shoulder clearance.
  - Daily Fruit Sockets: `Ø3.24 mm` peg in `360°`-closed `Ø3.54 mm` round cylindrical bore (`0.15 mm` radial clearance).
  - Lid & Stepping-Path Drop-In Pockets: `0.25–0.28 mm` radial `+Z`-swept clearance.

## 4. Programmatic Verification & Collision Audit Results
- **Manifold & Watertightness**: `0` non-manifold edges across all 6 parts (`Blender BMVert/BMEdge` + `FreeCAD Mesh.isSolid() == True` and `hasNonManifolds() == False` across all `.FCStd` parts and `plate1..6_*.stl` plates; `Z_min = 0.0000 mm` on every plate).
- **Open-Sky Canopy Overlap (`<= 7.0%` target)**:
  - `Pad1_OrchardFrontLeft`: `1.9%` | `Pad2_OrchardFrontRight`: `3.2%` | `Pad3_OrchardBackLeft`: `4.7%` | `Pad4_OrchardBackRight`: `4.0%` | `Pad5_OrchardApexDome`: `0.0%`.
- **100-Socket `360°` Round Bore & Finger Pinch-Cone Audit**:
  - `100 / 100` sockets verified `360°` closed (`min_bottom_lip = 2.25 mm >= 1.80 mm`), `>= 38 mm` `12.5°` pinch-cone clear, `>= 32 mm` `+Z` sky clear, `min_base = 11.16 mm`, `min_petal = 11.76 mm`.
- **Kinematic Drop-In Simulation (`dz = 0.0, 1.5, 3.0, 4.5, 6.0 mm`)**: `0.000000 mm³` interference across entire vertical seating path.
- **Exact 3D Boolean Collision Matrix (Seated `0°`)**:
  - `pot_base <-> soil_lid`: `0.000000 mm³`
  - `pot_base <-> stepping_stones`: `0.000000 mm³`
  - `pot_base <-> bonsai_trunk`: `0.000000 mm³`
  - `soil_lid <-> stepping_stones`: `0.000000 mm³`
  - `soil_lid <-> bonsai_trunk`: `0.000000 mm³`
  - `stepping_stones <-> bonsai_trunk`: `0.000000 mm³`
  - `bonsai_trunk <-> canopy_pads`: `0.000000 mm³`
  - `canopy_pads <-> all_100_tokens`: `0.000000 mm³`
  - `bonsai_trunk <-> all_100_tokens`: `0.000000 mm³`
- **Anti-Rotation `30°` Hex Lock Verification**: `5.28–6.37 mm³` interference on all 5 canopy pads; `484.49 mm³` on trunk base.

## 5. Iteration Log & Learnings
- **Iteration 1.0 (2026-11-12)**:
  - Designed and built complete Summer Golden *Yuzu* Citrus Grove architecture via `build_summer_yuzu.py` + `../seasonal_engine.py`.
  - Routed the 5-stone slate stepping-stone arc cleanly across the front-south raked sand (`y = -31.5 .. -18.0 mm`) ahead of the 5 *nebari* roots, eliminating a `60.6 mm³` root-tip graze and showcasing the full flagstone curve in front view.
  - Exported all native `.FCStd` files, `.stl` meshes, `plates/plate1..6_*.stl`, studio renders, and 4-view `previews/diagnostic_views.png` (no `.step` files per workspace rules).
