
extends Control

const MockMatch = preload("MockMatch.gd")

@onready var vbox: VBoxContainer = $CenterContainer/PanelContainer/VBoxContainer
@onready var ip_input: LineEdit = $CenterContainer/PanelContainer/VBoxContainer/IPInput

@onready var host_button: Button = $CenterContainer/PanelContainer/VBoxContainer/HostButton
@onready var join_button: Button = $CenterContainer/PanelContainer/VBoxContainer/JoinButton
@onready var leave_button: Button = $CenterContainer/PanelContainer/VBoxContainer/LeaveButton
@onready var ready_button: Button = $CenterContainer/PanelContainer/VBoxContainer/ReadyButton
@onready var start_button: Button = $CenterContainer/PanelContainer/VBoxContainer/StartButton

@onready var status_label: Label = $CenterContainer/PanelContainer/VBoxContainer/StatusLabel
@onready var players_label: Label = $CenterContainer/PanelContainer/VBoxContainer/PlayersLabel

var test_swap_button: Button
var invalid_swap_button: Button
var end_match_button: Button
var rematch_button: Button
var feedback_label: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	$CenterContainer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	_create_test_controls()

	host_button.pressed.connect(_on_host_pressed)
	join_button.pressed.connect(_on_join_pressed)
	leave_button.pressed.connect(_on_leave_pressed)
	ready_button.pressed.connect(_on_ready_pressed)
	start_button.pressed.connect(_on_start_pressed)

	NetworkManager.hosting_started.connect(_on_hosting_started)
	NetworkManager.connected_to_host.connect(_on_connected_to_host)
	NetworkManager.connection_failed.connect(_on_connection_failed)
	NetworkManager.host_disconnected.connect(_on_host_disconnected)
	NetworkManager.player_connected.connect(_on_player_connected)
	NetworkManager.player_disconnected.connect(_on_player_disconnected)
	NetworkManager.lobby_updated.connect(_on_lobby_updated)
	NetworkManager.game_state_updated.connect(_on_game_state_updated)
	NetworkManager.move_rejected.connect(_on_move_rejected)
	NetworkManager.game_over.connect(_on_game_over)

	_refresh_controls()


func _create_test_controls() -> void:
	test_swap_button = _add_button(
		"Test Swap",
		_on_test_swap
	)

	invalid_swap_button = _add_button(
		"Test Invalid Swap",
		_on_invalid_swap
	)

	end_match_button = _add_button(
		"End Demo Match",
		_on_end_match
	)

	rematch_button = _add_button(
		"Rematch",
		_on_rematch
	)

	feedback_label = Label.new()
	feedback_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	feedback_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

	vbox.add_child(feedback_label)


func _add_button(title: String, action: Callable) -> Button:
	var button := Button.new()

	button.text = title
	button.pressed.connect(action)

	vbox.add_child(button)

	return button


func _on_host_pressed() -> void:
	var error: Error = NetworkManager.configure_game_logic(
		_demo_create_state,
		_demo_execute_move,
		_demo_next_turn
	)

	if error != OK:
		feedback_label.text = "Game logic setup failed"
		return

	error = NetworkManager.host_game()

	if error != OK:
		feedback_label.text = "Host failed: " + str(error)

	_refresh_controls()


func _on_join_pressed() -> void:
	var error: Error = NetworkManager.join_game(
		ip_input.text.strip_edges()
	)

	if error != OK:
		feedback_label.text = "Join failed: " + str(error)
	else:
		status_label.text = "Status: Connecting..."

	_refresh_controls()


func _on_leave_pressed() -> void:
	NetworkManager.leave_game()

	status_label.text = "Status: Offline"
	feedback_label.text = ""

	_refresh_controls()


func _on_hosting_started() -> void:
	status_label.text = "Status: Hosting"

	_refresh_controls()


func _on_connected_to_host() -> void:
	status_label.text = "Status: Connected"

	_refresh_controls()


func _on_connection_failed() -> void:
	status_label.text = "Status: Connection Failed"

	_refresh_controls()


func _on_host_disconnected() -> void:
	status_label.text = "Status: Host Disconnected"

	_refresh_controls()


func _on_player_connected(id: int) -> void:
	status_label.text = "Peer connected: " + str(id)

	_refresh_controls()


func _on_player_disconnected(id: int) -> void:
	status_label.text = "Peer disconnected: " + str(id)

	_refresh_controls()


func _on_ready_pressed() -> void:
	var players: Dictionary = NetworkManager.get_lobby_players()
	var local_id: int = multiplayer.get_unique_id()

	if not players.has(local_id):
		return

	NetworkManager.set_local_ready(
		not bool(players[local_id]["ready"])
	)


func _on_start_pressed() -> void:
	var error: Error = NetworkManager.start_game()

	if error != OK:
		feedback_label.text = "Start failed: " + str(error)


func _on_lobby_updated(_players: Dictionary) -> void:
	_refresh_controls()


func _on_game_state_updated(state: Dictionary) -> void:
	if state.is_empty():
		_refresh_controls()
		return

	status_label.text = "Status: " + str(state["status"])

	players_label.text = "You: Player " + str(NetworkManager.get_local_player_id())
	players_label.text += "\nCurrent Player: " + str(state["current_player_id"])
	players_label.text += "\nTurn: " + str(state["turn_number"])
	players_label.text += " | Round: " + str(state["round"])
	players_label.text += "\nTime: " + str(state["remaining_time"])
	players_label.text += "\nSeed: " + str(state["seed"])
	players_label.text += "\nRevision: " + str(state["revision"])
	players_label.text += "\nBoard Hash: " + str(hash(state["board"]))
	players_label.text += "\nRematch: " + str(state["rematch_votes"].size()) + "/2"

	if state["status"] == "finished":
		players_label.text += "\nWinner: " + str(state["winner_id"])

	print(
		"[STATE] Match: ", state["match_id"],
		" Turn: ", state["turn_number"],
		" Time: ", state["remaining_time"],
		" Seed: ", state["seed"],
		" Board: ", hash(state["board"])
	)

	_refresh_controls()


func _on_test_swap() -> void:
	var state: Dictionary = NetworkManager.get_game_state()

	if state.is_empty():
		return

	var board: Array = state["board"]
	var board_size: int = int(state["board_size"])

	for row in range(board_size):
		for column in range(board_size):
			if column + 1 < board_size:
				if board[row][column] != board[row][column + 1]:
					_send_test_move(
						Vector2i(row, column),
						Vector2i(row, column + 1)
					)
					return

			if row + 1 < board_size:
				if board[row][column] != board[row + 1][column]:
					_send_test_move(
						Vector2i(row, column),
						Vector2i(row + 1, column)
					)
					return

	feedback_label.text = "No demo swap available"


func _on_invalid_swap() -> void:
	_send_test_move(
		Vector2i(0, 0),
		Vector2i(2, 2)
	)


func _send_test_move(from_cell: Vector2i, to_cell: Vector2i) -> void:
	feedback_label.text = "Sending move..."

	var error: Error = NetworkManager.request_move(
		from_cell,
		to_cell
	)

	if error != OK and feedback_label.text == "Sending move...":
		feedback_label.text = "Move failed: " + str(error)


func _on_move_rejected(reason: String) -> void:
	feedback_label.text = "Rejected: " + reason


func _on_end_match() -> void:
	var error: Error = NetworkManager.finish_match(
		1,
		"demo_finished"
	)

	if error != OK:
		feedback_label.text = "End match failed"


func _on_game_over(winner_id: Variant, _final_state: Dictionary) -> void:
	feedback_label.text = "Game Over - Winner: " + str(winner_id)

	_refresh_controls()


func _on_rematch() -> void:
	feedback_label.text = "Rematch requested"

	var error: Error = NetworkManager.request_rematch()

	if error != OK:
		feedback_label.text = "Rematch failed: " + str(error)


func _refresh_controls() -> void:
	var online: bool = NetworkManager.peer != null
	var state: Dictionary = NetworkManager.get_game_state()
	var playing: bool = state.get("status", "") == "playing"
	var finished: bool = state.get("status", "") == "finished"

	host_button.disabled = online
	join_button.disabled = online
	leave_button.disabled = not online
	ip_input.editable = not online

	host_button.visible = state.is_empty()
	join_button.visible = state.is_empty()
	ip_input.visible = state.is_empty()
	ready_button.visible = state.is_empty()
	start_button.visible = state.is_empty()

	ready_button.disabled = true
	start_button.disabled = true
	ready_button.text = "Ready"

	test_swap_button.visible = playing
	invalid_swap_button.visible = playing
	end_match_button.visible = playing and online and multiplayer.is_server()
	rematch_button.visible = finished

	if finished:
		rematch_button.disabled = state["rematch_votes"].has(
			NetworkManager.get_local_player_id()
		)

	if not state.is_empty():
		return

	var players: Dictionary = NetworkManager.get_lobby_players()

	players_label.text = "Players: " + str(players.size()) + "/2"

	for player in players.values():
		var ready_status: String = "Ready" if player["ready"] else "Not Ready"

		players_label.text += "\n" + str(player["name"]) + ": " + ready_status

	var local_id: int = NetworkManager.get_local_player_id()

	if local_id == 0:
		return

	ready_button.disabled = false
	start_button.disabled = not NetworkManager.can_start_game()

	var peer_id: int = multiplayer.get_unique_id()

	if players.has(peer_id) and players[peer_id]["ready"]:
		ready_button.text = "Unready"


func _demo_create_state(
	match_id: String,
	match_seed: int,
	players: Dictionary
) -> Dictionary:
	return MockMatch.create_state(
		match_id,
		match_seed,
		players
	)


func _demo_execute_move(
	state: Dictionary,
	from_cell: Vector2i,
	to_cell: Vector2i
) -> Dictionary:
	return MockMatch.demo_swap(
		state,
		from_cell,
		to_cell
	)


func _demo_next_turn(state: Dictionary) -> Dictionary:
	return MockMatch.next_turn(state)
