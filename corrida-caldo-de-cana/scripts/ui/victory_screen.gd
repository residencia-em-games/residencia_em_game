extends Control

const SheetAnim := preload("res://scripts/utils/sheet_anim.gd")

var _anim_timer_ze: float = 0.0
var _anim_timer_caldo: float = 0.0

@onready var _score_label: Label = $TopMargin/VictoryCard/CardBody/VBox/ScorePanel/ScoreRow/ScoreLabel
@onready var _btn_jogar_novamente: Button = $TopMargin/VictoryCard/CardBody/VBox/ButtonsBox/BtnJogarNovamente
@onready var _btn_menu: Button = $TopMargin/VictoryCard/CardBody/VBox/ButtonsBox/BtnMenu
@onready var _calcada: Sprite2D = $BackdropProps/CalcadaStrip
@onready var _asfalto: Sprite2D = $BackdropProps/AsfaltoStrip
@onready var _seu_ze: Sprite2D = $BackdropProps/SeuZe
@onready var _caldo_cana: Sprite2D = $BackdropProps/CaldoCana


func _ready() -> void:
	get_tree().paused = false
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if _calcada != null:
		_calcada.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	if _asfalto != null:
		_asfalto.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	if _seu_ze != null:
		_seu_ze.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if _caldo_cana != null:
		_caldo_cana.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	var final_score: int = GameManager.score if "score" in GameManager else 0
	_score_label.text = "Pontuação Final: %d" % final_score

	_btn_jogar_novamente.pressed.connect(_on_jogar_novamente_pressed)
	_btn_menu.pressed.connect(_on_menu_pressed)
	_btn_jogar_novamente.grab_focus()


func _process(delta: float) -> void:
	_anim_timer_ze = SheetAnim.step_animation(_seu_ze, _anim_timer_ze, delta, 4.0, true, 0)
	_anim_timer_caldo = SheetAnim.step_animation(_caldo_cana, _anim_timer_caldo, delta, 4.0, true, 0)


func _on_jogar_novamente_pressed() -> void:
	GameManager.restart_game()


func _on_menu_pressed() -> void:
	if GameManager.has_method("go_to_main_menu"):
		GameManager.go_to_main_menu()
	else:
		get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")
