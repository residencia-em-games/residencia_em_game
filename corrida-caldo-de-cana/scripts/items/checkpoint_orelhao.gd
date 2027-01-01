extends Area2D

const OUTLINE_COLOR := Color(0.10, 0.12, 0.14, 1.0)

@export var checkpoint_id: int = 1
@export var sprite_path: String = "res://assets/sprites/orelhao.png"
@export var sfx_path: String = "res://assets/audio/sfx_checkpoint.wav"
@export var inactive_color: Color = Color(0.88, 0.24, 0.20, 1.0)
@export var active_color: Color = Color(0.20, 0.96, 0.36, 1.0)

var _activated: bool = false
var _pulse_time: float = 0.0
var _label_base_y: float = -106.0

@onready var _fallback_rect: ColorRect = $FallbackRect
@onready var _sprite: Sprite2D = $Sprite2D
@onready var _light_indicator: Node2D = $LightIndicator
@onready var _status_label: Label = $StatusLabel
@onready var _audio_player: AudioStreamPlayer = $AudioStreamPlayer


func _ready() -> void:
	body_entered.connect(_on_body_entered)
	_light_indicator.draw.connect(_on_draw_indicator)
	_status_label.visible = false
	_label_base_y = _status_label.position.y

	if sprite_path != "" and ResourceLoader.exists(sprite_path):
		var tex: Texture2D = load(sprite_path) as Texture2D
		if tex != null:
			_sprite.texture = tex
			_sprite.visible = true
			_fallback_rect.visible = false

	_light_indicator.queue_redraw()


func _process(delta: float) -> void:
	if not _activated:
		return
	_pulse_time += delta
	_light_indicator.queue_redraw()


func _on_draw_indicator() -> void:
	# Integrated metallic collar + dome beacon
	_light_indicator.draw_rect(Rect2(-8.0, 2.0, 16.0, 6.0), Color(0.26, 0.30, 0.36, 1.0))
	_light_indicator.draw_rect(Rect2(-8.0, 2.0, 16.0, 6.0), OUTLINE_COLOR, false, 1.5)

	var core_color := active_color if _activated else inactive_color
	if _activated:
		var pulse := 0.5 + 0.5 * sin(_pulse_time * 5.0)
		var halo_radius := 13.0 + pulse * 4.0
		_light_indicator.draw_circle(Vector2(0.0, -4.0), halo_radius, Color(core_color.r, core_color.g, core_color.b, 0.25 + pulse * 0.15))

	_light_indicator.draw_circle(Vector2(0.0, -4.0), 8.5, OUTLINE_COLOR)
	_light_indicator.draw_circle(Vector2(0.0, -4.0), 6.5, core_color)
	_light_indicator.draw_circle(Vector2(-2.0, -6.0), 2.2, Color(1.0, 1.0, 1.0, 0.8))


func _on_body_entered(_body: Node2D) -> void:
	if _activated:
		return
	# Checkpoint antigo nao sobrescreve um mais avancado ja ativado.
	if not GameManager.set_checkpoint(global_position, checkpoint_id):
		return
	_activated = true
	_pulse_time = 0.0
	_light_indicator.queue_redraw()
	_play_status_animation()
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method("play_sfx"):
		am.play_sfx(&"checkpoint_orelhao")
		return
	if sfx_path != "" and ResourceLoader.exists(sfx_path):
		var stream: AudioStream = load(sfx_path) as AudioStream
		if stream != null:
			_audio_player.stream = stream
			_audio_player.play()


func _play_status_animation() -> void:
	_status_label.visible = true
	_status_label.modulate = Color(1.0, 1.0, 1.0, 0.0)
	_status_label.position.y = _label_base_y + 10.0
	_status_label.scale = Vector2(0.8, 0.8)

	var tween := create_tween()
	tween.set_parallel(true)
	tween.tween_property(_status_label, "modulate:a", 1.0, 0.22).set_trans(Tween.TRANS_SINE)
	tween.tween_property(_status_label, "position:y", _label_base_y - 4.0, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(_status_label, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
