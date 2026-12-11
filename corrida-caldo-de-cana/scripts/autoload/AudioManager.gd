extends Node

## Singleton global de áudio (Issue #18 — Corrida do Caldo de Cana).
## Gerencia roteamento de buses DSP, cache de streams, pool polifônico SFX,
## dual-deck BGM com crossfade, vozes com anti-spam, áudio dinâmico por estado
## e auto-wiring de botões de UI sem modificar cenas .tscn.

enum ExecutiveCueMode { ALERT_AND_VOICE, ONLY_ALERT, ONLY_VOICE }

@export var executive_cue_mode: ExecutiveCueMode = ExecutiveCueMode.ALERT_AND_VOICE

const AUDIO_BASE_DIR := "res://assets/audio/"

const BUS_MASTER := &"Master"
const BUS_MUSIC := &"Music"
const BUS_SFX := &"SFX"
const BUS_VOICE := &"Voice"
const BUS_UI := &"UI"

const SFX_POOL_SIZE := 12
const VOICE_COOLDOWN_SEC := 2.2
const SILENT_DB := -45.0
const DSP_LERP_SPEED := 6.0
const DSP_DECEL_LERP_SPEED := 1.6

const DEFAULT_MUSIC_BUS_DB := -10.0
const DEFAULT_SFX_BUS_DB := 0.0
const DEFAULT_VOICE_BUS_DB := 1.0
const DEFAULT_UI_BUS_DB := -2.0

const _DEFAULT_BUS_DB: Dictionary = {
	BUS_MASTER: 0.0,
	BUS_MUSIC: DEFAULT_MUSIC_BUS_DB,
	BUS_SFX: DEFAULT_SFX_BUS_DB,
	BUS_VOICE: DEFAULT_VOICE_BUS_DB,
	BUS_UI: DEFAULT_UI_BUS_DB,
}

const NORMAL_LPF_HZ := 20500.0
const PAUSE_LPF_HZ := 1200.0
const CRITICAL_LPF_HZ := 900.0
const PAUSE_DUCK_DB := -7.0
const VOICE_DUCK_DB := -3.5
const CRITICAL_PITCH := 0.94
const TURBO_PITCH := 1.14
const NORMAL_PITCH := 1.0

const BUTTON_WIRED_META := &"_audio_manager_wired"

const _EVENT_REGISTRY: Dictionary = {
	# Gameplay SFX
	&"jump": {
		"candidates": ["sfx_jump.ogg", "sfx_jump.wav"],
		"pitch_min": 0.96,
		"pitch_max": 1.04,
		"volume_db": -6.0,
		"bus": BUS_SFX,
	},
	&"land_soft": {
		"candidates": ["sfx_land_soft.ogg", "sfx_land_soft.wav"],
		"pitch_min": 0.94,
		"pitch_max": 1.06,
		"volume_db": -8.0,
		"bus": BUS_SFX,
	},
	&"throw_pastel": {
		"candidates": ["sfx_throw_pastel.ogg", "sfx_throw_pastel.wav", "sfx_throw.wav"],
		"pitch_min": 0.93,
		"pitch_max": 1.07,
		"volume_db": -6.0,
		"bus": BUS_SFX,
	},
	&"throw_pastel_forte": {
		"candidates": ["sfx_throw_pastel_forte.ogg", "sfx_throw_pastel_forte.wav", "sfx_throw_pastel.ogg", "sfx_throw.wav"],
		"pitch_min": 0.95,
		"pitch_max": 1.05,
		"volume_db": -7.0,
		"bus": BUS_SFX,
	},
	&"throw_guarana": {
		"candidates": ["sfx_throw_guarana.ogg", "sfx_throw_guarana.wav", "sfx_throw.wav"],
		"pitch_min": 0.95,
		"pitch_max": 1.05,
		"volume_db": -4.0,
		"bus": BUS_SFX,
	},
	&"guarana_explode": {
		"candidates": ["sfx_guarana_explode.ogg", "sfx_guarana_explode.wav", "sfx_hit.wav"],
		"pitch_min": 0.95,
		"pitch_max": 1.05,
		"volume_db": -1.5,
		"bus": BUS_SFX,
	},
	&"player_damage": {
		"candidates": ["sfx_player_damage.ogg", "sfx_player_damage.wav", "sfx_damage.wav"],
		"pitch_min": 0.96,
		"pitch_max": 1.04,
		"volume_db": -2.0,
		"bus": BUS_SFX,
	},
	&"critical_alert": {
		"candidates": ["sfx_critical_alert.ogg", "sfx_critical_alert.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -2.0,
		"bus": BUS_SFX,
		"cooldown": 1.5,
	},
	&"player_defeat": {
		"candidates": ["sfx_player_defeat.ogg", "sfx_player_defeat.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -1.5,
		"bus": BUS_SFX,
	},
	&"poca_step": {
		"candidates": ["sfx_poca_melada_step.ogg", "sfx_poca_melada_step.wav"],
		"pitch_min": 0.90,
		"pitch_max": 1.10,
		"volume_db": -5.0,
		"bus": BUS_SFX,
	},
	&"caldo_heal": {
		"candidates": ["sfx_caldo_heal.ogg", "sfx_caldo_heal.wav", "sfx_guarana.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.0,
		"bus": BUS_SFX,
	},
	&"caldo_turbo": {
		"candidates": ["sfx_caldo_turbo.ogg", "sfx_caldo_turbo.wav", "sfx_powerup.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -2.5,
		"bus": BUS_SFX,
	},
	&"pickup_guarana": {
		"candidates": ["sfx_pickup_guarana.ogg", "sfx_pickup_guarana.wav", "sfx_guarana.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.5,
		"bus": BUS_SFX,
	},
	&"powerup_bandeja": {
		"candidates": ["sfx_powerup_bandeja.ogg", "sfx_powerup_bandeja.wav", "sfx_powerup.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.0,
		"bus": BUS_SFX,
	},
	&"meter_full": {
		"candidates": ["sfx_meter_full.ogg", "sfx_meter_full.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -2.0,
		"bus": BUS_SFX,
	},
	&"checkpoint_orelhao": {
		"candidates": ["sfx_checkpoint_orelhao.ogg", "sfx_checkpoint_orelhao.wav", "sfx_checkpoint.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.0,
		"bus": BUS_SFX,
	},
	&"level_complete": {
		"candidates": ["jingle_fase_concluida.ogg", "jingle_fase_concluida.wav", "sfx_checkpoint.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.0,
		"bus": BUS_SFX,
	},
	&"pastel_hit": {
		"candidates": ["sfx_pastel_hit.ogg", "sfx_pastel_hit.wav", "sfx_hit.wav"],
		"pitch_min": 0.92,
		"pitch_max": 1.08,
		"volume_db": -4.0,
		"bus": BUS_SFX,
		"cooldown": 0.035,
	},
	&"faminto_saciado": {
		"candidates": ["sfx_faminto_saciado.ogg", "sfx_faminto_saciado.wav", "sfx_hit.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.5,
		"bus": BUS_SFX,
	},
	&"executivo_alert": {
		"candidates": ["sfx_executivo_alert.ogg", "sfx_executivo_alert.wav", "sfx_checkpoint.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -2.0,
		"bus": BUS_SFX,
	},
	&"tiozao_throw": {
		"candidates": ["sfx_tiozao_throw.ogg", "sfx_tiozao_throw.wav", "sfx_throw.wav"],
		"pitch_min": 0.78,
		"pitch_max": 0.86,
		"volume_db": -4.0,
		"bus": BUS_SFX,
	},
	&"boss_charge": {
		"candidates": ["sfx_boss_charge.ogg", "sfx_boss_charge.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -2.0,
		"bus": BUS_SFX,
	},
	&"plate_throw": {
		"candidates": ["sfx_plate_throw.ogg", "sfx_plate_throw.wav", "sfx_throw.wav"],
		"pitch_min": 1.05,
		"pitch_max": 1.18,
		"volume_db": -4.0,
		"bus": BUS_SFX,
	},
	&"plate_break": {
		"candidates": ["sfx_plate_break.ogg", "sfx_plate_break.wav", "sfx_hit.wav"],
		"pitch_min": 0.92,
		"pitch_max": 1.08,
		"volume_db": -2.5,
		"bus": BUS_SFX,
		"cooldown": 0.04,
	},
	&"boss_shockwave": {
		"candidates": ["sfx_boss_shockwave.ogg", "sfx_boss_shockwave.wav", "sfx_boss_charge.wav"],
		"pitch_min": 0.75,
		"pitch_max": 0.85,
		"volume_db": -1.5,
		"bus": BUS_SFX,
	},
	&"boss_transition": {
		"candidates": ["sfx_boss_transition.ogg", "sfx_boss_transition.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -1.0,
		"bus": BUS_SFX,
	},
	# Voices
	&"executivo_rodizio": {
		"candidates": ["vo_executivo_rodizio_01.ogg", "vo_executivo_rodizio_01.wav"],
		"variations": [
			"vo_executivo_rodizio_01.ogg",
			"vo_executivo_rodizio_02.ogg",
			"vo_executivo_rodizio_03.ogg",
			"vo_executivo_rodizio_04.ogg",
			"vo_executivo_rodizio_05.ogg",
		],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"executivo_rodizio_01": {
		"candidates": ["vo_executivo_rodizio_01.ogg", "vo_executivo_rodizio_01.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"executivo_rodizio_02": {
		"candidates": ["vo_executivo_rodizio_02.ogg", "vo_executivo_rodizio_02.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"tiozao_attack": {
		"candidates": ["vo_tiozao_01.ogg", "vo_tiozao_01.wav"],
		"variations": [
			"vo_tiozao_01.ogg",
			"vo_tiozao_02.ogg",
			"vo_tiozao_03.ogg",
			"vo_tiozao_04.ogg",
			"vo_tiozao_05.ogg",
			"vo_tiozao_06.ogg",
		],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"crianca_attack": {
		"candidates": ["vo_crianca_01.ogg", "vo_crianca_01.wav"],
		"variations": [
			"vo_crianca_01.ogg",
			"vo_crianca_02.ogg",
			"vo_crianca_03.ogg",
			"vo_crianca_04.ogg",
			"vo_crianca_05.ogg",
		],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -1.0,
		"bus": BUS_VOICE,
		"cooldown": 10.0,
	},
	&"boss_intro": {
		"candidates": ["vo_boss_intro.ogg", "vo_boss_intro.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"boss_charge_vo": {
		"candidates": ["vo_boss_charge.ogg", "vo_boss_charge.wav"],
		"variations": ["vo_boss_charge.ogg", "vo_boss_charge_02.ogg"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"boss_plates_vo": {
		"candidates": ["vo_boss_plates.ogg", "vo_boss_plates.wav"],
		"variations": ["vo_boss_plates.ogg", "vo_boss_plates_02.ogg", "vo_boss_plates_03.ogg"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"boss_defeated_vo": {
		"candidates": ["vo_boss_defeated.ogg", "vo_boss_defeated.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_VOICE,
	},
	&"turbo_transition": {
		"candidates": ["sfx_turbo_transition.ogg", "sfx_turbo_transition.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -8.0,
		"bus": BUS_SFX,
	},
	# UI
	&"ui_hover": {
		"candidates": ["sfx_ui_hover.ogg", "sfx_ui_hover.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -6.0,
		"bus": BUS_UI,
		"cooldown": 0.03,
	},
	&"ui_click": {
		"candidates": ["sfx_ui_click.ogg", "sfx_ui_click.wav", "sfx_ui_pause.ogg", "sfx_ui_pause.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.0,
		"bus": BUS_UI,
	},
	&"ui_start_bell": {
		"candidates": ["sfx_ui_start_bell.ogg", "sfx_ui_start_bell.wav", "sfx_powerup.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -2.0,
		"bus": BUS_UI,
	},
	&"ui_pause": {
		"candidates": ["sfx_ui_pause.ogg", "sfx_ui_pause.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -2.0,
		"bus": BUS_UI,
	},
	# BGM / Ambience / Loops
	&"bgm_menu": {
		"candidates": ["bgm_menu_manha.ogg", "bgm_menu_manha.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_MUSIC,
	},
	&"bgm_level": {
		"candidates": ["bgm_corrida_piseiro_16bit.ogg", "bgm_corrida_piseiro_16bit.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_MUSIC,
	},
	&"bgm_level_turbo": {
		"candidates": ["bgm_corrida_piseiro_turbo_16bit.ogg", "bgm_corrida_piseiro_16bit.ogg"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_MUSIC,
	},
	&"bgm_boss": {
		"candidates": ["bgm_boss_critico_16bit.ogg", "bgm_boss_critico_16bit.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_MUSIC,
	},
	&"bgm_victory": {
		"candidates": ["bgm_vitoria_expediente.ogg", "bgm_vitoria_expediente.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": 0.0,
		"bus": BUS_MUSIC,
	},
	&"amb_moenda": {
		"candidates": ["amb_moenda_vitoria.ogg", "amb_moenda_vitoria.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -7.0,
		"bus": BUS_MUSIC,
	},
	&"heartbeat_low_hp": {
		"candidates": ["sfx_heartbeat_low_hp.ogg", "sfx_heartbeat_low_hp.wav"],
		"pitch_min": 1.0,
		"pitch_max": 1.0,
		"volume_db": -3.5,
		"bus": BUS_SFX,
	},
}

var _stream_cache: Dictionary = {}
var _event_last_played_sec: Dictionary = {}

var _bgm_a: AudioStreamPlayer = null
var _bgm_b: AudioStreamPlayer = null
var _active_bgm_player: AudioStreamPlayer = null
var _inactive_bgm_player: AudioStreamPlayer = null
var _bgm_tween: Tween = null
var _current_bgm_id: StringName = &""
var _desired_bgm_id: StringName = &""

var _ambience_player: AudioStreamPlayer = null
var _ambience_active: bool = false
var _current_ambience_id: StringName = &""

var _heartbeat_player: AudioStreamPlayer = null
var _heartbeat_active: bool = false

var _sfx_pool: Array[AudioStreamPlayer] = []
var _sfx_pool_cursor: int = 0

var _voice_player: AudioStreamPlayer = null
var _last_voice_time_sec: float = -100.0
var _executive_voice_index: int = 0
var _voice_variation_indices: Dictionary = {}
var _voice_path_cache: Dictionary = {}

var _ui_player: AudioStreamPlayer = null

var _music_bus_idx: int = -1
var _music_lpf: AudioEffectLowPassFilter = null
var _music_lpf_effect_idx: int = -1
var _music_base_db: float = DEFAULT_MUSIC_BUS_DB
var _music_muted_by_user: bool = false

var _current_music_pitch: float = NORMAL_PITCH
var _current_lpf_hz: float = NORMAL_LPF_HZ
var _current_music_duck_db: float = 0.0

var _was_paused: bool = false
var _was_critical_hp: bool = false
var _boss_music_active: bool = false
var _last_scene_id: int = 0
var _web_audio_unlocked: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ensure_audio_buses()
	_create_audio_players()
	_connect_game_manager()
	_connect_scene_tree_ui_hooks()
	call_deferred("_sync_scene_context")


func _process(delta: float) -> void:
	_sync_scene_context()
	_update_dynamic_dsp(delta)


func _input(event: InputEvent) -> void:
	if _web_audio_unlocked or not OS.has_feature("web"):
		return
	var is_gesture: bool = false
	if event is InputEventMouseButton and (event as InputEventMouseButton).pressed:
		is_gesture = true
	elif event is InputEventKey and (event as InputEventKey).pressed:
		is_gesture = true
	if not is_gesture:
		return

	_web_audio_unlocked = true
	if _desired_bgm_id != &"" and _active_bgm_player != null and not _active_bgm_player.playing:
		var pending_track: StringName = _desired_bgm_id
		_current_bgm_id = &""
		play_bgm(pending_track, 0.25)
	if _ambience_active and _ambience_player != null and not _ambience_player.playing and _ambience_player.stream != null:
		_ambience_player.play()


func _unhandled_key_input(event: InputEvent) -> void:
	if not OS.is_debug_build():
		return
	if not (event is InputEventKey):
		return
	var key_event: InputEventKey = event as InputEventKey
	if not key_event.pressed or key_event.echo:
		return

	if key_event.keycode == KEY_F7:
		var next_exec: int = (int(executive_cue_mode) + 1) % ExecutiveCueMode.size()
		executive_cue_mode = next_exec as ExecutiveCueMode
		var exec_names: PackedStringArray = PackedStringArray(["ALERT_AND_VOICE", "ONLY_ALERT", "ONLY_VOICE"])
		print("AudioManager [Lab F7]: executive_cue_mode = %s" % exec_names[next_exec])


# =============================================================================
# API Pública
# =============================================================================

func play_sfx(event_id: StringName, custom_pitch: float = -1.0, volume_offset_db: float = 0.0) -> void:
	if not _EVENT_REGISTRY.has(event_id):
		return
	var entry: Dictionary = _EVENT_REGISTRY[event_id]

	var cooldown: float = float(entry.get("cooldown", 0.0))
	if cooldown > 0.0:
		var now_sec: float = _get_time_sec()
		var last_sec: float = float(_event_last_played_sec.get(event_id, -100.0))
		if (now_sec - last_sec) < cooldown:
			return
		_event_last_played_sec[event_id] = now_sec

	var stream: AudioStream = _resolve_stream(event_id)
	if stream == null:
		return

	var base_vol_db: float = float(entry.get("volume_db", 0.0))
	var pitch: float = custom_pitch
	if pitch <= 0.0:
		var p_min: float = float(entry.get("pitch_min", 1.0))
		var p_max: float = float(entry.get("pitch_max", 1.0))
		pitch = randf_range(p_min, p_max) if not is_equal_approx(p_min, p_max) else p_min

	var bus_name: StringName = StringName(entry.get("bus", BUS_SFX))
	if bus_name == BUS_UI and _ui_player != null:
		_ui_player.stream = stream
		_ui_player.volume_db = base_vol_db + volume_offset_db
		_ui_player.pitch_scale = pitch
		_ui_player.play()
		return

	var player: AudioStreamPlayer = _acquire_sfx_player()
	if player == null:
		return
	if event_id == &"level_complete":
		stop_bgm(0.25)
	player.stream = stream
	player.volume_db = base_vol_db + volume_offset_db
	player.pitch_scale = pitch
	player.play()


func play_voice(event_id: StringName, bypass_cooldown: bool = false) -> void:
	if _voice_player == null or not _EVENT_REGISTRY.has(event_id):
		return
	var now_sec: float = _get_time_sec()
	var entry: Dictionary = _EVENT_REGISTRY[event_id]
	if not bypass_cooldown:
		if _voice_player.playing:
			return
		if (now_sec - _last_voice_time_sec) < VOICE_COOLDOWN_SEC:
			return
		var event_cooldown: float = float(entry.get("cooldown", 0.0))
		if event_cooldown > 0.0:
			var last_ev_sec: float = float(_event_last_played_sec.get(event_id, -100.0))
			if (now_sec - last_ev_sec) < event_cooldown:
				return

	var stream: AudioStream = _resolve_voice_stream(event_id)
	if stream == null:
		return

	_last_voice_time_sec = now_sec
	_event_last_played_sec[event_id] = now_sec
	_voice_player.stream = stream
	_voice_player.volume_db = float(entry.get("volume_db", 0.0))
	_voice_player.pitch_scale = 1.0
	_voice_player.play()


func play_enemy_satisfied(enemy: Node) -> void:
	var pitch: float = 1.0
	if enemy != null:
		var lower_name: String = enemy.name.to_lower()
		if lower_name.contains("crianca"):
			pitch = 1.22
		elif lower_name.contains("tiozao"):
			pitch = 0.82
	play_sfx(&"faminto_saciado", pitch)


func play_executive_telegraph() -> void:
	if executive_cue_mode == ExecutiveCueMode.ALERT_AND_VOICE or executive_cue_mode == ExecutiveCueMode.ONLY_ALERT:
		play_sfx(&"executivo_alert")


func play_executive_dash() -> void:
	if executive_cue_mode == ExecutiveCueMode.ALERT_AND_VOICE or executive_cue_mode == ExecutiveCueMode.ONLY_VOICE:
		play_voice(&"executivo_rodizio", false)


func play_meter_full() -> void:
	play_sfx(&"meter_full")


func play_bgm(track_id: StringName, crossfade_sec: float = 0.45) -> void:
	if track_id == &"":
		stop_bgm(crossfade_sec)
		return

	_desired_bgm_id = track_id
	if _active_bgm_player == null or _inactive_bgm_player == null:
		return

	# Mantém a trilha contínua se o mesmo track_id já estiver tocando (ex.: respawn em checkpoint).
	if track_id == _current_bgm_id and _active_bgm_player.playing:
		return

	var stream: AudioStream = _resolve_stream(track_id)
	if stream == null:
		if _active_bgm_player.playing or _inactive_bgm_player.playing:
			_fade_out_bgm_players(crossfade_sec)
		_current_bgm_id = &""
		return

	_configure_stream_loop(stream)
	_kill_bgm_tween()

	var old_id: StringName = _current_bgm_id
	var old_player: AudioStreamPlayer = _active_bgm_player
	var new_player: AudioStreamPlayer = _inactive_bgm_player
	_active_bgm_player = new_player
	_inactive_bgm_player = old_player
	_current_bgm_id = track_id

	var target_db: float = 0.0
	if _EVENT_REGISTRY.has(track_id):
		var entry: Dictionary = _EVENT_REGISTRY[track_id]
		target_db = float(entry.get("volume_db", 0.0))

	var start_pos: float = 0.0
	if old_player.playing and old_player.stream != null:
		var is_turbo_pair: bool = (old_id == &"bgm_level" and track_id == &"bgm_level_turbo") or (old_id == &"bgm_level_turbo" and track_id == &"bgm_level")
		if is_turbo_pair:
			var old_len: float = old_player.stream.get_length()
			var new_len: float = stream.get_length()
			if old_len > 0.1 and new_len > 0.1:
				var ratio: float = clampf(old_player.get_playback_position() / old_len, 0.0, 0.999)
				start_pos = ratio * new_len

	new_player.stream = stream
	new_player.pitch_scale = _current_music_pitch

	if crossfade_sec <= 0.01:
		old_player.stop()
		new_player.volume_db = target_db
		new_player.play(start_pos)
		return

	var old_was_playing: bool = old_player.playing
	var old_start_lin: float = db_to_linear(old_player.volume_db) if old_was_playing else 0.0
	var target_lin: float = db_to_linear(target_db)

	new_player.volume_db = SILENT_DB
	new_player.play(start_pos)

	_bgm_tween = create_tween()
	_bgm_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_bgm_tween.tween_method(func(t: float) -> void:
		var gain_in: float = sin(t * PI * 0.5) * target_lin
		if is_instance_valid(new_player):
			new_player.volume_db = linear_to_db(maxf(gain_in, 0.0056))
		if old_was_playing and is_instance_valid(old_player) and old_player.playing:
			var gain_out: float = cos(t * PI * 0.5) * old_start_lin
			old_player.volume_db = linear_to_db(maxf(gain_out, 0.0056))
	, 0.0, 1.0, crossfade_sec)
	if old_was_playing:
		_bgm_tween.chain().tween_callback(old_player.stop)


func stop_bgm(fade_out_sec: float = 0.35) -> void:
	_current_bgm_id = &""
	_desired_bgm_id = &""
	_fade_out_bgm_players(fade_out_sec)


func set_bus_volume_linear(bus_name: StringName, linear_value: float) -> void:
	var bus_idx: int = AudioServer.get_bus_index(bus_name)
	if bus_idx == -1:
		return
	var clamped: float = clampf(linear_value, 0.0, 1.5)
	if clamped <= 0.0001:
		AudioServer.set_bus_mute(bus_idx, true)
		if bus_name == BUS_MUSIC:
			_music_muted_by_user = true
		return

	AudioServer.set_bus_mute(bus_idx, false)
	var db: float = linear_to_db(clamped)
	if bus_name == BUS_MUSIC:
		_music_muted_by_user = false
		_music_base_db = db
		AudioServer.set_bus_volume_db(bus_idx, _music_base_db + _current_music_duck_db)
	else:
		AudioServer.set_bus_volume_db(bus_idx, db)


func set_bus_gain_normalized(bus_name: StringName, norm_0_to_1: float) -> void:
	var bus_idx: int = AudioServer.get_bus_index(bus_name)
	if bus_idx == -1:
		return
	var clamped: float = clampf(norm_0_to_1, 0.0, 1.0)
	if clamped <= 0.0001:
		AudioServer.set_bus_mute(bus_idx, true)
		AudioServer.set_bus_volume_db(bus_idx, SILENT_DB)
		if bus_name == BUS_MUSIC:
			_music_muted_by_user = true
			_music_base_db = SILENT_DB
		return

	var base_default_db: float = float(_DEFAULT_BUS_DB.get(bus_name, 0.0))
	var gain_db: float = base_default_db + linear_to_db(clamped)
	AudioServer.set_bus_mute(bus_idx, false)
	if bus_name == BUS_MUSIC:
		_music_muted_by_user = false
		_music_base_db = gain_db
		AudioServer.set_bus_volume_db(bus_idx, _music_base_db + _current_music_duck_db)
	else:
		AudioServer.set_bus_volume_db(bus_idx, gain_db)


func set_bus_muted(bus_name: StringName, muted: bool) -> void:
	var bus_idx: int = AudioServer.get_bus_index(bus_name)
	if bus_idx == -1:
		return
	AudioServer.set_bus_mute(bus_idx, muted)
	if bus_name == BUS_MUSIC:
		_music_muted_by_user = muted
		if not muted:
			AudioServer.set_bus_volume_db(bus_idx, _music_base_db + _current_music_duck_db)


func is_bus_muted(bus_name: StringName) -> bool:
	var bus_idx: int = AudioServer.get_bus_index(bus_name)
	if bus_idx == -1:
		return false
	return AudioServer.is_bus_mute(bus_idx)


# =============================================================================
# Inicialização Self-Healing de Buses e Players
# =============================================================================

func _ensure_audio_buses() -> void:
	var master_idx: int = AudioServer.get_bus_index(BUS_MASTER)
	if master_idx >= 0:
		var has_limiter: bool = false
		for i: int in range(AudioServer.get_bus_effect_count(master_idx)):
			if AudioServer.get_bus_effect(master_idx, i) is AudioEffectLimiter:
				has_limiter = true
				AudioServer.set_bus_effect_enabled(master_idx, i, true)
				break
		if not has_limiter:
			var limiter := AudioEffectLimiter.new()
			limiter.ceiling_db = -0.5
			AudioServer.add_bus_effect(master_idx, limiter)

	_music_bus_idx = _ensure_bus(BUS_MUSIC, DEFAULT_MUSIC_BUS_DB, BUS_MASTER)
	_ensure_bus(BUS_SFX, DEFAULT_SFX_BUS_DB, BUS_MASTER)
	_ensure_bus(BUS_VOICE, DEFAULT_VOICE_BUS_DB, BUS_MASTER)
	_ensure_bus(BUS_UI, DEFAULT_UI_BUS_DB, BUS_MASTER)

	_music_base_db = AudioServer.get_bus_volume_db(_music_bus_idx)
	_music_muted_by_user = AudioServer.is_bus_mute(_music_bus_idx)

	_music_lpf = null
	_music_lpf_effect_idx = -1
	for i: int in range(AudioServer.get_bus_effect_count(_music_bus_idx)):
		var fx: AudioEffect = AudioServer.get_bus_effect(_music_bus_idx, i)
		if fx is AudioEffectLowPassFilter:
			_music_lpf = fx as AudioEffectLowPassFilter
			_music_lpf_effect_idx = i
			AudioServer.set_bus_effect_enabled(_music_bus_idx, i, true)
			break

	if _music_lpf == null:
		var lpf := AudioEffectLowPassFilter.new()
		lpf.cutoff_hz = NORMAL_LPF_HZ
		lpf.resonance = 0.65
		AudioServer.add_bus_effect(_music_bus_idx, lpf)
		_music_lpf = lpf
		_music_lpf_effect_idx = AudioServer.get_bus_effect_count(_music_bus_idx) - 1
		AudioServer.set_bus_effect_enabled(_music_bus_idx, _music_lpf_effect_idx, true)


func _ensure_bus(bus_name: StringName, default_volume_db: float, send_to: StringName) -> int:
	var idx: int = AudioServer.get_bus_index(bus_name)
	if idx != -1:
		return idx
	AudioServer.add_bus()
	idx = AudioServer.get_bus_count() - 1
	AudioServer.set_bus_name(idx, bus_name)
	AudioServer.set_bus_send(idx, send_to)
	AudioServer.set_bus_volume_db(idx, default_volume_db)
	return idx


func _create_audio_players() -> void:
	_bgm_a = _make_player("BGMDeckA", BUS_MUSIC)
	_bgm_b = _make_player("BGMDeckB", BUS_MUSIC)
	_active_bgm_player = _bgm_a
	_inactive_bgm_player = _bgm_b
	_bgm_a.finished.connect(_on_bgm_player_finished.bind(_bgm_a))
	_bgm_b.finished.connect(_on_bgm_player_finished.bind(_bgm_b))

	_ambience_player = _make_player("AmbiencePlayer", BUS_MUSIC)
	_ambience_player.finished.connect(_on_ambience_finished)

	_heartbeat_player = _make_player("HeartbeatPlayer", BUS_SFX)
	_heartbeat_player.finished.connect(_on_heartbeat_finished)

	_sfx_pool.clear()
	for i: int in range(SFX_POOL_SIZE):
		var sfx_player: AudioStreamPlayer = _make_player("SFXPool_%02d" % i, BUS_SFX)
		_sfx_pool.append(sfx_player)

	_voice_player = _make_player("VoicePlayer", BUS_VOICE)
	_ui_player = _make_player("UIPlayer", BUS_UI)


func _make_player(node_name: String, bus_name: StringName) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.name = node_name
	player.bus = bus_name
	player.process_mode = Node.PROCESS_MODE_ALWAYS
	player.playback_type = AudioServer.PLAYBACK_TYPE_STREAM
	add_child(player)
	return player


# =============================================================================
# Stream Resolver & Cache em RAM
# =============================================================================

func _resolve_stream(event_id: StringName) -> AudioStream:
	if _stream_cache.has(event_id):
		var cached: Variant = _stream_cache[event_id]
		return cached as AudioStream

	if not _EVENT_REGISTRY.has(event_id):
		_stream_cache[event_id] = null
		return null

	var entry: Dictionary = _EVENT_REGISTRY[event_id]
	var raw_candidates: Variant = entry.get("candidates", [])
	if raw_candidates is Array:
		var candidates: Array = raw_candidates
		for item: Variant in candidates:
			var rel_path: String = String(item)
			var full_path: String = AUDIO_BASE_DIR + rel_path
			if ResourceLoader.exists(full_path):
				var loaded: Resource = load(full_path)
				if loaded is AudioStream:
					var stream: AudioStream = loaded as AudioStream
					_stream_cache[event_id] = stream
					return stream

	_stream_cache[event_id] = null
	return null


func _resolve_voice_stream(event_id: StringName) -> AudioStream:
	if not _EVENT_REGISTRY.has(event_id):
		return null
	var entry: Dictionary = _EVENT_REGISTRY[event_id]

	var raw_variations: Variant = entry.get("variations", [])
	if raw_variations is Array:
		var variations: Array = raw_variations
		if not variations.is_empty():
			var available: Array[AudioStream] = _resolve_voice_file_list(variations)
			if not available.is_empty():
				var idx: int = int(_voice_variation_indices.get(event_id, 0)) % available.size()
				_voice_variation_indices[event_id] = (idx + 1) % available.size()
				return available[idx]

	var raw_candidates: Variant = entry.get("candidates", [])
	if raw_candidates is Array:
		var candidates: Array = raw_candidates
		for item: Variant in candidates:
			var rel_path: String = String(item)
			var stream: AudioStream = _load_cached_stream_by_rel_path(rel_path)
			if stream != null:
				return stream

	return _resolve_stream(event_id)


func _resolve_voice_file_list(variations: Array) -> Array[AudioStream]:
	var available: Array[AudioStream] = []
	for item: Variant in variations:
		var rel_path: String = String(item)
		var stream: AudioStream = _load_cached_stream_by_rel_path(rel_path)
		if stream != null:
			available.append(stream)
	return available


func _load_cached_stream_by_rel_path(rel_path: String) -> AudioStream:
	if _voice_path_cache.has(rel_path):
		var cached: Variant = _voice_path_cache[rel_path]
		return cached as AudioStream
	var full_path: String = AUDIO_BASE_DIR + rel_path
	if ResourceLoader.exists(full_path):
		var loaded: Resource = load(full_path)
		if loaded is AudioStream:
			var stream: AudioStream = loaded as AudioStream
			_voice_path_cache[rel_path] = stream
			return stream
	_voice_path_cache[rel_path] = null
	return null


func _configure_stream_loop(stream: AudioStream) -> void:
	if stream is AudioStreamOggVorbis:
		(stream as AudioStreamOggVorbis).loop = true


func _acquire_sfx_player() -> AudioStreamPlayer:
	if _sfx_pool.is_empty():
		return null
	for i: int in range(_sfx_pool.size()):
		var idx: int = (_sfx_pool_cursor + i) % _sfx_pool.size()
		var candidate: AudioStreamPlayer = _sfx_pool[idx]
		if not candidate.playing:
			_sfx_pool_cursor = (idx + 1) % _sfx_pool.size()
			return candidate
	var stolen: AudioStreamPlayer = _sfx_pool[_sfx_pool_cursor]
	_sfx_pool_cursor = (_sfx_pool_cursor + 1) % _sfx_pool.size()
	return stolen


# =============================================================================
# BGM, Ambiência e Heartbeat
# =============================================================================

func _fade_out_bgm_players(fade_out_sec: float) -> void:
	_kill_bgm_tween()
	if _bgm_a == null or _bgm_b == null:
		return
	if fade_out_sec <= 0.01:
		_stop_all_bgm_players()
		return

	var any_playing: bool = _bgm_a.playing or _bgm_b.playing
	if not any_playing:
		return

	_bgm_tween = create_tween()
	_bgm_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_bgm_tween.set_parallel(true)
	if _bgm_a.playing:
		_bgm_tween.tween_property(_bgm_a, "volume_db", SILENT_DB, fade_out_sec)
	if _bgm_b.playing:
		_bgm_tween.tween_property(_bgm_b, "volume_db", SILENT_DB, fade_out_sec)
	_bgm_tween.chain().tween_callback(_stop_all_bgm_players)


func _stop_all_bgm_players() -> void:
	if _bgm_a != null:
		_bgm_a.stop()
	if _bgm_b != null:
		_bgm_b.stop()


func _kill_bgm_tween() -> void:
	if _bgm_tween != null and _bgm_tween.is_valid():
		_bgm_tween.kill()
	_bgm_tween = null


func _on_bgm_player_finished(player: AudioStreamPlayer) -> void:
	if player == _active_bgm_player and _current_bgm_id != &"" and player.stream != null:
		player.play()


func _start_ambience(event_id: StringName) -> void:
	if _ambience_player == null:
		return
	if _ambience_active and _current_ambience_id == event_id and _ambience_player.playing:
		return
	var stream: AudioStream = _resolve_stream(event_id)
	if stream == null:
		_stop_ambience()
		return
	_configure_stream_loop(stream)
	var vol_db: float = 0.0
	if _EVENT_REGISTRY.has(event_id):
		var entry: Dictionary = _EVENT_REGISTRY[event_id]
		vol_db = float(entry.get("volume_db", -7.0))
	_current_ambience_id = event_id
	_ambience_active = true
	_ambience_player.stream = stream
	_ambience_player.volume_db = vol_db
	_ambience_player.pitch_scale = 1.0
	_ambience_player.play()


func _stop_ambience() -> void:
	_ambience_active = false
	_current_ambience_id = &""
	if _ambience_player != null and _ambience_player.playing:
		_ambience_player.stop()


func _on_ambience_finished() -> void:
	if _ambience_active and _ambience_player != null and _ambience_player.stream != null:
		_ambience_player.play()


func _start_heartbeat() -> void:
	if _heartbeat_player == null:
		return
	if _heartbeat_active and _heartbeat_player.playing:
		return
	var stream: AudioStream = _resolve_stream(&"heartbeat_low_hp")
	if stream == null:
		_heartbeat_active = false
		return
	_configure_stream_loop(stream)
	var entry: Dictionary = _EVENT_REGISTRY[&"heartbeat_low_hp"]
	_heartbeat_active = true
	_heartbeat_player.stream = stream
	_heartbeat_player.volume_db = float(entry.get("volume_db", -3.5))
	_heartbeat_player.pitch_scale = 1.0
	_heartbeat_player.play()


func _stop_heartbeat() -> void:
	_heartbeat_active = false
	if _heartbeat_player != null and _heartbeat_player.playing:
		_heartbeat_player.stop()


func _on_heartbeat_finished() -> void:
	if _heartbeat_active and _heartbeat_player != null and _heartbeat_player.stream != null:
		_heartbeat_player.play()


# =============================================================================
# Controlador Reativo de Estado, Sinais e DSP Dinâmico
# =============================================================================

func _connect_game_manager() -> void:
	var gm: Node = get_node_or_null("/root/GameManager")
	if gm == null:
		return
	if gm.has_signal("level_started"):
		gm.connect("level_started", _on_level_started)
	if gm.has_signal("health_changed"):
		gm.connect("health_changed", _on_health_changed)
	if gm.has_signal("boss_hp_changed"):
		gm.connect("boss_hp_changed", _on_boss_hp_changed)
	if gm.has_signal("boss_defeated"):
		gm.connect("boss_defeated", _on_boss_defeated)
	if gm.has_signal("player_died"):
		gm.connect("player_died", _on_player_died)
	if gm.has_signal("pastel_forte_ready"):
		gm.connect("pastel_forte_ready", _on_meter_full)
	if gm.has_signal("meter_full"):
		gm.connect("meter_full", _on_meter_full)


func _on_level_started(_level_index: int, _title: String, _clock_label: String) -> void:
	_boss_music_active = false
	_was_critical_hp = false
	_stop_ambience()
	play_bgm(&"bgm_level")


func _on_health_changed(new_hp: int, _max_hp: int) -> void:
	if new_hp == 1 and not _was_critical_hp:
		_was_critical_hp = true
		play_sfx(&"critical_alert")
	elif new_hp != 1:
		_was_critical_hp = false
		_stop_heartbeat()


func _on_boss_hp_changed(boss_hp: int, _boss_max_hp: int) -> void:
	if boss_hp > 0 and not _boss_music_active:
		_boss_music_active = true
		_start_boss_epic_transition()


func _start_boss_epic_transition() -> void:
	play_sfx(&"boss_transition")
	stop_bgm(0.32)
	var tree: SceneTree = get_tree()
	if tree == null:
		play_bgm(&"bgm_boss", 0.35)
		return
	var timer: SceneTreeTimer = tree.create_timer(0.46, true)
	timer.timeout.connect(func() -> void:
		if _boss_music_active:
			play_bgm(&"bgm_boss", 0.35)
	)


func _on_boss_defeated() -> void:
	_boss_music_active = false
	play_bgm(&"bgm_victory", 1.0)


func _on_player_died() -> void:
	_was_critical_hp = false
	_stop_heartbeat()
	play_sfx(&"player_defeat")


func _on_meter_full() -> void:
	play_meter_full()


func _sync_scene_context() -> void:
	var tree: SceneTree = get_tree()
	if tree == null or tree.current_scene == null:
		return
	var scene: Node = tree.current_scene
	var scene_id: int = scene.get_instance_id()
	if scene_id == _last_scene_id:
		return
	_last_scene_id = scene_id

	_wire_buttons_recursive(scene)

	var scene_path: String = scene.scene_file_path
	if scene_path.ends_with("main_menu.tscn"):
		_boss_music_active = false
		_was_critical_hp = false
		_stop_ambience()
		_stop_heartbeat()
		play_bgm(&"bgm_menu")
	elif scene_path.ends_with("victory_screen.tscn"):
		_boss_music_active = false
		_was_critical_hp = false
		_stop_heartbeat()
		play_bgm(&"bgm_victory")
		_start_ambience(&"amb_moenda")
	elif scene_path.ends_with("defeat_screen.tscn"):
		_boss_music_active = false
		_was_critical_hp = false
		_stop_ambience()
		_stop_heartbeat()
		stop_bgm(0.45)
		play_sfx(&"player_defeat")
	elif scene_path.contains("/levels/") or scene_path.contains("fase_"):
		_boss_music_active = false
		_stop_ambience()
		play_bgm(&"bgm_level")


func _update_dynamic_dsp(delta: float) -> void:
	var tree: SceneTree = get_tree()
	if tree == null:
		return

	var is_paused: bool = tree.paused
	if is_paused != _was_paused:
		_was_paused = is_paused
		play_sfx(&"ui_pause")

	var is_level_active: bool = false
	var current_hp: int = 5
	var current_turbo_timer: float = 0.0

	var gm: Node = get_node_or_null("/root/GameManager")
	if gm != null:
		var active_val: Variant = gm.get("is_level_active")
		if active_val is bool:
			is_level_active = bool(active_val)
		var hp_val: Variant = gm.get("hp")
		if hp_val is int:
			current_hp = int(hp_val)
		var powerup_val: Variant = gm.get("powerup_timer")
		if powerup_val is float:
			current_turbo_timer = float(powerup_val)
		var turbo_val: Variant = gm.get("turbo_timer")
		if turbo_val is float:
			current_turbo_timer = maxf(current_turbo_timer, float(turbo_val))

	var target_duck_db: float = 0.0
	var target_lpf_hz: float = NORMAL_LPF_HZ
	var target_pitch: float = NORMAL_PITCH
	var want_heartbeat: bool = false

	# Alterna suavemente entre BGM normal (108 BPM) e Turbo (142 BPM mesmo tom) com sincronia de compasso
	if not is_paused and is_level_active and not _boss_music_active:
		if current_turbo_timer > 0.0 and current_hp > 1:
			if _current_bgm_id == &"bgm_level":
				play_sfx(&"turbo_transition")
				play_bgm(&"bgm_level_turbo", 0.35)
		elif _current_bgm_id == &"bgm_level_turbo":
			play_bgm(&"bgm_level", 0.45)
	elif not is_level_active and _current_bgm_id == &"bgm_level_turbo":
		play_bgm(&"bgm_level", 0.35)

	# Prioridade DSP: Pause > 1 HP Crítico > Turbo (fallback p/ Boss) > Normal
	if is_paused:
		target_duck_db = PAUSE_DUCK_DB
		target_lpf_hz = PAUSE_LPF_HZ
		target_pitch = NORMAL_PITCH
		want_heartbeat = false
	elif is_level_active and current_hp == 1:
		target_duck_db = 0.0
		target_lpf_hz = CRITICAL_LPF_HZ
		target_pitch = CRITICAL_PITCH
		want_heartbeat = true
	elif is_level_active and current_turbo_timer > 0.0:
		target_duck_db = 0.0
		target_lpf_hz = NORMAL_LPF_HZ
		target_pitch = TURBO_PITCH if _boss_music_active else NORMAL_PITCH
		want_heartbeat = false
	else:
		target_duck_db = 0.0
		target_lpf_hz = NORMAL_LPF_HZ
		target_pitch = NORMAL_PITCH
		want_heartbeat = false

	if not is_paused and _voice_player != null and _voice_player.playing:
		target_duck_db = VOICE_DUCK_DB

	var weight: float = clampf(delta * DSP_LERP_SPEED, 0.0, 1.0)
	var pitch_speed: float = DSP_DECEL_LERP_SPEED if target_pitch < _current_music_pitch else DSP_LERP_SPEED
	var pitch_weight: float = clampf(delta * pitch_speed, 0.0, 1.0)
	var duck_speed: float = (DSP_LERP_SPEED * 1.4) if target_duck_db < _current_music_duck_db else (DSP_LERP_SPEED * 0.7)
	var duck_weight: float = clampf(delta * duck_speed, 0.0, 1.0)
	_current_music_pitch = lerpf(_current_music_pitch, target_pitch, pitch_weight)
	_current_lpf_hz = lerpf(_current_lpf_hz, target_lpf_hz, weight)
	_current_music_duck_db = lerpf(_current_music_duck_db, target_duck_db, duck_weight)

	if _bgm_a != null:
		_bgm_a.pitch_scale = _current_music_pitch
	if _bgm_b != null:
		_bgm_b.pitch_scale = _current_music_pitch
	if _music_lpf != null:
		_music_lpf.cutoff_hz = _current_lpf_hz
	if _music_bus_idx != -1 and not _music_muted_by_user and not AudioServer.is_bus_mute(_music_bus_idx):
		AudioServer.set_bus_volume_db(_music_bus_idx, _music_base_db + _current_music_duck_db)

	if want_heartbeat:
		_start_heartbeat()
	else:
		_stop_heartbeat()


# =============================================================================
# Auto-Wiring de UI (Zero-Coupling via SceneTree.node_added)
# =============================================================================

func _connect_scene_tree_ui_hooks() -> void:
	var tree: SceneTree = get_tree()
	if tree == null:
		return
	if not tree.node_added.is_connected(_on_tree_node_added):
		tree.node_added.connect(_on_tree_node_added)
	if tree.current_scene != null:
		_wire_buttons_recursive(tree.current_scene)


func _on_tree_node_added(node: Node) -> void:
	if node is BaseButton:
		_wire_button(node as BaseButton)


func _wire_buttons_recursive(root: Node) -> void:
	if root is BaseButton:
		_wire_button(root as BaseButton)
	for child: Node in root.get_children():
		_wire_buttons_recursive(child)


func _wire_button(button: BaseButton) -> void:
	if button.has_meta(BUTTON_WIRED_META):
		return
	button.set_meta(BUTTON_WIRED_META, true)

	button.mouse_entered.connect(_on_ui_button_hover)
	button.focus_entered.connect(_on_ui_button_hover)

	var is_start: bool = button.name.to_lower().contains("jogar")
	var press_event: StringName = &"ui_start_bell" if is_start else &"ui_click"
	button.pressed.connect(_on_ui_button_pressed.bind(press_event))


func _on_ui_button_hover() -> void:
	play_sfx(&"ui_hover")


func _on_ui_button_pressed(event_id: StringName) -> void:
	play_sfx(event_id)


func _get_time_sec() -> float:
	return float(Time.get_ticks_msec()) / 1000.0
