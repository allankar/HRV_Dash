package dk.hrv.udpinfo;

import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.ClipDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.view.Gravity;

/**
 * Eksklusivt Koenigsegg Jesko/Gemera SmartCenter + Pagani Utopia CNC-aluminium hypercar-design
 * (KUN til 'black_solid'-temaet).
 * 100 % Android 4.0.4 (API 15) kompatibel og nulstiller altid Paint-alpha før hver Shader.
 */
public final class PaganiTheme {

    public static final Typeface TF_SANS_BOLD = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD);
    public static final Typeface TF_SANS = Typeface.SANS_SERIF;
    public static final Typeface TF_MONO = Typeface.MONOSPACE;
    public static final Typeface TF_SERIF_BOLD = TF_SANS_BOLD;
    public static final Typeface TF_SERIF = TF_SANS;

    public static final int COL_BG = 0xFF050608;
    public static final int COL_TOPBAR = 0xFF06070A;
    public static final int COL_WHITE = 0xFFFFFFFF;
    public static final int COL_OPTICAL = 0xFFF4F8FC;
    public static final int COL_SILVER = 0xFFDCE4EE;
    public static final int COL_MUTED = 0xFF8E9BAC;
    public static final int COL_DIM = 0xFF6E7C8E;
    public static final int COL_EMERALD = 0xFF3AD49F;
    public static final int COL_AMBER = 0xFFF5A623;
    public static final int COL_CRIMSON = 0xFFFF2A3C;

    private static final Path sChamferPath = new Path();
    private static final Path sNeedlePath = new Path();
    private static final RectF sSegRect = new RectF();

    private PaganiTheme() {}

    public static void setFillShader(Paint pFill, Shader s) {
        pFill.setDither(true);
        pFill.setAlpha(255);
        pFill.setShader(s);
    }

    public static void setStrokeShader(Paint pStroke, Shader s) {
        pStroke.setDither(true);
        pStroke.setAlpha(255);
        pStroke.setShader(s);
    }

    /** Rå forged-carbon mikrotekstur + kølig CNC-aluminium showroom-spotlight og horisontglød. */
    public static void drawForgedCarbonBg(
            Canvas c, float w, float h, boolean warn, int customAccent,
            Paint pFill, Paint pStroke) {
        c.drawColor(COL_BG);

        // Diskret diagonal kulfiber-vævning (neutral grafit/sølv — nul kobber)
        pStroke.setShader(null);
        pStroke.setStrokeWidth(1.0f);
        pStroke.setColor(Color.argb(11, 210, 222, 236));
        float step = 12f;
        for (float x = -h; x < w + h; x += step) {
            c.drawLine(x, 0f, x + h, h, pStroke);
        }
        pStroke.setColor(Color.argb(6, 240, 246, 255));
        for (float x = 0f; x < w + h; x += step * 2f) {
            c.drawLine(x, 0f, x - h, h, pStroke);
        }

        // Kølig børstet CNC-aluminium showroom-spotlight
        setFillShader(pFill, new RadialGradient(
                w * 0.50f, h * 0.18f, Math.max(1f, w * 0.65f),
                new int[] {
                    Color.argb(30, 176, 192, 212),
                    Color.argb(14, 48, 56, 68),
                    Color.argb(0, 5, 6, 8)
                },
                new float[] { 0f, 0.55f, 1f },
                Shader.TileMode.CLAMP));
        c.drawRect(0f, 0f, w, h, pFill);

        int ar, ag, ab;
        if (warn) {
            ar = 255; ag = 42; ab = 60;
        } else if (customAccent != 0) {
            ar = Color.red(customAccent);
            ag = Color.green(customAccent);
            ab = Color.blue(customAccent);
        } else {
            ar = 216; ag = 228; ab = 242;
        }

        setFillShader(pFill, new LinearGradient(0f, 0f, 0f, 22f,
                Color.argb(warn ? 46 : 22, ar, ag, ab), Color.argb(0, ar, ag, ab), Shader.TileMode.CLAMP));
        c.drawRect(0f, 0f, w, 22f, pFill);

        setFillShader(pFill, new LinearGradient(0f, h, 0f, h - 22f,
                Color.argb(warn ? 38 : 16, ar, ag, ab), Color.argb(0, ar, ag, ab), Shader.TileMode.CLAMP));
        c.drawRect(0f, h - 22f, w, h, pFill);
        pFill.setShader(null);
    }

    /** CNC-fræset titanium-aluminium + kulfiber panel (affasede hjørner i Koenigsegg-stil). */
    public static void drawPaganiPlate(
            Canvas c, RectF r, boolean active, int alertCol, boolean withRivets,
            Paint pFill, Paint pStroke) {
        int cTop, cBot, borderCol;
        if (alertCol != 0) {
            cTop = Color.argb(235, 44, 10, 16);
            cBot = Color.argb(245, 15, 5, 8);
            borderCol = Color.argb(190, Color.red(alertCol), Color.green(alertCol), Color.blue(alertCol));
        } else if (active) {
            cTop = Color.argb(238, 28, 33, 40);
            cBot = Color.argb(246, 12, 15, 19);
            borderCol = Color.argb(200, 236, 242, 250);
        } else {
            cTop = Color.argb(228, 16, 19, 24);
            cBot = Color.argb(242, 8, 10, 13);
            borderCol = Color.argb(58, 168, 180, 196);
        }

        float ch = withRivets ? 8.0f : 6.0f;
        float l = r.left, t = r.top, ri = r.right, b = r.bottom;
        sChamferPath.reset();
        sChamferPath.moveTo(l + ch, t);
        sChamferPath.lineTo(ri - ch, t);
        sChamferPath.lineTo(ri, t + ch);
        sChamferPath.lineTo(ri, b - ch);
        sChamferPath.lineTo(ri - ch, b);
        sChamferPath.lineTo(l + ch, b);
        sChamferPath.lineTo(l, b - ch);
        sChamferPath.lineTo(l, t + ch);
        sChamferPath.close();

        setFillShader(pFill, new LinearGradient(l, t, l, b, cTop, cBot, Shader.TileMode.CLAMP));
        c.drawPath(sChamferPath, pFill);
        pFill.setShader(null);

        pStroke.setShader(null);
        pStroke.setColor(borderCol);
        pStroke.setStrokeWidth(1.0f);
        c.drawPath(sChamferPath, pStroke);

        // Børstet rå-aluminium topkant-glans
        int sr = (alertCol != 0) ? Color.red(alertCol) : 238;
        int sg = (alertCol != 0) ? Color.green(alertCol) : 244;
        int sb = (alertCol != 0) ? Color.blue(alertCol) : 252;
        int sa = active ? 135 : 62;
        if (ri - l > (ch * 2f + 12f)) {
            setStrokeShader(pStroke, new LinearGradient(
                    l + ch + 4f, t, ri - ch - 4f, t,
                    new int[] { Color.argb(0, sr, sg, sb), Color.argb(sa, sr, sg, sb), Color.argb(0, sr, sg, sb) },
                    new float[] { 0f, 0.5f, 1f },
                    Shader.TileMode.CLAMP));
            pStroke.setStrokeWidth(1.0f);
            c.drawLine(l + ch + 4f, t + 0.6f, ri - ch - 4f, t + 0.6f, pStroke);
            pStroke.setShader(null);
        }

        if (withRivets) {
            int rivetCol = (alertCol != 0) ? Color.argb(175, 255, 86, 98) : Color.argb(150, 200, 212, 226);
            float[][] pts = {
                { l + 10f, t + 10f },
                { ri - 10f, t + 10f },
                { l + 10f, b - 10f },
                { ri - 10f, b - 10f }
            };
            pFill.setColor(Color.argb(235, 18, 22, 27));
            pStroke.setColor(rivetCol);
            pStroke.setStrokeWidth(0.85f);
            for (int i = 0; i < pts.length; i++) {
                float rx = pts[i][0], ry = pts[i][1];
                c.drawCircle(rx, ry, 2.4f, pFill);
                c.drawCircle(rx, ry, 2.4f, pStroke);
                c.drawLine(rx - 1.3f, ry - 0.9f, rx + 1.3f, ry + 0.9f, pStroke);
            }
        } else {
            int brk = (alertCol != 0)
                    ? Color.argb(200, 255, 76, 88)
                    : Color.argb(active ? 185 : 95, 235, 242, 250);
            pStroke.setColor(brk);
            pStroke.setStrokeWidth(1.25f);
            c.drawLine(l, t + ch, l + ch, t, pStroke);
            c.drawLine(ri - ch, b, ri, b - ch, pStroke);
        }
    }

    /** Pagani Utopia / Huayra CNC-fræset rå-aluminium kronometer-urkasse (koncentrisk børstet metal). */
    public static void drawMachinedBezel(
            Canvas c, float cx, float cy, float radius,
            Paint pFill, Paint pStroke) {
        float outerR = radius + 8.5f;
        float innerR = radius + 3.0f;

        // Ydre fræset aluminium-ring
        setFillShader(pFill, new LinearGradient(
                cx - outerR, cy - outerR, cx + outerR, cy + outerR,
                new int[] {
                    Color.argb(210, 232, 240, 248),
                    Color.argb(175, 112, 122, 134),
                    Color.argb(195, 58, 65, 74),
                    Color.argb(195, 196, 206, 218),
                    Color.argb(170, 82, 90, 100)
                },
                new float[] { 0f, 0.28f, 0.52f, 0.78f, 1f },
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, outerR, pFill);

        // Dyb sort-kulfiber fordybet urskive
        setFillShader(pFill, new RadialGradient(
                cx, cy - radius * 0.25f, Math.max(1f, innerR * 1.25f),
                new int[] {
                    Color.argb(250, 26, 30, 36),
                    Color.argb(255, 10, 12, 15),
                    Color.argb(255, 4, 5, 7)
                },
                new float[] { 0f, 0.70f, 1f },
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, innerR, pFill);
        pFill.setShader(null);

        // Fin indvendig drejet stål-hårlinje
        pStroke.setShader(null);
        pStroke.setColor(Color.argb(115, 245, 250, 255));
        pStroke.setStrokeWidth(0.9f);
        c.drawCircle(cx, cy, outerR - 0.5f, pStroke);

        pStroke.setColor(Color.argb(58, 170, 182, 196));
        pStroke.setStrokeWidth(0.8f);
        c.drawCircle(cx, cy, innerR, pStroke);

        pStroke.setColor(Color.argb(34, 160, 174, 190));
        pStroke.setStrokeWidth(0.7f);
        c.drawCircle(cx, cy, Math.max(1f, radius * 0.56f), pStroke);
    }

    /**
     * Ægte Pagani/Koenigsegg skelet-viser med lysende nålespids og CNC-fræset aluminium-nav.
     * angleDegAndroid bruger Android-vinkelgrader (0° = højre, +90° = ned, med uret).
     */
    public static void drawHypercarNeedle(
            Canvas c, float cx, float cy, float radius, float angleDegAndroid, int needleCol, float hubRadius,
            Paint pFill, Paint pStroke) {
        double ang = Math.toRadians(angleDegAndroid);
        float ca = (float) Math.cos(ang);
        float sa = (float) Math.sin(ang);
        float pxN = -sa;
        float pyN = ca;

        float rTip = radius - 3.0f;
        float rTail = -hubRadius * 1.75f;
        float wBase = Math.max(2.2f, hubRadius * 0.42f);
        float wTip = 0.85f;

        float tx = cx + ca * rTip;
        float ty = cy + sa * rTip;

        // Blød optisk glød langs nålen
        pStroke.setShader(null);
        pStroke.setStrokeCap(Paint.Cap.ROUND);
        pStroke.setColor(Color.argb(95, Color.red(needleCol), Color.green(needleCol), Color.blue(needleCol)));
        pStroke.setStrokeWidth(5.0f);
        c.drawLine(cx + ca * hubRadius, cy + sa * hubRadius, tx, ty, pStroke);

        // Skarp tilspidset viser-krop
        sNeedlePath.reset();
        sNeedlePath.moveTo(tx + pxN * wTip, ty + pyN * wTip);
        sNeedlePath.lineTo(tx - pxN * wTip, ty - pyN * wTip);
        sNeedlePath.lineTo(cx + ca * rTail - pxN * (wBase * 0.85f), cy + sa * rTail - pyN * (wBase * 0.85f));
        sNeedlePath.lineTo(cx + ca * rTail + pxN * (wBase * 0.85f), cy + sa * rTail + pyN * (wBase * 0.85f));
        sNeedlePath.close();

        pFill.setShader(null);
        pFill.setColor(needleCol);
        c.drawPath(sNeedlePath, pFill);

        // Hvid kerne-refleks i nålespidsen
        pStroke.setColor(Color.argb(210, 255, 255, 255));
        pStroke.setStrokeWidth(0.9f);
        c.drawLine(
                cx + ca * (hubRadius + 2.0f), cy + sa * (hubRadius + 2.0f),
                cx + ca * (rTip - 1.5f), cy + sa * (rTip - 1.5f), pStroke);

        // CNC-fræset centralt aluminium-nav
        setFillShader(pFill, new RadialGradient(
                cx - hubRadius * 0.3f, cy - hubRadius * 0.3f, Math.max(1f, hubRadius * 1.35f),
                new int[] { 0xFFF2F6FA, 0xFF7E8A98, 0xFF252B33 },
                new float[] { 0f, 0.55f, 1f },
                Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, hubRadius, pFill);
        pFill.setShader(null);

        pStroke.setColor(0xFFDCE4EE);
        pStroke.setStrokeWidth(0.9f);
        c.drawCircle(cx, cy, hubRadius, pStroke);

        pFill.setColor(0xFF12161C);
        c.drawCircle(cx, cy, hubRadius * 0.38f, pFill);
    }

    /** Koenigsegg Jesko SmartCluster segmenteret LED-bar (hvid/sølv segmenter + rød topzone). */
    public static void drawSegmentedBar(
            Canvas c, float x, float y, float w, float h,
            float frac, int segments, float redFrom, int activeCol,
            Paint pFill) {
        if (segments <= 0 || w <= 2f) return;
        float f = Math.max(0f, Math.min(1f, frac));
        float gap = 2.0f;
        float sw = Math.max(2.0f, (w - gap * (segments - 1)) / (float) segments);
        int lit = Math.round(f * segments);
        int baseCol = (activeCol != 0) ? activeCol : 0xFFECF2F8;

        pFill.setShader(null);
        for (int i = 0; i < segments; i++) {
            float sx = x + i * (sw + gap);
            float segF = (i + 1) / (float) segments;
            boolean isRed = (segF >= redFrom);
            int col;
            if (i < lit) {
                col = isRed ? COL_CRIMSON : baseCol;
            } else {
                col = isRed ? Color.argb(34, 255, 42, 60) : Color.argb(30, 180, 196, 214);
            }
            pFill.setColor(col);
            sSegRect.set(sx, y, sx + sw, y + h);
            c.drawRoundRect(sSegRect, 1.0f, 1.0f, pFill);
        }
    }

    /** Topfane-baggrund til Koenigsegg/Pagani-tema (krystalhvid bundstreg på aktiv fane). */
    public static Drawable makePaganiTabDrawable(boolean active) {
        if (active) {
            GradientDrawable bottomBar = new GradientDrawable(
                    GradientDrawable.Orientation.LEFT_RIGHT,
                    new int[] { 0xFFD8E2EE, 0xFFFFFFFF, 0xFFD8E2EE });
            GradientDrawable body = new GradientDrawable(
                    GradientDrawable.Orientation.TOP_BOTTOM,
                    new int[] { 0xFF0A0C10, 0xFF151920, 0xFF202630 });
            LayerDrawable ld = new LayerDrawable(new Drawable[] { bottomBar, body });
            ld.setLayerInset(1, 0, 0, 0, 3);
            return ld;
        } else {
            GradientDrawable bottomBar = new GradientDrawable();
            bottomBar.setColor(0xFF1E242D);
            GradientDrawable body = new GradientDrawable();
            body.setColor(COL_TOPBAR);
            LayerDrawable ld = new LayerDrawable(new Drawable[] { bottomBar, body });
            ld.setLayerInset(1, 0, 0, 0, 1);
            return ld;
        }
    }

    /** CNC-fræset boks til knapper, pills og konsol i Koenigsegg/Pagani-tema. */
    public static Drawable makeBoxDrawable(int topCol, int botCol, int strokeCol, float radiusPx) {
        GradientDrawable gd = new GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                new int[] { topCol, botCol });
        gd.setCornerRadius(radiusPx);
        gd.setStroke(1, strokeCol);
        return gd;
    }

    /** Børstet stål-til-hvid progress-bar drawable til OBD-scanning i Koenigsegg/Pagani-tema. */
    public static Drawable makePaganiProgressDrawable() {
        GradientDrawable bg = new GradientDrawable();
        bg.setCornerRadius(2f);
        bg.setColor(Color.argb(36, 176, 190, 206));

        GradientDrawable prog = new GradientDrawable(
                GradientDrawable.Orientation.LEFT_RIGHT,
                new int[] { 0xFF7E8E9F, 0xFFFFFFFF });
        prog.setCornerRadius(2f);
        ClipDrawable clip = new ClipDrawable(prog, Gravity.LEFT, ClipDrawable.HORIZONTAL);

        LayerDrawable ld = new LayerDrawable(new Drawable[] { bg, clip });
        ld.setId(0, android.R.id.background);
        ld.setId(1, android.R.id.progress);
        return ld;
    }
}
