# Project: Paper Crimper Roller (`paper_crimper_roller`)

## 1. Goal & Requirements
- **Purpose**: Hand-cranked, zero-hardware 3D-printed paper crimper that turns flat 80 gsm A4 paper (cut in half lengthwise to `105 mm` or pre-sliced into `3–5 mm` strips) into crisp, uniform zig-zag crinkle paper filler (Method A) in seconds without manual accordion folding.
- **Key Dimensions / Envelopes**:
  - Overall assembled footprint: `126.4 W × 60.0 D × 55.6 H mm` (low-profile v2, `-26%` height and `-53%` volume vs. v1 prototype).
  - Active crimping width: `112.0 mm` (fits `105 mm` half-A4 sheet with `3.5 mm` feed margin per side; feed ramp inner guide rails at `106.5 mm`).
  - Crinkle geometry: `Z = 12` rounded-V corrugation gears, `6.28 mm` circular crinkle pitch, `R0.60 mm` tip radius meshing into `R0.72 mm` root valleys.
  - Total solid CAD volume: `156.5 cm³` (est. `~113 g` PLA on Bambu A1 at 3 walls + 15% gyroid infill).
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm`, `0.40 mm` nozzle, Textured PEI plate, `0.20mm Standard @BBL A1`, **zero supports**).
- **Target Material**: PLA (standard or matte PLA; PETG also compatible).
- **Maker's Mark**: `subtractive` engraved logo (`width_mm = 20.0`, `depth_mm = 0.45 mm`, `offset_uv = (0.0, -19.9)`) centered on the lower left outer tower wall (`face = "left"`, `Z = 1.18..9.03 mm`, leaving `1.58 mm` clear below the lower axle C-clip) via `~/playground/3d/tools/maker_mark.py`.

## 2. Component Breakdown (All 12 Parts on Single Plate 1)
- [x] **`u_frame_base` (1×)**: Monolithic open-center hollow H-frame baseplate (`3.20 mm` thick) with parallel bearing towers (`5.46 mm` walls), open-top drop-in U-slots, self-locking 45° inward-upward rubber-band hook notches front & rear, 45° thin-shell (`2.40 mm`) paper feed ramp with alignment rails, rear exit lip, and side-engraved Maker's Mark.
- [x] **`crimper_roller` (2×)**: Identical `Z = 12` rounded-V corrugation rollers (`26.90 mm` OD × `114.80 mm` total length including `1.40 mm` low-friction end collars), printed vertically with `5 mm` outer brim override for crisp XY tooth flanks and `8.44 mm` AF hex through-bore.
- [x] **`drive_axle` (1×) & `idler_axle` (1×)**: Horizontal flat-printed (`0.35 mm` bottom flat) `8.0 mm` AF hex shafts with `Ø8.0 mm` cylindrical end journals so continuous XY filament strands carry crank torque without layer-line shear. `idler_axle` uses a low-profile `1.6 mm` integral right retention head so the crank arm clears cleanly.
- [x] **`pressure_yoke` (2×)**: Flush floating top pressure yokes (`5.46 mm` wide, zero outer protrusion) riding inside tower U-slots with a `3.2 mm` top rubber-band retention channel and a mechanical hard-stop shoulder at `C_min = 23.85 mm`.
- [x] **`crank_arm` (1×) & `crank_knob` (1×)**: Flat-printed `30.0 mm` throw hex-keyed crank arm (`2.5×` mechanical leverage, `+3.71 mm` min desk clearance across 360°) with fluted free-spinning `Ø14 mm` grip knob.
- [x] **`axle_clip` (3×)**: Snap-on horseshoe C-clips (`1.80 mm` thick) locking both axles on the left tower and retaining the crank arm on the right drive tang.
- [x] **External Hardware**: **Zero screws/bearings required** — just **2 standard office rubber bands** (`#18`/`#32`, or double-wrapped larger band) hooked over the pressure yokes into the 45° tower notches (see `previews/rubber_band_guide.png`).

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `NOZZLE_DIA` | `0.40 mm` | Standard Bambu Lab A1 nozzle |
| `LINE_W` | `0.42 mm` | Default Bambu Studio perimeter line width |
| `WALL_T` | `5.46 mm` | 13 solid perimeters ($13 \times 0.42$) for rigid parallel bearing towers |
| `SHELL_T` | `2.52 mm` | 6 perimeters ($6 \times 0.42$) for lightweight 45° support-free feed ramp shell |
| `FIT_CLEAR` | `0.20 mm` | Running clearance per side (`Ø8.0 mm` axle journal in `8.40 mm` U-slot) |
| `HEX_CLEAR` | `0.22 mm` | Slip-fit clearance across flats (`8.00 mm` hex axle in `8.44 mm` roller/crank bore) |
| `AXIAL_CLEAR` | `0.35 mm` | End-play per side between roller rubbing collar and inner tower wall |
| `CENTER_DIST_MIN` | `23.85 mm` | Hard-stop mesh center distance (`0.066–0.105 mm` empty gap -> firm pinch on `0.10 mm` 80 gsm A4 paper under rubber-band tension) |
| `TIP_FILLET_R` / `ROOT_FILLET_R` | `0.60 / 0.72 mm` | Rounded-V tooth tips crease 80 gsm cellulose cleanly past elastic springback without cutting/tearing |
| `CRANK_OFFSET` | `3.30 mm` | Clears right tower wall, wrapped rubber band, flush yoke, and idler retention head across 360° |

## 4. Current Status
- **Current Phase**: Ready to Print (v2.0 verified & packaged for Bambu Lab A1)
- **Active Files**:
  - Parametric Generator: `design.py`
  - Bambu Studio Plate File: `paper_crimper_roller.3mf` (`0.12 MiB`, 1 plate, 8 unique meshes, 12 instances, `min margin 20.4 mm`, `min gap 6.0 mm`)
  - Previews:
    - `previews/diagnostic_views.png` (4-view orthographic + isometric via `tools/render_views.py`)
    - `previews/plate_sheet.png` (Bambu Lab A1 Plate 1 layout)
    - `previews/rubber_band_guide.png` (3-panel 3D rubber-band routing & installation guide)

## 5. Iteration Log & Learnings

### Iteration 1.0 (Prototype in scratch) - 2026-12-16
- **Changes Made**:
  - Initial `Z = 14` (`D_p = 28 mm`, `OD = 31 mm`) design with `32 mm` front-apron Maker's Mark cartouche, `5.6 mm` solid baseplate, and solid front ramp wedge (`75.0 mm` tall, `335.0 cm³` solid volume).
  - Kinematics analysis caught two key design upgrades before fabrication:
    1. Switched from fixed `0.45 mm` rigid gap to **rubber-band-tensioned floating top pressure yokes** with a tight `0.068–0.100 mm` hard-stop gap so `0.10 mm` 80 gsm A4 paper receives true plastic creasing pressure instead of springing back into faint waves.
    2. Visual side-profile check caught pressure-yoke side skirts extending into the crank plane; redesigned yokes flush with tower walls and added a full 360° crank-sweep collision check.

### Iteration 2.0 (Low-Profile Fast-Print Release) - 2026-12-16
- **Changes Made**:
  - Moved Maker's Mark to the **lower left outer tower wall** (`subtractive`, `20 mm` wide, `0.45 mm` deep, `1.58 mm` clear below lower C-clip) to eliminate the tall front apron.
  - Compacted rollers to `Z = 12` (`D_p = 24.0 mm`, `OD = 26.9 mm`, preserving exact `6.28 mm` crinkle pitch and `112 mm` half-A4 width) with `Ø8.0 mm` flat-printed horizontal hex axles.
  - Replaced solid baseplate and ramp wedge with an **open-center hollow H-frame base** (`3.20 mm` thick) + **45° thin-shell (`2.40 mm`) feed ramp**, cutting overall height by **26%** (`75.0 → 55.6 mm`) and total solid volume by **53%** (`335.0 → 156.5 cm³`, est. `~113 g` PLA).
  - Replaced protruding pegs with **self-locking 45° upward-inward rubber-band hook notches** in the front & rear tower walls (100% support-free, zero slip under upward band tension, and `+3.30 mm` crank offset so the right band clears the crank arm).
- **Automated Audits & Slicer Verification**:
  - **2D/3D OpenCASCADE Gear Sweep (`C = 23.85 mm`, `0°–30°`)**: `0.0000 mm³` interference across all 9 angles; uniform gap `[0.066, 0.105] mm` empty, `[0.142, 0.184] mm` with 1× 80 gsm sheet.
  - **Full Assembly Audit (14 pairs + 12 crank sweep angles `0°–330°`)**: `0.0000 mm³` collision everywhere; min crank desk clearance `+3.71 mm`.
  - **Watertight 2-Manifold Audit (`tools/mesh_audit.py`)**: All 8 unique STLs passed with `0` non-manifold edges and Bambu A1 bed compliance.
  - **Bambu Studio `.3mf` Packager (`tools/bambu_3mf_packager.py`)**: Verified `paper_crimper_roller.3mf` (`0.12 MiB`), 1 plate, 12 instances, `min margin 20.4 mm`, `min gap 6.0 mm`, `enable_support = 0`, `5 mm` outer brim on vertical rollers.
- **Learnings & Next Steps**:
  - Slice `paper_crimper_roller.3mf` in Bambu Studio (`0.20mm Standard @BBL A1`), print single Plate 1, install 2 standard office rubber bands per `previews/rubber_band_guide.png`, and test on single strips + half-A4 pastel sheets.
