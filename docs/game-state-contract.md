# Game state contract

This is a logical description of the integrated runtime, not an exhaustive wire schema. Consult `RealMatch.gd`, `solo_match.gd`, `NetworkManager.gd` and `match_analysis_adapter.gd` for exact serialization.

| Field | Meaning |
|---|---|
| board | 8×8 tile grid; row then column |
| players | Two player records, IDs 1 and 2 |
| current_player_id | Active player |
| round | Current round, up to 30 |
| remaining_time | Turn countdown |
| status | Match lifecycle state |
| winner | Winning player ID or null for a draw when finished |

Tile IDs: 0 fire, 1 water, 2 nature, 3 lightning, 4 magic; -1 denotes an empty cell during resolution. UI coordinates may use Vector2i(column,row); the network bridge converts to row,column.

Player records include health, shield, mana, score and recorded statistics. The host validates actions and distributes authoritative state. Invalid swaps increment invalid attempts without consuming a turn. Completed turns equal valid swaps plus special attacks plus timeouts. Resource gains and damage statistics reflect applied changes, including caps and shield absorption.

The match analysis adapter converts finished state into the local player's perspective. The API payload is distinct from the network state; see [API contract](api-contract.md). Duration is measured locally and is not independently replay-verified. Disconnect and partial-match telemetry require further verification.
