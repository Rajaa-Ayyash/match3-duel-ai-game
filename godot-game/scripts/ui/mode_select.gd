extends Control
## Mode Select screen (Role 1 — UI/UX).
## Saves the choice in GameMode.current, then opens the next screen.


func _on_single_button_pressed() -> void:
	GameMode.current = GameMode.Mode.SINGLE_PLAYER
	get_tree().change_scene_to_file("res://scenes/ui/level_select.tscn")


func _on_two_button_pressed() -> void:
	GameMode.current = GameMode.Mode.TWO_PLAYERS
	get_tree().change_scene_to_file("res://scenes/ui/lobby.tscn")


func _on_back_button_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")
