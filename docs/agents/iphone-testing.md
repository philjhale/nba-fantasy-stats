# iPhone testing

- For changes to the site UI, verify the affected flows in Playwright WebKit with iPhone touch and viewport settings. Check narrow and wide portrait widths (375 px and 430 px) and landscape. The Tests workflow runs the fixture-backed Season standings check at all three sizes. For a local run, use the workflow’s Playwright version and WebKit install command, then run `python3 -m tests.standings_webkit`.
- For shared navigation or layout changes, check all five tabs. Switch teams, select a Gameweek in Scores, and review the Gameweek scores in Team Comparison. Use long team names, missing scores, and a full season of Gameweeks when checking tables and charts.
- Confirm text stays readable, controls are easy to tap, and the page has no horizontal overflow. Wide charts and tables should scroll inside their own panels.
- Before release, check the preview in Safari on a real iPhone when available. Try tapping controls, swiping wide content, and rotating the phone. In the PR, record which browser, viewport sizes, and device you verified and call out any checks you could not run.
