#!/usr/bin/env python3
"""Build the single-sided A6 customer care note and 4-up A4 print sheet
for the Sleepy Frog & Toadstool Lamp (`frog_mushroom_lamp`).

Outputs (written to the same directory as this script):
  - frog_lamp_note_single_a6.pdf   (105 x 148 mm print-ready single card)
  - frog_lamp_note_a4_4up.pdf      (210 x 297 mm A4 4-up sheet with trim marks)
  - frog_lamp_note_preview.png     (300 DPI rasterized preview of the A6 PDF)
  - frog_lamp_note_a4_preview.png  (180 DPI rasterized preview of the A4 PDF)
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


def extract_seamless_linen_tile(img_rgb: np.ndarray, tile_size: int = 192, blend: int = 44) -> np.ndarray:
    """Extract a seamless woven-linen texture tile directly from the unpainted
    right margin of the watercolor illustration so the weave pitch, contrast,
    and warm cream tone match the illustration 100% seamlessly.
    """
    # Clean unpainted right margin verified to have zero ink/paint: x in [960..1185], y in [40..856]
    strip = img_rgb[40:856, 960:1185].astype(np.float32)

    # Take a square source patch larger than tile_size by `blend` so we can
    # crossfade opposite edges into a torus with zero seams.
    src_h = tile_size + blend
    src_w = tile_size + blend
    assert strip.shape[0] >= src_h and strip.shape[1] >= src_w

    # Center vertically in the margin strip
    y0 = (strip.shape[0] - src_h) // 2
    x0 = (strip.shape[1] - src_w) // 2
    patch = strip[y0 : y0 + src_h, x0 : x0 + src_w].copy()

    # Flatten any very slow global illumination drift inside the patch while
    # preserving the crisp warp/weft linen threads.
    global_mean = patch.mean(axis=(0, 1), keepdims=True)
    patch_img = Image.fromarray(np.clip(patch, 0, 255).astype(np.uint8))
    low_freq = np.array(patch_img.filter(ImageFilter.GaussianBlur(28)), dtype=np.float32)
    patch = patch - low_freq + global_mean

    # Raised-cosine crossfade horizontally
    t = np.linspace(0.0, 1.0, blend, dtype=np.float32)
    w = 0.5 - 0.5 * np.cos(np.pi * t)  # 0 -> 1 smoothly

    h_blend = patch[:, :tile_size].copy()
    h_blend[:, :blend] = (
        patch[:, :blend] * w[None, :, None]
        + patch[:, tile_size : tile_size + blend] * (1.0 - w[None, :, None])
    )

    # Raised-cosine crossfade vertically
    tile = h_blend[:tile_size, :].copy()
    tile[:blend, :] = (
        h_blend[:blend, :] * w[:, None, None]
        + h_blend[tile_size : tile_size + blend, :] * (1.0 - w[:, None, None])
    )

    return np.clip(tile, 0, 255).astype(np.uint8)


def build_a6_linen_canvas_with_illustration() -> Image.Image:
    """Compose the full-bleed 300-DPI A6 linen canvas with the loose-ink
    watercolor frog-mushroom lamp seamlessly feathered into the upper half.
    """
    im = Image.open(ILLUST_PATH).convert("RGB")
    arr = np.array(im)

    tile = extract_seamless_linen_tile(arr, tile_size=180, blend=42)

    canvas_w = int(round(A6_W_MM * MM_TO_PX))  # 1240 px
    canvas_h = int(round(A6_H_MM * MM_TO_PX))  # 1748 px

    # Tile seamlessly across the full A6 canvas
    reps_y = math.ceil(canvas_h / tile.shape[0])
    reps_x = math.ceil(canvas_w / tile.shape[1])
    tiled = np.tile(tile, (reps_y, reps_x, 1))[:canvas_h, :canvas_w].astype(np.float32)

    # Add an ultra-subtle warm stationery vignette (imperceptible edge warmth, ~2-3 RGB)
    yy, xx = np.mgrid[0:canvas_h, 0:canvas_w].astype(np.float32)
    nx = (xx / (canvas_w - 1) - 0.5) * 2.0
    ny = (yy / (canvas_h - 1) - 0.5) * 2.0
    rad = np.sqrt(nx * nx + ny * ny)
    vignette = np.clip((rad - 0.65) / 0.85, 0.0, 1.0) ** 2
    tiled[..., 0] -= vignette * 3.5
    tiled[..., 1] -= vignette * 4.5
    tiled[..., 2] -= vignette * 6.0

    # Crop illustration cleanly around the painted lamp & its golden glow flecks.
    # Measured painted bounds: x=[210, 928], y=[98, 830] (visual center ~(564, 464)).
    # Include generous unpainted linen margin all around for an invisible cosine feather.
    cx, cy = 564, 466
    crop_w, crop_h = 840, 810
    x1 = max(0, cx - crop_w // 2)
    y1 = max(0, cy - crop_h // 2)
    x2 = min(im.width, x1 + crop_w)
    y2 = min(im.height, y1 + crop_h)
    crop = im.crop((x1, y1, x2, y2))

    # Scale illustration so the lamp sits gracefully inside the top frame with
    # clean breathing space above the mushroom crown and below the mossy pebbles.
    # Inside the 840x810 crop, painted crown starts at ~4.6% and pebbles end at ~94.9%.
    target_w = int(round(58.0 * MM_TO_PX))  # ~685 px
    target_h = int(round(target_w * crop.height / crop.width))  # ~661 px (~55.9 mm)
    crop_resized = crop.resize((target_w, target_h), Image.Resampling.LANCZOS)
    crop_arr = np.array(crop_resized, dtype=np.float32)

    # Smooth cosine edge alpha feather over the outer unpainted linen border
    # so the transition onto the matching tiled linen background is 100% invisible.
    fy = np.ones(target_h, dtype=np.float32)
    fx = np.ones(target_w, dtype=np.float32)
    pad_x = int(round(target_w * 0.085))
    pad_y_top = int(round(target_h * 0.065))
    pad_y_bot = int(round(target_h * 0.055))

    ramp_x = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, pad_x, dtype=np.float32))
    fx[:pad_x] = ramp_x
    fx[-pad_x:] = ramp_x[::-1]

    ramp_top = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, pad_y_top, dtype=np.float32))
    ramp_bot = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, pad_y_bot, dtype=np.float32))
    fy[:pad_y_top] = ramp_top
    fy[-pad_y_bot:] = ramp_bot[::-1]

    alpha = (fy[:, None] * fx[None, :])[..., None]

    # Position centered horizontally; crown starts cleanly at ~9.2 mm (below 6.9 mm inner frame),
    # and bottom pebbles end cleanly around ~59.6 mm.
    paste_x = (canvas_w - target_w) // 2
    paste_y = int(round(6.6 * MM_TO_PX))

    region = tiled[paste_y : paste_y + target_h, paste_x : paste_x + target_w]
    blended = crop_arr * alpha + region * (1.0 - alpha)
    tiled[paste_y : paste_y + target_h, paste_x : paste_x + target_w] = blended

    return Image.fromarray(np.clip(tiled, 0, 255).astype(np.uint8))


def load_maker_logo_svg(color_hex: str = "#4a3728") -> str:
    """Load tools/maker_logo.svg, tighten its viewBox to its true ink bounds,
    and tint it to match the warm sepia ink.
    """
    raw = MAKER_LOGO_PATH.read_text(encoding="utf-8")
    # Strip xml declaration & fixed width/height so CSS controls exact mm size cleanly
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
    """Return the self-contained HTML markup for one A6 card (105 x 148 mm)."""
    return f"""
    <div class="card">
      <img class="card-bg" src="{bg_data_uri}" alt="" />

      <!-- Delicate warm-sepia storybook stationery double frame -->
      <svg class="frame-svg" viewBox="0 0 105 148" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <!-- Outer fine hairline (6 mm inset so even non-borderless printers keep it intact) -->
        <rect x="5.5" y="5.5" width="94" height="137" rx="3.0" ry="3.0"
              fill="none" stroke="#b9a58c" stroke-width="0.32" opacity="0.72" />
        <!-- Inner delicate hairline -->
        <rect x="6.9" y="6.9" width="91.2" height="134.2" rx="2.0" ry="2.0"
              fill="none" stroke="#c8b79f" stroke-width="0.22" opacity="0.58" />
        <!-- Tiny warm corner dots -->
        <circle cx="8.6" cy="8.6" r="0.52" fill="#c3523f" opacity="0.55" />
        <circle cx="96.4" cy="8.6" r="0.52" fill="#c3523f" opacity="0.55" />
        <circle cx="8.6" cy="139.4" r="0.52" fill="#5b7850" opacity="0.55" />
        <circle cx="96.4" cy="139.4" r="0.52" fill="#5b7850" opacity="0.55" />
      </svg>

      <div class="content">
        <!-- Spacer for the seamless watercolor illustration at top -->
        <div class="hero-spacer"></div>

        <!-- Title & warm greeting -->
        <header class="title-block">
          <h1>Sleepy Frog &amp; Toadstool Lamp</h1>
          <p class="subtitle">Thank you for giving this little woodland friend a cozy home.</p>
          <div class="divider" aria-hidden="true">
            <span class="rule"></span>
            <svg class="sprig" viewBox="0 0 36 10" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 5 C14.5 2.5, 11 2.4, 7.5 4.8 C11 6.2, 14.5 6.4, 18 5 Z" fill="#6b885d" opacity="0.82"/>
              <path d="M18 5 C21.5 2.5, 25 2.4, 28.5 4.8 C25 6.2, 21.5 6.4, 18 5 Z" fill="#6b885d" opacity="0.82"/>
              <circle cx="18" cy="5" r="1.45" fill="#c45340" opacity="0.9"/>
            </svg>
            <span class="rule"></span>
          </div>
        </header>

        <!-- 3-step light toggle instructions -->
        <section class="instructions">
          <h2 class="section-label">How to Switch On &amp; Off</h2>
          <ol class="steps">
            <li>
              <span class="step-num">1</span>
              <span class="step-text"><strong>Lift the cap:</strong> Gently lift off the big red mushroom cap (it rests loosely in place&mdash;no snap or twist needed).</span>
            </li>
            <li>
              <span class="step-num">2</span>
              <span class="step-text"><strong>Flip &amp; toggle:</strong> Take out the LED tealight, turn it over, and slide the underside switch <strong>ON</strong> or <strong>OFF</strong>.</span>
            </li>
            <li>
              <span class="step-num">3</span>
              <span class="step-text"><strong>Place it back:</strong> Tuck the tealight back into its cradle and gently rest the red cap back on top.</span>
            </li>
          </ol>
        </section>

        <!-- Battery & runtime estimate -->
        <section class="battery-box">
          <div class="battery-icon" aria-hidden="true">
            <svg viewBox="4.2 1.4 11.6 17.0" xmlns="http://www.w3.org/2000/svg">
              <path d="M10 2.2 C10 2.2, 13.4 6.2, 13.4 8.7 C13.4 10.6, 11.9 12.1, 10 12.1 C8.1 12.1, 6.6 10.6, 6.6 8.7 C6.6 6.2, 10 2.2, 10 2.2 Z"
                    fill="#e2a83c" stroke="#8a5a18" stroke-width="0.9" stroke-linejoin="round"/>
              <path d="M10 6.5 C10 6.5, 11.4 8.2, 11.4 9.3 C11.4 10.1, 10.8 10.7, 10 10.7 C9.2 10.7, 8.6 10.1, 8.6 9.3 C8.6 8.2, 10 6.5, 10 6.5 Z"
                    fill="#fff4cf"/>
              <rect x="5.4" y="13.2" width="9.2" height="4.4" rx="1.2" fill="#f2ead8" stroke="#6c533c" stroke-width="0.95"/>
              <line x1="7.6" y1="15.4" x2="12.4" y2="15.4" stroke="#8a6c4e" stroke-width="0.7" stroke-linecap="round"/>
            </svg>
          </div>
          <p class="battery-text">
            <strong>Battery &amp; Glow Time:</strong> Uses <strong>3 &times; AG3 (LR41)</strong> button cells for roughly <strong>15&ndash;30 hours</strong> of warm glow before dimming. Swap in fresh AG3/LR41 cells, or drop in any standard <strong>&Oslash; 37&thinsp;mm</strong> LED tealight.
          </p>
        </section>

        <!-- PLA Care & Child Safety Disclaimer -->
        <section class="care-safety">
          <p><strong>PLA Care:</strong> 3D-printed in plant-based PLA. Keep away from heaters, hot cars &amp; harsh sun (softens above 55&thinsp;&deg;C), dust dry, and <strong>use LED tealights only&mdash;never a real flame.</strong></p>
          <p><strong>Safety:</strong> Decorative piece only&mdash;not a toy, not food-safe, and <strong>not suitable for babies or young children</strong> (do not put in mouth). Contains small removable parts &amp; <strong>button-cell batteries</strong> (swallowing hazard); keep out of reach of small children &amp; pets.</p>
        </section>

        <!-- Maker's mark & Instagram handle -->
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
    background: #f9f5e6;
    color: #3a291e;
    font-family: 'Quicksand', 'Lato', 'Noto Sans', sans-serif;
  }

  .card {
    position: relative;
    width: 105mm;
    height: 148mm;
    overflow: hidden;
    background: #f9f5e6;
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
    height: 52.4mm;
    flex-shrink: 0;
  }

  .title-block {
    text-align: center;
    margin-bottom: 1.4mm;
  }

  .title-block h1 {
    font-family: 'P052', 'TeX Gyre Pagella', 'Noto Serif', Georgia, serif;
    font-size: 12.2pt;
    font-weight: 700;
    letter-spacing: 0.015em;
    color: #38251a;
    line-height: 1.15;
  }

  .title-block .subtitle {
    font-family: 'P052', 'TeX Gyre Pagella', 'Noto Serif', Georgia, serif;
    font-style: italic;
    font-size: 7.3pt;
    color: #6d5745;
    margin-top: 0.6mm;
    line-height: 1.25;
  }

  .divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 2.0mm;
    margin-top: 1.4mm;
  }

  .divider .rule {
    height: 0.25mm;
    width: 24mm;
    background: linear-gradient(90deg, rgba(162, 138, 110, 0.05), rgba(162, 138, 110, 0.62), rgba(162, 138, 110, 0.05));
  }

  .divider .sprig {
    width: 9.0mm;
    height: 2.5mm;
    flex-shrink: 0;
  }

  /* Instructions block */
  .instructions {
    margin-top: 0.4mm;
  }

  .section-label {
    font-family: 'Quicksand', 'Lato', sans-serif;
    font-size: 6.1pt;
    font-weight: 700;
    letter-spacing: 0.13em;
    text-transform: uppercase;
    color: #55704a;
    text-align: center;
    margin-bottom: 1.5mm;
  }

  .steps {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 1.35mm;
  }

  .steps li {
    display: flex;
    align-items: flex-start;
    gap: 2.0mm;
    font-size: 6.95pt;
    line-height: 1.3;
    color: #3d2c20;
    font-weight: 500;
  }

  .step-num {
    width: 3.5mm;
    height: 3.5mm;
    border-radius: 50%;
    background: #c45440;
    color: #fbf7ec;
    font-family: 'Quicksand', 'Lato', sans-serif;
    font-size: 6.0pt;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 0.3mm;
    box-shadow: 0 0.2mm 0.4mm rgba(80, 35, 22, 0.18);
  }

  .step-text strong {
    color: #2f1f15;
    font-weight: 700;
  }

  /* Soft honey-tinted battery callout */
  .battery-box {
    margin-top: 2.3mm;
    padding: 1.75mm 2.6mm 1.75mm 2.4mm;
    background: rgba(235, 211, 158, 0.24);
    border: 0.25mm solid rgba(186, 152, 95, 0.48);
    border-radius: 1.8mm;
    display: flex;
    align-items: center;
    gap: 2.4mm;
  }

  .battery-icon {
    width: 3.6mm;
    height: 5.2mm;
    flex-shrink: 0;
  }

  .battery-icon svg {
    width: 100%;
    height: 100%;
    display: block;
  }

  .battery-text {
    font-size: 6.45pt;
    line-height: 1.3;
    color: #463222;
    font-weight: 500;
  }

  .battery-text strong {
    color: #312014;
    font-weight: 700;
  }

  /* Care & safety fine print */
  .care-safety {
    margin-top: 1.9mm;
    display: flex;
    flex-direction: column;
    gap: 1.15mm;
    font-size: 5.95pt;
    line-height: 1.3;
    color: #5c4838;
    font-weight: 500;
  }

  .care-safety strong {
    color: #3f2d20;
    font-weight: 700;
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
    background: #f9f5e6;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .sheet {{
    position: relative;
    width: 210mm;
    height: 297mm;
    background: #f9f5e6;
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
  /* Subtle cut guides along the 2 straight trim lines (center vertical & horizontal) */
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
    print("Building seamless 300-DPI linen canvas with watercolor illustration...")
    canvas_img = build_a6_linen_canvas_with_illustration()
    bg_uri = image_to_data_uri(canvas_img)
    maker_svg = load_maker_logo_svg("#4a3728")

    single_pdf = HERE / "frog_lamp_note_single_a6.pdf"
    sheet_pdf = HERE / "frog_lamp_note_a4_4up.pdf"
    single_png = HERE / "frog_lamp_note_preview.png"
    sheet_png = HERE / "frog_lamp_note_a4_preview.png"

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
