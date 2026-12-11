class_name SheetAnim
extends RefCounted
## Shared helper for configuring and stepping horizontal sprite-sheet strips on Sprite2D.


static func configure_sprite(sprite: Sprite2D, tex: Texture2D, hframes: int = 4, vframes: int = 1) -> void:
	if sprite == null or tex == null:
		return
	sprite.texture = tex
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if sprite.region_enabled and hframes > 1:
		# Expand region width to cover the entire strip while preserving custom vertical/top cropping.
		sprite.region_rect = Rect2(0.0, sprite.region_rect.position.y, float(tex.get_width()), sprite.region_rect.size.y)
	sprite.hframes = maxi(1, hframes)
	sprite.vframes = maxi(1, vframes)
	sprite.frame = 0
	sprite.visible = true


static func step_animation(sprite: Sprite2D, timer: float, delta: float, fps: float, active: bool, hold_frame: int = 0) -> float:
	if sprite == null or sprite.hframes <= 1:
		return 0.0
	if not active:
		sprite.frame = clampi(hold_frame, 0, sprite.hframes - 1)
		return 0.0
	var frame_duration := 1.0 / maxf(fps, 0.001)
	var next_timer := timer + delta
	while next_timer >= frame_duration:
		next_timer -= frame_duration
		sprite.frame = (sprite.frame + 1) % sprite.hframes
	return next_timer
