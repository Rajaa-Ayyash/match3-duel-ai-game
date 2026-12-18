# Match-3 Duel — AI API Contract

## 1. Overview

This document defines the REST API contract between
the Godot game client and the Match-3 Duel AI backend.

| Property | Value |
|---|---|
| API Version | 1.0.0 |
| Protocol | HTTP |
| Data Format | JSON |
| Base URL | http://127.0.0.1:8000 |
| API Prefix | /api/v1 |
| Authentication | None (local development) |
| AI Runtime | Local Ollama |

All POST requests must include:

Content-Type: application/json

## 2. Available Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Backend information |
| GET | /api/v1/health | Backend liveness |
| POST | /api/v1/chat | Game assistant |
| POST | /api/v1/analysis | Post-match analysis |

## 3. Health Check

### Endpoint

GET /api/v1/health

### Request

No request body is required.

### Successful Response — HTTP 200

```json
{
  "status": "healthy",
  "service": "Match-3 Duel AI Backend",
  "version": "1.0.0"
}
```

This endpoint confirms that the FastAPI backend
is running.

It does not guarantee that Ollama or the language
model is available.

## 4. Game Assistant

### Endpoint

POST /api/v1/chat

### Request Schema

| Field | Type | Required | Constraints |
|---|---|---|---|
| question | string | Yes | 1–500 characters |
| history | array | No | Up to 10 user/assistant messages; content 1–4000 characters each |

### Example Request

```json
{
  "question": "How does the special attack work?"
}
```

### Successful Response — HTTP 200

```json
{
  "answer": "A special attack costs 20 mana and deals 15 normal damage."
}
```

### Response Schema

| Field | Type | Description |
|---|---|---|
| answer | string | Assistant response |

Natural language responses may vary.

### Assistant Responsibilities

- Explain game rules and mechanics.
- Explain elemental tile effects.
- Explain combat and resource systems.
- Answer supported calculation questions.
- Restrict unrelated requests.
- Reject prohibited competitive move recommendations.

The assistant does not modify the game state.

### Error Responses

| Status Code | Meaning |
|---|---|
| 422 | Invalid request |
| 503 | AI assistant temporarily unavailable |

Example HTTP 503 response:

```json
{
  "detail": "AI assistant is temporarily unavailable."
}
```

## 5. Post-Match Analysis

### Endpoint

POST /api/v1/analysis

This endpoint analyzes a completed match from
the perspective of one player.

It must be called after match completion using
recorded gameplay statistics.

### Request Schema

| Field | Type | Constraints |
|---|---|---|
| result | string | win, loss, or draw |
| rounds_played | integer | 0–30 |
| duration_seconds | integer | Non-negative |
| player | object | PlayerState |
| opponent | object | PlayerState |
| statistics | object | PlayerStatistics |

All fields are required.

### PlayerState

| Field | Type | Constraints |
|---|---|---|
| health | integer | 0–100 |
| shield | integer | 0–30 |
| mana | integer | 0–30 |
| score | integer | Non-negative |

### PlayerStatistics

| Field | Type | Description |
|---|---|---|
| turns_played | integer | Completed player turns, 0–30 |
| valid_moves | integer | Successful tile swaps |
| invalid_moves | integer | Unsuccessful swap attempts |
| damage_dealt | integer | Recorded damage dealt |
| damage_received | integer | Recorded damage received |
| healing_received | integer | Recorded healing received |
| shield_gained | integer | Recorded shield gained |
| mana_gained | integer | Recorded mana gained |
| special_attacks_used | integer | Executed special attacks |
| timeouts | integer | Turns ended by timeout |
| tiles_matched | object | TileStatistics |

All numeric statistics must be non-negative.

### TileStatistics

| Field | Type | Description |
|---|---|---|
| fire | integer | Matched Fire tiles |
| water | integer | Matched Water tiles |
| nature | integer | Matched Nature tiles |
| lightning | integer | Matched Lightning tiles |
| magic | integer | Matched Magic tiles |

All tile counts must be non-negative integers.

### Example Request

The following is a synthetic API evaluation fixture,
not a verified recording of an actual match.

```json
{
  "result": "win",
  "rounds_played": 24,
  "duration_seconds": 900,
  "player": {
    "health": 42,
    "shield": 10,
    "mana": 8,
    "score": 84
  },
  "opponent": {
    "health": 0,
    "shield": 0,
    "mana": 12,
    "score": 67
  },
  "statistics": {
    "turns_played": 24,
    "valid_moves": 19,
    "invalid_moves": 4,
    "damage_dealt": 126,
    "damage_received": 82,
    "healing_received": 24,
    "shield_gained": 18,
    "mana_gained": 68,
    "special_attacks_used": 3,
    "timeouts": 2,
    "tiles_matched": {
      "fire": 23,
      "water": 9,
      "nature": 12,
      "lightning": 6,
      "magic": 34
    }
  }
}
```

### Successful Response — HTTP 200

```json
{
  "result": "win",
  "metrics": {
    "total_tiles_matched": 84,
    "move_accuracy": 82.61,
    "average_damage_per_round": 5.25,
    "average_tiles_per_move": 4.42,
    "timeout_rate": 8.33,
    "dominant_element": "magic"
  },
  "analysis_source": "llm",
  "summary": "You won the match. You completed 19 valid swaps out of 23 swap attempts.",
  "strengths": [
    "You matched 84 tiles.",
    "You dealt 126 damage.",
    "You used 3 special attacks."
  ],
  "areas_for_improvement": [
    "You made 4 invalid swaps.",
    "You experienced 2 turn timeouts."
  ],
  "recommendation": "Check whether a swap creates a valid horizontal or vertical match before performing it."
}
```

### Response Schema

| Field | Type | Description |
|---|---|---|
| result | string | Original match result |
| metrics | object | Calculated performance metrics |
| analysis_source | string | llm or fallback |
| summary | string | Match performance summary |
| strengths | array of strings | Up to 3 observations |
| areas_for_improvement | array of strings | Up to 3 improvement observations |
| recommendation | string | Performance recommendation |

### Performance Metrics

| Metric | Calculation |
|---|---|
| total_tiles_matched | Sum of all matched elemental tiles |
| move_accuracy | Valid moves / total swap attempts × 100 |
| average_damage_per_round | Damage dealt / rounds played |
| average_tiles_per_move | Total matched tiles / valid moves |
| timeout_rate | Timeouts / turns played × 100 |
| dominant_element | Element with the highest matched tile count |

Total swap attempts are calculated as:

valid_moves + invalid_moves

Metrics involving division return null when
the denominator is zero.

Calculated ratios are rounded to two decimal places.

The dominant_element field supports:

- fire
- water
- nature
- lightning
- magic
- mixed
- none

A tie between the highest non-zero tile counts
returns mixed.

Zero matched tiles returns none.

### Analysis Source

#### llm

The local language model successfully selected
and prioritized available evidence identifiers.

The final feedback was constructed from
validated evidence.

#### fallback

Deterministic feedback was generated without
a successful LLM selection.

Fallback may occur when:

- Ollama is unavailable.
- The model request fails.
- The model returns invalid structured output.
- Evidence selection fails contextual validation.
- No gameplay activity was recorded.

Both sources use the same response schema.

The client must support both sources.

### Validation Rules

The following consistency rules are enforced:

```text
valid_moves + special_attacks_used + timeouts
= turns_played
```

```text
turns_played <= rounds_played
```

Invalid swaps do not count as completed turns.

All analysis request objects use strict validation.

Unexpected fields, invalid types, missing required
fields, and out-of-range values are rejected.

The backend does not currently verify every possible
gameplay consistency rule or independently replay
the match.

### Error Responses

| Status Code | Meaning |
|---|---|
| 422 | Invalid request or inconsistent statistics |
| 503 | Match analysis temporarily unavailable |

Example HTTP 422 response for inconsistent statistics:

```json
{
  "detail": "Completed actions must equal player turns."
}
```

Schema validation errors may return a structured
list of validation details instead of a string.

Example HTTP 503 response:

```json
{
  "detail": "Match analysis is temporarily unavailable."
}
```

Model failure alone normally triggers fallback
rather than HTTP 503.

## Voice endpoints

| Method | Path | Request | Response |
|---|---|---|---|
| POST | `/api/v1/voice/transcribe` | Raw PCM16 WAV; language query `en` or `ar` | JSON `text`, `language` |
| POST | `/api/v1/voice/synthesize` | JSON `text`, `language` (`auto`, `en`, `ar`) | `audio/wav` |

Audio limit: 30 seconds and 6 MiB by default; synthesis text limit: 4000 characters. Voice must be enabled and local executables/models configured. Invalid input may return 422, oversized audio 413, busy service 429, unavailable service 503. Consult live Swagger/OpenAPI for exact current validation.

## 6. Godot Client Responsibilities

The Godot client is responsible for:

- Recording gameplay statistics.
- Maintaining authoritative game state.
- Determining the final match result.
- Constructing the analysis request.
- Sending HTTP requests asynchronously.
- Handling successful and unsuccessful responses.
- Displaying assistant messages.
- Displaying post-match performance feedback.
- Handling nullable performance metrics.
- Supporting both LLM and fallback responses.

The AI backend does not determine the match winner,
execute moves, or modify multiplayer game state.

## 7. Request Timing

The game assistant may be called when the player
submits a question.

Post-match analysis should be requested once per
player perspective after the match ends.

The client should display a loading indicator
while awaiting AI responses.

The analysis service currently uses a 30-second
HTTPX timeout for its Ollama request.

The chat service currently uses a 120-second
HTTPX timeout for its Ollama request.

These are not guaranteed end-to-end response times.

## 8. Interactive API Documentation

Swagger UI:

http://127.0.0.1:8000/docs

ReDoc:

http://127.0.0.1:8000/redoc

OpenAPI specification:

http://127.0.0.1:8000/openapi.json

## 9. Integration Status

| Component | Status |
|---|---|
| Health Endpoint | Implemented |
| Game Assistant Endpoint | Implemented |
| Post-Match Analysis Endpoint | Implemented |
| Request Validation | Implemented |
| Evidence Selection | Implemented |
| Automatic Analysis Fallback | Implemented |
| API Integration Tests | Passed |
| Godot Client Integration | Implemented and manually exercised |
| Final Game State Alignment | Integrated; broader verification pending |

The API contract reflects the implemented AI backend.

Gameplay statistics and resource definitions must
be reviewed with the game logic and multiplayer
developers before final integration.
