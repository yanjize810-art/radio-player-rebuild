package com.yjz.worldtv;

import android.content.Intent;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.VideoView;
import androidx.annotation.OptIn;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;
import androidx.media3.common.MediaItem;
import androidx.media3.common.MimeTypes;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.datasource.DefaultHttpDataSource;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory;
import androidx.media3.ui.PlayerView;
import java.util.HashMap;
import java.util.Map;

@OptIn(markerClass = UnstableApi.class)
public class PlayerActivity extends AppCompatActivity {
    ExoPlayer player;
    PlayerView pv;
    VideoView vv;
    LinearLayout bar, errBox;
    TextView title, errText, loading;
    boolean systemCore = false;
    final Handler main = new Handler(Looper.getMainLooper());

    int dp(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    Channel cur() {
        if (Holder.list.isEmpty()) return null;
        if (Holder.index < 0) Holder.index = Holder.list.size() - 1;
        if (Holder.index >= Holder.list.size()) Holder.index = 0;
        return Holder.list.get(Holder.index);
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        WindowInsetsControllerCompat ic = WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView());
        ic.hide(WindowInsetsCompat.Type.systemBars());
        ic.setSystemBarsBehavior(WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xFF000000);

        vv = new VideoView(this);
        vv.setVisibility(View.GONE);
        FrameLayout.LayoutParams lpV = new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER);
        root.addView(vv, lpV);

        pv = new PlayerView(this);
        pv.setKeepScreenOn(true);
        root.addView(pv, new FrameLayout.LayoutParams(-1, -1));

        loading = new TextView(this);
        loading.setTextColor(0xFFFFFFFF);
        loading.setTextSize(15);
        loading.setText("连接中…");
        root.addView(loading, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));

        bar = new LinearLayout(this);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(16), dp(14), dp(16), dp(14));
        bar.setBackgroundColor(0x99000000);
        title = new TextView(this);
        title.setTextColor(0xFFFFFFFF);
        title.setTextSize(16);
        title.setSingleLine(true);
        bar.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        bar.addView(btn("上一台", v -> step(-1)));
        bar.addView(btn("下一台", v -> step(1)));
        bar.addView(btn("收藏", v -> {
            Channel c = cur();
            if (c == null) return;
            boolean now = Store.toggleFav(this, c);
            android.widget.Toast.makeText(this, now ? "已收藏" : "已取消收藏", android.widget.Toast.LENGTH_SHORT).show();
        }));
        bar.addView(btn("外部播放器", v -> external()));
        root.addView(bar, new FrameLayout.LayoutParams(-1, -2, Gravity.TOP));

        errBox = new LinearLayout(this);
        errBox.setOrientation(LinearLayout.VERTICAL);
        errBox.setGravity(Gravity.CENTER);
        errBox.setPadding(dp(20), dp(16), dp(20), dp(16));
        GradientDrawable g = new GradientDrawable();
        g.setColor(0xCC1A1D24);
        g.setCornerRadius(dp(14));
        errBox.setBackground(g);
        errText = new TextView(this);
        errText.setTextColor(0xFFFFFFFF);
        errText.setTextSize(15);
        errText.setGravity(Gravity.CENTER);
        errBox.addView(errText);
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER);
        row.setPadding(0, dp(12), 0, 0);
        row.addView(btn("重试", v -> play()));
        row.addView(btn("换内核", v -> { systemCore = !systemCore; play(); }));
        row.addView(btn("下一台", v -> step(1)));
        errBox.addView(row);
        errBox.setVisibility(View.GONE);
        root.addView(errBox, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));

        setContentView(root);

        pv.setControllerVisibilityListener((PlayerView.ControllerVisibilityListener) vis -> {
            if (!systemCore) bar.setVisibility(vis);
        });
        vv.setOnClickListener(v -> bar.setVisibility(bar.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE));
        play();
    }

    TextView btn(String s, View.OnClickListener l) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextColor(0xFFFFFFFF);
        t.setTextSize(14);
        t.setPadding(dp(12), dp(7), dp(12), dp(7));
        GradientDrawable g = new GradientDrawable();
        g.setColor(0x33FFFFFF);
        g.setCornerRadius(dp(14));
        t.setBackground(g);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
        lp.leftMargin = dp(8);
        t.setLayoutParams(lp);
        t.setOnClickListener(l);
        return t;
    }

    void step(int d) {
        Holder.index += d;
        play();
    }

    Map<String, String> headers(Channel c) {
        Map<String, String> h = new HashMap<>();
        if (!c.referer.isEmpty()) { h.put("Referer", c.referer); h.put("Origin", origin(c.referer)); }
        h.put("User-Agent", c.ua.isEmpty() ? Net.UA : c.ua);
        return h;
    }

    static String origin(String u) {
        try { Uri x = Uri.parse(u); return x.getScheme() + "://" + x.getHost(); } catch (Exception e) { return u; }
    }

    void releaseAll() {
        if (player != null) { player.release(); player = null; }
        try { vv.stopPlayback(); } catch (Exception ignored) {}
    }

    void play() {
        Channel c = cur();
        if (c == null) { finish(); return; }
        releaseAll();
        errBox.setVisibility(View.GONE);
        loading.setVisibility(View.VISIBLE);
        loading.setText("连接中…" + (systemCore ? "（系统内核）" : ""));
        title.setText((Holder.index + 1) + "/" + Holder.list.size() + "  " + c.name);
        bar.setVisibility(View.VISIBLE);

        if (systemCore) {
            pv.setVisibility(View.GONE);
            vv.setVisibility(View.VISIBLE);
            vv.setOnPreparedListener(mp -> { loading.setVisibility(View.GONE); main.postDelayed(() -> bar.setVisibility(View.GONE), 3000); });
            vv.setOnErrorListener((mp, what, extra) -> { showErr("系统内核也播不了（错误 " + what + "/" + extra + "）"); return true; });
            vv.setVideoURI(Uri.parse(c.url), headers(c));
            vv.start();
            return;
        }
        vv.setVisibility(View.GONE);
        pv.setVisibility(View.VISIBLE);

        Map<String, String> h = headers(c);
        String ua = h.remove("User-Agent");
        DefaultHttpDataSource.Factory ds = new DefaultHttpDataSource.Factory()
                .setUserAgent(ua)
                .setAllowCrossProtocolRedirects(true)
                .setConnectTimeoutMs(15000)
                .setReadTimeoutMs(20000)
                .setDefaultRequestProperties(h);
        player = new ExoPlayer.Builder(this)
                .setMediaSourceFactory(new DefaultMediaSourceFactory(this).setDataSourceFactory(ds))
                .build();
        pv.setPlayer(player);
        MediaItem.Builder mb = new MediaItem.Builder().setUri(c.url);
        String low = c.url.toLowerCase();
        if (low.contains(".m3u8") || low.contains("m3u8")) mb.setMimeType(MimeTypes.APPLICATION_M3U8);
        else if (low.contains(".mpd")) mb.setMimeType(MimeTypes.APPLICATION_MPD);
        player.setMediaItem(mb.build());
        player.addListener(new Player.Listener() {
            @Override
            public void onPlaybackStateChanged(int state) {
                if (state == Player.STATE_READY) loading.setVisibility(View.GONE);
                else if (state == Player.STATE_BUFFERING) { loading.setText("缓冲中…"); loading.setVisibility(View.VISIBLE); }
            }

            @Override
            public void onPlayerError(PlaybackException e) {
                if (e.errorCode == PlaybackException.ERROR_CODE_BEHIND_LIVE_WINDOW && player != null) {
                    player.seekToDefaultPosition();
                    player.prepare();
                    return;
                }
                showErr(reason(e));
            }
        });
        player.setPlayWhenReady(true);
        player.prepare();
    }

    String reason(PlaybackException e) {
        switch (e.errorCode) {
            case PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_FAILED:
                return "连不上这个台。国内多数海外台要开梯子；也可能台已停播。";
            case PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_TIMEOUT:
                return "连接超时，网络慢或台已停播。";
            case PlaybackException.ERROR_CODE_IO_BAD_HTTP_STATUS:
                return "台方拒绝（地区限制或已失效）。";
            case PlaybackException.ERROR_CODE_IO_CLEARTEXT_NOT_PERMITTED:
                return "不允许明文连接。";
            case PlaybackException.ERROR_CODE_PARSING_CONTAINER_MALFORMED:
            case PlaybackException.ERROR_CODE_PARSING_MANIFEST_MALFORMED:
            case PlaybackException.ERROR_CODE_PARSING_CONTAINER_UNSUPPORTED:
            case PlaybackException.ERROR_CODE_PARSING_MANIFEST_UNSUPPORTED:
                return "格式不支持，试试“换内核”或外部播放器。";
            case PlaybackException.ERROR_CODE_DECODER_INIT_FAILED:
            case PlaybackException.ERROR_CODE_DECODING_FAILED:
            case PlaybackException.ERROR_CODE_DECODING_FORMAT_UNSUPPORTED:
                return "手机解不了这个画面编码，试试“换内核”。";
            default:
                return "播放失败：" + e.getErrorCodeName();
        }
    }

    void showErr(String s) {
        loading.setVisibility(View.GONE);
        bar.setVisibility(View.VISIBLE);
        errText.setText(s);
        errBox.setVisibility(View.VISIBLE);
    }

    void external() {
        Channel c = cur();
        if (c == null) return;
        try {
            Intent i = new Intent(Intent.ACTION_VIEW);
            i.setDataAndType(Uri.parse(c.url), "video/*");
            startActivity(Intent.createChooser(i, "用其他播放器打开"));
        } catch (Exception e) {
            showErr("手机里没有能打开的播放器。");
        }
    }

    @Override
    protected void onStop() {
        super.onStop();
        releaseAll();
    }

    @Override
    protected void onRestart() {
        super.onRestart();
        play();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        releaseAll();
    }
}
