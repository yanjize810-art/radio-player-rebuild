package com.yjz.worldtv;

import android.content.Context;
import android.content.SharedPreferences;
import org.json.JSONArray;
import java.util.ArrayList;
import java.util.List;

public class Store {
    static SharedPreferences sp(Context c) { return c.getSharedPreferences("tv", Context.MODE_PRIVATE); }

    public static List<Channel> favs(Context c) {
        List<Channel> l = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(sp(c).getString("favs", "[]"));
            for (int i = 0; i < a.length(); i++) l.add(Channel.fromJson(a.getJSONObject(i)));
        } catch (Exception ignored) {}
        return l;
    }

    static void saveFavs(Context c, List<Channel> l) {
        JSONArray a = new JSONArray();
        for (Channel ch : l) a.put(ch.toJson());
        sp(c).edit().putString("favs", a.toString()).apply();
    }

    public static boolean isFav(Context c, Channel ch) {
        for (Channel f : favs(c)) if (f.url.equals(ch.url)) return true;
        return false;
    }

    /** returns true if now favourite */
    public static boolean toggleFav(Context c, Channel ch) {
        List<Channel> l = favs(c);
        for (int i = 0; i < l.size(); i++) {
            if (l.get(i).url.equals(ch.url)) { l.remove(i); saveFavs(c, l); return false; }
        }
        l.add(0, ch);
        saveFavs(c, l);
        return true;
    }

    public static String get(Context c, String k, String d) { return sp(c).getString(k, d); }
    public static void put(Context c, String k, String v) { sp(c).edit().putString(k, v).apply(); }
}
