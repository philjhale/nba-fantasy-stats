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

    def test_player_missing_from_live_data_scores_zero(self):
        load = lambda n: json.loads((FIX / n).read_text())
        live = load("live-lineup.json")
        live["elements"] = [e for e in live["elements"] if e["id"] != self.by_name_id("Y.Lendeborg")]
        data = build_page_data({"12113": load("entry-12113.json")}, "x", bootstrap=load("bootstrap-lineup.json"),
                               live=live, picks={"12113": load("picks-lineup.json")})
        starters = {p["name"]: p for p in data["teams"][0]["lineup"]["starters"]}
        self.assertEqual(starters["Y.Lendeborg"]["last"], 0.0)

    def by_name_id(self, web_name):
        boot = json.loads((FIX / "bootstrap-lineup.json").read_text())
        return next(e["id"] for e in boot["elements"] if e["web_name"] == web_name)

    def test_injury_news_only_when_present(self):
        self.assertEqual(self.by_name["Q.Jackson"]["news"], "Foot expected back 2027-02-26")
        self.assertEqual(self.by_name["N.Jokic"]["news"], "")

    def test_team_without_lineup_inputs_has_no_lineup(self):
        data = build_page_data({"12113": json.loads((FIX / "entry-12113.json").read_text())}, "x")
        self.assertNotIn("lineup", data["teams"][0])


class PointsPerGameweek(unittest.TestCase):
    def setUp(self):
        self.entry = json.loads((FIX / "entry-12113.json").read_text())
        self.history = json.loads((FIX / "history-12113.json").read_text())
        self.events = json.loads((FIX / "events.json").read_text())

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

    def test_total_points_sum_all_gameweeks_including_in_progress(self):
        self.assertEqual(self.build()["total_points"], 5271)  # 583+763+641+760+814+778+907+25

    def test_rank_ignores_history_order(self):
        h = {"current": list(reversed(self.history["current"]))}
        self.assertEqual([g["rank"] for g in self.build(h)["gameweeks"]][-3:], [32400, 26767, 27247])

    def test_average_is_none_with_no_completed_gameweek(self):
        h = {"current": self.history["current"][-1:]}
        self.assertIsNone(self.build(h)["average_points"])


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
