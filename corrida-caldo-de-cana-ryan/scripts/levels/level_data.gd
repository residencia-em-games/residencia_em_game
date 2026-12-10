extends RefCounted
class_name LevelData

const SOURCE_ASFALTO := 0
const SOURCE_CALCADA := 1
const SOURCE_PAREDE := 2

const LAYOUTS: Dictionary = {
	"fase_01": [
		{"rect": Rect2i(-1, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(86, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(0, 10, 57, 1), "source": SOURCE_CALCADA},
		{"rect": Rect2i(0, 11, 57, 1), "source": SOURCE_ASFALTO},
		{"rect": Rect2i(18, 9, 4, 1), "source": SOURCE_CALCADA},
		{"rect": Rect2i(50, 9, 6, 1), "source": SOURCE_CALCADA},
		{"rect": Rect2i(59, 10, 27, 1), "source": SOURCE_CALCADA},
		{"rect": Rect2i(59, 11, 27, 1), "source": SOURCE_ASFALTO},
	],
	"fase_02": [
		{"rect": Rect2i(-1, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(110, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(0, 10, 110, 1), "source": SOURCE_ASFALTO},
		{"rect": Rect2i(0, 11, 110, 1), "source": SOURCE_PAREDE},
	],
	"fase_03": [
		{"rect": Rect2i(-1, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(118, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(0, 10, 118, 1), "source": SOURCE_CALCADA},
		{"rect": Rect2i(0, 11, 118, 1), "source": SOURCE_ASFALTO},
	],
	"fase_04": [
		{"rect": Rect2i(-1, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(55, 0, 1, 12), "source": SOURCE_PAREDE},
		{"rect": Rect2i(0, 10, 55, 1), "source": SOURCE_CALCADA},
		{"rect": Rect2i(0, 11, 55, 1), "source": SOURCE_ASFALTO},
	],
}


static func get_segments(level_id: String) -> Array:
	return LAYOUTS.get(level_id, [])
