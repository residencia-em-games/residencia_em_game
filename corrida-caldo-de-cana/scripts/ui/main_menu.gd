extends Control

const OPTIONS_PANEL_SCENE := "res://scenes/ui/options_panel.tscn"
const IDLE_ANIM_FPS := 2.0

var _options_instance: Node = null
var _idle_timer: float = 0.0
var _idle_toggle: bool = false

@onready var _menu_stack: Control = $TopMargin/MenuStack
@onready var _btn_jogar: Button = $TopMargin/MenuStack/ButtonsBox/BtnJogar
@onready var _btn_opcoes: Button = $TopMargin/MenuStack/ButtonsBox/BtnOpcoes
@onready var _btn_sair: Button = $TopMargin/MenuStack/ButtonsBox/BtnSair
@onready var _calcada: Sprite2D = $BackdropProps/CalcadaStrip
@onready var _asfalto: Sprite2D = $BackdropProps/AsfaltoStrip
@onready var _seu_ze: Sprite2D = $BackdropProps/SeuZe


func _ready() -> void:
	get_tree().paused = false
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if _calcada != null:
		_calcada.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	if _asfalto != null:
		_asfalto.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	if _seu_ze != null:
		_seu_ze.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		_seu_ze.frame = 0

	_btn_jogar.pressed.connect(_on_jogar_pressed)
	_btn_opcoes.pressed.connect(_on_opcoes_pressed)
	_btn_sair.pressed.connect(_on_sair_pressed)
	if OS.has_feature("web"):
		_btn_sair.visible = false
	_btn_jogar.grab_focus()


func _process(delta: float) -> void:
	if _seu_ze == null or _seu_ze.hframes <= 2:
		return
	_idle_timer += delta
	var frame_dur: float = 1.0 / IDLE_ANIM_FPS
	if _idle_timer >= frame_dur:
		_idle_timer -= frame_dur
		_idle_toggle = not _idle_toggle
		_seu_ze.frame = 2 if _idle_toggle else 0


func _on_jogar_pressed() -> void:
	GameManager.start_game()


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
	_menu_stack.visible = false
	add_child(_options_instance)
	if _options_instance.has_signal("closed"):
		_options_instance.connect("closed", _on_options_closed)


func _on_options_closed() -> void:
	if _options_instance != null and is_instance_valid(_options_instance):
		_options_instance.queue_free()
	_options_instance = null
	_menu_stack.visible = true
	_btn_opcoes.grab_focus()


func _on_sair_pressed() -> void:
	get_tree().quit()
