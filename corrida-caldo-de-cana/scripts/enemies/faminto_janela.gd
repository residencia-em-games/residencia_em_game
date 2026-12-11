extends "res://scripts/enemies/enemy_base.gd"

enum State { WAIT, TELEGRAPH, COOLDOWN, SATISFIED }

const SPRITE_PATH := "res://assets/sprites/sheets/inimigo_comum_sheet.png"
const PROJECTILE_SCENE := preload("res://scenes/enemies/boss_projectile.tscn")

@export var max_hp: int = 2
@export var detection_range: float = 620.0
@export var telegraph_time: float = 0.4
@export var throw_interval: float = 2.2
@export var projectile_gravity: float = 220.0
@export var score_value: int = 150

var state: State = State.WAIT
var _state_timer: float = 0.0

@onready var telegraph_label: Label = $TelegraphLabel
@onready var throw_origin: Marker2D = $ThrowOrigin


func _ready() -> void:
	_init_enemy(SPRITE_PATH, max_hp, 4, 4.0, false)
	if telegraph_label:
		telegraph_label.visible = false


func _physics_process(delta: float) -> void:
	_update_hit_flash(delta)
	if state == State.SATISFIED:
		return

	var player := _get_player()
	if player:
		var dx := player.global_position.x - global_position.x
		if absf(dx) > 6.0:
			_update_facing(dx)

	match state:
		State.WAIT:
			if player and global_position.distance_to(player.global_position) <= detection_range:
				_start_telegraph()

		State.TELEGRAPH:
			_state_timer -= delta
			if _state_timer <= 0.0:
				_throw_plate(player)
				state = State.COOLDOWN
				_state_timer = maxf(0.2, throw_interval - telegraph_time)

		State.COOLDOWN:
			_state_timer -= delta
			if _state_timer <= 0.0:
				if player and global_position.distance_to(player.global_position) <= detection_range:
					_start_telegraph()
				else:
					state = State.WAIT

	_update_procedural_anim(delta, 0.0, 1.0, state == State.TELEGRAPH)


func take_damage(amount: int = 1) -> void:
	if state == State.SATISFIED:
		return

	hp -= amount
	if hp > 0:
		_play_audio_sfx(&"pastel_hit", SFX_HIT_PATH)
	_trigger_hit_flash()

	if hp <= 0:
		_become_satisfied()


func _start_telegraph() -> void:
	state = State.TELEGRAPH
	_state_timer = telegraph_time
	if telegraph_label:
		telegraph_label.visible = true


func _throw_plate(player: Node2D) -> void:
	if telegraph_label:
		telegraph_label.visible = false
	var parent_node := get_parent()
	if not parent_node:
		return

	var spawn_pos := throw_origin.global_position if throw_origin else global_position + Vector2(facing_dir * 16.0, 0.0)
	var target_pos := player.global_position if player else spawn_pos + Vector2(facing_dir * 260.0, 220.0)
	var delta_pos := target_pos - spawn_pos
	var dist := delta_pos.length()
	var flight_time := clampf(dist / 240.0, 1.1, 1.9)
	if delta_pos.y > 140.0:
		flight_time = maxf(flight_time, 1.45)

	var vx := delta_pos.x / flight_time
	var vy := (delta_pos.y - 0.5 * projectile_gravity * flight_time * flight_time) / flight_time

	var proj := PROJECTILE_SCENE.instantiate()
	proj.global_position = spawn_pos
	if "plate_gravity" in proj:
		proj.plate_gravity = projectile_gravity
	parent_node.add_child(proj)
	if proj.has_method("setup"):
		proj.setup("plate", Vector2(vx, vy), damage)
	_squash_scale = Vector2(1.16, 0.86)
	_play_audio_sfx(&"plate_throw")


func _become_satisfied() -> void:
	state = State.SATISFIED
	if telegraph_label:
		telegraph_label.visible = false
	_play_satisfied_fade(score_value, 14.0)
