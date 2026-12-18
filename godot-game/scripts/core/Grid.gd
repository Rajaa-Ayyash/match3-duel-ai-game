extends RefCounted
class_name MatchGrid

const EMPTY = -1
var config: GameConfig = GameConfig.new()
var grid: Array = []
var rng = RandomNumberGenerator.new()

func _init():
	rng.randomize()

func configure(settings: GameConfig):
	config = settings

func generate_grid():
	while true:
		grid.clear()
		for row in range(config.rows):
			var new_row: Array = []
			for col in range(config.columns):
				var options: Array[int] = []
				for tile in range(config.tile_types):
					if col >= 2 and new_row[col - 1] == tile and new_row[col - 2] == tile:
						continue
					if row >= 2 and grid[row - 1][col] == tile and grid[row - 2][col] == tile:
						continue
					options.append(tile)
				new_row.append(options[rng.randi_range(0, options.size() - 1)])
			grid.append(new_row)
		if has_possible_move():
			break

func get_grid_data() -> Array:
	return grid.duplicate(true)

func is_inside(cell: Vector2i) -> bool:
	return cell.x >= 0 and cell.x < config.columns and cell.y >= 0 and cell.y < config.rows

func are_adjacent(a: Vector2i, b: Vector2i) -> bool:
	return abs(a.x - b.x) + abs(a.y - b.y) == 1

func swap_tiles(a: Vector2i, b: Vector2i) -> bool:
	if grid.is_empty() or not is_inside(a) or not is_inside(b) or not are_adjacent(a, b):
		return false
	if grid[a.y][a.x] == EMPTY or grid[b.y][b.x] == EMPTY:
		return false
	var temp = grid[a.y][a.x]
	grid[a.y][a.x] = grid[b.y][b.x]
	grid[b.y][b.x] = temp
	return true

func find_matches() -> Array[Vector2i]:
	var matches: Array[Vector2i] = []
	if grid.is_empty():
		return matches
	for row in range(config.rows):
		for col in range(config.columns - 2):
			var tile = grid[row][col]
			if tile != EMPTY and tile == grid[row][col + 1] and tile == grid[row][col + 2]:
				for offset in range(3):
					var cell = Vector2i(col + offset, row)
					if not matches.has(cell):
						matches.append(cell)
	for col in range(config.columns):
		for row in range(config.rows - 2):
			var tile = grid[row][col]
			if tile != EMPTY and tile == grid[row + 1][col] and tile == grid[row + 2][col]:
				for offset in range(3):
					var cell = Vector2i(col, row + offset)
					if not matches.has(cell):
						matches.append(cell)
	return matches

func remove_matches(matches: Array[Vector2i]):
	for cell in matches:
		if is_inside(cell):
			grid[cell.y][cell.x] = EMPTY

func apply_gravity():
	for col in range(config.columns):
		var write_row = config.rows - 1
		for row in range(config.rows - 1, -1, -1):
			if grid[row][col] != EMPTY:
				grid[write_row][col] = grid[row][col]
				if write_row != row:
					grid[row][col] = EMPTY
				write_row -= 1
		while write_row >= 0:
			grid[write_row][col] = EMPTY
			write_row -= 1

func refill_grid():
	for row in range(config.rows):
		for col in range(config.columns):
			if grid[row][col] == EMPTY:
				grid[row][col] = rng.randi_range(0, config.tile_types - 1)

func has_possible_move() -> bool:
	if grid.is_empty():
		return false
	for row in range(config.rows):
		for col in range(config.columns):
			var a = Vector2i(col, row)
			for direction in [Vector2i.RIGHT, Vector2i.DOWN]:
				var b: Vector2i = a + direction
				if not swap_tiles(a, b):
					continue
				var matches = find_matches()
				var valid = a in matches or b in matches
				swap_tiles(a, b)
				if valid:
					return true
	return false

func test_swap(a: Vector2i, b: Vector2i) -> bool:
	if not swap_tiles(a, b):
		return false
	var matches = find_matches()
	var valid = a in matches or b in matches
	swap_tiles(a, b)
	return valid

func set_random_seed(value: int):
	rng.seed = value

func shuffle_board() -> bool:
	var pool: Array = []
	for row in grid:
		pool.append_array(row)
	if pool.size() != config.rows * config.columns or EMPTY in pool:
		return false
	var original = get_grid_data()
	for attempt in range(500):
		for i in range(pool.size() - 1, 0, -1):
			var j = rng.randi_range(0, i)
			var temp = pool[i]
			pool[i] = pool[j]
			pool[j] = temp
		for row in range(config.rows):
			for col in range(config.columns):
				grid[row][col] = pool[row * config.columns + col]
		if grid != original and find_matches().is_empty() and has_possible_move():
			return true
	grid = original
	generate_grid()
	return false

func set_grid_data(data: Array) -> bool:
	if data.size() != config.rows:
		return false
	for row in data:
		if not row is Array or row.size() != config.columns:
			return false
		for tile in row:
			if not tile is int or tile < 0 or tile >= config.tile_types:
				return false
	grid = data.duplicate(true)
	return true
