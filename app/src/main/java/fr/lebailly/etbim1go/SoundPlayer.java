package fr.lebailly.etbim1go;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.net.Uri;

import java.io.IOException;
import java.util.Map;

/** Lit un son sans rien afficher : la carte et ses commandes sont dessinées par la page. */
final class SoundPlayer {
    private static final AudioAttributes SOUND = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
            .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build();
    private final Context context;
    private final Runnable error;
    private final AudioManager audio;
    private final AudioFocusRequest focus;
    private MediaPlayer player;
    private boolean ready, wanted;

    SoundPlayer(Context c, Runnable onError) {
        context = c;
        error = onError;
        audio = c.getSystemService(AudioManager.class);
        focus = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT).setAudioAttributes(SOUND)
                .setOnAudioFocusChangeListener(x -> {
                    if (x < 0) pause();
                }).build();
    }

    void open(Uri u, Map<String, String> headers) {
        close();
        MediaPlayer p = player = new MediaPlayer();
        p.setAudioAttributes(SOUND);
        p.setOnPreparedListener(x -> {
            if (player != p) return;
            ready = true;
            if (wanted) toggle(); // touché avant d'être prêt
        });
        p.setOnErrorListener((x, a, b) -> {
            if (player == p) fail();
            return true;
        });
        p.setOnCompletionListener(x -> audio.abandonAudioFocusRequest(focus));
        try {
            p.setDataSource(context, u, headers);
            p.prepareAsync();
        } catch (IOException | RuntimeException e) {
            fail();
        }
    }

    void close() {
        MediaPlayer p = player;
        player = null;
        ready = wanted = false;
        if (p != null) p.release();
        audio.abandonAudioFocusRequest(focus);
    }

    private void fail() {
        close();
        error.run();
    }

    boolean isOpen() {
        return player != null;
    }

    boolean isReady() {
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
        if (!ready) {
            wanted = !wanted;
        } else if (player.isPlaying()) {
            pause();
        } else {
            audio.requestAudioFocus(focus);
            player.start();
        }
    }

    void pause() {
        wanted = false;
        if (isPlaying()) player.pause();
    }

    void seek(int ms) {
        if (ready) player.seekTo(ms, MediaPlayer.SEEK_CLOSEST);
    }
}
