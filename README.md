# HR-V Dash — Custom CAN-Bus Cockpit for Honda Connect (2016 Honda HR-V)

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Platform: Android 4.0.4+](https://img.shields.io/badge/Android-4.0.4%2B%20(API%2015)-3DDC84?logo=android&logoColor=white)](#android-app-installation)
[![Hardware: Internal CAN & ESP32](https://img.shields.io/badge/CAN--Bus-Internal%20Radio%20%7C%20ESP32-orange)](#two-operating-modes)
[![Languages: 27 + AUTO](https://img.shields.io/badge/Languages-27%20%2B%20AUTO-blueviolet)](#languages--units)

**HR-V Dash** is a custom, hardware-accelerated 800×480 digital cockpit and telemetry suite built specifically for the **2016 Honda HR-V (1.5L i-VTEC)** running the factory **Honda Connect (Android 4.0.4 / Tegra 3)** head unit.

It works **out of the box with zero extra hardware** using the head unit's internal `PowerMcuComService` / `AutomotiveManager` CAN interface, **or** with an optional **ESP32 Dual CAN-Bus Wi-Fi Gateway** (F-CAN + B-CAN + 7-module OBD-II/UDS diagnostics) for full telemetry, all 6 doors/hood/trunk, 14 live engine sensors, and fault code scanning.

![HR-V Dash Black Solid Theme](docs/screenshots/theme_black_solid.png)

---

## Table of Contents

- [Features](#features)
- [Two Operating Modes](#two-operating-modes)
- [Screenshots](#screenshots)
- [Android App Installation & Usage](#android-app-installation--usage)
- [Languages & Units](#languages--units)
- [1:1 Desktop Simulator (`hrv_dash_demo.py`)](#11-desktop-simulator-hrv_dash_demopy)
- [ESP32 Dual CAN-Bus Gateway & Wiring Diagram](#esp32-dual-can-bus-gateway--wiring-diagram)
- [Building the APK from Source](#building-the-apk-from-source)
- [CAN-Bus Signal Reference](#can-bus-signal-reference)
- [Project Structure](#project-structure)
- [License & Disclaimer](#license--disclaimer)

---

## Features

- **4 Full Cockpit Themes** (applied consistently across Car Status, Sensors, Fuel, Live Graph, OBD, and Settings):
  - **Black Solid** — Koenigsegg / Pagani CNC billet aluminum & forged carbon cockpit with 64 pre-baked 3D HR-V door/hood/trunk states
  - **LCARS** — Star Trek inspired tactical telemetry display with animated reticle callouts
  - **Christmas (Rudolf)** — Festive animated snow, string lights, Santa hat, and glowing Rudolf nose
  - **X-Ray Neon** — Mercedes MBUX obsidian-glass & ice-blue ambient lighting
- **Zero-Waste Dual CAN Architecture** — Switch between **Internal Radio CAN** and **ESP32 (Wi-Fi UDP)** inside the Settings menu. The inactive driver is completely shut down (`0%` CPU / Wi-Fi / IPC overhead) and every screen automatically adapts to show only the sensors available in the active mode.
- **Live 3D Vehicle Visualization** — Real-time doors/hood/trunk, headlights (parking / low beam / high beam), front & rear fog lights, turn signals, brake lights, EPB state, reverse gear, animated windshield wipers, and heated seats.
- **Fuel Efficiency Console** — Instant & Trip A average consumption, live 60-second telemetry curve, B-CAN driving range, current/previous drive averages, MAF flow rate (`L/h`), and MAF fuel correction (`-30%` to `+30%`, e.g. for E10 fuel).
- **Live 1-min / 5-min Sensor Graphs** — Tap any sensor tile or dial to open a full-screen live graph with `MIN / AVG / MAX` stats.
- **7-Module Honda UDS / OBD-II Diagnostics (ESP32 mode)** — Scan, read, and clear DTCs across ECM/PCM (`0x10`), ABS/VSA (`0x29`), EPS (`0x30`), SRS (`0x53`), Gauge (`0x60`), EPB/Assist (`0xB1`), and Radar/CTBA (`0xB4`).
- **27 Honda Connect Languages + `AUTO`** — Matches every language shipped in the OEM Honda Connect system (`InfoApp.apk`).
- **Automatic & Manual Units** — Automatically follows the car's B-CAN cluster unit bits (`km`/`miles` and `km/L`/`L/100km`/`MPG UK`/`MPG US`), or lets you override manually in Settings.
- **1:1 PyQt6 Desktop Simulator** — Test every theme, sensor, door, light, language, unit, and live ESP32 UDP stream right on your PC.

---

## Two Operating Modes

You can switch between the two hardware sources at any time by pressing the head unit's physical **`MENU`** button:

| Capability | Internal Radio CAN (No Extra Hardware) | ESP32 Wi-Fi Gateway (Dual CAN) |
|---|---|---|
| **Extra Hardware Needed** | **None** — runs directly on Honda Connect | ESP32 + SN65HVD230 + MCP2515 |
| **Connection** | Built-in `PowerMcuComService` + `AutomotiveManager` | Wi-Fi AP `HRV_DASH` (UDP port `4210`) |
| **Car Status Visuals** | Driver door (FL), headlights, fog lights, blinkers, wipers, brake, EPB, reverse, climate/rear defroster | **All doors & hood** (FL/FR/RL/RR/Hood), headlights, fog lights, blinkers, wipers, brake, EPB, reverse, **heated seats**, **Total Odometer** |
| **Sensors Tab** | Compact **6-sensor** hardware layout: `RPM`, `Speed`, `Coolant`, `Intake Temp`, `Brake Pressure`, `Steering Angle` | Full **14-sensor** OBD-II telemetry: `RPM`, `Coolant`, `Battery`, `Speed`, `Load`, `Throttle`, `MAF`, `MAP`, `Fuel Rail`, `Intake`, `Catalyst`, `EGR`, `STFT`, `LTFT` |
| **Fuel Tab** | `Trip A`, `Range`, `Current Drive Avg`, `Previous Drive Avg` (native B-CAN) | All B-CAN data **+ Total ODO, MAF Instant/Avg, Fuel Flow (L/h), Liters Used, MAF Correction %, Reset Trip** |
| **OBD-II / UDS Fault Scan** | Hidden (not exposed by radio MCU) | **Full 7-module Honda UDS DTC scan & clear** |

---

## Screenshots

### Cockpit Themes (Car Status)

| Black Solid (Koenigsegg / Pagani) | LCARS (Star Trek) |
|---|---|
| ![Black Solid](docs/screenshots/theme_black_solid.png) | ![LCARS](docs/screenshots/theme_lcars.png) |

| Christmas (Rudolf HR-V) | X-Ray Neon (MBUX) |
|---|---|
| ![Christmas](docs/screenshots/theme_xmas.png) | ![X-Ray Neon](docs/screenshots/theme_xray.png) |

### Telemetry, Fuel & Settings

| Sensors — ESP32 Mode (14 OBD-II Sensors + UDS) | Sensors — Internal CAN Mode (6 Radio Sensors) |
|---|---|
| ![Sensors ESP32](docs/screenshots/sensors_esp32.png) | ![Sensors Internal CAN](docs/screenshots/sensors_internal_can.png) |

| Fuel Efficiency Console | Settings Menu (Physical `MENU` Button) |
|---|---|
| ![Fuel Console](docs/screenshots/fuel_black_solid.png) | ![Settings Menu](docs/screenshots/settings_menu.png) |

---

## Android App Installation & Usage

### Installing on Honda Connect (Android 4.0.4)
1. Download the pre-built, V1-signed **`HondaAppCenter_A1.apk`** from the [**Releases**](../../releases) page.
   *(The filename `HondaAppCenter_A1.apk` is used so it passes the standard Honda Connect sideloading whitelist.)*
2. Copy `HondaAppCenter_A1.apk` to a FAT32 USB flash drive and plug it into the car's USB port.
3. Install it via the Honda Connect installer (**Install** from USB).
4. Configure **Honda Permissions** (see below) so Honda Connect allows the app to stay open while driving and resume after shifting out of reverse.
5. Launch **HR-V Info** from the app drawer.

### Honda Permissions Setup (Required on Honda Connect)
Stock Honda Connect blocks or kills third-party apps as soon as the car moves (`VSP` / driving lock) or after exiting the reverse camera. You need **Honda Permissions** (the standard community permissions manager for Honda Connect by S_Mike — available via XDA / `cmdroid.com`; *not bundled here due to third-party licensing*) installed on the head unit:

1. Open **Honda Permissions** → **Process Controls** → **Add new** (or edit `dk.hrv.udpinfo`).
2. Enter the following settings so **HR-V Info** runs smoothly while driving, does not interrupt radio/media audio, and returns automatically after reverse camera:

| Field | Recommended Value | Why |
|---|---|---|
| **Process Name** | `dk.hrv.udpinfo` | Package name of HR-V Info |
| **Package Name** | `dk.hrv.udpinfo` | Same as above |
| **AuthType** | `THIRD_PARTY` | Authorizes the sideloaded app |
| **AppType** | `OTHER` *(or `NAVI`)* | Allows running while driving (VSP bypass) |
| **VideoOut** | `OFF` | Standard head-unit screen only |
| **SoundOut** | `OFF` | Keeps FM/DAB/Bluetooth music playing uninterrupted |
| **SoundInterrupt** | `OFF` | Never pauses your music |
| **SoundInterruptMute** | `OFF` | Never mutes your music |
| **LastMode** | `ON` | Resumes HR-V Info after reverse camera & ignition cycles |
| **OomSetPerm** | `ON` | Prevents Android from killing the app under memory pressure |
| **ProcessKillTarget** | `OFF` | Prevents Honda Connect from force-closing the app |

3. **Save and reboot** the head unit (hold the power button until it restarts) so the new whitelist takes effect.
   *(Troubleshooting: If the app still gets blocked or causes issues after rebooting, go back into **Honda Permissions**, edit the `dk.hrv.udpinfo` entry again, and **save without rebooting**.)*

### Controls & Navigation
- **Top Bar:** Switch between `CAR STATUS`, `SENSORS`, and `FUEL`.
- **Double-tap the car** on `CAR STATUS`: Quick-cycle between all 4 themes.
- **Physical `MENU` button** on the head unit: Opens/closes the **Settings** screen (CAN source, theme, language, units, MAF correction, auto-start on boot, reset trip).
- **Tap any sensor card or dial** on `SENSORS`: Opens the live 1-minute / 5-minute graph (`BACK` returns).
- **Tap the OBD Diagnostics bar** (ESP32 mode): Opens the 7-module Honda UDS scanner.

---

## Languages & Units

### 27 Supported Languages + `AUTO`
The app includes **all 27 languages** from the factory Honda Connect firmware plus **`AUTO`** (follows the head unit's system locale automatically):

`Dansk`, `English`, `Deutsch`, `Svenska`, `Norsk`, `Nederlands`, `Français`, `Español`, `Italiano`, `Português`, `Polski`, `Suomi`, `Čeština`, `Slovenčina`, `Magyar`, `Română`, `Hrvatski`, `Slovenščina`, `Srpski`, `Български`, `Ελληνικά`, `Türkçe`, `Русский`, `Lietuvių`, `Latviešu`, `العربية`, `עברית`.

In Settings you can press **`AUTO`**, step with **`‹` / `›`**, or tap the center language button to pick from the full list.

### Automatic & Manual Units
- **Distance & Speed (`DIST`):** `AUTO` | `KM` (`km/h` or `km/t`, `km`) | `MILES` (`mph`, `mi`)
- **Fuel Consumption (`FUEL`):** `AUTO` | `km/L` | `L/100` (`L/100km`) | `MPG UK` / `MPG US`
- In **`AUTO`** mode, the app automatically decodes the instrument cluster's native unit bits on B-CAN (`0x12F96250` bit 7 for `km/mi`, and `0x12F96150` / `0x12F96B50` bits 6–7 for `km/L`, `MPG US`, `MPG UK`, `L/100km`) and converts all gauges, scales, 60-second curves, and Eco color zones live.

---

## 1:1 Desktop Simulator (`hrv_dash_demo.py`)

The project includes a pixel-accurate **800×480 PyQt6 simulator** ([`hrv_dash_demo.py`](hrv_dash_demo.py)) paired with a **Test Control Panel** window so you can preview themes, test all 64 door combinations, simulate CAN bus states, try all 27 languages and units, or even receive live UDP packets from a real ESP32 on your computer.

### Requirements & Running
```bash
pip install PyQt6
python3 hrv_dash_demo.py
```

### Simulator Controls
- **`M` key** (or *"Tryk MENU-knap"* button): Toggle the Settings page
- **`Esc` key** (or *"Tryk TILBAGE-knap"* button): Go back from Settings / Graph / OBD
- **Presets:** Parked, Idle, Country Road 80, Highway 130, Night & Rain, All Doors Open, Overheat Warning, Reverse Gear
- **Auto-Drive:** Smoothly animates RPM, speed, MAF, throttle, fuel curve, and steering angle
- **B-CAN Units (`AUTO` test):** Switch simulated car cluster units between `EU km + km/L`, `EU km + L/100km`, `UK miles + MPG UK`, and `US miles + MPG US` to watch `AUTO` units react live
- **UDP 4210 Checkbox:** Listen for real ESP32 UDP broadcast packets on port `4210`

---

## ESP32 Dual CAN-Bus Gateway & Wiring Diagram

If you want **all 14 OBD-II sensors, all doors/hood, total odometer, heated seats, MAF fuel calculations, and 7-module Honda UDS fault scanning**, build the optional ESP32 gateway using [`esp32_can/esp32_can.ino`](esp32_can/esp32_can.ino).

### Bill of Materials (BOM)
1. **ESP32 DevKit v1** (dual-core 30-pin or 38-pin module)
2. **SN65HVD230** (3.3V CAN transceiver) — for **F-CAN (500 kbps)** via ESP32 internal TWAI controller
3. **MCP2515 + TJA1050 CAN Module (8 MHz crystal)** — for **B-CAN (125 kbps, Listen-Only)** via VSPI
4. **12V → 5V DC-DC Buck Converter** (automotive rated, e.g. LM2596 / MP1584 / USB car step-down) + inline 1A fuse
5. **Wiring taps behind the Honda Connect head unit** — both **F-CAN (500 kbps)** and **B-CAN (125 kbps)**, plus switched **+12V ACC & GND**, are available directly in the harness behind the radio (clean hidden install; optionally F-CAN can also be tapped at OBD-II Pin 6/14)

### System & Wiring Diagram (Mermaid)

```mermaid
flowchart LR
    subgraph CAR["2016 Honda HR-V (Behind Head Unit Harness)"]
        PWR12["Head Unit Harness\n+12V (ACC/IGN) & GND"]
        FCAN["F-CAN Bus (500 kbps)\nBehind Head Unit\n(or OBD-II Pin 6/14)\nF-CAN H & F-CAN L"]
        BCAN["B-CAN Bus (125 kbps)\nBehind Head Unit\nB-CAN H & B-CAN L"]
    end

    subgraph PWR["Power Stage"]
        BUCK["12V -> 5V Buck Converter\n(1A Inline Fuse)"]
    end

    subgraph CAN1["F-CAN Transceiver (500 kbps)"]
        SN["SN65HVD230 (3.3V)\nTXD / RXD / 3V3 / GND"]
    end

    subgraph CAN2["B-CAN Module (125 kbps, Listen-Only)"]
        MCP["MCP2515 (8 MHz Crystal)\nSCK / MISO / MOSI / CS"]
    end

    subgraph MCU["ESP32 DevKit"]
        ESP["ESP32 Dual-Core\nTWAI (F-CAN) + VSPI (B-CAN)\nWi-Fi AP: HRV_DASH\nUDP Broadcast :4210"]
    end

    HU["Honda Connect Head Unit\nHR-V Dash APK\n(Android 4.0.4)"]

    PWR12 -- "+12V / GND" --> BUCK
    BUCK -- "5V -> VIN / GND" --> ESP
    BUCK -- "5V / GND (TJA1050)" --> MCP

    FCAN -- "F-CAN H / L" --> SN
    SN -- "CTX=GPIO5, CRX=GPIO4\n3.3V & GND" --> ESP

    BCAN -- "B-CAN H / L" --> MCP
    MCP -- "SCK=18, MISO=19\nMOSI=23, CS=17" --> ESP

    ESP -. "Wi-Fi AP (192.168.4.255:4210)" .-> HU
```

### Detailed Pinout & ASCII Wiring Diagram

```text
  +--------------------------+              +------------------------+                 +----------------------+
  |  Behind Honda Connect    |              |  SN65HVD230 (3.3V)     |                 |  ESP32 DevKit        |
  |  Head Unit Harness       |              |                        |                 |                      |
  |   F-CAN H (500 kbps) ----+--------------+-- CANH            3V3 -+-----------------+-- 3V3                |
  |   F-CAN L (500 kbps) ----+--------------+-- CANL            GND -+-----------------+-- GND                |
  |                          |              |                   CTX -+-----------------+-- GPIO 5  (CAN TX)   |
  |   +12V (ACC/IGN) --------+-> [1A Fuse]  |                   CRX -+-----------------+-- GPIO 4  (CAN RX)   |
  |   GND -------------------+-> [12V->5V]  +------------------------+                 |                      |
  |                          |     Buck                                                |                      |
  |                          |      |                                                  |                      |
  |                5V & GND -+------+--------------------------------------------------+-- VIN (5V) / GND     |
  |                          |      |                                                  |                      |
  |                          |      |       +------------------------+                 |                      |
  |                          |      +------>|  MCP2515 (8 MHz)       |                 |                      |
  |                          | 5V (or 3.3V*)|  *Listen-Only Mode*    |                 |                      |
  |   B-CAN H (125 kbps) ----+--------------+-- H               SCK -+-----------------+-- GPIO 18 (VSPI SCK) |
  |   B-CAN L (125 kbps) ----+--------------+-- L                SO -+-----------------+-- GPIO 19 (VSPI MISO)|
  |                          |              |                    SI -+-----------------+-- GPIO 23 (VSPI MOSI)|
  +--------------------------+              |                    CS -+-----------------+-- GPIO 17 (BCAN CS)  |
   (F-CAN can also be tapped                |                   GND -+-----------------+-- GND                |
    at OBD-II Pin 6 & 14)                   +------------------------+                 +----------------------+
```

| ESP32 Pin | Connected Module | Module Pin | Notes |
|---|---|---|---|
| `GPIO 5` | SN65HVD230 | `CTX` / `TXD` | F-CAN TX (500 kbps TWAI Normal) |
| `GPIO 4` | SN65HVD230 | `CRX` / `RXD` | F-CAN RX (500 kbps TWAI Normal) |
| `3V3` | SN65HVD230 | `3V3` / `VCC` | SN65HVD230 is strictly 3.3V |
| `GPIO 18` | MCP2515 | `SCK` | VSPI Clock |
| `GPIO 19` | MCP2515 | `SO` / `MISO` | VSPI MISO *(use 1kΩ / 2kΩ divider if MCP2515 VCC is 5V)* |
| `GPIO 23` | MCP2515 | `SI` / `MOSI` | VSPI MOSI |
| `GPIO 17` | MCP2515 | `CS` | B-CAN Chip Select (`BCAN_CS_PIN`) |
| `VIN` (`5V`) | 12V→5V Buck | `+5V` | Power ESP32 from fused switched/ACC 12V behind head unit |
| `GND` | Common Ground | `GND` | Tie head-unit GND, Buck GND, SN65HVD230 GND, MCP2515 GND, and ESP32 GND together |

> **Important Hardware Notes:**
> 1. **Bus Termination (120 Ω):** Do **NOT** install a 120 Ω termination jumper on the MCP2515 or SN65HVD230 when tapping into the car's existing CAN buses — the vehicle's ECUs already terminate both ends of F-CAN and B-CAN.
> 2. **MCP2515 Logic Levels:** Standard cheap MCP2515 boards with a TJA1050 transceiver need 5V for the TJA1050, which makes `SO/MISO` 5V. Either use a simple resistor voltage divider (e.g. `1kΩ` + `2kΩ`) on `SO → GPIO 19`, or do the common 3.3V/5V split-rail mod on the MCP2515 board (or replace TJA1050 with a 3.3V transceiver like SN65HVD230 / TJA1051T/3).
> 3. **Crystal Frequency:** The firmware defaults to `MCP_8MHZ` (`BCAN_CLOCK`). If your MCP2515 module has a **16 MHz** crystal, change `MCP_8MHZ` to `MCP_16MHZ` in [`esp32_can/esp32_can.ino`](esp32_can/esp32_can.ino).
> 4. **B-CAN Safety:** The MCP2515 is initialized in **Listen-Only mode** so it never transmits on the car's body CAN bus.

### Flashing the ESP32 Firmware
1. Install the **ESP32 board package** in Arduino IDE (or `arduino-cli`) and install the **`mcp_can`** library (coryjfowler/MCP_CAN_lib).
2. Open [`esp32_can/esp32_can.ino`](esp32_can/esp32_can.ino), select **ESP32 Dev Module**, and upload.
3. Connect Honda Connect Wi-Fi to:
   - **SSID:** `HRV_DASH`
   - **Password:** `12345678`
   - **UDP Broadcast:** `192.168.4.255:4210`

---

## Building the APK from Source

The Android app is intentionally dependency-free (zero Gradle/AndroidX bloat) and builds directly with standard Android SDK build-tools (`aapt2`, `javac`, `d8`, `zipalign`, `apksigner`) targeting **Android 4.0.4 (API 15)**:

### Requirements
- JDK 8+ (Java 17/21 works with `-source 8 -target 8`)
- Android SDK (`ANDROID_HOME` defaulting to `~/android-sdk`) with:
  - `platforms/android-15/android.jar`
  - `build-tools/35.0.0` (adjust `BUILD_TOOLS` in [`build.sh`](build.sh) if using another version)

### Build Command
```bash
./build.sh
```
Output: `build/HondaAppCenter_A1.apk` (zipaligned and V1-signed for Android 4.0.4).

---

## CAN-Bus Signal Reference

See [`CAN_OVERSIGT.md`](CAN_OVERSIGT.md) for the complete reverse-engineered 2016 Honda HR-V F-CAN (11-bit + 29-bit OBD-II/UDS) and B-CAN (29-bit extended) ID, byte, and bit mapping used by both the Android app and the ESP32 firmware.

---

## Project Structure

```text
HRV_Dash/
├── app/src/main/
│   ├── AndroidManifest.xml
│   ├── java/dk/hrv/udpinfo/
│   │   ├── MainActivity.java        # Navigation, Settings, UDP/Internal CAN & UDS coordinator
│   │   ├── InternalCanBridge.java   # Direct Honda Connect PowerMcu / AutomotiveManager bridge
│   │   ├── AppLocale.java           # 27 languages + AUTO + live unit conversion engine
│   │   ├── CarStatusView.java       # 3D car renderer (64 door states, 4 themes, animations)
│   │   ├── SClassSensorsView.java   # Sensor gauges (14-sensor ESP32 & 6-sensor Internal CAN)
│   │   ├── SClassFuelView.java      # Fuel chronometer, 60s curve & trip metrics
│   │   ├── SensorGraphView.java     # Live 1m/5m sensor history graph
│   │   ├── PaganiTheme.java         # Black Solid CNC aluminum & carbon theme primitives
│   │   ├── LcarsTheme.java          # LCARS tactical theme primitives
│   │   ├── XmasTheme.java           # Christmas (Rudolf) animated theme primitives
│   │   └── BootReceiver.java        # Optional auto-start on ignition/boot
│   └── res/                         # Layouts & pre-baked 3D HR-V door bitmaps
├── esp32_can/
│   └── esp32_can.ino                # ESP32 Dual CAN-Bus (F-CAN + B-CAN + UDS) Wi-Fi Gateway
├── docs/screenshots/                # UI screenshots used in this README
├── hrv_dash_demo.py                 # 1:1 PyQt6 desktop simulator & test control panel
├── CAN_OVERSIGT.md                  # Reverse-engineered Honda HR-V CAN-bus reference
├── build.sh                         # One-command Android 4.0.4 V1-signed APK builder
└── LICENSE                          # GNU General Public License v3.0
```

---

## License & Disclaimer

This project is licensed under the **GNU General Public License v3.0** — see the [`LICENSE`](LICENSE) file for full details.

Copyright (C) 2026 **allankar**

> **Disclaimer:**
> - This is an independent, non-commercial hobby project and is **not affiliated with, endorsed by, or associated with Honda Motor Co., Ltd.** All trademarks (including Honda, HR-V, Honda Connect, and Star Trek/LCARS design inspirations) belong to their respective owners.
> - **Use at your own risk.** Modifying vehicle electronics, connecting hardware to a vehicle's CAN bus, or sideloading software onto an OEM head unit can carry risks. Always fuse power lines properly, never operate settings while driving, and keep your eyes on the road.
