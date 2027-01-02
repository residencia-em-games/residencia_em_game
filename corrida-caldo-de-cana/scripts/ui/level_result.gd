extends CanvasLayer
## NOVO (rank): tela de resultado que aparece quando o jogador chega ao fim da fase.
## Mostra tempo, dano, famintos satisfeitos e combo, calcula o rank (S, A, B ou C)
## e guarda o melhor resultado de cada fase em user://records.cfg.
## Quem cria esta tela é o GameManager (função _show_level_result).
## Ela monta a interface por código, então NÃO precisa de cena (.tscn).

signal continuar() # o GameManager escuta este sinal para carregar a próxima fase

const SAVE_PATH := "user://records.cfg"
const RANKS: Array[String] = ["S", "A", "B", "C"] # do melhor para o pior
const THEME_16BIT := preload("res://resources/theme_16bit.tres")
const PANEL_STYLE := preload("res://resources/style_panel_wood.tres")
const COLOR_TITLE := Color(0.972549, 0.807843, 0.266667, 1.0)
const COLOR_TEXT := Color(0.968627, 0.933333, 0.839216, 1.0)
const COLOR_GREEN := Color(0.55, 0.95, 0.42, 1.0)
const COLOR_GRAY := Color(0.7, 0.7, 0.7, 1.0)

var _level_index: int = 0
var _level_title: String = ""
var _time: float = 0.0
var _par_time: float = 0.0
var _hits: int = 0
var _kills: int = 0
var _best_combo: int = 0
var _points: int = 0
var _rank: String = "C"
var _best_points: int = 0
var _best_rank: String = "-"
var _new_record: bool = false
var _btn_continue: Button


# O GameManager chama esta função ANTES de adicionar a tela na cena.
# Ela só guarda os números e já calcula o rank e o recorde.
func setup(level_index: int, level_title: String, time: float, par_time: float, hits: int, kills: int, best_combo: int, points: int) -> void:
	_level_index = level_index
	_level_title = level_title
	_time = time
	_par_time = par_time
	_hits = hits
	_kills = kills
	_best_combo = best_combo
	_points = points
	_rank = _calculate_rank()
	_update_records()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS # precisa funcionar com o jogo pausado
	layer = 50 # fica por cima do HUD
	_build_ui()

	# O botão fica bloqueado por um instante: como o Espaço também aperta botão,
	# sem isso o jogador pularia a tela sem querer (ele estava pulando ao chegar na saída)
	_btn_continue.disabled = true
	await get_tree().create_timer(0.8).timeout
	_btn_continue.disabled = false
	_btn_continue.grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	# Sem isso, apertar Esc/P aqui despausaria o jogo por trás da tela
	if event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()


# Rank por pontuação: tempo (0 a 3) + dano sofrido (0 a 3) + combo (0 a 2) = máximo 8
# S = 7 ou mais, A = 5 ou 6, B = 3 ou 4, C = menos que isso
func _calculate_rank() -> String:
	var pts: int = 0

	# tempo em relação ao tempo-meta (par_time) da fase
	if _time <= _par_time:
		pts += 3
	elif _time <= _par_time * 1.5:
		pts += 2
	elif _time <= _par_time * 2.0:
		pts += 1

	# quantas vezes o jogador foi atingido
	if _hits == 0:
		pts += 3
	elif _hits == 1:
		pts += 2
	elif _hits <= 3:
		pts += 1

	# maior combo da fase
	if _best_combo >= 6:
		pts += 2
	elif _best_combo >= 3:
		pts += 1

	if pts >= 7:
		return "S"
	elif pts >= 5:
		return "A"
	elif pts >= 3:
		return "B"
	return "C"


# Lê o recorde salvo, compara com o resultado de agora e salva o melhor.
# Cada fase tem o seu recorde (uma seção própria dentro do arquivo).
func _update_records() -> void:
	var cfg := ConfigFile.new()
	cfg.load(SAVE_PATH) # se o arquivo ainda não existe, segue com os valores padrão
	var section: String = "fase_%d" % _level_index
	_best_points = int(cfg.get_value(section, "points", 0))
	_best_rank = String(cfg.get_value(section, "rank", "-"))

	if _points > _best_points:
		_best_points = _points
		_new_record = true

	# quanto menor a posição na lista RANKS, melhor o rank
	if _best_rank == "-" or RANKS.find(_rank) < RANKS.find(_best_rank):
		_best_rank = _rank

	cfg.set_value(section, "points", _best_points)
	cfg.set_value(section, "rank", _best_rank)
	cfg.save(SAVE_PATH)


func _rank_color() -> Color:
	match _rank:
		"S":
			return Color(1.0, 0.85, 0.2, 1.0)
		"A":
			return COLOR_GREEN
		"B":
			return Color(0.45, 0.75, 1.0, 1.0)
	return Color(1.0, 0.48, 0.42, 1.0)


func _format_time(seconds: float) -> String:
	var total: int = int(seconds)
	return "%d:%02d" % [floori(total / 60.0), total % 60]


func _add_label(parent: Node, text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label


func _build_ui() -> void:
	# fundo escuro que cobre a tela toda
	var dim := ColorRect.new()
	dim.color = Color(0.0, 0.0, 0.0, 0.7)
	dim.theme = THEME_16BIT
	add_child(dim)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	# centraliza o cartão no meio da tela
	var center := CenterContainer.new()
	dim.add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(600.0, 0.0)
	panel.add_theme_stylebox_override("panel", PANEL_STYLE)
	center.add_child(panel)

	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 28)
	margin.add_theme_constant_override("margin_right", 28)
	margin.add_theme_constant_override("margin_top", 20)
	margin.add_theme_constant_override("margin_bottom", 20)
	panel.add_child(margin)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	margin.add_child(box)

	_add_label(box, "FASE CONCLUÍDA!", 36, COLOR_TITLE)
	_add_label(box, _level_title, 20, COLOR_TEXT)
	_add_label(box, "RANK %s" % _rank, 64, _rank_color())
	_add_label(box, "Tempo: %s  (meta %s)" % [_format_time(_time), _format_time(_par_time)], 20, COLOR_TEXT)
	_add_label(box, "Vezes atingido: %d" % _hits, 20, COLOR_TEXT)
	_add_label(box, "Famintos satisfeitos: %d" % _kills, 20, COLOR_TEXT)
	_add_label(box, "Maior combo: %d seguidos" % _best_combo, 20, COLOR_TEXT)
	_add_label(box, "Pontos da fase: %d" % _points, 24, COLOR_TITLE)

	if _new_record:
		_add_label(box, "NOVO RECORDE!", 22, COLOR_GREEN)
	else:
		_add_label(box, "Recorde: %d pontos (rank %s)" % [_best_points, _best_rank], 18, COLOR_GRAY)

	_btn_continue = Button.new()
	_btn_continue.text = "Continuar"
	_btn_continue.custom_minimum_size = Vector2(220.0, 46.0)
	_btn_continue.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_btn_continue.pressed.connect(_on_continue_pressed)
	box.add_child(_btn_continue)


func _on_continue_pressed() -> void:
	_btn_continue.disabled = true # evita clicar duas vezes e pular duas fases
	continuar.emit()
