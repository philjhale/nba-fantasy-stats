"""Fetch step: save raw API responses to a directory. Any HTTP error raises -> non-zero exit."""
import json
import sys
import urllib.request
from pathlib import Path

from src.transform import last_finished_gameday

BASE = "https://nbafantasy.nba.com/api"
TEAM_IDS = [12113, 37748, 21828]


def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for i in TEAM_IDS:
        (out / f"entry-{i}.json").write_bytes(get(f"/entry/{i}/"))
        (out / f"history-{i}.json").write_bytes(get(f"/entry/{i}/history/"))
        (out / f"entry-{i}-transfers.json").write_bytes(get(f"/entry/{i}/transfers/"))
    # Lineup: last finished Gameday (not event_points, which tracks the current Gameday)
    (out / "fixtures.json").write_bytes(get("/fixtures/"))
    boot = get("/bootstrap-static/")
    (out / "bootstrap-static.json").write_bytes(boot)
    n = last_finished_gameday(json.loads(boot))
    if n:  # none finished at season start: skip the Lineup
        (out / f"event-{n}-live.json").write_bytes(get(f"/event/{n}/live/"))
        for i in TEAM_IDS:
            (out / f"picks-{i}.json").write_bytes(get(f"/entry/{i}/event/{n}/picks/"))
