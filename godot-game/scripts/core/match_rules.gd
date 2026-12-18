class_name MatchRules
extends RefCounted
## Pure match-3 rules, taken from ai-backend/knowledge/game_rules.json and
## game_mechanics.json. No UI here, so it can be tested or replaced on its own.
##
## board[row][col] holds 0 Fire, 1 Water, 2 Nature, 3 Lightning, 4 Magic.
## Cells are Vector2i(col, row), the same as gameplay.gd uses.

const SIZE := 8
const TILE_TYPES := 5
const EMPTY := -1
const MAX_ROUNDS := 30
const MAX_HEALTH := 100
const MAX_SHIELD := 30
const MAX_MANA := 30
const SPECIAL_COST := 20
const SPECIAL_DAMAGE := 15
const ELEMENTS := ["fire", "water", "nature", "lightning", "magic"]


## A new board: no ready-made matches and at least one possible move.
static func new_board() -> Array:
	while true:
		var board := []
		for r in SIZE:
			var row := []
			for c in SIZE:
				row.append(randi() % TILE_TYPES)
			board.append(row)
		if find_matches(board).is_empty() and not valid_moves(board).is_empty():
			return board
	return []


## Every cell that is part of 3+ equal gems in a line (each cell once).
static func find_matches(board: Array) -> Array:
	var found := {}
	for line in SIZE:
		for horizontal in [true, false]:
			var start := 0
			for i in range(1, SIZE + 1):
				var same := false
				if i < SIZE:
					same = _line_tile(board, line, i, horizontal) == _line_tile(board, line, start, horizontal)
				if same:
					continue
				if i - start >= 3 and _line_tile(board, line, start, horizontal) != EMPTY:
					for k in range(start, i):
						found[Vector2i(k, line) if horizontal else Vector2i(line, k)] = true
				start = i
	return found.keys()


static func _line_tile(board: Array, line: int, i: int, horizontal: bool) -> int:
	return board[line][i] if horizontal else board[i][line]


static func swapped(board: Array, a: Vector2i, b: Vector2i) -> Array:
	var next := board.duplicate(true)
	next[a.y][a.x] = board[b.y][b.x]
	next[b.y][b.x] = board[a.y][a.x]
	return next


## All swaps [a, b] that create a match.
static func valid_moves(board: Array) -> Array:
	var moves := []
	for r in SIZE:
		for c in SIZE:
			var a := Vector2i(c, r)
			for b in [Vector2i(c + 1, r), Vector2i(c, r + 1)]:
				if b.x < SIZE and b.y < SIZE and not find_matches(swapped(board, a, b)).is_empty():
					moves.append([a, b])
	return moves


## How many gems of each element are in these cells.
static func count_tiles(board: Array, cells: Array) -> Array:
	var counts := [0, 0, 0, 0, 0]
	for cell in cells:
		counts[board[cell.y][cell.x]] += 1
	return counts


## Removes the cells, drops the gems above and refills from the top.
## Returns {board, falls}; falls[cell] = how many rows that gem fell.
static func collapse(board: Array, cells: Array) -> Dictionary:
	var next := board.duplicate(true)
	var falls := {}
	for cell in cells:
		next[cell.y][cell.x] = EMPTY
	for c in SIZE:
		var write := SIZE - 1
		for r in range(SIZE - 1, -1, -1):
			if next[r][c] == EMPTY:
				continue
			if r != write:
				next[write][c] = next[r][c]
				falls[Vector2i(c, write)] = write - r
			write -= 1
		var missing := write + 1
		for r in missing:
			next[r][c] = randi() % TILE_TYPES
			falls[Vector2i(c, r)] = missing
	return {"board": next, "falls": falls}


static func new_player(id: int, player_name: String, shield := 0, mana := 0) -> Dictionary:
	return {
		"id": id, "name": player_name, "health": MAX_HEALTH,
		"shield": shield, "mana": mana, "score": 0,
		"statistics": {
			"turns_played": 0, "valid_moves": 0, "invalid_moves": 0,
			"damage_dealt": 0, "damage_received": 0, "healing_received": 0,
			"shield_gained": 0, "mana_gained": 0, "special_attacks_used": 0,
			"timeouts": 0,
			"tiles_matched": {"fire": 0, "water": 0, "nature": 0, "lightning": 0, "magic": 0},
		},
	}


## Applies one batch of matched gems to both players (changes them in place).
static func apply_tiles(counts: Array, me: Dictionary, enemy: Dictionary) -> void:
	var stats: Dictionary = me["statistics"]
	for i in TILE_TYPES:
		stats["tiles_matched"][ELEMENTS[i]] += counts[i]
		me["score"] += counts[i]
	_hit(me, enemy, counts[0] * 3, false)
	_hit(me, enemy, counts[3] * 2, true)
	stats["shield_gained"] += _gain(me, "shield", counts[1] * 2, MAX_SHIELD)
	stats["healing_received"] += _gain(me, "health", counts[2] * 2, MAX_HEALTH)
	stats["mana_gained"] += _gain(me, "mana", counts[4] * 2, MAX_MANA)


static func apply_special(me: Dictionary, enemy: Dictionary) -> void:
	me["mana"] -= SPECIAL_COST
	me["statistics"]["special_attacks_used"] += 1
	_hit(me, enemy, SPECIAL_DAMAGE, false)


static func _gain(p: Dictionary, key: String, amount: int, limit: int) -> int:
	var before: int = p[key]
	p[key] = mini(before + amount, limit)
	return p[key] - before


static func _hit(me: Dictionary, enemy: Dictionary, damage: int, ignores_shield: bool) -> void:
	if not ignores_shield:
		var blocked := mini(enemy["shield"], damage)
		enemy["shield"] -= blocked
		damage -= blocked
	var dealt := mini(enemy["health"], damage)
	enemy["health"] -= dealt
	me["statistics"]["damage_dealt"] += dealt
	enemy["statistics"]["damage_received"] += dealt


## After the last round: more health wins, then more shield, else null (draw).
static func winner_on_points(a: Dictionary, b: Dictionary) -> Variant:
	for key in ["health", "shield"]:
		if a[key] != b[key]:
			return a["id"] if a[key] > b[key] else b["id"]
	return null


## The computer's move. skill 0..1 = chance to play the best move it sees,
## otherwise it plays a random valid move.
static func pick_move(board: Array, me: Dictionary, enemy: Dictionary, skill: float) -> Array:
	var moves := valid_moves(board)
	if randf() >= skill:
		return moves.pick_random()
	var best: Array = moves[0]
	var best_value := -1.0
	for move in moves:
		var after := swapped(board, move[0], move[1])
		var n := count_tiles(after, find_matches(after))
		var value: float = maxi(n[0] * 3 - enemy["shield"], 0) + n[0] * 0.5 + n[3] * 2
		value += mini(n[1] * 2, MAX_SHIELD - me["shield"]) * 0.6
		value += mini(n[2] * 2, MAX_HEALTH - me["health"]) * 0.8
		value += mini(n[4] * 2, MAX_MANA - me["mana"]) * 0.7
		if value > best_value:
			best_value = value
			best = move
	return best
