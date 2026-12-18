# Setup guide (Windows)

Install Godot 4.x (development version 4.7.2), Python 3.12, Git and [Ollama](https://ollama.com/download). Initial dependency/model downloads require internet. Commands assume PowerShell and repository root unless stated otherwise.

```powershell
cd ai-backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe -m pip check
ollama pull qwen2.5:3b
ollama create match3-assistant -f Modelfile
ollama list
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Start `ollama serve` in another terminal only if the service is not already running. Set `OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_MODEL=match3-assistant`, `SEMANTIC_ANSWERS_ENABLED=false` in `.env`. Keep voice disabled for text-only setup.

## Optional voice setup

Download the Windows x64 release of [whisper.cpp](https://github.com/ggml-org/whisper.cpp/releases) (development build b5907) and the `ggml-small.bin` model from [whisper.cpp models](https://huggingface.co/ggerganov/whisper.cpp). Extract the complete executable distribution, including DLLs. Install Piper in a separate Python environment:

```powershell
python -m venv C:\Dev\Tools\piper\.venv
C:\Dev\Tools\piper\.venv\Scripts\python.exe -m pip install piper-tts==1.9.2
```

Download `en_US-lessac-medium.onnx` and `ar_JO-kareem-medium.onnx` plus each matching `.onnx.json` from [Piper voices](https://huggingface.co/rhasspy/piper-voices). Configure actual absolute paths in `.env` (examples below; adjust to your installation):

```dotenv
VOICE_ENABLED=true
WHISPER_EXECUTABLE=C:/Dev/Tools/whisper/Release/whisper-cli.exe
WHISPER_MODEL_PATH=C:/Dev/Tools/whisper/models/ggml-small.bin
PIPER_PYTHON_EXECUTABLE=C:/Dev/Tools/piper/.venv/Scripts/python.exe
PIPER_EN_MODEL_PATH=C:/Dev/Tools/piper/models/en_US-lessac-medium.onnx
PIPER_AR_MODEL_PATH=C:/Dev/Tools/piper/models/ar_JO-kareem-medium.onnx
```

## Run

From `ai-backend`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs and check `/api/v1/health`. Import `godot-game/project.godot` in Godot and press F5. Allow microphone access for voice. For multiplayer, launch two instances and host/join locally. Do not expose the AI server publicly.

If chat fails, check backend logs, Ollama availability and model name. If voice fails, check enabled flag, executable/model paths, microphone permissions and matching Piper JSON files. Restart the backend after configuration changes. A health response confirms backend liveness, not model readiness. Fresh-machine installation and non-Windows voice setup have not been independently verified.
