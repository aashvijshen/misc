#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `layeredPot`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Terracotta / Ceramic PLA or PETG", "hex": "#C47D5E"},
]

WATERTIGHT_OVERRIDES = {
    **ZERO_SUPPORT,
    "wall_loops": "6",
    "sparse_infill_density": "15%",
    "layer_height": "0.20",
}

PART_SPECS = [
    {"name": "Reservoir_Base", "stl": "reservoir_base.stl", "extruder": 1, "overrides": WATERTIGHT_OVERRIDES},
    {"name": "Middle_Tier_Riser", "stl": "middle_tier.stl", "extruder": 1, "overrides": WATERTIGHT_OVERRIDES},
    {"name": "Planter_Bowl", "stl": "planter_bowl.stl", "extruder": 1, "overrides": WATERTIGHT_OVERRIDES},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Reservoir_Base",
        "short_title": "Plate 1: Reservoir Base",
        "subtitle": "178.9 x 178.8 x 107.0 mm | 6 Walls Watertight | 0 Supports",
        "auto_items": ["Reservoir_Base"],
    },
    {
        "plate_id": 2,
        "name": "P2_Middle_Tier_Optional",
        "short_title": "Plate 2: Stackable Middle Tier",
        "subtitle": "158.6 x 158.6 x 76.0 mm | Optional 3-Tier Riser | 0 Supports",
        "auto_items": ["Middle_Tier_Riser"],
    },
    {
        "plate_id": 3,
        "name": "P3_Planter_Bowl",
        "short_title": "Plate 3: Planter Bowl",
        "subtitle": "177.3 x 177.3 x 72.0 mm | 3x Drain Holes | 0 Supports",
        "auto_items": ["Planter_Bowl"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="layeredPot.v1",
        title="LayeredPot Modular Angular Ceramic Planter — Bambu Lab A1 Project",
        subtitle="3 Plates (Base + Stackable Middle Tier + Planter Bowl) | 6 Walls | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "layeredPot_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
        project_settings_overrides={"wall_loops": "6"},
    )


if __name__ == "__main__":
    main()
