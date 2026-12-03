# Snapscape Box 02: Midnight Izakaya Alley — Assembly & Lighting Setup Guide

> **Zero soldering · Zero wire origami · Zero mid-print pauses · Zero silicone dots**  
> All four Box 02 heroes share one compact hardware kit (`8× 8×3 mm` N52 magnets, `2× CR1632` coin cells, `2× 5 mm` Warm-White diffused LEDs) and one universal **`11.0 mm` straight-leg LED trim length**.

---

## 1. Hardware & Tools Checklist

### Hardware (Per Box 02 Kit)
| Qty | Item | Spec | Used In |
| :---: | :--- | :--- | :--- |
| **8×** | **Neodymium Disc Magnets** | `8.0 × 3.0 mm` N52 (Ni-Cu-Ni) | `2×` each in Roof, *Noren* Doorway, *Shoji* Frame, Vending Machine |
| **2×** | **Lithium Coin Cells** | **`CR1632`** (`Ø16.0 × 3.2 mm`, `3.0 V`) | `1×` *Nagachochin* Lantern, `1×` Vending Machine *(~25 hr continuous ≈ 50–100 evenings!)* |
| **2×** | **Warm-White LEDs** | **`5 mm` Diffused Warm-White** (`3.0 V`, `2.54 mm` pitch) | `1×` *Nagachochin* Lantern, `1×` Vending Machine |

### Tools Needed
- **Flush cutters or nail clippers** *(to snip LED legs to `11.0 mm`)*
- **Fine-tip Sharpie** *(optional — handy to dot the `-` cathode side of the LED before trimming both legs to equal length)*
- **Small dab of CA / superglue** *(optional — only if you want the permanent magnetic backplates / roof corbels / shelf trims locked permanently; do **NOT** glue the *Chochin* equator or Vending backplate so you can swap `CR1632` batteries later!)*

---

## 2. How the Zero-Solder Window-Blade Switch Works

Standard `5 mm` LED legs are spaced **`2.54 mm`** apart, while a `CR1632` battery is **`3.20 mm`** thick. When you drop the **completely straight, unbent** LED legs over the battery, they straddle both faces like a gentle spring clothespin (~`1.1 N` self-wiping contact force):

```text
  ON (Push Tab IN Flush):               OFF (Pull Tab OUT 5.0 mm):
  ────────────────────────              ──────────────────────────
    + leg  │[CR1632]│  - leg              + leg  │[CR1632]│ [0.6mm PLA] │ - leg
           │  +   - │◄── snaps through           │  +   - │   insulator │◄── lifted
           │        │    open window             │        │   25° ramp  │    cleanly
           └────────┘    onto battery            └────────┘             │    off coin
```

- **Flat PEI-bed side of every switch blade** always faces the **`CR1632` battery (`-` side)**.
- **Beveled `25°` ramp & raised grip-tab side** always faces **outward toward the `-` LED leg**.
- Because the blade glides **perpendicular** across the smooth side of the wire (never head-on into the cut tip), it never snags or bends the LED legs.

> **Important Polarity Tip (Read Before Trimming!):**  
> Before you snip both LED legs to `11.0 mm`, look closely at the `5 mm` LED:
> - **Longer leg = `+` (Anode / Positive)**
> - **Shorter leg = `-` (Cathode / Negative)** — also marked permanently by a **flat edge molded onto the round plastic rim** of the LED (and the larger metal anvil flag visible inside the dome).  
> Put a tiny Sharpie dot on the `-` side of the plastic rim before cutting so you can tell polarity in 1 second after trimming!

---

## 3. Step 0 — 7-Minute Test Jig & `11.0 mm` LED Leg Trim *(Do This First!)*

Before assembling the lantern or vending machine, print and test the 3 tiny test pieces from Plates 1 & 4:
- `LED_Switch_Test_Jig` *(Plate 4 — Warm Ivory)*
- `LED_Switch_Test_Cap` *(Plate 4 — Warm Ivory)*
- `LED_Test_Blade` *(Plate 1 — Matte Charcoal)*

1. **Trim both LED legs to `11.0 mm`:** Lay the LED flat against the **`11.0 mm` trim-gauge groove** carved into the front exterior wall of `LED_Switch_Test_Jig` (align the bottom of the LED's plastic rim with one end of the groove) and snip both legs cleanly flush with the other end. Keep both legs **100% straight**.
2. **Dry-fit the switch blade:** Slide `LED_Test_Blade` in and out of the side slot of `LED_Switch_Test_Jig` 3–4 times to burnish any tiny FDM seam. Make sure its **flat PEI-bed side faces inward toward the battery pocket** and its **raised grip tab / `25°` ramp faces outward**. Leave the blade **pulled OUT `5 mm` (OFF)**.
3. **Insert the `CR1632`:** Drop the `CR1632` straight into the vertical pocket with its **`+` (smooth lettered) face toward the front snip-gauge wall** and its **`-` (textured) face toward the blade slot**.
4. **Insert the trimmed `5 mm` LED:** Thread the two straight `11.0 mm` legs through the two holes in `LED_Switch_Test_Cap` (so the LED rim seats snugly inside the cap pocket), orient the **`-` (flat-rim) leg on the blade-slot side**, and press straight down so the two legs straddle both faces of the `CR1632`.
5. **Test the click:**
   - **Push `LED_Test_Blade` IN flush → LED glows warm white (`ON`)!**
   - **Pull `LED_Test_Blade` OUT `5.0 mm` → LED turns completely off (`OFF`, zero flicker)!**

Once verified, pull the `CR1632` and LED back out — they're ready to drop straight into the *Chochin* or *Vending Machine*!

---

## 4. Step 1 — Equatorial-Split *Nagachochin* Lamp & *Kawara* Roof Assembly

### Parts Used
- **Roof Eave:** `Roof_Eave_Tiles` *(P1)*, `Roof_Eave_Back` *(P1)*, `Roof_Corbel_Hinoki` *(P2)*, `2× 8×3 mm` magnets
- ***Nagachochin* Lantern:** `Chochin_Ivory_Core` *(P4)*, `Chochin_LED_Bridge` *(P4)*, `Chochin_Switch_Blade` *(P1)*, `Chochin_Lower_Shell` *(P4)*, `Chochin_Upper_Shell` *(P4)*, `Chochin_Red_Band` *(P3)*, `Chochin_Top_Cap` *(P3)*, `Chochin_Bot_Cap` *(P3)*, `1× CR1632`, `1× 11 mm`-trimmed `5 mm` LED

### A. Assemble the Glowing *Nagachochin* Core
1. **Pre-slide the rear blade:** Slide `Chochin_Switch_Blade` into the vertical blade track on `Chochin_Ivory_Core` (`flat PEI-bed face inward toward the coin pocket`, `ribbed rear pinch-paddle & 25° ramp facing outward`). Pull it `5 mm` outward (`OFF`).
2. **Drop in the `CR1632`:** Slide the `CR1632` straight down into the open-top pocket of `Chochin_Ivory_Core` with the **`-` (textured) face against the switch blade** and the **`+` (smooth lettered) face on the opposite wall**.
3. **Seat the trimmed `5 mm` LED:** Thread the two straight `11.0 mm` legs through `Chochin_LED_Bridge` (rim seated in the pocket), match the **`-` (flat-rim) leg to the switch-blade side**, and press straight down over the `CR1632` until `Chochin_LED_Bridge` rests cleanly on top of `Chochin_Ivory_Core`.
4. **Quick glow check:** Push the ribbed rear paddle **IN flush** → LED lights up! Pull **OUT `5 mm`** → LED turns off!

### B. Snap the Authentic Ribbed Shell Around the Core
1. **Attach the bottom half:** Slide `Chochin_Lower_Shell` up onto the bottom half of `Chochin_Ivory_Core`'s equatorial wings, then snap petite `Chochin_Bot_Cap` onto the bottom neck (`Ø10.9 mm`).
2. **Seat the flush crimson center band:** Slip the C-split `Chochin_Red_Band` cleanly around the equator, aligning its **rear `1.05 mm` slit right over the stem of `Chochin_Switch_Blade`** so the ribbed pinch-paddle exits cleanly out the back.
3. **Close the top half:** Slide `Chochin_Upper_Shell` down over the LED dome onto the upper equatorial wings so it kisses `Chochin_Red_Band` flush, then snap petite `Chochin_Top_Cap` (with the hanging bail) onto the top neck. *(Keep the top/equator friction-fit — no glue — so swapping the `CR1632` takes 5 seconds!)*

### C. Assemble the *Kawara* Roof Eave & Hang the Lantern
1. Drop `2× 8×3 mm` magnets into the blind pockets of `Roof_Eave_Back` *(rear `0.40 mm` matte PLA skin stays against the fridge)*.
2. Plug the 3 horizontal arms of `Roof_Corbel_Hinoki` into the 3 rear sockets on the lower apron of `Roof_Eave_Tiles`, then press `Roof_Eave_Back` onto the 4 alignment pins *(optional tiny CA glue dab on the pins)*.
3. Mount the roof eave on the fridge directly above the *Noren* doorway, and slip `Chochin_Top_Cap`'s miniature bail onto the **left-hand Hinoki hook** with the ribbed switch paddle facing **rearward toward the fridge door** (100% invisible from front/3/4 views!).
4. **Daily ON/OFF toggle:** Reach a finger behind the crimson center band (there is `~13 mm` of air clearance behind the lantern) — **push the ribbed paddle IN flush = ON**, **pull BACK `5.0 mm` = OFF**.

---

## 5. Step 2 — Glowing Retro Japanese Street Vending Machine Assembly

### Parts Used
- **Cabinet & Light Core:** `Vending_Back_Charcoal` *(P1)*, `Vending_Switch_Blade` *(P1)*, `Vending_Upper_Ivory` *(P4)*, `Vending_Diffuser_Plate` *(P4)*, `Vending_Lower_Red` *(P3)*, `2× 8×3 mm` magnets, `1× CR1632`, `1× 11 mm`-trimmed `5 mm` LED
- **3D Miniature Drinks & UI Details:** `Vending_Shelf_Top` *(P2 — Hinoki Amber)*, `Vending_Shelf_Mid` *(P3 — Vermilion Red)*, `Vending_Shelf_Bot` *(P5 — Deep Indigo)*, `Vending_UI_Upper` *(P1)*, `Vending_Coin_Dial` *(P1)*, `Vending_Chute_Flap` *(P1)*

### A. Wire-Free Lighting Core & Magnets (`Vending_Back_Charcoal`)
1. **Load magnets:** Drop `2× 8×3 mm` magnets into the two lower blind pockets of `Vending_Back_Charcoal`.
2. **Load `CR1632`:** Drop the `CR1632` flat into the upper circular cradle with **`+` (smooth lettered face) DOWN against the Charcoal backplate** and **`-` (textured face) UP facing you**.
3. **Insert switch blade:** Slide `Vending_Switch_Blade` into the horizontal slot right above the battery (`flat PEI-bed face DOWN against the '-' battery face`, `beveled 25° ramp & raised thumb-catch tab UP facing you`, exiting to the right). Pull it `+5 mm` right (`OFF`).
4. **Drop in trimmed `5 mm` LED:** Orient the `11.0 mm`-trimmed LED pointing **straight UP** into the light box with its **`-` (flat-rim) leg UP facing you** (on top of the blade) and its **`+` leg DOWN** (sliding behind the coin onto the `+` face).
5. **Quick glow check:** Push `Vending_Switch_Blade` **IN (left) = ON**; pull **OUT (`+5 mm` right) = OFF**!

### B. Snap Together the 3D Drink Showcase & UI Trim
1. **Install the Charcoal UI trim:**
   - Press `Vending_UI_Upper` (mini LCD & bill-validator bezel) into the right-cheek front pocket of `Vending_Upper_Ivory`.
   - Press `Vending_Coin_Dial` into the round upper-right pocket of `Vending_Lower_Red`, and seat `Vending_Chute_Flap` into the right side of the lower pickup chute. *(Tiny CA glue dab optional.)*
2. **Install the backlit diffuser & 3 colorful 3D bottle shelves:**
   - Drop `Vending_Diffuser_Plate` into the rear cavity of `Vending_Upper_Ivory` with its **3 horizontal shelf-locator ribs facing forward** into the showcase bay.
   - From the front showcase bay, click the 3 miniature drink shelves onto the 3 diffuser ribs:
     - **Top shelf:** `Vending_Shelf_Top` *(Hinoki Amber)*
     - **Middle shelf:** `Vending_Shelf_Mid` *(Vermilion Red)*
     - **Bottom shelf:** `Vending_Shelf_Bot` *(Deep Indigo)*
3. **Close the cabinet:** Align `Vending_Lower_Red` onto the bottom 2 pins of `Vending_Back_Charcoal`, then seat `Vending_Upper_Ivory` onto the top 2 pins (making sure `Vending_Switch_Blade`'s thumb-catch tab slides cleanly out the right-side exit slot!). *(Keep `Vending_Upper_Ivory` friction-fit — no glue — so popping it off to replace the `CR1632` takes 3 seconds!)*
4. **Daily ON/OFF toggle:** Leave the Vending Machine mounted on the fridge — hook the `+1.4 mm` Charcoal thumb-catch tab on the upper-right rear edge: **push LEFT flush = ON**, **pull RIGHT `5.0 mm` = OFF**!

---

## 6. Quick Reference — *Noren* Doorway & *Shoji* Photo Frame

### Fine Hinoki *Koushi* Doorway + Draped *Noren*
1. Drop `2× 8×3 mm` magnets into `Noren_Door_Back` *(P1)*.
2. Lay `Noren_Shadow_Liner` *(P1 — pitch-dark `0.60 mm` backing sheet)* over the 4 pins of `Noren_Door_Back`, then press `Noren_Door_Front` *(P2)* on top.
3. Rest `Noren_Rod_Hinoki` *(P2 — flat print strip facing rearward)* into the two upper rod cradles, then click `Noren_Curtain_Indigo` *(P5 — 6 open *chichi* loops)* cleanly over the wooden pole. Slide notes or receipts straight into the `2.3 mm` rear gap!

### Double-Grid *Kumiko* *Shoji* Mini Photo Frame (`35 × 45 mm` Photo)
1. Drop `2× 8×3 mm` magnets into `Shoji_Frame_Back` *(P1)*.
2. Lay `Shoji_Diffuser_Liner` *(P4 — warm translucent rice-paper screen)* face-down inside the rear pocket of `Shoji_Frame_Front` *(P2)*.
3. Press `Shoji_Frame_Back` cleanly into the outer perimeter skirt (top thumb-notch aligned with the open top photo slot!). Drop any `35 × 45 mm` rectangular passport/4-up photo straight down through the top slot.

---

## 7. Troubleshooting

| Symptom | Cause | 10-Second Fix |
| :--- | :--- | :--- |
| **LED doesn't light up when pushed ON** | LED or `CR1632` polarity reversed | Flip the `5 mm` LED `180°` (remember: flat rim = `-` cathode must face the `-` textured battery face & blade side!). |
| **Blade feels stiff on first slide** | Tiny first-layer elephant's foot on the `0.60 mm` blade | Scrape the bottom edge of the blade lightly once with a deburring tool or fingernail, and slide in/out 5 times to polish. |
| **LED stays dimly lit when pulled OFF** | LED legs were left longer than `11.0 mm` | Re-trim both legs flush to the `11.0 mm` groove on `LED_Switch_Test_Jig` so the blade isolates 100% of the leg overlap. |
| **Lantern halves feel slightly loose** | Printer-to-printer PLA shrinkage variance | Add a 1-millimeter strip of clear tape on one equatorial wing of `Chochin_Ivory_Core` to dial in a crisp friction snap without glue! |
