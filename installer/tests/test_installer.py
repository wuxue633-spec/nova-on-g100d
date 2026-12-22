"""Offline tests for the public G100D installer. No camera or USB access."""
from __future__ import annotations

import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTALLER = HERE.parent
ROOT = INSTALLER.parent
sys.path.insert(0, str(INSTALLER))

import g100d_installer as inst  # noqa: E402
import ram_image as ri  # noqa: E402


class FakeMemory:
    def __init__(self):
        self.blocks = {
            ri.CAVE_BLK: bytearray(b"\xff" * 1024),
            ri.HOOK_BLK: bytearray(b"\xff" * 1024),
            inst.KEY_BLK: bytearray(1024),
        }
        self._put(ri.HOOK_BLK, ri.HOOK_RAM, ri.EXPECT_HOOK_ORIG)
        self._put(inst.KEY_BLK, inst.KEY_RAM, inst.PANASONIC_PUBLIC_KEY)
        self.versions = {addr: want for addr, want in ri.VERSION_WORDS}
        self.writes = []
        self.cmd_count = 0

    def _put(self, block_base, addr, blob):
        off = addr - block_base
        self.blocks[block_base][off:off + len(blob)] = blob

    def read_block(self, addr):
        self.cmd_count += 1
        if addr not in self.blocks:
            raise AssertionError(f"unexpected block read {addr:#x}")
        return bytes(self.blocks[addr])

    def read16(self, addr):
        self.cmd_count += 1
        if addr not in self.versions:
            raise AssertionError(f"unexpected word read {addr:#x}")
        return self.versions[addr]

    def write16(self, addr, value):
        self.cmd_count += 1
        value &= 0xFFFF
        for base in (ri.CAVE_BLK, ri.HOOK_BLK, inst.KEY_BLK):
            if base <= addr < base + 1024:
                struct.pack_into("<H", self.blocks[base], addr - base, value)
                self.writes.append((addr, value))
                return
        raise AssertionError(f"fake transport received an out-of-plan write {addr:#x}")


class RamImageTests(unittest.TestCase):
    def test_stub_is_pinned_92_bytes(self):
        self.assertEqual(len(ri.STUB_BYTES), 92)
        self.assertEqual(
            hashlib.sha256(ri.STUB_BYTES).hexdigest(),
            "9fe87bf9038f13a1a41645bc4e3bd84799d9a91a09345cc19ca20a175b377b14",
        )
        self.assertEqual(ri.HOOK_PATCH_BYTES.hex(), "28f2fdf6")
        self.assertEqual(len(ri.EXPECTED_HALFWORDS), 62)
        self.assertEqual(len({addr for addr, _v, _r in ri.EXPECTED_HALFWORDS}), 62)

    def test_whitelist_refuses_nearby_memory(self):
        for addr, _want, _region in ri.EXPECTED_HALFWORDS:
            ri.whitelist_check(addr)
        ri.whitelist_check(ri.HOOK_RAM)
        ri.whitelist_check(ri.HOOK_RAM + 2)
        for addr in (ri.HOOK_RAM - 2, ri.HOOK_RAM + 4, ri.STATE_RAM - 2, ri.STATE_RAM + 16, 0x05275900):
            with self.assertRaises(ValueError):
                ri.whitelist_check(addr)

    def test_public_key_file_contains_public_material_only(self):
        obj = json.loads((INSTALLER / "project_public_key.json").read_text(encoding="utf-8"))
        self.assertNotIn("d", obj)
        self.assertEqual(len(bytes.fromhex(obj["public_bytes_le"])), 64)
        self.assertEqual(
            hashlib.sha256(bytes.fromhex(obj["public_bytes_le"])).hexdigest(),
            "d4b060b1573916a13955b25c97d780a0f01ad5d2409f5f5dd935a4146102f5a3",
        )


class RamFlowTests(unittest.TestCase):
    def test_four_resumable_sessions_reach_installed_state(self):
        mem = FakeMemory()
        self.assertEqual(inst.inspect_ram(mem).remaining, 62)
        info = inst.inspect_ram(mem)
        self.assertTrue(info.hook_stock and not info.installed and info.progress == 0)

        results = []
        for session in range(4):
            mem.cmd_count = 0
            result = inst.advance_ram(mem, write_delay=0)
            results.append(result.state)
            self.assertLessEqual(mem.cmd_count, 26, "keep each real service session well inside the unstable budget")
        self.assertEqual(results, ["reboot_required", "reboot_required", "reboot_required", "installed"])
        self.assertEqual(len(mem.writes), 64)  # 62 Stage-1 halfwords + 2 hook halfwords
        final = inst.inspect_ram(mem)
        self.assertTrue(final.installed and not final.hook_stock and final.remaining == 0)
        self.assertEqual(ri.bytes_at(mem.read_block(ri.HOOK_BLK), ri.HOOK_BLK, ri.HOOK_RAM, 4), ri.HOOK_PATCH_BYTES)

        before = len(mem.writes)
        again = inst.advance_ram(mem, write_delay=0)
        self.assertEqual((again.state, len(mem.writes)), ("installed", before))

    def test_wrong_firmware_anchor_refuses_before_write(self):
        mem = FakeMemory()
        mem.versions[ri.VERSION_WORDS[1][0]] = b"\x51\x01"
        with self.assertRaisesRegex(inst.InstallError, "版本锚点"):
            inst.advance_ram(mem, write_delay=0)
        self.assertEqual(mem.writes, [])

    def test_unknown_nonblank_cave_refuses_before_write(self):
        mem = FakeMemory()
        addr = ri.CAVE_RAM + 10
        struct.pack_into("<H", mem.blocks[ri.CAVE_BLK], addr - ri.CAVE_BLK, 0x1234)
        with self.assertRaisesRegex(inst.InstallError, "未知内容"):
            inst.advance_ram(mem, write_delay=0)
        self.assertEqual(mem.writes, [])

    def test_unknown_hook_refuses(self):
        mem = FakeMemory()
        mem._put(ri.HOOK_BLK, ri.HOOK_RAM, b"\x00\x00\x00\x00")
        with self.assertRaisesRegex(inst.InstallError, "挂载点"):
            inst.inspect_ram(mem)
        self.assertEqual(mem.writes, [])

    def test_patched_hook_with_incomplete_cave_refuses(self):
        mem = FakeMemory()
        mem._put(ri.HOOK_BLK, ri.HOOK_RAM, ri.HOOK_PATCH_BYTES)
        with self.assertRaisesRegex(inst.InstallError, "不一致"):
            inst.inspect_ram(mem)
        self.assertEqual(mem.writes, [])

    def test_restore_hook_is_verified_and_idempotent(self):
        mem = FakeMemory()
        for _ in range(4):
            res = inst.advance_ram(mem, write_delay=0)
        self.assertEqual(res.state, "installed")
        self.assertTrue(inst.restore_ram_hook(mem, write_delay=0))
        self.assertEqual(ri.bytes_at(mem.read_block(ri.HOOK_BLK), ri.HOOK_BLK, ri.HOOK_RAM, 4), ri.EXPECT_HOOK_ORIG)
        self.assertFalse(inst.restore_ram_hook(mem, write_delay=0))

    def test_project_key_patch_is_exact_and_idempotent(self):
        mem = FakeMemory()
        self.assertEqual(inst.inspect_project_key(mem), "stock")
        mem.cmd_count = 0
        self.assertTrue(inst.patch_project_key(mem, write_delay=0))
        self.assertEqual(mem.cmd_count, 36)  # 2 version reads + 2 key reads + 32 writes
        self.assertEqual(len(mem.writes), 32)
        self.assertTrue(all(inst.KEY_RAM <= a < inst.KEY_RAM + 64 for a, _v in mem.writes))
        self.assertEqual(inst.inspect_project_key(mem), "project")
        before = len(mem.writes)
        self.assertFalse(inst.patch_project_key(mem, write_delay=0))
        self.assertEqual(len(mem.writes), before)
        wrong = FakeMemory()
        wrong.versions[ri.VERSION_WORDS[0][0]] = b"\x51\x01"
        with self.assertRaisesRegex(inst.InstallError, "版本锚点"):
            inst.patch_project_key(wrong, write_delay=0)
        self.assertEqual(wrong.writes, [])

    def test_unknown_verifier_key_refuses(self):
        mem = FakeMemory()
        mem._put(inst.KEY_BLK, inst.KEY_RAM, b"\x11" * 64)
        with self.assertRaisesRegex(inst.InstallError, "验签公钥"):
            inst.patch_project_key(mem, write_delay=0)
        self.assertEqual(mem.writes, [])


class FlashCardTests(unittest.TestCase):
    def test_manifest_matches_bundled_assets(self):
        manifest = inst.verify_flash_assets()
        self.assertEqual([p["id"] for p in manifest["packages"]], ["key", "loader", "restore"])
        self.assertEqual(manifest["app_assets"][0]["version"], "V0.908-fluid-ui")
        self.assertEqual(manifest["app_assets"][0]["sha256"], "ff72de9ae03b066276151d62fff8b1a10ca1c98168365b2d9b426b270a7c2ef4")
        self.assertTrue(manifest["app_assets"][1]["required_for_boot"] is False)

    def test_card_staging_each_step(self):
        manifest = inst.verify_flash_assets()
        expected_by_id = {p["id"]: p for p in manifest["packages"]}
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            key_root = base / "key"
            key_root.mkdir()
            (key_root / "DCIM").mkdir()
            written = inst.prepare_flash_card(key_root, "key")
            self.assertEqual({p.name for p in written}, {"G100DV15.bin", "G100DLDR.BIN", "NOVALUTS.BIN"})
            self.assertEqual(hashlib.sha256((key_root / "G100DV15.bin").read_bytes()).hexdigest(), expected_by_id["key"]["sha256"])
            self.assertEqual(hashlib.sha256((key_root / "G100DLDR.BIN").read_bytes()).hexdigest(), manifest["app_assets"][0]["sha256"])

            loader_root = base / "loader"
            loader_root.mkdir()
            (loader_root / "DCIM").mkdir()
            inst.prepare_flash_card(loader_root, "loader")
            self.assertEqual(hashlib.sha256((loader_root / "G100DV15.bin").read_bytes()).hexdigest(), expected_by_id["loader"]["sha256"])
            self.assertTrue((loader_root / "G100DLDR.BIN").is_file())

            restore_root = base / "restore"
            restore_root.mkdir()
            (restore_root / "DCIM").mkdir()
            written = inst.prepare_flash_card(restore_root, "restore")
            self.assertEqual([p.name for p in written], ["G100DV15.bin"])
            self.assertEqual(hashlib.sha256((restore_root / "G100DV15.bin").read_bytes()).hexdigest(), expected_by_id["restore"]["sha256"])
            (restore_root / "G100DLDR.BIN").write_bytes(b"app")
            with self.assertRaisesRegex(inst.InstallError, "恢复前"):
                inst.prepare_flash_card(restore_root, "restore")
            (restore_root / "G100DLDR.BIN").unlink()
            (restore_root / "MC3231e.upd").write_bytes(b"old")
            with self.assertRaisesRegex(inst.InstallError, "upd"):
                inst.prepare_flash_card(restore_root, "restore")
            (restore_root / "MC3231e.upd").unlink()
            self.assertEqual(list(key_root.glob("*.novatmp")), [])

    def test_prepare_refuses_missing_card_directory(self):
        with self.assertRaisesRegex(inst.InstallError, "SD 卡目录"):
            inst.prepare_flash_card(Path("Z:/definitely/not/a/card"), "key")
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(inst.InstallError, "DCIM"):
                inst.prepare_flash_card(Path(td), "key")

    def test_ram_card_staging_verifies_core_and_optional_pack(self):
        manifest = inst.verify_flash_assets()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "DCIM").mkdir()
            written = inst.prepare_ram_card(root)
            self.assertEqual({p.name for p in written}, {"G100DLDR.BIN", "NOVALUTS.BIN"})
            self.assertEqual(hashlib.sha256((root / "G100DLDR.BIN").read_bytes()).hexdigest(), manifest["app_assets"][0]["sha256"])
            self.assertEqual(hashlib.sha256((root / "NOVALUTS.BIN").read_bytes()).hexdigest(), manifest["app_assets"][1]["sha256"])
            (root / "NOVA.CFG").write_text("keep me", encoding="utf-8")
            inst.prepare_ram_card(root)
            self.assertEqual((root / "NOVA.CFG").read_text(encoding="utf-8"), "keep me")
            (root / "NOVA.RUN").write_text("starting\n", encoding="utf-8")
            with self.assertRaisesRegex(inst.InstallError, "NOVA.RUN"):
                inst.prepare_ram_card(root)

    def test_flash_card_refuses_stale_boot_marker_for_app_bearing_steps(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "DCIM").mkdir()
            (root / "NOVA.RUN").write_text("starting\n", encoding="ascii")
            with self.assertRaisesRegex(inst.InstallError, "NOVA.RUN"):
                inst.prepare_flash_card(root, "loader")
            inst.prepare_flash_card(root, "restore")


if __name__ == "__main__":
    unittest.main(verbosity=2)
