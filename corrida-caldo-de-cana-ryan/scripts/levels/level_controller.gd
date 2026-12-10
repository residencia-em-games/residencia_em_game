extends Node2D

@export var level_width_px: int = 5504
@export var level_height_px: int = 720
@export var camera_left: int = 0
@export var camera_top: int = 0
@export var fall_limit_y: float = 820.0
@export var player_path: NodePath = ^"Player"

var _player: Node2D = null
var _handling_fall: bool = false


func _ready() -> void:
	_player = _resolve_player()
	_configure_player_and_camera()


func _physics_process(_delta: float) -> void:
	if _player == null or not is_instance_valid(_player):
		_player = _resolve_player()
		return

	if _player.global_position.y > fall_limit_y and not _handling_fall:
		_handling_fall = true
		_handle_pit_fall()


func _configure_player_and_camera() -> void:
	if _player == null:
		return

	if _player.has_method("set_camera_limits"):
		_player.set_camera_limits(camera_left, camera_top, level_width_px, level_height_px)

	var gm := get_node_or_null("/root/GameManager")
	if gm != null and gm.has_method("register_player"):
		gm.register_player(_player)


func _handle_pit_fall() -> void:
	var gm := get_node_or_null("/root/GameManager")
	var hp_before: int = int(gm.hp) if gm != null and "hp" in gm else 1

	if _player.has_method("take_damage"):
		_player.take_damage(1, 0.0)
	elif gm != null and gm.has_method("damage_player"):
		gm.damage_player(1)

	if hp_before > 1 and gm != null and gm.has_method("respawn_player"):
		gm.call_deferred("respawn_player")

	await get_tree().create_timer(0.25).timeout
	_handling_fall = false


func _resolve_player() -> Node2D:
	var candidate := get_node_or_null(player_path) as Node2D
	if candidate != null:
		return candidate
	return get_tree().get_first_node_in_group("player") as Node2D
