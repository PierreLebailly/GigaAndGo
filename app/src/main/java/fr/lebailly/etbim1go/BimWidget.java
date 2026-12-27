package fr.lebailly.etbim1go;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.os.Bundle;
import android.text.SpannableString;
import android.text.style.AbsoluteSizeSpan;
import android.text.style.RelativeSizeSpan;
import android.text.style.SuperscriptSpan;
import android.text.style.TypefaceSpan;
import android.util.Log;
import android.util.TypedValue;
import android.view.View;
import android.widget.RemoteViews;

import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Le widget : les carrés du disque sur l'écran d'accueil. */
public class BimWidget extends AppWidgetProvider {
    static void refresh(Context c) {
        new Thread(() -> update(c)).start();
    }

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        later(c);
        Refresh.schedule(c);
    }

    @Override
    public void onAppWidgetOptionsChanged(Context c, AppWidgetManager m, int id, Bundle o) {
        later(c);
    }

    private void later(Context c) {
        PendingResult r = goAsync();
        new Thread(() -> {
            update(c.getApplicationContext());
            r.finish();
        }).start();
    }

    static synchronized void update(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        int[] ids = m.getAppWidgetIds(new ComponentName(c, BimWidget.class));
        if (ids.length == 0) return;
        try {
            Map<String, Long> t = Store.canFiles() ? Store.totals(c) : null;
            long[] space = Store.space(c);
            for (int id : ids) m.updateAppWidget(id, draw(c, m.getAppWidgetOptions(id), t, space));
        } catch (Exception e) {
            Log.w("Gigango", "widget", e);
        }
    }

    private static RemoteViews draw(Context c, Bundle o, Map<String, Long> t, long[] space) {
        Look look = Look.of(c);
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget);
        v.setColorStateList(android.R.id.background, "setBackgroundTintList", ColorStateList.valueOf(look.bg), ColorStateList.valueOf(look.night));
        v.setColorInt(R.id.head, "setTextColor", look.ink, look.light);
        v.setColorInt(R.id.brand, "setTextColor", look.ink, look.light);
        v.setTextViewText(R.id.brand, logo(look));
        v.setOnClickPendingIntent(R.id.head, open(c, "", 0));
        v.removeAllViews(R.id.tiles);
        if (t == null) {
            v.setTextViewText(R.id.head, styled("Ouvre Giga n’ Go une première fois", look));
            return v;
        }
        SpannableString free = new SpannableString(size(space[0]) + " libres (" + Math.round(space[0] * 100f / Math.max(1, space[1])) + "\u00a0%)");
        int cut = free.toString().indexOf(" (");
        free.setSpan(new TypefaceSpan(look.font), 0, cut, 0);
        free.setSpan(new AbsoluteSizeSpan(13, true), cut, free.length(), 0);
        v.setTextViewText(R.id.head, free);
        v.setOnClickPendingIntent(R.id.brand, open(c, "", 0));
        v.setViewVisibility(R.id.brand, o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 300) < 230 ? View.GONE : View.VISIBLE);
        // 12 dp de marge de chaque côté, 34 dp pour le titre
        float w = Math.max(80, o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 300) - 24);
        float h = Math.max(50, o.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT, 300) - 58);
        List<Squares.Tile> tiles = Squares.layout(t, w, h);
        for (int i = 0; i < tiles.size(); i++) {
            Squares.Tile q = tiles.get(i);
            float tw = q.w - 4, th = q.h - 4;
            RemoteViews b = new RemoteViews(c.getPackageName(), R.layout.tile);
            b.setViewLayoutMargin(R.id.tile, RemoteViews.MARGIN_LEFT, q.x + 2, TypedValue.COMPLEX_UNIT_DIP);
            b.setViewLayoutMargin(R.id.tile, RemoteViews.MARGIN_TOP, q.y + 2, TypedValue.COMPLEX_UNIT_DIP);
            b.setViewLayoutWidth(R.id.tile, tw, TypedValue.COMPLEX_UNIT_DIP);
            b.setViewLayoutHeight(R.id.tile, th, TypedValue.COMPLEX_UNIT_DIP);
            b.setColorStateList(R.id.tile, "setBackgroundTintList", ColorStateList.valueOf(look.tile(q.key)));
            String name = name(q.key), n = size(q.bytes);
            float side = Math.min(Math.min(tw, th) * .58f, Math.max(18, th - 44));
            b.setImageViewResource(R.id.shape, look.darkTile(q.key) ? R.drawable.sh_app_clair : shape(q.key));
            b.setViewLayoutWidth(R.id.shape, side, TypedValue.COMPLEX_UNIT_DIP);
            b.setViewLayoutHeight(R.id.shape, side, TypedValue.COMPLEX_UNIT_DIP);
            b.setTextColor(R.id.label, look.darkTile(q.key) ? look.light : look.ink);
            b.setTextViewText(R.id.label, tw < 52 || th < 30 ? "" : label(name, n, q.bytes, tw, th, look));
            b.setContentDescription(R.id.tile, name + ", " + n);
            b.setOnClickPendingIntent(R.id.tile, open(c, q.key, i + 1));
            v.addView(R.id.tiles, b);
        }
        return v;
    }

    /** Le nom en logo : un petit « n’ » relevé entre Giga et Go. */
    private static CharSequence logo(Look look) {
        SpannableString s = new SpannableString("Giga\u2009n’\u2009Go");
        s.setSpan(new TypefaceSpan(look.font), 0, s.length(), 0);
        s.setSpan(new RelativeSizeSpan(.65f), 5, 7, 0);
        s.setSpan(new SuperscriptSpan(), 5, 7, 0);
        return s;
    }

    private static CharSequence styled(String t, Look look) {
        SpannableString s = new SpannableString(t);
        s.setSpan(new TypefaceSpan(look.font), 0, t.length(), 0);
        return s;
    }

    private static CharSequence label(String name, String n, long bytes, float w, float h, Look look) {
        int big = (int) Math.max(12, Math.min(21, (w - 16) / (n.length() * .62f)));
        boolean two = h > big * 1.3f + 34 && w > name.length() * 7.5f + 16;
        // Prix équivalent dès qu'on compte en Go : 100 € d'écart entre un Pixel 10 de 128 et de 256 Go
        String euro = bytes < 999_500_000L ? "" : String.format(Locale.FRANCE, "(%.2f\u00a0€)", bytes / 1e9 * 100 / 128);
        boolean price = !euro.isEmpty() && w > euro.length() * 7f + 16 && h > big * 1.3f + (two ? 52 : 34);
        SpannableString s = new SpannableString(n + (price ? "\n" + euro : "") + (two ? "\n" + name : ""));
        s.setSpan(new AbsoluteSizeSpan(big, true), 0, n.length(), 0);
        s.setSpan(new TypefaceSpan(look.font), 0, n.length(), 0);
        return s;
    }

    private static PendingIntent open(Context c, String kind, int code) {
        Intent i = new Intent(c, MainActivity.class).putExtra("kind", kind)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        return PendingIntent.getActivity(c, code, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    static String size(long b) {
        if (b < 999_500_000L) return Math.max(1, Math.round(b / 1e6)) + "\u00a0Mo";
        String s = String.format(Locale.FRANCE, "%.1f", b / 1e9);
        return (s.endsWith(",0") ? s.substring(0, s.length() - 2) : s) + "\u00a0Go";
    }

    private static String name(String k) {
        switch (k) {
            case "video": return "Vidéos";
            case "photo": return "Photos";
            case "audio": return "Audio";
            case "doc": return "Documents";
            default: return "Applis";
        }
    }

    private static int shape(String k) {
        switch (k) {
            case "video": return R.drawable.sh_video;
            case "photo": return R.drawable.sh_photo;
            case "audio": return R.drawable.sh_audio;
            case "doc": return R.drawable.sh_doc;
            default: return R.drawable.sh_app;
        }
    }
}
