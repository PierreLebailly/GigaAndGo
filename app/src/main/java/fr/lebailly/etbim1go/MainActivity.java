package fr.lebailly.etbim1go;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.content.IntentSender;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.ImageDecoder;
import android.graphics.Color;
import android.graphics.drawable.Drawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.Settings;
import android.util.Log;
import android.util.Pair;
import android.util.Size;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowInsetsController;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;

import com.google.android.gms.auth.api.identity.Identity;
import com.google.android.gms.common.api.ApiException;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** L'écran : une page embarquée dans l'appli (elle-même sans accès Internet) et un lecteur vidéo natif par-dessus. */
public class MainActivity extends Activity {
    private static final String PHOTOS = "com.google.android.apps.photos";
    private static final String RECORDER = "com.google.android.apps.recorder";
    private static final String HOST = "appassets.androidplatform.net";
    private final ExecutorService work = Executors.newSingleThreadExecutor();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private WebView web;
    private VideoCard card;
    private SoundPlayer sound;
    private float downX;
    private float downY;
    private boolean moved;
    private boolean vertical;
    private boolean ready;
    private static long lastGone;

    @SuppressLint({"SetJavaScriptEnabled", "ClickableViewAccessibility"})
    @Override
    protected void onCreate(Bundle saved) {
        Look look = Look.of(this);
        setTheme(look.theme);
        super.onCreate(saved);
        FrameLayout root = new FrameLayout(this);
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setBlockNetworkLoads(true); // seul Drive.java parle à Internet
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        if (saved == null) web.setBackgroundColor(look.splash); // même couleur que l'écran d'ouverture, sans éclair
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setWebViewClient(new Client());
        web.addJavascriptInterface(new Bridge(), "Etbim");
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));

        card = new VideoCard(this, new VideoCard.Events() {
            @Override
            public void firstFrame() {
                js("app.shown()");
            }

            @Override
            public void error() {
                js("app.videoError()");
            }
        });
        sound = new SoundPlayer(this, () -> js("app.videoError()"));
        root.addView(card, new FrameLayout.LayoutParams(1, 1));
        // À gauche je jette, à droite je garde, vers le bas je referme. Un simple toucher lance ou arrête la vidéo.
        card.setOnTouchListener((v, e) -> {
            float dx = e.getRawX() - downX, dy = e.getRawY() - downY, slop = 14 * density();
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    js("app.touch()");
                    downX = e.getRawX();
                    downY = e.getRawY();
                    moved = false;
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (!moved && Math.max(Math.abs(dx), Math.abs(dy)) > slop) {
                        moved = true;
                        vertical = Math.abs(dy) > Math.abs(dx);
                        if (vertical) js("app.pulling(true)");
                    }
                    if (moved && vertical) card.pull(dy);
                    else if (moved && dx != 0) card.drag(dx);
                    return true;
                case MotionEvent.ACTION_UP:
                    float down = dy / density();
                    if (!moved) card.toggle();
                    else if (vertical && (down > 110 || down > 40 && down / (e.getEventTime() - e.getDownTime()) > .5f))
                        js("app.close(" + down + ")");
                    else if (vertical) {
                        card.back();
                        js("app.pulling(false)");
                    }
                    else if (Math.abs(dx) > card.threshold()) js("app.swipe(" + (dx < 0 ? -1 : 1) + ")");
                    else card.back();
                    return true;
                default:
                    card.back();
                    js("app.pulling(false)");
                    return true;
            }
        });
        setContentView(root);
        web.loadUrl("https://" + HOST + "/index.html" + (saved == null ? "" : "?r") + hash(getIntent()));
    }

    private float density() {
        return getResources().getDisplayMetrics().density;
    }

    private static String hash(Intent i) {
        String k = i == null ? null : i.getStringExtra("kind");
        return k != null && k.matches("[a-z]{1,8}") ? "#" + k : "";
    }

    private void js(String code) {
        ui.post(() -> {
            if (web != null) web.evaluateJavascript(code, null);
        });
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        String h = hash(i);
        if (!h.isEmpty()) js("app.kind('" + h.substring(1) + "')");
    }

    private boolean asking;

    @Override
    public void onRequestPermissionsResult(int code, String[] what, int[] res) {
        super.onRequestPermissionsResult(code, what, res);
        if (code == 9) js("app.eve(" + Evening.allowed(this) + ")");
    }

    @Override
    protected void onResume() {
        super.onResume();
        Evening.schedule(this);
        if (asking) {
            asking = false;
            js("app.eve(" + Evening.allowed(this) + ")");
        }
        if (ready) js("app.resume()");
    }

    @Override
    protected void onPause() {
        super.onPause();
        card.pause();
        sound.pause();
        BimWidget.refresh(getApplicationContext());
    }

    @Override
    protected void onDestroy() {
        stop();
        work.shutdown();
        ui.removeCallbacksAndMessages(null);
        web.destroy();
        web = null;
        super.onDestroy();
    }

    @SuppressWarnings("deprecation")
    @Override
    public void onBackPressed() {
        web.evaluateJavascript("app.back()", r -> {
            if (!"true".equals(r)) moveTaskToBack(true);
        });
    }

    // --- Lecteur vidéo

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            if (sound.isReady()) js("app.time(" + sound.position() + "," + sound.duration() + "," + sound.isPlaying() + ")");
            else if (card.isOpen()) js("app.time(" + card.position() + "," + card.duration() + "," + card.isPlaying() + ")");
            ui.postDelayed(this, 250);
        }
    };

    private void place(double x, double y, double w, double h) {
        float d = density();
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams((int) (w * d), (int) (h * d));
        p.leftMargin = (int) (x * d);
        p.topMargin = (int) (y * d);
        p.gravity = Gravity.TOP | Gravity.LEFT;
        card.setLayoutParams(p);
    }

    private static final int DRIVE = 7;

    private void askDrive() {
        Identity.getAuthorizationClient(this).authorize(Drive.request()).addOnSuccessListener(this, r -> {
            if (!r.hasResolution()) {
                Drive.accept(r.getAccessToken());
                js("app.cloud('')");
                return;
            }
            try {
                startIntentSenderForResult(r.getPendingIntent().getIntentSender(), DRIVE, null, 0, 0, 0);
            } catch (IntentSender.SendIntentException e) {
                js("app.cloud(" + JSONObject.quote(Drive.why(e)) + ")");
            }
        }).addOnFailureListener(this, e -> js("app.cloud(" + JSONObject.quote(Drive.why(e)) + ")"));
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != DRIVE) return;
        try {
            Drive.accept(this, data);
            js("app.cloud('')");
        } catch (ApiException e) {
            js("app.cloud(" + JSONObject.quote(Drive.why(e)) + ")");
        }
    }

    /** Où lire un fichier, et avec quel laissez-passer si c'est sur le Drive. Null s'il est introuvable. */
    private Pair<Uri, Map<String, String>> source(String id) {
        try {
            if (Drive.is(id)) return new Pair<>(Drive.media(id), Drive.headers(getApplicationContext()));
        } catch (IOException e) {
            return null;
        }
        Uri u = Store.uri(getApplicationContext(), Long.parseLong(id));
        return u == null ? null : new Pair<>(u, null);
    }

    private void play(Pair<Uri, Map<String, String>> u) {
        stop();
        if (u == null) {
            js("app.videoError()");
            return;
        }
        card.open(u.first, u.second);
        ui.post(tick);
    }

    private void stop() {
        ui.removeCallbacks(tick);
        card.close();
        sound.close();
    }

    // --- Ce que la page peut demander

    private final class Bridge {
        @JavascriptInterface
        public String state() {
            ready = true;
            return "{\"version\":" + JSONObject.quote(version()) + ",\"pin\":" + widgets().isRequestPinAppWidgetSupported()
                    + ",\"files\":" + Store.canFiles() + ",\"apps\":" + Store.canUsage(MainActivity.this)
                    + ",\"talk\":" + getSystemService(android.view.accessibility.AccessibilityManager.class).isTouchExplorationEnabled()
                    + ",\"notif\":" + Evening.allowed(MainActivity.this) + "}";
        }

        private String version() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (android.content.pm.PackageManager.NameNotFoundException e) {
                return "";
            }
        }

        private AppWidgetManager widgets() {
            return AppWidgetManager.getInstance(MainActivity.this);
        }

        private ComponentName bim() {
            return new ComponentName(MainActivity.this, BimWidget.class);
        }

        /** Applique le style au lecteur vidéo, au widget et au prochain écran d'ouverture. */
        @JavascriptInterface
        public void style(String name) {
            boolean changed = Look.set(MainActivity.this, name);
            ui.post(() -> {
                Look look = Look.of(MainActivity.this);
                card.look(look);
                getSplashScreen().setSplashScreenTheme(look.theme);
            });
            if (changed) BimWidget.refresh(getApplicationContext());
        }

        /** Propose de poser le widget sur l'écran d'accueil. */
        @JavascriptInterface
        public void recap(String json) {
            Evening.prefs(MainActivity.this).edit().putString("jour", json).apply();
        }

        /** L'heure de l'alerte du soir, ou rien pour l'éteindre. */
        @JavascriptInterface
        public void evening(String at) {
            Evening.set(MainActivity.this, at);
            if (at.isEmpty()) return;
            ui.post(() -> {
                if (Evening.allowed(MainActivity.this)) js("app.eve(true)");
                else if (Build.VERSION.SDK_INT >= 33 && !Evening.prefs(MainActivity.this).getBoolean("demande", false)) {
                    Evening.prefs(MainActivity.this).edit().putBoolean("demande", true).apply();
                    requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 9);
                } else { // déjà refusé : seul le réglage d'Android peut changer ça
                    asking = launch(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()));
                    if (!asking) js("app.eve(false)");
                }
            });
        }

        /** La petite vibration de l'appui long. */
        @JavascriptInterface
        public void buzz() {
            ui.post(() -> getWindow().getDecorView().performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS));
        }

        @JavascriptInterface
        public void pin() {
            ui.post(() -> widgets().requestPinAppWidget(bim(), null, null));
        }

        @JavascriptInterface
        public void ask(String what) {
            Uri me = Uri.parse("package:" + getPackageName());
            if (what.equals("drive")) {
                ui.post(MainActivity.this::askDrive);
            } else if (what.equals("files")) {
                if (!launch(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, me)))
                    launch(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
            } else if (!launch(new Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS, me))) {
                launch(new Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS));
            }
        }

        @JavascriptInterface
        public void act(int n, String op, String id, String name) {
            work.execute(() -> {
                String err = "", res = "";
                try {
                    res = Drive.is(id) ? Drive.act(getApplicationContext(), op, id, name)
                            : Store.act(getApplicationContext(), op, Long.parseLong(id), name);
                } catch (Exception e) {
                    err = e instanceof java.io.IOException && e.getMessage() != null ? e.getMessage()
                            : "Android a refusé (" + e.getClass().getSimpleName() + (e.getMessage() == null ? "" : " : " + e.getMessage().replaceAll("content://\\S+", "").trim()) + ").";
                }
                js("app.res(" + n + "," + JSONObject.quote(err) + "," + JSONObject.quote(res) + ")");
            });
        }

        @JavascriptInterface
        public void video(String id, double x, double y, double w, double h) {
            Pair<Uri, Map<String, String>> u = source(id);
            ui.post(() -> {
                place(x, y, w, h);
                play(u);
            });
        }

        @JavascriptInterface
        public void move(double x, double y, double w, double h) {
            ui.post(() -> place(x, y, w, h));
        }

        @JavascriptInterface
        public void stop() {
            ui.post(MainActivity.this::stop);
            Pdf.leave();
            work.execute(() -> Pdf.tidy(getApplicationContext()));
        }

        /** Une fenêtre de la page passe devant : la vidéo, posée par-dessus la page, s'efface et attend au même endroit. */
        @JavascriptInterface
        public void cover(boolean on) {
            ui.post(() -> {
                if (on) {
                    card.pause();
                    sound.pause();
                }
                if (card.getVisibility() != View.GONE) card.setVisibility(on ? View.INVISIBLE : View.VISIBLE);
                ui.removeCallbacks(tick);
                ui.post(tick);
            });
        }

        @JavascriptInterface
        public void toggle() {
            ui.post(() -> {
                if (sound.isOpen()) sound.toggle();
                else card.toggle();
                ui.removeCallbacks(tick);
                ui.post(tick); // la page réagit tout de suite
            });
        }

        @JavascriptInterface
        public void sound(String id) {
            Pair<Uri, Map<String, String>> u = source(id);
            ui.post(() -> {
                MainActivity.this.stop();
                if (u == null) {
                    js("app.videoError()");
                    return;
                }
                sound.open(u.first, u.second);
                ui.post(tick);
            });
        }

        @JavascriptInterface
        public void seek(int ms) {
            ui.post(() -> {
                if (sound.isOpen()) sound.seek(ms);
                else card.seek(ms);
            });
        }

        /** La page confirme qu'elle laisse la place à la vidéo. */
        @JavascriptInterface
        public void show() {
            ui.post(() -> card.setAlpha(1));
        }

        @JavascriptInterface
        public void drag(double dx) {
            ui.post(() -> card.drag((float) dx * density()));
        }

        @JavascriptInterface
        public void pull(double dy) {
            ui.post(() -> card.pull((float) dy * density()));
        }

        @JavascriptInterface
        public void fly(int dir) {
            ui.post(() -> card.fly(dir));
        }

        @JavascriptInterface
        public void open(String id) {
            if (Drive.is(id)) {
                try {
                    if (!launch(new Intent(Intent.ACTION_VIEW, Drive.page(id)))) js("app.say('Aucune appli ne sait ouvrir ce fichier.')");
                } catch (IOException e) {
                    js("app.say('Fichier introuvable.')");
                }
                return;
            }
            Uri u = Store.uri(getApplicationContext(), Long.parseLong(id));
            if (u == null) return;
            Intent i = new Intent(Intent.ACTION_VIEW).setDataAndType(u, getContentResolver().getType(u))
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            if (!launch(i)) js("app.say('Aucune appli ne sait ouvrir ce fichier.')");
        }

        /** Ouvre l'éditeur de Google Photos, sinon Google Photos, sinon une autre appli de retouche. */
        @JavascriptInterface
        public void edit(String id) {
            Uri u = Store.uri(getApplicationContext(), Long.parseLong(id));
            if (u == null) return;
            String type = getContentResolver().getType(u);
            int read = Intent.FLAG_GRANT_READ_URI_PERMISSION, write = read | Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
            Intent edit = new Intent(Intent.ACTION_EDIT).setDataAndType(u, type).addFlags(write);
            Intent view = new Intent(Intent.ACTION_VIEW).setDataAndType(u, type).addFlags(write).setPackage(PHOTOS);
            if (exists(new Intent(edit).setPackage(PHOTOS)) && launch(new Intent(edit).setPackage(PHOTOS))) return;
            if (exists(view) && launch(view)) {
                ui.post(() -> Toast.makeText(MainActivity.this, "Touche « Modifier » dans Google Photos", Toast.LENGTH_LONG).show());
                return;
            }
            if (!exists(edit) || !launch(Intent.createChooser(edit, "Modifier avec")))
                js("app.say('Google Photos n’est pas installé sur ce téléphone.')");
        }

        /** Ouvre un son dans l'enregistreur de Google s'il l'accepte ou s'il l'a créé, sinon dans un éditeur, sinon là où il s'ouvre d'habitude. */
        @JavascriptInterface
        public void editSound(String id, boolean recorded) {
            Uri u = Store.uri(getApplicationContext(), Long.parseLong(id));
            if (u == null) return;
            String type = getContentResolver().getType(u);
            int flags = Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
            Intent edit = new Intent(Intent.ACTION_EDIT).setDataAndType(u, type).addFlags(flags);
            Intent view = new Intent(Intent.ACTION_VIEW).setDataAndType(u, type).addFlags(flags);
            for (Intent i : new Intent[]{new Intent(edit).setPackage(RECORDER), new Intent(view).setPackage(RECORDER)})
                if (exists(i) && launch(i)) return;
            Intent app = recorded ? getPackageManager().getLaunchIntentForPackage(RECORDER) : null;
            if (app != null && launch(app)) {
                ui.post(() -> Toast.makeText(MainActivity.this, "Choisis cet enregistrement pour le modifier", Toast.LENGTH_LONG).show());
                return;
            }
            if (exists(edit) && launch(edit) || exists(view) && launch(view)) return;
            js("app.say('Aucune appli ne sait modifier ce son.')");
        }

        /** Ouvre l'appli elle-même : c'est là que se vide son espace privé. */
        @JavascriptInterface
        public void launchApp(String pkg) {
            Intent i = getPackageManager().getLaunchIntentForPackage(pkg);
            if (i == null || !launch(i)) appSettings(pkg);
        }

        /** Android demande lui-même la confirmation. */
        @JavascriptInterface
        public void uninstall(String pkg) {
            launch(new Intent(Intent.ACTION_DELETE, Uri.fromParts("package", pkg, null)));
        }

        @JavascriptInterface
        public void appSettings(String pkg) {
            launch(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", pkg.isEmpty() ? getPackageName() : pkg, null)));
        }

        /** Accorde les barres du téléphone à la couleur de l'écran affiché. */
        @SuppressWarnings("deprecation")
        @JavascriptInterface
        public void bars(String color, boolean darkIcons) {
            ui.post(() -> {
                int c = Color.parseColor(color);
                getWindow().setStatusBarColor(c);
                getWindow().setNavigationBarColor(c);
                WindowInsetsController w = getWindow().getInsetsController();
                int m = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                if (w != null) w.setSystemBarsAppearance(darkIcons ? m : 0, m);
            });
        }
    }

    private boolean exists(Intent i) {
        return i.resolveActivity(getPackageManager()) != null;
    }

    private boolean launch(Intent i) {
        try {
            startActivity(i);
            return true;
        } catch (ActivityNotFoundException | SecurityException e) {
            return false;
        }
    }

    // --- Ce que la page charge : ses propres fichiers, les aperçus et les mesures

    private final class Client extends WebViewClient {
        /** Android peut couper le moteur d'affichage par manque de mémoire : on rouvre l'écran au lieu de se fermer. */
        @Override
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            Log.w("Gigango", "moteur d'affichage arrêté, plantage=" + d.didCrash());
            long now = SystemClock.elapsedRealtime();
            boolean again = now - lastGone > 10_000;
            lastGone = now;
            ready = false;
            if (again) recreate();
            else finish();
            return true;
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            return !HOST.equals(r.getUrl().getHost());
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if (!HOST.equals(u.getHost()) || u.getPath() == null) return answer(404, "text/plain", new byte[0]);
            String p = u.getPath(), last = u.getLastPathSegment();
            try {
                if (p.equals("/api/scan")) return json(Store.scan(MainActivity.this).toString());
                if (p.equals("/api/drive")) {
                    try {
                        return json(Drive.scan(getApplicationContext()).toString());
                    } catch (Drive.Ask e) {
                        return json("{\"ask\":true}");
                    }
                }
                if (p.equals("/api/apps")) return json(Store.apps(MainActivity.this).toString());
                if (p.startsWith("/thumb/")) return image(last, 360);
                if (p.startsWith("/photo/")) return image(last, 1600);
                if (p.startsWith("/api/pdf/")) return json(Pdf.info(getApplicationContext(), last));
                if (p.startsWith("/page/")) {
                    String[] a = p.split("/"); // /page/fichier/numéro/largeur
                    return answer(200, "image/jpeg", Pdf.page(getApplicationContext(), a[2], Integer.parseInt(a[3]), Integer.parseInt(a[4])));
                }
                if (p.startsWith("/big/")) return big(last);
                if (p.startsWith("/icon/")) return icon(last);
                if (p.equals("/index.html")) return asset("index.html", "text/html");
                if (p.equals("/journal")) return asset("CHANGELOG.md", "text/plain");
                if (p.matches("/fonts/[a-z0-9-]+\\.woff2")) return asset(p.substring(1), "font/woff2");
            } catch (Exception | OutOfMemoryError e) {
                return answer(500, "text/plain", String.valueOf(e.getMessage()).getBytes(StandardCharsets.UTF_8));
            }
            return answer(404, "text/plain", new byte[0]);
        }

        private WebResourceResponse json(String s) {
            return answer(200, "application/json", s.getBytes(StandardCharsets.UTF_8));
        }

        private WebResourceResponse image(String id, int px) throws Exception {
            if (Drive.is(id)) {
                byte[] b = Drive.image(getApplicationContext(), id, px);
                return b == null ? answer(404, "text/plain", new byte[0]) : answer(200, "image/jpeg", b);
            }
            Uri u = Store.uri(MainActivity.this, Long.parseLong(id));
            if (u == null) return answer(404, "text/plain", new byte[0]);
            Bitmap b = Store.thumb(getApplicationContext(), u, new Size(px, px));
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            b.compress(Bitmap.CompressFormat.JPEG, 82, o);
            b.recycle();
            return answer(200, "image/jpeg", o.toByteArray());
        }

        /** Le détail pour le zoom : on relit l'image d'origine, l'aperçu d'Android s'arrête à la taille de l'écran. */
        private WebResourceResponse big(String id) throws Exception {
            if (Drive.is(id)) return image(id, 3200);
            Uri u = Store.uri(getApplicationContext(), Long.parseLong(id));
            if (u == null) return answer(404, "text/plain", new byte[0]);
            Bitmap b = ImageDecoder.decodeBitmap(ImageDecoder.createSource(getContentResolver(), u), (d, i, s) -> {
                d.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
                double r = Math.min(1, 3600.0 / Math.max(i.getSize().getWidth(), i.getSize().getHeight()));
                d.setTargetSize(Math.max(1, (int) (i.getSize().getWidth() * r)), Math.max(1, (int) (i.getSize().getHeight() * r)));
            });
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            b.compress(Bitmap.CompressFormat.JPEG, 88, o);
            b.recycle();
            return answer(200, "image/jpeg", o.toByteArray());
        }

        private WebResourceResponse icon(String pkg) throws Exception {
            Drawable d = getPackageManager().getApplicationIcon(pkg);
            Bitmap b = Bitmap.createBitmap(144, 144, Bitmap.Config.ARGB_8888);
            d.setBounds(0, 0, 144, 144);
            d.draw(new Canvas(b));
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            b.compress(Bitmap.CompressFormat.PNG, 100, o);
            return answer(200, "image/png", o.toByteArray());
        }

        private WebResourceResponse asset(String name, String mime) throws Exception {
            InputStream in = getAssets().open(name);
            return new WebResourceResponse(mime, "utf-8", in);
        }

        private WebResourceResponse answer(int code, String mime, byte[] body) {
            return new WebResourceResponse(mime, "utf-8", code, code == 200 ? "OK" : "Error",
                    Collections.singletonMap("Cache-Control", "no-store"), new ByteArrayInputStream(body));
        }
    }
}
