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
 * Star Trek LCARS cockpit-design (3. tema: 'lcars').
 * Rene vektorformer på #000000 baggrund uden native Shader-allokeringer —
 * ekstra let på RAM og 100 % Android 4.0.4 (API 15) kompatibelt.
 */
public final class LcarsTheme {

    public static final Typeface TF_BOLD = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD);
    public static final Typeface TF_NORM = Typeface.SANS_SERIF;
    public static final Typeface TF_MONO = Typeface.MONOSPACE;

    public static final int COL_BG        = 0xFF000000;
    public static final int COL_ORANGE    = 0xFFFF9900;
    public static final int COL_AMBER     = 0xFFF5B23B;
    public static final int COL_GOLD      = 0xFFFFCC66;
    public static final int COL_PEACH     = 0xFFFFB070;
    public static final int COL_LAVENDER  = 0xFF9999FF;
    public static final int COL_VIOLET    = 0xFFCC99CC;
    public static final int COL_RUST      = 0xFFB04136;
    public static final int COL_RED       = 0xFFFF3848;
    public static final int COL_CYAN      = 0xFF66CCFF;
    public static final int COL_GREEN     = 0xFF6CE68A;
    public static final int COL_TEXT      = 0xFFFFE6B8;
    public static final int COL_MUTED     = 0xFF9E8B6E;
    public static final int COL_WHITE     = 0xFFFFFFFF;
    public static final int COL_PANEL_BG  = 0xFF070709;
    public static final int COL_DIM_SEG   = 0xFF2B2418;

    private static final Path sPath = new Path();
    private static final RectF sRect = new RectF();

    private LcarsTheme() {}

    /**
     * Tegner en klassisk LCARS-albue med ydre afrundet hjørne og indre konkav bue.
     * corner: 0=TL, 1=TR, 2=BL, 3=BR
     */
    public static void drawElbow(
            Canvas c, float x, float y, float w, float h,
            float armW, float barH, float outerR, float innerR,
            int corner, int color, Paint pFill) {
        pFill.setShader(null);
        pFill.setColor(color);
        sPath.reset();

        float oR = Math.min(outerR, Math.min(w * 0.5f, h * 0.5f));
        float iR = Math.min(innerR, Math.min(Math.max(0f, w - armW), Math.max(0f, h - barH)));

        if (corner == 0) {
            // Top-Left: vandret bjælke foroven, lodret søjle til venstre
            sPath.moveTo(x + w, y);
            sPath.lineTo(x + oR, y);
            sRect.set(x, y, x + oR * 2f, y + oR * 2f);
            sPath.arcTo(sRect, 270f, -90f, false);
            sPath.lineTo(x, y + h);
            sPath.lineTo(x + armW, y + h);
            sPath.lineTo(x + armW, y + barH + iR);
            if (iR > 0.5f) {
                sRect.set(x + armW, y + barH, x + armW + iR * 2f, y + barH + iR * 2f);
                sPath.arcTo(sRect, 180f, 90f, false);
            }
            sPath.lineTo(x + w, y + barH);
            sPath.close();
        } else if (corner == 1) {
            // Top-Right: vandret bjælke foroven, lodret søjle til højre
            sPath.moveTo(x, y);
            sPath.lineTo(x + w - oR, y);
            sRect.set(x + w - oR * 2f, y, x + w, y + oR * 2f);
            sPath.arcTo(sRect, 270f, 90f, false);
            sPath.lineTo(x + w, y + h);
            sPath.lineTo(x + w - armW, y + h);
            sPath.lineTo(x + w - armW, y + barH + iR);
            if (iR > 0.5f) {
                sRect.set(x + w - armW - iR * 2f, y + barH, x + w - armW, y + barH + iR * 2f);
                sPath.arcTo(sRect, 0f, -90f, false);
            }
            sPath.lineTo(x, y + barH);
            sPath.close();
        } else if (corner == 2) {
            // Bottom-Left: vandret bjælke forneden, lodret søjle til venstre
            sPath.moveTo(x, y);
            sPath.lineTo(x + armW, y);
            sPath.lineTo(x + armW, y + h - barH - iR);
            if (iR > 0.5f) {
                sRect.set(x + armW, y + h - barH - iR * 2f, x + armW + iR * 2f, y + h - barH);
                sPath.arcTo(sRect, 180f, -90f, false);
            }
            sPath.lineTo(x + w, y + h - barH);
            sPath.lineTo(x + w, y + h);
            sPath.lineTo(x + oR, y + h);
            sRect.set(x, y + h - oR * 2f, x + oR * 2f, y + h);
            sPath.arcTo(sRect, 90f, 90f, false);
            sPath.close();
        } else {
            // Bottom-Right: vandret bjælke forneden, lodret søjle til højre
            sPath.moveTo(x + w - armW, y);
            sPath.lineTo(x + w, y);
            sPath.lineTo(x + w, y + h - oR);
            sRect.set(x + w - oR * 2f, y + h - oR * 2f, x + w, y + h);
            sPath.arcTo(sRect, 0f, 90f, false);
            sPath.lineTo(x, y + h);
            sPath.lineTo(x, y + h - barH);
            sPath.lineTo(x + w - armW - iR, y + h - barH);
            if (iR > 0.5f) {
                sRect.set(x + w - armW - iR * 2f, y + h - barH - iR * 2f, x + w - armW, y + h - barH);
                sPath.arcTo(sRect, 90f, -90f, false);
            }
            sPath.close();
        }
        c.drawPath(sPath, pFill);
    }

    /** Rundet LCARS-pille (kapsel-knap med højre- eller venstrejusteret sort/lys tekst). */
    public static void drawPill(
            Canvas c, float l, float t, float r, float b,
            int bgCol, String label, int textCol, float textSize,
            boolean alignRight, boolean roundLeft, boolean roundRight,
            Paint pFill, Paint pText) {
        pFill.setShader(null);
        pFill.setColor(bgCol);
        float rad = (b - t) * 0.5f;

        if (roundLeft && roundRight) {
            sRect.set(l, t, r, b);
            c.drawRoundRect(sRect, rad, rad, pFill);
        } else {
            sPath.reset();
            float rl = roundLeft ? rad : 0f;
            float rr = roundRight ? rad : 0f;
            sPath.moveTo(l + rl, t);
            sPath.lineTo(r - rr, t);
            if (rr > 0.5f) {
                sRect.set(r - rr * 2f, t, r, b);
                sPath.arcTo(sRect, 270f, 180f, false);
            } else {
                sPath.lineTo(r, b);
            }
            sPath.lineTo(l + rl, b);
            if (rl > 0.5f) {
                sRect.set(l, t, l + rl * 2f, b);
                sPath.arcTo(sRect, 90f, 180f, false);
            } else {
                sPath.lineTo(l, t);
            }
            sPath.close();
            c.drawPath(sPath, pFill);
        }

        if (label != null && label.length() > 0 && pText != null) {
            pText.setTypeface(TF_BOLD);
            pText.setTextSize(textSize);
            pText.setColor(textCol);
            float ty = (t + b) * 0.5f + textSize * 0.35f;
            if (alignRight) {
                pText.setTextAlign(Paint.Align.RIGHT);
                c.drawText(label, r - (roundRight ? rad * 0.65f + 4f : 6f), ty, pText);
            } else {
                pText.setTextAlign(Paint.Align.LEFT);
                c.drawText(label, l + (roundLeft ? rad * 0.65f + 4f : 6f), ty, pText);
            }
        }
    }

    /** LCARS-kort med karakteristisk farvet venstre søjle, top-accent og ren sort baggrund. */
    public static void drawLcarsCard(
            Canvas c, RectF r, int barCol, boolean active, int alertCol,
            Paint pFill, Paint pStroke) {
        int col = (alertCol != 0) ? alertCol : (active ? COL_CYAN : barCol);
        float l = r.left, t = r.top, ri = r.right, b = r.bottom;
        float barW = 7f;

        // Sort indre baggrund (let tonet ved alarm/tryk)
        pFill.setShader(null);
        if (alertCol != 0) {
            pFill.setColor(0xFF1A0709);
        } else if (active) {
            pFill.setColor(0xFF101822);
        } else {
            pFill.setColor(COL_PANEL_BG);
        }
        sRect.set(l + barW + 2f, t, ri, b);
        c.drawRoundRect(sRect, 6f, 6f, pFill);

        // Venstre LCARS-søjle (pille-afrundet)
        pFill.setColor(col);
        sRect.set(l, t, l + barW, b);
        c.drawRoundRect(sRect, 3.5f, 3.5f, pFill);

        // Top- og bund-accentlinje
        pFill.setColor(Color.argb(alertCol != 0 ? 220 : 120, Color.red(col), Color.green(col), Color.blue(col)));
        c.drawRect(l + barW + 6f, t, ri - 8f, t + 2.0f, pFill);

        // Diskret ramme om datafeltet
        pStroke.setShader(null);
        pStroke.setStrokeWidth(1.0f);
        pStroke.setColor(Color.argb(alertCol != 0 ? 185 : (active ? 165 : 55),
                Color.red(col), Color.green(col), Color.blue(col)));
        sRect.set(l + barW + 2.5f, t + 0.5f, ri - 0.5f, b - 0.5f);
        c.drawRoundRect(sRect, 6f, 6f, pStroke);
    }

    /** Komplet LCARS-ydreramme til Sensorer / Forbrug / Graf sider. */
    public static void drawPageFrame(
            Canvas c, float w, float h, String headerTitle, String rightTag,
            boolean warn, Paint pFill, Paint pText) {
        c.drawColor(COL_BG);
        int mainCol = warn ? COL_RED : COL_ORANGE;
        int secCol = warn ? COL_ORANGE : COL_GOLD;

        // Top-left & top-right kompakte LCARS-albuer
        drawElbow(c, 4f, 3f, 84f, 28f, 12f, 12f, 12f, 7f, 0, mainCol, pFill);
        drawElbow(c, w - 88f, 3f, 84f, 28f, 12f, 12f, 12f, 7f, 1, secCol, pFill);

        // Top-bjælke segmenter
        pFill.setColor(COL_LAVENDER);
        c.drawRect(92f, 3f, 134f, 15f, pFill);

        pText.setTypeface(TF_BOLD);
        pText.setTextSize(10.5f);
        pText.setColor(secCol);
        pText.setTextAlign(Paint.Align.LEFT);
        c.drawText(headerTitle, 142f, 13f, pText);

        float titleW = pText.measureText(headerTitle);
        float barStart = Math.min(w - 190f, 150f + titleW);
        float barEnd = w - 92f;
        if (rightTag != null && rightTag.length() > 0) {
            pText.setTextAlign(Paint.Align.RIGHT);
            pText.setColor(COL_CYAN);
            c.drawText(rightTag, w - 94f, 13f, pText);
            barEnd = w - 102f - pText.measureText(rightTag);
        }
        if (barEnd > barStart + 10f) {
            pFill.setColor(mainCol);
            c.drawRect(barStart, 3f, barEnd, 15f, pFill);
        }

        // Bund-albuer & statuslinje
        drawElbow(c, 4f, h - 22f, 72f, 19f, 12f, 8f, 10f, 5f, 2, mainCol, pFill);
        drawElbow(c, w - 76f, h - 22f, 72f, 19f, 12f, 8f, 10f, 5f, 3, secCol, pFill);
        pFill.setColor(COL_RUST);
        c.drawRect(80f, h - 11f, 136f, h - 3f, pFill);
        pFill.setColor(COL_LAVENDER);
        c.drawRect(w - 136f, h - 11f, w - 80f, h - 3f, pFill);
        pFill.setColor(Color.argb(130, 255, 153, 0));
        c.drawRect(142f, h - 8f, w - 142f, h - 5f, pFill);
    }

    /** Horisontal LCARS-segmentbar. */
    public static void drawSegmentedBar(
            Canvas c, float x, float y, float w, float h,
            float frac, int segments, float redFrom, int activeCol, Paint pFill) {
        if (segments <= 0 || w <= 2f) return;
        float f = Math.max(0f, Math.min(1f, frac));
        float gap = 2.0f;
        float sw = Math.max(2.0f, (w - gap * (segments - 1)) / (float) segments);
        int lit = Math.round(f * segments);
        int baseCol = (activeCol != 0) ? activeCol : COL_GOLD;

        pFill.setShader(null);
        for (int i = 0; i < segments; i++) {
            float sx = x + i * (sw + gap);
            float segF = (i + 1) / (float) segments;
            boolean isRed = (redFrom <= 1.0f && segF >= redFrom);
            if (i < lit) {
                pFill.setColor(isRed ? COL_RED : baseCol);
            } else {
                pFill.setColor(isRed ? 0xFF331418 : COL_DIM_SEG);
            }
            c.drawRect(sx, y, sx + sw, y + h, pFill);
        }
    }

    /** Vertikal LCARS-segmentbar (stiger nedefra og op, som RPM-søjlen på konceptbilledet). */
    public static void drawVerticalBar(
            Canvas c, float x, float y, float w, float h,
            float frac, int segments, float redFrom, int activeCol, Paint pFill) {
        if (segments <= 0 || h <= 2f) return;
        float f = Math.max(0f, Math.min(1f, frac));
        float gap = 2.0f;
        float sh = Math.max(2.0f, (h - gap * (segments - 1)) / (float) segments);
        int lit = Math.round(f * segments);
        int baseCol = (activeCol != 0) ? activeCol : COL_ORANGE;

        pFill.setShader(null);
        for (int i = 0; i < segments; i++) {
            float segF = (i + 1) / (float) segments;
            float sy = y + h - (i + 1) * sh - i * gap;
            boolean isRed = (redFrom <= 1.0f && segF >= redFrom);
            if (i < lit) {
                pFill.setColor(isRed ? COL_RED : baseCol);
            } else {
                pFill.setColor(isRed ? 0xFF331418 : COL_DIM_SEG);
            }
            c.drawRect(x, sy, x + w, sy + sh, pFill);
        }
    }

    /** LCARS top-fane knapper (0=Orange, 1=Guld, 2=Lavendel). */
    public static Drawable makeLcarsTabDrawable(boolean active, int tabIndex) {
        int col = (tabIndex == 0) ? COL_ORANGE : (tabIndex == 1 ? COL_GOLD : COL_LAVENDER);
        GradientDrawable gd = new GradientDrawable();
        gd.setCornerRadius(14f);
        if (active) {
            gd.setColor(col);
        } else {
            gd.setColor(0xFF14110D);
            gd.setStroke(2, Color.argb(140, Color.red(col), Color.green(col), Color.blue(col)));
        }
        LayerDrawable ld = new LayerDrawable(new Drawable[] { gd });
        ld.setLayerInset(0, 3, 4, 3, 4);
        return ld;
    }

    /** Solid LCARS pille-knap til OBD/Graf-handlinger. */
    public static Drawable makeLcarsButtonDrawable(int bgCol, boolean filled) {
        GradientDrawable gd = new GradientDrawable();
        gd.setCornerRadius(14f);
        if (filled) {
            gd.setColor(bgCol);
        } else {
            gd.setColor(0xFF12100C);
            gd.setStroke(2, bgCol);
        }
        return gd;
    }

    /** LCARS boks til konsol og spinner. */
    public static Drawable makeLcarsBoxDrawable(int strokeCol) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(0xFF070709);
        gd.setCornerRadius(10f);
        gd.setStroke(2, strokeCol);
        return gd;
    }

    /** LCARS progressbar (guld -> orange). */
    public static Drawable makeLcarsProgressDrawable() {
        GradientDrawable bg = new GradientDrawable();
        bg.setCornerRadius(3f);
        bg.setColor(0xFF282014);

        GradientDrawable prog = new GradientDrawable(
                GradientDrawable.Orientation.LEFT_RIGHT,
                new int[] { COL_ORANGE, COL_GOLD });
        prog.setCornerRadius(3f);
        ClipDrawable clip = new ClipDrawable(prog, Gravity.LEFT, ClipDrawable.HORIZONTAL);

        LayerDrawable ld = new LayerDrawable(new Drawable[] { bg, clip });
        ld.setId(0, android.R.id.background);
        ld.setId(1, android.R.id.progress);
        return ld;
    }
}
