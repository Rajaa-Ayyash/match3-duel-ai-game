
extends RefCounted

const BOARD_SIZE := 8
const TILE_TYPES := 5
const TURN_SECONDS := 30


static func create_state(match_id: String, match_seed: int, lobby_players: Dictionary) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = match_seed

	var board: Array = []
	var players: Array = []

	for row in range(BOARD_SIZE):
		var cells: Array = []

		for column in range(BOARD_SIZE):
			cells.append(rng.randi_range(0, TILE_TYPES - 1))

		board.append(cells)

	for player_id in [1, 2]:
		for player in lobby_players.values():
			if player["id"] == player_id:
				players.append({
					"id": player_id,
					"name": player["name"],
					"health": 100,
					"shield": 0,
					"mana": 0,
					"score": 0
				})

	return {
		"schema_version": 1,
		"revision": 1,
		"match_id": match_id,
		"seed": match_seed,
		"game_mode": "multiplayer",
		"status": "playing",
		"board_size": BOARD_SIZE,
		"board": board,
		"players": players,
		"round": 1,
		"turn_number": 1,
		"current_player_id": 1,
		"remaining_time": TURN_SECONDS,
		"winner_id": null,
		"rematch_votes": []
	}


static func demo_swap(state: Dictionary, from_cell: Vector2i, to_cell: Vector2i) -> Dictionary:
	var next_state: Dictionary = state.duplicate(true)
	var board: Array = next_state["board"]

	var first_tile: int = board[from_cell.x][from_cell.y]
	var second_tile: int = board[to_cell.x][to_cell.y]

	if first_tile == second_tile:
		return {}

	board[from_cell.x][from_cell.y] = second_tile
	board[to_cell.x][to_cell.y] = first_tile

	return next_turn(next_state)


static func next_turn(state: Dictionary) -> Dictionary:
	var next_state: Dictionary = state.duplicate(true)
	var turn_number: int = int(next_state["turn_number"]) + 1

	if turn_number > 60:
		next_state["status"] = "finished"
		next_state["remaining_time"] = 0
		next_state["winner_id"] = null

		return next_state

	next_state["current_player_id"] = 3 - int(state["current_player_id"])
	next_state["turn_number"] = turn_number
	next_state["round"] = floori(float(turn_number - 1) / 2.0) + 1
	next_state["remaining_time"] = TURN_SECONDS

	return next_state
