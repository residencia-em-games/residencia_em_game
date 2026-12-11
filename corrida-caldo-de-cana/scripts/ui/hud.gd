extends CanvasLayer

const CUP_FULL_MODULATE := Color.WHITE
const CUP_EMPTY_MODULATE := Color(0.24, 0.25, 0.28, 0.45)
const POWERUP_MAX_DURATION := 8.0
const HUD_ANIM_FPS := 4.0
const HUD_ANIM_FRAMES := 4
const OPTIONS_PANEL_SCENE := "res://scenes/ui/options_panel.tscn"

var _level_title: String = ""
var _anim_timer: float = 0.0
var _anim_frame: int = 0
var _options_instance: Node = null

@onready var _cups_container: HBoxContainer = $Root/TopBar/HBox/LeftPanel/LeftBox/CupsContainer
@onready var _powerup_box: Control = $Root/TopBar/HBox/PowerupBox
@onready var _powerup_icon: TextureRect = $Root/TopBar/HBox/PowerupBox/PowerupRow/PowerupIcon
@onready var _powerup_label: Label = $Root/TopBar/HBox/PowerupBox/PowerupRow/PowerupInfo/PowerupLabel
@onready var _powerup_bar: ProgressBar = $Root/TopBar/HBox/PowerupBox/PowerupRow/PowerupInfo/PowerupBar
@onready var _level_label: Label = $Root/TopBar/HBox/LevelBanner/LevelLabel
@onready var _score_label: Label = $Root/TopBar/HBox/ScorePanel/ScoreBox/ScoreLabel
@onready var _boss_container: Control = $Root/BossContainer
@onready var _boss_label: Label = $Root/BossContainer/BossBox/BossLabel
@onready var _boss_bar: ProgressBar = $Root/BossContainer/BossBox/BossBar
@onready var _pause_overlay: ColorRect = $Root/PauseOverlay
@onready var _pause_center: CenterContainer = $Root/PauseOverlay/CenterContainer
@onready var _btn_continuar: Button = $Root/PauseOverlay/CenterContainer/PauseCard/PanelContainer/MarginContainer/VBoxContainer/BtnContinuar
@onready var _btn_reiniciar: Button = $Root/PauseOverlay/CenterContainer/PauseCard/PanelContainer/MarginContainer/VBoxContainer/BtnReiniciar
@onready var _btn_opcoes: Button = $Root/PauseOverlay/CenterContainer/PauseCard/PanelContainer/MarginContainer/VBoxContainer/BtnOpcoes
@onready var _btn_menu: Button = $Root/PauseOverlay/CenterContainer/PauseCard/PanelContainer/MarginContainer/VBoxContainer/BtnMenu


func _ready() -> void:
	_boss_container.visible = false
	_pause_overlay.visible = false

	_btn_continuar.pressed.connect(_on_continuar_pressed)
	_btn_reiniciar.pressed.connect(_on_reiniciar_pressed)
	_btn_opcoes.pressed.connect(_on_opcoes_pressed)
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


func _process(delta: float) -> void:
	if get_tree().paused:
		return
	_anim_timer += delta
	var frame_dur: float = 1.0 / HUD_ANIM_FPS
	if _anim_timer < frame_dur:
		return
	while _anim_timer >= frame_dur:
		_anim_timer -= frame_dur
		_anim_frame = (_anim_frame + 1) % HUD_ANIM_FRAMES
	_apply_hud_anim_frame(_anim_frame)


func _apply_hud_anim_frame(frame_idx: int) -> void:
	var rx: float = float(frame_idx) * 32.0
	for child in _cups_container.get_children():
		var cup := child as TextureRect
		if cup != null and cup.texture is AtlasTexture:
			var atlas := cup.texture as AtlasTexture
			atlas.region = Rect2(rx, 0.0, 32.0, 32.0)
	if _powerup_icon != null and _powerup_icon.texture is AtlasTexture:
		(_powerup_icon.texture as AtlasTexture).region = Rect2(rx, 0.0, 32.0, 32.0)


func _exit_tree() -> void:
	if get_tree().paused:
		get_tree().paused = false


func _unhandled_input(event: InputEvent) -> void:
	if _options_instance != null and is_instance_valid(_options_instance):
		return
	if event.is_action_pressed("pause"):
		_toggle_pause()
		get_viewport().set_input_as_handled()


func _toggle_pause() -> void:
	var next_paused: bool = not get_tree().paused
	get_tree().paused = next_paused
	_pause_overlay.visible = next_paused
	_pause_center.visible = true
	if next_paused:
		_btn_continuar.grab_focus()


func _on_continuar_pressed() -> void:
	get_tree().paused = false
	_pause_overlay.visible = false


func _on_reiniciar_pressed() -> void:
	get_tree().paused = false
	_pause_overlay.visible = false
	get_tree().reload_current_scene()


func _on_opcoes_pressed() -> void:
	if _options_instance != null and is_instance_valid(_options_instance):
		return
	if not ResourceLoader.exists(OPTIONS_PANEL_SCENE):
		return
	var packed: PackedScene = load(OPTIONS_PANEL_SCENE) as PackedScene
	if packed == null:
		return
	_options_instance = packed.instantiate()
	if _options_instance == null:
		return
	_pause_center.visible = false
	_pause_overlay.add_child(_options_instance)
	if _options_instance.has_signal("closed"):
		_options_instance.connect("closed", _on_options_closed)


func _on_options_closed() -> void:
	if _options_instance != null and is_instance_valid(_options_instance):
		_options_instance.queue_free()
	_options_instance = null
	_pause_center.visible = true
	_btn_opcoes.grab_focus()


func _on_menu_pressed() -> void:
	get_tree().paused = false
	if GameManager.has_method("go_to_main_menu"):
		GameManager.go_to_main_menu()
	else:
		get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")


func _on_health_changed(new_hp: int, max_hp: int) -> void:
	var cups: Array[Node] = _cups_container.get_children()
	for i in range(cups.size()):
		var cup := cups[i] as CanvasItem
		if cup == null:
			continue
		cup.visible = i < max_hp
		cup.modulate = CUP_FULL_MODULATE if i < new_hp else CUP_EMPTY_MODULATE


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
