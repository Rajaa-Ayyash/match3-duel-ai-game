# Game design

Players alternate actions on a shared 8×8 elemental board. Swap adjacent tiles to form at least three identical tiles horizontally or vertically. Diagonal matches are invalid. Invalid swaps are reversed without consuming the turn or resetting its timer. Valid matches resolve cascades, gravity and refill; intersections count unique tiles. Boards are reshuffled when no valid move remains.

| Element | Color | Effect per matched tile |
|---|---|---|
| Fire | Red | 3 normal damage, shield first |
| Water | Blue | 2 shield |
| Nature | Green | 2 health restored |
| Lightning | Yellow | 2 direct health damage, bypasses shield |
| Magic | Purple | 2 mana |

Health is capped at 100, shield and mana at 30. A special attack costs 20 mana and deals 15 normal damage; it replaces the swap for that turn. Each matched tile contributes one score point. Score is not the primary victory criterion. A timeout passes the turn. The match ends at zero health or the 30-round limit; at the limit compare health, then shield, otherwise draw.

## Modes

| Level | Turn duration |
|---|---:|
| Moonlit Grove (Easy) | 30 s |
| Ember Keep (Medium) | 20 s |
| Storm Citadel (Hard) | 15 s |

Single-player uses a rule-based computer opponent, not the Lumi LLM. Winning unlocks progression; stars reflect results. Multiplayer uses a 30-second turn timer. Lumi explains rules and supported calculations without controlling moves. Timers intentionally continue while chatting in both modes. Post-match feedback is based on recorded statistics rather than live move recommendations.
