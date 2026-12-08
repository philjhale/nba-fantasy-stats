"""Pure transform: raw API responses -> page data. Later tickets add keys to build_page_data."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def build_page_data(raw_entries, updated):
    """raw_entries: {team_id: /entry/{id}/ response}, in display order."""
    teams = [
        {"id": e["id"], "name": e["name"], "rank": e["summary_overall_rank"]}
        for e in raw_entries.values()
    ]
    return {"updated": updated, "teams": teams}


if __name__ == "__main__":
    from src.fetch import TEAM_IDS

    raw_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    raw = {str(i): json.loads((raw_dir / f"entry-{i}.json").read_text()) for i in TEAM_IDS}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out.write_text(json.dumps(build_page_data(raw, now)))
