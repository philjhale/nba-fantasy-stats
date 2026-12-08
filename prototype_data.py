"""PROTOTYPE, throwaway. Run after src.fetch + src.transform: python3 prototype_data.py"""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from src.fetch import get
from src.transform import x10

load = lambda f: json.loads(Path(f).read_text())
data, boot = load("site/data.json"), load("raw/bootstrap-static.json")
events = {e["id"]: e for e in boot["events"]}
nba = {t["id"]: t["short_name"] for t in boot["teams"]}
upcoming = [e for e in boot["events"] if not e["finished"]][:7]
games = {}  # (NBA team, Gameday id) -> opponent
for f in json.loads(get("/fixtures/")):
    h, a = nba[f["team_h"]], nba[f["team_a"]]
    games[h, f["event"]], games[a, f["event"]] = a, "@" + h
day = lambda e: datetime.fromisoformat(e["deadline_time"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York")).strftime("%a %-d %b")
data["days"] = [day(e) for e in upcoming]
for t in data["teams"]:
    rows = load(f"raw/history-{t['id']}.json")["current"]
    done = [{"name": events[g["event"]]["name"].replace("Gameweek ", "GW").replace(" - Day ", " day "),
             "points": x10(g["points"] - g["event_transfers_cost"])} for g in rows if events[g["event"]]["finished"]]
    t["best"], t["worst"] = max(done, key=lambda d: d["points"]), min(done, key=lambda d: d["points"])
    weeks = {int(events[g["event"]]["name"].split()[1]): x10(g["value"]) for g in rows}  # value includes bank
    t["values"] = [{"gameweek": k, "value": v} for k, v in weeks.items()]
    for p in t["lineup"]["starters"] + t["lineup"]["bench"]:
        p["vfm"] = round(p["avg"] / p["price"], 2)
        p["next"] = [games.get((p["nba_team"], e["id"]), "") for e in upcoming]
Path("site/prototype-data.json").write_text(json.dumps(data))
