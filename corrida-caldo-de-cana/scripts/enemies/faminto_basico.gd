extends "res://scripts/enemies/enemy_base.gd"

enum State { PATROL, CHASE, SATISFIED }

const GARRAFA_SCENE := preload("res://scenes/enemies/boss_projectile.tscn")

@export var sprite_path: String = "res://assets/sprites/faminto_basico.png"
@export var move_speed: float = 135.0
@export var patrol_speed: float = 72.0
@export var patrol_range: float = 110.0
@export var max_hp: int = 2
@export var detection_range: float = 820.0
@export var score_value: int = 100
@export var joga_garrafa: bool = false
@export var intervalo_garrafa: float = 2.0
@export var alcance_garrafa: float = 450.0

var state: State = State.PATROL
var _patrol_origin_x: float = 0.0
var _patrol_dir: float = -1.0
var _timer_garrafa: float = 0.0

func _ready() -> void:
	_init_enemy(sprite_path, max_hp)
	_patrol_origin_x = global_position.x
	_update_facing(_patrol_dir)
	_timer_garrafa = intervalo_garrafa


func _physics_process(delta: float) -> void:
	_update_hit_flash(delta)
	if state == State.SATISFIED:
		return

	_apply_gravity(delta)
	var player := _get_player()
	
	if joga_garrafa and player and global_position.distance_to(player.global_position) <= alcance_garrafa:
		_timer_garrafa -= delta
		if _timer_garrafa <= 0.0:
			_timer_garrafa = intervalo_garrafa
			_jogar_garrafa(signf(player.global_position.x - global_position.x))

	match state:
		State.PATROL:
			if player and global_position.distance_to(player.global_position) <= detection_range:
				state = State.CHASE
				if sprite_path.contains("crianca"):
					_play_audio_voice(&"crianca_attack")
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

func _jogar_garrafa(dir: float) -> void:
	var parent_node := get_parent()
	if not parent_node:
		return
	var proj := GARRAFA_SCENE.instantiate()
	proj.global_position = global_position + Vector2(dir * 30.0, -20.0)
	var vel := Vector2(dir * 300.0, -120.0)
	parent_node.add_child(proj)
	if proj.has_method("setup"):
		proj.setup("plate", vel, damage)
	_play_audio_sfx(&"tiozao_throw")
	_play_audio_voice(&"tiozao_attack")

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
