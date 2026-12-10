@tool
extends Node2D

const OUTLINE_COLOR := Color(0.14, 0.11, 0.10, 1.0)
const GLASS_COLOR := Color(0.24, 0.38, 0.48, 1.0)
const GLASS_HIGHLIGHT := Color(0.55, 0.74, 0.82, 0.55)
const WOOD_DARK := Color(0.42, 0.25, 0.14, 1.0)
const ROOF_TERRACOTTA := Color(0.76, 0.32, 0.18, 1.0)
const SHUTTER_COLOR := Color(0.44, 0.51, 0.57, 1.0)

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


func _ready() -> void:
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


func _draw_sobrado() -> void:
	var half_w := width * 0.5
	var roof_h := clampf(height * 0.16, 28.0, 56.0)
	var body_top := -height + roof_h
	var body_rect := Rect2(-half_w, body_top, width, height - roof_h)

	_draw_filled_outlined(body_rect, wall_color, 3.0)
	# Plinth / rodapé
	draw_rect(Rect2(-half_w + 2.0, -24.0, width - 4.0, 22.0), wall_color.darkened(0.18))
	draw_line(Vector2(-half_w, -24.0), Vector2(half_w, -24.0), OUTLINE_COLOR, 2.0)

	# Colonial pitched roof
	var overhang := 12.0
	var roof_pts := PackedVector2Array([
		Vector2(-half_w - overhang, body_top + 4.0),
		Vector2(-half_w + 20.0, -height),
		Vector2(half_w - 20.0, -height),
		Vector2(half_w + overhang, body_top + 4.0),
	])
	draw_colored_polygon(roof_pts, ROOF_TERRACOTTA)
	draw_polyline(roof_pts + PackedVector2Array([roof_pts[0]]), OUTLINE_COLOR, 3.0)
	var rib_step := 24.0
	var rx := -half_w + rib_step
	while rx < half_w - 10.0:
		draw_line(Vector2(rx, -height + 2.0), Vector2(rx, body_top + 2.0), ROOF_TERRACOTTA.darkened(0.25), 2.0)
		rx += rib_step

	# Ground floor door and window
	var door_w := clampf(width * 0.22, 48.0, 72.0)
	var door_h := clampf(height * 0.34, 84.0, 116.0)
	var door_x := -half_w + width * 0.18
	_draw_door(Rect2(door_x, -door_h, door_w, door_h))

	var win_w := clampf(width * 0.22, 46.0, 68.0)
	var win_h := clampf(height * 0.22, 52.0, 76.0)
	_draw_window(Rect2(half_w - width * 0.22 - win_w * 0.5, -door_h + 6.0, win_w, win_h), true)

	# Upper floor windows
	var upper_y := body_top + (height - roof_h) * 0.18
	if height >= 220.0:
		var cols := maxi(2, int(floor(width / 130.0)))
		var spacing := width / float(cols + 1)
		for i in range(cols):
			var cx := -half_w + spacing * float(i + 1)
			_draw_window(Rect2(cx - win_w * 0.5, upper_y, win_w, win_h), true)


func _draw_comercio() -> void:
	var half_w := width * 0.5
	var parapet_h := clampf(height * 0.12, 24.0, 42.0)
	var body_rect := Rect2(-half_w, -height, width, height)

	_draw_filled_outlined(body_rect, wall_color, 3.0)

	# Platibanda / top cornice
	var top_band := Rect2(-half_w - 4.0, -height, width + 8.0, parapet_h)
	_draw_filled_outlined(top_band, wall_color.darkened(0.14), 3.0)
	draw_rect(Rect2(-half_w, -height + parapet_h - 8.0, width, 6.0), ROOF_TERRACOTTA)

	# Storefront sign / fascia band
	var ground_h := clampf(height * 0.44, 110.0, 148.0)
	var sign_h := 26.0
	var sign_rect := Rect2(-half_w + 10.0, -ground_h - sign_h - 4.0, width - 20.0, sign_h)
	_draw_filled_outlined(sign_rect, Color(0.95, 0.78, 0.25, 1.0), 2.5)

	# Corrugated shop shutter + side door
	var shutter_w := width * 0.56
	var shutter_rect := Rect2(-half_w + 16.0, -ground_h, shutter_w, ground_h)
	_draw_filled_outlined(shutter_rect, SHUTTER_COLOR, 2.5)
	var sy := -ground_h + 14.0
	while sy < -6.0:
		draw_line(Vector2(shutter_rect.position.x + 3.0, sy), Vector2(shutter_rect.end.x - 3.0, sy), SHUTTER_COLOR.darkened(0.28), 2.0)
		sy += 12.0

	var door_w := clampf(width * 0.2, 44.0, 66.0)
	var door_h := ground_h - 10.0
	_draw_door(Rect2(half_w - door_w - 18.0, -door_h, door_w, door_h))

	# Upper story windows
	if height >= 230.0:
		var win_w := clampf(width * 0.18, 44.0, 64.0)
		var win_h := clampf(height * 0.18, 48.0, 68.0)
		var upper_y := -height + parapet_h + 22.0
		var cols := maxi(2, int(floor(width / 120.0)))
		var spacing := width / float(cols + 1)
		for i in range(cols):
			var cx := -half_w + spacing * float(i + 1)
			_draw_window(Rect2(cx - win_w * 0.5, upper_y, win_w, win_h), false)


func _draw_predio() -> void:
	var half_w := width * 0.5
	var body_rect := Rect2(-half_w, -height, width, height)
	_draw_filled_outlined(body_rect, wall_color, 3.0)

	# Concrete cornice
	var cornice := Rect2(-half_w - 6.0, -height, width + 12.0, 22.0)
	_draw_filled_outlined(cornice, wall_color.darkened(0.22), 3.0)

	# Ground entrance lobby
	var lobby_h := clampf(height * 0.24, 72.0, 108.0)
	var lobby_w := clampf(width * 0.36, 76.0, 130.0)
	_draw_filled_outlined(Rect2(-lobby_w * 0.5, -lobby_h, lobby_w, lobby_h), GLASS_COLOR, 2.5)
	draw_line(Vector2(0.0, -lobby_h), Vector2(0.0, 0.0), OUTLINE_COLOR, 2.5)

	# Upper floors window grid
	var top_start := -height + 38.0
	var bottom_limit := -lobby_h - 24.0
	var available_h := bottom_limit - top_start
	if available_h > 40.0:
		var floors := maxi(1, int(floor(available_h / 76.0)))
		var floor_h := available_h / float(floors)
		var cols := maxi(2, int(floor(width / 92.0)))
		var col_step := (width - 36.0) / float(cols)
		var win_w := minf(48.0, col_step * 0.62)
		var win_h := minf(50.0, floor_h * 0.64)

		for f in range(floors):
			var wy := top_start + floor_h * float(f) + (floor_h - win_h) * 0.5
			if f > 0:
				draw_line(Vector2(-half_w + 4.0, top_start + floor_h * float(f)), Vector2(half_w - 4.0, top_start + floor_h * float(f)), wall_color.darkened(0.18), 3.0)
			for c in range(cols):
				var wx := -half_w + 18.0 + col_step * (float(c) + 0.5) - win_w * 0.5
				_draw_window(Rect2(wx, wy, win_w, win_h), false)


func _draw_barraca_fundo() -> void:
	var half_w := width * 0.5
	var roof_h := clampf(height * 0.24, 42.0, 72.0)
	var post_top := -height + roof_h

	# Back backdrop cloth
	_draw_filled_outlined(Rect2(-half_w + 12.0, post_top, width - 24.0, height - roof_h), wall_color.darkened(0.1), 2.5)

	# Wooden/metal support posts
	var post_w := 12.0
	_draw_filled_outlined(Rect2(-half_w + 8.0, post_top, post_w, height - roof_h), WOOD_DARK, 2.0)
	_draw_filled_outlined(Rect2(half_w - 8.0 - post_w, post_top, post_w, height - roof_h), WOOD_DARK, 2.0)

	# Counter table at bottom
	var counter_h := clampf(height * 0.28, 56.0, 84.0)
	_draw_filled_outlined(Rect2(-half_w + 6.0, -counter_h, width - 12.0, counter_h), Color(0.86, 0.52, 0.24, 1.0), 2.5)
	draw_rect(Rect2(-half_w + 4.0, -counter_h, width - 8.0, 14.0), Color(0.96, 0.88, 0.68, 1.0))
	draw_rect(Rect2(-half_w + 4.0, -counter_h, width - 8.0, 14.0), OUTLINE_COLOR, false, 2.0)

	# Striped canopy roof
	var stripes := maxi(4, int(floor(width / 40.0)))
	var stripe_w := (width + 16.0) / float(stripes)
	for i in range(stripes):
		var sx := -half_w - 8.0 + stripe_w * float(i)
		var col := ROOF_TERRACOTTA if i % 2 == 0 else Color(0.97, 0.94, 0.84, 1.0)
		draw_rect(Rect2(sx, -height, stripe_w + 1.0, roof_h), col)
	draw_rect(Rect2(-half_w - 8.0, -height, width + 16.0, roof_h), OUTLINE_COLOR, false, 3.0)


func _draw_window(rect: Rect2, with_shutters: bool) -> void:
	if with_shutters:
		var sh_w := rect.size.x * 0.26
		_draw_filled_outlined(Rect2(rect.position.x - sh_w, rect.position.y, sh_w, rect.size.y), WOOD_DARK, 2.0)
		_draw_filled_outlined(Rect2(rect.end.x, rect.position.y, sh_w, rect.size.y), WOOD_DARK, 2.0)

	_draw_filled_outlined(rect, GLASS_COLOR, 2.5)
	# Glass highlight diagonal
	draw_line(
		Vector2(rect.position.x + 6.0, rect.end.y - 8.0),
		Vector2(rect.end.x - 8.0, rect.position.y + 8.0),
		GLASS_HIGHLIGHT,
		4.0
	)
	# Cross muntins
	var mid_x := rect.position.x + rect.size.x * 0.5
	var mid_y := rect.position.y + rect.size.y * 0.5
	draw_line(Vector2(mid_x, rect.position.y), Vector2(mid_x, rect.end.y), OUTLINE_COLOR, 2.0)
	draw_line(Vector2(rect.position.x, mid_y), Vector2(rect.end.x, mid_y), OUTLINE_COLOR, 2.0)
	# Sill
	_draw_filled_outlined(Rect2(rect.position.x - 4.0, rect.end.y, rect.size.x + 8.0, 8.0), wall_color.lightened(0.15), 2.0)


func _draw_door(rect: Rect2) -> void:
	_draw_filled_outlined(rect, WOOD_DARK, 2.5)
	var inset := rect.grow(-6.0)
	draw_rect(inset, WOOD_DARK.lightened(0.12), false, 2.0)
	# Doorknob
	draw_circle(Vector2(rect.end.x - 10.0, rect.position.y + rect.size.y * 0.55), 3.5, Color(0.95, 0.8, 0.25, 1.0))


func _draw_filled_outlined(rect: Rect2, fill: Color, border: float) -> void:
	draw_rect(rect, fill)
	draw_rect(rect, OUTLINE_COLOR, false, border)
