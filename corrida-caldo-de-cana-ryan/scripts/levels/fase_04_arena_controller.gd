extends "res://scripts/levels/level_controller.gd"

@export var arena_left: int = 2240
@export var arena_top: int = 0
@export var arena_right: int = 3520
@export var arena_bottom: int = 720
@export var arena_checkpoint_pos: Vector2 = Vector2(2368, 576)
@export var exit_unlock_delay: float = 0.8

@export var arena_trigger_path: NodePath = ^"Environment/ArenaTrigger"
@export var arena_gate_path: NodePath = ^"Environment/ArenaGate"
@export var boss_path: NodePath = ^"Enemies/BossCritico"
@export var level_exit_path: NodePath = ^"Environment/LevelExit"
@export var exit_prompt_path: NodePath = ^"Environment/ExitPromptLabel"

var _arena_locked: bool = false
var _exit_unlocked: bool = false

@onready var _arena_trigger: Area2D = get_node_or_null(arena_trigger_path) as Area2D
@onready var _arena_gate: StaticBody2D = get_node_or_null(arena_gate_path) as StaticBody2D
@onready var _boss: Node = get_node_or_null(boss_path)
@onready var _level_exit: Area2D = get_node_or_null(level_exit_path) as Area2D
@onready var _exit_prompt: Label = get_node_or_null(exit_prompt_path) as Label


func _ready() -> void:
	super._ready()
	_setup_arena_gate(false)
	_set_exit_enabled(false)

	if _exit_prompt != null:
		_exit_prompt.visible = false

	if _arena_trigger != null and not _arena_trigger.body_entered.is_connected(_on_arena_trigger_body_entered):
		_arena_trigger.body_entered.connect(_on_arena_trigger_body_entered)

	var gm := get_node_or_null("/root/GameManager")
	if gm != null and gm.has_signal("boss_defeated") and not gm.boss_defeated.is_connected(_on_boss_defeated):
		gm.boss_defeated.connect(_on_boss_defeated)


func _on_arena_trigger_body_entered(body: Node2D) -> void:
	if _arena_locked or not body.is_in_group("player"):
		return

	_arena_locked = true
	if _arena_trigger != null:
		_arena_trigger.set_deferred("monitoring", false)

	if body.has_method("set_camera_limits"):
		body.set_camera_limits(arena_left, arena_top, arena_right, arena_bottom)

	var gm := get_node_or_null("/root/GameManager")
	if gm != null and gm.has_method("set_checkpoint"):
		gm.set_checkpoint(arena_checkpoint_pos)

	_setup_arena_gate(true)

	if _boss != null and _boss.has_method("activate_boss"):
		_boss.activate_boss()


func _on_boss_defeated() -> void:
	if _exit_unlocked:
		return
	_exit_unlocked = true

	await get_tree().create_timer(exit_unlock_delay).timeout
	if not is_inside_tree():
		return

	_set_exit_enabled(true)
	if _exit_prompt != null:
		_exit_prompt.visible = true


func _setup_arena_gate(closed: bool) -> void:
	if _arena_gate == null:
		return
	_arena_gate.visible = closed
	_arena_gate.collision_layer = 1 if closed else 0
	var gate_shape := _arena_gate.get_node_or_null("CollisionShape2D") as CollisionShape2D
	if gate_shape != null:
		gate_shape.set_deferred("disabled", not closed)


func _set_exit_enabled(enabled: bool) -> void:
	if _level_exit == null:
		return
	_level_exit.set_deferred("monitoring", enabled)
	_level_exit.modulate = Color.WHITE if enabled else Color(0.55, 0.55, 0.55, 0.65)
	var exit_shape := _level_exit.get_node_or_null("CollisionShape2D") as CollisionShape2D
	if exit_shape != null:
		exit_shape.set_deferred("disabled", not enabled)
