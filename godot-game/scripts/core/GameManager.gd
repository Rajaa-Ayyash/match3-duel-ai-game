extends Node

signal match_started
signal match_finished(winner: int)
signal statistics_updated
const SAVE_PATH = "user://duel_statistics.json"
var save_path = SAVE_PATH
var total_matches: int = 0
var player1_wins: int = 0
var player2_wins: int = 0
var draws: int = 0
var current_winner: int = -1
var match_active: bool = false
var player1_score: int = 0
var player2_score: int = 0
var history: Array = []

func _ready():
	load_statistics()

func start_match():
	current_winner = -1
	match_active = true
	player1_score = 0
	player2_score = 0
	match_started.emit()

func finish_match(winner: int, report: Dictionary = {}):
	if not match_active or winner not in [-1, 0, 1]:
		return
	current_winner = winner
	match_active = false
	total_matches += 1
	if winner == 0:
		player1_wins += 1
	elif winner == 1:
		player2_wins += 1
	else:
		draws += 1
	var entry = report.duplicate(true)
	entry["winner"] = winner
	entry["finished_at"] = Time.get_datetime_string_from_system(true)
	history.append(entry)
	save_statistics()
	match_finished.emit(winner)
	statistics_updated.emit()

func update_score(player: int, score: int):
	if player == 0:
		player1_score = score
	elif player == 1:
		player2_score = score
	else:
		return
	statistics_updated.emit()

func get_statistics() -> Dictionary:
	return {"total_matches": total_matches, "player1_wins": player1_wins, "player2_wins": player2_wins, "draws": draws, "player1_score": player1_score, "player2_score": player2_score, "history": history.duplicate(true)}

func save_statistics() -> bool:
	var file = FileAccess.open(save_path + ".tmp", FileAccess.WRITE)
	if file == null:
		push_warning("Could not save match history.")
		return false
	file.store_string(JSON.stringify(get_statistics(), "\t"))
	file.close()
	var err = DirAccess.rename_absolute(ProjectSettings.globalize_path(save_path + ".tmp"), ProjectSettings.globalize_path(save_path))
	if err != OK:
		push_warning("Could not replace match history.")
		return false
	return true

func load_statistics():
	if not FileAccess.file_exists(save_path):
		return
	var file = FileAccess.open(save_path, FileAccess.READ)
	if file == null:
		return
	var data = JSON.parse_string(file.get_as_text())
	file.close()
	if not data is Dictionary:
		return
	player1_wins = maxi(0, int(data.get("player1_wins", 0)))
	player2_wins = maxi(0, int(data.get("player2_wins", 0)))
	draws = maxi(0, int(data.get("draws", 0)))
	total_matches = player1_wins + player2_wins + draws
	var saved_history = data.get("history", [])
	history = saved_history if saved_history is Array else []
	statistics_updated.emit()

func reset_statistics():
	total_matches = 0
	player1_wins = 0
	player2_wins = 0
	draws = 0
	player1_score = 0
	player2_score = 0
	current_winner = -1
	match_active = false
	history.clear()
	save_statistics()
	statistics_updated.emit()
