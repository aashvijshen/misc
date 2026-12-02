# Project: Snapscape — Box 01: Sunlit Courtyard (v2 Petite Edition)

## 1. Goal & Requirements
- **Purpose**: Flagship ultra-petite 4-piece Bright Lifestyle starter gift box for **Snapscape** — engineered at cohesive jewel-box miniature proportions (`~3.8–6.2 cm`) for steel refrigerators *or* non-magnetic glass fridges/walls (via a standard `20–30 mm` peel-and-stick steel strip).
- **Target Printer**: Bambu Lab A1 (`0.4 mm` nozzle, `0.42 mm` line width, `0.20 mm` layer height, Textured PEI plate, **100% support-free**)
- **Target Material**: Matte PLA across 4 plates (`#F2D24B` Lemon Yellow, `#C86446` Terracotta Clay, `#2354A6` Cobalt Blue, `#F1EDE4` Chalk White) — **`~50 g` PLA total** (`65.1 cm³` solid volume)
- **Maker's Mark (`tools/maker_mark.py`)**: `subtractive` deboss (`0.40 mm` deep) on the flat `Z = 0` bed-adhesion rear/underside face of all hero pieces (applied *before* OpenCASCADE collision & manifold audits):
  - `amphora_vase` & `ribbed_vase`: `12.0 mm` wide on solid front pad of `Z = 0` underside (clear of rear `8 × 3 mm` magnet-sled slot)
  - `mini_frame_back`: `15.0 mm` wide centered on `Z = 0` rear face between the 2 horizontal-centerline magnets
  - `caption_plaque_back`: `10.5 mm` wide centered on `Z = 0` rear face
  - `note_arch_back`: `11.0 mm` wide centered on `Z = 0` arch crown

---

## 2. Exact v2 Measurement Chart *(Mounted Orientation: Width × Height × Depth off Wall)*

| Item | Width (`X`) | Height (`Z`) | Depth (`Y`) | Key Fit & Hardware Specs | Est. PLA |
| :--- | :---: | :---: | :---: | :--- | :---: |
| **Armless Fluted Amphora Vase** *(Lemon Yellow)* | **29.4 mm** | **45.0 mm** *(45.9 mm w/ frog)* | **21.6 mm** | `Ø8.40 mm` dried-floral bore (`39.5 mm` deep) + 3-hole mini frog · `2× 8×3 mm` magnets in `26.3 mm` sled (`0.42 mm` skin) | ~11 g |
| **Ribbed Tapered Vase + Cobalt Collar** *(Terracotta + Cobalt)* | **28.0 mm** | **44.2 mm** *(45.1 mm w/ frog)* | **21.2 mm** | `Ø8.40 mm` dried-floral bore + `Ø14.0 mm` Cobalt lip collar + 3-hole frog · `2× 8×3 mm` magnets (`0.42 mm` skin) | ~10 g |
| **Wavy-Scalloped Rectangular Mini Frame** *(Lemon + Cobalt)* | **52.0 mm** | **62.0 mm** | **7.6 mm** | Fits `35 × 45 mm` passport / cut mini prints (`36.2 × 46.2 × 1.30 mm` top slot) · clean `30 × 40 mm` rectangular window · `2× 8×3 mm` magnets (`0.40 mm` skin) | ~13 g |
| **Mini Caption Plaque** *(Lemon + Cobalt)* | **38.0 mm** | **12.6 mm** | **5.9 mm** | `32.8 × 8.2 × 0.55 mm` smooth recessed label face · `2× 8×3 mm` magnets (`0.40 mm` skin) | ~2 g |
| **Ribbed Arch Gravity Note Holder** *(Lemon + Chalk)* | **38.0 mm** | **38.0 mm** | **16.4 mm** | `12.0 mm` legs · `14.0 mm` arch tunnel · dual `18°` chambers for `8 mm` ball (`0.08–1.8 mm` paper pinch) · `2× 8×3 mm` upper magnets | ~10 g |
| **Fit-Test Calibration Coupon** *(Print-Prep Only)* | **68.0 mm** | **18.0 mm** | **4.8 mm** | `4×` `8×3 mm` magnet sockets (`+0.10 / +0.20 / +0.25 / +0.35 mm` over `0.40 mm` skin) + `Ø8.40 mm` bore + `1.30 mm` photo slot | ~4 g |

* **Compact Gift-Box Footprint:** Fits comfortably inside a palm-sized **`~145 × 125 × 28 mm`** rigid gift box!

---

## 3. Bambu A1 4-Plate Map & Hardware BOM

| Plate | Filament | Parts Included | Slicer Profile |
| :---: | :--- | :--- | :--- |
| **Plate 1** | Matte Lemon Yellow (`#F2D24B`) | `Amphora_Bud_Vase`, `Mini_Frame_Front`, `Caption_Plaque_Front`, `Note_Arch_Front` | 0 supports · `contour` Fuzzy Skin (`0.10 / 0.30 mm`) on Amphora only |
| **Plate 2** | Matte Terracotta Clay (`#C86446`) | `Ribbed_Bud_Vase` | 0 supports · `contour` Fuzzy Skin (`0.10 / 0.30 mm`) |
| **Plate 3** | Matte Cobalt Blue (`#2354A6`) | `Mini_Frame_Back`, `Caption_Plaque_Back`, `Ribbed_Vase_Cobalt_Collar` | 0 supports · smooth walls |
| **Plate 4** | Matte Chalk White (`#F1EDE4`) | `2× Vase_Magnet_Sled`, `2× Bud_Vase_Stem_Frog`, `Note_Arch_Back`, `Fit_Test_Coupon` | 0 supports · smooth walls |

### Hardware BOM (Per Box 01 Kit — Zero Glass Vials, Zero Silicone Dots, Zero Print Pauses!)
- **`10×` `8.0 × 3.0 mm` N52 Neodymium Disc Magnets** (Ni-Cu-Ni plated — Patel Magnets / Flipkart / MakerBazar / Amazon.in): `2` per item across all 5 customer pieces, hidden behind a `0.40–0.42 mm` matte PLA rear skin.
- **`1–2×` `8.0 mm` Steel / Glass Balls** *(or `5/16"` ≈ `7.94 mm` cycle bearing balls)* for the dual gravity marble-pinch chambers.
- **Dried Baby's Breath / Chamomile Sprigs** (3–5 tiny stems).

---

## 4. Parametric Design Variables & Tolerances (`shared/snapscape_hardware.py`)

| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `MAGNET_DIA` × `MAGNET_THICK` | `8.00 × 3.00 mm` | Universal Snapscape v2 petite N52 magnet size |
| `MAGNET_POCKET_DIA` × `DEPTH` | `8.25 × 3.25 mm` | `+0.25 mm` comfortable drop-in fit; zero forcing/cracking |
| `REAR_SKIN_HORIZ` / `REAR_SKIN_VERT` | `0.40 mm` / `0.42 mm` | 2 bottom layers / 1 vertical perimeter — smooth anti-scratch barrier |
| `FUZZY_SLED_CLEARANCE` | `0.25 mm` / side | Keeps `26.3 mm` vase sled sliding smoothly with `0.10 mm` contour Fuzzy Skin |
| `SNAP_CLEARANCE` | `0.15 mm` | Crisp snap-fit registration pins & Cobalt rim collar |
| `VASE_BORE_DIA` | `8.40 mm` | Dried-floral-first bore + snap-in 3-hole (`Ø2.2 mm`) mini stem frog |
| `MINI_SLOT_W × H × T` | `36.2 × 46.2 × 1.30 mm` | Top slide-in for `35 × 45 mm` passport/cut prints (`30 × 40 mm` clean rect window) |
| Note-Arch Gravity Ramp | `18.0°` from vertical | Self-locking wedge pinching `0.08–1.8 mm` paper with `8.0 mm` ball |

---

## 5. Current Status
- **Current Phase**: v2 Petite CAD Complete, Collision-Verified (`39/39` = `0.0000 mm³`) & Ready for First Test Print
- **Active Files**:
  - Shared Hardware Module: [`../shared/snapscape_hardware.py`](../shared/snapscape_hardware.py)
  - Shared 3MF Packager: [`../shared/bambu_3mf_packager.py`](../shared/bambu_3mf_packager.py)
  - Parametric Generator: [`build_box01.py`](build_box01.py)
  - Slicer Deliverable (Tracked in Git): [`box_01_sunlit_courtyard_a1_plates.3mf`](box_01_sunlit_courtyard_a1_plates.3mf) (`2.66 MiB`, 4 plates, 12 unique watertight meshes, 14 instances)
  - Diagnostic Previews (Local): `previews/diagnostic_views.png`, `previews/box01_hero_assembly.png`, `previews/a1_3mf_plates_sheet.png`

---

## 6. Iteration Log & Learnings

### Iteration 2.0 - 2026-12-02 *(Ultra-Petite Scale-Down & Rectangular Wavy Frame)*
- **Changes Made**:
  - Standardized `shared/snapscape_hardware.py` on **`8 × 3 mm` N52 magnets** (reducing kit magnet count from `12` → `10` and total PLA from `~129 g` → **`~50 g`** — a 66% volume reduction!).
  - Dropped bulky `12 × 75 mm` glass vial bores in favor of `Ø8.40 mm` dried-floral bores + compact 3-hole mini stem frogs, shrinking the armless fluted Amphora to **`29.4 × 21.6 × 45.0 mm`** and the Ribbed Terracotta + Cobalt vase to **`28.0 × 21.2 × 44.2 mm`**.
  - Redesigned the photo frame to **Option B (`52.0 × 62.0 × 7.6 mm`)** with a **wavy-scalloped rectangular Lemon Yellow & Cobalt silhouette** and a **clean `30 × 40 mm` rectangular window** for `35 × 45 mm` rectangular/passport photos (zero wasted arch void, zero corner clipping).
  - Shrunk the Caption Plaque (`38.0 × 12.6 × 5.9 mm`), Gravity Marble-Pinch Note Arch (`38.0 × 38.0 × 16.4 mm`), and Fit-Test Coupon (`68.0 × 18.0 × 4.8 mm`).
  - Re-ran **39/39 OpenCASCADE Boolean collision & kinematic checks** = **`0.0000 mm³`**, verified all 12 STLs 100% watertight, repacked `box_01_sunlit_courtyard_a1_plates.3mf` (`2.66 MiB`), and visually audited all 3 preview sheets (all 5 `Z = 0` rear/underside Maker's Marks verified crisp and clear).

### Iteration 1.0–1.1 - 2026-12-01 *(Initial `10 × 3 mm` Full-Size Draft)*
- Built initial `72 mm` vases (`12 × 75 mm` glass vials) + `76 × 106 mm` Instax Mini scalloped-arch frame (`~129 g` PLA); superseded by v2 Petite scale after physical ruler review.
