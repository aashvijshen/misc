#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `pvz_peashooter`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import TREE_SLIM_PLATE_ONLY, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Vibrant Leaf Green PLA", "hex": "#64B832"},
]

PART_SPECS = [
    {
        "name": "PvZ1_Classic_Peashooter_80mm",
        "stl": "model.stl",
        "extruder": 1,
        "overrides": {
            **TREE_SLIM_PLATE_ONLY,
            "layer_height": "0.12",
            "support_top_z_distance": "0.20",
            "sparse_infill_density": "12%",
        },
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_PvZ_Peashooter_012mm_Fine",
        "short_title": "Plate 1: Classic PvZ1 Peashooter",
        "subtitle": "0.12 mm Fine | Tree Slim (Plate Only, Top Z=0.20 mm)",
        "auto_items": ["PvZ1_Classic_Peashooter_80mm"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="pvz_peashooter.v42",
        title="Classic Plants vs. Zombies 1 Peashooter (80 mm) — Bambu Lab A1 Project",
        subtitle="1 Plate | 52.5 x 75.3 x 80.0 mm | 0.12 mm Fine | Tree Slim Plate Only",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "pvz_peashooter_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
        project_settings_overrides={
            "print_settings_id": "0.12mm Fine @BBL A1",
            "layer_height": "0.12",
            "initial_layer_print_height": "0.20",
        },
    )


if __name__ == "__main__":
    main()
