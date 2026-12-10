extends Node2D

func _draw() -> void:
	draw_line(Vector2(30, 0), Vector2(60, 0), Color.WHITE, 4.0)
	draw_colored_polygon(PackedVector2Array([Vector2(58, -9), Vector2(80, 0), Vector2(58, 9)]), Color.WHITE)
