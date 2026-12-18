extends RefCounted
class_name DuelTurnManager

signal turn_changed(player: int)
signal turn_expired

var config: GameConfig = GameConfig.new()
var current_player: int = 0
var starting_player: int = 0
var time_left: float = 15.0
var turn_number: int = 1
var active: bool = true

func configure(settings: GameConfig):
	config = settings
	time_left = config.turn_duration

func reset(first_player: int = 0):
	starting_player = clampi(first_player, 0, 1)
	current_player = starting_player
	time_left = config.turn_duration
	turn_number = 1
	active = true

func next_turn():
	current_player = 1 - current_player
	turn_number += 1
	time_left = config.turn_duration
	active = true
	print("Turn: ", turn_number)
	print("Current Player: ", current_player + 1)
	turn_changed.emit(current_player)

func update_timer(delta: float):
	if not active:
		return
	time_left = maxf(0.0, time_left - maxf(0.0, delta))
	if time_left <= 0.0:
		active = false
		turn_expired.emit()

func pause_timer():
	active = false

func resume_timer():
	active = time_left > 0.0

func get_current_player() -> int:
	return current_player

func get_turn_number() -> int:
	return turn_number

func get_round_number() -> int:
	return int(ceil(turn_number / 2.0))
