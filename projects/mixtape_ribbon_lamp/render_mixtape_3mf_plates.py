#!/usr/bin/env python3
"""Render contact sheet `previews/mixtape_3mf_plates_sheet.png` from all verified `.3mf` plate thumbnails."""

import os
import zipfile
import io
from PIL import Image, ImageDraw, ImageFont

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
PREV_DIR = os.path.join(PROJ_DIR, "previews")


def main():
    os.makedirs(PREV_DIR, exist_ok=True)
    archives = [
        ("Factory P1", os.path.join(PROJ_DIR, "mixtape_a1_production_plates.3mf"), 1),
        ("Factory P2", os.path.join(PROJ_DIR, "mixtape_a1_production_plates.3mf"), 2),
        ("Factory P3", os.path.join(PROJ_DIR, "mixtape_a1_production_plates.3mf"), 3),
        ("Factory P4", os.path.join(PROJ_DIR, "mixtape_a1_production_plates.3mf"), 4),
        ("Factory P5", os.path.join(PROJ_DIR, "mixtape_a1_production_plates.3mf"), 5),
        ("Factory P6", os.path.join(PROJ_DIR, "mixtape_a1_production_plates.3mf"), 6),
        ("Express ByObj", os.path.join(PROJ_DIR, "mixtape_a1_express_byobject.3mf"), 1),
        ("Orders 36-Up", os.path.join(PROJ_DIR, "orders", "mixtape_custom_orders.3mf"), 1),
    ]
    cols, rows = 4, 2
    tile = 384
    pad = 24
    hdr = 44
    w = cols * tile + (cols + 1) * pad
    h = hdr + rows * (tile + 32) + (rows + 1) * pad
    sheet = Image.new("RGB", (w, h), (22, 24, 29))
    draw = ImageDraw.Draw(sheet)
    try:
        fn_h = ImageFont.load_default(size=18)
        fn_l = ImageFont.load_default(size=14)
    except TypeError:
        fn_h = ImageFont.load_default()
        fn_l = ImageFont.load_default()
    draw.rectangle([0, 0, w - 1, hdr], fill=(42, 46, 52))
    draw.text((24, 12), "MIXTAPE RIBBON LAMP (NODE 257) | BAMBU LAB A1 .3MF PLATES (3 SPOOLS, ZERO BRIM, 5-WAY PARITY)", fill=(242, 234, 216), font=fn_h)

    for idx, (label, path, pid) in enumerate(archives):
        c, r = idx % cols, idx // cols
        x0 = pad + c * (tile + pad)
        y0 = hdr + pad + r * (tile + 32 + pad)
        with zipfile.ZipFile(path, "r") as zf:
            png_bytes = zf.read(f"Metadata/plate_{pid}.png")
        tile_im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        sheet.paste(tile_im, (x0, y0))
        draw.rectangle([x0 - 1, y0 - 1, x0 + tile, y0 + tile], outline=(88, 94, 102), width=1)
        draw.text((x0, y0 + tile + 6), f"{label}: {os.path.basename(path)} #P{pid}", fill=(210, 214, 220), font=fn_l)

    out_png = os.path.join(PREV_DIR, "mixtape_3mf_plates_sheet.png")
    sheet.save(out_png, format="PNG")
    print("WROTE:", out_png)


if __name__ == "__main__":
    main()
