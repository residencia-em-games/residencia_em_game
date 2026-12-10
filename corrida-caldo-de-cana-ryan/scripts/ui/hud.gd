extends CanvasLayer

const CUP_FULL_COLOR := Color(0.45, 0.91, 0.23, 1.0)
const CUP_EMPTY_COLOR := Color(0.18, 0.22, 0.18, 0.7)
const POWERUP_MAX_DURATION := 8.0

var _level_title: String = ""

@onready var _cups_container: HBoxContainer = $Root/TopBar/HBox/LeftBox/CupsContainer
@onready var _powerup_box: HBoxContainer = $Root/TopBar/HBox/LeftBox/PowerupBox
@onready var _powerup_label: Label = $Root/TopBar/HBox/LeftBox/PowerupBox/PowerupLabel
@onready var _powerup_bar: ProgressBar = $Root/TopBar/HBox/LeftBox/PowerupBox/PowerupBar
@onready var _level_label: Label = $Root/TopBar/HBox/LevelLabel
@onready var _score_label: Label = $Root/TopBar/HBox/ScoreLabel
@onready var _boss_container: VBoxContainer = $Root/BossContainer
@onready var _boss_label: Label = $Root/BossContainer/BossLabel
@onready var _boss_bar: ProgressBar = $Root/BossContainer/BossBar
@onready var _pause_overlay: ColorRect = $Root/PauseOverlay
@onready var _btn_continuar: Button = $Root/PauseOverlay/CenterContainer/PanelContainer/MarginContainer/VBoxContainer/BtnContinuar
@onready var _btn_menu: Button = $Root/PauseOverlay/CenterContainer/PanelContainer/MarginContainer/VBoxContainer/BtnMenu


func _ready() -> void:
	_boss_container.visible = false
	_pause_overlay.visible = false

	_btn_continuar.pressed.connect(_on_continuar_pressed)
	_btn_menu.pressed.connect(_on_menu_pressed)

	GameManager.health_changed.connect(_on_health_changed)
	GameManager.score_changed.connect(_on_score_changed)
	GameManager.powerup_changed.connect(_on_powerup_changed)
	GameManager.level_started.connect(_on_level_started)
	GameManager.boss_hp_changed.connect(_on_boss_hp_changed)
	GameManager.boss_defeated.connect(_on_boss_defeated)

	var init_hp: int = GameManager.hp if "hp" in GameManager else 5
	var init_max_hp: int = GameManager.max_hp if "max_hp" in GameManager else 5
	_on_health_changed(init_hp, init_max_hp)

	var init_score: int = GameManager.score if "score" in GameManager else 0
	_on_score_changed(init_score)

	var p_timer: float = GameManager.powerup_timer if "powerup_timer" in GameManager else 0.0
	_on_powerup_changed(p_timer > 0.0, p_timer)

	if GameManager.has_method("get_current_level_info"):
		var info: Dictionary = GameManager.get_current_level_info()
		_on_level_started(int(info.get("index", 0)), String(info.get("title", "")), String(info.get("clock_label", "")))


func _exit_tree() -> void:
	if get_tree().paused:
		get_tree().paused = false


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		_toggle_pause()
		get_viewport().set_input_as_handled()


func _toggle_pause() -> void:
	var next_paused: bool = not get_tree().paused
	get_tree().paused = next_paused
	_pause_overlay.visible = next_paused
	if next_paused:
		_btn_continuar.grab_focus()


func _on_continuar_pressed() -> void:
	get_tree().paused = false
	_pause_overlay.visible = false


func _on_menu_pressed() -> void:
	get_tree().paused = false
	if GameManager.has_method("go_to_main_menu"):
		GameManager.go_to_main_menu()
	else:
		get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")


func _on_health_changed(new_hp: int, max_hp: int) -> void:
	var cups: Array[Node] = _cups_container.get_children()
	for i in range(cups.size()):
		var cup := cups[i] as ColorRect
		if cup == null:
			continue
		cup.visible = i < max_hp
		cup.color = CUP_FULL_COLOR if i < new_hp else CUP_EMPTY_COLOR


func _on_score_changed(new_score: int) -> void:
	_score_label.text = "Pontos: %d" % new_score


func _on_powerup_changed(active: bool, remaining_time: float) -> void:
	_powerup_box.visible = active and remaining_time > 0.0
	if _powerup_box.visible:
		_powerup_bar.max_value = maxf(POWERUP_MAX_DURATION, remaining_time)
		_powerup_bar.value = remaining_time
		_powerup_label.text = "Bandeja Extra: %.1fs" % remaining_time


func _on_level_started(_level_index: int, title: String, clock_label: String) -> void:
	_level_title = title
	if clock_label != "" and title != "":
		_level_label.text = "%s — %s" % [clock_label, title]
	elif title != "":
		_level_label.text = title
	else:
		_level_label.text = clock_label


func _on_boss_hp_changed(hp: int, max_hp: int) -> void:
	_boss_container.visible = hp > 0
	_boss_bar.max_value = maxf(1, max_hp)
	_boss_bar.value = clampi(hp, 0, max_hp)
	_boss_label.text = "CRÍTICO GASTRONÔMICO (%d / %d)" % [maxi(hp, 0), max_hp]


func _on_boss_defeated() -> void:
	_boss_container.visible = false

func _process(_delta: float) -> void:
	if _level_title != "":
		_level_label.text = "%s — %s" % [GameManager.get_clock_text(), _level_title]
