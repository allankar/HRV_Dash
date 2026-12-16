package dk.hrv.udpinfo;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.DashPathEffect;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.util.AttributeSet;
import android.view.MotionEvent;
import android.view.View;

public class SClassFuelView extends View {

    public interface OnFuelActionListener {
        void onResetTripClicked();
        void onCorrectionClicked();
    }

    private OnFuelActionListener listener;
    private boolean hasData = false;
    private boolean firstUpdate = true;

    private String instStr = "---";
    private float instKml = 0f;
    private float dispInst = 0f;
    private String avgStr = "---";
    private float avgKml = 0f;
    private float dispAvg = 0f;

    private float tripAKm = 0f;
    private long odoKm = 0L;
    private float tripLiters = 0f;
    private float fuelLph = 0f;
    private float dispLph = 0f;
    private float speedKmh = 0f;
    private float correctionPct = 0f;

    // B-CAN fabriksdata: Rækkevidde (0x12F96250) + OneDrive denne/forrige tur (0x12F96B50)
    private int rangeKm = -1;
    private float driveAvgKml = 0f;
    private float prevAvgKml = 0f;
    private boolean hasBcanAvg = false;

    private final float[] fuelHist = new float[60];
    private int fuelHistCount = 0;

    private final RectF resetRect = new RectF();
    private final RectF corrRect = new RectF();
    private int pressedTarget = 0; // 0=none, 1=reset, 2=corr
    private boolean hypercarMode = true;
    private boolean lcarsMode = false;
    private boolean xmasMode = false;
    private boolean internalCanMode = false;

    public void setInternalCanMode(boolean internal) {
        if (this.internalCanMode != internal) {
            this.internalCanMode = internal;
            this.pressedTarget = 0;
            if (internal) {
                this.odoKm = 0L;
                this.corrRect.setEmpty();
                this.resetRect.setEmpty();
            }
            invalidate();
        }
    }

    public void setTheme(String theme) {
        boolean nxtLcars = CarStatusView.THEME_LCARS.equals(theme);
        boolean nxtXmas = CarStatusView.THEME_XMAS.equals(theme);
        boolean nxtHc = !nxtLcars && !nxtXmas && !CarStatusView.THEME_XRAY.equals(theme);
        if (nxtHc != hypercarMode || nxtLcars != lcarsMode || nxtXmas != xmasMode) {
            hypercarMode = nxtHc;
            lcarsMode = nxtLcars;
            xmasMode = nxtXmas;
            invalidate();
        }
    }

    private boolean animRunning = false;
    private long lastTickMs = 0L;

    private final Paint pFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pDash = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pText = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF tmpRect = new RectF();
    private final Path linePath = new Path();
    private final Path fillPath = new Path();
    private final Typeface tfBold = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD);

    private final Runnable animTick = new Runnable() {
        @Override
        public void run() {
            if (!animRunning) return;
            long now = System.currentTimeMillis();
            float dt = (lastTickMs == 0L) ? 0.033f : Math.min(0.1f, (now - lastTickMs) / 1000f);
            lastTickMs = now;
            float rate = Math.min(1f, dt * 10f);

            float tInst = Math.min(30f, instKml);
            float tAvg = Math.min(30f, avgKml);
            boolean moving = false;

            if (Math.abs(tInst - dispInst) > 0.03f) { dispInst += (tInst - dispInst) * rate; moving = true; }
            else dispInst = tInst;
            if (Math.abs(tAvg - dispAvg) > 0.03f) { dispAvg += (tAvg - dispAvg) * rate; moving = true; }
            else dispAvg = tAvg;
            if (Math.abs(fuelLph - dispLph) > 0.03f) { dispLph += (fuelLph - dispLph) * rate; moving = true; }
            else dispLph = fuelLph;

            invalidate();
            if (moving && getVisibility() == View.VISIBLE) {
                postDelayed(this, 33L);
            } else {
                animRunning = false;
            }
        }
    };

    public SClassFuelView(Context context) {
        super(context);
        init();
    }

    public SClassFuelView(Context context, AttributeSet attrs) {
        super(context, attrs);
        init();
    }

    private void init() {
        pFill.setStyle(Paint.Style.FILL);
        pStroke.setStyle(Paint.Style.STROKE);
        pStroke.setStrokeCap(Paint.Cap.ROUND);
        pStroke.setStrokeJoin(Paint.Join.ROUND);

        pDash.setStyle(Paint.Style.STROKE);
        pDash.setStrokeWidth(1.0f);
        pDash.setPathEffect(new DashPathEffect(new float[] { 4f, 4f }, 0f));
    }

    public void setOnFuelActionListener(OnFuelActionListener l) {
        this.listener = l;
    }

    public void updateBcanFuel(int rangeKm, float driveAvgKml, float prevAvgKml, boolean hasBcanAvg) {
        this.rangeKm = rangeKm;
        this.driveAvgKml = Math.max(0f, driveAvgKml);
        this.prevAvgKml = Math.max(0f, prevAvgKml);
        this.hasBcanAvg = hasBcanAvg;
    }

    private String fmtInst() {
        if (!hasData || "---".equals(instStr)) return "---";
        if (speedKmh < 1.0f && instKml <= 0.05f) return "0.0";
        return AppLocale.formatFuelFromKmL(instKml, instKml > 0.05f);
    }

    private String fmtAvg() {
        if ("---".equals(avgStr) || avgKml <= 0.05f) return "---";
        return AppLocale.formatFuelFromKmL(avgKml, true);
    }

    private String fmtDrive() {
        return (driveAvgKml > 0.1f) ? AppLocale.formatFuelFromKmL(driveAvgKml, true) : "---";
    }

    private String fmtPrev() {
        return (prevAvgKml > 0.1f) ? AppLocale.formatFuelFromKmL(prevAvgKml, true) : "---";
    }

    private String fmtTrip() {
        return String.format("%.1f", AppLocale.convertDist(tripAKm));
    }

    private String fmtRange() {
        return (rangeKm >= 0) ? Long.toString(AppLocale.convertDistLong(rangeKm)) : "---";
    }

    private String fmtOdo() {
        return (odoKm > 0L) ? CarStatusView.formatKmWithDots(AppLocale.convertDistLong(odoKm)) : "";
    }

    private String ecoBadgeText(boolean moving) {
        if (!hasData) return AppLocale.s(AppLocale.K_WAITING);
        if (!moving) return AppLocale.s(AppLocale.K_IDLE);
        if (instKml >= 18f) return AppLocale.s(AppLocale.K_ECO_OPT);
        if (instKml < 10f) return AppLocale.s(AppLocale.K_HIGH_CONS);
        return AppLocale.s(AppLocale.K_NORMAL_DRV);
    }

    private String buildAvgSubtitle(String fallback) {
        if (driveAvgKml > 0.1f && prevAvgKml > 0.1f) {
            return AppLocale.s(AppLocale.K_THIS_DRIVE) + " " + fmtDrive()
                    + " · " + AppLocale.s(AppLocale.K_PREV_DRIVE) + " " + fmtPrev();
        }
        if (prevAvgKml > 0.1f) {
            return "B-CAN · " + AppLocale.s(AppLocale.K_PREV_DRIVE) + " " + fmtPrev();
        }
        if (driveAvgKml > 0.1f) {
            return "B-CAN · " + AppLocale.s(AppLocale.K_THIS_DRIVE) + " " + fmtDrive();
        }
        if (hasBcanAvg) {
            return "B-CAN · " + AppLocale.s(AppLocale.K_TRIP_A);
        }
        return fallback;
    }

    public void updateFuel(
            String instStr, float instVal,
            String avgStr, float avgVal,
            float tripAKm, long odoKm,
            float tripLiters, float fuelLph,
            float speedKmh, float correctionPct,
            float[] histRing, int histHead, int histCount, int histMax) {

        this.hasData = (instStr != null && !"---".equals(instStr));
        this.instStr = (instStr != null) ? instStr : "---";
        this.instKml = Math.max(0f, instVal);
        this.avgStr = (avgStr != null) ? avgStr : "---";
        this.avgKml = Math.max(0f, avgVal);
        this.tripAKm = Math.max(0f, tripAKm);
        this.odoKm = Math.max(0L, odoKm);
        this.tripLiters = Math.max(0f, tripLiters);
        this.fuelLph = Math.max(0f, fuelLph);
        this.speedKmh = Math.max(0f, speedKmh);
        this.correctionPct = correctionPct;

        if (histRing != null && histCount > 0) {
            int n = Math.min(60, histCount);
            int start = (histHead - n + histMax) % histMax;
            fuelHistCount = n;
            for (int i = 0; i < n; i++) {
                fuelHist[i] = histRing[(start + i) % histMax];
            }
        } else {
            fuelHistCount = 0;
        }

        if (firstUpdate) {
            firstUpdate = false;
            dispInst = Math.min(30f, instKml);
            dispAvg = Math.min(30f, avgKml);
            dispLph = fuelLph;
            if (getVisibility() == View.VISIBLE) {
                invalidate();
            }
        } else if (getVisibility() == View.VISIBLE) {
            if (!animRunning) {
                animRunning = true;
                lastTickMs = System.currentTimeMillis();
                post(animTick);
            }
            invalidate();
        } else {
            dispInst = Math.min(30f, instKml);
            dispAvg = Math.min(30f, avgKml);
            dispLph = fuelLph;
        }
    }

    @Override
    protected void onVisibilityChanged(View changedView, int visibility) {
        super.onVisibilityChanged(changedView, visibility);
        if (visibility == View.VISIBLE) {
            invalidate();
        } else {
            animRunning = false;
            removeCallbacks(animTick);
        }
    }

    @Override
    protected void onDetachedFromWindow() {
        animRunning = false;
        removeCallbacks(animTick);
        super.onDetachedFromWindow();
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        float x = event.getX();
        float y = event.getY();
        int action = event.getAction();
        if (action == MotionEvent.ACTION_DOWN) {
            pressedTarget = resetRect.contains(x, y) ? 1 : (corrRect.contains(x, y) ? 2 : 0);
            if (pressedTarget != 0) {
                invalidate();
                return true;
            }
        } else if (action == MotionEvent.ACTION_UP) {
            int hit = resetRect.contains(x, y) ? 1 : (corrRect.contains(x, y) ? 2 : 0);
            int was = pressedTarget;
            pressedTarget = 0;
            invalidate();
            if (hit != 0 && hit == was && listener != null) {
                if (hit == 1) listener.onResetTripClicked();
                else if (hit == 2) listener.onCorrectionClicked();
            }
            return true;
        } else if (action == MotionEvent.ACTION_CANCEL) {
            if (pressedTarget != 0) {
                pressedTarget = 0;
                invalidate();
            }
        }
        return super.onTouchEvent(event);
    }

    private void setFillShader(Shader s) {
        pFill.setAlpha(255);
        pFill.setShader(s);
    }

    private void setStrokeShader(Shader s) {
        pStroke.setAlpha(255);
        pStroke.setShader(s);
    }

    private void drawGlassShell(Canvas c, RectF r, boolean active, int tintCol, boolean withRivets) {
        if (hypercarMode) {
            PaganiTheme.drawPaganiPlate(c, r, active, 0, withRivets, pFill, pStroke);
            return;
        }
        int cTop = active ? Color.argb(210, 16, 34, 62) : Color.argb(185, 11, 20, 38);
        int cBot = active ? Color.argb(228, 7, 15, 30) : Color.argb(212, 5, 10, 20);
        int borderCol;
        if (active) borderCol = Color.argb(175, 76, 212, 255);
        else if (tintCol != 0) borderCol = Color.argb(80, Color.red(tintCol), Color.green(tintCol), Color.blue(tintCol));
        else borderCol = Color.argb(46, 88, 142, 216);

        setFillShader(new LinearGradient(r.left, r.top, r.left, r.bottom, cTop, cBot, Shader.TileMode.CLAMP));
        c.drawRoundRect(r, 9f, 9f, pFill);
        pFill.setShader(null);

        pStroke.setColor(borderCol);
        pStroke.setStrokeWidth(1.0f);
        c.drawRoundRect(r, 9f, 9f, pStroke);

        int sr = (tintCol != 0) ? Color.red(tintCol) : 180;
        int sg = (tintCol != 0) ? Color.green(tintCol) : 232;
        int sb = (tintCol != 0) ? Color.blue(tintCol) : 255;
        int sa = active ? 75 : 36;
        setStrokeShader(new LinearGradient(
                r.left + 10f, r.top, r.right - 10f, r.top,
                new int[] { Color.argb(0, sr, sg, sb), Color.argb(sa, sr, sg, sb), Color.argb(0, sr, sg, sb) },
                new float[] { 0f, 0.5f, 1f },
                Shader.TileMode.CLAMP));
        c.drawLine(r.left + 10f, r.top + 0.6f, r.right - 10f, r.top + 0.6f, pStroke);
        pStroke.setShader(null);
    }

    private int ecoColor(float kml, boolean moving) {
        if (hypercarMode) {
            if (!hasData || !moving) return 0xFFDCE4EE;
            if (kml >= 18f) return PaganiTheme.COL_EMERALD;
            if (kml < 10f) return PaganiTheme.COL_AMBER;
            return 0xFFF2F6FA;
        }
        if (!hasData || !moving) return 0xFF4AD8FF;
        if (kml >= 18f) return 0xFF3CE6B5;
        if (kml < 10f) return 0xFFFFB74D;
        return 0xFF4AD8FF;
    }

    // =========================================================================
    // JULE-TEMA FORBRUGS-KONSOL (xmas)
    // =========================================================================

    private void drawXmasFuel(Canvas c, float w, float h) {
        long nowMs = System.currentTimeMillis();
        boolean moving = speedKmh >= 2f;
        int instCol = (!hasData || !moving) ? XmasTheme.COL_GOLD
                : (instKml >= 18f ? XmasTheme.COL_GREEN : (instKml < 10f ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_SNOW));
        int avgCol = !"---".equals(avgStr)
                ? (avgKml >= 18f ? XmasTheme.COL_GREEN : XmasTheme.COL_GOLD) : XmasTheme.COL_ICE;

        XmasTheme.drawPageFrame(c, w, h, AppLocale.s(AppLocale.K_TAB_FUEL) + " // " + AppLocale.fuelUnitUpper(), "ECO", false, nowMs, pFill, pStroke, pText);

        float padX = 14f, padTop = 32f, padBot = 10f, gap = 8f;
        float topH = 146f;
        float botH = 74f;
        float trendH = Math.max(70f, h - padTop - padBot - topH - botH - gap * 2f);
        float halfW = (w - padX * 2f - gap) * 0.5f;

        RectF rInst = new RectF(padX, padTop, padX + halfW, padTop + topH);
        RectF rAvg = new RectF(padX + halfW + gap, padTop, padX + halfW * 2f + gap, padTop + topH);
        String dInst = fmtInst();
        String dAvg = fmtAvg();
        String dUnit = AppLocale.distUnitUpper();
        String fUnit = AppLocale.fuelUnitUpper();

        // Venstre: AKTUEL
        XmasTheme.drawXmasCard(c, rInst, XmasTheme.COL_RED, false, 0, pFill, pStroke);
        pText.setTypeface(XmasTheme.TF_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(9.5f);
        pText.setColor(XmasTheme.COL_GOLD);
        c.drawText("★ " + AppLocale.s(AppLocale.K_INSTANT) + " // " + fUnit, rInst.left + 14f, rInst.top + 18f, pText);

        pText.setTextSize(40f);
        pText.setColor(instCol);
        c.drawText(dInst, rInst.left + 14f, rInst.top + 68f, pText);

        pText.setTextSize(10.5f);
        pText.setColor(XmasTheme.COL_ICE);
        c.drawText(ecoBadgeText(moving), rInst.left + 14f, rInst.top + 90f, pText);

        float instFrac = hasData ? AppLocale.fuelBarFraction(dispInst) : 0f;
        XmasTheme.drawFestiveBar(c, rInst.left + 14f, rInst.bottom - 32f, rInst.width() - 28f, 15f, instFrac, 18, false, instCol, pFill);

        // Højre: GENNEMSNIT + KORR-knap (kun i ESP32/MAF-tilstand)
        XmasTheme.drawXmasCard(c, rAvg, XmasTheme.COL_PINE, false, 0, pFill, pStroke);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(9.5f);
        pText.setColor(XmasTheme.COL_GOLD);
        c.drawText("★ " + AppLocale.s(AppLocale.K_AVG) + " // " + fUnit, rAvg.left + 14f, rAvg.top + 18f, pText);

        if (internalCanMode) {
            corrRect.setEmpty();
        } else {
            corrRect.set(rAvg.right - 96f, rAvg.top + 7f, rAvg.right - 10f, rAvg.top + 29f);
            pFill.setShader(null);
            pFill.setColor(pressedTarget == 2 ? XmasTheme.COL_SNOW : XmasTheme.COL_GOLD);
            c.drawRoundRect(corrRect, 10f, 10f, pFill);
            pText.setTextAlign(Paint.Align.CENTER);
            pText.setTextSize(9.0f);
            pText.setColor(0xFF000000);
            c.drawText(String.format("%s %+.0f%%", AppLocale.s(AppLocale.K_CORR), correctionPct), corrRect.centerX(), corrRect.top + 14.5f, pText);
        }

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(40f);
        pText.setColor(avgCol);
        c.drawText(dAvg, rAvg.left + 14f, rAvg.top + 68f, pText);

        pText.setTextSize(10.5f);
        pText.setColor(XmasTheme.COL_MUTED);
        c.drawText(buildAvgSubtitle(!"---".equals(dAvg) ? AppLocale.s(AppLocale.K_TRIP_A) : AppLocale.s(AppLocale.K_DRIVE_CALC)), rAvg.left + 14f, rAvg.top + 90f, pText);

        float avgFrac = !"---".equals(dAvg) ? AppLocale.fuelBarFraction(dispAvg) : 0f;
        XmasTheme.drawFestiveBar(c, rAvg.left + 14f, rAvg.bottom - 32f, rAvg.width() - 28f, 15f, avgFrac, 18, true, avgCol, pFill);

        // Midt: 60s sne/guld kurve
        float trendY = padTop + topH + gap;
        RectF rTrend = new RectF(padX, trendY, w - padX, trendY + trendH);
        XmasTheme.drawXmasCard(c, rTrend, XmasTheme.COL_GOLD, false, 0, pFill, pStroke);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(8.5f);
        pText.setColor(XmasTheme.COL_GOLD);
        c.drawText("❄ " + AppLocale.s(AppLocale.K_LIVE_CURVE) + " // 60S", rTrend.left + 14f, rTrend.top + 14f, pText);

        float plotL = rTrend.left + 14f, plotR = rTrend.right - 12f;
        float plotT = rTrend.top + 20f, plotB = rTrend.bottom - 10f;
        float plotW = Math.max(10f, plotR - plotL), plotH = Math.max(10f, plotB - plotT);
        pDash.setColor(Color.argb(95, 255, 209, 102));
        c.drawLine(plotL, plotB - 0.5f * plotH, plotR, plotB - 0.5f * plotH, pDash);

        if (fuelHistCount >= 2) {
            linePath.reset();
            float stepX = plotW / 59f;
            float startX = plotR - (fuelHistCount - 1) * stepX;
            float lastX = startX, lastY = plotB;
            for (int i = 0; i < fuelHistCount; i++) {
                float x = startX + i * stepX;
                float y = plotB - AppLocale.fuelBarFraction(fuelHist[i]) * plotH;
                if (i == 0) linePath.moveTo(x, y);
                else linePath.lineTo(x, y);
                lastX = x;
                lastY = y;
            }
            pStroke.setShader(null);
            pStroke.setColor(XmasTheme.COL_GOLD);
            pStroke.setStrokeWidth(2.2f);
            c.drawPath(linePath, pStroke);
            pFill.setShader(null);
            pFill.setColor(XmasTheme.COL_RED_BRIGHT);
            c.drawCircle(lastX, lastY, 4.2f, pFill);
        }

        // Bund: 4 kort
        float botY = trendY + trendH + gap;
        float cw = (w - padX * 2f - gap * 3f) / 4f;
        RectF rTrip = new RectF(padX, botY, padX + cw, botY + botH);
        RectF rLit = new RectF(padX + (cw + gap), botY, padX + (cw + gap) + cw, botY + botH);
        RectF rFlow = new RectF(padX + (cw + gap) * 2f, botY, padX + (cw + gap) * 2f + cw, botY + botH);
        RectF rFourth = new RectF(padX + (cw + gap) * 3f, botY, padX + (cw + gap) * 3f + cw, botY + botH);

        if (internalCanMode) {
            resetRect.setEmpty();
            drawXmasFuelMetric(c, rTrip, AppLocale.s(AppLocale.K_TRIP_A), fmtTrip(), dUnit, XmasTheme.COL_GOLD, Math.min(1f, tripAKm / 500f));
            int rngCol = (rangeKm >= 0 && rangeKm < 100) ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_GREEN;
            drawXmasFuelMetric(c, rLit, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit, rngCol, rangeKm >= 0 ? Math.min(1f, rangeKm / 750f) : 0f);
            drawXmasFuelMetric(c, rFlow, AppLocale.s(AppLocale.K_THIS_DRIVE), fmtDrive(), AppLocale.fuelUnit(), XmasTheme.COL_ICE, AppLocale.fuelBarFraction(driveAvgKml));
            drawXmasFuelMetric(c, rFourth, AppLocale.s(AppLocale.K_PREV_DRIVE), fmtPrev(), AppLocale.fuelUnit(), XmasTheme.COL_GOLD, AppLocale.fuelBarFraction(prevAvgKml));
            return;
        }
        resetRect.set(rFourth);

        String odoSub = (odoKm > 0L) ? ("ODO " + fmtOdo()) : AppLocale.s(AppLocale.K_TRIP_A);
        drawXmasFuelMetric(c, rTrip, odoSub, fmtTrip(), dUnit, XmasTheme.COL_GOLD, Math.min(1f, tripAKm / 500f));
        if (rangeKm >= 0) {
            int rngCol = (rangeKm < 100) ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_GREEN;
            drawXmasFuelMetric(c, rLit, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit, rngCol, Math.min(1f, rangeKm / 750f));
        } else {
            drawXmasFuelMetric(c, rLit, AppLocale.s(AppLocale.K_USED), String.format("%.2f", tripLiters), "L", XmasTheme.COL_GREEN, Math.min(1f, tripLiters / 40f));
        }
        drawXmasFuelMetric(c, rFlow, AppLocale.s(AppLocale.K_FLOW), hasData ? String.format("%.1f", fuelLph) : "---", "L/h",
                (fuelLph > 12f) ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_ICE, hasData ? Math.min(1f, dispLph / 20f) : 0f);

        pFill.setShader(null);
        pFill.setColor(pressedTarget == 1 ? XmasTheme.COL_GOLD : XmasTheme.COL_RED);
        c.drawRoundRect(resetRect, 11f, 11f, pFill);
        pStroke.setColor(XmasTheme.COL_GOLD);
        pStroke.setStrokeWidth(1.8f);
        c.drawRoundRect(resetRect, 11f, 11f, pStroke);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setTextSize(11.5f);
        pText.setColor(pressedTarget == 1 ? 0xFF000000 : XmasTheme.COL_SNOW);
        c.drawText(AppLocale.s(AppLocale.K_RESET_TRIP), resetRect.centerX(), resetRect.top + 34f, pText);
        pText.setTextSize(8.5f);
        pText.setColor(pressedTarget == 1 ? 0xFF000000 : XmasTheme.COL_GOLD);
        c.drawText(AppLocale.s(AppLocale.K_TAP_RESET), resetRect.centerX(), resetRect.top + 52f, pText);
    }

    private void drawXmasFuelMetric(Canvas c, RectF r, String label, String val, String unit, int barCol, float frac) {
        XmasTheme.drawXmasCard(c, r, barCol, false, 0, pFill, pStroke);
        float x0 = r.left + 12f, x1 = r.right - 8f;
        pText.setTypeface(XmasTheme.TF_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(8.5f);
        pText.setColor(XmasTheme.COL_GOLD);
        c.drawText(label, x0, r.top + 15f, pText);
        pText.setTextSize(21f);
        pText.setColor(XmasTheme.COL_SNOW);
        c.drawText(val, x0, r.top + 43f, pText);
        pText.setTextAlign(Paint.Align.RIGHT);
        pText.setTextSize(9.5f);
        pText.setColor(XmasTheme.COL_MUTED);
        c.drawText(unit, x1, r.top + 42f, pText);
        XmasTheme.drawFestiveBar(c, x0, r.bottom - 14f, x1 - x0, 6.0f, frac, 10, false, barCol, pFill);
    }

    // =========================================================================
    // STAR TREK LCARS FORBRUGS-KONSOL (lcars)
    // =========================================================================

    private void drawLcarsFuel(Canvas c, float w, float h) {
        boolean moving = speedKmh >= 2f;
        int instCol = !hasData || !moving ? LcarsTheme.COL_GOLD
                : (instKml >= 18f ? LcarsTheme.COL_GREEN : (instKml < 10f ? LcarsTheme.COL_RED : LcarsTheme.COL_ORANGE));
        int avgCol = !"---".equals(avgStr)
                ? (avgKml >= 18f ? LcarsTheme.COL_GREEN : (avgKml < 10f ? LcarsTheme.COL_ORANGE : LcarsTheme.COL_GOLD))
                : LcarsTheme.COL_LAVENDER;

        LcarsTheme.drawPageFrame(c, w, h, AppLocale.s(AppLocale.K_TAB_FUEL) + " // " + AppLocale.fuelUnitUpper(),
                internalCanMode ? "B-CAN TELEMETRI" : "MAF TELEMETRI", false, pFill, pText);

        float padL = 22f, padR = 22f, padTop = 24f, padBot = 26f, gap = 8f;
        float topH = 148f;
        float botH = 74f;
        float trendH = Math.max(72f, h - padTop - padBot - topH - botH - gap * 2f);
        float halfW = (w - padL - padR - gap) * 0.5f;

        // Række 1: 2 LCARS Hero-kort (AKTUEL + GENNEMSNIT)
        RectF rInst = new RectF(padL, padTop, padL + halfW, padTop + topH);
        RectF rAvg = new RectF(padL + halfW + gap, padTop, padL + halfW * 2f + gap, padTop + topH);
        String dInst = fmtInst();
        String dAvg = fmtAvg();
        String dUnit = AppLocale.distUnitUpper();
        String fUnit = AppLocale.fuelUnitUpper();

        // Venstre kort: AKTUEL
        LcarsTheme.drawLcarsCard(c, rInst, LcarsTheme.COL_ORANGE, false, 0, pFill, pStroke);
        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(9.5f);
        pText.setColor(LcarsTheme.COL_ORANGE);
        c.drawText(AppLocale.s(AppLocale.K_INSTANT) + " // " + fUnit, rInst.left + 16f, rInst.top + 18f, pText);

        pText.setTextSize(42f);
        pText.setColor(instCol);
        c.drawText(dInst, rInst.left + 16f, rInst.top + 70f, pText);

        pText.setTextSize(11f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(ecoBadgeText(moving), rInst.left + 16f, rInst.top + 92f, pText);

        // Segmentbar
        float instFrac = hasData ? AppLocale.fuelBarFraction(dispInst) : 0f;
        LcarsTheme.drawSegmentedBar(c, rInst.left + 16f, rInst.bottom - 34f, rInst.width() - 28f, 16f, instFrac, 20, 1.1f, instCol, pFill);

        pText.setTextSize(8.5f);
        pText.setColor(LcarsTheme.COL_MUTED);
        c.drawText("0", rInst.left + 16f, rInst.bottom - 7f, pText);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText(String.format("%.0f %s", AppLocale.fuelMidRef(), fUnit), rInst.left + 16f + (rInst.width() - 28f) * 0.5f, rInst.bottom - 7f, pText);
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText(String.format("%.0f+", AppLocale.fuelScaleMax()), rInst.right - 12f, rInst.bottom - 7f, pText);

        // Højre kort: GENNEMSNIT + klikbar KORR-pille
        LcarsTheme.drawLcarsCard(c, rAvg, LcarsTheme.COL_LAVENDER, false, 0, pFill, pStroke);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(9.5f);
        pText.setColor(LcarsTheme.COL_LAVENDER);
        c.drawText(AppLocale.s(AppLocale.K_AVG) + " // " + fUnit, rAvg.left + 16f, rAvg.top + 18f, pText);

        if (internalCanMode) {
            corrRect.setEmpty();
        } else {
            corrRect.set(rAvg.right - 98f, rAvg.top + 7f, rAvg.right - 10f, rAvg.top + 29f);
            int corrCol = (pressedTarget == 2) ? LcarsTheme.COL_CYAN : LcarsTheme.COL_GOLD;
            LcarsTheme.drawPill(c, corrRect.left, corrRect.top, corrRect.right, corrRect.bottom,
                    corrCol, String.format("%s %+.0f%%", AppLocale.s(AppLocale.K_CORR), correctionPct), LcarsTheme.COL_BG, 9.0f,
                    false, true, true, pFill, pText);
        }

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(42f);
        pText.setColor(avgCol);
        c.drawText(dAvg, rAvg.left + 16f, rAvg.top + 70f, pText);

        pText.setTextSize(11f);
        pText.setColor(LcarsTheme.COL_TEXT);
        c.drawText(buildAvgSubtitle(!"---".equals(dAvg)
                ? AppLocale.s(AppLocale.K_TRIP_A)
                : AppLocale.s(AppLocale.K_DRIVE_CALC)), rAvg.left + 16f, rAvg.top + 92f, pText);

        float avgFrac = !"---".equals(dAvg) ? AppLocale.fuelBarFraction(dispAvg) : 0f;
        LcarsTheme.drawSegmentedBar(c, rAvg.left + 16f, rAvg.bottom - 34f, rAvg.width() - 28f, 16f, avgFrac, 20, 1.1f, avgCol, pFill);

        // Række 2: Live 60s LCARS forbrugskurve
        float trendY = padTop + topH + gap;
        RectF rTrend = new RectF(padL, trendY, w - padR, trendY + trendH);
        LcarsTheme.drawLcarsCard(c, rTrend, LcarsTheme.COL_CYAN, false, 0, pFill, pStroke);

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(8.5f);
        pText.setColor(LcarsTheme.COL_CYAN);
        c.drawText(AppLocale.s(AppLocale.K_LIVE_CURVE) + " // 60S", rTrend.left + 16f, rTrend.top + 14f, pText);

        float plotL = rTrend.left + 16f;
        float plotR = rTrend.right - 12f;
        float plotT = rTrend.top + 20f;
        float plotB = rTrend.bottom - 10f;
        float plotW = Math.max(10f, plotR - plotL);
        float plotH = Math.max(10f, plotB - plotT);

        float refY = plotB - 0.5f * plotH;
        pDash.setColor(Color.argb(95, 255, 204, 102));
        c.drawLine(plotL, refY, plotR, refY, pDash);

        if (fuelHistCount >= 2) {
            linePath.reset();
            float stepX = plotW / 59f;
            float startX = plotR - (fuelHistCount - 1) * stepX;
            float lastX = startX, lastY = plotB;
            for (int i = 0; i < fuelHistCount; i++) {
                float x = startX + i * stepX;
                float y = plotB - AppLocale.fuelBarFraction(fuelHist[i]) * plotH;
                if (i == 0) linePath.moveTo(x, y);
                else linePath.lineTo(x, y);
                lastX = x;
                lastY = y;
            }
            pStroke.setShader(null);
            pStroke.setColor(LcarsTheme.COL_CYAN);
            pStroke.setStrokeWidth(2.2f);
            c.drawPath(linePath, pStroke);

            pFill.setShader(null);
            pFill.setColor(LcarsTheme.COL_GOLD);
            c.drawCircle(lastX, lastY, 4.0f, pFill);
        }

        // Række 3: 4 LCARS bundkort
        float botY = trendY + trendH + gap;
        float cw = (w - padL - padR - gap * 3f) / 4f;
        RectF rTrip = new RectF(padL, botY, padL + cw, botY + botH);
        RectF rLiters = new RectF(padL + (cw + gap), botY, padL + (cw + gap) + cw, botY + botH);
        RectF rFlow = new RectF(padL + (cw + gap) * 2f, botY, padL + (cw + gap) * 2f + cw, botY + botH);
        RectF rFourth = new RectF(padL + (cw + gap) * 3f, botY, padL + (cw + gap) * 3f + cw, botY + botH);

        if (internalCanMode) {
            resetRect.setEmpty();
            drawLcarsFuelMetric(c, rTrip, AppLocale.s(AppLocale.K_TRIP_A), fmtTrip(), dUnit, LcarsTheme.COL_GOLD, Math.min(1f, tripAKm / 500f));
            int rngCol = (rangeKm >= 0 && rangeKm < 100) ? LcarsTheme.COL_RED : LcarsTheme.COL_CYAN;
            drawLcarsFuelMetric(c, rLiters, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit, rngCol, rangeKm >= 0 ? Math.min(1f, rangeKm / 750f) : 0f);
            drawLcarsFuelMetric(c, rFlow, AppLocale.s(AppLocale.K_THIS_DRIVE), fmtDrive(), AppLocale.fuelUnit(), LcarsTheme.COL_ORANGE, AppLocale.fuelBarFraction(driveAvgKml));
            drawLcarsFuelMetric(c, rFourth, AppLocale.s(AppLocale.K_PREV_DRIVE), fmtPrev(), AppLocale.fuelUnit(), LcarsTheme.COL_LAVENDER, AppLocale.fuelBarFraction(prevAvgKml));
            return;
        }
        resetRect.set(rFourth);

        String odoSub = (odoKm > 0L) ? ("ODO " + fmtOdo()) : AppLocale.s(AppLocale.K_TRIP_A);
        drawLcarsFuelMetric(c, rTrip, odoSub, fmtTrip(), dUnit, LcarsTheme.COL_GOLD, Math.min(1f, tripAKm / 500f));
        if (rangeKm >= 0) {
            int rngCol = (rangeKm < 100) ? LcarsTheme.COL_RED : LcarsTheme.COL_CYAN;
            drawLcarsFuelMetric(c, rLiters, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit, rngCol, Math.min(1f, rangeKm / 750f));
        } else {
            drawLcarsFuelMetric(c, rLiters, AppLocale.s(AppLocale.K_USED), String.format("%.2f", tripLiters), "L", LcarsTheme.COL_LAVENDER, Math.min(1f, tripLiters / 40f));
        }
        drawLcarsFuelMetric(c, rFlow, AppLocale.s(AppLocale.K_FLOW), hasData ? String.format("%.1f", fuelLph) : "---", "L/h",
                (fuelLph > 12f) ? LcarsTheme.COL_RED : LcarsTheme.COL_ORANGE, hasData ? Math.min(1f, dispLph / 20f) : 0f);

        int rstCol = (pressedTarget == 1) ? LcarsTheme.COL_CYAN : LcarsTheme.COL_RUST;
        LcarsTheme.drawPill(c, resetRect.left, resetRect.top, resetRect.right, resetRect.bottom,
                rstCol, null, 0, 0f, false, true, true, pFill, null);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setTextSize(11.5f);
        pText.setColor(pressedTarget == 1 ? LcarsTheme.COL_BG : LcarsTheme.COL_WHITE);
        c.drawText(AppLocale.s(AppLocale.K_RESET_TRIP), resetRect.centerX(), resetRect.top + 34f, pText);
        pText.setTextSize(8.5f);
        pText.setColor(pressedTarget == 1 ? LcarsTheme.COL_BG : LcarsTheme.COL_GOLD);
        c.drawText(AppLocale.s(AppLocale.K_TAP_RESET), resetRect.centerX(), resetRect.top + 52f, pText);
    }

    private void drawLcarsFuelMetric(Canvas c, RectF r, String label, String val, String unit, int barCol, float frac) {
        LcarsTheme.drawLcarsCard(c, r, barCol, false, 0, pFill, pStroke);
        float x0 = r.left + 15f;
        float x1 = r.right - 8f;
        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(8.5f);
        pText.setColor(barCol);
        c.drawText(label, x0, r.top + 15f, pText);

        pText.setTextSize(22f);
        pText.setColor(LcarsTheme.COL_WHITE);
        c.drawText(val, x0, r.top + 44f, pText);

        pText.setTextAlign(Paint.Align.RIGHT);
        pText.setTextSize(9.5f);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(unit, x1, r.top + 43f, pText);

        LcarsTheme.drawSegmentedBar(c, x0, r.bottom - 14f, x1 - x0, 6.5f, frac, 10, 1.1f, barCol, pFill);
    }

    // =========================================================================
    // KOENIGSEGG SMARTCENTER + PAGANI CNC EFFEKTIVITETS-KONSOL (black_solid)
    // =========================================================================

    private void drawHypercarFuel(Canvas c, float w, float h) {
        boolean moving = speedKmh >= 2f;
        int instCol = ecoColor(instKml, moving);
        int avgCol = ecoColor(avgKml, !"---".equals(avgStr));

        PaganiTheme.drawForgedCarbonBg(c, w, h, false, instCol, pFill, pStroke);

        float padX = 12f, padTop = 10f, padBot = 10f, gap = 10f;
        float botH = 92f;
        float topH = Math.max(250f, h - padTop - padBot - botH - gap);

        float leftW = 326f;
        float rightW = w - padX * 2f - leftW - gap;

        RectF rDial = new RectF(padX, padTop, padX + leftW, padTop + topH);
        RectF rScope = new RectF(padX + leftW + gap, padTop, padX + leftW + gap + rightW, padTop + topH);

        // 1) Venstre modul: Pagani CNC-fræset 270° effektivitets-kronometer (0..30 km/L)
        drawHcFuelChrono(c, rDial, instCol, moving);

        // 2) Højre modul: Koenigsegg SmartCenter gennemsnit + live effektivitets-oscilloskop
        drawHcFuelScope(c, rScope, instCol, avgCol);

        // 3) Bund-dock: 4 affasede CNC titanium-kulfiber telemetrikort
        float botY = padTop + topH + gap;
        float cw = (w - padX * 2f - gap * 3f) / 4f;
        RectF rTrip = new RectF(padX, botY, padX + cw, botY + botH);
        RectF rLiters = new RectF(padX + (cw + gap), botY, padX + (cw + gap) + cw, botY + botH);
        RectF rFlow = new RectF(padX + (cw + gap) * 2f, botY, padX + (cw + gap) * 2f + cw, botY + botH);
        RectF rFourth = new RectF(padX + (cw + gap) * 3f, botY, padX + (cw + gap) * 3f + cw, botY + botH);

        String dUnit = AppLocale.distUnit();
        String fUnit = AppLocale.fuelUnit();
        if (internalCanMode) {
            resetRect.setEmpty();
            drawHcBottomCard(c, rTrip, AppLocale.s(AppLocale.K_TRIP_A), fmtTrip(), dUnit,
                    Math.min(1f, tripAKm / 500f), 0xFFEEF4FA, 1.1f, "B-CAN");
            int rngCol = (rangeKm >= 0 && rangeKm < 100) ? PaganiTheme.COL_CRIMSON : PaganiTheme.COL_EMERALD;
            drawHcBottomCard(c, rLiters, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit,
                    rangeKm >= 0 ? Math.min(1f, rangeKm / 750f) : 0f, rngCol, 1.1f, "");
            drawHcBottomCard(c, rFlow, AppLocale.s(AppLocale.K_THIS_DRIVE), fmtDrive(), fUnit,
                    AppLocale.fuelBarFraction(driveAvgKml), 0xFFEEF4FA, 1.1f, "");
            drawHcBottomCard(c, rFourth, AppLocale.s(AppLocale.K_PREV_DRIVE), fmtPrev(), fUnit,
                    AppLocale.fuelBarFraction(prevAvgKml), PaganiTheme.COL_EMERALD, 1.1f, "");
            return;
        }
        resetRect.set(rFourth);

        String odoBadge = (odoKm > 0L) ? ("ODO " + fmtOdo()) : "";
        drawHcBottomCard(c, rTrip, AppLocale.s(AppLocale.K_TRIP_A), fmtTrip(), dUnit,
                Math.min(1f, tripAKm / 500f), 0xFFEEF4FA, 1.1f, odoBadge);
        if (rangeKm >= 0) {
            int rngCol = (rangeKm < 100) ? PaganiTheme.COL_CRIMSON : PaganiTheme.COL_EMERALD;
            String litBadge = String.format("%.1f L", tripLiters);
            drawHcBottomCard(c, rLiters, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit,
                    Math.min(1f, rangeKm / 750f), rngCol, 1.1f, litBadge);
        } else {
            drawHcBottomCard(c, rLiters, AppLocale.s(AppLocale.K_USED), String.format("%.2f", tripLiters), "L",
                    Math.min(1f, tripLiters / 40f), PaganiTheme.COL_EMERALD, 0.88f, "");
        }
        String flowStr = hasData ? String.format("%.1f", fuelLph) : "---";
        int flowCol = (fuelLph > 12f) ? PaganiTheme.COL_AMBER : 0xFFEEF4FA;
        drawHcBottomCard(c, rFlow, AppLocale.s(AppLocale.K_FLOW), flowStr, "L/h",
                hasData ? Math.min(1f, dispLph / 20f) : 0f, flowCol, 0.72f, "");
        drawHcResetCard(c, resetRect);
    }

    private void drawHcFuelChrono(Canvas c, RectF r, int instCol, boolean moving) {
        PaganiTheme.drawPaganiPlate(c, r, false, 0, true, pFill, pStroke);

        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextSize(9.5f);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setColor(0xFF92A0B2);
        c.drawText(AppLocale.s(AppLocale.K_INSTANT) + " · " + AppLocale.fuelUnitUpper(), r.centerX(), r.top + 19f, pText);

        float cx = r.centerX();
        float radius = Math.min(r.width() * 0.32f, r.height() * 0.345f);
        float cy = r.top + 34f + radius + 4f;

        PaganiTheme.drawMachinedBezel(c, cx, cy, radius, pFill, pStroke);

        // Blød stemningsglød bag uret
        setFillShader(new RadialGradient(
                cx, cy, Math.max(1f, radius * 1.15f),
                Color.argb(hasData ? 26 : 10, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                Color.argb(0, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, radius * 1.05f, pFill);
        pFill.setShader(null);

        float startDeg = 135f;
        float sweepDeg = 270f;
        float arcR = radius - 6f;
        tmpRect.set(cx - arcR, cy - arcR, cx + arcR, cy + arcR);

        // 30 præcisions-urstreger + skala-tal tilpasset aktiv forbrugsenhed
        float scMax = AppLocale.fuelScaleMax();
        pText.setTextSize(10f);
        pStroke.setShader(null);
        pStroke.setStrokeCap(Paint.Cap.BUTT);
        for (int t = 0; t <= 30; t++) {
            float frac = t / 30f;
            double ang = Math.toRadians(startDeg + frac * sweepDeg);
            float ca = (float) Math.cos(ang);
            float sa = (float) Math.sin(ang);
            boolean major = (t % 5 == 0);
            float rOut = radius - 0.5f;
            float rIn = radius - (major ? 11.5f : 6.0f);
            boolean isL100 = AppLocale.FUEL_L100.equals(AppLocale.getEffectiveFuelUnit());
            boolean ecoTick = isL100 ? (t <= 9) : (t >= 18);
            boolean badTick = isL100 ? (t >= 18) : (t <= 8);
            if (ecoTick) {
                pStroke.setColor(Color.argb(major ? 235 : 120, 58, 212, 159));
            } else if (badTick) {
                pStroke.setColor(Color.argb(major ? 210 : 95, 245, 166, 35));
            } else {
                pStroke.setColor(Color.argb(major ? 225 : 95, 232, 238, 246));
            }
            pStroke.setStrokeWidth(major ? 1.8f : 0.9f);
            c.drawLine(cx + ca * rIn, cy + sa * rIn, cx + ca * rOut, cy + sa * rOut, pStroke);

            if (major) {
                float rLbl = radius - 22f;
                int lblVal = Math.round((t / 30f) * scMax);
                pText.setColor(ecoTick ? 0xFF52E6B2 : 0xFFDCE4EE);
                c.drawText(Integer.toString(lblVal), cx + ca * rLbl, cy + sa * rLbl + 3.5f, pText);
            }
        }
        pStroke.setStrokeCap(Paint.Cap.ROUND);

        // Diskret spor + Eco-zone bue
        pStroke.setColor(Color.argb(34, 168, 182, 198));
        pStroke.setStrokeWidth(3.4f);
        c.drawArc(tmpRect, startDeg, sweepDeg, false, pStroke);

        pStroke.setColor(Color.argb(105, 58, 212, 159));
        pStroke.setStrokeWidth(3.6f);
        if (AppLocale.FUEL_L100.equals(AppLocale.getEffectiveFuelUnit())) {
            c.drawArc(tmpRect, startDeg, (9f / 30f) * sweepDeg, false, pStroke);
        } else {
            c.drawArc(tmpRect, startDeg + (18f / 30f) * sweepDeg, (12f / 30f) * sweepDeg, false, pStroke);
        }

        // Aktiv lysbue + ægte CNC skelet-viser
        String dInst = fmtInst();
        float frac = (hasData && !"---".equals(dInst)) ? AppLocale.fuelBarFraction(dispInst) : 0f;
        if (frac > 0.005f) {
            float span = sweepDeg * frac;
            pStroke.setColor(Color.argb(64, Color.red(instCol), Color.green(instCol), Color.blue(instCol)));
            pStroke.setStrokeWidth(7.5f);
            c.drawArc(tmpRect, startDeg, span, false, pStroke);

            pStroke.setColor(instCol);
            pStroke.setStrokeWidth(2.8f);
            c.drawArc(tmpRect, startDeg, span, false, pStroke);
        }

        PaganiTheme.drawHypercarNeedle(c, cx, cy, radius - 5f, startDeg + frac * sweepDeg,
                instCol, 8.5f, pFill, pStroke);

        // Fordybet digital tæller-boks i bundsektoren
        float boxW = 84f, boxH = 39f;
        tmpRect.set(cx - boxW * 0.5f, cy + radius * 0.37f, cx + boxW * 0.5f, cy + radius * 0.37f + boxH);
        setFillShader(new LinearGradient(
                tmpRect.left, tmpRect.top, tmpRect.left, tmpRect.bottom,
                Color.argb(245, 8, 10, 14), Color.argb(248, 18, 22, 28), Shader.TileMode.CLAMP));
        c.drawRoundRect(tmpRect, 4f, 4f, pFill);
        pFill.setShader(null);
        pStroke.setColor(Color.argb(115, 188, 200, 214));
        pStroke.setStrokeWidth(1.0f);
        c.drawRoundRect(tmpRect, 4f, 4f, pStroke);

        pText.setTextSize(21f);
        pText.setColor(0xFFFFFFFF);
        c.drawText(dInst, cx, tmpRect.top + 22f, pText);

        pText.setTextSize(8f);
        pText.setColor(0xFF8E9BAC);
        c.drawText(AppLocale.fuelUnitUpper(), cx, tmpRect.bottom - 4.5f, pText);

        // Status-pill nederst i kronometer-pladen
        String ecoBadge = ecoBadgeText(moving);

        float pillW = 156f, pillH = 22f;
        tmpRect.set(cx - pillW * 0.5f, r.bottom - 32f, cx + pillW * 0.5f, r.bottom - 32f + pillH);
        pFill.setColor(Color.argb(26, Color.red(instCol), Color.green(instCol), Color.blue(instCol)));
        c.drawRoundRect(tmpRect, 4f, 4f, pFill);
        pStroke.setColor(Color.argb(130, Color.red(instCol), Color.green(instCol), Color.blue(instCol)));
        pStroke.setStrokeWidth(1.0f);
        c.drawRoundRect(tmpRect, 4f, 4f, pStroke);

        pText.setTextSize(9.5f);
        pText.setColor(instCol);
        c.drawText(ecoBadge, cx, tmpRect.centerY() + 3.5f, pText);
    }

    private void drawHcFuelScope(Canvas c, RectF r, int instCol, int avgCol) {
        PaganiTheme.drawPaganiPlate(c, r, false, 0, false, pFill, pStroke);
        float padL = 16f, padR = 16f;
        float innerW = r.width() - padL - padR;

        // Øverste KPI-sektion: GENNEMSNIT + klikbar KORR-knap + segment-bar
        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(9.5f);
        pText.setColor(0xFF8E9BAC);
        c.drawText(AppLocale.s(AppLocale.K_AVG) + " · " + AppLocale.s(AppLocale.K_TRIP_A), r.left + padL, r.top + 20f, pText);

        // Klikbar CNC KORR-knap (kun i ESP32/MAF-tilstand)
        if (internalCanMode) {
            corrRect.setEmpty();
        } else {
            corrRect.set(r.right - padR - 92f, r.top + 10f, r.right - padR, r.top + 34f);
            boolean ch = (pressedTarget == 2);
            setFillShader(new LinearGradient(
                    corrRect.left, corrRect.top, corrRect.left, corrRect.bottom,
                    ch ? Color.argb(240, 42, 49, 58) : Color.argb(225, 24, 29, 36),
                    ch ? Color.argb(248, 20, 24, 30) : Color.argb(240, 11, 14, 18),
                    Shader.TileMode.CLAMP));
            c.drawRoundRect(corrRect, 4f, 4f, pFill);
            pFill.setShader(null);
            pStroke.setColor(ch ? 0xFFFFFFFF : Color.argb(115, 186, 198, 214));
            pStroke.setStrokeWidth(1.0f);
            c.drawRoundRect(corrRect, 4f, 4f, pStroke);

            pText.setTextSize(9.5f);
            pText.setTextAlign(Paint.Align.CENTER);
            pText.setColor(ch ? 0xFFFFFFFF : 0xFFDCE4EE);
            c.drawText(String.format("%s %+.0f%%", AppLocale.s(AppLocale.K_CORR), correctionPct), corrRect.centerX(), corrRect.centerY() + 3.5f, pText);
        }

        // Stort krystalklart gennemsnitstal
        String dAvg = fmtAvg();
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(36f);
        pText.setColor(0xFFFFFFFF);
        float baseY = r.top + 59f;
        c.drawText(dAvg, r.left + padL, baseY, pText);
        float vw = pText.measureText(dAvg);

        pText.setTextSize(12f);
        pText.setColor(0xFF92A0B2);
        c.drawText(AppLocale.fuelUnit(), r.left + padL + vw + 6f, baseY - 2f, pText);

        if (hasData && !"---".equals(dAvg) && speedKmh >= 2f) {
            double dCur = AppLocale.convertFuelFromKmL(instKml);
            double dAv = AppLocale.convertFuelFromKmL(avgKml);
            float delta = (float) (dCur - dAv);
            boolean better = AppLocale.FUEL_L100.equals(AppLocale.getEffectiveFuelUnit()) ? (delta <= 0f) : (delta >= 0f);
            int dCol = better ? PaganiTheme.COL_EMERALD : PaganiTheme.COL_AMBER;
            pText.setTextSize(10.5f);
            pText.setColor(dCol);
            c.drawText(String.format("%+.1f vs %s", delta, AppLocale.s(AppLocale.K_AVG_LBL)), r.left + padL + vw + 54f, baseY - 2.5f, pText);
        }

        // 28-segments effektivitets-bar
        float avgFrac = (!"---".equals(dAvg)) ? AppLocale.fuelBarFraction(dispAvg) : 0f;
        PaganiTheme.drawSegmentedBar(c, r.left + padL, r.top + 72f, innerW, 5.5f, avgFrac, 28, 1.1f, avgCol, pFill);

        // Børstet aluminium skillelinje + OneDrive B-CAN denne/forrige tur info
        if (prevAvgKml > 0.1f || driveAvgKml > 0.1f) {
            pText.setTextSize(8.5f);
            pText.setTextAlign(Paint.Align.RIGHT);
            pText.setColor(0xFF9FB0C4);
            c.drawText(buildAvgSubtitle(""), r.right - padR, r.top + 66f, pText);
        }
        float divY = r.top + 86f;
        setStrokeShader(new LinearGradient(
                r.left + padL, divY, r.right - padR, divY,
                new int[] { Color.argb(20, 200, 212, 226), Color.argb(110, 218, 228, 240), Color.argb(20, 200, 212, 226) },
                new float[] { 0f, 0.5f, 1f },
                Shader.TileMode.CLAMP));
        pStroke.setStrokeWidth(1.0f);
        c.drawLine(r.left + padL, divY, r.right - padR, divY, pStroke);
        pStroke.setShader(null);

        // Hovedområde: Live Effektivitets-Oscilloskop
        float scMax = AppLocale.fuelScaleMax();
        pText.setTextSize(9.5f);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(0xFF8E9BAC);
        c.drawText(AppLocale.s(AppLocale.K_LIVE_CURVE), r.left + padL, divY + 18f, pText);

        pText.setTextAlign(Paint.Align.RIGHT);
        pText.setColor(0xFF6E7C8E);
        c.drawText(String.format("60S · 0–%.0f", scMax), r.right - padR, divY + 18f, pText);

        float plotL = r.left + padL + 22f;
        float plotR = r.right - padR;
        float plotT = divY + 28f;
        float plotB = r.bottom - 14f;
        float plotW = Math.max(10f, plotR - plotL);
        float plotH = Math.max(10f, plotB - plotT);

        // Teknisk gitter + skala-tal
        pText.setTextSize(8.5f);
        pText.setTextAlign(Paint.Align.RIGHT);
        for (int gi = 0; gi <= 3; gi++) {
            float refFrac = gi / 3f;
            float ry = plotB - refFrac * plotH;
            if (gi == 0) {
                pStroke.setColor(Color.argb(38, 175, 190, 208));
                pStroke.setStrokeWidth(1.0f);
                c.drawLine(plotL, ry, plotR, ry, pStroke);
            } else {
                pDash.setColor(Color.argb(gi == 3 ? 38 : 24, 175, 190, 208));
                c.drawLine(plotL, ry, plotR, ry, pDash);
            }
            pText.setColor(0xFF6E7D90);
            c.drawText(String.format("%.0f", refFrac * scMax), r.left + padL + 16f, ry + 3f, pText);
        }

        pStroke.setColor(Color.argb(18, 175, 190, 208));
        pStroke.setStrokeWidth(1.0f);
        for (int k = 1; k < 6; k++) {
            float vx = plotL + (k / 6f) * plotW;
            c.drawLine(vx, plotT, vx, plotB, pStroke);
        }

        // Stiplet gennemsnits-referencelinje + tag
        if (!"---".equals(dAvg) && avgKml > 0.1f) {
            float ay = plotB - AppLocale.fuelBarFraction(avgKml) * plotH;
            pDash.setColor(Color.argb(135, 58, 212, 159));
            c.drawLine(plotL, ay, plotR, ay, pDash);
            float tagTop = Math.max(plotT, ay - 14f);
            tmpRect.set(plotR - 64f, tagTop, plotR - 2f, tagTop + 13f);
            pFill.setShader(null);
            pFill.setColor(Color.argb(215, 10, 14, 18));
            c.drawRoundRect(tmpRect, 3f, 3f, pFill);
            pText.setTextAlign(Paint.Align.CENTER);
            pText.setColor(PaganiTheme.COL_EMERALD);
            c.drawText(AppLocale.s(AppLocale.K_AVG_LBL) + " " + dAvg, tmpRect.centerX(), tmpRect.centerY() + 3f, pText);
        }

        if (fuelHistCount < 2) {
            pText.setTypeface(PaganiTheme.TF_SANS);
            pText.setTextSize(11f);
            pText.setColor(0xFF6F7E90);
            pText.setTextAlign(Paint.Align.CENTER);
            c.drawText(AppLocale.s(AppLocale.K_WAITING), plotL + plotW * 0.5f, plotT + plotH * 0.55f, pText);
            return;
        }

        float stepX = plotW / 59f;
        float startX = plotR - (fuelHistCount - 1) * stepX;
        float barW = Math.max(2.2f, stepX * 0.56f);

        linePath.reset();
        fillPath.reset();
        float lx = startX, ly = plotB;
        pFill.setShader(null);
        for (int i = 0; i < fuelHistCount; i++) {
            float v = fuelHist[i];
            float px = Math.max(plotL, startX + i * stepX);
            float py = plotB - AppLocale.fuelBarFraction(v) * plotH;

            int bc;
            if (v >= 18f) bc = Color.argb(54, 58, 212, 159);
            else if (v < 10f) bc = Color.argb(52, 245, 166, 35);
            else bc = Color.argb(44, 214, 224, 238);
            pFill.setColor(bc);
            c.drawRect(px - barW * 0.5f, py, px + barW * 0.5f, plotB, pFill);

            if (i == 0) {
                linePath.moveTo(px, py);
                fillPath.moveTo(px, plotB);
                fillPath.lineTo(px, py);
            } else {
                linePath.lineTo(px, py);
                fillPath.lineTo(px, py);
            }
            lx = px;
            ly = py;
        }
        fillPath.lineTo(lx, plotB);
        fillPath.close();

        setFillShader(new LinearGradient(0f, plotT, 0f, plotB,
                Color.argb(42, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                Color.argb(0, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                Shader.TileMode.CLAMP));
        c.drawPath(fillPath, pFill);
        pFill.setShader(null);

        pStroke.setColor(Color.argb(80, Color.red(instCol), Color.green(instCol), Color.blue(instCol)));
        pStroke.setStrokeWidth(4.6f);
        c.drawPath(linePath, pStroke);

        pStroke.setColor(0xFFF6FAFF);
        pStroke.setStrokeWidth(1.9f);
        c.drawPath(linePath, pStroke);

        pFill.setColor(Color.argb(95, Color.red(instCol), Color.green(instCol), Color.blue(instCol)));
        c.drawCircle(lx, ly, 6.0f, pFill);
        pFill.setColor(0xFFFFFFFF);
        c.drawCircle(lx, ly, 2.8f, pFill);
    }

    private void drawHcBottomCard(Canvas c, RectF r, String label, String valStr, String unit,
                                  float frac, int accent, float redFrom, String topRight) {
        PaganiTheme.drawPaganiPlate(c, r, false, 0, false, pFill, pStroke);
        float padL = 12f, padR = 12f;
        float innerW = r.width() - padL - padR;

        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextSize(9f);
        pText.setColor(0xFF8E9BAC);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText(label, r.left + padL, r.top + 19f, pText);

        if (topRight != null && topRight.length() > 0) {
            pText.setTextSize(8.5f);
            pText.setColor(0xFF6C7B8E);
            pText.setTextAlign(Paint.Align.RIGHT);
            c.drawText(topRight, r.right - padR, r.top + 19f, pText);
        }

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(24f);
        pText.setColor(0xFFFFFFFF);
        float baseY = r.top + 54f;
        c.drawText(valStr, r.left + padL, baseY, pText);
        float vw = pText.measureText(valStr);

        pText.setTextSize(11f);
        pText.setColor(0xFF8E9BAC);
        c.drawText(unit, r.left + padL + vw + 5f, baseY - 1f, pText);

        PaganiTheme.drawSegmentedBar(c, r.left + padL, r.bottom - 14f, innerW, 5.0f, frac, 16, redFrom, accent, pFill);
    }

    private void drawHcResetCard(Canvas c, RectF r) {
        boolean pressed = (pressedTarget == 1);
        PaganiTheme.drawPaganiPlate(c, r, pressed, 0, false, pFill, pStroke);

        float cx = r.centerX();
        float cy = r.top + 31f;
        int ic = pressed ? 0xFFFFFFFF : 0xFFD4DEE8;
        pStroke.setShader(null);
        pStroke.setColor(ic);
        pStroke.setStrokeWidth(2.0f);
        float rad = 10.5f;
        tmpRect.set(cx - rad, cy - rad, cx + rad, cy + rad);
        c.drawArc(tmpRect, -40f, -285f, false, pStroke);
        c.drawLine(cx + 8.0f, cy - 6.8f, cx + 12.2f, cy - 3.6f, pStroke);
        c.drawLine(cx + 8.0f, cy - 6.8f, cx + 4.8f, cy - 2.6f, pStroke);

        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextSize(11f);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setColor(pressed ? 0xFFFFFFFF : 0xFFE4ECF4);
        c.drawText(AppLocale.s(AppLocale.K_RESET_TRIP), cx, r.top + 63f, pText);

        pText.setTextSize(8.5f);
        pText.setColor(0xFF8E9BAC);
        c.drawText(AppLocale.s(AppLocale.K_TAP_RESET), cx, r.top + 79f, pText);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth();
        float h = getHeight();
        if (w <= 0f || h <= 0f) return;

        if (lcarsMode) {
            drawLcarsFuel(canvas, w, h);
            return;
        }
        if (xmasMode) {
            drawXmasFuel(canvas, w, h);
            return;
        }
        if (hypercarMode) {
            drawHypercarFuel(canvas, w, h);
            return;
        }

        boolean hc = false;
        boolean moving = speedKmh >= 2f;
        int instCol = ecoColor(instKml, moving);
        int avgCol = ecoColor(avgKml, !"---".equals(avgStr));

        if (hc) {
            PaganiTheme.drawForgedCarbonBg(canvas, w, h, false, instCol, pFill, pStroke);
        } else {
            canvas.drawColor(0xFF02050B);
            setFillShader(new RadialGradient(
                    w * 0.50f, h * 0.26f, Math.max(1f, w * 0.62f),
                    new int[] { Color.argb(70, 14, 34, 68), Color.argb(30, 6, 15, 32), Color.argb(0, 2, 5, 11) },
                    new float[] { 0f, 0.55f, 1f },
                    Shader.TileMode.CLAMP));
            canvas.drawRect(0f, 0f, w, h, pFill);

            setFillShader(new LinearGradient(0f, 0f, 0f, 26f,
                    Color.argb(30, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                    Color.argb(0, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                    Shader.TileMode.CLAMP));
            canvas.drawRect(0f, 0f, w, 26f, pFill);

            setFillShader(new LinearGradient(0f, h, 0f, h - 26f,
                    Color.argb(22, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                    Color.argb(0, Color.red(instCol), Color.green(instCol), Color.blue(instCol)),
                    Shader.TileMode.CLAMP));
            canvas.drawRect(0f, h - 26f, w, h, pFill);
            pFill.setShader(null);
        }

        float padX = 12f, padTop = 10f, padBot = 10f, gap = 8f;
        float heroH = 172f;
        float botH = 84f;
        float trendH = Math.max(76f, h - padTop - padBot - heroH - botH - gap * 2f);

        // Række 1: 2 Hero-ure
        float hw = (w - padX * 2f - gap) * 0.5f;
        RectF rInst = new RectF(padX, padTop, padX + hw, padTop + heroH);
        RectF rAvg = new RectF(padX + hw + gap, padTop, padX + hw * 2f + gap, padTop + heroH);

        String ecoBadge = ecoBadgeText(moving);
        String dInst = fmtInst();
        String dAvg = fmtAvg();
        String dUnit = AppLocale.distUnit();
        String fUnit = AppLocale.fuelUnit();

        String avgBadge = buildAvgSubtitle(!"---".equals(dAvg) ? AppLocale.s(AppLocale.K_TRIP_A) : AppLocale.s(AppLocale.K_DRIVE_CALC));
        drawFuelDial(canvas, rInst, AppLocale.s(AppLocale.K_INSTANT), dInst, dispInst, instCol, ecoBadge, false);
        drawFuelDial(canvas, rAvg, AppLocale.s(AppLocale.K_AVG), dAvg, dispAvg, avgCol, avgBadge, !internalCanMode);
        if (internalCanMode) {
            corrRect.setEmpty();
        }

        // Række 2: Live Forbrugshistorik
        float trendY = padTop + heroH + gap;
        RectF rTrend = new RectF(padX, trendY, w - padX, trendY + trendH);
        drawGlassShell(canvas, rTrend, false, 0, false);
        drawTrendStrip(canvas, rTrend, instCol);

        // Række 3: 4 kort
        float botY = trendY + trendH + gap;
        float cw = (w - padX * 2f - gap * 3f) / 4f;
        RectF rTrip = new RectF(padX, botY, padX + cw, botY + botH);
        RectF rLiters = new RectF(padX + (cw + gap), botY, padX + (cw + gap) + cw, botY + botH);
        RectF rFlow = new RectF(padX + (cw + gap) * 2f, botY, padX + (cw + gap) * 2f + cw, botY + botH);
        RectF rFourth = new RectF(padX + (cw + gap) * 3f, botY, padX + (cw + gap) * 3f + cw, botY + botH);

        int cPrim = hc ? 0xFFE6C687 : 0xFF4AD8FF;
        int cEco = hc ? 0xFF67C898 : 0xFF3CE6B5;
        int cWarn = hc ? 0xFFE8943A : 0xFFFFB74D;
        if (internalCanMode) {
            resetRect.setEmpty();
            drawBottomMetric(canvas, rTrip, AppLocale.s(AppLocale.K_TRIP_A), fmtTrip(), dUnit,
                    Math.min(1f, tripAKm / 500f), cPrim, "B-CAN");
            int rngCol = (rangeKm >= 0 && rangeKm < 100) ? 0xFFFF6B78 : cEco;
            drawBottomMetric(canvas, rLiters, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit,
                    rangeKm >= 0 ? Math.min(1f, rangeKm / 750f) : 0f, rngCol, "");
            drawBottomMetric(canvas, rFlow, AppLocale.s(AppLocale.K_THIS_DRIVE), fmtDrive(), fUnit,
                    AppLocale.fuelBarFraction(driveAvgKml), cPrim, "");
            drawBottomMetric(canvas, rFourth, AppLocale.s(AppLocale.K_PREV_DRIVE), fmtPrev(), fUnit,
                    AppLocale.fuelBarFraction(prevAvgKml), cEco, "");
            return;
        }
        resetRect.set(rFourth);

        String odoBadge = (odoKm > 0L) ? ("ODO " + fmtOdo()) : "";
        drawBottomMetric(canvas, rTrip, AppLocale.s(AppLocale.K_TRIP_A), fmtTrip(), dUnit,
                Math.min(1f, tripAKm / 500f), cPrim, odoBadge);
        if (rangeKm >= 0) {
            int rngCol = (rangeKm < 100) ? 0xFFFF6B78 : cEco;
            drawBottomMetric(canvas, rLiters, AppLocale.s(AppLocale.K_RANGE), fmtRange(), dUnit,
                    Math.min(1f, rangeKm / 750f), rngCol, String.format("%.1f L", tripLiters));
        } else {
            drawBottomMetric(canvas, rLiters, AppLocale.s(AppLocale.K_USED), String.format("%.2f", tripLiters), "L",
                    Math.min(1f, tripLiters / 40f), cEco, "");
        }
        String flowStr = hasData ? String.format("%.1f", fuelLph) : "---";
        int flowCol = (fuelLph > 12f) ? cWarn : cPrim;
        drawBottomMetric(canvas, rFlow, AppLocale.s(AppLocale.K_FLOW), flowStr, "L/h",
                hasData ? Math.min(1f, dispLph / 20f) : 0f, flowCol, "");
        drawResetCard(canvas, resetRect);
    }

    private void drawFuelDial(Canvas c, RectF r, String title, String valStr, float dispVal,
                              int arcCol, String subBadge, boolean showCorrBtn) {
        boolean hc = false;
        drawGlassShell(c, r, false, 0, true);

        float cx = r.centerX();
        float cy = r.top + r.height() * 0.56f;
        float radius = Math.min(r.width() * 0.24f, r.height() * 0.41f);

        setFillShader(new RadialGradient(
                cx, cy, Math.max(1f, radius * 1.45f),
                Color.argb(hasData ? (hc ? 28 : 34) : 12, Color.red(arcCol), Color.green(arcCol), Color.blue(arcCol)),
                Color.argb(0, Color.red(arcCol), Color.green(arcCol), Color.blue(arcCol)),
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, radius * 1.45f, pFill);
        pFill.setShader(null);

        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(10.5f);
        pText.setColor(hc ? 0xFFB9A27C : 0xFF8AA6CE);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText(title, cx, r.top + 18f, pText);

        if (showCorrBtn) {
            corrRect.set(r.right - 88f, r.top + 7f, r.right - 12f, r.top + 27f);
            boolean ch = (pressedTarget == 2);
            if (hc) {
                pFill.setColor(ch ? Color.argb(225, 38, 29, 16) : Color.argb(200, 18, 15, 10));
                c.drawRoundRect(corrRect, 5f, 5f, pFill);
                pStroke.setColor(ch ? 0xFFE6C687 : Color.argb(95, 186, 150, 88));
            } else {
                pFill.setColor(ch ? Color.argb(210, 18, 36, 66) : Color.argb(165, 12, 22, 42));
                c.drawRoundRect(corrRect, 5f, 5f, pFill);
                pStroke.setColor(ch ? 0xFF48D6FF : Color.argb(70, 88, 142, 216));
            }
            pStroke.setStrokeWidth(1.0f);
            c.drawRoundRect(corrRect, 5f, 5f, pStroke);

            pText.setTextSize(9.5f);
            pText.setColor(hc ? (ch ? 0xFFFFF6DE : 0xFFC6AF84) : (ch ? 0xFFE8F5FF : 0xFF86A4CC));
            pText.setTextAlign(Paint.Align.CENTER);
            c.drawText(String.format("%s %+.0f%%", AppLocale.s(AppLocale.K_CORR), correctionPct), corrRect.centerX(), corrRect.centerY() + 3.5f, pText);
        }

        float startDeg = 150f, sweepDeg = 240f;
        tmpRect.set(cx - radius, cy - radius, cx + radius, cy + radius);

        for (int t = 0; t <= 30; t++) {
            float frac = t / 30f;
            double ang = Math.toRadians(startDeg + frac * sweepDeg);
            boolean major = (t % 5 == 0);
            float rOut = radius + 4.8f;
            float rIn = radius + (hc ? (major ? 0.0f : 2.1f) : (major ? 0.8f : 2.3f));
            boolean ecoZ = (frac >= 18f / 30f);
            if (ecoZ) {
                pStroke.setColor(hc ? Color.argb(major ? 160 : 72, 103, 200, 152)
                                    : Color.argb(major ? 145 : 68, 60, 230, 181));
            } else if (hc) {
                pStroke.setColor(Color.argb(major ? 170 : 70, 232, 198, 134));
            } else {
                pStroke.setColor(Color.argb(major ? 115 : 48, 140, 188, 240));
            }
            pStroke.setStrokeWidth(major ? 1.4f : 0.85f);
            c.drawLine(
                    cx + (float) Math.cos(ang) * rIn, cy + (float) Math.sin(ang) * rIn,
                    cx + (float) Math.cos(ang) * rOut, cy + (float) Math.sin(ang) * rOut, pStroke);
        }

        pStroke.setColor(hc ? Color.argb(42, 178, 142, 84) : Color.argb(42, 115, 160, 224));
        pStroke.setStrokeWidth(hc ? 4.6f : 5.2f);
        c.drawArc(tmpRect, startDeg, sweepDeg, false, pStroke);

        pStroke.setColor(hc ? Color.argb(74, 103, 200, 152) : Color.argb(68, 60, 230, 181));
        c.drawArc(tmpRect, startDeg + (18f / 30f) * sweepDeg, (12f / 30f) * sweepDeg, false, pStroke);

        float frac = (hasData && !"---".equals(valStr)) ? AppLocale.fuelBarFraction(dispVal) : 0f;
        if (frac > 0.005f) {
            float span = sweepDeg * frac;
            pStroke.setColor(Color.argb(hc ? 68 : 72, Color.red(arcCol), Color.green(arcCol), Color.blue(arcCol)));
            pStroke.setStrokeWidth(hc ? 9.2f : 10f);
            c.drawArc(tmpRect, startDeg, span, false, pStroke);

            pStroke.setColor(arcCol);
            pStroke.setStrokeWidth(4.6f);
            c.drawArc(tmpRect, startDeg, span, false, pStroke);

            double tipAng = Math.toRadians(startDeg + span);
            pFill.setColor(0xFFF4FDFF);
            c.drawCircle(cx + (float) Math.cos(tipAng) * radius, cy + (float) Math.sin(tipAng) * radius, 3.0f, pFill);
        }

        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(hc ? 33f : 34f);
        pText.setColor(hc ? 0xFFFAF3E3 : 0xFFF5FAFF);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText(valStr, cx, cy + 8f, pText);

        pText.setTextSize(11f);
        pText.setColor(hc ? 0xFFA9926C : 0xFF7492BA);
        c.drawText(AppLocale.fuelUnit(), cx, cy + 25f, pText);

        pText.setTypeface(hc ? PaganiTheme.TF_SERIF : Typeface.SANS_SERIF);
        pText.setTextSize(9.5f);
        pText.setColor(hc ? 0xFF786649 : 0xFF4F6A90);
        c.drawText("0", cx - radius + 5f, cy + radius * 0.72f, pText);
        c.drawText("30", cx + radius - 5f, cy + radius * 0.72f, pText);

        if (subBadge != null && subBadge.length() > 0) {
            pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
            pText.setTextSize(9.5f);
            pText.setColor(arcCol);
            c.drawText(subBadge, cx, r.bottom - 9f, pText);
        }
    }

    private void drawTrendStrip(Canvas c, RectF r, int accent) {
        boolean hc = hypercarMode;
        float padL = 14f, padR = 14f;
        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(hc ? 9.5f : 10f);
        pText.setColor(hc ? 0xFFB09A74 : 0xFF7D99C2);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText(AppLocale.s(AppLocale.K_LIVE_CURVE) + " (" + AppLocale.fuelUnit() + ")", r.left + padL, r.top + 18f, pText);

        if (!"---".equals(avgStr)) {
            pText.setColor(hc ? 0xFFE6C687 : 0xFF60B8DF);
            pText.setTextAlign(Paint.Align.RIGHT);
            c.drawText(AppLocale.s(AppLocale.K_AVG_LBL) + " " + fmtAvg() + " " + AppLocale.fuelUnit(), r.right - padR, r.top + 18f, pText);
        }

        float plotL = r.left + padL;
        float plotR = r.right - padR;
        float plotT = r.top + 26f;
        float plotB = r.bottom - 10f;
        float plotW = Math.max(10f, plotR - plotL);
        float plotH = Math.max(10f, plotB - plotT);

        // Reference-gitter (10 og 20 km/L)
        pDash.setColor(hc ? Color.argb(38, 186, 152, 92) : Color.argb(36, 80, 130, 200));
        for (float refV : new float[] { 10f, 20f }) {
            float ry = plotB - (refV / 30f) * plotH;
            c.drawLine(plotL, ry, plotR, ry, pDash);
        }
        if (!"---".equals(avgStr) && avgKml > 0.1f) {
            float ay = plotB - Math.min(1f, avgKml / 30f) * plotH;
            pDash.setColor(hc ? Color.argb(110, 232, 198, 134) : Color.argb(95, 74, 216, 255));
            c.drawLine(plotL, ay, plotR, ay, pDash);
        }

        if (fuelHistCount < 2) {
            pText.setTypeface(hc ? PaganiTheme.TF_SERIF : Typeface.SANS_SERIF);
            pText.setTextSize(11f);
            pText.setColor(hc ? 0xFF8C7B5E : 0xFF526E94);
            pText.setTextAlign(Paint.Align.CENTER);
            c.drawText("Indsamler live-forbrugskurve...", plotL + plotW * 0.5f, plotT + plotH * 0.55f, pText);
            return;
        }

        float stepX = plotW / 59f;
        float startX = plotR - (fuelHistCount - 1) * stepX;
        linePath.reset();
        fillPath.reset();
        float lx = startX, ly = plotB;
        for (int i = 0; i < fuelHistCount; i++) {
            float px = Math.max(plotL, startX + i * stepX);
            float py = plotB - AppLocale.fuelBarFraction(fuelHist[i]) * plotH;
            if (i == 0) {
                linePath.moveTo(px, py);
                fillPath.moveTo(px, plotB);
                fillPath.lineTo(px, py);
            } else {
                linePath.lineTo(px, py);
                fillPath.lineTo(px, py);
            }
            lx = px;
            ly = py;
        }
        fillPath.lineTo(lx, plotB);
        fillPath.close();

        setFillShader(new LinearGradient(0f, plotT, 0f, plotB,
                Color.argb(82, Color.red(accent), Color.green(accent), Color.blue(accent)),
                Color.argb(0, Color.red(accent), Color.green(accent), Color.blue(accent)),
                Shader.TileMode.CLAMP));
        c.drawPath(fillPath, pFill);
        pFill.setShader(null);

        pStroke.setColor(Color.argb(75, Color.red(accent), Color.green(accent), Color.blue(accent)));
        pStroke.setStrokeWidth(4.8f);
        c.drawPath(linePath, pStroke);

        pStroke.setColor(accent);
        pStroke.setStrokeWidth(2.0f);
        c.drawPath(linePath, pStroke);

        pFill.setColor(hc ? 0xFFFFF8E8 : 0xFFF4FDFF);
        c.drawCircle(lx, ly, 2.8f, pFill);
    }

    private void drawBottomMetric(Canvas c, RectF r, String label, String valStr, String unit,
                                  float frac, int accent, String topRight) {
        boolean hc = hypercarMode;
        drawGlassShell(c, r, false, 0, false);
        float padL = 12f, padR = 12f;
        float innerW = r.width() - padL - padR;

        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(hc ? 9.5f : 10f);
        pText.setColor(hc ? 0xFFA89472 : 0xFF7D99C2);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText(label, r.left + padL, r.top + 18f, pText);

        if (topRight != null && topRight.length() > 0) {
            pText.setTextSize(9f);
            pText.setColor(hc ? 0xFF8E7B5B : 0xFF5C7AA4);
            pText.setTextAlign(Paint.Align.RIGHT);
            c.drawText(topRight, r.right - padR, r.top + 18f, pText);
        }

        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(hc ? 22f : 23f);
        pText.setColor(hc ? 0xFFFAF3E3 : 0xFFF2F8FF);
        float baseline = r.top + r.height() * 0.63f;
        c.drawText(valStr, r.left + padL, baseline, pText);
        float vw = pText.measureText(valStr);

        pText.setTextSize(11f);
        pText.setColor(hc ? 0xFFA38C66 : 0xFF6E8AB2);
        c.drawText(unit, r.left + padL + vw + 5f, baseline - 1f, pText);

        float barY = r.bottom - 10f;
        float barH = hc ? 2.4f : 2.6f;
        pFill.setColor(hc ? Color.argb(38, 178, 142, 84) : Color.argb(36, 130, 175, 235));
        tmpRect.set(r.left + padL, barY, r.left + padL + innerW, barY + barH);
        c.drawRoundRect(tmpRect, 1.2f, 1.2f, pFill);

        float fw = innerW * Math.max(0f, Math.min(1f, frac));
        if (fw > 1.5f) {
            setFillShader(new LinearGradient(
                    r.left + padL, 0f, r.left + padL + fw, 0f,
                    hc ? Color.argb(215, 126, 92, 38) : Color.argb(200, 34, 112, 220),
                    accent, Shader.TileMode.CLAMP));
            tmpRect.set(r.left + padL, barY, r.left + padL + fw, barY + barH);
            c.drawRoundRect(tmpRect, 1.2f, 1.2f, pFill);
            pFill.setShader(null);
            pFill.setColor(hc ? Color.argb(225, 255, 246, 218) : Color.argb(210, 230, 250, 255));
            c.drawCircle(r.left + padL + fw, barY + barH * 0.5f, 1.8f, pFill);
        }
    }

    private void drawResetCard(Canvas c, RectF r) {
        boolean hc = hypercarMode;
        boolean pressed = (pressedTarget == 1);
        int accent = hc ? 0xFFE6C687 : 0xFF48D6FF;
        drawGlassShell(c, r, pressed, accent, false);

        float cx = r.centerX();
        float cy = r.top + r.height() * 0.37f;
        pStroke.setColor(pressed ? accent : (hc ? 0xFFC6A464 : 0xFF7ADFFF));
        pStroke.setStrokeWidth(1.8f);
        float rad = 10f;
        tmpRect.set(cx - rad, cy - rad, cx + rad, cy + rad);
        c.drawArc(tmpRect, -40f, -285f, false, pStroke);
        c.drawLine(cx + 7.5f, cy - 6.5f, cx + 11.5f, cy - 3.5f, pStroke);
        c.drawLine(cx + 7.5f, cy - 6.5f, cx + 4.5f, cy - 2.5f, pStroke);

        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(hc ? 11.5f : 12f);
        pText.setColor(hc ? (pressed ? 0xFFFFF8E8 : 0xFFE6D4B2) : (pressed ? 0xFFF4FAFF : 0xFFC8E0FC));
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText(AppLocale.s(AppLocale.K_RESET_TRIP), cx, r.top + r.height() * 0.69f, pText);

        pText.setTypeface(hc ? PaganiTheme.TF_SERIF : Typeface.SANS_SERIF);
        pText.setTextSize(9f);
        pText.setColor(hc ? 0xFF927F60 : 0xFF627FA6);
        c.drawText("FORBRUGT & GNS.", cx, r.top + r.height() * 0.87f, pText);
    }
}
