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
##
## AI chat (Role 4 — AI Integration):
##   listen to chat_message_sent(message) -> send it to the AI backend
##   then call display_ai_response(text)  -> shows the reply bubble
##   or call show_ai_error(message)       -> shows the error + "Try again"
##   listen to analysis_requested          -> ask the AI to analyze the match
##   then call display_ai_analysis({summary, strengths, mistakes, tips})
##   or call show_analysis_error(message)

signal special_attack_requested
signal ai_chat_requested
signal analysis_requested
signal rematch_requested
signal chat_message_sent(message: String)

const CHAT_BUBBLE_MAX_WIDTH := 340.0
const PLAYER_BUBBLE_COLOR := Color(0.33, 0.2, 0.6)
const AI_BUBBLE_COLOR := Color(0.18, 0.2, 0.32)
const ERROR_BUBBLE_COLOR := Color(0.55, 0.18, 0.2)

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
@onready var chat_window: Control = $ChatWindow
@onready var chat_scroll: ScrollContainer = $ChatWindow/Center/Panel/VBox/Messages
@onready var message_list: VBoxContainer = $ChatWindow/Center/Panel/VBox/Messages/MessageList
@onready var chat_status: Label = $ChatWindow/Center/Panel/VBox/StatusLabel
@onready var retry_button: Button = $ChatWindow/Center/Panel/VBox/RetryButton
@onready var message_input: LineEdit = $ChatWindow/Center/Panel/VBox/InputRow/MessageInput
@onready var send_button: Button = $ChatWindow/Center/Panel/VBox/InputRow/SendButton

@onready var analysis_window: Control = $AnalysisWindow
@onready var analysis_text: RichTextLabel = $AnalysisWindow/Center/Panel/VBox/Content/AnalysisText
@onready var analysis_status: Label = $AnalysisWindow/Center/Panel/VBox/StatusLabel
@onready var analysis_retry_button: Button = $AnalysisWindow/Center/Panel/VBox/RetryButton

var _waiting_for_ai := false
var _last_message := ""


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
	chat_window.visible = not chat_window.visible
	if chat_window.visible:
		if message_list.get_child_count() == 0:
			_add_chat_bubble("Hi! I'm your AI assistant. Ask me anything about the rules.", false)
		message_input.grab_focus()
	ai_chat_requested.emit()


# ---------- AI chat window ----------

func display_ai_response(text: String) -> void:
	_set_waiting(false)
	_add_chat_bubble(text, false)


func show_ai_error(message: String = "Couldn't reach the assistant.") -> void:
	_set_waiting(false)
	_add_chat_bubble(message, false, true)
	retry_button.show()


func _on_send_button_pressed() -> void:
	_send_chat_message(message_input.text)


func _on_message_input_text_submitted(text: String) -> void:
	_send_chat_message(text)


func _on_retry_button_pressed() -> void:
	retry_button.hide()
	_set_waiting(true)
	_request_reply(_last_message)


func _on_close_chat_button_pressed() -> void:
	chat_window.hide()


func _send_chat_message(text: String) -> void:
	text = text.strip_edges()
	if text.is_empty() or _waiting_for_ai:
		return  # no empty messages, no double requests while waiting
	_last_message = text
	message_input.clear()
	retry_button.hide()
	_add_chat_bubble(text, true)
	_set_waiting(true)
	_request_reply(text)


func _request_reply(text: String) -> void:
	if chat_message_sent.has_connections():
		chat_message_sent.emit(text)
	else:
		# Demo reply until the AI backend (Role 4) is connected.
		await get_tree().create_timer(1.0).timeout
		display_ai_response("(Demo) The AI isn't connected yet — this is a test reply.")


func _set_waiting(waiting: bool) -> void:
	_waiting_for_ai = waiting
	chat_status.visible = waiting
	send_button.disabled = waiting


func _add_chat_bubble(text: String, from_player: bool, is_error := false) -> void:
	var label := Label.new()
	label.text = text
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", 22)
	var font := label.get_theme_font("font")
	var text_width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
	label.custom_minimum_size.x = min(text_width + 4.0, CHAT_BUBBLE_MAX_WIDTH)

	var style := StyleBoxFlat.new()
	style.bg_color = ERROR_BUBBLE_COLOR if is_error else (PLAYER_BUBBLE_COLOR if from_player else AI_BUBBLE_COLOR)
	style.set_corner_radius_all(14)
	style.set_content_margin_all(12)
	var bubble := PanelContainer.new()
	bubble.add_theme_stylebox_override("panel", style)
	bubble.add_child(label)

	# Player messages on the right, AI messages on the left
	var row := HBoxContainer.new()
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if from_player:
		row.add_child(spacer)
		row.add_child(bubble)
	else:
		row.add_child(bubble)
		row.add_child(spacer)
	message_list.add_child(row)

	# Auto-scroll to the newest message
	await get_tree().process_frame
	chat_scroll.scroll_vertical = int(chat_scroll.get_v_scroll_bar().max_value)


func _on_analysis_button_pressed() -> void:
	analysis_window.show()
	_request_analysis()


# ---------- AI match analysis window ----------

## Role 4 calls this with the AI result. Keys: summary, strengths, mistakes, tips
## (strengths/mistakes/tips are arrays of short strings). Missing keys are skipped.
func display_ai_analysis(result: Dictionary) -> void:
	_set_analysis_waiting(false)
	var text := ""
	if result.has("summary"):
		text += "[b]Summary[/b]\n%s\n\n" % result["summary"]
	for section in [["strengths", "Strengths"], ["mistakes", "Mistakes"], ["tips", "Tips"]]:
		var items: Array = result.get(section[0], [])
		if items.is_empty():
			continue
		text += "[b]%s[/b]\n" % section[1]
		for item in items:
			text += "• %s\n" % item
		text += "\n"
	analysis_text.text = text.strip_edges()


func show_analysis_error(message: String = "Couldn't analyze the match.") -> void:
	_set_analysis_waiting(false)
	analysis_text.text = "[color=#ff8080]%s[/color]" % message
	analysis_retry_button.show()


func _request_analysis() -> void:
	analysis_retry_button.hide()
	analysis_text.text = ""
	_set_analysis_waiting(true)
	if analysis_requested.has_connections():
		analysis_requested.emit()
	else:
		# Demo result until the AI backend (Role 4) is connected.
		await get_tree().create_timer(1.0).timeout
		display_ai_analysis({
			"summary": "(Demo) The AI isn't connected yet — this is a sample analysis.",
			"strengths": ["Good use of Fire matches"],
			"mistakes": ["Special Attack was never used"],
			"tips": ["Save Mana to 20 for a Special Attack"],
		})


func _set_analysis_waiting(waiting: bool) -> void:
	analysis_status.visible = waiting


func _on_analysis_retry_button_pressed() -> void:
	_request_analysis()


func _on_close_analysis_button_pressed() -> void:
	analysis_window.hide()


func _on_rematch_button_pressed() -> void:
	rematch_requested.emit()
	get_tree().reload_current_scene()


# Test only: press G while playing (debug build) to preview the Game Over panel.
func _unhandled_key_input(event: InputEvent) -> void:
	if OS.is_debug_build() and event is InputEventKey and event.pressed and event.keycode == KEY_G:
		var state := _sample_state()
		state["players"][1]["health"] = 0
		show_game_over(LOCAL_PLAYER_ID, state)
