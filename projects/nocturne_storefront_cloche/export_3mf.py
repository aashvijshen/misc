#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `nocturne_storefront_cloche`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Dark Slate PLA (Coaster Collar Plinth)", "hex": "#3B4048"},
    {"id": 2, "name": "Warm Cream / Honey PLA (Sculpted Facade Shell)", "hex": "#ECE2CE"},
    {"id": 3, "name": "Terracotta Red PLA (Snap Awning & Ink Stamp Jig)", "hex": "#B8533E"},
]

PART_SPECS = [
    {"name": "Coaster_Collar_Plinth", "stl": "coaster_collar_plinth.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Sculpted_Facade_Shell", "stl": "sculpted_facade_shell.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Snap_Awning_and_Sign", "stl": "snap_awning_and_sign.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
    {"name": "Sign_Ink_Stamp_Jig", "stl": "sign_ink_stamp_jig.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Slate_Coaster_Collar_Plinth",
        "short_title": "Plate 1: Coaster Collar Plinth",
        "subtitle": "Dark Slate PLA | 91.2 x 91.2 x 14.2 mm | 0 Supports",
        "auto_items": ["Coaster_Collar_Plinth"],
    },
    {
        "plate_id": 2,
        "name": "P2_WarmCream_Sculpted_Facade_Shell",
        "short_title": "Plate 2: Sculpted Facade Shell",
        "subtitle": "Warm Cream PLA | 61.0 x 62.3 x 89.0 mm | 0 Supports",
        "auto_items": ["Sculpted_Facade_Shell"],
    },
    {
        "plate_id": 3,
        "name": "P3_Terracotta_Awning_and_Stamp_Jig",
        "short_title": "Plate 3: Snap Awning + Ink Jig",
        "subtitle": "Terracotta PLA | Awning Sign + Stamp Jig | 0 Supports",
        "auto_items": ["Snap_Awning_and_Sign", "Sign_Ink_Stamp_Jig"],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="nocturne_storefront_cloche.v3",
        title="Nocturne Storefront Cloche Capsule — Bambu Lab A1 Project",
        subtitle="3 Color Plates | 4 Zero-Support Parts",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "nocturne_storefront_cloche_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
