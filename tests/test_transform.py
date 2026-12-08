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


class Trades(unittest.TestCase):
    def setUp(self):
        self.entry = json.loads((FIX / "entry-12113.json").read_text())
        self.transfers = json.loads((FIX / "transfers-12113.json").read_text())
        self.bootstrap = json.loads((FIX / "bootstrap-static.json").read_text())

    def build(self, transfers):
        data = build_page_data(
            {"12113": self.entry}, "x", transfers={"12113": transfers}, bootstrap=self.bootstrap
        )
        return data["teams"][0]["trades"]

    def test_trade_has_date_and_player_names_resolved(self):
        # API order (newest first) is kept.
        self.assertEqual(
            self.build(self.transfers),
            [
                {"date": "2026-12-06", "player_in": "F.Wagner", "player_out": "J.Battle"},
                {"date": "2026-12-06", "player_in": "D.Acuff Jr.", "player_out": "T.Maxey"},
            ],
        )

    def test_date_is_uk_local_time(self):
        late = [dict(self.transfers[0], time="2026-07-01T23:30:00Z")]  # 00:30 BST on 2 July
        self.assertEqual(self.build(late)[0]["date"], "2026-07-02")

    def test_team_without_trades_has_empty_list(self):
        self.assertEqual(self.build([]), [])

    def test_unknown_player_falls_back_to_id_not_crash(self):
        odd = [dict(self.transfers[0], element_in=99999)]
        self.assertEqual(self.build(odd)[0]["player_in"], "Player 99999")


if __name__ == "__main__":
    unittest.main()
