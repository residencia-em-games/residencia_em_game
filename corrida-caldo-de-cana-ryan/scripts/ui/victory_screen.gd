extends Control

const PASTELARIA_SPRITE_PATH := "res://assets/sprites/pastelaria.png"

@onready var _score_label: Label = $CenterContainer/VBoxContainer/ScoreLabel
@onready var _moenda_fallback: Control = $CenterContainer/VBoxContainer/MoendaPanel/MoendaStage/MoendaFallback
@onready var _moenda_wheel: ColorRect = $CenterContainer/VBoxContainer/MoendaPanel/MoendaStage/MoendaFallback/MoendaWheel
@onready var _pastelaria_tex: TextureRect = $CenterContainer/VBoxContainer/MoendaPanel/MoendaStage/PastelariaTexture
@onready var _btn_jogar_novamente: Button = $CenterContainer/VBoxContainer/ButtonsBox/BtnJogarNovamente
@onready var _btn_menu: Button = $CenterContainer/VBoxContainer/ButtonsBox/BtnMenu


func _ready() -> void:
	get_tree().paused = false
	var final_score: int = GameManager.score if "score" in GameManager else 0
	_score_label.text = "Pontuação Final: %d" % final_score

	if ResourceLoader.exists(PASTELARIA_SPRITE_PATH):
		var tex: Texture2D = load(PASTELARIA_SPRITE_PATH) as Texture2D
		if tex != null:
			_pastelaria_tex.texture = tex
			_pastelaria_tex.visible = true
			_moenda_fallback.visible = false

	_btn_jogar_novamente.pressed.connect(_on_jogar_novamente_pressed)
	_btn_menu.pressed.connect(_on_menu_pressed)
	_btn_jogar_novamente.grab_focus()


func _process(delta: float) -> void:
	if _moenda_fallback.visible and _moenda_wheel != null:
		_moenda_wheel.rotation += delta * 4.5


func _on_jogar_novamente_pressed() -> void:
	GameManager.restart_game()


func _on_menu_pressed() -> void:
	if GameManager.has_method("go_to_main_menu"):
		GameManager.go_to_main_menu()
	else:
		get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")
