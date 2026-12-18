extends Control
## Two-player Lobby screen (Role 1 — UI/UX), connected to Masa's NetworkManager.
##
##   Host Game  -> NetworkManager.host_game()      (you become Player 1)
##   Join       -> NetworkManager.join_game(ip)    (you become Player 2)
##   Ready      -> NetworkManager.set_local_ready()
##   Start      -> NetworkManager.start_game()     (host only, both must be ready)
##   Leave/Back -> NetworkManager.leave_game()
## When the match starts (state "playing") both players go to the gameplay screen.

## Game rules used by the host. Until Role 2 (game logic) is ready this is
## Masa's MockMatch demo logic — replace these 3 callables with the real ones.
const RealMatch = preload("res://scripts/network/RealMatch.gd")

const ERROR_COLOR := Color(1, 0.5, 0.5)
const INFO_COLOR := Color(0.75, 0.7, 0.9)
const GOOD_COLOR := Color(0.5, 1, 0.6)

@onready var ip_input: LineEdit = $Center/VBox/Panel/VBox/JoinRow/IpInput
@onready var host_button: Button = $Center/VBox/Panel/VBox/HostButton
@onready var join_button: Button = $Center/VBox/Panel/VBox/JoinRow/JoinButton
@onready var or_label: Label = $Center/VBox/Panel/VBox/OrLabel
@onready var join_row: HBoxContainer = $Center/VBox/Panel/VBox/JoinRow
@onready var status_label: Label = $Center/VBox/Panel/VBox/StatusLabel
@onready var players_title: Label = $Center/VBox/Panel/VBox/PlayersTitle
@onready var players_list: VBoxContainer = $Center/VBox/Panel/VBox/PlayersList
@onready var buttons_row: HBoxContainer = $Center/VBox/Buttons
@onready var ready_button: Button = $Center/VBox/Buttons/ReadyButton
@onready var start_button: Button = $Center/VBox/Buttons/StartButton
@onready var back_button: Button = $Center/VBox/BackButton

var _connecting := false


func _ready() -> void:
	GameMode.current = GameMode.Mode.TWO_PLAYERS
	NetworkManager.hosting_started.connect(_on_hosting_started)
	NetworkManager.connected_to_host.connect(_on_connected_to_host)
	NetworkManager.connection_failed.connect(_on_connection_failed)
	NetworkManager.host_disconnected.connect(_on_host_disconnected)
	NetworkManager.player_connected.connect(_on_player_connected)
	NetworkManager.player_disconnected.connect(_on_player_disconnected)
	NetworkManager.lobby_updated.connect(_on_lobby_updated)
	NetworkManager.game_state_updated.connect(_on_game_state_updated)
	_refresh()


func show_status(text: String, color := INFO_COLOR) -> void:
	status_label.text = text
	status_label.add_theme_color_override("font_color", color)


# ---------- Buttons ----------

func _on_host_button_pressed() -> void:
	var error := NetworkManager.configure_game_logic(
		Callable(RealMatch, "create_state"),
		Callable(RealMatch, "execute_move"),
		Callable(RealMatch, "next_turn"),
		Callable(RealMatch, "special_attack")
	)
	if error == OK:
		error = NetworkManager.host_game()
	if error != OK:
		show_status("Could not host the game (error %d)." % error, ERROR_COLOR)
	_refresh()


func _on_join_button_pressed() -> void:
	var ip := ip_input.text.strip_edges()
	if ip.is_empty():
		show_status("Please type the host's IP address.", ERROR_COLOR)
		return
	var error := NetworkManager.join_game(ip)
	if error != OK:
		show_status("Could not connect (error %d)." % error, ERROR_COLOR)
	else:
		_connecting = true
		show_status("Connecting to %s..." % ip)
	_refresh()


func _on_ip_input_text_submitted(_text: String) -> void:
	_on_join_button_pressed()


func _on_ready_button_pressed() -> void:
	var me: Dictionary = NetworkManager.get_lobby_players().get(multiplayer.get_unique_id(), {})
	NetworkManager.set_local_ready(not me.get("ready", false))


func _on_start_button_pressed() -> void:
	var error := NetworkManager.start_game()
	if error != OK:
		show_status("Can't start yet — both players must be ready.", ERROR_COLOR)


func _on_back_button_pressed() -> void:
	if _is_online():
		NetworkManager.leave_game()
		_connecting = false
		show_status("You left the room.")
		_refresh()
	else:
		get_tree().change_scene_to_file("res://scenes/ui/mode_select.tscn")


# ---------- Network events ----------

func _on_hosting_started() -> void:
	show_status("Room open! Your friend joins with:  %s" % _local_ip(), GOOD_COLOR)
	_refresh()


func _on_connected_to_host() -> void:
	_connecting = false
	show_status("Connected! Press Ready when you are.", GOOD_COLOR)
	_refresh()


func _on_connection_failed() -> void:
	_connecting = false
	show_status("Connection failed. Check the IP and that the host is open.", ERROR_COLOR)
	_refresh()


func _on_host_disconnected() -> void:
	_connecting = false
	show_status("The host left the room.", ERROR_COLOR)
	_refresh()


func _on_player_connected(_id: int) -> void:
	if multiplayer.is_server():
		show_status("Your friend joined! Both players press Ready.", GOOD_COLOR)
	_refresh()


func _on_player_disconnected(_id: int) -> void:
	if multiplayer.is_server():
		show_status("Your friend left. Waiting for a new player...", ERROR_COLOR)
	_refresh()


func _on_lobby_updated(_players: Dictionary) -> void:
	_refresh()


func _on_game_state_updated(state: Dictionary) -> void:
	if state.get("status", "") == "playing":
		get_tree().change_scene_to_file("res://scenes/ui/gameplay.tscn")


# ---------- Screen ----------

func _is_online() -> bool:
	return NetworkManager.peer != null


func _refresh() -> void:
	var online := _is_online()
	var in_room := online and NetworkManager.get_local_player_id() != 0
	host_button.visible = not online
	or_label.visible = not online
	join_row.visible = not online
	join_button.disabled = _connecting
	back_button.text = "Leave Room" if online else "Back"

	var players: Dictionary = NetworkManager.get_lobby_players()
	players_title.visible = in_room
	buttons_row.visible = in_room
	for child in players_list.get_children():
		child.queue_free()
	if in_room:
		for player_id in [1, 2]:
			players_list.add_child(_player_row(_find_player(players, player_id), player_id))

	var me: Dictionary = players.get(multiplayer.get_unique_id(), {})
	ready_button.text = "Not Ready" if me.get("ready", false) else "Ready"
	start_button.visible = in_room and multiplayer.is_server()
	start_button.disabled = not NetworkManager.can_start_game()
	if in_room and not multiplayer.is_server() and players.size() == 2 and me.get("ready", false):
		var host_ready: bool = _find_player(players, 1).get("ready", false)
		show_status("Waiting for the host to start..." if host_ready else "Waiting for the host to be ready...")


func _find_player(players: Dictionary, player_id: int) -> Dictionary:
	for p in players.values():
		if int(p.get("id", 0)) == player_id:
			return p
	return {}


func _player_row(p: Dictionary, player_id: int) -> Control:
	var row := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.05, 0.02, 0.1, 0.7)
	style.border_color = Color(0.86, 0.66, 0.3, 0.5) if not p.is_empty() else Color(1, 1, 1, 0.12)
	style.set_border_width_all(1)
	style.set_corner_radius_all(10)
	style.set_content_margin_all(10)
	row.add_theme_stylebox_override("panel", style)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	row.add_child(h)

	var gem := Gem.new()
	gem.custom_minimum_size = Vector2(36, 36)
	gem.element = (1 if player_id == 1 else 0) if not p.is_empty() else -1
	gem.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(gem)

	var name_label := Label.new()
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_label.add_theme_font_size_override("font_size", 22)
	if p.is_empty():
		name_label.text = "Waiting for a player..."
		name_label.add_theme_color_override("font_color", Color(1, 1, 1, 0.4))
	else:
		name_label.text = str(p.get("name", "Player %d" % player_id))
		if int(p.get("peer_id", 0)) == multiplayer.get_unique_id():
			name_label.text += "  (You)"
		if player_id == 1:
			name_label.text += "  · Host"
	h.add_child(name_label)

	if not p.is_empty():
		var state := Label.new()
		var is_ready: bool = p.get("ready", false)
		state.text = "✦ Ready" if is_ready else "Not ready"
		state.add_theme_font_size_override("font_size", 20)
		state.add_theme_color_override("font_color", GOOD_COLOR if is_ready else Color(1, 0.75, 0.4))
		h.add_child(state)
	return row


## Best guess of this computer's LAN address, so the host can tell a friend.
func _local_ip() -> String:
	for address in IP.get_local_addresses():
		if address.begins_with("192.168.") or address.begins_with("10.") or address.begins_with("172."):
			return address
	return "127.0.0.1 (same computer)"
