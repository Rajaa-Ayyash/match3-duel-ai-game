import os
import sys
import platform
from pathlib import Path

APP_NAME = "Match3Duel"

IS_WINDOWS = platform.system() == "Windows"
IS_MACOS = platform.system() == "Darwin"

IS_PACKAGED = getattr(sys, "frozen", False)

if IS_PACKAGED:
    executable_dir = Path(sys.executable).resolve().parent

    if (
        IS_MACOS
        and executable_dir.name == "MacOS"
        and executable_dir.parent.name == "Contents"
    ):
        ROOT_DIR = (
            executable_dir.parent
            / "Resources"
            / "match3"
        )
    else:
        ROOT_DIR = executable_dir
else:
    ROOT_DIR = Path(__file__).resolve().parents[1]

if IS_WINDOWS:
    DATA_DIR = Path(
        os.getenv("LOCALAPPDATA", str(Path.home()))
    ) / APP_NAME
elif IS_MACOS:
    DATA_DIR = (
        Path.home()
        / "Library"
        / "Application Support"
        / APP_NAME
    )
else:
    DATA_DIR = Path.home() / ".local" / "share" / APP_NAME

RUNTIME_DIR = DATA_DIR / "runtime"
MODELS_DIR = DATA_DIR / "models"
LOGS_DIR = DATA_DIR / "logs"

BACKEND_DIR = ROOT_DIR / "ai-backend"
MODELFILE = BACKEND_DIR / "Modelfile"

OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11434
OLLAMA_URL = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}"

BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
BACKEND_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}"

HEALTH_URL = f"{BACKEND_URL}/api/v1/health"

BASE_MODEL = "qwen2.5:3b"
CUSTOM_MODEL = "match3-assistant"

SERVICE_TIMEOUT = 120
MODEL_TIMEOUT = 300
DOWNLOAD_TIMEOUT = 3600

GAME_DIR = ROOT_DIR / "game"

GAME_EXECUTABLE = (
    GAME_DIR / "Match3Duel.exe"
    if IS_WINDOWS
    else GAME_DIR / "Match3Duel.app"
)


def initialize_directories():
    for directory in (
        DATA_DIR,
        RUNTIME_DIR,
        MODELS_DIR,
        LOGS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)