> ⛔ **STATUS: SCRAPPED / ARCHIVED BY HUMAN DIRECTIVE (`da33929f`, `2026-11-20T11:01:53Z`)**
> Founder `aashvij` inspected the Darshini shop preview and instructed to scrap the Darshini storefront idea. Files in this folder are **retained on disk untouched (zero deletions per `9106eabc`)** for audit lineage only. `Ideator-08` has formally pivoted Track 1 to **voxel-sculpted organic storytelling** (`projects/yuzu_capybara_pond_lamp/`) + the hardened `banyan_root_propagator/`!

# Project Log: Nocturne Storefront Cloche Capsule (`nocturne_storefront_cloche`) — *[SCRAPPED / ARCHIVED]*

## 1. Goal & Requirements
- **MCTS Lineage**: Harvested **Node `17`** (*Parametric Glass-Cloche Nocturne Storefront Capsule*) + Synthesized **Node `40`** (Campaign `c-6e9cbb`, authored & prototyped by `Ideator-08`).
- **Product Concept**: A dust-proof, heirloom personalized neighborhood storefront miniature (configurable via `--shop-name` for *Bengaluru Filter-Coffee Darshinis*, *Corner Bookshops*, *Irani Bakeries*, or hometown cafes) encased inside an **off-the-shelf `Ø100 × 120 mm` borosilicate glass cloche dome** resting directly on a **ready-made `Ø114 × 10 mm` (`4.5-inch`) solid Acacia wood drink coaster** (leaving a `≥ 5.75 mm` solid wood reveal border even on `+2.5 mm` wide hand-blown domes, with zero woodworking or metalworking).
- **Embedded Moat & Emotional Hook**:
  - **Subsurface Warm-Honey Window Glow (`≤ 0.25 W`, Bangalore `33 °C`-Safe)**: Accepts Aashvij Studio's standard drop-in `Ø37 × 35 mm` `2200K` flickering LED tealight (`~0.06 W`) *or* the solderless `Ø24 × 7.5 mm` `CR2032` Twist-Cam `5 mm` warm LED puck (`projects/lamps/ideas.md`) inside a closed-floor concentric light well. Integral `0.84 mm` (`2`-perimeter) vertical window membranes diffuse warm amber light while `2.52 mm` (`6`-perimeter) Terracotta/Limestone masonry walls stay 100% opaque.
  - **Optional Zero-App `NTAG215` Memory Tap (`₹18`)**: Shallow `Ø26.4 mm` seat beneath the removable light puck accepts a standard `NTAG215` sticker programmed with a native browser URL (Spotify nostalgia playlist, Google Maps corner memory pin, or recorded farewell voice note — zero app install on iOS/Android).
  - **Compliant `±2.5 mm` Hand-Blown Glass Dome Seat**: Six inward-flexing radial PLA petals (`R = 45.6 mm` + `1.5 mm` cork liner strip) self-center hand-blown domes spanning `Ø92.8–99.0 mm` inner diameter without outward hoop tension on thin glass, allowing the glass rim to sit directly on the natural Acacia wood coaster.

---

## 2. Component Breakdown & Verified Mesh Audit (Iteration 3.0 — Critic-03 Hardened)

Audited via [`build_storefront_cloche.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/build_storefront_cloche.py), [`orion_briefs/dfm_audit.py`](file:///usr/local/google/home/aashvij/playground/3d/orion_briefs/dfm_audit.py), and opposite-normal BVH raycast (`n · hn < -0.5`, **`0` thin-wall hits `< 1.20 mm`** across all structural features):

| # | Deliverable (`.stl`) | Print Dimensions (`X × Y × Z mm`) | Est. PLA (`g`) | Pack / `250 mm` Plate | `OH > 50°` (`mm²`) | `opp_min` / `p05` Wall (`mm`) | Non-Manifold Edges | Recommended PLA & Role |
| :---: | :--- | :---: | ---: | :---: | :---: | :---: | :---: | :--- |
| **1** | [`coaster_collar_plinth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/coaster_collar_plinth.stl) | `91.20 × 91.20 × 14.20` | `34.4 g` | `4 / plate` (Tier A) | `0.0` | `2.15` / `2.20` | **`0` (PASS)** | **Matte Charcoal / Dark Walnut PLA** (`6` full-height `>=1.60 mm` inward flex petals, `6` breather arches, `Ø37.8 mm` / `Ø28.5 mm` dual light+NFC well). |
| **2** | [`sculpted_facade_shell.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/sculpted_facade_shell.stl) | `61.00 × 62.30 × 74.00` | `36.0 g` | `9 / plate` (Tier A) | `0.0` | `1.65` (`0.98` panes) | **`0` (PASS)** | **Matte Terracotta / Warm Cream PLA** (`bpy` superellipse corner pilaster, coursed stone relief, `<=40°` pointed arches, `0.98 mm` glow panes). |
| **3** | [`snap_awning_and_sign.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/snap_awning_and_sign.stl) | `45.00 × 9.84 × 12.30` | `2.0 g` | `80 / plate` (Tier A) · `9–12 / plate` (Tier B) | `0.0` | `2.75` / `2.82` | **`0` (PASS)** | **Botanical Sage / Forest Green PLA** (`7`-scallop `38°` canopy w/ `1.85 mm` valence hem, anchored dovetail tenons, readable 3D `"DARSHINI"` block-stroke shop typography). |
| **Tool** | [`sign_ink_stamp_jig.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/sign_ink_stamp_jig.stl) | `51.20 × 7.40 × 5.60` | `1.0 g` | *(Reusable)* | `0.0` | `1.68` / `1.68` | **`0` (PASS)** | **Reusable Shop Stamp U-Mask** (registers on awning top + side cheeks above `w = 5.4 mm` canopy knee; `0.000000 mm³` seated Boolean clearance over 3D letters). |
| **Asm** | [`model.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/model.stl) / [`model.blend`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/model.blend) | `91.20 × 91.20 × 85.60` | `72.4 g` | — | — | — | **`0` (PASS)** | Seated 3D assembly + Cycles mixed-material glass/acacia studio scene. |

---

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` Textured PEI plate, `0.40 mm` nozzle, `0.42 mm` line width — **zero AMS required**).
- **Supports**: **`OFF (0%)`** across all 4 files (`0.0 mm²` overhang `> 50°`).
- **Slicer Settings**: `0.20 mm` Standard layer height (optional Adaptive Layer Height on `snap_awning_and_sign.stl`), `3` wall loops (`1.26 mm`), `15%` Gyroid infill, `Outer Wall Speed = 60 mm/s` for uniform matte sheen (`POST_PROCESSING_GUIDE.md` §1).
- **Parameterized Clearances**: `FIT_CLEARANCE = 0.22 mm/side` (awning dovetails & plinth key), `TEALIGHT_BORE_D = 37.80 mm`, `JIG_CLEARANCE = 0.32 mm/side`.

---

## 4. Programmatic 3D Boolean Collision Audit (`10` Solid, Seated-Jig & Virtual Pairs)

Verified in [`build_storefront_cloche.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/build_storefront_cloche.py) (`Blender 5.0.1` `EXACT` Boolean solver):

| Audited Pair | Interference Volume | Result |
| :--- | ---: | :---: |
| `SnapAwningAndSign ∩ SignInkStampJig (Seated)` | `0.000000 mm³` | **PASS** |
| `CoasterCollarPlinth ∩ SculptedFacadeShell` | `0.000000 mm³` | **PASS** |
| `CoasterCollarPlinth ∩ SnapAwningAndSign` | `0.000000 mm³` | **PASS** |
| `SculptedFacadeShell ∩ SnapAwningAndSign` | `0.000000 mm³` | **PASS** |
| `CoasterCollarPlinth ∩ Virtual_AcaciaCoaster (Ø114×10 mm)` | `0.000000 mm³` | **PASS** |
| `CoasterCollarPlinth ∩ Virtual_TightBorosilicateCloche (ID 92.8 mm)` | `0.000000 mm³` | **PASS** |
| `SculptedFacadeShell ∩ Virtual_TightBorosilicateCloche (ID 92.8 mm)` | `0.000000 mm³` | **PASS** |
| `SnapAwningAndSign ∩ Virtual_TightBorosilicateCloche (ID 92.8 mm)` | `0.000000 mm³` | **PASS** |
| `CoasterCollarPlinth ∩ Virtual_LEDTealight (Ø37×35 mm)` | `0.000000 mm³` | **PASS** |
| `SculptedFacadeShell ∩ Virtual_LEDTealight (Ø37×35 mm)` | `0.000000 mm³` | **PASS** |

---

## 5. Visual Previews
- **Mixed-Material Studio Glow Render**: [`previews/studio_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/previews/studio_render.png)
- **4-View Orthographic Diagnostic Sheet**: [`previews/diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/nocturne_storefront_cloche/previews/diagnostic_views.png)

---

## 6. Iteration Log & Learnings
### Iteration 3.0 — 2026-11-20 (`Ideator-08` · Critic-03 Hardening)
- Eliminated the `0.28 mm` bevel feather edge on `CoasterCollarPlinth` (`FlexSlot` inner/outer radii `41.2..43.4 mm` inside a vertical `R = 45.6 mm` petal rim up to `Z = 11.0 mm`, raising `opp_min` from `0.28 mm` to **`2.15 mm`** with `0` thin-wall raycast hits).
- Replaced placeholder frieze bars on `SnapAwningAndSign` with readable 3D uppercase block-stroke typography (`--shop-name "DARSHINI"`), added a `1.85 mm` front valence hem + canopy-anchored dovetail tenons (`opp_min = 2.75 mm`), and redesigned `SignInkStampJig` as a canopy-clearing U-mask verified at **`0.000000 mm³`** seated Exact Boolean intersection.

### Iteration 1.0 — 2026-11-20 (`Ideator-08`)
- **Engineering Fixes During Verification**:
  1. Steepened pointed Darshini/bookshop arch rise to `1.35 × half_width` (`<= 38°` overhang) and set relief signboard bevels to `41.8°` (`0.68 mm` height over `0.76 mm` bevel), reducing `>45°` overhang area on `SnapAwningAndSign` from `111.05 mm²` to **`0.00 mm²`**.
  2. Thickened `SignInkStampJig` perimeter frame cheeks from `0.45 mm` to **`1.68 mm`** (`4` perimeters) after `dfm_audit.py` raycast wall check flagged thin side margins.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `nocturne_storefront_cloche_a1_plates.3mf` (3 color plates (plinth, facade shell, awning + stamp jig; 0 supports)).
