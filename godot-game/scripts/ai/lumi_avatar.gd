extends Control
## Procedural animated crystal companion; no external assets required.
var _time := 0.0
var _state := "idle"

func _ready() -> void:
    custom_minimum_size = Vector2(64, 64)
    mouse_filter = Control.MOUSE_FILTER_IGNORE

func set_status(message: String) -> void:
    var text := message.to_lower()
    _state = "idle"
    if text.begins_with("listening"):
        _state = "listening"
    elif text.begins_with("speaking"):
        _state = "speaking"
    elif text.begins_with("thinking") or text.begins_with("understanding") or text.begins_with("preparing"):
        _state = "thinking"
    elif not text.is_empty() and not text.begins_with("review"):
        _state = "error"
    queue_redraw()

func _process(delta: float) -> void:
    if is_visible_in_tree():
        _time += delta
        queue_redraw()

func _draw() -> void:
    var factor := minf(size.x, size.y) / 110.0
    draw_set_transform(size * 0.5, 0.0, Vector2.ONE * factor)
    var c := Vector2(0, sin(_time * 2.4) * 3)
    var gold := Color("e8c77d")
    var glow := Color("a978ff")
    if _state == "listening":
        glow = Color("65d9ff")
    elif _state == "speaking":
        glow = Color("efb3ff")
    elif _state == "thinking":
        glow = gold
    elif _state == "error":
        glow = Color("ef9a9a")
    for i in range(5, 0, -1):
        draw_circle(c, 30.0 + i * 4.0 + sin(_time * 5.0) * 2.0, Color(glow, 0.045))
    var points := PackedVector2Array([c+Vector2(0,-35),c+Vector2(25,-12),c+Vector2(20,17),c+Vector2(0,34),c+Vector2(-20,17),c+Vector2(-25,-12)])
    draw_colored_polygon(points, Color("a06be0"))
    draw_colored_polygon(PackedVector2Array([points[0],points[1],c+Vector2(0,-12),points[5]]), Color("d9b7ff"))
    draw_colored_polygon(PackedVector2Array([points[2],points[3],points[4],c+Vector2(0,20)]), Color("7542b4"))
    points.append(points[0])
    draw_polyline(points, gold, 2.0, true)
    var blink := fmod(_time, 4.0) < 0.12
    for x in [-9,9]:
        var eye := c + Vector2(x,-3)
        if blink:
            draw_line(eye-Vector2(4,0),eye+Vector2(4,0),Color("302044"),2.0,true)
        else:
            draw_circle(eye,5.0,Color("302044"))
            draw_circle(eye+Vector2(1,-2),1.8,Color.WHITE)
    if _state == "speaking":
        draw_circle(c+Vector2(0,10), 2.5+abs(sin(_time*13))*2.0,Color("302044"))
    else:
        draw_arc(c+Vector2(0,7),5.0,0.1,PI-0.1,12,Color("302044"),2.0,true)
    for i in range(3):
        var a := _time * (1.8 if _state == "thinking" else 0.6) + i * TAU / 3.0
        draw_circle(c+Vector2(cos(a)*39,sin(a)*28),2.5,gold)
