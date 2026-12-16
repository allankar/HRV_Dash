package dk.hrv.udpinfo;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.DialogInterface;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.os.Bundle;
import android.text.Html;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import java.io.IOException;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.SocketTimeoutException;
import java.util.ArrayList;
import java.util.List;

public class MainActivity extends Activity {

    private static final int UDP_PORT = 4210;
    private static final String ESP_IP = "192.168.4.1";
    private static final int SOCKET_TIMEOUT_MS = 2000;
    private static final double HIGH_TEMP_THRESHOLD = 105.0;

    // 14 ESP32 OBD-sensorer + 2 Intern CAN hardware-sensorer (Bremsetryk, Ratvinkel) i 5 min
    private static final int UDP_SENSOR_COUNT = 14;
    private static final int SENSOR_COUNT = 16;
    private static final int MAX_HISTORY = 300;
    private static final int MAX_FUEL_HISTORY = 60;

    // Trip-beregning (benzin: 14.7 AFR * 745 g/L = 10951.5)
    private static final double PETROL_GRAMS_AIR_PER_LITER = 10951.5;

    private static final String PREFS_NAME = "hrv_trip_prefs";
    private static final String KEY_TRIP_KM = "trip_km";
    private static final String KEY_TRIP_LITERS = "trip_liters";
    private static final String KEY_FUEL_CORR = "fuel_corr_pct";
    private static final String KEY_CAR_THEME = "car_theme";
    private static final String KEY_DATA_SOURCE = "data_source";
    private static final String KEY_AUTO_START = "auto_start";
    private static final String KEY_LANGUAGE = "app_language";
    private static final String KEY_DIST_UNIT = "dist_unit";
    private static final String KEY_FUEL_UNIT = "fuel_unit";

    public static final String DATA_SOURCE_ESP32 = "esp32";
    public static final String DATA_SOURCE_INTERNAL_CAN = "internal_can";

    private static final String[] SENSOR_NAMES = {
        "RPM", "Kølevand", "Batteri", "Belastning", "Hastighed",
        "Indsugning", "Luft (MAF)", "Gasspjæld", "Tryk (MAP)",
        "Rail-tryk", "Katalysator", "EGR-ventil", "Fuel Trim (Kort)", "Fuel Trim (Lang)",
        "Bremsetryk", "Ratvinkel"
    };
    private static final String[] SENSOR_UNITS = {
        "o/min", "°C", "V", "%", "km/t",
        "°C", "g/s", "%", "bar",
        "bar", "°C", "%", "%", "%",
        "bar", "°"
    };

    private static final String[] MODULE_NAMES = {
        "Motorstyring (ECM/PCM)",
        "ABS / VSA / Bremser",
        "Servostyring (EPS)",
        "Airbag (SRS)",
        "Instrumentbord (Gauge)",
        "Modul 0xB1 (EPB/Assist)",
        "Modul 0xB4 (Radar/CTBA)"
    };
    private static final String[] MODULE_ADDRS = {
        "10", "29", "30", "53", "60", "B1", "B4"
    };
    private static final String[] MODULE_SHORTS = {
        "ECM", "ABS", "EPS", "SRS", "GAUGE", "EPB", "RADAR"
    };

    private final float[][] history = new float[SENSOR_COUNT][MAX_HISTORY];
    private int historyHead = 0;
    private int historyCount = 0;
    private long lastHistoryMs = 0L;

    private final float[] fuelHistory = new float[MAX_FUEL_HISTORY];
    private int fuelHistoryHead = 0;
    private int fuelHistoryCount = 0;

    private double tripDistanceKm = 0.0;
    private double tripFuelLiters = 0.0;
    private double bcanTripAKm = 0.0;
    private long bcanOdoKm = 0L;
    private int bcanRangeKm = -1;
    private double bcanTripAvgKmL = 0.0;
    private double bcanDriveAvgKmL = 0.0;
    private double bcanPrevAvgKmL = 0.0;
    private double fuelCorrectionPct = 0.0;
    private String carTheme = CarStatusView.THEME_BLACK_SOLID;
    private String dataSource = DATA_SOURCE_ESP32;
    private boolean autoStartEnabled = true;
    private String appLanguage = AppLocale.LANG_AUTO;
    private String distUnitSetting = AppLocale.DIST_AUTO;
    private String fuelUnitSetting = AppLocale.FUEL_AUTO;
    private String internalCanStatusText = "";
    private long lastCarTapMs = 0L;
    private long lastTripCalcMs = 0L;
    private long lastTripSaveMs = 0L;

    private String lastInstStr = "---";
    private String lastAvgStr = "---";
    private double lastInstVal = 0.0;
    private double lastAvgVal = 0.0;
    private double lastFuelLph = 0.0;
    private double lastSpeedKmh = 0.0;

    private int activeGraphSensor = -1;
    private int graphWindowSec = 60;

    // 3 faner: 0=BIL STATUS, 1=SENSORER, 2=FORBRUG (Indstillinger kun via MENU-knap)
    private View rootFrame, topTabBar, scrollDtcConsole;
    private Button tabCar, tabSensors, tabFuel;
    private Button btnWindow1m, btnWindow5m, btnBackGraph;
    private Button btnBackDtc, btnReadDtc, btnClearDtc, btnScanAll;
    private TextView lblDtcTitle, lblDtcSub;
    private CarStatusView carStatusView;
    private SClassSensorsView sclassSensorsView;
    private SClassFuelView sclassFuelView;
    private View pageDtc, pageGraph, pageSettings;
    private SensorGraphView sensorGraph;
    private TextView tvGraphTitle;

    // Indstillinger-side (pageSettings)
    private View cardSetSource, cardSetTheme, cardSetLang, cardSetUnits, cardSetFuel, cardSetTrip;
    private TextView lblSettingsTitle, lblSettingsSub;
    private TextView lblSetSourceTitle, tvSetSourceInfo, lblSetThemeTitle;
    private TextView lblSetLangTitle, tvSetLangInfo;
    private TextView lblSetUnitsTitle, lblSetDistUnit, lblSetFuelUnit;
    private TextView lblSetFuelTitle, tvSetFuelVal, tvSetFuelHint;
    private TextView lblSetTripTitle, tvSetSysStatus;
    private Button btnBackSettings, btnSrcEsp32, btnSrcInternal;
    private Button btnThemeSolid, btnThemeLcars, btnThemeXmas, btnThemeXray;
    private Button btnLangAuto, btnLangPrev, btnLangPick, btnLangNext;
    private Button btnDistAuto, btnDistKm, btnDistMi;
    private Button btnFuelUnitAuto, btnFuelUnitKml, btnFuelUnitL100, btnFuelUnitMpg;
    private Button btnFuelM5, btnFuelM1, btnFuelZero, btnFuelP1, btnFuelP5;
    private Button btnSetAutoStart, btnSetResetTrip;
    private int tabBeforeSettings = 0;

    private Spinner spModule;
    private TextView tvScanProgress, txtDtc;
    private ProgressBar pbScan;
    private final TextView[] pillMods = new TextView[7];
    private final int[] pillStates = new int[7];
    private int currentActiveTab = 0;
    private final List<String> scanReportLines = new ArrayList<String>();
    private int obdFaultCount = 0;

    // Kun-ved-fejl CAN-indikatorer
    private View busErrOverlay;
    private TextView lblFcanErr, lblBcanErr;

    public static volatile boolean isForeground = false;

    private volatile boolean isRunning = false;
    private volatile boolean obdUiPending = false;
    private volatile boolean internalUiPending = false;
    private long lastFcanMs = 0L;
    private long lastBcanMs = 0L;
    private DatagramSocket udpSocket;
    private Thread udpThread;
    private InternalCanBridge internalCanBridge;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().setFormat(PixelFormat.RGBA_8888);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setContentView(R.layout.activity_main);

        rootFrame = findViewById(R.id.rootFrame);
        topTabBar = findViewById(R.id.topTabBar);
        tabCar = (Button) findViewById(R.id.tabCar);
        tabSensors = (Button) findViewById(R.id.tabSensors);
        tabFuel = (Button) findViewById(R.id.tabFuel);

        carStatusView = (CarStatusView) findViewById(R.id.carStatusView);
        sclassSensorsView = (SClassSensorsView) findViewById(R.id.sclassSensorsView);
        sclassFuelView = (SClassFuelView) findViewById(R.id.sclassFuelView);
        pageDtc = findViewById(R.id.pageDtc);
        pageGraph = findViewById(R.id.pageGraph);
        pageSettings = findViewById(R.id.pageSettings);

        initSettingsViews();

        sensorGraph = (SensorGraphView) findViewById(R.id.sensorGraph);
        tvGraphTitle = (TextView) findViewById(R.id.tvGraphTitle);
        btnWindow1m = (Button) findViewById(R.id.btnWindow1m);
        btnWindow5m = (Button) findViewById(R.id.btnWindow5m);
        btnBackGraph = (Button) findViewById(R.id.btnBackGraph);
        btnBackDtc = (Button) findViewById(R.id.btnBackDtc);
        lblDtcTitle = (TextView) findViewById(R.id.lblDtcTitle);
        lblDtcSub = (TextView) findViewById(R.id.lblDtcSub);
        scrollDtcConsole = findViewById(R.id.scrollDtcConsole);

        spModule = (Spinner) findViewById(R.id.spModule);
        tvScanProgress = (TextView) findViewById(R.id.tvScanProgress);
        pbScan = (ProgressBar) findViewById(R.id.pbScan);
        txtDtc = (TextView) findViewById(R.id.txtDtc);

        pillMods[0] = (TextView) findViewById(R.id.pillMod0);
        pillMods[1] = (TextView) findViewById(R.id.pillMod1);
        pillMods[2] = (TextView) findViewById(R.id.pillMod2);
        pillMods[3] = (TextView) findViewById(R.id.pillMod3);
        pillMods[4] = (TextView) findViewById(R.id.pillMod4);
        pillMods[5] = (TextView) findViewById(R.id.pillMod5);
        pillMods[6] = (TextView) findViewById(R.id.pillMod6);

        busErrOverlay = findViewById(R.id.busErrOverlay);
        lblFcanErr = (TextView) findViewById(R.id.lblFcanErr);
        lblBcanErr = (TextView) findViewById(R.id.lblBcanErr);

        loadTripData();

        // SENSORER: tryk på sensor åbner Live-Graf, tryk på OBD-kort åbner Systemdiagnose
        sclassSensorsView.setOnSensorActionListener(new SClassSensorsView.OnSensorActionListener() {
            @Override
            public void onSensorClicked(int sensorIndex) {
                openGraph(sensorIndex);
            }

            @Override
            public void onObdClicked() {
                openObdPage();
            }
        });

        // FORBRUG: Nulstil Trip + klikbar Korrektion
        sclassFuelView.setOnFuelActionListener(new SClassFuelView.OnFuelActionListener() {
            @Override
            public void onResetTripClicked() {
                resetTrip();
            }

            @Override
            public void onCorrectionClicked() {
                showFuelCorrectionDialog();
            }
        });

        btnWindow1m.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                graphWindowSec = 60;
                updateGraphWindowButtons();
                refreshGraphView();
            }
        });

        btnWindow5m.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                graphWindowSec = 300;
                updateGraphWindowButtons();
                refreshGraphView();
            }
        });

        btnBackGraph.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                activeGraphSensor = -1;
                selectTab(1);
            }
        });

        btnBackDtc.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                selectTab(1);
            }
        });

        ArrayAdapter<String> adapter = new ArrayAdapter<String>(
                this, R.layout.sclass_spinner_item, MODULE_NAMES);
        adapter.setDropDownViewResource(R.layout.sclass_spinner_dropdown);
        spModule.setAdapter(adapter);

        tabCar.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { selectTab(0); }
        });
        tabSensors.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { selectTab(1); }
        });
        tabFuel.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { selectTab(2); }
        });

        btnReadDtc = (Button) findViewById(R.id.btnReadDtc);
        btnClearDtc = (Button) findViewById(R.id.btnClearDtc);
        btnScanAll = (Button) findViewById(R.id.btnScanAll);

        btnReadDtc.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                int idx = spModule.getSelectedItemPosition();
                scanReportLines.clear();
                obdFaultCount = 0;
                pbScan.setMax(1);
                pbScan.setProgress(0);
                tvScanProgress.setText("SCANNER " + MODULE_NAMES[idx].toUpperCase() + "...");
                txtDtc.setTextColor(Color.parseColor("#FFD080"));
                txtDtc.setText("Henter fejlkoder...");
                sendUdpCommand("UDS_READ:" + MODULE_ADDRS[idx]);
            }
        });

        btnClearDtc.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                final int idx = spModule.getSelectedItemPosition();
                new AlertDialog.Builder(MainActivity.this)
                        .setTitle("Slet fejl i " + MODULE_NAMES[idx] + "?")
                        .setMessage("Kun ved slukket motor og tænding på. Vil du nulstille fejlkoder i dette modul?")
                        .setPositiveButton("Slet fejl", new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface dialog, int which) {
                                tvScanProgress.setText("SLETTER FEJL I " + MODULE_NAMES[idx].toUpperCase() + "...");
                                sendUdpCommand("UDS_CLEAR:" + MODULE_ADDRS[idx]);
                            }
                        })
                        .setNegativeButton("Annuller", null)
                        .show();
            }
        });

        btnScanAll.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                scanReportLines.clear();
                obdFaultCount = 0;
                resetObdModulePills();
                pbScan.setMax(MODULE_NAMES.length);
                pbScan.setProgress(0);
                tvScanProgress.setText("STARTER FULD SCANNING (0/" + MODULE_NAMES.length + ")...");
                txtDtc.setTextColor(Color.parseColor("#C7DCF8"));
                txtDtc.setText("Scanner alle 7 Honda-systemer...\n");
                sendUdpCommand("UDS_SCAN_ALL");
            }
        });

        // Dobbelt-tryk på bilen skifter hurtigt mellem Black Solid -> LCARS -> Jul -> X-Ray
        carStatusView.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                long now = System.currentTimeMillis();
                if (now - lastCarTapMs < 420L) {
                    lastCarTapMs = 0L;
                    String next;
                    if (CarStatusView.THEME_BLACK_SOLID.equals(carTheme)) {
                        next = CarStatusView.THEME_LCARS;
                    } else if (CarStatusView.THEME_LCARS.equals(carTheme)) {
                        next = CarStatusView.THEME_XMAS;
                    } else if (CarStatusView.THEME_XMAS.equals(carTheme)) {
                        next = CarStatusView.THEME_XRAY;
                    } else {
                        next = CarStatusView.THEME_BLACK_SOLID;
                    }
                    applyCarTheme(next, true);
                } else {
                    lastCarTapMs = now;
                }
            }
        });

        // Standard-fane ved opstart: fane 0 = BIL STATUS + anvend gemt tema på hele appen
        applyAppThemeUi();
        applyLocaleAndUnitsUi();
        selectTab(0);
        startActiveDataSource();
    }

    @Override
    public void onBackPressed() {
        if (pageSettings != null && pageSettings.getVisibility() == View.VISIBLE) {
            selectTab(tabBeforeSettings);
            return;
        }
        if (pageGraph.getVisibility() == View.VISIBLE || pageDtc.getVisibility() == View.VISIBLE) {
            activeGraphSensor = -1;
            selectTab(1);
            return;
        }
        super.onBackPressed();
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_MENU) {
            toggleSettingsPage();
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }

    private boolean isHypercarTheme() {
        return CarStatusView.THEME_BLACK_SOLID.equals(carTheme);
    }

    private boolean isLcarsTheme() {
        return CarStatusView.THEME_LCARS.equals(carTheme);
    }

    private boolean isXmasTheme() {
        return CarStatusView.THEME_XMAS.equals(carTheme);
    }

    @SuppressWarnings("deprecation")
    private void applyAppThemeUi() {
        boolean hc = isHypercarTheme();
        boolean lc = isLcarsTheme();
        boolean xm = isXmasTheme();
        if (carStatusView != null) carStatusView.setTheme(carTheme);
        if (sclassSensorsView != null) sclassSensorsView.setTheme(carTheme);
        if (sclassFuelView != null) sclassFuelView.setTheme(carTheme);
        if (sensorGraph != null) sensorGraph.setTheme(carTheme);
        applyDataSourceToViews();

        if (rootFrame != null) rootFrame.setBackgroundColor(xm ? XmasTheme.COL_BG : (lc ? LcarsTheme.COL_BG : (hc ? PaganiTheme.COL_BG : 0xFF02050B)));
        if (topTabBar != null) topTabBar.setBackgroundColor(xm ? 0xFF06101E : (lc ? LcarsTheme.COL_BG : (hc ? PaganiTheme.COL_TOPBAR : 0xFF050913)));
        updateTabBarStyle(currentActiveTab);

        Typeface tfBold = PaganiTheme.TF_SANS_BOLD;
        Typeface tfConsole = (hc || lc) ? PaganiTheme.TF_MONO : Typeface.SANS_SERIF;

        // Live-Graf side
        if (pageGraph != null) pageGraph.setBackgroundColor(xm ? XmasTheme.COL_BG : (lc ? LcarsTheme.COL_BG : (hc ? PaganiTheme.COL_BG : 0xFF02050B)));
        if (tvGraphTitle != null) {
            tvGraphTitle.setTypeface(tfBold);
            tvGraphTitle.setTextColor(xm ? XmasTheme.COL_GOLD : (lc ? LcarsTheme.COL_GOLD : (hc ? PaganiTheme.COL_OPTICAL : 0xFFF2F8FF)));
        }
        if (btnBackGraph != null) {
            btnBackGraph.setTypeface(tfBold);
            if (xm) {
                btnBackGraph.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(XmasTheme.COL_RED, XmasTheme.COL_GOLD));
                btnBackGraph.setTextColor(XmasTheme.COL_SNOW);
            } else if (lc) {
                btnBackGraph.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_ORANGE, true));
                btnBackGraph.setTextColor(LcarsTheme.COL_BG);
            } else if (hc) {
                btnBackGraph.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF1B2028, 0xFF0D1015, 0x78C4D0E0, 4f));
                btnBackGraph.setTextColor(0xFFE8EFF6);
            } else {
                btnBackGraph.setBackgroundResource(R.drawable.honda_tile);
                btnBackGraph.setTextColor(0xFFD8EAFF);
            }
        }
        updateGraphWindowButtons();

        // OBD Fejl-side
        if (pageDtc != null) pageDtc.setBackgroundColor(xm ? XmasTheme.COL_BG : (lc ? LcarsTheme.COL_BG : (hc ? PaganiTheme.COL_BG : 0xFF02050B)));
        if (lblDtcTitle != null) {
            lblDtcTitle.setTypeface(tfBold);
            lblDtcTitle.setTextColor(xm ? XmasTheme.COL_GOLD : (lc ? LcarsTheme.COL_ORANGE : (hc ? PaganiTheme.COL_OPTICAL : 0xFFF2F8FF)));
        }
        if (lblDtcSub != null) {
            lblDtcSub.setTypeface(tfBold);
            lblDtcSub.setTextColor(xm ? XmasTheme.COL_ICE : (lc ? LcarsTheme.COL_GOLD : (hc ? PaganiTheme.COL_MUTED : 0xFF6B87AE)));
        }
        if (btnBackDtc != null) {
            btnBackDtc.setTypeface(tfBold);
            if (xm) {
                btnBackDtc.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(XmasTheme.COL_PINE, XmasTheme.COL_GOLD));
                btnBackDtc.setTextColor(XmasTheme.COL_SNOW);
            } else if (lc) {
                btnBackDtc.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_LAVENDER, true));
                btnBackDtc.setTextColor(LcarsTheme.COL_BG);
            } else if (hc) {
                btnBackDtc.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF1B2028, 0xFF0D1015, 0x78C4D0E0, 4f));
                btnBackDtc.setTextColor(0xFFE8EFF6);
            } else {
                btnBackDtc.setBackgroundResource(R.drawable.honda_tile);
                btnBackDtc.setTextColor(0xFFD8EAFF);
            }
        }
        if (spModule != null) {
            if (xm) {
                spModule.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(0xFF0B1626, XmasTheme.COL_GOLD));
            } else if (lc) {
                spModule.setBackgroundDrawable(LcarsTheme.makeLcarsBoxDrawable(LcarsTheme.COL_AMBER));
            } else if (hc) {
                spModule.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF161B22, 0xFF0B0E12, 0x62B0BECE, 4f));
            } else {
                spModule.setBackgroundResource(R.drawable.honda_tile);
            }
        }
        if (btnReadDtc != null) {
            btnReadDtc.setTypeface(tfBold);
            if (xm) {
                btnReadDtc.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(XmasTheme.COL_PINE, XmasTheme.COL_GOLD));
                btnReadDtc.setTextColor(XmasTheme.COL_SNOW);
            } else if (lc) {
                btnReadDtc.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_GOLD, true));
                btnReadDtc.setTextColor(LcarsTheme.COL_BG);
            } else if (hc) {
                btnReadDtc.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF1A2028, 0xFF0C1015, 0x6EBAC6D6, 4f));
                btnReadDtc.setTextColor(0xFFE8EFF6);
            } else {
                btnReadDtc.setBackgroundResource(R.drawable.honda_tile);
                btnReadDtc.setTextColor(0xFFDCEEFF);
            }
        }
        if (btnClearDtc != null) {
            btnClearDtc.setTypeface(tfBold);
            if (xm) {
                btnClearDtc.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(0xFF5A111A, XmasTheme.COL_RED_BRIGHT));
                btnClearDtc.setTextColor(XmasTheme.COL_SNOW);
            } else if (lc) {
                btnClearDtc.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_RUST, true));
                btnClearDtc.setTextColor(LcarsTheme.COL_WHITE);
            } else if (hc) {
                btnClearDtc.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF280B10, 0xFF110508, 0x8CFF2A3C, 4f));
                btnClearDtc.setTextColor(0xFFFF7884);
            } else {
                btnClearDtc.setBackgroundResource(R.drawable.sclass_btn_danger);
                btnClearDtc.setTextColor(0xFFFF8E8E);
            }
        }
        if (btnScanAll != null) {
            btnScanAll.setTypeface(tfBold);
            if (xm) {
                btnScanAll.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(XmasTheme.COL_RED, XmasTheme.COL_GOLD));
                btnScanAll.setTextColor(XmasTheme.COL_SNOW);
            } else if (lc) {
                btnScanAll.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_ORANGE, true));
                btnScanAll.setTextColor(LcarsTheme.COL_BG);
            } else if (hc) {
                btnScanAll.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF2B333E, 0xFF161B22, 0xFFE8EFF6, 4f));
                btnScanAll.setTextColor(0xFFFFFFFF);
            } else {
                btnScanAll.setBackgroundResource(R.drawable.honda_tile_active);
                btnScanAll.setTextColor(0xFFF4FBFF);
            }
        }
        if (tvScanProgress != null) {
            tvScanProgress.setTypeface(tfBold);
            tvScanProgress.setTextColor(xm ? XmasTheme.COL_GOLD : (lc ? LcarsTheme.COL_GOLD : (hc ? 0xFF9AA8BA : 0xFF7D99C2)));
        }
        if (pbScan != null) {
            if (xm) {
                pbScan.setProgressDrawable(XmasTheme.makeXmasProgressDrawable());
            } else if (lc) {
                pbScan.setProgressDrawable(LcarsTheme.makeLcarsProgressDrawable());
            } else if (hc) {
                pbScan.setProgressDrawable(PaganiTheme.makePaganiProgressDrawable());
            } else {
                pbScan.setProgressDrawable(getResources().getDrawable(R.drawable.sclass_progress));
            }
        }
        if (scrollDtcConsole != null) {
            if (xm) {
                scrollDtcConsole.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(0xFF081220, XmasTheme.COL_GOLD));
            } else if (lc) {
                scrollDtcConsole.setBackgroundDrawable(LcarsTheme.makeLcarsBoxDrawable(LcarsTheme.COL_ORANGE));
            } else if (hc) {
                scrollDtcConsole.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF101318, 0xFF07090C, 0x48A8B6C6, 5f));
            } else {
                scrollDtcConsole.setBackgroundResource(R.drawable.honda_tile);
            }
        }
        if (txtDtc != null) {
            txtDtc.setTypeface(tfConsole);
            if (scanReportLines.isEmpty()) {
                txtDtc.setTextColor(xm ? XmasTheme.COL_SNOW : (lc ? LcarsTheme.COL_TEXT : (hc ? 0xFFE4ECF4 : 0xFFC7DCF8)));
            } else {
                renderDtcConsoleHtml();
            }
        }
        for (int i = 0; i < MODULE_ADDRS.length; i++) {
            setObdPillState(MODULE_ADDRS[i], pillStates[i]);
        }
        applySettingsThemeUi();
    }

    private void applyCarTheme(String theme, boolean showToast) {
        if (CarStatusView.THEME_XRAY.equals(theme)) {
            carTheme = CarStatusView.THEME_XRAY;
        } else if (CarStatusView.THEME_LCARS.equals(theme)) {
            carTheme = CarStatusView.THEME_LCARS;
        } else if (CarStatusView.THEME_XMAS.equals(theme)) {
            carTheme = CarStatusView.THEME_XMAS;
        } else {
            carTheme = CarStatusView.THEME_BLACK_SOLID;
        }
        applyAppThemeUi();
        saveTripData();
        if (showToast) {
            String label = CarStatusView.THEME_XMAS.equals(carTheme)
                    ? "Jul (Rudolf HR-V)"
                    : (CarStatusView.THEME_LCARS.equals(carTheme)
                        ? "LCARS (Star Trek)"
                        : (CarStatusView.THEME_BLACK_SOLID.equals(carTheme)
                            ? "Black Solid (Koenigsegg/Pagani)" : "X-Ray Neon (MBUX)"));
            Toast.makeText(this, "Tema: " + label, Toast.LENGTH_SHORT).show();
        }
    }

    private void showThemeDialog() {
        final String[] names = {
            "Black Solid (Koenigsegg/Pagani)",
            "LCARS (Star Trek)",
            "Jul (Rudolf HR-V)",
            "X-Ray Neon (MBUX)"
        };
        final String[] ids = {
            CarStatusView.THEME_BLACK_SOLID,
            CarStatusView.THEME_LCARS,
            CarStatusView.THEME_XMAS,
            CarStatusView.THEME_XRAY
        };
        int checked = CarStatusView.THEME_LCARS.equals(carTheme) ? 1
                : (CarStatusView.THEME_XMAS.equals(carTheme) ? 2
                : (CarStatusView.THEME_XRAY.equals(carTheme) ? 3 : 0));
        new AlertDialog.Builder(this)
                .setTitle("Vælg cockpit-tema")
                .setSingleChoiceItems(names, checked, new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        applyCarTheme(ids[which], true);
                        dialog.dismiss();
                    }
                })
                .setNegativeButton("Luk", null)
                .show();
    }

    private void loadTripData() {
        SharedPreferences prefs = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
        tripDistanceKm = Double.longBitsToDouble(
                prefs.getLong(KEY_TRIP_KM, Double.doubleToRawLongBits(0.0)));
        tripFuelLiters = Double.longBitsToDouble(
                prefs.getLong(KEY_TRIP_LITERS, Double.doubleToRawLongBits(0.0)));
        fuelCorrectionPct = Double.longBitsToDouble(
                prefs.getLong(KEY_FUEL_CORR, Double.doubleToRawLongBits(0.0)));
        carTheme = prefs.getString(KEY_CAR_THEME, CarStatusView.THEME_BLACK_SOLID);
        String savedSrc = prefs.getString(KEY_DATA_SOURCE, DATA_SOURCE_ESP32);
        dataSource = DATA_SOURCE_INTERNAL_CAN.equals(savedSrc) ? DATA_SOURCE_INTERNAL_CAN : DATA_SOURCE_ESP32;
        autoStartEnabled = prefs.getBoolean(KEY_AUTO_START, true);
        appLanguage = prefs.getString(KEY_LANGUAGE, AppLocale.LANG_AUTO);
        distUnitSetting = prefs.getString(KEY_DIST_UNIT, AppLocale.DIST_AUTO);
        fuelUnitSetting = prefs.getString(KEY_FUEL_UNIT, AppLocale.FUEL_AUTO);
        AppLocale.setLanguage(appLanguage);
        AppLocale.setDistanceUnitSetting(distUnitSetting);
        AppLocale.setFuelUnitSetting(fuelUnitSetting);
        if (carStatusView != null) {
            carStatusView.setTheme(carTheme);
        }
        updateTripUi(0.0, "---", 0.0);
        applyLocaleAndUnitsUi();
    }

    private void saveTripData() {
        SharedPreferences prefs = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
        prefs.edit()
                .putLong(KEY_TRIP_KM, Double.doubleToRawLongBits(tripDistanceKm))
                .putLong(KEY_TRIP_LITERS, Double.doubleToRawLongBits(tripFuelLiters))
                .putLong(KEY_FUEL_CORR, Double.doubleToRawLongBits(fuelCorrectionPct))
                .putString(KEY_CAR_THEME, carTheme)
                .putString(KEY_DATA_SOURCE, dataSource)
                .putBoolean(KEY_AUTO_START, autoStartEnabled)
                .putString(KEY_LANGUAGE, appLanguage)
                .putString(KEY_DIST_UNIT, distUnitSetting)
                .putString(KEY_FUEL_UNIT, fuelUnitSetting)
                .apply();
    }

    private boolean isInternalCanMode() {
        return DATA_SOURCE_INTERNAL_CAN.equals(dataSource);
    }

    private void initSettingsViews() {
        cardSetSource = findViewById(R.id.cardSetSource);
        cardSetTheme = findViewById(R.id.cardSetTheme);
        cardSetLang = findViewById(R.id.cardSetLang);
        cardSetUnits = findViewById(R.id.cardSetUnits);
        cardSetFuel = findViewById(R.id.cardSetFuel);
        cardSetTrip = findViewById(R.id.cardSetTrip);

        lblSettingsTitle = (TextView) findViewById(R.id.lblSettingsTitle);
        lblSettingsSub = (TextView) findViewById(R.id.lblSettingsSub);
        lblSetSourceTitle = (TextView) findViewById(R.id.lblSetSourceTitle);
        tvSetSourceInfo = (TextView) findViewById(R.id.tvSetSourceInfo);
        lblSetThemeTitle = (TextView) findViewById(R.id.lblSetThemeTitle);
        lblSetLangTitle = (TextView) findViewById(R.id.lblSetLangTitle);
        tvSetLangInfo = (TextView) findViewById(R.id.tvSetLangInfo);
        lblSetUnitsTitle = (TextView) findViewById(R.id.lblSetUnitsTitle);
        lblSetDistUnit = (TextView) findViewById(R.id.lblSetDistUnit);
        lblSetFuelUnit = (TextView) findViewById(R.id.lblSetFuelUnit);
        lblSetFuelTitle = (TextView) findViewById(R.id.lblSetFuelTitle);
        tvSetFuelVal = (TextView) findViewById(R.id.tvSetFuelVal);
        tvSetFuelHint = (TextView) findViewById(R.id.tvSetFuelHint);
        lblSetTripTitle = (TextView) findViewById(R.id.lblSetTripTitle);
        tvSetSysStatus = (TextView) findViewById(R.id.tvSetSysStatus);

        btnBackSettings = (Button) findViewById(R.id.btnBackSettings);
        btnSrcEsp32 = (Button) findViewById(R.id.btnSrcEsp32);
        btnSrcInternal = (Button) findViewById(R.id.btnSrcInternal);
        btnThemeSolid = (Button) findViewById(R.id.btnThemeSolid);
        btnThemeLcars = (Button) findViewById(R.id.btnThemeLcars);
        btnThemeXmas = (Button) findViewById(R.id.btnThemeXmas);
        btnThemeXray = (Button) findViewById(R.id.btnThemeXray);
        btnLangAuto = (Button) findViewById(R.id.btnLangAuto);
        btnLangPrev = (Button) findViewById(R.id.btnLangPrev);
        btnLangPick = (Button) findViewById(R.id.btnLangPick);
        btnLangNext = (Button) findViewById(R.id.btnLangNext);
        btnDistAuto = (Button) findViewById(R.id.btnDistAuto);
        btnDistKm = (Button) findViewById(R.id.btnDistKm);
        btnDistMi = (Button) findViewById(R.id.btnDistMi);
        btnFuelUnitAuto = (Button) findViewById(R.id.btnFuelUnitAuto);
        btnFuelUnitKml = (Button) findViewById(R.id.btnFuelUnitKml);
        btnFuelUnitL100 = (Button) findViewById(R.id.btnFuelUnitL100);
        btnFuelUnitMpg = (Button) findViewById(R.id.btnFuelUnitMpg);
        btnFuelM5 = (Button) findViewById(R.id.btnFuelM5);
        btnFuelM1 = (Button) findViewById(R.id.btnFuelM1);
        btnFuelZero = (Button) findViewById(R.id.btnFuelZero);
        btnFuelP1 = (Button) findViewById(R.id.btnFuelP1);
        btnFuelP5 = (Button) findViewById(R.id.btnFuelP5);
        btnSetAutoStart = (Button) findViewById(R.id.btnSetAutoStart);
        btnSetResetTrip = (Button) findViewById(R.id.btnSetResetTrip);

        btnBackSettings.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { selectTab(tabBeforeSettings); }
        });
        btnSrcEsp32.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setDataSource(DATA_SOURCE_ESP32, true); }
        });
        btnSrcInternal.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setDataSource(DATA_SOURCE_INTERNAL_CAN, true); }
        });

        btnThemeSolid.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { applyCarTheme(CarStatusView.THEME_BLACK_SOLID, true); }
        });
        btnThemeLcars.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { applyCarTheme(CarStatusView.THEME_LCARS, true); }
        });
        btnThemeXmas.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { applyCarTheme(CarStatusView.THEME_XMAS, true); }
        });
        btnThemeXray.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { applyCarTheme(CarStatusView.THEME_XRAY, true); }
        });

        btnLangAuto.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setAppLanguage(AppLocale.LANG_AUTO); }
        });
        btnLangPrev.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                appLanguage = AppLocale.stepLanguage(-1);
                saveTripData();
                applyLocaleAndUnitsUi();
            }
        });
        btnLangNext.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                appLanguage = AppLocale.stepLanguage(1);
                saveTripData();
                applyLocaleAndUnitsUi();
            }
        });
        btnLangPick.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { showLanguagePickerDialog(); }
        });

        btnDistAuto.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setDistanceUnit(AppLocale.DIST_AUTO); }
        });
        btnDistKm.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setDistanceUnit(AppLocale.DIST_KM); }
        });
        btnDistMi.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setDistanceUnit(AppLocale.DIST_MI); }
        });

        btnFuelUnitAuto.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setFuelUnit(AppLocale.FUEL_AUTO); }
        });
        btnFuelUnitKml.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setFuelUnit(AppLocale.FUEL_KML); }
        });
        btnFuelUnitL100.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { setFuelUnit(AppLocale.FUEL_L100); }
        });
        btnFuelUnitMpg.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (AppLocale.FUEL_MPG_UK.equals(fuelUnitSetting)) {
                    setFuelUnit(AppLocale.FUEL_MPG_US);
                } else {
                    setFuelUnit(AppLocale.FUEL_MPG_UK);
                }
            }
        });

        btnFuelM5.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { adjustFuelCorrection(-5.0); }
        });
        btnFuelM1.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { adjustFuelCorrection(-1.0); }
        });
        btnFuelZero.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                fuelCorrectionPct = 0.0;
                saveTripData();
                pushFuelWidget();
                refreshSettingsUi();
            }
        });
        btnFuelP1.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { adjustFuelCorrection(1.0); }
        });
        btnFuelP5.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { adjustFuelCorrection(5.0); }
        });

        btnSetAutoStart.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                autoStartEnabled = !autoStartEnabled;
                saveTripData();
                refreshSettingsUi();
            }
        });
        btnSetResetTrip.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                resetTrip();
                Toast.makeText(MainActivity.this, AppLocale.s(AppLocale.K_TRIP_RESET_TOAST), Toast.LENGTH_SHORT).show();
            }
        });
    }

    private void setAppLanguage(String code) {
        appLanguage = code;
        AppLocale.setLanguage(code);
        saveTripData();
        applyLocaleAndUnitsUi();
    }

    private void showLanguagePickerDialog() {
        int checked = 0;
        for (int i = 0; i < AppLocale.LANG_CODES.length; i++) {
            if (AppLocale.LANG_CODES[i].equals(appLanguage)) {
                checked = i;
                break;
            }
        }
        new AlertDialog.Builder(this)
                .setTitle(AppLocale.s(AppLocale.K_CHOOSE_LANG))
                .setSingleChoiceItems(AppLocale.LANG_LABELS, checked, new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        setAppLanguage(AppLocale.LANG_CODES[which]);
                        dialog.dismiss();
                    }
                })
                .setNegativeButton(AppLocale.s(AppLocale.K_BACK), null)
                .show();
    }

    private void setDistanceUnit(String mode) {
        distUnitSetting = mode;
        AppLocale.setDistanceUnitSetting(mode);
        saveTripData();
        applyLocaleAndUnitsUi();
    }

    private void setFuelUnit(String mode) {
        fuelUnitSetting = mode;
        AppLocale.setFuelUnitSetting(mode);
        saveTripData();
        applyLocaleAndUnitsUi();
    }

    private void applyLocaleAndUnitsUi() {
        if (tabCar != null) tabCar.setText(AppLocale.s(AppLocale.K_TAB_CAR));
        if (tabSensors != null) tabSensors.setText(AppLocale.s(AppLocale.K_TAB_SENSORS));
        if (tabFuel != null) tabFuel.setText(AppLocale.s(AppLocale.K_TAB_FUEL));
        if (btnBackGraph != null) btnBackGraph.setText(AppLocale.s(AppLocale.K_BACK));
        if (btnBackDtc != null) btnBackDtc.setText(AppLocale.s(AppLocale.K_BACK));
        if (lblDtcTitle != null) lblDtcTitle.setText(AppLocale.s(AppLocale.K_OBD_TITLE));
        if (btnReadDtc != null) btnReadDtc.setText(AppLocale.s(AppLocale.K_OBD_READ));
        if (btnClearDtc != null) btnClearDtc.setText(AppLocale.s(AppLocale.K_OBD_CLEAR));
        if (btnScanAll != null) btnScanAll.setText(AppLocale.s(AppLocale.K_OBD_SCAN_ALL));

        if (lblSettingsTitle != null) lblSettingsTitle.setText(AppLocale.s(AppLocale.K_SETTINGS));
        if (lblSettingsSub != null) lblSettingsSub.setText(AppLocale.s(AppLocale.K_SET_SUB));
        if (btnBackSettings != null) btnBackSettings.setText(AppLocale.s(AppLocale.K_BACK));
        if (lblSetSourceTitle != null) lblSetSourceTitle.setText(AppLocale.s(AppLocale.K_SET_SOURCE));
        if (lblSetThemeTitle != null) lblSetThemeTitle.setText(AppLocale.s(AppLocale.K_SET_THEME));
        if (lblSetLangTitle != null) lblSetLangTitle.setText(AppLocale.s(AppLocale.K_SET_LANG));
        if (lblSetUnitsTitle != null) lblSetUnitsTitle.setText(AppLocale.s(AppLocale.K_SET_UNITS));
        if (lblSetDistUnit != null) lblSetDistUnit.setText(AppLocale.s(AppLocale.K_DIST_UNIT_LBL));
        if (lblSetFuelUnit != null) lblSetFuelUnit.setText(AppLocale.s(AppLocale.K_FUEL_UNIT_LBL));
        if (lblSetFuelTitle != null) lblSetFuelTitle.setText(AppLocale.s(AppLocale.K_SET_FUEL_CORR));
        if (lblSetTripTitle != null) lblSetTripTitle.setText(AppLocale.s(AppLocale.K_SET_SYSTEM));
        if (btnSetResetTrip != null) btnSetResetTrip.setText(AppLocale.s(AppLocale.K_RESET_TRIP));

        refreshSettingsUi();
        if (carStatusView != null) carStatusView.invalidate();
        if (sclassSensorsView != null) sclassSensorsView.invalidate();
        if (sclassFuelView != null) sclassFuelView.invalidate();
        if (activeGraphSensor >= 0) refreshGraphView();
    }

    private void adjustFuelCorrection(double delta) {
        fuelCorrectionPct = Math.max(-30.0, Math.min(30.0, fuelCorrectionPct + delta));
        saveTripData();
        pushFuelWidget();
        refreshSettingsUi();
    }

    private void applyDataSourceToViews() {
        boolean internal = isInternalCanMode();
        if (carStatusView != null) carStatusView.setInternalCanMode(internal);
        if (sclassSensorsView != null) sclassSensorsView.setInternalCanMode(internal);
        if (sclassFuelView != null) sclassFuelView.setInternalCanMode(internal);
        if (internal && pageDtc != null && pageDtc.getVisibility() == View.VISIBLE) {
            selectTab(0);
        }
    }

    private void setDataSource(String newSource, boolean showToast) {
        String normalized = DATA_SOURCE_INTERNAL_CAN.equals(newSource)
                ? DATA_SOURCE_INTERNAL_CAN : DATA_SOURCE_ESP32;
        boolean changed = !normalized.equals(dataSource);
        dataSource = normalized;
        internalCanStatusText = "";
        saveTripData();
        applyDataSourceToViews();
        if (changed) {
            stopAllDataSources();
            setBusErrors(false, false);
            startActiveDataSource();
        }
        refreshSettingsUi();
        if (showToast) {
            String label = isInternalCanMode()
                    ? "Intern Radio CAN (UDP slukket)"
                    : "ESP32 Wi-Fi (Intern CAN slukket)";
            Toast.makeText(this, "Datakilde: " + label, Toast.LENGTH_SHORT).show();
        }
    }

    private void toggleSettingsPage() {
        if (pageSettings != null && pageSettings.getVisibility() == View.VISIBLE) {
            selectTab(tabBeforeSettings);
        } else {
            openSettingsPage();
        }
    }

    private void openSettingsPage() {
        if (pageSettings == null) return;
        if (pageSettings.getVisibility() != View.VISIBLE) {
            tabBeforeSettings = currentActiveTab;
        }
        activeGraphSensor = -1;
        carStatusView.setVisibility(View.GONE);
        sclassSensorsView.setVisibility(View.GONE);
        sclassFuelView.setVisibility(View.GONE);
        pageDtc.setVisibility(View.GONE);
        pageGraph.setVisibility(View.GONE);
        pageSettings.setVisibility(View.VISIBLE);
        refreshSettingsUi();
        updateTabBarStyle(-1);
    }

    @SuppressWarnings("deprecation")
    private void styleSettingsChoiceButton(Button btn, boolean active, int lcarsCol, int xmasCol) {
        if (btn == null) return;
        btn.setTypeface(PaganiTheme.TF_SANS_BOLD);
        boolean hc = isHypercarTheme();
        boolean lc = isLcarsTheme();
        boolean xm = isXmasTheme();
        if (xm) {
            btn.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(active ? xmasCol : 0xFF0A1422, XmasTheme.COL_GOLD));
            btn.setTextColor(active ? XmasTheme.COL_SNOW : XmasTheme.COL_GOLD);
        } else if (lc) {
            btn.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(lcarsCol, active));
            btn.setTextColor(active ? LcarsTheme.COL_BG : lcarsCol);
        } else if (hc) {
            btn.setBackgroundDrawable(active
                    ? PaganiTheme.makeBoxDrawable(0xFF2B333E, 0xFF151A22, 0xFFF4F8FC, 4f)
                    : PaganiTheme.makeBoxDrawable(0xFF14181F, 0xFF090C10, 0x48A8B6C6, 4f));
            btn.setTextColor(active ? 0xFFFFFFFF : 0xFF8E9BAC);
        } else {
            btn.setBackgroundResource(active ? R.drawable.honda_tile_active : R.drawable.honda_tile);
            btn.setTextColor(active ? 0xFFF4FAFF : 0xFF7D99C2);
        }
    }

    @SuppressWarnings("deprecation")
    private void applySettingsThemeUi() {
        if (pageSettings == null) return;
        boolean hc = isHypercarTheme();
        boolean lc = isLcarsTheme();
        boolean xm = isXmasTheme();
        Typeface tfBold = PaganiTheme.TF_SANS_BOLD;

        pageSettings.setBackgroundColor(xm ? XmasTheme.COL_BG : (lc ? LcarsTheme.COL_BG : (hc ? PaganiTheme.COL_BG : 0xFF02050B)));
        if (lblSettingsTitle != null) {
            lblSettingsTitle.setTypeface(tfBold);
            lblSettingsTitle.setTextColor(xm ? XmasTheme.COL_GOLD : (lc ? LcarsTheme.COL_ORANGE : (hc ? PaganiTheme.COL_OPTICAL : 0xFFF2F8FF)));
        }
        if (lblSettingsSub != null) {
            lblSettingsSub.setTypeface(tfBold);
            lblSettingsSub.setTextColor(xm ? XmasTheme.COL_ICE : (lc ? LcarsTheme.COL_GOLD : (hc ? PaganiTheme.COL_MUTED : 0xFF6B87AE)));
        }
        styleSettingsChoiceButton(btnBackSettings, false, LcarsTheme.COL_LAVENDER, XmasTheme.COL_PINE);

        View[] cards = { cardSetSource, cardSetTheme, cardSetLang, cardSetUnits, cardSetFuel, cardSetTrip };
        int[] lcarsBorders = {
                LcarsTheme.COL_ORANGE, LcarsTheme.COL_GOLD, LcarsTheme.COL_LAVENDER,
                LcarsTheme.COL_CYAN, LcarsTheme.COL_AMBER, LcarsTheme.COL_GREEN
        };
        for (int i = 0; i < cards.length; i++) {
            if (cards[i] == null) continue;
            if (xm) {
                cards[i].setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(0xFF081220, XmasTheme.COL_GOLD));
            } else if (lc) {
                cards[i].setBackgroundDrawable(LcarsTheme.makeLcarsBoxDrawable(lcarsBorders[i]));
            } else if (hc) {
                cards[i].setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF101318, 0xFF07090C, 0x48A8B6C6, 5f));
            } else {
                cards[i].setBackgroundResource(R.drawable.honda_tile);
            }
        }

        int titleCol = xm ? XmasTheme.COL_GOLD : (lc ? LcarsTheme.COL_GOLD : (hc ? 0xFF9AA8BA : 0xFF7D99C2));
        int subCol = xm ? XmasTheme.COL_SNOW : (lc ? LcarsTheme.COL_TEXT : (hc ? 0xFFC5D0DE : 0xFF9BB4D8));
        TextView[] titles = {
                lblSetSourceTitle, lblSetThemeTitle, lblSetLangTitle,
                lblSetUnitsTitle, lblSetFuelTitle, lblSetTripTitle
        };
        for (int i = 0; i < titles.length; i++) {
            if (titles[i] != null) {
                titles[i].setTypeface(tfBold);
                titles[i].setTextColor(titleCol);
            }
        }
        TextView[] hints = { tvSetSourceInfo, tvSetLangInfo, lblSetDistUnit, lblSetFuelUnit, tvSetFuelHint, tvSetSysStatus };
        for (int i = 0; i < hints.length; i++) {
            if (hints[i] != null) hints[i].setTextColor(subCol);
        }
        if (tvSetFuelVal != null) {
            tvSetFuelVal.setTypeface(tfBold);
            tvSetFuelVal.setTextColor(xm ? XmasTheme.COL_GOLD : (lc ? LcarsTheme.COL_ORANGE : (hc ? 0xFFFFFFFF : 0xFF48D6FF)));
        }

        refreshSettingsUi();
    }

    private void refreshSettingsUi() {
        if (pageSettings == null) return;
        boolean internal = isInternalCanMode();
        styleSettingsChoiceButton(btnSrcEsp32, !internal, LcarsTheme.COL_ORANGE, XmasTheme.COL_RED);
        styleSettingsChoiceButton(btnSrcInternal, internal, LcarsTheme.COL_GREEN, XmasTheme.COL_PINE);
        if (tvSetSourceInfo != null) {
            if (internal) {
                String base = AppLocale.s(AppLocale.K_SRC_INT_INFO);
                tvSetSourceInfo.setText((internalCanStatusText != null && internalCanStatusText.length() > 0)
                        ? (base + " · " + internalCanStatusText) : base);
            } else {
                tvSetSourceInfo.setText(AppLocale.s(AppLocale.K_SRC_ESP_INFO));
            }
        }

        styleSettingsChoiceButton(btnThemeSolid, CarStatusView.THEME_BLACK_SOLID.equals(carTheme), LcarsTheme.COL_GOLD, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnThemeLcars, CarStatusView.THEME_LCARS.equals(carTheme), LcarsTheme.COL_ORANGE, XmasTheme.COL_GOLD);
        styleSettingsChoiceButton(btnThemeXmas, CarStatusView.THEME_XMAS.equals(carTheme), LcarsTheme.COL_RED, XmasTheme.COL_RED);
        styleSettingsChoiceButton(btnThemeXray, CarStatusView.THEME_XRAY.equals(carTheme), LcarsTheme.COL_LAVENDER, XmasTheme.COL_PINE);

        boolean langIsAuto = AppLocale.LANG_AUTO.equals(appLanguage);
        styleSettingsChoiceButton(btnLangAuto, langIsAuto, LcarsTheme.COL_LAVENDER, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnLangPrev, false, LcarsTheme.COL_GOLD, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnLangPick, !langIsAuto, LcarsTheme.COL_GOLD, XmasTheme.COL_RED);
        styleSettingsChoiceButton(btnLangNext, false, LcarsTheme.COL_GOLD, XmasTheme.COL_PINE);
        if (btnLangPick != null) {
            btnLangPick.setText(AppLocale.getLanguageDisplayName(AppLocale.getResolvedLanguage()));
        }
        if (tvSetLangInfo != null) {
            tvSetLangInfo.setText(langIsAuto
                    ? ("AUTO → " + AppLocale.getLanguageDisplayName(AppLocale.getResolvedLanguage()) + " (27)")
                    : (AppLocale.getLanguageDisplayName(appLanguage) + " (27)"));
        }

        styleSettingsChoiceButton(btnDistAuto, AppLocale.DIST_AUTO.equals(distUnitSetting), LcarsTheme.COL_CYAN, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnDistKm, AppLocale.DIST_KM.equals(distUnitSetting), LcarsTheme.COL_GOLD, XmasTheme.COL_RED);
        styleSettingsChoiceButton(btnDistMi, AppLocale.DIST_MI.equals(distUnitSetting), LcarsTheme.COL_ORANGE, XmasTheme.COL_GOLD);
        if (btnDistAuto != null) {
            btnDistAuto.setText("AUTO (" + AppLocale.distUnitUpper() + ")");
        }

        boolean isMpg = AppLocale.FUEL_MPG_UK.equals(fuelUnitSetting) || AppLocale.FUEL_MPG_US.equals(fuelUnitSetting);
        styleSettingsChoiceButton(btnFuelUnitAuto, AppLocale.FUEL_AUTO.equals(fuelUnitSetting), LcarsTheme.COL_CYAN, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnFuelUnitKml, AppLocale.FUEL_KML.equals(fuelUnitSetting), LcarsTheme.COL_GOLD, XmasTheme.COL_RED);
        styleSettingsChoiceButton(btnFuelUnitL100, AppLocale.FUEL_L100.equals(fuelUnitSetting), LcarsTheme.COL_LAVENDER, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnFuelUnitMpg, isMpg, LcarsTheme.COL_ORANGE, XmasTheme.COL_GOLD);
        if (btnFuelUnitAuto != null) {
            btnFuelUnitAuto.setText("AUTO");
        }
        if (btnFuelUnitMpg != null) {
            btnFuelUnitMpg.setText(AppLocale.FUEL_MPG_US.equals(fuelUnitSetting) ? "MPG US" : "MPG UK");
        }

        if (tvSetFuelVal != null) {
            tvSetFuelVal.setText(String.format("%+.1f %%", fuelCorrectionPct));
        }
        styleSettingsChoiceButton(btnFuelM5, false, LcarsTheme.COL_AMBER, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnFuelM1, false, LcarsTheme.COL_AMBER, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnFuelZero, Math.abs(fuelCorrectionPct) < 0.05, LcarsTheme.COL_GOLD, XmasTheme.COL_GOLD);
        styleSettingsChoiceButton(btnFuelP1, false, LcarsTheme.COL_AMBER, XmasTheme.COL_PINE);
        styleSettingsChoiceButton(btnFuelP5, false, LcarsTheme.COL_AMBER, XmasTheme.COL_PINE);

        if (tvSetFuelHint != null) {
            tvSetFuelHint.setText(internal
                    ? AppLocale.s(AppLocale.K_FUEL_HINT_INT)
                    : AppLocale.s(AppLocale.K_FUEL_HINT_ESP));
        }
        if (btnSetAutoStart != null) {
            btnSetAutoStart.setText(AppLocale.s(AppLocale.K_AUTO_START) + ": "
                    + (autoStartEnabled ? AppLocale.s(AppLocale.K_ON) : AppLocale.s(AppLocale.K_OFF)));
            styleSettingsChoiceButton(btnSetAutoStart, autoStartEnabled, LcarsTheme.COL_GREEN, XmasTheme.COL_PINE);
        }
        styleSettingsChoiceButton(btnSetResetTrip, false, LcarsTheme.COL_RUST, XmasTheme.COL_RED);
        if (tvSetSysStatus != null) {
            tvSetSysStatus.setText("HR-V 1.5L i-VTEC · " + AppLocale.speedUnitUpper() + " · " + AppLocale.fuelUnitUpper());
        }
    }

    private double effectiveTripAKm() {
        return (bcanTripAKm > 0.0) ? bcanTripAKm : tripDistanceKm;
    }

    private void resetTrip() {
        tripDistanceKm = 0.0;
        tripFuelLiters = 0.0;
        fuelHistoryHead = 0;
        fuelHistoryCount = 0;
        saveTripData();
        updateTripUi(0.0, "---", 0.0);
    }

    private static double bcanFuelToKmL(int raw10, int unit) {
        if (raw10 <= 0 || raw10 > 2045) return 0.0;
        double v = raw10 / 10.0;
        if (unit == 0) return Math.min(99.9, v);
        if (unit == 1) return Math.min(99.9, v * 0.425144);
        if (unit == 2) return Math.min(99.9, v * 0.354006);
        return (v > 0.1) ? Math.min(99.9, 100.0 / v) : 0.0;
    }

    private void pushFuelWidget() {
        if (sclassFuelView != null) {
            sclassFuelView.updateBcanFuel(
                    bcanRangeKm,
                    (float) bcanDriveAvgKmL,
                    (float) bcanPrevAvgKmL,
                    bcanTripAvgKmL > 0.1);
            sclassFuelView.updateFuel(
                    lastInstStr, (float) lastInstVal,
                    lastAvgStr, (float) lastAvgVal,
                    (float) effectiveTripAKm(), bcanOdoKm,
                    (float) tripFuelLiters, (float) lastFuelLph,
                    (float) lastSpeedKmh, (float) fuelCorrectionPct,
                    fuelHistory, fuelHistoryHead, fuelHistoryCount, MAX_FUEL_HISTORY);
        }
    }

    private void updateTripUi(double fuelLph, String instStr, double speedKmh) {
        lastInstStr = instStr;
        lastFuelLph = fuelLph;
        lastSpeedKmh = speedKmh;
        try {
            lastInstVal = Double.parseDouble(instStr.replace(',', '.'));
        } catch (NumberFormatException e) {
            lastInstVal = 0.0;
        }
        if (bcanTripAvgKmL > 0.1) {
            lastAvgVal = bcanTripAvgKmL;
            lastAvgStr = String.format("%.1f", lastAvgVal);
        } else if (tripFuelLiters > 0.01 && tripDistanceKm > 0.05) {
            lastAvgVal = tripDistanceKm / tripFuelLiters;
            lastAvgStr = String.format("%.1f", lastAvgVal);
        } else {
            lastAvgVal = 0.0;
            lastAvgStr = "---";
        }
        pushFuelWidget();
    }

    private void showFuelCorrectionDialog() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(24, 20, 24, 10);

        final TextView tvVal = new TextView(this);
        tvVal.setTextSize(26f);
        tvVal.setGravity(Gravity.CENTER);
        tvVal.setText(String.format("Korrektion: %+.1f %%", fuelCorrectionPct));
        layout.addView(tvVal);

        TextView tvHint = new TextView(this);
        tvHint.setTextSize(15f);
        tvHint.setGravity(Gravity.CENTER);
        tvHint.setPadding(0, 6, 0, 16);
        tvHint.setText("Minus sænker vist km/L (f.eks. -6% ved E10)");
        layout.addView(tvHint);

        LinearLayout btnRow = new LinearLayout(this);
        btnRow.setOrientation(LinearLayout.HORIZONTAL);
        btnRow.setGravity(Gravity.CENTER);

        final double[] steps = { -5.0, -1.0, 1.0, 5.0 };
        final String[] labels = { "-5%", "-1%", "+1%", "+5%" };

        for (int i = 0; i < steps.length; i++) {
            final double delta = steps[i];
            Button b = new Button(this);
            b.setText(labels[i]);
            b.setTextSize(18f);
            b.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    fuelCorrectionPct = Math.max(-30.0, Math.min(30.0, fuelCorrectionPct + delta));
                    tvVal.setText(String.format("Korrektion: %+.1f %%", fuelCorrectionPct));
                }
            });
            btnRow.addView(b);
        }
        layout.addView(btnRow);

        new AlertDialog.Builder(this)
                .setTitle("Forbrugskorrektion (km/L)")
                .setView(layout)
                .setNeutralButton("Nulstil (0%)", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        fuelCorrectionPct = 0.0;
                        saveTripData();
                        pushFuelWidget();
                        refreshSettingsUi();
                    }
                })
                .setPositiveButton("Gem", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        saveTripData();
                        pushFuelWidget();
                        refreshSettingsUi();
                    }
                })
                .show();
    }

    private void setBusErrors(boolean fcanErr, boolean bcanErr) {
        if (lblFcanErr != null) lblFcanErr.setVisibility(fcanErr ? View.VISIBLE : View.GONE);
        if (lblBcanErr != null) lblBcanErr.setVisibility(bcanErr ? View.VISIBLE : View.GONE);
        if (busErrOverlay != null) {
            busErrOverlay.setVisibility((fcanErr || bcanErr) ? View.VISIBLE : View.GONE);
        }
    }

    private void selectTab(int index) {
        activeGraphSensor = -1;
        carStatusView.setVisibility(index == 0 ? View.VISIBLE : View.GONE);
        sclassSensorsView.setVisibility(index == 1 ? View.VISIBLE : View.GONE);
        sclassFuelView.setVisibility(index == 2 ? View.VISIBLE : View.GONE);
        pageDtc.setVisibility(View.GONE);
        pageGraph.setVisibility(View.GONE);
        if (pageSettings != null) pageSettings.setVisibility(View.GONE);

        updateTabBarStyle(index);
    }

    private void openObdPage() {
        activeGraphSensor = -1;
        carStatusView.setVisibility(View.GONE);
        sclassSensorsView.setVisibility(View.GONE);
        sclassFuelView.setVisibility(View.GONE);
        pageGraph.setVisibility(View.GONE);
        if (pageSettings != null) pageSettings.setVisibility(View.GONE);
        pageDtc.setVisibility(View.VISIBLE);
        updateTabBarStyle(1);
    }

    private void openGraph(int sensorIndex) {
        activeGraphSensor = sensorIndex;
        carStatusView.setVisibility(View.GONE);
        sclassSensorsView.setVisibility(View.GONE);
        sclassFuelView.setVisibility(View.GONE);
        pageDtc.setVisibility(View.GONE);
        if (pageSettings != null) pageSettings.setVisibility(View.GONE);
        pageGraph.setVisibility(View.VISIBLE);
        updateTabBarStyle(1);
        updateGraphWindowButtons();
        refreshGraphView();
    }

    @SuppressWarnings("deprecation")
    private void updateTabBarStyle(int activeIdx) {
        if (activeIdx >= 0) {
            currentActiveTab = activeIdx;
        }
        boolean settingsOpen = (pageSettings != null && pageSettings.getVisibility() == View.VISIBLE);
        boolean hc = isHypercarTheme();
        boolean lc = isLcarsTheme();
        boolean xm = isXmasTheme();
        Typeface tfBold = PaganiTheme.TF_SANS_BOLD;
        Button[] tabs = { tabCar, tabSensors, tabFuel };
        int[] lcarsTabCols = { LcarsTheme.COL_ORANGE, LcarsTheme.COL_GOLD, LcarsTheme.COL_LAVENDER };
        for (int i = 0; i < tabs.length; i++) {
            boolean act = (!settingsOpen && i == activeIdx);
            tabs[i].setTypeface(tfBold);
            if (xm) {
                tabs[i].setBackgroundDrawable(XmasTheme.makeXmasTabDrawable(act, i));
                tabs[i].setTextColor(act ? XmasTheme.COL_SNOW : XmasTheme.COL_GOLD);
            } else if (lc) {
                tabs[i].setBackgroundDrawable(LcarsTheme.makeLcarsTabDrawable(act, i));
                tabs[i].setTextColor(act ? LcarsTheme.COL_BG : lcarsTabCols[i]);
            } else if (hc) {
                tabs[i].setBackgroundDrawable(PaganiTheme.makePaganiTabDrawable(act));
                tabs[i].setTextColor(act ? 0xFFFFFFFF : 0xFF7D8794);
            } else {
                tabs[i].setBackgroundResource(act ? R.drawable.honda_tab_active : R.drawable.honda_tab_inactive);
                tabs[i].setTextColor(act ? Color.parseColor("#F4F9FF") : Color.parseColor("#6B82A6"));
            }
        }
    }

    @SuppressWarnings("deprecation")
    private void updateGraphWindowButtons() {
        boolean hc = isHypercarTheme();
        boolean lc = isLcarsTheme();
        boolean xm = isXmasTheme();
        Typeface tfBold = PaganiTheme.TF_SANS_BOLD;
        btnWindow1m.setTypeface(tfBold);
        btnWindow5m.setTypeface(tfBold);
        if (xm) {
            boolean a1 = (graphWindowSec == 60);
            btnWindow1m.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(a1 ? XmasTheme.COL_RED : 0xFF0A1422, XmasTheme.COL_GOLD));
            btnWindow1m.setTextColor(a1 ? XmasTheme.COL_SNOW : XmasTheme.COL_GOLD);

            boolean a5 = (graphWindowSec == 300);
            btnWindow5m.setBackgroundDrawable(XmasTheme.makeXmasButtonDrawable(a5 ? XmasTheme.COL_PINE : 0xFF0A1422, XmasTheme.COL_GOLD));
            btnWindow5m.setTextColor(a5 ? XmasTheme.COL_SNOW : XmasTheme.COL_GOLD);
        } else if (lc) {
            boolean a1 = (graphWindowSec == 60);
            btnWindow1m.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_GOLD, a1));
            btnWindow1m.setTextColor(a1 ? LcarsTheme.COL_BG : LcarsTheme.COL_GOLD);

            boolean a5 = (graphWindowSec == 300);
            btnWindow5m.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_LAVENDER, a5));
            btnWindow5m.setTextColor(a5 ? LcarsTheme.COL_BG : LcarsTheme.COL_LAVENDER);
        } else if (hc) {
            boolean a1 = (graphWindowSec == 60);
            btnWindow1m.setBackgroundDrawable(a1
                    ? PaganiTheme.makeBoxDrawable(0xFF2B333E, 0xFF151A22, 0xFFF4F8FC, 4f)
                    : PaganiTheme.makeBoxDrawable(0xFF14181F, 0xFF090C10, 0x48A8B6C6, 4f));
            btnWindow1m.setTextColor(a1 ? 0xFFFFFFFF : 0xFF8E9BAC);

            boolean a5 = (graphWindowSec == 300);
            btnWindow5m.setBackgroundDrawable(a5
                    ? PaganiTheme.makeBoxDrawable(0xFF2B333E, 0xFF151A22, 0xFFF4F8FC, 4f)
                    : PaganiTheme.makeBoxDrawable(0xFF14181F, 0xFF090C10, 0x48A8B6C6, 4f));
            btnWindow5m.setTextColor(a5 ? 0xFFFFFFFF : 0xFF8E9BAC);
        } else {
            btnWindow1m.setBackgroundResource(graphWindowSec == 60 ? R.drawable.honda_tile_active : R.drawable.honda_tile);
            btnWindow1m.setTextColor(graphWindowSec == 60 ? Color.parseColor("#F4FAFF") : Color.parseColor("#7D99C2"));
            btnWindow5m.setBackgroundResource(graphWindowSec == 300 ? R.drawable.honda_tile_active : R.drawable.honda_tile);
            btnWindow5m.setTextColor(graphWindowSec == 300 ? Color.parseColor("#F4FAFF") : Color.parseColor("#7D99C2"));
        }
    }

    private void refreshGraphView() {
        if (activeGraphSensor < 0 || activeGraphSensor >= SENSOR_COUNT) return;

        float[] series;
        float latest = 0f, minVal = 0f, maxVal = 0f, avgVal = 0f;
        boolean hasData;

        synchronized (history) {
            int n = Math.min(historyCount, graphWindowSec);
            hasData = n > 0;
            series = new float[n];
            int start = (historyHead - n + MAX_HISTORY) % MAX_HISTORY;
            float sum = 0f;
            for (int i = 0; i < n; i++) {
                float rawV = history[activeGraphSensor][(start + i) % MAX_HISTORY];
                float v = (activeGraphSensor == 4) ? AppLocale.convertSpeedF(rawV) : rawV;
                series[i] = v;
                sum += v;
                if (i == 0) {
                    minVal = v;
                    maxVal = v;
                } else {
                    if (v < minVal) minVal = v;
                    if (v > maxVal) maxVal = v;
                }
            }
            if (hasData) {
                latest = series[n - 1];
                avgVal = sum / n;
            }
        }

        String name = AppLocale.getSensorName(activeGraphSensor).toUpperCase();
        String unit = AppLocale.getSensorUnit(activeGraphSensor);
        if (hasData) {
            String fmt = (activeGraphSensor == 8) ? "%.2f"
                    : (activeGraphSensor == 15 ? "%+.1f"
                    : ((activeGraphSensor == 2 || activeGraphSensor == 6
                        || activeGraphSensor == 12 || activeGraphSensor == 13) ? "%.1f" : "%.0f"));
            tvGraphTitle.setText(name + "   " + String.format(fmt, latest) + " " + unit
                    + "   ·   " + AppLocale.s(AppLocale.K_MIN_LBL) + " " + String.format(fmt, minVal)
                    + "  |  " + AppLocale.s(AppLocale.K_AVG_LBL) + " " + String.format(fmt, avgVal)
                    + "  |  " + AppLocale.s(AppLocale.K_MAX_LBL) + " " + String.format(fmt, maxVal));
        } else {
            tvGraphTitle.setText(name + "   --- " + unit);
        }

        sensorGraph.setData(series, graphWindowSec, unit);
    }

    private void resetObdModulePills() {
        for (int i = 0; i < MODULE_ADDRS.length; i++) {
            setObdPillState(MODULE_ADDRS[i], 0);
        }
    }

    // state: 0=idle, 1=ok, 2=fault, 3=warn
    @SuppressWarnings("deprecation")
    private void setObdPillState(String addrHex, int state) {
        int idx = -1;
        for (int i = 0; i < MODULE_ADDRS.length; i++) {
            if (MODULE_ADDRS[i].equalsIgnoreCase(addrHex)) {
                idx = i;
                break;
            }
        }
        if (idx < 0 || pillMods[idx] == null) return;
        pillStates[idx] = state;
        boolean hc = isHypercarTheme();
        boolean lc = isLcarsTheme();
        String sh = MODULE_SHORTS[idx];
        TextView tv = pillMods[idx];
        tv.setTypeface(PaganiTheme.TF_SANS_BOLD);
        if (state == 1) {
            tv.setText(sh + "\nOK");
            if (lc) {
                tv.setTextColor(LcarsTheme.COL_BG);
                tv.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_GREEN, true));
            } else if (hc) {
                tv.setTextColor(0xFF4CE8B2);
                tv.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF0C1F1A, 0xFF07120F, 0x963AD49F, 4f));
            } else {
                tv.setTextColor(Color.parseColor("#4BF0C0"));
                tv.setBackgroundResource(R.drawable.sclass_pill_ok);
            }
        } else if (state == 2) {
            tv.setText(sh + "\nFEJL");
            if (lc) {
                tv.setTextColor(LcarsTheme.COL_WHITE);
                tv.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_RED, true));
            } else if (hc) {
                tv.setTextColor(0xFFFF6B78);
                tv.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF2B0B11, 0xFF140508, 0xB9FF2A3C, 4f));
            } else {
                tv.setTextColor(Color.parseColor("#FF7878"));
                tv.setBackgroundResource(R.drawable.sclass_pill_fault);
            }
        } else if (state == 3) {
            tv.setText(sh + "\n--");
            if (lc) {
                tv.setTextColor(LcarsTheme.COL_BG);
                tv.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_AMBER, true));
            } else if (hc) {
                tv.setTextColor(0xFFF7BE59);
                tv.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF261B0A, 0xFF120D05, 0x91F5A623, 4f));
            } else {
                tv.setTextColor(Color.parseColor("#FFCA72"));
                tv.setBackgroundResource(R.drawable.sclass_pill_warn);
            }
        } else {
            tv.setText(sh + "\n—");
            if (lc) {
                tv.setTextColor(LcarsTheme.COL_GOLD);
                tv.setBackgroundDrawable(LcarsTheme.makeLcarsButtonDrawable(LcarsTheme.COL_LAVENDER, false));
            } else if (hc) {
                tv.setTextColor(0xFF8E9BAC);
                tv.setBackgroundDrawable(PaganiTheme.makeBoxDrawable(0xFF14181F, 0xFF0A0D11, 0x44A8B6C6, 4f));
            } else {
                tv.setTextColor(Color.parseColor("#6E8AB2"));
                tv.setBackgroundResource(R.drawable.sclass_pill_idle);
            }
        }
    }

    private void renderDtcConsoleHtml() {
        StringBuilder html = new StringBuilder();
        for (int i = 0; i < scanReportLines.size(); i++) {
            if (i > 0) html.append("<br>");
            String ln = scanReportLines.get(i);
            String esc = ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;");
            String col;
            if (ln.startsWith("[FEJL]") || ln.startsWith("   ->")) {
                col = isHypercarTheme() ? "#FF6B78" : "#FF7C7C";
            } else if (ln.startsWith("[OK]")) {
                col = isHypercarTheme() ? "#4CE8B2" : "#4BF0C0";
            } else if (ln.startsWith("[--]")) {
                col = isHypercarTheme() ? "#F7BE59" : "#FFCA72";
            } else {
                col = isHypercarTheme() ? "#E4ECF4" : "#DCEEFF";
            }
            html.append("<font color='").append(col).append("'>").append(esc).append("</font>");
        }
        txtDtc.setText(Html.fromHtml(html.toString()));
    }

    private String getModuleNameByAddr(String addrHex) {
        for (int i = 0; i < MODULE_ADDRS.length; i++) {
            if (MODULE_ADDRS[i].equalsIgnoreCase(addrHex)) {
                return MODULE_NAMES[i];
            }
        }
        return "Modul 0x" + addrHex;
    }

    private String describeDtc(String code) {
        if (code == null || code.length() < 5) return code;
        char prefix = code.charAt(0);
        char typeDigit = code.charAt(1);
        String sys = (prefix == 'P') ? "Motor/Drivlinje" :
                     (prefix == 'C') ? "Chassis/ABS/EPS" :
                     (prefix == 'B') ? "Karrosseri/SRS" :
                     (prefix == 'U') ? "CAN-netværk" : "Ukendt";
        String origin = (typeDigit == '0') ? "OBD" : "Honda";
        return code + " (" + origin + " - " + sys + ")";
    }

    @Override
    protected void onResume() {
        super.onResume();
        isForeground = true;
        if (!isActiveDataSourceRunning()) {
            startActiveDataSource();
        }
    }

    @Override
    protected void onPause() {
        isForeground = false;
        super.onPause();
        saveTripData();
    }

    @Override
    protected void onDestroy() {
        saveTripData();
        super.onDestroy();
        stopAllDataSources();
    }

    private boolean isActiveDataSourceRunning() {
        if (isInternalCanMode()) {
            return internalCanBridge != null && internalCanBridge.isRunning();
        }
        return isRunning;
    }

    private void startActiveDataSource() {
        if (isInternalCanMode()) {
            stopUdpListener();
            startInternalCanBridge();
        } else {
            stopInternalCanBridge();
            startUdpListener();
        }
    }

    private void stopAllDataSources() {
        stopUdpListener();
        stopInternalCanBridge();
    }

    private void startInternalCanBridge() {
        stopInternalCanBridge();
        internalCanBridge = new InternalCanBridge(this, new InternalCanBridge.Listener() {
            @Override
            public void onInternalCanUpdate(final InternalCanBridge.Snapshot snap) {
                if (!isInternalCanMode() || internalUiPending) return;
                internalUiPending = true;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        internalUiPending = false;
                        if (!isInternalCanMode() || isFinishing()) return;
                        handleInternalCanSnapshot(snap);
                    }
                });
            }

            @Override
            public void onInternalCanError(final String message) {
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (!isInternalCanMode() || isFinishing()) return;
                        internalCanStatusText = message;
                        setBusErrors(true, true);
                        refreshSettingsUi();
                    }
                });
            }
        });
        boolean ok = internalCanBridge.start();
        if (ok) {
            internalCanStatusText = "PowerMcu aktiv · Wi-Fi/UDP slukket";
        }
        refreshSettingsUi();
    }

    private void stopInternalCanBridge() {
        if (internalCanBridge != null) {
            internalCanBridge.stop();
            internalCanBridge = null;
        }
        internalUiPending = false;
    }

    private void handleInternalCanSnapshot(InternalCanBridge.Snapshot s) {
        long nowMs = System.currentTimeMillis();
        if (s.lastFcanMs > 0L) lastFcanMs = s.lastFcanMs;
        if (s.lastBcanMs > 0L) lastBcanMs = s.lastBcanMs;

        bcanTripAKm = Math.max(0L, s.tripA10) / 10.0;
        int canFuelU = (s.tripAvgUnit >= 0) ? s.tripAvgUnit : s.driveAvgUnit;
        if (AppLocale.updateCarCanUnits(s.rangeUnit, canFuelU)) {
            refreshSettingsUi();
        }
        if (s.rangeKm >= 0 && s.rangeKm <= 2045) {
            bcanRangeKm = s.rangeKm;
        }
        double tripAvg = bcanFuelToKmL(s.tripAvg10, s.tripAvgUnit);
        if (tripAvg > 0.1) {
            bcanTripAvgKmL = tripAvg;
            lastAvgVal = bcanTripAvgKmL;
            lastAvgStr = String.format("%.1f", lastAvgVal);
        }
        double driveAvg = bcanFuelToKmL(s.driveAvg10, s.driveAvgUnit);
        if (driveAvg > 0.1) bcanDriveAvgKmL = driveAvg;
        double prevAvg = bcanFuelToKmL(s.prevAvg10, s.driveAvgUnit);
        if (prevAvg > 0.1) bcanPrevAvgKmL = prevAvg;

        String instStr = s.hasInstFuel ? String.format("%.1f", s.instKmL) : "---";
        double instVal = s.hasInstFuel ? s.instKmL : 0.0;

        boolean recordSample = (nowMs - lastHistoryMs >= 1000L);
        float[] vals = new float[SENSOR_COUNT];
        vals[0] = s.rpm;
        vals[1] = s.hasTemp ? s.coolantC : 0f;
        vals[4] = s.speedKmh;
        vals[5] = s.hasTemp ? s.intakeC : 0f;
        vals[14] = Math.max(0f, (s.brakePress - 101) * 0.2f);
        vals[15] = s.hasSteer ? s.steerDeg : 0f;
        if (recordSample) {
            lastHistoryMs = nowMs;
            synchronized (history) {
                for (int i = 0; i < SENSOR_COUNT; i++) {
                    history[i][historyHead] = vals[i];
                }
                historyHead = (historyHead + 1) % MAX_HISTORY;
                if (historyCount < MAX_HISTORY) historyCount++;
            }
            fuelHistory[fuelHistoryHead] = (float) Math.min(30.0, instVal);
            fuelHistoryHead = (fuelHistoryHead + 1) % MAX_FUEL_HISTORY;
            if (fuelHistoryCount < MAX_FUEL_HISTORY) fuelHistoryCount++;
        }

        synchronized (history) {
            sclassSensorsView.updateValues(vals, history, historyHead, historyCount, MAX_HISTORY);
        }

        updateTripUi(0.0, instStr, s.speedKmh);

        boolean isHighTemp = s.hasTemp && s.coolantC > HIGH_TEMP_THRESHOLD;
        if (carStatusView != null) {
            carStatusView.updateBcanFuel(bcanRangeKm, lastAvgStr);
            carStatusView.updateTelemetry(
                    lastInstStr, lastAvgStr, effectiveTripAKm(),
                    String.format("%d", s.rpm),
                    String.format("%d", s.speedKmh),
                    s.hasTemp ? String.format("%.0f", s.coolantC) : "---",
                    isHighTemp, s.rpm, lastInstVal);
            carStatusView.updateLcarsExtras(
                    s.hasTemp ? String.format("%.0f°C", s.intakeC) : "---",
                    s.speedKmh, (s.lastBcanMs > 0L));
            carStatusView.updateState(
                    s.blinkLeft, s.blinkRight, s.wiperMode, s.lightMode,
                    0, s.brakeOn, s.brakePress, s.epbOn, s.epbOn ? 3 : 0, s.reverse,
                    s.doorFl, false, false, false, false, false,
                    s.fogFront, s.fogRear, 0, 0, 0L, s.tripA10,
                    s.hasClimate, s.climFan, s.climTempL10, s.climTempR10,
                    s.climMode, s.climAc, s.climRecirc, s.climRearDef, s.climSync);
        }
        if (recordSample && activeGraphSensor >= 0) {
            refreshGraphView();
        }
        boolean fcanErr = (lastFcanMs > 0L && (nowMs - lastFcanMs) > 4000L);
        boolean bcanErr = (lastBcanMs > 0L && (nowMs - lastBcanMs) > 6000L);
        setBusErrors(fcanErr, bcanErr);
    }

    private void sendUdpCommand(final String cmd) {
        if (isInternalCanMode()) return;
        new Thread(new Runnable() {
            @Override
            public void run() {
                DatagramSocket txSocket = null;
                try {
                    txSocket = new DatagramSocket();
                    byte[] data = cmd.getBytes("UTF-8");
                    InetAddress espAddr = InetAddress.getByName(ESP_IP);
                    DatagramPacket packet = new DatagramPacket(data, data.length, espAddr, UDP_PORT);
                    txSocket.send(packet);
                } catch (Exception ignored) {
                } finally {
                    if (txSocket != null) txSocket.close();
                }
            }
        }).start();
    }

    private void startUdpListener() {
        isRunning = true;
        udpThread = new Thread(new Runnable() {
            @Override
            public void run() {
                listenForUdpPackets();
            }
        });
        udpThread.start();
    }

    private void stopUdpListener() {
        isRunning = false;
        if (udpSocket != null) {
            try { udpSocket.close(); } catch (Exception ignored) {}
            udpSocket = null;
        }
    }

    private void listenForUdpPackets() {
        byte[] buffer = new byte[512];
        while (isRunning) {
            DatagramSocket sock = null;
            try {
                sock = new DatagramSocket(null);
                sock.setReuseAddress(true);
                sock.bind(new InetSocketAddress(UDP_PORT));
                sock.setSoTimeout(SOCKET_TIMEOUT_MS);
                udpSocket = sock;

                DatagramPacket packet = new DatagramPacket(buffer, buffer.length);
                while (isRunning) {
                    try {
                        packet.setLength(buffer.length);
                        sock.receive(packet);
                        String payload = new String(
                                packet.getData(), packet.getOffset(), packet.getLength(), "UTF-8"
                        ).trim();
                        handlePayload(payload);
                    } catch (SocketTimeoutException e) {
                        if (isRunning) showWaitingState();
                    } catch (IOException e) {
                        if (isRunning) showWaitingState();
                    }
                }
            } catch (final Exception e) {
                if (isRunning) {
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            if (!isRunning || isFinishing()) return;
                            setBusErrors(true, true);
                        }
                    });
                    try {
                        Thread.sleep(1500L);
                    } catch (InterruptedException ignored) {
                        break;
                    }
                }
            } finally {
                if (sock != null) {
                    try { sock.close(); } catch (Exception ignored) {}
                }
                if (udpSocket == sock) {
                    udpSocket = null;
                }
            }
        }
    }

    private void handlePayload(String payload) {
        if (payload == null || payload.length() == 0) return;

        if (payload.startsWith("SCAN_PROG:")) {
            final String[] parts = payload.substring(10).split(":", 2);
            if (parts.length == 2) {
                final String[] frac = parts[0].split("/");
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (frac.length == 2) {
                            try {
                                int cur = Integer.parseInt(frac[0]);
                                int tot = Integer.parseInt(frac[1]);
                                pbScan.setMax(tot);
                                pbScan.setProgress(cur);
                            } catch (NumberFormatException ignored) {}
                        }
                        tvScanProgress.setText("SCANNER " + parts[0] + ": " + parts[1].toUpperCase());
                    }
                });
            }
            return;
        }

        if ("SCAN_DONE".equals(payload)) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    pbScan.setProgress(pbScan.getMax());
                    tvScanProgress.setText("SCANNING FÆRDIG");
                    sclassSensorsView.setObdStatus(obdFaultCount > 0 ? 2 : 1, obdFaultCount);
                }
            });
            return;
        }

        if (payload.startsWith("UDS_RES:")) {
            final String[] parts = payload.substring(8).split(":", 2);
            if (parts.length == 2) {
                final String addr = parts[0].trim().toUpperCase();
                final String modName = getModuleNameByAddr(addr);
                final String data = parts[1].trim();
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if ("INGEN".equals(data)) {
                            setObdPillState(addr, 1);
                            scanReportLines.add("[OK] " + modName + ": Ingen fejl");
                        } else if ("INGEN_SVAR".equals(data) || "AFVIST".equals(data)) {
                            setObdPillState(addr, 3);
                            scanReportLines.add("[--] " + modName + ": " + data);
                        } else {
                            setObdPillState(addr, 2);
                            scanReportLines.add("[FEJL] " + modName + ":");
                            String[] codes = data.split(",");
                            for (int i = 0; i < codes.length; i++) {
                                String c = codes[i].trim();
                                if (c.length() > 0) {
                                    obdFaultCount++;
                                    scanReportLines.add("   -> " + describeDtc(c));
                                }
                            }
                        }
                        renderDtcConsoleHtml();
                        sclassSensorsView.setObdStatus(obdFaultCount > 0 ? 2 : 1, obdFaultCount);
                    }
                });
            }
            return;
        }

        if (payload.startsWith("UDS_CLR:")) {
            final String[] parts = payload.substring(8).split(":", 2);
            if (parts.length == 2) {
                final String addr = parts[0].trim().toUpperCase();
                final String modName = getModuleNameByAddr(addr);
                final boolean ok = "OK".equals(parts[1].trim());
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (ok) {
                            setObdPillState(addr, 1);
                            obdFaultCount = 0;
                            sclassSensorsView.setObdStatus(1, 0);
                        }
                        tvScanProgress.setText(ok ? "SLETNING GENNEMFØRT" : "SLETNING AFVIST / FEJLEDE");
                        txtDtc.setTextColor(Color.parseColor(ok ? "#4BF0C0" : "#FF7C7C"));
                        txtDtc.setText(modName + ": "
                                + (ok ? "Fejlkoder slettet!"
                                      : "Kunne ikke slette (tjek at motor er slukket og tænding på)."));
                    }
                });
            }
            return;
        }

        if (payload.startsWith("FCAN:")) {
            handleFcanPayload(payload.substring(5));
            return;
        }

        // Live-sensorer (14 kommaseparerede værdier fra ESP32)
        final String[] p = payload.split(",");
        if (p.length < UDP_SENSOR_COUNT) return;

        final float[] vals = new float[SENSOR_COUNT];
        for (int i = 0; i < UDP_SENSOR_COUNT; i++) {
            try {
                vals[i] = Float.parseFloat(p[i].trim());
            } catch (NumberFormatException e) {
                vals[i] = 0f;
            }
        }

        long now = System.currentTimeMillis();
        boolean recordedSample = false;
        if (now - lastHistoryMs >= 1000L) {
            lastHistoryMs = now;
            synchronized (history) {
                for (int i = 0; i < SENSOR_COUNT; i++) {
                    history[i][historyHead] = vals[i];
                }
                historyHead = (historyHead + 1) % MAX_HISTORY;
                if (historyCount < MAX_HISTORY) historyCount++;
            }
            recordedSample = true;
        }
        final boolean updateGraph = recordedSample;
        final boolean isHighTemp = vals[1] > HIGH_TEMP_THRESHOLD;

        if (obdUiPending && !updateGraph) return;
        obdUiPending = true;
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                obdUiPending = false;
                if (!isRunning || isFinishing()) return;
                // Opdatér S-Class Sensor-side med alle 14 sensorer + sparklines
                synchronized (history) {
                    sclassSensorsView.updateValues(vals, history, historyHead, historyCount, MAX_HISTORY);
                }

                // Beregn km/L og Trip (med forbrugskorrektion) + auto-gem hvert 10. sek
                double speedKmh = vals[4];
                double mafGs = vals[6];
                double corrFactor = 1.0 + (fuelCorrectionPct / 100.0);
                double fuelLps = (mafGs / PETROL_GRAMS_AIR_PER_LITER) / corrFactor;
                double fuelLph = fuelLps * 3600.0;

                long calcNow = System.currentTimeMillis();
                if (lastTripCalcMs > 0L) {
                    double dtSec = (calcNow - lastTripCalcMs) / 1000.0;
                    if (dtSec > 0.0 && dtSec <= 2.0) {
                        tripDistanceKm += (speedKmh * dtSec) / 3600.0;
                        tripFuelLiters += fuelLps * dtSec;
                    }
                }
                lastTripCalcMs = calcNow;

                String instStr;
                double instVal;
                if (speedKmh < 1.0) {
                    instStr = "0.0";
                    instVal = 0.0;
                } else if (fuelLph < 0.05) {
                    instStr = "99.9";
                    instVal = 30.0;
                } else {
                    double kml = Math.min(99.9, speedKmh / fuelLph);
                    instStr = String.format("%.1f", kml);
                    instVal = kml;
                }

                if (updateGraph) {
                    fuelHistory[fuelHistoryHead] = (float) Math.min(30.0, instVal);
                    fuelHistoryHead = (fuelHistoryHead + 1) % MAX_FUEL_HISTORY;
                    if (fuelHistoryCount < MAX_FUEL_HISTORY) fuelHistoryCount++;
                }

                updateTripUi(fuelLph, instStr, speedKmh);

                if (calcNow - lastTripSaveMs >= 30000L) {
                    lastTripSaveMs = calcNow;
                    saveTripData();
                }

                // Opdatér venstre telemetri-kolonne på BIL STATUS
                carStatusView.updateTelemetry(
                        lastInstStr, lastAvgStr, effectiveTripAKm(),
                        String.format("%.0f", vals[0]),
                        String.format("%.0f", vals[4]),
                        String.format("%.0f", vals[1]),
                        isHighTemp, vals[0], lastInstVal);

                long nowMs = System.currentTimeMillis();
                boolean fcanErr = (lastFcanMs > 0L && (nowMs - lastFcanMs) > 4000L);
                boolean bcanErr = (lastBcanMs > 0L && (nowMs - lastBcanMs) > 6000L);
                carStatusView.updateLcarsExtras(
                        String.format("%.1fV", vals[2]),
                        vals[4],
                        (lastBcanMs > 0L && !bcanErr));

                if (updateGraph && activeGraphSensor >= 0) {
                    refreshGraphView();
                }

                setBusErrors(fcanErr, bcanErr);
            }
        });
    }

    private void handleFcanPayload(String body) {
        int bl = 0, br = 0, wip = 0, lgt = 0, clu = 0, brk = 0, brkp = 0, epb = 0, epbs = 0, rev = 0;
        int fl = 0, fr = 0, rl = 0, rr = 0, tr = 0, hd = 0;
        int ffog = 0, rfog = 0, shl = 0, shr = 0;
        long odo = 0L, trpA = 0L;
        int rng = -1, avg10 = 0, avgU = 3, dAvg10 = 0, pAvg10 = 0, drvU = 3;
        int cFan = 0, cTempL10 = 0, cTempR10 = 0, cMode = 0, cAc = 0, cRec = 0, cDef = 0, cSyn = 0;

        String[] pairs = body.split(";");
        for (int i = 0; i < pairs.length; i++) {
            String[] kv = pairs[i].split("=", 2);
            if (kv.length != 2) continue;
            String k = kv[0].trim();
            String vStr = kv[1].trim();
            if ("ODO".equals(k)) {
                try { odo = Long.parseLong(vStr); } catch (NumberFormatException ignored) {}
                continue;
            }
            if ("TRPA".equals(k)) {
                try { trpA = Long.parseLong(vStr); } catch (NumberFormatException ignored) {}
                continue;
            }
            int val;
            try {
                val = Integer.parseInt(vStr);
            } catch (NumberFormatException e) {
                continue;
            }
            if ("BL".equals(k)) bl = val;
            else if ("BR".equals(k)) br = val;
            else if ("WIP".equals(k)) wip = val;
            else if ("LGT".equals(k)) lgt = val;
            else if ("CLU".equals(k)) clu = val;
            else if ("BRK".equals(k)) brk = val;
            else if ("BRKP".equals(k)) brkp = val;
            else if ("EPB".equals(k)) epb = val;
            else if ("EPBS".equals(k)) epbs = val;
            else if ("REV".equals(k)) rev = val;
            else if ("DRV".equals(k) || "FL".equals(k)) fl = val;
            else if ("FR".equals(k) || "PAS".equals(k)) fr = val;
            else if ("RL".equals(k)) rl = val;
            else if ("RR".equals(k)) rr = val;
            else if ("TR".equals(k) || "TRK".equals(k)) tr = val;
            else if ("HD".equals(k) || "HOOD".equals(k)) hd = val;
            else if ("FFOG".equals(k)) ffog = val;
            else if ("RFOG".equals(k)) rfog = val;
            else if ("SHL".equals(k)) shl = val;
            else if ("SHR".equals(k)) shr = val;
            else if ("RNG".equals(k)) rng = val;
            else if ("AVG10".equals(k)) avg10 = val;
            else if ("AVGU".equals(k)) avgU = val;
            else if ("DAVG10".equals(k)) dAvg10 = val;
            else if ("PAVG10".equals(k)) pAvg10 = val;
            else if ("DRVU".equals(k)) drvU = val;
            else if ("CFAN".equals(k)) cFan = val;
            else if ("CTL".equals(k)) cTempL10 = val;
            else if ("CTR".equals(k)) cTempR10 = val;
            else if ("CMOD".equals(k)) cMode = val;
            else if ("CAC".equals(k)) cAc = val;
            else if ("CREC".equals(k)) cRec = val;
            else if ("CDEF".equals(k)) cDef = val;
            else if ("CSYN".equals(k)) cSyn = val;
        }

        final boolean fBl = (bl != 0);
        final boolean fBr = (br != 0);
        final int fWip = wip;
        final int fLgt = lgt;
        final int fClu = clu;
        final boolean fBrk = (brk != 0);
        final int fBrkp = brkp;
        final boolean fEpb = (epb != 0);
        final int fEpbs = epbs;
        final boolean fRev = (rev != 0);
        final boolean fFl = (fl != 0);
        final boolean fFr = (fr != 0);
        final boolean fRl = (rl != 0);
        final boolean fRr = (rr != 0);
        final boolean fTr = (tr != 0);
        final boolean fHd = (hd != 0);
        final boolean fFfog = (ffog != 0);
        final boolean fRfog = (rfog != 0);
        final int fShl = shl;
        final int fShr = shr;
        final long fOdo = odo;
        final long fTrpA = trpA;
        final int fRng = rng;
        final int fFuelUnitCode = (avg10 > 0) ? avgU : ((dAvg10 > 0 || pAvg10 > 0) ? drvU : -1);
        final double fTripAvgKmL = bcanFuelToKmL(avg10, avgU);
        final double fDriveAvgKmL = bcanFuelToKmL(dAvg10, drvU);
        final double fPrevAvgKmL = bcanFuelToKmL(pAvg10, drvU);
        final boolean fHasClim = (cFan > 0 || cTempL10 > 0 || cMode != 0 || cAc != 0 || cDef != 0);
        final int fCFan = cFan;
        final int fCTempL10 = cTempL10;
        final int fCTempR10 = cTempR10;
        final int fCMode = cMode;
        final int fCAc = cAc;
        final boolean fCRec = (cRec != 0);
        final boolean fCDef = (cDef != 0);
        final boolean fCSyn = (cSyn != 0);
        final boolean bcanActive = (fOdo > 0L || fTrpA > 0L || fRng >= 0 || fTripAvgKmL > 0.1
                || fHasClim || fFfog || fRfog || fShl > 0 || fShr > 0);

        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (!isRunning || isFinishing()) return;
                long nowMs = System.currentTimeMillis();
                lastFcanMs = nowMs;
                if (bcanActive) {
                    lastBcanMs = nowMs;
                }
                bcanOdoKm = Math.max(0L, fOdo);
                bcanTripAKm = Math.max(0L, fTrpA) / 10.0;
                if (fFuelUnitCode >= 0 && AppLocale.updateCarCanUnits(-1, fFuelUnitCode)) {
                    refreshSettingsUi();
                }
                if (fRng >= 0 && fRng <= 2045) {
                    bcanRangeKm = fRng;
                }
                if (fTripAvgKmL > 0.1) {
                    bcanTripAvgKmL = fTripAvgKmL;
                    lastAvgVal = bcanTripAvgKmL;
                    lastAvgStr = String.format("%.1f", lastAvgVal);
                }
                if (fDriveAvgKmL > 0.1) {
                    bcanDriveAvgKmL = fDriveAvgKmL;
                }
                if (fPrevAvgKmL > 0.1) {
                    bcanPrevAvgKmL = fPrevAvgKmL;
                }
                if (carStatusView != null) {
                    carStatusView.updateBcanFuel(bcanRangeKm, lastAvgStr);
                    carStatusView.updateState(
                            fBl, fBr, fWip, fLgt, fClu, fBrk, fBrkp, fEpb, fEpbs, fRev,
                            fFl, fFr, fRl, fRr, fTr, fHd,
                            fFfog, fRfog, fShl, fShr, fOdo, fTrpA,
                            fHasClim, fCFan, fCTempL10, fCTempR10, fCMode, fCAc, fCRec, fCDef, fCSyn);
                }
                pushFuelWidget();

                boolean bcanErr = (lastBcanMs > 0L && (nowMs - lastBcanMs) > 6000L);
                setBusErrors(false, bcanErr);
            }
        });
    }

    private void showWaitingState() {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (!isRunning || isFinishing()) return;
                if (sclassSensorsView != null) sclassSensorsView.setWaiting();
                updateTripUi(0.0, "---", 0.0);
                if (carStatusView != null) {
                    carStatusView.updateTelemetry(
                            "---", lastAvgStr, effectiveTripAKm(),
                            "---", "---", "---", false, 0.0, 0.0);
                }
                setBusErrors(true, true);
            }
        });
    }
}
