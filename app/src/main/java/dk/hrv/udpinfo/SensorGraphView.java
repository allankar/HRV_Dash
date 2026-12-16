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
import android.view.View;

public class SensorGraphView extends View {

    private float[] values = new float[0];
    private int windowSeconds = 60;
    private String unit = "";
    private boolean hypercarMode = true;
    private boolean lcarsMode = false;
    private boolean xmasMode = false;

    private final Paint pFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pStroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pGrid = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pText = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF chartRect = new RectF();
    private final Path linePath = new Path();
    private final Path fillPath = new Path();
    private final Typeface tfBold = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD);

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

    public SensorGraphView(Context context) {
        super(context);
        init();
    }

    public SensorGraphView(Context context, AttributeSet attrs) {
        super(context, attrs);
        init();
    }

    private void init() {
        pFill.setStyle(Paint.Style.FILL);
        pStroke.setStyle(Paint.Style.STROKE);
        pStroke.setStrokeCap(Paint.Cap.ROUND);
        pStroke.setStrokeJoin(Paint.Join.ROUND);

        pGrid.setStyle(Paint.Style.STROKE);
        pGrid.setColor(Color.argb(42, 72, 122, 194));
        pGrid.setStrokeWidth(1.0f);
        pGrid.setPathEffect(new DashPathEffect(new float[] { 4f, 4f }, 0f));
    }

    public void setData(float[] data, int windowSec, String unitLabel) {
        this.values = (data != null) ? data : new float[0];
        this.windowSeconds = windowSec;
        this.unit = (unitLabel != null) ? unitLabel : "";
        invalidate();
    }

    private void setFillShader(Shader s) {
        pFill.setAlpha(255);
        pFill.setShader(s);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth();
        float h = getHeight();
        if (w <= 0f || h <= 0f) return;

        boolean hc = hypercarMode;
        boolean lc = lcarsMode;
        boolean xm = xmasMode;
        if (lc) {
            LcarsTheme.drawPageFrame(canvas, w, h, "LIVE TELEMETRI-GRAF", "SCAN ACTIVE", false, pFill, pText);
        } else if (xm) {
            XmasTheme.drawPageFrame(canvas, w, h, "LIVE JULE-GRAF", "SLÆDE-DATA", false, System.currentTimeMillis(), pFill, pStroke, pText);
        } else if (hc) {
            PaganiTheme.drawForgedCarbonBg(canvas, w, h, false, 0, pFill, pStroke);
        } else {
            // Obsidian baggrund + subtil bund-ambient-glød
            canvas.drawColor(0xFF02050B);
            setFillShader(new LinearGradient(0f, h, 0f, h - 32f,
                    Color.argb(24, 42, 168, 255), Color.argb(0, 42, 168, 255), Shader.TileMode.CLAMP));
            canvas.drawRect(0f, h - 32f, w, h, pFill);
            pFill.setShader(null);
        }

        float padLeft = (lc || xm) ? 74f : 68f;
        float padRight = (lc || xm) ? 22f : 18f;
        float padTop = xm ? 32f : (lc ? 26f : 14f);
        float padBottom = (lc || xm) ? 36f : 32f;

        float chartW = w - padLeft - padRight;
        float chartH = h - padTop - padBottom;
        if (chartW <= 10f || chartH <= 10f) return;

        chartRect.set(padLeft, padTop, w - padRight, h - padBottom);

        if (lc) {
            LcarsTheme.drawLcarsCard(canvas, chartRect, LcarsTheme.COL_ORANGE, false, 0, pFill, pStroke);
        } else if (xm) {
            XmasTheme.drawXmasCard(canvas, chartRect, XmasTheme.COL_RED, false, 0, pFill, pStroke);
        } else if (hc) {
            PaganiTheme.drawPaganiPlate(canvas, chartRect, false, 0, true, pFill, pStroke);
        } else {
            // Obsidian-glas grafkort
            setFillShader(new LinearGradient(padLeft, padTop, padLeft, chartRect.bottom,
                    Color.argb(215, 10, 18, 34), Color.argb(230, 5, 10, 20), Shader.TileMode.CLAMP));
            canvas.drawRoundRect(chartRect, 8f, 8f, pFill);
            pFill.setShader(null);

            pStroke.setColor(Color.argb(58, 82, 146, 224));
            pStroke.setStrokeWidth(1.0f);
            canvas.drawRoundRect(chartRect, 8f, 8f, pStroke);

            pStroke.setColor(Color.argb(38, 175, 225, 255));
            canvas.drawLine(padLeft + 10f, padTop + 0.5f, chartRect.right - 10f, padTop + 0.5f, pStroke);
        }

        // X-akse tidsmærker
        pText.setTypeface(lc ? LcarsTheme.TF_BOLD : (hc ? PaganiTheme.TF_SANS_BOLD : tfBold));
        pText.setTextSize(12f);
        pText.setColor(lc ? LcarsTheme.COL_GOLD : (hc ? 0xFF8E9BAC : 0xFF6E89B0));
        float xLabelY = lc ? (h - 20f) : (h - 10f);
        pText.setTextAlign(Paint.Align.LEFT);
        canvas.drawText(windowSeconds == 60 ? "-1 MIN" : "-5 MIN", padLeft + (lc ? 10f : 0f), xLabelY, pText);
        pText.setTextAlign(Paint.Align.CENTER);
        canvas.drawText(windowSeconds == 60 ? "-30 SEK" : "-2,5 MIN", padLeft + chartW * 0.5f, xLabelY, pText);
        pText.setColor(lc ? LcarsTheme.COL_CYAN : (hc ? 0xFFFFFFFF : 0xFF82DCFF));
        pText.setTextAlign(Paint.Align.RIGHT);
        canvas.drawText("NU", w - padRight, xLabelY, pText);

        if (values == null || values.length < 2) {
            pText.setTypeface(lc ? LcarsTheme.TF_BOLD : (hc ? PaganiTheme.TF_SANS : Typeface.SANS_SERIF));
            pText.setTextSize(15f);
            pText.setColor(lc ? LcarsTheme.COL_AMBER : (hc ? 0xFF7A889A : 0xFF7E9AC2));
            pText.setTextAlign(Paint.Align.CENTER);
            canvas.drawText("Indsamler live-data...", padLeft + chartW * 0.5f, padTop + chartH * 0.5f, pText);
            return;
        }

        float minVal = values[0];
        float maxVal = values[0];
        for (int i = 1; i < values.length; i++) {
            if (values[i] < minVal) minVal = values[i];
            if (values[i] > maxVal) maxVal = values[i];
        }

        float range = maxVal - minVal;
        if (range < 0.5f) {
            minVal -= 1.0f;
            maxVal += 1.0f;
        } else {
            float margin = range * 0.12f;
            minVal -= margin;
            maxVal += margin;
        }
        range = maxVal - minVal;

        // Vandrette (+ lodrette i black_solid/lcars) gitterlinjer og Y-akse tal
        pGrid.setColor(lc ? Color.argb(65, 255, 178, 59) : (hc ? Color.argb(38, 175, 190, 208) : Color.argb(42, 72, 122, 194)));
        pText.setTypeface(lc ? LcarsTheme.TF_BOLD : (hc ? PaganiTheme.TF_SANS_BOLD : tfBold));
        pText.setTextSize(13f);
        pText.setColor(lc ? LcarsTheme.COL_GOLD : (hc ? 0xFF9AA8BA : 0xFF8AA6CC));
        pText.setTextAlign(Paint.Align.RIGHT);
        int gridLines = 4;
        for (int i = 0; i <= gridLines; i++) {
            float ratio = (float) i / gridLines;
            float y = padTop + chartH - (ratio * chartH);
            if (i > 0 && i < gridLines) {
                canvas.drawLine(padLeft + (lc ? 12f : 4f), y, w - padRight - 4f, y, pGrid);
            }
            float val = minVal + (ratio * range);
            String label = (range < 10f) ? String.format("%.1f", val) : String.format("%.0f", val);
            canvas.drawText(label, padLeft - 8f, y + 4.5f, pText);
        }
        if (hc || lc) {
            pGrid.setColor(lc ? Color.argb(35, 153, 153, 255) : Color.argb(22, 175, 190, 208));
            for (int k = 1; k < 6; k++) {
                float vx = padLeft + (k / 6f) * chartW;
                canvas.drawLine(vx, padTop + 4f, vx, padTop + chartH - 4f, pGrid);
            }
        }

        // Kurve højrejusteret til "NU"
        linePath.reset();
        fillPath.reset();

        int n = values.length;
        float innerL = padLeft + (lc ? 12f : 4f);
        float innerR = w - padRight - 6f;
        float innerW = Math.max(10f, innerR - innerL);
        float stepX = innerW / (float) Math.max(1, windowSeconds - 1);
        float startX = innerR - ((n - 1) * stepX);
        if (startX < innerL) startX = innerL;

        float lastX = startX;
        float lastY = padTop + chartH - 2f;

        for (int i = 0; i < n; i++) {
            float x = startX + i * stepX;
            float norm = Math.max(0f, Math.min(1f, (values[i] - minVal) / range));
            float y = padTop + chartH - 4f - (norm * (chartH - 8f));
            if (i == 0) {
                linePath.moveTo(x, y);
                fillPath.moveTo(x, padTop + chartH - 1f);
                fillPath.lineTo(x, y);
            } else {
                linePath.lineTo(x, y);
                fillPath.lineTo(x, y);
            }
            lastX = x;
            lastY = y;
        }
        fillPath.lineTo(lastX, padTop + chartH - 1f);
        fillPath.close();

        if (lc || xm) {
            pFill.setShader(null);
            pFill.setColor(xm ? Color.argb(42, 255, 209, 102) : Color.argb(38, 102, 204, 255));
            canvas.drawPath(fillPath, pFill);

            pStroke.setColor(xm ? XmasTheme.COL_GOLD : LcarsTheme.COL_CYAN);
            pStroke.setStrokeWidth(2.6f);
            canvas.drawPath(linePath, pStroke);

            pFill.setColor(xm ? XmasTheme.COL_RED_BRIGHT : LcarsTheme.COL_ORANGE);
            canvas.drawCircle(lastX, lastY, 6.5f, pFill);
            pFill.setColor(LcarsTheme.COL_WHITE);
            canvas.drawCircle(lastX, lastY, 3.0f, pFill);
            return;
        }

        // Blød vertikal udfyldning (kølig titanium-sølv i black_solid, cyan i xray)
        setFillShader(new LinearGradient(0f, padTop, 0f, padTop + chartH,
                hc
                    ? new int[] { Color.argb(72, 224, 234, 246), Color.argb(26, 140, 156, 176), Color.argb(0, 16, 20, 26) }
                    : new int[] { Color.argb(86, 62, 206, 255), Color.argb(32, 34, 126, 232), Color.argb(0, 12, 36, 78) },
                new float[] { 0f, 0.65f, 1f },
                Shader.TileMode.CLAMP));
        canvas.drawPath(fillPath, pFill);
        pFill.setShader(null);

        // Ydre glød + skarp kerne
        pStroke.setColor(hc ? Color.argb(86, 220, 232, 246) : Color.argb(80, 68, 214, 255));
        pStroke.setStrokeWidth(6.0f);
        canvas.drawPath(linePath, pStroke);

        pStroke.setColor(hc ? 0xFFF4F8FC : 0xFF6BE2FF);
        pStroke.setStrokeWidth(2.4f);
        canvas.drawPath(linePath, pStroke);

        // Glødende live-punkt ved "NU" (racing-rød halo i black_solid, cyan i xray)
        setFillShader(new RadialGradient(lastX, lastY, 13f,
                hc
                    ? new int[] { Color.argb(235, 255, 76, 90), Color.argb(115, 255, 42, 60), Color.argb(0, 255, 42, 60) }
                    : new int[] { Color.argb(220, 150, 240, 255), Color.argb(90, 56, 204, 255), Color.argb(0, 56, 204, 255) },
                new float[] { 0f, 0.45f, 1f },
                Shader.TileMode.CLAMP));
        canvas.drawCircle(lastX, lastY, 13f, pFill);
        pFill.setShader(null);

        pFill.setColor(hc ? 0xFFFFFFFF : 0xFFF4FCFF);
        canvas.drawCircle(lastX, lastY, 3.6f, pFill);
    }
}
