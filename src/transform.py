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


def gameday_numbers(name):
    week, _, day = name.removeprefix("Gameweek ").partition(" - Day ")
    if week.isdecimal() and day.isdecimal():
        return int(week), int(day)
    return None


def gameday_label(name, *, compact=False):
    """'Gameweek 2 - Day 3' -> 'GW2 day 3' or 'GD 2.3'."""
    numbers = gameday_numbers(name)
    if numbers is None:
        return "" if compact else name
    week, day = numbers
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


def manager_lineup_positions(picks):
    """Restore the manager's lineup positions before automatic substitutions."""
    positions = {p["element"]: p["position"] for p in picks.get("picks", [])}
    for sub in reversed(picks.get("automatic_subs", [])):
        incoming, outgoing = sub["element_in"], sub["element_out"]
        if incoming in positions and outgoing in positions:
            positions[incoming], positions[outgoing] = positions[outgoing], positions[incoming]
    return positions


def build_lineup(picks, bootstrap, live, schedule=None):
    """Use the manager's selection from the latest published picks.
    live: /event/{n}/live/ for the last finished Gameday, if any.
    schedule: build_schedule result; adds each player's opponents for the upcoming Gamedays."""
    players = {e["id"]: e for e in bootstrap["elements"]}
    nba = {t["id"]: t["short_name"] for t in bootstrap["teams"]}
    last = {e["id"]: e["stats"]["total_points"] for e in live["elements"]} if live else {}
    positions = manager_lineup_positions(picks)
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


def pick_points(points, multiplier):
    """A player's raw fantasy points and their contribution to the Team."""
    scored = x10(points) if points is not None else None
    if multiplier == 0:
        return scored, 0
    counted = x10(points * multiplier) if points is not None and multiplier is not None else None
    return scored, counted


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
        numbers = gameday_numbers(event.get("name") or "")
        if numbers is None:
            continue
        live = {e["id"]: e.get("stats", {}).get("total_points") or 0 for e in day_live[g["event"]].get("elements", [])}
        players = []
        for pick in sorted(day_picks[g["event"]].get("picks", []), key=lambda p: p.get("position") or 0):
            scored, counted = pick_points(live.get(pick["element"], 0), pick.get("multiplier") or 0)
            players.append({
                "name": names.get(pick["element"], f"Player {pick['element']}"),
                "points": scored,
                "counted": counted,
                "starter": (pick.get("position") or 6) <= 5,
                "captain": pick.get("is_captain", False),
            })
        week, day = numbers
        weeks.setdefault(week, []).append({
            "day": day,
            "points": x10(g["points"] - g["event_transfers_cost"]),  # net of Trade cost
            "trade_cost": x10(g["event_transfers_cost"]),
            "players": players,
        })
    return [
        {"gameweek": n, "points": round(sum(d["points"] for d in days), 1), "days": days}
        for n, days in sorted(weeks.items())
    ]


def games_played(element):
    """Count actual NBA appearances. Older responses may have only Gameday-level stats."""
    fixtures = {
        fixture_id for fixture in element.get("explain", [])
        if (fixture_id := fixture.get("fixture")) is not None
        and any(s.get("identifier") == "minutes" and (s.get("value") or 0) > 0 for s in fixture.get("stats", []))
    }
    if fixtures:
        return len(fixtures)
    stats = element.get("stats", {})
    played = stats.get("played")
    if played is not None:
        return int(played)
    minutes = stats.get("minutes")
    if minutes is not None:
        return int(minutes > 0)
    return None


def add_performance_stats(totals, stats, captain_doubled):
    for metric, value in stats.items():
        if value is not None:
            totals[metric] = round((totals[metric] or 0) + value, 1)
    if captain_doubled:
        totals["captain_doubled"] = True


def build_player_performance(entry, history, events, day_picks, day_live, bootstrap, lineup_picks, transfers):
    """Summarize the games and points earned while each player was rostered."""
    names = {p["id"]: p["web_name"] for p in bootstrap.get("elements", [])}
    positions = manager_lineup_positions(lineup_picks)
    history_days = [d["event"] for d in history.get("current", [])]
    first_day = entry.get("started_event") or min(history_days or day_picks or [0])
    through_day = max([entry.get("current_event") or 0, *history_days,
                       *(e["id"] for e in events if e.get("is_current"))])
    if not through_day:
        through_day = max(day_picks, default=0)

    incoming = {}
    for trade in transfers:
        event_id, player = trade.get("event"), trade.get("element_in")
        if event_id is not None and player is not None:
            incoming.setdefault(event_id, set()).add(player)

    calendar = {}
    for event in sorted(events, key=lambda event: event["id"]):
        numbers = gameday_numbers(event.get("name") or "")
        if numbers is not None:
            calendar.setdefault(numbers[0], []).append(event)

    weeks = []
    player_weeks = {player: {} for player in sorted(positions, key=positions.__getitem__)}
    season_totals = {}
    incomplete_players = set()
    missing_completed_picks = False
    empty_totals = {"games": 0, "scored": 0, "counted": 0, "bench": None}
    unknown_totals = dict.fromkeys(empty_totals)
    for week, days in calendar.items():
        if days[0]["id"] > through_day or days[-1]["id"] < first_day:
            continue
        totals = {}
        rostered = set()
        incomplete = set()
        missing_picks = False
        published_lineup = False
        for event in days:
            event_id = event["id"]
            if event_id < first_day:
                continue
            picks = day_picks.get(event_id, {}).get("picks", [])
            published_lineup = published_lineup or bool(picks)
            rostered.update(pick["element"] for pick in picks)
            # Players may be traded in and back out before a Gameday lineup is published.
            rostered.update(incoming.get(event_id, ()))
            if not event.get("finished"):
                continue
            if not picks:
                missing_picks = True
                missing_completed_picks = True
                continue
            live = {p["id"]: p for p in day_live.get(event_id, {}).get("elements", [])}
            for pick in picks:
                player = pick["element"]
                element = live.get(player, {})
                points = element.get("stats", {}).get("total_points")
                games = games_played(element)
                multiplier = pick.get("multiplier")
                position = pick.get("position")
                scored, counted = pick_points(points, multiplier)
                captain_doubled = bool(points and multiplier == 2 and pick.get("is_captain"))
                bench = scored if position is not None and position > 5 and multiplier == 0 and (games or scored) else None
                stats = {"games": games, "scored": scored, "counted": counted, "bench": bench}
                # Season totals keep known stats from incomplete Gameweeks.
                add_performance_stats(season_totals.setdefault(player, unknown_totals.copy()), stats, captain_doubled)
                if None in (points, games, multiplier, position):
                    incomplete.add(player)
                    continue
                add_performance_stats(totals.setdefault(player, empty_totals.copy()), stats, captain_doubled)
        incomplete_players.update(incomplete)
        weeks.append({"gameweek": week, "in_progress": any(not e.get("finished") for e in days),
                      "missing_picks": missing_picks or not published_lineup})
        for player in sorted(rostered):
            player_weeks.setdefault(player, {})[week] = None if player in incomplete else totals.get(player, empty_totals.copy())

    players = []
    for player, weeks_by_number in player_weeks.items():
        partial = missing_completed_picks or player in incomplete_players
        totals = season_totals.get(player, unknown_totals if partial else empty_totals)
        players.append({
            "name": names.get(player, f"Player {player}"),
            "current": player in positions,
            "weeks": weeks_by_number,
            "totals": {**totals, "partial": partial},
        })
    return {"weeks": weeks, "players": players}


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
    day_picks: {team_id: {Gameday id: picks}}, day_live: {Gameday id: live}; add Scores and Player Performance."""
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
            team_days = day_picks.get(key, {})
            team["breakdown"] = build_breakdown(histories[key], events, team_days, day_live, bootstrap)
            latest_picks = (picks or {}).get(str(team["id"])) or team_days.get(max(team_days, default=0), {})
            team["performance"] = build_player_performance(
                raw_entries[key], histories[key], events, team_days, day_live, bootstrap, latest_picks,
                (transfers or {}).get(key, []))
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
