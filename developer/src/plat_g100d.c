/* plat_g100d.c - Panasonic DC-G100D (MC3231, fw V1.5) platform layer for original NOVA UI core.
 *
 * - Pure volatile RAM execution (0x05340000..0x053EFFFF, 704 KiB verified ALL-FF tail cave).
 * - SD application only. Power loss clears RAM, not the installed loader.
 * - Preserves all 6 fixed trampoline entry addresses in entry.S (0x05380008..0x0538007C).
 * - Renders original NOVA 720x480 UI core into 12-row bands in FARPOOL, fast 4:3 scales
 *   to G100D 960x640 0xRRGGBBAA OSD via scale43.h.
 * - Bridges NOVA feat_hw_table() -> G100D 8-bin 3D LUT hardware stage (0x080D113C).
 * - Physically isolates all GX80-only peek/poke/call APIs (guaranteed no-op).
 */
#define fs_get_volume fw_fs_get_volume
#define fs_find       fw_fs_find
#define fs_find_close fw_fs_find_close
#include "g100d.h"
#undef fs_get_volume
#undef fs_find
#undef fs_find_close

#include "plat.h"
#include "menu.h"
#include "feat.h"
#include "gfx.h"
#include "can.h"
#include "ui.h"
#include "i18n.h"
#include "hud.h"
#include "boot.h"
#include "lut3d.h"
#include "scale43.h"
#include "lut_bake.h"
#define HUD_BEGIN(p,n) dcache_clean_inv((void *)(p), (n)*4u)
#define HUD_END(p,n)   dcache_clean((void *)(p), (n)*4u)
#include "hud_g100d.h"
#include "video_g100d.h"

void pages_lang_names(void);
void pages_init(void);
void g100d_menu_key(u32 pressed, u32 held);
extern int cfg_load_result;
void g100d_cfg_begin(void);
void g100d_restore_video(void);

extern void lut_apply_tramp(void);
extern void key_scan_tramp(void);
extern void disp_swap_tramp(void);
extern void disp_vis_tramp(void);
extern void touch_dispatch_tramp(void);
extern void touch_af_tramp(void);
extern u32 __bss_start[];
extern u32 __bss_end[];
extern u32 __far_start[];
extern u32 __far_end[];

/* ---- Standard C memory helpers (freestanding) ---- */
void *memcpy(void *dst, const void *src, unsigned int n)
{
    u8 *d = (u8 *)dst;
    const u8 *s = (const u8 *)src;
    while (n--) *d++ = *s++;
    return dst;
}
void *memset(void *dst, int c, unsigned int n)
{
    u8 *d = (u8 *)dst;
    while (n--) *d++ = (u8)c;
    return dst;
}
void *p_memcpy(void *d, const void *s, u32 n) { return memcpy(d, s, n); }
void *p_memset(void *d, int c, u32 n) { return memset(d, c, n); }

/* ---- Persistent diagnostic state at start of .bss (readable via USB) ---- */
#define G100D_STATE_MAGIC 0x41564F4Eu /* 'NOVA' */
#include "preview_version.h"
#define DISP_HOLD_FRAMES  24u
#define BAND_H            15
#define G100D_OSD_STRIDE  1024u       /* 0x1000 bytes = 1024 u32 words */
#define G100D_SCR_W       960u
#define G100D_SCR_H       640u

typedef struct {
    u32 magic;
    u32 version;
    u32 boot_calls;
    u32 lut_hook_ok;
    u32 lut_apply_calls;
    u32 lut_enabled;
    u32 lut_ready;
    u32 lut_count;
    u32 active_idx;
    u32 strength;
    u32 serial;
    i32 last_file_rc;
    char active_name[24];
    u32 key_hook_ok;
    u32 key_scan_calls;
    u32 disp_hook_ok;
    u32 vis_hook_ok;
    u32 disp_swap_calls;
    u32 menu_open;
    u32 menu_opens;
    u32 menu_renders;
    u32 ui_front_fb;
    u32 touch_hook_ok;
    u32 touch_calls;
    u16 last_touch_x;
    u16 last_touch_y;
    u16 last_touch_st;
    u16 last_touch_pad;
} g100d_nova_state;

__attribute__((section(".bss.state"), aligned(64), used))
volatile g100d_nova_state g_state;

/* ---- FARPOOL (0x05340000..0x0537FFFF, 256 KiB) ---- */
static u32 g_band_buf[SCR_W * BAND_H] FAR __attribute__((aligned(64)));
static u8  g_lease_pool[96256] FAR __attribute__((aligned(64)));    /* 96,256 B for can.c 4 slots (96,240 B) */
static volatile int g_lease_used;
static u32 scale_a[960] FAR;
static u32 scale_b[960];

/* ---- Regular BSS buffers ---- */
static u8  g_nova_stack[12 * 1024] __attribute__((aligned(8)));       /* 12 KiB dedicated RTOS task stack */
static g100d_ctsk_t g_ctsk;
static u32 g_task_id;
#define GKEY_SHUTTER_HALF 0x00000100u
#define GKEY_SHUTTER_FULL 0x00000200u
static volatile u32 g_shutter_exit;
static char g_chip_prev[80];
static int  g_chip_prev_k;
static u32 s_tile_hash[SCR_H / BAND_H + 1][4] FAR;
static u32 g_hash_front;
static int g_hash_valid;
static u16 g_packed_lut[2][LUT3D_PACKED_U16] __attribute__((aligned(64)));
static volatile u32 g_packed_front;
static u8  g_lut_tmp[2187];

/* ---- Runtime UI / input / timing state ---- */
static volatile u32 g_ticks_ms;
static volatile u32 g_ui_dirty;
static volatile u32 g_need_vis_sync;
static volatile u32 g_need_restore_fb;
static volatile u32 g_hold_active;
static volatile u32 g_hold_t0;
static volatile u32 g_wait_release;
static volatile u32 g_prev_held;
static volatile u32 g_raw_keys, g_last_input;
static volatile u32 g_last_drawn_fb;
static volatile u32 g_last_back_fb;
static volatile u8  g_last_clk_min;
static volatile u32 g_was_compact;

static volatile u32 g_chip_ready;       /* 1 = chip_buf[g_chip_front] holds 260x32 ARGB sprite */
static volatile u32 g_chip_front;       /* 0 or 1: double-buffered in g_lease_pool while !menu_open */
static volatile u32 g_heartbeat;        /* GX80 dead-man watchdog: >150 (~1.5s) -> all hooks stand down! */

/* Lock-free 16-entry ring buffers for keys & touch (ZERO dropped taps or coalesced presses!) */
typedef struct { u32 edge, held; } key_ev_t;
typedef struct { i16 x, y; u8 st, pad; } touch_ev_t;
#define Q_SZ   16u
#define Q_MASK (Q_SZ - 1u)
static volatile key_ev_t   g_kq[Q_SZ];
static volatile u32        g_kq_head, g_kq_tail;
static volatile touch_ev_t g_tq[Q_SZ];
static volatile u32        g_tq_head, g_tq_tail;
static volatile u32        g_key_rep_t0;
static volatile u32        g_touch_down;

/* ---- Thumb-2 BL patching helpers (RAM only) ---- */
static void encode_t2_bl(u32 src_addr, u32 dst_addr, u16 out[2])
{
    i32 delta = (i32)((dst_addr & ~1u) - (src_addr + 4u));
    u32 S = ((u32)delta >> 24) & 1u;
    u32 I1 = ((u32)delta >> 23) & 1u;
    u32 I2 = ((u32)delta >> 22) & 1u;
    u32 imm10 = ((u32)delta >> 12) & 0x3FFu;
    u32 imm11 = ((u32)delta >> 1) & 0x7FFu;
    u32 J1 = (~(I1 ^ S)) & 1u;
    u32 J2 = (~(I2 ^ S)) & 1u;
    out[0] = (u16)(0xF000u | (S << 10) | imm10);
    out[1] = (u16)(0xD000u | (J1 << 13) | (J2 << 11) | imm11);
}

static void patch_code4(u32 addr, const u16 hw[2])
{
    u32 st = irq_lock();
    volatile u16 *p = (volatile u16 *)addr;
    p[0] = hw[0];
    p[1] = hw[1];
    irq_restore(st);
    dcache_clean((void *)(addr & ~0x3Fu), 0x80u);
    g100d_icache_all_cores();
}

static int install_bl_hook(u32 site_ram, u16 orig0, u16 orig1, u32 tramp_addr)
{
    volatile u16 *site = (volatile u16 *)site_ram;
    u16 want[2];
    encode_t2_bl(site_ram, tramp_addr, want);
    u16 cur0 = site[0], cur1 = site[1];
    int is_stock = (cur0 == orig0 && cur1 == orig1);
    int is_ours  = (cur0 == want[0] && cur1 == want[1]);
    if (!is_stock && !is_ours) return 0;
    if (!is_ours) patch_code4(site_ram, want);
    return (site[0] == want[0] && site[1] == want[1]) ? 1 : 0;
}

static void unhook_bl_hook(u32 site_ram, u16 orig0, u16 orig1, u32 tramp_addr)
{
    volatile u16 *site = (volatile u16 *)site_ram;
    u16 want[2];
    encode_t2_bl(site_ram, tramp_addr, want);
    if (site[0] == want[0] && site[1] == want[1]) {
        u16 orig[2] = { orig0, orig1 };
        patch_code4(site_ram, orig);
    }
}

extern int g100d_active_grain(void);
static volatile u32 jpeg_ready;
static volatile u32 jpeg_level;

/* The two JPEG builders pass a private, 124-byte stack copy. The OEM
 * selector owns the output, including the format halfword and priority.
 * No references to the shot, its planes or its settings survive this call. */
static int jpeg_select(u32 *fx, u32 *out)
{
    typedef int (*selector)(u32 *,u32 *);
    const selector original=(selector)(G100D_PROG_BASE+0x2fffd7u);
    u32 level=jpeg_level;
    if (jpeg_ready && level>=1 && level<=3 && g_heartbeat<=150u && !g_state.menu_open) {
        if (!(fx[3]|fx[6]|fx[8]|fx[13]|fx[18]|fx[20]|fx[22]|fx[26])) {
            /* Complete the local native grain item, never the shared snapshot. */
            fx[22]=1;
            fx[23]=level;
            fx[24]=0;
            fx[25]=0;
        }
    }
    return original(fx,out);
}

#define JPEG_A (G100D_PROG_BASE+0x300224u)
#define JPEG_B (G100D_PROG_BASE+0x30091cu)
static void jpeg_detach(void)
{
    jpeg_level=0;
    jpeg_ready=0;
    unhook_bl_hook(JPEG_A,0xf7ff,0xfed7,(u32)&jpeg_select);
    unhook_bl_hook(JPEG_B,0xf7ff,0xfb5b,(u32)&jpeg_select);
}
static __attribute__((noinline)) void jpeg_attach(void)
{
    if (install_bl_hook(JPEG_A,0xf7ff,0xfed7,(u32)&jpeg_select) &&
        install_bl_hook(JPEG_B,0xf7ff,0xfb5b,(u32)&jpeg_select))
        jpeg_ready=1;
    else jpeg_detach();
}
static __attribute__((noinline)) void jpeg_update(int recording)
{
    int n=g100d_active_grain();
    jpeg_level=(!recording && !g_state.menu_open && n>=1 && n<=3) ? (u32)n : 0;
}

static void unhook_all_hooks(void)
{
    jpeg_detach();
    unhook_bl_hook(G100D_DISP_SWAP_HOOK,  0xF034u, 0xFB5Du, (u32)&disp_swap_tramp);
    unhook_bl_hook(G100D_TOUCH_AF_HOOK,   0xF7E4u, 0xFD92u, (u32)&touch_af_tramp);
    unhook_bl_hook(G100D_TOUCH_DISP2_HOOK,0xF7FFu, 0xFA18u, (u32)&touch_dispatch_tramp);
    unhook_bl_hook(G100D_TOUCH_DISP1_HOOK,0xF7FFu, 0xFD65u, (u32)&touch_dispatch_tramp);
    unhook_bl_hook(G100D_VIS_HOOK_RAM,    0xF196u, 0xFEFBu, (u32)&disp_vis_tramp);
    unhook_bl_hook(G100D_KEY_HOOK_RAM,    0xF7FDu, 0xFEE5u, (u32)&key_scan_tramp);
    unhook_bl_hook(G100D_LUT_HOOK_RAM,    0xF7FFu, 0xFAD7u, (u32)&lut_apply_tramp);
    g_state.lut_hook_ok = 0u;
    g_state.key_hook_ok = 0u;
    g_state.vis_hook_ok = 0u;
    g_state.touch_hook_ok = 0u;
    g_state.disp_hook_ok = 0u;
}

/* ---- LCD OSD buffer helpers (exact v8 verified mapping) ---- */
static int get_lcd_fbs(u32 *front_out, u32 *back_out, u16 *fidx_out)
{
    u32 mgr = *(volatile u32 *)(G100D_UI_LCD_MGR_RAM + 0x2Cu);
    if (mgr < 0x04000000u || mgr >= 0x10000000u || (mgr & 3u)) return 0;
    u16 fidx = *(volatile u16 *)(mgr + 0x0Eu);
    u32 fb0  = *(volatile u32 *)(mgr + 0x10u) & ~0x10000000u;
    u32 fb1  = *(volatile u32 *)(mgr + 0x14u) & ~0x10000000u;
    if (fb0 < 0x04000000u || fb0 >= 0x0F000000u || (fb0 & 0xFFu)) return 0;
    if (fb1 < 0x04000000u || fb1 >= 0x0F000000u || (fb1 & 0xFFu)) return 0;
    if (fidx_out)  *fidx_out  = fidx;
    if (front_out) *front_out = (fidx == 1u) ? fb0 : fb1;
    if (back_out)  *back_out  = (fidx == 1u) ? fb1 : fb0;
    return 1;
}

static void osd_copy_rows_clean(u32 dst_fb, u32 src_fb, u32 y0, u32 y1)
{
    if (!dst_fb || !src_fb || dst_fb == src_fb || y1 <= y0) return;
    if (y1 > G100D_SCR_H) y1 = G100D_SCR_H;
    u32 off   = y0 * G100D_OSD_STRIDE * 4u;
    u32 bytes = (y1 - y0) * G100D_OSD_STRIDE * 4u;
    /* Invalidate cache for GPU-written back buffer before CPU read (fixes DISP grid bug!) */
    dcache_clean_inv((void *)(src_fb + off), bytes);
    fw_memcpy((void *)(dst_fb + off), (const void *)(src_fb + off), bytes);
    dcache_clean((void *)(dst_fb + off), bytes);
}

static void restore_stock_fb_if_needed(void)
{
    if (!g_need_restore_fb) return;
    g_need_restore_fb = 0u;
    u32 front = g_last_drawn_fb, back = g_last_back_fb;
    if (!front || !back) get_lcd_fbs(&front, &back, 0);
    if (front && back && front != back) {
        /* Because NOVA only ever writes `front`, `back` holds 100% intact stock OSD! */
        osd_copy_rows_clean(front, back, 0u, G100D_SCR_H);
    }
}

static void vis_reapply_lcd(void)
{
    if (!g_state.vis_hook_ok) return;
    u32 ctx = 0u;
    vis_lock13_acq(0x13u, &ctx);
    vis_reapply_fw(0u, 0u, 1u);
    vis_lock13_rel(0x13u, &ctx);
}

static void ensure_disp_hook(void)
{
    if (g_state.disp_hook_ok) return;
    if (!get_lcd_fbs(0, 0, 0)) return;
    volatile u16 *p = (volatile u16 *)G100D_DISP_SWAP_HOOK;
    if (p[0] == 0xF034u && p[1] == 0xFB5Du) {
        g_state.disp_hook_ok = (u32)install_bl_hook(G100D_DISP_SWAP_HOOK, 0xF034u, 0xFB5Du, (u32)&disp_swap_tramp);
    }
}

/* ---- NOVA plat.h implementation for G100D ---- */
u32 p_ticks(void) { return g_ticks_ms; }

void *p_lease(u32 size)
{
    if (g_lease_used || size > sizeof(g_lease_pool)) return 0;
    g_lease_used = 1;
    return g_lease_pool;
}
void p_unlease(void *p)
{
    if (p == g_lease_pool) g_lease_used = 0;
}
void *p_scratch(u32 *len)
{
    *len = sizeof(g_band_buf);
    return g_band_buf;
}

/* File I/O (SD card A:\ with mandatory dcache_clean_inv) */
static fs_file g_strm;
static int g_strm_open;
static int g_strm_size;

int p_fopen(const char *path)
{
    if (g_strm_open) { fs_close(&g_strm); g_strm_open = 0; }
    memset(&g_strm, 0, sizeof(g_strm));
    int rc = fs_open(&g_strm, path, 2, 0);
    g_state.last_file_rc = rc;
    if (rc < 0) return -1;
    g_strm_open = 1;
    long long sz = fs_seek(&g_strm, 0, 0, 2); /* SEEK_END */
    g_strm_size = (sz >= 0) ? (int)sz : -1;
    fs_seek(&g_strm, 0, 0, 0);               /* SEEK_SET */
    return 0;
}

int p_fread(void *dst, u32 len)
{
    if (!g_strm_open || !dst || !len) return -1;
    dcache_clean_inv(dst, len);
    int n = fs_read(&g_strm, dst, len);
    dcache_clean_inv(dst, len);
    return n;
}

void p_fclose(void)
{
    if (g_strm_open) { fs_close(&g_strm); g_strm_open = 0; g_strm_size = -1; }
}

int p_fseek(u32 off)
{
    if (!g_strm_open) return -1;
    long long r = fs_seek(&g_strm, 0, (long long)off, 0);
    return (r >= 0) ? 0 : -1;
}

int p_fsize(void) { return g_strm_open ? g_strm_size : -1; }

int p_file_read(const char *path, void *dst, u32 max)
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
}

int p_file_remove(const char *path) { (void)path; return -1; }

/* Directory listing wrappers for cube.c (-DCUBE_HOST) */
int fs_get_volume(int drive, void **vol) { return fw_fs_get_volume(drive, vol); }
int fs_find(void *vol, void *spec, int *h, void *buf, int *found, u32 lim, int *h2)
{
    return fw_fs_find(vol, spec, h, buf, found, lim, h2);
}
int fs_find_close(int h, int h2) { return fw_fs_find_close(h, h2); }

/* Physically isolated GX80 hardware accessors (ZERO GX80 memory reads/writes!) */
u8   p_peek8(u32 a)  { (void)a; return 0; }
u16  p_peek16(u32 a) { (void)a; return 0; }
u32  p_peek32(u32 a) { (void)a; return 0; }
void p_poke8(u32 a, u8 v)   { (void)a; (void)v; }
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
/* Verified G100D rec_movie.c state word [0x06AF5CE8 + 0x708] = 0x06AF63F0 (0 = idle, 1..6 = recording) */
int  p_recording(void) { return (*(volatile u32 *)0x06AF63F0u != 0u) ? 1 : 0; }
int  p_arena_free(void) { return !p_recording(); }
u32  p_ip_calls(void) { return g_state.lut_apply_calls; }

/* Verified G100D EEPROM mirror counters (postboot1 CAMERA INFO @0x0545BC42: r5=0x04ABF000) */
u32 g100d_power_count(void)   { return *(volatile u32 *)0x04ABF000u; }
u32 g100d_shutter_count(void) { return *(volatile u32 *)0x04ABF004u; }
void g100d_apply_video_bitrates(int fhd_mode, int uhd_mode)
{
    g100d_apply_fhd_bitrate(fhd_mode);
    g100d_apply_4k_bitrate(uhd_mode);
}
int g100d_set_rec_limit_off(int off)
{
    return g100d_apply_rec_limit_ram(off);
}
int g100d_tune_sscan(u32 hz_x100)
{
    if (!g_sscan_hz_x100 || hz_x100 < 2400u || hz_x100 > 100000u) return 0;
    g_sscan_hz_x100 = hz_x100;
    return 1;
}
int g100d_set_sscan(int on, u32 hz_x100)
{
    return g100d_apply_sscan_ram(on, hz_x100);
}
int g100d_set_opengate(int mode)
{
    return g100d_apply_opengate_ram(mode);
}
int g100d_set_alli(int on)
{
    return g100d_apply_alli_ram(on);
}

/* Live G100D battery bars (0..3) from battery_new.c 0x04AA9216 */
int g100d_battery_percent(void)
{
    unsigned code = *(volatile u16 *)G100D_BATT_CODE_RAM;
    if (code == 0u || code > 5u) return -1;
    static const unsigned char percent[] = {100, 75, 50, 20, 5};
    return percent[code - 1u];
}

int p_battery_bars(void)
{
    u16 code = *(volatile u16 *)G100D_BATT_CODE_RAM;
    if (code <= 1u) return 3;
    if (code == 2u) return 2;
    if (code == 3u) return 1;
    return 0;
}

/* Live G100D RTC clock from 0x06A537E7[3..4] (fallback 0x06A537C4[0..1]) */
void p_state_text(int what, char *dst)
{
    if (what == 5) {
        volatile const u8 *rb = (volatile const u8 *)G100D_RTC_BUF_RAM;
        volatile const u8 *rh = (volatile const u8 *)G100D_RTC_HMS_RAM;
        u8 hh = rb[3], mm = rb[4];
        if (hh >= 24u || mm >= 60u) { hh = rh[0]; mm = rh[1]; }
        if (hh >= 24u || mm >= 60u) {
            dst[0]='-'; dst[1]='-'; dst[2]=':'; dst[3]='-'; dst[4]='-'; dst[5]=0;
            return;
        }
        dst[0] = (char)('0' + (hh / 10u));
        dst[1] = (char)('0' + (hh % 10u));
        dst[2] = ':';
        dst[3] = (char)('0' + (mm / 10u));
        dst[4] = (char)('0' + (mm % 10u));
        dst[5] = 0;
        return;
    }
    dst[0] = 0;
}

/* Bridge NOVA (Film + Live LUT + Tone Tuner + Colour Mixer + WB) -> G100D 8-bin 3D LUT! */
int p_ip_hook(int on)
{
    (void)on;
    if (lut_bake_final(g_lut_tmp)) {
        u32 back = g_packed_front ^ 1u;
        lut3d_pack(g_packed_lut[back], g_lut_tmp);
        __asm__ volatile("dmb sy" ::: "memory");
        g_packed_front = back;
        g_state.serial++;
        g_state.lut_ready = 1u;
        g_state.lut_enabled = 1u;
        g_state.active_idx = (u32)(cfg.look ? cfg.look : cfg.lut);
        g_state.strength = (u32)cfg.look_strength;
        return 1;
    }
    g_state.lut_enabled = 0u;
    return 0;
}

/* ---- Safe stubs for GX80-only symbols referenced by feat_host.c ---- */
u32  nova_raw_keys(void) { return g_raw_keys; }
int  nova_running(void) { return 1; }
int  nova_fs_ok(void)
{
    return !g_state.menu_open && !g_need_restore_fb && !g_touch_down &&
           !g_hold_active && !p_recording() && get_lcd_fbs(0, 0, 0) &&
           g_ticks_ms - g_last_input >= 600u;
}
u32  nova_card_events = 0;
void ovl_tick(u32 now) { (void)now; }
int  p_screenshot(void) { return 0; }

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
void g9p_defaults(void) {}
void g9p_tick(u32 now, int open) { (void)now; (void)open; }
void g9cs_init(void) {}
int  g9cs_save(const char *p) { (void)p; return -1; }
u32  g9cs_current_crc(void) { return 0; }
int  g9cs_file_crc(const char *p, u32 *o) { (void)p; if (o) *o = 0; return -1; }
int  g9cs_restore(const char *p) { (void)p; return -1; }
static hud_stats g_hs;
int  hud_installed(void) { return 1; }
const hud_stats *hud_get_stats(void) { g_hs.presents++; return &g_hs; }
int  nm_language(void) { return 6; }

/* ---- Map G100D raw key bits -> NOVA K_* bits ---- */
static u32 map_gkey_to_nova(u32 g)
{
    u32 k = 0;
    if (g & GKEY_UP)                k |= K_UP;
    if (g & GKEY_DOWN)              k |= K_DOWN;
    if (g & (GKEY_LEFT | GKEY_DIAL_L))  k |= K_LEFT;
    if (g & (GKEY_RIGHT | GKEY_DIAL_R)) k |= K_RIGHT;
    if (g & GKEY_CENTER)            k |= K_MENU;
    if (g & GKEY_DISP)              k |= K_DISP;
    if (g & (GKEY_DEL | GKEY_FN2))  k |= K_FN2;
    if (g & GKEY_PLAY)              k |= K_PLAY;
    if (g & GKEY_FN1)               k |= K_FN1;
    return k;
}

/* ---- Exact GX80 fw.c render(): draw ONLY to frozen `front`, skip unchanged bands via g_band_hash() ----
 * Runs inside dedicated low-priority RTOS background task `nova_task` (NEVER in ISP or EGL threads!).
 * While menu_open==1, disp_swap freezes `front` on scan-out so GPU NEVER touches `front`.
 */
static __attribute__((optimize("O2"))) void band_tile_hashes(const u32 *buf, int bh, u32 out[4])
{
    u32 h0 = 0x811c9dc5u, h1 = h0, h2 = h0, h3 = h0;
    for (int y = 0; y < bh; y++) {
        const u32 *r = buf + y * SCR_W;
        for (int x = 0; x < 180; x += 2) {
            u32 a0 = r[x + 1], a1 = r[x + 181], a2 = r[x + 361], a3 = r[x + 541];
            h0 = (h0 ^ (r[x]       ^ ((a0 << 7) | (a0 >> 25)))) * 0x01000193u;
            h1 = (h1 ^ (r[x + 180] ^ ((a1 << 7) | (a1 >> 25)))) * 0x01000193u;
            h2 = (h2 ^ (r[x + 360] ^ ((a2 << 7) | (a2 >> 25)))) * 0x01000193u;
            h3 = (h3 ^ (r[x + 540] ^ ((a3 << 7) | (a3 >> 25)))) * 0x01000193u;
        }
    }
    out[0] = h0; out[1] = h1; out[2] = h2; out[3] = h3;
}

static int render_nova_front(int top_only)
{
    u32 front = 0u, back = 0u;
    if (!get_lcd_fbs(&front, &back, 0) || !front) return 0;
    g_state.ui_front_fb = front;
    g_last_drawn_fb = front;
    g_last_back_fb  = back;

    if (front != g_hash_front) g_hash_valid = 0;

    u32 *osd = (u32 *)front;
    int sent_tiles = 0;
    int max_y = (top_only && g_hash_valid) ? (BAND_H * 4) : SCR_H;
    for (int y0 = 0, i = 0; y0 < max_y; y0 += BAND_H, i++) {
        if (!g_state.menu_open) { g_hash_valid = 0; return sent_tiles; }
        g_band(g_band_buf, y0, BAND_H);
        menu_draw();
        u32 th[4];
        band_tile_hashes(g_band_buf, BAND_H, th);
        int dy0 = (y0 * 4) / 3;
        int t = 0;
        while (t < 4) {
            if (g_hash_valid && s_tile_hash[i][t] == th[t]) { t++; continue; }
            int t0 = t;
            while (t < 4 && (!g_hash_valid || s_tile_hash[i][t] != th[t])) {
                s_tile_hash[i][t] = th[t];
                t++;
            }
            /* Inline 4-row (<=16 KiB < 32 KiB L1 D-cache) dcache_clean fixes 64B cache-line stripes! */
            scale43_band_x(g_band_buf, BAND_H, t0 * 180, t * 180, osd, dy0, (int)G100D_OSD_STRIDE, scale_a, scale_b, 1);
            sent_tiles += (t - t0);
        }
    }
    g_hash_front = front;
    g_hash_valid = 1;
    g_state.menu_renders++;
    return sent_tiles;
}

/* Double-buffered 260x32 chip slots inside unused g_lease_pool while !menu_open (ZERO extra RAM, ZERO race!) */
static inline u32 *chip_slot_ptr(u32 idx)
{
    return (u32 *)(g_lease_pool + (idx & 1u) * 0x9000u);
}

static void update_boot_chip_sprite(void)
{
    if (g_state.menu_open || g_lease_used) {
        g_chip_ready = 0u;
        return;
    }
    char ctxt[80];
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
    for (int i = 0; i < 80; i++) { g_chip_prev[i] = ctxt[i]; if (!ctxt[i]) break; }
    u32 nxt = g_chip_front ^ 1u;
    u32 *buf = chip_slot_ptr(nxt);
    g_target(buf, 0, 0, HUD_CHIP_W, HUD_CHIP_H, HUD_CHIP_W);
    feat_draw_chip(HUD_CHIP_W, HUD_CHIP_H, ctxt, ck);
    g_noclip();
    __asm__ volatile("dmb sy" ::: "memory");
    g_chip_front = nxt;
    g_chip_ready = 1u;
}

/* ---- Trampoline 4: disp_vis_pre (0x04C02520) ---- */
void disp_vis_pre(u32 *v)
{
    if (!v || g_heartbeat > 150u) return;
    if (g_state.menu_open && !menu_compact() && v[0] <= 1u && v[1]) {
        v[4] = 0u; v[5] = 0u; v[6] = 0u;
        v[8] = 0u; v[9] = 0u;
    }
}

/* ---- Trampoline 3: disp_swap_should_freeze (0x054BEB94) ----
 * KEEP ULTRA-LEAN! Runs on EGL/Display thread with small stack & display mutex held.
 * Compose guides first, then the double-buffered 260x32 chip sprite
 * onto `back` with proper row-wise dcache_clean_inv -> write -> dcache_clean (33 KiB total, <0.2 ms)!
 */
u32 disp_swap_should_freeze(void *eglsurf, u32 *idxp)
{
    (void)eglsurf;
    g_state.disp_swap_calls++;
    if (g_heartbeat > 150u) return 0u;
    if (g_state.menu_open) {
        u16 fidx = 0u;
        get_lcd_fbs(0, 0, &fidx);
        if (idxp) *idxp = (u32)fidx;
        return 1u;
    }
    restore_stock_fb_if_needed();
    if ((cfg.guides || cfg.safe) && !g_lease_used) {
        u32 front, back;
        if (get_lcd_fbs(&front, &back, 0) && front != back) {
            hud_g100d_draw((u32 *)back, G100D_OSD_STRIDE, 1, 0);
        }
    }
    if (g_chip_ready && !g_lease_used) {
        u32 front = 0u, back = 0u;
        if (get_lcd_fbs(&front, &back, 0) && back) {
            const u32 *sprite = chip_slot_ptr(g_chip_front);
            int ox = (HUD_W - HUD_CHIP_W) / 2;
            u32 *fb = (u32 *)back;
            for (int j = 0; j < HUD_CHIP_H; j++) {
                u32 *dst = fb + (HUD_CHIP_Y + j) * (int)G100D_OSD_STRIDE + ox;
                const u32 *src = sprite + j * HUD_CHIP_W;
                dcache_clean_inv((void *)dst, (u32)HUD_CHIP_W * 4u);
                for (int i = 0; i < HUD_CHIP_W; i++) {
                    u32 c = src[i];
                    if (c >> 24) dst[i] = s43_to_osd(c);
                }
                dcache_clean((void *)dst, (u32)HUD_CHIP_W * 4u);
            }
        }
    }
    return 0u;
}

/* ---- Trampoline 6: touch_af_should_swallow (0x04E8C5F4) ---- */
u32 touch_af_should_swallow(void)
{
    if (g_heartbeat > 150u) return 0u;
    return g_state.menu_open ? 1u : 0u;
}

/* ---- Trampoline 5: touch_dispatch_pre (0x04E8C636 & 0x04E8CCD0) ---- */
static void tq_push(int x, int y, u8 st)
{
    u32 h = g_tq_head;
    u32 nxt = (h + 1u) & Q_MASK;
    if (nxt == g_tq_tail) {
        /* If queue full and pushing DRAG, overwrite tail-1 DRAG; never drop DOWN/UP */
        if (st == 3u) return;
        h = (h - 1u) & Q_MASK;
    }
    g_tq[h].x  = (i16)x;
    g_tq[h].y  = (i16)y;
    g_tq[h].st = st;
    __asm__ volatile("dmb sy" ::: "memory");
    if (nxt != g_tq_tail) g_tq_head = nxt;
}

u32 touch_dispatch_pre(const u16 *pkt)
{
    g_state.touch_calls++;
    if (pkt) {
        if (pkt[4] == 1u || pkt[4] == 3u) g_last_input = g_ticks_ms;
        g_state.last_touch_x  = pkt[0];
        g_state.last_touch_y  = pkt[1];
        g_state.last_touch_st = pkt[4];
    }
    if (g_heartbeat > 150u || !g_state.menu_open) { g_touch_down = 0u; return 0u; }
    if (!pkt) return 1u;

    u16 ev = pkt[4];
    /* G100D evm_touch reports 640x480 -> NOVA logical 720x480: x = raw + raw/8, y = raw */
    int x = (int)pkt[0] + ((int)pkt[0] >> 3);
    int y = (int)pkt[1];
    if (x < 0) x = 0; if (x >= SCR_W) x = SCR_W - 1;
    if (y < 0) y = 0; if (y >= SCR_H) y = SCR_H - 1;

    if (ev == 1u) {
        g_touch_down = 1u;
        tq_push(x, y, 1u); /* DOWN */
    } else if (ev == 3u) {
        if (!g_touch_down) { g_touch_down = 1u; tq_push(x, y, 1u); }
        tq_push(x, y, 3u); /* DRAG */
    } else if (ev == 2u || (ev == 0u && g_touch_down)) {
        g_touch_down = 0u;
        tq_push(x, y, 2u); /* UP */
    }
    return 1u;
}

/* ---- Trampoline 2: key_scan_pre (0x04D22D1A) ---- */
static void kq_push(u32 edge, u32 held)
{
    u32 h = g_kq_head;
    u32 nxt = (h + 1u) & Q_MASK;
    if (nxt == g_kq_tail) return;
    g_kq[h].edge = edge;
    g_kq[h].held = held;
    __asm__ volatile("dmb sy" ::: "memory");
    g_kq_head = nxt;
}

void key_scan_pre(u32 *kbuf)
{
    g_state.key_scan_calls++;
    if (!kbuf) return;
    if (++g_heartbeat > 150u) {
        /* GX80 dead-man watchdog: nova_task not ticking -> stand down & pass 100% keys to stock camera! */
        g_state.menu_open = 0u;
        g_wait_release = 0u;
        g_hold_active = 0u;
        g_chip_ready = 0u;
        return;
    }
    u32 held = kbuf[1];
    if (held) g_last_input = g_ticks_ms;
    g_raw_keys = map_gkey_to_nova(held);

    if (g_state.menu_open) {
        if (held & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL)) {
            g_shutter_exit = 1u;
            g_wait_release = 0u;
            g_hold_active = 0u;
            g_prev_held = held;
            kbuf[1] = held & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL);
            kbuf[3] = kbuf[3] & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL);
            return;
        }
        u32 edge = held & ~g_prev_held;
        g_prev_held = held;
        kbuf[1] = 0u;
        kbuf[3] = 0u;
        if (g_wait_release) {
            if (held == 0u) g_wait_release = 0u;
            return;
        }
        if (edge) {
            g_key_rep_t0 = g_ticks_ms + 320u;
            kq_push(map_gkey_to_nova(edge), map_gkey_to_nova(held));
        } else if (held & (GKEY_UP | GKEY_DOWN | GKEY_LEFT | GKEY_RIGHT)) {
            /* Smooth auto-repeat when holding directional keys */
            if ((int)(g_ticks_ms - g_key_rep_t0) >= 0) {
                g_key_rep_t0 = g_ticks_ms + 90u;
                u32 rk = map_gkey_to_nova(held & (GKEY_UP | GKEY_DOWN | GKEY_LEFT | GKEY_RIGHT));
                kq_push(rk, map_gkey_to_nova(held));
            }
        }
        return;
    }

    g_prev_held = held;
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
    }
}

/* ---- Trampoline 1: lut_apply_pre (0x04C7239A) ----
 * 100% LIBERATED FROM UI! Runs in real-time ISP pipeline -> ONLY 5us 3D LUT apply!
 */
void lut_apply_pre(u8 *sec)
{
    g_state.lut_apply_calls++;
    if (g_state.lut_enabled && g_state.lut_ready) {
        g100d_apply_table(sec - LUT3D_SEC, g_packed_lut[g_packed_front], g_state.serial);
    }
}

/* ---- Dedicated low-priority RTOS background task (exact GX80 fw.c architecture!) ---- */
static void nova_sleep(u32 ms)
{
    g_heartbeat = 0u;
    dly_tsk(ms);
    g_heartbeat = 0u;
    g_ticks_ms += ms;
}

/* ---- Crash-loop breaker (a:\NOVA.RUN, exact GX80 fw.c design) ---- */
static const char RUN_PATH[] = "a:\\NOVA.RUN";
static int boot_marker_read(void)
{
    char b[16];
    int n = p_file_read(RUN_PATH, b, sizeof(b) - 1u);
    if (n < 7) return 0;
    if (b[0] == 's' && b[1] == 'k' && b[2] == 'i' && b[3] == 'p') return 2;
    return (n >= 8 && b[0] == 's' && b[1] == 't' && b[2] == 'a' && b[3] == 'r' &&
            b[4] == 't' && b[5] == 'i' && b[6] == 'n' && b[7] == 'g') ? 1 : 0;
}
static void boot_marker_write(const char *s)
{
    u32 n = 0u;
    while (s[n]) n++;
    (void)p_file_write(RUN_PATH, s, n);
}

static void nova_task(u32 exinf)
{
    (void)exinf;

    /* 1. Wait for LCD OSD buffers to come up (dedicated 12 KiB stack, ZERO hooks installed yet!) */
    int lcd_ready = 0;
    for (int i = 0; i < 200; i++) {
        if (get_lcd_fbs(0, 0, 0)) { lcd_ready = 1; break; }
        nova_sleep(25);
    }
    if (!lcd_ready) {
        /* Never force partial init if display buffers never appeared (e.g. headless/update mode) */
        for (;;) nova_sleep(500);
    }

    /* 2. Crash-loop breaker: if previous boot left "starting" in a:\NOVA.RUN, skip this boot cleanly */
    if (boot_marker_read() == 1) {
        boot_marker_write("skipped\n");
        for (;;) nova_sleep(500);
    }
    boot_marker_write("starting\n");

    /* 3. Initialize original NOVA core on our own 12 KiB stack */
    g_init(g_band_buf);
    feat_init();
    if (cfg_load_result <= 0) {
        cfg.lang = 0;        /* Default: 简体中文 (preserved if NOVA.CFG was loaded) */
        cfg.open_combo = 1;  /* Default: Hold DISP. */
    }
    i18n_init();
    pages_init();
    g_state.lut_count = (u32)n_luts;

    /* 4. Install all 6 verified G100D hooks with atomic rollback if any critical site fails */
    g_state.lut_hook_ok = (u32)install_bl_hook(G100D_LUT_HOOK_RAM, 0xF7FFu, 0xFAD7u, (u32)&lut_apply_tramp);
    g_state.key_hook_ok = (u32)install_bl_hook(G100D_KEY_HOOK_RAM, 0xF7FDu, 0xFEE5u, (u32)&key_scan_tramp);
    g_state.vis_hook_ok = (u32)install_bl_hook(G100D_VIS_HOOK_RAM, 0xF196u, 0xFEFBu, (u32)&disp_vis_tramp);
    int t1 = install_bl_hook(G100D_TOUCH_DISP1_HOOK, 0xF7FFu, 0xFD65u, (u32)&touch_dispatch_tramp);
    int t2 = install_bl_hook(G100D_TOUCH_DISP2_HOOK, 0xF7FFu, 0xFA18u, (u32)&touch_dispatch_tramp);
    int t3 = install_bl_hook(G100D_TOUCH_AF_HOOK,    0xF7E4u, 0xFD92u, (u32)&touch_af_tramp);
    g_state.touch_hook_ok = (u32)((t1 & 1) | ((t2 & 1) << 1) | ((t3 & 1) << 2));
    if (!g_state.lut_hook_ok || !g_state.key_hook_ok || !g_state.vis_hook_ok) {
        unhook_all_hooks();
        boot_marker_write("failed\n");
        for (;;) nova_sleep(500);
    }
    ensure_disp_hook();

    if (!p_recording()) jpeg_attach();
    /* A session-only 4K change can leave no settings file at all. */
    if (cfg_load_result <= 0 && !p_recording()) g100d_apply_4k_bitrate(0);

    /* 5. Exact GX80 boot progress sequence: NOVA ● ● ○ 启动中 -> ✓ NOVA 已就绪 -> fade out */
    if (cfg.splash) {
        boot_led(NB_INIT);
        for (int s = 0; s <= 3; s++) {
            if (s == 1 && cfg_load_result > 0) {
                /* Auto-restore saved NOVA.CFG settings during boot bring-up! */
                feat_boot_apply();
                g100d_restore_video();
            }
            if (s > 0) boot_progress(s);
            for (int k = 0; k < 4; k++) {
                update_boot_chip_sprite();
                nova_sleep(25);
            }
        }
        boot_led(NB_RUNNING);
        update_boot_chip_sprite();
    } else if (cfg_load_result > 0) {
        feat_boot_apply();
        g100d_restore_video();
    }
    g100d_cfg_begin();

    /* 6. Main UI & HUD loop (60 Hz while menu open, 40 Hz idle) */
    u32 last_draw = 0u;
    u32 hud_div = 0u;
    u32 up_t0 = g_ticks_ms;
    int up_marked = 0;
    for (;;) {
        ensure_disp_hook();
        jpeg_update(p_recording());
        if (!up_marked && (g_ticks_ms - up_t0) >= 2000u && !p_recording()) {
            boot_marker_write("ready\n");
            up_marked = 1;
        }

        /* Open NOVA menu on >= 550ms long press */
        if (!g_state.menu_open && g_hold_active && (g_ticks_ms - g_hold_t0) >= 550u) {
            g_hold_active = 0u;
            g_wait_release = 1u;
            g_chip_ready = 0u;
            __asm__ volatile("dmb sy" ::: "memory");
            nova_sleep(20); /* let any in-flight disp_swap finish reading chip slot */
            can_lease(1);
            menu_open();
            g_hash_valid = 0;
            g_state.menu_open = 1u;
            g_state.menu_opens++;
            g_need_vis_sync = 1u;
            g_ui_dirty = 1u;
        }

        if (g_shutter_exit || (g_state.menu_open && (p_recording() || *(volatile u32 *)0x06A41D94u == 6u))) {
            g_shutter_exit = 0u;
            if (menu_is_open()) menu_close();
            g_state.menu_open = 0u;
            g_kq_tail = g_kq_head;
            g_tq_tail = g_tq_head;
            can_lease(0);
            g_hash_valid = 0;
            g_need_restore_fb = 1u;
            g_need_vis_sync = 1u;
            nova_sleep(16);
            continue;
        }

        if (g_state.menu_open) {
            g_last_input = g_ticks_ms;
            feat_autosave_tick(g_ticks_ms, 1); /* track dirty state only */
            while (g_kq_tail != g_kq_head) {
                u32 t = g_kq_tail;
                u32 ke = g_kq[t].edge, kh = g_kq[t].held;
                g_kq_tail = (t + 1u) & Q_MASK;
                g100d_menu_key(ke, kh);
                g_ui_dirty = 1u;
                if (!menu_is_open()) break;
            }
            while (menu_is_open() && g_tq_tail != g_tq_head) {
                u32 t = g_tq_tail;
                int tx = (int)g_tq[t].x, ty = (int)g_tq[t].y, ts = (int)g_tq[t].st;
                g_tq_tail = (t + 1u) & Q_MASK;
                menu_touch(tx, ty, ts);
                g_ui_dirty = 1u;
            }

            if (g_need_vis_sync) {
                g_need_vis_sync = 0u;
                vis_reapply_lcd();
            }

            if (!menu_is_open()) {
                g_state.menu_open = 0u;
                g_kq_tail = g_kq_head;
                g_tq_tail = g_tq_head;
                can_lease(0);
                g_hash_valid = 0;
                g_need_restore_fb = 1u;
                g_need_vis_sync = 1u;
                g_wait_release = 1u;
                nova_sleep(16);
                continue;
            }

            u32 cmp = (u32)menu_compact();
            if (cmp != g_was_compact) {
                g_was_compact = cmp;
                g_need_vis_sync = 1u;
                g_hash_valid = 0;
                g_ui_dirty = 1u;
            }

            int anim = menu_animating();
            u32 now = g_ticks_ms;
            int keepalive = !g_ui_dirty && !anim && (now - last_draw) >= 1000u;
            if (g_ui_dirty || anim || keepalive) {
                if ((now - last_draw) >= 1000u) {
                    u8 mm = ((volatile const u8 *)G100D_RTC_BUF_RAM)[4];
                    if (mm != g_last_clk_min) g_last_clk_min = mm;
                }
                menu_tick(now);
                int sent = render_nova_front(keepalive);
                /* Account for real render time (~0.47 ms/15-row dirty tile) so springs stay 1:1 real-time */
                u32 r_ms = (sent > 0) ? (((u32)sent * 15u + 16u) >> 5) : 0u;
                if (sent > 0 && r_ms == 0u) r_ms = 1u;
                if (r_ms > 36u) r_ms = 36u;
                g_ticks_ms += r_ms;
                last_draw = g_ticks_ms;
                g_ui_dirty = 0u;
                anim = menu_animating();
                if (g_ui_dirty || g_kq_tail != g_kq_head || g_tq_tail != g_tq_head) {
                    nova_sleep(2);
                } else if (anim) {
                    nova_sleep(r_ms < 14u ? (15u - r_ms) : 2u);
                } else {
                    nova_sleep(4);
                }
                continue;
            }
            if (g_ui_dirty || g_kq_tail != g_kq_head || g_tq_tail != g_tq_head) {
                nova_sleep(2);
            } else {
                nova_sleep(4);
            }
        } else {
            if (menu_is_open()) {
                menu_close();
                can_lease(0);
                g_hash_valid = 0;
            }
            if (g_need_vis_sync) {
                g_need_vis_sync = 0u;
                vis_reapply_lcd();
            }
            if (g_need_restore_fb) {
                restore_stock_fb_if_needed();
            }

            /* Update double-buffered boot/status chip sprite */
            update_boot_chip_sprite();

            /* Auto-save NOVA.CFG to SD card when settings change (never while recording!) */
            if (p_recording()) g_last_input = g_ticks_ms;
            else if ((hud_div & 7u) == 0u) {
                feat_tick(g_ticks_ms, 0);
            }

            ++hud_div;  /* display overlays are composed at swap, never on scan-out */
            nova_sleep(25);
        }
    }
}

static int task_alive(void)
{
    if (g_state.magic != G100D_STATE_MAGIC || g_task_id < 1u || g_task_id > 511u) return 0;
    const u32 *tcb = (const u32 *)(G100D_TCB_BASE + (g_task_id - 1u) * G100D_TCB_STRIDE);
    return (tcb[0] == 0x54485244u && tcb[0xD8u / 4u] == (u32)nova_task);
}

/* ---- Stage-2 Entry called from entry.S @0x05380005 ----
 * Hardened GX80-style minimal entry:
 *   - Runs on SD-mount thread stack -> ZERO hooks, ZERO file I/O, ZERO feat/pages init here!
 *   - Invalidates I-cache & branch predictor on ALL Cortex-A7 SMP cores (ICIALLUIS/BPIALLIS)
 *     before ThreadX SMP can schedule nova_task on another core.
 *   - Returns > 0 ONLY if acre_tsk() succeeded; returns 0 on failure (camera stays 100% stock).
 */
int g100d_main(u32 calls)
{
    g100d_icache_all_cores();

    if (task_alive()) {
        g_state.boot_calls = calls;
        if (g_state.menu_open) g_shutter_exit = 1u;
        return (int)g_task_id;
    }

    for (u32 *p = __bss_start; p < __bss_end; p++) *p = 0u;
    for (u32 *p = __far_start; p < __far_end; p++) *p = 0u;
    g_state.magic = G100D_STATE_MAGIC;
    g_state.version = NOVA_VERSION_CODE;
    g_state.serial = 1u;
    g_state.boot_calls = calls;
    g_last_clk_min = 0xFFu;

    /* Spawn dedicated low-priority RTOS background task (12 KiB stack) FIRST */
    g_ctsk.tskatr  = G100D_TA_ACT;
    g_ctsk.exinf   = 0u;
    g_ctsk.task    = nova_task;
    g_ctsk.itskpri = 150;
    g_ctsk.stksz   = sizeof(g_nova_stack);
    g_ctsk.stk     = g_nova_stack;
    int tid = acre_tsk(&g_ctsk);
    if (tid <= 0) {
        g_task_id = 0u;
        return 0; /* Strict contract: 0 = failed, ZERO hooks touched, camera stays 100% stock */
    }
    g_task_id = (u32)tid;
    return tid;
}
