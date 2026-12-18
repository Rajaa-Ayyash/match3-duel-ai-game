extends RefCounted
class_name DuelGameState
signal state_changed(state: int)
enum State { READY, PLAYING, SWAPPING, RESOLVING, TURN_TRANSITION, GAME_OVER }
var current_state: State = State.READY
func reset():
	current_state = State.READY
	state_changed.emit(current_state)
func change_state(new_state: State):
	if current_state == new_state:
		return
	current_state = new_state
	state_changed.emit(current_state)
func can_accept_input() -> bool:
	return current_state == State.PLAYING
func is_game_over() -> bool:
	return current_state == State.GAME_OVER
func is_busy() -> bool:
	return current_state in [State.SWAPPING, State.RESOLVING, State.TURN_TRANSITION]
func get_state_name() -> String:
	return State.keys()[current_state]
