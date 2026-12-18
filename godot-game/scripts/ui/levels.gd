class_name Levels
extends RefCounted
## The Single Player levels, the chosen one, and the saved stars.
## To add a level, copy one block in LIST and change its values.
##
##   skill        0..1, how often the computer plays its best move
##   turn_seconds time you get for each turn
##   shield/mana  what the computer starts with
##   sky/circle   background colours of the level

const SAVE_PATH := "user://progress.cfg"

const LIST := [
	{
		"name": "Moonlit Grove", "difficulty": "Easy", "opponent": "Grove Sprite",
		"description": "A calm start. The Sprite plays without a plan.",
		"skill": 0.0, "turn_seconds": 30, "shield": 0, "mana": 0, "gem": 2,
		"sky": Color(0.04, 0.22, 0.2), "circle": Color(0.4, 1, 0.65, 0.1),
	},
	{
		"name": "Ember Keep", "difficulty": "Medium", "opponent": "Ember Knight",
		"description": "The Knight looks for strong matches. Less time to think.",
		"skill": 0.5, "turn_seconds": 20, "shield": 10, "mana": 0, "gem": 0,
		"sky": Color(0.33, 0.08, 0.07), "circle": Color(1, 0.55, 0.25, 0.11),
	},
	{
		"name": "Storm Citadel", "difficulty": "Hard", "opponent": "Storm Queen",
		"description": "The Queen rarely makes a mistake and starts with a shield.",
		"skill": 0.85, "turn_seconds": 15, "shield": 15, "mana": 0, "gem": 3,
		"sky": Color(0.07, 0.13, 0.38), "circle": Color(0.5, 0.75, 1, 0.12),
	},
]

static var current := 1  ## 1 = first level


static func info(level := current) -> Dictionary:
	return LIST[level - 1]


## Levels 1 and 2 are always open. Later levels open when you win the one before.
static func is_unlocked(level: int) -> bool:
	return level <= 2 or stars(level - 1) > 0


static func has_next() -> bool:
	return current < LIST.size() and is_unlocked(current + 1)


static func stars(level: int) -> int:
	var file := ConfigFile.new()
	file.load(SAVE_PATH)
	return file.get_value("stars", str(level), 0)


static func stars_for_health(health: int) -> int:
	return 3 if health >= 60 else (2 if health >= 30 else 1)


## Keeps the best result only.
static func save_win(level: int, earned: int) -> void:
	var file := ConfigFile.new()
	file.load(SAVE_PATH)
	if earned > int(file.get_value("stars", str(level), 0)):
		file.set_value("stars", str(level), earned)
		file.save(SAVE_PATH)


static func paint_background(background: MagicBackground, level := current) -> void:
	background.top_color = info(level)["sky"]
	background.circle_color = info(level)["circle"]


static func stars_text(count: int) -> String:
	return "★".repeat(count) + "☆".repeat(3 - count)
