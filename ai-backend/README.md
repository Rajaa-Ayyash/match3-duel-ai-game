# Match-3 Duel — AI backend

FastAPI service for Lumi: local bilingual game assistance, deterministic calculations, constrained fact selection, evidence-based post-match feedback, and optional speech recognition/synthesis. Uses Qwen2.5:3B through Ollama (`match3-assistant`), whisper.cpp and Piper. No external inference API key or weight fine-tuning is required.

## Installation and operation

Follow the [complete setup guide](../docs/setup-guide.md). From this directory, after setup:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Swagger: http://127.0.0.1:8000/docs. Health: `/api/v1/health`. Chat: `/api/v1/chat`. Analysis: `/api/v1/analysis`. Voice: `/api/v1/voice/transcribe` and `/api/v1/voice/synthesize`.

## Layout

`knowledge/` contains rules and mechanics; `models/` defines schemas; `prompts/` contains model instructions; `routes/` exposes HTTP endpoints; `services/` implements routing, inference, calculations, validation, feedback and voice; `tests/` contains automated and live evaluation scripts. `Modelfile` configures the local model. `.env.example` documents configuration; never commit `.env`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m tests.evaluate_final_analysis
```

Latest recorded automated run: 1562 passed, one warning. Live evaluations require Ollama. See [architecture](../docs/ai-architecture.md), [API contract](../docs/api-contract.md) and [evaluation](../docs/ai-evaluation.md). Guardrails and language routing are limited; public deployment hardening is outside scope. Keep the service local.

Maintainer: Rajaa Ayyash — AI Integration Engineer.
