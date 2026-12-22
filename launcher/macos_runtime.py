import shutil
import tarfile
import tempfile

from pathlib import Path

from launcher.config import (
    ROOT_DIR,
    RUNTIME_DIR,
    IS_PACKAGED,
)

from launcher.downloader import download_file


OLLAMA_MACOS_URL = (
    "https://github.com/ollama/ollama/"
    "releases/download/v0.40.25/ollama-darwin.tgz"
)

OLLAMA_MACOS_SHA256 = (
    "156f23311c9c6fe4c103f9f8dcbb93338"
    "56993d670991ab77205cfe23eadd988"
)


def prepare_macos_ollama(progress=print):

    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

    destination = RUNTIME_DIR / "ollama"

    archive = (
        RUNTIME_DIR
        / "downloads"
        / "ollama-v0.40.25-macos.tgz"
    )

    progress("Preparing Ollama for macOS...")

    download_file(
        OLLAMA_MACOS_URL,
        archive,
        progress=progress,
        expected_sha256=OLLAMA_MACOS_SHA256,
    )

    progress("Extracting macOS Ollama runtime...")

    with tempfile.TemporaryDirectory(
        dir=str(RUNTIME_DIR)
    ) as directory:

        extracted = Path(directory)

        with tarfile.open(archive, "r:gz") as package:
            package.extractall(
                extracted,
                filter="data",
            )

        executables = [
            path for path in extracted.rglob("ollama")
            if path.is_file()
        ]

        if len(executables) != 1:
            raise RuntimeError(
                "Invalid macOS Ollama archive."
            )

        source = executables[0].parent

        executables[0].chmod(0o755)

        if destination.exists():
            shutil.rmtree(destination)

        shutil.move(str(source), str(destination))

    return destination / "ollama"


def prepare_macos_whisper(progress=print):

    if IS_PACKAGED:
        source = (
            ROOT_DIR
            / "runtime"
            / "whisper"
            / "whisper-cli"
        )
    else:
        source = (
            ROOT_DIR
            / "packaging"
            / "macos"
            / "dist"
            / "WhisperRuntime"
            / "whisper-cli"
        )

    if not source.is_file():
        raise RuntimeError(
            f"Bundled macOS Whisper is missing: {source}"
        )

    destination = (
        RUNTIME_DIR
        / "whisper"
        / "whisper-cli"
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    progress("Preparing Whisper for macOS...")

    shutil.copy2(source, destination)
    destination.chmod(0o755)

    return destination
