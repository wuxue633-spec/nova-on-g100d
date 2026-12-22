"""Build a local copy of the V9.083 platform with the menu slice shared by the test and nova_task."""
def port(s):
 def edit(old,new):
  nonlocal s
  assert s.count(old)==1,old
  s=s.replace(old,new)
 edit('#include "menu.h"','''#include "menu.h"
#include "s9menu.h"
#define GKEY_SHUTTER_HALF 0x00000100u
#define GKEY_SHUTTER_FULL 0x00000200u
static volatile u32 g_shutter_exit;
static volatile u32 g_open_mode; /* 1=S9 menu (short MENU), 2=classic NOVA (hold combo) */
static u32 g_ui_hook_ok;
typedef int (*gd_send_fn_t)(u32,u32,u32,u32,u32,u32,u32,u32);
typedef void (*gd_disp_fn_t)(const u32*);
typedef int (*gd_req_fn_t)(int,int,int,int);
extern gd_req_fn_t volatile gd_worker;
extern gd_send_fn_t volatile gd_ui_send;
extern gd_disp_fn_t volatile gd_ui_orig;
extern void gd_ui_msg_hook(const u32*);
extern int gd_ui_exec(int,int,int,int);
extern int gd_runtime_init(void);
extern int gd_enqueue(u32,u32,u32,u32,u32);
static char g_chip_prev[80];
static int g_chip_prev_k;
/* GX80 disp.c-style frame-boundary display ownership state machine */
enum { DISP_STOCK = 0, DISP_FREEZING = 1, DISP_OWN = 2, DISP_RELEASING = 3 };
static volatile u32 g_disp_st, g_gui_in, g_disp_rel, g_rel_app0, g_rel_t0;
static volatile u32 g_heartbeat;
static void restore_stock_fb_if_needed(void);
static void vis_reapply_lcd(void);
static void gd_wait_gui(void)
{
    for (int i = 0; i < 400 && g_gui_in; i++) { g_heartbeat = 0u; dly_tsk(1); }
}
void gd_font_yield(void)
{
    g_heartbeat = 0u;
    dly_tsk(1);
}
static void gd_disp_own(void)
{
    if (g_disp_st == DISP_OWN) {
        if (g_disp_rel) { g_disp_rel = 0u; __asm__ volatile("dmb sy" ::: "memory"); gd_wait_gui(); }
        if (g_disp_st == DISP_OWN) return;
    }
    if (g_disp_st == DISP_RELEASING) gd_wait_gui();
    g_disp_st = DISP_FREEZING;
    __asm__ volatile("dmb sy" ::: "memory");
    gd_wait_gui();
    g_disp_st = DISP_OWN;
    __asm__ volatile("dmb sy" ::: "memory");
}
static void gd_disp_release(u32 kind)
{
    if (g_disp_st != DISP_OWN || g_disp_rel) return;
    g_rel_app0 = *(volatile u32 *)0x06A41D8Cu;
    g_rel_t0 = p_ticks();
    __asm__ volatile("dmb sy" ::: "memory");
    g_disp_rel = kind;
    __asm__ volatile("dmb sy" ::: "memory");
}
static void gd_disp_poll(void)
{
    if (g_disp_st == DISP_OWN && g_disp_rel && (p_ticks() - g_rel_t0) >= 160u) {
        g_disp_st = DISP_RELEASING;
        __asm__ volatile("dmb sy" ::: "memory");
        gd_wait_gui();
        restore_stock_fb_if_needed();
        g_disp_rel = 0u;
        g_disp_st = DISP_STOCK;
        __asm__ volatile("dmb sy" ::: "memory");
        vis_reapply_lcd();
    }
}''')
 edit('''void disp_vis_pre(u32 *v)
{
    if (!v || g_heartbeat > 150u) return;
    if (g_state.menu_open && !menu_compact() && v[0] <= 1u && v[1]) {
        v[4] = 0u; v[5] = 0u; v[6] = 0u;
        v[8] = 0u; v[9] = 0u;
    }
}''', '''void disp_vis_pre(u32 *v)
{
    if (!v || g_heartbeat > 150u) return;
    if ((g_state.menu_open || g_disp_st != DISP_STOCK) && !menu_compact() && v[0] <= 1u && v[1]) {
        v[4] = 0u; v[5] = 0u; v[6] = 0u;
        v[8] = 0u; v[9] = 0u;
    }
}''')
 edit('''    if (g_heartbeat > 150u) return 0u;
    if (g_state.menu_open) {
        u16 fidx = 0u;
        get_lcd_fbs(0, 0, &fidx);
        if (idxp) *idxp = (u32)fidx;
        return 1u;
    }
    restore_stock_fb_if_needed();''', '''    g_gui_in = 1u;
    __asm__ volatile("dmb sy" ::: "memory");
    if (g_heartbeat > 150u) {
        g_disp_rel = 0u; g_disp_st = DISP_STOCK;
        g_gui_in = 0u;
        return 0u;
    }
    if (g_disp_st != DISP_STOCK) {
        int go = 0;
        if (g_disp_st == DISP_OWN && g_disp_rel) {
            if (g_disp_rel == 2u) go = (*(volatile u32 *)0x06A41D8Cu != g_rel_app0) || (g_ticks_ms - g_rel_t0 >= 120u);
            else go = 1;
        }
        if (!go) {
            u16 fidx = 0u;
            get_lcd_fbs(0, 0, &fidx);
            if (idxp) *idxp = (u32)fidx;
            __asm__ volatile("dmb sy" ::: "memory");
            g_gui_in = 0u;
            return 1u;
        }
        g_disp_st = DISP_RELEASING;
        __asm__ volatile("dmb sy" ::: "memory");
        /* GX80 disp_swap_post: perform real swap first, update fidx, wait 34ms (2 vsyncs), then copy stock frame & restore overlays */
        ((u32 (*)(void *, u32 *))0x054F3253u)(eglsurf, idxp);
        if (idxp) {
            u32 mgr = *(volatile u32 *)(G100D_UI_LCD_MGR_RAM + 0x2Cu);
            if (mgr >= 0x04000000u && mgr < 0x10000000u && !(mgr & 3u) &&
                *(volatile u32 *)(mgr + 4u) == (u32)eglsurf) {
                *(volatile u16 *)(mgr + 0x0Eu) = (u16)*idxp;
            }
        }
        dly_tsk(34);
        restore_stock_fb_if_needed();
        g_disp_rel = 0u;
        g_disp_st = DISP_STOCK;
        __asm__ volatile("dmb sy" ::: "memory");
        g_need_vis_sync = 0u;
        vis_reapply_lcd();
        g_gui_in = 0u;
        return 1u;
    } else if (g_state.menu_open) {
        u16 fidx = 0u;
        get_lcd_fbs(0, 0, &fidx);
        if (idxp) *idxp = (u32)fidx;
        g_gui_in = 0u;
        return 1u;
    } else {
        restore_stock_fb_if_needed();
    }''')
 edit('''    return 0u;
}

/* ---- Trampoline 6: touch_af_should_swallow''', '''    __asm__ volatile("dmb sy" ::: "memory");
    g_gui_in = 0u;
    return 0u;
}

/* ---- Trampoline 6: touch_af_should_swallow''')
 edit('''static void vis_reapply_lcd(void)
{
    if (!g_state.vis_hook_ok) return;
    u32 ctx = 0u;
    vis_lock13_acq(0x13u, &ctx);
    vis_reapply_fw(0u, 0u, 1u);
    vis_lock13_rel(0x13u, &ctx);
}''', '''static void vis_reapply_lcd(void)
{
    if (!g_state.vis_hook_ok) return;
    g_heartbeat = 0u;
    u32 ctx = 0u;
    vis_lock13_acq(0x13u, &ctx);
    vis_reapply_fw(0u, 0u, 1u);
    vis_lock13_rel(0x13u, &ctx);
    g_heartbeat = 0u;
}''')
 edit('''    u32 *osd = (u32 *)front;
    int sent_tiles = 0;
    int max_y = (top_only && g_hash_valid) ? (BAND_H * 2) : SCR_H;
    for (int y0 = 0, i = 0; y0 < max_y; y0 += BAND_H, i++) {
        if (!g_state.menu_open) { g_hash_valid = 0; return sent_tiles; }
        int bh = (y0 + BAND_H <= SCR_H) ? BAND_H : (SCR_H - y0);
        g_band(g_band_buf, y0, bh);
        menu_draw();
        u32 th[4];
        band_tile_hashes(g_band_buf, bh, th);
        int dy0 = (y0 * 4) / 3;
        int t = 0;
        while (t < 4) {
            if (g_hash_valid && s_tile_hash[i][t] == th[t]) { t++; continue; }
            int t0 = t;
            while (t < 4 && (!g_hash_valid || s_tile_hash[i][t] != th[t])) {
                s_tile_hash[i][t] = th[t];
                t++;
            }
            /* scale43_band_x scales & flushes ONLY dirty 240-px tiles (exact 64B cache-line aligned!) */
            scale43_band_x(g_band_buf, bh, t0 * 180, t * 180, osd, dy0, (int)G100D_OSD_STRIDE, scale_a, scale_b, 1);
            sent_tiles += (t - t0);
        }
    }''', '''    u32 *osd = (u32 *)front;
    int sent_tiles = 0;
    int max_y = (top_only && g_hash_valid) ? (BAND_H * 2) : SCR_H;
    for (int y0 = 0, i = 0; y0 < max_y; y0 += BAND_H, i++) {
        if (!g_state.menu_open) { g_hash_valid = 0; return sent_tiles; }
        int bh = (y0 + BAND_H <= SCR_H) ? BAND_H : (SCR_H - y0);
        g_band(g_band_buf, y0, bh);
        menu_draw();
        u32 th[4];
        band_tile_hashes(g_band_buf, bh, th);
        int dy0 = (y0 * 4) / 3;
        int t = 0;
        while (t < 4) {
            if (g_hash_valid && s_tile_hash[i][t] == th[t]) { t++; continue; }
            int t0 = t;
            while (t < 4 && (!g_hash_valid || s_tile_hash[i][t] != th[t])) {
                s_tile_hash[i][t] = th[t];
                t++;
            }
            scale43_band_x(g_band_buf, bh, t0 * 180, t * 180, osd, dy0, (int)G100D_OSD_STRIDE, scale_a, scale_b, 1);
            sent_tiles += (t - t0);
        }
    }''')
 edit('''    char ctxt[80];
    int ck = feat_chip_text(ctxt);
    if (!ck) {
        g_chip_ready = 0u;
        return;
    }''', '''    char ctxt[80];
    int ck = feat_chip_text(ctxt);
    if (!ck) {
        g_chip_ready = 0u;
        g_chip_prev_k = 0;
        return;
    }
    if (g_chip_ready && ck == g_chip_prev_k) {
        int same = 1;
        for (int i = 0; i < 80; i++) {
            if (ctxt[i] != g_chip_prev[i]) { same = 0; break; }
            if (!ctxt[i]) break;
        }
        if (same) return;
    }
    g_chip_prev_k = ck;
    for (int i = 0; i < 80; i++) { g_chip_prev[i] = ctxt[i]; if (!ctxt[i]) break; }''')
 edit('    unhook_bl_hook(G100D_LUT_HOOK_RAM,    0xF7FFu, 0xFAD7u, (u32)&lut_apply_tramp);', '''    unhook_bl_hook(G100D_LUT_HOOK_RAM,    0xF7FFu, 0xFAD7u, (u32)&lut_apply_tramp);
    gd_worker = 0; gd_ui_send = 0;
    unhook_bl_hook(0x04C37C28u, 0xF7FFu, 0xFF2Fu, (u32)&gd_ui_msg_hook);
    g_ui_hook_ok = 0u;''')
 edit('''    if (g_state.menu_open) {
        u32 edge = held & ~g_prev_held;''', '''    if (g_state.menu_open) {
        if (held & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL)) {
            g_shutter_exit = 1u;
            g_wait_release = 0u;
            g_hold_active = 0u;
            g_prev_held = held;
            kbuf[1] = held & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL);
            kbuf[3] = kbuf[3] & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL);
            return;
        }
        u32 edge = held & ~g_prev_held;''')
 edit('''    g_prev_held = held;
    if (g_wait_release) {
        kbuf[1] = 0u;
        kbuf[3] = 0u;
        if (held == 0u) g_wait_release = 0u;
        return;
    }

    /* Open combo: 0=Hold MENU(CENTER), 1=Hold DISP (default), 2=Hold Fn1 */
    u32 trig = (cfg.open_combo == 0) ? GKEY_CENTER : (cfg.open_combo == 2 ? GKEY_FN1 : GKEY_DISP);
    if (held == trig) {
        if (!g_hold_active) { g_hold_active = 1u; g_hold_t0 = g_ticks_ms; }
    } else {
        g_hold_active = 0u;
    }''', '''    u32 prev = g_prev_held;
    g_prev_held = held;
    if (g_wait_release) {
        kbuf[1] = 0u;
        kbuf[3] = 0u;
        if (held == 0u) g_wait_release = 0u;
        return;
    }

    /* S9: short MENU on live view (APP==1) opens S9 menu; hold combo opens classic NOVA. */
    u32 trig = (cfg.open_combo == 0) ? GKEY_CENTER : (cfg.open_combo == 2 ? GKEY_FN1 : GKEY_DISP);
    int s9_ready = s9_enabled && !s9_native_active() && !p_recording() && (*(volatile u32 *)0x06A41D8Cu == 1u);
    if (s9_ready && trig != GKEY_CENTER && (held & ~prev & GKEY_CENTER)) {
        g_open_mode = 1u;
        g_wait_release = 1u;
        g_hold_active = 0u;
        kbuf[1] = 0u;
        kbuf[3] = 0u;
        return;
    }
    if (held == trig) {
        if (!g_hold_active) { g_hold_active = 1u; g_hold_t0 = g_ticks_ms; }
        if (s9_ready && trig == GKEY_CENTER) { kbuf[1] = 0u; kbuf[3] = 0u; }
    } else {
        if (g_hold_active && s9_ready && trig == GKEY_CENTER && held == 0u) {
            g_open_mode = 1u;
            kbuf[1] = 0u;
            kbuf[3] = 0u;
        }
        g_hold_active = 0u;
    }''')
 edit('static u32 scale_b[960];', 'static u32 scale_b[960] FAR;')
 edit('lut_bake_final(g_lut_tmp)', 'lut_bake_final(g_lut_tmp, (u8 *)scale_b)')
 edit('    ensure_disp_hook();\n\n    if (!p_recording()) jpeg_attach();', '''    ensure_disp_hook();
    if (!g_ui_hook_ok) {
        gd_ui_orig = (gd_disp_fn_t)0x04C37A8Bu;
        gd_ui_send = (gd_send_fn_t)0x04E1DCC1u;
        gd_worker  = gd_ui_exec;
        __asm__ volatile("dmb sy" ::: "memory");
        if (install_bl_hook(0x04C37C28u, 0xF7FFu, 0xFF2Fu, (u32)&gd_ui_msg_hook)) {
            g_ui_hook_ok = 1u;
        } else {
            gd_worker = 0; gd_ui_send = 0; gd_ui_orig = 0;
        }
    }

    if (!p_recording()) jpeg_attach();''')
 edit('(void)f; (void)a; (void)b; (void)c; (void)d; return -1;', 'return gd_enqueue(f,a,b,c,d);')
 edit('    g_init(g_band_buf);','''    /* Reject a mismatched or uninitialised font/menu runtime before installing hooks. */
    if(!gd_runtime_init()){
        boot_marker_write("unavailable\\n");
        for(;;)nova_sleep(500);
    }
    g_init(g_band_buf);''')
 edit('    pages_init();','    pages_init();\n    s9_init();')
 i=s.index('        /* Open NOVA menu on >= 550ms')
 j=s.index('        } else {\n            if (menu_is_open())',i)
 body=s[i:j].replace('continue;','return 1;')
 body=body.replace('if (!g_state.menu_open && g_hold_active &&', '''int resume=s9_native_poll(g_ticks_ms);
        u32 om=g_open_mode;
        if(s9_native_active()){g_hold_active=0;om=g_open_mode=0;}
        if (resume || om || (!g_state.menu_open && g_hold_active &&''').replace('>= 550u) {','>= 550u)) {')
 body=body.replace('            g_wait_release = 1u;','            if (g_prev_held) g_wait_release = 1u;')
 body=body.replace('            nova_sleep(20); /* let any in-flight disp_swap finish reading chip slot */\n            can_lease(1);\n            menu_open();','''            nova_sleep(20); /* let any in-flight disp_swap finish reading chip slot */
            can_lease(1);
            g_open_mode=0u;
            if(!resume){ if(om==1u)menu_open(); else menu_open_classic(); }
            else {
                g_kq_tail=g_kq_head;
                g_tq_tail=g_tq_head;
            }''')
 body=body.replace('            g_need_vis_sync = 1u;\n            g_ui_dirty = 1u;','''            g_need_vis_sync = 1u;
            g_ui_dirty = 1u;''')
 body=body.replace('            g_hash_valid = 0;\n            g_state.menu_open = 1u;','            g_hash_valid = 0;\n            gd_disp_own();\n            g_state.menu_open = 1u;')
 body=body.replace('            if (!menu_is_open()) {\n                g_state.menu_open = 0u;','            if (!menu_is_open()) {\n                u32 rk = s9_native_active() ? 2u : 1u;\n                g_state.menu_open = 0u;\n                gd_disp_release(rk);')
 body=body.replace('                g_wait_release = 1u;','                if (g_prev_held) g_wait_release = 1u;')
 body=body.replace('while (g_kq_tail != g_kq_head)', 'while (menu_is_open() && g_kq_tail != g_kq_head)')
 body=body.replace('            if (g_need_vis_sync) {','            if (menu_is_open() && g_need_vis_sync) {')
 body=body.replace('                int sent_tiles = render_nova_front(keepalive);','                int sent_tiles = menu_is_open()?render_nova_front(keepalive):0;')
 s=s[:i]+'        if (!gd_menu_step()) {\n            gd_disp_poll();\n'+s[j+len('        } else {\n'):]
 edit('            nova_sleep(25);', '            nova_sleep(25);')
 edit('''            if (g_need_vis_sync) {
                g_need_vis_sync = 0u;
                vis_reapply_lcd();
            }
            if (g_need_restore_fb) {
                restore_stock_fb_if_needed();
            }

            /* Update double-buffered boot/status chip sprite */
            update_boot_chip_sprite();''', '''            if (g_disp_st == DISP_STOCK) {
                if (g_need_vis_sync) {
                    g_need_vis_sync = 0u;
                    vis_reapply_lcd();
                }
                if (g_need_restore_fb) {
                    restore_stock_fb_if_needed();
                }
                /* Update double-buffered boot/status chip sprite */
                update_boot_chip_sprite();
            }''')
 edit('    u32 last_draw = 0u;','    last_draw = 0u;')
 edit('static void nova_task(u32 exinf)', '''static u32 last_draw;
__attribute__((noinline)) int gd_menu_step(void)
{
        if (g_shutter_exit) {
            g_shutter_exit = 0u;
            if (menu_is_open()) menu_close();
            g_state.menu_open = 0u;
            g_kq_tail = g_kq_head;
            g_tq_tail = g_tq_head;
            can_lease(0);
            g_hash_valid = 0;
            g_need_restore_fb = 1u;
            g_need_vis_sync = 1u;
            gd_disp_release(1u);
            return 0;
        }
'''+body+'''
            return 1;
        }
        return 0;
}
static void nova_task(u32 exinf)''')
 return s

