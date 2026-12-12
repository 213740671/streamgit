# streamgit 打包说明

> 修改声明：streamgit 贡献者已修改本文档，更新项目名称、构建产物及运行路径。本文档基于 [StreamCap](https://github.com/ihmily/StreamCap) 的打包说明，保留上游来源，沿用 [Apache-2.0](../LICENSE)。

本文档说明如何使用 PyInstaller 打包 streamgit 桌面应用，以及如何准备可选的内置 FFmpeg / Node.js。初始开发版本为 `0.1.0`；本次初始化不发布预构建程序。

## 环境要求

- 使用目标平台本机打包：
  - macOS 包必须在 macOS 上打。
  - Windows 包必须在 Windows 上打。
- PyInstaller 不支持用 macOS 直接交叉打 Windows 包，反过来也一样。
- 使用 Python **3.11** 或更高版本安装项目依赖，确保当前 Python 环境可以正常运行 streamgit。
- Flet 客户端缓存按平台和版本隔离；升级框架后会下载匹配的客户端，不复用旧版协议的缓存。打包运行优先使用包内的匹配客户端，不沿用外部 `FLET_VIEW_PATH` 指向的旧客户端。

## 一键打包

在项目根目录执行：

```bash
python scripts/build.py
```

脚本会自动：

- 准备 Flet desktop 运行资源。
- 打包 `config`、`locales`、`assets`。
- 打包 `streamget` 的数据文件和 Web 运行资源，供桌面内的视频 API 及可选 Web 模式使用。
- 如果存在内置 FFmpeg / Node.js，则一起打包。
- macOS 下隐藏外层 PyInstaller Dock 图标，只显示窗口进程的 streamgit 图标。

macOS 打包完成后产物为：

```text
dist/streamgit.app
```

运行：

```bash
open dist/streamgit.app
```

Windows 打包完成后产物为：

```text
dist/streamgit/
├─ streamgit.exe
└─ _internal/
   ├─ assets/
   ├─ config/
   ├─ locales/
   └─ ...
```

Windows 使用 PyInstaller one-dir 结构：`dist/streamgit/streamgit.exe` 是用户入口，运行依赖、资源文件和 DLL 放在同一目录的 `_internal` 中。分发或移动时应保留完整的 `streamgit` 目录。

已在 [R01 双平台打包验收](https://github.com/213740671/streamgit/actions/runs/49003791916) 生成 `streamgit-windows`、`streamgit-macos` 产物；两平台均实际打开主页并执行包内 FFmpeg，原生截图分别保存为 `r01-packaged-windows-startup`、`r01-packaged-macos-startup`。可在该 Actions 页面下载；构建产物按 GitHub 保留期保存，不是正式 Release。Windows 解压后保留完整目录；macOS 下载包内包含 DMG。

将来若发布正式版本，目标页面为 [streamgit Releases](https://github.com/213740671/streamgit/releases)；当前请按本文档本地构建。

## macOS 架构

默认按当前 Python 环境和系统架构打包。Apple Silicon 机器通常会打出 arm64 包。

可显式指定：

```bash
python scripts/build.py --target-arch arm64
```

不建议随意使用 `universal2`。如果 Python 或第三方 `.so` 依赖不是 universal2，PyInstaller 会报 `is not a fat binary`。

## 内置 FFmpeg

如果希望打包时携带 FFmpeg，先执行：

```bash
python scripts/download_ffmpeg.py
```

下载当前平台。下载两个平台：

```bash
python scripts/download_ffmpeg.py --platform all
```

文件会保存到：

```text
vendor/ffmpeg/macos/ffmpeg
vendor/ffmpeg/windows/ffmpeg.exe
```

macOS 使用 Evermeet 提供的版本化 FFmpeg 9.1 x86_64 压缩包，避免已失效的动态发行下载地址；Apple Silicon 运行该二进制需要 Rosetta 2。Windows 使用 Gyan 官方 GitHub Release 的 FFmpeg 9.1 essentials 构建，与录制验收版本一致，避免动态下载入口的间歇性 503。脚本只提取 `ffmpeg` / `ffmpeg.exe`，不会保留 `ffplay`、`ffprobe`；自定义原生 arm64/universal macOS 二进制不强制使用 Rosetta。

打包时 `scripts/build.py` 会自动检测这些文件；存在则打进包里。若不想打包 FFmpeg：

```bash
python scripts/build.py --no-bundle-ffmpeg
```

运行时逻辑：

- 如果系统 `PATH` 中已经有 `ffmpeg`，不会复制内置版本。
- 如果系统没有 `ffmpeg`，且包内带了 FFmpeg，则复制到用户数据目录。

目标位置：

```text
macOS:   ~/Library/Application Support/streamgit/ffmpeg/ffmpeg
Windows: %APPDATA%\streamgit\ffmpeg\ffmpeg.exe
```

## 内置 Node.js

如果希望打包时携带 Node.js，先执行：

```bash
python scripts/download_nodejs.py
```

下载当前平台。下载两个平台：

```bash
python scripts/download_nodejs.py --platform all
```

指定版本：

```bash
python scripts/download_nodejs.py --version 22.12.0
```

文件会保存到：

```text
vendor/node/macos/node
vendor/node/windows/node.exe
```

脚本只提取 `node` / `node.exe`，不会保留 `npm`、`npx`、headers 或 docs。

打包时 `scripts/build.py` 会自动检测这些文件；存在则打进包里。若不想打包 Node.js：

```bash
python scripts/build.py --no-bundle-node
```

运行时逻辑：

- 如果系统 `PATH` 中已经有 `node`，不会复制内置版本。
- 如果系统没有 `node`，且包内带了 Node.js，则复制到用户数据目录。

目标位置：

```text
macOS:   ~/Library/Application Support/streamgit/node/node
Windows: %APPDATA%\streamgit\node\node.exe
```

## macOS Flet 说明

streamgit 使用 Flet 桌面模式。macOS 下 Flet 会使用 `Flet.app` 作为真正的窗口进程。

本项目打包后做了以下处理：

- 外层 `streamgit.app` 作为后台 agent，不显示 Dock 图标。
- Flet 官方缓存不会被直接修改。
- 首次运行时会创建 streamgit 专属 Flet 副本：

```text
~/Library/Application Support/streamgit/flet_client/flet-desktop-full-<版本>-<归档指纹>/streamgit Flet.app
```

- 专属 Flet 副本会使用 streamgit 的应用图标。客户端归档变化后使用独立缓存目录，不复用旧客户端副本。

因此正常情况下 Dock 只显示窗口进程的一个应用图标。

如果升级 Flet 或图标后 macOS 仍显示旧图标，可以删除专属 Flet 缓存并重启 Dock：

```bash
rm -rf "$HOME/Library/Application Support/streamgit/flet_client"
killall Dock
open dist/streamgit.app
```

## 用户数据目录

打包运行时，配置、日志、FFmpeg、Node.js 等可变数据不会写入应用包或安装目录。

位置：

```text
macOS:   ~/Library/Application Support/streamgit
Windows: %APPDATA%\streamgit
```

Windows 默认录制保存目录为 `streamgit.exe` 同级目录下的 `downloads`，避免大文件写入 C 盘用户数据目录。用户在设置页手动选择保存目录后，以用户设置为准。

源码运行时仍使用项目目录，方便开发调试。

## 常用命令

准备可选内置依赖：

```bash
python scripts/download_ffmpeg.py --platform all
python scripts/download_nodejs.py --platform all
```

打包：

```bash
python scripts/build.py
```

强制重新下载 Flet desktop 资源：

```bash
python scripts/build.py --refresh-flet
```

只打包应用，不内置 FFmpeg / Node.js：

```bash
python scripts/build.py --no-bundle-ffmpeg --no-bundle-node
```
