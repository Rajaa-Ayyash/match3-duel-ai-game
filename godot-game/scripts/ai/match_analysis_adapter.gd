class_name MatchAnalysisAdapter
extends RefCounted
## Converts a completed game state into an AI analysis request.

const RESOURCE_FIELDS := [
	"health",
	"shield",
	"mana",
	"score"
]

const STATISTIC_FIELDS := [
	"turns_played",
	"valid_moves",
	"invalid_moves",
	"damage_dealt",
	"damage_received",
	"healing_received",
	"shield_gained",
	"mana_gained",
	"special_attacks_used",
	"timeouts"
]

const ELEMENT_FIELDS := [
	"fire",
	"water",
	"nature",
	"lightning",
	"magic"
]


static func build_payload(
	state: Dictionary,
	local_player_id: int,
	duration_seconds: int
) -> Dictionary:

	if state.get("status", "") != "finished":
		return _fail("Match has not finished.")

	if local_player_id not in [1, 2]:
		return _fail("Invalid local player ID.")

	if duration_seconds < 0:
		return _fail("Invalid match duration.")

	if not state.has("winner_id"):
		return _fail("Missing match result.")

	var winner_id: Variant = state["winner_id"]

	if winner_id != null:
		if not winner_id is int or winner_id not in [1, 2]:
			return _fail("Invalid winner ID.")

	var rounds: Variant = state.get("round")

	if not rounds is int or rounds < 0 or rounds > 30:
		return _fail("Invalid round count.")

	var players: Variant = state.get("players")

	if not players is Array or players.size() != 2:
		return _fail("Invalid players data.")

	var player := _find_player(players, local_player_id)
	var opponent := _find_player(players, 3 - local_player_id)

	if player.is_empty() or opponent.is_empty():
		return _fail("Player or opponent not found.")

	var player_state := _extract_resources(player)
	var opponent_state := _extract_resources(opponent)

	if player_state.is_empty() or opponent_state.is_empty():
		return _fail("Invalid player resources.")

	var statistics := _extract_statistics(player)

	if statistics.is_empty():
		return _fail("Missing or invalid match statistics.")

	var completed_actions: int = (
		statistics["valid_moves"]
		+ statistics["special_attacks_used"]
		+ statistics["timeouts"]
	)

	if completed_actions != statistics["turns_played"]:
		return _fail("Inconsistent completed actions.")

	if statistics["turns_played"] > rounds:
		return _fail("Player turns exceed match rounds.")

	var result := "draw"

	if winner_id != null:
		result = "win" if winner_id == local_player_id else "loss"

	return {
		"result": result,
		"rounds_played": rounds,
		"duration_seconds": duration_seconds,
		"player": player_state,
		"opponent": opponent_state,
		"statistics": statistics
	}


static func _find_player(
	players: Array,
	player_id: int
) -> Dictionary:

	for player in players:
		if player is Dictionary:
			if player.get("id") == player_id:
				return player

	return {}


static func _extract_resources(
	player: Dictionary
) -> Dictionary:

	var resources: Dictionary = {}

	for field in RESOURCE_FIELDS:
		var value: Variant = player.get(field)

		if not value is int or value < 0:
			return {}

		resources[field] = value

	if resources["health"] > 100:
		return {}

	if resources["shield"] > 30:
		return {}

	if resources["mana"] > 30:
		return {}

	return resources


static func _extract_statistics(
	player: Dictionary
) -> Dictionary:

	var source: Variant = player.get("statistics")

	if not source is Dictionary:
		return {}

	var statistics: Dictionary = {}

	for field in STATISTIC_FIELDS:
		var value: Variant = source.get(field)

		if not value is int or value < 0:
			return {}

		statistics[field] = value

	if statistics["turns_played"] > 30:
		return {}

	var source_tiles: Variant = source.get("tiles_matched")

	if not source_tiles is Dictionary:
		return {}

	var tiles: Dictionary = {}

	for element in ELEMENT_FIELDS:
		var value: Variant = source_tiles.get(element)

		if not value is int or value < 0:
			return {}

		tiles[element] = value

	statistics["tiles_matched"] = tiles

	return statistics


static func _fail(message: String) -> Dictionary:
	push_warning("[MatchAnalysisAdapter] " + message)
	return {}