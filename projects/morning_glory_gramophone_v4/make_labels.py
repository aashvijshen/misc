#!/usr/bin/env python3
"""Per-order record labels for the Morning-Glory Gramophone (Ideator-05).

Every order gets a Ø21 mm paper label for the record:
  * the chosen tune around the top arc (small caps),
  * the names in the centre (auto-fit italic; Devanagari names are shaped with Raqm + Noto Serif Devanagari),
  * the date under the spindle dot,
  * the composer / product mark around the bottom arc.

Output is print-ready at 600 dpi with 1 mm bleed: one PNG per order and an A4 sheet laid out for a Ø21 mm
die-cut round-label sheet (default 7 x 10 at 27 mm pitch; every layout number is a CLI flag so it can be matched
to the purchased sheet). No human typing or design work per order: an order CSV goes in, a sheet comes out.

Usage:
  python3 make_labels.py orders.csv --out-dir labels/     # CSV columns: order_id,names,date,tune[,composer]
  python3 make_labels.py --self-test                      # 3 sample orders -> previews/label_*.png + checks
  python3 make_labels.py --self-test --preview-dir /tmp/x # same checks, previews written elsewhere (no side effects)
"""

import argparse
import csv
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont, features

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = "/usr/share/fonts/truetype/noto"
F_SERIF = os.path.join(FONT_DIR, "NotoSerif-Regular.ttf")
F_ITALIC = os.path.join(FONT_DIR, "NotoSerif-Italic.ttf")
F_BOLD = os.path.join(FONT_DIR, "NotoSerif-Bold.ttf")
F_DEVA = os.path.join(FONT_DIR, "NotoSerifDevanagari-Regular.ttf")

DPI = 600
LABEL_D_MM = 21.0            # die-cut diameter (the record's flat label land is Ø21.2 mm)
BLEED_MM = 1.0               # printed past the cut on every side
PAPER = (122, 33, 30, 255)   # oxblood record-label red (sRGB)
INK = (243, 229, 200, 255)   # warm cream
GOLD = (212, 170, 94, 255)   # antique-gold rules


def mm2px(mm, dpi=DPI):
    return int(round(mm / 25.4 * dpi))


def is_deva(s):
    return any("\u0900" <= ch <= "\u097f" for ch in s)


def font_for(text, path, size):
    if is_deva(text):
        if not features.check("raqm"):
            raise SystemExit("Devanagari text needs Pillow built with libraqm")
        return ImageFont.truetype(F_DEVA, size, layout_engine=ImageFont.Layout.RAQM)
    return ImageFont.truetype(path, size)


def fit(text, path, max_w_px, size0, min_size):
    """Largest font size (<= size0) whose rendered width fits max_w_px; raises if even min_size does not fit."""
    for size in range(size0, min_size - 1, -1):
        f = font_for(text, path, size)
        if f.getlength(text) <= max_w_px:
            return f
    raise ValueError(f"text does not fit the label even at {min_size}px: {text!r}")


def arc_text(img, text, cx, cy, r, font, fill, top=True, track=0.10, max_span_deg=150.0):
    """Set text on a circle. top=True reads clockwise over the top (letter tops outward); top=False reads
    left-to-right under the bottom (letter tops toward the centre). Returns the angular span used (deg)."""
    widths = [font.getlength(ch) for ch in text]
    spacing = track * font.size
    span = (sum(widths) + spacing * (len(text) - 1)) / r
    if math.degrees(span) > max_span_deg:
        raise ValueError(f"arc text too long ({math.degrees(span):.0f} deg): {text!r}")
    sgn = 1.0 if top else -1.0
    ang = (-math.pi / 2 - span / 2) if top else (math.pi / 2 + span / 2)
    tile = int(font.size * 2.2)
    for ch, w in zip(text, widths):
        a_mid = ang + sgn * (w / 2.0) / r
        t = Image.new("RGBA", (tile, tile), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((tile / 2, tile / 2), ch, font=font, fill=fill, anchor="mm")
        rot = (-math.degrees(a_mid) - 90.0) if top else (-math.degrees(a_mid) + 90.0)
        t = t.rotate(rot, resample=Image.BICUBIC)
        x, y = cx + r * math.cos(a_mid), cy + r * math.sin(a_mid)
        img.alpha_composite(t, (int(round(x - tile / 2)), int(round(y - tile / 2))))
        ang += sgn * (w + spacing) / r
    return math.degrees(span)


def chord_mm(r_mm, y_mm):
    """Width of the circle r_mm at height y_mm (0 if outside)."""
    return 2.0 * math.sqrt(max(0.0, r_mm * r_mm - y_mm * y_mm))


def layout_names(names, k):
    """Single line unless a two-line split sets the names more than 10 % larger (both >= 1.45 mm em).
    Returns [(text, font, y_mm), ...]. Raises ValueError for names too long to print legibly."""
    zone_r = 6.75                                    # inside the 7.15 mm inner gold rule
    single = None
    try:
        single = (names, fit(names, F_ITALIC, chord_mm(zone_r, 3.7) * k, int(2.6 * k), int(1.45 * k)), -2.4)
    except ValueError:
        pass
    words = names.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        try:
            fa = fit(a, F_ITALIC, chord_mm(zone_r, 4.9) * k, int(2.0 * k), int(1.45 * k))
            fb = fit(b, F_ITALIC, chord_mm(zone_r, 3.05) * k, int(2.0 * k), int(1.45 * k))
        except ValueError:
            continue
        size = min(fa.size, fb.size)
        if best is None or size > best[0]:
            fa, fb = font_for(a, F_ITALIC, size), font_for(b, F_ITALIC, size)   # same size on both lines
            best = (size, [(a, fa, -3.9), (b, fb, -2.05)])
    if single and (best is None or single[1].size >= 0.9 * best[0]):
        return [single]
    if best is None:
        raise ValueError(f"names line too long for a 21 mm label (keep it under ~28 characters): {names!r}")
    return best[1]


def render_label(order, dpi=DPI):
    """One label canvas: (LABEL_D_MM + 2*BLEED_MM) square, transparent outside the bleed disc."""
    d_px = mm2px(LABEL_D_MM + 2 * BLEED_MM, dpi)
    img = Image.new("RGBA", (d_px, d_px), (0, 0, 0, 0))
    c = d_px / 2.0
    k = dpi / 25.4                                   # px per mm
    dr = ImageDraw.Draw(img)
    dr.ellipse((0, 0, d_px - 1, d_px - 1), fill=PAPER)
    for r_mm, w_mm in ((9.95, 0.14), (7.15, 0.10)):  # outer gold rule just inside the cut, inner rule
        r = r_mm * k
        dr.ellipse((c - r, c - r, c + r, c + r), outline=GOLD, width=max(1, int(round(w_mm * k))))

    tune = order["tune"].strip().upper()
    composer = (order.get("composer") or "").strip().upper()
    bottom = f"{composer}  ·  MORNING GLORY" if composer else "MORNING GLORY  ·  18 NOTE"
    f_arc = font_for(tune, F_SERIF, int(1.55 * k))
    f_arc_small = font_for(bottom, F_SERIF, int(1.15 * k))
    spans = (arc_text(img, tune, c, c, 8.35 * k, f_arc, INK, top=True),
             arc_text(img, bottom, c, c, 8.55 * k, f_arc_small, GOLD, top=False))

    lines = layout_names(order["names"].strip(), k)
    for text, f, y_mm in lines:
        dr.text((c, c + y_mm * k), text, font=f, fill=INK, anchor="mm")
    date = order["date"].strip()
    f_date = fit(date, F_SERIF, chord_mm(6.75, 3.2) * k, int(1.5 * k), int(1.0 * k))
    dr.text((c, c + 2.45 * k), date, font=f_date, fill=INK, anchor="mm")
    s = 0.55 * k                                     # spindle dot with a gold ring
    dr.ellipse((c - s, c - s, c + s, c + s), fill=INK)
    s2 = 0.9 * k
    dr.ellipse((c - s2, c - s2, c + s2, c + s2), outline=GOLD, width=max(1, int(0.08 * k)))
    return img, {"names_px": min(f.size for _, f, _ in lines), "name_lines": len(lines), "date_px": f_date.size,
                 "arc_spans_deg": spans}


def make_sheet(labels, dpi=DPI, cols=7, rows=10, pitch_mm=27.0, guides=False):
    """A4 sheet with labels centred on a cols x rows grid (pitch_mm), centred on the page."""
    w, h = mm2px(210.0, dpi), mm2px(297.0, dpi)
    sheet = Image.new("RGB", (w, h), (255, 255, 255))
    x0 = (210.0 - (cols - 1) * pitch_mm) / 2.0
    y0 = (297.0 - (rows - 1) * pitch_mm) / 2.0
    assert x0 - (LABEL_D_MM / 2 + BLEED_MM) >= 3.0 and y0 - (LABEL_D_MM / 2 + BLEED_MM) >= 3.0, "grid off the page"
    dr = ImageDraw.Draw(sheet)
    for i, lab in enumerate(labels[: cols * rows]):
        cx, cy = mm2px(x0 + (i % cols) * pitch_mm, dpi), mm2px(y0 + (i // cols) * pitch_mm, dpi)
        sheet.paste(lab, (cx - lab.width // 2, cy - lab.height // 2), lab)
        if guides:
            r = mm2px(LABEL_D_MM / 2, dpi)
            dr.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(150, 150, 150), width=2)
    return sheet


def read_orders(path):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        missing = [k for k in ("order_id", "names", "date", "tune") if not (r.get(k) or "").strip()]
        if missing:
            raise SystemExit(f"order {r.get('order_id')!r} is missing {missing}")
    return rows


SAMPLES = [
    {"order_id": "MG-0001", "names": "Asha & Rohan", "date": "14 · 02 · 2026", "tune": "Canon in D",
     "composer": "Pachelbel"},
    {"order_id": "MG-0002", "names": "आशा और रोहन", "date": "25 · 11 · 2026", "tune": "Für Elise",
     "composer": "Beethoven"},
    {"order_id": "MG-0003", "names": "Ammi & Abbu, 40 years", "date": "10 · 05 · 2026",
     "tune": "Clair de Lune", "composer": "Debussy"},
]


def self_test(prev=None):
    prev = prev or os.path.join(HERE, "previews")
    os.makedirs(prev, exist_ok=True)
    labs, infos = [], []
    for o in SAMPLES:
        img, info = render_label(o)
        assert img.size == (mm2px(LABEL_D_MM + 2 * BLEED_MM),) * 2, img.size
        labs.append(img)
        infos.append(info)
        print(f"[PASS] {o['order_id']}: names {info['name_lines']} line(s) @ {info['names_px']} px "
              f"({info['names_px'] / DPI * 25.4:.2f} mm em), date {info['date_px']} px, "
              f"arcs {info['arc_spans_deg'][0]:.0f}/{info['arc_spans_deg'][1]:.0f} deg")
    # The long dedication must wrap to two lines; the Devanagari couple name fits on one line.
    assert infos[1]["name_lines"] == 1 and infos[2]["name_lines"] == 2, infos
    assert min(i["names_px"] for i in infos) >= mm2px(1.45), "a names line fell below 1.45 mm em"
    try:
        render_label({"names": "x" * 120, "date": "1", "tune": "A"})
        raise AssertionError("an impossible names line was accepted")
    except ValueError:
        print("[PASS] over-long names line is rejected instead of being printed unreadably small")
    strip = Image.new("RGBA", (sum(l.width for l in labs) + 40 * (len(labs) + 1), labs[0].height + 80),
                      (250, 247, 240, 255))
    x = 40
    for l in labs:
        strip.alpha_composite(l, (x, 40))
        x += l.width + 40
    strip.convert("RGB").save(os.path.join(prev, "label_samples.png"), dpi=(DPI, DPI))
    labs[0].save(os.path.join(prev, "label_render_texture.png"), dpi=(DPI, DPI))
    sheet = make_sheet(labs * 24, guides=True)
    assert sheet.size == (mm2px(210.0), mm2px(297.0)), sheet.size
    sheet.resize((sheet.width // 4, sheet.height // 4), Image.LANCZOS).save(
        os.path.join(prev, "label_sheet_A4_preview.png"), dpi=(DPI // 4, DPI // 4))
    print(f"[PASS] A4 sheet {sheet.size[0]}x{sheet.size[1]} px @ {DPI} dpi, 70 labels (7 x 10 @ 27 mm), "
          f"previews written")
    print("SELF-TEST OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("orders", nargs="?", help="CSV: order_id,names,date,tune[,composer]")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "labels"))
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--rows", type=int, default=10)
    ap.add_argument("--pitch-mm", type=float, default=27.0)
    ap.add_argument("--guides", action="store_true", help="print cut guides (plain paper proofs only)")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--preview-dir", default=None,
                    help="where --self-test writes its label previews (default: previews/; verifiers pass a scratch dir)")
    a = ap.parse_args()
    if a.self_test:
        self_test(a.preview_dir)
        return 0
    if not a.orders:
        ap.error("orders CSV required (or --self-test)")
    orders = read_orders(a.orders)
    os.makedirs(a.out_dir, exist_ok=True)
    labs = []
    for o in orders:
        img, _ = render_label(o)
        img.save(os.path.join(a.out_dir, f"{o['order_id']}.png"), dpi=(DPI, DPI))
        labs.append(img)
    per = a.cols * a.rows
    for s in range(0, len(labs), per):
        make_sheet(labs[s:s + per], cols=a.cols, rows=a.rows, pitch_mm=a.pitch_mm, guides=a.guides).save(
            os.path.join(a.out_dir, f"sheet_{s // per + 1:03d}.png"), dpi=(DPI, DPI))
    print(f"{len(labs)} labels -> {a.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
