
import asyncio
import os
import re
import subprocess
import tempfile

from pathlib import Path


class TextToSpeechService:

    def detect_language(self, text: str) -> str:

        if re.search(r"[\u0600-\u06FF]", text):
            return "ar"

        return "en"

    def get_worker_command(self):

        packaged_worker = os.getenv(
            "PIPER_WORKER_EXECUTABLE",
            ""
        ).strip()

        if packaged_worker:

            if not Path(packaged_worker).is_file():
                raise RuntimeError(
                    "Packaged Piper worker is unavailable."
                )

            return [packaged_worker]

        python_executable = os.getenv(
            "PIPER_PYTHON_EXECUTABLE",
            ""
        )

        if not Path(python_executable).is_file():
            raise RuntimeError(
                "Piper Python environment is unavailable."
            )

        worker_path = (
            Path(__file__).resolve().parent
            / "piper_worker.py"
        )

        if not worker_path.is_file():
            raise RuntimeError(
                "Piper worker is unavailable."
            )

        return [
            python_executable,
            "-X", "utf8",
            str(worker_path),
        ]

    def synthesize(
        self,
        text: str,
        language: str = "auto"
    ) -> bytes:

        if os.getenv("VOICE_ENABLED", "false").lower() != "true":
            raise RuntimeError("Voice features are disabled.")

        text = text.strip()

        max_length = int(
            os.getenv("VOICE_MAX_TEXT_LENGTH", "4000")
        )

        if not text or len(text) > max_length:
            raise ValueError("Invalid speech text length.")

        if language == "auto":
            language = self.detect_language(text)

        if language not in ("en", "ar"):
            raise ValueError("Unsupported speech language.")

        model_variable = (
            "PIPER_AR_MODEL_PATH"
            if language == "ar"
            else "PIPER_EN_MODEL_PATH"
        )

        model_path = os.getenv(
            model_variable,
            ""
        )

        if not Path(model_path).is_file():
            raise RuntimeError(
                "Piper voice model is unavailable."
            )

        config_path = Path(model_path + ".json")

        if not config_path.is_file():
            raise RuntimeError(
                "Piper voice configuration is unavailable."
            )

        worker_command = self.get_worker_command()

        timeout = float(
            os.getenv("PIPER_TIMEOUT", "30")
        )

        with tempfile.TemporaryDirectory(
            prefix="match3_tts_"
        ) as directory:

            temp_path = Path(directory)

            input_path = temp_path / "input.txt"
            output_path = temp_path / "output.wav"

            input_path.write_text(
                text,
                encoding="utf-8"
            )

            command = [
                *worker_command,
                "--model", model_path,
                "--input", str(input_path),
                "--output", str(output_path),
            ]

            try:

                subprocess.run(
                    command,
                    capture_output=True,
                    check=True,
                    timeout=timeout,
                    shell=False
                )

            except subprocess.TimeoutExpired as error:

                raise RuntimeError(
                    "Speech synthesis timed out."
                ) from error

            except (
                subprocess.CalledProcessError,
                OSError
            ) as error:

                raise RuntimeError(
                    "Speech synthesis failed."
                ) from error

            if not output_path.is_file():
                raise RuntimeError(
                    "Piper did not generate audio."
                )

            audio = output_path.read_bytes()

            if (
                len(audio) <= 44
                or audio[:4] != b"RIFF"
                or audio[8:12] != b"WAVE"
            ):
                raise RuntimeError(
                    "Piper generated invalid audio."
                )

            return audio

    async def synthesize_async(
        self,
        text: str,
        language: str = "auto"
    ) -> bytes:

        return await asyncio.to_thread(
            self.synthesize,
            text,
            language
        )


text_to_speech_service = TextToSpeechService()
