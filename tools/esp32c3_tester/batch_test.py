#!/usr/bin/env python3
"""
ESP32-C3 SuperMini Automated Batch Tester (Windows / Linux / macOS)

Flashes the prebuilt self-test firmware onto each ESP32-C3 SuperMini board via
esptool, runs a no-wiring hardware + Wi-Fi TX stress + BLE + Deep Sleep suite
over native USB-Serial/JTAG, and logs every board to results.csv.

Usage:
    python batch_test.py
    python batch_test.py --skip-button
    python batch_test.py --scan-only
    python batch_test.py --port COM5 --no-flash
"""

from __future__ import annotations

import argparse
import csv
import getpass
import os
import re
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("Missing dependency 'pyserial'. Install with:\n  pip install -r requirements.txt")
    sys.exit(1)

try:
    import esptool as _esptool_mod
except ImportError:
    print("Missing dependency 'esptool'. Install with:\n  pip install -r requirements.txt")
    sys.exit(1)


ESPRESSIF_VID = 0x303A
DEFAULT_BIN = Path(__file__).resolve().parent / "prebuilt" / "esp32c3_selftest_merged.bin"
DEFAULT_CSV = Path(__file__).resolve().parent / "results.csv"

CSV_FIELDS = [
    "timestamp",
    "board_num",
    "mac",
    "model",
    "chip_rev",
    "flash_esptool",
    "flash_check",
    "temp_c",
    "nvs",
    "gpio",
    "button",
    "wifi_aps",
    "wifi_scan_rssi",
    "wifi_tier",
    "wifi_rssi",
    "wifi_conn_ms",
    "wifi_tx_ok",
    "ble_count",
    "ble_rssi",
    "sleep_wake",
    "overall_status",
    "notes",
]


def enable_windows_ansi() -> None:
    """Enable ANSI escape colors in Windows cmd.exe / PowerShell."""
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    CYAN = "\033[96m"


def esptool_is_v5() -> bool:
    ver = getattr(_esptool_mod, "__version__", "4.0")
    try:
        major = int(str(ver).split(".")[0])
        return major >= 5
    except Exception:
        return False


def esptool_cmd(*args: str) -> List[str]:
    return [sys.executable, "-m", "esptool", *args]


def find_espressif_ports() -> List[Tuple[str, str]]:
    """Return list of (device, description) for connected Espressif USB devices."""
    found = []
    for p in list_ports.comports():
        if p.vid == ESPRESSIF_VID:
            found.append((p.device, p.description or "ESP32-C3"))
    return sorted(found, key=lambda x: x[0])


def open_serial_clean(port: str, baud: int = 115200, timeout: float = 0.25) -> serial.Serial:
    """Open serial without toggling DTR/RTS (avoids resetting native USB-JTAG on Windows)."""
    ser = serial.Serial()
    ser.port = port
    ser.baudrate = baud
    ser.timeout = timeout
    ser.write_timeout = 1.0
    ser.dtr = False
    ser.rts = False
    ser.open()
    return ser


def wait_for_port_present(preferred_port: Optional[str], timeout_s: float = 15.0) -> Optional[str]:
    """Wait until an Espressif COM port appears (returns device name or None)."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        ports = find_espressif_ports()
        if preferred_port:
            for dev, _ in ports:
                if dev.upper() == preferred_port.upper():
                    return dev
            # Also check all ports in case user passed a non-Espressif USB-UART adapter
            all_devs = [p.device for p in list_ports.comports()]
            for dev in all_devs:
                if dev.upper() == preferred_port.upper():
                    return dev
        if ports:
            return ports[0][0]
        time.sleep(0.2)
    return None


def wait_for_port_removed(port: str) -> None:
    """Block until the currently tested board is unplugged."""
    print(f"\n{C.CYAN}>>> Unplug this board ({port}) to continue (Ctrl+C to finish)...{C.RESET}")
    while True:
        current = {p.device.upper() for p in list_ports.comports()}
        if port.upper() not in current:
            time.sleep(0.4)
            return
        time.sleep(0.25)


@dataclass
class BoardResult:
    timestamp: str = ""
    board_num: int = 0
    mac: str = ""
    model: str = ""
    chip_rev: str = ""
    flash_esptool: str = ""
    flash_check: str = ""
    temp_c: str = ""
    nvs: str = ""
    gpio: str = ""
    button: str = ""
    wifi_aps: str = ""
    wifi_scan_rssi: str = ""
    wifi_tier: str = ""
    wifi_rssi: Optional[int] = None
    wifi_conn_ms: str = ""
    wifi_tx_ok: str = ""
    ble_count: str = ""
    ble_rssi: str = ""
    sleep_wake: str = ""
    overall_status: str = "FAIL"
    notes: List[str] = field(default_factory=list)

    def to_csv_row(self) -> Dict[str, str]:
        return {
            "timestamp": self.timestamp,
            "board_num": str(self.board_num),
            "mac": self.mac,
            "model": self.model,
            "chip_rev": self.chip_rev,
            "flash_esptool": self.flash_esptool,
            "flash_check": self.flash_check,
            "temp_c": self.temp_c,
            "nvs": self.nvs,
            "gpio": self.gpio,
            "button": self.button,
            "wifi_aps": self.wifi_aps,
            "wifi_scan_rssi": self.wifi_scan_rssi,
            "wifi_tier": self.wifi_tier,
            "wifi_rssi": "" if self.wifi_rssi is None else str(self.wifi_rssi),
            "wifi_conn_ms": self.wifi_conn_ms,
            "wifi_tx_ok": self.wifi_tx_ok,
            "ble_count": self.ble_count,
            "ble_rssi": self.ble_rssi,
            "sleep_wake": self.sleep_wake,
            "overall_status": self.overall_status,
            "notes": "; ".join(self.notes),
        }


def run_esptool_flash(port: str, bin_path: Path, baud: int, res: BoardResult) -> bool:
    """Verify chip/flash via esptool and write the merged self-test binary."""
    v5 = esptool_is_v5()
    cmd_flash_id = "flash-id" if v5 else "flash_id"
    cmd_write_flash = "write-flash" if v5 else "write_flash"
    arg_before = "default-reset" if v5 else "default_reset"
    arg_after = "hard-reset" if v5 else "hard_reset"
    flag_flash_mode = "--flash-mode" if v5 else "--flash_mode"
    flag_flash_size = "--flash-size" if v5 else "--flash_size"

    print(f"  [1/3] Checking chip & flash ID via esptool on {port}...")
    id_proc = subprocess.run(
        esptool_cmd("--chip", "esp32c3", "--port", port, "--baud", str(baud), cmd_flash_id),
        capture_output=True,
        text=True,
        timeout=30,
    )
    out = id_proc.stdout + "\n" + id_proc.stderr
    if id_proc.returncode != 0:
        print(f"  {C.RED}esptool flash_id failed!{C.RESET}")
        print(f"  {C.DIM}Tip: Hold BOOT, tap RST, release BOOT, then retry.{C.RESET}")
        for line in out.strip().splitlines()[-8:]:
            print(f"    {C.DIM}{line}{C.RESET}")
        res.notes.append("esptool_connect_failed")
        return False

    mac_m = re.search(r"MAC:\s*([0-9a-fA-F:]{17})", out)
    if mac_m:
        res.mac = mac_m.group(1).upper()
    size_m = re.search(r"Detected flash size:\s*(\S+)", out)
    if size_m:
        res.flash_esptool = size_m.group(1)
    print(f"        MAC={res.mac or '?'} | Detected Flash={res.flash_esptool or '?'}")
    if res.flash_esptool and res.flash_esptool.upper() not in ("4MB", "8MB", "16MB"):
        res.notes.append(f"unexpected_flash_size({res.flash_esptool})")

    print(f"  [2/3] Flashing {bin_path.name} (dio, 4MB, @0x0)...")
    flash_proc = subprocess.run(
        esptool_cmd(
            "--chip", "esp32c3",
            "--port", port,
            "--baud", str(baud),
            "--before", arg_before,
            "--after", arg_after,
            cmd_write_flash,
            "-z",
            flag_flash_mode, "dio",
            flag_flash_size, "4MB",
            "0x0", str(bin_path),
        ),
        capture_output=True,
        text=True,
        timeout=60,
    )
    if flash_proc.returncode != 0:
        print(f"  {C.RED}Flashing failed!{C.RESET}")
        for line in (flash_proc.stdout + "\n" + flash_proc.stderr).strip().splitlines()[-10:]:
            print(f"    {C.DIM}{line}{C.RESET}")
        res.notes.append("esptool_flash_failed")
        return False

    print(f"        {C.GREEN}Flash OK{C.RESET} — waiting for USB-CDC reboot...")
    time.sleep(0.9)
    return True


def open_with_retry(port_hint: Optional[str], timeout_s: float = 12.0) -> Tuple[Optional[serial.Serial], Optional[str]]:
    """Wait for COM port to appear after reset/sleep and open it cleanly."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        port = wait_for_port_present(port_hint, timeout_s=min(2.0, max(0.2, deadline - time.monotonic())))
        if not port:
            continue
        try:
            ser = open_serial_clean(port)
            return ser, port
        except (serial.SerialException, PermissionError, OSError):
            time.sleep(0.3)
    return None, None


def run_serial_selftest(
    port_hint: str,
    ssid: str,
    password: str,
    skip_btn: bool,
    skip_sleep: bool,
    res: BoardResult,
) -> Tuple[bool, str]:
    """Handshake with firmware, stream all checks, handle deep-sleep reconnect."""
    print("  [3/3] Connecting over USB Serial & running self-test...")
    ser, active_port = open_with_retry(port_hint, timeout_s=12.0)
    if not ser or not active_port:
        print(f"  {C.RED}Could not open USB serial port after reboot!{C.RESET}")
        res.notes.append("serial_reopen_failed")
        return False, port_hint

    core_pass: Optional[bool] = None
    saw_sleeping = False
    saw_info = False
    started = False

    try:
        # Phase 1: Wait for @@READY or @@ACK
        deadline = time.monotonic() + 12.0
        last_ping = 0.0
        while time.monotonic() < deadline:
            now = time.monotonic()
            if now - last_ping > 0.6:
                try:
                    ser.write(b"PING\n")
                    ser.flush()
                except Exception:
                    pass
                last_ping = now

            raw = ser.readline()
            if not raw:
                continue
            line = raw.decode("utf-8", errors="replace").strip()
            if line.startswith("@@ACK") or line.startswith("@@READY"):
                # Send test configuration & trigger run
                ser.write(b"PING\n")
                ser.flush()
                time.sleep(0.08)
                ser.reset_input_buffer()
                if ssid:
                    ser.write(f"SSID:{ssid}\n".encode("utf-8"))
                    ser.write(f"PASS:{password}\n".encode("utf-8"))
                ser.write(
                    f"OPTS:SKIP_BTN={1 if skip_btn else 0},SKIP_SLEEP={1 if skip_sleep else 0}\n".encode("utf-8")
                )
                ser.write(b"GO\n")
                ser.flush()
                started = True
                break

        if not started:
            print(f"  {C.RED}Firmware did not respond with @@READY / @@ACK.{C.RESET}")
            res.notes.append("firmware_handshake_timeout")
            return False, active_port

        # Phase 2: Stream checks until @@SLEEPING or @@CHECK:SLEEP=SKIP
        test_deadline = time.monotonic() + 75.0
        while time.monotonic() < test_deadline:
            try:
                raw = ser.readline()
            except (serial.SerialException, OSError):
                if saw_sleeping:
                    break
                print(f"  {C.RED}USB disconnected mid-test (likely 3.3V LDO brownout or reset)!{C.RESET}")
                res.notes.append("usb_disconnect_mid_test_brownout")
                return False, active_port

            if not raw:
                continue
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue

            if line.startswith("@@READY:"):
                if not saw_info:
                    # Benign queued @@READY emitted right before GO was processed
                    continue
                # Unexpected reboot in the middle of the test!
                reason = line.split("=", 1)[-1]
                print(f"  {C.RED}UNEXPECTED REBOOT MID-TEST (reset_reason={reason})!{C.RESET}")
                res.notes.append(f"unexpected_reset_mid_test({reason})")
                return False, active_port

            elif line.startswith("@@INFO:"):
                saw_info = True
                kv = dict(item.split("=", 1) for item in line[7:].split(",") if "=" in item)
                res.mac = kv.get("MAC", res.mac)
                res.model = kv.get("MODEL", "")
                res.chip_rev = kv.get("REV", "")
                res.temp_c = kv.get("TEMP_C", "")
                print(
                    f"        Chip: {res.model} rev {res.chip_rev} | MAC {res.mac} | "
                    f"Temp {res.temp_c} C | Heap {kv.get('HEAP', '?')} B"
                )

            elif line.startswith("@@CHECK:FLASH="):
                status, detail = line[14:].split(":", 1)
                res.flash_check = f"{status} ({detail})"
                col = C.GREEN if status == "PASS" else C.RED
                print(f"        Flash & Temp : {col}{status}{C.RESET} ({detail})")
                if status != "PASS":
                    res.notes.append(f"flash_fail({detail})")

            elif line.startswith("@@CHECK:NVS="):
                status, detail = line[12:].split(":", 1)
                res.nvs = status
                col = C.GREEN if status == "PASS" else C.RED
                print(f"        NVS R/W      : {col}{status}{C.RESET} ({detail})")
                if status != "PASS":
                    res.notes.append(f"nvs_fail({detail})")

            elif line.startswith("@@CHECK:GPIO="):
                status, detail = line[13:].split(":", 1)
                res.gpio = status if status == "PASS" else f"FAIL:{detail}"
                col = C.GREEN if status == "PASS" else C.RED
                print(f"        GPIO Shorts  : {col}{status}{C.RESET} ({detail})")
                if status != "PASS":
                    res.notes.append(f"gpio_fail({detail})")

            elif line.startswith("@@PROMPT:PRESS_BOOT"):
                print(f"        {C.YELLOW}{C.BOLD}>>> Tap the BOOT button on the board now (10s)...{C.RESET}")

            elif line.startswith("@@CHECK:BUTTON="):
                status, detail = line[15:].split(":", 1)
                res.button = status
                col = C.GREEN if status in ("PASS", "SKIP") else C.RED
                print(f"        LED & BOOT   : {col}{status}{C.RESET} ({detail})")
                if status == "FAIL":
                    res.notes.append(f"button_fail({detail})")

            elif line.startswith("@@CHECK:WIFI_SCAN="):
                parts = line[18:].split(":")
                status = parts[0]
                res.wifi_aps = parts[1] if len(parts) > 1 else ""
                best_rssi = parts[2] if len(parts) > 2 else ""
                res.wifi_scan_rssi = parts[3] if len(parts) > 3 else ""
                col = C.GREEN if status == "PASS" else C.RED
                print(
                    f"        Wi-Fi Scan   : {col}{status}{C.RESET} "
                    f"({res.wifi_aps} APs, strongest {best_rssi} dBm, target {res.wifi_scan_rssi} dBm)"
                )
                if status != "PASS":
                    res.notes.append("wifi_scan_0_aps")

            elif line.startswith("@@CHECK:WIFI_CONN="):
                parts = line[18:].split(":", 5)
                status = parts[0]
                res.wifi_tier = parts[1] if len(parts) > 1 else ""
                try:
                    rssi_val = int(parts[2])
                    if rssi_val > -127 and rssi_val != 0:
                        res.wifi_rssi = rssi_val
                except Exception:
                    pass
                res.wifi_conn_ms = parts[3] if len(parts) > 3 else ""
                res.wifi_tx_ok = parts[4] if len(parts) > 4 else ""
                detail = parts[5] if len(parts) > 5 else ""

                if status == "PASS":
                    col = C.GREEN
                elif status in ("WARN", "SKIP"):
                    col = C.YELLOW
                else:
                    col = C.RED
                print(
                    f"        Wi-Fi Stress : {col}{status}{C.RESET} "
                    f"[{res.wifi_tier}] RSSI={res.wifi_rssi} dBm, "
                    f"conn={res.wifi_conn_ms} ms, TX={res.wifi_tx_ok}/25 ({detail})"
                )
                if res.wifi_tier == "DEGRADED_8_5DBM":
                    res.notes.append("SUPERMINI_ANTENNA_OR_LDO_QUIRK(8.5dBm_only)")
                elif res.wifi_tier == "DEGRADED_5_0DBM":
                    res.notes.append("SUPERMINI_ANTENNA_OR_LDO_QUIRK(5.0dBm_only)")
                elif status == "FAIL":
                    res.notes.append(f"wifi_connect_fail({detail})")

            elif line.startswith("@@CHECK:BLE="):
                parts = line[12:].split(":")
                status = parts[0]
                res.ble_count = parts[1] if len(parts) > 1 else ""
                res.ble_rssi = parts[2] if len(parts) > 2 else ""
                col = C.GREEN if status == "PASS" else (C.YELLOW if status == "WARN" else C.RED)
                print(
                    f"        BLE Scan (3s): {col}{status}{C.RESET} "
                    f"({res.ble_count} devices, best {res.ble_rssi} dBm)"
                )
                if status == "WARN":
                    res.notes.append("ble_0_devices_seen")
                elif status == "FAIL":
                    res.notes.append("ble_init_fail")

            elif line.startswith("@@SUMMARY:CORE="):
                core_pass = (line.split("=", 1)[1].strip() == "PASS")

            elif line.startswith("@@SLEEPING:"):
                saw_sleeping = True
                print("        Deep Sleep   : sleeping 1.0s (closing COM for Windows USB reconnect)...")
                break

            elif line.startswith("@@CHECK:SLEEP=SKIP"):
                res.sleep_wake = "SKIP"
                print(f"        Deep Sleep   : {C.YELLOW}SKIP{C.RESET}")
                break
    finally:
        # Always close immediately (critical on Windows before USB disconnects during deep sleep!)
        try:
            ser.close()
        except Exception:
            pass

    if core_pass is None:
        print(f"  {C.RED}Test timed out before completion.{C.RESET}")
        res.notes.append("selftest_timeout")
        return False, active_port

    # Phase 3: Deep sleep RTC timer wakeup verification
    sleep_ok = True
    if saw_sleeping and not skip_sleep:
        time.sleep(0.8)  # Allow chip to sleep & drop USB cleanly
        wake_ser, wake_port = open_with_retry(active_port, timeout_s=10.0)
        if wake_port:
            active_port = wake_port
        if not wake_ser:
            print(f"        Deep Sleep   : {C.RED}FAIL{C.RESET} (COM port did not return after wakeup)")
            res.sleep_wake = "FAIL"
            res.notes.append("sleep_wake_com_timeout")
            sleep_ok = False
        else:
            wake_seen = False
            try:
                w_deadline = time.monotonic() + 8.0
                while time.monotonic() < w_deadline:
                    raw = wake_ser.readline()
                    if not raw:
                        continue
                    wline = raw.decode("utf-8", errors="replace").strip()
                    if wline.startswith("@@WAKE:TIMER:"):
                        wake_seen = True
                        wake_ser.write(b"ACK_WAKE\n")
                        wake_ser.flush()
                        break
                    if wline.startswith("@@READY:"):
                        res.notes.append(f"sleep_wrong_wake({wline})")
                        break
            finally:
                try:
                    wake_ser.close()
                except Exception:
                    pass

            if wake_seen:
                res.sleep_wake = "PASS"
                print(f"        Deep Sleep   : {C.GREEN}PASS{C.RESET} (RTC timer wakeup verified)")
            else:
                res.sleep_wake = "FAIL"
                print(f"        Deep Sleep   : {C.RED}FAIL{C.RESET} (did not receive @@WAKE:TIMER)")
                res.notes.append("sleep_wake_banner_missing")
                sleep_ok = False

    overall_ok = bool(core_pass and sleep_ok)
    if (
        not overall_ok
        and res.wifi_tier in ("DEGRADED_8_5DBM", "DEGRADED_5_0DBM")
        and sleep_ok
        and res.gpio == "PASS"
        and res.nvs == "PASS"
    ):
        res.overall_status = "WARN_8_5DBM" if res.wifi_tier == "DEGRADED_8_5DBM" else "WARN_5_0DBM"
    else:
        res.overall_status = "PASS" if overall_ok else "FAIL"

    return overall_ok, active_port


def append_csv(csv_path: Path, res: BoardResult) -> None:
    write_header = not csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow(res.to_csv_row())


def print_batch_summary(results: List[BoardResult]) -> None:
    if not results:
        return

    rssis = [r.wifi_rssi for r in results if r.wifi_rssi is not None]
    med_rssi = statistics.median(rssis) if len(rssis) >= 2 else None

    print(f"\n{C.BOLD}=== Running Batch Summary ({len(results)} boards) ==={C.RESET}")
    if med_rssi is not None:
        print(f"Batch Wi-Fi Median RSSI: {med_rssi:.1f} dBm (flagging boards > 10 dB weaker)")
    print(f"{'#':>3}  {'MAC':<17}  {'GPIO':<6}  {'Wi-Fi':<15}  {'RSSI':>8}  {'BLE':>4}  {'Sleep':<5}  {'Status'}")
    print("-" * 78)

    for r in results:
        rssi_str = f"{r.wifi_rssi} dBm" if r.wifi_rssi is not None else "n/a"
        outlier = ""
        if med_rssi is not None and r.wifi_rssi is not None and (med_rssi - r.wifi_rssi) >= 10.0:
            outlier = f" {C.YELLOW}[WEAK ANTENNA: {r.wifi_rssi - med_rssi:+.0f} dB]{C.RESET}"
        if r.overall_status == "PASS":
            st_col = C.GREEN
        elif r.overall_status.startswith("WARN"):
            st_col = C.YELLOW
        else:
            st_col = C.RED
        gpio_short = "PASS" if r.gpio == "PASS" else "FAIL"
        print(
            f"{r.board_num:>3}  {r.mac or 'unknown':<17}  {gpio_short:<6}  "
            f"{(r.wifi_tier or '-'):<15}  {rssi_str:>8}  {(r.ble_count or '-'):>4}  "
            f"{(r.sleep_wake or '-'):<5}  {st_col}{r.overall_status}{C.RESET}{outlier}"
        )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="ESP32-C3 SuperMini Automated Batch Tester")
    p.add_argument("--bin", type=Path, default=DEFAULT_BIN, help="Path to merged .bin firmware")
    p.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Output CSV log file")
    p.add_argument("--port", type=str, default=None, help="Pin a specific COM port (auto-detects by default)")
    p.add_argument("--baud", type=int, default=460800, help="esptool flash baud rate (default: 460800)")
    p.add_argument("--ssid", type=str, default=None, help="Wi-Fi SSID for TX stress test (prompted if omitted)")
    p.add_argument("--password", type=str, default=None, help="Wi-Fi password (prompted securely if omitted)")
    p.add_argument("--scan-only", action="store_true", help="Skip Wi-Fi connect stress test (scan only)")
    p.add_argument("--skip-button", action="store_true", help="Skip interactive BOOT button press check")
    p.add_argument("--skip-sleep", action="store_true", help="Skip 1s deep-sleep wakeup check")
    p.add_argument("--no-flash", action="store_true", help="Skip flashing (test already-flashed boards)")
    p.add_argument("--once", action="store_true", help="Test a single board and exit")
    return p.parse_args()


def main() -> int:
    enable_windows_ansi()
    args = parse_args()

    if not args.no_flash and not args.bin.exists():
        print(f"{C.RED}Firmware binary not found: {args.bin}{C.RESET}")
        print("Build it with PlatformIO or pass --bin <path>.")
        return 1

    ssid = ""
    password = ""
    if not args.scan_only:
        ssid = args.ssid if args.ssid is not None else input("Wi-Fi SSID for TX stress test (leave blank for scan-only): ").strip()
        if ssid:
            password = args.password if args.password is not None else getpass.getpass(f"Wi-Fi password for '{ssid}' (hidden, Enter if open): ")

    print(f"\n{C.BOLD}ESP32-C3 SuperMini Batch Tester Ready{C.RESET}")
    print(f"  Firmware : {'(no-flash)' if args.no_flash else args.bin}")
    print(f"  CSV Log  : {args.csv}")
    print(f"  Wi-Fi    : {ssid if ssid else '(scan-only)'}")
    print(f"  Options  : skip_button={args.skip_button}, skip_sleep={args.skip_sleep}")

    results: List[BoardResult] = []
    board_num = 0

    try:
        while True:
            board_num += 1
            print(f"\n{C.CYAN}============================================================{C.RESET}")
            print(f"{C.CYAN}Plug in ESP32-C3 SuperMini #{board_num} (Ctrl+C to quit)...{C.RESET}")

            port = None
            while port is None:
                port = wait_for_port_present(args.port, timeout_s=1.0)

            print(f"Detected ESP32-C3 on {C.BOLD}{port}{C.RESET} — starting Board #{board_num}...")
            res = BoardResult(
                timestamp=datetime.now().isoformat(timespec="seconds"),
                board_num=board_num,
            )

            ok_flash = True
            if not args.no_flash:
                ok_flash = run_esptool_flash(port, args.bin, args.baud, res)

            active_port = port
            if ok_flash:
                _, active_port = run_serial_selftest(
                    port, ssid, password, args.skip_button, args.skip_sleep, res
                )
            else:
                res.overall_status = "FAIL_FLASH"

            # Check RSSI outlier against prior batch boards before saving CSV
            prior_rssis = [r.wifi_rssi for r in results if r.wifi_rssi is not None]
            if len(prior_rssis) >= 2 and res.wifi_rssi is not None:
                med = statistics.median(prior_rssis)
                if (med - res.wifi_rssi) >= 10.0:
                    res.notes.append(f"WEAK_ANTENNA_OUTLIER({res.wifi_rssi - med:+.0f}dB_vs_median)")

            results.append(res)
            append_csv(args.csv, res)

            if res.overall_status == "PASS":
                badge = f"{C.GREEN}{C.BOLD}PASS{C.RESET}"
            elif res.overall_status.startswith("WARN"):
                badge = f"{C.YELLOW}{C.BOLD}{res.overall_status}{C.RESET}"
            else:
                badge = f"{C.RED}{C.BOLD}{res.overall_status}{C.RESET}"

            print(f"\n  >>> Board #{board_num} ({res.mac or 'unknown'}): {badge}")
            if res.notes:
                print(f"      Notes: {', '.join(res.notes)}")

            print_batch_summary(results)

            if args.once:
                break

            wait_for_port_removed(active_port)

    except KeyboardInterrupt:
        print(f"\n\n{C.BOLD}Batch testing finished.{C.RESET}")
        print_batch_summary(results)
        if results:
            print(f"\nFull log saved to: {args.csv}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
