#!/usr/bin/env python3
"""
gen_zh_font.py - Generate Simplified Chinese i18n table + 4-bit RLE CJK glyph packs
compatible with original NOVA gfx.c (i18n_glyph / tr).

Writes zh_i18n_data.h next to this script.
"""
import os
from asset_pack import compact, glyph_stream
from PIL import Image, ImageDraw, ImageFont

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zh_i18n_data.h")

# Careful Simplified Chinese translations:
# Keep NOVA, ISO, C-41, E-6, ECN-2, LUT, Live LUT, film stock names, and brand names in original English typography!
TRANSLATIONS = {
    "200M ALL-I (MP4)": "200M 帧内 (MP4)",
    "4K 200M needs Open Gate off": "4K 200M 需关闭 Open Gate",
    "Video settings could not be applied": "无法应用录像设置",
    "200M ALL-I uses standard FHD MP4 modes. Other options raise stock FHD bitrate.": "200M 帧内档用于标准 FHD MP4，其余选项提高原厂 FHD 码率。",
    "200 Mbps is experimental for 16:9 4K. This setting resets at start-up.": "200 Mbps 为 16:9 4K 实验档，重启恢复默认。",

    # Navigation & Home
    "Back": "返回",
    "MENU": "菜单",
    "HOME": "主页",
    "Home": "主页",
    "Film": "胶片",
    "FILM": "胶片",
    "Film simulation": "胶片模拟",
    "Film shelf": "胶片架",
    "Try live": "实时预览",
    "Live": "实时",
    "Live LUT": "Live LUT",
    "Real Time LUT": "实时 LUT",
    "Looks": "色彩与胶片",
    "Look": "胶片风格",
    "Look library": "胶片风格库",
    "Live LUT library": "Live LUT 库",
    "No look": "不使用风格",
    "No LUT": "不使用 LUT",
    "Custom": "自定义",
    "My looks": "我的风格",
    "Overlays": "画幅框线",
    "Interface": "界面设置",
    "Tools": "工具",
    "About": "关于",
    "Settings": "设置",
    "Fine-tune": "微调",
    "Details": "详情",
    "Load": "加载",
    "Loaded": "已加载",
    "Unload": "卸载",
    "Active": "已启用",
    "Off": "关闭",
    "OFF": "关闭",
    "On": "开启",
    "ON": "开启",
    "Reset": "重置",
    "Peek": "透视取景",
    "Cancel": "取消",
    "Confirm": "确认",
    "No film": "未加载胶片",
    "Camera colour": "相机原厂色彩",
    "Tap to load a film": "点按选择胶片",
    "Move": "移动",
    "Open": "打开",
    "Close": "关闭",
    "Shelf": "分类",
    "Frame guides and safe area": "画幅框线与安全区",
    "Frame guides and...": "画幅框线与安全区",
    "Settings, reset": "配置保存与重置",
    "Version, about this camera": "版本与运行模式",

    # Film shelf shelves (process-based, matching original NOVA!)
    "COLOUR": "彩色负片",
    "SLIDE": "彩色反转",
    "B&W": "黑白胶片",
    "CINE": "电影胶片",
    "LUMIX": "LUMIX 格调",
    "CREATIVE": "创意风格",
    "Colour": "彩色负片",
    "Slide": "彩色反转",
    "Cine": "电影胶片",
    "Creative": "创意风格",

    # Film shelf bottom hints & pills
    "SWIPE: FILMS  ·  UP / DOWN: SHELVES": "左右滑动切换胶片  ·  上下切换工艺架",
    "SWIPE: FILMS": "左右滑动切换胶片",
    "UP / DOWN: SHELVES": "上下切换工艺架",
    "LEFT / RIGHT: FILMS": "左右切换胶片",
    "SET: LOAD": "SET 加载",
    "DISP.: PEEK": "DISP. 实时透视",

    # Looks & Tone Tuner & Colour Mixer
    "Strength": "强度",
    "Opacity": "强度",
    "Film variant": "胶片扫描版本",
    "Canonical": "标准扫描",
    "No film variants": "无其他版本",
    "Only one scan": "仅单一扫描版",
    "Film WB": "胶片专属白平衡",
    "WB warmth": "白平衡冷暖 (A/B)",
    "WB tint": "白平衡色调 (G/M)",
    "Tone tuner": "影调曲线",
    "Colour mixer": "8 色混合器",
    "Hue per colour": "分色色相偏移",
    "Contrast": "对比度",
    "Shadows": "阴影",
    "Highlights": "高光",
    "Midtones": "中间调",
    "Black level": "黑电平",
    "White level": "白电平",
    "shadows": "阴影",
    "highlights": "高光",
    "Camera default": "相机默认曲线",
    "Custom tone": "自定义影调",
    "bar = saturation, number = hue": "进度条 = 饱和度，数字 = 色相",
    "Reds": "红色",
    "Oranges / skin": "橙色 / 肤色",
    "Yellows": "黄色",
    "Greens": "绿色",
    "Cyans": "青色",
    "Blues": "蓝色",
    "Violets": "紫色",
    "Magentas": "洋红",

    # Overlays
    "Frame guide": "画幅框线",
    "Outside the frame": "框外压暗",
    "Safe area": "安全框",
    "Black": "纯黑",
    "90% (action)": "90%（动作区）",
    "80% (title)": "80%（字幕区）",

    # Interface
    "Language": "界面语言",
    "Accent colour": "主题强调色",
    "Lumix yellow": "松下黄",
    "Leica red": "徕卡红",
    "Teal": "青绿",
    "Mono": "纯白单色",
    "Open NOVA with": "呼出快捷键",
    "Grain and texture": "颗粒与纹理",
    "Grain (photos)": "颗粒（照片）",
    "JPEG only. After startup, load a film or adjust grain to activate.": "仅 JPEG 照片。开机后加载胶片或调整颗粒即可启用。",
    "Film default": "胶片默认",
    "Low": "弱",
    "Standard": "标准",
    "High": "强",
    "Hold MENU": "长按 MENU",
    "Hold DISP.": "长按 DISP.",
    "Hold Fn1": "长按 Fn1",
    "Status chip in live view": "取景器状态标签",
    "Start-up indicator": "启动就绪提示",
    "Stop recording first": "请先停止录像再修改此项",
    "Screen": "屏幕提示",
    "Touch control": "触控操作",

    # Tools & About
    "NOVA settings": "配置文件",
    "Reset NOVA settings": "重置全部 NOVA 设置",
    "NOVA settings reset": "已重置全部 NOVA 设置",
    "NOVA version": "NOVA 版本",
    "Camera model": "相机型号",
    "Port by": "移植作者",
    "Based on NOVA by": "原版作者",
    "Firmware": "当前固件",
    "Saved": "已保存",
    "Unsaved": "未保存",

    # Status / Toasts
    "Look off": "已关闭风格",
    "LUT off": "已关闭 LUT",
    "Film loaded": "已加载胶片风格",
    "Camera style restored": "已恢复相机原厂风格",
    "Tone tuner applied": "已应用影调曲线",
    "Could not load LUT": "无法读取该 LUT",
    "NOVA ready": "NOVA 已就绪",
    "starting": "启动中",
    " +tone": " +影调",
    "Camera style": "相机原厂格调",
    "LOADS LIVE": "实时预览",
    "Settings file, USB webcam, camera settings": "配置保存与重置",
    "Version, firmware and this camera": "版本、快门数与作者",
    "Video": "视频规格",
    "Remove 10m / 29:59 limit": "解除 10 分钟 / 29:59 限制",
    "Synchro Scan": "同步扫描",
    "Synchro Scan (0.1Hz)": "同步扫描 (0.1Hz 防频闪)",
    "Frequency": "扫描频率",
    "Synchro Scan active (RAM)": "同步扫描已启用",
    "Synchro Scan off": "同步扫描已关闭",
    "Synchro Scan hook mismatch": "同步扫描钩子校验失败",
    "Fine 0.1 Hz shutter frequency in video M/S mode to remove LED screen / light flicker": "在视频 M/S 档精确调节 0.1Hz 快门频率，消除 LED 屏与灯光频闪",
    "0.1 Hz steps. Enable Synchro Scan to preview with DISP.": "每步 0.1 Hz。开启同步扫描后可按 DISP 查看取景画面。",
    "10m / 29:59 limit removed (RAM)": "已解除 10 分钟 / 29:59 录像限制",
    "Recording limit restored": "已恢复原厂录像时长限制",
    "Limit patch site mismatch": "限制补丁校验未匹配",
    "Removes 4K 10-min and FHD 29:59 recording limits in RAM (shows full SD card limit); reverts on battery pull": "在内存中解除 4K 10 分钟与 FHD 29:59 限制（直接显示 SD 卡上限），拔电池复原",
    "FHD bitrate boost": "FHD 码率增强",
    "4K bitrate (experimental)": "4K 码率增强（实验性）",
    "Stock (20-28M)": "原厂 (20-28M)",
    "Stock (100M)": "原厂 (100M)",
    "Video bitrate updated (RAM)": "视频码率已在内存中更新",
    "Shutter count": "真实快门数",
    "Power count": "累计开机次数",
    "Raises stock FHD (60p/30p/24p) encoder bitrate in RAM; reverts on power cycle": "在内存中提升原厂 FHD 录像码率，拔电池恢复原厂",
    "Raises 4K 30p/25p/24p target bitrate in RAM (needs V30+/V60 card); reverts on power cycle": "在内存中提升 4K 录像目标码率（需 V30+/V60 卡），拔电池复原",

    # Help lines
    "Camera curves and colour": "恢复相机原厂影调曲线与色彩",
    "Switch the 3D LUT stage off": "关闭 3D LUT 色彩映射",
    "Film stocks (3D LUT films), cinema and camera looks": "96 款经典胶片、电影与相机风格",
    "3D LUT in the camera's own colour stage: film stocks, false colour": "内置 300+ 及 SD 卡自定义 3D LUT",
    "Film: blends its 3D LUT toward neutral (0) / full film (100)": "调节胶片 3D LUT 混合强度（0% 原片 ~ 100% 全额）",
    "Other scans of the same stock in the film LUT collection": "切换同一款胶片的不同扫描版本",
    "Apply each film's characteristic white balance shift before the LUT": "在应用 LUT 前叠加胶片特征白平衡偏移",
    "Amber (+) or blue (-) white balance shift before the film LUT": "琥珀(+) / 偏蓝(-) 白平衡微调",
    "Green (+) or magenta (-) white balance shift before the film LUT": "偏绿(+) / 洋红(-) 白平衡微调",
    "Contrast, shadows, highlights and levels on any style": "在任意风格上精细调节对比度、高光与阴影曲线",
    "Saturation and hue for eight colour bands": "独立调整 8 种色相的饱和度与色相偏移",
    "S-curve around middle grey": "以中灰为中心的 S 型对比度曲线",
    "Open or deepen the dark tones": "提亮或压暗画面暗部",
    "Brighten or hold back the bright tones": "提亮或抑制画面高光",
    "Overall brightness without moving black or white": "调整中间调亮度，不动黑点与白点",
    "Raise the darkest output (matte look, video pedestal)": "抬升最暗部输出（胶片灰度/哑光感）",
    "Lower the brightest output": "压低最亮部输出，柔化高光",
    "Saturation of this colour band only": "仅调整该色域的饱和度",
    "Skin tones live here": "人像肤色主要位于此色域",
    "Foliage": "植被与树叶色域",
    "Skies": "天空色域",
    "Shift each band towards its neighbours": "将各色域色相向相邻颜色旋转",
    "Rotates this colour band": "旋转该色域的色相",
    "Cinema and social-format frame lines over live view": "在实时取景叠加电影与社交媒体画幅框线",
    "Darkens the area the frame guide crops away": "压暗画幅框线以外的裁切区域",
    "Broadcast safe-area frame inside the picture": "在画面内显示广电安全框参考线",
    "Switch between Simplified Chinese and English immediately": "在简体中文与原版英文界面间即时切换",
    "A short press keeps its normal camera function": "短按仍保持相机原有功能不变",
    "Shows the active look while shooting": "拍摄界面显示当前生效的胶片/LUT 标签",
    "Shows NOVA ready chip at start-up, then disappears automatically": "开机加载完成后短暂提示 NOVA 已就绪",
    "On by default: tap any row, drag to scroll, swipe from the left edge to go back": "默认开启：点击选择、拖动滚动、左边缘右滑返回",
    "Saved automatically to NOVA.CFG on the card and read at start-up": "退出后空闲约 4 秒写卡，下次启动读取",
    "Save defaults to the card after closing NOVA": "退出菜单后将默认设置保存到卡",
    "The camera's own curve for the selected Photo Style.": "当前照片格调对应的相机原厂影调曲线。",
    "Applied live to the viewfinder, photos and video": "实时作用于取景画面、照片与视频",
    "SET loads it into the camera's 9x9x9 colour table": "按 SET 写入相机 9x9x9 实时 3D LUT 色彩表",
    "Tone curve and colour response, set SET to switch on or off": "按 SET 切换启用或关闭该风格",
    "starting": "启动中",
    "Recording limits, hidden bitrates, audio": "录像时长与码率",
    "Open gate": "Open Gate",
    "4K stock mode restored": "已恢复原厂 4K 规格",
    "Open Gate active (toggle playback to reload)": "已开启 Open Gate，切换回放后生效",
    "Open Gate patch site mismatch": "Open Gate 校验失败",
    "4K 24p/25p/30p -> oversampled 4:3 Open Gate (3968x2976 -> 3328x2496 MP4 AAC); toggle playback once after switching": "超采样 4:3，输出 3328×2496 MP4 AAC，切换回放后生效",
    "Not loaded yet": "尚未加载",
    "Up to date": "无待保存更改",
    "Saving after the menu closes": "退出菜单后保存",
    "SD write failed": "写卡失败",
}

# Film Shelf & Detail descriptions (ONLY rendered in F_SM 13px -> sm-only glyphs, saves ~30 KiB!)
TRANSLATIONS.update({
    "Opacity": "不透明度",
    "Input base": "输入基底",
    "Built-in": "内置 LUT",
    "On the card": "卡上 LUT",
    "Card": "存储卡",
    "LUT off tile": "关闭 · ",
    " LUTs": " 个 LUT",
    "OPACITY ": "不透明度 ",
    "LUT PREVIEW": "色彩预览",
    "READING THE CARD…": "正在读取存储卡…",
    "Built-in LUTs use the Photo Style. Card LUTs can use the Photo Style or V-Log L.": "内置 LUT 采用相机格调，卡上 LUT 还可切换为 V-Log L。",
    "Built-in LUTs are Rec.709 LUTs: base camera style": "内置 LUT 使用 Rec.709，输入为相机照片格调",
    "Base V-Log L: the LUT gets V-Log input": "已切换为 V-Log L 输入",
    "Base camera style: on top of the Photo Style": "已切换为相机格调输入",
    "Switch the 3D LUT stage off: the camera's own colour": "关闭 3D LUT，使用相机原厂色彩。",
    "Tap to load it into the camera's 9x9x9 colour table, tap again to switch it off": "点按启用，再点关闭。",
    "0% = the base only (camera style, or plain V-Log L), 100% = the full LUT": "0% 保留输入色彩，100% 应用完整 LUT。",
    "Live LUT off": "已关闭 Live LUT",
    "Exposure aids": "曝光辅助",
    "Negative colour": "彩色负片",
    "Negative new": "新款负片",
    "Negative old": "经典负片",
    "Colour slide": "彩色反转片",
    "Print film": "印片",
    "Instant": "即影胶片",
    "Black & white": "黑白",
    "NOVA recipes": "NOVA 配方",
    "My LUTs": "我的 LUT",
    "Select": "选择", "Change": "调整", "Choose": "选择",
    "Step": "调节", "Button": "切换按钮", "Toggle": "切换",
    "Done": "完成", "Apply": "应用", "Pack": "跳分类",
    "NEW": "新", "EXPERIMENTAL": "实验",
    "Yes, go ahead": "确认重置", "Reset action": "重置",
    "Reset NOVA settings": "重置全部设置",
    "Remove 10m / 29:59 limit": "解除录像时长限制",
    "On by default: tap any row, drag to scroll, swipe from the left edge to go back": "点按选择，拖动滚动。由左侧边缘向右滑可返回。",
    "Film unloaded: camera style": "已卸载胶片，恢复相机格调",
    "Unload": "卸载胶片", "Load film": "加载胶片", "Use camera": "使用相机格调",
    "IN CAMERA": "已加载", "ON THE SHELF": "未加载",
    "RECENT": "最近使用",
    "PROCESS": "工艺", "TYPE": "类型",
    "TONE": "影调", "VS CAMERA": "对比相机",
    "CHARACTER": "胶片特性", "CHART": "色彩预览",
    "CHART  ·  FROM ITS LUT": "色彩预览",
    "Grain": "颗粒", "Punch": "反差", "Film colour score": "色彩", "Warmth": "冷暖",
    "none": "无", "none: black and white": "无",
    "Photo Style type": "相机格调", "Film recipe type": "风格配方",
    'NOVA look "': 'NOVA 风格「', '"  ·  ‹ › previous / next film': '」',
    " variants in Fine-tune": " 个版本 · 见微调",
    "<  >  STEP   ·   SET  DONE": "左右调节 · SET 完成",
})

FILM_DESCS = {
    "No film: the camera's own Photo Style": "未加载胶片：使用相机原厂照片格调",
    "Fine grain, natural skin tones": "细腻颗粒，自然柔和肤色",
    "Natural colour, soft contrast": "自然色彩，柔和反差",
    "Vivid colour for portraits": "明快浓郁的人像色彩",
    "Soft warm skin, gentle highlights": "温润柔和肤色，细腻高光过渡",
    "Neutral skin, quiet colour": "中性肤色，沉静淡雅色彩",
    "More colour, same skin tones": "更饱满色彩，保留自然肤色",
    "Ultra colour, punchy everyday": "高饱和明快日常负片",
    "Low light portraits, warm grain": "暗光人像利器，温暖质感颗粒",
    "Punchy colour, ultra fine grain": "浓郁鲜明色彩，超细腻颗粒",
    "Golden hour, all day long (t3mujinpack)": "全天候金色暖阳复古色调",
    "Punchy consumer colour (t3mujinpack)": "鲜明浓郁的经典民用负片",
    "Bright consumer colour": "明亮轻快的日常民用色彩",
    "Everyday colour, more speed": "高速日常彩负，轻快通透",
    "Crisp colour, cool and clean": "清脆通透色彩，冷调干净",
    "Airy pastels, fourth colour layer": "空气感粉彩色调，标志性青绿层次",
    "Night portraits, soft palette": "夜景人像专攻，柔和淡雅色调",
    "Natural colour, fine grain": "自然还原色彩，细腻颗粒",
    "Clean daylight colour": "干净清爽的日光负片色彩",
    "Fuji greens, everyday snaps": "经典富士绿调，日常随拍",
    "Green shadows, everyday snaps": "暗部偏青绿，经典富士日常味",
    "Indoor speed, Fuji colour": "室内高速彩负，富士经典色",
    "Night snaps, bold grain": "夜景随拍，粗犷胶片颗粒",
    "Fast all-rounder, cool shadows": "全能高速负片，冷调暗部",
    "Warm reds, holiday colour": "温暖红调，度假明快色彩",
    "Saturated, punchy Agfa colour": "高饱和浓郁爱克发德味色彩",
    "Fuji Classic Neg recipe: hard tones, teal shadow": "富士经典负片：硬朗影调，青绿暗部",
    "Vivid slide film, hard contrast": "高饱和反转片，明快硬朗反差",
    "Rich colour, softer than the 50": "浓郁色彩，比 50 度过渡更柔和",
    "Neutral slide, balanced colour": "中性平衡的专业彩色反转片",
    "Fast slide, clean colour": "高速专业反转片，干净通透",
    "Fast slide, finer grain": "高速细腻颗粒反转片",
    "Soft slide film for skin": "专为柔和肤色优化的反转片",
    "Bright consumer slide": "明亮鲜艳的民用彩色反转片",
    "Fuji Classic Chrome: muted documentary colour": "富士经典正片：低饱和纪实电影感",
    "Legendary fine grain, deep reds": "传奇极细颗粒，深沉醇厚红调",
    "Magazine colour of the 70s": "70 年代经典画报复古色彩",
    "Faster Kodachrome, warm grain": "高速柯达克罗姆，温暖复古颗粒",
    "Warm, gentle Ektachrome": "温暖柔和的柯达正片色调",
    "Very saturated Ektachrome": "超高饱和鲜艳柯达正片",
    "Everyday Kodak slide": "经典日常柯达彩色反转片",
    "Fast Kodak slide, more grain": "高速柯达反转片，更具颗粒感",
    "Extra saturated Kodak slide": "极致浓烈色彩的柯达反转片",
    "Cool, crisp Agfa slide": "冷调锐利的爱克发彩色反转片",
    "Fine grain, deep blacks": "细腻颗粒，深邃纯粹黑位",
    "Gritty contrast, street classic": "粗犷高反差，街头纪实经典黑白",
    "Classic B&W, forgiving latitude": "经典黑白负片，宽容度极高",
    "Ultra fine grain, smooth tones": "超细腻颗粒，顺滑灰阶过渡",
    "Sharp, modern B&W": "锐利通透的现代黑白胶片",
    "Push-ready, grainy nights": "适合迫冲，充满张力的夜景颗粒",
    "Chromogenic B&W, smooth grain": "C-41 工艺黑白，细腻丝滑颗粒",
    "Infrared impression, white leaves": "红外黑白观感，树叶呈现雪白",
    "Fine, sharp modern B&W": "细腻锐利的现代银盐黑白",
    "Smooth grain at 400": "ISO 400 依然柔滑细腻的颗粒",
    "Pushes into the dark": "专为极限暗光与迫冲打造的黑白",
    "Classic medium speed B&W": "经典中速传统银盐黑白",
    "Slow, super fine grain": "低感超精细颗粒，极致细节",
    "Fast classic Ilford": "经典高速伊尔福纪实黑白",
    "C-41 B&W, smooth tones": "C-41 工艺黑白，顺滑丰富灰阶",
    "Fast and contrasty B&W": "高速高反差，凌厉黑白质感",
    "Very fine, slow Agfa B&W": "极细颗粒低感爱克发黑白",
    "Classic Agfa B&W": "经典德味爱克发黑白负片",
    "Extended red, dark skies": "红敏扩展黑白，天空深邃压暗",
    "Soft tonal B&W": "柔和细腻影调黑白",
    "Orthochromatic: reds go dark": "正色黑白：红色压暗，复古肖像感",
    "Infrared impression, bright leaves": "近红外黑白观感，植被明亮泛白",
    "Panasonic's L.Monochrome D curve: bright, dynami": "松下 L.单色 D：明快强对比动态黑白",
    "Cine film look, soft lifted colour (t3mujinpack)": "电影卷质感，柔和微抬暗部与灯光晕影",
    "Crisp daylight cine colour (t3mujinpack)": "清脆通透的日光电影负片色彩",
    "Kodak Vision3 250D recipe: soft daylight negativ": "柯达 Vision3 250D：柔和日光电影负片",
    "Kodak Vision3 500T recipe: cool, soft tungsten n": "柯达 Vision3 500T：冷调柔和钨丝灯电影卷",
    "Fuji Eterna recipe: flat, muted cinema colour": "富士 Eterna：低反差淡雅电影色调",
    "Bleach bypass recipe: silver-retained, hard and ": "银盐留银工艺：高反差低饱和硬朗电影感",
    "Kodak Vision 2383 print film: cinema release pri": "柯达 2383 电影拷贝片：院线胶片质感",
    "Fuji Eterna-CP 3513 print film: cooler cinema pr": "富士 3513 电影拷贝片：偏冷院线质感",
    "Shot through the back: red-orange": "反面曝光红移胶片：浓烈红橙氛围",
    "Slide in C-41: wild contrast": "正片负冲：狂野高反差与迷幻偏色",
    "Cross-processed, yellow highlights": "交叉冲洗工艺：明黄高光与独特偏色",
    "Cross-process blues and yellows": "交叉冲洗工艺：标志性蓝黄撞色",
    "Polaroid 600 (PX-680): soft instant colour": "宝丽来 600 拍立得：柔和复古一次成像",
    "Aerochrome recipe: foliage turns red, false-colo": "航空红外伪色：绿叶变赤红的梦幻效果",
    "Sensor-linear output (inverse of the Standard cu": "传感器线性输出（标准曲线反演）",
    "Brighter shadows for dark scenes": "提亮暗部细节，适合低照度场景",
    "Camera Standard (reference)": "相机原厂标准风格（基准参考）",
    "Camera Vivid": "相机原厂鲜明风格",
    "Camera Natural": "相机原厂自然风格",
    "Camera Scenery: greens and blues": "相机原厂风景风格：突出青绿与蓝天",
    "Camera Portrait: soft skin": "相机原厂人像风格：柔和自然肤色",
    "Camera Monochrome (Standard curve)": "相机原厂单色风格（标准灰阶曲线）",
    "Camera L.Monochrome curve (rich blacks)": "相机原厂 L.单色风格（深邃黑位）",
    "Hidden style 8: flat cinema curve": "隐藏格调 8：平直电影宽容度曲线",
    "Hidden style 9: contrasty cinema curve": "隐藏格调 9：强反差电影感曲线",
    "BT.709 OETF, grey at 41 %, hard clip (no knee)": "标准 BT.709 广电曲线（中灰 41%）",
    "HLG OETF, grey at 38 % (BT.2408); no HDR flag in": "HLG 宽动态曲线（中灰 38%）",
    "Panasonic VLog_to_V709 LUT on a V-Log encode": "松下官方 V-Log 转 Rec.709 还原色彩",
    "V-Log L curve + V-Gamut LUT. Expose at -1 2/3 EV": "V-Log L 宽容度曲线（建议欠曝 1.7 档）",
    "V-Log L + lift LUT, 709 colour. -1 2/3 EV": "V-Log L 提亮曲线 + 709 色彩",
    "B&W": "黑白胶片",
}

def fnv1a(s: str) -> int:
    h = 0x811c9dc5
    for b in s.encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h

def encode_rle4(pixels_4bit):
    """Encode a flat list of 4-bit values (0..15) in NOVA's exact gfx.c RLE format:
       if b & 0x80: run = (b & 0x7f) + 1, val = 0
       else:        run = (b >> 4) + 1,   val = b & 15 (max run 8)
    """
    out = bytearray()
    i = 0
    n = len(pixels_4bit)
    while i < n:
        v = pixels_4bit[i]
        run = 1
        if v == 0:
            while i + run < n and pixels_4bit[i + run] == 0 and run < 128:
                run += 1
            out.append(0x80 | (run - 1))
        else:
            while i + run < n and pixels_4bit[i + run] == v and run < 8:
                run += 1
            out.append(((run - 1) << 4) | (v & 15))
        i += run
    return bytes(out)

def find_cjk_font(prefer_bold=False):
    var = "NOVA_CJK_BOLD" if prefer_bold else "NOVA_CJK_REGULAR"
    override = os.environ.get(var)
    if override:
        if not os.path.isfile(override):
            raise FileNotFoundError(override)
        return override
    candidates = (
        [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "fonts", "font", "font.ttf"),
            r"C:\Windows\Fonts\HarmonyOS_Sans_SC_Bold.ttf",
            r"C:\Windows\Fonts\HarmonyOS_Sans_SC_Medium.ttf",
            r"C:\Windows\Fonts\msyhbd.ttc",
        ]
        if prefer_bold
        else [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "fonts", "font", "font.ttf"),
            r"C:\Windows\Fonts\HarmonyOS_Sans_SC_Medium.ttf",
            r"C:\Windows\Fonts\HarmonyOS_Sans_SC_Regular.ttf",
            r"C:\Windows\Fonts\msyh.ttc",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("No Windows CJK font found")

def quantize_crisp_4bit(p: int) -> int:
    """Clean small-screen contrast shaping for HarmonyOS Sans SC:
    - Trims faint anti-alias halo (< 24 -> 0) without thickening delicate strokes.
    - Drives solid stroke cores (>= 195 -> 15) cleanly to full opacity.
    """
    if p < 24:
        return 0
    if p >= 195:
        return 15
    t = (p - 24) / 171.0
    v = int(round((t ** 0.85) * 15.0))
    return 1 if v < 1 else (15 if v > 15 else v)

def render_pack(font_path, px_size, line_h, baseline, codepoints, weight=None):
    font = ImageFont.truetype(font_path, px_size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    cps = []
    glyphs = []
    blob = bytearray()
    for cp in codepoints:
        ch = chr(cp)
        bbox = font.getbbox(ch)
        if not bbox:
            continue
        x0, y0, x1, y1 = bbox
        w = max(1, x1 - x0)
        h = max(1, y1 - y0)
        img = Image.new("L", (w + 4, h + 4), 0)
        draw = ImageDraw.Draw(img)
        draw.text((2 - x0, 2 - y0), ch, fill=255, font=font)
        # Tight crop
        tb = img.getbbox()
        if not tb:
            continue
        cx0, cy0, cx1, cy1 = tb
        crop = img.crop(tb)
        gw, gh = crop.size
        if gw > 48 or gh > 48:
            continue
        px4 = [quantize_crisp_4bit(p) for p in crop.getdata()]
        rle = encode_rle4(px4)
        off = len(blob)
        blob.extend(rle)
        bx = x0 + (cx0 - 2)
        # Align vertically inside NOVA's font line height
        by = y0 + (cy0 - 2) + max(0, (line_h - px_size) // 2 - 1)
        adv = font.getlength(ch)
        adv16 = int(round(adv * 16))
        bx = max(-128, min(127, bx))
        by = max(-128, min(127, by))
        cps.append(cp)
        glyphs.append((off, bx, by, gw, gh, adv16))
    return cps, glyphs, bytes(blob)

def main():
    # Collect unique non-ASCII codepoints per size tier:
    # - sm (13px): ALL characters (help lines, subtitles, small labels, and fallback)
    # - md (18px): ONLY characters used in short UI labels/titles/choices (len <= 16 chars)
    #   Zero visual loss because long help text only ever uses F_SMALL/F_SM/F_XS!
    TRANSLATIONS.update({'SB_FAV': '收藏', 'SB_COL': '负片', 'SB_SLD': '反转片', 'SB_BW': '黑白', 'SB_CIN': '电影', 'SB_LMX': 'LUMIX', 'SB_CRT': '创意', 'SB_CRD': '自定', 'Favourite': '收藏', 'Added to favourites': '已加入收藏', 'Removed from favourites': '已取消收藏', 'No favourites yet': '暂无收藏胶片（在胶片架按 Fn1 收藏）', 'Load short': '载入', 'Image Quality': '图像质量', 'Focus': '聚焦', 'Flash': '闪光', 'Others (Photo)': '其他（照片）', 'Image Format': '影像格式', 'Audio': '音频', 'Others (Video)': '其他（视频）', 'Focus/Shutter': '对焦/释放快门', 'Operation': '操作', 'Monitor / Display (Photo)': '显示（照片）', 'Monitor / Display (Video)': '显示（视频）', 'Lens / Others': '镜头/其他', 'Card/File': '存储卡与文件', 'Monitor / Display': '显示', 'IN/OUT': '输入与输出', 'Setting': '设置', 'Others': '其他', 'Playback Mode': '回放模式', 'Process Image': '图像处理', 'Add/Delete Info.': '添加与删除信息', 'Edit Image': '编辑图像', 'Menu style': '菜单样式', 'S9 menu guide line': 'S9菜单操作提示', 'S9 selection colour': 'S9选中颜色', 'Yellow (S9)': '黄色 (S9)', 'Amber': '琥珀色', 'Pending': '待保存', 'Edit My Menu': '编辑我的菜单', 'Page 1': '第1页', 'Page 2': '第2页', 'Page 3': '第3页', 'Add': '增加', 'Sorting': '排序', 'Delete': '删除', 'Display from My Menu': '从我的菜单显示', 'Film Simulation': '胶片模拟', 'Real Time LUT': '实时 LUT', 'Exposure & Focus': '曝光与对焦', 'My Menu is empty': '我的菜单为空', 'Registered in My Menu': '已加入我的菜单', 'Already registered': '已添加', 'Delete Item': '删除项目', 'Delete All': '全部删除', 'Video': '视频', 'No menu registered': '未登记菜单', 'No items': '没有项目', 'This item cannot be registered': '无法登记此项', 'My Menu is full (23 items)': '我的菜单已满（23项）', 'Order changed': '已更改顺序', 'Nothing to sort': '没有可排序的项目', 'Delete this menu item?': '删除此菜单项？', 'Delete all My Menu items?': '删除全部收藏？', 'Add to My Menu': '增加到我的菜单', 'Select item': '选择项目', 'Drop here': '移至此处', 'Not available while recording': '录制期间不可用', 'This item cannot be set in the current mode': '当前模式下无法设置', 'This function is not available': '此功能不可用', 'Not available yet': '暂不可用', 'Help': '帮助', 'Register': '登记', 'Enter': '进入', 'Set': '设置', 'Yes': '是', 'No': '否', 'Off': '关', 'ON': '开', 'OFF': '关', 'Tools': '工具', 'Overlays': '叠加显示', 'Interface': '界面', 'Strength': '强度', 'Film variant': '胶片版本', 'Film WB': '胶片白平衡', 'WB warmth': '白平衡暖度', 'WB tint': '白平衡色调', 'Tone tuner': '色调微调', 'Colour mixer': '色彩混合器', 'Grain (photos)': '颗粒（照片）', 'Frame guide': '画幅辅助线', 'Outside the frame': '画幅外遮罩', 'Safe area': '安全区域', 'NOVA settings': 'NOVA 设置', 'Reset NOVA settings': '重设 NOVA 设置', 'NOVA version': 'NOVA 版本', 'Camera model': '相机型号', 'Firmware': '固件版本', 'Shutter count': '快门次数', 'Power count': '开机次数', 'Port by': '移植作者', 'Based on NOVA by': '原版作者', 'Remove 10m / 29:59 limit': '解除录制时长限制', 'FHD bitrate boost': 'FHD 码率提升', '4K bitrate (experimental)': '4K 码率（实验）', 'Open gate': 'OpenGate', 'Synchro Scan (0.1Hz)': '同步扫描（0.1Hz）', 'Frequency': '频率', 'Accent colour': '强调色', 'Open NOVA with': '打开 NOVA 的方式', 'Status chip in live view': '取景状态提示', 'Start-up indicator': '启动提示', 'Touch control': '触摸控制', 'Film default': '胶片默认', 'Film stocks and looks on a shelf:\\nload one, then fine-tune it': '从胶片架选择胶片，\\n然后微调。', "Apply a 3D LUT in the camera's\\nown colour stage": '应用实时 LUT。', '4:3 OpenGate': '4:3 OpenGate'})
    sm_chars = set("简体中文")
    md_chars = set("简体中文")
    for en, zh in TRANSLATIONS.items():
        is_short = (len(zh) <= 16)
        for ch in zh:
            if ord(ch) >= 0x100:
                sm_chars.add(ch)
                if is_short:
                    md_chars.add(ch)
    for en, zh in FILM_DESCS.items():
        for ch in zh:
            if ord(ch) >= 0x100:
                sm_chars.add(ch)
    TRANSLATIONS.update({'Image Quality':'画质','ON':'ON','OFF':'OFF','AUTO':'AUTO','HIGH':'HIGH','STANDARD':'STANDARD','LOW':'LOW','CUSTOM':'CUSTOM','PIP':'PIP','FULL':'FULL','PRESET':'PRESET'})
    all_trans = dict(TRANSLATIONS)
    all_trans.update(FILM_DESCS)
    md_chars.update('、上下世个中义书亮人仅从仪件优传伸位低余作保信修倍倒值偿储像先光克入全关内准减出分切列删别制削前剩剪割功加动助化区半单南印厂原及发取变口号合同名后否启和唤器噪回围图圈场坐垂型域增声处复多夜大央头夹始子字存定实宽寸对射小尺屏展峰帘帧平幻序度延开式张弧弱强录彩影循心快态恢息感慢成我或所手扩批抖护拍拟拨择括持指按换排接摄摸操放效敏数整文斑新方旋无日时明映是显景智曝更最有期本机果查标样格框模步比水测济消清滑滤演灯灵点烁焦照片版牙率环理用电画界的监盘直相看眼码确示秒移程稳空突第等类精素红级纹线组细终经绕络续维编网置聚能脑自色节范菜蓝行补裁见视览触言计认记设识详语说调质踪转辅辑输辨返远连迟追送选速配醒释重量钟钮锁镜门闪闭间防阴降限除静面音页预频题风饰高麦（）')
    sm_cps = sorted(ord(c) for c in sm_chars)
    md_cps = sorted(ord(c) for c in md_chars)
    print(f"Translations: {len(all_trans)}, sm glyphs: {len(sm_cps)}, md glyphs: {len(md_cps)}")

    font_sm = find_cjk_font(prefer_bold=False)
    font_md = find_cjk_font(prefer_bold=True)
    print(f"Using CJK fonts: sm={font_sm}, md={font_md}")

    # 2 compact crisp tiers (after 4:3 scale to 960x640 -> ~19px and ~24px!):
    packs = [
        ("sm", font_sm, 14, 18, 14, sm_cps, 450),
        ("md", font_md, 18, 25, 20, md_cps, 650),
    ]

    # Build sorted FNV-1a table + string pool
    entries = []
    pool = bytearray()
    seen_hashes = {}
    for en, zh in all_trans.items():
        h = fnv1a(en)
        if h in seen_hashes:
            raise ValueError(f"FNV hash collision: {en} vs {seen_hashes[h]}")
        seen_hashes[h] = en
        off = len(pool)
        pool.extend(zh.encode("utf-8") + b"\x00")
        entries.append((h, off))
    entries.sort(key=lambda x: x[0])

    assert len(pool) < 65536
    total_blob = 0
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write("/* Auto-generated by gen_zh_font.py - DO NOT EDIT BY HAND */\n")
        f.write("#pragma once\n#include \"plat.h\"\n#include \"assets.h\"\n\n")
        f.write(f"#define ZH_NENTS {len(entries)}\n")
        f.write("typedef struct __attribute__((packed)) { u32 id; u16 off; } zh_ent_t;\n")
        f.write("static const zh_ent_t zh_ents[ZH_NENTS] = {\n")
        for h, off in entries:
            f.write(f"    {{ 0x{h:08x}u, {off}u }},\n")
        f.write("};\n\n")

        f.write(f"static const char zh_pool[{len(pool)}] = {{\n")
        for i in range(0, len(pool), 20):
            chunk = pool[i:i+20]
            f.write("    " + ",".join(f"0x{b:02x}" for b in chunk) + ",\n")
        f.write("};\n\n")

        for name, fpath, px, lh, bl, cps_in, weight in packs:
            cps, glyphs, blob = render_pack(fpath, px, lh, bl, cps_in, weight)
            pieces = [glyph_stream(blob, off, w*h) for off, _, _, w, h, _ in glyphs]
            original_size = len(blob)

            # Each glyph starts at a byte boundary. A leaf is 256 + RLE token.
            from collections import Counter
            import heapq
            q=[(n,256+b) for b,n in Counter(b''.join(pieces)).items()]
            heapq.heapify(q)
            tree=[]
            while len(q)>1:
                n,l=heapq.heappop(q)
                m,r=heapq.heappop(q)
                heapq.heappush(q,(n+m,len(tree)//2))
                tree.extend([l,r])
            codes={}
            def visit(i,code):
                if i>=256:
                    codes[i-256]=code
                    return
                for bit in (0,1): visit(tree[2*i+bit],code+str(bit))
            root=q[0][1]
            visit(root,'')
            f.write(f'static const u16 zh_{name}_tree[] = {{'+','.join(map(str,tree))+'};\n')
            blob=bytearray()
            offsets={}
            for piece in pieces:
                if piece in offsets: continue
                offsets[piece]=len(blob)
                bits=''.join(codes[b] for b in piece)
                bits+='0'*(-len(bits)%8)
                blob.extend(int(bits[i:i+8],2) for i in range(0,len(bits),8))
            for g,piece in zip(glyphs,pieces):
                assert len(piece)<=g[3]*g[4]<=384
                bit=8*offsets[piece]
                for expected in piece:
                    i=root
                    while i<256:
                        i=tree[2*i+((blob[bit//8]>>(7-bit%8))&1)]
                        bit+=1
                    assert i==256+expected

            glyphs = [(offsets[piece], *g[1:]) for g, piece in zip(glyphs, pieces)]
            print(f"Verified {len(pieces)} CJK glyph streams: {original_size} -> {len(blob)} B")
            total_blob += len(blob) + len(cps) * 2 + len(glyphs) * 3 + len(set(g[1:] for g in glyphs)) * 12
            f.write(f"#define ZH_{name.upper()}_N {len(cps)}\n")
            f.write(f"static const u16 zh_{name}_cp[{len(cps)}] = {{\n")
            for i in range(0, len(cps), 12):
                f.write("    " + ",".join(f"0x{c:04x}" for c in cps[i:i+12]) + ",\n")
            f.write("};\n")
            # Preserve exact RLE pixels. Share identical bearings, dimensions and advances.
            metrics = list(dict.fromkeys(g[1:] for g in glyphs))
            assert len(metrics) <= 256 and len(blob) <= 65535
            f.write(f"static const glyph zh_{name}_metrics[] = {{\n")
            for bx, by, gw, gh, adv16 in metrics:
                f.write(f"    {{ 0u, {bx}, {by}, {gw}, {gh}, {adv16} }},\n")
            f.write("};\n")
            for typ,key,values in [("u16","offset",[g[0] for g in glyphs]),
                                   ("u8","index",[metrics.index(g[1:]) for g in glyphs])]:
                f.write(f"static const {typ} zh_{name}_{key}[] = {{\n")
                for i in range(0,len(values),16):
                    f.write("    "+",".join(map(str, values[i:i+16]))+",\n")
                f.write("};\n")
            f.write(f"static const u8 zh_{name}_blob[{len(blob)}] = {{\n")
            for i in range(0, len(blob), 20):
                chunk = blob[i:i+20]
                f.write("    " + ",".join(f"0x{b:02x}" for b in chunk) + ",\n")
            f.write("};\n\n")
            print(f"Pack {name} ({px}px): {len(cps)} glyphs, blob={len(blob)} B")

    print(f"Generated {OUT_PATH}: pool={len(pool)} B, total glyph packs={total_blob} B (~{(len(pool)+total_blob)/1024:.1f} KiB)")

if __name__ == "__main__":
    main()
