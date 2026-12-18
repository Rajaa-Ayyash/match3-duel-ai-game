class_name GameMode
extends RefCounted
## Remembers which mode the player picked on the Mode Select screen.
## Any script can read it, e.g.:  if GameMode.current == GameMode.Mode.SINGLE_PLAYER:
##
##   SINGLE_PLAYER -> you vs the computer (phase 1)
##   TWO_PLAYERS   -> you vs a friend over the network (phase 2, Lobby screen)

enum Mode { SINGLE_PLAYER, TWO_PLAYERS }

static var current: Mode = Mode.SINGLE_PLAYER


static func opponent_name() -> String:
	return "Computer" if current == Mode.SINGLE_PLAYER else "Player 2"
