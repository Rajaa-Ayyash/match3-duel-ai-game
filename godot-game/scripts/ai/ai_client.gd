extends Node
## HTTP client for the local Match-3 Duel AI backend.

signal chat_completed(answer: String)
signal analysis_completed(data: Dictionary)
signal health_completed(available: bool)
signal request_failed(operation: String, message: String)
signal transcription_completed(text: String, language: String)
signal synthesis_completed(audio: PackedByteArray)

const DEFAULT_BASE_URL := "http://127.0.0.1:8000"
const CHAT_ENDPOINT := "/api/v1/chat"
const ANALYSIS_ENDPOINT := "/api/v1/analysis"
const HEALTH_ENDPOINT := "/api/v1/health"

const CHAT_TIMEOUT := 150.0
const ANALYSIS_TIMEOUT := 45.0
const HEALTH_TIMEOUT := 5.0
const TRANSCRIPTION_ENDPOINT := "/api/v1/voice/transcribe"
const SYNTHESIS_ENDPOINT := "/api/v1/voice/synthesize"

const TRANSCRIPTION_TIMEOUT := 70.0
const SYNTHESIS_TIMEOUT := 40.0

const MAX_AUDIO_BYTES := 6291456
const MAX_SPEECH_TEXT_LENGTH := 4000

const MAX_HISTORY_MESSAGES := 10
const MAX_HISTORY_CONTENT_LENGTH := 4000

var base_url: String = DEFAULT_BASE_URL

var _chat_request: HTTPRequest
var _analysis_request: HTTPRequest
var _health_request: HTTPRequest

var _chat_busy := false
var _analysis_busy := false
var _health_busy := false
var _transcription_request: HTTPRequest
var _synthesis_request: HTTPRequest

var _transcription_busy := false
var _synthesis_busy := false

var _chat_history: Array[Dictionary] = []
var _pending_question: String = ""


func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS

    _chat_request = _create_request(CHAT_TIMEOUT)
    _analysis_request = _create_request(ANALYSIS_TIMEOUT)
    _health_request = _create_request(HEALTH_TIMEOUT)

    _transcription_request = _create_request(TRANSCRIPTION_TIMEOUT)
    _synthesis_request = _create_request(SYNTHESIS_TIMEOUT)

    _chat_request.request_completed.connect(_on_chat_completed)
    _analysis_request.request_completed.connect(_on_analysis_completed)
    _health_request.request_completed.connect(_on_health_completed)

    _transcription_request.request_completed.connect(
        _on_transcription_completed
    )

    _synthesis_request.request_completed.connect(
        _on_synthesis_completed
    )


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
    # ---------- Voice API ----------

func is_voice_busy() -> bool:
    return _transcription_busy or _synthesis_busy


func cancel_voice() -> void:
    if _transcription_busy:
        _transcription_request.cancel_request()

    if _synthesis_busy:
        _synthesis_request.cancel_request()

    _transcription_busy = false
    _synthesis_busy = false


func transcribe_audio(
    audio: PackedByteArray,
    language: String = "en"
) -> void:

    if is_voice_busy():
        request_failed.emit(
            "transcription",
            "Voice assistant is busy."
        )
        return

    if language not in ["en", "ar"]:
        request_failed.emit(
            "transcription",
            "Unsupported speech language."
        )
        return

    if audio.is_empty() or audio.size() > MAX_AUDIO_BYTES:
        request_failed.emit(
            "transcription",
            "Invalid recording size."
        )
        return

    _transcription_busy = true

    var error := _transcription_request.request_raw(
        base_url + TRANSCRIPTION_ENDPOINT + "?language=" + language,
        ["Content-Type: audio/wav"],
        HTTPClient.METHOD_POST,
        audio
    )

    if error != OK:
        _transcription_busy = false

        request_failed.emit(
            "transcription",
            "Could not start speech recognition."
        )


func synthesize_speech(
    text: String,
    language: String = "auto"
) -> void:

    text = text.strip_edges()

    if is_voice_busy():
        request_failed.emit(
            "synthesis",
            "Voice assistant is busy."
        )
        return

    if language not in ["auto", "en", "ar"]:
        request_failed.emit(
            "synthesis",
            "Unsupported speech language."
        )
        return

    if text.is_empty() or text.length() > MAX_SPEECH_TEXT_LENGTH:
        request_failed.emit(
            "synthesis",
            "Invalid speech text length."
        )
        return

    _synthesis_busy = true

    var payload := {
        "text": text,
        "language": language
    }

    var error := _synthesis_request.request(
        base_url + SYNTHESIS_ENDPOINT,
        ["Content-Type: application/json"],
        HTTPClient.METHOD_POST,
        JSON.stringify(payload)
    )

    if error != OK:
        _synthesis_busy = false

        request_failed.emit(
            "synthesis",
            "Could not start speech synthesis."
        )


# ---------- Voice callbacks ----------

func _on_transcription_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:

    if not _transcription_busy:
        return

    _transcription_busy = false

    if not _validate_voice_response(
        "transcription",
        result,
        response_code
    ):
        return

    var data: Variant = JSON.parse_string(
        body.get_string_from_utf8()
    )

    if not (data is Dictionary):
        request_failed.emit(
            "transcription",
            "Invalid transcription response."
        )
        return

    var text: Variant = data.get("text")
    var language: Variant = data.get("language")

    if not (text is String) or text.strip_edges().is_empty():
        request_failed.emit(
            "transcription",
            "No speech was recognized."
        )
        return

    if not (language is String) or language not in ["en", "ar"]:
        request_failed.emit(
            "transcription",
            "Invalid transcription language."
        )
        return

    transcription_completed.emit(text, language)


func _on_synthesis_completed(
    result: int,
    response_code: int,
    _headers: PackedStringArray,
    body: PackedByteArray
) -> void:

    if not _synthesis_busy:
        return

    _synthesis_busy = false

    if not _validate_voice_response(
        "synthesis",
        result,
        response_code
    ):
        return

    if (
        body.size() <= 44
        or body.slice(0, 4).get_string_from_ascii() != "RIFF"
        or body.slice(8, 12).get_string_from_ascii() != "WAVE"
    ):
        request_failed.emit(
            "synthesis",
            "Invalid audio response."
        )
        return

    synthesis_completed.emit(body)


func _validate_voice_response(
    operation: String,
    result: int,
    response_code: int
) -> bool:

    if result == HTTPRequest.RESULT_TIMEOUT:
        request_failed.emit(
            operation,
            "Voice request timed out. Please try again."
        )
        return false

    if result != HTTPRequest.RESULT_SUCCESS:
        request_failed.emit(
            operation,
            "Could not connect to the voice service."
        )
        return false

    match response_code:
        200:
            return true

        413:
            request_failed.emit(
                operation,
                "The recording is too large."
            )

        415:
            request_failed.emit(
                operation,
                "Unsupported audio format."
            )

        422:
            request_failed.emit(
                operation,
                "Invalid voice input."
            )

        429:
            request_failed.emit(
                operation,
                "Voice assistant is busy. Please try again."
            )

        503:
            request_failed.emit(
                operation,
                "Voice service is temporarily unavailable."
            )

        _:
            request_failed.emit(
                operation,
                "Unexpected voice service error (%d)." % response_code
            )

    return false