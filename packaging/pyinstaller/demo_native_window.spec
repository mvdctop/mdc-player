from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules


ROOT = Path(SPECPATH).parent.parent
SRC = ROOT / "src"
ASSET_DATAS = [
    (str(SRC / "mdc_player" / "controls.js"), "mdc_player"),
    (str(SRC / "mdc_player" / "controls.css"), "mdc_player"),
]


analysis = Analysis(
    [str(ROOT / "examples" / "demo_native_window.py")],
    pathex=[str(SRC), str(ROOT / "examples")],
    binaries=[],
    datas=ASSET_DATAS,
    hiddenimports=collect_submodules("nicegui"),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "examples",
        "examples.*",
        "tests",
        "tests.*",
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
    name="mdc-player-native",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)
