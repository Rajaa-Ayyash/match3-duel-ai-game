extends RefCounted
class_name MatchStatistics

const FIELDS = ["turns_played", "valid_moves", "invalid_moves", "damage_dealt", "damage_received", "healing_received", "shield_gained", "mana_gained", "special_attacks_used", "timeouts"]
const ELEMENTS = ["fire", "water", "nature", "lightning", "magic"]
var players: Array = []
var duration_seconds: float = 0.0
var completed_rounds: int = 0

func _init():
	reset()

func reset():
	players.clear()
	for player in range(2):
		var row = {}
		for key in FIELDS:
			row[key] = 0
		var tiles = {}
		for element in ELEMENTS:
			tiles[element] = 0
		row["tiles_matched"] = tiles
		players.append(row)
	duration_seconds = 0.0
	completed_rounds = 0

func increment(player: int, field: String, amount: int = 1):
	if player in [0, 1] and field in FIELDS:
		players[player][field] += maxi(0, amount)

func record_tiles(player: int, cells: Array[Vector2i], data: Array):
	for cell in cells:
		var tile: int = data[cell.y][cell.x]
		if tile >= 0 and tile < ELEMENTS.size():
			players[player]["tiles_matched"][ELEMENTS[tile]] += 1

func record_combat(player: int, before: Dictionary, combat: CombatSystem):
	var opponent = 1 - player
	var damage = maxi(0, before["health"][opponent] - combat.health[opponent])
	increment(player, "damage_dealt", damage)
	increment(opponent, "damage_received", damage)
	increment(player, "healing_received", combat.health[player] - before["health"][player])
	increment(player, "shield_gained", combat.shields[player] - before["shields"][player])
	increment(player, "mana_gained", combat.mana[player] - before["mana"][player])

func complete_turn(player: int):
	increment(player, "turns_played")
	completed_rounds = floori((players[0]["turns_played"] + players[1]["turns_played"]) / 2.0)

func snapshot() -> Dictionary:
	return {"players": players.duplicate(true), "duration_seconds": duration_seconds, "completed_rounds": completed_rounds}

func restore(data: Dictionary) -> bool:
	var rows = data.get("players")
	if not rows is Array or rows.size() != 2:
		return false
	for row in rows:
		if not row is Dictionary:
			return false
		for key in FIELDS:
			if not row.get(key) is int or row[key] < 0:
				return false
		var tiles = row.get("tiles_matched")
		if not tiles is Dictionary:
			return false
		for element in ELEMENTS:
			if not tiles.get(element) is int or tiles[element] < 0:
				return false
	var duration = data.get("duration_seconds")
	var rounds = data.get("completed_rounds")
	if not (duration is float or duration is int) or not is_finite(float(duration)) or duration < 0:
		return false
	if not rounds is int or rounds != floori((rows[0]["turns_played"] + rows[1]["turns_played"]) / 2.0):
		return false
	players = rows.duplicate(true)
	duration_seconds = float(duration)
	completed_rounds = rounds
	return true
