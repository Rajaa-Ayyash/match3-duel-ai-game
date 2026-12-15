extends Control
## Gameplay screen UI (Role 1 — UI/UX).
##
## This script only DISPLAYS data. It does not run the game rules.
## The GDScript Developer (Role 2) calls these functions:
##   update_game_ui(state)          -> refresh board, players, round, turn, timer
##   show_game_over(winner_id, state) -> show the result panel
## and listens to these signals:
##   special_attack_requested, ai_chat_requested,
##   analysis_requested, rematch_requested

signal special_attack_requested
signal ai_chat_requested
signal analysis_requested
signal rematch_requested

const BOARD_SIZE := 8
const GEM_SIZE := Vector2(60, 60)
const SPECIAL_ATTACK_COST := 20
const LOCAL_PLAYER_ID := 1

# Tile ids from the team guide: 0 Fire, 1 Water, 2 Nature, 3 Lightning, 4 Magic
const ELEMENT_COLORS := [
	Color(0.92, 0.33, 0.25),
	Color(0.25, 0.55, 0.95),
	Color(0.3, 0.8, 0.4),
	Color(0.98, 0.85, 0.25),
	Color(0.7, 0.4, 0.95),
]

@onready var board: GridContainer = %Board
@onready var round_label: Label = $Margin/VBox/TopBar/RoundLabel
@onready var turn_label: Label = $Margin/VBox/TopBar/TurnLabel
@onready var timer_label: Label = $Margin/VBox/TopBar/TimerLabel
@onready var player_stats: VBoxContainer = $Margin/VBox/Main/PlayerPanel/Stats
@onready var opponent_stats: VBoxContainer = $Margin/VBox/Main/OpponentPanel/Stats
@onready var special_attack_button: Button = $Margin/VBox/ActionBar/SpecialAttackButton
@onready var pause_overlay: Control = $PauseOverlay
@onready var game_over_overlay: Control = $GameOverOverlay
@onready var result_title: Label = $GameOverOverlay/Center/Panel/VBox/Title
@onready var result_summary: Label = $GameOverOverlay/Center/Panel/VBox/Summary


func _ready() -> void:
	board.columns = BOARD_SIZE
	update_game_ui(_sample_state())


# ---------- Functions other roles call ----------

func update_game_ui(state: Dictionary) -> void:
	round_label.text = "Round %d / 30" % state.get("round", 1)
	var is_my_turn: bool = state.get("current_player_id", 1) == LOCAL_PLAYER_ID
	turn_label.text = "Your Turn" if is_my_turn else "Opponent's Turn"
	timer_label.text = "Time: %ds" % state.get("remaining_time", 30)

	var players: Array = state.get("players", [])
	if players.size() >= 2:
		_show_player(player_stats, players[0])
		_show_player(opponent_stats, players[1])
		special_attack_button.disabled = not is_my_turn or players[0].get("mana", 0) < SPECIAL_ATTACK_COST

	_show_board(state.get("board", []))


func show_game_over(winner_id: Variant, state: Dictionary) -> void:
	if winner_id == null:
		result_title.text = "Draw!"
	elif winner_id == LOCAL_PLAYER_ID:
		result_title.text = "You Win!"
	else:
		result_title.text = "You Lose"
	var lines := []
	for p in state.get("players", []):
		lines.append("%s: Health %d · Shield %d · Mana %d · Score %d" % [
			p.get("name", "?"), p.get("health", 0), p.get("shield", 0),
			p.get("mana", 0), p.get("score", 0)])
	result_summary.text = "\n".join(lines)
	game_over_overlay.show()


# ---------- Drawing helpers ----------

func _show_player(stats: VBoxContainer, p: Dictionary) -> void:
	stats.get_node("NameLabel").text = p.get("name", "Player")
	for key in ["health", "shield", "mana"]:
		var title: String = key.capitalize()
		stats.get_node(title + "Label").text = "%s: %d" % [title, p.get(key, 0)]
		stats.get_node(title + "Bar").value = p.get(key, 0)
	stats.get_node("ScoreLabel").text = "Score: %d" % p.get("score", 0)


func _show_board(data: Array) -> void:
	for child in board.get_children():
		child.queue_free()
	for row in data:
		for tile in row:
			var gem := ColorRect.new()
			gem.custom_minimum_size = GEM_SIZE
			gem.color = ELEMENT_COLORS[tile] if tile >= 0 else Color(0, 0, 0, 0)
			board.add_child(gem)


# Mock data in the shape of the team's game-state contract (page 10).
func _sample_state() -> Dictionary:
	var rows := []
	for r in BOARD_SIZE:
		var row := []
		for c in BOARD_SIZE:
			row.append(randi() % ELEMENT_COLORS.size())
		rows.append(row)
	return {
		"round": 1, "current_player_id": 1, "remaining_time": 30,
		"players": [
			{"id": 1, "name": "You", "health": 100, "shield": 0, "mana": 0, "score": 0},
			{"id": 2, "name": "Opponent", "health": 100, "shield": 0, "mana": 0, "score": 0},
		],
		"board": rows,
	}


# ---------- Buttons ----------

func _on_pause_button_pressed() -> void:
	get_tree().paused = true
	pause_overlay.show()


func _on_resume_button_pressed() -> void:
	pause_overlay.hide()
	get_tree().paused = false


func _on_main_menu_button_pressed() -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")


func _on_special_attack_button_pressed() -> void:
	special_attack_requested.emit()


func _on_ai_chat_button_pressed() -> void:
	ai_chat_requested.emit()


func _on_analysis_button_pressed() -> void:
	analysis_requested.emit()


func _on_rematch_button_pressed() -> void:
	rematch_requested.emit()
	get_tree().reload_current_scene()


# Test only: press G while playing (debug build) to preview the Game Over panel.
func _unhandled_key_input(event: InputEvent) -> void:
	if OS.is_debug_build() and event is InputEventKey and event.pressed and event.keycode == KEY_G:
		var state := _sample_state()
		state["players"][1]["health"] = 0
		show_game_over(LOCAL_PLAYER_ID, state)
