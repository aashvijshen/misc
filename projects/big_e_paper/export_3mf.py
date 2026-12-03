#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `big_e_paper`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import TREE_SLIM_PLATE_ONLY, ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Bambu PLA Matte Charcoal", "hex": "#2E3440"},
]

PART_SPECS = [
    {"name": "Front_Photo_Frame", "stl": "frame.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Top_Locking_Cap", "stl": "top_cap.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "M5_Friction_Thumb_Knob", "stl": "thumb_knob.stl", "extruder": 1, "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
    {"name": "Kiosk_Stand_Base", "stl": "kiosk_stand.stl", "extruder": 1, "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "20%"}},
    {"name": "RPi3B_Backpack_Enclosure", "stl": "backpack.stl", "extruder": 1, "overrides": TREE_SLIM_PLATE_ONLY},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Frame_Caps_and_Thumb_Knob",
        "short_title": "Plate 1: Frame + 2x Caps + Knob",
        "subtitle": "181 x 128 mm Frame + 2x Top Caps + M5 Knob | 0 Supports",
        "auto_items": ["Front_Photo_Frame", "Top_Locking_Cap", "Top_Locking_Cap", "M5_Friction_Thumb_Knob"],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 2,
        "name": "P2_Kiosk_Stand_and_Backpack",
        "short_title": "Plate 2: Kiosk Stand + RPi Backpack",
        "subtitle": "Stand (0 Supports) + Backpack (Tree Slim on Ports/Clevis)",
        "auto_items": ["Kiosk_Stand_Base", "RPi3B_Backpack_Enclosure"],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="big_e_paper.v20",
        title="Modular Kiosk 7.5-inch E-Paper Frame — Bambu Lab A1 Project",
        subtitle="2 Plates | 5 Unique Parts (6 Instances incl. 2x Top Caps)",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "big_e_paper_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
