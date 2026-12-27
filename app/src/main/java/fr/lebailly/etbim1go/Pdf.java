package fr.lebailly.etbim1go;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.pdf.PdfRenderer;
import android.net.Uri;
import android.os.ParcelFileDescriptor;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;

/** Le lecteur de PDF : Android dessine chaque page, l'appli la montre. Un seul document ouvert à la fois. */
final class Pdf {
    private static final long MAX = 9_000_000; // points par page, pour ménager la mémoire
    private static String id;
    private static ParcelFileDescriptor file;
    private static PdfRenderer doc;

    private Pdf() {
    }

    private static ParcelFileDescriptor source(Context c, String of) throws IOException {
        Uri u = Store.uri(c, Long.parseLong(of));
        return u == null ? null : c.getContentResolver().openFileDescriptor(u, "r");
    }

    private static void open(Context c, String of) throws IOException {
        if (doc != null && of.equals(id)) return;
        close();
        file = source(c, of);
        if (file == null) throw new IOException("Fichier introuvable.");
        try {
            doc = new PdfRenderer(file);
            id = of;
        } catch (SecurityException e) {
            close();
            throw new IOException("Ce PDF est protégé par un mot de passe.");
        } catch (IOException | RuntimeException e) {
            close();
            throw new IOException("Ce PDF ne se lit pas ici.");
        }
    }

    static synchronized void close() {
        if (doc != null) doc.close(); // ferme aussi le fichier
        else if (file != null) try {
            file.close();
        } catch (IOException ignored) {
        }
        doc = null;
        file = null;
        id = null;
    }

    /** Le nombre de pages et leurs proportions. Au-delà d'un court instant, on suppose les suivantes semblables. */
    static synchronized String info(Context c, String of) throws IOException, JSONException {
        open(c, of);
        JSONArray sizes = new JSONArray(), last = null;
        long end = System.currentTimeMillis() + 500;
        for (int i = 0; i < doc.getPageCount(); i++) {
            if (last == null || System.currentTimeMillis() < end) try (PdfRenderer.Page p = doc.openPage(i)) {
                last = new JSONArray().put(p.getWidth()).put(p.getHeight());
            }
            sizes.put(last);
        }
        return new JSONObject().put("pages", sizes).toString();
    }

    static synchronized byte[] page(Context c, String of, int n, int width) throws IOException {
        open(c, of);
        try (PdfRenderer.Page p = doc.openPage(n)) {
            double r = (double) p.getHeight() / p.getWidth(), w = Math.max(200, Math.min(width, 2400));
            w = Math.min(w, Math.sqrt(MAX / r));
            Bitmap b = Bitmap.createBitmap((int) w, Math.max(1, (int) (w * r)), Bitmap.Config.ARGB_8888);
            b.eraseColor(Color.WHITE);
            p.render(b, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            b.compress(Bitmap.CompressFormat.JPEG, 90, o);
            b.recycle();
            return o.toByteArray();
        }
    }
}
