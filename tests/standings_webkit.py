"""Exercise Season standings with fixture-backed data at iPhone viewport sizes."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from src.transform import build_page_data

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "http://fantasy.test"


def check_standings():
    entry = json.loads((ROOT / "tests/fixtures/entry-12113.json").read_text())
    ranked = dict(entry, leagues={"classic": [{"id": 2073, "entry_rank": 2}]})
    unranked = dict(entry, id=2, name="A Team With a Long Name for Mobile Standings")
    data = build_page_data({"12113": ranked, "2": unranked}, "2026-12-13T09:00:00Z")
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
                assert page.evaluate("document.documentElement.scrollWidth") <= width, (
                    f"Page overflows at {width} × {height}"
                )
                print(f"Season standings passed at {width} × {height}")


if __name__ == "__main__":
    check_standings()
