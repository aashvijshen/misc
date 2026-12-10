/*
 * ESP32-C3 SuperMini No-Wiring Batch Hardware Self-Test Firmware
 *
 * Tests:
 *   1. Chip identity, 4 MB flash check, free heap, internal die temperature
 *   2. NVS flash read/write/verify/erase
 *   3. Free GPIO pull-up / pull-down + walking-0 adjacent-pin short detection
 *      (GPIO 0, 1, 2, 3, 4, 5, 6, 7, 10, 20, 21; skips LED=8, BOOT=9, USB=18/19)
 *   4. Onboard blue LED (GPIO 8, active-LOW) + BOOT tactile button (GPIO 9)
 *   5. Wi-Fi scan + full-power (19.5 dBm) connect + UDP TX stress burst (catches
 *      weak 3.3V LDO brownouts & bad ceramic antennas), with automatic 8.5 dBm
 *      fallback diagnostic for the classic C3 SuperMini antenna/LDO quirk
 *   6. BLE passive scan (3 seconds)
 *   7. 1-second Deep Sleep + RTC timer wakeup verification
 *
 * Serial protocol (115200 baud over native USB-Serial/JTAG):
 *   Firmware emits @@READY:RESET=<reason> every 500 ms until host sends:
 *     PING\n                          -> @@ACK
 *     SSID:<wifi ssid>\n              (optional; omit or empty for scan-only)
 *     PASS:<wifi password>\n          (optional)
 *     OPTS:SKIP_BTN=<0|1>,SKIP_SLEEP=<0|1>\n
 *     GO\n
 */

#include <Arduino.h>
#if __has_include(<BLE.h>)
  #define USE_NEW_BLE_API 1
  #include <BLE.h>
#else
  #define USE_NEW_BLE_API 0
  #include <BLEDevice.h>
  #include <BLEScan.h>
  #include <BLEAdvertisedDevice.h>
#endif
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <esp_sleep.h>
#include <esp_system.h>

static constexpr int PIN_LED = 8;   // ESP32-C3 SuperMini blue LED (active-LOW)
static constexpr int PIN_BOOT = 9;  // BOOT button (active-LOW, internal pull-up)

// All broken-out user GPIOs on ESP32-C3 SuperMini except LED(8), BOOT(9), USB(18/19)
static constexpr int TEST_GPIOS[] = {0, 1, 2, 3, 4, 5, 6, 7, 10, 20, 21};
static constexpr size_t NUM_TEST_GPIOS = sizeof(TEST_GPIOS) / sizeof(TEST_GPIOS[0]);

static constexpr uint32_t RTC_MAGIC_VALUE = 0xC35E1F7EU;
RTC_DATA_ATTR uint32_t rtc_magic = 0;
RTC_DATA_ATTR uint8_t rtc_core_pass = 0;

struct TestConfig {
  String ssid;
  String pass;
  bool skip_btn = false;
  bool skip_sleep = false;
};

static void setLed(bool on) {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, on ? LOW : HIGH);
}

static const char* resetReasonStr(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON:   return "POWERON";
    case ESP_RST_EXT:       return "EXT";
    case ESP_RST_SW:        return "SW";
    case ESP_RST_PANIC:     return "PANIC";
    case ESP_RST_INT_WDT:   return "INT_WDT";
    case ESP_RST_TASK_WDT:  return "TASK_WDT";
    case ESP_RST_WDT:       return "WDT";
    case ESP_RST_DEEPSLEEP: return "DEEPSLEEP";
    case ESP_RST_BROWNOUT:  return "BROWNOUT";
    case ESP_RST_SDIO:      return "SDIO";
    default:                return "OTHER";
  }
}

static bool testNvs(String& detail) {
  Preferences prefs;
  if (!prefs.begin("c3selftest", false)) {
    detail = "nvs_open_failed";
    return false;
  }
  uint32_t nonce = esp_random() ^ 0xA55A1234U;
  size_t written = prefs.putUInt("nonce", nonce);
  uint32_t readback = prefs.getUInt("nonce", 0);
  prefs.remove("nonce");
  prefs.end();

  if (written != sizeof(uint32_t) || readback != nonce) {
    detail = "mismatch_w=" + String(written);
    return false;
  }
  detail = "ok";
  return true;
}

static bool testGpios(String& detail) {
  String issues;

  // Phase A: Internal pull-up / pull-down sanity check on each free pin
  // Note: Many ESP32-C3 SuperMini PCBs have an external 10 kOhm strapping
  // pull-up on GPIO2, which overpowers the ~45 kOhm internal pulldown.
  // Skip INPUT_PULLDOWN on GPIO2 (still checked for HIGH and in walking-0).
  for (size_t i = 0; i < NUM_TEST_GPIOS; ++i) {
    int pin = TEST_GPIOS[i];
    pinMode(pin, INPUT_PULLUP);
    delay(2);
    int hi = digitalRead(pin);

    int lo = LOW;
    if (pin != 2) {
      pinMode(pin, INPUT_PULLDOWN);
      delay(2);
      lo = digitalRead(pin);
    }

    pinMode(pin, INPUT);

    if (hi != HIGH) {
      if (issues.length()) issues += ";";
      issues += "STUCK_LOW_GPIO" + String(pin);
    }
    if (pin != 2 && lo != LOW) {
      if (issues.length()) issues += ";";
      issues += "STUCK_HIGH_GPIO" + String(pin);
    }
  }

  // Phase B: Walking-0 adjacent-pin / cross-pin short detection
  for (size_t i = 0; i < NUM_TEST_GPIOS; ++i) {
    pinMode(TEST_GPIOS[i], INPUT_PULLUP);
  }
  delay(3);

  for (size_t i = 0; i < NUM_TEST_GPIOS; ++i) {
    int drv = TEST_GPIOS[i];
    pinMode(drv, OUTPUT);
    digitalWrite(drv, LOW);
    delay(2);

    for (size_t j = 0; j < NUM_TEST_GPIOS; ++j) {
      if (i == j) continue;
      int obs = TEST_GPIOS[j];
      if (digitalRead(obs) == LOW && drv < obs) {
        if (issues.length()) issues += ";";
        issues += "SHORT_GPIO" + String(drv) + "_GPIO" + String(obs);
      }
    }

    pinMode(drv, INPUT_PULLUP);
    delay(2);
  }

  // Return all test pins to high-Z input
  for (size_t i = 0; i < NUM_TEST_GPIOS; ++i) {
    pinMode(TEST_GPIOS[i], INPUT);
  }

  if (issues.length() > 0) {
    detail = issues;
    return false;
  }
  detail = "11_pins_ok";
  return true;
}

static String testLedAndButton(bool skip_btn, bool& passed) {
  // Visual blink confirmation on blue LED (GPIO 8, active-LOW)
  for (int i = 0; i < 3; ++i) {
    setLed(true);
    delay(90);
    setLed(false);
    delay(90);
  }

  pinMode(PIN_BOOT, INPUT_PULLUP);
  delay(5);
  if (digitalRead(PIN_BOOT) == LOW) {
    passed = false;
    return "FAIL:boot_stuck_low";
  }

  if (skip_btn) {
    passed = true;
    return "SKIP:skipped_by_host";
  }

  Serial.println("@@PROMPT:PRESS_BOOT");
  Serial.flush();

  uint32_t start = millis();
  bool ledState = false;
  uint32_t lastBlink = 0;
  while (millis() - start < 10000UL) {
    if (millis() - lastBlink >= 150UL) {
      ledState = !ledState;
      setLed(ledState);
      lastBlink = millis();
    }
    if (digitalRead(PIN_BOOT) == LOW) {
      delay(25);
      if (digitalRead(PIN_BOOT) == LOW) {
        setLed(true);
        // Wait briefly for release so button isn't held into next step
        uint32_t relStart = millis();
        while (digitalRead(PIN_BOOT) == LOW && (millis() - relStart < 1500UL)) {
          delay(10);
        }
        setLed(false);
        passed = true;
        return "PASS:pressed";
      }
    }
    delay(10);
  }

  setLed(false);
  passed = false;
  return "FAIL:timeout_10s";
}

static bool connectAndStressWifi(const String& ssid, const String& pass,
                                 wifi_power_t power, uint32_t timeout_ms,
                                 int32_t& out_rssi, uint32_t& out_conn_ms,
                                 int& out_tx_ok, String& out_detail) {
  WiFi.disconnect(false, true);
  delay(100);
  WiFi.mode(WIFI_STA);
  delay(50);
  WiFi.setSleep(false);

  uint32_t t0 = millis();
  if (pass.length() > 0) {
    WiFi.begin(ssid.c_str(), pass.c_str());
  } else {
    WiFi.begin(ssid.c_str());
  }

  // Apply TX power AFTER WiFi.begin() guarantees STA has started (Arduino-ESP32
  // 4.x silently ignores setTxPower() if STA has not started yet).
  bool pwrOk = WiFi.setTxPower(power);
  delay(20);
  if (!pwrOk) {
    pwrOk = WiFi.setTxPower(power);
  }
  wifi_power_t appliedPwr = WiFi.getTxPower();

  while (WiFi.status() != WL_CONNECTED && (millis() - t0 < timeout_ms)) {
    delay(100);
  }
  out_conn_ms = millis() - t0;

  if (WiFi.status() != WL_CONNECTED) {
    out_rssi = -127;
    out_tx_ok = 0;
    out_detail = "connect_failed_status_" + String((int)WiFi.status()) +
                 "_txpwr_" + String((int)appliedPwr);
    return false;
  }

  // Re-assert TX power once associated before starting the UDP stress burst
  WiFi.setTxPower(power);
  out_rssi = WiFi.RSSI();
  IPAddress gw = WiFi.gatewayIP();
  IPAddress ip = WiFi.localIP();

  // Sustained TX burst (25 x 1 KB UDP packets to gateway discard port 9) to
  // draw realistic peak TX current and expose weak 3.3V LDO brownouts.
  WiFiUDP udp;
  udp.begin(0);
  static uint8_t payload[1024];
  memset(payload, 0x5A, sizeof(payload));

  int tx_ok = 0;
  for (int i = 0; i < 25; ++i) {
    if (WiFi.status() != WL_CONNECTED) break;
    if (udp.beginPacket(gw, 9)) {
      size_t n = udp.write(payload, sizeof(payload));
      if (n == sizeof(payload) && udp.endPacket() == 1) {
        ++tx_ok;
      }
    }
    delay(15);
  }
  udp.stop();

  out_tx_ok = tx_ok;
  int32_t post_rssi = WiFi.RSSI();
  if (post_rssi != 0) {
    out_rssi = post_rssi;
  }

  bool still_up = (WiFi.status() == WL_CONNECTED);
  out_detail = "ip=" + ip.toString() + ",gw=" + gw.toString() +
               ",txpwr=" + String((int)WiFi.getTxPower());
  return still_up && (tx_ok >= 20);
}

static bool testWifi(const TestConfig& cfg) {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect(false, true);
  delay(100);

  int apCount = WiFi.scanNetworks(false, false, false, 200);
  int32_t bestRssi = -127;
  int32_t targetScanRssi = -127;

  if (apCount > 0) {
    for (int i = 0; i < apCount; ++i) {
      int32_t r = WiFi.RSSI(i);
      if (r > bestRssi) bestRssi = r;
      if (cfg.ssid.length() > 0 && WiFi.SSID(i) == cfg.ssid) {
        if (r > targetScanRssi) targetScanRssi = r;
      }
    }
  }
  WiFi.scanDelete();

  bool scanOk = (apCount > 0);
  Serial.printf("@@CHECK:WIFI_SCAN=%s:%d:%ld:%ld\n",
                scanOk ? "PASS" : "FAIL",
                apCount,
                (long)bestRssi,
                (long)targetScanRssi);
  Serial.flush();

  if (cfg.ssid.length() == 0) {
    Serial.println("@@CHECK:WIFI_CONN=SKIP:SCAN_ONLY:0:0:0:no_ssid");
    Serial.flush();
    WiFi.mode(WIFI_OFF);
    return scanOk;
  }

  int32_t rssi = -127;
  uint32_t connMs = 0;
  int txOk = 0;
  String detail;

  // Attempt 1: Full default TX power (19.5 dBm)
  bool fullOk = connectAndStressWifi(cfg.ssid, cfg.pass, WIFI_POWER_19_5dBm,
                                     12000UL, rssi, connMs, txOk, detail);
  if (fullOk) {
    Serial.printf("@@CHECK:WIFI_CONN=PASS:FULL_19_5DBM:%ld:%lu:%d:%s\n",
                  (long)rssi, (unsigned long)connMs, txOk, detail.c_str());
    Serial.flush();
    WiFi.disconnect(true, true);
    WiFi.mode(WIFI_OFF);
    return true;
  }

  // Attempt 2: Diagnostic retry at 8.5 dBm (classic ESP32-C3 SuperMini defect check)
  int32_t lowRssi = -127;
  uint32_t lowConnMs = 0;
  int lowTxOk = 0;
  String lowDetail;
  bool lowOk = connectAndStressWifi(cfg.ssid, cfg.pass, WIFI_POWER_8_5dBm,
                                    12000UL, lowRssi, lowConnMs, lowTxOk, lowDetail);
  if (lowOk) {
    WiFi.disconnect(true, true);
    WiFi.mode(WIFI_OFF);
    Serial.printf("@@CHECK:WIFI_CONN=WARN:DEGRADED_8_5DBM:%ld:%lu:%d:fails_19_5dBm_ok_8_5dBm(%s)\n",
                  (long)lowRssi, (unsigned long)lowConnMs, lowTxOk, lowDetail.c_str());
    Serial.flush();
    return false;
  }

  // Attempt 3: Diagnostic retry at 5.0 dBm (severely detuned SuperMini check)
  int32_t vlowRssi = -127;
  uint32_t vlowConnMs = 0;
  int vlowTxOk = 0;
  String vlowDetail;
  bool vlowOk = connectAndStressWifi(cfg.ssid, cfg.pass, WIFI_POWER_5dBm,
                                     12000UL, vlowRssi, vlowConnMs, vlowTxOk, vlowDetail);
  WiFi.disconnect(true, true);
  WiFi.mode(WIFI_OFF);

  if (vlowOk) {
    Serial.printf("@@CHECK:WIFI_CONN=WARN:DEGRADED_5_0DBM:%ld:%lu:%d:fails_8_5dBm_ok_5_0dBm(%s)\n",
                  (long)vlowRssi, (unsigned long)vlowConnMs, vlowTxOk, vlowDetail.c_str());
    Serial.flush();
    return false;
  }

  Serial.printf("@@CHECK:WIFI_CONN=FAIL:FAILED:%ld:%lu:%d:%s\n",
                (long)rssi, (unsigned long)connMs, txOk, detail.c_str());
  Serial.flush();
  return false;
}

static bool testBle() {
  int count = 0;
  int bestRssi = -127;

#if USE_NEW_BLE_API
  BTStatus st = BLE.begin("C3Test");
  if (!st) {
    Serial.println("@@CHECK:BLE=FAIL:0:-127");
    Serial.flush();
    return false;
  }
  BLEScan scan = BLE.getScan();
  if (!scan) {
    BLE.end(false);
    Serial.println("@@CHECK:BLE=FAIL:0:-127");
    Serial.flush();
    return false;
  }
  scan.setActiveScan(false);
  scan.setInterval(100);
  scan.setWindow(99);
  scan.setFilterDuplicates(true);

  BLEScan::Results results = scan.startBlocking(3000);
  count = (int)results.size();
  for (const BLEAdvertisedDevice& dev : results) {
    int r = dev.getRSSI();
    if (r > bestRssi) bestRssi = r;
  }
  BLE.end(false);
#else
  BLEDevice::init("");
  BLEScan* pScan = BLEDevice::getScan();
  if (!pScan) {
    Serial.println("@@CHECK:BLE=FAIL:0:-127");
    Serial.flush();
    return false;
  }
  pScan->setActiveScan(false);
  pScan->setInterval(100);
  pScan->setWindow(99);

#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR >= 3)
  BLEScanResults* results = pScan->start(3, false);
  if (results) {
    count = results->getCount();
    for (int i = 0; i < count; ++i) {
      int r = results->getDevice(i).getRSSI();
      if (r > bestRssi) bestRssi = r;
    }
  }
#else
  BLEScanResults results = pScan->start(3, false);
  count = results.getCount();
  for (int i = 0; i < count; ++i) {
    int r = results.getDevice(i).getRSSI();
    if (r > bestRssi) bestRssi = r;
  }
#endif

  pScan->clearResults();
  BLEDevice::deinit(true);
#endif

  const char* status = (count > 0) ? "PASS" : "WARN";
  Serial.printf("@@CHECK:BLE=%s:%d:%d\n", status, count, bestRssi);
  Serial.flush();
  return true;
}

static void runSelfTest(const TestConfig& cfg) {
  bool allPass = true;

  // 1. Chip & Flash identity
  uint32_t flashBytes = ESP.getFlashChipSize();
  float tempC = temperatureRead();
  WiFi.mode(WIFI_STA);
  String mac = WiFi.macAddress();
  WiFi.mode(WIFI_OFF);

  Serial.printf("@@INFO:MAC=%s,MODEL=%s,REV=%d,CPU_MHZ=%lu,FLASH_BYTES=%lu,HEAP=%lu,TEMP_C=%.1f\n",
                mac.c_str(),
                ESP.getChipModel(),
                ESP.getChipRevision(),
                (unsigned long)ESP.getCpuFreqMHz(),
                (unsigned long)flashBytes,
                (unsigned long)ESP.getFreeHeap(),
                tempC);

  bool flashOk = (flashBytes >= 4UL * 1024UL * 1024UL) && (tempC > -20.0f && tempC < 105.0f);
  Serial.printf("@@CHECK:FLASH=%s:%luB_temp_%.1fC\n",
                flashOk ? "PASS" : "FAIL",
                (unsigned long)flashBytes,
                tempC);
  Serial.flush();
  if (!flashOk) allPass = false;

  // 2. NVS Flash R/W
  String nvsDetail;
  bool nvsOk = testNvs(nvsDetail);
  Serial.printf("@@CHECK:NVS=%s:%s\n", nvsOk ? "PASS" : "FAIL", nvsDetail.c_str());
  Serial.flush();
  if (!nvsOk) allPass = false;

  // 3. GPIO Pull-up/Pull-down & Walking-0 short check
  String gpioDetail;
  bool gpioOk = testGpios(gpioDetail);
  Serial.printf("@@CHECK:GPIO=%s:%s\n", gpioOk ? "PASS" : "FAIL", gpioDetail.c_str());
  Serial.flush();
  if (!gpioOk) allPass = false;

  // 4. Blue LED + BOOT button
  bool btnOk = false;
  String btnRes = testLedAndButton(cfg.skip_btn, btnOk);
  Serial.printf("@@CHECK:BUTTON=%s\n", btnRes.c_str());
  Serial.flush();
  if (!btnOk) allPass = false;

  // 5. Wi-Fi Scan + Full-Power TX Stress + 8.5 dBm fallback diagnostic
  bool wifiOk = testWifi(cfg);
  if (!wifiOk) allPass = false;

  // 6. BLE Passive Scan
  bool bleOk = testBle();
  if (!bleOk) allPass = false;

  Serial.printf("@@SUMMARY:CORE=%s\n", allPass ? "PASS" : "FAIL");
  Serial.flush();

  // 7. Deep Sleep + 1s RTC Timer Wakeup
  if (!cfg.skip_sleep) {
    rtc_magic = RTC_MAGIC_VALUE;
    rtc_core_pass = allPass ? 1 : 0;
    Serial.println("@@SLEEPING:1000");
    Serial.flush();
    delay(200);
    esp_sleep_enable_timer_wakeup(1000000ULL);
    esp_deep_sleep_start();
  } else {
    Serial.println("@@CHECK:SLEEP=SKIP:skipped_by_host");
    Serial.flush();
    setLed(allPass);
  }
}

static bool readLineNonBlocking(String& lineBuf, String& completedLine) {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      completedLine = lineBuf;
      lineBuf = "";
      return true;
    }
    if (lineBuf.length() < 256) {
      lineBuf += c;
    }
  }
  return false;
}

static void handleWakeupBanner() {
  const char* coreStr = rtc_core_pass ? "PASS" : "FAIL";
  setLed(rtc_core_pass != 0);

  uint32_t t0 = millis();
  uint32_t lastPrint = 0;
  uint32_t lastBlink = 0;
  bool ledOn = (rtc_core_pass != 0);
  String lineBuf, line;

  while (millis() - t0 < 12000UL) {
    if (millis() - lastPrint >= 300UL) {
      Serial.printf("@@WAKE:TIMER:%s\n", coreStr);
      Serial.flush();
      lastPrint = millis();
    }
    if (!rtc_core_pass && (millis() - lastBlink >= 250UL)) {
      ledOn = !ledOn;
      setLed(ledOn);
      lastBlink = millis();
    }
    if (readLineNonBlocking(lineBuf, line)) {
      if (line == "ACK_WAKE") {
        break;
      }
      if (line == "PING") {
        Serial.println("@@ACK");
        Serial.flush();
        break;
      }
    }
    delay(15);
  }

  // Clear magic so subsequent RST boots enter normal ready loop
  rtc_magic = 0;
}

void setup() {
  Serial.begin(115200);
  setLed(false);

  // Brief wait for USB-Serial/JTAG enumeration
  uint32_t t0 = millis();
  while (!Serial && (millis() - t0 < 2500UL)) {
    delay(20);
  }
  delay(150);

  if (esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER &&
      rtc_magic == RTC_MAGIC_VALUE) {
    handleWakeupBanner();
    // Hold final LED indicator (solid ON = PASS, blink handled in loop if FAIL)
    return;
  }
}

void loop() {
  static TestConfig cfg;
  static String lineBuf;
  static uint32_t lastReady = 0;
  static bool heartbeat = false;
  static bool hostConnected = false;

  if (!hostConnected && (millis() - lastReady >= 500UL)) {
    heartbeat = !heartbeat;
    setLed(heartbeat);
    Serial.printf("@@READY:RESET=%s\n", resetReasonStr(esp_reset_reason()));
    Serial.flush();
    lastReady = millis();
  }

  String line;
  if (readLineNonBlocking(lineBuf, line)) {
    line.trim();
    if (line == "PING") {
      hostConnected = true;
      cfg = TestConfig();
      Serial.println("@@ACK");
      Serial.flush();
    } else if (line.startsWith("SSID:")) {
      hostConnected = true;
      cfg.ssid = line.substring(5);
    } else if (line.startsWith("PASS:")) {
      hostConnected = true;
      cfg.pass = line.substring(5);
    } else if (line.startsWith("OPTS:")) {
      hostConnected = true;
      String opts = line.substring(5);
      cfg.skip_btn = (opts.indexOf("SKIP_BTN=1") >= 0);
      cfg.skip_sleep = (opts.indexOf("SKIP_SLEEP=1") >= 0);
    } else if (line == "GO") {
      hostConnected = true;
      runSelfTest(cfg);
      // If sleep was skipped, idle cleanly until next PING or reset
      hostConnected = true;
    } else if (line == "ACK_WAKE") {
      hostConnected = true;
    }
  }
  delay(5);
}
