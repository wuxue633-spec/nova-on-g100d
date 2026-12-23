import os
import re
import subprocess
import sys

SRC = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.join(SRC, "..", "simulator")
sys.path.insert(0, HERE)
from preview_version import VERSION
from ui_port_sources import generate
if len(sys.argv) != 2:
    sys.exit("Usage: python -B developer/src/build_app.py <NOVA source root>")
NOVA_ORIG = os.path.abspath(os.path.join(sys.argv[1], "developer", "src"))
ARM_GCC = "arm-none-eabi-gcc"
ARM_OBJCOPY = "arm-none-eabi-objcopy"
ARM_NM = "arm-none-eabi-nm"
ARM_SIZE = "arm-none-eabi-size"

OUT_DIR = os.path.join(HERE, "out")
os.makedirs(OUT_DIR, exist_ok=True)

EXPECTED_TRAMPS = {
    "lut_apply_tramp":      0x05380008,
    "key_scan_tramp":       0x0538001A,
    "disp_swap_tramp":      0x0538002C,
    "disp_vis_tramp":       0x05380048,
    "touch_dispatch_tramp": 0x0538005A,
    "touch_af_tramp":       0x0538007C,
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("CMD FAILED:", " ".join(cmd))
        print(r.stdout)
        print(r.stderr)
        sys.exit(r.returncode)
    return r.stdout


def build_arm():
    generate(NOVA_ORIG, OUT_DIR)
    print(f"=== 1. Building ARM Cortex-A7 G100DLDR.BIN ({VERSION}) ===")
    cflags = [
        "-mcpu=cortex-a7", "-mthumb", "-Os",
        "-ffreestanding", "-nostdlib",
        "-ffunction-sections", "-fdata-sections",
        "-fno-builtin", "-fno-exceptions",
        "-DNOVA_NO_S9", "-DCUBE_HOST",
        "-I", SRC,
        "-I", HERE,
        "-I", OUT_DIR,
        "-I", NOVA_ORIG,
    ]
    asm_src = os.path.join(SRC, "entry.S")
    c_srcs = [
        os.path.join(NOVA_ORIG, "gfx.c"),
        os.path.join(OUT_DIR, "ui_g100d_generated.c"),
        os.path.join(HERE, "menu_g100d_port.c"),
        os.path.join(NOVA_ORIG, "can.c"),
        os.path.join(NOVA_ORIG, "filmdb.c"),
        os.path.join(NOVA_ORIG, "looks.c"),
        os.path.join(NOVA_ORIG, "assets.c"),
        os.path.join(NOVA_ORIG, "lutc.c"),
        os.path.join(NOVA_ORIG, "lut3d.c"),
        os.path.join(NOVA_ORIG, "cube.c"),
        os.path.join(HERE, "feat_g100d.c"),
        os.path.join(HERE, "pages_g100d.c"),
        os.path.join(HERE, "i18n_g100d.c"),
        os.path.join(SRC, "plat_g100d.c"),
    ]
    objs = []
    entry_o = os.path.join(OUT_DIR, "entry.o")
    run([ARM_GCC, "-mcpu=cortex-a7", "-mthumb", "-c", asm_src, "-o", entry_o])
    objs.append(entry_o)

    for src in c_srcs:
        base = os.path.splitext(os.path.basename(src))[0]
        obj = os.path.join(OUT_DIR, f"{base}.o")
        extra = ["-O2"] if base in ("gfx", "can") else []
        run([ARM_GCC] + cflags + extra + ["-c", src, "-o", obj])
        objs.append(obj)

    elf = os.path.join(OUT_DIR, "g100dldr_v9.elf")
    ld  = os.path.join(SRC, "g100d_v9.ld")
    run([ARM_GCC, "-mcpu=cortex-a7", "-mthumb", "-nostdlib", "-Wl,--gc-sections",
         "-T", ld, "-o", elf] + objs + ["-lgcc"])

    bin_path = os.path.join(OUT_DIR, "G100DLDR.BIN")
    candidate = bin_path + ".tmp"
    run([ARM_OBJCOPY, "-O", "binary", elf, candidate])

    print(run([ARM_SIZE, elf]).strip())
    sz = os.path.getsize(candidate)
    print(f"G100DLDR.BIN size: {sz:,} bytes ({sz/1024:.1f} KiB)")

    # Verify all 6 trampoline addresses + section bounds
    nm_out = run([ARM_NM, "-n", elf])
    syms = {}
    for line in nm_out.splitlines():
        parts = line.split()
        if len(parts) >= 3:
            syms[parts[2]] = int(parts[0], 16)

    for name, want in EXPECTED_TRAMPS.items():
        got = syms.get(name, 0) & ~1
        status = "OK" if got == want else f"MISMATCH (got 0x{got:08X})"
        print(f"  {name:22s} = 0x{got:08X}  [{status}]")
        if got != want:
            sys.exit(2)

    img_end = syms.get("__img_end", 0)
    bss_start = syms.get("__bss_start", 0)
    bss_end = syms.get("__bss_end", 0)
    far_start = syms.get("__far_start", 0)
    far_end = syms.get("__far_end", 0)
    print(f"  LDR image: 0x05380000 .. 0x{img_end:08X} ({(img_end-0x05380000)/1024:.1f} KiB)")
    print(f"  LDR .bss : 0x{bss_start:08X} .. 0x{bss_end:08X} ({(bss_end-bss_start)/1024:.1f} KiB)  [limit 0x053F0000]")
    print(f"  FARPOOL  : 0x{far_start:08X} .. 0x{far_end:08X} ({(far_end-far_start)/1024:.1f} KiB)  [limit 0x05380000]")
    if syms.get("g_state") != bss_start or bss_start != 0x053E50C0:
        sys.exit("Application state address differs from the v0.908 layout.")
    sizes = run([ARM_NM, "-S", elf])
    def symbol_size(name):
        return int(re.search(r"^[\da-f]+ ([\da-f]+) . " + name + "$", sizes, re.M)[1], 16)
    if symbol_size("g_lease_pool") < 4 * symbol_size("slot0"):
        sys.exit("Not enough room for four leased film canisters")
    print("  g_state and canister pool [OK]")
    if bss_end > 0x053F0000 or far_end > 0x05380000:
        print("ERROR: Memory budget exceeded!")
        sys.exit(3)
    os.replace(candidate, bin_path)

run([sys.executable, "-B", os.path.join(HERE, "gen_zh_font.py")])
build_arm()
