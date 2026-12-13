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

For changes that affect the site UI or how data is displayed, read the [iPhone testing guide](docs/agents/iphone-testing.md) and follow the applicable checks.

### Pull requests

When a change is ready, branch and commit, then follow the [publishing preflight](docs/agents/pr-publishing.md) before pushing and opening a PR. Do not merge.

For any visual changes, attach a screenshot to the PR description.

### UI changes

Follow the UI style rules in `CODING_STANDARDS.md` and reuse the shared styles in `site/index.html`. Review all five tabs at desktop and phone widths.
