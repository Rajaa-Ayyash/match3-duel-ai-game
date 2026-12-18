extends RefCounted
class_name CombatSystem

signal health_changed(player: int, health: int)
signal battle_ended(winner: int)
signal shield_changed(player: int, shield: int)
signal mana_changed(player: int, mana: int)
signal score_changed(player: int, score: int)

var config: GameConfig = GameConfig.new()
var health: Array[int] = [100, 100]
var scores: Array[int] = [0, 0]
var shields: Array[int] = [0, 0]
var mana: Array[int] = [0, 0]
var game_over = false
var winner = -1

func configure(settings: GameConfig):
	config = settings

func reset():
	health = [config.max_health, config.max_health]
	scores = [0, 0]
	shields = [0, 0]
	mana = [0, 0]
	game_over = false
	winner = -1
	for player in range(2):
		health_changed.emit(player, health[player])
		shield_changed.emit(player, shields[player])
		mana_changed.emit(player, mana[player])
		score_changed.emit(player, scores[player])


func apply_match(player: int, count: int, combo: int, allowance: int = -1) -> int:
	if game_over or player < 0 or player > 1 or count < 3:
		return 0
	var multiplier = clampi(combo, 1, config.max_combo)
	var damage = mini(count * config.damage_per_tile * multiplier, config.max_match_damage)
	var budget = config.max_damage_per_turn if allowance < 0 else mini(allowance, config.max_damage_per_turn)
	damage = mini(damage, budget)
	scores[player] += count * config.score_per_tile * multiplier
	score_changed.emit(player, scores[player])
	add_mana(player, count * config.mana_per_tile)
	if count == 4:
		add_shield(player, config.shield_reward)
	elif count >= 5:
		heal_player(player, config.healing_reward)
	apply_damage(1 - player, damage)
	print("Player ", player + 1, " damage: ", damage)
	return damage

func apply_damage(player: int, damage: int):
	if game_over or player < 0 or player > 1 or damage <= 0:
		return
	var absorbed = mini(shields[player], damage)
	shields[player] -= absorbed
	shield_changed.emit(player, shields[player])
	health[player] = maxi(0, health[player] - (damage - absorbed))
	health_changed.emit(player, health[player])
	check_winner()

func add_shield(player: int, amount: int):
	if game_over or player < 0 or player > 1 or amount <= 0:
		return
	shields[player] = mini(config.max_shield, shields[player] + amount)
	shield_changed.emit(player, shields[player])

func heal_player(player: int, amount: int):
	if game_over or player < 0 or player > 1 or amount <= 0:
		return
	health[player] = mini(config.max_health, health[player] + amount)
	health_changed.emit(player, health[player])

func add_mana(player: int, amount: int):
	if game_over or player < 0 or player > 1 or amount <= 0:
		return
	mana[player] = mini(config.max_mana, mana[player] + amount)
	mana_changed.emit(player, mana[player])

func can_use_special(player: int) -> bool:
	if player < 0 or player > 1:
		return false
	return not game_over and mana[player] >= config.special_attack_cost

func use_special_attack(player: int) -> bool:
	if not can_use_special(player):
		return false
	mana[player] -= config.special_attack_cost
	mana_changed.emit(player, mana[player])
	apply_damage(1 - player, config.special_attack_damage)
	return true

func check_winner():
	if game_over:
		return
	if health[0] <= 0:
		winner = 1
	elif health[1] <= 0:
		winner = 0
	else:
		return
	game_over = true
	battle_ended.emit(winner)

func get_health(player: int) -> int:
	return health[player]

func get_score(player: int) -> int:
	return scores[player]

func get_shield(player: int) -> int:
	return shields[player]

func get_mana(player: int) -> int:
	return mana[player]

func get_winner() -> int:
	return winner

func is_game_over() -> bool:
	return game_over

func snapshot() -> Dictionary:
	return {"health": health.duplicate(), "scores": scores.duplicate(), "shields": shields.duplicate(), "mana": mana.duplicate(), "game_over": game_over, "winner": winner}

func finish_by_round_limit():
	if game_over:
		return
	if health[0] != health[1]:
		winner = 0 if health[0] > health[1] else 1
	elif shields[0] != shields[1]:
		winner = 0 if shields[0] > shields[1] else 1
	else:
		winner = -1
	game_over = true
	battle_ended.emit(winner)
