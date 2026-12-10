extends Node2D

var _elapsed: float = 0.0
var _duration: float = 0.65


func _ready() -> void:
	z_index = 5
	scale = Vector2(0.4, 0.4)
	var tween := create_tween()
	tween.set_parallel(true)
	tween.tween_property(self, "scale", Vector2(1.15, 1.15), 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(self, "position:y", position.y - 44.0, _duration).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(self, "modulate:a", 0.0, 0.25).set_delay(_duration - 0.25)
	tween.chain().tween_callback(queue_free)


func _process(delta: float) -> void:
	_elapsed += delta
	position.x += sin(_elapsed * 10.0) * 18.0 * delta
	queue_redraw()


func _draw() -> void:
	var outline := Color(0.18, 0.04, 0.08, 1.0)
	var fill := Color(1.0, 0.32, 0.48, 1.0)
	var highlight := Color(1.0, 0.78, 0.85, 0.9)

	# Heart outline
	draw_circle(Vector2(-5.5, -3.5), 6.8, outline)
	draw_circle(Vector2(5.5, -3.5), 6.8, outline)
	draw_colored_polygon(PackedVector2Array([Vector2(-12.2, -1.5), Vector2(12.2, -1.5), Vector2(0.0, 12.0)]), outline)

	# Heart fill
	draw_circle(Vector2(-5.5, -3.5), 5.2, fill)
	draw_circle(Vector2(5.5, -3.5), 5.2, fill)
	draw_colored_polygon(PackedVector2Array([Vector2(-10.5, -1.5), Vector2(10.5, -1.5), Vector2(0.0, 9.8)]), fill)
	draw_circle(Vector2(-6.5, -5.0), 1.8, highlight)

	# Gold sparkles
	var gold := Color(1.0, 0.9, 0.25, 1.0)
	var pulse := 0.75 + 0.35 * sin(_elapsed * 16.0)
	_draw_sparkle(Vector2(-15.0, -9.0), 4.0 * pulse, gold)
	_draw_sparkle(Vector2(15.0, -7.0), 3.4 * pulse, gold)


func _draw_sparkle(center: Vector2, r: float, color: Color) -> void:
	var pts := PackedVector2Array([
		center + Vector2(0, -r),
		center + Vector2(r * 0.3, -r * 0.3),
		center + Vector2(r, 0),
		center + Vector2(r * 0.3, r * 0.3),
		center + Vector2(0, r),
		center + Vector2(-r * 0.3, r * 0.3),
		center + Vector2(-r, 0),
		center + Vector2(-r * 0.3, -r * 0.3),
	])
	draw_colored_polygon(pts, color)
