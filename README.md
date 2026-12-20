<div align="center">

# Match-3 Duel

**Match the elements. Defeat your rival.**

A turn-based elemental puzzle combat game featuring single-player progression, networked multiplayer and Lumi, a local AI talking companion.

![Godot](https://img.shields.io/badge/Godot-4.x-478CBF?logo=godotengine&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![AI](https://img.shields.io/badge/AI-Local_Inference-7952B3)
![Tests](https://img.shields.io/badge/Backend_tests-1562_passed-brightgreen)

<img src="docs/images/main-menu.png" alt="Match-3 Duel main menu" width="900">

</div>

## Overview

Match-3 Duel combines classic match-three puzzles with competitive elemental combat. Players share an 8×8 board, match gems to activate elemental effects, manage health, shield and mana, and compete to defeat their opponent.

The game integrates **Lumi**, a bilingual AI companion that explains mechanics, performs supported game calculations, interacts through text and voice, and provides personalized feedback after a match. AI inference runs locally without an external AI API key.

## Key Features

- Turn-based combat with five elemental gem types, cascades and special attacks.
- Three single-player difficulty levels with unlock progression and stars.
- Networked two-player matches with synchronized game state, ready checks and rematches.
- English and Arabic AI text conversations and local speech interaction.
- Deterministic calculations for supported combat and resource questions.
- Post-match performance analysis grounded in recorded gameplay statistics.
- Fantasy-inspired interface with elemental visuals, animations and audio.

## Gameplay

Players swap adjacent gems to create horizontal or vertical matches of at least three identical tiles. Each element has a distinct combat effect.

| Element | Color | Effect per matched tile |
|---|---|---|
| Fire | Red | 3 normal damage; shield absorbs damage first |
| Water | Blue | 2 shield points |
| Nature | Green | 2 health points |
| Lightning | Yellow | 2 direct damage, bypassing shield |
| Magic | Purple | 2 mana points |

Health, shield and mana are capped at 100, 30 and 30 respectively. A special attack consumes 20 mana, deals 15 normal damage and replaces the regular swap action for that turn. Matches last up to 30 rounds; victory is determined by combat outcomes rather than score alone.

<img src="docs/images/single-player.png" alt="Elemental combat board and player resources" width="900">

See the [game design guide](docs/game-design.md) for detailed rules.

## Game Modes

<img src="docs/images/game-modes.png" alt="Single-player and two-player mode selection" width="900">

### Single Player

Challenge computer-controlled opponents across three difficulty levels. Progression unlocks subsequent levels, with stars reflecting performance.

| Level | Arena | Difficulty | Turn limit |
|---|---|---|---:|
| 1 | Moonlit Grove | Easy | 30 seconds |
| 2 | Ember Keep | Medium | 20 seconds |
| 3 | Storm Citadel | Hard | 15 seconds |

<img src="docs/images/level-selection.png" alt="Three difficulty levels and unlock progression" width="900">

### Multiplayer

Two players can host or join a network session, mark themselves ready and begin a shared match. The host validates actions and distributes the authoritative game state. Each client displays the match from its own player's perspective.

| Host / Join | Ready Lobby |
|---|---|
| <img src="docs/images/multiplayer-connection.png" alt="Host and join screens" width="440"> | <img src="docs/images/multiplayer-lobby.png" alt="Both players ready" width="440"> |

Both clients receive synchronized board, resource, turn and match-result updates. Players can request a rematch after completion.

<img src="docs/images/multiplayer-gameplay.png" alt="Two synchronized multiplayer clients with different player perspectives" width="900">

See the [multiplayer documentation](docs/multiplayer.md) for networking and validation details.

## Lumi — AI Talking Companion

Lumi is an in-game assistant designed to help players understand Match-3 Duel without taking control of the game. It combines local language-model inference, curated game knowledge, deterministic calculations and scope and fairness guardrails.

<img src="docs/images/lumi-chat-interface.png" alt="Lumi conversation interface" width="900">

### Bilingual Text Interaction

Players can ask questions in English or Arabic about elemental effects, combat rules, resources and supported numerical scenarios. Calculations use game rules rather than relying solely on language-model arithmetic.

| English | Arabic |
|---|---|
| <img src="docs/images/lumi-chat-en.png" alt="English fire damage calculation" width="440"> | <img src="docs/images/lumi-chat-ar.png" alt="Arabic lightning damage calculation" width="440"> |

Lumi is designed to refuse unrelated questions and requests for specific competitive moves. The turn timer continues while the assistant is open.

### Voice Conversation

Lumi supports microphone input, speech transcription, synthesized replies and continuous voice interaction. The interface indicates when Lumi is speaking and provides controls to start or end a voice session.

```mermaid
flowchart LR
    A[Microphone] --> B[whisper.cpp]
    B --> C[AI response pipeline]
    C --> D[Piper TTS]
    D --> E[Lumi audio playback]
```

<img src="docs/images/lumi-voice.png" alt="Lumi speaking during a continuous voice conversation" width="900">

Voice requires separately installed local speech models. Arabic transcription and synthesized speech quality may vary.

### AI Performance Analysis

After a completed match, recorded statistics are submitted to the analysis backend. The system computes metrics and uses validated evidence selection with a deterministic fallback to produce feedback.

- Match summary and swap performance.
- Strengths supported by actual gameplay statistics.
- Areas for improvement, including invalid moves and timeouts.
- A practical coaching recommendation for future matches.

<img src="docs/images/performance-analysis.png" alt="Completed match statistics and personalized AI performance analysis" width="900">

See the [AI architecture](docs/ai-architecture.md) and [AI evaluation](docs/ai-evaluation.md) for implementation details and evaluation evidence.

## System Architecture

```mermaid
flowchart LR
    UI[Godot UI] --> Solo[SoloMatch]
    UI --> Net[NetworkManager]
    Net --> Real[RealMatch]
    Solo --> Rules[MatchRules]
    Real --> Rules
    UI --> Lumi[Lumi / AIClient]
    Lumi <-->|HTTP| API[FastAPI]
    API --> LLM[Ollama / Qwen]
    API --> STT[whisper.cpp]
    API --> TTS[Piper]
    API --> Logic[Knowledge, calculations, analysis]
```

Gameplay rules and network synchronization are separate from the AI services. Lumi communicates asynchronously with the local backend through HTTP. The backend handles knowledge retrieval, supported calculations, response validation, speech processing and post-match analysis.

## Technology Stack

| Technology | Purpose |
|---|---|
| Godot 4.x / GDScript | Game engine, UI, combat and networking |
| Python 3.12 / FastAPI | Local AI backend and HTTP interfaces |
| Ollama / Qwen2.5:3B | Local language-model inference |
| whisper.cpp | Local speech-to-text |
| Piper | Local text-to-speech |
| JSON / Pydantic | Game knowledge, structured data and validation |
| pytest | Backend regression testing |
| Git / GitHub | Version control and team collaboration |

## Getting Started

### Prerequisites

- Godot 4.x and Python 3.12.
- Git and access to this private repository.
- Ollama and the required local language model.
- Optional whisper.cpp and Piper installations for voice interaction.

### 1. Clone the repository

```powershell
git clone https://github.com/Rajaa-Ayyash/match3-duel-ai-game.git
cd match3-duel-ai-game
git switch develop
```

### 2. Configure and start the AI backend

Follow the [setup guide](docs/setup-guide.md) and [backend README](ai-backend/README.md) to install dependencies, configure the environment and prepare the local model.

From the repository root, after completing setup:

```powershell
cd ai-backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 3. Launch the game

Import `godot-game/project.godot` into Godot, open the project and press **F5**. For a localhost multiplayer session, launch two game instances and join the host using `127.0.0.1`.

## Repository Structure

```text
match3-duel-ai-game/
├── godot-game/          # Game project, scenes, scripts and tests
├── ai-backend/          # AI API, knowledge, prompts, services and tests
├── docs/                # Technical documentation
│   └── images/          # Gameplay and feature screenshots
└── README.md
```

## Testing & Evaluation

| Verification | Recorded result |
|---|---|
| Backend regression suite | 1,562 passed; one deprecation warning |
| Single-player gameplay | Completed match manually exercised |
| Multiplayer | Completed two-client localhost match |
| Rematch | Manually exercised |
| Voice interaction | Manually exercised |

Latest recorded backend test run: **December 18, 2026**.

Run the backend regression suite from the repository root after setup:

```powershell
cd ai-backend
.\.venv\Scripts\python.exe -m pytest -q
```

Automated regression results do not establish universal natural-language accuracy. See [testing](docs/testing.md) and [AI evaluation](docs/ai-evaluation.md) for scope and limitations.

## Documentation

| Guide | Purpose |
|---|---|
| [Game design](docs/game-design.md) | Rules and progression |
| [System architecture](docs/system-architecture.md) | Runtime components |
| [Game state contract](docs/game-state-contract.md) | State and telemetry |
| [Multiplayer](docs/multiplayer.md) | Networking and validation |
| [AI architecture](docs/ai-architecture.md) | Hybrid inference and voice |
| [Godot AI integration](docs/ai-godot-integration.md) | Client lifecycle |
| [API contract](docs/api-contract.md) | HTTP interfaces |
| [AI evaluation](docs/ai-evaluation.md) | Historical and current evidence |
| [Testing](docs/testing.md) | Regression and manual checks |
| [Setup](docs/setup-guide.md) | Installation and troubleshooting |
| [Backend README](ai-backend/README.md) | Backend commands |

## Development Team

| Member | Role | Contributions |
|---|---|---|
| Raghad Sa'd Aldeen | UI/UX Designer | Game interface, visual design, gameplay screens, level selection, animations and audio. |
| Raghad Zagha | GDScript Developer | Core gameplay logic, board mechanics, combat system, turn management and game statistics. |
| Masa Atallah | Multiplayer Engineer | Network architecture, host/join functionality, RPC communication, game state synchronization and multiplayer session management. |
| **Rajaa Ayyash** | **AI & System Integration Engineer** | Local AI architecture, backend development, bilingual chatbot, voice interaction, performance analysis, Godot integration, cross-component integration, repository management, testing and technical documentation. |

### System Integration & Technical Coordination

In addition to designing and developing the AI subsystem, **Rajaa Ayyash led the overall system integration**, combining the user interface, core gameplay, multiplayer networking and AI services into a unified, functional game.

Her additional responsibilities included:

- Integrating team-developed components and resolving merge conflicts.
- Connecting multiplayer networking to the actual gameplay and combat mechanics.
- Integrating AI functionality and performance analysis into both single-player and multiplayer modes.
- Managing the GitHub repository, branch structure and integrated releases.
- Conducting end-to-end integration testing and troubleshooting.
- Preparing comprehensive technical documentation, architecture diagrams, API specifications, setup guides and evaluation reports.

## Development Workflow

`develop` is the integration branch; `main` is reserved for reviewed releases. Feature branches correspond to UI, game logic, multiplayer and AI integration. Keep `.env`, downloaded models and local environments outside version control.

## Known Limitations

- Natural-language interpretation is not universally reliable, particularly for ambiguous questions.
- Arabic speech recognition and synthesis quality remain limited.
- Multiplayer was manually verified on two localhost clients; cross-device compatibility is not established by that test.
- Local AI and voice services require separate runtime dependencies and model files.
- The current implementation uses Ollama, not NobodyWho; acceptance of this substitution for the course requirement remains to be confirmed.
- The backend is intended for local academic use, not public deployment.

---

<div align="center">

**Match-3 Duel — Academic Game Development Project**

</div>
