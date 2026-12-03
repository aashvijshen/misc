#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `bloomcore_v3_coupons`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import FUZZY_CERAMIC, ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Bone PLA (0.4 mm Coupons)", "hex": "#E6DEC8"},
    {"id": 2, "name": "Translucent Ivory PETG/PLA (0.2 mm Coupons)", "hex": "#F5F2EB"},
]

PART_SPECS = [
    {
        "name": "Coupon_04mm_Collet_Gauge",
        "stl": "coupon_04mm_collet_gauge.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
    },
    {
        "name": "Coupon_04mm_Fuzzy_Ceramic",
        "stl": "coupon_04mm_fuzzy_ceramic.stl",
        "extruder": 1,
        "overrides": {**FUZZY_CERAMIC, "wall_loops": "6"},
    },
    {
        "name": "Coupon_02mm_Hinge_and_Glow",
        "stl": "coupon_02mm_hinge_and_glow.stl",
        "extruder": 2,
        "overrides": {**ZERO_SUPPORT, "layer_height": "0.10", "wall_loops": "4"},
    },
    {
        "name": "Coupon_02mm_Pivot_Wand",
        "stl": "coupon_02mm_pivot_wand.stl",
        "extruder": 2,
        "overrides": {**ZERO_SUPPORT, "layer_height": "0.10", "wall_loops": "4"},
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_04mm_Nozzle_Collet_and_Fuzzy_Cup",
        "short_title": "Plate 1: 0.4 mm Nozzle Coupons",
        "subtitle": "Collet Gauge (Smooth) + Ceramic Cup (Fuzzy Skin) | 0 Supports",
        "auto_items": ["Coupon_04mm_Collet_Gauge", "Coupon_04mm_Fuzzy_Ceramic"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 2,
        "name": "P2_02mm_Nozzle_Hinge_Glow_and_Wand",
        "short_title": "Plate 2: 0.2 mm Nozzle Coupons",
        "subtitle": "Switch to 0.2 mm Nozzle | 0.10 mm Layers | 0 Supports",
        "auto_items": ["Coupon_02mm_Hinge_and_Glow", "Coupon_02mm_Pivot_Wand"],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="bloomcore_v3_coupons.v1",
        title="BloomCore v3 Dual-Nozzle Test Coupons — Bambu Lab A1 Project",
        subtitle="2 Plates (P1: 0.4 mm Nozzle | P2: 0.2 mm Nozzle) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "bloomcore_v3_coupons_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
