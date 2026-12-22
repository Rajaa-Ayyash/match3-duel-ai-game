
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


def ensure_whisper_runtime(progress=print):

    if is_whisper_runtime_ready():

        progress("Whisper runtime is already available.")
        return get_whisper_executable()

    if IS_MACOS:

        raise RuntimeError(
            "macOS Whisper provisioning is not implemented yet."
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
