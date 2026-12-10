extends Control

@onready var _btn_jogar: Button = $CenterContainer/VBoxContainer/ButtonsBox/BtnJogar
@onready var _btn_sair: Button = $CenterContainer/VBoxContainer/ButtonsBox/BtnSair


func _ready() -> void:
	get_tree().paused = false
	_btn_jogar.pressed.connect(_on_jogar_pressed)
	_btn_sair.pressed.connect(_on_sair_pressed)
	if OS.has_feature("web"):
		_btn_sair.visible = false
	_btn_jogar.grab_focus()


func _on_jogar_pressed() -> void:
	GameManager.start_game()


func _on_sair_pressed() -> void:
	get_tree().quit()
