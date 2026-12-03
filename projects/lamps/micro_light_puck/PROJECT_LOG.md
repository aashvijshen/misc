# Project: Standalone Solderless `CR2032` + `5mm` LED Twist-Cam Micro-Light Puck (`micro_light_puck`)

## 1. Goal & Requirements
- **Purpose**: Provide a universal, reusable, ~11-minute standalone test print (`~3.1 g` PLA, **zero supports, zero soldering, zero wire cutting, zero resistors**) that turns any standard **`5mm` dome LED** + **`CR2032` (`3V`) coin cell** into a self-contained **$\varnothing 28.0 \times 8.6\text{ mm}$** (`ON`) / **$9.7\text{ mm}$** (`OFF`) rotary-switched light puck for the `projects/lamps` nightlight series.
- **Key Dimensions / Envelopes**:
  - **Outer Diameter**: $\varnothing 28.00\text{ mm}$ (concentric `5mm` LED dome at `(0, 0)`)
  - **Body Height**: $8.60\text{ mm}$ (`ON`) / $9.70\text{ mm}$ (`OFF`), vs $\varnothing 37.0 \times 35.0\text{ mm}$ candle tealight (**86% volume reduction**)
  - **Hardware Accepted**: `1x CR2032` ($\varnothing 20.0 \times 3.2\text{ mm}$, inserted **`+` flat face DOWN**) + `1x 5mm` through-hole dome LED (Yellow, Red, or Green; `2.54 mm` lead pitch).
- **Target Printer**: Bambu Lab A1 (`0.4 mm` nozzle, `0.20 mm` Standard layer height, textured PEI plate, **0 supports**).
- **Target Material**: Any rigid PLA (Matte or Basic PLA).

## 2. Component Breakdown
- [x] **Part 1 (`puck_base.FCStd` / `puck_base.stl`)**: Knurled bottom `CR2032` cradle with embossed **`+`** floor polarity icon, $45^\circ$ snap-retention nibs, finger pop-out scoop, `+` side-wiper window, `INS` / `OFF` / `ON` rim markers, and 2 outward $45^\circ$-beveled bayonet lugs.
- [x] **Part 2 (`puck_top.FCStd` / `puck_top.stl`)**: Concentric `5mm` LED cap with D-keyed LED flange seat, central `-` staple pad (`R <= 4.3 mm`, `4.5 mm` safety margin inside the `CR2032` crimp gasket), isolated top `+` routing channel (separated by `1.1 mm` solid PLA roof from the `-` battery face), compliant side `+` wiper guide, and 2 internal $45^\circ$-profile helical bayonet cam tracks (`INSERT = -70°`, `OFF = -45°` with `+0.90 mm` air gap, `ON = 0°` with elastic axial spring clamp).
- [x] **Combined Slicer Plate (`print_plate_ready.stl`)**: Both parts pre-oriented flat on $Z = 0$ (`puck_top` flipped upside-down on its flat roof, `puck_base` upright on its flat floor) ready to drop straight into Bambu Studio and print with zero supports.

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` | `0.40 mm` | Standard Bambu A1 nozzle |
| `line_width` | `0.42 mm` | Default Bambu Studio perimeter width |
| `barrel_wall` | `1.68 mm` | 4 solid perimeters ($4 \times 0.42\text{ mm}$) |
| `bayonet_clearance` | `0.22 mm` | Smooth rotary sliding fit between `puck_base` (`R = 11.90 mm`) and `puck_top` (`R = 12.12 mm`) |
| `cr2032_pocket_dia` | `20.44 mm` | Drop-in clearance for $\varnothing 20.00 \times 3.20\text{ mm}$ `CR2032` cell |
| `led_flange_dia` | `6.25 mm` | D-keyed top seat for standard $\varnothing 5.8\text{–}5.9\text{ mm}$ `5mm` LED base rim |
| `helical_cam_lift` | `1.10 mm` | $45^\circ$ twist lifts `puck_top` by `+1.10 mm` (`0.90 mm` positive air gap in `OFF`) |

## 4. Current Status
- **Current Phase**: Ready to Test Print (`Iteration 1.0`).
- **Active Files**:
  - Generator & Kinematic Collision Simulator: [`build_puck.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/build_puck.py)
  - FreeCAD Sources: [`puck_base.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/puck_base.FCStd), [`puck_top.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/puck_top.FCStd)
  - Slicer Meshes: [`print_plate_ready.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/print_plate_ready.stl), [`puck_base.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/puck_base.stl), [`puck_top.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/puck_top.stl), [`full_assembly.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/full_assembly.stl)
  - Previews: [`previews/diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/previews/diagnostic_views.png), [`previews/puck_assembly_guide.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/micro_light_puck/previews/puck_assembly_guide.png)

## 5. Iteration Log & Learnings

### Iteration 1.0 - 2026-11-04
- **Changes Made**:
  - Designed and simulated the 2-piece concentric helical-bayonet `CR2032` + `5mm` LED twist-cam puck (`Ø28.0 x 8.6 mm`).
  - Oriented `CR2032` **`+` flat face DOWN** in `puck_base` so `-` is accessible at the top center (`R <= 4.3 mm`) and `+` is accessible along the outer cylindrical rim (`R = 10.0 mm`), completely eliminating any wire under-wrapping across the battery's bottom crimp gasket.
  - Designed all bayonet lugs, helical V-tracks, and retention nibs with $\le 45^\circ$ slopes for 100% zero-support printing.
- **Verification**:
  - Programmatic OpenCASCADE Boolean collision checks verified across full operational rotation (`-70° INSERT`, `-45° OFF`, `-36°`, `-27°`, `-18°`, `-9°`, `0° ON`) against virtual `CR2032` and `5mm` LED solids (`0.0000 mm³` overlap), plus Blender 5.0 manifold (`0` non-manifold edges) and slicer overhang audit.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `micro_light_puck_a1_plates.3mf` (1 plate (`puck_base` upright + `puck_top` flipped 180° onto flat roof, 0 supports)).
