from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules


ROOT = Path(SPECPATH).parent.parent
SRC = ROOT / "src"
ASSET_DATAS = [(str(SRC / "mdc_player" / "frontend"), "mdc_player/frontend")]


analysis = Analysis(
    [str(ROOT / "examples" / "demo_web.py")],
    pathex=[str(SRC), str(ROOT / "examples")],
    binaries=[],
    datas=ASSET_DATAS,
    hiddenimports=collect_submodules("uvicorn"),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "examples",
        "examples.*",
        "tests",
        "tests.*",
        "pywebview",
        "webview",
    ],
    noarchive=False,
)

pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="mdc-player-web",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)
