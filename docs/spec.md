# Spec: version 1

Users: family members.

## Teams

| Name | ID |
|---|---|
| Penicuik Panthers | 12113 |
| Lou Lou's Legends | 37748 |
| The Lomus | 21828 |

## Page

Pick one team and see its data. No comparison between teams.

- Points per gameweek as a bar chart with an average line, plus overall rank at week end. The current gameweek is marked as in progress.
- Current lineup: starter or bench, captain, NBA team, price, last gameday points, season average, injury news.
- Trades: date, player in, player out. A plain list.

## Data and hosting

- Public repo `philjhale/nba-fantasy-stats`, published with GitHub Pages.
- GitHub Action runs daily at 07:00 UK time and on manual "Run workflow".
- A standard-library Python script fetches the data. The page is a single static file.

## API (unofficial, no login)

Base `https://nbafantasy.nba.com/api`.

| Path | Used for |
|---|---|
| `/bootstrap-static/` | gamedays, players (`elements`), NBA teams |
| `/entry/{id}/` | team name, rank |
| `/entry/{id}/history/` | points per gameday |
| `/entry/{id}/event/{gameday}/picks/` | lineup |
| `/entry/{id}/transfers/` | trades |

## To verify during the build

- Points, price, bank and value appear to be stored x10.
- Whether gameday points already deduct trade costs.
- Whether the API accepts requests from GitHub Actions runners.
