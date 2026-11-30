# BloomCore v3 Slim Lotus — Bangalore Starter Shopping List & Wiring Guide

> **Status**: Ready to Order · All components verified against Bangalore/India suppliers (`Robu.in`, `Probots.co.in` [Bangalore], `Amazon.in`, and `SP Road`).
> **Note**: You do **NOT** need to wait for these parts to start printing—begin immediately with the 30-minute physical test coupons in [`../bloomcore_v3_coupons/`](../bloomcore_v3_coupons/PROJECT_LOG.md) to dial in your Bambu A1 `0.2 mm` and `0.4 mm` tolerances first.

---

## 1. Starter Prototype Cart (Order Today — Builds 2–3 Complete Units)

Estimated single-plant **Essential Tier COGS** (USB-C, quiet `28BYJ-48` stepper): **~₹720–₹840** (incl. ~95 g filament).
*(Total initial cart is slightly higher because tubes, wires, switches, and packs cover 5–10 future plants.)*

### A. Electronics (Robu.in + Probots Bangalore)

| # | Component | Exact Spec & CAD Fit | Qty to Buy | Est. Unit Cost | Where to Buy (BLR) |
|---|---|---|---|---|---|
| 1 | **Microcontroller** | **ESP32-C3 SuperMini** (`22.5 × 18.0 mm`, Native USB-C, Wi-Fi/BLE). *Buy unsoldered headers so wires solder flush inside Puck 2.* | 2 pcs | ~₹190–₹240 | [Robu.in](https://robu.in/product/pro-mini-wifi-bluetooth-development-board-pin/) · Probots · Amazon.in |
| 2 | **Quiet Actuator (Default)** | **`28BYJ-48` 5V Stepper + `ULN2003` Driver** (`Ø28 × 19 mm` pancake body, `Ø5 mm` double-D shaft). Whisper-quiet (~32 dB) compared to servo buzz. | 2 sets | ~₹138 / set | [Probots.co.in (BLR)](https://probots.co.in/) · Robu.in |
| 3 | **Fast Actuator (Optional Swap)** | **`MG90S` Metal-Gear Micro Servo** (`22.8 × 12.2 mm`). *Buy 1 if you want to compare servo speed vs. stepper silence—or save it for SKU #2 Venus Flytrap!* | 1–2 pcs | ~₹165 | [Robu.in](https://robu.in/product/mg90s-9g-servo-metal-gear/) · Probots |
| 4 | **Invisible Wall Touch Sensor** | **`TTP223` Capacitive Touch Module** (`15 × 11 mm`, red micro PCB). Senses finger touch right through the `2.52 mm` PLA vessel wall—zero visible buttons! | 1 pack (2+ pcs) | ~₹19 / 2 pcs | [Robu.in](https://robu.in/s/?q=TTP223) · Probots |
| 5 | **Warm Core Glow LED** | **`WS2812B` 5050 RGB LED Breakout** (small round/square 1-pixel breakout, `≤ Ø10 mm`, or cut 1 pixel from a 5V strip). | 1 pack (10 pcs) | ~₹179 / 10 pcs (~₹18/plant) | [Robu.in](https://robu.in/s/?q=WS2812B) |
| 6 | **Auto Night-Bloom Light Sensor** | **`5 mm` LDR Photoresistor + `10 kΩ` resistor** (enables automatic sunset Moonflower blooming). | 1 pack (5–10 pcs) | ~₹20 / pack | Robu.in / Probots / SP Road |
| 7 | **Flexible Internal Stem Wire** | **`30 AWG` Silicone Stranded Wire** (red, black, yellow/white — ultra-limp so wires never resist petal movement inside the `Ø4 mm` tube bore). | 1–2 m each | ~₹80 total | [Robu.in](https://robu.in/product-category/24-to-30-awg/) |

### B. Sleek Non-Printed Mechanical Hardware (Buy Once → Lasts 10–100 Plants)

| # | Component | Exact Spec & CAD Fit | Qty to Buy | Est. Cost | Where to Buy (BLR) |
|---|---|---|---|---|---|
| 8 | **Ultra-Slim Stem Tube** | **Hollow Carbon Fiber Tube `6.0 mm OD × 4.0 mm ID × 1000 mm`** *(matte black)* **OR** `6.0 mm OD × 4.0 mm ID` Brushed Brass Tube. *One `1000 mm` stick yields **9 stems** (`105 mm` each)! Cut with a fine hacksaw/rotary wheel + mask when cutting carbon.* | Pack of 2 sticks | ~₹350–₹500 (~₹25/stem) | [Robu.in Carbon Tubes](https://robu.in/product-category/carbon-fiber-tubes-and-rods/) · SP Road (brass) |
| 9 | **Bi-Directional Push-Pull Core** | **`1.0 mm` Straight Stainless Steel Spring Wire / Rod** *(or `1.0 mm` stainless TIG filler rod — buy straight sticks, NOT tightly coiled wire, so it glides straight with zero friction inside the `Ø4 mm` bore!)* | 5–10 rods (`300–500 mm`) | ~₹150–₹250 (~₹8/plant) | [Amazon.in](https://www.amazon.in/s?k=1mm+stainless+steel+rod+straight) · SP Road |
| 10 | **Fasteners & Limit Stop** | **`M2` & `M3` Machine Screw + Nut Assortment** (`M2×6`, `M2×8`, `M3×8`) + **Mini Micro Limit Switch** (optional for auto-homing `28BYJ-48`, or use gentle mechanical endstop homing). | 1 box | ~₹200 | Amazon.in · SP Road |
| 11 | **Base Heft & Feet** | **`10 mm` Self-Adhesive Silicone Bumper Pads** (3 per pot) + **`M10`/`M12` Steel Washers** (~140 g per USB-C pot). | 1 pack | ~₹120 | Amazon.in · Local hardware |
| 12 | **Luxury Top Dressing *(Optional)*** | **Mini Polished Black/White River Pebbles (`5–8 mm`)** or **Preserved Reindeer Moss** (instantly erases the "3D-printed soil" look!). | 1 small bag | ~₹150 | Amazon.in · Lalbagh/HSR nurseries |
| 13 | **Filaments (Zero AMS)** | 1. **Matte Bone / Terracotta / Basalt PLA** (vessel + lid — `0.4 mm` nozzle w/ Fuzzy Skin)<br>2. **Translucent Ivory / Natural / Pearl PETG or PLA** (petals + diffuser dome — `0.2 mm` nozzle)<br>3. **Matte Charcoal / Black PETG** (internal 3-puck chassis + calyx). | Standard 1 kg spools | ~₹130 filament/unit | Wol3D / Bambu / eSUN (Amazon.in / Robu) |

---

## 2. Optional Add-On Carts (Same Chassis, Zero Shell Reprint!)

### A. Cordless Rechargeable Puck Add-On (~₹320/plant)
Order these when you're ready to test **Puck 1B (Battery Variant)**:
- **`3.7V 103450` (2000 mAh, `50 × 34 × 10 mm`)** or **`603450` (1100 mAh, `50 × 34 × 6 mm`)** LiPo Pouch with built-in protection PCB (~₹250–₹330 — Robu.in / Probots / SP Road). *(Note: Do NOT buy `18650`—its `65–70 mm` holder length exceeds our slim `Ø68.4 mm` bore!)*
- **`TP4056` USB-C 1A Li-Ion Charger Module** (~₹20–₹40 — Robu.in).
- **`MT3608` 2A Step-Up Boost Module** (~₹39 — Robu.in, trim potentiometer to `5.0V` BEFORE connecting ESP32/LED!).
- **`IRLZ44N`** or **`AO3400`** Logic-Level N-MOSFET (~₹38 — Robu.in) + `10 kΩ` gate pull-down resistor (cuts `5V` boost power to `0 mA` during sleep; avoids `IP5306` light-load auto-shutoff!).

### B. Pro / Future SKU Expansion Modules (Order Later)
- **Pro 0 dB Linear Actuator**: `N20-M4 × 55 mm` Lead-Screw Motor (~₹419, Robu) + `DRV8833` (~₹79, Robu) — drops straight into Puck 3's sled bay.
- **SKU #2 (Venus Flytrap)**: `VL53L0X` Laser Time-of-Flight sensor (~₹119, Robu) + `0.5 mm` bare copper wire for trigger hairs + `0.35 mm` braided PE fishing line (Amazon.in).
- **SKU #3 (Oculus Watcher)**: `HLK-LD2450` 24 GHz mmWave X/Y radar (~₹959 incl. GST, Probots Bangalore) — mounts invisibly behind the vessel wall.
- **Atelier Atmosphere Upgrade**: `SCD41` CO₂ sensor (I2C on `GPIO8`/`GPIO9`).

---

## 3. Standardized `ESP32-C3 SuperMini` Wiring Map (Puck 2)

All BloomCore v3 plants share this pin assignment so firmware and future PCBs stay compatible across *Atelier* and *Sprouts*:

| Subsystem | `ESP32-C3 SuperMini` Pin | Notes |
|---|---|---|
| **`28BYJ-48` (`ULN2003` IN1–IN4)** | **`GPIO5`, `GPIO6`, `GPIO7`, `GPIO10`** | 4-pin half-step silent sequence; coils de-energize after move (`0 mA` hold draw!) |
| ***(Alt)* `MG90S` Servo Signal** | **`GPIO5`** | Uses same actuator header when Sled B (`sled_mg90s`) is installed |
| **Invisible Wall Touch (`TTP223` OUT)** | **`GPIO3`** | `ACTIVE_HIGH` touch tap (`1×` toggle bloom/mode, `2×` timer/lamp, `hold` sleep) |
| **Warm Core LED (`WS2812B` DIN)** | **`GPIO4`** | Routed with `5V` & `GND` (`3× 30 AWG` silicone wires) up the `Ø6 mm` tube |
| **Sunset Light Sensor (`LDR`)** | **`GPIO0` (`A0`)** | Voltage divider (`3V3 → LDR → GPIO0 → 10kΩ → GND`) |
| **Battery Boost Enable *(Cordless only)*** | **`GPIO1`** | Drives MOSFET gate to power `MT3608` 5V rail only when moving/lit |
| **Limit / Home Switch *(Optional)*** | **`GPIO2`** | `INPUT_PULLUP`; detects bottom-of-stroke home position |
| **Expansion I2C Bus (Reserved)** | **`GPIO8` (`SDA`), `GPIO9` (`SCL`)** | Plug-and-play for `VL53L0X`, `SCD41` CO₂, or `Person Sensor` |
