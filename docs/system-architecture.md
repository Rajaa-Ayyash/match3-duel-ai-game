# System architecture

Godot owns gameplay, presentation and multiplayer. Python owns AI assistance only. The local model is not an authoritative game engine.

```mermaid
flowchart TD
    Menu --> SoloMatch
    Menu --> Lobby
    Lobby --> NetworkManager
    NetworkManager --> RealMatch
    RealMatch --> MatchRules
    SoloMatch --> MatchRules
    SoloMatch --> GameplayUI
    NetworkManager --> NetworkBridge --> GameplayUI
    GameplayUI --> AIController --> AIClient
    AIClient --> FastAPI
    FastAPI --> Ollama
    FastAPI --> Whisper
    FastAPI --> Piper
```

| Component | Responsibility |
|---|---|
| `scripts/core/match_rules.gd` | Shared board and combat rules |
| `scripts/core/solo_match.gd` | Single-player lifecycle and opponent |
| `scripts/network/RealMatch.gd` | Real multiplayer rule callbacks |
| `scripts/network/NetworkManager.gd` | Host authority and state distribution |
| `scripts/ui/network_bridge.gd` | Network-to-UI adaptation |
| `scripts/ai/` | HTTP, conversation, voice, telemetry adaptation |
| `ai-backend/` | Validation, knowledge, inference and feedback |

The repository also retains separate core modules and a mock networking demo. The main UI runtime uses the shared MatchRules path described above. The mock demo is not the real multiplayer match.

Default AI deployment is loopback HTTP on port 8000; Ollama listens locally on 11434. Multiplayer transport is ENet/RPC, independent of AI HTTP requests. Each device can run its own local AI backend. Cross-device deployment remains unverified.
