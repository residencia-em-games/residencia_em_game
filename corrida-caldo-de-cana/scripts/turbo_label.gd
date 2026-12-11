extends HBoxContainer

@onready var _bar: ProgressBar = $TurboBar
@onready var _label: Label = $TurboLabel


func _ready() -> void:
	visible = false


func _process(_delta: float) -> void:
	var t: float = GameManager.turbo_timer
	visible = t > 0.0
	if visible:
		if _bar != null:
			_bar.max_value = GameManager.TURBO_DURATION
			_bar.value = t
		if _label != null:
			_label.text = "TURBO: %ds" % ceili(t)
