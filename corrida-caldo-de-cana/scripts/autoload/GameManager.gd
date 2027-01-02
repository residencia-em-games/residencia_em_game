extends Node

## Estado global, ciclo de fases, vida, checkpoint, pontuação e power-ups.
## Configurado como Autoload "GameManager".

signal health_changed(new_hp: int, max_hp: int)
signal score_changed(new_score: int)
signal powerup_changed(active: bool, remaining_time: float)
signal level_started(level_index: int, title: String, clock_label: String)
signal player_died()
signal boss_hp_changed(hp: int, max_hp: int)
signal boss_defeated()
signal grenades_changed(count: int)
signal time_up() # NOVO: avisa que o relógio chegou a 12h00
signal combo_changed(combo: int, multiplier: int) # NOVO (combo): o HUD escuta este sinal
signal boss_phase_changed(phase: int) # NOVO (chefe): o HUD escuta este sinal
signal checkpoint_activated(pos: Vector2, checkpoint_id: int)

# NOVO (rank): script da tela de resultado que aparece ao fim de cada fase
const LEVEL_RESULT_SCRIPT := "res://scripts/ui/level_result.gd"

# NOVO (combo): regras do combo
const COMBO_WINDOW := 3.0 # segundos para o próximo faminto satisfeito manter o combo vivo
const COMBO_MAX_MULT := 4 # multiplicador máximo de pontos (x4)

const MAX_GRENADES := 2
const MAX_HP_DEFAULT := 5
const TRIPLE_SHOT_DURATION := 8.0
const TURBO_DURATION := 25.0
const TURBO_MULTIPLIER := 1.4
const TIME_BONUS_BASE := 100
const TIME_BONUS_PER_SECOND := 10.0
const TEMPO_LIMITE := 600.0
const DEFEAT_SCENE := "res://scenes/ui/defeat_screen.tscn"

const MAIN_MENU_SCENE := "res://scenes/ui/main_menu.tscn"
const VICTORY_SCENE := "res://scenes/ui/victory_screen.tscn"

const LEVELS: Array[Dictionary] = [
	{
		"path": "res://scenes/levels/fase_01_rua.tscn",
		"title": "A Rua da Vizinhança",
		"clock_label": "11h35",
		"par_time": 90.0,
	},
	{
		"path": "res://scenes/levels/fase_02_avenida.tscn",
		"title": "A Avenida do Meio-Dia",
		"clock_label": "11h45",
		"par_time": 120.0,
	},
	{
		"path": "res://scenes/levels/fase_03_feira.tscn",
		"title": "O Terminal e a Feira Livre",
		"clock_label": "11h55",
		"par_time": 140.0,
	},
	{
		"path": "res://scenes/levels/fase_04_pastelaria.tscn",
		"title": "A Porta da Pastelaria",
		"clock_label": "12h00",
		"par_time": 160.0,
	},
]

var max_hp: int = MAX_HP_DEFAULT
var hp: int = MAX_HP_DEFAULT
var score: int = 0
var powerup_timer: float = 0.0
var turbo_timer: float = 0.0
var respawn_position: Vector2 = Vector2.ZERO
var initial_spawn_position: Vector2 = Vector2.ZERO
var has_checkpoint: bool = false
var level_elapsed_time: float = 0.0
var total_elapsed_time: float = 0.0
var last_time_bonus: int = 0
var current_level_index: int = 0
var is_level_active: bool = false
var is_completing_level: bool = false
var grenades: int = 0
var _last_scene_id: int = 0
var _player_ref: WeakRef = null
var time_is_up: bool = false
var _checkpoint_id: int = -1
var _snapshot: Dictionary = {}

# NOVO (combo): estado do combo
var combo_count: int = 0 # famintos satisfeitos em sequência, sem tomar dano
var combo_timer: float = 0.0 # tempo que falta para o combo acabar

# NOVO (rank): números da fase atual, usados para calcular o rank
var level_start_score: int = 0
var kills_level: int = 0
var damage_taken_level: int = 0
var max_combo_level: int = 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	call_deferred("_sync_current_scene")


func _process(delta: float) -> void:
	_sync_current_scene()
	if get_tree().paused:
		return

	if is_level_active:
		level_elapsed_time += delta
		total_elapsed_time += delta
		if total_elapsed_time >= TEMPO_LIMITE and not time_is_up: # NOVO
			time_is_up = true # NOVO
			time_up.emit() # NOVO
			game_over() # NOVO

	# NOVO (combo): o combo vai acabando com o tempo
	if combo_timer > 0.0:
		combo_timer -= delta
		if combo_timer <= 0.0:
			_reset_combo()

	if powerup_timer > 0.0:
		powerup_timer = maxf(0.0, powerup_timer - delta)
		powerup_changed.emit(powerup_timer > 0.0, powerup_timer)
	if turbo_timer > 0.0:
		turbo_timer = maxf(0.0, turbo_timer - delta)


func start_game() -> void:
	get_tree().paused = false
	_reset_run_state()
	_load_scene(String(LEVELS[0]["path"]))
	time_is_up = false


func restart_game() -> void:
	start_game()


func go_to_main_menu() -> void:
	get_tree().paused = false
	is_level_active = false
	is_completing_level = false
	powerup_timer = 0.0
	powerup_changed.emit(false, 0.0)
	_load_scene(MAIN_MENU_SCENE)


func register_player(player_node: Node2D) -> void:
	_player_ref = weakref(player_node)
	if initial_spawn_position == Vector2.ZERO:
		initial_spawn_position = player_node.global_position
	if not has_checkpoint and respawn_position == Vector2.ZERO:
		respawn_position = player_node.global_position


func damage_player(amount: int = 1) -> void:
	if amount <= 0 or hp <= 0 or is_completing_level:
		return
	hp = maxi(0, hp - amount)
	damage_taken_level += 1 # NOVO (rank): conta quantas vezes o jogador foi atingido
	_reset_combo() # NOVO (combo): tomar dano quebra o combo
	health_changed.emit(hp, max_hp)
	if hp == 0:
		player_died.emit()
		call_deferred("respawn_player")


func heal_player(amount: int = 1) -> bool:
	if amount <= 0 or hp >= max_hp:
		return false
	hp = mini(max_hp, hp + amount)
	health_changed.emit(hp, max_hp)
	return true


func add_score(points: int) -> void:
	if points == 0:
		return
	score = maxi(0, score + points)
	score_changed.emit(score)


# NOVO (combo): o inimigo chama esta função quando fica satisfeito (no lugar de add_score).
# Conta o faminto satisfeito, sobe o combo e multiplica os pontos pelo multiplicador atual.
func add_kill_score(points: int) -> void:
	combo_count += 1
	combo_timer = COMBO_WINDOW
	kills_level += 1
	max_combo_level = maxi(max_combo_level, combo_count)
	combo_changed.emit(combo_count, get_combo_multiplier())

	add_score(points * get_combo_multiplier())


# NOVO (combo): 3 seguidos = x2, 6 seguidos = x3, 9 ou mais = x4
func get_combo_multiplier() -> int:
	if combo_count >= 9:
		return COMBO_MAX_MULT
	elif combo_count >= 6:
		return 3
	elif combo_count >= 3:
		return 2
	return 1


# NOVO (combo): zera o combo e avisa o HUD
func _reset_combo() -> void:
	if combo_count == 0:
		return
	combo_count = 0
	combo_timer = 0.0
	combo_changed.emit(0, 1)


func activate_triple_shot(duration: float = TRIPLE_SHOT_DURATION) -> void:
	if duration <= 0.0:
		return
	powerup_timer = maxf(powerup_timer, duration)
	powerup_changed.emit(true, powerup_timer)

func activate_turbo() -> void:
	turbo_timer = TURBO_DURATION


func is_triple_shot_active() -> bool:
	return powerup_timer > 0.0

func get_speed_multiplier() -> float:
	if hp == 1:
		return 0.7
	if turbo_timer > 0.0:
		return TURBO_MULTIPLIER
	return 1.0

func set_checkpoint(pos: Vector2, checkpoint_id: int = 0) -> bool:
	# Ordem entre checkpoints: voltar andando nao sobrescreve progresso.
	if checkpoint_id <= _checkpoint_id:
		return false
	_checkpoint_id = checkpoint_id
	respawn_position = pos
	has_checkpoint = true
	# Snapshot leve: morrer nao cura. Piso de 2 HP evita loop impossivel
	# com 1 HP e sem cura alcancavel (consumiveis nao sao rastreados).
	_snapshot = {
		"hp": clampi(maxi(hp, 2), 1, max_hp),
		"grenades": grenades,
		"score": score,
	}
	checkpoint_activated.emit(pos, checkpoint_id)
	return true


func reset_level_state() -> void:
	# Chamado ao carregar cada fase: checkpoint/snapshot nao vazam entre fases.
	has_checkpoint = false
	_checkpoint_id = -1
	_snapshot = {}
	respawn_position = Vector2.ZERO
	initial_spawn_position = Vector2.ZERO


func respawn_player() -> void:
	# Combo zera ao morrer (comportamento do Ryan: dano quebra o combo).
	# Recorde/rank salvos (user://records.cfg) nao sao tocados pelo snapshot.
	_reset_combo()
	if not _snapshot.is_empty():
		# Tentativa identica do trecho: HP/granadas/score do checkpoint.
		hp = clampi(maxi(1, int(_snapshot.get("hp", max_hp))), 1, max_hp)
		grenades = int(_snapshot.get("grenades", grenades))
		score = int(_snapshot.get("score", score))
		grenades_changed.emit(grenades)
		score_changed.emit(score)
	elif hp <= 0:
		# Morte antes do primeiro checkpoint: volta ao spawn com HP cheio.
		hp = max_hp
	health_changed.emit(hp, max_hp)

	_reset_world_on_respawn()

	var player := _find_player()
	if player != null:
		var target := Vector2.ZERO
		if has_checkpoint:
			target = respawn_position
		elif initial_spawn_position != Vector2.ZERO:
			target = initial_spawn_position
		elif respawn_position != Vector2.ZERO:
			target = respawn_position
		if target != Vector2.ZERO:
			if player.has_method("respawn_at"):
				player.respawn_at(target)
			else:
				player.global_position = target
				if "velocity" in player:
					player.velocity = Vector2.ZERO


func _reset_world_on_respawn() -> void:
	# Tentativa identica: inimigos vivos voltam a origem em patrulha e
	# nenhum projetil inimigo sobrevive a morte do jogador.
	var tree := get_tree()
	if tree == null:
		return
	for enemy in tree.get_nodes_in_group("inimigos"):
		if is_instance_valid(enemy) and enemy.has_method("reset_to_origin"):
			enemy.reset_to_origin()
	tree.call_group("enemy_projectiles", "queue_free")


func complete_level() -> void:
	if is_completing_level:
		return
	is_completing_level = true
	is_level_active = false

	last_time_bonus = _calculate_time_bonus(current_level_index, level_elapsed_time)
	add_score(last_time_bonus)

	if powerup_timer > 0.0:
		powerup_timer = 0.0
		powerup_changed.emit(false, 0.0)

	# ALTERADO (rank): antes a próxima fase carregava aqui. Agora mostramos o resultado
	# primeiro, e a tela chama _go_to_next_level() quando o jogador clica em Continuar.
	call_deferred("_show_level_result")


# NOVO (rank): cria a tela de resultado, entrega os números da fase e pausa o jogo
func _show_level_result() -> void:
	var result_script: GDScript = load(LEVEL_RESULT_SCRIPT)
	var tela = result_script.new() # cria um CanvasLayer com o script da tela de resultado
	tela.setup(
		current_level_index,
		String(LEVELS[current_level_index]["title"]),
		level_elapsed_time,
		float(LEVELS[current_level_index]["par_time"]),
		damage_taken_level,
		kills_level,
		max_combo_level,
		score - level_start_score
	)
	tela.continuar.connect(_go_to_next_level)
	get_tree().current_scene.add_child(tela)
	get_tree().paused = true


# NOVO (rank): este é o código que antes ficava no fim do complete_level()
func _go_to_next_level() -> void:
	get_tree().paused = false
	var next_index := current_level_index + 1
	if next_index < LEVELS.size():
		current_level_index = next_index
		_load_scene(String(LEVELS[next_index]["path"]))
	else:
		_load_scene(VICTORY_SCENE)


func notify_boss_hp(boss_hp: int, boss_max_hp: int) -> void:
	boss_hp_changed.emit(boss_hp, boss_max_hp)


func notify_boss_defeated() -> void:
	boss_defeated.emit()


# NOVO (chefe): o chefe avisa quando entra na fase 2 e o HUD reage
func notify_boss_phase(phase: int) -> void:
	boss_phase_changed.emit(phase)


func get_current_level_info() -> Dictionary:
	if current_level_index >= 0 and current_level_index < LEVELS.size():
		var info := LEVELS[current_level_index].duplicate()
		info["index"] = current_level_index
		return info
	return {
		"index": current_level_index,
		"path": "",
		"title": "",
		"clock_label": "",
		"par_time": 120.0,
	}


func get_level_paths() -> Array[String]:
	var paths: Array[String] = []
	for entry in LEVELS:
		paths.append(String(entry["path"]))
	return paths


func _reset_run_state() -> void:
	max_hp = MAX_HP_DEFAULT
	hp = max_hp
	score = 0
	powerup_timer = 0.0
	turbo_timer = 0.0
	respawn_position = Vector2.ZERO
	initial_spawn_position = Vector2.ZERO
	has_checkpoint = false
	_checkpoint_id = -1
	_snapshot = {}
	level_elapsed_time = 0.0
	total_elapsed_time = 0.0
	last_time_bonus = 0
	current_level_index = 0
	is_level_active = false
	is_completing_level = false
	health_changed.emit(hp, max_hp)
	score_changed.emit(score)
	powerup_changed.emit(false, 0.0)
	grenades = 0
	grenades_changed.emit(0)
	_reset_combo() # NOVO (combo)


func _calculate_time_bonus(level_index: int, elapsed: float) -> int:
	var par_time: float = 120.0
	if level_index >= 0 and level_index < LEVELS.size():
		par_time = float(LEVELS[level_index].get("par_time", 120.0))
	var saved_seconds: float = maxf(0.0, par_time - elapsed)
	return TIME_BONUS_BASE + int(round(saved_seconds * TIME_BONUS_PER_SECOND))


func _load_scene(scene_path: String) -> void:
	var err := get_tree().change_scene_to_file(scene_path)
	if err != OK:
		push_error("GameManager: falha ao carregar cena '%s' (erro %d)." % [scene_path, err])


func _sync_current_scene() -> void:
	var tree := get_tree()
	if tree == null or tree.current_scene == null:
		return
	var scene := tree.current_scene
	var scene_id := scene.get_instance_id()
	if scene_id == _last_scene_id:
		return
	_last_scene_id = scene_id
	_player_ref = null

	var matched_index := _find_level_index_by_path(scene.scene_file_path)
	if matched_index != -1:
		current_level_index = matched_index
		is_level_active = true
		is_completing_level = false
		level_elapsed_time = 0.0
		reset_level_state()

		# NOVO (rank e combo): zera os números da fase que está começando
		level_start_score = score
		kills_level = 0
		damage_taken_level = 0
		max_combo_level = 0
		_reset_combo()

		var player := _find_player()
		if player != null:
			initial_spawn_position = player.global_position
			respawn_position = player.global_position

		var info := LEVELS[matched_index]
		level_started.emit(current_level_index, String(info["title"]), String(info["clock_label"]))
		health_changed.emit(hp, max_hp)
		score_changed.emit(score)
		powerup_changed.emit(is_triple_shot_active(), powerup_timer)
	else:
		is_level_active = false
		is_completing_level = false


func _find_level_index_by_path(scene_path: String) -> int:
	for i in range(LEVELS.size()):
		if String(LEVELS[i]["path"]) == scene_path:
			return i
	return -1


func _find_player() -> Node2D:
	if _player_ref != null:
		var cached := _player_ref.get_ref() as Node2D
		if cached != null and is_instance_valid(cached):
			return cached

	var tree := get_tree()
	if tree == null:
		return null

	var grouped := tree.get_first_node_in_group("player") as Node2D
	if grouped != null:
		_player_ref = weakref(grouped)
		return grouped

	if tree.current_scene != null:
		var by_name := tree.current_scene.find_child("Player", true, false) as Node2D
		if by_name != null:
			_player_ref = weakref(by_name)
			return by_name

	return null
	
func add_grenade() -> bool:
	if grenades >= MAX_GRENADES:
		return false
	grenades += 1
	grenades_changed.emit(grenades)
	return true

func use_grenade() -> bool:
	if grenades <= 0:
		return false
	grenades -= 1
	grenades_changed.emit(grenades)
	return true

func get_clock_text() -> String:
	var minutos: int = 45 + int(total_elapsed_time / TEMPO_LIMITE * 15.0)
	if minutos >= 60:
		return "12h00"
	return "11h%02d" % minutos

func game_over() -> void:
	is_level_active = false
	get_tree().paused = false
	if ResourceLoader.exists(DEFEAT_SCENE):
		call_deferred("_load_scene", DEFEAT_SCENE)
	else:
		go_to_main_menu()
