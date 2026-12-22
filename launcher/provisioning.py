import os
import shutil
import subprocess

from launcher.config import (
    IS_WINDOWS,
    IS_MACOS,
    RUNTIME_DIR,
    MODELFILE,
    BASE_MODEL,
    CUSTOM_MODEL,
    OLLAMA_HOST,
    OLLAMA_PORT,
    DOWNLOAD_TIMEOUT,
)

from launcher.health_check import (
    is_model_available,
    is_ollama_ready,
    wait_until_ready,
)


def find_ollama():

    executable = "ollama.exe" if IS_WINDOWS else "ollama"

    bundled = RUNTIME_DIR / "ollama" / executable

    if bundled.is_file():
        return bundled

    installed = shutil.which("ollama")

    if installed:
        return installed

    if IS_MACOS:
        from pathlib import Path

        candidate = Path(
            "/Applications/Ollama.app/Contents/Resources/ollama"
        )

        if candidate.is_file():
            return candidate

    return None


def run_ollama_command(executable, arguments):

    env = os.environ.copy()

    env["OLLAMA_HOST"] = (
        f"{OLLAMA_HOST}:{OLLAMA_PORT}"
    )

    subprocess.run(
        [str(executable), *arguments],
        env=env,
        check=True,
        timeout=DOWNLOAD_TIMEOUT,
    )


def ensure_ollama_running(process_manager, progress=print):

    if is_ollama_ready():
        progress("Ollama is already running.")
        return

    executable = find_ollama()

    if executable is None:
        raise RuntimeError("Ollama runtime is missing.")

    progress("Starting Ollama...")

    process_manager.start(
        "ollama",
        [executable, "serve"],
        env={
            "OLLAMA_HOST": f"{OLLAMA_HOST}:{OLLAMA_PORT}"
        },
    )

    if not wait_until_ready(is_ollama_ready):
        raise RuntimeError("Ollama failed to start.")


def ensure_models(progress=print):

    if is_model_available(CUSTOM_MODEL):
        progress("Lumi AI model is already available.")
        return

    executable = find_ollama()

    if executable is None:
        raise RuntimeError("Ollama executable not found.")

    if not MODELFILE.is_file():
        raise RuntimeError("Modelfile is missing.")

    if not is_model_available(BASE_MODEL):

        progress("Downloading Qwen2.5:3B...")

        run_ollama_command(
            executable,
            ["pull", BASE_MODEL],
        )

    progress("Creating Lumi AI model...")

    run_ollama_command(
        executable,
        [
            "create",
            CUSTOM_MODEL,
            "-f",
            str(MODELFILE),
        ],
    )

    if not is_model_available(CUSTOM_MODEL):
        raise RuntimeError("Lumi AI model creation failed.")

    progress("Lumi AI model is ready.")