# Godot AI integration

The integrated client uses `AIClient` Autoload and asynchronous HTTPRequest nodes. `ai_integration_controller.gd` manages conversation history, pending requests, match analysis and voice lifecycle. `voice_audio_service.gd` handles recording and playback; `lumi_avatar.gd` renders speaking/listening state. `gameplay.gd` hosts the interface. No new reference client needs to be installed.

```mermaid
sequenceDiagram
    participant U as Player
    participant G as Godot / Lumi
    participant A as FastAPI
    U->>G: Speech
    G->>A: WAV transcription request
    A-->>G: Transcript
    G->>A: Chat question and history
    A-->>G: Grounded answer
    G->>A: Synthesis request
    A-->>G: WAV audio
    G-->>U: Playback and avatar animation
    G->>G: Resume listening
```

Text chat uses the same assistant endpoint. Voice can be stopped; recording, playback and pending requests are cleaned up on exit. The microphone bus is muted to avoid direct monitoring; music and effects are temporarily muted during continuous voice. Match timers intentionally continue. The assistant has no authority over the board.

After a match, `match_analysis_adapter.gd` builds the local perspective payload and the controller requests analysis, caches the result and displays summary, strengths, improvements and recommendation. Both `llm` and `fallback` responses are supported. Network or validation errors are surfaced to the UI. The default backend is `http://127.0.0.1:8000`.

See [API contract](api-contract.md), [setup](setup-guide.md) and [testing](testing.md). The source scripts are the authoritative implementation; this guide intentionally avoids obsolete copy-paste client code.
