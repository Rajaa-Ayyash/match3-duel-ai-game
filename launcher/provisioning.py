
import os
import shutil
import subprocess

from pathlib import Path

from launcher.config import (
    IS_WINDOWS,
    IS_MACOS,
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

from launcher.runtime_manager import (
    get_ollama_executable,
    is_ollama_runtime_ready,
    ensure_ollama_runtime,
)


# ============================================================
# Ollama discovery
# ============================================================

def find_ollama():

    # Prefer an existing managed runtime.

    if is_ollama_runtime_ready():
        return get_ollama_executable()

    # Check the system PATH.

    installed = shutil.which("ollama")

    if installed:
        return Path(installed)

    # Check the standard Windows installation location.

    if IS_WINDOWS:

        local_app_data = os.getenv("LOCALAPPDATA")

        if local_app_data:

            candidate = (
                Path(local_app_data)
                / "Programs"
                / "Ollama"
                / "ollama.exe"
            )

            if candidate.is_file():
                return candidate

    # Check the standard macOS application location.

    if IS_MACOS:

        candidate = Path(
            "/Applications/Ollama.app/"
            "Contents/Resources/ollama"
        )

        if candidate.is_file():
            return candidate

    return None


# ============================================================
# Runtime provisioning
# ============================================================

def ensure_ollama_available(progress=print):

    executable = find_ollama()

    if executable is not None:

        progress(
            f"Using existing Ollama: {executable}"
        )

        return executable

    progress("Ollama is not installed.")

    return ensure_ollama_runtime(
        progress=progress,
    )


# ============================================================
# Ollama commands
# ============================================================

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
        shell=False,
    )


# ============================================================
# Ollama service management
# ============================================================

def ensure_ollama_running(
    process_manager,
    progress=print,
):

    if is_ollama_ready():

        progress("Ollama is already running.")

        return

    executable = ensure_ollama_available(
        progress=progress,
    )

    progress("Starting Ollama...")

    process_manager.start(
        "ollama",
        [str(executable), "serve"],
        env={
            "OLLAMA_HOST": (
                f"{OLLAMA_HOST}:{OLLAMA_PORT}"
            ),
        },
    )

    if not wait_until_ready(is_ollama_ready):

        process_manager.stop("ollama")

        raise RuntimeError(
            "Ollama failed to start. "
            f"Check: {process_manager.get_log_path('ollama')}"
        )

    progress("Ollama service is ready.")


# ============================================================
# AI model provisioning
# ============================================================

def ensure_models(progress=print):

    if not is_ollama_ready():

        raise RuntimeError(
            "Ollama must be running before "
            "preparing AI models."
        )

    if is_model_available(CUSTOM_MODEL):

        progress(
            "Lumi AI model is already available."
        )

        return

    executable = ensure_ollama_available(
        progress=progress,
    )

    if not MODELFILE.is_file():

        raise RuntimeError(
            f"Modelfile is missing: {MODELFILE}"
        )

    if not is_model_available(BASE_MODEL):

        progress(
            f"Downloading {BASE_MODEL}..."
        )

        run_ollama_command(
            executable,
            ["pull", BASE_MODEL],
        )

        if not is_model_available(BASE_MODEL):

            raise RuntimeError(
                "Base AI model download failed."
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

        raise RuntimeError(
            "Lumi AI model creation failed."
        )

    progress("Lumi AI model is ready.")
