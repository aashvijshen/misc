# Project: BloomCore v3 — 30-Minute Physical Sleekness Test Coupons (`bloomcore_v3_coupons`)

> **Parent Platform Vision**: [`../bloomcore_slim_lotus/PRODUCT_VISION.md`](../bloomcore_slim_lotus/PRODUCT_VISION.md) · **Bangalore BOM**: [`../bloomcore_slim_lotus/BOM_BANGALORE.md`](../bloomcore_slim_lotus/BOM_BANGALORE.md)

## 1. Goal & Requirements
- **Purpose**: Validate real-world Bambu Lab A1 tolerances, `0.2 mm`-nozzle living hinges & concealed micro-pivots, translucent petal light diffusion, `Ø6.0 mm` carbon/brass stem collet fit, and Fuzzy-Skin ceramic finish + through-wall `TTP223` capacitive touch **before** printing the full BloomCore v3 Slim Lotus.
- **Key Dimensions / Envelopes**:
  - `0.2 mm` Plate (`coupon_02mm_hinge_and_glow.stl` + `coupon_02mm_pivot_wand.stl`): `86.0 × 37.0 × 7.4 mm` (~12 min print).
  - `0.4 mm` Plate (`coupon_04mm_collet_gauge.stl` + `coupon_04mm_fuzzy_ceramic.stl`): `81.5 × 24.0 × 12.0 mm` + `Ø46.0 × 34.0 mm` (~18 min print).
- **Target Printer**: Bambu Lab A1 (Zero AMS · both `0.2 mm` and `0.4 mm` nozzles, textured PEI plate).
- **Target Material**: Translucent Ivory/Natural PETG or PLA (`0.2 mm` plate) · Matte Bone/Terracotta PLA + Charcoal PETG (`0.4 mm` plate).
- **Maker's Mark**: N/A (calibration coupon suite; Maker's Mark applied to production vessel underside in `bloomcore_slim_lotus`).

## 2. Component Breakdown
- [x] **`coupon_02mm_hinge_and_glow.stl`**: 4 living-hinge flexure tabs (`0.25 / 0.35 / 0.45 / 0.55 mm` thick × `6.0 mm` span), 3 concealed micro-pivot calyx sockets (`2.00 / 2.10 / 2.20 mm` bores, `1.55 mm` elastic snap throat), and 3 alabaster backlight thickness steps (`0.60 / 0.80 / 1.00 mm`).
- [x] **`coupon_02mm_pivot_wand.stl`**: Companion `Ø1.80 mm` integral pin wand printed flat for longitudinal strand strength—snap-test into all 3 sockets above to pick the smoothest zero-slop pivot clearance.
- [x] **`coupon_04mm_collet_gauge.stl`**: 4 split-collet `Ø6.0 mm` carbon/brass stem bores (`6.05 / 6.15 / 6.25 / 6.35 mm`) + 2 `Ø1.0 mm` stainless push-wire glide bores (`1.25 / 1.40 mm`).
- [x] **`coupon_04mm_fuzzy_ceramic.stl`**: Smooth amphora ceramic test cup (`2.52 mm` = `6 × 0.42 mm` walls) with an internal front `TTP223` (`15.6 × 2.4 mm`) snap-in pocket and subtle external touch dimple. Slice with **Fuzzy Skin (Contour, `0.12 mm` point distance, `0.12 mm` thickness)** on the outer wall only!

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `living_hinge_steps` | `0.25 / 0.35 / 0.45 / 0.55 mm` | Tests elastic flex & 24-hr creep in PETG/PLA for future Venus Flytrap & Shy Mimosa |
| `micro_pivot_pin_dia` | `1.80 mm` | `0.2 mm` nozzle (~8 perimeters), invisible inside `Ø22 mm` calyx |
| `micro_pivot_bores` | `2.00 / 2.10 / 2.20 mm` | Identifies friction-free zero-wobble clearance for Slim Lotus petals |
| `stem_collet_bores` | `6.05 / 6.15 / 6.25 / 6.35 mm` | Calibrates snug slip/clamp fit for Bangalore `Ø6.0 mm` carbon or brass tubing |
| `push_wire_bores` | `1.25 / 1.40 mm` | Smooth low-friction guide for `Ø1.0 mm` straight stainless steel rod |
| `ceramic_wall` | `2.52 mm` | `6 × 0.42 mm` walls; matches production vessel wall for `TTP223` through-wall sensing |

## 4. Current Status
- **Current Phase**: Ready to Print (CAD & watertight mesh audit passed: `0` non-manifold edges, `0.0000 mm³` overlap).
- **Active Files**:
  - Script: [`build_coupons.py`](build_coupons.py)
  - FreeCAD Model: [`model.FCStd`](model.FCStd)
  - Slicer Files: [`coupon_02mm_hinge_and_glow.stl`](coupon_02mm_hinge_and_glow.stl), [`coupon_02mm_pivot_wand.stl`](coupon_02mm_pivot_wand.stl), [`coupon_04mm_collet_gauge.stl`](coupon_04mm_collet_gauge.stl), [`coupon_04mm_fuzzy_ceramic.stl`](coupon_04mm_fuzzy_ceramic.stl), [`model.stl`](model.stl)
  - Previews: [`previews/diagnostic_views.png`](previews/diagnostic_views.png)

## 5. Iteration Log & Learnings

### Iteration 1.0 - 2026-11-27
- **Changes Made**:
  - Created 4-part dual-nozzle physical calibration suite covering living hinges (`0.25–0.55 mm`), `0.2 mm` micro-pivots (`Ø1.80 mm`), backlight diffusion (`0.60–1.00 mm`), `Ø6.0 mm` stem collets, `Ø1.0 mm` push-wire bores, and smooth Fuzzy-Skin ceramic cup with `TTP223` pocket.
- **Physical Test / Slicer Observations**:
  - Pending physical Bambu A1 print. Recommended slicing: `0.10 mm` layer height (`0.2 mm` nozzle) for Plate A; `0.20 mm` layer height (`0.4 mm` nozzle) + Contour Fuzzy Skin (`0.12 / 0.12 mm`) on `coupon_04mm_fuzzy_ceramic.stl` outer wall for Plate B.
- **Learnings & Next Steps**:
  - Record winning socket bore (`2.00/2.10/2.20 mm`), winning stem collet bore, and preferred glow wall thickness here before printing Unit #001 of `bloomcore_slim_lotus`.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `bloomcore_v3_coupons_a1_plates.3mf` (2 nozzle plates (P1 0.4 mm collet/fuzzy cup, P2 0.2 mm hinge/wand, 0 supports)).
