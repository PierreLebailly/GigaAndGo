package fr.lebailly.etbim1go;

import android.content.Context;

/** Le style choisi dans le menu, pour ce que la page ne dessine pas : widget, vidéo et écran d'ouverture. */
enum Look {
    JEU("sans-serif-black", 20, 0xFF6C4CF1, 0xFF3A3163, 0xFFFF6F61, 0xFF2B2350, 0xFF3DDC97, 0xFF2B2350, 0xFFFFFFFF, 0xFF1A1530,
            0xFFFFFFFF, R.style.App, new int[]{0xFFFF6F61, 0xFFFFC93C, 0xFF3DDC97, 0xFF5BB8FF, 0xFFB79CFF, 0xFFE4DFF5}),
    CREME("serif", 16, 0xFFFAF9F5, 0xFF252320, 0xFFA9583E, 0xFFFFFFFF, 0xFFFAF9F5, 0xFF141413, 0xFFFAF9F5, 0xFF181715,
            0xFFFAF9F5, R.style.Creme, new int[]{0xFFCC785C, 0xFFE8A55A, 0xFF5DB8A6, 0xFFE8E0D2, 0xFF3D3D3A, 0xFFEFE9DE}),
    ORIGINE("sans-serif-black", 20, 0xFF2F2A6B, 0xFF2F2942, 0xFFFF6B4A, 0xFF1B1726, 0xFFFFFFFF, 0xFF1B1726, 0xFFFFFFFF, 0xFF17141F,
            0xFFFFFFFF, R.style.Origine, new int[]{0xFFFF6B4A, 0xFFFFC531, 0xFF7FD8C8, 0xFF6DB4FF, 0xFFC9B6FF, 0xFFDDDAE6});

    final String font;
    final int radius, splash, card, toss, tossInk, keep, ink, bg, night, light, theme;
    private final int[] tiles;

    Look(String font, int radius, int splash, int card, int toss, int tossInk, int keep, int ink, int bg, int night, int light,
         int theme, int[] tiles) {
        this.font = font;
        this.radius = radius;
        this.splash = splash;
        this.card = card;
        this.toss = toss;
        this.tossInk = tossInk;
        this.keep = keep;
        this.ink = ink;
        this.bg = bg;
        this.night = night;
        this.light = light;
        this.theme = theme;
        this.tiles = tiles;
    }

    /** Couleur d'un carré du widget. */
    int tile(String kind) {
        switch (kind) {
            case "video": return tiles[0];
            case "photo": return tiles[1];
            case "audio": return tiles[2];
            case "doc": return tiles[3];
            case "app": return tiles[4];
            default: return tiles[5];
        }
    }

    /** Seul le carré des applis du style crème est sombre. */
    boolean darkTile(String kind) {
        return this == CREME && kind.equals("app");
    }

    static Look of(Context c) {
        String s = c.getSharedPreferences("etbim", Context.MODE_PRIVATE).getString("style", "jeu");
        return s.equals("creme") ? CREME : s.equals("origine") ? ORIGINE : JEU;
    }

    /** Vrai si le style a changé. */
    static boolean set(Context c, String style) {
        Look before = of(c);
        c.getSharedPreferences("etbim", Context.MODE_PRIVATE).edit().putString("style", style).commit();
        return before != of(c);
    }
}
