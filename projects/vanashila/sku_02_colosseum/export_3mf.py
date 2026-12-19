#!/usr/bin/env python3
"""Export Bambu Lab A1 multi-plate editable `.3mf` project for VanaShila SKU 02 — Colosseum (Lean Profile)."""

import os
import sys

SKU_DIR = os.path.dirname(os.path.abspath(__file__))
PARTS_DIR = os.path.join(SKU_DIR, "parts")
TOOLS_DIR = os.path.abspath(os.path.join(SKU_DIR, "..", "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import pack_bambu_3mf

# Global project defaults: override packager's slow 55 mm/s / 3-wall / 15% defaults with Bambu A1 lean settings!
LEAN_PROJECT_DEFAULTS = {
    "layer_height": "0.2",
    "initial_layer_print_height": "0.2",
    "wall_loops": "2",
    "bottom_shell_layers": "3",
    "top_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "8%",
    "outer_wall_speed": "140",
    "enable_support": "0",
    "brim_type": "no_brim",
}

# Plate 1: Field-validated watertight Suiban Tray (6 walls, 6 bottom, 5 top, 10% Gyroid, NO ironing, fast 150 mm/s!)
WATERTIGHT_SLATE = {
    "enable_support": "0",
    "wall_loops": "6",
    "bottom_shell_layers": "6",
    "top_shell_layers": "5",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "10%",
    "ironing_type": "no_ironing",
    "outer_wall_speed": "150",
    "fuzzy_skin": "none",
}

# Plate 1: Hidden thin-walled capillary baskets (1.3-1.7 mm walls -> already solid at 2 loops, full A1 200 mm/s speed!)
LEAN_BASKET = {
    "enable_support": "0",
    "wall_loops": "2",
    "bottom_shell_layers": "3",
    "top_shell_layers": "3",
    "sparse_infill_pattern": "grid",
    "sparse_infill_density": "5%",
    "outer_wall_speed": "200",
    "fuzzy_skin": "none",
}

# Plate 2: Submerged zero-load plinth (2 walls, 5% Gyroid, 150 mm/s, Fuzzy Skin Contour 0.12/0.35 mm)
LEAN_BRICK_PLINTH = {
    "enable_support": "0",
    "wall_loops": "2",
    "bottom_shell_layers": "3",
    "top_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "5%",
    "outer_wall_speed": "150",
    "fuzzy_skin": "contour",
    "fuzzy_skin_thickness": "0.12",
    "fuzzy_skin_point_distance": "0.35",
    "fuzzy_skin_first_layer": "0",
}

# Plate 2: Small-footprint tall upper brick cores (34.2 mm² base -> keep 4 mm outer brim, 2 walls, 5% infill)
LEAN_BRICK_CORE = {
    "enable_support": "0",
    "wall_loops": "2",
    "bottom_shell_layers": "3",
    "top_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "5%",
    "outer_wall_speed": "120",
    "brim_type": "outer_only",
    "brim_width": "4.0",
    "fuzzy_skin": "contour",
    "fuzzy_skin_thickness": "0.12",
    "fuzzy_skin_point_distance": "0.35",
    "fuzzy_skin_first_layer": "0",
}

# Plate 3: Hero sculpted travertine shell & inner arcade (2 walls, 8% Gyroid, 120 mm/s, crisp 0.10 mm Fuzzy Skin)
LEAN_HERO_TRAVERTINE = {
    "enable_support": "0",
    "wall_loops": "2",
    "bottom_shell_layers": "3",
    "top_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "8%",
    "outer_wall_speed": "120",
    "fuzzy_skin": "contour",
    "fuzzy_skin_thickness": "0.10",
    "fuzzy_skin_point_distance": "0.35",
    "fuzzy_skin_first_layer": "0",
}

# Plate 3: Foreground shattered colonnade (2 walls, 5% Gyroid, 140 mm/s, 0.12 mm Fuzzy Skin)
LEAN_FRONT_COLONNADE = {
    "enable_support": "0",
    "wall_loops": "2",
    "bottom_shell_layers": "3",
    "top_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "5%",
    "outer_wall_speed": "140",
    "fuzzy_skin": "contour",
    "fuzzy_skin_thickness": "0.12",
    "fuzzy_skin_point_distance": "0.35",
    "fuzzy_skin_first_layer": "0",
}

FILAMENTS = [
    {"id": 1, "name": "Matte Charcoal Basalt PETG/PLA (Shared Watertight Suiban Tray & 3 Capillary Baskets)", "hex": "#2B2E33"},
    {"id": 2, "name": "Aged Terracotta / Roman Red Brick Matte PLA (Arena Plinth, Brick Flanks & Upper Brick Cores)", "hex": "#9C523E"},
    {"id": 3, "name": "Weathered Roman Travertine / Marble Matte PLA (Outer Shell, Inner Arcade & Shattered Front Colonnade)", "hex": "#D8CCB8"},
]

PART_SPECS = [
    # Plate 1: Charcoal Basalt (0 supports, NO Fuzzy Skin! Delete Suiban_Slate_Tray if reusing your SKU 01 tray!)
    {"name": "Suiban_Slate_Tray",         "stl": "suiban_slate_tray.stl",         "extruder": 1, "overrides": WATERTIGHT_SLATE},
    {"name": "Arena_Moss_Basket",         "stl": "arena_moss_basket.stl",         "extruder": 1, "overrides": LEAN_BASKET},
    {"name": "Gallery_Basket_Left",       "stl": "gallery_basket_left.stl",       "extruder": 1, "overrides": LEAN_BASKET},
    {"name": "Gallery_Basket_Right",      "stl": "gallery_basket_right.stl",      "extruder": 1, "overrides": LEAN_BASKET},
    # Plate 2: Aged Terracotta / Roman Red Brick (0.20-0.24 mm, 2 walls, 5% Gyroid, Fuzzy 0.12/0.35 mm — verify manually!)
    {"name": "Colosseum_Arena_Plinth",    "stl": "colosseum_arena_plinth.stl",    "extruder": 2, "overrides": LEAN_BRICK_PLINTH},
    {"name": "Brick_Core_Left_Upper",     "stl": "brick_core_left_upper.stl",     "extruder": 2, "overrides": LEAN_BRICK_CORE},
    {"name": "Brick_Core_Right_Upper",    "stl": "brick_core_right_upper.stl",    "extruder": 2, "overrides": LEAN_BRICK_CORE},
    # Plate 3: Weathered Roman Travertine / Marble (0.20 mm, 2 walls, 5-8% Gyroid, Fuzzy 0.10-0.12/0.35 mm — verify manually!)
    {"name": "Colosseum_Outer_Shell",     "stl": "colosseum_outer_shell.stl",     "extruder": 3, "overrides": LEAN_HERO_TRAVERTINE},
    {"name": "Colosseum_Inner_Arcade",    "stl": "colosseum_inner_arcade.stl",    "extruder": 3, "overrides": LEAN_HERO_TRAVERTINE},
    {"name": "Shattered_Front_Colonnade", "stl": "shattered_front_colonnade.stl", "extruder": 3, "overrides": LEAN_FRONT_COLONNADE},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_BasaltSlate_SuibanTray_and_3Baskets",
        "short_title": "Plate 1: Shared Tray & 3 Baskets",
        "subtitle": "0.20mm | Tray: 6w/10% No-Iron 150mm/s | Baskets: 2w/5% 200mm/s | NO Fuzzy",
        "auto_items": ["Suiban_Slate_Tray", "Arena_Moss_Basket", "Gallery_Basket_Left", "Gallery_Basket_Right"],
        "gap_mm": 11.0,
    },
    {
        "plate_id": 2,
        "name": "P2_RomanBrick_Plinth_and_UpperCores",
        "short_title": "Plate 2: Roman Brick Plinth & Cores",
        "subtitle": "0.20-0.24mm | 2w/5% Gyroid | 120-150mm/s | 4mm Brim Cores | Fuzzy 0.12/0.35",
        "auto_items": ["Colosseum_Arena_Plinth", "Brick_Core_Left_Upper", "Brick_Core_Right_Upper"],
        "gap_mm": 18.0,
    },
    {
        "plate_id": 3,
        "name": "P3_RomanTravertine_Shell_Arcade_FrontRuin",
        "short_title": "Plate 3: Travertine Colosseum Stonework",
        "subtitle": "0.20mm | 2w/5-8% Gyroid | 120-140mm/s | Fuzzy 0.10-0.12/0.35 | 0 Supports",
        "auto_items": ["Colosseum_Outer_Shell", "Colosseum_Inner_Arcade", "Shattered_Front_Colonnade"],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="vanashila.sku02.colosseum.v3.lean",
        title="VanaShila SKU 02 — Colosseum v3.0 (Lean Fast Bambu A1 Profile)",
        subtitle="3 Zero-AMS Plates | 10 Watertight Parts | ~115-125g PLA | 4-Wick Funnels | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PARTS_DIR,
        out_3mf=os.path.join(SKU_DIR, "colosseum_a1_plates.3mf"),
        out_sheet=os.path.join(SKU_DIR, "previews", "a1_3mf_plates_sheet.png"),
        project_settings_overrides=LEAN_PROJECT_DEFAULTS,
    )


if __name__ == "__main__":
    main()
