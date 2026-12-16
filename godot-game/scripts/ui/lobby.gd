extends Control
## Two-player Lobby screen (Role 1 — UI/UX).
## The Network Developer (Role 3) listens to these signals:
##   host_requested(player_name)          -> start an ENet server
##   join_requested(player_name, ip)      -> connect to that host
##   start_requested                      -> both players are ready
## and calls these functions to update the screen:
##   show_status(text, is_error)          -> "Waiting...", "Connection failed", ...
##   set_opponent_connected(opponent_name) -> enables "Start Match"
## Until the network code exists, the buttons run a short demo.

signal host_requested(player_name: String)
signal join_requested(player_name: String, ip: String)
signal start_requested

const ERROR_COLOR := Color(1, 0.5, 0.5)
const INFO_COLOR := Color(0.75, 0.7, 0.9)

@onready var name_input: LineEdit = $Center/VBox/Panel/VBox/NameInput
@onready var ip_input: LineEdit = $Center/VBox/Panel/VBox/JoinRow/IpInput
@onready var host_button: Button = $Center/VBox/Panel/VBox/HostButton
@onready var join_button: Button = $Center/VBox/Panel/VBox/JoinRow/JoinButton
@onready var status_label: Label = $Center/VBox/Panel/VBox/StatusLabel
@onready var start_button: Button = $Center/VBox/StartButton


func show_status(text: String, is_error := false) -> void:
	status_label.text = text
	status_label.add_theme_color_override("font_color", ERROR_COLOR if is_error else INFO_COLOR)
	if is_error:
		_set_busy(false)


func set_opponent_connected(opponent_name: String) -> void:
	show_status("%s joined! Press Start Match." % opponent_name)
	start_button.disabled = false


func _player_name() -> String:
	var n := name_input.text.strip_edges()
	return n if not n.is_empty() else "Player"


func _set_busy(busy: bool) -> void:
	host_button.disabled = busy
	join_button.disabled = busy


func _on_host_button_pressed() -> void:
	_set_busy(true)
	show_status("Waiting for a player to join...")
	if host_requested.has_connections():
		host_requested.emit(_player_name())
	else:
		await get_tree().create_timer(1.5).timeout  # demo
		set_opponent_connected("Player 2 (demo)")


func _on_join_button_pressed() -> void:
	var ip := ip_input.text.strip_edges()
	if ip.is_empty():
		show_status("Please type the host's IP address.", true)
		return
	_set_busy(true)
	show_status("Connecting to %s..." % ip)
	if join_requested.has_connections():
		join_requested.emit(_player_name(), ip)
	else:
		await get_tree().create_timer(1.5).timeout  # demo
		set_opponent_connected("Host (demo)")


func _on_start_button_pressed() -> void:
	if start_requested.has_connections():
		start_requested.emit()
	else:
		get_tree().change_scene_to_file("res://scenes/ui/gameplay.tscn")


func _on_back_button_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/ui/mode_select.tscn")
