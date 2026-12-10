import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
DB = DATA / "network.sqlite"
SOURCE = HERE.parent / "scenarios" / "network.json"
SCENARIOS = {"a": (SOURCE, SOURCE.parent / "logs.txt", DB),
             "b": (SOURCE.parent / "network_b.json", SOURCE.parent / "logs_b.txt", DATA / "network_b.sqlite")}

SCHEMA = """
CREATE TABLE assets (asset_id TEXT PRIMARY KEY, name TEXT, kind TEXT, district TEXT, uplink TEXT, status TEXT,
                     critical INTEGER, metrics TEXT, config TEXT, description TEXT);
CREATE TABLE logs (ts TEXT, asset_id TEXT, level TEXT, message TEXT);
CREATE TABLE tickets (ticket_id TEXT PRIMARY KEY, created TEXT, asset_id TEXT, team TEXT, priority TEXT,
                      summary TEXT, status TEXT, created_by TEXT);
CREATE TABLE audit_log (ts TEXT, actor TEXT, action TEXT, detail TEXT);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE ran_cells (cell_id TEXT PRIMARY KEY, site TEXT, role TEXT, critical INTEGER, params TEXT,
                        description TEXT);
CREATE TABLE ran_drive (site TEXT, seq INTEGER, row TEXT);
"""


def read_logs(path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            ts, asset, level, message = line.split(" ", 3)
            rows.append((ts, asset, level, message))
    return rows


def build(db=None, scenario="a"):
    source, logs, default_db = SCENARIOS[scenario]
    db = db or default_db
    data = json.loads(source.read_text(encoding="utf-8"))
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    for a in data["assets"]:
        con.execute("INSERT INTO assets VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (a["asset_id"], a["name"], a["kind"], a["district"], a["uplink"], a["status"], int(a["critical"]),
                     json.dumps(a["metrics"]), json.dumps(a["config"]), a["description"]))
    con.executemany("INSERT INTO logs VALUES (?,?,?,?)", read_logs(logs))
    for key in ("intents", "traffic_profile", "districts", "zone_profiles", "effects"):
        con.execute("INSERT INTO meta VALUES (?,?)", (key, json.dumps(data.get(key, {}))))
    con.commit()
    con.close()
    print("wrote", db, "with", len(data["assets"]), "assets")
    return db


if __name__ == "__main__":
    for name in SCENARIOS:
        build(scenario=name)
