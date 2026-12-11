extends Node
## Gerenciador global de preferências de áudio, vídeo e acessibilidade.
## Configurado como Autoload "SettingsManager".

signal settings_changed()

const SETTINGS_PATH := "user://settings.cfg"

var master_vol: float = 1.0
var music_vol: float = 1.0
var sfx_vol: float = 1.0
var voice_vol: float = 1.0

var master_muted: bool = false
var music_muted: bool = false
var sfx_muted: bool = false
var voice_muted: bool = false

var fullscreen: bool = false
var low_hp_fx_reduced: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_load_settings()
	_apply_audio()
	if fullscreen:
		_apply_fullscreen()


func apply_preset(preset_id: String) -> void:
	match preset_id:
		"full":
			master_muted = false
			music_muted = false
			sfx_muted = false
			voice_muted = false
		"no_music":
			master_muted = false
			music_muted = true
			sfx_muted = false
			voice_muted = false
		"sfx_only":
			master_muted = false
			music_muted = true
			sfx_muted = false
			voice_muted = true
		"mute":
			master_muted = true
		_:
			return
	_apply_audio()
	_save_settings()
	settings_changed.emit()


func get_preset_id() -> String:
	if master_muted:
		return "mute"
	if not music_muted and not sfx_muted and not voice_muted:
		return "full"
	if music_muted and not sfx_muted and not voice_muted:
		return "no_music"
	if music_muted and not sfx_muted and voice_muted:
		return "sfx_only"
	return "custom"


func set_channel_volume(channel: String, value: float) -> void:
	var clamped: float = clampf(value, 0.0, 1.0)
	match channel:
		"master":
			master_vol = clamped
		"music":
			music_vol = clamped
		"sfx":
			sfx_vol = clamped
		"voice":
			voice_vol = clamped
		_:
			return
	_apply_audio()
	_save_settings()
	settings_changed.emit()


func set_channel_muted(channel: String, muted: bool) -> void:
	match channel:
		"master":
			master_muted = muted
		"music":
			music_muted = muted
		"sfx":
			sfx_muted = muted
		"voice":
			voice_muted = muted
		_:
			return
	_apply_audio()
	_save_settings()
	settings_changed.emit()


func set_fullscreen(enabled: bool) -> void:
	fullscreen = enabled
	_apply_fullscreen()
	_save_settings()
	settings_changed.emit()


func set_low_hp_fx_reduced(reduced: bool) -> void:
	low_hp_fx_reduced = reduced
	_save_settings()
	settings_changed.emit()


func reset_defaults() -> void:
	master_vol = 1.0
	music_vol = 1.0
	sfx_vol = 1.0
	voice_vol = 1.0
	master_muted = false
	music_muted = false
	sfx_muted = false
	voice_muted = false
	fullscreen = false
	low_hp_fx_reduced = false
	_apply_audio()
	_apply_fullscreen()
	_save_settings()
	settings_changed.emit()


func _apply_audio() -> void:
	var am: Node = get_node_or_null("/root/AudioManager")
	if am == null:
		return
	_apply_bus(am, &"Master", master_vol, master_muted)
	_apply_bus(am, &"Music", music_vol, music_muted)
	_apply_bus(am, &"SFX", sfx_vol, sfx_muted)
	_apply_bus(am, &"UI", sfx_vol, sfx_muted)
	_apply_bus(am, &"Voice", voice_vol, voice_muted)


func _apply_bus(am: Node, bus_name: StringName, vol: float, muted: bool) -> void:
	if am.has_method("set_bus_gain_normalized"):
		am.set_bus_gain_normalized(bus_name, vol)
	if am.has_method("set_bus_muted"):
		am.set_bus_muted(bus_name, muted)


func _apply_fullscreen() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var target_mode: DisplayServer.WindowMode = (
		DisplayServer.WINDOW_MODE_FULLSCREEN
		if fullscreen
		else DisplayServer.WINDOW_MODE_WINDOWED
	)
	if DisplayServer.window_get_mode() != target_mode:
		DisplayServer.window_set_mode(target_mode)


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	var err: Error = cfg.load(SETTINGS_PATH)
	if err != OK:
		return
	master_vol = clampf(float(cfg.get_value("audio", "master_vol", 1.0)), 0.0, 1.0)
	music_vol = clampf(float(cfg.get_value("audio", "music_vol", 1.0)), 0.0, 1.0)
	sfx_vol = clampf(float(cfg.get_value("audio", "sfx_vol", 1.0)), 0.0, 1.0)
	voice_vol = clampf(float(cfg.get_value("audio", "voice_vol", 1.0)), 0.0, 1.0)
	master_muted = bool(cfg.get_value("audio", "master_muted", false))
	music_muted = bool(cfg.get_value("audio", "music_muted", false))
	sfx_muted = bool(cfg.get_value("audio", "sfx_muted", false))
	voice_muted = bool(cfg.get_value("audio", "voice_muted", false))
	fullscreen = bool(cfg.get_value("display", "fullscreen", false))
	low_hp_fx_reduced = bool(cfg.get_value("comfort", "low_hp_fx_reduced", false))


func _save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "master_vol", master_vol)
	cfg.set_value("audio", "music_vol", music_vol)
	cfg.set_value("audio", "sfx_vol", sfx_vol)
	cfg.set_value("audio", "voice_vol", voice_vol)
	cfg.set_value("audio", "master_muted", master_muted)
	cfg.set_value("audio", "music_muted", music_muted)
	cfg.set_value("audio", "sfx_muted", sfx_muted)
	cfg.set_value("audio", "voice_muted", voice_muted)
	cfg.set_value("display", "fullscreen", fullscreen)
	cfg.set_value("comfort", "low_hp_fx_reduced", low_hp_fx_reduced)
	var err: Error = cfg.save(SETTINGS_PATH)
	if err != OK:
		push_warning("SettingsManager: failed to save settings (%s)" % error_string(err))
