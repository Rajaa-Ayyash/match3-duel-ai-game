"""macOS entry point; --verify-package is a non-GUI release diagnostic."""
import json
import sys
from pathlib import Path


def verify_package():
    from launcher.config import (
        ROOT_DIR, GAME_EXECUTABLE, MODELFILE, IS_MACOS, IS_PACKAGED
    )
    from launcher.gui import UI_DIR
    from launcher.backend_manager import get_packaged_backend_path
    from launcher.game_manager import get_game_executable
    from launcher.voice_manager import get_piper_worker_path

    if not IS_MACOS or not IS_PACKAGED:
        raise RuntimeError("Expected a frozen macOS application.")
    files = [
        UI_DIR / "index.html",
        UI_DIR / "app.js",
        MODELFILE,
        get_packaged_backend_path(),
        get_game_executable(GAME_EXECUTABLE),
        get_piper_worker_path(),
        ROOT_DIR / "runtime" / "whisper" / "whisper-cli",
    ]
    missing = [str(p) for p in files if not Path(p).is_file()]
    if sys.stdout is not None:
        print(json.dumps({
            "root": str(ROOT_DIR), "files": [str(p) for p in files],
            "missing": missing
        }, indent=2))
    if missing:
        if sys.stderr is not None:
            print("Missing package files: " + ", ".join(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify-package"]:
        raise SystemExit(verify_package())

    from launcher.gui import main
    raise SystemExit(main())
