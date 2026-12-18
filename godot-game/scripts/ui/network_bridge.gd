class_name NetworkBridge
extends Node
## Connects the gameplay screen to Masa's NetworkManager in a two-player match
## (Role 1 — UI/UX). gameplay.gd adds it automatically when the match is online.
##
##   gem swap          -> NetworkManager.request_move(from, to)
##   Special Attack    -> NetworkManager.request_special_attack()
##   game_state_updated -> gameplay.update_game_ui(state)
##   move_rejected     -> the two gems shake + a message
##   game_over         -> gameplay.show_game_over(...)
##   rematch votes     -> "Waiting for opponent (1/2)" on the Play Again button
##
## NOTE: the UI uses Vector2i(column, row) but NetworkManager uses
## Vector2i(row, column), so cells are flipped here before sending.

var _gameplay: Control
var _pending: Array = []  # last swap sent, [from, to] in (column, row)
var _opponent_left := false


func setup(gameplay: Control) -> void:
	_gameplay = gameplay
	_gameplay.set_local_player_id(NetworkManager.get_local_player_id())
	_gameplay.pause_button.hide()  # an online match can't be paused

	_gameplay.swap_requested.connect(_on_swap_requested)
	_gameplay.special_attack_requested.connect(_on_special_attack_requested)
	NetworkManager.game_state_updated.connect(_on_game_state_updated)
	NetworkManager.move_rejected.connect(_on_move_rejected)
	NetworkManager.game_over.connect(_on_game_over)
	NetworkManager.rematch_votes_changed.connect(_on_rematch_votes_changed)
	NetworkManager.host_disconnected.connect(_on_opponent_left)
	NetworkManager.player_disconnected.connect(_on_player_disconnected)

	_gameplay._last_players.clear()
	_on_game_state_updated(NetworkManager.get_game_state())


func _is_my_turn() -> bool:
	return NetworkManager.get_current_player_id() == NetworkManager.get_local_player_id()


func _on_game_state_updated(state: Dictionary) -> void:
	if state.is_empty() or not is_instance_valid(_gameplay):
		return
	var me := NetworkManager.get_local_player_id()
	if me != 0:
		_gameplay.set_local_player_id(me)  # always know if we are Player 1 or 2
	if state.get("status", "") == "playing":
		_gameplay.set_rematch_button("Play Again", false)
	_gameplay.update_game_ui(state)


func _on_swap_requested(from: Vector2i, to: Vector2i) -> void:
	if not _is_my_turn():
		_gameplay.shake_tile(to.y, to.x)
		_gameplay.show_toast("Wait for your turn!")
		return
	_pending = [from, to]
	var error := NetworkManager.request_move(Vector2i(from.y, from.x), Vector2i(to.y, to.x))
	if error != OK:
		_on_move_rejected("Move could not be sent")


func _on_move_rejected(reason: String) -> void:
	for cell in _pending:
		_gameplay.shake_tile(cell.y, cell.x)
	_pending.clear()
	_gameplay.show_toast(reason.capitalize() if reason.length() < 40 else "Move not allowed", Color(1, 0.6, 0.55))


func _on_special_attack_requested() -> void:
	if not _is_my_turn():
		_gameplay.show_toast("Wait for your turn!")
		return
	if NetworkManager.request_special_attack() != OK:
		_gameplay.show_toast("Special Attack not available", Color(1, 0.6, 0.55))


func _on_game_over(winner_id: Variant, state: Dictionary) -> void:
	if not is_instance_valid(_gameplay):
		return
	if state.get("finish_reason", "") == "opponent_disconnected":
		_on_opponent_left()
	_gameplay.show_game_over(winner_id, state)


func _on_rematch_votes_changed(votes: Array) -> void:
	var me := NetworkManager.get_local_player_id()
	if votes.has(me):
		_gameplay.set_rematch_button("Waiting for opponent (%d/2)" % votes.size(), true)
	elif not votes.is_empty():
		_gameplay.set_rematch_button("Play Again (%d/2)" % votes.size(), false)
		_gameplay.show_toast("Your opponent wants a rematch!")


func _on_player_disconnected(_id: int) -> void:
	_on_opponent_left()


func _on_opponent_left() -> void:
	if _opponent_left or not is_instance_valid(_gameplay):
		return
	_opponent_left = true
	_gameplay.show_toast("Your opponent left the match", Color(1, 0.6, 0.55))
	_gameplay.set_rematch_button("Opponent left", true)
