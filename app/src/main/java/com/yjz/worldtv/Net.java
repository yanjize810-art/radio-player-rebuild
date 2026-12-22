package com.yjz.worldtv;

import android.content.Context;
import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;

public class Net {
    public static final String UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36";
    static final String[] MIRRORS = {
            "https://iptv-org.github.io/",
            "https://cdn.jsdelivr.net/gh/iptv-org/iptv@gh-pages/",
            "https://fastly.jsdelivr.net/gh/iptv-org/iptv@gh-pages/"
    };

    public static byte[] get(String u, int timeoutMs) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(u).openConnection();
        c.setConnectTimeout(timeoutMs);
        c.setReadTimeout(timeoutMs);
        c.setInstanceFollowRedirects(true);
        c.setRequestProperty("User-Agent", UA);
        int code = c.getResponseCode();
        if (code >= 400) throw new IOException("HTTP " + code);
        try (InputStream in = c.getInputStream()) {
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            int n;
            while ((n = in.read(b)) > 0) bo.write(b, 0, n);
            return bo.toByteArray();
        } finally {
            c.disconnect();
        }
    }

    /** path like "iptv/countries/cn.m3u" ; tries mirrors, caches result. */
    public static String fetchIptv(Context ctx, String path, boolean force) throws IOException {
        File cache = new File(ctx.getCacheDir(), path.replace('/', '_'));
        if (!force && cache.exists() && System.currentTimeMillis() - cache.lastModified() < 6 * 3600_000L) {
            return read(cache);
        }
        IOException last = null;
        for (String m : MIRRORS) {
            String full;
            if (m.contains("jsdelivr")) {
                if (!path.startsWith("iptv/")) continue;
                full = m + path.substring(5);
            } else full = m + path;
            try {
                String s = new String(get(full, 15000), "UTF-8");
                try (FileOutputStream fo = new FileOutputStream(cache)) { fo.write(s.getBytes("UTF-8")); }
                return s;
            } catch (IOException e) { last = e; }
        }
        if (cache.exists()) return read(cache);
        throw last != null ? last : new IOException("无法连接");
    }

    public static String fetchUrl(Context ctx, String url) throws IOException {
        File cache = new File(ctx.getCacheDir(), "custom_" + Integer.toHexString(url.hashCode()));
        try {
            String s = new String(get(url, 20000), "UTF-8");
            try (FileOutputStream fo = new FileOutputStream(cache)) { fo.write(s.getBytes("UTF-8")); }
            return s;
        } catch (IOException e) {
            if (cache.exists()) return read(cache);
            throw e;
        }
    }

    static String read(File f) throws IOException {
        try (FileInputStream in = new FileInputStream(f)) {
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            int n;
            while ((n = in.read(b)) > 0) bo.write(b, 0, n);
            return bo.toString("UTF-8");
        }
    }

    public static List<Channel> parseM3u(String text) {
        List<Channel> out = new ArrayList<>();
        Channel cur = null;
        for (String raw : text.split("\n")) {
            String line = raw.trim();
            if (line.isEmpty()) continue;
            if (line.startsWith("#EXTINF")) {
                cur = new Channel();
                cur.logo = attr(line, "tvg-logo");
                cur.group = attr(line, "group-title");
                String ua = attr(line, "http-user-agent");
                if (!ua.isEmpty()) cur.ua = ua;
                String ref = attr(line, "http-referrer");
                if (!ref.isEmpty()) cur.referer = ref;
                int q = lastCommaOutsideQuotes(line);
                cur.name = q >= 0 ? line.substring(q + 1).trim() : "未命名";
            } else if (line.startsWith("#EXTVLCOPT:")) {
                if (cur == null) continue;
                String v = line.substring(11);
                if (v.startsWith("http-user-agent=")) cur.ua = v.substring(16);
                else if (v.startsWith("http-referrer=")) cur.referer = v.substring(14);
            } else if (line.startsWith("#")) {
                // ignore
            } else {
                if (cur == null) { cur = new Channel(); cur.name = line; }
                cur.url = line;
                out.add(cur);
                cur = null;
            }
        }
        return out;
    }

    static int lastCommaOutsideQuotes(String s) {
        boolean q = false; int pos = -1;
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (ch == '"') q = !q;
            else if (ch == ',' && !q) { pos = i; break; }
        }
        return pos;
    }

    static String attr(String line, String key) {
        String k = key + "=\"";
        int i = line.indexOf(k);
        if (i < 0) return "";
        int j = line.indexOf('"', i + k.length());
        if (j < 0) return "";
        return line.substring(i + k.length(), j);
    }
}
