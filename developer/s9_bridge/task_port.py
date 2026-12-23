"""Build a local copy of the V9.083 platform with the menu slice shared by the test and nova_task."""
def port(s):
 def edit(old,new):
  nonlocal s
  assert s.count(old)==1,old
  s=s.replace(old,new)
 edit('#include "menu.h"','''#include "menu.h"
#include "s9menu.h"
#include "scale43_fast.h"
extern u32 __far_ldr_start[];
extern u32 __far_ldr_end[];
extern int g_prewarm_only;
extern volatile u32 g_text_cut;
static volatile u32 g_need_prewarm;
#define GKEY_SHUTTER_HALF 0x00000100u
#define GKEY_SHUTTER_FULL 0x00000200u
static volatile u32 g_shutter_exit;
static volatile u32 g_open_mode; /* 1=S9 menu (short MENU), 2=classic NOVA (hold combo) */
static volatile u32 g_replay_bits, g_replay_scans;
static u32 g_ui_hook_ok;
extern void g100d_og_poll(void);
extern void g100d_vlog_poll(void);
int g100d_is_4kphoto(void)
{
    return (((*(volatile u16 *)0x08662A3Cu & 0x0200u) != 0u) ||
            (*(volatile u8 *)0x0865FA10u != 0u));
}
int g100d_rec_fmt_is_mp4(void)
{
    return (*(volatile u8 *)0x08662A26u == 5u);
}
int g100d_native_vlog(void)
{
    u8 ps = *(volatile u8 *)0x0865F434u;
    if (ps == 0x0Eu) return 1;
    if (ps >= 7u && ps <= 10u) return (*(volatile u8 *)0x0865F43Eu == 0x0Eu);
    return 0;
}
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
 edit('#define BAND_H            12', '#define BAND_H            24')
 edit('''    for (u32 *p = __bss_start; p < __bss_end; p++) *p = 0u;
    for (u32 *p = __far_start; p < __far_end; p++) *p = 0u;''', '''    for (u32 *p = __bss_start; p < __bss_end; p++) *p = 0u;
    for (u32 *p = __far_start; p < __far_end; p++) *p = 0u;
    for (u32 *p = __far_ldr_start; p < __far_ldr_end; p++) *p = 0u;''')
 edit('''static void nova_sleep(u32 ms)
{
    g_heartbeat = 0u;
    dly_tsk(ms);
    g_heartbeat = 0u;
    g_ticks_ms += ms;
}''', '''static u32 g_hw_t_prev, g_hw_t_rem;
static int g_hw_t_ok;
/* G100D V1.5 hardware free-running 1.6875 MHz down-counter (0x04E374B4(1): *(0x06A4C3B4)+4).
 * Exact 1687.5 ticks/ms (verified in rtc_msec_ctrl.c @0x04B98B80 & 1ms loop @0x04B750D6).
 * Returns 1 when live hardware timer advanced g_ticks_ms; 0 in Unicorn or on wrap/suspend fallback. */
static __attribute__((noinline)) int g100d_hw_sync_ticks(void)
{
    if (!g_task_id) return 0; /* Only access MMIO timer when running inside live RTOS nova_task */
    u32 reg_base = *(volatile u32 *)0x06A4C3B4u;
    if (reg_base != 0x7F020020u) return 0;
    u32 now = *(volatile u32 *)(reg_base + 4u);
    if (!g_hw_t_ok) { g_hw_t_prev = now; g_hw_t_rem = 0u; g_hw_t_ok = 1; return 0; }
    u32 diff = g_hw_t_prev - now;
    if (diff == 0u) return 0;
    g_hw_t_prev = now;
    if (diff > 500u * 1688u) { g_hw_t_rem = 0u; return 0; }
    u32 acc = g_hw_t_rem + (diff << 1);
    u32 ms  = acc / 3375u;
    g_hw_t_rem = acc - ms * 3375u;
    g_ticks_ms += ms;
    return 1;
}
static void nova_sleep(u32 ms)
{
    g_heartbeat = 0u;
    dly_tsk(ms);
    g_heartbeat = 0u;
    if (!g100d_hw_sync_ticks()) g_ticks_ms += ms;
}''')
 edit('''                menu_tick(now);
                int sent = render_nova_front();
                /* Account for real render time (~1.5 ms/band) so spring physics stay snappy 1:1 real-time! */
                u32 r_ms = ((u32)sent * 3u) >> 1;
                if (r_ms > 45u) r_ms = 45u;
                g_ticks_ms += r_ms;''', '''                g100d_hw_sync_ticks();
                now = g_ticks_ms;
                menu_tick(now);
                int sent = render_nova_front(!g_ui_dirty && !anim);
                if (!g100d_hw_sync_ticks()) {
                    /* Fallback only when hw timer is absent (e.g. Unicorn emulator) */
                    u32 r_ms = (u32)sent * 2u;
                    if (r_ms > 40u) r_ms = 40u;
                    g_ticks_ms += r_ms;
                }''')
 edit('if (lut_bake_final(g_lut_tmp)) {', 'if (lut_bake_final(g_lut_tmp, (u8 *)scale_a)) {')
 edit('g_ticks_ms - g_last_input >= 4000u;', 'g_ticks_ms - g_last_input >= 600u;')
 edit('''            for (int k = 0; k < 10; k++) {
                update_boot_chip_sprite();
                nova_sleep(30);
            }''', '''            for (int k = 0; k < 4; k++) {
                update_boot_chip_sprite();
                nova_sleep(25);
            }''')
 edit('''static void osd_flush_rows(u32 fb, int y0, int h)
{
    for (int y = y0; y < y0 + h; y++) {
        dcache_clean((void *)(fb + (u32)y * G100D_OSD_STRIDE * 4u), G100D_SCR_W * 4u);
    }
}''', '''static __attribute__((noinline, optimize("O2"))) void osd_flush_rows(u32 fb, int y0, int h)
{
    for (int y = y0; y < y0 + h; y++) {
        u32 p = fb + (u32)y * G100D_OSD_STRIDE * 4u;
        u32 end = p + G100D_SCR_W * 4u;
        for (; p < end; p += 64u) {
            __asm__ volatile("mcr p15, 0, %0, c7, c10, 1" :: "r"(p) : "memory");
        }
    }
    __asm__ volatile("dsb sy" ::: "memory");
}''')
 edit('static int render_nova_front(void)', 'static int render_nova_front(int top_only)')
 edit('''    u32 *osd = (u32 *)front;
    int sent = 0;
    for (int y0 = 0, i = 0; y0 < SCR_H; y0 += BAND_H, i++) {
        if (!g_state.menu_open) { g_hash_valid = 0; return sent; }
        g_band(g_band_buf, y0, BAND_H);
        menu_draw();
        u32 hs = g_band_hash();
        if (g_hash_valid && s_band_hash[i] == hs) continue;
        s_band_hash[i] = hs;
        int dy0 = (y0 * 4) / 3;
        int dh  = (BAND_H * 4) / 3;
        scale43_band(g_band_buf, BAND_H, osd, dy0, (int)G100D_OSD_STRIDE, scale_a, scale_b, 1);
        osd_flush_rows(front, dy0, dh);
        sent++;
    }''', '''    u32 *osd = (u32 *)front;
    if ((g_need_prewarm || !g_hash_valid) && g_state.menu_open) {
        g_need_prewarm = 0u;
        u32 saved_cut = g_text_cut;
        g_prewarm_only = 1;
        g_band(g_band_buf, 0, SCR_H);
        menu_draw();
        g_prewarm_only = 0;
        g_text_cut = saved_cut;
    }
    int defer = 0;
    int max_y = (top_only && g_hash_valid && !s9_is_open()) ? 72 : SCR_H;
    int sent = 0;
    for (int y0 = 0, i = 0; y0 < max_y; y0 += BAND_H, i++) {
        if (!g_state.menu_open) { g_hash_valid = 0; return sent; }
        g_band(g_band_buf, y0, BAND_H);
        menu_draw();
        u32 hs = g_band_hash();
        if (g_hash_valid && s_band_hash[i] == hs) continue;
        s_band_hash[i] = hs;
        int dy0 = (y0 * 4) / 3;
        scale43_band_osd_fast(g_band_buf, BAND_H, osd, dy0, (int)G100D_OSD_STRIDE, scale_a, scale_b, 1);
        sent++;
    }
    (void)defer;''')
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
 edit('''static void patch_code4(u32 addr, const u16 hw[2])
{
    u32 st = irq_lock();
    volatile u16 *p = (volatile u16 *)addr;
    p[0] = hw[0];
    p[1] = hw[1];
    irq_restore(st);
    dcache_clean((void *)(addr & ~0x3Fu), 0x80u);
    g100d_icache_all_cores();
}''', '''static void patch_code4(u32 addr, const u16 hw[2])
{
    u32 st = irq_lock();
    if (!(addr & 3u)) {
        *(volatile u32 *)addr = (u32)hw[0] | ((u32)hw[1] << 16);
    } else {
        volatile u16 *p = (volatile u16 *)addr;
        p[1] = hw[1];
        p[0] = hw[0];
    }
    irq_restore(st);
    dcache_clean((void *)(addr & ~0x3Fu), 0x80u);
    g100d_icache_all_cores();
}''')
 edit('''static void unhook_bl_hook(u32 site_ram, u16 orig0, u16 orig1, u32 tramp_addr)
{
    volatile u16 *site = (volatile u16 *)site_ram;
    u16 want[2];
    encode_t2_bl(site_ram, tramp_addr, want);
    if (site[0] == want[0] && site[1] == want[1]) {
        u16 orig[2] = { orig0, orig1 };
        patch_code4(site_ram, orig);
    }
}''', '''static void unhook_t2_nova(u32 site_ram, u16 orig0, u16 orig1, int is_bw)
{
    volatile u16 *site = (volatile u16 *)site_ram;
    u16 h1 = site[0], h2 = site[1];
    if ((h1 & 0xF800u) != 0xF000u || (h2 & 0xD000u) != (is_bw ? 0x9000u : 0xD000u)) return;
    u32 S = (h1 >> 10) & 1u, J1 = (h2 >> 13) & 1u, J2 = (h2 >> 11) & 1u;
    u32 I1 = (~(J1 ^ S)) & 1u, I2 = (~(J2 ^ S)) & 1u;
    i32 off = (i32)((S << 24) | (I1 << 23) | (I2 << 22) | ((h1 & 0x3FFu) << 12) | ((h2 & 0x7FFu) << 1));
    if (S) off -= (1 << 25);
    u32 dst = site_ram + 4u + (u32)off;
    if (dst >= 0x05380000u && dst < 0x053F0000u) {
        u16 orig[2] = { orig0, orig1 };
        patch_code4(site_ram, orig);
    }
}
static void unhook_bl_hook(u32 site_ram, u16 orig0, u16 orig1, u32 tramp_addr)
{
    (void)tramp_addr;
    unhook_t2_nova(site_ram, orig0, orig1, 0);
}''')
 edit('''int p_fopen(const char *path)
{
    if (g_strm_open) { fs_close(&g_strm); g_strm_open = 0; }''', '''int p_fopen(const char *path)
{
    if (p_recording()) return -1;
    if (g_strm_open) { fs_close(&g_strm); g_strm_open = 0; }''')
 edit('''    dcache_clean_inv(dst, len);
    int n = fs_read(&g_strm, dst, len);
    dcache_clean_inv(dst, len);
    return n;''', '''    g_heartbeat = 0u;
    dcache_clean_inv(dst, len);
    int n = fs_read(&g_strm, dst, len);
    dcache_clean_inv(dst, len);
    g_heartbeat = 0u;
    return n;''')
 edit('''int p_file_read(const char *path, void *dst, u32 max)
{
    fs_file f;
    memset(&f, 0, sizeof(f));
    if (fs_open(&f, path, 2, 0) < 0) return -1;
    dcache_clean_inv(dst, max);
    int n = fs_read(&f, dst, max);
    dcache_clean_inv(dst, max);
    fs_close(&f);
    return n;
}

int p_file_write(const char *path, const void *src, u32 len)
{
    fs_file f;
    memset(&f, 0, sizeof(f));
    /* G100D whole-file writer uses mode 1, access 1. */
    if (fs_open(&f, path, 1, 1) < 0) return -1;
    dcache_clean((void *)src, len);
    int n = fs_write(&f, src, len);
    fs_close(&f);
    return n;
}''', '''int p_file_read(const char *path, void *dst, u32 max)
{
    if (p_recording()) return -1;
    fs_file f;
    memset(&f, 0, sizeof(f));
    g_heartbeat = 0u;
    if (fs_open(&f, path, 2, 0) < 0) return -1;
    dcache_clean_inv(dst, max);
    int n = fs_read(&f, dst, max);
    dcache_clean_inv(dst, max);
    fs_close(&f);
    g_heartbeat = 0u;
    return n;
}

int p_file_write(const char *path, const void *src, u32 len)
{
    if (p_recording()) return -1;
    fs_file f;
    memset(&f, 0, sizeof(f));
    g_heartbeat = 0u;
    /* G100D whole-file writer uses mode 1, access 1. */
    if (fs_open(&f, path, 1, 1) < 0) return -1;
    dcache_clean((void *)src, len);
    int n = fs_write(&f, src, len);
    fs_close(&f);
    g_heartbeat = 0u;
    return n;
}''')
 edit('    unhook_bl_hook(G100D_LUT_HOOK_RAM,    0xF7FFu, 0xFAD7u, (u32)&lut_apply_tramp);', '''    unhook_bl_hook(G100D_LUT_HOOK_RAM,    0xF7FFu, 0xFAD7u, (u32)&lut_apply_tramp);
    gd_worker = 0; gd_ui_send = 0;
    unhook_bl_hook(0x04C37C28u, 0xF7FFu, 0xFF2Fu, (u32)&gd_ui_msg_hook);
    g_ui_hook_ok = 0u;
    g_sscan_hz_x100 = 0u;
    unhook_t2_nova(G100D_TV2LINES_RAM, 0xB570u, 0x460Cu, 1);
    { u32 ogr = *(volatile u32 *)0x05293138u; if (ogr >= 0x05340000u && ogr < 0x053F0000u) g100d_apply_opengate_ram(0); }''')
 edit('''        g_state.menu_open = 0u;
        g_wait_release = 0u;
        g_hold_active = 0u;
        g_chip_ready = 0u;''', '''        g_state.menu_open = 0u;
        g_wait_release = 0u;
        g_hold_active = 0u;
        g_replay_scans = 0u;
        g_chip_ready = 0u;''')
 edit('int  p_recording(void) { return (*(volatile u32 *)0x06AF63F0u != 0u) ? 1 : 0; }',
      'int  p_recording(void) { return (*(volatile u8 *)0x06D09E6Du || *(volatile u8 *)0x06D0A3E1u || *(volatile u8 *)0x06D0A3E2u || *(volatile u32 *)0x06AF63F0u) ? 1 : 0; }')
 edit('''    if (g_state.menu_open) {
        u32 edge = held & ~g_prev_held;
        g_prev_held = held;
        kbuf[1] = 0u;
        kbuf[3] = 0u;''', '''    if (g_state.menu_open) {
        g_replay_scans = 0u;
        if (held & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL)) {
            g_shutter_exit = 1u;
            g_wait_release = 0u;
            g_hold_active = 0u;
            g_prev_held = held;
            kbuf[1] = held & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL);
            kbuf[2] = kbuf[2] & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL);
            kbuf[3] = kbuf[3] & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL);
            return;
        }
        u32 edge = held & ~g_prev_held;
        g_prev_held = held;
        kbuf[1] = 0u;
        kbuf[2] = 0u;
        kbuf[3] = 0u;''')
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
        kbuf[2] = 0u;
        kbuf[3] = 0u;
        g_replay_scans = 0u;
        if (held == 0u) g_wait_release = 0u;
        return;
    }
    if (s9_native_active() || p_recording()) {
        g_hold_active = 0u;
        g_replay_scans = 0u;
        return;
    }

    /* S9: short MENU on live view (APP==1) opens S9 menu; hold combo swallows key & replays on short release. */
    u32 trig = (cfg.open_combo == 0) ? GKEY_CENTER : (cfg.open_combo == 2 ? GKEY_FN1 : GKEY_DISP);
    int s9_ready = s9_enabled && (*(volatile u32 *)0x06A41D8Cu == 1u);
    if (s9_ready && trig != GKEY_CENTER && (held & ~prev & GKEY_CENTER)) {
        g_open_mode = 1u;
        g_wait_release = 1u;
        g_hold_active = 0u;
        g_replay_scans = 0u;
        kbuf[1] = 0u;
        kbuf[2] = 0u;
        kbuf[3] = 0u;
        return;
    }
    if (held == trig) {
        if (!g_hold_active) { g_hold_active = 1u; g_hold_t0 = g_ticks_ms; }
        g_replay_scans = 0u;
        kbuf[1] &= ~trig;
        kbuf[2] &= ~trig;
        kbuf[3] &= ~trig;
    } else {
        if (g_hold_active) {
            if (s9_ready && trig == GKEY_CENTER && held == 0u) {
                g_open_mode = 1u;
                kbuf[1] = 0u;
                kbuf[2] = 0u;
                kbuf[3] = 0u;
            } else if (held == 0u) {
                g_replay_bits = trig;
                g_replay_scans = 5u;
                kbuf[3] &= ~trig;
            }
        }
        g_hold_active = 0u;
    }
    if (g_replay_scans) {
        g_replay_scans--;
        if (g_replay_scans > 0u) {
            kbuf[1] |= g_replay_bits;
            if (g_replay_scans == 4u) kbuf[2] |= g_replay_bits;
            else kbuf[2] &= ~g_replay_bits;
            kbuf[3] &= ~g_replay_bits;
        } else {
            kbuf[1] &= ~g_replay_bits;
            kbuf[2] &= ~g_replay_bits;
            kbuf[3] |= g_replay_bits;
        }
    }''')
 edit('static u32 scale_b[960];', 'static u32 scale_b[960] FAR;')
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
        unhook_all_hooks();
        boot_marker_write("unavailable\\n");
        for(;;)dly_tsk(500);
    }
    g_init(g_band_buf);''')
 edit('''    if (boot_marker_read() == 1) {
        boot_marker_write("skipped\\n");
        for (;;) nova_sleep(500);
    }''', '''    if (boot_marker_read() == 1) {
        unhook_all_hooks();
        boot_marker_write("skipped\\n");
        for (;;) dly_tsk(500);
    }''')
 edit('''        unhook_all_hooks();
        boot_marker_write("failed\\n");
        for (;;) nova_sleep(500);''', '''        unhook_all_hooks();
        boot_marker_write("failed\\n");
        for (;;) dly_tsk(500);''')
 edit('if (!up_marked && (g_ticks_ms - up_t0) >= 2000u && !p_recording()) {',
      'if (!up_marked && (g_ticks_ms - up_t0) >= 500u && !p_recording()) {')
 edit('''static void nova_task(u32 exinf)
{
    (void)exinf;''', '''static void nova_task(u32 exinf)
{
    (void)exinf;
    /* Warm restart (power switch OFF->ON): restore all stock hook sites before waiting for LCD! */
    unhook_all_hooks();''')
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
 body=body.replace('                g100d_menu_key(ke, kh);\n                g_ui_dirty = 1u;','                g100d_menu_key(ke, kh);\n                g_need_prewarm = 1u;\n                g_ui_dirty = 1u;')
 body=body.replace('                menu_touch(tx, ty, ts);\n                g_ui_dirty = 1u;','                menu_touch(tx, ty, ts);\n                g_need_prewarm = 1u;\n                g_ui_dirty = 1u;')
 body=body.replace('                g_hash_valid = 0;\n                g_ui_dirty = 1u;','                g_hash_valid = 0;\n                g_need_prewarm = 1u;\n                g_ui_dirty = 1u;')
 body=body.replace('            g_need_vis_sync = 1u;\n            g_ui_dirty = 1u;','''            g_need_vis_sync = 1u;
            g_need_prewarm = 1u;
            g_ui_dirty = 1u;''')
 body=body.replace('            g_hash_valid = 0;\n            g_state.menu_open = 1u;','            g_hash_valid = 0;\n            g_open_app = *(volatile u32 *)0x06A41D8Cu;\n            gd_disp_own();\n            g_state.menu_open = 1u;')
 body=body.replace('            if (!menu_is_open()) {\n                g_state.menu_open = 0u;','            if (!menu_is_open()) {\n                u32 rk = s9_native_active() ? 2u : 1u;\n                g_state.menu_open = 0u;\n                gd_disp_release(rk);')
 body=body.replace('                g_wait_release = 1u;','                if (g_prev_held) g_wait_release = 1u;')
 body=body.replace('while (g_kq_tail != g_kq_head)', 'while (menu_is_open() && g_kq_tail != g_kq_head)')
 body=body.replace('            if (g_need_vis_sync) {','            if (menu_is_open() && g_need_vis_sync) {')
 body=body.replace('                int sent = render_nova_front(!g_ui_dirty && !anim);','                int sent = menu_is_open()?render_nova_front(!g_ui_dirty && !anim):0;')
 s=s[:i]+'        if (!gd_menu_step()) {\n            gd_disp_poll();\n'+s[j+len('        } else {\n'):]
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
 edit('''            if (p_recording()) g_last_input = g_ticks_ms;
            else if ((hud_div & 7u) == 0u) {
                feat_tick(g_ticks_ms, 0);
            }''', '''            if (p_recording()) g_last_input = g_ticks_ms;
            else if ((hud_div & 7u) == 0u) {
                g100d_og_poll();
                g100d_vlog_poll();
                feat_tick(g_ticks_ms, 0);
            }''')
 edit('    u32 last_draw = 0u;','    last_draw = 0u;')
 edit('static void nova_task(u32 exinf)', '''static u32 last_draw, g_open_app;
__attribute__((noinline)) int gd_menu_step(void)
{
        if (g_shutter_exit || (g_state.menu_open && !s9_native_active() && *(volatile u32 *)0x06A41D8Cu != g_open_app)) {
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

