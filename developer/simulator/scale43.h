/* scale43.h - Fast integer 4:3 bilinear band scaler (720x24 -> 960x32)
 * Shared between G100D camera OSD (0xRRGGBBAA, stride=1024 words) and PC simulator (RGBA bytes).
 *
 * Horizontal: 3 source pixels -> 4 destination pixels:
 *   d0 = s0
 *   d1 = (1*s0 + 3*s1 + 2) >> 2
 *   d2 = (1*s1 + 1*s2 + 1) >> 1
 *   d3 = (3*s2 + 1*s3 + 2) >> 2   (at right edge s3 = s2)
 *
 * Vertical: 3 source rows -> 4 destination rows (same 1/4, 1/2, 3/4 weights).
 * Runs in <1.5 ms for full 720x480 -> 960x640 on Cortex-A7!
 */
#pragma once
#include "plat.h"

static inline u32 s43_lerp11(u32 a, u32 b) {
#if defined(__arm__)
    u32 r;
    __asm__("uhadd8 %0, %1, %2" : "=r"(r) : "r"(a), "r"(b));
    return r;
#else
    /* (a + b + 1) >> 1 per 8-bit channel (SWAR) */
    u32 rb = (((a & 0x00FF00FFu) + (b & 0x00FF00FFu) + 0x00010001u) >> 1) & 0x00FF00FFu;
    u32 ag = ((((a >> 8) & 0x00FF00FFu) + ((b >> 8) & 0x00FF00FFu) + 0x00010001u) >> 1) & 0x00FF00FFu;
    return rb | (ag << 8);
#endif
}

static inline u32 s43_lerp13(u32 a, u32 b) {
#if defined(__arm__)
    u32 m, r;
    __asm__("uhadd8 %0, %1, %2" : "=r"(m) : "r"(a), "r"(b));
    __asm__("uhadd8 %0, %1, %2" : "=r"(r) : "r"(m), "r"(b));
    return r;
#else
    /* (1*a + 3*b + 2) >> 2 per 8-bit channel (SWAR) */
    u32 rb = (((a & 0x00FF00FFu) + 3u * (b & 0x00FF00FFu) + 0x00020002u) >> 2) & 0x00FF00FFu;
    u32 ag = ((((a >> 8) & 0x00FF00FFu) + 3u * ((b >> 8) & 0x00FF00FFu) + 0x00020002u) >> 2) & 0x00FF00FFu;
    return rb | (ag << 8);
#endif
}

static inline u32 s43_lerp31(u32 a, u32 b) {
    return s43_lerp13(b, a);
}


/* Convert 0xAARRGGBB -> G100D OSD word 0xRRGGBBAA (alpha 0 -> 0) */
static inline u32 s43_to_osd(u32 c) {
    return (c & 0xFF000000u) ? ((c << 8) | (c >> 24)) : 0u;
}

/* Convert 0xAARRGGBB -> PC RGBA little-endian u32 (R at byte 0, G at 1, B at 2, A at 3) */
static inline u32 s43_to_rgba_le(u32 c) {
    u32 a = (c >> 24) & 0xFFu;
    u32 r = (c >> 16) & 0xFFu;
    u32 g = (c >>  8) & 0xFFu;
    u32 b =  c        & 0xFFu;
    return r | (g << 8) | (b << 16) | (a << 24);
}

/* Horizontal pass: [sx0..sx1) -> [dx0..dx1) in 0xAARRGGBB (bit-exact across tile seams!) */
static inline void s43_scale_row_x_span(const u32 *src, u32 *dst, int sx0, int sx1) {
    for (int sx = sx0, dx = (sx0 * 4) / 3; sx < sx1; sx += 3, dx += 4) {
        u32 s0 = src[sx];
        u32 s1 = src[sx + 1];
        u32 s2 = src[sx + 2];
        u32 s3 = (sx + 3 < 720) ? src[sx + 3] : s2;
        if (s0 == s1 && s1 == s2 && s2 == s3) {
            dst[dx + 0] = s0;
            dst[dx + 1] = s0;
            dst[dx + 2] = s0;
            dst[dx + 3] = s0;
        } else {
            dst[dx + 0] = s0;
            dst[dx + 1] = s43_lerp13(s0, s1);
            dst[dx + 2] = s43_lerp11(s1, s2);
            dst[dx + 3] = s43_lerp31(s2, s3);
        }
    }
}

/* Scale horizontal span [sx0..sx1) (multiples of 180 -> 240 dst px = 960 B = 15 cache lines).
 * On ARM, flush each 4-row strip (<=16 KiB < 32 KiB L1 D-cache) immediately so dirty
 * 64-byte cache lines never evict out-of-order into DRAM. */
#if defined(__arm__)
static __attribute__((optimize("O2"), noinline)) void scale43_band_x(const u32 *src, int src_h, int sx0, int sx1,
                                u32 *dst_base, int dst_y0, int dst_stride_words, u32 *ra, u32 *rb, int to_osd) {
#else
static inline void scale43_band_x(const u32 *src, int src_h, int sx0, int sx1,
                                u32 *dst_base, int dst_y0, int dst_stride_words, u32 *ra, u32 *rb, int to_osd) {
#endif
    if (src_h <= 0 || sx1 <= sx0) return;
    int dx0 = (sx0 * 4) / 3, dx1 = (sx1 * 4) / 3;
    u32 row_bytes = (u32)(dx1 - dx0) * 4u;
    u32 *r0 = ra, *r1 = rb;
    s43_scale_row_x_span(src, r0, sx0, sx1);
    for (int sy = 0, dy = dst_y0; sy < src_h; sy += 3, dy += 4) {
        const u32 *sr1 = src + (sy + 1) * 720;
        const u32 *sr2 = src + (sy + 2) * 720;
        int has_sr3 = (sy + 3 < src_h);

        /* Row d0: pure sr0 (already scaled in r0!) */
        u32 *d0 = dst_base + (dy + 0) * dst_stride_words;
        if (to_osd) {
            for (int x = dx0; x < dx1; x++) d0[x] = s43_to_osd(r0[x]);
        } else {
            for (int x = dx0; x < dx1; x++) d0[x] = s43_to_rgba_le(r0[x]);
        }

        /* Row d1: lerp13(sr0, sr1) */
        s43_scale_row_x_span(sr1, r1, sx0, sx1);
        u32 *d1 = dst_base + (dy + 1) * dst_stride_words;
        if (to_osd) {
            for (int x = dx0; x < dx1; x++) { u32 a = r0[x], b = r1[x]; d1[x] = s43_to_osd(a == b ? a : s43_lerp13(a, b)); }
        } else {
            for (int x = dx0; x < dx1; x++) { u32 c = s43_lerp13(r0[x], r1[x]); d1[x] = s43_to_rgba_le(c); }
        }

        /* Row d2: lerp11(sr1, sr2) */
        s43_scale_row_x_span(sr2, r0, sx0, sx1);
        u32 *d2 = dst_base + (dy + 2) * dst_stride_words;
        if (to_osd) {
            for (int x = dx0; x < dx1; x++) { u32 a = r1[x], b = r0[x]; d2[x] = s43_to_osd(a == b ? a : s43_lerp11(a, b)); }
        } else {
            for (int x = dx0; x < dx1; x++) { u32 c = s43_lerp11(r1[x], r0[x]); d2[x] = s43_to_rgba_le(c); }
        }

        /* Row d3: lerp31(sr2, sr3); reuse scaled sr3 in r0 for next triplet's d0! */
        u32 *d3 = dst_base + (dy + 3) * dst_stride_words;
        if (has_sr3) {
            s43_scale_row_x_span(src + (sy + 3) * 720, r1, sx0, sx1);
            if (to_osd) {
                for (int x = dx0; x < dx1; x++) { u32 a = r0[x], b = r1[x]; d3[x] = s43_to_osd(a == b ? a : s43_lerp31(a, b)); }
            } else {
                for (int x = dx0; x < dx1; x++) { u32 c = s43_lerp31(r0[x], r1[x]); d3[x] = s43_to_rgba_le(c); }
            }
            u32 *tmp = r0; r0 = r1; r1 = tmp;
        } else {
            if (to_osd) {
                for (int x = dx0; x < dx1; x++) d3[x] = s43_to_osd(r0[x]);
            } else {
                for (int x = dx0; x < dx1; x++) d3[x] = s43_to_rgba_le(r0[x]);
            }
        }
#if defined(__arm__)
        if (to_osd) {
            if (dx0 == 0 && dx1 == 960) {
                dcache_clean((void *)d0, (u32)(4 * dst_stride_words) * 4u);
            } else {
                dcache_clean((void *)(d0 + dx0), row_bytes);
                dcache_clean((void *)(d1 + dx0), row_bytes);
                dcache_clean((void *)(d2 + dx0), row_bytes);
                dcache_clean((void *)(d3 + dx0), row_bytes);
            }
        }
#endif
    }
}

static inline void scale43_band(const u32 *src, int src_h, u32 *dst_base, int dst_y0,
                                int dst_stride_words, u32 *ra, u32 *rb, int to_osd) {
    scale43_band_x(src, src_h, 0, 720, dst_base, dst_y0, dst_stride_words, ra, rb, to_osd);
}
