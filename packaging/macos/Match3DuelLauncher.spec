# -*- mode: python ; coding: utf-8 -*-
"""Native macOS app bundle. The game payload is assembled by build_macos.sh."""
import os
import platform
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).resolve().parents[1]
arch = platform.machine()
icon = os.environ.get("MATCH3_GAME_ICON") or None

a = Analysis(
    [str(ROOT / "packaging" / "macos" / "launcher_entry.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / "launcher" / "ui"), "launcher/ui")] + collect_data_files("certifi"),
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=[], noarchive=False, optimize=0,
)

pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name="Match3DuelLauncher", debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    disable_windowed_traceback=False, argv_emulation=False,
    target_arch=arch, codesign_identity=None, entitlements_file=None,
)
coll = COLLECT(
    exe, a.binaries, a.datas, strip=False, upx=False,
    upx_exclude=[], name="Match3DuelLauncher",
)
app = BUNDLE(
    coll,
    name="Match3DuelLauncher.app",
    icon=icon,
    bundle_identifier="com.match3duel.launcher",
    info_plist={
        "CFBundleDisplayName": "Match-3 Duel",
        "CFBundleShortVersionString": "1.0.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "14.0",
        "NSMicrophoneUsageDescription": "Lumi uses the microphone for voice conversations within the game.",
        "NSHighResolutionCapable": True,
    },
)
