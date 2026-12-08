"""PROTOTYPE, throwaway. Fetch real data, then serve the layout variants.
Run: python3 prototype/run.py   ->  http://localhost:8765/?variant=A
"""
import functools, http.server, json, pathlib, urllib.request

API = "https://nbafantasy.nba.com/api"
IDS = [12113, 37748, 21828]
HERE = pathlib.Path(__file__).parent


def get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def build():
    boot = get("/bootstrap-static/")
    events = {e["id"]: e for e in boot["events"]}
    current = next(e["id"] for e in boot["events"] if e["is_current"])
    players = {p["id"]: p for p in boot["elements"]}
    nba = {t["id"]: t["short_name"] for t in boot["teams"]}
    pos = {t["id"]: t["singular_name_short"] for t in boot["element_types"]}
    week = lambda ev: int(events[ev]["name"].split()[1])
    teams = []
    for tid in IDS:
        entry = get(f"/entry/{tid}/")
        history = get(f"/entry/{tid}/history/")["current"]
        picks = get(f"/entry/{tid}/event/{current}/picks/")["picks"]
        weeks = {}
        for d in history:  # in Gameday order, so the last rank wins
            w = weeks.setdefault(week(d["event"]), {"gw": week(d["event"]), "points": 0})
            w["points"] += d["points"] / 10
            w["rank"] = d["overall_rank"]
        for w in weeks.values():
            w["points"] = round(w["points"])
            w["live"] = w["gw"] == week(current) and not all(
                e["finished"] for e in events.values() if week(e["id"]) == w["gw"])
        done = [w["points"] for w in weeks.values() if not w["live"]]
        lineup = []
        for p in sorted(picks, key=lambda p: p["position"]):
            e = players[p["element"]]
            lineup.append({
                "name": e["web_name"], "nba": nba[e["team"]], "pos": pos[e["element_type"]],
                "price": e["now_cost"] / 10, "last": e["event_points"] / 10,
                "avg": round(float(e["points_per_game"]) / 10, 1), "news": e["news"],
                "starter": p["position"] <= 5, "captain": p["is_captain"],
            })
        trades = [{
            "date": t["time"][:10], "gw": week(t["event"]),
            "in": players[t["element_in"]]["web_name"],
            "out": players[t["element_out"]]["web_name"],
        } for t in get(f"/entry/{tid}/transfers/")]
        teams.append({
            "id": tid, "name": entry["name"], "rank": entry["summary_overall_rank"],
            "total": round(entry["summary_overall_points"] / 10),
            "average": round(sum(done) / len(done)) if done else 0,
            "weeks": list(weeks.values()), "lineup": lineup, "trades": trades,
        })
    (HERE / "data.js").write_text("const DATA = " + json.dumps(teams) + ";\n")


if __name__ == "__main__":
    build()
    print("http://localhost:8765/?variant=A")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE))
    http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler).serve_forever()
