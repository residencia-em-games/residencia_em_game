extends Area2D

@export_enum("plate", "shockwave") var mode: String = "plate"
@export var damage: int = 1
@export var plate_gravity: float = 220.0
@export var spin_speed: float = 14.0
@export var max_distance: float = 1400.0
@export var max_lifetime: float = 4.0

var velocity: Vector2 = Vector2(400.0, 0.0)
var _traveled: float = 0.0
var _age: float = 0.0

@onready var plate_visual: ColorRect = $PlateVisual
@onready var shockwave_visual: ColorRect = $ShockwaveVisual
@onready var collision_shape: CollisionShape2D = $CollisionShape2D


func _ready() -> void:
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
		if plate_visual:
			plate_visual.rotation += spin_speed * delta

	var step := velocity * delta
	position += step
	_traveled += step.length()
	if _traveled >= max_distance:
		queue_free()


func _apply_mode_visuals() -> void:
	var shape := collision_shape.shape as RectangleShape2D if collision_shape else null
	if mode == "shockwave":
		if plate_visual:
			plate_visual.visible = false
		if shockwave_visual:
			shockwave_visual.visible = true
		if shape:
			shape.size = Vector2(40.0, 22.0)
	else:
		if plate_visual:
			plate_visual.visible = true
		if shockwave_visual:
			shockwave_visual.visible = false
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
