extends Area2D
## Prompt contextual do tutorial embutido (design de niveis, Trilha 3).
## Introducao segura da mecanica: aparece quando o jogador entra na area,
## some apos ele executar a acao o numero de vezes pedido. Nunca bloqueia.

@export var prompt_text: String = "J / clique — arremessar pastel"
@export var action_names: PackedStringArray = PackedStringArray(["shoot"])
@export var required_uses: int = 1
@export var require_aim_up: bool = false
@export var require_grenade: bool = false

var _uses: int = 0
var _inside: bool = false
var _done: bool = false
var _fade_tween: Tween = null

@onready var _label: Label = $Label


func _ready() -> void:
	_label.text = prompt_text
	_label.modulate.a = 0.0
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node2D) -> void:
	if _done or not body.is_in_group("player"):
		return
	_inside = true
	_fade_to(1.0)


func _on_body_exited(body: Node2D) -> void:
	if not body.is_in_group("player"):
		return
	_inside = false
	if not _done:
		_fade_to(0.0)


func _input(event: InputEvent) -> void:
	if _done or not _inside:
		return
	for action_name in action_names:
		if event.is_action_pressed(action_name):
			if _counts_as_use():
				_uses += 1
				if _uses >= required_uses:
					_done = true
					_fade_to(0.0, true)
			return


func _counts_as_use() -> bool:
	if require_aim_up and not Input.is_action_pressed("aim_up"):
		return false
	if require_grenade:
		var gm := get_node_or_null("/root/GameManager")
		if gm == null or int(gm.get("grenades")) <= 0:
			return false
	return true


func _fade_to(alpha: float, free_after: bool = false) -> void:
	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_fade_tween = create_tween()
	_fade_tween.tween_property(_label, "modulate:a", alpha, 0.25)
	if free_after:
		_fade_tween.tween_callback(queue_free)
