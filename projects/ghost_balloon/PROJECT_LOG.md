# Project: The Ghost Balloon Redesign

## 1. Goal & Requirements
- **Purpose**: Redesign the structural rope, base, and ghost hand grip for "The Ghost Balloon" desktop tealight sculpture (originally sourced from `~/Downloads/TheGhostBalloon.3mf`). The sculpture depicts a floating ghost holding a balloon where an LED tealight pushes into the bottom of the ghost's hollow skirt.
- **Problems Solved in Iteration 3.0**:
  1. **Eliminated Cheap Wavy Bend & Middle Crimp**: Replaced the wavy sine-curve smooth riser (`wx = 2.5 * sin(...)`) and `Z = 80 mm` pinched hourglass crimp with a **100% dead-straight vertical shaft** (`X = 0, Y = 0` from `Z = 30.0` to `127.5 mm`). Visually, a floating balloon pulls its string taut and straight; functionally, when laid flat on the print bed, the entire `97.5 mm` visible shaft now rests straight on the build plate with **zero supports touching the visible shaft** (only tiny hidden supports under the two concealed end pins).
  2. **Explored Both Aesthetic Directions (Option 1A & Option 1B)**:
     - **Option 1A (Smooth Taut String)**: Dead-straight `Ø 4.00 mm` smooth shaft (`rope_riser`) that plugs directly into the already-printed smooth `rope_base` (`Z = 30.0 mm` flush hidden joint), plus updated 1-piece `rope_monolithic`.
     - **Option 1B (3-Strand Helical Twisted Rope)**: True 3-strand laid rope geometry (`Ø 4.00 mm` outer crest diameter, `Ø 3.29 mm` valley root diameter, `18.0 mm` helical pitch / `6.0 mm` strand repeat) swept along Bishop parallel-transport frames across both `rope_base_twisted` and dead-straight `rope_riser_twisted`, with exact helical phase continuity across the concealed `Z = 30.0 mm` seam.
  3. **Universal Snap-Anywhere Enlarged Ghost Hand (`ghost_enlarged_hand.stl`)**:
     - Rebuilt cleanly from the pristine original `ghost.stl` (eliminating the accidental rectangular chest cutout present in Iteration 2.0's `ghost_relaxed_hand.stl`).
     - Smoothly sculpted/inflated the raised right hand paw (~`12.6 mm` wide, `~9.5 mm` vertical sleeve) and retracted only the tiny internal arm-tip pocket (`Y < -19.2 mm`) so the C-clip jaws are solid, resilient PLA while preserving the `~1.02 mm` hollow cloak shell and `Ø 38.0 mm` bottom LED tealight push-fit opening.
     - Precision vertical C-clip (`Ø 4.08 mm` CAD bore -> `~Ø 4.00 mm` printed snug bore, `3.60 mm` snap-in throat with flared entry & top/bottom chamfers) clips effortlessly onto **any height** (`Z = 50–108 mm`) of either Option 1A or Option 1B and self-locks via off-axis cantilever cam friction.
- **Target Printer**: Bambu Lab A1 ($256 \times 256 \times 256\text{ mm}$ build envelope, textured PEI plate, 0.4 mm nozzle, 0.42 mm line width).
- **Target Material**: PLA / Matte PLA (White for Ghost, Red for Balloon, Hemp/Tan/Gold for Rope & Base).

---

## 2. Component Breakdown
- [x] **Option 1A — Smooth Taut Straight Riser**:
  - **`rope_base`** (`rope_base.FCStd`, `rope_base.stl`): Preserved 100% untouched ($64.21 \times 64.96 \times 30.00\text{ mm}$, hidden $\varnothing 2.40 \times 12.00\text{ mm}$ socket at $Z = 30.0\text{ mm}$).
  - **`rope_riser`** (`rope_riser.FCStd`, `rope_riser.stl`): $4.00 \times 4.00 \times 115.80\text{ mm}$ ($Z = 18.2$ to $134.0\text{ mm}$). Dead-straight $\varnothing 4.00\text{ mm}$ smooth shaft, zero crimp, concealed $\varnothing 1.80 \times 11.80\text{ mm}$ bottom tenon pin and $\varnothing 2.80 \times 6.50\text{ mm}$ top balloon pin.
  - **`rope_monolithic`** (`rope_monolithic.FCStd`, `rope_monolithic.stl`): $64.21 \times 64.96 \times 134.00\text{ mm}$ continuous 1-piece smooth fallen loops + dead-straight riser.
- [x] **Option 1B — 3-Strand Helical Twisted Rope (Selected for Print — 2-Piece + 1-Piece Monolithic)**:
  - **`rope_base_twisted`** (`rope_base_twisted.FCStd`, `rope_base_twisted.stl`): $64.2 \times 65.0 \times 30.00\text{ mm}$. 2.5 loose fallen loops in 3-strand helical rope ($\varnothing 4.00\text{ mm}$ crest, $18.0\text{ mm}$ pitch), flat $Z = 0$ bed contact cut (prints with **zero supports**), concealed $\varnothing 2.20 \times 12.00\text{ mm}$ internal socket at $Z = 30.0\text{ mm}$.
  - **`rope_riser_twisted`** (`rope_riser_twisted.FCStd`, `rope_riser_twisted.stl`): $16.00 \times 120.80 \times 3.40\text{ mm}$ with breakaway hold-down tabs ($4.00 \times 115.80 \times 3.40\text{ mm}$ after snipping). Pre-oriented horizontally flat on $Z = 0$ with a $+Y$ back-side flat strip + $40^\circ$ relief (**zero middle ridge supports**), plus integrated zero-gap 1-layer mouse-ear discs ($\varnothing 16\text{ mm}$ & $\varnothing 12\text{ mm}$) and a $0.45\text{ mm}$ single-wall tenon keel eliminating upward pin curl/lifting.
  - **`rope_monolithic_twisted`** (`rope_monolithic_twisted.FCStd`, `rope_monolithic_twisted.stl`): $64.17 \times 64.87 \times 134.00\text{ mm}$. Singular 1-piece continuous 3-strand helical fallen floor loops + full $360^\circ$ dead-straight vertical twisted riser (prints upright in one piece with **zero supports**).
- [x] **Shared Sculptural Components**:
  - **`ghost_enlarged_hand`** (`ghost_enlarged_hand.stl`): $46.76 \times 56.14 \times 65.04\text{ mm}$. Clean hollow tealight ghost with sleeker $+15\%$ sculpted solid-paw active pinch-clamp ($3.60 \times 3.80\text{ mm}$ elliptical bore, $3.35\text{ mm}$ snap throat with $20^\circ$ front V-mouth, and two $0.08\text{ mm/side}$ horizontal micro-grip cushions spaced $6.0\text{ mm}$ apart $\rightarrow 3.44\text{ mm}$) locking firmly onto the already-printed twisted rope at any height.
  - **`balloon`** (`balloon.stl`): $40.01 \times 40.01 \times 53.16\text{ mm}$ with $6.70\text{ mm}$ bottom nozzle socket.

---

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `NOZZLE_DIA` / `LINE_WIDTH` | `0.40 mm` / `0.42 mm` | Standard Bambu Lab A1 profile |
| `ROPE_OUTER_DIA` | `4.00 mm` | Shared outer envelope across both 1A (smooth) and 1B (twisted crests) |
| `TWIST_LOBE_OFFSET` / `RADIUS` | `0.55 mm` / `1.45 mm` | $\varnothing 4.00\text{ mm}$ outer crest, $\varnothing 3.29\text{ mm}$ valley ($0.36\text{ mm}$ crisp rope grooves) |
| `TWIST_PITCH` | `18.00 mm` | $6.00\text{ mm}$ axial strand repeat ($\sim 35^\circ$ classic laid-rope helix angle) |
| `SPLIT_Z` / `RISER_TOP_Z` | `30.00 mm` / `127.50 mm` | Flush hidden base joint at $30\text{ mm}$; $97.5\text{ mm}$ straight taut riser |
| `TENON_DIA` / `TENON_LEN` | `1.80 mm` / `11.80 mm` | Fits both $\varnothing 2.40\text{ mm}$ smooth base ($0.30\text{ mm/side}$) and $\varnothing 2.20\text{ mm}$ twisted base ($0.20\text{ mm/side}$) |
| `BALLOON_PIN_DIA` / `LEN` | `2.80 mm` / `6.50 mm` | Smooth sliding fit inside $\varnothing 3.38\text{ mm} \times 6.70\text{ mm}$ balloon socket |
| `HAND_BORE_WIDTH_X` / `DEPTH_Y` | `3.60 mm` / `3.80 mm` | Active horizontal pinch bore ($< 3.80\text{–}3.85\text{ mm}$ 3-strand rope span $\rightarrow$ continuous clamping grip!) |
| `HAND_THROAT_GAP` | `3.35 mm` | Front snap-retention lip ($0.25\text{ mm}$ narrower than bore with $20^\circ$ V-lead-in so rope clicks in & stays captured) |
| `HAND_CUSHION_AMP` / `PITCH` | `0.08 mm` / `6.00 mm` | Two smooth horizontal micro-grip cushions ($3.44\text{ mm}$ width) matched to the $6.00\text{ mm}$ 3-strand repeat |
| `RISER_BACK_FLAT_Y` | `1.40 mm` | $+Y$ back-face flat cut ($0.60\text{ mm}$ trim $\rightarrow 3.40\text{ mm}$ deep $\times 4.00\text{ mm}$ wide, unbroken $146.5\text{ mm}^2$ Layer-1 ribbon) |
| `RISER_BACK_SHOULDER_X` / `RELIEF_DEG` | `0.75 mm` / `40.0°` | Self-supporting side-back relief strictly behind equator ($Y > +0.35\text{ mm}$); eliminates 100% of $< 30^\circ$ shaft overhangs |
| `HOLD_DOWN_KEEL_W` / `PAD_H` | `0.45 mm` / `0.24 mm` | Single-wall breakaway pin keel + 1-layer ($0.20\text{ mm}$ slice) zero-gap mouse-ear discs ($\varnothing 16\text{ mm}$ & $\varnothing 12\text{ mm}$) |

---

## 4. Current Status
- **Current Phase**: Verified & Ready to Print (Iteration 3.3 — Active Pinch-Clamp `ghost_enlarged_hand.stl` Calibrated to Physical Twisted Rope Print)
- **Active Deliverables** (`.FCStd` + `.stl` + diagnostic previews; `.step` omitted per workspace rules):
  - Scripts: `build_models.py`, `verify_and_simulate.py`, `render_previews.py`
  - Option 1A: `rope_base.FCStd`/`.stl` (untouched), `rope_riser.FCStd`/`.stl`, `rope_monolithic.FCStd`/`.stl`
  - Option 1B: `rope_base_twisted.FCStd`/`.stl`, `rope_riser_twisted.FCStd`/`.stl`, `rope_monolithic_twisted.FCStd`/`.stl`
  - Shared: `ghost_enlarged_hand.stl`, `balloon.stl`
  - Previews in `previews/`:
    - `ghost_balloon_assembly.png` (Side-by-side Option 1A vs Option 1B render)
    - `ghost_balloon_assembly_1a_smooth.png`, `ghost_balloon_assembly_1b_twisted.png`
    - `rope_riser_diagnostic.png`, `rope_monolithic_diagnostic.png`, `rope_base_diagnostic.png`
    - `rope_base_twisted_diagnostic.png`, `rope_riser_twisted_diagnostic.png`, `rope_monolithic_twisted_diagnostic.png`
    - `ghost_enlarged_hand_diagnostic.png`, `balloon_diagnostic.png`

---

## 5. Iteration Log & Learnings

### Iteration 3.3 - 2026-11-04 (Active Pinch-Clamp Bore & Pitch-Matched Micro-Grip Cushions on `ghost_enlarged_hand.stl`)
- **Physical Fit-Test Feedback & Root Cause**:
  - Twisted rope printed great! When testing `ghost_enlarged_hand.stl`, the initial entry (`3.60 mm` front chute) had good resistance, **but** once pushed inside, the hole opened up with almost zero vertical resistance to hold the ghost in place.
  - **Root Cause**: Because a 3-strand rope has `3` odd lobes at `120°`, whenever a `2.00 mm` crest is on one side, a `1.644 mm` valley is directly opposite — so the rope's actual cross-sectional span across two opposite jaws at any slice is **`3.80–3.85 mm`** (not `4.00 mm`). Pushing through the `3.60 mm` chute gave `~0.22 mm` elastic interference (felt good!), whereas the `Ø 4.08 mm` inner cylinder was `+0.25 mm` wider than the rope span, letting both jaws relax completely to `0 N` preload.
- **Engineering Fixes (Only `ghost_enlarged_hand.stl` Reprinted; Printed Rope Kept 100% As-Is)**:
  1. **Active Elliptical Pinch Bore (`3.60 mm × 3.80 mm`) + `3.35 mm` Snap Lip**: Replaced the `Ø 4.08 mm` loose cylinder with a 1-piece procedural `bmesh` cutter featuring a `20°` self-centering front V-mouth, a `3.35 mm` retention lip, and a **`3.60 mm` wide inner grip zone** — keeping the exact `3.60 mm` calibrated resistance active continuously inside the hand while capturing the rope behind the `3.35 mm` lip.
  2. **Pitch-Matched Micro-Grip Cushions (`6.00 mm` Spacing)**: Added two smooth sinusoidal `0.08 mm/side` horizontal grip cushions (`3.44 mm` width at `Z_local = +0.10 mm` and `+6.10 mm`, matching the `18.0 / 3 = 6.00 mm` axial strand repeat) that gently engage the helical rope valleys to prevent any downward creep under tealight weight while sliding smoothly by hand.
  3. **Sleeker Paw Proportions (`+15%` vs `+30%`)**: Reduced outer paw width from `12.8 mm` to `~11.4 mm` for cuter visual proportions and smoother elastic jaw flex over the `3.35 mm` snap lip.
- **Verification**:
  - `verify_and_simulate.py` confirmed `0.00000 mm³` cloak/body/tealight/balloon collision AND positive active jaw pinch preload (`~2–5 mm³`) across all heights `Z = 50..108 mm`, plus `0` non-manifold edges (`100%` watertight).

### Iteration 3.2 - 2026-11-02 (Breakaway Hold-Down Anchors for Thinner Tenon Lift + 1-Piece `rope_monolithic_twisted`)
- **Physical Print Feedback & Root Cause**:
  - During horizontal printing of Iteration 3.1 `rope_riser_twisted.stl`, the thinner end (`Ø 1.80 mm` bottom tenon) kept lifting off the PEI plate even with a slicer brim enabled.
  - **Root Cause**: Because `r_tenon = 0.90 mm < RISER_BACK_FLAT_Y = 1.40 mm`, the `11.8 mm` thinner tenon floated `0.50 mm` (`2.5` layers) in mid-air (`Z = 0.50 mm`). Slicer brims only print at `Z = 0.00 mm` (stopping at the shoulder and never attaching to the tenon), while Bambu Studio's `0.20 mm` support air-gap allowed the cooling `11.8 mm` mid-air strands to curl upward like a ski tip and pry the narrow `1.50 mm` shaft end out of Bambu's `0.10 mm`-gapped brim.
- **Engineering Fixes & New Monolithic Twisted Deliverable**:
  1. **Integrated Zero-Gap Mouse-Ear Discs + Snappable Single-Wall Pin Keels (`rope_riser_twisted.stl`)**:
     - Added a `0.45 mm` (1 perimeter wall) snappable keel bridging the `0.50 mm` air gap directly under the `11.8 mm` tenon down to `Z = 0.00 mm` with `0.00 mm` Z-gap, plus a matching `0.45 mm` web under the top balloon pin.
     - Fused zero-gap `0.24 mm` (1-layer) mouse-ear discs at both ends (`Ø 16.0 mm` at the thinner tenon end, `Ø 12.0 mm` at the thicker balloon-pin end), tripling Layer-1 bed adhesion to `> 430 mm²` right where peel torque concentrates (**Slicer Brim OFF, Supports OFF**!). Both tabs snip flush in seconds and hide inside the `Ø 2.20 mm` / `Ø 3.38 mm` sockets.
  2. **1-Piece Monolithic Twisted Rope (`rope_monolithic_twisted.FCStd` / `rope_monolithic_twisted.stl`)**:
     - Built a singular continuous 3-strand helical loft combining the `64.2 × 64.9 mm` flat-bottomed fallen floor loops seamlessly into a full `360°` dead-straight `Ø 4.00 mm` vertical twisted riser (`Z = 0 → 134.0 mm`).
     - Prints upright in one piece with **zero supports** (`0` facets `< 30°` above `Z = 1.6 mm`) and works interchangeably with `ghost_enlarged_hand.stl` and `balloon.stl`.

### Iteration 3.1 - 2026-11-02 (Self-Supporting Horizontal Back-Flat & Overhang Relief on `rope_riser_twisted`)
- **User Feedback & Slicer Observation**:
  - User selected **Option 1B (`rope_base_twisted` + `rope_riser_twisted`)** and laid `rope_riser_twisted.stl` horizontally in Bambu Studio.
  - Because the `360°` helical twisted rope only touched `Z = 0` at 16 discrete crest points (`6.0 mm` apart) while every helical valley hovered `0.36 mm` in mid-air with `< 30°` overhangs, Bambu Studio generated supports under **every single rope ridge** along the middle shaft (whereas user only wanted supports under the two concealed end pins).
- **Engineering Fix**:
  - Added a parametric **self-supporting `+Y` back-side bed-contact strip + corner relief** (`RISER_BACK_FLAT_Y = 1.40 mm`, `RISER_BACK_SHOULDER_X = 0.75 mm`, `RISER_BACK_RELIEF_DEG = 40.0°`) along the `97.5 mm` twisted shaft (`Z = 30.0 → 127.5 mm`):
    - **Unbroken Layer-1 Bed Ribbon**: Replaces 16 pinpoint dots with a continuous `1.50 × 97.5 mm` (`146.5 mm²`) flat strip flush on `Z = 0` (rock-solid PEI adhesion, no brim required).
    - **Zero Middle Ridge Supports**: Raises the steepest 3D facet overhang angle along the entire `97.5 mm` helical shaft to **`40.0°` above horizontal** (`0` facets `< 30°` Bambu Studio support threshold), so Auto Supports (`On build plate only`) generate **only under the two hidden end pins**.
    - **Invisible & Full Grip Preserved**: Preserves `100%` of the `-Y` front and `±X` (`4.00 mm` wide) 3-strand rope lay (`Y > +0.35 mm` everywhere on the relief). Phase-locked to `+Y` so aligning the 3 helical strands across `Z = 30.0 mm` automatically points the flat strip straight backward into the ghost's C-clip palm, while the C-clip jaws clamp across the untouched `4.00 mm` `±X` width.
  - Pre-oriented `rope_riser_twisted.stl` horizontally flat on `Z = 0` (`4.00 × 115.80 × 3.40 mm`, centered at `(0, 0)`) so it imports directly into Bambu Studio ready to slice without rotating, while keeping `rope_riser_twisted.FCStd` in vertical assembly coordinates.
- **Verification**:
  - OpenCASCADE `common()` joint checks (`0.000000 mm³`), horizontal overhang & Layer-1 ribbon audit (`0` facets `< 30°`, `146.5 mm²` bed ribbon), Blender `EXACT` multi-height assembly range checks (`Z = 50..108 mm`, `0.00000 mm³` collision), and `mesh_audit.py` (`0` non-manifold edges across all 7 STLs) all passed `100%`.

### Iteration 3.0 - 2026-11-01 (Straight Taut Riser, 1A Smooth vs 1B 3-Strand Twisted Rope, & Enlarged Snap-Anywhere Ghost Hand)
- **User Feedback &Learnings**:
  - Physical print of Iteration 2.3 `rope_base` + `rope_riser` showed the wavy smooth cylinder didn't look like a rope at all and looked warped/cheap rather than taut, while the middle crimp at $Z=80\text{ mm}$ forced ugly mid-shaft supports.
  - Supports at the very ends of `rope_riser` are completely acceptable because both pins hide inside sockets; eliminating the middle crimp and straightening the shaft removes all supports from the visible shaft.
  - Requested exploring both **Option 1A (Smooth Taut Straight Riser)** using the existing base and **Option 1B (3-Strand Twisted Rope Base + Straight Riser)**, paired with an **enlarged ghost hand** that clips anywhere along the riser.
- **Key Engineering Fixes & Additions**:
  - **Dead-Straight Risers (1A & 1B)**: Removed sine wave and `make_waist_cutter()`. Both risers are strictly vertical along $(0,0,Z)$ from $Z=30.0$ to $127.5\text{ mm}$ with $\varnothing 4.00\text{ mm}$ outer diameter.
  - **3-Strand Helical Rope (`rope_base_twisted` & `rope_riser_twisted`)**: Modeled via 3-arc Bishop parallel-transport lofts ($18\text{ mm}$ pitch) for a crisp, authentic 3-strand rope lay with phase-continuous alignment at $Z=30.0\text{ mm}$ and flat $Z=0$ bed adhesion.
  - **Enlarged Ghost Hand & Chest Defect Fix (`ghost_enlarged_hand.stl`)**: Discovered Iteration 2.0's `ghost_relaxed_hand.stl` had an accidental boolean box gouge through the front cloak and a $1.02\text{ mm}$ hollow wall behind the bore. Rebuilt from pristine `ghost.stl`: retracted only the inner arm-tip pocket to make the enlarged paw ($12.6\text{ mm}$ wide) solid PLA, preserving the hollow tealight body and $\varnothing 38\text{ mm}$ bottom tealight push-fit.
- **Simulation & Audit Verification**:
  - OpenCASCADE `common()` collision checks confirmed `0.000000 mm³` interference for `(rope_base ∩ rope_riser)`, `(rope_base_twisted ∩ rope_riser_twisted)`, and cross-combinations.
  - Blender `EXACT` multi-height simulation across $Z_{\text{hand}} \in \{50, 65, 80, 95, 108\}\text{ mm}$ (including $\varnothing 36\times 18.5\text{ mm}$ LED tealight proxy and seated balloon) confirmed `0.00000 mm³` collision at all heights.
  - All 7 STLs passed `mesh_audit.py` (`0` non-manifold edges, 100% watertight).
- **Slicer Recommendations (Bambu Lab A1)**:
  - `rope_riser` / `rope_riser_twisted`: Lay **horizontally** on textured PEI bed with normal/tree supports enabled **only for the two end pins** — the entire $97.5\text{ mm}$ main shaft touches the bed cleanly with zero mid-shaft supports and full longitudinal filament strength.
  - `rope_base_twisted`: Print **flat on $Z = 0$** with **zero supports**.
  - `ghost_enlarged_hand`: Print upright with standard settings from original 3MF (Arachne wall generator, tree supports under raised arm/skirt rim as needed).

### Iteration 2.3 - 2026-10-14 (Balloon Hole 6.7mm & Removed Artificial Rope Knot)
- Sealed upper balloon void to $6.70\text{ mm}$ socket depth; removed artificial top rope knot collar (`collar_top`).

### Iteration 2.2 - 2026-10-14 (Naturally Fallen Floor Loops & Concealed Joint)
- Replaced rigid 8-turn concentric coil with 2.5 loose fallen floor loops ($64.2 \times 65.0\text{ mm}$) and concealed internal dowel joint at $Z = 30.0\text{ mm}$.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `ghost_balloon_a1_plates.3mf` (4 plates (White ghost, Red balloon, 2-piece twisted rope, optional smooth/monolithic ropes)).
