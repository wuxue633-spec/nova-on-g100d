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
    looks = (upstream / "looks.c").read_text(encoding="utf8")
    counts = re.findall(r"(?m)^const int n_looks\s*=\s*(\d+)\s*;", looks)
    if len(counts) != 1 or not 0 < int(counts[0]) <= 140:
        raise ValueError("Check the upstream built-in look count and browser capacity")
    (output / "look_capacity.h").write_text(
        f"#define PORT_BUILTIN_LOOKS {int(counts[0])}\n", encoding="ascii")

    menu = (upstream / "menu.c").read_text(encoding="utf8")
    changes = [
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
        ('static void go_transition(void) { tr_on = 1; tr_t0 = now; }',
         'static void go_transition(void) { tr_on = 0; }'),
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
static void enter_peek(void)
{
    if (!can_peek()) return;
    compact = 1;
    int s = stk[sp].scr;
    if (s == SC_SHELF && sh_n && !sh_loading && sh_list[sh_target] != cfg.look)
        load_film(sh_list[sh_target]);
    else if (s == SC_LUT && L.n) {
        int k = lr_kind[L.sel], v = lr_val[L.sel];
        if (k == LR_LUT && cfg.lut != v + 1) lut_set(v);
        else if (k == LR_OFF && cfg.lut) lut_set(-1);
    }
}
static int peek_film_step(int d)'''),
        ('if (lr_kind[L.sel] == LR_LUT) lut_set(lr_val[L.sel]);',
         'if (lr_kind[L.sel] == LR_LUT) lut_set(lr_val[L.sel]); else if (lr_kind[L.sel] == LR_OFF && cfg.lut) lut_set(-1);'),
        ('if (k & K_DISP) { compact = 1; return; }',
         'if (k & K_DISP) { enter_peek(); return; }'),
        ('else if (id == UI_PEEK) compact = 1;',
         'else if (id == UI_PEEK) enter_peek();'),
        ('case T_PEEK: if (i == 3) compact = 1;',
         'case T_PEEK: if (i == 3) enter_peek();'),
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
        ('g_textb_fit(&F_SM, x, 154, b, C_TEXT2, 0, 360);',
         '''g_textb_fit(&F_SM, x, 154, b, C_TEXT2, 0, 360);
    if (f) g_textb_fit(&F_XS, x, 212, shelf_names[shelf_of(f)], C_TEXT3, 0, 360);'''),
        ('static void lut_set(int idx) { feat_lut_select(idx < 0 ? 0 : idx + 1); lp_idx = -2; menu_toast(cfg.lut ? lut_name[cfg.lut - 1] : "Live LUT off", 1200); }',
         'static void lut_set(int idx) { feat_lut_select(idx < 0 ? 0 : idx + 1); lp_idx = -2; menu_toast(cfg.lut ? lut_name[cfg.lut - 1] : "Live LUT off", 450); }'),
        ('static void shelf_step(int d) { int t = sh_target + d; if (t < 0) { sh_nudge = -1; return; } if (t >= sh_n) { sh_nudge = 1; return; } sh_target = t; }',
         'static void shelf_step(int d) { int t = sh_target + d; if (t < 0 || t >= sh_n) return; ui_toast_show("", 0, now); sh_target = t; sh_pos.x = t << 16; sh_pos.v = 0; sh_in_sc.x = 246 << 16; sh_in_sc.v = 0; sh_in_rot.x = (d > 0 ? -Q16(1) : Q16(1)) / 22; sh_in_rot.v = 0; }'),
        ('load_film(0); menu_toast("Film unloaded: camera style", 1500); return;',
         'load_film(0); menu_toast("Film unloaded: camera style", 450); return;'),
        ('load_film(0); menu_toast("Film unloaded: camera style", 1500); }',
         'load_film(0); menu_toast("Film unloaded: camera style", 450); }'),
        ('menu_toast("Loaded", 1200)', 'menu_toast("Loaded", 450)'),
        ('static int iris_on(void) { return now - opened_at < 380; }',
         'static int iris_on(void) { return now - opened_at < 220; }'),
        ('ui_iris(ease_out(clamp12(t, 380)), 2000 + t * 9)',
         'ui_iris(ease_out(clamp12(t, 220)), 2000 + t * 12)'),
        # Film-shelf in-place 3D turn+pop + secondary page slide-in + crisp springs (ported from f1e625c)
        ('static spring sh_pos, sh_drop; static int sh_drop_dir;',
         'static spring sh_pos, sh_drop, sh_in_sc, sh_in_rot; static int sh_drop_dir;'),
        ('if (mid && leader_mid) p.leader = leader_mid;',
         '''if (mid) {
            int sc = clampi(sh_in_sc.x >> 16, 200, 264);
            p.scale = p.scale * sc / 256;
            p.rot += sh_in_rot.x;
            p.floor_y += (256 - sc) / 4;
            if (ABS(sh_in_rot.v) > 25000) p.fast = 1;
        }
        if (mid && leader_mid) p.leader = leader_mid;'''),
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
        ('if (s == SC_HOME) { spring_step(&home_spin, 0, dt, 90, 70); if (cfg.look) can_want(cfg.look); }',
         'if (s == SC_HOME) { spring_step(&home_spin, 0, dt, 160, 82); if (cfg.look) can_want(cfg.look); }'),
        ('if (!(tc.down && tc.drag && tc.mode == 2)) spring_step(&sh_pos, goal, dt, 210, 86);',
         'sh_pos.x = sh_target << 16; sh_pos.v = 0;'),
        ('spring_step(&sh_drop, 0, dt, 260, 90);',
         'sh_drop.x = 0; sh_drop.v = 0; spring_step(&sh_in_sc, 256 << 16, dt, 460, 90); spring_step(&sh_in_rot, 0, dt, 420, 90);'),
        ('if (s == SC_SHELF) m |= sh_pos.v != 0 || sh_pos.x != (sh_target << 16) || sh_drop.x != 0 || sh_loading;',
         'if (s == SC_SHELF) m |= sh_pos.v != 0 || sh_pos.x != (sh_target << 16) || sh_drop.x != 0 || sh_loading || sh_in_sc.v != 0 || (sh_in_sc.x >> 16) != 256 || sh_in_rot.v != 0 || ABS(sh_in_rot.x) > 48;'),
        ('if (tc.mode == M_SHELF) { int p = tc.start - dx * 65536 / 150; sh_pos.x = clampi(p, -Q16(1) / 3, ((sh_n - 1) << 16) + Q16(1) / 3); sh_pos.v = 0; sh_target = clampi((sh_pos.x + 32768) >> 16, 0, sh_n - 1); }',
         'if (tc.mode == M_SHELF) { (void)dx; }'),
        ('case M_SHELF: { int p = sh_pos.x - v * 65536 / 150 * 22 / 100; sh_target = clampi((p + 32768) >> 16, 0, sh_n - 1); } break;',
         'case M_SHELF: if (dx < -40 || dx > 40) shelf_step(dx < 0 ? 1 : -1); break;'),
        ('sh_pos.x = (sh_target << 16) - Q16(6) / 10; sh_pos.v = 0; sh_drop.x = sh_drop.v = 0; sh_nudge = 0; sh_loading = 0; chips_layout();',
         'sh_pos.x = sh_target << 16; sh_pos.v = 0; sh_drop.x = sh_drop.v = 0; sh_in_sc.x = 236 << 16; sh_in_sc.v = 0; sh_in_rot.x = -Q16(1) / 18; sh_in_rot.v = 0; sh_nudge = 0; sh_loading = 0; chips_layout();'),
        ('sh_pos.x = sh_target << 16; sh_pos.v = 0; sh_drop.x = Q16(1); sh_drop.v = 0; sh_drop_dir = dir;',
         'sh_pos.x = sh_target << 16; sh_pos.v = 0; sh_drop.x = 0; sh_drop.v = 0; sh_in_sc.x = 240 << 16; sh_in_sc.v = 0; sh_in_rot.x = -Q16(1) / 20; sh_in_rot.v = 0; sh_drop_dir = dir;'),
        ('L.scroll_to = fresh ? 0 : f->scroll; if (L.n) list_show(L.sel, 1);',
         'L.scroll_to = fresh ? 0 : f->scroll; if (L.n) list_show(L.sel, 1); if (fresh && (f->scr == SC_PAGE || f->scr == SC_LUT)) { L.scroll.x = (L.scroll_to - 22) << 16; L.scroll.v = 0; } if (!fresh && f->scr == SC_HOME && cfg.look) { home_spin.x = -Q16(1) / 16; home_spin.v = 0; }'),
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
    ui = edit(ui, "    while (*s && lines < maxlines) {", '''    int wy0, wy1;
    if (maxlines <= 0 || !g_rows(&wy0, &wy1) || y - f->ascent >= wy1 + 6 || y - f->ascent + (maxlines - 1) * lh + f->height + 4 <= wy0) return 0;
    int cjk = 0;
    for (const char *p = s; *p; ++p) if ((unsigned char)*p >= 0xe0) { cjk = 1; break; }
    if (cjk) {
        int cjk_px = f->height * 4 / 5; if (cjk_px > 38) cjk_px = 38; if (cjk_px < 6) cjk_px = 6;
        int lw = 0;
        line[0] = 0;
        while (*s && lines < maxlines) {
            int bytes = 1;
            if ((unsigned char)*s < 0x80 && *s != ' ') {
                while ((unsigned char)s[bytes] > ' ' && (unsigned char)s[bytes] < 0x80 && bytes < 48) ++bytes;
            } else while (((unsigned char)s[bytes] & 0xc0) == 0x80) ++bytes;
            if (n + bytes >= (int)sizeof line) break;
            int tw;
            if (bytes == 3 && (unsigned char)s[0] >= 0xe3 && (unsigned char)s[0] <= 0xe9) {
                tw = cjk_px;
            } else {
                char tok[52];
                for (int j = 0; j < bytes; ++j) tok[j] = s[j];
                tok[bytes] = 0;
                tw = g_textb_w(f, tok, 0);
            }
            if (n && lw + tw > w) {
                if (lines == maxlines - 1) break;
                line[n] = 0;
                if (centre) g_textb_c(f, x + w / 2, y + lines * lh, line, c, 0);
                else g_textb(f, x, y + lines * lh, line, c, 0);
                ++lines;
                n = 0;
                lw = 0;
                while (*s == ' ') ++s;
                continue;
            }
            for (int j = 0; j < bytes; ++j) line[n + j] = s[j];
            n += bytes;
            line[n] = 0;
            lw += tw;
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
    ui = edit(ui, "void ui_hints(const hint *h, int n)\n{\n    int base = HINTS_Y + 23, need = 0;",
              "void ui_hints(const hint *h, int n)\n{\n    int hy0, hy1; if (!g_rows(&hy0, &hy1) || hy1 <= HINTS_Y - 6) return;\n    int base = HINTS_Y + 23, need = 0;")
    ui = edit(ui, "void ui_topbar(const char *title, int back, int slim, const char *pill, int pressed_id, int peek)\n{\n    int by = slim ? 4 : 10, bh = slim ? 40 : 44, x0 = 24;",
              "void ui_topbar(const char *title, int back, int slim, const char *pill, int pressed_id, int peek)\n{\n    int ty0, ty1; if (!g_rows(&ty0, &ty1) || ty0 >= 64) return;\n    int by = slim ? 4 : 10, bh = slim ? 40 : 44, x0 = 24;")
    ui = edit(ui, 'void ui_toast_show(const char *m, u32 ms, u32 now) { int i = 0; while (m[i] && i < 78) { toast[i] = m[i]; i++; } toast[i] = 0; toast_t0 = now; toast_len = ms < 900 ? 900 : ms; }',
              'void ui_toast_show(const char *m, u32 ms, u32 now) { if (!ms || !m || !m[0]) { toast[0] = 0; return; } int i = 0; while (m[i] && i < 78) { toast[i] = m[i]; i++; } toast[i] = 0; toast_t0 = now; toast_len = ms < 350 ? 350 : ms; }')
    ui = edit(ui, 'int in = ease_out(clamp12((int)t, 180)), out = clamp12((int)(toast_len - t), 300), k = in * out >> 12, a = k * 255 >> 12;',
              'int in = ease_out(clamp12((int)t, 90)), out = clamp12((int)(toast_len - t), 140), k = in * out >> 12, a = k * 255 >> 12;')
    ui = edit(ui, 'void ui_press_fill(int x, int y, int w, int h, int r) { g_rrect(x, y, w, h, r, ALPHA(ui_gray(200), 40)); }',
              'void ui_press_fill(int x, int y, int w, int h, int r) { g_rrect(x, y, w, h, r, ALPHA(ui_gray(200), 18)); }')
    (output / "ui_g100d_generated.c").write_text(ui, encoding="utf8")

    # Generate RLE-icon + fast-blend/rrect/hash gfx.c without modifying upstream nova-main/developer/src/gfx.c
    gfx = (upstream / "gfx.c").read_text(encoding="utf8")
    gfx = edit(
        gfx,
        "u32 *g_fb;",
        "u32 *g_fb;\nint g_prewarm_only;",
    )
    gfx = edit(
        gfx,
        "u32 *g_row(int y) { return ROW(y); }",
        "u32 *g_row(int y) { return g_prewarm_only ? g_fb : ROW(y); }",
    )
    gfx = edit(
        gfx,
        '''void g_plot(int x, int y, u32 c) { if (x >= cx0 && x < cx1 && y >= cy0 && y < cy1) blend(ROW(y) + x, c, 255); }
void g_clear(u32 c) { for (int y = by0; y < by0 + bh; y++) { u32 *p = ROW(y); for (int x = bx0; x < bx0 + bw; x++) p[x] = c; } }
void g_fill(int x, int y, int w, int h, u32 c)
{
    int x1 = x + w, y1 = y + h;''',
        '''void g_plot(int x, int y, u32 c) { if (g_prewarm_only) return; if (x >= cx0 && x < cx1 && y >= cy0 && y < cy1) blend(ROW(y) + x, c, 255); }
void g_clear(u32 c) { if (g_prewarm_only) return; for (int y = by0; y < by0 + bh; y++) { u32 *p = ROW(y); for (int x = bx0; x < bx0 + bw; x++) p[x] = c; } }
void g_fill(int x, int y, int w, int h, u32 c)
{
    if (g_prewarm_only) return;
    int x1 = x + w, y1 = y + h;''',
    )
    gfx = edit(
        gfx,
        '''void g_dim(int x, int y, int w, int h, int k)
{
    int x1 = x + w, y1 = y + h;''',
        '''void g_dim(int x, int y, int w, int h, int k)
{
    if (g_prewarm_only) return;
    int x1 = x + w, y1 = y + h;''',
    )
    gfx = edit(
        gfx,
        '''void g_vgrad(int x, int y, int w, int h, u32 t, u32 b)
{''',
        '''void g_vgrad(int x, int y, int w, int h, u32 t, u32 b)
{
    if (g_prewarm_only) return;''',
    )
    gfx = edit(
        gfx,
        '''static void glyph_draw(const glyph *g, const u8 *blob, int x, int ytop, u32 c)
{''',
        '''static void glyph_draw(const glyph *g, const u8 *blob, int x, int ytop, u32 c)
{
    if (g_prewarm_only) return;''',
    )
    gfx = edit(
        gfx,
        '''void g_disc(int cx8, int cy8, int r8, u32 c)
{''',
        '''void g_disc(int cx8, int cy8, int r8, u32 c)
{
    if (g_prewarm_only) return;''',
    )
    gfx = edit(
        gfx,
        '''void g_ring(int cx8, int cy8, int r8, int t8, u32 c)
{''',
        '''void g_ring(int cx8, int cy8, int r8, int t8, u32 c)
{
    if (g_prewarm_only) return;''',
    )
    gfx = edit(
        gfx,
        '''void g_convex(const int *xy8, int n, u32 c)
{''',
        '''void g_convex(const int *xy8, int n, u32 c)
{
    if (g_prewarm_only) return;''',
    )
    gfx = edit(
        gfx,
        '''void g_line(int x0, int y0, int x1, int y1, int thick, u32 c)
{''',
        '''void g_line(int x0, int y0, int x1, int y1, int thick, u32 c)
{
    if (g_prewarm_only) return;''',
    )
    gfx = edit(
        gfx,
        '''static inline void blend(u32 *d, u32 c, u32 a)      /* a = 0..255 coverage, combined with the alpha of c */
{
    a = mul8(a, c >> 24);
    if (a == 0) return;
    if (a >= 255) { *d = c | 0xff000000u; return; }
    u32 o = *d, ia = 255 - a;
    static u32 lc, la, lo, lres; static int lvalid;                 /* flat areas repeat the same (colour, coverage, destination) */
    if (lvalid && lc == c && la == a && lo == o) { *d = lres; return; }
    u32 r = mul8((c >> 16) & 255, a) + mul8((o >> 16) & 255, ia);
    u32 g = mul8((c >> 8) & 255, a) + mul8((o >> 8) & 255, ia);
    u32 b = mul8(c & 255, a) + mul8(o & 255, ia);
    u32 oa = a + mul8(o >> 24, ia);
    *d = lres = (oa << 24) | (r << 16) | (g << 8) | b; lc = c; la = a; lo = o; lvalid = 1;
}''',
        '''static __attribute__((always_inline)) inline u32 mul8_2(u32 x, u32 a)
{
    u32 va = x * a;
    return ((va + ((va >> 8) & 0x00ff00ffu) + 0x00800080u) >> 8) & 0x00ff00ffu;
}
static __attribute__((always_inline)) inline void blend(u32 *d, u32 c, u32 a)      /* a = 0..255 coverage, combined with the alpha of c */
{
    u32 ca = c >> 24;
    if (ca == 255u) {
        if (a == 0u) return;
        if (a >= 255u) { *d = c; return; }
    } else {
        a = mul8(a, ca);
        if (a == 0u) return;
        if (a >= 255u) { *d = c | 0xff000000u; return; }
    }
    u32 o = *d, ia = 255u - a;
    u32 rb = mul8_2(c & 0x00ff00ffu, a) + mul8_2(o & 0x00ff00ffu, ia);
    u32 og = mul8_2((o >> 8) & 0x00ff00ffu, ia);
    u32 g  = mul8((c >> 8) & 255u, a) + (og & 0xffu);
    u32 oa = a + (og >> 16);
    *d = (oa << 24) | rb | (g << 8);
}''',
    )
    gfx = edit(
        gfx,
        '''static u32 corner_cov(int px, int py, int r)
{
    int n = 0, rr = r * 8; rr *= rr;
    for (int sy = 0; sy < 4; sy++) for (int sx = 0; sx < 4; sx++) { int X = px * 8 + sx * 2 + 1, Y = py * 8 + sy * 2 + 1; if (X * X + Y * Y <= rr) n++; }
    return (u32)n * 255 / 16;
}
static void rrect_cov(int x, int y, int w, int h, int r, u32 c, int inner_r, int t)
{
    if (w <= 0 || h <= 0) return;
    if (r * 2 > w) r = w / 2; if (r * 2 > h) r = h / 2;
    int ja = cy0 - y, jb = cy1 - y; if (ja < 0) ja = 0; if (jb > h) jb = h;
    for (int j = ja; j < jb; j++) {
        int yy = y + j;
        u32 *p = ROW(yy);
        int dy = j < r ? r - 1 - j : (j >= h - r ? j - (h - r) : -1);
        if (!t) {                                                      /* filled shape: only the corner pixels need coverage, the rest is a plain span */
            int e = dy >= 0 ? r : 0, a0 = x + e, a1 = x + w - e;
            if (a0 < cx0) a0 = cx0; if (a1 > cx1) a1 = cx1;
            if ((c >> 24) == 255) { for (int xx = a0; xx < a1; xx++) p[xx] = c; } else for (int xx = a0; xx < a1; xx++) blend(p + xx, c, 255);
            for (int i = 0; i < e; i++) { u32 a = corner_cov(r - 1 - i, dy, r); if (!a) continue;
                int xl = x + i, xr = x + w - 1 - i; if (xl >= cx0 && xl < cx1) blend(p + xl, c, a); if (xr >= cx0 && xr < cx1 && xr != xl) blend(p + xr, c, a); }
            continue;
        }
        for (int i = 0; i < w; i++) {
            int xx = x + i; if (xx < cx0 || xx >= cx1) continue;
            int dx = i < r ? r - 1 - i : (i >= w - r ? i - (w - r) : -1);
            u32 a = 255;
            if (dx >= 0 && dy >= 0) a = corner_cov(dx, dy, r);
            int ii = i - t, jj = j - t, iw = w - 2 * t, ih = h - 2 * t; u32 ia = 0;
            if (ii >= 0 && jj >= 0 && ii < iw && jj < ih) {
                int ir = inner_r, ddx = ii < ir ? ir - 1 - ii : (ii >= iw - ir ? ii - (iw - ir) : -1), ddy = jj < ir ? ir - 1 - jj : (jj >= ih - ir ? jj - (ih - ir) : -1);
                ia = (ddx >= 0 && ddy >= 0) ? corner_cov(ddx, ddy, ir) : 255;
            }
            a = a > ia ? a - ia : 0;
            if (a) blend(p + xx, c, a);
        }
    }
}''',
        '''static u32 corner_cov(int px, int py, int r)
{
    int rr = r * 8; rr *= rr;
    int x0 = px * 8 + 1, y0 = py * 8 + 1;
    if (x0 * x0 + y0 * y0 > rr) return 0;
    int x1 = x0 + 6, y1 = y0 + 6;
    if (x1 * x1 + y1 * y1 <= rr) return 255;
    int n = 0;
    for (int sy = 0; sy < 4; sy++) {
        int Y = y0 + sy * 2, YY = Y * Y;
        for (int sx = 0; sx < 4; sx++) { int X = x0 + sx * 2; if (X * X + YY <= rr) n++; }
    }
    return (u32)n * 255 / 16;
}
static inline void fill_span(u32 *p, int a0, int a1, u32 c)
{
    if (a0 < cx0) a0 = cx0; if (a1 > cx1) a1 = cx1;
    if (a0 >= a1) return;
    u32 a = c >> 24;
    if (a == 255u) { for (int xx = a0; xx < a1; xx++) p[xx] = c; return; }
    if (!a) return;
    u32 ia = 255u - a;
    u32 crb = mul8_2(c & 0x00ff00ffu, a);
    u32 cg  = mul8((c >> 8) & 255u, a);
    u32 lo = ~p[a0], lres = 0u;
    for (int xx = a0; xx < a1; xx++) {
        u32 o = p[xx];
        if (o != lo) {
            lo = o;
            u32 rb = crb + mul8_2(o & 0x00ff00ffu, ia);
            u32 og = mul8_2((o >> 8) & 0x00ff00ffu, ia);
            u32 g  = cg + (og & 0xffu);
            u32 oa = a + (og >> 16);
            lres = (oa << 24) | rb | (g << 8);
        }
        p[xx] = lres;
    }
}
static void rrect_cov(int x, int y, int w, int h, int r, u32 c, int inner_r, int t)
{
    if (g_prewarm_only || w <= 0 || h <= 0 || x >= cx1 || x + w <= cx0) return;
    if (r * 2 > w) r = w / 2; if (r * 2 > h) r = h / 2;
    int ja = cy0 - y, jb = cy1 - y; if (ja < 0) ja = 0; if (jb > h) jb = h;
    int iw = w - 2 * t, ih = h - 2 * t, ir = inner_r;
    int edge = r > t + ir ? r : t + ir;
    for (int j = ja; j < jb; j++) {
        int yy = y + j;
        u32 *p = ROW(yy);
        int dy = j < r ? r - 1 - j : (j >= h - r ? j - (h - r) : -1);
        if (!t) {                                                      /* filled shape: only the corner pixels need coverage, the rest is a plain span */
            int e = dy >= 0 ? r : 0;
            fill_span(p, x + e, x + w - e, c);
            for (int i = 0; i < e; i++) { u32 a = corner_cov(r - 1 - i, dy, r); if (!a) continue;
                int xl = x + i, xr = x + w - 1 - i; if (xl >= cx0 && xl < cx1) blend(p + xl, c, a); if (xr >= cx0 && xr < cx1 && xr != xl) blend(p + xr, c, a); }
            continue;
        }
        int jj = j - t;
        /* Pure vertical sides (between top & bottom corner zones): draw only left/right t px, skip hollow interior */
        if (dy < 0 && iw > 0 && jj >= ir && jj < ih - ir) {
            fill_span(p, x, x + t, c);
            fill_span(p, x + w - t, x + w, c);
            continue;
        }
        /* Top/bottom or corner rows: middle [edge .. w-edge) is either hollow (jj inside) or flat solid (top/bottom border) */
        int i_le = edge < w ? edge : w;
        int i_rs = w - edge > i_le ? w - edge : i_le;
        if (i_rs > i_le && !(iw > 0 && jj >= 0 && jj < ih)) {
            fill_span(p, x + i_le, x + i_rs, c);
        }
        for (int pass = 0; pass < 2; pass++) {
            int i0 = pass ? i_rs : 0, i1 = pass ? w : i_le;
            for (int i = i0; i < i1; i++) {
                int xx = x + i; if (xx < cx0 || xx >= cx1) continue;
                int dx = i < r ? r - 1 - i : (i >= w - r ? i - (w - r) : -1);
                u32 a = 255;
                if (dx >= 0 && dy >= 0) a = corner_cov(dx, dy, r);
                int ii = i - t; u32 ia = 0;
                if (ii >= 0 && jj >= 0 && ii < iw && jj < ih) {
                    int ddx = ii < ir ? ir - 1 - ii : (ii >= iw - ir ? ii - (iw - ir) : -1);
                    int ddy = jj < ir ? ir - 1 - jj : (jj >= ih - ir ? jj - (ih - ir) : -1);
                    ia = (ddx >= 0 && ddy >= 0) ? corner_cov(ddx, ddy, ir) : 255;
                }
                a = a > ia ? a - ia : 0;
                if (a) blend(p + xx, c, a);
            }
        }
    }
}''',
    )
    gfx = edit(
        gfx,
        '''void g_text_r(const font *f, int xr, int y, const char *s, u32 c) { s = tr(s); text16(f, xr - raw_w(f, s, 0), y, s, c, 0, 1); }
void g_text_c(const font *f, int xc, int y, const char *s, u32 c) { s = tr(s); text16(f, xc - raw_w(f, s, 0) / 2, y, s, c, 0, 1); }
int g_textb(const font *f, int x, int y, const char *s, u32 c, int track) { return text16(f, x, y - f->ascent, tr(s), c, track, 1); }
int g_textb_w(const font *f, const char *s, int track) { return raw_w(f, tr(s), track); }
static int textb_c(const font *f, int xc, int y, const char *s, u32 c, int track) { int w = raw_w(f, s, track); text16(f, xc - w / 2, y - f->ascent, s, c, track, 1); return w; }
int g_textb_c(const font *f, int xc, int y, const char *s, u32 c, int track) { return textb_c(f, xc, y, tr(s), c, track); }''',
        '''void g_text_r(const font *f, int xr, int y, const char *s, u32 c) { if (y >= cy1 + 6 || y + f->height + 4 <= cy0) return; s = tr(s); text16(f, xr - raw_w(f, s, 0), y, s, c, 0, 1); }
void g_text_c(const font *f, int xc, int y, const char *s, u32 c) { if (y >= cy1 + 6 || y + f->height + 4 <= cy0) return; s = tr(s); text16(f, xc - raw_w(f, s, 0) / 2, y, s, c, 0, 1); }
int g_textb(const font *f, int x, int y, const char *s, u32 c, int track) { return text16(f, x, y - f->ascent, tr(s), c, track, 1); }
int g_textb_w(const font *f, const char *s, int track) { return raw_w(f, tr(s), track); }
static int textb_c(const font *f, int xc, int y, const char *s, u32 c, int track) { int w = raw_w(f, s, track); text16(f, xc - w / 2, y - f->ascent, s, c, track, 1); return w; }
int g_textb_c(const font *f, int xc, int y, const char *s, u32 c, int track) { int yt = y - f->ascent; if (yt >= cy1 + 6 || yt + f->height + 4 <= cy0) return 0; return textb_c(f, xc, y, tr(s), c, track); }''',
    )
    gfx = edit(
        gfx,
        "int g_textb_cfit(const font *f, int xc, int y, const char *s, u32 c, int track, int maxw) { char b[128]; s = tr(s); const char *t = fit(f, s, track, maxw, b, sizeof b); if (t != s) g_text_cut++; return textb_c(f, xc, y, t, c, track); }",
        "int g_textb_cfit(const font *f, int xc, int y, const char *s, u32 c, int track, int maxw) { int yt = y - f->ascent; if (yt >= cy1 + 6 || yt + f->height + 4 <= cy0) return 0; char b[128]; s = tr(s); const char *t = fit(f, s, track, maxw, b, sizeof b); if (t != s) g_text_cut++; return textb_c(f, xc, y, t, c, track); }",
    )
    gfx = edit(
        gfx,
        "u32 g_band_hash(void) { u32 h = 0x811c9dc5u; const u32 *p = g_fb; for (int i = 0; i < SCR_W * bh; i++) h = (h ^ p[i]) * 0x01000193u + (h >> 15); return h; }",
        """#ifdef __GNUC__
__attribute__((optimize("O2")))
#endif
u32 g_band_hash(void)
{
    u32 h0 = 0x811c9dc5u, h1 = 0x9e3779b9u;
    const u32 *p = g_fb;
    int n = SCR_W * bh, i = 0;
    for (; i + 7 < n; i += 8) {
        u32 a = p[i + 0] ^ ((p[i + 1] << 7) | (p[i + 1] >> 25));
        u32 b = p[i + 2] ^ ((p[i + 3] << 13) | (p[i + 3] >> 19));
        u32 c = p[i + 4] ^ ((p[i + 5] << 19) | (p[i + 5] >> 13));
        u32 d = p[i + 6] ^ ((p[i + 7] << 25) | (p[i + 7] >> 7));
        h0 = (h0 ^ a) * 0x01000193u;
        h1 = (h1 ^ b) * 0x01000193u;
        h0 = (h0 ^ c) * 0x01000193u;
        h1 = (h1 ^ d) * 0x01000193u;
    }
    for (; i < n; i++) h0 = (h0 ^ p[i]) * 0x01000193u;
    u32 h = h0 ^ (h1 + (h1 >> 15));
    return h ^ (h >> 16);
}""",
    )
    gfx = edit(
        gfx,
        '''/* ---- icons: 4-bit rows ---- */
void g_icon(const icon *set, int id, int x, int y, u32 c)
{
    const icon *ic = &set[id]; const u8 *src = asset_blob + ic->off; int stride = (ic->w + 1) / 2;
    for (int j = 0; j < ic->h; j++) { int yy = y + j; if (yy < cy0 || yy >= cy1) continue; const u8 *r = src + j * stride;
        for (int i = 0; i < ic->w; i++) { int xx = x + i; u32 a = (i & 1) ? r[i >> 1] & 15 : r[i >> 1] >> 4; if (a && xx >= cx0 && xx < cx1) blend(ROW(yy) + xx, c, a * 17); } }
}
void g_icon_scaled(const icon *set, int id, int x, int y, int size, u32 c)
{
    const icon *ic = &set[id]; const u8 *src = asset_blob + ic->off; int stride = (ic->w + 1) / 2;
    for (int j = 0; j < size; j++) { int yy = y + j; if (yy < cy0 || yy >= cy1) continue;
        int sy8 = j * 256 * ic->h / size, sy = sy8 >> 8, fy = sy8 & 255; if (sy >= ic->h - 1) { sy = ic->h - 2; fy = 255; }
        for (int i = 0; i < size; i++) { int xx = x + i; if (xx < cx0 || xx >= cx1) continue;
            int sx8 = i * 256 * ic->w / size, sx = sx8 >> 8, fx = sx8 & 255; if (sx >= ic->w - 1) { sx = ic->w - 2; fx = 255; }
            #define PX(X, Y) ((u32)(((X) & 1) ? src[(Y) * stride + ((X) >> 1)] & 15 : src[(Y) * stride + ((X) >> 1)] >> 4))
            u32 a = (PX(sx, sy) * (256 - fx) + PX(sx + 1, sy) * fx) * (256 - fy) + (PX(sx, sy + 1) * (256 - fx) + PX(sx + 1, sy + 1) * fx) * fy;
            a = (a >> 16) * 17; if (a) blend(ROW(yy) + xx, c, a > 255 ? 255 : a); } }
}''',
        '''/* ---- icons: 4-bit RLE (same stream format as glyphs) ---- */
void g_icon(const icon *set, int id, int x, int y, u32 c)
{
    if (g_prewarm_only) return;
    const icon *ic = &set[id];
    if (!ic->w || !ic->h) return;
    glyph g = { ic->off, 0, 0, ic->w, ic->h, 0 };
    glyph_draw(&g, asset_blob, x, y, c);
}
void g_icon_scaled(const icon *set, int id, int x, int y, int size, u32 c)
{
    if (g_prewarm_only) return;
    const icon *ic = &set[id];
    if (!ic->w || !ic->h || ic->w * ic->h > 1024) return;
    u8 buf[1024];
    const u8 *p = asset_blob + ic->off;
    int n = ic->w * ic->h, k = 0;
    while (k < n) {
        int b = *p++;
        if (b & 0x80) { int r = (b & 0x7f) + 1; while (r-- && k < n) buf[k++] = 0; }
        else { int r = (b >> 4) + 1, v = b & 15; while (r-- && k < n) buf[k++] = (u8)v; }
    }
    for (int j = 0; j < size; j++) { int yy = y + j; if (yy < cy0 || yy >= cy1) continue;
        int sy8 = j * 256 * ic->h / size, sy = sy8 >> 8, fy = sy8 & 255; if (sy >= ic->h - 1) { sy = ic->h - 2; fy = 255; }
        for (int i = 0; i < size; i++) { int xx = x + i; if (xx < cx0 || xx >= cx1) continue;
            int sx8 = i * 256 * ic->w / size, sx = sx8 >> 8, fx = sx8 & 255; if (sx >= ic->w - 1) { sx = ic->w - 2; fx = 255; }
            #define PX(X, Y) ((u32)buf[(Y) * ic->w + (X)])
            u32 a = (PX(sx, sy) * (256 - fx) + PX(sx + 1, sy) * fx) * (256 - fy) + (PX(sx, sy + 1) * (256 - fx) + PX(sx + 1, sy + 1) * fx) * fy;
            #undef PX
            a = (a >> 16) * 17; if (a) blend(ROW(yy) + xx, c, a > 255 ? 255 : a); } }
}''',
    )
    (output / "gfx_g100d_generated.c").write_text(gfx, encoding="utf8")

    # Generate division-free, row-hoisted backdrop can.c without modifying upstream nova-main/developer/src/can.c
    can = (upstream / "can.c").read_text(encoding="utf8")
    can = edit(
        can,
        "void can_draw(int film, const can_pose *p)\n{",
        "extern int g_prewarm_only;\nvoid can_draw(int film, const can_pose *p)\n{\n    if (g_prewarm_only) return;",
    )
    can = edit(
        can,
        "void can_shadow(int cx, int y, int rx, int ry, int strength)\n{",
        "void can_shadow(int cx, int y, int rx, int ry, int strength)\n{\n    if (g_prewarm_only) return;",
    )
    can = edit(
        can,
        '''/* ---- backdrops: light worked out every 8 px and stepped in between, as the original ---- */
static int stage_floor, stage_spot;
static int stage_lv(int x, int y)
{
    int dx = x - 360, lv, F = stage_floor;
    if (y < F - 6) { int dy = (y - stage_spot) * 3 / 2, d2 = (dx * dx + dy * dy) >> 4, spot = d2 < 9000 ? (9000 - d2) * (9000 - d2) / 9000 * LV12(20) / 9000 : 0; lv = LV12(10) + spot + (F - y) * LV12(3) / F; }
    else { int dy = (y - (F + 4)) * 5, d2 = (dx * dx + dy * dy) >> 4, pool = d2 < 7000 ? (7000 - d2) * LV12(13) / 7000 : 0, fall = clampi((y - F) * LV12(6) / 60, 0, LV12(6));
        lv = LV12(13) + pool - fall; if (y > F + 40) lv = lv * (SCR_H - y) / (SCR_H - F - 40); lv = clampi(lv, LV12(4), LV_MAX); }
    if (y >= F - 6 && y < F + 2) { int a = y - (F - 2); if (a < 0) a = -a; lv = lv * (256 - (4 - a) * 10) / 256; }
    return lv;
}
static int plain_lv(int x, int y) { int dx = (x - 360) * 2 / 3, dy = y - 40, d2 = (dx * dx + dy * dy) >> 6; return LV12(9) + (d2 < 2400 ? (2400 - d2) * LV12(9) / 2400 : 0); }
extern u32 ui_bg_alpha(void);
static void backdrop(int (*fn)(int, int))
{
    int y0, y1; if (!ready) ramps_init(); if (!g_rows(&y0, &y1)) return;
    u32 a = ui_bg_alpha();
    for (int y = y0; y < y1; y++) {
        u32 *row = g_row(y); int p1 = fn(0, y) * 16;
        for (int x = 0; x < SCR_W; x += 8) {
            int p0 = p1; p1 = fn(x + 8, y) * 16; int p = p0, dp = (p1 - p0) >> 3;
            int lv = (p0 + p1) >> 5; u32 c = ramp_tab[0][lv >= LV_MAX ? 255 : lv >> 4];     /* the light hardly changes across 8 px: one colour per step */
            if (a < 255) c = (a << 24) | (((c & 0xff00ffu) * a >> 8) & 0xff00ffu) | (((c & 0xff00u) * a >> 8) & 0xff00u);
            u32 *q = row + x; q[0] = c; q[1] = c; q[2] = c; q[3] = c; q[4] = c; q[5] = c; q[6] = c; q[7] = c; (void)dp; (void)p;
        }
    }
}
void can_stage(int floor_y, int spot_y) { stage_floor = floor_y; stage_spot = spot_y; backdrop(stage_lv); }
void can_backdrop(void) { backdrop(plain_lv); }''',
        '''/* ---- backdrops: fast row-hoisted fixed-point evaluation (no per-step division or indirect call) ---- */
extern u32 ui_bg_alpha(void);
static inline u32 bg_colour(int idx, u32 a, int *prev_idx, u32 *prev_c)
{
    if (idx > 255) idx = 255; else if (idx < 0) idx = 0;
    if (idx == *prev_idx) return *prev_c;
    *prev_idx = idx;
    u32 c = ramp_tab[0][idx];
    if (a < 255u) c = (a << 24) | (((c & 0xff00ffu) * a >> 8) & 0xff00ffu) | (((c & 0xff00u) * a >> 8) & 0xff00u);
    *prev_c = c;
    return c;
}
void can_stage(int floor_y, int spot_y)
{
    if (g_prewarm_only) return;
    int y0, y1; if (!ready) ramps_init(); if (!g_rows(&y0, &y1)) return;
    u32 a = ui_bg_alpha();
    int F = floor_y, prev_idx = -1; u32 prev_c = 0;
    for (int y = y0; y < y1; y++) {
        u32 *row = g_row(y);
        int seam = (y >= F - 6 && y < F + 2) ? (256 - (4 - (y >= F - 2 ? y - (F - 2) : (F - 2) - y)) * 10) : 256;
        if (y < F - 6) {
            int dy = (y - spot_y) * 3 / 2, dy2 = dy * dy;
            int base = LV12(10) + (F - y) * LV12(3) / F;
            int d2 = (360 * 360 + dy2) >> 4;
            int lv1 = base + (d2 < 9000 ? ((((9000 - d2) * 1864) >> 16) * (((9000 - d2) * 1864) >> 16) * LV12(20) >> 16) : 0);
            for (int x = 0; x < SCR_W; x += 8) {
                int lv0 = lv1, dx = x + 8 - 360;
                d2 = (dx * dx + dy2) >> 4;
                if (d2 < 9000) { int t = ((9000 - d2) * 1864) >> 16; lv1 = base + ((t * t * LV12(20)) >> 16); }
                else lv1 = base;
                int lv = (lv0 + lv1) >> 1;
                if (seam < 256) lv = (lv * seam) >> 8;
                u32 c = bg_colour(lv >> 4, a, &prev_idx, &prev_c);
                u32 *q = row + x; q[0] = c; q[1] = c; q[2] = c; q[3] = c; q[4] = c; q[5] = c; q[6] = c; q[7] = c;
            }
        } else {
            int dy = (y - (F + 4)) * 5, dy2 = dy * dy;
            int fall = clampi((y - F) * LV12(6) / 60, 0, LV12(6));
            int base = LV12(13) - fall;
            int fade_num = (y > F + 40) ? (SCR_H - y) : 0, fade_den = SCR_H - F - 40;
            int fade_mul = (fade_num > 0 && fade_den > 0) ? (fade_num << 12) / fade_den : 4096;
            int d2 = (360 * 360 + dy2) >> 4;
            int lv1 = base + (d2 < 7000 ? (((7000 - d2) * 1947) >> 16) : 0);
            if (y > F + 40) lv1 = (lv1 * fade_mul) >> 12;
            lv1 = clampi(lv1, LV12(4), LV_MAX);
            if (seam < 256) lv1 = (lv1 * seam) >> 8;
            for (int x = 0; x < SCR_W; x += 8) {
                int lv0 = lv1, dx = x + 8 - 360;
                d2 = (dx * dx + dy2) >> 4;
                lv1 = base + (d2 < 7000 ? (((7000 - d2) * 1947) >> 16) : 0);
                if (y > F + 40) lv1 = (lv1 * fade_mul) >> 12;
                lv1 = clampi(lv1, LV12(4), LV_MAX);
                if (seam < 256) lv1 = (lv1 * seam) >> 8;
                int lv = (lv0 + lv1) >> 1;
                u32 c = bg_colour(lv >> 4, a, &prev_idx, &prev_c);
                u32 *q = row + x; q[0] = c; q[1] = c; q[2] = c; q[3] = c; q[4] = c; q[5] = c; q[6] = c; q[7] = c;
            }
        }
    }
}
void can_backdrop(void)
{
    if (g_prewarm_only) return;
    int y0, y1; if (!ready) ramps_init(); if (!g_rows(&y0, &y1)) return;
    u32 a = ui_bg_alpha();
    int prev_idx = -1; u32 prev_c = 0;
    for (int y = y0; y < y1; y++) {
        u32 *row = g_row(y);
        int dy = y - 40, dy2 = dy * dy;
        int d2 = (240 * 240 + dy2) >> 6;
        int lv1 = LV12(9) + (d2 < 2400 ? (((2400 - d2) * 3932) >> 16) : 0);
        for (int x = 0; x < SCR_W; x += 8) {
            int lv0 = lv1;
            int dx = ((x + 8 - 360) * 21845) >> 15;
            d2 = (dx * dx + dy2) >> 6;
            lv1 = LV12(9) + (d2 < 2400 ? (((2400 - d2) * 3932) >> 16) : 0);
            int lv = (lv0 + lv1) >> 1;
            u32 c = bg_colour(lv >> 4, a, &prev_idx, &prev_c);
            u32 *q = row + x; q[0] = c; q[1] = c; q[2] = c; q[3] = c; q[4] = c; q[5] = c; q[6] = c; q[7] = c;
        }
    }
}''',
    )
    (output / "can_g100d_generated.c").write_text(can, encoding="utf8")

    # Collect all IC_* icons referenced by the G100D port sources and pack assets
    sim_dir = Path(__file__).resolve().parent
    icon_sources = [
        output / "menu_g100d_generated.inc",
        output / "ui_g100d_generated.c",
        sim_dir / "menu_g100d_port.c",
        sim_dir / "pages_g100d.c",
        sim_dir / "feat_g100d.c",
        sim_dir / "s9_g100d.c",
    ]
    used_icons = set()
    for src_path in icon_sources:
        if src_path.is_file():
            used_icons.update(re.findall(r"\bIC_[A-Z0-9_]+\b", src_path.read_text(encoding="utf8")))
    used_icons.discard("IC_COUNT")
    pack_assets(upstream / "assets.c", output / "assets.c", used_icons=used_icons)

