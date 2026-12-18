extends SceneTree

const Adapter = preload(
	"res://scripts/ai/match_analysis_adapter.gd"
)

var passed := 0
var failed := 0


func _initialize() -> void:
	var state := _create_test_state()

	var winner := Adapter.build_payload(state, 1, 120)

	_check(
		winner.get("result") == "win"
		and winner.get("player", {}).get("health") == 80
		and winner.get("opponent", {}).get("health") == 0
		and winner.get("statistics", {}).get("valid_moves") == 3
		and winner.get("duration_seconds") == 120,
		"Winner perspective"
	)

	var loser := Adapter.build_payload(state, 2, 120)

	_check(
		loser.get("result") == "loss"
		and loser.get("player", {}).get("health") == 0
		and loser.get("opponent", {}).get("health") == 80
		and loser.get("statistics", {}).get("valid_moves") == 2,
		"Loser perspective"
	)

	var draw_state := state.duplicate(true)
	draw_state["winner_id"] = null
	draw_state["players"][1]["health"] = 80

	_check(
		Adapter.build_payload(draw_state, 1, 120).get("result") == "draw",
		"Draw result"
	)

	var missing := state.duplicate(true)
	missing["players"][0].erase("statistics")

	_check(
		Adapter.build_payload(missing, 1, 120).is_empty(),
		"Reject missing statistics"
	)

	var inconsistent := state.duplicate(true)
	inconsistent["players"][0]["statistics"]["turns_played"] = 10

	_check(
		Adapter.build_payload(inconsistent, 1, 120).is_empty(),
		"Reject inconsistent statistics"
	)

	print("\nPassed: ", passed)
	print("Failed: ", failed)

	quit(0 if failed == 0 else 1)


func _check(condition: bool, label: String) -> void:
	if condition:
		passed += 1
		print("[PASS] ", label)
	else:
		failed += 1
		print("[FAIL] ", label)


func _create_statistics(valid_moves: int) -> Dictionary:
	return {
		"turns_played": valid_moves,
		"valid_moves": valid_moves,
		"invalid_moves": 1,
		"damage_dealt": 20,
		"damage_received": 20,
		"healing_received": 0,
		"shield_gained": 0,
		"mana_gained": 0,
		"special_attacks_used": 0,
		"timeouts": 0,
		"tiles_matched": {
			"fire": valid_moves * 3,
			"water": 0,
			"nature": 0,
			"lightning": 0,
			"magic": 0
		}
	}


func _create_test_state() -> Dictionary:
	return {
		"status": "finished",
		"winner_id": 1,
		"round": 3,
		"players": [
			{
				"id": 1,
				"health": 80,
				"shield": 0,
				"mana": 0,
				"score": 9,
				"statistics": _create_statistics(3)
			},
			{
				"id": 2,
				"health": 0,
				"shield": 0,
				"mana": 0,
				"score": 6,
				"statistics": _create_statistics(2)
			}
		]
	}