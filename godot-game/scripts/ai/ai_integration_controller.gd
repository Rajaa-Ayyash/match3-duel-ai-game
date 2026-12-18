
extends Node
const VoiceAudioService = preload(
    "res://scripts/ai/voice_audio_service.gd"
)
## Connects the gameplay UI to the AI backend client.

var _gameplay: Control
var _chat_pending := false
var _analysis_pending := false
var _match_payload: Dictionary = {}
var _is_test_match := false
var _cached_analysis: Dictionary = {}
var _current_match_id: String = ""
var _match_started_at: int = -1
var _local_player_id: int = 0
var _voice_audio: Node
var _voice_operation := ""
var _recording_language := "en"
var _latest_ai_reply := ""
var _cached_speech := PackedByteArray()


func setup(gameplay: Control) -> void:
    _gameplay = gameplay

    AIClient.cancel_analysis()
    AIClient.clear_chat_history()
    AIClient.cancel_voice()

    _chat_pending = false

    _gameplay.chat_message_sent.connect(_on_chat_message_sent)
    _gameplay.analysis_requested.connect(_on_analysis_requested)

    AIClient.chat_completed.connect(_on_chat_completed)
    AIClient.analysis_completed.connect(_on_analysis_completed)
    AIClient.request_failed.connect(_on_request_failed)

    _setup_voice()

    NetworkManager.game_state_updated.connect(_on_network_state_updated)
    NetworkManager.game_over.connect(_on_network_game_over)

    _on_network_state_updated(NetworkManager.get_game_state())


# ---------- Chat integration ----------

func _on_chat_message_sent(message: String) -> void:
    if _chat_pending:
        return

    _cancel_voice()
    _chat_pending = true
    _refresh_voice_controls()

    AIClient.send_chat(message)


func _on_chat_completed(answer: String) -> void:
    if not _chat_pending:
        return

    _chat_pending = false

    _latest_ai_reply = answer
    _cached_speech.clear()

    if is_instance_valid(_gameplay):
        _gameplay.display_ai_response(answer)
        _refresh_voice_controls()


# ---------- Match analysis integration ----------

func set_match_payload(
    payload: Dictionary,
    is_test_match: bool = false
) -> void:
    if _analysis_pending:
        push_warning("Cannot replace match data during analysis.")
        return

    _match_payload = payload.duplicate(true)
    _is_test_match = is_test_match
    _cached_analysis.clear()


func _on_analysis_requested() -> void:
    if _analysis_pending:
        return

    if _match_payload.is_empty():
        _gameplay.show_analysis_error(
            "Match statistics are not available yet."
        )
        return

    if not _cached_analysis.is_empty():
        _gameplay.display_ai_analysis(
            _cached_analysis.duplicate(true)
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

    var summary: String = data["summary"]

    if _is_test_match:
        summary = (
            "[DEBUG - Synthetic match data]\n\n"
            + summary
        )

    var ui_result := {
        "summary": summary,
        "strengths": data["strengths"],
        "mistakes": data["areas_for_improvement"],
        "tips": [data["recommendation"]]
    }

    _cached_analysis = ui_result.duplicate(true)

    print(
        "[AI Analysis] Source: ",
        data.get("analysis_source", "unknown")
    )

    print(
        "[AI Analysis] Metrics: ",
        JSON.stringify(data.get("metrics", {}))
    )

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
                _refresh_voice_controls()

        "analysis":
            if _analysis_pending:
                _analysis_pending = false
                _gameplay.show_analysis_error(message)

        "transcription", "synthesis":
            if _voice_operation == operation:
                _voice_operation = ""
                _gameplay.set_voice_status(message)
                _refresh_voice_controls()
# ---------- Network match lifecycle ----------

func _on_network_state_updated(state: Dictionary) -> void:
    if state.is_empty():
        return

    if state.get("status") != "playing":
        return

    var match_id: String = state.get("match_id", "")

    if match_id.is_empty():
        return

    if match_id == _current_match_id:
        return

    _current_match_id = match_id
    _match_started_at = Time.get_ticks_msec()
    _local_player_id = NetworkManager.get_local_player_id()
    _gameplay.set_local_player_id(_local_player_id)

    _reset_match_analysis()


func _reset_match_analysis() -> void:
    _cancel_voice()
    _latest_ai_reply = ""
    _cached_speech.clear()
    AIClient.cancel_analysis()
    AIClient.clear_chat_history()

    _chat_pending = false
    _analysis_pending = false
    _is_test_match = false

    _match_payload.clear()
    _cached_analysis.clear()

    if is_instance_valid(_gameplay):
        _gameplay.reset_ai_ui()
        _refresh_voice_controls()


func _on_network_game_over(
    _winner_id: Variant,
    state: Dictionary
) -> void:
    if state.get("match_id", "") != _current_match_id:
        return

    if _match_started_at < 0:
        return

    if state.get("finish_reason", "") == "turn_advance_failed":
        return

    if _local_player_id not in [1, 2]:
        return

    var duration_seconds := int(
        (Time.get_ticks_msec() - _match_started_at) / 1000.0
    )

    var payload := MatchAnalysisAdapter.build_payload(
        state,
        _local_player_id,
        duration_seconds
    )

    set_match_payload(payload, false)
    # ---------- Voice assistant integration ----------

func _setup_voice() -> void:
    _voice_audio = VoiceAudioService.new()
    add_child(_voice_audio)

    _gameplay.voice_record_requested.connect(
        _on_voice_record_requested
    )

    _gameplay.voice_listen_requested.connect(
        _on_voice_listen_requested
    )

    _gameplay.voice_cancel_requested.connect(
        _cancel_voice
    )

    _voice_audio.recording_completed.connect(
        _on_recording_completed
    )

    _voice_audio.playback_finished.connect(
        _on_playback_finished
    )

    _voice_audio.audio_error.connect(
        _on_audio_error
    )

    AIClient.transcription_completed.connect(
        _on_transcription_completed
    )

    AIClient.synthesis_completed.connect(
        _on_synthesis_completed
    )

    _refresh_voice_controls()


func _on_voice_record_requested(language: String) -> void:
    if _chat_pending or not _voice_operation.is_empty():
        return

    if _voice_audio.is_recording():
        _voice_audio.stop_recording()
        return

    if _voice_audio.is_playing():
        return

    if not _gameplay.message_input.text.strip_edges().is_empty():
        _gameplay.set_voice_status(
            "Send or clear your current message first."
        )
        return

    _recording_language = language

    _voice_audio.start_recording()

    if _voice_audio.is_recording():
        _gameplay.set_voice_status(
            "Recording... Press Stop when finished."
        )

    _refresh_voice_controls()


func _on_recording_completed(audio: PackedByteArray) -> void:
    if not _gameplay.chat_window.visible:
        _cancel_voice()
        return

    _voice_operation = "transcription"

    _gameplay.set_voice_status(
        "Converting speech to text..."
    )

    _refresh_voice_controls()

    AIClient.transcribe_audio(
        audio,
        _recording_language
    )


func _on_transcription_completed(
    text: String,
    _language: String
) -> void:
    if _voice_operation != "transcription":
        return

    _voice_operation = ""

    _refresh_voice_controls()

    if _gameplay.chat_window.visible:
        _gameplay.display_transcription(text)


func _on_voice_listen_requested() -> void:
    if _chat_pending or not _voice_operation.is_empty():
        return

    if _voice_audio.is_recording():
        return

    if _voice_audio.is_playing():
        _voice_audio.stop_playback()
        _gameplay.set_voice_status("")
        _refresh_voice_controls()
        return

    if _latest_ai_reply.is_empty():
        return

    if not _cached_speech.is_empty():
        _play_speech(_cached_speech)
        return

    _voice_operation = "synthesis"

    _gameplay.set_voice_status(
        "Preparing voice response..."
    )

    _refresh_voice_controls()

    AIClient.synthesize_speech(
        _latest_ai_reply,
        "auto"
    )


func _on_synthesis_completed(audio: PackedByteArray) -> void:
    if _voice_operation != "synthesis":
        return

    _voice_operation = ""

    if not _gameplay.chat_window.visible:
        _refresh_voice_controls()
        return

    _cached_speech = audio
    _play_speech(audio)


func _play_speech(audio: PackedByteArray) -> void:
    _voice_audio.play_audio(audio)

    if _voice_audio.is_playing():
        _gameplay.set_voice_status(
            "Playing voice response..."
        )

    _refresh_voice_controls()


func _on_playback_finished() -> void:
    _gameplay.set_voice_status("")
    _refresh_voice_controls()


func _on_audio_error(message: String) -> void:
    _voice_operation = ""

    _gameplay.set_voice_status(message)

    _refresh_voice_controls()


func _refresh_voice_controls() -> void:
    if not is_instance_valid(_gameplay):
        return

    if not is_instance_valid(_voice_audio):
        return

    var recording: bool = _voice_audio.is_recording()
    var playing: bool = _voice_audio.is_playing()
    var processing := not _voice_operation.is_empty()

    _gameplay.set_voice_controls(
        recording,
        processing or _chat_pending,
        playing,
        not _latest_ai_reply.is_empty()
    )

    var input_locked := recording or processing

    _gameplay.message_input.editable = not input_locked

    _gameplay.send_button.disabled = (
        input_locked or _chat_pending
    )

    _gameplay.retry_button.disabled = (
        input_locked or _chat_pending
    )


func _cancel_voice() -> void:
    _voice_operation = ""

    AIClient.cancel_voice()

    if is_instance_valid(_voice_audio):
        _voice_audio.reset()

    if is_instance_valid(_gameplay):
        _gameplay.set_voice_status("")
        _refresh_voice_controls()


func _exit_tree() -> void:
    AIClient.cancel_voice()