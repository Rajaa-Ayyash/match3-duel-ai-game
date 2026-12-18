@tool
class_name OrnateBox
extends StyleBox
## Fantasy frame used by panels and buttons (Role 1 — UI/UX):
## dark fill, gold border, a thin inner gold line, gold diamonds on the
## corners and an optional glow. Set it in the theme or as a panel override.

@export var bg_color := Color(0.1, 0.06, 0.18, 0.94):
	set(v): bg_color = v; emit_changed()
@export var bg_color_bottom := Color(0.06, 0.03, 0.11, 0.94):
	set(v): bg_color_bottom = v; emit_changed()
@export var border_color := Color(0.82, 0.63, 0.3):
	set(v): border_color = v; emit_changed()
@export var border_width := 2:
	set(v): border_width = v; emit_changed()
@export var corner_radius := 10:
	set(v): corner_radius = v; emit_changed()
@export var inner_line := true:
	set(v): inner_line = v; emit_changed()
@export var corner_gems := true:
	set(v): corner_gems = v; emit_changed()
@export var side_gems := false:  ## small diamonds on the left/right middle (buttons)
	set(v): side_gems = v; emit_changed()
@export var gem_color := Color(0.62, 0.32, 0.95):
	set(v): gem_color = v; emit_changed()
@export var glow_color := Color(0.62, 0.32, 0.95, 0.0):
	set(v): glow_color = v; emit_changed()
@export var glow_size := 0:
	set(v): glow_size = v; emit_changed()


func _draw(ci: RID, rect: Rect2) -> void:
	# Glow + fill + border (StyleBoxFlat does the rounded corners for us)
	var flat := StyleBoxFlat.new()
	flat.bg_color = bg_color
	flat.border_color = border_color
	flat.set_border_width_all(border_width)
	flat.set_corner_radius_all(corner_radius)
	flat.corner_detail = 6
	flat.shadow_color = glow_color
	flat.shadow_size = glow_size
	flat.anti_aliasing = true
	flat.draw(ci, rect)

	# Soft vertical gradient: fades from bg_color into bg_color_bottom
	var inner := rect.grow(-border_width)
	var r := float(maxi(corner_radius - border_width, 0)) * 0.6
	var top := inner.position.y + inner.size.y * 0.3
	var bot := inner.end.y
	var clear := Color(bg_color_bottom, 0.0)
	var dark := Color(bg_color_bottom, bg_color_bottom.a * 0.85)
	var pts := PackedVector2Array([
		Vector2(inner.position.x, top), Vector2(inner.end.x, top),
		Vector2(inner.end.x, bot - r), Vector2(inner.end.x - r, bot),
		Vector2(inner.position.x + r, bot), Vector2(inner.position.x, bot - r)])
	if bot - r > top:
		RenderingServer.canvas_item_add_polygon(ci, pts, PackedColorArray([clear, clear, dark, dark, dark, dark]))

	# Thin inner gold line
	if inner_line and rect.size.x > 40 and rect.size.y > 30:
		var line := StyleBoxFlat.new()
		line.draw_center = false
		line.border_color = Color(border_color, 0.35)
		line.set_border_width_all(1)
		line.set_corner_radius_all(maxi(corner_radius - 4, 2))
		line.anti_aliasing = true
		line.draw(ci, rect.grow(-(border_width + 4)))

	# Gold diamonds with a colored jewel in the middle
	var s := clampf(minf(rect.size.x, rect.size.y) * 0.08, 5.0, 9.0)
	if corner_gems:
		var o := border_width * 0.5
		for p in [rect.position + Vector2(o, o), Vector2(rect.end.x - o, rect.position.y + o),
				Vector2(rect.position.x + o, rect.end.y - o), rect.end - Vector2(o, o)]:
			_diamond(ci, p, s)
		_diamond(ci, Vector2(rect.get_center().x, rect.position.y + o), s * 1.25)
	if side_gems:
		var cy := rect.get_center().y
		_diamond(ci, Vector2(rect.position.x + border_width * 0.5, cy), s)
		_diamond(ci, Vector2(rect.end.x - border_width * 0.5, cy), s)


func _diamond(ci: RID, c: Vector2, s: float) -> void:
	var outer := PackedVector2Array([c + Vector2(0, -s), c + Vector2(s, 0), c + Vector2(0, s), c + Vector2(-s, 0)])
	RenderingServer.canvas_item_add_polygon(ci, outer, PackedColorArray([border_color.lightened(0.25)]))
	var k := s * 0.55
	var inner := PackedVector2Array([c + Vector2(0, -k), c + Vector2(k, 0), c + Vector2(0, k), c + Vector2(-k, 0)])
	RenderingServer.canvas_item_add_polygon(ci, inner, PackedColorArray([gem_color]))
	RenderingServer.canvas_item_add_circle(ci, c + Vector2(-k * 0.25, -k * 0.3), k * 0.22, Color(1, 1, 1, 0.8))
