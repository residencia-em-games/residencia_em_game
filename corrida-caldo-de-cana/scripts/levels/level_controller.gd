extends Node2D

@export var level_width_px: int = 5504
@export var level_height_px: int = 720
@export var camera_left: int = 0
@export var camera_top: int = 0
@export var fall_limit_y: float = 760.0
@export var player_path: NodePath = ^"Player"

var _player: Node2D = null
var _handling_fall: bool = false
var _last_safe_pos: Vector2 = Vector2.ZERO
var _safe_timer: float = 0.0


func _ready() -> void:
	_player = _resolve_player()
	_configure_player_and_camera()
	if _player != null:
		_last_safe_pos = _player.global_position
	var gm := get_node_or_null("/root/GameManager")
	if gm != null and gm.has_signal("checkpoint_activated") and not gm.checkpoint_activated.is_connected(_on_checkpoint_activated):
		gm.checkpoint_activated.connect(_on_checkpoint_activated)


func _on_checkpoint_activated(pos: Vector2, _checkpoint_id: int) -> void:
	_last_safe_pos = pos


func _physics_process(delta: float) -> void:
	if _player == null or not is_instance_valid(_player):
		_player = _resolve_player()
		return

	_track_last_safe_pos(delta)

	if _player.global_position.y > fall_limit_y and not _handling_fall:
		_handling_fall = true
		_handle_pit_fall()


func _track_last_safe_pos(delta: float) -> void:
	# Ultima posicao em chao firme, com recuo da borda: cair volta para
	# ca, nao para o checkpoint. Nunca grava no ar nem na quina.
	_safe_timer -= delta
	if _safe_timer > 0.0:
		return
	_safe_timer = 0.5
	if _player is CharacterBody2D and (_player as CharacterBody2D).is_on_floor():
		if _player.global_position.y < fall_limit_y - 100.0:
			var recuo := 0.0
			var vx := (_player as CharacterBody2D).velocity.x
			if absf(vx) > 20.0:
				recuo = -signf(vx) * 24.0
			_last_safe_pos = _player.global_position + Vector2(recuo, 0.0)


func _configure_player_and_camera() -> void:
	if _player == null:
		return

	if _player.has_method("set_camera_limits"):
		_player.set_camera_limits(camera_left, camera_top, level_width_px, level_height_px)

	var gm := get_node_or_null("/root/GameManager")
	if gm != null and gm.has_method("register_player"):
		gm.register_player(_player)


func _handle_pit_fall() -> void:
	# Queda justa: -1 HP (mesmo invencivel, sem loop) e volta a borda
	# segura. Com 1 HP, a queda mata e o respawn e o do checkpoint.
	var gm := get_node_or_null("/root/GameManager")
	var hp_before: int = int(gm.hp) if gm != null and "hp" in gm else 1

	if _player is CharacterBody2D:
		(_player as CharacterBody2D).velocity = Vector2.ZERO

	if gm != null and gm.has_method("damage_player"):
		gm.damage_player(1)

	if hp_before > 1 and _last_safe_pos != Vector2.ZERO:
		if _player.has_method("respawn_at"):
			_player.respawn_at(_last_safe_pos)
		else:
			_player.global_position = _last_safe_pos

	await get_tree().create_timer(0.25).timeout
	_handling_fall = false


func _resolve_player() -> Node2D:
	var candidate := get_node_or_null(player_path) as Node2D
	if candidate != null:
		return candidate
	return get_tree().get_first_node_in_group("player") as Node2D
