# Project: BloomCore v3 — Atelier Slim Lotus (`bloomcore_slim_lotus`)

> **Platform Vision**: [`PRODUCT_VISION.md`](PRODUCT_VISION.md) · **Bangalore Shopping List & Wiring**: [`BOM_BANGALORE.md`](BOM_BANGALORE.md) · **Step 2 Calibration Coupons**: [`../bloomcore_v3_coupons/PROJECT_LOG.md`](../bloomcore_v3_coupons/PROJECT_LOG.md)

## 1. Goal & Requirements
- **Purpose**: Anchor SKU #1 (*Atelier* Minimalist Botanical Art Line) validating the **BloomCore v3 Universal Slim 3-Puck Platform**—eliminating v2's bulky cauldron, `45 mm` stem bulge, loud servo buzz, and exposed gear-crown hinges in favor of a gallery-grade kinetic desk sculpture / night-blooming lamp.
- **Key Dimensions / Envelopes**:
  - **Overall Assembly (Full Bloom)**: `101.4 × 95.0 × 203.5 mm`
  - **Minimalist Stoneware Vessel**: `Ø71.0 mm` base → `Ø81.6 mm` max belly → `Ø76.0 mm` rim × `76.0 mm` tall (**~43% smaller desk footprint** than v2's `106 mm` pot).
  - **Universal Internal Bore**: `Ø69.00 mm` accepting the standardized 3-puck vertical stack (`Ø68.40 mm` OD).
  - **Ultra-Slim Hybrid Stem**: Off-the-shelf `Ø6.0 mm OD × Ø4.0 mm ID` hollow carbon fiber or brushed brass tube (**7.5× slimmer** than v2's `45 mm` stem bulge), carrying a `Ø1.0 mm` straight stainless steel push-pull rod + `3× 30 AWG` silicone LED wires.
  - **Concealed Botanical Chalice**: `Ø24.4 × 16.8 mm` smooth unbroken tulip chalice hiding all 6 micro-pivots inside, driving a **`60.0°` synchronized bloom sweep** (`dz ∈ [-2.50, +2.50] mm`).
- **Target Printer**: Bambu Lab A1 (Zero AMS · `0.40 mm` nozzle for vessel/pucks + `0.20 mm` nozzle batch plate for petals/calyx/dome, textured PEI plate).
- **Target Material**: Matte Bone/Terracotta/Basalt PLA (vessel + tray w/ Fuzzy Skin), Matte Charcoal PETG (3-puck chassis + calyx), Translucent Ivory/Pearl PETG or PLA (petals + diffuser dome).
- **Maker's Mark**: `subtractive` (debossed `0.40 mm` deep, `24.0 mm` wide) centered on the `bottom` underside of `vessel_atelier.stl` via `tools/maker_mark.py`.

---

## 2. Component Breakdown & Verification Status (16 Unique Printable Parts)

Every part passed single-solid (`len(Solids) == 1`) & watertight (`0` non-manifold edges) audit in both OpenCASCADE and Blender `mesh_audit.py`.

| # | Part File | Qty | Nozzle | Role | Bounding Box ($X \times Y \times Z\text{ mm}$) | Volume ($\text{mm}^3$) | Tris |
|---|---|---|---|---|---|---|---|
| 1 | [`vessel_atelier.stl`](vessel_atelier.stl) | 1 | `0.4 mm` | Smooth NURBS stoneware amphora (`Ø69mm` bore, invisible `TTP223` front pocket, rear USB-C arch, 3 foot pockets, bottom Maker's Mark) | $81.62 \times 81.63 \times 76.00$ | $98,724.0$ | $11,726$ |
| 2 | [`puck1_usbc_ballast.stl`](puck1_usbc_ballast.stl) | 1* | `0.4 mm` | **Power Variant A (USB-C Tethered)**: Twin ~140 g steel-washer ballast cups + rear USB-C channel | $68.40 \times 67.87 \times 21.60$ | $48,723.7$ | $1,190$ |
| 3 | [`puck1_battery_lipo.stl`](puck1_battery_lipo.stl) | 1* | `0.4 mm` | **Power Variant B (Cordless)**: Drop-in identical puck for `103450`/`603450` 3.7V LiPo + `TP4056` + `MT3608` | $68.40 \times 67.87 \times 21.60$ | $32,098.7$ | $426$ |
| 4 | [`puck2_electronics_tray.stl`](puck2_electronics_tray.stl) | 1 | `0.4 mm` | Universal breakout tray (`ESP32-C3/S3 SuperMini` + `ULN2003`/`DRV8833` + I2C bay; future `Ø65mm` JLCPCB PCB envelope) | $68.38 \times 65.79 \times 16.00$ | $13,838.7$ | $1,696$ |
| 5 | [`puck3_mech_cartridge.stl`](puck3_mech_cartridge.stl) | 1 | `0.4 mm` | Universal actuator cartridge with twin vertical carriage rails & drop-in sled cleats | $68.39 \times 68.37 \times 29.60$ | $21,461.0$ | $1,172$ |
| 6 | [`sled_28byj48.stl`](sled_28byj48.stl) | 1† | `0.4 mm` | **Default Whisper-Quiet Sled**: Single-piece C-strap cradle for upright `28BYJ-48` 5V stepper | $25.65 \times 42.00 \times 18.00$ | $1,833.0$ | $1,894$ |
| 7 | [`cam_28byj48.stl`](cam_28byj48.stl) | 1† | `0.4 mm` | Captured sinusoidal barrel cam (`±2.50 mm` lift, max overhang `24.8°` → zero supports, self-locking `0 mA` hold!) | $12.80 \times 12.80 \times 7.60$ | $659.8$ | $5,632$ |
| 8 | [`sled_mg90s.stl`](sled_mg90s.stl) | 1† | `0.4 mm` | **Alt Fast/Snap Sled**: Drop-in cradle for `MG90S` metal-gear servo (same cartridge footprint) | $20.00 \times 39.20 \times 22.65$ | $5,513.1$ | $724$ |
| 9 | [`push_carriage.stl`](push_carriage.stl) | 1 | `0.4 mm` | Guided vertical yoke with `Ø1.84mm` cam follower pin + `M2` pinch clamp for `Ø1.0mm` steel rod | $28.90 \times 17.90 \times 18.90$ | $1,280.7$ | $1,240$ |
| 10 | [`pebble_tray_lid.stl`](pebble_tray_lid.stl) | 1 | `0.4 mm` | Recessed top dish for real river pebbles/moss + concealed downward `Ø6.15mm` split stem collet + rear `LDR` pinhole | $71.50 \times 71.46 \times 13.00$ | $9,216.2$ | $2,458$ |
| 11 | [`calyx_chalice.stl`](calyx_chalice.stl) | 1 | `0.2 mm` | Seamless double-step botanical chalice (`Ø24.4mm`) hiding all 6 micro-pivot C-cheeks inside | $24.40 \times 24.44 \times 16.80$ | $1,735.1$ | $9,270$ |
| 12 | [`led_piston.stl`](led_piston.stl) | 1 | `0.2 mm` | Guided internal cam piston (`Ø10.2mm` flange, 6 open-top radial grooves, 90° L-bend wire lock, LED duct) | $10.05 \times 10.19 \times 6.70$ | $288.3$ | $1,236$ |
| 13 | [`diffuser_dome.stl`](diffuser_dome.stl) | 1 | `0.2 mm` | Translucent alabaster pearl cap (`WS2812B` pocket + 6 stepped retention teeth locking all 6 petals captive) | $13.40 \times 13.40 \times 9.21$ | $464.7$ | $4,224$ |
| 14 | [`petal_inner.stl`](petal_inner.stl) | 3 | `0.2 mm` | Doubly-curved `0.90mm` thin alabaster inner petal (`0°, 120°, 240°`) with concealed `Ø1.80mm` pivot & `Ø1.36mm` cam pin | $23.28 \times 18.38 \times 46.45$ | $382.3$ | $1,944$ |
| 15 | [`petal_outer.stl`](petal_outer.stl) | 3 | `0.2 mm` | Staggered outer petal (`60°, 180°, 300°`) embracing inner bud cleanly with `0.0000 mm³` collision | $30.45 \times 21.20 \times 48.81$ | $465.3$ | $2,154$ |
| 16 | [`stem_leaf_accent.stl`](stem_leaf_accent.stl) | 0–1 | `0.2 mm` | Optional snap-on ikebana minimalist leaf pair (zero mechanical bulk!) | $58.28 \times 20.13 \times 22.58$ | $390.9$ | $2,076$ |

*\*Choose Puck 1A (USB-C) OR Puck 1B (Cordless LiPo). †Choose Sled A (`28BYJ-48` quiet stepper) OR Sled B (`MG90S` servo).*

---

## 3. Single-Printer (Zero AMS) Bambu Lab A1 Print Plan

| Batch / Nozzle | Parts | Material & Slicer Settings | Est. Print Time |
|---|---|---|---|
| **Plate A — `0.4 mm` Stoneware** | `1× vessel_atelier`, `1× pebble_tray_lid` | Matte Bone / Terracotta PLA · `0.20 mm` layers · **Contour Fuzzy Skin (`0.12 / 0.12 mm`) on `vessel_atelier` outer wall only** (mask inner `Ø69 mm` bore!) · Zero supports | ~2.5 hrs |
| **Plate B — `0.4 mm` Internal Chassis** | `1× puck1` (A or B), `1× puck2`, `1× puck3`, `1× sled_28byj48`, `1× cam_28byj48`, `1× push_carriage` | Matte Charcoal PETG · `0.20 mm` layers · `15%` gyroid infill · Zero supports (only optional minimal support under `push_carriage` arm) | ~1.8 hrs |
| **Plate C — `0.2 mm` Overnight Batch (Print 15–20 sets/week!)** | `3× petal_inner`, `3× petal_outer`, `1× diffuser_dome` (Translucent Ivory) + `1× calyx_chalice`, `1× led_piston`, `1× stem_leaf_accent` (Sage/Charcoal) | Translucent Ivory PETG/PLA + Matte Sage PETG · `0.10 mm` layers · Print petals angled `45°` with brim | ~0.7 hrs/set *(batched!)* |

**Total per-unit print time**: **~4.5–5.0 hrs** (~95–105 g filament, ~₹130/unit) → supports **3–4 assembled units/day on 1 Bambu A1**!

---

## 4. Parametric Design Variables & Verified Clearances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `BORE_DIA` / `PUCK_CLEARANCE` | `69.00 mm` / `0.30 mm` | Universal slip-fit 3-puck stack (`Ø68.40 mm` OD) across all *Atelier* & *Sprouts* vessels |
| `STEM_COLLET_BORE` | `6.15 mm` | Calibrated split-collet clamp for off-the-shelf `Ø6.0 mm` carbon/brass tubing (verify via coupon!) |
| `DZ_MAX` / `L_CAM` | `±2.50 mm` / `5.00 mm` | Exact `±30.0°` (`60.0°` total) bloom sweep; `24.8°` max barrel-cam overhang (zero supports!) |
| `PIN_DIA` / `SOCKET_BORE` | `1.80 mm` / `2.10 mm` | `0.2 mm`-nozzle concealed micro-pivots inside `Ø24.4 mm` chalice (`1.55 mm` snap throat) |
| `vessel_wall_front` | `≥ 2.52 mm` | `6 × 0.42 mm` walls; tested for invisible `TTP223` through-wall capacitive touch |

---

## 5. Current Status
- **Current Phase**: CAD Complete & Verified (`82/82` static + multi-pose OpenCASCADE Boolean checks = `0.0000 mm³`; `16/16` single-solid watertight STLs; `0` non-manifold edges in Blender `mesh_audit.py`). Ready to order Bangalore parts & print Step 2 coupons!
- **Active Files**:
  - Product Vision: [`PRODUCT_VISION.md`](PRODUCT_VISION.md)
  - Bangalore BOM & Wiring: [`BOM_BANGALORE.md`](BOM_BANGALORE.md)
  - Parametric Builder: [`build_bloomcore_v3.py`](build_bloomcore_v3.py)
  - Firmware: [`firmware/bloomcore_slim_lotus.ino`](firmware/bloomcore_slim_lotus.ino)
  - FreeCAD Master: [`model.FCStd`](model.FCStd)
  - Assembly STL: [`model.stl`](model.stl) + 16 individual print STLs
  - Previews: [`previews/diagnostic_views.png`](previews/diagnostic_views.png)

---

## 6. Iteration Log & Learnings

### Iteration 1.0 - 2026-11-30
- **Changes Made**:
  - Designed the full **BloomCore v3 Universal Slim 3-Puck Platform** (`Ø69.0 mm` bore, `Ø76–81.6 × 76 mm` stoneware vessel with bottom Maker's Mark and invisible front `TTP223` pocket) + **Atelier Slim Lotus (SKU A1)** topper.
  - Replaced bulky 3D-printed stem/pushrod mechanics with an off-the-shelf `Ø6.0 mm` carbon/brass tube + `Ø1.0 mm` straight stainless steel push-pull rod driven by a whisper-quiet upright `28BYJ-48` stepper + self-locking sinusoidal barrel cam (`cam_28byj48`, max slope `24.8°`).
  - Built full dual-power drop-in support (`puck1_usbc_ballast` + `puck1_battery_lipo` for `103450` LiPo + `TP4056` + gated `MT3608`) and swappable actuator sleds (`sled_28byj48` + `sled_mg90s`).
  - Wrote companion ESP32-C3 firmware (`firmware/bloomcore_slim_lotus.ino`) supporting touch rituals, Pomodoro, automatic LDR sunset Moonflower mode, zero-current coil power-down, and cordless MOSFET boost gating.
- **OpenCASCADE Collision & Watertight Audit Learnings**:
  - Verified **82 pairwise interference checks** (22 static including real `28BYJ-48`, `ESP32-C3`, `ULN2003`, `103450` LiPo, and `Ø6 mm` tube envelopes + 60 dynamic checks across `dz ∈ {-2.50, -1.25, 0.00, +1.25, +2.50} mm`) — resolved 6 real interferences before printing (puck3 cleats vs motor ears, carriage arm routing clear of both guide rail and lid collet, calyx double-step inner bowl wall thickness, curved bowl wall clearance on petal pivot pin tips, stepped diffuser-dome retention teeth, and single-solid rear C-strap on `sled_28byj48`). Final result: **`0.0000 mm³`** across all 82 pairs and **`0` non-manifold edges**.
- **Next Steps**:
  1. Print the 30-minute test coupons in [`../bloomcore_v3_coupons/`](../bloomcore_v3_coupons/PROJECT_LOG.md) today and record winning clearances.
  2. Order the Starter Prototype Cart from [`BOM_BANGALORE.md`](BOM_BANGALORE.md) (Robu.in + Probots Bangalore + Amazon.in).
  3. Print & burn-in **Unit #001** (200+ bloom cycles), log physical fit notes here, then build **SKU #2 (*Sprouts* Snappy Venus Flytrap)** onto this exact same 3-puck chassis!

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `bloomcore_slim_lotus_a1_plates.3mf` (4 plates (0.4 mm stoneware, 0.4 mm chassis, 0.2 mm 6x petals/calyx/dome, optional LiPo/MG90S variants)).
