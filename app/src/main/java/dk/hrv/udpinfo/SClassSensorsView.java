package dk.hrv.udpinfo;

import android.content.Context;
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
import android.view.MotionEvent;
import android.view.View;

public class SClassSensorsView extends View {

    public interface OnSensorActionListener {
        void onSensorClicked(int sensorIndex);
        void onObdClicked();
    }

    private static final double HIGH_TEMP_THRESHOLD = 105.0;
    private static final int OBD_CARD_ID = -100;
    private static final int MAX_SENSORS = 16;

    private static class Spec {
        final int idx;
        final String label;
        final String unit;
        final float minV;
        final float maxV;
        final int dec;
        final boolean bipolar;

        Spec(int idx, String label, String unit, float minV, float maxV, int dec, boolean bipolar) {
            this.idx = idx;
            this.label = label;
            this.unit = unit;
            this.minV = minV;
            this.maxV = maxV;
            this.dec = dec;
            this.bipolar = bipolar;
        }
    }

    private static final Spec[] HERO_SPECS = {
        new Spec(0, "MOTOR · RPM", "o/min", 0f, 7000f, 0, false),
        new Spec(1, "KØLEVAND", "°C", 40f, 120f, 0, false),
        new Spec(2, "BATTERI", "V", 10f, 16f, 1, false)
    };

    private static final Spec[][] GRID_ROWS = {
        {
            new Spec(4, "HASTIGHED", "km/t", 0f, 220f, 0, false),
            new Spec(3, "BELASTNING", "%", 0f, 100f, 0, false),
            new Spec(7, "GASSPJÆLD", "%", 0f, 100f, 0, false),
            new Spec(6, "LUFT · MAF", "g/s", 0f, 120f, 1, false)
        },
        {
            new Spec(8, "TRYK · MAP", "bar", 0f, 2.5f, 2, false),
            new Spec(9, "RAIL-TRYK", "bar", 0f, 1800f, 0, false),
            new Spec(5, "INDSUGNING", "°C", -10f, 80f, 0, false),
            new Spec(10, "KATALYSATOR", "°C", 100f, 900f, 0, false)
        },
        {
            new Spec(11, "EGR-VENTIL", "%", 0f, 100f, 0, false),
            new Spec(12, "FUEL TRIM · KORT", "%", -25f, 25f, 1, true),
            new Spec(13, "FUEL TRIM · LANG", "%", -25f, 25f, 1, true),
            new Spec(OBD_CARD_ID, "OBD · FEJLKODER", "", 0f, 1f, 0, false)
        }
    };

    private static final Spec[] HC_DYN_SPECS = {
        new Spec(4, "HASTIGHED", "km/t", 0f, 220f, 0, false),
        new Spec(3, "BELASTNING", "%", 0f, 100f, 0, false),
        new Spec(7, "GASSPJÆLD", "%", 0f, 100f, 0, false)
    };

    private static final Spec[] HC_MATRIX_SPECS = {
        new Spec(6, "LUFT · MAF", "g/s", 0f, 120f, 1, false),
        new Spec(8, "TRYK · MAP", "bar", 0f, 2.5f, 2, false),
        new Spec(9, "RAIL-TRYK", "bar", 0f, 1800f, 0, false),
        new Spec(5, "INDSUGNING", "°C", -10f, 80f, 0, false),
        new Spec(10, "KATALYSATOR", "°C", 100f, 900f, 0, false),
        new Spec(11, "EGR-VENTIL", "%", 0f, 100f, 0, false),
        new Spec(12, "FUEL TRIM · KORT", "%", -25f, 25f, 1, true),
        new Spec(13, "FUEL TRIM · LANG", "%", -25f, 25f, 1, true)
    };

    // Intern Radio CAN (PowerMcu): kun de 6 ægte live hardware-sensorer
    private static final Spec[] INT_HERO_SPECS = {
        new Spec(0, "MOTOR · RPM", "o/min", 0f, 7000f, 0, false),
        new Spec(4, "HASTIGHED", "km/t", 0f, 220f, 0, false),
        new Spec(1, "KØLEVAND", "°C", 40f, 120f, 0, false)
    };

    private static final Spec[] INT_SUB_SPECS = {
        new Spec(5, "INDSUGNING", "°C", -10f, 80f, 0, false),
        new Spec(14, "BREMSETRYK", "bar", 0f, 100f, 0, false),
        new Spec(15, "RATVINKEL", "°", -540f, 540f, 1, true)
    };

    private OnSensorActionListener listener;
    private boolean hasData = false;
    private boolean firstUpdate = true;
    private final float[] targetVals = new float[MAX_SENSORS];
    private final float[] displayVals = new float[MAX_SENSORS];
    private final float[][] sparklines = new float[MAX_SENSORS][];
    private final int[] sparkCounts = new int[MAX_SENSORS];

    private int obdState = 0; // 0=idle, 1=ok, 2=fault
    private int obdFaultCount = 0;
    private int pressedId = -1;
    private boolean hypercarMode = true;
    private boolean lcarsMode = false;
    private boolean xmasMode = false;
    private boolean internalCanMode = false;
    private int activeHitCount = 15;

    public void setInternalCanMode(boolean internal) {
        if (this.internalCanMode != internal) {
            this.internalCanMode = internal;
            this.activeHitCount = internal ? 6 : 15;
            this.pressedId = -1;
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

    private final int[] hitIds = new int[15];
    private final RectF[] hitRects = new RectF[15];

    private boolean animRunning = false;
    private long lastTickMs = 0L;

    private final Paint pFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pText = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF tmpRect = new RectF();
    private final Path tmpPath = new Path();
    private final Typeface tfBold = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD);

    private final Runnable animTick = new Runnable() {
        @Override
        public void run() {
            if (!animRunning) return;
            long now = System.currentTimeMillis();
            float dt = (lastTickMs == 0L) ? 0.033f : Math.min(0.1f, (now - lastTickMs) / 1000f);
            lastTickMs = now;
            float rate = Math.min(1f, dt * 10f);
            boolean moving = false;
            for (int i = 0; i < MAX_SENSORS; i++) {
                float diff = targetVals[i] - displayVals[i];
                if (Math.abs(diff) > 0.02f) {
                    displayVals[i] += diff * rate;
                    moving = true;
                } else {
                    displayVals[i] = targetVals[i];
                }
            }
            invalidate();
            if (moving && getVisibility() == View.VISIBLE) {
                postDelayed(this, 33L);
            } else {
                animRunning = false;
            }
        }
    };

    public SClassSensorsView(Context context) {
        super(context);
        init();
    }

    public SClassSensorsView(Context context, AttributeSet attrs) {
        super(context, attrs);
        init();
    }

    private void init() {
        pFill.setStyle(Paint.Style.FILL);
        pStroke.setStyle(Paint.Style.STROKE);
        pStroke.setStrokeCap(Paint.Cap.ROUND);
        pStroke.setStrokeJoin(Paint.Join.ROUND);
        for (int i = 0; i < 15; i++) {
            hitRects[i] = new RectF();
        }
        for (int i = 0; i < MAX_SENSORS; i++) {
            sparklines[i] = new float[24];
        }
    }

    public void setOnSensorActionListener(OnSensorActionListener l) {
        this.listener = l;
    }

    public void setObdStatus(int state, int faultCount) {
        this.obdState = state;
        this.obdFaultCount = Math.max(0, faultCount);
        invalidate();
    }

    public void updateValues(float[] vals, float[][] histRing, int histHead, int histCount, int histMax) {
        if (vals == null || vals.length < 14) return;
        int nVals = Math.min(MAX_SENSORS, vals.length);
        hasData = true;
        for (int i = 0; i < nVals; i++) {
            targetVals[i] = vals[i];
        }
        if (histRing != null && histCount > 0) {
            int n = Math.min(24, histCount);
            int start = (histHead - n + histMax) % histMax;
            int nHist = Math.min(MAX_SENSORS, histRing.length);
            for (int i = 0; i < nHist; i++) {
                sparkCounts[i] = n;
                for (int k = 0; k < n; k++) {
                    sparklines[i][k] = histRing[i][(start + k) % histMax];
                }
            }
        }
        if (firstUpdate) {
            firstUpdate = false;
            System.arraycopy(targetVals, 0, displayVals, 0, MAX_SENSORS);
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
            System.arraycopy(targetVals, 0, displayVals, 0, MAX_SENSORS);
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

    public void setWaiting() {
        hasData = false;
        firstUpdate = true;
        animRunning = false;
        removeCallbacks(animTick);
        invalidate();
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
            pressedId = findHit(x, y);
            if (pressedId != -1) {
                invalidate();
                return true;
            }
        } else if (action == MotionEvent.ACTION_UP) {
            int hit = findHit(x, y);
            int was = pressedId;
            pressedId = -1;
            invalidate();
            if (hit != -1 && hit == was && listener != null) {
                if (hit == OBD_CARD_ID) {
                    listener.onObdClicked();
                } else {
                    listener.onSensorClicked(hit);
                }
            }
            return true;
        } else if (action == MotionEvent.ACTION_CANCEL) {
            if (pressedId != -1) {
                pressedId = -1;
                invalidate();
            }
        }
        return super.onTouchEvent(event);
    }

    private int findHit(float x, float y) {
        int lim = Math.min(activeHitCount, hitRects.length);
        for (int i = 0; i < lim; i++) {
            if (hitRects[i].contains(x, y)) return hitIds[i];
        }
        return -1;
    }

    private String specLabel(Spec sp) {
        return (sp.idx == OBD_CARD_ID) ? AppLocale.s(AppLocale.K_OBD_TITLE) : AppLocale.getSensorName(sp.idx);
    }

    private String specUnit(Spec sp) {
        return (sp.idx == OBD_CARD_ID) ? "" : AppLocale.getSensorUnit(sp.idx);
    }

    private float specDispVal(int idx, float v) {
        return (idx == 4) ? AppLocale.convertSpeedF(v) : v;
    }

    private float specMaxV(Spec sp) {
        return (sp.idx == 4) ? AppLocale.speedMax() : sp.maxV;
    }

    private String formatVal(float val, int dec, boolean bipolar) {
        if (!hasData) return "---";
        if (bipolar) return String.format("%+." + dec + "f", val);
        return String.format("%." + dec + "f", val);
    }

    private void setFillShader(Shader s) {
        pFill.setAlpha(255);
        pFill.setShader(s);
    }

    private void setStrokeShader(Shader s) {
        pStroke.setAlpha(255);
        pStroke.setShader(s);
    }

    private void drawGlassShell(Canvas c, RectF r, boolean active, int alertCol, boolean withRivets) {
        if (hypercarMode) {
            PaganiTheme.drawPaganiPlate(c, r, active, alertCol, withRivets, pFill, pStroke);
            return;
        }
        int cTop, cBot, borderCol;
        if (alertCol != 0) {
            cTop = Color.argb(195, 42, 12, 18);
            cBot = Color.argb(215, 16, 6, 10);
            borderCol = Color.argb(155, Color.red(alertCol), Color.green(alertCol), Color.blue(alertCol));
        } else if (active) {
            cTop = Color.argb(205, 16, 32, 58);
            cBot = Color.argb(225, 7, 14, 28);
            borderCol = Color.argb(155, 76, 212, 255);
        } else {
            cTop = Color.argb(182, 11, 20, 38);
            cBot = Color.argb(210, 5, 10, 20);
            borderCol = Color.argb(46, 88, 142, 216);
        }
        setFillShader(new LinearGradient(r.left, r.top, r.left, r.bottom, cTop, cBot, Shader.TileMode.CLAMP));
        c.drawRoundRect(r, 9f, 9f, pFill);
        pFill.setShader(null);

        pStroke.setColor(borderCol);
        pStroke.setStrokeWidth(1.0f);
        c.drawRoundRect(r, 9f, 9f, pStroke);

        // Øvre glaskant-refleks
        int sr = (alertCol != 0) ? Color.red(alertCol) : 180;
        int sg = (alertCol != 0) ? Color.green(alertCol) : 232;
        int sb = (alertCol != 0) ? Color.blue(alertCol) : 255;
        int sa = active ? 80 : 36;
        setStrokeShader(new LinearGradient(
                r.left + 10f, r.top, r.right - 10f, r.top,
                new int[] { Color.argb(0, sr, sg, sb), Color.argb(sa, sr, sg, sb), Color.argb(0, sr, sg, sb) },
                new float[] { 0f, 0.5f, 1f },
                Shader.TileMode.CLAMP));
        pStroke.setStrokeWidth(1.0f);
        c.drawLine(r.left + 10f, r.top + 0.6f, r.right - 10f, r.top + 0.6f, pStroke);
        pStroke.setShader(null);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth();
        float h = getHeight();
        if (w <= 0f || h <= 0f) return;

        // 1. Baggrund + Ambient Lighting (LCARS / Jul / Koenigsegg-Pagani / MBUX)
        boolean warn = hasData && (targetVals[1] > HIGH_TEMP_THRESHOLD || (!internalCanMode && targetVals[2] < 11.8f));
        if (lcarsMode) {
            drawLcarsSensors(canvas, w, h, warn);
            return;
        }
        if (xmasMode) {
            drawXmasSensors(canvas, w, h, warn);
            return;
        }
        if (hypercarMode) {
            drawHypercarSensors(canvas, w, h, warn);
            return;
        }
        canvas.drawColor(0xFF02050B);
        setFillShader(new RadialGradient(
                w * 0.50f, h * 0.24f, Math.max(1f, w * 0.62f),
                new int[] { Color.argb(70, 14, 34, 68), Color.argb(30, 6, 15, 32), Color.argb(0, 2, 5, 11) },
                new float[] { 0f, 0.55f, 1f },
                Shader.TileMode.CLAMP));
        canvas.drawRect(0f, 0f, w, h, pFill);

        int ar = warn ? 255 : 48;
        int ag = warn ? 62 : 188;
        int ab = warn ? 62 : 255;

        setFillShader(new LinearGradient(0f, 0f, 0f, 26f,
                Color.argb(warn ? 44 : 28, ar, ag, ab), Color.argb(0, ar, ag, ab), Shader.TileMode.CLAMP));
        canvas.drawRect(0f, 0f, w, 26f, pFill);

        setFillShader(new LinearGradient(0f, h, 0f, h - 26f,
                Color.argb(warn ? 38 : 22, ar, ag, ab), Color.argb(0, ar, ag, ab), Shader.TileMode.CLAMP));
        canvas.drawRect(0f, h - 26f, w, h, pFill);
        pFill.setShader(null);

        // 3. Layout-beregning
        float padX = 12f, padTop = 10f, padBot = 10f, gapX = 8f, gapY = 8f;
        if (internalCanMode) {
            activeHitCount = 6;
            float heroH = Math.max(176f, (h - padTop - padBot - 12f) * 0.54f);
            float heroW = (w - padX * 2f - gapX * 2f) / 3f;
            int slot = 0;
            for (int col = 0; col < 3; col++) {
                float rx = padX + col * (heroW + gapX);
                hitIds[slot] = INT_HERO_SPECS[col].idx;
                hitRects[slot].set(rx, padTop, rx + heroW, padTop + heroH);
                drawHeroDial(canvas, INT_HERO_SPECS[col], hitRects[slot]);
                slot++;
            }
            float subTop = padTop + heroH + 12f;
            float subH = h - subTop - padBot;
            for (int col = 0; col < 3; col++) {
                float rx = padX + col * (heroW + gapX);
                hitIds[slot] = INT_SUB_SPECS[col].idx;
                hitRects[slot].set(rx, subTop, rx + heroW, subTop + subH);
                drawTelemetryCard(canvas, INT_SUB_SPECS[col], hitRects[slot]);
                slot++;
            }
            return;
        }
        activeHitCount = 15;
        float heroH = Math.max(134f, Math.min(158f, (h - padTop - padBot) * 0.365f));
        float heroW = (w - padX * 2f - gapX * 2f) / 3f;

        int slot = 0;
        for (int col = 0; col < 3; col++) {
            float rx = padX + col * (heroW + gapX);
            hitIds[slot] = HERO_SPECS[col].idx;
            hitRects[slot].set(rx, padTop, rx + heroW, padTop + heroH);
            drawHeroDial(canvas, HERO_SPECS[col], hitRects[slot]);
            slot++;
        }

        float gridTop = padTop + heroH + 10f;
        float gridH = h - gridTop - padBot;
        float rowH = (gridH - gapY * 2f) / 3f;
        float cw = (w - padX * 2f - gapX * 3f) / 4f;

        for (int r = 0; r < 3; r++) {
            float ry = gridTop + r * (rowH + gapY);
            for (int c = 0; c < 4; c++) {
                Spec sp = GRID_ROWS[r][c];
                float rx = padX + c * (cw + gapX);
                hitIds[slot] = sp.idx;
                hitRects[slot].set(rx, ry, rx + cw, ry + rowH);
                if (sp.idx == OBD_CARD_ID) {
                    drawObdCard(canvas, hitRects[slot]);
                } else {
                    drawTelemetryCard(canvas, sp, hitRects[slot]);
                }
                slot++;
            }
        }
    }

    // =========================================================================
    // JULE-TEMA SENSOR-KONSOL (xmas)
    // =========================================================================

    private void drawXmasSensors(Canvas c, float w, float h, boolean warn) {
        long nowMs = System.currentTimeMillis();
        XmasTheme.drawPageFrame(c, w, h,
                AppLocale.s(AppLocale.K_TAB_SENSORS) + " // " + (internalCanMode ? "6 CAN" : "14 OBD"),
                internalCanMode ? "INTERN CAN" : "OBD-II LIVE",
                warn, nowMs, pFill, pStroke, pText);

        float padX = 14f, padTop = 32f, padBot = 10f, gapX = 8f, gapY = 7f;
        float availH = h - padTop - padBot;
        int[] heroCols = { XmasTheme.COL_RED, XmasTheme.COL_GOLD, XmasTheme.COL_GREEN };
        if (internalCanMode) {
            activeHitCount = 6;
            float heroW = (w - padX * 2f - gapX * 2f) / 3f;
            float rowH = (availH - 12f) * 0.5f;
            int slot = 0;
            for (int col = 0; col < 3; col++) {
                float rx = padX + col * (heroW + gapX);
                hitIds[slot] = INT_HERO_SPECS[col].idx;
                hitRects[slot].set(rx, padTop, rx + heroW, padTop + rowH);
                drawXmasHeroSensor(c, INT_HERO_SPECS[col], hitRects[slot], heroCols[col]);
                slot++;
            }
            float y2 = padTop + rowH + 12f;
            int[] subCols = { XmasTheme.COL_PINE, XmasTheme.COL_RED, XmasTheme.COL_GOLD };
            for (int col = 0; col < 3; col++) {
                float rx = padX + col * (heroW + gapX);
                hitIds[slot] = INT_SUB_SPECS[col].idx;
                hitRects[slot].set(rx, y2, rx + heroW, h - padBot);
                drawXmasHeroSensor(c, INT_SUB_SPECS[col], hitRects[slot], subCols[col]);
                slot++;
            }
            return;
        }
        activeHitCount = 15;
        float heroH = Math.max(94f, Math.min(114f, availH * 0.305f));
        float heroW = (w - padX * 2f - gapX * 2f) / 3f;

        int slot = 0;
        for (int col = 0; col < 3; col++) {
            Spec sp = HERO_SPECS[col];
            float rx = padX + col * (heroW + gapX);
            hitIds[slot] = sp.idx;
            hitRects[slot].set(rx, padTop, rx + heroW, padTop + heroH);
            drawXmasHeroSensor(c, sp, hitRects[slot], heroCols[col]);
            slot++;
        }

        float gridTop = padTop + heroH + gapY;
        float rowH = (h - padBot - gridTop - gapY * 2f) / 3f;
        float cw = (w - padX * 2f - gapX * 3f) / 4f;
        for (int r = 0; r < 3; r++) {
            float ry = gridTop + r * (rowH + gapY);
            for (int col = 0; col < 4; col++) {
                Spec sp = GRID_ROWS[r][col];
                float rx = padX + col * (cw + gapX);
                hitIds[slot] = sp.idx;
                hitRects[slot].set(rx, ry, rx + cw, ry + rowH);
                if (sp.idx == OBD_CARD_ID) {
                    drawXmasObdCard(c, hitRects[slot]);
                } else {
                    int acc = ((r + col) % 3 == 0) ? XmasTheme.COL_RED
                            : (((r + col) % 3 == 1) ? XmasTheme.COL_PINE : XmasTheme.COL_GOLD);
                    drawXmasSensorTile(c, sp, hitRects[slot], acc);
                }
                slot++;
            }
        }
    }

    private void drawXmasHeroSensor(Canvas c, Spec sp, RectF r, int accentCol) {
        boolean pressed = (pressedId == sp.idx);
        float val = specDispVal(sp.idx, displayVals[sp.idx]);
        float raw = specDispVal(sp.idx, targetVals[sp.idx]);
        float maxV = specMaxV(sp);
        int alertCol = 0;
        if (hasData) {
            if (sp.idx == 0 && raw >= 5800f) alertCol = XmasTheme.COL_RED_BRIGHT;
            else if (sp.idx == 1 && raw > HIGH_TEMP_THRESHOLD) alertCol = XmasTheme.COL_RED_BRIGHT;
            else if (sp.idx == 2 && raw < 11.8f) alertCol = XmasTheme.COL_RED_BRIGHT;
        }
        XmasTheme.drawXmasCard(c, r, accentCol, pressed, alertCol, pFill, pStroke);

        float x0 = r.left + 13f, x1 = r.right - 10f;
        pText.setTypeface(XmasTheme.TF_BOLD);
        pText.setTextSize(9.5f);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(alertCol != 0 ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_GOLD);
        c.drawText(specLabel(sp), x0, r.top + 17f, pText);

        String valTxt = formatVal(raw, sp.dec, sp.bipolar);
        pText.setTextSize(29f);
        pText.setColor(alertCol != 0 ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_SNOW);
        c.drawText(valTxt, x0, r.top + 53f, pText);

        pText.setTextSize(10.5f);
        pText.setTextAlign(Paint.Align.RIGHT);
        pText.setColor(XmasTheme.COL_ICE);
        c.drawText(specUnit(sp), x1, r.top + 51f, pText);

        float frac = hasData ? Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, maxV - sp.minV))) : 0f;
        XmasTheme.drawFestiveBar(c, x0, r.bottom - 22f, x1 - x0, 11f, frac, 16, sp.idx == 0, accentCol, pFill);
    }

    private void drawXmasSensorTile(Canvas c, Spec sp, RectF r, int accentCol) {
        boolean pressed = (pressedId == sp.idx);
        float val = specDispVal(sp.idx, displayVals[sp.idx]);
        float raw = specDispVal(sp.idx, targetVals[sp.idx]);
        float maxV = specMaxV(sp);
        int alertCol = (hasData && sp.idx == 10 && raw > 800f) ? XmasTheme.COL_RED_BRIGHT : 0;
        XmasTheme.drawXmasCard(c, r, accentCol, pressed, alertCol, pFill, pStroke);

        float x0 = r.left + 12f, x1 = r.right - 8f;
        pText.setTypeface(XmasTheme.TF_BOLD);
        pText.setTextSize(8.5f);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(alertCol != 0 ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_GOLD);
        c.drawText(specLabel(sp), x0, r.top + 14.5f, pText);

        String valTxt = formatVal(raw, sp.dec, sp.bipolar);
        pText.setTextSize(19.5f);
        pText.setColor(alertCol != 0 ? XmasTheme.COL_RED_BRIGHT : XmasTheme.COL_SNOW);
        c.drawText(valTxt, x0, r.top + 40f, pText);

        pText.setTextSize(9.5f);
        pText.setTextAlign(Paint.Align.RIGHT);
        pText.setColor(XmasTheme.COL_MUTED);
        c.drawText(specUnit(sp), x1, r.top + 39f, pText);

        float frac = hasData ? Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, maxV - sp.minV))) : 0f;
        XmasTheme.drawFestiveBar(c, x0, r.bottom - 14f, x1 - x0, 6.0f, frac, 10, false,
                (accentCol == XmasTheme.COL_PINE) ? XmasTheme.COL_GREEN : accentCol, pFill);
    }

    private void drawXmasObdCard(Canvas c, RectF r) {
        boolean pressed = (pressedId == OBD_CARD_ID);
        int bgCol = (obdState == 2) ? XmasTheme.COL_RED_BRIGHT
                : (obdState == 1 ? XmasTheme.COL_PINE : (pressed ? XmasTheme.COL_GOLD : XmasTheme.COL_RED));
        pFill.setShader(null);
        pFill.setColor(bgCol);
        c.drawRoundRect(r, 11f, 11f, pFill);
        pStroke.setShader(null);
        pStroke.setColor(XmasTheme.COL_GOLD);
        pStroke.setStrokeWidth(2.0f);
        c.drawRoundRect(r, 11f, 11f, pStroke);

        pText.setTypeface(XmasTheme.TF_BOLD);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setTextSize(10f);
        pText.setColor(pressed ? 0xFF000000 : XmasTheme.COL_GOLD);
        c.drawText("★ OBD // NISSE-TJEK", r.centerX(), r.top + r.height() * 0.42f, pText);

        pText.setTextSize(12.5f);
        pText.setColor(pressed ? 0xFF000000 : XmasTheme.COL_SNOW);
        String st = (obdState == 2) ? (obdFaultCount + " " + AppLocale.s(AppLocale.K_OBD_FAULTS))
                : (obdState == 1 ? AppLocale.s(AppLocale.K_OBD_ALL_OK) : AppLocale.s(AppLocale.K_OBD_SCAN_ALL));
        c.drawText(st, r.centerX(), r.top + r.height() * 0.76f, pText);
    }

    // =========================================================================
    // STAR TREK LCARS SENSOR-KONSOL (lcars)
    // =========================================================================

    private void drawLcarsSensors(Canvas c, float w, float h, boolean warn) {
        LcarsTheme.drawPageFrame(c, w, h,
                AppLocale.s(AppLocale.K_TAB_SENSORS) + " // " + (internalCanMode ? "6 CH" : "14 CH"),
                internalCanMode ? "INT CAN" : "OBD-II LIVE",
                warn, pFill, pText);

        float padL = 22f, padR = 22f, padTop = 24f, padBot = 26f, gapX = 8f, gapY = 7f;
        float availH = h - padTop - padBot;
        float heroW = (w - padL - padR - gapX * 2f) / 3f;
        int[] heroCols = { LcarsTheme.COL_ORANGE, LcarsTheme.COL_GOLD, LcarsTheme.COL_LAVENDER };
        if (internalCanMode) {
            activeHitCount = 6;
            float rowH = (availH - 12f) * 0.5f;
            int slot = 0;
            for (int col = 0; col < 3; col++) {
                float rx = padL + col * (heroW + gapX);
                hitIds[slot] = INT_HERO_SPECS[col].idx;
                hitRects[slot].set(rx, padTop, rx + heroW, padTop + rowH);
                drawLcarsHeroSensor(c, INT_HERO_SPECS[col], hitRects[slot], heroCols[col]);
                slot++;
            }
            float y2 = padTop + rowH + 12f;
            int[] subCols = { LcarsTheme.COL_CYAN, LcarsTheme.COL_AMBER, LcarsTheme.COL_GREEN };
            for (int col = 0; col < 3; col++) {
                float rx = padL + col * (heroW + gapX);
                hitIds[slot] = INT_SUB_SPECS[col].idx;
                hitRects[slot].set(rx, y2, rx + heroW, h - padBot);
                drawLcarsHeroSensor(c, INT_SUB_SPECS[col], hitRects[slot], subCols[col]);
                slot++;
            }
            return;
        }
        activeHitCount = 15;
        float heroH = Math.max(96f, Math.min(116f, availH * 0.305f));

        int slot = 0;
        for (int col = 0; col < 3; col++) {
            Spec sp = HERO_SPECS[col];
            float rx = padL + col * (heroW + gapX);
            hitIds[slot] = sp.idx;
            hitRects[slot].set(rx, padTop, rx + heroW, padTop + heroH);
            drawLcarsHeroSensor(c, sp, hitRects[slot], heroCols[col]);
            slot++;
        }

        float gridTop = padTop + heroH + gapY;
        float rowH = (h - padBot - gridTop - gapY * 2f) / 3f;
        float cw = (w - padL - padR - gapX * 3f) / 4f;
        int[] rowCols = { LcarsTheme.COL_AMBER, LcarsTheme.COL_LAVENDER, LcarsTheme.COL_GOLD };

        for (int r = 0; r < 3; r++) {
            float ry = gridTop + r * (rowH + gapY);
            for (int col = 0; col < 4; col++) {
                Spec sp = GRID_ROWS[r][col];
                float rx = padL + col * (cw + gapX);
                hitIds[slot] = sp.idx;
                hitRects[slot].set(rx, ry, rx + cw, ry + rowH);
                if (sp.idx == OBD_CARD_ID) {
                    drawLcarsObdCard(c, hitRects[slot]);
                } else {
                    int barCol = ((r + col) % 3 == 0) ? LcarsTheme.COL_ORANGE
                            : (((r + col) % 3 == 1) ? LcarsTheme.COL_LAVENDER : rowCols[r]);
                    drawLcarsSensorTile(c, sp, hitRects[slot], barCol);
                }
                slot++;
            }
        }
    }

    private void drawLcarsHeroSensor(Canvas c, Spec sp, RectF r, int barCol) {
        boolean pressed = (pressedId == sp.idx);
        float val = specDispVal(sp.idx, displayVals[sp.idx]);
        float raw = specDispVal(sp.idx, targetVals[sp.idx]);
        float maxV = specMaxV(sp);
        int alertCol = 0;
        if (hasData) {
            if (sp.idx == 0 && raw >= 5800f) alertCol = LcarsTheme.COL_RED;
            else if (sp.idx == 1 && raw > HIGH_TEMP_THRESHOLD) alertCol = LcarsTheme.COL_RED;
            else if (sp.idx == 2 && raw < 11.8f) alertCol = LcarsTheme.COL_RED;
        }

        LcarsTheme.drawLcarsCard(c, r, barCol, pressed, alertCol, pFill, pStroke);

        float x0 = r.left + 16f;
        float x1 = r.right - 10f;
        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextSize(9.5f);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(alertCol != 0 ? LcarsTheme.COL_RED : barCol);
        c.drawText(specLabel(sp), x0, r.top + 17f, pText);

        String valTxt = formatVal(raw, sp.dec, sp.bipolar);
        pText.setTextSize(30f);
        pText.setColor(alertCol != 0 ? LcarsTheme.COL_RED : LcarsTheme.COL_WHITE);
        c.drawText(valTxt, x0, r.top + 54f, pText);

        pText.setTextSize(10.5f);
        pText.setTextAlign(Paint.Align.RIGHT);
        pText.setColor(LcarsTheme.COL_GOLD);
        c.drawText(specUnit(sp), x1, r.top + 52f, pText);

        float frac = hasData ? Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, maxV - sp.minV))) : 0f;
        float redFrom = (sp.idx == 0 || sp.idx == 1) ? 0.82f : 1.1f;
        int fillCol = (sp.idx == 2 && hasData && raw >= 13.0f && raw <= 14.9f) ? LcarsTheme.COL_GREEN : barCol;
        LcarsTheme.drawSegmentedBar(c, x0, r.bottom - 24f, x1 - x0, 12f, frac, 18, redFrom, fillCol, pFill);
    }

    private void drawLcarsSensorTile(Canvas c, Spec sp, RectF r, int barCol) {
        boolean pressed = (pressedId == sp.idx);
        float val = specDispVal(sp.idx, displayVals[sp.idx]);
        float raw = specDispVal(sp.idx, targetVals[sp.idx]);
        float maxV = specMaxV(sp);
        int alertCol = 0;
        if (hasData && sp.idx == 10 && raw > 800f) alertCol = LcarsTheme.COL_RED;

        LcarsTheme.drawLcarsCard(c, r, barCol, pressed, alertCol, pFill, pStroke);

        float x0 = r.left + 15f;
        float x1 = r.right - 8f;
        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextSize(8.5f);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(alertCol != 0 ? LcarsTheme.COL_RED : barCol);
        c.drawText(specLabel(sp), x0, r.top + 14.5f, pText);

        String valTxt = formatVal(raw, sp.dec, sp.bipolar);

        pText.setTextSize(20f);
        pText.setColor(alertCol != 0 ? LcarsTheme.COL_RED : LcarsTheme.COL_WHITE);
        c.drawText(valTxt, x0, r.top + 40f, pText);

        pText.setTextSize(9.5f);
        pText.setTextAlign(Paint.Align.RIGHT);
        pText.setColor(LcarsTheme.COL_TEXT);
        c.drawText(specUnit(sp), x1, r.top + 39f, pText);

        float frac = hasData ? Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, maxV - sp.minV))) : 0f;
        LcarsTheme.drawSegmentedBar(c, x0, r.bottom - 14f, x1 - x0, 6.5f, frac, 12, 1.1f, barCol, pFill);
    }

    private void drawLcarsObdCard(Canvas c, RectF r) {
        boolean pressed = (pressedId == OBD_CARD_ID);
        int bgCol = (obdState == 2) ? LcarsTheme.COL_RED
                : (obdState == 1 ? LcarsTheme.COL_GREEN : (pressed ? LcarsTheme.COL_CYAN : LcarsTheme.COL_ORANGE));
        LcarsTheme.drawPill(c, r.left, r.top, r.right, r.bottom, bgCol, null, 0, 0f, false, true, true, pFill, null);

        pText.setTypeface(LcarsTheme.TF_BOLD);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setTextSize(10.5f);
        pText.setColor(LcarsTheme.COL_BG);
        c.drawText(AppLocale.s(AppLocale.K_OBD_TITLE), r.centerX(), r.top + r.height() * 0.42f, pText);

        pText.setTextSize(13f);
        String st = (obdState == 2) ? (obdFaultCount + " " + AppLocale.s(AppLocale.K_OBD_FAULTS))
                : (obdState == 1 ? AppLocale.s(AppLocale.K_OBD_ALL_OK) : AppLocale.s(AppLocale.K_OBD_SCAN_ALL));
        c.drawText(st, r.centerX(), r.top + r.height() * 0.76f, pText);
    }

    // =========================================================================
    // KOENIGSEGG SMARTCENTER + PAGANI BILLET ALUMINUM SENSOR-COCKPIT (black_solid)
    // =========================================================================

    private void drawHypercarSensors(Canvas c, float w, float h, boolean warn) {
        PaganiTheme.drawForgedCarbonBg(c, w, h, warn, 0, pFill, pStroke);

        float pad = 10f;
        float gap = 8f;
        float leftW = Math.max(280f, Math.min(312f, w * 0.39f));
        float rightX = pad + leftW + gap;
        float rightW = w - rightX - pad;
        float availH = h - pad * 2f;

        // Venstre halvdel: Stor 270° Pagani CNC omdrejningstæller + 2 CNC sub-ure
        float tachH = availH * 0.615f;
        float subH = availH - tachH - gap;
        float subW = (leftW - gap) * 0.5f;

        if (internalCanMode) {
            activeHitCount = 6;
            int slot = 0;
            // Slot 0: Tachometer (idx 0)
            hitIds[slot] = 0;
            hitRects[slot].set(pad, pad, pad + leftW, pad + tachH);
            drawHcTachometer(c, hitRects[slot]);
            slot++;
            // Slot 1: Kølevand sub-ur (idx 1)
            hitIds[slot] = 1;
            hitRects[slot].set(pad, pad + tachH + gap, pad + subW, pad + tachH + gap + subH);
            drawHcSubDial(c, hitRects[slot], 1, AppLocale.s(AppLocale.K_COOLANT), "°C", 40f, 120f, 0, 105f, 0f, 0f);
            slot++;
            // Slot 2: Hastighed sub-ur (idx 4)
            hitIds[slot] = 4;
            hitRects[slot].set(pad + subW + gap, pad + tachH + gap, pad + leftW, pad + tachH + gap + subH);
            drawHcSubDial(c, hitRects[slot], 4, AppLocale.s(AppLocale.K_SPEED), AppLocale.speedUnit(), 0f, AppLocale.speedMax(), 0, -1f, 0f, 0f);
            slot++;
            // Slots 3..5: 3 store fuldbredde Koenigsegg kort (Indsugning, Bremsetryk, Ratvinkel)
            float cardH = (availH - gap * 2f) / 3f;
            for (int i = 0; i < 3; i++) {
                Spec sp = INT_SUB_SPECS[i];
                float ry = pad + i * (cardH + gap);
                hitIds[slot] = sp.idx;
                hitRects[slot].set(rightX, ry, rightX + rightW, ry + cardH);
                drawHcMatrixCard(c, sp, hitRects[slot]);
                slot++;
            }
            return;
        }
        activeHitCount = 15;

        // Højre halvdel: 3 dynamik-pods + 2x4 telemetri-matrix + fuld bredde OBD-bar
        float dynH = 74f;
        float obdH = 48f;
        float midTop = pad + dynH + gap;
        float midH = availH - dynH - obdH - gap * 2f;
        float rowH = (midH - gap * 3f) / 4f;
        float dw = (rightW - gap * 2f) / 3f;
        float mw = (rightW - gap) * 0.5f;

        int slot = 0;

        // Slot 0: Tachometer (idx 0)
        hitIds[slot] = 0;
        hitRects[slot].set(pad, pad, pad + leftW, pad + tachH);
        drawHcTachometer(c, hitRects[slot]);
        slot++;

        // Slot 1: Kølevand sub-ur (idx 1)
        hitIds[slot] = 1;
        hitRects[slot].set(pad, pad + tachH + gap, pad + subW, pad + tachH + gap + subH);
        drawHcSubDial(c, hitRects[slot], 1, AppLocale.s(AppLocale.K_COOLANT), "°C", 40f, 120f, 0, 105f, 0f, 0f);
        slot++;

        // Slot 2: Batteri sub-ur (idx 2)
        hitIds[slot] = 2;
        hitRects[slot].set(pad + subW + gap, pad + tachH + gap, pad + leftW, pad + tachH + gap + subH);
        drawHcSubDial(c, hitRects[slot], 2, AppLocale.s(AppLocale.K_BATTERY), "V", 10f, 16f, 1, -1f, 13.0f, 14.9f);
        slot++;

        // Slots 3..5: 3 Koenigsegg dynamik-pods
        for (int i = 0; i < 3; i++) {
            Spec sp = HC_DYN_SPECS[i];
            float rx = rightX + i * (dw + gap);
            hitIds[slot] = sp.idx;
            hitRects[slot].set(rx, pad, rx + dw, pad + dynH);
            drawHcDynPod(c, sp, hitRects[slot]);
            slot++;
        }

        // Slots 6..13: 2x4 telemetri-matrix
        for (int mi = 0; mi < 8; mi++) {
            Spec sp = HC_MATRIX_SPECS[mi];
            int mr = mi / 2;
            int mc = mi % 2;
            float rx = rightX + mc * (mw + gap);
            float ry = midTop + mr * (rowH + gap);
            hitIds[slot] = sp.idx;
            hitRects[slot].set(rx, ry, rx + mw, ry + rowH);
            drawHcMatrixCard(c, sp, hitRects[slot]);
            slot++;
        }

        // Slot 14: Fuld bredde OBD-bar nederst til højre
        hitIds[slot] = OBD_CARD_ID;
        hitRects[slot].set(rightX, h - pad - obdH, rightX + rightW, h - pad);
        drawHcObdBar(c, hitRects[slot]);
    }

    private void drawHcTachometer(Canvas c, RectF r) {
        boolean pressed = (pressedId == 0);
        float rpm = displayVals[0];
        float rawRpm = targetVals[0];
        boolean isRed = hasData && rawRpm >= 6000f;
        PaganiTheme.drawPaganiPlate(c, r, pressed, isRed ? PaganiTheme.COL_CRIMSON : 0, true, pFill, pStroke);

        float cx = r.centerX();
        float cy = r.top + r.height() * 0.51f;
        float radius = Math.min(r.width() * 0.39f, r.height() * 0.41f);

        PaganiTheme.drawMachinedBezel(c, cx, cy, radius, pFill, pStroke);

        float startDeg = 135f;
        float sweepDeg = 270f;

        // 35 præcisions-urstreger + tal 0..7
        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextSize(12f);
        pText.setTextAlign(Paint.Align.CENTER);
        pStroke.setShader(null);
        pStroke.setStrokeCap(Paint.Cap.BUTT);
        for (int t = 0; t <= 35; t++) {
            float frac = t / 35f;
            double ang = Math.toRadians(startDeg + frac * sweepDeg);
            float ca = (float) Math.cos(ang);
            float sa = (float) Math.sin(ang);
            boolean major = (t % 5 == 0);
            float rOut = radius - 1.5f;
            float rIn = radius - (major ? 10.5f : 5.5f);
            boolean isRz = (frac >= 6f / 7f);
            if (isRz) {
                pStroke.setColor(major ? PaganiTheme.COL_CRIMSON : Color.argb(155, 255, 42, 60));
            } else {
                pStroke.setColor(major ? 0xFFF2F6FA : Color.argb(110, 170, 184, 200));
            }
            pStroke.setStrokeWidth(major ? 2.0f : 1.0f);
            c.drawLine(cx + ca * rIn, cy + sa * rIn, cx + ca * rOut, cy + sa * rOut, pStroke);

            if (major) {
                int num = t / 5;
                float nr = radius - 21.5f;
                pText.setColor(num >= 6 ? 0xFFFF3B4D : 0xFFDCE4EE);
                c.drawText(Integer.toString(num), cx + ca * nr, cy + sa * nr + 4.2f, pText);
            }
        }

        // Rødzone-bue (6..7k) + subtil hvid aktiv sweep-bue langs kanten
        tmpRect.set(cx - radius + 2f, cy - radius + 2f, cx + radius - 2f, cy + radius - 2f);
        pStroke.setColor(Color.argb(145, 255, 42, 60));
        pStroke.setStrokeWidth(3.4f);
        c.drawArc(tmpRect, startDeg + (6f / 7f) * sweepDeg, (1f / 7f) * sweepDeg, false, pStroke);

        float frac = hasData ? Math.max(0f, Math.min(1f, rpm / 7000f)) : 0f;
        if (frac > 0.005f) {
            pStroke.setColor(isRed ? PaganiTheme.COL_CRIMSON : Color.argb(175, 232, 240, 248));
            pStroke.setStrokeWidth(3.0f);
            c.drawArc(tmpRect, startDeg, sweepDeg * frac, false, pStroke);
        }
        pStroke.setStrokeCap(Paint.Cap.ROUND);

        // Urskive-signatur øverst
        pText.setTextSize(8.5f);
        pText.setColor(0xFF788492);
        c.drawText("×1000 RPM", cx, cy - radius * 0.34f, pText);

        // Fordybet digitalt RPM-vindue nederst i skiven
        tmpRect.set(cx - 46f, cy + radius * 0.34f, cx + 46f, cy + radius * 0.34f + 32f);
        pFill.setShader(null);
        pFill.setColor(Color.argb(235, 8, 10, 13));
        c.drawRoundRect(tmpRect, 4f, 4f, pFill);
        pStroke.setColor(Color.argb(78, 175, 188, 204));
        pStroke.setStrokeWidth(1.0f);
        c.drawRoundRect(tmpRect, 4f, 4f, pStroke);

        pText.setTextSize(16f);
        pText.setColor(isRed ? 0xFFFF3B4D : 0xFFFFFFFF);
        String rpmTxt = hasData ? String.format("%.0f", rpm) : "---";
        c.drawText(rpmTxt, cx, tmpRect.top + 17.5f, pText);

        pText.setTextSize(7.5f);
        pText.setColor(0xFF7D8896);
        c.drawText("O / MIN", cx, tmpRect.bottom - 3.5f, pText);

        // Ægte Pagani skelet-viser i Koenigsegg Crimson + CNC-aluminium nav
        PaganiTheme.drawHypercarNeedle(c, cx, cy, radius - 6f, startDeg + frac * sweepDeg,
                PaganiTheme.COL_CRIMSON, 7.5f, pFill, pStroke);
    }

    private void drawHcSubDial(
            Canvas c, RectF r, int idx, String label, String unit,
            float vmin, float vmax, int dec, float redFrom, float okLo, float okHi) {
        boolean pressed = (pressedId == idx);
        float val = specDispVal(idx, displayVals[idx]);
        float raw = specDispVal(idx, targetVals[idx]);

        int alertCol = 0;
        int needleCol = 0xFFF2F6FA;
        if (hasData) {
            if (idx == 1 && raw > HIGH_TEMP_THRESHOLD) {
                alertCol = PaganiTheme.COL_CRIMSON;
                needleCol = PaganiTheme.COL_CRIMSON;
            } else if (idx == 2) {
                if (raw < 11.8f) {
                    alertCol = PaganiTheme.COL_CRIMSON;
                    needleCol = PaganiTheme.COL_CRIMSON;
                } else if (raw > 15.0f) {
                    needleCol = PaganiTheme.COL_AMBER;
                } else {
                    needleCol = PaganiTheme.COL_EMERALD;
                }
            }
        }

        PaganiTheme.drawPaganiPlate(c, r, pressed, alertCol, true, pFill, pStroke);

        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextSize(8.5f);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setColor(alertCol != 0 ? 0xFFFF5866 : 0xFF8D99A8);
        c.drawText(label, r.centerX(), r.top + 14.5f, pText);

        float cx = r.centerX();
        float cy = r.top + r.height() * 0.56f;
        float radius = Math.min(r.width() * 0.34f, r.height() * 0.35f);

        PaganiTheme.drawMachinedBezel(c, cx, cy, radius, pFill, pStroke);

        float startDeg = 140f;
        float sweepDeg = 260f;
        pStroke.setShader(null);
        pStroke.setStrokeCap(Paint.Cap.BUTT);
        for (int t = 0; t <= 16; t++) {
            float frac = t / 16f;
            double ang = Math.toRadians(startDeg + frac * sweepDeg);
            float ca = (float) Math.cos(ang);
            float sa = (float) Math.sin(ang);
            boolean major = (t % 4 == 0);
            float rOut = radius - 1.2f;
            float rIn = radius - (major ? 7.0f : 3.8f);
            float vAt = vmin + frac * (vmax - vmin);
            if (redFrom > 0f && vAt >= redFrom) {
                pStroke.setColor(PaganiTheme.COL_CRIMSON);
            } else if (okHi > okLo && vAt >= okLo && vAt <= okHi) {
                pStroke.setColor(major ? PaganiTheme.COL_EMERALD : Color.argb(135, 58, 212, 159));
            } else {
                pStroke.setColor(major ? 0xFFE4ECF4 : Color.argb(95, 156, 168, 184));
            }
            pStroke.setStrokeWidth(major ? 1.6f : 0.9f);
            c.drawLine(cx + ca * rIn, cy + sa * rIn, cx + ca * rOut, cy + sa * rOut, pStroke);
        }
        pStroke.setStrokeCap(Paint.Cap.ROUND);

        float frac = hasData ? Math.max(0f, Math.min(1f, (val - vmin) / Math.max(0.001f, vmax - vmin))) : 0f;
        String valStr = formatVal(val, dec, false);
        pText.setTextSize(13f);
        pText.setColor(alertCol != 0 ? 0xFFFF4A5A : 0xFFFFFFFF);
        c.drawText(valStr + " " + unit, cx, cy + radius * 0.56f, pText);

        PaganiTheme.drawHypercarNeedle(c, cx, cy, radius - 4.5f, startDeg + frac * sweepDeg,
                needleCol, 5.0f, pFill, pStroke);
    }

    private void drawHcDynPod(Canvas c, Spec sp, RectF r) {
        int idx = sp.idx;
        float val = specDispVal(idx, displayVals[idx]);
        float maxV = specMaxV(sp);
        boolean pressed = (pressedId == idx);
        PaganiTheme.drawPaganiPlate(c, r, pressed, 0, false, pFill, pStroke);

        float pad = 11f;
        float iw = r.width() - pad * 2f;

        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(8.5f);
        pText.setColor(0xFF7D8896);
        c.drawText(specLabel(sp), r.left + pad, r.top + 16f, pText);

        String valStr = formatVal(val, sp.dec, false);
        pText.setTextSize(23f);
        pText.setColor(0xFFFFFFFF);
        float baseY = r.top + 43f;
        c.drawText(valStr, r.left + pad, baseY, pText);
        float vw = pText.measureText(valStr);

        pText.setTextSize(10f);
        pText.setColor(0xFF8C98A6);
        c.drawText(specUnit(sp), r.left + pad + vw + 4f, baseY - 1f, pText);

        float frac = hasData ? Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, maxV - sp.minV))) : 0f;
        PaganiTheme.drawSegmentedBar(c, r.left + pad, r.bottom - 13f, iw, 5.0f, frac, 14, 0.82f, 0xFFEEF4FA, pFill);
    }

    private void drawHcMatrixCard(Canvas c, Spec sp, RectF r) {
        int idx = sp.idx;
        float val = specDispVal(idx, displayVals[idx]);
        float raw = specDispVal(idx, targetVals[idx]);
        boolean pressed = (pressedId == idx);

        int accent = 0xFFE4ECF4;
        int valCol = 0xFFFFFFFF;
        int alertCol = 0;
        if (hasData) {
            if ((idx == 12 || idx == 13) && Math.abs(raw) > 10f) {
                accent = PaganiTheme.COL_AMBER;
                valCol = 0xFFFFD074;
            } else if (idx == 14 && raw > 45f) {
                accent = PaganiTheme.COL_CRIMSON;
                valCol = 0xFFFF6874;
            } else if (idx == 10 && raw > 800f) {
                accent = PaganiTheme.COL_CRIMSON;
                valCol = 0xFFFF6874;
                alertCol = PaganiTheme.COL_CRIMSON;
            }
        }

        PaganiTheme.drawPaganiPlate(c, r, pressed, alertCol, false, pFill, pStroke);

        boolean spacious = (r.height() > 86f);
        float pad = spacious ? 16f : 11f;
        float iw = r.width() - pad * 2f;

        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(spacious ? 10.5f : 8.5f);
        pText.setColor(0xFF7D8896);
        c.drawText(specLabel(sp), r.left + pad, r.top + (spacious ? 22f : 15f), pText);

        // Live hvid/titanium sparkline til højre
        float spW = spacious ? Math.min(180f, iw * 0.44f) : 54f;
        float spH = spacious ? Math.min(46f, r.height() * 0.38f) : 18f;
        float spX = r.right - pad - spW;
        float spY = r.top + (spacious ? 24f : 14f);
        int sc = sparkCounts[idx];
        pStroke.setShader(null);
        if (sc >= 2) {
            float hMin = sparklines[idx][0], hMax = sparklines[idx][0];
            for (int k = 1; k < sc; k++) {
                float hv = sparklines[idx][k];
                if (hv < hMin) hMin = hv;
                if (hv > hMax) hMax = hv;
            }
            float span = Math.max(0.5f, hMax - hMin);
            tmpPath.reset();
            float lastPy = spY + spH * 0.5f;
            for (int k = 0; k < sc; k++) {
                float px = spX + (k / (float) (sc - 1)) * spW;
                float py = spY + spH - ((sparklines[idx][k] - hMin) / span) * spH;
                if (k == 0) tmpPath.moveTo(px, py);
                else tmpPath.lineTo(px, py);
                lastPy = py;
            }
            pStroke.setColor(Color.argb(195, Color.red(accent), Color.green(accent), Color.blue(accent)));
            pStroke.setStrokeWidth(spacious ? 1.8f : 1.4f);
            c.drawPath(tmpPath, pStroke);
            pFill.setShader(null);
            pFill.setColor(0xFFFFFFFF);
            c.drawCircle(spX + spW, lastPy, spacious ? 2.6f : 1.8f, pFill);
        } else {
            pStroke.setColor(Color.argb(65, 168, 180, 196));
            pStroke.setStrokeWidth(1.0f);
            c.drawLine(spX + 4f, spY + spH * 0.5f, spX + spW, spY + spH * 0.5f, pStroke);
        }

        // Skarpt hvidt tal + enhed
        String valStr = formatVal(val, sp.dec, sp.bipolar);
        pText.setTextSize(spacious ? 34f : 19f);
        pText.setColor(valCol);
        float baseY = spacious ? (r.top + r.height() * 0.62f) : (r.top + 38f);
        c.drawText(valStr, r.left + pad, baseY, pText);
        float vw = pText.measureText(valStr);

        pText.setTextSize(spacious ? 13f : 10f);
        pText.setColor(0xFF8C98A6);
        c.drawText(specUnit(sp), r.left + pad + vw + 5f, baseY - 1f, pText);

        // Nederste segment-bar eller center-zero balancebar
        float barY = spacious ? (r.bottom - 16f) : (r.bottom - 8.5f);
        float barH = spacious ? 5.5f : 2.8f;
        if (sp.bipolar) {
            pFill.setShader(null);
            pFill.setColor(Color.argb(34, 175, 190, 208));
            tmpRect.set(r.left + pad, barY, r.left + pad + iw, barY + barH);
            c.drawRoundRect(tmpRect, 1.2f, 1.2f, pFill);

            float midX = r.left + pad + iw * 0.5f;
            pFill.setColor(Color.argb(145, 232, 240, 248));
            c.drawRect(midX - 0.6f, barY - 2f, midX + 0.6f, barY + barH + 2f, pFill);
            if (hasData) {
                float frac = Math.max(-1f, Math.min(1f, val / Math.max(0.001f, sp.maxV)));
                float fw = Math.abs(frac) * (iw * 0.5f);
                if (fw > 1f) {
                    float bx = (frac >= 0f) ? midX : (midX - fw);
                    pFill.setColor(accent);
                    tmpRect.set(bx, barY, bx + fw, barY + barH);
                    c.drawRoundRect(tmpRect, 1.2f, 1.2f, pFill);
                }
            }
        } else {
            float frac = hasData ? Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, sp.maxV - sp.minV))) : 0f;
            PaganiTheme.drawSegmentedBar(c, r.left + pad, barY, iw, barH, frac,
                    16, (idx == 10) ? 0.88f : 1.1f, accent, pFill);
        }
    }

    private void drawHcObdBar(Canvas c, RectF r) {
        boolean pressed = (pressedId == OBD_CARD_ID);
        int alertCol = (obdState == 2) ? PaganiTheme.COL_CRIMSON : 0;
        int accent;
        String statusTxt;
        if (obdState == 2) {
            accent = PaganiTheme.COL_CRIMSON;
            statusTxt = obdFaultCount + " AKTIVE FEJL · TRYK FOR DETALJER";
        } else if (obdState == 1) {
            accent = PaganiTheme.COL_EMERALD;
            statusTxt = "SYSTEM OK · 0 FEJL · 7 MODULER";
        } else {
            accent = 0xFFE4ECF4;
            statusTxt = AppLocale.s(AppLocale.K_OBD_READY);
        }

        PaganiTheme.drawPaganiPlate(c, r, pressed, alertCol, false, pFill, pStroke);

        // MIL motor-ikon til venstre
        float ix = r.left + 14f;
        float iy = r.centerY() - 8f;
        pStroke.setShader(null);
        pStroke.setColor(accent);
        pStroke.setStrokeWidth(1.7f);
        tmpPath.reset();
        tmpPath.moveTo(ix + 3f, iy + 3f);
        tmpPath.lineTo(ix + 16f, iy + 3f);
        tmpPath.lineTo(ix + 18f, iy + 6f);
        tmpPath.lineTo(ix + 21f, iy + 6f);
        tmpPath.lineTo(ix + 21f, iy + 13f);
        tmpPath.lineTo(ix + 18f, iy + 13f);
        tmpPath.lineTo(ix + 16f, iy + 16f);
        tmpPath.lineTo(ix + 5f, iy + 16f);
        tmpPath.lineTo(ix + 3f, iy + 13f);
        tmpPath.close();
        c.drawPath(tmpPath, pStroke);
        c.drawLine(ix + 6f, iy, ix + 13f, iy, pStroke);
        c.drawLine(ix + 9.5f, iy, ix + 9.5f, iy + 3f, pStroke);
        c.drawLine(ix, iy + 6f, ix, iy + 13f, pStroke);
        c.drawLine(ix, iy + 9.5f, ix + 3f, iy + 9.5f, pStroke);

        float tx = ix + 30f;
        pText.setTypeface(PaganiTheme.TF_SANS_BOLD);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(11.5f);
        pText.setColor(0xFFFFFFFF);
        c.drawText(AppLocale.s(AppLocale.K_OBD_TITLE), tx, r.top + 20f, pText);

        pText.setTextSize(9.5f);
        pText.setColor(accent);
        c.drawText(statusTxt, tx, r.top + 35.5f, pText);

        pText.setTextSize(18f);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setColor(pressed ? 0xFFFFFFFF : 0xFF9AA6B4);
        c.drawText("›", r.right - 22f, r.centerY() + 6f, pText);
    }

    private void drawHeroDial(Canvas c, Spec sp, RectF r) {
        int idx = sp.idx;
        float val = specDispVal(idx, displayVals[idx]);
        float raw = specDispVal(idx, targetVals[idx]);
        float maxV = specMaxV(sp);
        boolean pressed = (pressedId == idx);

        boolean hc = false;
        int alertCol = 0;
        int arcCol = hc ? 0xFFE6C687 : 0xFF4AD8FF;
        int valCol = hc ? 0xFFFAF3E3 : 0xFFF5FAFF;
        if (hasData) {
            if (idx == 0 && raw >= 6000f) {
                arcCol = hc ? 0xFFE63946 : 0xFFFF5858;
                valCol = hc ? 0xFFFF7A82 : 0xFFFF8080;
            } else if (idx == 1) {
                if (raw > HIGH_TEMP_THRESHOLD) {
                    alertCol = hc ? 0xFFE63946 : 0xFFFF4848;
                    arcCol = hc ? 0xFFE63946 : 0xFFFF4D4D;
                    valCol = hc ? 0xFFFF7A82 : 0xFFFF6B6B;
                } else if (raw < 65f) {
                    arcCol = hc ? 0xFFC6B28D : 0xFF58B2FF;
                }
            } else if (idx == 2) {
                if (raw < 11.8f) {
                    alertCol = hc ? 0xFFE63946 : 0xFFFF4848;
                    arcCol = hc ? 0xFFE63946 : 0xFFFF4D4D;
                    valCol = hc ? 0xFFFF7A82 : 0xFFFF6B6B;
                } else if (raw > 15.0f) {
                    arcCol = hc ? 0xFFE8943A : 0xFFFFB74D;
                    valCol = hc ? 0xFFF5C07A : 0xFFFFD080;
                } else {
                    arcCol = hc ? 0xFF67C898 : 0xFF3CE6B5;
                }
            }
        }

        drawGlassShell(c, r, pressed, alertCol, true);

        float cx = r.centerX();
        float cy = r.top + r.height() * 0.56f;
        float radius = Math.min(r.width() * 0.34f, r.height() * 0.40f);

        // Diskret radial glød
        setFillShader(new RadialGradient(
                cx, cy, Math.max(1f, radius * 1.35f),
                Color.argb(hasData ? (hc ? 28 : 34) : 12, Color.red(arcCol), Color.green(arcCol), Color.blue(arcCol)),
                Color.argb(0, Color.red(arcCol), Color.green(arcCol), Color.blue(arcCol)),
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, radius * 1.35f, pFill);
        pFill.setShader(null);

        // Titel øverst
        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(10.5f);
        pText.setTextAlign(Paint.Align.CENTER);
        pText.setColor(alertCol != 0 ? 0xFFFF8E8E : (hc ? 0xFFB9A27C : 0xFF8AA6CE));
        c.drawText(specLabel(sp), cx, r.top + 17f, pText);

        // 240° bue-ur
        float startDeg = 150f;
        float sweepDeg = 240f;
        tmpRect.set(cx - radius, cy - radius, cx + radius, cy + radius);

        int numTicks = hc ? 36 : 24;
        for (int t = 0; t <= numTicks; t++) {
            float frac = t / (float) numTicks;
            double ang = Math.toRadians(startDeg + frac * sweepDeg);
            boolean major = (t % 6 == 0);
            float rOut = radius + (hc ? 4.6f : 4.5f);
            float rIn = radius + (hc ? (major ? 0.0f : 2.0f) : (major ? 0.8f : 2.2f));
            float x1 = cx + (float) Math.cos(ang) * rIn;
            float y1 = cy + (float) Math.sin(ang) * rIn;
            float x2 = cx + (float) Math.cos(ang) * rOut;
            float y2 = cy + (float) Math.sin(ang) * rOut;
            boolean redZ = (idx == 0 && frac >= 6f / 7f) || (idx == 1 && frac >= (105f - 40f) / 80f);
            if (redZ) {
                pStroke.setColor(Color.argb(major ? 195 : 110, 235, 62, 72));
            } else if (hc) {
                pStroke.setColor(Color.argb(major ? 170 : 72, 232, 198, 134));
            } else {
                pStroke.setColor(Color.argb(major ? 115 : 52, 140, 188, 240));
            }
            pStroke.setStrokeWidth(major ? 1.4f : 0.85f);
            c.drawLine(x1, y1, x2, y2, pStroke);
        }

        // Baggrundsspor
        pStroke.setColor(hc ? Color.argb(42, 178, 142, 84) : Color.argb(42, 115, 160, 224));
        pStroke.setStrokeWidth(hc ? 4.4f : 5.0f);
        c.drawArc(tmpRect, startDeg, sweepDeg, false, pStroke);

        // Rødzone-markering
        if (idx == 0) {
            pStroke.setColor(Color.argb(hc ? 110 : 88, 230, 58, 68));
            c.drawArc(tmpRect, startDeg + (6f / 7f) * sweepDeg, (1f / 7f) * sweepDeg, false, pStroke);
        } else if (idx == 1) {
            float rzF = (105f - 40f) / 80f;
            pStroke.setColor(Color.argb(hc ? 115 : 96, 230, 58, 68));
            c.drawArc(tmpRect, startDeg + rzF * sweepDeg, (1f - rzF) * sweepDeg, false, pStroke);
        }

        // Aktiv bue + Pagani ydre kronometer-viser / spids-punkt
        float frac = hasData ? Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, maxV - sp.minV))) : 0f;
        if (frac > 0.005f) {
            float span = sweepDeg * frac;
            pStroke.setColor(Color.argb(hc ? 68 : 72, Color.red(arcCol), Color.green(arcCol), Color.blue(arcCol)));
            pStroke.setStrokeWidth(hc ? 9.0f : 9.5f);
            c.drawArc(tmpRect, startDeg, span, false, pStroke);

            pStroke.setColor(arcCol);
            pStroke.setStrokeWidth(4.4f);
            c.drawArc(tmpRect, startDeg, span, false, pStroke);

            double tipAng = Math.toRadians(startDeg + span);
            float tx = cx + (float) Math.cos(tipAng) * radius;
            float ty = cy + (float) Math.sin(tipAng) * radius;
            pFill.setColor(0xFFF4FDFF);
            c.drawCircle(tx, ty, 2.8f, pFill);
        }

        // Centralt tal + enhed
        String valStr = formatVal(val, sp.dec, sp.bipolar);
        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(valStr.length() <= 4 ? (hc ? 28f : 29f) : (hc ? 23f : 24f));
        pText.setColor(valCol);
        pText.setTextAlign(Paint.Align.CENTER);
        c.drawText(valStr, cx, cy + 7f, pText);

        pText.setTextSize(11f);
        pText.setColor(hc ? 0xFFA9926C : 0xFF7492BA);
        c.drawText(specUnit(sp), cx, cy + 23f, pText);

        // Min / Max skala
        pText.setTypeface(hc ? PaganiTheme.TF_SERIF : Typeface.SANS_SERIF);
        pText.setTextSize(9.5f);
        pText.setColor(hc ? 0xFF786649 : 0xFF4F6A90);
        String lo = (idx == 0) ? "0" : (sp.dec == 0 ? String.format("%.0f", sp.minV) : String.format("%.0fV", sp.minV));
        String hi = (idx == 0) ? "7k" : (sp.dec == 0 ? String.format("%.0f", maxV) : String.format("%.0fV", maxV));
        c.drawText(lo, cx - radius + 7f, cy + radius * 0.72f, pText);
        c.drawText(hi, cx + radius - 7f, cy + radius * 0.72f, pText);
    }

    private void drawTelemetryCard(Canvas c, Spec sp, RectF r) {
        int idx = sp.idx;
        float val = specDispVal(idx, displayVals[idx]);
        float raw = specDispVal(idx, targetVals[idx]);
        float maxV = specMaxV(sp);
        boolean pressed = (pressedId == idx);
        boolean hc = hypercarMode;

        int accent = hc ? 0xFFE6C687 : 0xFF4AD8FF;
        int valCol = hc ? 0xFFFAF3E3 : 0xFFF2F8FF;
        if (hasData) {
            if ((idx == 12 || idx == 13) && Math.abs(raw) > 10f) {
                accent = hc ? 0xFFE8943A : 0xFFFFB74D;
                valCol = hc ? 0xFFF5C07A : 0xFFFFD080;
            } else if (idx == 14 && raw > 45f) {
                accent = hc ? 0xFFE63946 : 0xFFFF6B6B;
                valCol = hc ? 0xFFFF7A82 : 0xFFFF8080;
            } else if (idx == 10 && raw > 800f) {
                accent = hc ? 0xFFE63946 : 0xFFFF6B6B;
                valCol = hc ? 0xFFFF7A82 : 0xFFFF8080;
            }
        }

        drawGlassShell(c, r, pressed, 0, false);

        float padL = 12f, padR = 12f;
        float innerW = r.width() - padL - padR;

        // Micro-label
        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(hc ? 9.5f : 10f);
        pText.setColor(hc ? 0xFFA89472 : 0xFF7D99C2);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText(specLabel(sp), r.left + padL, r.top + 18f, pText);

        // Mini-sparkline øverst til højre
        float spW = 40f, spH = 13f;
        float spX = r.right - padR - spW;
        float spY = r.top + 8f;
        int sc = sparkCounts[idx];
        if (sc >= 2) {
            float hMin = sparklines[idx][0], hMax = sparklines[idx][0];
            for (int k = 1; k < sc; k++) {
                float hv = sparklines[idx][k];
                if (hv < hMin) hMin = hv;
                if (hv > hMax) hMax = hv;
            }
            float span = Math.max(0.5f, hMax - hMin);
            tmpPath.reset();
            for (int k = 0; k < sc; k++) {
                float px = spX + (k / (float) (sc - 1)) * spW;
                float py = spY + spH - ((sparklines[idx][k] - hMin) / span) * spH;
                if (k == 0) tmpPath.moveTo(px, py);
                else tmpPath.lineTo(px, py);
            }
            pStroke.setColor(Color.argb(180, Color.red(accent), Color.green(accent), Color.blue(accent)));
            pStroke.setStrokeWidth(1.3f);
            c.drawPath(tmpPath, pStroke);
        } else {
            pStroke.setColor(hc ? Color.argb(85, 196, 162, 102) : Color.argb(85, 115, 160, 224));
            pStroke.setStrokeWidth(1.2f);
            c.drawLine(spX + 10f, spY + 11f, spX + 18f, spY + 5f, pStroke);
            c.drawLine(spX + 18f, spY + 5f, spX + 26f, spY + 8f, pStroke);
            c.drawLine(spX + 26f, spY + 8f, spX + 36f, spY + 2f, pStroke);
        }

        // Værdi + enhed
        String valStr = formatVal(val, sp.dec, sp.bipolar);
        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(hc ? 22f : 23f);
        pText.setColor(valCol);
        float baseline = r.top + r.height() * 0.63f;
        c.drawText(valStr, r.left + padL, baseline, pText);
        float vw = pText.measureText(valStr);

        pText.setTextSize(11f);
        pText.setColor(hc ? 0xFFA38C66 : 0xFF6E8AB2);
        c.drawText(specUnit(sp), r.left + padL + vw + 5f, baseline - 1f, pText);

        // Præcisions-bar
        float barY = r.bottom - 10f;
        float barH = hc ? 2.4f : 2.6f;
        pFill.setColor(hc ? Color.argb(38, 178, 142, 84) : Color.argb(36, 130, 175, 235));
        tmpRect.set(r.left + padL, barY, r.left + padL + innerW, barY + barH);
        c.drawRoundRect(tmpRect, 1.2f, 1.2f, pFill);

        if (hasData) {
            if (sp.bipolar) {
                float midX = r.left + padL + innerW * 0.5f;
                pFill.setColor(hc ? Color.argb(130, 235, 206, 148) : Color.argb(110, 175, 210, 255));
                c.drawRect(midX - 0.6f, barY - 2f, midX + 0.6f, barY + barH + 2f, pFill);
                float frac = Math.max(-1f, Math.min(1f, val / Math.max(0.001f, maxV)));
                float fw = Math.abs(frac) * (innerW * 0.5f);
                if (fw > 1f) {
                    float bx = (frac >= 0f) ? midX : (midX - fw);
                    pFill.setColor(accent);
                    tmpRect.set(bx, barY, bx + fw, barY + barH);
                    c.drawRoundRect(tmpRect, 1.2f, 1.2f, pFill);
                }
            } else {
                float frac = Math.max(0f, Math.min(1f, (val - sp.minV) / Math.max(0.001f, maxV - sp.minV)));
                float fw = innerW * frac;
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
        }
    }

    private void drawObdCard(Canvas c, RectF r) {
        boolean pressed = (pressedId == OBD_CARD_ID);
        boolean hc = hypercarMode;
        int alertCol = (obdState == 2) ? (hc ? 0xFFE63946 : 0xFFFF4D4D) : 0;
        int accent, titleCol;
        String mainTxt, subTxt;
        if (obdState == 2) {
            accent = hc ? 0xFFE63946 : 0xFFFF5858;
            titleCol = hc ? 0xFFFF8088 : 0xFFFF8080;
            mainTxt = obdFaultCount + " DTC";
            subTxt = AppLocale.s(AppLocale.K_OBD_FAULTS);
        } else if (obdState == 1) {
            accent = hc ? 0xFF67C898 : 0xFF3CE6B5;
            titleCol = hc ? 0xFF82DDB0 : 0xFF5AF0C4;
            mainTxt = AppLocale.s(AppLocale.K_OBD_ALL_OK);
            subTxt = "0 DTC · 7 MOD";
        } else {
            accent = hc ? 0xFFE6C687 : 0xFF4AD8FF;
            titleCol = hc ? 0xFFFAF3E3 : 0xFFF2F8FF;
            mainTxt = "OBD DTC";
            subTxt = AppLocale.s(AppLocale.K_OBD_SCAN_ALL);
        }

        drawGlassShell(c, r, pressed, alertCol, false);

        float padL = 12f, padR = 12f;
        float innerW = r.width() - padL - padR;

        pText.setTypeface(hc ? PaganiTheme.TF_SERIF_BOLD : tfBold);
        pText.setTextSize(hc ? 9.5f : 10f);
        pText.setColor(alertCol != 0 ? 0xFFFF9090 : (hc ? 0xFFB69E76 : 0xFF8AA6CE));
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText("DIAGNOSE", r.left + padL, r.top + 18f, pText);

        pText.setTextSize(15f);
        pText.setColor(pressed ? accent : Color.argb(185, Color.red(accent), Color.green(accent), Color.blue(accent)));
        pText.setTextAlign(Paint.Align.RIGHT);
        c.drawText("›", r.right - padR, r.top + 19f, pText);

        // Vektor MIL / motor-diagnose ikon
        float ix = r.left + padL + 2f;
        float iy = r.top + r.height() * 0.41f;
        pStroke.setColor(accent);
        pStroke.setStrokeWidth(1.6f);
        tmpPath.reset();
        tmpPath.moveTo(ix + 3f, iy + 3f);
        tmpPath.lineTo(ix + 16f, iy + 3f);
        tmpPath.lineTo(ix + 18f, iy + 6f);
        tmpPath.lineTo(ix + 21f, iy + 6f);
        tmpPath.lineTo(ix + 21f, iy + 13f);
        tmpPath.lineTo(ix + 18f, iy + 13f);
        tmpPath.lineTo(ix + 16f, iy + 16f);
        tmpPath.lineTo(ix + 5f, iy + 16f);
        tmpPath.lineTo(ix + 3f, iy + 13f);
        tmpPath.close();
        c.drawPath(tmpPath, pStroke);
        c.drawLine(ix + 6f, iy, ix + 13f, iy, pStroke);
        c.drawLine(ix + 9.5f, iy, ix + 9.5f, iy + 3f, pStroke);
        c.drawLine(ix, iy + 6f, ix, iy + 13f, pStroke);
        c.drawLine(ix, iy + 9.5f, ix + 3f, iy + 9.5f, pStroke);

        float tx = ix + 28f;
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setTextSize(hc ? 15f : 16f);
        pText.setColor(titleCol);
        c.drawText(mainTxt, tx, r.top + r.height() * 0.53f, pText);

        pText.setTextSize(9f);
        pText.setColor(hc ? 0xFF9E8B6C : 0xFF6E8AB2);
        c.drawText(subTxt, tx, r.top + r.height() * 0.71f, pText);

        // Nederste accent-stribe
        float barY = r.bottom - 10f;
        float barH = hc ? 2.4f : 2.6f;
        setFillShader(new LinearGradient(
                r.left + padL, 0f, r.right - padR, 0f,
                Color.argb(pressed ? 195 : 125, Color.red(accent), Color.green(accent), Color.blue(accent)),
                Color.argb(28, Color.red(accent), Color.green(accent), Color.blue(accent)),
                Shader.TileMode.CLAMP));
        tmpRect.set(r.left + padL, barY, r.left + padL + innerW, barY + barH);
        c.drawRoundRect(tmpRect, 1.2f, 1.2f, pFill);
        pFill.setShader(null);
    }
}
