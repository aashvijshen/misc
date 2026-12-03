# Project Log: Kitab-Ghar Cottage Book-Rest Lantern (`kitab_ghar_lantern`)

## Goal & Requirements
- **Purpose**: Desktop cottage book-rest lantern with a 40° pitched gable roof, eyeglasses/coasters valet base, and magnetic ridge plunger (`0.0 mm²` overhang > 45°).
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, Textured PEI plate, **zero supports**).

## Component Breakdown
- [build_kitab_ghar_suite.py](file:///usr/local/google/home/aashvij/playground/3d/projects/kitab_ghar_lantern/build_kitab_ghar_suite.py) — Headless Blender parametric generator.
- [export_3mf.py](file:///usr/local/google/home/aashvij/playground/3d/projects/kitab_ghar_lantern/export_3mf.py) — Packs the 3 single-unit lantern parts into [kitab_ghar_lantern_a1_plates.3mf](file:///usr/local/google/home/aashvij/playground/3d/projects/kitab_ghar_lantern/kitab_ghar_lantern_a1_plates.3mf):
  - **Plate 1 (Walnut PLA)**: `cottage_valet_base` (`118.3 × 120.3 × 39.5 mm`) + `ridge_mag_plunger` (`76.4 × 56.6 × 8.4 mm`)
  - **Plate 2 (Warm Cream PLA)**: `cottage_gable_roof` (`118.3 × 65.3 × 62.0 mm`)

## Iteration Log & Learnings
- **2026-12-03**: Packaged single-unit 2-plate editable Bambu Studio `.3mf` (`kitab_ghar_lantern_a1_plates.3mf`) using shared `tools/bambu_3mf_packager.py`.
