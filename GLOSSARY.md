# NBA Fantasy Team Stats

Language for showing stats about a team in NBA Fantasy (Salary Cap Edition).

## Language

**Team**:
A manager's fantasy roster of 10 players, identified by a numeric ID. The API calls it an "entry".
_Avoid_: Entry, squad

**NBA team**:
A real franchise that a player plays for. Never shortened to "team".
_Avoid_: Club, team

**Gameday**:
One day of NBA games with its own lineup and score. The API calls it an "event".
_Avoid_: Event, round, day

**Gameweek**:
A run of consecutive gamedays. Weekly points are the sum of its gamedays.
_Avoid_: Week

**Lineup**:
The team's players for one gameday, split into 5 starters and 5 bench.

**Captain**:
The starter whose points are multiplied.

**Trade**:
Swapping one player out of the team for another. The API calls it a "transfer".
_Avoid_: Transfer

**Team value**:
Squad value plus bank, at the end of a gameweek.

**Value for money**:
A player's season average points divided by current price.
