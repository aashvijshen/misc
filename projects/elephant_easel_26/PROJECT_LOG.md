# Project: Baby Elephant at a Working Mini-Easel (`elephant_easel_26`)

## 1. Goal & Requirements
- **Purpose**: 26th birthday gift diorama combining elephants and painting — a plump, designer-toy-grade baby elephant wearing a snug slouchy French artist beret, holding a miniature paintbrush in its J-curled trunk in front of a working A-frame mini easel with a swappable 3D-printed blank canvas tile and a raised `"No. 26"` studio plaque.
- **Key Dimensions / Envelopes**:
  - Assembled diorama: `145.5 × 99.1 × 107.0 mm` (organic river-pebble studio tray — fits easily inside Bambu Lab A1 `256 × 256 × 256 mm` build volume).
  - Swappable canvas tile: `54.0 × 58.0 × 4.6 mm` (gallery-beveled `0.95 mm` wrapped canvas w/ miniature wooden stretcher-bar recess on back).
  - Total solid volume: `313.1 cm³` (~`175–202 g` PLA at 3 walls / 10–12% gyroid infill).
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, textured PEI plate).
- **Target Material (3 Staple Spools — Zero Niche Filaments)**:
  - **Plate 1 — Matte Ash Grey PLA:** `elephant_body.stl`
  - **Plate 2 — Matte Warm Light Brown / Latte PLA:** `plinth_base.stl`, `easel_front_frame.stl`, `easel_ledge_plaque.stl`, `easel_rear_leg.stl`, `brush_handle.stl`
  - **Plate 3 — Matte White PLA:** `canvas_tile.stl` (stays white; print front-face down on Textured PEI for authentic woven canvas texture!), plus quick-paint accents: `artist_beret.stl` (terracotta/burgundy), `brush_ferrule_tip.stl` (metallic gold on ferrule), `eye_pegs_pair.stl` (glossy black — or swap for off-the-shelf `6 mm` black half-round beads).
- **Maker's Mark**: `cartouche` (flush raised emblem inside recessed stadium pocket), applied to `bottom` (`Z = 0.00 mm`) face of `parts/plinth_base.stl`, `width_mm = 26.0`, `depth_mm = 0.50 mm`, via `~/playground/3d/tools/maker_mark.py`. Applied **prior** to manifold and all-pairs Boolean collision verification.

---

## 2. Component Breakdown (10 Print-Ready Parts — v8 Physical-Print Refinement)

| Plate / Spool | STL File | Dimensions (mm) | Triangles | Overhang / Supports | Notes |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **1 · Ash Grey** | `parts/elephant_body.stl` | `83.9 × 72.3 × 78.7` | `610,076` | Minimal `Tree Slim` (build-plate only; **`OH > 55° = 1.1%`**) | Hybrid Metaball (contoured brow/cheek cushions, **clean continuous mouth w/ zero side caves**, fluted floor-resting tail) + **smooth 8-pt rounded butterfly ears (`0.0 mm²` upper-rim `>45°` OH, `0.1 mm²` bottom `>75°` OH!)** + **wrinkled tapered `@`-curled trunk** + **draped A-stance forearms** → `0.28 mm` Voxel `REMESH` + flush scalloped toenails, rimmed hind sole pads, `Ø6.7 mm` eye sockets, **concentric `15°` beret seat (`0.0 mm` jut-out!)** & twin `40°` bottom sockets |
| **2 · Latte Brown** | `parts/plinth_base.stl` | `145.5 × 99.1 × 15.6` | `7,222` | **0 supports** (2-layer cartouche bridge) | **Organic river-pebble / studio-tray silhouette** w/ `1.0 mm × 45°` bottom chamfer, `3.2 mm` pillowed turned-wood top fillet, hidden rump anti-rotation key peg, 3 shallow `0.30 mm` inset easel glue-alignment marks, and `Z=0` Maker's Mark cartouche *(unchanged from v7)* |
| **2 · Latte Brown** | `parts/easel_front_frame.stl` | `43.3 × 93.8 × 8.4` | `2,190` | **0 supports** (`OH > 55° = 0.8%`) | **Sanded-wood `0.78 mm` rounded A-frame legs**, visible support-free D-profile wooden top dowel pin peeking out both sides, twin front mounting tenons *(unchanged from v7)* |
| **2 · Latte Brown** | `parts/easel_ledge_plaque.stl` | `56.0 × 11.8 × 10.9` | `6,682` | **0 supports** (`45°` lip ramp) | **Sanded-wood `0.62 mm` rounded corners**; OpenCASCADE B-Rep serif `"No. 26"` plaque (`25.5 × 5.2 mm`) on `+Z` top face *(unchanged from v7)* |
| **2 · Latte Brown** | `parts/easel_rear_leg.stl` | `35.4 × 74.6 × 5.0` | `246` | **0 supports** (`OH > 55° = 0.0%`) | **Sanded-wood `0.68 mm` rounded kickstand strut** (`16°` tilt, `22°` splay) *(unchanged from v7)* |
| **2 · Latte Brown** | `parts/brush_handle.stl` | `51.0 × 4.5 × 4.0` | `990` | **0 supports** | Ergonomic artist wooden handle swell (`Ø4.5 mm`) w/ `0.45 mm` hidden underside print flat & `Ø2.4 mm` coupling pin *(unchanged from v7)* |
| **3 · Matte White** | `parts/canvas_tile.stl` | `54.0 × 58.0 × 4.6` | `252` | **0 supports** | Soft `0.95 mm` gallery-wrapped corners; print front-face down on Textured PEI *(unchanged from v7)* |
| **3 · Matte White** | `parts/artist_beret.stl` | `41.3 × 38.5 × 20.3` | `4,424` | **0 supports** (`OH > 55° = 0.0%`) | **Tailored slouchy French beret** w/ compact `Ø27.6 mm` headband base sitting strictly inside the concentric cranium seat (**`0.0 mm` flat underside jut-out all 360°!**), asymmetric tilt fullness & 5 soft wool drape ripples |
| **3 · Matte White** | `parts/brush_ferrule_tip.stl` | `20.9 × 5.8 × 4.8` | `1,806` | **0 supports** | Stepped double-crimp gold-paintable ferrule (`Ø4.76 mm`) + fuller curved calligraphic flame bristle tuft *(unchanged from v7)* |
| **3 · Matte White** | `parts/eye_pegs_pair.stl` | `19.3 × 6.3 × 6.1` | `2,400` | **0 supports** (`0.0% OH > 46°`) | 2× `Ø6.3 mm` domed pegs w/ `45°` collar *(unchanged from v7)* |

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
- **Current Phase**: v8 Physical-Print Refinement Verified, Packed into 3-Plate `.3mf` & Ready to Print
- **Active Files**:
  - Generator Script: [design_blender.py](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/design_blender.py)
  - 3MF Plate Packer: [export_elephant_3mf.py](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/export_elephant_3mf.py)
  - Bambu Studio 3-Plate Project: [elephant_easel_26_a1_plates.3mf](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/elephant_easel_26_a1_plates.3mf) (`7.96 MiB`, 3 plates, `min_gap = 18.6 mm`, Tree Slim pre-configured on Plate 1 only)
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
  - Review v7 renders (`model_showcase.md`), then re-pack `elephant_easel_26_a1_plates.3mf` once approved.

### Iteration 7.0 - 2026-12-02 (Sculptural Overhaul: Folded Ears, Wrinkled Trunk, Draped Arms, Slouchy Beret, Sanded Easel & Organic Pebble Base)
- **Changes Made**:
  - **Sculpted Folded Ears (`build_sculpted_ear_mesh`)**: Added proud `~6.2 mm` rolled outer helix rim, deep `5.6 mm` concave inner concha bowl, organic tragus root fold, and S-curved lower cheek wave matching `concept_1_easel_color_1795955893605.jpg`.
  - **Wrinkled Tapered Trunk (`build_sculpted_trunk_mesh`)**: Replaced metaball trunk with a custom parametric swept mesh featuring broad oval cheek bridge, 4 tactile sculpted horizontal skin folds across the visible front bend, tighter `@`-spiral brush grip curl, and pinched cute trunk-tip dimple.
  - **Contoured Face & Draped Forearms**: Added soft baby brow arches, lower-eye cheek cushions, chin-to-chest neck tuck crease, plush pre-remesh clay cheek smile, relaxed A-stance draped forearms (`build_sculpted_forearm_mesh`) with subtle ankle creases, flush clay-sculpted scalloped toenails, bolder rimmed hind sole pads, and sculpted tail-tuft flutes.
  - **Slouchy Draped Beret**: Added tucked `Ø33.6 mm` headband cuff (hiding the crown terrace seam cleanly), asymmetric tilted slouch, and 5 soft wool drape ripples (`OH > 55° = 0.0%`).
  - **Sanded-Wood Easel & Organic Pebble Base**: Rounded all exposed easel edges (`0.62–0.78 mm` 3-segment bevels while keeping bed faces flat), added a support-free D-profile wooden dowel pin visibly peeking out both sides of the top header, upgraded the paintbrush swell & curved flame tip, and reshaped `plinth_base.stl` into an asymmetric organic river-pebble studio tray (`145.5 × 99.1 × 15.6 mm`, `3.2 mm` top fillet) with clean planar bottom cap for zero-coincidence Maker's Mark Boolean.
  - **Mesh Resolution & Speed**: Tightened `elephant_body` remesh to `0.28 mm` (`smooth_iters = 2`, `651,356` tris) and batched post-remesh Booleans into 2 passes (`14` cuts + `9` adds) with a `0.12 mm` non-coplanar bottom trim.
- **Final Verification Results**:
  - **`10 / 10` part STLs + post-mark `plinth_base.stl`:** `0` non-manifold edges, `0` boundary edges, `Z_min = 0.000 mm` (`tools/mesh_audit.py` PASS on all 10).
  - **All-Pairs Exact Boolean Collision Simulation (`55 / 55` pairs):** `0.0000 mm³` interference.
  - **Kinematic Canvas Tile Swap Simulation (`0 → 75 mm`):** `0.0000 mm³` interference.
  - **Overhang Audit:** `artist_beret.stl` `0.0% OH > 55°`, `easel_rear_leg.stl` `0.0%`, `easel_front_frame.stl` `0.8%`, `elephant_body.stl` `2.5%` (Tree Slim build-plate only).
  - **Bambu Studio 3-Plate `.3mf`:** Re-packed [`elephant_easel_26_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/elephant_easel_26_a1_plates.3mf) (`8.48 MiB`, `3` plates, `10` unique meshes, `min_gap = 18.6 mm`, `Tree Slim` strictly on Plate 1, ZIP CRC & XML verified).

### Iteration 8.0 - 2026-12-07 (Physical-Print Refinements: Zero-Jut-Out Beret, Continuous Mouth & Self-Supporting Rounded Ears)
- **Physical Bambu Lab A1 Print Feedback (from v7 print)**:
  1. **Beret underside jut-out:** Tilted beret's flat base (`17.3 mm` R) jutted out `+4.3–7.3 mm` past the back-left cranium (`9.7–12.0 mm` R) because `beret_origin` sat at `(1.3, -0.4)` instead of the tilted cranium pole `(+6.0, -4.3)`.
  2. **Mouth open sides / closed center:** The `neg=True` neck-tuck ellipsoid and two separate side-only dimple chains carved deep side caves while the trunk belly closed the center.
  3. **Ear lower & upper inner contours:** The hanging `d_lobe` created a `33.2 mm²` `>60°` (`7.6 mm²` near-horizontal `>75°`) bottom shelf on the ears, and the narrow `σ = 0.13` upper helix lip created `68.7 mm²` of `>45°` overhang inside the upper ear rim (`Z = 62–70 mm`).
- **Changes Made (100% Drop-In Compatible — Only `elephant_body.stl` & `artist_beret.stl` Need Reprinting)**:
  - **Concentric Tailored Beret Seat:** Fitted `m_beret_local` (`15°` roll / `4.5°` pitch) directly on the pure ear-free cranium slice (`head_R = [14.79, 15.38] mm` all 360° around) and narrowed `BERET_BASE_R` to `13.8 mm` (`14.21 mm` max X), guaranteeing **`max jut-out = -0.58 mm` (`0.0 mm` overhang past head all 360°!)** and tightened `terrace_cut` so the right ear root stays untouched.
  - **Clean Continuous Mouth:** Removed the harsh `neg=True` neck gash and side-only dimple chains; gently lifted `trunk_ctrl[1]` (`+1.4 mm`) and sculpted one continuous gentle smile dimple across the centerline.
  - **Self-Supporting 8-Point Rounded Butterfly Ears (Both Ears):** Replaced the drooping lower lobe with an 8-point periodic Catmull-Rom spline anchored deep into the lower cheek and softened the upper helix-to-bowl transition (`σ = 0.22`). Reduced upper-ear inner `OH > 45°` (`Z = 62–70 mm`) from **`68.7 mm² → 0.0 mm²`**, ear bottom `OH > 75°` from **`7.6 mm² → 0.1 mm²`**, ear `OH > 60°` from **`33.2 mm² → 8.1 mm²`**, and overall `elephant_body.stl` `OH > 55°` from **`2.5% → 1.1%`**.
- **Final Verification Results**:
  - **`10 / 10` part STLs + post-mark `plinth_base.stl`:** `0` non-manifold edges, `0` boundary edges, `Z_min = 0.000 mm` (`tools/mesh_audit.py` PASS on all 10).
  - **All-Pairs Exact Boolean Collision Simulation (`55 / 55` pairs):** `0.0000 mm³` interference.
  - **Kinematic Canvas Tile Swap Simulation (`0 → 75 mm`):** `0.0000 mm³` interference.
  - **Bambu Studio 3-Plate `.3mf`:** Re-packed [`elephant_easel_26_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/elephant_easel_26/elephant_easel_26_a1_plates.3mf) (`7.96 MiB`, `3` plates, `10` unique meshes, `min_gap = 18.6 mm`, `Tree Slim` strictly on Plate 1, ZIP CRC & XML verified).
