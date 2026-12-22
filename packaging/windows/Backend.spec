# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules


ROOT_DIR = Path(SPECPATH).resolve().parents[1]

BACKEND_DIR = ROOT_DIR / "ai-backend"


datas = [
    (
        str(BACKEND_DIR / "knowledge"),
        "knowledge"
    ),
    (
        str(BACKEND_DIR / "prompts"),
        "prompts"
    )
]


hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("routes")
    + collect_submodules("models")
)


a = Analysis(
    [str(BACKEND_DIR / "backend_entry.py")],
    pathex=[str(BACKEND_DIR)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "piper_tts",
        "onnxruntime",
        "torch",
        "tensorflow"
    ],
    noarchive=False,
    optimize=0,
)


pyz = PYZ(a.pure)


exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)


coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Backend",
)