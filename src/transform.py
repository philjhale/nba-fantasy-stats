"""Pure transform: raw API responses -> page data. Later tickets add keys to build_page_data."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


def gameweeks(history, events):
    """Points (/10, net of Trade cost) and rank per Gameweek. history: /entry/{id}/history/; events: bootstrap-static events."""
    number = {e["id"]: int(e["name"].split()[1]) for e in events}
    unfinished = {number[e["id"]] for e in events if not e["finished"]}
    by_week = {}
    for g in history["current"]:
        by_week.setdefault(number[g["event"]], []).append(g)
    return [
        {
            "gameweek": n,
            # API `points` is gross; the running total_points deducts event_transfers_cost.
            "points": sum(g["points"] - g["event_transfers_cost"] for g in days) / 10,
            "rank": days[-1]["overall_rank"],
            "in_progress": n in unfinished,
        }
        for n, days in sorted(by_week.items())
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


def build_page_data(raw_entries, updated, transfers=None, bootstrap=None, histories=None, events=None):
    """raw_entries: {team_id: /entry/{id}/ response}, in display order.
    transfers: {team_id: /entry/{id}/transfers/ response}; bootstrap: /bootstrap-static/ response.
    histories: {team_id: /entry/{id}/history/ response}; events: bootstrap-static `events`."""
    teams = [
        {"id": e["id"], "name": e["name"], "rank": e["summary_overall_rank"]}
        for e in raw_entries.values()
    ]
    for team, key in zip(teams, raw_entries if histories else []):
        weeks = gameweeks(histories[key], events)
        done = [w["points"] for w in weeks if not w["in_progress"]]
        team["gameweeks"] = weeks
        team["average_points"] = round(sum(done) / len(done), 1) if done else None
    if transfers is not None:
        for t, key in zip(teams, raw_entries):
            t["trades"] = build_trades(transfers[key], bootstrap)
    return {"updated": updated, "teams": teams}


if __name__ == "__main__":
    from src.fetch import TEAM_IDS

    raw_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    raw = {str(i): json.loads((raw_dir / f"entry-{i}.json").read_text()) for i in TEAM_IDS}
    load = lambda f: json.loads((raw_dir / f).read_text())
    transfers = {str(i): load(f"entry-{i}-transfers.json") for i in TEAM_IDS}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    histories = {str(i): load(f"history-{i}.json") for i in TEAM_IDS}
    bootstrap = load("bootstrap-static.json")
    out.write_text(json.dumps(build_page_data(raw, now, transfers, bootstrap, histories, bootstrap["events"])))
