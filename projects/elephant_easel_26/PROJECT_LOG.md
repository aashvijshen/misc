# Project: Baby Elephant at a Working Mini-Easel (`elephant_easel_26`)

## 1. Goal & Requirements
- **Purpose**: 26th birthday gift diorama combining elephants and painting — a plump, designer-toy-grade baby elephant wearing a snug slouchy French artist beret, holding a miniature paintbrush in its J-curled trunk in front of a working A-frame mini easel with a swappable 3D-printed blank canvas tile and a raised `"No. 26"` studio plaque.
- **Key Dimensions / Envelopes**:
  - Assembled diorama: `140.0 × 104.0 × 106.0 mm` (fits easily inside Bambu Lab A1 `256 × 256 × 256 mm` build volume).
  - Swappable canvas tile: `54.0 × 58.0 × 4.6 mm` (compact gallery-beveled square-ish canvas w/ miniature wooden stretcher-bar recess on back).
  - Total solid volume: `299.1 cm³` (~`165–193 g` PLA at 3 walls / 10–12% gyroid infill).
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, textured PEI plate).
- **Target Material (3 Staple Spools — Zero Niche Filaments)**:
  - **Plate 1 — Matte Ash Grey PLA:** `elephant_body.stl`
  - **Plate 2 — Matte Warm Light Brown / Latte PLA:** `plinth_base.stl`, `easel_front_frame.stl`, `easel_ledge_plaque.stl`, `easel_rear_leg.stl`, `brush_handle.stl`
  - **Plate 3 — Matte White PLA:** `canvas_tile.stl` (stays white; print front-face down on Textured PEI for authentic woven canvas texture!), plus quick-paint accents: `artist_beret.stl` (terracotta/burgundy), `brush_ferrule_tip.stl` (metallic gold on ferrule), `eye_pegs_pair.stl` (glossy black — or swap for off-the-shelf `6 mm` black half-round beads).
- **Maker's Mark**: `cartouche` (flush raised emblem inside recessed stadium pocket), applied to `bottom` (`Z = 0.00 mm`) face of `parts/plinth_base.stl`, `width_mm = 26.0`, `depth_mm = 0.50 mm`, via `~/playground/3d/tools/maker_mark.py`. Applied **prior** to manifold and all-pairs Boolean collision verification.

---

## 2. Component Breakdown (10 Print-Ready Parts — v6 Final Edition)

| Plate / Spool | STL File | Dimensions (mm) | Triangles | Overhang / Supports | Notes |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **1 · Ash Grey** | `parts/elephant_body.stl` | `84.5 × 70.5 × 78.5` | `480,540` | Minimal `Tree Slim` (build-plate only under trunk curl; `OH > 55° = 1.4%`) | Hybrid Metaball + parametric butterfly-wing ears + proud forearms + splayed hind legs + **floor-resting lower-bum baby tail w/ plump teardrop tuft (`Z = 0`, 100% support-free!)** → `0.31 mm` Voxel `REMESH` + crisp front toe arches, rimmed circular hind sole pads, smile, `Ø6.7 mm` eye sockets, `18°` beret seat & twin `40°` bottom sockets |
| **2 · Latte Brown** | `parts/plinth_base.stl` | `140.0 × 104.0 × 15.6` | `5,972` | **0 supports** (2-layer cartouche bridge) | Seamless hole-free oval wood-style plinth w/ `1.0 mm × 45°` bottom chamfer, `2.8 mm` top fillet, hidden rump anti-rotation key peg, **3 shallow `0.30 mm` inset easel glue-alignment marks** (completely hidden under glued feet!), and `Z=0` Maker's Mark cartouche |
| **2 · Latte Brown** | `parts/easel_front_frame.stl` | `43.5 × 94.0 × 8.4` | `812` | **0 supports** (`1.0%` bridged mortise) | Flat-bottomed `5.6 mm` A-frame legs (trimmed flush at plinth deck), dual top mast tips, horizontal wooden top cross-pin, twin front mounting tenons |
| **2 · Latte Brown** | `parts/easel_ledge_plaque.stl` | `56.0 × 11.8 × 10.9` | `6,484` | **0 supports** (`45°` lip ramp) | Prints back-down so OpenCASCADE B-Rep serif `"No. 26"` plaque (`25.5 × 5.2 mm`) prints razor-sharp on `+Z` top face |
| **2 · Latte Brown** | `parts/easel_rear_leg.stl` | `35.4 × 74.8 × 5.0` | `106` | **0 supports** (`max 0.0°`) | Flat-bottomed kickstand strut (`16°` tilt, `22°` splay) gluing flush onto the rear alignment guide |
| **2 · Latte Brown** | `parts/brush_handle.stl` | `51.0 × 4.1 × 3.6` | `908` | **0 supports** | Chunkier wooden artist handle (`Ø4.1 mm`) w/ `0.45 mm` hidden underside print flat & `Ø2.3 mm` coupling pin |
| **3 · Matte White** | `parts/canvas_tile.stl` | `54.0 × 58.0 × 4.6` | `172` | **0 supports** (`max 22.5°`) | Front face down at `Z=0` on Textured PEI for real linen tooth; authentic miniature stretcher-bar recess on back |
| **3 · Matte White** | `parts/artist_beret.stl` | `41.6 × 39.2 × 19.5` | `3,898` | **0 supports** (`max 42.5°`, `0.0% OH > 46°`) | Snug `Ø32.8 mm`-base plush domed wool-style French beret hugging the cranium seamlessly; paint terracotta/burgundy |
| **3 · Matte White** | `parts/brush_ferrule_tip.stl` | `20.4 × 5.4 × 4.4` | `1,592` | **0 supports** | Stepped double-crimp gold-paintable ferrule + full sculpted flame/teardrop artist bristle tuft |
| **3 · Matte White** | `parts/eye_pegs_pair.stl` | `19.3 × 6.3 × 6.1` | `2,400` | **0 supports** (`max 44.9°`, `0.0% OH > 46°`) | 2× `Ø6.3 mm` domed pegs w/ `45°` collar; paint black + gloss drop (or swap for `6 mm` beads) |

---

## 3. Parametric Design Variables & Tolerances

| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `NOZZLE_DIA` / `LINE_WIDTH` | `0.40 mm` / `0.42 mm` | Standard Bambu Lab A1 profile |
| `FIT_CLEAR` / `SNUG_CLEAR` | `0.20 mm` / `0.15 mm` | Reliable drop-in & friction fits on Bambu A1 PLA |
| `EASEL_FOOT_TENON_DEPTH` | `0.00 mm` | Flush flat-bottomed easel feet glue seamlessly onto plinth top deck (zero visible slots!) |
| `EASEL_GLUE_MARK_DEPTH` / scale | `0.30 mm` / `0.78×` | Shallow micro glue-well guides hidden completely beneath each `5.6 mm` easel foot |
| `BERET_TILT_ROLL_DEG` / `BERET_BASE_R` | `+18.0°` / `16.4 mm` | Tilts jauntily toward right ear while wrapping the cranium seamlessly |
| `BRUSH_CANVAS_HOVER` | `1.80 mm` | Mid-stroke look with guaranteed tool-free vertical canvas swaps |
| `TRUNK_BORE_R` | `2.38 mm` (`Ø4.76 mm`) | Smoothly passes both `Ø4.1 mm` wooden handle and `Ø4.36 mm` ferrule |
| `EYE_SOCKET_D` / `EYE_PEG_D` | `6.70 mm` / `6.30 mm` | Big sparkling kawaii eyes (also fits `6 mm` beads w/ dab of glue) |
| `PLINTH_BOT_CHAMFER` | `1.0 mm × 45°` | Eliminates Layer-1 elephant's foot on textured PEI |

---

## 4. Recommended Bambu Studio Slicer Settings & Assembly
- **Layer height:** `0.20 mm Standard` + **Variable / Adaptive Layer Height** (`Quality/Speed = 0.3`, `Smooth = 5`) on `elephant_body.stl` and `artist_beret.stl`.
- **Walls & Infill:** `55 mm/s` outer walls, **3 perimeters**, **10–12% Gyroid infill**.
- **Supports:** **Disabled** on Plates 2 & 3 (all 9 parts are `100%` support-free). On `elephant_body.stl` only, enable `Tree (auto)` → `Tree Slim`, `On build plate only`, `Top Z Distance = 0.25 mm`, `3` Concentric top interface layers (supports only the curled trunk underside).
- **Easel Gluing Tip:** Assemble the easel (`easel_front_frame` + `easel_rear_leg` + `easel_ledge_plaque`) first, place a tiny dab of gel CA glue inside each of the three `0.30 mm` inset square marks on `plinth_base.stl`, and center the 3 flat easel feet directly over them.

---

## 5. Current Status
- **Current Phase**: v6 Final Edition Modeled, Verified & Ready to Slice / Print
- **Active Files**:
  - Generator Script: [design_blender.py](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/design_blender.py)
  - 3MF Plate Packer: [export_elephant_3mf.py](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/export_elephant_3mf.py)
  - Bambu Studio 3-Plate Project: [elephant_easel_26_a1_plates.3mf](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/elephant_easel_26_a1_plates.3mf) (`6.31 MiB`, 3 plates, `min_gap = 12.5 mm`, Tree Slim pre-configured on Plate 1 only)
  - Blender Source: [model.blend](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/model.blend)
  - FreeCAD Document: [model.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/model.FCStd)
  - Assembled Preview Mesh: [model.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/model.stl)
  - Print-Ready Part STLs: `parts/*.stl` (`10` parts)
  - Audit Report: [build_audit.json](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/build_audit.json)
  - Previews:
    - [previews/a1_3mf_plates_sheet.png](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/previews/a1_3mf_plates_sheet.png)
    - [previews/diagnostic_views.png](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/previews/diagnostic_views.png)
    - [previews/hero_studio_render.png](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/previews/hero_studio_render.png)
    - [previews/side_detail_render.png](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/previews/side_detail_render.png)
    - [previews/rear_joinery_render.png](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/previews/rear_joinery_render.png)
    - [previews/plinth_top_guides.png](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/previews/plinth_top_guides.png)
    - [previews/underside_maker_mark.png](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/previews/underside_maker_mark.png)

---

## 6. Iteration Log & Learnings

### Iteration 1.0 - 2026-11-29 (Initial Multi-Part Build + Automated Audits)
- Built full 10-part parametric Blender 5.0 `bpy` assembly, applied `cartouche` Maker's Mark (`26.0 × 0.50 mm`) to `Z = 0` plinth underside, and resolved initial manifold & foot-pocket clearances.

### Iteration 2.0 / 3.0 - 2026-11-29 (OpenCASCADE Plaque Text & Sculptural Polish)
- Switched `"No. 26"` plaque to FreeCAD OpenCASCADE `Part.makeWireString` B-Rep extrusion (`5` crisp watertight serif glyphs), hid anti-rotation key peg under rear rump, and achieved `55/55` `0.0000 mm³` collision pass.

### Iteration 4.0 - 2026-11-30 (Designer-Toy Sculptural Redesign)
- Added parametric butterfly-wing sculpted ears (`+24°` open sweep), wide-band snug plush French beret (`+18°` tilt, `0.0% OH > 46°`), articulated limbs with 3 crisp front toes & forward-outward circular hind sole pads, compact `54 × 58 mm` canvas & refined easel with top dowel cross-pin, and chunkier gold-ferrule flame-tip brush.

### Iteration 5.0 - 2026-11-30 (Seamless Plinth Guides, Prouder Forearms & Visible Support-Free Tail)
- **Changes Made**:
  - Removed the 3 deep easel foot slots from `plinth_base.stl`, trimmed all 3 easel legs strictly flush at `Z = 12.0 mm`, and added **3 subtle `0.30 mm`-deep `0.78×` inset alignment glue-wells** completely hidden beneath the glued easel feet.
  - Trimmed the lower front tummy back slightly and brought both front pillar forearms prouder from shoulder (`Z = 28.5 mm`) down to the 3 front toes.
  - Sculpted a playful, sturdy **protruding upturned baby elephant tail with plump teardrop tuft** (`<= 38°` slope — `0.0 mm²` added steep overhang!), peeking out cutely in both rear and hero 3/4 views.
- **Final Verification Results**:
  - **`10 / 10` part STLs + post-mark `plinth_base.stl`:** `0` non-manifold edges, `0` boundary edges, `Z_min = 0.000 mm` (`tools/mesh_audit.py` PASS on all 10).
  - **All-Pairs Exact Boolean Collision Simulation (`55 / 55` pairs):** `0.0000 mm³` interference.
  - **Kinematic Canvas Tile Swap Simulation (`0 → 75 mm`):** `0.0000 mm³` interference.
### Iteration 6.0 - 2026-11-30 (Natural Floor-Resting Bum Tail)
- **Changes Made**:
  - Repositioned the tail root dead-center on the **lower rear bum** (`X = 0, Y = +17.5, Z = 13.5 mm`) and draped it naturally downward onto the `Z = 0.00 mm` plinth floor, curling gently right into a plump teardrop tail-tuft (`100%` support-free, rock-solid bed contact, anatomically natural silhouette).
- **Final Verification Results**:
  - **`10 / 10` part STLs + post-mark `plinth_base.stl`:** `0` non-manifold edges, `0` boundary edges, `Z_min = 0.000 mm` (`tools/mesh_audit.py` PASS on all 10; `elephant_body.stl` `OH > 55° = 1.4%`).
  - **All-Pairs Exact Boolean Collision Simulation (`55 / 55` pairs):** `0.0000 mm³` interference.
  - **Kinematic Canvas Tile Swap Simulation (`0 → 75 mm`):** `0.0000 mm³` interference.
- **Next Steps**:
  - Slice Plates 1–3 in Bambu Studio, run physical fit test on Bambu Lab A1, and log print times & fit feedback here.
