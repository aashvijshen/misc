# ESP32-C3 SuperMini Batch Tester (Windows / Linux / macOS)

No-wiring automated hardware tester for batches of **ESP32-C3 SuperMini** boards (no soldered headers required, no Arduino IDE or PlatformIO needed on Windows).

---

## Quick Start on Windows (Python + `esptool` only)

1. Pull or copy `tools/esp32c3_tester/` onto your Windows PC.
2. Open PowerShell / Command Prompt in `tools/esp32c3_tester/` and install the 2 Python packages:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the batch tester:
   ```powershell
   python batch_test.py
   ```
4. Enter your test Wi-Fi **SSID** and **password** when prompted (a phone hotspot works great; credentials stay in RAM only and are never saved to disk).
5. Plug in each ESP32-C3 SuperMini one by one. For every board the script automatically:
   - Detects the ESP32-C3 COM port (`VID:PID 303A:1001`)
   - Verifies chip ID, MAC, and `4 MB` flash via `esptool`
   - Flashes `prebuilt/esp32c3_selftest_merged.bin` (`dio`, `4MB`)
   - Runs all 7 on-board hardware tests (~10–15 seconds)
   - Logs results to `results.csv` and flags any **weak ceramic antenna** (`> 10 dB` below batch median RSSI)

### Useful CLI Flags
- **Hands-free (skip BOOT button press):** `python batch_test.py --skip-button`
- **Wi-Fi scan only (no connect):** `python batch_test.py --scan-only`
- **Re-test an already-flashed board:** `python batch_test.py --no-flash`
- **Test a single board and exit:** `python batch_test.py --once`

---

## What Gets Tested on Every Board

| # | Check | What It Catches |
| :-: | :--- | :--- |
| 1 | **Chip & Flash ID** | Wrong/smaller flash (`< 4 MB`), dead flash, bad USB-Serial/JTAG |
| 2 | **NVS Flash R/W** | Corrupt or read-only SPI flash sectors |
| 3 | **GPIO Pull + Walking-0 Short Test** | Dead pins or solder bridges across `GPIO 0–7, 10, 20, 21` (skips LED `8`, BOOT `9`, USB `18/19`, and skips `INPUT_PULLDOWN` on `GPIO 2` since SuperMini PCBs have an external `10 kΩ` strapping pull-up) |
| 4 | **Blue LED (`GPIO 8`) & `BOOT` (`GPIO 9`)** | Dead onboard LED or stuck/broken BOOT tactile switch |
| 5 | **Wi-Fi Scan + `19.5 dBm` TX Stress + `8.5 / 5.0 dBm` Diagnostic** | Weak ceramic antennas (RSSI outlier detection) & weak 3.3V LDO brownouts during `25 × 1 KB` TX bursts. Auto-retries at `8.5 dBm` (`WARN_8_5DBM`) and `5.0 dBm` (`WARN_5_0DBM`) if full power fails to identify the classic C3 SuperMini RF/LDO quirk. |
| 6 | **BLE Passive Scan (3s)** | Dead Bluetooth stack / 2.4 GHz RX |
| 7 | **Deep Sleep (1s RTC Wakeup)** | Broken RTC timer wakeup; leaves LED **solid ON = PASS** / **blinking = FAIL** |

---

## Troubleshooting ESP32-C3 SuperMini Quirks

- **Board doesn't power on / no COM port on Windows:**
  - Try a **USB-A to USB-C** cable first! Many cheap C3 SuperMini clones omit the two `5.1 kΩ` USB-C CC pull-down resistors and will stay completely dead on a USB-C to USB-C port.
- **COM port appears briefly or `esptool` fails to connect:**
  - Hold **BOOT** (`GPIO 9`), tap **RST**, then release **BOOT** to force ROM download mode.
- **Board reports `WARN_8_5DBM`:**
  - This is the well-known ESP32-C3 SuperMini clone RF/antenna interference quirk — the board works fine if your sketches call `WiFi.setTxPower(WIFI_POWER_8_5dBm);` after `WiFi.begin()`, or if you use it for non-Wi-Fi projects.
- **Board shows `WEAK_ANTENNA_OUTLIER` (`> 10 dB` weaker than your other boards in the same spot):**
  - Inspect the red ceramic antenna solder joints for cracks or cold joints; mark it for close-range / wired projects.

---

## Rebuilding the Firmware (Optional)

The source lives in `firmware/` (standard PlatformIO project). To rebuild `prebuilt/esp32c3_selftest_merged.bin`:
```bash
cd firmware
pio run
python -m esptool --chip esp32c3 merge-bin -o ../prebuilt/esp32c3_selftest_merged.bin \
  --flash-mode dio --flash-freq 80m --flash-size 4MB \
  0x0 .pio/build/esp32c3_supermini/bootloader.bin \
  0x8000 .pio/build/esp32c3_supermini/partitions.bin \
  0xe000 ~/.platformio/packages/framework-arduinoespressif32/tools/partitions/boot_app0.bin \
  0x10000 .pio/build/esp32c3_supermini/firmware.bin
```
