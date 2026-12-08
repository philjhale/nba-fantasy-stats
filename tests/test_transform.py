import json
import unittest
from pathlib import Path

from src.transform import build_page_data

FIX = Path(__file__).parent / "fixtures"


class BuildPageData(unittest.TestCase):
    def setUp(self):
        self.entry = json.loads((FIX / "entry-12113.json").read_text())

    def test_team_has_name_and_overall_rank(self):
        data = build_page_data({"12113": self.entry}, "2026-12-08T07:00:00Z")
        self.assertEqual(data["teams"], [{"id": 12113, "name": "Penicuik Panthers", "rank": 27247}])

    def test_records_last_updated(self):
        data = build_page_data({"12113": self.entry}, "2026-12-08T07:00:00Z")
        self.assertEqual(data["updated"], "2026-12-08T07:00:00Z")

    def test_does_not_publish_manager_personal_details(self):
        data = build_page_data({"12113": self.entry}, "x")
        self.assertNotIn("Hale", json.dumps(data))

    def test_keeps_team_order_given(self):
        other = dict(self.entry, id=2, name="B", summary_overall_rank=5)
        data = build_page_data({"12113": self.entry, "2": other}, "x")
        self.assertEqual([t["id"] for t in data["teams"]], [12113, 2])


class Lineup(unittest.TestCase):
    def setUp(self):
        load = lambda n: json.loads((FIX / n).read_text())
        data = build_page_data(
            {"12113": load("entry-12113.json")}, "x",
            bootstrap=load("bootstrap-lineup.json"),
            live=load("live-lineup.json"),
            picks={"12113": load("picks-lineup.json")},
        )
        self.lineup = data["teams"][0]["lineup"]
        self.by_name = {p["name"]: p for p in self.lineup["starters"] + self.lineup["bench"]}

    def test_splits_five_starters_from_five_bench(self):
        self.assertEqual([p["name"] for p in self.lineup["starters"]],
                         ["D.Acuff Jr.", "T.Young", "F.Wagner", "N.Jokic", "Y.Lendeborg"])
        self.assertEqual([p["name"] for p in self.lineup["bench"]],
                         ["K.George", "C.Spencer", "B.Hyland", "M.Bamba", "Q.Jackson"])

    def test_marks_only_the_captain(self):
        self.assertEqual([n for n, p in self.by_name.items() if p["captain"]], ["N.Jokic"])

    def test_shows_nba_team(self):
        self.assertEqual(self.by_name["N.Jokic"]["nba_team"], "DEN")

    def test_scales_price_and_season_average_down_from_x10(self):
        self.assertEqual(self.by_name["N.Jokic"]["price"], 22.9)
        self.assertEqual(self.by_name["N.Jokic"]["avg"], 60.6)

    def test_last_gameday_points_come_from_last_finished_gameday_live_data(self):
        self.assertEqual(self.by_name["Y.Lendeborg"]["last"], 25.0)
        self.assertEqual(self.by_name["N.Jokic"]["last"], 0.0)

    def test_injury_news_only_when_present(self):
        self.assertEqual(self.by_name["Q.Jackson"]["news"], "Foot expected back 2027-02-26")
        self.assertEqual(self.by_name["N.Jokic"]["news"], "")

    def test_team_without_lineup_inputs_has_no_lineup(self):
        data = build_page_data({"12113": json.loads((FIX / "entry-12113.json").read_text())}, "x")
        self.assertNotIn("lineup", data["teams"][0])


if __name__ == "__main__":
    unittest.main()
