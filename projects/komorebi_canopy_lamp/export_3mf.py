#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `komorebi_canopy_lamp`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Cream PLA (Canopy Shade)", "hex": "#F2EAD8"},
    {"id": 2, "name": "Charcoal Slate PLA (Cradle, Tower, Bezel & Banyan Gobo)", "hex": "#3A3F45"},
]

PART_SPECS = [
    {"name": "Komorebi_Canopy_Shade", "stl": "komorebi_canopy_shade.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Komorebi_Acacia_Cradle", "stl": "komorebi_acacia_cradle.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Komorebi_Optical_Tower", "stl": "komorebi_optical_tower.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Komorebi_Crown_Bezel_Ring", "stl": "komorebi_crown_bezel_ring.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Komorebi_Ceiling_Gobo_Banyan", "stl": "komorebi_ceiling_gobo_banyan.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_MatteCream_Canopy_Shade",
        "short_title": "Plate 1: Canopy Shade",
        "subtitle": "Matte Cream PLA | 92.0 x 92.4 x 82.0 mm | 0 Supports",
        "auto_items": ["Komorebi_Canopy_Shade"],
    },
    {
        "plate_id": 2,
        "name": "P2_CharcoalSlate_Cradle_Tower_Bezel_Gobo",
        "short_title": "Plate 2: Cradle, Tower, Bezel & Gobo",
        "subtitle": "Charcoal Slate PLA | All 4 Structural/Optical Parts | 0 Supports",
        "auto_items": [
            "Komorebi_Acacia_Cradle",
            "Komorebi_Optical_Tower",
            "Komorebi_Crown_Bezel_Ring",
            "Komorebi_Ceiling_Gobo_Banyan",
        ],
        "gap_mm": 12.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="komorebi_canopy_lamp.v42.single",
        title="Komorebi Banyan Canopy Lamp — Bambu Lab A1 Project (1 Unit)",
        subtitle="2 Color Plates (Matte Cream Shade + Charcoal Cradle/Tower/Gobo) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "komorebi_canopy_lamp_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
