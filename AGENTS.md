## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage labels. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context. See `docs/agents/domain.md`.

### API facts

x10 values, Trade cost, last Gameday points: `docs/api-notes.md`. Read before touching `src/fetch.py` or `src/transform.py`.

### Previewing the page

Preview the page: `.claude/launch.json` config `site`; build `site/data.json` first with `python3 -m src.fetch raw && python3 -m src.transform raw site/data.json`.

### iPhone testing

- For changes to the site UI, verify the affected flows in Playwright WebKit with iPhone touch and viewport settings. Check narrow and wide portrait widths (375 px and 430 px) and landscape. Run any existing mobile checks in CI.
- For shared navigation or layout changes, check all five tabs. Switch teams, select a Gameweek in Scores, and expand the Gameweek scores in Team Comparison. Use long team names, missing scores, and a full season of Gameweeks when checking tables and charts.
- Confirm text stays readable, controls are easy to tap, and the page has no horizontal overflow. Wide charts and tables should scroll inside their own panels.
- Before release, check the preview in Safari on a real iPhone when available. Try tapping controls, swiping wide content, and rotating the phone. In the PR, record which browser, viewport sizes, and device you verified and call out any checks you could not run.

### Pull requests

When a change is ready, branch, commit, push and open a PR without asking. Do not merge.
