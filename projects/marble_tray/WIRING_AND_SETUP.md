# Paired Long-Distance Presence Tray — Wiring, Deployment & Pairing Guide

## 1. Electronics Bench Wiring (`ESP32-C3 SuperMini`)

```mermaid
flowchart LR
    subgraph USB["5V USB-C Power"]
        MCU["ESP32-C3 SuperMini<br/>(Rear 18.4 mm Cradle)"]
    end

    subgraph HALOS["3× 12-LED WS2812B Rings (5V Rail)"]
        CAP["470 µF Cap<br/>(5V ↔ GND)"]
        R1["Left Ring<br/>(LEDs 0..11)"]
        R2["Center Ring<br/>(LEDs 12..23)"]
        R3["Right Ring<br/>(LEDs 24..35)"]
    end

    subgraph SENSORS["3× SS49E Linear Hall Sensors (3.3V Rail)"]
        H0["Left SS49E<br/>(+ Ø6×3 Bias Magnet)"]
        H1["Center SS49E<br/>(+ Ø6×3 Bias Magnet)"]
        H2["Right SS49E<br/>(+ Ø6×3 Bias Magnet)"]
    end

    MCU -- "5V & GND" --> CAP --> R1 --> R2 --> R3
    MCU -- "GPIO6 -> 330 Ω" --> R1
    R1 -- "DOUT -> DIN" --> R2
    R2 -- "DOUT -> DIN" --> R3

    MCU -- "3V3 & GND" --> H0 & H1 & H2
    H0 -- "OUT -> GPIO1 (ADC1)" --> MCU
    H1 -- "OUT -> GPIO3 (ADC1)" --> MCU
    H2 -- "OUT -> GPIO4 (ADC1)" --> MCU
```

### Pinout Reference Table
| Component | Pin | `ESP32-C3 SuperMini` *(Default)* | `ESP32 DevKit` *(Alt Env)* | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Left `SS49E`** | `Pin 1 (VCC)` / `Pin 2 (GND)` / `Pin 3 (OUT)` | `3V3` / `GND` / **`GPIO1`** | `3V3` / `GND` / `GPIO32` | Looking at the **flat printed face** of TO-92 with leads pointing down: Left = `VCC (3.3V)`, Middle = `GND`, Right = `OUT`. |
| **Center `SS49E`** | `Pin 1 (VCC)` / `Pin 2 (GND)` / `Pin 3 (OUT)` | `3V3` / `GND` / **`GPIO3`** | `3V3` / `GND` / `GPIO33` | Powered from `3.3V` so analog output never exceeds `3.3V`. |
| **Right `SS49E`** | `Pin 1 (VCC)` / `Pin 2 (GND)` / `Pin 3 (OUT)` | `3V3` / `GND` / **`GPIO4`** | `3V3` / `GND` / `GPIO34` | Polarity-agnostic: works identically whether each `Ø 6×3 mm` bias magnet is seated North-up or South-up! |
| **`WS2812B` Ring 1 (Left)** | `5V` / `GND` / `DIN` | `5V` / `GND` / **`GPIO6`** *(via `330 Ω`)* | `5V` / `GND` / `GPIO27` | Place a `470 µF` (`6.3V+`) capacitor across `5V` and `GND` near the MCU bay. Chain `Ring 1 DOUT → Ring 2 DIN` and `Ring 2 DOUT → Ring 3 DIN`. |
| **Setup Failsafe Button** | Tactile `BOOT` | Onboard **`GPIO9`** | Onboard `GPIO0` | Accessible through the rear USB arch if ever needed before sensor assembly. |

### Physical Assembly Order in [`base_plinth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/base_plinth.stl) *(v3.0 Gallery Edition)*
1. **Press-Fit Offset Flux-Nulling Magnets (`3× Ø 6 × 3 mm`)**: Press one neodymium magnet into the circular front pocket (`Y = -22.92 mm`, `Z = 8.95..11.95 mm`) inside each of the three central sensor towers. Magnet polarity (N-up vs S-up) does not matter—the `-3.92 mm` Y-offset places the centered `SS49E` right on the dipole's `B_z` nodal root (`~ +11 G` idle bias, zero `3.3V` rail saturation!) and firmware calibrates signed travel automatically.
2. **Seat Linear Hall Sensors (`3× SS49E`)**: Bend the three leads of each `SS49E` `90°` downward into the rear lead channel so the flat `TO-92` body rests horizontally in its dedicated `4.80 × 3.35 mm` upper seat (`Z = 12.05..13.70 mm`), and tuck the 3 thin silicone wires along the `Z = 8.20..10.40 mm` under-ring `+Y` groove into the rear MCU bay.
3. **Mount Addressable Halo Rings (`3× 12-LED WS2812B`)**: Drop the three `OD 37 mm / ID 23 mm` rings over the `Ø 21.2 mm` towers onto their raised `Z = 10.40 mm` shelves (`only 8.35 mm` below the `0.40 mm` 2-layer halo window!) inside the `Z = 14.15 mm` optical labyrinth dams, routing the `5V`, `GND`, and `DOUT → DIN` jumpers out the hidden `+Y` rear dam slots.
4. **Seat `ESP32-C3 SuperMini` & Cut Mini Breadboard**: Slide the `ESP32-C3 SuperMini` onto the central stepped ledges (`Z = 3.60 mm`, `Y = +25.6..+48.5 mm`) until its USB-C receptacle aligns flush behind the `1.68 mm` rear port bulkhead (backed by the `-Y` push-stop wall). Stick your cut mini breadboard (`SYB-170` with foam backing peeled off, `8.5 mm` tall) onto either flat `36 × 46.5 mm` side floor bay (`X = ±[11.5..47.5], Y = +1.5..+48.0 mm`—aligned beneath the **`17.20 mm`-tall headroom vaults** in `top_deck`) and wire the `5V`, `3V3`, `GND`, `330 Ω` resistor, `470 µF` capacitor, and sensor jumpers using folded `22 AWG` / `90°`-bent leads.
5. **Close Gallery Deck, Fasten & Apply Silicone Feet**: Flip [`top_deck.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/top_deck.stl) right-side up from its Top-Face-Down Textured PEI print orientation, seat its perimeter rabbet groove and `3×` 12-vane optical labyrinth grooves onto `base_plinth`, fasten from underneath with **`4× M3 × 12 mm`** socket-head cap screws at `(±76.0, ±38.0) mm` (`+1.65 mm` recessed inside the plinth), press **`4× Ø 10 × 2 mm` self-adhesive silicone bumper feet** over the corner counterbores, and drop the **`3× Ø 22.0 mm` solid steel / magnetic hematite spheres** into the Rear Home Nests!

---

## 2. Deploy Your Zero-Knowledge Cloudflare Relay (One-Time, Free Tier)

From [`projects/marble_tray/cloudflare_relay/`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/cloudflare_relay/):

```bash
cd ~/playground/3d/projects/marble_tray/cloudflare_relay
npm install
npx wrangler login
npx wrangler deploy
```

Note the printed Worker hostname (e.g. `marble-tray-relay.<your-subdomain>.workers.dev`), then set your private stateless edge gate secret (generate a random passphrase or `openssl rand -hex 24`):

```bash
npx wrangler secret put WORKER_GATE_SECRET
```

- **Why this fits 100% inside Cloudflare's Free Plan**: `wrangler.toml` registers `TrayRoomDO` under `new_sqlite_classes` and enables Cloudflare's C++ edge `setWebSocketAutoResponse("ping", "pong")` so `45s` JioFiber/Airtel NAT keepalives never wake the hibernating Durable Object—it only wakes for milliseconds when a marble actually moves.

---

## 3. Flash Both Trays & Provision on Your Desk

1. **Build & Upload Firmware** from [`projects/marble_tray/firmware/`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/firmware/):
   ```bash
   cd ~/playground/3d/projects/marble_tray/firmware
   pio run -e esp32c3_supermini -t upload
   ```
2. **First-Boot Automatic Setup AP**:
   - An unprovisioned tray boots straight into Setup Mode (rings breathe soft indigo-violet) and broadcasts Wi-Fi **`MarbleTray-XXXX`** (initial WPA2 password: `marble-setup-99`).
   - Connect on your phone or laptop and open **`http://192.168.4.1`** (auto-opens via captive portal).
3. **30-Second Hall Calibration (Do on Both Trays)**:
   - With all 3 dimples empty, tap **`1. Capture Empty`**.
   - Place the 3 steel-core spheres into `Left`, `Center`, and `Right` (watch all 3 live millivolt bars jump!) and tap **`2. Capture Occupied`**.
4. **Multi-Peer Cryptographic Pairing & Custom RGB Colors (`User A ↔ User B ↔ User C`)**:
   - Each tray exposes **Peer Slot 1** and **Peer Slot 2** in the v2.0 UI (backed by a `12`-peer multiplexed engine using `< 4 KB` of peer state RAM + a single `wss://<host>/v2/mux` TLS socket).
   - **Connecting `User B` to both `User A` and `User C`**:
     1. On **User B's tray**, enter your `*.workers.dev` hostname and `WORKER_GATE_SECRET`.
     2. Under **Peer Slot 1**, name it `"User A"`, pick User A's **24-bit signature RGB color** (e.g. Warm Coral `#ff6c2a`), and click **`Generate MT1 Token`**—paste that token into **User A's tray** (`Import Partner Token`).
     3. Under **Peer Slot 2**, name it `"User C"`, pick User C's **24-bit signature RGB color** (e.g. Ocean Teal `#1cd4c4`), and click **`Generate MT1 Token`**—paste that second token into **User C's tray**.
     - *Zero-Knowledge Isolation*: `User A` and `User C` receive completely separate `256-bit` `AES-256-GCM` keys and separate Cloudflare Durable Object rooms (`Room_AB` vs `Room_BC`); they never see each other's signals.
   - **Outgoing Dimple Routing (`Section 4`)**:
     - Each dimple (`Left`, `Center`, `Right`) lets you choose **`Send: Both Peers`**, **`Send: Peer 1 Only`**, or **`Send: Peer 2 Only`**—so `User B` can broadcast shared presence or dedicate individual dimples to specific friends.
     - Incoming signals always illuminate in each sender's assigned RGB color, or automatically split the `12-LED WS2812B` ring into **orbiting multi-color sectors** (`6+6` LEDs for 2 simultaneous peers, scaling up to `12` peers) when multiple friends place a marble in the same slot at once!
5. **Personalize & Lock Down Before Gifting**:
   - Set Primary + Backup Wi-Fi credentials, local Timezone (`IST-5:30` or partner's timezone), Quiet Hours, custom **Setup Wi-Fi WPA2 Password** (`>= 8` chars), and optional **Setup UI PIN**, then click **`Save & Reboot into Locked Sync Mode`**.

---

## 4. Re-Entering Setup Mode Later & Updating Firmware

- **Power-Cut-Safe Two-Beat 3-Marble Unlock** (for changing Wi-Fi routers or uploading a `.bin` firmware update without opening the enclosure):
  1. Plug in USB-C power while watching the amber boot sweep (`0–5s`) and **place all 3 marbles into the 3 active dimples**.
  2. Within `0.5s`, all 3 halos pulse **emerald green**—**lift any marble within `3.5 seconds`** to confirm human intent!
  3. The halos turn breathing indigo-violet (`MarbleTray-XXXX` @ `http://192.168.4.1` opens for `15 minutes`, then auto-locks if left idle).
  - *(Why two beats? If a BESCOM power cut happens while 3 marbles were already resting in the dimples, nobody lifts a marble during the 3.5s green window, so the tray automatically resumes normal encrypted sync instead of getting stuck in Setup Mode!)*
