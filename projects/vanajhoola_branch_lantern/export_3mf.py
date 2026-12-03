#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `vanajhoola_branch_lantern`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Sage Moss / River Stone PLA (Valet Base)", "hex": "#6F7F6E"},
    {"id": 2, "name": "Espresso Walnut PLA (Branch, Retainer, Yokes & Finials)", "hex": "#523728"},
    {"id": 3, "name": "Warm Translucent Cream PLA (Woven Bell Shade)", "hex": "#EFE6D5"},
]

PART_SPECS = [
    {"name": "Moss_Pebble_Valet_Base", "stl": "moss_pebble_valet.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Gnarled_Vine_Arch_Branch", "stl": "gnarled_vine_arch.stl", "extruder": 2, "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
    {"name": "Bell_Puck_Retainer", "stl": "bell_puck_retainer.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Yoke_Hanger_Arm", "stl": "yoke_hanger_arm.stl", "extruder": 2, "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
    {"name": "Acorn_Rod_Endcap", "stl": "acorn_endcap.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Woven_Bell_Shade", "stl": "woven_bell_shade.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_SageStone_Moss_Pebble_Valet",
        "short_title": "Plate 1: Moss Pebble Valet Base",
        "subtitle": "Sage Stone PLA | 120 x 119 x 39 mm | 0 Supports",
        "auto_items": ["Moss_Pebble_Valet_Base"],
    },
    {
        "plate_id": 2,
        "name": "P2_Walnut_Branch_Retainer_Yokes_Acorn",
        "short_title": "Plate 2: Branch, Retainer & Hardware",
        "subtitle": "Espresso Walnut PLA | Arch + Retainer + 2x Yokes + 2x Acorns | 0 Supports",
        "auto_items": [
            "Gnarled_Vine_Arch_Branch",
            "Bell_Puck_Retainer",
            "Yoke_Hanger_Arm",
            "Yoke_Hanger_Arm",
            "Acorn_Rod_Endcap",
            "Acorn_Rod_Endcap",
        ],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 3,
        "name": "P3_WarmCream_Woven_Bell_Shade",
        "short_title": "Plate 3: Woven Bell Shade",
        "subtitle": "Warm Cream PLA | Diamond-Rib Diffuser Bell | 0 Supports",
        "auto_items": ["Woven_Bell_Shade"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="vanajhoola_branch_lantern.v1",
        title="Vanajhoola Woven-Bell Branch Lantern — Bambu Lab A1 Project (1 Unit)",
        subtitle="3 Color Plates | 6 Unique Lantern Parts (8 Instances) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "vanajhoola_branch_lantern_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
