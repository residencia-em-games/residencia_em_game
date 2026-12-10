extends StaticBody2D

@export var sprite_path: String = "res://assets/sprites/carro.png"
@export var fallback_color: Color = Color(0.22, 0.45, 0.78, 1.0)

@onready var _fallback_rect: ColorRect = $FallbackRect
@onready var _sprite: Sprite2D = $Sprite2D


func _ready() -> void:
	_fallback_rect.color = fallback_color
	if sprite_path != "" and ResourceLoader.exists(sprite_path):
		var tex: Texture2D = load(sprite_path) as Texture2D
		if tex != null:
			_sprite.texture = tex
			_sprite.visible = true
			_fallback_rect.visible = false
