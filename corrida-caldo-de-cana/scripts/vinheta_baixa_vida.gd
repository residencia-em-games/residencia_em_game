extends ColorRect

var tempo: float = 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	color = Color(1, 0, 0, 0)
	GameManager.health_changed.connect(_on_health_changed)
	_on_health_changed(GameManager.hp, GameManager.max_hp)


func _on_health_changed(new_hp: int, _max_hp: int) -> void:
	visible = new_hp == 1
	tempo = 0.0


func _process(delta: float) -> void:
	if not visible:
		return
	tempo += delta
	var sm: Node = get_node_or_null("/root/SettingsManager")
	var reduced: bool = sm != null and bool(sm.get("low_hp_fx_reduced"))
	if reduced:
		color.a = 0.06 + 0.05 * sin(tempo * 6.0)
	else:
		color.a = 0.15 + 0.15 * sin(tempo * 6.0)
