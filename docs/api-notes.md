# API notes

Verified against the live NBA Fantasy API.

- Stored x10: player `points`, `now_cost` (price), `points_per_game`, bank/value, transfer cost. Ranks are not scaled.
- Gameday `points` in `/entry/{id}/history/` are gross. Subtract `event_transfers_cost` to get net. Verified on Team 21828: `sum(points - event_transfers_cost) == total_points`.
- Last finished Gameday points per player: `/event/{last finished}/live/` -> `elements[].stats.total_points`. Not `elements[].event_points` (current Gameday, 0 until played).
- `/entry/{id}/history/` `current[].value` is squad value plus bank, x10. Team value per Gameweek uses the last Gameday of each Gameweek.
- `/fixtures/`: `event` is the Gameday id (can be null if unscheduled), `team_h` and `team_a` are NBA team ids. Gameday dates come from `deadline_time`, shown in US Eastern.
- Per-Gameday scores: `/entry/{id}/event/{n}/picks/` (404 before the Team existed) plus `/event/{n}/live/` `stats.total_points`. Verified: sum of player points x pick `multiplier` (Captain 2, bench 0) == gross Gameday `points`.
- Lineup uses the latest public picks for each Team. Picks can return 404 before publication. Final pick positions reflect automatic substitutions. To recover the manager's picks, swap the positions of `element_in` and `element_out` for each `automatic_subs` entry in reverse order.
