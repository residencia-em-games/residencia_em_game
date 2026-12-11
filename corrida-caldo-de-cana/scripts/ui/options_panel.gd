extends Control

signal closed()

const CHANNELS: Array[Dictionary] = [
	{"id": "master", "label": "Geral"},
	{"id": "music", "label": "Música Principal"},
	{"id": "sfx", "label": "Efeitos e Itens"},
	{"id": "voice", "label": "Vozes"},
]

const PRESETS: Array[Dictionary] = [
	{"id": "full", "label": "Completo"},
	{"id": "no_music", "label": "Sem Música"},
	{"id": "sfx_only", "label": "Só Itens"},
	{"id": "mute", "label": "Mudo"},
]

const COLOR_ACTIVE_TEXT := Color(0.102, 0.071, 0.094, 1.0)
const COLOR_NORMAL_TEXT := Color(0.969, 0.933, 0.839, 1.0)
const COLOR_UNMUTED := Color(0.55, 0.95, 0.42, 1.0)
const COLOR_MUTED := Color(1.0, 0.48, 0.42, 1.0)

var _preset_buttons: Dictionary = {}
var _channel_rows: Dictionary = {}

@onready var _preset_box: HBoxContainer = $CenterContainer/OptionsCard/WoodPanel/Margin/VBox/PresetRow
@onready var _channels_box: VBoxContainer = $CenterContainer/OptionsCard/WoodPanel/Margin/VBox/ChannelsPanel/ChannelsVBox
@onready var _btn_fullscreen: Button = $CenterContainer/OptionsCard/WoodPanel/Margin/VBox/ComfortPanel/ComfortRow/BtnFullscreen
@onready var _btn_low_hp: Button = $CenterContainer/OptionsCard/WoodPanel/Margin/VBox/ComfortPanel/ComfortRow/BtnLowHpFx
@onready var _btn_reset: Button = $CenterContainer/OptionsCard/WoodPanel/Margin/VBox/FooterRow/BtnReset
@onready var _btn_voltar: Button = $CenterContainer/OptionsCard/WoodPanel/Margin/VBox/FooterRow/BtnVoltar


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_wire_controls()

	var sm: Node = _get_settings_manager()
	if sm != null and sm.has_signal("settings_changed"):
		if not sm.is_connected("settings_changed", _refresh_ui):
			sm.connect("settings_changed", _refresh_ui)

	_refresh_ui()
	_btn_voltar.grab_focus()


func _exit_tree() -> void:
	var sm: Node = _get_settings_manager()
	if sm != null and sm.has_signal("settings_changed"):
		if sm.is_connected("settings_changed", _refresh_ui):
			sm.disconnect("settings_changed", _refresh_ui)


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		_emit_closed()


func _get_settings_manager() -> Node:
	return get_node_or_null("/root/SettingsManager")


func _wire_controls() -> void:
	for preset in PRESETS:
		var pid: String = String(preset["id"])
		var btn := _preset_box.get_node_or_null("Preset_" + pid) as Button
		if btn != null:
			_preset_buttons[pid] = btn
			btn.pressed.connect(_on_preset_pressed.bind(pid))

	for ch in CHANNELS:
		var cid: String = String(ch["id"])
		var row := _channels_box.get_node_or_null("Row_" + cid) as HBoxContainer
		if row == null:
			continue
		var btn_minus := row.get_node_or_null("BtnMinus") as Button
		var bar := row.get_node_or_null("VolBar") as ProgressBar
		var lbl_pct := row.get_node_or_null("PctLabel") as Label
		var btn_plus := row.get_node_or_null("BtnPlus") as Button
		var btn_mute := row.get_node_or_null("BtnMute") as Button
		_channel_rows[cid] = {
			"row": row,
			"minus": btn_minus,
			"bar": bar,
			"pct": lbl_pct,
			"plus": btn_plus,
			"mute": btn_mute,
		}
		if btn_minus != null:
			btn_minus.pressed.connect(_on_step_volume.bind(cid, -0.1))
		if btn_plus != null:
			btn_plus.pressed.connect(_on_step_volume.bind(cid, 0.1))
		if btn_mute != null:
			btn_mute.pressed.connect(_on_toggle_mute.bind(cid))

	_btn_fullscreen.pressed.connect(_on_fullscreen_pressed)
	_btn_low_hp.pressed.connect(_on_low_hp_pressed)
	_btn_reset.pressed.connect(_on_reset_pressed)
	_btn_voltar.pressed.connect(_emit_closed)


func _refresh_ui() -> void:
	var sm: Node = _get_settings_manager()
	if sm == null:
		return

	var active_preset: String = sm.get_preset_id() if sm.has_method("get_preset_id") else "custom"
	for pid_variant in _preset_buttons.keys():
		var pid: String = String(pid_variant)
		var btn: Button = _preset_buttons[pid] as Button
		if btn == null:
			continue
		var is_active: bool = (pid == active_preset)
		btn.theme_type_variation = &"" if is_active else &"SecondaryButton"

	var master_muted: bool = bool(sm.get("master_muted"))
	for ch in CHANNELS:
		var cid: String = String(ch["id"])
		if not _channel_rows.has(cid):
			continue
		var widgets: Dictionary = _channel_rows[cid]
		var vol: float = float(sm.get(cid + "_vol"))
		var muted: bool = bool(sm.get(cid + "_muted"))
		var effective_muted: bool = muted or (cid != "master" and master_muted)

		var bar: ProgressBar = widgets["bar"] as ProgressBar
		if bar != null:
			bar.value = roundf(vol * 100.0)
			bar.modulate = Color(0.55, 0.55, 0.58, 0.6) if effective_muted else Color.WHITE

		var pct: Label = widgets["pct"] as Label
		if pct != null:
			pct.text = "%d%%" % int(roundf(vol * 100.0))
			pct.modulate = Color(0.7, 0.7, 0.7, 0.8) if effective_muted else Color.WHITE

		var btn_mute: Button = widgets["mute"] as Button
		if btn_mute != null:
			btn_mute.text = "Mudo" if muted else "Som"
			var mute_col := COLOR_MUTED if muted else COLOR_UNMUTED
			btn_mute.add_theme_color_override("font_color", mute_col)
			btn_mute.add_theme_color_override("font_hover_color", mute_col)
			btn_mute.add_theme_color_override("font_focus_color", mute_col)
			btn_mute.add_theme_color_override("font_pressed_color", mute_col)

	var fs: bool = bool(sm.get("fullscreen"))
	_btn_fullscreen.text = "Tela: Cheia" if fs else "Tela: Janela"

	var low_hp: bool = bool(sm.get("low_hp_fx_reduced"))
	_btn_low_hp.text = "Alerta 1 Vida: Suave" if low_hp else "Alerta 1 Vida: Normal"


func _on_preset_pressed(preset_id: String) -> void:
	var sm: Node = _get_settings_manager()
	if sm != null and sm.has_method("apply_preset"):
		sm.apply_preset(preset_id)


func _on_step_volume(channel: String, delta_vol: float) -> void:
	var sm: Node = _get_settings_manager()
	if sm == null or not sm.has_method("set_channel_volume"):
		return
	var current: float = float(sm.get(channel + "_vol"))
	var next_val: float = clampf(roundf((current + delta_vol) * 10.0) / 10.0, 0.0, 1.0)
	sm.set_channel_volume(channel, next_val)


func _on_toggle_mute(channel: String) -> void:
	var sm: Node = _get_settings_manager()
	if sm == null or not sm.has_method("set_channel_muted"):
		return
	var muted: bool = bool(sm.get(channel + "_muted"))
	sm.set_channel_muted(channel, not muted)


func _on_fullscreen_pressed() -> void:
	var sm: Node = _get_settings_manager()
	if sm != null and sm.has_method("set_fullscreen"):
		sm.set_fullscreen(not bool(sm.get("fullscreen")))


func _on_low_hp_pressed() -> void:
	var sm: Node = _get_settings_manager()
	if sm != null and sm.has_method("set_low_hp_fx_reduced"):
		sm.set_low_hp_fx_reduced(not bool(sm.get("low_hp_fx_reduced")))


func _on_reset_pressed() -> void:
	var sm: Node = _get_settings_manager()
	if sm != null and sm.has_method("reset_defaults"):
		sm.reset_defaults()


func _emit_closed() -> void:
	closed.emit()
