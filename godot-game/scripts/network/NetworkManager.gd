
extends Node

signal hosting_started
signal connected_to_host
signal connection_failed
signal host_disconnected
signal player_connected(peer_id: int)
signal player_disconnected(peer_id: int)
signal lobby_updated(players: Dictionary)
signal match_state_changed(started: bool)
signal turn_changed(player_id: int, turn_number: int)
signal move_request_validated(player_id: int, from_cell: Vector2i, to_cell: Vector2i)
signal move_rejected(reason: String)
signal game_state_updated(state: Dictionary)
signal game_over(winner_id: Variant, final_state: Dictionary)
signal rematch_votes_changed(votes: Array)
signal replication_updated(data: Dictionary)

const PORT := 7000
const MAX_CLIENTS := 1
const BOARD_SIZE := 8
const VALID_TILES := [0, 1, 2, 3, 4]
const TURN_DURATION := 30
const MAX_STATE_BYTES := 65536
const ReplicaScript = preload("MatchReplica.gd")

var peer: ENetMultiplayerPeer

var _lobby_players: Dictionary = {}
var _game_state: Dictionary = {}
var _processing_action: bool = false

var _create_state: Callable
var _execute_move: Callable
var _next_turn: Callable
var _special_attack: Callable

var _turn_timer: Timer
var _replica_root: Node
var _spawner: MultiplayerSpawner
var _replica: Node


func _ready() -> void:
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected_to_server)
	multiplayer.connection_failed.connect(_on_connection_failed)
	multiplayer.server_disconnected.connect(_on_server_disconnected)

	_setup_timer()
	_setup_replication()


func _setup_timer() -> void:
	_turn_timer = Timer.new()
	_turn_timer.name = "TurnTimer"
	_turn_timer.wait_time = 1.0
	_turn_timer.one_shot = false
	_turn_timer.timeout.connect(_on_timer_timeout)

	add_child(_turn_timer)


func _setup_replication() -> void:
	_replica_root = Node.new()
	_replica_root.name = "MatchNodes"

	add_child(_replica_root)

	_spawner = MultiplayerSpawner.new()
	_spawner.name = "MultiplayerSpawner"

	add_child(_spawner)

	_spawner.spawn_path = NodePath("../MatchNodes")
	_spawner.spawn_function = _create_replica

	_spawner.spawned.connect(_on_replica_spawned)
	_spawner.despawned.connect(_on_replica_despawned)


func _create_replica(data: Variant) -> Node:
	var node = ReplicaScript.new()

	node.name = "Match_" + str(data["match_id"])
	node.setup(data)
	node.set_multiplayer_authority(1)

	return node


func _on_replica_spawned(node: Node) -> void:
	_replica = node

	var synchronizer: MultiplayerSynchronizer = node.get_node("MultiplayerSynchronizer")

	synchronizer.delta_synchronized.connect(
		_emit_replication_data.bind(node)
	)

	_emit_replication_data(node)


func _on_replica_despawned(node: Node) -> void:
	if _replica == node:
		_replica = null


func _update_replica(state: Dictionary) -> void:
	if not is_instance_valid(_replica):
		_replica = _spawner.spawn(state)

		if not is_instance_valid(_replica):
			push_error("Match replica spawn failed")
			return

	_replica.call("update_state", state)

	_emit_replication_data(_replica)


func _emit_replication_data(node: Node) -> void:
	if not is_instance_valid(node):
		return

	var data: Dictionary = node.call("get_replica_data")

	if OS.is_debug_build():
		print("[REPLICA] ", data)

	replication_updated.emit(data)


func _remove_replicas() -> void:
	_replica = null

	for node in _replica_root.get_children():
		_replica_root.remove_child(node)
		node.queue_free()


func configure_game_logic(
	create_state: Callable,
	execute_move: Callable,
	next_turn: Callable,
	special_attack: Callable = Callable()
) -> Error:
	if not _game_state.is_empty() or _processing_action:
		return ERR_BUSY

	if not create_state.is_valid():
		return ERR_INVALID_PARAMETER

	if not execute_move.is_valid():
		return ERR_INVALID_PARAMETER

	if not next_turn.is_valid():
		return ERR_INVALID_PARAMETER

	if not special_attack.is_null() and not special_attack.is_valid():
		return ERR_INVALID_PARAMETER

	_create_state = create_state
	_execute_move = execute_move
	_next_turn = next_turn
	_special_attack = special_attack

	if _is_host():
		lobby_updated.emit(get_lobby_players())

	return OK


func _call_logic(callback: Callable, args: Array) -> Dictionary:
	if not callback.is_valid():
		push_error("[NetworkManager] Game logic callback is no longer valid")
		return {}

	var result: Variant = callback.callv(args)

	if result is Dictionary:
		return result.duplicate(true)

	push_error(
		"[NetworkManager] Game logic callback must return a Dictionary, got: "
		+ type_string(typeof(result))
	)

	return {}


func _is_host() -> bool:
	return peer != null and multiplayer.is_server()


func _is_connected() -> bool:
	return (
		peer != null
		and peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED
	)


func _is_registered_peer(peer_id: int) -> bool:
	return (
		_lobby_players.has(peer_id)
		and (peer_id == 1 or multiplayer.get_peers().has(peer_id))
	)


func _has_two_players() -> bool:
	if not _is_host():
		return false

	var connected_peers: PackedInt32Array = multiplayer.get_peers()

	return (
		connected_peers.size() == 1
		and _lobby_players.size() == 2
		and _lobby_players.has(1)
		and _lobby_players.has(connected_peers[0])
	)


func host_game() -> Error:
	if peer != null:
		return ERR_ALREADY_IN_USE

	peer = ENetMultiplayerPeer.new()

	var error: Error = peer.create_server(PORT, MAX_CLIENTS)

	if error != OK:
		peer = null
		return error

	multiplayer.multiplayer_peer = peer

	_lobby_players.clear()
	_clear_game_state()
	_register_player(1, 1)

	print("Server started on port: ", PORT)

	hosting_started.emit()

	return OK


func join_game(ip: String) -> Error:
	if peer != null:
		return ERR_ALREADY_IN_USE

	ip = ip.strip_edges()

	if ip.is_empty():
		return ERR_INVALID_PARAMETER

	peer = ENetMultiplayerPeer.new()

	var error: Error = peer.create_client(ip, PORT)

	if error != OK:
		peer = null
		return error

	multiplayer.multiplayer_peer = peer

	print("Connecting to: ", ip)

	return OK


func leave_game() -> void:
	_turn_timer.stop()
	_remove_replicas()

	var old_peer: ENetMultiplayerPeer = peer
	peer = null

	if old_peer != null:
		old_peer.close()

	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()

	_lobby_players.clear()
	_clear_game_state()
	_notify_lobby_changed()

	print("Disconnected from multiplayer")


func _on_peer_connected(id: int) -> void:
	if _is_host():
		_register_player(id, 2)

	player_connected.emit(id)

	print("Peer connected: ", id)


func _on_peer_disconnected(id: int) -> void:
	if _is_host():
		if is_match_started():
			_emit_disconnect_result(1)

		_lobby_players.erase(id)

		for player_id in _lobby_players.keys():
			_lobby_players[player_id]["ready"] = false

		_remove_replicas()
		_clear_game_state()
		_notify_lobby_changed()

	player_disconnected.emit(id)

	print("Peer disconnected: ", id)


func _on_connected_to_server() -> void:
	connected_to_host.emit()


func _on_connection_failed() -> void:
	leave_game()

	connection_failed.emit()


func _on_server_disconnected() -> void:
	if is_match_started():
		_emit_disconnect_result(2)

	leave_game()

	host_disconnected.emit()


func _emit_disconnect_result(winner_id: int) -> void:
	var state: Dictionary = get_game_state()

	state["status"] = "finished"
	state["winner_id"] = winner_id
	state["remaining_time"] = 0
	state["finish_reason"] = "opponent_disconnected"

	game_over.emit(winner_id, state)


func _register_player(peer_id: int, player_id: int) -> void:
	_lobby_players[peer_id] = {
		"id": player_id,
		"peer_id": peer_id,
		"name": "Player " + str(player_id),
		"ready": false
	}

	_notify_lobby_changed()


func get_lobby_players() -> Dictionary:
	return _lobby_players.duplicate(true)


func _notify_lobby_changed() -> void:
	lobby_updated.emit(get_lobby_players())

	if _is_host() and not multiplayer.get_peers().is_empty():
		_rpc_sync_lobby.rpc(get_lobby_players())


@rpc("authority", "call_remote", "reliable")
func _rpc_sync_lobby(players: Dictionary) -> void:
	if peer == null or multiplayer.is_server():
		return

	_lobby_players = players.duplicate(true)

	lobby_updated.emit(get_lobby_players())


func set_local_ready(is_ready: bool) -> void:
	if not _is_connected() or not _game_state.is_empty():
		return

	if multiplayer.is_server():
		_set_player_ready(1, is_ready)
	else:
		_rpc_request_ready.rpc_id(1, is_ready)


@rpc("any_peer", "call_remote", "reliable")
func _rpc_request_ready(is_ready: bool) -> void:
	if not _is_host():
		return

	_set_player_ready(
		multiplayer.get_remote_sender_id(),
		is_ready
	)


func _set_player_ready(peer_id: int, is_ready: bool) -> void:
	if not _is_host() or not _game_state.is_empty():
		return

	if not _is_registered_peer(peer_id):
		return

	_lobby_players[peer_id]["ready"] = is_ready

	_notify_lobby_changed()


func can_start_game() -> bool:
	if not _is_connected() or not _has_two_players():
		return false

	if not _game_state.is_empty() or _processing_action:
		return false

	if not _create_state.is_valid():
		return false

	if not _execute_move.is_valid():
		return false

	if not _next_turn.is_valid():
		return false

	for player in _lobby_players.values():
		if not player["ready"]:
			return false

	return true


func start_game() -> Error:
	if not _is_host():
		return ERR_UNAUTHORIZED

	if not can_start_game():
		return ERR_BUSY

	return _start_new_match()


func _start_new_match() -> Error:
	if not _is_host():
		return ERR_UNAUTHORIZED

	if not _has_two_players():
		return ERR_CONNECTION_ERROR

	if _processing_action:
		return ERR_BUSY

	if not _create_state.is_valid():
		return ERR_UNCONFIGURED

	var match_id: String = Crypto.new().generate_random_bytes(16).hex_encode()
	var match_seed: int = randi()

	if match_id.is_empty():
		return ERR_CANT_CREATE

	_processing_action = true

	var state: Dictionary = _call_logic(
		_create_state,
		[match_id, match_seed, get_lobby_players()]
	)

	_processing_action = false

	if state.is_empty():
		return ERR_INVALID_DATA

	if state.get("status", "") != "playing":
		return ERR_INVALID_DATA

	if state.get("turn_number", 0) != 1:
		return ERR_INVALID_DATA

	state["schema_version"] = 1
	state["match_id"] = match_id
	state["seed"] = match_seed
	state["revision"] = 1
	state["game_mode"] = "multiplayer"
	state["remaining_time"] = TURN_DURATION
	state["rematch_votes"] = []

	return _publish_game_state(state)


func is_match_started() -> bool:
	return _game_state.get("status", "") == "playing"


func get_game_state() -> Dictionary:
	return _game_state.duplicate(true)


func get_match_seed() -> int:
	return int(_game_state.get("seed", 0))


func get_current_player_id() -> int:
	return int(_game_state.get("current_player_id", 0))


func get_turn_number() -> int:
	return int(_game_state.get("turn_number", 0))


func get_local_player_id() -> int:
	if not _is_connected():
		return 0

	var local_id: int = multiplayer.get_unique_id()

	if not _lobby_players.has(local_id):
		return 0

	return int(_lobby_players[local_id]["id"])


func is_player_turn(peer_id: int) -> bool:
	if not is_match_started():
		return false

	if not _lobby_players.has(peer_id):
		return false

	return int(_lobby_players[peer_id]["id"]) == get_current_player_id()


func serialize_game_state() -> PackedByteArray:
	return var_to_bytes(_game_state)


func _fail(message: String) -> bool:
	push_error("[NetworkManager] Invalid state: " + message)

	return false


func _valid_state(state: Dictionary) -> bool:
	for key in [
		"schema_version",
		"match_id",
		"seed",
		"revision",
		"game_mode",
		"status",
		"board_size",
		"board",
		"players",
		"round",
		"turn_number",
		"current_player_id",
		"remaining_time",
		"winner_id",
		"rematch_votes"
	]:
		if not state.has(key):
			return _fail("Missing key '%s'" % key)

	if not state["schema_version"] is int or state["schema_version"] != 1:
		return _fail("Unsupported schema_version")

	if not state["match_id"] is String or state["match_id"].is_empty():
		return _fail("match_id must be a non-empty String")

	if not state["seed"] is int:
		return _fail("seed must be an integer")

	if not state["revision"] is int or state["revision"] < 1:
		return _fail("revision must be a positive integer")

	if state["game_mode"] != "multiplayer":
		return _fail("Invalid game mode")

	if state["status"] not in ["playing", "finished"]:
		return _fail(
			"Status must be playing or finished, got: "
			+ str(state["status"])
		)

	if not state["board_size"] is int or state["board_size"] != BOARD_SIZE:
		return _fail(
			"board_size must be %d, got: %s"
			% [BOARD_SIZE, str(state["board_size"])]
		)

	if not state["current_player_id"] is int or state["current_player_id"] not in [1, 2]:
		return _fail("current_player_id must be 1 or 2")

	if not state["turn_number"] is int or state["turn_number"] < 1:
		return _fail("turn_number must be a positive integer")

	if not state["round"] is int or state["round"] < 1:
		return _fail("round must be a positive integer")

	if not state["remaining_time"] is int:
		return _fail("remaining_time must be an integer")

	if state["remaining_time"] < 0 or state["remaining_time"] > TURN_DURATION:
		return _fail("remaining_time is outside the allowed range")

	if state["winner_id"] != null:
		if not state["winner_id"] is int or state["winner_id"] not in [1, 2]:
			return _fail("winner_id must be null, 1 or 2")

	if state["status"] == "playing" and state["winner_id"] != null:
		return _fail("An active match cannot have a winner")

	if state["status"] == "finished" and state["remaining_time"] != 0:
		return _fail("A finished match must have zero remaining time")

	if not state["board"] is Array or state["board"].size() != BOARD_SIZE:
		return _fail(
			"board must be an Array with %d rows" % BOARD_SIZE
		)

	for r in range(BOARD_SIZE):
		var row: Variant = state["board"][r]

		if not row is Array or row.size() != BOARD_SIZE:
			return _fail(
				"Row %d must be an Array of %d tiles"
				% [r, BOARD_SIZE]
			)

		for c in range(BOARD_SIZE):
			var tile: Variant = row[c]

			if not tile is int or tile not in VALID_TILES:
				return _fail(
					"Invalid tile at row %d col %d: %s"
					% [r, c, str(tile)]
				)

	if not state["players"] is Array or state["players"].size() != 2:
		return _fail("players must be an Array of two entries")

	var player_ids: Array = []

	for player in state["players"]:
		if not player is Dictionary:
			return _fail("Each player must be a Dictionary")

		for key in [
			"id",
			"name",
			"health",
			"shield",
			"mana",
			"score"
		]:
			if not player.has(key):
				return _fail("Player is missing key '%s'" % key)

		if not player["id"] is int or player["id"] not in [1, 2]:
			return _fail("Invalid player ID")

		if player_ids.has(player["id"]):
			return _fail("Duplicate player ID")

		player_ids.append(player["id"])

		if not player["name"] is String:
			return _fail("Player name must be a String")

		for resource in ["health", "shield", "mana", "score"]:
			if not player[resource] is int or player[resource] < 0:
				return _fail(
					"Invalid player resource '%s'" % resource
				)

	if not state["rematch_votes"] is Array:
		return _fail("rematch_votes must be an Array")

	var seen_votes: Array = []

	for vote in state["rematch_votes"]:
		if not vote is int or vote not in [1, 2]:
			return _fail("Invalid rematch voter")

		if seen_votes.has(vote):
			return _fail("Duplicate rematch vote")

		seen_votes.append(vote)

	if state["status"] == "playing" and not seen_votes.is_empty():
		return _fail("An active match cannot have rematch votes")

	return true


func _publish_game_state(state: Dictionary) -> Error:
	if not _is_host():
		return ERR_UNAUTHORIZED

	if not _has_two_players():
		return ERR_CONNECTION_ERROR

	var next_state: Dictionary = state.duplicate(true)

	if next_state.get("match_id", "") == _game_state.get("match_id", ""):
		next_state["revision"] = int(_game_state.get("revision", 0)) + 1
	else:
		next_state["revision"] = 1

	if not _valid_state(next_state):
		return ERR_INVALID_DATA

	var payload: PackedByteArray = var_to_bytes(next_state)

	if payload.is_empty() or payload.size() > MAX_STATE_BYTES:
		push_error("[NetworkManager] Invalid serialized state size")
		return ERR_INVALID_DATA

	var target: int = multiplayer.get_peers()[0]
	var error: Error = rpc_id(target, "_rpc_receive_state", payload)

	if error != OK:
		return error

	var previous_match: String = str(_game_state.get("match_id", ""))
	var previous_turn: int = get_turn_number()

	_apply_game_state(next_state)
	_update_replica(next_state)

	if is_match_started():
		if (
			_turn_timer.is_stopped()
			or previous_match != next_state["match_id"]
			or previous_turn != get_turn_number()
		):
			_turn_timer.start()
	else:
		_turn_timer.stop()

	return OK


@rpc("authority", "call_remote", "reliable")
func _rpc_receive_state(payload: PackedByteArray) -> void:
	if peer == null or multiplayer.is_server():
		return

	if payload.is_empty() or payload.size() > MAX_STATE_BYTES:
		return

	var decoded: Variant = bytes_to_var(payload)

	if not decoded is Dictionary:
		push_error("[NetworkManager] Received state is not a Dictionary")
		return

	sync_game_state(decoded)


func sync_game_state(state: Dictionary) -> void:
	if peer == null or multiplayer.is_server():
		return

	if not _valid_state(state):
		return

	if not _game_state.is_empty():
		if state["match_id"] == _game_state["match_id"]:
			if int(state["revision"]) <= int(_game_state["revision"]):
				return
		elif _game_state.get("status") != "finished":
			return

	_apply_game_state(state)


func _apply_game_state(state: Dictionary) -> void:
	var was_started: bool = is_match_started()
	var old_match: String = str(_game_state.get("match_id", ""))
	var old_player: int = get_current_player_id()
	var old_turn: int = get_turn_number()
	var old_status: String = str(_game_state.get("status", ""))
	var old_votes: Array = _game_state.get("rematch_votes", [])

	_game_state = state.duplicate(true)

	if was_started != is_match_started():
		match_state_changed.emit(is_match_started())

	if (
		old_match != str(_game_state.get("match_id", ""))
		or old_player != get_current_player_id()
		or old_turn != get_turn_number()
	):
		turn_changed.emit(
			get_current_player_id(),
			get_turn_number()
		)

	var new_votes: Array = _game_state.get("rematch_votes", [])

	if old_votes != new_votes:
		rematch_votes_changed.emit(new_votes.duplicate())

	game_state_updated.emit(get_game_state())

	if _game_state.get("status", "") == "finished" and old_status != "finished":
		game_over.emit(
			_game_state.get("winner_id"),
			get_game_state()
		)


func _clear_game_state() -> void:
	_turn_timer.stop()
	_processing_action = false

	_apply_game_state({})


func _validate_action(peer_id: int, match_id: String, turn: int) -> String:
	if not _is_host() or not is_match_started():
		return "Match has not started"

	if not _is_registered_peer(peer_id):
		return "Unknown player"

	if _processing_action:
		return "Another action is being processed"

	if match_id != _game_state["match_id"]:
		return "Invalid match"

	if turn != get_turn_number():
		return "Invalid turn number"

	if not is_player_turn(peer_id):
		return "It is not your turn"

	if int(_game_state["remaining_time"]) <= 0:
		return "Turn time expired"

	return ""


func _is_inside_board(cell: Vector2i) -> bool:
	return (
		cell.x >= 0
		and cell.x < BOARD_SIZE
		and cell.y >= 0
		and cell.y < BOARD_SIZE
	)


func _are_cells_adjacent(from_cell: Vector2i, to_cell: Vector2i) -> bool:
	var distance: int = (
		absi(from_cell.x - to_cell.x)
		+ absi(from_cell.y - to_cell.y)
	)

	return distance == 1


func request_move(from_cell: Vector2i, to_cell: Vector2i) -> Error:
	if not _is_connected():
		return ERR_CONNECTION_ERROR

	var match_id: String = str(_game_state.get("match_id", ""))

	if multiplayer.is_server():
		return _server_handle_move(
			1,
			from_cell,
			to_cell,
			match_id,
			get_turn_number()
		)

	return rpc_id(
		1,
		"_rpc_request_move",
		from_cell,
		to_cell,
		match_id,
		get_turn_number()
	)


@rpc("any_peer", "call_remote", "reliable")
func _rpc_request_move(
	from_cell: Vector2i,
	to_cell: Vector2i,
	match_id: String,
	turn: int
) -> void:
	if not _is_host():
		return

	_server_handle_move(
		multiplayer.get_remote_sender_id(),
		from_cell,
		to_cell,
		match_id,
		turn
	)


func _server_handle_move(
	peer_id: int,
	from_cell: Vector2i,
	to_cell: Vector2i,
	match_id: String,
	turn: int
) -> Error:
	var reason: String = _validate_action(peer_id, match_id, turn)

	if reason.is_empty():
		if not _is_inside_board(from_cell):
			reason = "Invalid source cell"
		elif not _is_inside_board(to_cell):
			reason = "Invalid destination cell"
		elif not _are_cells_adjacent(from_cell, to_cell):
			reason = "Cells must be adjacent"

	if not reason.is_empty():
		_reject_move(peer_id, reason)
		return ERR_INVALID_DATA

	if not _execute_move.is_valid():
		_reject_move(peer_id, "Game logic unavailable")
		return ERR_UNCONFIGURED

	var player_id: int = int(_lobby_players[peer_id]["id"])

	_processing_action = true

	var state: Dictionary = _call_logic(
		_execute_move,
		[get_game_state(), from_cell, to_cell]
	)

	if state.is_empty():
		var rejected_state: Dictionary = get_game_state()
		var player: Dictionary = rejected_state["players"][player_id - 1]

		if player.has("statistics"):
			player["statistics"]["invalid_moves"] += 1
			var sync_error: Error = _publish_game_state(rejected_state)

			if sync_error != OK:
				push_warning("Could not synchronize invalid move statistics")

		_processing_action = false
		_reject_move(peer_id, "Swap must create a match")
		return ERR_INVALID_DATA

	var error: Error = _commit_action(state)

	_processing_action = false

	if error != OK:
		_reject_move(peer_id, "Move rejected by game logic")
		return error

	move_request_validated.emit(
		player_id,
		from_cell,
		to_cell
	)

	return OK


func _commit_action(state: Dictionary) -> Error:
	if state.is_empty() or not is_match_started():
		return ERR_INVALID_DATA

	var next_state: Dictionary = state.duplicate(true)

	if next_state.get("status", "") == "playing":
		if next_state.get("turn_number", 0) != get_turn_number() + 1:
			push_error("[NetworkManager] Game logic returned an invalid next turn")
			return ERR_INVALID_DATA

		if next_state.get("current_player_id", 0) != 3 - get_current_player_id():
			push_error("[NetworkManager] Game logic returned an invalid next player")
			return ERR_INVALID_DATA

		next_state["remaining_time"] = TURN_DURATION

	elif next_state.get("status", "") == "finished":
		next_state["remaining_time"] = 0

	else:
		push_error("[NetworkManager] Game logic returned an invalid match status")
		return ERR_INVALID_DATA

	next_state["match_id"] = _game_state["match_id"]
	next_state["seed"] = _game_state["seed"]
	next_state["schema_version"] = 1
	next_state["game_mode"] = "multiplayer"
	next_state["rematch_votes"] = []

	return _publish_game_state(next_state)


func _reject_move(peer_id: int, reason: String) -> void:
	print("Rejected: ", reason)

	if peer_id == multiplayer.get_unique_id():
		move_rejected.emit(reason)
	elif multiplayer.get_peers().has(peer_id):
		_rpc_move_rejected.rpc_id(peer_id, reason)


@rpc("authority", "call_remote", "reliable")
func _rpc_move_rejected(reason: String) -> void:
	if peer == null or multiplayer.is_server():
		return

	print("Rejected by host: ", reason)

	move_rejected.emit(reason)


func request_special_attack() -> Error:
	if not _is_connected():
		return ERR_CONNECTION_ERROR

	var match_id: String = str(_game_state.get("match_id", ""))

	if multiplayer.is_server():
		return _server_special_attack(
			1,
			match_id,
			get_turn_number()
		)

	return rpc_id(
		1,
		"_rpc_special_attack",
		match_id,
		get_turn_number()
	)


@rpc("any_peer", "call_remote", "reliable")
func _rpc_special_attack(match_id: String, turn: int) -> void:
	if not _is_host():
		return

	_server_special_attack(
		multiplayer.get_remote_sender_id(),
		match_id,
		turn
	)


func _server_special_attack(peer_id: int, match_id: String, turn: int) -> Error:
	var reason: String = _validate_action(peer_id, match_id, turn)

	if not reason.is_empty():
		_reject_move(peer_id, reason)
		return ERR_INVALID_DATA

	if not _special_attack.is_valid():
		_reject_move(peer_id, "Special attack unavailable")
		return ERR_UNCONFIGURED

	_processing_action = true

	var state: Dictionary = _call_logic(
		_special_attack,
		[get_game_state()]
	)

	var error: Error = _commit_action(state)

	_processing_action = false

	if error != OK:
		_reject_move(peer_id, "Special attack rejected")

	return error


func advance_turn() -> Error:
	if not _is_host():
		return ERR_UNAUTHORIZED

	if not is_match_started() or _processing_action:
		return ERR_BUSY

	if not _next_turn.is_valid():
		return ERR_UNCONFIGURED

	_processing_action = true

	var state: Dictionary = _call_logic(
		_next_turn,
		[get_game_state()]
	)

	var error: Error = _commit_action(state)

	_processing_action = false

	return error


func _on_timer_timeout() -> void:
	if not _is_host() or not is_match_started():
		_turn_timer.stop()
		return

	if _processing_action:
		return

	var state: Dictionary = get_game_state()

	state["remaining_time"] = maxi(
		0,
		int(state["remaining_time"]) - 1
	)

	if state["remaining_time"] == 0:
		_processing_action = true

		var next_state: Dictionary = _call_logic(
			_next_turn,
			[state]
		)

		var error: Error = _commit_action(next_state)

		_processing_action = false

		if error != OK:
			push_error("[NetworkManager] Could not advance the turn")

			var finish_error: Error = finish_match(
				null,
				"turn_advance_failed"
			)

			if finish_error != OK:
				push_error("[NetworkManager] Could not finish the failed match")

	else:
		var error: Error = _publish_game_state(state)

		if error != OK:
			push_error(
				"[NetworkManager] Could not synchronize the timer: "
				+ str(error)
			)


func finish_match(
	winner_id: Variant,
	reason: String = "game_over"
) -> Error:
	if not _is_host():
		return ERR_UNAUTHORIZED

	if not is_match_started() or _processing_action:
		return ERR_BUSY

	if winner_id != null:
		if not winner_id is int or winner_id not in [1, 2]:
			return ERR_INVALID_PARAMETER

	var state: Dictionary = get_game_state()

	state["status"] = "finished"
	state["winner_id"] = winner_id
	state["remaining_time"] = 0
	state["finish_reason"] = reason

	return _publish_game_state(state)


func request_rematch() -> Error:
	if not _is_connected():
		return ERR_CONNECTION_ERROR

	if _game_state.get("status", "") != "finished":
		return ERR_BUSY

	var match_id: String = str(_game_state["match_id"])

	if multiplayer.is_server():
		return _server_rematch_vote(1, match_id)

	return rpc_id(1, "_rpc_rematch_vote", match_id)


@rpc("any_peer", "call_remote", "reliable")
func _rpc_rematch_vote(match_id: String) -> void:
	if not _is_host():
		return

	_server_rematch_vote(
		multiplayer.get_remote_sender_id(),
		match_id
	)


func _server_rematch_vote(peer_id: int, match_id: String) -> Error:
	if not _is_host() or not _has_two_players():
		return ERR_CONNECTION_ERROR

	if not _is_registered_peer(peer_id):
		return ERR_UNAUTHORIZED

	if _game_state.get("status", "") != "finished":
		return ERR_BUSY

	if _processing_action:
		return ERR_BUSY

	if match_id != _game_state["match_id"]:
		return ERR_INVALID_DATA

	var state: Dictionary = get_game_state()
	var votes: Array = state["rematch_votes"]
	var player_id: int = int(_lobby_players[peer_id]["id"])

	if not votes.has(player_id):
		votes.append(player_id)

		var error: Error = _publish_game_state(state)

		if error != OK:
			return error

	if votes.size() == 2:
		var error: Error = _start_new_match()

		if error != OK:
			push_error("[NetworkManager] Could not start rematch")

			var reset_state: Dictionary = get_game_state()
			reset_state["rematch_votes"] = []

			var reset_error: Error = _publish_game_state(reset_state)

			if reset_error != OK:
				push_error("[NetworkManager] Could not reset rematch votes")

			return error

	return OK
