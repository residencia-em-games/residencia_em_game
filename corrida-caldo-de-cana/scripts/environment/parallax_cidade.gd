@tool
extends Node2D

const VIEWPORT_WIDTH := 1280.0
const VIEWPORT_HEIGHT := 720.0
const GROUND_Y := 640.0
const PARALLAX_DIR := "res://assets/sprites/parallax/"
const VALID_THEMES := ["rua", "avenida", "feira", "pastelaria"]

@export_enum("rua", "avenida", "feira", "pastelaria") var theme_name: String = "rua":
	set(value):
		theme_name = value
		_apply_theme()

@onready var _sky_rect: TextureRect = $SkyLayer/SkyRect
@onready var _far_sprite: Sprite2D = $ParallaxFar/FarSprite
@onready var _mid_sprite: Sprite2D = $ParallaxMid/MidSprite

var _texture_cache: Dictionary = {}


func _ready() -> void:
	_apply_theme()


func _resolve_theme() -> String:
	return theme_name if theme_name in VALID_THEMES else "rua"


func _load_layer_texture(layer_prefix: String, resolved_theme: String) -> Texture2D:
	var key := "%s_%s" % [layer_prefix, resolved_theme]
	if _texture_cache.has(key):
		return _texture_cache[key] as Texture2D

	var path := "%s%s.png" % [PARALLAX_DIR, key]
	if ResourceLoader.exists(path):
		var tex := load(path) as Texture2D
		if tex != null:
			_texture_cache[key] = tex
			return tex
	return null


func _apply_parallax_sprite(sprite: Sprite2D, layer_prefix: String, resolved_theme: String) -> void:
	if sprite == null:
		return
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite.centered = false
	sprite.position = Vector2.ZERO
	var tex := _load_layer_texture(layer_prefix, resolved_theme)
	if tex != null:
		sprite.texture = tex


func _apply_theme() -> void:
	if not is_inside_tree():
		return

	var sky_rect := _sky_rect if _sky_rect != null else get_node_or_null("SkyLayer/SkyRect") as TextureRect
	var far_sprite := _far_sprite if _far_sprite != null else get_node_or_null("ParallaxFar/FarSprite") as Sprite2D
	var mid_sprite := _mid_sprite if _mid_sprite != null else get_node_or_null("ParallaxMid/MidSprite") as Sprite2D

	var resolved_theme := _resolve_theme()

	if sky_rect != null:
		sky_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		sky_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		sky_rect.stretch_mode = TextureRect.STRETCH_SCALE
		var sky_tex := _load_layer_texture("sky", resolved_theme)
		if sky_tex != null:
			sky_rect.texture = sky_tex

	_apply_parallax_sprite(far_sprite, "far", resolved_theme)
	_apply_parallax_sprite(mid_sprite, "mid", resolved_theme)
