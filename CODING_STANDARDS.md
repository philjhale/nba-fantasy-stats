# Coding standards

Read during review. Terms follow `GLOSSARY.md` (Team, Gameday, Gameweek, Lineup, Trade).

1. **Every x10 API value goes through `x10()` in `src/transform.py`.** Points, price, points_per_game, bank/value and Trade cost. Ranks are not x10. Why: a missed conversion shows a value 10 times too big on the page.
2. **Look up API data that may be missing with a default (`.get`), never a direct index.** Why: one missing player in a Team or Lineup must not fail the whole refresh.
3. **Sort API lists by `event` before taking the first or last item.** Why: the API does not guarantee order, so "last Gameday" or "latest Trade" can be wrong.
