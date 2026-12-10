# Coding standards

Read during review. Terms follow `GLOSSARY.md` (Team, Gameday, Gameweek, Lineup, Trade).

1. **Every x10 API value goes through `x10()` in `src/transform.py`.** Points, price, points_per_game, bank/value and Trade cost. Ranks are not x10. Why: a missed conversion shows a value 10 times too big on the page.
2. **Look up API data that may be missing with a default (`.get`), never a direct index.** Why: one missing player in a Team or Lineup must not fail the whole refresh.
3. **Sort API lists by `event` before taking the first or last item.** Why: the API does not guarantee order, so "last Gameday" or "latest Trade" can be wrong.

## UI style

- Keep tabs in the shared masthead, tab bar, and panel layout in `site/index.html`. Use the panel grid and spacing tokens to separate sections.
- Use the shared `.surface`, `.card`, `.metric`, and `.section-title` classes for cards and stats. Use `.table` inside `.scroll` for data tables. Add table-specific rules for data needs such as sticky player names or column alignment.
- Use the `:root` tokens for colors, spacing, and corners. Blue identifies the selected tab and is the default chart accent. Use semantic colors for projections and Trade status alongside text or symbols.
- Review shared UI changes across Overview, Lineup, Scores, Next games, and Team Comparison at desktop and phone widths. Check visible keyboard focus and keep horizontal scrolling within wide tables and charts.
