
extends Node
## Connects the gameplay UI to the AI backend client.

var _gameplay: Control
var _chat_pending := false
var _analysis_pending := false
var _match_payload: Dictionary = {}


func setup(gameplay: Control) -> void:
    _gameplay = gameplay

    _gameplay.chat_message_sent.connect(_on_chat_message_sent)
    _gameplay.analysis_requested.connect(_on_analysis_requested)

    AIClient.chat_completed.connect(_on_chat_completed)
    AIClient.analysis_completed.connect(_on_analysis_completed)
    AIClient.request_failed.connect(_on_request_failed)


# ---------- Chat integration ----------

func _on_chat_message_sent(message: String) -> void:
    if _chat_pending:
        return

    _chat_pending = true
    AIClient.send_chat(message)


func _on_chat_completed(answer: String) -> void:
    if not _chat_pending:
        return

    _chat_pending = false

    if is_instance_valid(_gameplay):
        _gameplay.display_ai_response(answer)


# ---------- Match analysis integration ----------

func set_match_payload(payload: Dictionary) -> void:
    _match_payload = payload.duplicate(true)


func _on_analysis_requested() -> void:
    if _analysis_pending:
        return

    if _match_payload.is_empty():
        _gameplay.show_analysis_error(
            "Match statistics are not available yet."
        )
        return

    _analysis_pending = true
    AIClient.analyze_match(_match_payload)


func _on_analysis_completed(data: Dictionary) -> void:
    if not _analysis_pending:
        return

    _analysis_pending = false

    if not is_instance_valid(_gameplay):
        return

    var ui_result := {
        "summary": data["summary"],
        "strengths": data["strengths"],
        "mistakes": data["areas_for_improvement"],
        "tips": [data["recommendation"]]
    }

    _gameplay.display_ai_analysis(ui_result)


# ---------- Error handling ----------

func _on_request_failed(
    operation: String,
    message: String
) -> void:
    if not is_instance_valid(_gameplay):
        return

    match operation:
        "chat":
            if _chat_pending:
                _chat_pending = false
                _gameplay.show_ai_error(message)

        "analysis":
            if _analysis_pending:
                _analysis_pending = false
                _gameplay.show_analysis_error(message)
