# CrossOver ARM64EC · 终末地启动测试

实验性本地构建工具，针对 **macOS CrossOver Preview ARM 20261211 (27.0.0.41428)**。只处理指定 Wine 文件。首次运行能否越过鹰角 Logo 仍需实机验证。独立项目，与游戏厂商、CodeWeavers 和 FineWine 无隶属关系。

## 改动范围

依据 [FineWine 的故障分析](https://github.com/stoicswe/Endfield_FineWine/blob/main/docs/project-information/17-arm-logo-freeze.md)、[原始修复](https://github.com/stoicswe/Endfield_FineWine/commit/6b0f50f04ab8c5402bb8347194f71a7a00470868) 和 [ArmNtdllFix](https://github.com/stoicswe/Endfield_FineWine/blob/f054317de6d9975a9fe243c30caa396665ae9cda/patcher-app/Sources/FineWinePatcher/ArmNtdllFix.swift) 的设计重新定位 12 月构建。感谢 stoicswe 和 FineWine 贡献者。

- 在 ARM64EC 回溯中找不到函数展开信息时，返回已收集的栈帧。
- 将九个位图索引限制到低 47 位地址对应的范围。与 FineWine 的二进制方案一致，高位会被截断，和源码遇到越界直接返回 false 的语义有区别。
- 保留原 CrossArchitecture、DXMT、D3DMetal 和进程架构标识。工具不改游戏、驱动或反作弊组件，也不提供授权文件。运行时副本只供本地试验。

## 使用

需要 Apple Silicon、Python 3.9+、支持克隆的本机 APFS 卷、合法安装的对应 ARM Preview，以及已设置 CrossArchitecture 的国服 ARM64 容器。关闭游戏和鹰角启动器，确认容器已停止。以下命令在项目目录执行，默认应用路径是 `/Applications/CrossOver Preview-arm.app`。自定义路径可用 `--app` 参数，测试使用 `CX_APP` 环境变量。

```sh
python3 -B patch.py
python3 -B -m unittest -v
```

第一条命令仅在内存中验证，第二条执行测试。没有本机安装时，涉及真实 DLL 的测试会跳过。验证通过后执行以下命令。请确保目标目录尚不存在，并根据实际容器名调整最后的源路径。

```sh
(
  set -eu
  dest="$HOME/EndfieldTest-20261211"
  mkdir -m 700 "$dest"
  mkdir "$dest/bottles"
  python3 -B patch.py --out "$dest/Runtime"
  cp -cR "$HOME/Library/Application Support/CrossOver/Bottles/终末地" "$dest/bottles/EndfieldTest"
  cp Launch.command "$dest/"
  chmod +x "$dest/Launch.command"
  "$dest/Launch.command"
)
```

从鹰角启动器正常启动。请保持原有渲染设置，比较相同条件下能否出现登录面板。进入登录页、进入游戏世界和长时间稳定运行应分别记录。仅凭日志停在 HGCreateSwapchain 或 UnloadTime 无法确诊。

副本会包含本机容器中的私有数据，游戏更新会额外占用空间。请勿上传副本、日志、凭据或应用。克隆容器仍可能通过映射盘访问宿主文件，不是安全沙箱。遇到系统拒绝启动或签名问题请停止试验。退出副本后，用原 CrossOver 和原容器即可回退。

## 校验

仅在原始哈希匹配时构建。输出目录必须全新。下列 SHA-256 指向运行时中的 `lib/wine/aarch64-windows/ntdll.dll`。

| 状态 | SHA-256 |
| --- | --- |
| 输入 | `391bf63aeda97627849edc9df06e53cd569180370d45985f66ceb57668e5f44d` |
| 输出 | `135b88020ed9e2d71a5a20827ebd21ec3dd49f5320b50ef1d17c4606d45e126f` |
