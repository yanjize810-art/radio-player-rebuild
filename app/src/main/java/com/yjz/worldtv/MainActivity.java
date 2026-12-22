package com.yjz.worldtv;

import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;
import java.text.Collator;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends AppCompatActivity {
    static final String[][] CATS = {
            {"horror", "恐怖惊悚"}, {"news", "新闻"}, {"general", "综合"}, {"entertainment", "娱乐"}, {"movies", "电影"},
            {"series", "电视剧"}, {"music", "音乐"}, {"sports", "体育"}, {"documentary", "纪录片"},
            {"kids", "少儿"}, {"animation", "动画"}, {"education", "教育"}, {"science", "科学"},
            {"culture", "文化"}, {"travel", "旅游"}, {"cooking", "美食"}, {"lifestyle", "生活"},
            {"religious", "宗教"}, {"business", "财经"}, {"comedy", "喜剧"}, {"classic", "经典"},
            {"family", "家庭"}, {"outdoor", "户外"}, {"relax", "放松"}, {"auto", "汽车"},
            {"weather", "天气"}, {"legislative", "议会"}, {"public", "公共"}, {"shop", "购物"},
            {"woman", "女性"}, {"interactive", "互动"}
    };
    static final String[] TOP = {"CN", "HK", "TW", "MO", "US", "GB", "JP", "KR", "TH", "SG", "MY", "RU", "FR", "DE", "IN", "AU", "CA"};

    final ExecutorService exec = Executors.newSingleThreadExecutor();
    final Handler main = new Handler(Looper.getMainLooper());

    String mode = "country"; // country | cat | fav | custom
    String countryCode = "cn", countryName = "中国", catId = "news", catName = "新闻";
    List<Channel> all = new ArrayList<>();
    List<Channel> shown = new ArrayList<>();
    TextView status, picker;
    TextView[] modeChips = new TextView[4];
    EditText search;
    Adapter adapter;
    int cText, cSub, cCard, cAccent, cChip;
    int loadSeq = 0;

    int dp(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        cText = ContextCompat.getColor(this, R.color.text);
        cSub = ContextCompat.getColor(this, R.color.sub);
        cCard = ContextCompat.getColor(this, R.color.card);
        cAccent = ContextCompat.getColor(this, R.color.accent);
        cChip = ContextCompat.getColor(this, R.color.chip);

        mode = Store.get(this, "mode", "country");
        countryCode = Store.get(this, "cc", "cn");
        countryName = Store.get(this, "cn", "中国");
        catId = Store.get(this, "cat", "news");
        catName = Store.get(this, "catn", "新闻");

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setFitsSystemWindows(true);
        root.setPadding(dp(14), dp(10), dp(14), 0);

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = new TextView(this);
        title.setText("世界电视");
        title.setTextSize(24);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(cText);
        head.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        TextView refresh = chip("刷新", false);
        refresh.setOnClickListener(v -> load(true));
        head.addView(refresh);
        TextView src = chip("自定义源", false);
        LinearLayout.LayoutParams lpS = new LinearLayout.LayoutParams(-2, -2);
        lpS.leftMargin = dp(8);
        src.setOnClickListener(v -> askCustom());
        head.addView(src, lpS);
        root.addView(head);

        LinearLayout modes = new LinearLayout(this);
        modes.setPadding(0, dp(12), 0, 0);
        String[] labels = {"按国家", "按类别", "收藏", "自定义"};
        String[] keys = {"country", "cat", "fav", "custom"};
        for (int i = 0; i < 4; i++) {
            TextView t = chip(labels[i], false);
            final String k = keys[i];
            t.setOnClickListener(v -> {
                if (k.equals("custom") && Store.get(this, "custom", "").isEmpty()) { askCustom(); return; }
                mode = k; Store.put(this, "mode", k); refreshModeUi(); load(false);
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.rightMargin = dp(8);
            modes.addView(t, lp);
            modeChips[i] = t;
        }
        root.addView(modes);

        picker = chip("", true);
        picker.setOnClickListener(v -> pick());
        LinearLayout.LayoutParams lpP = new LinearLayout.LayoutParams(-1, -2);
        lpP.topMargin = dp(10);
        root.addView(picker, lpP);

        search = new EditText(this);
        search.setHint("搜索频道名");
        search.setSingleLine(true);
        search.setTextColor(cText);
        search.setHintTextColor(cSub);
        search.setBackground(round(cCard, 12));
        search.setPadding(dp(14), dp(10), dp(14), dp(10));
        search.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a, int c, int d) {}
            public void onTextChanged(CharSequence s, int a, int c, int d) {}
            public void afterTextChanged(Editable e) { filter(); }
        });
        LinearLayout.LayoutParams lpE = new LinearLayout.LayoutParams(-1, -2);
        lpE.topMargin = dp(10);
        root.addView(search, lpE);

        status = new TextView(this);
        status.setTextColor(cSub);
        status.setTextSize(13);
        status.setPadding(dp(2), dp(8), 0, dp(6));
        root.addView(status);

        RecyclerView rv = new RecyclerView(this);
        rv.setLayoutManager(new LinearLayoutManager(this));
        adapter = new Adapter();
        rv.setAdapter(adapter);
        root.addView(rv, new LinearLayout.LayoutParams(-1, 0, 1));

        setContentView(root);
        refreshModeUi();
        load(false);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (adapter != null) {
            if (mode.equals("fav")) load(false); else adapter.notifyDataSetChanged();
        }
    }

    GradientDrawable round(int color, int r) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(r));
        return g;
    }

    TextView chip(String s, boolean big) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextColor(cText);
        t.setTextSize(big ? 15 : 14);
        t.setPadding(dp(14), dp(big ? 11 : 7), dp(14), dp(big ? 11 : 7));
        t.setBackground(round(big ? cCard : cChip, big ? 12 : 16));
        return t;
    }

    void refreshModeUi() {
        String[] keys = {"country", "cat", "fav", "custom"};
        for (int i = 0; i < 4; i++) {
            boolean on = keys[i].equals(mode);
            modeChips[i].setBackground(round(on ? cAccent : cChip, 16));
            modeChips[i].setTextColor(on ? 0xFFFFFFFF : cText);
        }
        switch (mode) {
            case "country": picker.setVisibility(View.VISIBLE); picker.setText("国家/地区：" + countryName + "（点此切换）"); break;
            case "cat": picker.setVisibility(View.VISIBLE); picker.setText("类别：" + catName + "（点此切换）"); break;
            case "custom": picker.setVisibility(View.VISIBLE); picker.setText("自定义源：" + Store.get(this, "custom", "")); break;
            default: picker.setVisibility(View.GONE);
        }
    }

    void load(boolean force) {
        final int seq = ++loadSeq;
        final String m = mode;
        status.setText("加载中…");
        all = new ArrayList<>();
        filter();
        if (m.equals("fav")) {
            all = Store.favs(this);
            status.setText(all.isEmpty() ? "还没有收藏。长按频道可以收藏。" : "收藏 " + all.size() + " 个");
            filter();
            return;
        }
        final Context ctx = getApplicationContext();
        final String cc = countryCode, cat = catId, custom = Store.get(this, "custom", "");
        exec.execute(() -> {
            String err = null;
            List<Channel> res = new ArrayList<>();
            try {
                String text;
                if (m.equals("country")) text = Net.fetchIptv(ctx, "iptv/countries/" + cc + ".m3u", force);
                else if (m.equals("cat") && cat.equals("horror")) text = Net.fetchIptv(ctx, "iptv/index.m3u", force);
                else if (m.equals("cat")) text = Net.fetchIptv(ctx, "iptv/categories/" + cat + ".m3u", force);
                else text = Net.fetchUrl(ctx, custom);
                res = Net.parseM3u(text);
                if (m.equals("cat") && cat.equals("horror")) res = horror(res);
            } catch (Exception e) {
                String msg = String.valueOf(e.getMessage());
                err = msg.contains("404") ? "这里暂时没有频道" : "列表加载失败：" + msg + "。国内一般要开梯子再点“刷新”。";
            }
            final List<Channel> fr = res;
            final String fe = err;
            main.post(() -> {
                if (seq != loadSeq) return;
                all = fr;
                status.setText(fe != null ? fe : "共 " + fr.size() + " 个频道 · 点播放，长按收藏");
                filter();
            });
        });
    }

    static final java.util.regex.Pattern HORROR = java.util.regex.Pattern.compile(
            "horror|terror|thriller|scream|fear|suspense|mystery|paranormal|zombie|uzhas|chiller|恐怖|惊悚|驚悚|灵异|靈異|鬼|悬疑|懸疑",
            java.util.regex.Pattern.CASE_INSENSITIVE);

    static List<Channel> horror(List<Channel> in) {
        List<Channel> out = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (Channel c : in) {
            String n = c.name;
            if (!HORROR.matcher(n).find()) continue;
            if (n.toLowerCase(Locale.ROOT).contains("science theater")) continue;
            if (seen.add(c.url)) out.add(c);
        }
        // Chinese-language ones first
        List<Channel> zh = new ArrayList<>(), rest = new ArrayList<>();
        for (Channel c : out) {
            if (c.name.matches(".*[\\u4e00-\\u9fa5].*")) zh.add(c); else rest.add(c);
        }
        zh.addAll(rest);
        return zh;
    }

    void filter() {
        String q = search == null ? "" : search.getText().toString().trim().toLowerCase(Locale.ROOT);
        shown = new ArrayList<>();
        for (Channel c : all) {
            if (q.isEmpty() || c.name.toLowerCase(Locale.ROOT).contains(q) || c.group.toLowerCase(Locale.ROOT).contains(q)) shown.add(c);
        }
        if (adapter != null) adapter.notifyDataSetChanged();
    }

    void pick() {
        if (mode.equals("custom")) { askCustom(); return; }
        final List<String[]> items = new ArrayList<>();
        if (mode.equals("country")) {
            items.add(new String[]{"int", "国际频道"});
            Locale zh = Locale.SIMPLIFIED_CHINESE;
            Set<String> top = new LinkedHashSet<>(Arrays.asList(TOP));
            for (String c : TOP) items.add(new String[]{code(c), new Locale("", c).getDisplayCountry(zh)});
            List<String[]> rest = new ArrayList<>();
            for (String c : Locale.getISOCountries()) {
                if (top.contains(c)) continue;
                rest.add(new String[]{code(c), new Locale("", c).getDisplayCountry(zh)});
            }
            final Collator col = Collator.getInstance(Locale.CHINA);
            Collections.sort(rest, (a, b2) -> col.compare(a[1], b2[1]));
            items.addAll(rest);
            items.add(new String[]{"undefined", "未标注国家"});
        } else {
            for (String[] c : CATS) items.add(new String[]{c[0], c[1]});
        }

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(16), dp(8), dp(16), 0);
        EditText f = new EditText(this);
        f.setHint("搜索");
        f.setSingleLine(true);
        box.addView(f);
        ListView lv = new ListView(this);
        final List<String[]> vis = new ArrayList<>(items);
        final ArrayAdapter<String> aa = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1, new ArrayList<>());
        for (String[] it : vis) aa.add(it[1]);
        lv.setAdapter(aa);
        box.addView(lv, new LinearLayout.LayoutParams(-1, dp(420)));
        final AlertDialog d = new AlertDialog.Builder(this)
                .setTitle(mode.equals("country") ? "选择国家/地区" : "选择类别")
                .setView(box).setNegativeButton("取消", null).create();
        f.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a, int c, int e) {}
            public void onTextChanged(CharSequence s, int a, int c, int e) {}
            public void afterTextChanged(Editable e) {
                String q = e.toString().trim().toLowerCase(Locale.ROOT);
                vis.clear(); aa.clear();
                for (String[] it : items) {
                    if (q.isEmpty() || it[1].toLowerCase(Locale.ROOT).contains(q) || it[0].contains(q)) { vis.add(it); aa.add(it[1]); }
                }
                aa.notifyDataSetChanged();
            }
        });
        lv.setOnItemClickListener((p, v, pos, id) -> {
            String[] it = vis.get(pos);
            if (mode.equals("country")) {
                countryCode = it[0]; countryName = it[1];
                Store.put(this, "cc", it[0]); Store.put(this, "cn", it[1]);
            } else {
                catId = it[0]; catName = it[1];
                Store.put(this, "cat", it[0]); Store.put(this, "catn", it[1]);
            }
            search.setText("");
            d.dismiss();
            refreshModeUi();
            load(false);
        });
        d.show();
    }

    static String code(String iso) {
        return iso.equals("GB") ? "uk" : iso.toLowerCase(Locale.ROOT);
    }

    void askCustom() {
        final EditText e = new EditText(this);
        e.setHint("粘贴 m3u / m3u8 列表网址");
        e.setInputType(InputType.TYPE_TEXT_VARIATION_URI);
        e.setText(Store.get(this, "custom", ""));
        LinearLayout box = new LinearLayout(this);
        box.setPadding(dp(20), dp(8), dp(20), 0);
        box.addView(e, new LinearLayout.LayoutParams(-1, -2));
        new AlertDialog.Builder(this)
                .setTitle("自定义直播源")
                .setMessage("可以填别人分享的 IPTV 列表网址（m3u）。")
                .setView(box)
                .setPositiveButton("确定", (dd, w) -> {
                    String u = e.getText().toString().trim();
                    if (u.isEmpty()) return;
                    if (u.endsWith(".m3u8") && !u.contains("playlist")) {
                        // a single stream: play directly
                        Channel c = new Channel(); c.name = "自定义直播"; c.url = u;
                        Holder.list = new ArrayList<>(Collections.singletonList(c)); Holder.index = 0;
                        startActivity(new Intent(this, PlayerActivity.class));
                        return;
                    }
                    Store.put(this, "custom", u);
                    mode = "custom"; Store.put(this, "mode", "custom");
                    refreshModeUi(); load(true);
                })
                .setNegativeButton("取消", null).show();
    }

    class VH extends RecyclerView.ViewHolder {
        ImageView logo; TextView name, sub;
        VH(View v, ImageView l, TextView n, TextView s) { super(v); logo = l; name = n; sub = s; }
    }

    class Adapter extends RecyclerView.Adapter<VH> {
        @Override
        public VH onCreateViewHolder(ViewGroup parent, int type) {
            LinearLayout row = new LinearLayout(MainActivity.this);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(dp(12), dp(10), dp(12), dp(10));
            row.setBackground(round(cCard, 12));
            RecyclerView.LayoutParams lp = new RecyclerView.LayoutParams(-1, -2);
            lp.bottomMargin = dp(8);
            row.setLayoutParams(lp);
            ImageView iv = new ImageView(MainActivity.this);
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            iv.setBackground(round(cChip, 8));
            row.addView(iv, new LinearLayout.LayoutParams(dp(64), dp(44)));
            LinearLayout col = new LinearLayout(MainActivity.this);
            col.setOrientation(LinearLayout.VERTICAL);
            col.setPadding(dp(12), 0, 0, 0);
            TextView n = new TextView(MainActivity.this);
            n.setTextColor(cText); n.setTextSize(16); n.setMaxLines(2);
            TextView s = new TextView(MainActivity.this);
            s.setTextColor(cSub); s.setTextSize(12); s.setSingleLine(true);
            col.addView(n); col.addView(s);
            row.addView(col, new LinearLayout.LayoutParams(0, -2, 1));
            return new VH(row, iv, n, s);
        }

        @Override
        public void onBindViewHolder(VH h, int pos) {
            Channel c = shown.get(pos);
            h.name.setText(c.name);
            String g = c.group.isEmpty() ? "" : c.group.replace(";", " · ");
            boolean fav = Store.isFav(MainActivity.this, c);
            h.sub.setText((fav ? "已收藏  " : "") + g);
            ImageLoader.load(h.logo, c.logo);
            h.itemView.setOnClickListener(v -> {
                Holder.list = new ArrayList<>(shown);
                Holder.index = h.getBindingAdapterPosition();
                startActivity(new Intent(MainActivity.this, PlayerActivity.class));
            });
            h.itemView.setOnLongClickListener(v -> {
                boolean now = Store.toggleFav(MainActivity.this, c);
                Toast.makeText(MainActivity.this, now ? "已收藏" : "已取消收藏", Toast.LENGTH_SHORT).show();
                if (mode.equals("fav")) load(false); else notifyItemChanged(h.getBindingAdapterPosition());
                return true;
            });
        }

        @Override
        public int getItemCount() { return shown.size(); }
    }
}
