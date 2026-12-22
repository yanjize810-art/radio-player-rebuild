package com.yjz.worldtv;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Handler;
import android.os.Looper;
import android.util.LruCache;
import android.widget.ImageView;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class ImageLoader {
    static final LruCache<String, Bitmap> cache = new LruCache<>(200);
    static final Set<String> failed = new HashSet<>();
    static final ExecutorService pool = Executors.newFixedThreadPool(4);
    static final Handler main = new Handler(Looper.getMainLooper());

    public static void load(ImageView iv, String url) {
        iv.setTag(url);
        iv.setImageDrawable(null);
        if (url == null || url.isEmpty() || failed.contains(url)) return;
        Bitmap b = cache.get(url);
        if (b != null) { iv.setImageBitmap(b); return; }
        pool.execute(() -> {
            Bitmap bm = null;
            try {
                byte[] data = Net.get(url, 10000);
                BitmapFactory.Options o = new BitmapFactory.Options();
                o.inJustDecodeBounds = true;
                BitmapFactory.decodeByteArray(data, 0, data.length, o);
                int s = 1;
                while (o.outWidth / s > 256 || o.outHeight / s > 256) s *= 2;
                BitmapFactory.Options o2 = new BitmapFactory.Options();
                o2.inSampleSize = s;
                bm = BitmapFactory.decodeByteArray(data, 0, data.length, o2);
            } catch (Throwable ignored) {}
            final Bitmap fb = bm;
            main.post(() -> {
                if (fb == null) { failed.add(url); return; }
                cache.put(url, fb);
                if (url.equals(iv.getTag())) iv.setImageBitmap(fb);
            });
        });
    }
}
