package fr.lebailly.etbim1go;

import android.app.AppOpsManager;
import android.app.usage.StorageStats;
import android.app.usage.StorageStatsManager;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.os.Process;
import android.os.storage.StorageManager;
import android.provider.MediaStore;
import android.provider.MediaStore.MediaColumns;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.File;
import java.io.IOException;
import java.util.Set;
import java.util.List;
import java.util.HashSet;
import java.util.HashMap;
import java.util.Collections;
import java.util.Arrays;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;

/** Tout ce qui touche au stockage : mesurer, mettre à la corbeille, récupérer, vider, renommer. */
final class Store {
    private static final Uri FILES = MediaStore.Files.getContentUri("external");
    private static final Pattern VIDEO = Pattern.compile(".*\\.(mp4|mov|mkv|webm|3gp|avi|m4v)$");
    private static final Pattern PHOTO = Pattern.compile(".*\\.(jpe?g|png|webp|gif|heic|heif|dng|avif|bmp)$");
    private static final Pattern AUDIO = Pattern.compile(".*\\.(mp3|m4a|ogg|opus|wav|flac|aac|amr)$");
    private static final Pattern TRASHED = Pattern.compile("^\\.trashed-\\d+-");

    private Store() {
    }

    static boolean canFiles() {
        return Environment.isExternalStorageManager();
    }

    static boolean canUsage(Context c) {
        AppOpsManager ops = c.getSystemService(AppOpsManager.class);
        return ops.unsafeCheckOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), c.getPackageName())
                == AppOpsManager.MODE_ALLOWED;
    }

    static String kind(String mime, String name) {
        String m = mime == null ? "" : mime, n = name.toLowerCase(Locale.ROOT);
        if (m.startsWith("video/") || VIDEO.matcher(n).matches()) return "video";
        if (m.startsWith("image/") || PHOTO.matcher(n).matches()) return "photo";
        if (m.startsWith("audio/") || AUDIO.matcher(n).matches()) return "audio";
        return "doc";
    }

    private static Bundle trashArg(int match) {
        Bundle b = new Bundle();
        b.putInt(MediaStore.QUERY_ARG_MATCH_TRASHED, match);
        return b;
    }

    static final String GONE = "Ce fichier n’existe plus.";

    /**
     * Vrai si le fichier est encore là. L'index d'Android garde parfois la fiche d'un fichier déjà supprimé.
     * On lit chaque dossier une seule fois, et on revérifie un par un ceux qui semblent manquer.
     */
    private static boolean there(String data, Map<String, Set<String>> dirs) {
        if (data == null) return true;
        File f = new File(data);
        Set<String> names = dirs.computeIfAbsent(String.valueOf(f.getParent()), d -> {
            String[] l = new File(d).list();
            return l == null ? Collections.emptySet() : new HashSet<>(Arrays.asList(l));
        });
        return names.contains(f.getName()) || !missing(data);
    }

    /** L'ouverture va jusqu'au disque, alors que File.exists() peut répondre d'après un souvenir. */
    private static boolean missing(String data) {
        try {
            android.system.Os.close(android.system.Os.open(data, android.system.OsConstants.O_RDONLY, 0));
            return false;
        } catch (android.system.ErrnoException e) {
            return e.errno == android.system.OsConstants.ENOENT;
        }
    }

    /** Demande à Android de revoir ces fiches : il efface celles qui n'ont plus de fichier. */
    private static void refresh(Context c, List<String> paths) {
        if (!paths.isEmpty()) android.media.MediaScannerConnection.scanFile(c.getApplicationContext(),
                paths.subList(0, Math.min(200, paths.size())).toArray(new String[0]), null, null);
    }

    /** Liste les fichiers personnels, ou ceux de la corbeille du téléphone. */
    @SuppressWarnings("deprecation")
    static JSONArray list(Context c, boolean trash) throws JSONException {
        JSONArray out = new JSONArray();
        if (!canFiles()) return out;
        String[] cols = {MediaColumns._ID, MediaColumns.DISPLAY_NAME, MediaColumns.SIZE, MediaColumns.DATE_MODIFIED,
                MediaColumns.MIME_TYPE, MediaColumns.RELATIVE_PATH, MediaColumns.DURATION, MediaColumns.DATE_EXPIRES,
                MediaColumns.DATA, MediaColumns.DATE_ADDED,
                MediaColumns.OWNER_PACKAGE_NAME, MediaColumns.DATE_TAKEN};
        Bundle args = trashArg(trash ? MediaStore.MATCH_ONLY : MediaStore.MATCH_EXCLUDE);
        args.putString(ContentResolver.QUERY_ARG_SQL_SELECTION, MediaColumns.SIZE + ">0");
        Map<String, Set<String>> dirs = new HashMap<>();
        List<String> gone = new ArrayList<>();
        try (Cursor q = c.getContentResolver().query(FILES, cols, args, null)) {
            while (q != null && q.moveToNext()) {
                String name = q.getString(1), mime = q.getString(4), path = q.getString(5), data = q.getString(8);
                if (name == null) continue;
                // Sans type connu, l'entrée est le plus souvent un dossier
                if (mime == null && (data == null || !new File(data).isFile())) continue;
                if (!there(data, dirs)) {
                    gone.add(data);
                    continue;
                }
                name = TRASHED.matcher(name).replaceFirst("");
                JSONObject o = new JSONObject();
                o.put("id", q.getLong(0)).put("name", name).put("size", q.getLong(2)).put("date", q.getLong(3) * 1000)
                        .put("kind", kind(mime, name)).put("path", path == null ? "" : path)
                        .put("dur", q.getLong(6) / 1000).put("added", q.getLong(9) * 1000);
                if (q.getString(10) != null) o.put("own", q.getString(10));
                // La date de prise de vue, quand la photo ou la vidéo la contient
                if (q.getLong(11) > 0) o.put("taken", q.getLong(11));
                if (trash) o.put("exp", q.getLong(7) * 1000);
                out.put(o);
            }
        }
        refresh(c, gone);
        return out;
    }

    static JSONObject scan(Context c) throws JSONException, IOException {
        StorageStatsManager s = c.getSystemService(StorageStatsManager.class);
        return new JSONObject().put("files", list(c, false)).put("trash", list(c, true))
                .put("total", s.getTotalBytes(StorageManager.UUID_DEFAULT))
                .put("free", s.getFreeBytes(StorageManager.UUID_DEFAULT));
    }

    static JSONArray apps(Context c) throws JSONException {
        JSONArray out = new JSONArray();
        if (!canUsage(c)) return out;
        StorageStatsManager s = c.getSystemService(StorageStatsManager.class);
        PackageManager pm = c.getPackageManager();
        for (ApplicationInfo a : pm.getInstalledApplications(0)) {
            if (a.packageName.equals(c.getPackageName()) || pm.getLaunchIntentForPackage(a.packageName) == null) continue;
            try {
                StorageStats t = s.queryStatsForPackage(a.storageUuid, a.packageName, Process.myUserHandle());
                long cache = t.getCacheBytes();
                out.put(new JSONObject().put("pkg", a.packageName).put("sys", (a.flags & ApplicationInfo.FLAG_SYSTEM) != 0).put("name", String.valueOf(pm.getApplicationLabel(a)))
                        .put("code", t.getAppBytes()).put("data", Math.max(0, t.getDataBytes() - cache)).put("cache", cache));
            } catch (PackageManager.NameNotFoundException | IOException | SecurityException e) {
                // Appli désinstallée entre-temps ou illisible : on l'ignore
            }
        }
        return out;
    }

    /** Totaux par type pour le widget, dans l'ordre d'affichage. */
    static Map<String, Long> totals(Context c) throws JSONException, IOException {
        Map<String, Long> t = new LinkedHashMap<>();
        for (String k : new String[]{"video", "photo", "audio", "doc"}) t.put(k, 0L);
        JSONArray f = list(c, false);
        for (int i = 0; i < f.length(); i++) {
            JSONObject o = f.getJSONObject(i);
            t.merge(o.getString("kind"), o.getLong("size"), Long::sum);
        }
        return t;
    }

    /** Place libre et place totale. */
    static long[] space(Context c) throws IOException {
        StorageStatsManager s = c.getSystemService(StorageStatsManager.class);
        return new long[]{s.getFreeBytes(StorageManager.UUID_DEFAULT), s.getTotalBytes(StorageManager.UUID_DEFAULT)};
    }

    /** Adresse exacte d'un fichier, dans sa vraie collection (vidéo, image, audio, autre). */
    static Uri uri(Context c, long id) {
        ContentResolver r = c.getContentResolver();
        Bundle any = trashArg(MediaStore.MATCH_INCLUDE);
        String m, v;
        try (Cursor q = r.query(MediaStore.Files.getContentUri("external", id), new String[]{MediaColumns.MIME_TYPE, MediaColumns.VOLUME_NAME}, any, null)) {
            if (q == null || !q.moveToFirst()) return null;
            m = q.getString(0) == null ? "" : q.getString(0);
            v = q.getString(1);
        }
        Uri u = m.startsWith("video/") ? MediaStore.Video.Media.getContentUri(v, id)
                : m.startsWith("image/") ? MediaStore.Images.Media.getContentUri(v, id)
                : m.startsWith("audio/") ? MediaStore.Audio.Media.getContentUri(v, id) : null;
        // Une photo d'un dossier masqué de la galerie (WhatsApp en a) n'est pas rangée avec les images, mais avec les fichiers
        if (u != null) try (Cursor q = r.query(u, new String[]{MediaColumns._ID}, any, null)) {
            if (q != null && q.moveToFirst()) return u;
        }
        return MediaStore.Files.getContentUri(v, id);
    }

    /** L'aperçu d'Android, sinon le nôtre : Android n'en fait pas toujours pour un fichier masqué. */
    static android.graphics.Bitmap thumb(Context c, Uri u, android.util.Size s) throws IOException {
        try {
            return c.getContentResolver().loadThumbnail(u, s, null);
        } catch (IOException | RuntimeException e) {
            String p = path(c.getContentResolver(), u, trashArg(MediaStore.MATCH_INCLUDE)), t = String.valueOf(c.getContentResolver().getType(u));
            if (p != null && t.startsWith("image/")) return android.media.ThumbnailUtils.createImageThumbnail(new File(p), s, null);
            if (p != null && t.startsWith("video/")) return android.media.ThumbnailUtils.createVideoThumbnail(new File(p), s, null);
            throw e;
        }
    }

    /** Renvoie le nom réel du fichier après l'action, ou lève une erreur lisible. */
    static String act(Context c, String op, long id, String name) throws IOException {
        if (!canFiles()) throw new IOException("L’accès aux fichiers n’est pas autorisé.");
        Uri u = uri(c, id);
        if (u == null) throw new IOException(GONE);
        ContentResolver r = c.getContentResolver();
        Bundle any = trashArg(MediaStore.MATCH_INCLUDE);
        ContentValues v = new ContentValues();
        int n;
        switch (op) {
            case "trash":
            case "restore":
                v.put(MediaColumns.IS_TRASHED, op.equals("trash") ? 1 : 0);
                // Selon les versions, Android refuse ou fait semblant de jeter un fichier déjà disparu : on vérifie avant
                String p = path(r, u, any);
                if (op.equals("trash") && p != null && missing(p)) {
                    refresh(c, Collections.singletonList(p));
                    throw new IOException(GONE);
                }
                n = r.update(u, v, any);
                break;
            case "delete":
                n = r.delete(u, any);
                break;
            case "rename":
                return rename(c, r, u, name, any);
            default:
                throw new IOException("Action inconnue.");
        }
        if (n < 1) throw new IOException("Android a refusé l’action.");
        return "";
    }

    static String ext(String n) {
        int i = n.lastIndexOf('.');
        return i > 0 && i < n.length() - 1 ? n.substring(i) : "";
    }

    @SuppressWarnings("deprecation")
    private static String path(ContentResolver r, Uri u, Bundle any) {
        try (Cursor q = r.query(u, new String[]{MediaColumns.DATA}, any, null)) {
            return q != null && q.moveToFirst() ? q.getString(0) : null;
        }
    }

    @SuppressWarnings("deprecation")
    private static String rename(Context c, ContentResolver r, Uri u, String stem, Bundle any) throws IOException {
        String[] cols = {MediaColumns.DISPLAY_NAME, MediaColumns.DATA};
        String old, path;
        try (Cursor q = r.query(u, cols, any, null)) {
            if (q == null || !q.moveToFirst()) throw new IOException("Ce fichier n’existe plus.");
            old = q.getString(0);
            path = q.getString(1);
        }
        // Seule la partie avant l'extension change, quoi que demande l'interface
        if (stem.isEmpty() || stem.startsWith(".") || stem.matches(".*[/\\\\:*?\"<>|\\x00-\\x1f].*"))
            throw new IOException("Ce nom n’est pas valable.");
        String to = stem + ext(old);
        if (to.equals(old)) return old;
        File dst = new File(new File(path).getParentFile(), to);
        if (dst.exists() && !to.equalsIgnoreCase(old)) throw new IOException("Un fichier porte déjà ce nom dans ce dossier.");
        ContentValues v = new ContentValues();
        v.put(MediaColumns.DISPLAY_NAME, to);
        if (r.update(u, v, any) < 1) throw new IOException("Android a refusé de renommer ce fichier.");
        try (Cursor q = r.query(u, cols, any, null)) {
            return q != null && q.moveToFirst() ? q.getString(0) : to;
        }
    }
}
