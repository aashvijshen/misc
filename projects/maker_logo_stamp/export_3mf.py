#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `maker_logo_stamp`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Standard Matte Charcoal PLA", "hex": "#333942"},
]

PART_SPECS = [
    {
        "name": "Stamp_Handle",
        "stl": os.path.join("parts", "stamp_handle.stl"),
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
    },
    {
        "name": "Stamp_Die",
        "stl": os.path.join("parts", "stamp_die.stl"),
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "wall_generator": "arachne"},
    },
    {
        "name": "Flex_Leaf_Spring_Insert",
        "stl": os.path.join("parts", "flex_insert.stl"),
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "2"},
    },
    {
        "name": "Preview_Swatch_Coin",
        "stl": os.path.join("parts", "swatch_coin.stl"),
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "3", "wall_generator": "arachne"},
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Ink_Stamp_Assembly_Parts",
        "short_title": "Plate 1: Maker Logo Ink Stamp",
        "subtitle": "Handle + Die + Flex Insert | Standard PLA | 0 Supports",
        "auto_items": ["Stamp_Handle", "Stamp_Die", "Flex_Leaf_Spring_Insert"],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 2,
        "name": "P2_Quick_6min_Preview_Swatch_Coin",
        "short_title": "Plate 2: 6-Min Preview Swatch",
        "subtitle": "Deboss + Emboss Test Coin (~2.5g PLA) | 0 Supports",
        "auto_items": ["Preview_Swatch_Coin"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="maker_logo_stamp.v1",
        title="Maker Logo Standard-PLA Ink Stamp & Swatch — Bambu Lab A1 Project",
        subtitle="2 Plates (P1: 3-Part Ink Stamp | P2: 6-Min Preview Swatch) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "maker_logo_stamp_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
