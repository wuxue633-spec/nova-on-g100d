"""Build-local adaptations of NOVA menu.c and ui.c."""
from pathlib import Path
import re
from asset_pack import pack_assets


def edit(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Check upstream NOVA UI near {old[:80]!r}")
    return source.replace(old, new, 1)


def generate(upstream, output):
    upstream, output = Path(upstream), Path(output)
    pack_assets(upstream / "assets.c", output / "assets.c")
    looks = (upstream / "looks.c").read_text(encoding="utf8")
    counts = re.findall(r"(?m)^const int n_looks\s*=\s*(\d+)\s*;", looks)
    if len(counts) != 1 or not 0 < int(counts[0]) <= 140:
        raise ValueError("Check the upstream built-in look count and browser capacity")
    (output / "look_capacity.h").write_text(
        f"#define PORT_BUILTIN_LOOKS {int(counts[0])}\n", encoding="ascii")

    menu = (upstream / "menu.c").read_text(encoding="utf8")
    changes = [
        ('static int sh_list[160], sh_n, sh_group, sh_target, sh_group_at[SH_COUNT], sh_nudge, sh_loading; static u32 sh_load_t0;',
         '''extern int feat_fav(int f); extern void feat_fav_toggle(int f); extern int feat_fav_count(void);
#define SH_FAV   SH_COUNT
#define SH_TOTAL (SH_COUNT + 1)
static const char *shelf_label(int g)
{
    switch (g) {
    case SH_FAV: return tr("SB_FAV");
    case SH_COLOUR: return tr("SB_COL");
    case SH_SLIDE: return tr("SB_SLD");
    case SH_BW: return tr("SB_BW");
    case SH_CINE: return tr("SB_CIN");
    case SH_LUMIX: return tr("SB_LMX");
    case SH_CREATIVE: return tr("SB_CRT");
    case SH_CARD: return tr("SB_CRD");
    default: return shelf_names[g];
    }
}
static const int SB_ORDER[] = { SH_FAV, SH_COLOUR, SH_SLIDE, SH_BW, SH_CINE, SH_LUMIX, SH_CREATIVE, SH_CARD };
static int sh_list[160], sh_n, sh_group, sh_target, sh_group_at[SH_TOTAL], sh_nudge, sh_loading; static u32 sh_load_t0;
static spring sb_y, sh_spin, sh_pop, fav_pop; static int sb_y_init;
static int shelf_visible(int g);
static int sb_target_y(int *bh_out)
{
    int vis[8], nv = 0, n_ord = (int)(sizeof(SB_ORDER) / sizeof(SB_ORDER[0]));
    for (int i = 0; i < n_ord; i++) if (shelf_visible(SB_ORDER[i])) vis[nv++] = SB_ORDER[i];
    int bh = nv >= 8 ? 38 : 44, gap = nv >= 8 ? 5 : 6, sy0 = 68;
    if (bh_out) *bh_out = bh;
    for (int k = 0; k < nv; k++) if (vis[k] == sh_group) return sy0 + k * (bh + gap);
    return sy0;
}'''),
        ('for (int g = 0; g < SH_COUNT; g++) sh_group_at[g] = -1;',
         'for (int g = 0; g < SH_TOTAL; g++) sh_group_at[g] = -1;'),
        ('if (g == SH_RECENT) { for (int i = 0; i < nrecent; i++) { if (recent[i] == want) at = sh_n; sh_list[sh_n++] = recent[i]; } return at; }',
         '''if (g == SH_RECENT) { for (int i = 0; i < nrecent; i++) { if (recent[i] == want) at = sh_n; sh_list[sh_n++] = recent[i]; } return at; }
    if (g == SH_FAV) { for (int f = 1; f <= look_count() && sh_n < 160; f++) if (feat_fav(f)) { if (f == want) at = sh_n; sh_list[sh_n++] = f; } return at; }'''),
        ('static int shelf_visible(int g) { if (g == SH_RECENT) return nrecent > 0; if (g == SH_CARD) return look_count() > n_looks; return 1; }',
         'static int shelf_visible(int g) { if (g == SH_RECENT) return 0; if (g == SH_FAV) return 1; if (g == SH_CARD) return look_count() > n_looks; return 1; }'),
        ('''static void shelf_switch(int dir)
{
    int g = sh_group, guard = 0; sh_group_at[g] = sh_target;
    do { g = (g + dir + SH_COUNT) % SH_COUNT; } while (!shelf_visible(g) && ++guard < SH_COUNT);
    int cur = cfg.look; int at = shelf_fill(g, cur);
    sh_target = sh_group_at[g] >= 0 && sh_group_at[g] < sh_n ? sh_group_at[g] : at;
    sh_pos.x = sh_target << 16; sh_pos.v = 0; sh_drop.x = Q16(1); sh_drop.v = 0; sh_drop_dir = dir;
}''',
         '''static void shelf_select_group(int g)
{
    ui_toast_show("", 0, now);
    sh_group_at[sh_group] = sh_target;
    int cur = cfg.look; int at = shelf_fill(g, cur);
    sh_target = (sh_n && sh_group_at[g] >= 0 && sh_group_at[g] < sh_n) ? sh_group_at[g] : at;
    sh_pos.x = sh_target << 16; sh_pos.v = 0; sh_drop.x = 0; sh_drop.v = 0;
    sh_spin.x = -Q16(1) / 18; sh_spin.v = 0;
}
static void shelf_switch(int dir)
{
    int idx = 0, n = (int)(sizeof(SB_ORDER) / sizeof(SB_ORDER[0]));
    for (int i = 0; i < n; i++) if (SB_ORDER[i] == sh_group) { idx = i; break; }
    for (int step = 0; step < n; step++) {
        idx = (idx + dir + n) % n;
        if (shelf_visible(SB_ORDER[idx])) { shelf_select_group(SB_ORDER[idx]); return; }
    }
}
static void shelf_fav_toggle(void)
{
    if (!sh_n) return;
    int f = sh_list[clampi(sh_target, 0, sh_n - 1)];
    if (f <= 0) return;
    feat_fav_toggle(f);
    fav_pop.x = (feat_fav(f) ? 352 : 210) << 16; fav_pop.v = 0;
    menu_toast(feat_fav(f) ? tr("Added to favourites") : tr("Removed from favourites"), 450);
    if (sh_group == SH_FAV) {
        shelf_fill(SH_FAV, f);
        if (sh_target >= sh_n) sh_target = sh_n ? sh_n - 1 : 0;
        sh_pos.x = sh_target << 16; sh_pos.v = 0;
    }
}'''),
        ('case T_SHTAB: if (i != sh_group && shelf_visible(i)) { int g = 0; while (sh_group != i && g++ < SH_COUNT) shelf_switch(i > sh_group ? 1 : -1); } break;',
         'case T_SHTAB: if (i != sh_group && shelf_visible(i)) shelf_select_group(i); break;'),
        ('case T_CAN: if (!sh_loading) { int d = i - 8; if (!d) shelf_load(); else sh_target = clampi(sh_target + d, 0, sh_n - 1); } break;',
         'case T_CAN: if (!sh_loading) { if (i == 20) shelf_fav_toggle(); else { int d = i - 8; if (!d) shelf_load(); else shelf_step(d); } } break;'),
        ('''    if (k & K_MENU) shelf_load();
    if (k & (K_PLAY | K_AFAE)) { if (sh_n) { dt_film = sh_list[sh_target]; push(SC_DETAIL, -1, 0); } }''',
         '''    if (k & K_MENU) shelf_load();
    if (k & (K_PLAY | K_FN1 | K_AFAE)) shelf_fav_toggle();'''),
        ('''static void draw_shelf(void)
{
    can_stage(FLOOR_Y, 150); status_slim("Film", 0);
    if (sh_loading) { draw_loading(); return; }
    draw_static(255);
    draw_canisters(0, 256, 0, 0);
    draw_info();
    /* touch pass: the stage zones (side canisters step, the centre one loads), the name block opens the detail */
    { static const int zx[6] = { 0, 140, 300, 420, 580, 720 }; int top = TABS_Y + 36;
      for (int z = 0; z < 5; z++) ui_hit(zx[z], top, zx[z + 1] - zx[z], FLOOR_Y + 30 - top, HT(T_CAN, 8 + z - 2), HK_NOPRESS);
      ui_hit(0, BRAND_Y - 24, SCR_W, (touch_mode ? SCR_H - 4 : HINTS_Y - 6) - (BRAND_Y - 24), HT(T_INFO, 0), HK_NOPRESS); }
    if (pressed_id() == HT(T_INFO, 0)) ui_press_fill(24, BRAND_Y - 24, SCR_W - 48, CHIPS_Y + 34 - (BRAND_Y - 24), 18);
    int f = sh_n ? sh_list[sh_target] : 0;
    if (!touch_mode) { hint h[] = { { "<>", "Film", K_RIGHT }, { "^v", "Shelf", K_DOWN }, { "SET", f && f == cfg.look ? "Unload" : "Load", K_MENU }, { "PLAY", "Details", K_PLAY }, { "Fn2", "Back", K_FN2 }, { "DISP", "Try live", K_DISP } }; ui_hints(h, 6); }
    else { g_textb(&F_XS, 24, SCR_H - 12, "SWIPE: FILMS  ·  UP / DOWN: SHELVES", ui_gray(70), 24);
      int pid = pressed_id(); ui_button(SCR_W - 148, SCR_H - 52, 136, 44, "Try live", 0, 0, pid == HT(T_PEEK, 3));   /* the shelf's peek (DISP): films load live */
      ui_hit(SCR_W - 160, SCR_H - 84, 160, 84, HT(T_PEEK, 3), 0); }
}''',
         '''static void draw_star5(int cx, int cy, int sc8, u32 col)
{
    static const signed char ox[5] = { 0, 13, 8, -8, -13 };
    static const signed char oy[5] = { -13, -4, 11, 11, -4 };
    static const signed char ix[5] = { 4, 5, 0, -5, -4 };
    static const signed char iy[5] = { -4, 2, 6, 2, -4 };
    for (int k = 0; k < 5; k++) {
        int pk = (k + 4) % 5;
        int q[8] = {
            cx * 256, cy * 256,
            cx * 256 + ix[pk] * sc8, cy * 256 + iy[pk] * sc8,
            cx * 256 + ox[k] * sc8,  cy * 256 + oy[k] * sc8,
            cx * 256 + ix[k] * sc8,  cy * 256 + iy[k] * sc8
        };
        g_convex(q, 4, col);
    }
}
static void draw_shelf(void)
{
    const int cx = 418, floor_y = 294;
    g_clear(C_BG);
    status_slim("Film", 0);

    int vis[8], nv = 0;
    int n_ord = (int)(sizeof(SB_ORDER) / sizeof(SB_ORDER[0]));
    for (int i = 0; i < n_ord; i++) if (shelf_visible(SB_ORDER[i])) vis[nv++] = SB_ORDER[i];
    int bh = nv >= 8 ? 38 : 44, gap = nv >= 8 ? 5 : 6;
    int sy0 = 68;
    int pill_y = sb_y_init ? (sb_y.x >> 16) : sb_target_y(0);
    for (int k = 0; k < nv; k++) {
        int g = vis[k], py = sy0 + k * (bh + gap);
        g_rrect(18, py, 94, bh, 10, C_CARD);
        g_rframe(18, py, 94, bh, 10, 1, C_LINE);
        ui_hit(10, py - 2, 110, bh + 4, HT(T_SHTAB, g), 0);
    }
    g_rrect(18, pill_y, 94, bh, 10, C_ACCENT);
    for (int k = 0; k < nv; k++) {
        int g = vis[k], py = sy0 + k * (bh + gap), act = (g == sh_group);
        int lit = ABS(pill_y - py) < bh / 2;
        g_textb_cfit(&F_MDB, 65, py + bh / 2 + 6, shelf_label(g), lit ? ui_gray(14) : C_TEXT, 0, 82);
        if (act && sh_n > 0) {
            char cnt[16], t[8]; cnt[0] = 0;
            fmt_int(t, sh_target + 1); s_cat(cnt, t); s_cat(cnt, "/");
            fmt_int(t, sh_n); s_cat(cnt, t);
            g_textb(&F_XS, 122, py + bh / 2 + 5, cnt, C_TEXT2, 0);
        }
    }

    int f = sh_n ? sh_list[clampi(sh_target, 0, sh_n - 1)] : 0;
    if (sh_n == 0) {
        g_textb_c(&F_MD, cx, 240, tr("No favourites yet"), C_TEXT2, 0);
    } else {
        can_pose p;
        p.cx8 = cx * 256;
        p.floor_y = floor_y;
        p.scale = clampi(sh_pop.x >> 16, 210, 268);
        p.rot = sh_spin.x;
        p.light = 256;
        p.reflect = 64;
        p.fast = ABS(sh_spin.v) > 25000;
        p.leader = 360;
        int cw = can_width(p.scale);
        can_shadow(cx, floor_y, cw * 6 / 10, 8, 150);
        can_draw(f, &p);

        if (f > 0 && f == cfg.look) {
            int tw = g_textb_w(&F_XS, "IN CAMERA", 24);
            g_rrect(cx - tw / 2 - 10, 74, tw + 20, 20, 10, C_ACCENT);
            g_textb_c(&F_XS, cx, 88, "IN CAMERA", ui_gray(14), 24);
        }

        g_textb_cfit(&F_XL, cx, 356, f ? film_name(f) : "STD", C_TEXT, 0, 440);
        g_textb_cfit(&F_SM, cx, 386, film_desc(f), C_TEXT2, 0, 440);

        ui_hit(130, 68, 185, 250, HT(T_CAN, 7), HK_NOPRESS);
        ui_hit(315, 68, 205, 250, HT(T_CAN, 8), HK_NOPRESS);
        ui_hit(520, 68, 96, 250, HT(T_CAN, 9), HK_NOPRESS);
        ui_hit(180, 324, 430, 76, HT(T_INFO, 0), HK_NOPRESS);

        if (f > 0) {
            int fav = feat_fav(f), pid = pressed_id() == HT(T_CAN, 20);
            int bx = 626, by = 314, bw = 74, bh2 = 76;
            g_rrect(bx, by, bw, bh2, 12, pid ? C_PANEL_HI : C_CARD);
            g_rframe(bx, by, bw, bh2, 12, fav ? 2 : 1, fav ? C_ACCENT : C_LINE);
            draw_star5(bx + bw / 2, by + 29, clampi(fav_pop.x >> 16, 180, 380), fav ? C_ACCENT : C_TEXT);
            g_textb_c(&F_XS, bx + bw / 2, by + 62, tr("Favourite"), fav ? C_ACCENT : C_TEXT2, 0);
            ui_hit(bx - 8, by - 8, bw + 16, bh2 + 16, HT(T_CAN, 20), 0);
        }
    }

    if (!touch_mode) {
        hint h[] = {
            { "<>", "Film", K_RIGHT },
            { "SET", f && f == cfg.look ? "Unload" : "Load short", K_MENU },
            { "PLAY", "Favourite", K_PLAY },
            { "Fn2", "Back", K_FN2 },
            { "DISP", "Try live", K_DISP }
        };
        ui_hints(h, 5);
    } else {
        int pid = pressed_id();
        ui_button(SCR_W - 148, SCR_H - 52, 136, 44, "Try live", 0, 0, pid == HT(T_PEEK, 3));
        ui_hit(SCR_W - 160, SCR_H - 84, 160, 84, HT(T_PEEK, 3), 0);
    }
}'''),
        ('int w = g_textb(&F_XS, P_X + 20, y + HDR_H - 12, b, C_TEXT3, 48);',
         'int w = g_textb(&F_XS, P_X + 20, y + HDR_H - 12, b, C_ACCENT2, 48);'),
        ('360 + xo, NAME_Y, film_name(f)', '360 + xo, NAME_Y, f ? film_name(f) : "STD"'),
        ('b[0] = 0; s_cat(b, film_name(f)); s_cat(b, "  ·  "); s_cat(b, look_get(f)->name);',
         'b[0] = 0; if (f > 0) { s_cat(b, film_name(f)); s_cat(b, "  ·  "); s_cat(b, look_get(f)->name); } else { s_cat(b, "STD  ·  "); s_cat(b, tr("Camera style")); }'),
        ('b[0] = 0; fmt_int(b, s->iso);', 'b[0] = 0; if (f) fmt_int(b, s->iso); else s_cat(b, "—");'),
        ('CHIPS_Y + 19, s->process,', 'CHIPS_Y + 19, f ? s->process : "—",'),
        ('CHIPS_Y + 19, s->kind,', 'CHIPS_Y + 19, s_eq(s->kind, "Camera") ? "Photo Style type" : s_eq(s->kind, "Recipe") ? "Film recipe type" : s->kind,'),
        ('360, BRAND_Y + 8, "FILM LOADED"', '360, BRAND_Y - 5, "FILM LOADED"'),
        ('NAME_Y + 8 - (4096 - ta) * 12 / 4096', 'NAME_Y + 11 - (4096 - ta) * 8 / 4096'),
        ('int y = HC_Y + 184; upper', 'int y = HC_Y + 175; upper'),
        ('y + 28, film_name(cfg.look)', 'y + 23, film_name(cfg.look)'),
        ('sy = y + 42', 'sy = y + 36'),
        ('g_textb_c(&F_SM, cx, sy + 30, b, C_TEXT2, 0);',
         'g_textb_cfit(&F_SM, cx, sy + 24, b, C_TEXT2, 0, HC_W - 28);'),
        ('y + h - 15, b, C_TEXT3, 8, w - 30', 'y + h - 15, b, C_TEXT2, 0, w - 30'),
        ('''    int r = L.sel;
    if (k & K_UP) list_move(-1, 1);
    if (k & K_DOWN || k & K_DIAL) list_move(1, 1);''', '''    int r = L.sel;
    if (k & K_UP) {
        list_move(-1, 1);
        if (L.sel > r) list_show(L.sel, 1);
    }
    if (k & (K_DOWN | K_DIAL)) {
        int previous = L.sel;
        list_move(1, 1);
        if (L.sel < previous) list_show(L.sel, 1);
    }'''),
        ('L.sel = i; list_move(1, 0);', 'L.sel = i; list_move(1, 0); list_show(L.sel, 1);'),
        ('L.sel = 1; list_move(-1, 0);', 'L.sel = 1; list_move(-1, 0); list_show(L.sel, 1);'),
        ('g_textb(&F_ROW, lx, cy - 2, "Input base", lc, 0); g_textb(&F_XS, lx, cy + 22, card ? "OF THE ACTIVE CARD LUT" : "BUILT-IN: CAMERA STYLE", C_TEXT3, 24);',
         'g_textb(&F_MDB, lx, cy + 7, "Input base", lc, 0);'),
        ('if (card) value_pill(rx, cy, v, sel); else g_textb_r(&F_MDB, rx, cy + 7, v, C_TEXT3, 0);',
         'value_pill(rx, cy, v, sel);'),
        ('g_textb(&F_ROW, lx, cy - 2, "Off", lc, 0); g_textb(&F_XS, lx, cy + 22, "CAMERA COLOUR", C_TEXT3, 24);',
         'g_textb(&F_MDB, lx, cy + 7, "Off", lc, 0);'),
        ('g_textb(&F_ROW, lx, cy + 8, "Opacity", lc, 0);', 'g_textb(&F_MDB, lx, cy + 7, "Opacity", lc, 0);'),
        ('int cx = PV_X + PV_W / 2, idx = lp_idx; char b[40];',
         'int cx = PV_X + PV_W / 2, idx = lp_idx; char b[40];\n    int input = L.n && lr_kind[L.sel] == LR_BASE;'),
        ('PV_Y + 32, nm, C_TEXT', 'PV_Y + 32, input ? "Input base" : nm, C_TEXT'),
        ('upper(b, idx >= 0 && idx < n_luts ? lut_src(idx) : "Camera colour", sizeof b);',
         '''const char *base = cfg.lut && feat_lut_is_card(cfg.lut - 1)
        ? (feat_lut_base(cfg.lut - 1) ? "V-Log L" : "Camera style") : "Rec.709";
    const char *source = input ? base : idx >= 0 && idx < n_luts ? lut_src(idx) : "Camera colour";
    upper(b, tr(source), sizeof b);'''),
        ('"V-Log L: NOVA sets the V-Log L curve and feeds the LUT V-Log, as Lumix Real Time LUTs"',
         '"Built-in LUTs use the Photo Style. Card LUTs can use the Photo Style or V-Log L."'),
        ('(PV_Y + PV_H - 40 - (wy + 44)) / 21', '(PV_Y + PV_H - 22 - (wy + 48)) / 19'),
        ('wy + 50, PV_W - 28, 21', 'wy + 48, PV_W - 28, 19'),
        ('"Grain", "Punch", "Colour", "Warmth"', '"Grain", "Punch", "Film colour score", "Warmth"'),
        ('s_cat(b, f > n_looks ? "Card" : s->kind);',
         's_cat(b, tr(f > n_looks ? "Card" : s_eq(s->kind, "Camera") ? "Photo Style type" : feat_film_is_lut(f) ? "3D LUT" : "Film recipe type"));'),
        ('s_cat(b, "NOVA look \\"");', 's_cat(b, tr("NOVA look \\""));'),
        ('s_cat(b, "\\"  ·  ‹ › previous / next film");', 's_cat(b, tr("\\"  ·  ‹ › previous / next film"));'),
        ('int cur = clampi(*it->val, 0, it->nch - 1), first = clampi(cur - 2, 0, it->nch > 5 ? it->nch - 5 : 0);',
         'int cur = clampi(*it->val, 0, it->nch - 1), first = clampi(cur - 1, 0, it->nch > 3 ? it->nch - 3 : 0);'),
        ('k < 5 && first + k < it->nch', 'k < 3 && first + k < it->nch'),
        ('        hy += 5 * 22 + 8;\n    } else if (it->type == IT_INT',
         '        hy += (it->nch < 3 ? it->nch : 3) * 22 + 8;\n    } else if (it->type == IT_INT'),
        ('fmt_int(t, it->min); s_cat(r, t); s_cat(r, " to "); fmt_int(t, it->max); s_cat(r, t); if (it->unit) s_cat(r, it->unit);',
         'if (s_eq(it->label, "Frequency")) s_cat(r, "24–1000 Hz");\n        else { fmt_int(t, it->min); s_cat(r, t); s_cat(r, " to "); fmt_int(t, it->max); s_cat(r, t); if (it->unit) s_cat(r, it->unit); }'),
        ('tr(it->type == IT_SUB ? "Open" : it->type == IT_ACTION ? "Run" : it->label)',
         'tr(it->type == IT_SUB ? "Open" : it->type == IT_ACTION ? "Reset action" : it->label)'),
        ('ui_hints(h, 5); }\n    scrub_bubble();',
         '''if (it && it->type == IT_INFO) { h[1] = h[3]; ui_hints(h, 2); }
        else ui_hints(h, can_peek() ? 5 : 4); }
    scrub_bubble();'''),
        ('tr("Off  ·  ")', 'tr("LUT off tile")'),
        ('static void change(item *it, int d)\n{', '''static int s_eq(const char *a, const char *b);
static int no_film_variants(const item *it)
{
    return it && s_eq(it->label, "Film variant") && !feat_film_nvar(cfg.look);
}
static void change(item *it, int d)
{
    if (no_film_variants(it)) return;'''),
        ('if (!is_wide_int(it) && it->val)', 'if (!is_wide_int(it) && it->val && !no_film_variants(it))'),
        ('return it->type == IT_INT && it->val && !(it->flags & FL_RESEARCH);',
         'return it->type == IT_INT && it->val && !(it->flags & FL_RESEARCH) && !no_film_variants(it);'),
        ('static void open_adjust(item *it) { adj = it; }',
         'static void open_adjust(item *it) { if (!no_film_variants(it)) adj = it; }'),
        ('static int peek_film_step(int d)', '''extern int g100d_page_can_peek(const page *p, const item *it);
static int can_peek(void)
{
    switch (stk[sp].scr) {
    case SC_HOME: case SC_SHELF: case SC_LUT: return 1;
    case SC_PAGE:
        return L.n && !no_film_variants(vr[L.sel].it) &&
            g100d_page_can_peek(vr[L.sel].pg, vr[L.sel].it);
    default: return 0;
    }
}
static int peek_film_step(int d)'''),
        ('if (k & K_DISP) { compact = 1; return; }',
         'if (k & K_DISP) { compact = can_peek(); return; }'),
        ('else if (id == UI_PEEK) compact = 1;',
         'else if (id == UI_PEEK) compact = can_peek();'),
        ('case T_PEEK: if (i == 3) compact = 1;',
         'case T_PEEK: if (i == 3) compact = can_peek();'),
        ('''    if (s == SC_PAGE) { item *it = vr[L.sel].it; if (k & K_UP) list_move(-1, 1); if (k & K_DOWN) list_move(1, 1); if (k & K_LEFT) change(it, -1); if (k & (K_RIGHT | K_DIAL)) change(it, 1); }''',
         '''    if (s == SC_PAGE) {
        if (k & K_UP) list_move(-1, 1);
        if (k & K_DOWN) list_move(1, 1);
        if (!can_peek()) { compact = 0; return; }
        if (k & K_LEFT) change(vr[L.sel].it, -1);
        if (k & (K_RIGHT | K_DIAL)) change(vr[L.sel].it, 1);
    }'''),
        ('ui_topbar(title, sp > 0 || s9_ret != 0, 0, pill, pressed_id(), 1);',
         'ui_topbar(title, sp > 0 || s9_ret != 0, 0, pill, pressed_id(), can_peek());'),
        ('static void status_slim(const char *title, int peek)',
         'static void status_slim(const char *title, int show_pill)'),
        ('ui_topbar(t, sp > 0 || s9_ret != 0, 1, peek ? pill : 0, pressed_id(), peek);',
         'ui_topbar(t, sp > 0 || s9_ret != 0, 1, show_pill ? pill : 0, pressed_id(), 0);'),
        ('if (f == cfg.look && f) { load_film(0); menu_toast("Film unloaded: camera style", 1500); return; }',
         'if (f == 0 || f == cfg.look) { load_film(0); sh_pop.x = 236 << 16; sh_pop.v = 0; menu_toast("Film unloaded: camera style", 450); return; }'),
        ('load_film(f); sh_loading = 1; sh_load_t0 = now; sh_pos.x = sh_target << 16; sh_pos.v = 0;',
         'load_film(f); sh_pos.x = sh_target << 16; sh_pos.v = 0; sh_pop.x = 264 << 16; sh_pop.v = 0; menu_toast(film_name(f), 450);'),
        ('static void go_transition(void) { tr_on = 1; tr_t0 = now; }',
         'static void go_transition(void) { tr_on = 0; }'),
        ('else if (!held) m |= spring_step(&L.scroll, L.scroll_to << 16, dt, 300, 95);',
         'else if (!held) m |= spring_step(&L.scroll, L.scroll_to << 16, dt, 480, 98);'),
        ('m |= spring_step(&L.hl, L.y[L.sel] << 16, dt, 360, 82);',
         'm |= spring_step(&L.hl, L.y[L.sel] << 16, dt, 520, 95);'),
        ('m |= spring_step(&L.hlh, L.h[L.sel] << 16, dt, 360, 82);',
         'm |= spring_step(&L.hlh, L.h[L.sel] << 16, dt, 520, 95);'),
        ('spring_step(&knob[i], tg, dt, 400, 75);',
         'spring_step(&knob[i], tg, dt, 520, 94);'),
        ('spring_step(&sheet, (picker || confirm || adj) ? Q16(1) : 0, dt, 300, 95);',
         'spring_step(&sheet, (picker || confirm || adj) ? Q16(1) : 0, dt, 440, 95);'),
        ('else if (!(tc.down && tc.mode == M_SHEET)) spring_step(&sh_scroll, sh_scroll_to << 16, dt, 300, 95);',
         'else if (!(tc.down && tc.mode == M_SHEET)) spring_step(&sh_scroll, sh_scroll_to << 16, dt, 420, 98);'),
        ('static int iris_on(void) { return now - opened_at < 380; }',
         'static int iris_on(void) { return now - opened_at < 220; }'),
        ('if (iris_on()) { int t = (int)(now - opened_at); ui_iris(ease_out(clamp12(t, 380)), 2000 + t * 9); }',
         'if (iris_on()) { int t = (int)(now - opened_at); ui_iris(ease_out(clamp12(t, 220)), 2000 + t * 12); }'),
        ('if (s == SC_SHELF && !sh_loading && tc.y0 > TABS_Y + 36 && tc.y0 < FLOOR_Y + 30) return tc.axis == 1 ? M_SHELF : M_SHELFV;',
         'if (s == SC_SHELF && !sh_loading && tc.x0 >= 128 && tc.y0 > 64 && tc.y0 < 410) return tc.axis == 1 ? M_SHELF : M_SHELFV;'),
        ('if (tc.mode == M_SHELF) { int p = tc.start - dx * 65536 / 150; sh_pos.x = clampi(p, -Q16(1) / 3, ((sh_n - 1) << 16) + Q16(1) / 3); sh_pos.v = 0; sh_target = clampi((sh_pos.x + 32768) >> 16, 0, sh_n - 1); }',
         'if (tc.mode == M_SHELF) { (void)dx; }'),
        ('case M_SHELF: { int p = sh_pos.x - v * 65536 / 150 * 22 / 100; sh_target = clampi((p + 32768) >> 16, 0, sh_n - 1); } break;',
         'case M_SHELF: if (dx < -45 || dx > 45) shelf_step(dx < 0 ? 1 : -1); break;'),
        ('L.scroll_to = fresh ? 0 : f->scroll; if (L.n) list_show(L.sel, 1);',
         'L.scroll_to = fresh ? 0 : f->scroll; if (L.n) list_show(L.sel, 1); if (fresh && (f->scr == SC_PAGE || f->scr == SC_LUT)) { L.scroll.x = (L.scroll_to - 22) << 16; L.scroll.v = 0; } if (!fresh && f->scr == SC_HOME && cfg.look) { home_spin.x = -Q16(1) / 16; home_spin.v = 0; }'),
        ('if (s == SC_HOME) { spring_step(&home_spin, 0, dt, 90, 70); if (cfg.look) can_want(cfg.look); }',
         'if (s == SC_HOME) { spring_step(&home_spin, 0, dt, 160, 82); if (cfg.look) can_want(cfg.look); }'),
        ('spring_step(&sh_drop, 0, dt, 260, 90);',
         '''spring_step(&sh_drop, 0, dt, 260, 90);
        int ty = sb_target_y(0);
        if (!sb_y_init) { sb_y.x = ty << 16; sb_y.v = 0; sb_y_init = 1; }
        else spring_step(&sb_y, ty << 16, dt, 520, 92);
        spring_step(&sh_spin, 0, dt, 380, 86);
        spring_step(&sh_pop, 248 << 16, dt, 460, 82);
        spring_step(&fav_pop, 256 << 16, dt, 460, 62);'''),
        ('if (s == SC_SHELF) m |= sh_pos.v != 0 || sh_pos.x != (sh_target << 16) || sh_drop.x != 0 || sh_loading;',
         '''if (s == SC_SHELF) {
        int ty = sb_target_y(0);
        m |= sh_pos.v != 0 || sh_pos.x != (sh_target << 16) || sh_drop.x != 0 || sh_loading ||
             sb_y.v != 0 || (sb_y.x >> 16) != ty || sh_spin.v != 0 || ABS(sh_spin.x) > 48 ||
             sh_pop.v != 0 || (sh_pop.x >> 16) != 248 || fav_pop.v != 0 || (fav_pop.x >> 16) != 256;
    }'''),
        ('for (int d = 0; d <= 3 && sh_n; d++) { if (c + d < sh_n) can_want(sh_list[c + d]); if (d && c - d >= 0) can_want(sh_list[c - d]); }',
         'if (sh_n) can_want(sh_list[clampi(sh_target, 0, sh_n - 1)]);'),
        ('sh_target = nrecent ? shelf_fill(SH_RECENT, f) : 0;\n    if (!nrecent || sh_list[sh_target] != f) sh_target = shelf_fill(f || nrecent ? shelf_of(f) : SH_COLOUR, f);',
         'sh_target = shelf_fill(f ? shelf_of(f) : SH_COLOUR, f);'),
        ('sh_pos.x = (sh_target << 16) - Q16(6) / 10; sh_pos.v = 0; sh_drop.x = sh_drop.v = 0; sh_nudge = 0; sh_loading = 0; chips_layout();',
         'sh_pos.x = sh_target << 16; sh_pos.v = 0; sh_drop.x = sh_drop.v = 0; sh_nudge = 0; sh_loading = 0; sb_y.x = (sb_target_y(0) - 16) << 16; sb_y.v = 0; sb_y_init = 1; sh_spin.x = -Q16(1) / 14; sh_spin.v = 0; sh_pop.x = 226 << 16; sh_pop.v = 0; fav_pop.x = 256 << 16; fav_pop.v = 0; chips_layout();'),
        ('p->leader = 256; p->fast = ABS(sh_pos.v) > Q16(12) / 10;',
         'p->leader = 256; p->fast = 0;'),
        ('static void shelf_step(int d) { int t = sh_target + d; if (t < 0) { sh_nudge = -1; return; } if (t >= sh_n) { sh_nudge = 1; return; } sh_target = t; }',
         'static void shelf_step(int d) { if (!sh_n) return; ui_toast_show("", 0, now); int t = (sh_target + d + sh_n) % sh_n; sh_target = t; sh_pos.x = t << 16; sh_pos.v = 0; sh_spin.x = (d > 0 ? -Q16(1) : Q16(1)) / 14; sh_spin.v = 0; }'),
        ('g_textb_fit(&F_SM, x, 154, b, C_TEXT2, 0, 360);',
         '''g_textb_fit(&F_SM, x, 154, b, C_TEXT2, 0, 360);
    if (f) g_textb_fit(&F_XS, x, 212, shelf_names[shelf_of(f)], C_TEXT3, 0, 360);'''),
    ]
    for old, new in changes:
        menu = edit(menu, old, new)
    menu = edit(menu, "static vrow vr[MAXR]; static int nvr; static const char *v_title, *v_sub; static spring knob[MAXR];",
                "static int nvr; static const char *v_title, *v_sub;")
    menu = edit(menu, "static unsigned char lr_kind[MAXR]; static short lr_val[MAXR];",
                """/* enter() rebuilds the active screen's rows, including on Back.
 * Neither view reads the other view's data during navigation or animation. */
static union {
    struct { vrow rows[MAXR]; spring springs[MAXR]; } settings;
    struct { unsigned char kinds[MAXR]; short values[MAXR]; } lut;
} menu_rows;""")
    for before, after in (
        ("vr", "menu_rows.settings.rows"), ("knob", "menu_rows.settings.springs"),
        ("lr_kind", "menu_rows.lut.kinds"), ("lr_val", "menu_rows.lut.values"),
    ):
        menu = re.sub(r"\b" + before + r"\b", after, menu)
    (output / "menu_g100d_generated.inc").write_text(menu, encoding="utf8")

    ui = (upstream / "ui.c").read_text(encoding="utf8")
    ui = edit(ui, '{ int bars = p_battery_bars(); if (bars >= 0) { int pct = bars >= 3 ? 100 : bars * 33, x = rx - 25, y = by + bh / 2 - 6;',
              'extern int g100d_battery_percent(void);\n    { int pct = g100d_battery_percent(); if (pct >= 0) { int x = rx - 25, y = by + bh / 2 - 6;')
    ui = edit(ui, 'rx -= 25 + 12; } }', '''char text[5]; int n = 0;
        if (pct == 100) { text[n++] = '1'; text[n++] = '0'; text[n++] = '0'; }
        else { if (pct >= 10) text[n++] = '0' + pct / 10; text[n++] = '0' + pct % 10; }
        text[n++] = '%'; text[n] = 0;
        rx = x - 7; rx -= g_textb_r(&F_SM, rx, by + bh / 2 + 5, text, c, 0) + 9;
    } }''')
    ui = edit(ui, "    while (*s && lines < maxlines) {", '''    int cjk = 0;
    for (const char *p = s; *p; ++p) if ((unsigned char)*p >= 0xe0) { cjk = 1; break; }
    if (cjk) {
        line[0] = 0;
        while (*s && lines < maxlines) {
            int bytes = 1;
            if ((unsigned char)*s < 0x80 && *s != ' ') {
                while ((unsigned char)s[bytes] > ' ' && (unsigned char)s[bytes] < 0x80 && bytes < 48) ++bytes;
            } else while (((unsigned char)s[bytes] & 0xc0) == 0x80) ++bytes;
            if (n + bytes >= (int)sizeof line) break;
            for (int j = 0; j < bytes; ++j) line[n + j] = s[j];
            line[n + bytes] = 0;
            if (n && g_textb_w(f, line, 0) > w) {
                if (lines == maxlines - 1) break;
                line[n] = 0;
                if (centre) g_textb_c(f, x + w / 2, y + lines * lh, line, c, 0);
                else g_textb(f, x, y + lines * lh, line, c, 0);
                ++lines;
                n = 0;
                while (*s == ' ') ++s;
                continue;
            }
            n += bytes;
            s += bytes;
        }
        if (n) {
            if (centre) g_textb_cfit(f, x + w / 2, y + lines * lh, line, c, 0, w);
            else g_textb_fit(f, x, y + lines * lh, line, c, 0, w);
            ++lines;
        }
        return lines;
    }
    while (*s && lines < maxlines) {''')
    ui = edit(ui, 'void ui_toast_show(const char *m, u32 ms, u32 now) { int i = 0; while (m[i] && i < 78) { toast[i] = m[i]; i++; } toast[i] = 0; toast_t0 = now; toast_len = ms < 900 ? 900 : ms; }',
              'void ui_toast_show(const char *m, u32 ms, u32 now) { int i = 0; while (m[i] && i < 78) { toast[i] = m[i]; i++; } toast[i] = 0; toast_t0 = now; toast_len = ms ? (ms < 350 ? 350 : ms) : 0; }')
    ui = edit(ui, 'int in = ease_out(clamp12((int)t, 180)), out = clamp12((int)(toast_len - t), 300), k = in * out >> 12, a = k * 255 >> 12;',
              'int in = ease_out(clamp12((int)t, 90)), out = clamp12((int)(toast_len - t), 140), k = in * out >> 12, a = k * 255 >> 12;')
    ui = edit(ui, 'void ui_press_fill(int x, int y, int w, int h, int r) { g_rrect(x, y, w, h, r, ALPHA(ui_gray(200), 40)); }',
              'void ui_press_fill(int x, int y, int w, int h, int r) { g_rrect(x, y, w, h, r, ALPHA(ui_gray(200), 18)); }')
    (output / "ui_g100d_generated.c").write_text(ui, encoding="utf8")

