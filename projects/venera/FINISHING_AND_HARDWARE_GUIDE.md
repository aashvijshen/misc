# Venera — Beginner's Filament, Sandstone Finishing, Print & Lighting Guide

> **Designed for:** First-time post-processing on a single-extruder **Bambu Lab A1** (**100% `0.40 mm` nozzle for Stage 1 Test — zero nozzle swap!**, optional hybrid `0.40 / 0.20 mm` for Stage 2 Hero) in **Bangalore**—100% PLA, zero toxic fumes, zero sanding, zero supports, and zero AMS required!

---

## 1. Recommended Filaments (100% Easy PLA — No Exotic Materials!)

You do **not** need PETG, ABS, resin, or an enclosure. **Matte PLA** prints with the exact same ease as regular PLA on your Bambu Lab A1—just pick the built-in `Bambu PLA Matte` or `Generic PLA` profile in Bambu Studio.

### A. Best India Spools for the "Hampi Sandstone" Chariot (Plates 3 & 4)
| Tier | Brand & Color | Approx. India Price (`1 kg`) | Where to Buy | Why It Shines |
| :--- | :--- | :---: | :--- | :--- |
| **Premium Pick *(Recommended!)*** | **Bambu Lab PLA Matte — *Desert Tan*** *(or **Bone White**)* | ₹1,149 *(refill)* / ₹1,550 *(spool)* | Robu.in, WOL3D | Silky chalk-matte mineral finish right off the bed; hides `0.08 mm` layer lines completely; *Desert Tan* lets you skip priming & base painting! |
| **Premium Alternative** | **eSUN ePLA-Matte — *Almond Yellow*** or ***Beige*** | ₹1,300 – ₹1,500 | Robocraze, Ideal3D, Amazon.in | Warm sandstone-ochre undertone right out of the box; ultra-reliable on `0.20 mm` nozzles (zero grit/clogs). |
| **Premium Alternative** | **Polymaker PolyTerra / Panchroma Matte — *Savannah Yellow*** or ***Muted White*** | ₹1,450 – ₹1,799 | Protomont, Amazon.in | Ultra-matte clay-like feel; takes water-based acrylic washes effortlessly. |
| **Budget Local Matte** | **Numakers PLA Matte — *Ivory / Beige / Warm Sand*** | ₹650 – ₹770 | Numakers.com, Ideal3D | Great value if printing multiple gifts/scales; still very matte and `0.20 mm`-safe. |

> **Important `0.20 mm` Nozzle Warning:** Do **NOT** use *Marble PLA* (has dark speck particles) or *Wood-Fill PLA* through your **`0.20 mm` nozzle**—the filler particles will clog a `0.20 mm` orifice! Stick strictly to pure **Matte PLA** or **Regular PLA** on Plates 3 & 4 (`0.20 mm`).

### B. Plinth & Diffuser/Shade Filaments (Plates 1 & 2 — `0.40 mm` Nozzle)
- **Plate 1 (Timber Plinth & Hex Axle Pins):** **Matte Dark Brown / Earth Brown / Charcoal PLA** (or any regular PLA you already own, painted/stained later; eventually swappable for a real cut pine/teak wooden slab!).
- **Plate 2 (Woven-Linen Drum Shade & Look-B Sanctum Diffuser):** Plain **Warm Ivory / Bone White / Standard White PLA** (even regular glossy white PLA works great for thin `1.26 mm` translucent shades and light diffusers!).

---

## 2. Bambu Lab A1 Stage 1 Print Checklist (All-`0.40 mm` Nozzle, `0` Supports, Luxury `30%` Gyroid Weight)

> **Full Slicer & Printer Playbook:** See [`BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md) for detailed Bambu A1 quirks (Layer-1 cooling fan ramp, `Inner/Outer` wall order, dish-soap PEI washing, Matte PLA drying, and global preset gotchas).

Open [`ratha_test_130mm_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_a1_plates.3mf) (or [`ratha_test_130mm_elephants_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_elephants_a1_plates.3mf)) in Bambu Studio. **All 4 plates use your installed `0.40 mm` nozzle** (`~12–14 hrs` total print time, zero nozzle swap, `0` supports, `0` brim required on a clean textured PEI plate!).

| Plate | Nozzle | Bambu Studio Preset | Filament | Key Slicer Settings | Parts on Plate |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **Plate 1** | **`0.40 mm`** | `0.12mm High Quality @BBL A1` | Matte Dark Brown / Any PLA | `4` walls, **`30%` Gyroid** (heavy luxury feel!), Top Ironing ON, `0` supports | `Timber_Plinth_Base`, `4× Wheel_Axle_Pin` (`100%` solid) |
| **Plate 2** | **`0.40 mm`** | `0.16mm Optimal @BBL A1` | Warm Ivory / White PLA | `3` solid walls (`1.26 mm`), `45 mm/s` outer wall, Aligned + Scarf seam, `0` supports | `Linen_Drum_Shade` *(skip if real linen)*, `Sanctum_Diffuser_Core` |
| **Plate 3** | **`0.40 mm`** | **`0.12mm High Quality @BBL A1`** | Desert Tan / Sandstone Matte PLA | **`Arachne`**, **`Inner/Outer`**, **No cooling first `1` layer**, `3` walls, **`30%` Gyroid**, `45 mm/s` outer wall, **Fuzzy Skin OFF**, `0` supports | All 5 Stone Tiers: `Upapitha_Stone_Pedestal` *(w/ Side Maker's Mark)*, `Carriage_Adhishthana`, `Mandapa_Colonnade`, `Kapota_Eaves_Cornice` *(INVERTED!)*, `Vimana_Temple_Tower` |
| **Plate 4** | **`0.40 mm`** | **`0.08mm Extra Fine @BBL A1`** | Desert Tan / Sandstone Matte PLA | **`Arachne`**, `8` top layers, `3` walls, **`30%` Gyroid**, `45 mm/s` outer wall, **Fuzzy Skin OFF**, `0` supports *(~1.5–2 hrs!)* | **`4× Lotus_Wheel`** *(FLAT face-up!)* |

> **Why Fuzzy Skin is OFF on Plates 3 & 4:** Even on a `0.40 mm` nozzle (`Arachne` wall generator), our lotus wheel petals, 48-pearl beaded ring, reed flutes, and Side Maker's Mark (`0.92 mm` min stroke) slice razor-clean—Fuzzy Skin would blur those crisp micro-carvings! Keep Fuzzy Skin **OFF** and let the acrylic wash deliver authentic stone depth. *(Bonus tip: if you'd like zero nozzle swap AND even smoother conical wheel hubs, simply pick `0.08mm Extra Fine @BBL A1` on Plate 3 only — adds ~2.5 hrs!)*

> **Pro Tip for Maximum Luxury Weight:** Before setting `Upapitha_Stone_Pedestal` onto `Timber_Plinth_Base`, fill the **3 concealed top-fill ballast wells** inside the plinth with cheap **M8/M10 steel nuts, steel washers, fishing sinkers, or dry plaster/glue**! That adds `+80–150 g` of low-center-of-gravity stone heft instantly with zero extra print time.

---

## 3. Beginner's Step-by-Step "Hampi Sandstone" Finishing Guide (100% Indoor, Zero Fumes!)

Never painted a 3D print before? **This is the easiest, most forgiving finish in all of 3D printing**—because carved Hampi granite is *supposed* to look ancient, uneven, and chiseled. **No sanding required!**

### Starter Shopping List (~₹650–₹750 Total — Blinkit / Instamart / Itsy Bitsy / Amazon.in)
1. **White Acrylic Gesso** (*Camlin / Brustro / Little Birdie*, `100–200 ml`) — ~₹180–₹220 *(Only needed if using regular glossy PLA or white/off-color PLA!)*
2. **Basic Acrylic Paint Tubes** (*Fevicryl / Camlin*: **Burnt Umber**, **Yellow Ochre**, **Titanium White / Ivory**, **Black**) — ~₹150–₹200
3. **Water-Based Matte Acrylic Varnish** (*Brustro / Camlin / Little Birdie*) — ~₹200 *(Always water-based—aerosol clear coats turn cloudy white in Bangalore humidity!)*
4. **Cosmetic Foam Makeup Sponges** (pack of wedges on Blinkit/Nykaa) — ~₹80
5. **2 Cheap Soft Synthetic Brushes** (`#6` flat brush + `#2` small round brush) — ~₹80

### Before You Start: Two 30-Second Bangalore Secrets
- **Turn OFF the overhead ceiling fan** while painting (at `28°C+`, moving air dries acrylic into crumbly skin in 2 minutes).
- **Make a 10-second DIY Wet Palette:** Put 2 folded damp tissues inside a flat Tupperware lid, lay a square of white kitchen parchment paper (*Oddy Ecobake*) flat on top, and squeeze your acrylic paint dabs onto the parchment. Your paint stays creamy for hours!

---

### Track A — If You Printed in Premium *Desert Tan / Almond Yellow / Warm Sand* Matte PLA (The Fast 20-Minute Method!)
Because warm sandstone Matte PLA *already* has the right matte mineral surface and warm stone color, **you can skip priming and base-coating completely!**

1. **Test First on 1 Wheel or the Underside:** Always practice on one back face before doing the hero front!
2. **Step 1 — The "Magic" Crevice Shadow Wash (`10 mins`):**
   - In a small cup/lid, mix **1 part Burnt Umber acrylic + 8–10 parts tap water + a tiny toothpick touch of Vim/Pril dish soap** (dish soap breaks water tension so the dark brown liquid automatically races into every lotus petal groove, diamond *kumuda* valley, dentil tooth, and Maker's Mark recess!).
   - Brush the watery wash generously over one module at a time (*Upapitha*, *Carriage*, *Wheels*, *Mandapa*, *Kapota*, *Vimana*), making sure it floods every deep carving.
   - Wait **20–30 seconds**, then take a **barely damp tissue or clean foam makeup sponge** and **lightly blot/dab ONLY the high raised surfaces**—leaving dark espresso-umber trapped deep in every crevice!
   - Let dry `20 mins`. Instantly looks like a 500-year-old carved Vijayanagara stone monument!
3. **Step 2 — Warm Stone Highlight Dry-Brush (`5 mins`):**
   - Mix a tiny dab of **Titanium White + a pinhead of Yellow Ochre** (pale sunlit cream-buff).
   - Dip just the tip of a **dry** `#6` flat brush into the cream paint, then **wipe 95% of it off onto a folded paper towel** until the brush looks almost completely dry and barely leaves chalky dust on the back of your hand.
   - Very lightly **flick/dust** the brush sideways across the raised lotus petal ribs, conical wheel hubs, *kumuda* diamond tips, pillar capitals, and cornice rims. Every raised ridge catches sunlight like hand-chiseled Hampi sandstone!
4. **Step 3 — Lock It Forever (`5 mins`):**
   - Mix **5 parts Water-Based Matte Acrylic Varnish + 1 part water**.
   - Brush or lightly sponge-dab 1 thin even coat over every painted stone part (keep varnish off the sliding mating sockets/pins so clearances stay crisp!). Dry `30 mins`.

---

### Track B — If You Printed Your Stage 1 Test in Regular Glossy PLA (Any Color!)
Regular PLA is slick plastic, so water-based paint beads off unless you give it matte "stone tooth" first. Just add **2 quick prep steps** before Track A:

1. **Step 0A — Prime with White Acrylic Gesso (`15 mins`, Zero Sanding!):**
   - Tear off a chunk of **foam makeup sponge**, dip lightly into **White Acrylic Gesso**, tap off excess on scrap cardboard, and **dab (stipple) 2 thin coats** (`15 mins` apart) over the raw PLA.
   - Dabbing with a sponge leaves zero brush strokes and creates a fine mineral micro-tooth that hides glossy PLA completely! *(Tip: keep Gesso thin on the `0.20 mm` carved lotus wheels and Maker's Mark—don't gloop it into tiny grooves!)*
2. **Step 0B — Warm Sandstone Base Coat (`15 mins`):**
   - Mix **3 parts White + 1 part Yellow Ochre + a tiny rice-grain dab of Burnt Umber + ~20% water**.
   - Sponge-stipple or soft-brush 2 thin even coats until the whole chariot is a rich warm golden-buff Hampi sandstone. Let dry `20 mins`.
3. **Now run Steps 1, 2 & 3 from Track A** (Burnt Umber Wash → Cream Dry-Brush → Matte Varnish)!

---

## 4. Assembly & Lighting Guide

### Stage 1 Test Edition (`130 mm` Chariot — Dual Standard `Ø37.5 mm` LED Tealights)
1. **Dry-Fit First (Before Painting!):**
   - Press the `4×` flat-printed hex `Wheel_Axle_Pin` pieces halfway into the 4 keyed flank sockets on `Carriage_Adhishthana`, then press the `4×` `Lotus_Wheel` medallions flush onto the pins (the flat-sided hex key keeps all 4 lotus medallions cleanly aligned!).
   - Stack: `Timber_Plinth_Base` → `Upapitha_Stone_Pedestal` → `Carriage_Adhishthana` → slide `Sanctum_Diffuser_Core` (+Y key spline aligned to rear notch!) down into the central bore → stack `Mandapa_Colonnade` → flip `Kapota_Eaves_Cornice` right-side-up and seat it over the diffuser & colonnade → seat `Vimana_Temple_Tower` onto the top of the diffuser core!
2. **Install Tealight #1 (Look-B Subtle Sanctum Bleeding Glow!):**
   - Switch **ON** a standard warm-white/amber `Ø37.5 mm` LED tealight and drop it into the central well of `Upapitha_Stone_Pedestal` before stacking `Carriage_Adhishthana` (after assembly, you can also toggle its underside switch directly through the `Ø26 mm` bottom finger port in the plinth!).
   - *Tip:* If you want an even warmer `2200K` temple *diya* amber glow, brush a tiny thin glaze of watered-down Yellow Ochre/Orange acrylic inside the hollow `Sanctum_Diffuser_Core` (or wrap a small piece of warm amber butter-paper inside it!).
3. **Install Tealight #2 & Drum Shade (Warm Downlight):**
   - Drop your second `Ø37.5 mm` LED tealight into the recessed cup atop `Vimana_Temple_Tower`.
   - Drop `Linen_Drum_Shade` onto the *Vimana* crown collar (its 3-arm spider sits cleanly on the crown while leaving `>82%` open bottom annulus so warm light washes straight down across the eaves, fluted pillars, and lotus wheels!).

### Stage 2 Full Hero Edition (`230 mm` Chariot / `395 mm` Full Lamp) — Hardware & Wood Slab Upgrade
Once you love your Stage 1 Test and finishing technique, generate the Stage 2 Hero plates via:
```bash
blender -b -P projects/venera/ratha_lamp/build_ratha_lamp.py -- --mode hero
python3 projects/venera/ratha_lamp/export_3mf.py --mode hero
```
- **Recommended Lighting Option 1 (5V USB Dual-Zone Dimmer — ~₹350–₹450):**
  - `5V` USB inline dimmer cable (`₹180–250`, Amazon.in) routed through the rear gabled plinth slot & central core.
  - Top: `5V 3W–5W` Warm White (`2700K`) COB LED Ring/Puck mounted in the *Vimana* crown cup (`₹100–150`, Robu.in / SP Road).
  - Sanctum (Look B): `1×` warm-amber `2200K` `5mm` LED (w/ `100 Ω` resistor) or 3-LED `5V` warm strip cut wired in parallel off the same `5V` cord inside `Sanctum_Diffuser_Core` (`₹15`). Zero mains wiring, cool-running `<38°C`, stepless brightness!
- **Optional Brighter Lighting Upgrade (3W–7W AC E27/B22 LED Bulb + M10 Rod — ~₹550–₹950):**
  - The central conduit bore (`Ø10.8 mm`) in the Hero *Vimana* & Plinth natively fits a standard **M10 hollow threaded lamp rod** + E27/B22 holder + cool-running **`3W–7W` `2700K` LED bulb** (available at SP Road / Chickpet lighting shops or Amazon.in; *never use incandescent/halogen bulbs near PLA!*).
- **Future Real Wooden Slab Swap:**
  - Cut a square **pine or teak wood block** (`202 × 187 × 22 mm` for Hero, `112 × 104 × 14 mm` for Test), drill one central wire/switch hole + route a rear cable groove on the bottom, and add 4 small `Ø6 mm` wooden dowels matching `Upapitha`'s underside socket pattern—the entire Stone Chariot transfers straight onto real timber with zero modifications!

---

## 5. `0.40 mm` vs. `0.20 mm` vs. Hybrid Nozzle — Time & Cost Reference

*(Estimates include `30%` Gyroid luxury infill, realistic Bambu A1 `45–55 mm/s` outer-wall speeds, `₹1,200/kg` Matte PLA, and Bangalore BESCOM electricity at `~₹1/hr`.)*

| Edition & Nozzle Plan | Est. PLA Mass | Est. Total Print Time | Filament + Power Cost | Detail Verdict |
| :--- | :---: | :---: | :---: | :--- |
| **Stage 1 Test (`130 mm` Chariot + Shade) — All `0.40 mm` (`0.12 mm` HQ)** | `~215 g` | `~12–14 hrs` | **~₹285** | Fastest fit/paint test; subtle softening on `Ø36 mm` wheel micro-scrolls. |
| **Stage 1 Test — Hybrid *(Recommended!)* (`0.40` P1+P2 / `0.20` P3+P4)** | `~210 g` | **`~24–28 hrs`** *(4 plates)* | **~₹295** | **Maximum jewel-like detail** on every carving, wheel petal & side Maker's Mark! |
| **Stage 2 Hero (`230 mm` Chariot, excl. bought/printed shade) — All `0.40 mm`** | `~680 g` | `~38–42 hrs` | **~₹895** | Crisp & fast because features are `1.8×` larger (`Ø65 mm` wheels!). |
| **Stage 2 Hero — Hybrid *(Recommended!)* (`0.40` P1–P4 / `0.20` P5–P6)** | `~670 g` | **`~65–78 hrs`** *(6 plates)* | **~₹915** | Puts `0.20 mm` ultra-crispness on the `4×` Lotus Wheels, *Mandapa*, *Kapota* & *Vimana* while saving `~45 hrs` on the heavy base! |
| **Stage 2 Hero — All `0.20 mm` (`0.08 mm` Fine)** | `~640 g` | `~115+ hrs` | **~₹925** | Overkill on big plinth/lower block; barely distinguishable from Hybrid after wash. |
