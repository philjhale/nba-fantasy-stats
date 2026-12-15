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

Before editing for a PR, check the push destination with `git remote get-url --push origin`. Read that repository through the GitHub connection you plan to use. For the CLI, run `gh repo view OWNER/REPO --json nameWithOwner,viewerPermission`. If the shell connection fails, check the same repository through the GitHub connector. Surface any destination, access, or upload approval blocker when it appears and continue local work while it is resolved.

When a change is ready, branch, commit, push and open a PR without asking. Do not merge.

Visual changes require a [screenshot verified in the GitHub PR description](docs/agents/pr-screenshots.md).

### UI changes

Follow the UI style rules in `CODING_STANDARDS.md` and reuse the shared styles in `site/index.html`. Review all five tabs at desktop and phone widths.
