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


class PointsPerGameweek(unittest.TestCase):
    def setUp(self):
        entry = json.loads((FIX / "entry-12113.json").read_text())
        self.history = json.loads((FIX / "history-12113.json").read_text())
        self.events = json.loads((FIX / "events.json").read_text())
        self.entry = entry

    def build(self, history=None):
        data = build_page_data(
            {"12113": self.entry}, "x",
            histories={"12113": history or self.history}, events=self.events)
        return data["teams"][0]

    def test_gameweek_points_are_sum_of_gamedays_scaled_down(self):
        gws = self.build()["gameweeks"]
        self.assertEqual([g["points"] for g in gws], [583, 763, 641, 760, 814, 778, 907, 25])
        self.assertEqual([g["gameweek"] for g in gws], list(range(1, 9)))

    def test_rank_is_overall_rank_after_last_gameday_of_gameweek(self):
        gws = self.build()["gameweeks"]
        self.assertEqual([g["rank"] for g in gws][-3:], [32400, 26767, 27247])

    def test_only_unfinished_gameweek_is_in_progress(self):
        gws = self.build()["gameweeks"]
        self.assertEqual([g["in_progress"] for g in gws], [False] * 7 + [True])

    def test_average_covers_completed_gameweeks_only(self):
        self.assertEqual(self.build()["average_points"], 749.4)  # (583+763+641+760+814+778+907)/7

    def test_trade_cost_is_deducted_from_gameday_points(self):
        h = {"current": [dict(self.history["current"][0], event=1, points=1160, event_transfers_cost=600)]}
        self.assertEqual(self.build(h)["gameweeks"][0]["points"], 56.0)

    def test_average_is_none_with_no_completed_gameweek(self):
        h = {"current": self.history["current"][-1:]}
        self.assertIsNone(self.build(h)["average_points"])


if __name__ == "__main__":
    unittest.main()
