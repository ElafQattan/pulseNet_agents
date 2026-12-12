import json
import math
import sqlite3
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "network.sqlite"
SOURCE = HERE / "network.json"
MAP = HERE / "city_network.svg"
OVERPASS = "https://overpass-api.de/api/interpreter"
PROPHETS_MOSQUE = (24.4672, 39.6111)
SIMPLIFY_DEG = 0.0003

SCHEMA = """
CREATE TABLE assets (asset_id TEXT PRIMARY KEY, name TEXT, kind TEXT, district TEXT, status TEXT, critical INTEGER,
                     attrs TEXT, metrics TEXT, config TEXT, description TEXT, hidden TEXT);
CREATE TABLE logs (ts TEXT, asset_id TEXT, level TEXT, message TEXT);
CREATE TABLE change_log (change_id TEXT PRIMARY KEY, ts TEXT, asset_id TEXT, who TEXT, change TEXT);
CREATE TABLE tickets (ticket_id TEXT PRIMARY KEY, created TEXT, asset_id TEXT, team TEXT, priority TEXT,
                      summary TEXT, status TEXT, created_by TEXT);
CREATE TABLE audit_log (ts TEXT, actor TEXT, action TEXT, detail TEXT);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
"""


def overpass(query, tries=5):
    for attempt in range(tries):
        try:
            body = urllib.parse.urlencode({"data": query}).encode()
            request = urllib.request.Request(OVERPASS, data=body, headers={"User-Agent": "pulsenet-research/1.0"})
            return json.load(urllib.request.urlopen(request, timeout=300))
        except OSError:
            time.sleep(20 * (attempt + 1))
    raise RuntimeError("Overpass did not answer")


def rings(relation):
    parts = [[(p["lat"], p["lon"]) for p in m["geometry"]] for m in relation.get("members", [])
             if m.get("role") == "outer" and "geometry" in m]
    out = []
    while parts:
        ring = parts.pop(0)
        while ring[0] != ring[-1]:
            for i, part in enumerate(parts):
                if part[0] == ring[-1]:
                    ring += part[1:]
                    break
                if part[-1] == ring[-1]:
                    ring += part[::-1][1:]
                    break
            else:
                break
            parts.pop(i)
        out.append(ring)
    return out


def simplify(points, tolerance=SIMPLIFY_DEG):
    if len(points) < 3:
        return points
    if points[0] == points[-1]:
        far = max(range(len(points)), key=lambda i: math.dist(points[0], points[i]))
        return simplify(points[:far + 1], tolerance)[:-1] + simplify(points[far:], tolerance)
    (y1, x1), (y2, x2) = points[0], points[-1]
    length = math.hypot(x2 - x1, y2 - y1) or 1e-12
    far, index = 0.0, 0
    for i, (y, x) in enumerate(points[1:-1], 1):
        d = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / length
        if d > far:
            far, index = d, i
    if far <= tolerance:
        return [points[0], points[-1]]
    return simplify(points[:index + 1], tolerance)[:-1] + simplify(points[index:], tolerance)


def km_xy(lat, lon, origin=PROPHETS_MOSQUE):
    return ((lon - origin[1]) * 111.32 * math.cos(math.radians(origin[0])), (lat - origin[0]) * 110.57)


def centroid(ring):
    pts = [km_xy(*p) for p in ring]
    area = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        f = x1 * y2 - x2 * y1
        area, cx, cy = area + f, cx + (x1 + x2) * f, cy + (y1 + y2) * f
    area /= 2
    x, y = cx / (6 * area), cy / (6 * area)
    lat = PROPHETS_MOSQUE[0] + y / 110.57
    lon = PROPHETS_MOSQUE[1] + x / (111.32 * math.cos(math.radians(PROPHETS_MOSQUE[0])))
    return round(lat, 5), round(lon, 5), abs(area)


def direction(bearing, zone):
    if zone == 0:
        return "C"
    return "NESW"[int(((bearing + 45) % 360) // 90)]


def districts_from_overpass(raw, picks):
    by_id = {r["id"]: r for r in raw["elements"] if r["type"] == "relation"}
    out = []
    for pick in picks:
        relation = by_id[pick["osm_relation"]]
        ring = max(rings(relation), key=len)
        lat, lon, area = centroid(ring)
        x, y = km_xy(lat, lon)
        bearing = round(math.degrees(math.atan2(x, y)) % 360)
        out.append({**pick, "ar": relation["tags"].get("name", pick.get("ar")),
                    "en": relation["tags"].get("name:en", pick.get("en")),
                    "direction": direction(bearing, pick["zone"]), "bearing": bearing,
                    "distance_km": round(math.hypot(x, y), 1), "area_km2": round(area, 1),
                    "centroid": [lat, lon],
                    "boundary": [[round(a, 5), round(b, 5)] for a, b in simplify(ring)]})
    return out


def fetch_districts(path=SOURCE):
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = ",".join(str(d["osm_relation"]) for d in data["districts"])
    raw = overpass(f"[out:json][timeout:240];relation(id:{ids});out geom;")
    data["districts"] = districts_from_overpass(raw, data["districts"])
    data["source"]["districts"].update(extracted=date.today().isoformat(),
                                        overpass_timestamp=raw["osm3s"]["timestamp_osm_base"])
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return data["districts"]


def write(db, case):
    db = Path(db)
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO assets VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    [(a["asset_id"], a["name"], a["kind"], a["district"], a["status"], int(a["critical"]),
                      json.dumps(a["attrs"]), json.dumps(a["metrics"]), json.dumps(a["config"]), a["description"],
                      json.dumps(a["hidden"])) for a in case["assets"].values()])
    con.executemany("INSERT INTO logs VALUES (?,?,?,?)", case["logs"])
    con.executemany("INSERT INTO change_log VALUES (?,?,?,?,?)", case["changes"])
    con.executemany("INSERT INTO meta VALUES (?,?)", [(k, json.dumps(v)) for k, v in case["meta"].items()])
    con.commit()
    con.close()
    return db


COLOURS = {"C": "#fde2e2", "N": "#dbeafe", "E": "#dcfce7", "S": "#ffedd5", "W": "#ede9fe"}


def draw_map(path=MAP, source=SOURCE):
    data = json.loads(source.read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in data["nodes"]}
    size, scale, cx, cy = 900, 44, 450, 470

    def xy(lat, lon):
        x, y = km_xy(lat, lon)
        return round(cx + x * scale, 1), round(cy - y * scale, 1)

    shared = {}
    for link in data["links"]:
        shared.setdefault(link["duct_id"], []).append(link["id"])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}" '
           'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="{size}" height="{size}" fill="#ffffff"/>',
           f'<text x="{size / 2}" y="32" text-anchor="middle" font-size="19" font-weight="700" fill="#1f2937">'
           'PulseNet city network: 13 Madinah districts</text>',
           f'<text x="{size / 2}" y="54" text-anchor="middle" font-size="12" fill="#6b7280">District boundaries '
           '© OpenStreetMap contributors (ODbL). Network synthetic. Orange = two links in one duct.</text>']
    for d in data["districts"]:
        points = " ".join(f"{x},{y}" for x, y in (xy(*p) for p in d["boundary"]))
        out.append(f'<polygon points="{points}" fill="{COLOURS[d["direction"]]}" stroke="#9ca3af" stroke-width="1"/>')
    for link in data["links"]:
        if link["role"] == "spur":
            continue
        (x1, y1), (x2, y2) = xy(nodes[link["a"]]["lat"], nodes[link["a"]]["lon"]), xy(nodes[link["b"]]["lat"],
                                                                                         nodes[link["b"]]["lon"])
        if link["kind"] == "microwave":
            style = 'stroke="#6366f1" stroke-width="2.5" stroke-dasharray="5 5"'
        elif len(shared[link["duct_id"]]) > 1:
            style = 'stroke="#f97316" stroke-width="3.5"'
        else:
            style = 'stroke="#374151" stroke-width="2.5"'
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {style}/>')
    for n in data["nodes"]:
        x, y = xy(n["lat"], n["lon"])
        if n["kind"] == "cell_site":
            out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#10b981"/>')
        elif n["kind"] == "aggregation_router":
            out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#1f2937"/>')
        elif n["kind"] == "core_router":
            out.append(f'<rect x="{x - 8}" y="{y - 8}" width="16" height="16" fill="#b91c1c"/>')
    labels = [(d["en"], *xy(*d["centroid"]), "#111827") for d in data["districts"]]
    labels += [(n["id"], *xy(n["lat"], n["lon"]), "#b91c1c") for n in data["nodes"] if n["kind"] == "core_router"]
    placed = []
    for text, x, y, colour in labels:
        w = 6.4 * len(text)
        for dx, dy in ((0, -11), (0, 20), (w / 2 + 10, 4), (-w / 2 - 10, 4), (0, -25), (0, 34)):
            box = (x + dx - w / 2, y + dy - 11, x + dx + w / 2, y + dy + 2)
            if not any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in placed):
                break
        placed.append(box)
        out.append(f'<text x="{x + dx}" y="{y + dy}" text-anchor="middle" font-size="11.5" font-weight="700" '
                   f'fill="{colour}" stroke="#ffffff" stroke-width="3" paint-order="stroke">{text}</text>')
    legend = [("#374151", "fiber"), ("#f97316", "fibers sharing a duct"), ("#6366f1", "microwave backup")]
    for i, (colour, label) in enumerate(legend):
        y = size - 70 + i * 18
        out.append(f'<line x1="30" y1="{y}" x2="60" y2="{y}" stroke="{colour}" stroke-width="3"/>'
                   f'<text x="68" y="{y + 4}" font-size="11.5" fill="#374151">{label}</text>')
    out.append(f'<circle cx="250" cy="{size - 70}" r="6" fill="#1f2937"/><text x="262" y="{size - 66}" '
               'font-size="11.5" fill="#374151">aggregation router</text>'
               f'<circle cx="250" cy="{size - 52}" r="3" fill="#10b981"/><text x="262" y="{size - 48}" '
               'font-size="11.5" fill="#374151">cell site (3 sectors)</text>'
               f'<rect x="243" y="{size - 41}" width="14" height="14" fill="#b91c1c"/><text x="262" y="{size - 30}" '
               'font-size="11.5" fill="#374151">core</text>')
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    return path


if __name__ == "__main__":
    import network
    network.Network(None)
    draw_map()
    print("wrote", DB, "and", MAP)
