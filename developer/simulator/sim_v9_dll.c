/* sim_v9_dll.c - G100D-NOVA PC Simulator DLL
 * Renders original NOVA 720x480 UI core into 24-row bands, scales 4:3 -> 960x640 via scale43.h
 * (exact same algorithm as G100D camera OSD!), with Simplified Chinese / English i18n.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "menu.h"
#include "feat.h"
#include "gfx.h"
#include "can.h"
#include "ui.h"
#include "i18n.h"
#include "hud.h"
#include "scale43.h"
#include "lut_bake.h"
#include "hud_g100d.h"

void pages_lang_names(void);
void pages_init(void);

#define BAND_H 24
static u32 band[SCR_W * BAND_H];
static u32 tmp_rows[2 * 960];
static u32 now_ms;
static char g_lut_path[512];
static FILE *strm;

/* Platform stubs for PC simulator (zero GX80 hardware assumptions) */
void *p_memcpy(void *d, const void *s, u32 n) { return memcpy(d, s, n); }
void *p_memset(void *d, int c, u32 n) { return memset(d, c, n); }
u32   p_ticks(void) { return now_ms + 10000; }
#ifdef G100D_REGRESSION
#include "test_card.h"
#else
int   p_file_read(const char *p, void *d, u32 m) { (void)p; (void)d; (void)m; return -1; }
int   p_file_write(const char *p, const void *s, u32 l) { (void)p; (void)s; return (int)l; }
int   p_file_remove(const char *p) { (void)p; return 0; }
int   p_fopen(const char *p) {
    if (strstr(p, "NOVALUTS") || strstr(p, "novaluts")) {
        strm = fopen(g_lut_path, "rb");
        return strm ? 0 : -1;
    }
    return -1;
}
#endif
int   p_fread(void *d, u32 n) { return strm ? (int)fread(d, 1, n, strm) : -1; }
void  p_fclose(void) { if (strm) fclose(strm); strm = 0; }
int   p_fseek(u32 off) { return strm && !fseek(strm, (long)off, SEEK_SET) ? 0 : -1; }
int   p_fsize(void) {
    if (!strm) return -1;
    long c = ftell(strm); fseek(strm, 0, SEEK_END); long n = ftell(strm); fseek(strm, c, SEEK_SET);
    return (int)n;
}
void *p_lease(u32 n) { return malloc(n); }
void  p_unlease(void *p) { free(p); }
void *p_scratch(u32 *len) { *len = SCR_W * 12 * sizeof(u32); return band; }

u8   p_peek8(u32 a) { (void)a; return 0; }
u16  p_peek16(u32 a) { (void)a; return 0; }
u32  p_peek32(u32 a) { (void)a; return 0; }
void p_poke8(u32 a, u8 v) { (void)a; (void)v; }
void p_poke16(u32 a, u16 v) { (void)a; (void)v; }
void p_poke32(u32 a, u32 v) { (void)a; (void)v; }
void p_code_patch(u32 a, const u8 *b, u32 n) { (void)a; (void)b; (void)n; }
u32  p_call(u32 f, u32 a, u32 b, u32 c, u32 d) { (void)f; (void)a; (void)b; (void)c; (void)d; return 0; }
int  p_ui_call(u32 f, u32 a, u32 b, u32 c, u32 d) { (void)f; (void)a; (void)b; (void)c; (void)d; return -1; }
int  p_cinelike(int on) { (void)on; return 0; }
int  p_touch_enable(int on) { return on; }
int  p_theme(int on) { (void)on; return 0; }
void p_log(const char *s) { (void)s; }
void p_key_inject(u32 m) { (void)m; }
void p_block_flip(int on) { (void)on; }
int  p_plain_shooting(void) { return 1; }
static int sim_recording, sim_busy, sim_og, sim_og_error;
int  p_recording(void) { return sim_recording; }
int  p_battery_bars(void) { return 3; }
int  g100d_battery_percent(void) { return 75; }
void p_state_text(int w, char *d) {
    static const char *v[] = {"M", "1/125", "F2.8", "+0.0", "248", "14:20"};
    strcpy(d, (w >= 0 && w < 6) ? v[w] : "");
}
int  p_arena_free(void) { return 1; }
static u8  g_sim_lut[LUT9_BYTES];
static int g_sim_lut_active = 0;

int  p_ip_hook(int on) {
    (void)on;
    g_sim_lut_active = lut_bake_final(g_sim_lut);
    return g_sim_lut_active;
}
u32  p_ip_calls(void) { return 100; }

/* Safe stubs for GX80-only symbols referenced by feat_host.c / menu.c */
u32  nova_raw_keys(void) { return 0; }
int  nova_running(void) { return 1; }
int  nova_fs_ok(void) { return !sim_busy && !sim_recording; }
u32  nova_card_events = 0;
void ovl_tick(u32 now) { (void)now; }
int  p_screenshot(void) { return 0; }
#ifndef G100D_REGRESSION
int  fs_get_volume(int d, void **v) { (void)d; (void)v; return -1; }
int  fs_find(void *v, void *s, int *h, void *a, int *f, unsigned l, int *h2) {
    (void)v; (void)s; (void)h; (void)a; (void)f; (void)l; (void)h2; return -1;
}
int  fs_find_close(int h, int h2) { (void)h; (void)h2; return 0; }

#endif
static const u8 rom_fam0[0x13e];
int  pstyle_refresh(void) { p_ip_hook(1); return 0; }
void pstyle_restore_all_rows(void) {}
void pstyle_restore_all_families(void) {}
int  pstyle_rows_of_style(int s, int *r, int m) { (void)s; (void)r; (void)m; return 0; }
void pstyle_row_ptrs(int r, u32 o[4]) { (void)r; o[0] = o[1] = o[2] = o[3] = 0; }
int  pstyle_row_is_rom(int r) { (void)r; return 1; }
int  pstyle_install_curve(int r, const u8 *rec, int w) { (void)r; (void)rec; (void)w; return 0; }
const u8 *pstyle_rom_family(int f) { (void)f; return rom_fam0; }
int  pstyle_names_enable(int on) { (void)on; return 0; }
int  pstyle_current(void) { return 0; }

int  mg_lmonod_install(void) { return 0; }
void mg_lmonod_remove(void) {}
void mg_grain_edit(u8 *img, u32 t, int s) { (void)img; (void)t; (void)s; }

int  og_state(void) { return 0; }
int  og_set(int m) { (void)m; return 0; }
int  og_is24(void) { return 0; }
int  og_is24c(void) { return 0; }
int  og_is24c23(void) { return 0; }
int  og_fh_poll(void) { return 0; }
int  og_uv = 0;
void og_uv_changed(void) {}
void g9p_defaults(void) {}
void g9p_tick(u32 now, int open) { (void)now; (void)open; }
void g9cs_init(void) {}
int  g9cs_save(const char *p) { (void)p; return -1; }
int  c24_set(int m) { (void)m; return 0; }
int  c24_state_get(void) { return 0; }
void c24_poll(void) {}
int  c24_reason_get(void) { return 0; }
int  c24_fix_poll(void) { return 0; }
char c24_fixed[40], c24_fix_path[40];
int  c24_full = 0, c24_fix_extra = 0;
int  c24_fw_raw(int on, int e) { (void)on; (void)e; return 0; }
int  sscan_set(u32 hz) { (void)hz; return 0; }
void sscan_off(void) {}
void sscan_poll(void) {}
void ecm_set(int a, int b) { (void)a; (void)b; }
void ecm_poll(void) {}
int  ucam_init(void) { return 0; }
int  ucam_start_mjpeg(int a, u32 b) { (void)a; (void)b; return -1; }
int  ucam_stop(void) { return 0; }
int  ucam_state(void) { return 0; }
u32  ucam_frames(void) { return 0; }
int  ucam_last_err(void) { return 0; }
void ucam_poll(void) {}
int  ucam_hud_on = 0, ucam_ui_on = 0;
u32  g9cs_current_crc(void) { return 0; }
int  g9cs_file_crc(const char *p, u32 *o) { (void)p; if (o) *o = 0; return -1; }
int  g9cs_restore(const char *p) { (void)p; return -1; }
static hud_stats sim_hs;
int  hud_installed(void) { return 1; }
const hud_stats *hud_get_stats(void) { sim_hs.presents++; return &sim_hs; }
int  nm_language(void) { return 6; }
u32  g100d_power_count(void)   { return 342; }
u32  g100d_shutter_count(void) { return 4821; }
void g100d_apply_video_bitrates(int fhd_mode, int uhd_mode) { (void)fhd_mode; (void)uhd_mode; }
int  g100d_set_rec_limit_off(int off) { (void)off; return 4; }
static u32 sim_scan_hz;
int g100d_tune_sscan(u32 hz) {
    if (!sim_scan_hz || hz < 2400u || hz > 100000u) return 0;
    sim_scan_hz = hz; return 1;
}
int  g100d_set_sscan(int on, u32 hz_x100) { sim_scan_hz = on ? hz_x100 : 0; return 1; }
int  g100d_set_opengate(int mode) { if (sim_og_error) return 0; sim_og = mode; return 1; }
int  g100d_set_alli(int on) { (void)on; return 1; }

/* ---- Exported DLL API ---- */
__declspec(dllexport) int v9_init(const char *lut_pack) {
    strncpy(g_lut_path, lut_pack ? lut_pack : "", sizeof(g_lut_path) - 1);
    now_ms = 0;
    g_init(band);
    feat_init();
    extern void g100d_cfg_begin(void);
    g100d_cfg_begin();
    cfg.lang = 0; /* Default Simplified Chinese */
    i18n_init();
    pages_init();
    can_lease(1);
    menu_open();
    return 0;
}

__declspec(dllexport) void v9_open(void) {
    if (!menu_is_open()) menu_open();
}

__declspec(dllexport) int v9_is_open(void) {
    return menu_is_open() ? 1 : 0;
}

__declspec(dllexport) void v9_set_lang(int lang) {
    cfg.lang = lang ? 1 : 0;
    i18n_tick();
    pages_lang_names();
}

__declspec(dllexport) void v9_key(int code) {
    if (!menu_is_open()) { menu_open(); return; }
    u32 k = 0;
    if (code == 1) k = K_UP;
    else if (code == 2) k = K_DOWN;
    else if (code == 3) k = K_LEFT;
    else if (code == 4) k = K_RIGHT;
    else if (code == 5) k = K_MENU;
    else if (code == 6) k = K_DISP;
    else if (code == 7) k = K_FN2;
    else if (code == 8) k = K_PLAY;
    extern void g100d_menu_key(u32 pressed, u32 held);
    if (k) g100d_menu_key(k, k);
}

/* x, y in 960x640 window space -> scaled to 720x480 NOVA logical space */
__declspec(dllexport) void v9_touch(int x960, int y640, int st) {
    if (!menu_is_open()) { if (st == 1) menu_open(); return; }
    int x720 = (x960 * 3) / 4;
    int y480 = (y640 * 3) / 4;
    menu_touch(x720, y480, st);
}

/* Procedural studio test scene (sky + foliage + skin + 24-patch ColorChecker + greyscale ramp)
 * processed in real time through our 9x9x9 3D LUT baker so Peek mode shows exact Tone/Mixer/WB/Film!
 */
static void sim_draw_live_bg(u8 *out_rgba) {
    static const u8 CC[24][3] = {
        {115,82,68},   {194,150,130}, {98,122,157},  {87,108,67},   {133,128,177}, {103,189,170},
        {214,126,44},  {80,91,166},   {193,90,99},   {94,60,108},   {157,188,64},  {224,163,46},
        {56,61,150},   {70,148,73},   {175,54,60},   {231,199,31},  {187,86,149},  {8,133,161},
        {243,243,242}, {200,200,200}, {160,160,160}, {122,122,121}, {85,85,85},    {52,52,52}
    };
    for (int y = 0; y < 640; y++) {
        u8 *row = out_rgba + y * 960 * 4;
        for (int x = 0; x < 960; x++) {
            int r, g, b;
            /* Sky-to-horizon-to-meadow background */
            if (y < 320) {
                r = 70 + (y * 120) / 320;
                g = 135 + (y * 75) / 320;
                b = 220 - (y * 30) / 320;
            } else {
                int dy = y - 320;
                r = 65 + (dy * 45) / 320;
                g = 115 + (dy * 35) / 320;
                b = 55 + (dy * 20) / 320;
            }
            /* Centered 24-patch ColorChecker (x: 180..780, y: 120..480) */
            if (x >= 180 && x < 780 && y >= 120 && y < 480) {
                int cx = (x - 180) / 100;
                int cy = (y - 120) / 90;
                int lx = (x - 180) % 100;
                int ly = (y - 120) % 90;
                if (lx >= 6 && lx < 94 && ly >= 6 && ly < 84) {
                    int idx = cy * 6 + cx;
                    r = CC[idx][0]; g = CC[idx][1]; b = CC[idx][2];
                } else {
                    r = 26; g = 26; b = 28;
                }
            }
            /* Bottom 16-step greyscale ramp (y: 510..565) */
            if (x >= 180 && x < 780 && y >= 510 && y < 565) {
                int v = ((x - 180) * 255) / 600;
                r = g = b = v;
            }
            if (g_sim_lut_active) {
                /* BT.601 RGB -> YCbCr -> lut9_apply_ycc -> RGB */
                int yy = lb_clamp((77 * r + 150 * g + 29 * b) >> 8, 0, 255);
                int cb = lb_clamp(128 + ((-43 * r - 85 * g + 128 * b) >> 8), 0, 255);
                int cr = lb_clamp(128 + ((128 * r - 107 * g - 21 * b) >> 8), 0, 255);
                int oy, ocb, ocr;
                lut9_apply_ycc(g_sim_lut, yy, cb, cr, &oy, &ocb, &ocr);
                int cbs = ocb - 128, crs = ocr - 128;
                r = lb_clamp(oy + ((359 * crs + 128) >> 8), 0, 255);
                g = lb_clamp(oy - ((88 * cbs + 183 * crs + 128) >> 8), 0, 255);
                b = lb_clamp(oy + ((454 * cbs + 128) >> 8), 0, 255);
            }
            row[x * 4 + 0] = (u8)r;
            row[x * 4 + 1] = (u8)g;
            row[x * 4 + 2] = (u8)b;
            row[x * 4 + 3] = 255;
        }
    }
}

int v9_grain_y(u8 *,u32,u32,int,u32);
__declspec(dllexport) void v9_render(u32 dt_ms, u8 *out_rgba_960x640) {
    static u8 osd_buf[960 * 640 * 4];
    now_ms += dt_ms;
    menu_tick(now_ms);
    feat_tick(now_ms + 10000, menu_is_open());

    sim_draw_live_bg(out_rgba_960x640);

    if (!menu_is_open()) {
        hud_g100d_draw((u32 *)out_rgba_960x640, 960, 0, band);
        return;
    }

    u32 *dst = (u32 *)osd_buf;
    for (int y0 = 0; y0 < SCR_H; y0 += BAND_H) {
        g_band(band, y0, BAND_H);
        menu_draw();
        scale43_band(band, BAND_H, dst, (y0 * 4) / 3, 960, tmp_rows, tmp_rows+960, 0);
    }

    /* Alpha-composite NOVA OSD over live LUT-graded viewfinder scene */
    for (int i = 0; i < 960 * 640 * 4; i += 4) {
        u32 a = osd_buf[i + 3];
        if (a == 255) {
            out_rgba_960x640[i + 0] = osd_buf[i + 0];
            out_rgba_960x640[i + 1] = osd_buf[i + 1];
            out_rgba_960x640[i + 2] = osd_buf[i + 2];
        } else if (a > 0) {
            u32 ia = 255 - a;
            out_rgba_960x640[i + 0] = (u8)((osd_buf[i + 0] * a + out_rgba_960x640[i + 0] * ia) / 255);
            out_rgba_960x640[i + 1] = (u8)((osd_buf[i + 1] * a + out_rgba_960x640[i + 1] * ia) / 255);
            out_rgba_960x640[i + 2] = (u8)((osd_buf[i + 2] * a + out_rgba_960x640[i + 2] * ia) / 255);
        }
    }
}

__declspec(dllexport) int v9_lut_active(void) {
    return g_sim_lut_active;
}

__declspec(dllexport) void v9_set_hud_demo(int guides, int dim, int safe) {
    cfg.guides = guides;
    cfg.guide_dim = dim;
    cfg.safe = safe;
    cfg.hud = 1;
    menu_close();
}

#ifdef G100D_REGRESSION
#include "test_port.h"
#endif

/* Offline only. The caller supplies eligibility, never a firmware pointer.
 * 1 = single JPEG, 2 = single RAW+JPEG (JPEG branch only). */
extern int g100d_grain_level(int film, int setting);
__declspec(dllexport) int v9_sim_grain_request(int look, int setting, int still,
                                               int native_effect, int alternate, int session)
{
    if (session != 1 || (still != 1 && still != 2) || native_effect || alternate) return 0;
    return g100d_grain_level(look, setting);
}
