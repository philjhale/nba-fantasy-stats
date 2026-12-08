# NBA Fantasy Team Stats

A static page showing stats for three NBA Fantasy (Salary Cap Edition) teams. Terms are defined in [GLOSSARY.md](GLOSSARY.md).

## Access

<https://www.philjhale.com/nba-fantasy-stats/>

No login. The repo and the page are public, including team names, IDs and data.

## How data updates

The NBA Fantasy API can't be called from a browser (no CORS header), so the [Refresh and deploy](.github/workflows/refresh.yml) GitHub Action fetches the data and publishes it with the page ([ADR](docs/adr/0001-prefetch-data-with-github-actions.md)).

- Runs daily at 07:00 UK time, so data can be up to a day old. GitHub may start scheduled runs late.
- Also runs on every push to `main`, so merged changes publish straight away.
- To refresh now: [Actions → Refresh and deploy](https://github.com/philjhale/nba-fantasy-stats/actions/workflows/refresh.yml) → **Run workflow**.
- The page shows when it was last updated.
- If a run fails, nothing is deployed and the previous data stays up.

Repo setting required: **Settings → Pages → Source → GitHub Actions**. With "Deploy from a branch", every push to `main` replaces the site.

To change which teams are shown, edit `TEAM_IDS` in [src/fetch.py](src/fetch.py).

## Run locally

Needs Python 3, no dependencies.

```bash
python3 -m src.fetch raw && python3 -m src.transform raw site/data.json
```

```bash
python3 -m http.server 8000 --directory site
```

Then open <http://localhost:8000>.

## Tests

```bash
python3 -m unittest
```
