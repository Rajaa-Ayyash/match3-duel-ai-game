@tool
class_name MagicBackground
extends Control
## Animated fantasy background (Role 1 — UI/UX):
## night-sky gradient, a slowly turning magic circle and floating sparks.

@export var top_color := Color(0.17, 0.07, 0.3)
@export var bottom_color := Color(0.02, 0.02, 0.07)
@export var circle_color := Color(0.85, 0.65, 0.3, 0.09)
@export var circle_center := Vector2(0.5, 0.42)  ## 0..1 of the screen
@export var spark_count := 60

var _sparks: Array[Dictionary] = []
var _time := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in spark_count:
		_sparks.append({
			"x": rng.randf(), "y": rng.randf(),
			"speed": rng.randf_range(0.01, 0.04),
			"size": rng.randf_range(1.0, 2.8),
			"phase": rng.randf() * TAU,
			"gold": rng.randf() < 0.4,
		})


func _process(delta: float) -> void:
	_time += delta
	for sp in _sparks:
		sp.y -= sp.speed * delta
		if sp.y < -0.02:
			sp.y = 1.02
	queue_redraw()


func _draw() -> void:
	var w := size.x
	var h := size.y
	# Sky gradient
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(w, 0), Vector2(w, h), Vector2(0, h)]),
		PackedColorArray([top_color, top_color, bottom_color, bottom_color]))
	# Soft purple light at the top
	for i in 10:
		draw_circle(Vector2(w * 0.5, -h * 0.1), h * (0.25 + i * 0.07), Color(0.55, 0.25, 0.85, 0.018))

	# Magic circle
	var c := Vector2(w, h) * circle_center
	var r := minf(w, h) * 0.42
	var col := circle_color
	var turn := _time * 0.05
	draw_arc(c, r, 0, TAU, 128, col, 2.0, true)
	draw_arc(c, r * 0.93, 0, TAU, 128, col, 1.0, true)
	draw_arc(c, r * 0.62, 0, TAU, 96, col, 1.5, true)
	# runes: little ticks and diamonds between the two outer rings
	for i in 48:
		var a := turn + TAU * i / 48.0
		var dir := Vector2(cos(a), sin(a))
		if i % 4 == 0:
			var p := c + dir * r * 0.965
			var t := dir.orthogonal() * 4.0
			draw_colored_polygon(PackedVector2Array([p + dir * 6, p + t, p - dir * 6, p - t]), col)
		else:
			draw_line(c + dir * r * 0.94, c + dir * r * 0.99, col, 1.0, true)
	# hexagram (two triangles) turning the other way
	for k in 2:
		var pts := PackedVector2Array()
		for i in 4:
			var a := -turn * 1.5 + k * PI / 3.0 + TAU * i / 3.0 - PI / 2.0
			pts.append(c + Vector2(cos(a), sin(a)) * r * 0.9)
		draw_polyline(pts, col, 1.5, true)

	# Floating sparks
	for sp in _sparks:
		var tw := 0.5 + 0.5 * sin(_time * 2.0 + sp.phase)
		var sc: Color = Color(1, 0.85, 0.5) if sp.gold else Color(0.75, 0.6, 1)
		var p2 := Vector2(sp.x * w + sin(_time * 0.6 + sp.phase) * 8.0, sp.y * h)
		draw_circle(p2, sp.size * 2.5, Color(sc, 0.06 * tw))
		draw_circle(p2, sp.size, Color(sc, 0.35 + 0.5 * tw))

	# Dark edges (vignette)
	var edge := Color(0, 0, 0, 0.0)
	var dark := Color(0, 0, 0, 0.45)
	var e := w * 0.12
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(e, 0), Vector2(e, h), Vector2(0, h)]),
		PackedColorArray([dark, edge, edge, dark]))
	draw_polygon(PackedVector2Array([Vector2(w - e, 0), Vector2(w, 0), Vector2(w, h), Vector2(w - e, h)]),
		PackedColorArray([edge, dark, dark, edge]))
