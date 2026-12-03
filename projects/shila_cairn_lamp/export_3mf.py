#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `shila_cairn_lamp`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Charcoal Slate PLA (Plinth Base & Dock Saddle)", "hex": "#3A3F45"},
    {"id": 2, "name": "Matte Travertine Sandstone PLA (Shila 1 & Shila 3 Stones)", "hex": "#CBB99D"},
    {"id": 3, "name": "Matte Bone Alabaster PLA (Shila 2 Middle Stone)", "hex": "#EFEAE0"},
]

PART_SPECS = [
    {"name": "Slate_Plinth_Base", "stl": "slate_plinth_base.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Cairn_Dock_Saddle", "stl": "cairn_dock_saddle.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Shila_1_Lower", "stl": "shila_1_lower.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Shila_1_Upper", "stl": "shila_1_upper.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Shila_3_Lower", "stl": "shila_3_lower.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Shila_3_Upper", "stl": "shila_3_upper.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Shila_2_Lower", "stl": "shila_2_lower.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
    {"name": "Shila_2_Upper", "stl": "shila_2_upper.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_CharcoalSlate_Plinth_and_Dock",
        "short_title": "Plate 1: Plinth & Dock Saddle",
        "subtitle": "Charcoal Slate PLA | 0 Supports | 0 Brim",
        "auto_items": ["Slate_Plinth_Base", "Cairn_Dock_Saddle"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 2,
        "name": "P2_Sandstone_Shila1_and_Shila3_Stones",
        "short_title": "Plate 2: Sandstone Stones (1 & 3)",
        "subtitle": "Travertine Sandstone PLA | Shila-1 & Shila-3 Halves | 0 Supports",
        "auto_items": ["Shila_1_Lower", "Shila_1_Upper", "Shila_3_Lower", "Shila_3_Upper"],
        "gap_mm": 14.0,
    },
    {
        "plate_id": 3,
        "name": "P3_BoneAlabaster_Shila2_Middle_Stone",
        "short_title": "Plate 3: Alabaster Stone (2)",
        "subtitle": "Bone Alabaster PLA | Shila-2 Halves | 0 Supports",
        "auto_items": ["Shila_2_Lower", "Shila_2_Upper"],
        "gap_mm": 16.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="shila_cairn_lamp.v33.single",
        title="Shila-Dipam Sculptural Cairn Lamp v3.3 — Bambu Lab A1 Project (1 Unit)",
        subtitle="3 Alternating Mineral-Strata Color Plates | 8 Parts | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "shila_cairn_lamp_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
