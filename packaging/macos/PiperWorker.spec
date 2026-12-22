# -*- mode: python ; coding: utf-8 -*-
import platform
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).resolve().parents[1]
datas, binaries, hiddenimports = [], [], []
for module in ("piper_tts", "onnxruntime"):
    d, b, h = collect_all(module)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    [str(ROOT / "ai-backend" / "services" / "piper_worker.py")],
    pathex=[str(ROOT / "ai-backend")],
    binaries=binaries, datas=datas, hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=["pytest", "torch", "tensorflow"],
    noarchive=False, optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name="PiperWorker", debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=True,
    disable_windowed_traceback=False, argv_emulation=False,
    target_arch=platform.machine(), codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe, a.binaries, a.datas, strip=False, upx=False,
    upx_exclude=[], name="PiperWorker",
)
