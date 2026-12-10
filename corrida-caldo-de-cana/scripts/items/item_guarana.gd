extends Area2D
## Guarana: vira 1 granada (maximo 2). Se ja estiver cheio, so da pontos.

@export var full_hp_bonus_score: int = 50
@export var sprite_path: String = "res://assets/sprites/guarana.png"
@export var sfx_path: String = "res://assets/audio/sfx_guarana.wav"

var _collected: bool = false
var _time: float = 0.0
var _base_y: float = 0.0

@onready var _fallback_rect: ColorRect = $FallbackRect
@onready var _sprite: Sprite2D = $Sprite2D
@onready var _audio_player: AudioStreamPlayer = $AudioStreamPlayer


func _ready() -> void:
	_base_y = position.y
	body_entered.connect(_on_body_entered)
	if sprite_path != "" and ResourceLoader.exists(sprite_path):
		var tex: Texture2D = load(sprite_path) as Texture2D
		if tex != null:
			_sprite.texture = tex
			_sprite.visible = true
			_fallback_rect.visible = false


func _process(delta: float) -> void:
	if _collected:
		return
	_time += delta
	position.y = _base_y + sin(_time * 4.0) * 4.0


func _on_body_entered(_body: Node2D) -> void:
	if _collected:
		return
	_collected = true
	set_deferred("monitoring", false)
	visible = false
	# NOVO: guarda 1 granada; se ja tem 2, ganha pontos no lugar
	if not GameManager.add_grenade():
		GameManager.add_score(full_hp_bonus_score)
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method("play_sfx"):
		am.play_sfx(&"pickup_guarana")
		queue_free()
		return
	if sfx_path != "" and ResourceLoader.exists(sfx_path):
		var stream: AudioStream = load(sfx_path) as AudioStream
		if stream != null:
			_audio_player.stream = stream
			_audio_player.play()
			await _audio_player.finished
	queue_free()
