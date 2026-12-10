extends HBoxContainer

func _ready() -> void:
	GameManager.grenades_changed.connect(_atualizar)
	_atualizar(GameManager.grenades)

func _atualizar(qtd: int) -> void:
	var slots: Array = get_children()
	for i in slots.size():
		slots[i].get_node("Fill").visible = i < qtd
