package com.optic.notchcal;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;

/* All coordinates are physical screen px (the activity is full screen, cutout mode ALWAYS, scale 1). */
public class PatternView extends View {
    String mode = "grid";
    int step = 10;
    int color = Color.WHITE;
    float[] pts = new float[0];
    final Paint p = new Paint();
    PatternView(Context c) { super(c); p.setAntiAlias(false); }

    void setPath(String s) {
        String[] t = s.trim().split("\\s+");
        float[] r = new float[t.length * 2]; int n = 0;
        for (String q : t) { String[] xy = q.split(","); if (xy.length == 2) { r[n++] = Float.parseFloat(xy[0]); r[n++] = Float.parseFloat(xy[1]); } }
        pts = java.util.Arrays.copyOf(r, n);
    }

    @Override protected void onDraw(Canvas c) {
        int w = getWidth(), h = getHeight();
        int[] loc = new int[2]; getLocationOnScreen(loc);
        c.translate(-loc[0], -loc[1]); // draw in screen coordinates even if the view is offset
        p.setStyle(Paint.Style.FILL);
        switch (mode) {
            case "solid": c.drawColor(color); break;
            case "rows": // horizontal bands, step px tall, alternating white/black, in the top 200 px
                c.drawColor(Color.WHITE); p.setColor(Color.BLACK);
                for (int y = 0; y < 200; y += 2 * step) c.drawRect(0, y, w + loc[0], y + step, p);
                break;
            case "cols":
                c.drawColor(Color.WHITE); p.setColor(Color.BLACK);
                for (int x = 0; x < w + loc[0]; x += 2 * step) c.drawRect(x, 0, x + step, 200, p);
                break;
            case "outline": { // white screen, candidate notch outline drawn 1 px red, filled black inside
                c.drawColor(Color.WHITE);
                if (pts.length >= 6) {
                    Path q = new Path(); q.moveTo(pts[0], pts[1]);
                    for (int i = 2; i < pts.length; i += 2) q.lineTo(pts[i], pts[i + 1]);
                    q.close();
                    p.setColor(Color.BLACK); c.drawPath(q, p);
                    p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1); p.setColor(Color.RED); c.drawPath(q, p);
                }
                break;
            }
            case "line": { // black screen, the path drawn as a 1 px line in 'color' (default white)
                c.drawColor(Color.BLACK);
                if (pts.length >= 4) {
                    Path q = new Path(); q.moveTo(pts[0], pts[1]);
                    for (int i = 2; i < pts.length; i += 2) q.lineTo(pts[i], pts[i + 1]);
                    p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1); p.setAntiAlias(false);
                    p.setColor(color == Color.WHITE || color == 0 ? Color.WHITE : color); c.drawPath(q, p);
                }
                break;
            }
            default: { // grid: white, 1 px black lines every step, red every 50, blue every 100, top 200 px
                c.drawColor(Color.WHITE);
                p.setStrokeWidth(1);
                for (int x = 0; x < w + loc[0]; x += step) {
                    p.setColor(x % 100 == 0 ? Color.BLUE : x % 50 == 0 ? Color.RED : Color.BLACK);
                    c.drawRect(x, 0, x + 1, 200, p);
                }
                for (int y = 0; y < 200; y += step) {
                    p.setColor(y % 100 == 0 ? Color.BLUE : y % 50 == 0 ? Color.RED : Color.BLACK);
                    c.drawRect(0, y, w + loc[0], y + 1, p);
                }
                p.setColor(Color.BLACK); p.setTextSize(28);
                c.drawText("Notch Cal  " + (w + loc[0]) + "x" + (h + loc[1]) + "  view@" + loc[0] + "," + loc[1], 40, 260, p);
            }
        }
    }
}
