extends Node
## Local microphone recording and speech playback.

signal recording_completed(audio: PackedByteArray)
signal playback_finished
signal audio_error(message: String)

const RECORD_BUS := "AI_Microphone"
const MAX_RECORDING_SECONDS := 29.0

var _capture: AudioEffectCapture
var _hands_free := false
var _heard := 0.0
var _silence := 0.0
var _elapsed := 0.0
var _record_effect: AudioEffectRecord
var _microphone: AudioStreamPlayer
var _speaker: AudioStreamPlayer
var _record_timer: Timer
var _recording := false
var _owns_bus := false


func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS

    _setup_recording()

    _speaker = AudioStreamPlayer.new()
    add_child(_speaker)
    _speaker.finished.connect(_on_playback_finished)

    _record_timer = Timer.new()
    _record_timer.one_shot = true
    _record_timer.wait_time = MAX_RECORDING_SECONDS
    _record_timer.timeout.connect(stop_recording)
    add_child(_record_timer)


func _setup_recording() -> void:
    var bus_index := AudioServer.get_bus_index(RECORD_BUS)

    if bus_index == -1:
        AudioServer.add_bus()
        bus_index = AudioServer.bus_count - 1
        AudioServer.set_bus_name(bus_index, RECORD_BUS)
        _owns_bus = true

    _record_effect = AudioEffectRecord.new()
    _record_effect.format = AudioStreamWAV.FORMAT_16_BITS

    AudioServer.add_bus_effect(
        bus_index,
        _record_effect
    )

    _capture = AudioEffectCapture.new()
    AudioServer.add_bus_effect(bus_index, _capture)

    # Prevent microphone feedback.
    AudioServer.set_bus_mute(bus_index, true)

    _microphone = AudioStreamPlayer.new()
    _microphone.stream = AudioStreamMicrophone.new()
    _microphone.bus = RECORD_BUS

    add_child(_microphone)


# ---------- Microphone recording ----------

func is_recording() -> bool:
    return _recording


func start_recording(hands_free: bool = false) -> void:
    if _recording:
        return

    if not ProjectSettings.get_setting(
        "audio/driver/enable_input", false
    ):
        audio_error.emit("Microphone input is disabled.")
        return

    stop_playback()

    _hands_free = hands_free
    _heard = 0.0
    _silence = 0.0
    _elapsed = 0.0
    _capture.clear_buffer()
    _microphone.play()
    _record_effect.set_recording_active(true)

    _recording = true
    _record_timer.start()


func _process(delta: float) -> void:
    if not _recording or not _hands_free:
        return
    _elapsed += delta
    var count := _capture.get_frames_available()
    if count > 0:
        var frames := _capture.get_buffer(count)
        var energy := 0.0
        for frame in frames:
            energy += (frame.x * frame.x + frame.y * frame.y) * 0.5
        var rms := sqrt(energy / float(count))
        var seconds := float(count) / AudioServer.get_mix_rate()
        if rms > 0.018:
            _heard += seconds
            _silence = 0.0
        else:
            _silence += seconds
        if _heard >= 0.25 and _silence >= 1.15:
            stop_recording()
            return
    if _elapsed >= 12.0 and _heard < 0.25:
        cancel_recording()
        audio_error.emit("No speech detected. Start voice chat again.")


func stop_recording() -> void:
    if not _recording:
        return

    _record_timer.stop()
    _record_effect.set_recording_active(false)
    _microphone.stop()

    _recording = false

    if _hands_free and _heard < 0.25:
        audio_error.emit("No speech detected.")
        return
    var recording := _record_effect.get_recording()

    if recording == null or recording.data.is_empty():
        audio_error.emit("No audio was recorded.")
        return

    if recording.get_length() < 0.3:
        audio_error.emit("Recording is too short.")
        return

    var wav := _encode_wav(recording)

    if wav.is_empty():
        audio_error.emit("Could not encode the recording.")
        return

    recording_completed.emit(wav)


func cancel_recording() -> void:
    if not _recording:
        return

    _record_timer.stop()
    _record_effect.set_recording_active(false)
    _microphone.stop()

    _recording = false


# ---------- WAV encoding ----------

func _encode_wav(
    recording: AudioStreamWAV
) -> PackedByteArray:

    if recording.format != AudioStreamWAV.FORMAT_16_BITS:
        return PackedByteArray()

    var pcm := recording.data
    var channels := 2 if recording.stereo else 1
    var sample_rate := recording.mix_rate
    var block_align := channels * 2
    var byte_rate := sample_rate * block_align

    var wav := PackedByteArray()
    wav.resize(44)

    _write_ascii(wav, 0, "RIFF")
    wav.encode_u32(4, 36 + pcm.size())

    _write_ascii(wav, 8, "WAVE")
    _write_ascii(wav, 12, "fmt ")

    wav.encode_u32(16, 16)
    wav.encode_u16(20, 1)
    wav.encode_u16(22, channels)
    wav.encode_u32(24, sample_rate)
    wav.encode_u32(28, byte_rate)
    wav.encode_u16(32, block_align)
    wav.encode_u16(34, 16)

    _write_ascii(wav, 36, "data")
    wav.encode_u32(40, pcm.size())

    wav.append_array(pcm)

    return wav


func _write_ascii(
    buffer: PackedByteArray,
    offset: int,
    value: String
) -> void:

    var bytes := value.to_ascii_buffer()

    for i in range(bytes.size()):
        buffer[offset + i] = bytes[i]


# ---------- Speech playback ----------

func is_playing() -> bool:
    return _speaker.playing


func play_audio(audio: PackedByteArray) -> void:
    if audio.is_empty():
        audio_error.emit("Received empty audio.")
        return

    if _recording:
        audio_error.emit("Stop recording before playback.")
        return

    stop_playback()

    var stream := AudioStreamWAV.load_from_buffer(audio)

    if stream == null:
        audio_error.emit("Could not decode speech audio.")
        return

    _speaker.stream = stream
    _speaker.play()


func stop_playback() -> void:
    if _speaker.playing:
        _speaker.stop()

    _speaker.stream = null


func _on_playback_finished() -> void:
    _speaker.stream = null
    playback_finished.emit()


# ---------- Lifecycle cleanup ----------

func reset() -> void:
    cancel_recording()
    stop_playback()


func _exit_tree() -> void:
    if _recording and _record_effect != null:
        _record_effect.set_recording_active(false)

    if _owns_bus:
        var bus_index := AudioServer.get_bus_index(RECORD_BUS)

        if bus_index > 0:
            AudioServer.remove_bus(bus_index)