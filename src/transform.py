"""Pure transform: raw API responses -> page data. Later tickets add keys to build_page_data."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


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


def build_page_data(raw_entries, updated, histories=None, events=None):
    """raw_entries: {team_id: /entry/{id}/ response}, in display order."""
    teams = [
        {"id": e["id"], "name": e["name"], "rank": e["summary_overall_rank"]}
        for e in raw_entries.values()
    ]
    for team, key in zip(teams, raw_entries if histories else []):
        weeks = gameweeks(histories[key], events)
        done = [w["points"] for w in weeks if not w["in_progress"]]
        team["gameweeks"] = weeks
        team["average_points"] = round(sum(done) / len(done), 1) if done else None
    return {"updated": updated, "teams": teams}


if __name__ == "__main__":
    from src.fetch import TEAM_IDS

    raw_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    raw = {str(i): json.loads((raw_dir / f"entry-{i}.json").read_text()) for i in TEAM_IDS}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    histories = {str(i): json.loads((raw_dir / f"history-{i}.json").read_text()) for i in TEAM_IDS}
    events = json.loads((raw_dir / "bootstrap-static.json").read_text())["events"]
    out.write_text(json.dumps(build_page_data(raw, now, histories=histories, events=events)))
