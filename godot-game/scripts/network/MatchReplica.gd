
extends Node

@export var match_id: String = ""
@export var turn_number: int = 0
@export var remaining_time: int = 0
@export var current_player_id: int = 0
@export var match_status: String = ""


func setup(state: Dictionary) -> void:
	update_state(state)

	var config := SceneReplicationConfig.new()

	for property in [
		"match_id",
		"turn_number",
		"remaining_time",
		"current_player_id",
		"match_status"
	]:
		var path := NodePath(".:" + property)

		config.add_property(path)
		config.property_set_spawn(path, true)
		config.property_set_replication_mode(
			path,
			SceneReplicationConfig.REPLICATION_MODE_ON_CHANGE
		)

	var synchronizer := MultiplayerSynchronizer.new()

	synchronizer.name = "MultiplayerSynchronizer"
	synchronizer.root_path = NodePath("..")
	synchronizer.replication_config = config

	add_child(synchronizer)


func update_state(state: Dictionary) -> void:
	match_id = str(state.get("match_id", ""))
	turn_number = int(state.get("turn_number", 0))
	remaining_time = int(state.get("remaining_time", 0))
	current_player_id = int(state.get("current_player_id", 0))
	match_status = str(state.get("status", ""))


func get_replica_data() -> Dictionary:
	return {
		"match_id": match_id,
		"turn_number": turn_number,
		"remaining_time": remaining_time,
		"current_player_id": current_player_id,
		"status": match_status
	}
