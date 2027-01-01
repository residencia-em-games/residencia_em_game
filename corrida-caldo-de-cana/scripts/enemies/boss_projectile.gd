extends Area2D

const SHEET_PLATE_PATH: String = "res://assets/sprites/sheets/prato_sheet.png"
const SHEET_SHOCKWAVE_PATH: String = "res://assets/sprites/sheets/onda_chefao_sheet.png"
const PLATE_FPS: float = 4.0
const PLATE_FRAMES: int = 4
const SHOCKWAVE_FPS: float = 5.0
const SHOCKWAVE_FRAMES: int = 5

@export_enum("plate", "shockwave") var mode: String = "plate"
@export var damage: int = 1
@export var plate_gravity: float = 220.0
@export var spin_speed: float = 14.0
@export var max_distance: float = 1400.0
@export var max_lifetime: float = 4.0

var velocity: Vector2 = Vector2(400.0, 0.0)
var _traveled: float = 0.0
var _age: float = 0.0
var _anim_timer: float = 0.0

@onready var plate_visual: ColorRect = $PlateVisual
@onready var shockwave_visual: ColorRect = $ShockwaveVisual
@onready var plate_sprite: Sprite2D = $PlateSprite
@onready var shockwave_sprite: Sprite2D = $ShockwaveSprite
@onready var collision_shape: CollisionShape2D = $CollisionShape2D


func _ready() -> void:
	add_to_group("enemy_projectiles")
	if collision_shape and collision_shape.shape:
		collision_shape.shape = collision_shape.shape.duplicate()
	body_entered.connect(_on_body_entered)
	_apply_mode_visuals()


func setup(p_mode: String, p_velocity: Vector2, p_damage: int = 1) -> void:
	mode = p_mode
	velocity = p_velocity
	damage = p_damage
	if is_node_ready():
		_apply_mode_visuals()


func _physics_process(delta: float) -> void:
	_age += delta
	if _age >= max_lifetime:
		queue_free()
		return

	if mode == "plate":
		velocity.y += plate_gravity * delta
		if plate_sprite and plate_sprite.visible:
			plate_sprite.rotation += spin_speed * delta
			_anim_timer += delta
			var p_dur: float = 1.0 / PLATE_FPS
			while _anim_timer >= p_dur:
				_anim_timer -= p_dur
				plate_sprite.frame = (plate_sprite.frame + 1) % PLATE_FRAMES
		elif plate_visual:
			plate_visual.rotation += spin_speed * delta
	else:
		if shockwave_sprite and shockwave_sprite.visible:
			shockwave_sprite.flip_h = velocity.x > 0.0
			_anim_timer += delta
			var s_dur: float = 1.0 / SHOCKWAVE_FPS
			while _anim_timer >= s_dur:
				_anim_timer -= s_dur
				shockwave_sprite.frame = (shockwave_sprite.frame + 1) % SHOCKWAVE_FRAMES

	var step := velocity * delta
	position += step
	_traveled += step.length()
	if _traveled >= max_distance:
		queue_free()


func _apply_mode_visuals() -> void:
	_anim_timer = 0.0
	var shape := collision_shape.shape as RectangleShape2D if collision_shape else null
	if mode == "shockwave":
		if plate_visual:
			plate_visual.visible = false
		if plate_sprite:
			plate_sprite.visible = false
		var sw_loaded: bool = false
		if shockwave_sprite and ResourceLoader.exists(SHEET_SHOCKWAVE_PATH):
			var sw_tex: Texture2D = load(SHEET_SHOCKWAVE_PATH) as Texture2D
			if sw_tex != null:
				shockwave_sprite.texture = sw_tex
				shockwave_sprite.hframes = SHOCKWAVE_FRAMES
				shockwave_sprite.vframes = 1
				shockwave_sprite.frame = 0
				shockwave_sprite.flip_h = velocity.x > 0.0
				shockwave_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
				shockwave_sprite.visible = true
				sw_loaded = true
		if shockwave_visual:
			shockwave_visual.visible = not sw_loaded
		if shape:
			shape.size = Vector2(40.0, 22.0)
	else:
		if shockwave_visual:
			shockwave_visual.visible = false
		if shockwave_sprite:
			shockwave_sprite.visible = false
		var pl_loaded: bool = false
		if plate_sprite and ResourceLoader.exists(SHEET_PLATE_PATH):
			var pl_tex: Texture2D = load(SHEET_PLATE_PATH) as Texture2D
			if pl_tex != null:
				plate_sprite.texture = pl_tex
				plate_sprite.hframes = PLATE_FRAMES
				plate_sprite.vframes = 1
				plate_sprite.frame = 0
				plate_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
				plate_sprite.visible = true
				pl_loaded = true
		if plate_visual:
			plate_visual.visible = not pl_loaded
		if shape:
			shape.size = Vector2(26.0, 12.0)


func _on_body_entered(body: Node2D) -> void:
	if not is_instance_valid(body):
		return

	if body.has_method("take_damage") and not body.is_in_group("inimigos"):
		var dir := signf(velocity.x)
		if dir == 0.0:
			dir = signf(body.global_position.x - global_position.x)
		body.take_damage(damage, dir)
		if mode == "plate":
			_play_plate_break()
		queue_free()
		return

	# Shockwaves hug the ground and must not be blocked by the floor (World layer 1)
	if mode == "plate" and not body.is_in_group("inimigos"):
		_play_plate_break()
		queue_free()


func _play_plate_break() -> void:
	var am := get_node_or_null("/root/AudioManager")
	if am != null and am.has_method("play_sfx"):
		am.play_sfx(&"plate_break")
