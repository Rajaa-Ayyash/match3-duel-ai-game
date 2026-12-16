
# Match-3 Duel — AI Backend

A locally hosted hybrid AI backend for Match-3 Duel,
providing intelligent game assistance and personalized
post-match performance analysis.

The backend uses Qwen2.5 through Ollama and combines
language model capabilities with deterministic calculations,
game knowledge, structured validation, and automatic fallback.

No external AI API key or paid inference service is required.

## Features

- Interactive game assistant.
- Knowledge-grounded explanations of game mechanics.
- Deterministic combat and resource calculations.
- Input and output guardrails.
- Competitive gameplay assistance restrictions.
- Personalized post-match analysis.
- Deterministic performance metrics.
- Constrained evidence selection.
- Dynamic JSON schema generation.
- Contextual evidence validation.
- Automatic analysis fallback.
- REST API with interactive Swagger documentation.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| API Framework | FastAPI |
| ASGI Server | Uvicorn |
| HTTP Client | HTTPX |
| Data Validation | Pydantic |
| LLM Runtime | Ollama |
| Base Model | Qwen2.5:3B |
| Custom Model | match3-assistant |
| Knowledge Base | JSON |
| Testing | Pytest |
| Communication | REST / JSON |

## Architecture

```mermaid
flowchart TD
    G[Godot Game] --> A[FastAPI Backend]
    A --> C[Game Assistant]
    A --> M[Post-Match Analysis]

    C --> I[Input Guardrails]
    I --> D[Deterministic Calculations]
    I --> K[Knowledge Grounding]
    K --> L[Local Ollama LLM]
    D --> O[Output Guardrails]
    L --> O

    M --> P[Performance Metrics]
    P --> E[Evidence Catalog]
    E --> S[Constrained Evidence Selection]
    S <--> L
    S --> V[Selection Validation]
    V --> F[Deterministic Feedback Builder]
    V -->|Invalid selection| B[Fallback Service]
    S -->|Model unavailable| B
    P -->|Zero activity| B

    O --> R[JSON Response]
    F --> R
    B --> R
    R --> G
```

## Project Structure

```text
ai-backend/
├── knowledge/
│   ├── game_rules.json
│   └── game_mechanics.json
├── models/
│   ├── chat_models.py
│   └── analysis_models.py
├── prompts/
│   ├── assistant_prompt.txt
│   └── evidence_selection_prompt.txt
├── routes/
│   ├── chat_routes.py
│   ├── analysis_routes.py
│   └── health_routes.py
├── services/
│   ├── knowledge_service.py
│   ├── prompt_service.py
│   ├── ollama_service.py
│   ├── guardrail_service.py
│   ├── calculation_service.py
│   ├── calculation_router.py
│   ├── analysis_service.py
│   ├── analysis_llm_service.py
│   ├── analysis_fallback_service.py
│   ├── evidence_catalog_service.py
│   ├── selection_prompt_service.py
│   ├── selection_schema_service.py
│   ├── selection_validation_service.py
│   └── feedback_builder_service.py
├── tests/
├── .env.example
├── main.py
├── Modelfile
├── requirements.txt
├── requirements.lock.txt
└── README.md
```

## Prerequisites

- Python 3.12.
- Git.
- Ollama installed locally.
- Sufficient disk space and memory for Qwen2.5:3B.

GPU acceleration is recommended but not mandatory.

An internet connection is required for the initial
dependency installation and model download.

After setup, local inference does not require an
external AI service.

## Installation

The following commands are intended for Windows PowerShell.

### 1. Navigate to the backend directory

From the repository root:

```powershell
cd ai-backend
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
```

Verify dependency compatibility:

```powershell
.\.venv\Scripts\python.exe -m pip check
```

Virtual environment activation is not required when
using its Python executable directly.

### 4. Install and configure Ollama

Download Ollama from:

https://ollama.com/download

Verify the installation:

```powershell
ollama --version
```

Ensure that the Ollama service is running.

If it is not already running, start it in a separate terminal:

```powershell
ollama serve
```

### 5. Download the base model

```powershell
ollama pull qwen2.5:3b
```

### 6. Create the customized model

Run this command from the ai-backend directory:

```powershell
ollama create match3-assistant -f Modelfile
```

Verify model availability:

```powershell
ollama list
```

The list should include:

- qwen2.5:3b
- match3-assistant:latest

### 7. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Default configuration:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=match3-assistant
```

The local .env file must not be committed to Git.

## Running the Backend

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

The backend will be available at:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

Alternative API documentation:

http://127.0.0.1:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Backend information |
| GET | /api/v1/health | Backend liveness check |
| POST | /api/v1/chat | Interactive game assistant |
| POST | /api/v1/analysis | Post-match analysis |

### Game Assistant Example

Endpoint:

POST /api/v1/chat

Request:

```json
{
  "question": "Are diagonal matches allowed?"
}
```

Example response:

```json
{
  "answer": "No. Matches must be horizontal or vertical."
}
```

Natural language responses may vary.

### Post-Match Analysis

Endpoint:

POST /api/v1/analysis

The endpoint receives the completed match result,
player states, and recorded gameplay statistics.

It returns:

- Match result.
- Deterministic performance metrics.
- Analysis source.
- Performance summary.
- Strengths.
- Areas for improvement.
- Personalized recommendation.

The analysis source is either:

- llm: Validated LLM evidence selection.
- fallback: Deterministic feedback without LLM selection.

## AI Design

### Game Assistant

The assistant uses a local language model grounded
in the game's documented rules and mechanics.

Supported numerical questions are handled through
deterministic Python calculations instead of relying
on language model arithmetic.

Input and output guardrails help restrict unrelated
requests, prompt injection attempts, and prohibited
competitive move recommendations.

### Post-Match Analysis

Performance metrics are calculated programmatically.

The backend constructs an evidence catalog containing
verified observations and improvement opportunities.

The language model selects and prioritizes evidence
identifiers rather than generating unrestricted
performance claims.

A dynamic JSON schema restricts the available identifiers.
Contextual validation checks the returned selection.

Final feedback is constructed deterministically from
validated evidence.

If the model is unavailable or its selection is invalid,
the backend generates fallback feedback.

Matches with zero recorded turns bypass LLM inference.

## Testing

Run the complete automated test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Run API integration tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_analysis_api.py -v
```

Evaluate the game assistant:

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_model
```

Evaluate post-match analysis:

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_analysis_llm
```

Run the final multi-scenario evaluation:

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_final_analysis
```

Test automatic fallback:

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_fallback
```

Automated tests do not require a running language model.
Real LLM evaluation scripts require Ollama and the
customized model to be available.

## Evaluation Results

Development evaluation recorded on December 16, 2026:

| Metric | Observed Result |
|---|---|
| Automated Tests | 205/205 passed |
| API Analysis Tests | 23/23 passed |
| Post-Match Evaluation Scenarios | 9/9 passed |
| Successful LLM Selections | 8/8 |
| Observed LLM Acceptance Rate | 100% |
| Average LLM Response Time | 2.58 seconds |
| Unexpected Fallbacks | 0 |

The zero-activity scenario intentionally bypassed the LLM.

Evaluation was conducted using synthetic match data
on the development machine.

These results do not guarantee identical performance
on other hardware or unseen gameplay scenarios.

## Known Limitations

- The model is customized through prompting and knowledge
  grounding rather than weight-based fine-tuning.
- Guardrails are not a complete security boundary.
- Deterministic question routing supports a limited set
  of calculation patterns.
- Feedback may occasionally repeat evidence between
  the summary and strengths.
- Recommendation prioritization can be improved.
- Response latency depends on hardware and model loading.
- The health endpoint checks backend liveness, not full
  Ollama readiness.
- A Starlette TestClient deprecation warning remains.
- Game rules and statistics must be synchronized with
  the final Godot implementation.
- End-to-end Godot integration is pending.

## Security and Deployment

The backend is designed for local development and
academic project integration.

The default server binds to the loopback interface.

Authentication, production rate limiting, and public
network deployment hardening are outside the current scope.

Do not expose the backend directly to the public internet
without implementing appropriate security controls.

## Development Workflow

AI integration branch:

feature/ai-integration

Changes should be reviewed through pull requests
before merging into the develop branch.

## Maintainer

Rajaa Ayyash

AI Integration Engineer — Match-3 Duel

Academic Game Development Project
