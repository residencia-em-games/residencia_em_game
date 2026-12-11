extends Area2D
## Guarana arremessado: voa em arco e explode ao tocar o chao ou um inimigo.
## A explosao da dano em area nos inimigos (nunca no jogador).

const SHEET_FLY_PATH: String = "res://assets/sprites/sheets/guarana_sheet.png"
const SHEET_EXPLODE_PATH: String = "res://assets/sprites/sheets/explosao_guarana_sheet.png"
const FLY_FPS: float = 4.0
const FLY_FRAMES: int = 4
const EXPLODE_FPS: float = 10.0
const EXPLODE_FRAMES: int = 7

@export var gravidade: float = 900.0
@export var explosion_radius: float = 130.0
@export var explosion_damage: int = 2
@export var fuse_time: float = 2.0
@export var gas_time: float = 0.7

var velocity: Vector2 = Vector2.ZERO
var _exploded: bool = false
var _life: float = 0.0
var _gas_elapsed: float = 0.0
var _fly_anim_timer: float = 0.0

@onready var _visuals: Node2D = $Visuals
@onready var _fallback_rect: ColorRect = $Visuals/FallbackRect
@onready var _fly_sprite: Sprite2D = $Visuals/Sprite2D
@onready var _explosion_sprite: Sprite2D = $ExplosionSprite


func _ready() -> void:
	body_entered.connect(_on_body_entered)
	if ResourceLoader.exists(SHEET_FLY_PATH):
		var fly_tex: Texture2D = load(SHEET_FLY_PATH) as Texture2D
		if fly_tex != null:
			_fly_sprite.texture = fly_tex
			_fly_sprite.hframes = FLY_FRAMES
			_fly_sprite.vframes = 1
			_fly_sprite.frame = 0
			_fly_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			_fly_sprite.visible = true
			_fallback_rect.visible = false
	if ResourceLoader.exists(SHEET_EXPLODE_PATH):
		var exp_tex: Texture2D = load(SHEET_EXPLODE_PATH) as Texture2D
		if exp_tex != null:
			_explosion_sprite.texture = exp_tex
			_explosion_sprite.hframes = EXPLODE_FRAMES
			_explosion_sprite.vframes = 1
			_explosion_sprite.frame = 0
			_explosion_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_explosion_sprite.visible = false


func setup(start_velocity: Vector2) -> void:
	velocity = start_velocity


func _physics_process(delta: float) -> void:
	if _exploded:
		_gas_elapsed += delta
		var frame_idx: int = int(_gas_elapsed * EXPLODE_FPS)
		if frame_idx >= EXPLODE_FRAMES:
			queue_free()
			return
		if _explosion_sprite.visible:
			_explosion_sprite.frame = frame_idx
		return

	velocity.y += gravidade * delta
	global_position += velocity * delta
	_visuals.rotation += 10.0 * delta

	if _fly_sprite.visible:
		_fly_anim_timer += delta
		var frame_dur: float = 1.0 / FLY_FPS
		while _fly_anim_timer >= frame_dur:
			_fly_anim_timer -= frame_dur
			_fly_sprite.frame = (_fly_sprite.frame + 1) % FLY_FRAMES

	_life += delta
	if _life >= fuse_time:
		_explode()


func _on_body_entered(body: Node2D) -> void:
	if _exploded:
		return
	if body is StaticBody2D and _is_one_way_platform(body):
		return
	_explode()


func _explode() -> void:
	_exploded = true
	_gas_elapsed = 0.0
	_visuals.visible = false
	if _explosion_sprite.texture != null:
		_explosion_sprite.frame = 0
		_explosion_sprite.visible = true
	set_deferred("monitoring", false)

	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method("play_sfx"):
		am.play_sfx(&"guarana_explode")

	for enemy in get_tree().get_nodes_in_group("inimigos"):
		if not is_instance_valid(enemy):
			continue
		if enemy is Node2D and enemy.has_method("take_damage"):
			if enemy.global_position.distance_to(global_position) <= explosion_radius:
				enemy.take_damage(explosion_damage)


func _is_one_way_platform(body: Node) -> bool:
	for child in body.get_children():
		if child is CollisionShape2D and child.one_way_collision:
			return true
	return false
