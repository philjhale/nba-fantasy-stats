"""Pure transform: raw API responses -> page data. Later tickets add keys to build_page_data."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def last_finished_gameday(bootstrap):
    return max(e["id"] for e in bootstrap["events"] if e["finished"])


def build_lineup(picks, bootstrap, live):
    """picks: /entry/{id}/event/{n}/picks/; live: /event/{n}/live/ for the last finished Gameday."""
    players = {e["id"]: e for e in bootstrap["elements"]}
    nba = {t["id"]: t["short_name"] for t in bootstrap["teams"]}
    last = {e["id"]: e["stats"]["total_points"] for e in live["elements"]}
    out = {"starters": [], "bench": []}
    for pick in sorted(picks["picks"], key=lambda p: p["position"]):
        p = players[pick["element"]]
        out["starters" if pick["position"] <= 5 else "bench"].append({
            "name": p["web_name"],
            "captain": pick["is_captain"],
            "nba_team": nba[p["team"]],
            "price": p["now_cost"] / 10,
            "last": last[p["id"]] / 10,
            "avg": round(float(p["points_per_game"]) / 10, 1),
            "news": p["news"],
        })
    return out


def build_page_data(raw_entries, updated, bootstrap=None, live=None, picks=None):
    """raw_entries: {team_id: /entry/{id}/ response}, in display order."""
    teams = [
        {"id": e["id"], "name": e["name"], "rank": e["summary_overall_rank"]}
        for e in raw_entries.values()
    ]
    if picks:
        for t in teams:
            t["lineup"] = build_lineup(picks[str(t["id"])], bootstrap, live)
    return {"updated": updated, "teams": teams}


if __name__ == "__main__":
    from src.fetch import TEAM_IDS

    raw_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    raw = {str(i): json.loads((raw_dir / f"entry-{i}.json").read_text()) for i in TEAM_IDS}
    boot = json.loads((raw_dir / "bootstrap-static.json").read_text())
    live = json.loads((raw_dir / f"event-{last_finished_gameday(boot)}-live.json").read_text())
    picks = {str(i): json.loads((raw_dir / f"picks-{i}.json").read_text()) for i in TEAM_IDS}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out.write_text(json.dumps(build_page_data(raw, now, boot, live, picks)))
