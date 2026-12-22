#!/usr/bin/env python3
"""NOVA on G100D V1.5 installer for two routes.

RAM route (R2, recommended first):
    python -B installer/g100d_installer.py ram
    python -B installer/g100d_installer.py ram --status
    python -B installer/g100d_installer.py ram --restore-hook

Persistent route (R3 is performed by the camera's own updater):
    python -B installer/g100d_installer.py flash-card --step key --sd E:\\
    python -B installer/g100d_installer.py flash-key
    python -B installer/g100d_installer.py flash-card --step loader --sd E:\\
    python -B installer/g100d_installer.py flash-card --step restore --sd E:\\

No camera is opened and no file is changed at import time.  USB access is
created lazily by subcommands which need it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from ram_image import (  # noqa: E402
    CAVE_BLK,
    CAVE_RAM,
    EXPECTED_HALFWORDS,
    EXPECT_HOOK_ORIG,
    HOOK_BLK,
    HOOK_PATCH_BYTES,
    HOOK_RAM,
    STATE_RAM,
    STUB_BYTES,
    VERSION_WORDS,
    bytes_at,
    whitelist_check,
)

MAX_WRITES_PER_SESSION = 20
MAX_KEY_WRITES_PER_SESSION = 16
DEFAULT_SETTLE_SECONDS = 90
DEFAULT_WRITE_DELAY = 0.075

# First flash step substitutes the project's public key at the stock verifier
# pointer in RAM.  The value is public; the private key is never shipped.
KEY_RAM = 0x05232C32
KEY_BLK = KEY_RAM & ~0xFF
PANASONIC_PUBLIC_KEY = bytes.fromhex(
    "5adc5581e104951f2ab558ee6781be92328021c160742b6c06cf3e71fdfafbe9"
    "fa0319cedb15aba6116f8d817f0e9666f50a4a81fadddfce727f7fc58d6014cc"
)


class InstallError(RuntimeError):
    """A safety gate or read-back verification failed."""


@dataclass
class RamInspection:
    hook: bytes
    halfwords: dict[int, int]
    todo: list[tuple[int, int]]
    installed: bool
    hook_stock: bool

    @property
    def remaining(self) -> int:
        return len(self.todo)

    @property
    def progress(self) -> int:
        return len(EXPECTED_HALFWORDS) - len(self.todo)


@dataclass
class AdvanceResult:
    state: str
    remaining: int


def _project_public_key() -> bytes:
    data = json.loads((HERE / "project_public_key.json").read_text(encoding="utf-8"))
    blob = bytes.fromhex(data["public_bytes_le"])
    if len(blob) != 64:
        raise InstallError("project_public_key.json 中的公钥长度错误。")
    return blob


PROJECT_PUBLIC_KEY = _project_public_key()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _analyze_memory(cblk: bytes, hook: bytes) -> RamInspection:
    if len(cblk) != 1024:
        raise InstallError("服务接口返回的代码洞块不是 1024 字节。")
    if hook == EXPECT_HOOK_ORIG:
        hook_stock = True
    elif hook == HOOK_PATCH_BYTES:
        hook_stock = False
    else:
        raise InstallError(
            f"挂载点 {HOOK_RAM:#010x} 既不是已知 V1.5 原值，也不是本工具的补丁：{hook.hex()}。"
            "请拔出电池断电后重试，或停止并保留现场。"
        )

    values: dict[int, int] = {}
    todo: list[tuple[int, int]] = []
    for addr, want, region in EXPECTED_HALFWORDS:
        actual = struct.unpack_from("<H", cblk, addr - CAVE_BLK)[0]
        values[addr] = actual
        if hook_stock:
            if actual not in (0xFFFF, want):
                raise InstallError(
                    f"代码洞区出现非空未知内容：{addr:#010x} = {actual:#06x}，"
                    f"预期为 FF 或 {want:#06x}（{region}）。未写入任何字节。"
                )
            if actual != want:
                todo.append((addr, want))
        elif region in ("stub", "path") and actual != want:
            raise InstallError(
                f"发现旧钩子，但 {addr:#010x} 的引导器/路径不完整；现场不一致，未写入任何字节。"
            )

    installed = (not hook_stock) and not todo
    if not hook_stock and not installed:
        # With the patched hook only state bytes may differ; stub/path were
        # checked above and already matched, so todo is empty here.
        raise AssertionError("unreachable RAM state")
    return RamInspection(hook=hook, halfwords=values, todo=todo, installed=installed, hook_stock=hook_stock)


def _check_versions(service) -> None:
    for addr, expected in VERSION_WORDS:
        got = service.read16(addr)
        if got != expected:
            raise InstallError(
                f"固件版本锚点 {addr:#010x} 为 {got.hex()}，预期 {expected.hex()}。"
                "本安装器只支持原厂 DC-G100D V1.5；未写入任何字节。"
            )


def inspect_ram(service) -> RamInspection:
    """Read-only inspection. Consumes four service commands."""
    cblk = service.read_block(CAVE_BLK)
    hblk = service.read_block(HOOK_BLK)
    _check_versions(service)
    hook = bytes_at(hblk, HOOK_BLK, HOOK_RAM, 4)
    return _analyze_memory(cblk, hook)


def _activate(service, cblk: bytes, hook: bytes, *, write_delay: float = DEFAULT_WRITE_DELAY) -> AdvanceResult:
    state = _analyze_memory(cblk, hook)
    if not state.hook_stock:
        if state.installed:
            return AdvanceResult("installed", 0)
        raise InstallError("当前 RAM 状态异常，未写钩子。")
    if state.todo:
        raise InstallError(f"Stage-1 尚未完成，还缺 {len(state.todo)} 个半字，未写钩子。")

    for i in range(0, 4, 2):
        addr = HOOK_RAM + i
        whitelist_check(addr)
        service.write16(addr, struct.unpack_from("<H", HOOK_PATCH_BYTES, i)[0])
        time.sleep(write_delay)
    readback = bytes_at(service.read_block(HOOK_BLK), HOOK_BLK, HOOK_RAM, 4)
    if readback != HOOK_PATCH_BYTES:
        raise InstallError(f"挂载钩子回读不符：{readback.hex()}，预期 {HOOK_PATCH_BYTES.hex()}。")
    return AdvanceResult("installed", 0)


def advance_ram(
    service,
    *,
    max_writes: int = MAX_WRITES_PER_SESSION,
    write_delay: float = DEFAULT_WRITE_DELAY,
) -> AdvanceResult:
    """Inspect and perform at most one safe batch in the current USB session."""
    if not -5 <= write_delay <= 2:
        raise ValueError("write_delay out of range")
    info = inspect_ram(service)
    if info.installed:
        return AdvanceResult("installed", 0)
    if not info.hook_stock:
        raise InstallError("发现无法识别的钩子状态。")

    batch = info.todo[:max_writes]
    if batch:
        for addr, want in batch:
            whitelist_check(addr)
            service.write16(addr, want)
            time.sleep(write_delay)
        cblk = service.read_block(CAVE_BLK)
        post = _analyze_memory(cblk, info.hook)
        if post.remaining:
            return AdvanceResult("reboot_required", post.remaining)
        return _activate(service, cblk, info.hook, write_delay=write_delay)

    return _activate(service, service.read_block(CAVE_BLK), info.hook, write_delay=write_delay)


def restore_ram_hook(service, *, write_delay: float = DEFAULT_WRITE_DELAY) -> bool:
    """Restore the four-byte RAM hook. Returns True when a write was needed."""
    _check_versions(service)
    hook = bytes_at(service.read_block(HOOK_BLK), HOOK_BLK, HOOK_RAM, 4)
    if hook == EXPECT_HOOK_ORIG:
        return False
    if hook != HOOK_PATCH_BYTES:
        raise InstallError(f"RAM 钩子为未知值 {hook.hex()}，不覆盖。")
    for i in range(0, 4, 2):
        addr = HOOK_RAM + i
        whitelist_check(addr)
        service.write16(addr, struct.unpack_from("<H", EXPECT_HOOK_ORIG, i)[0])
        time.sleep(write_delay)
    got = bytes_at(service.read_block(HOOK_BLK), HOOK_BLK, HOOK_RAM, 4)
    if got != EXPECT_HOOK_ORIG:
        raise InstallError(f"恢复钩子后回读不符：{got.hex()}。")
    return True


def _analyze_project_key(current: bytes) -> list[tuple[int, int]]:
    todo: list[tuple[int, int]] = []
    for i in range(0, 64, 2):
        actual = struct.unpack_from("<H", current, i)[0]
        stock = struct.unpack_from("<H", PANASONIC_PUBLIC_KEY, i)[0]
        want = struct.unpack_from("<H", PROJECT_PUBLIC_KEY, i)[0]
        if actual not in (stock, want):
            raise InstallError("RAM 中的验签公钥既非官方 V1.5 值，也非本项目公钥；未写入。")
        if actual != want:
            todo.append((KEY_RAM + i, want))
    return todo


def _read_project_key_state(service) -> str:
    block = service.read_block(KEY_BLK)
    current = bytes_at(block, KEY_BLK, KEY_RAM, 64)
    if current == PANASONIC_PUBLIC_KEY:
        return "stock"
    if current == PROJECT_PUBLIC_KEY:
        return "project"
    _analyze_project_key(current)
    return "partial"


def inspect_project_key(service) -> str:
    """Read-only verifier-key check, gated by the two V1.5 version words."""
    _check_versions(service)
    return _read_project_key_state(service)


def advance_project_key(
    service,
    *,
    max_writes: int = MAX_KEY_WRITES_PER_SESSION,
    write_delay: float = DEFAULT_WRITE_DELAY,
) -> AdvanceResult:
    """Resumable R2 staging of the project public key in RAM (16+16 halfwords)."""
    if not -5 <= write_delay <= 2:
        raise ValueError("write_delay out of range")
    _check_versions(service)
    block = service.read_block(KEY_BLK)
    current = bytes_at(block, KEY_BLK, KEY_RAM, 64)
    todo = _analyze_project_key(current)
    if not todo:
        return AdvanceResult("installed", 0)
    batch = todo[:max_writes]
    for addr, value in batch:
        service.write16(addr, value)
        time.sleep(write_delay)
    post_block = service.read_block(KEY_BLK)
    post_current = bytes_at(post_block, KEY_BLK, KEY_RAM, 64)
    remaining = _analyze_project_key(post_current)
    written_addrs = {addr for addr, _v in batch}
    if any(addr in written_addrs for addr, _v in remaining):
        raise InstallError("公钥回读不符；请断电重启相机后重试。")
    if remaining:
        return AdvanceResult("reboot_required", len(remaining))
    return AdvanceResult("installed", 0)


def patch_project_key(
    service,
    *,
    write_delay: float = DEFAULT_WRITE_DELAY,
) -> bool:
    """Single-session R2 helper kept for direct API callers."""
    _check_versions(service)
    state = _read_project_key_state(service)
    if state == "project":
        return False
    res = advance_project_key(service, max_writes=32, write_delay=write_delay)
    return res.state == "installed"


def _manifest() -> dict:
    return json.loads((HERE / "flash_manifest.json").read_text(encoding="utf-8"))


def _verify_asset(base: Path, item: dict, kind: str) -> None:
    path = base / item["relative_path"]
    if not path.is_file():
        raise InstallError(f"缺少{kind}：{item['relative_path']}")
    size = path.stat().st_size
    if size < 1024:
        head = path.read_bytes()
        if b"https://git-lfs.github.com/spec/v1" in head:
            raise InstallError(
                f"检测到 {item['relative_path']} 是 Git LFS 占位文件，不是实际固件包。"
                "请从 GitHub Release 页面下载 flash-assets-v1.5.zip 并解压到仓库根目录后重试。"
            )
    if size != item["size"] or _sha256_file(path) != item["sha256"]:
        raise InstallError(f"{kind}校验失败：{item['relative_path']}")


def _sd_root(path: Path) -> Path:
    """Resolve a camera-card root and refuse an unrelated directory.

    A camera-formatted card has a top-level DCIM directory. This is a cheap
    guard against passing a system/user directory to --sd by mistake.
    """
    root = path.resolve()
    if not root.is_dir():
        raise InstallError(f"SD 卡目录不存在：{root}")
    if not (root / "DCIM").is_dir():
        raise InstallError(
            f"{root} 根目录没有 DCIM；请传入相机格式化并拍过照片的 SD 卡根目录，不要传仓库或普通文件夹。"
        )
    return root


def _copy_verified(src: Path, dst: Path, expected_size: int, expected_sha: str, label: str) -> None:
    """Write a sibling temp file, fsync it, verify, then atomically replace target."""
    tmp = dst.with_name(dst.name + ".novatmp")
    try:
        with src.open("rb") as rf, tmp.open("wb") as wf:
            while True:
                chunk = rf.read(1024 * 1024)
                if not chunk:
                    break
                wf.write(chunk)
            wf.flush()
            os.fsync(wf.fileno())
        if tmp.stat().st_size != expected_size or _sha256_file(tmp) != expected_sha:
            raise InstallError(f"写入后的 {label} 校验失败；目标未替换。")
        os.replace(tmp, dst)
        if dst.stat().st_size != expected_size or _sha256_file(dst) != expected_sha:
            raise InstallError(f"替换后的 {label} 校验失败。")
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def verify_flash_assets(package_ids: tuple[str, ...] | None = None) -> dict:
    """Check manifest hashes. No camera access.

    With no argument every package is verified (release audit).  The card
    preparation commands pass only the assets their route needs, so the RAM
    route does not require the three large Flash containers to be fetched.
    """
    manifest = _manifest()
    for item in manifest["packages"]:
        if package_ids is None or item["id"] in package_ids:
            _verify_asset(HERE, item, "Flash 包")
    return manifest


def prepare_ram_card(sd_root: Path) -> list[Path]:
    """Copy the verified RAM-route application assets to the card root."""
    manifest = _manifest()
    sd_root = _sd_root(sd_root)
    if (sd_root / "NOVA.RUN").exists():
        raise InstallError("SD 根目录有旧 NOVA.RUN；请先备份并移走它，确保本次是一次干净的首次启动。")
    written: list[Path] = []
    for asset in manifest["app_assets"]:
        _verify_asset(ROOT, asset, "应用资产")
        src = ROOT / asset["relative_path"]
        dst = sd_root / asset["target_name"]
        _copy_verified(src, dst, asset["size"], asset["sha256"], asset["target_name"])
        written.append(dst)
    return written


def prepare_flash_card(sd_root: Path, step: str) -> list[Path]:
    """Copy one verified update package to the card root; no device I/O."""
    manifest = _manifest()
    sd_root = _sd_root(sd_root)
    names = {"key": "key", "loader": "loader", "restore": "restore"}
    if step not in names:
        raise InstallError("未知 Flash 步骤。")
    pkg = next(p for p in manifest["packages"] if p["id"] == names[step])
    _verify_asset(HERE, pkg, "Flash 包")
    target = sd_root / "G100DV15.bin"
    if step == "restore" and (sd_root / "G100DLDR.BIN").exists():
        raise InstallError("恢复前请先把 SD 根目录的 G100DLDR.BIN 移到备份目录，再运行本命令。")
    legacy_updates = sorted(p.name for p in sd_root.iterdir() if p.is_file() and p.suffix.lower() == ".upd")
    if legacy_updates:
        raise InstallError(f"SD 根目录还有旧 .upd 更新文件 {legacy_updates}；请移到备份目录，只保留本次安装对应的更新文件。")
    if step in ("key", "loader") and (sd_root / "NOVA.RUN").exists():
        raise InstallError("SD 根目录有旧 NOVA.RUN；请先备份并移走它，再准备安装卡。")

    written: list[Path] = []
    _copy_verified(HERE / pkg["relative_path"], target, pkg["size"], pkg["sha256"], "Flash 包")
    written.append(target)

    app_by_id = {a["id"]: a for a in manifest["app_assets"]}
    if step in ("key", "loader"):
        for asset_id in ("app", "optional_luts"):
            asset = app_by_id[asset_id]
            _verify_asset(ROOT, asset, "应用资产")
            src = ROOT / asset["relative_path"]
            dst = sd_root / asset["target_name"]
            _copy_verified(src, dst, asset["size"], asset["sha256"], asset["target_name"])
            written.append(dst)
    return written


def _countdown(seconds: int) -> None:
    remaining = max(0, int(seconds))
    while remaining:
        print(f"  等待 USB 服务通道稳定：剩余 {remaining} 秒（保持相机供电和连接）...", flush=True)
        step = min(10, remaining)
        time.sleep(step)
        remaining -= step


def _open_service(settle: int):
    # Imported lazily so offline commands never initialize USB libraries.
    from service import Service
    _countdown(settle)
    return Service()


def _ask_ready(message: str) -> bool:
    return input(f"{message} 准备好后按 Enter 继续（输入 q 退出）：").strip().lower() != "q"


def cmd_ram(args) -> int:
    if args.status:
        try:
            with _open_service(args.settle) as svc:
                info = inspect_ram(svc)
            print(f"V1.5 版本锚点：通过")
            print(f"挂载钩子：{'原厂' if info.hook_stock else '本工具已激活'}")
            print(f"Stage-1：{info.progress}/62 半字；{'已激活' if info.installed else '尚未激活'}")
            return 0
        except Exception as exc:
            print(f"[停止] {exc}")
            return 1

    if args.restore_hook:
        try:
            with _open_service(args.settle) as svc:
                changed = restore_ram_hook(svc)
            print("RAM 钩子已恢复原厂。" if changed else "RAM 钩子已经是原厂字节，无需写入。")
            return 0
        except Exception as exc:
            print(f"[停止] {exc}")
            return 1

    print("=" * 68)
    print(" NOVA on G100D V1.5 · 临时 RAM 安装（R2，不写 Flash）")
    print(" 仅支持 Panasonic DC-G100D / MC3231 / 原厂 V1.5")
    print("=" * 68)
    print("进入工程模式前，请先在相机菜单中把 Fn4 按钮功能设为 AF/AE LOCK。")
    print("需要：SD 根目录已放 dist/G100DLDR.BIN；相机已进入工程服务模式并连接 USB。")
    print("提示：此路线不持久化。拔出电池后临时代码消失，重新运行本命令即可。")
    if not _ask_ready("确认相机已在工程模式，且 Windows 已把 04DA:2370 绑定 WinUSB。"):
        return 0

    while True:
        try:
            svc = _open_service(args.settle)
            try:
                result = advance_ram(svc, write_delay=args.write_delay)
            finally:
                svc.close()
        except Exception as exc:
            print(f"\n[本次会话未完成] {exc}")
            ans = input("拨电源开关 OFF，再保持 Fn4（已设为 AF/AE LOCK）+WB+DISP 拨回 ON；可按 q 退出，Enter 重试：").strip().lower()
            if ans == "q":
                return 1
            continue

        if result.state == "installed":
            print("\n" + "*" * 68)
            print(" RAM 安装与回读校验完成。")
            print(" 1. 拔掉 USB 线。")
            print(" 2. 只拨电源开关 OFF→ON（不要拔出电池）。")
            print(" 3. 屏幕应出现 NOVA 启动提示；长按已设置的入口键打开菜单。")
            print(" 要回原厂：拔出电池断电，或移除 NOVA 卡后重新上电。")
            print("*" * 68)
            return 0

        print(f"\n本轮已写入并回读；Stage-1 还剩 {result.remaining}/62 个半字。")
        print("请拨电源开关 OFF（不要拔出电池），保持 Fn4（已设为 AF/AE LOCK）+WB+DISP 拨回 ON 重进工程模式。")
        print("进度保存在相机 RAM，下一轮只补写剩余半字。")
        if not _ask_ready("重新进入工程模式并连接 USB 后，"):
            return 1
        # The next loop iteration waits args.settle seconds before opening USB.


def cmd_flash_key(args) -> int:
    print("=" * 68)
    print(" Flash 路线 · 第 1 步的 RAM 准备（R2，分 2 轮写入；尚未写 Flash）")
    print("=" * 68)
    print("本命令把项目公钥分两轮（16+16 半字）写入 RAM 验签位置，支持断点续传；")
    print("全部写完后拔掉 USB，不要断电，直接按回放键运行 SD 卡上的第 1 个升级包。")
    print("进入工程模式前，请先确认相机的 Fn4 按钮功能已设为 AF/AE LOCK。")
    if not _ask_ready("确认相机已在工程模式、已插好含 key 阶段包的 SD 卡。"):
        return 0
    while True:
        try:
            with _open_service(args.settle) as svc:
                result = advance_project_key(svc, write_delay=args.write_delay)
        except Exception as exc:
            print(f"\n[本次会话未完成] {exc}")
            ans = input("拨电源开关 OFF（不要拔出电池），再保持 Fn4（已设为 AF/AE LOCK）+WB+DISP 拨回 ON；按 q 退出，Enter 重试：").strip().lower()
            if ans == "q":
                return 1
            continue

        if result.state == "installed":
            print("\n" + "*" * 68)
            print(" 已在本次 RAM 中写入并校验全部项目公钥（32/32 半字）。")
            print(" 下一步：拔掉 USB，保持供电不要关机；直接按回放键，按相机提示确认更新到 Ver 1.51。")
            print("*" * 68)
            return 0

        print(f"\n本轮已写入并回读；项目公钥还剩 {result.remaining}/32 个半字。")
        print("请拨电源开关 OFF（不要拔出电池），保持 Fn4（已设为 AF/AE LOCK）+WB+DISP 拨回 ON 重进工程模式。")
        print("进度保存在相机 RAM，下一轮只补写剩余半字。")
        if not _ask_ready("重新进入工程模式并连接 USB 后，"):
            return 1


def cmd_flash_card(args) -> int:
    try:
        written = prepare_flash_card(Path(args.sd), args.step)
    except Exception as exc:
        print(f"[停止] {exc}")
        return 1
    print("SD 卡准备并校验完成：")
    for p in written:
        print(f"  {p.name}  {p.stat().st_size} B  {_sha256_file(p)[:16]}...")
    if args.step == "key":
        print("下一步（R2 + R3）：确认 Fn4 已设为 AF/AE LOCK → 用 Fn4+WB+DISP 进入服务模式 → 运行 flash-key →")
        print("拔 USB → 按回放键 → 在相机上确认更新。相机自行写 Flash。")
    elif args.step == "loader":
        print("下一步（R3）：把卡插回相机 → 开机后按回放键 → 确认第二个更新到 Ver 1.52。")
        print("自动重启后，卡上的 G100DLDR.BIN 由新 loader 载入。")
    else:
        print("下一步（R3）：把卡插回相机 → 开机后按回放键 → 确认恢复到官方内容的 Ver 1.53。")
    return 0


def cmd_ram_card(args) -> int:
    try:
        written = prepare_ram_card(Path(args.sd))
    except Exception as exc:
        print(f"[停止] {exc}")
        return 1
    print("RAM 路线的 SD 卡准备并校验完成：")
    for p in written:
        print(f"  {p.name}  {p.stat().st_size} B  {_sha256_file(p)[:16]}...")
    print("下一步：安全弹出 SD 卡并插入相机；保持相机正常关机，接好 USB，然后进入工程服务模式。")
    print("在仓库根目录运行：python -B installer/g100d_installer.py ram")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    ram = sub.add_parser("ram", help="安装临时 RAM 路线（不写 Flash）")
    ram.add_argument("--status", action="store_true", help="只读查看 RAM 状态")
    ram.add_argument("--restore-hook", action="store_true", help="将 RAM 挂载钩子恢复为原厂字节")
    ram.add_argument("--settle", type=int, default=DEFAULT_SETTLE_SECONDS, help="连接前后等待秒数，默认 90")
    ram.add_argument("--write-delay", type=float, default=DEFAULT_WRITE_DELAY, help=argparse.SUPPRESS)
    ram.set_defaults(func=cmd_ram)
    key = sub.add_parser("flash-key", help="为 Flash 路线第一步临时替换 RAM 公钥（R2）")
    key.add_argument("--settle", type=int, default=DEFAULT_SETTLE_SECONDS)
    key.add_argument("--write-delay", type=float, default=DEFAULT_WRITE_DELAY, help=argparse.SUPPRESS)
    key.set_defaults(func=cmd_flash_key)
    card = sub.add_parser("flash-card", help="将已签名 Flash 包及所需应用复制到 SD 根目录")
    card.add_argument("--step", choices=("key", "loader", "restore"), required=True)
    card.add_argument("--sd", required=True, help="SD 卡根目录，例如 E:\\\\")
    card.set_defaults(func=cmd_flash_card)
    ram_card = sub.add_parser("ram-card", help="将已验证的 RAM 路线应用资产复制到 SD 根目录")
    ram_card.add_argument("--sd", required=True, help="SD 卡根目录，例如 E:\\\\")
    ram_card.set_defaults(func=cmd_ram_card)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
