@tool
extends Node2D

const FACADE_DIR := "res://assets/sprites/facades/"
const BORDER_COLOR := Color(0.180, 0.133, 0.125, 1.0)
const FALLBACK_GLASS := Color(0.24, 0.38, 0.48, 1.0)

const ACCENT_LAMP := Rect2(0.0, 0.0, 24.0, 32.0)
const ACCENT_AC := Rect2(24.0, 0.0, 36.0, 32.0)
const ACCENT_PIPE := Rect2(60.0, 0.0, 16.0, 64.0)
const ACCENT_BRICK := Rect2(76.0, 0.0, 20.0, 32.0)
const ACCENT_FLOWER := Rect2(0.0, 32.0, 40.0, 32.0)
const ACCENT_PLAQUE := Rect2(40.0, 32.0, 20.0, 32.0)

@export var width: float = 320.0:
	set(value):
		width = maxf(128.0, value)
		queue_redraw()

@export var height: float = 320.0:
	set(value):
		height = maxf(128.0, value)
		queue_redraw()

@export var wall_color: Color = Color(0.92, 0.80, 0.65):
	set(value):
		wall_color = value
		queue_redraw()

@export_enum("sobrado", "comercio", "predio", "barraca_fundo") var style: String = "comercio":
	set(value):
		style = value
		queue_redraw()

var _tex_cache: Dictionary = {}


func _enter_tree() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	z_index = -5
	queue_redraw()


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	z_index = -5
	queue_redraw()


func _draw() -> void:
	match style:
		"sobrado":
			_draw_sobrado()
		"comercio":
			_draw_comercio()
		"predio":
			_draw_predio()
		"barraca_fundo":
			_draw_barraca_fundo()
		_:
			_draw_comercio()


func _get_tex(key: String) -> Texture2D:
	if _tex_cache.has(key):
		return _tex_cache[key] as Texture2D
	var path := FACADE_DIR + key + ".png"
	if ResourceLoader.exists(path):
		var tex := load(path) as Texture2D
		_tex_cache[key] = tex
		return tex
	_tex_cache[key] = null
	return null


static func _snap2(v: float) -> float:
	return roundf(v * 0.5) * 2.0


static func _mul(col: Color, factor: float) -> Color:
	return Color(
		clampf(col.r * factor, 0.0, 1.0),
		clampf(col.g * factor, 0.0, 1.0),
		clampf(col.b * factor, 0.0, 1.0),
		col.a
	)


func _draw_tiled_region(tex: Texture2D, src: Rect2, dst_pos: Vector2, dst_size: Vector2, mod: Color = Color.WHITE) -> void:
	if tex == null or dst_size.x <= 0.0 or dst_size.y <= 0.0:
		return
	var px := _snap2(dst_pos.x)
	var py := _snap2(dst_pos.y)
	var tw := _snap2(dst_size.x)
	var th := _snap2(dst_size.y)
	var sw := src.size.x
	var sh := src.size.y
	if sw <= 0.0 or sh <= 0.0:
		return
	var yy := 0.0
	while yy < th:
		var ch := minf(sh, th - yy)
		var xx := 0.0
		while xx < tw:
			var cw := minf(sw, tw - xx)
			draw_texture_rect_region(
				tex,
				Rect2(px + xx, py + yy, cw, ch),
				Rect2(src.position.x, src.position.y, cw, ch),
				mod
			)
			xx += sw
		yy += sh


func _draw_tiled(tex: Texture2D, rect: Rect2, mod: Color = Color.WHITE) -> void:
	if tex == null:
		return
	var sz := tex.get_size()
	_draw_tiled_region(tex, Rect2(Vector2.ZERO, sz), rect.position, rect.size, mod)


func _draw_3slice_h(tex: Texture2D, lw: float, rw: float, pos: Vector2, total_w: float, mod: Color = Color.WHITE) -> void:
	if tex == null:
		return
	var sz := tex.get_size()
	var sw := sz.x
	var sh := sz.y
	var px := _snap2(pos.x)
	var py := _snap2(pos.y)
	var w := maxf(lw + rw, _snap2(total_w))
	var mw := sw - lw - rw
	draw_texture_rect_region(tex, Rect2(px, py, lw, sh), Rect2(0.0, 0.0, lw, sh), mod)
	_draw_tiled_region(tex, Rect2(lw, 0.0, mw, sh), Vector2(px + lw, py), Vector2(w - lw - rw, sh), mod)
	draw_texture_rect_region(tex, Rect2(px + w - rw, py, rw, sh), Rect2(sw - rw, 0.0, rw, sh), mod)


func _draw_3slice_v(tex: Texture2D, th: float, bh: float, pos: Vector2, total_h: float, mod: Color = Color.WHITE) -> void:
	if tex == null:
		return
	var sz := tex.get_size()
	var sw := sz.x
	var sh := sz.y
	var px := _snap2(pos.x)
	var py := _snap2(pos.y)
	var h := maxf(th + bh, _snap2(total_h))
	var mh := sh - th - bh
	draw_texture_rect_region(tex, Rect2(px, py, sw, th), Rect2(0.0, 0.0, sw, th), mod)
	_draw_tiled_region(tex, Rect2(0.0, th, sw, mh), Vector2(px, py + th), Vector2(sw, h - th - bh), mod)
	draw_texture_rect_region(tex, Rect2(px, py + h - bh, sw, bh), Rect2(0.0, sh - bh, sw, bh), mod)


func _draw_9slice(tex: Texture2D, lw: float, rw: float, th: float, bh: float, rect: Rect2, mod: Color = Color.WHITE) -> void:
	if tex == null:
		return
	var sz := tex.get_size()
	var sw := sz.x
	var sh := sz.y
	var mw := sw - lw - rw
	var mh := sh - th - bh
	var px := _snap2(rect.position.x)
	var py := _snap2(rect.position.y)
	var w := maxf(lw + rw, _snap2(rect.size.x))
	var h := maxf(th + bh, _snap2(rect.size.y))
	var inner_w := w - lw - rw
	var inner_h := h - th - bh

	_draw_tiled_region(tex, Rect2(lw, th, mw, mh), Vector2(px + lw, py + th), Vector2(inner_w, inner_h), mod)
	_draw_tiled_region(tex, Rect2(lw, 0.0, mw, th), Vector2(px + lw, py), Vector2(inner_w, th), mod)
	_draw_tiled_region(tex, Rect2(lw, sh - bh, mw, bh), Vector2(px + lw, py + h - bh), Vector2(inner_w, bh), mod)
	_draw_tiled_region(tex, Rect2(0.0, th, lw, mh), Vector2(px, py + th), Vector2(lw, inner_h), mod)
	_draw_tiled_region(tex, Rect2(sw - rw, th, rw, mh), Vector2(px + w - rw, py + th), Vector2(rw, inner_h), mod)

	draw_texture_rect_region(tex, Rect2(px, py, lw, th), Rect2(0.0, 0.0, lw, th), mod)
	draw_texture_rect_region(tex, Rect2(px + w - rw, py, rw, th), Rect2(sw - rw, 0.0, rw, th), mod)
	draw_texture_rect_region(tex, Rect2(px, py + h - bh, lw, bh), Rect2(0.0, sh - bh, lw, bh), mod)
	draw_texture_rect_region(tex, Rect2(px + w - rw, py + h - bh, rw, bh), Rect2(sw - rw, sh - bh, rw, bh), mod)


func _draw_module(tex: Texture2D, pos: Vector2, mod: Color = Color.WHITE) -> void:
	if tex == null:
		return
	var sz := tex.get_size()
	draw_texture_rect(tex, Rect2(_snap2(pos.x), _snap2(pos.y), sz.x, sz.y), false, mod)


func _draw_accent(accents: Texture2D, src: Rect2, pos: Vector2, mod: Color = Color.WHITE) -> void:
	if accents == null:
		return
	draw_texture_rect_region(accents, Rect2(_snap2(pos.x), _snap2(pos.y), src.size.x, src.size.y), src, mod)


func _draw_wall_bevels(bx: float, by: float, bw: float, bh: float) -> void:
	var hi := _mul(wall_color, 1.07)
	var sh := _mul(wall_color, 0.85)
	draw_rect(Rect2(bx + 2.0, by + 2.0, 2.0, bh - 4.0), hi)
	draw_rect(Rect2(bx + bw - 4.0, by + 2.0, 2.0, bh - 4.0), sh)
	draw_rect(Rect2(bx, by, bw, 2.0), BORDER_COLOR)
	draw_rect(Rect2(bx, by + bh - 2.0, bw, 2.0), BORDER_COLOR)
	draw_rect(Rect2(bx, by, 2.0, bh), BORDER_COLOR)
	draw_rect(Rect2(bx + bw - 2.0, by, 2.0, bh), BORDER_COLOR)


func _draw_wall_body(tex_wall: Texture2D, x0: float, y_top: float, w: float, h: float) -> void:
	if tex_wall != null:
		_draw_tiled(tex_wall, Rect2(x0, y_top, w, h), wall_color)
	else:
		draw_rect(Rect2(x0, y_top, w, h), wall_color)
	var tex_plinth := _get_tex("plinth_rodape_tile")
	if tex_plinth != null and h >= 48.0:
		_draw_tiled(tex_plinth, Rect2(x0, -32.0, w, 32.0), wall_color)
	else:
		draw_rect(Rect2(x0 + 2.0, -24.0, w - 4.0, 22.0), _mul(wall_color, 0.82))
	_draw_wall_bevels(x0, y_top, w, h)


func _draw_sobrado() -> void:
	var w := _snap2(width)
	var h := _snap2(height)
	var x0 := _snap2(-w * 0.5)
	var y_top := -h
	var roof_h := 56.0
	var body_top := y_top + roof_h
	var body_h := h - roof_h

	_draw_wall_body(_get_tex("wall_stucco_tile"), x0, body_top, w, body_h)

	var belt_y := _snap2(body_top + body_h * 0.48)
	if body_h >= 216.0:
		draw_rect(Rect2(x0 + 2.0, belt_y, w - 4.0, 2.0), _mul(wall_color, 1.05))
		draw_rect(Rect2(x0 + 2.0, belt_y + 2.0, w - 4.0, 4.0), _mul(wall_color, 0.90))
		draw_rect(Rect2(x0 + 2.0, belt_y + 6.0, w - 4.0, 2.0), _mul(wall_color, 0.72))

	# Under-eave cast shadow
	draw_rect(Rect2(x0 + 2.0, body_top, w - 4.0, 6.0), _mul(wall_color, 0.66))

	var accents := _get_tex("facade_accents")
	if accents != null:
		if body_h >= 180.0:
			_draw_accent(accents, ACCENT_BRICK, Vector2(x0 + w - 42.0, body_top + 18.0))
		if w >= 260.0 and body_h >= 120.0:
			_draw_accent(accents, ACCENT_BRICK, Vector2(x0 + w * 0.5 - 12.0, -78.0))
		_draw_tiled_region(accents, ACCENT_PIPE, Vector2(x0 + w - 16.0, body_top), Vector2(16.0, maxf(0.0, body_h - 4.0)))

	# Colonial terracotta roof snapped to 16px barrel-tile pitch
	var tex_roof := _get_tex("roof_colonial")
	if tex_roof != null:
		var mid_tiles := maxi(4, int(round((w + 24.0 - 48.0) / 16.0)))
		var roof_w := 48.0 + float(mid_tiles) * 16.0
		var roof_x := _snap2(-roof_w * 0.5)
		_draw_3slice_h(tex_roof, 24.0, 24.0, Vector2(roof_x, y_top), roof_w)
	else:
		draw_rect(Rect2(x0 - 12.0, y_top, w + 24.0, roof_h), Color(0.76, 0.32, 0.18, 1.0))

	# Ground floor door & shuttered window
	var tex_door := _get_tex("door_wood")
	if tex_door != null and body_h >= 112.0:
		var door_sz := tex_door.get_size()
		var door_x := _snap2(x0 + w * 0.16) if w >= 220.0 else _snap2(-door_sz.x * 0.5)
		_draw_module(tex_door, Vector2(door_x, -door_sz.y))
		if accents != null:
			if door_x - x0 >= 28.0:
				_draw_accent(accents, ACCENT_PLAQUE, Vector2(door_x - 24.0, -86.0))
			_draw_accent(accents, ACCENT_LAMP, Vector2(door_x + door_sz.x + 4.0, -102.0))

	var tex_win := _get_tex("window_shuttered")
	if tex_win != null:
		var win_sz := tex_win.get_size()
		if w >= 220.0 and body_h >= 112.0:
			var win_x := _snap2(x0 + w * 0.72 - win_sz.x * 0.5)
			_draw_module(tex_win, Vector2(win_x, -104.0))

		# Upper floor windows
		if h >= 240.0:
			var cols := maxi(2, int(floor(w / 130.0))) if w >= 220.0 else 1
			var spacing := w / float(cols + 1)
			var upper_y := _snap2(body_top + (belt_y - body_top - win_sz.y) * 0.5)
			for i in range(cols):
				var wx := _snap2(x0 + spacing * float(i + 1) - win_sz.x * 0.5)
				_draw_module(tex_win, Vector2(wx, upper_y))
				if i == 0 and accents != null:
					_draw_accent(accents, ACCENT_FLOWER, Vector2(wx + (win_sz.x - ACCENT_FLOWER.size.x) * 0.5, upper_y + win_sz.y - 22.0))


func _draw_comercio() -> void:
	var w := _snap2(width)
	var h := _snap2(height)
	var x0 := _snap2(-w * 0.5)
	var y_top := -h

	_draw_wall_body(_get_tex("wall_stucco_tile"), x0, y_top, w, h)

	var tex_cornice := _get_tex("cornice_concrete")
	if tex_cornice != null:
		_draw_3slice_h(tex_cornice, 16.0, 16.0, Vector2(x0 - 4.0, y_top), w + 8.0, _mul(wall_color, 0.94))
	draw_rect(Rect2(x0 + 2.0, y_top + 32.0, w - 4.0, 4.0), _mul(wall_color, 0.72))

	var tex_trim := _get_tex("trim_terracotta_tile")
	if tex_trim != null:
		_draw_tiled(tex_trim, Rect2(x0, y_top + 32.0, w, 16.0))
	draw_rect(Rect2(x0 + 2.0, y_top + 46.0, w - 4.0, 4.0), _mul(wall_color, 0.75))

	var accents := _get_tex("facade_accents")
	if accents != null:
		if h >= 190.0:
			_draw_accent(accents, ACCENT_BRICK, Vector2(x0 + 30.0, y_top + 66.0))
		_draw_tiled_region(accents, ACCENT_PIPE, Vector2(x0 + 2.0, y_top + 46.0), Vector2(16.0, maxf(0.0, h - 50.0)))

	# Ground storefront
	var ground_h := _snap2(clampf(h * 0.38, 92.0, 144.0))
	if h < 190.0:
		ground_h = _snap2(maxf(72.0, h - 56.0))

	var tex_sign := _get_tex("sign_comercio")
	if tex_sign != null and h >= 190.0:
		var sign_y := -ground_h - 36.0
		_draw_3slice_h(tex_sign, 24.0, 24.0, Vector2(x0 + 12.0, sign_y), maxf(48.0, w - 24.0))
		draw_rect(Rect2(x0 + 14.0, sign_y + 32.0, maxf(0.0, w - 28.0), 4.0), _mul(wall_color, 0.72))

	var tex_shutter := _get_tex("shutter_corrugated")
	var tex_door := _get_tex("door_wood")
	var has_side_door := (w >= 210.0 and tex_door != null and ground_h >= 104.0)
	if tex_shutter != null:
		var shutter_w := _snap2(w * 0.56) if has_side_door else _snap2(w - 36.0)
		_draw_9slice(tex_shutter, 20.0, 20.0, 24.0, 24.0, Rect2(x0 + 18.0, -ground_h, shutter_w, ground_h))

	if has_side_door:
		var door_sz := tex_door.get_size()
		var door_x := _snap2(x0 + w - door_sz.x - 18.0)
		_draw_module(tex_door, Vector2(door_x, -door_sz.y))
		if accents != null:
			_draw_accent(accents, ACCENT_LAMP, Vector2(door_x - 22.0, -102.0))

	# Upper story windows
	var tex_win := _get_tex("window_comercio")
	if tex_win != null and h >= 230.0:
		var win_sz := tex_win.get_size()
		var cols := maxi(2, int(floor(w / 120.0))) if w >= 200.0 else 1
		var spacing := w / float(cols + 1)
		var upper_y := _snap2(y_top + 62.0)
		for i in range(cols):
			var wx := _snap2(x0 + spacing * float(i + 1) - win_sz.x * 0.5)
			_draw_module(tex_win, Vector2(wx, upper_y))
			if i == cols - 1 and accents != null and (wx + win_sz.x + 34.0 <= x0 + w - 4.0):
				_draw_accent(accents, ACCENT_AC, Vector2(wx + win_sz.x - 2.0, upper_y + 36.0))


func _draw_predio() -> void:
	var w := _snap2(width)
	var h := _snap2(height)
	var x0 := _snap2(-w * 0.5)
	var y_top := -h

	_draw_wall_body(_get_tex("wall_concrete_tile"), x0, y_top, w, h)

	var tex_cornice := _get_tex("cornice_concrete")
	if tex_cornice != null:
		_draw_3slice_h(tex_cornice, 16.0, 16.0, Vector2(x0 - 6.0, y_top), w + 12.0, _mul(wall_color, 0.90))
	draw_rect(Rect2(x0 + 2.0, y_top + 32.0, w - 4.0, 6.0), _mul(wall_color, 0.68))

	var accents := _get_tex("facade_accents")
	var tex_lobby := _get_tex("lobby_glass_entrance")
	var lobby_h := 100.0
	if tex_lobby != null and h >= 140.0 and w >= 140.0:
		var lobby_sz := tex_lobby.get_size()
		lobby_h = lobby_sz.y
		var lx := _snap2(-lobby_sz.x * 0.5)
		_draw_module(tex_lobby, Vector2(lx, -lobby_sz.y))
		if accents != null and w >= 200.0:
			_draw_accent(accents, ACCENT_LAMP, Vector2(lx - 26.0, -94.0))
			_draw_accent(accents, ACCENT_LAMP, Vector2(lx + lobby_sz.x + 2.0, -94.0))
	else:
		lobby_h = clampf(h * 0.24, 52.0, 100.0)
		draw_rect(Rect2(-w * 0.2, -lobby_h, w * 0.4, lobby_h), FALLBACK_GLASS)

	# Upper floors window grid
	var top_start := y_top + 44.0
	var bottom_limit := -lobby_h - 20.0
	var avail_h := bottom_limit - top_start
	var tex_win := _get_tex("window_modern")
	if tex_win != null and avail_h >= 68.0:
		var win_sz := tex_win.get_size()
		var floors := maxi(1, int(floor(avail_h / 76.0)))
		var floor_h := avail_h / float(floors)
		var cols := maxi(2, int(floor(w / 92.0))) if w >= 184.0 else 1
		var col_step := (w - 36.0) / float(cols)

		for f in range(floors):
			var fy := _snap2(top_start + floor_h * float(f))
			if f > 0:
				draw_rect(Rect2(x0 + 2.0, fy - 2.0, w - 4.0, 2.0), _mul(wall_color, 1.04))
				draw_rect(Rect2(x0 + 2.0, fy, w - 4.0, 4.0), _mul(wall_color, 0.84))
				draw_rect(Rect2(x0 + 2.0, fy + 4.0, w - 4.0, 2.0), _mul(wall_color, 0.68))
			var wy := _snap2(fy + (floor_h - win_sz.y) * 0.52)
			for c in range(cols):
				var wx := _snap2(x0 + 18.0 + col_step * (float(c) + 0.5) - win_sz.x * 0.5)
				_draw_module(tex_win, Vector2(wx, wy))
				if accents != null and ((f == 0 and c == 0) or (f == 1 and c == cols - 1)):
					_draw_accent(accents, ACCENT_AC, Vector2(wx + win_sz.x - 34.0, wy + win_sz.y - 28.0))


func _draw_barraca_fundo() -> void:
	var w := _snap2(width)
	var h := _snap2(height)
	var x0 := _snap2(-w * 0.5)
	var y_top := -h
	var awning_h := 64.0
	var post_top := y_top + awning_h - 8.0
	var post_h := maxf(32.0, -post_top)

	# Rear canvas backdrop
	var tex_bg := _get_tex("barraca_backdrop")
	if tex_bg != null:
		_draw_tiled(tex_bg, Rect2(x0 + 14.0, post_top, maxf(0.0, w - 28.0), post_h), wall_color)
	else:
		draw_rect(Rect2(x0 + 14.0, post_top, maxf(0.0, w - 28.0), post_h), _mul(wall_color, 0.90))
	draw_rect(Rect2(x0 + 14.0, post_top, maxf(0.0, w - 28.0), 10.0), _mul(wall_color, 0.68))
	draw_rect(Rect2(x0 + 12.0, post_top, 2.0, post_h), BORDER_COLOR)
	draw_rect(Rect2(x0 + w - 14.0, post_top, 2.0, post_h), BORDER_COLOR)

	# Timber support posts
	var tex_post := _get_tex("barraca_post")
	if tex_post != null:
		_draw_3slice_v(tex_post, 16.0, 16.0, Vector2(x0 + 8.0, post_top), post_h)
		_draw_3slice_v(tex_post, 16.0, 16.0, Vector2(x0 + w - 32.0, post_top), post_h)
		if w >= 400.0:
			_draw_3slice_v(tex_post, 16.0, 16.0, Vector2(-12.0, post_top), post_h)

	# Front wooden counter table
	var tex_counter := _get_tex("barraca_counter")
	if tex_counter != null and h >= 140.0:
		_draw_3slice_h(tex_counter, 24.0, 24.0, Vector2(x0 + 6.0, -80.0), maxf(48.0, w - 12.0))

	# Striped canopy roof snapped to 32px stripe-pair unit
	var tex_awning := _get_tex("barraca_awning")
	if tex_awning != null:
		var mid_pairs := maxi(2, int(round((w + 16.0 - 48.0) / 32.0)))
		var awn_w := 48.0 + float(mid_pairs) * 32.0
		var awn_x := _snap2(-awn_w * 0.5)
		_draw_3slice_h(tex_awning, 24.0, 24.0, Vector2(awn_x, y_top), awn_w)
