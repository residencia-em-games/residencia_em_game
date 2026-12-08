extends Area2D

@export var sprite_path: String = "res://assets/sprites/pastelaria.png"

var _triggered: bool = false

@onready var _fallback_rect: ColorRect = $FallbackRect
@onready var _fallback_label: Label = $FallbackLabel
@onready var _sprite: Sprite2D = $Sprite2D


func _ready() -> void:
	body_entered.connect(_on_body_entered)
	if sprite_path != "" and ResourceLoader.exists(sprite_path):
		var tex: Texture2D = load(sprite_path) as Texture2D
		if tex != null:
			_sprite.texture = tex
			_sprite.visible = true
			_fallback_rect.visible = false
			_fallback_label.visible = false


func _on_body_entered(_body: Node2D) -> void:
	if _triggered:
		return
	_triggered = true
	set_deferred("monitoring", false)
	var is_final_level: bool = (GameManager.current_level_index + 1) >= GameManager.LEVELS.size()
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method("play_sfx") and not is_final_level:
		am.play_sfx(&"level_complete")
	GameManager.complete_level()
