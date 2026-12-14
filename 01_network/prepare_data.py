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


HOODS_QUERY = '[out:json][timeout:240];relation["boundary"="administrative"]["admin_level"="10"](24.35,39.45,24.62,39.80);out geom;'
RING_QUERY = '[out:json][timeout:240];way["highway"~"motorway|trunk"]["name:en"~"3rd Ring|King Khalid"](24.30,39.40,24.65,39.85);out geom;'
OUTSIDE_RING_KM = 10.0
SPUR_KM = 3.0
NEW_AREA_KM = 4.0
ARTICLES = ("AL", "AR", "AS", "ASH", "AN", "AD", "ADH", "AZ", "AT", "ATH", "ABU", "BANI", "BIR", "KING", "PRINCE", "DISTRICT", "SCHEME")


def bearing_of(x, y):
    return round(math.degrees(math.atan2(x, y)) % 360)


def ring_reach(raw):
    by_sector = {}
    for way in raw["elements"]:
        for p in way.get("geometry", []):
            x, y = km_xy(p["lat"], p["lon"])
            by_sector.setdefault(int(bearing_of(x, y) // 45), []).append(math.hypot(x, y))
    return {str(s): round(sorted(v)[len(v) // 2], 1) for s, v in sorted(by_sector.items()) if len(v) >= 20}


def short_id(name, taken):
    words = [w for w in "".join(c if c.isalpha() or c == " " else " " for c in name.upper()).split()]
    words = [w for w in words if w not in ARTICLES] or words
    for cand in (words[0], "".join(words[:2])):
        if cand not in taken:
            return cand
    return f"{words[0]}{len(taken)}"


def hoods_from_overpass(raw, reach):
    out = []
    for r in raw["elements"]:
        if r["type"] != "relation" or not rings(r):
            continue
        ring = max(rings(r), key=len)
        lat, lon, area = centroid(ring)
        x, y = km_xy(lat, lon)
        dist, bearing = math.hypot(x, y), bearing_of(x, y)
        if dist > reach.get(str(int(bearing // 45)), OUTSIDE_RING_KM):
            continue
        out.append({"osm_relation": r["id"], "ar": r["tags"].get("name"), "en": r["tags"].get("name:en") or r["tags"].get("name"),
                    "centroid": [lat, lon], "distance_km": round(dist, 1), "bearing": bearing, "area_km2": round(area, 1),
                    "boundary": [[round(a, 5), round(b, 5)] for a, b in simplify(ring)]})
    return sorted(out, key=lambda h: h["osm_relation"])


def link(a, b, kind, role, capacity, nodes, duct):
    length = round(1.3 * math.dist(km_xy(nodes[a]["lat"], nodes[a]["lon"]), km_xy(nodes[b]["lat"], nodes[b]["lon"])), 2)
    return {"id": None, "a": a, "b": b, "kind": kind, "role": role, "capacity_gbps": capacity, "length_km": max(length, 0.2),
            "latency_ms": round(0.1 + 0.005 * max(length, 0.2), 3), "duct_id": duct, "srlg": [duct.replace("DUCT", "SRLG")]}


def site_node(sid, name, district, lat, lon, rng, pci, zone):
    tech = "5G" if zone <= 2 or rng.random() < 0.5 else "4G"
    cap = 900 if tech == "5G" else 300
    base = (180, 420) if tech == "5G" else (70, 140)
    sectors = [{"id": f"CELL-{sid[5:]}-{i}", "tech": tech, "azimuth": az, "tilt": 4, "pci": pci + i - 1, "power_dbm": 43,
                "capacity_mbps": cap, "base_mbps": rng.randint(*base), "critical": False}
               for i, az in enumerate((0, 120, 240), 1)]
    return {"id": sid, "kind": "cell_site", "name": name, "district": district, "critical": False,
            "lat": round(lat, 5), "lon": round(lon, 5),
            "power": {"mains": True, "battery_kwh": 8, "battery_health": round(rng.uniform(0.7, 0.95), 2),
                      "generator": False},
            "sectors": sectors, "config": {"second_carrier": "disabled", "energy_saving": "disabled"}, "description": ""}


def extend_coverage(data, hoods, places, seed=2026):
    import random
    rng = random.Random(seed)
    nodes = {n["id"]: n for n in data["nodes"]}
    taken = {d["id"] for d in data["districts"]}
    homes = {d["osm_relation"] for d in data["districts"]}
    aggs = {d["id"]: tuple(d["centroid"]) for d in data["districts"]}
    near = lambda p, pool: min(pool, key=lambda k: math.dist(km_xy(*p), km_xy(*pool[k])))
    gap = lambda p: math.dist(km_xy(*p), km_xy(*aggs[near(p, aggs)]))
    rest = [h for h in hoods if h["osm_relation"] not in homes]
    while True:
        far = [h for h in rest if gap(tuple(h["centroid"])) > NEW_AREA_KM]
        if not far:
            break
        pick = max(far, key=lambda h: (sum(math.dist(km_xy(*h["centroid"]), km_xy(*o["centroid"])) <= NEW_AREA_KM
                                          for o in far), -h["osm_relation"]))
        did = short_id(pick["en"], taken)
        taken.add(did)
        x, y = km_xy(*pick["centroid"])
        zone = 2 if pick["distance_km"] < 6.5 else 3
        data["districts"].append({"id": did, "osm_relation": pick["osm_relation"], "zone": zone,
                                  "weight": {2: 1.0, 3: 0.8}[zone], "ar": pick["ar"], "en": pick["en"],
                                  "direction": direction(pick["bearing"], zone), "bearing": pick["bearing"],
                                  "distance_km": pick["distance_km"], "area_km2": pick["area_km2"],
                                  "centroid": pick["centroid"], "boundary": pick["boundary"],
                                  "added_for": "coverage up to the Third Ring Road"})
        aggs[did] = tuple(pick["centroid"])
        homes.add(pick["osm_relation"])
        rest.remove(pick)
    place_area = {}
    for p in places:
        if p.get("own_area"):
            did = p["own_area"]
            x, y = km_xy(*p["at"])
            data["districts"].append({"id": did, "osm_relation": p["osm"], "zone": 3, "weight": 0.8, "ar": p["ar"],
                                      "en": p["en"], "direction": direction(bearing_of(x, y), 3), "bearing": bearing_of(x, y),
                                      "distance_km": round(math.hypot(x, y), 1), "area_km2": None,
                                      "centroid": p["at"], "added_for": p["why"]})
            aggs[did] = tuple(p["at"])
            place_area[did] = p
    weights = {d["id"]: d for d in data["districts"]}
    pci = max(s["pci"] for n in data["nodes"] if n["kind"] == "cell_site" for s in n["sectors"]) + 1
    count = {}
    for n in data["nodes"]:
        if n["kind"] == "cell_site":
            count[n["district"]] = count.get(n["district"], 0) + 1
    new_nodes, new_links = [], []
    for did in [d for d in aggs if f"AGG-{d}" not in nodes]:
        lat, lon = aggs[did]
        new_nodes.append({"id": f"AGG-{did}", "kind": "aggregation_router", "name": f"{weights[did]['en']} aggregation router",
                          "district": did, "critical": False, "lat": lat, "lon": lon,
                          "config": {"route_filter": "enabled", "qos_policy": "DEFAULT"}, "description": ""})
        devices = {"camera": rng.randint(20, 45), "sensor": rng.randint(200, 320), "smart_pole": rng.choice((10, 15, 20))}
        new_nodes.append({"id": f"IOT-GW-{did}", "kind": "iot_gateway", "name": f"{weights[did]['en']} IoT gateway",
                          "district": did, "critical": False, "attached_to": f"AGG-{did}", "lat": lat,
                          "lon": round(lon + 0.0012, 5), "devices": devices, "capacity_mbps": 1000,
                          "config": {"network_access": "normal"}, "description": ""})
    all_nodes = {**nodes, **{n["id"]: n for n in new_nodes}}
    sites = [(h["en"], tuple(h["centroid"]), h) for h in hoods if h["osm_relation"] not in
             {d["osm_relation"] for d in data["districts"] if not d.get("added_for")}]
    for did, p in place_area.items():
        for i, (dy, dx) in enumerate(((0.006, 0), (-0.004, 0.006), (-0.004, -0.006))):
            sites.append((f"{p['en']} {i + 1}", (p["at"][0] + dy, p["at"][1] + dx), {"place": did}))
    for name, at, h in sorted(sites, key=lambda s: (s[1][0], s[1][1])):
        did = h.get("place") or near(at, {k: v for k, v in aggs.items() if k not in place_area})
        count[did] = count.get(did, 0) + 1
        sid = f"SITE-{did}-{count[did]:02d}"
        node = site_node(sid, f"{name} cell site", did, at[0], at[1], rng, pci, weights[did]["zone"])
        if h.get("osm_relation"):
            node["neighbourhood"] = {"en": h["en"], "ar": h["ar"], "osm_relation": h["osm_relation"]}
        pci += 3
        new_nodes.append(node)
        all_nodes[sid] = node
        spur = link(sid, f"AGG-{did}", "fiber", "spur", 10, all_nodes, f"DUCT-{sid[5:]}")
        spur["id"] = f"SPUR-{sid[5:]}"
        new_links.append(spur)
    linked = {(l["a"], l["b"]) for l in data["links"]} | {(l["b"], l["a"]) for l in data["links"]}
    duct = 0
    for did in [d for d in aggs if f"AGG-{d}" not in nodes]:
        others = sorted((k for k in aggs if k != did), key=lambda k: math.dist(km_xy(*aggs[did]), km_xy(*aggs[k])))
        for other in others[:2]:
            a, b = f"AGG-{did}", f"AGG-{other}"
            if (a, b) in linked:
                continue
            duct += 1
            trunk = link(a, b, "fiber", "trunk", 40, all_nodes, f"DUCT-X{duct}")
            trunk["id"] = f"FIBER-{did}-{other}"
            new_links.append(trunk)
            linked |= {(a, b), (b, a)}
    data["nodes"] += new_nodes
    data["links"] += new_links
    return data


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
    size, scale, cx, cy = 900, 27, 410, 450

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
           f'PulseNet city network: {len(data["districts"])} Madinah districts, {sum(n["kind"] == "cell_site" for n in data["nodes"])} cell sites</text>',
           f'<text x="{size / 2}" y="54" text-anchor="middle" font-size="12" fill="#6b7280">District boundaries '
           '© OpenStreetMap contributors (ODbL). Network synthetic. Orange = two links in one duct.</text>']
    for d in [d for d in data["districts"] if d.get("boundary")]:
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
