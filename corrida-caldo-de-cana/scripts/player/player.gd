extends CharacterBody2D

enum State {
	IDLE,
	RUN,
	JUMP,
	FALL,
	HURT,
}

const SPRITE_PATH: String = "res://assets/sprites/sheets/seu_ze_sheet.png"
const SHEET_HFRAMES: int = 4
const SHEET_FPS: float = 4.0
const SheetAnim := preload("res://scripts/utils/sheet_anim.gd")
const SFX_JUMP_PATH: String = "res://assets/audio/sfx_jump.wav"
const SFX_THROW_PATH: String = "res://assets/audio/sfx_throw.wav"
const SFX_DAMAGE_PATH: String = "res://assets/audio/sfx_damage.wav"
const BASE_VISUALS_Y: float = 32.0
const FOOT_OFFSET_Y: float = 32.0
const SHADOW_MAX_DISTANCE: float = 180.0
const POCA_STEP_INTERVAL: float = 0.32

@export var move_speed: float = 260.0
@export var slow_speed: float = 130.0
@export var gravity: float = 1150.0
@export var jump_velocity: float = -590.0
@export var jump_cut_multiplier: float = 0.5
@export var jump_cut_threshold: float = -150.0
@export var coyote_time: float = 0.12
@export var jump_buffer: float = 0.12
@export var drop_through_duration: float = 0.15
@export var shoot_cooldown: float = 0.35
@export var invincibility_duration: float = 1.0
@export var hurt_duration: float = 0.2
@export var knockback_x_speed: float = 180.0
@export var knockback_y_speed: float = -220.0
@export var triple_shot_spread_deg: float = 15.0
@export var muzzle_offset: float = 24.0
@export var projectile_scene: PackedScene = preload("res://scenes/player/pastel_projectile.tscn")
@export var grenade_scene: PackedScene = preload("res://scripts/player/granada_guarana.tscn")
@export var grenade_speed: float = 550.0

var current_state: State = State.IDLE
var facing_dir: int = 1

var _is_slowed: bool = false
var _coyote_timer: float = 0.0
var _jump_buffer_timer: float = 0.0
var _shoot_cooldown_timer: float = 0.0
var _invincibility_timer: float = 0.0
var _hurt_timer: float = 0.0
var _drop_exceptions: Array[Dictionary] = []

var _was_on_floor: bool = false
var _walk_phase: float = 0.0
var _idle_phase: float = 0.0
var _anim_scale: Vector2 = Vector2.ONE
var _recoil_offset: Vector2 = Vector2.ZERO
var _poca_step_timer: float = 0.0
var _sheet_timer: float = 0.0

@onready var _visuals: Node2D = $Visuals
@onready var _fallback_rect: ColorRect = $Visuals/FallbackRect
@onready var _sprite: Sprite2D = $Visuals/Sprite2D
@onready var _contact_shadow: Node2D = $ContactShadow
@onready var _ground_ray: RayCast2D = $GroundRay
@onready var _run_dust: CPUParticles2D = $RunDustParticles
@onready var _burst_dust: CPUParticles2D = $BurstDustParticles
@onready var _camera: Camera2D = $Camera2D
@onready var _sfx_jump: AudioStreamPlayer = $SfxJump
@onready var _sfx_throw: AudioStreamPlayer = $SfxThrow
@onready var _sfx_damage: AudioStreamPlayer = $SfxDamage
@onready var _aim_arrow: Node2D = get_node_or_null("SetaMira")


func _ready() -> void:
	add_to_group("player")
	_load_visuals()
	_load_audio()
	_was_on_floor = is_on_floor()
	_update_contact_shadow()
	if _aim_arrow != null:
		_aim_arrow.visible = false

	var gm: Node = _get_game_manager()
	if gm != null:
		if gm.has_method("register_player"):
			gm.register_player(self)
		if gm.has_signal("player_died") and not gm.player_died.is_connected(_on_player_died):
			gm.player_died.connect(_on_player_died)


func _physics_process(delta: float) -> void:
	_update_drop_exceptions(delta)
	_update_timers(delta)

	if _hurt_timer <= 0.0:
		_handle_horizontal_movement()
		_handle_jump_and_drop()
	else:
		velocity.x = move_toward(velocity.x, 0.0, 200.0 * delta)

	if not is_on_floor():
		velocity.y += gravity * delta

	move_and_slide()

	var on_floor_now: bool = is_on_floor()
	if on_floor_now and not _was_on_floor:
		_anim_scale = Vector2(1.22, 0.78)
		_emit_dust_burst()
		_play_audio_sfx(&"land_soft")
	_was_on_floor = on_floor_now

	_update_state()

	if _hurt_timer <= 0.0 and _shoot_cooldown_timer <= 0.0 and Input.is_action_pressed("shoot"):
		_shoot()

	_update_aim_arrow()
	if _hurt_timer <= 0.0 and Input.is_action_just_pressed("granada"):
		_throw_grenade()

	_update_poca_step_audio(delta)
	_update_sheet_animation(delta)
	_update_procedural_animation(delta)
	_update_contact_shadow()
	_update_particles()


func set_slowed(active: bool) -> void:
	_is_slowed = active


func take_damage(amount: int = 1, knockback_dir: float = 0.0) -> void:
	if _invincibility_timer > 0.0 or amount <= 0:
		return

	_invincibility_timer = invincibility_duration
	_hurt_timer = hurt_duration
	_anim_scale = Vector2(1.18, 0.82)
	_play_audio_sfx(&"player_damage", _sfx_damage)

	var kb_sign: float = signf(knockback_dir)
	if is_zero_approx(kb_sign):
		kb_sign = -float(facing_dir)

	velocity.x = kb_sign * knockback_x_speed
	velocity.y = knockback_y_speed

	var gm: Node = _get_game_manager()
	if gm != null and gm.has_method("damage_player"):
		gm.damage_player(amount)


func get_aim_direction() -> Vector2:
	var move_axis: float = Input.get_axis("move_left", "move_right")
	var aim_x: float = 0.0
	if absf(move_axis) > 0.1:
		aim_x = signf(move_axis)

	var aim_y: float = 0.0
	if Input.is_action_pressed("aim_up"):
		aim_y -= 1.0
	if Input.is_action_pressed("aim_down"):
		aim_y += 1.0

	if is_zero_approx(aim_x) and is_zero_approx(aim_y):
		return Vector2(float(facing_dir), 0.0)

	if aim_y > 0.0 and is_zero_approx(aim_x) and is_on_floor():
		return Vector2(float(facing_dir), 0.0)

	return Vector2(aim_x, aim_y).normalized()


func set_camera_limits(left: int, top: int, right: int, bottom: int) -> void:
	_camera.limit_left = left
	_camera.limit_top = top
	_camera.limit_right = right
	_camera.limit_bottom = bottom


func respawn_at(target_position: Vector2) -> void:
	global_position = target_position
	velocity = Vector2.ZERO
	_reset_motion_state()
	# Respawn protegido: 2s de invencibilidade e camera ja enquadrada.
	grant_invincibility(2.0)
	if _camera != null:
		_camera.reset_smoothing()


func grant_invincibility(duration: float) -> void:
	_invincibility_timer = maxf(_invincibility_timer, duration)


func _on_player_died() -> void:
	_reset_motion_state()


func _reset_motion_state() -> void:
	_hurt_timer = 0.0
	_is_slowed = false
	_coyote_timer = 0.0
	_jump_buffer_timer = 0.0
	_walk_phase = 0.0
	_anim_scale = Vector2.ONE
	_recoil_offset = Vector2.ZERO
	_poca_step_timer = 0.0
	_sheet_timer = 0.0
	if _sprite != null:
		_sprite.frame = 0
	_visuals.position = Vector2(0.0, BASE_VISUALS_Y)
	_visuals.scale = Vector2.ONE
	_visuals.rotation = 0.0
	_run_dust.emitting = false
	_visuals.modulate.a = 1.0
	_clear_all_drop_exceptions()


func _load_visuals() -> void:
	if ResourceLoader.exists(SPRITE_PATH):
		var tex: Texture2D = ResourceLoader.load(SPRITE_PATH) as Texture2D
		if tex != null:
			SheetAnim.configure_sprite(_sprite, tex, SHEET_HFRAMES, 1)
			_fallback_rect.visible = false


func _load_audio() -> void:
	_assign_sfx_stream(_sfx_jump, SFX_JUMP_PATH)
	_assign_sfx_stream(_sfx_throw, SFX_THROW_PATH)
	_assign_sfx_stream(_sfx_damage, SFX_DAMAGE_PATH)


func _assign_sfx_stream(player: AudioStreamPlayer, path: String) -> void:
	if ResourceLoader.exists(path):
		var stream: AudioStream = ResourceLoader.load(path) as AudioStream
		if stream != null:
			player.stream = stream


func _play_sfx(player: AudioStreamPlayer) -> void:
	if player.stream != null:
		player.play()


func _play_audio_sfx(event_id: StringName, fallback_player: AudioStreamPlayer = null) -> void:
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method("play_sfx"):
		am.play_sfx(event_id)
	elif fallback_player != null:
		_play_sfx(fallback_player)


func _update_poca_step_audio(delta: float) -> void:
	var walking_in_puddle: bool = _is_slowed and is_on_floor() and absf(velocity.x) > 20.0 and _hurt_timer <= 0.0
	if not walking_in_puddle:
		_poca_step_timer = 0.0
		return
	if _poca_step_timer <= 0.0:
		_play_audio_sfx(&"poca_step")
		_poca_step_timer = POCA_STEP_INTERVAL
	else:
		_poca_step_timer = maxf(0.0, _poca_step_timer - delta)


func _update_timers(delta: float) -> void:
	if _shoot_cooldown_timer > 0.0:
		_shoot_cooldown_timer = maxf(0.0, _shoot_cooldown_timer - delta)

	if _hurt_timer > 0.0:
		_hurt_timer = maxf(0.0, _hurt_timer - delta)

	if _invincibility_timer > 0.0:
		_invincibility_timer = maxf(0.0, _invincibility_timer - delta)
		if _invincibility_timer > 0.0:
			var blink_on: bool = fmod(_invincibility_timer, 0.12) < 0.06
			_visuals.modulate.a = 0.3 if blink_on else 1.0
		else:
			_visuals.modulate.a = 1.0

	if is_on_floor():
		_coyote_timer = coyote_time
	else:
		_coyote_timer = maxf(0.0, _coyote_timer - delta)

	if Input.is_action_just_pressed("jump"):
		_jump_buffer_timer = jump_buffer
	else:
		_jump_buffer_timer = maxf(0.0, _jump_buffer_timer - delta)


func _handle_horizontal_movement() -> void:
	var move_axis: float = Input.get_axis("move_left", "move_right")
	if absf(move_axis) > 0.1:
		facing_dir = 1 if move_axis > 0.0 else -1
		_sprite.flip_h = facing_dir < 0
		var active_speed: float = slow_speed if _is_slowed else move_speed
		var gm: Node = _get_game_manager()
		if gm != null and gm.has_method("get_speed_multiplier"):
			active_speed *= gm.get_speed_multiplier()
		velocity.x = signf(move_axis) * active_speed
	else:
		velocity.x = 0.0


func _handle_jump_and_drop() -> void:
	if is_on_floor() and Input.is_action_pressed("aim_down") and _jump_buffer_timer > 0.0:
		if _try_drop_through_one_way():
			_jump_buffer_timer = 0.0
			_coyote_timer = 0.0
			return

	if _jump_buffer_timer > 0.0 and _coyote_timer > 0.0:
		velocity.y = jump_velocity
		_jump_buffer_timer = 0.0
		_coyote_timer = 0.0
		_anim_scale = Vector2(0.84, 1.18)
		_emit_dust_burst()
		_play_audio_sfx(&"jump", _sfx_jump)

	if Input.is_action_just_released("jump") and velocity.y < jump_cut_threshold:
		velocity.y *= jump_cut_multiplier


func _try_drop_through_one_way() -> bool:
	var dropped: bool = false
	for i in range(get_slide_collision_count()):
		var col: KinematicCollision2D = get_slide_collision(i)
		if col.get_normal().y < -0.7:
			var collider: Object = col.get_collider()
			if collider is StaticBody2D and _has_one_way_shape(collider as StaticBody2D):
				var plat: StaticBody2D = collider as StaticBody2D
				add_collision_exception_with(plat)
				_drop_exceptions.append({
					"body": plat,
					"timer": drop_through_duration,
				})
				dropped = true

	if dropped:
		position.y += 2.0
		velocity.y = maxf(velocity.y, 40.0)
	return dropped


func _has_one_way_shape(body: StaticBody2D) -> bool:
	for child in body.get_children():
		if child is CollisionShape2D and child.one_way_collision:
			return true
	return false


func _update_drop_exceptions(delta: float) -> void:
	for i in range(_drop_exceptions.size() - 1, -1, -1):
		var entry: Dictionary = _drop_exceptions[i]
		entry["timer"] = float(entry["timer"]) - delta
		if float(entry["timer"]) <= 0.0:
			var body: Variant = entry["body"]
			if is_instance_valid(body):
				remove_collision_exception_with(body as Node)
			_drop_exceptions.remove_at(i)


func _clear_all_drop_exceptions() -> void:
	for entry in _drop_exceptions:
		var body: Variant = entry["body"]
		if is_instance_valid(body):
			remove_collision_exception_with(body as Node)
	_drop_exceptions.clear()


func _update_state() -> void:
	if _hurt_timer > 0.0:
		current_state = State.HURT
	elif not is_on_floor():
		current_state = State.JUMP if velocity.y < 0.0 else State.FALL
	elif absf(velocity.x) > 1.0:
		current_state = State.RUN
	else:
		current_state = State.IDLE


func _update_sheet_animation(delta: float) -> void:
	var is_moving: bool = current_state != State.IDLE and current_state != State.HURT and absf(velocity.x) > 10.0
	_sheet_timer = SheetAnim.step_animation(_sprite, _sheet_timer, delta, SHEET_FPS, is_moving, 0)


func _update_procedural_animation(delta: float) -> void:
	var target_scale: Vector2 = Vector2.ONE
	var target_rotation: float = 0.0
	var hop_offset: float = 0.0

	match current_state:
		State.RUN:
			var phase_speed: float = 9.0 if _is_slowed else 14.0
			_walk_phase += delta * phase_speed
			hop_offset = absf(sin(_walk_phase)) * 5.0
			var run_pulse: float = cos(_walk_phase * 2.0) * 0.045
			target_scale = Vector2(1.0 - run_pulse, 1.0 + run_pulse)
			var lean_base: float = 0.04 if _is_slowed else 0.075
			target_rotation = float(facing_dir) * lean_base + sin(_walk_phase) * 0.025
		State.IDLE:
			_idle_phase += delta * 2.8
			var breath: float = sin(_idle_phase) * 0.025
			target_scale = Vector2(1.0 - breath * 0.6, 1.0 + breath)
		State.JUMP:
			target_scale = Vector2(0.94, 1.06)
			target_rotation = clampf(velocity.x / maxf(move_speed, 1.0), -1.0, 1.0) * 0.06
		State.FALL:
			target_scale = Vector2(0.95, 1.05)
			target_rotation = clampf(velocity.x / maxf(move_speed, 1.0), -1.0, 1.0) * 0.05
		State.HURT:
			target_rotation = -signf(velocity.x) * 0.14 if not is_zero_approx(velocity.x) else -float(facing_dir) * 0.14

	_anim_scale = _anim_scale.lerp(target_scale, clampf(16.0 * delta, 0.0, 1.0))
	_recoil_offset = _recoil_offset.lerp(Vector2.ZERO, clampf(18.0 * delta, 0.0, 1.0))

	_visuals.scale = _anim_scale
	_visuals.rotation = lerpf(_visuals.rotation, target_rotation, clampf(14.0 * delta, 0.0, 1.0))
	_visuals.position = Vector2(_recoil_offset.x, BASE_VISUALS_Y - hop_offset + _recoil_offset.y)


func _update_contact_shadow() -> void:
	if _contact_shadow == null:
		return

	if is_on_floor():
		_contact_shadow.position = Vector2(0.0, FOOT_OFFSET_Y)
		if _contact_shadow.has_method("update_shadow"):
			_contact_shadow.update_shadow(0.0, SHADOW_MAX_DISTANCE, true)
		return

	if _ground_ray != null:
		_ground_ray.force_raycast_update()
		if _ground_ray.is_colliding():
			var hit_point: Vector2 = _ground_ray.get_collision_point()
			var dist: float = maxf(0.0, hit_point.y - (global_position.y + FOOT_OFFSET_Y))
			_contact_shadow.global_position = Vector2(global_position.x, hit_point.y)
			if _contact_shadow.has_method("update_shadow"):
				_contact_shadow.update_shadow(dist, SHADOW_MAX_DISTANCE, true)
			return

	_contact_shadow.position = Vector2(0.0, FOOT_OFFSET_Y)
	if _contact_shadow.has_method("update_shadow"):
		_contact_shadow.update_shadow(SHADOW_MAX_DISTANCE, SHADOW_MAX_DISTANCE, false)


func _update_particles() -> void:
	if _run_dust == null:
		return
	var is_running_on_floor: bool = is_on_floor() and absf(velocity.x) > 20.0 and _hurt_timer <= 0.0
	_run_dust.direction = Vector2(-float(facing_dir) * 0.85, -0.6).normalized()
	_run_dust.emitting = is_running_on_floor


func _emit_dust_burst() -> void:
	if _burst_dust == null:
		return
	_burst_dust.restart()
	_burst_dust.emitting = true


func _shoot() -> void:
	if projectile_scene == null:
		return

	_shoot_cooldown_timer = shoot_cooldown
	var aim_dir: Vector2 = get_aim_direction()

	_recoil_offset = -aim_dir * 4.5
	_anim_scale = Vector2(0.92, 1.06)

	var gm: Node = _get_game_manager()
	var triple_active: bool = gm != null and gm.has_method("is_triple_shot_active") and gm.is_triple_shot_active()

	if triple_active:
		var spread_rad: float = deg_to_rad(triple_shot_spread_deg)
		for angle_offset in [-spread_rad, 0.0, spread_rad]:
			_spawn_projectile(aim_dir.rotated(angle_offset), true)
		_play_audio_sfx(&"throw_pastel_forte", _sfx_throw)
	else:
		_spawn_projectile(aim_dir, false)
		_play_audio_sfx(&"throw_pastel", _sfx_throw)


func _spawn_projectile(shot_dir: Vector2, is_strong: bool = false) -> void:
	var proj: Node2D = projectile_scene.instantiate() as Node2D
	if proj == null:
		return

	var container: Node = get_tree().current_scene
	if container == null:
		container = get_parent()
	if container == null:
		container = self

	container.add_child(proj)
	proj.global_position = global_position + shot_dir * muzzle_offset
	if proj.has_method("setup"):
		proj.setup(shot_dir, is_strong)
	else:
		proj.set("direction", shot_dir)


func _get_game_manager() -> Node:
	return get_node_or_null("/root/GameManager")


func _update_aim_arrow() -> void:
	if _aim_arrow == null:
		return
	_aim_arrow.visible = false


func _throw_grenade() -> void:
	var gm: Node = _get_game_manager()
	if gm == null or not gm.has_method("use_grenade"):
		return
	if not gm.use_grenade():
		return

	var dir: Vector2 = get_aim_direction()
	if is_zero_approx(dir.y):
		dir = Vector2(dir.x, -0.45).normalized()
	var grenade: Node2D = grenade_scene.instantiate() as Node2D
	if grenade == null:
		return

	var container: Node = get_tree().current_scene
	if container == null:
		container = get_parent()
	container.add_child(grenade)
	grenade.global_position = global_position + dir * muzzle_offset
	if grenade.has_method("setup"):
		grenade.setup(dir * grenade_speed)
	_play_audio_sfx(&"throw_guarana", _sfx_throw)
