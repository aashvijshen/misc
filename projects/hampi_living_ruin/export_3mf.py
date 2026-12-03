#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `hampi_living_ruin`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Terracotta / Coral Red PLA (Baoli Plinth)", "hex": "#E26D5A"},
    {"id": 2, "name": "Warm Sandstone PLA (Colonnade, Shrine, Column & Pavers)", "hex": "#D8CFC2"},
]

PART_SPECS = [
    {"name": "Terracotta_Baoli_Plinth", "stl": "terracotta_baoli_plinth.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Sandstone_Arch_Colonnade", "stl": "sandstone_arch_colonnade.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Shrine_Deepam_Hood", "stl": "shrine_deepam_hood.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Sandstone_Broken_Column", "stl": "sandstone_broken_column.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Moss_Paver_Pinch_Sprue", "stl": "moss_paver_pinch_sprue.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Terracotta_Baoli_Plinth",
        "short_title": "Plate 1: Terracotta Baoli Plinth",
        "subtitle": "Coral/Terracotta PLA | 94.5 x 94.3 x 35.0 mm | 0 Supports",
        "auto_items": ["Terracotta_Baoli_Plinth"],
    },
    {
        "plate_id": 2,
        "name": "P2_Sandstone_Shrine_Colonnade_Pavers",
        "short_title": "Plate 2: Sandstone Shrine & Ruins",
        "subtitle": "Warm Sandstone PLA | Colonnade + Shrine + Column + Paver Sprue",
        "auto_items": [
            "Sandstone_Arch_Colonnade",
            "Moss_Paver_Pinch_Sprue",
            "Shrine_Deepam_Hood",
            "Sandstone_Broken_Column",
        ],
        "gap_mm": 12.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="hampi_living_ruin.v41.single",
        title="Hampi Living Baoli Shrine Lamp — Bambu Lab A1 Project (1 Unit)",
        subtitle="2 Color Plates (Terracotta Plinth + Sandstone Architecture) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "hampi_living_ruin_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
