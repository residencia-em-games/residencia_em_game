extends StaticBody2D

@export var sprite_path: String = "res://assets/sprites/banca_feira.png"
@export var fallback_color: Color = Color(0.88, 0.36, 0.18, 1.0)

@onready var _fallback_group: Control = $FallbackGroup
@onready var _canopy_rect: ColorRect = $FallbackGroup/CanopyRect
@onready var _sprite: Sprite2D = $Sprite2D


func _ready() -> void:
	_canopy_rect.color = fallback_color
	if sprite_path != "" and ResourceLoader.exists(sprite_path):
		var tex: Texture2D = load(sprite_path) as Texture2D
		if tex != null:
			_sprite.texture = tex
			_sprite.visible = true
			_fallback_group.visible = false
