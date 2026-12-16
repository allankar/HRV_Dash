package dk.hrv.udpinfo;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.util.AttributeSet;
import android.view.View;

public class CarStatusView extends View {

    // 6-bit maske: FL=1, FR=2, RL=4, RR=8, TRUNK=16, HOOD=32 (64 kombinationer)
    private static final int[] DOOR_RES_IDS = new int[] {
        R.drawable.hrv_doors_00, R.drawable.hrv_doors_01, R.drawable.hrv_doors_02, R.drawable.hrv_doors_03,
        R.drawable.hrv_doors_04, R.drawable.hrv_doors_05, R.drawable.hrv_doors_06, R.drawable.hrv_doors_07,
        R.drawable.hrv_doors_08, R.drawable.hrv_doors_09, R.drawable.hrv_doors_10, R.drawable.hrv_doors_11,
        R.drawable.hrv_doors_12, R.drawable.hrv_doors_13, R.drawable.hrv_doors_14, R.drawable.hrv_doors_15,
        R.drawable.hrv_doors_16, R.drawable.hrv_doors_17, R.drawable.hrv_doors_18, R.drawable.hrv_doors_19,
        R.drawable.hrv_doors_20, R.drawable.hrv_doors_21, R.drawable.hrv_doors_22, R.drawable.hrv_doors_23,
        R.drawable.hrv_doors_24, R.drawable.hrv_doors_25, R.drawable.hrv_doors_26, R.drawable.hrv_doors_27,
        R.drawable.hrv_doors_28, R.drawable.hrv_doors_29, R.drawable.hrv_doors_30, R.drawable.hrv_doors_31,
        R.drawable.hrv_doors_32, R.drawable.hrv_doors_33, R.drawable.hrv_doors_34, R.drawable.hrv_doors_35,
        R.drawable.hrv_doors_36, R.drawable.hrv_doors_37, R.drawable.hrv_doors_38, R.drawable.hrv_doors_39,
        R.drawable.hrv_doors_40, R.drawable.hrv_doors_41, R.drawable.hrv_doors_42, R.drawable.hrv_doors_43,
        R.drawable.hrv_doors_44, R.drawable.hrv_doors_45, R.drawable.hrv_doors_46, R.drawable.hrv_doors_47,
        R.drawable.hrv_doors_48, R.drawable.hrv_doors_49, R.drawable.hrv_doors_50, R.drawable.hrv_doors_51,
        R.drawable.hrv_doors_52, R.drawable.hrv_doors_53, R.drawable.hrv_doors_54, R.drawable.hrv_doors_55,
        R.drawable.hrv_doors_56, R.drawable.hrv_doors_57, R.drawable.hrv_doors_58, R.drawable.hrv_doors_59,
        R.drawable.hrv_doors_60, R.drawable.hrv_doors_61, R.drawable.hrv_doors_62, R.drawable.hrv_doors_63
    };

    private static final int[] SOLID_RES_IDS = new int[] {
        R.drawable.hrv_solid_00, R.drawable.hrv_solid_01, R.drawable.hrv_solid_02, R.drawable.hrv_solid_03,
        R.drawable.hrv_solid_04, R.drawable.hrv_solid_05, R.drawable.hrv_solid_06, R.drawable.hrv_solid_07,
        R.drawable.hrv_solid_08, R.drawable.hrv_solid_09, R.drawable.hrv_solid_10, R.drawable.hrv_solid_11,
        R.drawable.hrv_solid_12, R.drawable.hrv_solid_13, R.drawable.hrv_solid_14, R.drawable.hrv_solid_15,
        R.drawable.hrv_solid_16, R.drawable.hrv_solid_17, R.drawable.hrv_solid_18, R.drawable.hrv_solid_19,
        R.drawable.hrv_solid_20, R.drawable.hrv_solid_21, R.drawable.hrv_solid_22, R.drawable.hrv_solid_23,
        R.drawable.hrv_solid_24, R.drawable.hrv_solid_25, R.drawable.hrv_solid_26, R.drawable.hrv_solid_27,
        R.drawable.hrv_solid_28, R.drawable.hrv_solid_29, R.drawable.hrv_solid_30, R.drawable.hrv_solid_31,
        R.drawable.hrv_solid_32, R.drawable.hrv_solid_33, R.drawable.hrv_solid_34, R.drawable.hrv_solid_35,
        R.drawable.hrv_solid_36, R.drawable.hrv_solid_37, R.drawable.hrv_solid_38, R.drawable.hrv_solid_39,
        R.drawable.hrv_solid_40, R.drawable.hrv_solid_41, R.drawable.hrv_solid_42, R.drawable.hrv_solid_43,
        R.drawable.hrv_solid_44, R.drawable.hrv_solid_45, R.drawable.hrv_solid_46, R.drawable.hrv_solid_47,
        R.drawable.hrv_solid_48, R.drawable.hrv_solid_49, R.drawable.hrv_solid_50, R.drawable.hrv_solid_51,
        R.drawable.hrv_solid_52, R.drawable.hrv_solid_53, R.drawable.hrv_solid_54, R.drawable.hrv_solid_55,
        R.drawable.hrv_solid_56, R.drawable.hrv_solid_57, R.drawable.hrv_solid_58, R.drawable.hrv_solid_59,
        R.drawable.hrv_solid_60, R.drawable.hrv_solid_61, R.drawable.hrv_solid_62, R.drawable.hrv_solid_63
    };

    public static final String THEME_XRAY = "xray";
    public static final String THEME_BLACK_SOLID = "black_solid";
    public static final String THEME_LCARS = "lcars";
    public static final String THEME_XMAS = "xmas";

    private String carTheme = THEME_BLACK_SOLID;
    private boolean internalCanMode = false;

    private static final int COL_BG = 0xFF000000;
    private static final float SOLID_LIFT_PX = 32f;

    // F-CAN status
    private boolean blinkLeft = false;
    private boolean blinkRight = false;
    private int wiperMode = 0;      // 0=slukket, 1=Auto, 2=Lav, 3=Høj
    private int lightMode = 0;      // 0=slukket, 1=positionslys, 2=nærlys, 3=fjernlys
    private int clutchPct = 0;
    private boolean brakeOn = false;
    private int brakeRel = 0;
    private boolean epbOn = false;
    private int epbState = 0;       // 0=sluppet, 1=trækker, 2=slipper, 3=trukket
    private boolean reverseOn = false;

    // 6 åbninger (4 døre + bagklap + motorhjelm)
    private boolean doorFlOpen = false;
    private boolean doorFrOpen = false;
    private boolean doorRlOpen = false;
    private boolean doorRrOpen = false;
    private boolean trunkOpen = false;
    private boolean hoodOpen = false;

    // B-CAN lys, sædevarme, odometer & elbagrude
    private boolean fogFrontOn = false;
    private boolean fogRearOn = false;
    private int seatHeatL = 0;      // 0=off, 1=LO, 2=HI
    private int seatHeatR = 0;      // 0=off, 1=LO, 2=HI
    private long odoKm = 0L;
    private long tripA10 = 0L;      // 0,1 km/enhed
    private boolean climRearDef = false;
    private boolean hasClimate = false;
    private int climFan = 0;
    private int climTempL10 = 0;

    // Venstre side live-telemetri
    private String liveInstKml = "---";
    private String liveAvgKml = "---";
    private double liveTripKm = 0.0;
    private String liveRpmStr = "---";
    private String liveSpeedStr = "---";
    private String liveTempStr = "---";
    private String liveBattStr = "---";
    private boolean liveHighTemp = false;
    private double liveRpmVal = 0.0;
    private double liveSpeedVal = 0.0;
    private double liveInstVal = 0.0;
    private double liveAvgVal = 0.0;

    private static double parseSafeDouble(String s) {
        if (s == null || "---".equals(s)) return 0.0;
        try {
            return Double.parseDouble(s.replace(',', '.'));
        } catch (NumberFormatException e) {
            return 0.0;
        }
    }

    private String dispSpeedStr() {
        if ("---".equals(liveSpeedStr)) return "---";
        return String.format("%.0f", AppLocale.convertSpeed(liveSpeedVal));
    }

    private String dispInstFuelStr() {
        if ("---".equals(liveInstKml)) return "---";
        if (liveSpeedVal < 1.0 && liveInstVal <= 0.05) return "0.0";
        return AppLocale.formatFuelFromKmL(liveInstVal, liveInstVal > 0.05);
    }

    private String dispAvgFuelStr() {
        if ("---".equals(liveAvgKml) || liveAvgVal <= 0.05) return "---";
        return AppLocale.formatFuelFromKmL(liveAvgVal, true);
    }

    private String dispTripStr() {
        double km = (tripA10 > 0L) ? (tripA10 / 10.0) : Math.max(0.0, liveTripKm);
        return String.format("%.1f", AppLocale.convertDist(km));
    }

    private String dispOdoStr() {
        if (odoKm <= 0L) return "---";
        return formatKmWithDots(AppLocale.convertDistLong(odoKm));
    }

    private String dispRangeStr() {
        if (bcanRangeKm < 0) return "---";
        return Long.toString(AppLocale.convertDistLong(bcanRangeKm));
    }
    private boolean liveBcanActive = false;
    private int bcanRangeKm = -1;

    // S-Class blød LED fade (0..1)
    private boolean firstState = true;
    private float posAlpha = 0f;
    private float lowAlpha = 0f;
    private float highAlpha = 0f;
    private float ffogAlpha = 0f;
    private float rfogAlpha = 0f;
    private float brakeAlpha = 0f;
    private float blinkLAlpha = 0f;
    private float blinkRAlpha = 0f;
    private float warnAmbientAlpha = 0f;

    private float wiperPhase = 0f;
    private float wiperPauseLeft = 0f;
    private long lastTickMs = 0L;
    private boolean animRunning = false;
    private boolean windowVisible = true;

    private int currentDoorMask = -1;
    private Bitmap carBitmap = null;
    private final BitmapFactory.Options bmpOpts = new BitmapFactory.Options();

    private final RectF imgRect = new RectF();
    private final RectF rect = new RectF();
    private final Path path = new Path();
    private final Path glassClip = new Path();
    private final Paint pBmp = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint pFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pText = new Paint(Paint.ANTI_ALIAS_FLAG);

    private final Runnable animTick = new Runnable() {
        @Override
        public void run() {
            if (!animRunning) return;
            long now = System.currentTimeMillis();
            float dt = (lastTickMs == 0L) ? 0.04f : Math.min(0.1f, (now - lastTickMs) / 1000f);
            lastTickMs = now;

            float fadeRate = 11.0f;
            posAlpha = approach(posAlpha, lightMode >= 1 ? 1f : 0f, fadeRate, dt);
            lowAlpha = approach(lowAlpha, lightMode == 2 ? 1f : 0f, fadeRate, dt);
            highAlpha = approach(highAlpha, lightMode == 3 ? 1f : 0f, fadeRate, dt);
            ffogAlpha = approach(ffogAlpha, fogFrontOn ? 1f : 0f, fadeRate, dt);
            rfogAlpha = approach(rfogAlpha, fogRearOn ? 1f : 0f, fadeRate, dt);
            brakeAlpha = approach(brakeAlpha, brakeOn ? 1f : 0f, 15.0f, dt);
            warnAmbientAlpha = approach(warnAmbientAlpha, (anyDoorOpen() || liveHighTemp) ? 1f : 0f, 6.5f, dt);

            boolean flashOn = ((now / 380L) % 2L) == 0L;
            float blTgt = (blinkLeft && flashOn) ? 1f : 0f;
            float brTgt = (blinkRight && flashOn) ? 1f : 0f;
            blinkLAlpha = approach(blinkLAlpha, blTgt, blTgt > 0.5f ? 24f : 9f, dt);
            blinkRAlpha = approach(blinkRAlpha, brTgt, brTgt > 0.5f ? 24f : 9f, dt);

            // Visker: 1=Auto (fejer + 1,3s pause), 2=Lav, 3=Høj
            if (wiperMode > 0) {
                if (wiperMode == 1 && wiperPauseLeft > 0f) {
                    wiperPauseLeft = Math.max(0f, wiperPauseLeft - dt);
                } else {
                    float speed = (wiperMode == 3) ? 5.5f : (wiperMode == 2 ? 3.4f : 3.0f);
                    wiperPhase += dt * speed;
                    if (wiperPhase >= (float) (Math.PI * 2.0)) {
                        wiperPhase -= (float) (Math.PI * 2.0);
                        if (wiperMode == 1) {
                            wiperPhase = 0f;
                            wiperPauseLeft = 1.3f;
                        }
                    }
                }
            } else if (wiperPhase > 0.05f) {
                wiperPauseLeft = 0f;
                wiperPhase *= 0.82f;
                if (wiperPhase < 0.05f) wiperPhase = 0f;
            }

            invalidate();
            if (needsAnim() && windowVisible && getVisibility() == View.VISIBLE) {
                boolean fast = (wiperMode > 0 || wiperPhase > 0.05f || blinkLeft || blinkRight || hasPendingFades());
                postDelayed(this, fast ? 40L : (isXmas() ? 110L : 150L));
            } else {
                animRunning = false;
            }
        }
    };

    public CarStatusView(Context context) {
        super(context);
        init();
    }

    public CarStatusView(Context context, AttributeSet attrs) {
        super(context, attrs);
        init();
    }

    private void init() {
        bmpOpts.inPreferredConfig = Bitmap.Config.ARGB_8888;
        bmpOpts.inScaled = false;
        pBmp.setDither(true);
        pFill.setStyle(Paint.Style.FILL);
        pFill.setDither(true);
        pStroke.setStyle(Paint.Style.STROKE);
        pStroke.setStrokeCap(Paint.Cap.ROUND);
        pStroke.setStrokeJoin(Paint.Join.ROUND);
        pText.setTypeface(Typeface.SANS_SERIF);
        loadDoorBitmap(0);
    }

    private static float approach(float cur, float tgt, float rate, float dt) {
        float diff = tgt - cur;
        if (Math.abs(diff) <= 0.012f) return tgt;
        return cur + diff * Math.min(1f, dt * rate);
    }

    private boolean anyDoorOpen() {
        return doorFlOpen || doorFrOpen || doorRlOpen || doorRrOpen || trunkOpen || hoodOpen;
    }

    private boolean hasPendingFades() {
        if (Math.abs(posAlpha - (lightMode >= 1 ? 1f : 0f)) > 0.015f) return true;
        if (Math.abs(lowAlpha - (lightMode == 2 ? 1f : 0f)) > 0.015f) return true;
        if (Math.abs(highAlpha - (lightMode == 3 ? 1f : 0f)) > 0.015f) return true;
        if (Math.abs(ffogAlpha - (fogFrontOn ? 1f : 0f)) > 0.015f) return true;
        if (Math.abs(rfogAlpha - (fogRearOn ? 1f : 0f)) > 0.015f) return true;
        if (Math.abs(brakeAlpha - (brakeOn ? 1f : 0f)) > 0.015f) return true;
        if (Math.abs(warnAmbientAlpha - ((anyDoorOpen() || liveHighTemp) ? 1f : 0f)) > 0.015f) return true;
        if (!blinkLeft && blinkLAlpha > 0.015f) return true;
        if (!blinkRight && blinkRAlpha > 0.015f) return true;
        return false;
    }

    private boolean needsAnim() {
        return blinkLeft || blinkRight || wiperMode > 0 || wiperPhase > 0.05f
                || epbState == 1 || epbState == 2 || hasPendingFades() || isXmas();
    }

    private void updateAnimLoop() {
        boolean shouldRun = windowVisible && getVisibility() == View.VISIBLE && needsAnim();
        if (shouldRun && !animRunning) {
            animRunning = true;
            lastTickMs = System.currentTimeMillis();
            removeCallbacks(animTick);
            post(animTick);
        } else if (!shouldRun && animRunning) {
            animRunning = false;
            removeCallbacks(animTick);
        }
    }

    @Override
    protected void onVisibilityChanged(View changedView, int visibility) {
        super.onVisibilityChanged(changedView, visibility);
        updateAnimLoop();
        if (visibility == View.VISIBLE) {
            invalidate();
        }
    }

    @Override
    protected void onWindowVisibilityChanged(int visibility) {
        super.onWindowVisibilityChanged(visibility);
        windowVisible = (visibility == View.VISIBLE);
        updateAnimLoop();
    }

    @Override
    protected void onDetachedFromWindow() {
        animRunning = false;
        removeCallbacks(animTick);
        if (carBitmap != null && !carBitmap.isRecycled()) {
            carBitmap.recycle();
        }
        carBitmap = null;
        currentDoorMask = -1;
        super.onDetachedFromWindow();
    }

    public void setTheme(String theme) {
        String next;
        if (THEME_XRAY.equals(theme)) next = THEME_XRAY;
        else if (THEME_LCARS.equals(theme)) next = THEME_LCARS;
        else if (THEME_XMAS.equals(theme)) next = THEME_XMAS;
        else next = THEME_BLACK_SOLID;
        if (!next.equals(carTheme)) {
            carTheme = next;
            int mask = (currentDoorMask >= 0) ? currentDoorMask : 0;
            currentDoorMask = -1;
            loadDoorBitmap(mask);
            updateAnimLoop();
            invalidate();
        }
    }

    public String getTheme() {
        return carTheme;
    }

    public void setInternalCanMode(boolean internal) {
        if (this.internalCanMode != internal) {
            this.internalCanMode = internal;
            if (internal) {
                this.doorFrOpen = false;
                this.doorRlOpen = false;
                this.doorRrOpen = false;
                this.trunkOpen = false;
                this.hoodOpen = false;
                this.seatHeatL = 0;
                this.seatHeatR = 0;
                this.odoKm = 0L;
                loadDoorBitmap(doorFlOpen ? 1 : 0);
            }
            if (getVisibility() == View.VISIBLE) {
                invalidate();
            }
        }
    }

    private void loadDoorBitmap(int mask) {
        int[] resIds = usesSolidCar() ? SOLID_RES_IDS : DOOR_RES_IDS;
        if (mask < 0 || mask >= resIds.length) mask = 0;
        if (mask == currentDoorMask && carBitmap != null && !carBitmap.isRecycled()) return;
        Bitmap next = null;
        try {
            next = BitmapFactory.decodeResource(getResources(), resIds[mask], bmpOpts);
        } catch (OutOfMemoryError oom) {
            if (carBitmap != null && !carBitmap.isRecycled()) {
                carBitmap.recycle();
                carBitmap = null;
                currentDoorMask = -1;
            }
            System.gc();
            try {
                next = BitmapFactory.decodeResource(getResources(), resIds[mask], bmpOpts);
            } catch (OutOfMemoryError ignored) {
                next = null;
            }
        }
        if (next != null) {
            Bitmap prev = carBitmap;
            carBitmap = next;
            currentDoorMask = mask;
            if (prev != null && !prev.isRecycled()) {
                prev.recycle();
            }
        }
    }

    public void updateState(
            boolean bl, boolean br, int wip, int lgt, int clu,
            boolean brk, int brkp, boolean epb, int epbs, boolean rev,
            boolean fl, boolean fr, boolean rl, boolean rr, boolean tr, boolean hd,
            boolean ffog, boolean rfog, int shl, int shr, long odo, long trpA,
            boolean hasClim, int cFan, int cTempL10, int cTempR10, int cMode,
            int cAc, boolean cRec, boolean cDef, boolean cSyn) {

        if (internalCanMode) {
            fr = false;
            rl = false;
            rr = false;
            tr = false;
            hd = false;
            shl = 0;
            shr = 0;
            odo = 0L;
        }

        int newClu = Math.max(0, Math.min(100, clu));
        int newBrakeRel = Math.max(0, brkp - 101);
        boolean changed = firstState
                || this.blinkLeft != bl || this.blinkRight != br
                || this.wiperMode != wip || this.lightMode != lgt
                || this.clutchPct != newClu || this.brakeOn != brk
                || this.brakeRel != newBrakeRel || this.epbOn != epb
                || this.epbState != epbs || this.reverseOn != rev
                || this.doorFlOpen != fl || this.doorFrOpen != fr
                || this.doorRlOpen != rl || this.doorRrOpen != rr
                || this.trunkOpen != tr || this.hoodOpen != hd
                || this.fogFrontOn != ffog || this.fogRearOn != rfog
                || this.seatHeatL != shl || this.seatHeatR != shr
                || this.odoKm != odo || this.tripA10 != trpA
                || this.climRearDef != cDef
                || this.hasClimate != hasClim
                || this.climFan != cFan
                || this.climTempL10 != cTempL10;

        this.blinkLeft = bl;
        this.blinkRight = br;
        this.wiperMode = wip;
        this.lightMode = lgt;
        this.clutchPct = newClu;
        this.brakeOn = brk;
        this.brakeRel = newBrakeRel;
        this.epbOn = epb;
        this.epbState = epbs;
        this.reverseOn = rev;

        this.doorFlOpen = fl;
        this.doorFrOpen = fr;
        this.doorRlOpen = rl;
        this.doorRrOpen = rr;
        this.trunkOpen = tr;
        this.hoodOpen = hd;

        this.fogFrontOn = ffog;
        this.fogRearOn = rfog;
        this.seatHeatL = shl;
        this.seatHeatR = shr;
        this.odoKm = odo;
        this.tripA10 = trpA;
        this.climRearDef = cDef;
        this.hasClimate = hasClim;
        this.climFan = cFan;
        this.climTempL10 = cTempL10;

        int mask = (fl ? 1 : 0) | (fr ? 2 : 0) | (rl ? 4 : 0)
                 | (rr ? 8 : 0) | (tr ? 16 : 0) | (hd ? 32 : 0);
        loadDoorBitmap(mask);

        if (firstState) {
            firstState = false;
            posAlpha = lightMode >= 1 ? 1f : 0f;
            lowAlpha = lightMode == 2 ? 1f : 0f;
            highAlpha = lightMode == 3 ? 1f : 0f;
            ffogAlpha = fogFrontOn ? 1f : 0f;
            rfogAlpha = fogRearOn ? 1f : 0f;
            brakeAlpha = brakeOn ? 1f : 0f;
            warnAmbientAlpha = (anyDoorOpen() || liveHighTemp) ? 1f : 0f;
        }
        updateAnimLoop();
        if (changed && windowVisible && getVisibility() == View.VISIBLE) {
            invalidate();
        }
    }

    public void updateTelemetry(
            String instKml, String avgKml, double tripKm,
            String rpmStr, String speedStr, String tempStr,
            boolean highTemp, double rpmVal, double instVal) {
        String nInst = (instKml != null) ? instKml : "---";
        String nAvg = (avgKml != null) ? avgKml : "---";
        String nRpm = (rpmStr != null) ? rpmStr : "---";
        String nSpd = (speedStr != null) ? speedStr : "---";
        String nTmp = (tempStr != null) ? tempStr : "---";
        boolean changed = !nInst.equals(this.liveInstKml)
                || !nAvg.equals(this.liveAvgKml)
                || Math.abs(tripKm - this.liveTripKm) >= 0.05
                || !nRpm.equals(this.liveRpmStr)
                || !nSpd.equals(this.liveSpeedStr)
                || !nTmp.equals(this.liveTempStr)
                || this.liveHighTemp != highTemp
                || Math.abs(rpmVal - this.liveRpmVal) >= 25.0
                || Math.abs(instVal - this.liveInstVal) >= 0.2;

        this.liveInstKml = nInst;
        this.liveAvgKml = nAvg;
        this.liveTripKm = tripKm;
        this.liveRpmStr = nRpm;
        this.liveSpeedStr = nSpd;
        this.liveTempStr = nTmp;
        this.liveAvgVal = parseSafeDouble(nAvg);
        if (!"---".equals(nSpd)) this.liveSpeedVal = parseSafeDouble(nSpd);
        this.liveHighTemp = highTemp;
        this.liveRpmVal = rpmVal;
        this.liveInstVal = instVal;
        updateAnimLoop();
        if (changed && windowVisible && getVisibility() == View.VISIBLE) {
            invalidate();
        }
    }

    public void updateLcarsExtras(String battStr, double speedVal, boolean bcanActive) {
        String nb = (battStr != null) ? battStr : "---";
        boolean changed = !nb.equals(this.liveBattStr)
                || Math.abs(speedVal - this.liveSpeedVal) >= 1.0
                || this.liveBcanActive != bcanActive;
        this.liveBattStr = nb;
        this.liveSpeedVal = speedVal;
        this.liveBcanActive = bcanActive;
        if (changed && isLcars() && windowVisible && getVisibility() == View.VISIBLE) {
            invalidate();
        }
    }

    public void updateBcanFuel(int rangeKm, String avgStr) {
        String nAvg = (avgStr != null) ? avgStr : this.liveAvgKml;
        boolean changed = (this.bcanRangeKm != rangeKm) || !nAvg.equals(this.liveAvgKml);
        this.bcanRangeKm = rangeKm;
        this.liveAvgKml = nAvg;
        this.liveAvgVal = parseSafeDouble(nAvg);
        if (changed && windowVisible && getVisibility() == View.VISIBLE) {
            invalidate();
        }
    }

    public static String formatKmWithDots(long km) {
        String s = Long.toString(Math.max(0L, km));
        int len = s.length();
        if (len <= 3) return s;
        StringBuilder sb = new StringBuilder(len + len / 3);
        int rem = len % 3;
        if (rem == 0) rem = 3;
        sb.append(s, 0, rem);
        for (int i = rem; i < len; i += 3) {
            sb.append('.').append(s, i, i + 3);
        }
        return sb.toString();
    }

    private float ix(float u) { return imgRect.left + u * imgRect.width(); }
    private float iy(float v) { return imgRect.top + v * imgRect.height(); }

    private static int colA(int r, int g, int b, float a) {
        int ia = Math.max(0, Math.min(255, Math.round(a)));
        return Color.argb(ia, r, g, b);
    }

    private void setFillShader(Shader s) {
        pFill.setAlpha(255);
        pFill.setShader(s);
    }

    private void drawRadialGlow(Canvas c, float cx, float cy, float radius, int r, int g, int b, float alpha) {
        if (radius <= 1f || alpha < 1f) return;
        setFillShader(new RadialGradient(
                cx, cy, radius,
                colA(r, g, b, alpha),
                Color.argb(0, r, g, b),
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, radius, pFill);
        pFill.setShader(null);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth();
        float h = getHeight();
        if (w <= 0f || h <= 0f) return;

        boolean flashOn = ((System.currentTimeMillis() / 380L) % 2L) == 0L;

        // 1. Sort obsidian-baggrund
        canvas.drawColor(COL_BG);

        // 2. Tegn aktuelt hrv_doors_XX.jpg kant-til-kant (ingen sidekanter ved lavere højde pga. topbjælke)
        if (carBitmap == null || carBitmap.isRecycled()) {
            int mask = (doorFlOpen ? 1 : 0) | (doorFrOpen ? 2 : 0) | (doorRlOpen ? 4 : 0)
                     | (doorRrOpen ? 8 : 0) | (trunkOpen ? 16 : 0) | (hoodOpen ? 32 : 0);
            loadDoorBitmap(mask);
        }
        if (carBitmap != null && !carBitmap.isRecycled()) {
            float bw = carBitmap.getWidth();
            float bh = carBitmap.getHeight();
            if (isLcars()) {
                float scale = Math.min(w / bw, h / bh) * 0.88f;
                float dw = bw * scale;
                float dh = bh * scale;
                float left = (w - dw) * 0.5f;
                float top = (h - dh) * 0.5f + 4f;
                imgRect.set(left, top, left + dw, top + dh);
            } else {
                float scale = Math.max(w / bw, h / bh);
                float dw = bw * scale;
                float dh = bh * scale;
                float left = (w - dw) * 0.5f;
                float top = (h - dh) * ((isHypercar() || isXmas()) ? 0.14f : 0.38f);
                if (isHypercar()) {
                    top -= SOLID_LIFT_PX * scale;
                } else if (isXmas()) {
                    top -= 18f * scale;
                }
                imgRect.set(left, top, left + dw, top + dh);
            }
            canvas.drawBitmap(carBitmap, null, imgRect, pBmp);
        } else {
            imgRect.set(0f, 0f, w, h);
        }

        long nowMs = System.currentTimeMillis();
        if (isLcars()) {
            // 2b. LCARS cyan radar-platform under bilen
            drawLcarsRadarBase(canvas);
        } else if (isXmas()) {
            // 2b. Dalende snefnug + blinkende julelyskæde
            XmasTheme.drawSnowfall(canvas, w, h, 26, nowMs, pFill);
            XmasTheme.drawGarland(canvas, w, 2f, 20, nowMs, pFill, pStroke);
        } else {
            // 2b. S-Class MBUX Active Ambient Lighting
            drawAmbientLighting(canvas, w, h);
        }

        // 3. Live-effekter på bilen med blød LED fade
        if (posAlpha > 0.01f) drawPositionLights(canvas, posAlpha);
        if (lowAlpha > 0.01f) drawHeadlightsAndBeams(canvas, 2, lowAlpha);
        if (highAlpha > 0.01f) drawHeadlightsAndBeams(canvas, 3, highAlpha);
        if (ffogAlpha > 0.01f) drawFrontFogGlow(canvas, ffogAlpha);
        if (posAlpha > 0.01f || brakeAlpha > 0.01f || rfogAlpha > 0.01f) drawRearTaillight(canvas);
        if (blinkLAlpha > 0.01f) drawLeftBlinker(canvas, blinkLAlpha);
        if (blinkRAlpha > 0.01f) drawRightBlinker(canvas, blinkRAlpha);
        if (wiperMode > 0 || wiperPhase > 0.05f) drawWipers(canvas);
        if (brakeAlpha > 0.01f || epbOn || epbState == 3) drawBrakeAndEpbGlow(canvas);
        if (isXmas()) drawXmasCarDecorations(canvas, nowMs);

        // 4. Tema-specifik HUD
        if (isLcars()) {
            drawLcarsCallouts(canvas, w, h);
            drawLcarsHud(canvas, w, h, flashOn);
        } else if (isXmas()) {
            drawXmasHud(canvas, w, h, flashOn);
            drawRightStatusIcons(canvas, w, h, flashOn);
        } else {
            drawLeftTelemetry(canvas, w, h);
            drawRightStatusIcons(canvas, w, h, flashOn);
        }
    }

    private boolean isHypercar() {
        return THEME_BLACK_SOLID.equals(carTheme);
    }

    private boolean isLcars() {
        return THEME_LCARS.equals(carTheme);
    }

    private boolean isXmas() {
        return THEME_XMAS.equals(carTheme);
    }

    private boolean usesSolidCar() {
        return isHypercar() || isLcars() || isXmas();
    }

    // =========================================================================
    // JULE-TEMA: NISSEHUE, RUDOLF-TUD & JULE-HUD (THEME_XMAS)
    // =========================================================================

    private void drawXmasCarDecorations(Canvas c, long nowMs) {
        float iw = imgRect.width();
        float ih = imgRect.height();

        // 1) Lysende rød Rudolf-tud på Honda-emblemet foran (skjules hvis motorhjelm er åben)
        if (!hoodOpen) {
            float nx = ix(0.268f);
            float ny = iy(0.548f);
            float pulse = 0.78f + 0.22f * (float) Math.sin((nowMs % 1800L) / 1800.0 * Math.PI * 2.0);
            pFill.setShader(null);
            pFill.setColor(Color.argb((int) (55f * pulse), 255, 36, 52));
            c.drawCircle(nx, ny, iw * 0.032f, pFill);
            pFill.setColor(Color.argb((int) (115f * pulse), 255, 42, 60));
            c.drawCircle(nx, ny, iw * 0.019f, pFill);
            pFill.setColor(0xFFE5192B);
            c.drawCircle(nx, ny, Math.max(6.5f, iw * 0.0115f), pFill);
            pFill.setColor(0xFFFF5E6C);
            c.drawCircle(nx - 2.0f, ny - 2.0f, Math.max(3.0f, iw * 0.0055f), pFill);
            pFill.setColor(0xE8FFFFFF);
            c.drawCircle(nx - 2.6f, ny - 2.8f, Math.max(1.5f, iw * 0.0024f), pFill);
        }

        // 2) Nissehue på bilens tag (bøjer bagud i fartvinden)
        float brimL = ix(0.505f);
        float brimR = ix(0.625f);
        float brimY = iy(0.202f);
        float hatW = brimR - brimL;
        float hatH = ih * 0.135f;
        float tipX = brimR + hatW * 0.34f;
        float tipY = brimY - hatH * 0.38f + (float) Math.sin((nowMs % 2200L) / 2200.0 * Math.PI * 2.0) * 2.2f;

        // Rød nissehue-krop
        path.reset();
        path.moveTo(brimL + hatW * 0.06f, brimY);
        path.cubicTo(
                brimL + hatW * 0.20f, brimY - hatH * 1.15f,
                brimR + hatW * 0.05f, brimY - hatH * 1.05f,
                tipX, tipY);
        path.cubicTo(
                brimR + hatW * 0.02f, brimY - hatH * 0.30f,
                brimR - hatW * 0.04f, brimY - hatH * 0.12f,
                brimR - hatW * 0.04f, brimY + 3f);
        path.close();

        pFill.setShader(null);
        pFill.setColor(0xFFD61E2F);
        c.drawPath(path, pFill);

        // Lys rød skygge/highlight langs ryggen af huen
        pStroke.setShader(null);
        pStroke.setColor(0xAAFF6B78);
        pStroke.setStrokeWidth(2.2f);
        path.reset();
        path.moveTo(brimL + hatW * 0.18f, brimY - 5f);
        path.quadTo(brimL + hatW * 0.56f, brimY - hatH * 0.88f, tipX - 5f, tipY + 2f);
        c.drawPath(path, pStroke);

        // Hvid pelsskygge + pels-kant langs taglinjen (små bløde snebolde)
        int puffs = 7;
        for (int i = 0; i < puffs; i++) {
            float t = i / (float) (puffs - 1);
            float px = brimL + t * hatW;
            float py = brimY + (float) Math.sin(t * Math.PI) * -2.0f + t * 3.0f;
            float pr = 6.2f + (i % 2 == 0 ? 1.4f : 0f);
            pFill.setColor(0xFFDCE8F5);
            c.drawCircle(px, py + 1.5f, pr, pFill);
            pFill.setColor(0xFFF9FCFF);
            c.drawCircle(px, py, pr - 0.5f, pFill);
        }

        // Hvid pom-pom i spidsen af nissehuen
        pFill.setColor(0xFFD6E4F2);
        c.drawCircle(tipX + 1f, tipY + 2f, 8.2f, pFill);
        pFill.setColor(0xFFFFFFFF);
        c.drawCircle(tipX, tipY, 7.6f, pFill);
    }

    private void drawXmasHud(Canvas c, float w, float h, boolean flashOn) {
        String tripStr = dispTripStr();
        String odoStr = dispOdoStr();
        String instStr = dispInstFuelStr();
        String avgStr = dispAvgFuelStr();
        String spdStr = dispSpeedStr();
        String spdUnitU = AppLocale.speedUnitUpper();
        String distU = AppLocale.distUnit();
        String fuelU = AppLocale.fuelUnit();
        float ecoFrac = (liveInstVal > 0.0) ? AppLocale.fuelBarFraction(liveInstVal) : 0f;
        float rpmFrac = (liveRpmVal > 0.0) ? (float) Math.max(0.0, Math.min(1.0, liveRpmVal / 6800.0)) : 0f;

        // 1) Øverst til venstre: FART + RPM Pod med bolsjefarvet RPM-bar
        RectF podR = new RectF(14f, 22f, 232f, 96f);
        XmasTheme.drawXmasCard(c, podR, XmasTheme.COL_RED, false, liveHighTemp ? XmasTheme.COL_RED_BRIGHT : 0, pFill, pStroke);

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTypeface(XmasTheme.TF_BOLD);
        pText.setTextSize(8.5f);
        pText.setColor(XmasTheme.COL_GOLD);
        c.drawText("★ " + AppLocale.s(AppLocale.K_SPEED), podR.left + 12f, podR.top + 16f, pText);

        pText.setTextSize(30f);
        pText.setColor(XmasTheme.COL_SNOW);
        c.drawText(spdStr, podR.left + 12f, podR.top + 47f, pText);

        pText.setTextSize(9f);
        pText.setColor(XmasTheme.COL_ICE);
        c.drawText(spdUnitU, podR.left + 13f, podR.bottom - 9f, pText);

        float divX = podR.left + 94f;
        pStroke.setShader(null);
        pStroke.setColor(Color.argb(85, 255, 209, 102));
        pStroke.setStrokeWidth(1.0f);
        c.drawLine(divX, podR.top + 11f, divX, podR.bottom - 11f, pStroke);

        float rx = divX + 11f;
        float rw = podR.right - rx - 11f;
        pText.setTextSize(8.5f);
        pText.setColor(XmasTheme.COL_GOLD);
        c.drawText(AppLocale.s(AppLocale.K_RPM), rx, podR.top + 16f, pText);

        pText.setTextSize(21f);
        pText.setColor(liveRpmVal >= 5800.0 ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_SNOW);
        c.drawText(liveRpmStr, rx, podR.top + 42f, pText);

        // Bolsjefarvet rød/hvid RPM-bar!
        XmasTheme.drawFestiveBar(c, rx, podR.bottom - 17f, rw, 7.5f, rpmFrac, 14, true, 0, pFill);

        // Hvis en dør/klap er åben: sjov blinkende jule-advarsel øverst i midten
        if (anyDoorOpen()) {
            RectF wr = new RectF(w * 0.5f - 108f, 22f, w * 0.5f + 108f, 46f);
            pFill.setShader(null);
            pFill.setColor(flashOn ? XmasTheme.COL_RED : 0xFF7A121D);
            c.drawRoundRect(wr, 12f, 12f, pFill);
            pStroke.setColor(XmasTheme.COL_GOLD);
            pStroke.setStrokeWidth(1.5f);
            c.drawRoundRect(wr, 12f, 12f, pStroke);
            pText.setTextAlign(Paint.Align.CENTER);
            pText.setTextSize(10.5f);
            pText.setColor(XmasTheme.COL_SNOW);
            c.drawText("HO HO HO · " + AppLocale.s(AppLocale.K_DOOR_OPEN), wr.centerX(), wr.top + 16f, pText);
        } else {
            pText.setTextAlign(Paint.Align.CENTER);
            pText.setTextSize(9.0f);
            pText.setColor(Color.argb(190, 255, 209, 102));
            c.drawText("★ RUDOLF HR-V 1.5L i-VTEC ★", w * 0.5f, h - 72f, pText);
        }

        // 2) Nederste jule-telemetri-dock (6 celler ved ESP32, 5 celler uden TOTAL KM ved Intern CAN)
        float dockH = 56f;
        RectF dockR = new RectF(14f, h - dockH - 10f, w - 14f, h - 10f);
        XmasTheme.drawXmasCard(c, dockR, XmasTheme.COL_PINE, false, liveHighTemp ? XmasTheme.COL_RED_BRIGHT : 0, pFill, pStroke);

        String rngStr = dispRangeStr();
        boolean lowRng = (bcanRangeKm >= 0 && bcanRangeKm < 100);
        String[] labels = internalCanMode
                ? new String[] { AppLocale.s(AppLocale.K_INSTANT), AppLocale.s(AppLocale.K_AVG), AppLocale.s(AppLocale.K_RANGE_SHORT), AppLocale.s(AppLocale.K_TRIP_A), AppLocale.s(AppLocale.K_COOLANT) }
                : new String[] { AppLocale.s(AppLocale.K_INSTANT), AppLocale.s(AppLocale.K_AVG), AppLocale.s(AppLocale.K_RANGE_SHORT), AppLocale.s(AppLocale.K_TRIP_A), AppLocale.s(AppLocale.K_TOTAL_KM), AppLocale.s(AppLocale.K_COOLANT) };
        String[] vals = internalCanMode
                ? new String[] { instStr, avgStr, rngStr, tripStr, liveTempStr }
                : new String[] { instStr, avgStr, rngStr, tripStr, odoStr, liveTempStr };
        String[] units = internalCanMode
                ? new String[] { fuelU, fuelU, distU, distU, "°C" }
                : new String[] { fuelU, fuelU, distU, distU, distU, "°C" };
        float[] bars = internalCanMode
                ? new float[] { ecoFrac, -1f, -1f, -1f, -1f }
                : new float[] { ecoFrac, -1f, -1f, -1f, -1f, -1f };
        boolean[] warns = internalCanMode
                ? new boolean[] { false, false, lowRng, false, liveHighTemp }
                : new boolean[] { false, false, lowRng, false, false, liveHighTemp };

        int nCells = labels.length;
        float cw = dockR.width() / nCells;
        float pad = 10f;
        pText.setTextAlign(Paint.Align.LEFT);
        for (int ci = 0; ci < nCells; ci++) {
            float cx0 = dockR.left + ci * cw;
            if (ci > 0) {
                pStroke.setShader(null);
                pStroke.setColor(Color.argb(65, 255, 209, 102));
                pStroke.setStrokeWidth(1.0f);
                c.drawLine(cx0, dockR.top + 10f, cx0, dockR.bottom - 10f, pStroke);
            }

            pText.setTypeface(XmasTheme.TF_BOLD);
            pText.setTextSize(8.5f);
            pText.setColor(warns[ci] ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_GOLD);
            c.drawText(labels[ci], cx0 + pad, dockR.top + 15.5f, pText);

            float vSize = 18f;
            pText.setTextSize(vSize);
            float vw = pText.measureText(vals[ci]);
            pText.setTextSize(9f);
            float uw = pText.measureText(units[ci]);
            if (vw + uw + 6f > cw - pad * 2f) {
                vSize = 15f;
                pText.setTextSize(vSize);
                vw = pText.measureText(vals[ci]);
            } else {
                pText.setTextSize(vSize);
            }

            pText.setColor(warns[ci] ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_SNOW);
            float valBase = dockR.top + 37.5f;
            c.drawText(vals[ci], cx0 + pad, valBase, pText);

            pText.setTextSize(9f);
            pText.setColor(XmasTheme.COL_MUTED);
            c.drawText(units[ci], cx0 + pad + vw + 4f, valBase - 0.5f, pText);

            if (bars[ci] >= 0f) {
                int ecoCol = (liveInstVal >= 18.0) ? XmasTheme.COL_GREEN : XmasTheme.COL_GOLD;
                XmasTheme.drawFestiveBar(c, cx0 + pad, dockR.bottom - 9f, cw - pad * 2f, 3.8f, bars[ci], 12, false, ecoCol, pFill);
            }
        }
    }

    // =========================================================================
    // STAR TREK LCARS COCKPIT (THEME_LCARS)
    // =========================================================================

    private void drawLcarsRadarBase(Canvas c) {
        float cx = ix(0.50f);
        float cy = iy(0.755f);
        float rxOuter = imgRect.width() * 0.355f;
        float ryOuter = imgRect.height() * 0.175f;

        pStroke.setShader(null);
        // 3 koncentriske cyan scanner-cirkler (kun nedre/ydre bue rundt om bilen)
        float[] scales = { 1.0f, 0.80f, 0.58f };
        int[] alphas = { 62, 42, 28 };
        for (int i = 0; i < scales.length; i++) {
            float rx = rxOuter * scales[i];
            float ry = ryOuter * scales[i];
            rect.set(cx - rx, cy - ry, cx + rx, cy + ry);
            pStroke.setColor(Color.argb(alphas[i], 102, 204, 255));
            pStroke.setStrokeWidth(i == 0 ? 1.4f : 1.0f);
            // Tegn hele den synlige nedre 210° bue (-15°..195°) så bilen ikke dækkes
            c.drawArc(rect, -15f, 210f, false, pStroke);
        }

        // Grad-streger langs den ydre radar-ring
        pStroke.setColor(Color.argb(72, 102, 204, 255));
        pStroke.setStrokeWidth(1.0f);
        for (int deg = -10; deg <= 190; deg += 10) {
            double rad = Math.toRadians(deg);
            float ca = (float) Math.cos(rad);
            float sa = (float) Math.sin(rad);
            boolean major = (deg % 30 == 0);
            float rIn = major ? 0.89f : 0.94f;
            c.drawLine(
                    cx + ca * rxOuter * rIn, cy + sa * ryOuter * rIn,
                    cx + ca * rxOuter, cy + sa * ryOuter, pStroke);
        }

        // 4 subtile radiale sektorlinjer ud mod kanten
        pStroke.setColor(Color.argb(38, 102, 204, 255));
        int[] rayDegs = { 12, 55, 125, 168 };
        for (int deg : rayDegs) {
            double rad = Math.toRadians(deg);
            float ca = (float) Math.cos(rad);
            float sa = (float) Math.sin(rad);
            c.drawLine(
                    cx + ca * rxOuter * 0.58f, cy + sa * ryOuter * 0.58f,
                    cx + ca * rxOuter * 1.08f, cy + sa * ryOuter * 1.08f, pStroke);
        }
    }

    private void drawLcarsReticleAndCallout(
            Canvas c, float tx, float ty, float kx, float ky, float lx, float ly,
            String title, boolean isOpen, boolean labelRight) {
        int col = isOpen ? LcarsTheme.COL_RED : LcarsTheme.COL_CYAN;
        int txtCol = isOpen ? LcarsTheme.COL_RED : LcarsTheme.COL_GOLD;

        // [ + ] sigtekorn på bilen
        float bs = 6.5f;
        float corner = 3.0f;
        pStroke.setShader(null);
        pStroke.setStrokeWidth(1.2f);
        pStroke.setColor(isOpen ? LcarsTheme.COL_RED : LcarsTheme.COL_AMBER);
        // 4 hjørner
        c.drawLine(tx - bs, ty - bs, tx - bs + corner, ty - bs, pStroke);
        c.drawLine(tx - bs, ty - bs, tx - bs, ty - bs + corner, pStroke);
        c.drawLine(tx + bs, ty - bs, tx + bs - corner, ty - bs, pStroke);
        c.drawLine(tx + bs, ty - bs, tx + bs, ty - bs + corner, pStroke);
        c.drawLine(tx - bs, ty + bs, tx - bs + corner, ty + bs, pStroke);
        c.drawLine(tx - bs, ty + bs, tx - bs, ty + bs - corner, pStroke);
        c.drawLine(tx + bs, ty + bs, tx + bs - corner, ty + bs, pStroke);
        c.drawLine(tx + bs, ty + bs, tx + bs, ty + bs - corner, pStroke);
        // Indre '+'
        pStroke.setColor(col);
        pStroke.setStrokeWidth(1.0f);
        c.drawLine(tx - 2.6f, ty, tx + 2.6f, ty, pStroke);
        c.drawLine(tx, ty - 2.6f, tx, ty + 2.6f, pStroke);

        // Knækket cyan/rød callout-linje
        pStroke.setColor(col);
        pStroke.setStrokeWidth(isOpen ? 1.5f : 1.1f);
        c.drawLine(tx, ty, kx, ky, pStroke);
        c.drawLine(kx, ky, lx, ly, pStroke);

        // Dobbelt LCARS under-accent under linjen
        pFill.setShader(null);
        pFill.setColor(col);
        float segX = labelRight ? (lx - 26f) : lx;
        c.drawRect(segX, ly + 2.5f, segX + 12f, ly + 4.5f, pFill);
        c.drawRect(segX + 15f, ly + 2.5f, segX + 26f, ly + 4.5f, pFill);

        // Tekst
        String label = title + " // " + (isOpen ? AppLocale.s(AppLocale.K_OPEN) : AppLocale.s(AppLocale.K_CLOSED));
        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextSize(8.5f);
        pText.setColor(txtCol);
        pText.setTextAlign(labelRight ? Paint.Align.RIGHT : Paint.Align.LEFT);
        c.drawText(label, lx, ly - 3.5f, pText);
    }

    private void drawLcarsCallouts(Canvas c, float w, float h) {
        String lang = AppLocale.getResolvedLanguage();
        boolean daLike = "da".equals(lang) || "nb".equals(lang);
        String sFl = daLike ? "DØR VF" : "DOOR FL";
        String sFr = daLike ? "DØR HF" : "DOOR FR";
        String sRl = daLike ? "DØR VB" : "DOOR RL";
        String sRr = daLike ? "DØR HB" : "DOOR RR";
        String sHd = daLike ? "HJELM" : "HOOD";
        String sTr = daLike ? "BAGKLAP" : "TRUNK";
        if (internalCanMode) {
            // Intern Radio CAN overvåger kun førerdør VF (FL)
            drawLcarsReticleAndCallout(c,
                    ix(0.615f), iy(0.515f), ix(0.640f), h - 42f, 594f, h - 42f,
                    sFl, doorFlOpen, true);
            return;
        }
        // 1) Motorhjelm (mid-venstre)
        drawLcarsReticleAndCallout(c,
                ix(0.355f), iy(0.445f), ix(0.285f), iy(0.340f), 160f, iy(0.340f),
                sHd, hoodOpen, false);

        // 2) Højre fordør (passagerside, øverst-venstre)
        drawLcarsReticleAndCallout(c,
                ix(0.455f), iy(0.335f), ix(0.395f), iy(0.195f), 208f, iy(0.195f),
                sFr, doorFrOpen, false);

        // 3) Bagklap (øverst-højre)
        drawLcarsReticleAndCallout(c,
                ix(0.745f), iy(0.280f), ix(0.785f), iy(0.185f), w - 160f, iy(0.185f),
                sTr, trunkOpen, true);

        // 4) Førerdør VF (nederst-midt)
        drawLcarsReticleAndCallout(c,
                ix(0.615f), iy(0.515f), ix(0.640f), h - 42f, 594f, h - 42f,
                sFl, doorFlOpen, true);

        // 5) Venstre bagdør VB (nederst-højre)
        drawLcarsReticleAndCallout(c,
                ix(0.700f), iy(0.415f), ix(0.735f), h - 68f, w - 158f, h - 68f,
                sRl, doorRlOpen, true);

        // 6) Hvis højre bagdør (HB) åbnes, vis prominent rød advarsel øverst-højre
        if (doorRrOpen) {
            drawLcarsReticleAndCallout(c,
                    ix(0.555f), iy(0.255f), ix(0.590f), iy(0.130f), w - 160f, iy(0.130f),
                    sRr, true, true);
        }
    }

    private void drawLcarsHud(Canvas c, float w, float h, boolean flashOn) {
        boolean warn = anyDoorOpen() || liveHighTemp;
        int mainCol = warn ? LcarsTheme.COL_RED : LcarsTheme.COL_ORANGE;

        // === 1. TOP LCARS HEADER BAR ===
        pFill.setShader(null);
        // Venstre ende-kapsel
        LcarsTheme.drawPill(c, 6f, 4f, 24f, 20f, LcarsTheme.COL_AMBER, null, 0, 0f, false, true, false, pFill, null);

        // Titeltekst
        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextSize(13.5f);
        pText.setColor(LcarsTheme.COL_GOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText("HR-V STATUS // SYS-MON 402-16", 30f, 17f, pText);

        // Midterste orange LCARS-bjælke med HRV_DASH tekst
        float midL = 284f;
        float midR = w - 246f;
        pFill.setColor(mainCol);
        c.drawRect(midL, 4f, midR, 20f, pFill);
        pText.setTextSize(9.5f);
        pText.setColor(LcarsTheme.COL_BG);
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText("HRV_DASH", midR - 6f, 15.5f, pText);

        // B-CAN LINK statusfelt
        float bcanL = midR + 5f;
        float bcanR = w - 108f;
        int linkCol = liveBcanActive ? LcarsTheme.COL_GOLD : LcarsTheme.COL_RUST;
        pFill.setColor(linkCol);
        c.drawRect(bcanL, 4f, bcanR, 20f, pFill);
        pText.setTextSize(9.0f);
        pText.setColor(liveBcanActive ? LcarsTheme.COL_BG : LcarsTheme.COL_WHITE);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText(
                internalCanMode
                        ? (liveBcanActive ? "INT CAN: ACTIVE" : "INT CAN: STANDBY")
                        : (liveBcanActive ? "B-CAN LINK: ACTIVE" : "B-CAN LINK: STANDBY"),
                (bcanL + bcanR) * 0.5f, 15.2f, pText);

        // Højre LCARS kode-blok + afrundet endekapsel
        pText.setTextSize(7.5f);
        pText.setColor(LcarsTheme.COL_AMBER);
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText("04-1296", w - 34f, 11.5f, pText);
        c.drawText("08-7712", w - 34f, 19.5f, pText);
        LcarsTheme.drawPill(c, w - 28f, 4f, w - 6f, 20f, LcarsTheme.COL_ORANGE, null, 0, 0f, false, false, true, pFill, null);

        // === 2. INDRE TOP-ALBUER OVER BILEN ===
        // Venstre dobbelt-albue (orange ydre + guld indre)
        LcarsTheme.drawElbow(c, 6f, 25f, 74f, 44f, 68f, 14f, 16f, 8f, 2, LcarsTheme.COL_ORANGE, pFill);
        pText.setTextSize(8.5f);
        pText.setColor(LcarsTheme.COL_BG);
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText("HR-V STATUS", 70f, 64f, pText);

        LcarsTheme.drawElbow(c, 80f, 25f, 110f, 44f, 18f, 10f, 14f, 8f, 0, LcarsTheme.COL_AMBER, pFill);
        pFill.setColor(LcarsTheme.COL_LAVENDER);
        c.drawRect(194f, 25f, 248f, 35f, pFill);
        pFill.setColor(LcarsTheme.COL_RUST);
        c.drawRect(252f, 25f, 260f, 35f, pFill);

        // Højre indre albue
        pFill.setColor(LcarsTheme.COL_RUST);
        c.drawRect(w - 260f, 25f, w - 252f, 35f, pFill);
        pFill.setColor(LcarsTheme.COL_LAVENDER);
        c.drawRect(w - 248f, 25f, w - 194f, 35f, pFill);
        LcarsTheme.drawElbow(c, w - 190f, 25f, 184f, 44f, 86f, 10f, 18f, 10f, 1, LcarsTheme.COL_ORANGE, pFill);

        // === 3. VENSTRE TELEMETRI-KOLONNE (SPEED + RPM + BATT/TEMP + 5 PILLS) ===
        // Lodret LCARS-søjle langs venstre inderkant (x=80..98)
        pFill.setColor(LcarsTheme.COL_GOLD);
        c.drawRect(80f, 73f, 96f, 148f, pFill);
        pFill.setColor(LcarsTheme.COL_RUST);
        c.drawRect(80f, 152f, 96f, 212f, pFill);
        pFill.setColor(LcarsTheme.COL_AMBER);
        c.drawRect(80f, 216f, 96f, 254f, pFill);

        // SPEED + buet LCARS-segmentmåler (x=8..76, y=76..148)
        String spdStr = dispSpeedStr();
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(8.5f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(AppLocale.s(AppLocale.K_SPEED), 8f, 86f, pText);

        pText.setTextSize(22f);
        pText.setColor(LcarsTheme.COL_WHITE);
        c.drawText(spdStr, 8f, 108f, pText);
        float spdW = pText.measureText(spdStr);
        pText.setTextSize(7.5f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(AppLocale.speedUnitUpper(), Math.min(54f, 10f + spdW), 99f, pText);

        // Buet 10-segments hastighedsmåler
        float spdFrac = (float) Math.max(0.0, Math.min(1.0, liveSpeedVal / 200.0));
        int spdLit = Math.round(spdFrac * 10f);
        pStroke.setShader(null);
        pStroke.setStrokeCap(Paint.Cap.BUTT);
        pStroke.setStrokeWidth(7.5f);
        rect.set(16f, 114f, 114f, 198f);
        for (int i = 0; i < 10; i++) {
            float a0 = 192f + i * 7.8f;
            pStroke.setColor(i < spdLit
                    ? (i >= 8 ? LcarsTheme.COL_RED : (i >= 5 ? LcarsTheme.COL_ORANGE : LcarsTheme.COL_GOLD))
                    : LcarsTheme.COL_DIM_SEG);
            c.drawArc(rect, a0, 5.6f, false, pStroke);
        }
        pStroke.setStrokeCap(Paint.Cap.ROUND);

        // RPM + vertikal 10-segments søjle (y=154..206)
        pText.setTextSize(8.5f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText("RPM", 8f, 165f, pText);

        pText.setTextSize(17.5f);
        pText.setColor(liveRpmVal >= 5800.0 ? LcarsTheme.COL_RED : LcarsTheme.COL_WHITE);
        c.drawText(liveRpmStr, 8f, 185f, pText);

        float rpmFrac = (float) Math.max(0.0, Math.min(1.0, liveRpmVal / 6800.0));
        LcarsTheme.drawVerticalBar(c, 58f, 154f, 16f, 52f, rpmFrac, 10, 0.82f, LcarsTheme.COL_ORANGE, pFill);

        // BATT (ESP32) eller IAT (Intern CAN) + KØLEVAND (y=214..254)
        pText.setTextSize(8.5f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(internalCanMode ? "IAT" : "BATT", 8f, 222f, pText);
        pText.setColor(LcarsTheme.COL_WHITE);
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText(liveBattStr, 74f, 222f, pText);

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(liveHighTemp ? LcarsTheme.COL_RED : LcarsTheme.COL_GOLD);
        c.drawText("TEMP", 8f, 236f, pText);
        pText.setColor(liveHighTemp ? LcarsTheme.COL_RED : LcarsTheme.COL_WHITE);
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText(liveTempStr + "°C", 74f, 236f, pText);

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(AppLocale.s(AppLocale.K_AVG), 8f, 250f, pText);
        pText.setColor(LcarsTheme.COL_GREEN);
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText(dispAvgFuelStr(), 74f, 250f, pText);

        // 5 klassiske LCARS-piller nederst til venstre (01-TRIP .. 05-VISK)
        String distU = AppLocale.distUnitUpper();
        double tripConv = AppLocale.convertDist((tripA10 > 0L) ? (tripA10 / 10.0) : Math.max(0.0, liveTripKm));
        String tripLbl = String.format("%.0f %s", tripConv, distU);
        String odoLbl = internalCanMode
                ? ((bcanRangeKm >= 0) ? (AppLocale.convertDistLong(bcanRangeKm) + " " + distU) : AppLocale.s(AppLocale.K_RANGE_SHORT))
                : dispOdoStr();
        String lgtLbl = (lightMode == 3) ? "HIGH" : (lightMode == 2 ? "LOW" : (lightMode == 1 ? "POS" : AppLocale.s(AppLocale.K_OFF)));
        if ("da".equals(AppLocale.getResolvedLanguage())) {
            lgtLbl = (lightMode == 3) ? "FJERN" : (lightMode == 2 ? "NÆR" : (lightMode == 1 ? "POS" : "SLUK"));
        }
        String wipLbl = (wiperMode == 1) ? "AUTO" : (wiperMode == 2 ? "LOW" : (wiperMode == 3 ? "HIGH" : AppLocale.s(AppLocale.K_OFF)));
        if ("da".equals(AppLocale.getResolvedLanguage())) {
            wipLbl = (wiperMode == 1) ? "AUTO" : (wiperMode == 2 ? "LAV" : (wiperMode == 3 ? "HØJ" : "OFF"));
        }

        String[] leftPills = {
            "01 " + tripLbl,
            "02 " + odoLbl,
            "03 " + lgtLbl,
            "04 " + wipLbl,
            "05 " + (reverseOn ? "BAK" : (epbOn || epbState == 3 ? "EPB" : "DRIVE"))
        };
        int[] leftCols = {
            LcarsTheme.COL_LAVENDER,
            LcarsTheme.COL_GOLD,
            (lightMode > 0) ? LcarsTheme.COL_CYAN : LcarsTheme.COL_AMBER,
            (wiperMode > 0) ? LcarsTheme.COL_CYAN : LcarsTheme.COL_LAVENDER,
            (reverseOn || epbOn || epbState == 3) ? LcarsTheme.COL_RED : LcarsTheme.COL_LAVENDER
        };
        int[] leftCaps = {
            LcarsTheme.COL_LAVENDER,
            LcarsTheme.COL_RUST,
            LcarsTheme.COL_RUST,
            LcarsTheme.COL_RUST,
            LcarsTheme.COL_RUST
        };
        float py = 264f;
        float ph = 22f;
        float pgap = 5f;
        for (int i = 0; i < 5; i++) {
            float y0 = py + i * (ph + pgap);
            LcarsTheme.drawPill(c, 6f, y0, 76f, y0 + ph, leftCols[i],
                    leftPills[i], LcarsTheme.COL_BG, 8.2f, true, true, false, pFill, pText);
            pFill.setColor(leftCaps[i]);
            c.drawRect(80f, y0, 96f, y0 + ph, pFill);
        }

        // === 4. HØJRE STATUS-KOLONNE ===
        float rColL = w - 102f;
        float rColR = w - 6f;

        // Top-3 status-strips (DØRE, LYS, EPB/BAK)
        boolean anyOpen = anyDoorOpen();
        String doorTxt = anyOpen ? AppLocale.s(AppLocale.K_DOOR_OPEN) : AppLocale.s(AppLocale.K_DOORS_CLOSED);
        int doorStrip = anyOpen ? (flashOn ? LcarsTheme.COL_RED : LcarsTheme.COL_ORANGE) : LcarsTheme.COL_CYAN;
        drawLcarsStatusStrip(c, rColL, 74f, rColR, 92f, doorStrip, doorTxt, anyOpen);

        String lightStatus = (lightMode == 3) ? AppLocale.s(AppLocale.K_LIGHTS_HIGH)
                : (lightMode == 2 ? AppLocale.s(AppLocale.K_LIGHTS_LOW)
                : (lightMode == 1 ? AppLocale.s(AppLocale.K_LIGHTS_POS) : AppLocale.s(AppLocale.K_LIGHTS_OFF)));
        int lgtStrip = (lightMode == 3) ? LcarsTheme.COL_CYAN : (lightMode > 0 ? LcarsTheme.COL_ORANGE : LcarsTheme.COL_DIM_SEG);
        drawLcarsStatusStrip(c, rColL, 96f, rColR, 114f, lgtStrip, lightStatus, false);

        String driveStatus = reverseOn ? AppLocale.s(AppLocale.K_REVERSE)
                : ((epbOn || epbState == 3) ? AppLocale.s(AppLocale.K_EPB)
                : (brakeOn ? AppLocale.s(AppLocale.K_BRAKE) : "MICU // OK"));
        int drvStrip = (reverseOn || epbOn || epbState == 3 || brakeOn) ? LcarsTheme.COL_RED : LcarsTheme.COL_AMBER;
        drawLcarsStatusStrip(c, rColL, 118f, rColR, 136f, drvStrip, driveStatus, reverseOn);

        // Midtersektion: AKTUEL forbrug segmentbar
        pFill.setColor(LcarsTheme.COL_RUST);
        c.drawRect(rColL, 146f, rColL + 10f, 188f, pFill);
        c.drawRect(rColL, 192f, rColL + 10f, 212f, pFill);

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(8.5f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(AppLocale.s(AppLocale.K_INSTANT) + " // " + dispInstFuelStr(), rColL + 14f, 156f, pText);

        float ecoFrac = (liveInstVal > 0.0) ? AppLocale.fuelBarFraction(liveInstVal) : 0f;
        int ecoCol = (liveInstVal >= 18.0) ? LcarsTheme.COL_GREEN : LcarsTheme.COL_GOLD;
        LcarsTheme.drawSegmentedBar(c, rColL + 14f, 162f, rColR - (rColL + 16f), 11f, ecoFrac, 12, 1.1f, ecoCol, pFill);

        pText.setTextSize(8.0f);
        if (bcanRangeKm >= 0) {
            pText.setColor(bcanRangeKm < 100 ? LcarsTheme.COL_RED : LcarsTheme.COL_CYAN);
            c.drawText(AppLocale.s(AppLocale.K_RANGE_SHORT) + " // " + dispRangeStr() + " " + distU, rColL + 14f, 186f, pText);
        } else {
            pText.setColor(LcarsTheme.COL_TEXT);
            c.drawText(AppLocale.fuelUnitUpper(), rColL + 14f, 186f, pText);
        }
        pText.setColor(LcarsTheme.COL_AMBER);
        c.drawText("B-CAN // 125K", rColL + 14f, 206f, pText);

        // 6 live LCARS-statuspiller nederst til højre (skifter sædevarme ud med KLIMA/BREMSE i Intern CAN)
        String shlTxt = AppLocale.s(AppLocale.K_SEAT_L) + ((seatHeatL == 2) ? " · HI" : (seatHeatL == 1 ? " · LO" : ""));
        String shrTxt = AppLocale.s(AppLocale.K_SEAT_R) + ((seatHeatR == 2) ? " · HI" : (seatHeatR == 1 ? " · LO" : ""));
        String climTxt = (hasClimate && climFan > 0)
                ? String.format("%s %.0f°", AppLocale.s(AppLocale.K_CLIMATE), climTempL10 / 10.0)
                : (AppLocale.s(AppLocale.K_CLIMATE) + " " + AppLocale.s(AppLocale.K_OFF));
        String[] rightPills = internalCanMode
                ? new String[] {
                    AppLocale.s(AppLocale.K_FOG_FRONT),
                    AppLocale.s(AppLocale.K_FOG_REAR),
                    climTxt,
                    brakeOn ? AppLocale.s(AppLocale.K_BRAKE) : (AppLocale.s(AppLocale.K_BRAKE) + " " + AppLocale.s(AppLocale.K_OFF)),
                    AppLocale.s(AppLocale.K_REAR_DEF),
                    (blinkLeft || blinkRight) ? (blinkLeft && blinkRight ? "HAZARD" : (blinkLeft ? "BLINK L" : "BLINK R")) : "AUTO WIP"
                }
                : new String[] {
                    AppLocale.s(AppLocale.K_FOG_FRONT),
                    AppLocale.s(AppLocale.K_FOG_REAR),
                    shlTxt,
                    shrTxt,
                    AppLocale.s(AppLocale.K_REAR_DEF),
                    (blinkLeft || blinkRight) ? (blinkLeft && blinkRight ? "HAZARD" : (blinkLeft ? "BLINK L" : "BLINK R")) : "AUTO WIP"
                };
        boolean[] rightAct = internalCanMode
                ? new boolean[] {
                    fogFrontOn,
                    fogRearOn,
                    hasClimate && climFan > 0,
                    brakeOn,
                    climRearDef,
                    (blinkLeft || blinkRight) ? flashOn : (wiperMode == 1)
                }
                : new boolean[] {
                    fogFrontOn,
                    fogRearOn,
                    seatHeatL > 0,
                    seatHeatR > 0,
                    climRearDef,
                    (blinkLeft || blinkRight) ? flashOn : (wiperMode == 1)
                };
        int[] rightCols = internalCanMode
                ? new int[] {
                    fogFrontOn ? LcarsTheme.COL_ORANGE : 0xFF3E2B14,
                    fogRearOn ? LcarsTheme.COL_RED : 0xFF3E2D18,
                    (hasClimate && climFan > 0) ? LcarsTheme.COL_CYAN : 0xFF282842,
                    brakeOn ? LcarsTheme.COL_RED : 0xFF3E2914,
                    climRearDef ? LcarsTheme.COL_AMBER : 0xFF282842,
                    (blinkLeft || blinkRight) ? LcarsTheme.COL_ORANGE : (wiperMode == 1 ? LcarsTheme.COL_CYAN : 0xFF282842)
                }
                : new int[] {
                    fogFrontOn ? LcarsTheme.COL_ORANGE : 0xFF3E2B14,
                    fogRearOn ? LcarsTheme.COL_RED : 0xFF3E2D18,
                    seatHeatL == 2 ? LcarsTheme.COL_RED : (seatHeatL == 1 ? LcarsTheme.COL_GOLD : 0xFF282842),
                    seatHeatR == 2 ? LcarsTheme.COL_RED : (seatHeatR == 1 ? LcarsTheme.COL_GOLD : 0xFF3E2914),
                    climRearDef ? LcarsTheme.COL_AMBER : 0xFF282842,
                    (blinkLeft || blinkRight) ? LcarsTheme.COL_ORANGE : (wiperMode == 1 ? LcarsTheme.COL_CYAN : 0xFF282842)
                };
        float rpy = 222f;
        float rph = 24f;
        float rpgap = 5f;
        for (int i = 0; i < 6; i++) {
            float y0 = rpy + i * (rph + rpgap);
            // Venstre lille farvet blok (som på billedet)
            pFill.setColor(rightAct[i] ? rightCols[i] : LcarsTheme.COL_AMBER);
            c.drawRect(rColL, y0, rColL + 10f, y0 + rph, pFill);
            // Afrundet højre LCARS-pille
            LcarsTheme.drawPill(c, rColL + 13f, y0, rColR, y0 + rph,
                    rightCols[i], rightPills[i],
                    rightAct[i] ? LcarsTheme.COL_BG : LcarsTheme.COL_MUTED,
                    8.0f, false, false, true, pFill, pText);
        }

        // === 5. BUND LCARS FOOTER ===
        LcarsTheme.drawElbow(c, 6f, h - 34f, 90f, 30f, 70f, 12f, 16f, 8f, 2, mainCol, pFill);
        LcarsTheme.drawElbow(c, w - 96f, h - 34f, 90f, 30f, 70f, 12f, 16f, 8f, 3, mainCol, pFill);

        pFill.setColor(LcarsTheme.COL_GOLD);
        c.drawRect(102f, h - 16f, 198f, h - 4f, pFill);
        c.drawRect(w - 198f, h - 16f, w - 102f, h - 4f, pFill);

        pText.setTextAlign(Paint.Align.CENTER);
        pText.setTextSize(8.8f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText("2016 HONDA HR-V // 1.5L i-VTEC // SYSTEM DIAGNOSTIC // SECTOR 04",
                w * 0.5f, h - 6.5f, pText);
    }

    private void drawLcarsStatusStrip(
            Canvas c, float l, float t, float r, float b, int stripCol, String text, boolean alert) {
        pFill.setShader(null);
        pFill.setColor(stripCol);
        c.drawRect(l, t, l + 10f, b, pFill);

        pFill.setColor(alert ? 0xFF2C0D12 : 0xFF151920);
        c.drawRect(l + 12f, t, r, b, pFill);

        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextSize(8.0f);
        pText.setColor(alert ? LcarsTheme.COL_WHITE : LcarsTheme.COL_TEXT);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText(text, l + 16f, (t + b) * 0.5f + 3.0f, pText);
    }

    private void drawAmbientLighting(Canvas c, float w, float h) {
        float wa = warnAmbientAlpha;
        if (isHypercar()) {
            int r = (int) (218 + (255 - 218) * wa);
            int g = (int) (228 + (42 - 228) * wa);
            int b = (int) (240 + (60 - 240) * wa);

            setFillShader(new LinearGradient(
                    0f, 0f, 0f, 26f,
                    new int[] {
                        colA(r, g, b, 24 + 34 * wa),
                        colA(r, g, b, 8 + 12 * wa),
                        Color.argb(0, r, g, b)
                    },
                    new float[] { 0f, 0.45f, 1f },
                    Shader.TileMode.CLAMP));
            c.drawRect(0f, 0f, w, 26f, pFill);

            int midCol = (wa < 0.3f) ? colA(245, 250, 255, 130 + 95 * wa) : colA(r, g, b, 220);
            setFillShader(new LinearGradient(
                    0f, 0f, w, 0f,
                    new int[] {
                        Color.argb(0, r, g, b),
                        colA(r, g, b, 68 + 90 * wa),
                        midCol,
                        colA(r, g, b, 68 + 90 * wa),
                        Color.argb(0, r, g, b)
                    },
                    new float[] { 0f, 0.22f, 0.50f, 0.78f, 1f },
                    Shader.TileMode.CLAMP));
            c.drawRect(0f, 0f, w, 1.3f, pFill);

            if (wa > 0.05f || brakeAlpha > 0.1f) {
                float botA = 38f * wa + 18f * brakeAlpha;
                setFillShader(new LinearGradient(
                        0f, h, 0f, h - 34f,
                        colA(255, 42, 60, botA),
                        Color.argb(0, 255, 42, 60),
                        Shader.TileMode.CLAMP));
                c.drawRect(0f, h - 34f, w, h, pFill);
            }
            pFill.setShader(null);
            return;
        }
        int r = (int) (42 + (235 - 42) * wa);
        int g = (int) (185 + (52 - 185) * wa);
        int b = (int) (255 + (68 - 255) * wa);

        // Blød top-horisont-glød
        setFillShader(new LinearGradient(
                0f, 0f, 0f, 34f,
                new int[] {
                    colA(r, g, b, 34 + 30 * wa),
                    colA(r, g, b, 12 + 12 * wa),
                    Color.argb(0, r, g, b)
                },
                new float[] { 0f, 0.45f, 1f },
                Shader.TileMode.CLAMP));
        c.drawRect(0f, 0f, w, 34f, pFill);

        // Ultrafin top-lysstribe
        setFillShader(new LinearGradient(
                0f, 0f, w, 0f,
                new int[] {
                    Color.argb(0, r, g, b),
                    colA(r, g, b, 75 + 85 * wa),
                    colA(r, g, b, 115 + 100 * wa),
                    colA(r, g, b, 75 + 85 * wa),
                    Color.argb(0, r, g, b)
                },
                new float[] { 0f, 0.25f, 0.50f, 0.75f, 1f },
                Shader.TileMode.CLAMP));
        c.drawRect(0f, 0f, w, 1.5f, pFill);

        // Bund-refleksionsglød
        float botA = 18f + 38f * wa + 14f * brakeAlpha;
        boolean redBot = (wa > 0.25f || brakeAlpha > 0.3f);
        int br = redBot ? 235 : 36;
        int bg = redBot ? 52 : 168;
        int bb = redBot ? 68 : 240;
        setFillShader(new LinearGradient(
                0f, h, 0f, h - 28f,
                colA(br, bg, bb, botA),
                Color.argb(0, br, bg, bb),
                Shader.TileMode.CLAMP));
        c.drawRect(0f, h - 28f, w, h, pFill);
        pFill.setShader(null);
    }

    private void drawHypercarHud(Canvas c, float w, float h) {
        String tripStr = dispTripStr();
        String odoStr = dispOdoStr();
        String instStr = dispInstFuelStr();
        String avgStr = dispAvgFuelStr();
        String spdStr = dispSpeedStr();
        String distU = AppLocale.distUnit();
        String fuelU = AppLocale.fuelUnit();
        float ecoFrac = (liveInstVal > 0.0) ? AppLocale.fuelBarFraction(liveInstVal) : 0f;
        float rpmFrac = (liveRpmVal > 0.0) ? (float) Math.max(0.0, Math.min(1.0, liveRpmVal / 6800.0)) : 0f;

        // 1) Øverst til venstre: Koenigsegg SmartCluster Speed + RPM Pod (fri plads til lyskegler!)
        RectF podR = new RectF(14f, 14f, 14f + 214f, 14f + 74f);
        PaganiTheme.drawPaganiPlate(c, podR, false, 0, false, pFill, pStroke);

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextSize(8.5f);
        pText.setColor(0xFF7D8794);
        c.drawText(AppLocale.s(AppLocale.K_SPEED), podR.left + 12f, podR.top + 16f, pText);

        pText.setTextSize(30f);
        pText.setColor(0xFFFFFFFF);
        c.drawText(spdStr, podR.left + 11f, podR.top + 47f, pText);

        pText.setTextSize(9f);
        pText.setColor(0xFF8E9AA8);
        c.drawText(AppLocale.speedUnitUpper(), podR.left + 12f, podR.bottom - 9f, pText);

        // Vertikal CNC-aluminium adskillelse
        float divX = podR.left + 92f;
        pStroke.setShader(null);
        pStroke.setColor(Color.argb(52, 180, 194, 210));
        pStroke.setStrokeWidth(1.0f);
        c.drawLine(divX, podR.top + 11f, divX, podR.bottom - 11f, pStroke);

        // Højre halvdel af pod: RPM tal + 14-segments Koenigsegg shift-bar
        float rx = divX + 11f;
        float rw = podR.right - rx - 11f;
        pText.setTextSize(8.5f);
        pText.setColor(0xFF7D8794);
        c.drawText(AppLocale.s(AppLocale.K_RPM), rx, podR.top + 16f, pText);

        pText.setTextSize(21f);
        pText.setColor(liveRpmVal >= 5800.0 ? PaganiTheme.COL_CRIMSON : PaganiTheme.COL_OPTICAL);
        c.drawText(liveRpmStr, rx, podR.top + 42f, pText);

        PaganiTheme.drawSegmentedBar(
                c, rx, podR.bottom - 17f, rw, 7.0f, rpmFrac,
                14, 0.80f, 0xFFEEF3F8, pFill);

        // 2) Nederste Koenigsegg SmartCenter telemetri-dock (6 celler ved ESP32, 5 uden TOTAL KM ved Intern CAN)
        float dockH = 56f;
        RectF dockR = new RectF(14f, h - dockH - 10f, w - 14f, h - 10f);
        PaganiTheme.drawPaganiPlate(c, dockR, false, liveHighTemp ? PaganiTheme.COL_CRIMSON : 0, false, pFill, pStroke);

        String rngStr = dispRangeStr();
        boolean lowRng = (bcanRangeKm >= 0 && bcanRangeKm < 100);
        String[] labels = internalCanMode
                ? new String[] { AppLocale.s(AppLocale.K_INSTANT), AppLocale.s(AppLocale.K_AVG), AppLocale.s(AppLocale.K_RANGE_SHORT), AppLocale.s(AppLocale.K_TRIP_A), AppLocale.s(AppLocale.K_COOLANT) }
                : new String[] { AppLocale.s(AppLocale.K_INSTANT), AppLocale.s(AppLocale.K_AVG), AppLocale.s(AppLocale.K_RANGE_SHORT), AppLocale.s(AppLocale.K_TRIP_A), AppLocale.s(AppLocale.K_TOTAL_KM), AppLocale.s(AppLocale.K_COOLANT) };
        String[] vals = internalCanMode
                ? new String[] { instStr, avgStr, rngStr, tripStr, liveTempStr }
                : new String[] { instStr, avgStr, rngStr, tripStr, odoStr, liveTempStr };
        String[] units = internalCanMode
                ? new String[] { fuelU, fuelU, distU, distU, "°C" }
                : new String[] { fuelU, fuelU, distU, distU, distU, "°C" };
        float[] bars = internalCanMode
                ? new float[] { ecoFrac, -1f, -1f, -1f, -1f }
                : new float[] { ecoFrac, -1f, -1f, -1f, -1f, -1f };
        boolean[] warns = internalCanMode
                ? new boolean[] { false, false, lowRng, false, liveHighTemp }
                : new boolean[] { false, false, lowRng, false, false, liveHighTemp };

        int nCells = labels.length;
        float cw = dockR.width() / nCells;
        float pad = 10f;
        for (int ci = 0; ci < nCells; ci++) {
            float cx0 = dockR.left + ci * cw;
            if (ci > 0) {
                pStroke.setShader(null);
                pStroke.setColor(Color.argb(44, 180, 194, 210));
                pStroke.setStrokeWidth(1.0f);
                c.drawLine(cx0, dockR.top + 10f, cx0, dockR.bottom - 10f, pStroke);
            }

            pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
            pText.setTextSize(8.5f);
            pText.setColor(warns[ci] ? 0xFFFF5866 : 0xFF7D8794);
            c.drawText(labels[ci], cx0 + pad, dockR.top + 15.5f, pText);

            float vSize = 18f;
            pText.setTextSize(vSize);
            float vw = pText.measureText(vals[ci]);
            pText.setTextSize(9f);
            float uw = pText.measureText(units[ci]);
            if (vw + uw + 6f > cw - pad * 2f) {
                vSize = 15f;
                pText.setTextSize(vSize);
                vw = pText.measureText(vals[ci]);
            } else {
                pText.setTextSize(vSize);
            }

            pText.setColor(warns[ci] ? 0xFFFF3B4D : 0xFFF5F8FC);
            float valBase = dockR.top + 37.5f;
            c.drawText(vals[ci], cx0 + pad, valBase, pText);

            pText.setTextSize(9f);
            pText.setColor(0xFF8C98A6);
            c.drawText(units[ci], cx0 + pad + vw + 4f, valBase - 0.5f, pText);

            if (bars[ci] >= 0f) {
                int ecoCol = (liveInstVal >= 18.0) ? PaganiTheme.COL_EMERALD : 0xFFE4ECF4;
                PaganiTheme.drawSegmentedBar(
                        c, cx0 + pad, dockR.bottom - 9f, cw - pad * 2f, 3.6f, bars[ci],
                        12, 1.1f, ecoCol, pFill);
            }
        }
    }

    private void drawLeftTelemetry(Canvas c, float w, float h) {
        if (isHypercar()) {
            drawHypercarHud(c, w, h);
            return;
        }
        boolean hc = false;
        float railX = 10f;
        float railW = hc ? 112f : 108f;
        float panelTop = 20f;
        float panelH = h - 40f;

        // Samlet kulfiber/obsidian panel
        setFillShader(new LinearGradient(
                railX, 0f, railX + railW, 0f,
                hc
                    ? new int[] { Color.argb(218, 14, 12, 9), Color.argb(152, 9, 8, 6), Color.argb(0, 4, 4, 3) }
                    : new int[] { Color.argb(195, 8, 17, 36), Color.argb(135, 6, 13, 28), Color.argb(0, 4, 10, 22) },
                new float[] { 0f, hc ? 0.74f : 0.72f, 1f },
                Shader.TileMode.CLAMP));
        rect.set(railX, panelTop, railX + railW, panelTop + panelH);
        c.drawRoundRect(rect, hc ? 7f : 8f, hc ? 7f : 8f, pFill);

        // Venstre kant-accent (børstet champagne-guld i black_solid, isblå i xray)
        if (hc) {
            setFillShader(new LinearGradient(
                    0f, panelTop, 0f, panelTop + panelH,
                    new int[] {
                        Color.argb(0, 232, 198, 134),
                        Color.argb(175, 236, 204, 140),
                        Color.argb(135, 172, 134, 72),
                        Color.argb(175, 236, 204, 140),
                        Color.argb(0, 232, 198, 134)
                    },
                    new float[] { 0f, 0.14f, 0.50f, 0.86f, 1f },
                    Shader.TileMode.CLAMP));
            c.drawRect(railX, panelTop + 6f, railX + 1.8f, panelTop + panelH - 6f, pFill);
            pFill.setShader(null);

            pStroke.setShader(null);
            pStroke.setColor(Color.argb(110, 230, 198, 134));
            pStroke.setStrokeWidth(1.0f);
            c.drawLine(railX + 1f, panelTop + 1f, railX + 18f, panelTop + 1f, pStroke);
            c.drawLine(railX + 1f, panelTop + panelH - 1f, railX + 18f, panelTop + panelH - 1f, pStroke);
        } else {
            setFillShader(new LinearGradient(
                    0f, panelTop, 0f, panelTop + panelH,
                    new int[] {
                        Color.argb(0, 90, 185, 255),
                        Color.argb(110, 90, 185, 255),
                        Color.argb(110, 90, 185, 255),
                        Color.argb(0, 90, 185, 255)
                    },
                    new float[] { 0f, 0.18f, 0.82f, 1f },
                    Shader.TileMode.CLAMP));
            c.drawRect(railX, panelTop + 6f, railX + 1.5f, panelTop + panelH - 6f, pFill);
            pFill.setShader(null);
        }

        String tripStr = dispTripStr();
        String odoStr = dispOdoStr();
        String instStr = dispInstFuelStr();
        String avgStr = dispAvgFuelStr();
        String spdStr = dispSpeedStr();
        String distU = AppLocale.distUnit();
        String fuelU = AppLocale.fuelUnit();

        float ecoFrac = (liveInstVal > 0.0) ? AppLocale.fuelBarFraction(liveInstVal) : 0f;
        float rpmFrac = (liveRpmVal > 0.0) ? (float) Math.max(0.0, Math.min(1.0, liveRpmVal / 6500.0)) : 0f;

        String rngStr = dispRangeStr();
        boolean lowRng = (bcanRangeKm >= 0 && bcanRangeKm < 100);
        String[] titles = internalCanMode
                ? new String[] { AppLocale.s(AppLocale.K_INSTANT), AppLocale.s(AppLocale.K_AVG), AppLocale.s(AppLocale.K_RANGE_SHORT), AppLocale.s(AppLocale.K_TRIP_A), "RPM", AppLocale.s(AppLocale.K_SPEED), AppLocale.s(AppLocale.K_COOLANT) }
                : new String[] { AppLocale.s(AppLocale.K_INSTANT), AppLocale.s(AppLocale.K_AVG), AppLocale.s(AppLocale.K_RANGE_SHORT), AppLocale.s(AppLocale.K_TRIP_A), AppLocale.s(AppLocale.K_TOTAL_KM), "RPM", AppLocale.s(AppLocale.K_SPEED), AppLocale.s(AppLocale.K_COOLANT) };
        String[] vals = internalCanMode
                ? new String[] { instStr, avgStr, rngStr, tripStr, liveRpmStr, spdStr, liveTempStr }
                : new String[] { instStr, avgStr, rngStr, tripStr, odoStr, liveRpmStr, spdStr, liveTempStr };
        String[] units = internalCanMode
                ? new String[] { fuelU, fuelU, distU, distU, AppLocale.rpmUnitShort(), AppLocale.speedUnit(), "°C" }
                : new String[] { fuelU, fuelU, distU, distU, distU, AppLocale.rpmUnitShort(), AppLocale.speedUnit(), "°C" };
        boolean[] hero = internalCanMode
                ? new boolean[] { false, false, false, false, true, true, false }
                : new boolean[] { false, false, false, false, false, true, true, false };
        float[] bars = internalCanMode
                ? new float[] { ecoFrac, -1f, -1f, -1f, rpmFrac, -1f, -1f }
                : new float[] { ecoFrac, -1f, -1f, -1f, -1f, rpmFrac, -1f, -1f };
        boolean[] warn = internalCanMode
                ? new boolean[] { false, false, lowRng, false, false, false, liveHighTemp }
                : new boolean[] { false, false, lowRng, false, false, false, false, liveHighTemp };

        int nRows = titles.length;
        float rowH = (panelH - 14f) / nRows;
        float yStart = panelTop + 7f;
        Typeface tfB = hc ? PaganiTheme.TF_SERIF_BOLD : Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD);
        Typeface tfN = hc ? PaganiTheme.TF_SERIF : Typeface.SANS_SERIF;

        pText.setTextAlign(Paint.Align.LEFT);

        for (int i = 0; i < nRows; i++) {
            float ry = yStart + i * rowH;

            if (i > 0) {
                setFillShader(new LinearGradient(
                        railX + 8f, 0f, railX + railW - 8f, 0f,
                        hc
                            ? new int[] { Color.argb(52, 206, 170, 104), Color.argb(20, 206, 170, 104), Color.argb(0, 206, 170, 104) }
                            : new int[] { Color.argb(42, 110, 175, 240), Color.argb(18, 110, 175, 240), Color.argb(0, 110, 175, 240) },
                        new float[] { 0f, 0.85f, 1f },
                        Shader.TileMode.CLAMP));
                c.drawRect(railX + 8f, ry, railX + railW - 8f, ry + 1f, pFill);
                pFill.setShader(null);
            }

            // Label
            pText.setTypeface(tfB);
            pText.setTextSize(8.5f);
            pText.setColor(warn[i] ? (hc ? 0xFFE65A64 : 0xFFE06C78) : (hc ? 0xFFA69170 : 0xFF6E8FB8));
            c.drawText(titles[i], railX + 10f, ry + 12f, pText);

            // Værdi
            float vSize = hc ? (hero[i] ? 16f : 13.5f) : (hero[i] ? 17f : 14f);
            pText.setTextSize(vSize);
            float valW = pText.measureText(vals[i]);
            pText.setTypeface(tfN);
            pText.setTextSize(8.5f);
            float unitW = pText.measureText(units[i]);

            pText.setTypeface(tfB);
            if (valW + unitW + 4f > railW - 16f) {
                vSize = hc ? 11.5f : 12f;
                pText.setTextSize(vSize);
                valW = pText.measureText(vals[i]);
            } else {
                pText.setTextSize(vSize);
            }

            float baseline = ry + (bars[i] < 0f ? 30.5f : 29.0f);
            if (hc) {
                pText.setColor(warn[i] ? 0xFFFF6E78 : (hero[i] ? 0xFFFFF8E8 : 0xFFEFE3C8));
            } else {
                pText.setColor(warn[i] ? 0xFFFF6B78 : (hero[i] ? 0xFFFFFFFF : 0xFFDCEBFF));
            }
            c.drawText(vals[i], railX + 10f, baseline, pText);

            pText.setTypeface(tfN);
            pText.setTextSize(8.5f);
            pText.setColor(hc ? 0xFFB69C70 : 0xFF6E94C2);
            c.drawText(units[i], railX + 10f + valW + 3.5f, baseline - 0.5f, pText);

            // 2.2 px mikro-bar under AKTUEL og RPM
            if (bars[i] >= 0f) {
                float bx = railX + 10f;
                float bw = railW - 24f;
                float by = ry + rowH - 6.5f;
                pFill.setColor(hc ? Color.argb(36, 196, 160, 96) : Color.argb(32, 110, 165, 230));
                rect.set(bx, by, bx + bw, by + 2.2f);
                c.drawRoundRect(rect, 1.1f, 1.1f, pFill);
                if (bars[i] > 0.01f) {
                    float fw = Math.max(3f, bw * bars[i]);
                    int bcol;
                    if (hc) {
                        bcol = (i == 0) ? 0xFF67C898 : (liveRpmVal > 5200.0 ? 0xFFE63946 : 0xFFE6C687);
                    } else {
                        bcol = (i == 0) ? 0xFF4AD8A8 : (liveRpmVal > 5200.0 ? 0xFFE05A66 : 0xFF4AC8FF);
                    }
                    pFill.setColor(bcol);
                    rect.set(bx, by, bx + fw, by + 2.2f);
                    c.drawRoundRect(rect, 1.1f, 1.1f, pFill);
                }
            }
        }
    }

    private void drawIconAura(Canvas c, RectF r, int color, boolean warn) {
        if (isHypercar()) {
            drawRadialGlow(
                    c, r.centerX(), r.centerY(),
                    Math.max(r.width(), r.height()) * 0.64f,
                    Color.red(color), Color.green(color), Color.blue(color),
                    warn ? 48f : 28f);
            float ch = 4.5f;
            float l = r.left, t = r.top, ri = r.right, b = r.bottom;
            path.reset();
            path.moveTo(l + ch, t); path.lineTo(ri - ch, t); path.lineTo(ri, t + ch); path.lineTo(ri, b - ch);
            path.lineTo(ri - ch, b); path.lineTo(l + ch, b); path.lineTo(l, b - ch); path.lineTo(l, t + ch);
            path.close();
            setFillShader(new LinearGradient(
                    l, t, l, b,
                    Color.argb(215, 24, 28, 34), Color.argb(232, 10, 12, 15), Shader.TileMode.CLAMP));
            c.drawPath(path, pFill);
            pFill.setShader(null);
            pStroke.setShader(null);
            pStroke.setColor(Color.argb(warn ? 175 : 115, Color.red(color), Color.green(color), Color.blue(color)));
            pStroke.setStrokeWidth(1.0f);
            c.drawPath(path, pStroke);
            return;
        }
        drawRadialGlow(
                c, r.centerX(), r.centerY(),
                Math.max(r.width(), r.height()) * 0.62f,
                Color.red(color), Color.green(color), Color.blue(color),
                warn ? 46f : 32f);
    }

    private void drawRightStatusIcons(Canvas c, float w, float h, boolean flashOn) {
        boolean hc = isHypercar();
        float railW = 84f;
        float railX = w - railW - 14f;
        float railCx = railX + railW * 0.5f;

        float slotH = 28f;
        float pitch = 38f;
        float topY = hc ? 26f : 66f;
        float singleW = 40f;

        int colIce = hc ? 0xFFE4ECF4 : 0xFF8BCBFF;
        int colCyan = hc ? 0xFFFFFFFF : 0xFF5CD4F0;
        int colSoftAmber = hc ? 0xFFF5A623 : 0xFFD6A85C;
        int colSoftRed = hc ? 0xFFFF2A3C : 0xFFE05A66;
        int colSoftYellow = hc ? 0xFFF5C445 : 0xFFD9B456;

        // PLADS 1: EPB
        if (epbState == 1 || epbState == 2 || epbOn || epbState == 3) {
            RectF r1 = new RectF(railCx - singleW * 0.5f, topY, railCx + singleW * 0.5f, topY + slotH);
            int col;
            if (epbState == 1 || epbState == 2) {
                col = flashOn ? colSoftYellow : Color.argb(105, 217, 180, 86);
                drawIconAura(c, r1, col, false);
            } else {
                col = colSoftRed;
                drawIconAura(c, r1, col, true);
            }
            drawIsoEpbIcon(c, r1, col);
        }

        // PLADS 2: Bakgear (R)
        if (reverseOn) {
            RectF r2 = new RectF(railCx - singleW * 0.5f, topY + pitch, railCx + singleW * 0.5f, topY + pitch + slotH);
            drawIconAura(c, r2, colSoftRed, true);
            drawIsoReverseIcon(c, r2, colSoftRed);
        }

        // PLADS 3: Sædevarme V & H
        float halfW = 39f;
        float halfGap = 6f;
        float y3 = topY + 2f * pitch;
        if (seatHeatL > 0) {
            drawIsoSeatHeatIcon(c, new RectF(railX, y3, railX + halfW, y3 + slotH), seatHeatL, "V");
        }
        if (seatHeatR > 0) {
            drawIsoSeatHeatIcon(c, new RectF(railX + halfW + halfGap, y3, railX + halfW * 2f + halfGap, y3 + slotH), seatHeatR, "H");
        }

        // PLADS 4: Elbagrude
        if (climRearDef) {
            float y4 = topY + 3f * pitch;
            RectF r4 = new RectF(railCx - singleW * 0.5f, y4, railCx + singleW * 0.5f, y4 + slotH);
            drawIconAura(c, r4, colSoftAmber, false);
            drawIsoRearDefrostIcon(c, r4, colSoftAmber);
        }

        // PLADS 5: Fjernlys / Tågelys For / Tågelys Bag
        float miniW = 26f;
        float miniH = 26f;
        float miniGap = 3f;
        float y5 = topY + 4f * pitch + 1f;
        if (lightMode == 3) {
            RectF r50 = new RectF(railX, y5, railX + miniW, y5 + miniH);
            drawIconAura(c, r50, colCyan, false);
            drawIsoLightSymbol(c, r50, 0, colCyan);
        }
        if (fogFrontOn) {
            float x1 = railX + (miniW + miniGap);
            RectF r51 = new RectF(x1, y5, x1 + miniW, y5 + miniH);
            drawIconAura(c, r51, colIce, false);
            drawIsoLightSymbol(c, r51, 1, colIce);
        }
        if (fogRearOn) {
            float x2 = railX + 2f * (miniW + miniGap);
            RectF r52 = new RectF(x2, y5, x2 + miniW, y5 + miniH);
            drawIconAura(c, r52, colSoftAmber, false);
            drawIsoLightSymbol(c, r52, 2, colSoftAmber);
        }

        // PLADS 6: Visker AUTO (wiperMode == 1)
        if (wiperMode == 1) {
            float y6 = topY + 5f * pitch;
            RectF r6 = new RectF(railCx - singleW * 0.5f, y6, railCx + singleW * 0.5f, y6 + slotH);
            drawIconAura(c, r6, colIce, false);
            drawIsoWiperAutoIcon(c, r6, colIce);
        }
    }

    private void drawIsoEpbIcon(Canvas c, RectF r, int col) {
        float cx = r.centerX();
        float cy = r.centerY();
        float rad = Math.min(r.width(), r.height()) * 0.29f;
        pStroke.setColor(col);
        pStroke.setStrokeWidth(1.5f);
        c.drawCircle(cx, cy, rad, pStroke);
        float outerR = rad * 1.40f;
        rect.set(cx - outerR, cy - outerR, cx + outerR, cy + outerR);
        c.drawArc(rect, 132f, 96f, false, pStroke);
        c.drawArc(rect, -48f, 96f, false, pStroke);

        pText.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        pText.setTextSize(Math.max(8f, rad * 1.45f));
        pText.setColor(col);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText("P", cx, cy + pText.getTextSize() * 0.36f, pText);
    }

    private void drawIsoReverseIcon(Canvas c, RectF r, int col) {
        float cy = r.centerY();
        pText.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        pText.setTextSize(Math.max(10f, r.height() * 0.56f));
        pText.setColor(col);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText("R", r.centerX() + 2.5f, cy + pText.getTextSize() * 0.36f, pText);

        pStroke.setColor(col);
        pStroke.setStrokeWidth(1.5f);
        float ax = r.left + 8.5f;
        path.reset();
        path.moveTo(ax + 3.5f, cy - 3.6f);
        path.lineTo(ax, cy);
        path.lineTo(ax + 3.5f, cy + 3.6f);
        c.drawPath(path, pStroke);
    }

    private void drawIsoSeatHeatIcon(Canvas c, RectF r, int level, String sideLbl) {
        boolean hc = isHypercar();
        boolean isHi = level >= 2;
        int col = hc ? (isHi ? 0xFFFF2A3C : 0xFFE4ECF4) : (isHi ? 0xFFE0606C : 0xFF8BCBFF);
        drawIconAura(c, r, col, isHi);

        float cx = r.centerX();
        float top = r.top + 3f;
        pStroke.setColor(col);
        pStroke.setStrokeWidth(1.7f);
        path.reset();
        path.moveTo(cx - 5.2f, top + 4.0f);
        path.lineTo(cx - 1.5f, top + 13.5f);
        path.lineTo(cx + 8.0f, top + 13.5f);
        c.drawPath(path, pStroke);
        c.drawLine(cx - 6.5f, top + 1.2f, cx - 5.5f, top + 3.0f, pStroke);

        pStroke.setStrokeWidth(1.2f);
        float[] xs = (level == 1) ? new float[] { cx + 3.0f } : new float[] { cx + 1.2f, cx + 5.2f };
        for (float wx : xs) {
            path.reset();
            path.moveTo(wx, top + 10.8f);
            path.cubicTo(wx - 1.5f, top + 8.5f, wx + 1.5f, top + 6.5f, wx, top + 4.2f);
            c.drawPath(path, pStroke);
        }

        pText.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        pText.setTextSize(8f);
        pText.setColor(hc ? 0xFFB4C0CE : 0xFFA8C5E8);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText(sideLbl, r.left + 3.5f, r.bottom - 2.5f, pText);

        float barY = r.bottom - 6.8f;
        for (int bi = 0; bi < 2; bi++) {
            float bx = r.right - 16.0f + bi * 7.0f;
            boolean activeBar = (bi == 0) || isHi;
            pFill.setColor(activeBar ? col : (hc ? Color.argb(42, 168, 182, 198) : Color.argb(35, 180, 210, 255)));
            rect.set(bx, barY, bx + 5.5f, barY + 2.6f);
            c.drawRoundRect(rect, 1f, 1f, pFill);
        }
    }

    private void drawIsoRearDefrostIcon(Canvas c, RectF r, int col) {
        float cx = r.centerX();
        float cy = r.centerY();
        float bw = 18f, bh = 11f;
        RectF box = new RectF(cx - bw * 0.5f, cy - bh * 0.5f + 0.8f, cx + bw * 0.5f, cy + bh * 0.5f + 0.8f);
        pStroke.setColor(col);
        pStroke.setStrokeWidth(1.4f);
        c.drawRoundRect(box, 2f, 2f, pStroke);

        pStroke.setStrokeWidth(1.2f);
        float[] dxs = { -4.8f, 0f, 4.8f };
        for (float dx : dxs) {
            float wx = cx + dx;
            path.reset();
            path.moveTo(wx, box.bottom + 2.2f);
            path.cubicTo(wx - 1.6f, cy + 1.4f, wx + 1.6f, cy - 2.0f, wx, box.top - 2.6f);
            c.drawPath(path, pStroke);
            c.drawLine(wx, box.top - 3.0f, wx - 1.6f, box.top - 1.0f, pStroke);
            c.drawLine(wx, box.top - 3.0f, wx + 1.6f, box.top - 1.0f, pStroke);
        }
    }

    // kind: 0=high, 1=fog_f, 2=fog_r
    private void drawIsoLightSymbol(Canvas c, RectF r, int kind, int col) {
        float cx = r.centerX();
        float cy = r.centerY();
        pStroke.setColor(col);
        pStroke.setStrokeWidth(1.35f);

        if (kind == 2) {
            path.reset();
            path.moveTo(cx - 1.2f, cy - 4.6f);
            path.cubicTo(cx - 8.2f, cy - 4.2f, cx - 8.2f, cy + 4.2f, cx - 1.2f, cy + 4.6f);
            path.close();
            c.drawPath(path, pStroke);
            for (float dy : new float[] { -3.4f, 0f, 3.4f }) {
                c.drawLine(cx + 1.2f, cy + dy, cx + 7.8f, cy + dy, pStroke);
            }
            path.reset();
            path.moveTo(cx + 4.2f, cy - 5.2f);
            path.cubicTo(cx + 2.6f, cy - 2.0f, cx + 5.8f, cy + 2.0f, cx + 4.2f, cy + 5.2f);
            c.drawPath(path, pStroke);
        } else {
            path.reset();
            path.moveTo(cx + 1.2f, cy - 4.6f);
            path.cubicTo(cx + 8.2f, cy - 4.2f, cx + 8.2f, cy + 4.2f, cx + 1.2f, cy + 4.6f);
            path.close();
            c.drawPath(path, pStroke);
            if (kind == 0) {
                for (float dy : new float[] { -3.6f, -1.2f, 1.2f, 3.6f }) {
                    c.drawLine(cx - 1.2f, cy + dy, cx - 7.8f, cy + dy, pStroke);
                }
            } else {
                for (float dy : new float[] { -3.0f, 0f, 3.0f }) {
                    c.drawLine(cx - 1.2f, cy + dy - 1.0f, cx - 7.8f, cy + dy + 1.4f, pStroke);
                }
                path.reset();
                path.moveTo(cx - 4.2f, cy - 5.0f);
                path.cubicTo(cx - 5.8f, cy - 1.8f, cx - 2.6f, cy + 1.8f, cx - 4.2f, cy + 5.2f);
                c.drawPath(path, pStroke);
            }
        }
    }

    private void drawIsoWiperAutoIcon(Canvas c, RectF r, int col) {
        float cx = r.centerX();
        float top = r.top + 3.0f;
        pStroke.setColor(col);
        pStroke.setStrokeWidth(1.3f);

        path.reset();
        path.moveTo(cx - 8.5f, top + 5.8f);
        path.quadTo(cx, top + 0.8f, cx + 8.5f, top + 5.8f);
        path.lineTo(cx + 5.8f, top + 12.2f);
        path.quadTo(cx, top + 9.4f, cx - 5.8f, top + 12.2f);
        path.close();
        c.drawPath(path, pStroke);
        c.drawLine(cx, top + 11.5f, cx + 4.2f, top + 4.2f, pStroke);

        pText.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        pText.setTextSize(7.2f);
        pText.setColor(col);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText("AUTO", cx, r.bottom - 2.2f, pText);
    }

    private void drawPositionLights(Canvas c, float a) {
        float iw = imgRect.width();

        // 1) Venstre forlygte — inderste positions-reflektor
        float[][] bulbPts = {
            { 0.358f, 0.542f }, { 0.368f, 0.521f }, { 0.382f, 0.512f },
            { 0.394f, 0.517f }, { 0.391f, 0.535f }, { 0.381f, 0.548f }, { 0.365f, 0.553f }
        };
        path.reset();
        path.moveTo(ix(bulbPts[0][0]), iy(bulbPts[0][1]));
        for (int i = 1; i < bulbPts.length; i++) path.lineTo(ix(bulbPts[i][0]), iy(bulbPts[i][1]));
        path.close();

        float cxB = ix(0.376f), cyB = iy(0.533f);
        boolean hc = usesSolidCar();
        drawRadialGlow(c, cxB, cyB, iw * 0.040f,
                hc ? 232 : 180, hc ? 240 : 228, hc ? 250 : 255, (hc ? 92f : 85f) * a);

        setFillShader(new RadialGradient(
                cxB, cyB, Math.max(1f, iw * 0.025f),
                hc
                    ? new int[] { colA(255, 255, 255, 232f * a), colA(238, 244, 252, 175f * a), colA(210, 222, 238, 78f * a), colA(190, 206, 226, 16f * a) }
                    : new int[] { colA(245, 252, 255, 215f * a), colA(220, 242, 255, 165f * a), colA(180, 224, 255, 75f * a), colA(160, 215, 255, 15f * a) },
                new float[] { 0f, 0.50f, 0.82f, 1f },
                Shader.TileMode.CLAMP));
        c.drawPath(path, pFill);
        pFill.setShader(null);

        // 2) Yderste hjørnevinge + HR-V LED-stribe (u=0.393..0.464)
        float[][] wingPts = {
            { 0.436f, 0.531f }, { 0.443f, 0.506f }, { 0.466f, 0.496f }, { 0.448f, 0.520f }
        };
        path.reset();
        path.moveTo(ix(wingPts[0][0]), iy(wingPts[0][1]));
        for (int i = 1; i < wingPts.length; i++) path.lineTo(ix(wingPts[i][0]), iy(wingPts[i][1]));
        path.close();

        drawRadialGlow(c, ix(0.448f), iy(0.512f), iw * 0.028f, hc ? 230 : 175, hc ? 238 : 225, hc ? 248 : 255, (hc ? 76f : 72f) * a);
        drawRadialGlow(c, ix(0.420f), iy(0.545f), iw * 0.024f, hc ? 230 : 175, hc ? 238 : 225, hc ? 248 : 255, (hc ? 58f : 55f) * a);

        setFillShader(new LinearGradient(
                ix(0.442f), iy(0.523f), ix(0.466f), iy(0.496f),
                hc
                    ? new int[] { colA(255, 255, 255, 190f * a), colA(226, 236, 248, 112f * a), colA(196, 210, 228, 22f * a) }
                    : new int[] { colA(235, 248, 255, 175f * a), colA(200, 235, 255, 105f * a), colA(170, 220, 255, 20f * a) },
                new float[] { 0f, 0.55f, 1f },
                Shader.TileMode.CLAMP));
        c.drawPath(path, pFill);
        pFill.setShader(null);

        path.reset();
        path.moveTo(ix(0.393f), iy(0.557f));
        path.cubicTo(ix(0.412f), iy(0.550f), ix(0.427f), iy(0.542f), ix(0.436f), iy(0.531f));
        path.cubicTo(ix(0.444f), iy(0.520f), ix(0.452f), iy(0.506f), ix(0.464f), iy(0.497f));

        int[][] stripLayers = hc
                ? new int[][] { { 210, 224, 242, 42 }, { 232, 242, 252, 84 }, { 246, 250, 255, 155 }, { 255, 255, 255, 232 } }
                : new int[][] { { 155, 218, 255, 38 }, { 185, 232, 255, 78 }, { 225, 245, 255, 145 }, { 250, 254, 255, 218 } };
        float[] stripWidths = { 0.016f, 0.010f, 0.0058f, 0.0028f };
        for (int i = 0; i < stripLayers.length; i++) {
            pStroke.setColor(colA(stripLayers[i][0], stripLayers[i][1], stripLayers[i][2], stripLayers[i][3] * a));
            pStroke.setStrokeWidth(Math.max(1.2f, iw * stripWidths[i]));
            c.drawPath(path, pStroke);
        }

        // 3) Højre forlygte
        path.reset();
        path.moveTo(ix(0.221f), iy(0.488f));
        path.quadTo(ix(0.226f), iy(0.474f), ix(0.232f), iy(0.461f));
        drawRadialGlow(c, ix(0.225f), iy(0.476f), iw * 0.022f, hc ? 232 : 185, hc ? 240 : 230, hc ? 250 : 255, (hc ? 84f : 80f) * a);

        int[][] farLayers = hc
                ? new int[][] { { 214, 226, 242, 48 }, { 238, 246, 254, 122 }, { 255, 255, 255, 212 } }
                : new int[][] { { 165, 222, 255, 45 }, { 210, 240, 255, 115 }, { 248, 253, 255, 200 } };
        float[] farWidths = { 0.011f, 0.0055f, 0.0026f };
        for (int i = 0; i < farLayers.length; i++) {
            pStroke.setColor(colA(farLayers[i][0], farLayers[i][1], farLayers[i][2], farLayers[i][3] * a));
            pStroke.setStrokeWidth(Math.max(1.0f, iw * farWidths[i]));
            c.drawPath(path, pStroke);
        }
    }

    private void drawAnamorphicFlare(Canvas c, float cx, float cy, float halfW, int r, int g, int b, float alpha) {
        if (halfW <= 1f || alpha < 1f) return;
        setFillShader(new LinearGradient(
                cx - halfW, cy, cx + halfW, cy,
                new int[] {
                    Color.argb(0, r, g, b),
                    colA(r, g, b, alpha * 0.45f),
                    colA(255, 255, 255, alpha),
                    colA(r, g, b, alpha * 0.45f),
                    Color.argb(0, r, g, b)
                },
                new float[] { 0f, 0.32f, 0.50f, 0.68f, 1f },
                Shader.TileMode.CLAMP));
        float ry = Math.max(1.4f, halfW * 0.065f);
        rect.set(cx - halfW, cy - ry, cx + halfW, cy + ry);
        c.drawOval(rect, pFill);
        pFill.setShader(null);
    }

    private void drawRoadPool(Canvas c, float cx, float cy, float rx, float ry, float angleDeg,
                              int r, int g, int b, float alpha) {
        if (rx <= 1f || alpha < 1f) return;
        c.save();
        c.translate(cx, cy);
        c.rotate(angleDeg);
        c.scale(1f, ry / Math.max(1f, rx));
        setFillShader(new RadialGradient(
                0f, 0f, rx,
                new int[] {
                    colA(r, g, b, alpha),
                    colA(r, g, b, alpha * 0.48f),
                    colA(r, g, b, alpha * 0.14f),
                    Color.argb(0, r, g, b)
                },
                new float[] { 0f, 0.45f, 0.80f, 1f },
                Shader.TileMode.CLAMP));
        c.drawCircle(0f, 0f, rx, pFill);
        pFill.setShader(null);
        c.restore();
    }

    private void drawSoftBeam(Canvas c, float ox, float oy, float beamLen, float dyCenter,
                              float spreadNear, float spreadFar, int r, int g, int b, float baseAlpha) {
        float length = (float) Math.hypot(beamLen, dyCenter);
        if (length < 1f || baseAlpha < 1f) return;
        float nx = -dyCenter / length;
        float ny = -beamLen / length;
        float ex = ox - beamLen;
        float ey = oy + dyCenter;

        int steps = 5;
        for (int i = 0; i < steps; i++) {
            float t = i / (float) (steps - 1);
            float widthMul = 1.70f - t * 1.32f;
            float layerA = Math.max(1f, baseAlpha * (0.075f + 0.270f * (float) Math.pow(t, 1.5)));
            float sn = spreadNear * widthMul;
            float sf = spreadFar * widthMul;

            path.reset();
            path.moveTo(ox + nx * sn, oy + ny * sn);
            path.lineTo(ex + nx * sf, ey + ny * sf);
            path.lineTo(ex - nx * sf, ey - ny * sf);
            path.lineTo(ox - nx * sn, oy - ny * sn);
            path.close();

            setFillShader(new LinearGradient(
                    ox, oy, ex, ey,
                    new int[] {
                        colA(r, g, b, layerA),
                        colA(r, g, b, layerA * 0.72f),
                        colA(r, g, b, layerA * 0.28f),
                        Color.argb(0, r, g, b)
                    },
                    new float[] { 0f, 0.28f, 0.65f, 1f },
                    Shader.TileMode.CLAMP));
            c.drawPath(path, pFill);
        }
        pFill.setShader(null);
    }

    private void drawHeadlightsAndBeams(Canvas c, int lm, float a) {
        float iw = imgRect.width();
        float ih = imgRect.height();
        float lx = ix(0.4215f), ly = iy(0.5224f);
        float rx = ix(0.223f), ry = iy(0.474f);

        boolean hc = usesSolidCar();
        if (lm == 2) {
            drawRoadPool(c, ix(0.145f), iy(0.770f), iw * 0.145f, ih * 0.068f, -14f,
                    hc ? 232 : 185, hc ? 240 : 232, hc ? 250 : 255, 58f * a);
            drawRoadPool(c, ix(0.085f), iy(0.665f), iw * 0.095f, ih * 0.045f, -14f,
                    hc ? 224 : 180, hc ? 234 : 226, hc ? 246 : 255, 40f * a);

            drawSoftBeam(c, lx, ly, iw * 0.34f, ih * 0.295f, ih * 0.014f, ih * 0.115f,
                    hc ? 246 : 222, hc ? 250 : 244, hc ? 255 : 255, (hc ? 168f : 165f) * a);
            drawSoftBeam(c, rx, ry, iw * 0.20f, ih * 0.175f, ih * 0.011f, ih * 0.082f,
                    hc ? 236 : 210, hc ? 242 : 238, hc ? 250 : 255, (hc ? 90f : 88f) * a);

            drawRadialGlow(c, lx, ly, iw * 0.046f, hc ? 226 : 185, hc ? 236 : 232, hc ? 248 : 255, (hc ? 130f : 125f) * a);
            drawRadialGlow(c, lx, ly, iw * 0.017f, 255, 255, 255, (hc ? 245f : 238f) * a);
            drawAnamorphicFlare(c, lx, ly, iw * (hc ? 0.058f : 0.052f), hc ? 220 : 185, hc ? 232 : 235, hc ? 246 : 255, (hc ? 185f : 165f) * a);

            drawRadialGlow(c, rx, ry, iw * 0.028f, hc ? 226 : 185, hc ? 236 : 232, hc ? 248 : 255, (hc ? 96f : 92f) * a);
            drawRadialGlow(c, rx, ry, iw * 0.011f, 255, 255, 255, (hc ? 215f : 205f) * a);
            drawAnamorphicFlare(c, rx, ry, iw * (hc ? 0.036f : 0.032f), hc ? 220 : 185, hc ? 232 : 235, hc ? 246 : 255, (hc ? 140f : 125f) * a);
        } else {
            drawRoadPool(c, ix(0.115f), iy(0.765f), iw * 0.185f, ih * 0.082f, -14f,
                    hc ? 238 : 150, hc ? 245 : 228, hc ? 255 : 255, (hc ? 80f : 78f) * a);
            drawSoftBeam(c, lx, ly, iw * 0.42f, ih * 0.250f, ih * 0.018f, ih * 0.145f,
                    hc ? 250 : 175, hc ? 252 : 235, hc ? 255 : 255, (hc ? 200f : 195f) * a);
            drawSoftBeam(c, rx, ry, iw * 0.25f, ih * 0.160f, ih * 0.014f, ih * 0.105f,
                    hc ? 242 : 165, hc ? 247 : 230, hc ? 255 : 255, (hc ? 124f : 120f) * a);

            drawRadialGlow(c, lx, ly, iw * 0.058f, hc ? 232 : 150, hc ? 242 : 232, hc ? 255 : 255, (hc ? 170f : 165f) * a);
            drawRadialGlow(c, lx, ly, iw * 0.021f, 255, 255, 255, (hc ? 250f : 245f) * a);
            drawAnamorphicFlare(c, lx, ly, iw * (hc ? 0.076f : 0.070f), hc ? 228 : 150, hc ? 238 : 232, hc ? 252 : 255, (hc ? 215f : 200f) * a);

            drawRadialGlow(c, rx, ry, iw * 0.036f, hc ? 232 : 150, hc ? 242 : 232, hc ? 255 : 255, (hc ? 134f : 130f) * a);
            drawRadialGlow(c, rx, ry, iw * 0.014f, 255, 255, 255, (hc ? 232f : 225f) * a);
            drawAnamorphicFlare(c, rx, ry, iw * (hc ? 0.050f : 0.045f), hc ? 228 : 150, hc ? 238 : 232, hc ? 252 : 255, (hc ? 168f : 155f) * a);
        }
    }

    private void drawFrontFogGlow(Canvas c, float a) {
        float iw = imgRect.width();
        float ih = imgRect.height();
        float lx = ix(0.358f), ly = iy(0.696f);
        float rx = ix(0.220f), ry = iy(0.625f);

        drawRoadPool(c, ix(0.180f), iy(0.820f), iw * 0.135f, ih * 0.055f, -14f, 255, 232, 165, 58f * a);
        drawRoadPool(c, ix(0.098f), iy(0.730f), iw * 0.088f, ih * 0.038f, -14f, 255, 228, 155, 38f * a);

        drawSoftBeam(c, lx, ly, iw * 0.24f, ih * 0.145f, ih * 0.014f, ih * 0.095f, 255, 238, 180, 155f * a);
        drawSoftBeam(c, rx, ry, iw * 0.15f, ih * 0.105f, ih * 0.010f, ih * 0.068f, 255, 234, 170, 88f * a);

        drawRadialGlow(c, lx, ly, iw * 0.036f, 255, 228, 145, 130f * a);
        drawRadialGlow(c, lx, ly, iw * 0.013f, 255, 252, 235, 240f * a);
        drawAnamorphicFlare(c, lx, ly, iw * 0.044f, 255, 232, 160, 160f * a);

        drawRadialGlow(c, rx, ry, iw * 0.024f, 255, 225, 140, 95f * a);
        drawRadialGlow(c, rx, ry, iw * 0.009f, 255, 250, 228, 210f * a);
        drawAnamorphicFlare(c, rx, ry, iw * 0.028f, 255, 230, 155, 120f * a);
    }

    private void drawLeftBlinker(Canvas c, float a) {
        float iw = imgRect.width();

        // 1) Forlygte-blink
        path.reset();
        path.moveTo(ix(0.364f), iy(0.568f));
        path.quadTo(ix(0.377f), iy(0.564f), ix(0.3895f), iy(0.558f));

        float cxF = ix(0.377f), cyF = iy(0.563f);
        drawRadialGlow(c, cxF, cyF, iw * 0.042f, 255, 130, 0, 105f * a);
        drawRadialGlow(c, cxF, cyF, iw * 0.020f, 255, 175, 20, 150f * a);

        int[][] fl = { { 255, 115, 0, 55 }, { 255, 155, 0, 145 }, { 255, 200, 50, 220 }, { 255, 238, 155, 245 } };
        float[] fw = { 0.015f, 0.0085f, 0.0048f, 0.0022f };
        for (int i = 0; i < fl.length; i++) {
            pStroke.setColor(colA(fl[i][0], fl[i][1], fl[i][2], fl[i][3] * a));
            pStroke.setStrokeWidth(Math.max(1.2f, iw * fw[i]));
            c.drawPath(path, pStroke);
        }

        // 2) Venstre sidespejl (skjules hvis førerdør er åben)
        if (!doorFlOpen) {
            path.reset();
            path.moveTo(ix(0.6135f), iy(0.3754f));
            path.lineTo(ix(0.6290f), iy(0.3728f));
            drawRadialGlow(c, ix(0.621f), iy(0.374f), iw * 0.024f, 255, 130, 0, 95f * a);
            int[][] ml = { { 255, 120, 0, 65 }, { 255, 168, 10, 175 }, { 255, 235, 140, 245 } };
            float[] mw = { 0.010f, 0.0048f, 0.0022f };
            for (int i = 0; i < ml.length; i++) {
                pStroke.setColor(colA(ml[i][0], ml[i][1], ml[i][2], ml[i][3] * a));
                pStroke.setStrokeWidth(Math.max(1.0f, iw * mw[i]));
                c.drawPath(path, pStroke);
            }
        }

        // 3) Baglygte venstre blink
        path.reset();
        path.moveTo(ix(0.7774f), iy(0.3235f));
        path.lineTo(ix(0.7792f), iy(0.3206f));
        path.lineTo(ix(0.7802f), iy(0.3248f));
        path.lineTo(ix(0.7792f), iy(0.3292f));
        path.close();
        float cxRb = ix(0.7790f), cyRb = iy(0.3248f);
        drawRadialGlow(c, cxRb, cyRb, iw * 0.024f, 255, 145, 0, 110f * a);
        drawRadialGlow(c, cxRb, cyRb, iw * 0.011f, 255, 200, 35, 165f * a);
        pFill.setColor(colA(255, 215, 65, 235f * a));
        c.drawPath(path, pFill);
    }

    private void drawRightBlinker(Canvas c, float a) {
        float iw = imgRect.width();

        // 1) Højre forlygte-hjørne
        path.reset();
        path.moveTo(ix(0.219f), iy(0.493f));
        path.lineTo(ix(0.226f), iy(0.483f));
        float cxR = ix(0.222f), cyR = iy(0.488f);
        drawRadialGlow(c, cxR, cyR, iw * 0.032f, 255, 130, 0, 110f * a);
        drawRadialGlow(c, cxR, cyR, iw * 0.015f, 255, 180, 25, 155f * a);

        int[][] rl = { { 255, 120, 0, 65 }, { 255, 165, 10, 170 }, { 255, 236, 145, 240 } };
        float[] rw = { 0.012f, 0.0060f, 0.0026f };
        for (int i = 0; i < rl.length; i++) {
            pStroke.setColor(colA(rl[i][0], rl[i][1], rl[i][2], rl[i][3] * a));
            pStroke.setStrokeWidth(Math.max(1.0f, iw * rw[i]));
            c.drawPath(path, pStroke);
        }

        // 2) Højre sidespejl (skjules hvis passagerdør er åben)
        if (!doorFrOpen) {
            path.reset();
            path.moveTo(ix(0.3575f), iy(0.311f));
            path.quadTo(ix(0.3568f), iy(0.3165f), ix(0.3585f), iy(0.322f));
            float cxMr = ix(0.357f), cyMr = iy(0.316f);
            drawRadialGlow(c, cxMr, cyMr, iw * 0.026f, 255, 130, 0, 105f * a);
            drawRadialGlow(c, cxMr, cyMr, iw * 0.012f, 255, 185, 25, 150f * a);

            int[][] mrl = { { 255, 120, 0, 65 }, { 255, 170, 15, 175 }, { 255, 238, 150, 240 } };
            float[] mrw = { 0.009f, 0.0044f, 0.0020f };
            for (int i = 0; i < mrl.length; i++) {
                pStroke.setColor(colA(mrl[i][0], mrl[i][1], mrl[i][2], mrl[i][3] * a));
                pStroke.setStrokeWidth(Math.max(1.0f, iw * mrw[i]));
                c.drawPath(path, pStroke);
            }
        }
    }

    private void drawWipers(Canvas c) {
        float iw = imgRect.width();
        float sweep = 0.5f - 0.5f * (float) Math.cos(wiperPhase);
        float sweepEased = sweep * sweep * (3f - 2f * sweep);

        glassClip.reset();
        glassClip.moveTo(ix(0.350f), iy(0.358f));
        glassClip.lineTo(ix(0.438f), iy(0.226f));
        glassClip.lineTo(ix(0.586f), iy(0.250f));
        glassClip.lineTo(ix(0.526f), iy(0.416f));
        glassClip.lineTo(ix(0.435f), iy(0.402f));
        glassClip.close();

        // { pu, pv, vRestU, vRestV, vUpU, vUpV, armEnd, bladeS, bladeE }
        float[][] wipers = {
            { 0.432f, 0.394f, -0.074f, -0.036f, 0.062f, -0.136f, 0.72f, 0.52f, 1.02f },
            { 0.496f, 0.412f, -0.114f, -0.045f, 0.068f, -0.168f, 0.68f, 0.36f, 1.00f }
        };

        // 1) Blødt feje-spor (clipPath er IKKE understøttet i hardware-accelereret Canvas på Android 4.0.4 / API 15)
        boolean movingUp = Math.sin(wiperPhase) >= 0.0;
        boolean didClip = false;
        if (!c.isHardwareAccelerated()) {
            try {
                c.save();
                c.clipPath(glassClip);
                didClip = true;
            } catch (UnsupportedOperationException ignored) {
                c.restore();
                didClip = false;
            }
        }
        float trailSpan = 0.24f;
        int trailSteps = 6;
        for (float[] wd : wipers) {
            float pu = wd[0], pv = wd[1], bs = wd[7], be = wd[8];
            for (int k = 0; k < trailSteps; k++) {
                float frac = (k + 1) / (float) trailSteps;
                float s0 = movingUp ? (sweepEased - trailSpan * frac) : (sweepEased + trailSpan * frac);
                float s1 = movingUp ? (sweepEased - trailSpan * (k / (float) trailSteps))
                                    : (sweepEased + trailSpan * (k / (float) trailSteps));
                s0 = Math.max(0f, Math.min(1f, s0));
                s1 = Math.max(0f, Math.min(1f, s1));
                if (Math.abs(s1 - s0) < 0.002f) continue;

                float a0 = s0 * (float) (Math.PI * 0.5);
                float du0 = (float) Math.cos(a0) * wd[2] + (float) Math.sin(a0) * wd[4];
                float dv0 = (float) Math.cos(a0) * wd[3] + (float) Math.sin(a0) * wd[5];

                float a1 = s1 * (float) (Math.PI * 0.5);
                float du1 = (float) Math.cos(a1) * wd[2] + (float) Math.sin(a1) * wd[4];
                float dv1 = (float) Math.cos(a1) * wd[3] + (float) Math.sin(a1) * wd[5];

                path.reset();
                path.moveTo(ix(pu + du0 * bs), iy(pv + dv0 * bs));
                path.lineTo(ix(pu + du0 * be), iy(pv + dv0 * be));
                path.lineTo(ix(pu + du1 * be), iy(pv + dv1 * be));
                path.lineTo(ix(pu + du1 * bs), iy(pv + dv1 * bs));
                path.close();

                boolean hc = usesSolidCar();
                int alpha = (int) ((hc ? 16f : 34f) * Math.pow(1f - frac, hc ? 1.5 : 1.4));
                if (alpha > 0) {
                    pFill.setColor(hc ? Color.argb(alpha, 150, 165, 182) : Color.argb(alpha, 110, 228, 255));
                    c.drawPath(path, pFill);
                }
            }
        }
        if (didClip) {
            c.restore();
        }

        // 2) Viskerarme og viskerblade (mørk antracit/gunmetal i black_solid, isblå i xray)
        boolean hc = usesSolidCar();
        for (float[] wd : wipers) {
            float pu = wd[0], pv = wd[1];
            float ang = sweepEased * (float) (Math.PI * 0.5);
            float du = (float) Math.cos(ang) * wd[2] + (float) Math.sin(ang) * wd[4];
            float dv = (float) Math.cos(ang) * wd[3] + (float) Math.sin(ang) * wd[5];

            float px0 = ix(pu), py0 = iy(pv);
            float ax = ix(pu + du * wd[6]), ay = iy(pv + dv * wd[6]);
            float bx0 = ix(pu + du * wd[7]), by0 = iy(pv + dv * wd[7]);
            float bx1 = ix(pu + du * wd[8]), by1 = iy(pv + dv * wd[8]);

            pStroke.setColor(hc ? Color.argb(245, 12, 14, 18) : Color.argb(230, 18, 32, 54));
            pStroke.setStrokeWidth(Math.max(2.6f, iw * 0.0042f));
            c.drawLine(px0, py0, ax, ay, pStroke);

            pStroke.setColor(hc ? Color.argb(175, 102, 114, 128) : Color.argb(200, 135, 195, 235));
            pStroke.setStrokeWidth(Math.max(1.1f, iw * (hc ? 0.0016f : 0.0018f)));
            c.drawLine(px0, py0, ax, ay, pStroke);

            pFill.setColor(hc ? Color.argb(210, 118, 130, 144) : Color.argb(210, 110, 210, 250));
            c.drawCircle(px0, py0, Math.max(2.0f, iw * (hc ? 0.0030f : 0.0032f)), pFill);

            int[][] bl = hc
                    ? new int[][] { { 10, 12, 16, 235 }, { 68, 76, 86, 235 }, { 152, 164, 180, 190 } }
                    : new int[][] { { 80, 225, 255, 65 }, { 145, 240, 255, 185 }, { 238, 252, 255, 245 } };
            float[] bw = hc
                    ? new float[] { 0.0068f, 0.0038f, 0.0014f }
                    : new float[] { 0.0085f, 0.0040f, 0.0019f };
            for (int i = 0; i < bl.length; i++) {
                pStroke.setColor(Color.argb(bl[i][3], bl[i][0], bl[i][1], bl[i][2]));
                pStroke.setStrokeWidth(Math.max(1.2f, iw * bw[i]));
                c.drawLine(bx0, by0, bx1, by1, pStroke);
            }
        }
    }

    private void drawRearTaillight(Canvas c) {
        float iw = imgRect.width();
        float ih = imgRect.height();

        float[][] tailPts = {
            { 0.7695f, 0.3065f }, { 0.7760f, 0.2984f }, { 0.7785f, 0.3050f },
            { 0.7798f, 0.3125f }, { 0.7792f, 0.3185f }, { 0.7765f, 0.3215f }, { 0.7725f, 0.3145f }
        };
        path.reset();
        path.moveTo(ix(tailPts[0][0]), iy(tailPts[0][1]));
        for (int i = 1; i < tailPts.length; i++) path.lineTo(ix(tailPts[i][0]), iy(tailPts[i][1]));
        path.close();

        float cx = ix(0.7755f), cy = iy(0.3105f);

        if (brakeAlpha > 0.01f || rfogAlpha > 0.01f) {
            if (posAlpha > 0.01f) {
                drawRadialGlow(c, cx, cy, iw * 0.024f, 235, 18, 38, 72f * posAlpha);
            }
            float intensity = Math.max(brakeAlpha, rfogAlpha);
            if (rfogAlpha > 0.01f) {
                drawSoftBeam(c, ix(0.779f), iy(0.314f), -iw * 0.14f, ih * 0.035f,
                        ih * 0.008f, ih * 0.055f, 255, 28, 45, 130f * rfogAlpha);
            }
            float auraR = iw * (rfogAlpha > 0.5f ? 0.052f : 0.044f);
            float auraA = (rfogAlpha > 0.5f ? 150f : 130f) * intensity;
            drawRadialGlow(c, cx, cy, auraR, 255, 18, 38, auraA);
            drawRadialGlow(c, cx, cy, iw * 0.022f, 255, 65, 78, 185f * intensity);

            setFillShader(new RadialGradient(
                    cx, cy, Math.max(1f, iw * 0.015f),
                    new int[] {
                        colA(255, 175, 175, 245f * intensity),
                        colA(255, 35, 50, 235f * intensity),
                        colA(210, 12, 28, 175f * intensity)
                    },
                    new float[] { 0f, 0.45f, 1f },
                    Shader.TileMode.CLAMP));
            c.drawPath(path, pFill);
            pFill.setShader(null);

            drawAnamorphicFlare(c, cx, cy, iw * 0.032f, 255, 75, 85, 145f * intensity);
        } else if (posAlpha > 0.01f) {
            drawRadialGlow(c, cx, cy, iw * 0.024f, 235, 18, 38, 72f * posAlpha);
            setFillShader(new RadialGradient(
                    cx, cy, Math.max(1f, iw * 0.014f),
                    new int[] {
                        colA(255, 65, 75, 195f * posAlpha),
                        colA(220, 18, 35, 165f * posAlpha),
                        colA(150, 8, 22, 85f * posAlpha)
                    },
                    new float[] { 0f, 0.55f, 1f },
                    Shader.TileMode.CLAMP));
            c.drawPath(path, pFill);
            pFill.setShader(null);
        }
    }

    private void drawBrakeAndEpbGlow(Canvas c) {
        float iw = imgRect.width();
        if (brakeAlpha > 0.01f) {
            drawRadialGlow(c, ix(0.515f), iy(0.680f), iw * 0.028f, 255, 35, 55, 135f * brakeAlpha);
        }
        float rearA = (epbOn || epbState == 3) ? 1f : brakeAlpha;
        if (rearA > 0.01f) {
            drawRadialGlow(c, ix(0.750f), iy(0.515f), iw * 0.026f, 255, 35, 55, 145f * rearA);
        }
    }
}
