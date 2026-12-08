"""Pure transform: raw API responses -> page data. Later tickets add keys to build_page_data."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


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


def build_page_data(raw_entries, updated, transfers=None, bootstrap=None):
    """raw_entries: {team_id: /entry/{id}/ response}, in display order.
    transfers: {team_id: /entry/{id}/transfers/ response}; bootstrap: /bootstrap-static/ response."""
    teams = [
        {"id": e["id"], "name": e["name"], "rank": e["summary_overall_rank"]}
        for e in raw_entries.values()
    ]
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
    out.write_text(json.dumps(build_page_data(raw, now, transfers, load("bootstrap-static.json"))))
