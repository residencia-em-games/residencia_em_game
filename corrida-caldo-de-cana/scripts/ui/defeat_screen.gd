extends Control

const SheetAnim := preload("res://scripts/utils/sheet_anim.gd")

var _t_tiozao: float = 0.0
var _t_comum: float = 0.0
var _t_crianca: float = 0.0
var _t_motoboy: float = 0.0
var _t_critico: float = 0.0

@onready var _score_label: Label = $TopMargin/DefeatCard/CardBody/VBox/ScorePanel/ScoreLabel
@onready var _btn_tentar: Button = $TopMargin/DefeatCard/CardBody/VBox/ButtonsBox/BtnTentarNovamente
@onready var _btn_menu: Button = $TopMargin/DefeatCard/CardBody/VBox/ButtonsBox/BtnMenu
@onready var _calcada: Sprite2D = $BackdropProps/CalcadaStrip
@onready var _asfalto: Sprite2D = $BackdropProps/AsfaltoStrip
@onready var _tiozao: Sprite2D = $BackdropProps/Tiozao
@onready var _comum: Sprite2D = $BackdropProps/InimigoComum
@onready var _crianca: Sprite2D = $BackdropProps/Crianca
@onready var _motoboy: Sprite2D = $BackdropProps/Motoboy
@onready var _critico: Sprite2D = $BackdropProps/Critico


func _ready() -> void:
	get_tree().paused = false
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if _calcada != null:
		_calcada.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	if _asfalto != null:
		_asfalto.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED

	for spr in [_tiozao, _comum, _crianca, _motoboy, _critico]:
		if spr != null:
			spr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	var final_score: int = GameManager.score if "score" in GameManager else 0
	_score_label.text = "Pontuação Final: %d" % final_score

	_btn_tentar.pressed.connect(_on_tentar_pressed)
	_btn_menu.pressed.connect(_on_menu_pressed)
	_btn_tentar.grab_focus()


func _process(delta: float) -> void:
	_t_tiozao = SheetAnim.step_animation(_tiozao, _t_tiozao, delta, 4.0, true, 0)
	_t_comum = SheetAnim.step_animation(_comum, _t_comum, delta, 4.0, true, 0)
	_t_crianca = SheetAnim.step_animation(_crianca, _t_crianca, delta, 4.0, true, 0)
	_t_motoboy = SheetAnim.step_animation(_motoboy, _t_motoboy, delta, 4.0, true, 0)
	_t_critico = SheetAnim.step_animation(_critico, _t_critico, delta, 4.0, true, 0)


func _on_tentar_pressed() -> void:
	GameManager.restart_game()


func _on_menu_pressed() -> void:
	if GameManager.has_method("go_to_main_menu"):
		GameManager.go_to_main_menu()
	else:
		get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")
