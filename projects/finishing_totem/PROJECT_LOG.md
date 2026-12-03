# Project: Watchmaker's Finish-Lab Spinner (`finishing_totem`)

## 1. Goal & Requirements
- **Purpose**: A compact, fast-printing (`~42 min` total, `~21 g` PLA) 2-part horological desk-fidget medallion specifically engineered so **every geometric zone exercises a distinct chapter of [`POST_PROCESSING_GUIDE.md`](file:///usr/local/google/home/aashvij/playground/3d/POST_PROCESSING_GUIDE.md)** using cheap standard PLA (*Traffic Red*, *Bright Yellow*, etc.)—letting you master slicer settings, clean support release, Filler Primer wet-sanding, sponge-stippled acrylics, dark crevice washes, and *Rub 'n Buff* cast-brass finishes before committing to a multi-part heirloom automaton.
- **Key Dimensions / Envelope**: $58.00 \times 58.00 \times 26.07\text{ mm}$ assembled footprint (`~20.6 g` PLA).
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, textured PEI plate).
- **Target Material**: Standard PLA (any color—specifically designed to test opaque priming & finishing over loud colors like Traffic Red and Bright Yellow).

---

## 2. Component Breakdown & Verified Mesh Audit (Iteration 1.0)

*(Exports native `.FCStd` and `.stl` deliverables by default; `.step` omitted per [`GEMINI.md`](file:///usr/local/google/home/aashvij/playground/3d/GEMINI.md) rules.)*

| # | Part Name | Deliverable Files | Bounding Box ($X \times Y \times Z$) | Triangles | Solid Volume ($\text{mm}^3$) | Non-Manifold Edges |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| **1** | **Totem Base Shell** | [`totem_shell.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/totem_shell.FCStd), [`totem_shell.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/totem_shell.stl) | $58.00 \times 58.00 \times 26.07\text{ mm}$ | `11,382` | `31,253.8` | **`0` (PASS)** |
| **2** | **Watchmaker Spinner Gear** | [`watchmaker_gear.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/watchmaker_gear.FCStd), [`watchmaker_gear.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/watchmaker_gear.stl) | $41.95 \times 41.95 \times 5.20\text{ mm}$ | `7,076` | `3,423.4` | **`0` (PASS)** |
| **Asm** | **Seated Assembly** | [`model.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/model.FCStd), [`model.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/model.stl) | $58.00 \times 58.00 \times 26.07\text{ mm}$ | `18,458` | `34,677.2` | **`0` (PASS)** |

---

## 3. Zone-by-Zone Practice Map (Indoor Zero-Fume Bangalore Track — `POST_PROCESSING_GUIDE.md`)

| Zone on Model | Geometric Feature | Indoor Zero-Fume Technique Being Tested | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **Zone A** *(Rear-Left Tower)* | Shallow $R = 28.0\text{ mm}$ spherical dome shoulder | **Sec. 1** Adaptive Layer Height (`0.20` $\rightarrow$ `0.08 mm`) + **Sec. 3A/3B** Thin smear of *TruCare Acrylic Putty* + *White/Grey Gesso* + Soapy-Bowl Wet-Sanding with **4-Sided Foam Nail Buffer** (`400` $\rightarrow$ `600`) | Zero stair-stepping rings felt by fingernail; porcelain-smooth dome with zero Traffic Red / Yellow bleed-through, zero airborne dust. |
| **Zone B** *(Rear-Right Tower)* | 3 steep "Vitruvian Heart" planar architectural facets | **Sec. 3A/3C** Foam Makeup-Sponge Stippled **Grey/White Gesso** $\rightarrow$ 2 thin coats acrylic (from DIY butter-paper wet palette, ceiling fan OFF) $\rightarrow$ **Water-Based Matte Acrylic Varnish** | Crisp facet ridges preserved; dead-even satin color in 2 thin stippled coats with zero brush strokes or humidity haze. |
| **Zone C** *(`-X` Left Side Wall)* | $14.0 \times 4.2 \times 6.2\text{ mm}$ flat-ceiling overhang alcove | **Sec. 2** `Tree Slim` support (`Top Z = 0.25 mm`, `3` concentric interface layers) + `1-sec` hair-dryer/heat pass on white stress marks + fingertip dab of *Acrylic Wall Putty* | Single small tree support snaps out cleanly in 3 seconds; white stress marks vanish on brief hot-air pass. |
| **Zone D** *(`+X` Right & `-X` Front Deck)* | Flat deck + $2.50 \times 1.80\text{ mm}$ tight U-groove + 4 micro-rivets | **Sec. 1** Top Surface Ironing (`30 mm/s`, `22%`) + **Sec. 3B** Pointed **Emery Nail File** inside groove + **Sec. 3C** Dark Crevice Wash (`1:10` black acrylic + water + tiny touch of Vim) | Glass-smooth top deck; dark wash settles cleanly inside the groove and around all 4 rivet bases. |
| **Part 2** *(`watchmaker_gear`)* | $\varnothing 42\text{ mm}$ 20-tooth skeletonized wheel + $45^\circ$ rim bevel + spin dimple | **Sec. 3C** Foam-stippled **Black Gesso** + 60-sec **Little Birdie Antique Gold Wax** *(or dry-brushed ₹35 Fevicryl Metallic Gold)* + **Bore Discipline** (keep Gesso out of the $\varnothing 6.10\text{ mm}$ center hole!) | Bright Yellow PLA turns into satin cast antique brass with dark recessed tooth roots and spins freely on the central snap post! |

---

## 4. Parametric Design Variables & Tolerances

| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `NOZZLE_DIA` / `LINE_WIDTH` | `0.40 mm` / `0.42 mm` | Standard Bambu Lab A1 profile |
| `BED_CHAMFER` | `1.20 mm × 45°` (shell), `0.55 mm × 45°` (gear) | Eliminates first-layer elephant's foot cleanly |
| `SPINDLE_DIA` (`2 * SPINDLE_R`) | `5.60 mm` | Central cylindrical bearing post |
| `GEAR_BORE_DIA` (`2 * GEAR_BORE_R`) | `6.10 mm` | **`0.25 mm/side` radial spin clearance** (`0.50 mm` diametral) |
| `THRUST_BOSS_CLEARANCE` | `0.25 mm` axial | Low-friction $\varnothing 9.60\text{ mm}$ raised thrust ring under gear hub |
| `SNAP_LIP_DIA` (`2 * SNAP_LIP_R`) | `6.24 mm` (with `1.50 mm` flex slot) | Gentle `0.07 mm/side` elastic click retention (`0.40 mm` axial play when seated) |
| `GROOVE_WIDTH` / `DEPTH` | `2.50 mm` / `1.80 mm` | Sized specifically to test pointed sanding twigs & folded foam sponges |

---

## 5. Current Status & Previews
- **Current Phase**: Iteration 1.0 Complete — Verified & Ready to Slice (`~42 min`, `~21 g` PLA for both parts on 1 plate).
- **Active Files**:
  - Builder & Verifier Script: [`build_totem.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/build_totem.py)
  - Diagnostic Sheets:
    - [Assembly Diagnostic Views](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/previews/diagnostic_views.png)
    - [Totem Shell Diagnostic Views](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/previews/diagnostic_totem_shell.png)
    - [Watchmaker Gear Diagnostic Views](file:///usr/local/google/home/aashvij/playground/3d/projects/finishing_totem/previews/diagnostic_watchmaker_gear.png)

---

## 6. Iteration Log & Learnings

### Iteration 1.0 - 2026-11-17
- **Changes Made**:
  1. Modeled parametric octagonal `totem_shell` ($58 \times 58 \times 26.5\text{ mm}$) integrating all 4 surface-finishing test zones (Zone A spherical dome, Zone B planar architectural facets, Zone C $14\text{ mm}$ overhang test alcove, Zone D ironed deck + $2.5\text{ mm}$ crevice groove + 4 dome rivets) around a beveled $\varnothing 46\text{ mm}$ watchmaker gallery basin with front thumb-flick scallop and central split-cantilever snap spindle.
  2. Modeled `watchmaker_gear` ($\varnothing 41.95 \times 5.20\text{ mm}$, 20 teeth, 5 tapered skeletonized spokes, $45^\circ$ inner rim bevel, decorative studs, and spherical finger-spin dimple).
  3. **Kinematic Collision Simulation**: Verified **`0.000000 mm³` Boolean intersection** across all 12 rotation angles ($0^\circ, 30^\circ, \dots, 330^\circ$) and **`0` non-manifold edges** (`100%` watertight) across `totem_shell.stl`, `watchmaker_gear.stl`, and `model.stl`.
- **Recommended First Slicer Run**:
  - Place `totem_shell.stl` and `watchmaker_gear.stl` flat on one plate (or slice separately if testing Top Ironing on `watchmaker_gear.stl` while testing Adaptive Layer Height on `totem_shell.stl`—in Bambu Studio you can also set **Per-Object settings** on the same plate!).

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `finishing_totem_a1_plates.3mf` (1 plate (`totem_shell` Tree Slim alcove + `watchmaker_gear` 0 supports)).
