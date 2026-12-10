extends Node2D

@export var shadow_radius: float = 22.0
@export var shadow_alpha: float = 0.34

var _scale_factor: float = 1.0


func set_air_state(on_floor: bool) -> void:
	var target := 1.0 if on_floor else 0.55
	if not is_equal_approx(_scale_factor, target):
		_scale_factor = target
		queue_redraw()


func _draw() -> void:
	var r := shadow_radius * _scale_factor
	var alpha := shadow_alpha * _scale_factor
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.32))
	draw_circle(Vector2.ZERO, r * 1.15, Color(0.05, 0.04, 0.06, alpha * 0.45))
	draw_circle(Vector2.ZERO, r, Color(0.05, 0.04, 0.06, alpha))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
