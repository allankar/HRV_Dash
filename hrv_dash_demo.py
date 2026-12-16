#!/usr/bin/env python3
"""
HR-V Dash 1:1 Simulator & Test-Kontrolpanel (PyQt6)
---------------------------------------------------
Gengiver Honda Connect 800x480 Android-appen 1:1 (alle 5 faner + Live-Graf + MENU/TILBAGE)
sammen med et separat test-knappe vindue til hurtigt at teste og designe UI på PC uden
at uploade APK til radioen hele tiden.

Kør med:
    python3 hrv_dash_demo.py
"""

from __future__ import annotations

import locale
import math
import os
import socket
import sys
import time
from collections import deque
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


PROJECT_DIR = Path(__file__).resolve().parent
DRAWABLE_DIR = PROJECT_DIR / "app" / "src" / "main" / "res" / "drawable"

PETROL_GRAMS_AIR_PER_LITER = 10951.5
HIGH_TEMP_THRESHOLD = 105.0

SENSOR_NAMES = [
    "RPM", "Kølevand", "Batteri", "Belastning", "Hastighed",
    "Indsugning", "Luft (MAF)", "Gasspjæld", "Tryk (MAP)",
    "Rail-tryk", "Katalysator", "EGR-ventil", "Fuel Trim (Kort)", "Fuel Trim (Lang)",
    "Bremsetryk", "Ratvinkel",
]
SENSOR_UNITS = [
    "o/min", "°C", "V", "%", "km/t",
    "°C", "g/s", "%", "bar",
    "bar", "°C", "%", "%", "%",
    "bar", "°",
]

MAIN_OPTION_NAMES = [
    "RPM (o/min)", "Kølevand (°C)", "Batteri (V)", "Belastning (%)", "Hastighed (km/t)",
    "Indsugning (°C)", "Luft / MAF (g/s)", "Gasspjæld (%)", "Tryk / MAP (bar)",
    "Rail-tryk (bar)", "Katalysator (°C)", "EGR-ventil (%)", "Fuel Trim Kort (%)",
    "Fuel Trim Lang (%)", "Aktuel forbrug (km/L)", "Gns. forbrug (km/L)",
]
MAIN_OPTION_LABELS = [
    "RPM", "TEMP (°C)", "VOLT (V)", "BELAST. (%)", "KM/T",
    "INDSUG. (°C)", "MAF (g/s)", "GAS (%)", "MAP (bar)",
    "RAIL (bar)", "KAT. (°C)", "EGR (%)", "STFT (%)",
    "LTFT (%)", "AKTUEL (km/L)", "GNS. (km/L)",
]

MODULE_NAMES = [
    "Motorstyring (ECM/PCM)",
    "ABS / VSA / Bremser",
    "Servostyring (EPS)",
    "Airbag (SRS)",
    "Instrumentbord (Gauge)",
    "Modul 0xB1 (EPB/Assist)",
    "Modul 0xB4 (Radar/CTBA)",
]
MODULE_ADDRS = ["10", "29", "30", "53", "60", "B1", "B4"]


# ==============================================================================
# Flersprogs- og enhedssystem (1:1 med AppLocale.java — alle 27 Honda Connect sprog + AUTO)
# ==============================================================================

class AppLocale:
    LANG_AUTO = "auto"

    LANG_CODES = [
        "auto",
        "da", "en", "de", "sv", "nb", "nl", "fr", "es", "it", "pt",
        "pl", "fi", "cs", "sk", "hu", "ro", "hr", "sl", "sr", "bg",
        "el", "tr", "ru", "lt", "lv", "ar", "iw",
    ]

    LANG_LABELS = [
        "AUTO (Radio)",
        "Dansk", "English", "Deutsch", "Svenska", "Norsk", "Nederlands",
        "Français", "Español", "Italiano", "Português", "Polski", "Suomi",
        "Čeština", "Slovenčina", "Magyar", "Română", "Hrvatski", "Slovenščina",
        "Srpski", "Български", "Ελληνικά", "Türkçe", "Русский", "Lietuvių",
        "Latviešu", "العربية", "עברית",
    ]

    DIST_AUTO = "auto"
    DIST_KM = "km"
    DIST_MI = "mi"

    FUEL_AUTO = "auto"
    FUEL_KML = "kml"
    FUEL_L100 = "l100"
    FUEL_MPG_UK = "mpg_uk"
    FUEL_MPG_US = "mpg_us"

    KM_TO_MI = 0.621371
    KML_TO_MPG_UK = 2.82481
    KML_TO_MPG_US = 2.35215

    K_TAB_CAR = 0
    K_TAB_SENSORS = 1
    K_TAB_FUEL = 2
    K_SETTINGS = 3
    K_BACK = 4
    K_SET_SUB = 5
    K_SET_SOURCE = 6
    K_SET_THEME = 7
    K_SET_LANG = 8
    K_SET_UNITS = 9
    K_SET_FUEL_CORR = 10
    K_SET_SYSTEM = 11
    K_AUTO_START = 12
    K_ON = 13
    K_OFF = 14
    K_RESET_TRIP = 15
    K_TAP_RESET = 16
    K_SPEED = 17
    K_RPM = 18
    K_COOLANT = 19
    K_BATTERY = 20
    K_LOAD = 21
    K_INTAKE = 22
    K_MAF = 23
    K_THROTTLE = 24
    K_MAP = 25
    K_RAIL = 26
    K_CATALYST = 27
    K_EGR = 28
    K_STFT = 29
    K_LTFT = 30
    K_BRAKE_PRESS = 31
    K_STEER_ANGLE = 32
    K_INSTANT = 33
    K_AVG = 34
    K_RANGE = 35
    K_RANGE_SHORT = 36
    K_TRIP_A = 37
    K_TOTAL_KM = 38
    K_THIS_DRIVE = 39
    K_PREV_DRIVE = 40
    K_USED = 41
    K_FLOW = 42
    K_WAITING = 43
    K_IDLE = 44
    K_ECO_OPT = 45
    K_HIGH_CONS = 46
    K_NORMAL_DRV = 47
    K_DRIVE_CALC = 48
    K_LIVE_CURVE = 49
    K_CORR = 50
    K_OBD_TITLE = 51
    K_OBD_SCAN_ALL = 52
    K_OBD_READ = 53
    K_OBD_CLEAR = 54
    K_OBD_READY = 55
    K_OBD_ALL_OK = 56
    K_OBD_FAULTS = 57
    K_DOOR_OPEN = 58
    K_DOORS_CLOSED = 59
    K_LIGHTS_OFF = 60
    K_LIGHTS_POS = 61
    K_LIGHTS_LOW = 62
    K_LIGHTS_HIGH = 63
    K_REVERSE = 64
    K_EPB = 65
    K_BRAKE = 66
    K_FOG_FRONT = 67
    K_FOG_REAR = 68
    K_REAR_DEF = 69
    K_CLIMATE = 70
    K_SEAT_L = 71
    K_SEAT_R = 72
    K_OPEN = 73
    K_CLOSED = 74
    K_MIN_LBL = 75
    K_AVG_LBL = 76
    K_MAX_LBL = 77
    K_DIST_UNIT_LBL = 78
    K_FUEL_UNIT_LBL = 79
    K_SRC_ESP_INFO = 80
    K_SRC_INT_INFO = 81
    K_FUEL_HINT_ESP = 82
    K_FUEL_HINT_INT = 83
    K_CHOOSE_LANG = 84
    K_TRIP_RESET_TOAST = 85
    K_COUNT = 86

    EN = [
        "CAR STATUS", "SENSORS", "FUEL", "SETTINGS", "‹ BACK",
        "CAN-BUS · THEME · LANGUAGE · UNITS", "CAN-BUS HARDWARE (SOURCE)", "COCKPIT THEME",
        "LANGUAGE", "UNITS (AUTO / MANUAL)", "FUEL CORRECTION (MAF)", "SYSTEM & TRIP",
        "AUTO-START", "ON", "OFF", "RESET TRIP", "TAP TO RESET",
        "SPEED", "ENGINE · RPM", "COOLANT", "BATTERY", "LOAD", "INTAKE", "AIR · MAF",
        "THROTTLE", "PRESS · MAP", "RAIL PRESS", "CATALYST", "EGR VALVE", "STFT", "LTFT",
        "BRAKE PRESS", "STEER ANGLE",
        "CURRENT", "AVG.", "RANGE", "RANGE", "TRIP A", "TOTAL",
        "THIS DRIVE", "PREV DRIVE", "USED", "FLOW",
        "WAITING DATA", "IDLE", "ECO · OPTIMAL", "HIGH FUEL", "NORMAL DRIVE",
        "DRIVE TO CALCULATE", "LIVE FUEL CURVE", "CORR",
        "OBD · DIAGNOSTICS", "SCAN ALL 7", "READ MOD", "CLEAR DTC", "READY TO SCAN",
        "ALL 7 OK", "FAULTS FOUND",
        "DOOR OPEN!", "DOORS CLOSED", "LIGHTS OFF", "POS LIGHTS", "LOW BEAM", "HIGH BEAM",
        "REVERSE (R)", "EPB ON", "BRAKE", "FRONT FOG", "REAR FOG", "REAR DEF",
        "CLIMATE", "SEAT L", "SEAT R", "OPEN", "CLOSED",
        "MIN", "AVG", "MAX", "DIST:", "FUEL:",
        "Active: ESP32 UDP (4210) · Internal CAN off (0%)",
        "Active: Internal Radio CAN · Wi-Fi/UDP off (0%)",
        "ESP32 mode only (e.g. -6% for E10)",
        "Disabled in Internal CAN (uses B-CAN data)",
        "Select language", "Trip reset",
    ]

    DA = [
        "BIL STATUS", "SENSORER", "FORBRUG", "INDSTILLINGER", "‹ TILBAGE",
        "CAN-BUS · TEMA · SPROG · ENHEDER", "CAN-BUS HARDWARE (DATAKILDE)", "COCKPIT-TEMA",
        "SPROG / LANGUAGE", "ENHEDER (AUTO / MANUEL)", "FORBRUGSKORREKTION (MAF)", "SYSTEM & TRIP",
        "AUTO-START", "TIL", "FRA", "NULSTIL TRIP", "TRYK FOR RESET",
        "HASTIGHED", "MOTOR · RPM", "KØLEVAND", "BATTERI", "BELASTNING", "INDSUGNING", "LUFT · MAF",
        "GASSPJÆLD", "TRYK · MAP", "RAIL-TRYK", "KATALYSATOR", "EGR-VENTIL", "FUEL TRIM · KORT", "FUEL TRIM · LANG",
        "BREMSETRYK", "RATVINKEL",
        "AKTUEL", "GNS.", "RÆKKEVIDDE", "RÆKKEV.", "TRIP A", "TOTAL",
        "DENNE TUR", "FORRIGE TUR", "FORBRUGT", "FLOW",
        "AFVENTER DATA", "TOMGANG", "ECO · OPTIMAL", "HØJT FORBRUG", "NORMAL KØRSEL",
        "KØR FOR AT BEREGNE", "LIVE FORBRUGSKURVE", "KORR",
        "OBD · SYSTEMDIAGNOSE", "SCAN ALLE 7", "LÆS MODUL", "SLET FEJL", "KLAR TIL SCANNING",
        "ALLE 7 OK", "FEJL FUNDET",
        "DØR ÅBEN!", "DØRE LUKKET", "LYS SLUKKET", "POSITIONSLYS", "NÆRLYS", "FJERNLYS",
        "BAKGEAR (R)", "P-BREMSE", "BREMSE", "TÅGE FOR", "TÅGE BAG", "ELBAGRUDE",
        "KLIMA", "SÆDE V", "SÆDE H", "ÅBEN", "LUKKET",
        "MIN", "GNS", "MAX", "AFST:", "FORB:",
        "Aktiv: ESP32 UDP (4210) · Intern CAN slukket (0%)",
        "Aktiv: Intern Radio CAN · Wi-Fi/UDP slukket (0%)",
        "Kun i ESP32-tilstand (f.eks. -6% ved E10)",
        "Deaktiveret i Intern CAN (bruger bilens B-CAN)",
        "Vælg sprog", "Trip nulstillet",
    ]

    @classmethod
    def _make(cls, *overrides: str) -> list[str]:
        arr = list(cls.EN)
        for i, val in enumerate(overrides[: cls.K_COUNT]):
            if val:
                arr[i] = val
        return arr

    DICT: dict[str, list[str]] = {}
    _lang_setting: str = "auto"
    _resolved_lang: str = "da"
    _active: list[str] = DA
    _dist_setting: str = "auto"
    _fuel_setting: str = "auto"
    _car_dist_miles: bool = False
    _has_car_dist_unit: bool = False
    _car_fuel_unit: int = -1  # -1=ukendt, 0=km/L, 1=MPG_US, 2=MPG_UK, 3=L/100km

    @classmethod
    def _init_dict(cls) -> None:
        if cls.DICT:
            return
        m = cls._make
        cls.DICT = {
            "en": cls.EN,
            "da": cls.DA,
            "de": m(
                "FAHRZEUG", "SENSOREN", "VERBRAUCH", "EINSTELLUNGEN", "‹ ZURÜCK",
                "CAN-BUS · DESIGN · SPRACHE · EINHEITEN", "CAN-BUS HARDWARE (QUELLE)", "COCKPIT-DESIGN",
                "SPRACHE", "EINHEITEN (AUTO / MANUELL)", "VERBRAUCHSKORREKTUR", "SYSTEM & TRIP",
                "AUTO-START", "EIN", "AUS", "TRIP RESET", "TIPPEN ZUM RESET",
                "TEMPO", "MOTOR · U/MIN", "KÜHLWASSER", "BATTERIE", "LAST", "ANSAUGTEMP", "LUFT · MAF",
                "DROSSEL", "DRUCK · MAP", "RAIL-DRUCK", "KATALYSATOR", "AGR-VENTIL", "STFT", "LTFT",
                "BREMSDRUCK", "LENKWINKEL",
                "AKTUELL", "Ø", "REICHWEITE", "REICHW.", "TRIP A", "GESAMT",
                "DIESE FAHRT", "LETZTE FAHRT", "VERBR.", "FLUSS",
                "WARTE AUF DATEN", "LEERLAUF", "ECO · OPTIMAL", "HOHER VERBR.", "NORMALE FAHRT",
                "FAHREN ZUM BERECHNEN", "LIVE VERBRAUCHSKURVE", "KORR",
                "OBD · DIAGNOSE", "ALLE 7 SCANNEN", "MODUL LESEN", "FEHLER LÖSCH.", "BEREIT ZUM SCAN",
                "ALLE 7 OK", "FEHLER GEFUNDEN",
                "TÜR OFFEN!", "TÜREN ZU", "LICHT AUS", "STANDLICHT", "ABBLENDLICHT", "FERNLICHT",
                "RÜCKWÄRTS (R)", "EPB EIN", "BREMSE", "NEBEL VORNE", "NEBEL HINTEN", "HECKSCHEIBE",
                "KLIMA", "SITZ L", "SITZ R", "OFFEN", "ZU",
                "MIN", "Ø", "MAX", "DIST:", "VERB:",
                "Aktiv: ESP32 UDP (4210) · Interner CAN aus (0%)",
                "Aktiv: Interner Radio CAN · WLAN/UDP aus (0%)",
                "Nur im ESP32-Modus (z.B. -6% bei E10)",
                "Im internen CAN inaktiv (nutzt B-CAN Daten)",
                "Sprache wählen", "Trip zurückgesetzt",
            ),
            "sv": m(
                "BILSTATUS", "SENSORER", "FÖRBRUKNING", "INSTÄLLNINGAR", "‹ TILLBAKA",
                "CAN-BUS · TEMA · SPRÅK · ENHETER", "CAN-BUS HÅRDVARA (KÄLLA)", "COCKPIT-TEMA",
                "SPRÅK", "ENHETER (AUTO / MANUELL)", "FÖRBRUKNINGSKORR (MAF)", "SYSTEM & TRIP",
                "AUTO-START", "PÅ", "AV", "NOLLSTÄLL TRIP", "TRYCK FÖR RESET",
                "HASTIGHET", "MOTOR · RPM", "KYLVÄTSKA", "BATTERI", "BELASTNING", "INSUG", "LUFT · MAF",
                "GASSPIÄLL", "TRYCK · MAP", "RAIL-TRYCK", "KATALYSATOR", "EGR-VENTIL", "STFT", "LTFT",
                "BROMSTRYCK", "RATTVINKEL",
                "AKTUELL", "SNITT", "RÄCKVIDD", "RÄCKV.", "TRIP A", "TOTALT",
                "DENNA TUR", "FÖRRA TUREN", "FÖRBR.", "FLÖDE",
                "VÄNTAR DATA", "TOMGÅNG", "ECO · OPTIMAL", "HÖG FÖRBR.", "NORMAL KÖRNING",
                "KÖR FÖR ATT BERÄKNA", "LIVE FÖRBRUKNINGSKURVA", "KORR",
                "OBD · DIAGNOS", "SKANNA ALLA 7", "LÄS MODUL", "RADERA FEL", "REDO ATT SKANNA",
                "ALLA 7 OK", "FEL HITTADE",
                "DÖRR ÖPPEN!", "DÖRRAR STÄNGDA", "LJUS AV", "POS-LJUS", "HALVLJUS", "HELLJUS",
                "BACKVÄXEL (R)", "P-BROMS", "BROMS", "DIM FRAM", "DIM BAK", "BAKRUTEVÄRME",
                "KLIMAT", "SÄTE V", "SÄTE H", "ÖPPEN", "STÄNGD",
                "MIN", "SNITT", "MAX", "AVST:", "FÖRB:",
                "Aktiv: ESP32 UDP (4210) · Intern CAN av (0%)",
                "Aktiv: Intern Radio CAN · Wi-Fi/UDP av (0%)",
                "Endast i ESP32-läge (t.ex. -6% vid E10)",
                "Inaktiv i Intern CAN (använder B-CAN)",
                "Välj språk", "Trip nollställd",
            ),
            "nb": m(
                "BILSTATUS", "SENSORER", "FORBRUK", "INNSTILLINGER", "‹ TILBAKE",
                "CAN-BUS · TEMA · SPRÅK · ENHETER", "CAN-BUS MASKINVARE", "COCKPIT-TEMA",
                "SPRÅK", "ENHETER (AUTO / MANUELL)", "FORBRUKSKORREKSJON", "SYSTEM & TRIP",
                "AUTO-START", "PÅ", "AV", "NULLSTILL TRIP", "TRYKK FOR RESET",
                "HASTIGHET", "MOTOR · RPM", "KJØLEVÆSKE", "BATTERI", "BELASTNING", "INNSUG", "LUFT · MAF",
                "GASSPJELD", "TRYKK · MAP", "RAIL-TRYKK", "KATALYSATOR", "EGR-VENTIL", "STFT", "LTFT",
                "BREMSETRYKK", "RATTVINKEL",
                "AKTUELL", "SNITT", "REKKEVIDDE", "REKKEV.", "TRIP A", "TOTALT",
                "DENNE TUREN", "FORRIGE TUR", "BRUKT", "FLYT",
                "VENTER DATA", "TOMGANG", "ECO · OPTIMAL", "HØYT FORBRUK", "NORMAL KJØRING",
                "KJØR FOR Å BEREGNE", "LIVE FORBRUKSKURVE", "KORR",
                "OBD · DIAGNOSE", "SKANN ALLE 7", "LES MODUL", "SLETT FEIL", "KLAR TIL SKANN",
                "ALLE 7 OK", "FEIL FUNNET",
                "DØR ÅPEN!", "DØRER LUKKET", "LYS AV", "PARKLYS", "NÆRLYS", "FJERNLYS",
                "REVERS (R)", "P-BREMS", "BREMS", "TÅKE FORAN", "TÅKE BAK", "BAKRUTEVARME",
                "KLIMA", "SETE V", "SETE H", "ÅPEN", "LUKKET",
                "MIN", "SNITT", "MAX", "AVST:", "FORB:",
                "Aktiv: ESP32 UDP (4210) · Intern CAN av (0%)",
                "Aktiv: Intern Radio CAN · Wi-Fi/UDP av (0%)",
                "Kun i ESP32-modus (f.eks. -6% ved E10)",
                "Deaktivert i Intern CAN (bruker B-CAN)",
                "Velg språk", "Trip nullstilt",
            ),
            "nl": m(
                "AUTOSTATUS", "SENSOREN", "VERBRUIK", "INSTELLINGEN", "‹ TERUG",
                "CAN-BUS · THEMA · TAAL · EENHEDEN", "CAN-BUS HARDWARE (BRON)", "COCKPIT-THEMA",
                "TAAL", "EENHEDEN (AUTO / HANDMATIG)", "VERBRUIKSCORRECTIE", "SYSTEEM & TRIP",
                "AUTO-START", "AAN", "UIT", "RESET TRIP", "TIK VOOR RESET",
                "SNELHEID", "MOTOR · TPM", "KOELWATER", "ACCU", "BELASTING", "INLAAT", "LUCHT · MAF",
                "GASKLEP", "DRUK · MAP", "RAIL-DRUK", "KATALYSATOR", "EGR-KLEP", "STFT", "LTFT",
                "REMDRUK", "STUURHOEK",
                "ACTUEEL", "GEM.", "ACTIERADIUS", "BEREIK", "TRIP A", "TOTAAL",
                "DEZE RIT", "VORIGE RIT", "VERBR.", "FLOW",
                "WACHT OP DATA", "STATIONAIR", "ECO · OPTIMAAL", "HOOG VERBRUIK", "NORMALE RIT",
                "RIJD OM TE BEREKENEN", "LIVE VERBRUIKSCURVE", "CORR",
                "OBD · DIAGNOSE", "SCAN ALLE 7", "LEES MOD", "WIS FOUTEN", "KLAAR VOOR SCAN",
                "ALLE 7 OK", "FOUTEN GEVONDEN",
                "DEUR OPEN!", "DEUREN DICHT", "LICHT UIT", "STADSLICHT", "DIMLICHT", "GROOTLICHT",
                "ACHTERUIT (R)", "EPB AAN", "REM", "MIST VOOR", "MIST ACHTER", "ACHTERRUIT",
                "KLIMAAT", "STOEL L", "STOEL R", "OPEN", "DICHT",
                "MIN", "GEM", "MAX", "AFST:", "VERB:",
                "Actief: ESP32 UDP (4210) · Interne CAN uit (0%)",
                "Actief: Interne Radio CAN · Wi-Fi/UDP uit (0%)",
                "Alleen in ESP32-modus (bijv. -6% voor E10)",
                "Uitgeschakeld in Interne CAN (gebruikt B-CAN)",
                "Kies taal", "Trip gereset",
            ),
            "fr": m(
                "ÉTAT AUTO", "CAPTEURS", "CONSO", "PARAMÈTRES", "‹ RETOUR",
                "CAN-BUS · THÈME · LANGUE · UNITÉS", "MATÉRIEL CAN-BUS (SOURCE)", "THÈME COCKPIT",
                "LANGUE", "UNITÉS (AUTO / MANUEL)", "CORRECTION CONSO", "SYSTÈME & TRAJET",
                "AUTO-START", "ON", "OFF", "RAZ TRAJET", "APPUYER RAZ",
                "VITESSE", "MOTEUR · TR/M", "LIQ. REFR.", "BATTERIE", "CHARGE", "ADMISSION", "AIR · MAF",
                "PAPILLON", "PRESS · MAP", "PRESS RAIL", "CATALYSEUR", "VANNE EGR", "STFT", "LTFT",
                "PRESS FREIN", "ANGLE VOLANT",
                "INSTANT.", "MOY.", "AUTONOMIE", "AUTON.", "TRIP A", "TOTAL",
                "CE TRAJET", "TRAJET PRÉC", "UTILISÉ", "DÉBIT",
                "ATTENTE DONNÉES", "RALENTI", "ÉCO · OPTIMAL", "CONSO ÉLEVÉE", "CONDUITE NORM.",
                "ROULEZ POUR CALCULER", "COURBE CONSO LIVE", "CORR",
                "OBD · DIAGNOSTIC", "SCANNER LES 7", "LIRE MOD", "EFFACER", "PRÊT AU SCAN",
                "LES 7 OK", "DÉFAUTS TROUVÉS",
                "PORTE OUVERTE!", "PORTES FERMÉES", "FEUX ÉTEINTS", "VEILLEUSES", "CROISEMENT", "FEUX ROUTE",
                "MARCHE ARR (R)", "FREIN P", "FREIN", "ANTIBR. AV", "ANTIBR. AR", "DÉGIVRAGE",
                "CLIM", "SIÈGE G", "SIÈGE D", "OUVERT", "FERMÉ",
                "MIN", "MOY", "MAX", "DIST:", "CONS:",
                "Actif : ESP32 UDP (4210) · CAN interne off (0%)",
                "Actif : CAN Radio interne · Wi-Fi/UDP off (0%)",
                "Mode ESP32 uniquement (ex. -6% pour E10)",
                "Désactivé en CAN interne (données B-CAN)",
                "Choisir la langue", "Trajet réinitialisé",
            ),
            "es": m(
                "ESTADO", "SENSORES", "CONSUMO", "AJUSTES", "‹ VOLVER",
                "CAN-BUS · TEMA · IDIOMA · UNIDADES", "HARDWARE CAN-BUS (FUENTE)", "TEMA COCKPIT",
                "IDIOMA", "UNIDADES (AUTO / MANUAL)", "CORRECCIÓN CONSUMO", "SISTEMA Y VIAJE",
                "AUTO-INICIO", "ON", "OFF", "REINIC. TRIP", "TOCAR REINIC.",
                "VELOCIDAD", "MOTOR · RPM", "REFRIG.", "BATERÍA", "CARGA", "ADMISIÓN", "AIRE · MAF",
                "ACELERADOR", "PRES · MAP", "PRES RAIL", "CATALIZ.", "VÁLV. EGR", "STFT", "LTFT",
                "PRES FRENO", "ÁNG. VOLANTE",
                "ACTUAL", "MEDIA", "AUTONOMÍA", "AUTON.", "TRIP A", "TOTAL",
                "ESTE VIAJE", "VIAJE ANT.", "USADO", "FLUJO",
                "ESPERANDO DATOS", "RALENTÍ", "ECO · ÓPTIMO", "ALTO CONSUMO", "CONDUCCIÓN NORM.",
                "CONDUZCA PARA CALCULAR", "CURVA DE CONSUMO", "CORR",
                "OBD · DIAGNÓSTICO", "ESCANEAR 7", "LEER MÓD", "BORRAR", "LISTO PARA ESCANEAR",
                "LOS 7 OK", "FALLOS HALLADOS",
                "¡PUERTA ABIERTA!", "PUERTAS CERR.", "LUCES OFF", "POSICIÓN", "CORTAS", "LARGAS",
                "MARCHA ATRÁS", "FRENO EPB", "FRENO", "NIEBLA DEL", "NIEBLA TRAS", "LUNETA TÉRM",
                "CLIMA", "ASIENTO I", "ASIENTO D", "ABIERTO", "CERRADO",
                "MÍN", "MED", "MÁX", "DIST:", "CONS:",
                "Activo: ESP32 UDP (4210) · CAN interno off (0%)",
                "Activo: CAN Radio interno · Wi-Fi/UDP off (0%)",
                "Solo modo ESP32 (ej. -6% con E10)",
                "Desactivado en CAN interno (usa B-CAN)",
                "Seleccionar idioma", "Viaje reiniciado",
            ),
            "it": m(
                "STATO AUTO", "SENSORI", "CONSUMI", "IMPOSTAZIONI", "‹ INDIETRO",
                "CAN-BUS · TEMA · LINGUA · UNITÀ", "HARDWARE CAN-BUS (FONTE)", "TEMA COCKPIT",
                "LINGUA", "UNITÀ (AUTO / MANUALE)", "CORREZIONE CONSUMI", "SISTEMA E TRIP",
                "AUTO-AVVIO", "ON", "OFF", "AZZERA TRIP", "TOCCA AZZERA",
                "VELOCITÀ", "MOTORE · GIRI", "LIQ. REFR.", "BATTERIA", "CARICO", "ASPIRAZ.", "ARIA · MAF",
                "FARFALLA", "PRESS · MAP", "PRESS RAIL", "CATALIZZ.", "VALV. EGR", "STFT", "LTFT",
                "PRESS FRENO", "ANG. STERZO",
                "ISTANT.", "MEDIA", "AUTONOMIA", "AUTON.", "TRIP A", "TOTALE",
                "QUESTO VIAGG.", "VIAGG. PREC.", "USATO", "FLUSSO",
                "IN ATTESA DATI", "MINIMO", "ECO · OTTIMO", "ALTO CONSUMO", "GUIDA NORMALE",
                "GUIDA PER CALCOLARE", "CURVA CONSUMO LIVE", "CORR",
                "OBD · DIAGNOSI", "SCANSIONA 7", "LEGGI MOD", "CANCELLA", "PRONTO PER SCANSIONE",
                "TUTTI 7 OK", "ERRORI TROVATI",
                "PORTA APERTA!", "PORTE CHIUSE", "LUCI OFF", "POSIZIONE", "ANABBAGL.", "ABBAGL.",
                "RETROMARCIA", "FRENO EPB", "FRENO", "FEND. ANT", "FEND. POST", "LUNOTTO",
                "CLIMA", "SEDILE SX", "SEDILE DX", "APERTO", "CHIUSO",
                "MIN", "MED", "MAX", "DIST:", "CONS:",
                "Attivo: ESP32 UDP (4210) · CAN interno off (0%)",
                "Attivo: CAN Radio interno · Wi-Fi/UDP off (0%)",
                "Solo modalità ESP32 (es. -6% per E10)",
                "Disattivo in CAN interno (usa dati B-CAN)",
                "Seleziona lingua", "Trip azzerato",
            ),
            "pt": m(
                "ESTADO", "SENSORES", "CONSUMO", "DEFINIÇÕES", "‹ VOLTAR",
                "CAN-BUS · TEMA · IDIOMA · UNIDADES", "HARDWARE CAN-BUS (FONTE)", "TEMA COCKPIT",
                "IDIOMA", "UNIDADES (AUTO / MANUAL)", "CORREÇÃO CONSUMO", "SISTEMA E TRIP",
                "AUTO-INÍCIO", "ON", "OFF", "REINIC. TRIP", "TOCAR REINIC.",
                "VELOCIDADE", "MOTOR · RPM", "REFRIG.", "BATERIA", "CARGA", "ADMISSÃO", "AR · MAF",
                "ACELERADOR", "PRESS · MAP", "PRESS RAIL", "CATALIS.", "VÁLV. EGR", "STFT", "LTFT",
                "PRESS TRAVÃO", "ÂNG. VOLANTE",
                "ATUAL", "MÉDIA", "AUTONOMIA", "AUTON.", "TRIP A", "TOTAL",
                "ESTA VIAGEM", "VIAGEM ANT.", "USADO", "FLUXO",
                "A AGUARDAR", "RALENTI", "ECO · ÓTIMO", "ALTO CONSUMO", "CONDUÇÃO NORM.",
                "CONDUZA PARA CALCULAR", "CURVA CONSUMO LIVE", "CORR",
                "OBD · DIAGNÓSTICO", "VERIFICAR 7", "LER MÓD", "LIMPAR", "PRONTO A VERIFICAR",
                "TODOS 7 OK", "ERROS ENCONTR.",
                "PORTA ABERTA!", "PORTAS FECH.", "LUZES OFF", "MÍNIMOS", "MÉDIOS", "MÁXIMOS",
                "MARCHA ATRÁS", "TRAVÃO EPB", "TRAVÃO", "NEVOEIRO F", "NEVOEIRO T", "DESEMBAC.",
                "CLIMA", "BANCO E", "BANCO D", "ABERTO", "FECHADO",
                "MÍN", "MÉD", "MÁX", "DIST:", "CONS:",
                "Ativo: ESP32 UDP (4210) · CAN interno off (0%)",
                "Ativo: CAN Rádio interno · Wi-Fi/UDP off (0%)",
                "Apenas modo ESP32 (ex. -6% com E10)",
                "Desativado em CAN interno (usa B-CAN)",
                "Escolher idioma", "Trip reiniciado",
            ),
            "pl": m(
                "STATUS AUTA", "CZUJNIKI", "SPALANIE", "USTAWIENIA", "‹ WSTECZ",
                "CAN-BUS · MOTYW · JĘZYK · JEDNOSTKI", "SPRZĘT CAN-BUS (ŹRÓDŁO)", "MOTYW KOKPITU",
                "JĘZYK", "JEDNOSTKI (AUTO / RĘCZNE)", "KOREKTA SPALANIA", "SYSTEM I TRIP",
                "AUTO-START", "WŁ", "WYŁ", "RESET TRIP", "DOTKNIJ RESET",
                "PRĘDKOŚĆ", "SILNIK · OBR", "CHŁODZENIE", "AKUMULATOR", "OBCIĄŻENIE", "DOLOT", "POW. · MAF",
                "PRZEPUSTN.", "CIŚN. · MAP", "CIŚN. RAIL", "KATALIZ.", "ZAWÓR EGR", "STFT", "LTFT",
                "CIŚN. HAM.", "KĄT KIER.",
                "CHWILOWE", "ŚREDNIE", "ZASIĘG", "ZASIĘG", "TRIP A", "PRZEBIEG",
                "TA TRASA", "POPRZEDNIA", "ZUŻYTO", "PRZEPŁ.",
                "BRAK DANYCH", "BIEG JAŁOWY", "ECO · OPTYM.", "WYS. SPALANIE", "JAZDA NORMALNA",
                "JEDŹ ABY OBLICZYĆ", "WYKRES SPALANIA LIVE", "KOR",
                "OBD · DIAGNOSTYKA", "SKANUJ 7", "ODCZYTAJ", "KASUJ BŁĘDY", "GOTOWY DO SKANU",
                "WSZYSTKIE OK", "BŁĘDY",
                "DRZWI OTWARTE!", "DRZWI ZAMKN.", "ŚWIATŁA WYŁ", "POZYCYJNE", "MIJANIA", "DROGOWE",
                "WSTECZNY (R)", "HAM. EPB", "HAMULEC", "PRZECIWMG. P", "PRZECIWMG. T", "SZYBA TYLNA",
                "KLIMA", "FOTEL L", "FOTEL P", "OTWARTE", "ZAMKNIĘTE",
                "MIN", "ŚR", "MAX", "DYST:", "SPAL:",
                "Aktywne: ESP32 UDP · CAN wewnętrzny wył (0%)",
                "Aktywne: CAN Radia · Wi-Fi/UDP wył (0%)",
                "Tylko w trybie ESP32 (np. -6% dla E10)",
                "Wyłączone w CAN Radia (używa B-CAN)",
                "Wybierz język", "Trip wyzerowany",
            ),
            "fi": m(
                "AUTON TILA", "ANTURIT", "KULUTUS", "ASETUKSET", "‹ TAKAISIN",
                "CAN-BUS · TEEMA · KIELI · YKSIKÖT", "CAN-BUS LAITTEISTO", "OHJAAMOTEEMA",
                "KIELI", "YKSIKÖT (AUTO / MAN)", "KULUTUSKORJAUS", "JÄRJESTELMÄ",
                "AUTO-START", "PÄÄLLÄ", "POIS", "NOLLAA TRIP", "NOLLAA",
                "NOPEUS", "MOOTTORI · RPM", "JÄÄHDYTYS", "AKKU", "KUORMITUS", "IMUILMA", "ILMA · MAF",
                "KAASULÄPPÄ", "PAINE · MAP", "RAIL-PAINE", "KATALYS.", "EGR-VENTT.", "STFT", "LTFT",
                "JARRUPAINE", "OHJAUSKULMA",
                "HETKELL.", "KESKI", "TOIMINTAM.", "MATKA", "TRIP A", "YHTEENSÄ",
                "TÄMÄ AJO", "EDELL. AJO", "KULUTETTU", "VIRTAUS",
                "ODOTTAA DATAA", "TYHJÄKÄYNTI", "ECO · OPTIMI", "SUURI KULUTUS", "NORMAALI AJO",
                "AJA LASKEAKSESI", "LIVE KULUTUSKÄYRÄ", "KORJ",
                "OBD · DIAGNOSTIIKKA", "SKANNAA 7", "LUE MOD.", "TYHJENNÄ", "VALMIS SKANNAAMAAN",
                "KAIKKI 7 OK", "VIKOJA LÖYTYI",
                "OVI AUKI!", "OVET KIINNI", "VALOT POIS", "PARKIVALOT", "LÄHIVALOT", "KAUKOVALOT",
                "PERUUTUS (R)", "EPB PÄÄLLÄ", "JARRU", "ETUSUMU", "TAKASUMU", "TAKALASI",
                "ILMAST.", "ISTUIN V", "ISTUIN O", "AUKI", "KIINNI",
                "MIN", "KA", "MAX", "MATK:", "KUL:",
                "Aktiivinen: ESP32 UDP · Sisäinen CAN pois (0%)",
                "Aktiivinen: Radion sisäinen CAN · UDP pois (0%)",
                "Vain ESP32-tilassa (esim. -6% E10)",
                "Ei käytössä sisäisessä CAN-tilassa",
                "Valitse kieli", "Trip nollattu",
            ),
            "cs": m(
                "STAV VOZU", "SENZORY", "SPOTŘEBA", "NASTAVENÍ", "‹ ZPĚT",
                "CAN-BUS · MOTIV · JAZYK · JEDNOTKY", "HARDWARE CAN-BUS", "MOTIV KOKPITU",
                "JAZYK", "JEDNOTKY (AUTO / RUČNĚ)", "KOREKCE SPOTŘEBY", "SYSTÉM A TRIP",
                "AUTO-START", "ZAP", "VYP", "RESET TRIP", "KLEPNI RESET",
                "RYCHLOST", "MOTOR · OT.", "CHLAZENÍ", "BATERIE", "ZÁTĚŽ", "SÁNÍ", "VZDUCH · MAF",
                "KLAPKA", "TLAK · MAP", "TLAK RAIL", "KATALYZ.", "VENTIL EGR", "STFT", "LTFT",
                "TLAK BRZD", "ÚHEL VOLANTU",
                "OKAMŽITÁ", "PRŮM.", "DOJEZD", "DOJEZD", "TRIP A", "CELKEM",
                "TATO JÍZDA", "PŘEDCHOZÍ", "SPOTŘ.", "PRŮTOK",
                "ČEKÁM NA DATA", "VOLNOBĚH", "ECO · OPTIMUM", "VYS. SPOTŘEBA", "BĚŽNÁ JÍZDA",
                "JEĎTE PRO VÝPOČET", "KŘIVKA SPOTŘEBY LIVE", "KOR",
                "OBD · DIAGNOSTIKA", "SKENOVAT 7", "ČÍST MOD", "SMAZAT", "PŘIPRAVEN KE SKENU",
                "VŠECH 7 OK", "CHYB NALEZENO",
                "DVEŘE OTEVŘ.!", "DVEŘE ZAVŘ.", "SVĚTLA VYP", "OBRYSOVÁ", "POTKÁVACÍ", "DÁLKOVÁ",
                "ZPÁTEČKA (R)", "BRZDA EPB", "BRZDA", "MLHOVKY P", "MLHOVKY Z", "ZADNÍ SKLO",
                "KLIMA", "SEDADLO L", "SEDADLO P", "OTEVŘ.", "ZAVŘ.",
                "MIN", "PRŮM", "MAX", "VZD:", "SPOT:",
                "Aktivní: ESP32 UDP · Interní CAN vyp (0%)",
                "Aktivní: Interní Radio CAN · Wi-Fi/UDP vyp (0%)",
                "Pouze v režimu ESP32 (např. -6% E10)",
                "V interním CAN neaktivní (používá B-CAN)",
                "Vyberte jazyk", "Trip vynulován",
            ),
            "sk": m(
                "STAV VOZA", "SENZORY", "SPOTREBA", "NASTAVENIA", "‹ SPÄŤ",
                "CAN-BUS · TÉMA · JAZYK · JEDNOTKY", "HARDVÉR CAN-BUS", "TÉMA KOKPITU",
                "JAZYK", "JEDNOTKY (AUTO / RUČNE)", "KOREKCIA SPOTREBY", "SYSTÉM A TRIP",
                "AUTO-ŠTART", "ZAP", "VYP", "RESET TRIP", "ŤUKNI RESET",
                "RÝCHLOSŤ", "MOTOR · OT.", "CHLADENIE", "BATÉRIA", "ZÁŤAŽ", "SANIE", "VZDUCH · MAF",
                "KLAPKA", "TLAK · MAP", "TLAK RAIL", "KATALYZ.", "VENTIL EGR", "STFT", "LTFT",
                "TLAK BŔZD", "UHOL VOLANTU",
                "OKAMŽITÁ", "PRIEM.", "DOJAZD", "DOJAZD", "TRIP A", "CELKOM",
                "TÁTO JAZDA", "PREDCH.", "SPOTR.", "PRIETOK",
                "ČAKÁM NA DÁTA", "VOĽNOBEH", "ECO · OPTIMUM", "VYS. SPOTREBA", "BEŽNÁ JAZDA",
                "JAZDITE PRE VÝPOČET", "KRIVKA SPOTREBY LIVE", "KOR",
                "OBD · DIAGNOSTIKA", "SKENOVAŤ 7", "ČÍTAŤ MOD", "ZMAZAŤ", "PRIPRAVENÝ NA SKEN",
                "VŠETKY 7 OK", "CHÝB NÁJDENÝCH",
                "DVERE OTVOR.!", "DVERE ZATVOR.", "SVETLÁ VYP", "OBRYSOVÉ", "STLMENÉ", "DIAĽKOVÉ",
                "SPIATOČKA (R)", "BRZDA EPB", "BRZDA", "HMLOVKY P", "HMLOVKY Z", "ZADNÉ SKLO",
                "KLÍMA", "SEDADLO Ľ", "SEDADLO P", "OTVOR.", "ZATVOR.",
                "MIN", "PRIEM", "MAX", "VZD:", "SPOT:",
                "Aktívne: ESP32 UDP · Interný CAN vyp (0%)",
                "Aktívne: Interný Radio CAN · UDP vyp (0%)",
                "Iba v režime ESP32 (napr. -6% E10)",
                "V internom CAN neaktívne (používa B-CAN)",
                "Vyberte jazyk", "Trip vynulovaný",
            ),
            "hu": m(
                "AUTÓ ÁLLAPOT", "SZENZOROK", "FOGYASZTÁS", "BEÁLLÍTÁSOK", "‹ VISSZA",
                "CAN-BUS · TÉMA · NYELV · EGYSÉGEK", "CAN-BUS HARDVER", "MŰSZERFAL TÉMA",
                "NYELV", "EGYSÉGEK (AUTO / KÉZI)", "FOGYASZTÁS KORR.", "RENDSZER & TRIP",
                "AUTO-INDÍTÁS", "BE", "KI", "TRIP NULL.", "ÉRINTSD RESET",
                "SEBESSÉG", "MOTOR · RPM", "HŰTŐVÍZ", "AKKU", "TERHELÉS", "SZÍVOTT LEV.", "LEVEGŐ · MAF",
                "FOJTÓSZELEP", "NYOMÁS · MAP", "RAIL NYOM.", "KATALIZ.", "EGR SZELEP", "STFT", "LTFT",
                "FÉKNYOMÁS", "KORMÁNYSZÖG",
                "PILLANATNYI", "ÁTLAG", "HATÓTÁV", "HATÓTÁV", "TRIP A", "ÖSSZES",
                "EZ AZ ÚT", "ELŐZŐ ÚT", "FELHASZN.", "ÁRAMLÁS",
                "ADATRA VÁR", "ALAPJÁRAT", "ECO · OPTIM.", "MAGAS FOGY.", "NORMÁL VEZETÉS",
                "VEZESS A SZÁMÍTÁSHOZ", "ÉLŐ FOGYASZTÁS GÖRBE", "KORR",
                "OBD · DIAGNOSZTIKA", "7 MODUL SCAN", "MODUL OLV.", "HIBATÖRLÉS", "KÉSZ A SCANRE",
                "MIND 7 OK", "HIBA TALÁLVA",
                "AJTÓ NYITVA!", "AJTÓK ZÁRVA", "LÁMPA KI", "HELYZETJ.", "TOMPÍTOTT", "TÁVOLSÁGI",
                "HÁTRAMENET", "EPB BE", "FÉK", "ELSŐ KÖD", "HÁTSÓ KÖD", "HÁTSÓ FŰTÉS",
                "KLÍMA", "ÜLÉS B", "ÜLÉS J", "NYITVA", "ZÁRVA",
                "MIN", "ÁTL", "MAX", "TÁV:", "FOGY:",
                "Aktív: ESP32 UDP · Belső CAN ki (0%)",
                "Aktív: Belső Rádió CAN · Wi-Fi/UDP ki (0%)",
                "Csak ESP32 módban (pl. -6% E10)",
                "Belső CAN módban inaktív (B-CAN adat)",
                "Nyelv választása", "Trip nullázva",
            ),
            "ro": m(
                "STARE AUTO", "SENZORI", "CONSUM", "SETĂRI", "‹ ÎNAPOI",
                "CAN-BUS · TEMĂ · LIMBĂ · UNITĂȚI", "HARDWARE CAN-BUS", "TEMĂ COCKPIT",
                "LIMBĂ", "UNITĂȚI (AUTO / MANUAL)", "CORECȚIE CONSUM", "SISTEM & TRIP",
                "AUTO-START", "PORNIT", "OPRIT", "RESET TRIP", "ATINGE RESET",
                "VITEZĂ", "MOTOR · RPM", "LICHID RĂC.", "BATERIE", "SARCINĂ", "ADMISIE", "AER · MAF",
                "CLAPETĂ", "PRES · MAP", "PRES RAIL", "CATALIZ.", "VALVĂ EGR", "STFT", "LTFT",
                "PRES FRÂNĂ", "UNGHI VOLAN",
                "INSTANT", "MEDIU", "AUTONOMIE", "AUTON.", "TRIP A", "TOTAL",
                "DRUM CURENT", "DRUM ANT.", "CONSUMAT", "DEBIT",
                "AȘTEAPTĂ DATE", "RELANTI", "ECO · OPTIM", "CONSUM MARE", "CONDUS NORMAL",
                "CONDUCEȚI PT CALCUL", "CURBĂ CONSUM LIVE", "COR",
                "OBD · DIAGNOZĂ", "SCANEAZĂ 7", "CITEȘTE", "ȘTERGE ERORI", "GATA DE SCANARE",
                "TOATE 7 OK", "ERORI GĂSITE",
                "UȘĂ DESCHISĂ!", "UȘI ÎNCHISE", "LUMINI OPR.", "POZIȚII", "FAZĂ SCURTĂ", "FAZĂ LUNGĂ",
                "MARȘARIER (R)", "FRÂNĂ EPB", "FRÂNĂ", "CEAȚĂ FAȚĂ", "CEAȚĂ SPATE", "DEZABURIRE",
                "CLIMĂ", "SCAUN S", "SCAUN D", "DESCHIS", "ÎNCHIS",
                "MIN", "MED", "MAX", "DIST:", "CONS:",
                "Activ: ESP32 UDP · CAN intern oprit (0%)",
                "Activ: CAN Radio intern · Wi-Fi/UDP oprit (0%)",
                "Doar în modul ESP32 (ex. -6% pt E10)",
                "Dezactivat în CAN intern (folosește B-CAN)",
                "Selectează limba", "Trip resetat",
            ),
            "hr": m(
                "STANJE AUTA", "SENZORI", "POTROŠNJA", "POSTAVKE", "‹ NATRAG",
                "CAN-BUS · TEMA · JEZIK · JEDINICE", "CAN-BUS HARDVER", "TEMA KOKPITA",
                "JEZIK", "JEDINICE (AUTO / RUČNO)", "KOREKCIJA POTROŠ.", "SUSTAV I TRIP",
                "AUTO-START", "UKLJ", "ISKLJ", "RESET TRIP", "DODIR RESET",
                "BRZINA", "MOTOR · OKR", "RASHLADNA", "AKUMULATOR", "OPTEREĆ.", "USIS", "ZRAK · MAF",
                "GAS", "TLAK · MAP", "TLAK RAIL", "KATALIZ.", "EGR VENTIL", "STFT", "LTFT",
                "TLAK KOČN.", "KUT VOLANA",
                "TRENUTNA", "PROSJEK", "DOSEG", "DOSEG", "TRIP A", "UKUPNO",
                "OVA VOŽNJA", "PRETHODNA", "POTROŠ.", "PROTOK",
                "ČEKANJE POD.", "LER", "ECO · OPTIMAL", "VIS. POTROŠ.", "NORM. VOŽNJA",
                "VOZITE ZA IZRAČUN", "KRIVULJA POTROŠNJE", "KOR",
                "OBD · DIJAGNOSTIKA", "SKENIRAJ 7", "ČITAJ MOD", "BRIŠI GREŠKE", "SPREMNO ZA SKEN",
                "SVIH 7 OK", "GREŠKE NAĐENE",
                "VRATA OTVOR.!", "VRATA ZATVOR.", "SVJETLA OFF", "POZICIJA", "KRATKA", "DUGA",
                "RIKVERC (R)", "EPB UKLJ", "KOČNICA", "MAGLA PR.", "MAGLA STR.", "STRAŽ. STAKLO",
                "KLIMA", "SJEDALO L", "SJEDALO D", "OTVOR.", "ZATVOR.",
                "MIN", "PROS", "MAX", "UDALJ:", "POTR:",
                "Aktivno: ESP32 UDP · Interni CAN isklj (0%)",
                "Aktivno: Interni Radio CAN · UDP isklj (0%)",
                "Samo ESP32 način (npr. -6% za E10)",
                "Isključeno u Internom CAN (koristi B-CAN)",
                "Odaberi jezik", "Trip resetiran",
            ),
            "sl": m(
                "STANJE VOZILA", "SENZORJI", "PORABA", "NASTAVITVE", "‹ NAZAJ",
                "CAN-BUS · TEMA · JEZIK · ENOTE", "CAN-BUS STROJNA OPR.", "TEMA KOKPITA",
                "JEZIK", "ENOTE (AUTO / ROČNO)", "KOREKCIJA PORABE", "SISTEM IN TRIP",
                "AUTO-ZAGON", "VKL", "IZKL", "PONAST. TRIP", "TAPNI RESET",
                "HITROST", "MOTOR · OBR", "HLADILNA", "AKUMULATOR", "OBREMEN.", "VSESAV.", "ZRAK · MAF",
                "LOPUTA", "TLAK · MAP", "TLAK RAIL", "KATALIZ.", "EGR VENTIL", "STFT", "LTFT",
                "TLAK ZAVOR", "KOT VOLANA",
                "TRENUTNA", "POVPR.", "DOSEG", "DOSEG", "TRIP A", "SKUPAJ",
                "TA VOŽNJA", "PREJŠNJA", "PORABLJ.", "PRETOK",
                "ČAKANJE POD.", "PROSTI TEK", "ECO · OPTIMAL", "VISOKA POR.", "NORM. VOŽNJA",
                "VOZITE ZA IZRAČUN", "KRIVULJA PORABE", "KOR",
                "OBD · DIAGNOSTIKA", "PREGLEJ 7", "BERI MOD", "BRIŠI NAPAKE", "PRIPRAVLJEN",
                "VSIH 7 OK", "NAPAK NAJDENIH",
                "VRATA ODPRTA!", "VRATA ZAPRTA", "LUČI IZKLOPL.", "POZICIJSKE", "KRATKE", "DOLGE",
                "VZVRATNO (R)", "EPB VKL", "ZAVORA", "MEGL. SPR.", "MEGL. ZAD.", "ZAD. STEKLO",
                "KLIMA", "SEDEŽ L", "SEDEŽ D", "ODPRTO", "ZAPRTO",
                "MIN", "POVP", "MAX", "RAZD:", "POR:",
                "Aktivno: ESP32 UDP · Interni CAN izkl (0%)",
                "Aktivno: Interni Radio CAN · UDP izkl (0%)",
                "Samo v ESP32 načinu (npr. -6% E10)",
                "Onemogočeno v Internem CAN (B-CAN)",
                "Izberi jezik", "Trip ponastavljen",
            ),
            "sr": m(
                "STANJE AUTA", "SENZORI", "POTROŠNJA", "PODEŠAVANJA", "‹ NAZAD",
                "CAN-BUS · TEMA · JEZIK · JEDINICE", "CAN-BUS HARDVER", "TEMA KOKPITA",
                "JEZIK", "JEDINICE (AUTO / RUČNO)", "KOREKCIJA POTROŠ.", "SISTEM I TRIP",
                "AUTO-START", "UKLJ", "ISKLJ", "RESET TRIP", "DODIR RESET",
                "BRZINA", "MOTOR · OBR", "RASHLADNA", "AKUMULATOR", "OPTEREĆ.", "USIS", "VAZDUH · MAF",
                "GAS", "PRIT. · MAP", "PRIT. RAIL", "KATALIZ.", "EGR VENTIL", "STFT", "LTFT",
                "PRIT. KOČN.", "UGAO VOLANA",
                "TRENUTNA", "PROSEK", "DOMET", "DOMET", "TRIP A", "UKUPNO",
                "OVA VOŽNJA", "PRETHODNA", "UTROŠENO", "PROTOK",
                "ČEKANJE POD.", "LER", "ECO · OPTIMAL", "VIS. POTROŠ.", "NORM. VOŽNJA",
                "VOZITE ZA PRORAČUN", "KRIVA POTROŠNJE", "KOR",
                "OBD · DIJAGNOSTIKA", "SKENIRAJ 7", "ČITAJ MOD", "BRIŠI GREŠKE", "SPREMNO",
                "SVIH 7 OK", "GREŠAKA NAĐENO",
                "VRATA OTVOR.!", "VRATA ZATVOR.", "SVETLA OFF", "POZICIJA", "KRATKA", "DUGA",
                "RIKVERC (R)", "EPB UKLJ", "KOČNICA", "MAGLA PR.", "MAGLA ZAD.", "ZAD. STAKLO",
                "KLIMA", "SEDIŠTE L", "SEDIŠTE D", "OTVOR.", "ZATVOR.",
                "MIN", "PROS", "MAX", "DIST:", "POTR:",
                "Aktivno: ESP32 UDP · Interni CAN isklj (0%)",
                "Aktivno: Interni Radio CAN · UDP isklj (0%)",
                "Samo u ESP32 režimu (npr. -6% za E10)",
                "Isključeno u Internom CAN (koristi B-CAN)",
                "Izaberi jezik", "Trip resetovan",
            ),
            "bg": m(
                "СТАТУС", "СЕНЗОРИ", "РАЗХОД", "НАСТРОЙКИ", "‹ НАЗАД",
                "CAN-BUS · ТЕМА · ЕЗИК · ЕДИНИЦИ", "CAN-BUS ХАРДУЕР", "ТЕМА КОКПИТ",
                "ЕЗИК", "ЕДИНИЦИ (АВТО / РЪЧНО)", "КОРЕКЦИЯ РАЗХОД", "СИСТЕМА",
                "АВТО-СТАРТ", "ВКЛ", "ИЗКЛ", "НУЛИРАЙ TRIP", "НУЛИРАЙ",
                "СКОРОСТ", "ДВИГ. · ОБ/М", "ОХЛАЖДАНЕ", "БАТЕРИЯ", "НАТОВАРВ.", "ВСМУКВ.", "ВЪЗД. · MAF",
                "ДРОСЕЛ", "НАЛ. · MAP", "RAIL НАЛ.", "КАТАЛИЗ.", "EGR КЛАПАН", "STFT", "LTFT",
                "СПИР. НАЛ.", "ЪГЪЛ ВОЛАН",
                "МОМЕНТЕН", "СРЕДЕН", "ПРОБЕГ", "ПРОБЕГ", "TRIP A", "ОБЩО",
                "ТОЗИ ПЪТ", "ПРЕДИШЕН", "ИЗРАЗХ.", "ДЕБИТ",
                "ЧАКА ДАННИ", "ПРАЗЕН ХОД", "ECO · ОПТИМ.", "ВИСОК РАЗХОД", "НОРМ. КАРАНЕ",
                "КАРАЙТЕ ЗА ИЗЧИСЛ.", "КРИВА НА РАЗХОДА", "КОР",
                "OBD · ДИАГНОСТИКА", "СКАНИРАЙ 7", "ЧЕТИ МОД.", "ИЗТРИЙ", "ГОТОВ ЗА СКАН",
                "ВСИЧКИ 7 OK", "ГРЕШКИ",
                "ВРАТА ОТВОР.!", "ВРАТИ ЗАТВ.", "СВЕТЛ. ИЗКЛ", "ГАБАРИТИ", "КЪСИ", "ДЪЛГИ",
                "ЗАДНА (R)", "EPB ВКЛ", "СПИРАЧКА", "МЪГЛА ПР.", "МЪГЛА ЗД.", "ЗАДНО СТЪКЛО",
                "КЛИМА", "СЕД. Л", "СЕД. Д", "ОТВОР.", "ЗАТВ.",
                "МИН", "СР", "МАКС", "РАЗСТ:", "РАЗХ:",
                "Активно: ESP32 UDP · Вътр. CAN изкл (0%)",
                "Активно: Вътр. Радио CAN · UDP изкл (0%)",
                "Само в режим ESP32 (напр. -6% E10)",
                "Изключено във Вътр. CAN (използва B-CAN)",
                "Избери език", "Trip нулиран",
            ),
            "el": m(
                "ΚΑΤΑΣΤΑΣΗ", "ΑΙΣΘΗΤΗΡΕΣ", "ΚΑΤΑΝΑΛΩΣΗ", "ΡΥΘΜΙΣΕΙΣ", "‹ ΠΙΣΩ",
                "CAN-BUS · ΘΕΜΑ · ΓΛΩΣΣΑ · ΜΟΝΑΔΕΣ", "ΥΛΙΚΟ CAN-BUS", "ΘΕΜΑ ΟΘΟΝΗΣ",
                "ΓΛΩΣΣΑ", "ΜΟΝΑΔΕΣ (ΑΥΤΟ / ΧΕΙΡ.)", "ΔΙΟΡΘΩΣΗ ΚΑΤΑΝ.", "ΣΥΣΤΗΜΑ",
                "ΑΥΤΟ-ΕΚΚΙΝ.", "ΝΑΙ", "ΟΧΙ", "ΜΗΔΕΝ. TRIP", "ΜΗΔΕΝΙΣΜΟΣ",
                "ΤΑΧΥΤΗΤΑ", "ΚΙΝΗΤ. · RPM", "ΨΥΚΤΙΚΟ", "ΜΠΑΤΑΡΙΑ", "ΦΟΡΤΙΟ", "ΕΙΣΑΓΩΓΗ", "ΑΕΡΑΣ · MAF",
                "ΠΕΤΑΛΟΥΔΑ", "ΠΙΕΣΗ · MAP", "ΠΙΕΣΗ RAIL", "ΚΑΤΑΛΥΤ.", "ΒΑΛΒ. EGR", "STFT", "LTFT",
                "ΠΙΕΣΗ ΦΡΕΝ.", "ΓΩΝΙΑ ΤΙΜ.",
                "ΤΡΕΧΟΥΣΑ", "ΜΕΣΗ", "ΑΥΤΟΝΟΜΙΑ", "ΑΥΤΟΝ.", "TRIP A", "ΣΥΝΟΛΟ",
                "ΑΥΤΗ Η ΔΙΑΔ.", "ΠΡΟΗΓΟΥΜ.", "ΚΑΤΑΝΑΛ.", "ΡΟΗ",
                "ΑΝΑΜΟΝΗ", "ΡΕΛΑΝΤΙ", "ECO · ΒΕΛΤ.", "ΥΨΗΛΗ ΚΑΤ.", "ΚΑΝΟΝ. ΟΔΗΓ.",
                "ΟΔΗΓΗΣΤΕ ΓΙΑ ΥΠΟΛ.", "ΚΑΜΠΥΛΗ ΚΑΤΑΝΑΛΩΣΗΣ", "ΔΙΟΡΘ",
                "OBD · ΔΙΑΓΝΩΣΗ", "ΣΑΡΩΣΗ 7", "ΑΝΑΓΝΩΣΗ", "ΔΙΑΓΡΑΦΗ", "ΕΤΟΙΜΟ ΓΙΑ ΣΑΡΩΣΗ",
                "ΟΛΑ 7 OK", "ΣΦΑΛΜΑΤΑ",
                "ΠΟΡΤΑ ΑΝΟΙΧΤΗ!", "ΠΟΡΤΕΣ ΚΛΕΙΣΤ.", "ΦΩΤΑ OFF", "ΘΕΣΕΩΣ", "ΜΕΣΑΙΑ", "ΜΕΓΑΛΑ",
                "ΟΠΙΣΘΕΝ (R)", "EPB ON", "ΦΡΕΝΟ", "ΟΜΙΧΛΗΣ Ε", "ΟΜΙΧΛΗΣ Π", "ΠΙΣΩ ΤΖΑΜΙ",
                "ΚΛΙΜΑ", "ΚΑΘ. Α", "ΚΑΘ. Δ", "ΑΝΟΙΧ.", "ΚΛΕΙΣΤ.",
                "ΕΛΑΧ", "ΜΕΣ", "ΜΕΓ", "ΑΠΟΣΤ:", "ΚΑΤ:",
                "Ενεργό: ESP32 UDP · Εσωτ. CAN ανενεργό",
                "Ενεργό: Εσωτ. Radio CAN · UDP ανενεργό",
                "Μόνο σε λειτουργία ESP32",
                "Ανενεργό σε Εσωτ. CAN (χρήση B-CAN)",
                "Επιλογή γλώσσας", "Μηδενισμός Trip",
            ),
            "tr": m(
                "ARAÇ DURUMU", "SENSÖRLER", "TÜKETİM", "AYARLAR", "‹ GERİ",
                "CAN-BUS · TEMA · DİL · BİRİMLER", "CAN-BUS DONANIMI", "KOKPİT TEMASI",
                "DİL", "BİRİMLER (OTO / MANUEL)", "TÜKETİM DÜZELTME", "SİSTEM VE TRIP",
                "OTO-BAŞLAT", "AÇIK", "KAPALI", "TRIP SIFIRLA", "SIFIRLA",
                "HIZ", "MOTOR · DEVİR", "SOĞUTMA", "AKÜ", "YÜK", "EMME HAVASI", "HAVA · MAF",
                "GAZ KELEB.", "BASINÇ · MAP", "RAIL BAS.", "KATALİZ.", "EGR VALFİ", "STFT", "LTFT",
                "FREN BAS.", "DİREK. AÇISI",
                "ANLIK", "ORT.", "MENZİL", "MENZİL", "TRIP A", "TOPLAM",
                "BU SÜRÜŞ", "ÖNCEKİ SÜR.", "HARCANAN", "AKIŞ",
                "VERİ BEKLENİYOR", "RÖLANTİ", "ECO · OPTİMAL", "YÜKSEK TÜK.", "NORMAL SÜRÜŞ",
                "HESAPLAMAK İÇİN SÜRÜN", "CANLI TÜKETİM EĞRİSİ", "DÜZ",
                "OBD · TEŞHİS", "7 MODÜL TARA", "MODÜL OKU", "HATA SİL", "TARAMAYA HAZIR",
                "TÜMÜ 7 OK", "HATA BULUNDU",
                "KAPI AÇIK!", "KAPILAR KAPALI", "FAR KAPALI", "PARK FARI", "KISA FAR", "UZUN FAR",
                "GERİ VİTES (R)", "EPB AÇIK", "FREN", "ÖN SİS", "ARKA SİS", "ARKA CAM",
                "KLİMA", "KOLTUK SOL", "KOLTUK SAĞ", "AÇIK", "KAPALI",
                "MİN", "ORT", "MAKS", "MES:", "TÜK:",
                "Aktif: ESP32 UDP (4210) · Dahili CAN kapalı",
                "Aktif: Dahili Radyo CAN · Wi-Fi/UDP kapalı",
                "Yalnızca ESP32 modunda (örn. E10 için -6%)",
                "Dahili CAN modunda devre dışı (B-CAN)",
                "Dil seçin", "Trip sıfırlandı",
            ),
            "ru": m(
                "СТАТУС АВТО", "ДАТЧИКИ", "РАСХОД", "НАСТРОЙКИ", "‹ НАЗАД",
                "CAN-BUS · ТЕМА · ЯЗЫК · ЕДИНИЦЫ", "ОБОРУДОВАНИЕ CAN-BUS", "ТЕМА КОКПИТА",
                "ЯЗЫК", "ЕДИНИЦЫ (АВТО / РУЧН.)", "КОРРЕКЦИЯ РАСХ.", "СИСТЕМА",
                "АВТОЗАПУСК", "ВКЛ", "ВЫКЛ", "СБРОС TRIP", "СБРОСИТЬ",
                "СКОРОСТЬ", "ДВИГ. · ОБ/М", "ОХЛАЖД.", "БАТАРЕЯ", "НАГРУЗКА", "ВПУСК", "ВОЗД. · MAF",
                "ДРОССЕЛЬ", "ДАВЛ. · MAP", "ДАВЛ. RAIL", "КАТАЛИЗ.", "КЛАПАН EGR", "STFT", "LTFT",
                "ДАВЛ. ТОРМ.", "УГОЛ РУЛЯ",
                "ТЕКУЩИЙ", "СРЕДН.", "ЗАПАС ХОДА", "ЗАПАС", "TRIP A", "ВСЕГО",
                "ЭТА ПОЕЗДКА", "ПРЕДЫДУЩАЯ", "ИЗРАСХ.", "ПОТОК",
                "ОЖИД. ДАННЫХ", "ХОЛОСТОЙ", "ECO · ОПТИМ.", "ВЫС. РАСХОД", "ОБЫЧНАЯ ЕЗДА",
                "НАЧНИТЕ ДВИЖЕНИЕ", "ГРАФИК РАСХОДА LIVE", "КОРР",
                "OBD · ДИАГНОСТИКА", "СКАН ВСЕХ 7", "ЧИТАТЬ", "СБРОС ОШИБ.", "ГОТОВ К СКАНУ",
                "ВСЕ 7 OK", "ОШИБОК НАЙД.",
                "ДВЕРЬ ОТКР.!", "ДВЕРИ ЗАКР.", "СВЕТ ВЫКЛ", "ГАБАРИТЫ", "БЛИЖНИЙ", "ДАЛЬНИЙ",
                "ЗАДНИЙ ХОД", "EPB ВКЛ", "ТОРМОЗ", "ПТФ ПЕРЕД", "ПТФ ЗАД", "ОБОГРЕВ СТ.",
                "КЛИМАТ", "СИД. ЛЕВ", "СИД. ПРАВ", "ОТКР.", "ЗАКР.",
                "МИН", "СР", "МАКС", "ДИСТ:", "РАСХ:",
                "Активно: ESP32 UDP · Внутр. CAN выкл (0%)",
                "Активно: Внутр. Радио CAN · UDP выкл (0%)",
                "Только в режиме ESP32 (напр. -6% E10)",
                "Отключено во внутр. CAN (данные B-CAN)",
                "Выберите язык", "Trip сброшен",
            ),
            "lt": m(
                "BŪSENA", "JUTIKLIAI", "SĄNAUDOS", "NUSTATYMAI", "‹ ATGAL",
                "CAN-BUS · TEMA · KALBA · VIENETAI", "CAN-BUS ĮRANGA", "TEMA",
                "KALBA", "VIENETAI (AUTO / RANK.)", "SĄNAUDŲ KOREKCIJA", "SISTEMA",
                "AUTO-START", "ĮJ.", "IŠJ.", "NULINTI TRIP", "NULINTI",
                "GREITIS", "VARIKL. · RPM", "AUŠINIMAS", "AKUMUL.", "APKROVA", "ĮSIURBIMAS", "ORAS · MAF",
                "SKLENDĖ", "SLĖGIS · MAP", "RAIL SLĖG.", "KATALIZ.", "EGR VOŽT.", "STFT", "LTFT",
                "STABDŽ. SL.", "VAIRO KAMP.",
                "MOMENT.", "VID.", "LIKĘS ATST.", "ATST.", "TRIP A", "IŠ VISO",
                "ŠI KELIONĖ", "ANKSTESNĖ", "SUNAUD.", "SRAUTAS",
                "LAUKIAMA", "LAISVA EIGA", "ECO · OPT.", "DID. SĄNAUD.", "ĮPR. VAŽ.",
                "VAŽIUOKITE", "SĄNAUDŲ KREIVĖ", "KOR",
                "OBD · DIAGNOSTIKA", "SKANUOTI 7", "SKAITYTI", "TRINTI", "PARUOŠTA",
                "VISI 7 OK", "KLAIDŲ",
                "DURYS ATID.!", "DURYS UŽD.", "ŠVIESOS IŠJ", "GABARITAI", "ARTIMOS", "TOLIMOS",
                "ATBULINIS", "EPB ĮJ", "STABDŽ.", "RŪKO PR.", "RŪKO GAL.", "GAL. STIKL.",
                "KLIMA", "SĖD. K", "SĖD. D", "ATID.", "UŽD.",
                "MIN", "VID", "MAX", "ATST:", "SĄN:",
                "Aktyvu: ESP32 UDP · Vidinis CAN išj (0%)",
                "Aktyvu: Vidinis Radijo CAN · UDP išj (0%)",
                "Tik ESP32 režime",
                "Išjungta Vidiniame CAN (naudoja B-CAN)",
                "Pasirinkite kalbą", "Trip nunulintas",
            ),
            "lv": m(
                "STATUSS", "SENSORI", "PATĒRIŅŠ", "IESTATĪJUMI", "‹ ATPAKAĻ",
                "CAN-BUS · TĒMA · VALODA · VIENĪBAS", "CAN-BUS APARATŪRA", "TĒMA",
                "VALODA", "VIENĪBAS (AUTO / MAN.)", "PATĒRIŅA KOREKCIJA", "SISTĒMA",
                "AUTO-START", "IESL", "IZSL", "ATIEST. TRIP", "ATIESTATĪT",
                "ĀTRUMS", "DZIN. · RPM", "DZESĒŠANA", "AKUMUL.", "SLODZE", "IEPLŪDE", "GAISS · MAF",
                "DROSELE", "SPIED. · MAP", "RAIL SPIED.", "KATALIZ.", "EGR VĀRSTS", "STFT", "LTFT",
                "BREMŽU SP.", "STŪRES LEŅ.",
                "PAŠREIZ.", "VID.", "NOBEIG. ATT.", "ATTĀL.", "TRIP A", "KOPĀ",
                "ŠIS BRAUC.", "IEPRIEKŠ.", "IZLIET.", "PLŪSMA",
                "GAIDA DATUS", "TUKŠGAITA", "ECO · OPT.", "LIELS PATĒR.", "NORM. BRAUK.",
                "BRAUCIET APRĒĶ.", "PATĒRIŅA LĪKNE", "KOR",
                "OBD · DIAGNOSTIKA", "SKENĒT 7", "LASĪT", "DZĒST", "GATAVS",
                "VISI 7 OK", "KĻŪDAS",
                "DURVIS VAĻĀ!", "DURVIS CIET", "GAISMAS IZSL", "GABARĪTI", "TUVĀS", "TĀLĀS",
                "ATPAKAĻG.", "EPB IESL", "BREMZES", "MIGLA PR.", "MIGLA AIZ.", "AIZM. STIKLS",
                "KLIMATS", "SĒD. KR", "SĒD. LB", "VAĻĀ", "CIET",
                "MIN", "VID", "MAX", "ATT:", "PAT:",
                "Aktīvs: ESP32 UDP · Iekš. CAN izsl (0%)",
                "Aktīvs: Iekš. Radio CAN · UDP izsl (0%)",
                "Tikai ESP32 režīmā",
                "Atspējots Iekš. CAN (izmanto B-CAN)",
                "Izvēlieties valodu", "Trip atiestatīts",
            ),
            "ar": m(
                "حالة السيارة", "المستشعرات", "الاستهلاك", "الإعدادات", "‹ رجوع",
                "CAN-BUS · المظهر · اللغة · الوحدات", "مصدر CAN-BUS", "مظهر الشاشة",
                "اللغة", "الوحدات (تلقائي / يدوي)", "تصحيح الاستهلاك", "النظام والرحلة",
                "تشغيل تلقائي", "تشغيل", "إيقاف", "تصفير الرحلة", "اضغط للتصفير",
                "السرعة", "المحرك · RPM", "حرارة الماء", "البطارية", "الحمل", "الهواء الداخل", "MAF",
                "الخانق", "ضغط MAP", "ضغط الوقود", "المحفز", "EGR", "STFT", "LTFT",
                "ضغط الفرامل", "زاوية المقود",
                "الحالي", "المتوسط", "المدى", "المدى", "رحلة A", "الإجمالي",
                "هذه الرحلة", "الرحلة السابقة", "المستهلك", "التدفق",
                "بانتظار البيانات", "توقف", "اقتصادي", "استهلاك عالي", "قيادة عادية",
                "قد للحساب", "منحنى الاستهلاك", "تصحيح",
                "تشخيص OBD", "فحص الكل 7", "قراءة", "مسح الأعطال", "جاهز للفحص",
                "الكل 7 سليم", "أعطال",
                "الباب مفتوح!", "الأبواب مغلقة", "الأنوار مطفأة", "أنوار الوقوف", "نور منخفض", "نور عالي",
                "الرجوع (R)", "فرامل EPB", "فرامل", "ضباب أمامي", "ضباب خلفي", "تدفئة الزجاج",
                "المكيف", "مقعد يسار", "مقعد يمين", "مفتوح", "مغلق",
                "أدنى", "متوسط", "أعلى", "مسافة:", "وقود:",
                "نشط: ESP32 UDP · CAN الداخلي متوقف",
                "نشط: CAN الراديو الداخلي · UDP متوقف",
                "لوضع ESP32 فقط",
                "معطل في CAN الداخلي (يستخدم B-CAN)",
                "اختر اللغة", "تم تصفير الرحلة",
            ),
            "iw": m(
                "מצב רכב", "חיישנים", "צריכה", "הגדרות", "‹ חזרה",
                "CAN-BUS · ערכה · שפה · יחידות", "חומרת CAN-BUS", "ערכת עיצוב",
                "שפה", "יחידות (אוטו / ידני)", "תיקון צריכה", "מערכת ונסיעה",
                "הפעלה אוטו׳", "פעיל", "כבוי", "איפוס נסיעה", "לחץ לאיפוס",
                "מהירות", "מנוע · RPM", "נוזל קירור", "מצבר", "עומס", "יניקה", "אוויר · MAF",
                "מצערת", "לחץ · MAP", "לחץ מסילה", "ממיר", "שסתום EGR", "STFT", "LTFT",
                "לחץ בלם", "זווית הגה",
                "נוכחית", "ממוצע", "טווח", "טווח", "נסיעה A", "סה״כ",
                "נסיעה זו", "נסיעה קודמת", "נצרך", "זרימה",
                "ממתין לנתונים", "סרק", "חסכוני", "צריכה גבוהה", "נהיגה רגילה",
                "סע לחישוב", "גרף צריכה חי", "תיקון",
                "אבחון OBD", "סרוק 7", "קרא מודול", "מחק תקלות", "מוכן לסריקה",
                "הכל 7 תקין", "תקלות נמצאו",
                "דלת פתוחה!", "דלתות סגורות", "אורות כבויים", "אור חניה", "אור נמוך", "אור גבוה",
                "רוורס (R)", "בלם EPB", "בלם", "ערפל קדמי", "ערפל אחורי", "הפשרת אדים",
                "מיזוג", "מושב שמ׳", "מושב ימ׳", "פתוח", "סגור",
                "מינ", "ממוצ", "מקס", "מרחק:", "דלק:",
                "פעיל: ESP32 UDP · CAN פנימי כבוי",
                "פעיל: CAN רדיו פנימי · UDP כבוי",
                "למצב ESP32 בלבד",
                "כבוי ב-CAN פנימי (משתמש ב-B-CAN)",
                "בחר שפה", "נסיעה אופסה",
            ),
        }

    @classmethod
    def _sys_locale_parts(cls) -> tuple[str, str]:
        loc = (os.environ.get("LC_ALL") or os.environ.get("LANG") or (locale.getlocale()[0] or "")).split(".")[0]
        parts = loc.replace("-", "_").split("_")
        lang = parts[0].lower() if parts and parts[0] else "en"
        country = parts[1].upper() if len(parts) > 1 else ""
        if lang == "no":
            lang = "nb"
        elif lang == "he":
            lang = "iw"
        return lang, country

    @classmethod
    def set_language(cls, code: str) -> None:
        cls._init_dict()
        code = (code or cls.LANG_AUTO).strip()
        cls._lang_setting = code
        if code == cls.LANG_AUTO:
            sys_lang, _ = cls._sys_locale_parts()
            cls._resolved_lang = sys_lang if sys_lang in cls.DICT else "en"
        else:
            norm = "iw" if code == "he" else ("nb" if code == "no" else code)
            cls._resolved_lang = norm if norm in cls.DICT else "en"
        cls._active = cls.DICT.get(cls._resolved_lang, cls.EN)

    @classmethod
    def get_language_setting(cls) -> str:
        return cls._lang_setting

    @classmethod
    def get_resolved_language(cls) -> str:
        return cls._resolved_lang

    @classmethod
    def get_language_display_name(cls, code: str) -> str:
        for i, c in enumerate(cls.LANG_CODES):
            if c == code:
                if i == 0:
                    return f"AUTO ({cls.get_language_display_name(cls._resolved_lang)})"
                return cls.LANG_LABELS[i]
        return "English"

    @classmethod
    def step_language(cls, delta: int) -> str:
        idx = cls.LANG_CODES.index(cls._lang_setting) if cls._lang_setting in cls.LANG_CODES else 0
        nxt = (idx + delta) % len(cls.LANG_CODES)
        cls.set_language(cls.LANG_CODES[nxt])
        return cls._lang_setting

    @classmethod
    def s(cls, key: int) -> str:
        if 0 <= key < len(cls._active):
            return cls._active[key]
        return cls.EN[key] if 0 <= key < len(cls.EN) else ""

    @classmethod
    def set_distance_unit_setting(cls, mode: str) -> None:
        cls._dist_setting = mode if mode in (cls.DIST_KM, cls.DIST_MI) else cls.DIST_AUTO

    @classmethod
    def get_distance_unit_setting(cls) -> str:
        return cls._dist_setting

    @classmethod
    def set_fuel_unit_setting(cls, mode: str) -> None:
        cls._fuel_setting = (
            mode if mode in (cls.FUEL_KML, cls.FUEL_L100, cls.FUEL_MPG_UK, cls.FUEL_MPG_US) else cls.FUEL_AUTO
        )

    @classmethod
    def get_fuel_unit_setting(cls) -> str:
        return cls._fuel_setting

    @classmethod
    def update_car_can_units(cls, range_unit_bit: int, fuel_unit_code: int) -> bool:
        changed = False
        if range_unit_bit in (0, 1):
            mi = (range_unit_bit == 1)
            if not cls._has_car_dist_unit or cls._car_dist_miles != mi:
                cls._has_car_dist_unit = True
                cls._car_dist_miles = mi
                changed = True
        if 0 <= fuel_unit_code <= 3:
            if cls._car_fuel_unit != fuel_unit_code:
                cls._car_fuel_unit = fuel_unit_code
                changed = True
        return changed

    @classmethod
    def is_miles_active(cls) -> bool:
        if cls._dist_setting == cls.DIST_MI:
            return True
        if cls._dist_setting == cls.DIST_KM:
            return False
        if cls._has_car_dist_unit:
            return cls._car_dist_miles
        _, country = cls._sys_locale_parts()
        return country in ("US", "GB")

    @classmethod
    def get_effective_fuel_unit(cls) -> str:
        if cls._fuel_setting != cls.FUEL_AUTO:
            return cls._fuel_setting
        if cls._car_fuel_unit == 0:
            return cls.FUEL_KML
        if cls._car_fuel_unit == 1:
            return cls.FUEL_MPG_US
        if cls._car_fuel_unit == 2:
            return cls.FUEL_MPG_UK
        if cls._car_fuel_unit == 3:
            return cls.FUEL_L100
        return cls.FUEL_MPG_UK if cls.is_miles_active() else cls.FUEL_KML

    @classmethod
    def speed_unit(cls) -> str:
        if cls.is_miles_active():
            return "mph"
        return "km/t" if cls._resolved_lang in ("da", "nb") else "km/h"

    @classmethod
    def speed_unit_upper(cls) -> str:
        return cls.speed_unit().upper()

    @classmethod
    def dist_unit(cls) -> str:
        return "mi" if cls.is_miles_active() else "km"

    @classmethod
    def dist_unit_upper(cls) -> str:
        return "MI" if cls.is_miles_active() else "KM"

    @classmethod
    def rpm_unit(cls) -> str:
        return "o/min" if cls._resolved_lang == "da" else "RPM"

    @classmethod
    def rpm_unit_short(cls) -> str:
        return "o/m" if cls._resolved_lang == "da" else "rpm"

    @classmethod
    def fuel_unit(cls) -> str:
        u = cls.get_effective_fuel_unit()
        if u == cls.FUEL_L100:
            return "L/100"
        if u in (cls.FUEL_MPG_UK, cls.FUEL_MPG_US):
            return "mpg"
        return "km/L"

    @classmethod
    def fuel_unit_upper(cls) -> str:
        u = cls.get_effective_fuel_unit()
        if u == cls.FUEL_L100:
            return "L/100KM"
        if u == cls.FUEL_MPG_UK:
            return "MPG UK"
        if u == cls.FUEL_MPG_US:
            return "MPG US"
        return "KM/L"

    @classmethod
    def fuel_mode_short_label(cls, mode: str) -> str:
        if mode == cls.FUEL_AUTO:
            return f"AUTO ({cls.fuel_unit()})"
        if mode == cls.FUEL_L100:
            return "L/100km"
        if mode == cls.FUEL_MPG_UK:
            return "MPG UK"
        if mode == cls.FUEL_MPG_US:
            return "MPG US"
        return "km/L"

    @classmethod
    def convert_speed(cls, kmh: float) -> float:
        return (kmh * cls.KM_TO_MI) if cls.is_miles_active() else kmh

    @classmethod
    def speed_max(cls) -> float:
        return 140.0 if cls.is_miles_active() else 220.0

    @classmethod
    def convert_dist(cls, km: float) -> float:
        return (km * cls.KM_TO_MI) if cls.is_miles_active() else km

    @classmethod
    def convert_dist_int(cls, km: int) -> int:
        return int(round(km * cls.KM_TO_MI)) if cls.is_miles_active() else int(km)

    @classmethod
    def convert_fuel_from_kml(cls, kml: float) -> float:
        if kml <= 0.05:
            return 0.0
        u = cls.get_effective_fuel_unit()
        if u == cls.FUEL_L100:
            return min(99.9, 100.0 / kml)
        if u == cls.FUEL_MPG_UK:
            return min(99.9, kml * cls.KML_TO_MPG_UK)
        if u == cls.FUEL_MPG_US:
            return min(99.9, kml * cls.KML_TO_MPG_US)
        return min(99.9, kml)

    @classmethod
    def format_fuel_from_kml(cls, kml: float, has_value: bool) -> str:
        if not has_value or kml <= 0.05:
            return "---"
        return f"{cls.convert_fuel_from_kml(kml):.1f}"

    @classmethod
    def fuel_scale_max(cls) -> float:
        u = cls.get_effective_fuel_unit()
        if u == cls.FUEL_L100:
            return 20.0
        if u == cls.FUEL_MPG_UK:
            return 85.0
        if u == cls.FUEL_MPG_US:
            return 70.0
        return 30.0

    @classmethod
    def fuel_mid_ref(cls) -> float:
        u = cls.get_effective_fuel_unit()
        if u == cls.FUEL_L100:
            return 10.0
        if u == cls.FUEL_MPG_UK:
            return 40.0
        if u == cls.FUEL_MPG_US:
            return 35.0
        return 15.0

    @classmethod
    def fuel_bar_fraction(cls, kml: float) -> float:
        if kml <= 0.05:
            return 0.0
        return max(0.0, min(1.0, cls.convert_fuel_from_kml(kml) / cls.fuel_scale_max()))

    @classmethod
    def get_sensor_name(cls, idx: int) -> str:
        keys = (
            cls.K_RPM, cls.K_COOLANT, cls.K_BATTERY, cls.K_LOAD, cls.K_SPEED,
            cls.K_INTAKE, cls.K_MAF, cls.K_THROTTLE, cls.K_MAP, cls.K_RAIL,
            cls.K_CATALYST, cls.K_EGR, cls.K_STFT, cls.K_LTFT, cls.K_BRAKE_PRESS, cls.K_STEER_ANGLE,
        )
        return cls.s(keys[idx]) if 0 <= idx < len(keys) else ""

    @classmethod
    def get_sensor_unit(cls, idx: int) -> str:
        if idx == 0:
            return cls.rpm_unit()
        if idx in (1, 5, 10):
            return "°C"
        if idx == 2:
            return "V"
        if idx in (3, 7, 11, 12, 13):
            return "%"
        if idx == 4:
            return cls.speed_unit()
        if idx == 6:
            return "g/s"
        if idx in (8, 9, 14):
            return "bar"
        if idx == 15:
            return "°"
        return ""


AppLocale.set_language(AppLocale.LANG_AUTO)


# ==============================================================================
# Mercedes S-Class MBUX-inspireret tema (rammeløs obsidian-glas topbjælke + glød)
# ==============================================================================

TAB_ACTIVE_QSS = """
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #060B16, stop:0.86 #0A162D, stop:1 #122B56);
    border: none;
    border-bottom: 2px solid #48D6FF;
    color: #F4F9FF;
    font-size: 13px;
    font-weight: bold;
    letter-spacing: 1px;
    padding: 2px 4px;
}
"""

TAB_INACTIVE_QSS = """
QPushButton {
    background: #050913;
    border: none;
    border-bottom: 1px solid #13223D;
    color: #6B82A6;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 1px;
    padding: 2px 4px;
}
QPushButton:hover {
    color: #B4CBE8;
    background: #081022;
}
"""

# ==============================================================================
# Koenigsegg SmartCenter + Pagani Milled Billet Aluminum tema (KUN 'black_solid')
# ==============================================================================

PAGANI_TAB_ACTIVE_QSS = """
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #0B0D10, stop:0.84 #151920, stop:1 #222832);
    border: none;
    border-bottom: 2.5px solid #F2F6FA;
    color: #FFFFFF;
    font-family: "DejaVu Sans", "Liberation Sans", sans-serif;
    font-size: 12px;
    font-weight: bold;
    letter-spacing: 2.6px;
    padding: 2px 4px;
}
"""

PAGANI_TAB_INACTIVE_QSS = """
QPushButton {
    background: #060709;
    border: none;
    border-bottom: 1px solid #222730;
    color: #6B7482;
    font-family: "DejaVu Sans", "Liberation Sans", sans-serif;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 2.4px;
    padding: 2px 4px;
}
QPushButton:hover {
    color: #D2DAE4;
    background: #0D1014;
}
"""


def draw_forged_carbon_bg(p: QPainter, w: float, h: float, warn: bool = False, accent_col: QColor | None = None) -> None:
    """Rå kulfiber + børstet titanium-sølv aerospace baggrund (Koenigsegg Jesko / Pagani Utopia)."""
    p.fillRect(QRectF(0, 0, w, h), QColor("#050608"))

    # Fin diagonal rå-kulfiber vævning (neutral grå/sølv — ingen kobber/guld)
    p.save()
    p.setPen(QPen(QColor(210, 220, 232, 9), 1.0))
    step = 9.0
    x = -h
    while x < w + h:
        p.drawLine(QPointF(x, 0.0), QPointF(x + h, h))
        x += step
    p.setPen(QPen(QColor(255, 255, 255, 5), 1.0))
    x = 0.0
    while x < w + h:
        p.drawLine(QPointF(x, 0.0), QPointF(x - h, h))
        x += step * 2.0
    p.restore()

    # Kølig CNC-aluminium showroom-spotlight fra top-centrum
    bg_rad = QRadialGradient(w * 0.48, h * 0.18, w * 0.65)
    bg_rad.setColorAt(0.0, QColor(150, 165, 184, 30))
    bg_rad.setColorAt(0.55, QColor(42, 48, 56, 16))
    bg_rad.setColorAt(1.0, QColor(5, 6, 8, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(bg_rad))
    p.drawRect(QRectF(0, 0, w, h))

    # Top/bund horisont (hvid/titanium normalt, Koenigsegg racing-rød ved advarsel)
    if warn:
        ar, ag, ab = 255, 42, 60
    elif accent_col is not None:
        ar, ag, ab = accent_col.red(), accent_col.green(), accent_col.blue()
    else:
        ar, ag, ab = 216, 226, 238

    top_g = QLinearGradient(0, 0, 0, 22.0)
    top_g.setColorAt(0.0, QColor(ar, ag, ab, 44 if warn else 20))
    top_g.setColorAt(1.0, QColor(ar, ag, ab, 0))
    p.setBrush(QBrush(top_g))
    p.drawRect(QRectF(0, 0, w, 22.0))

    bot_g = QLinearGradient(0, h, 0, h - 22.0)
    bot_g.setColorAt(0.0, QColor(ar, ag, ab, 38 if warn else 14))
    bot_g.setColorAt(1.0, QColor(ar, ag, ab, 0))
    p.setBrush(QBrush(bot_g))
    p.drawRect(QRectF(0, h - 22.0, w, 22.0))


def draw_pagani_plate(
    p: QPainter,
    rect: QRectF,
    hovered: bool = False,
    alert_col: QColor | None = None,
    with_rivets: bool = False,
) -> None:
    """CNC-fræset titanium-aluminium + kulfiber panel (affasede hjørner i Koenigsegg-stil)."""
    g = QLinearGradient(rect.left(), rect.top(), rect.left(), rect.bottom())
    if alert_col is not None:
        g.setColorAt(0.0, QColor(44, 10, 16, 235))
        g.setColorAt(1.0, QColor(15, 5, 8, 245))
    elif hovered:
        g.setColorAt(0.0, QColor(28, 33, 40, 238))
        g.setColorAt(1.0, QColor(12, 15, 19, 246))
    else:
        g.setColorAt(0.0, QColor(16, 19, 24, 228))
        g.setColorAt(1.0, QColor(8, 10, 13, 242))

    # Affaset oktagonal Koenigsegg SmartCenter profil (6 px skrå hjørner)
    c = 6.0 if not with_rivets else 8.0
    l, t, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
    ch = QPainterPath()
    ch.moveTo(l + c, t)
    ch.lineTo(r - c, t)
    ch.lineTo(r, t + c)
    ch.lineTo(r, b - c)
    ch.lineTo(r - c, b)
    ch.lineTo(l + c, b)
    ch.lineTo(l, b - c)
    ch.lineTo(l, t + c)
    ch.closeSubpath()

    p.setBrush(QBrush(g))
    if alert_col is not None:
        bc = QColor(alert_col.red(), alert_col.green(), alert_col.blue(), 190)
    elif hovered:
        bc = QColor(236, 242, 250, 200)
    else:
        bc = QColor(168, 180, 196, 58)
    p.setPen(QPen(bc, 1.0))
    p.drawPath(ch)

    # Børstet rå-aluminium topkant-glans
    sc = alert_col if alert_col is not None else QColor(238, 244, 252)
    spec_g = QLinearGradient(l + c + 6.0, t, r - c - 6.0, t)
    spec_g.setColorAt(0.0, QColor(sc.red(), sc.green(), sc.blue(), 0))
    spec_g.setColorAt(0.5, QColor(sc.red(), sc.green(), sc.blue(), 135 if hovered else 62))
    spec_g.setColorAt(1.0, QColor(sc.red(), sc.green(), sc.blue(), 0))
    p.setPen(QPen(QBrush(spec_g), 1.0))
    p.drawLine(QPointF(l + c + 4.0, t + 0.6), QPointF(r - c - 4.0, t + 0.6))

    # CNC-fræsede aluminium-skruer (på kronometer-plader) eller præcise hvid-sølv affasnings-markører
    if with_rivets:
        rivet_c = QColor(200, 212, 226, 150) if alert_col is None else QColor(255, 86, 98, 175)
        for rx, ry in (
            (l + 10.0, t + 10.0),
            (r - 10.0, t + 10.0),
            (l + 10.0, b - 10.0),
            (r - 10.0, b - 10.0),
        ):
            p.setPen(QPen(rivet_c, 0.85))
            p.setBrush(QColor(18, 22, 27, 235))
            p.drawEllipse(QPointF(rx, ry), 2.4, 2.4)
            p.drawLine(QPointF(rx - 1.3, ry - 0.9), QPointF(rx + 1.3, ry + 0.9))
    else:
        brk = QColor(235, 242, 250, 185 if hovered else 95) if alert_col is None else QColor(255, 76, 88, 200)
        p.setPen(QPen(brk, 1.25))
        p.drawLine(QPointF(l, t + c), QPointF(l + c, t))
        p.drawLine(QPointF(r - c, b), QPointF(r, b - c))


def draw_machined_bezel(p: QPainter, cx: float, cy: float, radius: float) -> None:
    """Pagani Utopia / Huayra CNC-fræset rå-aluminium kronometer-urkasse (koncentrisk børstet metal)."""
    outer_r = radius + 8.5
    inner_r = radius + 3.0

    # Ydre fræset aluminium-ring (børstet lys-til-skygge metal)
    ring_g = QLinearGradient(cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r)
    ring_g.setColorAt(0.0, QColor(232, 240, 248, 210))
    ring_g.setColorAt(0.28, QColor(112, 122, 134, 175))
    ring_g.setColorAt(0.52, QColor(58, 65, 74, 195))
    ring_g.setColorAt(0.78, QColor(196, 206, 218, 195))
    ring_g.setColorAt(1.0, QColor(82, 90, 100, 170))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(ring_g))
    p.drawEllipse(QPointF(cx, cy), outer_r, outer_r)

    # Dyb sort-kulfiber fordybet urskive
    face_g = QRadialGradient(cx, cy - radius * 0.25, inner_r * 1.25)
    face_g.setColorAt(0.0, QColor(26, 30, 36, 250))
    face_g.setColorAt(0.70, QColor(10, 12, 15, 255))
    face_g.setColorAt(1.0, QColor(4, 5, 7, 255))
    p.setBrush(QBrush(face_g))
    p.drawEllipse(QPointF(cx, cy), inner_r, inner_r)

    # Fin indvendig drejet stål-hårlinje + knurling-skygger
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(245, 250, 255, 115), 0.9))
    p.drawEllipse(QPointF(cx, cy), outer_r - 0.5, outer_r - 0.5)
    p.setPen(QPen(QColor(170, 182, 196, 58), 0.8))
    p.drawEllipse(QPointF(cx, cy), inner_r, inner_r)
    p.setPen(QPen(QColor(160, 174, 190, 34), 0.7))
    p.drawEllipse(QPointF(cx, cy), radius * 0.56, radius * 0.56)


def draw_hypercar_needle(
    p: QPainter,
    cx: float,
    cy: float,
    radius: float,
    angle_deg: float,
    needle_col: QColor,
    hub_radius: float = 7.0,
) -> None:
    """Ægte Pagani/Koenigsegg skelet-viser med lysende rød/hvid nålespids og CNC-fræset aluminium-nav."""
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), -math.sin(ang)
    px_n, py_n = -sa, ca

    r_tip = radius - 3.0
    r_tail = -hub_radius * 1.75
    w_base = max(2.2, hub_radius * 0.42)
    w_tip = 0.85

    tip_pt = QPointF(cx + ca * r_tip, cy + sa * r_tip)
    # Blød optisk glød langs nålen
    glow_pen = QPen(QColor(needle_col.red(), needle_col.green(), needle_col.blue(), 95), 5.0)
    glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(glow_pen)
    p.drawLine(QPointF(cx + ca * hub_radius, cy + sa * hub_radius), tip_pt)

    # Skarp tilspidset viser-krop
    needle = QPainterPath()
    needle.moveTo(cx + ca * r_tip + px_n * w_tip, cy + sa * r_tip + py_n * w_tip)
    needle.lineTo(cx + ca * r_tip - px_n * w_tip, cy + sa * r_tip - py_n * w_tip)
    needle.lineTo(cx + ca * r_tail - px_n * (w_base * 0.85), cy + sa * r_tail - py_n * (w_base * 0.85))
    needle.lineTo(cx + ca * r_tail + px_n * (w_base * 0.85), cy + sa * r_tail + py_n * (w_base * 0.85))
    needle.closeSubpath()

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(needle_col)
    p.drawPath(needle)

    # Hvid kerne-refleks i nålespidsen
    p.setPen(QPen(QColor(255, 255, 255, 210), 0.9))
    p.drawLine(QPointF(cx + ca * (hub_radius + 2.0), cy + sa * (hub_radius + 2.0)),
               QPointF(cx + ca * (r_tip - 1.5), cy + sa * (r_tip - 1.5)))

    # CNC-fræset centralt aluminium-nav med skruespor
    hub_g = QRadialGradient(cx - hub_radius * 0.3, cy - hub_radius * 0.3, hub_radius * 1.35)
    hub_g.setColorAt(0.0, QColor("#F2F6FA"))
    hub_g.setColorAt(0.55, QColor("#7E8A98"))
    hub_g.setColorAt(1.0, QColor("#252B33"))
    p.setPen(QPen(QColor("#DCE4EE"), 0.9))
    p.setBrush(QBrush(hub_g))
    p.drawEllipse(QPointF(cx, cy), hub_radius, hub_radius)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#12161C"))
    p.drawEllipse(QPointF(cx, cy), hub_radius * 0.38, hub_radius * 0.38)


def draw_segmented_bar(
    p: QPainter,
    x: float,
    y: float,
    w: float,
    h: float,
    frac: float,
    segments: int = 20,
    red_from: float = 0.82,
    active_col: QColor | None = None,
) -> None:
    """Koenigsegg Jesko SmartCluster segmenteret LED-bar (skarpe hvid/sølv segmenter + rød topzone)."""
    frac = max(0.0, min(1.0, frac))
    gap = 2.0
    sw = max(2.0, (w - gap * (segments - 1)) / float(segments))
    lit = int(round(frac * segments))
    base_c = active_col if active_col is not None else QColor("#ECF2F8")
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(segments):
        sx = x + i * (sw + gap)
        seg_f = (i + 1) / float(segments)
        is_red = (seg_f >= red_from)
        if i < lit:
            col = QColor("#FF2A3C") if is_red else base_c
        else:
            col = QColor(255, 42, 60, 34) if is_red else QColor(180, 196, 214, 30)
        p.setBrush(col)
        p.drawRoundedRect(QRectF(sx, y, sw, h), 1.0, 1.0)


def draw_pagani_pointer(p: QPainter, cx: float, cy: float, radius: float, angle_deg: float, tip_col: QColor) -> None:
    """Præcis ydre titanium-viser langs skala-kanten."""
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), -math.sin(ang)
    px_n, py_n = -sa, ca
    tip = QPointF(cx + ca * (radius - 3.5), cy + sa * (radius - 3.5))
    b1 = QPointF(cx + ca * (radius + 6.5) + px_n * 3.0, cy + sa * (radius + 6.5) + py_n * 3.0)
    b2 = QPointF(cx + ca * (radius + 6.5) - px_n * 3.0, cy + sa * (radius + 6.5) - py_n * 3.0)
    tri = QPainterPath()
    tri.moveTo(tip); tri.lineTo(b1); tri.lineTo(b2); tri.closeSubpath()
    p.setPen(QPen(QColor("#FFFFFF"), 0.8))
    p.setBrush(tip_col)
    p.drawPath(tri)



TILE_QSS = """
background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
    stop:0 #0E1A3B, stop:1 #070D21);
border: 1px solid #2A4C8F;
border-radius: 5px;
"""

TILE_ACTIVE_QSS = """
background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
    stop:0 #1E469E, stop:1 #112963);
border: 1.5px solid #69AEFF;
border-radius: 5px;
"""


def format_km_with_dots(km: int) -> str:
    s = str(max(0, int(km)))
    if len(s) <= 3:
        return s
    out = []
    rem = len(s) % 3 or 3
    out.append(s[:rem])
    for i in range(rem, len(s), 3):
        out.append(s[i : i + 3])
    return ".".join(out)


def describe_dtc(code: str) -> str:
    if not code or len(code) < 5:
        return code
    prefix = code[0]
    type_digit = code[1]
    sys_map = {
        "P": "Motor/Drivlinje",
        "C": "Chassis/ABS/EPS",
        "B": "Karrosseri/SRS",
        "U": "CAN-netværk",
    }
    sys_name = sys_map.get(prefix, "Ukendt")
    origin = "OBD" if type_digit == "0" else "Honda"
    return f"{code} ({origin} - {sys_name})"


# ==============================================================================
# Star Trek LCARS tema-hjælpere (3. tema: 'lcars') — 1:1 med LcarsTheme.java
# ==============================================================================

LCARS_BG       = QColor("#000000")
LCARS_ORANGE   = QColor("#FF9900")
LCARS_AMBER    = QColor("#F5B23B")
LCARS_GOLD     = QColor("#FFCC66")
LCARS_LAVENDER = QColor("#9999FF")
LCARS_RUST     = QColor("#B04136")
LCARS_RED      = QColor("#FF3848")
LCARS_CYAN     = QColor("#66CCFF")
LCARS_GREEN    = QColor("#6CE68A")
LCARS_TEXT     = QColor("#FFE6B8")
LCARS_MUTED    = QColor("#9E8B6E")
LCARS_WHITE    = QColor("#FFFFFF")
LCARS_PANEL_BG = QColor("#070709")
LCARS_DIM_SEG  = QColor("#2B2418")


def draw_lcars_elbow(
    p: QPainter, x: float, y: float, w: float, h: float,
    arm_w: float, bar_h: float, outer_r: float, inner_r: float,
    corner: int, color: QColor
) -> None:
    """Klassisk LCARS-albue: corner 0=TL, 1=TR, 2=BL, 3=BR."""
    o_r = min(outer_r, w * 0.5, h * 0.5)
    i_r = min(inner_r, max(0.0, w - arm_w), max(0.0, h - bar_h))
    path = QPainterPath()

    if corner == 0:  # TL
        path.moveTo(x + w, y)
        path.lineTo(x + o_r, y)
        path.arcTo(QRectF(x, y, o_r * 2.0, o_r * 2.0), 90.0, 90.0)
        path.lineTo(x, y + h)
        path.lineTo(x + arm_w, y + h)
        path.lineTo(x + arm_w, y + bar_h + i_r)
        if i_r > 0.5:
            path.arcTo(QRectF(x + arm_w, y + bar_h, i_r * 2.0, i_r * 2.0), 180.0, -90.0)
        path.lineTo(x + w, y + bar_h)
        path.closeSubpath()
    elif corner == 1:  # TR
        path.moveTo(x, y)
        path.lineTo(x + w - o_r, y)
        path.arcTo(QRectF(x + w - o_r * 2.0, y, o_r * 2.0, o_r * 2.0), 90.0, -90.0)
        path.lineTo(x + w, y + h)
        path.lineTo(x + w - arm_w, y + h)
        path.lineTo(x + w - arm_w, y + bar_h + i_r)
        if i_r > 0.5:
            path.arcTo(QRectF(x + w - arm_w - i_r * 2.0, y + bar_h, i_r * 2.0, i_r * 2.0), 0.0, 90.0)
        path.lineTo(x, y + bar_h)
        path.closeSubpath()
    elif corner == 2:  # BL
        path.moveTo(x, y)
        path.lineTo(x + arm_w, y)
        path.lineTo(x + arm_w, y + h - bar_h - i_r)
        if i_r > 0.5:
            path.arcTo(QRectF(x + arm_w, y + h - bar_h - i_r * 2.0, i_r * 2.0, i_r * 2.0), 180.0, 90.0)
        path.lineTo(x + w, y + h - bar_h)
        path.lineTo(x + w, y + h)
        path.lineTo(x + o_r, y + h)
        path.arcTo(QRectF(x, y + h - o_r * 2.0, o_r * 2.0, o_r * 2.0), 270.0, -90.0)
        path.closeSubpath()
    else:  # BR
        path.moveTo(x + w - arm_w, y)
        path.lineTo(x + w, y)
        path.lineTo(x + w, y + h - o_r)
        path.arcTo(QRectF(x + w - o_r * 2.0, y + h - o_r * 2.0, o_r * 2.0, o_r * 2.0), 0.0, -90.0)
        path.lineTo(x, y + h)
        path.lineTo(x, y + h - bar_h)
        path.lineTo(x + w - arm_w - i_r, y + h - bar_h)
        if i_r > 0.5:
            path.arcTo(QRectF(x + w - arm_w - i_r * 2.0, y + h - bar_h - i_r * 2.0, i_r * 2.0, i_r * 2.0), 270.0, 90.0)
        path.closeSubpath()

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawPath(path)


def draw_lcars_pill(
    p: QPainter, l: float, t: float, r: float, b: float,
    bg_col: QColor, label: str = "", text_col: QColor = LCARS_BG,
    text_px: int = 9, align_right: bool = False,
    round_left: bool = True, round_right: bool = True,
) -> None:
    rad = (b - t) * 0.5
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(bg_col)
    if round_left and round_right:
        p.drawRoundedRect(QRectF(l, t, r - l, b - t), rad, rad)
    else:
        rl = rad if round_left else 0.0
        rr = rad if round_right else 0.0
        path = QPainterPath()
        path.moveTo(l + rl, t)
        path.lineTo(r - rr, t)
        if rr > 0.5:
            path.arcTo(QRectF(r - rr * 2.0, t, rr * 2.0, b - t), 90.0, -180.0)
        else:
            path.lineTo(r, b)
        path.lineTo(l + rl, b)
        if rl > 0.5:
            path.arcTo(QRectF(l, t, rl * 2.0, b - t), 270.0, -180.0)
        else:
            path.lineTo(l, t)
        path.closeSubpath()
        p.drawPath(path)

    if label:
        f = QFont("DejaVu Sans")
        f.setPixelSize(text_px)
        f.setBold(True)
        p.setFont(f)
        p.setPen(text_col)
        pad_l = (rad * 0.65 + 4.0) if round_left else 6.0
        pad_r = (rad * 0.65 + 4.0) if round_right else 6.0
        align = (Qt.AlignmentFlag.AlignRight if align_right else Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignVCenter
        p.drawText(QRectF(l + pad_l, t, max(4.0, (r - l) - pad_l - pad_r), b - t), align, label)


def draw_lcars_card(
    p: QPainter, rect: QRectF, bar_col: QColor, active: bool = False, alert_col: QColor | None = None
) -> None:
    col = alert_col if alert_col is not None else (LCARS_CYAN if active else bar_col)
    l, t, ri, b = rect.left(), rect.top(), rect.right(), rect.bottom()
    bar_w = 7.0

    p.setPen(Qt.PenStyle.NoPen)
    if alert_col is not None:
        p.setBrush(QColor("#1A0709"))
    elif active:
        p.setBrush(QColor("#101822"))
    else:
        p.setBrush(LCARS_PANEL_BG)
    p.drawRoundedRect(QRectF(l + bar_w + 2.0, t, ri - (l + bar_w + 2.0), b - t), 6.0, 6.0)

    p.setBrush(col)
    p.drawRoundedRect(QRectF(l, t, bar_w, b - t), 3.5, 3.5)

    p.setBrush(QColor(col.red(), col.green(), col.blue(), 220 if alert_col is not None else 120))
    p.drawRect(QRectF(l + bar_w + 6.0, t, max(0.0, ri - l - bar_w - 14.0), 2.0))

    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(col.red(), col.green(), col.blue(), 185 if alert_col is not None else (165 if active else 55)), 1.0))
    p.drawRoundedRect(QRectF(l + bar_w + 2.5, t + 0.5, ri - l - bar_w - 3.0, b - t - 1.0), 6.0, 6.0)


def draw_lcars_page_frame(
    p: QPainter, w: float, h: float, header_title: str, right_tag: str, warn: bool = False
) -> None:
    p.fillRect(QRectF(0, 0, w, h), LCARS_BG)
    main_col = LCARS_RED if warn else LCARS_ORANGE
    sec_col = LCARS_ORANGE if warn else LCARS_GOLD

    draw_lcars_elbow(p, 4.0, 3.0, 84.0, 28.0, 12.0, 12.0, 12.0, 7.0, 0, main_col)
    draw_lcars_elbow(p, w - 88.0, 3.0, 84.0, 28.0, 12.0, 12.0, 12.0, 7.0, 1, sec_col)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(LCARS_LAVENDER)
    p.drawRect(QRectF(92.0, 3.0, 42.0, 12.0))

    tf = QFont("DejaVu Sans")
    tf.setPixelSize(10)
    tf.setBold(True)
    p.setFont(tf)
    p.setPen(sec_col)
    p.drawText(QRectF(142.0, 1.0, 320.0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, header_title)

    fm = p.fontMetrics()
    bar_start = min(w - 190.0, 150.0 + fm.horizontalAdvance(header_title))
    bar_end = w - 92.0
    if right_tag:
        p.setPen(LCARS_CYAN)
        p.drawText(QRectF(w - 260.0, 1.0, 166.0, 16.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, right_tag)
        bar_end = w - 102.0 - fm.horizontalAdvance(right_tag)
    if bar_end > bar_start + 10.0:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(main_col)
        p.drawRect(QRectF(bar_start, 3.0, bar_end - bar_start, 12.0))

    draw_lcars_elbow(p, 4.0, h - 22.0, 72.0, 19.0, 12.0, 8.0, 10.0, 5.0, 2, main_col)
    draw_lcars_elbow(p, w - 76.0, h - 22.0, 72.0, 19.0, 12.0, 8.0, 10.0, 5.0, 3, sec_col)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(LCARS_RUST)
    p.drawRect(QRectF(80.0, h - 11.0, 56.0, 8.0))
    p.setBrush(LCARS_LAVENDER)
    p.drawRect(QRectF(w - 136.0, h - 11.0, 56.0, 8.0))
    p.setBrush(QColor(255, 153, 0, 130))
    p.drawRect(QRectF(142.0, h - 8.0, max(0.0, w - 284.0), 3.0))


def draw_lcars_segmented_bar(
    p: QPainter, x: float, y: float, w: float, h: float,
    frac: float, segments: int = 14, red_from: float = 1.1, active_col: QColor = LCARS_GOLD
) -> None:
    if segments <= 0 or w <= 2.0:
        return
    f = max(0.0, min(1.0, frac))
    gap = 2.0
    sw = max(2.0, (w - gap * (segments - 1)) / float(segments))
    lit = int(round(f * segments))
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(segments):
        sx = x + i * (sw + gap)
        seg_f = (i + 1) / float(segments)
        is_red = (red_from <= 1.0 and seg_f >= red_from)
        if i < lit:
            p.setBrush(LCARS_RED if is_red else active_col)
        else:
            p.setBrush(QColor("#331418") if is_red else LCARS_DIM_SEG)
        p.drawRect(QRectF(sx, y, sw, h))


def draw_lcars_vertical_bar(
    p: QPainter, x: float, y: float, w: float, h: float,
    frac: float, segments: int = 10, red_from: float = 0.82, active_col: QColor = LCARS_ORANGE
) -> None:
    if segments <= 0 or h <= 2.0:
        return
    f = max(0.0, min(1.0, frac))
    gap = 2.0
    sh = max(2.0, (h - gap * (segments - 1)) / float(segments))
    lit = int(round(f * segments))
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(segments):
        seg_f = (i + 1) / float(segments)
        sy = y + h - (i + 1) * sh - i * gap
        is_red = (red_from <= 1.0 and seg_f >= red_from)
        if i < lit:
            p.setBrush(LCARS_RED if is_red else active_col)
        else:
            p.setBrush(QColor("#331418") if is_red else LCARS_DIM_SEG)
        p.drawRect(QRectF(x, sy, w, sh))


# ==============================================================================
# Festligt Jule-tema hjælpere (4. tema: 'xmas' — Rudolf HR-V / Julemandens Slæde)
# ==============================================================================

XMAS_BG         = QColor("#030812")
XMAS_RED        = QColor("#D92638")
XMAS_RED_BRIGHT = QColor("#FF384A")
XMAS_PINE       = QColor("#145A36")
XMAS_GREEN      = QColor("#2ECC71")
XMAS_GOLD       = QColor("#FFD166")
XMAS_SNOW       = QColor("#F4FAFF")
XMAS_ICE        = QColor("#88D8FF")
XMAS_MUTED      = QColor("#9AB4CC")
XMAS_DIM_SEG    = QColor("#1C2B3D")
XMAS_BULBS      = (QColor("#FF3B4D"), QColor("#FFD166"), QColor("#2ECC71"), QColor("#56D8FF"))


def draw_xmas_garland(p: QPainter, w: float, top_y: float, bulbs: int = 20) -> None:
    if bulbs < 4 or w <= 20.0:
        return
    step = w / float(bulbs)
    path = QPainterPath()
    path.moveTo(0.0, top_y)
    for i in range(bulbs):
        x0 = i * step
        x1 = (i + 1) * step
        xm = (x0 + x1) * 0.5
        path.quadTo(xm, top_y + 11.0, x1, top_y)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#1E6E42"), 2.0))
    p.drawPath(path)

    phase = int(time.monotonic() * 1000 // 450) % 2
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(bulbs):
        bx = (i + 0.5) * step
        by = top_y + 8.5
        col = XMAS_BULBS[i % len(XMAS_BULBS)]
        bright = ((i + phase) % 2 == 0)
        p.setBrush(QColor(col.red(), col.green(), col.blue(), 72 if bright else 24))
        p.drawEllipse(QPointF(bx, by), 9.5 if bright else 6.0, 9.5 if bright else 6.0)
        p.setBrush(QColor(col.red(), col.green(), col.blue(), 255 if bright else 155))
        p.drawEllipse(QPointF(bx, by), 3.6, 3.6)
        if bright:
            p.setBrush(QColor(255, 255, 255, 205))
            p.drawEllipse(QPointF(bx - 1.0, by - 1.0), 1.2, 1.2)


def draw_xmas_snowfall(p: QPainter, w: float, h: float, count: int = 26) -> None:
    t = time.monotonic() % 600.0
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(count):
        seed_x = ((i * 97 + 23) % 100) / 100.0
        seed_y = ((i * 53 + 11) % 100) / 100.0
        speed = 16.0 + (i % 5) * 6.5
        sway = math.sin(t * (1.1 + (i % 4) * 0.35) + i * 1.7) * (7.0 + (i % 3) * 4.0)
        sx = (seed_x * w + sway + w) % w
        sy = (seed_y * h + t * speed) % h
        rad = 1.4 + (i % 3) * 0.9
        p.setBrush(QColor(240, 248, 255, 105 + (i % 4) * 35))
        p.drawEllipse(QPointF(sx, sy), rad, rad)


def draw_xmas_card(p: QPainter, rect: QRectF, accent_col: QColor, active: bool = False, alert_col: QColor | None = None) -> None:
    col = alert_col if alert_col is not None else (XMAS_GOLD if active else accent_col)
    p.setPen(Qt.PenStyle.NoPen)
    if alert_col is not None:
        p.setBrush(QColor(40, 9, 14, 232))
    elif active:
        p.setBrush(QColor(19, 38, 56, 232))
    else:
        p.setBrush(QColor(9, 21, 36, 226))
    p.drawRoundedRect(rect, 9.0, 9.0)

    p.setBrush(col)
    p.drawRoundedRect(QRectF(rect.left(), rect.top() + 4.0, 4.5, rect.height() - 8.0), 2.2, 2.2)

    p.setBrush(QColor(244, 250, 255, 85))
    p.drawRect(QRectF(rect.left() + 10.0, rect.top() + 0.5, max(0.0, rect.width() - 20.0), 1.5))

    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(col.red(), col.green(), col.blue(), 220 if alert_col is not None else (200 if active else 120)), 1.5 if alert_col is not None else 1.1))
    p.drawRoundedRect(rect, 9.0, 9.0)


def draw_xmas_page_frame(p: QPainter, w: float, h: float, title: str, right_tag: str, warn: bool = False) -> None:
    p.fillRect(QRectF(0, 0, w, h), XMAS_BG)
    draw_xmas_snowfall(p, w, h, 22)
    draw_xmas_garland(p, w, 2.0, 18)
    f = QFont("DejaVu Sans")
    f.setBold(True)
    f.setPixelSize(10)
    p.setFont(f)
    p.setPen(XMAS_RED_BRIGHT if warn else XMAS_GOLD)
    p.drawText(QRectF(14.0, 13.0, 380.0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"★ {title}")
    if right_tag:
        p.setPen(XMAS_SNOW)
        p.drawText(QRectF(w - 220.0, 13.0, 206.0, 16.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{right_tag} ❄")


def draw_xmas_bar(
    p: QPainter, x: float, y: float, w: float, h: float,
    frac: float, segments: int = 14, candy_cane: bool = False, active_col: QColor = XMAS_GOLD
) -> None:
    if segments <= 0 or w <= 2.0:
        return
    f = max(0.0, min(1.0, frac))
    gap = 2.0
    sw = max(2.0, (w - gap * (segments - 1)) / float(segments))
    lit = int(round(f * segments))
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(segments):
        sx = x + i * (sw + gap)
        if i < lit:
            p.setBrush((XMAS_RED_BRIGHT if i % 2 == 0 else XMAS_SNOW) if candy_cane else active_col)
        else:
            p.setBrush(XMAS_DIM_SEG)
        p.drawRoundedRect(QRectF(sx, y, sw, h), 1.5, 1.5)


# ==============================================================================
# Klikbar Honda Tile (til HOVED-kort og SENSORER-felter)
# ==============================================================================

class ClickableFrame(QFrame):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class ClickableLabel(QLabel):
    clicked = pyqtSignal()

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


# ==============================================================================
# S-Class MBUX Live-Graf (SensorGraphWidget)
# ==============================================================================

class SensorGraphWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.values: list[float] = []
        self.window_seconds = 60
        self.unit = ""
        self.hypercar_mode = True
        self.lcars_mode = False
        self.xmas_mode = False

    def set_theme(self, theme: str) -> None:
        nxt_lc = (theme == "lcars")
        nxt_xm = (theme == "xmas")
        nxt_hc = (theme == "black_solid")
        if nxt_hc != self.hypercar_mode or nxt_lc != self.lcars_mode or nxt_xm != self.xmas_mode:
            self.hypercar_mode = nxt_hc
            self.lcars_mode = nxt_lc
            self.xmas_mode = nxt_xm
            self.update()

    def set_data(self, data: list[float], window_sec: int, unit_label: str) -> None:
        self.values = list(data)
        self.window_seconds = window_sec
        self.unit = unit_label or ""
        self.update()

    def paintEvent(self, event):
        w = float(self.width())
        h = float(self.height())
        if w <= 0 or h <= 0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hc = self.hypercar_mode
        lc = self.lcars_mode
        xm = self.xmas_mode
        if lc:
            draw_lcars_page_frame(p, w, h, "LIVE TELEMETRI-GRAF", "SCAN ACTIVE", False)
        elif xm:
            draw_xmas_page_frame(p, w, h, "LIVE JULE-GRAF", "SLÆDE-DATA", False)
        elif hc:
            draw_forged_carbon_bg(p, w, h)
        else:
            p.fillRect(QRectF(0, 0, w, h), QColor("#02050B"))

            # Subtil MBUX horisont-glød i bunden
            bot_g = QLinearGradient(0, h, 0, h - 32.0)
            bot_g.setColorAt(0.0, QColor(42, 168, 255, 24))
            bot_g.setColorAt(1.0, QColor(42, 168, 255, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(bot_g))
            p.drawRect(QRectF(0, h - 32.0, w, 32.0))

        pad_left = 74.0 if (lc or xm) else 68.0
        pad_right = 22.0 if (lc or xm) else 18.0
        pad_top = 32.0 if xm else (26.0 if lc else 14.0)
        pad_bottom = 36.0 if (lc or xm) else 32.0

        chart_w = w - pad_left - pad_right
        chart_h = h - pad_top - pad_bottom
        if chart_w <= 10 or chart_h <= 10:
            return

        chart_rect = QRectF(pad_left, pad_top, chart_w, chart_h)

        if lc:
            draw_lcars_card(p, chart_rect, LCARS_ORANGE, False, None)
        elif xm:
            draw_xmas_card(p, chart_rect, XMAS_RED, False, None)
        elif hc:
            draw_pagani_plate(p, chart_rect, hovered=False, with_rivets=True)
        else:
            # Obsidian-glas grafkort
            card_g = QLinearGradient(pad_left, pad_top, pad_left, pad_top + chart_h)
            card_g.setColorAt(0.0, QColor(10, 18, 34, 215))
            card_g.setColorAt(1.0, QColor(5, 10, 20, 230))
            p.setBrush(QBrush(card_g))
            p.setPen(QPen(QColor(82, 146, 224, 58), 1.0))
            p.drawRoundedRect(chart_rect, 8.0, 8.0)

            # Øvre refleks-kant
            p.setPen(QPen(QColor(175, 225, 255, 38), 1.0))
            p.drawLine(QPointF(pad_left + 10.0, pad_top + 0.5), QPointF(pad_left + chart_w - 10.0, pad_top + 0.5))

        font = QFont("DejaVu Sans" if (hc or lc) else "Sans Serif")
        font.setPixelSize(11 if (hc or lc) else 12)
        font.setBold(True)
        p.setFont(font)
        p.setPen(LCARS_GOLD if lc else (QColor("#788392") if hc else QColor("#6E89B0")))

        # X-akse tidsmærker
        xl_y = h - 34.0 if lc else h - 25.0
        p.drawText(QRectF(pad_left + (10.0 if lc else 0.0), xl_y, 100.0, 20.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   "-1 MIN" if self.window_seconds == 60 else "-5 MIN")
        p.drawText(QRectF(pad_left + chart_w / 2.0 - 60.0, xl_y, 120.0, 20.0),
                   Qt.AlignmentFlag.AlignCenter,
                   "-30 SEK" if self.window_seconds == 60 else "-2,5 MIN")
        p.setPen(LCARS_CYAN if lc else (QColor("#F4F8FC") if hc else QColor("#82DCFF")))
        p.drawText(QRectF(w - pad_right - 50.0, xl_y, 50.0, 20.0),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                   "NU")

        if len(self.values) < 2:
            p.setPen(LCARS_AMBER if lc else (QColor("#8A96A6") if hc else QColor("#7E9AC2")))
            wait_f = QFont("DejaVu Sans" if (hc or lc) else "Sans Serif")
            wait_f.setPixelSize(14 if (hc or lc) else 15)
            p.setFont(wait_f)
            p.drawText(chart_rect, Qt.AlignmentFlag.AlignCenter, "Indsamler live-data...")
            return

        min_val = min(self.values)
        max_val = max(self.values)
        val_range = max_val - min_val
        if val_range < 0.5:
            min_val -= 1.0
            max_val += 1.0
        else:
            margin = val_range * 0.12
            min_val -= margin
            max_val += margin
        val_range = max_val - min_val

        # Vandrette hårtynde gitterlinjer og Y-akse tal
        grid_lines = 4
        y_font = QFont("DejaVu Sans" if (hc or lc) else "Sans Serif")
        y_font.setPixelSize(12 if (hc or lc) else 13)
        y_font.setBold(True)
        p.setFont(y_font)
        for i in range(grid_lines + 1):
            ratio = i / grid_lines
            y = pad_top + chart_h - (ratio * chart_h)
            if 0 < i < grid_lines:
                grid_c = QColor(255, 178, 59, 65) if lc else (QColor(175, 190, 208, 38) if hc else QColor(72, 122, 194, 42))
                p.setPen(QPen(grid_c, 1.0, Qt.PenStyle.DashLine))
                p.drawLine(QPointF(pad_left + (12.0 if lc else 4.0), y), QPointF(w - pad_right - 4.0, y))
            val = min_val + ratio * val_range
            label = f"{val:.1f}" if val_range < 10.0 else f"{val:.0f}"
            p.setPen(LCARS_GOLD if lc else (QColor("#A8B4C2") if hc else QColor("#8AA6CC")))
            p.drawText(QRectF(4.0, y - 11.0, pad_left - 12.0, 22.0),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       label)

        # Vertikale tids-gitterlinjer i Koenigsegg/LCARS-tilstand
        if hc or lc:
            for vf in (0.25, 0.50, 0.75):
                vx = pad_left + chart_w * vf
                vc = QColor(153, 153, 255, 35) if lc else QColor(175, 190, 208, 22)
                p.setPen(QPen(vc, 1.0, Qt.PenStyle.DotLine))
                p.drawLine(QPointF(vx, pad_top + 6.0), QPointF(vx, pad_top + chart_h - 6.0))

        # Kurve (højrejusteret så nyeste måling altid er ved "NU")
        n = len(self.values)
        inner_l = pad_left + (12.0 if lc else 4.0)
        inner_r = w - pad_right - 6.0
        inner_w = max(10.0, inner_r - inner_l)
        step_x = inner_w / float(max(1, self.window_seconds - 1))
        start_x = inner_r - ((n - 1) * step_x)
        if start_x < inner_l:
            start_x = inner_l

        line_path = QPainterPath()
        fill_path = QPainterPath()
        last_x = start_x
        last_y = pad_top + chart_h - 2.0

        for i, v in enumerate(self.values):
            x = start_x + i * step_x
            norm = max(0.0, min(1.0, (v - min_val) / val_range))
            y = pad_top + chart_h - 4.0 - (norm * (chart_h - 8.0))
            if i == 0:
                line_path.moveTo(x, y)
                fill_path.moveTo(x, pad_top + chart_h - 1.0)
                fill_path.lineTo(x, y)
            else:
                line_path.lineTo(x, y)
                fill_path.lineTo(x, y)
            last_x = x
            last_y = y

        fill_path.lineTo(last_x, pad_top + chart_h - 1.0)
        fill_path.closeSubpath()

        if lc or xm:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 209, 102, 42) if xm else QColor(102, 204, 255, 38))
            p.drawPath(fill_path)

            p.setBrush(Qt.BrushStyle.NoBrush)
            lp = QPen(XMAS_GOLD if xm else LCARS_CYAN, 2.6)
            lp.setCapStyle(Qt.PenCapStyle.RoundCap)
            lp.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(lp)
            p.drawPath(line_path)

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(XMAS_RED_BRIGHT if xm else LCARS_ORANGE)
            p.drawEllipse(QPointF(last_x, last_y), 6.5, 6.5)
            p.setBrush(LCARS_WHITE)
            p.drawEllipse(QPointF(last_x, last_y), 3.0, 3.0)
            return

        area_g = QLinearGradient(0, pad_top, 0, pad_top + chart_h)
        if hc:
            area_g.setColorAt(0.0, QColor(232, 240, 248, 72))
            area_g.setColorAt(0.65, QColor(142, 156, 174, 24))
            area_g.setColorAt(1.0, QColor(20, 24, 30, 0))
        else:
            area_g.setColorAt(0.0, QColor(62, 206, 255, 86))
            area_g.setColorAt(0.65, QColor(34, 126, 232, 32))
            area_g.setColorAt(1.0, QColor(12, 36, 78, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(area_g))
        p.drawPath(fill_path)

        p.setBrush(Qt.BrushStyle.NoBrush)
        glow_pen = QPen(QColor(224, 236, 248, 74) if hc else QColor(68, 214, 255, 80), 6.0)
        glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        glow_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(glow_pen)
        p.drawPath(line_path)

        core_pen = QPen(QColor("#F4F8FC") if hc else QColor("#6BE2FF"), 2.4)
        core_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        core_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(core_pen)
        p.drawPath(line_path)

        halo = QRadialGradient(last_x, last_y, 13.0)
        if hc:
            halo.setColorAt(0.0, QColor(255, 255, 255, 235))
            halo.setColorAt(0.42, QColor(255, 42, 60, 125))
            halo.setColorAt(1.0, QColor(255, 42, 60, 0))
        else:
            halo.setColorAt(0.0, QColor(150, 240, 255, 220))
            halo.setColorAt(0.45, QColor(56, 204, 255, 90))
            halo.setColorAt(1.0, QColor(56, 204, 255, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(QPointF(last_x, last_y), 13.0, 13.0)

        p.setBrush(QColor("#FFFFFF") if hc else QColor("#F4FCFF"))
        p.drawEllipse(QPointF(last_x, last_y), 3.6, 3.6)


# ==============================================================================
# Mercedes S-Class MBUX Sensor-side (Alle 14 sensorer: 3 Hero-ure + 11 Glas-kort)
# ==============================================================================

class SClassSensorsWidget(QWidget):
    sensor_clicked = pyqtSignal(int)
    obd_clicked = pyqtSignal()

    OBD_CARD_ID = -100

    # (sensor_idx, uppercase_label, unit, min_v, max_v, decimals, bipolar)
    HERO_SPECS = [
        (0, "MOTOR · RPM", "o/min", 0.0, 7000.0, 0, False),
        (1, "KØLEVAND", "°C", 40.0, 120.0, 0, False),
        (2, "BATTERI", "V", 10.0, 16.0, 1, False),
    ]

    GRID_ROWS = [
        [
            (4, "HASTIGHED", "km/t", 0.0, 220.0, 0, False),
            (3, "BELASTNING", "%", 0.0, 100.0, 0, False),
            (7, "GASSPJÆLD", "%", 0.0, 100.0, 0, False),
            (6, "LUFT · MAF", "g/s", 0.0, 120.0, 1, False),
        ],
        [
            (8, "TRYK · MAP", "bar", 0.0, 2.5, 2, False),
            (9, "RAIL-TRYK", "bar", 0.0, 1800.0, 0, False),
            (5, "INDSUGNING", "°C", -10.0, 80.0, 0, False),
            (10, "KATALYSATOR", "°C", 100.0, 900.0, 0, False),
        ],
        [
            (11, "EGR-VENTIL", "%", 0.0, 100.0, 0, False),
            (12, "FUEL TRIM · KORT", "%", -25.0, 25.0, 1, True),
            (13, "FUEL TRIM · LANG", "%", -25.0, 25.0, 1, True),
            (OBD_CARD_ID, "OBD · FEJLKODER", "", 0.0, 1.0, 0, False),
        ],
    ]

    INT_HERO_SPECS = [
        (0, "MOTOR · RPM", "o/min", 0.0, 7000.0, 0, False),
        (4, "HASTIGHED", "km/t", 0.0, 220.0, 0, False),
        (1, "KØLEVAND", "°C", 40.0, 120.0, 0, False),
    ]

    INT_SUB_SPECS = [
        (5, "INDSUGNING", "°C", -10.0, 80.0, 0, False),
        (14, "BREMSETRYK", "bar", 0.0, 100.0, 0, False),
        (15, "RATVINKEL", "°", -540.0, 540.0, 1, True),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.has_data = False
        self.target_vals = [0.0] * 16
        self.display_vals = [0.0] * 16
        self.histories: list[list[float]] = [[] for _ in range(16)]
        self.hover_sensor = -1
        self._hit_rects: list[tuple[int, QRectF]] = []
        self._first_update = True
        self.obd_state = "idle"  # "idle" | "ok" | "fault"
        self.obd_fault_count = 0
        self.hypercar_mode = True
        self.lcars_mode = False
        self.xmas_mode = False
        self.internal_can_mode = False

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(33)
        self._anim_timer.timeout.connect(self._on_anim_tick)
        self.last_tick = time.monotonic()

    def set_internal_can_mode(self, internal: bool) -> None:
        if bool(internal) != self.internal_can_mode:
            self.internal_can_mode = bool(internal)
            self.hover_sensor = -1
            self.update()

    def set_theme(self, theme: str) -> None:
        nxt_lc = (theme == "lcars")
        nxt_xm = (theme == "xmas")
        nxt_hc = (theme == "black_solid")
        if nxt_hc != self.hypercar_mode or nxt_lc != self.lcars_mode or nxt_xm != self.xmas_mode:
            self.hypercar_mode = nxt_hc
            self.lcars_mode = nxt_lc
            self.xmas_mode = nxt_xm
            self.update()

    def set_obd_status(self, state: str, fault_count: int = 0) -> None:
        self.obd_state = state
        self.obd_fault_count = max(0, int(fault_count))
        self.update()

    def update_values(self, vals: list[float], histories: list[deque[float]] | None = None) -> None:
        if len(vals) < 14:
            return
        self.has_data = True
        padded = [float(v) for v in vals[:16]]
        while len(padded) < 16:
            padded.append(0.0)
        self.target_vals = padded
        if histories is not None:
            hl = [list(h)[-24:] for h in histories[:16]]
            while len(hl) < 16:
                hl.append([])
            self.histories = hl
        if self._first_update:
            self._first_update = False
            self.display_vals = list(self.target_vals)
            self.update()
        else:
            if not self._anim_timer.isActive():
                self.last_tick = time.monotonic()
                self._anim_timer.start()
            self.update()

    def set_waiting(self) -> None:
        self.has_data = False
        self._first_update = True
        self._anim_timer.stop()
        self.update()

    @staticmethod
    def _spec_label(idx: int, fallback: str) -> str:
        s = AppLocale.get_sensor_name(idx)
        return s if s else fallback

    @staticmethod
    def _spec_unit(idx: int, fallback: str) -> str:
        u = AppLocale.get_sensor_unit(idx)
        return u if u else fallback

    @staticmethod
    def _spec_disp_val(idx: int, v: float) -> float:
        return AppLocale.convert_speed(v) if idx == 4 else v

    @staticmethod
    def _spec_vmax(idx: int, vmax: float) -> float:
        return AppLocale.speed_max() if idx == 4 else vmax

    def _on_anim_tick(self) -> None:
        now = time.monotonic()
        dt = min(0.1, now - self.last_tick)
        self.last_tick = now
        rate = min(1.0, dt * 10.0)
        still_moving = False
        for i in range(16):
            diff = self.target_vals[i] - self.display_vals[i]
            if abs(diff) > 0.02:
                self.display_vals[i] += diff * rate
                still_moving = True
            else:
                self.display_vals[i] = self.target_vals[i]
        if not still_moving:
            self._anim_timer.stop()
        self.update()

    def _compute_rects(self, w: float, h: float) -> tuple[list[tuple[tuple, QRectF]], list[tuple[tuple, QRectF]]]:
        pad_x = 12.0
        pad_top = 10.0
        pad_bot = 10.0
        gap_x = 8.0
        gap_y = 8.0

        hero_h = max(136.0, min(158.0, (h - pad_top - pad_bot) * 0.365))
        hero_w = (w - pad_x * 2.0 - gap_x * 2.0) / 3.0
        heroes = []
        for col, spec in enumerate(self.HERO_SPECS):
            rx = pad_x + col * (hero_w + gap_x)
            heroes.append((spec, QRectF(rx, pad_top, hero_w, hero_h)))

        grid_top = pad_top + hero_h + 10.0
        grid_h = h - grid_top - pad_bot
        row_h = (grid_h - gap_y * 2.0) / 3.0
        cards = []
        for r_idx, row_specs in enumerate(self.GRID_ROWS):
            ncols = len(row_specs)
            cw = (w - pad_x * 2.0 - gap_x * (ncols - 1)) / float(ncols)
            ry = grid_top + r_idx * (row_h + gap_y)
            for c_idx, spec in enumerate(row_specs):
                rx = pad_x + c_idx * (cw + gap_x)
                cards.append((spec, QRectF(rx, ry, cw, row_h)))
        return heroes, cards

    def mouseMoveEvent(self, event):
        pt = event.position()
        hit = -1
        for idx, rect in self._hit_rects:
            if rect.contains(pt):
                hit = idx
                break
        if hit != self.hover_sensor:
            self.hover_sensor = hit
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        if self.hover_sensor != -1:
            self.hover_sensor = -1
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pt = event.position()
            for idx, rect in self._hit_rects:
                if rect.contains(pt):
                    if idx == self.OBD_CARD_ID:
                        self.obd_clicked.emit()
                    else:
                        self.sensor_clicked.emit(idx)
                    break
        super().mousePressEvent(event)

    def _format_val(self, val: float, decimals: int, bipolar: bool) -> str:
        if not self.has_data:
            return "---"
        if bipolar:
            return f"{val:+.{decimals}f}"
        return f"{val:.{decimals}f}"

    def paintEvent(self, event):
        w = float(self.width())
        h = float(self.height())
        if w <= 0 or h <= 0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        # 1. Baggrund (LCARS / Jul / Koenigsegg-Pagani / MBUX)
        warn = self.has_data and (self.target_vals[1] > HIGH_TEMP_THRESHOLD or (not self.internal_can_mode and self.target_vals[2] < 11.8))
        if self.lcars_mode:
            self._paint_lcars_sensors(p, w, h, warn)
            return
        if self.xmas_mode:
            self._paint_xmas_sensors(p, w, h, warn)
            return
        if self.hypercar_mode:
            self._paint_hypercar_sensors(p, w, h, warn)
            return

        p.fillRect(QRectF(0, 0, w, h), QColor("#02050B"))
        bg_rad = QRadialGradient(w * 0.50, h * 0.24, w * 0.62)
        bg_rad.setColorAt(0.0, QColor(14, 34, 68, 70))
        bg_rad.setColorAt(0.55, QColor(6, 15, 32, 30))
        bg_rad.setColorAt(1.0, QColor(2, 5, 11, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(bg_rad))
        p.drawRect(QRectF(0, 0, w, h))

        # 2. MBUX Active Ambient Lighting (skifter til varm rød ved høj kølevandstemp eller lav spænding)
        amb_r, amb_g, amb_b = (255, 62, 62) if warn else (48, 188, 255)

        top_g = QLinearGradient(0, 0, 0, 26.0)
        top_g.setColorAt(0.0, QColor(amb_r, amb_g, amb_b, 44 if warn else 28))
        top_g.setColorAt(1.0, QColor(amb_r, amb_g, amb_b, 0))
        p.setBrush(QBrush(top_g))
        p.drawRect(QRectF(0, 0, w, 26.0))

        bot_g = QLinearGradient(0, h, 0, h - 26.0)
        bot_g.setColorAt(0.0, QColor(amb_r, amb_g, amb_b, 38 if warn else 22))
        bot_g.setColorAt(1.0, QColor(amb_r, amb_g, amb_b, 0))
        p.setBrush(QBrush(bot_g))
        p.drawRect(QRectF(0, h - 26.0, w, 26.0))

        # 3. Beregn layout og gem hit-rektangler
        if self.internal_can_mode:
            pad_x, pad_top, pad_bot, gap_x = 12.0, 10.0, 10.0, 8.0
            hero_h = max(176.0, (h - pad_top - pad_bot - 12.0) * 0.54)
            hero_w = (w - pad_x * 2.0 - gap_x * 2.0) / 3.0
            sub_top = pad_top + hero_h + 12.0
            sub_h = h - sub_top - pad_bot
            self._hit_rects = []
            for col, spec in enumerate(self.INT_HERO_SPECS):
                rect = QRectF(pad_x + col * (hero_w + gap_x), pad_top, hero_w, hero_h)
                self._hit_rects.append((spec[0], rect))
                self._draw_hero_dial(p, spec, rect)
            for col, spec in enumerate(self.INT_SUB_SPECS):
                rect = QRectF(pad_x + col * (hero_w + gap_x), sub_top, hero_w, sub_h)
                self._hit_rects.append((spec[0], rect))
                self._draw_telemetry_card(p, spec, rect)
            return

        heroes, cards = self._compute_rects(w, h)
        self._hit_rects = [(spec[0], rect) for spec, rect in heroes] + [(spec[0], rect) for spec, rect in cards]

        for spec, rect in heroes:
            self._draw_hero_dial(p, spec, rect)
        for spec, rect in cards:
            if spec[0] == self.OBD_CARD_ID:
                self._draw_obd_card(p, rect)
            else:
                self._draw_telemetry_card(p, spec, rect)

    # ------------------------------------------------------------------
    # KOENIGSEGG SMARTCENTER + PAGANI BILLET ALUMINUM SENSOR-COCKPIT
    # ------------------------------------------------------------------

    def _paint_xmas_sensors(self, p: QPainter, w: float, h: float, warn: bool) -> None:
        draw_xmas_page_frame(
            p, w, h,
            "JULE-TELEMETRI // 6 HARDWARE-SENSORER" if self.internal_can_mode else "JULE-TELEMETRI // SLÆDE-SYSTEMER",
            "INTERN CAN" if self.internal_can_mode else "OBD-II LIVE",
            warn,
        )
        pad_x, pad_top, pad_bot, gap_x, gap_y = 14.0, 32.0, 10.0, 8.0, 7.0
        avail_h = h - pad_top - pad_bot
        hero_w = (w - pad_x * 2.0 - gap_x * 2.0) / 3.0
        hero_cols = (XMAS_RED, XMAS_GOLD, XMAS_GREEN)

        if self.internal_can_mode:
            self._hit_rects = []
            row_h = (avail_h - 12.0) * 0.5
            sub_cols = (XMAS_PINE, XMAS_RED, XMAS_GOLD)
            for row_i, (specs, cols) in enumerate(((self.INT_HERO_SPECS, hero_cols), (self.INT_SUB_SPECS, sub_cols))):
                ry = pad_top + row_i * (row_h + 12.0)
                for col, spec in enumerate(specs):
                    rect = QRectF(pad_x + col * (hero_w + gap_x), ry, hero_w, row_h)
                    self._hit_rects.append((spec[0], rect))
                    idx, label, unit, vmin, vmax, dec, bip = spec
                    label = self._spec_label(idx, label)
                    unit = self._spec_unit(idx, unit)
                    vmax = self._spec_vmax(idx, vmax)
                    raw, val = self.target_vals[idx], self._spec_disp_val(idx, self.display_vals[idx])
                    disp_raw = self._spec_disp_val(idx, raw)
                    alert = XMAS_RED_BRIGHT if (self.has_data and ((idx == 0 and raw >= 5800) or (idx == 1 and raw > HIGH_TEMP_THRESHOLD))) else None
                    draw_xmas_card(p, rect, cols[col], self.hover_sensor == idx, alert)
                    x0, x1 = rect.left() + 14.0, rect.right() - 12.0
                    f = QFont("DejaVu Sans"); f.setBold(True); f.setPixelSize(11); p.setFont(f)
                    p.setPen(XMAS_RED_BRIGHT if alert else XMAS_GOLD)
                    p.drawText(QRectF(x0, rect.top() + 8.0, x1 - x0, 18.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
                    f.setPixelSize(34); p.setFont(f); p.setPen(XMAS_RED_BRIGHT if alert else XMAS_SNOW)
                    p.drawText(QRectF(x0, rect.top() + 34.0, x1 - x0 - 44.0, 44.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._format_val(disp_raw, dec, bip))
                    f.setPixelSize(12); p.setFont(f); p.setPen(XMAS_ICE)
                    p.drawText(QRectF(x0, rect.top() + 48.0, x1 - x0, 26.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)
                    frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
                    draw_xmas_bar(p, x0, rect.bottom() - 26.0, x1 - x0, 12.0, frac, 16, idx == 0, XMAS_GREEN if cols[col] == XMAS_PINE else cols[col])
            return

        hero_h = max(94.0, min(114.0, avail_h * 0.305))

        self._hit_rects = []
        for col, spec in enumerate(self.HERO_SPECS):
            rx = pad_x + col * (hero_w + gap_x)
            rect = QRectF(rx, pad_top, hero_w, hero_h)
            self._hit_rects.append((spec[0], rect))
            idx, label, unit, vmin, vmax, dec, bip = spec
            label = self._spec_label(idx, label)
            unit = self._spec_unit(idx, unit)
            vmax = self._spec_vmax(idx, vmax)
            raw, val = self.target_vals[idx], self._spec_disp_val(idx, self.display_vals[idx])
            disp_raw = self._spec_disp_val(idx, raw)
            alert = XMAS_RED_BRIGHT if (self.has_data and ((idx == 0 and raw >= 5800) or (idx == 1 and raw > HIGH_TEMP_THRESHOLD) or (idx == 2 and raw < 11.8))) else None
            draw_xmas_card(p, rect, hero_cols[col], self.hover_sensor == idx, alert)
            x0, x1 = rect.left() + 13.0, rect.right() - 10.0
            f = QFont("DejaVu Sans"); f.setBold(True); f.setPixelSize(10); p.setFont(f)
            p.setPen(XMAS_RED_BRIGHT if alert else XMAS_GOLD)
            p.drawText(QRectF(x0, rect.top() + 5.0, x1 - x0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
            f.setPixelSize(29); p.setFont(f); p.setPen(XMAS_RED_BRIGHT if alert else XMAS_SNOW)
            p.drawText(QRectF(x0, rect.top() + 24.0, x1 - x0 - 44.0, 36.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._format_val(disp_raw, dec, bip))
            f.setPixelSize(11); p.setFont(f); p.setPen(XMAS_ICE)
            p.drawText(QRectF(x0, rect.top() + 34.0, x1 - x0, 24.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)
            frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
            draw_xmas_bar(p, x0, rect.bottom() - 22.0, x1 - x0, 11.0, frac, 16, idx == 0, hero_cols[col])

        grid_top = pad_top + hero_h + gap_y
        row_h = (h - pad_bot - grid_top - gap_y * 2.0) / 3.0
        cw = (w - pad_x * 2.0 - gap_x * 3.0) / 4.0
        for r_idx, row_specs in enumerate(self.GRID_ROWS):
            ry = grid_top + r_idx * (row_h + gap_y)
            for c_idx, spec in enumerate(row_specs):
                rx = pad_x + c_idx * (cw + gap_x)
                rect = QRectF(rx, ry, cw, row_h)
                self._hit_rects.append((spec[0], rect))
                if spec[0] == self.OBD_CARD_ID:
                    hov = (self.hover_sensor == self.OBD_CARD_ID)
                    bg = XMAS_RED_BRIGHT if self.obd_state == "fault" else (XMAS_PINE if self.obd_state == "ok" else (XMAS_GOLD if hov else XMAS_RED))
                    p.setBrush(bg); p.setPen(QPen(XMAS_GOLD, 2.0)); p.drawRoundedRect(rect, 11.0, 11.0)
                    f = QFont("DejaVu Sans"); f.setBold(True); f.setPixelSize(10); p.setFont(f)
                    p.setPen(QColor("#000000") if hov else XMAS_GOLD)
                    p.drawText(QRectF(rect.left(), rect.top() + 10.0, rect.width(), 18.0), Qt.AlignmentFlag.AlignCenter, "★ " + AppLocale.s(AppLocale.K_OBD_TITLE))
                    f.setPixelSize(12); p.setFont(f); p.setPen(QColor("#000000") if hov else XMAS_SNOW)
                    st = f"{self.obd_fault_count} {AppLocale.s(AppLocale.K_OBD_FAULTS)}" if self.obd_state == "fault" else (AppLocale.s(AppLocale.K_OBD_ALL_OK) if self.obd_state == "ok" else AppLocale.s(AppLocale.K_OBD_SCAN_ALL))
                    p.drawText(QRectF(rect.left(), rect.top() + 30.0, rect.width(), 22.0), Qt.AlignmentFlag.AlignCenter, st)
                else:
                    idx, label, unit, vmin, vmax, dec, bip = spec
                    label = self._spec_label(idx, label)
                    unit = self._spec_unit(idx, unit)
                    vmax = self._spec_vmax(idx, vmax)
                    raw, val = self.target_vals[idx], self._spec_disp_val(idx, self.display_vals[idx])
                    disp_raw = self._spec_disp_val(idx, raw)
                    acc = XMAS_RED if (r_idx + c_idx) % 3 == 0 else (XMAS_PINE if (r_idx + c_idx) % 3 == 1 else XMAS_GOLD)
                    alert = XMAS_RED_BRIGHT if (self.has_data and idx == 10 and raw > 800.0) else None
                    draw_xmas_card(p, rect, acc, self.hover_sensor == idx, alert)
                    x0, x1 = rect.left() + 12.0, rect.right() - 8.0
                    f = QFont("DejaVu Sans"); f.setBold(True); f.setPixelSize(9); p.setFont(f)
                    p.setPen(XMAS_RED_BRIGHT if alert else XMAS_GOLD)
                    p.drawText(QRectF(x0, rect.top() + 4.0, x1 - x0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
                    f.setPixelSize(19); p.setFont(f); p.setPen(XMAS_RED_BRIGHT if alert else XMAS_SNOW)
                    p.drawText(QRectF(x0, rect.top() + 20.0, x1 - x0 - 28.0, 26.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._format_val(disp_raw, dec, bip))
                    f.setPixelSize(10); p.setFont(f); p.setPen(XMAS_MUTED)
                    p.drawText(QRectF(x0, rect.top() + 25.0, x1 - x0, 20.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)
                    frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
                    draw_xmas_bar(p, x0, rect.bottom() - 14.0, x1 - x0, 6.0, frac, 10, False, XMAS_GREEN if acc == XMAS_PINE else acc)

    def _paint_lcars_sensors(self, p: QPainter, w: float, h: float, warn: bool) -> None:
        draw_lcars_page_frame(
            p, w, h,
            "SENSOR TELEMETRI // 6 KANALER" if self.internal_can_mode else "SENSOR TELEMETRI // 14 KANALER",
            "INTERN CAN" if self.internal_can_mode else "OBD-II LIVE",
            warn,
        )

        pad_l, pad_r, pad_top, pad_bot = 22.0, 22.0, 24.0, 26.0
        gap_x, gap_y = 8.0, 7.0
        avail_h = h - pad_top - pad_bot
        hero_w = (w - pad_l - pad_r - gap_x * 2.0) / 3.0
        hero_cols = (LCARS_ORANGE, LCARS_GOLD, LCARS_LAVENDER)

        if self.internal_can_mode:
            self._hit_rects = []
            row_h = (avail_h - 12.0) * 0.5
            sub_cols = (LCARS_CYAN, LCARS_AMBER, LCARS_GREEN)
            for col, spec in enumerate(self.INT_HERO_SPECS):
                rect = QRectF(pad_l + col * (hero_w + gap_x), pad_top, hero_w, row_h)
                self._hit_rects.append((spec[0], rect))
                self._draw_lcars_hero_sensor(p, spec, rect, hero_cols[col])
            y2 = pad_top + row_h + 12.0
            for col, spec in enumerate(self.INT_SUB_SPECS):
                rect = QRectF(pad_l + col * (hero_w + gap_x), y2, hero_w, row_h)
                self._hit_rects.append((spec[0], rect))
                self._draw_lcars_hero_sensor(p, spec, rect, sub_cols[col])
            return

        hero_h = max(96.0, min(116.0, avail_h * 0.305))

        self._hit_rects = []
        for col, spec in enumerate(self.HERO_SPECS):
            rx = pad_l + col * (hero_w + gap_x)
            rect = QRectF(rx, pad_top, hero_w, hero_h)
            self._hit_rects.append((spec[0], rect))
            self._draw_lcars_hero_sensor(p, spec, rect, hero_cols[col])

        grid_top = pad_top + hero_h + gap_y
        row_h = (h - pad_bot - grid_top - gap_y * 2.0) / 3.0
        cw = (w - pad_l - pad_r - gap_x * 3.0) / 4.0
        row_cols = (LCARS_AMBER, LCARS_LAVENDER, LCARS_GOLD)

        for r_idx, row_specs in enumerate(self.GRID_ROWS):
            ry = grid_top + r_idx * (row_h + gap_y)
            for c_idx, spec in enumerate(row_specs):
                rx = pad_l + c_idx * (cw + gap_x)
                rect = QRectF(rx, ry, cw, row_h)
                self._hit_rects.append((spec[0], rect))
                if spec[0] == self.OBD_CARD_ID:
                    self._draw_lcars_obd_card(p, rect)
                else:
                    bar_col = LCARS_ORANGE if (r_idx + c_idx) % 3 == 0 else (LCARS_LAVENDER if (r_idx + c_idx) % 3 == 1 else row_cols[r_idx])
                    self._draw_lcars_sensor_tile(p, spec, rect, bar_col)

    def _draw_lcars_hero_sensor(self, p: QPainter, spec: tuple, rect: QRectF, bar_col: QColor) -> None:
        idx, label, unit, vmin, vmax, dec, bip = spec
        label = self._spec_label(idx, label)
        unit = self._spec_unit(idx, unit)
        vmax = self._spec_vmax(idx, vmax)
        hovered = (self.hover_sensor == idx)
        val = self._spec_disp_val(idx, self.display_vals[idx])
        raw = self.target_vals[idx]
        disp_raw = self._spec_disp_val(idx, raw)
        alert_col = None
        if self.has_data:
            if idx == 0 and raw >= 5800.0:
                alert_col = LCARS_RED
            elif idx == 1 and raw > HIGH_TEMP_THRESHOLD:
                alert_col = LCARS_RED
            elif idx == 2 and raw < 11.8:
                alert_col = LCARS_RED

        draw_lcars_card(p, rect, bar_col, hovered, alert_col)
        x0, x1 = rect.left() + 16.0, rect.right() - 10.0

        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(LCARS_RED if alert_col is not None else bar_col)
        p.drawText(QRectF(x0, rect.top() + 5.0, x1 - x0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

        f.setPixelSize(29)
        p.setFont(f)
        p.setPen(LCARS_RED if alert_col is not None else LCARS_WHITE)
        p.drawText(QRectF(x0, rect.top() + 24.0, x1 - x0 - 44.0, 36.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._format_val(disp_raw, dec, bip))

        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(x0, rect.top() + 34.0, x1 - x0, 24.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)

        frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
        red_from = 0.82 if idx in (0, 1) else 1.1
        fill_col = LCARS_GREEN if (idx == 2 and self.has_data and 13.0 <= raw <= 14.9) else bar_col
        draw_lcars_segmented_bar(p, x0, rect.bottom() - 24.0, x1 - x0, 12.0, frac, 18, red_from, fill_col)

    def _draw_lcars_sensor_tile(self, p: QPainter, spec: tuple, rect: QRectF, bar_col: QColor) -> None:
        idx, label, unit, vmin, vmax, dec, bip = spec
        label = self._spec_label(idx, label)
        unit = self._spec_unit(idx, unit)
        vmax = self._spec_vmax(idx, vmax)
        hovered = (self.hover_sensor == idx)
        val = self._spec_disp_val(idx, self.display_vals[idx])
        raw = self.target_vals[idx]
        disp_raw = self._spec_disp_val(idx, raw)
        alert_col = LCARS_RED if (self.has_data and idx == 10 and raw > 800.0) else None

        draw_lcars_card(p, rect, bar_col, hovered, alert_col)
        x0, x1 = rect.left() + 15.0, rect.right() - 8.0

        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_RED if alert_col is not None else bar_col)
        p.drawText(QRectF(x0, rect.top() + 4.0, x1 - x0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

        f.setPixelSize(20)
        p.setFont(f)
        p.setPen(LCARS_RED if alert_col is not None else LCARS_WHITE)
        p.drawText(QRectF(x0, rect.top() + 20.0, x1 - x0 - 28.0, 26.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._format_val(disp_raw, dec, bip))

        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(LCARS_TEXT)
        p.drawText(QRectF(x0, rect.top() + 25.0, x1 - x0, 20.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)

        frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
        draw_lcars_segmented_bar(p, x0, rect.bottom() - 14.0, x1 - x0, 6.5, frac, 12, 1.1, bar_col)

    def _draw_lcars_obd_card(self, p: QPainter, rect: QRectF) -> None:
        hovered = (self.hover_sensor == self.OBD_CARD_ID)
        bg = LCARS_RED if self.obd_state == "fault" else (LCARS_GREEN if self.obd_state == "ok" else (LCARS_CYAN if hovered else LCARS_ORANGE))
        draw_lcars_pill(p, rect.left(), rect.top(), rect.right(), rect.bottom(), bg)
        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(LCARS_BG)
        p.drawText(QRectF(rect.left(), rect.top() + 10.0, rect.width(), 18.0), Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_OBD_TITLE))
        f.setPixelSize(13)
        p.setFont(f)
        st = f"{self.obd_fault_count} {AppLocale.s(AppLocale.K_OBD_FAULTS)}" if self.obd_state == "fault" else (AppLocale.s(AppLocale.K_OBD_ALL_OK) if self.obd_state == "ok" else AppLocale.s(AppLocale.K_OBD_SCAN_ALL))
        p.drawText(QRectF(rect.left(), rect.top() + 30.0, rect.width(), 22.0), Qt.AlignmentFlag.AlignCenter, st)

    def _paint_hypercar_sensors(self, p: QPainter, w: float, h: float, warn: bool) -> None:
        draw_forged_carbon_bg(p, w, h, warn=warn)

        pad = 10.0
        gap = 8.0
        left_w = max(280.0, min(312.0, w * 0.39))
        right_x = pad + left_w + gap
        right_w = w - right_x - pad
        avail_h = h - pad * 2.0

        # VENSTRE HALVDEL: Stor Pagani analog omdrejningstæller (øverst) + 2 CNC sub-ure
        tach_h = avail_h * 0.615
        sub_h = avail_h - tach_h - gap
        r_tach = QRectF(pad, pad, left_w, tach_h)
        sub_w = (left_w - gap) * 0.5
        r_temp = QRectF(pad, pad + tach_h + gap, sub_w, sub_h)
        r_volt = QRectF(pad + sub_w + gap, pad + tach_h + gap, sub_w, sub_h)

        if self.internal_can_mode:
            card_h = (avail_h - gap * 2.0) / 3.0
            sub_rects = [QRectF(right_x, pad + i * (card_h + gap), right_w, card_h) for i in range(3)]
            self._hit_rects = [(0, r_tach), (1, r_temp), (4, r_volt)] + [
                (sp[0], rr) for sp, rr in zip(self.INT_SUB_SPECS, sub_rects)
            ]
            self._draw_hc_tachometer(p, r_tach)
            self._draw_hc_sub_dial(p, r_temp, 1, self._spec_label(1, "KØLEVAND"), "°C", 40.0, 120.0, 0, red_from=105.0)
            self._draw_hc_sub_dial(p, r_volt, 4, self._spec_label(4, "HASTIGHED"), AppLocale.speed_unit(), 0.0, AppLocale.speed_max(), 0)
            for sp, rr in zip(self.INT_SUB_SPECS, sub_rects):
                self._draw_hc_matrix_card(p, sp, rr)
            return

        # HØJRE HALVDEL: Top dynamik-række (Hastighed / Belastning / Gasspjæld) + 2x4 telemetri-matrix + OBD-bar
        dyn_h = 74.0
        obd_h = 48.0
        mid_top = pad + dyn_h + gap
        mid_h = avail_h - dyn_h - obd_h - gap * 2.0
        row_h = (mid_h - gap * 3.0) / 4.0

        dyn_specs = [
            (4, "HASTIGHED", "km/t", 0.0, 220.0, 0),
            (3, "BELASTNING", "%", 0.0, 100.0, 0),
            (7, "GASSPJÆLD", "%", 0.0, 100.0, 0),
        ]
        dw = (right_w - gap * 2.0) / 3.0
        dyn_rects = [QRectF(right_x + i * (dw + gap), pad, dw, dyn_h) for i in range(3)]

        matrix_specs = [
            (6, "LUFT · MAF", "g/s", 0.0, 120.0, 1, False),
            (8, "TRYK · MAP", "bar", 0.0, 2.5, 2, False),
            (9, "RAIL-TRYK", "bar", 0.0, 1800.0, 0, False),
            (5, "INDSUGNING", "°C", -10.0, 80.0, 0, False),
            (10, "KATALYSATOR", "°C", 100.0, 900.0, 0, False),
            (11, "EGR-VENTIL", "%", 0.0, 100.0, 0, False),
            (12, "FUEL TRIM · KORT", "%", -25.0, 25.0, 1, True),
            (13, "FUEL TRIM · LANG", "%", -25.0, 25.0, 1, True),
        ]
        mw = (right_w - gap) * 0.5
        matrix_rects = []
        for mi in range(8):
            mr = mi // 2
            mc = mi % 2
            matrix_rects.append(QRectF(right_x + mc * (mw + gap), mid_top + mr * (row_h + gap), mw, row_h))

        r_obd = QRectF(right_x, h - pad - obd_h, right_w, obd_h)

        # Gem hit-rektangler for alle 14 sensorer + OBD
        self._hit_rects = [
            (0, r_tach),
            (1, r_temp),
            (2, r_volt),
            (self.OBD_CARD_ID, r_obd),
        ]
        for sp, rr in zip(dyn_specs, dyn_rects):
            self._hit_rects.append((sp[0], rr))
        for sp, rr in zip(matrix_specs, matrix_rects):
            self._hit_rects.append((sp[0], rr))

        # Tegn alle komponenter
        self._draw_hc_tachometer(p, r_tach)
        self._draw_hc_sub_dial(p, r_temp, 1, self._spec_label(1, "KØLEVAND"), "°C", 40.0, 120.0, 0, red_from=105.0)
        self._draw_hc_sub_dial(p, r_volt, 2, self._spec_label(2, "BATTERI"), "V", 10.0, 16.0, 1, ok_band=(13.0, 14.9))

        for sp, rr in zip(dyn_specs, dyn_rects):
            self._draw_hc_dyn_pod(p, sp, rr)
        for sp, rr in zip(matrix_specs, matrix_rects):
            self._draw_hc_matrix_card(p, sp, rr)
        self._draw_hc_obd_bar(p, r_obd)

    def _draw_hc_tachometer(self, p: QPainter, rect: QRectF) -> None:
        """Pagani Utopia / Koenigsegg CNC-fræset analog-digital omdrejningstæller (0..7k RPM)."""
        hovered = (self.hover_sensor == 0)
        rpm = self.display_vals[0]
        raw_rpm = self.target_vals[0]
        is_red = self.has_data and raw_rpm >= 6000.0
        draw_pagani_plate(p, rect, hovered=hovered, alert_col=QColor("#FF2A3C") if is_red else None, with_rivets=True)

        cx = rect.center().x()
        cy = rect.top() + rect.height() * 0.51
        radius = min(rect.width() * 0.39, rect.height() * 0.41)

        draw_machined_bezel(p, cx, cy, radius)

        start_deg = 225.0
        sweep_deg = 270.0  # Klassisk 270° schweizisk kronometer-bue!

        # 35 fine tick-streger (0..7k med 5 underinddelinger pr. 1000 o/m)
        for t in range(36):
            frac = t / 35.0
            ang = math.radians(start_deg - frac * sweep_deg)
            is_major = (t % 5 == 0)
            r_out = radius - 1.5
            r_in = radius - (10.5 if is_major else 5.5)
            is_rz = (frac >= 6.0 / 7.0)
            if is_rz:
                tc = QColor("#FF2A3C") if is_major else QColor(255, 42, 60, 155)
            else:
                tc = QColor("#F2F6FA") if is_major else QColor(170, 184, 200, 110)
            p.setPen(QPen(tc, 2.0 if is_major else 1.0))
            p.drawLine(
                QPointF(cx + math.cos(ang) * r_in, cy - math.sin(ang) * r_in),
                QPointF(cx + math.cos(ang) * r_out, cy - math.sin(ang) * r_out),
            )
            if is_major:
                num = t // 5
                nr = radius - 21.5
                nx = cx + math.cos(ang) * nr
                ny = cy - math.sin(ang) * nr
                nf = QFont("DejaVu Sans")
                nf.setPixelSize(12)
                nf.setBold(True)
                p.setFont(nf)
                p.setPen(QColor("#FF3B4D") if num >= 6 else QColor("#DCE4EE"))
                p.drawText(QRectF(nx - 12.0, ny - 8.0, 24.0, 16.0), Qt.AlignmentFlag.AlignCenter, str(num))

        # Rødzone-bue (6..7k) + subtil hvid aktiv sweep-bue langs kanten
        arc_r = QRectF(cx - radius + 2.0, cy - radius + 2.0, (radius - 2.0) * 2.0, (radius - 2.0) * 2.0)
        rz_pen = QPen(QColor(255, 42, 60, 145), 3.4)
        rz_pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        p.setPen(rz_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(arc_r, int((start_deg - (6.0 / 7.0) * sweep_deg) * 16), int(-((1.0 / 7.0) * sweep_deg) * 16))

        frac = max(0.0, min(1.0, rpm / 7000.0)) if self.has_data else 0.0
        if frac > 0.005:
            sw = sweep_deg * frac
            ac = QColor("#FF2A3C") if is_red else QColor(232, 240, 248, 175)
            ap = QPen(ac, 3.0)
            ap.setCapStyle(Qt.PenCapStyle.FlatCap)
            p.setPen(ap)
            p.drawArc(arc_r, int(start_deg * 16), int(-sw * 16))

        # Subtil urskive-signatur øverst i skiven ("×1000 RPM")
        cf = QFont("DejaVu Sans")
        cf.setPixelSize(8)
        cf.setBold(True)
        cf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)
        p.setFont(cf)
        p.setPen(QColor("#788492"))
        p.drawText(QRectF(cx - 56.0, cy - radius * 0.44, 112.0, 14.0), Qt.AlignmentFlag.AlignCenter, "×1000 RPM")

        # Digitalt indfældet RPM-vindue nederst i urskiven (Koenigsegg/Pagani kombi-vindue!)
        win_r = QRectF(cx - 46.0, cy + radius * 0.34, 92.0, 32.0)
        p.setBrush(QColor(8, 10, 13, 235))
        p.setPen(QPen(QColor(175, 188, 204, 78), 1.0))
        p.drawRoundedRect(win_r, 4.0, 4.0)

        vf = QFont("DejaVu Sans")
        vf.setPixelSize(16)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(QColor("#FF3B4D") if is_red else QColor("#FFFFFF"))
        rpm_txt = f"{rpm:.0f}" if self.has_data else "---"
        p.drawText(QRectF(win_r.left(), win_r.top() + 1.0, win_r.width(), 20.0), Qt.AlignmentFlag.AlignCenter, rpm_txt)

        uf = QFont("DejaVu Sans")
        uf.setPixelSize(7)
        uf.setBold(True)
        uf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
        p.setFont(uf)
        p.setPen(QColor("#7D8896"))
        p.drawText(QRectF(win_r.left(), win_r.bottom() - 12.0, win_r.width(), 10.0), Qt.AlignmentFlag.AlignCenter, AppLocale.rpm_unit().upper())

        # ÆGTE Pagani skelet-viser i Koenigsegg Crimson + CNC-aluminium nav!
        needle_ang = start_deg - frac * sweep_deg
        draw_hypercar_needle(p, cx, cy, radius - 6.0, needle_ang, QColor("#FF2A3C"), hub_radius=7.5)

    def _draw_hc_sub_dial(
        self,
        p: QPainter,
        rect: QRectF,
        idx: int,
        label: str,
        unit: str,
        vmin: float,
        vmax: float,
        dec: int,
        red_from: float | None = None,
        ok_band: tuple[float, float] | None = None,
    ) -> None:
        """Kompakt Pagani CNC-fræset analog sub-kronometer (Kølevand / Batteri) med ægte viser."""
        hovered = (self.hover_sensor == idx)
        val = self._spec_disp_val(idx, self.display_vals[idx])
        raw = self.target_vals[idx]

        alert_col = None
        needle_col = QColor("#F2F6FA")
        if self.has_data:
            if idx == 1 and raw > HIGH_TEMP_THRESHOLD:
                alert_col = QColor("#FF2A3C")
                needle_col = QColor("#FF2A3C")
            elif idx == 2:
                if raw < 11.8:
                    alert_col = QColor("#FF2A3C")
                    needle_col = QColor("#FF2A3C")
                elif raw > 15.0:
                    needle_col = QColor("#F5A623")
                else:
                    needle_col = QColor("#3AD49F")

        draw_pagani_plate(p, rect, hovered=hovered, alert_col=alert_col, with_rivets=True)

        # Titel øverst
        lf = QFont("DejaVu Sans")
        lf.setPixelSize(8)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)
        p.setFont(lf)
        p.setPen(QColor("#FF5866") if alert_col else QColor("#8D99A8"))
        p.drawText(QRectF(rect.left() + 8.0, rect.top() + 5.0, rect.width() - 16.0, 13.0),
                   Qt.AlignmentFlag.AlignCenter, label)

        cx = rect.center().x()
        cy = rect.top() + rect.height() * 0.56
        radius = min(rect.width() * 0.34, rect.height() * 0.35)

        draw_machined_bezel(p, cx, cy, radius)

        start_deg = 220.0
        sweep_deg = 260.0
        for t in range(17):
            frac = t / 16.0
            ang = math.radians(start_deg - frac * sweep_deg)
            is_major = (t % 4 == 0)
            r_out = radius - 1.2
            r_in = radius - (7.0 if is_major else 3.8)
            v_at = vmin + frac * (vmax - vmin)
            if red_from is not None and v_at >= red_from:
                tc = QColor("#FF2A3C")
            elif ok_band is not None and ok_band[0] <= v_at <= ok_band[1]:
                tc = QColor("#3AD49F") if is_major else QColor(58, 212, 159, 135)
            else:
                tc = QColor("#E4ECF4") if is_major else QColor(156, 168, 184, 95)
            p.setPen(QPen(tc, 1.6 if is_major else 0.9))
            p.drawLine(
                QPointF(cx + math.cos(ang) * r_in, cy - math.sin(ang) * r_in),
                QPointF(cx + math.cos(ang) * r_out, cy - math.sin(ang) * r_out),
            )

        frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
        # Digitalt mikro-tal nederst i sub-uret
        val_str = self._format_val(val, dec, False)
        vf = QFont("DejaVu Sans")
        vf.setPixelSize(13)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(QColor("#FF4A5A") if alert_col else QColor("#FFFFFF"))
        p.drawText(QRectF(cx - radius, cy + radius * 0.30, radius * 2.0, 18.0),
                   Qt.AlignmentFlag.AlignCenter, f"{val_str} {unit}")

        draw_hypercar_needle(p, cx, cy, radius - 4.5, start_deg - frac * sweep_deg, needle_col, hub_radius=5.0)

    def _draw_hc_dyn_pod(self, p: QPainter, spec: tuple, rect: QRectF) -> None:
        """Koenigsegg Jesko top-dynamik modul med 14-segment shift/load LED-bar."""
        idx, label, unit, vmin, vmax, dec = spec
        label = self._spec_label(idx, label)
        unit = self._spec_unit(idx, unit)
        vmax = self._spec_vmax(idx, vmax)
        val = self._spec_disp_val(idx, self.display_vals[idx])
        hovered = (self.hover_sensor == idx)
        draw_pagani_plate(p, rect, hovered=hovered, alert_col=None, with_rivets=False)

        pad = 11.0
        iw = rect.width() - pad * 2.0
        lf = QFont("DejaVu Sans")
        lf.setPixelSize(8)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)
        p.setFont(lf)
        p.setPen(QColor("#7D8896"))
        p.drawText(QRectF(rect.left() + pad, rect.top() + 7.0, iw, 12.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

        val_str = self._format_val(val, dec, False)
        vf = QFont("DejaVu Sans")
        vf.setPixelSize(23)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(QColor("#FFFFFF"))
        vy = rect.top() + 21.0
        p.drawText(QRectF(rect.left() + pad, vy, iw, 28.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val_str)

        vw = QFontMetricsF(vf).horizontalAdvance(val_str)
        uf = QFont("DejaVu Sans")
        uf.setPixelSize(10)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#8C98A6"))
        p.drawText(QRectF(rect.left() + pad + vw + 4.0, vy + 5.0, max(10.0, iw - vw - 4.0), 22.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, unit)

        frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
        draw_segmented_bar(
            p, rect.left() + pad, rect.bottom() - 13.0, iw, 5.0, frac,
            segments=14, red_from=0.82, active_col=QColor("#EEF4FA"),
        )

    def _draw_hc_matrix_card(self, p: QPainter, spec: tuple, rect: QRectF) -> None:
        """Koenigsegg CNC-affaset telemetri-celle med hvid/sølv sparkline & præcisions-bar."""
        idx, label, unit, vmin, vmax, dec, bipolar = spec
        label = self._spec_label(idx, label)
        unit = self._spec_unit(idx, unit)
        vmax = self._spec_vmax(idx, vmax)
        val = self._spec_disp_val(idx, self.display_vals[idx])
        raw = self.target_vals[idx]
        hovered = (self.hover_sensor == idx)

        accent = QColor("#E4ECF4")
        val_col = QColor("#FFFFFF")
        alert_col = None
        if self.has_data:
            if idx in (12, 13) and abs(raw) > 10.0:
                accent = QColor("#F5A623")
                val_col = QColor("#FFD074")
            elif idx == 14 and raw > 45.0:
                accent = QColor("#FF2A3C")
                val_col = QColor("#FF6874")
            elif idx == 10 and raw > 800.0:
                accent = QColor("#FF2A3C")
                val_col = QColor("#FF6874")
                alert_col = QColor("#FF2A3C")

        draw_pagani_plate(p, rect, hovered=hovered, alert_col=alert_col, with_rivets=False)

        spacious = rect.height() > 86.0
        pad = 16.0 if spacious else 11.0
        iw = rect.width() - pad * 2.0

        lf = QFont("DejaVu Sans")
        lf.setPixelSize(11 if spacious else 8)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3 if spacious else 1.2)
        p.setFont(lf)
        p.setPen(QColor("#7D8896"))
        p.drawText(QRectF(rect.left() + pad, rect.top() + (10.0 if spacious else 6.0), iw - 54.0, 16.0 if spacious else 12.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

        # Live hvid/titanium sparkline til højre
        hist = self.histories[idx] if idx < len(self.histories) else []
        sp_w = min(180.0, iw * 0.44) if spacious else 54.0
        sp_h = min(46.0, rect.height() * 0.38) if spacious else 18.0
        sp_x = rect.right() - pad - sp_w
        sp_y = rect.top() + (24.0 if spacious else 14.0)
        if len(hist) >= 2:
            h_min = min(hist)
            h_max = max(hist)
            span = max(0.5, h_max - h_min)
            sp_path = QPainterPath()
            for i, hv in enumerate(hist):
                px = sp_x + (i / float(len(hist) - 1)) * sp_w
                py = sp_y + sp_h - ((hv - h_min) / span) * sp_h
                if i == 0:
                    sp_path.moveTo(px, py)
                else:
                    sp_path.lineTo(px, py)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 195), 1.8 if spacious else 1.4))
            p.drawPath(sp_path)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#FFFFFF"))
            p.drawEllipse(QPointF(sp_x + sp_w, py), 2.6 if spacious else 1.8, 2.6 if spacious else 1.8)
        else:
            p.setPen(QPen(QColor(168, 180, 196, 65), 1.0))
            p.drawLine(QPointF(sp_x + 4.0, sp_y + sp_h * 0.5), QPointF(sp_x + sp_w, sp_y + sp_h * 0.5))

        # Skarpt hvidt tal + enhed
        val_str = self._format_val(val, dec, bipolar)
        vf = QFont("DejaVu Sans")
        vf.setPixelSize(34 if spacious else 19)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(val_col)
        vy = rect.top() + (rect.height() * 0.35 if spacious else 19.0)
        vh = 42.0 if spacious else 24.0
        p.drawText(QRectF(rect.left() + pad, vy, iw - sp_w, vh),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val_str)

        vw = QFontMetricsF(vf).horizontalAdvance(val_str)
        uf = QFont("DejaVu Sans")
        uf.setPixelSize(13 if spacious else 10)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#8C98A6"))
        p.drawText(QRectF(rect.left() + pad + vw + 5.0, vy + (12.0 if spacious else 3.0), max(10.0, iw - sp_w - vw - 5.0), 24.0 if spacious else 20.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, unit)

        # Nederste bar
        bar_y = rect.bottom() - (16.0 if spacious else 8.5)
        bar_h = 5.5 if spacious else 2.8
        if bipolar:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(175, 190, 208, 34))
            p.drawRoundedRect(QRectF(rect.left() + pad, bar_y, iw, bar_h), 1.2, 1.2)
            mid_x = rect.left() + pad + iw * 0.5
            p.setBrush(QColor(232, 240, 248, 145))
            p.drawRect(QRectF(mid_x - 0.6, bar_y - 2.0, 1.2, bar_h + 4.0))
            if self.has_data:
                frac = max(-1.0, min(1.0, val / max(0.001, vmax)))
                fw = abs(frac) * (iw * 0.5)
                if fw > 1.0:
                    bx = mid_x if frac >= 0 else (mid_x - fw)
                    p.setBrush(accent)
                    p.drawRoundedRect(QRectF(bx, bar_y, fw, bar_h), 1.2, 1.2)
        else:
            frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
            draw_segmented_bar(
                p, rect.left() + pad, bar_y, iw, bar_h, frac,
                segments=16, red_from=0.88 if idx == 10 else 1.1, active_col=accent,
            )

    def _draw_hc_obd_bar(self, p: QPainter, rect: QRectF) -> None:
        """Fuld-bredde Koenigsegg diagnose-kommandobjælke nederst til højre."""
        hovered = (self.hover_sensor == self.OBD_CARD_ID)
        alert_col = QColor("#FF2A3C") if self.obd_state == "fault" else None
        if self.obd_state == "fault":
            accent = QColor("#FF2A3C")
            status_txt = f"{self.obd_fault_count} {AppLocale.s(AppLocale.K_OBD_FAULTS)}"
        elif self.obd_state == "ok":
            accent = QColor("#3AD49F")
            status_txt = AppLocale.s(AppLocale.K_OBD_ALL_OK)
        else:
            accent = QColor("#E4ECF4")
            status_txt = AppLocale.s(AppLocale.K_OBD_READY)

        draw_pagani_plate(p, rect, hovered=hovered, alert_col=alert_col, with_rivets=False)

        # MIL motor-ikon til venstre
        ix = rect.left() + 14.0
        iy = rect.center().y() - 8.0
        p.save()
        p.setPen(QPen(accent, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        eng = QPainterPath()
        eng.moveTo(ix + 3, iy + 3); eng.lineTo(ix + 16, iy + 3); eng.lineTo(ix + 18, iy + 6)
        eng.lineTo(ix + 21, iy + 6); eng.lineTo(ix + 21, iy + 13); eng.lineTo(ix + 18, iy + 13)
        eng.lineTo(ix + 16, iy + 16); eng.lineTo(ix + 5, iy + 16); eng.lineTo(ix + 3, iy + 13)
        eng.closeSubpath()
        p.drawPath(eng)
        p.drawLine(QPointF(ix + 6, iy), QPointF(ix + 13, iy))
        p.drawLine(QPointF(ix + 9.5, iy), QPointF(ix + 9.5, iy + 3))
        p.drawLine(QPointF(ix, iy + 6), QPointF(ix, iy + 13))
        p.drawLine(QPointF(ix, iy + 9.5), QPointF(ix + 3, iy + 9.5))
        p.restore()

        tx = ix + 30.0
        tf = QFont("DejaVu Sans")
        tf.setPixelSize(11)
        tf.setBold(True)
        tf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)
        p.setFont(tf)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(tx, rect.top() + 8.0, rect.width() - 90.0, 16.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.s(AppLocale.K_OBD_TITLE))

        sf = QFont("DejaVu Sans")
        sf.setPixelSize(9)
        sf.setBold(True)
        sf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
        p.setFont(sf)
        p.setPen(accent)
        p.drawText(QRectF(tx, rect.top() + 25.0, rect.width() - 90.0, 14.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, status_txt)

        cf = QFont("DejaVu Sans")
        cf.setPixelSize(18)
        cf.setBold(True)
        p.setFont(cf)
        p.setPen(QColor("#FFFFFF") if hovered else QColor("#9AA6B4"))
        p.drawText(QRectF(rect.right() - 32.0, rect.top(), 20.0, rect.height()),
                   Qt.AlignmentFlag.AlignCenter, "›")

    def _draw_glass_shell(
        self, p: QPainter, rect: QRectF, hovered: bool, alert_col: QColor | None, with_rivets: bool = False
    ) -> None:
        if self.hypercar_mode:
            draw_pagani_plate(p, rect, hovered=hovered, alert_col=alert_col, with_rivets=with_rivets)
            return
        # Obsidian frosted-glass baggrund
        g = QLinearGradient(rect.left(), rect.top(), rect.left(), rect.bottom())
        if alert_col is not None:
            g.setColorAt(0.0, QColor(42, 12, 18, 195))
            g.setColorAt(1.0, QColor(16, 6, 10, 215))
        elif hovered:
            g.setColorAt(0.0, QColor(16, 32, 58, 205))
            g.setColorAt(1.0, QColor(7, 14, 28, 225))
        else:
            g.setColorAt(0.0, QColor(11, 20, 38, 182))
            g.setColorAt(1.0, QColor(5, 10, 20, 210))

        p.setBrush(QBrush(g))
        if alert_col is not None:
            border_c = QColor(alert_col.red(), alert_col.green(), alert_col.blue(), 155)
        elif hovered:
            border_c = QColor(76, 212, 255, 150)
        else:
            border_c = QColor(88, 142, 216, 46)
        p.setPen(QPen(border_c, 1.0))
        p.drawRoundedRect(rect, 9.0, 9.0)

        # Diskret øvre glaskant-refleks
        spec_g = QLinearGradient(rect.left() + 10.0, rect.top(), rect.right() - 10.0, rect.top())
        spec_a = 80 if hovered else 36
        spec_c = alert_col if alert_col is not None else QColor(180, 232, 255)
        spec_g.setColorAt(0.0, QColor(spec_c.red(), spec_c.green(), spec_c.blue(), 0))
        spec_g.setColorAt(0.5, QColor(spec_c.red(), spec_c.green(), spec_c.blue(), spec_a))
        spec_g.setColorAt(1.0, QColor(spec_c.red(), spec_c.green(), spec_c.blue(), 0))
        p.setPen(QPen(QBrush(spec_g), 1.0))
        p.drawLine(QPointF(rect.left() + 10.0, rect.top() + 0.6), QPointF(rect.right() - 10.0, rect.top() + 0.6))

    def _draw_hero_dial(self, p: QPainter, spec: tuple, rect: QRectF) -> None:
        idx, label, unit, vmin, vmax, dec, bipolar = spec
        label = self._spec_label(idx, label)
        unit = self._spec_unit(idx, unit)
        vmax = self._spec_vmax(idx, vmax)
        val = self._spec_disp_val(idx, self.display_vals[idx])
        raw = self.target_vals[idx]
        hovered = (self.hover_sensor == idx)

        # Farve- og advarselslogik pr. instrument
        hc = self.hypercar_mode
        alert_col = None
        arc_col = QColor("#E6C687") if hc else QColor("#4AD8FF")
        val_col = QColor("#FAF3E3") if hc else QColor("#F5FAFF")
        if self.has_data:
            if idx == 0 and raw >= 6000.0:
                arc_col = QColor("#E63946") if hc else QColor("#FF5858")
                val_col = QColor("#FF7A82") if hc else QColor("#FF8080")
            elif idx == 1:
                if raw > HIGH_TEMP_THRESHOLD:
                    alert_col = QColor("#E63946") if hc else QColor("#FF4848")
                    arc_col = QColor("#E63946") if hc else QColor("#FF4D4D")
                    val_col = QColor("#FF7A82") if hc else QColor("#FF6B6B")
                elif raw < 65.0:
                    arc_col = QColor("#C6B28D") if hc else QColor("#58B2FF")
            elif idx == 2:
                if raw < 11.8:
                    alert_col = QColor("#E63946") if hc else QColor("#FF4848")
                    arc_col = QColor("#E63946") if hc else QColor("#FF4D4D")
                    val_col = QColor("#FF7A82") if hc else QColor("#FF6B6B")
                elif raw > 15.0:
                    arc_col = QColor("#E8943A") if hc else QColor("#FFB74D")
                    val_col = QColor("#F5C07A") if hc else QColor("#FFD080")
                else:
                    arc_col = QColor("#67C898") if hc else QColor("#3CE6B5")

        self._draw_glass_shell(p, rect, hovered, alert_col, with_rivets=True)

        # Diskret radial OLED/chronometer-glød bag urskiven
        cx = rect.center().x()
        cy = rect.top() + rect.height() * 0.56
        radius = min(rect.width() * 0.34, rect.height() * 0.40)

        if hc:
            # Pagani fræset titanium-bezel (koncentrisk metallisk urkasse + fordybet skive)
            well_r = radius + 6.5
            well_g = QRadialGradient(cx, cy - radius * 0.25, well_r * 1.25)
            well_g.setColorAt(0.0, QColor(24, 20, 14, 210))
            well_g.setColorAt(0.72, QColor(9, 8, 6, 235))
            well_g.setColorAt(1.0, QColor(5, 4, 3, 245))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(well_g))
            p.drawEllipse(QPointF(cx, cy), well_r, well_r)

            bezel_g = QLinearGradient(cx - well_r, cy - well_r, cx + well_r, cy + well_r)
            bezel_g.setColorAt(0.0, QColor(240, 212, 152, 180))
            bezel_g.setColorAt(0.35, QColor(126, 98, 52, 120))
            bezel_g.setColorAt(0.68, QColor(214, 178, 114, 150))
            bezel_g.setColorAt(1.0, QColor(88, 66, 34, 110))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QBrush(bezel_g), 1.35))
            p.drawEllipse(QPointF(cx, cy), well_r, well_r)

            p.setPen(QPen(QColor(175, 140, 82, 48), 0.8))
            p.drawEllipse(QPointF(cx, cy), radius - 5.5, radius - 5.5)

        aura = QRadialGradient(cx, cy, radius * 1.35)
        aura.setColorAt(0.0, QColor(arc_col.red(), arc_col.green(), arc_col.blue(), (28 if hc else 34) if self.has_data else 12))
        aura.setColorAt(1.0, QColor(arc_col.red(), arc_col.green(), arc_col.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(aura))
        p.drawEllipse(QPointF(cx, cy), radius * 1.35, radius * 1.35)

        # Øverste instrumenttitel
        lbl_f = QFont("Georgia" if hc else "Sans Serif")
        lbl_f.setPixelSize(10)
        lbl_f.setBold(True)
        lbl_f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.5 if hc else 1.1)
        p.setFont(lbl_f)
        lbl_normal = QColor("#B9A27C") if hc else QColor("#8AA6CE")
        p.setPen(lbl_normal if alert_col is None else QColor("#FF8E8E"))
        p.drawText(QRectF(rect.left() + 10.0, rect.top() + 6.0, rect.width() - 20.0, 16.0),
                   Qt.AlignmentFlag.AlignCenter, label)

        # 240° bue-ur (fra 210° nederst-venstre med uret til -30° nederst-højre)
        arc_rect = QRectF(cx - radius, cy - radius, radius * 2.0, radius * 2.0)
        start_deg = 210.0
        sweep_deg = 240.0

        # Fint ydre skala-hak (36 schweiziske ur-hak i Pagani-tilstand, 24 i MBUX)
        num_ticks = 36 if hc else 24
        major_mod = 6
        for t in range(num_ticks + 1):
            frac = t / float(num_ticks)
            ang = math.radians(start_deg - frac * sweep_deg)
            is_major = (t % major_mod == 0)
            r_out = radius + (4.6 if hc else 4.5)
            r_in = radius + ((0.0 if is_major else 2.0) if hc else (0.8 if is_major else 2.2))
            x1 = cx + math.cos(ang) * r_in
            y1 = cy - math.sin(ang) * r_in
            x2 = cx + math.cos(ang) * r_out
            y2 = cy - math.sin(ang) * r_out
            is_red_zone = (idx == 0 and frac >= 6.0 / 7.0) or (idx == 1 and frac >= (105.0 - 40.0) / 80.0)
            if is_red_zone:
                tc = QColor(235, 62, 72, 195 if is_major else 110)
            elif hc:
                tc = QColor(232, 198, 134, 170 if is_major else 72)
            else:
                tc = QColor(140, 188, 240, 115 if is_major else 52)
            p.setPen(QPen(tc, 1.4 if is_major else 0.85))
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # Baggrundsspor
        track_col = QColor(178, 142, 84, 42) if hc else QColor(115, 160, 224, 42)
        track_pen = QPen(track_col, 4.4 if hc else 5.0)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(track_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(arc_rect, int(start_deg * 16), int(-sweep_deg * 16))

        # Advarselszone-markering på RPM og Kølevand
        if idx == 0:
            rz_start = start_deg - (6.0 / 7.0) * sweep_deg
            rz_span = (1.0 / 7.0) * sweep_deg
            rz_pen = QPen(QColor(230, 58, 68, 110 if hc else 88), 4.4 if hc else 5.0)
            rz_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(rz_pen)
            p.drawArc(arc_rect, int(rz_start * 16), int(-rz_span * 16))
        elif idx == 1:
            rz_frac = (105.0 - 40.0) / 80.0
            rz_start = start_deg - rz_frac * sweep_deg
            rz_span = (1.0 - rz_frac) * sweep_deg
            rz_pen = QPen(QColor(230, 58, 68, 115 if hc else 96), 4.4 if hc else 5.0)
            rz_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(rz_pen)
            p.drawArc(arc_rect, int(rz_start * 16), int(-rz_span * 16))

        # Aktiv oplyst bue + spids / Pagani ydre kronometer-viser
        frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin))) if self.has_data else 0.0
        if frac > 0.005:
            span = sweep_deg * frac
            glow_pen = QPen(QColor(arc_col.red(), arc_col.green(), arc_col.blue(), 68 if hc else 72), 9.0 if hc else 9.5)
            glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(glow_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(-span * 16))

            core_pen = QPen(arc_col, 3.8 if hc else 4.4)
            core_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(core_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(-span * 16))

            if hc:
                draw_pagani_pointer(p, cx, cy, radius, start_deg - span, arc_col)
            else:
                tip_ang = math.radians(start_deg - span)
                tx = cx + math.cos(tip_ang) * radius
                ty = cy - math.sin(tip_ang) * radius
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#F4FDFF"))
                p.drawEllipse(QPointF(tx, ty), 2.8, 2.8)

        # Centralt stort tal + enhed
        val_str = self._format_val(val, dec, bipolar)
        vf = QFont("Georgia" if hc else "Sans Serif")
        vf.setBold(True)
        vf.setPixelSize((28 if len(val_str) <= 4 else 23) if hc else (29 if len(val_str) <= 4 else 24))
        p.setFont(vf)
        p.setPen(val_col)
        p.drawText(QRectF(cx - radius, cy - 19.0, radius * 2.0, 32.0), Qt.AlignmentFlag.AlignCenter, val_str)

        uf = QFont("Georgia" if hc else "Sans Serif")
        uf.setPixelSize(11)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#A9926C") if hc else QColor("#7492BA"))
        p.drawText(QRectF(cx - radius, cy + 12.0, radius * 2.0, 16.0), Qt.AlignmentFlag.AlignCenter, unit)

        # Min/Max skala-markører nederst i uret
        sf = QFont("Georgia" if hc else "Sans Serif")
        sf.setPixelSize(9)
        p.setFont(sf)
        p.setPen(QColor("#786649") if hc else QColor("#4F6A90"))
        lo_txt = "0" if idx == 0 else (f"{vmin:.0f}" if dec == 0 else f"{vmin:.0f}V")
        hi_txt = "7k" if idx == 0 else (f"{vmax:.0f}" if dec == 0 else f"{vmax:.0f}V")
        p.drawText(QRectF(cx - radius - 8.0, cy + radius * 0.52, 34.0, 14.0), Qt.AlignmentFlag.AlignCenter, lo_txt)
        p.drawText(QRectF(cx + radius - 26.0, cy + radius * 0.52, 34.0, 14.0), Qt.AlignmentFlag.AlignCenter, hi_txt)

    def _draw_telemetry_card(self, p: QPainter, spec: tuple, rect: QRectF) -> None:
        idx, label, unit, vmin, vmax, dec, bipolar = spec
        label = self._spec_label(idx, label)
        unit = self._spec_unit(idx, unit)
        vmax = self._spec_vmax(idx, vmax)
        val = self._spec_disp_val(idx, self.display_vals[idx])
        raw = self.target_vals[idx]
        hovered = (self.hover_sensor == idx)

        hc = self.hypercar_mode
        alert_col = None
        accent = QColor("#E6C687") if hc else QColor("#4AD8FF")
        val_col = QColor("#FAF3E3") if hc else QColor("#F2F8FF")
        if self.has_data:
            if bipolar and abs(raw) > 10.0:
                accent = QColor("#E8943A") if hc else QColor("#FFB74D")
                val_col = QColor("#F5C07A") if hc else QColor("#FFD080")
            elif idx == 10 and raw > 800.0:
                accent = QColor("#E63946") if hc else QColor("#FF6B6B")
                val_col = QColor("#FF7A82") if hc else QColor("#FF8080")

        self._draw_glass_shell(p, rect, hovered, alert_col)

        pad_l = 12.0
        pad_r = 12.0
        inner_w = rect.width() - pad_l - pad_r

        # Øverst til venstre: micro-label
        lf = QFont("Georgia" if hc else "Sans Serif")
        lf.setPixelSize(9 if hc else 10)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2 if hc else 0.9)
        p.setFont(lf)
        p.setPen(QColor("#A89472") if hc else QColor("#7D99C2"))
        p.drawText(QRectF(rect.left() + pad_l, rect.top() + 8.0, inner_w - 46.0, 15.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

        # Øverst til højre: diskret live mini-sparkline
        hist = self.histories[idx] if idx < len(self.histories) else []
        sp_w = 42.0
        sp_h = 14.0
        sp_x = rect.right() - pad_r - sp_w
        sp_y = rect.top() + 8.0
        if len(hist) >= 2:
            h_min = min(hist)
            h_max = max(hist)
            span = max(0.5, h_max - h_min)
            sp_path = QPainterPath()
            for i, hv in enumerate(hist):
                px = sp_x + (i / float(len(hist) - 1)) * sp_w
                py = sp_y + sp_h - ((hv - h_min) / span) * sp_h
                if i == 0:
                    sp_path.moveTo(px, py)
                else:
                    sp_path.lineTo(px, py)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 180), 1.3))
            p.drawPath(sp_path)
        else:
            p.setPen(QPen(QColor(196, 162, 102, 85) if hc else QColor(115, 160, 224, 85), 1.2))
            p.drawLine(QPointF(sp_x + 12.0, sp_y + 11.0), QPointF(sp_x + 20.0, sp_y + 5.0))
            p.drawLine(QPointF(sp_x + 20.0, sp_y + 5.0), QPointF(sp_x + 28.0, sp_y + 8.0))
            p.drawLine(QPointF(sp_x + 28.0, sp_y + 8.0), QPointF(sp_x + 38.0, sp_y + 2.0))

        # Midte: skarpt tal + enhed
        val_str = self._format_val(val, dec, bipolar)
        vf = QFont("Georgia" if hc else "Sans Serif")
        vf.setPixelSize(22 if hc else 23)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(val_col)
        val_y = rect.top() + rect.height() * 0.34
        val_h = 30.0
        p.drawText(QRectF(rect.left() + pad_l, val_y, inner_w, val_h),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val_str)

        fm = QFontMetricsF(vf)
        vw = fm.horizontalAdvance(val_str)
        uf = QFont("Georgia" if hc else "Sans Serif")
        uf.setPixelSize(11)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#A38C66") if hc else QColor("#6E8AB2"))
        p.drawText(QRectF(rect.left() + pad_l + vw + 5.0, val_y + 5.0, max(10.0, inner_w - vw - 5.0), val_h - 4.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, unit)

        # Nederst: præcisions-bar (eller midt-nul balancebar for Fuel Trim)
        bar_y = rect.bottom() - 10.0
        bar_h = 2.4 if hc else 2.6
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(178, 142, 84, 38) if hc else QColor(130, 175, 235, 36))
        p.drawRoundedRect(QRectF(rect.left() + pad_l, bar_y, inner_w, bar_h), 1.2, 1.2)

        if self.has_data:
            if bipolar:
                mid_x = rect.left() + pad_l + inner_w * 0.5
                p.setBrush(QColor(235, 206, 148, 130) if hc else QColor(175, 210, 255, 110))
                p.drawRect(QRectF(mid_x - 0.6, bar_y - 2.0, 1.2, bar_h + 4.0))
                frac = max(-1.0, min(1.0, val / max(0.001, vmax)))
                fw = abs(frac) * (inner_w * 0.5)
                if fw > 1.0:
                    bx = mid_x if frac >= 0 else (mid_x - fw)
                    p.setBrush(accent)
                    p.drawRoundedRect(QRectF(bx, bar_y, fw, bar_h), 1.2, 1.2)
            else:
                frac = max(0.0, min(1.0, (val - vmin) / max(0.001, vmax - vmin)))
                fw = inner_w * frac
                if fw > 1.5:
                    bg = QLinearGradient(rect.left() + pad_l, 0, rect.left() + pad_l + fw, 0)
                    bg.setColorAt(0.0, QColor(126, 92, 38, 215) if hc else QColor(34, 112, 220, 200))
                    bg.setColorAt(1.0, accent)
                    p.setBrush(QBrush(bg))
                    p.drawRoundedRect(QRectF(rect.left() + pad_l, bar_y, fw, bar_h), 1.2, 1.2)
                    p.setBrush(QColor(255, 246, 218, 225) if hc else QColor(230, 250, 255, 210))
                    p.drawEllipse(QPointF(rect.left() + pad_l + fw, bar_y + bar_h * 0.5), 1.8, 1.8)

    def _draw_obd_card(self, p: QPainter, rect: QRectF) -> None:
        hc = self.hypercar_mode
        hovered = (self.hover_sensor == self.OBD_CARD_ID)
        alert_col = (QColor("#E63946") if hc else QColor("#FF4D4D")) if self.obd_state == "fault" else None
        if self.obd_state == "fault":
            accent = QColor("#E63946") if hc else QColor("#FF5858")
            title_col = QColor("#FF8088") if hc else QColor("#FF8080")
            main_txt = f"{self.obd_fault_count}"
            sub_txt = AppLocale.s(AppLocale.K_OBD_FAULTS)
        elif self.obd_state == "ok":
            accent = QColor("#67C898") if hc else QColor("#3CE6B5")
            title_col = QColor("#82DDB0") if hc else QColor("#5AF0C4")
            main_txt = "OK"
            sub_txt = AppLocale.s(AppLocale.K_OBD_ALL_OK)
        else:
            accent = QColor("#E6C687") if hc else QColor("#4AD8FF")
            title_col = QColor("#FAF3E3") if hc else QColor("#F2F8FF")
            main_txt = "OBD"
            sub_txt = AppLocale.s(AppLocale.K_OBD_SCAN_ALL)

        self._draw_glass_shell(p, rect, hovered, alert_col)

        pad_l = 12.0
        pad_r = 12.0
        inner_w = rect.width() - pad_l - pad_r

        lf = QFont("Georgia" if hc else "Sans Serif")
        lf.setPixelSize(9 if hc else 10)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3 if hc else 0.9)
        p.setFont(lf)
        p.setPen((QColor("#B69E76") if hc else QColor("#8AA6CE")) if alert_col is None else QColor("#FF9090"))
        p.drawText(QRectF(rect.left() + pad_l, rect.top() + 8.0, inner_w - 18.0, 15.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.s(AppLocale.K_OBD_TITLE))

        cf = QFont("Georgia" if hc else "Sans Serif")
        cf.setPixelSize(15)
        cf.setBold(True)
        p.setFont(cf)
        p.setPen(accent if hovered else QColor(accent.red(), accent.green(), accent.blue(), 185))
        p.drawText(QRectF(rect.right() - pad_r - 16.0, rect.top() + 5.0, 16.0, 18.0),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "›")

        ix = rect.left() + pad_l + 2.0
        iy = rect.top() + rect.height() * 0.42
        p.save()
        p.setPen(QPen(accent, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        eng = QPainterPath()
        eng.moveTo(ix + 3, iy + 3)
        eng.lineTo(ix + 16, iy + 3)
        eng.lineTo(ix + 18, iy + 6)
        eng.lineTo(ix + 21, iy + 6)
        eng.lineTo(ix + 21, iy + 13)
        eng.lineTo(ix + 18, iy + 13)
        eng.lineTo(ix + 16, iy + 16)
        eng.lineTo(ix + 5, iy + 16)
        eng.lineTo(ix + 3, iy + 13)
        eng.closeSubpath()
        p.drawPath(eng)
        p.drawLine(QPointF(ix + 6, iy + 0), QPointF(ix + 13, iy + 0))
        p.drawLine(QPointF(ix + 9.5, iy + 0), QPointF(ix + 9.5, iy + 3))
        p.drawLine(QPointF(ix + 0, iy + 6), QPointF(ix + 0, iy + 13))
        p.drawLine(QPointF(ix + 0, iy + 9.5), QPointF(ix + 3, iy + 9.5))
        p.restore()

        tx = ix + 28.0
        tw = max(20.0, rect.right() - pad_r - tx)
        vf = QFont("Georgia" if hc else "Sans Serif")
        vf.setPixelSize(15 if hc else 16)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(title_col)
        p.drawText(QRectF(tx, rect.top() + rect.height() * 0.34, tw, 20.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, main_txt)

        sf = QFont("Georgia" if hc else "Sans Serif")
        sf.setPixelSize(9)
        sf.setBold(True)
        sf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.6 if hc else 0.5)
        p.setFont(sf)
        p.setPen(QColor("#9E8B6C") if hc else QColor("#6E8AB2"))
        p.drawText(QRectF(tx, rect.top() + rect.height() * 0.57, tw, 14.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, sub_txt)

        bar_y = rect.bottom() - 10.0
        bar_h = 2.4 if hc else 2.6
        p.setPen(Qt.PenStyle.NoPen)
        bg = QLinearGradient(rect.left() + pad_l, 0, rect.right() - pad_r, 0)
        bg.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 195 if hovered else 125))
        bg.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 28))
        p.setBrush(QBrush(bg))
        p.drawRoundedRect(QRectF(rect.left() + pad_l, bar_y, inner_w, bar_h), 1.2, 1.2)


# ==============================================================================
# Mercedes S-Class MBUX Forbrug-side (2 Hero-ure + Live Eco-kurve + Trip A)
# ==============================================================================

class SClassFuelWidget(QWidget):
    reset_clicked = pyqtSignal()
    correction_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)

        self.has_data = False
        self.inst_kml = 0.0
        self.inst_str = "---"
        self.disp_inst = 0.0
        self.avg_kml = 0.0
        self.avg_str = "---"
        self.disp_avg = 0.0
        self.trip_a_km = 0.0
        self.odo_km = 0
        self.trip_liters = 0.0
        self.fuel_lph = 0.0
        self.disp_lph = 0.0
        self.speed_kmh = 0.0
        self.correction_pct = 0.0
        self.fuel_history: list[float] = []
        self.range_km = -1
        self.drive_avg_kml = 0.0
        self.prev_avg_kml = 0.0
        self.has_bcan_avg = False

        self._reset_rect = QRectF()
        self._corr_rect = QRectF()
        self._hover_target = ""
        self._first_update = True
        self.hypercar_mode = True
        self.lcars_mode = False
        self.xmas_mode = False
        self.internal_can_mode = False

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(33)
        self._anim_timer.timeout.connect(self._on_anim_tick)
        self.last_tick = time.monotonic()

    def set_internal_can_mode(self, internal: bool) -> None:
        if bool(internal) != self.internal_can_mode:
            self.internal_can_mode = bool(internal)
            self._hover_target = ""
            if self.internal_can_mode:
                self.odo_km = 0
                self._corr_rect = QRectF()
                self._reset_rect = QRectF()
            self.update()

    def set_theme(self, theme: str) -> None:
        nxt_lc = (theme == "lcars")
        nxt_xm = (theme == "xmas")
        nxt_hc = (theme == "black_solid")
        if nxt_hc != self.hypercar_mode or nxt_lc != self.lcars_mode or nxt_xm != self.xmas_mode:
            self.hypercar_mode = nxt_hc
            self.lcars_mode = nxt_lc
            self.xmas_mode = nxt_xm
            self.update()

    def update_bcan_fuel(self, range_km: int, drive_avg_kml: float, prev_avg_kml: float, has_bcan_avg: bool) -> None:
        self.range_km = int(range_km)
        self.drive_avg_kml = max(0.0, float(drive_avg_kml))
        self.prev_avg_kml = max(0.0, float(prev_avg_kml))
        self.has_bcan_avg = bool(has_bcan_avg)

    def _fmt_inst(self) -> str:
        if not self.has_data or self.inst_str == "---":
            return "---"
        if self.inst_kml <= 0.05:
            return "0.0"
        return AppLocale.format_fuel_from_kml(self.inst_kml, True)

    def _fmt_avg(self) -> str:
        return AppLocale.format_fuel_from_kml(self.avg_kml, self.avg_str != "---" and self.avg_kml > 0.05)

    def _fmt_drive(self) -> str:
        return AppLocale.format_fuel_from_kml(self.drive_avg_kml, self.drive_avg_kml > 0.1)

    def _fmt_prev(self) -> str:
        return AppLocale.format_fuel_from_kml(self.prev_avg_kml, self.prev_avg_kml > 0.1)

    def _fmt_trip(self) -> str:
        return f"{AppLocale.convert_dist(self.trip_a_km):.1f}"

    def _fmt_range(self) -> str:
        return str(AppLocale.convert_dist_int(self.range_km)) if self.range_km >= 0 else "---"

    def _fmt_odo(self) -> str:
        return format_km_with_dots(AppLocale.convert_dist_int(self.odo_km)) if self.odo_km > 0 else "---"

    def _eco_badge_text(self, moving: bool) -> str:
        if not self.has_data:
            return AppLocale.s(AppLocale.K_WAITING)
        if not moving:
            return AppLocale.s(AppLocale.K_IDLE)
        if self.inst_kml >= 18.0:
            return AppLocale.s(AppLocale.K_ECO_OPT)
        if self.inst_kml < 10.0:
            return AppLocale.s(AppLocale.K_HIGH_CONS)
        return AppLocale.s(AppLocale.K_NORMAL_DRV)

    def _build_avg_subtitle(self, fallback: str) -> str:
        if self.drive_avg_kml > 0.1 and self.prev_avg_kml > 0.1:
            return f"{AppLocale.s(AppLocale.K_THIS_DRIVE)} {self._fmt_drive()} · {AppLocale.s(AppLocale.K_PREV_DRIVE)} {self._fmt_prev()}"
        if self.prev_avg_kml > 0.1:
            return f"B-CAN · {AppLocale.s(AppLocale.K_PREV_DRIVE)} {self._fmt_prev()}"
        if self.drive_avg_kml > 0.1:
            return f"B-CAN · {AppLocale.s(AppLocale.K_THIS_DRIVE)} {self._fmt_drive()}"
        if self.has_bcan_avg:
            return f"B-CAN · {AppLocale.s(AppLocale.K_TRIP_A)} {AppLocale.s(AppLocale.K_AVG)}"
        return fallback

    def update_fuel(
        self,
        inst_str: str,
        inst_val: float,
        avg_str: str,
        avg_val: float,
        trip_a_km: float,
        odo_km: int,
        trip_liters: float,
        fuel_lph: float,
        speed_kmh: float,
        correction_pct: float,
        fuel_history: list[float],
    ) -> None:
        self.has_data = (inst_str != "---")
        self.inst_str = inst_str
        self.inst_kml = max(0.0, float(inst_val))
        self.avg_str = avg_str
        self.avg_kml = max(0.0, float(avg_val))
        self.trip_a_km = max(0.0, float(trip_a_km))
        self.odo_km = max(0, int(odo_km))
        self.trip_liters = max(0.0, float(trip_liters))
        self.fuel_lph = max(0.0, float(fuel_lph))
        self.speed_kmh = max(0.0, float(speed_kmh))
        self.correction_pct = float(correction_pct)
        self.fuel_history = list(fuel_history)[-60:]

        if self._first_update:
            self._first_update = False
            self.disp_inst = min(30.0, self.inst_kml)
            self.disp_avg = min(30.0, self.avg_kml)
            self.disp_lph = self.fuel_lph
            self.update()
        else:
            if not self._anim_timer.isActive():
                self.last_tick = time.monotonic()
                self._anim_timer.start()
            self.update()

    def _on_anim_tick(self) -> None:
        now = time.monotonic()
        dt = min(0.1, now - self.last_tick)
        self.last_tick = now
        rate = min(1.0, dt * 10.0)

        t_inst = min(30.0, self.inst_kml)
        t_avg = min(30.0, self.avg_kml)
        moving = False
        for attr, tgt in (("disp_inst", t_inst), ("disp_avg", t_avg), ("disp_lph", self.fuel_lph)):
            cur = getattr(self, attr)
            if abs(tgt - cur) > 0.03:
                setattr(self, attr, cur + (tgt - cur) * rate)
                moving = True
            else:
                setattr(self, attr, tgt)
        if not moving:
            self._anim_timer.stop()
        self.update()

    def mouseMoveEvent(self, event):
        pt = event.position()
        ht = ""
        if self._reset_rect.contains(pt):
            ht = "reset"
        elif self._corr_rect.contains(pt):
            ht = "corr"
        if ht != self._hover_target:
            self._hover_target = ht
            self.setCursor(Qt.CursorShape.PointingHandCursor if ht else Qt.CursorShape.ArrowCursor)
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        if self._hover_target:
            self._hover_target = ""
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pt = event.position()
            if self._reset_rect.contains(pt):
                self.reset_clicked.emit()
            elif self._corr_rect.contains(pt):
                self.correction_clicked.emit()
        super().mousePressEvent(event)

    def _draw_glass_shell(
        self, p: QPainter, rect: QRectF, hovered: bool = False, tint: QColor | None = None, with_rivets: bool = False
    ) -> None:
        if self.hypercar_mode:
            draw_pagani_plate(p, rect, hovered=hovered, alert_col=None, with_rivets=with_rivets)
            return
        g = QLinearGradient(rect.left(), rect.top(), rect.left(), rect.bottom())
        if hovered:
            g.setColorAt(0.0, QColor(16, 34, 62, 210))
            g.setColorAt(1.0, QColor(7, 15, 30, 228))
        else:
            g.setColorAt(0.0, QColor(11, 20, 38, 185))
            g.setColorAt(1.0, QColor(5, 10, 20, 212))
        p.setBrush(QBrush(g))
        if hovered:
            bc = QColor(76, 212, 255, 165)
        elif tint is not None:
            bc = QColor(tint.red(), tint.green(), tint.blue(), 80)
        else:
            bc = QColor(88, 142, 216, 46)
        p.setPen(QPen(bc, 1.0))
        p.drawRoundedRect(rect, 9.0, 9.0)

        sc = tint if tint is not None else QColor(180, 232, 255)
        spec_g = QLinearGradient(rect.left() + 10.0, rect.top(), rect.right() - 10.0, rect.top())
        spec_g.setColorAt(0.0, QColor(sc.red(), sc.green(), sc.blue(), 0))
        spec_g.setColorAt(0.5, QColor(sc.red(), sc.green(), sc.blue(), 75 if hovered else 36))
        spec_g.setColorAt(1.0, QColor(sc.red(), sc.green(), sc.blue(), 0))
        p.setPen(QPen(QBrush(spec_g), 1.0))
        p.drawLine(QPointF(rect.left() + 10.0, rect.top() + 0.6), QPointF(rect.right() - 10.0, rect.top() + 0.6))

    def _eco_color(self, kml: float, moving: bool) -> QColor:
        if self.hypercar_mode:
            if not self.has_data or not moving:
                return QColor("#DCE4EE")
            if kml >= 18.0:
                return QColor("#3AD49F")
            if kml < 10.0:
                return QColor("#F5A623")
            return QColor("#F2F6FA")
        if not self.has_data or not moving:
            return QColor("#4AD8FF")
        if kml >= 18.0:
            return QColor("#3CE6B5")
        if kml < 10.0:
            return QColor("#FFB74D")
        return QColor("#4AD8FF")

    def _paint_xmas_fuel(self, p: QPainter, w: float, h: float) -> None:
        moving = self.speed_kmh >= 2.0
        inst_col = XMAS_GOLD if (not self.has_data or not moving) else (XMAS_GREEN if self.inst_kml >= 18.0 else (XMAS_RED_BRIGHT if self.inst_kml < 10.0 else XMAS_SNOW))
        avg_col = (XMAS_GREEN if self.avg_kml >= 18.0 else XMAS_GOLD) if self.avg_str != "---" else XMAS_ICE

        draw_xmas_page_frame(p, w, h, "GLØGG & BENZIN // FORBRUGS-ANALYSE", "JULE-ECO", False)

        pad_x, pad_top, pad_bot, gap = 14.0, 32.0, 10.0, 8.0
        top_h, bot_h = 146.0, 74.0
        trend_h = max(70.0, h - pad_top - pad_bot - top_h - bot_h - gap * 2.0)
        half_w = (w - pad_x * 2.0 - gap) * 0.5

        r_inst = QRectF(pad_x, pad_top, half_w, top_h)
        r_avg = QRectF(pad_x + half_w + gap, pad_top, half_w, top_h)

        draw_xmas_card(p, r_inst, XMAS_RED, False, None)
        f = QFont("DejaVu Sans"); f.setBold(True); f.setPixelSize(10); p.setFont(f); p.setPen(XMAS_GOLD)
        p.drawText(QRectF(r_inst.left() + 14.0, r_inst.top() + 6.0, r_inst.width() - 28.0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"★ {AppLocale.s(AppLocale.K_INSTANT)} // {AppLocale.fuel_unit_upper()}")
        f.setPixelSize(39); p.setFont(f); p.setPen(inst_col)
        p.drawText(QRectF(r_inst.left() + 14.0, r_inst.top() + 26.0, r_inst.width() - 28.0, 48.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._fmt_inst())
        f.setPixelSize(11); p.setFont(f); p.setPen(XMAS_ICE)
        p.drawText(QRectF(r_inst.left() + 14.0, r_inst.top() + 76.0, r_inst.width() - 28.0, 18.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._eco_badge_text(moving))
        draw_xmas_bar(p, r_inst.left() + 14.0, r_inst.bottom() - 32.0, r_inst.width() - 28.0, 15.0, AppLocale.fuel_bar_fraction(self.disp_inst) if self.has_data else 0.0, 18, False, inst_col)

        draw_xmas_card(p, r_avg, XMAS_PINE, False, None)
        f.setPixelSize(10); p.setFont(f); p.setPen(XMAS_GOLD)
        p.drawText(QRectF(r_avg.left() + 14.0, r_avg.top() + 6.0, r_avg.width() - 120.0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"★ {AppLocale.s(AppLocale.K_AVG)} // {AppLocale.fuel_unit_upper()}")
        if self.internal_can_mode:
            self._corr_rect = QRectF()
        else:
            self._corr_rect = QRectF(r_avg.right() - 96.0, r_avg.top() + 7.0, 86.0, 22.0)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(XMAS_SNOW if self._hover_target == "corr" else XMAS_GOLD)
            p.drawRoundedRect(self._corr_rect, 10.0, 10.0)
            f.setPixelSize(9); p.setFont(f); p.setPen(QColor("#000000"))
            p.drawText(self._corr_rect, Qt.AlignmentFlag.AlignCenter, f"{AppLocale.s(AppLocale.K_CORR)} {self.correction_pct:+.0f}%")
        f.setPixelSize(39); p.setFont(f); p.setPen(avg_col)
        p.drawText(QRectF(r_avg.left() + 14.0, r_avg.top() + 26.0, r_avg.width() - 28.0, 48.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._fmt_avg())
        f.setPixelSize(11); p.setFont(f); p.setPen(XMAS_MUTED)
        p.drawText(QRectF(r_avg.left() + 14.0, r_avg.top() + 76.0, r_avg.width() - 28.0, 18.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._build_avg_subtitle(AppLocale.s(AppLocale.K_TRIP_A) if self.avg_str != "---" else AppLocale.s(AppLocale.K_DRIVE_CALC)))
        draw_xmas_bar(p, r_avg.left() + 14.0, r_avg.bottom() - 32.0, r_avg.width() - 28.0, 15.0, AppLocale.fuel_bar_fraction(self.disp_avg) if self.avg_str != "---" else 0.0, 18, True, avg_col)

        trend_y = pad_top + top_h + gap
        r_trend = QRectF(pad_x, trend_y, w - pad_x * 2.0, trend_h)
        draw_xmas_card(p, r_trend, XMAS_GOLD, False, None)
        f.setPixelSize(9); p.setFont(f); p.setPen(XMAS_GOLD)
        p.drawText(QRectF(r_trend.left() + 14.0, r_trend.top() + 3.0, 260.0, 15.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"❄ {AppLocale.s(AppLocale.K_LIVE_CURVE)} ({AppLocale.fuel_unit()})")
        plot_l, plot_r, plot_t, plot_b = r_trend.left() + 14.0, r_trend.right() - 12.0, r_trend.top() + 20.0, r_trend.bottom() - 10.0
        plot_w, plot_h = max(10.0, plot_r - plot_l), max(10.0, plot_b - plot_t)
        p.setPen(QPen(QColor(255, 209, 102, 95), 1.0, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(plot_l, plot_b - 0.5 * plot_h), QPointF(plot_r, plot_b - 0.5 * plot_h))
        if len(self.fuel_history) >= 2:
            lp = QPainterPath()
            step_x = plot_w / 59.0
            start_x = plot_r - (len(self.fuel_history) - 1) * step_x
            lx, ly = start_x, plot_b
            for i, v in enumerate(self.fuel_history):
                x, y = start_x + i * step_x, plot_b - AppLocale.fuel_bar_fraction(v) * plot_h
                lp.moveTo(x, y) if i == 0 else lp.lineTo(x, y)
                lx, ly = x, y
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(XMAS_GOLD, 2.2)); p.drawPath(lp)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(XMAS_RED_BRIGHT); p.drawEllipse(QPointF(lx, ly), 4.2, 4.2)

        bot_y = trend_y + trend_h + gap
        cw = (w - pad_x * 2.0 - gap * 3.0) / 4.0
        rects = [QRectF(pad_x + i * (cw + gap), bot_y, cw, bot_h) for i in range(4)]
        du = AppLocale.dist_unit_upper()
        fu = AppLocale.fuel_unit_upper()
        if self.internal_can_mode:
            self._reset_rect = QRectF()
            rng_col = XMAS_RED_BRIGHT if (0 <= self.range_km < 100) else XMAS_GREEN
            for rect, lbl, val, unit, col, fr in (
                (rects[0], AppLocale.s(AppLocale.K_TRIP_A), self._fmt_trip(), du, XMAS_GOLD, min(1.0, self.trip_a_km / 500.0)),
                (rects[1], AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du, rng_col, min(1.0, self.range_km / 750.0) if self.range_km >= 0 else 0.0),
                (rects[2], AppLocale.s(AppLocale.K_THIS_DRIVE), self._fmt_drive(), fu, XMAS_ICE, AppLocale.fuel_bar_fraction(self.drive_avg_kml)),
                (rects[3], AppLocale.s(AppLocale.K_PREV_DRIVE), self._fmt_prev(), fu, XMAS_GOLD, AppLocale.fuel_bar_fraction(self.prev_avg_kml)),
            ):
                draw_xmas_card(p, rect, col, False, None)
                x0, x1 = rect.left() + 12.0, rect.right() - 8.0
                f.setPixelSize(9); p.setFont(f); p.setPen(XMAS_GOLD)
                p.drawText(QRectF(x0, rect.top() + 4.0, x1 - x0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, lbl)
                f.setPixelSize(21); p.setFont(f); p.setPen(XMAS_SNOW)
                p.drawText(QRectF(x0, rect.top() + 21.0, x1 - x0 - 26.0, 28.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val)
                f.setPixelSize(10); p.setFont(f); p.setPen(XMAS_MUTED)
                p.drawText(QRectF(x0, rect.top() + 26.0, x1 - x0, 22.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)
                draw_xmas_bar(p, x0, rect.bottom() - 14.0, x1 - x0, 6.0, fr, 10, False, col)
            return
        self._reset_rect = rects[3]
        odo_sub = f"ODO {self._fmt_odo()}" if self.odo_km > 0 else AppLocale.s(AppLocale.K_TRIP_A)
        mid_card = (
            (rects[1], AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du, XMAS_RED_BRIGHT if self.range_km < 100 else XMAS_GREEN, min(1.0, self.range_km / 750.0))
            if self.range_km >= 0 else
            (rects[1], AppLocale.s(AppLocale.K_USED), f"{self.trip_liters:.2f}", "L", XMAS_GREEN, min(1.0, self.trip_liters / 40.0))
        )
        for rect, lbl, val, unit, col, fr in (
            (rects[0], odo_sub, self._fmt_trip(), du, XMAS_GOLD, min(1.0, self.trip_a_km / 500.0)),
            mid_card,
            (rects[2], AppLocale.s(AppLocale.K_FLOW), f"{self.fuel_lph:.1f}" if self.has_data else "---", "L/H", XMAS_RED_BRIGHT if self.fuel_lph > 12.0 else XMAS_ICE, min(1.0, self.disp_lph / 20.0) if self.has_data else 0.0),
        ):
            draw_xmas_card(p, rect, col, False, None)
            x0, x1 = rect.left() + 12.0, rect.right() - 8.0
            f.setPixelSize(9); p.setFont(f); p.setPen(XMAS_GOLD)
            p.drawText(QRectF(x0, rect.top() + 4.0, x1 - x0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, lbl)
            f.setPixelSize(21); p.setFont(f); p.setPen(XMAS_SNOW)
            p.drawText(QRectF(x0, rect.top() + 21.0, x1 - x0 - 26.0, 28.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val)
            f.setPixelSize(10); p.setFont(f); p.setPen(XMAS_MUTED)
            p.drawText(QRectF(x0, rect.top() + 26.0, x1 - x0, 22.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)
            draw_xmas_bar(p, x0, rect.bottom() - 14.0, x1 - x0, 6.0, fr, 10, False, col)

        hov_r = (self._hover_target == "reset")
        p.setBrush(XMAS_GOLD if hov_r else XMAS_RED); p.setPen(QPen(XMAS_GOLD, 1.8)); p.drawRoundedRect(self._reset_rect, 11.0, 11.0)
        f.setPixelSize(11); p.setFont(f); p.setPen(QColor("#000000") if hov_r else XMAS_SNOW)
        p.drawText(QRectF(self._reset_rect.left(), self._reset_rect.top() + 18.0, self._reset_rect.width(), 20.0), Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_RESET_TRIP))
        f.setPixelSize(9); p.setFont(f); p.setPen(QColor("#000000") if hov_r else XMAS_GOLD)
        p.drawText(QRectF(self._reset_rect.left(), self._reset_rect.top() + 38.0, self._reset_rect.width(), 18.0), Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_TAP_RESET))

    def _paint_lcars_fuel(self, p: QPainter, w: float, h: float) -> None:
        moving = self.speed_kmh >= 2.0
        inst_col = LCARS_GOLD if (not self.has_data or not moving) else (LCARS_GREEN if self.inst_kml >= 18.0 else (LCARS_RED if self.inst_kml < 10.0 else LCARS_ORANGE))
        avg_col = (LCARS_GREEN if self.avg_kml >= 18.0 else (LCARS_ORANGE if self.avg_kml < 10.0 else LCARS_GOLD)) if self.avg_str != "---" else LCARS_LAVENDER

        draw_lcars_page_frame(p, w, h, "FORBRUG & EFFEKTIVITET // ANALYSE",
                              "B-CAN TELEMETRI" if self.internal_can_mode else "MAF TELEMETRI", False)

        pad_l, pad_r, pad_top, pad_bot, gap = 22.0, 22.0, 24.0, 26.0, 8.0
        top_h = 148.0
        bot_h = 74.0
        trend_h = max(72.0, h - pad_top - pad_bot - top_h - bot_h - gap * 2.0)
        half_w = (w - pad_l - pad_r - gap) * 0.5

        r_inst = QRectF(pad_l, pad_top, half_w, top_h)
        r_avg = QRectF(pad_l + half_w + gap, pad_top, half_w, top_h)

        # Venstre kort: AKTUEL
        draw_lcars_card(p, r_inst, LCARS_ORANGE, False, None)
        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(LCARS_ORANGE)
        p.drawText(QRectF(r_inst.left() + 16.0, r_inst.top() + 6.0, r_inst.width() - 28.0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{AppLocale.s(AppLocale.K_INSTANT)} // {AppLocale.fuel_unit_upper()}")

        f.setPixelSize(40)
        p.setFont(f)
        p.setPen(inst_col)
        p.drawText(QRectF(r_inst.left() + 16.0, r_inst.top() + 26.0, r_inst.width() - 28.0, 48.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._fmt_inst())

        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(r_inst.left() + 16.0, r_inst.top() + 78.0, r_inst.width() - 28.0, 18.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._eco_badge_text(moving))

        inst_frac = AppLocale.fuel_bar_fraction(self.disp_inst) if self.has_data else 0.0
        draw_lcars_segmented_bar(p, r_inst.left() + 16.0, r_inst.bottom() - 34.0, r_inst.width() - 28.0, 16.0, inst_frac, 20, 1.1, inst_col)

        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_MUTED)
        p.drawText(QRectF(r_inst.left() + 16.0, r_inst.bottom() - 16.0, 40.0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "0")
        p.drawText(QRectF(r_inst.left() + 16.0, r_inst.bottom() - 16.0, r_inst.width() - 28.0, 14.0), Qt.AlignmentFlag.AlignCenter, f"{int(AppLocale.fuel_mid_ref())} {AppLocale.fuel_unit_upper()}")
        p.drawText(QRectF(r_inst.right() - 52.0, r_inst.bottom() - 16.0, 40.0, 14.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{int(AppLocale.fuel_scale_max())}+")

        # Højre kort: GENNEMSNIT + KORR-pille
        draw_lcars_card(p, r_avg, LCARS_LAVENDER, False, None)
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(LCARS_LAVENDER)
        p.drawText(QRectF(r_avg.left() + 16.0, r_avg.top() + 6.0, r_avg.width() - 120.0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{AppLocale.s(AppLocale.K_AVG)} // {AppLocale.fuel_unit_upper()}")

        if self.internal_can_mode:
            self._corr_rect = QRectF()
        else:
            self._corr_rect = QRectF(r_avg.right() - 98.0, r_avg.top() + 7.0, 88.0, 22.0)
            draw_lcars_pill(p, self._corr_rect.left(), self._corr_rect.top(), self._corr_rect.right(), self._corr_rect.bottom(),
                            LCARS_CYAN if self._hover_target == "corr" else LCARS_GOLD,
                            f"{AppLocale.s(AppLocale.K_CORR)} {self.correction_pct:+.0f}%", LCARS_BG, 9)

        f.setPixelSize(40)
        p.setFont(f)
        p.setPen(avg_col)
        p.drawText(QRectF(r_avg.left() + 16.0, r_avg.top() + 26.0, r_avg.width() - 28.0, 48.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._fmt_avg())

        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(LCARS_TEXT)
        p.drawText(QRectF(r_avg.left() + 16.0, r_avg.top() + 78.0, r_avg.width() - 28.0, 18.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   self._build_avg_subtitle(AppLocale.s(AppLocale.K_TRIP_A) if self.avg_str != "---" else AppLocale.s(AppLocale.K_DRIVE_CALC)))

        avg_frac = AppLocale.fuel_bar_fraction(self.disp_avg) if self.avg_str != "---" else 0.0
        draw_lcars_segmented_bar(p, r_avg.left() + 16.0, r_avg.bottom() - 34.0, r_avg.width() - 28.0, 16.0, avg_frac, 20, 1.1, avg_col)

        # Række 2: Live 60s kurve
        trend_y = pad_top + top_h + gap
        r_trend = QRectF(pad_l, trend_y, w - pad_l - pad_r, trend_h)
        draw_lcars_card(p, r_trend, LCARS_CYAN, False, None)
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_CYAN)
        p.drawText(QRectF(r_trend.left() + 16.0, r_trend.top() + 3.0, 260.0, 15.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{AppLocale.s(AppLocale.K_LIVE_CURVE)} // 60S ({AppLocale.fuel_unit()})")

        plot_l, plot_r = r_trend.left() + 16.0, r_trend.right() - 12.0
        plot_t, plot_b = r_trend.top() + 20.0, r_trend.bottom() - 10.0
        plot_w, plot_h = max(10.0, plot_r - plot_l), max(10.0, plot_b - plot_t)
        ref_y = plot_b - 0.5 * plot_h
        p.setPen(QPen(QColor(255, 204, 102, 95), 1.0, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(plot_l, ref_y), QPointF(plot_r, ref_y))

        if len(self.fuel_history) >= 2:
            lp = QPainterPath()
            step_x = plot_w / 59.0
            start_x = plot_r - (len(self.fuel_history) - 1) * step_x
            last_x, last_y = start_x, plot_b
            for i, v in enumerate(self.fuel_history):
                x = start_x + i * step_x
                y = plot_b - AppLocale.fuel_bar_fraction(v) * plot_h
                if i == 0:
                    lp.moveTo(x, y)
                else:
                    lp.lineTo(x, y)
                last_x, last_y = x, y
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(LCARS_CYAN, 2.2))
            p.drawPath(lp)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(LCARS_GOLD)
            p.drawEllipse(QPointF(last_x, last_y), 4.0, 4.0)

        # Række 3: 4 bundkort
        bot_y = trend_y + trend_h + gap
        cw = (w - pad_l - pad_r - gap * 3.0) / 4.0
        r_trip = QRectF(pad_l, bot_y, cw, bot_h)
        r_lit = QRectF(pad_l + (cw + gap), bot_y, cw, bot_h)
        r_flow = QRectF(pad_l + (cw + gap) * 2.0, bot_y, cw, bot_h)
        r_fourth = QRectF(pad_l + (cw + gap) * 3.0, bot_y, cw, bot_h)
        du = AppLocale.dist_unit_upper()
        fu = AppLocale.fuel_unit_upper()
        if self.internal_can_mode:
            self._reset_rect = QRectF()
            self._draw_lcars_fuel_metric(p, r_trip, AppLocale.s(AppLocale.K_TRIP_A), self._fmt_trip(), du, LCARS_GOLD, min(1.0, self.trip_a_km / 500.0))
            self._draw_lcars_fuel_metric(p, r_lit, AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du, LCARS_RED if (0 <= self.range_km < 100) else LCARS_CYAN, min(1.0, self.range_km / 750.0) if self.range_km >= 0 else 0.0)
            self._draw_lcars_fuel_metric(p, r_flow, AppLocale.s(AppLocale.K_THIS_DRIVE), self._fmt_drive(), fu, LCARS_ORANGE, AppLocale.fuel_bar_fraction(self.drive_avg_kml))
            self._draw_lcars_fuel_metric(p, r_fourth, AppLocale.s(AppLocale.K_PREV_DRIVE), self._fmt_prev(), fu, LCARS_LAVENDER, AppLocale.fuel_bar_fraction(self.prev_avg_kml))
            return
        self._reset_rect = r_fourth

        odo_sub = f"ODO {self._fmt_odo()}" if self.odo_km > 0 else AppLocale.s(AppLocale.K_TRIP_A)
        self._draw_lcars_fuel_metric(p, r_trip, odo_sub, self._fmt_trip(), du, LCARS_GOLD, min(1.0, self.trip_a_km / 500.0))
        if self.range_km >= 0:
            self._draw_lcars_fuel_metric(p, r_lit, AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du, LCARS_RED if self.range_km < 100 else LCARS_CYAN, min(1.0, self.range_km / 750.0))
        else:
            self._draw_lcars_fuel_metric(p, r_lit, AppLocale.s(AppLocale.K_USED), f"{self.trip_liters:.2f}", "L", LCARS_LAVENDER, min(1.0, self.trip_liters / 40.0))
        flow_str = f"{self.fuel_lph:.1f}" if self.has_data else "---"
        self._draw_lcars_fuel_metric(p, r_flow, AppLocale.s(AppLocale.K_FLOW), flow_str, "L/H", LCARS_RED if self.fuel_lph > 12.0 else LCARS_ORANGE, min(1.0, self.disp_lph / 20.0) if self.has_data else 0.0)

        hov_rst = (self._hover_target == "reset")
        draw_lcars_pill(p, self._reset_rect.left(), self._reset_rect.top(), self._reset_rect.right(), self._reset_rect.bottom(), LCARS_CYAN if hov_rst else LCARS_RUST)
        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(LCARS_BG if hov_rst else LCARS_WHITE)
        p.drawText(QRectF(self._reset_rect.left(), self._reset_rect.top() + 18.0, self._reset_rect.width(), 20.0), Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_RESET_TRIP))
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_BG if hov_rst else LCARS_GOLD)
        p.drawText(QRectF(self._reset_rect.left(), self._reset_rect.top() + 38.0, self._reset_rect.width(), 18.0), Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_TAP_RESET))

    def _draw_lcars_fuel_metric(self, p: QPainter, rect: QRectF, label: str, val: str, unit: str, bar_col: QColor, frac: float) -> None:
        draw_lcars_card(p, rect, bar_col, False, None)
        x0, x1 = rect.left() + 15.0, rect.right() - 8.0
        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(bar_col)
        p.drawText(QRectF(x0, rect.top() + 4.0, x1 - x0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
        f.setPixelSize(21)
        p.setFont(f)
        p.setPen(LCARS_WHITE)
        p.drawText(QRectF(x0, rect.top() + 21.0, x1 - x0 - 26.0, 28.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val)
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(x0, rect.top() + 26.0, x1 - x0, 22.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, unit)
        draw_lcars_segmented_bar(p, x0, rect.bottom() - 14.0, x1 - x0, 6.5, frac, 10, 1.1, bar_col)

    def _paint_hypercar_fuel(self, p: QPainter, w: float, h: float) -> None:
        """Koenigsegg SmartCenter + Pagani Utopia CNC-fræset effektivitets-konsol (kun black_solid)."""
        moving = self.speed_kmh >= 2.0
        inst_col = self._eco_color(self.inst_kml, moving)
        avg_col = self._eco_color(self.avg_kml, self.avg_str != "---")

        draw_forged_carbon_bg(p, w, h, warn=False, accent_col=inst_col)

        pad_x = 12.0
        pad_top = 10.0
        pad_bot = 10.0
        gap = 10.0
        bot_h = 92.0
        top_h = max(250.0, h - pad_top - pad_bot - bot_h - gap)

        left_w = 326.0
        right_w = w - pad_x * 2.0 - left_w - gap

        r_dial = QRectF(pad_x, pad_top, left_w, top_h)
        r_scope = QRectF(pad_x + left_w + gap, pad_top, right_w, top_h)

        # 1) Venstre modul: Pagani CNC-fræset 270° effektivitets-kronometer (0..30 km/L)
        self._draw_hc_fuel_chrono(p, r_dial, inst_col, moving)

        # 2) Højre modul: Koenigsegg SmartCenter gennemsnit + live effektivitets-oscilloskop
        self._draw_hc_fuel_scope(p, r_scope, inst_col, avg_col)

        # 3) Bund-dock: 4 affasede CNC titanium-kulfiber telemetrikort
        bot_y = pad_top + top_h + gap
        cw = (w - pad_x * 2.0 - gap * 3.0) / 4.0
        r_trip = QRectF(pad_x, bot_y, cw, bot_h)
        r_liters = QRectF(pad_x + (cw + gap), bot_y, cw, bot_h)
        r_flow = QRectF(pad_x + (cw + gap) * 2.0, bot_y, cw, bot_h)
        r_reset = QRectF(pad_x + (cw + gap) * 3.0, bot_y, cw, bot_h)
        du = AppLocale.dist_unit()
        fu = AppLocale.fuel_unit()
        if self.internal_can_mode:
            self._reset_rect = QRectF()
            self._draw_hc_bottom_card(
                p, r_trip, AppLocale.s(AppLocale.K_TRIP_A), self._fmt_trip(), du,
                min(1.0, self.trip_a_km / 500.0), QColor("#EEF4FA"),
                red_from=1.1, top_right="B-CAN",
            )
            self._draw_hc_bottom_card(
                p, r_liters, AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du,
                min(1.0, self.range_km / 750.0) if self.range_km >= 0 else 0.0,
                QColor("#FF2A3C") if (0 <= self.range_km < 100) else QColor("#3AD49F"),
                red_from=1.1,
            )
            self._draw_hc_bottom_card(
                p, r_flow, AppLocale.s(AppLocale.K_THIS_DRIVE), self._fmt_drive(), fu,
                AppLocale.fuel_bar_fraction(self.drive_avg_kml), QColor("#EEF4FA"),
                red_from=1.1,
            )
            self._draw_hc_bottom_card(
                p, r_reset, AppLocale.s(AppLocale.K_PREV_DRIVE), self._fmt_prev(), fu,
                AppLocale.fuel_bar_fraction(self.prev_avg_kml), QColor("#3AD49F"),
                red_from=1.1,
            )
            return
        self._reset_rect = r_reset

        odo_badge = f"ODO {self._fmt_odo()}" if self.odo_km > 0 else ""
        self._draw_hc_bottom_card(
            p, r_trip, AppLocale.s(AppLocale.K_TRIP_A), self._fmt_trip(), du,
            min(1.0, self.trip_a_km / 500.0), QColor("#EEF4FA"),
            red_from=1.1, top_right=odo_badge,
        )
        if self.range_km >= 0:
            self._draw_hc_bottom_card(
                p, r_liters, AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du,
                min(1.0, self.range_km / 750.0), QColor("#FF2A3C") if self.range_km < 100 else QColor("#3AD49F"),
                red_from=1.1, top_right=f"{self.trip_liters:.1f} L {AppLocale.s(AppLocale.K_USED)}",
            )
        else:
            self._draw_hc_bottom_card(
                p, r_liters, AppLocale.s(AppLocale.K_USED), f"{self.trip_liters:.2f}", "L",
                min(1.0, self.trip_liters / 40.0), QColor("#3AD49F"),
                red_from=0.88,
            )
        flow_str = f"{self.fuel_lph:.1f}" if self.has_data else "---"
        flow_col = QColor("#F5A623") if self.fuel_lph > 12.0 else QColor("#EEF4FA")
        self._draw_hc_bottom_card(
            p, r_flow, AppLocale.s(AppLocale.K_FLOW), flow_str, "L/h",
            min(1.0, self.disp_lph / 20.0) if self.has_data else 0.0, flow_col,
            red_from=0.72,
        )
        self._draw_hc_reset_card(p, r_reset)

    def _draw_hc_fuel_chrono(self, p: QPainter, rect: QRectF, inst_col: QColor, moving: bool) -> None:
        draw_pagani_plate(p, rect, with_rivets=True)

        # Header øverst i pladen
        hf = QFont("DejaVu Sans")
        hf.setPixelSize(9)
        hf.setBold(True)
        hf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.8)
        p.setFont(hf)
        p.setPen(QColor("#92A0B2"))
        p.drawText(QRectF(rect.left() + 20.0, rect.top() + 9.0, rect.width() - 40.0, 15.0),
                   Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_INSTANT))

        cx = rect.center().x()
        radius = min(rect.width() * 0.32, rect.height() * 0.345)
        cy = rect.top() + 34.0 + radius + 4.0

        draw_machined_bezel(p, cx, cy, radius)

        # Blød stemningsglød bag uret
        aura = QRadialGradient(cx, cy, radius * 1.15)
        aura.setColorAt(0.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 26 if self.has_data else 10))
        aura.setColorAt(1.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(aura))
        p.drawEllipse(QPointF(cx, cy), radius * 1.05, radius * 1.05)

        start_deg = 225.0
        sweep_deg = 270.0
        arc_r = radius - 6.0
        arc_rect = QRectF(cx - arc_r, cy - arc_r, arc_r * 2.0, arc_r * 2.0)

        # 30 præcisions-urstreger + skala efter aktiv enhed (km/L, L/100km, MPG)
        is_l100 = (AppLocale.get_effective_fuel_unit() == AppLocale.FUEL_L100)
        scale_max = AppLocale.fuel_scale_max()
        nf = QFont("DejaVu Sans")
        nf.setPixelSize(10)
        nf.setBold(True)
        p.setFont(nf)
        for t in range(31):
            frac = t / 30.0
            ang = math.radians(start_deg - frac * sweep_deg)
            ca, sa = math.cos(ang), -math.sin(ang)
            is_major = (t % 5 == 0)
            r_out = radius - 0.5
            r_in = radius - (11.5 if is_major else 6.0)
            is_eco_tick = (frac <= 0.30) if is_l100 else (frac >= 0.60)
            is_hi_tick = (frac >= 0.65) if is_l100 else (frac <= 0.27)
            if is_eco_tick:
                tc = QColor(58, 212, 159, 235 if is_major else 120)
            elif is_hi_tick:
                tc = QColor(245, 166, 35, 210 if is_major else 95)
            else:
                tc = QColor(232, 238, 246, 225 if is_major else 95)
            p.setPen(QPen(tc, 1.8 if is_major else 0.9))
            p.drawLine(QPointF(cx + ca * r_in, cy + sa * r_in), QPointF(cx + ca * r_out, cy + sa * r_out))

            if is_major:
                r_lbl = radius - 22.0
                lx = cx + ca * r_lbl
                ly = cy + sa * r_lbl
                p.setPen(QColor("#52E6B2") if is_eco_tick else QColor("#DCE4EE"))
                p.drawText(QRectF(lx - 14.0, ly - 8.0, 28.0, 16.0), Qt.AlignmentFlag.AlignCenter, str(int(round(frac * scale_max))))

        # Diskret spor + Eco-zone bue
        p.setBrush(Qt.BrushStyle.NoBrush)
        tr_pen = QPen(QColor(168, 182, 198, 34), 3.4)
        tr_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(tr_pen)
        p.drawArc(arc_rect, int(start_deg * 16), int(-sweep_deg * 16))

        ez_start = start_deg if is_l100 else (start_deg - 0.60 * sweep_deg)
        ez_span = (0.30 if is_l100 else 0.40) * sweep_deg
        ez_pen = QPen(QColor(58, 212, 159, 105), 3.6)
        ez_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(ez_pen)
        p.drawArc(arc_rect, int(ez_start * 16), int(-ez_span * 16))

        # Aktiv lysbue + ægte CNC skelet-viser
        frac = AppLocale.fuel_bar_fraction(self.disp_inst) if (self.has_data and self.inst_str != "---") else 0.0
        if frac > 0.005:
            span = sweep_deg * frac
            g_pen = QPen(QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 64), 7.5)
            g_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(g_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(-span * 16))

            c_pen = QPen(inst_col, 2.8)
            c_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(c_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(-span * 16))

        needle_deg = start_deg - frac * sweep_deg
        draw_hypercar_needle(p, cx, cy, radius - 5.0, needle_deg, inst_col, hub_radius=8.5)

        # Fordybet digital tæller-boks i urets åbne bundsektor
        box_w = 84.0
        box_h = 39.0
        box_r = QRectF(cx - box_w * 0.5, cy + radius * 0.37, box_w, box_h)
        bg = QLinearGradient(box_r.left(), box_r.top(), box_r.left(), box_r.bottom())
        bg.setColorAt(0.0, QColor(8, 10, 14, 245))
        bg.setColorAt(1.0, QColor(18, 22, 28, 248))
        p.setBrush(QBrush(bg))
        p.setPen(QPen(QColor(188, 200, 214, 115), 1.0))
        p.drawRoundedRect(box_r, 4.0, 4.0)

        vf = QFont("DejaVu Sans")
        vf.setPixelSize(21)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(box_r.left(), box_r.top() + 2.0, box_w, 23.0),
                   Qt.AlignmentFlag.AlignCenter, self._fmt_inst())

        uf = QFont("DejaVu Sans")
        uf.setPixelSize(8)
        uf.setBold(True)
        uf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)
        p.setFont(uf)
        p.setPen(QColor("#8E9BAC"))
        p.drawText(QRectF(box_r.left(), box_r.bottom() - 14.0, box_w, 12.0),
                   Qt.AlignmentFlag.AlignCenter, AppLocale.fuel_unit_upper())

        eco_badge = self._eco_badge_text(moving)

        pill_w = 156.0
        pill_h = 22.0
        pill_r = QRectF(cx - pill_w * 0.5, rect.bottom() - 32.0, pill_w, pill_h)
        p.setBrush(QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 26))
        p.setPen(QPen(QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 130), 1.0))
        p.drawRoundedRect(pill_r, 4.0, 4.0)

        bf = QFont("DejaVu Sans")
        bf.setPixelSize(9)
        bf.setBold(True)
        bf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.5)
        p.setFont(bf)
        p.setPen(inst_col)
        p.drawText(pill_r, Qt.AlignmentFlag.AlignCenter, eco_badge)

    def _draw_hc_fuel_scope(self, p: QPainter, rect: QRectF, inst_col: QColor, avg_col: QColor) -> None:
        draw_pagani_plate(p, rect, with_rivets=False)
        pad_l = 16.0
        pad_r = 16.0
        inner_w = rect.width() - pad_l - pad_r

        # --- Øverste KPI-sektion: GENNEMSNIT + klikbar KORR-knap + segment-bar ---
        lf = QFont("DejaVu Sans")
        lf.setPixelSize(9)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.6)
        p.setFont(lf)
        p.setPen(QColor("#8E9BAC"))
        p.drawText(QRectF(rect.left() + pad_l, rect.top() + 10.0, 220.0, 14.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{AppLocale.s(AppLocale.K_AVG)} · {AppLocale.s(AppLocale.K_TRIP_A)}")

        # Klikbar CNC KORR-knap øverst til højre (kun i ESP32/MAF-tilstand)
        if self.internal_can_mode:
            self._corr_rect = QRectF()
        else:
            cr = QRectF(rect.right() - pad_r - 92.0, rect.top() + 10.0, 92.0, 24.0)
            self._corr_rect = cr
            ch = (self._hover_target == "corr")
            cg = QLinearGradient(cr.left(), cr.top(), cr.left(), cr.bottom())
            if ch:
                cg.setColorAt(0.0, QColor(42, 49, 58, 240))
                cg.setColorAt(1.0, QColor(20, 24, 30, 248))
            else:
                cg.setColorAt(0.0, QColor(24, 29, 36, 225))
                cg.setColorAt(1.0, QColor(11, 14, 18, 240))
            p.setBrush(QBrush(cg))
            p.setPen(QPen(QColor("#FFFFFF") if ch else QColor(186, 198, 214, 115), 1.0))
            p.drawRoundedRect(cr, 4.0, 4.0)

            cf = QFont("DejaVu Sans")
            cf.setPixelSize(9)
            cf.setBold(True)
            cf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
            p.setFont(cf)
            p.setPen(QColor("#FFFFFF") if ch else QColor("#DCE4EE"))
            p.drawText(cr, Qt.AlignmentFlag.AlignCenter, f"{AppLocale.s(AppLocale.K_CORR)} {self.correction_pct:+.0f}%")

        # Stort krystalklart gennemsnitstal
        avg_disp_str = self._fmt_avg()
        vf = QFont("DejaVu Sans")
        vf.setPixelSize(36)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(QColor("#FFFFFF"))
        val_y = rect.top() + 24.0
        p.drawText(QRectF(rect.left() + pad_l, val_y, 140.0, 42.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, avg_disp_str)

        fm = QFontMetricsF(vf)
        vw = fm.horizontalAdvance(avg_disp_str)
        uf = QFont("DejaVu Sans")
        uf.setPixelSize(12)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#92A0B2"))
        p.drawText(QRectF(rect.left() + pad_l + vw + 6.0, val_y + 12.0, 74.0, 24.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.fuel_unit())

        # Delta vs gennemsnit
        if self.has_data and self.avg_str != "---" and self.speed_kmh >= 2.0:
            delta_disp = AppLocale.convert_fuel_from_kml(self.inst_kml) - AppLocale.convert_fuel_from_kml(self.avg_kml)
            better = (self.inst_kml >= self.avg_kml)
            d_col = QColor("#3AD49F") if better else QColor("#F5A623")
            d_txt = f"{delta_disp:+.1f} vs {AppLocale.s(AppLocale.K_AVG_LBL)}"
            df = QFont("DejaVu Sans")
            df.setPixelSize(10)
            df.setBold(True)
            df.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
            p.setFont(df)
            p.setPen(d_col)
            p.drawText(QRectF(rect.left() + pad_l + vw + 62.0, val_y + 14.0, 120.0, 20.0),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, d_txt)

        # Segmenteret effektivitets-bar under gennemsnitstallet
        avg_frac = AppLocale.fuel_bar_fraction(self.disp_avg) if self.avg_str != "---" else 0.0
        draw_segmented_bar(
            p, rect.left() + pad_l, rect.top() + 72.0, inner_w, 5.5,
            avg_frac, segments=28, red_from=1.1, active_col=avg_col,
        )

        # Børstet aluminium skillelinje
        div_y = rect.top() + 86.0
        dg = QLinearGradient(rect.left() + pad_l, div_y, rect.right() - pad_r, div_y)
        dg.setColorAt(0.0, QColor(200, 212, 226, 20))
        dg.setColorAt(0.5, QColor(218, 228, 240, 110))
        dg.setColorAt(1.0, QColor(200, 212, 226, 20))
        p.setPen(QPen(QBrush(dg), 1.0))
        p.drawLine(QPointF(rect.left() + pad_l, div_y), QPointF(rect.right() - pad_r, div_y))

        # --- Hovedområde: Koenigsegg Live Effektivitets-Oscilloskop (Søjler + Kurve) ---
        scale_max = AppLocale.fuel_scale_max()
        p.setFont(lf)
        p.setPen(QColor("#8E9BAC"))
        p.drawText(QRectF(rect.left() + pad_l, div_y + 7.0, 240.0, 14.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   AppLocale.s(AppLocale.K_LIVE_CURVE))

        p.setPen(QColor("#6E7C8E"))
        p.drawText(QRectF(rect.right() - pad_r - 120.0, div_y + 7.0, 120.0, 14.0),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                   f"60S · 0–{int(scale_max)} {AppLocale.fuel_unit()}")

        plot_l = rect.left() + pad_l + 22.0
        plot_r = rect.right() - pad_r
        plot_t = div_y + 28.0
        plot_b = rect.bottom() - 14.0
        plot_w = max(10.0, plot_r - plot_l)
        plot_h = max(10.0, plot_b - plot_t)

        # Teknisk oscilloskop-gitter (vandrette + lodrette linjer + skala-tal)
        sf = QFont("DejaVu Sans")
        sf.setPixelSize(8)
        sf.setBold(True)
        p.setFont(sf)
        for step_i in range(4):
            f_step = step_i / 3.0
            ry = plot_b - f_step * plot_h
            p.setPen(QPen(QColor(175, 190, 208, 38 if step_i in (0, 3) else 24), 1.0,
                          Qt.PenStyle.SolidLine if step_i == 0 else Qt.PenStyle.DashLine))
            p.drawLine(QPointF(plot_l, ry), QPointF(plot_r, ry))
            p.setPen(QColor("#6E7D90"))
            p.drawText(QRectF(rect.left() + pad_l - 2.0, ry - 6.0, 20.0, 12.0),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{int(round(f_step * scale_max))}")

        for k in range(1, 6):
            vx = plot_l + (k / 6.0) * plot_w
            p.setPen(QPen(QColor(175, 190, 208, 18), 1.0))
            p.drawLine(QPointF(vx, plot_t), QPointF(vx, plot_b))

        # Stiplet gennemsnits-referencelinje
        if self.avg_str != "---" and self.avg_kml > 0.1:
            ay = plot_b - AppLocale.fuel_bar_fraction(self.avg_kml) * plot_h
            p.setPen(QPen(QColor(58, 212, 159, 135), 1.0, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(plot_l, ay), QPointF(plot_r, ay))
            tag_r = QRectF(plot_r - 64.0, max(plot_t, ay - 14.0), 62.0, 13.0)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(10, 14, 18, 215))
            p.drawRoundedRect(tag_r, 3.0, 3.0)
            p.setPen(QColor("#3AD49F"))
            p.drawText(tag_r, Qt.AlignmentFlag.AlignCenter, f"{AppLocale.s(AppLocale.K_AVG_LBL)} {avg_disp_str}")

        pts = self.fuel_history
        if len(pts) < 2:
            p.setPen(QColor("#6F7E90"))
            wf = QFont("DejaVu Sans")
            wf.setPixelSize(11)
            p.setFont(wf)
            p.drawText(QRectF(plot_l, plot_t, plot_w, plot_h), Qt.AlignmentFlag.AlignCenter,
                       AppLocale.s(AppLocale.K_LIVE_CURVE) + "...")
            return

        step_x = plot_w / 59.0
        start_x = plot_r - (len(pts) - 1) * step_x
        bar_w = max(2.2, step_x * 0.56)

        line_p = QPainterPath()
        fill_p = QPainterPath()
        lx, ly = start_x, plot_b
        p.setPen(Qt.PenStyle.NoPen)
        for i, v in enumerate(pts):
            px = max(plot_l, start_x + i * step_x)
            frac = AppLocale.fuel_bar_fraction(v)
            py = plot_b - frac * plot_h

            # Translucent søjle pr. sekund (farvekodet efter effektivitet)
            if v >= 18.0:
                bc = QColor(58, 212, 159, 54)
            elif v < 10.0:
                bc = QColor(245, 166, 35, 52)
            else:
                bc = QColor(214, 224, 238, 44)
            bh = max(1.0, plot_b - py)
            p.setBrush(bc)
            p.drawRect(QRectF(px - bar_w * 0.5, py, bar_w, bh))

            if i == 0:
                line_p.moveTo(px, py)
                fill_p.moveTo(px, plot_b)
                fill_p.lineTo(px, py)
            else:
                line_p.lineTo(px, py)
                fill_p.lineTo(px, py)
            lx, ly = px, py

        fill_p.lineTo(lx, plot_b)
        fill_p.closeSubpath()

        ag = QLinearGradient(0, plot_t, 0, plot_b)
        ag.setColorAt(0.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 42))
        ag.setColorAt(1.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 0))
        p.setBrush(QBrush(ag))
        p.drawPath(fill_p)

        # Lysende optisk hvid/smaragd kurve hen over søjlerne
        p.setBrush(Qt.BrushStyle.NoBrush)
        gp = QPen(QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 80), 4.6)
        gp.setCapStyle(Qt.PenCapStyle.RoundCap)
        gp.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(gp)
        p.drawPath(line_p)

        cp = QPen(QColor("#F6FAFF"), 1.9)
        cp.setCapStyle(Qt.PenCapStyle.RoundCap)
        cp.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(cp)
        p.drawPath(line_p)

        # Live endepunkt med optisk glød
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 95))
        p.drawEllipse(QPointF(lx, ly), 6.0, 6.0)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(lx, ly), 2.8, 2.8)

    def _draw_hc_bottom_card(
        self,
        p: QPainter,
        rect: QRectF,
        label: str,
        val_str: str,
        unit: str,
        frac: float,
        accent: QColor,
        red_from: float = 0.85,
        top_right: str = "",
    ) -> None:
        draw_pagani_plate(p, rect, with_rivets=False)
        pad_l = 12.0
        pad_r = 12.0
        inner_w = rect.width() - pad_l - pad_r

        lf = QFont("DejaVu Sans")
        lf.setPixelSize(9)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)
        p.setFont(lf)
        p.setPen(QColor("#8E9BAC"))
        p.drawText(QRectF(rect.left() + pad_l, rect.top() + 9.0, inner_w, 14.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

        if top_right:
            rf = QFont("DejaVu Sans")
            rf.setPixelSize(8)
            rf.setBold(True)
            p.setFont(rf)
            p.setPen(QColor("#6C7B8E"))
            p.drawText(QRectF(rect.left() + pad_l, rect.top() + 9.0, inner_w, 14.0),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, top_right)

        vf = QFont("DejaVu Sans")
        vf.setPixelSize(24)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(QColor("#FFFFFF"))
        vy = rect.top() + 30.0
        p.drawText(QRectF(rect.left() + pad_l, vy, inner_w, 30.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val_str)

        fm = QFontMetricsF(vf)
        vw = fm.horizontalAdvance(val_str)
        uf = QFont("DejaVu Sans")
        uf.setPixelSize(11)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#8E9BAC"))
        p.drawText(QRectF(rect.left() + pad_l + vw + 5.0, vy + 6.0, max(10.0, inner_w - vw - 5.0), 22.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, unit)

        draw_segmented_bar(
            p, rect.left() + pad_l, rect.bottom() - 14.0, inner_w, 5.0,
            frac, segments=16, red_from=red_from, active_col=accent,
        )

    def _draw_hc_reset_card(self, p: QPainter, rect: QRectF) -> None:
        hovered = (self._hover_target == "reset")
        draw_pagani_plate(p, rect, hovered=hovered, with_rivets=False)

        cx = rect.center().x()
        cy = rect.top() + 31.0
        ic = QColor("#FFFFFF") if hovered else QColor("#D4DEE8")

        p.save()
        p.setPen(QPen(ic, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        r = 10.5
        p.drawArc(QRectF(cx - r, cy - r, r * 2.0, r * 2.0), 40 * 16, 285 * 16)
        p.drawLine(QPointF(cx + 8.0, cy - 6.8), QPointF(cx + 12.2, cy - 3.6))
        p.drawLine(QPointF(cx + 8.0, cy - 6.8), QPointF(cx + 4.8, cy - 2.6))
        p.restore()

        tf = QFont("DejaVu Sans")
        tf.setPixelSize(11)
        tf.setBold(True)
        tf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)
        p.setFont(tf)
        p.setPen(QColor("#FFFFFF") if hovered else QColor("#E4ECF4"))
        p.drawText(QRectF(rect.left() + 8.0, rect.top() + 50.0, rect.width() - 16.0, 16.0),
                   Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_RESET_TRIP))

        sf = QFont("DejaVu Sans")
        sf.setPixelSize(8)
        sf.setBold(True)
        sf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.1)
        p.setFont(sf)
        p.setPen(QColor("#8E9BAC"))
        p.drawText(QRectF(rect.left() + 8.0, rect.top() + 68.0, rect.width() - 16.0, 14.0),
                   Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_TAP_RESET))

    def _draw_fuel_dial(
        self,
        p: QPainter,
        rect: QRectF,
        title: str,
        val_str: str,
        disp_val: float,
        arc_col: QColor,
        sub_badge: str,
        show_corr_btn: bool = False,
    ) -> None:
        hc = self.hypercar_mode
        self._draw_glass_shell(p, rect, with_rivets=True)

        cx = rect.center().x()
        cy = rect.top() + rect.height() * 0.56
        radius = min(rect.width() * 0.24, rect.height() * 0.41)

        if hc:
            well_r = radius + 7.0
            well_g = QRadialGradient(cx, cy - radius * 0.25, well_r * 1.25)
            well_g.setColorAt(0.0, QColor(24, 20, 14, 210))
            well_g.setColorAt(0.72, QColor(9, 8, 6, 235))
            well_g.setColorAt(1.0, QColor(5, 4, 3, 245))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(well_g))
            p.drawEllipse(QPointF(cx, cy), well_r, well_r)

            bezel_g = QLinearGradient(cx - well_r, cy - well_r, cx + well_r, cy + well_r)
            bezel_g.setColorAt(0.0, QColor(240, 212, 152, 180))
            bezel_g.setColorAt(0.35, QColor(126, 98, 52, 120))
            bezel_g.setColorAt(0.68, QColor(214, 178, 114, 150))
            bezel_g.setColorAt(1.0, QColor(88, 66, 34, 110))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QBrush(bezel_g), 1.4))
            p.drawEllipse(QPointF(cx, cy), well_r, well_r)

            p.setPen(QPen(QColor(175, 140, 82, 48), 0.8))
            p.drawEllipse(QPointF(cx, cy), radius - 5.5, radius - 5.5)

        aura = QRadialGradient(cx, cy, radius * 1.45)
        aura.setColorAt(0.0, QColor(arc_col.red(), arc_col.green(), arc_col.blue(), (28 if hc else 34) if self.has_data else 12))
        aura.setColorAt(1.0, QColor(arc_col.red(), arc_col.green(), arc_col.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(aura))
        p.drawEllipse(QPointF(cx, cy), radius * 1.45, radius * 1.45)

        # Titel øverst
        lf = QFont("Georgia" if hc else "Sans Serif")
        lf.setPixelSize(10)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.5 if hc else 1.1)
        p.setFont(lf)
        p.setPen(QColor("#B9A27C") if hc else QColor("#8AA6CE"))
        p.drawText(QRectF(rect.left() + 12.0, rect.top() + 7.0, rect.width() - 24.0, 16.0),
                   Qt.AlignmentFlag.AlignCenter, title)

        # Valgfri klikbar korrektion-pill i øverste højre hjørne af Gennemsnit
        if show_corr_btn:
            cr = QRectF(rect.right() - 88.0, rect.top() + 7.0, 76.0, 20.0)
            self._corr_rect = cr
            ch = (self._hover_target == "corr")
            if hc:
                p.setBrush(QColor(38, 29, 16, 225) if ch else QColor(18, 15, 10, 200))
                p.setPen(QPen(QColor("#E6C687") if ch else QColor(186, 150, 88, 95), 1.0))
            else:
                p.setBrush(QColor(18, 36, 66, 210) if ch else QColor(12, 22, 42, 165))
                p.setPen(QPen(QColor("#48D6FF") if ch else QColor(88, 142, 216, 70), 1.0))
            p.drawRoundedRect(cr, 5.0, 5.0)
            cf = QFont("Georgia" if hc else "Sans Serif")
            cf.setPixelSize(9)
            cf.setBold(True)
            p.setFont(cf)
            if hc:
                p.setPen(QColor("#FFF6DE") if ch else QColor("#C6AF84"))
            else:
                p.setPen(QColor("#E8F5FF") if ch else QColor("#86A4CC"))
            p.drawText(cr, Qt.AlignmentFlag.AlignCenter, f"{AppLocale.s(AppLocale.K_CORR)} {self.correction_pct:+.0f}%")

        # 240° bue-ur
        arc_rect = QRectF(cx - radius, cy - radius, radius * 2.0, radius * 2.0)
        start_deg = 210.0
        sweep_deg = 240.0
        is_l100 = (AppLocale.get_effective_fuel_unit() == AppLocale.FUEL_L100)

        num_ticks = 30
        for t in range(num_ticks + 1):
            frac = t / float(num_ticks)
            ang = math.radians(start_deg - frac * sweep_deg)
            is_major = (t % 5 == 0)
            r_out = radius + 4.8
            r_in = radius + ((0.0 if is_major else 2.1) if hc else (0.8 if is_major else 2.3))
            x1 = cx + math.cos(ang) * r_in
            y1 = cy - math.sin(ang) * r_in
            x2 = cx + math.cos(ang) * r_out
            y2 = cy - math.sin(ang) * r_out
            is_eco_z = (frac <= 0.30) if is_l100 else (frac >= 0.60)
            if is_eco_z:
                tc = QColor(103, 200, 152, 160 if is_major else 72) if hc else QColor(60, 230, 181, 145 if is_major else 68)
            elif hc:
                tc = QColor(232, 198, 134, 170 if is_major else 70)
            else:
                tc = QColor(140, 188, 240, 115 if is_major else 48)
            p.setPen(QPen(tc, 1.4 if is_major else 0.85))
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        track_pen = QPen(QColor(178, 142, 84, 42) if hc else QColor(115, 160, 224, 42), 4.6 if hc else 5.2)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(track_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(arc_rect, int(start_deg * 16), int(-sweep_deg * 16))

        ez_start = start_deg if is_l100 else (start_deg - 0.60 * sweep_deg)
        ez_span = (0.30 if is_l100 else 0.40) * sweep_deg
        ez_pen = QPen(QColor(103, 200, 152, 74) if hc else QColor(60, 230, 181, 68), 4.6 if hc else 5.2)
        ez_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(ez_pen)
        p.drawArc(arc_rect, int(ez_start * 16), int(-ez_span * 16))

        frac = AppLocale.fuel_bar_fraction(disp_val) if (self.has_data and val_str != "---") else 0.0
        if frac > 0.005:
            span = sweep_deg * frac
            glow_pen = QPen(QColor(arc_col.red(), arc_col.green(), arc_col.blue(), 68 if hc else 72), 9.2 if hc else 10.0)
            glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(glow_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(-span * 16))

            core_pen = QPen(arc_col, 4.0 if hc else 4.6)
            core_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(core_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(-span * 16))

            if hc:
                draw_pagani_pointer(p, cx, cy, radius, start_deg - span, arc_col)
            else:
                tip_ang = math.radians(start_deg - span)
                tx = cx + math.cos(tip_ang) * radius
                ty = cy - math.sin(tip_ang) * radius
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#F4FDFF"))
                p.drawEllipse(QPointF(tx, ty), 3.0, 3.0)

        # Centralt stort tal + enhed
        vf = QFont("Georgia" if hc else "Sans Serif")
        vf.setBold(True)
        vf.setPixelSize(33 if hc else 34)
        p.setFont(vf)
        p.setPen(QColor("#FAF3E3") if hc else QColor("#F5FAFF"))
        p.drawText(QRectF(cx - radius, cy - 22.0, radius * 2.0, 36.0), Qt.AlignmentFlag.AlignCenter, val_str)

        uf = QFont("Georgia" if hc else "Sans Serif")
        uf.setPixelSize(11)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#A9926C") if hc else QColor("#7492BA"))
        p.drawText(QRectF(cx - radius, cy + 14.0, radius * 2.0, 16.0), Qt.AlignmentFlag.AlignCenter, AppLocale.fuel_unit())

        # Min/Max + eco-status nederst
        sf = QFont("Georgia" if hc else "Sans Serif")
        sf.setPixelSize(9)
        p.setFont(sf)
        p.setPen(QColor("#786649") if hc else QColor("#4F6A90"))
        p.drawText(QRectF(cx - radius - 10.0, cy + radius * 0.52, 28.0, 14.0), Qt.AlignmentFlag.AlignCenter, "0")
        p.drawText(QRectF(cx + radius - 18.0, cy + radius * 0.52, 28.0, 14.0), Qt.AlignmentFlag.AlignCenter, str(int(AppLocale.fuel_scale_max())))

        if sub_badge:
            bf = QFont("Georgia" if hc else "Sans Serif")
            bf.setPixelSize(9)
            bf.setBold(True)
            bf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.1 if hc else 0.9)
            p.setFont(bf)
            p.setPen(arc_col)
            p.drawText(QRectF(cx - radius, rect.bottom() - 20.0, radius * 2.0, 14.0),
                       Qt.AlignmentFlag.AlignCenter, sub_badge)

    def paintEvent(self, event):
        w = float(self.width())
        h = float(self.height())
        if w <= 0 or h <= 0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        if self.lcars_mode:
            self._paint_lcars_fuel(p, w, h)
            return
        if self.xmas_mode:
            self._paint_xmas_fuel(p, w, h)
            return
        if self.hypercar_mode:
            self._paint_hypercar_fuel(p, w, h)
            return

        hc = self.hypercar_mode
        moving = self.speed_kmh >= 2.0
        inst_col = self._eco_color(self.inst_kml, moving)
        avg_col = self._eco_color(self.avg_kml, self.avg_str != "---")

        if hc:
            draw_forged_carbon_bg(p, w, h, warn=False, accent_col=inst_col)
        else:
            p.fillRect(QRectF(0, 0, w, h), QColor("#02050B"))
            bg_rad = QRadialGradient(w * 0.50, h * 0.26, w * 0.62)
            bg_rad.setColorAt(0.0, QColor(14, 34, 68, 70))
            bg_rad.setColorAt(0.55, QColor(6, 15, 32, 30))
            bg_rad.setColorAt(1.0, QColor(2, 5, 11, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(bg_rad))
            p.drawRect(QRectF(0, 0, w, h))

            top_g = QLinearGradient(0, 0, 0, 26.0)
            top_g.setColorAt(0.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 30))
            top_g.setColorAt(1.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 0))
            p.setBrush(QBrush(top_g))
            p.drawRect(QRectF(0, 0, w, 26.0))

            bot_g = QLinearGradient(0, h, 0, h - 26.0)
            bot_g.setColorAt(0.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 22))
            bot_g.setColorAt(1.0, QColor(inst_col.red(), inst_col.green(), inst_col.blue(), 0))
            p.setBrush(QBrush(bot_g))
            p.drawRect(QRectF(0, h - 26.0, w, 26.0))

        # Layout-mål
        pad_x = 12.0
        pad_top = 10.0
        pad_bot = 10.0
        gap = 8.0

        hero_h = 172.0
        bot_h = 84.0
        trend_h = max(78.0, h - pad_top - pad_bot - hero_h - bot_h - gap * 2.0)

        # --- Række 1: 2 Hero-ure (AKTUEL + GENNEMSNIT) ---
        hw = (w - pad_x * 2.0 - gap) / 2.0
        r_inst = QRectF(pad_x, pad_top, hw, hero_h)
        r_avg = QRectF(pad_x + hw + gap, pad_top, hw, hero_h)

        eco_badge = self._eco_badge_text(moving)
        avg_badge = self._build_avg_subtitle(AppLocale.s(AppLocale.K_TRIP_A) if self.avg_str != "---" else AppLocale.s(AppLocale.K_DRIVE_CALC))
        self._draw_fuel_dial(p, r_inst, AppLocale.s(AppLocale.K_INSTANT), self._fmt_inst(), self.disp_inst, inst_col, eco_badge, False)
        self._draw_fuel_dial(p, r_avg, AppLocale.s(AppLocale.K_AVG), self._fmt_avg(), self.disp_avg, avg_col, avg_badge, not self.internal_can_mode)
        if self.internal_can_mode:
            self._corr_rect = QRectF()

        # --- Række 2: Live Forbrugshistorik-kurve ---
        trend_y = pad_top + hero_h + gap
        r_trend = QRectF(pad_x, trend_y, w - pad_x * 2.0, trend_h)
        self._draw_glass_shell(p, r_trend)
        self._draw_trend_strip(p, r_trend, inst_col)

        # --- Række 3: 4 kort ---
        bot_y = trend_y + trend_h + gap
        cw = (w - pad_x * 2.0 - gap * 3.0) / 4.0
        r_trip = QRectF(pad_x, bot_y, cw, bot_h)
        r_liters = QRectF(pad_x + (cw + gap), bot_y, cw, bot_h)
        r_flow = QRectF(pad_x + (cw + gap) * 2.0, bot_y, cw, bot_h)
        r_reset = QRectF(pad_x + (cw + gap) * 3.0, bot_y, cw, bot_h)

        c_primary = QColor("#E6C687") if hc else QColor("#4AD8FF")
        c_eco = QColor("#67C898") if hc else QColor("#3CE6B5")
        c_warn = QColor("#E8943A") if hc else QColor("#FFB74D")
        du = AppLocale.dist_unit()
        fu = AppLocale.fuel_unit()
        if self.internal_can_mode:
            self._reset_rect = QRectF()
            self._draw_bottom_metric(
                p, r_trip, AppLocale.s(AppLocale.K_TRIP_A), self._fmt_trip(), du,
                min(1.0, self.trip_a_km / 500.0), c_primary, top_right="B-CAN",
            )
            self._draw_bottom_metric(
                p, r_liters, AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du,
                min(1.0, self.range_km / 750.0) if self.range_km >= 0 else 0.0,
                QColor("#FF6B78") if (0 <= self.range_km < 100) else c_eco,
            )
            self._draw_bottom_metric(
                p, r_flow, AppLocale.s(AppLocale.K_THIS_DRIVE), self._fmt_drive(), fu,
                AppLocale.fuel_bar_fraction(self.drive_avg_kml), c_primary,
            )
            self._draw_bottom_metric(
                p, r_reset, AppLocale.s(AppLocale.K_PREV_DRIVE), self._fmt_prev(), fu,
                AppLocale.fuel_bar_fraction(self.prev_avg_kml), c_eco,
            )
            return
        self._reset_rect = r_reset

        odo_badge = f"{AppLocale.s(AppLocale.K_TOTAL_KM)} {self._fmt_odo()}" if self.odo_km > 0 else ""
        self._draw_bottom_metric(
            p, r_trip, AppLocale.s(AppLocale.K_TRIP_A), self._fmt_trip(), du,
            min(1.0, self.trip_a_km / 500.0), c_primary, top_right=odo_badge
        )
        if self.range_km >= 0:
            self._draw_bottom_metric(
                p, r_liters, AppLocale.s(AppLocale.K_RANGE), self._fmt_range(), du,
                min(1.0, self.range_km / 750.0), QColor("#FF6B78") if self.range_km < 100 else c_eco,
                top_right=f"{self.trip_liters:.1f} L {AppLocale.s(AppLocale.K_USED)}",
            )
        else:
            self._draw_bottom_metric(
                p, r_liters, AppLocale.s(AppLocale.K_USED), f"{self.trip_liters:.2f}", "L",
                min(1.0, self.trip_liters / 40.0), c_eco
            )
        flow_str = f"{self.fuel_lph:.1f}" if self.has_data else "---"
        flow_col = c_warn if self.fuel_lph > 12.0 else c_primary
        self._draw_bottom_metric(
            p, r_flow, AppLocale.s(AppLocale.K_FLOW), flow_str, "L/h",
            min(1.0, self.disp_lph / 20.0) if self.has_data else 0.0, flow_col
        )
        self._draw_reset_card(p, r_reset)

    def _draw_trend_strip(self, p: QPainter, rect: QRectF, accent: QColor) -> None:
        hc = self.hypercar_mode
        pad_l = 14.0
        pad_r = 14.0
        lf = QFont("Georgia" if hc else "Sans Serif")
        lf.setPixelSize(9 if hc else 10)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3 if hc else 1.0)
        p.setFont(lf)
        p.setPen(QColor("#B09A74") if hc else QColor("#7D99C2"))
        p.drawText(QRectF(rect.left() + pad_l, rect.top() + 7.0, 260.0, 15.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   f"{AppLocale.s(AppLocale.K_LIVE_CURVE)} ({AppLocale.fuel_unit()})")

        if self.avg_str != "---":
            p.setPen(QColor("#E6C687") if hc else QColor("#60B8DF"))
            p.drawText(QRectF(rect.right() - pad_r - 120.0, rect.top() + 7.0, 120.0, 15.0),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       f"{AppLocale.s(AppLocale.K_AVG_LBL)} {self._fmt_avg()} {AppLocale.fuel_unit()}")

        plot_l = rect.left() + pad_l
        plot_r = rect.right() - pad_r
        plot_t = rect.top() + 26.0
        plot_b = rect.bottom() - 10.0
        plot_w = max(10.0, plot_r - plot_l)
        plot_h = max(10.0, plot_b - plot_t)

        for ref_f in (1.0 / 3.0, 2.0 / 3.0):
            ry = plot_b - ref_f * plot_h
            p.setPen(QPen(QColor(186, 152, 92, 36) if hc else QColor(80, 130, 200, 32), 1.0, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(plot_l, ry), QPointF(plot_r, ry))

        if self.avg_str != "---" and self.avg_kml > 0.1:
            ay = plot_b - AppLocale.fuel_bar_fraction(self.avg_kml) * plot_h
            p.setPen(QPen(QColor(232, 198, 134, 110) if hc else QColor(74, 216, 255, 95), 1.0, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(plot_l, ay), QPointF(plot_r, ay))

        pts = self.fuel_history
        if len(pts) < 2:
            p.setPen(QColor("#8C7B5E") if hc else QColor("#526E94"))
            wf = QFont("Georgia" if hc else "Sans Serif")
            wf.setPixelSize(11)
            p.setFont(wf)
            p.drawText(QRectF(plot_l, plot_t, plot_w, plot_h), Qt.AlignmentFlag.AlignCenter,
                       AppLocale.s(AppLocale.K_LIVE_CURVE) + "...")
            return

        step_x = plot_w / 59.0
        start_x = plot_r - (len(pts) - 1) * step_x
        line_p = QPainterPath()
        fill_p = QPainterPath()
        lx, ly = start_x, plot_b
        for i, v in enumerate(pts):
            px = max(plot_l, start_x + i * step_x)
            py = plot_b - AppLocale.fuel_bar_fraction(v) * plot_h
            if i == 0:
                line_p.moveTo(px, py)
                fill_p.moveTo(px, plot_b)
                fill_p.lineTo(px, py)
            else:
                line_p.lineTo(px, py)
                fill_p.lineTo(px, py)
            lx, ly = px, py
        fill_p.lineTo(lx, plot_b)
        fill_p.closeSubpath()

        ag = QLinearGradient(0, plot_t, 0, plot_b)
        ag.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 82))
        ag.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(ag))
        p.drawPath(fill_p)

        p.setBrush(Qt.BrushStyle.NoBrush)
        gp = QPen(QColor(accent.red(), accent.green(), accent.blue(), 75), 4.8)
        gp.setCapStyle(Qt.PenCapStyle.RoundCap)
        gp.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(gp)
        p.drawPath(line_p)

        cp = QPen(accent, 2.0)
        cp.setCapStyle(Qt.PenCapStyle.RoundCap)
        cp.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(cp)
        p.drawPath(line_p)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FFF8E8") if hc else QColor("#F4FDFF"))
        p.drawEllipse(QPointF(lx, ly), 2.8, 2.8)

    def _draw_bottom_metric(
        self,
        p: QPainter,
        rect: QRectF,
        label: str,
        val_str: str,
        unit: str,
        frac: float,
        accent: QColor,
        top_right: str = "",
    ) -> None:
        hc = self.hypercar_mode
        self._draw_glass_shell(p, rect)
        pad_l = 12.0
        pad_r = 12.0
        inner_w = rect.width() - pad_l - pad_r

        lf = QFont("Georgia" if hc else "Sans Serif")
        lf.setPixelSize(9 if hc else 10)
        lf.setBold(True)
        lf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2 if hc else 0.9)
        p.setFont(lf)
        p.setPen(QColor("#A89472") if hc else QColor("#7D99C2"))
        p.drawText(QRectF(rect.left() + pad_l, rect.top() + 8.0, inner_w, 15.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

        if top_right:
            rf = QFont("Georgia" if hc else "Sans Serif")
            rf.setPixelSize(9)
            rf.setBold(True)
            p.setFont(rf)
            p.setPen(QColor("#8E7B5B") if hc else QColor("#5C7AA4"))
            p.drawText(QRectF(rect.left() + pad_l, rect.top() + 8.0, inner_w, 15.0),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, top_right)

        vf = QFont("Georgia" if hc else "Sans Serif")
        vf.setPixelSize(22 if hc else 23)
        vf.setBold(True)
        p.setFont(vf)
        p.setPen(QColor("#FAF3E3") if hc else QColor("#F2F8FF"))
        vy = rect.top() + rect.height() * 0.34
        p.drawText(QRectF(rect.left() + pad_l, vy, inner_w, 30.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val_str)

        fm = QFontMetricsF(vf)
        vw = fm.horizontalAdvance(val_str)
        uf = QFont("Georgia" if hc else "Sans Serif")
        uf.setPixelSize(11)
        uf.setBold(True)
        p.setFont(uf)
        p.setPen(QColor("#A38C66") if hc else QColor("#6E8AB2"))
        p.drawText(QRectF(rect.left() + pad_l + vw + 5.0, vy + 5.0, max(10.0, inner_w - vw - 5.0), 26.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, unit)

        bar_y = rect.bottom() - 10.0
        bar_h = 2.4 if hc else 2.6
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(178, 142, 84, 38) if hc else QColor(130, 175, 235, 36))
        p.drawRoundedRect(QRectF(rect.left() + pad_l, bar_y, inner_w, bar_h), 1.2, 1.2)
        fw = inner_w * max(0.0, min(1.0, frac))
        if fw > 1.5:
            bg = QLinearGradient(rect.left() + pad_l, 0, rect.left() + pad_l + fw, 0)
            bg.setColorAt(0.0, QColor(126, 92, 38, 215) if hc else QColor(34, 112, 220, 200))
            bg.setColorAt(1.0, accent)
            p.setBrush(QBrush(bg))
            p.drawRoundedRect(QRectF(rect.left() + pad_l, bar_y, fw, bar_h), 1.2, 1.2)
            p.setBrush(QColor(255, 246, 218, 225) if hc else QColor(230, 250, 255, 210))
            p.drawEllipse(QPointF(rect.left() + pad_l + fw, bar_y + bar_h * 0.5), 1.8, 1.8)

    def _draw_reset_card(self, p: QPainter, rect: QRectF) -> None:
        hc = self.hypercar_mode
        hovered = (self._hover_target == "reset")
        accent = QColor("#E6C687") if hc else QColor("#48D6FF")
        self._draw_glass_shell(p, rect, hovered=hovered, tint=accent)

        cx = rect.center().x()
        cy = rect.top() + rect.height() * 0.37

        p.save()
        idle_ic = QColor("#C6A464") if hc else QColor("#7ADFFF")
        p.setPen(QPen(accent if hovered else idle_ic, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        r = 10.0
        p.drawArc(QRectF(cx - r, cy - r, r * 2.0, r * 2.0), 40 * 16, 285 * 16)
        p.drawLine(QPointF(cx + 7.5, cy - 6.5), QPointF(cx + 11.5, cy - 3.5))
        p.drawLine(QPointF(cx + 7.5, cy - 6.5), QPointF(cx + 4.5, cy - 2.5))
        p.restore()

        tf = QFont("Georgia" if hc else "Sans Serif")
        tf.setPixelSize(11 if hc else 12)
        tf.setBold(True)
        tf.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2 if hc else 0.9)
        p.setFont(tf)
        if hc:
            p.setPen(QColor("#FFF8E8") if hovered else QColor("#E6D4B2"))
        else:
            p.setPen(QColor("#F4FAFF") if hovered else QColor("#C8E0FC"))
        p.drawText(QRectF(rect.left() + 8.0, rect.top() + rect.height() * 0.56, rect.width() - 16.0, 18.0),
                   Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_RESET_TRIP))

        sf = QFont("Georgia" if hc else "Sans Serif")
        sf.setPixelSize(9)
        p.setFont(sf)
        p.setPen(QColor("#927F60") if hc else QColor("#627FA6"))
        p.drawText(QRectF(rect.left() + 8.0, rect.top() + rect.height() * 0.76, rect.width() - 16.0, 14.0),
                   Qt.AlignmentFlag.AlignCenter, AppLocale.s(AppLocale.K_TAP_RESET))


# ==============================================================================
# 1:1 Port af CarStatusView.java (inkl. alle 64 pre-baked hrv_doors_XX.jpg)
# ==============================================================================

class CarStatusWidget(QWidget):
    theme_changed = pyqtSignal(str)

    COL_BG = QColor("#000000")
    COL_WIPER = QColor("#63E6A0")
    COL_RED = QColor("#FF4444")
    COL_GREEN = QColor("#00E676")
    COL_AMBER = QColor("#FFB300")
    COL_AMBER_DIM = QColor("#8A6200")
    COL_IDLE = QColor("#3E5B88")
    COL_IDLE_TEXT = QColor("#9EB8E0")
    COL_SUB_TEXT = QColor("#B8D0F0")
    COL_YELLOW = QColor("#FFCC00")
    COL_CYAN = QColor("#38D9FF")
    COL_PARK = QColor("#63E6A0")
    COL_HIGHBEAM = QColor("#4FC3F7")
    COL_PILL_BG = QColor(0x0A, 0x16, 0x30, 0xCC)
    COL_PILL_BORDER = QColor(0x2E, 0x5A, 0xA8, 0xAA)
    COL_HEAT_LO = QColor("#FF9800")
    COL_HEAT_HI = QColor("#FF4444")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.blink_left = False
        self.blink_right = False
        self.wiper_mode = 0
        self.light_mode = 0
        self.clutch_pct = 0
        self.brake_on = False
        self.brake_rel = 0
        self.epb_on = False
        self.epb_state = 0
        self.reverse_on = False

        self.door_fl = False
        self.door_fr = False
        self.door_rl = False
        self.door_rr = False
        self.trunk_open = False
        self.hood_open = False

        self.fog_front = False
        self.fog_rear = False
        self.seat_heat_l = 0
        self.seat_heat_r = 0
        self.odo_km = 0
        self.trip_a10 = 0

        # Venstre side live-telemetri (opdateres fra OBD + Trip)
        self.live_inst_kml = "---"
        self.live_avg_kml = "---"
        self.live_trip_km = 0.0
        self.live_rpm_str = "---"
        self.live_speed_str = "---"
        self.live_temp_str = "---"
        self.live_batt_str = "---"
        self.live_high_temp = False
        self.live_rpm_val = 0.0
        self.live_speed_val = 0.0
        self.live_inst_val = 0.0
        self.live_avg_val = 0.0
        self.live_bcan_active = False
        self.bcan_range_km = -1

        # S-Class blød LED ind-/udtoning (0.0 .. 1.0)
        self._first_state = True
        self.pos_alpha = 0.0
        self.low_alpha = 0.0
        self.high_alpha = 0.0
        self.ffog_alpha = 0.0
        self.rfog_alpha = 0.0
        self.brake_alpha = 0.0
        self.blink_l_alpha = 0.0
        self.blink_r_alpha = 0.0
        self.warn_ambient_alpha = 0.0

        self.has_climate = False
        self.clim_fan = 0
        self.clim_temp_l10 = 215
        self.clim_temp_r10 = 215
        self.clim_mode = 0
        self.clim_ac = 0
        self.clim_recirc = False
        self.clim_rear_def = False
        self.clim_sync = True

        self.wiper_phase = 0.0
        self.wiper_pause_left = 0.0
        self.last_tick = time.monotonic()
        self.img_rect = QRectF()

        self._pixmap_cache: dict[tuple[str, int], QPixmap] = {}
        self.car_theme = "black_solid"
        self.internal_can_mode = False
        self.current_mask = 0
        self._load_door_pixmap(0)

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_anim_tick)

    def set_internal_can_mode(self, internal: bool) -> None:
        if bool(internal) != self.internal_can_mode:
            self.internal_can_mode = bool(internal)
            if self.internal_can_mode:
                self.door_fr = False
                self.door_rl = False
                self.door_rr = False
                self.trunk_open = False
                self.hood_open = False
                self.seat_heat_l = 0
                self.seat_heat_r = 0
                self.odo_km = 0
                self._load_door_pixmap(1 if self.door_fl else 0)
            self.update()

    def set_theme(self, theme: str) -> None:
        if theme == "xray":
            nxt = "xray"
        elif theme == "lcars":
            nxt = "lcars"
        elif theme == "xmas":
            nxt = "xmas"
        else:
            nxt = "black_solid"
        if nxt != self.car_theme:
            self.car_theme = nxt
            self._load_door_pixmap(self.current_mask)
            self._update_anim_timer()
            self.update()
            self.theme_changed.emit(nxt)

    def _is_hypercar(self) -> bool:
        return self.car_theme == "black_solid"

    def _is_lcars(self) -> bool:
        return self.car_theme == "lcars"

    def _is_xmas(self) -> bool:
        return self.car_theme == "xmas"

    def _uses_solid_car(self) -> bool:
        return self.car_theme in ("black_solid", "lcars", "xmas")

    def mouseDoubleClickEvent(self, event):
        if self.car_theme == "black_solid":
            self.set_theme("lcars")
        elif self.car_theme == "lcars":
            self.set_theme("xmas")
        elif self.car_theme == "xmas":
            self.set_theme("xray")
        else:
            self.set_theme("black_solid")
        super().mouseDoubleClickEvent(event)

    def _load_door_pixmap(self, mask: int) -> QPixmap | None:
        mask = max(0, min(63, mask))
        self.current_mask = mask
        prefix = "hrv_solid" if self._uses_solid_car() else "hrv_doors"
        key = (prefix, mask)
        if key not in self._pixmap_cache:
            img_path = DRAWABLE_DIR / f"{prefix}_{mask:02d}.jpg"
            if img_path.is_file():
                pm = QPixmap(str(img_path))
                if not pm.isNull():
                    self._pixmap_cache[key] = pm
        return self._pixmap_cache.get(key)

    def update_state(self, state: dict) -> None:
        self.blink_left = bool(state["bl"])
        self.blink_right = bool(state["br"])
        self.wiper_mode = int(state["wip"])
        self.light_mode = int(state["lgt"])
        self.clutch_pct = max(0, min(100, int(state["clu"])))
        self.brake_on = bool(state["brk"])
        self.brake_rel = max(0, int(state["brkp"]) - 101)
        self.epb_on = bool(state["epb"])
        self.epb_state = int(state["epbs"])
        self.reverse_on = bool(state["rev"])

        self.door_fl = bool(state["fl"])
        self.door_fr = bool(state["fr"])
        self.door_rl = bool(state["rl"])
        self.door_rr = bool(state["rr"])
        self.trunk_open = bool(state["tr"])
        self.hood_open = bool(state["hd"])

        self.fog_front = bool(state["ffog"])
        self.fog_rear = bool(state["rfog"])
        self.seat_heat_l = int(state["shl"])
        self.seat_heat_r = int(state["shr"])
        self.odo_km = int(state["odo"])
        self.trip_a10 = int(state["trpa"])

        self.has_climate = bool(state["has_clim"])
        self.clim_fan = int(state["cfan"])
        self.clim_temp_l10 = int(state["ctl"])
        self.clim_temp_r10 = int(state["ctr"])
        self.clim_mode = int(state["cmod"])
        self.clim_ac = int(state["cac"])
        self.clim_recirc = bool(state["crec"])
        self.clim_rear_def = bool(state["cdef"])
        self.clim_sync = bool(state["csyn"])

        mask = (
            (1 if self.door_fl else 0)
            | (2 if self.door_fr else 0)
            | (4 if self.door_rl else 0)
            | (8 if self.door_rr else 0)
            | (16 if self.trunk_open else 0)
            | (32 if self.hood_open else 0)
        )
        self._load_door_pixmap(mask)
        if self._first_state:
            self._first_state = False
            self.pos_alpha = 1.0 if self.light_mode >= 1 else 0.0
            self.low_alpha = 1.0 if self.light_mode == 2 else 0.0
            self.high_alpha = 1.0 if self.light_mode == 3 else 0.0
            self.ffog_alpha = 1.0 if self.fog_front else 0.0
            self.rfog_alpha = 1.0 if self.fog_rear else 0.0
            self.brake_alpha = 1.0 if self.brake_on else 0.0
            any_open = any([self.door_fl, self.door_fr, self.door_rl, self.door_rr, self.trunk_open, self.hood_open])
            self.warn_ambient_alpha = 1.0 if (any_open or self.live_high_temp) else 0.0
        self._update_anim_timer()
        self.update()

    def update_telemetry(
        self,
        inst_kml: str,
        avg_kml: str,
        trip_km: float,
        rpm_str: str,
        speed_str: str,
        temp_str: str,
        high_temp: bool = False,
        rpm_val: float = 0.0,
        inst_val: float = 0.0,
    ) -> None:
        self.live_inst_kml = inst_kml
        self.live_avg_kml = avg_kml
        try:
            self.live_avg_val = float(avg_kml)
        except (ValueError, TypeError):
            self.live_avg_val = 0.0
        self.live_trip_km = trip_km
        self.live_rpm_str = rpm_str
        self.live_speed_str = speed_str
        self.live_temp_str = temp_str
        self.live_high_temp = high_temp
        self.live_rpm_val = rpm_val
        self.live_inst_val = inst_val
        self._update_anim_timer()
        self.update()

    def update_lcars_extras(self, batt_str: str, speed_val: float, bcan_active: bool) -> None:
        self.live_batt_str = batt_str or "---"
        self.live_speed_val = float(speed_val)
        self.live_bcan_active = bool(bcan_active)
        if self._is_lcars():
            self.update()

    def update_bcan_fuel(self, range_km: int, avg_str: str) -> None:
        self.bcan_range_km = int(range_km)
        if avg_str:
            self.live_avg_kml = avg_str
            try:
                self.live_avg_val = float(avg_str)
            except (ValueError, TypeError):
                pass
        self.update()

    def _disp_speed_str(self) -> str:
        if self.live_speed_str == "---":
            return "---"
        try:
            kmh = float(self.live_speed_str)
            return f"{AppLocale.convert_speed(kmh):.0f}"
        except (ValueError, TypeError):
            return self.live_speed_str

    def _disp_inst_str(self) -> str:
        if self.live_inst_kml == "---":
            return "---"
        if self.live_inst_val <= 0.05:
            return "0.0"
        return AppLocale.format_fuel_from_kml(self.live_inst_val, True)

    def _disp_avg_str(self) -> str:
        return AppLocale.format_fuel_from_kml(self.live_avg_val, self.live_avg_kml != "---" and self.live_avg_val > 0.05)

    def _disp_trip_str(self) -> str:
        km = (self.trip_a10 / 10.0) if self.trip_a10 > 0 else self.live_trip_km
        return f"{AppLocale.convert_dist(km):.1f}" if km > 0.0 else "0.0"

    def _disp_odo_str(self) -> str:
        return format_km_with_dots(AppLocale.convert_dist_int(self.odo_km)) if self.odo_km > 0 else "---"

    def _disp_range_str(self) -> str:
        return str(AppLocale.convert_dist_int(self.bcan_range_km)) if self.bcan_range_km >= 0 else "---"

    def _any_door_open(self) -> bool:
        return any([self.door_fl, self.door_fr, self.door_rl, self.door_rr, self.trunk_open, self.hood_open])

    def _has_pending_fades(self) -> bool:
        targets = (
            (self.pos_alpha, 1.0 if self.light_mode >= 1 else 0.0),
            (self.low_alpha, 1.0 if self.light_mode == 2 else 0.0),
            (self.high_alpha, 1.0 if self.light_mode == 3 else 0.0),
            (self.ffog_alpha, 1.0 if self.fog_front else 0.0),
            (self.rfog_alpha, 1.0 if self.fog_rear else 0.0),
            (self.brake_alpha, 1.0 if self.brake_on else 0.0),
            (self.warn_ambient_alpha, 1.0 if (self._any_door_open() or self.live_high_temp) else 0.0),
        )
        if any(abs(cur - tgt) > 0.015 for cur, tgt in targets):
            return True
        if (not self.blink_left and self.blink_l_alpha > 0.015) or (not self.blink_right and self.blink_r_alpha > 0.015):
            return True
        return False

    def _needs_anim(self) -> bool:
        return (
            self.blink_left
            or self.blink_right
            or self.wiper_mode > 0
            or self.wiper_phase > 0.05
            or self.epb_state in (1, 2)
            or self._has_pending_fades()
            or self._is_xmas()
        )

    def _update_anim_timer(self) -> None:
        if self._needs_anim():
            fast = (
                self.wiper_mode > 0
                or self.wiper_phase > 0.05
                or self.blink_left
                or self.blink_right
                or self._has_pending_fades()
            )
            interval = 40 if fast else (110 if self._is_xmas() else 150)
            if not self._anim_timer.isActive() or self._anim_timer.interval() != interval:
                self.last_tick = time.monotonic()
                self._anim_timer.start(interval)
        else:
            self._anim_timer.stop()

    @staticmethod
    def _approach(cur: float, tgt: float, rate: float, dt: float) -> float:
        diff = tgt - cur
        if abs(diff) <= 0.012:
            return tgt
        return cur + diff * min(1.0, dt * rate)

    def _on_anim_tick(self) -> None:
        now = time.monotonic()
        dt = min(0.1, now - self.last_tick)
        self.last_tick = now

        # Blød LED fade (~180 ms) på lygter og ambient-glød
        fade_rate = 11.0
        self.pos_alpha = self._approach(self.pos_alpha, 1.0 if self.light_mode >= 1 else 0.0, fade_rate, dt)
        self.low_alpha = self._approach(self.low_alpha, 1.0 if self.light_mode == 2 else 0.0, fade_rate, dt)
        self.high_alpha = self._approach(self.high_alpha, 1.0 if self.light_mode == 3 else 0.0, fade_rate, dt)
        self.ffog_alpha = self._approach(self.ffog_alpha, 1.0 if self.fog_front else 0.0, fade_rate, dt)
        self.rfog_alpha = self._approach(self.rfog_alpha, 1.0 if self.fog_rear else 0.0, fade_rate, dt)
        self.brake_alpha = self._approach(self.brake_alpha, 1.0 if self.brake_on else 0.0, 15.0, dt)
        self.warn_ambient_alpha = self._approach(
            self.warn_ambient_alpha, 1.0 if (self._any_door_open() or self.live_high_temp) else 0.0, 6.5, dt
        )

        # Blinklys: hurtig LED-tænding + blød efterglød
        flash_on = (int(now * 1000) // 380) % 2 == 0
        bl_tgt = 1.0 if (self.blink_left and flash_on) else 0.0
        br_tgt = 1.0 if (self.blink_right and flash_on) else 0.0
        self.blink_l_alpha = self._approach(self.blink_l_alpha, bl_tgt, 24.0 if bl_tgt > 0.5 else 9.0, dt)
        self.blink_r_alpha = self._approach(self.blink_r_alpha, br_tgt, 24.0 if br_tgt > 0.5 else 9.0, dt)

        if self.wiper_mode > 0:
            # 1=Auto (fejer + kort pause i bunden), 2=Lav (jævn), 3=Høj (hurtig)
            if self.wiper_mode == 1 and self.wiper_pause_left > 0.0:
                self.wiper_pause_left = max(0.0, self.wiper_pause_left - dt)
            else:
                speed = 5.5 if self.wiper_mode == 3 else (3.4 if self.wiper_mode == 2 else 3.0)
                self.wiper_phase += dt * speed
                if self.wiper_phase >= math.pi * 2.0:
                    self.wiper_phase -= math.pi * 2.0
                    if self.wiper_mode == 1:
                        self.wiper_phase = 0.0
                        self.wiper_pause_left = 1.3
        elif self.wiper_phase > 0.05:
            self.wiper_pause_left = 0.0
            self.wiper_phase *= 0.82
            if self.wiper_phase < 0.05:
                self.wiper_phase = 0.0

        self._update_anim_timer()
        self.update()

    def _ix(self, u: float) -> float:
        return self.img_rect.left() + u * self.img_rect.width()

    def _iy(self, v: float) -> float:
        return self.img_rect.top() + v * self.img_rect.height()

    def _draw_radial_glow(self, p: QPainter, cx: float, cy: float, radius: float, center_col: QColor) -> None:
        grad = QRadialGradient(QPointF(cx, cy), radius)
        grad.setColorAt(0.0, center_col)
        grad.setColorAt(1.0, QColor(center_col.red(), center_col.green(), center_col.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

    def paintEvent(self, event):
        w = float(self.width())
        h = float(self.height())
        if w <= 0 or h <= 0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        flash_on = (int(time.monotonic() * 1000) // 380) % 2 == 0

        # 1. Sort baggrund + dynamisk MBUX Active Ambient Lighting langs top & bund
        p.fillRect(0, 0, int(w), int(h), self.COL_BG)

        # 2. Tegn aktuelt hrv_doors_XX.jpg / hrv_solid_XX.jpg
        pm = self._load_door_pixmap(self.current_mask)
        if pm is not None and not pm.isNull():
            bw = float(pm.width())
            bh = float(pm.height())
            if self._is_lcars():
                scale = min(w / bw, h / bh) * 0.88
                dw = bw * scale
                dh = bh * scale
                left = (w - dw) * 0.5
                top = (h - dh) * 0.5 + 4.0
                self.img_rect = QRectF(left, top, dw, dh)
            else:
                scale = max(w / bw, h / bh)
                dw = bw * scale
                dh = bh * scale
                left = (w - dw) * 0.5
                top = (h - dh) * (0.14 if (self._is_hypercar() or self._is_xmas()) else 0.38)
                if self._is_hypercar():
                    top -= 32.0 * scale
                elif self._is_xmas():
                    top -= 18.0 * scale
                self.img_rect = QRectF(left, top, dw, dh)
            p.drawPixmap(self.img_rect.toRect(), pm)
        else:
            self.img_rect = QRectF(0.0, 0.0, w, h)
            p.setPen(QColor("#5577AA"))
            p.drawText(self.img_rect, Qt.AlignmentFlag.AlignCenter,
                       f"Mangler hrv_doors_{self.current_mask:02d}.jpg")

        if self._is_lcars():
            self._draw_lcars_radar_base(p)
        elif self._is_xmas():
            draw_xmas_snowfall(p, w, h, 26)
            draw_xmas_garland(p, w, 2.0, 20)
        else:
            # 2b. S-Class Active Ambient Lighting
            self._draw_ambient_lighting(p, w, h)

        # 3. Live-effekter ovenpå bilen (med blød S-Class LED fade-in/fade-out)
        if self.pos_alpha > 0.01:
            p.save()
            p.setOpacity(self.pos_alpha)
            self._draw_position_lights(p)
            p.restore()
        if self.low_alpha > 0.01:
            p.save()
            p.setOpacity(self.low_alpha)
            self._draw_headlights_and_beams(p, mode_override=2)
            p.restore()
        if self.high_alpha > 0.01:
            p.save()
            p.setOpacity(self.high_alpha)
            self._draw_headlights_and_beams(p, mode_override=3)
            p.restore()
        if self.ffog_alpha > 0.01:
            p.save()
            p.setOpacity(self.ffog_alpha)
            self._draw_front_fog_glow(p)
            p.restore()
        if self.pos_alpha > 0.01 or self.brake_alpha > 0.01 or self.rfog_alpha > 0.01:
            self._draw_rear_taillight(p)
        if self.blink_l_alpha > 0.01:
            p.save()
            p.setOpacity(self.blink_l_alpha)
            self._draw_left_blinker(p)
            p.restore()
        if self.blink_r_alpha > 0.01:
            p.save()
            p.setOpacity(self.blink_r_alpha)
            self._draw_right_blinker(p)
            p.restore()
        if self.wiper_mode > 0 or self.wiper_phase > 0.05:
            self._draw_wipers(p)
        if self.brake_alpha > 0.01 or self.epb_on or self.epb_state == 3:
            self._draw_brake_and_epb_glow(p)
        if self._is_xmas():
            self._draw_xmas_car_decorations(p)

        # 4. Tema-specifik HUD
        if self._is_lcars():
            self._draw_lcars_callouts(p, w, h)
            self._draw_lcars_hud(p, w, h, flash_on)
        elif self._is_xmas():
            self._draw_xmas_hud(p, w, h, flash_on)
            self._draw_right_status_icons(p, w, h, flash_on)
        else:
            self._draw_left_telemetry(p, w, h)
            self._draw_right_status_icons(p, w, h, flash_on)

    def _draw_xmas_car_decorations(self, p: QPainter) -> None:
        iw, ih = self.img_rect.width(), self.img_rect.height()
        now_s = time.monotonic()

        # 1) Lysende rød Rudolf-tud på Honda-emblemet foran
        if not self.hood_open:
            nx, ny = self._ix(0.268), self._iy(0.548)
            pulse = 0.78 + 0.22 * math.sin((now_s % 1.8) / 1.8 * math.pi * 2.0)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 36, 52, int(55 * pulse)))
            p.drawEllipse(QPointF(nx, ny), iw * 0.032, iw * 0.032)
            p.setBrush(QColor(255, 42, 60, int(115 * pulse)))
            p.drawEllipse(QPointF(nx, ny), iw * 0.019, iw * 0.019)
            r0 = max(6.5, iw * 0.0115)
            p.setBrush(QColor("#E5192B"))
            p.drawEllipse(QPointF(nx, ny), r0, r0)
            r1 = max(3.0, iw * 0.0055)
            p.setBrush(QColor("#FF5E6C"))
            p.drawEllipse(QPointF(nx - 2.0, ny - 2.0), r1, r1)
            r2 = max(1.5, iw * 0.0024)
            p.setBrush(QColor(255, 255, 255, 232))
            p.drawEllipse(QPointF(nx - 2.6, ny - 2.8), r2, r2)

        # 2) Nissehue på bilens tag
        brim_l, brim_r, brim_y = self._ix(0.505), self._ix(0.625), self._iy(0.202)
        hat_w, hat_h = brim_r - brim_l, ih * 0.135
        tip_x = brim_r + hat_w * 0.34
        tip_y = brim_y - hat_h * 0.38 + math.sin((now_s % 2.2) / 2.2 * math.pi * 2.0) * 2.2

        hp = QPainterPath()
        hp.moveTo(brim_l + hat_w * 0.06, brim_y)
        hp.cubicTo(brim_l + hat_w * 0.20, brim_y - hat_h * 1.15, brim_r + hat_w * 0.05, brim_y - hat_h * 1.05, tip_x, tip_y)
        hp.cubicTo(brim_r + hat_w * 0.02, brim_y - hat_h * 0.30, brim_r - hat_w * 0.04, brim_y - hat_h * 0.12, brim_r - hat_w * 0.04, brim_y + 3.0)
        hp.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#D61E2F"))
        p.drawPath(hp)

        hl = QPainterPath()
        hl.moveTo(brim_l + hat_w * 0.18, brim_y - 5.0)
        hl.quadTo(brim_l + hat_w * 0.56, brim_y - hat_h * 0.88, tip_x - 5.0, tip_y + 2.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 107, 120, 170), 2.2))
        p.drawPath(hl)

        p.setPen(Qt.PenStyle.NoPen)
        puffs = 7
        for i in range(puffs):
            t = i / float(puffs - 1)
            px = brim_l + t * hat_w
            py = brim_y + math.sin(t * math.pi) * -2.0 + t * 3.0
            pr = 6.2 + (1.4 if i % 2 == 0 else 0.0)
            p.setBrush(QColor("#DCE8F5"))
            p.drawEllipse(QPointF(px, py + 1.5), pr, pr)
            p.setBrush(QColor("#F9FCFF"))
            p.drawEllipse(QPointF(px, py), pr - 0.5, pr - 0.5)

        p.setBrush(QColor("#D6E4F2"))
        p.drawEllipse(QPointF(tip_x + 1.0, tip_y + 2.0), 8.2, 8.2)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(tip_x, tip_y), 7.6, 7.6)

    def _draw_xmas_hud(self, p: QPainter, w: float, h: float, flash_on: bool) -> None:
        trip_str = self._disp_trip_str()
        odo_str = self._disp_odo_str()
        eco_frac = AppLocale.fuel_bar_fraction(self.live_inst_val) if self.live_inst_val > 0 else 0.0
        rpm_frac = max(0.0, min(1.0, self.live_rpm_val / 6800.0)) if self.live_rpm_val > 0 else 0.0

        # 1) Øverst til venstre: FART + RPM
        pod_r = QRectF(14.0, 22.0, 218.0, 74.0)
        draw_xmas_card(p, pod_r, XMAS_RED, False, XMAS_RED_BRIGHT if self.live_high_temp else None)

        f = QFont("DejaVu Sans"); f.setBold(True); f.setPixelSize(9); p.setFont(f); p.setPen(XMAS_GOLD)
        p.drawText(QRectF(pod_r.left() + 12.0, pod_r.top() + 5.0, 86.0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "★ " + AppLocale.s(AppLocale.K_SPEED))
        f.setPixelSize(29); p.setFont(f); p.setPen(XMAS_SNOW)
        p.drawText(QRectF(pod_r.left() + 12.0, pod_r.top() + 20.0, 82.0, 34.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._disp_speed_str())
        f.setPixelSize(9); p.setFont(f); p.setPen(XMAS_ICE)
        p.drawText(QRectF(pod_r.left() + 13.0, pod_r.bottom() - 18.0, 60.0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.speed_unit_upper())

        div_x = pod_r.left() + 94.0
        p.setPen(QPen(QColor(255, 209, 102, 85), 1.0))
        p.drawLine(QPointF(div_x, pod_r.top() + 11.0), QPointF(div_x, pod_r.bottom() - 11.0))

        rx, rw = div_x + 11.0, pod_r.right() - (div_x + 22.0)
        f.setPixelSize(9); p.setFont(f); p.setPen(XMAS_GOLD)
        p.drawText(QRectF(rx, pod_r.top() + 5.0, rw, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.s(AppLocale.K_RPM))
        f.setPixelSize(21); p.setFont(f); p.setPen(XMAS_RED_BRIGHT if self.live_rpm_val >= 5800.0 else XMAS_SNOW)
        p.drawText(QRectF(rx, pod_r.top() + 20.0, rw, 26.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.live_rpm_str)
        draw_xmas_bar(p, rx, pod_r.bottom() - 17.0, rw, 7.5, rpm_frac, 14, True)

        if self._any_door_open():
            wr = QRectF(w * 0.5 - 108.0, 22.0, 216.0, 24.0)
            p.setBrush(XMAS_RED if flash_on else QColor("#7A121D"))
            p.setPen(QPen(XMAS_GOLD, 1.5))
            p.drawRoundedRect(wr, 12.0, 12.0)
            f.setPixelSize(10); p.setFont(f); p.setPen(XMAS_SNOW)
            p.drawText(wr, Qt.AlignmentFlag.AlignCenter, "HO HO HO · " + AppLocale.s(AppLocale.K_DOOR_OPEN))
        else:
            f.setPixelSize(9); p.setFont(f); p.setPen(QColor(255, 209, 102, 190))
            p.drawText(QRectF(w * 0.5 - 160.0, h - 84.0, 320.0, 16.0), Qt.AlignmentFlag.AlignCenter, "★ RUDOLF HR-V 1.5L i-VTEC ★")

        # 2) Bund jule-dock (6 celler ved ESP32, 5 uden TOTAL KM ved Intern CAN)
        dock_h = 56.0
        dock_r = QRectF(14.0, h - dock_h - 10.0, w - 28.0, dock_h)
        draw_xmas_card(p, dock_r, XMAS_PINE, False, XMAS_RED_BRIGHT if self.live_high_temp else None)

        rng_str = self._disp_range_str()
        low_rng = (0 <= self.bcan_range_km < 100)
        fu = AppLocale.fuel_unit()
        du = AppLocale.dist_unit()
        if self.internal_can_mode:
            cells = [
                (AppLocale.s(AppLocale.K_INSTANT), self._disp_inst_str(), fu, eco_frac, False),
                (AppLocale.s(AppLocale.K_AVG), self._disp_avg_str(), fu, -1.0, False),
                (AppLocale.s(AppLocale.K_RANGE_SHORT), rng_str, du, -1.0, low_rng),
                (AppLocale.s(AppLocale.K_TRIP_A), trip_str, du, -1.0, False),
                (AppLocale.s(AppLocale.K_COOLANT), self.live_temp_str, "°C", -1.0, self.live_high_temp),
            ]
        else:
            cells = [
                (AppLocale.s(AppLocale.K_INSTANT), self._disp_inst_str(), fu, eco_frac, False),
                (AppLocale.s(AppLocale.K_AVG), self._disp_avg_str(), fu, -1.0, False),
                (AppLocale.s(AppLocale.K_RANGE_SHORT), rng_str, du, -1.0, low_rng),
                (AppLocale.s(AppLocale.K_TRIP_A), trip_str, du, -1.0, False),
                (AppLocale.s(AppLocale.K_TOTAL_KM), odo_str, du, -1.0, False),
                (AppLocale.s(AppLocale.K_COOLANT), self.live_temp_str, "°C", -1.0, self.live_high_temp),
            ]
        cw = dock_r.width() / float(len(cells))
        pad = 10.0
        for ci, (lbl, val, unit, bar, wrn) in enumerate(cells):
            cx0 = dock_r.left() + ci * cw
            if ci > 0:
                p.setPen(QPen(QColor(255, 209, 102, 65), 1.0))
                p.drawLine(QPointF(cx0, dock_r.top() + 10.0), QPointF(cx0, dock_r.bottom() - 10.0))
            f.setPixelSize(9); p.setFont(f); p.setPen(XMAS_RED_BRIGHT if wrn else XMAS_GOLD)
            p.drawText(QRectF(cx0 + pad, dock_r.top() + 5.0, cw - pad * 2.0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, lbl)
            f.setPixelSize(16 if len(val) >= 7 else 18); p.setFont(f); p.setPen(XMAS_RED_BRIGHT if wrn else XMAS_SNOW)
            p.drawText(QRectF(cx0 + pad, dock_r.top() + 19.0, cw - pad * 2.0, 24.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{val} {unit}")
            if bar >= 0.0:
                draw_xmas_bar(p, cx0 + pad, dock_r.bottom() - 9.0, cw - pad * 2.0, 3.8, bar, 12, False, XMAS_GREEN if self.live_inst_val >= 18.0 else XMAS_GOLD)

    def _draw_lcars_radar_base(self, p: QPainter) -> None:
        cx = self._ix(0.50)
        cy = self._iy(0.755)
        rx_o = self.img_rect.width() * 0.355
        ry_o = self.img_rect.height() * 0.175

        p.setBrush(Qt.BrushStyle.NoBrush)
        for idx, (sc, al) in enumerate(((1.0, 62), (0.80, 42), (0.58, 28))):
            rx, ry = rx_o * sc, ry_o * sc
            p.setPen(QPen(QColor(102, 204, 255, al), 1.4 if idx == 0 else 1.0))
            # Nedre 210° bue (Qt: 0°=højre, negativt sweep går med uret/nedad: fra +15° med -210°)
            p.drawArc(QRectF(cx - rx, cy - ry, rx * 2.0, ry * 2.0), int(15 * 16), int(-210 * 16))

        p.setPen(QPen(QColor(102, 204, 255, 72), 1.0))
        for deg in range(-10, 191, 10):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            r_in = 0.89 if (deg % 30 == 0) else 0.94
            p.drawLine(QPointF(cx + ca * rx_o * r_in, cy + sa * ry_o * r_in),
                       QPointF(cx + ca * rx_o, cy + sa * ry_o))

        p.setPen(QPen(QColor(102, 204, 255, 38), 1.0))
        for deg in (12, 55, 125, 168):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            p.drawLine(QPointF(cx + ca * rx_o * 0.58, cy + sa * ry_o * 0.58),
                       QPointF(cx + ca * rx_o * 1.08, cy + sa * ry_o * 1.08))

    def _draw_lcars_reticle_callout(
        self, p: QPainter, tx: float, ty: float, kx: float, ky: float, lx: float, ly: float,
        title: str, is_open: bool, label_right: bool
    ) -> None:
        col = LCARS_RED if is_open else LCARS_CYAN
        txt_col = LCARS_RED if is_open else LCARS_GOLD
        bs, cr = 6.5, 3.0

        p.setPen(QPen(LCARS_RED if is_open else LCARS_AMBER, 1.2))
        p.drawLine(QPointF(tx - bs, ty - bs), QPointF(tx - bs + cr, ty - bs))
        p.drawLine(QPointF(tx - bs, ty - bs), QPointF(tx - bs, ty - bs + cr))
        p.drawLine(QPointF(tx + bs, ty - bs), QPointF(tx + bs - cr, ty - bs))
        p.drawLine(QPointF(tx + bs, ty - bs), QPointF(tx + bs, ty - bs + cr))
        p.drawLine(QPointF(tx - bs, ty + bs), QPointF(tx - bs + cr, ty + bs))
        p.drawLine(QPointF(tx - bs, ty + bs), QPointF(tx - bs, ty + bs - cr))
        p.drawLine(QPointF(tx + bs, ty + bs), QPointF(tx + bs - cr, ty + bs))
        p.drawLine(QPointF(tx + bs, ty + bs), QPointF(tx + bs, ty + bs - cr))

        p.setPen(QPen(col, 1.0))
        p.drawLine(QPointF(tx - 2.6, ty), QPointF(tx + 2.6, ty))
        p.drawLine(QPointF(tx, ty - 2.6), QPointF(tx, ty + 2.6))

        p.setPen(QPen(col, 1.5 if is_open else 1.1))
        p.drawLine(QPointF(tx, ty), QPointF(kx, ky))
        p.drawLine(QPointF(kx, ky), QPointF(lx, ly))

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col)
        seg_x = (lx - 26.0) if label_right else lx
        p.drawRect(QRectF(seg_x, ly + 2.5, 12.0, 2.0))
        p.drawRect(QRectF(seg_x + 15.0, ly + 2.5, 11.0, 2.0))

        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(txt_col)
        lbl = f"{title} // {AppLocale.s(AppLocale.K_OPEN) if is_open else AppLocale.s(AppLocale.K_CLOSED)}"
        if label_right:
            p.drawText(QRectF(lx - 130.0, ly - 15.0, 130.0, 13.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom, lbl)
        else:
            p.drawText(QRectF(lx, ly - 15.0, 130.0, 13.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, lbl)

    def _draw_lcars_callouts(self, p: QPainter, w: float, h: float) -> None:
        da_like = AppLocale.get_resolved_language() in ("da", "nb")
        s_fl = "DØR VF" if da_like else "DOOR FL"
        s_fr = "DØR HF" if da_like else "DOOR FR"
        s_rl = "DØR VB" if da_like else "DOOR RL"
        s_rr = "DØR HB" if da_like else "DOOR RR"
        s_hd = "HJELM" if da_like else "HOOD"
        s_tr = "BAGKLAP" if da_like else "TRUNK"
        if self.internal_can_mode:
            self._draw_lcars_reticle_callout(p, self._ix(0.615), self._iy(0.515), self._ix(0.640), h - 42.0, 594.0, h - 42.0, s_fl, self.door_fl, True)
            return
        self._draw_lcars_reticle_callout(p, self._ix(0.355), self._iy(0.445), self._ix(0.285), self._iy(0.340), 160.0, self._iy(0.340), s_hd, self.hood_open, False)
        self._draw_lcars_reticle_callout(p, self._ix(0.455), self._iy(0.335), self._ix(0.395), self._iy(0.195), 208.0, self._iy(0.195), s_fr, self.door_fr, False)
        self._draw_lcars_reticle_callout(p, self._ix(0.745), self._iy(0.280), self._ix(0.785), self._iy(0.185), w - 160.0, self._iy(0.185), s_tr, self.trunk_open, True)
        self._draw_lcars_reticle_callout(p, self._ix(0.615), self._iy(0.515), self._ix(0.640), h - 42.0, 594.0, h - 42.0, s_fl, self.door_fl, True)
        self._draw_lcars_reticle_callout(p, self._ix(0.700), self._iy(0.415), self._ix(0.735), h - 68.0, w - 158.0, h - 68.0, s_rl, self.door_rl, True)
        if self.door_rr:
            self._draw_lcars_reticle_callout(p, self._ix(0.555), self._iy(0.255), self._ix(0.590), self._iy(0.130), w - 160.0, self._iy(0.130), s_rr, True, True)

    def _draw_lcars_status_strip(self, p: QPainter, l: float, t: float, r: float, b: float, strip_col: QColor, text: str, alert: bool) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(strip_col)
        p.drawRect(QRectF(l, t, 10.0, b - t))
        p.setBrush(QColor("#2C0D12") if alert else QColor("#151920"))
        p.drawRect(QRectF(l + 12.0, t, r - (l + 12.0), b - t))
        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(8)
        p.setFont(f)
        p.setPen(LCARS_WHITE if alert else LCARS_TEXT)
        p.drawText(QRectF(l + 16.0, t, r - (l + 18.0), b - t), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)

    def _draw_lcars_hud(self, p: QPainter, w: float, h: float, flash_on: bool) -> None:
        any_open = self._any_door_open()
        warn = any_open or self.live_high_temp
        main_col = LCARS_RED if warn else LCARS_ORANGE

        # 1. TOP HEADER BAR
        draw_lcars_pill(p, 6.0, 4.0, 24.0, 20.0, LCARS_AMBER, "", LCARS_BG, 9, False, True, False)

        f = QFont("DejaVu Sans")
        f.setBold(True)
        f.setPixelSize(13)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(30.0, 3.0, 240.0, 18.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "HR-V STATUS // SYS-MON 402-16")

        mid_l, mid_r = 284.0, w - 246.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(main_col)
        p.drawRect(QRectF(mid_l, 4.0, mid_r - mid_l, 16.0))
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_BG)
        p.drawText(QRectF(mid_l, 4.0, mid_r - mid_l - 6.0, 16.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "HRV_DASH")

        bcan_l, bcan_r = mid_r + 5.0, w - 108.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(LCARS_GOLD if self.live_bcan_active else LCARS_RUST)
        p.drawRect(QRectF(bcan_l, 4.0, bcan_r - bcan_l, 16.0))
        p.setPen(LCARS_BG if self.live_bcan_active else LCARS_WHITE)
        p.drawText(QRectF(bcan_l, 4.0, bcan_r - bcan_l, 16.0), Qt.AlignmentFlag.AlignCenter,
                   ("INT CAN: ACTIVE" if self.live_bcan_active else "INT CAN: STANDBY")
                   if self.internal_can_mode else
                   ("B-CAN LINK: ACTIVE" if self.live_bcan_active else "B-CAN LINK: STANDBY"))

        f.setPixelSize(8)
        p.setFont(f)
        p.setPen(LCARS_AMBER)
        p.drawText(QRectF(w - 102.0, 3.0, 68.0, 9.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "04-1296")
        p.drawText(QRectF(w - 102.0, 12.0, 68.0, 9.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "08-7712")
        draw_lcars_pill(p, w - 28.0, 4.0, w - 6.0, 20.0, LCARS_ORANGE, "", LCARS_BG, 9, False, False, True)

        # 2. INDRE TOP-ALBUER
        draw_lcars_elbow(p, 6.0, 25.0, 74.0, 44.0, 68.0, 14.0, 16.0, 8.0, 2, LCARS_ORANGE)
        f.setPixelSize(8)
        p.setFont(f)
        p.setPen(LCARS_BG)
        p.drawText(QRectF(8.0, 54.0, 62.0, 14.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "HR-V STATUS")

        draw_lcars_elbow(p, 80.0, 25.0, 110.0, 44.0, 18.0, 10.0, 14.0, 8.0, 0, LCARS_AMBER)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(LCARS_LAVENDER)
        p.drawRect(QRectF(194.0, 25.0, 54.0, 10.0))
        p.setBrush(LCARS_RUST)
        p.drawRect(QRectF(252.0, 25.0, 8.0, 10.0))

        p.setBrush(LCARS_RUST)
        p.drawRect(QRectF(w - 260.0, 25.0, 8.0, 10.0))
        p.setBrush(LCARS_LAVENDER)
        p.drawRect(QRectF(w - 248.0, 25.0, 54.0, 10.0))
        draw_lcars_elbow(p, w - 190.0, 25.0, 184.0, 44.0, 86.0, 10.0, 18.0, 10.0, 1, LCARS_ORANGE)

        # 3. VENSTRE TELEMETRI-KOLONNE
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(LCARS_GOLD)
        p.drawRect(QRectF(80.0, 73.0, 16.0, 75.0))
        p.setBrush(LCARS_RUST)
        p.drawRect(QRectF(80.0, 152.0, 16.0, 60.0))
        p.setBrush(LCARS_AMBER)
        p.drawRect(QRectF(80.0, 216.0, 16.0, 38.0))

        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(8.0, 75.0, 68.0, 13.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.s(AppLocale.K_SPEED))

        f.setPixelSize(22)
        p.setFont(f)
        p.setPen(LCARS_WHITE)
        p.drawText(QRectF(8.0, 87.0, 50.0, 24.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._disp_speed_str())
        f.setPixelSize(8)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(42.0, 91.0, 34.0, 14.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, AppLocale.speed_unit_upper())

        # Buet 10-segments hastighedsmåler
        spd_frac = max(0.0, min(1.0, self.live_speed_val / 200.0))
        spd_lit = int(round(spd_frac * 10.0))
        arc_r = QRectF(16.0, 114.0, 98.0, 84.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in range(10):
            # Android 192°..270° (nedre-venstre -> top) svarer til Qt 168°..90°
            a0 = 168.0 - i * 7.8
            seg_c = (LCARS_RED if i >= 8 else (LCARS_ORANGE if i >= 5 else LCARS_GOLD)) if i < spd_lit else LCARS_DIM_SEG
            sp = QPen(seg_c, 7.5)
            sp.setCapStyle(Qt.PenCapStyle.FlatCap)
            p.setPen(sp)
            p.drawArc(arc_r, int(a0 * 16), int(-5.6 * 16))

        # RPM + vertikal søjle
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(8.0, 154.0, 48.0, 13.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "RPM")
        f.setPixelSize(17)
        p.setFont(f)
        p.setPen(LCARS_RED if self.live_rpm_val >= 5800.0 else LCARS_WHITE)
        p.drawText(QRectF(8.0, 168.0, 50.0, 22.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.live_rpm_str)

        rpm_frac = max(0.0, min(1.0, self.live_rpm_val / 6800.0))
        draw_lcars_vertical_bar(p, 58.0, 154.0, 16.0, 52.0, rpm_frac, 10, 0.82, LCARS_ORANGE)

        # BATT (ESP32) eller IAT (Intern CAN), TEMP, GNS
        f.setPixelSize(9)
        p.setFont(f)
        for row_y, lbl, val, col_v in (
            (212.0, "IAT" if self.internal_can_mode else "BATT", self.live_batt_str, LCARS_WHITE),
            (226.0, "TEMP", f"{self.live_temp_str}°C", LCARS_RED if self.live_high_temp else LCARS_WHITE),
            (240.0, AppLocale.s(AppLocale.K_AVG), self._disp_avg_str(), LCARS_GREEN),
        ):
            p.setPen(LCARS_RED if (lbl == "TEMP" and self.live_high_temp) else LCARS_GOLD)
            p.drawText(QRectF(8.0, row_y, 34.0, 13.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, lbl)
            p.setPen(col_v)
            p.drawText(QRectF(36.0, row_y, 38.0, 13.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, val)

        du_u = AppLocale.dist_unit_upper()
        trip_d = AppLocale.convert_dist((self.trip_a10 / 10.0) if self.trip_a10 > 0 else self.live_trip_km)
        trip_lbl = f"{trip_d:.0f} {du_u}"
        if self.internal_can_mode:
            odo_lbl = f"{self._disp_range_str()} {du_u}" if self.bcan_range_km >= 0 else AppLocale.s(AppLocale.K_RANGE_SHORT)
        else:
            odo_lbl = self._disp_odo_str()
        lgt_lbl = {3: "HIGH", 2: "LOW", 1: "POS"}.get(self.light_mode, "OFF")
        wip_lbl = {1: "AUTO", 2: "LO", 3: "HI"}.get(self.wiper_mode, "OFF")
        drv_lbl = "REV" if self.reverse_on else ("EPB" if (self.epb_on or self.epb_state == 3) else "DRIVE")

        left_items = [
            (f"01 {trip_lbl}", LCARS_LAVENDER, LCARS_LAVENDER),
            (f"02 {odo_lbl}", LCARS_GOLD, LCARS_RUST),
            (f"03 {lgt_lbl}", LCARS_CYAN if self.light_mode > 0 else LCARS_AMBER, LCARS_RUST),
            (f"04 {wip_lbl}", LCARS_CYAN if self.wiper_mode > 0 else LCARS_LAVENDER, LCARS_RUST),
            (f"05 {drv_lbl}", LCARS_RED if (self.reverse_on or self.epb_on or self.epb_state == 3) else LCARS_LAVENDER, LCARS_RUST),
        ]
        for i, (txt, col_p, col_cap) in enumerate(left_items):
            y0 = 264.0 + i * 27.0
            draw_lcars_pill(p, 6.0, y0, 76.0, y0 + 22.0, col_p, txt, LCARS_BG, 8, True, True, False)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col_cap)
            p.drawRect(QRectF(80.0, y0, 16.0, 22.0))

        # 4. HØJRE STATUS-KOLONNE
        r_l, r_r = w - 102.0, w - 6.0
        self._draw_lcars_status_strip(p, r_l, 74.0, r_r, 92.0,
                                      (LCARS_RED if flash_on else LCARS_ORANGE) if any_open else LCARS_CYAN,
                                      AppLocale.s(AppLocale.K_DOOR_OPEN) if any_open else AppLocale.s(AppLocale.K_DOORS_CLOSED), any_open)
        lgt_st = {
            3: AppLocale.s(AppLocale.K_LIGHTS_HIGH),
            2: AppLocale.s(AppLocale.K_LIGHTS_LOW),
            1: AppLocale.s(AppLocale.K_LIGHTS_POS),
        }.get(self.light_mode, AppLocale.s(AppLocale.K_LIGHTS_OFF))
        self._draw_lcars_status_strip(p, r_l, 96.0, r_r, 114.0,
                                      LCARS_CYAN if self.light_mode == 3 else (LCARS_ORANGE if self.light_mode > 0 else LCARS_DIM_SEG),
                                      lgt_st, False)
        drv_st = AppLocale.s(AppLocale.K_REVERSE) if self.reverse_on else (AppLocale.s(AppLocale.K_EPB) if (self.epb_on or self.epb_state == 3) else (AppLocale.s(AppLocale.K_BRAKE) if self.brake_on else "MICU // OK"))
        self._draw_lcars_status_strip(p, r_l, 118.0, r_r, 136.0,
                                      LCARS_RED if (self.reverse_on or self.epb_on or self.epb_state == 3 or self.brake_on) else LCARS_AMBER,
                                      drv_st, self.reverse_on)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(LCARS_RUST)
        p.drawRect(QRectF(r_l, 146.0, 10.0, 42.0))
        p.drawRect(QRectF(r_l, 192.0, 10.0, 20.0))

        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(r_l + 14.0, 145.0, r_r - r_l - 14.0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{AppLocale.s(AppLocale.K_INSTANT)} // {self._disp_inst_str()}")
        eco_frac = AppLocale.fuel_bar_fraction(self.live_inst_val) if self.live_inst_val > 0 else 0.0
        draw_lcars_segmented_bar(p, r_l + 14.0, 162.0, r_r - (r_l + 16.0), 11.0, eco_frac, 12, 1.1, LCARS_GREEN if self.live_inst_val >= 18.0 else LCARS_GOLD)
        f.setPixelSize(8)
        p.setFont(f)
        if self.bcan_range_km >= 0:
            p.setPen(LCARS_RED if self.bcan_range_km < 100 else LCARS_CYAN)
            p.drawText(QRectF(r_l + 14.0, 176.0, r_r - r_l - 14.0, 13.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{AppLocale.s(AppLocale.K_RANGE_SHORT)} // {self._disp_range_str()} {du_u}")
        else:
            p.setPen(LCARS_TEXT)
            p.drawText(QRectF(r_l + 14.0, 176.0, r_r - r_l - 14.0, 13.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.fuel_unit_upper())
        p.setPen(LCARS_AMBER)
        p.drawText(QRectF(r_l + 14.0, 196.0, r_r - r_l - 14.0, 13.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "B-CAN // 125K")

        shl_t = f"{AppLocale.s(AppLocale.K_SEAT_L)} · HI" if self.seat_heat_l == 2 else (f"{AppLocale.s(AppLocale.K_SEAT_L)} · LO" if self.seat_heat_l == 1 else AppLocale.s(AppLocale.K_SEAT_L))
        shr_t = f"{AppLocale.s(AppLocale.K_SEAT_R)} · HI" if self.seat_heat_r == 2 else (f"{AppLocale.s(AppLocale.K_SEAT_R)} · LO" if self.seat_heat_r == 1 else AppLocale.s(AppLocale.K_SEAT_R))
        clim_t = f"{AppLocale.s(AppLocale.K_CLIMATE)} {self.clim_temp_l10 / 10.0:.0f}°" if (self.has_climate and self.clim_fan > 0) else f"{AppLocale.s(AppLocale.K_CLIMATE)} {AppLocale.s(AppLocale.K_OFF)}"
        blk_t = ("HAZARD" if (self.blink_left and self.blink_right) else ("BLINK L" if self.blink_left else "BLINK R")) if (self.blink_left or self.blink_right) else "AUTO WIPER"

        if self.internal_can_mode:
            right_items = [
                (AppLocale.s(AppLocale.K_FOG_FRONT), self.fog_front, LCARS_ORANGE if self.fog_front else QColor("#3E2B14")),
                (AppLocale.s(AppLocale.K_FOG_REAR), self.fog_rear, LCARS_RED if self.fog_rear else QColor("#3E2D18")),
                (clim_t, self.has_climate and self.clim_fan > 0, LCARS_CYAN if (self.has_climate and self.clim_fan > 0) else QColor("#282842")),
                (AppLocale.s(AppLocale.K_BRAKE), self.brake_on, LCARS_RED if self.brake_on else QColor("#3E2914")),
                (AppLocale.s(AppLocale.K_REAR_DEF), self.clim_rear_def, LCARS_AMBER if self.clim_rear_def else QColor("#282842")),
                (blk_t, flash_on if (self.blink_left or self.blink_right) else (self.wiper_mode == 1),
                 LCARS_ORANGE if (self.blink_left or self.blink_right) else (LCARS_CYAN if self.wiper_mode == 1 else QColor("#282842"))),
            ]
        else:
            right_items = [
                (AppLocale.s(AppLocale.K_FOG_FRONT), self.fog_front, LCARS_ORANGE if self.fog_front else QColor("#3E2B14")),
                (AppLocale.s(AppLocale.K_FOG_REAR), self.fog_rear, LCARS_RED if self.fog_rear else QColor("#3E2D18")),
                (shl_t, self.seat_heat_l > 0, LCARS_RED if self.seat_heat_l == 2 else (LCARS_GOLD if self.seat_heat_l == 1 else QColor("#282842"))),
                (shr_t, self.seat_heat_r > 0, LCARS_RED if self.seat_heat_r == 2 else (LCARS_GOLD if self.seat_heat_r == 1 else QColor("#3E2914"))),
                (AppLocale.s(AppLocale.K_REAR_DEF), self.clim_rear_def, LCARS_AMBER if self.clim_rear_def else QColor("#282842")),
                (blk_t, flash_on if (self.blink_left or self.blink_right) else (self.wiper_mode == 1),
                 LCARS_ORANGE if (self.blink_left or self.blink_right) else (LCARS_CYAN if self.wiper_mode == 1 else QColor("#282842"))),
            ]
        for i, (txt, act, col_p) in enumerate(right_items):
            y0 = 222.0 + i * 29.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col_p if act else LCARS_AMBER)
            p.drawRect(QRectF(r_l, y0, 10.0, 24.0))
            draw_lcars_pill(p, r_l + 13.0, y0, r_r, y0 + 24.0, col_p, txt, LCARS_BG if act else LCARS_MUTED, 8, False, False, True)

        # 5. BUND FOOTER
        draw_lcars_elbow(p, 6.0, h - 34.0, 90.0, 30.0, 70.0, 12.0, 16.0, 8.0, 2, main_col)
        draw_lcars_elbow(p, w - 96.0, h - 34.0, 90.0, 30.0, 70.0, 12.0, 16.0, 8.0, 3, main_col)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(LCARS_GOLD)
        p.drawRect(QRectF(102.0, h - 16.0, 96.0, 12.0))
        p.drawRect(QRectF(w - 198.0, h - 16.0, 96.0, 12.0))
        f.setPixelSize(9)
        p.setFont(f)
        p.setPen(LCARS_GOLD)
        p.drawText(QRectF(200.0, h - 18.0, w - 400.0, 15.0), Qt.AlignmentFlag.AlignCenter,
                   "2016 HONDA HR-V // 1.5L i-VTEC // SYSTEM DIAGNOSTIC // SECTOR 04")

    def _draw_ambient_lighting(self, p: QPainter, w: float, h: float) -> None:
        """Dynamisk ambient-belysning: Koenigsegg/Pagani rå-titanium i black_solid, MBUX isblå i xray."""
        wa = self.warn_ambient_alpha
        if self._is_hypercar():
            # Neutral kølig titanium-sølv normalt -> Koenigsegg racing-rød ved åben dør/temp
            r = int(218 + (255 - 218) * wa)
            g = int(226 + (42 - 226) * wa)
            b = int(236 + (60 - 236) * wa)

            top_grad = QLinearGradient(0.0, 0.0, 0.0, 28.0)
            top_grad.setColorAt(0.0, QColor(r, g, b, int(22 + 34 * wa)))
            top_grad.setColorAt(0.45, QColor(r, g, b, int(7 + 12 * wa)))
            top_grad.setColorAt(1.0, QColor(r, g, b, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(top_grad))
            p.drawRect(QRectF(0.0, 0.0, w, 28.0))

            strip_grad = QLinearGradient(0.0, 0.0, w, 0.0)
            strip_grad.setColorAt(0.0, QColor(r, g, b, 0))
            strip_grad.setColorAt(0.20, QColor(r, g, b, int(68 + 85 * wa)))
            strip_grad.setColorAt(0.50, QColor(255, 255, 255, int(130 + 90 * wa)) if wa < 0.3 else QColor(r, g, b, 225))
            strip_grad.setColorAt(0.80, QColor(r, g, b, int(68 + 85 * wa)))
            strip_grad.setColorAt(1.0, QColor(r, g, b, 0))
            p.setBrush(QBrush(strip_grad))
            p.drawRect(QRectF(0.0, 0.0, w, 1.3))

            # Rød advarselsglød i bunden KUN ved åben dør/temp eller bremse
            if wa > 0.05 or self.brake_alpha > 0.1:
                bot_a = int(38 * wa + 18 * self.brake_alpha)
                bot_grad = QLinearGradient(0.0, h, 0.0, h - 34.0)
                bot_grad.setColorAt(0.0, QColor(255, 42, 60, bot_a))
                bot_grad.setColorAt(1.0, QColor(255, 42, 60, 0))
                p.setBrush(QBrush(bot_grad))
                p.drawRect(QRectF(0.0, h - 34.0, w, 34.0))
            return

        # Bland farven roligt mellem S-Class isblå/cyan og advarsels-koralrød
        r = int(42 + (235 - 42) * wa)
        g = int(185 + (52 - 185) * wa)
        b = int(255 + (68 - 255) * wa)

        # Blød top-horisont-glød lige under fanebjælken
        top_grad = QLinearGradient(0.0, 0.0, 0.0, 34.0)
        top_grad.setColorAt(0.0, QColor(r, g, b, int(34 + 30 * wa)))
        top_grad.setColorAt(0.45, QColor(r, g, b, int(12 + 12 * wa)))
        top_grad.setColorAt(1.0, QColor(r, g, b, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(top_grad))
        p.drawRect(QRectF(0.0, 0.0, w, 34.0))

        # Ultrafin lysende top-streg der toner ud mod kanterne
        strip_grad = QLinearGradient(0.0, 0.0, w, 0.0)
        strip_grad.setColorAt(0.0, QColor(r, g, b, 0))
        strip_grad.setColorAt(0.25, QColor(r, g, b, int(75 + 85 * wa)))
        strip_grad.setColorAt(0.50, QColor(r, g, b, int(115 + 100 * wa)))
        strip_grad.setColorAt(0.75, QColor(r, g, b, int(75 + 85 * wa)))
        strip_grad.setColorAt(1.0, QColor(r, g, b, 0))
        p.setBrush(QBrush(strip_grad))
        p.drawRect(QRectF(0.0, 0.0, w, 1.5))

        # Subtil bund-refleksionsglød (forstærkes let i rød ved åben dør/temp eller bremse)
        bot_a = int(18 + 38 * wa + 14 * self.brake_alpha)
        br_col = QColor(235, 52, 68, bot_a) if (wa > 0.25 or self.brake_alpha > 0.3) else QColor(36, 168, 240, bot_a)
        bot_grad = QLinearGradient(0.0, h, 0.0, h - 28.0)
        bot_grad.setColorAt(0.0, br_col)
        bot_grad.setColorAt(1.0, QColor(br_col.red(), br_col.green(), br_col.blue(), 0))
        p.setBrush(QBrush(bot_grad))
        p.drawRect(QRectF(0.0, h - 28.0, w, 28.0))

    def _draw_hypercar_hud(self, p: QPainter, w: float, h: float) -> None:
        """Koenigsegg Jesko / Autoskin SmartCenter layout:
        - Øverst til venstre: svævende SPEED + segmenteret RPM shift-bar (fri plads til lyskegler!)
        - Nederst: slank CNC-fræset titanium-kulfiber 5-celle telemetri-dock langs bunden.
        """
        trip_str = self._disp_trip_str()
        odo_str = self._disp_odo_str()
        eco_frac = AppLocale.fuel_bar_fraction(self.live_inst_val) if self.live_inst_val > 0.0 else 0.0
        rpm_frac = max(0.0, min(1.0, self.live_rpm_val / 6800.0)) if self.live_rpm_val > 0.0 else 0.0

        # --- 1) ØVERST TIL VENSTRE: KOENIGSEGG SMARTCLUSTER SPEED + RPM POD ---
        pod_r = QRectF(14.0, 14.0, 214.0, 74.0)
        draw_pagani_plate(p, pod_r, hovered=False, alert_col=None, with_rivets=False)

        # Stor skarp hastighed til venstre
        sf_lbl = QFont("DejaVu Sans")
        sf_lbl.setPixelSize(8)
        sf_lbl.setBold(True)
        sf_lbl.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)
        p.setFont(sf_lbl)
        p.setPen(QColor("#7D8794"))
        p.drawText(QRectF(pod_r.left() + 12.0, pod_r.top() + 7.0, 82.0, 12.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.s(AppLocale.K_SPEED))

        sf_val = QFont("DejaVu Sans")
        sf_val.setPixelSize(30)
        sf_val.setBold(True)
        p.setFont(sf_val)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(pod_r.left() + 11.0, pod_r.top() + 19.0, 76.0, 34.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._disp_speed_str())

        sf_u = QFont("DejaVu Sans")
        sf_u.setPixelSize(9)
        sf_u.setBold(True)
        p.setFont(sf_u)
        p.setPen(QColor("#8E9AA8"))
        p.drawText(QRectF(pod_r.left() + 12.0, pod_r.bottom() - 18.0, 68.0, 12.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.speed_unit_upper())

        # Vertikal CNC-aluminium adskillelse
        div_x = pod_r.left() + 92.0
        p.setPen(QPen(QColor(180, 194, 210, 52), 1.0))
        p.drawLine(QPointF(div_x, pod_r.top() + 11.0), QPointF(div_x, pod_r.bottom() - 11.0))

        # Højre halvdel af pod: RPM tal + 14-segment Koenigsegg shift-bar
        rx = div_x + 11.0
        rw = pod_r.right() - rx - 11.0
        p.setFont(sf_lbl)
        p.setPen(QColor("#7D8794"))
        p.drawText(QRectF(rx, pod_r.top() + 7.0, rw, 12.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, AppLocale.s(AppLocale.K_RPM))

        rf_val = QFont("DejaVu Sans")
        rf_val.setPixelSize(21)
        rf_val.setBold(True)
        p.setFont(rf_val)
        p.setPen(QColor("#FF2A3C") if self.live_rpm_val >= 5800 else QColor("#F4F8FC"))
        p.drawText(QRectF(rx, pod_r.top() + 21.0, rw, 26.0),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.live_rpm_str)

        draw_segmented_bar(
            p, rx, pod_r.bottom() - 17.0, rw, 7.0, rpm_frac,
            segments=14, red_from=0.80, active_col=QColor("#EEF3F8"),
        )

        # --- 2) NEDERSTE KOENIGSEGG SMARTCENTER TELEMETRI-DOCK ---
        dock_h = 56.0
        dock_r = QRectF(14.0, h - dock_h - 10.0, w - 28.0, dock_h)
        draw_pagani_plate(p, dock_r, hovered=False, alert_col=QColor("#FF2A3C") if self.live_high_temp else None, with_rivets=False)

        rng_str = self._disp_range_str()
        low_rng = (0 <= self.bcan_range_km < 100)
        fu = AppLocale.fuel_unit()
        du = AppLocale.dist_unit()
        if self.internal_can_mode:
            cells = [
                (AppLocale.s(AppLocale.K_INSTANT), self._disp_inst_str(), fu, eco_frac, False),
                (AppLocale.s(AppLocale.K_AVG), self._disp_avg_str(), fu, -1.0, False),
                (AppLocale.s(AppLocale.K_RANGE_SHORT), rng_str, du, -1.0, low_rng),
                (AppLocale.s(AppLocale.K_TRIP_A), trip_str, du, -1.0, False),
                (AppLocale.s(AppLocale.K_COOLANT), self.live_temp_str, "°C", -1.0, self.live_high_temp),
            ]
        else:
            cells = [
                (AppLocale.s(AppLocale.K_INSTANT), self._disp_inst_str(), fu, eco_frac, False),
                (AppLocale.s(AppLocale.K_AVG), self._disp_avg_str(), fu, -1.0, False),
                (AppLocale.s(AppLocale.K_RANGE_SHORT), rng_str, du, -1.0, low_rng),
                (AppLocale.s(AppLocale.K_TRIP_A), trip_str, du, -1.0, False),
                (AppLocale.s(AppLocale.K_TOTAL_KM), odo_str, du, -1.0, False),
                (AppLocale.s(AppLocale.K_COOLANT), self.live_temp_str, "°C", -1.0, self.live_high_temp),
            ]
        cw = dock_r.width() / float(len(cells))
        cf_lbl = QFont("DejaVu Sans")
        cf_lbl.setPixelSize(8)
        cf_lbl.setBold(True)
        cf_lbl.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)

        cf_val = QFont("DejaVu Sans")
        cf_val.setPixelSize(18)
        cf_val.setBold(True)

        cf_u = QFont("DejaVu Sans")
        cf_u.setPixelSize(9)
        cf_u.setBold(True)

        for ci, (lbl, val, unit, bfrac, is_w) in enumerate(cells):
            cx0 = dock_r.left() + ci * cw
            if ci > 0:
                p.setPen(QPen(QColor(180, 194, 210, 44), 1.0))
                p.drawLine(QPointF(cx0, dock_r.top() + 10.0), QPointF(cx0, dock_r.bottom() - 10.0))

            pad = 10.0
            p.setFont(cf_lbl)
            p.setPen(QColor("#FF5866") if is_w else QColor("#7D8794"))
            p.drawText(QRectF(cx0 + pad, dock_r.top() + 7.0, cw - pad * 2.0, 12.0),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, lbl)

            p.setFont(cf_val)
            fm_v = QFontMetricsF(cf_val)
            vw = fm_v.horizontalAdvance(val)
            p.setPen(QColor("#FF3B4D") if is_w else QColor("#F5F8FC"))
            vy = dock_r.top() + 20.0
            p.drawText(QRectF(cx0 + pad, vy, vw + 6.0, 22.0),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val)

            p.setFont(cf_u)
            p.setPen(QColor("#8C98A6"))
            p.drawText(QRectF(cx0 + pad + vw + 4.0, vy + 4.0, max(12.0, cw - pad * 2.0 - vw - 4.0), 17.0),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, unit)

            if bfrac >= 0.0:
                eco_c = QColor("#3AD49F") if self.live_inst_val >= 18.0 else QColor("#E4ECF4")
                draw_segmented_bar(
                    p, cx0 + pad, dock_r.bottom() - 9.0, cw - pad * 2.0, 3.6, bfrac,
                    segments=12, red_from=1.1, active_col=eco_c,
                )

    def _draw_left_telemetry(self, p: QPainter, w: float, h: float) -> None:
        """Koenigsegg Autoskin HUD i black_solid, original MBUX venstre-søjle i xray."""
        if self._is_hypercar():
            self._draw_hypercar_hud(p, w, h)
            return
        rail_x = 10.0
        rail_w = 108.0
        panel_top = 20.0
        panel_h = h - 40.0
        panel_rect = QRectF(rail_x, panel_top, rail_w, panel_h)

        panel_grad = QLinearGradient(rail_x, 0.0, rail_x + rail_w, 0.0)
        panel_grad.setColorAt(0.0, QColor(8, 17, 36, 195))
        panel_grad.setColorAt(0.72, QColor(6, 13, 28, 135))
        panel_grad.setColorAt(1.0, QColor(4, 10, 22, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(panel_grad))
        p.drawRoundedRect(panel_rect, 8.0, 8.0)

        edge_grad = QLinearGradient(0.0, panel_top, 0.0, panel_top + panel_h)
        edge_grad.setColorAt(0.0, QColor(90, 185, 255, 0))
        edge_grad.setColorAt(0.18, QColor(90, 185, 255, 110))
        edge_grad.setColorAt(0.82, QColor(90, 185, 255, 110))
        edge_grad.setColorAt(1.0, QColor(90, 185, 255, 0))
        p.setBrush(QBrush(edge_grad))
        p.drawRect(QRectF(rail_x, panel_top + 6.0, 1.5, panel_h - 12.0))

        trip_str = self._disp_trip_str()
        odo_str = self._disp_odo_str()

        eco_frac = AppLocale.fuel_bar_fraction(self.live_inst_val) if self.live_inst_val > 0.0 else 0.0
        rpm_frac = max(0.0, min(1.0, self.live_rpm_val / 6500.0)) if self.live_rpm_val > 0.0 else 0.0

        rng_str = self._disp_range_str()
        low_rng = (0 <= self.bcan_range_km < 100)
        fu = AppLocale.fuel_unit()
        du = AppLocale.dist_unit()
        su = AppLocale.speed_unit()
        ru = AppLocale.rpm_unit_short()
        if self.internal_can_mode:
            rows = [
                (AppLocale.s(AppLocale.K_INSTANT), self._disp_inst_str(), fu, False, eco_frac, False, "eco"),
                (AppLocale.s(AppLocale.K_AVG), self._disp_avg_str(), fu, False, -1.0, False, ""),
                (AppLocale.s(AppLocale.K_RANGE_SHORT), rng_str, du, False, -1.0, low_rng, ""),
                (AppLocale.s(AppLocale.K_TRIP_A), trip_str, du, False, -1.0, False, ""),
                ("RPM", self.live_rpm_str, ru, True, rpm_frac, False, "rpm"),
                (AppLocale.s(AppLocale.K_SPEED), self._disp_speed_str(), su, True, -1.0, False, ""),
                (AppLocale.s(AppLocale.K_COOLANT), self.live_temp_str, "°C", False, -1.0, self.live_high_temp, ""),
            ]
        else:
            rows = [
                (AppLocale.s(AppLocale.K_INSTANT), self._disp_inst_str(), fu, False, eco_frac, False, "eco"),
                (AppLocale.s(AppLocale.K_AVG), self._disp_avg_str(), fu, False, -1.0, False, ""),
                (AppLocale.s(AppLocale.K_RANGE_SHORT), rng_str, du, False, -1.0, low_rng, ""),
                (AppLocale.s(AppLocale.K_TRIP_A), trip_str, du, False, -1.0, False, ""),
                (AppLocale.s(AppLocale.K_TOTAL_KM), odo_str, du, False, -1.0, False, ""),
                ("RPM", self.live_rpm_str, ru, True, rpm_frac, False, "rpm"),
                (AppLocale.s(AppLocale.K_SPEED), self._disp_speed_str(), su, True, -1.0, False, ""),
                (AppLocale.s(AppLocale.K_COOLANT), self.live_temp_str, "°C", False, -1.0, self.live_high_temp, ""),
            ]

        row_h = (panel_h - 14.0) / float(len(rows))
        y_start = panel_top + 7.0

        lbl_font = QFont("Sans Serif")
        lbl_font.setBold(True)
        lbl_font.setPixelSize(8)

        unit_font = QFont("Sans Serif")
        unit_font.setPixelSize(8)

        for idx, (title, val, unit, is_hero, bar_frac, is_warn, bar_kind) in enumerate(rows):
            ry = y_start + idx * row_h

            if idx > 0:
                sep_grad = QLinearGradient(rail_x + 8.0, 0.0, rail_x + rail_w - 8.0, 0.0)
                sep_grad.setColorAt(0.0, QColor(110, 175, 240, 42))
                sep_grad.setColorAt(0.85, QColor(110, 175, 240, 18))
                sep_grad.setColorAt(1.0, QColor(110, 175, 240, 0))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(sep_grad))
                p.drawRect(QRectF(rail_x + 8.0, ry, rail_w - 16.0, 1.0))

            p.setFont(lbl_font)
            p.setPen(QColor("#E06C78") if is_warn else QColor("#6E8FB8"))
            p.drawText(QRectF(rail_x + 10.0, ry + 4.0, rail_w - 14.0, 11.0),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title)

            v_font = QFont("Sans Serif")
            v_font.setBold(True)
            v_font.setPixelSize(17 if is_hero else 14)
            fm_v = QFontMetricsF(v_font)
            fm_u = QFontMetricsF(unit_font)
            val_w = fm_v.horizontalAdvance(val)
            unit_w = fm_u.horizontalAdvance(unit)
            if val_w + unit_w + 4.0 > (rail_w - 16.0):
                v_font.setPixelSize(12)
                fm_v = QFontMetricsF(v_font)
                val_w = fm_v.horizontalAdvance(val)

            val_y = ry + (14.0 if bar_frac < 0.0 else 13.0)
            p.setFont(v_font)
            val_col = QColor("#FF6B78") if is_warn else (QColor("#FFFFFF") if is_hero else QColor("#DCEBFF"))
            p.setPen(val_col)
            p.drawText(QRectF(rail_x + 10.0, val_y, val_w + 4.0, 22.0),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val)

            p.setFont(unit_font)
            p.setPen(QColor("#6E94C2"))
            p.drawText(QRectF(rail_x + 10.0 + val_w + 3.5, val_y + 3.0, rail_w - (val_w + 15.0), 17.0),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, unit)

            if bar_frac >= 0.0:
                bx = rail_x + 10.0
                bw = rail_w - 24.0
                by = ry + row_h - 6.5
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(110, 165, 230, 32))
                p.drawRoundedRect(QRectF(bx, by, bw, 2.2), 1.1, 1.1)
                if bar_frac > 0.01:
                    fw = max(3.0, bw * bar_frac)
                    if bar_kind == "eco":
                        bcol = QColor("#4AD8A8")
                    else:
                        bcol = QColor("#E05A66") if self.live_rpm_val > 5200 else QColor("#4AC8FF")
                    p.setBrush(bcol)
                    p.drawRoundedRect(QRectF(bx, by, fw, 2.2), 1.1, 1.1)

    def _draw_icon_badge_bg(self, p: QPainter, rect: QRectF, accent: QColor, warn: bool = False) -> None:
        """CNC-fræset titanium-aluminium modul i black_solid, rammeløs MBUX OLED-aura i xray."""
        cx, cy = rect.center().x(), rect.center().y()
        if self._is_hypercar():
            self._draw_radial_glow(
                p, cx, cy, max(rect.width(), rect.height()) * 0.64,
                QColor(accent.red(), accent.green(), accent.blue(), 48 if warn else 28),
            )
            c = 4.5
            l, t, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
            ch = QPainterPath()
            ch.moveTo(l + c, t); ch.lineTo(r - c, t); ch.lineTo(r, t + c); ch.lineTo(r, b - c)
            ch.lineTo(r - c, b); ch.lineTo(l + c, b); ch.lineTo(l, b - c); ch.lineTo(l, t + c)
            ch.closeSubpath()
            bg = QLinearGradient(l, t, l, b)
            bg.setColorAt(0.0, QColor(24, 28, 34, 215))
            bg.setColorAt(1.0, QColor(10, 12, 15, 232))
            p.setBrush(QBrush(bg))
            ring_col = QColor(accent.red(), accent.green(), accent.blue(), 175 if warn else 115)
            p.setPen(QPen(ring_col, 1.0))
            p.drawPath(ch)
            return
        self._draw_radial_glow(
            p, cx, cy, max(rect.width(), rect.height()) * 0.62,
            QColor(accent.red(), accent.green(), accent.blue(), 46 if warn else 32),
        )

    def _draw_iso_epb_icon(self, p: QPainter, rect: QRectF, col: QColor) -> None:
        cx, cy = rect.center().x(), rect.center().y()
        r = min(rect.width(), rect.height()) * 0.29
        pen = QPen(col, 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), r, r)
        outer_r = r * 1.40
        arc_rect = QRectF(cx - outer_r, cy - outer_r, outer_r * 2.0, outer_r * 2.0)
        p.drawArc(arc_rect, 132 * 16, 96 * 16)
        p.drawArc(arc_rect, -48 * 16, 96 * 16)
        font = QFont("Sans Serif")
        font.setBold(True)
        font.setPixelSize(max(8, int(r * 1.45)))
        p.setFont(font)
        p.drawText(QRectF(cx - r, cy - r, r * 2.0, r * 2.0), Qt.AlignmentFlag.AlignCenter, "P")

    def _draw_iso_reverse_icon(self, p: QPainter, rect: QRectF, col: QColor) -> None:
        cy = rect.center().y()
        font = QFont("Sans Serif")
        font.setBold(True)
        font.setPixelSize(max(10, int(rect.height() * 0.56)))
        p.setFont(font)
        p.setPen(col)
        p.drawText(QRectF(rect.left() + 5, rect.top(), rect.width() - 5, rect.height()),
                   Qt.AlignmentFlag.AlignCenter, "R")
        pen = QPen(col, 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        ax = rect.left() + 8.5
        chev = QPainterPath()
        chev.moveTo(ax + 3.5, cy - 3.6)
        chev.lineTo(ax, cy)
        chev.lineTo(ax + 3.5, cy + 3.6)
        p.drawPath(chev)

    def _draw_iso_seat_heat_icon(self, p: QPainter, rect: QRectF, level: int, side_lbl: str) -> None:
        hc = self._is_hypercar()
        is_hi = level >= 2
        if hc:
            col = QColor("#FF2A3C") if is_hi else QColor("#E4ECF4")
        else:
            col = QColor("#E0606C") if is_hi else QColor("#8BCBFF")
        self._draw_icon_badge_bg(p, rect, col, warn=is_hi)

        cx = rect.center().x()
        top = rect.top() + 3.0
        # Kompakt sæde-silhuet
        seat = QPainterPath()
        seat.moveTo(cx - 5.2, top + 4.0)
        seat.lineTo(cx - 1.5, top + 13.5)
        seat.lineTo(cx + 8.0, top + 13.5)
        pen = QPen(col, 1.7)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(seat)
        p.drawLine(QPointF(cx - 6.5, top + 1.2), QPointF(cx - 5.5, top + 3.0))

        # 1 bølge ved LO, 2 bølger ved HI
        wpen = QPen(col, 1.2)
        wpen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(wpen)
        xs = [cx + 3.0] if level == 1 else [cx + 1.2, cx + 5.2]
        for wx in xs:
            wave = QPainterPath()
            wave.moveTo(wx, top + 10.8)
            wave.cubicTo(wx - 1.5, top + 8.5, wx + 1.5, top + 6.5, wx, top + 4.2)
            p.drawPath(wave)

        # V/H + niveau-prikker nederst
        font = QFont("DejaVu Sans" if hc else "Sans Serif")
        font.setBold(True)
        font.setPixelSize(8)
        p.setFont(font)
        p.setPen(QColor("#C6D0DC") if hc else QColor("#A8C5E8"))
        p.drawText(QRectF(rect.left() + 3.5, rect.bottom() - 10.5, 11, 9.5),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, side_lbl)

        p.setPen(Qt.PenStyle.NoPen)
        bar_y = rect.bottom() - 6.8
        for bi in range(2):
            bx = rect.right() - 16.0 + bi * 7.0
            active_bar = (bi == 0) or is_hi
            inactive_bar = QColor(175, 190, 208, 42) if hc else QColor(180, 210, 255, 35)
            p.setBrush(col if active_bar else inactive_bar)
            p.drawRoundedRect(QRectF(bx, bar_y, 5.5, 2.6), 1.0, 1.0)

    def _draw_iso_rear_defrost_icon(self, p: QPainter, rect: QRectF, col: QColor) -> None:
        cx, cy = rect.center().x(), rect.center().y()
        bw, bh = 18.0, 11.0
        box = QRectF(cx - bw * 0.5, cy - bh * 0.5 + 0.8, bw, bh)
        pen = QPen(col, 1.4)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(box, 2.0, 2.0)

        wpen = QPen(col, 1.2)
        wpen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(wpen)
        for dx in (-4.8, 0.0, 4.8):
            wx = cx + dx
            wave = QPainterPath()
            wave.moveTo(wx, box.bottom() + 2.2)
            wave.cubicTo(wx - 1.6, cy + 1.4, wx + 1.6, cy - 2.0, wx, box.top() - 2.6)
            p.drawPath(wave)
            p.drawLine(QPointF(wx, box.top() - 3.0), QPointF(wx - 1.6, box.top() - 1.0))
            p.drawLine(QPointF(wx, box.top() - 3.0), QPointF(wx + 1.6, box.top() - 1.0))

    def _draw_iso_light_symbol(self, p: QPainter, rect: QRectF, kind: str, col: QColor) -> None:
        cx, cy = rect.center().x(), rect.center().y()
        pen = QPen(col, 1.35)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        if kind == "fog_r":
            lamp = QPainterPath()
            lamp.moveTo(cx - 1.2, cy - 4.6)
            lamp.cubicTo(cx - 8.2, cy - 4.2, cx - 8.2, cy + 4.2, cx - 1.2, cy + 4.6)
            lamp.closeSubpath()
            p.drawPath(lamp)
            for dy in (-3.4, 0.0, 3.4):
                p.drawLine(QPointF(cx + 1.2, cy + dy), QPointF(cx + 7.8, cy + dy))
            wave = QPainterPath()
            wave.moveTo(cx + 4.2, cy - 5.2)
            wave.cubicTo(cx + 2.6, cy - 2.0, cx + 5.8, cy + 2.0, cx + 4.2, cy + 5.2)
            p.drawPath(wave)
        else:
            lamp = QPainterPath()
            lamp.moveTo(cx + 1.2, cy - 4.6)
            lamp.cubicTo(cx + 8.2, cy - 4.2, cx + 8.2, cy + 4.2, cx + 1.2, cy + 4.6)
            lamp.closeSubpath()
            p.drawPath(lamp)
            if kind == "high":
                for dy in (-3.6, -1.2, 1.2, 3.6):
                    p.drawLine(QPointF(cx - 1.2, cy + dy), QPointF(cx - 7.8, cy + dy))
            else:
                for dy in (-3.0, 0.0, 3.0):
                    p.drawLine(QPointF(cx - 1.2, cy + dy - 1.0), QPointF(cx - 7.8, cy + dy + 1.4))
                wave = QPainterPath()
                wave.moveTo(cx - 4.2, cy - 5.0)
                wave.cubicTo(cx - 5.8, cy - 1.8, cx - 2.6, cy + 1.8, cx - 4.2, cy + 5.2)
                p.drawPath(wave)

    def _draw_iso_wiper_auto_icon(self, p: QPainter, rect: QRectF, col: QColor) -> None:
        cx = rect.center().x()
        top = rect.top() + 3.0
        pen = QPen(col, 1.3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        ws = QPainterPath()
        ws.moveTo(cx - 8.5, top + 5.8)
        ws.quadTo(cx, top + 0.8, cx + 8.5, top + 5.8)
        ws.lineTo(cx + 5.8, top + 12.2)
        ws.quadTo(cx, top + 9.4, cx - 5.8, top + 12.2)
        ws.closeSubpath()
        p.drawPath(ws)
        p.drawLine(QPointF(cx, top + 11.5), QPointF(cx + 4.2, top + 4.2))

        font = QFont("Sans Serif")
        font.setBold(True)
        font.setPixelSize(7)
        p.setFont(font)
        p.setPen(col)
        p.drawText(QRectF(rect.left(), rect.bottom() - 10.0, rect.width(), 9.5),
                   Qt.AlignmentFlag.AlignCenter, "AUTO")

    def _draw_right_status_icons(self, p: QPainter, w: float, h: float, flash_on: bool) -> None:
        """6 kompakte, tema-afstemte faste højre-side pladser — helt usynlige når slukket/sluppet."""
        rail_w = 84.0
        rail_x = w - rail_w - 14.0
        rail_cx = rail_x + rail_w * 0.5

        slot_h = 28.0
        pitch = 38.0
        top_y = 26.0 if self._is_hypercar() else 66.0
        single_w = 40.0

        # Tema-palet: Koenigsegg/Pagani titanium-hvid/crimson ved black_solid, isblå/cyan ved xray
        if self._is_hypercar():
            col_ice = QColor("#E4ECF4")
            col_cyan = QColor("#FFFFFF")
            col_soft_amber = QColor("#F5A623")
            col_soft_red = QColor("#FF2A3C")
            col_soft_yellow = QColor("#F5B841")
        else:
            col_ice = QColor("#8BCBFF")
            col_cyan = QColor("#5CD4F0")
            col_soft_amber = QColor("#D6A85C")
            col_soft_red = QColor("#E05A66")
            col_soft_yellow = QColor("#D9B456")

        # PLADS 1: Håndbremse (EPB) — skjult når sluppet
        if self.epb_state in (1, 2) or self.epb_on or self.epb_state == 3:
            r1 = QRectF(rail_cx - single_w * 0.5, top_y + 0 * pitch, single_w, slot_h)
            if self.epb_state in (1, 2):
                epb_col = col_soft_yellow if flash_on else QColor(217, 180, 86, 105)
                self._draw_icon_badge_bg(p, r1, epb_col, warn=False)
            else:
                epb_col = col_soft_red
                self._draw_icon_badge_bg(p, r1, epb_col, warn=True)
            self._draw_iso_epb_icon(p, r1, epb_col)

        # PLADS 2: Bakgear (R) — skjult normalt
        if self.reverse_on:
            r2 = QRectF(rail_cx - single_w * 0.5, top_y + 1 * pitch, single_w, slot_h)
            self._draw_icon_badge_bg(p, r2, col_soft_red, warn=True)
            self._draw_iso_reverse_icon(p, r2, col_soft_red)

        # PLADS 3: Sædevarme V & H — faste venstre/højre halv-pladser
        half_w = 39.0
        half_gap = 6.0
        y3 = top_y + 2 * pitch
        if self.seat_heat_l > 0:
            r3_l = QRectF(rail_x, y3, half_w, slot_h)
            self._draw_iso_seat_heat_icon(p, r3_l, self.seat_heat_l, "V")
        if self.seat_heat_r > 0:
            r3_r = QRectF(rail_x + half_w + half_gap, y3, half_w, slot_h)
            self._draw_iso_seat_heat_icon(p, r3_r, self.seat_heat_r, "H")

        # PLADS 4: Elbagrude — skjult når slukket
        if self.clim_rear_def:
            r4 = QRectF(rail_cx - single_w * 0.5, top_y + 3 * pitch, single_w, slot_h)
            self._draw_icon_badge_bg(p, r4, col_soft_amber, warn=False)
            self._draw_iso_rear_defrost_icon(p, r4, col_soft_amber)

        # PLADS 5: Fjernlys / Tågelys For / Tågelys Bag — 3 faste mini-pladser
        mini_w = 26.0
        mini_h = 26.0
        mini_gap = 3.0
        y5 = top_y + 4 * pitch + 1.0
        if self.light_mode == 3:
            r5_0 = QRectF(rail_x, y5, mini_w, mini_h)
            self._draw_icon_badge_bg(p, r5_0, col_cyan, warn=False)
            self._draw_iso_light_symbol(p, r5_0, "high", col_cyan)
        if self.fog_front:
            r5_1 = QRectF(rail_x + (mini_w + mini_gap), y5, mini_w, mini_h)
            self._draw_icon_badge_bg(p, r5_1, col_ice, warn=False)
            self._draw_iso_light_symbol(p, r5_1, "fog_f", col_ice)
        if self.fog_rear:
            r5_2 = QRectF(rail_x + 2 * (mini_w + mini_gap), y5, mini_w, mini_h)
            self._draw_icon_badge_bg(p, r5_2, col_soft_amber, warn=False)
            self._draw_iso_light_symbol(p, r5_2, "fog_r", col_soft_amber)

        # PLADS 6: Visker AUTO — skjult når ikke i AUTO
        if self.wiper_mode == 1:
            r6 = QRectF(rail_cx - single_w * 0.5, top_y + 5 * pitch, single_w, slot_h)
            self._draw_icon_badge_bg(p, r6, col_ice, warn=False)
            self._draw_iso_wiper_auto_icon(p, r6, col_ice)

    def _draw_position_lights(self, p: QPainter) -> None:
        iw = self.img_rect.width()

        # 1) Venstre forlygte — inderste positions-reflektor med blød gradueret kant
        bulb_pts = [
            (0.358, 0.542),
            (0.368, 0.521),
            (0.382, 0.512),
            (0.394, 0.517),
            (0.391, 0.535),
            (0.381, 0.548),
            (0.365, 0.553),
        ]
        bulb_path = QPainterPath()
        bulb_path.moveTo(self._ix(bulb_pts[0][0]), self._iy(bulb_pts[0][1]))
        for u, v in bulb_pts[1:]:
            bulb_path.lineTo(self._ix(u), self._iy(v))
        bulb_path.closeSubpath()

        cx_b, cy_b = self._ix(0.376), self._iy(0.533)
        # Blød ydre atmosfære-glød (ren krystal-diamanthvid i black_solid/lcars, isblå i xray)
        hc = self._uses_solid_car()
        self._draw_radial_glow(p, cx_b, cy_b, iw * 0.040, QColor(232, 240, 250, 92) if hc else QColor(180, 228, 255, 85))

        bulb_grad = QRadialGradient(QPointF(cx_b, cy_b), iw * 0.025)
        if hc:
            bulb_grad.setColorAt(0.0, QColor(255, 255, 255, 232))
            bulb_grad.setColorAt(0.50, QColor(238, 244, 252, 175))
            bulb_grad.setColorAt(0.82, QColor(210, 222, 238, 78))
            bulb_grad.setColorAt(1.0, QColor(190, 206, 226, 16))
        else:
            bulb_grad.setColorAt(0.0, QColor(245, 252, 255, 215))
            bulb_grad.setColorAt(0.50, QColor(220, 242, 255, 165))
            bulb_grad.setColorAt(0.82, QColor(180, 224, 255, 75))
            bulb_grad.setColorAt(1.0, QColor(160, 215, 255, 15))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(bulb_grad))
        p.drawPath(bulb_path)

        # 2) Venstre forlygte — signatur HR-V LED-stribe (starter efter blinklyset ved u=0.393)
        strip_path = QPainterPath()
        strip_path.moveTo(self._ix(0.393), self._iy(0.557))
        strip_path.cubicTo(
            self._ix(0.412), self._iy(0.550),
            self._ix(0.427), self._iy(0.542),
            self._ix(0.436), self._iy(0.531),
        )
        strip_path.cubicTo(
            self._ix(0.444), self._iy(0.520),
            self._ix(0.452), self._iy(0.506),
            self._ix(0.464), self._iy(0.497),
        )

        # Yderste hjørnevinge: blød lineær graduering ud mod spidsen og kanten
        wing_pts = [
            (0.436, 0.531),
            (0.443, 0.506),
            (0.466, 0.496),
            (0.448, 0.520),
        ]
        wing_path = QPainterPath()
        wing_path.moveTo(self._ix(wing_pts[0][0]), self._iy(wing_pts[0][1]))
        for u, v in wing_pts[1:]:
            wing_path.lineTo(self._ix(u), self._iy(v))
        wing_path.closeSubpath()

        self._draw_radial_glow(p, self._ix(0.448), self._iy(0.512), iw * 0.028, QColor(230, 238, 248, 76) if hc else QColor(175, 225, 255, 72))
        self._draw_radial_glow(p, self._ix(0.420), self._iy(0.545), iw * 0.024, QColor(230, 238, 248, 58) if hc else QColor(175, 225, 255, 55))

        wing_grad = QLinearGradient(
            self._ix(0.442), self._iy(0.523),
            self._ix(0.466), self._iy(0.496),
        )
        if hc:
            wing_grad.setColorAt(0.0, QColor(255, 255, 255, 190))
            wing_grad.setColorAt(0.55, QColor(226, 236, 248, 112))
            wing_grad.setColorAt(1.0, QColor(196, 210, 228, 22))
        else:
            wing_grad.setColorAt(0.0, QColor(235, 248, 255, 175))
            wing_grad.setColorAt(0.55, QColor(200, 235, 255, 105))
            wing_grad.setColorAt(1.0, QColor(170, 220, 255, 20))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(wing_grad))
        p.drawPath(wing_path)

        # 4-lags blødt gradueret LED-stribe
        p.setBrush(Qt.BrushStyle.NoBrush)
        strip_layers = (
            (
                (QColor(210, 224, 242, 42), 0.016),
                (QColor(232, 242, 252, 84), 0.010),
                (QColor(246, 250, 255, 155), 0.0058),
                (QColor(255, 255, 255, 232), 0.0028),
            )
            if hc
            else (
                (QColor(155, 218, 255, 38), 0.016),
                (QColor(185, 232, 255, 78), 0.010),
                (QColor(225, 245, 255, 145), 0.0058),
                (QColor(250, 254, 255, 218), 0.0028),
            )
        )
        for col, width_frac in strip_layers:
            pen = QPen(col, max(1.2, iw * width_frac))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.drawPath(strip_path)

        # 3) Højre forlygte
        far_path = QPainterPath()
        far_path.moveTo(self._ix(0.221), self._iy(0.488))
        far_path.quadTo(self._ix(0.226), self._iy(0.474), self._ix(0.232), self._iy(0.461))

        self._draw_radial_glow(p, self._ix(0.225), self._iy(0.476), iw * 0.022, QColor(232, 240, 250, 84) if hc else QColor(185, 230, 255, 80))
        far_layers = (
            (
                (QColor(214, 226, 242, 48), 0.011),
                (QColor(238, 246, 254, 122), 0.0055),
                (QColor(255, 255, 255, 212), 0.0026),
            )
            if hc
            else (
                (QColor(165, 222, 255, 45), 0.011),
                (QColor(210, 240, 255, 115), 0.0055),
                (QColor(248, 253, 255, 200), 0.0026),
            )
        )
        for col, width_frac in far_layers:
            pen = QPen(col, max(1.0, iw * width_frac))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPath(far_path)

    def _draw_anamorphic_flare(self, p: QPainter, cx: float, cy: float, half_w: float, col: QColor) -> None:
        """Diskret, moderne horisontal linse-refleksion (OEM/3D-stil)."""
        grad = QLinearGradient(cx - half_w, cy, cx + half_w, cy)
        c0 = QColor(col.red(), col.green(), col.blue(), 0)
        c1 = QColor(col.red(), col.green(), col.blue(), int(col.alpha() * 0.45))
        c2 = QColor(255, 255, 255, col.alpha())
        grad.setColorAt(0.0, c0)
        grad.setColorAt(0.32, c1)
        grad.setColorAt(0.50, c2)
        grad.setColorAt(0.68, c1)
        grad.setColorAt(1.0, c0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(cx, cy), half_w, max(1.4, half_w * 0.065))

    def _draw_road_pool(
        self, p: QPainter, cx: float, cy: float, rx: float, ry: float, angle_deg: float, col: QColor
    ) -> None:
        """Blød lys-refleksion på vejbanen foran bilen, som forankrer lyskeglerne i 3D-gulvet."""
        p.save()
        p.translate(cx, cy)
        p.rotate(angle_deg)
        p.scale(1.0, ry / max(1.0, rx))
        grad = QRadialGradient(QPointF(0.0, 0.0), rx)
        grad.setColorAt(0.0, col)
        grad.setColorAt(0.45, QColor(col.red(), col.green(), col.blue(), int(col.alpha() * 0.48)))
        grad.setColorAt(0.80, QColor(col.red(), col.green(), col.blue(), int(col.alpha() * 0.14)))
        grad.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(0.0, 0.0), rx, rx)
        p.restore()

    def _draw_soft_beam(
        self,
        p: QPainter,
        ox: float,
        oy: float,
        beam_len: float,
        dy_center: float,
        spread_near: float,
        spread_far: float,
        base_col: QColor,
    ) -> None:
        """Tegner en silkeblød, volumetrisk lyskegle uden synlige kanter (12 bløde lag)."""
        r, g, b, a0 = base_col.red(), base_col.green(), base_col.blue(), base_col.alpha()
        steps = 12
        length = math.hypot(beam_len, dy_center)
        if length < 1.0:
            return
        nx = -dy_center / length
        ny = -beam_len / length

        ex = ox - beam_len
        ey = oy + dy_center

        p.setPen(Qt.PenStyle.NoPen)
        for i in range(steps):
            t = i / float(steps - 1)  # 0 = bredest/svagest, 1 = smalleste/kraftigste kerne
            width_mul = 1.70 - t * 1.32
            layer_a = max(1, int(a0 * (0.032 + 0.115 * (t ** 1.5))))

            sn = spread_near * width_mul
            sf = spread_far * width_mul

            path = QPainterPath()
            path.moveTo(ox + nx * sn, oy + ny * sn)
            path.lineTo(ex + nx * sf, ey + ny * sf)
            path.lineTo(ex - nx * sf, ey - ny * sf)
            path.lineTo(ox - nx * sn, oy - ny * sn)
            path.closeSubpath()

            grad = QLinearGradient(ox, oy, ex, ey)
            grad.setColorAt(0.0, QColor(r, g, b, layer_a))
            grad.setColorAt(0.28, QColor(r, g, b, int(layer_a * 0.72)))
            grad.setColorAt(0.65, QColor(r, g, b, int(layer_a * 0.28)))
            grad.setColorAt(1.0, QColor(r, g, b, 0))
            p.setBrush(QBrush(grad))
            p.drawPath(path)

    def _draw_headlights_and_beams(self, p: QPainter, mode_override: int | None = None) -> None:
        iw = self.img_rect.width()
        ih = self.img_rect.height()
        lm = mode_override if mode_override is not None else self.light_mode

        # Venstre forlygte — yderste projektorlinse (opmålt: u=0.4215, v=0.5224)
        lx, ly = self._ix(0.4215), self._iy(0.5224)
        # Højre forlygte — modsatte side af snuden
        rx, ry = self._ix(0.223), self._iy(0.474)

        hc = self._uses_solid_car()
        if lm == 2:
            # 1) Blød lys-refleksion på vejen foran kofangeren (ren krystal-laserhvid i black_solid)
            self._draw_road_pool(
                p, self._ix(0.145), self._iy(0.770), iw * 0.145, ih * 0.068, -14.0,
                QColor(232, 240, 250, 58) if hc else QColor(185, 232, 255, 58),
            )
            self._draw_road_pool(
                p, self._ix(0.085), self._iy(0.665), iw * 0.095, ih * 0.045, -14.0,
                QColor(224, 234, 246, 40) if hc else QColor(180, 226, 255, 40),
            )

            self._draw_soft_beam(
                p, lx, ly, iw * 0.34, ih * 0.295, ih * 0.014, ih * 0.115,
                QColor(246, 250, 255, 168) if hc else QColor(222, 244, 255, 165),
            )
            self._draw_soft_beam(
                p, rx, ry, iw * 0.20, ih * 0.175, ih * 0.011, ih * 0.082,
                QColor(236, 242, 250, 90) if hc else QColor(210, 238, 255, 88),
            )

            self._draw_radial_glow(p, lx, ly, iw * 0.046, QColor(226, 236, 248, 130) if hc else QColor(185, 232, 255, 125))
            self._draw_radial_glow(p, lx, ly, iw * 0.017, QColor(255, 255, 255, 245) if hc else QColor(255, 255, 255, 238))
            self._draw_anamorphic_flare(p, lx, ly, iw * 0.058 if hc else iw * 0.052, QColor(220, 232, 246, 185) if hc else QColor(185, 235, 255, 165))

            self._draw_radial_glow(p, rx, ry, iw * 0.028, QColor(226, 236, 248, 96) if hc else QColor(185, 232, 255, 92))
            self._draw_radial_glow(p, rx, ry, iw * 0.011, QColor(255, 255, 255, 215) if hc else QColor(255, 255, 255, 205))
            self._draw_anamorphic_flare(p, rx, ry, iw * 0.036 if hc else iw * 0.032, QColor(220, 232, 246, 140) if hc else QColor(185, 235, 255, 125))
        else:
            self._draw_road_pool(
                p, self._ix(0.115), self._iy(0.765), iw * 0.185, ih * 0.082, -14.0,
                QColor(238, 245, 255, 80) if hc else QColor(150, 228, 255, 78),
            )
            self._draw_soft_beam(
                p, lx, ly, iw * 0.42, ih * 0.250, ih * 0.018, ih * 0.145,
                QColor(250, 252, 255, 200) if hc else QColor(175, 235, 255, 195),
            )
            self._draw_soft_beam(
                p, rx, ry, iw * 0.25, ih * 0.160, ih * 0.014, ih * 0.105,
                QColor(242, 247, 255, 124) if hc else QColor(165, 230, 255, 120),
            )

            self._draw_radial_glow(p, lx, ly, iw * 0.058, QColor(232, 242, 255, 170) if hc else QColor(150, 232, 255, 165))
            self._draw_radial_glow(p, lx, ly, iw * 0.021, QColor(255, 255, 255, 250) if hc else QColor(255, 255, 255, 245))
            self._draw_anamorphic_flare(p, lx, ly, iw * 0.076 if hc else iw * 0.070, QColor(228, 238, 252, 215) if hc else QColor(150, 232, 255, 200))

            self._draw_radial_glow(p, rx, ry, iw * 0.036, QColor(232, 242, 255, 134) if hc else QColor(150, 232, 255, 130))
            self._draw_radial_glow(p, rx, ry, iw * 0.014, QColor(255, 255, 255, 232) if hc else QColor(255, 255, 255, 225))
            self._draw_anamorphic_flare(p, rx, ry, iw * 0.050 if hc else iw * 0.045, QColor(228, 238, 252, 168) if hc else QColor(150, 232, 255, 155))

    def _draw_front_fog_glow(self, p: QPainter) -> None:
        iw = self.img_rect.width()
        ih = self.img_rect.height()

        # Præcist opmålte tågelygter i forkofangeren ud fra din markering
        lx, ly = self._ix(0.358), self._iy(0.696)
        rx, ry = self._ix(0.220), self._iy(0.625)

        # 1) Lav, bred varm-hvid vejrefleksion tæt foran kofangeren
        self._draw_road_pool(
            p, self._ix(0.180), self._iy(0.820), iw * 0.135, ih * 0.055, -14.0,
            QColor(255, 232, 165, 58),
        )
        self._draw_road_pool(
            p, self._ix(0.098), self._iy(0.730), iw * 0.088, ih * 0.038, -14.0,
            QColor(255, 228, 155, 38),
        )

        # 2) Lavtsiddende, brede 12-lags volumetriske tågelys-kegler langs vejen
        self._draw_soft_beam(
            p, lx, ly, iw * 0.24, ih * 0.145, ih * 0.014, ih * 0.095,
            QColor(255, 238, 180, 155),
        )
        self._draw_soft_beam(
            p, rx, ry, iw * 0.15, ih * 0.105, ih * 0.010, ih * 0.068,
            QColor(255, 234, 170, 88),
        )

        # 3) Skarp linse-glød + diskret horisontal linse-flare i begge tågelygter
        self._draw_radial_glow(p, lx, ly, iw * 0.036, QColor(255, 228, 145, 130))
        self._draw_radial_glow(p, lx, ly, iw * 0.013, QColor(255, 252, 235, 240))
        self._draw_anamorphic_flare(p, lx, ly, iw * 0.044, QColor(255, 232, 160, 160))

        self._draw_radial_glow(p, rx, ry, iw * 0.024, QColor(255, 225, 140, 95))
        self._draw_radial_glow(p, rx, ry, iw * 0.009, QColor(255, 250, 228, 210))
        self._draw_anamorphic_flare(p, rx, ry, iw * 0.028, QColor(255, 230, 155, 120))

    def _draw_left_blinker(self, p: QPainter) -> None:
        iw = self.img_rect.width()

        # 1) Forlygte-blink (nederste inderste sektion, u=0.364..0.3895, v=0.568..0.558)
        front_path = QPainterPath()
        front_path.moveTo(self._ix(0.364), self._iy(0.568))
        front_path.quadTo(self._ix(0.377), self._iy(0.564), self._ix(0.3895), self._iy(0.558))

        cx_f, cy_f = self._ix(0.377), self._iy(0.563)
        self._draw_radial_glow(p, cx_f, cy_f, iw * 0.042, QColor(255, 130, 0, 105))
        self._draw_radial_glow(p, cx_f, cy_f, iw * 0.020, QColor(255, 175, 20, 150))

        p.setBrush(Qt.BrushStyle.NoBrush)
        for col, width_frac in (
            (QColor(255, 115, 0, 55), 0.015),
            (QColor(255, 155, 0, 145), 0.0085),
            (QColor(255, 200, 50, 220), 0.0048),
            (QColor(255, 238, 155, 245), 0.0022),
        ):
            pen = QPen(col, max(1.2, iw * width_frac))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPath(front_path)

        # 2) Sidespejl LED-blink (u=0.614..0.629, v=0.3754..0.3728) — skjules hvis førerdør er åben
        if not self.door_fl:
            mir_path = QPainterPath()
            mir_path.moveTo(self._ix(0.6135), self._iy(0.3754))
            mir_path.lineTo(self._ix(0.6290), self._iy(0.3728))

            cx_m, cy_m = self._ix(0.621), self._iy(0.374)
            self._draw_radial_glow(p, cx_m, cy_m, iw * 0.024, QColor(255, 130, 0, 95))
            for col, width_frac in (
                (QColor(255, 120, 0, 65), 0.010),
                (QColor(255, 168, 10, 175), 0.0048),
                (QColor(255, 235, 140, 245), 0.0022),
            ):
                pen = QPen(col, max(1.0, iw * width_frac))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawPath(mir_path)

        # 3) Baglygte venstre blink — gul nederste sektion (u=0.7775..0.7798, v=0.3208..0.3289)
        rear_blink_pts = [
            (0.7774, 0.3235),
            (0.7792, 0.3206),
            (0.7802, 0.3248),
            (0.7792, 0.3292),
        ]
        rb_path = QPainterPath()
        rb_path.moveTo(self._ix(rear_blink_pts[0][0]), self._iy(rear_blink_pts[0][1]))
        for u, v in rear_blink_pts[1:]:
            rb_path.lineTo(self._ix(u), self._iy(v))
        rb_path.closeSubpath()

        cx_rb, cy_rb = self._ix(0.7790), self._iy(0.3248)
        self._draw_radial_glow(p, cx_rb, cy_rb, iw * 0.024, QColor(255, 145, 0, 110))
        self._draw_radial_glow(p, cx_rb, cy_rb, iw * 0.011, QColor(255, 200, 35, 165))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 215, 65, 235))
        p.drawPath(rb_path)

    def _draw_right_blinker(self, p: QPainter) -> None:
        iw = self.img_rect.width()
        # 1) Modsatte forlygtes nederste blink-hjørne på venstre side af snuden
        far_path = QPainterPath()
        far_path.moveTo(self._ix(0.219), self._iy(0.493))
        far_path.lineTo(self._ix(0.226), self._iy(0.483))

        cx_r, cy_r = self._ix(0.222), self._iy(0.488)
        self._draw_radial_glow(p, cx_r, cy_r, iw * 0.032, QColor(255, 130, 0, 110))
        self._draw_radial_glow(p, cx_r, cy_r, iw * 0.015, QColor(255, 180, 25, 155))

        p.setBrush(Qt.BrushStyle.NoBrush)
        for col, width_frac in (
            (QColor(255, 120, 0, 65), 0.012),
            (QColor(255, 165, 10, 170), 0.0060),
            (QColor(255, 236, 145, 240), 0.0026),
        ):
            pen = QPen(col, max(1.0, iw * width_frac))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPath(far_path)

        # 2) Højre sidespejl (passagerside ved forrudekanten) — blink-stribe + blød glød
        if not self.door_fr:
            mir_r = QPainterPath()
            mir_r.moveTo(self._ix(0.3575), self._iy(0.311))
            mir_r.quadTo(self._ix(0.3568), self._iy(0.3165), self._ix(0.3585), self._iy(0.322))

            cx_mr, cy_mr = self._ix(0.357), self._iy(0.316)
            self._draw_radial_glow(p, cx_mr, cy_mr, iw * 0.026, QColor(255, 130, 0, 105))
            self._draw_radial_glow(p, cx_mr, cy_mr, iw * 0.012, QColor(255, 185, 25, 150))
            for col, width_frac in (
                (QColor(255, 120, 0, 65), 0.009),
                (QColor(255, 170, 15, 175), 0.0044),
                (QColor(255, 238, 150, 240), 0.0020),
            ):
                pen = QPen(col, max(1.0, iw * width_frac))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawPath(mir_r)

    def _draw_wipers(self, p: QPainter) -> None:
        iw = self.img_rect.width()
        ih = self.img_rect.height()

        # Glidende 0..1..0 fejebevægelse (0 = hvile langs forrudekant, 1 = helt oppe langs A-stolpen)
        sweep = 0.5 - 0.5 * math.cos(self.wiper_phase)
        # Blød pause/bremse i yderstillingerne som rigtige viskere
        sweep_eased = sweep * sweep * (3.0 - 2.0 * sweep)

        # Forrude-klippemaske så visker-spor kun tegnes inde på selve glasset
        glass_pts = [
            (0.350, 0.358),
            (0.438, 0.226),
            (0.586, 0.250),
            (0.526, 0.416),
            (0.435, 0.402),
        ]
        glass_clip = QPainterPath()
        glass_clip.moveTo(self._ix(glass_pts[0][0]), self._iy(glass_pts[0][1]))
        for u, v in glass_pts[1:]:
            glass_clip.lineTo(self._ix(u), self._iy(v))
        glass_clip.closeSubpath()

        # Viskere defineret i 3/4 forrude-perspektiv (pivot, hvile-vektor, top-vektor, blad-interval)
        # 0 = passagerside (venstre i billedet), 1 = førerside (hovedvisker til højre)
        wipers = [
            {
                "pivot": (0.432, 0.394),
                "v_rest": (-0.074, -0.036),   # langs bunden af ruden ud mod venstre hjørne
                "v_up": (0.062, -0.136),      # op langs passagersidens A-stolpe
                "arm_end": 0.72,              # hvor viskerarmen møder bladet
                "blade_s": 0.52,              # inderste ende af viskerbladet
                "blade_e": 1.02,              # yderste spids af viskerbladet
            },
            {
                "pivot": (0.496, 0.412),
                "v_rest": (-0.114, -0.045),   # langs bunden af ruden mod midten
                "v_up": (0.068, -0.168),      # op langs førersidens A-stolpe
                "arm_end": 0.68,              # hvor viskerarmen møder bladet
                "blade_s": 0.36,              # inderste ende af viskerbladet
                "blade_e": 1.00,              # yderste spids af viskerbladet
            },
        ]

        def wiper_vec(wdef: dict, s: float) -> tuple[float, float]:
            ang = s * (math.pi * 0.5)
            c_a = math.cos(ang)
            s_a = math.sin(ang)
            du = c_a * wdef["v_rest"][0] + s_a * wdef["v_up"][0]
            dv = c_a * wdef["v_rest"][1] + s_a * wdef["v_up"][1]
            return du, dv

        # 1) Blødt, moderne feje-spor på forruden (klippet rent til glasset)
        moving_up = math.sin(self.wiper_phase) >= 0.0
        p.save()
        p.setClipPath(glass_clip)
        trail_span = 0.24
        trail_steps = 8
        for wdef in wipers:
            pu, pv = wdef["pivot"]
            for k in range(trail_steps):
                frac = (k + 1) / float(trail_steps)
                s0 = sweep_eased - trail_span * frac if moving_up else sweep_eased + trail_span * frac
                s1 = sweep_eased - trail_span * (k / float(trail_steps)) if moving_up else sweep_eased + trail_span * (k / float(trail_steps))
                s0 = max(0.0, min(1.0, s0))
                s1 = max(0.0, min(1.0, s1))
                if abs(s1 - s0) < 0.002:
                    continue
                du0, dv0 = wiper_vec(wdef, s0)
                du1, dv1 = wiper_vec(wdef, s1)
                bs, be = wdef["blade_s"], wdef["blade_e"]

                fan = QPainterPath()
                fan.moveTo(self._ix(pu + du0 * bs), self._iy(pv + dv0 * bs))
                fan.lineTo(self._ix(pu + du0 * be), self._iy(pv + dv0 * be))
                fan.lineTo(self._ix(pu + du1 * be), self._iy(pv + dv1 * be))
                fan.lineTo(self._ix(pu + du1 * bs), self._iy(pv + dv1 * bs))
                fan.closeSubpath()

                hc = self._uses_solid_car()
                alpha = int((16 if hc else 34) * ((1.0 - frac) ** (1.5 if hc else 1.4)))
                if alpha > 0:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(150, 165, 182, alpha) if hc else QColor(110, 228, 255, alpha))
                    p.drawPath(fan)
        p.restore()

        # 2) Selve viskerarmene + viskerbladene i 3/4 perspektiv
        hc = self._uses_solid_car()
        for wdef in wipers:
            pu, pv = wdef["pivot"]
            du, dv = wiper_vec(wdef, sweep_eased)

            px0, py0 = self._ix(pu), self._iy(pv)
            ax, ay = self._ix(pu + du * wdef["arm_end"]), self._iy(pv + dv * wdef["arm_end"])
            bx0, by0 = self._ix(pu + du * wdef["blade_s"]), self._iy(pv + dv * wdef["blade_s"])
            bx1, by1 = self._ix(pu + du * wdef["blade_e"]), self._iy(pv + dv * wdef["blade_e"])

            arm_bg = QPen(QColor(12, 14, 18, 245) if hc else QColor(18, 32, 54, 230), max(2.6, iw * 0.0042))
            arm_bg.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(arm_bg)
            p.drawLine(QPointF(px0, py0), QPointF(ax, ay))

            arm_hi = QPen(QColor(102, 114, 128, 175) if hc else QColor(135, 195, 235, 200), max(1.1, iw * 0.0016))
            arm_hi.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(arm_hi)
            p.drawLine(QPointF(px0, py0), QPointF(ax, ay))

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(118, 130, 144, 210) if hc else QColor(110, 210, 250, 210))
            p.drawEllipse(QPointF(px0, py0), max(2.0, iw * 0.0030), max(2.0, iw * 0.0030))

            blade_layers = (
                (
                    (QColor(10, 12, 16, 235), 0.0068),
                    (QColor(68, 76, 86, 235), 0.0038),
                    (QColor(152, 164, 180, 190), 0.0014),
                )
                if hc
                else (
                    (QColor(80, 225, 255, 65), 0.0085),
                    (QColor(145, 240, 255, 185), 0.0040),
                    (QColor(238, 252, 255, 245), 0.0019),
                )
            )
            for col, wfrac in blade_layers:
                bpen = QPen(col, max(1.2, iw * wfrac))
                bpen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(bpen)
                p.drawLine(QPointF(bx0, by0), QPointF(bx1, by1))

    def _draw_rear_taillight(self, p: QPainter) -> None:
        iw = self.img_rect.width()
        ih = self.img_rect.height()

        # Præcist opmålt rød baglygte-sektion (u=0.7695..0.7800, v=0.2984..0.3217)
        tail_pts = [
            (0.7695, 0.3065),
            (0.7760, 0.2984),
            (0.7785, 0.3050),
            (0.7798, 0.3125),
            (0.7792, 0.3185),
            (0.7765, 0.3215),
            (0.7725, 0.3145),
        ]
        tail_path = QPainterPath()
        tail_path.moveTo(self._ix(tail_pts[0][0]), self._iy(tail_pts[0][1]))
        for u, v in tail_pts[1:]:
            tail_path.lineTo(self._ix(u), self._iy(v))
        tail_path.closeSubpath()

        cx, cy = self._ix(0.7755), self._iy(0.3105)

        if self.brake_alpha > 0.01 or self.rfog_alpha > 0.01:
            # BREMSELYS / TÅGELYGTE BAG med blød fade
            if self.pos_alpha > 0.01:
                p.save()
                p.setOpacity(self.pos_alpha)
                self._draw_radial_glow(p, cx, cy, iw * 0.024, QColor(235, 18, 38, 72))
                p.restore()
            intensity = max(self.brake_alpha, self.rfog_alpha)
            p.save()
            p.setOpacity(intensity)
            if self.rfog_alpha > 0.01:
                p.save()
                p.setOpacity(self.rfog_alpha)
                self._draw_soft_beam(
                    p, self._ix(0.779), self._iy(0.314), -iw * 0.14, ih * 0.035,
                    ih * 0.008, ih * 0.055, QColor(255, 28, 45, 130),
                )
                p.restore()

            aura_r = iw * (0.052 if self.rfog_alpha > 0.5 else 0.044)
            aura_a = 150 if self.rfog_alpha > 0.5 else 130
            self._draw_radial_glow(p, cx, cy, aura_r, QColor(255, 18, 38, aura_a))
            self._draw_radial_glow(p, cx, cy, iw * 0.022, QColor(255, 65, 78, 185))

            lens_grad = QRadialGradient(QPointF(cx, cy), iw * 0.015)
            lens_grad.setColorAt(0.0, QColor(255, 175, 175, 245))
            lens_grad.setColorAt(0.45, QColor(255, 35, 50, 235))
            lens_grad.setColorAt(1.0, QColor(210, 12, 28, 175))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(lens_grad))
            p.drawPath(tail_path)

            self._draw_anamorphic_flare(p, cx, cy, iw * 0.032, QColor(255, 75, 85, 145))
            p.restore()
        elif self.pos_alpha > 0.01:
            # POSITIONSLYS (BAGLYS): elegant, afdæmpet rubinrød glød gradueret ud mod kanten
            p.save()
            p.setOpacity(self.pos_alpha)
            self._draw_radial_glow(p, cx, cy, iw * 0.024, QColor(235, 18, 38, 72))

            lens_grad = QRadialGradient(QPointF(cx, cy), iw * 0.014)
            lens_grad.setColorAt(0.0, QColor(255, 65, 75, 195))
            lens_grad.setColorAt(0.55, QColor(220, 18, 35, 165))
            lens_grad.setColorAt(1.0, QColor(150, 8, 22, 85))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(lens_grad))
            p.drawPath(tail_path)
            p.restore()

    def _draw_brake_and_epb_glow(self, p: QPainter) -> None:
        iw = self.img_rect.width()
        # Subtil bremsekaliber/håndbremse-glød ved for- og baghjul
        if self.brake_alpha > 0.01:
            p.save()
            p.setOpacity(self.brake_alpha)
            self._draw_radial_glow(p, self._ix(0.515), self._iy(0.680), iw * 0.028, QColor(255, 35, 55, 135))
            p.restore()
        rear_a = 1.0 if (self.epb_on or self.epb_state == 3) else self.brake_alpha
        if rear_a > 0.01:
            p.save()
            p.setOpacity(rear_a)
            self._draw_radial_glow(p, self._ix(0.750), self._iy(0.515), iw * 0.026, QColor(255, 35, 55, 145))
            p.restore()

    def _draw_side_hud_cards(self, p: QPainter, w: float, h: float, flash_on: bool) -> None:
        card_w = w * 0.235
        card_h = h * 0.175
        margin_x = w * 0.012
        y0, y1, y2, y3 = h * 0.04, h * 0.245, h * 0.565, h * 0.77

        # === VENSTRE SIDE ===
        open_count = sum(
            [self.door_fl, self.door_fr, self.door_rl, self.door_rr, self.trunk_open, self.hood_open]
        )
        any_open = open_count > 0
        if open_count == 6:
            door_summary = "ALLE ÅBNE!"
        elif self.hood_open and open_count > 1:
            door_summary = f"HJELM + {open_count - 1} DØR!"
        elif self.hood_open:
            door_summary = "HJELM ÅBEN!"
        elif open_count > 1:
            door_summary = f"{open_count} ÅBNE!"
        elif self.door_fl:
            door_summary = "FØRERDØR ÅBEN!"
        elif self.door_fr:
            door_summary = "PASSAGERDØR!"
        elif self.door_rl:
            door_summary = "BAGDØR V. ÅBEN!"
        elif self.door_rr:
            door_summary = "BAGDØR H. ÅBEN!"
        elif self.trunk_open:
            door_summary = "BAGKLAP ÅBEN!"
        else:
            door_summary = "LUKKET"

        self._draw_hud_card(p, margin_x, y0, card_w, card_h, True, "DØRE / HJELM",
                            door_summary, self.COL_RED if any_open else self.COL_GREEN, 0.0, False)

        bl_col = self.COL_AMBER if (self.blink_left and flash_on) else (self.COL_AMBER_DIM if self.blink_left else self.COL_IDLE)
        self._draw_hud_card(p, margin_x, y1, card_w, card_h, True, "BLINK VENSTRE",
                            "◀ AKTIV" if self.blink_left else "SLUKKET", bl_col, 0.0, False)

        br_col = self.COL_AMBER if (self.blink_right and flash_on) else (self.COL_AMBER_DIM if self.blink_right else self.COL_IDLE)
        self._draw_hud_card(p, margin_x, y2, card_w, card_h, True, "BLINK HØJRE",
                            "AKTIV ▶" if self.blink_right else "SLUKKET", br_col, 0.0, False)

        self._draw_hud_card(p, margin_x, y3, card_w, card_h, True, "KOBLING",
                            f"{self.clutch_pct} %",
                            self.COL_YELLOW if self.clutch_pct > 10 else self.COL_CYAN,
                            self.clutch_pct / 100.0, True)

        # === HØJRE SIDE ===
        rx = w - margin_x - card_w
        if self.light_mode == 1:
            lgt_txt, lgt_col = "PARKERING", self.COL_PARK
        elif self.light_mode == 2:
            lgt_txt, lgt_col = "NÆRLYS", self.COL_CYAN
        elif self.light_mode == 3:
            lgt_txt, lgt_col = "FJERNLYS", self.COL_HIGHBEAM
        else:
            lgt_txt, lgt_col = "SLUKKET", self.COL_IDLE

        if self.fog_front and self.fog_rear:
            lgt_txt += " +TÅGE F/B"
            if lgt_col == self.COL_IDLE:
                lgt_col = self.COL_YELLOW
        elif self.fog_front:
            lgt_txt += " +TÅGE F"
            if lgt_col == self.COL_IDLE:
                lgt_col = self.COL_YELLOW
        elif self.fog_rear:
            lgt_txt += " +TÅGE B"
            if lgt_col == self.COL_IDLE:
                lgt_col = self.COL_RED

        self._draw_hud_card(p, rx, y0, card_w, card_h, False, "LYS", lgt_txt, lgt_col, 0.0, False)

        wip_txt = {1: "AUTO", 2: "LAV", 3: "HØJ"}.get(self.wiper_mode, "SLUKKET")
        self._draw_hud_card(p, rx, y1, card_w, card_h, False, "VISKER", wip_txt,
                            self.COL_GREEN if self.wiper_mode > 0 else self.COL_IDLE, 0.0, False)

        brk_frac = min(1.0, max(0.12, self.brake_rel / 180.0)) if self.brake_on else 0.0
        self._draw_hud_card(p, rx, y2, card_w, card_h, False, "BREMSE",
                            f"AKTIV ({self.brake_rel})" if self.brake_on else "SLUPPET",
                            self.COL_RED if self.brake_on else self.COL_IDLE, brk_frac, True)

        if self.epb_state == 1:
            epb_txt, epb_col = "TRÆKKER...", self.COL_YELLOW
        elif self.epb_state == 2:
            epb_txt, epb_col = "SLIPPER...", self.COL_YELLOW
        elif self.epb_on or self.epb_state == 3:
            epb_txt, epb_col = "TRUKKET", self.COL_RED
        else:
            epb_txt, epb_col = "SLUPPET", self.COL_GREEN
        self._draw_hud_card(p, rx, y3, card_w, card_h, False, "HÅNDBREMSE", epb_txt, epb_col, 0.0, False)

    def _draw_hud_card(
        self, p: QPainter, x: float, y: float, w: float, h: float,
        align_left: bool, title: str, value: str, accent: QColor,
        bar_frac: float, show_bar: bool,
    ) -> None:
        r, g, b = accent.red(), accent.green(), accent.blue()
        grad = QLinearGradient(x, y, x + w, y)
        if align_left:
            grad.setColorAt(0.0, QColor(r, g, b, 110))
            grad.setColorAt(1.0, QColor(r, g, b, 15))
        else:
            grad.setColorAt(0.0, QColor(r, g, b, 15))
            grad.setColorAt(1.0, QColor(r, g, b, 110))

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawRect(QRectF(x, y, w, h))

        bar_w = 5.0
        p.setBrush(accent)
        if align_left:
            p.drawRect(QRectF(x, y, bar_w, h))
        else:
            p.drawRect(QRectF(x + w - bar_w, y, bar_w, h))

        pad = 12.0
        align = Qt.AlignmentFlag.AlignLeft if align_left else Qt.AlignmentFlag.AlignRight
        text_x = x + bar_w + pad if align_left else x + pad
        text_w = w - bar_w - pad * 2.0

        sub_font = QFont("Sans Serif")
        sub_font.setBold(True)
        sub_font.setPixelSize(int(max(12.0, h * 0.24)))
        p.setFont(sub_font)
        p.setPen(self.COL_SUB_TEXT)
        p.drawText(QRectF(text_x, y + 2, text_w, h * 0.42),
                   align | Qt.AlignmentFlag.AlignVCenter, title)

        val_font = QFont("Sans Serif")
        val_font.setBold(True)
        val_size = max(14.0, h * 0.34)
        val_font.setPixelSize(int(val_size))
        fm = QFontMetricsF(val_font)
        if fm.horizontalAdvance(value) > (w - bar_w - pad * 1.6):
            val_font.setPixelSize(int(val_size * 0.78))
        p.setFont(val_font)
        p.setPen(self.COL_IDLE_TEXT if accent == self.COL_IDLE else accent)
        val_top = y + h * (0.36 if show_bar else 0.40)
        val_h = h * (0.44 if show_bar else 0.50)
        p.drawText(QRectF(text_x, val_top, text_w, val_h),
                   align | Qt.AlignmentFlag.AlignVCenter, value)

        if show_bar:
            bx = x + bar_w + 10.0
            bw = w - bar_w - 20.0
            by = y + h - 9.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 70))
            p.drawRoundedRect(QRectF(bx, by, bw, 4.0), 2.0, 2.0)
            if bar_frac > 0.0:
                p.setBrush(accent)
                fw = bw * min(1.0, bar_frac)
                if align_left:
                    p.drawRoundedRect(QRectF(bx, by, fw, 4.0), 2.0, 2.0)
                else:
                    p.drawRoundedRect(QRectF(bx + bw - fw, by, fw, 4.0), 2.0, 2.0)

    def _draw_top_center_climate_bar(self, p: QPainter, w: float, h: float) -> None:
        if not self.has_climate and self.seat_heat_l == 0 and self.seat_heat_r == 0:
            return

        left, right = w * 0.258, w * 0.742
        top, bottom = h * 0.015, h * 0.112
        rect = QRectF(left, top, right - left, bottom - top)

        p.setBrush(self.COL_PILL_BG)
        p.setPen(QPen(self.COL_PILL_BORDER, 1.5))
        p.drawRoundedRect(rect, 8.0, 8.0)

        text_size = max(12.0, (bottom - top) * 0.44)
        font = QFont("Sans Serif")
        font.setBold(True)
        font.setPixelSize(int(text_size))
        p.setFont(font)

        if self.seat_heat_l > 0:
            p.setPen(self.COL_HEAT_HI if self.seat_heat_l == 2 else self.COL_HEAT_LO)
            p.drawText(QRectF(left + 8, top, 100, bottom - top),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       "SÆDE V:HI" if self.seat_heat_l == 2 else "SÆDE V:LO")

        if self.seat_heat_r > 0:
            p.setPen(self.COL_HEAT_HI if self.seat_heat_r == 2 else self.COL_HEAT_LO)
            p.drawText(QRectF(right - 88, top, 80, bottom - top),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       "H:HI" if self.seat_heat_r == 2 else "H:LO")

        if not self.has_climate:
            clim_txt = "SÆDEVARME AKTIV"
        elif self.clim_fan == 0:
            clim_txt = "KLIMA: OFF  •  ELBAGRUDE" if self.clim_rear_def else "KLIMA: OFF"
        else:
            t_l = f"{self.clim_temp_l10 / 10.0:.1f}°"
            t_r = f"{self.clim_temp_r10 / 10.0:.1f}°"
            parts = [t_l]
            if not self.clim_sync and self.clim_temp_r10 != self.clim_temp_l10:
                parts.append(f" / {t_r}")
            parts.append(f"  •  BL:{self.clim_fan}")
            if self.clim_mode == 0xF0:
                parts.append("  DEFROST")
            elif self.clim_ac == 0x80:
                parts.append("  AUTO")
            elif self.clim_ac == 0x20:
                parts.append("  A/C")
            if self.clim_recirc:
                parts.append("  REC")
            if self.clim_rear_def:
                parts.append("  BAGR.")
            clim_txt = "".join(parts)

        max_center_w = (right - left) - (140.0 if (self.seat_heat_l > 0 or self.seat_heat_r > 0) else 16.0)
        fm = QFontMetricsF(font)
        if fm.horizontalAdvance(clim_txt) > max_center_w:
            font.setPixelSize(int(text_size * 0.84))
            p.setFont(font)

        p.setPen(self.COL_CYAN if self.clim_fan > 0 else self.COL_IDLE_TEXT)
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, clim_txt)

    def _draw_bottom_center_info_bar(self, p: QPainter, w: float, h: float) -> None:
        if self.odo_km <= 0 and self.trip_a10 <= 0 and not self.reverse_on:
            return

        left, right = w * 0.258, w * 0.742
        top, bottom = h * 0.892, h * 0.980
        rect = QRectF(left, top, right - left, bottom - top)

        p.setBrush(QColor(0x3B, 0x10, 0x18, 0xCC) if self.reverse_on else self.COL_PILL_BG)
        p.setPen(QPen(self.COL_RED if self.reverse_on else self.COL_PILL_BORDER, 1.5))
        p.drawRoundedRect(rect, 8.0, 8.0)

        parts = []
        if self.reverse_on:
            parts.append("◀ BAKGEAR")
        if self.odo_km > 0:
            parts.append(f"{format_km_with_dots(self.odo_km)} km")
        if self.trip_a10 > 0:
            parts.append(f"Trip A: {self.trip_a10 / 10.0:.1f} km")

        text_size = max(12.0, (bottom - top) * 0.48)
        font = QFont("Sans Serif")
        font.setBold(True)
        font.setPixelSize(int(text_size))
        p.setFont(font)
        p.setPen(self.COL_RED if self.reverse_on else self.COL_SUB_TEXT)
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, "   •   ".join(parts))


# ==============================================================================
# Honda Connect 800x480 Hovedskærm (1:1 activity_main.xml + MainActivity.java)
# ==============================================================================

class HondaConnectScreen(QMainWindow):
    uds_command_requested = pyqtSignal(str)
    closed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Honda Connect 800×480 — HR-V Dash 1:1 Demo")
        self.setFixedSize(800, 480)

        # Tilstand (identisk med MainActivity.java)
        self.main_slots = [0, 1, 2]  # RPM, Temp, Volt
        self.trip_distance_km = 0.0
        self.trip_fuel_liters = 0.0
        self.bcan_trip_a_km = 0.0
        self.bcan_odo_km = 0
        self.bcan_range_km = -1
        self.bcan_trip_avg_kml = 0.0
        self.bcan_drive_avg_kml = 0.0
        self.bcan_prev_avg_kml = 0.0
        self.fuel_correction_pct = 0.0
        self.last_trip_calc_t = 0.0
        self.last_history_t = 0.0
        self.last_inst_str = "---"
        self.last_avg_str = "---"
        self.last_inst_val = 0.0
        self.last_avg_val = 0.0
        self.last_fuel_lph = 0.0
        self.last_speed_kmh = 0.0
        self.fuel_history: deque[float] = deque(maxlen=60)

        self.history: list[deque[float]] = [deque(maxlen=300) for _ in range(16)]
        self.active_graph_sensor = -1
        self.graph_window_sec = 60
        self.last_tab_before_graph = 1
        self.current_tab = 0
        self.last_fcan_t = 0.0
        self.scan_report_lines: list[str] = []
        self.obd_fault_count = 0
        self.app_theme = "black_solid"
        self.data_source = "esp32"  # "esp32" eller "internal_can"
        self.auto_start_enabled = True
        self.app_language = AppLocale.LANG_AUTO
        self.dist_unit = AppLocale.DIST_AUTO
        self.fuel_unit = AppLocale.FUEL_AUTO
        AppLocale.set_language(self.app_language)
        AppLocale.set_distance_unit_setting(self.dist_unit)
        AppLocale.set_fuel_unit_setting(self.fuel_unit)
        self.tab_before_settings = 0
        self.obd_pill_states: dict[str, str] = {a: "idle" for a in MODULE_ADDRS}
        self._last_dtc_text_color = "#E4ECF4"

        self._build_ui()
        self.set_app_theme("black_solid")
        self._apply_locale_and_units_ui()
        self.select_tab(0)  # Standard-fane ved opstart: BIL STATUS (fane 0)

    def _build_ui(self) -> None:
        self.root_widget = QWidget()
        self.root_widget.setStyleSheet("background-color: #050608;")
        self.setCentralWidget(self.root_widget)

        main_layout = QVBoxLayout(self.root_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- TOPBJÆLKE (3 faner: BIL STATUS, SENSORER, FORBRUG) ---
        self.top_bar = QWidget()
        self.top_bar.setStyleSheet("background-color: #06070A;")
        tab_row = QHBoxLayout(self.top_bar)
        tab_row.setContentsMargins(8, 0, 8, 0)
        tab_row.setSpacing(0)

        self.tab_buttons: list[QPushButton] = []
        for idx, title in enumerate(["BIL STATUS", "SENSORER", "FORBRUG"]):
            btn = QPushButton(title)
            btn.setFixedHeight(38)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, i=idx: self.select_tab(i))
            self.tab_buttons.append(btn)
            tab_row.addWidget(btn, 1)
        main_layout.addWidget(self.top_bar)

        # --- SIDER (Stack: 0=Bil Status, 1=Sensorer, 2=Forbrug, 3=OBD Fejl, 4=Live-Graf, 5=Indstillinger) ---
        self.pages = QStackedWidget()
        main_layout.addWidget(self.pages, 1)

        self.pages.addWidget(self._build_page_car())
        self.pages.addWidget(self._build_page_all())
        self.pages.addWidget(self._build_page_trip())
        self.pages.addWidget(self._build_page_dtc())
        self.pages.addWidget(self._build_page_graph())
        self.pages.addWidget(self._build_page_settings())

        # Synkronisér hele appens tema når bilen dobbeltklikkes på BIL STATUS
        self.car_status_view.theme_changed.connect(self.set_app_theme)

        # --- KUN-VED-FEJL CAN-INDIKATORER (flydende i nederste højre hjørne) ---
        self.bus_err_overlay = QWidget(self.root_widget)
        self.bus_err_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.bus_err_overlay.setStyleSheet("background: transparent;")
        err_row = QHBoxLayout(self.bus_err_overlay)
        err_row.setContentsMargins(0, 0, 0, 0)
        err_row.setSpacing(6)

        badge_qss = """
            QLabel {
                background-color: rgba(48, 10, 16, 230);
                border: 1.5px solid #FF4444;
                border-radius: 6px;
                color: #FF6B6B;
                font-size: 13px;
                font-weight: bold;
                padding: 3px 9px;
            }
        """
        self.lbl_fcan_err = QLabel("⚠ F-CAN")
        self.lbl_fcan_err.setStyleSheet(badge_qss)
        self.lbl_fcan_err.hide()

        self.lbl_bcan_err = QLabel("⚠ B-CAN")
        self.lbl_bcan_err.setStyleSheet(badge_qss)
        self.lbl_bcan_err.hide()

        err_row.addWidget(self.lbl_fcan_err)
        err_row.addWidget(self.lbl_bcan_err)
        self.bus_err_overlay.hide()

    def _position_bus_err_overlay(self) -> None:
        if not hasattr(self, "bus_err_overlay") or not self.bus_err_overlay.isVisible():
            return
        self.bus_err_overlay.adjustSize()
        ow = self.bus_err_overlay.width()
        oh = self.bus_err_overlay.height()
        self.bus_err_overlay.move(self.width() - ow - 12, self.height() - oh - 10)
        self.bus_err_overlay.raise_()

    def set_bus_errors(self, fcan_err: bool, bcan_err: bool) -> None:
        self.lbl_fcan_err.setVisible(bool(fcan_err))
        self.lbl_bcan_err.setVisible(bool(bcan_err))
        any_err = bool(fcan_err or bcan_err)
        self.bus_err_overlay.setVisible(any_err)
        if any_err:
            self._position_bus_err_overlay()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_bus_err_overlay()

    def _build_page_all(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.sclass_sensors_view = SClassSensorsWidget()
        self.sclass_sensors_view.sensor_clicked.connect(lambda idx: self.open_graph(idx, 1))
        self.sclass_sensors_view.obd_clicked.connect(self.open_obd_page)
        v.addWidget(self.sclass_sensors_view)
        return page

    def _build_page_graph(self) -> QWidget:
        self.page_graph = QWidget()
        self.page_graph.setStyleSheet("background-color: #02050B;")
        v = QVBoxLayout(self.page_graph)
        v.setContentsMargins(12, 8, 12, 6)
        v.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)

        self.tv_graph_title = QLabel("SENSOR: ---")
        self.tv_graph_title.setStyleSheet(
            "color: #F2F8FF; font-size: 14px; font-weight: bold; background: transparent; letter-spacing: 0.4px;"
        )
        top.addWidget(self.tv_graph_title, 1)

        self.btn_win_1m = QPushButton("1 MIN")
        self.btn_win_1m.setFixedSize(72, 34)
        self.btn_win_1m.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_win_1m.clicked.connect(lambda: self._set_graph_window(60))
        top.addWidget(self.btn_win_1m)

        self.btn_win_5m = QPushButton("5 MIN")
        self.btn_win_5m.setFixedSize(72, 34)
        self.btn_win_5m.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_win_5m.clicked.connect(lambda: self._set_graph_window(300))
        top.addWidget(self.btn_win_5m)

        self.btn_graph_back = QPushButton("‹ TILBAGE")
        self.btn_graph_back.setFixedSize(92, 34)
        self.btn_graph_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_graph_back.clicked.connect(self.press_back_button)
        top.addWidget(self.btn_graph_back)

        v.addLayout(top)

        self.sensor_graph = SensorGraphWidget()
        v.addWidget(self.sensor_graph, 1)
        self._update_graph_window_buttons()
        return self.page_graph

    def _build_page_trip(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.sclass_fuel_view = SClassFuelWidget()
        self.sclass_fuel_view.reset_clicked.connect(self._reset_trip)
        self.sclass_fuel_view.correction_clicked.connect(self._show_fuel_correction_dialog)
        v.addWidget(self.sclass_fuel_view)
        return page

    def _build_page_dtc(self) -> QWidget:
        self.page_dtc = QWidget()
        self.page_dtc.setStyleSheet("background-color: #02050B;")
        v = QVBoxLayout(self.page_dtc)
        v.setContentsMargins(12, 8, 12, 10)
        v.setSpacing(8)

        # Header med titel + Tilbage-knap til SENSORER
        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        self.lbl_dtc_title = QLabel("OBD · SYSTEMDIAGNOSE")
        self.lbl_dtc_sub = QLabel("7 HONDA-MODULER · UDS")
        hdr.addWidget(self.lbl_dtc_title)
        hdr.addWidget(self.lbl_dtc_sub)
        hdr.addStretch(1)

        self.btn_dtc_back = QPushButton("‹ TILBAGE")
        self.btn_dtc_back.setFixedSize(96, 32)
        self.btn_dtc_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dtc_back.clicked.connect(self.press_back_button)
        hdr.addWidget(self.btn_dtc_back)
        v.addLayout(hdr)

        # Knap-række
        top = QHBoxLayout()
        top.setSpacing(8)

        self.sp_module = QComboBox()
        self.sp_module.addItems(MODULE_NAMES)
        self.sp_module.setFixedHeight(38)
        top.addWidget(self.sp_module, 15)

        self.btn_dtc_read = QPushButton("LÆS MODUL")
        self.btn_dtc_read.setFixedHeight(38)
        self.btn_dtc_read.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dtc_read.clicked.connect(self._on_read_dtc_clicked)
        top.addWidget(self.btn_dtc_read, 8)

        self.btn_dtc_clear = QPushButton("SLET FEJL")
        self.btn_dtc_clear.setFixedHeight(38)
        self.btn_dtc_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dtc_clear.clicked.connect(self._on_clear_dtc_clicked)
        top.addWidget(self.btn_dtc_clear, 7)

        self.btn_dtc_scan_all = QPushButton("SCAN ALLE 7")
        self.btn_dtc_scan_all.setFixedHeight(38)
        self.btn_dtc_scan_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dtc_scan_all.clicked.connect(self._on_scan_all_clicked)
        top.addWidget(self.btn_dtc_scan_all, 9)
        v.addLayout(top)

        # 7 modul-status pills (ECM, ABS, EPS, SRS, GAUGE, EPB, RADAR)
        pill_row = QHBoxLayout()
        pill_row.setSpacing(6)
        self.obd_module_pills: dict[str, QLabel] = {}
        short_names = ["ECM", "ABS", "EPS", "SRS", "GAUGE", "EPB", "RADAR"]
        for addr, short in zip(MODULE_ADDRS, short_names):
            pill = QLabel(f"{short}\n—")
            pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pill.setFixedHeight(38)
            self.obd_module_pills[addr] = pill
            pill_row.addWidget(pill, 1)
        self._reset_obd_module_pills()
        v.addLayout(pill_row)

        # Status-linje + 5px progress-bar
        prog_row = QHBoxLayout()
        prog_row.setSpacing(10)
        self.tv_scan_progress = QLabel("KLAR TIL SCANNING")
        prog_row.addWidget(self.tv_scan_progress)
        prog_row.addStretch(1)
        v.addLayout(prog_row)

        self.pb_scan = QProgressBar()
        self.pb_scan.setFixedHeight(5)
        self.pb_scan.setTextVisible(False)
        self.pb_scan.setRange(0, 7)
        self.pb_scan.setValue(0)
        v.addWidget(self.pb_scan)

        # Diagnose-konsol
        self.txt_dtc = QTextEdit()
        self.txt_dtc.setReadOnly(True)
        self.txt_dtc.setText("Vælg et modul eller tryk 'SCAN ALLE 7' for fuld systemdiagnose.")
        self._style_dtc_console("#C7DCF8")
        v.addWidget(self.txt_dtc, 1)

        return self.page_dtc

    def _style_dtc_console(self, text_color: str) -> None:
        self._last_dtc_text_color = text_color
        if self.app_theme == "lcars":
            col = "#FFE6B8" if text_color in ("#C7DCF8", "#E6D8BC", "#DCEEFF") else text_color
            self.txt_dtc.setStyleSheet(f"""
                QTextEdit {{
                    background-color: #070709;
                    border: 2px solid #FF9900;
                    border-radius: 10px;
                    color: {col};
                    font-family: "DejaVu Sans Mono", "DejaVu Sans", monospace;
                    font-size: 13px;
                    padding: 10px 12px;
                }}
            """)
        elif self.app_theme == "black_solid":
            col = "#E4ECF4" if text_color in ("#C7DCF8", "#E6D8BC", "#DCEEFF") else text_color
            self.txt_dtc.setStyleSheet(f"""
                QTextEdit {{
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #101318, stop:1 #07090C);
                    border: 1px solid rgba(168, 182, 198, 72);
                    border-radius: 5px;
                    color: {col};
                    font-family: "DejaVu Sans Mono", "DejaVu Sans", monospace;
                    font-size: 13px;
                    padding: 10px 12px;
                }}
            """)
        else:
            self.txt_dtc.setStyleSheet(f"""
                QTextEdit {{
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0A1324, stop:1 #050913);
                    border: 1px solid rgba(88, 142, 216, 55);
                    border-radius: 9px;
                    color: {text_color};
                    font-size: 14px;
                    padding: 10px 12px;
                }}
            """)

    def _set_obd_pill_state(self, addr: str, state: str) -> None:
        addr = addr.upper()
        self.obd_pill_states[addr] = state
        pill = self.obd_module_pills.get(addr)
        if not pill:
            return
        hc = (self.app_theme == "black_solid")
        lc = (self.app_theme == "lcars")
        short_names = {"10": "ECM", "29": "ABS", "30": "EPS", "53": "SRS", "60": "GAUGE", "B1": "EPB", "B4": "RADAR"}
        short = short_names.get(addr, addr)
        fam = 'font-family: "DejaVu Sans", sans-serif; letter-spacing: 0.8px;' if (hc or lc) else ""
        if state == "ok":
            pill.setText(f"{short}\nOK")
            if lc:
                pill.setStyleSheet(f"QLabel {{ background-color: #6CE68A; border-radius: 12px; color: #000000; {fam} font-size: 10px; font-weight: bold; }}")
            elif hc:
                pill.setStyleSheet(f"""
                    QLabel {{
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0C1F1A, stop:1 #07120F);
                        border: 1px solid rgba(58, 212, 159, 150);
                        border-radius: 4px;
                        color: #4CE8B2;
                        {fam} font-size: 10px; font-weight: bold;
                    }}
                """)
            else:
                pill.setStyleSheet("""
                    QLabel {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0A2422, stop:1 #061414);
                        border: 1px solid rgba(60, 230, 181, 120);
                        border-radius: 7px;
                        color: #4BF0C0;
                        font-size: 10px; font-weight: bold;
                    }
                """)
        elif state == "fault":
            pill.setText(f"{short}\nFEJL")
            if lc:
                pill.setStyleSheet(f"QLabel {{ background-color: #FF3848; border-radius: 12px; color: #FFFFFF; {fam} font-size: 10px; font-weight: bold; }}")
            else:
                pill.setStyleSheet(f"""
                    QLabel {{
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2B0B11, stop:1 #140508);
                        border: 1px solid rgba(255, 42, 60, 185);
                        border-radius: 4px;
                        color: #FF6B78;
                        {fam} font-size: 10px; font-weight: bold;
                    }}
                """)
        elif state == "warn":
            pill.setText(f"{short}\n--")
            if lc:
                pill.setStyleSheet(f"QLabel {{ background-color: #F5B23B; border-radius: 12px; color: #000000; {fam} font-size: 10px; font-weight: bold; }}")
            else:
                pill.setStyleSheet(f"""
                    QLabel {{
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #261B0A, stop:1 #120D05);
                        border: 1px solid rgba(245, 166, 35, 145);
                        border-radius: 4px;
                        color: #F7BE59;
                        {fam} font-size: 10px; font-weight: bold;
                    }}
                """)
        else:
            pill.setText(f"{short}\n—")
            if lc:
                pill.setStyleSheet(f"QLabel {{ background-color: #12100C; border: 2px solid #9999FF; border-radius: 12px; color: #FFCC66; {fam} font-size: 10px; font-weight: bold; }}")
            elif hc:
                pill.setStyleSheet(f"""
                    QLabel {{
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #14181F, stop:1 #0A0D11);
                        border: 1px solid rgba(168, 182, 198, 68);
                        border-radius: 4px;
                        color: #8E9BAC;
                        {fam} font-size: 10px; font-weight: bold;
                    }}
                """)
            else:
                pill.setStyleSheet("""
                    QLabel {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0A1324, stop:1 #050913);
                        border: 1px solid rgba(88, 142, 216, 48);
                        border-radius: 7px;
                        color: #6E8AB2;
                        font-size: 10px; font-weight: bold;
                    }
                """)

    def _reset_obd_module_pills(self) -> None:
        for addr in MODULE_ADDRS:
            self._set_obd_pill_state(addr, "idle")

    def set_app_theme(self, theme: str) -> None:
        """Skifter hele appens design mellem 'black_solid', 'lcars', 'xmas' og 'xray'."""
        if theme == "xray":
            nxt = "xray"
        elif theme == "lcars":
            nxt = "lcars"
        elif theme == "xmas":
            nxt = "xmas"
        else:
            nxt = "black_solid"
        self.app_theme = nxt
        hc = (nxt == "black_solid")
        lc = (nxt == "lcars")
        xm = (nxt == "xmas")

        # Opdater alle custom-widgets
        self.car_status_view.set_theme(nxt)
        self.sclass_sensors_view.set_theme(nxt)
        self.sclass_fuel_view.set_theme(nxt)
        self.sensor_graph.set_theme(nxt)

        # Rod- og topbjælke
        self.root_widget.setStyleSheet("background-color: #030812;" if xm else ("background-color: #000000;" if lc else ("background-color: #050608;" if hc else "background-color: #02050B;")))
        self.top_bar.setStyleSheet("background-color: #06101E;" if xm else ("background-color: #000000;" if lc else ("background-color: #06070A;" if hc else "background-color: #050913;")))
        self._refresh_tab_styles()

        # Live-Graf header
        self.page_graph.setStyleSheet("background-color: #030812;" if xm else ("background-color: #000000;" if lc else ("background-color: #050608;" if hc else "background-color: #02050B;")))
        if xm:
            self.tv_graph_title.setStyleSheet(
                'color: #FFD166; font-family: "DejaVu Sans", sans-serif; font-size: 13px; font-weight: bold; background: transparent;'
            )
            self.btn_graph_back.setStyleSheet("""
                QPushButton {
                    background-color: #D92638; border: 2px solid #FFD166; border-radius: 9px; color: #F4FAFF;
                    font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold;
                }
                QPushButton:hover { background-color: #FF384A; }
            """)
        elif lc:
            self.tv_graph_title.setStyleSheet(
                'color: #FFCC66; font-family: "DejaVu Sans", sans-serif; font-size: 13px; font-weight: bold; background: transparent; letter-spacing: 1.2px;'
            )
            self.btn_graph_back.setStyleSheet("""
                QPushButton {
                    background-color: #FF9900;
                    border: none;
                    border-radius: 14px;
                    color: #000000;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.2px;
                }
                QPushButton:hover { background-color: #FFCC66; }
            """)
        elif hc:
            self.tv_graph_title.setStyleSheet(
                'color: #F4F8FC; font-family: "DejaVu Sans", sans-serif; font-size: 13px; font-weight: bold; background: transparent; letter-spacing: 1.2px;'
            )
            self.btn_graph_back.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1B2028, stop:1 #0D1015);
                    border: 1px solid rgba(196, 208, 224, 120);
                    border-radius: 4px;
                    color: #E8EFF6;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.2px;
                }
                QPushButton:hover { border: 1px solid #FFFFFF; color: #FFFFFF; }
            """)
        else:
            self.tv_graph_title.setStyleSheet(
                "color: #F2F8FF; font-size: 14px; font-weight: bold; background: transparent; letter-spacing: 0.4px;"
            )
            self.btn_graph_back.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0C1628, stop:1 #060B16);
                    border: 1px solid rgba(90, 146, 224, 90);
                    border-radius: 7px;
                    color: #D8EAFF;
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 0.8px;
                }
                QPushButton:hover { border: 1px solid #48D6FF; color: #FFFFFF; }
            """)
        self._update_graph_window_buttons()

        # OBD Fejl-side
        self.page_dtc.setStyleSheet("background-color: #000000;" if lc else ("background-color: #050608;" if hc else "background-color: #02050B;"))
        if lc:
            self.lbl_dtc_title.setStyleSheet(
                'color: #FF9900; font-family: "DejaVu Sans", sans-serif; font-size: 14px; font-weight: bold; letter-spacing: 2.0px; background: transparent;'
            )
            self.lbl_dtc_sub.setStyleSheet(
                'color: #FFCC66; font-family: "DejaVu Sans", sans-serif; font-size: 10px; font-weight: bold; letter-spacing: 1.4px; background: transparent;'
            )
            self.btn_dtc_back.setStyleSheet("""
                QPushButton {
                    background-color: #9999FF; border: none; border-radius: 14px; color: #000000;
                    font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; letter-spacing: 1.1px;
                }
                QPushButton:hover { background-color: #CCCCFF; }
            """)
            self.sp_module.setStyleSheet("""
                QComboBox {
                    background-color: #070709; border: 2px solid #F5B23B; border-radius: 10px; color: #FFE6B8;
                    font-family: "DejaVu Sans", sans-serif; font-size: 12px; font-weight: bold; padding: 0 12px;
                }
                QComboBox::drop-down { border: none; width: 24px; }
                QComboBox QAbstractItemView {
                    background-color: #070709; border: 1px solid #FF9900; color: #FFE6B8; selection-background-color: #FF9900; selection-color: #000000;
                }
            """)
            self.btn_dtc_read.setStyleSheet("""
                QPushButton {
                    background-color: #FFCC66; border: none; border-radius: 14px; color: #000000;
                    font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; letter-spacing: 1.0px; padding: 0 10px;
                }
                QPushButton:hover { background-color: #FFE6A0; }
            """)
            self.btn_dtc_clear.setStyleSheet("""
                QPushButton {
                    background-color: #B04136; border: none; border-radius: 14px; color: #FFFFFF;
                    font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; letter-spacing: 1.0px; padding: 0 10px;
                }
                QPushButton:hover { background-color: #FF3848; }
            """)
            self.btn_dtc_scan_all.setStyleSheet("""
                QPushButton {
                    background-color: #FF9900; border: none; border-radius: 14px; color: #000000;
                    font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; letter-spacing: 1.2px; padding: 0 12px;
                }
                QPushButton:hover { background-color: #FFB84D; }
            """)
            self.tv_scan_progress.setStyleSheet(
                'color: #FFCC66; font-family: "DejaVu Sans", sans-serif; font-size: 10px; font-weight: bold; letter-spacing: 1.3px; background: transparent;'
            )
            self.pb_scan.setStyleSheet("""
                QProgressBar { background-color: #282014; border: none; border-radius: 3px; }
                QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #FF9900, stop:1 #FFCC66); border-radius: 3px; }
            """)
        elif hc:
            self.lbl_dtc_title.setStyleSheet(
                'color: #F4F8FC; font-family: "DejaVu Sans", sans-serif; font-size: 14px; font-weight: bold; letter-spacing: 2.0px; background: transparent;'
            )
            self.lbl_dtc_sub.setStyleSheet(
                'color: #8E9BAC; font-family: "DejaVu Sans", sans-serif; font-size: 10px; font-weight: bold; letter-spacing: 1.4px; background: transparent;'
            )
            self.btn_dtc_back.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1B2028, stop:1 #0D1015);
                    border: 1px solid rgba(196, 208, 224, 120);
                    border-radius: 4px;
                    color: #E8EFF6;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.2px;
                }
                QPushButton:hover { border: 1px solid #FFFFFF; color: #FFFFFF; }
            """)
            self.sp_module.setStyleSheet("""
                QComboBox {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #161B22, stop:1 #0B0E12);
                    border: 1px solid rgba(176, 190, 206, 98);
                    border-radius: 4px;
                    color: #F4F8FC;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 12px;
                    font-weight: bold;
                    padding: 0 12px;
                }
                QComboBox:hover { border: 1px solid #FFFFFF; }
                QComboBox::drop-down { border: none; width: 24px; }
                QComboBox QAbstractItemView {
                    background-color: #0E1117;
                    border: 1px solid #6E7E90;
                    color: #F4F8FC;
                    selection-background-color: #262E3A;
                }
            """)
            self.btn_dtc_read.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1A2028, stop:1 #0C1015);
                    border: 1px solid rgba(186, 198, 214, 110);
                    border-radius: 4px;
                    color: #E8EFF6;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.1px;
                    padding: 0 10px;
                }
                QPushButton:hover { border: 1px solid #FFFFFF; color: #FFFFFF; }
            """)
            self.btn_dtc_clear.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #280B10, stop:1 #110508);
                    border: 1px solid rgba(255, 42, 60, 140);
                    border-radius: 4px;
                    color: #FF7884;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.1px;
                    padding: 0 10px;
                }
                QPushButton:hover { border: 1px solid #FF2A3C; color: #FFD2D6; }
            """)
            self.btn_dtc_scan_all.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2B333E, stop:1 #161B22);
                    border: 1px solid #E8EFF6;
                    border-radius: 4px;
                    color: #FFFFFF;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.2px;
                    padding: 0 12px;
                }
                QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #384250, stop:1 #1E252F); }
            """)
            self.tv_scan_progress.setStyleSheet(
                'color: #9AA8BA; font-family: "DejaVu Sans", sans-serif; font-size: 10px; font-weight: bold; letter-spacing: 1.3px; background: transparent;'
            )
            self.pb_scan.setStyleSheet("""
                QProgressBar {
                    background-color: rgba(176, 190, 206, 36);
                    border: none;
                    border-radius: 2px;
                }
                QProgressBar::chunk {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7E8E9F, stop:1 #FFFFFF);
                    border-radius: 2px;
                }
            """)
        else:
            self.lbl_dtc_title.setStyleSheet(
                "color: #F2F8FF; font-size: 14px; font-weight: bold; letter-spacing: 1.1px; background: transparent;"
            )
            self.lbl_dtc_sub.setStyleSheet(
                "color: #6B87AE; font-size: 11px; font-weight: bold; letter-spacing: 0.8px; background: transparent;"
            )
            self.btn_dtc_back.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0C1628, stop:1 #060B16);
                    border: 1px solid rgba(90, 146, 224, 90);
                    border-radius: 7px;
                    color: #D8EAFF;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 0.9px;
                }
                QPushButton:hover { border: 1px solid #48D6FF; color: #FFFFFF; }
            """)
            self.sp_module.setStyleSheet("""
                QComboBox {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0B1528, stop:1 #050B16);
                    border: 1px solid rgba(88, 142, 216, 75);
                    border-radius: 8px;
                    color: #EEF6FF;
                    font-size: 13px;
                    font-weight: bold;
                    padding: 0 12px;
                }
                QComboBox:hover { border: 1px solid rgba(72, 214, 255, 160); }
                QComboBox::drop-down { border: none; width: 24px; }
                QComboBox QAbstractItemView {
                    background-color: #081122;
                    border: 1px solid #2A4C8F;
                    color: #EEF6FF;
                    selection-background-color: #143361;
                }
            """)
            self.btn_dtc_read.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0B1528, stop:1 #050B16);
                    border: 1px solid rgba(88, 142, 216, 75);
                    border-radius: 8px;
                    color: #DCEEFF;
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 0.7px;
                    padding: 0 10px;
                }
                QPushButton:hover { border: 1px solid #48D6FF; color: #FFFFFF; }
            """)
            self.btn_dtc_clear.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1D0D14, stop:1 #0D060A);
                    border: 1px solid rgba(255, 88, 88, 95);
                    border-radius: 8px;
                    color: #FF8E8E;
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 0.7px;
                    padding: 0 10px;
                }
                QPushButton:hover { border: 1px solid #FF5858; color: #FFD0D0; }
            """)
            self.btn_dtc_scan_all.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #112D54, stop:1 #0A1D3B);
                    border: 1px solid #48D6FF;
                    border-radius: 8px;
                    color: #F4FBFF;
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 0.8px;
                    padding: 0 12px;
                }
                QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #173E73, stop:1 #0E2850); }
            """)
            self.tv_scan_progress.setStyleSheet(
                "color: #7D99C2; font-size: 11px; font-weight: bold; letter-spacing: 0.8px; background: transparent;"
            )
            self.pb_scan.setStyleSheet("""
                QProgressBar {
                    background-color: rgba(110, 155, 220, 32);
                    border: none;
                    border-radius: 2px;
                }
                QProgressBar::chunk {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2374E1, stop:1 #56E0FF);
                    border-radius: 2px;
                }
            """)

        for addr, st in list(self.obd_pill_states.items()):
            self._set_obd_pill_state(addr, st)
        self._style_dtc_console(self._last_dtc_text_color)
        self._apply_settings_theme()

    def _refresh_tab_styles(self) -> None:
        settings_open = (self.pages.currentIndex() == 5)
        active_idx = -1 if settings_open else (1 if self.pages.currentIndex() == 3 else self.current_tab)
        if self.app_theme == "xmas":
            cols = ("#D92638", "#145A36", "#B87B14")
            for i, btn in enumerate(self.tab_buttons):
                c = cols[i % len(cols)]
                if i == active_idx:
                    btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: {c}; color: #F4FAFF; border: 2px solid #FFD166; border-radius: 10px;
                            margin: 4px 3px; font-family: "DejaVu Sans", sans-serif; font-size: 12px; font-weight: bold; letter-spacing: 1.2px;
                        }}
                    """)
                else:
                    btn.setStyleSheet("""
                        QPushButton {
                            background-color: #0A1422; color: #FFD166; border: 1px solid rgba(255, 209, 102, 120); border-radius: 10px;
                            margin: 4px 3px; font-family: "DejaVu Sans", sans-serif; font-size: 12px; font-weight: bold; letter-spacing: 1.2px;
                        }
                        QPushButton:hover { background-color: #14263E; }
                    """)
            return
        if self.app_theme == "lcars":
            cols = ("#FF9900", "#FFCC66", "#9999FF")
            for i, btn in enumerate(self.tab_buttons):
                c = cols[i % len(cols)]
                if i == active_idx:
                    btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: {c}; color: #000000; border: none; border-radius: 14px;
                            margin: 4px 3px; font-family: "DejaVu Sans", sans-serif; font-size: 12px; font-weight: bold; letter-spacing: 1.4px;
                        }}
                    """)
                else:
                    btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: #14110D; color: {c}; border: 2px solid {c}; border-radius: 14px;
                            margin: 4px 3px; font-family: "DejaVu Sans", sans-serif; font-size: 12px; font-weight: bold; letter-spacing: 1.4px;
                        }}
                        QPushButton:hover {{ background-color: #261E14; }}
                    """)
            return
        hc = (self.app_theme == "black_solid")
        act = PAGANI_TAB_ACTIVE_QSS if hc else TAB_ACTIVE_QSS
        ina = PAGANI_TAB_INACTIVE_QSS if hc else TAB_INACTIVE_QSS
        for i, btn in enumerate(self.tab_buttons):
            btn.setStyleSheet(act if i == active_idx else ina)

    def _build_page_car(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        self.car_status_view = CarStatusWidget()
        v.addWidget(self.car_status_view)
        return page

    def _build_page_settings(self) -> QWidget:
        page = QWidget()
        self.page_settings = page
        v = QVBoxLayout(page)
        v.setContentsMargins(12, 8, 12, 10)
        v.setSpacing(8)

        # Header
        hdr = QHBoxLayout()
        self.lbl_set_title = QLabel("INDSTILLINGER")
        self.lbl_set_sub = QLabel("CAN-BUS · TEMA · SPROG · SYSTEM")
        self.btn_set_back = QPushButton("‹ TILBAGE")
        self.btn_set_back.setFixedSize(98, 32)
        self.btn_set_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_set_back.clicked.connect(lambda: self.select_tab(self.tab_before_settings))
        hdr.addWidget(self.lbl_set_title)
        hdr.addSpacing(10)
        hdr.addWidget(self.lbl_set_sub, 1)
        hdr.addWidget(self.btn_set_back)
        v.addLayout(hdr)

        self._set_cards: list[QWidget] = []
        self._set_titles: list[QLabel] = []
        self._set_hints: list[QLabel] = []

        def make_card(title_txt: str) -> tuple[QWidget, QVBoxLayout, QLabel]:
            card = QWidget()
            cl = QVBoxLayout(card)
            cl.setContentsMargins(10, 8, 10, 8)
            cl.setSpacing(6)
            lbl = QLabel(title_txt)
            cl.addWidget(lbl)
            self._set_cards.append(card)
            self._set_titles.append(lbl)
            return card, cl, lbl

        # Række 1: CAN-bus hardware + Cockpit-tema
        r1 = QHBoxLayout()
        r1.setSpacing(8)

        c_src, l_src, self.lbl_set_src_title = make_card("CAN-BUS HARDWARE (DATAKILDE)")
        row_src = QHBoxLayout()
        row_src.setSpacing(6)
        self.btn_src_esp32 = QPushButton("ESP32 (WI-FI)")
        self.btn_src_internal = QPushButton("INTERN CAN")
        for b in (self.btn_src_esp32, self.btn_src_internal):
            b.setFixedHeight(38)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_src_esp32.clicked.connect(lambda: self.set_data_source("esp32"))
        self.btn_src_internal.clicked.connect(lambda: self.set_data_source("internal_can"))
        row_src.addWidget(self.btn_src_esp32, 1)
        row_src.addWidget(self.btn_src_internal, 1)
        l_src.addLayout(row_src)
        self.tv_set_src_info = QLabel("Aktiv: ESP32 UDP (port 4210) · Intern CAN slukket (0% forbrug)")
        self.tv_set_src_info.setWordWrap(True)
        self._set_hints.append(self.tv_set_src_info)
        l_src.addWidget(self.tv_set_src_info)
        l_src.addStretch(1)
        r1.addWidget(c_src, 1)

        c_thm, l_thm, self.lbl_set_thm_title = make_card("COCKPIT-TEMA")
        t_row1 = QHBoxLayout()
        t_row1.setSpacing(6)
        t_row2 = QHBoxLayout()
        t_row2.setSpacing(6)
        self.btn_thm_solid = QPushButton("BLACK SOLID")
        self.btn_thm_lcars = QPushButton("LCARS")
        self.btn_thm_xmas = QPushButton("JUL (RUDOLF)")
        self.btn_thm_xray = QPushButton("X-RAY NEON")
        for b in (self.btn_thm_solid, self.btn_thm_lcars, self.btn_thm_xmas, self.btn_thm_xray):
            b.setFixedHeight(34)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_thm_solid.clicked.connect(lambda: self.set_app_theme("black_solid"))
        self.btn_thm_lcars.clicked.connect(lambda: self.set_app_theme("lcars"))
        self.btn_thm_xmas.clicked.connect(lambda: self.set_app_theme("xmas"))
        self.btn_thm_xray.clicked.connect(lambda: self.set_app_theme("xray"))
        t_row1.addWidget(self.btn_thm_solid, 1)
        t_row1.addWidget(self.btn_thm_lcars, 1)
        t_row2.addWidget(self.btn_thm_xmas, 1)
        t_row2.addWidget(self.btn_thm_xray, 1)
        l_thm.addLayout(t_row1)
        l_thm.addLayout(t_row2)
        l_thm.addStretch(1)
        r1.addWidget(c_thm, 1)
        v.addLayout(r1, 11)

        # Række 2: Sprog (alle 27 + AUTO) + Enheder (km/miles + km/L / L/100 / MPG)
        r2 = QHBoxLayout()
        r2.setSpacing(8)

        c_lng, l_lng, self.lbl_set_lang_title = make_card("SPROG / LANGUAGE")
        row_lng = QHBoxLayout()
        row_lng.setSpacing(5)
        self.btn_lang_auto = QPushButton("AUTO")
        self.btn_lang_prev = QPushButton("‹")
        self.btn_lang_pick = QPushButton("AUTO (Dansk)")
        self.btn_lang_next = QPushButton("›")
        self.btn_lang_auto.setFixedSize(62, 36)
        self.btn_lang_prev.setFixedSize(36, 36)
        self.btn_lang_pick.setFixedHeight(36)
        self.btn_lang_next.setFixedSize(36, 36)
        for b in (self.btn_lang_auto, self.btn_lang_prev, self.btn_lang_pick, self.btn_lang_next):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_lang_auto.clicked.connect(lambda: self.set_language(AppLocale.LANG_AUTO))
        self.btn_lang_prev.clicked.connect(lambda: self.set_language(AppLocale.step_language(-1)))
        self.btn_lang_pick.clicked.connect(self._show_language_picker_dialog)
        self.btn_lang_next.clicked.connect(lambda: self.set_language(AppLocale.step_language(1)))
        row_lng.addWidget(self.btn_lang_auto)
        row_lng.addWidget(self.btn_lang_prev)
        row_lng.addWidget(self.btn_lang_pick, 1)
        row_lng.addWidget(self.btn_lang_next)
        l_lng.addLayout(row_lng)
        self.tv_set_lang_info = QLabel("AUTO (Radio) · 27 Honda Connect sprog")
        self.tv_set_lang_info.setWordWrap(True)
        self._set_hints.append(self.tv_set_lang_info)
        l_lng.addWidget(self.tv_set_lang_info)
        l_lng.addStretch(1)
        r2.addWidget(c_lng, 1)

        c_uni, l_uni, self.lbl_set_units_title = make_card("ENHEDER (AUTO / MANUEL)")
        row_dist = QHBoxLayout()
        row_dist.setSpacing(4)
        self.lbl_set_dist_unit = QLabel("AFST:")
        self.lbl_set_dist_unit.setFixedWidth(44)
        self._set_hints.append(self.lbl_set_dist_unit)
        self.btn_dist_auto = QPushButton("AUTO")
        self.btn_dist_km = QPushButton("KM")
        self.btn_dist_mi = QPushButton("MILES")
        for b in (self.btn_dist_auto, self.btn_dist_km, self.btn_dist_mi):
            b.setFixedHeight(30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dist_auto.clicked.connect(lambda: self.set_dist_unit(AppLocale.DIST_AUTO))
        self.btn_dist_km.clicked.connect(lambda: self.set_dist_unit(AppLocale.DIST_KM))
        self.btn_dist_mi.clicked.connect(lambda: self.set_dist_unit(AppLocale.DIST_MI))
        row_dist.addWidget(self.lbl_set_dist_unit)
        row_dist.addWidget(self.btn_dist_auto, 1)
        row_dist.addWidget(self.btn_dist_km, 1)
        row_dist.addWidget(self.btn_dist_mi, 1)
        l_uni.addLayout(row_dist)

        row_fu = QHBoxLayout()
        row_fu.setSpacing(4)
        self.lbl_set_fuel_unit = QLabel("FORB:")
        self.lbl_set_fuel_unit.setFixedWidth(44)
        self._set_hints.append(self.lbl_set_fuel_unit)
        self.btn_fu_auto = QPushButton("AUTO")
        self.btn_fu_kml = QPushButton("km/L")
        self.btn_fu_l100 = QPushButton("L/100")
        self.btn_fu_mpg = QPushButton("MPG UK")
        for b in (self.btn_fu_auto, self.btn_fu_kml, self.btn_fu_l100, self.btn_fu_mpg):
            b.setFixedHeight(30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fu_auto.clicked.connect(lambda: self.set_fuel_unit(AppLocale.FUEL_AUTO))
        self.btn_fu_kml.clicked.connect(lambda: self.set_fuel_unit(AppLocale.FUEL_KML))
        self.btn_fu_l100.clicked.connect(lambda: self.set_fuel_unit(AppLocale.FUEL_L100))
        self.btn_fu_mpg.clicked.connect(self._cycle_mpg_unit)
        row_fu.addWidget(self.lbl_set_fuel_unit)
        row_fu.addWidget(self.btn_fu_auto, 14)
        row_fu.addWidget(self.btn_fu_kml, 9)
        row_fu.addWidget(self.btn_fu_l100, 9)
        row_fu.addWidget(self.btn_fu_mpg, 10)
        l_uni.addLayout(row_fu)
        l_uni.addStretch(1)
        r2.addWidget(c_uni, 1)
        v.addLayout(r2, 11)

        # Række 3: Forbrugskorrektion + System & Trip
        r3 = QHBoxLayout()
        r3.setSpacing(8)

        c_fl, l_fl, self.lbl_set_fuel_title = make_card("FORBRUGSKORREKTION (MAF)")
        fl_hdr = QHBoxLayout()
        fl_hdr.setContentsMargins(0, 0, 0, 0)
        l_fl.removeWidget(self.lbl_set_fuel_title)
        fl_hdr.addWidget(self.lbl_set_fuel_title, 1)
        self.tv_set_fuel_val = QLabel("+0.0 %")
        fl_hdr.addWidget(self.tv_set_fuel_val)
        l_fl.insertLayout(0, fl_hdr)

        row_fl = QHBoxLayout()
        row_fl.setSpacing(4)
        self.btn_fuel_m5 = QPushButton("-5%")
        self.btn_fuel_m1 = QPushButton("-1%")
        self.btn_fuel_zero = QPushButton("0%")
        self.btn_fuel_p1 = QPushButton("+1%")
        self.btn_fuel_p5 = QPushButton("+5%")
        for b in (self.btn_fuel_m5, self.btn_fuel_m1, self.btn_fuel_zero, self.btn_fuel_p1, self.btn_fuel_p5):
            b.setFixedHeight(32)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fuel_m5.clicked.connect(lambda: self._adjust_fuel_correction(-5.0))
        self.btn_fuel_m1.clicked.connect(lambda: self._adjust_fuel_correction(-1.0))
        self.btn_fuel_zero.clicked.connect(lambda: self._set_fuel_correction(0.0))
        self.btn_fuel_p1.clicked.connect(lambda: self._adjust_fuel_correction(1.0))
        self.btn_fuel_p5.clicked.connect(lambda: self._adjust_fuel_correction(5.0))
        for b in (self.btn_fuel_m5, self.btn_fuel_m1, self.btn_fuel_zero, self.btn_fuel_p1, self.btn_fuel_p5):
            row_fl.addWidget(b, 1)
        l_fl.addLayout(row_fl)
        self.tv_set_fuel_hint = QLabel("Kun i ESP32-tilstand (f.eks. -6% ved E10)")
        self._set_hints.append(self.tv_set_fuel_hint)
        l_fl.addWidget(self.tv_set_fuel_hint)
        l_fl.addStretch(1)
        r3.addWidget(c_fl, 1)

        c_tr, l_tr, self.lbl_set_trip_title = make_card("SYSTEM & TRIP")
        row_tr = QHBoxLayout()
        row_tr.setSpacing(6)
        self.btn_set_autostart = QPushButton("AUTO-START: TIL")
        self.btn_set_autostart.setFixedHeight(32)
        self.btn_set_autostart.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_set_autostart.clicked.connect(self._toggle_auto_start)
        self.btn_set_reset_trip = QPushButton("NULSTIL TRIP")
        self.btn_set_reset_trip.setFixedHeight(32)
        self.btn_set_reset_trip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_set_reset_trip.clicked.connect(self._reset_trip)
        row_tr.addWidget(self.btn_set_autostart, 1)
        row_tr.addWidget(self.btn_set_reset_trip, 1)
        l_tr.addLayout(row_tr)
        self.tv_set_sys_status = QLabel("HR-V 1.5L i-VTEC · ESP32 Wi-Fi Gateway")
        self.tv_set_sys_status.setWordWrap(True)
        self._set_hints.append(self.tv_set_sys_status)
        l_tr.addWidget(self.tv_set_sys_status)
        l_tr.addStretch(1)
        r3.addWidget(c_tr, 1)
        v.addLayout(r3, 9)

        return page

    def _style_settings_btn(self, btn: QPushButton, active: bool, lcars_col: str, xmas_col: str) -> None:
        if self.app_theme == "xmas":
            if active:
                btn.setStyleSheet(
                    f'QPushButton {{ background-color: {xmas_col}; color: #F4FAFF; border: 2px solid #FFD166; '
                    f'border-radius: 9px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }}'
                )
            else:
                btn.setStyleSheet(
                    'QPushButton { background-color: #0A1422; color: #FFD166; border: 1px solid rgba(255,209,102,120); '
                    'border-radius: 9px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }'
                    'QPushButton:hover { background-color: #14263E; }'
                )
        elif self.app_theme == "lcars":
            if active:
                btn.setStyleSheet(
                    f'QPushButton {{ background-color: {lcars_col}; color: #000000; border: none; '
                    f'border-radius: 14px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }}'
                )
            else:
                btn.setStyleSheet(
                    f'QPushButton {{ background-color: #12100C; color: {lcars_col}; border: 2px solid {lcars_col}; '
                    f'border-radius: 14px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }}'
                    f'QPushButton:hover {{ background-color: #241C12; }}'
                )
        elif self.app_theme == "black_solid":
            if active:
                btn.setStyleSheet(
                    'QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #2B333E, stop:1 #151A22); '
                    'border: 1px solid #F4F8FC; border-radius: 4px; color: #FFFFFF; '
                    'font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }'
                )
            else:
                btn.setStyleSheet(
                    'QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #14181F, stop:1 #090C10); '
                    'border: 1px solid rgba(168,182,198,72); border-radius: 4px; color: #8E9BAC; '
                    'font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }'
                    'QPushButton:hover { border: 1px solid #E8EFF6; color: #FFFFFF; }'
                )
        else:
            if active:
                btn.setStyleSheet(
                    'QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #112A4E, stop:1 #0A1B36); '
                    'border: 1px solid #48D6FF; border-radius: 7px; color: #F4FAFF; font-size: 11px; font-weight: bold; }'
                )
            else:
                btn.setStyleSheet(
                    'QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0B1426, stop:1 #060B16); '
                    'border: 1px solid rgba(80,128,200,72); border-radius: 7px; color: #7D99C2; font-size: 11px; font-weight: bold; }'
                    'QPushButton:hover { border: 1px solid #48D6FF; color: #FFFFFF; }'
                )

    def _apply_settings_theme(self) -> None:
        if not hasattr(self, "page_settings"):
            return
        hc = (self.app_theme == "black_solid")
        lc = (self.app_theme == "lcars")
        xm = (self.app_theme == "xmas")
        self.page_settings.setStyleSheet(
            "background-color: #030812;" if xm else ("background-color: #000000;" if lc else ("background-color: #050608;" if hc else "background-color: #02050B;"))
        )
        title_col = "#FFD166" if xm else ("#FF9900" if lc else ("#F4F8FC" if hc else "#F2F8FF"))
        sub_col = "#A8E0FF" if xm else ("#FFCC66" if lc else ("#8E9BAC" if hc else "#6B87AE"))
        self.lbl_set_title.setStyleSheet(
            f'color: {title_col}; font-family: "DejaVu Sans", sans-serif; font-size: 15px; font-weight: bold; letter-spacing: 1.5px; background: transparent;'
        )
        self.lbl_set_sub.setStyleSheet(
            f'color: {sub_col}; font-family: "DejaVu Sans", sans-serif; font-size: 10px; font-weight: bold; letter-spacing: 1.2px; background: transparent;'
        )
        self._style_settings_btn(self.btn_set_back, False, "#9999FF", "#145A36")

        lcars_borders = ("#FF9900", "#FFCC66", "#9999FF", "#F5B23B", "#55CC88", "#FF9900")
        for i, card in enumerate(self._set_cards):
            if xm:
                card.setStyleSheet("QWidget { background-color: #081220; border: 1.5px solid #FFD166; border-radius: 10px; }")
            elif lc:
                card.setStyleSheet(f"QWidget {{ background-color: #070709; border: 2px solid {lcars_borders[i]}; border-radius: 12px; }}")
            elif hc:
                card.setStyleSheet("QWidget { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #101318, stop:1 #07090C); border: 1px solid rgba(168,182,198,72); border-radius: 5px; }")
            else:
                card.setStyleSheet("QWidget { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0B1528, stop:1 #050B16); border: 1px solid rgba(88,142,216,75); border-radius: 8px; }")

        ct_col = "#FFD166" if xm else ("#FFCC66" if lc else ("#9AA8BA" if hc else "#7D99C2"))
        ch_col = "#E8F4FF" if xm else ("#FFE6B8" if lc else ("#C5D0DE" if hc else "#9BB4D8"))
        for lbl in self._set_titles:
            lbl.setStyleSheet(f'color: {ct_col}; font-family: "DejaVu Sans", sans-serif; font-size: 10px; font-weight: bold; letter-spacing: 1.0px; border: none; background: transparent;')
        for lbl in self._set_hints:
            lbl.setStyleSheet(f'color: {ch_col}; font-family: "DejaVu Sans", sans-serif; font-size: 11px; border: none; background: transparent;')
        fv_col = "#FFD166" if xm else ("#FF9900" if lc else ("#FFFFFF" if hc else "#48D6FF"))
        self.tv_set_fuel_val.setStyleSheet(
            f'color: {fv_col}; font-family: "DejaVu Sans", sans-serif; font-size: 13px; font-weight: bold; border: none; background: transparent;'
        )
        self._refresh_settings_ui()

    def _refresh_settings_ui(self) -> None:
        if not hasattr(self, "page_settings"):
            return
        internal = (self.data_source == "internal_can")
        self.lbl_set_title.setText(AppLocale.s(AppLocale.K_SETTINGS))
        self.lbl_set_sub.setText(AppLocale.s(AppLocale.K_SET_SUB))
        self.btn_set_back.setText(AppLocale.s(AppLocale.K_BACK))
        self.lbl_set_src_title.setText(AppLocale.s(AppLocale.K_SET_SOURCE))
        self.lbl_set_thm_title.setText(AppLocale.s(AppLocale.K_SET_THEME))
        self.lbl_set_lang_title.setText(AppLocale.s(AppLocale.K_SET_LANG))
        self.lbl_set_units_title.setText(AppLocale.s(AppLocale.K_SET_UNITS))
        self.lbl_set_fuel_title.setText(AppLocale.s(AppLocale.K_SET_FUEL_CORR))
        self.lbl_set_trip_title.setText(AppLocale.s(AppLocale.K_SET_SYSTEM))
        self.lbl_set_dist_unit.setText(AppLocale.s(AppLocale.K_DIST_UNIT_LBL))
        self.lbl_set_fuel_unit.setText(AppLocale.s(AppLocale.K_FUEL_UNIT_LBL))

        self._style_settings_btn(self.btn_src_esp32, not internal, "#FF9900", "#D92638")
        self._style_settings_btn(self.btn_src_internal, internal, "#55CC88", "#145A36")
        self.tv_set_src_info.setText(
            AppLocale.s(AppLocale.K_SRC_INT_INFO) if internal else AppLocale.s(AppLocale.K_SRC_ESP_INFO)
        )

        self._style_settings_btn(self.btn_thm_solid, self.app_theme == "black_solid", "#FFCC66", "#145A36")
        self._style_settings_btn(self.btn_thm_lcars, self.app_theme == "lcars", "#FF9900", "#B87B14")
        self._style_settings_btn(self.btn_thm_xmas, self.app_theme == "xmas", "#FF5555", "#D92638")
        self._style_settings_btn(self.btn_thm_xray, self.app_theme == "xray", "#9999FF", "#145A36")

        is_lang_auto = (self.app_language == AppLocale.LANG_AUTO)
        self._style_settings_btn(self.btn_lang_auto, is_lang_auto, "#55CC88", "#145A36")
        self._style_settings_btn(self.btn_lang_prev, False, "#9999FF", "#B87B14")
        self._style_settings_btn(self.btn_lang_pick, not is_lang_auto, "#FFCC66", "#D92638")
        self._style_settings_btn(self.btn_lang_next, False, "#9999FF", "#B87B14")
        self.btn_lang_pick.setText(AppLocale.get_language_display_name(self.app_language))
        self.tv_set_lang_info.setText(
            f"{AppLocale.get_language_display_name(self.app_language)} · 27 Honda Connect"
        )

        self.btn_dist_auto.setText(f"AUTO ({AppLocale.dist_unit_upper()})")
        self._style_settings_btn(self.btn_dist_auto, self.dist_unit == AppLocale.DIST_AUTO, "#55CC88", "#145A36")
        self._style_settings_btn(self.btn_dist_km, self.dist_unit == AppLocale.DIST_KM, "#FFCC66", "#B87B14")
        self._style_settings_btn(self.btn_dist_mi, self.dist_unit == AppLocale.DIST_MI, "#FF9900", "#D92638")

        self.btn_fu_auto.setText("AUTO" if self.fuel_unit != AppLocale.FUEL_AUTO else f"AUTO ({AppLocale.fuel_unit()})")
        is_mpg = self.fuel_unit in (AppLocale.FUEL_MPG_UK, AppLocale.FUEL_MPG_US)
        self.btn_fu_mpg.setText("MPG US" if self.fuel_unit == AppLocale.FUEL_MPG_US else "MPG UK")
        self._style_settings_btn(self.btn_fu_auto, self.fuel_unit == AppLocale.FUEL_AUTO, "#55CC88", "#145A36")
        self._style_settings_btn(self.btn_fu_kml, self.fuel_unit == AppLocale.FUEL_KML, "#FFCC66", "#B87B14")
        self._style_settings_btn(self.btn_fu_l100, self.fuel_unit == AppLocale.FUEL_L100, "#9999FF", "#145A36")
        self._style_settings_btn(self.btn_fu_mpg, is_mpg, "#FF9900", "#D92638")

        self.tv_set_fuel_val.setText(f"{self.fuel_correction_pct:+.1f} %")
        self.tv_set_fuel_hint.setText(
            AppLocale.s(AppLocale.K_FUEL_HINT_INT) if internal else AppLocale.s(AppLocale.K_FUEL_HINT_ESP)
        )
        self._style_settings_btn(self.btn_fuel_m5, False, "#F5B23B", "#145A36")
        self._style_settings_btn(self.btn_fuel_m1, False, "#F5B23B", "#145A36")
        self._style_settings_btn(self.btn_fuel_zero, abs(self.fuel_correction_pct) < 0.05, "#FFCC66", "#B87B14")
        self._style_settings_btn(self.btn_fuel_p1, False, "#F5B23B", "#145A36")
        self._style_settings_btn(self.btn_fuel_p5, False, "#F5B23B", "#145A36")

        as_state = AppLocale.s(AppLocale.K_ON) if self.auto_start_enabled else AppLocale.s(AppLocale.K_OFF)
        self.btn_set_autostart.setText(f"{AppLocale.s(AppLocale.K_AUTO_START)}: {as_state}")
        self.btn_set_reset_trip.setText(AppLocale.s(AppLocale.K_RESET_TRIP))
        self._style_settings_btn(self.btn_set_autostart, self.auto_start_enabled, "#55CC88", "#145A36")
        self._style_settings_btn(self.btn_set_reset_trip, False, "#B04136", "#D92638")
        self.tv_set_sys_status.setText(
            "HR-V 1.5L i-VTEC · Intern PowerMcu CAN"
            if internal else
            "HR-V 1.5L i-VTEC · ESP32 Wi-Fi Gateway"
        )

    def toggle_settings_page(self) -> None:
        if self.pages.currentIndex() == 5:
            self.select_tab(self.tab_before_settings)
        else:
            self.open_settings_page()

    def open_settings_page(self) -> None:
        if self.pages.currentIndex() != 5:
            self.tab_before_settings = self.current_tab
        self.active_graph_sensor = -1
        self.pages.setCurrentIndex(5)
        self._refresh_settings_ui()
        self._refresh_tab_styles()

    def set_data_source(self, source: str) -> None:
        self.data_source = "internal_can" if source == "internal_can" else "esp32"
        internal = (self.data_source == "internal_can")
        self.car_status_view.set_internal_can_mode(internal)
        self.sclass_sensors_view.set_internal_can_mode(internal)
        self.sclass_fuel_view.set_internal_can_mode(internal)
        if internal and self.pages.currentIndex() == 3:
            self.select_tab(0)
        self.set_bus_errors(False, False)
        self._refresh_settings_ui()

    def set_language(self, lang: str) -> None:
        self.app_language = lang or AppLocale.LANG_AUTO
        AppLocale.set_language(self.app_language)
        self._apply_locale_and_units_ui()

    def set_dist_unit(self, mode: str) -> None:
        self.dist_unit = mode if mode in (AppLocale.DIST_KM, AppLocale.DIST_MI) else AppLocale.DIST_AUTO
        AppLocale.set_distance_unit_setting(self.dist_unit)
        self._apply_locale_and_units_ui()

    def set_fuel_unit(self, mode: str) -> None:
        self.fuel_unit = mode if mode in (AppLocale.FUEL_KML, AppLocale.FUEL_L100, AppLocale.FUEL_MPG_UK, AppLocale.FUEL_MPG_US) else AppLocale.FUEL_AUTO
        AppLocale.set_fuel_unit_setting(self.fuel_unit)
        self._apply_locale_and_units_ui()

    def _cycle_mpg_unit(self) -> None:
        nxt = AppLocale.FUEL_MPG_US if self.fuel_unit == AppLocale.FUEL_MPG_UK else AppLocale.FUEL_MPG_UK
        self.set_fuel_unit(nxt)

    def _show_language_picker_dialog(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle(AppLocale.s(AppLocale.K_CHOOSE_LANG))
        dlg.resize(340, 380)
        dlg.setStyleSheet(
            "QDialog { background-color: #0B0E14; color: #F2F6FA; }"
            "QListWidget { background-color: #121722; color: #F2F6FA; border: 1px solid #36455E; font-size: 13px; }"
            "QListWidget::item { padding: 6px 10px; }"
            "QListWidget::item:selected { background-color: #2A4C8F; color: #FFFFFF; font-weight: bold; }"
        )
        vl = QVBoxLayout(dlg)
        lw = QListWidget()
        cur_idx = 0
        for i, code in enumerate(AppLocale.LANG_CODES):
            label = AppLocale.get_language_display_name(code) if i == 0 else f"{AppLocale.LANG_LABELS[i]}  ({code})"
            lw.addItem(label)
            if code == self.app_language:
                cur_idx = i
        lw.setCurrentRow(cur_idx)
        lw.itemDoubleClicked.connect(lambda _item: dlg.accept())
        vl.addWidget(lw)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        vl.addWidget(btns)
        if dlg.exec() == QDialog.DialogCode.Accepted and 0 <= lw.currentRow() < len(AppLocale.LANG_CODES):
            self.set_language(AppLocale.LANG_CODES[lw.currentRow()])

    def _apply_locale_and_units_ui(self) -> None:
        if len(self.tab_buttons) >= 3:
            self.tab_buttons[0].setText(AppLocale.s(AppLocale.K_TAB_CAR))
            self.tab_buttons[1].setText(AppLocale.s(AppLocale.K_TAB_SENSORS))
            self.tab_buttons[2].setText(AppLocale.s(AppLocale.K_TAB_FUEL))
        self.btn_graph_back.setText(AppLocale.s(AppLocale.K_BACK))
        self.btn_dtc_back.setText(AppLocale.s(AppLocale.K_BACK))
        self.lbl_dtc_title.setText(AppLocale.s(AppLocale.K_OBD_TITLE))
        self.btn_dtc_read.setText(AppLocale.s(AppLocale.K_OBD_READ))
        self.btn_dtc_clear.setText(AppLocale.s(AppLocale.K_OBD_CLEAR))
        self.btn_dtc_scan_all.setText(AppLocale.s(AppLocale.K_OBD_SCAN_ALL))
        self._refresh_settings_ui()
        self.car_status_view.update()
        self.sclass_sensors_view.update()
        self.sclass_fuel_view.update()
        if self.active_graph_sensor >= 0:
            self.refresh_graph_view()

    def _adjust_fuel_correction(self, delta: float) -> None:
        self.fuel_correction_pct = max(-30.0, min(30.0, self.fuel_correction_pct + delta))
        self._push_fuel_widget()
        self._refresh_settings_ui()

    def _set_fuel_correction(self, val: float) -> None:
        self.fuel_correction_pct = max(-30.0, min(30.0, val))
        self._push_fuel_widget()
        self._refresh_settings_ui()

    def _toggle_auto_start(self) -> None:
        self.auto_start_enabled = not self.auto_start_enabled
        self._refresh_settings_ui()

    # --- Navigation & knapper ---

    def select_tab(self, index: int) -> None:
        self.active_graph_sensor = -1
        self.current_tab = index
        self.pages.setCurrentIndex(index)
        self._refresh_tab_styles()

    def open_obd_page(self) -> None:
        self.active_graph_sensor = -1
        self.current_tab = 1
        self.pages.setCurrentIndex(3)
        self._refresh_tab_styles()

    def open_graph(self, sensor_idx: int, from_tab: int) -> None:
        self.last_tab_before_graph = from_tab
        self.active_graph_sensor = sensor_idx
        self.pages.setCurrentIndex(4)
        self._update_graph_window_buttons()
        self.refresh_graph_view()

    def _set_graph_window(self, sec: int) -> None:
        self.graph_window_sec = sec
        self._update_graph_window_buttons()
        self.refresh_graph_view()

    def _update_graph_window_buttons(self) -> None:
        if self.app_theme == "lcars":
            a1 = (self.graph_window_sec == 60)
            a5 = (self.graph_window_sec == 300)
            self.btn_win_1m.setStyleSheet(
                'QPushButton { background-color: #FFCC66; color: #000000; border: none; border-radius: 14px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }'
                if a1 else
                'QPushButton { background-color: #12100C; color: #FFCC66; border: 2px solid #FFCC66; border-radius: 14px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }'
            )
            self.btn_win_5m.setStyleSheet(
                'QPushButton { background-color: #9999FF; color: #000000; border: none; border-radius: 14px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }'
                if a5 else
                'QPushButton { background-color: #12100C; color: #9999FF; border: 2px solid #9999FF; border-radius: 14px; font-family: "DejaVu Sans", sans-serif; font-size: 11px; font-weight: bold; }'
            )
            return
        if self.app_theme == "black_solid":
            active_qss = """
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2B333E, stop:1 #151A22);
                    border: 1px solid #F4F8FC;
                    border-radius: 4px;
                    color: #FFFFFF;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.1px;
                }
            """
            idle_qss = """
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #14181F, stop:1 #090C10);
                    border: 1px solid rgba(168, 182, 198, 72);
                    border-radius: 4px;
                    color: #8E9BAC;
                    font-family: "DejaVu Sans", sans-serif;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1.0px;
                }
                QPushButton:hover { border: 1px solid #E8EFF6; color: #FFFFFF; }
            """
        else:
            active_qss = """
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #112A4E, stop:1 #0A1B36);
                    border: 1px solid #48D6FF;
                    border-radius: 7px;
                    color: #F4FAFF;
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 0.8px;
                }
            """
            idle_qss = """
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0B1426, stop:1 #060B16);
                    border: 1px solid rgba(80, 128, 200, 65);
                    border-radius: 7px;
                    color: #7D99C2;
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 0.8px;
                }
                QPushButton:hover {
                    border: 1px solid rgba(72, 214, 255, 160);
                    color: #DCEEFF;
                }
            """
        self.btn_win_1m.setStyleSheet(active_qss if self.graph_window_sec == 60 else idle_qss)
        self.btn_win_5m.setStyleSheet(active_qss if self.graph_window_sec == 300 else idle_qss)

    def refresh_graph_view(self) -> None:
        idx = self.active_graph_sensor
        if idx < 0 or idx >= 16:
            return
        hist = list(self.history[idx])[-self.graph_window_sec :]
        if idx == 4 and AppLocale.is_miles_active():
            hist = [AppLocale.convert_speed(v) for v in hist]
        name = AppLocale.get_sensor_name(idx).upper()
        unit = AppLocale.get_sensor_unit(idx)
        if hist:
            fmt = "{:.2f}" if idx == 8 else ("{:+.1f}" if idx == 15 else ("{:.1f}" if idx in (2, 6, 12, 13) else "{:.0f}"))
            latest = fmt.format(hist[-1])
            mn = fmt.format(min(hist))
            avg = fmt.format(sum(hist) / len(hist))
            mx = fmt.format(max(hist))
            self.tv_graph_title.setText(
                f"{name}   {latest} {unit}     ·     {AppLocale.s(AppLocale.K_MIN_LBL)} {mn}   |   "
                f"{AppLocale.s(AppLocale.K_AVG_LBL)} {avg}   |   {AppLocale.s(AppLocale.K_MAX_LBL)} {mx}"
            )
        else:
            self.tv_graph_title.setText(f"{name}   --- {unit}")
        self.sensor_graph.set_data(hist, self.graph_window_sec, unit)

    def press_back_button(self) -> None:
        cur = self.pages.currentIndex()
        if cur == 5:
            self.select_tab(self.tab_before_settings)
        elif cur == 4:
            self.active_graph_sensor = -1
            self.select_tab(self.last_tab_before_graph)
        elif cur == 3:
            self.select_tab(1)

    def press_menu_button(self) -> None:
        self.toggle_settings_page()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.press_back_button()
            return
        if event.key() == Qt.Key.Key_M:
            self.press_menu_button()
            return
        super().keyPressEvent(event)

    def _apply_main_slots_ui(self) -> None:
        for i in range(3):
            self.main_labels[i].setText(MAIN_OPTION_LABELS[self.main_slots[i]])

    def _show_main_slots_dialog(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Vælg 3 felter til HOVED-siden")
        dlg.resize(340, 420)
        v = QVBoxLayout(dlg)
        lw = QListWidget()
        for i, name in enumerate(MAIN_OPTION_NAMES):
            item = QListWidgetItem(name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if i in self.main_slots else Qt.CheckState.Unchecked)
            lw.addItem(item)

        def on_changed(changed_item: QListWidgetItem):
            checked = [i for i in range(lw.count()) if lw.item(i).checkState() == Qt.CheckState.Checked]
            if len(checked) > 3:
                lw.blockSignals(True)
                changed_item.setCheckState(Qt.CheckState.Unchecked)
                lw.blockSignals(False)
                QMessageBox.information(dlg, "Maks. 3 felter", "Fjern ét flueben først (maks. 3).")

        lw.itemChanged.connect(on_changed)
        v.addWidget(lw)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        v.addWidget(btns)

        if dlg.exec() == QDialog.DialogCode.Accepted:
            chosen = [i for i in range(lw.count()) if lw.item(i).checkState() == Qt.CheckState.Checked]
            if len(chosen) != 3:
                QMessageBox.warning(self, "Vælg 3 felter", "Du skal vælge præcis 3 felter.")
                return
            self.main_slots = chosen
            self._apply_main_slots_ui()

    def _show_fuel_correction_dialog(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Forbrugskorrektion (km/L)")
        v = QVBoxLayout(dlg)
        temp_corr = [self.fuel_correction_pct]

        lbl_val = QLabel(f"Korrektion: {temp_corr[0]:+.1f} %")
        lbl_val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_val.setStyleSheet("font-size: 24px; font-weight: bold;")
        v.addWidget(lbl_val)

        hint = QLabel("Minus sænker vist km/L (f.eks. -6% ved E10)")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(hint)

        row = QHBoxLayout()
        for delta, label in ((-5.0, "-5%"), (-1.0, "-1%"), (1.0, "+1%"), (5.0, "+5%")):
            b = QPushButton(label)
            b.setMinimumHeight(40)
            def _step(d=delta):
                temp_corr[0] = max(-30.0, min(30.0, temp_corr[0] + d))
                lbl_val.setText(f"Korrektion: {temp_corr[0]:+.1f} %")
            b.clicked.connect(lambda _=False, fn=_step: fn())
            row.addWidget(b)
        v.addLayout(row)

        btn_reset = QPushButton("Nulstil (0%)")
        btn_reset.clicked.connect(lambda: (temp_corr.__setitem__(0, 0.0), lbl_val.setText("Korrektion: +0.0 %")))
        v.addWidget(btn_reset)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        v.addWidget(btns)

        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.fuel_correction_pct = temp_corr[0]
            self._push_fuel_widget()
            self._refresh_settings_ui()

    def _effective_trip_a_km(self) -> float:
        return self.bcan_trip_a_km if self.bcan_trip_a_km > 0.0 else self.trip_distance_km

    @staticmethod
    def _bcan_fuel_to_kml(raw10: int, unit: int) -> float:
        if raw10 <= 0 or raw10 > 2045:
            return 0.0
        v = raw10 / 10.0
        if unit == 0:
            return min(99.9, v)
        if unit == 1:
            return min(99.9, v * 0.425144)
        if unit == 2:
            return min(99.9, v * 0.354006)
        return min(99.9, 100.0 / v) if v > 0.1 else 0.0

    def _push_fuel_widget(self) -> None:
        self.sclass_fuel_view.update_bcan_fuel(
            self.bcan_range_km,
            self.bcan_drive_avg_kml,
            self.bcan_prev_avg_kml,
            self.bcan_trip_avg_kml > 0.1,
        )
        self.sclass_fuel_view.update_fuel(
            self.last_inst_str,
            self.last_inst_val,
            self.last_avg_str,
            self.last_avg_val,
            self._effective_trip_a_km(),
            self.bcan_odo_km,
            self.trip_fuel_liters,
            self.last_fuel_lph,
            self.last_speed_kmh,
            self.fuel_correction_pct,
            list(self.fuel_history),
        )

    def _reset_trip(self) -> None:
        self.trip_distance_km = 0.0
        self.trip_fuel_liters = 0.0
        self.fuel_history.clear()
        self._update_trip_ui(0.0, "---", 0.0)

    def _update_trip_ui(self, fuel_lph: float, inst_str: str, speed_kmh: float = 0.0) -> None:
        self.last_inst_str = inst_str
        self.last_fuel_lph = fuel_lph
        self.last_speed_kmh = speed_kmh
        try:
            self.last_inst_val = float(inst_str)
        except ValueError:
            self.last_inst_val = 0.0

        if self.bcan_trip_avg_kml > 0.1:
            self.last_avg_val = self.bcan_trip_avg_kml
            self.last_avg_str = f"{self.last_avg_val:.1f}"
        elif self.trip_fuel_liters > 0.01 and self.trip_distance_km > 0.05:
            self.last_avg_val = self.trip_distance_km / self.trip_fuel_liters
            self.last_avg_str = f"{self.last_avg_val:.1f}"
        else:
            self.last_avg_val = 0.0
            self.last_avg_str = "---"
        self._push_fuel_widget()

    # --- OBD / UDS handling ---

    def _on_read_dtc_clicked(self) -> None:
        idx = self.sp_module.currentIndex()
        self.scan_report_lines.clear()
        self.obd_fault_count = 0
        self.pb_scan.setRange(0, 1)
        self.pb_scan.setValue(0)
        self.tv_scan_progress.setText(f"SCANNER {MODULE_NAMES[idx].upper()}...")
        self._style_dtc_console("#FFD080")
        self.txt_dtc.setText("Henter fejlkoder...")
        self.uds_command_requested.emit(f"UDS_READ:{MODULE_ADDRS[idx]}")

    def _on_clear_dtc_clicked(self) -> None:
        idx = self.sp_module.currentIndex()
        ans = QMessageBox.question(
            self,
            f"Slet fejl i {MODULE_NAMES[idx]}?",
            "Kun ved slukket motor og tænding på. Vil du nulstille fejlkoder i dette modul?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.tv_scan_progress.setText(f"SLETTER FEJL I {MODULE_NAMES[idx].upper()}...")
            self.uds_command_requested.emit(f"UDS_CLEAR:{MODULE_ADDRS[idx]}")

    def _on_scan_all_clicked(self) -> None:
        self.scan_report_lines.clear()
        self.obd_fault_count = 0
        self._reset_obd_module_pills()
        self.pb_scan.setRange(0, len(MODULE_NAMES))
        self.pb_scan.setValue(0)
        self.tv_scan_progress.setText(f"STARTER FULD SCANNING (0/{len(MODULE_NAMES)})...")
        self._style_dtc_console("#C7DCF8")
        self.txt_dtc.setText("Scanner alle 7 Honda-systemer...\n")
        self.uds_command_requested.emit("UDS_SCAN_ALL")

    def handle_uds_payload(self, payload: str) -> None:
        if payload.startswith("SCAN_PROG:"):
            parts = payload[10:].split(":", 1)
            if len(parts) == 2:
                frac = parts[0].split("/")
                if len(frac) == 2 and frac[0].isdigit() and frac[1].isdigit():
                    self.pb_scan.setRange(0, int(frac[1]))
                    self.pb_scan.setValue(int(frac[0]))
                self.tv_scan_progress.setText(f"SCANNER {parts[0]}: {parts[1].upper()}")
            return

        if payload == "SCAN_DONE":
            self.pb_scan.setValue(self.pb_scan.maximum())
            self.tv_scan_progress.setText("SCANNING FÆRDIG")
            if self.obd_fault_count > 0:
                self.sclass_sensors_view.set_obd_status("fault", self.obd_fault_count)
            else:
                self.sclass_sensors_view.set_obd_status("ok", 0)
            return

        if payload.startswith("UDS_RES:"):
            parts = payload[8:].split(":", 1)
            if len(parts) == 2:
                addr, data = parts[0].upper(), parts[1].strip()
                mod_name = MODULE_NAMES[MODULE_ADDRS.index(addr)] if addr in MODULE_ADDRS else f"Modul 0x{addr}"
                if data == "INGEN":
                    self._set_obd_pill_state(addr, "ok")
                    self.scan_report_lines.append(f"[OK] {mod_name}: Ingen fejl")
                elif data in ("INGEN_SVAR", "AFVIST"):
                    self._set_obd_pill_state(addr, "warn")
                    self.scan_report_lines.append(f"[--] {mod_name}: {data}")
                else:
                    self._set_obd_pill_state(addr, "fault")
                    self.scan_report_lines.append(f"[FEJL] {mod_name}:")
                    for code in data.split(","):
                        c = code.strip()
                        if c:
                            self.obd_fault_count += 1
                            self.scan_report_lines.append(f"   -> {describe_dtc(c)}")
                html_lines = []
                for ln in self.scan_report_lines:
                    esc = ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                    if ln.startswith("[FEJL]") or ln.startswith("   ->"):
                        html_lines.append(f'<span style="color:#FF7C7C;">{esc}</span>')
                    elif ln.startswith("[OK]"):
                        html_lines.append(f'<span style="color:#4BF0C0;">{esc}</span>')
                    elif ln.startswith("[--]"):
                        html_lines.append(f'<span style="color:#FFCA72;">{esc}</span>')
                    else:
                        html_lines.append(f'<span style="color:#DCEEFF;">{esc}</span>')
                has_err = any(ln.startswith("[FEJL]") for ln in self.scan_report_lines)
                self._style_dtc_console("#DCEEFF")
                self.txt_dtc.setHtml("<br>".join(html_lines))
                self.sclass_sensors_view.set_obd_status("fault" if has_err else "ok", self.obd_fault_count)
            return

        if payload.startswith("UDS_CLR:"):
            parts = payload[8:].split(":", 1)
            if len(parts) == 2:
                addr, res = parts[0].upper(), parts[1].strip()
                mod_name = MODULE_NAMES[MODULE_ADDRS.index(addr)] if addr in MODULE_ADDRS else f"Modul 0x{addr}"
                ok = res == "OK"
                if ok:
                    self._set_obd_pill_state(addr, "ok")
                    self.sclass_sensors_view.set_obd_status("ok", 0)
                self.tv_scan_progress.setText("SLETNING GENNEMFØRT" if ok else "SLETNING AFVIST / FEJLEDE")
                self._style_dtc_console("#4BF0C0" if ok else "#FF7C7C")
                self.txt_dtc.setText(
                    f"{mod_name}: "
                    + ("Fejlkoder slettet!" if ok else "Kunne ikke slette (tjek at motor er slukket og tænding på).")
                )

    # --- Live sensor + CAN opdateringer ---

    def apply_sensor_values(self, vals: list[float], record_history: bool = True) -> None:
        now = time.monotonic()
        updated_hist = False
        padded = [float(v) for v in vals[:16]]
        while len(padded) < 16:
            padded.append(0.0)
        if record_history and len(vals) >= 14 and (now - self.last_history_t >= 1.0):
            self.last_history_t = now
            for i in range(16):
                self.history[i].append(padded[i])
            updated_hist = True

        formatted = [
            f"{padded[0]:.0f}", f"{padded[1]:.0f}", f"{padded[2]:.1f}",
            f"{padded[3]:.0f}", f"{padded[4]:.0f}", f"{padded[5]:.0f}",
            f"{padded[6]:.1f}", f"{padded[7]:.0f}", f"{padded[8]:.2f}",
            f"{padded[9]:.0f}", f"{padded[10]:.0f}", f"{padded[11]:.0f}",
            f"{padded[12]:.1f}", f"{padded[13]:.1f}",
        ]

        # Opdater S-Class Sensor-side
        self.sclass_sensors_view.update_values(padded, self.history)

        # Beregn km/L og Trip (1:1 med MainActivity.java)
        speed_kmh = vals[4]
        maf_gs = vals[6]
        corr_factor = 1.0 + (self.fuel_correction_pct / 100.0)
        fuel_lps = (maf_gs / PETROL_GRAMS_AIR_PER_LITER) / corr_factor
        fuel_lph = fuel_lps * 3600.0

        if self.last_trip_calc_t > 0.0:
            dt_sec = now - self.last_trip_calc_t
            if 0.0 < dt_sec <= 2.0:
                self.trip_distance_km += (speed_kmh * dt_sec) / 3600.0
                self.trip_fuel_liters += fuel_lps * dt_sec
        self.last_trip_calc_t = now

        if speed_kmh < 1.0:
            inst_str = "0.0"
            inst_val = 0.0
        elif fuel_lph < 0.05:
            inst_str = "99.9"
            inst_val = 30.0
        else:
            kml = min(99.9, speed_kmh / fuel_lph)
            inst_str = f"{kml:.1f}"
            inst_val = kml

        if updated_hist:
            self.fuel_history.append(min(30.0, inst_val))

        self._update_trip_ui(fuel_lph, inst_str, speed_kmh)

        is_high_temp = vals[1] > HIGH_TEMP_THRESHOLD

        if updated_hist and self.active_graph_sensor >= 0:
            self.refresh_graph_view()

        self.car_status_view.update_telemetry(
            self.last_inst_str,
            self.last_avg_str,
            self._effective_trip_a_km(),
            formatted[0],
            formatted[4],
            formatted[1],
            is_high_temp,
            vals[0],
            self.last_inst_val,
        )
        self.car_status_view.update_lcars_extras(
            f"{padded[5]:.0f}°C" if self.data_source == "internal_can" else f"{padded[2]:.1f}V",
            padded[4],
            (self.last_fcan_t > 0.0),
        )

    def apply_can_state(self, st: dict) -> None:
        self.last_fcan_t = time.monotonic()
        if self.data_source == "internal_can":
            # Radioens interne Power MCU filtrerer øvrige døre, bagklap, hjelm, sædevarme & total ODO fra
            st = dict(st)
            st["fr"] = False
            st["rl"] = False
            st["rr"] = False
            st["tr"] = False
            st["hd"] = False
            st["shl"] = 0
            st["shr"] = 0
            st["odo"] = 0
        self.bcan_odo_km = max(0, int(st["odo"]))
        trpa = max(0, int(st["trpa"]))
        self.bcan_trip_a_km = trpa / 10.0

        rng = int(st.get("rng", -1))
        if 0 <= rng <= 2045:
            self.bcan_range_km = rng
        avgu = int(st.get("avgu", -1))
        drv_u = int(st.get("drvu", -1))
        rngu = int(st.get("rngu", -1))
        fuel_u_can = avgu if 0 <= avgu <= 3 else (drv_u if 0 <= drv_u <= 3 else -1)
        if AppLocale.update_car_can_units(rngu, fuel_u_can):
            self._apply_locale_and_units_ui()
        trip_avg = self._bcan_fuel_to_kml(int(st.get("avg10", 0)), avgu if avgu >= 0 else 3)
        if trip_avg > 0.1:
            self.bcan_trip_avg_kml = trip_avg
            self.last_avg_val = trip_avg
            self.last_avg_str = f"{trip_avg:.1f}"
        d_avg = self._bcan_fuel_to_kml(int(st.get("davg10", 0)), drv_u if drv_u >= 0 else 3)
        if d_avg > 0.1:
            self.bcan_drive_avg_kml = d_avg
        p_avg = self._bcan_fuel_to_kml(int(st.get("pavg10", 0)), drv_u if drv_u >= 0 else 3)
        if p_avg > 0.1:
            self.bcan_prev_avg_kml = p_avg

        self.car_status_view.update_bcan_fuel(self.bcan_range_km, self.last_avg_str)
        self.car_status_view.update_state(st)
        self._push_fuel_widget()

    def show_waiting_state(self) -> None:
        self.sclass_sensors_view.set_waiting()
        self._update_trip_ui(0.0, "---", 0.0)
        self.car_status_view.update_telemetry("---", self.last_avg_str, self._effective_trip_a_km(), "---", "---", "---", False)
        self.set_bus_errors(True, True)

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)


# ==============================================================================
# Separat Test-Knappe Vindue (Kontrolpanel til alle funktioner)
# ==============================================================================

class TestControlWindow(QMainWindow):
    def __init__(self, screen: HondaConnectScreen):
        super().__init__()
        self.screen = screen
        self.setWindowTitle("HR-V Dash — Test-Kontrolpanel")
        self.resize(470, 680)
        self.setStyleSheet("""
            QMainWindow, QWidget { background-color: #121722; color: #E2ECFF; font-size: 12px; }
            QGroupBox {
                border: 1px solid #2A3A5E; border-radius: 6px; margin-top: 10px;
                padding: 8px 6px 6px 6px; font-weight: bold; color: #78BCFF;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
            QPushButton {
                background-color: #1B2B4B; border: 1px solid #385898; border-radius: 4px;
                padding: 5px 8px; color: #FFFFFF; font-weight: bold;
            }
            QPushButton:hover { background-color: #254078; border-color: #69AEFF; }
            QPushButton:checked { background-color: #2956C2; border-color: #38D9FF; }
            QTabWidget::pane { border: 1px solid #2A3A5E; border-radius: 4px; }
            QTabBar::tab { background: #162038; color: #9EB8E8; padding: 6px 10px; border: 1px solid #2A3A5E; }
            QTabBar::tab:selected { background: #2956C2; color: #FFFFFF; font-weight: bold; }
            QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #19243D; border: 1px solid #385898; border-radius: 4px; padding: 3px;
            }
        """)

        self.auto_drive_phase = 0.0
        self.sim_timeout = False
        self.udp_sock: socket.socket | None = None
        self.udp_live_enabled = False

        # Simulerede OBD fejlkoder pr. modul
        self.sim_dtcs: dict[str, list[str]] = {
            "10": ["P0300", "P0420"],
            "29": ["C0031"],
            "30": [],
            "53": [],
            "60": [],
            "B1": [],
            "B4": ["U0100"],
        }
        self._scan_queue: list[int] = []
        self._scan_timer = QTimer(self)
        self._scan_timer.timeout.connect(self._on_sim_scan_step)

        self._build_ui()
        self.screen.uds_command_requested.connect(self._handle_uds_command)

        # Opdateringstimer (~10 Hz, så Trip, grafer og animationer kører flydende)
        self._feed_timer = QTimer(self)
        self._feed_timer.timeout.connect(self._on_feed_tick)
        self._feed_timer.start(100)

        # Start med "Landevej 80 km/t" preset så der er pæne live-data med det samme
        self._apply_preset_road()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(6)

        # --- Hurtige Scenarier + Radio Hardware-knapper ---
        gb_presets = QGroupBox("Hurtige scenarier & radio-knapper")
        pg = QGridLayout(gb_presets)
        pg.setSpacing(5)

        presets = [
            ("Parkeret", self._apply_preset_parked),
            ("Tomgang", self._apply_preset_idle),
            ("Landevej 80", self._apply_preset_road),
            ("Motorvej 130", self._apply_preset_highway),
            ("Nat & Regn", self._apply_preset_night_rain),
            ("Alt Åbent", self._apply_preset_all_open),
            ("Overophedning!", self._apply_preset_overheat),
            ("Bakgear", self._apply_preset_reverse),
        ]
        for idx, (label, fn) in enumerate(presets):
            b = QPushButton(label)
            b.clicked.connect(fn)
            pg.addWidget(b, idx // 4, idx % 4)

        row_hw = QHBoxLayout()
        self.chk_auto_drive = QCheckBox("Auto-kørsel")
        self.chk_auto_drive.setChecked(True)
        row_hw.addWidget(self.chk_auto_drive)

        self.chk_fcan_err = QCheckBox("F-CAN fejl")
        self.chk_fcan_err.toggled.connect(self._update_bus_error_badges)
        row_hw.addWidget(self.chk_fcan_err)

        self.chk_bcan_err = QCheckBox("B-CAN fejl")
        self.chk_bcan_err.toggled.connect(self._update_bus_error_badges)
        row_hw.addWidget(self.chk_bcan_err)

        self.chk_timeout = QCheckBox("ESP32 timeout")
        self.chk_timeout.toggled.connect(self._on_timeout_toggled)
        row_hw.addWidget(self.chk_timeout)

        self.chk_udp_live = QCheckBox("UDP 4210")
        self.chk_udp_live.setToolTip("Lyt på ægte ESP32 UDP-pakker på port 4210 i stedet for simulering")
        self.chk_udp_live.toggled.connect(self._on_udp_live_toggled)
        row_hw.addWidget(self.chk_udp_live)
        pg.addLayout(row_hw, 2, 0, 1, 4)

        hw_btns = QHBoxLayout()
        b_menu = QPushButton("Tryk MENU-knap (M)")
        b_menu.clicked.connect(self.screen.press_menu_button)
        b_back = QPushButton("Tryk TILBAGE-knap (Esc)")
        b_back.clicked.connect(self.screen.press_back_button)
        hw_btns.addWidget(b_menu)
        hw_btns.addWidget(b_back)
        pg.addLayout(hw_btns, 3, 0, 1, 4)

        v.addWidget(gb_presets)

        # --- Detaljerede kontrol-faner ---
        tabs = QTabWidget()
        tabs.addTab(self._build_tab_can(), "Døre / Lys / CAN")
        tabs.addTab(self._build_tab_climate(), "Klima & Odo")
        tabs.addTab(self._build_tab_sensors(), "14 Sensorer")
        tabs.addTab(self._build_tab_obd(), "OBD Fejl")
        v.addWidget(tabs, 1)

    def _build_tab_can(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)

        # 6 døre + motorhjelm
        gb_doors = QGroupBox("Døre, Bagklap & Motorhjelm (64 billeder)")
        dg = QGridLayout(gb_doors)
        self.chk_fl = QCheckBox("Førerdør (FL)")
        self.chk_fr = QCheckBox("Passagerdør (FR)")
        self.chk_rl = QCheckBox("Bagdør V (RL)")
        self.chk_rr = QCheckBox("Bagdør H (RR)")
        self.chk_tr = QCheckBox("Bagklap (TR)")
        self.chk_hd = QCheckBox("Motorhjelm (HD)")
        for idx, cb in enumerate([self.chk_fl, self.chk_fr, self.chk_rl, self.chk_rr, self.chk_tr, self.chk_hd]):
            cb.toggled.connect(self._push_now)
            dg.addWidget(cb, idx // 3, idx % 3)

        b_open_all = QPushButton("Åbn alle 6")
        b_close_all = QPushButton("Luk alle")
        b_open_all.clicked.connect(lambda: self._set_all_doors(True))
        b_close_all.clicked.connect(lambda: self._set_all_doors(False))
        dg.addWidget(b_open_all, 2, 0)
        dg.addWidget(b_close_all, 2, 1)

        self.cmb_theme = QComboBox()
        self.cmb_theme.addItems([
            "Tema: Black Solid (Koenigsegg/Pagani)",
            "Tema: LCARS (Star Trek)",
            "Tema: Jul (Rudolf HR-V)",
            "Tema: X-Ray Neon (MBUX)",
        ])
        _theme_list = ("black_solid", "lcars", "xmas", "xray")
        self.cmb_theme.currentIndexChanged.connect(
            lambda idx: self.screen.set_app_theme(_theme_list[idx] if 0 <= idx < len(_theme_list) else "black_solid")
        )
        self.screen.car_status_view.theme_changed.connect(
            lambda t: (
                self.cmb_theme.blockSignals(True),
                self.cmb_theme.setCurrentIndex(_theme_list.index(t) if t in _theme_list else 0),
                self.cmb_theme.blockSignals(False),
            )
        )
        dg.addWidget(self.cmb_theme, 2, 2)
        v.addWidget(gb_doors)

        # Lys, Tågelys, Blink, Visker
        gb_light = QGroupBox("Lys, Blink & Viskere")
        lg = QGridLayout(gb_light)
        lg.addWidget(QLabel("Forlygter:"), 0, 0)
        self.cmb_light = QComboBox()
        self.cmb_light.addItems(["0: Slukket", "1: Parkering", "2: Nærlys", "3: Fjernlys"])
        self.cmb_light.currentIndexChanged.connect(self._push_now)
        lg.addWidget(self.cmb_light, 0, 1, 1, 2)

        self.chk_ffog = QCheckBox("Tågelys For")
        self.chk_rfog = QCheckBox("Tågelys Bag")
        self.chk_ffog.toggled.connect(self._push_now)
        self.chk_rfog.toggled.connect(self._push_now)
        lg.addWidget(self.chk_ffog, 1, 0)
        lg.addWidget(self.chk_rfog, 1, 1)

        self.chk_bl = QCheckBox("Blink Venstre")
        self.chk_br = QCheckBox("Blink Højre")
        b_hazard = QPushButton("Katastrofeblink")
        b_hazard.clicked.connect(self._toggle_hazard)
        self.chk_bl.toggled.connect(self._push_now)
        self.chk_br.toggled.connect(self._push_now)
        lg.addWidget(self.chk_bl, 2, 0)
        lg.addWidget(self.chk_br, 2, 1)
        lg.addWidget(b_hazard, 2, 2)

        lg.addWidget(QLabel("Visker:"), 3, 0)
        self.cmb_wiper = QComboBox()
        self.cmb_wiper.addItems(["0: Slukket", "1: Auto", "2: Lav", "3: Høj"])
        self.cmb_wiper.currentIndexChanged.connect(self._push_now)
        lg.addWidget(self.cmb_wiper, 3, 1, 1, 2)
        v.addWidget(gb_light)

        # Pedaler, EPB, Bakgear
        gb_drv = QGroupBox("Kobling, Bremse, Håndbremse & Bakgear")
        drg = QGridLayout(gb_drv)

        drg.addWidget(QLabel("Kobling:"), 0, 0)
        self.sl_clutch = QSlider(Qt.Orientation.Horizontal)
        self.sl_clutch.setRange(0, 100)
        self.lbl_clutch = QLabel("0 %")
        self.sl_clutch.valueChanged.connect(lambda val: (self.lbl_clutch.setText(f"{val} %"), self._push_now()))
        drg.addWidget(self.sl_clutch, 0, 1)
        drg.addWidget(self.lbl_clutch, 0, 2)

        self.chk_brake = QCheckBox("Bremse aktiv")
        self.chk_brake.toggled.connect(self._push_now)
        drg.addWidget(self.chk_brake, 1, 0)
        self.sl_brkp = QSlider(Qt.Orientation.Horizontal)
        self.sl_brkp.setRange(101, 280)
        self.sl_brkp.setValue(155)
        self.lbl_brkp = QLabel("54")
        self.sl_brkp.valueChanged.connect(lambda val: (self.lbl_brkp.setText(f"{val - 101}"), self._push_now()))
        drg.addWidget(self.sl_brkp, 1, 1)
        drg.addWidget(self.lbl_brkp, 1, 2)

        drg.addWidget(QLabel("Håndbremse (EPB):"), 2, 0)
        self.cmb_epb = QComboBox()
        self.cmb_epb.addItems(["0: Sluppet", "1: Trækker...", "2: Slipper...", "3: Trukket"])
        self.cmb_epb.currentIndexChanged.connect(self._push_now)
        drg.addWidget(self.cmb_epb, 2, 1)

        self.chk_rev = QCheckBox("Bakgear")
        self.chk_rev.toggled.connect(self._push_now)
        drg.addWidget(self.chk_rev, 2, 2)
        v.addWidget(gb_drv)

        v.addStretch(1)
        return w

    def _build_tab_climate(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)

        gb_c = QGroupBox("Klima (B-CAN)")
        cg = QGridLayout(gb_c)

        self.chk_has_clim = QCheckBox("Klima-data aktiv")
        self.chk_has_clim.setChecked(True)
        self.chk_has_clim.toggled.connect(self._push_now)
        cg.addWidget(self.chk_has_clim, 0, 0, 1, 2)

        cg.addWidget(QLabel("Blæser (0-7):"), 1, 0)
        self.sp_fan = QSpinBox()
        self.sp_fan.setRange(0, 7)
        self.sp_fan.setValue(3)
        self.sp_fan.valueChanged.connect(self._push_now)
        cg.addWidget(self.sp_fan, 1, 1)

        cg.addWidget(QLabel("Temp Venstre (°C):"), 2, 0)
        self.sp_tl = QDoubleSpinBox()
        self.sp_tl.setRange(15.0, 30.0)
        self.sp_tl.setSingleStep(0.5)
        self.sp_tl.setValue(21.5)
        self.sp_tl.valueChanged.connect(self._push_now)
        cg.addWidget(self.sp_tl, 2, 1)

        cg.addWidget(QLabel("Temp Højre (°C):"), 3, 0)
        self.sp_tr = QDoubleSpinBox()
        self.sp_tr.setRange(15.0, 30.0)
        self.sp_tr.setSingleStep(0.5)
        self.sp_tr.setValue(22.0)
        self.sp_tr.valueChanged.connect(self._push_now)
        cg.addWidget(self.sp_tr, 3, 1)

        cg.addWidget(QLabel("A/C / Tilstand:"), 4, 0)
        self.cmb_ac = QComboBox()
        self.cmb_ac.addItem("AUTO (0x80)", (0, 0x80))
        self.cmb_ac.addItem("A/C ON (0x20)", (0, 0x20))
        self.cmb_ac.addItem("A/C OFF (0x10)", (0, 0x10))
        self.cmb_ac.addItem("DEFROST (0xF0)", (0xF0, 0x20))
        self.cmb_ac.currentIndexChanged.connect(self._push_now)
        cg.addWidget(self.cmb_ac, 4, 1)

        self.chk_sync = QCheckBox("SYNC (samme temp)")
        self.chk_recirc = QCheckBox("Recirkulation (REC)")
        self.chk_reardef = QCheckBox("Elbagrude (BAGR.)")
        for cb in (self.chk_sync, self.chk_recirc, self.chk_reardef):
            cb.toggled.connect(self._push_now)
        cg.addWidget(self.chk_sync, 5, 0)
        cg.addWidget(self.chk_recirc, 5, 1)
        cg.addWidget(self.chk_reardef, 6, 0)
        v.addWidget(gb_c)

        gb_s = QGroupBox("Sædevarme & Kilometertæller")
        sg = QGridLayout(gb_s)
        sg.addWidget(QLabel("Sædevarme Venstre:"), 0, 0)
        self.cmb_shl = QComboBox()
        self.cmb_shl.addItems(["0: Slukket", "1: LO", "2: HI"])
        self.cmb_shl.currentIndexChanged.connect(self._push_now)
        sg.addWidget(self.cmb_shl, 0, 1)

        sg.addWidget(QLabel("Sædevarme Højre:"), 1, 0)
        self.cmb_shr = QComboBox()
        self.cmb_shr.addItems(["0: Slukket", "1: LO", "2: HI"])
        self.cmb_shr.currentIndexChanged.connect(self._push_now)
        sg.addWidget(self.cmb_shr, 1, 1)

        sg.addWidget(QLabel("Odometer (km):"), 2, 0)
        self.sp_odo = QSpinBox()
        self.sp_odo.setRange(0, 999999)
        self.sp_odo.setValue(142350)
        self.sp_odo.valueChanged.connect(self._push_now)
        sg.addWidget(self.sp_odo, 2, 1)

        sg.addWidget(QLabel("Bil Trip A (km):"), 3, 0)
        self.sp_trpa = QDoubleSpinBox()
        self.sp_trpa.setRange(0.0, 9999.9)
        self.sp_trpa.setSingleStep(0.5)
        self.sp_trpa.setValue(84.6)
        self.sp_trpa.valueChanged.connect(self._push_now)
        sg.addWidget(self.sp_trpa, 3, 1)

        sg.addWidget(QLabel("B-CAN Rækkevidde (km):"), 4, 0)
        self.sp_rng = QSpinBox()
        self.sp_rng.setRange(0, 2045)
        self.sp_rng.setValue(675)
        self.sp_rng.valueChanged.connect(self._push_now)
        sg.addWidget(self.sp_rng, 4, 1)

        sg.addWidget(QLabel("B-CAN Trip A (L/100km):"), 5, 0)
        self.sp_avg = QDoubleSpinBox()
        self.sp_avg.setRange(0.0, 30.0)
        self.sp_avg.setSingleStep(0.1)
        self.sp_avg.setValue(5.7)
        self.sp_avg.valueChanged.connect(self._push_now)
        sg.addWidget(self.sp_avg, 5, 1)

        sg.addWidget(QLabel("B-CAN Enheder (AUTO test):"), 6, 0)
        self.cmb_can_units = QComboBox()
        self.cmb_can_units.addItem("EU: km + km/L", (0, 0))
        self.cmb_can_units.addItem("EU: km + L/100km", (0, 3))
        self.cmb_can_units.addItem("UK: miles + MPG UK", (1, 2))
        self.cmb_can_units.addItem("US: miles + MPG US", (1, 1))
        self.cmb_can_units.currentIndexChanged.connect(self._push_now)
        sg.addWidget(self.cmb_can_units, 6, 1)
        v.addWidget(gb_s)

        v.addStretch(1)
        return w

    def _build_tab_sensors(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        g = QGridLayout(inner)
        g.setSpacing(5)

        # (min, max, scale, default, unit)
        specs = [
            (0, 7000, 1.0, 2100, "o/min"),     # 0 RPM
            (0, 130, 1.0, 88, "°C"),           # 1 Kølevand
            (100, 160, 0.1, 142, "V"),         # 2 Batteri
            (0, 100, 1.0, 38, "%"),            # 3 Belastning
            (0, 210, 1.0, 80, "km/t"),         # 4 Hastighed
            (-10, 80, 1.0, 24, "°C"),          # 5 Indsugning
            (0, 1200, 0.1, 165, "g/s"),        # 6 MAF
            (0, 100, 1.0, 26, "%"),            # 7 Gasspjæld
            (20, 250, 0.01, 102, "bar"),       # 8 MAP
            (0, 2000, 1.0, 480, "bar"),        # 9 Rail-tryk
            (100, 950, 1.0, 460, "°C"),        # 10 Katalysator
            (0, 100, 1.0, 12, "%"),            # 11 EGR
            (-250, 250, 0.1, 12, "%"),         # 12 STFT
            (-250, 250, 0.1, -8, "%"),         # 13 LTFT
        ]

        self.sensor_sliders: list[tuple[QSlider, float, QLabel, str]] = []
        for idx, (mn, mx, scale, default, unit) in enumerate(specs):
            g.addWidget(QLabel(SENSOR_NAMES[idx]), idx, 0)
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(mn, mx)
            sl.setValue(default)
            lbl = QLabel()
            lbl.setFixedWidth(78)
            lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            def _update_lbl(val: int, sc=scale, lb=lbl, un=unit):
                if sc == 0.01:
                    lb.setText(f"{val * sc:.2f} {un}")
                elif sc == 0.1:
                    lb.setText(f"{val * sc:.1f} {un}")
                else:
                    lb.setText(f"{val:.0f} {un}")

            _update_lbl(default)
            sl.valueChanged.connect(lambda val, fn=_update_lbl: (fn(val), self._push_now()))
            g.addWidget(sl, idx, 1)
            g.addWidget(lbl, idx, 2)
            self.sensor_sliders.append((sl, scale, lbl, unit))

        scroll.setWidget(inner)
        return scroll

    def _build_tab_obd(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)

        gb = QGroupBox("Simulerede OBD / UDS fejlkoder")
        vl = QVBoxLayout(gb)
        vl.addWidget(QLabel(
            "Vælg hvordan de 7 Honda-moduler svarer når du klikker\n"
            "'Læs modul', 'Scan alle 7' eller 'Slet fejl' på radio-skærmen:"
        ))

        self.cmb_obd_scenario = QComboBox()
        self.cmb_obd_scenario.addItems([
            "Blandet: Fejl i Motor (P0300, P0420), ABS (C0031) & Radar (U0100)",
            "Alt OK: Ingen fejl i nogen af de 7 moduler",
            "Blandet + 1 modul uden svar (INGEN_SVAR på 0xB4)",
        ])
        self.cmb_obd_scenario.currentIndexChanged.connect(self._apply_obd_scenario)
        vl.addWidget(self.cmb_obd_scenario)

        self.chk_clear_ok = QCheckBox("Tillad 'Slet fejl' (tænding på / motor slukket)")
        self.chk_clear_ok.setChecked(True)
        vl.addWidget(self.chk_clear_ok)

        b_jump_obd = QPushButton("Åbn OBD FEJL-siden på skærmen")
        b_jump_obd.clicked.connect(self.screen.open_obd_page)
        vl.addWidget(b_jump_obd)

        v.addWidget(gb)
        v.addStretch(1)
        return w

    # --- Helpers & presets ---

    def _set_all_doors(self, opened: bool) -> None:
        for cb in (self.chk_fl, self.chk_fr, self.chk_rl, self.chk_rr, self.chk_tr, self.chk_hd):
            cb.setChecked(opened)

    def _toggle_hazard(self) -> None:
        on = not (self.chk_bl.isChecked() and self.chk_br.isChecked())
        self.chk_bl.setChecked(on)
        self.chk_br.setChecked(on)

    def _set_sensor(self, idx: int, real_value: float) -> None:
        sl, scale, _, _ = self.sensor_sliders[idx]
        sl.blockSignals(True)
        sl.setValue(int(round(real_value / scale)))
        sl.blockSignals(False)
        val = sl.value()
        lbl = self.sensor_sliders[idx][2]
        unit = self.sensor_sliders[idx][3]
        if scale == 0.01:
            lbl.setText(f"{val * scale:.2f} {unit}")
        elif scale == 0.1:
            lbl.setText(f"{val * scale:.1f} {unit}")
        else:
            lbl.setText(f"{val:.0f} {unit}")

    def _apply_preset_parked(self) -> None:
        self.chk_auto_drive.setChecked(False)
        self._set_all_doors(False)
        self.cmb_light.setCurrentIndex(0)
        self.chk_ffog.setChecked(False)
        self.chk_rfog.setChecked(False)
        self.chk_bl.setChecked(False)
        self.chk_br.setChecked(False)
        self.cmb_wiper.setCurrentIndex(0)
        self.sl_clutch.setValue(0)
        self.chk_brake.setChecked(False)
        self.cmb_epb.setCurrentIndex(3)
        self.chk_rev.setChecked(False)
        self.sp_fan.setValue(0)
        self.cmb_shl.setCurrentIndex(0)
        self.cmb_shr.setCurrentIndex(0)
        for i, val in enumerate([0, 42, 12.4, 0, 0, 18, 0.0, 0, 1.00, 0, 120, 0, 0.0, 0.0]):
            self._set_sensor(i, val)
        self._push_now()

    def _apply_preset_idle(self) -> None:
        self.chk_auto_drive.setChecked(False)
        self._set_all_doors(False)
        self.cmb_light.setCurrentIndex(1)
        self.chk_ffog.setChecked(False)
        self.chk_rfog.setChecked(False)
        self.chk_bl.setChecked(False)
        self.chk_br.setChecked(False)
        self.cmb_wiper.setCurrentIndex(0)
        self.sl_clutch.setValue(0)
        self.chk_brake.setChecked(True)
        self.sl_brkp.setValue(140)
        self.cmb_epb.setCurrentIndex(0)
        self.chk_rev.setChecked(False)
        self.sp_fan.setValue(2)
        for i, val in enumerate([780, 88, 14.2, 18, 0, 28, 2.6, 13, 0.34, 340, 380, 0, 0.8, -0.5]):
            self._set_sensor(i, val)
        self._push_now()

    def _apply_preset_road(self) -> None:
        self._set_all_doors(False)
        self.cmb_light.setCurrentIndex(2)
        self.chk_ffog.setChecked(False)
        self.chk_rfog.setChecked(False)
        self.chk_bl.setChecked(False)
        self.chk_br.setChecked(False)
        self.cmb_wiper.setCurrentIndex(0)
        self.sl_clutch.setValue(0)
        self.chk_brake.setChecked(False)
        self.cmb_epb.setCurrentIndex(0)
        self.chk_rev.setChecked(False)
        self.chk_has_clim.setChecked(True)
        self.sp_fan.setValue(3)
        self.sp_tl.setValue(21.5)
        self.sp_tr.setValue(21.5)
        self.chk_sync.setChecked(True)
        self.cmb_ac.setCurrentIndex(0)
        self.cmb_shl.setCurrentIndex(0)
        self.cmb_shr.setCurrentIndex(0)
        for i, val in enumerate([2100, 89, 14.3, 38, 80, 22, 14.2, 26, 0.68, 520, 470, 14, 1.2, -0.8]):
            self._set_sensor(i, val)
        self._push_now()

    def _apply_preset_highway(self) -> None:
        self._set_all_doors(False)
        self.cmb_light.setCurrentIndex(2)
        self.chk_ffog.setChecked(False)
        self.chk_rfog.setChecked(False)
        self.chk_bl.setChecked(False)
        self.chk_br.setChecked(False)
        self.cmb_wiper.setCurrentIndex(0)
        self.chk_brake.setChecked(False)
        self.cmb_epb.setCurrentIndex(0)
        self.chk_rev.setChecked(False)
        for i, val in enumerate([3450, 93, 14.4, 68, 130, 25, 31.5, 48, 0.96, 890, 640, 8, 2.3, -1.1]):
            self._set_sensor(i, val)
        self._push_now()

    def _apply_preset_night_rain(self) -> None:
        self._set_all_doors(False)
        self.cmb_light.setCurrentIndex(3)
        self.chk_ffog.setChecked(True)
        self.chk_rfog.setChecked(True)
        self.chk_bl.setChecked(True)
        self.chk_br.setChecked(False)
        self.cmb_wiper.setCurrentIndex(3)
        self.chk_brake.setChecked(True)
        self.sl_brkp.setValue(210)
        self.sl_clutch.setValue(65)
        self.cmb_epb.setCurrentIndex(0)
        self.chk_rev.setChecked(False)
        self.chk_has_clim.setChecked(True)
        self.sp_fan.setValue(5)
        self.sp_tl.setValue(22.5)
        self.sp_tr.setValue(21.0)
        self.chk_sync.setChecked(False)
        self.cmb_ac.setCurrentIndex(3)  # DEFROST
        self.chk_reardef.setChecked(True)
        self.cmb_shl.setCurrentIndex(2)
        self.cmb_shr.setCurrentIndex(1)
        self.screen.select_tab(0)
        self._push_now()

    def _apply_preset_all_open(self) -> None:
        self.chk_auto_drive.setChecked(False)
        self._set_all_doors(True)
        self.cmb_light.setCurrentIndex(1)
        self.cmb_epb.setCurrentIndex(3)
        self.chk_brake.setChecked(False)
        self.screen.select_tab(0)
        self._push_now()

    def _apply_preset_overheat(self) -> None:
        self.chk_auto_drive.setChecked(False)
        self._set_sensor(0, 2800)
        self._set_sensor(1, 112)
        self._set_sensor(2, 13.1)
        self._set_sensor(4, 55)
        self.screen.select_tab(0)
        self._push_now()

    def _apply_preset_reverse(self) -> None:
        self.chk_auto_drive.setChecked(False)
        self._set_all_doors(False)
        self.chk_rev.setChecked(True)
        self.sl_clutch.setValue(45)
        self.chk_brake.setChecked(True)
        self.sl_brkp.setValue(145)
        self.cmb_epb.setCurrentIndex(0)
        self.cmb_light.setCurrentIndex(2)
        self._set_sensor(0, 1150)
        self._set_sensor(4, 8)
        self.screen.select_tab(0)
        self._push_now()

    def _apply_obd_scenario(self, idx: int) -> None:
        if idx == 0:
            self.sim_dtcs = {"10": ["P0300", "P0420"], "29": ["C0031"], "30": [], "53": [], "60": [], "B1": [], "B4": ["U0100"]}
        elif idx == 1:
            self.sim_dtcs = {a: [] for a in MODULE_ADDRS}
        else:
            self.sim_dtcs = {"10": ["P0171"], "29": [], "30": [], "53": [], "60": [], "B1": [], "B4": ["INGEN_SVAR"]}

    def _update_bus_error_badges(self) -> None:
        if self.sim_timeout:
            self.screen.set_bus_errors(True, True)
        else:
            self.screen.set_bus_errors(self.chk_fcan_err.isChecked(), self.chk_bcan_err.isChecked())

    def _on_timeout_toggled(self, checked: bool) -> None:
        self.sim_timeout = checked
        if checked:
            self.screen.show_waiting_state()
        else:
            self._update_bus_error_badges()
            self._push_now()

    def _on_udp_live_toggled(self, checked: bool) -> None:
        self.udp_live_enabled = checked
        if self.udp_sock is not None:
            try:
                self.udp_sock.close()
            except Exception:
                pass
            self.udp_sock = None
        if checked:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("0.0.0.0", 4210))
                s.setblocking(False)
                self.udp_sock = s
                self.screen.show_waiting_state()
            except OSError as exc:
                QMessageBox.warning(self, "UDP 4210 fejl", f"Kunne ikke binde til UDP port 4210:\n{exc}")
                self.chk_udp_live.setChecked(False)

    # --- Simuleret UDS-svar ---

    def _handle_uds_command(self, cmd: str) -> None:
        if cmd == "UDS_SCAN_ALL":
            self._scan_queue = list(range(len(MODULE_ADDRS)))
            self._scan_timer.start(350)
        elif cmd.startswith("UDS_READ:"):
            addr = cmd.split(":", 1)[1].strip().upper()
            QTimer.singleShot(350, lambda a=addr: self._emit_sim_uds_res(a))
        elif cmd.startswith("UDS_CLEAR:"):
            addr = cmd.split(":", 1)[1].strip().upper()
            def _do_clear(a=addr):
                if self.chk_clear_ok.isChecked():
                    self.sim_dtcs[a] = []
                    self.screen.handle_uds_payload(f"UDS_CLR:{a}:OK")
                else:
                    self.screen.handle_uds_payload(f"UDS_CLR:{a}:AFVIST")
            QTimer.singleShot(450, _do_clear)

    def _emit_sim_uds_res(self, addr: str) -> None:
        codes = self.sim_dtcs.get(addr, [])
        if not codes:
            self.screen.handle_uds_payload(f"UDS_RES:{addr}:INGEN")
        elif codes == ["INGEN_SVAR"]:
            self.screen.handle_uds_payload(f"UDS_RES:{addr}:INGEN_SVAR")
        else:
            self.screen.handle_uds_payload(f"UDS_RES:{addr}:{','.join(codes)}")
        self.screen.handle_uds_payload("SCAN_DONE")

    def _on_sim_scan_step(self) -> None:
        if not self._scan_queue:
            self._scan_timer.stop()
            self.screen.handle_uds_payload("SCAN_DONE")
            return
        idx = self._scan_queue.pop(0)
        addr = MODULE_ADDRS[idx]
        total = len(MODULE_ADDRS)
        self.screen.handle_uds_payload(f"SCAN_PROG:{idx + 1}/{total}:{MODULE_NAMES[idx]}")
        codes = self.sim_dtcs.get(addr, [])
        if not codes:
            self.screen.handle_uds_payload(f"UDS_RES:{addr}:INGEN")
        elif codes == ["INGEN_SVAR"]:
            self.screen.handle_uds_payload(f"UDS_RES:{addr}:INGEN_SVAR")
        else:
            self.screen.handle_uds_payload(f"UDS_RES:{addr}:{','.join(codes)}")

    # --- Læs aktuel kontrol-tilstand og skub til 800x480 skærmen ---

    def _read_can_state(self) -> dict:
        cmod, cac = self.cmb_ac.currentData()
        epb_idx = self.cmb_epb.currentIndex()
        rngu, avgu = self.cmb_can_units.currentData() if hasattr(self, "cmb_can_units") else (0, 0)
        l100_val = max(0.5, self.sp_avg.value())
        kml_base = 100.0 / l100_val

        def _enc_fuel(kml_v: float, u: int) -> int:
            if u == 0:
                return int(round(kml_v * 10.0))
            if u == 1:
                return int(round(kml_v * AppLocale.KML_TO_MPG_US * 10.0))
            if u == 2:
                return int(round(kml_v * AppLocale.KML_TO_MPG_UK * 10.0))
            return int(round((100.0 / max(0.5, kml_v)) * 10.0))

        return {
            "bl": self.chk_bl.isChecked(),
            "br": self.chk_br.isChecked(),
            "wip": self.cmb_wiper.currentIndex(),
            "lgt": self.cmb_light.currentIndex(),
            "clu": self.sl_clutch.value(),
            "brk": self.chk_brake.isChecked(),
            "brkp": self.sl_brkp.value(),
            "epb": epb_idx == 3,
            "epbs": epb_idx,
            "rev": self.chk_rev.isChecked(),
            "fl": self.chk_fl.isChecked(),
            "fr": self.chk_fr.isChecked(),
            "rl": self.chk_rl.isChecked(),
            "rr": self.chk_rr.isChecked(),
            "tr": self.chk_tr.isChecked(),
            "hd": self.chk_hd.isChecked(),
            "ffog": self.chk_ffog.isChecked(),
            "rfog": self.chk_rfog.isChecked(),
            "shl": self.cmb_shl.currentIndex(),
            "shr": self.cmb_shr.currentIndex(),
            "odo": self.sp_odo.value(),
            "trpa": int(round(self.sp_trpa.value() * 10)),
            "rng": self.sp_rng.value(),
            "rngu": rngu,
            "avg10": _enc_fuel(kml_base, avgu),
            "avgu": avgu,
            "davg10": _enc_fuel(17.2, avgu),
            "pavg10": _enc_fuel(18.5, avgu),
            "drvu": avgu,
            "has_clim": self.chk_has_clim.isChecked(),
            "cfan": self.sp_fan.value(),
            "ctl": int(round(self.sp_tl.value() * 10)),
            "ctr": int(round(self.sp_tr.value() * 10)),
            "cmod": cmod,
            "cac": cac,
            "crec": self.chk_recirc.isChecked(),
            "cdef": self.chk_reardef.isChecked(),
            "csyn": self.chk_sync.isChecked(),
        }

    def _read_sensor_values(self) -> list[float]:
        return [sl.value() * scale for sl, scale, _, _ in self.sensor_sliders]

    def _push_now(self) -> None:
        if self.sim_timeout or self.udp_live_enabled:
            return
        self.screen.apply_can_state(self._read_can_state())
        self.screen.apply_sensor_values(self._read_sensor_values(), record_history=False)

    def _poll_live_udp(self) -> None:
        if self.udp_sock is None:
            return
        while True:
            try:
                data, _ = self.udp_sock.recvfrom(1024)
            except BlockingIOError:
                break
            except OSError:
                break
            payload = data.decode("utf-8", errors="replace").strip()
            if not payload:
                continue
            if payload.startswith(("SCAN_PROG:", "UDS_RES:", "UDS_CLR:")) or payload == "SCAN_DONE":
                self.screen.handle_uds_payload(payload)
            elif payload.startswith("FCAN:"):
                kv: dict[str, int] = {}
                for part in payload[5:].split(";"):
                    if "=" in part:
                        k, v = part.split("=", 1)
                        try:
                            kv[k.strip()] = int(v.strip())
                        except ValueError:
                            pass
                st = {
                    "bl": kv.get("BL", 0), "br": kv.get("BR", 0),
                    "wip": kv.get("WIP", 0), "lgt": kv.get("LGT", 0),
                    "clu": kv.get("CLU", 0), "brk": kv.get("BRK", 0),
                    "brkp": kv.get("BRKP", 0), "epb": kv.get("EPB", 0),
                    "epbs": kv.get("EPBS", 0), "rev": kv.get("REV", 0),
                    "fl": kv.get("FL", kv.get("DRV", 0)),
                    "fr": kv.get("FR", kv.get("PAS", 0)),
                    "rl": kv.get("RL", 0), "rr": kv.get("RR", 0),
                    "tr": kv.get("TR", kv.get("TRK", 0)),
                    "hd": kv.get("HD", kv.get("HOOD", 0)),
                    "ffog": kv.get("FFOG", 0), "rfog": kv.get("RFOG", 0),
                    "shl": kv.get("SHL", 0), "shr": kv.get("SHR", 0),
                    "odo": kv.get("ODO", 0), "trpa": kv.get("TRPA", 0),
                    "rng": kv.get("RNG", -1), "rngu": kv.get("RNGU", -1),
                    "avg10": kv.get("AVG10", 0), "avgu": kv.get("AVGU", -1),
                    "davg10": kv.get("DAVG10", 0), "pavg10": kv.get("PAVG10", 0),
                    "drvu": kv.get("DRVU", -1),
                    "cfan": kv.get("CFAN", 0), "ctl": kv.get("CTL", 0),
                    "ctr": kv.get("CTR", 0), "cmod": kv.get("CMOD", 0),
                    "cac": kv.get("CAC", 0), "crec": kv.get("CREC", 0),
                    "cdef": kv.get("CDEF", 0), "csyn": kv.get("CSYN", 0),
                }
                st["has_clim"] = bool(st["cfan"] > 0 or st["ctl"] > 0 or st["cmod"] != 0 or st["cac"] != 0 or st["cdef"] != 0)
                self.screen.apply_can_state(st)
            else:
                parts = payload.split(",")
                if len(parts) >= 14:
                    try:
                        vals = [float(x.strip()) for x in parts[:14]]
                        self.screen.apply_sensor_values(vals, record_history=True)
                    except ValueError:
                        pass

    def _on_feed_tick(self) -> None:
        if self.udp_live_enabled:
            self._poll_live_udp()
            return
        if self.sim_timeout:
            return

        if self.chk_auto_drive.isChecked():
            self.auto_drive_phase += 0.08
            s1 = math.sin(self.auto_drive_phase)
            s2 = math.sin(self.auto_drive_phase * 0.43 + 1.1)
            base_vals = self._read_sensor_values()
            vals = list(base_vals)
            # Blid realistisk variation omkring slider-værdierne
            if vals[0] > 200:
                vals[0] = max(650.0, vals[0] + s1 * 180.0 + s2 * 90.0)
            if vals[4] > 5:
                vals[4] = max(0.0, vals[4] + s2 * 6.0)
            if vals[6] > 0.5:
                vals[6] = max(0.5, vals[6] + s1 * 2.4)
            vals[3] = max(0.0, min(100.0, vals[3] + s1 * 8.0))
            vals[7] = max(0.0, min(100.0, vals[7] + s1 * 6.0))
            vals[8] = max(0.2, vals[8] + s1 * 0.08)
            vals[12] = vals[12] + math.sin(self.auto_drive_phase * 1.7) * 0.8
        else:
            vals = self._read_sensor_values()

        can_st = self._read_can_state()
        brake_bar = max(0.0, (float(can_st.get("brkp", 101)) - 101.0) * 0.2)
        steer_deg = math.sin(self.auto_drive_phase * 0.55) * 34.0 if self.chk_auto_drive.isChecked() else 0.0
        vals = list(vals[:14]) + [brake_bar, steer_deg]

        self.screen.apply_can_state(can_st)
        self.screen.apply_sensor_values(vals, record_history=True)


def main() -> int:
    app = QApplication(sys.argv)
    screen = HondaConnectScreen()
    controls = TestControlWindow(screen)

    # Luk kontrolpanel automatisk når hovedskærmen lukkes (og omvendt)
    screen.closed.connect(controls.close)

    # Placér de to vinduer pænt side om side på skærmen
    avail = app.primaryScreen().availableGeometry() if app.primaryScreen() else None
    if avail:
        total_w = screen.width() + 16 + controls.width()
        start_x = max(avail.left() + 12, avail.left() + (avail.width() - total_w) // 2)
        start_y = max(avail.top() + 24, avail.top() + (avail.height() - max(screen.height(), controls.height())) // 2)
        screen.move(start_x, start_y)
        controls.move(start_x + screen.width() + 16, start_y)

    screen.show()
    controls.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
