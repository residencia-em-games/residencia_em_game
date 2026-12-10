extends Area2D
## Guarana arremessado: voa em arco e explode ao tocar o chao ou um inimigo.
## A explosao da dano em area nos inimigos (nunca no jogador).

@export var gravidade: float = 900.0
@export var explosion_radius: float = 130.0
@export var explosion_damage: int = 2
@export var fuse_time: float = 2.0
@export var gas_time: float = 0.6

var velocity: Vector2 = Vector2.ZERO
var _exploded: bool = false
var _life: float = 0.0
var _gas_elapsed: float = 0.0

@onready var _visuals: Node2D = $Visuals


func _ready() -> void:
	body_entered.connect(_on_body_entered)


func setup(start_velocity: Vector2) -> void:
	velocity = start_velocity


func _physics_process(delta: float) -> void:
	if _exploded:
		_gas_elapsed += delta
		queue_redraw()
		if _gas_elapsed >= gas_time:
			queue_free()
		return

	velocity.y += gravidade * delta
	global_position += velocity * delta
	_visuals.rotation += 10.0 * delta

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
	_visuals.visible = false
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


# desenha a nuvem verde que cresce e some
func _draw() -> void:
	if not _exploded:
		return
	var t: float = clampf(_gas_elapsed / gas_time, 0.0, 1.0)
	var radius: float = explosion_radius * (0.4 + 0.6 * t)
	var alpha: float = 0.55 * (1.0 - t)
	draw_circle(Vector2.ZERO, radius, Color(0.55, 1.0, 0.4, alpha))


func _is_one_way_platform(body: Node) -> bool:
	for child in body.get_children():
		if child is CollisionShape2D and child.one_way_collision:
			return true
	return false
