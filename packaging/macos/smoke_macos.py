"""Native smoke checks. Optional full AI integration uses an isolated cache."""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]


def request(url, *, data=None, content_type=None, timeout=10):
    headers = {"Content-Type": content_type} if content_type else {}
    if isinstance(data, dict):
        data = json.dumps(data, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    with urlopen(Request(url, data=data, headers=headers), timeout=timeout) as result:
        return result.read()


def check_backend(backend: Path):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix="match3-backend-test-") as directory:
        log_path = Path(directory) / "backend.log"
        with log_path.open("wb") as output:
            process = subprocess.Popen(
                [str(backend)],
                cwd=backend.parent,
                env={
                    **os.environ,
                    "BACKEND_PORT": str(port),
                    "OLLAMA_BASE_URL": "http://127.0.0.1:9",
                    "VOICE_ENABLED": "false",
                    "PYTHONUTF8": "1",
                },
                stdout=output, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
            )
            try:
                for _ in range(60):
                    if process.poll() is not None:
                        raise RuntimeError("Packaged backend exited during startup.")
                    try:
                        result = json.loads(request(
                            f"http://127.0.0.1:{port}/api/v1/health", timeout=2
                        ))
                        if result.get("status") == "healthy" and "Match-3 Duel" in result.get("service", ""):
                            print("Packaged backend health passed:", result)
                            return
                    except (OSError, ValueError):
                        pass
                    time.sleep(1)
                raise RuntimeError("Packaged backend health check timed out.")
            except Exception:
                print(log_path.read_text(encoding="utf-8", errors="replace"), flush=True)
                raise
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=10)


def basic(app):
    payload = app / "Contents" / "Resources" / "match3"
    launcher = app / "Contents" / "MacOS" / "Match3DuelLauncher"
    piper = payload / "runtime" / "piper" / "PiperWorker"
    whisper = payload / "runtime" / "whisper" / "whisper-cli"
    for executable, arguments in (
        (launcher, ["--verify-package"]),
        (piper, ["--help"]),
        (whisper, ["--help"]),
    ):
        print("Checking:", executable, flush=True)
        result = subprocess.run([str(executable), *arguments],
                                capture_output=True, timeout=90)
        if result.returncode:
            raise RuntimeError(
                f"{executable.name} smoke check failed ({result.returncode}): "
                + result.stderr.decode("utf-8", errors="replace")
                + result.stdout.decode("utf-8", errors="replace")
            )
        print(f"{executable.name}: passed")
    check_backend(payload / "ai-backend" / "Backend")


def full_ai(app):
    # Do not alter the runner/user's existing caches; use a temporary app
    # directory and let Launcher manage real Ollama, FastAPI, Piper and Whisper.
    sys.path.insert(0, str(ROOT))
    import launcher.config as config
    payload = app / "Contents" / "Resources" / "match3"
    with tempfile.TemporaryDirectory(prefix="match3-clean-ai-") as directory:
        config.IS_PACKAGED = True
        config.ROOT_DIR = payload
        config.BACKEND_DIR = payload / "ai-backend"
        config.MODELFILE = config.BACKEND_DIR / "Modelfile"
        config.GAME_DIR = payload / "game"
        config.GAME_EXECUTABLE = config.GAME_DIR / "Match3Duel.app"
        config.DATA_DIR = Path(directory)
        config.RUNTIME_DIR = config.DATA_DIR / "runtime"
        config.MODELS_DIR = config.DATA_DIR / "models"
        config.LOGS_DIR = config.DATA_DIR / "logs"

        # Ollama stores its cache here rather than ~/.ollama/models.
        os.environ["OLLAMA_MODELS"] = str(config.DATA_DIR / "ollama-models")

        from launcher.main import Launcher

        instance = Launcher(
            progress=print,
            game_path=config.GAME_EXECUTABLE,
            use_packaged_backend=True,
        )
        try:
            instance.prepare()
            base = config.BACKEND_URL + "/api/v1"
            for language, phrase in (
                ("en", "How much damage do three fire tiles deal?"),
                ("ar", "كم ضرر تسبب ثلاث بلاطات نار؟"),
            ):
                audio = request(base + "/voice/synthesize", data={
                    "text": phrase, "language": language,
                }, timeout=120)
                assert len(audio) > 44 and audio[:4] == b"RIFF" and audio[8:12] == b"WAVE"
                transcript = json.loads(request(
                    base + "/voice/transcribe?language=" + language,
                    data=audio, content_type="audio/wav", timeout=120,
                ))
                assert transcript["text"].strip()
                reply = json.loads(request(
                    base + "/chat", data={"question": transcript["text"]},
                    timeout=300,
                ))
                assert reply["answer"].strip()
                print(f"{language}: full voice and chat pipeline passed.")

            result = json.loads(request(base + "/analysis", timeout=300, data={
                "result": "win",
                "rounds_played": 20,
                "duration_seconds": 240,
                "player": {"health": 45, "shield": 10, "mana": 12, "score": 450},
                "opponent": {"health": 0, "shield": 0, "mana": 5, "score": 280},
                "statistics": {
                    "turns_played": 20, "valid_moves": 17, "invalid_moves": 2,
                    "damage_dealt": 120, "damage_received": 75,
                    "healing_received": 20, "shield_gained": 15,
                    "mana_gained": 42, "special_attacks_used": 1, "timeouts": 2,
                    "tiles_matched": {
                        "fire": 24, "water": 9, "nature": 12,
                        "lightning": 9, "magic": 12,
                    },
                },
            }))
            assert result["metrics"]["total_tiles_matched"] == 66
            assert result["summary"].strip()
            print("Post-match analysis passed.")
        except Exception:
            for log in config.LOGS_DIR.glob("*.log"):
                print(f"--- {log.name} ---")
                print(log.read_text(encoding="utf-8", errors="replace")[-8000:])
            raise
        finally:
            instance.shutdown()
    print("Full native AI smoke tests passed (GUI/gameplay and mic hardware still need testing).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("app", type=Path)
    parser.add_argument("--full-ai", action="store_true")
    options = parser.parse_args()
    if options.full_ai:
        full_ai(options.app.resolve())
    else:
        basic(options.app.resolve())
