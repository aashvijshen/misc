# Project: wall_station (FolloUp-Inspired Android Things & Omnia Smart Wall Station)

## 1. Goal & Requirements
- **Purpose**: A slim, two-tone, retro-industrial faceted wall-mount appliance enclosure inspired by **[FolloUp (`3180226`)](https://makerworld.com/en/models/3180226-folloup)** housing the **Google I/O 2017 Android Things `PICO-PI-IMX7` Multi-App & Omnia Home Appliance** with active `SDS011` laser PM2.5 sensing, `OV5645` camera presence detection, front-facing Pimoroni Rainbow HAT instrument bay, and concealed internal Wi-Fi whip antenna.
- **Exact Measured & Photogrammetrically Verified Hardware Envelope**:
  - **`5"` Capacitive Touch Display**: `128.58 × 85.34 × 5.28 mm` outer glass (`108.00 × 64.80 mm` active `800×480` LCD); bottom 40-pin FPC maximum reach = `16.92 mm` (designed at **`12.66 mm` 3D diagonal** across an `11.50 mm` Y-gap + `5.30 mm` Z-step for `4.26 mm` stress-free slack); folded golden `050-2 slave FPC` touch adapter + black 6-wire harness tucked in an unobstructed pocket underneath the `CH340` USB dongle.
  - **Raised `PICO-PI-GL` (`85.60 × 56.50 mm`) + Pimoroni Rainbow HAT (`65.00 × 56.50 mm`)**: Mounted on **`14.54 mm` tall `M2.5` pillars** (`Z_pcb_bot = 17.06 mm`) so the black Rainbow HAT PCB (`A / B / C` capacitive touch pads at **`Z = 31.26 mm`**) sits coplanar with the `5"` touch display (`Z = 31.13 mm`), completely above `back_plate`'s `Z = 22.00 mm` bottom rim; photogrammetrically calibrated to `ultra_zoom_hat_p1.jpg` (`10.784 px/mm` isotropic across the `58.0 × 49.0 mm` hole grid):
    - `7× APA102-5050` RGB LEDs along true arc center `(24.35, -62.30)`, `R = 40.20 mm` (`119.9° .. 57.4°`, radial spread `0.20 mm`)
    - `BMP280` environmental sensor at `(24.78, -33.59)`
    - `4× 14-segment` `HT16K33` LED block (`X = [-1.65, +49.70]`, `Y = [-58.40, -38.45]`, `Z_top = 45.74 mm`)
    - `A / B / C` capacitive pads (`X = [+0.55, +49.55]`, `Y = [-65.80, -60.33]`, `Z = 31.26 mm`) + `3.5 mm` audio barrel clearance underneath pad `C` + left-edge right-angle male breakout header clearance (`X = [-10.5, -6.5]`).
  - **Bottom-Edge USB-C Power Port (Iteration 2.1)**: Starts `11.20 mm` to the right of `PICO-PI-GL`'s bottom-left corner along the bottom (`-Y`) edge (`X = [+4.70 .. +13.70 mm]`, centerline `X = +9.20 mm`, right beneath button `A`); `12.0 mm`-wide USB-C plug/cable plugs **straight up (`+Y`)** through a **`16.40 mm`-wide open-top U-slot** (`X = [+1.00 .. +17.40 mm]`, `Z = 13.20 .. 22.00 mm`), passing `> 4.0 mm` above the horizontal Wi-Fi whip channel while keeping the left side wall `100%` sealed.
  - **Intact `CH340` USB-A Dongle + `5-pin JST`**: Plugged directly into `PICO-PI-GL` `USBH1` with `+26.5 mm` right-side wire-bend slack inside the widened `X_max = +164.0 mm` chassis.
  - **Nova Fitness `SDS011` Laser PM2.5 Sensor (True `Photo 3` Chirality)**: `71.00 × 70.00 × 23.00 mm` seated in a `73.0 × 74.0 mm` isolated chamber (`Z = 1.26 .. 24.32 mm`), with a `30.0 mm` top open U-channel for the `Ø8.0 mm` chrome intake barb + brass pot, a `32.0 mm` right side window aligned directly to the `25 mm` radial blower exhaust through the Bambu Orange louver grille, and a **`34.0 mm`-wide bottom slot** for the `19.5 mm`-wide white `5-pin JST` plug.
  - **`CAM-OV5645` Camera Module**: `25.00 × 38.50 × 8.58 mm` mounted upright directly in `back_plate`'s left-column camera cradle (`±1.15 mm` XY centering play behind a `17.0 × 17.0 mm` `45°` faceted visor window).
  - **Concealed Wi-Fi Whip Antenna**: `172.0 mm` straight whip + `RP-SMA` connector snapped horizontally into `back_plate`'s uninterrupted **`189.0 mm` lower rear corridor** (`Y = -73.80, Z = 8.00 mm`, tucked underneath the raised `PICO-PI-GL`) via `3×` true **`230°` over-center snap C-clips**.
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` textured PEI plate, `0.4 mm` nozzle, `0.42 mm` line width)
- **Target Material**: Two-tone PLA (Matte Bone White / Ivory for main shell + Vibrant Bambu Orange for captive waist bars & `14-segment` LED binnacle hood; zero AMS required, **zero support material** on all 4 plates).

## 2. Component Breakdown
- [x] **Part 1: Unified Wall-Mount Chassis & Upright Cradle (`back_plate`)** ([back_plate.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/back_plate.FCStd), [back_plate.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/back_plate.stl))
  - Outer footprint: `224.00 × 193.00 × 31.05 mm` (prints **flat back-down on `Z = 0` with 0 supports**).
  - Houses **100% of electronics upright on the wall** before `front_shell` is installed: vertical-walled `5"` Display gravity shelf & guide walls (`Z = 25.80 .. 31.05 mm`), adjustable `OV5645` camera cradle, `4×` `14.54 mm` `M2.5` board pillars, true `Photo 3` `SDS011` pocket (`34 mm` bottom JST gap, `30 mm` top intake U-slot, `32 mm` right blower exhaust), `16.40 mm` bottom-edge USB-C U-slot (`X_center = +9.20 mm`), `3×` `230°` snap C-clips in the `189 mm` antenna corridor, **true modeled ISO `M6 × 1.0` helical female threads** (`17.5 mm` blind depth in `Ø19 mm` corner lugs), sculpted Hero + Sprout Toadstool Mushroom cutouts, and `4×` Large 3M Command Strip guides with **`2×` interior pull-tab access windows**.
- [x] **Part 2: Internal `M3` Retainer Clips & `SDS011` Display-Shelf Lid (`retainer_clips`)** ([retainer_clips.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/retainer_clips.FCStd), [retainer_clips.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/retainer_clips.stl))
  - Single flat print plate (`169.90 × 84.20 × 6.69 mm`, **0 supports**): (1) Bolt-in `SDS011` isolation lid + right-half `5"` Display resting shelf & upright guide wall, (2) Top `5"` Display `M3` retainer clip, and (3) Shared Left `5"` Display + `OV5645` Camera `M3` retainer clip (all bolting directly to `back_plate`).
- [x] **Part 3: Flat-Face Faceted Front Bezel (`front_shell`)** ([front_shell.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/front_shell.FCStd), [front_shell.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/front_shell.stl))
  - Outer footprint: `224.00 × 193.00 × 13.90 mm` (prints **100% flat face-down on `Z = 0` with 0 supports**).
  - Features `4×` Voron-bridged `M6` corner counterbores (`3.80 mm` flange thickness — compatible with **`M6 × 10 / 12 / 16 / 20 mm`** bolts), `45°` `5"` LCD bezel, `17 × 17 mm` `OV5645` camera visor, photogrammetrically calibrated `7× APA102` rainbow arc window, `BMP280` vent, `45°` dovetail captive socket for the `14-segment` binnacle, flush bottom trapezoidal finger cutout over `A / B / C` pads, and a downward key-tongue capping the top `SDS011` U-slot.
- [x] **Part 4: Captive Bambu Orange Accents & `14-Segment` Binnacle Hood (`accent_inserts`)** ([accent_inserts.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/accent_inserts.FCStd), [accent_inserts.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/accent_inserts.stl))
  - Single flat print plate (`109.52 × 43.70 × 15.65 mm`, **0 supports**) in Bambu Orange PLA: (1) Left tactile ribbed waist bar, (2) Right `SDS011` radial-blower exhaust louver grille, and (3) Captive `45°`-dovetail `14-segment` LED Binnacle Hood (`Z = 31.35 .. 46.50 mm`).
- [x] **Hardware / Fasteners**:
  - **`4× M6 × 10 / 12 / 16 / 20 mm`** steel screws threading directly into `back_plate`'s modeled `M6 × 1.0` helical female threads.
  - **`4× M2.5 × 5–6 mm`** screws (from the Google I/O Android Things Kit) anchoring `PICO-PI-GL`.
  - **`6× M3 × 8–10 mm`** screws securing the `SDS011` Display-Shelf Lid and Display/Camera retainer clips directly onto `back_plate`.
  - **`4×` Large 3M Command Strips** on the rear wall face (removable via the `2×` interior pull-tab access windows).

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` / `line_w` | `0.40 mm` / `0.42 mm` | Standard Bambu Lab A1 extrusion width |
| `wall_6` / `wall_4` / `wall_3` | `2.52 / 1.68 / 1.26 mm` | Exact 6, 4, and 3 perimeter multiples |
| `z_split` / `z_main_front` / `z_binnacle_front` | `25.80 / 33.40 / 46.50 mm` | Coplanar `5"` LCD (`31.13`) & Rainbow HAT `A/B/C` (`31.26`) + captive `14-seg` hood (`46.50`) |
| `disp_xy_clearance` / `cam_xy_clearance` | `0.40 mm` / `1.15 mm` | Smooth upright cradle fit for `5"` glass + generous `±1.15 mm` camera centering play |
| `snap_clearance` | `0.18 mm` | Snug rattle-free fit for captive Bambu Orange waist bars & dovetail binnacle hood |
| `M6 × 1.0` Helical Female Thread | `D_min = 5.24 mm`, `D_maj = 6.38 mm` | True swept ISO `60°` thread profile (`+0.30 mm` FDM radial clearance, `17.5 mm` depth) |
| `m6_thru_dia` / `m6_head_dia` / `m6_head_depth` | `6.45 / 13.20 / 3.80 mm` | Voron sequential bridge counterbores; `3.80 mm` flange fits `M6 × 10–20 mm` bolts |
| `m25_tap_dia` / `m3_thru_dia` / `m3_tap_dia` | `2.25 / 3.30 / 2.85 mm` | Direct-thread bosses on `back_plate` for `PICO-PI-GL` and internal retainers |

## 4. Current Status
- **Current Phase**: **Iteration 2.1 Complete — Validated (`42/42` OpenCASCADE 3D Collision Checks == `0.000 mm³`, `4/4` STL Meshes `100%` Watertight with `0` Non-Manifold Edges, Visually Inspected Across All 5 Preview Sheets, Ready to Slice & Print).**
- **Active Files**:
  - Parametric Generator & Verifier: [design.py](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/design.py)
  - Master 3D Assembly (Printed Parts + Virtual Electronics): [assembly.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/assembly.FCStd)
  - Printable `.FCStd` & `.stl` Deliverables:
    - [back_plate.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/back_plate.FCStd) / [back_plate.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/back_plate.stl)
    - [retainer_clips.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/retainer_clips.FCStd) / [retainer_clips.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/retainer_clips.stl)
    - [front_shell.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/front_shell.FCStd) / [front_shell.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/front_shell.stl)
    - [accent_inserts.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/accent_inserts.FCStd) / [accent_inserts.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/accent_inserts.stl)
  - Diagnostic Multi-View & Studio Renders (`previews/`):
    - [diagnostic_views_assembly.png](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/previews/diagnostic_views_assembly.png)
    - [diagnostic_views_back_plate.png](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/previews/diagnostic_views_back_plate.png)
    - [diagnostic_views_retainer_clips.png](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/previews/diagnostic_views_retainer_clips.png)
    - [diagnostic_views_front_shell.png](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/previews/diagnostic_views_front_shell.png)
    - [diagnostic_views_accent_inserts.png](file:///usr/local/google/home/aashvij/playground/3d/projects/wall_station/previews/diagnostic_views_accent_inserts.png)

## 5. Iteration Log & Learnings

### Iteration 2.1 - 2026-11-14 (Bottom-Edge USB-C Power Port Relocation & Left Wall Seal)
- **Changes Made**:
  1. **Relocated USB-C Power U-Slot to Bottom Edge (`X_center = +9.20 mm`)**: Positioned the `9.0 mm` USB-C receptacle starting `11.20 mm` right of `PICO-PI-GL`'s bottom-left corner (`X = [+4.70 .. +13.70 mm]`, directly beneath pad `A`), and carved a `16.40 mm`-wide open-top U-slot (`X = [+1.00 .. +17.40 mm]`, `Z = 13.20 .. 22.00 mm`) in `back_plate`'s bottom wall so the `12.0 mm` USB-C plug/cable enters straight up from the bottom (`> 4.0 mm` above the horizontal Wi-Fi whip channel) and hangs cleanly down the wall.
  2. **Sealed Left Side Wall (`X = -48.00 mm`)**: Restored the continuous `2.52 mm` left perimeter wall and alignment tongue on `back_plate` and removed `usbc_cap` from `front_shell` (`retainer_clips` and `accent_inserts` unchanged).

### Iteration 2.0 - 2026-11-13 (Complete Architectural Overhaul from Physical v1 Test-Fit Print)
- **Physical Test-Fit Findings (`Back_plate_v1.pdf`) & Fixes Implemented**:
  1. **Eliminated the Impossible 3D Ribbon Diagonal**: In v1.1, mounting `PICO-PI-GL` low (`Z = 8.3 mm`) while stacking the `5"` display over `SDS011` (`Z = 30.8 mm`) created a `24.6 mm` 3D diagonal across a `16.92 mm` ribbon. Raising `PICO-PI-GL` onto `14.54 mm` `M2.5` pillars (`Z_pcb_bot = 17.06 mm`) shrinks the Z-step to `5.3 mm` (`12.66 mm` 3D reach $\le 16.92\text{ mm}$), brings Rainbow HAT `A / B / C` pads (`Z = 31.26 mm`) flush with the `5"` display (`Z = 31.13 mm`) well in front of `back_plate`'s `Z = 22.0 mm` rim, and opens a `14.5 mm`-tall under-board service bay.
  2. **Unified Upright Wall-Mount Cradle on `back_plate` (Zero Blind Clamshell)**: Added vertical zero-overhang display & camera cradle columns directly on `back_plate` plus the bolt-in `SDS011` Display-Shelf Lid (`retainer_clips.stl`), so `100%` of components (`PICO-PI-GL`, `SDS011`, Wi-Fi antenna, `OV5645` camera, and `5"` display) mount rock-steady upright on `back_plate` before `front_shell` drops on as a passive protective bezel.
  3. **True `Photo 3` `SDS011` Orientation & `34 mm` JST Plug Gap**: Corrected mirrored v1 `SDS011` ports to match the physical sensor (`30 mm` top open U-slot for `Ø8 mm` chrome intake barb + brass pot, `32 mm` right radial-blower exhaust window through the Bambu Orange louver grille, and `34.0 mm` bottom slot clearing the `19.5 mm`-wide white `5-pin JST` plug), plus widened the right chassis (`out_x1 = +164 mm`) for `+26.5 mm` slack past the intact `CH340` dongle's JST plug.
  4. **Left-Side Straight USB-C Exit (`Option A`)**: Relocated the `20.0 × 12.5 mm` open-top USB-C U-slot to the left (`-X`) wall centered `15.7 mm` below `PICO-PI-GL`'s top-left corner (port starts `11.2 mm` down, below the camera ribbon), allowing the `12.0 mm`-wide USB-C cable to exit straight horizontally with zero internal bend.
  5. **Photogrammetric Rainbow HAT Calibration & Zero-Support Captive Binnacle Hood**: Calibrated the `7× APA102` rainbow arc (`R = 40.20 mm` centered at `(24.35, -62.30)`), `BMP280` vent, `14-segment` block (`51.35 × 19.95 mm`), and `A / B / C` finger cutout directly to `ultra_zoom_hat_p1.jpg`; split the protruding `14-segment` binnacle (`Z = 31.35 .. 46.50 mm`) into a `45°`-dovetail captive Bambu Orange hood so `front_shell` prints `100%` flat face-down on `Z = 0` with zero supports.
  6. **Uninterrupted `189 mm` Antenna Corridor, Modeled `M6 × 1.0` Threads, & 3M Pull-Tab Windows**: Routed the `172 mm` Wi-Fi whip + `RP-SMA` horizontally along the lower rear corridor in `3×` `230°` over-center snap C-clips; swept true ISO `M6 × 1.0` female threads (`+0.30 mm` radial clearance) into all 4 `Ø19 mm` corner lugs so `M6 × 10–20 mm` steel bolts thread in smoothly by hand; and added `2×` interior access windows so all `4×` 3M Command Strip pull-tabs can be pulled cleanly along the wall for damage-free removal.
- **Slicer Recommendations (Bambu Studio — Bambu Lab A1)**:
  - Layer height: `0.20 mm Standard`, `3–4` wall loops, `15%` Gyroid infill, **Supports: OFF (`None`)** on all 4 STL plates.
  - Print `back_plate.stl`, `retainer_clips.stl`, and `front_shell.stl` in Matte Bone White / Ivory PLA, and `accent_inserts.stl` in Bambu Orange PLA (`~14 min` print).
  - Recommended test order: print `back_plate.stl` + `retainer_clips.stl` first to verify upright mounting of every board, cable, and display before printing `front_shell.stl` + `accent_inserts.stl`.

### Iteration 1.1 - 2026-11-11
- Added `15.40 mm` power U-slot, `17 × 17 mm` camera visor, and dual Toadstool Mushroom rear weight-relief cutouts (`5e13e1e`); physically printed `back_plate.stl` and conducted full hardware test-fit (`Back_plate_v1.pdf`), driving Iteration 2.0.

### Iteration 1.0 - 2026-11-10
- Initial `FolloUp`-inspired two-tone parametric enclosure (`10a7ce0`).

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `wall_station_a1_plates.3mf` (4 plates (Bone White back plate, front bezel face-down, 3x retainers + Bambu Orange 3x accents; 0 supports)).
