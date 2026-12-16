class_name Burst
extends Control
## A short magic sparkle burst (Role 1 — UI/UX). Frees itself when done.
##   Burst.spawn(parent, global_center, color)

const DURATION := 0.55

var color := Color.WHITE
var _t := 0.0
var _angles: Array[float] = []


static func spawn(parent: Node, center: Vector2, burst_color: Color) -> void:
	var b := Burst.new()
	b.color = burst_color
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.top_level = true
	parent.add_child(b)
	b.global_position = center


func _ready() -> void:
	for i in 8:
		_angles.append(TAU * i / 8.0 + randf_range(-0.2, 0.2))


func _process(delta: float) -> void:
	_t += delta
	if _t >= DURATION:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k := _t / DURATION          # 0 -> 1
	var fade := 1.0 - k
	draw_arc(Vector2.ZERO, 10 + 38 * k, 0, TAU, 32, Color(color.lightened(0.4), 0.8 * fade), 3.0 * fade + 0.5, true)
	draw_circle(Vector2.ZERO, 22 * (1.0 - k), Color(1, 1, 1, 0.5 * fade))
	for a in _angles:
		var p := Vector2(cos(a), sin(a)) * (8 + 44 * k)
		var r := 6.0 * fade
		var star := PackedVector2Array()
		for i in 8:
			var b := deg_to_rad(i * 45)
			star.append(p + Vector2(cos(b), sin(b)) * (r if i % 2 == 0 else r * 0.3))
		if r > 0.5:
			draw_colored_polygon(star, Color(color.lightened(0.5), fade))
