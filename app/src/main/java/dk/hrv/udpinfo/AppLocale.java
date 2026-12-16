package dk.hrv.udpinfo;

import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Flersprogs- og enhedssystem til HR-V Dash (Android 4.0.4 / API 15).
 *
 * Indeholder alle 27 sprog fra den originale Honda Connect-radio (InfoApp.apk)
 * plus "auto" (følger radioens system-sprog), samt automatisk/manuel omregning
 * mellem km/km/t <-> miles/mph og km/L <-> L/100km <-> MPG UK <-> MPG US.
 *
 * O(1) array-opslag med 0 allokeringer i onDraw() for flydende 60 fps på Tegra 3.
 */
public final class AppLocale {

    // === Sprog-konstanter ===
    public static final String LANG_AUTO = "auto";

    public static final String[] LANG_CODES = {
        "auto",
        "da", "en", "de", "sv", "nb", "nl", "fr", "es", "it", "pt",
        "pl", "fi", "cs", "sk", "hu", "ro", "hr", "sl", "sr", "bg",
        "el", "tr", "ru", "lt", "lv", "ar", "iw"
    };

    public static final String[] LANG_LABELS = {
        "AUTO (Radio)",
        "Dansk", "English", "Deutsch", "Svenska", "Norsk", "Nederlands",
        "Français", "Español", "Italiano", "Português", "Polski", "Suomi",
        "Čeština", "Slovenčina", "Magyar", "Română", "Hrvatski", "Slovenščina",
        "Srpski", "Български", "Ελληνικά", "Türkçe", "Русский", "Lietuvių",
        "Latviešu", "العربية", "עברית"
    };

    // === Enheds-konstanter ===
    public static final String DIST_AUTO = "auto";
    public static final String DIST_KM   = "km";
    public static final String DIST_MI   = "mi";

    public static final String FUEL_AUTO   = "auto";
    public static final String FUEL_KML    = "kml";
    public static final String FUEL_L100   = "l100";
    public static final String FUEL_MPG_UK = "mpg_uk";
    public static final String FUEL_MPG_US = "mpg_us";

    private static final double KM_TO_MI = 0.621371;
    private static final double KML_TO_MPG_UK = 2.82481;
    private static final double KML_TO_MPG_US = 2.35215;

    // === Tekst-nøgler (O(1) indeks) ===
    public static final int K_TAB_CAR = 0;
    public static final int K_TAB_SENSORS = 1;
    public static final int K_TAB_FUEL = 2;
    public static final int K_SETTINGS = 3;
    public static final int K_BACK = 4;
    public static final int K_SET_SUB = 5;
    public static final int K_SET_SOURCE = 6;
    public static final int K_SET_THEME = 7;
    public static final int K_SET_LANG = 8;
    public static final int K_SET_UNITS = 9;
    public static final int K_SET_FUEL_CORR = 10;
    public static final int K_SET_SYSTEM = 11;
    public static final int K_AUTO_START = 12;
    public static final int K_ON = 13;
    public static final int K_OFF = 14;
    public static final int K_RESET_TRIP = 15;
    public static final int K_TAP_RESET = 16;
    public static final int K_SPEED = 17;
    public static final int K_RPM = 18;
    public static final int K_COOLANT = 19;
    public static final int K_BATTERY = 20;
    public static final int K_LOAD = 21;
    public static final int K_INTAKE = 22;
    public static final int K_MAF = 23;
    public static final int K_THROTTLE = 24;
    public static final int K_MAP = 25;
    public static final int K_RAIL = 26;
    public static final int K_CATALYST = 27;
    public static final int K_EGR = 28;
    public static final int K_STFT = 29;
    public static final int K_LTFT = 30;
    public static final int K_BRAKE_PRESS = 31;
    public static final int K_STEER_ANGLE = 32;
    public static final int K_INSTANT = 33;
    public static final int K_AVG = 34;
    public static final int K_RANGE = 35;
    public static final int K_RANGE_SHORT = 36;
    public static final int K_TRIP_A = 37;
    public static final int K_TOTAL_KM = 38;
    public static final int K_THIS_DRIVE = 39;
    public static final int K_PREV_DRIVE = 40;
    public static final int K_USED = 41;
    public static final int K_FLOW = 42;
    public static final int K_WAITING = 43;
    public static final int K_IDLE = 44;
    public static final int K_ECO_OPT = 45;
    public static final int K_HIGH_CONS = 46;
    public static final int K_NORMAL_DRV = 47;
    public static final int K_DRIVE_CALC = 48;
    public static final int K_LIVE_CURVE = 49;
    public static final int K_CORR = 50;
    public static final int K_OBD_TITLE = 51;
    public static final int K_OBD_SCAN_ALL = 52;
    public static final int K_OBD_READ = 53;
    public static final int K_OBD_CLEAR = 54;
    public static final int K_OBD_READY = 55;
    public static final int K_OBD_ALL_OK = 56;
    public static final int K_OBD_FAULTS = 57;
    public static final int K_DOOR_OPEN = 58;
    public static final int K_DOORS_CLOSED = 59;
    public static final int K_LIGHTS_OFF = 60;
    public static final int K_LIGHTS_POS = 61;
    public static final int K_LIGHTS_LOW = 62;
    public static final int K_LIGHTS_HIGH = 63;
    public static final int K_REVERSE = 64;
    public static final int K_EPB = 65;
    public static final int K_BRAKE = 66;
    public static final int K_FOG_FRONT = 67;
    public static final int K_FOG_REAR = 68;
    public static final int K_REAR_DEF = 69;
    public static final int K_CLIMATE = 70;
    public static final int K_SEAT_L = 71;
    public static final int K_SEAT_R = 72;
    public static final int K_OPEN = 73;
    public static final int K_CLOSED = 74;
    public static final int K_MIN_LBL = 75;
    public static final int K_AVG_LBL = 76;
    public static final int K_MAX_LBL = 77;
    public static final int K_DIST_UNIT_LBL = 78;
    public static final int K_FUEL_UNIT_LBL = 79;
    public static final int K_SRC_ESP_INFO = 80;
    public static final int K_SRC_INT_INFO = 81;
    public static final int K_FUEL_HINT_ESP = 82;
    public static final int K_FUEL_HINT_INT = 83;
    public static final int K_CHOOSE_LANG = 84;
    public static final int K_TRIP_RESET_TOAST = 85;
    public static final int K_COUNT = 86;

    // Aktiv tilstand
    private static String langSetting = LANG_AUTO;
    private static String resolvedLang = "en";
    private static String[] activeStrings;

    private static String distSetting = DIST_AUTO;
    private static String fuelSetting = FUEL_AUTO;
    private static boolean carDistMiles = false;
    private static boolean hasCarDistUnit = false;
    private static int carFuelUnit = -1; // -1=ukendt, 0=km/L, 1=MPG_US, 2=MPG_UK, 3=L/100km

    private static final Map<String, String[]> DICT = new HashMap<String, String[]>();

    private static final String[] EN = {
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
        "Select language", "Trip reset"
    };

    private static final String[] DA = {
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
        "Vælg sprog", "Trip nulstillet"
    };

    private static String[] make(String... overrides) {
        String[] arr = new String[K_COUNT];
        System.arraycopy(EN, 0, arr, 0, K_COUNT);
        int n = Math.min(overrides.length, K_COUNT);
        for (int i = 0; i < n; i++) {
            if (overrides[i] != null && overrides[i].length() > 0) {
                arr[i] = overrides[i];
            }
        }
        return arr;
    }

    static {
        DICT.put("en", EN);
        DICT.put("da", DA);

        // Tysk (de)
        DICT.put("de", make(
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
            "Sprache wählen", "Trip zurückgesetzt"
        ));

        // Svensk (sv)
        DICT.put("sv", make(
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
            "Välj språk", "Trip nollställd"
        ));

        // Norsk (nb)
        DICT.put("nb", make(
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
            "Velg språk", "Trip nullstilt"
        ));

        // Hollandsk (nl)
        DICT.put("nl", make(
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
            "Kies taal", "Trip gereset"
        ));

        // Fransk (fr)
        DICT.put("fr", make(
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
            "Choisir la langue", "Trajet réinitialisé"
        ));

        // Spansk (es)
        DICT.put("es", make(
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
            "Seleccionar idioma", "Viaje reiniciado"
        ));

        // Italiensk (it)
        DICT.put("it", make(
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
            "Seleziona lingua", "Trip azzerato"
        ));

        // Portugisisk (pt)
        DICT.put("pt", make(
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
            "Escolher idioma", "Trip reiniciado"
        ));

        // Polsk (pl)
        DICT.put("pl", make(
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
            "Wybierz język", "Trip wyzerowany"
        ));

        // Finsk (fi)
        DICT.put("fi", make(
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
            "Valitse kieli", "Trip nollattu"
        ));

        // Tjekkisk (cs)
        DICT.put("cs", make(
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
            "Vyberte jazyk", "Trip vynulován"
        ));

        // Slovakisk (sk)
        DICT.put("sk", make(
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
            "Vyberte jazyk", "Trip vynulovaný"
        ));

        // Ungarsk (hu)
        DICT.put("hu", make(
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
            "Nyelv választása", "Trip nullázva"
        ));

        // Rumænsk (ro)
        DICT.put("ro", make(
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
            "Selectează limba", "Trip resetat"
        ));

        // Kroatisk (hr)
        DICT.put("hr", make(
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
            "Odaberi jezik", "Trip resetiran"
        ));

        // Slovensk (sl)
        DICT.put("sl", make(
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
            "Izberi jezik", "Trip ponastavljen"
        ));

        // Serbisk (sr)
        DICT.put("sr", make(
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
            "Izaberi jezik", "Trip resetovan"
        ));

        // Bulgarsk (bg)
        DICT.put("bg", make(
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
            "Избери език", "Trip нулиран"
        ));

        // Græsk (el)
        DICT.put("el", make(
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
            "Επιλογή γλώσσας", "Μηδενισμός Trip"
        ));

        // Tyrkisk (tr)
        DICT.put("tr", make(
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
            "Dil seçin", "Trip sıfırlandı"
        ));

        // Russisk (ru)
        DICT.put("ru", make(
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
            "Выберите язык", "Trip сброшен"
        ));

        // Litauisk (lt)
        DICT.put("lt", make(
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
            "Pasirinkite kalbą", "Trip nunulintas"
        ));

        // Lettisk (lv)
        DICT.put("lv", make(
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
            "Izvēlieties valodu", "Trip atiestatīts"
        ));

        // Arabisk (ar)
        DICT.put("ar", make(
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
            "اختر اللغة", "تم تصفير الرحلة"
        ));

        // Hebraisk (iw / he)
        DICT.put("iw", make(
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
            "בחר שפה", "נסיעה אופסה"
        ));

        setLanguage(LANG_AUTO);
    }

    private AppLocale() {}

    // === Sprog API ===

    public static void setLanguage(String code) {
        if (code == null || code.length() == 0) code = LANG_AUTO;
        langSetting = code;
        if (LANG_AUTO.equals(code)) {
            String sys = Locale.getDefault().getLanguage();
            if ("no".equals(sys)) sys = "nb";
            if ("he".equals(sys)) sys = "iw";
            resolvedLang = DICT.containsKey(sys) ? sys : "en";
        } else {
            String norm = "he".equals(code) ? "iw" : ("no".equals(code) ? "nb" : code);
            resolvedLang = DICT.containsKey(norm) ? norm : "en";
        }
        activeStrings = DICT.get(resolvedLang);
        if (activeStrings == null) activeStrings = EN;
    }

    public static String getLanguageSetting() {
        return langSetting;
    }

    public static String getResolvedLanguage() {
        return resolvedLang;
    }

    public static String getLanguageDisplayName(String code) {
        for (int i = 0; i < LANG_CODES.length; i++) {
            if (LANG_CODES[i].equals(code)) {
                if (i == 0) {
                    return "AUTO (" + getLanguageDisplayName(resolvedLang) + ")";
                }
                return LANG_LABELS[i];
            }
        }
        return "English";
    }

    public static String stepLanguage(int delta) {
        int idx = 0;
        for (int i = 0; i < LANG_CODES.length; i++) {
            if (LANG_CODES[i].equals(langSetting)) {
                idx = i;
                break;
            }
        }
        int next = (idx + delta + LANG_CODES.length) % LANG_CODES.length;
        setLanguage(LANG_CODES[next]);
        return langSetting;
    }

    public static String s(int key) {
        if (activeStrings != null && key >= 0 && key < activeStrings.length) {
            return activeStrings[key];
        }
        return (key >= 0 && key < EN.length) ? EN[key] : "";
    }

    // === Enheds API (AUTO fra CAN-bussen eller manuelt valg) ===

    public static void setDistanceUnitSetting(String mode) {
        if (DIST_KM.equals(mode) || DIST_MI.equals(mode)) {
            distSetting = mode;
        } else {
            distSetting = DIST_AUTO;
        }
    }

    public static String getDistanceUnitSetting() {
        return distSetting;
    }

    public static void setFuelUnitSetting(String mode) {
        if (FUEL_KML.equals(mode) || FUEL_L100.equals(mode)
                || FUEL_MPG_UK.equals(mode) || FUEL_MPG_US.equals(mode)) {
            fuelSetting = mode;
        } else {
            fuelSetting = FUEL_AUTO;
        }
    }

    public static String getFuelUnitSetting() {
        return fuelSetting;
    }

    /** Opdateres automatisk fra bilens B-CAN enheds-bits (0x12F96250 / 0x12F96150 / 0x12F96B50). */
    public static boolean updateCarCanUnits(int rangeUnitBit, int fuelUnitCode) {
        boolean changed = false;
        if (rangeUnitBit == 0 || rangeUnitBit == 1) {
            boolean mi = (rangeUnitBit == 1);
            if (!hasCarDistUnit || carDistMiles != mi) {
                hasCarDistUnit = true;
                carDistMiles = mi;
                changed = true;
            }
        }
        if (fuelUnitCode >= 0 && fuelUnitCode <= 3) {
            if (carFuelUnit != fuelUnitCode) {
                carFuelUnit = fuelUnitCode;
                changed = true;
            }
        }
        return changed;
    }

    public static boolean isMilesActive() {
        if (DIST_MI.equals(distSetting)) return true;
        if (DIST_KM.equals(distSetting)) return false;
        if (hasCarDistUnit) return carDistMiles;
        String country = Locale.getDefault().getCountry();
        return "US".equalsIgnoreCase(country) || "GB".equalsIgnoreCase(country);
    }

    public static String getEffectiveFuelUnit() {
        if (!FUEL_AUTO.equals(fuelSetting)) return fuelSetting;
        if (carFuelUnit == 0) return FUEL_KML;
        if (carFuelUnit == 1) return FUEL_MPG_US;
        if (carFuelUnit == 2) return FUEL_MPG_UK;
        if (carFuelUnit == 3) return FUEL_L100;
        return isMilesActive() ? FUEL_MPG_UK : FUEL_KML;
    }

    public static String speedUnit() {
        if (isMilesActive()) return "mph";
        return "da".equals(resolvedLang) || "nb".equals(resolvedLang) ? "km/t" : "km/h";
    }

    public static String speedUnitUpper() {
        return speedUnit().toUpperCase(Locale.US);
    }

    public static String distUnit() {
        return isMilesActive() ? "mi" : "km";
    }

    public static String distUnitUpper() {
        return isMilesActive() ? "MI" : "KM";
    }

    public static String rpmUnit() {
        return "da".equals(resolvedLang) ? "o/min" : "RPM";
    }

    public static String rpmUnitShort() {
        return "da".equals(resolvedLang) ? "o/m" : "rpm";
    }

    public static String fuelUnit() {
        String u = getEffectiveFuelUnit();
        if (FUEL_L100.equals(u)) return "L/100";
        if (FUEL_MPG_UK.equals(u) || FUEL_MPG_US.equals(u)) return "mpg";
        return "km/L";
    }

    public static String fuelUnitUpper() {
        String u = getEffectiveFuelUnit();
        if (FUEL_L100.equals(u)) return "L/100KM";
        if (FUEL_MPG_UK.equals(u)) return "MPG UK";
        if (FUEL_MPG_US.equals(u)) return "MPG US";
        return "KM/L";
    }

    public static String fuelModeShortLabel(String mode) {
        if (FUEL_AUTO.equals(mode)) return "AUTO (" + fuelUnit() + ")";
        if (FUEL_L100.equals(mode)) return "L/100km";
        if (FUEL_MPG_UK.equals(mode)) return "MPG UK";
        if (FUEL_MPG_US.equals(mode)) return "MPG US";
        return "km/L";
    }

    public static double convertSpeed(double kmh) {
        return isMilesActive() ? (kmh * KM_TO_MI) : kmh;
    }

    public static float convertSpeedF(float kmh) {
        return isMilesActive() ? (float) (kmh * KM_TO_MI) : kmh;
    }

    public static float speedMax() {
        return isMilesActive() ? 140f : 220f;
    }

    public static double convertDist(double km) {
        return isMilesActive() ? (km * KM_TO_MI) : km;
    }

    public static long convertDistLong(long km) {
        return isMilesActive() ? Math.round(km * KM_TO_MI) : km;
    }

    public static double convertFuelFromKmL(double kml) {
        if (kml <= 0.05) return 0.0;
        String u = getEffectiveFuelUnit();
        if (FUEL_L100.equals(u)) {
            return Math.min(99.9, 100.0 / kml);
        }
        if (FUEL_MPG_UK.equals(u)) {
            return Math.min(99.9, kml * KML_TO_MPG_UK);
        }
        if (FUEL_MPG_US.equals(u)) {
            return Math.min(99.9, kml * KML_TO_MPG_US);
        }
        return Math.min(99.9, kml);
    }

    public static String formatFuelFromKmL(double kml, boolean hasValue) {
        if (!hasValue || kml <= 0.05) return "---";
        return String.format(Locale.US, "%.1f", convertFuelFromKmL(kml));
    }

    public static float fuelScaleMax() {
        String u = getEffectiveFuelUnit();
        if (FUEL_L100.equals(u)) return 20f;
        if (FUEL_MPG_UK.equals(u)) return 85f;
        if (FUEL_MPG_US.equals(u)) return 70f;
        return 30f;
    }

    public static float fuelMidRef() {
        String u = getEffectiveFuelUnit();
        if (FUEL_L100.equals(u)) return 10f;
        if (FUEL_MPG_UK.equals(u)) return 40f;
        if (FUEL_MPG_US.equals(u)) return 35f;
        return 15f;
    }

    /** Returnerer 0..1 normaliseret bar-fraktion til forbrugsmålere. */
    public static float fuelBarFraction(double kml) {
        if (kml <= 0.05) return 0f;
        double disp = convertFuelFromKmL(kml);
        return (float) Math.max(0.0, Math.min(1.0, disp / fuelScaleMax()));
    }

    public static String getSensorName(int idx) {
        switch (idx) {
            case 0: return s(K_RPM);
            case 1: return s(K_COOLANT);
            case 2: return s(K_BATTERY);
            case 3: return s(K_LOAD);
            case 4: return s(K_SPEED);
            case 5: return s(K_INTAKE);
            case 6: return s(K_MAF);
            case 7: return s(K_THROTTLE);
            case 8: return s(K_MAP);
            case 9: return s(K_RAIL);
            case 10: return s(K_CATALYST);
            case 11: return s(K_EGR);
            case 12: return s(K_STFT);
            case 13: return s(K_LTFT);
            case 14: return s(K_BRAKE_PRESS);
            case 15: return s(K_STEER_ANGLE);
            default: return "";
        }
    }

    public static String getSensorUnit(int idx) {
        switch (idx) {
            case 0: return rpmUnit();
            case 1:
            case 5:
            case 10: return "°C";
            case 2: return "V";
            case 3:
            case 7:
            case 11:
            case 12:
            case 13: return "%";
            case 4: return speedUnit();
            case 6: return "g/s";
            case 8:
            case 9:
            case 14: return "bar";
            case 15: return "°";
            default: return "";
        }
    }
}
