extends "res://scripts/enemies/enemy_base.gd"

enum State { WAIT, TELEGRAPH, DASH, COOLDOWN, SATISFIED }

@export var sprite_path: String = "res://assets/sprites/sheets/motoboy_sheet.png"

@export var dash_speed: float = 270.0
@export var max_hp: int = 1
@export var detection_range: float = 540.0
@export var dash_telegraph_time: float = 0.25
@export var dash_duration: float = 1.15
@export var post_dash_cooldown: float = 0.35
@export var score_value: int = 150

var state: State = State.WAIT
var _state_timer: float = 0.0
var _dash_elapsed: float = 0.0
var _origin_position: Vector2 = Vector2.ZERO

@onready var telegraph_label: Label = $TelegraphLabel


func _ready() -> void:
	var resolved_path: String = "res://assets/sprites/sheets/motoboy_sheet.png" if sprite_path == "res://assets/sprites/faminto_rapido.png" else sprite_path
	_init_enemy(resolved_path, max_hp, 4, 4.0, true)
	_origin_position = global_position
	if telegraph_label:
		telegraph_label.visible = false


func _physics_process(delta: float) -> void:
	_update_hit_flash(delta)
	if state == State.SATISFIED:
		return

	_apply_gravity(delta)
	var player := _get_player()

	match state:
		State.WAIT:
			velocity.x = 0.0
			_set_dash_dust(false)
			if player:
				var dx := player.global_position.x - global_position.x
				if absf(dx) > 4.0:
					_update_facing(dx)
				if global_position.distance_to(player.global_position) <= detection_range:
					_start_telegraph(player)

		State.TELEGRAPH:
			velocity.x = 0.0
			_set_dash_dust(false)
			if player:
				var dx := player.global_position.x - global_position.x
				if absf(dx) > 4.0:
					_update_facing(dx)
			_state_timer -= delta
			if _state_timer <= 0.0:
				_start_dash()

		State.DASH:
			velocity.x = facing_dir * dash_speed
			_set_dash_dust(is_on_floor())
			_dash_elapsed += delta
			_state_timer -= delta
			var hit_wall := _dash_elapsed > 0.1 and is_on_wall() and get_wall_normal().x * facing_dir < -0.5
			var hit_ledge := is_on_floor() and not _has_floor_ahead(facing_dir, 34.0)
			if hit_ledge:
				velocity.x = 0.0
			if _state_timer <= 0.0 or hit_wall or hit_ledge:
				_start_cooldown()

		State.COOLDOWN:
			if is_on_floor() and not is_zero_approx(velocity.x) and not _has_floor_ahead(signf(velocity.x), 34.0):
				velocity.x = 0.0
			else:
				velocity.x = move_toward(velocity.x, 0.0, 900.0 * delta)
			_set_dash_dust(false)
			_state_timer -= delta
			if _state_timer <= 0.0:
				if player and global_position.distance_to(player.global_position) <= detection_range:
					_start_telegraph(player)
				else:
					state = State.WAIT

	move_and_slide()
	var agitated := (state == State.WAIT or state == State.TELEGRAPH)
	_update_procedural_anim(delta, velocity.x, dash_speed, agitated)
	_check_contact_damage()


func take_damage(amount: int = 1) -> void:
	if state == State.SATISFIED:
		return

	hp -= amount
	if hp > 0:
		_play_audio_sfx(&"pastel_hit", SFX_HIT_PATH)
	_trigger_hit_flash()

	if hp <= 0:
		_become_satisfied()
	elif state == State.WAIT:
		var player := _get_player()
		if player:
			_start_telegraph(player)


func _start_telegraph(player: Node2D) -> void:
	state = State.TELEGRAPH
	_state_timer = dash_telegraph_time
	var dx := player.global_position.x - global_position.x
	if absf(dx) > 4.0:
		_update_facing(dx)
	if telegraph_label:
		telegraph_label.visible = true
	var am := _get_audio_manager()
	if am != null and am.has_method("play_executive_telegraph"):
		am.play_executive_telegraph()


func _start_dash() -> void:
	state = State.DASH
	_state_timer = dash_duration
	_dash_elapsed = 0.0
	_squash_scale = Vector2(1.22, 0.82)
	_set_dash_dust(true)
	if telegraph_label:
		telegraph_label.visible = false
	var am := _get_audio_manager()
	if am != null and am.has_method("play_executive_dash"):
		am.play_executive_dash()


func _start_cooldown() -> void:
	state = State.COOLDOWN
	_state_timer = post_dash_cooldown
	_set_dash_dust(false)
	if telegraph_label:
		telegraph_label.visible = false


func _become_satisfied() -> void:
	state = State.SATISFIED
	if telegraph_label:
		telegraph_label.visible = false
	_play_satisfied_fade(score_value)


func reset_to_origin() -> void:
	if state == State.SATISFIED or is_defeated:
		return
	global_position = _origin_position
	velocity = Vector2.ZERO
	state = State.WAIT
	_state_timer = 0.0
	_dash_elapsed = 0.0
	_set_dash_dust(false)
	if telegraph_label:
		telegraph_label.visible = false
