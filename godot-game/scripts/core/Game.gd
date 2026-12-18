extends Node2D

signal game_state_changed(state: String)
signal score_changed(player: int, score: int)
signal health_changed(player: int, health: int)
signal shield_changed(player: int, shield: int)
signal mana_changed(player: int, mana: int)
signal turn_changed(player: int)
signal board_changed(data: Array)
signal turn_committed(snapshot: Dictionary)
signal game_finished(winner: int, report: Dictionary)
signal statistics_changed(report: Dictionary)

const GameState = preload("res://scripts/core/GameState.gd")
var game_state = GameState.new()
var config: GameConfig = preload("res://resources/GameConfig.tres").duplicate()
var match_grid = MatchGrid.new()
var combat = CombatSystem.new()
var turns = DuelTurnManager.new()
var stats = MatchStatistics.new()
var saves = DuelSaveManager.new()

var selected_cell = Vector2i(-1, -1)
var cursor = Vector2i.ZERO
var is_busy = false
var cascade_count = 0
var next_starting_player = 0
var damage_this_turn = 0
var end_reason = ""
var last_report: Dictionary = {}
var local_input_enabled = true

var player_labels: Array[Label] = []
var health_bars: Array[ProgressBar] = []
var mana_bars: Array[ProgressBar] = []
var hp_values: Array[Label] = []
var mana_values: Array[Label] = []
var score_values: Array[Label] = []
var shield_values: Array[Label] = []
var active_labels: Array[Label] = []
var player_cards: Array[Panel] = []
var round_label: Label
var timer_bar: ProgressBar
const HUD_BG = Color("#101827")
const HUD_CARD = Color("#182436")
const HUD_EDGE = Color("#2d3d52")
const HUD_TEXT = Color("#ecf4ff")
const HUD_MUTED = Color("#a2b3c9")
const HUD_ACCENTS = [Color("#64d9ec"), Color("#f4b46b")]
var turn_label: Label
var timer_label: Label
var status_label: Label
var statistics_label: Label
var restart_button: Button
var special_button: Button
var save_button: Button
var load_button: Button
var details_button: Button
var reset_button: Button
var stats_dialog: AcceptDialog
var stats_text: RichTextLabel
@onready var board = $Board

func _ready():
	normalize_config()
	match_grid.configure(config)
	combat.configure(config)
	turns.configure(config)
	board.configure(config)
	board.position = Vector2(320, 76)
	create_test_ui()
	turns.turn_expired.connect(_on_turn_expired)
	combat.health_changed.connect(func(p, v): health_changed.emit(p, v))
	combat.shield_changed.connect(func(p, v): shield_changed.emit(p, v))
	combat.mana_changed.connect(func(p, v): mana_changed.emit(p, v))
	combat.score_changed.connect(func(p, v):
		score_changed.emit(p, v)
		GameManager.update_score(p, v))
	GameManager.statistics_updated.connect(update_statistics)
	next_starting_player = GameManager.total_matches % 2
	start_game()

func start_game():
	if is_busy:
		return
	game_state.reset()
	GameManager.start_match()
	stats.reset()
	combat.reset()
	turns.reset(next_starting_player)
	next_starting_player = 1 - next_starting_player
	cascade_count = 0
	damage_this_turn = 0
	end_reason = ""
	last_report.clear()
	clear_selection()
	cursor = Vector2i.ZERO
	board.set_cursor(Vector2i(-1, -1))
	match_grid.generate_grid()
	set_game_state(GameState.State.PLAYING)
	status_label.text = "Select two adjacent tiles"
	update_board()
	update_ui()
	publish_stable()

func _process(delta: float):
	if combat.game_over or stats_dialog.visible:
		return
	stats.duration_seconds += delta
	if not is_busy:
		turns.update_timer(delta)
	refresh_timer()

func can_play(player: int) -> bool:
	return not is_busy and not combat.game_over and not stats_dialog.visible and game_state.can_accept_input() and player == turns.current_player

func clear_selection():
	selected_cell = Vector2i(-1, -1)
	board.clear_selection()

func update_board():
	var data = match_grid.get_grid_data()
	board.render_grid(data)
	board_changed.emit(data)

func _unhandled_input(event):
	if not local_input_enabled or not can_play(turns.current_player):
		return
	var prefix = "p%d_" % (turns.current_player + 1)
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var cell: Vector2i = board.local_to_map(board.get_local_mouse_position())
		if match_grid.is_inside(cell):
			cursor = cell
			board.set_cursor(Vector2i(-1, -1))
			handle_selection(cell)
			get_viewport().set_input_as_handled()
		return
	if event is InputEventKey and event.echo:
		return
	var directions = {"up": Vector2i.UP, "down": Vector2i.DOWN, "left": Vector2i.LEFT, "right": Vector2i.RIGHT}
	for action in directions:
		if event.is_action_pressed(prefix + action):
			cursor += directions[action]
			cursor.x = clampi(cursor.x, 0, config.columns - 1)
			cursor.y = clampi(cursor.y, 0, config.rows - 1)
			board.set_cursor(cursor)
			get_viewport().set_input_as_handled()
			return
	if event.is_action_pressed(prefix + "select"):
		handle_selection(cursor)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed(prefix + "special"):
		request_special(turns.current_player)
		get_viewport().set_input_as_handled()

func handle_selection(cell: Vector2i):
	if not can_play(turns.current_player) or not match_grid.is_inside(cell):
		return
	if selected_cell == Vector2i(-1, -1):
		selected_cell = cell
		board.select_cell(cell)
	elif selected_cell == cell:
		clear_selection()
	elif match_grid.are_adjacent(selected_cell, cell):
		var first = selected_cell
		clear_selection()
		await request_swap(turns.current_player, first, cell)
	else:
		selected_cell = cell
		board.select_cell(cell)

func request_swap(player: int, a: Vector2i, b: Vector2i) -> bool:
	if not can_play(player) or not match_grid.is_inside(a) or not match_grid.is_inside(b) or not match_grid.are_adjacent(a, b):
		return false
	is_busy = true
	turns.pause_timer()
	damage_this_turn = 0
	clear_selection()
	set_game_state(GameState.State.SWAPPING)
	update_ui()
	if not match_grid.swap_tiles(a, b):
		stats.increment(player, "invalid_moves")
		finish_turn("Invalid swap")
		return false
	update_board()
	await wait_animation()
	var matches = match_grid.find_matches()
	if matches.is_empty():
		match_grid.swap_tiles(a, b)
		update_board()
		stats.increment(player, "invalid_moves")
		finish_turn("Invalid move - turn switched")
		return false

	stats.increment(player, "valid_moves")
	await resolve_matches(player)
	finish_turn("Choose your move")
	return true

func attempt_swap(a: Vector2i, b: Vector2i) -> bool:
	return await request_swap(turns.current_player, a, b)

func wait_animation():
	if config.animation_delay > 0.0:
		await get_tree().create_timer(config.animation_delay).timeout

func resolve_matches(player: int):
	cascade_count = 0
	set_game_state(GameState.State.RESOLVING)
	while cascade_count < 100:
		var matches = match_grid.find_matches()
		if matches.is_empty():
			break
		cascade_count += 1
		status_label.text = "Matched %d | Combo x%d" % [matches.size(), cascade_count]
		stats.record_tiles(player, matches, match_grid.grid)
		var before = combat.snapshot()
		var allowance = maxi(0, config.max_damage_per_turn - damage_this_turn)
		damage_this_turn += combat.apply_match(player, matches.size(), cascade_count, allowance)
		stats.record_combat(player, before, combat)
		update_ui()
		match_grid.remove_matches(matches)
		update_board()
		await wait_animation()
		match_grid.apply_gravity()
		update_board()
		await wait_animation()
		match_grid.refill_grid()
		update_board()
		await wait_animation()
		if combat.game_over:
			break
	if not combat.game_over:
		if not match_grid.find_matches().is_empty():
			match_grid.generate_grid()
			update_board()
		elif not match_grid.has_possible_move():
			match_grid.shuffle_board()
			update_board()

func finish_turn(message: String):
	stats.complete_turn(turns.current_player)
	clear_selection()
	cursor = Vector2i.ZERO
	board.set_cursor(Vector2i(-1, -1))
	damage_this_turn = 0
	if combat.game_over:
		end_reason = "Opponent defeated"
	elif stats.completed_rounds >= config.max_rounds:
		combat.finish_by_round_limit()
		end_reason = "Round limit reached"
	is_busy = false
	if combat.game_over:
		finish_match()
		return
	set_game_state(GameState.State.TURN_TRANSITION)
	turns.next_turn()
	status_label.text = message
	set_game_state(GameState.State.PLAYING)
	update_ui()
	publish_stable()

func _on_turn_expired():
	if not can_play(turns.current_player):
		return
	stats.increment(turns.current_player, "timeouts")
	finish_turn("Time expired - turn switched")

func request_special(player: int) -> bool:
	if not can_play(player) or not combat.can_use_special(player):
		return false
	is_busy = true
	turns.pause_timer()
	set_game_state(GameState.State.RESOLVING)
	var before = combat.snapshot()
	if not combat.use_special_attack(player):
		is_busy = false
		turns.resume_timer()
		set_game_state(GameState.State.PLAYING)
		update_ui()
		return false
	stats.increment(player, "special_attacks_used")
	stats.record_combat(player, before, combat)
	finish_turn("Special attack - turn switched")
	return true

func _on_special_pressed():
	if local_input_enabled:
		request_special(turns.current_player)

func finish_match():
	turns.pause_timer()
	turns.time_left = 0.0
	last_report = get_match_report()
	set_game_state(GameState.State.GAME_OVER)
	GameManager.finish_match(combat.winner, last_report)
	saves.clear()
	status_label.text = "DRAW" if combat.winner == -1 else "PLAYER %d WINS!" % (combat.winner + 1)
	status_label.text += " - " + end_reason
	update_ui()
	update_statistics()
	game_finished.emit(combat.winner, last_report.duplicate(true))
	publish_stable()

func get_match_report() -> Dictionary:
	var report = stats.snapshot()
	report["winner"] = combat.winner
	report["reason"] = end_reason
	report["final_health"] = combat.health.duplicate()
	report["final_scores"] = combat.scores.duplicate()
	report["final_shields"] = combat.shields.duplicate()
	report["game_over"] = combat.game_over
	return report

func publish_stable():
	turn_changed.emit(turns.current_player)
	statistics_changed.emit(get_match_report())
	turn_committed.emit(get_snapshot())

func get_snapshot() -> Dictionary:
	return {
		"rules": rules_signature(),
		"grid": match_grid.get_grid_data(),
		"rng_seed": match_grid.rng.seed,
		"rng_state": match_grid.rng.state,
		"combat": combat.snapshot(),
		"statistics": stats.snapshot(),
		"current_player": turns.current_player,
		"starting_player": turns.starting_player,
		"turn_number": turns.turn_number,
		"time_left": turns.time_left,
		"next_starting_player": next_starting_player
	}

func rules_signature() -> Dictionary:
	var values = {}
	for key in ["rows", "columns", "tile_size", "tile_types", "max_health", "max_shield", "max_mana", "damage_per_tile", "score_per_tile", "mana_per_tile", "max_combo", "max_damage_per_turn", "max_match_damage", "turn_duration", "special_attack_cost", "special_attack_damage", "shield_reward", "healing_reward", "max_rounds"]:
		values[key] = config.get(key)
	return values

func valid_pair(data: Variant, upper: int, lower: int = 0) -> bool:
	if not data is Array or data.size() != 2:
		return false
	for value in data:
		if not value is int or value < lower or value > upper:
			return false
	return true

func restore_snapshot(data: Dictionary) -> bool:
	if is_busy or data.get("rules") != rules_signature():
		return false
	var temp_grid = MatchGrid.new()
	temp_grid.configure(config)
	var rows = data.get("grid")
	if not rows is Array or not temp_grid.set_grid_data(rows) or not temp_grid.find_matches().is_empty() or not temp_grid.has_possible_move():
		return false
	var c = data.get("combat")
	if not c is Dictionary or c.get("game_over") != false or c.get("winner") != -1:
		return false
	if not valid_pair(c.get("health"), config.max_health, 1) or not valid_pair(c.get("shields"), config.max_shield) or not valid_pair(c.get("mana"), config.max_mana) or not valid_pair(c.get("scores"), 2147483647):
		return false
	var temp_stats = MatchStatistics.new()
	var report = data.get("statistics")
	if not report is Dictionary or not temp_stats.restore(report):
		return false
	var p = data.get("current_player")
	var first = data.get("starting_player")
	var number = data.get("turn_number")
	var next_player = data.get("next_starting_player")
	var left = data.get("time_left")
	if not p is int or p not in [0, 1] or not first is int or first not in [0, 1] or not next_player is int or next_player not in [0, 1]:
		return false
	if not number is int or number < 1 or number > 2 * config.max_rounds:
		return false
	if temp_stats.players[0]["turns_played"] + temp_stats.players[1]["turns_played"] != number - 1 or p != (first + number - 1) % 2:
		return false
	if not (left is float or left is int) or not is_finite(float(left)) or left <= 0 or left > config.turn_duration:
		return false
	if not data.get("rng_seed") is int or not data.get("rng_state") is int:
		return false
	match_grid.set_grid_data(rows)
	match_grid.rng.seed = data["rng_seed"]
	match_grid.rng.state = data["rng_state"]
	combat.health.assign(c["health"])
	combat.scores.assign(c["scores"])
	combat.shields.assign(c["shields"])
	combat.mana.assign(c["mana"])
	combat.game_over = false
	combat.winner = -1
	stats = temp_stats
	turns.reset(first)
	turns.current_player = p
	turns.turn_number = number
	turns.time_left = float(left)
	next_starting_player = next_player
	end_reason = ""
	last_report.clear()
	clear_selection()
	cursor = Vector2i.ZERO
	board.set_cursor(Vector2i(-1, -1))
	GameManager.start_match()
	GameManager.update_score(0, combat.scores[0])
	GameManager.update_score(1, combat.scores[1])
	set_game_state(GameState.State.PLAYING)
	status_label.text = "Saved match restored"
	update_board()
	update_ui()
	publish_stable()
	return true

func save_current_match() -> bool:
	if not can_play(turns.current_player):
		return false
	var ok = saves.save_match(get_snapshot())
	status_label.text = "Match saved" if ok else "Save failed"
	return ok

func load_saved_match() -> bool:
	if is_busy:
		return false
	var data = saves.load_match()
	var ok = not data.is_empty() and restore_snapshot(data)
	status_label.text = "Saved match restored" if ok else "No compatible saved match"
	return ok

func set_game_state(new_state: GameState.State):
	game_state.change_state(new_state)
	game_state_changed.emit(game_state.get_state_name())

func create_test_ui():
	var background = ColorRect.new()
	background.color = HUD_BG
	background.size = Vector2(1152, 648)
	background.z_index = -20
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(background)

	hud_panel(Rect2(24, 6, 1104, 56), HUD_CARD, HUD_EDGE, 12)
	hud_text("MATCH-3 DUEL", Rect2(42, 11, 270, 46), 25, HUD_TEXT)
	turn_label = hud_text("", Rect2(320, 7, 512, 32), 22, HUD_TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	round_label = hud_text("", Rect2(320, 39, 512, 22), 14, HUD_MUTED, HORIZONTAL_ALIGNMENT_CENTER)
	hud_text("TIME LEFT", Rect2(882, 14, 125, 22), 13, HUD_MUTED)
	timer_label = hud_text("", Rect2(1008, 12, 101, 26), 22, HUD_TEXT, HORIZONTAL_ALIGNMENT_RIGHT)
	timer_bar = hud_bar(Rect2(882, 43, 227, 8), config.turn_duration, HUD_ACCENTS[0])
	hud_panel(Rect2(306, 68, 540, 528), Color("#0c1421"), HUD_EDGE, 15, -2)

	for p in range(2):
		var x = 24.0 if p == 0 else 864.0
		var accent: Color = HUD_ACCENTS[p]
		player_cards.append(hud_panel(Rect2(x, 68, 264, 260), HUD_CARD, HUD_EDGE, 14))
		hud_panel(Rect2(x + 16, 86, 5, 30), accent, accent, 2)
		player_labels.append(hud_text("PLAYER %d" % (p + 1), Rect2(x + 30, 84, 126, 30), 21, HUD_TEXT))
		active_labels.append(hud_text("", Rect2(x + 165, 88, 82, 22), 12, accent, HORIZONTAL_ALIGNMENT_RIGHT))
		hud_text("HEALTH", Rect2(x + 16, 127, 90, 24), 14, HUD_MUTED)
		hp_values.append(hud_text("", Rect2(x + 110, 126, 138, 24), 17, HUD_TEXT, HORIZONTAL_ALIGNMENT_RIGHT))
		health_bars.append(hud_bar(Rect2(x + 16, 157, 232, 12), config.max_health, Color("#49d3a0")))
		hud_text("MANA", Rect2(x + 16, 180, 90, 24), 14, HUD_MUTED)
		mana_values.append(hud_text("", Rect2(x + 110, 179, 138, 24), 17, HUD_TEXT, HORIZONTAL_ALIGNMENT_RIGHT))
		mana_bars.append(hud_bar(Rect2(x + 16, 210, 232, 12), config.max_mana, Color("#8ea9ff")))
		hud_panel(Rect2(x + 16, 240, 111, 69), Color("#111b2b"), HUD_EDGE, 8)
		hud_panel(Rect2(x + 137, 240, 111, 69), Color("#111b2b"), HUD_EDGE, 8)
		hud_text("SCORE", Rect2(x + 24, 246, 95, 20), 12, HUD_MUTED, HORIZONTAL_ALIGNMENT_CENTER)
		hud_text("SHIELD", Rect2(x + 145, 246, 95, 20), 12, HUD_MUTED, HORIZONTAL_ALIGNMENT_CENTER)
		score_values.append(hud_text("", Rect2(x + 22, 272, 99, 30), 21, HUD_TEXT, HORIZONTAL_ALIGNMENT_CENTER))
		shield_values.append(hud_text("", Rect2(x + 143, 272, 99, 30), 18, HUD_TEXT, HORIZONTAL_ALIGNMENT_CENTER))

	hud_panel(Rect2(24, 342, 264, 254), HUD_CARD, HUD_EDGE, 14)
	hud_text("MATCH CONTROLS", Rect2(40, 354, 232, 26), 15, HUD_MUTED)
	special_button = make_button("Special attack (%d Mana)" % config.special_attack_cost, Vector2(40, 388), _on_special_pressed, Vector2(232, 45), Color("#255d67"))
	restart_button = make_button("New / restart match", Vector2(40, 444), start_game, Vector2(232, 42))
	save_button = make_button("Save match", Vector2(40, 498), save_current_match, Vector2(110, 39))
	load_button = make_button("Load match", Vector2(162, 498), load_saved_match, Vector2(110, 39))
	hud_text("Mouse: select two adjacent tiles", Rect2(40, 553, 232, 24), 14, HUD_MUTED, HORIZONTAL_ALIGNMENT_CENTER)

	hud_panel(Rect2(864, 342, 264, 254), HUD_CARD, HUD_EDGE, 14)
	hud_text("MATCH HISTORY", Rect2(880, 354, 232, 26), 15, HUD_MUTED)
	statistics_label = hud_text("", Rect2(880, 388, 232, 99), 17, HUD_TEXT)
	statistics_label.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	details_button = make_button("Match statistics", Vector2(880, 498), show_statistics, Vector2(232, 39))
	reset_button = make_button("Reset history", Vector2(880, 547), reset_history, Vector2(232, 32))

	hud_panel(Rect2(24, 604, 264, 36), HUD_CARD, HUD_EDGE, 10)
	hud_panel(Rect2(306, 604, 540, 36), HUD_CARD, HUD_EDGE, 10)
	hud_panel(Rect2(864, 604, 264, 36), HUD_CARD, HUD_EDGE, 10)
	hud_text("P1: WASD  /  F Select  /  G Special", Rect2(32, 604, 248, 36), 13, HUD_MUTED, HORIZONTAL_ALIGNMENT_CENTER)
	status_label = hud_text("", Rect2(318, 604, 516, 36), 18, HUD_TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	status_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	hud_text("P2: IJKL  /  O Select  /  P Special", Rect2(872, 604, 248, 36), 13, HUD_MUTED, HORIZONTAL_ALIGNMENT_CENTER)

	stats_dialog = AcceptDialog.new()
	stats_dialog.title = "Match statistics"
	stats_dialog.initial_position = Window.WINDOW_INITIAL_POSITION_CENTER_MAIN_WINDOW_SCREEN
	stats_dialog.size = Vector2i(680, 570)
	var dialog_theme = Theme.new()
	dialog_theme.default_font_size = 16
	dialog_theme.set_color("default_color", "RichTextLabel", HUD_TEXT)
	dialog_theme.set_stylebox("panel", "AcceptDialog", hud_style(HUD_CARD, HUD_EDGE, 12))
	stats_dialog.theme = dialog_theme
	stats_text = RichTextLabel.new()
	stats_text.custom_minimum_size = Vector2(640, 500)
	stats_text.scroll_active = true
	stats_dialog.add_child(stats_text)
	add_child(stats_dialog)

func hud_style(fill: Color, edge: Color, corners: int, line: int = 1) -> StyleBoxFlat:
	var style = StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = edge
	style.set_border_width_all(line)
	style.set_corner_radius_all(corners)
	return style

func hud_panel(rect: Rect2, fill: Color, edge: Color, corners: int, layer: int = -1) -> Panel:
	var panel = Panel.new()
	panel.position = rect.position
	panel.size = rect.size
	panel.z_index = layer
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", hud_style(fill, edge, corners))
	add_child(panel)
	return panel

func hud_text(caption: String, rect: Rect2, font_size: int, color: Color, align: int = HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var label = Label.new()
	label.position = rect.position
	label.size = rect.size
	label.text = caption
	label.horizontal_alignment = align
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)
	return label

func hud_bar(rect: Rect2, maximum: float, tint: Color) -> ProgressBar:
	var bar = ProgressBar.new()
	bar.position = rect.position
	bar.size = rect.size
	bar.max_value = maximum
	bar.show_percentage = false
	bar.add_theme_font_size_override("font_size", 3)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.add_theme_stylebox_override("background", hud_style(Color("#101827"), HUD_EDGE, 5, 0))
	bar.add_theme_stylebox_override("fill", hud_style(tint, tint, 5, 0))
	add_child(bar)
	bar.size = rect.size
	return bar

func make_label(pos: Vector2, font_size: int) -> Label:
	return hud_text("", Rect2(pos, Vector2(240, 24)), font_size, HUD_TEXT)

func make_button(caption: String, pos: Vector2, action: Callable, dimensions: Vector2 = Vector2(240, 40), tint: Color = Color("#24364b")) -> Button:
	var button = Button.new()
	button.text = caption
	button.position = pos
	button.size = dimensions
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", 15)
	button.add_theme_color_override("font_color", HUD_TEXT)
	button.add_theme_color_override("font_hover_color", Color.WHITE)
	button.add_theme_color_override("font_pressed_color", Color.WHITE)
	button.add_theme_color_override("font_disabled_color", Color("#71839b"))
	button.add_theme_stylebox_override("normal", hud_style(tint, HUD_EDGE, 8))
	button.add_theme_stylebox_override("hover", hud_style(tint.lightened(0.15), Color("#7c9eba"), 8))
	button.add_theme_stylebox_override("pressed", hud_style(tint.darkened(0.15), Color("#7c9eba"), 8))
	button.add_theme_stylebox_override("disabled", hud_style(Color("#172131"), Color("#293749"), 8))
	add_child(button)
	button.pressed.connect(action)
	return button

func refresh_timer():
	timer_label.text = "%02ds" % ceili(turns.time_left)
	timer_bar.value = turns.time_left
	var tint: Color = Color("#fa837c") if turns.time_left <= config.turn_duration * 0.25 else HUD_ACCENTS[turns.current_player]
	timer_label.add_theme_color_override("font_color", tint)
	var fill = timer_bar.get_theme_stylebox("fill") as StyleBoxFlat
	fill.bg_color = tint

func update_ui():
	for p in range(2):
		var active = p == turns.current_player and not combat.game_over
		active_labels[p].text = "YOUR TURN" if active else ("WINNER" if combat.game_over and combat.winner == p else "")
		var card_style = player_cards[p].get_theme_stylebox("panel") as StyleBoxFlat
		card_style.border_color = HUD_ACCENTS[p] if active else HUD_EDGE
		card_style.set_border_width_all(2 if active else 1)
		hp_values[p].text = "%d / %d" % [combat.health[p], config.max_health]
		mana_values[p].text = "%d / %d" % [combat.mana[p], config.max_mana]
		score_values[p].text = str(combat.scores[p])
		shield_values[p].text = "%d / %d" % [combat.shields[p], config.max_shield]
		health_bars[p].value = combat.health[p]
		mana_bars[p].value = combat.mana[p]
	turn_label.text = "PLAYER %d'S TURN" % (turns.current_player + 1) if not combat.game_over else ("DRAW" if combat.winner == -1 else "PLAYER %d WINS" % (combat.winner + 1))
	turn_label.add_theme_color_override("font_color", HUD_ACCENTS[turns.current_player] if not combat.game_over else HUD_TEXT)
	round_label.text = "ROUND %d / %d" % [turns.get_round_number(), config.max_rounds]
	refresh_timer()
	restart_button.disabled = is_busy
	special_button.disabled = is_busy or combat.game_over or not combat.can_use_special(turns.current_player) or not local_input_enabled
	save_button.disabled = is_busy or combat.game_over
	load_button.disabled = is_busy
	details_button.disabled = is_busy
	reset_button.disabled = is_busy or not combat.game_over

func update_statistics():
	if statistics_label == null:
		return
	statistics_label.text = "Matches: %d\nPlayer 1 wins: %d\nPlayer 2 wins: %d\nDraws: %d" % [GameManager.total_matches, GameManager.player1_wins, GameManager.player2_wins, GameManager.draws]

func show_statistics():
	var report = get_match_report()
	var lines = ["Elapsed: %.1fs | Completed rounds: %d" % [report["duration_seconds"], report["completed_rounds"]], ""]
	for key in MatchStatistics.FIELDS:
		lines.append("%s   |   P1: %d   P2: %d" % [key, report["players"][0][key], report["players"][1][key]])
	lines.append("")
	lines.append("Tiles matched by element")
	for key in MatchStatistics.ELEMENTS:
		lines.append("%s   |   P1: %d   P2: %d" % [key, report["players"][0]["tiles_matched"][key], report["players"][1]["tiles_matched"][key]])
	stats_text.text = "\n".join(lines)
	stats_dialog.popup_centered()

func reset_history():
	if is_busy or not combat.game_over:
		return
	GameManager.reset_statistics()
	next_starting_player = 0
	status_label.text = "History reset"

func normalize_config():
	config.rows = clampi(config.rows, 3, 16)
	config.columns = clampi(config.columns, 3, 16)
	config.tile_size = clampi(config.tile_size, 16, 128)
	config.tile_types = clampi(config.tile_types, 3, 5)
	config.max_health = clampi(config.max_health, 1, 100000)
	config.max_shield = clampi(config.max_shield, 0, 100000)
	config.max_mana = clampi(config.max_mana, 1, 100000)
	config.damage_per_tile = clampi(config.damage_per_tile, 1, 10000)
	config.score_per_tile = clampi(config.score_per_tile, 0, 10000)
	config.mana_per_tile = clampi(config.mana_per_tile, 0, 10000)
	config.max_combo = clampi(config.max_combo, 1, 100)
	config.max_damage_per_turn = clampi(config.max_damage_per_turn, 1, 100000)
	config.max_match_damage = clampi(config.max_match_damage, 1, 100000)
	config.turn_duration = clampf(config.turn_duration, 1.0, 300.0)
	config.special_attack_cost = clampi(config.special_attack_cost, 1, config.max_mana)
	config.special_attack_damage = clampi(config.special_attack_damage, 1, 100000)
	config.shield_reward = clampi(config.shield_reward, 0, 100000)
	config.healing_reward = clampi(config.healing_reward, 0, 100000)
	config.max_rounds = clampi(config.max_rounds, 1, 1000)
	config.animation_delay = clampf(config.animation_delay, 0.0, 1.0)
