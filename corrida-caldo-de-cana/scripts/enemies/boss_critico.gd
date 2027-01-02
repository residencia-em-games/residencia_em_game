extends "res://scripts/enemies/enemy_base.gd"

enum State { IDLE, TELEGRAPH, CHARGE, THROW_PLATES, SHOCKWAVE, RECOVER, DEFEATED }
enum AttackType { CHARGE, THROW_PLATES, SHOCKWAVE }

const SPRITE_PATH := "res://assets/sprites/sheets/critico_sheet.png"
const SFX_BOSS_CHARGE_PATH := "res://assets/audio/sfx_boss_charge.wav"
const PROJECTILE_SCENE := preload("res://scenes/enemies/boss_projectile.tscn")

const ATTACK_SEQUENCE: Array[AttackType] = [
	AttackType.CHARGE,
	AttackType.THROW_PLATES,
	AttackType.SHOCKWAVE,
]

# NOVO (chefe): ordem dos ataques na fase 2 (Fúria). Começa pela onda e repete a investida,
# então o jogador não consegue decorar o padrão da fase 1.
const ATTACK_SEQUENCE_FURIA: Array[AttackType] = [
	AttackType.SHOCKWAVE,
	AttackType.CHARGE,
	AttackType.THROW_PLATES,
	AttackType.CHARGE,
]

@export var max_hp: int = 15
@export var activation_range: float = 1050.0
@export var telegraph_duration: float = 0.5
@export var recover_duration: float = 0.65
@export var charge_speed: float = 360.0
@export var charge_max_duration: float = 1.8
@export var plate_count: int = 3
@export var plate_speed: float = 420.0
@export var plate_interval: float = 0.22
@export var shockwave_speed: float = 320.0
@export var score_value: int = 1500

var state: State = State.IDLE
var _activated: bool = false
var _next_attack_index: int = 0
var _pending_attack: AttackType = AttackType.CHARGE
var _state_timer: float = 0.0
var _charge_elapsed: float = 0.0
var _plates_thrown: int = 0
var _plate_burst_timer: float = 0.0
var _shockwave_emitted: bool = false
var _origin_position: Vector2 = Vector2.ZERO
var _phase: int = 1 # NOVO (chefe): 1 = normal, 2 = Fúria (abaixo de 50% da vida)
# Valores-base guardados no _ready para o reset desfazer a Fúria sem
# depender dos defaults do script (a cena pode sobrescrever exports).
var _base_telegraph_duration: float = 0.5
var _base_recover_duration: float = 0.65
var _base_charge_speed: float = 360.0
var _base_plate_count: int = 3

@onready var telegraph_label: Label = $TelegraphLabel
@onready var plate_origin: Marker2D = $PlateOrigin
@onready var shockwave_origin: Marker2D = $ShockwaveOrigin


func _ready() -> void:
	_init_enemy(SPRITE_PATH, max_hp, 4, 4.0, true)
	_origin_position = global_position
	_base_telegraph_duration = telegraph_duration
	_base_recover_duration = recover_duration
	_base_charge_speed = charge_speed
	_base_plate_count = plate_count
	if telegraph_label:
		telegraph_label.visible = false


func activate_boss() -> void:
	if _activated or state == State.DEFEATED:
		return
	_activated = true
	_notify_boss_hp()
	_play_audio_voice(&"boss_intro", true)
	_begin_next_telegraph()


func _physics_process(delta: float) -> void:
	_update_hit_flash(delta)
	if state == State.DEFEATED:
		return

	_apply_gravity(delta)
	var player := _get_player()

	match state:
		State.IDLE:
			velocity.x = 0.0
			_set_dash_dust(false)
			if player and global_position.distance_to(player.global_position) <= activation_range:
				activate_boss()

		State.TELEGRAPH:
			velocity.x = 0.0
			_set_dash_dust(false)
			_face_player(player)
			_state_timer -= delta
			if _state_timer <= 0.0:
				_execute_pending_attack(player)

		State.CHARGE:
			velocity.x = facing_dir * charge_speed
			_set_dash_dust(is_on_floor())
			_charge_elapsed += delta
			_state_timer -= delta
			var hit_front_wall := _charge_elapsed > 0.1 and is_on_wall() and get_wall_normal().x * facing_dir < -0.5
			var hit_ledge := is_on_floor() and not _has_floor_ahead(facing_dir, 48.0)
			if hit_ledge:
				velocity.x = 0.0
			if _state_timer <= 0.0 or hit_front_wall or hit_ledge:
				_begin_recover()

		State.THROW_PLATES:
			velocity.x = 0.0
			_set_dash_dust(false)
			_face_player(player)
			_plate_burst_timer -= delta
			if _plate_burst_timer <= 0.0 and _plates_thrown < plate_count:
				_spawn_plate(_plates_thrown)
				_plates_thrown += 1
				_plate_burst_timer = plate_interval
			if _plates_thrown >= plate_count and _plate_burst_timer <= 0.0:
				_begin_recover()

		State.SHOCKWAVE:
			velocity.x = 0.0
			_set_dash_dust(false)
			if not _shockwave_emitted:
				_spawn_shockwaves()
				_shockwave_emitted = true
			_state_timer -= delta
			if _state_timer <= 0.0:
				_begin_recover()

		State.RECOVER:
			velocity.x = move_toward(velocity.x, 0.0, 900.0 * delta)
			_set_dash_dust(false)
			_state_timer -= delta
			if _state_timer <= 0.0:
				_begin_next_telegraph()

	move_and_slide()
	_update_procedural_anim(delta, velocity.x, charge_speed, state == State.TELEGRAPH)
	_check_contact_damage()


func take_damage(amount: int = 1) -> void:
	if state == State.DEFEATED:
		return

	if not _activated:
		activate_boss()

	hp = maxi(0, hp - amount)
	if hp > 0:
		_play_audio_sfx(&"pastel_hit", SFX_HIT_PATH)
	_trigger_hit_flash()

	# NOVO (chefe): na metade da vida (ou menos) ele entra na fase 2.
	# Fica ANTES do _notify_boss_hp para o HUD já receber a fase nova.
	if _phase == 1 and hp > 0 and hp * 2 <= max_hp:
		_enter_phase_2()

	_notify_boss_hp()

	if hp <= 0:
		_defeat_boss()


func _enter_phase_2() -> void:
	_phase = 2
	telegraph_duration = 0.3 # avisa menos tempo antes de atacar (era 0.5)
	recover_duration = 0.4 # descansa menos entre os ataques (era 0.65)
	charge_speed *= 1.25 # investida mais rápida
	plate_count += 2 # joga 2 pratos a mais
	_next_attack_index = 0 # recomeça a lista nova de ataques

	# pinta só o sprite de vermelho (o visual_pivot é usado pelo flash de dano)
	if sprite != null:
		sprite.modulate = Color(1.0, 0.7, 0.7, 1.0)

	_play_audio_voice(&"boss_intro", true) # reaproveita a voz do chefe como "grito" da fúria

	var gm := get_node_or_null("/root/GameManager")
	if gm and gm.has_method("notify_boss_phase"):
		gm.notify_boss_phase(2)


func _begin_next_telegraph() -> void:
	if state == State.DEFEATED:
		return
	# ALTERADO (chefe): escolhe a lista de ataques conforme a fase (antes usava só ATTACK_SEQUENCE)
	var sequence: Array[AttackType] = ATTACK_SEQUENCE
	if _phase == 2:
		sequence = ATTACK_SEQUENCE_FURIA

	_pending_attack = sequence[_next_attack_index]
	_next_attack_index = (_next_attack_index + 1) % sequence.size()
	state = State.TELEGRAPH
	_state_timer = telegraph_duration
	_face_player(_get_player())

	if telegraph_label:
		telegraph_label.visible = true
		match _pending_attack:
			AttackType.CHARGE:
				telegraph_label.text = "! INVESTIDA !"
			AttackType.THROW_PLATES:
				telegraph_label.text = "! PRATOS !"
			AttackType.SHOCKWAVE:
				telegraph_label.text = "! ONDA !"

	match _pending_attack:
		AttackType.CHARGE:
			_play_audio_sfx(&"boss_charge", SFX_BOSS_CHARGE_PATH)
			_play_audio_voice(&"boss_charge_vo")
		AttackType.THROW_PLATES:
			_play_audio_voice(&"boss_plates_vo")
		AttackType.SHOCKWAVE:
			_play_audio_sfx(&"boss_shockwave", SFX_BOSS_CHARGE_PATH)


func _execute_pending_attack(player: Node2D) -> void:
	if telegraph_label:
		telegraph_label.visible = false
	_face_player(player)

	match _pending_attack:
		AttackType.CHARGE:
			state = State.CHARGE
			_state_timer = charge_max_duration
			_charge_elapsed = 0.0
			_squash_scale = Vector2(1.2, 0.84)
		AttackType.THROW_PLATES:
			state = State.THROW_PLATES
			_plates_thrown = 0
			_plate_burst_timer = 0.0
		AttackType.SHOCKWAVE:
			state = State.SHOCKWAVE
			_shockwave_emitted = false
			_squash_scale = Vector2(1.26, 0.76)
			_state_timer = 0.55


func _begin_recover() -> void:
	state = State.RECOVER
	_set_dash_dust(false)
	_state_timer = recover_duration


func _spawn_plate(index: int) -> void:
	var parent_node := get_parent()
	if not parent_node:
		return
	var proj := PROJECTILE_SCENE.instantiate()
	var spawn_pos := plate_origin.global_position if plate_origin else global_position + Vector2(facing_dir * 48.0, -16.0)
	proj.global_position = spawn_pos
	var arc_y := -85.0 - float(index) * 50.0
	var vel := Vector2(facing_dir * plate_speed, arc_y)
	parent_node.add_child(proj)
	if proj.has_method("setup"):
		proj.setup("plate", vel, damage)
	_play_audio_sfx(&"plate_throw")


func _spawn_shockwaves() -> void:
	var parent_node := get_parent()
	if not parent_node:
		return
	var base_pos := shockwave_origin.global_position if shockwave_origin else global_position + Vector2(0.0, 52.0)
	for dir in [-1.0, 1.0]:
		var proj := PROJECTILE_SCENE.instantiate()
		proj.global_position = base_pos + Vector2(dir * 40.0, 0.0)
		parent_node.add_child(proj)
		if proj.has_method("setup"):
			proj.setup("shockwave", Vector2(dir * shockwave_speed, 0.0), damage)


func _defeat_boss() -> void:
	state = State.DEFEATED
	if telegraph_label:
		telegraph_label.visible = false

	var gm := get_node_or_null("/root/GameManager")
	if gm and gm.has_method("notify_boss_defeated"):
		gm.notify_boss_defeated()

	_play_audio_voice(&"boss_defeated_vo", true)
	_play_satisfied_fade(score_value, 32.0, false)


func _notify_boss_hp() -> void:
	var gm := get_node_or_null("/root/GameManager")
	if gm and gm.has_method("notify_boss_hp"):
		gm.notify_boss_hp(hp, max_hp)


func _face_player(player: Node2D) -> void:
	if not player:
		return
	var dx := player.global_position.x - global_position.x
	if absf(dx) > 6.0:
		_update_facing(dx)
		if plate_origin:
			plate_origin.position.x = absf(plate_origin.position.x) * facing_dir


func reset_to_origin() -> void:
	# Cada tentativa da arena comeca identica: boss inteiro, sequencia
	# zerada, sem telegraph nem projeteis. So apos a arena ter ativado;
	# morte no corredor nao mexe no boss, e boss derrotado nao volta.
	if not _activated or state == State.DEFEATED:
		return
	hp = max_hp
	global_position = _origin_position
	velocity = Vector2.ZERO
	state = State.IDLE
	# Desfaz a Fúria (fase 2 do Ryan): volta a fase 1 com os valores-base,
	# sem tint vermelho, e avisa o HUD antes do HP para o nome/barra
	# ja voltarem ao normal. _activated=false: reativa ao aproximar
	# (activation_range da cena), tentativa identica a primeira.
	_phase = 1
	_activated = false
	telegraph_duration = _base_telegraph_duration
	recover_duration = _base_recover_duration
	charge_speed = _base_charge_speed
	plate_count = _base_plate_count
	if sprite != null:
		sprite.modulate = Color.WHITE
	var gm := get_node_or_null("/root/GameManager")
	if gm and gm.has_method("notify_boss_phase"):
		gm.notify_boss_phase(1)
	_next_attack_index = 0
	_pending_attack = AttackType.CHARGE
	_state_timer = 0.0
	_charge_elapsed = 0.0
	_plates_thrown = 0
	_plate_burst_timer = 0.0
	_shockwave_emitted = false
	_set_dash_dust(false)
	if telegraph_label:
		telegraph_label.visible = false
	var tree := get_tree()
	if tree != null:
		tree.call_group("enemy_projectiles", "queue_free")
	_notify_boss_hp()
