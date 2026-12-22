
import plistlib
from pathlib import Path

from launcher.config import (
    GAME_EXECUTABLE,
    IS_WINDOWS,
    IS_MACOS,
)


def get_game_executable(game_path=None):

    path = (
        Path(game_path)
        if game_path is not None
        else GAME_EXECUTABLE
    )

    if IS_WINDOWS:
        return path

    if IS_MACOS:

        if path.suffix == ".app":

            info_path = (
                path
                / "Contents"
                / "Info.plist"
            )

            if not info_path.is_file():
                raise RuntimeError(
                    f"Invalid macOS game bundle: {path}"
                )

            with info_path.open("rb") as file:
                info = plistlib.load(file)

            executable_name = info.get(
                "CFBundleExecutable"
            )

            if (
                not executable_name
                or Path(executable_name).name
                != executable_name
            ):
                raise RuntimeError(
                    "Invalid macOS bundle executable."
                )

            return (
                path
                / "Contents"
                / "MacOS"
                / executable_name
            )

        return path

    raise RuntimeError(
        "Unsupported operating system."
    )


def is_game_available(game_path=None):

    try:

        executable = get_game_executable(
            game_path
        )

        return (
            executable.is_file()
            and executable.stat().st_size > 0
        )

    except (
        OSError,
        ValueError,
        RuntimeError,
        plistlib.InvalidFileException,
    ):
        return False


def ensure_game_available(
    game_path=None,
    progress=print,
):

    progress("Checking game files...")

    executable = get_game_executable(
        game_path
    )

    if not is_game_available(game_path):

        raise RuntimeError(
            "Game executable is missing or invalid. "
            f"Expected: {executable}"
        )

    progress("Game files are ready.")

    return executable


def launch_game(
    process_manager,
    progress=print,
    game_path=None,
):

    executable = ensure_game_available(
        game_path=game_path,
        progress=progress,
    )

    if process_manager.is_running("game"):

        progress("Game is already running.")

        return process_manager.processes["game"]

    progress("Launching Match-3 Duel...")

    process = process_manager.start(
        "game",
        [str(executable)],
        cwd=executable.parent,
    )

    progress("Match-3 Duel process started.")

    return process


def wait_for_game_exit(
    process,
    progress=print,
):

    progress("Waiting for the game to close...")

    exit_code = process.wait()

    if exit_code == 0:

        progress(
            "Match-3 Duel closed successfully."
        )

    else:

        progress(
            f"Game exited with code: {exit_code}"
        )

    return exit_code


def run_game(
    process_manager,
    progress=print,
    game_path=None,
):

    process = launch_game(
        process_manager,
        progress=progress,
        game_path=game_path,
    )

    return wait_for_game_exit(
        process,
        progress=progress,
    )
