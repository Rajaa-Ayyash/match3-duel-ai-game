
from pathlib import Path

from launcher.config import (
    ROOT_DIR,
    RUNTIME_DIR,
    MODELS_DIR,
    IS_WINDOWS,
    IS_PACKAGED,
)


def get_piper_worker_path():

    executable = (
        "PiperWorker.exe"
        if IS_WINDOWS
        else "PiperWorker"
    )

    if IS_PACKAGED:
        return (
            RUNTIME_DIR
            / "piper"
            / executable
        )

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
        / executable
    )


def get_voice_environment():

    whisper_dir = RUNTIME_DIR / "whisper"

    whisper_executable = whisper_dir / (
        "whisper-cli.exe"
        if IS_WINDOWS
        else "whisper-cli"
    )

    return {
        "VOICE_ENABLED": "true",

        "WHISPER_EXECUTABLE": str(whisper_executable),

        "WHISPER_MODEL_PATH": str(
            MODELS_DIR / "whisper" / "ggml-small.bin"
        ),

        "WHISPER_THREADS": "4",
        "WHISPER_TIMEOUT": "60",

        "PIPER_WORKER_EXECUTABLE": str(
            get_piper_worker_path()
        ),

        "PIPER_EN_MODEL_PATH": str(
            MODELS_DIR / "piper" / "en_US-lessac-medium.onnx"
        ),

        "PIPER_AR_MODEL_PATH": str(
            MODELS_DIR / "piper" / "ar_JO-kareem-medium.onnx"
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

    return not get_missing_voice_files()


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
