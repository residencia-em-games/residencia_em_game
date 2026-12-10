extends Area2D

const SPRITE_PATH: String = "res://assets/sprites/pastel.png"

@export var speed: float = 550.0
@export var max_distance: float = 600.0
@export var damage: int = 1
@export var spin_speed: float = 12.0

var direction: Vector2 = Vector2.RIGHT
var _distance_traveled: float = 0.0
var _has_hit: bool = false

@onready var _visuals: Node2D = $Visuals
@onready var _fallback_rect: ColorRect = $Visuals/FallbackRect
@onready var _sprite: Sprite2D = $Visuals/Sprite2D


func _ready() -> void:
	if direction.length_squared() > 0.0:
		direction = direction.normalized()
	else:
		direction = Vector2.RIGHT

	if ResourceLoader.exists(SPRITE_PATH):
		var tex: Texture2D = ResourceLoader.load(SPRITE_PATH) as Texture2D
		if tex != null:
			_sprite.texture = tex
			_sprite.visible = true
			_fallback_rect.visible = false

	body_entered.connect(_on_body_entered)
	area_entered.connect(_on_area_entered)


func setup(dir: Vector2) -> void:
	if dir.length_squared() > 0.0:
		direction = dir.normalized()
	else:
		direction = Vector2.RIGHT


func _physics_process(delta: float) -> void:
	if _has_hit:
		return

	var step: Vector2 = direction * speed * delta
	global_position += step
	_distance_traveled += step.length()
	_visuals.rotation += spin_speed * delta

	if _distance_traveled >= max_distance:
		queue_free()


func _on_body_entered(body: Node2D) -> void:
	if _has_hit:
		return

	if body.is_in_group("inimigos"):
		_has_hit = true
		if body.has_method("take_damage"):
			body.take_damage(damage)
		queue_free()
		return

	if _is_one_way_platform(body):
		return

	_has_hit = true
	queue_free()


func _on_area_entered(area: Area2D) -> void:
	if _has_hit:
		return

	var target: Node = null
	if area.is_in_group("inimigos") and area.has_method("take_damage"):
		target = area
	elif area.get_parent() != null and area.get_parent().is_in_group("inimigos") and area.get_parent().has_method("take_damage"):
		target = area.get_parent()

	if target != null:
		_has_hit = true
		target.take_damage(damage)
		queue_free()


func _is_one_way_platform(body: Node) -> bool:
	if not (body is StaticBody2D):
		return false
	for child in body.get_children():
		if child is CollisionShape2D and child.one_way_collision:
			return true
	return false
