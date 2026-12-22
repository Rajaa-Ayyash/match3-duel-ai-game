
import subprocess
from pathlib import Path

from launcher.config import (
    ROOT_DIR,
    RUNTIME_DIR,
    MODELS_DIR,
    IS_WINDOWS,
    IS_PACKAGED,
)


def get_piper_package_dir():

    if IS_PACKAGED:
        return ROOT_DIR / "runtime" / "piper"

    platform_dir = (
        "windows"
        if IS_WINDOWS
        else "macos"
    )

    return (
        ROOT_DIR
        / "packaging"
        / platform_dir
        / "dist"
        / "PiperWorker"
    )


def get_piper_worker_path():

    executable = (
        "PiperWorker.exe"
        if IS_WINDOWS
        else "PiperWorker"
    )

    return get_piper_package_dir() / executable


def is_piper_runtime_ready():

    executable = get_piper_worker_path()

    if not executable.is_file():
        return False

    internal_dir = (
        get_piper_package_dir() / "_internal"
    )

    if not internal_dir.is_dir():
        return False

    try:

        result = subprocess.run(
            [str(executable), "--help"],
            cwd=str(get_piper_package_dir()),
            capture_output=True,
            timeout=30,
            shell=False,
            creationflags=(
                subprocess.CREATE_NO_WINDOW
                if IS_WINDOWS
                else 0
            ),
        )

        return result.returncode == 0

    except (
        OSError,
        subprocess.TimeoutExpired,
    ):
        return False


def ensure_piper_runtime(progress=print):

    progress("Checking Piper voice runtime...")

    executable = get_piper_worker_path()

    if not is_piper_runtime_ready():

        raise RuntimeError(
            "Piper voice runtime is missing or invalid. "
            f"Expected executable: {executable}"
        )

    progress("Piper voice runtime is ready.")

    return executable


def get_voice_environment():

    whisper_dir = RUNTIME_DIR / "whisper"

    whisper_executable = whisper_dir / (
        "whisper-cli.exe"
        if IS_WINDOWS
        else "whisper-cli"
    )

    return {
        "VOICE_ENABLED": "true",

        "WHISPER_EXECUTABLE": str(
            whisper_executable
        ),

        "WHISPER_MODEL_PATH": str(
            MODELS_DIR / "whisper" / "ggml-small.bin"
        ),

        "WHISPER_THREADS": "4",
        "WHISPER_TIMEOUT": "60",

        "PIPER_WORKER_EXECUTABLE": str(
            get_piper_worker_path()
        ),

        "PIPER_EN_MODEL_PATH": str(
            MODELS_DIR
            / "piper"
            / "en_US-lessac-medium.onnx"
        ),

        "PIPER_AR_MODEL_PATH": str(
            MODELS_DIR
            / "piper"
            / "ar_JO-kareem-medium.onnx"
        ),

        "PIPER_TIMEOUT": "30",

        "VOICE_MAX_AUDIO_SECONDS": "30",
        "VOICE_MAX_AUDIO_BYTES": "6291456",
        "VOICE_MAX_TEXT_LENGTH": "4000",
    }


def get_missing_voice_files():

    env = get_voice_environment()

    required_files = [
        Path(env["WHISPER_EXECUTABLE"]),
        Path(env["WHISPER_MODEL_PATH"]),
        Path(env["PIPER_WORKER_EXECUTABLE"]),
        Path(env["PIPER_EN_MODEL_PATH"]),
        Path(env["PIPER_AR_MODEL_PATH"]),
        Path(env["PIPER_EN_MODEL_PATH"] + ".json"),
        Path(env["PIPER_AR_MODEL_PATH"] + ".json"),
    ]

    return [
        path for path in required_files
        if not path.is_file()
    ]


def is_voice_ready():

    return (
        not get_missing_voice_files()
        and is_piper_runtime_ready()
    )


def ensure_voice_models(progress=print):

    from launcher.downloader import download_file

    env = get_voice_environment()

    whisper_url = (
        "https://huggingface.co/ggerganov/"
        "whisper.cpp/resolve/main/ggml-small.bin"
    )

    piper_base = (
        "https://huggingface.co/rhasspy/"
        "piper-voices/resolve/main"
    )

    models = [
        (
            whisper_url,
            env["WHISPER_MODEL_PATH"],
        ),
        (
            f"{piper_base}/en/en_US/lessac/medium/"
            "en_US-lessac-medium.onnx",
            env["PIPER_EN_MODEL_PATH"],
        ),
        (
            f"{piper_base}/ar/ar_JO/kareem/medium/"
            "ar_JO-kareem-medium.onnx",
            env["PIPER_AR_MODEL_PATH"],
        ),
    ]

    for url, destination in models:

        download_file(
            url,
            destination,
            progress=progress,
        )

        if destination.endswith(".onnx"):

            download_file(
                url + ".json",
                destination + ".json",
                progress=progress,
            )

    progress("Voice models are ready.")
