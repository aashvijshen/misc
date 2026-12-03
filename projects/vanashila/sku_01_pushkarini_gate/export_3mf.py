#!/usr/bin/env python3
"""Export Bambu Lab A1 multi-plate editable `.3mf` project for VanaShila SKU 01 — Pushkarini Gate."""

import os
import sys

SKU_DIR = os.path.dirname(os.path.abspath(__file__))
PARTS_DIR = os.path.join(SKU_DIR, "parts")
TOOLS_DIR = os.path.abspath(os.path.join(SKU_DIR, "..", "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import FUZZY_CERAMIC, ZERO_SUPPORT, pack_bambu_3mf

WATERTIGHT_SLATE = {
    "enable_support": "0",
    "wall_loops": "6",
    "bottom_shell_layers": "6",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "20%",
    "ironing_type": "top",
    "outer_wall_speed": "55",
}

FUZZY_CARVED_GRANITE = {
    **FUZZY_CERAMIC,
    "fuzzy_skin_thickness": "0.10",
}

FILAMENTS = [
    {"id": 1, "name": "Matte Charcoal Basalt PETG/PLA (Watertight Suiban Tray & Capillary Baskets)", "hex": "#2B2E33"},
    {"id": 2, "name": "Aged Terracotta / Laterite Matte PLA (Terrace Plinth & Broken Brick Crest)", "hex": "#9C523E"},
    {"id": 3, "name": "Weathered Buff Granite Matte PLA (Cusped Arch, Pushkarini Stairs, Pillars & Drum)", "hex": "#D4C6AF"},
]

PART_SPECS = [
    # Plate 1: Charcoal Basalt (0 supports, NO Fuzzy Skin!)
    {"name": "Suiban_Slate_Tray",       "stl": "suiban_slate_tray.stl",       "extruder": 1, "overrides": WATERTIGHT_SLATE},
    {"name": "Moss_Basket_Left",        "stl": "moss_basket_left.stl",        "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Moss_Basket_Right",       "stl": "moss_basket_right.stl",       "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Moss_Basket_Rear",        "stl": "moss_basket_rear.stl",        "extruder": 1, "overrides": ZERO_SUPPORT},
    # Plate 2: Aged Terracotta / Laterite (0 supports, Fuzzy Skin Contour 0.12/0.35 mm)
    {"name": "Laterite_Terrace_Base",   "stl": "laterite_terrace_base.stl",   "extruder": 2, "overrides": FUZZY_CERAMIC},
    {"name": "Arch_Brick_Crest",        "stl": "arch_brick_crest.stl",        "extruder": 2, "overrides": FUZZY_CERAMIC},
    # Plate 3: Weathered Buff Granite (0 supports, Fuzzy Skin Contour 0.10-0.12/0.35 mm)
    {"name": "Vijay_Gateway_Arch",      "stl": "vijay_gateway_arch.stl",      "extruder": 3, "overrides": FUZZY_CARVED_GRANITE},
    {"name": "Pushkarini_Stair_Insert", "stl": "pushkarini_stair_insert.stl", "extruder": 3, "overrides": FUZZY_CERAMIC},
    {"name": "Pillar_Left_Broken",      "stl": "pillar_left_broken.stl",      "extruder": 3, "overrides": FUZZY_CERAMIC},
    {"name": "Pillar_Right_Broken",     "stl": "pillar_right_broken.stl",     "extruder": 3, "overrides": FUZZY_CERAMIC},
    {"name": "Fallen_Column_Drum",      "stl": "fallen_column_drum.stl",      "extruder": 3, "overrides": FUZZY_CERAMIC},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_BasaltSlate_SuibanTray_and_Baskets",
        "short_title": "Plate 1: Basalt Tray & 3 Baskets",
        "subtitle": "Charcoal Basalt PETG/PLA | 6 Walls Watertight | NO Fuzzy | 0 Supports",
        "auto_items": ["Suiban_Slate_Tray", "Moss_Basket_Left", "Moss_Basket_Right", "Moss_Basket_Rear"],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 2,
        "name": "P2_AgedTerracotta_LateriteBase_and_Crest",
        "short_title": "Plate 2: Terracotta Base & Crest",
        "subtitle": "Aged Terracotta Matte PLA | Fuzzy Contour 0.12/0.35 | 0 Supports",
        "auto_items": ["Laterite_Terrace_Base", "Arch_Brick_Crest"],
        "gap_mm": 18.0,
    },
    {
        "plate_id": 3,
        "name": "P3_BuffGranite_Arch_Stairs_Pillars_Drum",
        "short_title": "Plate 3: Granite Arch, Stairs & Pillars",
        "subtitle": "Buff Granite Matte PLA | Fuzzy Contour 0.10-0.12/0.35 | 0 Supports",
        "auto_items": [
            "Vijay_Gateway_Arch",
            "Pushkarini_Stair_Insert",
            "Pillar_Left_Broken",
            "Pillar_Right_Broken",
            "Fallen_Column_Drum",
        ],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="vanashila.sku01.pushkarini_gate.v1",
        title="VanaShila SKU 01 — Pushkarini Gate (154 × 144 mm Compact Shelf Edition)",
        subtitle="3 Zero-AMS Color Plates | 11 Watertight Parts | 0 Supports | Maker's Mark Verified",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PARTS_DIR,
        out_3mf=os.path.join(SKU_DIR, "pushkarini_gate_a1_plates.3mf"),
        out_sheet=os.path.join(SKU_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
