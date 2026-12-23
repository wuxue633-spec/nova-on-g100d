**English** · [简体中文](#zh-cn)

> **Fork 说明（`v0.911-fluid` 分支 / Release）**：本分支基于上游 `SodaPromise/nova-on-g100d` **V0.911 Preview**（`bb7ea39`）构建，同时提供 **无 S9 菜单版（Standard）** 与 **S9 菜单版（S9 Beta / `cache16`）** 两套固件，均适配 **Flash 持久化** 与 **RAM 临时引导** 双路线，并合入了抗撕裂与流畅动画优化。
>
> - **与旧版区别**：此前 `v0.908-fluid-ui` 为 v0.908 单罐侧栏改版；`v0.91-pure-fluid` 为不含 `s9_bridge` 的 V0.91 纯净版；本版 `v0.911-fluid` 跟进上游 V0.911（已修复 #3 S9 关机秒开机卡死），并统一同步双版本优化。
> - **核心修复与优化**：
>   - **S9 菜单抗撕裂**：解除帧末合并刷新（`int defer = 0;`），让 S9 菜单与经典 NOVA 统一走每 4 输出行即时 L1 流式清理（`DCCMVAC + dsb sy`）；取消弹窗 24px 水平滑入位移；翻页直切到位（保留页内高亮条轻快弹簧 `900 → 1150` 与触摸拖拽）。
>   - **胶卷架原地 3D 聚焦弹入**：移除原版横飞/位移残影，改为中心胶卷罐原地微缩放弹入 + 轻微 3D 旋转，触摸滑动改为阈值切卷；进入二级页列表轻盈上滑、返回主页罐体轻转回位。
>   - **跟手弹簧与微交互**：加快列表/高亮/滑块/弹层弹簧阻尼；开场光圈缩短至 `220 ms`；按压高光柔化（`40 → 18`）；卸载/切换提示条缩短至 `450 ms`（底限 `350 ms`，淡入淡出 `90 / 140 ms`），切卷立即清除旧提示；静止 1s 保活仅刷顶栏。
>   - **快速安全落盘 & 启动提示**：保留录像/按键/FNV-1a 安全保护，关菜单约 `0.6 s` 自动落盘 `NOVA.CFG`；开机启动提示缩短至约 `0.4 s`。
> - **适配模式（Flash & RAM 双路线通用）**：
>   - **Flash 持久化模式**：将所选版本的 `G100DLDR.BIN` 覆盖复制到 SD 卡根目录并删除旧 `NOVA.RUN`，保留 `NOVALUTS.BIN` / `NOVA.CFG` / `NOVA.NEW`（无需重刷 Flash）。
>   - **RAM 临时模式**：按 `docs/ram-mode.md` 引导，并替换 SD 卡根目录 `G100DLDR.BIN`（首次使用同时放入 `NOVALUTS.BIN`）。
> - **固件产物与 SHA-256（位于 `dist/firmware-v0.911/`）**：
>   - 无 S9 菜单版（Standard，`270,184 B`）：`4b9563eaa7e3c201a172c15857475f5f4a4bc242f4f806cf949014276445184d`
>   - S9 菜单版（S9 Beta / `cache16`，`350,020 B`）：`76fdcc234db3c039350a9dc0ecc7ef389d7d52ade880b9ee10dc1acfd8c6ddf5`
>   - 共享 LUT 包（`NOVALUTS.BIN`，`721,120 B`）：`bd14acf9eec5be24b6e6ba1f49c0d7b253ea66fe0b229aa640fe01d9875343a8`
> - **致谢**：感谢 [SodaPromise/nova-on-g100d](https://github.com/SodaPromise/nova-on-g100d) 与 [frxncyyy/nova](https://github.com/frxncyyy/nova) 原作者及社区贡献者。

---

<a id="english"></a>

> **NOVA-on-G100D is an independent port of [frxncyyy/nova](https://github.com/frxncyyy/nova) to the Panasonic LUMIX DC-G100D.**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg">
    <img alt="NOVA" src="docs/images/logo-light.svg" width="420">
  </picture>
</p>

<h3 align="center">Film looks, Live LUTs and photo tools for the Panasonic LUMIX DC-G100D</h3>

<p align="center">
  <img alt="Camera: DC-G100D / MC3231" src="https://img.shields.io/badge/camera-DC--G100D%20%2F%20MC3231-FEB518?style=flat-square">
  <img alt="Firmware V1.5" src="https://img.shields.io/badge/firmware-V1.5-555?style=flat-square">
  <img alt="Status: V0.911 Preview" src="https://img.shields.io/badge/status-V0.911%20Preview-orange?style=flat-square">
  <img alt="Licence: MIT + Commons Clause (not for sale)" src="https://img.shields.io/badge/licence-MIT%20%2B%20Commons%20Clause-blue?style=flat-square">
</p>

<p align="center">
  <a href="#getting-started"><b>Get started</b></a> ·
  <a href="docs/features.md"><b>Features</b></a> ·
  <a href="docs/installation-first-time.md"><b>First-time install</b></a> ·
  <a href="docs/ram-mode.md"><b>RAM mode</b></a> ·
  <a href="docs/flash-mode.md"><b>Flash mode</b></a> ·
  <a href="docs/troubleshooting.md"><b>Help</b></a> ·
  <a href="developer/DEVELOPERS.md"><b>For tinkerers</b></a>
</p>

---

**NOVA-on-G100D is an independent community enhancement project for the Panasonic LUMIX DC-G100D V1.5.** It runs from the SD card into the camera's working
memory and adds its own film shelf, real-time colour tables, photo tools and video controls alongside
the camera software.

This repository offers **two ways to run it on a stock V1.5 body**. Choose one:

- **Temporary RAM mode** is the recommended first trial. A small bootstrap and hook live in volatile RAM only. Removing
  the battery clears them and the camera is back to its stock RAM state. Re-run the RAM installer after a full power
  loss.
- **Persistent Flash mode** is the advanced route. The camera's own updater writes two project-signed packages,
  leaving the project public key and a 92-byte SD loader in camera Flash. From then on NOVA starts from the card on
  each boot. Removing the battery no longer removes NOVA. A restore package writes the official component contents
  back when the camera still boots into its updater.

> [!IMPORTANT]
> **V0.911 Preview has been tested on hardware by the project maintainer.** V0.911 Preview ships in two `G100DLDR.BIN`
> editions: **Standard (`main` branch, classic NOVA menu only, 271,144 B)** and **S9 Menu Beta (`beta` branch, adding
> the Lumix S9 style Chinese unified menu, 351,176 B)**. The application UI, native V-Log L auto-bypass, direct live
> preview, firmware slimming, smooth-refresh rendering & expanded LRU Chinese glyph cache, photo tools, active video
> features (including 4K Photo / OpenGate guard and recording-state guard), warm-restart safety, and S9 Beta core
> workflow have all been verified on the DC-G100D, alongside offline ARM build checks, Windows simulator regression and
> installer state-machine tests. Read [Safety and limitations](#safety-and-limitations) and
> [first-time installation](docs/installation-first-time.md) before choosing a route.

## A look inside

<table>
  <tr>
    <td width="33%"><img src="docs/images/screens/06-home-loaded.png" alt="NOVA home screen with a loaded film and five-level battery indicator"><br><sub><b>Home</b>: active film, Live LUT and battery</sub></td>
    <td width="33%"><img src="docs/images/screens/03-detail.png" alt="Film details with tone curve"><br><sub><b>Film details</b>: curve and description</sub></td>
    <td width="33%"><img src="docs/images/screens/07-lut-base.png" alt="Live LUT input base selector"><br><sub><b>Live LUT</b>: choose the input base</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/screens/02-std.png" alt="Film shelf with camera styles"><br><sub><b>Film shelf</b>: camera styles and film looks</sub></td>
    <td><img src="docs/images/screens/04-loaded.png" alt="Confirmation after loading a film"><br><sub><b>Film applied</b>: clear loaded state</sub></td>
    <td><img src="docs/images/screens/11-video.png" alt="Video settings page"><br><sub><b>Video</b>: recording and timing controls</sub></td>
  </tr>
</table>

These are 960×640 simulator captures of the classic NOVA interface; the 75% battery sample is fixed in
the simulator. More screens and notes: [docs/features.md](docs/features.md).

## What you get

### Looks and colour

- **Film shelf and looks** built from the upstream NOVA UI core: colour canisters, grouped film/cinema looks, tone-curve
  and description panels, loaded feedback, and up to 12 optional `LOOKnn.GXL` looks from the card.
- **Look strength and film variants**: blend a film from 0 to 100% in 10% steps and select alternate scans/variants for
  films that provide them.
- **Film white balance**: enable each film's characteristic WB shift before its LUT; warm/cool bias ±12 and
  green/magenta tint ±12.
- **Tone tuner**: contrast, shadows, highlights and midtones from −50 to +50; black level and white level from 0 to 30%.
  A live curve shows the response against the camera baseline.
- **Colour mixer**: eight independent bands (reds, oranges/skin, yellows, greens, cyans, blues, violets, magentas) with
  saturation −100…+100% and hue −24…+24, plus a combined colour-bar view.
- **Live LUT**: real-time preview and packed 9×9×9 colour tables, grouped library with custom card LUTs, first/last-row
  wrap, and camera-style or V-Log L input base for card tables. When the G100D itself is set to its native **V-Log L**
  Photo Style, NOVA automatically bypasses simulated V-Log curve conversion and black lift so V-Log restoration LUTs
  apply cleanly 1:1 without double V-Log. The optional `NOVALUTS.BIN` pack adds 326 film LUT records; two built-in V-Log
  entries remain available without it. Card `.GX3` tables and short-name `.CUB` files in `LUTS` are supported.
- **JPEG grain in photos**: Film default, Off, Low, Standard and High in Fine-tune. Every enabled level was confirmed on
  camera. Grain is a JPEG development feature—RAW, movie and live-view grain are not part of it.

### Overlays and framing

- **Frame guides**: Off, 2.39:1, 2:1, 1.85:1, 16:9, 4:3, 1:1, 4:5 and 9:16 cinema/social-format lines.
- **Outside-frame dimming**: Off, 20%, 40%, 60%, 80% or black, so the area outside the chosen frame is de-emphasised.
- **Safe-area guides**: Off, 90% action-safe or 80% title-safe.

### Camera interface

- **Original NOVA touch menu** ported to the G100D: Looks, Video, Overlays, Interface, Tools and About tabs, plus
  film shelf, Live LUT library, tone tuner and colour mixer sub-pages.
- **Simplified Chinese and English** UI support. Both editions render Chinese directly through the G100D's own stock
  Chinese font with an expanded O(1) hash-indexed LRU glyph cache in RAM (**448 slots / 60 KiB** in Standard; **240
  slots / 33 KiB** in S9 Menu Beta) and pre-warm loading before display writes—no external font file is required.
- **Optional S9 Menu Beta (`beta` branch)**: short-press `MENU` to open the Lumix S9-style Chinese unified menu (covering
  40 native camera sub-screens plus NOVA tools), while holding the configured shortcut still opens classic NOVA.
- **Instant half-shutter exit**: half-pressing the shutter (`S1`) from any NOVA screen immediately exits NOVA and returns
  to live view for autofocus and shooting, matching stock camera behaviour.
- **Interface controls**: language, four accent colours (Lumix yellow, Leica red, Teal, Mono), open-NOVA long press on
  MENU / DISP. / Fn1, live-view status chip, screen startup indicator and touch-control enable.
- **Touch and hardware keys** share the same menu rules. Tap rows, drag to scroll, swipe from the left edge to go back;
  key repeat and a 16-slot touch/key queue keep navigation responsive. PLAY opens film details from the shelf and
  closes NOVA from home.
- **Contextual DISP preview**: only the current page and options that can usefully show a live preview are
  exposed. In Video, the frequency item becomes available only while Synchro Scan is enabled.
- **Battery beside the icon in five steps**: 100%, 75%, 50%, 20% and 5%, using the stock reporting levels.
- **About page**: NOVA version, camera model, firmware, shutter count, power count, port credit and upstream NOVA
  credit.

### Video

- **Recording-time limit control**: remove the 4K 10-minute and FHD 29:59 caps in RAM to show the full card limit;
  restore stock limits without rebooting.
- **FHD bitrate boost** *(temporarily removed in V0.91)*: stock 20–28 Mbps, 50 Mbps and 100 Mbps tiers are hidden while
  high-bitrate stability is investigated.
- **4K bitrate control** *(temporarily removed in V0.91)*: 125/150 Mbps experimental tiers are hidden while recording-stop
  stability is investigated.
- **OpenGate**: oversampled 4:3 capture for 4K 24p/25p/30p, 3968×2976 sensor window to 3328×2496 MP4 with AAC. Switch
  through playback once after toggling to reinitialize the pipeline.
- **Synchro Scan**: 0.1 Hz shutter-frequency control for M/S video, with tune/rollback and recording-state guards.
- **Frequency** from 24.0 to 1000.0 Hz in 0.1 Hz steps, with contextual DISP preview while Synchro Scan is enabled.

Every option, range and behaviour is documented in **[docs/features.md](docs/features.md)**.

## Changelog

### V0.911 Preview (2026-12-23)

- **Stability & GX85-parity bug fixes**:
  - **Fixed S9 Menu power-off warm-restart freeze**: cleanly restores all installed hooks on power-switch OFF→ON warm
    restarts (with battery installed) and on crash-loop skip, with atomic 32-bit aligned hook patching.
  - **Native V-Log L auto-bypass (no double V-Log)**: automatically detects G100D's native V-Log L Photo Style (including
    Custom Photo Style base) and skips simulated `Standard⁻¹ → V-Log L` curve and black lift so V-Log restoration `.CUB`
    LUTs apply cleanly 1:1 on real V-Log L, while keeping full V-Log emulation under Standard and other styles.
  - **Fixed Film Shelf & Live LUT direct live preview (`Try live` / `DISP`)**: entering live preview directly from a
    highlighted film on the Film Shelf or a LUT / `Off` row in Live LUT now applies immediately without needing to step
    left/right first; stepping to `Off` in Live LUT peek also disables the active LUT properly.
  - **Accurate recording-state guard (`p_recording`)**: wired to G100D's real movie-recorder state flags (`evm_recmovr.c`),
    preventing recording-unsafe actions and menu entry while video recording is active.
  - **OpenGate ↔ 4K Photo dual-flag guard**: blocks enabling OpenGate while 4K Photo drive mode is active and
    automatically disables OpenGate with a notice if switched into 4K Photo mode.
  - **Fixed `Fn1` long-press key leak**: suppresses `kbuf[2]` edge events while holding `Fn1` / `DISP.` / `MENU` to open
    NOVA so the underlying stock button action does not trigger.
  - Hardened `.cube` unaligned reads, `NOVA.CFG` write verification, and watchdog heartbeats across SD I/O and visibility
    reapply.
- **Firmware slimming & memory headroom**:
  - Pruned unused accented-Latin glyph/kerning tables and unused icons, RLE-compressed active UI icons, guarded test-only
    `FARPOOL` arrays, and compile-time stripped S9 code/assets from **Standard** (`s9_std_stub.c`).
  - **Standard** shrunk by **124 KiB** (`395,464 B → 271,144 B`, −31.4%); **S9 Menu Beta** shrunk by **44 KiB**
    (`395,468 B → 351,176 B`, −11.2%).
- **UI rendering smoothness, animation speed & zero-stall Chinese glyph cache**:
  - **Expanded LRU + O(1) hash-indexed glyph cache**: expanded from 112 slots / 16 KiB to **240 slots / 33 KiB** (S9
    Beta) and **448 slots / 60 KiB** (Standard) with 128-bucket hash lookup, true LRU eviction, and hot-glyph arena skip,
    eliminating FIFO cache thrashing when returning from Film Shelf / Video Settings / Live LUT back to Home (`81 / 78`
    font IPC misses → `0`).
  - **Two-phase pre-warm rendering**: pre-loads any missing Chinese glyphs on screen changes/inputs before touching the
    live OSD framebuffer, eliminating mid-screen top-to-bottom IPC stalls on cold pages.
  - **Faster 4:3 scaling & 4-row L1 streaming flush**: ARMv7 integer SIMD `uhadd8` scaler (`scale43_fast.h`, zero
    VFP/NEON register use) with source-side OSD byte-order conversion, flat-span fast path, direct row writes, and
    per-4-row (`15 KiB < 32 KiB L1`) lockless `DCCMVAC` flush for Classic NOVA (eliminating 32-row blocky ripples while
    keeping S9's single end-of-frame merged flush).
  - **True real-time animation timing**: reads G100D's 1.6875 MHz hardware down-counter for exact 1:1 spring physics.
  - **Software renderer hot-path speedups**: bit-exact SWAR `blend()`/`fill_span()` (3.2× faster), row-hoisted fixed-point
    `can_backdrop()`/`can_stage()` (2.1× faster), $O(N)$ band-culled `ui_wrap()` (6.3× faster on Settings), 8-word
    unrolled `g_band_hash()`, `BAND_H` 12→24, and removed the 220 ms full-screen dim fade (`tr_on`) on screen switches.

### V0.91 Preview

- **Dual release editions**:
  - **Standard (`main` branch)**: classic NOVA only; short-pressing `MENU` always opens the stock Panasonic menu.
  - **S9 Menu Beta (`beta` branch)**: adds the Lumix S9-style Chinese unified menu on short `MENU`, while long-pressing
    the configured shortcut still opens classic NOVA. Switching between Standard and S9 Beta only requires replacing
    `G100DLDR.BIN` on the SD card root (both editions lock their menu mode independently of `NOVA.CFG`).
- **Fixes & improvements (both editions)**:
  - Fixed a consistent freeze when switching back to the stock LUMIX `STD` Photo Style from any loaded film.
  - Added instant half-shutter (`S1`) exit from any NOVA screen back to live view and autofocus.
  - Temporarily removed unstable experimental high-bitrate video options (FHD bitrate boost and 4K bitrate control).
  - Kept the English `OpenGate` naming in the UI and reduced unnecessary live-view status chip redraws.
- **S9 Menu Beta highlights (`beta` branch)**:
  - Renders Chinese text with the camera's own stock font via UI-task serialization and an in-RAM glyph cache (no external
    font file needed).
  - Bridges 40 native G100D sub-screens, fixes the cold-boot Photo Style exit reboot, and uses batched dirty-band flushes
    for smoother transitions.
  - *Known Beta caveats*: returning from Photo Style may briefly flash 1–2 frames of live view before S9 reappears; popup
    slide-in animations can show minor single-buffer tearing.

## How it works

```
Temporary RAM (recommended first)
  Windows installer ──USB──▶ 92 B Stage-1 + hook in RAM only
                                   │ power-switch restart, battery stays installed
                                   ▼
  stock boot ── mounts SD ──▶ reads G100DLDR.BIN into RAM ──▶ NOVA menu alongside stock camera
remove the battery ──▶ temporary code gone ──▶ stock camera

Persistent Flash (advanced)
  camera updater ──▶ writes signed key package + signed 92 B loader package ──▶ Flash keeps loader only
  every boot ──▶ loader looks for G100DLDR.BIN on SD ──▶ found: load into RAM; absent/rejected: stock path
  restore package ──▶ camera updater writes official component contents back
```

In plain words:

1. **The application is always on SD.** `G100DLDR.BIN` carries NOVA. The camera copies it into RAM; NOVA settings are
   saved separately in `NOVA.CFG` on the card.
2. **RAM mode supplies only a temporary loader.** It never writes camera Flash. The loader and its mount hook disappear
   when all power is removed. Every target is pinned for V1.5 and restricted by an explicit RAM write allow-list.
3. **Flash mode installs only a small carrier.** The persistent part is roughly 200 changed bytes: the project public
   key and Stage-1 loader. Routine NOVA updates replace SD files only.
4. **The installed loader is card-selective.** Without a valid `G100DLDR.BIN` it calls the stock SD registration path
   and returns. The project has no independent recovery from a damaged early boot path, so Flash write risk remains
   real.

## Getting started

Supported target: **Panasonic DC-G100D, internal model MC3231, stock firmware V1.5**. Python automation here targets
**Windows x64**. The camera service interface is a community-researched engineering interface, not a Panasonic public
installer API.

### 1. Prepare the computer

Windows 10/11 x64, Python 3.12 x64, a data-capable USB-C cable, a charged battery and a camera-formatted SD card.

```powershell
python -m pip install -r installer/requirements.txt
```

**First assign the camera's Fn4 button to `AF/AE LOCK`** in the camera button settings. On G100D, holding Fn4 for the
engineering key combination requires that assignment. Then install [Zadig](https://zadig.akeo.ie/) for the one-time
WinUSB binding: put the camera into temporary service mode (camera OFF, hold **Fn4 (assigned to AF/AE LOCK) + WB + DISP**,
switch ON), connect USB, then bind **only `04DA:2370`** to WinUSB. The normal
mass-storage mode is `04DA:2372` and is not used by this installer.

### 2. Choose one route

#### A · Temporary RAM — recommended first

```powershell
python -B installer/g100d_installer.py ram-card --sd E:\
# Insert card, enter service mode with Fn4 (AF/AE LOCK assigned) + WB + DISP, connect USB, then:
python -B installer/g100d_installer.py ram
```

The tool checks the V1.5 version words, stock mount call and untouched RAM cave. It writes 62 Stage-1 halfwords in four
power-switch sessions (20 + 20 + 20 + 2), waits 90 seconds before each new USB session, reads every batch back, then
writes and verifies the four-byte RAM hook. Follow the prompts without removing the battery between sessions.

When it reports success: unplug USB, power-switch OFF→ON keeping the battery installed, and hold the configured entry
key (default `DISP.`) when NOVA's boot prompt appears. Full procedure and failure tree:
**[Temporary RAM mode](docs/ram-mode.md)**.

#### B · Persistent Flash — advanced, writes Flash

> [!WARNING]
> The camera rewrites Flash twice during this route. An interrupted write or early-boot failure may leave it unable to
> start. The restore package works only while the camera still boots into the updater. Read
> [Flash mode risks and recovery](docs/flash-mode.md) first. Do not choose this as your first trial.

```powershell
# Stage 1: signed package enabling the project key in Flash
python -B installer/g100d_installer.py flash-card --step key --sd E:\
python -B installer/g100d_installer.py flash-key
# Unplug USB without removing battery, press PLAYBACK, confirm the camera update prompt (package header 1.51).

# Stage 2: signed package adding the 92-byte SD loader
python -B installer/g100d_installer.py flash-card --step loader --sd E:\
# Insert card, power on normally, press PLAYBACK, confirm the camera update prompt (package header 1.52).
```

`flash-key` is an R2 RAM preparation only. The camera's own updater performs each R3. Full procedure, restore package
and failure boundaries: **[Persistent Flash mode](docs/flash-mode.md)** and
**[First-time installation](docs/installation-first-time.md)**.

## Updating and turning NOVA off

- **Updating or switching editions:** replace `G100DLDR.BIN` (and optionally `NOVALUTS.BIN`) on the SD root with a newer
  verified build, keeping `NOVA.CFG` and personal `LUTS`. Switching between **Standard** and **S9 Menu Beta** only
  requires swapping `G100DLDR.BIN` and power-cycling with a battery pull. No camera Flash rewrite is needed in either route.
- **Temporary RAM:** after the first activation, a power-switch restart within the same battery session can reuse the
  RAM loader. Removing the battery clears it; insert it again and run `ram`. `ram --status` checks status and
  `ram --restore-hook` restores the RAM hook before a reboot.
- **Persistent Flash:** the loader survives battery changes. Remove `G100DLDR.BIN` or the card to start stock. Use
  `flash-card --step restore --sd E:\` to write official component contents back through the camera updater; move the
  NOVA application off the card first. The tool refuses the restore card otherwise.
- More: [Using NOVA](docs/using-nova.md).

## Download and repository contents

The preview assets are in this repository; no separate installer app is required beyond Python and the pinned packages.

| Path | What it is |
|---|---|
| [`dist/firmware-v0.911/`](dist/firmware-v0.911) | Prebuilt V0.911 Preview **Standard** `G100DLDR.BIN` (271,144 B), **S9 Menu Beta** `beta/G100DLDR.BIN` (351,176 B), and optional `NOVALUTS.BIN` (721,120 B). Verify with [`dist/SHA256SUMS.txt`](dist/SHA256SUMS.txt). |
| [`installer/`](installer/) | Windows entry `g100d_installer.py`, USB transport, pinned RAM image, staged Flash containers and offline tests |
| [`developer/`](developer/) | Camera source, PC simulator, build notes, installer architecture and validation plan |
| [`docs/`](docs/) | User guide, route details, screenshots and troubleshooting |
| [`tools/release/`](tools/release/) | Changelog and maintainer release checklist |

The three signed Flash containers (~100.5 MiB each) are distributed primarily as **`flash-assets-v1.5.zip`** in the
**GitHub Release attachments** (recommended — does not consume Git LFS bandwidth and avoids 130-byte LFS pointer files
from GitHub's *Download ZIP*). Extract `flash-assets-v1.5.zip` into the repository root so the files sit at
`installer/flash_assets/{key,loader,restore}/G100DV15.bin`; `flash-card` verifies their SHA-256 against the manifest.
The RAM route needs only the small files in `dist/` and does not require the Flash containers.

## Firmware key material and responsible redistribution

- **The original firmware decryption key is not distributed in this repository.** In particular, the key used to decrypt
  Panasonic DC-G100D V1.5 firmware components is not present in this source tree, documents, JSON files, scripts or Git
  history prepared for publication. Ordinary RAM and Flash users do not need it: the installers use the bundled verified
  assets and public-key manifest only.
- **Private project signing material is also not included.** The project's ECDSA P-256 private scalar, key backups,
  decrypted official firmware images and firmware-encryption/decryption keys stay offline with the maintainer. The public
  key in `installer/project_public_key.json` is verification material and cannot sign packages.
- **Research access to firmware keys is by request only.** Researchers who genuinely need the original-firmware key for
  interoperability work should contact **[sodaxunuo@gmail.com](mailto:sodaxunuo@gmail.com)**. Cloning or downloading the
  repository grants no access to that key; do not commit, upload or share such material through issues, pull requests,
  CI logs or release attachments.

## Safety and limitations

Please read this — it is short.

- **Unofficial community project.** Not made, endorsed or supported by Panasonic. Panasonic and LUMIX are trademarks
  of Panasonic Holdings Corporation. No warranty is provided; a modified camera may affect manufacturer warranty.
- **Only DC-G100D / MC3231 with stock V1.5 is targeted.** Other bodies, regions or firmware versions are untested.
  The installer refuses unexpected version words, mount bytes, code-cave contents or verifier keys before writing.
- **RAM mode has no persistent Flash change.** Worst expected case is a hung current session or black screen; remove
  all power to return to stock RAM. A half-written RAM hook is also cleared by removing the battery. Save card
  data and avoid interrupting card writes.
- **Flash mode is the one irreversible risk.** Two writes happen during installation and one during restoration. A
  power loss, bad contact or early-boot failure can leave a body that does not start; no independent recovery method
  is verified. Use a full battery, reliable connections and no interruptions. Restore is not an independent brick
  recovery service.
- **Do not judge a suspended application by Flash health.** If the card application hangs while stock boot is healthy,
  remove power and the NOVA card, then power up. An installed Flash loader or damaged stock early boot is a different
  failure class.
- **V0.911 Preview application is hardware-tested.** The maintainer confirmed the V0.911 UI, smooth rendering and
  expanded glyph cache, film/LUT/tone tools, native V-Log L auto-bypass, direct live preview, JPEG grain, half-shutter
  exit, warm-restart recovery, photo and playback behaviour, and active video controls (recording-time limit removal,
  OpenGate with 4K Photo guard, and Synchro Scan), plus S9 Menu Beta on the DC-G100D. Unstable high-bitrate options
  remain temporarily removed in this release.
- **Loader internals.** The current 92-byte Stage-1 reloads on each SD mount; the application's task-alive check keeps
  it from creating a duplicate task. See [developer docs](developer/docs/STARTUP.md) for the implementation detail.

## FAQ

<details>
<summary><b>Which route should I use first?</b></summary>

Use **temporary RAM**. It does not write Flash, survives power-switch restarts while the battery stays installed, and
is cleared by removing the battery. Move to persistent Flash only after the RAM route works on that body and
you accept the R3 risk.
</details>

<details>
<summary><b>Will NOVA change my photos when a feature is off?</b></summary>

The stock camera path is used when the menu is closed and no NOVA effect is active. NOVA runs alongside the stock
firmware; video controls change capture parameters only when selected. The V0.911 Preview features listed on this page
have been tested on the camera.
</details>

<details>
<summary><b>Can I use it without the Flash packages?</b></summary>

Yes. RAM route uses `installer/g100d_installer.py ram-card` and `ram`; it never opens `installer/flash_assets/`.
The Flash route alone needs the three signed containers.
</details>

<details>
<summary><b>Do I need NOVALUTS.BIN?</b></summary>

No for boot. The core application starts and has built-in V-Log entries. The optional pack adds 326 film LUT records and
the fuller gallery. Use the bundled verified copy or leave it absent to trial the core.
</details>

<details>
<summary><b>How do I return to stock?</b></summary>

RAM mode: remove the battery; temporary code clears. Card files stay. Persistent Flash mode:
remove `G100DLDR.BIN` or the card to use the stock path, then follow [Flash mode → Restore](docs/flash-mode.md#restoring-the-camera).
The restore update rewrites official component contents but carries the same R3 power-loss risk as installation.
</details>

<details>
<summary><b>Why does a loader, key or package hash matter?</b></summary>

Only V1.5 addresses and signer layout are mapped. A valid package for another camera or firmware does not belong on
this one. Compare bundled files with [`installer/flash_manifest.json`](installer/flash_manifest.json) and
[`dist/SHA256SUMS.txt`](dist/SHA256SUMS.txt). The public key in `installer/project_public_key.json` can verify project
signatures but cannot sign new packages; the private key stays outside the repository.
</details>

<details>
<summary><b>NOVA does not start. Where do I look?</b></summary>

Start with [Troubleshooting](docs/troubleshooting.md). Check that the files are at the **SD root**, use the exact verified
`G100DLDR.BIN`, keep the battery installed across the final RAM power-switch restart, and use the configured long-press
key. For Flash mode, confirm the previous update completed and the card is readable. If the camera itself fails before
normal operation, stop retrying and follow the Flash recovery boundary.
</details>

<details>
<summary><b>Where are the old public “startup/ram” and “build” pages?</b></summary>

This candidate follows the upstream documentation layout. First-time installation is under
[`docs/installation-first-time.md`](docs/installation-first-time.md), route details are
[`docs/ram-mode.md`](docs/ram-mode.md) and [`docs/flash-mode.md`](docs/flash-mode.md), and build/simulator material is in
[`developer/DEVELOPERS.md`](developer/DEVELOPERS.md).
</details>

## Feedback and bug reports

Found a problem or have a camera-test report? Open an issue on the
[GitHub issue tracker](https://github.com/SodaPromise/nova-on-g100d/issues), or contact the maintainer directly at
**[sodaxunuo@gmail.com](mailto:sodaxunuo@gmail.com)**. Include camera/firmware, NOVA version, the route
and exact step, expected versus actual behaviour, and whether the problem repeats. The
[camera-test template](.github/ISSUE_TEMPLATE/camera-test.md) lists the useful fields. Do not send private keys, key
backups, decrypted firmware or an unredacted card image.

## For tinkerers

```text
docs/              user guide, screenshots, logo
developer/         camera source, PC simulator, build notes, installer internals and test plan
  src/             G100D platform layer, linker script, entry assembly
  simulator/       Windows simulator, build script, fonts and generated UI sources
  docs/            startup, imaging, battery and JPEG-grain notes
  DEVELOPERS.md    build, architecture, memory, tests and data-file reference
  INSTALLER.md     RAM/Flash installer design, USB transport, safety invariants, package handling
  TESTPLAN.md      hardware-confirmed V0.911 scope, offline evidence and installer acceptance checklist
installer/         Python engine, pinned RAM image, signed Flash assets, offline tests
tools/release/     changelog and maintainer release checklist
dist/              prebuilt core application and optional resource pack
```

Start here: **[developer/DEVELOPERS.md](developer/DEVELOPERS.md)**. Installer details:
**[developer/INSTALLER.md](developer/INSTALLER.md)**. Before publishing or tagging, use the
**[release checklist](tools/release/RELEASING.md)**.

## Credits and licences

- **NOVA and the G100D port** — camera code, installer tooling, generators, documentation and simulator are licensed
  under [MIT with the Commons Clause](LICENSE): free to use, modify and share; not for sale. Upstream NOVA is by
  [frxncyyy and contributors](https://github.com/frxncyyy/nova). This independent G100D port is maintained by
  **SodaPromise**.
- **Research projects that informed the port** — high-value references include
  [NOVAX9 by hoangphi01](https://github.com/hoangphi01/novax9) for a GX9 port and LUT/firmware organisation;
  [LumixTool](https://github.com/LumiMod/LumixTool) for the pure-RAM activation model on Lumix S5;
  and [Luminol](https://github.com/LumiMod/Luminol) for the small persistent loader/Boot Guard architecture.
  Their models, addresses and code remain their authors' work; G100D-specific mappings were independently derived.
- **Film LUTs and recipes** — **Film-Luts** by Yahia (MIT, 2024), derived from Pat David's film
  HaldCLUTs distributed with G'MIC / RawTherapee (CC BY-SA). **Kodak Gold 200, UltraMax 400, CineStill 800T / 50D
  looks**: [t3mujinpack](https://github.com/t3mujinpack/t3mujinpack) (MIT, © 2017 João Almeida); its licence travels
  with the data in upstream `developer/gen/films_src/t3mujinpack/`. Look recipes:
  [caduceus-ep7](https://cakelesscoder.github.io/caduceus-ep7/) (Apache-2.0) and
  [MFilm / mfilm-canon-film-simulation](https://github.com/HNGSeries/mfilm-canon-film-simulation) (see its repository).
  The optional resource pack carries 326 LUT records derived from the upstream pack. Keep the original notices with
  redistributed data.
- **Fonts** — **Barlow** (SIL OFL 1.1), **Noto Sans** (SIL OFL) and **Material Symbols** (Apache-2.0) are credited by
  upstream NOVA. The S9 Menu Beta renders Chinese text directly through the camera's own stock font service; no external
  Chinese font file is redistributed here.
- **Signed G100D containers** — files in `installer/flash_assets/` are modified DC-G100D V1.5 update containers built for
  this interoperability project and signed with the project key. They are not Panasonic releases. The restore
  container has all 37 official component contents unchanged; container version, header and signature differ.
- **Trademarks** — Film and brand names only identify the look or stock they approximately evoke. NOVA is not
  affiliated with, sponsored by or endorsed by Kodak, Fujifilm, CineStill or any other trademark owner. Panasonic and
  LUMIX identify the supported camera; this project is likewise independent of Panasonic.

See the full [third-party notices](THIRD_PARTY_NOTICES.md). The upstream licence text is kept verbatim in [LICENSE](LICENSE).

<p align="center"><sub>NOVA on G100D is an unofficial community project. Not affiliated with Panasonic. No warranty.</sub></p>

---

<a id="zh-cn"></a>

> **NOVA-on-G100D 是 [frxncyyy/nova](https://github.com/frxncyyy/nova) 面向 Panasonic LUMIX DC-G100D V1.5 的独立移植项目。**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg">
    <img alt="NOVA" src="docs/images/logo-light.svg" width="420">
  </picture>
</p>

<h3 align="center">为 Panasonic LUMIX DC-G100D 带来胶片风格、实时 LUT 和拍摄工具</h3>

<p align="center">
  <img alt="机型：DC-G100D / MC3231" src="https://img.shields.io/badge/camera-DC--G100D%20%2F%20MC3231-FEB518?style=flat-square">
  <img alt="固件 V1.5" src="https://img.shields.io/badge/firmware-V1.5-555?style=flat-square">
  <img alt="状态：V0.911 Preview" src="https://img.shields.io/badge/status-V0.911%20Preview-orange?style=flat-square">
  <img alt="许可：MIT + Commons Clause（不可售卖）" src="https://img.shields.io/badge/licence-MIT%20%2B%20Commons%20Clause-blue?style=flat-square">
</p>

<p align="center">
  <a href="#快速开始"><b>快速开始</b></a> ·
  <a href="docs/features.md"><b>功能</b></a> ·
  <a href="docs/installation-first-time.md"><b>首次安装</b></a> ·
  <a href="docs/ram-mode.md"><b>RAM 模式</b></a> ·
  <a href="docs/flash-mode.md"><b>Flash 模式</b></a> ·
  <a href="docs/troubleshooting.md"><b>排错</b></a> ·
  <a href="developer/DEVELOPERS.md"><b>开发者</b></a> ·
  <a href="#english"><b>English</b></a>
</p>

---

**NOVA-on-G100D 是面向 Panasonic LUMIX DC-G100D V1.5 的独立社区增强项目。** 它从 SD 卡进入相机工作内存，在原厂拍摄软件旁提供胶片架、实时调色、照片颗粒、构图辅助和视频工具。

本仓库为**原厂 V1.5 机身**提供两条可选择的运行路线：

- **临时 RAM 模式（推荐先试）**：只把很小的引导器与钩子写入易失 RAM。拔出电池后临时代码消失，重新激活即可。完全不写机身 Flash。
- **持久 Flash 模式（进阶）**：由相机自己的升级器写入两个项目签名包，在 Flash 中留下项目公钥和 92 B 的 SD 加载器。此后每次开机从卡上载入 NOVA，更换或取出电池仍保留。恢复包可由相机升级器写回官方组件内容。

> [!IMPORTANT]
> **V0.911 Preview 已由项目维护者在实机上测试验收。** V0.911 Preview 提供两个大幅瘦身后的 `G100DLDR.BIN` 版本：**标准版（`main` 分支，仅经典 NOVA 菜单，271,144 B）** 与 **S9 菜单 Beta 版（`beta` 分支，新增 Lumix S9 风格中文统一菜单，351,176 B）**。应用界面、流畅渲染与扩容 LRU 中文字库缓存、原生 V-Log L 自动防双重叠加、胶片/LUT 直接实时预览、JPEG 颗粒、当前启用的视频功能（含 4K 照片与 OpenGate 互斥保护、录像状态检测）、S9 关机热重启修复以及 S9 Beta 核心流程均已在 DC-G100D 实机验证，并通过离线 ARM 构建检查、Windows 模拟器回归和安装器状态机测试。操作前请阅读[安全与限制](#安全与限制)和[首次安装](docs/installation-first-time.md)。

## 界面一览

<table>
  <tr>
    <td width="33%"><img src="docs/images/screens/06-home-loaded.png" alt="NOVA 首页：已加载胶片与五档电量"><br><sub><b>首页</b>：胶片、Live LUT、电量</sub></td>
    <td width="33%"><img src="docs/images/screens/03-detail.png" alt="胶片详情与色调曲线"><br><sub><b>胶片详情</b>：曲线与简介</sub></td>
    <td width="33%"><img src="docs/images/screens/07-lut-base.png" alt="Live LUT 输入基底"><br><sub><b>Live LUT</b>：选择输入基底</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/screens/02-std.png" alt="相机格调与胶片架"><br><sub><b>胶片架</b>：格调与胶片风格</sub></td>
    <td><img src="docs/images/screens/04-loaded.png" alt="胶片加载确认"><br><sub><b>加载完成</b>：明确显示状态</sub></td>
    <td><img src="docs/images/screens/11-video.png" alt="视频设置页"><br><sub><b>视频</b>：录制与时序控制</sub></td>
  </tr>
</table>

截图为经典 NOVA 界面的 960×640 模拟器画面；75% 电量是模拟器固定样例。更多截图与说明见 [docs/features.md](docs/features.md)。

## 功能

### 胶片与色彩

- **胶片架与 Look 库**：基于上游 NOVA UI 核心，包含彩色胶片罐、分组的胶片/电影风格、色调曲线与简介、加载反馈，以及最多 12 个卡载 `LOOKnn.GXL` 自定义 Look。
- **强度与胶片版本**：胶片强度 0–100%，以 10% 步进混合；有多个扫描版本的电影胶片可切换 Film variant。
- **胶片白平衡**：启用每种胶片在 LUT 前的特征白平衡偏移，并可手动调整暖/冷 ±12、绿/洋红 ±12。
- **影调微调 Tone tuner**：对比度、阴影、高光、中间调 −50…+50；黑位、白位 0…30%，实时曲线对照原厂基线。
- **八色彩色混合器 Colour mixer**：红、橙/肤色、黄、绿、青、蓝、紫、洋红八路独立饱和度 −100…+100%，色相偏移 −24…+24，并有综合彩条视图。
- **Live LUT**：实时预览与 9×9×9 色表烘焙；按组浏览资源库和卡载自定义 LUT，首尾行循环跳转；卡载 LUT 可选相机风格或 V-Log L 输入基底。当 G100D 机身已开启原厂 **V-Log L** 照片格调时，NOVA 自动跳过模拟 V-Log 曲线与抬黑，直接 1:1 套用 V-Log 还原 LUT，避免双重 V-Log 灰上加灰。可选 `NOVALUTS.BIN` 提供 326 条胶片 LUT，不装资源包也有两条内置 V-Log 条目。支持卡上 `.GX3` 及 `LUTS` 下的 8.3 短名 `.CUB`。
- **照片 JPEG 原生颗粒**：微调页提供胶片默认、关闭、弱、标准、强五档；每个启用档位均已在机身确认。颗粒只属于 JPEG 显影，RAW、视频及实时取景颗粒不在该功能内。

### 构图与覆盖层

- **画幅框线 Frame guide**：关闭、2.39:1、2:1、1.85:1、16:9、4:3、1:1、4:5、9:16，覆盖电影与社交媒体常用画幅。
- **框外压暗 Outside the frame**：关闭、20%、40%、60%、80%、纯黑，让裁切区域之外自然降权。
- **安全框 Safe area**：关闭、90% 动作安全框、80% 字幕标题安全框。

### 相机界面

- **原版 NOVA 触控菜单**移植到 G100D：Looks、Video、Overlays、Interface、Tools、About 六个主标签，以及胶片架、Live LUT 库、影调曲线、彩色混合器等子页。
- **简体中文与英文**：界面支持中英文切换；两版均直接调用 G100D 原厂中文字库，配合扩容后的 O(1) 哈希 LRU 内存字形缓存（标准版 **448 槽 / 60 KiB**，S9 Beta 版 **240 槽 / 33 KiB**）与写显存前缺字预热，无需任何外部字体文件。
- **可选 S9 菜单 Beta 版（`beta` 分支）**：短按 `MENU` 呼出 Lumix S9 风格中文统一菜单（整合 40 项原厂二级设置与 NOVA 工具），长按自定义快捷键仍呼出经典 NOVA。
- **任意界面半按快门即时退出**：在任意 NOVA 页面下只要半按快门（`S1`），就会立即退出 NOVA 回到取景对焦，操作逻辑与原厂固件保持一致。
- **界面设置**：即时切换语言；四种强调色（Lumix yellow、Leica red、Teal、Mono）；长按 MENU / DISP. / Fn1 呼出 NOVA；实时取景状态条；启动提示；触控开关。
- **触屏与按键统一逻辑**：点按条目、拖动滚动、从左边缘滑回；按键连发与 16 槽按键/触控队列提升响应。胶片架内 PLAY 打开胶片详情，首页 PLAY 关闭 NOVA 回到原厂取景。
- **上下文 DISP 透视**：只对当前页面与可实时调节的控件开放；视频页频率项仅在 Synchro Scan 开启时可透视。
- **五档电量**：电池图标旁显示 100%、75%、50%、20%、5%，采用原厂可读档位。
- **About 页面**：NOVA 版本、相机型号、固件版本、快门计数、开机计数、移植者 SodaPromise 与上游 NOVA 作者 frxncyyy。

### 视频

- **录像时长限制控制**：在 RAM 中解除 4K 10 分钟、FHD 29:59 限制，显示 SD 卡可用上限；可随时恢复原厂限制。
- **FHD 码率提升** *(V0.91 临时移除)*：原厂 20–28 Mbps、50 Mbps、100 Mbps 三档当前已临时隐藏，待后续进一步排查高码率录像稳定性后再恢复。
- **4K 码率控制** *(V0.91 临时移除)*：125 Mbps、150 Mbps 实验档位当前已临时隐藏，待后续排查停录稳定性后再恢复。
- **OpenGate**：4K 24p/25p/30p 的超采样 4:3 片门全开，3968×2976 传感器窗口采集、输出 3328×2496 MP4 + AAC；切换后经一次回放/半按快门完成管线重新初始化。
- **Synchro Scan 同步扫描**：视频 M/S 模式的快门频率转曝光行时序控制，0.1 Hz 步进，支持录制状态限制与调节失败回滚。
- **Frequency 频率**：24.0–1000.0 Hz，0.1 Hz 步进，用于消除 LED 屏幕/灯光频闪；启用同步扫描时可实时透视。

以上功能及范围详见 [docs/features.md](docs/features.md)。

## 更新日志

### V0.911 Preview（2026-12-23）

- **稳定性与 GX85 对齐修复**：
  - **修复 S9 菜单状态下直接关机热重启卡死**：在 `nova_task` 启动与崩溃循环跳过路径完整还原所有已安装钩子，并使用 32 位原子写补丁，电源开关 OFF→ON 热重启稳定无卡死；
  - **G100D 原厂真 V-Log L 自动识别防双重叠加**：自动检测机身当前是否处于原厂 V-Log L 照片格调（含自定义格调基底），若是则自动跳过 `Standard⁻¹ → V-Log L` 模拟曲线与 `resample_lift` 抬黑，将 V-Log 还原 `.CUB` 1:1 裸套在真 V-Log L 上；在标准等普通格调下仍保留与 GX85 一致的完整模拟转换；
  - **修复胶片架与实时 LUT「直接实时预览不生效」Bug**：在胶片架选中未加载胶片、或在实时 LUT 高亮任意 LUT/「关闭」行时，直接按 `DISP` 或点「实时预览」立即生效，无需再左右切换一次；实时 LUT 预览中切到「关闭」行也会同步关闭当前 LUT；
  - **修复录像状态检测（`p_recording`）**：对接 G100D 真实 `evm_recmovr.c` 录制状态标志，录像期间可靠拦截菜单呼出与不安全操作；
  - **补齐 OpenGate 与 4K 照片模式双向互斥保护**：4K 照片模式下禁止开启 OpenGate 并提示；开着 OpenGate 切入 4K 照片模式时自动关闭 OpenGate 并提示；
  - **修复长按 `Fn1` 呼出 NOVA 按键泄漏**：长按 `Fn1` / `DISP.` / `MENU` 期间同步屏蔽 `kbuf[2]` 边沿位，不再误触发原厂功能；
  - 补齐 `.cube` 非对齐读取修复、`NOVA.CFG` 写入校验加固以及 SD I/O 与图层刷新期间看门狗喂狗保护。
- **固件瘦身与内存扩容**：
  - 裁剪未使用重音拉丁字形/字距表与未引用图标，将启用图标压缩为 4-bit RLE，收拢仅回归测试使用的 `FARPOOL` 缓冲，并为**标准版**在编译期彻底剥离 S9 代码与资源（`s9_std_stub.c`）；
  - **标准版**瘦身 **124 KiB**（`395,464 B → 271,144 B`，缩减 31.4%）；**S9 菜单 Beta 版**瘦身 **44 KiB**（`395,468 B → 351,176 B`，缩减 11.2%），腾出充足空间用于扩容字库缓存。
- **界面渲染流畅度、动画时序与字库缓存全面优化**：
  - **扩容 LRU + O(1) 哈希中文字库缓存**：从 112 槽 / 16 KiB 扩容至 **240 槽 / 33 KiB**（S9 Beta）与 **448 槽 / 60 KiB**（标准版），采用 128 桶哈希查表、真 LRU 淘汰与 arena 热字跳过策略，彻底根治从胶片页/视频设置/实时 LUT 退回主菜单时的 FIFO 缓存雪崩（字库跨任务 IPC 未命中从 `81 / 78 次` 降至 **`0 次`**）；
  - **两阶段「先预热缺字，再写显存」渲染**：切屏或按键/触控时先以零像素写入模式预热本页缺失汉字，再一次性高速刷出显存，消除冷启动首次进页时边等字边从上往下卡顿加载的观感；
  - **高速 4:3 缩放与 4 行 L1 流式刷出（`scale43_fast.h`）**：采用 ARMv7 通用寄存器整数 SIMD 指令 `uhadd8`（零浮点/NEON 寄存器占用）、源端 OSD 字节序转换、纯色块快路径与 `d0` 直写；Classic NOVA 采用每 4 行（`15 KiB < 32 KiB L1`）无锁 `DCCMVAC + dsb sy` 边写边刷，消除 32 行大块状波纹，S9 菜单继续保留帧末合并刷出；
  - **硬件 1.6875 MHz 定时器精确动画配速**：直接读取 G100D 硬件自由计数定时器，弹簧与切页动画保持 1:1 真实时间速度；
  - **软件渲染热路径全面提速**：逐位精确的 SWAR `blend()`/`fill_span()`（提速 3.2×）、行外提无除法 `can_backdrop()`/`can_stage()`（提速 2.1×）、条带裁剪与 $O(N)$ 中文换行的 `ui_wrap()`（设置页文字提速 6.3×）、8 字展开 `g_band_hash()`、`BAND_H` 12→24，并取消切屏 220ms 全屏淡入黑幕 `tr_on`。

### V0.91 Preview

- **双版本并行发布**：
  - **标准版（`main` 分支，无 S9 菜单）**：仅保留经典 NOVA；短按 `MENU` 始终进入松下原厂菜单，适合追求稳定日常使用的用户。
  - **S9 菜单 Beta 版（`beta` 分支）**：短按 `MENU` 进入 Lumix S9 风格中文统一菜单，长按已配置的快捷键仍进入经典 NOVA。两个版本之间切换只需替换 SD 卡根目录的 `G100DLDR.BIN`（两版各自锁定菜单模式，不会受旧 `NOVA.CFG` 互相干扰）。
- **通用修复与优化（两版共享）**：
  - 修复在任意胶片下切回 LUMIX 原厂 `STD` 格调时固定卡死的问题；
  - 新增任意 NOVA 界面半按快门（`S1`）即时退出并返回取景对焦；
  - 临时移除不稳定的实验性高码率视频档位（FHD 码率提升、4K 码率控制）；
  - 界面名称统一保留 `OpenGate`，并减少取景状态条不必要的重复绘制。
- **S9 菜单 Beta 版说明（`beta` 分支）**：
  - 通过 UI 任务串行化直接调用相机原厂中文字库，配合内存字形缓存，无需外置字体文件；
  - 接管 40 项 G100D 原厂二级设置界面，修复冷开机进出「照片格调」触发重启的问题，并通过批量刷缓存提升页面切换流畅度；
  - *Beta 已知小现象*：从「照片格调」返回 S9 菜单时，屏幕可能会闪过 1–2 帧取景画面；弹窗滑入动画存在轻微单缓冲撕裂感。

## 工作原理

```
临时 RAM（推荐先试）
  Windows 安装器 ──USB──▶ 92 B Stage-1 + 4 B 钩子只写 RAM
                                   │ 保持电池，只拨电源开关重启
                                   ▼
  原厂启动 ──挂载 SD──▶ 读取 G100DLDR.BIN 入 RAM ──▶ NOVA 菜单与原厂相机并存
  拔出电池 ──▶ 临时代码消失 ──▶ 原厂

持久 Flash（进阶）
  相机升级器 ──▶ 写入已签名 key 包 + 含 92 B 加载器的已签名包 ──▶ Flash 只留小型加载器
  每次开机 ──▶ 加载器在 SD 找 G100DLDR.BIN ──▶ 找到则读入 RAM；没有或开头不对则回原厂
  恢复包 ──▶ 相机升级器写回与官方 V1.5 相同的 37 个组件明文
```

1. **应用本体始终在 SD 卡**：`G100DLDR.BIN` 被原厂启动流程复制到 RAM 运行；设置另存卡上 `NOVA.CFG`。
2. **RAM 模式只借住易失内存**：92 B Stage-1、路径、状态与 4 B 挂载钩子全部由严格白名单写入，拔出电池即清。之后重新运行安装器即可再次加载。
3. **Flash 模式只安装搬运工**：持久改动约 200 B（项目公钥 + Stage-1）。之后更新功能只需替换卡上应用，不重复写机身 Flash。
4. **加载器按卡决定是否运行**：卡上没有有效 `G100DLDR.BIN` 时调用原厂卷注册路径并返回。项目没有独立救砖方法，因此 Flash 写入风险真实存在。

## 快速开始

仅支持 **Panasonic DC-G100D，内部型号 MC3231，原厂固件 V1.5**。自动化主机端面向 **Windows x64**。工程服务接口来自社区研究，不是松下公开安装接口。

### 1. 准备电脑和工程模式

Windows 10/11 x64、Python 3.12 x64、可传数据的 USB-C 线、充足电量、相机格式化的 SD 卡（根目录有 `DCIM`）。

> [!TIP]
> **在 G100D 上使用 `Fn4 + WB + DISP` 组合键之前，必须先把相机的 `Fn4` 按钮功能设为 `AF/AE LOCK`。** 设置保存在相机中，之后关机再按组合键即可。

```powershell
python -m pip install -r installer/requirements.txt
```

安装 [Zadig](https://zadig.akeo.ie/) 做一次 WinUSB 绑定：先在相机菜单将 **Fn4 设为 AF/AE LOCK**；相机 OFF，按住 **Fn4（AF/AE LOCK）+ WB + DISP** 开机进入工程模式，接 USB；只将 **`04DA:2370`** 绑定 WinUSB。正常大容量存储模式是 `04DA:2372`，本安装器不使用它。

### 2. 选择一条路线

#### A · 临时 RAM（推荐先试）

```powershell
python -B installer/g100d_installer.py ram-card --sd E:\
# 插卡；Fn4 已设为 AF/AE LOCK 后，按住 Fn4 + WB + DISP 进工程模式并接 USB，然后：
python -B installer/g100d_installer.py ram
```

工具只读核对两个 V1.5 版本半字、原厂挂载字节和未使用代码洞。按 `20+20+20+2` 个半字分四次电源开关会话写入 62 个 Stage-1 半字；每个新 USB 会话前等待 90 秒，每批回读，最后写并验证 4 B 钩子。会话之间**不要拔出电池**。

报告成功后：拔 USB，保持电池安装，只拨电源开关 OFF→ON；启动提示出现时长按已配置入口键（默认 `DISP.`）。详细过程与失败处理：[临时 RAM 模式](docs/ram-mode.md)。

#### B · 持久 Flash（进阶，会写 Flash）

> [!WARNING]
> 此路线由相机升级器写入 Flash 两次，恢复官方内容时再写一次。写入中断或早期启动失败可能使相机无法开机；恢复包只在相机仍能启动并进入更新界面时有效。先读 [Flash 风险与恢复边界](docs/flash-mode.md)。首次上机先走 RAM 路线。

```powershell
# 第 1 阶段：启用 Flash 中项目公钥的签名包
python -B installer/g100d_installer.py flash-card --step key --sd E:\
python -B installer/g100d_installer.py flash-key
# 成功提示后不断电，拔 USB，按回放键并在相机确认更新提示（容器头版本 1.51）。

# 第 2 阶段：添加 92 B SD 加载器的签名包
python -B installer/g100d_installer.py flash-card --step loader --sd E:\
# 插卡正常开机，按回放键并在相机确认更新提示（容器头版本 1.52）；重启后加载器自动启动卡上 NOVA。
```

`flash-key` 只是 R2 的 RAM 公钥准备；真正 R3 写 Flash 由相机官方升级器在用户确认后执行。恢复和完整步骤见[持久 Flash 模式](docs/flash-mode.md)和[首次安装](docs/installation-first-time.md)。

## 更新与关闭 NOVA

- **更新应用与切换版本**：用较新且已核验的 `G100DLDR.BIN`/`NOVALUTS.BIN` 替换 SD 根目录文件，保留 `NOVA.CFG` 和个人 `LUTS`。在**标准版**与 **S9 菜单 Beta 版**之间切换，也只需替换根目录 `G100DLDR.BIN` 并拔电池重开即可；两条路线都不需要为应用更新重写 Flash。
- **临时 RAM**：电池未拔的电源开关重启可继续加载；拔出电池后重新装入并重跑 `ram`。`ram --status` 只读查看，`ram --restore-hook` 在重启前撤销 RAM 钩子。
- **持久 Flash**：加载器跨换电池保留。移除 `G100DLDR.BIN` 或卡就回原厂路径。恢复官方组件内容：先把卡上应用移到备份目录，再运行 `flash-card --step restore --sd E:\`，插卡后按回放键确认。
- 更多：[使用 NOVA](docs/using-nova.md)。

## 仓库内容

| 路径 | 内容 |
|---|---|
| [`dist/firmware-v0.911/`](dist/firmware-v0.911) | 预编译 V0.911 Preview **标准版** `G100DLDR.BIN`（271,144 B）、**S9 菜单 Beta 版** `beta/G100DLDR.BIN`（351,176 B）与可选 `NOVALUTS.BIN`（721,120 B）；用 [`dist/SHA256SUMS.txt`](dist/SHA256SUMS.txt) 核对 |
| [`installer/`](installer/) | Windows 入口 `g100d_installer.py`、USB 传输、固定 RAM 镜像、Flash 签名包与离线测试 |
| [`developer/`](developer/) | 相机源码、PC 模拟器、构建与架构说明、安装器内部文档、测试计划 |
| [`docs/`](docs/) | 用户指南、两条路线、截图、排错 |
| [`tools/release/`](tools/release/) | 更新记录与维护者发布检查表 |

三份已签名 Flash 容器（各约 100.5 MiB）**首选从 GitHub Release 附件下载 `flash-assets-v1.5.zip`**（不占 Git LFS 流量，也避免直接点 Download ZIP 拿到 130 字节的 LFS 占位文件）。下载后直接解压到仓库根目录，即可自动落位到 `installer/flash_assets/{key,loader,restore}/G100DV15.bin`，`flash-card` 会自动核对 SHA-256。**RAM 路线只需要 `dist/` 中的小文件，不需要下载 Flash 容器。**

## 固件密钥与负责任再分发

- **原厂固件的解密密钥不随本仓库分发。** 尤其是用于解密 Panasonic DC-G100D V1.5 固件各组件的密钥，不存在于本次准备公开的源码树、文档、JSON、脚本或 Git 历史中。普通 RAM/Flash 用户不需要它：安装器只使用随仓库提供的已验证资产和公钥清单。
- **项目私有签名材料同样不在仓库中。** 本项目的 ECDSA P-256 私有标量、密钥备份、解密后的官方固件镜像，以及固件加密/解密密钥均只由维护者离线保管。`installer/project_public_key.json` 中的项目公钥只是验签材料，不能签发固件包。
- **固件密钥仅供研究用途按需联系获取。** 确因互操作性研究需要使用原厂固件密钥的研究者，请发送邮件至 **[sodaxunuo@gmail.com](mailto:sodaxunuo@gmail.com)**。克隆或下载仓库并不包含该密钥的访问权限；不要通过 issue、pull request、CI 日志、提交记录或 Release 附件提交、上传或分享此类材料。

## 安全与限制

请读完，很短。

- **非官方社区项目。** 与 Panasonic 无关联，未获其认可或支持。Panasonic、LUMIX 是松下控股商标。不提供保证；改装可能影响原厂保修。
- **只针对 DC-G100D / MC3231 / 原厂 V1.5。** 其他机身、地区版本或固件未验证。安装器在写前拒绝非预期版本字、挂载点、代码洞内容或验签公钥。
- **RAM 模式不改 Flash。** 预期最坏情况是本次会话挂起或黑屏；断开全部供电（拔出电池）回原厂 RAM。钩子写到一半也由拔出电池清除。操作时避免打断卡写入并备份卡数据。
- **Flash 模式是唯一不可逆风险点。** 安装写两次、恢复写一次。掉电、接点不良或早期启动失败可能让机身无法启动，未验证独立救砖方法。使用满电、可靠直连并保持全程不中断；恢复包不是独立救砖服务。
- **区分卡上应用挂起与机身启动失败。** 应用卡死而原厂启动链健康时，断开供电并移除 NOVA 卡再上电；已写 Flash 加载器或原厂早期路径故障是另一类问题，换卡无法撤销。
- **V0.911 Preview 应用已经实机验收。** 维护者确认 V0.911 的流畅渲染界面与扩容字库缓存、胶片/LUT/影调工具、原厂 V-Log L 自动防双重叠加、直接实时预览、半按快门退出、S9 关机热重启、照片与回放、JPEG 颗粒，以及录像时长限制解除、OpenGate（含 4K 照片互斥保护）、Synchro Scan 和 S9 菜单 Beta 核心流程均已在 DC-G100D 上实机验证。不稳定的高码率实验项仍在本版本临时隐藏。
- **加载器内部说明。** 当前 92 B Stage-1 每次 SD 挂载都会重新读入应用，应用通过任务存活检查避免重复创建任务；这是实现细节，详见[开发文档](developer/docs/STARTUP.md)。

## 常见问题

<details>
<summary><b>先选哪条路线？</b></summary>

先用**临时 RAM**：不写 Flash，保持电池拨电源开关可重启，拔出电池即清除。确认这台机身、卡和路线稳定后，再评估是否接受 R3 风险进入持久 Flash。
</details>

<details>
<summary><b>关闭功能后会影响我的照片吗？</b></summary>

菜单关闭且未启用 NOVA 效果时使用原厂路径。NOVA 与原厂固件并行运行；视频选项只在主动选择时改变采集参数。本页列出的 V0.911 Preview 功能已经过相机测试。
</details>

<details>
<summary><b>不下载 Flash 大包可以用吗？</b></summary>

可以。RAM 路线只运行 `ram-card` 和 `ram`，不会打开 `installer/flash_assets/`。只有 Flash 路线需要三份签名容器。
</details>

<details>
<summary><b>一定要 NOVALUTS.BIN 吗？</b></summary>

启动核心不需要。无包也有内置 V-Log 条目；可选资源包增加 326 条胶片 LUT 和更完整的展示内容。可以复制仓库随附的已核验版本，也可以先不带包试用。
</details>

<details>
<summary><b>怎样回原厂？</b></summary>

RAM：拔出电池，临时代码消失，卡上应用与设置保留。Flash：移除 `G100DLDR.BIN` 或整张卡即回原厂路径；要写回官方组件内容，按 [Flash 模式 → 恢复](docs/flash-mode.md#restoring-the-camera) 操作。恢复与安装有同样的 R3 掉电风险。
</details>

<details>
<summary><b>为什么加载器、密钥或包哈希重要？</b></summary>

只有 V1.5 的地址与签名布局已定位。其他相机或固件的包不属于这台机身。将附带文件与 [`installer/flash_manifest.json`](installer/flash_manifest.json)、[`dist/SHA256SUMS.txt`](dist/SHA256SUMS.txt) 比较。`installer/project_public_key.json` 只有可验证项目签名的公钥，不能用于签新包；私钥不在仓库。
</details>

<details>
<summary><b>NOVA 不出现怎么办？</b></summary>

先看[故障排查](docs/troubleshooting.md)。核对文件在 **SD 根目录**、`G100DLDR.BIN` 哈希正确、最后 RAM 电源开关重启时电池一直装着、长按了已配置入口键。Flash 模式还要确认上一阶段更新完成且卡可读。若相机在正常操作前就启动失败，停止重试并按 Flash 恢复边界处理。
</details>

<details>
<summary><b>旧的 startup/ram、build 等页面去哪了？</b></summary>

本候选采用与上游一致的用户/开发者分区。首次安装在 [`docs/installation-first-time.md`](docs/installation-first-time.md)，路线细节在 [`docs/ram-mode.md`](docs/ram-mode.md)、[`docs/flash-mode.md`](docs/flash-mode.md)，构建与模拟器在 [`developer/DEVELOPERS.md`](developer/DEVELOPERS.md)。
</details>

## Bug 反馈与联系

遇到问题或愿意提供实机测试结果，可以：

- 在 GitHub [Issues](https://github.com/SodaPromise/nova-on-g100d/issues) 提交 issue，建议使用[实机测试模板](.github/ISSUE_TEMPLATE/camera-test.md)；
- 或直接联系维护者：**[sodaxunuo@gmail.com](mailto:sodaxunuo@gmail.com)**。

请附相机/固件版本、NOVA 版本、所选路线和进行到哪一步、期望与实际现象、是否可重复。不要发送私钥、密钥备份、解密固件或含个人照片的完整卡镜像。

## 开发者

```text
docs/              用户指南、截图、Logo
developer/         相机源码、PC 模拟器、构建说明、安装器内部文档、测试计划
  src/             G100D 平台层、链接脚本、入口汇编
  simulator/       Windows 模拟器、构建脚本、字体与生成 UI 源码
  docs/            启动、成像、电量、JPEG 颗粒技术记录
  DEVELOPERS.md    构建、架构、内存、测试与卡数据参考
  INSTALLER.md     RAM/Flash 安装器设计、USB 传输、安全约束、包处理
  TESTPLAN.md      已确认范围、离线证据与安装器验收矩阵
installer/         Python 引擎、固定 RAM 镜像、签名 Flash 资产、离线测试
tools/release/     更新记录与维护者发布检查表
dist/              预编译核心应用与可选资源包
```

入口：[developer/DEVELOPERS.md](developer/DEVELOPERS.md) · [developer/INSTALLER.md](developer/INSTALLER.md) · [发布检查表](tools/release/RELEASING.md)。

## 致谢与许可

- **NOVA 与 G100D 移植**：相机代码、安装工具、生成器、文档及模拟器采用 [MIT + Commons Clause](LICENSE)——可自由使用、修改、分享，不可售卖。上游 NOVA 由 [frxncyyy 及贡献者](https://github.com/frxncyyy/nova)开发；G100D 移植由 **SodaPromise** 维护。
- **研究阶段参考的高价值项目**：
  - [NOVAX9（hoangphi01）](https://github.com/hoangphi01/novax9)：GX9 移植、LUT 与固件组织方式；
  - [LumixTool（LumiMod）](https://github.com/LumiMod/LumixTool)：Lumix S5 上纯 RAM 激活、电源开关重启保留、拔电池还原的路线参考；
  - [Luminol（LumiMod）](https://github.com/LumiMod/Luminol)：小型持久底座、SD 插件加载与 Boot Guard 思路；
  
  各项目的型号、地址与代码属于各自作者；G100D 的具体定位、实现与打包由本项目独立完成。
- **胶片 LUT 与配方**：
  - **Film-Luts**：Yahia（MIT，2024），源自 Pat David 的 film HaldCLUTs，由 G'MIC / RawTherapee 分发（CC BY-SA）。
  - **柯达金 200、UltraMax 400、CineStill 800T / 50D 造型**：[t3mujinpack](https://github.com/t3mujinpack/t3mujinpack)（MIT，© 2017 João Almeida）；其许可证随上游数据一同提供于 `developer/gen/films_src/t3mujinpack/`。
  - **Look 配方**：[caduceus-ep7](https://cakelesscoder.github.io/caduceus-ep7/)（Apache-2.0）、[MFilm / mfilm-canon-film-simulation](https://github.com/HNGSeries/mfilm-canon-film-simulation)（详见其仓库）。
  - 可选资源包中的 326 条 LUT 记录由上游资源包派生；再分发时须保留原声明。
- **字体与字形**：
  - 上游 NOVA 使用的 **Barlow**（SIL OFL 1.1）、**Noto Sans**（SIL OFL）、**Material Symbols**（Apache-2.0）。
  - S9 菜单 Beta 版直接调用相机原厂中文字库渲染中文，仓库不附带或分发额外中文字体文件。
- **已签名 G100D 容器**：`installer/flash_assets/` 是本项目为互操作性研究构建的修改版 DC-G100D V1.5 更新容器，由项目密钥签名，不是 Panasonic 发布物。恢复容器 37 个官方组件内容逐字节未改，仅容器版本/头/签名不同；各包不改写版本戳，相机显示的固件版本仍为原厂 V1.5。
- **商标与品牌名称**：胶片和品牌名称仅用于识别外观大致对应的胶片风格；NOVA 与 Kodak、Fujifilm、CineStill 或其他商标所有者均无关联，也未获其认可或赞助。Panasonic、LUMIX 用于识别支持的相机平台，本项目同样独立于 Panasonic。

完整声明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)，上游许可原文保留在 [LICENSE](LICENSE)。

<p align="center"><sub>NOVA on G100D 是独立社区项目，与 Panasonic 无关联，不提供保证。</sub></p>
