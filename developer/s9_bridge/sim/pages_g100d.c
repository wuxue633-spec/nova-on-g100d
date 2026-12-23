/* pages_g100d.c - Original NOVA menu pages adapted for Panasonic DC-G100D (V1.5, RAM-only).
 * Keeps 100% of NOVA's Looks, Film Library, Live LUT, Tone Tuner, Colour Mixer, Overlays,
 * Interface, Tools, and About screens; hides unported GX80-specific hardware pokes.
 */
#include "menu.h"
#include "feat.h"
#include "lutgroups.h"
#include "i18n.h"

#define N(a) (int)(sizeof(a) / sizeof(a[0]))
#include "preview_version.h"

extern u32  g100d_shutter_count(void);
extern u32  g100d_power_count(void);
extern int  g100d_apply_video_bitrates(int fhd_mode, int uhd_mode);
extern int  g100d_set_rec_limit_off(int off);
extern int  g100d_set_sscan(int on, u32 hz_x100);
extern int  g100d_set_opengate(int mode);
extern int  g100d_set_alli(int on);
extern int  g100d_is_4kphoto(void);
extern int  g100d_rec_fmt_is_mp4(void);

static void look_changed(item *it) { (void)it; feat_apply_look(); }
void pages_lang_names(void);
static void theme_changed(item *it);
static int og_applied;
/* menu.c changes a binding before its callback. Commit only accepted edits. */
static int edit_fhd, edit_4k, edit_scan, edit_hz;
static void sync_video_controls(void)
{
    edit_fhd = cfg.vq; edit_4k = cfg.br4k;
    edit_scan = cfg.sscan; edit_hz = cfg.sscan_hz;
}
extern int g100d_tune_sscan(u32 hz_x100);
void g100d_restore_video(void)
{
    if (p_recording()) { cfg.open_gate = og_applied; return; }
    if (cfg.rec_limit_off && g100d_set_rec_limit_off(1) != 4) cfg.rec_limit_off = 0;
    cfg.vq = 0; cfg.br4k = 0;
    g100d_apply_video_bitrates(0, 0);
    if (cfg.sscan && !g100d_set_sscan(1, (u32)cfg.sscan_hz)) cfg.sscan = 0;
    sync_video_controls();
    if (cfg.open_gate || og_applied) {
        if (cfg.open_gate && (g100d_is_4kphoto() || !g100d_rec_fmt_is_mp4())) {
            cfg.open_gate = 0;
            if (og_applied && g100d_set_opengate(0)) og_applied = 0;
        } else if (g100d_set_opengate(cfg.open_gate)) og_applied = cfg.open_gate;
        else cfg.open_gate = og_applied;
    }
}
void g100d_og_poll(void)
{
    if (og_applied && !p_recording() && g100d_is_4kphoto()) {
        if (g100d_set_opengate(0)) {
            og_applied = 0;
            cfg.open_gate = 0;
            feat_note(tr("Open gate off: 4K Photo selected (shares the sensor window)"), 2500);
        }
    }
}
static void act_reset(item *it)
{
    (void)it;
    if (p_recording()) { menu_toast(tr("Stop recording first"), 1600); return; }
    if (og_applied && !g100d_set_opengate(0)) {
        menu_toast(tr("Open Gate patch site mismatch"), 1800); return;
    }
    og_applied = 0;
    if (cfg.rec_limit_off) g100d_set_rec_limit_off(0);
    if (cfg.sscan) g100d_set_sscan(0, (u32)cfg.sscan_hz);
    if ((cfg.vq || cfg.br4k) && !g100d_apply_video_bitrates(0, 0)) {
        menu_toast(tr("Video settings could not be applied"), 1600); return;
    }
    feat_reset_all();
    sync_video_controls();
    theme_changed(0);
    menu_toast(tr("NOVA settings reset"), 1600);
}
static const char *inf_cfg(item *it) { (void)it; return feat_cfg_state(); }

/* Word-wrapped small text (supports both ASCII spaces and UTF-8 CJK characters) */
static int wrap(const char *s, int x, int y, int w, u32 c)
{
    char line[96]; int n = 0, lines = 0; s = tr(s);
    while (*s) {
        const char *e = s;
        if ((u8)*e >= 0x80) {
            /* Single UTF-8 multibyte character as a breakable token */
            e++;
            while ((*e & 0xC0) == 0x80) e++;
        } else {
            while (*e && *e != ' ' && (u8)*e < 0x80) e++;
        }
        int wl = (int)(e - s);
        char t[96]; int k = 0;
        for (int i = 0; i < n && k < 92; i++) t[k++] = line[i];
        int add_sp = (n > 0 && (u8)line[n - 1] < 0x80 && (u8)*s < 0x80);
        if (add_sp && k < 92) t[k++] = ' ';
        for (int i = 0; i < wl && k < 92; i++) t[k++] = s[i];
        t[k] = 0;
        if (n && g_text_w(&F_SMALL, t) > w) {
            line[n] = 0; g_text(&F_SMALL, x, y + lines * 19, line, c); lines++; n = 0;
            continue;
        }
        for (int i = 0; i < k; i++) line[i] = t[i];
        n = k;
        s = (*e == ' ') ? e + 1 : e;
    }
    if (n) { line[n] = 0; g_text(&F_SMALL, x, y + lines * 19, line, c); lines++; }
    return lines;
}

static int preview_look = -1;
static void curve_panel(const page *p, int sel, int x, int y, int w, int h)
{
    (void)p; (void)sel; (void)h;
    int lk = preview_look >= 0 ? preview_look : cfg.look;
    int gx = x + 16, gy = y + 46, gw = w - 32, gh = 150;
    const char *nm = lk ? look_get(lk)->name : (tone_active() ? "Custom tone" : "Camera default");
    g_text(&F_BOLD, x + 16, y + 12, nm, T.text);
    g_rrect(gx, gy, gw, gh, 8, RGB(20,20,24));
    for (int i = 1; i < 4; i++) {
        g_fill(gx + gw * i / 4, gy + 4, 1, gh - 8, T.line);
        g_fill(gx + 4, gy + gh * i / 4, gw - 8, 1, T.line);
    }
    static int ys[240], yl[240]; int W = gw - 8, H = gh - 10;
    static u32 ckey;
    u32 key = 0x811c9dc5u ^ (u32)lk ^ ((u32)gx << 10) ^ ((u32)gy << 20);
    { const u8 *q = (const u8 *)&cfg; for (unsigned i = 0; i < sizeof cfg; i++) key = (key ^ q[i]) * 0x01000193u; key ^= (u32)tone_active() << 1; key |= 1; }
    if (key != ckey) {
        ckey = key;
        static const u16 P2[17] = {65535,62757,60097,57550,55109,52773,50535,48393,46341,44376,42495,40693,38968,37316,35734,34219,32768};
        for (int i = 0; i < W; i++) {
            u32 st = (u32)(10 * 256) * (u32)(W - 1 - i) / (u32)(W - 1), si = st >> 8, fr = st & 255, k = fr >> 4, f = fr & 15;
            u32 m = (P2[k] * (16 - f) + P2[k + 1] * f) >> 4;
            u32 xin = (u32)(((unsigned long long)(16384u >> si) * m) >> 16);
            ys[i] = (gy + gh - 5) * 16 - look_curve_y(-1, (int)xin) * H / 1024;
            yl[i] = (gy + gh - 5) * 16 - look_curve_y(lk, (int)xin) * H / 1024;
        }
    }
    for (int pass = 0; pass < 2; pass++) {
        const int *v = pass ? yl : ys; u32 col = pass ? T.accent : T.dim; int th = pass ? 22 : 12;
        for (int i = 0; i < W; i++) {
            int a = v[i > 0 ? i - 1 : 0], b2 = v[i], lo = a < b2 ? a : b2, hi = a < b2 ? b2 : a;
            for (int py = (lo - th) / 16 - 1; py <= (hi + th) / 16 + 1; py++) {
                int c16 = py * 16 + 8, d = c16 < lo ? lo - c16 : (c16 > hi ? c16 - hi : 0), cov = (th + 8 - d) * 255 / 16;
                if (cov <= 0) continue; if (cov > 255) cov = 255;
                g_plot(gx + 4 + i, py, (col & 0xffffff) | ((u32)cov << 24));
            }
        }
    }
    g_text(&F_SMALL, gx, gy + gh + 4, "shadows", T.dim);
    g_text_r(&F_SMALL, gx + gw, gy + gh + 4, "highlights", T.dim);
    int yy = gy + gh + 30;
    if (lk) {
        const look *L = look_get(lk); char b[40]; b[0] = 0;
        yy += 19 * wrap(L->desc, x + 16, yy, w - 32, T.dim) + 8;
        g_text(&F_SMALL, x + 16, yy, L->group < N_LOOK_GROUPS ? look_groups[L->group] : "My looks", T.text);
        b[0] = 0; s_cat(b, "Mix "); fmt_int(b + 4, cfg.look_strength); s_cat(b, "%");
        g_text_r(&F_SMALL, x + w - 16, yy, b, T.text);
    } else wrap("The camera's own curve for the selected Photo Style.", x + 16, yy, w - 32, T.dim);
}

/* ---- Browsers: Looks & Live LUTs ----
 * Replaced on camera by Film Shelf and Live LUT screens (menu.c skips any
 * IT_SUB whose title contains "librar", and s9_g100d.c delegates directly).
 * Keep the full static item/page tables only for PC regression tests to save
 * ~24 KiB of FARPOOL on ARM. */
static const char *inf_cur_look(item *it) { (void)it; return cfg.look ? look_get(cfg.look)->name : tr("Off"); }
static const char *inf_cur_lut(item *it) { (void)it; return (cfg.lut > 0 && cfg.lut <= n_luts) ? lut_name[cfg.lut - 1] : (n_luts ? tr("Off") : "No NOVALUTS.BIN"); }

#ifdef G100D_REGRESSION
#include "look_capacity.h"
static item look_items[PORT_BUILTIN_LOOKS + MAX_USER_LOOKS];
static page look_pages[N_LOOK_GROUPS + 1];
static item look_index[N_LOOK_GROUPS + 2];
static page pg_look_browser;

static item lut_items[MAXLUT];
static page lut_pages[N_LUT_GROUPS];
static item lut_index[N_LUT_GROUPS + 1];
static int n_lut_index;

static const char *inf_look_on(item *it) { return cfg.look == it->min ? "Active" : ""; }
static const char *inf_lut_on(item *it) { return cfg.lut == it->min ? "Active" : ""; }
static void pick_look(item *it) { cfg.look = cfg.look == it->min ? 0 : it->min; feat_apply_look(); menu_toast(cfg.look ? look_get(cfg.look)->name : tr("Look off"), 450); }
static void pick_lut(item *it) { feat_lut_select(cfg.lut == it->min ? 0 : it->min); menu_toast(cfg.lut ? lut_name[cfg.lut - 1] : (it->min ? tr("Could not load LUT") : tr("LUT off")), 450); }
static void look_side(const page *p, int sel, int x, int y, int w, int h) { preview_look = p->items[sel].min; curve_panel(p, sel, x, y, w, h); preview_look = -1; }
static page pg_lut_browser = {"Live LUT library", IC_LAYERS, lut_index, 1, 0, 0};
static void look_off(item *it) { (void)it; cfg.look = 0; feat_apply_look(); menu_toast(tr("Look off"), 450); }
static void lut_off(item *it) { (void)it; feat_lut_select(0); menu_toast(tr("LUT off"), 450); }
static const char *inf_count(item *it) { static char b[12]; fmt_int(b, it->max); return b; }

static void browsers_init(void)
{
    int n = 0;
    look_index[0] = (item){"No look", IT_ACTION, 0, IC_RADIO_BUTTON_UNCHECKED, 0,0,0, 0,0,0,0, look_off, 0, "Camera curves and colour", 0};
    for (int g = 0; g < N_LOOK_GROUPS; g++) {
        int first = n;
        for (int i = 0; i < PORT_BUILTIN_LOOKS; i++) if (looks[i].group == g)
            look_items[n++] = (item){looks[i].name, IT_ACTION, 0, looks[i].mono ? IC_FILTER_B_AND_W : IC_FILTER_VINTAGE, 0,0,0, i + 1,0,0,0, pick_look, 0, looks[i].desc, inf_look_on};
        look_pages[g] = (page){look_groups[g], IC_FILTER_VINTAGE, look_items + first, n - first, look_side, 0};
        look_index[g + 1] = (item){look_groups[g], IT_SUB, 0, IC_FOLDER, 0,0,0, 0, n - first,0,0, 0, &look_pages[g], "Tone curve and colour response, set SET to switch on or off", inf_count};
    }
    {
        int first = n, k = N_LOOK_GROUPS + 1;
        for (int i = 0; i < n_user_looks; i++) {
            const look *L = look_get(n_looks + 1 + i);
            look_items[n++] = (item){L->name, IT_ACTION, 0, IC_STAR, 0,0,0, n_looks + 1 + i,0,0,0, pick_look, 0, L->desc, inf_look_on};
        }
        if (n > first) {
            look_pages[N_LOOK_GROUPS] = (page){"My looks", IC_STAR, look_items + first, n - first, look_side, 0};
            look_index[k++] = (item){"My looks", IT_SUB, 0, IC_STAR, 0,0,0, 0, n - first,0,0, 0, &look_pages[N_LOOK_GROUPS], "LOOKnn.GXL files from the card", inf_count};
        }
        pg_look_browser = (page){"Look library", IC_FILTER_VINTAGE, look_index, k, curve_panel, 0};
    }
    n = 0; n_lut_index = 0;
    lut_index[n_lut_index++] = (item){"No LUT", IT_ACTION, 0, IC_RADIO_BUTTON_UNCHECKED, 0,0,0, 0,0,0,0, lut_off, 0, "Switch the 3D LUT stage off", 0};
    for (int gi = 0; gi < N_LUT_GROUPS; gi++) {
        int g = gi == 0 ? LUT_GROUP_CARD : gi <= LUT_GROUP_CARD ? gi - 1 : gi;
        int first = n;
        for (int i = 0; i < n_luts; i++) if (lut_group[i] == g)
            lut_items[n++] = (item){lut_name[i], IT_ACTION, 0, g == 1 ? IC_GRADIENT : IC_LAYERS, 0,0,0, i + 1,0,0,0, pick_lut, 0, "SET loads it into the camera's 9x9x9 colour table", inf_lut_on};
        if (n == first) continue;
        const char *gname = g == LUT_GROUP_CARD ? "Custom" : LUT_GROUP[g];
        lut_pages[g] = (page){gname, IC_LAYERS, lut_items + first, n - first, 0, 0};
        lut_index[n_lut_index++] = (item){gname, IT_SUB, 0, IC_FOLDER, 0,0,0, 0, n - first,0,0, 0, &lut_pages[g], "Applied live to the viewfinder, photos and video", inf_count};
    }
    pg_lut_browser.n = n_lut_index;
}

int g100d_test_browser_capacity(void)
{
    const int saved_users = n_user_looks, saved_luts = n_luts;
    u8 saved_groups[MAXLUT];
    for (int i = 0; i < MAXLUT; ++i) {
        saved_groups[i] = lut_group[i];
        lut_group[i] = LUT_GROUP_CARD;
    }
    n_user_looks = MAX_USER_LOOKS;
    n_luts = MAXLUT;
    browsers_init();

    int builtins = 0;
    int ok = n_looks == PORT_BUILTIN_LOOKS;
    for (int group = 0; group < N_LOOK_GROUPS; ++group) {
        const page *p = &look_pages[group];
        int row = 0;
        for (int i = 0; i < n_looks; ++i) {
            if (looks[i].group != group) continue;
            if (row >= p->n || p->items[row].min != i + 1) ok = 0;
            ++row;
        }
        if (row != p->n) ok = 0;
        builtins += row;
    }
    const page *custom = &look_pages[N_LOOK_GROUPS];
    ok &= builtins == PORT_BUILTIN_LOOKS && custom->n == MAX_USER_LOOKS;
    for (int i = 0; i < custom->n; ++i)
        if (custom->items[i].min != PORT_BUILTIN_LOOKS + i + 1) ok = 0;
    const page *luts = &lut_pages[LUT_GROUP_CARD];
    ok &= luts->n == MAXLUT;
    for (int i = 0; i < luts->n; ++i)
        if (luts->items[i].min != i + 1) ok = 0;

    n_user_looks = saved_users;
    n_luts = saved_luts;
    for (int i = 0; i < MAXLUT; ++i) lut_group[i] = saved_groups[i];
    browsers_init();
    return ok;
}
#else
static const page pg_look_browser = {"Look library", IC_FILTER_VINTAGE, 0, 0, 0, 0};
static const page pg_lut_browser  = {"Live LUT library", IC_LAYERS, 0, 0, 0, 0};
static void browsers_init(void) {}
#endif

static item it_tone[] = {
 {"Contrast", IT_INT, 0, IC_CONTRAST, &cfg.t_contrast, 0,0, -50,50,5,0, look_changed, 0, "S-curve around middle grey", 0},
 {"Shadows", IT_INT, 0, IC_BRIGHTNESS_6, &cfg.t_shadows, 0,0, -50,50,5,0, look_changed, 0, "Open or deepen the dark tones", 0},
 {"Highlights", IT_INT, 0, IC_WB_SUNNY, &cfg.t_highlights, 0,0, -50,50,5,0, look_changed, 0, "Brighten or hold back the bright tones", 0},
 {"Midtones", IT_INT, 0, IC_EXPOSURE, &cfg.t_mid, 0,0, -50,50,5,0, look_changed, 0, "Overall brightness without moving black or white", 0},
 {"Black level", IT_INT, 0, IC_GRADIENT, &cfg.t_black, 0,0, 0,30,1,"%", look_changed, 0, "Raise the darkest output (matte look, video pedestal)", 0},
 {"White level", IT_INT, 0, IC_GRADIENT, &cfg.t_white, 0,0, 0,30,1,"%", look_changed, 0, "Lower the brightest output", 0},
};
static const page pg_tone = {"Tone tuner", IC_SHOW_CHART, it_tone, N(it_tone), curve_panel, 0};

static const u32 BANDCOL[8] = {
    RGB(232,52,52), RGB(240,140,60), RGB(240,212,60), RGB(80,190,80),
    RGB(60,200,200), RGB(70,110,235), RGB(150,90,230), RGB(225,70,190)
};
static void mixer_panel(const page *p, int sel, int x, int y, int w, int h)
{
    (void)p; (void)h; const int *ms = &cfg.cm_s0, *mh = &cfg.cm_h0;
    g_text(&F_BOLD, x + 16, y + 12, "Colour mixer", T.text);
    for (int i = 0; i < 8; i++) {
        int yy = y + 46 + i * 26, bw = (w - 60) * (100 + ms[i]) / 200; if (bw < 2) bw = 2;
        g_rrect(x + 16, yy + 3, 16, 16, 8, BANDCOL[i]);
        g_rrect(x + 42, yy + 7, w - 60, 8, 4, RGB(20,20,24));
        g_rrect(x + 42, yy + 7, bw, 8, 4, (sel % 8) == i ? T.accent : BANDCOL[i]);
        g_fill(x + 42 + (w - 60) / 2, yy + 4, 1, 14, T.dim);
        if (mh[i]) {
            char b[8]; b[0] = 0; if (mh[i] > 0) s_cat(b, "+"); fmt_int(b + (mh[i] > 0), mh[i]);
            g_text_r(&F_SMALL, x + w - 6, yy - 1, b, T.dim);
        }
    }
    g_text(&F_SMALL, x + 16, y + 262, "bar = saturation, number = hue", T.dim);
}
#define MIX(i, f, lbl, help) {lbl, IT_INT, 0, IC_PALETTE, &cfg.f, 0,0, -100,100,5,"%", look_changed, 0, help, 0}
#define HUE(i, f, lbl) {lbl, IT_INT, 0, IC_TUNE, &cfg.f, 0,0, -24,24,1,0, look_changed, 0, "Rotates this colour band", 0}
static item it_mixh[] = {
    HUE(0, cm_h0, "Reds"), HUE(1, cm_h1, "Oranges / skin"), HUE(2, cm_h2, "Yellows"), HUE(3, cm_h3, "Greens"),
    HUE(4, cm_h4, "Cyans"), HUE(5, cm_h5, "Blues"), HUE(6, cm_h6, "Violets"), HUE(7, cm_h7, "Magentas")
};
static const page pg_mixh = {"Hue per colour", IC_TUNE, it_mixh, N(it_mixh), mixer_panel, 0};
static item it_mix[] = {
    MIX(0, cm_s0, "Reds", "Saturation of this colour band only"),
    MIX(1, cm_s1, "Oranges / skin", "Skin tones live here"),
    MIX(2, cm_s2, "Yellows", 0),
    MIX(3, cm_s3, "Greens", "Foliage"),
    MIX(4, cm_s4, "Cyans", 0),
    MIX(5, cm_s5, "Blues", "Skies"),
    MIX(6, cm_s6, "Violets", 0),
    MIX(7, cm_s7, "Magentas", 0),
    {"Hue per colour", IT_SUB, 0, IC_TUNE, 0, 0,0, 0,0,0,0, 0, &pg_mixh, "Shift each band towards its neighbours", 0}
};
static const page pg_mix = {"Colour mixer", IC_PALETTE, it_mix, N(it_mix), mixer_panel, 0};

static void engine_changed(item *it) { (void)it; feat_apply_look(); }
static void variant_changed(item *it) { (void)it; int n = feat_film_nvar(cfg.look); if (cfg.film_var > n) cfg.film_var = n; feat_apply_look(); menu_toast(feat_status(), 500); }
static const char *inf_variant(item *it)
{
    (void)it; static char b[40];
    if (!feat_film_is_lut(cfg.look)) return tr("No film variants");
    if (!feat_film_nvar(cfg.look)) return tr("Only one scan");
    b[0] = 0; s_cat(b, cfg.film_var ? feat_film_var_name(cfg.look, cfg.film_var) : tr("Canonical")); return b;
}

static const char *const GRAINS[] = {"Film default", "Off", "Low", "Standard", "High"};
static void grain_changed(item *it)
{
    (void)it;
    feat_grain_changed();
    menu_toast(tr(GRAINS[cfg.grain]), 500);
}
static item it_looks[] = {
 {"Looks", IT_HEADER, 0, -1, 0,0,0,0,0,0,0,0,0,0,0},
 {"Look", IT_SUB, 0, IC_FILTER_VINTAGE, 0, 0,0, 0,0,0,0, 0, &pg_look_browser, "Film stocks (3D LUT films), cinema and camera looks", inf_cur_look},
 {"Live LUT", IT_SUB, 0, IC_LAYERS, 0, 0,0, 0,0,0,0, 0, &pg_lut_browser, "3D LUT in the camera's own colour stage: film stocks, false colour", inf_cur_lut},
 {"Strength", IT_INT, 0, IC_TUNE, &cfg.look_strength, 0,0, 0,100,10,"%", look_changed, 0, "Film: blends its 3D LUT toward neutral (0) / full film (100)", 0},
 {"Film variant", IT_INT, 0, IC_LAYERS, &cfg.film_var, 0,0, 0,4,1,0, variant_changed, 0, "Other scans of the same stock in the film LUT collection", inf_variant},
 {"Film WB", IT_TOGGLE, 0, IC_WB_SUNNY, &film_wb_on, 0,0, 0,0,0,0, engine_changed, 0, "Apply each film's characteristic white balance shift before the LUT", 0},
 {"WB warmth", IT_INT, 0, IC_THERMOSTAT, &wb_shift_ab, 0,0, -12,12,1,0, engine_changed, 0, "Amber (+) or blue (-) white balance shift before the film LUT", 0},
 {"WB tint", IT_INT, 0, IC_TUNE, &wb_shift_gm, 0,0, -12,12,1,0, engine_changed, 0, "Green (+) or magenta (-) white balance shift before the film LUT", 0},
 {"Tone tuner", IT_SUB, FL_NEW, IC_SHOW_CHART, 0, 0,0, 0,0,0,0, 0, &pg_tone, "Contrast, shadows, highlights and levels on any style", 0},
 {"Colour mixer", IT_SUB, FL_NEW, IC_PALETTE, 0, 0,0, 0,0,0,0, 0, &pg_mix, "Saturation and hue for eight colour bands", 0},
 {"Grain and texture", IT_HEADER, 0, -1, 0,0,0,0,0,0,0,0,0,0,0},
 {"Grain (photos)", IT_CHOICE, FL_EXP, IC_TEXTURE, &cfg.grain, GRAINS, N(GRAINS), 0,0,0,0, grain_changed, 0, "JPEG only. After startup, load a film or adjust grain to activate.", 0},
};

#if 0
static const char *const FHDBR[] = {"Stock (20-28M)", "50 Mbps", "100 Mbps", "200M ALL-I (MP4)"};
static const char *const BR4K[]  = {"Stock (100M)", "125 Mbps", "150 Mbps", "200 Mbps"};
#endif
static void g100d_rec_limit_changed(item *it)
{
    (void)it;
    if (p_recording()) { cfg.rec_limit_off ^= 1; menu_toast(tr("Stop recording first"), 1600); return; }
    int n = g100d_set_rec_limit_off(cfg.rec_limit_off);
    if (n == 4) {
        menu_toast(cfg.rec_limit_off ? tr("10m / 29:59 limit removed (RAM)") : tr("Recording limit restored"), 1800);
    } else {
        cfg.rec_limit_off = 0;
        menu_toast(tr("Limit patch site mismatch"), 1800);
    }
}
static void g100d_sscan_changed(item *it)
{
    (void)it;
    if (p_recording()) {
        edit_scan = cfg.sscan;
        menu_toast(tr("Stop recording first"), 1600);
        return;
    }
    if (!g100d_set_sscan(edit_scan, (u32)cfg.sscan_hz)) {
        edit_scan = cfg.sscan;
        menu_toast(tr("Synchro Scan hook mismatch"), 1800);
        return;
    }
    cfg.sscan = edit_scan;
    menu_toast(cfg.sscan ? tr("Synchro Scan active (RAM)") : tr("Synchro Scan off"), 1500);
}
static void g100d_sscan_hz_changed(item *it)
{
    (void)it;
    if (!cfg.sscan && p_recording()) {
        edit_hz = cfg.sscan_hz;
        menu_toast(tr("Stop recording first"), 1600);
        return;
    }
    if (cfg.sscan && !g100d_tune_sscan((u32)edit_hz)) {
        edit_hz = cfg.sscan_hz;
        menu_toast(tr("Synchro Scan hook mismatch"), 1800);
        return;
    }
    cfg.sscan_hz = edit_hz;
}
static const char *inf_g100d_sshz(item *it)
{
    (void)it;
    static char b[20];
    int v = cfg.sscan_hz >= 2400 ? cfg.sscan_hz : 5000;
    b[0] = 0;
    char *p = b + fmt_int(b, v / 100);
    *p++ = '.';
    *p++ = (char)('0' + (v / 10) % 10);
    *p++ = (char)('0' + v % 10);
    *p = 0;
    s_cat(p, " Hz");
    return b;
}
static const char *const OG_MODES[] = { "Off", "4:3 OpenGate" };
static void g100d_og_changed(item *it)
{
    (void)it;
    if (p_recording()) { cfg.open_gate = og_applied; menu_toast(tr("Stop recording first"), 1600); return; }
    if (cfg.open_gate && g100d_is_4kphoto()) {
        cfg.open_gate = og_applied;
        menu_toast(tr("Open gate off: 4K Photo selected (shares the sensor window)"), 2000);
        return;
    }
    if (cfg.open_gate && !g100d_rec_fmt_is_mp4()) {
        cfg.open_gate = og_applied;
        menu_toast(tr("Open gate requires MP4 format"), 1800);
        return;
    }
    if (cfg.open_gate && cfg.br4k == 3) {
        cfg.open_gate = og_applied;
        menu_toast(tr("4K 200M needs Open Gate off"), 1600);
        return;
    }
    if (!g100d_set_opengate(cfg.open_gate)) {
        cfg.open_gate = og_applied;
        menu_toast(tr("Open Gate patch site mismatch"), 1800);
        return;
    }
    og_applied = cfg.open_gate;
    menu_toast(cfg.open_gate ? tr("Open Gate active (toggle playback to reload)") : tr("4K stock mode restored"), 2000);
}

static item it_video[] = {
 {"Remove 10m / 29:59 limit", IT_TOGGLE, FL_NEW, IC_TIMER, &cfg.rec_limit_off, 0,0, 0,0,0,0, g100d_rec_limit_changed, 0, "Removes 4K 10-min and FHD 29:59 recording limits in RAM (shows full SD card limit); reverts on battery pull", 0},
 {"Open gate", IT_CHOICE, FL_EXP, IC_ASPECT_RATIO, &cfg.open_gate, OG_MODES, N(OG_MODES), 0,0,0,0, g100d_og_changed, 0, "4K 24p/25p/30p -> oversampled 4:3 Open Gate (3968x2976 -> 3328x2496 MP4 AAC); toggle playback once after switching", 0},
 {"Synchro Scan", IT_HEADER, 0, -1, 0,0,0,0,0,0,0,0,0,0,0},
 {"Synchro Scan (0.1Hz)", IT_TOGGLE, FL_NEW, IC_SHUTTER_SPEED, &edit_scan, 0,0, 0,0,0,0, g100d_sscan_changed, 0, "Fine 0.1 Hz shutter frequency in video M/S mode to remove LED screen / light flicker", 0},
 {"Frequency", IT_INT, FL_NEW, IC_TUNE, &edit_hz, 0,0, 2400,100000,10,0, g100d_sscan_hz_changed, 0, "0.1 Hz steps. Enable Synchro Scan to preview with DISP.", inf_g100d_sshz},
};

static const char *const GUIDES[] = {"Off", "2.39:1", "2:1", "1.85:1", "16:9", "4:3", "1:1", "4:5", "9:16"};
static const char *const DIM[] = {"Off", "20%", "40%", "60%", "80%", "Black"};
static const char *const SAFE[] = {"Off", "90% (action)", "80% (title)"};
static item it_over[] = {
 {"Frame guide", IT_CHOICE, FL_NEW, IC_CROP_FREE, &cfg.guides, GUIDES, N(GUIDES), 0,0,0,0, 0, 0, "Cinema and social-format frame lines over live view", 0},
 {"Outside the frame", IT_CHOICE, FL_NEW, IC_VIGNETTE, &cfg.guide_dim, DIM, N(DIM), 0,0,0,0, 0, 0, "Darkens the area the frame guide crops away", 0},
 {"Safe area", IT_CHOICE, FL_NEW, IC_CROP_FREE, &cfg.safe, SAFE, N(SAFE), 0,0,0,0, 0, 0, "Broadcast safe-area frame inside the picture", 0},
};

static const char *const THEMES[] = {"Lumix yellow", "Leica red", "Teal", "Mono"};
static const char *const COMBO[] = {"Hold MENU", "Hold DISP.", "Hold Fn1"};
static const char *const SPLASH[] = {"Off", "Screen"};
static const char *lang_choices[4];
static void lang_changed(item *it) { (void)it; i18n_tick(); pages_lang_names(); }
void pages_lang_names(void) {
    int nl = i18n_nlangs();
    if (nl > 4) nl = 4;
    for (int i = 0; i < nl; i++) lang_choices[i] = i18n_lang_name(i);
}
static item it_disp[] = {
 {"Accent colour", IT_CHOICE, 0, IC_PALETTE, &cfg.theme, THEMES, N(THEMES), 0,0,0,0, theme_changed, 0, 0, 0},
 {"Open NOVA with", IT_CHOICE, 0, IC_SETTINGS, &cfg.open_combo, COMBO, N(COMBO), 0,0,0,0, 0, 0, "A short press keeps its normal camera function", 0},
 {"Status chip in live view", IT_TOGGLE, 0, IC_VISIBILITY, &cfg.hud, 0,0, 0,0,0,0, 0, 0, "Shows the active look while shooting", 0},
 {"Start-up indicator", IT_CHOICE, 0, IC_AUTO_AWESOME, &cfg.splash, SPLASH, N(SPLASH), 0,0,0,0, 0, 0, "Shows NOVA ready chip at start-up, then disappears automatically", 0},
 {"Touch control", IT_TOGGLE, 0, IC_TOUCH_APP, &menu_touch_on, 0,0, 0,0,0,0, 0, 0, "On by default: tap any row, drag to scroll, swipe from the left edge to go back", 0},
};

static item it_tools[] = {
 {"NOVA settings", IT_INFO, FL_LIVE, IC_SAVE, 0, 0,0, 0,0,0,0, 0, 0, "Saved automatically to NOVA.CFG on the card and read at start-up", inf_cfg},
 {"Reset NOVA settings", IT_ACTION, FL_DANGER, IC_RESTART_ALT, 0, 0,0, 0,0,0,0, act_reset, 0, "Save defaults to the card after closing NOVA", 0},
};

static const char *inf_model(item *it) { (void)it; return "DC-G100D"; }
static const char *inf_fw(item *it) { (void)it; return "V1.5"; }
static const char *inf_ver(item *it) { (void)it; return NOVA_VERSION; }
static const char *inf_port(item *it) { (void)it; return "SodaPromise"; }
static const char *inf_author(item *it) { (void)it; return "frxncyyy"; }
static const char *inf_shots(item *it) { (void)it; static char b[16]; fmt_int(b, (int)g100d_shutter_count()); return b; }
static const char *inf_pwrs(item *it)  { (void)it; static char b[16]; fmt_int(b, (int)g100d_power_count()); return b; }
#define ABOUT_ROW(label, icon, fn) { label, IT_INFO, 0, icon, 0,0,0,0,0,0,0,0,0,0,fn }
static item it_about[] = {
    ABOUT_ROW("NOVA version", IC_AUTO_AWESOME, inf_ver),
    ABOUT_ROW("Camera model", IC_MEMORY, inf_model),
    ABOUT_ROW("Firmware", IC_MEMORY, inf_fw),
    ABOUT_ROW("Shutter count", IC_PHOTO_CAMERA, inf_shots),
    ABOUT_ROW("Power count", IC_POWER_SETTINGS_NEW, inf_pwrs),
    ABOUT_ROW("Port by", IC_CHECK_CIRCLE, inf_port),
    ABOUT_ROW("Based on NOVA by", IC_CHECK_CIRCLE, inf_author),
};
#undef ABOUT_ROW

static const page pg_looks = {"Looks", IC_PALETTE, it_looks, N(it_looks), curve_panel, 0};
static const page pg_video = {"Video", IC_VIDEOCAM, it_video, N(it_video), 0, 0};
static const page pg_over  = {"Overlays", IC_GRID_ON, it_over, N(it_over), 0, 0};
static const page pg_disp  = {"Interface", IC_MONITOR, it_disp, N(it_disp), 0, 0};
static const page pg_tools = {"Tools", IC_BUILD, it_tools, N(it_tools), 0, 0};
static const page pg_about = {"About", IC_INFO, it_about, N(it_about), 0, 0};
static const page *const TABS[] = {&pg_looks, &pg_video, &pg_over, &pg_disp, &pg_tools, &pg_about};

int g100d_page_can_peek(const page *p, const item *it)
{
    if (it->changed == g100d_sscan_hz_changed) return cfg.sscan != 0;
    if (p == &pg_looks) return it->changed == look_changed ||
        it->changed == engine_changed || it->changed == variant_changed;
    return it->type == IT_INT && (p == &pg_tone || p == &pg_mix || p == &pg_mixh);
}

static void theme_changed(item *it)
{
    (void)it;
    static const u32 acc[] = { RGB(255,196,0), RGB(226,36,44), RGB(40,200,190), RGB(236,236,240) };
    static const u32 acct[] = { RGB(20,16,0), RGB(255,255,255), RGB(0,24,22), RGB(16,16,18) };
    T.accent = acc[cfg.theme & 3]; T.accent_text = acct[cfg.theme & 3];
    T.bg = (T.bg & 0xffffff) | ((u32)(cfg.opacity * 255 / 100) << 24);
}

void pages_luts_changed(void) { browsers_init(); }

void pages_init(void)
{
    sync_video_controls();
    pages_lang_names();
    browsers_init();
    theme_changed(0);
    menu_init(TABS, N(TABS));
}