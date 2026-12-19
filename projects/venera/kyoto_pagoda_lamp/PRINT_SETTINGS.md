# Kyoto 5-Tier Pagoda (`v3.1`) — Bambu Lab A1 Print Settings & Overnight Combining Guide

> Lean quality-first slicing guide for **Venera Monument #02** ([`kyoto_pagoda_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/kyoto_pagoda_a1_plates.3mf) and [`kyoto_pagoda_lampshade_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/kyoto_pagoda_lampshade_a1_plates.3mf)). Every setting below exists for a physical reason — no wasted `30%` infill, no unnecessary `0.12 mm` on boxy blocks, and no `45 mm/s` speed caps where `100–120 mm/s` looks identical.
>
> For general Bambu Lab A1 quirks (dish-soap PEI prep, cooling ramp, Matte PLA humidity, filament wash/patina), see [`BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md).

---

## 1. Per-Plate Slicer Settings (All `0.40 mm` Nozzle, Zero Supports, `~285–300 g` Total PLA)

Because Bambu Studio applies **Layer Height** from the top-left Process preset, switch the preset to match each plate before slicing that plate (all other object overrides are already embedded in both `.3mf` files).

| Plate | Objects | Filament | Bambu Studio Preset | Walls & Generator | Infill | Outer Wall Speed | Essential Extra Settings | Est. Filament / Time |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| **Plate 1** | `Pagoda_Plinth_Base` + `Pagoda_Story_1..5` | Dark Walnut / Roasted Cedar Matte PLA | **`0.16mm Optimal @BBL A1`** | `3` walls · `Arachne` *(Stories)* | **`10%` Gyroid** | `120 mm/s` *(Plinth)*<br>`100 mm/s` *(Stories)* | `Inner/Outer` *(Stories)* · Seam: `Back` · Ironing: **OFF** · `Slow down for overhangs`: **ON** | `~112 g`<br>`~2.5–3.0 hrs` |
| **Plate 2** | `Pagoda_Roof_1..5` + `Sorin_Spire` *(or `Lamp_Neck`)* + `24× Wind_Bells` | Matte Charcoal / Antique Bronze PLA | **`0.08mm Extra Fine @BBL A1`** | `3` walls · `Arachne` | **`10%` Gyroid** *(Roofs/Neck)*<br>`15%` *(Sorin/Bells)* | `100 mm/s` *(Roofs/Neck)*<br>`60 mm/s` *(Sorin/Bells)* | `Inner/Outer` · `5` bottom / `7` top shells · Overhang slowdown: **`30` / `25 mm/s`** · **`No cooling first: 1 layer`** · Seam: `Back` | `~135–150 g`<br>`~5.5–6.5 hrs` |
| **Plate 3** | `Pagoda_Stone_Base` | Kyoto Granite / Matte Stone Grey PLA | **`0.20mm Standard @BBL A1`** | `3` walls · `Arachne` | **`10%` Gyroid** | **`120 mm/s`** | Seam: `Back` (`3` walls block LED bleed through the `0.55 mm` Rear Maker's Mark & ashlar mortar grooves) | `~37 g`<br>`~45–55 min` |
| **Plate 4** | `Pagoda_Diffuser_Core` | Warm Ivory / Bone White PLA | **`0.24mm Draft @BBL A1`** | `3` walls (`1.26 mm` = solid!) | **`0%`** *(walls alone fill `1.26 mm`)* | **`120 mm/s`** | Seam: **`Aligned`** + Scarf Joint: `Contour` · **`5 mm` Outer Brim** (tall slim tube) | `~23 g`<br>`~35–45 min` |

### Why Each Setting Is Kept (And What We Deliberately Cut)
- **Why `10%` Gyroid everywhere (never `30%`)**:
  - Real luxury tabletop heft belongs in the **Plinth's 3 concealed top-fill ballast wells** (steel M8/M10 nuts, washers, or coins add `+100–150 g` for a fraction of the filament cost).
  - Making the 5 upper roofs lighter (`10%` instead of `30%`) actually **lowers the center of gravity**, making the tall tower and Lampshade edition noticeably more stable.
- **Why ONLY Plate 2 uses `0.08 mm Extra Fine`**:
  - The 5 upright *Sori* roofs have `57.1°–58.7°` sweeping undersides (`0.08 mm` gives `>= 69%` line overlap with zero supports) plus shallow curved *Kawara* tiles and tiny `4.4 mm` wind-bells. *(If you want Plate 2 ~35% faster and don't mind faint contour lines on the roof slope, `0.12 mm` with `overhang_3_4_speed = 25` still prints support-free.)*
  - Stories 1–5 are vertical columns and boxy `>= 0.95 mm` *Kumiko* bars (`6+` layers tall at `0.16 mm`) — indistinguishable from `0.12 mm`.
  - `Stone_Base` is boxy ashlar stone (`0.50 mm` grooves, `2.2 mm` stairs); Maker's Mark sharpness comes from XY **`Arachne`**, not Z layer height (`0.20 mm` saves ~55% time).
  - `Diffuser_Core` is a smooth vertical cylinder (`3.8°`) behind *Shoji* windows — `0.24 mm` cuts print time by ~60% and gives a subtle horizontal *Washi* paper texture when backlit.
- **Why `100–120 mm/s` Outer Wall (Not `40–45 mm/s`)**:
  - Matte PLA stays uniformly matte at `100–120 mm/s` on the Bambu A1 without ringing, while Bambu Studio's **`Slow down for overhangs`** (`25–30 mm/s`) slows down *only* the overhanging roof eaves and *Kumiko* bridges.
- **Why Ironing Is OFF on `Pagoda_Plinth_Base`**:
  - `Pagoda_Stone_Base` covers 95% of the plinth's top face; only the outer chamfered border shows.

---

## 2. Overnight Plate-Combining Recipes (Wake Up to Maximum Progress)

Instead of babysitting short 45-minute or 2.5-hour plates back-to-back, use these verified combinations on your `256 × 256 mm` A1 bed.

### Combo A — Overnight Plate 2 w/ BOTH Crowns at Once (Best Single-Night Run!)
- **What to combine**: Open [`kyoto_pagoda_lampshade_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/kyoto_pagoda_lampshade_a1_plates.3mf), go to **Plate 2**, right-click → **Add Part** (or drag in `pagoda_sorin_spire.stl` from `kyoto_pagoda_a1_plates.3mf`), and drop `Pagoda_Sorin_Spire` (`19.6 × 19.6 mm`) into the open bottom slot at `(X = 162, Y = 35)` between the bottom wind-bells and `Pagoda_Lamp_Neck`.
- **Why it's great**: Same Charcoal/Bronze filament, same `0.08 mm` preset, adds only **`+18 min` / `+4 g`**. You wake up after **~6.5 hours** with all 5 roofs, all 24 wind-bells, **AND both hot-swappable Spire & Lampshade tops done!**

### Combo B — Monochrome / 2-Tone / Paintable Build: Combine Plate 1 + Plate 3 (~4 hrs Overnight!)
- **When to use**: If you're printing `Stone_Base` in the **same spool** as `Plinth + Stories` (e.g., all Matte PLA to paint/wash later, or a moody 2-tone Walnut + Charcoal colorway).
- **How it fits on ONE `256 × 256 mm` plate** (all at **`0.16 mm Optimal`**, `10%` Gyroid, `100–120 mm/s`, `>= 7.5 mm` gaps):
  - **Left column**: `Pagoda_Plinth_Base` (`118 × 118`) top-left, `Pagoda_Story_1` (`70 × 70`) below-left, `Story_4` (`46.5`) & `Story_5` (`40.5`) stacked beside `Story_1`.
  - **Right column**: `Pagoda_Stone_Base` (`92 × 102`) top-right, `Story_2` (`61 × 61`) and `Story_3` (`53.5 × 53.5`) stacked below it (or hit Bambu Studio's **Auto Arrange** with `6 mm` spacing!).
- **Result**: Entire pagoda body + stone base + plinth finishes in **one single ~3.5–4.0 hr run**.

### Combo C — Multi-Unit Same-Color Overnight Batching (Gifts / Inventory Runs)
- **Plate 3 Batch (`Kyoto Granite PLA`, `0.20 mm`)**: Clone `Pagoda_Stone_Base` to **`4×`** in a clean `2 × 2` grid (`184 × 204 mm` used) → **~3.5 hrs** unattended.
- **Plate 4 Batch (`Warm Ivory PLA`, `0.24 mm`)**: Clone `Pagoda_Diffuser_Core` (`43.6 mm` diameter) up to **`6–12×`**, **OR** pair it on the same Warm Ivory plate with **Ratha Lamp's** `Sanctum_Diffuser_Core` + `Linen_Drum_Shade` (all Warm Ivory, all `0.20–0.24 mm`, all `3` solid walls!).
- **Plate 1 Batch (`Walnut/Cedar PLA`, `0.16 mm`)**: Fits **`1×` Pagoda Plate 1 + `1×` Ratha Lamp `Timber_Plinth_Base`** (`112 × 104 mm`) in the open top-right pocket (`~4.5 hrs` overnight for two monuments' wood parts!).

### Recommended 2-Night Schedule (Authentic 3-Tone + Ivory, Single Nozzle, Zero Stress)
1. **Night 1 (~6.5 hrs while sleeping)**: **Plate 2** (`0.08 mm`, Charcoal/Bronze — all 5 roofs, 24 wind-bells, and optionally **both** `Sorin` + `Lamp_Neck`).
2. **Morning / Evening quick swaps (~1.5 hrs total while awake)**:
   - **Plate 3** (`0.20 mm`, Granite — `~50 min`)
   - **Plate 4** (`0.24 mm`, Warm Ivory — `~40 min`)
3. **Night 2 (~3 hrs — or combine with Ratha Plinth for ~4.5 hrs)**: **Plate 1** (`0.16 mm`, Walnut/Cedar — Plinth + 5 Stories).

---

## 3. What NOT to Combine (Save Yourself Wasted Hours & Failed Prints)

- **Never combine Plate 2 (`0.08 mm`) with Plate 1, 3, or 4 (`0.16–0.24 mm`)**: Bambu Studio slices an entire plate at ONE layer height. Putting `Diffuser_Core` or `Plinth` on a `0.08 mm` plate makes them **2.5–3× slower** for zero gain.
- **Never combine different filament colors on one plate without an AMS Lite**: Pause-at-height doesn't separate side-by-side objects of overlapping Z heights (`Plinth` is `15.6 mm`, `Stories` are `15.8–25.4 mm`).
- **Keep `Print Sequence = By Layer` (NOT `By Object`) on packed overnight plates**: Many parts exceed the A1's `~28 mm` toolhead clearance (`Roof 5 = 25.2 mm`, `LampNeck = 44 mm`, `Sorin = 51 mm`, `Diffuser = 174.5 mm`), so `By Object` risks a gantry crash.
- **Don't crowd `Pagoda_Diffuser_Core` (`174.5 mm` tall) onto an unwashed bed**: Always keep its **`5 mm` outer brim ON** and **`Z-Hop = 0.4 mm`** so a bed-slinger move can't tip it mid-night.

---

## 4. Overnight Reliability Checklist (Before Hitting Print at Bedtime)
1. **Wash Textured PEI with warm dish soap** (especially before Plate 2's 24 tiny wind-bells and Plate 4's tall diffuser!).
2. **Verify `No cooling for the first: 1 layer`** in Filament Settings → Cooling (prevents Layer 2–8 curling on Plate 2's `57–58.7°` roof soffits).
3. **Check `Supports = OFF`** and **`Fuzzy Skin = OFF`**.
4. **Let the plate cool below `35°C` in the morning** before lifting `Plinth`, `Stone_Base`, and `Roof_1` so flat mating bases stay dead-flat.

---

## 5. Quick Assembly Reminder
1. Load steel M8/M10 nuts/washers into the **3 concealed ballast wells** of `Pagoda_Plinth_Base`, drop a standard `Ø37.5 mm` LED tealight into the central well (switch accessible from underneath), and seat `Pagoda_Stone_Base` dry-fit on top (stairs Front `-Y`, Maker's Mark Rear `+Y`).
2. Stand `Pagoda_Diffuser_Core` centrally on the Plinth deck.
3. Dab a micro-drop of CA glue onto `20×` `Pagoda_Wind_Bell` stems and seat into the 4 underside corner sockets of `Roof_1..5` (`4` spares included).
4. Stack `Story_1 → Roof_1 → ... → Story_5 → Roof_5` (all self-lock with integral lugs — zero loose pins!), then drop on **either** `Pagoda_Sorin_Spire` **or** `Pagoda_Lamp_Neck` (tool-free hot-swap!).
   - **Lampshade Day-1 Mode**: Drop a second `Ø37.5 mm` LED tealight (or `5V` USB puck) into `Lamp_Neck`'s `Ø39.8 mm` cup and seat a lightweight linen/*Washi* spider-fitter shade (`~Ø210 × Ø164 × 142 mm`) into the 3 radial notches.
   - **Lampshade Wired Upgrade**: Pass an `M10 × 1.0` threaded brass rod (`60 mm`) + E27/E14 socket through `Lamp_Neck` (`Ø10.4 mm`) + `Roof_5` (`Ø10.8 mm`), clamp with an M10 locknut, and feed the braided cord invisibly down the diffuser core and out the plinth's `6.8 mm` rear slot.
