extends Area2D

@export var sprite_path: String = "res://assets/sprites/poca_caldo.png"

@onready var _fallback_rect: ColorRect = $FallbackRect
@onready var _sprite: Sprite2D = $Sprite2D


func _ready() -> void:
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)
	if sprite_path != "" and ResourceLoader.exists(sprite_path):
		var tex: Texture2D = load(sprite_path) as Texture2D
		if tex != null:
			_sprite.texture = tex
			_sprite.visible = true
			_fallback_rect.visible = false


func _on_body_entered(body: Node2D) -> void:
	if body.has_method("set_slowed"):
		body.set_slowed(true)


func _on_body_exited(body: Node2D) -> void:
	if body.has_method("set_slowed"):
		body.set_slowed(false)
