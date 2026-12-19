# VanaShila SKU 02 — Colosseum: Bambu Lab A1 Print Settings & Manual Fuzzy Skin Checklist

Quick-reference slicer sheet for [`colosseum_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/vanashila/sku_02_colosseum/colosseum_a1_plates.3mf) (**Bambu Lab A1**, `0.40 mm` nozzle, Textured PEI Plate, **0 Supports**, **Zero AMS**).

> [!IMPORTANT]
> **Manual Fuzzy Skin Verification Required in Bambu Studio:**
> Bambu Studio frequently ignores or resets imported `.3mf` per-object **Fuzzy Skin** overrides when opening a project or switching process presets. Before clicking **Slice Plate** on **Plate 2** and **Plate 3**, switch the left sidebar from **Global → Objects** and manually verify **Others → Special Mode → Fuzzy skin** against the table below!

---

## Lean Slicer Matrix (Fastest Quality — Zero Wasted Filament or Speed Caps)

| Plate | Object Name | Layer Height | Walls / Bottom / Top | Infill | Outer Wall Speed | Brim | **Manual Fuzzy Skin (Objects → Others → Special Mode)** |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Plate 1** | `Suiban_Slate_Tray` *(delete if reusing SKU 01 tray!)* | **`0.20 mm`** *(exact 2 layers for `0.40 mm` Maker's Mark)* | **`6` / `6` / `5`** | **`10%` Gyroid** *(verified leak-free)* | **`150 mm/s`** | OFF | **OFF (`None`)** — *Ironing **OFF** (`no_ironing`; saves ~30 min, zero leak impact!)* |
| **Plate 1** | `Arena_Moss_Basket`<br>`Gallery_Basket_Left`<br>`Gallery_Basket_Right` | **`0.20 mm`** *(or **`0.24 mm`** if printing solo w/o tray)* | **`2` / `3` / `3`** | **`5%` Grid** *(walls are `1.3–1.7 mm`, solid at 2 loops)* | **`200 mm/s`** | OFF | **OFF (`None`)** |
| **Plate 2** | `Colosseum_Arena_Plinth` | **`0.20 mm`** *(or **`0.24 mm` Draft** w/ `0.20 mm` first layer for max speed)* | **`2` / `3` / `4`** | **`5%` Gyroid** *(or `8%` Lightning)* | **`150 mm/s`** | OFF | **ON:** `Contour`<br>• Point distance: **`0.35 mm`**<br>• Thickness: **`0.12 mm`**<br>• First layer: **`OFF`** |
| **Plate 2** | `Brick_Core_Left_Upper`<br>`Brick_Core_Right_Upper` | Same as Plate 2 (`0.20–0.24 mm`) | **`2` / `3` / `4`** | **`5%` Gyroid** | **`120 mm/s`** | **`4 mm` Outer** *(keep for `34.2 mm²` tall base!)* | **ON:** `Contour`<br>• Point distance: **`0.35 mm`**<br>• Thickness: **`0.12 mm`**<br>• First layer: **`OFF`** |
| **Plate 3** | `Colosseum_Outer_Shell`<br>`Colosseum_Inner_Arcade` | **`0.20 mm` Standard** *(only drop to `0.16 mm` if printing WITHOUT Fuzzy Skin)* | **`2` / `3` / `4`** | **`8%` Gyroid** | **`120 mm/s`** | OFF | **ON:** `Contour`<br>• Point distance: **`0.35 mm`**<br>• Thickness: **`0.10 mm`** *(keeps pilasters, archivolts & corbels razor-sharp!)*<br>• First layer: **`OFF`** |
| **Plate 3** | `Shattered_Front_Colonnade` | **`0.20 mm` Standard** | **`2` / `3` / `4`** | **`5%` Gyroid** | **`140 mm/s`** | OFF | **ON:** `Contour`<br>• Point distance: **`0.35 mm`**<br>• Thickness: **`0.12 mm`**<br>• First layer: **`OFF`** |

---

## Filament & Time Estimates (Lean Profile)
- **Full 3-Plate Kit:** **~115–125 g** total PLA (`~60 g` tray + `~6 g` baskets + `~27 g` brick plinth/cores + `~28 g` travertine stonework).
- **Tray-Free "Ruin Refill Pack" (Reusing SKU 01 Tray):** **~58–65 g** total PLA!
- **Supports:** **OFF (`0%`)** on every plate — every Roman arch crown and square Attic window bridges cleanly in `<= 5.7 mm` with standard PLA cooling.

For filament color picks, 2-minute plant-safe patina wash recipes, 4-wick setup instructions, and flat-pack shipping instructions, see **[PRODUCTION_AND_SETUP_GUIDE.md](file:///usr/local/google/home/aashvij/playground/3d/projects/vanashila/sku_02_colosseum/PRODUCTION_AND_SETUP_GUIDE.md)**.
