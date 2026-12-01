# Project Log: Sleepy Rain Frog & Glowing Toadstool Tealight Lamp (`frog_mushroom_lamp`)

## 1. Overview & Concept
A cozy, modular, zero-support, multi-color (no AMS required) 3D-printable desktop nightlight featuring a **wide, squat "mochi" desert rain frog wearing a draping forest leaf hat** resting on a **tufted woodland moss and river cobblestone base** beneath an **oversized spotted coral toadstool lamp** (with a gently curved pear stem and 3D-undulating ruffled veil skirt) and a **matching front-left miniature baby toadstool sprout**. An internal **LED tealight** sits inside the translucent ribbed gill diffuser, illuminating the 60 curved radial mushroom gills downward onto the frog and baby mushroom while diffusing a warm glow through the coral cap above.

## 2. Exact User LED Tealight Specifications & Clearances
- **LED Tealight Base Cup Diameter**: $\varnothing 37.00\text{ mm}$ ($R = 18.50\text{ mm}$)
- **LED Tealight Base Cup Height**: $19.00\text{ mm}$
- **LED Tealight Wick / Flame Height**: $16.00\text{ mm}$
- **Total LED Tealight Height**: **$35.00\text{ mm}$** (seated at $Z = 72.55\text{ mm} \dots 107.50\text{ mm}$)
- **Tealight Cradle Pocket (`gill_diffuser`)**:
  - Inner Diameter: $\varnothing 37.80\text{ mm}$ ($R = 18.90\text{ mm}$, $+0.40\text{ mm}$ radial slip clearance all around)
  - Collar Wall Height: $9.00\text{ mm}$ with $8$ radial light-transmission windows
  - Central Bottom Finger Push-Hole: $\varnothing 16.40\text{ mm}$ (for easy tealight removal)
- **Vertical Wick Headroom (`mushroom_cap`)**:
  - Wick tip at $Z = 107.50\text{ mm}$; inner contoured conical-bell vault ceiling at $Z = 112.40\text{ mm}$ apex / $112.20\text{ mm}$ across wick tip (**$+4.70\text{–}4.90\text{ mm}$ clear vertical headroom**).

## 3. Modular 7-Part Breakdown & Verified Mesh Audit (Iteration 8.0)

*(Note: Exports `.FCStd` and `.stl` by default; `.step` files are omitted unless explicitly requested.)*

| # | Part Name | Suggested Filament | Bounding Box ($X \times Y \times Z$) | Triangles | Volume ($\text{mm}^3$) | Non-Manifold Edges |
|---|---|---|---|---|---|---|
| 1 | [`moss_base.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/moss_base.stl) | Earth Brown / Moss PLA | $105.46 \times 98.06 \times 16.90\text{ mm}$ | $343,810$ | $78,134.9$ | `0` |
| 2 | [`mushroom_stem.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_stem.stl) | Matte Cream / Speckled PLA | $44.41 \times 38.53 \times 66.20\text{ mm}$ | $49,008$ | $47,375.8$ | `0` |
| 3 | [`gill_diffuser.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/gill_diffuser.stl) | Translucent Warm White / Cream PLA | $111.60 \times 111.60 \times 14.80\text{ mm}$ | $11,544$ | $25,866.0$ | `0` |
| 4 | [`mushroom_cap.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_cap.stl) | Coral Red / Terracotta PLA | $119.80 \times 119.80 \times 91.68\text{ mm}$ | $88,830$ | $46,703.0$ | `0` |
| 5 | [`cap_spots.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/cap_spots.stl) | Matte Snow White PLA | $93.58 \times 93.39 \times 88.66\text{ mm}$ | $21,520$ | $2,034.2$ | `0` |
| 6 | [`sleepy_frog.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/sleepy_frog.stl) | Pastel Mint Green PLA (`0.08 mm` layer height) | $30.99 \times 28.48 \times 21.25\text{ mm}$ | $379,408$ | $10,211.8$ | `0` |
| 7 | [`leaf_hat.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/leaf_hat.stl) | Forest Green PLA (`0.08 mm` layer height, vertical) | $31.34 \times 31.91 \times 11.80\text{ mm}$ | $267,928$ | $1,738.2$ | `0` |
| Ref | [`tealight_reference.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/tealight_reference.stl) | *(Virtual $\varnothing 37\times 35\text{ mm}$ LED Tealight)* | $37.00 \times 36.99 \times 34.95\text{ mm}$ | $836$ | $20,868.0$ | `0` |

## 4. Iteration Log & Learnings

### Iteration 8.0 - 2026-12-01
- **Visual & Print-Quality Feedback (`0.08 mm` Extra Fine Print Prep)**:
  - [`sleepy_frog.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/sleepy_frog.stl) showed a single off-center pinhole above the left side of the smile: the two `r = 0.48 mm` nostril spheres at `ly = 10.65 mm` interacted with a `~0.24 mm` left-right face skew (from unrotated metaball ellipsoids at `FROG_YAW_DEG = -160°`), burying the right nostril inside the head (`11.13 < 11.29 mm`) while letting only the left nostril graze through (`11.13 > 11.05 mm`).
  - At `0.22 mm` voxel resolution (`134,008` tris), the frog's closed eyelid slits and U-smile also showed slight jaggedness when printed at `0.08 mm` layer height.
  - [`leaf_hat.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/leaf_hat.stl) had very delicate veins limited to the front half of the canopy, leaving the back half bare.
- **Changes Made (100% Drop-In Compatible with All 5 Other Printed Parts)**:
  - **Clean Ultra-Fine [`sleepy_frog.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/sleepy_frog.stl)**:
    - Removed the sub-nozzle nostril cuts completely for a clean, minimalist mochi face.
    - Upgraded facial cutter resolution (`48 → 96` vertices on eyelid slits and smile; `64 × 48` on belly pad and eye spheres) and tightened `VoxelRemeshFine` from `0.22 mm` → **`0.13 mm`** (`134,008 → 379,408` tris) with 2-pass `SmoothFine` (`0.40`), eliminating eye/smile jaggies for `0.08 mm` layer height printing while keeping the exact outer silhouette and socket/hat interfaces.
  - **Bolder 360° Low-Slope Veins on [`leaf_hat.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/leaf_hat.stl)**:
    - Replaced the front-only midrib with a smooth continuous peltate midrib (`0.48 mm` front tapering to `0.34 mm` rear, `σ = 1.02 mm`), boosted the 3 front/side curved lateral vein pairs (`0.22 → 0.34 mm`), and added 2 back-swept rear lateral vein pairs (`0.29 mm`, `σ = 0.96 mm`) completing the rear canopy.
    - Kept all ridge flanks broad and smooth (`≤ 22°` max slope) so printing vertically in Bambu Studio triggers **zero** extra supports.
  - Verified all 5 untouched STLs (`moss_base.stl`, `mushroom_stem.stl`, `gill_diffuser.stl`, `mushroom_cap.stl`, `cap_spots.stl`) remained **100% SHA-256 byte-identical**.
- **Verification**:
  - All 8 STLs passed with **`0` non-manifold edges**.
  - All 10 Blender 5.0 Exact Boolean assembly pairs and both `-0.18 mm` gravity-seated settle checks (`moss_base <-> mushroom_stem` and `moss_base <-> sleepy_frog`) passed with **`0.0000 mm³` overlap**.
  - Before/after overhang audit on `leaf_hat.stl` across all 4 vertical print orientations (`±X`, `±Y` up) confirmed **`+0.0 mm²`** increase in `>45°` and `>60°` overhang area (`50.7 → 50.6 mm²`, `41.3 → 41.3 mm²`, `47.4 → 47.4 mm²`, `48.9 → 48.8 mm²`).
  - Refreshed [`full_assembly.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/full_assembly.stl), [`assembled_glow_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/previews/assembled_glow_render.png), [`exploded_cad_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/previews/exploded_cad_render.png), and [`diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/previews/diagnostic_views.png).
- **Bambu Lab A1 3-Plate `.3mf` Deliverable ([`frog_mushroom_lamp_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/frog_mushroom_lamp_a1_plates.3mf), `14.16 MiB`)**:
  - Generated via [`export_frog_lamp_3mf.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/export_frog_lamp_3mf.py) using the native Bambu Studio 3MF Production Extension (`requiredextensions="p"`, globally unique mesh IDs `1..25` & wrapper IDs `101..125`, 2-column `307.2 mm` grid, no fake `.gcode`), with **global Tree Slim supports enabled** (`enable_support=1`, `tree(auto)`, `tree_slim`, `On build plate only`, `Top Z=0.22 mm`, `3` concentric interface layers, `3` walls, `12%` Gyroid):
    - **Plate 1 — White PLA (`#F4F1EA`, 20 objects):** `Gill_Diffuser` (flipped $180^\circ$ so all 60 gill blades face UP), `Big_Mushroom_Stem`, `Baby_Mushroom_Stem` (`5 mm` outer brim), and all 17 `Cap_Spots` (14 big + 3 baby, each rotated flush onto its exact flat backing face on `Z = 0`).
    - **Plate 2 — Red / Coral PLA (`#D94E41`, 2 objects):** `Big_Mushroom_Cap` + `Baby_Mushroom_Cap` (split & seated upright on `Z = 0`).
    - **Plate 3 — Green PLA (`#4A8F52`, 3 objects):** `Moss_Base`, `Sleepy_Frog` (facing front), and `Leaf_Hat_Vertical` (`Roll_X +75°` vertical orientation with `5 mm` outer brim; `0.0 mm²` overhang on visible top veins/sprout).
  - Round-trip `.3mf` verification passed: ZIP CRC OK, all 25 objects watertight (`1,162,048` tris total, `0` ID collisions, all `Z_min == 0.000 mm`), bed bounds `[10..246 mm]` (`18.6 mm` min inter-part gap), visual contact sheet verified ([`previews/a1_3mf_plates_sheet.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/previews/a1_3mf_plates_sheet.png)).

### Iteration 7.0 - 2026-11-04
- **Physical Print Feedback (`printed_cap.jpg`)**:
  - Top of the printed big [`mushroom_cap.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_cap.stl) had a flimsy, paper-thin circular ring with open slicer gaps around $r \approx 15.0\text{ mm}$, and the 4 inner-ring spot pockets (`SPOT_SPECS[1..4]` at $r = 15.5\text{–}18.0\text{ mm}$) punched completely through as open holes.
  - **Root Cause**: When the outer cap dome switched to the conical-bell profile (`cap_conical_bell_rz_and_normal`, $Z_{\text{outer}}(15.0) = 110.77\text{ mm}$), the inner cavity remained a legacy flat-roofed cone `Part.makeCone(51.80, 15.00, 27.50)` with a sharp circular roof edge at $(r = 15.0\text{ mm}, Z = 110.50\text{ mm})$. Normal wall thickness dropped to **`0.24 mm`** at $r = 15.0\text{ mm}$ ($< 0.42\text{ mm}$ single perimeter) and **`0.50–0.74 mm`** at the 4 inner-ring spots, causing `1.50 mm`-deep spot pockets to punch straight through.
- **Changes Made (100% Drop-In Compatible with All Already-Printed Parts & White Spots)**:
  - Replaced `Part.makeCone(51.80, 15.00, 27.50)` with `make_revolved_cap_inner_cavity(wall_thickness=3.20)` — a smooth $360^\circ$ revolved inner vault offset inward by **`3.20 mm`** along the exact conical-bell surface normal (`Z = 112.40 mm` at $r = 0$, $+4.70\text{–}4.90\text{ mm}$ vertical wick headroom).
  - Un-spotted cap dome now has a uniform **`3.20 mm`** structural shell (~7–8 perimeters — sturdy while transmitting a warm coral glow), and every `1.50 mm`-deep spot pocket has a solid, closed **`1.70 mm` (`4`-perimeter)** backing floor.
  - Upgraded `mushroom_cap` revolution density (`n_lip = 36`, `n_dome = 96`, `n_vault = 96`, `deflection = 0.02 mm` $\to$ `88,830` tris, volume `38,976.2` $\to$ `46,703.0 mm³`).
  - Kept `cav_bottom_lip`, `cav_step_lip`, outer `cap_conical_bell_rz_and_normal` surface, all 14 `SPOT_SPECS` pocket coordinates, and all 6 other STL files (`cap_spots.stl`, `gill_diffuser.stl`, `mushroom_stem.stl`, `moss_base.stl`, `sleepy_frog.stl`, `leaf_hat.stl`) **100% byte-identical**.
- **Verification**:
  - `BVHTree` raycast wall-thickness audit across all 14 spot pockets (center + 8 perimeter points each) and 792 concentric dome rays (`r = 2..46 mm`) confirmed **`1.70 mm` minimum solid floor thickness everywhere** (`1.71 mm` min along the $r = 15.0\text{ mm}$ ring).
  - All 28 FreeCAD CAD pairs and all 10 Blender 5.0 Exact Boolean pairs passed with **`0.0000 mm³` overlap** and **`0` non-manifold edges**.

### Iteration 6.0 - 2026-11-03
- **Physical Print Feedback (Iteration 5 on Bambu Lab A1)**:
  - Overall assembled print came out gorgeous, with three physical observations:
    1. [`moss_base.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/moss_base.stl) unexpectedly required slicer supports (`4,298.5 mm²` of $>30^\circ$ horizontal overhang from an elevated `Z = 5.2 mm` core metaball arch + spherical lower equators on the 22 perimeter cobblestones).
    2. Outer seating basins on [`moss_base.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/moss_base.stl) had visible `2.0–4.8 mm` circular moats around the pear-shaped stem and non-circular mochi frog.
    3. [`leaf_hat.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/leaf_hat.stl) showed visible lines due to both `0.20 mm` stairstepping on shallow slopes and the coarse `1,994`-triangle `ruled=True` FreeCAD loft.
- **Changes Made (100% Drop-In Compatible with Already-Printed Iteration 5 Parts)**:
  - **Support-Free, Snug-Pocket [`moss_base.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/moss_base.stl)**:
    - Grounded the foundation metaball mound at `Z = -0.4 mm` + paired rim hummock skirts and replaced spherical cobblestone bottoms with outward-drafted vertical stone skirts seated cleanly on `Z = 0.00 mm`. Reduced $>30^\circ$ and $>45^\circ$ overhang area from **`4,298.5 mm²` / `4,873.4 mm²` down to `0.00 mm²` / `0.00 mm²`** (100% zero-support in Bambu Studio).
    - Replaced oversized circular guard cones with custom-contoured, vertically monotone drop-in silhouette pockets sampled directly from [`sleepy_frog.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/sleepy_frog.stl) and [`mushroom_stem.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_stem.stl) (`~0.35–0.45 mm` snug radial clearance) while keeping `StemSock` ($\varnothing 22.40\text{ mm}$), `BabySock` ($\varnothing 6.80\text{ mm}$), and `FrogPeg` ($\varnothing 9.50 \to 8.90\text{ mm}$) 100% unchanged.
  - **High-Resolution Sculpted [`leaf_hat.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/leaf_hat.stl)**:
    - Upgraded from `1,994` faceted triangles to **`265,944` silky-smooth triangles** (`0.13 mm` voxel sculpt + Laplacian polish) with a plush $180^\circ$ rolled leaf margin (`1.64 mm` edge thickness), raised central midrib & 3 pairs of curved lateral veins, smoothly filleted curved sprout stem, `+0.20 mm` frog-head saddle clearance, and identical mounting peg (`Z = 27.00 .. 30.85 mm`, `R = 2.75 -> 2.98 mm`). Recommended print profile: **`0.08 mm` Extra Fine** (or Adaptive Layer Height).
  - Kept [`mushroom_stem.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_stem.stl), [`gill_diffuser.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/gill_diffuser.stl), [`mushroom_cap.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_cap.stl), [`cap_spots.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/cap_spots.stl), and [`sleepy_frog.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/sleepy_frog.stl) **100% byte-identical** so only `moss_base.stl` and `leaf_hat.stl` need reprinting.
- **Verification**:
  - All 28 FreeCAD CAD pairs, all 10 Blender 5.0 Exact Boolean pairs, and `-0.18 mm` gravity-seated physical settle checks passed with **`0.0000 mm³` overlap**, **`0` non-manifold edges**, and **`0.00 mm²` overhang** on `moss_base.stl`.

### Iteration 5.0 - 2026-10-18
- **Changes Made**:
  - **Front-Left Baby Toadstool Sprout (`BX = -32.5, BY = -11.5` curving to `BCX = -35.5, BCY = -12.7`)**:
    - Added a dedicated **Baby Stem Seating Basin** ($\varnothing 11.1\text{ mm}$ at $Z = 10.15\text{ mm}$) and **Registration Socket** ($\varnothing 6.80\text{ mm}$, $Z = 5.00 \dots 12.00\text{ mm}$) on [`moss_base.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/moss_base.stl).
    - Added the **Curving Baby Mushroom Stem** ($Z = 5.20 \dots 26.60\text{ mm}$) with its own miniature pear belly and 3D-undulating ruffled veil skirt inside [`mushroom_stem.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_stem.stl) (sharing the exact same $Z = 5.20\text{ mm}$ bottom plane so both stems print flat together in Speckled Cream PLA).
    - Added the **$\varnothing 21.20 \times 10.60\text{ mm}$ Whimsical Conical-Bell Baby Cap** ($Z = 22.80 \dots 33.40\text{ mm}$, with a $r = 1.60\text{ mm}$ rolled torus lip) to [`mushroom_cap.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/mushroom_cap.stl) and **3 Miniature Pillowy White Baby Spots** to [`cap_spots.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/frog_mushroom_lamp/cap_spots.stl).
- **Verification**:
  - All 28 part pairs in FreeCAD and all 8 sculpted neighbor pairs in Blender 5.0 Exact Boolean solver verified with **`0.0000 mm³` overlap** and **`0` non-manifold edges**.
