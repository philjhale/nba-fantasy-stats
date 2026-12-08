"""Fetch step: save raw API responses to a directory. Any HTTP error raises -> non-zero exit."""
import sys
import urllib.request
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
    (out / "bootstrap-static.json").write_bytes(get("/bootstrap-static/"))
