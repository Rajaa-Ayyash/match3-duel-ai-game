extends Resource
class_name GameConfig
@export_group("Grid Settings")
@export var rows: int = 8
@export var columns: int = 8
@export var tile_size: int = 64
@export var tile_types: int = 5
@export_group("Combat Settings")
@export var max_health: int = 100
@export var max_shield: int = 30
@export var max_mana: int = 100
@export var damage_per_tile: int = 3
@export var score_per_tile: int = 10
@export var mana_per_tile: int = 5
@export var max_combo: int = 3
@export var max_damage_per_turn: int = 25
@export var max_match_damage: int = 25
@export_group("Turn Settings")
@export var turn_duration: float = 15.0
@export_group("Special Attack Settings")
@export var special_attack_cost: int = 50
@export var special_attack_damage: int = 25
@export_group("Match Rewards")
@export var shield_reward: int = 5
@export var healing_reward: int = 10
@export_group("Match Limits")
@export var max_rounds: int = 30
@export var animation_delay: float = 0.2
