from launcher.config import (
    ROOT_DIR,
    BACKEND_DIR,
    BACKEND_HOST,
    BACKEND_PORT,
    OLLAMA_URL,
    CUSTOM_MODEL,
    IS_WINDOWS,
    IS_PACKAGED,
    SERVICE_TIMEOUT,
)

from launcher.health_check import (
    is_backend_ready,
    wait_until_ready,
)


def get_packaged_backend_path():

    executable = (
        "Backend.exe"
        if IS_WINDOWS
        else "Backend"
    )

    if IS_PACKAGED:
        return BACKEND_DIR / executable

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
        / "Backend"
        / executable
    )


def get_backend_command(use_packaged=False):

    if IS_PACKAGED or use_packaged:

        executable = get_packaged_backend_path()

        if not executable.is_file():
            raise RuntimeError(
                f"Packaged backend is missing: {executable}"
            )

        return [str(executable)]

    python_executable = (
        BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
        if IS_WINDOWS
        else BACKEND_DIR / ".venv" / "bin" / "python"
    )

    if not python_executable.is_file():
        raise RuntimeError(
            "Backend Python environment is missing."
        )

    return [
        str(python_executable),
        "-m",
        "uvicorn",
        "main:app",
        "--host",
        BACKEND_HOST,
        "--port",
        str(BACKEND_PORT),
    ]


def ensure_backend_running(
    process_manager,
    progress=print,
    voice_env=None,
    use_packaged=False,
):

    if is_backend_ready():
        progress("AI backend is already running.")
        return

    packaged = IS_PACKAGED or use_packaged

    command = get_backend_command(
        use_packaged=packaged
    )

    working_directory = (
        get_packaged_backend_path().parent
        if packaged
        else BACKEND_DIR
    )

    progress("Starting Lumi AI backend...")

    if packaged:
        progress("Backend mode: Packaged executable")
    else:
        progress("Backend mode: Development")

    env = {
        "OLLAMA_BASE_URL": OLLAMA_URL,
        "OLLAMA_MODEL": CUSTOM_MODEL,
        "BACKEND_PORT": str(BACKEND_PORT),
        "PYTHONUTF8": "1",
    }

    if voice_env:
        env.update(voice_env)

    process_manager.start(
        "backend",
        command,
        cwd=working_directory,
        env=env,
    )

    if not wait_until_ready(
        is_backend_ready,
        timeout=SERVICE_TIMEOUT,
    ):

        process_manager.stop("backend")

        raise RuntimeError(
            "AI backend failed to start. "
            f"Check: {process_manager.get_log_path('backend')}"
        )

    progress("Lumi AI backend is ready.")