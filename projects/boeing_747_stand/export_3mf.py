#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `boeing_747_stand`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Graphite PLA", "hex": "#3B4252"},
]

PART_SPECS = [
    {
        "name": "Swoosh_Pedestal",
        "stl": "swoosh_pedestal.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "20%"},
    },
    {
        "name": "Belly_Cradle_v2_3",
        "stl": "belly_cradle.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "25%"},
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Boeing747_Display_Stand",
        "short_title": "Plate 1: 747-400 Display Stand",
        "subtitle": "Swoosh Pedestal + v2.3 Belly Cradle | 0 Supports",
        "auto_items": ["Swoosh_Pedestal", "Belly_Cradle_v2_3"],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="boeing_747_stand.v23",
        title="Herpa 1:500 Boeing 747-400 Display Stand — Bambu Lab A1 Project",
        subtitle="1 Plate | 2 Zero-Support Parts (Pedestal + Drop-In Belly Cradle)",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "boeing_747_stand_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
