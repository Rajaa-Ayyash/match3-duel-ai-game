# Multiplayer

The integrated lobby uses RealMatch callbacks and shared MatchRules rather than MockMatch. The host owns match state; clients request moves and receive state updates through NetworkManager and NetworkBridge.

```mermaid
sequenceDiagram
    participant C as Client
    participant H as Host
    participant R as MatchRules
    C->>H: Move request
    H->>R: Validate and resolve
    alt Valid action
        R-->>H: Updated board and combat state
        H->>C: Authoritative state and turn
    else Invalid action
        R-->>H: Rejection
        H->>C: Rejection and updated invalid-attempt count
    end
```

## Local verification

Launch two instances of the Godot project. Host in one, join using loopback in the other, ready both players and start. Verify board synchronization, turn ownership, combat, invalid swaps, timers, result perspective and rematch voting. Both players must agree to a rematch.

A complete 30-round localhost match was observed: player 1 won with 48 health and 159 score; player 2 had 35 health and 169 score. This demonstrates health-based victory despite lower score. Both clients displayed their own results and AI analysis; rematch restarted successfully. This is not evidence of WAN or separate-device testing. Disconnect-result telemetry has not been reverified after the real-match integration.
