# Honda HR-V (2016) — F-CAN & B-CAN Signaloversigt

Komplet oversigt over alle fundne F-CAN- og B-CAN-signaler på 2016 Honda HR-V samt hvilke der bruges i `HRV_Dash`-appen og `esp32_can.ino`.

---

## 1. F-CAN — Passive 11-bit signaler (500 kbps)

| Signal | CAN-ID & Byte/Bit | Værdier | I appen? | Hvor / hvordan bruges det |
|---|---|---|---|---|
| **Blink venstre** | `0x294` B0 bit 5 (`0x20`) | `1` = aktiv | **Bruges** | Blinker i v. forlygte, v. sidespejl & v. baglygte |
| **Blink højre** | `0x294` B0 bit 6 (`0x40`) | `1` = aktiv | **Bruges** | Blinker i h. forlygte-hjørne & h. sidespejl |
| **Visker** | `0x294` B0 bit 3–4 (`0x18`) | `0`=Fra, `1`=Auto, `2`=Lav, `3`=Høj | **Bruges** | Animerede forrudeviskere + `AUTO`-ikon i højre side |
| **Lys-tilstand** | `0x1A6` B0 bit 0–1 (`0x03`) | `0`=Fra, `1`=Park, `2`=Nær, `3`=Fjern | **Bruges** | Positions-/LED-lys, nær-/fjernlyskegler, baglys & fjernlys-ikon |
| **Håndbremse (EPB)** | `0x1A6` B0 bit 2 (`0x04`) | `1` = trukket | **Bruges** | `(P)`-ikon i højre side + rød kaliberglød på baghjul |
| **EPB tilstandsmaskine** | `0x1C2` B3 bit 4–5 (`0x30`) | `0`=Sluppet, `1`=Trækker, `2`=Slipper, `3`=Trukket | **Bruges** | Blinkende gul `(P)` under bevægelse, rød når trukket |
| **Bakgear (R)** | `0x1A6` B2 bit 2 (`0x04`) | `1` = i bakgear | **Bruges** | `‹ R`-ikon i højre side |
| **Bremsepedal (digital)** | `0x17C` B4 bit 0 (`0x01`) | `1` = trådt ned | **Bruges** | Bremselys på baglygte, kaliberglød + rød bundglød |
| **Førerdør (FL)** | `0x1A6` B7 bit 7 (`0x80`) | `1` = åben *(kun bit 7; bit 0–5 er counter/checksum)* | **Bruges (fallback)** | Bruges hvis B-CAN ikke ses (ellers B-CAN `0x12F83010`) |
| **Koblingsposition** | `0x112` B0 (`0x00`–`0xFC`) | `0`–`100 %` | *Ikke vist* | Sendes af ESP32 (`CLU`), men vises ikke i UI p.t. |
| **Bremsetryk (analog)** | `0x1A4` B0–B1 (16-bit BE) | Hvile ~`101` (`0x0065`), stiger ved tryk | *Ikke vist* | Sendes af ESP32 (`BRKP`), men vises ikke i UI p.t. |
| **Instrumentdæmpning** | `0x294` B1 | `0x16`=Fra, `0x15`=Lys tændt | *Ikke brugt* | Erstattet af den mere præcise `0x1A6` B0 |

---

## 2. F-CAN — Aktiv 29-bit OBD-II & UDS diagnose (500 kbps)

### Live OBD-II Mode `01` sensorer (Request `0x18DB33F1` → Response `0x18DAF1xx`)

| PID | Sensor | Enhed | I appen? | Hvor bruges det |
|---|---|---|---|---|
| `0x0C` | Motoromdrejninger (RPM) | `o/min` | **Bruges** | `BIL STATUS`, `SENSORER` (analog omdrejningstæller), `LIVE-GRAF` |
| `0x05` | Kølevandstemperatur | `°C` | **Bruges** | `BIL STATUS`, `SENSORER` (sub-ur), `LIVE-GRAF` |
| `0x42` | Batterispænding (ECM) | `V` | **Bruges** | `SENSORER` (sub-ur), `LIVE-GRAF` |
| `0x04` | Motorbelastning | `%` | **Bruges** | `SENSORER` (dynamik-pod), `LIVE-GRAF` |
| `0x0D` | Hastighed | `km/t` | **Bruges** | `BIL STATUS`, `SENSORER` (dynamik-pod), `FORBRUG` (km/L & trip), `LIVE-GRAF` |
| `0x0F` | Indsugningstemperatur | `°C` | **Bruges** | `SENSORER`, `LIVE-GRAF` |
| `0x10` | Luftmassemåler (MAF) | `g/s` | **Bruges** | `SENSORER`, `FORBRUG` (beregner aktuel/gns. km/L og L/t), `LIVE-GRAF` |
| `0x11` | Gasspjældposition | `%` | **Bruges** | `SENSORER` (dynamik-pod), `LIVE-GRAF` |
| `0x0B` + `0x33` | Indsugningstryk (MAP − Baro) | `bar` | **Bruges** | `SENSORER`, `LIVE-GRAF` |
| `0x23` | Brændstof rail-tryk | `bar` | **Bruges** | `SENSORER`, `LIVE-GRAF` |
| `0x3C` | Katalysatortemperatur | `°C` | **Bruges** | `SENSORER`, `LIVE-GRAF` |
| `0x2C` | EGR-ventil | `%` | **Bruges** | `SENSORER`, `LIVE-GRAF` |
| `0x06` | Fuel Trim — Kort (STFT) | `%` | **Bruges** | `SENSORER` (balancebar), `LIVE-GRAF` |
| `0x07` | Fuel Trim — Lang (LTFT) | `%` | **Bruges** | `SENSORER` (balancebar), `LIVE-GRAF` |

### Honda UDS-diagnosemoduler (`0x18DAxxF1` ↔ `0x18DAF1xx`, læs `0x19 02 09` / slet `0x14 FF FF FF`)

| Adresse | Modul | I appen? |
|---|---|---|
| `0x10` | Motorstyring (ECM/PCM) | **Bruges** (`OBD · SYSTEMDIAGNOSE`) |
| `0x29` | ABS / VSA / Bremser | **Bruges** (`OBD · SYSTEMDIAGNOSE`) |
| `0x30` | Servostyring (EPS) | **Bruges** (`OBD · SYSTEMDIAGNOSE`) |
| `0x53` | Airbag (SRS) | **Bruges** (`OBD · SYSTEMDIAGNOSE`) |
| `0x60` | Instrumentbord (Gauge) | **Bruges** (`OBD · SYSTEMDIAGNOSE`) |
| `0xB1` | Modul 0xB1 (EPB / Assist) | **Bruges** (`OBD · SYSTEMDIAGNOSE`) |
| `0xB4` | Modul 0xB4 (Radar / CTBA) | **Bruges** (`OBD · SYSTEMDIAGNOSE`) |

---

## 3. B-CAN — Passive 29-bit EXT signaler (125 kbps, Listen-Only)

| Signal | CAN-ID & Byte/Bit | Værdier | I appen? | Hvor / hvordan bruges det |
|---|---|---|---|---|
| **Førerdør (FL)** | `0x12F83010` B0 bit 7 (`0x80`) | `1` = åben | **Bruges** | Åbner førerdør på 3D-bilen + rød advarselsglød |
| **Venstre bagdør (RL)** | `0x12F83010` B0 bit 5 (`0x20`) | `1` = åben | **Bruges** | Åbner v. bagdør på 3D-bilen + rød advarselsglød |
| **Passagerdør (FR)** | `0x12F84010` B0 bit 6 (`0x40`) | `1` = åben | **Bruges** | Åbner passagerdør på 3D-bilen + rød advarselsglød |
| **Højre bagdør (RR)** | `0x12F84010` B0 bit 4 (`0x10`) | `1` = åben | **Bruges** | Åbner h. bagdør på 3D-bilen + rød advarselsglød |
| **Motorhjelm (HD)** | `0x0AF81110` B0 bit 7 (`0x80`) | `1` = åben | **Bruges** | Åbner motorhjelm på 3D-bilen + rød advarselsglød |
| **Tågelys foran** | `0x0AF87010` B1 bit 5 (`0x20`) *(spejlet i `0x0AF81110` B1 bit 7)* | `1` = tændt | **Bruges** | Tågelyskegler foran + ikon i højre side |
| **Tågebaglys** | `0x12F81010` B1 bit 1 (`0x02`) *(knappuls: `0x0AF87010` B1 bit 4)* | `1` = tændt | **Bruges** | Rød baglygte-kegle + ikon i højre side |
| **Total km (Odometer)** | `0x12F85250` B1..B3 (24-bit BE) | `1 km/bit` | **Bruges** | `BIL STATUS` bund-dock + `FORBRUG` (`ODO`) |
| **Trip A** | `0x12F95F50` `((B0&0x03)<<15)\|(B1<<7)\|(B2>>1)` | `0,1 km/bit` (`0x1FFFF`=ugyldig) | **Bruges** | `BIL STATUS` bund-dock + `FORBRUG` (`TRIP A`) |
| **Sædevarme V & H** | `0x12F8B0A2` B0 (høj/lav nibble) | `0`=Fra, `6`=LO, `2`=HI | **Bruges** | `V` & `H` sædevarme-ikoner i højre side |
| **Elbagrude** | `0x0EF95251` B4 bit 0 (`0x01`) | `1` = tændt | **Bruges** | Elbagrude-ikon i højre side |
| **Klima: Blæser** | `0x0EF95251` B0 lav nibble (`& 0x0F`) | `1..7`, `0x0F`=OFF | *Ikke vist* | Sendes af ESP32 (`CFAN`), skjult i UI |
| **Klima: Temp V / H** | `0x0EF95251` B1 / B2 | `B / 4.0 °C` | *Ikke vist* | Sendes af ESP32 (`CTL`/`CTR`), skjult i UI |
| **Klima: Luftretning** | `0x0EF95251` B3 | `0x10`=AUTO, `0x50`=Ansigt, `0x40`=A+F, `0x30`=Fødder, `0x20`=Rude+F, `0xF0`=Defrost | *Ikke vist* | Sendes af ESP32 (`CMOD`), skjult i UI |
| **Klima: A/C & AUTO** | `0x0EF95251` B4 høj nibble (`& 0xF0`) | `0x80`=AUTO, `0x20`=A/C ON, `0x10`=A/C OFF, `0x00`=OFF | *Ikke vist* | Sendes af ESP32 (`CAC`), skjult i UI |
| **Klima: Recirkulation** | `0x0EF95251` B4 bit 2–3 (`& 0x0C`) | `0x08`=Recirk, `0x04`=Frisk luft | *Ikke vist* | Sendes af ESP32 (`CREC`), skjult i UI |
| **Klima: SYNC** | `0x0EF95251` B5 bit 6 (`0x40`) | `1` = SYNC til | *Ikke vist* | Sendes af ESP32 (`CSYN`), skjult i UI |

---

## 4. Mangler stadig / Kandidater / Ikke på CAN

- **Bagklap (Trunk):** Klar i appen (alle 64 billeder + `TR`-feltet i UDP), men B-CAN ID/bit mangler stadig at blive sniffet og indsat i `esp32_can/esp32_can.ino`.
- **Udetemperatur (kandidat):** `0x12F85351` B0 & `0x12F85851` B0 (`0x21` ved ~1 °C — afventer bekræftelse ved et 2. temperatur-målepunkt).
- **Ikke tilgængeligt på CAN:** Trip B, elruder (lokalt LIN/kablet) og katastrofeblink-knap på F-CAN.
