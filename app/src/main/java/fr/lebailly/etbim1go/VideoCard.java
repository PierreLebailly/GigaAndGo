package fr.lebailly.etbim1go;

import android.content.Context;
import android.graphics.Outline;
import android.graphics.SurfaceTexture;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.net.Uri;
import android.view.Gravity;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.view.ViewOutlineProvider;
import android.view.animation.AccelerateInterpolator;
import android.view.animation.OvershootInterpolator;
import android.widget.FrameLayout;
import android.widget.TextView;

import java.io.IOException;
import java.util.Map;

/** La vidéo en carte à balayer : elle suit le doigt, s'incline, s'envole ou revient en place. */
final class VideoCard extends FrameLayout implements TextureView.SurfaceTextureListener {
    interface Events {
        void firstFrame();

        void error();
    }

    private static final AudioAttributes SOUND = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
            .setContentType(AudioAttributes.CONTENT_TYPE_MOVIE).build();
    private final Events events;
    private final float dp;
    private final TextView stamp;
    private final AudioManager audio;
    private final AudioFocusRequest focus;
    private TextureView view;
    private MediaPlayer player;
    private Surface surface;
    private Uri uri;
    private Map<String, String> headers;
    private boolean ready, seen;
    private Look look = Look.JEU;

    VideoCard(Context c, Events e) {
        super(c);
        events = e;
        dp = getResources().getDisplayMetrics().density;
        audio = c.getSystemService(AudioManager.class);
        focus = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT).setAudioAttributes(SOUND)
                .setOnAudioFocusChangeListener(x -> {
                    if (x < 0) pause();
                }).build();
        setBackgroundColor(look.card);
        setOutlineProvider(new ViewOutlineProvider() {
            @Override
            public void getOutline(View v, Outline o) {
                o.setRoundRect(0, 0, v.getWidth(), v.getHeight(), look.radius * dp);
            }
        });
        setClipToOutline(true);
        setVisibility(GONE);
        stamp = new TextView(c);
        stamp.setTextSize(22);
        look(Look.of(c));
        stamp.setPadding((int) (16 * dp), (int) (8 * dp), (int) (16 * dp), (int) (8 * dp));
    }

    void look(Look l) {
        look = l;
        setBackgroundColor(l.card);
        stamp.setTypeface(Typeface.create(l == Look.CREME ? "sans-serif-medium" : l.font, Typeface.NORMAL));
        invalidateOutline();
    }

    // --- Lecture

    void open(Uri u, Map<String, String> h) {
        headers = h;
        close();
        uri = u;
        view = new TextureView(getContext());
        view.setSurfaceTextureListener(this);
        addView(view, new LayoutParams(-1, -1, Gravity.CENTER));
        addView(stamp, new LayoutParams(-2, -2));
        stamp.setAlpha(0);
        reset();
        setAlpha(0); // invisible jusqu'à la première image : la page montre l'aperçu en attendant
        setVisibility(VISIBLE);
    }

    void close() {
        reset();
        setVisibility(GONE);
        ready = seen = false;
        if (player != null) {
            player.setOnErrorListener(null);
            player.release();
        }
        player = null;
        removeAllViews();
        view = null;
        if (surface != null) surface.release();
        surface = null;
        audio.abandonAudioFocusRequest(focus);
    }

    boolean isOpen() {
        return ready;
    }

    boolean isPlaying() {
        return ready && player.isPlaying();
    }

    int position() {
        return ready ? player.getCurrentPosition() : 0;
    }

    int duration() {
        return ready ? player.getDuration() : 0;
    }

    void toggle() {
        if (!ready) return;
        if (player.isPlaying()) {
            player.pause();
        } else {
            audio.requestAudioFocus(focus);
            player.start();
        }
    }

    void pause() {
        if (isPlaying()) player.pause();
    }

    void seek(int ms) {
        if (ready) player.seekTo(ms, MediaPlayer.SEEK_CLOSEST);
    }

    private void fail() {
        close();
        events.error();
    }

    @Override
    public void onSurfaceTextureAvailable(SurfaceTexture t, int w, int h) {
        if (player != null) return;
        surface = new Surface(t);
        player = new MediaPlayer();
        player.setAudioAttributes(SOUND);
        player.setSurface(surface);
        player.setOnPreparedListener(p -> {
            ready = true;
            fit();
            p.seekTo(1); // affiche la première image
        });
        player.setOnVideoSizeChangedListener((p, a, b) -> fit());
        player.setOnErrorListener((p, a, b) -> {
            post(this::fail);
            return true;
        });
        try {
            player.setDataSource(getContext(), uri, headers);
            player.prepareAsync();
        } catch (IOException | IllegalStateException | SecurityException e) {
            post(this::fail);
        }
    }

    @Override
    public void onSurfaceTextureSizeChanged(SurfaceTexture t, int w, int h) {
    }

    @Override
    public boolean onSurfaceTextureDestroyed(SurfaceTexture t) {
        return true;
    }

    @Override
    public void onSurfaceTextureUpdated(SurfaceTexture t) {
        if (seen || !ready) return;
        seen = true;
        events.firstFrame();
    }

    /** Garde les proportions de la vidéo, avec des bandes noires si besoin. */
    private void fit() {
        if (player == null || view == null || getWidth() == 0) return;
        int vw = player.getVideoWidth(), vh = player.getVideoHeight();
        if (vw == 0 || vh == 0) return;
        float k = Math.min((float) getWidth() / vw, (float) getHeight() / vh);
        int w = Math.round(vw * k), h = Math.round(vh * k);
        LayoutParams p = (LayoutParams) view.getLayoutParams();
        if (p.width == w && p.height == h) return;
        p.width = w;
        p.height = h;
        view.setLayoutParams(p);
    }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        super.onSizeChanged(w, h, ow, oh);
        post(this::fit);
    }

    // --- Geste de carte

    private void reset() {
        animate().cancel();
        setTranslationX(0);
        setTranslationY(0);
        setScaleX(1);
        setScaleY(1);
        setRotation(0);
        stamp.setAlpha(0);
    }

    float threshold() {
        return 80 * dp;
    }

    void drag(float dx) {
        if (dx == 0) {
            back();
            return;
        }
        animate().cancel();
        setPivotX(getWidth() / 2f);
        setPivotY(getHeight());
        setTranslationX(dx);
        setRotation(dx / Math.max(1, getWidth()) * 14);
        boolean toss = dx < 0;
        stamp.setText(toss ? "Je jette" : "Je garde");
        GradientDrawable g = new GradientDrawable();
        g.setCornerRadius((look == Look.CREME ? 8 : 16) * dp);
        g.setColor(toss ? look.toss : look.keep);
        stamp.setTextColor(toss ? look.tossInk : look.ink);
        stamp.setBackground(g);
        stamp.setRotation(toss ? 10 : -10);
        LayoutParams p = (LayoutParams) stamp.getLayoutParams();
        if (p != null) {
            p.gravity = Gravity.TOP | (toss ? Gravity.RIGHT : Gravity.LEFT);
            p.setMargins((int) (22 * dp), (int) (30 * dp), (int) (22 * dp), 0);
            stamp.setLayoutParams(p);
        }
        stamp.setAlpha(Math.min(1, Math.abs(dx) / threshold()));
    }

    /** Tirée vers le bas : elle descend et rétrécit, comme un panneau qu'on referme. Même calcul que la page. */
    void pull(float dy) {
        if (dy <= 0) {
            back();
            return;
        }
        animate().cancel();
        stamp.setAlpha(0);
        float k = 1 - Math.min(.35f, dy / dp / 1400);
        setPivotX(getWidth() / 2f);
        setPivotY(getHeight());
        setTranslationY(dy);
        setScaleX(k);
        setScaleY(k);
    }

    void back() {
        stamp.setAlpha(0);
        animate().translationX(0).translationY(0).scaleX(1).scaleY(1).rotation(0).setDuration(260).setInterpolator(new OvershootInterpolator(1.2f));
    }

    void fly(int dir) {
        pause();
        if (getTranslationX() == 0) drag(dir); // lancé par un bouton : prépare le tampon et le pivot
        stamp.setAlpha(1);
        animate().translationX(dir * 1.5f * getWidth()).rotation(dir * 20).setDuration(220)
                .setInterpolator(new AccelerateInterpolator());
    }
}
