
import os
import platform
import shutil
import subprocess
import tempfile
import zipfile

from pathlib import Path

from launcher.config import (
    RUNTIME_DIR,
    IS_WINDOWS,
    IS_MACOS,
)

from launcher.downloader import download_file


# ============================================================
# Runtime versions and official download sources
# ============================================================

OLLAMA_VERSION = "v0.40.25"

OLLAMA_WINDOWS_URL = (
    "https://github.com/ollama/ollama/"
    f"releases/download/{OLLAMA_VERSION}/"
    "ollama-windows-amd64.zip"
)

OLLAMA_WINDOWS_SHA256 = (
    "200af8fb0c11526e1f35fff6302edd189"
    "08e571da77d30a228eeed49a73b0ec1"
)

WHISPER_VERSION = "v1.9.2"

WHISPER_WINDOWS_URL = (
    "https://github.com/ggml-org/whisper.cpp/"
    f"releases/download/{WHISPER_VERSION}/"
    "whisper-bin-x64.zip"
)

WHISPER_WINDOWS_SHA256 = (
    "49dcc16de826f20bd53d44f947a1ae49d"
    "fa81f86cad67a64d80820cb192d674a"
)


# ============================================================
# Shared runtime utilities
# ============================================================

def extract_zip(archive_path, destination):

    destination = Path(destination).resolve()

    destination.mkdir(
        parents=True,
        exist_ok=True,
    )

    with zipfile.ZipFile(archive_path, "r") as archive:

        for member in archive.infolist():

            target = (
                destination / member.filename
            ).resolve()

            if not target.is_relative_to(destination):

                raise RuntimeError(
                    "Unsafe ZIP archive path."
                )

        archive.extractall(destination)


def require_windows_x64(runtime_name):

    if IS_MACOS:
        raise RuntimeError(
            f"macOS {runtime_name} provisioning "
            "is not implemented yet."
        )

    if not IS_WINDOWS:
        raise RuntimeError(
            "Unsupported operating system."
        )

    if platform.machine().lower() not in (
        "amd64",
        "x86_64",
    ):
        raise RuntimeError(
            "Windows x64 is required."
        )


# ============================================================
# Ollama runtime
# ============================================================

def get_ollama_executable():

    executable = (
        "ollama.exe"
        if IS_WINDOWS
        else "ollama"
    )

    return RUNTIME_DIR / "ollama" / executable


def is_ollama_runtime_ready():

    executable = get_ollama_executable()

    if not executable.is_file():
        return False

    if IS_WINDOWS:

        library_dir = executable.parent / "lib" / "ollama"

        if not library_dir.is_dir():
            return False

    try:

        result = subprocess.run(
            [str(executable), "--help"],
            capture_output=True,
            timeout=20,
            shell=False,
        )

        return result.returncode == 0

    except (OSError, subprocess.TimeoutExpired):

        return False


def ensure_ollama_runtime(progress=print):

    if is_ollama_runtime_ready():

        progress("Ollama runtime is already available.")

        return get_ollama_executable()

    if IS_MACOS:

        from launcher.macos_runtime import prepare_macos_ollama

        executable = prepare_macos_ollama(progress)

        if not is_ollama_runtime_ready():
            raise RuntimeError(
                "macOS Ollama verification failed."
            )

        progress("Ollama runtime is ready.")
        return executable

    require_windows_x64("Ollama")

    RUNTIME_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    ollama_dir = RUNTIME_DIR / "ollama"

    archive_path = (
        RUNTIME_DIR
        / "downloads"
        / f"ollama-{OLLAMA_VERSION}-windows-x64.zip"
    )

    progress("Preparing Ollama runtime...")

    progress(
        "First-time setup requires downloading "
        "approximately 1.81 GB."
    )

    download_file(
        OLLAMA_WINDOWS_URL,
        archive_path,
        progress=progress,
        expected_sha256=OLLAMA_WINDOWS_SHA256,
    )

    progress("Extracting Ollama runtime...")

    with tempfile.TemporaryDirectory(
        prefix="match3_ollama_",
        dir=str(RUNTIME_DIR),
    ) as directory:

        extracted_dir = Path(directory)

        extract_zip(
            archive_path,
            extracted_dir,
        )

        executables = list(
            extracted_dir.rglob("ollama.exe")
        )

        if len(executables) != 1:

            raise RuntimeError(
                "Expected exactly one Ollama executable."
            )

        source_dir = executables[0].parent

        if not (source_dir / "lib" / "ollama").is_dir():

            raise RuntimeError(
                "Ollama runtime libraries are missing."
            )

        if ollama_dir.exists():
            shutil.rmtree(ollama_dir)

        shutil.move(
            str(source_dir),
            str(ollama_dir),
        )

    if not is_ollama_runtime_ready():

        raise RuntimeError(
            "Ollama runtime verification failed."
        )

    progress("Ollama runtime is ready.")

    return get_ollama_executable()


# ============================================================
# Whisper runtime
# ============================================================

def get_whisper_executable():

    executable = (
        "whisper-cli.exe"
        if IS_WINDOWS
        else "whisper-cli"
    )

    return RUNTIME_DIR / "whisper" / executable


def is_whisper_runtime_ready():

    executable = get_whisper_executable()

    if not executable.is_file():
        return False

    try:

        result = subprocess.run(
            [str(executable), "--help"],
            capture_output=True,
            timeout=20,
            shell=False,
        )

        return result.returncode == 0

    except (OSError, subprocess.TimeoutExpired):

        return False


def ensure_whisper_runtime(progress=print):

    if is_whisper_runtime_ready():

        progress("Whisper runtime is already available.")

        return get_whisper_executable()

    if IS_MACOS:

        from launcher.macos_runtime import prepare_macos_whisper

        executable = prepare_macos_whisper(progress)

        if not is_whisper_runtime_ready():
            raise RuntimeError(
                "macOS Whisper verification failed."
            )

        progress("Whisper runtime is ready.")
        return executable

    require_windows_x64("Whisper")

    whisper_dir = RUNTIME_DIR / "whisper"

    whisper_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    archive_path = (
        RUNTIME_DIR
        / "downloads"
        / f"whisper-{WHISPER_VERSION}-windows-x64.zip"
    )

    progress("Preparing Whisper runtime...")

    download_file(
        WHISPER_WINDOWS_URL,
        archive_path,
        progress=progress,
        expected_sha256=WHISPER_WINDOWS_SHA256,
    )

    progress("Extracting Whisper runtime...")

    with tempfile.TemporaryDirectory(
        prefix="match3_whisper_"
    ) as directory:

        extracted_dir = Path(directory)

        extract_zip(
            archive_path,
            extracted_dir,
        )

        executables = list(
            extracted_dir.rglob("whisper-cli.exe")
        )

        if len(executables) != 1:

            raise RuntimeError(
                "Expected exactly one Whisper executable."
            )

        source_dir = executables[0].parent

        shutil.copytree(
            source_dir,
            whisper_dir,
            dirs_exist_ok=True,
        )

    if not is_whisper_runtime_ready():

        raise RuntimeError(
            "Whisper runtime verification failed."
        )

    progress("Whisper runtime is ready.")

    return get_whisper_executable()
