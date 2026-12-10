extends Node2D

@export var radius_x: float = 22.0
@export var vertical_ratio: float = 0.34
@export var max_alpha: float = 0.42

var _current_scale: float = 1.0
var _current_alpha: float = 0.42


func update_shadow(distance_to_ground: float, max_distance: float, has_ground: bool) -> void:
	if not has_ground or max_distance <= 0.0:
		_current_scale = 0.0
		_current_alpha = 0.0
		visible = false
		return

	var factor: float = clampf(1.0 - (distance_to_ground / max_distance), 0.0, 1.0)
	_current_scale = lerpf(0.35, 1.0, factor)
	_current_alpha = max_alpha * factor
	visible = _current_alpha > 0.02
	queue_redraw()


func _draw() -> void:
	if _current_alpha <= 0.01:
		return
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(_current_scale, _current_scale * vertical_ratio))
	draw_circle(Vector2.ZERO, radius_x, Color(0.05, 0.05, 0.08, _current_alpha))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
