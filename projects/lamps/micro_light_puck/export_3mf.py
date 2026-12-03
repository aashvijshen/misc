#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `lamps/micro_light_puck`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Warm White / Natural PLA", "hex": "#EAE5DA"},
]

PART_SPECS = [
    {
        "name": "Puck_Base_CR2032_Cradle",
        "stl": "puck_base.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
    },
    {
        "name": "Puck_Top_LED_Cap_Inverted",
        "stl": "puck_top.stl",
        "extruder": 1,
        "rot_deg": (180.0, 0.0, 0.0),  # Flip flat roof onto Z = 0 per build_puck.py
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Micro_Light_Puck_Base_and_Cap",
        "short_title": "Plate 1: CR2032 Micro-Light Puck",
        "subtitle": "Base Upright + Top Cap Flipped Flat (~11 min, 3.1g) | 0 Supports",
        "auto_items": ["Puck_Base_CR2032_Cradle", "Puck_Top_LED_Cap_Inverted"],
        "gap_mm": 10.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="micro_light_puck.v1",
        title="Solderless CR2032 + 5mm LED Micro-Light Puck — Bambu Lab A1 Project",
        subtitle="1 Plate | Both Parts Flat on Z=0 | 0 Supports (~3.1g PLA)",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "micro_light_puck_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
