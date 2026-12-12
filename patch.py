#!/usr/bin/env python3
"""CrossOver Preview 20261211 ARM64EC — build a local runtime copy only."""
import argparse
import hashlib
from pathlib import Path
import plistlib
import struct
import subprocess
import tempfile

STOCK = "391bf63aeda97627849edc9df06e53cd569180370d45985f66ceb57668e5f44d"
FIXED = "135b88020ed9e2d71a5a20827ebd21ec3dd49f5320b50ef1d17c4606d45e126f"
APP = Path("/Applications/CrossOver Preview-arm.app")
ROOT = Path("Contents/SharedSupport/CrossOver")
DLL = ROOT / "lib/wine/aarch64-windows/ntdll.dll"
# 仅支持此构建。与 FineWine 的两项保护一致，不修改进程身份或转译器。
LOOKUPS = (0xc85b4, 0xcd074, 0xcd5e4, 0xcd66c, 0xcd7f8,
           0xcda54, 0xcdddc, 0xce3fc, 0xce664)
WALK, EXIT, PAD = 0xce698, 0xce734, 0x101dc0


def digest(data):
    return hashlib.sha256(data).hexdigest()


def word(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def displacement(src, dst, bits):
    delta, remainder = divmod(dst - src, 4)
    if remainder or not -(1 << (bits - 1)) <= delta < (1 << (bits - 1)):
        raise ValueError("Invalid ARM64 branch")
    return delta % (1 << bits)


def transform(original):
    if digest(original) != STOCK:
        raise ValueError("Unknown or already modified DLL")
    out = bytearray(original)
    for pos in LOOKUPS:
        ins = word(original, pos)
        if ins & 0xfffffc00 != 0xd352fc00:
            raise ValueError("Unexpected EC bitmap lookup")
        # 保留地址位 18..46，避免访问位图范围之外的内存。
        struct.pack_into("<I", out, pos, 0xd352b800 | (ins & 1023))
    moved = word(original, WALK)
    if (moved != 0xf9428be1 or word(original, EXIT) != 0x2a1303e0
            or original[PAD:PAD+12] != b"\xcc" * 12):
        raise ValueError("Unexpected stack walk layout")
    # 查询失败时返回已记录的帧数；否则执行原加载指令并继续。
    struct.pack_into("<I", out, WALK, 0x14000000 | displacement(WALK, PAD, 26))
    struct.pack_into("<III", out, PAD,
                     0xb4000000 | (displacement(PAD, EXIT, 19) << 5),
                     moved, 0x14000000 | displacement(PAD+8, WALK+4, 26))
    if digest(out) != FIXED:
        raise ValueError("Unexpected output hash")
    return bytes(out)


def build(app, destination):
    app = app.resolve(strict=True)
    meta = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    if (meta["CFBundleShortVersionString"], meta["CFBundleVersion"]) != ("20261211", "27.0.0.41428"):
        raise ValueError("Requires ARM Preview 20261211 build 27.0.0.41428")
    data = transform((app / DLL).read_bytes())
    if destination is None:
        print("Dry run OK", digest(data))
        return
    dest = destination.absolute()
    if dest.exists() or dest.is_symlink() or app in dest.resolve().parents:
        raise ValueError("Choose a new path outside the source application")
    # APFS 写时复制。仅复制运行时目录，不生成修改过的签名应用包。
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        runtime = Path(tmp) / "runtime"
        subprocess.run(["/bin/cp", "-cR", str(app / ROOT), str(runtime)], check=True)
        target = runtime / DLL.relative_to(ROOT)
        if target.resolve() != runtime.resolve() / DLL.relative_to(ROOT):
            raise ValueError("Unexpected DLL path")
        if digest(target.read_bytes()) != STOCK:
            raise ValueError("Input changed during copy")
        replacement = Path(tmp) / "fixed.dll"
        replacement.write_bytes(data)
        replacement.replace(target)
        if digest(target.read_bytes()) != FIXED or digest((app / DLL).read_bytes()) != STOCK:
            raise ValueError("Verification failed")
        runtime.rename(dest)
    print("Built", dest, FIXED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=APP)
    parser.add_argument("--out", type=Path, help="New runtime directory (default: dry run)")
    args = parser.parse_args()
    try:
        build(args.app, args.out)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
