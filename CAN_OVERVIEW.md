# Honda HR-V (2016) — F-CAN & B-CAN Signal Overview

Complete overview of all discovered F-CAN and B-CAN signals on the 2016 Honda HR-V, including which signals are used in the `HRV_Dash` Android app and `esp32_can/esp32_can.ino`.

---

## 1. F-CAN — Passive 11-bit Signals (500 kbps)

| Signal | CAN ID & Byte/Bit | Values | In App? | Where / How It Is Used |
|---|---|---|---|---|
| **Left Turn Signal** | `0x294` B0 bit 5 (`0x20`) | `1` = active | **Used** | Blinks left headlight, left side mirror & left taillight |
| **Right Turn Signal** | `0x294` B0 bit 6 (`0x40`) | `1` = active | **Used** | Blinks right headlight corner & right side mirror |
| **Windshield Wipers** | `0x294` B0 bits 3–4 (`0x18`) | `0`=Off, `1`=Auto, `2`=Low, `3`=High | **Used** | Animated windshield wipers + `AUTO` icon on the right side |
| **Lighting Mode** | `0x1A6` B0 bits 0–1 (`0x03`) | `0`=Off, `1`=Parking, `2`=Low Beam, `3`=High Beam | **Used** | Position/LED lights, low/high beam light cones, taillights & high-beam icon |
| **Electronic Parking Brake (EPB)** | `0x1A6` B0 bit 2 (`0x04`) | `1` = engaged | **Used** | `(P)` icon on the right side + red caliper glow on rear wheels |
| **EPB State Machine** | `0x1C2` B3 bits 4–5 (`0x30`) | `0`=Released, `1`=Engaging, `2`=Releasing, `3`=Engaged | **Used** | Blinking yellow `(P)` while moving, solid red when engaged |
| **Reverse Gear (R)** | `0x1A6` B2 bit 2 (`0x04`) | `1` = in reverse | **Used** | `‹ R` icon on the right side |
| **Brake Pedal (Digital)** | `0x17C` B4 bit 0 (`0x01`) | `1` = pressed | **Used** | Taillight brake lights, caliper glow + red underbody glow |
| **Driver Door (FL)** | `0x1A6` B7 bit 7 (`0x80`) | `1` = open *(bit 7 only; bits 0–5 are counter/checksum)* | **Used (fallback)** | Used if B-CAN is not seen (otherwise B-CAN `0x12F83010`) |
| **Clutch Position** | `0x112` B0 (`0x00`–`0xFC`) | `0`–`100 %` | *Not displayed* | Sent by ESP32 (`CLU`), not currently shown in the UI |
| **Brake Pressure (Analog)** | `0x1A4` B0–B1 (16-bit BE) | Rest ~`101` (`0x0065`), increases with pressure | *Not displayed* | Sent by ESP32 (`BRKP`), not shown in ESP32 UI *(displayed in Internal Radio CAN mode)* |
| **Instrument Dimmer** | `0x294` B1 | `0x16`=Off, `0x15`=Lights on | *Not used* | Replaced by the more accurate `0x1A6` B0 |

---

## 2. F-CAN — Active 29-bit OBD-II & UDS Diagnostics (500 kbps)

### Live OBD-II Mode `01` Sensors (Request `0x18DB33F1` → Response `0x18DAF1xx`)

| PID | Sensor | Unit | In App? | Where It Is Used |
|---|---|---|---|---|
| `0x0C` | Engine Speed (RPM) | `RPM` | **Used** | `CAR STATUS`, `SENSORS` (analog tachometer), `LIVE GRAPH` |
| `0x05` | Coolant Temperature | `°C` | **Used** | `CAR STATUS`, `SENSORS` (sub-gauge), `LIVE GRAPH` |
| `0x42` | Battery Voltage (ECM) | `V` | **Used** | `SENSORS` (sub-gauge), `LIVE GRAPH` |
| `0x04` | Engine Load | `%` | **Used** | `SENSORS` (dynamics pod), `LIVE GRAPH` |
| `0x0D` | Vehicle Speed | `km/h` *(or `mph`)* | **Used** | `CAR STATUS`, `SENSORS` (dynamics pod), `FUEL` (economy & trip), `LIVE GRAPH` |
| `0x0F` | Intake Air Temperature | `°C` | **Used** | `SENSORS`, `LIVE GRAPH` |
| `0x10` | Mass Air Flow (MAF) | `g/s` | **Used** | `SENSORS`, `FUEL` (calculates instant/avg fuel economy and L/h), `LIVE GRAPH` |
| `0x11` | Throttle Position | `%` | **Used** | `SENSORS` (dynamics pod), `LIVE GRAPH` |
| `0x0B` + `0x33` | Intake Manifold Pressure (MAP − Baro) | `bar` | **Used** | `SENSORS`, `LIVE GRAPH` |
| `0x23` | Fuel Rail Pressure | `bar` | **Used** | `SENSORS`, `LIVE GRAPH` |
| `0x3C` | Catalyst Temperature | `°C` | **Used** | `SENSORS`, `LIVE GRAPH` |
| `0x2C` | EGR Valve | `%` | **Used** | `SENSORS`, `LIVE GRAPH` |
| `0x06` | Short-Term Fuel Trim (STFT) | `%` | **Used** | `SENSORS` (balance bar), `LIVE GRAPH` |
| `0x07` | Long-Term Fuel Trim (LTFT) | `%` | **Used** | `SENSORS` (balance bar), `LIVE GRAPH` |

### Honda UDS Diagnostic Modules (`0x18DAxxF1` ↔ `0x18DAF1xx`, read `0x19 02 09` / clear `0x14 FF FF FF`)

| Address | Module | In App? |
|---|---|---|
| `0x10` | Engine Control (ECM/PCM) | **Used** (`OBD · DIAGNOSTICS`) |
| `0x29` | ABS / VSA / Brakes | **Used** (`OBD · DIAGNOSTICS`) |
| `0x30` | Electric Power Steering (EPS) | **Used** (`OBD · DIAGNOSTICS`) |
| `0x53` | Airbag (SRS) | **Used** (`OBD · DIAGNOSTICS`) |
| `0x60` | Instrument Cluster (Gauge) | **Used** (`OBD · DIAGNOSTICS`) |
| `0xB1` | Module 0xB1 (EPB / Assist) | **Used** (`OBD · DIAGNOSTICS`) |
| `0xB4` | Module 0xB4 (Radar / CTBA) | **Used** (`OBD · DIAGNOSTICS`) |

---

## 3. B-CAN — Passive 29-bit Extended Signals (125 kbps, Listen-Only)

| Signal | CAN ID & Byte/Bit | Values | In App? | Where / How It Is Used |
|---|---|---|---|---|
| **Driver Door (FL)** | `0x12F83010` B0 bit 7 (`0x80`) | `1` = open | **Used** | Opens driver door on 3D car + red warning glow |
| **Rear Left Door (RL)** | `0x12F83010` B0 bit 5 (`0x20`) | `1` = open | **Used** | Opens rear left door on 3D car + red warning glow |
| **Passenger Door (FR)** | `0x12F84010` B0 bit 6 (`0x40`) | `1` = open | **Used** | Opens passenger door on 3D car + red warning glow |
| **Rear Right Door (RR)** | `0x12F84010` B0 bit 4 (`0x10`) | `1` = open | **Used** | Opens rear right door on 3D car + red warning glow |
| **Hood (HD)** | `0x0AF81110` B0 bit 7 (`0x80`) | `1` = open | **Used** | Opens hood on 3D car + red warning glow |
| **Front Fog Lights** | `0x0AF87010` B1 bit 5 (`0x20`) *(mirrored in `0x0AF81110` B1 bit 7)* | `1` = on | **Used** | Front fog light cones + icon on the right side |
| **Rear Fog Light** | `0x12F81010` B1 bit 1 (`0x02`) *(button pulse: `0x0AF87010` B1 bit 4)* | `1` = on | **Used** | Red rear fog light cone + icon on the right side |
| **Total Odometer** | `0x12F85250` B1..B3 (24-bit BE) | `1 km/bit` | **Used** | `CAR STATUS` bottom dock + `FUEL` (`TOTAL`) |
| **Trip A** | `0x12F95F50` `((B0&0x03)<<15)\|(B1<<7)\|(B2>>1)` | `0.1 km/bit` (`0x1FFFF`=invalid) | **Used** | `CAR STATUS` bottom dock + `FUEL` (`TRIP A`) |
| **Driving Range & Distance Unit** | `0x12F96250` `((B0&0x07)<<8)\|B1`, unit `B0` bit 7 | `0..2045` (`2046`/`2047`=invalid); `0`=km, `1`=miles | **Used** | `FUEL` (`RANGE`) + `AUTO` distance unit detection (`RNG`) |
| **Trip A Avg. Fuel & Fuel Unit** | `0x12F96150` `((B0&0x07)<<8)\|B1`, unit `B0` bits 6–7 | `0.1 unit/bit`; `0`=km/L, `1`=MPG US, `2`=MPG UK, `3`=L/100km | **Used** | `FUEL` + `AUTO` fuel unit detection (`AVG10`/`AVGU`) |
| **OneDrive Current & Previous Avg.** | `0x12F96B50` cur `((B0&0x3F)<<5)\|((B1&0xF8)>>3)`, prev `((B1&0x07)<<8)\|B2`, unit `B0` bits 6–7 | `0.1 unit/bit` (`0..2045`) | **Used** | `FUEL` (`THIS DRIVE` / `PREV DRIVE`, `DAVG10`/`PAVG10`/`DRVU`) |
| **Heated Seats L & R** | `0x12F8B0A2` B0 (high/low nibble) | `0`=Off, `6`=LO, `2`=HI | **Used** | `L` & `R` heated seat icons on the right side |
| **Rear Window Defroster** | `0x0EF95251` B4 bit 0 (`0x01`) | `1` = on | **Used** | Rear defroster icon on the right side |
| **Climate: Fan Speed** | `0x0EF95251` B0 low nibble (`& 0x0F`) | `1..7`, `0x0F`=OFF | *Not displayed* | Sent by ESP32 (`CFAN`), hidden in UI |
| **Climate: Temp L / R** | `0x0EF95251` B1 / B2 | `B / 4.0 °C` | *Not displayed* | Sent by ESP32 (`CTL`/`CTR`), hidden in UI |
| **Climate: Airflow Mode** | `0x0EF95251` B3 | `0x10`=AUTO, `0x50`=Face, `0x40`=Face+Feet, `0x30`=Feet, `0x20`=Defrost+Feet, `0xF0`=Defrost | *Not displayed* | Sent by ESP32 (`CMOD`), hidden in UI |
| **Climate: A/C & AUTO** | `0x0EF95251` B4 high nibble (`& 0xF0`) | `0x80`=AUTO, `0x20`=A/C ON, `0x10`=A/C OFF, `0x00`=OFF | *Not displayed* | Sent by ESP32 (`CAC`), hidden in UI |
| **Climate: Recirculation** | `0x0EF95251` B4 bits 2–3 (`& 0x0C`) | `0x08`=Recirc, `0x04`=Fresh Air | *Not displayed* | Sent by ESP32 (`CREC`), hidden in UI |
| **Climate: SYNC** | `0x0EF95251` B5 bit 6 (`0x40`) | `1` = SYNC on | *Not displayed* | Sent by ESP32 (`CSYN`), hidden in UI |

---

## 4. Still Missing / Candidates / Not on CAN

- **Trunk / Tailgate:** Ready in the app (all 64 pre-baked images + the `TR` field in UDP), but the B-CAN ID/bit still needs to be sniffed and added to `esp32_can/esp32_can.ino`.
- **Outside Temperature (candidate):** `0x12F85351` B0 & `0x12F85851` B0 (`0x21` at ~1 °C — awaiting confirmation at a second temperature reference point).
- **Not available on CAN:** Trip B, power windows (local LIN/hardwired), and hazard warning button on F-CAN.
