extends Control
## Settings screen UI (Role 1 — UI/UX).
## Changes the audio buses live. Saving to disk (ConfigFile) is Role 2's job:
## they can listen to `settings_saved` and store the dictionary it sends.

signal settings_saved(settings: Dictionary)

@onready var music_slider: HSlider = $Center/VBox/Panel/Grid/MusicSlider
@onready var sfx_slider: HSlider = $Center/VBox/Panel/Grid/SfxSlider
@onready var mute_check: CheckButton = $Center/VBox/Panel/Grid/MuteCheck


func _ready() -> void:
	music_slider.value = _get_bus_volume("Music")
	sfx_slider.value = _get_bus_volume("SFX")
	mute_check.button_pressed = AudioServer.is_bus_mute(0)


func _on_music_slider_value_changed(value: float) -> void:
	_set_bus_volume("Music", value)


func _on_sfx_slider_value_changed(value: float) -> void:
	_set_bus_volume("SFX", value)


func _on_mute_check_toggled(toggled_on: bool) -> void:
	AudioServer.set_bus_mute(0, toggled_on)  # bus 0 = Master


func _on_back_button_pressed() -> void:
	settings_saved.emit({
		"music": music_slider.value,
		"sfx": sfx_slider.value,
		"mute": mute_check.button_pressed,
	})
	get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")


func _set_bus_volume(bus_name: String, value: float) -> void:
	var bus := AudioServer.get_bus_index(bus_name)
	if bus != -1:
		AudioServer.set_bus_volume_db(bus, linear_to_db(value))


func _get_bus_volume(bus_name: String) -> float:
	var bus := AudioServer.get_bus_index(bus_name)
	return db_to_linear(AudioServer.get_bus_volume_db(bus)) if bus != -1 else 0.8
