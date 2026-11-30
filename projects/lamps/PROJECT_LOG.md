# Project: Cozy Animal Micro-LED Nightlight Series (`lamps`)

## 1. Goal & Requirements
- **Purpose**: Design and print a cohesive, high-sellability series of **8 cute animal diorama nightlights** ("cozy animal near/under a miniature light"), building on the proven modular, zero-AMS workflow of `frog_mushroom_lamp` while replacing bulky $\varnothing 37 \times 35\text{ mm}$ candle tealights with **compact, solderless `5mm` dome LED + `CR2032` / `LR44` micro-light modules**.
- **Key Dimensions / Envelopes**:
  - **Target Diorama Footprint**: $\sim 90\text{–}115\text{ mm}$ wide $\times\ 75\text{–}115\text{ mm}$ tall (desk / shelf / bedside friendly, fits multiple parts per Bambu A1 plate).
  - **LED Hardware**: Standard `5mm` dome LEDs ($\varnothing 5.0\text{ mm}$ body, $\varnothing 5.8\text{ mm}$ rim flange, `8.6 mm` dome height; Yellow, Red, Green — colored & transparent domes).
  - **Battery Hardware**:
    - **Primary (`Module A`)**: `CR2032` lithium coin cell ($\varnothing 20.0 \times 3.2\text{ mm}$, `3.0V`) in a $\varnothing 24.0 \times 7.5\text{ mm}$ printed twist-cam puck.
    - **Secondary (`Module B`)**: `2x LR44` alkaline button cells ($\varnothing 11.6 \times 5.4\text{ mm}$ each $\to 10.8\text{ mm}$ stacked, `3.0V`) in a $\varnothing 14.0 \times 14.0\text{ mm}$ slim stalk sleeve.
- **Target Printer**: Bambu Lab A1 (`0.4 mm` nozzle, textured PEI plate, single-extruder / zero-AMS required).
- **Target Material**: Matte PLA (characters & scenery) + Translucent / Natural / Warm-White PLA (light diffusers, `0.84–1.68 mm` wall thickness).

## 2. Standardized Micro-Light Component Breakdown
- [ ] **Module A (`cr2032_twist_puck`)**: Reusable parametric FreeCAD sub-assembly ($\varnothing 24.0 \times 7.5\text{ mm}$ cavity + quarter-turn bayonet cam cap) that pinches trimmed `5mm` LED anode/cathode leads against a `CR2032` cell (`ON`/`OFF` via $30^\circ$ twist, zero solder, zero resistor). Supports single `5mm` LED or parallel `Red + Yellow` dual `5mm` LEDs.
- [ ] **Module B (`lr44_stalk_cartridge`)**: Reusable parametric slim tube ($\varnothing 14.0 \times 14.0\text{ mm}$) for `2x LR44` cells inside narrow cylindrical features (bamboo stalks, lampposts).
- [ ] **8 Approved Diorama Concepts**:
  1. `#1 window_pigeons`: Two plump pigeons on a window sill with sideways warm window light (`Yellow 5mm` + `CR2032`).
  2. `#2 streetlight_puppies`: Sleeping puppies under a park bench next to a vintage lamppost (`Yellow 5mm` + `CR2032`/`LR44`).
  3. `#3 bellflower_fawn`: Natural woodland curled fawn (non-anthropomorphized) under a giant overarching leaf with glowing drooping Lily-of-the-Valley bellflowers (`Yellow 5mm` + `CR2032`).
  4. `#4 ice_cave_polar_bears`: Polar bear & cub in a sculpted snow cave over a glowing ice floor (`Green`/`Yellow 5mm` + `CR2032`).
  5. `#5 bamboo_pandas`: Sleeping panda & cub leaning against bamboo with a glowing hollow bamboo node (`Green`/`Yellow 5mm` + `LR44`/`CR2032`).
  6. `#6 jellyfish_turtle`: Baby sea turtle on a coral seabed beneath a hovering glowing jellyfish (`Green`/`Yellow 5mm` + `CR2032` in bell).
  7. `#7 river_otters`: Two floating otters holding paws over a glowing rippled river basin (`Yellow`/`Green 5mm` + `CR2032`).
  8. `#8 campfire_campers`: Bundled-up chibi hooded campers around a glowing campfire (**Standard $\varnothing 37 \times 35\text{ mm}$ LED Tealight** hidden in stone campfire ring + hollow translucent flame diffuser over wick).

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` | `0.40 mm` | Standard Bambu A1 nozzle |
| `line_width` | `0.42 mm` | Default Bambu Studio wall width |
| `diffuser_wall` | `1.26 mm` | 3 solid perimeters ($3 \times 0.42\text{ mm}$) — sturdy & closed while diffusing `5mm` LED glow evenly |
| `structural_wall` | `1.68–3.20 mm` | 4–7 perimeters for opaque structural shells & closed spot/inlay backing floors (learned from `frog_mushroom_lamp` Iter 7!) |
| `fit_clearance` | `0.20 mm` | Standard snap/sliding clearance for color-separated inlays and bayonet twist caps |
| `contour_pocket_clearance` | `0.35–0.45 mm` | Snug custom-contoured drop-in silhouette pockets on organic bases (learned from `frog_mushroom_lamp` Iter 6!) |
| `led_5mm_bore_dia` | `5.25 mm` | Slip-fit bore for $\varnothing 5.0\text{ mm}$ LED body with $\varnothing 6.1\text{ mm}$ counterbore stop for the `5.8 mm` LED rim |
| `cr2032_pocket_dia` | `20.40 mm` | Easy drop-in clearance for $\varnothing 20.0 \times 3.2\text{ mm}$ `CR2032` coin cell |
| `lr44_bore_dia` | `11.95 mm` | Smooth slip tube for `2x` $\varnothing 11.6 \times 5.4\text{ mm}$ `LR44` button cells |

## 4. Current Status
- **Current Phase**: Phase 1 — Concept Evaluation, Hardware Architecture & 8-Design Visual Catalog (`previews/01..08_*.jpg`).
- **Active Files**:
  - Concept & Hardware Spec: [`ideas.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/ideas.md)
  - Project Log: [`PROJECT_LOG.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/lamps/PROJECT_LOG.md)
  - Concept Previews: `previews/` (8 matte-PLA nightlight renders)

## 5. Iteration Log & Learnings

### Iteration 1.0 - 2026-11-04
- **Changes Made**:
  - Evaluated all 8 cozy-animal lamp ideas (dropped a 9th gorilla idea per user direction) and locked creative directions on the 3 open concepts: **drooping Lily-of-the-Valley bellflowers** (#3 Fawn), **hovering translucent Jellyfish** (#6 Sea Turtle), and **bundled-up chibi hooded campers** (#8 Campfire).
  - Defined 2 solderless 3D-printed micro-light modules (`Module A: CR2032 Twist-Cam Puck` and `Module B: 2x LR44 Slim Stalk Cartridge`) around the user's inventory of `5mm` dome LEDs (Yellow, Red, Green).
  - Carried forward key physical print learnings from `frog_mushroom_lamp` Iterations 5–7:
    1. Ground all organic cobblestone/moss bases cleanly onto $Z = 0$ with outward-drafted vertical skirts (`0.00 mm²` overhang $\implies$ zero slicer supports).
    2. Carve silhouette-contoured drop-in pockets (`0.35–0.45 mm` radial clearance) instead of oversized circular moats.
    3. Offset inner dome cavities along the exact outer surface normal so recessed multi-color pockets always maintain $\ge 1.68\text{ mm}$ (`4`-perimeter) closed backing floors.
    4. Use high-density Blender voxel-remeshed + polished organic meshes (`0.08–0.16 mm` adaptive layer heights) on shallow curved canopies/leaves to eliminate facet banding.
- **Next Steps**:
  - Review the 8 generated matte-PLA nightlight concept renders with the user, select the first lamp to prototype (plus prototype/test-print the universal `CR2032` twist-cam puck if desired), and lay out the full FreeCAD + Blender build plan before writing CAD code.
