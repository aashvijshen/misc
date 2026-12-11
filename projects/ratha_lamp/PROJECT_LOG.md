# Project: Ratha Lamp — Hampi Stone Chariot Heritage Light (`ratha_lamp`)

![Twilight Look-B Hero Render](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/twilight_look_b_hero.png)
![Craft Closeup: Lotus Wheels, Kumuda Teeth & Side Maker's Mark](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/craft_closeup_wheels_and_mark.png)
![4-View Diagnostic Sheet](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/diagnostic_views.png)
![Bambu Lab A1 4-Plate Layout](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/a1_3mf_plates_sheet.png)

---

## 1. Goal & Requirements
- **Purpose**: Recreate the iconic **Stone Chariot of Hampi's Vitthala Temple** (complete with its historically reconstructed Vijayanagara *Dravida Vimana* tower, inspired by the Esmaric Vijaya Lamp) as a museum-detail, modular, zero-support tabletop heritage lamp for the **Bambu Lab A1**, elevated with **Look B — Subtle Sanctum Bleeding Light** (a warm `2200K` *diya*-like glow emanating from inside the recessed *garbhagriha* sanctum doorway and rim-lighting the open pillared *mandapa* colonnade).
- **Two-Stage Parametric Roadmap** (single canonical generator `build_ratha_lamp.py` supports both `--mode test` and `--mode hero`):
  - **Stage 1 — Test & Finishing Practice Edition (`--mode test`, Current Build):**
    - Stone Chariot height: **`125.4 mm`** (`137.5 mm` with `12.0 mm` Timber Plinth; **`237.6 mm`** full lamp with tapered woven-linen drum shade).
    - Footprint: **`112.0 × 104.0 mm`** plinth (`100.0 × 92.0 mm` stone *Upapitha* pedestal; `Ø36.0 mm` monolithic lotus wheels; `Ø151.4 × 100.0 mm` drum shade).
    - Lighting: **Dual standard `Ø37.5 mm` LED Tealights** (Tealight #1 inside the hollow *Garbhagriha* sanctum well with `Ø26 mm` underside finger switch port for Look B; Tealight #2 seated in the recessed *Vimana* crown cup inside the drum shade for raking downlight).
  - **Stage 2 — Full-Scale Hero Table Lamp (`--mode hero`, scale `1.80×`):**
    - Stone Chariot height: **`~225.7 mm`** (`~247.3 mm` with plinth; **`~397 mm`** full lamp with `Ø240 mm` shade).
    - Lighting: **Option 1 (`5V` USB Dual-Zone Dimmer + COB ring + amber sanctum LED)** or **Option 2 (`3W–7W` cool-running LED bulb + M10 hollow threaded rod)** via built-in central conduit; swappable from 3D-printed plinth onto a real cut pine/teak wooden slab.
- **Target Printer**: **Bambu Lab A1** (`256 × 256 × 256 mm` Textured PEI plate, Zero-AMS, Zero-Support):
  - **Stage 1 Test Edition (`--mode test`)**: **100% single-nozzle `0.40 mm`** (`0.12 mm` HQ + `Arachne` on Plates 3–4, `~12–14 hrs` total, zero nozzle swap!).
  - **Stage 2 Hero Edition (`--mode hero`)**: Supports either **All-`0.40 mm`** (`~35 hrs`, best commercial `₹/printer-hr`) or **Hybrid `0.40 mm` + `0.20 mm`** (`0.20 mm` reserved for collector/master-mold detail on Wheels, *Mandapa*, *Kapota* & *Vimana*).
- **Target Material & Weighting**:
  - Premium **Matte PLA** (*Bambu PLA Matte Desert Tan* / *eSUN ePLA-Matte Almond Yellow* / *Polymaker PolyTerra Savannah Yellow*) or regular PLA primed with White Acrylic Gesso + burnt-umber wash + cream dry-brush (see [`FINISHING_AND_HARDWARE_GUIDE.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/FINISHING_AND_HARDWARE_GUIDE.md)).
  - **Luxury Heavy Feel**: `30%` Gyroid infill across structural & stone plates PLUS **3 concealed top-fill ballast wells** inside `Timber_Plinth_Base` (for steel M8/M10 nuts, washers, or dry plaster).
- **Maker's Mark**: **`cartouche`** mode (flush raised emblem inside recessed stadium pocket) applied via `tools/maker_mark.py` centered on the **Right Side (`+X`) vertical stone frieze bay** of `upapitha_stone_pedestal.stl` (`width = 18.0 mm`, `depth = 0.55 mm` on Stage 1 Test; `30.0 mm × 0.70 mm` on Hero), flanked symmetrically by sculpted lotus-diamond relief bays.

---

## 2. Component Breakdown (10 Unique Parametric Parts, 16 Printed Instances across 4 Plates)
- [x] **Plate 1 (`0.40 mm`, Walnut/Brown PLA, `30%` Gyroid, `0` supports):**
  - `timber_plinth_base.stl` (`1×`): Chamfered `112 × 104 × 12 mm` plinth with 3 concealed top-fill ballast wells, `Ø26 mm` underside tealight switch access / M10 port, rear `45°` gabled wire slot, `4× Ø10.4 mm` silicone bumper recesses, and `4×` wood-swap tapered registration lugs.
  - `wheel_axle_pin.stl` (`4×`): Printed flat on side (`100%` solid) for maximum horizontal layer-grain shear strength; hexagonal/diamond `45°`-roofed key profile clocks all 4 wheels cleanly.
- [x] **Plate 2 (`0.40 mm`, Warm Ivory/White PLA, `1.26 mm` translucent walls, `0` supports):**
  - `linen_drum_shade.stl` (`1×`): `Ø151.4 → Ø128 × 100 mm` tapered drum shade with `120` delicate vertical woven-linen micro-ribs, rolled top/bottom borders, and a flat-on-bed (`Z = 0`) 3-arm spider mount leaving `>82%` open bottom annulus for raking downlight.
  - `sanctum_diffuser_core.stl` (`1×`): `36`-fluted `1.26 mm` translucent inner sanctum lantern + vertical `+Y` anti-rotation key spline that simultaneously diffuses Tealight #1 into Look-B warmth *and* concentrically aligns Carriage, *Mandapa*, *Kapota*, and *Vimana*.
- [x] **Plate 3 (`0.40 mm` + `Arachne` [Test] / optional `0.20 mm` [Hero], Desert Tan Matte PLA, `30%` Gyroid, `0` supports):**
  - `upapitha_stone_pedestal.stl` (`1×`): `100 × 92 × 13 mm` stepped chamfered stone pedestal with recessed alternating diamond-lotus & temple-pilaster relief bays on all 4 sides, central `Ø39.8 mm` Tealight #1 seating well, and the **Right Side (`+X`) `cartouche` Maker's Mark**.
  - `carriage_adhishthana.stl` (`1×`): Cruciform *Pancharatha* lower carriage with wavy *padma* foot, full-perimeter chiseled `45°` diamond-faceted *tripatta kumuda* stone teeth, end-face octagonal yoke bosses & `4×` corbel brackets, broadside vertically-ribbed axle drum, `4×` keyed wheel pads/sockets, `3` cascading `≤42°` ledges with fluted *kantham* reeds, and miniature central *kudu* balconies.
  - `lotus_wheel.stl` (`4×`): Printed **FLAT face-up** (`57,056` triangles per wheel, `288 × 96` exact polar heightfield!) featuring beveled chiseled tire rim, `48`-pearl outer beaded cord ring, `12`-wave braided sinuous floral vine-scroll channel, inner filigree ring, `12 + 12` double-layered sculpted lotus petals with convex mid-ribs, proud turned conical *nabhi* hub, and a `45°`-peaked rear hex socket with `≥2.2 mm` solid hub wall.
- [x] **Plate 4 (`0.40 mm` + `Arachne` [Test] / optional `0.20 mm` [Hero], Desert Tan Matte PLA, `30%` Gyroid, `0` supports):**
  - `mandapa_colonnade.stl` (`1×`): Stepped stylobate floor with central arched *kudu* niches & flanking miniature corner shrines, **`16` freestanding 9-tier sculpted Vijayanagara pillars** (stepped *pitha*, *saduram*, fluted octagonal *kattu*, *malasthana* band, *kumbha* capital, `45°` flared *pushpa-potika* brackets), `4` projected *garbhagriha* temple doorways with `45°` corbelled arches, and `4` diagonal corner colonnade rim-light slits (Look B).
  - `kapota_eaves_cornice.stl` (`1×`): Printed **INVERTED (`0.00 mm²` overhang!)** so the bold cantilevered eaves + rhythmic dentil/*kudu*/*yali* perimeter balustrade and 2-terrace stepped Hampi roof shoulder print completely support-free.
  - `vimana_temple_tower.stl` (`1×`): Reconstructed Vijayanagara *Dravida Vimana* with `4` central projected horseshoe-arch *shala* pavilions (containing sculpted miniature deity silhouettes), `4` corner *kuta* miniature domed shrines, underside `45°`-V-roofed annular diffuser groove, top `Ø39.8 mm` Tealight #2 cup, `Ø10.8 mm` central conduit, and drum shade collar.

---

## 3. Parametric Design Variables & Tolerances (`build_ratha_lamp.py`)

| Parameter | Stage 1 Test (`scale=1.0`) | Stage 2 Hero (`scale=1.8`) | Rationale |
| :--- | :---: | :---: | :--- |
| `fit_clear` | `0.22 mm` | `0.22 mm` | Absolute radial slip/press clearance for stacked tier lugs, hex wheel pins & key splines |
| `loose_clear` | `0.30 mm` | `0.30 mm` | Smooth drop-in clearance for translucent diffuser core & drum shade spider collar |
| `z_eps` | `0.06 mm` | `0.06 mm` | Explicit CAD Z-seating separation guaranteeing `0.000000 mm³` Boolean collision audit |
| `diffuser_wall` / `shade_wall` | `1.26 mm` | `1.26 mm` | `3` solid perimeters @ `0.42 mm` (`0.40 mm` nozzle) — rigid & evenly translucent |
| `tealight_bore_r` | `19.9 mm` (`Ø39.8 mm`) | `22.0 mm` (`Ø44.0 mm`) | Drop-in pocket for standard `Ø37.5 mm` LED tealights (Test) / `5V` COB or E27 mount (Hero) |
| `mark_w` / `mark_depth` | `18.0 mm` / `0.55 mm` | `30.0 mm` / `0.70 mm` | Flush `cartouche` Maker's Mark centered in Right (`+X`) *Upapitha* stone frieze bay |

---

## 4. Verification Summary (Post-Maker's-Mark DFM + 17-Pair EXACT Boolean Collision Audit)

Verified programmatically via [`verification_report.json`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/verification_report.json) (**10/10 parts `0` non-manifold / `0` boundary edges**, **17/17 mating pairs = `0.000000 mm³` interference**):

| Printable STL (`parts/`) | Print Orientation | BBox (`mm`) | Tris | Volume (`cm³`) | Bed Area (`mm²`) | `nm / bd` | Overhang Notes (`0` Supports) |
| :--- | :--- | :---: | ---: | ---: | ---: | :---: | :--- |
| `timber_plinth_base.stl` | Upright `Z=0` | `112.0 × 104.0 × 14.8` | `1,488` | `119.19` | `10,290.0` | `0 / 0` | `0` real overhangs (only `0.45 mm` shallow foot pads) |
| `upapitha_stone_pedestal.stl` | Upright `Z=0` | `100.0 × 92.0 × 15.6` | `5,250` | `102.19` | `8,224.6` | `0 / 0` | `OH60 = 15.7 mm²` (tiny `0.55 mm` Maker's Mark recess lip) |
| `carriage_adhishthana.stl` | Upright `Z=0` | `78.0 × 69.6 × 40.6` | `11,484` | `120.06` | `3,020.4` | `0 / 0` | `OH50/OH60 = 9.63 mm²`; **0 floating islands**; brackets, yoke cradle, ribs & 3 ledges `≤43°` |
| `lotus_wheel.stl` (`×4`) | **FLAT Face-Up** | `36.0 × 36.0 × 10.6` | `57,056` | `4.37` | `941.9` | `0 / 0` | **`OH50 = 0.00 mm²`** (peaked `45°` rear hex socket!) |
| `wheel_axle_pin.stl` (`×4`) | **FLAT on Side** | `7.6 × 6.4 × 5.1` | `44` | `0.16` | `11.9` | `0 / 0` | **`OH50 = 0.00 mm²`** |
| `mandapa_colonnade.stl` | Upright `Z=0` | `73.4 × 66.6 × 38.0` | `10,818` | `58.41` | `3,020.6` | `0 / 0` | `OH60 = 22.3 mm²`; all 16 pillars & 4 corbel doorways `≤45°` |
| `kapota_eaves_cornice.stl` | **INVERTED `Z=0`** | `86.4 × 78.4 × 14.2` | `3,800` | `51.64` | `2,936.2` | `0 / 0` | **`oh46/OH50/OH60 = 0.00 mm²`** (incl. `Z=0`! `1.0 mm` vertical bed collar + `39.5°`/`42.6°` terraces) |
| `vimana_temple_tower.stl` | Upright `Z=0` | `67.6 × 59.3 × 25.0` | `5,128` | `46.97` | `3,035.3` | `0 / 0` | `OH60 = 22.2 mm²`; `45°`-V-roofed annular diffuser groove |
| `sanctum_diffuser_core.stl` | Upright `Z=0` | `36.2 × 37.9 × 67.4` | `1,248` | `8.21` | `121.9` | `0 / 0` | **`OH50 = 0.00 mm²`** |
| `linen_drum_shade.stl` | Upright `Z=0` | `151.4 × 151.4 × 100.0` | `6,874` | `61.95` | `2,305.2` | `0 / 0` | **`OH50 = 0.00 mm²`** (3-arm spider flat on `Z=0`!) |

- **17/17 EXACT Boolean Collision Checks**: `Plinth ∩ Upapitha`, `Upapitha ∩ Carriage`, `Carriage ∩ Mandapa`, `Mandapa ∩ Kapota`, `Kapota ∩ Vimana`, `Vimana ∩ Shade`, `Carriage/Mandapa/Kapota/Vimana ∩ Diffuser`, `Upapitha/Carriage ∩ Wheel`, `Wheel_0 ∩ Wheel_1`, and `Carriage/Wheel ∩ Pin` — **ALL `= 0.000000 mm³`!**
- **Bambu Studio `.3mf` Archive**: [`ratha_test_130mm_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/ratha_test_130mm_a1_plates.3mf) (`3.13 MiB`, `4` plates, `16` instances, `min_margin = 10.5 mm`, `min_gap = 8.0 mm`).

---

## 5. Current Status & Active Files
- **Current Phase**: **Stage 1 Test Edition (`Iter 1.3`) — Physical Print Iterating (`Mandapa` & `Vimana` verified clean; `Kapota` & `Carriage` overhangs/floating regions eliminated & ready to print support-free)**
- **Active Files**:
  - Parametric Blender Generator: [`build_ratha_lamp.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/build_ratha_lamp.py)
  - 3MF Packager Script: [`export_3mf.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/export_3mf.py)
  - Slicer-Ready 4-Plate `.3mf`: [`ratha_test_130mm_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/ratha_test_130mm_a1_plates.3mf)
  - Bambu Lab A1 Print Settings & Quirks Playbook: [`BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md)
  - Beginner Finishing, Filament & Lighting Guide: [`FINISHING_AND_HARDWARE_GUIDE.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/FINISHING_AND_HARDWARE_GUIDE.md)
  - Audit Report: [`verification_report.json`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/verification_report.json)
  - Previews: [`diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/diagnostic_views.png), [`twilight_look_b_hero.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/twilight_look_b_hero.png), [`craft_closeup_wheels_and_mark.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/craft_closeup_wheels_and_mark.png), [`a1_3mf_plates_sheet.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/previews/a1_3mf_plates_sheet.png)

---

## 6. Iteration Log & Learnings

### Iteration 1.0 - 2026-12-04
- **Changes Made**:
  - Engineered the full 10-part parametric Hampi Stone Chariot lamp (`build_ratha_lamp.py`) with `288 × 96` polar-sculpted monolithic lotus wheels, *Pancharatha* cruciform moldings, diamond *kumuda* teeth, `16` freestanding 9-tier Vijayanagara pillars, `4` corbelled *garbhagriha* doorways + Look-B rim-light slits, inverted zero-support *kapota* eaves, reconstructed *shala+kuta* *vimana* tower, fluted Look-B sanctum diffuser core, and 120-rib woven-linen drum shade.
  - Integrated flush recessed **`cartouche`** Maker's Mark (`tools/maker_mark.py`) into the Right (`+X`) stone *Upapitha* frieze bay prior to final DFM and Boolean collision verification.
  - Fixed 3 geometric defects caught by our strict automated + visual audits before shipping:
    1. **Boolean Solver & Coplanar Hygiene**: Headless Blender 5.0.1 does not apply `MANIFOLD` modifiers (`mods left: 1`); switched to sequential `EXACT` Booleans with non-overlapping single-loft central bores and zero coplanar seam planes -> `10/10` parts `nm=0, bd=0`.
    2. **Wheel & Shade Clearance Fixes**: Programmatic 17-pair Boolean collision simulation caught `Vimana ∩ Shade = 1,331 mm³` and `Carriage ∩ Wheel_0 = 157.8 mm³`; raised shade spider seating onto `Vimana`'s flat top crown collar (`z_top_vimana + z_eps`) and stood wheel seat pads cleanly proud (`+2.8 mm`) ahead of the upper *Adhishthana* balcony -> **17/17 pairs = `0.000000 mm³`**.
    3. **Visual Macro Catch (Wheel Hub Collar Wall)**: Close-up Cycles render revealed the original `Ø8.8 mm` rear hex socket apex grazing the front conical hub collar; refined hex pin to `pin_r = 3.0 mm` (`pin_len = 6.4 mm`) with thicker hub collar -> `≥2.2 mm` solid stone thickness everywhere around the hub, confirmed visually spotless in `craft_closeup_wheels_and_mark.png`.
    4. **Vijayanagara Silhouette Refinement**: Tightened the *Kapota* roof shoulder from `10.5 mm` steep cone to an authentic 2-terrace `8.2 mm` Hampi stepped roof (`42.4°` inverted = `0.00 mm²` overhang), upgraded *Upapitha* frieze motifs to alternating diamond-lotus medallions & temple-pilaster scrolls, and added flanking corner *kuta* shrines beneath the *Mandapa* colonnade.
- **Next Steps**:
  - Print Stage 1 Test Edition (`ratha_test_130mm_a1_plates.3mf`) using your **`0.40 mm` nozzle across all 4 plates** (zero nozzle swap, `~12–14 hrs` total).
  - Verify dry-fit of the hex wheel pins, stacked tier lugs, diffuser key spline, and dual `Ø37.5 mm` LED tealights (including Look-B sanctum warmth & switch access).
  - Practice the beginner burnt-umber wash + cream dry-brush sandstone finish from `FINISHING_AND_HARDWARE_GUIDE.md`, then decide whether to tune Stage 1 into a commercial `₹2,999–₹3,499` hand-patina'd desk edition and/or build Stage 2 Hero (`--mode hero`, `226 mm` chariot)!

### Iteration 1.1 - 2026-12-04
- **Changes Made**:
  - Renamed project from `vijaya_chariot_lamp` to **`ratha_lamp`** (`build_ratha_lamp.py`, `ratha_test_130mm_a1_plates.3mf`).
  - Switched Stage 1 Test `.3mf` packaging (`export_3mf.py --mode test`) to **100% single-nozzle `0.40 mm`** (`STONE_DETAIL_04`: `3` walls = `1.26 mm`, `Arachne`, `30%` Gyroid, `45 mm/s` outer wall, `0` supports) so the user can test-print Plates 1–4 without swapping nozzles (`~12–14 hrs` vs `~25 hrs`), while retaining optional Hybrid `0.40 / 0.20 mm` presets for Stage 2 Hero (`--mode hero`).
  - Regenerated `ratha_test_130mm_a1_plates.3mf` (`3.14 MiB`, verified `min_margin = 11.0 mm`, `min_gap = 10.0 mm`) and updated `previews/a1_3mf_plates_sheet.png`, `FINISHING_AND_HARDWARE_GUIDE.md`, and `PROJECT_LOG.md`.
- **Learnings & Next Steps**:
  - Commercial product review identified the Stage 1 Compact (`130 mm`) Hand-Patina'd + real wood plinth edition (`₹2,999–₹3,499`, `₹115–₹145 / printer-hr`, `<1 kg` Shiprocket slab) as the highest-ROI Bambu A1 production SKU, while reserving Stage 2 Hero (`₹4,999–₹5,999`) for made-to-order drops or future silicone-mold/Jesmonite casting.

### Iteration 1.2 - 2026-12-11
- **Physical Print Observations (Bambu Lab A1, `0.40 mm`):**
  - `Mandapa_Colonnade` (`16` freestanding pillars) and `Vimana_Temple_Tower` printed cleanly on first attempt!
  - `Kapota_Eaves_Cornice` (printed `180°` inverted) had rough/curled quality across its first ~10 layers before recovering nicely higher up.
  - Forensic Z-slice inspection revealed the exact cause: the top-most inverted roof step (`Z_print = 0.0–0.8 mm`) flared `+2.3 mm` over `0.8 mm` rise = **`70.8°` overhang (`588 mm²`)** right on Layers 1–7 against the `65°C` bed while part cooling was off; our earlier `audit_mesh_dfm()` missed it by skipping faces touching `Z = 0`.
- **Changes Made**:
  - **Drop-In `Kapota` Fix (`build_ratha_lamp.py`)**: Preserved exact `kap_h = 14.2 mm` height, bore, and key notch (100% compatible with already-printed `Mandapa` & `Vimana`!), widened top crown slightly (`68×60 → 70×62 mm`, increasing bed contact to `2,936.2 mm²`), added a **`1.0 mm` vertical `0.0°` Layer 1–8 bed collar**, and re-spaced the 2 Hampi roof terraces to **`39.5°` and `42.6°`** (`max_oh = 42.6°`, `oh46/oh50/oh60 = 0.00 mm²`!).
  - **Hardened `audit_mesh_dfm()`**: Now audits ALL non-bed faces down to `Z = 0.0` (`f_zmax > zmin + 0.08`) and strictly asserts `oh46_area == 0.0` on `Kapota`, `Lotus_Wheel`, `Sanctum_Diffuser_Core`, and `Linen_Drum_Shade`. Verified **10/10 manifold (`0/0`)** and **17/17 Boolean collision checks = `0.000000 mm³`**.
  - **Optimized 4-Plate `.3mf` Layout (`export_3mf.py`)**: Grouped all 5 stone tiers onto Plate 3 (`0.12 mm High Quality`, `Arachne`, `Inner/Outer`) and isolated the `4× Lotus_Wheel` pieces onto Plate 4 (`0.08 mm Extra Fine`, `8` top layers, ~1.5–2 hrs), regenerating `ratha_test_130mm_a1_plates.3mf` (`3.13 MiB`, `min_margin = 10.5 mm`, `min_gap = 8.0 mm`).
  - **Added Permanent Slicer/Printer Playbook**: Created [`BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/ratha_lamp/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md) documenting the Layer-1 cooling fan fix (`No cooling for the first: 1` layer), `Inner/Outer` wall order, `0.12mm High Quality` vs `Fine`, `Arachne`, Matte PLA moisture/temp rules, dish-soap PEI prep, and Z-hop safety.
- **Next Steps**:
  - Reprint **only `Kapota_Eaves_Cornice`** (~1.5 hrs, with `No cooling first: 1 layer` + `Inner/Outer`) and complete Plates 1, 2, 3 (remaining `Upapitha`/`Carriage`), and 4 (`4×` Wheels @ `0.08 mm Extra Fine`).

### Iteration 1.3 - 2026-12-11
- **Slicer Check Finding (Bambu Studio, `carriage_adhishthana.stl`):**
  - Before printing `Carriage_Adhishthana`, Bambu Studio flagged floating regions.
  - Forensic downward-face audit isolated 4 horizontal mid-air ledges: outer end-face `EndBracket` bottoms starting outside the recessed *pratibhadra* wing at `Z = 13.60 mm` (`1.30 × 2.80 mm`), octagonal `BossDrum` bottom flat protruding past `BossCradle` at `Z = 13.32 mm`, broadside `AxleRibs` flat bottoms at `Z = 14.50 mm` (`10.37 mm²`), and `0.59 mm` horizontal bottom lips on `KumudaTeeth` at `Z = 5.70 mm`.
- **Changes Made (`build_ratha_lamp.py` — 100% Sculptural Detail & Drop-In Preserved):**
  - **Anchored End-Face Brackets (`EndBracket`)**: Started inner (`Z = 13.4 mm`) and outer (`Z = 12.4 mm`, strictly above `KumudaTeeth`) brackets inside the true stepped *Pancharatha* wall (`≤41.7°` corbel ramp) while preserving the exact proud outer bracket face.
  - **Full-Reach Yoke Boss Cradle (`BossCradle`)**: Flared smoothly at `40.0°` from inside the wall (`Z = 9.4 mm`) up to `z_drum_bot - 0.08 mm` (offset `0.08 mm` in X and `0.4 mm` at the back from `BossDrum` to prevent coplanar Boolean slivers while eliminating the mid-air flat bottom).
  - **Grounded Broadside Axle Ribs (`AxleRibs`)**: Anchored into the wall/beam at `Z = 13.6 mm` flaring at `43.4°` to full rib depth at `Z = 17.4 mm`.
  - **Flush Diamond *Kumuda* Teeth (`add_diamond_kumuda_tooth`)**: Set lower vertex `v_bo` flush with the stone wall at `z0` (`0.00 mm²` bottom lip).
  - Kept exact `car_h = 38.0 mm`, lug coordinates, central bore, and `+Y` key spline for 100% drop-in compatibility with already-printed `Mandapa` and `Vimana`.
- **Verification**:
  - `10/10` parts `nm=0, bd=0`; `17/17` EXACT Boolean collision checks `= 0.000000 mm³`.
  - `Carriage_Adhishthana` `OH50/OH60` dropped to `9.63 mm²` (tiny bridged micro-lips on the central *kudu* balcony); connected-plateau local-Z-minimum audit confirmed **`0` true floating islands** above `Z = 0.2 mm`.
  - Visual macro check on `previews/craft_closeup_wheels_and_mark.png` confirmed zero loss of carved detail.
  - Repackaged `ratha_test_130mm_a1_plates.3mf` (`3.13 MiB`, `min_margin = 10.5 mm`, `min_gap = 8.0 mm`).
- **Next Steps**:
  - Print updated `Carriage_Adhishthana`, `Upapitha_Stone_Pedestal`, and `Kapota_Eaves_Cornice` (Plate 3, `0.12 mm High Quality`, `No cooling first: 1 layer`, `Inner/Outer`, `0` supports), plus `4× Lotus_Wheel` (Plate 4, `0.08 mm Extra Fine`) and Plates 1–2.
