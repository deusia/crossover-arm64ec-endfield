#!/bin/zsh
set -eu
cd "${0:A:h}"
export CX_BOTTLE_PATH="$PWD/bottles"
b="$CX_BOTTLE_PATH/EndfieldTest"
r="$PWD/Runtime"
unset CX_ROOT WINEPREFIX CX_BOTTLE
fail() { print -u2 -- "$1"; exit 1; }
[[ -x "$r/bin/wine" && -f "$b/drive_c/Program Files/Hypergryph Launcher/Launcher.exe" ]] || fail '找不到运行时或鹰角启动器副本'
grep -Eq '^"WineArch" *= *"arm64"' "$b/cxbottle.conf" || fail '需要 ARM64 容器'
grep -Eq '^"CX_X86_EMULATOR" *= *"crossarch"' "$b/cxbottle.conf" || fail '该容器没有选用 CrossArchitecture'
hash=$(shasum -a 256 "$r/lib/wine/aarch64-windows/ntdll.dll")
[[ "${hash%% *}" == 135b88020ed9e2d71a5a20827ebd21ec3dd49f5320b50ef1d17c4606d45e126f ]] || fail '测试 DLL 校验失败'
print '启动终末地测试副本。请在鹰角启动器中点开始游戏，观察能否越过 Logo。'
exec "$r/bin/wine" --bottle EndfieldTest --wait-children --cx-app 'C:\Program Files\Hypergryph Launcher\Launcher.exe'
