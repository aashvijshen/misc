#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `finishing_totem`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import TREE_SLIM_PLATE_ONLY, ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Test Primer PLA (Traffic Red)", "hex": "#D64541"},
]

PART_SPECS = [
    {
        "name": "Totem_Base_Shell",
        "stl": "totem_shell.stl",
        "extruder": 1,
        "overrides": {**TREE_SLIM_PLATE_ONLY},
    },
    {
        "name": "Watchmaker_Spinner_Gear",
        "stl": "watchmaker_gear.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "ironing_type": "top"},
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Watchmakers_FinishLab_Spinner",
        "short_title": "Plate 1: Finish-Lab Spinner",
        "subtitle": "Shell (Tree Slim Alcove) + Gear (0 Supports, Top Ironing)",
        "auto_items": ["Totem_Base_Shell", "Watchmaker_Spinner_Gear"],
        "gap_mm": 16.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="finishing_totem.v1",
        title="Watchmaker's Finish-Lab Spinner — Bambu Lab A1 Project",
        subtitle="1 Plate | ~21g PLA | Tree Slim on Shell Alcove, Zero Support on Gear",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "finishing_totem_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
