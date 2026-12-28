# MDCPlayer 多媒体根目录支持

## 目标

MDCPlayer 支持通过根目录列表为同一个播放器实例授权多个媒体库。本文记录当前接口和验收规则。

用法：

```python
MDCPlayer(roots=["D:/Movies", "E:/TV", "F:/Anime"])
```

## API 要求

构造函数签名如下。

```python
MDCPlayer(
    *,
    roots: Sequence[str | Path] | None = None,
    ffmpeg=None,
    ffprobe=None,
    translate=None,
    language="en",
    subtitle_font_scale=100,
    on_subtitle_font_scale=None,
    on_fullscreen=None,
    allow_remote=None,
)
```

### 参数规则

- 内部统一使用 `self.roots: tuple[Path, ...]`。
- `roots` 是唯一的媒体根目录参数，省略时只信任宿主直接指定的视频和字幕文件，不授权父目录。相对路径从工作目录解析；本地 `.strm` 目标需要显式根目录。以下目录匹配规则适用于显式配置的 `roots`。
- `ffmpeg` 和 `ffprobe` 省略时自动探测。未安装工具时仍可直放浏览器支持的视频。
- `roots` 需要支持 `str` 和 `pathlib.Path`。
- 每个目录都应执行 `Path.resolve()`。
- 根目录需要去重，但保留调用方传入的顺序。
- 传入空列表时抛出 `ValueError`。
- 不要静默把空列表替换成当前工作目录。

## 路径匹配规则

以下公开辅助方法按根目录顺序查找现有文件。

```python
def find_matching_root(self, path: str | Path) -> Path | None:
    ...

def is_path_allowed(self, path: str | Path) -> bool:
    ...

def to_relative_media_path(self, path: str | Path) -> tuple[Path, Path]:
    ...
```

实现要求：

- 对待访问文件和所有 root 使用 `Path.resolve()` 后再比较。
- 必须使用 `Path.relative_to()` 或等价的路径组件比较。
- 不要使用字符串 `startswith()` 判断路径是否属于 root。
- 文件位于任意 root 下都应该允许访问。
- 多个 root 都能匹配时，使用 `roots` 中较早出现的 root。
- 返回文件相对于匹配 root 的路径时，必须使用匹配到的 root，不能固定使用第一个 root。
- 仅拒绝最终目标越界的 `..` 路径。
- 必须防止 symlink / junction 解析到 root 外后绕过检查。
- 兼容 Windows、Linux 和 macOS 路径分隔符与大小写规则。

基本逻辑可以参考：

```python
def find_matching_root(self, path):
    resolved_path = Path(path).resolve()
    for root in self.roots:
        try:
            resolved_path.relative_to(root)
        except ValueError:
            continue
        return root
    return None
```

## 媒体和字幕读取

所有 MDCPlayer 读取的本地资源都要使用多 root 逻辑，包括：

- 视频文件；
- 音频文件；
- 外挂字幕；
- PGS 字幕；
- 需要访问的媒体辅助文件。

视频与字幕可以位于不同 root，只要两者分别属于 `roots` 列表即可。例如：

```text
D:/Movies/title/movie.mkv
E:/Subtitles/title/movie.zh.srt
```

以上两个文件都属于允许列表时应能正常播放和加载字幕。

不要因为字幕不在视频所在的 root 就拒绝字幕；字幕应独立匹配 root。

## `.strm`、远程 URL 和 fallback

保持现有 `.strm` 行为：

- `.strm` 内容为 HTTP/HTTPS/RTSP URL 时，继续走远程播放逻辑；
- `.strm` 内容为本地路径时，用 `roots` 列表校验；
- 本地 `.strm` 指向 root 外的文件时，拒绝访问并返回明确错误；
- 不要把 URL 当成本地路径调用 `Path.resolve()` 后误判；
- 不要为了支持多 root 而改变 HTTP、HTTPS、RTSP 的播放协议行为。

## Windows 路径预检

在访问文件系统前检查输入的盘符或 UNC 共享名。拒绝未授权的盘符、服务器/共享组合以及盘符相对路径，包括本地指针中的目标。预检不能替代后续对规范路径的根目录校验；不要把不可信的网络路径配置成根目录。

## 安全要求

- 读盘前校验当前根目录、规范路径和打开时记录的文件身份。直传和本地 FFmpeg 读取复用已校验的文件描述符，而不是重新按路径打开。文件被替换或缩短时需要重新打开；符合身份校验的下载器改名除外。
- 文件身份不是内容完整性验证：它不能阻止其他进程原地编辑同一文件。不要把非信任账户可写的目录当成隔离边界，也不要在多个信任级别之间共享可写媒体目录。
- 本地 FFmpeg/ffprobe 需要支持 `fd` 协议（用 `ffmpeg -protocols`、`ffprobe -protocols` 检查）。不支持时本地 FFmpeg 操作失败，不退回到按路径读取；兼容的文件仍可由浏览器直放。
- 宿主应只授权必要目录。显式传入磁盘根目录（如 `C:/` 或 `/`）将授权整个目录树。
- 错误信息可以用于诊断，但不要暴露不必要的完整敏感路径。
- 保持现有签名会话、路径校验、媒体路由和字幕路由的安全行为。

## 上层接口要求

- `MDCPlayer.open(source, ...)` 的调用方式保持不变。
- `title`、`subtitles`、`previous`、`following`、国际化 `translate`、字幕字号和全屏回调保持不变。
- MDC 上层只需要把媒体根目录列表传给构造函数，不需要修改媒体详情、NFO、封面、演员、标签等业务。
- MDCPlayer 仍然只负责播放相关文件访问，不负责媒体详情读取。
- 宿主只需要把媒体根目录列表传给构造函数。

## 测试要求

新增或调整测试，至少覆盖：

1. 单目录的 `roots` API；
2. `roots` 多目录；
3. 文件位于第一个 root；
4. 文件位于第二个 root；
5. 视频和字幕位于不同 root；
6. root 外文件被拒绝；
7. `..` 解析后仍在授权范围内时允许，越界时拒绝；
8. symlink / junction 指向 root 外被拒绝；
9. Windows 风格路径；
10. HTTP、HTTPS、RTSP `.strm`；
11. 本地 `.strm` 指向不同 root；
12. 多 root 重叠时按列表顺序匹配；
13. 省略 `roots` 时的可信单文件模式及显式传入空列表时的报错；
14. 媒体和字幕分别匹配不同 root 后可正常打开。

测试不得依赖真实影片、真实字幕或外部网络；使用临时目录和最小虚拟文件。

## 文档和交付

请同步更新 README / HANDOFF 文档，说明：

- `roots` 是唯一公开根目录参数；
- root 列表的匹配顺序；
- 路径会先 resolve 后校验；
- 视频与字幕可以分布在不同 root；
- `.strm` 远程 URL 与本地路径的行为；
- root 外文件会被拒绝。

完成后请报告：

- 修改了哪些文件；
- `MDCPlayer` 的 API 变化；
- 是否需要修改 NiceGUI/MDC 上层；
- 运行的测试命令及结果；
- `python -m py_compile` 或等效检查结果；
- `git diff --check` 结果。

不要修改 MDC 的媒体详情业务，不要修改 Qt，不要通过 `sys.path.append()` 引入 MDC。

## 运行时授权与资源限制

相对路径按根目录顺序查找首个匹配文件。含 `..` 的路径仅在解析后仍属于授权目录时有效。每个 `.strm` 最多 64 KiB，最多串联 8 个文件，拒绝循环引用。网络共享建议用 `await player.set_roots(paths)`，直接给 `player.roots` 赋值会同步校验目录。视频或任一指针文件失去授权时关闭播放。失去授权的字幕会被移除，重新授权后需重新打开视频才能加载。

`MDCPlayer(allow_remote=check)` 接受同步或异步函数，参数是初始 HTTP(S) 或 RTSP 地址，包括从指针文件解析出的地址。只有返回 `True` 才放行。省略回调时默认拒绝远程播放。即使由浏览器直放，工具可用时服务端也会探测媒体。重定向和嵌套资源仍需宿主单独限制出站访问。HTTP(S) 探测结果缓存 60 秒，RTSP 不跨会话缓存。

通过 `from mdc_player import set_remux_limit` 导入后，调用 `set_remux_limit(4)` 将整个进程的并发重封装数限制在 4 个。超额请求返回 HTTP 503，已有流继续播放。`set_remux_limit(None)` 恢复默认的不限并发。探测、截图和字幕提取不计入此限制。
