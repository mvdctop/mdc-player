"""Discover FFmpeg tools and open verified local inputs for playback."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
from contextlib import nullcontext
from contextvars import ContextVar
from pathlib import Path

# The caller captures identities during authorization. Worker threads inherit
# this context, including helpers that call FFmpeg more than once.
expected_files = ContextVar("mdc_expected_files", default=None)


def _windows_winget_dirs() -> tuple[Path, ...]:
    local_app_data = os.getenv("LOCALAPPDATA")
    if not local_app_data:
        return ()
    packages = Path(local_app_data) / "Microsoft" / "WinGet" / "Packages"
    try:
        if not packages.is_dir():
            return ()
        return tuple(
            path / "bin"
            for package in packages.glob("Gyan.FFmpeg*")
            for path in package.glob("ffmpeg-*")
            if (path / "bin").is_dir()
        )
    except OSError:
        # Optional discovery must not break native playback on restricted accounts.
        return ()


def find_tool(name: str) -> str | None:
    """Return an executable path from PATH or a standard Windows winget install."""
    override = os.getenv(f"MDC_{name.upper()}")
    if override and Path(override).is_file():
        return override
    found = shutil.which(name)
    if found:
        return found
    executable = f"{name}.exe" if os.name == "nt" else name
    for directory in _windows_winget_dirs():
        candidate = directory / executable
        if candidate.is_file():
            return str(candidate)
    return None


def find_ffmpeg_tools() -> tuple[str, str]:
    """Find both ffmpeg and ffprobe, raising an actionable error if either is absent."""
    ffmpeg = find_tool("ffmpeg")
    ffprobe = find_tool("ffprobe")
    missing = [name for name, path in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe)) if path is None]
    if missing:
        raise RuntimeError(
            "Missing "
            + ", ".join(missing)
            + ". Install FFmpeg 9.1 or newer and restart the shell, "
            "or set MDC_FFMPEG and MDC_FFPROBE to the executable paths."
        )
    return ffmpeg, ffprobe


def identity(info):
    return info.st_dev, info.st_ino


def checked_stat(path):
    if path.resolve(strict=True) != path:
        raise OSError("Media path changed")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise OSError("Expected a regular media file")
    return info


def same_file(info, expected):
    return (stat.S_ISREG(info.st_mode) and info.st_ino != 0 and identity(info) == expected[0]
            and info.st_size >= expected[1])


def _read_fd(path):
    if os.name == "nt":
        # Permit a downloader to rename the file while its verified handle is
        # in use. The handle still refers to the same file after the rename.
        import ctypes
        import msvcrt
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                           wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
        create.restype = wintypes.HANDLE
        # GENERIC_READ, share READ|WRITE|DELETE, OPEN_EXISTING, OPEN_REPARSE_POINT.
        handle = create(str(path), 0x80000000, 7, None, 3, 0x00200000, None)
        if handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
            kernel.CloseHandle(handle)
            raise
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    return os.open(path, flags)


def open_verified(path, expected=None):
    path = Path(path).absolute()
    if expected is None:
        expected = (expected_files.get() or {}).get(path)
    try:
        before = checked_stat(path)
        if expected is None:
            expected = identity(before), before.st_size
        if not same_file(before, expected):
            raise OSError("Media file changed")
        # A regular file can be replaced while opening it. NONBLOCK avoids
        # waiting on a substituted FIFO; the descriptor is checked before use.
        fd = _read_fd(path)
        try:
            opened = os.fstat(fd)
            after = checked_stat(path)
            if not (same_file(opened, expected) and same_file(after, expected)):
                raise OSError("Media file changed")
            return os.fdopen(fd, "rb", buffering=0), opened
        except BaseException:
            os.close(fd)
            raise
    except (RuntimeError, ValueError) as exc:
        raise OSError("Invalid media path") from exc


def prepare_media(command):
    """Pair a local FFmpeg command with a checked seekable input descriptor."""
    # Fail closed when there is no seekable fd: implementation in FFmpeg.
    # Passing the path instead would open a different, unverified input.
    try:
        i = command.index("-protocol_whitelist") + 1
        j = command.index("-i", i) + 1
    except (ValueError, AttributeError):
        return command, None
    if command[i] not in {"file", "file,subfile"}:
        return command, None
    bounded = command[i] == "file,subfile"
    path = command[j].removeprefix("subfile:") if bounded else command[j]
    file, _ = open_verified(path)
    args = list(command)
    args[i] = "fd,subfile" if bounded else "fd"
    args[j] = "subfile:fd:" if bounded else "fd:"
    return args, file


def spawn_media(command, *, prepared=None, **kwargs):
    args, file = prepare_media(command) if prepared is None else prepared
    with file if file is not None else nullcontext():
        return subprocess.Popen(args, stdin=file if file is not None else subprocess.DEVNULL, **kwargs)
