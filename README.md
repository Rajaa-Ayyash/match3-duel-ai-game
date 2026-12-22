<div align="center">

# Match-3 Duel

**Match the elements. Defeat your rival.**

A turn-based elemental puzzle combat game featuring single-player progression, networked multiplayer and Lumi, a local AI talking companion.

![Godot](https://img.shields.io/badge/Godot-4.x-478CBF?logo=godotengine&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![AI](https://img.shields.io/badge/AI-Local_Inference-7952B3)
![Tests](https://img.shields.io/badge/Backend_tests-1562_passed-brightgreen)
![Windows](https://img.shields.io/badge/Windows-x64-0078D4?logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-ARM64%20%7C%20Intel-333333?logo=apple&logoColor=white)

**[Official Game Website](https://rajaa-ayyash.github.io/match3-duel-ai-game/) · [Desktop Downloads](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases/tag/v1.0.0-rc.1) · [Release Notes](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases)**

<img src="docs/images/main-menu.png" alt="Match-3 Duel main menu" width="900">

</div>

## Download and Play

The desktop edition bundles the Godot game, animated launcher, local AI backend and supporting runtime components. The launcher retrieves missing AI dependencies and models during preparation; players do not need to install Python or configure a development environment manually.

### Desktop Downloads

| Platform | Architecture | Download |
|---|---|---|
| Windows 10 / 11 | x64 | [Download for Windows](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases/download/v1.0.0-rc.1/Match3Duel-Windows-x64.zip) |
| macOS 14 or newer | Apple Silicon (ARM64) | [Download for macOS — Apple Silicon](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases/download/v1.0.0-rc.1/Match3Duel-macOS-arm64.zip) |
| macOS 14 or newer | Intel (x86_64) | [Download for macOS — Intel](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases/download/v1.0.0-rc.1/Match3Duel-macOS-x86_64.zip) |

Current desktop release: [v1.0.0-rc.1](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases/tag/v1.0.0-rc.1), a release candidate available for testing.

1. Download the ZIP archive for your operating system and architecture.
2. Extract the complete archive on the intended operating system; do not run the launcher directly from the ZIP.
3. Open `Match3DuelLauncher.exe` on Windows or `Match3DuelLauncher.app` on macOS.
4. Click **Prepare game** and wait until the launcher completes preparation.
5. Click **Play Match-3 Duel**.

**First-time setup:** Internet access and several GB of free disk space are required to retrieve any missing AI models and runtimes. Previously downloaded files are reused when available. Once local setup is complete, AI inference does not require an external AI API.

The macOS builds are ad-hoc-signed academic distributions, not notarized applications. If macOS displays a security warning, consult the [macOS packaging guide](packaging/macos/README.md) and retain the operating system's security protections.

Visit the [official game website](https://rajaa-ayyash.github.io/match3-duel-ai-game/) for gameplay demonstrations, AI features, team information and platform-specific downloads.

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
- Animated desktop launcher with automated AI preparation, progress indicators, health checks and lifecycle management.
- Platform-specific desktop distributions for Windows and macOS (Apple Silicon and Intel).
- Cinematic, responsive project website with interactive sections, gameplay demos and direct download links.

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

Voice uses local speech models. The desktop launcher provisions missing speech dependencies and model files automatically; source-based development requires the setup described in the [setup guide](docs/setup-guide.md). Arabic transcription and synthesized speech quality may vary.

### AI Performance Analysis

After a completed match, recorded statistics are submitted to the analysis backend. The system computes metrics and uses validated evidence selection with a deterministic fallback to produce feedback.

- Match summary and swap performance.
- Strengths supported by actual gameplay statistics.
- Areas for improvement, including invalid moves and timeouts.
- A practical coaching recommendation for future matches.

<img src="docs/images/performance-analysis.png" alt="Completed match statistics and personalized AI performance analysis" width="900">

See the [AI architecture](docs/ai-architecture.md) and [AI evaluation](docs/ai-evaluation.md) for implementation details and evaluation evidence.

## Automatic Desktop Launcher

The standalone launcher provides a shared animated interface for Windows and macOS. It coordinates the existing game and AI components rather than replacing their gameplay or inference logic.

### Preparation and Service Lifecycle

| Step | Responsibility |
|---|---|
| 1. Validate game and voice runtime | Locate the packaged Godot game and Piper worker |
| 2. Prepare Ollama | Locate or provision the local inference runtime |
| 3. Prepare Lumi | Obtain the base model and create or verify the custom assistant model |
| 4. Prepare speech recognition | Locate or provision whisper.cpp |
| 5. Prepare voice models | Retrieve missing Whisper and Piper model files |
| 6. Start the backend | Launch the packaged FastAPI service and wait for readiness |
| 7. Warm up AI | Prepare the local model for inference |
| 8. Verify services | Confirm readiness before enabling the Play button |

The launcher displays progress and errors, exposes application logs, reuses existing downloads and manages the lifetime of its own subprocesses. Closing the game triggers cleanup of launcher-managed services without intentionally terminating services that were already running independently.

### Desktop Packaging and CI/CD

- Windows x64: PyInstaller packages the Qt desktop launcher, AI backend and Piper worker alongside the Godot export.
- macOS: native builds use GitHub-hosted macOS runners for ARM64 and x86_64. The workflow validates the existing Godot export, packages the native runtime components and checks the resulting application bundle.
- Distribution: ZIP archives are published as [GitHub Release assets](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases/tag/v1.0.0-rc.1); the landing page links directly to these assets.
- Website: GitHub Pages hosts the static landing page independently of the local game and AI services.

See the [launcher development guide](README-LAUNCHER.md), [macOS packaging guide](packaging/macos/README.md) and [macOS build workflow](.github/workflows/build-macos.yml).

## System Architecture

```mermaid
flowchart LR
    Launcher[Desktop Launcher] -->|Launch and monitor| UI[Godot UI]
    Launcher -->|Provision and manage| LLM
    Launcher -->|Start and verify| API
    UI --> Solo[SoloMatch]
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

Gameplay rules and network synchronization are separate from the AI services. Lumi communicates asynchronously with the local backend through HTTP. The backend handles knowledge retrieval, supported calculations, response validation, speech processing and post-match analysis. The desktop launcher orchestrates dependency preparation, service readiness and the application lifecycle; the game retains its existing local HTTP integration.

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
| PySide6 / Qt WebEngine | Animated desktop launcher and native application window |
| PyInstaller | Packaging Python applications and runtime workers |
| HTML / CSS / JavaScript | Launcher interface and interactive game landing page |
| Git / GitHub | Version control and team collaboration |
| GitHub Actions | Native macOS builds and automated package validation |
| GitHub Releases / Pages | Desktop distribution and static website hosting |

## Getting Started — Development

The following instructions are for contributors running the project from source. Players should use the [desktop downloads](#download-and-play) above.

### Prerequisites

- Godot 4.x, Python 3.12 and Git.
- Ollama and the required local language model for source-based AI development.
- whisper.cpp, Piper and their model files if developing or testing voice interaction.
- PySide6 for developing the animated launcher (see `launcher/requirements-gui.txt`).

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
├── godot-game/              # Godot game, scenes, scripts and tests
├── ai-backend/              # AI API, knowledge, prompts and services
├── launcher/                # Preparation, service orchestration and GUI
│   └── ui/                  # Animated launcher interface and assets
├── packaging/
│   ├── windows/             # Windows PyInstaller specifications and build scripts
│   └── macos/               # Native macOS build scripts and smoke tests
├── landing/                 # Official website, assets and demonstrations
├── .github/
│   └── workflows/           # Automated macOS build workflow
├── docs/
│   └── images/              # Technical documentation and screenshots
├── README-LAUNCHER.md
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
| Windows launcher integration | Preparation, backend readiness, game launch and managed service cleanup verified on the development machine |
| Windows distribution | Native executable built and archive structure verified |
| macOS ARM64 | Native GitHub Actions build and automated package checks passed |
| macOS x86_64 | Native GitHub Actions build and automated package checks passed |
| Desktop release assets | All three ZIP archives published in the release candidate |
| Landing page | Published through GitHub Pages; platform-specific release links verified |

Recorded backend regression run: **December 18, 2026**. Desktop build and launcher integration checks: **December 22, 2026**.

The Windows checks used the development machine and existing local models; they do not establish fresh-machine compatibility. The successful macOS jobs performed automated package, native runtime and backend smoke checks, not full GUI, microphone or gameplay acceptance tests.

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
| [Desktop launcher](README-LAUNCHER.md) | Launcher interface and development setup |
| [macOS packaging](packaging/macos/README.md) | Native build configuration and acceptance checks |
| [macOS CI workflow](.github/workflows/build-macos.yml) | Automated architecture-specific builds |
| [Official website](https://rajaa-ayyash.github.io/match3-duel-ai-game/) | Game demonstrations and download links |
| [Desktop release](https://github.com/Rajaa-Ayyash/match3-duel-ai-game/releases/tag/v1.0.0-rc.1) | Packaged desktop archives |

## Development Team

| Member | Role | Contributions |
|---|---|---|
| Raghad Sa'd Aldeen | UI/UX Designer | Game interface, visual design, gameplay screens, level selection, animations and audio. |
| Raghad Zagha | GDScript Developer | Core gameplay logic, board mechanics, combat system, turn management and game statistics. |
| Masa Atallah | Multiplayer Engineer | Network architecture, host/join functionality, RPC communication, game state synchronization and multiplayer session management. |
| **Rajaa Ayyash** | **AI & System Integration Engineer** | Local AI architecture and backend development; bilingual text and voice interaction; performance analysis; Godot and cross-component integration; **automatic desktop launcher, AI runtime provisioning, Windows/macOS packaging, CI/CD, official landing page, release management and deployment**. |

### System Integration & Technical Coordination

Additional responsibilities led by Rajaa Ayyash included:

- Integrating team-developed components and resolving merge conflicts.
- Connecting multiplayer networking to the actual gameplay and combat mechanics.
- Integrating AI functionality and performance analysis into both single-player and multiplayer modes.
- Managing the GitHub repository, branch structure and integrated releases.
- Conducting end-to-end integration testing and troubleshooting.
- Preparing comprehensive technical documentation, architecture diagrams, API specifications, setup guides and evaluation reports.
- **Designing and implementing the animated desktop launcher**, including interprocess coordination, service health checks, progress feedback, logging and automatic cleanup.
- **Automating AI dependency and model provisioning** for Ollama, Qwen, whisper.cpp and Piper.
- **Packaging and distributing the desktop game** on Windows x64 and native macOS ARM64/x86_64.
- **Implementing automated macOS build and validation workflows** through GitHub Actions.
- **Designing and developing the official animated, responsive game landing page**, integrating gameplay and AI demonstrations and platform-specific downloads.
- **Managing GitHub Releases and deploying the official game website** through GitHub Pages.

## Development Workflow

`develop` is the integration branch; `main` is reserved for reviewed releases. Feature branches correspond to UI, game logic, multiplayer, AI integration and the automatic launcher. The `gh-pages` branch publishes the contents of `landing/` through GitHub Pages. Desktop ZIPs are distributed via GitHub Releases rather than committed as large binary files. Keep `.env`, downloaded models, local environments and generated build outputs outside version control.

## Known Limitations

- Natural-language interpretation is not universally reliable, particularly for ambiguous questions.
- Arabic speech recognition and synthesis quality remain limited.
- Multiplayer was manually verified on two localhost clients; cross-device compatibility is not established by that test.
- The first desktop preparation requires internet access, several GB of free storage and sufficient hardware resources for local inference. The launcher provisions missing dependencies and model files; source-based setup requires manual configuration.
- Windows distribution has been exercised on the development machine; independent clean-machine verification is not yet established.
- Both macOS native builds passed automated checks, but end-to-end acceptance on physical Macs, including GUI gameplay and microphone use, remains to be completed. The desktop release is therefore a release candidate.
- macOS academic builds are ad-hoc-signed rather than notarized; see the packaging guide for platform-specific security and distribution considerations.
- The current implementation uses Ollama, not NobodyWho; acceptance of this substitution for the course requirement remains to be confirmed.
- The backend is intended for local academic use, not public deployment.

---

<div align="center">

**Match-3 Duel — Academic Game Development Project**

</div>
