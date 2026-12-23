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
        ('g_textb_fit(&F_SM, x, 154, b, C_TEXT2, 0, 360);',
         '''g_textb_fit(&F_SM, x, 154, b, C_TEXT2, 0, 360);
    if (f) g_textb_fit(&F_XS, x, 212, shelf_names[shelf_of(f)], C_TEXT3, 0, 360);'''),
    ]
    for old, new in changes:
        menu = edit(menu, old, new)
    # Pure animation & responsiveness tuning (no UI layout changes)
    anim_changes = [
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
        ('if (s == SC_HOME) { spring_step(&home_spin, 0, dt, 90, 70); if (cfg.look) can_want(cfg.look); }',
         'if (s == SC_HOME) { spring_step(&home_spin, 0, dt, 160, 82); if (cfg.look) can_want(cfg.look); }'),
        ('if (!(tc.down && tc.drag && tc.mode == 2)) spring_step(&sh_pos, goal, dt, 210, 86);',
         'sh_pos.x = sh_target << 16; sh_pos.v = 0;'),
        ('spring_step(&sh_drop, 0, dt, 260, 90);',
         'sh_drop.x = 0; sh_drop.v = 0; spring_step(&sh_in_sc, 256 << 16, dt, 460, 90); spring_step(&sh_in_rot, 0, dt, 420, 90);'),
        ('if (s == SC_SHELF) m |= sh_pos.v != 0 || sh_pos.x != (sh_target << 16) || sh_drop.x != 0 || sh_loading;',
         'if (s == SC_SHELF) m |= sh_pos.v != 0 || sh_pos.x != (sh_target << 16) || sh_drop.x != 0 || sh_loading || sh_in_sc.v != 0 || (sh_in_sc.x >> 16) != 256 || sh_in_rot.v != 0 || ABS(sh_in_rot.x) > 48;'),
        ('static void shelf_step(int d) { int t = sh_target + d; if (t < 0) { sh_nudge = -1; return; } if (t >= sh_n) { sh_nudge = 1; return; } sh_target = t; }',
         'static void shelf_step(int d) { int t = sh_target + d; if (t < 0 || t >= sh_n) return; ui_toast_show("", 0, now); sh_target = t; sh_pos.x = t << 16; sh_pos.v = 0; sh_in_sc.x = 246 << 16; sh_in_sc.v = 0; sh_in_rot.x = (d > 0 ? -Q16(1) : Q16(1)) / 22; sh_in_rot.v = 0; }'),
        ('if (f == cfg.look && f) { load_film(0); menu_toast("Film unloaded: camera style", 1500); return; }',
         'if (f == cfg.look && f) { load_film(0); menu_toast("Film unloaded: camera style", 450); return; }'),
        ('if (dt_film == cfg.look && dt_film) { load_film(0); menu_toast("Film unloaded: camera style", 1500); } else { load_film(dt_film); menu_toast("Loaded", 1200); }',
         'if (dt_film == cfg.look && dt_film) { load_film(0); menu_toast("Film unloaded: camera style", 450); } else { load_film(dt_film); menu_toast("Loaded", 450); }'),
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
        ('static int iris_on(void) { return now - opened_at < 380; }',
         'static int iris_on(void) { return now - opened_at < 220; }'),
        ('if (iris_on()) { int t = (int)(now - opened_at); ui_iris(ease_out(clamp12(t, 380)), 2000 + t * 9); }',
         'if (iris_on()) { int t = (int)(now - opened_at); ui_iris(ease_out(clamp12(t, 220)), 2000 + t * 12); }'),
    ]
    for old, new in anim_changes:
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
    ui = edit(ui, 'void ui_press_fill(int x, int y, int w, int h, int r) { g_rrect(x, y, w, h, r, ALPHA(ui_gray(200), 40)); }',
              'void ui_press_fill(int x, int y, int w, int h, int r) { g_rrect(x, y, w, h, r, ALPHA(ui_gray(200), 18)); }')
    ui = edit(ui, 'toast_len = ms < 900 ? 900 : ms;', 'toast_len = ms < 350 ? 350 : ms;')
    ui = edit(ui, 'int in = ease_out(clamp12((int)t, 180)), out = clamp12((int)(toast_len - t), 300)',
              'int in = ease_out(clamp12((int)t, 90)), out = clamp12((int)(toast_len - t), 140)')
    (output / "ui_g100d_generated.c").write_text(ui, encoding="utf8")

