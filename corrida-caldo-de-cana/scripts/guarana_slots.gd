extends HBoxContainer

const SHEET_GUARANA_PATH: String = "res://assets/sprites/sheets/guarana_sheet.png"


func _ready() -> void:
	_setup_icons()
	GameManager.grenades_changed.connect(_atualizar)
	_atualizar(GameManager.grenades)


func _setup_icons() -> void:
	var atlas: AtlasTexture = null
	if ResourceLoader.exists(SHEET_GUARANA_PATH):
		var tex: Texture2D = load(SHEET_GUARANA_PATH) as Texture2D
		if tex != null:
			atlas = AtlasTexture.new()
			atlas.atlas = tex
			atlas.region = Rect2(0, 0, 32, 32)
	for slot in get_children():
		var fill := slot.get_node_or_null("Fill") as TextureRect
		if fill == null:
			continue
		fill.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		if fill.texture == null and atlas != null:
			fill.texture = atlas


func _atualizar(qtd: int) -> void:
	var slots: Array = get_children()
	for i in slots.size():
		var fill := slots[i].get_node_or_null("Fill") as CanvasItem
		if fill == null:
			continue
		fill.visible = true
		fill.modulate = Color.WHITE if i < qtd else Color(0.35, 0.36, 0.4, 0.48)
