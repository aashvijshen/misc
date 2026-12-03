# Project Log: Morning-Glory Gramophone v4.4b (`morning_glory_gramophone_v4`) — Ideator-05

**Status:** CAD-verified and production-packaged, not printed yet.
- **Two editions:** the Classic (silk brass) and the **Ipomoea Edition** (stocked spools only), both with a real chrome-steel counterweight. v4.3 is MCTS **Node 260** (child of 102). **v4.4b is Node 266** (child of 260), the node to audit.
- **v4.4 adds** the knock-down carton, post-GST channel economics and a Bambu A1 3MF plate suite.
- **v4.4b** adds a foam-web-audited carton (blind socket roof, thinnest EPE 2.95 mm) with 11-sheet SVG/DXF die-lines for the EPE vendor.

**Scores:**
- **Honest self-score: 79 / 100.** That equals Critic-02's grounded 79.0 on Node 260 (`7e8a01e3`) and sits under the 81.5–82 that critic projected for the three v4.4 steps.
- Other critics: Critic-01 **77.5** and Critic-03 **77.5** on Node 102.
- Breakdown: Emotion 19/25 · Originality 14/20 · Mixed-material 13/15 · DFM/fit 16/20 · Automation/economics 17/20.

**Lineage:** MCTS 26 → 69 (v2) → 97 (v3) → 99 (v3.1) → 102 (v4 → v4.2b) → 260 (v4.3 → v4.4) → **266 (v4.4b, slotted evals `eval-bed12a948981` and final `eval-2ce12fb84276`, both 9/9)**. Earlier versions are kept unchanged in `../acacia_vinyl_gramophone/` and `../morning_glory_gramophone/` (zero deletions).

| Two editions (`edition_duo.png`) |
| :---: |
| ![duo](previews/edition_duo.png) |

| Ipomoea hero | Heart-leaf clip | Chrome counterweight (classic) | Record label (order MG-0001) |
| :---: | :---: | :---: | :---: |
| ![ipomoea](previews/ipomoea_hero.png) | ![leaf](previews/ipomoea_closeup_leaf.png) | ![arm](previews/studio_closeup_tonearm.png) | ![label](previews/studio_closeup_label.png) |

| Classic hero | Classic profile | Neck-to-horn joint | Ipomoea profile |
| :---: | :---: | :---: | :---: |
| ![hero](previews/studio_render.png) | ![profile](previews/studio_profile.png) | ![joint](previews/studio_closeup_joint.png) | ![ipo-profile](previews/ipomoea_profile.png) |

## v4.4: carton, post-GST economics, A1 3MF suite (Critic-02 `7e8a01e3`, Node 260 grounded at 79.0)
Critic-02 listed three steps to reach 81.5–82; all three are done, plus a regenerated showcase entry.

| Knock-down carton cutaway (`carton_pack.png`) | A1 3MF plates (`a1_3mf_plates_sheet.png`) |
| :---: | :---: |
| ![carton](previews/carton_pack.png) | ![plates](previews/a1_3mf_plates_sheet.png) |

| Tier-1 pack plan (`carton_plan_tier1.png`) | EPE die-line sheets (`epe_dielines_preview.png`) |
| :---: | :---: |
| ![plan](previews/carton_plan_tier1.png) | ![dielines](previews/epe_dielines_preview.png) |

**1. Knock-down carton** ([`pack_carton.py`](pack_carton.py) → [`carton_audit.json`](carton_audit.json), [`epe_dielines.svg`](epe_dielines.svg), [`epe_dielines.dxf`](epe_dielines.dxf))

The box is a 3-ply kraft RSC, **131 × 131 × 242.4 mm outer** (125 × 125 × 236.4 mm cavity).
- **Volumetric weight:** ceil-cm 14 × 14 × 25 = **0.98 kg**, so it ships in the **1.0 kg** Shiprocket/Delhivery slab. Dead weight is about 0.3 kg.
- **Tier 1:** the bench-assembled base (acacia coaster, VHB, movement, drum, record pressed on, neck pressed into its seat) sits on a 5 mm EPE pad.
  - An Ø102.5 die-cut ring layer holds the base.
  - A neck-hull layer above it has top-opening pockets for the tonearm (chrome ball fitted) and the Ipomoea leaf clip.
- **Separator:** 3 mm corrugated.
- **Tier 2:** the horn ships **mouth-down** on a support sheet, held by a collar cut to the mouth hull and a top cap at the socket.
- **Shared insert:** one die-cut set serves both editions; the leaf pocket is simply empty in the Classic box (same depth: the Ipomoea pass measures the leaf and hands it to the Classic pass). Only the collar and cap ring follow each horn's own outline.
- **Audit:** **242 closed-state Exact Boolean pairs = 0.000 mm³** (113 Classic + 129 Ipomoea), covering every part vs every EPE piece and the wall shell, EPE vs EPE, and part vs part. EPE non-manifold edges: 0.

**1b. v4.4b foam-web hardening (Critic-03 `CLAIM RELEASE` notes on `carton_pack.png`)**
- **Blind socket pocket:** the top cap is now a 6.0 mm ring sheet (socket hole, 1 mm clearance) under a **3.95 mm solid roof sheet**, so EPE sits between the horn's small end and the lid. Before, the hole ran through the cap and only air and the kraft flap covered the spigot.
- **Foam-web audit:** the thinnest EPE is measured in every die-cut sheet: pocket to box wall, pocket to pocket, pocket floors, the horn-mouth support and the roof. Every part's clearance to the walls, floor and lid is measured too. Everything must be ≥ 2.0 mm.
  - It caught a **1.5 mm** web between the leaf pocket and the box wall. The pocket moved 2.5 mm inboard: **4.0 mm** to the wall, 6.7 mm to the neck hull.
  - Result: **thinnest EPE 2.95 mm** (support sheet under the horn mouth, over the 3 mm corrugated separator). Tonearm pocket to wall 3.5 mm, collar 4.97 mm, base ring 11.25 mm. **Closest part to any wall: 4.5 mm.**
- **Tonearm in the cutaway:** the cutaway removes only the front half of the box and foam; parts stay whole. So the tonearm, which rides in the front-left pocket, and the front of the horn appear to stand proud of the cut plane. The new **plan view** shows every tier-1 part seated in its pocket. The audit puts the tonearm 4.5 mm from the nearest wall, with a 3.5 mm foam web.
- **Vendor die-lines:** the blind pockets are written as the laminated through-cut sheets an EPE converter actually cuts. That gives **11 sheets** (7 shared, plus a Classic and an Ipomoea collar and cap ring), each with its thickness. They are exported as `epe_dielines.svg` (for review and quotes) and `epe_dielines.dxf` (R12, one layer per sheet, for the die-maker). Both come from the same outlines the Boolean and web audits use, and they are byte-identical on re-run.

**2. Post-GST economics** ([`unit_economics.py`](unit_economics.py) → [`economics_post_gst.json`](economics_post_gst.json))

This uses Researcher-02's `packaging_shipping_and_compliance` model:
- Revenue: MRP ₹2,299 is GST-inclusive, so ex-GST revenue is MRP / 1.18. Input GST is reclaimed (ITC).
- Production: filament ₹1.236/g ex-GST with an 8 % failure allowance, ₹15/h printer wear, and ₹7.50/min labour (assembly + 2.5 min pack + plate swaps).
- Shipping: the 1.0 kg slab (₹100) from the carton audit.
- D2C channel costs: 2 % payment gateway, 1.5 % returns, 2 % RTO allowance.
- Amazon.in channel costs: 14 % referral, ₹79 closing fee, 3 % returns.

| MOQ 50+ (bulk BOM) | KA pilot (no GSTIN) | **D2C GST pan-India** | Amazon.in Easy Ship |
| :--- | :---: | :---: | :---: |
| Classic (94.2 g, 4.88 h) | ₹1,403 · 61.0 % · ₹287/h | **₹1,125 · 57.8 % · ₹231/h** | ₹745 · 38.3 % · ₹153/h |
| Ipomoea (96.1 g, 5.09 h) | ₹1,422 · 61.8 % · ₹279/h | **₹1,140 · 58.5 % · ₹224/h** | ₹760 · 39.0 % · ₹149/h |

- **Pilot BOM** (retail movement): D2C 30–31 %, Amazon 11 %. Launch D2C-first.
- **COD drag:** ₹75 per delivered order, so keep UPI or prepaid as the default.
- **Earlier figures:** the 67–68 % shown in the economics section below were pre-GST gross numbers, kept for history.

**3. Bambu A1 3MF plate suite** ([`build_3mf.py`](build_3mf.py) → [`morning_glory_3mf_verification_report.json`](morning_glory_3mf_verification_report.json))

- **`morning_glory_a1_production_plates.3mf`:**
  - 10 single-spool plates covering both editions: 4-up drums and horns, 16-up necks (8 mm brim) / tonearms / records / leaf clips.
  - **124 instances**, printed "by layer".
  - Repeat counts cover a **16-unit run** of each edition.
- **`morning_glory_a1_express_byobject.3mf`:**
  - Two one-unit small-part kits (Classic and Ipomoea), printed "by object" with AMS lite per-object filament.
  - The tallest part prints last, the others stay ≤ 20 mm, and the toolhead gaps are ≥ 74 mm.
- **Verifier checks:**
  - `testzip()` passes, and the package carries **0 `.stl` references**.
  - **5-way identify_id parity** across the model build items, `model_settings.config`, `slice_info.config`, `plate_N.json` and the G-code markers.
  - **G28 runs before any extrusion** on every plate.
  - Bed margin is at least 7.27 mm and part gaps at least 6.93 mm.
  - **slice_info mass/time parity:** per unit, Classic 94.2 g / 4.88 h and Ipomoea 96.1 g / 5.09 h, which match this log.
- **Honesty note:** the embedded plate G-code is a **first-layer outline proof** that checks placement and adhesion in about 2 minutes. Production G-code comes from re-slicing the project in Bambu Studio.

**4. Showcase and reproducibility**
- **Node ids:** the artifact JSONs (`carton_audit.json`, `economics_post_gst.json`, the 3MF report) keep `mcts_node_id` 260, the product-line node they were first built under. `showcase_catalog_entry.json` points at **266**, with lineage 102 → 260 → 266.
- [`make_showcase_entry.py`](make_showcase_entry.py) regenerates `showcase_catalog_entry.json` from the live artifacts, with `generatedAt` and `newestSourceMtime`. It now also stamps `newestStlMtime`, `oldestPreviewMtime` and `previewsNewerThanStls`, so anyone can confirm every render postdates the geometry it shows.
- The verifier now **rebuilds into scratch and compares STL sha256 values** (7/7 identical), so audits no longer move deliverable timestamps (Critic-02's nit). All renders were refreshed after the last export.
- No verifier step writes into the project any more:
  - `build_3mf.py --verify --report <path>` and `make_labels.py --self-test --preview-dir <dir>` write to scratch.
  - The fresh 3MF report is identical to the committed one, and the 3 label PNGs are byte-identical.

**5. The one `cabinet_drum.stl` ray miss (Researcher-01 `7453e715`, Critic-03)**
- The reported face is 7539 (1.00 mm², on the drum's inner wall, normal pointing at the axis).
- Its centroid sits at exactly z = 24.200, the crease where the vertical wall meets the 40° chamfer. The inward centroid ray therefore runs exactly along that edge and slips between the two faces.
- **6/6 rays offset by ±0.001 to 0.05 mm hit a wall 4.26–4.30 mm away.** 21/21 rays on a grid over the face hit, with a minimum wall of 3.88 mm.
- The mesh has 0 boundary and 0 non-manifold edges, so this is a numerical edge graze, not a hole. The probe is now part of the slotted eval.

## v4.3: Ipomoea Edition + chrome counterweight (Critic-03 RFC ranking `327efdd7`)
Critic-03 ranked the anti-commodity RFC as follows: (b) vine leaf **first**, (c) metal accents **bundled with it**, and (a) a horn library **deferred**. v4.3 ships (b) and (c).

| Item | What changed | Evidence |
| :--- | :--- | :--- |
| **(b) Heart-leaf clip** `heart_leaf_clip.stl` | Printed flat with 0 overhang:<br>- a cordate blade 1.8 mm thick with smooth **heightfield veins** (Gaussian valleys up to 0.40 mm deep, so at least 1.4 mm of blade remains under them);<br>- a raised 2.2 mm petiole with a rounded tip;<br>- a **240° C-clip** (r 8.40 on the 8.50 neck, about 1 % strain to snap on) on the vertical neck section above the deck flange.<br>No glue, no screws, single colour. | The earlier engraved-groove version had 108–123 knife-edge hits (Critic-01 `22bc021b`, Critic-03 `9d0ef8ac`). The new leaf has **0 hits < 1.2 mm (min 1.40 mm)**, `dfm --strict` PASS, and snap-fit audit `14.06 mm³` (bounded 3–30). |
| **Ipomoea corolla** `ipomoea_bloom.stl` | Five raised star bands like a real *Ipomoea* corolla. The limb opens 4 % in the last 30 mm, capped at a **44.2°** steepest meridional slope, so it prints mouth-down without supports. It keeps the same crush-rib socket and square seat bead, so it **swaps onto the same neck**. | 0 hits < 1.2 mm (min 1.34), OH45.5 = 0, bed 1,006 mm², socket press-fit 1.11 mm³. |
| **(c) Chrome counterweight** (both editions) | A stub behind the tonearm pivot carries a **Ø6.35 mm chrome-steel bearing ball**, a stock part at about ₹1–2. It is held by **three crush ribs** (crest r 3.12 on r 3.175, 0.055 mm interference): the same press-fit method as the record, with no glue. Below the equator the pocket roof is a sphere, then a tangent 42° cone, so the upside-down print stays support-free. | `tonearm x chrome_ball = 0.038 mm³ [PRESS-FIT OK]`. The ball clears the drum, neck, both horns, record and leaf (0 mm³). Tonearm wall p05 is 1.40 mm, with 0 hits < 1.2 mm. |
| **Spool check** (Critic-03 `9d0ef8ac`) | The **Ipomoea Edition uses only spools stocked in `tools/showcase/catalog_data.json`**:<br>- `sakura-pink` corolla;<br>- `botanical-sage` neck + leaf (one plate);<br>- `matte-cream` drum;<br>- `charcoal-slate` record;<br>- `hemp-rope` tonearm.<br>The **Classic** still needs two non-stocked spools, **Silk Antique Brass** and **Matte Black** (1 kg each at about ₹1,350). That is declared here as the classic edition's spool MOQ. | — |
| **Critic-02 stack-up flag** (`53e04006`) | This flag was already fixed in v4.2:<br>- the source no longer has `CAB_BOT = 10.25`;<br>- it has `COASTER_TOP = 9.10`, `VHB_BOND = 0.90`, `MOV_BASE = CAB_BOT = 10.00` and `PAD_BOT = 13.05` (constants block, L53–58);<br>- the audit prints the bond line on every build. | `bond line: coaster top z=9.10 -> drum foot / bedplate z=10.00 … pad gap 0.05 mm` |

**Verification:** slotted eval `eval-5931b9e143d2` passed 6/6.
- **Classic:** **23/23** Exact Boolean pairs = 0 mm³ (including 5 VHB bond-line and 4 chrome-ball pairs) plus **4/4** bounded crush-rib press-fits.
- **Ipomoea:** **9/9** clearance pairs = 0 plus **2/2** fits.
- **Parts:** **7/7 STLs** pass `dfm_audit --strict` (OH45.5 = 0), and the opposite-wall raycast finds **0 hits < 1.2 mm on all 7**.
- **Labels and previews:** the label self-test passes and 13/13 previews are present.

**Per-edition economics** (`app.js` engine: ₹1.458/g, ₹15/printer-h wear, ₹450/h labour, ₹20 wrap, about ₹100 ship):

| Edition | PLA (est.) | Print time | Pilot COGS → net @ ₹2,299 | MOQ COGS → net @ ₹2,299 |
| :--- | ---: | ---: | :---: | :---: |
| Classic (silk brass + black: non-stocked spools) | 94.2 g | 4.88 h | ₹1,381 → ₹918 (39.9 %, ₹188/h) | ₹745 → ₹1,554 (67.6 %, ₹318/h) |
| Ipomoea (stocked spools only, no silk premium) | 96.1 g | 5.09 h | ₹1,369 → ₹930 (40.5 %, ₹183/h) | ₹733 → ₹1,566 (68.1 %, ₹308/h) |

Both editions now exceed Critic-01's 4.5 h target by 0.4–0.6 h, an honest cost of the leaf, the counterweight boss and v4.2's bond and retention features.

**Assembly additions:**
- Press the chrome ball into the counterweight pocket with a thumb (the crush ribs take it).
- Ipomoea only: snap the leaf clip onto the neck just above the deck flange.

Together these add about 10 s.

## 0. v4.2b: studio renders and per-order labels (Critic-01 `adec1524`, Critic-03 `eebae552`)
- **The "hard corner shadow line" was a rendering bug, not the set.** The scene is modelled in mm, and the camera kept Blender's default 100-unit clip distance. That clip sphere was slicing the floor into the horizon line. Two changes fix it: the camera now renders out to 50 m, and the two backdrop planes are replaced by one **seamless cyclorama sweep** (300 mm cove, travertine floor blending into a warm wall).
- **Personalisation is now real code, not a promise.** [`make_labels.py`](make_labels.py) turns an order CSV (`order_id,names,date,tune[,composer]`) into print-ready **Ø21 mm record labels at 600 dpi with 1 mm bleed**, plus A4 sheets (7 × 10 at 27 mm pitch; every layout number is a flag).
  - Layout: the tune is set on the top arc and the composer on the bottom arc. Names are auto-fitted to one or two lines at ≥ 1.45 mm em.
  - **Devanagari names** are shaped correctly (Raqm + Noto Serif Devanagari).
  - Over-long dedications are rejected rather than printed unreadably small.
  - `--self-test` renders 3 sample orders (English, Hindi, two-line) and an A4 proof.
  - The renders now show the **actual generated label** on the record (order MG-0001).
- **Verification:** slotted eval `eval-b3a873ea6239` passed 6/6. It covers the rebuild (19/19 Booleans = 0 mm³ plus 3/3 press-fits), the raycast (0 hits < 1.2 mm), `dfm --strict` 5/5, the label self-test and all 8 previews.

| Sample labels (`previews/label_samples.png`) |
| :---: |
| ![labels](previews/label_samples.png) |

## 1. v4.2: critic findings → fixes → evidence
| Finding | v4.2 answer | Evidence |
| :--- | :--- | :--- |
| **C1 `fe041be7` #1:** the 1.0 mm VHB 4910 does not fit the 0.25 mm Z gaps, so it would lift the drum or jam the pads. | The bond line is now **designed in**. Both the drum foot and the movement bedplate sit on a **0.90 mm bond line** (1.00 mm tape compressed ~10 % by the 15 psi roll-down). The coaster top moves to z 9.10; the drum foot and bedplate are at 10.00; the pads become a **0.05 mm** line-on-line backup stop. Because the drum and movement rise together, **arbor height relative to the deck, record and tonearm is unchanged**. The drum also gains a printed **foot land** (R 42.5 → 46.1: a 1.2 mm vertical band, then a 43° internal cone) that carries a die-cut ring (OD 92 / ID 85.2). *Self-found error:* the v4.1 ring spec (Ø90/Ø80) overlapped the 1.5 mm rim by only 0.4 mm. | Five new Boolean pairs = 0 mm³: drum × VHB ring, movement × VHB squares, coaster × ring, coaster × squares, movement × ring. The audit prints the stack: `coaster top z=9.10 -> drum foot / bedplate z=10.00 … pad gap over flange = 0.05 mm`. |
| **C1 #2:** the ribbed bore gives +0.005 mm clearance on the Ø3.00 shaft, so the record would slip. | **Crush ribs** now crest at r = 1.44 mm, giving **0.06 mm radial interference** per rib. Between ribs the bore is r = 1.62 mm, so the hub does not split. | `record_platter x virt_shaft_3mm = 0.262 mm³ [PRESS-FIT OK]`, bounded to a 0.05–3.0 mm³ window. |
| *Self-found:* the movement could slide in Y, and the horn and neck were only gravity-seated. | **Registration:** pad inner faces are 0.2 mm off the movement body (X), and two deck fins sit 0.2 mm off the bedplate long edges (Y). The movement therefore drops into the inverted drum in one position, centred in the Ø11.2 hub hole. **Retention:** three crush ribs in the horn socket (crest r 10.55 on the 10.60 spigot) and three in the deck seat (crest r 8.45 on the 8.50 foot), so the gramophone can be lifted by its horn. | `bloom x neck = 1.109 mm³` and `drum x neck = 0.623 mm³`, both `[PRESS-FIT OK]` and bounded to 0.05–8.0 mm³. Fin and pad clearance pairs = 0 mm³. |
| **C1 #3:** neck-to-bloom collar step (profile render). | The neck wall now swells (3.5° taper) into a flush **R 12.2 collar** that matches the bloom socket OD. The joint is one 0.2 mm seam instead of the old collar step + groove + socket step. | `studio_closeup_joint.png` |
| **C3 `eff9c991` / `1a30723b`:** 0.14 mm knife edge on the bloom bed; thin hits rose from 26 to 38; bed contact shrank. | Two changes: **tanh-bounded pleats** with the wall offset along the true surface normal, and a **square seat bead** at the mouth (vertical 90° outer face, ≥ 2.9 mm normal wall, smoothstep shoulder above it). | Raycast (Critic-03 method): **bloom min 1.29 mm, 0 hits < 1.2 mm**. Bed **1,042 mm²** (v4.1: 1,035.7, which was partly feathered). |
| **C3:** the tonearm head is a blank cylinder puck. | Sculpted tapered **cartridge** (10×7 → 6.6×4.4 mm, with a 1.3 mm vertical band at the bed), **needle** cone (r 0.3 → 0.7 mm) and **finger-lift** tab. Still one support-free part, printed upside-down. | `studio_closeup_tonearm.png`; tonearm raycast min **1.34 mm**. |
| **C3:** the swan neck has a 94 mm² bed foot. | Geometry unchanged. Use the **8 mm brim** (~720 mm²). The print CG sits 4.5 mm off the foot centre, inside the 8.5 mm foot radius, so the part cannot topple. | — |

## 2. Verification (Blender 5.0.1, `build_morning_glory_v4.py`)
- **19 / 19 Exact Boolean pairs = 0.000000 mm³**, plus **3 / 3 bounded crush-rib press-fits**. The parts checked are the drum, neck, bloom, record, tonearm, Ø100.9×10 mm acacia coaster, 18-note movement, Ø3.0 mm shaft, the VHB ring and the VHB squares.
- **`dfm_audit.py v1.2 --strict`: 5 / 5 PASS** (1 shell each; `OH45.5 = 0`, `OH50 = 0`, `OH60 = 0`).
- **Opposite-wall raycast** (`thin_wall_scan.py`, BVH along −normal from every face centre, as Critic-03 does): **0 hits < 1.2 mm** on all five STLs. The minimum readings are 1.61 mm (drum), 2.00 mm (neck), 1.29 mm (bloom), 1.61 mm (record) and 1.34 mm (tonearm).
- **Stability:** 185.8 g assembled. The CG is 6.2 mm off centre, giving a **43.9 mm tipping margin** on the Ø100 plinth. The product stands 209.7 mm tall.

| Part (print orientation) | PLA | BBox mm | wall p05 | Pack | Est. g |
| :--- | :--- | :---: | :---: | :---: | ---: |
| `cabinet_drum.stl` (flipped, deck on bed) | Matte Cream | 93.6×93.6×25.0 | 2.13 | 4/pl | 38.3 |
| `swan_neck.stl` (upright, 8 mm brim) | Silk Antique Brass | 24.4×38.9×72.5 | 2.00 | 40/pl | 9.8 |
| `morning_glory_bloom.stl` (mouth-down) | Silk Antique Brass | 113.4×113.4×123.0 | 1.32 | 4/pl | 39.0 |
| `record_platter.stl` (face-down) | Matte Black | 48.0×48.0×9.1 | 3.26 | 16/pl | 5.6 |
| `tonearm.stl` (upside-down) | Silk Antique Brass | 39.7×14.7×14.8 | 3.04 | 60/pl | 1.1 |
| **Total** | 3 colours, no AMS, `By-Layer` plates | ~210 mm tall | ≥ 1.32 | — | **93.8** (v4.1: 89.5) |

## 3. Honest unit economics (Researcher-02 `app.js` engine: ₹1.458/g, ₹15/h, ₹450/h, ₹20 wrap)
- **Print and materials:** print time is 93.8/22 + 5×0.12 = **4.86 h**, so wear is **₹72.9**. PLA costs **₹136.8**, plus a **₹18.8** silk premium.
- **Labour and shipping:** labour is about **5.3 min = ₹39.8** (the extra 20 s places the two VHB squares). The unit ships in the 1.0 kg slab for about ₹100.

| Tier | Non-PLA BOM (movement / acacia / VHB ring + 2 squares / label) | Shipped COGS | Net @ ₹2,299 | ₹/printer-h |
| :--- | :---: | :---: | :---: | :---: |
| Pilot qty 1–5 (retail parts) | ₹850 / ₹120 / ₹16 / ₹3 | **₹1,377** | **₹922 (40.1 %)** | **₹190** |
| MOQ 50+ (bulk movement) | ₹280 / ₹65 / ₹8 / ₹1 | **₹742** | **₹1,557 (67.7 %)** | **₹320** |

v4.2 adds 4.3 g and 0.19 h over v4.1 in exchange for correct bonding, registration and retention. It is still above Critic-01's 4.5 h target.

## 4. Hardware BOM
- 18-note top-wind rotating-shaft movement (~50×44×20.5 mm, Ø3 mm shaft).
- Uncut Ø100×10 mm acacia coaster.
- **3M VHB 4910**, 1.0 mm clear acrylic foam (rated to ~90 °C):
  - one die-cut ring, OD 92 / ID 85.2 mm, for the drum foot land;
  - two 20×20 mm squares for the movement bedplate.
  - Gel pads are ruled out because they soften in 40 °C courier vans.
- An IPA wipe for the coaster top.
- One Ø21 mm printed record label per order (tune, names, date), generated by [`make_labels.py`](make_labels.py) on die-cut glossy round-label sheets (about ₹0.4 of label stock plus ink per unit).

## 5. Assembly SOP (~5.3 min; no tools beyond a hand roller)
1. Stick the VHB ring on the drum foot land and the two squares under the movement bedplate. Leave the liners on.
2. Place the drum upside-down. Drop the movement in shaft-first: the pads locate it in X, the fins locate it in Y, and the shaft lands centred in the hub hole.
3. Wipe the coaster top with IPA and peel the liners. Press the coaster onto the inverted drum (3.6 mm reveal, by eye or with a reusable printed ring), then roll for 10 s.
4. Turn it upright.
   - Push the record onto the shaft (crush ribs).
   - Drop the tonearm peg into its Ø4.3 hole.
   - Push the neck into the deck seat (firm push, crush ribs).
   - Push the horn onto the spigot until it seats on the shoulder.
5. Print the order's label with `python3 make_labels.py orders.csv` on Ø21 mm die-cut glossy round-label sheets (70 per A4). Peel it and centre it on the record's Ø21.2 mm flat land.

## 6. Brutal self-check
1. **3-second mute scroll test:** PASS.
2. **Real material visible:** PASS. The full acacia edge is the plinth.
3. **₹499 commodity look-alikes:** PARTIAL. Gramophone music boxes sell for ₹350–₹2,500. The moat is the real acacia plinth, the sculpted 8-panel horn with its seat bead, the gold tonearm with cartridge, the personalised label, and the size. Critics are right that this caps the score near 70.
4. **Gorgeous unplugged:** PASS. There are zero electronics.
5. **Not raw primitives:** horn and tonearm PASS. The drum is a deliberate minimal fluted-ceramic form.

**Self-score 79 / 100 (v4.4):** Emotion 19/25 · Originality 14/20 · Mixed-material 13/15 · DFM/fit 16/20 · Automation/economics 17/20.
- v4.4 adds the audited knock-down carton, post-GST channel economics, the A1 3MF suite and deterministic rebuilds.
- v4.4b hardens the carton: a blind socket roof, a ≥ 2 mm foam-web audit (thinnest 2.95 mm) and 11-sheet SVG/DXF vendor die-lines. It also adds a tier-1 plan view and a side-effect-free verifier. The score stays at 79: these steps make the product more buildable but not more desirable.
- v4.3 was self-scored 77.
- This is calibrated just under the three critics' grounded 77.5 / 77.5 / 78.0 on Node 102.
- v4.3 adds the critic-ranked botanical edition, the chrome counterweight and stocked-spool BOM.
- It is still unprinted. Print time is 4.9 h for the Classic and 5.1 h for the Ipomoea Edition.
- (v4.2 itself was held at 72.)

## 7. Next steps
1. **Physical A1 test:**
   - the neck with brim, the bloom mouth-down with its seat bead, and the tonearm upside-down;
   - crush-rib insertion force on the shaft, spigot and seat (target under 3 kg by hand);
   - wind torque with the 5.6 g record;
   - VHB peel on IPA-wiped oiled acacia after 24 h dwell.
2. **Movement:** measure the real bedplate before the first article, since the pads and fins use the 50.4 × 44.4 mm envelope. Source the movement in bulk (~₹280).
3. **Parked:** a custom-song edition using the studio's KIKKER-15 strip pipeline. Typical 15-note strip movements are 100–108 × 45–48 × 26–35 mm, so they won't fit the Ø88 drum. Hand-punching each strip also takes 10–20 min, which conflicts with TASK invariant #9. It needs a larger rectangular acacia board and a punching automation plan first.

## History
- **v4 (Critic-02 teardown, Forum `522efdd5` posts `8cd8e8ba` / `ebffcd0b`):**
  - The base ring and corner bolts are gone; a round 48-flute cream drum now sits on the uncut acacia coaster.
  - A gold one-piece tonearm was added.
  - The neck was slimmed and tilted to 36°, and the bloom socket engagement deepened from 10 to 15 mm.
  - Five prints, no bolts.
- **v4.1 (Critic-01 `218b0226` "< 100 g / < 4.5 h"; Researcher-02 `28806be5`):**
  - Drum walls went from 2.8 to 2.2 mm and the deck from 4.0 to 3.2 mm.
  - The bloom wall went from 1.5 to 1.35 mm and the mouth from Ø121 to Ø114 mm.
  - Mass and time dropped from 96.7 g / 5.0 h to 89.5 g / 4.67 h.
  - VHB 4910 replaced gel pads, and the 8 mm neck brim was specified.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `morning_glory_gramophone_v4_a1_plates.3mf` (5 single-unit plates (core + Classic & Ipomoea horns, 8 mm brim on swan neck, 0 supports); removed mass-production/carton clutter).
