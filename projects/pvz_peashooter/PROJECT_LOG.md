# Project: Classic Plants vs. Zombies 1 Tabletop Peashooter (`pvz_peashooter`)

## 1. Goal & Requirements
- **Purpose**: An authentic, desk-friendly **80.00 mm (`~3.15"`, Amiibo-scale) Classic Plants vs. Zombies 1 Peashooter** sculpted directly from [original.webp](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/original.webp), standing **solidly on `Z = 0.00 mm` via a 5-point grounded stance** (wide central 4-clover stem/root base pad + all 4 curled comma-hook leaf knuckles) and unified as a **single 1-piece structure (`.stl` / `.FCStd`)** for effortless printing and crisp hand-painting.
- **Key Dimensions / Envelopes (Iteration 4.2 — Canonical Grounded Variant A)**:
  - **Bounding Box (`X × Y × Z`)**: **`52.53 × 75.25 × 80.00 mm`**
  - **Solid Volume & Mass**: **`38,873.2 mm³`** (`38.87 cm³`), `CoM = (0.00, 2.23, 52.60) mm`
  - **5-Point `Z = 0.00 mm` Bed Contact**: **`127.9 mm²` total flat `Z = 0` area** — **`73.4 mm²` central 4-clover stem/root pad** directly under the vertical load path + **`54.5 mm²` across all 4 outer comma-hook knuckles** (`FR: 12.99`, `FL: 13.32`, `BR: 14.27`, `BL: 13.94 mm²`), delivering **`16.68 mm` min Z=0 hull margin (`17.6°` static anti-tip stability)**.
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, Textured PEI plate).
- **Target Material**: Matte White, Matte Grey, or Light Green PLA (primed and hand-painted with acrylics / paint markers).

---

## 2. Authentic `original.webp` Anatomy & Component Breakdown
All anatomical zones are fused via Blender 5.0 `EXACT` 3D Booleans into **one single-shell watertight solid** (`1` connected shell, `0` internal cavities, `0` non-manifold edges):
- [x] **1. Grounded Steep-Launch 4-Leaf Base Bush (`Z = 0.00–18.0 mm`)**:
  - **Direct Central Base Grounding + Outward-Flaring 4-Clover Root Belly**: Extends the central stem core (`P0.z = -0.35 mm` trimmed at `Z = 0.000 mm`) and sculpts a `48°` outward-flaring 4-clover ventral root transition (`73.4 mm²` flat `Z = 0` contact pad) directly into the 4 plump inner leaf bellies—transferring vertical head/stem weight straight into the table and build plate with zero exposed cone or cylindrical step.
  - **Steep Support-Saving Leaf Launch (`63°–64°` Front / `75°–76°` Rear)**: Launching steeply from grounded roots (`z0 = 0.75–1.05 mm`) makes **`64.2%` of the bush underside completely self-supporting (`> 30°` above horizontal)** right off the PEI plate, leaving only narrow vaulted outer arch crests before all 4 rounded comma-hook knuckles (`> 208°` Euler spiral, `MinRc >= 3.8 mm`) seat cleanly back onto `Z = 0.000 mm`.
  - **Two-Tier Bush Silhouette, Tight Central Cleft & Sawtooth V-Nicks**: Rear pair rises steeply (`Z_crest ≈ 17.2 mm`) behind a plush foreground pair (`Z_crest ≈ 14.2 mm`) meeting in a deep central heart-cleft, accented by sharp PopCap sawtooth V-nicks and one curved central midrib crease per leaf (`0` busy lateral veins).
- [x] **2. Flush Saucer Neck Collar Ring + Upward-Flaring Vine Stalk + Comma Crown Leaf**:
  - Wide, shallow PopCap saucer/cup neck collar (`Ø12.7 mm`) pressed flush into the bottom of the cranium (`0` pinched gap), fed by an upward-flaring S-curve vine stem (`Ø4.96 -> Ø7.50 mm`).
  - Direct-attached smooth comma-hook back crown leaf (`-198°` curl) jutting from the upper-rear cranium (`Z ≈ 69.8 mm`) while preserving the round cranium dome as the true `80.00 mm` apex.
- [x] **3. Cranium, Elongated Megaphone Cannon Snout & Bordered PopCap Eyes**:
  - `1.57:1` head+snout ratio (`+4.5°` lawn aim), `Ø15.96 mm` barrel waist, `Ø26.34 mm` rolled torus lip, `0.82 mm` inner paint-stop step, `20.5 mm`-deep support-free vaulted throat, bordered oval eyes (`0.62 mm` capillary moats), and `+0.42 mm` proud specular catchlight bosses.

---

## 3. Parametric Design Variables, Slicer Profile & Verified Audit

| Metric / Parameter | Grounded Variant A (`model.stl` / `model.FCStd`) |
| :--- | :--- |
| **Bounding Box (`X × Y × Z`)** | `52.53 × 75.25 × 80.00 mm` |
| **Vertices / Triangles** | `536,450` / `1,072,904` |
| **Non-Manifold Edges** | **`0`** (`PASS` — `bmesh` + FreeCAD `Mesh.isSolid()` + `mesh_audit.py`) |
| **Solid Volume** | `38,873.2 mm³` (`38.87 cm³`) |
| **3D Center of Mass** | `(0.00, 2.23, 52.60) mm` |
| **Z=0 Flat Bed Contact** | **`127.9 mm²`** (`73.4 mm²` central stem/clover pad + `54.5 mm²` across 4 outer leaf hooks) |
| **Z=0 Hull Margin / Tilt Angle** | `16.68 mm` (**`17.6°` static anti-tip stability**) |
| **Bush Underside Self-Supporting** | **`64.2%`** (`> 30°` above build plate — zero supports needed under central stem & inner bush!) |
| **Recommended Layer Height** | **`0.12 mm` Fine** *(or `0.08 mm` High Quality + Variable Layer Height on cranium dome)* |
| **Wall Generator & Loops** | **`Arachne`**, **`6` loops** (`2.52 mm` shell = **100% solid concentric stem** + crisp sawtooth V-nicks) |
| **Supports** | **`Tree (Auto)`**, `On build plate only`, `Top Z = 0.20 mm` (central bush & inner arches self-support off the `73.4 mm²` central pad; tree branches only touch outer hook crests, snout lip & crown leaf tip!) |

---

## 4. Current Status
- **Current Phase**: Ready to Slice & Print on Bambu Lab A1 (Iteration 4.2 Verified)
- **Active Deliverables**:
  - Master Script: [`build_peashooter.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/build_peashooter.py)
  - Native CAD & Print Mesh: [`model.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/model.FCStd), [`model.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/model.stl)
  - Previews:
    - [`previews/studio_painted_guide.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/previews/studio_painted_guide.png) (3/4 `original.webp` Hero + Side Profile)
    - [`previews/studio_raw_print.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/previews/studio_raw_print.png) (Raw Primer STL: 3/4 Hero + Side Profile)
    - [`previews/base_contact_view.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/previews/base_contact_view.png) (Eye-Level Table Grounding + Gold `Z = 0.00 mm` 5-Point Contact Map)
    - [`previews/diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/previews/diagnostic_views.png) (Standard 4-View Orthographic & Isometric Sheet)

---

## 5. Iteration Log & Learnings

### Iteration 4.2 - 2026-11-03 (Grounded Central Base + Steep Support-Saving Leaf Launch, Variant A Locked In)
- **User Feedback Addressed**:
  1. Locked in **Variant A** (full [original.webp](file:///usr/local/google/home/aashvij/playground/3d/projects/pvz_peashooter/original.webp) match) and cleaned up temporary A/B split files.
  2. Eliminated the `3.6 mm` floating gap under the center of the plant so the Peashooter is no longer suspended solely by the 4 outer leaf tips: grounded the central stem + 4-clover root belly directly onto `Z = 0.000 mm` (`73.4 mm²` flat central pad) while increasing leaf launch angles (`44°–45° -> 63°–64°` front, `58.5°–60° -> 75°–76°` rear) and seating all 4 outer comma-hook knuckles on `Z = 0.000 mm` (`54.5 mm²` total outer pads).
- **Technical Learnings**:
  - A vertical cylindrical central pad looks like an artificial plug from eye-level/side views; sculpting a `48°` outward-flaring (`dr/dz > 0`) ventral belly blend inside `build_popcap_comma_leaf` (`u < 0.38`) + compact outward-flaring clover core keeps the central `73.4 mm²` floor contact 100% invisible from top/3/4/side views while making `64.2%` of the bush underside self-supporting off the build plate without supports.

### Iteration 4.0 - 2026-11-03
- Sculpted `original.webp` convex comma-hook base leaves (`>208°` Euler spiral, sawtooth V-nicks, tight central cleft) and built Variant A vs. Variant B comparison.

### Iteration 3.0 - 2026-11-03
- Removed pot/soil for direct-on-table `80.00 mm` stance with upward-scooping base leaves.

### Iteration 2.1 - 2026-11-02
- Extended megaphone cannon barrel (`1.57:1` ratio), slimmed S-curve stem, and added petite 4-petal neck ruff.

### Iteration 1.2 - 2026-11-02
- Initial `80.00 mm` 1-piece potted Peashooter with capillary paint-stop moats and raised eye catchlight pads.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `pvz_peashooter_a1_plates.3mf` (1 plate (0.12 mm Fine, Tree Slim build-plate-only Top Z=0.20 mm)).
