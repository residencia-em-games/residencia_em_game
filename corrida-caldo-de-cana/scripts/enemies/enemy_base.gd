extends CharacterBody2D
## Base shared behavior for enemies and bosses:
## sprite/fallback loading, foot-pivot procedural animation, contact shadow,
## dust particles, SFX playback, hit flash/squash, satisfied animation, and player lookup.

const SFX_HIT_PATH := "res://assets/audio/sfx_hit.wav"
const HEART_SCRIPT := preload("res://scripts/enemies/satisfied_heart.gd")
const SheetAnim := preload("res://scripts/utils/sheet_anim.gd")

@export var gravity: float = 1150.0
@export var damage: int = 1

var hp: int = 1
var facing_dir: float = -1.0
var is_defeated: bool = false
var _player_ref: Node2D = null
var _hit_flash_timer: float = 0.0
var _base_pivot_pos: Vector2 = Vector2.ZERO
var _squash_scale: Vector2 = Vector2.ONE
var _walk_phase: float = 0.0
var _idle_phase: float = 0.0
var _sheet_hframes: int = 1
var _sheet_fps: float = 4.0
var _sheet_timer: float = 0.0
var _sheet_loop_always: bool = false

@onready var visual_pivot: Node2D = get_node_or_null("VisualPivot")
@onready var sprite: Sprite2D = get_node_or_null("VisualPivot/Sprite2D")
@onready var fallback_rect: ColorRect = get_node_or_null("VisualPivot/FallbackRect")
@onready var contact_shadow: Node2D = get_node_or_null("ContactShadow")
@onready var dash_dust: CPUParticles2D = get_node_or_null("DashDust")
@onready var damage_area: Area2D = get_node_or_null("DamageArea")
@onready var sfx_player: AudioStreamPlayer = get_node_or_null("SfxPlayer")


func _init_enemy(sprite_path: String, initial_hp: int, hframes: int = 1, fps: float = 4.0, loop_always: bool = false) -> void:
	add_to_group("inimigos")
	hp = initial_hp
	_idle_phase = randf() * TAU
	_sheet_hframes = maxi(1, hframes)
	_sheet_fps = fps
	_sheet_timer = 0.0
	_sheet_loop_always = loop_always
	if visual_pivot:
		_base_pivot_pos = visual_pivot.position
	_load_visuals(sprite_path)
	if damage_area and not damage_area.body_entered.is_connected(_on_damage_area_body_entered):
		damage_area.body_entered.connect(_on_damage_area_body_entered)


func _apply_gravity(delta: float) -> void:
	if not is_on_floor():
		velocity.y += gravity * delta
	else:
		velocity.y = 0.0


func _has_floor_ahead(dir: float, look_ahead_x: float = 30.0, max_drop: float = 48.0) -> bool:
	if is_zero_approx(dir):
		return true
	var world := get_world_2d()
	if world == null or world.direct_space_state == null:
		return true
	var foot_y: float = visual_pivot.global_position.y if visual_pivot != null else global_position.y + 32.0
	var probe_x: float = global_position.x + signf(dir) * look_ahead_x
	var query := PhysicsRayQueryParameters2D.create(
		Vector2(probe_x, foot_y - 8.0),
		Vector2(probe_x, foot_y + max_drop),
		1,
		[get_rid()]
	)
	query.hit_from_inside = false
	return not world.direct_space_state.intersect_ray(query).is_empty()


func _update_hit_flash(delta: float) -> void:
	if _hit_flash_timer > 0.0:
		_hit_flash_timer -= delta
		if _hit_flash_timer <= 0.0 and not is_defeated:
			if visual_pivot:
				visual_pivot.modulate = Color.WHITE
			else:
				modulate = Color.WHITE


func _trigger_hit_flash() -> void:
	_hit_flash_timer = 0.12
	_squash_scale = Vector2(1.24, 0.76)
	if visual_pivot:
		visual_pivot.modulate = Color(2.0, 0.6, 0.6, 1.0)
	else:
		modulate = Color(2.0, 0.6, 0.6, 1.0)


func _update_procedural_anim(delta: float, move_x: float, speed_ref: float, is_agitated: bool = false) -> void:
	if is_defeated:
		return

	var should_animate := _sheet_loop_always or absf(move_x) > 8.0
	_sheet_timer = SheetAnim.step_animation(sprite, _sheet_timer, delta, _sheet_fps, should_animate, 0)

	_squash_scale = _squash_scale.lerp(Vector2.ONE, minf(1.0, delta * 14.0))

	if contact_shadow and contact_shadow.has_method("set_air_state"):
		contact_shadow.set_air_state(is_on_floor())

	if not visual_pivot:
		return

	if absf(move_x) > 8.0:
		var speed_ratio := clampf(absf(move_x) / maxf(speed_ref, 1.0), 0.35, 1.6)
		_walk_phase += delta * (8.5 + 5.5 * speed_ratio)
		var bob := absf(sin(_walk_phase)) * 4.5
		var waddle := sin(_walk_phase) * 0.075 + signf(move_x) * 0.06
		var stride_sq := Vector2(
			1.0 + sin(_walk_phase * 2.0) * 0.045,
			1.0 - sin(_walk_phase * 2.0) * 0.045
		)
		visual_pivot.position = _base_pivot_pos + Vector2(0.0, -bob)
		visual_pivot.rotation = lerpf(visual_pivot.rotation, waddle, minf(1.0, delta * 16.0))
		visual_pivot.scale = _squash_scale * stride_sq
	elif is_agitated:
		_idle_phase += delta * 16.0
		var jitter_x := sin(_idle_phase * 1.7) * 1.8
		var hop := absf(sin(_idle_phase * 0.85)) * 2.8
		visual_pivot.position = _base_pivot_pos + Vector2(jitter_x, -hop)
		visual_pivot.rotation = sin(_idle_phase) * 0.065
		visual_pivot.scale = _squash_scale * Vector2(1.0 + sin(_idle_phase) * 0.05, 1.0 - sin(_idle_phase) * 0.05)
	else:
		_idle_phase += delta * 3.4
		var breath := sin(_idle_phase) * 0.035
		visual_pivot.position = _base_pivot_pos
		visual_pivot.rotation = lerpf(visual_pivot.rotation, 0.0, minf(1.0, delta * 12.0))
		visual_pivot.scale = _squash_scale * Vector2(1.0 - breath * 0.6, 1.0 + breath)


func _set_dash_dust(active: bool) -> void:
	if not dash_dust:
		return
	if active:
		dash_dust.direction = Vector2(-facing_dir * 0.85, -0.55)
	dash_dust.emitting = active


func _update_facing(dir: float) -> void:
	if dir == 0.0:
		return
	facing_dir = signf(dir)
	if sprite:
		sprite.flip_h = facing_dir < 0.0


func _load_visuals(sprite_path: String) -> void:
	if ResourceLoader.exists(sprite_path):
		var tex := load(sprite_path) as Texture2D
		if tex and sprite:
			SheetAnim.configure_sprite(sprite, tex, _sheet_hframes, 1)
			if fallback_rect:
				fallback_rect.visible = false
			return
	if sprite:
		sprite.visible = false
	if fallback_rect:
		fallback_rect.visible = true


func _play_sfx(path: String) -> void:
	if ResourceLoader.exists(path) and is_instance_valid(sfx_player):
		var stream := load(path) as AudioStream
		if stream:
			sfx_player.stream = stream
			sfx_player.play()


func _get_audio_manager() -> Node:
	return get_node_or_null("/root/AudioManager")


func _play_audio_sfx(event_id: StringName, fallback_path: String = "") -> void:
	var am := _get_audio_manager()
	if am != null and am.has_method("play_sfx"):
		am.play_sfx(event_id)
	elif fallback_path != "":
		_play_sfx(fallback_path)


func _play_audio_voice(event_id: StringName, bypass_cooldown: bool = false) -> void:
	var am := _get_audio_manager()
	if am != null and am.has_method("play_voice"):
		am.play_voice(event_id, bypass_cooldown)


func _check_contact_damage() -> void:
	if not damage_area or is_defeated:
		return
	for body in damage_area.get_overlapping_bodies():
		_try_damage_player(body)


func _on_damage_area_body_entered(body: Node2D) -> void:
	if not is_defeated:
		_try_damage_player(body)


func _try_damage_player(body: Node2D) -> void:
	if not is_instance_valid(body) or body == self:
		return
	if body.has_method("take_damage") and not body.is_in_group("inimigos"):
		var dir := signf(body.global_position.x - global_position.x)
		if dir == 0.0:
			dir = facing_dir
		body.take_damage(damage, dir)


func _disable_combat_collisions() -> void:
	is_defeated = true
	velocity = Vector2.ZERO
	collision_layer = 0
	collision_mask = 0
	remove_from_group("inimigos")
	_set_dash_dust(false)
	if damage_area:
		damage_area.set_deferred("monitoring", false)
		damage_area.set_deferred("monitorable", false)


func _award_score(points: int) -> void:
	var gm := get_node_or_null("/root/GameManager")
	# ALTERADO (combo): se o GameManager tem add_kill_score, usa ele (conta o combo).
	# Se não tiver, cai no add_score de antes.
	if gm and gm.has_method("add_kill_score"):
		gm.add_kill_score(points)
	elif gm and gm.has_method("add_score"):
		gm.add_score(points)


func _play_satisfied_fade(points: int, jump_height: float = 26.0, play_satisfied_sfx: bool = true) -> void:
	_disable_combat_collisions()
	_award_score(points)

	if play_satisfied_sfx:
		var am := _get_audio_manager()
		if am != null and am.has_method("play_enemy_satisfied"):
			am.play_enemy_satisfied(self)

	var heart := Node2D.new()
	heart.set_script(HEART_SCRIPT)
	heart.position = _base_pivot_pos + Vector2(0.0, -68.0)
	add_child(heart)

	var tween := create_tween()
	if visual_pivot:
		visual_pivot.rotation = 0.0
		visual_pivot.modulate = Color(0.95, 1.15, 0.95, 1.0)
		tween.set_parallel(true)
		tween.tween_property(visual_pivot, "position:y", _base_pivot_pos.y - jump_height, 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tween.tween_property(visual_pivot, "scale", Vector2(0.86, 1.18), 0.16)
		if contact_shadow:
			tween.tween_property(contact_shadow, "scale", Vector2(0.7, 0.7), 0.18)
		tween.chain().set_parallel(true)
		tween.tween_property(visual_pivot, "position:y", _base_pivot_pos.y, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tween.tween_property(visual_pivot, "scale", Vector2(1.18, 0.8), 0.16)
		if contact_shadow:
			tween.tween_property(contact_shadow, "scale", Vector2.ONE, 0.16)
		tween.chain().set_parallel(true)
		tween.tween_property(visual_pivot, "scale", Vector2(0.9, 1.05), 0.25)
		tween.tween_property(visual_pivot, "modulate:a", 0.0, 0.28)
		if contact_shadow:
			tween.tween_property(contact_shadow, "modulate:a", 0.0, 0.28)
	else:
		tween.tween_property(self, "modulate:a", 0.0, 0.45)

	tween.chain().tween_callback(queue_free)


func _get_player() -> Node2D:
	if is_instance_valid(_player_ref):
		return _player_ref
	var tree := get_tree()
	if not tree:
		return null

	for group_name in ["player", "Player"]:
		var grouped := tree.get_first_node_in_group(group_name)
		if grouped is Node2D:
			_player_ref = grouped
			return _player_ref

	var current := tree.current_scene
	if current:
		for node_name in ["Player", "player"]:
			var found := current.find_child(node_name, true, false)
			if found is Node2D:
				_player_ref = found
				return _player_ref
		var fallback := _find_player_by_layer(current)
		if fallback:
			_player_ref = fallback
			return _player_ref
	return null


func _find_player_by_layer(root: Node) -> Node2D:
	for child in root.get_children():
		if child is CharacterBody2D and (child.collision_layer & 2) != 0 and child.has_method("take_damage"):
			return child
		var nested := _find_player_by_layer(child)
		if nested:
			return nested
	return null
