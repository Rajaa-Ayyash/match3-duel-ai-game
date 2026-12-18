@tool
class_name Gem
extends Control
## One board tile (Role 1 — UI/UX).
## Every element is a jewel with its own COLOR and its own SHAPE, so players
## who can't tell colors apart can still read the board.
##   0 Fire = ruby hexagon      1 Water = sapphire drop
##   2 Nature = emerald octagon 3 Lightning = topaz diamond
##   4 Magic = amethyst star
## Click -> emits `pressed(row, col)`; gameplay.gd forwards it to Role 2.

signal pressed(row: int, col: int)

enum Element { FIRE, WATER, NATURE, LIGHTNING, MAGIC }

const COLORS := [
	Color(0.92, 0.16, 0.24),   # Fire - ruby
	Color(0.16, 0.47, 0.97),   # Water - sapphire
	Color(0.1, 0.76, 0.42),    # Nature - emerald
	Color(1.0, 0.74, 0.14),    # Lightning - topaz
	Color(0.66, 0.3, 0.96),    # Magic - amethyst
]

@export_range(-1, 4) var element: int = 0:
	set(value):
		element = value
		queue_redraw()
@export var selected := false:
	set(value):
		selected = value
		_update_scale()
		queue_redraw()

var row := 0
var col := 0
var _hovered := false
var _time := randf() * 10.0
var _sparkle := 0.0
var _sparkle_pos := Vector2(0.5, 0.4)


func _ready() -> void:
	if custom_minimum_size == Vector2.ZERO:
		custom_minimum_size = Vector2(60, 60)
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	resized.connect(func(): pivot_offset = size / 2.0)
	pivot_offset = size / 2.0
	mouse_entered.connect(func(): _hovered = true; _update_scale(); queue_redraw())
	mouse_exited.connect(func(): _hovered = false; _update_scale(); queue_redraw())


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		pressed.emit(row, col)
		accept_event()


## Small shake, e.g. when Role 2 says the move is invalid.
func shake() -> void:
	var t := create_tween()
	for dx in [-6.0, 6.0, -4.0, 4.0, 0.0]:
		t.tween_property(self, "position:x", position.x + dx, 0.04)


func _update_scale() -> void:
	if not is_inside_tree():
		return
	var target := 1.12 if selected else (1.06 if _hovered else 1.0)
	create_tween().tween_property(self, "scale", Vector2(target, target), 0.1)


func _process(delta: float) -> void:
	if element < 0:
		return
	_time += delta
	if selected or _sparkle > 0.0:
		_sparkle = maxf(_sparkle - delta, 0.0)
		queue_redraw()
	elif randf() < delta * 0.08:  # random twinkle now and then
		_sparkle = 0.6
		_sparkle_pos = Vector2(randf_range(0.3, 0.7), randf_range(0.25, 0.55))


func _draw() -> void:
	if element < 0 or element >= COLORS.size():
		return  # empty cell
	var base: Color = COLORS[element]
	var c := size / 2.0
	var s := minf(size.x, size.y) * 0.44

	# Board slot (only for clickable board gems, not icons) + soft glow
	if mouse_filter != Control.MOUSE_FILTER_IGNORE:
		_round_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.28), 10)
	var glow_a := 0.35 + (0.25 * sin(_time * 6.0) if selected else 0.0)
	for i in 4:
		draw_circle(c, s * (1.05 + i * 0.09), Color(base, glow_a * (0.22 - i * 0.05)))

	# Jewel outline -> facets around a flat "table" in the middle
	var outline := _shape(element, c, s)
	var table := PackedVector2Array()
	for p in outline:
		table.append(c + (p - c) * 0.52 + Vector2(0, -s * 0.04))
	draw_colored_polygon(outline, base.darkened(0.45))
	var light := Vector2(-0.6, -0.8).normalized()
	var n := outline.size()
	for i in n:
		var a := outline[i]
		var b := outline[(i + 1) % n]
		var mid := (a + b) / 2.0 - c
		var shade := mid.normalized().dot(light)  # -1 dark .. 1 bright
		var col := base.lightened(0.35 * shade) if shade > 0 else base.darkened(-0.4 * shade)
		draw_colored_polygon(PackedVector2Array([a, b, table[(i + 1) % n], table[i]]), col)
	draw_colored_polygon(table, base.lightened(0.18))
	# Facet lines + outline
	for i in n:
		draw_line(outline[i], table[i], Color(1, 1, 1, 0.12), 1.0, true)
	var closed := outline.duplicate()
	closed.append(outline[0])
	draw_polyline(closed, base.darkened(0.6), 1.5, true)
	var closed_t := table.duplicate()
	closed_t.append(table[0])
	draw_polyline(closed_t, Color(1, 1, 1, 0.18), 1.0, true)

	# Shine
	draw_colored_polygon(_ellipse(c + Vector2(-s * 0.22, -s * 0.3), s * 0.22, s * 0.11, -0.6), Color(1, 1, 1, 0.55))
	draw_circle(c + Vector2(s * 0.25, s * 0.22), s * 0.05, Color(1, 1, 1, 0.5))

	# Selection ring + twinkle
	if selected:
		_round_rect_outline(Rect2(Vector2.ZERO, size).grow(-1), Color(1, 0.86, 0.45), 10, 3.0)
	elif _hovered:
		_round_rect_outline(Rect2(Vector2.ZERO, size).grow(-1), Color(1, 1, 1, 0.45), 10, 2.0)
	if _sparkle > 0.0:
		var k := sin(_sparkle / 0.6 * PI)
		_star(_sparkle_pos * size, s * 0.35 * k, Color(1, 1, 1, 0.9 * k))


## Each element has its own jewel SHAPE (not only its color).
func _shape(kind: int, c: Vector2, s: float) -> PackedVector2Array:
	var p := PackedVector2Array()
	match kind:
		Element.FIRE:  # ruby: hexagon
			for i in 6:
				var a := deg_to_rad(-90 + i * 60)
				p.append(c + Vector2(cos(a), sin(a)) * s)
		Element.WATER:  # sapphire: teardrop
			p.append(c + Vector2(0, -1.0) * s)
			for i in range(0, 9):
				var a := deg_to_rad(-15 + i * (210.0 / 8.0))
				p.append(c + Vector2(cos(a), sin(a)) * 0.72 * s + Vector2(0, 0.24) * s)
		Element.NATURE:  # emerald: octagon (emerald cut)
			var w := 0.78
			var h := 0.95
			var k := 0.32
			for v in [Vector2(-w + k, -h), Vector2(w - k, -h), Vector2(w, -h + k), Vector2(w, h - k),
					Vector2(w - k, h), Vector2(-w + k, h), Vector2(-w, h - k), Vector2(-w, -h + k)]:
				p.append(c + v * s)
		Element.LIGHTNING:  # topaz: tall diamond
			for v in [Vector2(0, -1.05), Vector2(0.45, -0.35), Vector2(0.72, 0.0),
					Vector2(0, 1.05), Vector2(-0.72, 0.0), Vector2(-0.45, -0.35)]:
				p.append(c + v * s)
		Element.MAGIC:  # amethyst: star
			for i in 10:
				var a := deg_to_rad(-90 + i * 36)
				var rad := 1.05 if i % 2 == 0 else 0.55
				p.append(c + Vector2(cos(a), sin(a)) * rad * s)
	return p


func _ellipse(c: Vector2, rx: float, ry: float, rot: float) -> PackedVector2Array:
	var p := PackedVector2Array()
	for i in 16:
		var a := TAU * i / 16.0
		p.append(c + Vector2(cos(a) * rx, sin(a) * ry).rotated(rot))
	return p


func _star(c: Vector2, r: float, col: Color) -> void:
	if r <= 0.5:
		return
	var p := PackedVector2Array()
	for i in 8:
		var a := deg_to_rad(i * 45)
		p.append(c + Vector2(cos(a), sin(a)) * (r if i % 2 == 0 else r * 0.22))
	draw_colored_polygon(p, col)


func _round_rect(rect: Rect2, color: Color, radius: int) -> void:
	var sb := StyleBoxFlat.new()
	sb.bg_color = color
	sb.set_corner_radius_all(radius)
	draw_style_box(sb, rect)


func _round_rect_outline(rect: Rect2, color: Color, radius: int, width: float) -> void:
	var sb := StyleBoxFlat.new()
	sb.draw_center = false
	sb.border_color = color
	sb.set_border_width_all(int(width))
	sb.set_corner_radius_all(radius)
	draw_style_box(sb, rect)
