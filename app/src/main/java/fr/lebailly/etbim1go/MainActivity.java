package fr.lebailly.etbim1go;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.drawable.Drawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.Settings;
import android.util.Log;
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
import android.widget.VideoView;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** L'écran : une page embarquée dans l'appli (aucun accès Internet) et un lecteur vidéo natif par-dessus. */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private final ExecutorService work = Executors.newSingleThreadExecutor();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private WebView web;
    private FrameLayout box;
    private VideoView video;
    private float downX;
    private boolean ready;
    private static long lastGone;

    @SuppressLint({"SetJavaScriptEnabled", "ClickableViewAccessibility"})
    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        FrameLayout root = new FrameLayout(this);
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setWebViewClient(new Client());
        web.addJavascriptInterface(new Bridge(), "Etbim");
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));

        box = new FrameLayout(this);
        box.setBackgroundColor(Color.BLACK);
        box.setVisibility(View.GONE);
        root.addView(box, new FrameLayout.LayoutParams(1, 1));
        box.setOnTouchListener((v, e) -> {
            float dx = e.getRawX() - downX, step = 80 * density();
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    downX = e.getRawX();
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (Math.abs(dx) > step / 5) box.setTranslationX(dx);
                    return true;
                case MotionEvent.ACTION_UP:
                    box.setTranslationX(0);
                    if (Math.abs(dx) > step) js("app.swipe(" + (dx < 0 ? -1 : 1) + ")");
                    else if (Math.abs(dx) < step / 5) toggle();
                    return true;
                default:
                    box.setTranslationX(0);
                    return true;
            }
        });
        setContentView(root);
        web.loadUrl("https://" + HOST + "/index.html" + hash(getIntent()));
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

    @Override
    protected void onResume() {
        super.onResume();
        if (ready) js("app.resume()");
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (video != null) video.pause();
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
            if (video == null) return;
            js("app.time(" + video.getCurrentPosition() + "," + video.getDuration() + "," + video.isPlaying() + ")");
            ui.postDelayed(this, 250);
        }
    };

    private void toggle() {
        if (video == null) return;
        if (video.isPlaying()) video.pause();
        else video.start();
    }

    private void place(double x, double y, double w, double h) {
        float d = density();
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams((int) (w * d), (int) (h * d));
        p.leftMargin = (int) (x * d);
        p.topMargin = (int) (y * d);
        p.gravity = Gravity.TOP | Gravity.LEFT;
        box.setLayoutParams(p);
    }

    private void play(Uri u) {
        stop();
        if (u == null) {
            js("app.videoError()");
            return;
        }
        video = new VideoView(this);
        box.addView(video, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
        video.setOnPreparedListener(m -> {
            if (video != null) video.seekTo(1); // affiche la première image
        });
        video.setOnErrorListener((m, a, b) -> {
            stop();
            js("app.videoError()");
            return true;
        });
        video.setVideoURI(u);
        box.setVisibility(View.VISIBLE);
        ui.post(tick);
    }

    private void stop() {
        ui.removeCallbacks(tick);
        if (video != null) video.stopPlayback();
        video = null;
        box.removeAllViews();
        box.setVisibility(View.GONE);
    }

    // --- Ce que la page peut demander

    private final class Bridge {
        @JavascriptInterface
        public String state() {
            ready = true;
            return "{\"files\":" + Store.canFiles() + ",\"apps\":" + Store.canUsage(MainActivity.this) + "}";
        }

        @JavascriptInterface
        public void ask(String what) {
            Uri me = Uri.parse("package:" + getPackageName());
            if (what.equals("files")) {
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
                    res = Store.act(getApplicationContext(), op, Long.parseLong(id), name);
                } catch (Exception e) {
                    err = e instanceof java.io.IOException && e.getMessage() != null ? e.getMessage()
                            : "Android a refusé (" + e.getClass().getSimpleName() + ").";
                }
                js("app.res(" + n + "," + JSONObject.quote(err) + "," + JSONObject.quote(res) + ")");
            });
        }

        @JavascriptInterface
        public void video(String id, double x, double y, double w, double h) {
            Uri u = Store.uri(getApplicationContext(), Long.parseLong(id));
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
        }

        @JavascriptInterface
        public void toggle() {
            ui.post(MainActivity.this::toggle);
        }

        @JavascriptInterface
        public void seek(int ms) {
            ui.post(() -> {
                if (video != null) video.seekTo(ms);
            });
        }

        @JavascriptInterface
        public void open(String id) {
            Uri u = Store.uri(getApplicationContext(), Long.parseLong(id));
            if (u == null) return;
            Intent i = new Intent(Intent.ACTION_VIEW).setDataAndType(u, getContentResolver().getType(u))
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            if (!launch(i)) js("app.say('Aucune appli ne sait ouvrir ce fichier.')");
        }

        @JavascriptInterface
        public void appSettings(String pkg) {
            launch(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", pkg, null)));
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
            Log.w("etBim1Go", "moteur d'affichage arrêté, plantage=" + d.didCrash());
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
                if (p.equals("/api/apps")) return json(Store.apps(MainActivity.this).toString());
                if (p.startsWith("/thumb/")) return image(last, 360);
                if (p.startsWith("/photo/")) return image(last, 1600);
                if (p.startsWith("/icon/")) return icon(last);
                if (p.equals("/index.html")) return asset("index.html", "text/html");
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
            Uri u = Store.uri(MainActivity.this, Long.parseLong(id));
            if (u == null) return answer(404, "text/plain", new byte[0]);
            Bitmap b = getContentResolver().loadThumbnail(u, new Size(px, px), null);
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            b.compress(Bitmap.CompressFormat.JPEG, 82, o);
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
