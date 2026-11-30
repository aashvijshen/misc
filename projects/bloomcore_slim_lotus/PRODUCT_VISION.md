# BloomCore — Master Product Vision & Platform Architecture (v3)

> **Living Strategy Document** · Created `2026-11-27` · Base: Bangalore, India
> **Companion Docs**: [`BOM_BANGALORE.md`](BOM_BANGALORE.md) · [`PROJECT_LOG.md`](PROJECT_LOG.md) · Test Coupons: [`../bloomcore_v3_coupons/PROJECT_LOG.md`](../bloomcore_v3_coupons/PROJECT_LOG.md)

---

## 1. Brand Thesis: Why BloomCore Exists
Most desktop electronics look like cold plastic gadgets, and most 3D-printed kinetic toys look chunky, noisy, and obviously hobbyist. **BloomCore** builds **living mechanical botanicals**—kinetic desk objects that move silently, organically, and meaningfully in response to touch, light, time, presence, or room atmosphere.

### Core Design Laws (Non-Negotiable)
1. **Sleekness Over 100% 3D Printing**: Use FDM 3D printing where it excels (sculptural stoneware vessels, delicate `0.2 mm`-nozzle backlit petals, snap-fit internal pucks) and use commodity non-printed hardware where FDM fails (`Ø6 mm` carbon fiber / brushed brass stems, `Ø1.0 mm` straight stainless steel push-wires, braided Dyneema tendons, real river pebbles / preserved moss).
2. **Zero Visible Mechanisms**: No pregnant stem bulges, no exposed gear-crown towers, no visible screws, no cartoon button blisters. Every actuator and wire hides inside the slim `Ø78 mm` vessel or inside the `Ø6 mm` stem tube.
3. **Quiet = Premium**: Default away from loud buzzing plastic servos (`55 dB`) toward whisper-quiet `28BYJ-48` steppers (`~32 dB`) in the India DTC Essential tier and `N20-M4` / `TMC2208` silent linear drives (`~0 dB`) in the Pro tier.
4. **Ship Fully Assembled, Built on One Printer**: Every SKU is engineered for **zero AMS**, **≤ 5.5 hrs print time**, **≤ 8 min assembly**, and **batch `0.2 mm` nozzle petal production** so a single Bambu Lab A1 can profitably ship 40–80 finished units/month.

---

## 2. Two Distinct Product Lines (One Shared Internal Platform)

Both lines drop into the **exact same `Ø69.0 mm` internal bore**, sharing the Power Puck, Electronics Tray, firmware core, and future custom PCB—differing only in vessel shell aesthetic and plant topper species.

### Line A — **BloomCore *Atelier*** *(Minimalist Botanical Art)*
- **Design Language**: Muji / Teenage Engineering / MoMA Design Store. Architectural ceramic-feel vessels (Fuzzy-Skin matte bone, raw terracotta, basalt black, sage), brushed brass or matte-black carbon stems, `0.2 mm`-nozzle frosted translucent petals glowing at `2200–2700K`, hidden capacitive touch through the vessel wall. **Zero cartoon faces.**
- **Positioning**: Functional kinetic lighting, ambient wellness, and emotional gifts.
- **Target Pricing**: India DTC **₹3,499 – ₹5,499** · Global/Pro later **\$79 – \$149**.
- **SKU Roadmap**:
  1. **SKU A1 — Slim Lotus / Moonflower** *(Anchor SKU — Current Build)*: Ultra-slim `Ø6 mm` stem + `Ø22 mm` smooth chalice calyx + 6 backlit frosted petals. Works standalone as a touch-reactive focus/night-blooming lamp (LDR sunset auto-bloom), and upgrades seamlessly with a drop-in I2C `SCD41` CO₂ sensor (*"Atmosphere Bloom"* — wilts when room air is stuffy, revives when you crack a window).
  2. **SKU A2 — Continuum Sunflower**: Flexible 3-tendon bending stem (no robotic neck turret). 4 tiny quadrant LDRs follow a desk lamp or phone flashlight, plus Wi-Fi **"Shared Sun"** mode (tracks a loved one's live sun arc in another city & glows amber at their sunset).
  3. **SKU A3 — Oculus Calla Lily (Watcher)**: Glossy black center or completely stealth **`HLK-LD2450` 24 GHz mmWave radar** hidden behind the pot wall (tracks X/Y room presence up to 6 m with **zero camera privacy anxiety**). Gently leans toward you or aims a warm reading spotlight.
  4. **SKU A4 — Zen Fiddlehead Fern**: Single-piece compliant TPU/PETG spiral fern that uncurls and curls on a 4-7-8 guided breathing rhythm.

### Line B — **BloomCore *Sprouts*** *(Sleek Playful Desk Companions)*
- **Design Language**: Playful, expressive, viral-friendly desk pets—keeping clean modern proportions (slim stems, smooth matte shells, crisp tactile character, zero visual clutter).
- **Positioning**: High-hook giftable desk companions and short-form video (Reels/Shorts) demand engines.
- **Target Pricing**: India DTC **₹2,299 – ₹3,499** · Global later **\$49 – \$79**.
- **SKU Roadmap**:
  1. **SKU S1 — Snappy Venus Flytrap** *(Next SKU after Slim Lotus)*: Compliant curved lobes + real fine copper/brass trigger hairs (capacitive touch or `VL53L0X` laser ToF). Mimics real *Dionaea* biology (1st touch = twitch, 2nd touch = crisp elastic-assisted *SNAP*).
  2. **SKU S2 — Shy Mimosa (*Mimosa pudica*)**: Ultra-delicate wire-like stem with living-hinge fern fronds that fold sequentially when brushed or on a loud clap, then slowly unfurl.
  3. **SKU S3 — Pitcher Plant (*Nepenthes*) Valet**: Sculptural desk catch-all whose lid opens with a warm interior glow when your hand approaches to drop rings, AirPods, or keys.

---

## 3. The "BloomCore v3" Universal Slim Chassis Standard

Every future vessel and plant topper conforms to this **3-Puck Vertical Stack** inside a **`Ø69.0 mm` inner bore** (`Ø78–80 mm` max outer vessel diameter × `76 mm` tall — **46% smaller desk footprint** than v2's `106 mm` pot):

### Puck 1 — Dual-Mode Power Puck (`Ø68.4 × 22.0 mm`, `Z = 3.0–25.0 mm`)
- **Variant 1A — USB-C Tethered (Default for Always-On Wi-Fi / Night Lamps)**:
  - Holds `~140 g` of M10/M12 steel washers (or sand/shot) in twin ballast pockets for premium ceramic heft, plus rear `USB-C` strain-relief channel directly aligned to the MCU.
- **Variant 1B — Cordless Rechargeable**:
  - Drops into the **exact same `Ø68.4 × 22.0 mm` envelope**.
  - Houses a flat **`103450` (2000 mAh, `50 × 34 × 10 mm`)** or **`603450` (1100 mAh, `50 × 34 × 6 mm`)** 3.7V protected LiPo pouch + **`TP4056` USB-C charger** + **MOSFET-gated `MT3608` 5V boost** (switched ON by `GPIO1` only while moving/glowing, avoiding `IP5306` light-load shutoff so deep-sleep plants last **1–4 weeks per charge**).

### Puck 2 — Breakout Electronics Tray → Future Custom PCB (`Ø68.4 × 18.0 mm`, `Z = 25.0–43.0 mm`)
- **Phase 1 (Current — Off-the-Shelf Breakouts)**:
  - Snap-in MCU cradle (`23.0 × 18.5 mm`): fits `ESP32-C3 SuperMini` or `ESP32-S3 SuperMini`.
  - Universal driver pocket (`36.0 × 33.0 mm`): fits stock `ULN2003` (`28BYJ-48` driver), `DRV8833`, or `TMC2208` sub-carrier.
  - Front wall-hugging capacitive slot: presses a **`TTP223` (`15 × 11 mm`)** flush against the `2.52 mm` vessel wall for completely invisible touch control.
  - Reserved I2C/UART bay (`GPIO8` SDA / `GPIO9` SCL): plug-in space for `VL53L0X`, `SCD41`, or vertical `HLK-LD2450` radar.
- **Phase 2 (Scale — Custom Circular JLCPCB PCB)**:
  - Once 2+ SKUs are validated with paying customers, replace Puck 2's breakout tray with a single **`Ø65 mm` circular carrier PCB** (~₹180–₹250/unit in 50+ qty) integrating USB-C, ESP32-C3/S3, silent motor driver, gated battery charging, capacitive touch pad, and JST-SH plugs—with **zero changes to vessels or toppers**.

### Puck 3 — Species Mechanical Cartridge (`Ø68.4 × 27.0 mm`, `Z = 43.0–70.0 mm`)
- Standardized **`Ø6.0 mm` split collet stem clamp** centered at `(X=0, Y=0)` + universal **`44 × 32 mm` drop-in actuator sled bay**.
- **Swappable Sleds** (zero pot/stem/petal reprint needed):
  - **Essential Quiet Sled (`sled_28byj48`)**: Flat-mounted `28BYJ-48` stepper (`Ø28 × 19 mm`) with compact rack-and-pinion / crank yoke driving the `Ø1.0 mm` push-pull stainless steel wire (`±5.0 mm` stroke, `0.02 mm` resolution, whisper quiet).
  - **Fast / Snap Sled (`sled_mg90s`)**: Upright `MG90S` metal-gear servo for quick-snap SKUs (Venus Flytrap) or rapid bench testing.
  - **Pro Silent Sled (`sled_n20_linear`)**: `N20-M4` lead-screw motor + `DRV8833` (or micro lead-screw stepper + `TMC2208`) for 0 dB luxury retail.

---

## 4. Cheap (India DTC) vs. Pro (Global) Tier Strategy

| Layer | Essential Tier (India DTC) | Pro Tier (Global / Premium) |
|---|---|---|
| **MCU** | `ESP32-C3 SuperMini` (~₹210) | `ESP32-S3 SuperMini` (~₹480) |
| **Actuator** | `28BYJ-48` + `ULN2003` (~₹138) or `MG90S` (~₹165) | `N20-M4` + `DRV8833` (~₹500) or `TMC2208` micro-stepper (~₹650) |
| **Interaction** | Invisible `TTP223` wall touch (~₹10) + `LDR` (~₹10) | `VL53L0X` (~₹119), `HLK-LD2450` mmWave (~₹959), or `SCD41` CO₂ |
| **Power** | USB-C + steel ballast (~₹40) | `103450` LiPo + `TP4056` + gated `MT3608` (~₹320) |
| **Est. Unit COGS** *(incl. ~95 g filament)* | **~₹650 – ₹850** | **~₹1,800 – ₹2,500** |
| **Target Retail (Gross Margin)** | **₹2,999 – ₹3,999 (~73–78% GM)** | **₹6,999+ / \$89–\$149 (~72–78% GM)** |

---

## 5. Single-Printer (Bambu Lab A1, Zero-AMS) Production Playbook

- **Nozzle-Batching Rhythm**:
  - **Weekly `0.2 mm` Nozzle Batch (Overnight)**: Print **15–20 complete petal + calyx sets** (`0.08–0.10 mm` layer height) in translucent pearl / frosted ivory PLA or PETG on one plate. Never swap nozzles per customer order.
  - **Daily `0.4 mm` Nozzle Runs**: Print Fuzzy-Skin stoneware vessels + internal 3-puck chassis (~4.0–4.8 hrs/unit).
- **Throughput Target**: **3–4 complete units/day** → **60–80 finished units/month** (~₹2.0L–₹3.0L/month revenue capacity before purchasing Printer #2).
- **Assembly Time Target**: **≤ 8 minutes/unit** (snap-in pucks, collet-clamped `Ø6 mm` tube, drop-in petals locked by the translucent diffuser dome—zero glue, zero cut-filament pins).
