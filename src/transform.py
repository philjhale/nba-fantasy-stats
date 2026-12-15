"""Pure transform: raw API responses -> page data. Later tickets add keys to build_page_data."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


def x10(v):
    """The API stores points, price and averages x10."""
    return round(float(v) / 10, 1)


def last_finished_gameday(bootstrap):
    """Id of the last finished Gameday, or None at season start."""
    return max((e["id"] for e in bootstrap["events"] if e["finished"]), default=None)


UPCOMING_GAMEDAYS = 7


def gameday_label(name, *, compact=False):
    """'Gameweek 2 - Day 3' -> 'GW2 day 3' or 'GD 2.3'."""
    week, _, day = name.removeprefix("Gameweek ").partition(" - Day ")
    if not (week.isdecimal() and day.isdecimal()):
        return "" if compact else name
    return f"GD {week}.{day}" if compact else f"GW{week} day {day}"


def build_schedule(bootstrap, fixtures):
    """Next UPCOMING_GAMEDAYS unfinished Gamedays and each NBA team's opponent per Gameday.
    fixtures: /fixtures/. Home games show the opponent, away games '@opponent', no game ''."""
    upcoming = sorted((e for e in bootstrap["events"] if not e["finished"]), key=lambda e: e["id"])[:UPCOMING_GAMEDAYS]
    nba = {t["id"]: t["short_name"] for t in bootstrap["teams"]}
    opponent = {}  # (NBA team, Gameday id) -> opponent
    for f in fixtures:
        home, away = nba.get(f["team_h"]), nba.get(f["team_a"])
        if home and away and f.get("event"):
            opponent[home, f["event"]], opponent[away, f["event"]] = away, "@" + home
    new_york = ZoneInfo("America/New_York")

    def day_heading(event):
        name = event.get("name") or ""
        label = gameday_label(name, compact=True)
        deadline = event.get("deadline_time")
        if not deadline:
            return label or name
        date = datetime.fromisoformat(deadline.replace("Z", "+00:00")).astimezone(new_york)
        date_label = date.strftime("%a %-d %b")
        return f"{date_label}\n{label}" if label else date_label

    return {
        "days": [day_heading(e) for e in upcoming],
        "games": {team: [opponent.get((team, e["id"]), "") for e in upcoming] for team in nba.values()},
    }


def records(history, events):
    """Best and worst finished Gameday by net points, or None before any has finished.
    history: /entry/{id}/history/; events: bootstrap-static events."""
    by_id = {e["id"]: e for e in events}
    done = [
        {"name": gameday_label(by_id[g["event"]]["name"]), "points": x10(g["points"] - g["event_transfers_cost"])}
        for g in sorted(history["current"], key=lambda g: g["event"])
        if by_id.get(g["event"], {}).get("finished")
    ]
    if not done:
        return None
    return {"best": max(done, key=lambda d: d["points"]), "worst": min(done, key=lambda d: d["points"])}


def team_values(history, events):
    """Team value (squad + bank) at the end of each Gameweek, /10. Gameweeks with no value are skipped."""
    number = {e["id"]: int(e["name"].split()[1]) for e in events}
    by_week = {}
    for g in sorted(history["current"], key=lambda g: g["event"]):
        if "value" in g and g["event"] in number:
            by_week[number[g["event"]]] = x10(g["value"])  # later Gameday overwrites: end of Gameweek
    return [{"gameweek": n, "value": v} for n, v in sorted(by_week.items())]


def build_lineup(picks, bootstrap, live, schedule=None):
    """Use the manager's selection from the latest published picks.
    live: /event/{n}/live/ for the last finished Gameday, if any.
    schedule: build_schedule result; adds each player's opponents for the upcoming Gamedays."""
    players = {e["id"]: e for e in bootstrap["elements"]}
    nba = {t["id"]: t["short_name"] for t in bootstrap["teams"]}
    last = {e["id"]: e["stats"]["total_points"] for e in live["elements"]} if live else {}
    positions = {p["element"]: p["position"] for p in picks["picks"]}
    # Published positions already reflect automatic substitutions. Undo the swaps for the Lineup.
    for sub in reversed(picks.get("automatic_subs", [])):
        incoming, outgoing = sub["element_in"], sub["element_out"]
        if incoming in positions and outgoing in positions:
            positions[incoming], positions[outgoing] = positions[outgoing], positions[incoming]
    out = {"starters": [], "bench": []}
    for pick in sorted(picks["picks"], key=lambda p: positions[p["element"]]):
        p = players[pick["element"]]
        price, avg = x10(p["now_cost"]), x10(p["points_per_game"])
        player = {
            "name": p["web_name"],
            "captain": pick["is_captain"],
            "nba_team": nba[p["team"]],
            "price": price,
            "last": x10(last.get(p["id"], 0)),
            "avg": avg,
            "total": x10(p.get("total_points", 0)),  # season points so far
            "value_for_money": round(avg / price, 2) if price else 0.0,  # season average per unit of price
            "news": p["news"],
        }
        if schedule:
            player["next"] = schedule["games"].get(player["nba_team"], [""] * len(schedule["days"]))
        out["starters" if positions[pick["element"]] <= 5 else "bench"].append(player)
    return out


def gameweeks(history, events):
    """Points (/10, net of Trade cost) per Gameweek. history: /entry/{id}/history/; events: bootstrap-static events."""
    number = {e["id"]: int(e["name"].split()[1]) for e in events}
    unfinished = {number[e["id"]] for e in events if not e["finished"]}
    by_week = {}
    for g in history["current"]:
        by_week.setdefault(number[g["event"]], []).append(g)
    return [
        {
            "gameweek": n,
            # API `points` is gross; the running total_points deducts event_transfers_cost.
            "points": x10(sum(g["points"] - g["event_transfers_cost"] for g in days)),
            "in_progress": n in unfinished,
        }
        for n, days in sorted(by_week.items())
    ]


def build_breakdown(history, events, day_picks, day_live, bootstrap):
    """Per Gameweek, per finished Gameday: the Team's score and its players' points.
    history: /entry/{id}/history/; day_picks: {Gameday id: /entry/{id}/event/{n}/picks/};
    day_live: {Gameday id: /event/{n}/live/}. Gamedays without picks (Team not yet created) are skipped.
    A starter counts points x multiplier (Captain is 2, a chip can change it); bench counts 0."""
    names = {p["id"]: p["web_name"] for p in bootstrap["elements"]}
    by_id = {e["id"]: e for e in events}
    weeks = {}
    for g in sorted(history["current"], key=lambda g: g["event"]):
        event = by_id.get(g["event"])
        if not event or not event["finished"] or g["event"] not in day_picks or g["event"] not in day_live:
            continue
        live = {e["id"]: e["stats"]["total_points"] for e in day_live[g["event"]]["elements"]}
        players = []
        for pick in sorted(day_picks[g["event"]]["picks"], key=lambda p: p["position"]):
            pts = live.get(pick["element"], 0)
            players.append({
                "name": names.get(pick["element"], f"Player {pick['element']}"),
                "points": x10(pts),
                "counted": x10(pts * pick["multiplier"]),
                "starter": pick["position"] <= 5,
                "captain": pick["is_captain"],
            })
        week, day = event["name"].replace("Gameweek ", "").split(" - Day ")
        weeks.setdefault(int(week), []).append({
            "day": int(day),
            "points": x10(g["points"] - g["event_transfers_cost"]),  # net of Trade cost
            "trade_cost": x10(g["event_transfers_cost"]),
            "players": players,
        })
    return [
        {"gameweek": n, "points": round(sum(d["points"] for d in days), 1), "days": days}
        for n, days in sorted(weeks.items())
    ]


def build_trades(transfers, bootstrap):
    """/entry/{id}/transfers/ (newest first) -> [{date, player_in, player_out}]. Date in UK time."""
    names = {p["id"]: p["web_name"] for p in bootstrap["elements"]}
    name = lambda i: names.get(i, f"Player {i}")  # removed players may be missing
    return [
        {
            "date": datetime.fromisoformat(t["time"].replace("Z", "+00:00"))
            .astimezone(ZoneInfo("Europe/London"))
            .strftime("%Y-%m-%d"),
            "player_in": name(t["element_in"]),
            "player_out": name(t["element_out"]),
        }
        for t in transfers
    ]


def build_page_data(raw_entries, updated, transfers=None, bootstrap=None, live=None, picks=None,
                    histories=None, events=None, fixtures=None, day_picks=None, day_live=None):
    """raw_entries: {team_id: /entry/{id}/ response}, in display order.
    transfers: {team_id: /entry/{id}/transfers/ response}; bootstrap: /bootstrap-static/ response;
    live, picks: Lineup inputs, see build_lineup.
    histories: {team_id: /entry/{id}/history/ response}; events: bootstrap-static `events`.
    fixtures: /fixtures/ response; with bootstrap it adds `days` and each Lineup player's `next`.
    day_picks: {team_id: {Gameday id: picks}}, day_live: {Gameday id: live}; with histories they add `breakdown`."""
    teams = [
        {
            "id": e["id"],
            "name": e["name"],
            "rank": e["summary_overall_rank"],
            "hale_league_rank": next(
                (league.get("entry_rank") or None for league in e.get("leagues", {}).get("classic", [])
                 if league.get("id") == 2073),
                None,
            ),
        }
        for e in raw_entries.values()
    ]
    schedule = build_schedule(bootstrap, fixtures) if fixtures is not None and bootstrap else None
    for t in teams:
        team_picks = (picks or {}).get(str(t["id"]))
        if team_picks:
            t["lineup"] = build_lineup(team_picks, bootstrap, live, schedule)
    for team, key in zip(teams, raw_entries if histories else []):
        weeks = gameweeks(histories[key], events)
        done = [w["points"] for w in weeks if not w["in_progress"]]
        team["gameweeks"] = weeks
        team["total_points"] = round(sum(w["points"] for w in weeks), 1)
        team["average_points"] = round(sum(done) / len(done), 1) if done else None
        team["records"] = records(histories[key], events)
        team["values"] = team_values(histories[key], events)
        if day_picks is not None and day_live is not None and bootstrap:
            team["breakdown"] = build_breakdown(histories[key], events, day_picks[key], day_live, bootstrap)
    if transfers is not None:
        for t, key in zip(teams, raw_entries):
            t["trades"] = build_trades(transfers[key], bootstrap)
    data = {"updated": updated, "teams": teams}
    current = max(
        (event for event in (bootstrap or {}).get("events", []) if event.get("is_current")),
        key=lambda event: event.get("id", 0),
        default={},
    )
    data["current_gameday"] = current.get("name")
    if schedule:
        data["days"] = schedule["days"]
    return data


if __name__ == "__main__":
    from src.fetch import TEAM_IDS, picks_gamedays

    raw_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    raw = {str(i): json.loads((raw_dir / f"entry-{i}.json").read_text()) for i in TEAM_IDS}
    load = lambda f: json.loads((raw_dir / f).read_text())
    transfers = {str(i): load(f"entry-{i}-transfers.json") for i in TEAM_IDS}
    boot = load("bootstrap-static.json")
    n = last_finished_gameday(boot)
    live = load(f"event-{n}-live.json") if n else None
    finished = sorted(e["id"] for e in boot["events"] if e["finished"])
    day_live = {n: load(f"event-{n}-live.json") for n in finished}
    pick_days = picks_gamedays(boot["events"])
    day_picks = {
        str(i): {n: load(f"picks-{i}-{n}.json") for n in pick_days if (raw_dir / f"picks-{i}-{n}.json").exists()}
        for i in TEAM_IDS
    }
    picks = {key: by_day[max(by_day)] for key, by_day in day_picks.items() if by_day}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    histories = {str(i): load(f"history-{i}.json") for i in TEAM_IDS}
    fixtures = load("fixtures.json")
    out.write_text(json.dumps(build_page_data(
        raw, now, transfers, boot, live, picks, histories, boot["events"], fixtures, day_picks, day_live)))
