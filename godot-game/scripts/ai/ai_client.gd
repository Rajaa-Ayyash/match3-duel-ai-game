extends Node
## HTTP client for the local Match-3 Duel AI backend.

signal chat_completed(answer: String)
signal analysis_completed(data: Dictionary)
signal health_completed(available: bool)
signal request_failed(operation: String, message: String)

const DEFAULT_BASE_URL := "http://127.0.0.1:8000"
const CHAT_ENDPOINT := "/api/v1/chat"
const ANALYSIS_ENDPOINT := "/api/v1/analysis"
const HEALTH_ENDPOINT := "/api/v1/health"

const CHAT_TIMEOUT := 150.0
const ANALYSIS_TIMEOUT := 45.0
const HEALTH_TIMEOUT := 5.0

const MAX_HISTORY_MESSAGES := 10
const MAX_HISTORY_CONTENT_LENGTH := 4000

var base_url: String = DEFAULT_BASE_URL

var _chat_request: HTTPRequest
var _analysis_request: HTTPRequest
var _health_request: HTTPRequest

var _chat_busy := false
var _analysis_busy := false
var _health_busy := false

var _chat_history: Array[Dictionary] = []
var _pending_question: String = ""


func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS

    _chat_request = _create_request(CHAT_TIMEOUT)
    _analysis_request = _create_request(ANALYSIS_TIMEOUT)
    _health_request = _create_request(HEALTH_TIMEOUT)

    _chat_request.request_completed.connect(_on_chat_completed)
    _analysis_request.request_completed.connect(_on_analysis_completed)
    _health_request.request_completed.connect(_on_health_completed)


func _create_request(timeout_seconds: float) -> HTTPRequest:
    var request := HTTPRequest.new()
    request.timeout = timeout_seconds
    add_child(request)
    return request


# ---------- Conversation History ----------

func clear_chat_history() -> void:
    if _chat_busy:
        _chat_request.cancel_request()

    _chat_busy = false
    _chat_history.clear()
    _pending_question = ""



func cancel_analysis() -> void:
    if _analysis_busy:
        _analysis_request.cancel_request()

    _analysis_busy = false

    
func get_chat_history() -> Array[Dictionary]:
    return _chat_history.duplicate(true)


func _save_chat_exchange(
    question: String,
    answer: String
) -> void:

    _chat_history.append({
        "role": "user",
        "content": question
    })

    _chat_history.append({
        "role": "assistant",
        "content": answer.left(MAX_HISTORY_CONTENT_LENGTH)
    })

    while _chat_history.size() > MAX_HISTORY_MESSAGES:
        _chat_history.pop_front()


# ---------- Public API ----------

func send_chat(question: String) -> void:
    question = question.strip_edges()

    if _chat_busy:
        return

    if question.is_empty() or question.length() > 500:
        request_failed.emit(
            "chat",
            "Please enter a question between 1 and 500 characters."
        )
        return

    _chat_busy = true
    _pending_question = question

    var payload := {
        "question": question,
        "history": _chat_history.duplicate(true)
    }

    var error := _chat_request.request(
        base_url + CHAT_ENDPOINT,
        ["Content-Type: application/json"],
        HTTPClient.METHOD_POST,
        JSON.stringify(payload)
    )

    if error != OK:
        _chat_busy = false
        _pending_question = ""

        request_failed.emit(
            "chat",
            "Could not start the AI request."
        )


func analyze_match(payload: Dictionary) -> void:
    if _analysis_busy:
        return

    _analysis_busy = true

    var error := _analysis_request.request(
        base_url + ANALYSIS_ENDPOINT,
        ["Content-Type: application/json"],
        HTTPClient.METHOD_POST,
        JSON.stringify(payload)
    )

    if error != OK:
        _analysis_busy = false
        request_failed.emit(
            "analysis",
            "Could not start the match analysis."
        )


func check_health() -> void:
    if _health_busy:
        return

    _health_busy = true

    var error := _health_request.request(
        base_url + HEALTH_ENDPOINT
    )

    if error != OK:
        _health_busy = false
        health_completed.emit(false)


# ---------- Request callbacks ----------

func _on_chat_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:

    if not _chat_busy:
        return

    _chat_busy = false

    var question := _pending_question
    _pending_question = ""

    var response := _parse_response(
        "chat", result, response_code, body
    )

    if not response["ok"]:
        return

    var data: Dictionary = response["data"]
    var answer: Variant = data.get("answer")

    if not (answer is String) or answer.strip_edges().is_empty():
        request_failed.emit(
            "chat",
            "Invalid response from the AI assistant."
        )
        return

    if not question.is_empty():
        _save_chat_exchange(question, answer)

    chat_completed.emit(answer)


func _on_analysis_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:
    if not _analysis_busy:
        return

    _analysis_busy = false

    var response := _parse_response(
        "analysis", result, response_code, body
    )

    if not response["ok"]:
        return

    var data: Dictionary = response["data"]

    var required_fields := [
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
                "Incomplete match analysis response."
            )
            return

    if (
        not (data["summary"] is String)
        or not (data["strengths"] is Array)
        or not (data["areas_for_improvement"] is Array)
        or not (data["recommendation"] is String)
        or not (data["metrics"] is Dictionary)
    ):
        request_failed.emit(
            "analysis",
            "Invalid match analysis response."
        )
        return

    analysis_completed.emit(data)


func _on_health_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:
    _health_busy = false

    if result != HTTPRequest.RESULT_SUCCESS or response_code != 200:
        health_completed.emit(false)
        return

    var data: Variant = JSON.parse_string(
        body.get_string_from_utf8()
    )

    if data is Dictionary:
        health_completed.emit(data.get("status") == "healthy")
    else:
        health_completed.emit(false)


# ---------- Response validation ----------

func _parse_response(
    operation: String,
    result: int,
    response_code: int,
    body: PackedByteArray
) -> Dictionary:

    if result == HTTPRequest.RESULT_TIMEOUT:
        request_failed.emit(
            operation,
            "The AI request timed out. Please try again."
        )
        return {"ok": false}

    if result != HTTPRequest.RESULT_SUCCESS:
        request_failed.emit(
            operation,
            "Could not connect to the AI backend."
        )
        return {"ok": false}

    if response_code == 422:
        request_failed.emit(
            operation,
            "Invalid request data."
        )
        return {"ok": false}

    if response_code == 503:
        request_failed.emit(
            operation,
            "The AI service is temporarily unavailable."
        )
        return {"ok": false}

    if response_code != 200:
        request_failed.emit(
            operation,
            "Unexpected server error (%d)." % response_code
        )
        return {"ok": false}

    var data: Variant = JSON.parse_string(
        body.get_string_from_utf8()
    )

    if not (data is Dictionary):
        request_failed.emit(
            operation,
            "Invalid JSON response from the AI backend."
        )
        return {"ok": false}

    return {
        "ok": true,
        "data": data
    }