extends Control
const AIIntegrationController = preload("res://scripts/ai/ai_integration_controller.gd")
const MatchAnalysisFixture = preload("res://tests/match_analysis_fixture.gd")
## Gameplay screen UI (Role 1 — UI/UX).
##
## This script only DISPLAYS data. It does not run the game rules.
## The GDScript Developer (Role 2) calls these functions:
##   update_game_ui(state)          -> refresh board, players, round, turn, timer
##   show_game_over(winner_id, state) -> show the result panel
## and listens to these signals:
##   special_attack_requested, ai_chat_requested,
##   analysis_requested, rematch_requested
##   tile_pressed(row, col)            -> every click on a gem
##   swap_requested(from, to)          -> player picked two neighbour gems (Vector2i col,row)
## and can call shake_tile(row, col) when a move is not allowed,
## and `await animate_match(cells)` (Array of Vector2i col,row) BEFORE sending
## the new board, so matched gems pop with sparkles.
## Damage / shield / heal / mana numbers and sounds appear automatically when
## update_game_ui() sees a stat change.
##
## AI chat (Role 4 — AI Integration):
##   listen to chat_message_sent(message) -> send it to the AI backend
##   then call display_ai_response(text)  -> shows the reply bubble
##   or call show_ai_error(message)       -> shows the error + "Try again"
##   listen to analysis_requested          -> ask the AI to analyze the match
##   then call display_ai_analysis({summary, strengths, mistakes, tips})
##   (shown in sections on the results screen: summary, strengths,
##    areas to improve, coach tip — max 3 points per list)
##   or call show_analysis_error(message)

signal special_attack_requested
signal ai_chat_requested
signal analysis_requested
signal rematch_requested
signal chat_message_sent(message: String)
signal voice_conversation_requested(language: String)
signal voice_record_requested(language: String)
signal voice_listen_requested
signal voice_cancel_requested
signal tile_pressed(row: int, col: int)
signal swap_requested(from: Vector2i, to: Vector2i)

const CHAT_BUBBLE_MAX_WIDTH := 340.0
const PLAYER_BUBBLE_COLOR := Color(0.42, 0.2, 0.62)
const AI_BUBBLE_COLOR := Color(0.2, 0.12, 0.3)
const ERROR_BUBBLE_COLOR := Color(0.55, 0.18, 0.2)

const BOARD_SIZE := 8
const GEM_SIZE := Vector2(56, 56)
const SPECIAL_ATTACK_COST := 20
var _local_player_id: int = 1

const ACTIVE_PANEL_BORDER := Color(1, 0.82, 0.35)
const MAX_STATS := {"health": 100, "shield": 30, "mana": 30}

@onready var board: GridContainer = %Board
@onready var round_label: Label = $Margin/VBox/TopBar/RoundLabel
@onready var turn_label: Label = $Margin/VBox/TopBar/TurnLabel
@onready var timer_label: Label = $Margin/VBox/TopBar/TimerLabel
@onready var player_stats: VBoxContainer = $Margin/VBox/Main/PlayerPanel/Stats
@onready var opponent_stats: VBoxContainer = $Margin/VBox/Main/OpponentPanel/Stats
@onready var special_attack_button: Button = $Margin/VBox/ActionBar/SpecialAttackButton
@onready var pause_button: Button = $Margin/VBox/ActionBar/PauseButton
@onready var rematch_button: Button = $GameOverOverlay/Center/Panel/VBox/Buttons/RematchButton
@onready var pause_overlay: Control = $PauseOverlay
@onready var game_over_overlay: Control = $GameOverOverlay
@onready var result_title: Label = $GameOverOverlay/Center/Panel/VBox/Header/Title
@onready var result_round: Label = $GameOverOverlay/Center/Panel/VBox/Header/RoundInfo
@onready var result_vs: HBoxContainer = $GameOverOverlay/Center/Panel/VBox/VsRow
@onready var stats_row: HBoxContainer = $GameOverOverlay/Center/Panel/VBox/StatsRow
@onready var stats_title: Label = $GameOverOverlay/Center/Panel/VBox/StatsTitle
@onready var chat_window: Control = $ChatWindow
@onready var chat_scroll: ScrollContainer = $ChatWindow/Center/Panel/VBox/Messages
@onready var message_list: VBoxContainer = $ChatWindow/Center/Panel/VBox/Messages/MessageList
@onready var chat_status: Label = $ChatWindow/Center/Panel/VBox/StatusLabel
@onready var retry_button: Button = $ChatWindow/Center/Panel/VBox/RetryButton
@onready var message_input: LineEdit = $ChatWindow/Center/Panel/VBox/InputRow/MessageInput
@onready var send_button: Button = $ChatWindow/Center/Panel/VBox/InputRow/SendButton

@onready var analysis_window: Control = $GameOverOverlay/Center/Panel/VBox/AISection
@onready var analysis_text: Label = $GameOverOverlay/Center/Panel/VBox/AISection/VBox/Summary
@onready var analysis_status: Label = $GameOverOverlay/Center/Panel/VBox/AISection/VBox/Header/StatusLabel
@onready var analysis_retry_button: Button = $GameOverOverlay/Center/Panel/VBox/AISection/VBox/Header/RetryButton
@onready var strengths_list: VBoxContainer = $GameOverOverlay/Center/Panel/VBox/AISection/VBox/Columns/StrengthsBox/VBox/List
@onready var improve_list: VBoxContainer = $GameOverOverlay/Center/Panel/VBox/AISection/VBox/Columns/ImproveBox/VBox/List
@onready var coach_tip: Label = $GameOverOverlay/Center/Panel/VBox/AISection/VBox/TipBox/HBox/Tip

@onready var player_panel: PanelContainer = $Margin/VBox/Main/PlayerPanel
@onready var opponent_panel: PanelContainer = $Margin/VBox/Main/OpponentPanel

var _selected: Gem = null
var _board_data: Array = []
var _last_players: Array = []
var _waiting_for_ai := false
var _last_message := ""
var _ai_controller: Node
var _voice_language: OptionButton
var _voice_record_button: Button
var _voice_listen_button: Button
var _voice_status: Label
var _conversation_button: Button
var _lumi_avatar: Control
var _match_payload: Dictionary = {}
var _solo: SoloMatch = null  # only in Single Player

# Stat tiles on the results screen: [statistics key, title, gem icon (-1 = none)]
const RESULT_STATS := [
    ["damage_dealt", "Damage Dealt", 0],
    ["healing_received", "Healing", 2],
    ["shield_gained", "Shield Gained", 1],
    ["special_attacks_used", "Special Attacks", 4],
    ["tiles_matched", "Tiles Matched", 3],
    ["timeouts", "Timeouts", -1],
]


func _ready() -> void:
    board.columns = BOARD_SIZE
    update_game_ui(_sample_state())

    _setup_voice_controls()

    _ai_controller = AIIntegrationController.new()
    add_child(_ai_controller)
    _ai_controller.setup(self)

    # Two-player online match -> let the bridge talk to Masa's NetworkManager.
    if NetworkManager.get_game_state().get("game_mode", "") == "multiplayer":
        var bridge := NetworkBridge.new()
        add_child(bridge)
        bridge.setup(self)
    elif GameMode.current == GameMode.Mode.SINGLE_PLAYER:
        Levels.paint_background($Background)
        _solo = SoloMatch.new()
        add_child(_solo)
        _solo.setup(self)


# ---------- Functions other roles call ----------

func update_game_ui(state: Dictionary) -> void:
    round_label.text = "Round %d / 30" % state.get("round", 1)
    if _solo:
        round_label.text = "Level %d  ·  %s" % [Levels.current, round_label.text]

    var is_my_turn: bool = state.get("current_player_id", 1) == _local_player_id
    var time_left: int = state.get("remaining_time", 30)

    turn_label.text = "Your Turn" if is_my_turn else "Opponent's Turn"
    timer_label.text = "Time: %ds" % time_left
    timer_label.modulate = Color(1, 0.45, 0.4) if time_left <= 10 else Color.WHITE

    _highlight_panel(player_panel, is_my_turn)
    _highlight_panel(opponent_panel, not is_my_turn)

    var players: Array = state.get("players", [])
    var local_player: Dictionary = {}
    var opponent: Dictionary = {}

    for player in players:
        if player.get("id") == _local_player_id:
            local_player = player
        else:
            opponent = player

    if not local_player.is_empty() and not opponent.is_empty():
        if _last_players.size() >= 2:
            _show_stat_changes(player_panel, _last_players[0], local_player)
            _show_stat_changes(opponent_panel, _last_players[1], opponent)

        _last_players = [
            local_player.duplicate(true),
            opponent.duplicate(true)
        ]

        _show_player(player_stats, local_player)
        _show_player(opponent_stats, opponent)

        special_attack_button.disabled = (
            not is_my_turn
            or local_player.get("mana", 0) < SPECIAL_ATTACK_COST
        )

    _show_board(state.get("board", []))


func set_match_analysis_data(
    payload: Dictionary,
    is_test_match: bool = false
) -> void:
    _match_payload = payload.duplicate(true)
    _ai_controller.set_match_payload(
        payload,
        is_test_match
    )

## Shows the results screen: Victory/Defeat banner, both players,
## match statistics and the AI analysis (requested automatically).
## Statistics come from players[i]["statistics"] in the state, or from the
## payload given to set_match_analysis_data().
func show_game_over(winner_id: Variant, state: Dictionary) -> void:
    voice_cancel_requested.emit()
    chat_window.hide()
    var won: bool = winner_id == _local_player_id
    if winner_id == null:
        result_title.text = "Draw!"
    else:
        result_title.text = "Victory!" if won else "Defeat"
    result_title.add_theme_color_override("font_color",
        Color(1, 0.84, 0.42) if won or winner_id == null else Color(0.95, 0.45, 0.45))
    SoundManager.play("win" if won or winner_id == null else "lose")
    result_round.text = "Round %d / 30" % state.get("round", 1)

    var me: Dictionary = {}
    var them: Dictionary = {}
    for p in state.get("players", []):
        if p.get("id") == _local_player_id:
            me = p
        else:
            them = p
    _fill_result_card(result_vs.get_node("PlayerCard"), me, "You")
    _fill_result_card(result_vs.get_node("OpponentCard"), them, GameMode.opponent_name())

    var stats: Dictionary = me.get("statistics", _match_payload.get("statistics", {}))
    _fill_stats(stats)

    get_tree().call_group("toast", "hide")  # don't cover the result title
    game_over_overlay.show()
    var panel: Control = $GameOverOverlay/Center/Panel
    panel.pivot_offset = panel.size / 2.0
    panel.scale = Vector2(0.7, 0.7)
    panel.modulate.a = 0.0
    var t := create_tween().set_parallel().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
    t.tween_property(panel, "scale", Vector2.ONE, 0.45)
    t.tween_property(panel, "modulate:a", 1.0, 0.25)

    # Give Role 4 a moment to store the match data, then ask for the analysis.
    await get_tree().create_timer(0.3).timeout
    if game_over_overlay.visible:
        _request_analysis()


func _fill_result_card(card: Control, p: Dictionary, fallback_name: String) -> void:
    var player_name: String = p.get("name", fallback_name)
    card.get_node("HBox/Info/Name").text = player_name
    card.get_node("HBox/Avatar/Letter").text = _initial(player_name)
    card.get_node("HBox/Info/HP").text = "%d HP" % p.get("health", 0)
    card.get_node("HBox/Info/Score").text = "%d Score" % p.get("score", 0)


func _fill_stats(stats: Dictionary) -> void:
    for child in stats_row.get_children():
        child.queue_free()
    stats_title.visible = not stats.is_empty()
    stats_row.visible = not stats.is_empty()
    if stats.is_empty():
        return
    for entry in RESULT_STATS:
        var value: Variant = stats.get(entry[0], 0)
        if value is Dictionary:  # tiles_matched is per element -> add them up
            var total := 0
            for v in value.values():
                total += int(v)
            value = total
        stats_row.add_child(_make_stat_tile(str(value), entry[1], entry[2]))


func _make_stat_tile(value: String, title: String, icon: int) -> Control:
    var tile := PanelContainer.new()
    tile.custom_minimum_size = Vector2(142, 0)
    var style := StyleBoxFlat.new()
    style.bg_color = Color(0.05, 0.02, 0.1, 0.7)
    style.border_color = Color(0.86, 0.66, 0.3, 0.45)
    style.set_border_width_all(1)
    style.set_corner_radius_all(10)
    style.set_content_margin_all(6)
    tile.add_theme_stylebox_override("panel", style)
    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation", 8)
    tile.add_child(row)
    if icon >= 0:
        var gem := Gem.new()
        gem.custom_minimum_size = Vector2(34, 34)
        gem.element = icon
        gem.mouse_filter = Control.MOUSE_FILTER_IGNORE
        gem.size_flags_vertical = Control.SIZE_SHRINK_CENTER
        row.add_child(gem)
    var col := VBoxContainer.new()
    col.add_theme_constant_override("separation", -4)
    row.add_child(col)
    var v := Label.new()
    v.text = value
    v.theme_type_variation = &"TitleLabel"
    v.add_theme_font_size_override("font_size", 24)
    col.add_child(v)
    var n := Label.new()
    n.text = title
    n.add_theme_font_size_override("font_size", 13)
    n.add_theme_color_override("font_color", Color(0.8, 0.75, 0.9))
    col.add_child(n)
    return tile


## Short message in the middle-top of the screen ("Wait for your turn!").
func show_toast(text: String, color := Color(1, 0.88, 0.6)) -> void:
    var label := Label.new()
    label.text = text
    label.theme_type_variation = &"TitleLabel"
    label.add_theme_font_size_override("font_size", 30)
    label.add_theme_color_override("font_color", color)
    label.top_level = true
    label.z_index = 20
    label.add_to_group("toast")
    add_child(label)
    await get_tree().process_frame
    if not is_instance_valid(label):
        return
    label.global_position = Vector2((size.x - label.size.x) / 2.0, 64)
    var t := create_tween()
    t.tween_interval(1.6)
    t.tween_property(label, "modulate:a", 0.0, 0.5)
    t.tween_callback(label.queue_free)


func set_rematch_button(text: String, disabled: bool) -> void:
    rematch_button.text = text
    rematch_button.disabled = disabled


## Matched gems grow, fade and burst into sparkles. Role 2: `await` this,
## then call update_game_ui() with the new board.
func animate_match(cells: Array) -> void:
    SoundManager.play("match", randf_range(0.95, 1.1))
    var t := create_tween().set_parallel()
    for cell in cells:
        var gem := _gem_at(cell.y, cell.x)
        if gem == null:
            continue
        Burst.spawn(self, gem.global_position + gem.size / 2.0, Gem.COLORS[maxi(gem.element, 0)])
        t.tween_property(gem, "scale", Vector2(1.35, 1.35), 0.25)
        t.tween_property(gem, "modulate:a", 0.0, 0.3)
    await t.finished
    _board_data = []  # the gems are invisible now: always redraw the next board


## Slides two gems into each other's place. go_back = true for a wrong move.
func animate_swap(a: Vector2i, b: Vector2i, go_back := false) -> void:
    var first := _gem_at(a.y, a.x)
    var second := _gem_at(b.y, b.x)
    var first_home := first.position
    var second_home := second.position
    var t := create_tween().set_trans(Tween.TRANS_SINE)
    t.tween_property(first, "position", second_home, 0.18)
    t.parallel().tween_property(second, "position", first_home, 0.18)
    if go_back:
        t.tween_property(first, "position", first_home, 0.18)
        t.parallel().tween_property(second, "position", second_home, 0.18)
    await t.finished
    first.position = first_home
    second.position = second_home


## New gems drop in from above. falls[Vector2i(col, row)] = rows to fall.
func animate_fall(falls: Dictionary) -> void:
    if falls.is_empty():
        return
    board.clip_contents = true
    var row_height := _gem_at(1, 0).position.y - _gem_at(0, 0).position.y
    var t := create_tween().set_parallel().set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
    for cell in falls:
        var gem := _gem_at(cell.y, cell.x)
        var home := gem.position.y
        gem.position.y = home - falls[cell] * row_height
        t.tween_property(gem, "position:y", home, 0.3 + falls[cell] * 0.05)
    await t.finished
    board.clip_contents = false


## Single Player: level name and stars on the results screen + "Next Level".
func show_level_result(stars: int) -> void:
    result_round.text = "Level %d: %s  ·  %s" % [Levels.current, Levels.info()["name"], result_round.text]
    if stars == 0:
        return
    result_round.text += "  ·  " + Levels.stars_text(stars)
    if Levels.has_next():
        var next := Button.new()
        next.text = "Next Level"
        next.pressed.connect(func():
            Levels.current += 1
            get_tree().reload_current_scene())
        rematch_button.get_parent().add_child(next)


## Floating "-9" / "+4" above a player's panel, with a matching sound.
func show_floating_text(panel: Control, text: String, color: Color, slot := 0) -> void:
    var label := Label.new()
    label.text = text
    label.theme_type_variation = &"TitleLabel"
    label.add_theme_font_size_override("font_size", 44)
    label.add_theme_color_override("font_color", color)
    label.top_level = true
    label.z_index = 10
    add_child(label)
    label.global_position = panel.global_position + Vector2(panel.size.x / 2.0 - 30, panel.size.y * 0.42 + slot * 48)
    var t := create_tween().set_parallel()
    t.tween_property(label, "global_position:y", label.global_position.y - 70, 0.9).set_ease(Tween.EASE_OUT)
    t.tween_property(label, "modulate:a", 0.0, 0.9).set_delay(0.35)
    t.chain().tween_callback(label.queue_free)


func _show_stat_changes(panel: Control, before: Dictionary, after: Dictionary) -> void:
    var slot := 0
    var dh: int = after.get("health", 0) - before.get("health", 0)
    var ds: int = after.get("shield", 0) - before.get("shield", 0)
    var dm: int = after.get("mana", 0) - before.get("mana", 0)
    if dh < 0:
        show_floating_text(panel, str(dh), Color(1, 0.35, 0.35), slot)
        SoundManager.play("damage")
        _shake_node(panel)
        slot += 1
    elif dh > 0:
        show_floating_text(panel, "+%d" % dh, Color(0.4, 1, 0.55), slot)
        SoundManager.play("heal")
        slot += 1
    if ds > 0:
        show_floating_text(panel, "+%d" % ds, Color(0.45, 0.75, 1), slot)
        SoundManager.play("shield")
        slot += 1
    if dm > 0:
        show_floating_text(panel, "+%d" % dm, Color(0.8, 0.55, 1), slot)
        SoundManager.play("mana")


func _shake_node(node: Control) -> void:
    var start := node.position
    var t := create_tween()
    for dx in [-10.0, 9.0, -6.0, 4.0, 0.0]:
        t.tween_property(node, "position:x", start.x + dx, 0.05)


# ---------- Drawing helpers ----------

func _show_player(stats: VBoxContainer, p: Dictionary) -> void:
    var player_name: String = p.get("name", "Player")
    stats.get_node("NameLabel").text = player_name
    stats.get_node("Avatar/Letter").text = _initial(player_name)
    for key in ["health", "shield", "mana"]:
        var title: String = key.capitalize()
        stats.get_node(title + "Label").text = "%s  %d / %d" % [title, p.get(key, 0), MAX_STATS[key]]
        var bar: ProgressBar = stats.get_node(title + "Bar")
        create_tween().tween_property(bar, "value", float(p.get(key, 0)), 0.35)
    stats.get_node("ScoreLabel").text = "Score: %d" % p.get("score", 0)


## Avatar letter: "Player 2" -> "2", "Raghad" -> "R".
func _initial(player_name: String) -> String:
    if player_name.begins_with("Player ") and player_name.length() > 7:
        return player_name.substr(7, 1)
    return player_name.left(1).to_upper()


func _highlight_panel(panel: PanelContainer, active: bool) -> void:
    var style = panel.get_theme_stylebox("panel").duplicate()
    if style is OrnateBox:
        style.border_color = ACTIVE_PANEL_BORDER if active else Color(0.55, 0.45, 0.35, 0.7)
        style.glow_color = Color(1, 0.75, 0.3, 0.4) if active else Color(0, 0, 0, 0)
        style.glow_size = 16 if active else 0
        style.border_width = 3 if active else 2
    panel.add_theme_stylebox_override("panel", style)


func _show_board(data: Array) -> void:
    if data == _board_data:
        return  # nothing changed (e.g. a timer tick) -> keep selection & animations
    _board_data = data.duplicate(true)
    _selected = null
    var cells := 0
    for row in data:
        cells += row.size()
    var existing := board.get_children().filter(func(n): return not n.is_queued_for_deletion())
    if existing.size() == cells:
        # Same board size: just change the jewels in place (no flicker).
        var i := 0
        for r in data.size():
            for c in data[r].size():
                var gem: Gem = existing[i]
                gem.element = data[r][c]
                gem.selected = false
                gem.scale = Vector2.ONE
                gem.modulate.a = 1.0
                i += 1
        return
    for child in board.get_children():
        child.queue_free()
    for r in data.size():
        for c in data[r].size():
            var gem := Gem.new()
            gem.custom_minimum_size = GEM_SIZE
            gem.element = data[r][c]
            gem.row = r
            gem.col = c
            gem.pressed.connect(_on_gem_pressed.bind(gem))
            board.add_child(gem)


## Role 2 can call this when a swap is not allowed.
func shake_tile(row: int, col: int) -> void:
    var gem := _gem_at(row, col)
    if gem:
        gem.shake()
        SoundManager.play("invalid")


func _gem_at(row: int, col: int) -> Gem:
    var gems := board.get_children().filter(func(n): return not n.is_queued_for_deletion())
    var i := row * BOARD_SIZE + col
    if i < 0 or i >= gems.size():
        return null
    return gems[i] as Gem


# First click selects a gem, a click on a neighbour asks to swap them.
func _on_gem_pressed(row: int, col: int, gem: Gem) -> void:
    tile_pressed.emit(row, col)
    SoundManager.play("select", 1.0 + gem.element * 0.06)
    if _selected == null:
        _selected = gem
        gem.selected = true
        return
    if _selected == gem:
        gem.selected = false
        _selected = null
        return
    var a := Vector2i(_selected.col, _selected.row)
    var b := Vector2i(col, row)
    _selected.selected = false
    if abs(a.x - b.x) + abs(a.y - b.y) == 1:
        _selected = null
        SoundManager.play("swap")
        swap_requested.emit(a, b)
    else:
        _selected = gem
        gem.selected = true


# Mock data in the shape of the team's game-state contract (page 10).
func _sample_state() -> Dictionary:
    var rows := []
    for r in BOARD_SIZE:
        var row := []
        for c in BOARD_SIZE:
            row.append(randi() % Gem.COLORS.size())
        rows.append(row)
    return {
        "round": 1, "current_player_id": 1, "remaining_time": 30,
        "players": [
            {"id": 1, "name": "You", "health": 100, "shield": 0, "mana": 0, "score": 0},
            {"id": 2, "name": GameMode.opponent_name(), "health": 100, "shield": 0, "mana": 0, "score": 0},
        ],
        "board": rows,
    }


# ---------- Buttons ----------

func _on_pause_button_pressed() -> void:
    voice_cancel_requested.emit()
    chat_window.hide()

    get_tree().paused = true
    pause_overlay.show()


func _on_resume_button_pressed() -> void:
    pause_overlay.hide()
    get_tree().paused = false


func _on_main_menu_button_pressed() -> void:
    voice_cancel_requested.emit()
    get_tree().paused = false
    if NetworkManager.peer != null:
        NetworkManager.leave_game()
    get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")


func _on_special_attack_button_pressed() -> void:
    SoundManager.play("special")
    special_attack_requested.emit()


func _on_ai_chat_button_pressed() -> void:
    chat_window.visible = not chat_window.visible

    if chat_window.visible:
        if message_list.get_child_count() == 0:
            _add_chat_bubble(
                "Hi! I'm Lumi, your magical game companion. Ask me about the rules.",
                false
            )

        message_input.grab_focus()
    else:
        voice_cancel_requested.emit()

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
    if _waiting_for_ai or not message_input.editable:
        return
    retry_button.hide()
    _set_waiting(true)
    _request_reply(_last_message)


func _on_close_chat_button_pressed() -> void:
    voice_cancel_requested.emit()
    chat_window.hide()


func _send_chat_message(text: String) -> void:
    text = text.strip_edges()
    if text.is_empty() or _waiting_for_ai or not message_input.editable:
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
    chat_status.hide()
    if waiting:
        set_voice_status("Thinking...")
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
    await get_tree().process_frame
    chat_scroll.scroll_vertical = int(chat_scroll.get_v_scroll_bar().max_value)


# ---------- AI match analysis (inside the results screen) ----------

## Role 4 calls this with the AI result. Keys: summary (String),
## strengths, mistakes, tips (Arrays of short strings). Missing keys are skipped.
func display_ai_analysis(result: Dictionary) -> void:
    _set_analysis_waiting(false)
    analysis_retry_button.hide()
    analysis_text.remove_theme_color_override("font_color")
    var summary := str(result.get("summary", ""))
    analysis_text.text = summary
    _fill_list(strengths_list, result.get("strengths", []), Color(0.55, 1, 0.65))
    _fill_list(improve_list, result.get("mistakes", []), Color(1, 0.75, 0.4))
    var tips: Array = result.get("tips", [])
    coach_tip.text = str(tips[0]) if not tips.is_empty() else "—"


func show_analysis_error(message: String = "Couldn't analyze the match.") -> void:
    _set_analysis_waiting(false)
    analysis_text.text = message
    analysis_text.add_theme_color_override("font_color", Color(1, 0.55, 0.55))
    analysis_retry_button.show()


func _fill_list(list: VBoxContainer, items: Array, bullet_color: Color) -> void:
    for child in list.get_children():
        child.queue_free()
    if items.is_empty():
        items = ["—"]
    for item in items.slice(0, 3):  # keep it short: max 3 points
        var l := RichTextLabel.new()
        l.bbcode_enabled = true
        l.fit_content = true
        l.scroll_active = false
        l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        l.add_theme_font_size_override("normal_font_size", 15)
        l.text = "[color=#%s]◆[/color] %s" % [bullet_color.to_html(false), str(item)]
        list.add_child(l)


func _request_analysis() -> void:
    analysis_retry_button.hide()
    analysis_text.remove_theme_color_override("font_color")
    analysis_text.text = "The AI is reviewing your match..."
    _fill_list(strengths_list, ["..."], Color(0.55, 1, 0.65))
    _fill_list(improve_list, ["..."], Color(1, 0.75, 0.4))
    coach_tip.text = "..."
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


func _on_rematch_button_pressed() -> void:
    var state := NetworkManager.get_game_state()

    if state.get("game_mode") == "multiplayer":
        if state.get("status") != "finished":
            return

        var error := NetworkManager.request_rematch()

        if error != OK:
            push_warning("Rematch request failed: " + str(error))

        return

    rematch_requested.emit()
    get_tree().reload_current_scene()



# Debug-only integration testing.
func _unhandled_key_input(event: InputEvent) -> void:
    if not OS.is_debug_build():
        return

    if not event is InputEventKey:
        return

    if not event.pressed or event.echo:
        return

    if NetworkManager.get_game_state().get("game_mode", "") == "multiplayer":
        return

    if _solo and event.keycode in [KEY_M, KEY_G]:
        _solo.stop()  # the preview must not mix with the real match

    if event.keycode == KEY_M:
        _demo_match()

    elif event.keycode == KEY_G:
        var payload := MatchAnalysisFixture.create_payload()

        set_match_analysis_data(payload, true)

        var state := _sample_state()
        state["round"] = payload["rounds_played"]

        state["players"][0].merge(
            payload["player"], true
        )

        state["players"][1].merge(
            payload["opponent"], true
        )

        update_game_ui(state)
        show_game_over(_local_player_id, state)

        get_viewport().set_input_as_handled()



func _demo_match() -> void:
    var r := randi() % BOARD_SIZE
    var c := randi() % (BOARD_SIZE - 2)
    await animate_match([Vector2i(c, r), Vector2i(c + 1, r), Vector2i(c + 2, r)])
    var state := _sample_state()
    state["players"] = _last_players.duplicate(true)
    state["players"][1]["health"] = maxi(state["players"][1]["health"] - 9, 0)
    state["players"][0]["mana"] = mini(state["players"][0]["mana"] + 4, 30)
    state["players"][0]["shield"] = mini(state["players"][0]["shield"] + 2, 30)
    update_game_ui(state)
func reset_ai_ui() -> void:
    game_over_overlay.hide()
    _last_players.clear()
    _set_waiting(false)
    _set_analysis_waiting(false)

    _last_message = ""

    for child in message_list.get_children():
        message_list.remove_child(child)
        child.queue_free()

    message_input.clear()
    retry_button.hide()
    chat_window.hide()

    analysis_text.text = ""
    analysis_retry_button.hide()
    _match_payload.clear()
    analysis_text.remove_theme_color_override("font_color")
    _fill_list(strengths_list, [], Color(0.55, 1, 0.65))
    _fill_list(improve_list, [], Color(1, 0.75, 0.4))
    coach_tip.text = ""
    _fill_stats({})
    set_rematch_button("Play Again", false)

func set_local_player_id(player_id: int) -> void:
    if player_id in [1, 2]:
        if _local_player_id != player_id:
            _last_players.clear()

        _local_player_id = player_id

# ---------- Voice assistant UI ----------

func _setup_voice_controls() -> void:
    var input_row := message_input.get_parent()
    var chat_layout := input_row.get_parent() as VBoxContainer
    chat_layout.add_theme_constant_override("separation", 6)
    chat_scroll.custom_minimum_size.y = 180
    chat_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL

    var voice_row := HBoxContainer.new()
    voice_row.name = "VoiceControls"
    voice_row.add_theme_constant_override("separation", 8)

    chat_layout.add_child(voice_row)
    chat_layout.move_child(
        voice_row,
        input_row.get_index()
    )

    _voice_language = OptionButton.new()
    _voice_language.name = "VoiceLanguage"
    _voice_language.add_item("EN")
    _voice_language.add_item("AR")
    _voice_language.select(0)
    _voice_language.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    _voice_language.custom_minimum_size.x = 72
    message_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _voice_language.tooltip_text = "Select recording language"
    _voice_language.add_theme_font_size_override("font_size", 18)
    voice_row.add_child(_voice_language)

    _voice_record_button = Button.new()
    _voice_record_button.name = "RecordButton"
    _voice_record_button.text = "Record"
    _voice_record_button.tooltip_text = "Record a voice question"
    _voice_record_button.add_theme_font_size_override("font_size", 18)
    _voice_record_button.pressed.connect(
        _on_voice_record_pressed
    )
    input_row.add_child(_voice_record_button)
    input_row.move_child(_voice_record_button, send_button.get_index())

    _voice_listen_button = Button.new()
    _voice_listen_button.name = "ListenButton"
    _voice_listen_button.text = "Listen"
    _voice_listen_button.disabled = true
    _voice_listen_button.tooltip_text = "Listen to the latest AI reply"
    _voice_listen_button.add_theme_font_size_override("font_size", 18)
    _voice_listen_button.pressed.connect(
        _on_voice_listen_pressed
    )
    voice_row.add_child(_voice_listen_button)

    _conversation_button = Button.new()
    _conversation_button.text = "Voice chat"
    _conversation_button.tooltip_text = "Start continuous voice conversation"
    _conversation_button.pressed.connect(func():
        voice_conversation_requested.emit("ar" if _voice_language.selected == 1 else "en")
    )
    voice_row.add_child(_conversation_button)
    voice_row.move_child(_conversation_button, 1)
    _conversation_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _conversation_button.text = "Start voice chat"
    _voice_record_button.icon = _lumi_icon("mic")
    _voice_record_button.text = ""
    _voice_listen_button.icon = _lumi_icon("speaker")
    _voice_listen_button.text = ""
    send_button.icon = _lumi_icon("send")
    send_button.text = ""
    send_button.tooltip_text = "Send message"
    _conversation_button.icon = _lumi_icon("wave")
    for button in [_voice_language, _voice_record_button, _voice_listen_button, _conversation_button, send_button]:
        button.add_theme_font_size_override("font_size", 16)
        button.custom_minimum_size = Vector2(42, 40)
        for state in ["normal", "hover", "pressed", "disabled", "focus"]:
            var style := StyleBoxFlat.new()
            style.bg_color = Color("432760") if button == _conversation_button else Color("241638")
            if state == "hover" or state == "pressed":
                style.bg_color = Color("694294")
            if state == "disabled":
                style.bg_color = Color("21182e")
            style.set_corner_radius_all(18)
            style.set_border_width_all(1)
            style.border_color = Color("c8a45f") if button == _conversation_button or state == "focus" else Color("66517e")
            style.content_margin_left = 10
            style.content_margin_right = 10
            style.content_margin_top = 6
            style.content_margin_bottom = 6
            button.add_theme_stylebox_override(state, style)
    _voice_language.custom_minimum_size.x = 72
    chat_layout.move_child(voice_row, input_row.get_index() + 1)

    var header := $ChatWindow/Center/Panel/VBox/Header as HBoxContainer
    var title_label := header.get_node("Title") as Label
    var identity := VBoxContainer.new()
    identity.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    identity.add_theme_constant_override("separation", 2)
    header.add_child(identity)
    header.move_child(identity, 0)
    title_label.reparent(identity, false)
    title_label.text = "Lumi"
    _voice_status = Label.new()
    _voice_status.name = "VoiceStatus"
    _voice_status.add_theme_font_size_override("font_size", 14)
    _voice_status.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
    _voice_status.text = "AI Companion · Ready"
    identity.add_child(_voice_status)
    _lumi_avatar = preload("res://scripts/ai/lumi_avatar.gd").new()
    header.add_child(_lumi_avatar)
    header.move_child(_lumi_avatar, 0)
    message_input.placeholder_text = "Ask Lumi..."
    message_input.max_length = 500


func _on_voice_record_pressed() -> void:
    var language := "en"

    if _voice_language.selected == 1:
        language = "ar"

    voice_record_requested.emit(language)


func _on_voice_listen_pressed() -> void:
    voice_listen_requested.emit()


func set_conversation_controls(active: bool, busy: bool) -> void:
    _conversation_button.text = "End voice chat" if active else "Start voice chat"
    _conversation_button.disabled = busy and not active
    _voice_record_button.visible = not active
    _voice_listen_button.visible = not active
    message_input.get_parent().visible = not active
    if active:
        _voice_record_button.disabled = true
        _voice_listen_button.disabled = true
        _voice_language.disabled = true


func set_voice_status(message: String) -> void:
    if is_instance_valid(_lumi_avatar):
        _lumi_avatar.set_status(message)
    _voice_status.text = message if not message.is_empty() else "AI Companion · Ready"
    _voice_status.tooltip_text = message


func set_voice_controls(
    recording: bool,
    processing: bool,
    playing: bool,
    can_listen: bool
) -> void:
    _voice_record_button.icon = _lumi_icon("stop" if recording else "mic")
    _voice_record_button.tooltip_text = "Stop recording" if recording else "Record a voice question"
    _voice_listen_button.icon = _lumi_icon("stop" if playing else "speaker")
    _voice_listen_button.tooltip_text = "Stop playback" if playing else "Listen to latest reply"

    _voice_language.disabled = (
        recording or processing or playing
    )

    _voice_record_button.disabled = (
        processing or playing
    )

    _voice_listen_button.disabled = (
        recording or processing or not can_listen
    )


func display_transcription(text: String) -> void:
    message_input.text = text.left(
        message_input.max_length
    )

    message_input.caret_column = message_input.text.length()

    if chat_window.visible:
        message_input.grab_focus()

    if text.length() > message_input.max_length:
        set_voice_status(
            "Recording is too long. Please review the text."
        )
    else:
        set_voice_status(
            "Review your question before sending."
        )


func _lumi_icon(kind: String) -> Texture2D:
    var paths := {
        "mic": '<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3M8 22h8"/>',
        "speaker": '<path d="M3 9h4l5-4v14l-5-4H3zM16 8a6 6 0 0 1 0 8M19 5a10 10 0 0 1 0 14"/>',
        "send": '<path d="m3 3 18 9-18 9 4-9zM7 12h14"/>',
        "wave": '<path d="M3 10v4M7 6v12M12 2v20M17 6v12M21 10v4"/>',
        "stop": '<rect x="6" y="6" width="12" height="12" rx="2"/>'
    }
    var svg := '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#e8c77d" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + str(paths.get(kind, "")) + '</svg>'
    var image := Image.new()
    image.load_svg_from_string(svg)
    return ImageTexture.create_from_image(image)
