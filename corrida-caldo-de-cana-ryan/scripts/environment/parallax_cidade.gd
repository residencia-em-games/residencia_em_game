@tool
extends Node2D

const VIEWPORT_WIDTH := 1280.0
const VIEWPORT_HEIGHT := 720.0
const GROUND_Y := 640.0

@export_enum("rua", "avenida", "feira", "pastelaria") var theme_name: String = "rua":
	set(value):
		theme_name = value
		_redraw_all()

@onready var _sky_canvas: Control = $SkyLayer/SkyCanvas
@onready var _far_canvas: Node2D = $ParallaxFar/FarCanvas
@onready var _mid_canvas: Node2D = $ParallaxMid/MidCanvas


func _ready() -> void:
	_sky_canvas.draw.connect(_on_draw_sky)
	_far_canvas.draw.connect(_on_draw_far)
	_mid_canvas.draw.connect(_on_draw_mid)
	_redraw_all()


func _redraw_all() -> void:
	if _sky_canvas != null:
		_sky_canvas.queue_redraw()
	if _far_canvas != null:
		_far_canvas.queue_redraw()
	if _mid_canvas != null:
		_mid_canvas.queue_redraw()


func _get_palette() -> Dictionary:
	match theme_name:
		"avenida":
			return {
				"sky_top": Color(0.22, 0.52, 0.86, 1.0),
				"sky_bottom": Color(0.76, 0.88, 0.96, 1.0),
				"sun_pos": Vector2(980.0, 110.0),
				"sun_color": Color(1.0, 0.94, 0.65, 1.0),
				"far_color": Color(0.45, 0.56, 0.70, 0.88),
				"mid_color": Color(0.32, 0.41, 0.52, 0.92),
				"tree_color": Color(0.24, 0.52, 0.30, 1.0),
			}
		"feira":
			return {
				"sky_top": Color(0.34, 0.62, 0.86, 1.0),
				"sky_bottom": Color(0.95, 0.88, 0.72, 1.0),
				"sun_pos": Vector2(1040.0, 120.0),
				"sun_color": Color(1.0, 0.88, 0.48, 1.0),
				"far_color": Color(0.55, 0.56, 0.62, 0.75),
				"mid_color": Color(0.35, 0.38, 0.44, 0.95),
				"tree_color": Color(0.26, 0.54, 0.30, 1.0),
			}
		"pastelaria":
			return {
				"sky_top": Color(0.26, 0.48, 0.82, 1.0),
				"sky_bottom": Color(0.98, 0.82, 0.58, 1.0),
				"sun_pos": Vector2(920.0, 96.0),
				"sun_color": Color(1.0, 0.86, 0.38, 1.0),
				"far_color": Color(0.48, 0.46, 0.56, 0.85),
				"mid_color": Color(0.36, 0.32, 0.38, 0.92),
				"tree_color": Color(0.28, 0.52, 0.28, 1.0),
			}
		_:
			return {
				"sky_top": Color(0.30, 0.64, 0.92, 1.0),
				"sky_bottom": Color(0.84, 0.93, 0.96, 1.0),
				"sun_pos": Vector2(1020.0, 128.0),
				"sun_color": Color(1.0, 0.92, 0.55, 1.0),
				"far_color": Color(0.50, 0.62, 0.74, 0.85),
				"mid_color": Color(0.36, 0.45, 0.52, 0.92),
				"tree_color": Color(0.24, 0.56, 0.30, 1.0),
			}


func _on_draw_sky() -> void:
	var pal := _get_palette()
	var top_col: Color = pal["sky_top"]
	var bot_col: Color = pal["sky_bottom"]
	var steps := 18
	var band_h := VIEWPORT_HEIGHT / float(steps)
	for i in range(steps):
		var t := float(i) / float(steps - 1)
		var col := top_col.lerp(bot_col, t)
		_sky_canvas.draw_rect(Rect2(0.0, band_h * float(i), VIEWPORT_WIDTH, band_h + 2.0), col)

	# Sun + soft halo
	var sun_pos: Vector2 = pal["sun_pos"]
	var sun_col: Color = pal["sun_color"]
	_sky_canvas.draw_circle(sun_pos, 72.0, Color(sun_col.r, sun_col.g, sun_col.b, 0.22))
	_sky_canvas.draw_circle(sun_pos, 46.0, Color(sun_col.r, sun_col.g, sun_col.b, 0.45))
	_sky_canvas.draw_circle(sun_pos, 32.0, sun_col)

	# Stylized cartoon clouds
	var cloud_col := Color(1.0, 0.99, 0.96, 0.88)
	_draw_cloud(_sky_canvas, Vector2(190.0, 118.0), 1.0, cloud_col)
	_draw_cloud(_sky_canvas, Vector2(540.0, 86.0), 0.85, cloud_col)
	_draw_cloud(_sky_canvas, Vector2(810.0, 152.0), 0.75, cloud_col)
	_draw_cloud(_sky_canvas, Vector2(1140.0, 108.0), 0.95, cloud_col)


func _draw_cloud(canvas: CanvasItem, center: Vector2, scale_f: float, col: Color) -> void:
	canvas.draw_circle(center + Vector2(-28.0, 6.0) * scale_f, 22.0 * scale_f, col)
	canvas.draw_circle(center + Vector2(0.0, -6.0) * scale_f, 28.0 * scale_f, col)
	canvas.draw_circle(center + Vector2(30.0, 6.0) * scale_f, 22.0 * scale_f, col)
	canvas.draw_rect(Rect2(center + Vector2(-28.0, 4.0) * scale_f, Vector2(58.0, 24.0) * scale_f), col)


func _on_draw_far() -> void:
	var pal := _get_palette()
	var col: Color = pal["far_color"]
	var win_col := Color(1.0, 0.92, 0.65, 0.35)

	var heights: Array[float] = [140.0, 210.0, 165.0, 260.0, 185.0, 230.0, 150.0, 245.0, 195.0, 170.0]
	if theme_name == "avenida":
		heights = [220.0, 300.0, 250.0, 340.0, 210.0, 290.0, 260.0, 320.0, 240.0, 275.0]

	var count := heights.size()
	var slot_w := VIEWPORT_WIDTH / float(count)
	for i in range(count):
		var h := heights[i]
		var x := float(i) * slot_w
		var w := slot_w + 4.0
		var y := GROUND_Y - h
		_far_canvas.draw_rect(Rect2(x, y, w, h + 80.0), col)
		# Small distant roof trim
		_far_canvas.draw_rect(Rect2(x + 6.0, y - 8.0, w - 16.0, 8.0), col.darkened(0.1))
		# Subtle distant windows
		if i % 2 == 0:
			var wy := y + 20.0
			while wy < GROUND_Y - 40.0:
				_far_canvas.draw_rect(Rect2(x + 14.0, wy, 10.0, 12.0), win_col)
				_far_canvas.draw_rect(Rect2(x + w - 28.0, wy, 10.0, 12.0), win_col)
				wy += 28.0


func _on_draw_mid() -> void:
	var pal := _get_palette()
	var mid_col: Color = pal["mid_color"]
	var tree_col: Color = pal["tree_color"]

	if theme_name == "feira":
		_draw_feira_mid(mid_col)
		return

	# Low neighborhood houses / commercial silhouettes
	var blocks := [
		Rect2(20.0, GROUND_Y - 120.0, 150.0, 120.0),
		Rect2(210.0, GROUND_Y - 155.0, 175.0, 155.0),
		Rect2(450.0, GROUND_Y - 110.0, 140.0, 110.0),
		Rect2(670.0, GROUND_Y - 170.0, 180.0, 170.0),
		Rect2(920.0, GROUND_Y - 130.0, 160.0, 130.0),
		Rect2(1120.0, GROUND_Y - 145.0, 150.0, 145.0),
	]
	for b in blocks:
		_mid_canvas.draw_rect(b, mid_col)
		_mid_canvas.draw_rect(Rect2(b.position.x - 4.0, b.position.y - 10.0, b.size.x + 8.0, 10.0), mid_col.darkened(0.16))

	# Street trees
	for tx in [188.0, 622.0, 886.0]:
		_mid_canvas.draw_rect(Rect2(tx - 6.0, GROUND_Y - 72.0, 12.0, 72.0), Color(0.32, 0.22, 0.14, 1.0))
		_mid_canvas.draw_circle(Vector2(tx - 16.0, GROUND_Y - 82.0), 24.0, tree_col)
		_mid_canvas.draw_circle(Vector2(tx + 16.0, GROUND_Y - 82.0), 24.0, tree_col)
		_mid_canvas.draw_circle(Vector2(tx, GROUND_Y - 100.0), 28.0, tree_col.lightened(0.08))

	# Utility poles & sagging electrical wires
	var pole_xs: Array[float] = [80.0, 400.0, 720.0, 1040.0]
	var pole_top := GROUND_Y - 260.0
	var pole_col := Color(0.24, 0.25, 0.28, 1.0)
	for px in pole_xs:
		_mid_canvas.draw_rect(Rect2(px - 4.0, pole_top, 8.0, 260.0), pole_col)
		_mid_canvas.draw_rect(Rect2(px - 22.0, pole_top + 14.0, 44.0, 6.0), pole_col)

	var wire_col := Color(0.14, 0.15, 0.18, 0.65)
	for idx in range(pole_xs.size()):
		var x1 := pole_xs[idx]
		var x2 := pole_xs[idx + 1] if idx + 1 < pole_xs.size() else pole_xs[0] + VIEWPORT_WIDTH
		_draw_catenary_wire(_mid_canvas, Vector2(x1, pole_top + 16.0), Vector2(x2, pole_top + 16.0), 22.0, wire_col)
		_draw_catenary_wire(_mid_canvas, Vector2(x1, pole_top + 30.0), Vector2(x2, pole_top + 30.0), 28.0, wire_col)

	if theme_name == "pastelaria":
		for idx in range(pole_xs.size()):
			var x1 := pole_xs[idx]
			var x2 := pole_xs[idx + 1] if idx + 1 < pole_xs.size() else pole_xs[0] + VIEWPORT_WIDTH
			_draw_bandeirolas(_mid_canvas, x1, x2, pole_top + 48.0, 24.0)


func _draw_feira_mid(steel_col: Color) -> void:
	# Market canopy roof beams & metal pillars
	var beam_y := 56.0
	var beam_h := 22.0
	_mid_canvas.draw_rect(Rect2(0.0, beam_y, VIEWPORT_WIDTH, beam_h), steel_col)
	_mid_canvas.draw_rect(Rect2(0.0, beam_y + beam_h + 14.0, VIEWPORT_WIDTH, 8.0), steel_col.darkened(0.2))

	# Corrugated roof overhang above beam
	_mid_canvas.draw_rect(Rect2(0.0, 0.0, VIEWPORT_WIDTH, beam_y), steel_col.darkened(0.18))

	# Truss diagonals
	var tx := 0.0
	while tx < VIEWPORT_WIDTH:
		_mid_canvas.draw_line(Vector2(tx, beam_y + beam_h), Vector2(tx + 32.0, beam_y + beam_h + 14.0), steel_col.lightened(0.1), 2.5)
		_mid_canvas.draw_line(Vector2(tx + 32.0, beam_y + beam_h + 14.0), Vector2(tx + 64.0, beam_y + beam_h), steel_col.lightened(0.1), 2.5)
		tx += 64.0

	# Metal support pillars
	var pillars: Array[float] = [120.0, 440.0, 760.0, 1080.0]
	for px in pillars:
		_mid_canvas.draw_rect(Rect2(px - 8.0, beam_y, 16.0, GROUND_Y - beam_y), steel_col)
		_mid_canvas.draw_rect(Rect2(px - 14.0, GROUND_Y - 24.0, 28.0, 24.0), steel_col.darkened(0.2))

	# Colorful Brazilian festa pennants (bandeirolas)
	for i in range(pillars.size()):
		var x1 := pillars[i]
		var x2 := pillars[i + 1] if i + 1 < pillars.size() else pillars[0] + VIEWPORT_WIDTH
		_draw_bandeirolas(_mid_canvas, x1, x2, beam_y + 48.0, 28.0)


func _draw_catenary_wire(canvas: CanvasItem, p1: Vector2, p2: Vector2, sag: float, col: Color) -> void:
	var pts := PackedVector2Array()
	var segs := 10
	for i in range(segs + 1):
		var t := float(i) / float(segs)
		var pt := p1.lerp(p2, t)
		pt.y += sin(t * PI) * sag
		pts.append(pt)
	canvas.draw_polyline(pts, col, 2.0)


func _draw_bandeirolas(canvas: CanvasItem, x1: float, x2: float, y_base: float, sag: float) -> void:
	var flag_colors := [
		Color(0.15, 0.72, 0.28, 0.95),
		Color(0.96, 0.80, 0.16, 0.95),
		Color(0.88, 0.22, 0.20, 0.95),
		Color(0.18, 0.45, 0.85, 0.95),
	]
	_draw_catenary_wire(canvas, Vector2(x1, y_base), Vector2(x2, y_base), sag, Color(0.2, 0.2, 0.2, 0.8))
	var count := 9
	var span := x2 - x1
	var step := span / float(count + 1)
	for i in range(count):
		var t := float(i + 1) / float(count + 1)
		var cx := x1 + step * float(i + 1)
		var cy := y_base + sin(t * PI) * sag
		var flag_pts := PackedVector2Array([
			Vector2(cx - 10.0, cy),
			Vector2(cx + 10.0, cy),
			Vector2(cx, cy + 20.0),
		])
		canvas.draw_colored_polygon(flag_pts, flag_colors[i % flag_colors.size()])
