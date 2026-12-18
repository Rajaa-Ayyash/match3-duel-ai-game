extends RefCounted

const TURN_SECONDS := 30

static func create_state(match_id: String, match_seed: int, lobby_players: Dictionary) -> Dictionary:
	var players: Array = []

	for id in [1, 2]:
		for player in lobby_players.values():
			if player["id"] == id:
				players.append(MatchRules.new_player(id, player["name"]))

	return {
		"schema_version": 1,
		"revision": 1,
		"match_id": match_id,
		"seed": match_seed,
		"game_mode": "multiplayer",
		"status": "playing",
		"board_size": MatchRules.SIZE,
		"board": MatchRules.new_board(),
		"players": players,
		"round": 1,
		"turn_number": 1,
		"current_player_id": 1,
		"remaining_time": TURN_SECONDS,
		"winner_id": null,
		"rematch_votes": []
	}


static func execute_move(state: Dictionary, from_cell: Vector2i, to_cell: Vector2i) -> Dictionary:
	var next := state.duplicate(true)
	var a := Vector2i(from_cell.y, from_cell.x)
	var b := Vector2i(to_cell.y, to_cell.x)
	var board := MatchRules.swapped(next["board"], a, b)
	var cells := MatchRules.find_matches(board)

	if cells.is_empty():
		return {}

	var id: int = next["current_player_id"]
	var me: Dictionary = next["players"][id - 1]
	var enemy: Dictionary = next["players"][2 - id]

	me["statistics"]["valid_moves"] += 1

	while not cells.is_empty():
		MatchRules.apply_tiles(
			MatchRules.count_tiles(board, cells), me, enemy
		)
		var result := MatchRules.collapse(board, cells)
		board = result["board"]

		if enemy["health"] <= 0:
			break

		cells = MatchRules.find_matches(board)

	next["board"] = board
	return _complete_turn(next)


static func special_attack(state: Dictionary) -> Dictionary:
	var next := state.duplicate(true)
	var id: int = next["current_player_id"]
	var me: Dictionary = next["players"][id - 1]
	var enemy: Dictionary = next["players"][2 - id]

	if me["mana"] < MatchRules.SPECIAL_COST:
		return {}

	MatchRules.apply_special(me, enemy)
	return _complete_turn(next)


static func next_turn(state: Dictionary) -> Dictionary:
	var next := state.duplicate(true)
	var id: int = next["current_player_id"]

	next["players"][id - 1]["statistics"]["timeouts"] += 1

	return _complete_turn(next)


static func _complete_turn(state: Dictionary) -> Dictionary:
	var id: int = state["current_player_id"]
	var me: Dictionary = state["players"][id - 1]
	var enemy: Dictionary = state["players"][2 - id]

	me["statistics"]["turns_played"] += 1

	if enemy["health"] <= 0:
		return _finish(state, id)

	if id == 2 and state["round"] >= MatchRules.MAX_ROUNDS:
		return _finish(
			state,
			MatchRules.winner_on_points(
				state["players"][0],
				state["players"][1]
			)
		)

	if MatchRules.valid_moves(state["board"]).is_empty():
		state["board"] = MatchRules.new_board()

	state["current_player_id"] = 3 - id
	state["turn_number"] += 1
	state["round"] = floori(
		float(state["turn_number"] - 1) / 2.0
	) + 1
	state["remaining_time"] = TURN_SECONDS

	return state


static func _finish(state: Dictionary, winner: Variant) -> Dictionary:
	state["status"] = "finished"
	state["winner_id"] = winner
	state["remaining_time"] = 0
	return state