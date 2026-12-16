
# Match-3 Duel — Godot AI Integration Guide

## 1. Purpose

This document describes how the Godot game client
should communicate with the Match-3 Duel AI backend.

It covers:

- Backend configuration.
- HTTP communication.
- Game assistant integration.
- Post-match analysis integration.
- Gameplay statistics collection.
- Response handling.
- Error handling.
- Team responsibilities.
- Integration acceptance criteria.

The GDScript examples are reference implementations
and must be adapted to the final Godot project.

End-to-end integration remains pending.

## 2. Prerequisites

- Godot 4.x.
- Python AI backend configured and running.
- Ollama installed and running.
- match3-assistant model available.
- Access to the final game state and match statistics.

Backend installation instructions:

[AI Backend README](../ai-backend/README.md)

Complete API schemas:

[AI API Contract](api-contract.md)

## 3. Backend Configuration

Default backend URL:

http://127.0.0.1:8000

Available AI endpoints:

| Method | Endpoint |
|---|---|
| GET | /api/v1/health |
| POST | /api/v1/chat |
| POST | /api/v1/analysis |

The default loopback address requires the backend
to run on the same machine as the Godot client.

For multiplayer testing on separate devices,
each client may run its own local AI backend.

A shared backend is another possible deployment
option, but requires additional network configuration
and appropriate security controls.

The final deployment topology must be agreed
upon by the development team.

## 4. Recommended Godot Architecture

The following structure is proposed:

```text
godot-game/
└── scripts/
    └── ai/
        └── ai_client.gd
```

The AI client should centralize HTTP communication
between the Godot game and the Python backend.

Recommended responsibilities:

- Configure the backend URL.
- Send asynchronous HTTP requests.
- Serialize request dictionaries into JSON.
- Parse JSON responses.
- Handle network and HTTP errors.
- Notify UI components through signals.

The AI client may be registered as an Autoload
singleton named AIClient.

The final file location should follow the
Godot team's existing project conventions.

## 5. Reference AI Client

Create a script named ai_client.gd.

```gdscript
extends Node

signal chat_completed(answer: String)
signal analysis_completed(data: Dictionary)
signal health_completed(available: bool)
signal request_failed(operation: String, message: String)

var base_url: String = "http://127.0.0.1:8000"

var chat_http: HTTPRequest
var analysis_http: HTTPRequest
var health_http: HTTPRequest

var chat_busy: bool = false
var analysis_busy: bool = false
var health_busy: bool = false


func _ready() -> void:
    chat_http = HTTPRequest.new()
    analysis_http = HTTPRequest.new()
    health_http = HTTPRequest.new()

    add_child(chat_http)
    add_child(analysis_http)
    add_child(health_http)

    chat_http.timeout = 150.0
    analysis_http.timeout = 45.0
    health_http.timeout = 5.0

    chat_http.request_completed.connect(
        _on_chat_completed
    )

    analysis_http.request_completed.connect(
        _on_analysis_completed
    )

    health_http.request_completed.connect(
        _on_health_completed
    )


func check_health() -> void:
    if health_busy:
        return

    health_busy = true

    var error = health_http.request(
        base_url + "/api/v1/health"
    )

    if error != OK:
        health_busy = false
        health_completed.emit(false)


func send_question(question: String) -> void:
    if chat_busy:
        return

    question = question.strip_edges()

    if question.is_empty() or question.length() > 500:
        request_failed.emit(
            "chat",
            "Enter a question between 1 and 500 characters."
        )
        return

    chat_busy = true

    var headers = [
        "Content-Type: application/json"
    ]

    var payload = {
        "question": question
    }

    var error = chat_http.request(
        base_url + "/api/v1/chat",
        headers,
        HTTPClient.METHOD_POST,
        JSON.stringify(payload)
    )

    if error != OK:
        chat_busy = false
        request_failed.emit(
            "chat",
            "Unable to start the chat request."
        )


func analyze_match(payload: Dictionary) -> void:
    if analysis_busy:
        return

    analysis_busy = true

    var headers = [
        "Content-Type: application/json"
    ]

    var error = analysis_http.request(
        base_url + "/api/v1/analysis",
        headers,
        HTTPClient.METHOD_POST,
        JSON.stringify(payload)
    )

    if error != OK:
        analysis_busy = false
        request_failed.emit(
            "analysis",
            "Unable to start the analysis request."
        )


func _on_health_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:

    health_busy = false

    if result != HTTPRequest.RESULT_SUCCESS:
        health_completed.emit(false)
        return

    if response_code != 200:
        health_completed.emit(false)
        return

    var data = JSON.parse_string(
        body.get_string_from_utf8()
    )

    if not data is Dictionary:
        health_completed.emit(false)
        return

    health_completed.emit(
        data.get("status", "") == "healthy"
    )


func _on_chat_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:

    chat_busy = false

    var data = _parse_response(
        "chat",
        result,
        response_code,
        body
    )

    if data.is_empty():
        return

    var answer = data.get("answer")

    if not answer is String:
        request_failed.emit(
            "chat",
            "Invalid assistant response."
        )
        return

    chat_completed.emit(answer)


func _on_analysis_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:

    analysis_busy = false

    var data = _parse_response(
        "analysis",
        result,
        response_code,
        body
    )

    if data.is_empty():
        return

    var required_fields = [
        "result",
        "metrics",
        "analysis_source",
        "summary",
        "strengths",
        "areas_for_improvement",
        "recommendation"
    ]

    for field in required_fields:
        if not data.has(field):
            request_failed.emit(
                "analysis",
                "Incomplete analysis response."
            )
            return

    if not data["metrics"] is Dictionary:
        request_failed.emit(
            "analysis",
            "Invalid performance metrics."
        )
        return

    if not data["strengths"] is Array:
        request_failed.emit(
            "analysis",
            "Invalid strengths data."
        )
        return

    if not data["areas_for_improvement"] is Array:
        request_failed.emit(
            "analysis",
            "Invalid improvement data."
        )
        return

    analysis_completed.emit(data)


func _parse_response(
    operation: String,
    result: int,
    response_code: int,
    body: PackedByteArray
) -> Dictionary:

    if result != HTTPRequest.RESULT_SUCCESS:
        request_failed.emit(
            operation,
            "Unable to communicate with the AI backend."
        )
        return {}

    var data = JSON.parse_string(
        body.get_string_from_utf8()
    )

    if response_code != 200:
        var message = "HTTP error: " + str(response_code)

        if data is Dictionary:
            if data.get("detail") is String:
                message = data["detail"]

        request_failed.emit(operation, message)
        return {}

    if not data is Dictionary:
        request_failed.emit(
            operation,
            "Invalid JSON response."
        )
        return {}

    return data
```

Separate HTTPRequest nodes allow chat, health checks,
and analysis to operate independently.

Each operation prevents overlapping requests of
the same type.

These timeout values are proposed client settings,
not guaranteed backend response times.

## 6. Registering the AI Client

In the Godot editor:

1. Open Project Settings.
2. Navigate to Globals / Autoload.
3. Select ai_client.gd.
4. Set the singleton name to AIClient.
5. Add the Autoload entry.

The client can then be accessed from other
Godot scripts using AIClient.

## 7. Game Assistant Integration

### 7.1 Request Flow

The player enters a question in the chat interface.

The UI calls:

```gdscript
AIClient.send_question(question)
```

The AI client sends the question to:

POST /api/v1/chat

The returned answer is delivered through
the chat_completed signal.

### 7.2 Example UI Integration

```gdscript
extends Control

@onready var question_input = $QuestionInput
@onready var send_button = $SendButton
@onready var answer_label = $AnswerLabel


func _ready() -> void:
    AIClient.chat_completed.connect(
        _on_chat_completed
    )

    AIClient.request_failed.connect(
        _on_request_failed
    )

    send_button.pressed.connect(
        _on_send_pressed
    )


func _on_send_pressed() -> void:
    if AIClient.chat_busy:
        return

    var question = question_input.text.strip_edges()

    if question.is_empty():
        return

    send_button.disabled = true
    answer_label.text = "Thinking..."

    AIClient.send_question(question)


func _on_chat_completed(answer: String) -> void:
    answer_label.text = answer
    send_button.disabled = false


func _on_request_failed(
    operation: String,
    message: String
) -> void:

    if operation != "chat":
        return

    answer_label.text = message
    send_button.disabled = false
```

Node paths are illustrative and must be adapted
to the final chat interface.

### 7.3 UI Requirements

The chat interface should support:

- Question input.
- Send button.
- Loading indicator.
- Assistant response display.
- Network error messages.
- Empty-input prevention.
- Duplicate-request prevention.

The assistant must not pause or modify
authoritative gameplay.

Competitive match timers must continue
according to the game rules.

## 8. Gameplay Statistics Collection

The game logic must record player-specific
statistics throughout the match.

### Required Statistics

| Statistic | Recording Requirement |
|---|---|
| turns_played | Completed player turns |
| valid_moves | Successful tile swaps |
| invalid_moves | Unsuccessful swap attempts |
| damage_dealt | Recorded damage dealt |
| damage_received | Recorded damage received |
| healing_received | Recorded healing |
| shield_gained | Recorded shield generation |
| mana_gained | Recorded mana generation |
| special_attacks_used | Executed special attacks |
| timeouts | Turns ending by timeout |

The game must also record matched tile counts
for all five elemental tile types.

### Initial Statistics Structure

```gdscript
var statistics: Dictionary = {
    "turns_played": 0,
    "valid_moves": 0,
    "invalid_moves": 0,
    "damage_dealt": 0,
    "damage_received": 0,
    "healing_received": 0,
    "shield_gained": 0,
    "mana_gained": 0,
    "special_attacks_used": 0,
    "timeouts": 0,
    "tiles_matched": {
        "fire": 0,
        "water": 0,
        "nature": 0,
        "lightning": 0,
        "magic": 0
    }
}
```

Each player requires an independent
statistics dictionary.

### Event Recording Rules

| Gameplay Event | Statistics Update |
|---|---|
| Successful swap | Increment valid_moves |
| Invalid swap | Increment invalid_moves |
| Special attack executed | Increment special_attacks_used |
| Turn timeout | Increment timeouts |
| Completed turn | Increment turns_played once |
| Tile removal | Increment matching elemental count |
| Combat effect | Record corresponding resource change |

Statistics should be updated from authoritative
gameplay events, not visual animations.

Cascades must not be counted as additional
player swap actions.

Matched tiles should not be counted twice
within the same removal batch.

The following definitions require team agreement:

- Whether damage includes shield absorption.
- Whether overkill damage is counted.
- Whether healing represents attempted or
  effective health restoration.
- Whether shield and mana gains represent
  attempted or effective resource changes.
- How forfeits and interrupted turns are recorded.
- How match duration and rounds are measured.

These definitions must remain consistent
for both players.

## 9. Post-Match Analysis Integration

### 9.1 Match Completion

Post-match analysis should be requested only
after the authoritative match result is available.

The AI backend must not determine the winner.

The final result must be provided from the
perspective of the player being analyzed.

### 9.2 Constructing the Request

```gdscript
func build_analysis_payload(
    result: String,
    rounds_played: int,
    duration_seconds: int,
    player_state: Dictionary,
    opponent_state: Dictionary,
    player_statistics: Dictionary
) -> Dictionary:

    return {
        "result": result,
        "rounds_played": rounds_played,
        "duration_seconds": duration_seconds,
        "player": player_state.duplicate(true),
        "opponent": opponent_state.duplicate(true),
        "statistics": player_statistics.duplicate(true)
    }
```

Player state dictionaries must contain:

```gdscript
{
    "health": 42,
    "shield": 10,
    "mana": 8,
    "score": 84
}
```

The values above are illustrative.

Actual values must be obtained from the
completed match state.

### 9.3 Required Consistency

Before sending the request, ensure:

```text
valid_moves + special_attacks_used + timeouts
= turns_played
```

```text
turns_played <= rounds_played
```

Invalid swaps do not count as completed turns.

The complete request schema is documented
in api-contract.md.

### 9.4 Requesting Analysis

```gdscript
AIClient.analyze_match(payload)
```

The result is delivered through:

```gdscript
AIClient.analysis_completed
```

The match result screen should remain
responsive while the request is processing.

## 10. Analysis Response Integration

The analysis response contains:

- result
- metrics
- analysis_source
- summary
- strengths
- areas_for_improvement
- recommendation

### Performance Metrics

| Field | Suggested UI Label |
|---|---|
| total_tiles_matched | Tiles Matched |
| move_accuracy | Move Accuracy |
| average_damage_per_round | Damage per Round |
| average_tiles_per_move | Tiles per Move |
| timeout_rate | Timeout Rate |
| dominant_element | Dominant Element |

### Nullable Metrics

Some metrics may be null when their
denominator is zero.

The UI must not display null as zero.

Recommended formatting helper:

```gdscript
func format_metric(
    value: Variant,
    suffix: String = ""
) -> String:

    if value == null:
        return "N/A"

    return str(value) + suffix
```

Example:

```gdscript
var metrics = data["metrics"]

var accuracy = format_metric(
    metrics.get("move_accuracy"),
    "%"
)
```

### Analysis Sources

The analysis_source field can contain:

- llm
- fallback

Both are valid successful responses.

Fallback feedback should remain visible
to the player.

The UI may display a small indicator
distinguishing AI-selected feedback from
standard deterministic feedback.

### Empty Feedback Sections

The strengths and areas_for_improvement
arrays may be empty.

The UI should handle empty arrays without
creating empty list items or inventing feedback.

## 11. Recommended Results Screen

The results screen should contain:

### Match Result

- Victory, defeat, or draw.
- Final player state.
- Final opponent state.
- Match duration.
- Rounds played.

### Performance Statistics

- Total matched tiles.
- Move accuracy.
- Average damage per round.
- Average tiles per move.
- Timeout rate.
- Dominant element.

### Performance Feedback

- Summary.
- Strengths.
- Areas for improvement.
- Recommendation.

### Loading and Error States

- Analysis loading indicator.
- Analysis unavailable message.
- Optional retry button.
- Continue or return-to-menu button.

The match result must remain available
even if AI analysis cannot be retrieved.

## 12. Error Handling

| Condition | Expected Client Behavior |
|---|---|
| Backend unavailable | Show connection error |
| Request timeout | Show timeout message |
| HTTP 422 | Report invalid request data |
| HTTP 503 | Show temporary unavailability |
| Invalid JSON | Show response error |
| Missing response fields | Reject incomplete response |
| Fallback analysis | Display available feedback |
| Null metrics | Display N/A |
| Empty feedback arrays | Handle empty sections |

AI failures must not interrupt gameplay,
change the match result, or prevent the
player from leaving the results screen.

Automatic repeated retries should be avoided.

A manual retry may reuse the saved
completed-match payload.

## 13. Multiplayer Considerations

The authoritative gameplay implementation
must remain responsible for:

- Board state.
- Player actions.
- Turn management.
- Combat effects.
- Match termination.
- Final results.
- Gameplay statistics.

AI requests must not be used as a mechanism
for multiplayer synchronization.

The AI backend does not participate in
gameplay RPCs or authoritative state updates.

Each analysis request represents one
player's perspective.

The same completed match may therefore
produce separate analysis requests for
the two players.

The final multiplayer implementation must
determine how authoritative statistics
are delivered to each client.

## 14. Team Responsibilities

| Role | Integration Responsibility |
|---|---|
| UI/UX Developer | Chat and results interfaces |
| Game Logic Developer | Gameplay events and statistics |
| Multiplayer Engineer | Authoritative state and result delivery |
| AI Integration Engineer | AI backend and HTTP client integration |

All developers should use the same
documented API contract.

Changes to gameplay rules or statistics
must be communicated before integration.

## 15. Integration Acceptance Checklist

### Backend

- [ ] Ollama is running.
- [ ] Customized model is available.
- [ ] FastAPI backend is running.
- [ ] Health endpoint responds successfully.
- [ ] Chat endpoint responds successfully.
- [ ] Analysis endpoint responds successfully.

### Chat Interface

- [ ] Player can submit a question.
- [ ] Loading state is displayed.
- [ ] Assistant response is displayed.
- [ ] Empty questions are prevented.
- [ ] Duplicate requests are prevented.
- [ ] Network errors are handled.
- [ ] Gameplay remains responsive.

### Statistics

- [ ] Statistics are tracked independently per player.
- [ ] Valid swaps are recorded correctly.
- [ ] Invalid swaps are recorded correctly.
- [ ] Special attacks are recorded correctly.
- [ ] Timeouts are recorded correctly.
- [ ] Elemental tile counts are accurate.
- [ ] Cascades do not duplicate action counts.
- [ ] Resource statistics follow agreed definitions.
- [ ] Completed-turn consistency is maintained.

### Post-Match Analysis

- [ ] Analysis is requested after match completion.
- [ ] Correct player perspective is used.
- [ ] Actual match statistics are submitted.
- [ ] Performance metrics are displayed.
- [ ] Strengths and improvements are displayed.
- [ ] Recommendations are displayed.
- [ ] Nullable metrics are handled.
- [ ] Fallback responses are supported.
- [ ] Failed analysis does not block navigation.

### Multiplayer

- [ ] AI requests do not modify authoritative state.
- [ ] Match results remain consistent across clients.
- [ ] Player statistics originate from trusted game events.
- [ ] Both player perspectives are tested.
- [ ] Separate-device integration is tested.

## 16. Integration Status

| Component | Status |
|---|---|
| AI Backend | Implemented |
| REST API | Implemented |
| API Contract | Documented |
| Automated Backend Tests | Passed |
| Local Model Evaluation | Completed |
| Reference GDScript Client | Proposed |
| Godot HTTP Integration | Pending |
| Gameplay Statistics Integration | Pending |
| Results Screen Integration | Pending |
| Multiplayer Integration Testing | Pending |
| End-to-End Validation | Pending |

The reference GDScript examples have not yet
been executed against the final Godot project.

Final integration requires coordination
between all development team members.
