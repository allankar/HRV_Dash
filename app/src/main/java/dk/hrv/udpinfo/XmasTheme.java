package dk.hrv.udpinfo;

import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.ClipDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.view.Gravity;

/**
 * Festligt jule-tema ('xmas' — Rudolf HR-V / Julemandens Slæde).
 * Rene vektorer på ren #000000 / vinternat-baggrund uden ekstra bitmaps eller native Shaders.
 */
public final class XmasTheme {

    public static final Typeface TF_BOLD = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD);
    public static final Typeface TF_NORM = Typeface.SANS_SERIF;

    public static final int COL_BG        = 0xFF030812;
    public static final int COL_CAR_BG    = 0xFF000000;
    public static final int COL_RED       = 0xFFD92638;
    public static final int COL_RED_BRIGHT= 0xFFFF384A;
    public static final int COL_PINE      = 0xFF145A36;
    public static final int COL_GREEN     = 0xFF2ECC71;
    public static final int COL_GOLD      = 0xFFFFD166;
    public static final int COL_AMBER     = 0xFFF5A623;
    public static final int COL_SNOW      = 0xFFF4FAFF;
    public static final int COL_ICE       = 0xFF88D8FF;
    public static final int COL_MUTED     = 0xFF9AB4CC;
    public static final int COL_CARD_BG   = 0xFF0A1422;
    public static final int COL_DIM_SEG   = 0xFF1C2B3D;

    private static final int[] BULB_COLS = {
        0xFFFF3B4D, // rød
        0xFFFFD166, // guld
        0xFF2ECC71, // gran-grøn
        0xFF56D8FF  // isblå
    };

    private static final RectF sRect = new RectF();
    private static final Path sPath = new Path();

    private XmasTheme() {}

    /** Tegner en hyggelig blinkende julelyskæde langs toppen. */
    public static void drawGarland(Canvas c, float w, float topY, int bulbs, long nowMs, Paint pFill, Paint pStroke) {
        if (bulbs < 4 || w <= 20f) return;
        float step = w / (float) bulbs;
        pStroke.setShader(null);
        pStroke.setColor(0xFF1E6E42);
        pStroke.setStrokeWidth(2.0f);

        // Guirlande-bue
        sPath.reset();
        sPath.moveTo(0f, topY);
        for (int i = 0; i < bulbs; i++) {
            float x0 = i * step;
            float x1 = (i + 1) * step;
            float xm = (x0 + x1) * 0.5f;
            sPath.quadTo(xm, topY + 11f, x1, topY);
        }
        c.drawPath(sPath, pStroke);

        // Blinkende pærer (blød fase-skift hvert 450 ms)
        int phase = (int) ((nowMs / 450L) % 2L);
        pFill.setShader(null);
        for (int i = 0; i < bulbs; i++) {
            float bx = (i + 0.5f) * step;
            float by = topY + 8.5f;
            int col = BULB_COLS[i % BULB_COLS.length];
            boolean bright = ((i + phase) % 2 == 0);
            int r = Color.red(col), g = Color.green(col), b = Color.blue(col);

            // Ydre glød
            pFill.setColor(Color.argb(bright ? 72 : 24, r, g, b));
            c.drawCircle(bx, by, bright ? 9.5f : 6.0f, pFill);

            // Selve pæren
            pFill.setColor(Color.argb(bright ? 255 : 155, r, g, b));
            c.drawCircle(bx, by, 3.6f, pFill);

            // Lille hvid refleks på tændt pære
            if (bright) {
                pFill.setColor(0xCCFFFFFF);
                c.drawCircle(bx - 1.0f, by - 1.0f, 1.2f, pFill);
            }
        }
    }

    /** Tegner blidt dalende snefnug (deterministisk uden allokeringer). */
    public static void drawSnowfall(Canvas c, float w, float h, int count, long nowMs, Paint pFill) {
        float t = (nowMs % 600000L) / 1000f;
        pFill.setShader(null);
        for (int i = 0; i < count; i++) {
            // Deterministisk spredning pr. snefnug
            float seedX = ((i * 97 + 23) % 100) / 100f;
            float seedY = ((i * 53 + 11) % 100) / 100f;
            float speed = 16f + (i % 5) * 6.5f;
            float sway = (float) Math.sin(t * (1.1f + (i % 4) * 0.35f) + i * 1.7f) * (7f + (i % 3) * 4f);
            float sx = (seedX * w + sway + w) % w;
            float sy = (seedY * h + t * speed) % h;
            float rad = 1.4f + (i % 3) * 0.9f;
            int alpha = 105 + (i % 4) * 35;
            pFill.setColor(Color.argb(alpha, 240, 248, 255));
            c.drawCircle(sx, sy, rad, pFill);
        }
    }

    /** Festligt julekort med rød/grøn/guld-kant og en lille guld-stjerne i hjørnet. */
    public static void drawXmasCard(
            Canvas c, RectF r, int accentCol, boolean active, int alertCol,
            Paint pFill, Paint pStroke) {
        int col = (alertCol != 0) ? alertCol : (active ? COL_GOLD : accentCol);
        pFill.setShader(null);
        if (alertCol != 0) {
            pFill.setColor(0xE828090E);
        } else if (active) {
            pFill.setColor(0xE8132638);
        } else {
            pFill.setColor(0xE2091524);
        }
        c.drawRoundRect(r, 9f, 9f, pFill);

        // Farvet venstre jule-bånd
        pFill.setColor(col);
        sRect.set(r.left, r.top + 4f, r.left + 4.5f, r.bottom - 4f);
        c.drawRoundRect(sRect, 2.2f, 2.2f, pFill);

        // Diskret sne-hvid topkant
        pFill.setColor(0x55F4FAFF);
        c.drawRect(r.left + 10f, r.top + 0.5f, r.right - 10f, r.top + 2.0f, pFill);

        pStroke.setShader(null);
        pStroke.setStrokeWidth(alertCol != 0 ? 1.5f : 1.1f);
        pStroke.setColor(Color.argb(alertCol != 0 ? 220 : (active ? 200 : 120),
                Color.red(col), Color.green(col), Color.blue(col)));
        c.drawRoundRect(r, 9f, 9f, pStroke);
    }

    /** Baggrund + top-guirlande + sne til Sensorer / Forbrug / Graf. */
    public static void drawPageFrame(
            Canvas c, float w, float h, String title, String rightTag,
            boolean warn, long nowMs, Paint pFill, Paint pStroke, Paint pText) {
        c.drawColor(COL_BG);
        drawSnowfall(c, w, h, 22, nowMs, pFill);
        drawGarland(c, w, 2f, 18, nowMs, pFill, pStroke);

        // Diskret header-tekst under guirlanden
        pText.setTypeface(TF_BOLD);
        pText.setTextSize(10f);
        pText.setTextAlign(Paint.Align.LEFT);
        pText.setColor(warn ? COL_RED_BRIGHT : COL_GOLD);
        c.drawText("★ " + title, 14f, 25f, pText);

        if (rightTag != null && rightTag.length() > 0) {
            pText.setTextAlign(Paint.Align.RIGHT);
            pText.setColor(COL_SNOW);
            c.drawText(rightTag + " ❄", w - 14f, 25f, pText);
        }
    }

    /** Jule-segmentbar (skifter mellem guld/grøn/rød eller bolsjefarvet). */
    public static void drawFestiveBar(
            Canvas c, float x, float y, float w, float h,
            float frac, int segments, boolean candyCane, int activeCol, Paint pFill) {
        if (segments <= 0 || w <= 2f) return;
        float f = Math.max(0f, Math.min(1f, frac));
        float gap = 2.0f;
        float sw = Math.max(2.0f, (w - gap * (segments - 1)) / (float) segments);
        int lit = Math.round(f * segments);

        pFill.setShader(null);
        for (int i = 0; i < segments; i++) {
            float sx = x + i * (sw + gap);
            if (i < lit) {
                if (candyCane) {
                    pFill.setColor((i % 2 == 0) ? COL_RED_BRIGHT : COL_SNOW);
                } else {
                    pFill.setColor(activeCol != 0 ? activeCol : COL_GOLD);
                }
            } else {
                pFill.setColor(COL_DIM_SEG);
            }
            sRect.set(sx, y, sx + sw, y + h);
            c.drawRoundRect(sRect, 1.5f, 1.5f, pFill);
        }
    }

    /** Top-fane knapper i julestil (Nisserød / Grangrøn / Guld). */
    public static Drawable makeXmasTabDrawable(boolean active, int tabIndex) {
        int col = (tabIndex == 0) ? COL_RED : (tabIndex == 1 ? COL_PINE : 0xFFB87B14);
        GradientDrawable gd = new GradientDrawable();
        gd.setCornerRadius(10f);
        if (active) {
            gd.setColor(col);
            gd.setStroke(2, COL_GOLD);
        } else {
            gd.setColor(0xFF0A1422);
            gd.setStroke(1, Color.argb(120, 255, 209, 102));
        }
        LayerDrawable ld = new LayerDrawable(new Drawable[] { gd });
        ld.setLayerInset(0, 3, 4, 3, 4);
        return ld;
    }

    public static Drawable makeXmasButtonDrawable(int bgCol, int strokeCol) {
        GradientDrawable gd = new GradientDrawable();
        gd.setCornerRadius(9f);
        gd.setColor(bgCol);
        gd.setStroke(2, strokeCol);
        return gd;
    }

    public static Drawable makeXmasProgressDrawable() {
        GradientDrawable bg = new GradientDrawable();
        bg.setCornerRadius(3f);
        bg.setColor(0xFF142436);

        GradientDrawable prog = new GradientDrawable(
                GradientDrawable.Orientation.LEFT_RIGHT,
                new int[] { COL_RED_BRIGHT, COL_GOLD, COL_GREEN });
        prog.setCornerRadius(3f);
        ClipDrawable clip = new ClipDrawable(prog, Gravity.LEFT, ClipDrawable.HORIZONTAL);

        LayerDrawable ld = new LayerDrawable(new Drawable[] { bg, clip });
        ld.setId(0, android.R.id.background);
        ld.setId(1, android.R.id.progress);
        return ld;
    }
}
