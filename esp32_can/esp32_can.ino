#include <WiFi.h>
#include <WiFiUdp.h>
#include <SPI.h>
#include <mcp_can.h>
#include "driver/twai.h"

// ============================================================================
// Honda HR-V (2016) — ESP32 Dual CAN-Bus Gateway (F-CAN + B-CAN + OBD/UDS)
// ============================================================================
// Hardware:
//   - F-CAN (500 kbps, TWAI Normal):       SN65HVD230 på GPIO 5 (TX) / GPIO 4 (RX)
//   - B-CAN (125 kbps, MCP2515 ListenOnly): VSPI SCK=18, MISO=19, MOSI=23, CS=17 (8 MHz)
// ============================================================================

// Wi-Fi AP & UDP
const char* AP_SSID = "HRV_DASH";
const char* AP_PASS = "12345678";
const uint16_t UDP_PORT = 4210;
const IPAddress BROADCAST_IP(192, 168, 4, 255);

// F-CAN-ben (SN65HVD230)
const gpio_num_t CAN_TX_PIN = GPIO_NUM_5;
const gpio_num_t CAN_RX_PIN = GPIO_NUM_4;

// B-CAN (MCP2515 på VSPI)
#define BCAN_CS_PIN  17
#define BCAN_CLOCK   MCP_8MHZ
#define BCAN_SPEED   CAN_125KBPS

// Honda 29-bit OBD-II
const uint32_t OBD_REQ_ID = 0x18DB33F1;
const uint32_t OBD_RES_MASK = 0xFFFFFF00;
const uint32_t OBD_RES_PREFIX = 0x18DAF100;

// De 7 fundne UDS-moduler i HR-V
struct EcuModule {
  uint8_t addr;
  const char* name;
};

const EcuModule ECU_LIST[] = {
  {0x10, "Motorstyring (ECM/PCM)"},
  {0x29, "ABS / VSA / Bremser"},
  {0x30, "Servostyring (EPS)"},
  {0x53, "Airbag (SRS)"},
  {0x60, "Instrumentbord (Gauge)"},
  {0xB1, "Modul 0xB1 (EPB/Assist)"},
  {0xB4, "Modul 0xB4 (Radar/CTBA)"}
};
const int ECU_COUNT = sizeof(ECU_LIST) / sizeof(ECU_LIST[0]);

// Øvrige OBD-II Mode 01 sensorer (RPM 0x0C, Hastighed 0x0D og MAF 0x10 polles hurtigt)
const uint8_t EXTRA_PIDS[] = {
  0x05, 0x42, 0x04, 0x0F, 0x11,
  0x0B, 0x33, 0x23, 0x3C, 0x2C, 0x06, 0x07
};
const uint8_t EXTRA_COUNT = sizeof(EXTRA_PIDS) / sizeof(EXTRA_PIDS[0]);

WiFiUDP udp;
MCP_CAN CAN0(BCAN_CS_PIN);
bool fcanReady = false;
bool bcanReady = false;

// --- OBD-II Live sensordata ---
int engineRpm = 0;
int coolantTemp = 0;
float batteryVolt = 0.0f;
int engineLoad = 0;
int vehicleSpeed = 0;
int intakeTemp = 0;
float mafRate = 0.0f;
int throttlePos = 0;
int mapKpa = 100;
int baroKpa = 100;
float railBar = 0.0f;
int catTemp = 0;
int egrPos = 0;
float stftPct = 0.0f;
float ltftPct = 0.0f;

// --- F-CAN 11-bit live status (bekræftet i logs/fcan_fund.txt) ---
bool stBlinkLeft = false;
bool stBlinkRight = false;
uint8_t stWiperMode = 0;    // 0=off, 1=auto, 2=lav, 3=høj
uint8_t stLightMode = 0;    // 0=off, 1=parkering, 2=nærlys, 3=fjernlys
uint8_t stClutchPct = 0;    // 0..100
bool stBrakeOn = false;
uint16_t stBrakePress = 101; // Hvile ~0x0065 (101)
bool stEpbOn = false;
uint8_t stEpbState = 0;     // 0=sluppet, 1=trækker, 2=slipper, 3=trukket
bool stReverse = false;
bool stFcanDoorFl = false;

// --- B-CAN 29-bit live status (bekræftet i logs/bcan_fund.txt) ---
bool bcanSeenDoorsL = false;
bool stDoorFl = false;
bool stDoorFr = false;
bool stDoorRl = false;
bool stDoorRr = false;
bool stDoorTrunk = false;   // TODO: tilføj B-CAN ID/bit for bagklap når sniffet
bool stDoorHood = false;

bool stFogFront = false;
bool stFogRear = false;

uint32_t stOdoKm = 0;
uint32_t stTripA10 = 0;     // 0,1 km/enhed (f.eks. 6662 = 666,2 km)
int16_t  stRangeKm = -1;    // Rækkevidde i km (-1 = ikke modtaget / ugyldig)
uint16_t stTripAvg10 = 0;   // Trip A snitforbrug * 10 (f.eks. 57 = 5,7 L/100km)
uint8_t  stTripAvgUnit = 3; // 0=km/L, 1=MPG_US, 2=MPG_IMP, 3=L/100km
uint16_t stDriveAvg10 = 0;  // OneDrive nuværende tur * 10 (0 = ikke klar)
uint16_t stPrevAvg10 = 0;   // OneDrive forrige tur * 10
uint8_t  stDriveAvgUnit = 3;

uint8_t stSeatHeatL = 0;    // 0=off, 1=LO, 2=HI
uint8_t stSeatHeatR = 0;    // 0=off, 1=LO, 2=HI

// Klima / HVAC (0x0EF95251)
uint8_t stClimFan = 0;      // 0=OFF, 1..7=trin
uint16_t stClimTempL10 = 0; // °C * 10 (f.eks. 210 = 21,0°C)
uint16_t stClimTempR10 = 0; // °C * 10
uint8_t stClimMode = 0;     // B3 (0x10=AUTO, 0x50=Ansigt, 0x40=A+F, 0x30=Fødder, 0x20=Rude+F, 0xF0=Defrost)
uint8_t stClimAc = 0;       // B4 & 0xF0 (0x80=AUTO, 0x20=AC ON, 0x10=AC OFF, 0x00=OFF)
bool stClimRecirc = false;
bool stClimRearDef = false;
bool stClimSync = false;

bool statusDirty = false;
bool seenAnyStatusFrame = false;

uint32_t lastPollMs = 0;
uint32_t lastUdpObdMs = 0;
uint32_t lastUdpStatusMs = 0;
uint32_t lastHealthMs = 0;
uint8_t pollStep = 0;
uint8_t extraIndex = 0;

void sendUdpMessage(const char* msg) {
  udp.beginPacket(BROADCAST_IP, UDP_PORT);
  udp.print(msg);
  udp.endPacket();
}

void sendObd29Mode01(uint8_t pid) {
  if (!fcanReady) return;
  twai_message_t tx = {};
  tx.identifier = OBD_REQ_ID;
  tx.extd = 1;
  tx.data_length_code = 8;
  tx.data[0] = 0x02;
  tx.data[1] = 0x01;
  tx.data[2] = pid;
  for (int i = 3; i < 8; i++) tx.data[i] = 0x55;
  twai_transmit(&tx, pdMS_TO_TICKS(5));
}

void sendFlowControl(uint8_t ecuAddr) {
  twai_message_t fc = {};
  fc.identifier = 0x18DA00F1 | ((uint32_t)ecuAddr << 8);
  fc.extd = 1;
  fc.data_length_code = 8;
  fc.data[0] = 0x30; // Continue to send
  fc.data[1] = 0x00; // Block size = 0
  fc.data[2] = 0x0A; // STmin = 10 ms
  for (int i = 3; i < 8; i++) fc.data[i] = 0x55;
  twai_transmit(&fc, pdMS_TO_TICKS(10));
}

// Læser UDS 0x19 0x02 0x09 (aktive + bekræftede fejl) fra ét specifikt modul
String readUdsDtcsFromEcu(uint8_t addr) {
  if (!fcanReady) return "CAN_FEJL";
  twai_message_t rx;
  while (twai_receive(&rx, 0) == ESP_OK) {} // Tøm buffer

  twai_message_t tx = {};
  tx.identifier = 0x18DA00F1 | ((uint32_t)addr << 8);
  tx.extd = 1;
  tx.data_length_code = 8;
  tx.data[0] = 0x03;
  tx.data[1] = 0x19; // ReadDTCInformation
  tx.data[2] = 0x02; // reportDTCByStatusMask
  tx.data[3] = 0x09; // Aktiv + Bekræftet fejl
  for (int i = 4; i < 8; i++) tx.data[i] = 0x55;

  if (twai_transmit(&tx, pdMS_TO_TICKS(20)) != ESP_OK) return "TX_FEJL";

  uint32_t expectedRxId = 0x18DAF100 | addr;
  uint8_t buf[256];
  int expectedLen = 0;
  int collectedLen = 0;
  bool collecting = false;
  bool gotResponse = false;

  uint32_t deadline = millis() + 400;
  while (millis() < deadline) {
    if (twai_receive(&rx, pdMS_TO_TICKS(10)) == ESP_OK) {
      if (!rx.extd || rx.identifier != expectedRxId || rx.data_length_code < 2) continue;

      uint8_t pci = (rx.data[0] >> 4) & 0x0F;

      if (pci == 0x0) {
        int sfLen = rx.data[0] & 0x0F;
        // Håndtér Response Pending (7F 19 78) - f.eks. ABS/VSA
        if (rx.data_length_code >= 4 && rx.data[1] == 0x7F && rx.data[2] == 0x19 && rx.data[3] == 0x78) {
          deadline = millis() + 1500;
          continue;
        }
        if (rx.data[1] == 0x7F) return "AFVIST";
        if (rx.data[1] == 0x59) {
          expectedLen = (sfLen > (int)sizeof(buf)) ? sizeof(buf) : sfLen;
          for (int i = 0; i < expectedLen && (i + 1) < rx.data_length_code; i++) {
            buf[i] = rx.data[i + 1];
          }
          collectedLen = expectedLen;
          gotResponse = true;
          break;
        }
      } else if (pci == 0x1 && rx.data_length_code >= 4 && rx.data[2] == 0x59) {
        expectedLen = ((rx.data[0] & 0x0F) << 8) | rx.data[1];
        if (expectedLen > (int)sizeof(buf)) expectedLen = sizeof(buf);
        collectedLen = 0;
        for (int i = 2; i < rx.data_length_code && collectedLen < expectedLen; i++) {
          buf[collectedLen++] = rx.data[i];
        }
        collecting = true;
        sendFlowControl(addr);
        deadline = millis() + 600;
      } else if (pci == 0x2 && collecting) {
        for (int i = 1; i < rx.data_length_code && collectedLen < expectedLen; i++) {
          buf[collectedLen++] = rx.data[i];
        }
        deadline = millis() + 300;
        if (collectedLen >= expectedLen) {
          gotResponse = true;
          break;
        }
      }
    }
  }

  if (!gotResponse) return "INGEN_SVAR";
  if (collectedLen < 3 || buf[0] != 0x59 || buf[1] != 0x02) return "UKENDT_SVAR";

  // UDS 59 02 format: [59] [02] [availMask] [hi] [mid] [lo] [status] ...
  const char prefixes[4] = {'P', 'C', 'B', 'U'};
  String out = "";
  int found = 0;

  for (int i = 3; i + 3 < collectedLen; i += 4) {
    uint8_t hi = buf[i];
    uint8_t mid = buf[i + 1];
    if (hi == 0x00 && mid == 0x00) continue;

    char code[8];
    snprintf(code, sizeof(code), "%c%X%X%X%X",
             prefixes[(hi >> 6) & 0x03],
             (hi >> 4) & 0x03,
             hi & 0x0F,
             (mid >> 4) & 0x0F,
             mid & 0x0F);

    if (found > 0) out += ",";
    out += code;
    found++;
  }

  return (found == 0) ? "INGEN" : out;
}

// Sletter fejl på ét specifikt modul via UDS 0x14 FF FF FF
bool clearUdsDtcsOnEcu(uint8_t addr) {
  if (!fcanReady) return false;
  twai_message_t rx;
  while (twai_receive(&rx, 0) == ESP_OK) {}

  twai_message_t tx = {};
  tx.identifier = 0x18DA00F1 | ((uint32_t)addr << 8);
  tx.extd = 1;
  tx.data_length_code = 8;
  tx.data[0] = 0x04;
  tx.data[1] = 0x14; // ClearDiagnosticInformation
  tx.data[2] = 0xFF;
  tx.data[3] = 0xFF;
  tx.data[4] = 0xFF;
  for (int i = 5; i < 8; i++) tx.data[i] = 0x55;

  if (twai_transmit(&tx, pdMS_TO_TICKS(20)) != ESP_OK) return false;

  uint32_t expectedRxId = 0x18DAF100 | addr;
  uint32_t deadline = millis() + 500;
  while (millis() < deadline) {
    if (twai_receive(&rx, pdMS_TO_TICKS(10)) == ESP_OK) {
      if (!rx.extd || rx.identifier != expectedRxId || rx.data_length_code < 2) continue;
      if (rx.data_length_code >= 4 && rx.data[1] == 0x7F && rx.data[2] == 0x14 && rx.data[3] == 0x78) {
        deadline = millis() + 1500;
        continue;
      }
      if (rx.data[1] == 0x54) return true;  // Positivt svar på sletning
      if (rx.data[1] == 0x7F) return false; // Afvist
    }
  }
  return false;
}

// Dekoder 11-bit passive F-CAN rammer
void decodeFcanStandardFrame(const twai_message_t& rx) {
  switch (rx.identifier) {
    case 0x294:
      if (rx.data_length_code >= 1) {
        bool bl = (rx.data[0] & 0x20) != 0;
        bool br = (rx.data[0] & 0x40) != 0;
        uint8_t wip = (rx.data[0] >> 3) & 0x03; // 0=off, 1=auto, 2=lav, 3=høj
        if (bl != stBlinkLeft || br != stBlinkRight || wip != stWiperMode) {
          stBlinkLeft = bl;
          stBlinkRight = br;
          stWiperMode = wip;
          statusDirty = true;
        }
        seenAnyStatusFrame = true;
      }
      break;

    case 0x1A6:
      if (rx.data_length_code >= 8) {
        uint8_t lgt = rx.data[0] & 0x03;        // 0=off, 1=park, 2=nær, 3=fjern
        bool epb = (rx.data[0] & 0x04) != 0;
        bool rev = (rx.data[2] & 0x04) != 0;
        bool fl = (rx.data[7] & 0x80) != 0;     // Kun bit 7 (bit 0-5 er tæller/checksum)
        if (lgt != stLightMode || epb != stEpbOn || rev != stReverse || fl != stFcanDoorFl) {
          stLightMode = lgt;
          stEpbOn = epb;
          stReverse = rev;
          stFcanDoorFl = fl;
          statusDirty = true;
        }
        seenAnyStatusFrame = true;
      }
      break;

    case 0x112:
      if (rx.data_length_code >= 1) {
        int pct = ((int)rx.data[0] * 100) / 252;
        if (pct > 100) pct = 100;
        if (pct != stClutchPct) {
          stClutchPct = (uint8_t)pct;
          statusDirty = true;
        }
        seenAnyStatusFrame = true;
      }
      break;

    case 0x17C:
      if (rx.data_length_code >= 5) {
        bool brk = (rx.data[4] & 0x01) != 0;
        if (brk != stBrakeOn) {
          stBrakeOn = brk;
          statusDirty = true;
        }
        seenAnyStatusFrame = true;
      }
      break;

    case 0x1A4:
      if (rx.data_length_code >= 2) {
        uint16_t bp = ((uint16_t)rx.data[0] << 8) | rx.data[1];
        if (bp != stBrakePress) {
          stBrakePress = bp;
          statusDirty = true;
        }
        seenAnyStatusFrame = true;
      }
      break;

    case 0x1C2:
      if (rx.data_length_code >= 4) {
        uint8_t epbs = (rx.data[3] & 0x30) >> 4; // 0=sluppet, 1=trækker, 2=slipper, 3=trukket
        if (epbs != stEpbState) {
          stEpbState = epbs;
          statusDirty = true;
        }
        seenAnyStatusFrame = true;
      }
      break;
  }
}

void readFcanMessages() {
  if (!fcanReady) return;
  twai_message_t rx;
  while (twai_receive(&rx, 0) == ESP_OK) {
    if (!rx.extd) {
      decodeFcanStandardFrame(rx);
      continue;
    }

    // 29-bit OBD-II Mode 01 svar
    if ((rx.identifier & OBD_RES_MASK) != OBD_RES_PREFIX) continue;
    if (rx.data_length_code < 4 || rx.data[1] != 0x41) continue;

    uint8_t pid = rx.data[2];
    uint8_t A = rx.data[3];
    uint8_t B = (rx.data_length_code >= 5) ? rx.data[4] : 0;

    switch (pid) {
      case 0x0C: engineRpm = ((A * 256) + B) / 4; break;
      case 0x05: coolantTemp = (int)A - 40; break;
      case 0x42: batteryVolt = ((A * 256) + B) / 1000.0f; break;
      case 0x04: engineLoad = (A * 100) / 255; break;
      case 0x0D: vehicleSpeed = A; break;
      case 0x0F: intakeTemp = (int)A - 40; break;
      case 0x10: mafRate = ((A * 256) + B) / 100.0f; break;
      case 0x11: throttlePos = (A * 100) / 255; break;
      case 0x0B: mapKpa = A; break;
      case 0x33: baroKpa = A; break;
      case 0x23: railBar = ((A * 256) + B) * 0.1f; break;
      case 0x3C: catTemp = (int)(((A * 256) + B) / 10.0f - 40.0f); break;
      case 0x2C: egrPos = (A * 100) / 255; break;
      case 0x06: stftPct = ((int)A - 128) * 100.0f / 128.0f; break;
      case 0x07: ltftPct = ((int)A - 128) * 100.0f / 128.0f; break;
    }
  }
}

uint8_t decodeSeatHeatNibble(uint8_t nib) {
  if (nib == 0x02) return 2; // HI (trin 2)
  if (nib == 0x06) return 1; // LO (trin 1)
  return 0;                  // OFF
}

// Dekoder 29-bit B-CAN rammer fra MCP2515 (125 kbps, Listen-Only)
void readBcanMessages() {
  if (!bcanReady) return;
  while (CAN0.checkReceive() == CAN_MSGAVAIL) {
    long unsigned int rawId = 0;
    unsigned char len = 0;
    unsigned char buf[8];
    if (CAN0.readMsgBuf(&rawId, &len, buf) != CAN_OK) break;

    bool ext = (rawId & 0x80000000UL) != 0;
    if (!ext) continue;
    uint32_t id = rawId & 0x1FFFFFFFUL;
    if (len > 8) len = 8;

    switch (id) {
      // Venstre døre (MICU 0x10): FL = bit 7 (0x80), RL = bit 5 (0x20)
      case 0x12F83010:
        if (len >= 1) {
          bool fl = (buf[0] & 0x80) != 0;
          bool rl = (buf[0] & 0x20) != 0;
          bcanSeenDoorsL = true;
          if (fl != stDoorFl || rl != stDoorRl) {
            stDoorFl = fl;
            stDoorRl = rl;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Højre døre (MICU 0x10): FR = bit 6 (0x40), RR = bit 4 (0x10)
      case 0x12F84010:
        if (len >= 1) {
          bool fr = (buf[0] & 0x40) != 0;
          bool rr = (buf[0] & 0x10) != 0;
          if (fr != stDoorFr || rr != stDoorRr) {
            stDoorFr = fr;
            stDoorRr = rr;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Motorhjelm (MICU 0x10): B0 bit 7 (0x80)
      case 0x0AF81110:
        if (len >= 1) {
          bool hood = (buf[0] & 0x80) != 0;
          if (hood != stDoorHood) {
            stDoorHood = hood;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Tågelys foran (MICU 0x10): B1 bit 5 (0x20)
      case 0x0AF87010:
        if (len >= 2) {
          bool ffog = (buf[1] & 0x20) != 0;
          if (ffog != stFogFront) {
            stFogFront = ffog;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Tågebaglys status (MICU 0x10): B1 bit 1 (0x02)
      case 0x12F81010:
        if (len >= 2) {
          bool rfog = (buf[1] & 0x02) != 0;
          if (rfog != stFogRear) {
            stFogRear = rfog;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Total kilometertæller (Gauge 0x50): B1..B3 24-bit BE (1 km/bit)
      case 0x12F85250:
        if (len >= 4) {
          uint32_t odo = ((uint32_t)buf[1] << 16) | ((uint32_t)buf[2] << 8) | buf[3];
          if (odo != 0xFFFFFFUL && odo != stOdoKm) {
            stOdoKm = odo;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Trip A (Gauge 0x50): 17-bit ((B0 & 0x03) << 15) | (B1 << 7) | (B2 >> 1), 0,1 km/bit
      case 0x12F95F50:
        if (len >= 3) {
          uint32_t trp = ((uint32_t)(buf[0] & 0x03) << 15) | ((uint32_t)buf[1] << 7) | (buf[2] >> 1);
          if (trp != 0x1FFFFUL && trp != stTripA10) {
            stTripA10 = trp;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Rækkevidde / Range (Gauge 0x50): 11-bit (0..2045 gyldig, 2046/2047 ugyldig)
      case 0x12F96250:
        if (len >= 2) {
          uint16_t r = ((uint16_t)(buf[0] & 0x07) << 8) | buf[1];
          if (r <= 2045) {
            uint8_t unit = (buf[0] >> 7) & 0x01; // 0=km, 1=miles
            int16_t km = (unit == 1) ? (int16_t)((r * 1609UL + 500UL) / 1000UL) : (int16_t)r;
            if (km != stRangeKm) {
              stRangeKm = km;
              statusDirty = true;
            }
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Trip A snitforbrug (Gauge 0x50): unit=(B0>>6)&3, 11-bit 0,1 enhed/bit
      case 0x12F96150:
        if (len >= 2) {
          uint16_t a = ((uint16_t)(buf[0] & 0x07) << 8) | buf[1];
          if (a <= 2045) {
            uint8_t u = (buf[0] >> 6) & 0x03;
            if (a != stTripAvg10 || u != stTripAvgUnit) {
              stTripAvg10 = a;
              stTripAvgUnit = u;
              statusDirty = true;
            }
          }
          seenAnyStatusFrame = true;
        }
        break;

      // OneDrive snitforbrug — nuværende & forrige tur (Gauge 0x50)
      case 0x12F96B50:
        if (len >= 3) {
          uint8_t u = (buf[0] >> 6) & 0x03;
          uint16_t cur  = ((uint16_t)(buf[0] & 0x3F) << 5) | ((buf[1] & 0xF8) >> 3);
          uint16_t prev = ((uint16_t)(buf[1] & 0x07) << 8) | buf[2];
          if (cur <= 2045 && (cur != stDriveAvg10 || u != stDriveAvgUnit)) {
            stDriveAvg10 = cur;
            stDriveAvgUnit = u;
            statusDirty = true;
          }
          if (prev <= 2045 && (prev != stPrevAvg10 || u != stDriveAvgUnit)) {
            stPrevAvg10 = prev;
            stDriveAvgUnit = u;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Sædevarme (0xA2): høj nibble = fører, lav nibble = passager
      case 0x12F8B0A2:
        if (len >= 1) {
          uint8_t shl = decodeSeatHeatNibble((buf[0] >> 4) & 0x0F);
          uint8_t shr = decodeSeatHeatNibble(buf[0] & 0x0F);
          if (shl != stSeatHeatL || shr != stSeatHeatR) {
            stSeatHeatL = shl;
            stSeatHeatR = shr;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;

      // Klima / HVAC (0x51)
      case 0x0EF95251:
        if (len >= 6) {
          uint8_t rawFan = buf[0] & 0x0F;
          uint8_t fan = (rawFan == 0x0F) ? 0 : rawFan;
          uint16_t tL10 = ((uint16_t)buf[1] * 10) / 4; // B1 / 4.0 °C i tiendedele
          uint16_t tR10 = ((uint16_t)buf[2] * 10) / 4;
          uint8_t mode = buf[3];
          uint8_t ac = buf[4] & 0xF0;
          bool rec = (buf[4] & 0x0C) == 0x08;
          bool rdef = (buf[4] & 0x01) != 0;
          bool sync = (buf[5] & 0x40) != 0;

          if (fan != stClimFan || tL10 != stClimTempL10 || tR10 != stClimTempR10 ||
              mode != stClimMode || ac != stClimAc || rec != stClimRecirc ||
              rdef != stClimRearDef || sync != stClimSync) {
            stClimFan = fan;
            stClimTempL10 = tL10;
            stClimTempR10 = tR10;
            stClimMode = mode;
            stClimAc = ac;
            stClimRecirc = rec;
            stClimRearDef = rdef;
            stClimSync = sync;
            statusDirty = true;
          }
          seenAnyStatusFrame = true;
        }
        break;
    }
  }
}

void sendStatusUdp() {
  bool doorFl = bcanSeenDoorsL ? stDoorFl : stFcanDoorFl;
  char msg[384];
  snprintf(msg, sizeof(msg),
           "FCAN:BL=%d;BR=%d;WIP=%u;LGT=%u;CLU=%u;BRK=%d;BRKP=%u;EPB=%d;EPBS=%u;REV=%d;"
           "FL=%d;FR=%d;RL=%d;RR=%d;TR=%d;HD=%d;"
           "FFOG=%d;RFOG=%d;SHL=%u;SHR=%u;ODO=%lu;TRPA=%lu;"
           "RNG=%d;AVG10=%u;AVGU=%u;DAVG10=%u;PAVG10=%u;DRVU=%u;"
           "CFAN=%u;CTL=%u;CTR=%u;CMOD=%u;CAC=%u;CREC=%d;CDEF=%d;CSYN=%d",
           stBlinkLeft ? 1 : 0,
           stBlinkRight ? 1 : 0,
           stWiperMode,
           stLightMode,
           stClutchPct,
           stBrakeOn ? 1 : 0,
           stBrakePress,
           stEpbOn ? 1 : 0,
           stEpbState,
           stReverse ? 1 : 0,
           doorFl ? 1 : 0,
           stDoorFr ? 1 : 0,
           stDoorRl ? 1 : 0,
           stDoorRr ? 1 : 0,
           stDoorTrunk ? 1 : 0,
           stDoorHood ? 1 : 0,
           stFogFront ? 1 : 0,
           stFogRear ? 1 : 0,
           stSeatHeatL,
           stSeatHeatR,
           (unsigned long)stOdoKm,
           (unsigned long)stTripA10,
           (int)stRangeKm,
           stTripAvg10,
           stTripAvgUnit,
           stDriveAvg10,
           stPrevAvg10,
           stDriveAvgUnit,
           stClimFan,
           stClimTempL10,
           stClimTempR10,
           stClimMode,
           stClimAc,
           stClimRecirc ? 1 : 0,
           stClimRearDef ? 1 : 0,
           stClimSync ? 1 : 0);
  sendUdpMessage(msg);
}

void handleUdpCommands() {
  int packetSize = udp.parsePacket();
  if (packetSize <= 0) return;

  char cmd[48];
  int len = udp.read(cmd, sizeof(cmd) - 1);
  if (len <= 0) return;
  cmd[len] = '\0';

  if (strncmp(cmd, "UDS_READ:", 9) == 0) {
    uint8_t addr = (uint8_t)strtol(cmd + 9, NULL, 16);
    char prog[64];
    snprintf(prog, sizeof(prog), "SCAN_PROG:1/1:Scanner modul 0x%02X...", addr);
    sendUdpMessage(prog);

    String res = readUdsDtcsFromEcu(addr);
    char msg[256];
    snprintf(msg, sizeof(msg), "UDS_RES:%02X:%s", addr, res.c_str());
    sendUdpMessage(msg);
    sendUdpMessage("SCAN_DONE");

  } else if (strncmp(cmd, "UDS_CLEAR:", 10) == 0) {
    uint8_t addr = (uint8_t)strtol(cmd + 10, NULL, 16);
    bool ok = clearUdsDtcsOnEcu(addr);
    char msg[64];
    snprintf(msg, sizeof(msg), "UDS_CLR:%02X:%s", addr, ok ? "OK" : "FEJL");
    sendUdpMessage(msg);

  } else if (strncmp(cmd, "UDS_SCAN_ALL", 12) == 0) {
    for (int i = 0; i < ECU_COUNT; i++) {
      char prog[96];
      snprintf(prog, sizeof(prog), "SCAN_PROG:%d/%d:%s", i + 1, ECU_COUNT, ECU_LIST[i].name);
      sendUdpMessage(prog);
      delay(30);

      String res = readUdsDtcsFromEcu(ECU_LIST[i].addr);
      char msg[256];
      snprintf(msg, sizeof(msg), "UDS_RES:%02X:%s", ECU_LIST[i].addr, res.c_str());
      sendUdpMessage(msg);
      delay(40);
    }
    sendUdpMessage("SCAN_DONE");
  }
}

void checkCanHealth() {
  if (!fcanReady) return;
  twai_status_info_t st;
  if (twai_get_status_info(&st) == ESP_OK) {
    if (st.state == TWAI_STATE_BUS_OFF) twai_initiate_recovery();
    else if (st.state == TWAI_STATE_STOPPED) twai_start();
  }
}

void setup() {
  Serial.begin(115200);
  delay(200);

  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  udp.begin(UDP_PORT);
  Serial.print("Wi-Fi AP HRV_DASH startet. IP: ");
  Serial.println(WiFi.softAPIP());

  // 1. Init F-CAN (500 kbps TWAI, Normal mode pga. OBD/UDS)
  twai_general_config_t g_config = TWAI_GENERAL_CONFIG_DEFAULT(CAN_TX_PIN, CAN_RX_PIN, TWAI_MODE_NORMAL);
  g_config.rx_queue_len = 64;
  g_config.tx_queue_len = 16;
  twai_timing_config_t t_config = TWAI_TIMING_CONFIG_500KBITS();
  twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();

  if (twai_driver_install(&g_config, &t_config, &f_config) == ESP_OK &&
      twai_start() == ESP_OK) {
    fcanReady = true;
    Serial.println("F-CAN TWAI init OK (500 kbps, Normal)");
  } else {
    Serial.println("F-CAN TWAI init FEJLEDE!");
  }

  // 2. Init B-CAN (125 kbps MCP2515 på VSPI, Listen-Only!)
  SPI.begin(18, 19, 23, BCAN_CS_PIN);
  if (CAN0.begin(MCP_ANY, BCAN_SPEED, BCAN_CLOCK) == CAN_OK) {
    CAN0.setMode(MCP_LISTENONLY);
    bcanReady = true;
    Serial.println("B-CAN MCP2515 init OK (125 kbps, Listen-Only)");
  } else {
    Serial.println("B-CAN MCP2515 init FEJLEDE! (fortsaetter med F-CAN)");
  }
}

void loop() {
  uint32_t now = millis();

  handleUdpCommands();
  readFcanMessages();
  readBcanMessages();

  // Hurtig OBD-II polling: RPM, hastighed og MAF prioriteres
  if (now - lastPollMs >= 35) {
    lastPollMs = now;
    switch (pollStep) {
      case 0: sendObd29Mode01(0x0C); break; // RPM
      case 1: sendObd29Mode01(0x0D); break; // Hastighed
      case 2: sendObd29Mode01(0x10); break; // MAF
      case 3: sendObd29Mode01(0x0C); break; // RPM
      default:
        sendObd29Mode01(EXTRA_PIDS[extraIndex]);
        extraIndex = (extraIndex + 1) % EXTRA_COUNT;
        break;
    }
    pollStep = (pollStep + 1) % 5;
  }

  bool hasClients = (WiFi.softAPgetStationNum() > 0);

  // Send OBD live-sensorer hvert 60 ms
  if (now - lastUdpObdMs >= 60) {
    lastUdpObdMs = now;
    if (hasClients) {
      float boostBar = (mapKpa - baroKpa) / 100.0f;
      char buf[128];
      snprintf(buf, sizeof(buf),
               "%d,%d,%.1f,%d,%d,%d,%.1f,%d,%.2f,%.0f,%d,%d,%.1f,%.1f",
               engineRpm, coolantTemp, batteryVolt,
               engineLoad, vehicleSpeed, intakeTemp, mafRate,
               throttlePos, boostBar, railBar, catTemp,
               egrPos, stftPct, ltftPct);
      sendUdpMessage(buf);
    }
  }

  // Send F-CAN + B-CAN status hvert 100 ms — eller straks ved ændring (maks. hvert 40 ms)
  if (seenAnyStatusFrame && hasClients &&
      ((statusDirty && (now - lastUdpStatusMs >= 40)) || (now - lastUdpStatusMs >= 100))) {
    lastUdpStatusMs = now;
    statusDirty = false;
    sendStatusUdp();
  }

  if (now - lastHealthMs >= 1000) {
    lastHealthMs = now;
    checkCanHealth();
  }
}
