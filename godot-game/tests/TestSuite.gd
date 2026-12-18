extends Node

var failures: int = 0
var checks: int = 0

func check(condition: bool, description: String):
	checks += 1
	if condition:
		print("PASS: ", description)
	else:
		failures += 1
		push_error("FAIL: " + description)

func find_move(grid: MatchGrid, want_valid: bool) -> Array:
	for row in range(grid.config.rows):
		for col in range(grid.config.columns):
			var a = Vector2i(col, row)
			for d in [Vector2i.RIGHT, Vector2i.DOWN]:
				var b: Vector2i = a + d
				if grid.is_inside(b) and grid.test_swap(a, b) == want_valid:
					return [a, b]
	return []

func _ready():
	var cfg = GameConfig.new()
	var grid = MatchGrid.new()
	grid.configure(cfg)
	grid.set_random_seed(42)
	for i in range(12):
		grid.generate_grid()
		check(grid.find_matches().is_empty() and grid.has_possible_move(), "Playable board %d" % i)
	var original = grid.get_grid_data()
	var moves = find_move(grid, true)
	check(moves.size() == 2 and grid.get_grid_data() == original, "Move detection does not mutate board")
	check(not grid.swap_tiles(Vector2i(-1, 0), Vector2i.ZERO), "Reject out of bounds")
	check(not grid.swap_tiles(Vector2i.ZERO, Vector2i(2, 0)), "Reject non-adjacent swap")
	grid.swap_tiles(moves[0], moves[1])
	var matches = grid.find_matches()
	check(matches.size() >= 3, "Detect match")
	grid.remove_matches(matches)
	grid.apply_gravity()
	grid.refill_grid()
	var full = true
	for row in grid.grid:
		if MatchGrid.EMPTY in row:
			full = false
	check(full, "Gravity and refill leave full board")

	var combat = CombatSystem.new()
	combat.configure(cfg)
	combat.reset()
	var stats = MatchStatistics.new()
	var before = combat.snapshot()
	var damage = combat.apply_match(0, 4, 1, 25)
	stats.record_combat(0, before, combat)
	check(damage == 12 and combat.health[1] == 88 and combat.shields[0] == 5 and combat.mana[0] == 20, "Combat, shield, mana")
	check(stats.players[0].damage_dealt == 12 and stats.players[1].damage_received == 12 and stats.players[0].shield_gained == 5 and stats.players[0].mana_gained == 20, "Actual combat statistics")
	combat.apply_damage(0, 9)
	check(combat.health[0] == 96 and combat.shields[0] == 0, "Shield absorption")
	before = combat.snapshot()
	combat.heal_player(0, 10)
	stats.record_combat(0, before, combat)
	check(stats.players[0].healing_received == 4, "Actual capped healing")
	combat.add_mana(0, 1000)
	check(combat.mana[0] == 100 and combat.use_special_attack(0) and combat.mana[0] == 50, "Special mana cost")
	combat.apply_damage(0, 1000)
	check(combat.game_over and combat.winner == 1, "Player 2 can win")
	combat.reset()
	combat.finish_by_round_limit()
	check(combat.game_over and combat.winner == -1, "Draw at equal health and shield")

	var turns = DuelTurnManager.new()
	turns.configure(cfg)
	turns.reset(1)
	check(turns.current_player == 1 and turns.time_left == 15, "Second player starts")
	turns.next_turn()
	check(turns.current_player == 0 and turns.turn_number == 2, "Turn alternation")
	turns.update_timer(16)
	check(not turns.active and turns.time_left == 0, "Timer expires")
	for p in [1, 2]:
		for a in ["up","down","left","right","select","special"]:
			check(InputMap.has_action("p%d_%s" % [p,a]) and not InputMap.action_get_events("p%d_%s" % [p,a]).is_empty(), "Input p%d_%s" % [p,a])

	var game = preload("res://scenes/gameplay/game.tscn").instantiate()
	game.config.animation_delay = 0
	add_child(game)
	game.set_process(false)
	var manager = get_node("/root/GameManager")
	manager.save_path = "user://test_duel_statistics.json"
	game.saves.path = "user://test_duel_checkpoint.cfg"
	manager.reset_statistics()
	game.start_game()
	check(game.board.get_used_cells().size() == 64, "TileMapLayer renders 64 cells")
	var p: int = game.turns.current_player
	var valid = find_move(game.match_grid, true)
	check(not await game.request_swap(1-p, valid[0], valid[1]), "Wrong player action rejected")
	check(await game.request_swap(p, valid[0], valid[1]), "Valid move integration")
	check(game.stats.players[p].valid_moves == 1 and game.stats.players[p].turns_played == 1 and game.turns.current_player == 1-p, "Valid move stats and switch")
	var tile_count = 0
	for n in game.stats.players[p].tiles_matched.values():
		tile_count += n
	check(tile_count >= 3, "Element-specific tiles matched")
	p = game.turns.current_player
	var invalid = find_move(game.match_grid, false)
	original = game.match_grid.get_grid_data()
	check(not await game.request_swap(p, invalid[0], invalid[1]), "Invalid swap integration")
	check(game.match_grid.grid == original and game.stats.players[p].invalid_moves == 1 and game.stats.completed_rounds == 1, "Invalid swap reversed and round count")
	p = game.turns.current_player
	game.turns.update_timer(20)
	check(game.stats.players[p].timeouts == 1 and game.turns.current_player == 1-p, "Timeout and turn count")
	p = game.turns.current_player
	game.combat.mana[p] = 50
	check(game.request_special(p) and game.stats.players[p].special_attacks_used == 1, "Special attack integrated")
	game.stats.duration_seconds = 12.5
	var snapshot: Dictionary = game.get_snapshot()
	check(game.save_current_match(), "Save checkpoint")
	game.start_game()
	check(game.load_saved_match() and game.get_snapshot() == snapshot, "Exact checkpoint round-trip (including RNG)")
	var bad = snapshot.duplicate(true)
	bad["grid"][0][0] = 99
	check(not game.restore_snapshot(bad) and game.get_snapshot() == snapshot, "Invalid checkpoint rejected without mutation")
	# Lethal special from player 2, final report and history.
	game.start_game()
	if game.turns.current_player == 0:
		game.turns.update_timer(20)
	game.combat.mana[1] = 50
	game.combat.health[0] = 10
	check(game.request_special(1) and game.combat.game_over and game.combat.winner == 1, "Player 2 lethal special")
	check(game.last_report.players[1].special_attacks_used == 1 and game.last_report.players[1].damage_dealt == 10 and game.last_report.players[0].damage_received == 10, "Final lethal stats included")
	check(manager.player2_wins == 1 and manager.history.size() == 1, "Player 2 result saved")
	manager.load_statistics()
	check(manager.player2_wins == 1 and manager.history.size() == 1, "History persists")
	check(not game.load_saved_match(), "Completed match checkpoint removed")
	game.start_game()
	game.config.max_rounds = 1
	game.turns.update_timer(20)
	game.turns.update_timer(20)
	check(game.combat.game_over and game.combat.winner == -1 and game.last_report.completed_rounds == 1, "Round limit draw integration")
	check(manager.draws == 1 and manager.total_matches == 2, "Draw persisted")
	print("TEST SUMMARY: ", checks-failures, "/", checks, " passed")
	get_tree().quit(1 if failures else 0)
