import asyncio
import io
import os
import subprocess
import tempfile
import wave

from pathlib import Path


class SpeechToTextService:

    def transcribe(
        self,
        audio: bytes,
        language: str = "en"
    ) -> str:

        if os.getenv("VOICE_ENABLED", "false").lower() != "true":
            raise RuntimeError("Voice features are disabled.")

        if language not in ("en", "ar"):
            raise ValueError("Unsupported speech language.")

        max_bytes = int(
            os.getenv("VOICE_MAX_AUDIO_BYTES", "6291456")
        )

        max_seconds = int(
            os.getenv("VOICE_MAX_AUDIO_SECONDS", "30")
        )

        if not audio or len(audio) > max_bytes:
            raise ValueError("Invalid audio size.")

        try:

            with wave.open(io.BytesIO(audio), "rb") as wav:

                sample_rate = wav.getframerate()
                frame_count = wav.getnframes()

                if sample_rate <= 0 or frame_count <= 0:
                    raise ValueError("Empty or invalid audio.")

                duration = frame_count / sample_rate

                if duration > max_seconds:
                    raise ValueError("Audio duration exceeds the limit.")

                if wav.getnchannels() not in (1, 2):
                    raise ValueError("Unsupported audio channels.")

                if wav.getsampwidth() != 2:
                    raise ValueError("Expected 16-bit PCM audio.")

                frames = wav.readframes(frame_count)

                expected_size = (
                    frame_count
                    * wav.getnchannels()
                    * wav.getsampwidth()
                )

                if len(frames) != expected_size:
                    raise ValueError("Incomplete WAV audio.")

        except (wave.Error, EOFError) as error:

            raise ValueError("Invalid WAV audio.") from error

        executable = os.getenv("WHISPER_EXECUTABLE", "")
        model_path = os.getenv("WHISPER_MODEL_PATH", "")

        if not Path(executable).is_file():
            raise RuntimeError("Whisper executable is unavailable.")

        if not Path(model_path).is_file():
            raise RuntimeError("Whisper model is unavailable.")

        threads = os.getenv("WHISPER_THREADS", "4")

        timeout = float(
            os.getenv("WHISPER_TIMEOUT", "60")
        )

        with tempfile.TemporaryDirectory(
            prefix="match3_stt_"
        ) as directory:

            temp_path = Path(directory)

            audio_path = temp_path / "input.wav"
            output_path = temp_path / "transcript"

            audio_path.write_bytes(audio)

            command = [
                executable,
                "-m", model_path,
                "-f", str(audio_path),
                "-l", language,
                "-t", threads,
                "-ng",
                "-nt",
                "-otxt",
                "-of", str(output_path),
                "-np"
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
                    "Speech recognition timed out."
                ) from error

            except (
                subprocess.CalledProcessError,
                OSError
            ) as error:

                raise RuntimeError(
                    "Speech recognition failed."
                ) from error

            transcript_path = output_path.with_suffix(".txt")

            if not transcript_path.is_file():
                raise RuntimeError(
                    "Whisper did not generate a transcript."
                )

            text = transcript_path.read_text(
                encoding="utf-8-sig"
            ).strip()

            if not text:
                raise ValueError("No speech was detected.")

            return text

    async def transcribe_async(
        self,
        audio: bytes,
        language: str = "en"
    ) -> str:

        return await asyncio.to_thread(
            self.transcribe,
            audio,
            language
        )


speech_to_text_service = SpeechToTextService()