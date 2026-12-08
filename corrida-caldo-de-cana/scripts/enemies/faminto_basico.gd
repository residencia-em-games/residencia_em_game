extends "res://scripts/enemies/enemy_base.gd"

enum State { PATROL, CHASE, SATISFIED }

const SPRITE_PATH := "res://assets/sprites/faminto_basico.png"

@export var move_speed: float = 135.0
@export var patrol_speed: float = 72.0
@export var patrol_range: float = 110.0
@export var max_hp: int = 2
@export var detection_range: float = 820.0
@export var score_value: int = 100

var state: State = State.PATROL
var _patrol_origin_x: float = 0.0
var _patrol_dir: float = -1.0


func _ready() -> void:
	_init_enemy(SPRITE_PATH, max_hp)
	_patrol_origin_x = global_position.x
	_update_facing(_patrol_dir)


func _physics_process(delta: float) -> void:
	_update_hit_flash(delta)
	if state == State.SATISFIED:
		return

	_apply_gravity(delta)
	var player := _get_player()

	match state:
		State.PATROL:
			if player and global_position.distance_to(player.global_position) <= detection_range:
				state = State.CHASE
			else:
				if global_position.x <= _patrol_origin_x - patrol_range:
					_patrol_dir = 1.0
				elif global_position.x >= _patrol_origin_x + patrol_range:
					_patrol_dir = -1.0
				elif is_on_wall() and absf(get_wall_normal().x) > 0.5:
					_patrol_dir = signf(get_wall_normal().x)
				_update_facing(_patrol_dir)
				velocity.x = move_toward(velocity.x, _patrol_dir * patrol_speed, 480.0 * delta)

		State.CHASE:
			var target_vx := 0.0
			if player:
				var dx := player.global_position.x - global_position.x
				if absf(dx) > 6.0:
					_update_facing(dx)
					target_vx = facing_dir * move_speed
			velocity.x = move_toward(velocity.x, target_vx, 720.0 * delta)

	move_and_slide()
	_update_procedural_anim(delta, velocity.x, move_speed, false)
	_check_contact_damage()


func take_damage(amount: int = 1) -> void:
	if state == State.SATISFIED:
		return

	hp -= amount
	if hp > 0:
		_play_audio_sfx(&"pastel_hit", SFX_HIT_PATH)
	_trigger_hit_flash()

	if state == State.PATROL and hp > 0:
		state = State.CHASE

	if hp <= 0:
		_become_satisfied()


func _become_satisfied() -> void:
	state = State.SATISFIED
	_play_satisfied_fade(score_value)
