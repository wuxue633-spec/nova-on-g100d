# Third-party notices · 第三方声明

**English** · [简体中文](#zh-cn)


This project is an independent community port for the Panasonic LUMIX DC-G100D. Keep this notice and the applicable
licence texts with redistributed copies. Nothing here implies endorsement by an upstream author, font foundry, film
brand or camera manufacturer.

## NOVA and upstream resources

- **NOVA** — designed and developed by **frxncyyy and contributors**, <https://github.com/frxncyyy/nova>. Upstream
  camera code, menus, film database, colour processors and documentation are licensed under **MIT with the Commons
  Clause**. The verbatim upstream licence is included as [`LICENSE`](LICENSE). It permits use, modification and sharing
  but not selling the software or a service whose value derives substantially from it. The G100D port and its host
  tooling are distributed under the same project licence; upstream notices stay with their data.
- **NOVAX9** — hoangphi01, <https://github.com/hoangphi01/novax9>. GX9 port used as a high-value reference for film
  organisation, LUT handling and cross-model architecture. Its implementation belongs to its authors.

## Film LUTs, recipes and colour data

- **Film-Luts** — Yahia, 2024, <https://github.com/YahiaAngelo/Film-Luts>, MIT. These colour tables derive from Pat
  David's film HaldCLUT collection distributed with **G'MIC / RawTherapee**, licensed **CC BY-SA**. Attribution to
  both the collection and the HaldCLUT lineage is retained.
- **Kodak Gold 200, UltraMax 400, CineStill 800T / 50D looks** — **t3mujinpack**, MIT, © 2017 João Almeida,
  <https://github.com/t3mujinpack/t3mujinpack>. The licence and source notes travel with the data in upstream
  `developer/gen/films_src/t3mujinpack/`; copies are included here under
  [`developer/licenses/t3mujinpack/`](developer/licenses/t3mujinpack/).
- **Look recipes** — **caduceus-ep7**, <https://cakelesscoder.github.io/caduceus-ep7/>, Apache-2.0; and
  **MFilm / mfilm-canon-film-simulation**, <https://github.com/HNGSeries/mfilm-canon-film-simulation> (see that
  repository for its licence/notices).
- The optional `dist/firmware-v0.908-fluid-ui/NOVALUTS.BIN` contains 326 LUT records derived from the upstream NOVA resource
  pack; the core application also embeds built-in colour data and two V-Log entries. Preserve the original notices when
  redistributing these binary assets.
- **Film and brand names** only identify the approximate look or stock a recipe evokes. NOVA is not affiliated with,
  sponsored by or endorsed by Kodak, Fujifilm, CineStill or any other trademark owner. Brand names remain their
  owners' marks.

## Fonts and glyphs

- Upstream NOVA credits **Barlow** (SIL Open Font License 1.1), **Noto Sans** (SIL OFL) and **Material Symbols**
  (Apache-2.0). The Barlow licence text distributed upstream is included as
  [`developer/licenses/Barlow-OFL.txt`](developer/licenses/Barlow-OFL.txt). Noto Sans and Material Symbols retain their
  respective upstream notices/licences when redistributed.
- The S9 Menu Beta renders Chinese text directly through the camera's own stock font service. No external Chinese font
  file is included or redistributed in this repository.

## Research projects referenced during the G100D port

These projects are high-value references acknowledged by the port. Their models, firmware addresses, source and
assets remain their respective authors' work; G100D-specific research and implementation were performed independently.

- **LumixTool · LumiMod**, <https://github.com/LumiMod/LumixTool> — the pure-RAM activation model: validate anchors,
  write a small number of RAM locations, keep changes across power-switch restarts and clear on battery removal.
- **Luminol · LumiMod**, <https://github.com/LumiMod/Luminol> — a small persistent loader/base with card-side plugins
  and Boot Guard/recovery design ideas.

## Signed G100D update containers

`installer/flash_assets/{key,loader,restore}/G100DV15.bin` are modified Panasonic DC-G100D V1.5 update containers
produced for interoperability research. They are **not Panasonic releases or endorsed firmware**.

- Container header versions are raised to **1.51 / 1.52 / 1.53**; program version stamps remain stock V1.5, so the
  camera's normal displayed firmware version is expected to remain the original level.
- The project key is public verification material. The matching signing private key is held offline and is not in
  this repository. `installer/project_public_key.json` and `installer/flash_manifest.json` contain only public
  coordinates, public hashes and metadata; no private signing scalar, key backup or firmware content-decryption key is
  redistributed.
- The Panasonic G100D V1.5 firmware content-decryption key is not provided in this repository or any release asset.
  Researchers who need original-firmware key material for interoperability work must request it from the maintainer at
  <sodaxunuo@gmail.com>; it is not available by cloning, downloading or opening an issue. Never commit or attach such
  material to the public repository.
- `key` changes only the 64-byte verification public key. `loader` adds the public key plus the 92-byte Stage-1 SD
  loader, path/state and four-byte RAM mount hook for a total 192-byte program diff. `restore` has all 37 official
  component payloads byte-identical to V1.5; only container version, header, directory hash/signature wrapper differ.
- The containers are provided as part of the public installer workflow. Their cryptographic verification is documented
  in [`developer/TESTPLAN.md`](developer/TESTPLAN.md); redistribution should retain this notice and the project licence.

## Trademarks and contact

Panasonic and LUMIX are trademarks of Panasonic Holdings Corporation. This project is independent and not affiliated
with, sponsored by or endorsed by Panasonic. Other names identify hardware, film stock or styles only.

Bug reports and permission questions: open an issue at <https://github.com/SodaPromise/nova-on-g100d/issues> or email
the maintainer at <sodaxunuo@gmail.com>.

---

<a id="zh-cn"></a>
# 第三方声明

本项目是面向 Panasonic LUMIX DC-G100D 的独立社区移植版。再分发副本时，请保留本声明及适用的许可证文本。本声明中的任何内容均不暗示获得上游作者、字体厂商、胶片品牌或相机制造商的背书。

## NOVA 与上游资源

- **NOVA** — 由 **frxncyyy 与贡献者**设计并开发，<https://github.com/frxncyyy/nova>。上游的相机代码、菜单、胶片数据库、色彩处理器和文档均按 **MIT with the Commons Clause** 许可证授权。上游许可证原文作为 [`LICENSE`](LICENSE) 收录。该许可证允许使用、修改和分享，但不允许销售本软件或价值实质性来源于本软件的服务。G100D 移植版及其主机工具按同一项目许可证分发；上游声明随其数据一并保留。
- **NOVAX9** — hoangphi01，<https://github.com/hoangphi01/novax9>。GX9 移植版在胶片组织、LUT 处理和跨机型架构方面是极具价值的参考。其实现归其作者所有。

## 胶片 LUT、配方与色彩数据

- **Film-Luts** — Yahia，2024，<https://github.com/YahiaAngelo/Film-Luts>，MIT。这些色彩表源自 Pat David 的胶片 HaldCLUT 合集，该合集随 **G'MIC / RawTherapee** 分发，按 **CC BY-SA** 许可证授权。对该合集及 HaldCLUT 谱系的署名均予保留。
- **Kodak Gold 200、UltraMax 400、CineStill 800T / 50D 观感** — **t3mujinpack**，MIT，© 2017 João Almeida，<https://github.com/t3mujinpack/t3mujinpack>。许可证与来源说明在上游 `developer/gen/films_src/t3mujinpack/` 中随数据一并提供；副本也收录于此，位于 [`developer/licenses/t3mujinpack/`](developer/licenses/t3mujinpack/)。
- **观感配方** — **caduceus-ep7**，<https://cakelesscoder.github.io/caduceus-ep7/>，Apache-2.0；以及 **MFilm / mfilm-canon-film-simulation**，<https://github.com/HNGSeries/mfilm-canon-film-simulation>（其许可证/声明见该仓库）。
- 可选的 `dist/firmware-v0.908-fluid-ui/NOVALUTS.BIN` 包含 326 条源自上游 NOVA 资源包的 LUT 记录；核心应用程序还内嵌了内置色彩数据和两个 V-Log 条目。再分发这些二进制资产时，请保留原始声明。
- **胶片与品牌名称**仅用于标识配方所唤起的大致观感或胶片类型。NOVA 与 Kodak、Fujifilm、CineStill 或任何其他商标权人均无关联，未受其赞助，也未获其背书。品牌名称仍归其各自所有者所有。

## 字体与字形

- 上游 NOVA 致谢 **Barlow**（SIL Open Font License 1.1）、**Noto Sans**（SIL OFL）和 **Material Symbols**（Apache-2.0）。上游分发的 Barlow 许可证文本已作为 [`developer/licenses/Barlow-OFL.txt`](developer/licenses/Barlow-OFL.txt) 收录。再分发 Noto Sans 和 Material Symbols 时，保留其各自的上游声明/许可证。
- S9 菜单 Beta 版直接调用相机原厂中文字库渲染中文；本仓库不包含或再分发任何外置中文字体文件。

## G100D 移植期间参考的研究项目

这些项目是本移植版致谢的高价值参考。其模型、固件地址、源代码和资产仍归各自作者所有；G100D 专属的研究与实现均独立完成。

- **LumixTool · LumiMod**，<https://github.com/LumiMod/LumixTool> — 纯 RAM 激活模型：验证锚点，写入少量 RAM 位置，在拨动电源开关重启后保留更改，并在取出电池后清除更改。
- **Luminol · LumiMod**，<https://github.com/LumiMod/Luminol> — 一个小型持久化加载器/基础程序，带有卡侧插件，并提供了 Boot Guard/恢复方面的设计思路。

## 已签名的 G100D 更新容器

`installer/flash_assets/{key,loader,restore}/G100DV15.bin` 是为互操作性研究而制作的、经过修改的 Panasonic DC-G100D V1.5 更新容器。它们**不是 Panasonic 发布的版本，也不是获其背书的固件**。

- 容器标头版本提升至 **1.51 / 1.52 / 1.53**；程序版本标记仍保持原厂 V1.5，因此相机正常显示的固件版本预计仍为原来的版本号。
- 项目密钥是公开验证材料。与之匹配的签名私钥离线保管，不在此仓库中。`installer/project_public_key.json` 和 `installer/flash_manifest.json` 仅包含公开坐标、公开哈希和元数据；再分发内容不包含私有签名标量、密钥备份或固件内容解密密钥。
- 本仓库及任何发布资产均不提供 Panasonic G100D V1.5 原厂固件内容解密密钥。确因互操作性研究需要原厂固件密钥资料的研究者，须向维护者 <sodaxunuo@gmail.com> 申请；克隆、下载或提交 issue 不会获得该密钥。切勿将此类材料提交或附加到公开仓库。
- `key` 仅更改 64 字节的验证公钥。`loader` 添加了公钥和 92 字节的 Stage-1 SD 加载器，再加上路径/状态与四字节 RAM 挂载钩子，程序差异总计 192 字节。`restore` 的全部 37 个官方组件有效载荷均与 V1.5 逐字节相同；仅容器版本、标头、目录哈希/签名封装有所不同。
- 这些容器作为公共安装器工作流程的一部分提供。其密码学验证记录在 [`developer/TESTPLAN.md`](developer/TESTPLAN.md) 中；再分发时应保留本声明和项目许可证。

## 商标与联系信息

Panasonic 和 LUMIX 是 Panasonic Holdings Corporation 的商标。本项目独立开发，与 Panasonic 无关联，未受其赞助，也未获其背书。其他名称仅用于标识硬件、胶片或风格。

错误报告与许可问题：请在 GitHub Issues 通过 <https://github.com/SodaPromise/nova-on-g100d/issues> 提交问题，或发送电子邮件至维护者 <sodaxunuo@gmail.com>。
