#!/usr/bin/env python3
"""Export Bambu Lab A1 multi-plate editable `.3mf` project for VanaShila SKU 02 — Colosseum."""

import os
import sys

SKU_DIR = os.path.dirname(os.path.abspath(__file__))
PARTS_DIR = os.path.join(SKU_DIR, "parts")
TOOLS_DIR = os.path.abspath(os.path.join(SKU_DIR, "..", "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import FUZZY_CERAMIC, ZERO_SUPPORT, pack_bambu_3mf

# User field-validated watertight Suiban Tray profile on Bambu Lab A1 (zero leaks verified at 10% Gyroid!)
WATERTIGHT_SLATE = {
    "enable_support": "0",
    "wall_loops": "6",
    "bottom_shell_layers": "6",
    "top_shell_layers": "5",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "10%",
    "ironing_type": "top",
    "outer_wall_speed": "55",
}

# Fine carved limestone Fuzzy Skin preserves razor-sharp pilasters, archivolts, cornices & velarium corbels!
FUZZY_CARVED_TRAVERTINE = {
    **FUZZY_CERAMIC,
    "fuzzy_skin_thickness": "0.10",
    "fuzzy_skin_point_distance": "0.35",
}

# Small-footprint tall brick cores (46.8 mm² bed contact): auto outer brim optional/recommended in Bambu Studio
FUZZY_ROMAN_BRICK_CORE = {
    **FUZZY_CERAMIC,
    "brim_type": "outer_only",
    "brim_width": "4.0",
}

FILAMENTS = [
    {"id": 1, "name": "Matte Charcoal Basalt PETG/PLA (Shared Watertight Suiban Tray & 3 Capillary Baskets)", "hex": "#2B2E33"},
    {"id": 2, "name": "Aged Terracotta / Roman Red Brick Matte PLA (Arena Plinth, Brick Flanks & Upper Brick Cores)", "hex": "#9C523E"},
    {"id": 3, "name": "Weathered Roman Travertine Matte PLA (Outer Shell, Inner Arcade & Shattered Front Colonnade)", "hex": "#D8CCB8"},
]

PART_SPECS = [
    # Plate 1: Charcoal Basalt (0 supports, NO Fuzzy Skin! Skip Suiban_Slate_Tray if reusing your existing SKU 01 tray!)
    {"name": "Suiban_Slate_Tray",         "stl": "suiban_slate_tray.stl",         "extruder": 1, "overrides": WATERTIGHT_SLATE},
    {"name": "Arena_Moss_Basket",         "stl": "arena_moss_basket.stl",         "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Gallery_Basket_Left",       "stl": "gallery_basket_left.stl",       "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Gallery_Basket_Right",      "stl": "gallery_basket_right.stl",      "extruder": 1, "overrides": ZERO_SUPPORT},
    # Plate 2: Aged Terracotta / Roman Red Brick (0 supports, Fuzzy Skin Contour 0.12/0.35 mm)
    {"name": "Colosseum_Arena_Plinth",    "stl": "colosseum_arena_plinth.stl",    "extruder": 2, "overrides": FUZZY_CERAMIC},
    {"name": "Brick_Core_Left_Upper",     "stl": "brick_core_left_upper.stl",     "extruder": 2, "overrides": FUZZY_ROMAN_BRICK_CORE},
    {"name": "Brick_Core_Right_Upper",    "stl": "brick_core_right_upper.stl",    "extruder": 2, "overrides": FUZZY_ROMAN_BRICK_CORE},
    # Plate 3: Weathered Roman Travertine (0 supports, Fuzzy Skin Contour 0.10-0.12/0.35 mm; recommended 0.16 mm Optimal!)
    {"name": "Colosseum_Outer_Shell",     "stl": "colosseum_outer_shell.stl",     "extruder": 3, "overrides": FUZZY_CARVED_TRAVERTINE},
    {"name": "Colosseum_Inner_Arcade",    "stl": "colosseum_inner_arcade.stl",    "extruder": 3, "overrides": FUZZY_CARVED_TRAVERTINE},
    {"name": "Shattered_Front_Colonnade", "stl": "shattered_front_colonnade.stl", "extruder": 3, "overrides": FUZZY_CERAMIC},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_BasaltSlate_SuibanTray_and_3Baskets",
        "short_title": "Plate 1: Shared Tray & 3 Baskets",
        "subtitle": "Charcoal Basalt | 6 Walls / 10% Gyroid Watertight | NO Fuzzy | 0 Supports",
        "auto_items": ["Suiban_Slate_Tray", "Arena_Moss_Basket", "Gallery_Basket_Left", "Gallery_Basket_Right"],
        "gap_mm": 11.0,
    },
    {
        "plate_id": 2,
        "name": "P2_RomanBrick_Plinth_and_UpperCores",
        "short_title": "Plate 2: Roman Brick Plinth & Cores",
        "subtitle": "Aged Terracotta PLA | Fuzzy Contour 0.12/0.35 | 4mm Brim on Upper Cores | 0 Supports",
        "auto_items": ["Colosseum_Arena_Plinth", "Brick_Core_Left_Upper", "Brick_Core_Right_Upper"],
        "gap_mm": 18.0,
    },
    {
        "plate_id": 3,
        "name": "P3_RomanTravertine_Shell_Arcade_FrontRuin",
        "short_title": "Plate 3: Travertine Colosseum Stonework",
        "subtitle": "Roman Travertine PLA | 0.16mm Optimal | Fuzzy Contour 0.10-0.12/0.35 | 0 Supports",
        "auto_items": ["Colosseum_Outer_Shell", "Colosseum_Inner_Arcade", "Shattered_Front_Colonnade"],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="vanashila.sku02.colosseum.v3",
        title="VanaShila SKU 02 — Colosseum v3.0 (Shared Suiban Compact Shelf Edition)",
        subtitle="3 Zero-AMS Plates | 10 Watertight Parts | 4-Wick Funnels | 0 Supports | Dual Maker's Marks",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PARTS_DIR,
        out_3mf=os.path.join(SKU_DIR, "colosseum_a1_plates.3mf"),
        out_sheet=os.path.join(SKU_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
