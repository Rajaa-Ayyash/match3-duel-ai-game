# Match-3 Duel

![Godot](https://img.shields.io/badge/Godot-4.x-478CBF) ![Python](https://img.shields.io/badge/Python-3.12-3776AB) ![Tests](https://img.shields.io/badge/Backend_tests-1562_passed-brightgreen)

A turn-based elemental puzzle combat game with single-player progression, networked duels and Lumi, a local AI talking companion.

## Features

- Shared 8×8 board, five elements, health, shield, mana and special attacks.
- Three single-player difficulty levels, unlock progression and stars.
- Host/join multiplayer, synchronized combat, match results and rematches.
- English and Arabic text chat, supported deterministic calculations and continuous voice conversation with Lumi.
- Personalized post-match feedback based on recorded gameplay statistics.
- Local inference using Qwen2.5:3B via Ollama, whisper.cpp and Piper; no external AI API key.

## Architecture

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

## Getting started

Clone the private repository (access required) and select the integrated branch:

```powershell
git clone https://github.com/Rajaa-Ayyash/match3-duel-ai-game.git
cd match3-duel-ai-game
git switch develop
```

Follow the [setup guide](docs/setup-guide.md) to install the local AI dependencies and launch the backend. Import `godot-game/project.godot` in Godot and press F5. Voice requires additional local model files.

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

## Development team

| Member | Role |
|---|---|
| Raghad Sa'd Aldeen | UI/UX Designer |
| Raghad Zagha | GDScript Developer |
| Masa Atallah | Multiplayer Engineer |
| Rajaa Ayyash | AI Integration Engineer |

## Verification and limitations

The latest recorded backend run on December 18, 2026 passed 1,562 tests with one deprecation warning. A completed single-player match, a two-client localhost multiplayer match, rematch and voice interaction were manually exercised. These checks do not establish universal AI accuracy or cross-device networking compatibility. Arabic speech quality and natural-language interpretation remain limited. The current implementation uses Ollama, not NobodyWho; acceptance of this substitution for the course requirement remains to be confirmed.

`develop` is the integration branch; `main` is reserved for reviewed releases. Feature branches correspond to UI, game logic, multiplayer and AI integration. Keep `.env`, downloaded models and local environments outside version control. The API is intended for local academic use, not public deployment.
