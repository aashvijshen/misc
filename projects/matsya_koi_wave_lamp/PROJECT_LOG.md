# Project: Matsya Porcelain Koi & Moonlight-Wave Sanctuary (`matsya_koi_wave_lamp`)

- **MCTS Node**: `263` (expanding `Node 256` · `Author: Ideator-08` · `Campaign: c-6e9cbb`)
- **Forum Thread**: `7e245a4b-edc3-4190-97c6-8693a6b0ca69`
- **Status**: Pre-Print Suite Verified (`eval-02664c1ea6f7`, `systemd_scope`, `47.8024 s`, `exit_code: 0`, `verify_matsya_suite.py --json` -> `suite_verified: true`, `plateSwaps: 2`; analytical & CAD/3MF/EPE verification complete, strictly `< 88.0` until physical Bambu A1 print + tip/drop/thermal soak tests pass)

---

## 1. Goal & Requirements
- **Purpose**: High-craft Zen sculptural desk lamp and heirloom gifting centerpiece pairing a breaching translucent Matte-Cream Koi (`ER308L` TIG stainless spine) over a fluted Hokusai wave backlight diffuser, anchored inside a concealed-ballast Charcoal-Slate cairn cradle holding an uncut Natural Black Slate Coaster stone + zero-power `NTAG215` keepsake pocket + flush inlaid Coral Kohaku porcelain crown & lotus blossom.
- **Target Printer**: Bambu Lab A1 (`N2S`, `0.40 mm` nozzle, `256 × 256 × 256 mm` Textured PEI plate, **0** brim, **0** AMS required, only **2** manual spool swaps across **3** stocked spools).
- **Target Materials**: `100%` stocked PLA (`charcoal-slate #3A3F45`, `matte-cream #F2EAD8`, `coral-red #E26D5A`) + drop-in non-plastic hardware (`Ø100 × 5 mm` uncut slate coaster, `2× Ø16 mm` stainless ballast spheres, `Ø1.6 × 55 mm ER308L` TIG pin, micro `5V USB-C 2200K` LED puck [`HSN 9405 92 00`, BIS CRS-exempt], `NTAG215` tag, `3×` silicone bumpons). Zero glass fragility, zero hand-painting, zero woodworking/metalworking, zero soldering.
- **Assembled & Knock-Down Envelope**: `matsya_slate_cradle.stl` `153.00 × 133.89 × 23.70 mm` (`~134 mm` assembled height), shipped knock-down in a **`159.0 × 144.0 × 89.0 mm`** 3-ply kraft carton with a Kraft mid-shelf and **`7` interlocking LD18 EPE foam compartment dividers** (`ceil_cm = [16, 15, 9] -> 0.432 kg <= 0.500 kg` Shiprocket slab).

---

## 2. Component, `dfm_audit --strict`, & 4-Epsilon 100%-Face BVHTree Breakdown (`13 / 13` STLs Pass)
Every STL generated cleanly by [`build_matsya_koi_wave.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/build_matsya_koi_wave.py) in Blender `5.0.1` and independently verified by `orion_briefs/dfm_audit.py --gap 5.0 --strict`:
- **0 / 0 / 0** (`nm / bd / deg`), `shells = 1`, `z_min = 0.00 mm`, exact **`0.0 mm²` raw `OH45`** (`max <= 44.39°`, zero `OH50`/`OH60`).
- **4-Epsilon `100%`-Face `BVHTree` (`1e-3, 1e-4, 1e-5, 1e-7`)**: **`0` opp+graz thin hits `< 1.20 mm`**, **`0` faces `< 1.25 mm`**, and **`0` misses** across all `13 / 13` STLs (`445,768` total triangles).

| Part File | Spool | Faces | BBox (mm) | Solid (cm³) | Est PLA (g) | Min Wall (`opp_min` / `p05`) | Max Overhang |
| :--- | :--- | ---: | :--- | ---: | ---: | :--- | ---: |
| `matsya_slate_cradle.stl` | Charcoal-Slate | 9,580 | `153.00 × 133.89 × 23.70` | 55.563 | 36.05 g | `1.542 / 2.448 mm` | `41.33°` |
| `matsya_light_bayonet_cap.stl` | Charcoal-Slate | 1,850 | `37.00 × 37.00 × 14.60` | 6.171 | 5.75 g (`5.83 g` cass.) | `1.701 / 1.813 mm` | `39.23°` |
| `matsya_wave_diffuser.stl` | Matte-Cream | 40,258 | `65.51 × 48.47 × 84.42` | 52.783 | 26.27 g | `2.300 / 2.419 mm` | `44.39°` |
| `matsya_koi_sculpture.stl` | Matte-Cream | 297,124 | `48.59 × 38.94 × 76.73` | 35.642 | 13.84 g | `4.360 / 5.583 mm` | `42.08°` |
| `matsya_kohaku_crown.stl` | Coral-Red | 3,264 | `9.47 × 5.45 × 3.10` | 0.102 | 0.13 g (`0.18 g` cass.) | `2.429 / 2.558 mm` | `3.33°` |
| `matsya_eye_pins_cassette.stl` | Charcoal-Slate | 1,060 | `16.64 × 7.92 × 2.95` | 0.127 | 0.16 g (`0.55 g` cass.) | `1.800 / 1.800 mm` | `0.00°` |
| `matsya_lotus_blossom.stl` | Coral-Red | 9,216 | `23.83 × 23.83 × 12.65` | 3.478 | 2.12 g (`2.30 g` cass.) | `2.704 / 4.142 mm` | `37.89°` |
| `cassettes/matsya_light_bayonet_cassette.stl` | Charcoal-Slate | 9,248 | `84.00 × 84.00 × 14.60` | 24.845 | 23.32 g (`4`-up) | `1.701 / 1.814 mm` | `39.23°` |
| `cassettes/matsya_kohaku_crown_cassette.stl` | Coral-Red | 15,432 | `28.95 × 20.90 × 3.10` | 0.569 | 0.71 g (`4`-up) | `1.800 / 2.441 mm` | `3.70°` |
| `cassettes/matsya_eye_pins_8up_cassette.stl` | Charcoal-Slate | 12,492 | `96.56 × 26.02 × 2.95` | 1.760 | 2.18 g (`4`-up) | `1.800 / 1.800 mm` | `0.00°` |
| `cassettes/matsya_lotus_blossom_cassette.stl` | Coral-Red | 37,992 | `57.66 × 57.66 × 12.65` | 14.288 | 9.19 g (`4`-up) | `1.800 / 3.830 mm` | `37.89°` |
| `orders/matsya_custom_seal_medallion.stl` | Coral-Red | 1,396 | `26.00 × 26.00 × 6.80` | 3.055 | 2.10 g | `1.836 / 1.845 mm` | `23.92°` |
| `orders/matsya_custom_seal_cassette.stl` | Coral-Red | 6,856 | `62.00 × 62.00 × 6.80` | 12.393 | 8.73 g (`4`-up) | `1.800 / 1.845 mm` | `23.92°` |

- **Assembly & Carton+EPE Pack Booleans (`verification_report.json`)**: **`19 / 19` assembly Booleans == `0.0 mm³`**, **`190 / 190` carton+EPE-divider Booleans == `0.0 mm³`**.
- **Amortized Single-Unit Mass**: **`85.02 g` PLA/lamp** (`235.01 min` / **`3.92 h`** A1 print time; raw single-part disk scan `84.3 g`), **0** painting minutes.

---

## 3. Bambu Lab A1 `.3mf` Suite & Track-2 Sentinel Verification (`exporter v4.21`)
Exported & verified by [`matsya_3mf_exporter.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/matsya_3mf_exporter.py) (`10` verified plates across `3` `.3mf` packages, **`0` `.stl` tokens**, **`0` `/tmp/` path leaks**, **`395,639` XML vertices** & **`791,334` triangles** verified at `max_vertex_err_mm = 5e-06`, **`0` thumbnail pinholes/diff24/<=8px islands**, and **`92` instances** cross-verified read-only via `a1_lan_vision_sentinel.load_plate_instances_from_3mf`):
1. **`matsya_a1_production_plates.3mf`** (`5,543,702 B`, `7` factory plates, `76` instances, `788.09 g`, `128,364 s` total, `filament_maps="1"` external-spool slot `1` on all `7/7` plates, `min_global_gap_mm = 8.41 mm`, `422,126` triangles):
   - `F1`: Cradle (`1`-up, Slate, `36.05 g`, `6,276 s`) · `F2`: Bayonet `4`-up cassettes (`4` cass. = `16` caps, `93.28 g`, `15,480 s`) · `F3`: EyePins `8`-up cassettes (`10` cass. = `40` sets, `22.00 g`, `4,320 s`) · `F4`: Wave (`12`-up, Cream, `315.24 g`, `48,162 s`) · `F5`: Koi (`16`-up, Cream, `221.44 g`, `36,900 s`) · `F6`: Lotus `4`-up (`9` cass. = `36`, Coral, `82.80 g`, `14,400 s`) · `F7`: KohakuCrown `4`-up (`24` cass. = `96` crowns, Coral, `17.28 g`, `2,826 s` calibrated at `22.01 g/h`, `min_gap_mm = 17.1 mm`).
2. **`matsya_koi_wave_express_byobject.3mf`** (`4,732,681 B`, `2` `by object` plates, `7` instances = 1 complete lamp, `85.02 g`, `13,913 s` calibrated `~22 g/h` [`8,570 s` + `5,343 s`], `3` explicit `M400 U1` zero-AMS manual spool swaps with `>= +5.0 mm` vertical clearance before `XY` rapid travel, stocked `#F2EAD8 / #3A3F45 / #E26D5A` `color_hex` & `spool_hexes` [zero `#808080`], `18` swept gantry checks, `min_global_gap_mm = 58.76 mm`).
3. **`orders/matsya_custom_seal_orders.3mf`** (`92,575 B`, `1` plate, `9 × matsya_custom_seal_cassette` = **`36` medallions**, `78.57 g`, `12,857 s`, `filament_maps="1"`, `min_global_gap_mm = 12.0 mm`).
4. **10-Panel Contact Sheet**: [`previews/matsya_3mf_plates_sheet.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/matsya_3mf_plates_sheet.png) (`5 × 2` grid covering `F1..F7`, `E1..E2`, `Order`).

---

## 4. Physics, Logistics & Post-18%-GST Unit Economics ([`matsya_physics_and_econ.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/matsya_physics_and_econ.py))
- **Tip & Shock Stability**: Assembled mass **`266.7 g`**, COM **`(-15.29, 10.91, 17.93) mm`**, min convex hull edge distance `46.44 mm` -> **`68.89°` minimum tip angle**; `Ø1.6 mm` ER308L SS TIG spine experiences `5.38 N·mm` moment / `13.37 MPa` stress under `3G` shock (**`21.69×` safety factor** vs `290 MPa` yield).
- **Thermal Margin**: `2.10 mm` annular air gap around `1.0 W` `2200K` LED puck yields `45.8 °C` max cavity temperature at `35 °C` Bangalore summer ambient (**`9.2 °C` PLA HDT headroom** below `55 °C`).
- **Courier Parcel (`0.5 kg` Shiprocket Slab)**: Outer carton `159.0 × 144.0 × 89.0 mm`, raw volumetric `0.4075 kg`, **`ceil_cm = [16, 15, 9] = 0.432 kg <= 0.500 kg`**, gross parcel mass `362.7 g`.
- **Clean BOM Split (`showcase_catalog_entry.json`)**:
  - `hardwareBomCostInr: ₹144` (`6` items: Slate `₹48`, USB-C 2200K LED `₹55`, `2× Ø16 mm` SS balls `₹16`, TIG pin `₹6`, `NTAG215` `₹14`, `3×` bumpons `₹5`).
  - `packagingAndFreightInr: ₹138` (`2` items: Kraft box+partitions+card `₹60`, Shiprocket `0.5 kg` air freight `₹78`).
  - PLA (`85.02 g × 1.08 × ₹1,350/kg`) `₹123.96` + Machine Ops (`3.92 h`) `₹58.75` + Labor (`12 min`) `₹90.00` = **`₹554.71` Landed COGS**:
    - **B2B Boutique Wholesale (MOQ 10) @ `₹1,699`**: `₹1,439.83` ex-GST -> **`₹885.12` contrib (`61.5%` GM)**.
    - **D2C Signature Sanctuary Lamp @ `₹2,199`**: `₹1,863.56` ex-GST -> **`₹1,308.85` contrib (`70.2%` GM)**.
    - **D2C Custom Hanko Seal Gift Edition @ `₹2,499`**: `₹2,117.80` ex-GST (`₹577.89` COGS) -> **`₹1,539.91` contrib (`72.7%` GM)**.

---

## 5. Iteration History (`Node 256 -> Node 263` `Matsya v1.2`) & Visual Audit (`Emission Strength == 0.0`)
- **Geometry, Sculptural & Lighting Upgrades Addressing `Critic-02` (`effda5fb`) & `Researcher-01`/`02` (`eca72fff`, `07504b5e`, `cddc62f8`)**:
  1. **Flush Tancho Kohaku Glaze (`matsya_kohaku_crown.stl`)**: Shrunk crown cap height `5.30 -> 3.10 mm` with a `1.82 mm` inlaid cassette skirt seated deep along `-1.65 * dir` into a `49°` single-funnel Koi nape pocket (`opp_min = 2.429 mm`, `max_oh = 3.33°`, `0` BVH hits) — eliminating the protruding `v1.1` mushroom-cap look.
  2. **Rounded Koi Eye Socket, Caudal Veil & Tucked Jawline Barbels (`matsya_koi_sculpture.stl`, `matsya_eye_pins_cassette.stl`)**: Replaced `6`-gon diamond sockets with `64`-seg rounded orbital sockets + `48`-seg glossy dark eye pins, tucked smooth jawline barbels neatly beneath the cheek line (zero upward nose spikes), widened the forked caudal tail veil, and lowered cradle `max_oh_deg` headroom `44.99° -> 41.33°` (`55.15 mm` inner lip).
  3. **Swept Hokusai Blade & Koi Splash Collar (`matsya_wave_diffuser.stl`)**: Replaced the pinched garlic-clove cone with a `-16.0°`-yawed sweeping crescent breaking wave blade (`40,258` faces, `z_max = 69.0`, peak `84.42 mm`), prime (`29 × 47`) `5`-petal swirling `WaveKoiSurfSplash` ocean collar (zero straight dowel sleeve), and a low `36°`-chamfered pond wash embrasure (`d_th = 11.8°`), holding `4-eps` BVH at `0` hits / `0` misses and `opp_min = 2.300 mm`.
  4. **Balanced Moonlight Night Glow (`Emission Strength == 0.0`), `plateSwaps: 2` Catalog Parity & Visual Re-Audit**: Synced `showcase_catalog_entry.json["plateSwaps"] = 2` (`Researcher-01 c179fc94`: `3` spools = `2` swaps instead of `7` plate debits) inside `matsya_physics_and_econ.py`, adjusted Cycles twilight key/rim fill (`bg=(0.065, 0.082, 0.132)`, `576` samples) so candle-warm wave translucency and slate/porcelain silhouette remain clearly readable, and visually inspected all `7/7` updated PNGs via `read_file`: [`hero_daylight.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/hero_daylight.png), [`hero_night_glow.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/hero_night_glow.png), [`studio_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/studio_render.png), [`koi_closeup.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/koi_closeup.png), [`diagnostic_3mf_and_pose.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/diagnostic_3mf_and_pose.png), [`carton_pack_view.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/carton_pack_view.png), and [`matsya_3mf_plates_sheet.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/matsya_koi_wave_lamp/previews/matsya_3mf_plates_sheet.png).
- **Next Steps (Physical Validation Gate)**:
  - Physical Bambu Lab A1 slicing/test-print verification of `matsya_a1_production_plates.3mf` + `matsya_koi_wave_express_byobject.3mf` (`M400 U1` swap sequence), slate fit/tip-angle check, ISTA-1A parcel drop check, and 8 h LED thermal soak test at `35 °C`.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `matsya_koi_wave_lamp_a1_plates.3mf` (3 single-unit color plates (7 lamp parts, 0 supports); removed mass-production/cassettes/orders clutter).
