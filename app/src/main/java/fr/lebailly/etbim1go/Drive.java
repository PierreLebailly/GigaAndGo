package fr.lebailly.etbim1go;

import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.util.Log;
import android.util.LruCache;

import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.ClearTokenRequest;
import com.google.android.gms.auth.api.identity.Identity;
import com.google.android.gms.common.api.ApiException;
import com.google.android.gms.common.api.Scope;
import com.google.android.gms.tasks.Tasks;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.SocketException;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.net.UnknownHostException;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.function.BooleanSupplier;

/** Le Drive de l'utilisateur, seule raison d'être de l'accès Internet. L'appli ne parle qu'à Google. */
final class Drive {
    /** Les identifiants du Drive portent ce préfixe, pour ne jamais les confondre avec un fichier du téléphone. */
    static final String TAG = "g:";
    private static final String API = BuildConfig.DRIVE_API;
    private static final boolean TEST = !API.startsWith("https://www.googleapis.com/");
    private static final String DIR = "application/vnd.google-apps.folder";
    private static final Map<String, String> thumbs = new ConcurrentHashMap<>();
    private static final LruCache<String, byte[]> images = new LruCache<>(24 << 20) {
        @Override
        protected int sizeOf(String k, byte[] v) {
            return v.length;
        }
    };
    private static String token;
    private static long tokenAt;

    private Drive() {
    }

    /** Il faut d'abord que l'utilisateur choisisse son compte et donne son accord. */
    static final class Ask extends IOException {
        Ask() {
            super("Connecte d’abord ton Drive.");
        }
    }

    static boolean is(String id) {
        return id != null && id.startsWith(TAG);
    }

    private static String raw(String id) throws IOException {
        String s = id.substring(TAG.length());
        if (!s.matches("[A-Za-z0-9_-]{5,120}")) throw new IOException("Fichier inconnu.");
        return s;
    }

    // --- Accord de Google

    static AuthorizationRequest request() {
        return AuthorizationRequest.builder()
                .setRequestedScopes(Collections.singletonList(new Scope("https://www.googleapis.com/auth/drive"))).build();
    }

    static synchronized void accept(String t) {
        token = t;
        tokenAt = System.currentTimeMillis();
    }

    static void accept(Context c, Intent data) throws ApiException {
        accept(Identity.getAuthorizationClient(c).getAuthorizationResultFromIntent(data).getAccessToken());
    }

    private static synchronized String token(Context c) throws IOException {
        if (TEST && new File("/sdcard/Download/drive-essai").exists()) return "essai";
        if (token != null && System.currentTimeMillis() - tokenAt < 45 * 60_000) return token;
        try {
            AuthorizationResult r = Tasks.await(Identity.getAuthorizationClient(c).authorize(request()), 25, TimeUnit.SECONDS);
            if (r.hasResolution() || r.getAccessToken() == null) throw new Ask();
            accept(r.getAccessToken());
            return token;
        } catch (ExecutionException e) {
            throw new IOException(why(e.getCause()));
        } catch (InterruptedException | java.util.concurrent.TimeoutException e) {
            throw new IOException("Google ne répond pas.");
        }
    }

    private static synchronized void forget(Context c, String t) {
        if (!t.equals(token)) return;
        token = null;
        try {
            Tasks.await(Identity.getAuthorizationClient(c).clearToken(ClearTokenRequest.builder().setToken(t).build()), 10, TimeUnit.SECONDS);
        } catch (Exception e) {
            Log.w("Gigango", "jeton non effacé", e);
        }
    }

    /** Une phrase lisible pour chaque refus de Google. */
    static String why(Throwable e) {
        Log.w("Gigango", "Google", e);
        int n = e instanceof ApiException ? ((ApiException) e).getStatusCode() : 0;
        if (n == 16) return "Tu n’as pas donné l’accès. Tu peux réessayer.";
        if (n == 7) return "Pas de connexion à Internet.";
        if (n == 10) return "Google ne reconnaît pas encore l’appli (code 10) : vérifie le nom et l’empreinte dans ton projet Google.";
        return "Google a refusé" + (n != 0 ? " (code " + n + ")." : ".");
    }

    // --- Échanges

    private static byte[] read(InputStream in) throws IOException {
        if (in == null) return new byte[0];
        try (InputStream i = in) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[1 << 15];
            for (int n; (n = i.read(b)) > 0; ) o.write(b, 0, n);
            return o.toByteArray();
        }
    }

    private static byte[] call(Context c, String method, String url, JSONObject body) throws IOException {
        for (int turn = 0; ; turn++) {
            String t = token(c);
            HttpURLConnection h = (HttpURLConnection) new URL(url).openConnection();
            int code;
            byte[] got;
            try {
                h.setRequestMethod(method);
                h.setConnectTimeout(15_000);
                h.setReadTimeout(40_000);
                h.setRequestProperty("Authorization", "Bearer " + t);
                if (body != null) {
                    h.setDoOutput(true);
                    h.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                    try (OutputStream o = h.getOutputStream()) {
                        o.write(body.toString().getBytes(StandardCharsets.UTF_8));
                    }
                }
                code = h.getResponseCode();
                got = read(code < 400 ? h.getInputStream() : h.getErrorStream());
            } catch (IOException e) {
                Log.w("Gigango", "Drive injoignable", e);
                throw new IOException("Le Drive est injoignable. Vérifie ta connexion.");
            } finally {
                h.disconnect();
            }
            if (code < 300) return got;
            String s = new String(got, StandardCharsets.UTF_8);
            if (code == 401 && turn == 0) {
                forget(c, t);
                continue;
            }
            if ((code == 429 || code >= 500 || s.contains("ateLimitExceeded")) && turn < 3) {
                try {
                    Thread.sleep(700L << turn);
                } catch (InterruptedException e) {
                    throw new IOException("Interrompu.");
                }
                continue;
            }
            Log.w("Gigango", "Drive " + code + " " + s.substring(0, Math.min(400, s.length())));
            if (s.contains("accessNotConfigured") || s.contains("SERVICE_DISABLED"))
                throw new IOException("L’API Google Drive n’est pas activée dans ton projet Google.");
            if (code == 401) throw new Ask();
            if (code == 404) throw new IOException("Ce fichier n’existe plus.");
            if (code == 403) throw new IOException("Google refuse cette action sur ce fichier.");
            throw new IOException("Le Drive a répondu par une erreur (" + code + ").");
        }
    }

    private static JSONObject json(Context c, String path) throws IOException, JSONException {
        return new JSONObject(new String(call(c, "GET", API + path, null), StandardCharsets.UTF_8));
    }

    // --- Mesurer

    private static JSONArray list(Context c, String q, String fields, boolean bySize) throws IOException, JSONException {
        JSONArray all = new JSONArray();
        String page = "";
        do {
            JSONObject r = json(c, "/files?pageSize=1000&spaces=drive&q=" + Uri.encode(q) + "&fields="
                    + Uri.encode("nextPageToken,files(" + fields + ")") + (bySize ? "&orderBy=" + Uri.encode("quotaBytesUsed desc") : "")
                    + (page.isEmpty() ? "" : "&pageToken=" + Uri.encode(page)));
            JSONArray f = r.getJSONArray("files");
            for (int i = 0; i < f.length(); i++) {
                // Du plus lourd au plus léger : à zéro, tout le reste ne pèse rien
                if (bySize && f.getJSONObject(i).optLong("quotaBytesUsed") == 0) return all;
                all.put(f.getJSONObject(i));
            }
            page = r.optString("nextPageToken");
        } while (!page.isEmpty());
        return all;
    }

    /** L'heure de l'appareil photo, écrite 2023:07:03 12:00:00, sans fuseau. */
    private static long taken(String s) {
        try {
            return java.time.LocalDateTime.parse(s, java.time.format.DateTimeFormatter.ofPattern("yyyy:MM:dd HH:mm:ss"))
                    .atZone(java.time.ZoneId.systemDefault()).toInstant().toEpochMilli();
        } catch (RuntimeException e) {
            return 0;
        }
    }

    private static long time(String s) {
        try {
            return Instant.parse(s).toEpochMilli();
        } catch (RuntimeException e) {
            return 0;
        }
    }

    private static JSONArray files(JSONArray in, Map<String, JSONObject> dirs) throws JSONException {
        JSONArray out = new JSONArray();
        for (int i = 0; i < in.length(); i++) {
            JSONObject f = in.getJSONObject(i);
            String id = f.getString("id"), name = f.optString("name"), dir = "Mon Drive";
            // On remonte jusqu'au dossier posé à la racine du Drive
            JSONObject at = f;
            for (int n = 0; n < 60 && at != null; n++) {
                JSONArray p = at.optJSONArray("parents");
                at = p == null || p.length() == 0 ? null : dirs.get(p.getString(0));
                if (at != null) dir = at.optString("name", dir);
            }
            JSONObject v = f.optJSONObject("videoMediaMetadata");
            String link = f.optString("thumbnailLink");
            if (!link.isEmpty()) thumbs.put(id, link);
            JSONObject im = f.optJSONObject("imageMediaMetadata");
            out.put(new JSONObject().put("taken", im == null ? 0 : taken(im.optString("time"))).put("id", TAG + id).put("name", name).put("size", f.optLong("quotaBytesUsed"))
                    .put("date", time(f.optString("modifiedTime"))).put("added", time(f.optString("createdTime")))
                    .put("kind", Store.kind(f.optString("mimeType"), name)).put("path", dir).put("dir", dir)
                    .put("dur", v == null ? 0 : v.optLong("durationMillis") / 1000)
                    .put("pic", f.optBoolean("hasThumbnail")).put("shared", f.optBoolean("shared")));
        }
        return out;
    }

    static JSONObject scan(Context c) throws IOException, JSONException {
        token(c); // avant de lancer quatre demandes d'un coup
        String cols = "id,name,mimeType,quotaBytesUsed,modifiedTime,createdTime,parents,hasThumbnail,thumbnailLink,shared,videoMediaMetadata(durationMillis),imageMediaMetadata(time)";
        String mine = "'me' in owners and mimeType != '" + DIR + "' and trashed = ";
        ExecutorService x = Executors.newFixedThreadPool(4);
        try {
            Future<JSONArray> files = x.submit((Callable<JSONArray>) () -> list(c, mine + "false", cols, true));
            Future<JSONArray> trash = x.submit((Callable<JSONArray>) () -> list(c, mine + "true", cols, true));
            Future<JSONArray> dirs = x.submit((Callable<JSONArray>) () -> list(c, "'me' in owners and mimeType = '" + DIR + "'", "id,name,parents", false));
            Future<JSONObject> about = x.submit((Callable<JSONObject>) () -> json(c, "/about?fields=" + Uri.encode("user(emailAddress),storageQuota")));
            Map<String, JSONObject> d = new HashMap<>();
            JSONArray a = dirs.get();
            for (int i = 0; i < a.length(); i++) d.put(a.getJSONObject(i).getString("id"), a.getJSONObject(i));
            JSONObject q = about.get().getJSONObject("storageQuota"), u = about.get().optJSONObject("user");
            long total = q.optLong("limit"), used = q.optLong("usage");
            return new JSONObject().put("files", files(files.get(), d)).put("trash", files(trash.get(), d))
                    .put("total", total).put("used", used).put("free", Math.max(0, total - used))
                    .put("else", Math.max(0, used - q.optLong("usageInDrive", used))).put("mail", u == null ? "" : u.optString("emailAddress"));
        } catch (ExecutionException e) {
            if (e.getCause() instanceof IOException) throw (IOException) e.getCause();
            throw new IOException("Réponse du Drive illisible.");
        } catch (InterruptedException e) {
            throw new IOException("Interrompu.");
        } finally {
            x.shutdownNow();
        }
    }

    // --- Agir : corbeille du Drive, retour, effacement, nouveau nom

    static String act(Context c, String op, String id, String name) throws IOException {
        String url = API + "/files/" + raw(id);
        try {
            switch (op) {
                case "trash":
                case "restore":
                    boolean want = op.equals("trash");
                    JSONObject r = new JSONObject(new String(call(c, "PATCH", url + "?fields=trashed", new JSONObject().put("trashed", want)), StandardCharsets.UTF_8));
                    if (r.optBoolean("trashed") != want)
                        throw new IOException(want ? "Google a refusé." : "Son dossier est dans la corbeille : récupère-le dans Google Drive.");
                    return "";
                case "delete":
                    // Garde-fou : on n'efface pour de bon que ce qui est encore dans la corbeille
                    if (!json(c, "/files/" + raw(id) + "?fields=trashed").optBoolean("trashed")) throw new IOException("Ce fichier n’est plus dans la corbeille.");
                    call(c, "DELETE", url, null);
                    return "";
                case "rename":
                    String old = json(c, "/files/" + raw(id) + "?fields=name").getString("name");
                    if (name.isEmpty()) throw new IOException("Ce nom n’est pas valable.");
                    return new JSONObject(new String(call(c, "PATCH", url + "?fields=name", new JSONObject().put("name", name + Store.ext(old))), StandardCharsets.UTF_8)).getString("name");
                default:
                    throw new IOException("Action inconnue.");
            }
        } catch (JSONException e) {
            throw new IOException("Réponse du Drive illisible.");
        }
    }

    // --- Regarder

    static byte[] image(Context c, String id, int px) throws IOException, JSONException {
        String f = raw(id), key = f + "/" + px;
        byte[] b = images.get(key);
        if (b != null) return b;
        for (int turn = 0; turn < 2; turn++) {
            String link = thumbs.get(f);
            if (link == null) { // les adresses d'aperçu périment au bout de quelques heures
                link = json(c, "/files/" + f + "?fields=thumbnailLink").optString("thumbnailLink");
                if (link.isEmpty()) return null;
                thumbs.put(f, link);
                turn = 1;
            }
            String host = String.valueOf(Uri.parse(link).getHost());
            // Le jeton ne part que chez Google
            if (!TEST && !(link.startsWith("https://") && (host.endsWith(".googleusercontent.com") || host.endsWith(".google.com")))) return null;
            try {
                b = call(c, "GET", link.replaceFirst("=s\\d+$", "=s" + px), null);
                images.put(key, b);
                return b;
            } catch (Ask e) {
                throw e;
            } catch (IOException e) {
                thumbs.remove(f);
            }
        }
        return null;
    }

    private static final long BIG = 150_000_000;

    /** Copie un fichier du Drive sur le téléphone, le temps de le lire. */
    static void copy(Context c, String id, File to, BooleanSupplier stop) throws IOException {
        for (int turn = 0; ; turn++) {
            String t = token(c);
            HttpURLConnection h = (HttpURLConnection) new URL(media(id).toString()).openConnection();
            try {
                h.setConnectTimeout(15_000);
                h.setReadTimeout(40_000);
                h.setRequestProperty("Authorization", "Bearer " + t);
                int code = h.getResponseCode();
                if (code == 401 && turn == 0) {
                    forget(c, t);
                    continue;
                }
                if (code >= 400) throw new IOException("Google refuse de donner ce PDF (" + code + ").");
                if (h.getContentLengthLong() > BIG) throw new IOException("Ce PDF est trop lourd pour être lu ici.");
                long all = 0;
                try (InputStream in = h.getInputStream(); OutputStream o = new FileOutputStream(to)) {
                    byte[] b = new byte[1 << 16];
                    for (int n; (n = in.read(b)) > 0; o.write(b, 0, n)) {
                        if (stop.getAsBoolean()) throw new IOException("Lecture abandonnée.");
                        if ((all += n) > BIG) throw new IOException("Ce PDF est trop lourd pour être lu ici.");
                    }
                }
                return;
            } catch (SocketException | SocketTimeoutException | UnknownHostException e) {
                throw new IOException("Le Drive est injoignable. Vérifie ta connexion.");
            } finally {
                h.disconnect();
            }
        }
    }

    static Uri media(String id) throws IOException {
        return Uri.parse(API + "/files/" + raw(id) + "?alt=media");
    }

    static Map<String, String> headers(Context c) throws IOException {
        return Collections.singletonMap("Authorization", "Bearer " + token(c));
    }

    static Uri page(String id) throws IOException {
        return Uri.parse("https://drive.google.com/open?id=" + raw(id));
    }
}
