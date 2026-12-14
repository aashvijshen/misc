# Project Log: Winter Windswept Alpine Pine (`habit_tree/variants/winter_pine`)

## 1. Goal & Requirements
- **Seasonal Theme**: Winter *Fukinagashi* (Windswept Cliff-Style) Alpine Black Pine — part of the **Four Seasons Heirloom Collection** nested inside `habit_tree/variants/`.
- **Core Requirement**: 100% bespoke seasonal geometry across all 6 modular components, featuring a **flush, completely level pebbley-gravel alpine bed** (zero angling), a front-left faceted glacial ice outcrop, right-anchored windswept plated-bark pine trunk, 5 asymmetric wind-swept wing pads, and 100 6-pointed frost snowflakes for Zero-AMS support-free printing on the **Bambu Lab A1**.
- **Assembly Envelope**: `170.94 × 128.72 × 174.51 mm` (`1,232,598` triangles, `386,030.8 mm³` total solid volume).

## 2. Component Breakdown & Print Plates
| Plate | Component | File (`.FCStd` / `.stl` / Plate) | Dimensions (`X × Y × Z mm`) | Recommended Filament | Key Architectural Details |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Plate 1** | *Mokko* Quatrefoil Tray | `pot_base.*` / `plates/plate1_pot_base.stl` | `153.45 × 109.61 × 29.00` | Deep Cobalt / Slate Blue PLA | 4-lobed Japanese *Mokko* quatrefoil bonsai pot, double waist reveal, 4 faceted feet, `+Y` poka-yoke keyway, `~110 cm³` internal vault |
| **Plate 2** | Level Pebbley-Gravel Bed | `soil_lid.*` / `plates/plate2_soil_lid.stl` | `131.70 × 92.11 × 10.20` | Cool Ash / Dove Grey Matte PLA | **Flush, completely level** alpine river-gravel bed (`Z ≈ 30.2–31.8 mm`, zero angling) packed with ~160 multi-sized river pebbles + `r = 6.28 mm` hex boss |
| **Plate 3** | Glacial Ice Outcrop | `ice_outcrop.*` / `plates/plate3_ice_outcrop.stl` | `38.04 × 27.33 × 15.51` | Translucent / Silk Ice-Cyan PLA | Octagonal frozen-pool plinth (`(-24.5, -6.5)`) + 5 faceted hexagonal crystal spires rising `~15.5 mm` |
| **Plate 4** | *Fukinagashi* Windswept Trunk | `bonsai_trunk.*` / `plates/plate4_bonsai_trunk.stl` | `83.13 × 61.07 × 124.85` | Dark Charcoal / Espresso Bark PLA | Right-anchored base (`TRUNK_BASE_XY = (22.0, 4.0)`) sweeping dramatically toward `-X`, plated *Kuromatsu* pine bark scales, 3 contoured Y-forks (`<= 48.6°` support-free) |
| **Plate 5** | 5 Windswept Wing Pads | `canopy_pads.*` / `plates/plate5_canopy_pads.stl` | `163.65 × 116.34 × 87.45` | Dusty Blue-Spruce / Pine Teal PLA | 5 asymmetric teardrop wind-swept needle cushions tapering toward `-X` (`21 + 18 + 20 + 20 + 21 = 100` `360°`-round finger-open sockets) |
| **Plate 6** | 100 Frost Snowflakes | `snow_crystal.*` / `plates/plate6_100_snow_crystals.stl` | `10.24 × 8.81 × 5.05` (×100) | Pure White / Pearl Ice Silk PLA | Peg-up `Z = 0` 6-pointed dendritic frost snowflake crystals with raised central ridges & `Ø3.24 mm` solid peg (`10 × 10` grid) |

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Nozzle / Line Width / Layer Height**: `0.40 mm` nozzle, `0.42 mm` line width, `0.20 mm` Standard layer height (`0.16 mm` Optional Fine on Plate 6 snowflakes).
- **Supports**: **NONE (`0%` support material across all 6 plates)**.
- **Calibrated Clearances**:
  - Structural Hex Joints (`Trunk <-> Lid`, `Canopy <-> Trunk`): `0.15 mm` radial flat-to-flat clearance (`r_hex = 3.85 mm` tenon in `4.02 mm` socket; `6.28 mm` base boss in `6.45 mm` socket), `0.14 mm` axial shoulder clearance.
  - Daily Snowflake Sockets: `Ø3.24 mm` peg in `360°`-closed `Ø3.54 mm` round cylindrical bore (`0.15 mm` radial clearance, `Z_TOKEN_FRONT_OFFSET = 2.40 mm`).
  - Lid & Ice-Outcrop Drop-In Pockets: `0.25–0.28 mm` radial `+Z`-swept clearance.

## 4. Programmatic Verification & Collision Audit Results
- **Manifold & Watertightness**: `0` non-manifold edges across all 6 parts (`Blender` + `FreeCAD Mesh.isSolid() == True` and `hasNonManifolds() == False` across all `.FCStd` parts and `plate1..6_*.stl` plates; `Z_min = 0.0000 mm` on every plate).
- **Open-Sky Canopy Overlap (`<= 7.0%` target)**:
  - `Pad1_WindsweptLeftWing`: `4.8%` | `Pad2_RightCliffWing`: `0.0%` | `Pad3_BackAlpineWing`: `2.1%` | `Pad4_UpperLeftStreamer`: `1.9%` | `Pad5_WindsweptApex`: `0.0%`.
- **100-Socket `360°` Round Bore & Finger Pinch-Cone Audit**:
  - `100 / 100` sockets verified `360°` closed (`min_bottom_lip = 2.25 mm >= 1.80 mm`), `>= 38 mm` `12.5°` pinch-cone clear, `>= 32 mm` `+Z` sky clear, `min_base = 10.75 mm`, `min_petal = 11.47 mm`.
- **Kinematic Drop-In Simulation (`dz = 0.0, 1.5, 3.0, 4.5, 6.0 mm`)**: `0.000000 mm³` interference across entire vertical seating path.
- **Exact 3D Boolean Collision Matrix (Seated `0°`)**:
  - `pot_base <-> soil_lid`: `0.000000 mm³`
  - `pot_base <-> ice_outcrop`: `0.000000 mm³`
  - `pot_base <-> bonsai_trunk`: `0.000000 mm³`
  - `soil_lid <-> ice_outcrop`: `0.000000 mm³`
  - `soil_lid <-> bonsai_trunk`: `0.000000 mm³`
  - `ice_outcrop <-> bonsai_trunk`: `0.000000 mm³`
  - `bonsai_trunk <-> canopy_pads`: `0.000000 mm³`
  - `canopy_pads <-> all_100_tokens`: `0.000000 mm³`
  - `bonsai_trunk <-> all_100_tokens`: `0.000000 mm³`
- **Anti-Rotation `30°` Hex Lock Verification**: `6.37 mm³` interference across all 5 canopy pads; `609.86 mm³` on trunk base.

## 5. Iteration Log & Learnings
- **Iteration 1.0 (2026-11-12)**:
  - Designed and built complete Winter Windswept Alpine Pine architecture via `build_winter_pine.py` + `../seasonal_engine.py`, replacing any angled cliff lid with a flush, completely level ~160-pebble alpine gravel bed per user feedback.
  - Added underside hex-seat cushions (`sp_seat`) and `Z_TOKEN_FRONT_OFFSET = 2.40 mm` so all 5 asymmetric wind-swept wings achieve `6.37 mm³` `30°` hex twist locks and `0.000000 mm³` exact boolean clearance across all 100 snowflakes.
  - Exported all native `.FCStd` files, `.stl` meshes, `plates/plate1..6_*.stl`, studio renders, and 4-view `previews/diagnostic_views.png` (no `.step` files per workspace rules).
