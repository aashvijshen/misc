#!/usr/bin/env python3
"""Build the single-sided A6 blank gift note card and 4-up A4 print sheet
for the Baby Elephant Artist Easel (`elephant_easel_26`).

Outputs (written to the same directory as this script):
  - elephant_easel_note_single_a6.pdf   (105 x 148 mm print-ready single card)
  - elephant_easel_note_a4_4up.pdf      (210 x 297 mm A4 4-up sheet with trim marks)
  - elephant_easel_note_preview.png     (300 DPI rasterized preview of the A6 PDF)
  - elephant_easel_note_a4_preview.png  (180 DPI rasterized preview of the A4 PDF)
"""

from __future__ import annotations

import base64
import io
import math
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
ILLUST_PATH = HERE / "illustration_watercolor.png"
MAKER_LOGO_PATH = REPO_ROOT / "tools" / "maker_logo.svg"

# Physical dimensions (mm)
A6_W_MM = 105.0
A6_H_MM = 148.0
A4_W_MM = 210.0
A4_H_MM = 297.0

DPI = 300
MM_TO_PX = DPI / 25.4


def extract_seamless_linen_canvas(img_rgb: np.ndarray, canvas_w: int, canvas_h: int) -> np.ndarray:
    """Build a full-card seamless woven-linen canvas directly from the wide,
    completely unpainted top margin of the illustration (x in [30..1170], y in [4..132])
    so there are zero horizontal tile repeats across the wide blank writing area.
    """
    # Verified clean unpainted top margin: 1140 px wide x 128 px tall
    band = img_rgb[4:132, 30:1170].astype(np.float32)

    # Flatten slow global drift across the 1140x128 ribbon while preserving crisp warp/weft grain
    global_mean = band.mean(axis=(0, 1), keepdims=True)
    band_img = Image.fromarray(np.clip(band, 0, 255).astype(np.uint8))
    low_freq = np.array(band_img.filter(ImageFilter.GaussianBlur(24)), dtype=np.float32)
    band = band - low_freq + global_mean

    # Toroidal raised-cosine crossfade horizontally (only ~1 seam far off near card edge)
    # and vertically so vertical stacking is completely seamless.
    blend_x = 48
    tile_w = band.shape[1] - blend_x  # 1092 px wide (nearly full 1240 px A6 width!)
    tx = np.linspace(0.0, 1.0, blend_x, dtype=np.float32)
    wx = 0.5 - 0.5 * np.cos(np.pi * tx)
    h_tile = band[:, :tile_w].copy()
    h_tile[:, :blend_x] = (
        band[:, :blend_x] * wx[None, :, None]
        + band[:, tile_w : tile_w + blend_x] * (1.0 - wx[None, :, None])
    )

    blend_y = 32
    tile_h = h_tile.shape[0] - blend_y  # 96 px tall
    ty = np.linspace(0.0, 1.0, blend_y, dtype=np.float32)
    wy = 0.5 - 0.5 * np.cos(np.pi * ty)
    tile = h_tile[:tile_h, :].copy()
    tile[:blend_y, :] = (
        h_tile[:blend_y, :] * wy[:, None, None]
        + h_tile[tile_h : tile_h + blend_y, :] * (1.0 - wy[:, None, None])
    )

    # Stack rows with a golden-ratio horizontal roll per band + overlap crossfade so no
    # vertical or horizontal repetition is perceptible anywhere on the blank writing area.
    step_y = tile_h - 24
    out = np.zeros((canvas_h, canvas_w, 3), dtype=np.float32)
    w_sum = np.zeros((canvas_h, canvas_w, 1), dtype=np.float32)

    fade = 24
    row_w = np.ones(tile_h, dtype=np.float32)
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fade, dtype=np.float32))
    row_w[:fade] = ramp
    row_w[-fade:] = ramp[::-1]

    reps_x = math.ceil(canvas_w / tile_w) + 1
    row_idx = 0
    y = -fade // 2
    while y < canvas_h:
        shift = (row_idx * 419) % tile_w
        rolled = np.roll(tile, shift=shift, axis=1)
        if row_idx % 2 == 1:
            rolled = rolled[:, ::-1, :]
        wide_row = np.tile(rolled, (1, reps_x, 1))[:, :canvas_w, :]

        y0 = max(0, y)
        y1 = min(canvas_h, y + tile_h)
        sy0 = y0 - y
        sy1 = sy0 + (y1 - y0)

        w_slice = row_w[sy0:sy1, None, None]
        out[y0:y1] += wide_row[sy0:sy1] * w_slice
        w_sum[y0:y1] += w_slice
        y += step_y
        row_idx += 1

    return out / np.maximum(w_sum, 1e-6)


def build_a6_linen_canvas_with_illustration() -> Image.Image:
    """Compose the full-bleed 300-DPI A6 woven linen canvas with the loose-ink
    watercolor baby-elephant painter seamlessly feathered into the upper half.
    """
    im = Image.open(ILLUST_PATH).convert("RGB")
    arr = np.array(im)

    canvas_w = int(round(A6_W_MM * MM_TO_PX))  # 1240 px
    canvas_h = int(round(A6_H_MM * MM_TO_PX))  # 1748 px

    tiled = extract_seamless_linen_canvas(arr, canvas_w, canvas_h)

    # Ultra-subtle warm stationery corner vignette (~2-3 RGB)
    yy, xx = np.mgrid[0:canvas_h, 0:canvas_w].astype(np.float32)
    nx = (xx / (canvas_w - 1) - 0.5) * 2.0
    ny = (yy / (canvas_h - 1) - 0.5) * 2.0
    rad = np.sqrt(nx * nx + ny * ny)
    vignette = np.clip((rad - 0.65) / 0.85, 0.0, 1.0) ** 2
    tiled[..., 0] -= vignette * 3.0
    tiled[..., 1] -= vignette * 4.0
    tiled[..., 2] -= vignette * 5.5

    # Measured painted bounds: x=[176, 1030], y=[137, 819] (center ~(603, 478)).
    # Crop with clean unpainted linen margin on all sides for invisible cosine feathering.
    cx, cy = 603, 478
    crop_w, crop_h = 960, 760
    x1 = max(0, cx - crop_w // 2)
    y1 = max(0, cy - crop_h // 2)
    x2 = min(im.width, x1 + crop_w)
    y2 = min(im.height, y1 + crop_h)
    crop = im.crop((x1, y1, x2, y2))

    # Scale generously into the upper half of the A6 card:
    # target_w = 83.0 mm -> painted art spans ~73.8 mm wide x 58.9 mm tall.
    target_w = int(round(83.0 * MM_TO_PX))
    target_h = int(round(target_w * crop.height / crop.width))
    crop_resized = crop.resize((target_w, target_h), Image.Resampling.LANCZOS)
    crop_arr = np.array(crop_resized, dtype=np.float32)

    # Smooth cosine alpha feather across outer unpainted linen margins
    fy = np.ones(target_h, dtype=np.float32)
    fx = np.ones(target_w, dtype=np.float32)
    pad_x = int(round(target_w * 0.055))
    pad_y_top = int(round(target_h * 0.055))
    pad_y_bot = int(round(target_h * 0.050))

    ramp_x = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, pad_x, dtype=np.float32))
    fx[:pad_x] = ramp_x
    fx[-pad_x:] = ramp_x[::-1]

    ramp_top = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, pad_y_top, dtype=np.float32))
    ramp_bot = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, pad_y_bot, dtype=np.float32))
    fy[:pad_y_top] = ramp_top
    fy[-pad_y_bot:] = ramp_bot[::-1]

    alpha = (fy[:, None] * fx[None, :])[..., None]

    # Centered horizontally; easel top rests gracefully at ~11.2 mm (below 6.9 mm inner frame),
    # and bottom watercolor wash fades out smoothly around ~70.1 mm.
    paste_x = (canvas_w - target_w) // 2
    paste_y = int(round(7.8 * MM_TO_PX))

    region = tiled[paste_y : paste_y + target_h, paste_x : paste_x + target_w]
    blended = crop_arr * alpha + region * (1.0 - alpha)
    tiled[paste_y : paste_y + target_h, paste_x : paste_x + target_w] = blended

    return Image.fromarray(np.clip(tiled, 0, 255).astype(np.uint8))


def load_maker_logo_svg(color_hex: str = "#4a3728") -> str:
    """Load tools/maker_logo.svg, tighten its viewBox to its true ink bounds,
    and tint it to match the warm sepia ink.
    """
    raw = MAKER_LOGO_PATH.read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml[^>]*\?>\s*", "", raw)
    raw = re.sub(r'\s+width="[^"]*"', "", raw)
    raw = re.sub(r'\s+height="[^"]*"', "", raw)
    raw = raw.replace('viewBox="0 0 1000 440"', 'viewBox="42 38 916 362"')
    raw = raw.replace('fill="#111111"', f'fill="{color_hex}"')
    raw = raw.replace("<svg ", '<svg class="maker-mark" aria-label="Maker mark" ', 1)
    return raw.strip()


def image_to_data_uri(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def card_inner_html(bg_data_uri: str, maker_svg: str) -> str:
    """Return the self-contained HTML markup for one A6 blank gift note card."""
    return f"""
    <div class="card">
      <img class="card-bg" src="{bg_data_uri}" alt="" />

      <!-- Delicate warm-sepia storybook stationery double frame -->
      <svg class="frame-svg" viewBox="0 0 105 148" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <!-- Outer fine hairline (5.5 mm inset so non-borderless printers keep it intact) -->
        <rect x="5.5" y="5.5" width="94" height="137" rx="3.0" ry="3.0"
              fill="none" stroke="#b9a58c" stroke-width="0.32" opacity="0.72" />
        <!-- Inner delicate hairline -->
        <rect x="6.9" y="6.9" width="91.2" height="134.2" rx="2.0" ry="2.0"
              fill="none" stroke="#c8b79f" stroke-width="0.22" opacity="0.58" />
        <!-- Subtle corner dots echoing the beret coral & soft baby-elephant slate -->
        <circle cx="8.6" cy="8.6" r="0.52" fill="#c75b49" opacity="0.55" />
        <circle cx="96.4" cy="8.6" r="0.52" fill="#c75b49" opacity="0.55" />
        <circle cx="8.6" cy="139.4" r="0.52" fill="#7c8f9e" opacity="0.55" />
        <circle cx="96.4" cy="139.4" r="0.52" fill="#7c8f9e" opacity="0.55" />
      </svg>

      <div class="content">
        <!-- Upper window for the seamlessly baked baby-elephant sunset illustration -->
        <div class="hero-spacer"></div>

        <!-- Feather-light divider separating illustration from the open handwritten note space -->
        <div class="divider" aria-hidden="true">
          <span class="rule"></span>
          <svg class="ornament" viewBox="0 0 28 8" xmlns="http://www.w3.org/2000/svg">
            <circle cx="7.5" cy="4" r="0.85" fill="#e0a94c" opacity="0.78"/>
            <circle cx="14" cy="4" r="1.25" fill="#c75b49" opacity="0.82"/>
            <circle cx="20.5" cy="4" r="0.85" fill="#7c8f9e" opacity="0.78"/>
          </svg>
          <span class="rule"></span>
        </div>

        <!-- Generous completely blank woven-linen writing space for a handwritten note -->
        <div class="note-space"></div>

        <!-- Signature footer with maker's mark & Instagram handle -->
        <footer class="card-footer">
          <div class="footer-brand">
            {maker_svg}
            <span class="footer-sep" aria-hidden="true">&middot;</span>
            <span class="ig-wrap">
              <svg class="ig-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                <rect x="2.5" y="2.5" width="19" height="19" rx="5.2" fill="none" stroke="currentColor" stroke-width="1.9"/>
                <circle cx="12" cy="12" r="4.3" fill="none" stroke="currentColor" stroke-width="1.9"/>
                <circle cx="17.5" cy="6.6" r="1.2" fill="currentColor"/>
              </svg>
              <span class="ig-handle">@shvijshenai</span>
            </span>
          </div>
        </footer>
      </div>
    </div>
    """


BASE_CSS = """
  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }

  html, body {
    background: #f8f4e5;
    color: #3a291e;
    font-family: 'Quicksand', 'Lato', 'Noto Sans', sans-serif;
  }

  .card {
    position: relative;
    width: 105mm;
    height: 148mm;
    overflow: hidden;
    background: #f8f4e5;
  }

  .card-bg {
    position: absolute;
    inset: 0;
    width: 105mm;
    height: 148mm;
    object-fit: cover;
    display: block;
    z-index: 0;
  }

  .frame-svg {
    position: absolute;
    inset: 0;
    width: 105mm;
    height: 148mm;
    z-index: 1;
    pointer-events: none;
  }

  .content {
    position: relative;
    z-index: 2;
    width: 105mm;
    height: 148mm;
    padding: 8.5mm 10.2mm 9.4mm 10.2mm;
    display: flex;
    flex-direction: column;
  }

  /* Clear vertical window for the seamlessly baked hero watercolor illustration */
  .hero-spacer {
    height: 64.5mm;
    flex-shrink: 0;
  }

  /* Subtle painterly three-dot divider (gold, coral beret, elephant slate) */
  .divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 2.0mm;
    margin-top: 0.4mm;
  }

  .divider .rule {
    height: 0.24mm;
    width: 24mm;
    background: linear-gradient(90deg, rgba(162, 138, 110, 0.05), rgba(162, 138, 110, 0.55), rgba(162, 138, 110, 0.05));
  }

  .divider .ornament {
    width: 7.4mm;
    height: 2.2mm;
    flex-shrink: 0;
  }

  /* Completely blank open writing area */
  .note-space {
    flex: 1;
  }

  /* Footer with maker logo + Instagram */
  .card-footer {
    margin-top: auto;
    padding-top: 1.8mm;
    border-top: 0.22mm solid rgba(168, 145, 118, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .footer-brand {
    display: inline-flex;
    align-items: center;
    gap: 2.5mm;
    color: #4a3728;
  }

  .maker-mark {
    height: 3.6mm;
    width: auto;
    display: block;
    opacity: 0.88;
  }

  .footer-sep {
    font-size: 8.5pt;
    color: #a68e74;
    line-height: 1;
  }

  .ig-wrap {
    display: inline-flex;
    align-items: center;
    gap: 1.1mm;
  }

  .ig-icon {
    width: 2.9mm;
    height: 2.9mm;
    color: #6b5340;
    display: block;
  }

  .ig-handle {
    font-family: 'Quicksand', 'Lato', sans-serif;
    font-size: 6.9pt;
    font-weight: 600;
    letter-spacing: 0.02em;
    color: #4a3728;
  }
"""


def build_single_a6_html(bg_data_uri: str, maker_svg: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  @page {{
    size: 105mm 148mm;
    margin: 0;
  }}
  {BASE_CSS}
  body {{
    width: 105mm;
    height: 148mm;
    overflow: hidden;
  }}
</style>
</head>
<body>
  {card_inner_html(bg_data_uri, maker_svg)}
</body>
</html>
"""


def build_a4_4up_html(bg_data_uri: str, maker_svg: str) -> str:
    card_html = card_inner_html(bg_data_uri, maker_svg)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  @page {{
    size: 210mm 297mm;
    margin: 0;
  }}
  {BASE_CSS}
  body {{
    width: 210mm;
    height: 297mm;
    overflow: hidden;
    background: #f8f4e5;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .sheet {{
    position: relative;
    width: 210mm;
    height: 297mm;
    background: #f8f4e5;
  }}
  .grid {{
    position: absolute;
    top: 0.5mm;
    left: 0;
    width: 210mm;
    height: 296mm;
    display: grid;
    grid-template-columns: 105mm 105mm;
    grid-template-rows: 148mm 148mm;
  }}
  .cut-guides {{
    position: absolute;
    inset: 0;
    width: 210mm;
    height: 297mm;
    z-index: 10;
    pointer-events: none;
  }}
</style>
</head>
<body>
  <div class="sheet">
    <div class="grid">
      {card_html}
      {card_html}
      {card_html}
      {card_html}
    </div>
    <svg class="cut-guides" viewBox="0 0 210 297" xmlns="http://www.w3.org/2000/svg">
      <!-- Vertical center cut ticks (x = 105 mm) -->
      <line x1="105" y1="0" x2="105" y2="4.2" stroke="#9e8c76" stroke-width="0.24" />
      <line x1="105" y1="145.5" x2="105" y2="151.5" stroke="#9e8c76" stroke-width="0.24" />
      <line x1="105" y1="292.8" x2="105" y2="297" stroke="#9e8c76" stroke-width="0.24" />
      <!-- Horizontal center cut ticks (y = 148.5 mm) -->
      <line x1="0" y1="148.5" x2="4.2" y2="148.5" stroke="#9e8c76" stroke-width="0.24" />
      <line x1="102" y1="148.5" x2="108" y2="148.5" stroke="#9e8c76" stroke-width="0.24" />
      <line x1="205.8" y1="148.5" x2="210" y2="148.5" stroke="#9e8c76" stroke-width="0.24" />
    </svg>
  </div>
</body>
</html>
"""


def render_html_to_pdf(html_text: str, out_pdf: Path) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(html_text)
        tmp_path = Path(tmp.name)
    try:
        cmd = [
            "/usr/bin/google-chrome",
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={out_pdf}",
            tmp_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not out_pdf.exists():
            raise RuntimeError(f"Chrome PDF export failed ({res.returncode}): {res.stderr}")
    finally:
        tmp_path.unlink(missing_ok=True)


def rasterize_pdf(pdf_path: Path, out_png: Path, dpi: int) -> None:
    prefix = out_png.with_suffix("")
    subprocess.run(
        ["/usr/bin/pdftoppm", "-png", "-singlefile", "-r", str(dpi), str(pdf_path), str(prefix)],
        check=True,
    )


def main() -> None:
    print("Building seamless 300-DPI linen canvas with watercolor baby elephant artist...")
    canvas_img = build_a6_linen_canvas_with_illustration()
    bg_uri = image_to_data_uri(canvas_img)
    maker_svg = load_maker_logo_svg("#4a3728")

    single_pdf = HERE / "elephant_easel_note_single_a6.pdf"
    sheet_pdf = HERE / "elephant_easel_note_a4_4up.pdf"
    single_png = HERE / "elephant_easel_note_preview.png"
    sheet_png = HERE / "elephant_easel_note_a4_preview.png"

    print("Rendering single A6 PDF...")
    render_html_to_pdf(build_single_a6_html(bg_uri, maker_svg), single_pdf)

    print("Rendering 4-up A4 print sheet PDF...")
    render_html_to_pdf(build_a4_4up_html(bg_uri, maker_svg), sheet_pdf)

    print("Rasterizing PDFs for visual verification...")
    rasterize_pdf(single_pdf, single_png, dpi=300)
    rasterize_pdf(sheet_pdf, sheet_png, dpi=180)

    for p in (single_pdf, sheet_pdf):
        info = subprocess.run(["/usr/bin/pdfinfo", str(p)], capture_output=True, text=True, check=True).stdout
        size_line = [ln for ln in info.splitlines() if ln.startswith(("Pages:", "Page size:"))]
        print(f"  {p.name}: " + " | ".join(size_line))

    print("Done! Generated:")
    for p in (single_pdf, sheet_pdf, single_png, sheet_png):
        print(f"  - {p} ({p.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
