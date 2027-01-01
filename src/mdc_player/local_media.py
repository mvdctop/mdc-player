import os
from pathlib import Path, PureWindowsPath

from .tools import checked_stat, same_file


def _allowed(policy, path):
    try:
        return policy is not None and policy(path) is True
    except Exception:
        return False


def _resolve_file(policy, source, suffixes):
    path = Path(source)
    if isinstance(path, PureWindowsPath):
        if (path.anchor and not path.is_absolute()) or path.drive.startswith(("\\\\.\\", "\\\\?\\")):
            raise ValueError("Invalid Windows path")
        if ":" in str(path)[len(path.drive):]:
            raise ValueError("Invalid Windows stream")
    logical = Path(os.path.normpath(path.absolute()))
    if not _allowed(policy, logical):
        raise ValueError("Local media denied")
    try:
        path = logical.resolve(strict=True)
        supported = path.suffix.lower() in suffixes or "".join(path.suffixes[-2:]).lower() in suffixes
        if supported and _allowed(policy, path) and path.is_file():
            return path
    except (OSError, RuntimeError, ValueError) as error:
        raise ValueError("Unable to resolve local file") from error
    raise ValueError("Expected an authorized media file")


def _verify(policy, identities):
    for path, expected in identities.items():
        if not _allowed(policy, path) or not same_file(checked_stat(path), expected):
            raise ValueError("Media authorization or identity changed")
