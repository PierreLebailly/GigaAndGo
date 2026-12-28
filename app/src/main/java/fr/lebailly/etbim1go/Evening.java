package fr.lebailly.etbim1go;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;
import java.time.ZonedDateTime;

/** Une seule alerte par jour, le soir, et seulement s'il y a une nouvelle valise ou un Go gagné. */
public class Evening extends BroadcastReceiver {
    private static final String CANAL = "soir", TELL = "fr.lebailly.etbim1go.SOIR";
    private static final long GO = 999_500_000L;

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("soir", Context.MODE_PRIVATE);
    }

    static boolean allowed(Context c) {
        return c.getSystemService(NotificationManager.class).areNotificationsEnabled();
    }

    static void set(Context c, String at) {
        prefs(c).edit().putString("heure", at.matches("([01]\\d|2[0-3]):[0-5]\\d") ? at : "").commit();
        schedule(c);
    }

    static void schedule(Context c) {
        String at = prefs(c).getString("heure", "");
        PendingIntent p = PendingIntent.getBroadcast(c, 0, new Intent(c, Evening.class).setAction(TELL), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        AlarmManager m = c.getSystemService(AlarmManager.class);
        m.cancel(p);
        if (at.isEmpty()) return;
        ZonedDateTime now = ZonedDateTime.now(), next = now.with(LocalTime.parse(at));
        if (!next.isAfter(now) || LocalDate.now().toString().equals(prefs(c).getString("dernier", ""))) next = next.plusDays(1);
        m.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, next.toInstant().toEpochMilli(), p);
    }

    @Override
    public void onReceive(Context c, Intent i) {
        Context app = c.getApplicationContext();
        if (!TELL.equals(i.getAction())) {
            schedule(app);
            return;
        }
        PendingResult r = goAsync();
        new Thread(() -> {
            try {
                tell(app);
            } catch (Exception e) {
                Log.w("Gigango", "alerte du soir", e);
            }
            schedule(app);
            r.finish();
        }).start();
    }

    private static void tell(Context c) throws Exception {
        String day = LocalDate.now().toString();
        if (prefs(c).getString("heure", "").isEmpty() || day.equals(prefs(c).getString("dernier", "")) || !allowed(c) || !Store.canFiles()) return;
        JSONObject o = new JSONObject(prefs(c).getString("jour", "{}"));
        boolean same = day.equals(o.optString("day"));
        long dawn = LocalDate.now().atStartOfDay(ZoneId.systemDefault()).toInstant().toEpochMilli();
        long gain = same ? o.optLong("gain") : 0, size = same ? o.optLong("size") : 0, loose = o.optLong("loose"), at = o.optLong("at", dawn);
        int bags = same ? o.optInt("bags") : 0, files = same ? o.optInt("files") : 0, more = o.optInt("looseN");
        // Ce qui est arrivé depuis la dernière ouverture de l'appli
        JSONArray l = Store.list(c, false);
        for (int i = 0; i < l.length(); i++) {
            JSONObject f = l.getJSONObject(i);
            if (f.optLong("added") > at) {
                loose += f.getLong("size");
                more++;
            }
        }
        if (loose >= GO) {
            bags += (int) Math.max(1, loose / 1_000_000_000L);
            size += loose;
            files += more;
            loose = 0;
            more = 0;
        }
        if (bags == 0 && gain < GO) return;
        String won = BimWidget.size(gain) + " gagnés aujourd’hui", title, text;
        if (bags > 0) {
            title = "Gigo a reçu " + (bags == 1 ? "une valise" : Math.min(3, bags) + " valises");
            text = BimWidget.size(size) + ", " + files + (files > 1 ? " fichiers" : " fichier") + " à trier quand tu veux." + (gain >= GO ? " Et " + won + ", bravo !" : "");
        } else {
            title = "Objectif atteint, bravo !";
            text = won + ".";
        }
        NotificationManager m = c.getSystemService(NotificationManager.class);
        m.createNotificationChannel(new NotificationChannel(CANAL, "Alerte du soir", NotificationManager.IMPORTANCE_DEFAULT));
        m.notify(1, new Notification.Builder(c, CANAL).setSmallIcon(R.drawable.ic_soir).setColor(0xFF6C4CF1).setContentTitle(title).setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text)).setAutoCancel(true).setContentIntent(BimWidget.open(c, "valise", 77)).build());
        // Déjà annoncé : ces fichiers ne feront pas une deuxième alerte demain
        prefs(c).edit().putString("dernier", day).putString("jour", new JSONObject().put("day", day).put("gain", gain).put("loose", loose).put("looseN", more).put("at", System.currentTimeMillis()).toString()).commit();
    }
}
