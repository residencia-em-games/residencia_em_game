extends Label

func _ready() -> void:
	visible = false

func _process(_delta: float) -> void:
	var t: float = GameManager.turbo_timer
	visible = t > 0.0
	if visible:
		text = "TURBO: %d s" % ceili(t)
