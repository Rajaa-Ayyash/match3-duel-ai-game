
# 🎮 Match-3 Duel

![Godot](https://img.shields.io/badge/Godot-4.x-478CBF?logo=godotengine&logoColor=white)
![GDScript](https://img.shields.io/badge/GDScript-Game%20Logic-478CBF)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-Local%20AI-black)
![Qwen](https://img.shields.io/badge/Qwen2.5-3B-615CED)
![Tests](https://img.shields.io/badge/AI%20Tests-205%20Passed-brightgreen)
![Status](https://img.shields.io/badge/Status-In%20Development-orange)

## 📖 Overview

Match-3 Duel is a competitive multiplayer turn-based
puzzle and strategy game developed using Godot Engine.

Two players compete on a shared elemental board,
matching tiles to attack, defend, restore health,
generate mana, and activate special abilities.

The project combines strategic gameplay, multiplayer
communication, and a locally hosted hybrid AI companion
designed to provide interactive game assistance and
personalized post-match performance analysis.

## ✨ Core Features

### Gameplay

- Turn-based 1v1 multiplayer.
- Shared 8×8 Match-3 board.
- Five elemental tile types.
- Element-based combat mechanics.
- Health, shield, and mana systems.
- Special attacks.
- Turn timers and round management.
- Match results and performance statistics.

### Multiplayer

- Real-time game state synchronization.
- Authoritative gameplay architecture.
- Player action synchronization.
- Consistent match results across clients.

### Artificial Intelligence

- Interactive game assistant.
- Knowledge-grounded game explanations.
- Deterministic combat and resource calculations.
- Input and output guardrails.
- Competitive fairness restrictions.
- Personalized post-match analysis.
- Constrained evidence selection.
- Dynamic JSON schema generation.
- Contextual evidence validation.
- Automatic deterministic fallback.
- Local inference without external AI API keys.

### Optional Future Features

- Strategy assistance in practice mode.
- Voice interaction.

Core gameplay and multiplayer features represent
the intended project scope. Final integration and
verification are ongoing.

## 🧠 Hybrid AI System

The AI backend combines a locally hosted Qwen2.5:3B
language model with deterministic software components.

Rather than relying entirely on unrestricted language
model generation, the system separates numerical
calculations, factual evidence, model inference,
validation, and feedback construction.

### Game Assistant

Provides explanations of game rules, elemental
mechanics, combat systems, and supported calculations.

### Post-Match Analysis

Calculates performance metrics from recorded match
statistics and uses constrained evidence selection
to generate grounded performance feedback.

The AI backend operates independently of authoritative
gameplay logic and does not modify the game state.

For detailed information, see:

[AI System Architecture](docs/ai-architecture.md)

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Game Engine | Godot 4.x |
| Game Logic | GDScript |
| User Interface | Godot Control Nodes |
| Multiplayer | ENet / RPC |
| AI Backend | Python 3.12 |
| API Framework | FastAPI |
| ASGI Server | Uvicorn |
| Language Model | Qwen2.5:3B |
| Local AI Runtime | Ollama |
| Custom Model | match3-assistant |
| Knowledge Base | JSON |
| Data Validation | Pydantic |
| Communication | REST / JSON |
| Testing | Pytest |
| Version Control | Git & GitHub |

## 🏗️ System Architecture

```mermaid
flowchart TD
    P1[Player 1] --> G[Godot Game]
    P2[Player 2] --> G

    G <--> M[Multiplayer Synchronization]
    G --> GL[Authoritative Game Logic]
    G --> UI[Game User Interface]

    UI <-->|REST / JSON| API[FastAPI AI Backend]

    API --> C[Game Assistant]
    API --> A[Post-Match Analysis]

    C --> K[Game Knowledge]
    C --> D[Deterministic Calculations]
    C <--> L[Local Qwen Model]

    A --> PM[Performance Metrics]
    PM --> E[Evidence Catalog]
    E --> S[Constrained Evidence Selection]
    S <--> L
    S --> V[Selection Validation]
    V --> F[Grounded Feedback]
    V -->|Invalid selection| B[Automatic Fallback]
    S -->|Inference failure| B
```

The diagram represents the intended integrated
system architecture.

The AI backend is implemented and tested independently.
End-to-end Godot integration remains pending.

## 📁 Project Structure

```text
match3-duel-ai-game/
├── godot-game/
├── ai-backend/
│   ├── knowledge/
│   ├── models/
│   ├── prompts/
│   ├── routes/
│   ├── services/
│   ├── tests/
│   ├── .env.example
│   ├── main.py
│   ├── Modelfile
│   ├── requirements.txt
│   ├── requirements.lock.txt
│   └── README.md
├── docs/
│   ├── game-design.md
│   ├── game-state-contract.md
│   ├── api-contract.md
│   ├── ai-architecture.md
│   ├── ai-evaluation.md
│   └── ai-godot-integration.md
├── .github/
├── .gitignore
└── README.md
```

## 👥 Development Team

| Member | Role |
|---|---|
| Raghad Sa'd Aldeen | UI/UX Designer |
| Raghad Zagha | GDScript Developer |
| Masa Atallah | Multiplayer Engineer |
| Rajaa Ayyash | AI Integration Engineer |

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Rajaa-Ayyash/match3-duel-ai-game.git
cd match3-duel-ai-game
```

Repository access is required.

### 2. Game Setup

Install Godot 4.x.

Import the Godot project from the godot-game
directory once the game project files are available.

Complete game setup instructions will be finalized
after team integration.

### 3. AI Backend Setup

The AI backend requires:

- Python 3.12.
- Ollama.
- Qwen2.5:3B.
- Project Python dependencies.

Detailed installation, model configuration,
execution, and testing instructions:

[AI Backend Setup Guide](ai-backend/README.md)

### 4. API Documentation

Once the AI backend is running:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health: http://127.0.0.1:8000/api/v1/health

## 🔌 AI API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Backend information |
| GET | /api/v1/health | Backend liveness |
| POST | /api/v1/chat | Game assistant |
| POST | /api/v1/analysis | Post-match analysis |

Complete request and response schemas:

[AI API Contract](docs/api-contract.md)

## 🧪 AI Testing and Evaluation

The AI subsystem has been evaluated using
automated tests, API integration tests,
manually reviewed assistant responses,
and real local-model inference.

| Evaluation Metric | Observed Result |
|---|---|
| Automated Tests | 205/205 passed |
| Analysis API Tests | 23/23 passed |
| Assistant Evaluation | 12/12 manually accepted |
| Post-Match Scenarios | 9/9 passed |
| Accepted LLM Selections | 8/8 |
| Observed LLM Acceptance Rate | 100% |
| Average LLM Analysis Time | 2.58 seconds |
| Unexpected Fallbacks | 0 |

These results were recorded during development
on December 16, 2026.

Post-match evaluation used synthetic gameplay
fixtures. Results do not guarantee equivalent
performance on other devices or unseen scenarios.

The AI test results do not represent testing
of the complete integrated game.

[Full AI Evaluation Report](docs/ai-evaluation.md)

## 📚 Documentation

| Document | Description |
|---|---|
| [Game Design](docs/game-design.md) | Gameplay design — pending final agreement |
| [Game State Contract](docs/game-state-contract.md) | Shared state definitions — pending final agreement |
| [AI Backend README](ai-backend/README.md) | Installation and execution |
| [AI API Contract](docs/api-contract.md) | REST API specifications |
| [AI Architecture](docs/ai-architecture.md) | AI system design and engineering decisions |
| [AI Evaluation](docs/ai-evaluation.md) | Testing methodology and observed results |
| [Godot AI Integration](docs/ai-godot-integration.md) | Reference client and integration instructions |

## 🔀 Development Workflow

| Branch | Purpose |
|---|---|
| main | Stable releases |
| develop | Team integration |
| feature/ui | User interface development |
| feature/game-logic | Core gameplay mechanics |
| feature/multiplayer | Multiplayer networking |
| feature/ai-integration | AI backend development |

All changes must be submitted through
Pull Requests.

Feature branches should be reviewed before
merging into develop.

The main branch is reserved for stable,
integrated versions.

## 📌 Project Status

| Component | Status |
|---|---|
| Game Design | In Development |
| User Interface | In Development |
| Core Gameplay | In Development |
| Multiplayer | In Development |
| AI Backend | Implemented |
| AI Game Assistant | Implemented |
| AI Post-Match Analysis | Implemented |
| AI Automated Testing | Passed |
| AI Documentation | Prepared |
| Godot AI Integration | Pending |
| End-to-End System Testing | Pending |

## 🔒 Security and Responsible AI

The AI subsystem is designed for local academic
development.

It does not require external AI API credentials
and does not control authoritative gameplay.

The language model is customized through prompting,
knowledge grounding, and runtime configuration,
rather than weight-based fine-tuning.

Application-level guardrails help restrict unrelated
requests and competitive move recommendations,
but are not a complete security boundary.

Production authentication, rate limiting, and
public deployment hardening are outside the
current project scope.

## 🎓 Academic Project

Developed as a collaborative university game
development project combining software engineering,
game development, multiplayer networking,
and applied artificial intelligence.

---

**Match-3 Duel — Strategy, Competition & Intelligence.**
