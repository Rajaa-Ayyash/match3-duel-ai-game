extends TileMapLayer

const COLORS = [
	Color("#e74c3c"), Color("#3498db"), Color("#2ecc71"),
	Color("#f1c40f"), Color("#9b59b6")
]

var config: GameConfig = GameConfig.new()
var selected_cell = Vector2i(-1, -1)

func _ready():
	create_tileset()

# STEP 16: Shared board dimensions and tile size
func configure(settings: GameConfig):
	config = settings
	create_tileset()
	var board_size = Vector2(config.columns, config.rows) * config.tile_size
	var fit = minf(512.0 / board_size.x, 512.0 / board_size.y)
	scale = Vector2.ONE * minf(1.0, fit)

func create_tileset():
	clear()
	var tile_size = config.tile_size
	var new_tileset = TileSet.new()
	new_tileset.tile_size = Vector2i(tile_size, tile_size)
	var image = Image.create(tile_size * config.tile_types, tile_size, false, Image.FORMAT_RGBA8)
	image.fill(Color.TRANSPARENT)
	var outer = maxi(1, roundi(tile_size * 3.0 / 64.0))
	var inner = maxi(outer + 1, roundi(tile_size * 7.0 / 64.0))
	for i in range(config.tile_types):
		var start_x = i * tile_size
		image.fill_rect(Rect2i(start_x + outer, outer, tile_size - 2 * outer, tile_size - 2 * outer), Color("#202938"))
		image.fill_rect(Rect2i(start_x + inner, inner, tile_size - 2 * inner, tile_size - 2 * inner), COLORS[i])
	var texture = ImageTexture.create_from_image(image)
	var atlas = TileSetAtlasSource.new()
	atlas.texture = texture
	atlas.texture_region_size = Vector2i(tile_size, tile_size)
	for i in range(config.tile_types):
		atlas.create_tile(Vector2i(i, 0))
	new_tileset.add_source(atlas, 0)
	tile_set = new_tileset

func render_grid(data: Array):
	clear()
	for row in range(data.size()):
		for col in range(data[row].size()):
			var tile_type = int(data[row][col])
			if tile_type >= 0 and tile_type < config.tile_types:
				set_cell(Vector2i(col, row), 0, Vector2i(tile_type, 0))
	queue_redraw()

func select_cell(cell: Vector2i):
	selected_cell = cell
	queue_redraw()

func clear_selection():
	selected_cell = Vector2i(-1, -1)
	queue_redraw()

func _draw():
	if tile_set == null:
		return
	var size_px = config.tile_size * 58.0 / 64.0
	if cursor_cell.x >= 0 and cursor_cell.y >= 0:
		var center = map_to_local(cursor_cell)
		draw_rect(Rect2(center - Vector2.ONE * size_px / 2.0, Vector2.ONE * size_px), Color.GOLD, false, 2.0)
	if selected_cell.x >= 0 and selected_cell.y >= 0:
		var center = map_to_local(selected_cell)
		draw_rect(Rect2(center - Vector2.ONE * size_px / 2.0, Vector2.ONE * size_px), Color.WHITE, false, maxf(1.0, config.tile_size * 4.0 / 64.0))

var cursor_cell = Vector2i(-1, -1)
func set_cursor(cell: Vector2i):
	cursor_cell = cell
	queue_redraw()
