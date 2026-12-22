
import logging
import traceback
from pathlib import Path

from launcher.config import (
    LOGS_DIR,
    GAME_EXECUTABLE,
    IS_PACKAGED,
    initialize_directories,
)

from launcher.process_manager import ProcessManager

from launcher.provisioning import (
    ensure_ollama_running,
    ensure_models,
)

from launcher.runtime_manager import (
    ensure_whisper_runtime,
)

from launcher.voice_manager import (
    ensure_piper_runtime,
    ensure_voice_models,
    get_voice_environment,
    get_missing_voice_files,
    is_voice_ready,
)

from launcher.backend_manager import (
    get_backend_command,
    ensure_backend_running,
)

from launcher.health_check import (
    is_ollama_ready,
    is_model_available,
    is_backend_ready,
    warm_up_model,
)

from launcher.game_manager import (
    ensure_game_available,
    run_game,
)


class Launcher:

    def __init__(
        self,
        progress=print,
        game_path=None,
        use_packaged_backend=False,
    ):

        initialize_directories()

        self.progress_callback = progress

        self.game_path = (
            Path(game_path).resolve()
            if game_path is not None
            else GAME_EXECUTABLE
        )

        self.use_packaged_backend = (
            IS_PACKAGED or use_packaged_backend
        )

        self.process_manager = ProcessManager()

        self.ready = False

        self.logger = logging.getLogger(
            "Match3Duel.Launcher"
        )

        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        if not self.logger.handlers:

            handler = logging.FileHandler(
                LOGS_DIR / "launcher.log",
                encoding="utf-8",
            )

            handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s [%(levelname)s] %(message)s"
                )
            )

            self.logger.addHandler(handler)

    def progress(self, message):

        message = str(message)

        self.logger.info(message)

        self.progress_callback(message)

    def step(self, number, message):

        self.progress(
            f"[{number}/8] {message}"
        )

    def prepare(self):

        self.ready = False

        try:

            self.progress(
                "Initializing Match-3 Duel Launcher..."
            )

            self.step(
                1,
                "Validating game and backend files..."
            )

            ensure_game_available(
                game_path=self.game_path,
                progress=self.progress,
            )

            get_backend_command(
                use_packaged=self.use_packaged_backend
            )

            ensure_piper_runtime(
                progress=self.progress
            )

            self.step(
                2,
                "Preparing Ollama runtime..."
            )

            ensure_ollama_running(
                self.process_manager,
                progress=self.progress,
            )

            self.step(
                3,
                "Preparing Lumi AI model..."
            )

            ensure_models(
                progress=self.progress
            )

            self.step(
                4,
                "Preparing speech recognition..."
            )

            ensure_whisper_runtime(
                progress=self.progress
            )

            self.step(
                5,
                "Preparing voice models..."
            )

            ensure_voice_models(
                progress=self.progress
            )

            missing_files = get_missing_voice_files()

            if missing_files:

                missing = "\n".join(
                    str(path)
                    for path in missing_files
                )

                raise RuntimeError(
                    "Missing voice dependencies:\n"
                    + missing
                )

            if not is_voice_ready():

                raise RuntimeError(
                    "Voice services are not ready."
                )

            self.step(
                6,
                "Starting Lumi AI backend..."
            )

            ensure_backend_running(
                self.process_manager,
                progress=self.progress,
                voice_env=get_voice_environment(),
                use_packaged=self.use_packaged_backend,
            )

            self.step(
                7,
                "Warming up Lumi AI..."
            )

            if not warm_up_model():

                raise RuntimeError(
                    "Lumi AI model warm-up failed."
                )

            self.step(
                8,
                "Verifying all services..."
            )

            if not self.check_services():

                raise RuntimeError(
                    "One or more AI services are unavailable."
                )

            self.ready = True

            self.progress(
                "All services are ready."
            )

            self.progress(
                "Match-3 Duel is ready to play!"
            )

        except Exception as error:

            self.ready = False

            self.logger.error(
                traceback.format_exc()
            )

            self.progress(
                f"Launcher preparation failed: {error}"
            )

            self.shutdown()

            raise

    def check_services(self):

        return (
            is_ollama_ready()
            and is_model_available()
            and is_backend_ready()
            and is_voice_ready()
        )

    def play(self):

        if not self.ready:

            raise RuntimeError(
                "Launcher preparation is incomplete."
            )

        if not self.check_services():

            self.ready = False

            raise RuntimeError(
                "AI services are no longer available."
            )

        self.progress(
            "Starting Match-3 Duel..."
        )

        exit_code = run_game(
            self.process_manager,
            progress=self.progress,
            game_path=self.game_path,
        )

        if exit_code != 0:

            raise RuntimeError(
                f"Game exited with code: {exit_code}"
            )

        return exit_code

    def shutdown(self):

        self.ready = False

        self.progress(
            "Stopping managed services..."
        )

        self.process_manager.stop_all()

        self.progress(
            "Managed services stopped."
        )

    def run(self):

        try:

            self.prepare()

            return self.play()

        finally:

            self.shutdown()


def main():

    launcher = Launcher()

    try:

        return launcher.run()

    except KeyboardInterrupt:

        launcher.progress(
            "Launcher interrupted."
        )

        return 130

    except Exception as error:

        launcher.progress(
            f"Launcher error: {error}"
        )

        launcher.progress(
            f"Check logs: {LOGS_DIR}"
        )

        return 1


if __name__ == "__main__":

    raise SystemExit(main())
