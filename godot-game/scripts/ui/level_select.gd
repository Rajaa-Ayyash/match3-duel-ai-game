extends Control
## Level Select screen (Role 1 — UI/UX). One card per level in Levels.LIST.

@onready var cards: HBoxContainer = $Center/VBox/Cards


func _ready() -> void:
	for level in range(1, Levels.LIST.size() + 1):
		cards.add_child(_make_card(level))


func _make_card(level: int) -> Control:
	var info := Levels.info(level)
	var open := Levels.is_unlocked(level)
	var accent: Color = Gem.COLORS[info["gem"]]

	var card := PanelContainer.new()
	card.custom_minimum_size = Vector2(330, 0)
	var style := OrnateBox.new()
	var sky: Color = info["sky"]
	style.bg_color = Color(sky.lightened(0.06), 0.95)
	style.bg_color_bottom = Color(sky.darkened(0.7), 0.95)
	style.border_width = 3
	style.corner_radius = 14
	style.corner_gems = true
	style.gem_color = accent
	style.glow_color = Color(accent, 0.3)
	style.glow_size = 16 if open else 0
	for side in 4:
		style.set_content_margin(side, 28)
	card.add_theme_stylebox_override("panel", style)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	card.add_child(box)

	var gem := Gem.new()
	gem.custom_minimum_size = Vector2(84, 84)
	gem.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	gem.element = info["gem"]
	gem.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(gem)

	_add_label(box, "Level %d  ·  %s" % [level, info["difficulty"]], 20, accent.lightened(0.35))
	_add_label(box, info["name"], 32).theme_type_variation = &"TitleLabel"
	var text := _add_label(box, info["description"], 18, Color(0.85, 0.82, 0.95))
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.custom_minimum_size = Vector2(0, 76)
	_add_label(box, "%d seconds per turn" % info["turn_seconds"], 18, Color(0.85, 0.82, 0.95))
	_add_label(box, Levels.stars_text(Levels.stars(level)), 34, Color(1, 0.84, 0.42))

	var button := Button.new()
	button.text = "Play" if open else "Win Level %d first" % (level - 1)
	button.disabled = not open
	button.pressed.connect(_on_level_pressed.bind(level))
	box.add_child(button)
	if not open:
		card.modulate = Color(0.62, 0.62, 0.68)
	return card


func _add_label(box: Control, text: String, font_size: int, color := Color(1, 0.84, 0.42)) -> Label:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	box.add_child(label)
	return label


func _on_level_pressed(level: int) -> void:
	Levels.current = level
	get_tree().change_scene_to_file("res://scenes/ui/gameplay.tscn")


func _on_back_button_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/ui/mode_select.tscn")
