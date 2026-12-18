extends RefCounted
class_name DuelSaveManager

const PATH = "user://duel_checkpoint.cfg"
const VERSION = 1
var path = PATH

func save_match(data: Dictionary) -> bool:
	var file = ConfigFile.new()
	file.set_value("match", "version", VERSION)
	file.set_value("match", "snapshot", data)
	var err = file.save(path + ".tmp")
	if err != OK:
		return false
	return DirAccess.rename_absolute(ProjectSettings.globalize_path(path + ".tmp"), ProjectSettings.globalize_path(path)) == OK

func load_match() -> Dictionary:
	var file = ConfigFile.new()
	if file.load(path) != OK or file.get_value("match", "version", -1) != VERSION:
		return {}
	var data = file.get_value("match", "snapshot", {})
	return data if data is Dictionary else {}

func clear():
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
