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
        self.assertEqual(data["teams"], [
            {"id": 12113, "name": "Penicuik Panthers", "rank": 27247, "hale_league_rank": None}
        ])

    def test_uses_hale_league_entry_rank(self):
        entry = dict(self.entry, leagues={"classic": [
            {"id": 430, "entry_rank": 27247},
            {"id": 2073, "entry_rank": 2},
        ]})
        data = build_page_data({"12113": entry}, "x")
        self.assertEqual(data["teams"][0]["hale_league_rank"], 2)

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

    def test_restores_manager_picks_after_automatic_substitutions(self):
        load = lambda n: json.loads((FIX / n).read_text())
        picks = load("picks-lineup.json")
        by_id = {p["element"]: p for p in picks["picks"]}
        picks["automatic_subs"] = []
        for starter, bench in [("T.Young", "C.Spencer"), ("N.Jokic", "M.Bamba")]:
            outgoing, incoming = by_id[self.by_name_id(starter)], by_id[self.by_name_id(bench)]
            outgoing["position"], incoming["position"] = incoming["position"], outgoing["position"]
            outgoing["multiplier"], incoming["multiplier"] = 0, 1
            picks["automatic_subs"].append({"element_in": incoming["element"], "element_out": outgoing["element"]})
        original = json.dumps(picks)

        data = build_page_data({"12113": load("entry-12113.json")}, "x", bootstrap=load("bootstrap-lineup.json"),
                               live=load("live-lineup.json"), picks={"12113": picks})

        self.assertEqual(data["teams"][0]["lineup"], self.lineup)
        self.assertEqual(json.dumps(picks), original)  # Scores still needs the final positions and multipliers.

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


def gameday_events():
    return [
        {"id": 1, "name": "Gameweek 1 - Day 1", "finished": True},
        {"id": 2, "name": "Gameweek 1 - Day 2", "finished": True},
        {"id": 3, "name": "Gameweek 2 - Day 1", "finished": True},
        {"id": 4, "name": "Gameweek 2 - Day 2", "finished": False},
    ]


def day(event, points, cost=0, value=1000):
    return {"event": event, "points": points, "event_transfers_cost": cost, "value": value}


class Records(unittest.TestCase):
    def build(self, rows):
        entry = json.loads((FIX / "entry-12113.json").read_text())
        data = build_page_data({"12113": entry}, "x", histories={"12113": {"current": rows}}, events=gameday_events())
        return data["teams"][0]["records"]

    def test_best_and_worst_finished_gameday_scaled_down(self):
        r = self.build([day(1, 500), day(2, 900), day(3, 100)])
        self.assertEqual(r["best"], {"name": "GW1 day 2", "points": 90.0})
        self.assertEqual(r["worst"], {"name": "GW2 day 1", "points": 10.0})

    def test_points_are_net_of_trade_cost(self):
        r = self.build([day(1, 500), day(2, 900, cost=600)])
        self.assertEqual(r["worst"], {"name": "GW1 day 2", "points": 30.0})

    def test_in_progress_gameday_is_ignored(self):
        r = self.build([day(1, 500), day(4, 5)])
        self.assertEqual(r["worst"]["points"], 50.0)

    def test_rows_out_of_order_still_pick_earliest_on_a_tie(self):
        r = self.build([day(2, 500), day(1, 500)])
        self.assertEqual(r["best"]["name"], "GW1 day 1")

    def test_none_before_any_gameday_finishes(self):
        self.assertIsNone(self.build([day(4, 5)]))


class TeamValue(unittest.TestCase):
    def build(self, rows):
        entry = json.loads((FIX / "entry-12113.json").read_text())
        data = build_page_data({"12113": entry}, "x", histories={"12113": {"current": rows}}, events=gameday_events())
        return data["teams"][0]["values"]

    def test_value_is_last_gameday_of_each_gameweek_scaled_down(self):
        rows = [day(1, 0, value=1000), day(2, 0, value=1012), day(3, 0, value=1020), day(4, 0, value=1031)]
        self.assertEqual(self.build(rows), [{"gameweek": 1, "value": 101.2}, {"gameweek": 2, "value": 103.1}])

    def test_rows_out_of_order_use_latest_gameday(self):
        rows = [day(2, 0, value=1012), day(1, 0, value=1000)]
        self.assertEqual(self.build(rows), [{"gameweek": 1, "value": 101.2}])

    def test_row_without_value_is_skipped(self):
        rows = [day(1, 0, value=1000), {"event": 2, "points": 0, "event_transfers_cost": 0}]
        self.assertEqual(self.build(rows), [{"gameweek": 1, "value": 100.0}])


class Schedule(unittest.TestCase):
    def setUp(self):
        load = lambda n: json.loads((FIX / n).read_text())
        self.bootstrap = load("bootstrap-lineup.json")
        self.entry = load("entry-12113.json")
        self.picks = {"12113": load("picks-lineup.json")}
        self.live = load("live-lineup.json")
        self.short = {t["short_name"]: t["id"] for t in self.bootstrap["teams"]}
        self.bootstrap["events"] = [
            {"id": 1, "name": "Gameweek 1 - Day 1", "finished": True, "deadline_time": "2026-12-07T00:00:00Z"},
            {"id": 2, "name": "Gameweek 9 - Day 2", "finished": False, "deadline_time": "2026-12-09T00:30:00Z"},
            {"id": 3, "name": "Gameweek 9 - Day 3", "finished": False},
        ]

    def build(self, fixtures):
        data = build_page_data({"12113": self.entry}, "x", bootstrap=self.bootstrap, live=self.live,
                               picks=self.picks, fixtures=fixtures)
        return data, {p["name"]: p for p in data["teams"][0]["lineup"]["starters"]}

    def fixture(self, event, home, away):
        return {"event": event, "team_h": self.short[home], "team_a": self.short[away]}

    def test_days_show_the_eastern_date_and_gameday_label(self):
        self.bootstrap["events"].append({"id": 4, "finished": False, "deadline_time": "2026-12-11T00:30:00Z"})
        data, _ = self.build([])
        self.assertEqual(data["days"], ["Tue 8 Dec\nGD 9.2", "GD 9.3", "Thu 10 Dec"])

    def test_home_shows_opponent_away_shows_at_opponent_and_no_game_is_blank(self):
        _, players = self.build([self.fixture(2, "DEN", "GSW")])
        self.assertEqual(players["N.Jokic"]["next"], ["GSW", ""])
        self.assertEqual(players["Y.Lendeborg"]["next"], ["@DEN", ""])
        self.assertEqual(players["T.Young"]["next"], ["", ""])

    def test_finished_gameday_fixtures_are_not_shown(self):
        _, players = self.build([self.fixture(1, "DEN", "GSW")])
        self.assertEqual(players["N.Jokic"]["next"], ["", ""])

    def test_only_next_seven_gamedays(self):
        self.bootstrap["events"] += [{"id": i, "name": f"Gameweek 2 - Day {i}", "finished": False} for i in range(4, 12)]
        data, players = self.build([])
        self.assertEqual(len(data["days"]), 7)
        self.assertEqual(len(players["N.Jokic"]["next"]), 7)

    def test_no_fixtures_means_no_schedule(self):
        data = build_page_data({"12113": self.entry}, "x", bootstrap=self.bootstrap, live=self.live, picks=self.picks)
        self.assertNotIn("days", data)
        self.assertNotIn("next", data["teams"][0]["lineup"]["starters"][0])

    def test_fixture_with_unknown_nba_team_or_no_gameday_is_ignored(self):
        _, players = self.build([{"event": 2, "team_h": 999, "team_a": self.short["GSW"]},
                                 {"event": None, "team_h": self.short["DEN"], "team_a": self.short["GSW"]}])
        self.assertEqual(players["N.Jokic"]["next"], ["", ""])


class ValueForMoney(unittest.TestCase):
    def test_season_average_divided_by_price(self):
        load = lambda n: json.loads((FIX / n).read_text())
        data = build_page_data({"12113": load("entry-12113.json")}, "x", bootstrap=load("bootstrap-lineup.json"),
                               live=load("live-lineup.json"), picks={"12113": load("picks-lineup.json")})
        lineup = data["teams"][0]["lineup"]
        by_name = {p["name"]: p for p in lineup["starters"] + lineup["bench"]}
        self.assertEqual(by_name["N.Jokic"]["value_for_money"], 2.65)  # 60.6 / 22.9
        self.assertEqual(by_name["D.Acuff Jr."]["value_for_money"], 5.21)  # 45.3 / 8.7


if __name__ == "__main__":
    unittest.main()


class Breakdown(unittest.TestCase):
    def setUp(self):
        self.boot = {"elements": [{"id": 1, "web_name": "A"}, {"id": 2, "web_name": "B"}]}
        self.events = [
            {"id": 1, "name": "Gameweek 1 - Day 1", "finished": True},
            {"id": 2, "name": "Gameweek 1 - Day 2", "finished": True},
            {"id": 3, "name": "Gameweek 2 - Day 1", "finished": False},
        ]
        self.history = {"current": [
            {"event": 2, "points": 300, "event_transfers_cost": 40},
            {"event": 1, "points": 150, "event_transfers_cost": 0},
        ]}
        pick = lambda el, pos, mult, cap=False: {"element": el, "position": pos, "multiplier": mult, "is_captain": cap}
        self.picks = {1: {"picks": [pick(1, 1, 2, True), pick(2, 6, 0)]}, 2: {"picks": [pick(1, 1, 1)]}}
        live = lambda a, b: {"elements": [{"id": 1, "stats": {"total_points": a}}, {"id": 2, "stats": {"total_points": b}}]}
        self.live = {1: live(50, 70), 2: live(300, 0)}

    def build(self, picks=None):
        from src.transform import build_breakdown
        return build_breakdown(self.history, self.events, picks or self.picks, self.live, self.boot)

    def test_groups_gamedays_into_gameweeks_in_order_with_net_points(self):
        weeks = self.build()
        self.assertEqual([w["gameweek"] for w in weeks], [1])
        self.assertEqual([(d["day"], d["points"], d["trade_cost"]) for d in weeks[0]["days"]], [(1, 15.0, 0.0), (2, 26.0, 4.0)])
        self.assertEqual(weeks[0]["points"], 41.0)

    def test_starter_counts_multiplier_and_bench_counts_nothing(self):
        a, b = self.build()[0]["days"][0]["players"]
        self.assertEqual((a["points"], a["counted"], a["starter"], a["captain"]), (5.0, 10.0, True, True))
        self.assertEqual((b["points"], b["starter"]), (7.0, False))

    def test_skips_unfinished_gamedays_and_gamedays_without_picks(self):
        self.history["current"].append({"event": 3, "points": 10, "event_transfers_cost": 0})
        self.assertEqual(len(self.build()[0]["days"]), 2)
        self.assertEqual([d["day"] for d in self.build({2: self.picks[2]})[0]["days"]], [2])


class PlayerPerformance(unittest.TestCase):
    def build(self, missing_picks=False, transfers=()):
        entry = json.loads((FIX / "entry-12113.json").read_text())
        entry.update(started_event=1, current_event=4)
        bootstrap = {"elements": [{"id": 1, "web_name": "A"}, {"id": 2, "web_name": "B"},
                                  {"id": 3, "web_name": "C"}, {"id": 4, "web_name": "D"}]}
        def pick(player, position=1, multiplier=1):
            return {"element": player, "position": position, "multiplier": multiplier, "is_captain": multiplier == 2}

        picks = {
            1: {"picks": [pick(1, multiplier=2), pick(2, 6, 0), pick(3, 7, 0)]},
            2: {"picks": [pick(1, 6, 0), pick(2)],
                "automatic_subs": [{"element_in": 2, "element_out": 1}]},
            3: {"picks": [pick(1), pick(2, 6, 0), pick(4, 7, 0)]},
            4: {"picks": [pick(1, 7, 0), pick(2, 2), pick(4, 6, 0), pick(6, 1)],
                "automatic_subs": [{"element_in": 6, "element_out": 4}]},
        }
        if missing_picks:
            del picks[2]
        live = {event: {"elements": [{"id": player, "stats": {"played": played, "total_points": points}}
                                    for player, played, points in players]}
                for event, players in {1: [(1, True, 105), (2, True, 0), (3, False, 0)],
                                       2: [(1, True, 230), (2, True, 90)],
                                       3: [(1, False, 0), (2, True, -10)],
                                       4: [(1, True, 500)]}.items()}
        history = {"current": [day(1, 210), day(2, 90), day(3, 0), day(4, 500)]}
        return build_page_data(
            {"12113": entry}, "x", bootstrap=bootstrap, histories={"12113": history}, events=gameday_events(),
            day_picks={"12113": picks}, day_live=live, transfers={"12113": transfers},
        )["teams"][0]["performance"]

    def test_counts_actual_appearances_and_final_lineup_points(self):
        performance = self.build()
        self.assertEqual([(w["gameweek"], w["in_progress"]) for w in performance["weeks"]], [(1, False), (2, True)])
        players = {p["name"]: p for p in performance["players"]}
        self.assertEqual({name for name, p in players.items() if p["current"]}, {"A", "B", "D", "Player 6"})
        self.assertEqual(players["A"]["weeks"][1], {"games": 2, "scored": 33.5, "counted": 21.0, "bench": 23.0, "captain_doubled": True})
        self.assertEqual(players["A"]["weeks"][2], {"games": 0, "scored": 0, "counted": 0, "bench": None})
        self.assertEqual(players["B"]["weeks"][1], {"games": 2, "scored": 9.0, "counted": 9.0, "bench": 0.0})
        self.assertEqual(players["B"]["weeks"][2]["bench"], -1.0)
        self.assertNotIn(2, players["C"]["weeks"])
        self.assertIsNone(players["D"]["weeks"][2])
        self.assertEqual(players["Player 6"]["weeks"][2], {"games": 0, "scored": 0, "counted": 0, "bench": None})

    def test_missing_completed_picks_leave_the_gameweek_unavailable(self):
        performance = self.build(missing_picks=True)
        weeks = performance["weeks"]
        self.assertTrue(weeks[0]["missing_picks"])
        self.assertFalse(weeks[1]["missing_picks"])
        players = {p["name"]: p for p in performance["players"]}
        self.assertEqual(players["A"]["totals"],
                         {"games": 1, "scored": 10.5, "counted": 21.0, "bench": None, "partial": True, "captain_doubled": True})
        self.assertEqual(players["D"]["totals"],
                         {"games": None, "scored": None, "counted": 0, "bench": None, "partial": True})

    def test_totals_stats_across_completed_gamedays_on_the_team(self):
        players = {p["name"]: p for p in self.build()["players"]}
        self.assertEqual(players["A"]["totals"],
                         {"games": 2, "scored": 33.5, "counted": 21.0, "bench": 23.0, "captain_doubled": True, "partial": False})
        self.assertEqual(players["B"]["totals"],
                         {"games": 3, "scored": 8.0, "counted": 9.0, "bench": -1.0, "partial": False})
        self.assertEqual(players["C"]["totals"],
                         {"games": 0, "scored": 0.0, "counted": 0.0, "bench": None, "partial": False})

    def test_current_players_follow_manager_lineup_before_former_players(self):
        players = self.build()["players"]
        self.assertEqual([p["name"] for p in players], ["D", "B", "Player 6", "A", "C"])

    def test_includes_a_player_traded_in_and_out_between_lineups(self):
        transfers = [
            {"event": 2, "element_in": 1, "element_out": 5, "time": "2026-12-06T10:00:00Z"},
            {"event": 2, "element_in": 5, "element_out": 3, "time": "2026-12-06T09:00:00Z"},
        ]
        players = self.build(transfers=transfers)["players"]
        player = next(p for p in players if p["name"] == "Player 5")
        self.assertFalse(player["current"])
        self.assertEqual(player["weeks"], {1: {"games": 0, "scored": 0, "counted": 0, "bench": None}})
