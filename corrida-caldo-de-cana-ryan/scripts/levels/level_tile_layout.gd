@tool
extends TileMapLayer

const LEVEL_DATA_SCRIPT := preload("res://scripts/levels/level_data.gd")
const TILESET_CIDADE := preload("res://resources/tileset_cidade.tres")
const ATLAS_COORDS := Vector2i(0, 0)

@export_enum("fase_01", "fase_02", "fase_03", "fase_04") var level_id: String = "fase_01":
	set(value):
		level_id = value
		if Engine.is_editor_hint() and is_inside_tree():
			populate_tiles(true)

@export var rebuild_in_editor: bool = false:
	set(value):
		if value and Engine.is_editor_hint() and is_inside_tree():
			populate_tiles(true)
		rebuild_in_editor = false


func _ready() -> void:
	if tile_set == null:
		tile_set = TILESET_CIDADE

	if get_used_cells().is_empty():
		populate_tiles(false)


func populate_tiles(force_clear: bool = false) -> void:
	if tile_set == null:
		tile_set = TILESET_CIDADE

	if force_clear:
		clear()

	var segments: Array = LEVEL_DATA_SCRIPT.get_segments(level_id)
	for entry in segments:
		var rect: Rect2i = entry["rect"]
		var source_id: int = int(entry["source"])
		for x in range(rect.position.x, rect.position.x + rect.size.x):
			for y in range(rect.position.y, rect.position.y + rect.size.y):
				set_cell(Vector2i(x, y), source_id, ATLAS_COORDS)
