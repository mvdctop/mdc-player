# 构建与导入边界

## 正式导入入口

正式包只有 `src/mdc_player`。`examples/` 和 `tests/` 位于 `src` 之外，不会被
`setuptools` 的 package discovery 发现，也不是 `mdc_player` 的依赖。

两个示例是应用入口，而不是包的一部分：

```text
examples/demo_native_window.py ─┐
                                ├─> mdc_player
examples/demo_web.py ───────────┘
```

`mdc_player` 不会反向导入 `examples` 或 `tests`。播放器的
`controls.js` / `controls.css` 通过 `importlib.resources.files("mdc_player")`
读取，因此构建时必须把这两个文件放在最终包的 `mdc_player/` 目录中。

## 运行参数

两个示例都接受可选的媒体路径或 URL，以及界面语言选项（默认英语）：

```powershell
python examples/demo_native_window.py [movie] [--language zh-Hans]
python examples/demo_web.py [movie] [--language zh-Hans]
```

从仓库根目录运行时，默认读取 `./examples/test.mkv`（相对于当前工作目录）。独立构建不包含样片；本地文件可以在启动时指定，也可以在界面中填写。远程 URL 只能在启动时指定；示例只供本机单用户使用：浏览器输入必须先通过启动文件所在目录的范围校验，才能探测；未指定本地文件或目录不存在时使用工作目录。不要将示例暴露给其他用户，也不要把此做法复制到多用户服务；正式集成应配置固定的授权根目录并先校验路径。示例不依赖 FFmpeg 启动，但样片的 MPEG-4 Part 2 视频在浏览器不能直放时需要支持 `fd` 协议的 `ffmpeg` 和 `ffprobe`（可分别运行 `-protocols` 确认）。不要把 `examples/` 作为构建数据目录。

## PyInstaller

仓库已经提供了两个 spec 文件。它们只把指定的示例作为入口，并明确排除
`examples`、`tests`；`demo_web` 还排除 `pywebview`：

```powershell
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_native_window.spec
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_web.spec
```

不要使用下面这类命令：

```powershell
pyinstaller --add-data "examples;examples" ...
```

这会把示例目录（包括 `test.mkv`）主动复制进产物。spec 中的数据文件只包含
`src/mdc_player/controls.js` 和 `src/mdc_player/controls.css`。

## Nuitka

Nuitka 应该以示例脚本作为唯一入口，而不是扫描仓库目录：

```powershell
python -m nuitka `
  --standalone --onefile `
  --output-filename=mdc-player-native `
  --include-package-data=mdc_player `
  --nofollow-import-to=examples `
  --nofollow-import-to=tests `
  examples/demo_native_window.py

python -m nuitka `
  --standalone --onefile `
  --output-filename=mdc-player-web `
  --include-package-data=mdc_player `
  --nofollow-import-to=examples `
  --nofollow-import-to=tests `
  --nofollow-import-to=pywebview `
  --nofollow-import-to=webview `
  examples/demo_web.py
```

`--nofollow-import-to` 是防御性配置：正常导入图本来就不会走到这两个目录，
但可以避免未来某个可选模块意外导入它们。不要使用 `--include-data-dir=examples`
或 `--include-data-dir=tests`。

## 验证构建产物

构建后可以检查产物目录或 onefile 解包结果，确认没有以下路径：

```text
examples/
tests/
test.mkv
```

运行时请把媒体文件作为唯一参数传入，例如：

```powershell
dist\mdc-player-native.exe D:\Movies\demo.mkv
dist\mdc-player-web.exe D:\Movies\demo.mkv
```

从仓库根目录运行 `python tests/missing_tools_smoke.py`，可用 Chrome 验证 `examples/test.mkv` 在缺少两个工具、以及仅缺少 `ffmpeg` 时都显示播放器提示。这个测试需要 Playwright 和可用的 `ffprobe`，但不会改动系统安装或 PATH。

## 示例视频的发布范围

`examples/test.mkv` 仅供本地示例和测试使用。当前仓库没有可核验的来源链接或授权声明。公开分发源码或示例前，请核实原始来源与再分发许可，或换用授权明确的素材。不要把项目的 MIT 许可视为视频的授权说明。

当前文件的 SHA-256 为 `39e3441c586b011f204806870505a2a448115b2e554080cee37ddfb46949e47f`。wheel、sdist 和 PyInstaller 示例均不应内嵌该文件。
