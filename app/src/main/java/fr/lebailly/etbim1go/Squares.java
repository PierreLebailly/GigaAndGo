package fr.lebailly.etbim1go;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Range des tailles en carrés aussi carrés que possible (treemap « squarified »). */
final class Squares {
    static final class Tile {
        final String key;
        final long bytes;
        double v;
        float x, y, w, h;

        Tile(String key, long bytes) {
            this.key = key;
            this.bytes = bytes;
        }
    }

    private Squares() {
    }

    static List<Tile> layout(Map<String, Long> sizes, float width, float height) {
        List<Tile> a = new ArrayList<>();
        double tot = 0;
        for (Map.Entry<String, Long> e : sizes.entrySet())
            if (e.getValue() > 0) {
                a.add(new Tile(e.getKey(), e.getValue()));
                tot += e.getValue();
            }
        double sum = 0;
        for (Tile t : a) sum += t.v = Math.max(t.bytes, tot * .05); // un carré reste toujours touchable
        a.sort((p, q) -> Double.compare(q.v, p.v));
        double k = (double) width * height / sum, x = 0, y = 0, w = width, h = height;
        int i = 0;
        while (i < a.size()) {
            double side = Math.min(w, h), row = 0, worst = Double.MAX_VALUE;
            int from = i;
            while (i < a.size()) {
                double next = row + a.get(i).v * k, th = next / side, bad = 0;
                for (int j = from; j <= i; j++) {
                    double l = a.get(j).v * k / th;
                    bad = Math.max(bad, Math.max(l / th, th / l));
                }
                if (i > from && bad > worst) break;
                row = next;
                worst = bad;
                i++;
            }
            double th = row / side, p = 0;
            boolean side1 = w >= h;
            for (int j = from; j < i; j++) {
                Tile t = a.get(j);
                double l = t.v * k / th;
                t.x = (float) (side1 ? x : x + p);
                t.y = (float) (side1 ? y + p : y);
                t.w = (float) (side1 ? th : l);
                t.h = (float) (side1 ? l : th);
                p += l;
            }
            if (side1) {
                x += th;
                w -= th;
            } else {
                y += th;
                h -= th;
            }
        }
        return a;
    }
}
