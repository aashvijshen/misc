# Ratha Lamp (Hampi Stone Chariot) — Bambu Lab A1 Print Settings & Overnight Combining Guide

> Lean quality-first slicing guide for **Venera Monument #01** ([`ratha_test_130mm_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_a1_plates.3mf) and [`ratha_test_130mm_elephants_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_elephants_a1_plates.3mf)). Cuts `~130–160 g` of unnecessary PLA and ~45–50% print time vs. the original `30%` / `0.12 mm` / `45 mm/s` defaults while keeping carved wheels, pillars, elephants, and `Kapota` eaves razor-sharp.
>
> For general Bambu Lab A1 quirks, cooling ramp, and Matte PLA stone wash/dry-brush finishing, see [`BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md) and [`FINISHING_AND_HARDWARE_GUIDE.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/FINISHING_AND_HARDWARE_GUIDE.md).

---

## 1. Per-Plate Slicer Settings (All `0.40 mm` Nozzle, Zero Supports)

Switch the top-left Bambu Studio Process preset to match each plate before slicing (all other object overrides are embedded in both `.3mf` files).

| Plate | Objects | Filament | Bambu Studio Preset | Walls & Generator | Infill | Outer Wall Speed | Essential Extra Settings | Est. Filament / Time |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| **Plate 1** | `Timber_Plinth_Base` + `4× Wheel_Axle_Pin` + `4× Tower_Lug_Pin` | Dark Walnut / Brown PLA | **`0.20mm Standard @BBL A1`** | Plinth: `3` walls<br>Pins: `4` walls | Plinth: **`10%` Gyroid**<br>Pins: `100%` *(<1.5 g total!)* | Plinth: **`120 mm/s`**<br>Pins: `80 mm/s` | Ironing: **OFF** *(top covered by `Upapitha`)* · Load steel nuts/washers into the 3 ballast wells for real heft | `~55–72 g`<br>`~55–75 min` |
| **Plate 2** | `Linen_Drum_Shade` *(delete if using real fabric)* + `Sanctum_Diffuser_Core` | Warm Ivory / Bone White PLA | **`0.24mm Draft @BBL A1`** | `3` walls (`1.26 mm` = solid!) | **`0%`** *(walls fill `1.26 mm`)* | **`120 mm/s`** | Seam: **`Aligned`** + Scarf Joint: `Contour` *(hides backlit seam)* | `~11 g` *(diffuser only)*<br>`~85 g` *(w/ shade)*<br>`~25 min – 1.5 hrs` |
| **Plate 3** | `Upapitha`, `Carriage`, `Mandapa`, **Inverted `Kapota`**, `Vimana` | Desert Tan / Sandstone Matte PLA | **`0.16mm Optimal @BBL A1`** | `3` walls · **`Arachne`** | **`10%` Gyroid** | **`100 mm/s`** | `Inner/Outer` · Overhang slowdown: **`30` / `25 mm/s`** · **`No cooling first: 1 layer`** · Seam: `Back` · Fuzzy Skin: **OFF** | `~185–210 g`<br>`~4.5–5.5 hrs` |
| **Plate 4** | **`4× Lotus_Wheel`** *(FLAT face-up)* + *(V2)* `Elephant_Left/Right` + `Front_Stone_Steps` | Desert Tan / Sandstone Matte PLA | **`0.08mm Extra Fine @BBL A1`** | `3` walls · **`Arachne`** | **`10%` Gyroid** | **`100 mm/s`** | `Inner/Outer` · `5` bottom / `7` top shells · Overhang slowdown: **`30` / `25 mm/s`** · Seam: `Back` | `~22 g` *(V1)* / `~48 g` *(V2)*<br>`~1.0–2.5 hrs` |

### Why Each Setting Is Kept (And What Was Cut)
- **`0.20 mm` + `10%` Gyroid + No Ironing on `Timber_Plinth_Base`**: Boxy beveled slab whose top face is covered by `Upapitha`. Dropping `30% → 10%` and `0.12 → 0.20 mm` saves ~50 g PLA and ~1.5 hrs—put cheap steel hardware in the 3 ballast wells instead.
- **`0.24 mm` + `0%` Infill on Plate 2**: Both `Sanctum_Diffuser_Core` and `Linen_Drum_Shade` are `1.26 mm` (`3`-wall) shells with `0.00 mm²` overhang; `0.24 mm @ 120 mm/s` cuts print time by ~60% with clean vertical ribs.
- **`0.16 mm` + `10%` Gyroid + `100 mm/s` on Plate 3**: Vertical colonnade pillars, doorways, `45°` *kumuda* teeth, and `Arachne` XY Maker's Mark stay sharp at `0.16 mm`, while `Inner/Outer` + `No cooling first: 1 layer` + `25 mm/s` overhang slowdown keep inverted `Kapota` and `Carriage` ledges spotless. *(Drop Plate 3 to `0.12 mm` only if you want ultra-fine vertical steps on `Vimana` — keep `10%` Gyroid & `100 mm/s`!)*
- **`0.08 mm Extra Fine` Kept Strictly on Plate 4**: Flat-carved lotus wheels (48 micro pearls + vine scroll + lotus petals) and V2 sculpted elephants genuinely benefit from `0.08 mm` Z steps, while `10%` Gyroid + `100 mm/s` cuts time ~40% vs. `30%` / `45 mm/s`.

---

## 2. Overnight Plate-Combining Recipes

### Combo A — Full Chariot Stone Body Overnight (`Plate 3 + Plate 4` Combined!)
- **What to combine**: Drag all **`4× Lotus_Wheel`** (and V2 `Elephant_Left/Right` + `Front_Stone_Steps`) from Plate 4 onto **Plate 3** (same Sandstone Matte PLA spool — plenty of open space around the 5 stone tiers on a `256 × 256 mm` bed!).
- **Preset**: Slice the combined plate at **`0.12mm High Quality`** (`10%` Gyroid, `100 mm/s`, `Arachne`, `Inner/Outer`, `No cooling first: 1 layer`).
- **Tradeoff**: `~6.5–8.0 hrs` uninterrupted overnight — wake up with the **entire carved stone chariot** done in one go (`0.12 mm` wheels look ~90% as crisp as `0.08 mm` once burnt-umber washed!). If you want absolute max detail on the 4 flat wheels/elephants, run Plate 3 overnight (~5 hrs at `0.16 mm`) and Plate 4 in the morning (~1–2.5 hrs at `0.08 mm`).

### Combo B — Cross-Monument Same-Color Overnight Runs (With Kyoto Pagoda!)
- **Warm Ivory Plate (`0.24 mm`, `120 mm/s`)**: Put Ratha's `Sanctum_Diffuser_Core` + `Linen_Drum_Shade` on the **same plate** as Kyoto Pagoda's `Pagoda_Diffuser_Core` (`~2 hrs` total, zero filament swap!).
- **Dark Walnut Plate (`0.16 mm`, `10%` Gyroid, `100–120 mm/s`)**: Put Ratha's `Timber_Plinth_Base` + `8× Pins` into the open top-right pocket of Kyoto Pagoda's **Plate 1** (`~4.5 hrs` overnight!).

### What NOT to Combine
- **Never combine Plate 4 (`0.08 mm`) with Plate 1 (`0.20 mm`) or Plate 2 (`0.24 mm`)** — forcing a plinth or diffuser onto `0.08 mm` wastes `2.5–3×` print time.
- **Keep `Print Sequence = By Layer`** on combined plates (`Mandapa` & `Carriage` are `40.5 mm` tall — above the A1's `~28 mm` sequential clearance).
- **Wash Textured PEI with dish soap + keep `Z-Hop = 0.4 mm` ON** before overnight Plate 3 runs (`Mandapa` has 16 freestanding pillars) and let the bed cool `<35°C` before lifting `Upapitha`, `Plinth`, and `Kapota`.
