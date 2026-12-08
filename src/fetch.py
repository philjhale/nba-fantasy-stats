"""Fetch step: save raw API responses to a directory. Any HTTP error raises -> non-zero exit (except a 404 on picks)."""
import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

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
    # Lineup and Gameday breakdown: every finished Gameday (not event_points, which tracks the current Gameday)
    (out / "fixtures.json").write_bytes(get("/fixtures/"))
    boot = get("/bootstrap-static/")
    (out / "bootstrap-static.json").write_bytes(boot)
    finished = sorted(e["id"] for e in json.loads(boot)["events"] if e["finished"])  # none at season start

    jobs = [(f"/event/{n}/live/", f"event-{n}-live.json") for n in finished]
    jobs += [(f"/entry/{i}/event/{n}/picks/", f"picks-{i}-{n}.json") for i in TEAM_IDS for n in finished]

    def save(job):
        path, name = job
        try:
            (out / name).write_bytes(get(path))
        except urllib.error.HTTPError as e:
            # A Team that joined mid-season has no picks for earlier Gamedays. Anything else is a real failure.
            if not (e.code == 404 and "/picks/" in path):
                raise

    with ThreadPoolExecutor(max_workers=8) as pool:  # list() re-raises any error
        list(pool.map(save, jobs))
