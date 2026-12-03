#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `ghost_balloon`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import TREE_SLIM_PLATE_ONLY, ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte White PLA (Ghost)", "hex": "#F4F1EA"},
    {"id": 2, "name": "Gloss/Traffic Red PLA (Balloon)", "hex": "#D93829"},
    {"id": 3, "name": "Natural Hemp / Tan PLA (Rope)", "hex": "#C8B08A"},
]

PART_SPECS = [
    {
        "name": "Ghost_Enlarged_Hand_v3_3",
        "stl": "ghost_enlarged_hand.stl",
        "extruder": 1,
        "overrides": {**TREE_SLIM_PLATE_ONLY, "brim_type": "outer_only", "brim_width": "5"},
    },
    {
        "name": "Balloon",
        "stl": "balloon.stl",
        "extruder": 2,
        "overrides": {**TREE_SLIM_PLATE_ONLY, "brim_type": "outer_only", "brim_width": "5", "sparse_infill_density": "10%"},
    },
    {
        "name": "Rope_Base_Twisted_2Piece",
        "stl": "rope_base_twisted.stl",
        "extruder": 3,
        "overrides": TREE_SLIM_PLATE_ONLY,
    },
    {
        "name": "Rope_Riser_Twisted_Horizontal",
        "stl": "rope_riser_twisted.stl",
        "extruder": 3,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "100%"},
    },
    {
        "name": "Alt_Rope_Base_Smooth",
        "stl": "rope_base.stl",
        "extruder": 3,
        "overrides": TREE_SLIM_PLATE_ONLY,
    },
    {
        "name": "Alt_Rope_Riser_Smooth_Flat",
        "stl": "rope_riser.stl",
        "extruder": 3,
        "rot_deg": (90.0, 0.0, 0.0),
        "overrides": {**ZERO_SUPPORT, "brim_type": "outer_only", "brim_width": "5", "sparse_infill_density": "100%"},
    },
    {
        "name": "Alt_Rope_Monolithic_Twisted",
        "stl": "rope_monolithic_twisted.stl",
        "extruder": 3,
        "overrides": TREE_SLIM_PLATE_ONLY,
    },
    {
        "name": "Alt_Rope_Monolithic_Smooth",
        "stl": "rope_monolithic.stl",
        "extruder": 3,
        "overrides": TREE_SLIM_PLATE_ONLY,
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_White_Ghost_Tealight_Shell",
        "short_title": "Plate 1: Ghost (White PLA)",
        "subtitle": "Active Pinch-Clamp Hand v3.3 | Tree Slim + 5 mm Brim",
        "auto_items": ["Ghost_Enlarged_Hand_v3_3"],
    },
    {
        "plate_id": 2,
        "name": "P2_Red_Balloon",
        "short_title": "Plate 2: Balloon (Red PLA)",
        "subtitle": "Nozzle Socket Down | Tree Slim + 5 mm Brim | 10% Infill",
        "auto_items": ["Balloon"],
    },
    {
        "plate_id": 3,
        "name": "P3_Twisted_Rope_Recommended_2Piece",
        "short_title": "Plate 3: Twisted Rope (2-Piece)",
        "subtitle": "Recommended Base + Horizontal Riser w/ Hold-Down Tabs",
        "auto_items": ["Rope_Base_Twisted_2Piece", "Rope_Riser_Twisted_Horizontal"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 4,
        "name": "P4_Optional_Smooth_and_Monolithic_Ropes",
        "short_title": "Plate 4: Optional Rope Variants",
        "subtitle": "Smooth 2-Piece + 1-Piece Monolithic Alternatives (Pick 1)",
        "auto_items": [
            "Alt_Rope_Monolithic_Twisted",
            "Alt_Rope_Monolithic_Smooth",
            "Alt_Rope_Base_Smooth",
            "Alt_Rope_Riser_Smooth_Flat",
        ],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="ghost_balloon.v33",
        title="Ghost Holding Floating Balloon Redesign v3.3 — Bambu Lab A1 Project",
        subtitle="4 Plates (White Ghost + Red Balloon + 2-Pc Twisted Rope + Optional Rope Variants)",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "ghost_balloon_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
