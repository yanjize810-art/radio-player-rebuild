package com.yjz.worldtv;

import org.json.JSONObject;

public class Channel {
    public String name = "", url = "", logo = "", group = "", ua = "", referer = "";

    public JSONObject toJson() {
        JSONObject o = new JSONObject();
        try {
            o.put("n", name); o.put("u", url); o.put("l", logo);
            o.put("g", group); o.put("a", ua); o.put("r", referer);
        } catch (Exception ignored) {}
        return o;
    }

    public static Channel fromJson(JSONObject o) {
        Channel c = new Channel();
        c.name = o.optString("n"); c.url = o.optString("u"); c.logo = o.optString("l");
        c.group = o.optString("g"); c.ua = o.optString("a"); c.referer = o.optString("r");
        return c;
    }
}
