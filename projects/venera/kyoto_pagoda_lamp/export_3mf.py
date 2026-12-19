#!/usr/bin/env python3
"""Export native editable Bambu Lab A1 4-plate `.3mf` projects for Kyoto 5-Tier Pagoda v3.1 (Venera #02).

Supports BOTH hot-swappable editions on the exact same pagoda body (`--variant spire|lampshade|both`):
  1. Spire Edition (`kyoto_pagoda_a1_plates.3mf`) — crowned with Openwork 9-Ring Sorin Bronze Spire
  2. Lampshade Edition (`kyoto_pagoda_lampshade_a1_plates.3mf`) — swaps ONLY Sorin Spire on Plate 2
     for Option A Combo Universal `Pagoda_Lamp_Neck` (M10 brass lamp-rod bore + Ø39.8 mm tealight/puck well
     + 3× spider-wire notches for real oatmeal linen/Washi shades!)

Authentic 3-Tone + Warm Ivory Single-Nozzle (`0.40 mm`, Zero AMS, Zero Supports — 38 Printed Instances, 0 Loose Pins!):
  - Plate 1 (0.40 mm, 0.12 mm HQ + Arachne): Dark Walnut / Roasted Cedar PLA —
      Gallery Walnut Plinth (6.8 mm braided-cord rear slot) + 5 Detailed Shoji Timber Stories
  - Plate 2 (0.40 mm, 0.08 mm Extra Fine + Arachne): Matte Charcoal / Antique Bronze PLA —
      5 UPRIGHT True-Sori Kawara Roofs (v3.1 <=58.8° OH margin, universal Roof 5 4-lug + Ø10.8 mm M10 conduit!)
      + Openwork 9-Ring Sorin Spire (OR Option A Combo Lamp Neck) + 24x Futaku Wind-Bells
  - Plate 3 (0.40 mm, 0.12 mm HQ + Arachne): Kyoto Granite / Matte Stone PLA —
      3-Tier Molded Kidan Foundation w/ Running-Bond Ashlar Masonry, 5-Step Stairs & Proud Rear (+Y) Maker's Mark
  - Plate 4 (0.40 mm, 0.16 mm + 5 mm Outer Brim): Warm Ivory / Bone White PLA —
      Continuous 1.26 mm 32-Flute Tapered Shoji Diffuser Core (open center passes braided lamp cord invisibly!)

Run via:
  python3 projects/venera/kyoto_pagoda_lamp/export_3mf.py --variant both
"""

import argparse
import os
import sys

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))


def _find_tools_dir(start_dir: str) -> str:
    cur = start_dir
    for _ in range(6):
        cand = os.path.join(cur, "tools")
        if os.path.isdir(cand):
            return cand
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(os.path.join(start_dir, "..", "..", "..", "tools"))


TOOLS_DIR = _find_tools_dir(PROJ_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import pack_bambu_3mf

PLINTH_HEAVY_04 = {
    "enable_support": "0",
    "wall_loops": "4",
    "bottom_shell_layers": "5",
    "top_shell_layers": "5",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "ironing_type": "top",
    "outer_wall_speed": "55",
}

TIMBER_STORY_04 = {
    "enable_support": "0",
    "wall_loops": "3",
    "bottom_shell_layers": "5",
    "top_shell_layers": "5",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "outer_wall_speed": "45",
    "wall_generator": "arachne",
    "wall_infill_order": "inner wall/outer wall/infill",
    "seam_position": "back",
}

# Plate 2: 0.08 mm Extra Fine + Inner/Outer + Arachne for UPRIGHT True-Sori Roofs w/ Kudari-mune ridges & Onigawara!
ROOF_008_FINE = {
    "enable_support": "0",
    "layer_height": "0.08",
    "wall_loops": "3",
    "bottom_shell_layers": "6",
    "top_shell_layers": "8",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "outer_wall_speed": "40",
    "overhang_2_4_speed": "25",
    "overhang_3_4_speed": "20",
    "wall_generator": "arachne",
    "wall_infill_order": "inner wall/outer wall/infill",
    "seam_position": "back",
}

SORIN_008_FINE = {
    "enable_support": "0",
    "layer_height": "0.08",
    "wall_loops": "4",
    "bottom_shell_layers": "6",
    "top_shell_layers": "8",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "100%",
    "outer_wall_speed": "30",
    "wall_generator": "arachne",
    "wall_infill_order": "inner wall/outer wall/infill",
    "seam_position": "back",
}

LAMP_NECK_008_FINE = {
    "enable_support": "0",
    "layer_height": "0.08",
    "wall_loops": "4",
    "bottom_shell_layers": "6",
    "top_shell_layers": "8",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "outer_wall_speed": "35",
    "wall_generator": "arachne",
    "wall_infill_order": "inner wall/outer wall/infill",
    "seam_position": "back",
}

BELL_008_FINE = {
    "enable_support": "0",
    "layer_height": "0.08",
    "wall_loops": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "100%",
    "outer_wall_speed": "25",
    "wall_generator": "arachne",
}

STONE_BASE_04 = {
    "enable_support": "0",
    "wall_loops": "3",
    "bottom_shell_layers": "5",
    "top_shell_layers": "5",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "outer_wall_speed": "45",
    "wall_generator": "arachne",
    "wall_infill_order": "inner wall/outer wall/infill",
    "seam_position": "back",
}

DIFFUSER_CORE_04 = {
    "enable_support": "0",
    "wall_loops": "3",
    "bottom_shell_layers": "4",
    "top_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "100%",
    "outer_wall_speed": "45",
    "seam_position": "aligned",
    "brim_type": "outer_only",
    "brim_width": "5",
}

FILAMENTS = [
    {"id": 1, "name": "Dark Walnut / Roasted Cedar Matte PLA (Plinth & 5 Timber Stories — Integral Lugs, 0 Pins)", "hex": "#5C351A"},
    {"id": 2, "name": "Matte Charcoal / Antique Bronze PLA (5 Upright Sori Roofs, Openwork Sorin & 24x Wind-Bells)", "hex": "#2B2724"},
    {"id": 3, "name": "Kyoto Granite / Matte Stone Grey PLA (3-Tier Kidan Base w/ 5 Stairs & Rear Maker Mark)", "hex": "#A69E8E"},
    {"id": 4, "name": "Warm Ivory / Matte Bone White PLA (Continuous 1.26 mm 32-Flute Shoji Diffuser Core)", "hex": "#F5ECD8"},
]


def export_variant(variant: str) -> None:
    is_shade = (variant == "lampshade")
    parts_dir = os.path.join(PROJ_DIR, "parts")
    previews_dir = os.path.join(PROJ_DIR, "previews_lampshade" if is_shade else "previews")
    os.makedirs(previews_dir, exist_ok=True)

    filaments = list(FILAMENTS)
    if is_shade:
        filaments[1] = {
            "id": 2,
            "name": "Matte Charcoal / Antique Bronze PLA (5 Upright Sori Roofs, Combo Lamp Neck & 24x Wind-Bells)",
            "hex": "#2B2724",
        }

    part_specs = [
        # Plate 1: Plinth + 5 Shoji Timber Stories (ZERO loose lug pins!)
        {"name": "Pagoda_Plinth_Base", "stl": "pagoda_plinth_base.stl", "extruder": 1, "overrides": PLINTH_HEAVY_04},
        {"name": "Pagoda_Story_1",     "stl": "pagoda_story_1.stl",     "extruder": 1, "overrides": TIMBER_STORY_04},
        {"name": "Pagoda_Story_2",     "stl": "pagoda_story_2.stl",     "extruder": 1, "overrides": TIMBER_STORY_04},
        {"name": "Pagoda_Story_3",     "stl": "pagoda_story_3.stl",     "extruder": 1, "overrides": TIMBER_STORY_04},
        {"name": "Pagoda_Story_4",     "stl": "pagoda_story_4.stl",     "extruder": 1, "overrides": TIMBER_STORY_04},
        {"name": "Pagoda_Story_5",     "stl": "pagoda_story_5.stl",     "extruder": 1, "overrides": TIMBER_STORY_04},
    ]

    # Plate 2 (0.08 mm Extra Fine): 5 UPRIGHT True-Sori Roofs + Top Crown (Sorin OR Combo Lamp Neck) + 24x Wind-Bells!
    roof_names = []
    for k in range(1, 6):
        rname = f"Pagoda_Roof_{k}"
        roof_names.append(rname)
        part_specs.append({"name": rname, "stl": f"pagoda_roof_{k}.stl", "extruder": 2, "overrides": ROOF_008_FINE})

    if is_shade:
        crown_name = "Pagoda_Lamp_Neck"
        part_specs.append({"name": crown_name, "stl": "pagoda_lamp_neck.stl", "extruder": 2, "overrides": LAMP_NECK_008_FINE})
    else:
        crown_name = "Pagoda_Sorin_Spire"
        part_specs.append({"name": crown_name, "stl": "pagoda_sorin_spire.stl", "extruder": 2, "overrides": SORIN_008_FINE})

    bell_names = []
    for k in range(1, 25):  # 20 installed + 4 spares!
        bname = f"Pagoda_Wind_Bell_{k:02d}"
        bell_names.append(bname)
        part_specs.append({"name": bname, "stl": "pagoda_wind_bell.stl", "extruder": 2, "overrides": BELL_008_FINE})

    # Plate 3: 3-Tier Kyoto Granite Kidan Base w/ 5-Step Stairs & Rear Maker's Mark
    part_specs.append({"name": "Pagoda_Stone_Base", "stl": "pagoda_stone_base.stl", "extruder": 3, "overrides": STONE_BASE_04})

    # Plate 4: Continuous 32-Flute Tapered Shoji Diffuser Core (Warm Ivory PLA)
    part_specs.append({"name": "Pagoda_Diffuser_Core", "stl": "pagoda_diffuser_core.stl", "extruder": 4, "overrides": DIFFUSER_CORE_04})

    p2_name = (
        "P2_04mm_008ExtraFine_5UprightSoriRoofs_LampNeck_24Bells"
        if is_shade else
        "P2_04mm_008ExtraFine_5UprightSoriRoofs_Sorin_24Bells"
    )
    p2_short = (
        "Plate 2 (0.08 Fine): 5 Sori Roofs, Combo Lamp Neck & 24x Bells"
        if is_shade else
        "Plate 2 (0.08 Fine): 5 Upright Sori Roofs, Sorin & 24x Bells"
    )
    p2_sub = (
        "Charcoal/Bronze | M10 + Tealight Lotus Neck + 20+4 Bells | 0 Supp"
        if is_shade else
        "Charcoal/Bronze | Kudari-mune Ridges + 20+4 Bells | 0 Supp"
    )

    # Clean balanced explicit Plate 2 layout (>= 10.8 mm edge margin, >= 7.3 mm inter-part gap on BOTH editions!):
    #   Row 1 (top): Roof 1 + Roof 2 + 12 Wind-Bells (2x6 vertical grid on right)
    #   Row 2 (mid): Roof 3 + Roof 4 + Roof 5
    #   Row 3 (bot): 12 Wind-Bells (2x6 horizontal grid under Roof 3/4) + Crown (Sorin OR LampNeck) under Roof 5
    p2_items = [
        ("Pagoda_Roof_1",  63.0, 196.0),
        ("Pagoda_Roof_2", 164.0, 196.0),
        ("Pagoda_Roof_3",  52.0, 100.0),
        ("Pagoda_Roof_4", 134.0, 100.0),
        ("Pagoda_Roof_5", 208.5, 100.0),
        (crown_name,      208.5,  35.0),
    ]
    # First 12 Wind-Bells in 2x6 vertical columns to the right of Roof 2
    for bi in range(12):
        col = bi // 6
        row = bi % 6
        bx = 222.0 + col * 14.0
        by = 158.0 + row * 14.0
        p2_items.append((bell_names[bi], bx, by))
    # Remaining 12 Wind-Bells in 2x6 horizontal rows below Roof 3 & Roof 4
    for bi in range(12):
        row = bi // 6
        col = bi % 6
        bx = 34.0 + col * 20.0
        by = 22.0 + row * 16.0
        p2_items.append((bell_names[12 + bi], bx, by))

    plates = [
        {
            "plate_id": 1,
            "name": "P1_04mm_012HQ_Walnut_Plinth_5Stories",
            "short_title": "Plate 1 (0.12 HQ): Plinth & 5 Timber Stories",
            "subtitle": "Walnut/Cedar PLA | Open Koran + Kumiko | Integral Lugs | 0 Pins",
            "auto_items": [
                "Pagoda_Plinth_Base",
                "Pagoda_Story_1", "Pagoda_Story_2", "Pagoda_Story_3", "Pagoda_Story_4", "Pagoda_Story_5",
            ],
            "gap_mm": 8.0,
        },
        {
            "plate_id": 2,
            "name": p2_name,
            "short_title": p2_short,
            "subtitle": p2_sub,
            "items": p2_items,
            "margin_mm": 10.0,
            "gap_mm": 6.0,
        },
        {
            "plate_id": 3,
            "name": "P3_04mm_012HQ_Granite_Kidan_Stairs_Mark",
            "short_title": "Plate 3 (0.12 HQ): 3-Tier Granite Kidan & 5 Stairs",
            "subtitle": "Kyoto Granite PLA | Running-Bond Ashlar + Rear Mark | 0 Supp",
            "auto_items": ["Pagoda_Stone_Base"],
            "gap_mm": 10.0,
        },
        {
            "plate_id": 4,
            "name": "P4_04mm_016_Ivory_ShojiDiffuserCore",
            "short_title": "Plate 4 (0.16 mm): Tapered Shoji Diffuser Core",
            "subtitle": "Warm Ivory PLA | 3 Walls (1.26 mm) | Aligned Seam | 5 mm Brim",
            "auto_items": ["Pagoda_Diffuser_Core"],
            "gap_mm": 10.0,
        },
    ]

    if is_shade:
        out_3mf = os.path.join(PROJ_DIR, "kyoto_pagoda_lampshade_a1_plates.3mf")
        ns = "venera.kyoto_pagoda_lamp.v3_1.lampshade"
        title = "Venera #02: Kyoto 5-Tier Pagoda v3.1 — Lampshade Edition (Combo Universal Mount)"
        subtitle = "3-Tone + Ivory | Hot-Swappable M10/Tealight Lotus Neck + 5 Sori Roofs + 24x Bells | 0 Supports"
    else:
        out_3mf = os.path.join(PROJ_DIR, "kyoto_pagoda_a1_plates.3mf")
        ns = "venera.kyoto_pagoda_lamp.v3_1.spire"
        title = "Venera #02: Kyoto 5-Tier Pagoda v3.1 — Spire Edition (True-Sori Heritage Lantern)"
        subtitle = "3-Tone + Ivory | Upright Sori Roofs + Kudari-mune Ridges + Universal Roof 5 + 24x Bells | 0 Supports"

    pack_bambu_3mf(
        namespace_tag=ns,
        title=title,
        subtitle=subtitle,
        filaments=filaments,
        part_specs=part_specs,
        plate_defs=plates,
        parts_dir=parts_dir,
        out_3mf=out_3mf,
        out_sheet=os.path.join(previews_dir, "a1_3mf_plates_sheet.png"),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Bambu Lab A1 4-plate 3MFs for Kyoto Pagoda v3.1.")
    parser.add_argument("--variant", choices=["spire", "lampshade", "both"], default="both")
    args = parser.parse_args()
    for var in (["spire", "lampshade"] if args.variant == "both" else [args.variant]):
        export_variant(var)


if __name__ == "__main__":
    main()
