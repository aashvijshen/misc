#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `kitab_ghar_lantern`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Espresso Walnut PLA (Valet Base & Ridge Plunger)", "hex": "#5C4332"},
    {"id": 2, "name": "Warm Cream / Linen PLA (Cottage Gable Roof)", "hex": "#EFE6D5"},
]

PART_SPECS = [
    {"name": "Cottage_Valet_Base", "stl": "cottage_valet_base.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Ridge_Mag_Plunger", "stl": "ridge_mag_plunger.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Cottage_Gable_Roof", "stl": "cottage_gable_roof.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Walnut_Valet_Base_and_Plunger",
        "short_title": "Plate 1: Valet Base + Ridge Plunger",
        "subtitle": "Espresso Walnut PLA | 0 Supports",
        "auto_items": ["Cottage_Valet_Base", "Ridge_Mag_Plunger"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 2,
        "name": "P2_WarmCream_Cottage_Gable_Roof",
        "short_title": "Plate 2: Cottage Gable Roof",
        "subtitle": "Warm Cream PLA | 40° Book-Rest Roof & Dormers | 0 Supports",
        "auto_items": ["Cottage_Gable_Roof"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="kitab_ghar_lantern.v1",
        title="Kitab-Ghar Cottage Book-Rest Lantern — Bambu Lab A1 Project (1 Unit)",
        subtitle="2 Color Plates | 3 Zero-Support Parts",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "kitab_ghar_lantern_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
