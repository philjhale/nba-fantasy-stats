"""Exercise navigation, Season standings and Player Performance at iPhone viewport sizes."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from src.transform import build_page_data

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "http://fantasy.test"


def check_player_performance(page, width):
    page.get_by_role("tab", name="Player Performance").tap()
    performance = page.get_by_role("table", name="Player Performance")
    expect(performance.get_by_role("columnheader", name="GW25 In progress")).to_be_visible()
    expect(performance.get_by_role("columnheader", name="GW1", exact=True)).to_have_count(1)
    expect(performance.get_by_role("rowheader", name="Current roster")).to_be_visible()
    expect(performance.get_by_role("rowheader", name="Former players")).to_be_visible()
    expect(performance.locator(".group th, .player-name th")).to_have_text([
        "Current roster", "Zulu Starter", "Mango Bench", "Apple Bench",
        "Former players", "Alpha Former", "Former Player",
    ])
    expect(performance.get_by_role("rowheader", name="Bench points")).to_have_count(0)
    expect(performance.get_by_text("Off roster", exact=True).first).to_be_visible()
    expect(performance.get_by_text("Unavailable", exact=True).first).to_be_visible()
    expect(performance.locator(".games.zero").first).to_have_text("0")
    bench = performance.get_by_role("cell", name="21 points counted, including doubled captain points, 7 bench points")
    expect(bench).to_have_text("21 (C) 7")
    expect(bench.locator("i")).to_have_text("7")
    expect(bench.locator("i")).to_have_css("font-style", "italic")
    headers = performance.get_by_role("columnheader")
    expect(headers.nth(1)).to_have_text("Totals")
    expect(headers.nth(2)).to_have_text("GW25 In progress")

    def total_cells(player):
        name = page.get_by_role("rowheader", name=player, exact=True)
        return performance.locator("tbody").filter(has=name).locator(".metric-row td:nth-child(2)")

    expect(total_cells("Zulu Starter")).to_have_text(["3", "28", "31.5 (C) 7"])
    expect(performance.get_by_role("cell", name="31.5 points counted, including doubled captain points, 7 bench points")).to_be_visible()
    expect(total_cells("Alpha Former")).to_have_text(["2", "16.5", "4.5 12"])
    expect(performance.get_by_role("row", name="Alpha Former Partial")).to_be_visible()
    expect(total_cells("Mango Bench").first).to_have_text("Unavailable")

    scroll = page.get_by_role("region", name="Player performance, scroll for earlier Gameweeks")
    pinned = performance.get_by_role("columnheader", name="Player / metric")
    start = pinned.bounding_box()["x"]
    scroll.evaluate("(region) => region.scrollLeft = 500")
    assert scroll.evaluate("(region) => region.scrollLeft") == 500
    assert abs(pinned.bounding_box()["x"] - start) <= 1
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.get_by_role("combobox", name="Team", exact=True).select_option(index=1)
    expect(page.get_by_text("Player performance is unavailable.")).to_be_visible()


def check_standings():
    entry = json.loads((ROOT / "tests/fixtures/entry-12113.json").read_text())
    ranked = dict(entry, leagues={"classic": [{"id": 2073, "entry_rank": 2}]})
    unranked = dict(entry, id=2, name="A Team With a Long Name for Mobile Standings")
    data = build_page_data({"12113": ranked, "2": unranked}, "2026-12-13T09:00:00Z")
    weeks = [{"gameweek": week, "in_progress": week == 25} for week in range(1, 26)]
    data["teams"][0].update(
        gameweeks=[dict(week, points=410) for week in weeks],
        breakdown=[{"gameweek": week, "points": 21, "days": [
            {"day": 1, "points": 21, "trade_cost": 0, "players": []},
        ]} for week in [24, 25]],
        performance={
            "weeks": weeks,
            "players": [
                {"name": "Zulu Starter", "current": True, "weeks": {
                    25: {"games": 2, "scored": 17.5, "counted": 21, "bench": 7, "captain_doubled": True},
                    24: {"games": 1, "scored": 10.5, "counted": 10.5, "bench": None},
                    23: {"games": 0, "scored": 0, "counted": 0, "bench": None},
                }},
                {"name": "Mango Bench", "current": True, "weeks": {
                    23: None,
                }},
                {"name": "Apple Bench", "current": True, "weeks": {}},
                {"name": "Former Player", "current": False, "weeks": {}},
                {"name": "Alpha Former", "current": False,
                 "totals": {"games": 2, "scored": 16.5, "counted": 4.5, "bench": 12, "partial": True},
                 "weeks": {5: {"games": 1, "scored": 12, "counted": 0, "bench": 12}, 4: None}},
            ],
        },
    )
    html = (ROOT / "site/index.html").read_text()

    with sync_playwright() as playwright:
        browser = playwright.webkit.launch()
        for width, height in ((375, 812), (430, 932), (812, 375)):
            with browser.new_context(
                viewport={"width": width, "height": height}, is_mobile=True, has_touch=True
            ) as context:
                page = context.new_page()
                page.route(f"{SITE_URL}/", lambda route: route.fulfill(body=html, content_type="text/html"))
                page.route(f"{SITE_URL}/data.json", lambda route: route.fulfill(json=data))
                page.goto(f"{SITE_URL}/")
                expect(page.get_by_role("heading", name=ranked["name"], exact=True)).to_be_visible()
                page.get_by_role("tab", name="Team Comparison").tap()
                standings = page.get_by_role("table", name="Season standings")
                expect(standings).to_be_visible()
                rank_row = standings.get_by_role("row").filter(
                    has=page.get_by_role("rowheader", name="Hale League rank", exact=True)
                )
                expect(rank_row.get_by_role("cell")).to_have_text(["2", "—"])
                expect(standings.get_by_role("rowheader", name="Overall rank")).to_have_count(0)
                expect(page.get_by_role("table", name="Gameweek scores")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth") <= width, (
                    f"Page overflows at {width} × {height}"
                )
                for tab in ("Overview", "Lineup", "Scores", "Next games"):
                    page.get_by_role("tab", name=tab, exact=True).tap()
                    assert page.evaluate("document.documentElement.scrollWidth") <= width, (tab, width)
                    if tab == "Scores":
                        page.get_by_role("combobox", name="Gameweek").select_option(index=1)
                        expect(page.locator("#scores")).to_be_visible()
                check_player_performance(page, width)
                print(f"Season standings and Player Performance passed at {width} × {height}")


if __name__ == "__main__":
    check_standings()
