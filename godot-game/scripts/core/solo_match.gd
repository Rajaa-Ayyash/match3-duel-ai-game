class_name SoloMatch
extends Node
## Runs a Single Player match: you (id 1) against the computer (id 2).
## gameplay.gd adds it automatically. The difficulty comes from Levels.current.
## Rules are in MatchRules; everything on screen is drawn by gameplay.gd.

const THINK_TIME := 0.9

var _ui: Control
var _level: Dictionary
var _state: Dictionary
var _busy := true      # true while gems are moving: no input, timer stopped
var _finished := false
var _clock := 0.0
var _started_at := 0


func setup(ui: Control) -> void:
	_ui = ui
	_level = Levels.info()
	_started_at = Time.get_ticks_msec()
	_state = {
		"status": "playing", "winner_id": null,
		"round": 1, "current_player_id": 1, "remaining_time": _level["turn_seconds"],
		"board": MatchRules.new_board(),
		"players": [
			MatchRules.new_player(1, "You"),
			MatchRules.new_player(2, _level["opponent"], _level["shield"], _level["mana"]),
		],
	}
	_ui.swap_requested.connect(_on_swap_requested)
	_ui.special_attack_requested.connect(_on_special_attack_requested)
	_ui._last_players.clear()
	_refresh()
	_ui.show_toast("Level %d: %s" % [Levels.current, _level["name"]])
	_busy = false


## Ends the match quietly (used by the debug preview keys).
func stop() -> void:
	_finished = true


func _process(delta: float) -> void:
	if _busy or _finished or _state["current_player_id"] != 1:
		return
	_clock += delta
	if _clock < 1.0:
		return
	_clock -= 1.0
	_state["remaining_time"] -= 1
	_refresh()
	if _state["remaining_time"] <= 0:
		_player(1)["statistics"]["timeouts"] += 1
		_ui.show_toast("Time's up!")
		_end_turn()


func _player(id: int) -> Dictionary:
	return _state["players"][id - 1]


func _refresh() -> void:
	_ui.update_game_ui(_state)


func _my_turn() -> bool:
	return not _busy and not _finished and _state["current_player_id"] == 1


# ---------- Player actions ----------

func _on_swap_requested(a: Vector2i, b: Vector2i) -> void:
	if _finished:
		return
	if not _my_turn():
		_ui.show_toast("Wait for your turn!")
		return
	if MatchRules.find_matches(MatchRules.swapped(_state["board"], a, b)).is_empty():
		_busy = true
		_player(1)["statistics"]["invalid_moves"] += 1
		await _ui.animate_swap(a, b, true)
		_ui.shake_tile(a.y, a.x)
		_busy = false
		return
	_play_swap(a, b)


func _on_special_attack_requested() -> void:
	if _my_turn() and _player(1)["mana"] >= MatchRules.SPECIAL_COST:
		_play_special()


# ---------- Turns (both sides use these) ----------

func _play_swap(a: Vector2i, b: Vector2i) -> void:
	_busy = true
	var id: int = _state["current_player_id"]
	_player(id)["statistics"]["valid_moves"] += 1
	await _ui.animate_swap(a, b)
	_state["board"] = MatchRules.swapped(_state["board"], a, b)
	_refresh()

	var combo := 0
	var cells := MatchRules.find_matches(_state["board"])
	while not cells.is_empty():
		combo += 1
		if combo > 1:
			_ui.show_toast("Combo x%d!" % combo)
		await _ui.animate_match(cells)
		MatchRules.apply_tiles(
			MatchRules.count_tiles(_state["board"], cells), _player(id), _player(3 - id))
		var result := MatchRules.collapse(_state["board"], cells)
		_state["board"] = result["board"]
		_refresh()
		await _ui.animate_fall(result["falls"])
		if _player(3 - id)["health"] <= 0:
			break
		cells = MatchRules.find_matches(_state["board"])
	_end_turn()


func _play_special() -> void:
	_busy = true
	var id: int = _state["current_player_id"]
	MatchRules.apply_special(_player(id), _player(3 - id))
	_ui.show_toast("Special Attack!")
	_refresh()
	await get_tree().create_timer(0.8, false).timeout
	_end_turn()


func _end_turn() -> void:
	if _finished:
		return
	_busy = true
	var id: int = _state["current_player_id"]
	_player(id)["statistics"]["turns_played"] += 1
	if _player(3 - id)["health"] <= 0:
		_finish(id)
		return
	if id == 2:
		if _state["round"] >= MatchRules.MAX_ROUNDS:
			_finish(MatchRules.winner_on_points(_player(1), _player(2)))
			return
		_state["round"] += 1

	if MatchRules.valid_moves(_state["board"]).is_empty():
		_ui.show_toast("No moves left - new gems!")
		_state["board"] = MatchRules.new_board()
	_state["current_player_id"] = 3 - id
	_state["remaining_time"] = _level["turn_seconds"]
	_clock = 0.0
	_refresh()
	if id == 1:
		_computer_turn()
	else:
		_busy = false


func _computer_turn() -> void:
	await get_tree().create_timer(THINK_TIME, false).timeout
	if _finished:
		return
	var me := _player(2)
	if me["mana"] >= MatchRules.SPECIAL_COST and randf() < _level["skill"]:
		SoundManager.play("special")
		_play_special()
		return
	var move := MatchRules.pick_move(_state["board"], me, _player(1), _level["skill"])
	_play_swap(move[0], move[1])


func _finish(winner_id: Variant) -> void:
	_finished = true
	_state["status"] = "finished"
	_state["winner_id"] = winner_id
	_state["remaining_time"] = 0
	var stars := 0
	if winner_id == 1:
		stars = Levels.stars_for_health(_player(1)["health"])
		Levels.save_win(Levels.current, stars)
	# Real match data for Rajaa's AI analysis.
	_ui.set_match_analysis_data(MatchAnalysisAdapter.build_payload(
		_state, 1, int((Time.get_ticks_msec() - _started_at) / 1000.0)))
	_ui.show_game_over(winner_id, _state)
	_ui.show_level_result(stars)
