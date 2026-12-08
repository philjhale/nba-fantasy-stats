# API notes

Verified against the live NBA Fantasy API.

- Stored x10: player `points`, `now_cost` (price), `points_per_game`, bank/value, transfer cost. Ranks are not scaled.
- Gameday `points` in `/entry/{id}/history/` are gross. Subtract `event_transfers_cost` to get net. Verified on Team 21828: `sum(points - event_transfers_cost) == total_points`.
- Last finished Gameday points per player: `/event/{last finished}/live/` -> `elements[].stats.total_points`. Not `elements[].event_points` (current Gameday, 0 until played).
