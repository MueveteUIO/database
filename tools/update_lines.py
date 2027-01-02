"""Draws every line of the dataset on the streets of OpenStreetMap.

For each direction of each line in catalog.py: joins the streets of its
relation into the path the bus drives (trace.py), puts its stops in order
along it, and fills the stretches without stops with the ones mapped on the
side of the street where that bus passes. What a rider knows about a line
(names, hours, colours, ids) stays as it was.

    python -I tools/osm_pbf.py ecuador.osm.pbf streets.json
    python -I tools/update_lines.py streets.json [--write]
    python -I tools/name_stops.py streets.json --write
"""
import bisect
import collections
import datetime
import json
import math
import pathlib
import re
import sys
import unicodedata
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # -I drops it
import announced  # noqa: E402
import by_street  # noqa: E402
import catalog  # noqa: E402
import contracts  # noqa: E402
import streets as st  # noqa: E402
import trace as tr  # noqa: E402
from name_stops import NAMELESS, Corners, tidy  # noqa: E402

PREFIX = {
    "metro": "metro", "trolebus": "trole", "ecovia": "eco", "corredor": "corr", "bus_urbano": "bus",
    "alimentador": "ali", "interparroquial": "inter",
}
TRUNK = {"trolebus", "ecovia", "corredor"}
STREET = {"bus_urbano", "alimentador", "interparroquial"}
ORDER = list(PREFIX)

REACH = 60  # metres from the path to a stop the relation lists
SIDE = 25  # and to one it does not
EMPTY = 700  # metres without a mapped stop where the bus still takes people on
EVERY = 400  # and how far apart the corners are there
APART = 280  # metres between two stops nobody listed
LONELY = 900  # a stretch this long accepts stops across the street
DETAIL = 3  # metres the drawn line may leave the street


# Private companies without a colour of their own.
COLORS = ["#8D4B2F", "#6D4C41", "#7B5E2A", "#5D4037", "#8A3D3D", "#4E5B31",
           "#2F5D62", "#5B3F6B", "#7A4A1E", "#3F5370"]


# ---------------------------------------------------------------- geometry

def simplify(pts, eps):
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        far, at = eps, None
        for k in range(i + 1, j):
            d = st.project(pts[k], pts[i], pts[j])[0]
            if d > far:
                far, at = d, k
        if at is not None:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return [pts[k] for k in sorted(keep)]


class Path:
    """A path in metres, with fast lookups of what is near it."""

    def __init__(self, roads, nodes):
        self.nodes, self.pts = nodes, [roads.pos[n] for n in nodes]
        self.cum = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + st.dist(a, b))
        self.length = self.cum[-1]
        self.grid = st.Segments()
        self.one = []
        for i, (a, b) in enumerate(zip(self.pts, self.pts[1:])):
            self.grid.add(a, b, (i,))
            edge = [e for e in roads.adj.get(nodes[i], ()) if e[0] == nodes[i + 1]]
            self.one.append(bool(edge) and tr.oneway(roads.ways[edge[0][3]]) != 0)

    def passes(self, p, reach):
        """Each time the path goes by [p]: (metres along, distance, metres
        to the right of the bus, one-way street?)."""
        hits = []
        for d, t, q, a, b, (i,) in self.grid.near(p, reach):
            m = st.dist(a, b) or 1
            right = ((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / m
            hits.append((self.cum[i] + t * m, d, right if d < abs(right) + 5 else 0.0, self.one[i]))
        hits.sort()
        out = []
        for h in hits:
            if out and h[0] - out[-1][-1][0] < 120:
                out[-1].append(h)
            else:
                out.append([h])
        return [min(g, key=lambda h: h[1]) for g in out]


# ------------------------------------------------------------------- stops

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40].strip("_") or "x"


def words(name):
    return slug(name).split("_")


class Stops:
    def __init__(self, roads, data):
        self.all, self.grid = [], {}
        for s in data["stops"]:
            self.add(dict(s, xy=st.xy((s["lat"], s["lng"]))))
        self.by_id = {s["id"]: s for s in self.all}
        # Stops only trunk lines use are stations: a street bus cannot stop
        # there unless its own relation says so.
        users = collections.defaultdict(set)
        for r in roads.routes.values():
            # By name: feeders say "Metrobus-Q" everywhere else.
            trunk = bool(re.match(r"trolebus|ecov[ií]a|metrobus|corredor", r["tags"].get("name") or "", re.I))
            for n in r["stops"]:
                users[n].add(trunk)
        self.roads = st.Segments()
        for w in roads.ways.values():
            for a, b in zip(w["nodes"], w["nodes"][1:]):
                self.roads.add(roads.pos[a], roads.pos[b], ())
        self.osm = {}
        self.street = st.Segments()
        # A stop drawn twice within a few steps is one: the dataset's, if it
        # has it, or the first that was mapped.
        spots = st.Segments()
        order = sorted(roads.stops.items(), key=lambda s: (self.at(s[1][0], 1.5) is None, int(s[0])))
        for n, (p, name) in order:
            mine = self.at(p, 1.5)
            twin = None if mine else next((h[-1] for h in spots.near(p, 8)), None)
            if twin:
                self.osm[n] = self.osm[twin]
                continue
            spots.add(p, p, n)
            if mine:
                mine["mapped"] = True
            self.osm[n] = mine or dict(id=None, name=name or "", xy=p, modes=[], osm=n)
            if users[n] == {True}:
                continue
            near = self.roads.near(p, 40)
            self.osm[n]["curb"] = near[0][0] if near else 40.0
            self.street.add(p, p, self.osm[n])

    def add(self, s):
        self.all.append(s)
        self.grid.setdefault((s["xy"][0] // 100, s["xy"][1] // 100), []).append(s)

    def near(self, p, r):
        cx, cy, k = int(p[0] // 100), int(p[1] // 100), int(r // 100) + 1
        out = [(st.dist(p, s["xy"]), s) for x in range(cx - k, cx + k + 1) for y in range(cy - k, cy + k + 1)
               for s in self.grid.get((x, y), ())]
        return sorted((h for h in out if h[0] <= r), key=lambda h: h[0])

    def at(self, p, r, ids=None):
        return next((s for _, s in self.near(p, r) if ids is None or s["id"] in ids), None)

    def use(self, s, mode):
        """The dataset's stop for [s], which [mode] serves: the same one, one
        that is the same place, or a new one."""
        if s["id"] is None and not s.get("kept"):
            for d, o in self.near(s["xy"], 30):
                modes = set(o["modes"])
                if "metro" in modes or (d > 12 and not modes & STREET and mode in STREET):
                    continue
                same = NAMELESS.match(s["name"] or "na") or NAMELESS.match(o["name"]) or slug(o["name"]) == slug(s["name"])
                # Two stops OpenStreetMap maps apart stay apart.
                if not o.get("mapped") and (d <= 8 or same and d <= 25):
                    s = o
                    break
            else:
                s["kept"], s["mapped"] = True, "osm" in s
                self.add(s)
        s.setdefault("used", set()).add(mode)
        return s


def in_order(path, wanted, reach=REACH):
    """The stops of [wanted] along the path, in the order given: the longest
    run that goes forward. [(metres, stop)]."""
    cand = [(k, m, d) for k, s in enumerate(wanted) for m, d, _, _ in path.passes(s["xy"], reach)]
    best = []
    for i, (k, m, d) in enumerate(cand):
        top = max(((best[j][0], j) for j in range(i) if cand[j][0] < k and cand[j][1] < m - 5), default=(0, None))
        best.append((top[0] + 1 - d / 1000, top[1]))
    if not best:
        return []
    i = max(range(len(best)), key=lambda j: best[j][0])
    out = []
    while i is not None:
        out.append((cand[i][1], wanted[cand[i][0]]))
        i = best[i][1]
    return out[::-1]


def by_place(path, wanted, reach=REACH):
    """The same when the order of [wanted] means nothing."""
    out = []
    for s in wanted:
        hits = path.passes(s["xy"], reach)
        if hits:
            m, *_ = min(hits, key=lambda h: h[1] + (0 if h[2] >= -8 else 15))
            out.append((m, s))
    return sorted(out, key=lambda h: h[0])


def unlisted(stops, path, chosen, room):
    """Adds the stops the bus passes and its relation leaves out, wherever
    the listed ones leave more than [room] metres."""
    seen = {id(s) for _, s in chosen}
    right, rest, found = [], [], {}
    for a, b in zip(path.pts, path.pts[1:]):
        steps = max(1, int(st.dist(a, b) // 60) + 1)
        for k in range(steps):
            p = a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps
            for *_, s in stops.street.near(p, 60):
                found[id(s)] = s
    for s in found.values():
        if id(s) in seen:
            continue
        for m, d, side, one in path.passes(s["xy"], SIDE):
            # Beside another street: it belongs to the buses of that one.
            mine = d <= s["curb"] + 6 and side >= (-8 if one else -3)
            (right if mine else rest).append((m, d, s))
    marks = [m for m, _ in chosen]
    added = 0

    def offer(options, room):
        nonlocal added
        for m, _, s in sorted(options, key=lambda o: (round(o[0], 1), round(o[1], 1), o[2]["xy"])):
            i = bisect.bisect(marks, m)
            before = marks[i - 1] if i else -1e9
            after = marks[i] if i < len(marks) else 1e9
            if id(s) in seen or m - before < APART or after - m < APART:
                continue
            if min(after, path.length) - max(before, 0) < room:
                continue
            marks.insert(i, m)
            chosen.insert(i, (m, s))
            seen.add(id(s))
            added += 1

    # Gaps are measured before filling them: inside one, all its stops count.
    if room:
        edges = [0.0, *marks, path.length]
        wide = [(a, b) for a, b in zip(edges, edges[1:]) if b - a > room]
        right = [o for o in right if any(a < o[0] < b for a, b in wide)]
    offer(right, 0)
    offer(rest, LONELY * 1.5)
    return added


def terminal(stops, path, chosen, last, mode, hub=None):
    """The bus has to start and end somewhere people can board it."""
    p = path.pts[-1 if last else 0]
    m = path.length if last else 0.0
    if hub:
        while chosen and abs(chosen[-1 if last else 0][0] - m) <= 250:
            chosen.pop(-1 if last else 0)
        chosen.insert(len(chosen) if last else 0, (m, hub))
        return
    if chosen and abs(chosen[-1 if last else 0][0] - m) <= 250:
        return
    have = {id(s) for _, s in chosen}
    hubs = {h[2] for h in catalog.HUBS.values()}
    near = [s for _, s in stops.near(p, 250 if mode == "alimentador" else 100) if s["id"] in hubs]
    near += [s for *_, s in sorted(stops.street.near(p, 80), key=lambda h: (round(h[0], 1), h[-1]["xy"]))]
    near += [s for _, s in stops.near(p, 120) if not s.get("kept") and set(s["modes"]) & STREET]
    # Or the terminal another line, or the other direction, needed here.
    near += [s for _, s in stops.near(p, 80) if "osm" not in s and "metro" not in s["modes"]]
    s = next((s for s in near if id(s) not in have), None) or dict(id=None, name="", xy=p, modes=[])
    chosen.insert(len(chosen) if last else 0, (m, s))


# ------------------------------------------------------------------- lines

def closest(roads, p):
    return min(roads.adj, key=lambda n: st.dist(roads.pos[n], p))


def lean(roads, path, listed):
    """How sure it is that the bus drives [path] in this direction, from -5
    to 5: one-way streets, the order of its stops and their side."""
    along = against = 0.0
    for a, b in zip(path.nodes, path.nodes[1:]):
        for n, m, _, w in roads.adj.get(a, ()):
            if n == b:
                one = tr.oneway(roads.ways[w]) * (1 if follows(roads.ways[w]["nodes"], a, b) else -1)
                along, against = along + m * (one > 0), against + m * (one < 0)
                break
    out = 3 * (along - against) / max(along + against, 1000)
    sides = [h[2] for s in listed for h in path.passes(s["xy"], 25)[:1] if not h[3] and abs(h[2]) > 2]
    if len(sides) >= 4:
        out += sum(1 if x > 0 else -1 for x in sides) / len(sides)
    if len(listed) >= 6:
        back = Path(roads, path.nodes[::-1])
        out += (len(in_order(path, listed)) - len(in_order(back, listed))) / len(listed)
    return out


def follows(nodes, a, b):
    return any(x == a and y == b for x, y in zip(nodes, nodes[1:]))


def from_hub(roads, nodes, hub, back):
    """Moves the start (or the end) of a path to the station [hub]."""
    q = nodes[::-1] if back else nodes
    if st.dist(roads.pos[q[0]], roads.pos[hub]) < 250:
        return nodes
    best = None
    for k in range(0, len(q) - 1, 3):
        if st.dist(roads.pos[q[k]], roads.pos[hub]) > 2500:
            continue
        link = roads.link(q[k], hub) if back else roads.link(hub, q[k])
        if link and (best is None or roads.length(link) < best[0]):
            best = roads.length(link), k, link
    _, k, link = best
    return nodes[: len(nodes) - k] + link[1:] if back else link[:-1] + nodes[k:]


def shape(path):
    pts = simplify(path.pts, DETAIL)
    out = []
    for x, y in pts:
        p = [round(y / st.KY, 5), round(x / st.KX, 5)]
        if not out or out[-1] != p:
            out.append(p)
    return out


def direction(roads, stops, rel):
    """One direction of a line: path, listed stops, facts, how sure it is."""
    listed = [stops.osm[n] for n in roads.routes[rel]["stops"] if n in stops.osm]
    nodes, facts = tr.trace(roads, roads.routes[rel])
    if not nodes:
        raise SystemExit(f"{rel}: {facts['why']}")
    path = Path(roads, nodes)
    sure = lean(roads, path, listed)
    if sure < -0.2:
        path, sure = Path(roads, nodes[::-1]), -sure
    return dict(rel=rel, path=path, listed=listed, sure=sure, added=facts["added"])


def price(roads, path):
    """What Roads.link pays for [path]: metres, dearer on the streets a bus avoids."""
    return sum(min(m * k for j, m, k, _ in roads.adj[a] if j == b) for a, b in zip(path, path[1:]))


def beside(roads, p, reach=60):
    """The places of the streets around [p] where a bus may pass: the nearest
    node of each, for a dual carriageway has two and only one is ours."""
    p = st.xy(p)
    if not hasattr(roads, "spots"):
        roads.spots = st.Segments()
        for n in roads.adj:
            roads.spots.add(roads.pos[n], roads.pos[n], n)
    near = {}
    for h in roads.spots.near(p, reach):
        d, n = h[0], h[-1]
        for *_, w in roads.adj[n]:
            near[w] = min(near.get(w, (reach, n)), (d, n))
    return sorted({n for _, n in near.values()}) or [closest(roads, p)]


def joined(roads, stops, places, back=False):
    """One direction of a line nobody has mapped: the cheapest drive through
    its [places] (announced.py), backwards if [back]. The same as direction()."""
    options, listed = [], []
    for at in reversed(places) if back else places:
        if isinstance(at, tuple):
            options.append([[n] for n in beside(roads, at[:2])])
            continue
        d = direction(roads, stops, at["back" if back else "there"])
        ends = [min(d["path"].passes(st.xy(at[k]), 300), key=lambda h: h[1])[0] for k in ("ba" if back else "ab")]
        if ends[0] >= ends[1]:
            raise SystemExit(f"{d['rel']}: va al revés entre {at['a']} y {at['b']}")
        part = cut(roads, d["path"], *ends)
        options.append([part.nodes])
        listed += [s for s in d["listed"] if part.passes(s["xy"], REACH)]
    # The cheapest way to reach each option of each place, one place at a time.
    best = [(0.0, o) for o in options[0]]
    for row in options[1:]:
        ahead = []
        for o in row:
            ways = [(c + price(roads, link), c, p, link) for c, p in best if (link := roads.link(p[-1], o[0]))]
            if ways:
                total, _, p, link = min(ways, key=lambda w: w[0])
                ahead.append((total, p + link[1:] + o[1:]))
        best = ahead
    nodes = min(best, key=lambda b: b[0])[1]
    return dict(rel=None, path=Path(roads, nodes), listed=listed, sure=5.0, added=1.0, named=named(places))


def named(places):
    """The places a source calls by name: people board there."""
    return [dict(id=None, name=p[2], xy=st.xy(p[:2]), modes=[]) for p in places if isinstance(p, tuple) and len(p) > 2]


def beyond(roads, d, places, back):
    """[d] and the streets that follow its last mapped one, through [places]:
    they come first on the way [back]."""
    nodes = d["path"].nodes
    q = nodes[::-1] if back else nodes
    for p in places:
        ways = []
        for n in beside(roads, p[:2]):
            link = roads.link(n, q[-1]) if back else roads.link(q[-1], n)
            if link:
                ways.append((price(roads, link), link[::-1] if back else link))
        q = q + min(ways)[1][1:]
    new = Path(roads, q[::-1] if back else q)
    return dict(d, path=new, added=max(d["added"], 1 - d["path"].length / new.length), named=named(places))


def turned(roads, d):
    return dict(d, path=Path(roads, d["path"].nodes[::-1]), sure=-d["sure"])


def place_stops(stops, d, mode, known, hub, hub_last, say):
    path, listed = d["path"], d["listed"]
    chosen = []
    if len(listed) >= 6:
        chosen = max(in_order(path, listed), in_order(path, listed[::-1]), key=len)
        if len(chosen) < 0.7 * len(listed):
            again = by_place(path, listed)
            if len(again) > len(chosen):
                say(f"{d['rel']}: paradas en desorden: {len(chosen)} en fila, {len(again)} de {len(listed)} sobre el trazado")
                chosen = again
    d["added_stops"] = 0
    if mode not in STREET:
        if len(chosen) < 6:
            chosen = by_place(path, known)
    else:
        few = len(chosen) < 6 or path.length / len(chosen) > 1600
        room = 0 if few else 1200 if mode == "interparroquial" else LONELY
        d["added_stops"] = unlisted(stops, path, chosen, room)
        for s in d.get("named", ()):
            hits = path.passes(s["xy"], 60)
            if not hits:
                continue
            m = min(hits, key=lambda h: h[1])[0]
            near = [(abs(m - o), k) for k, (o, _) in enumerate(chosen) if abs(m - o) <= 250]
            if not near:
                bisect.insort(chosen, (m, s), key=lambda c: c[0])
            elif not chosen[min(near)[1]][1]["name"]:
                chosen[min(near)[1]][1]["name"] = s["name"]
        terminal(stops, path, chosen, False, mode, None if hub_last else hub)
        terminal(stops, path, chosen, True, mode, hub if hub_last else None)
    out = []
    for m, s in chosen:
        s = stops.use(s, mode)
        if not out or out[-1][1] is not s:
            out.append((m, s))
    return out


SCHEDULE = {
    "feeder": (("05:00", "22:30"), ("06:00", "21:30"), ("06:00", "20:30")),
    "valley": (("05:00", "21:00"), ("05:30", "20:30"), ("06:00", "20:00")),
    # The middle of the 83 that the contracts give.
    "urban": (("05:15", "20:50"), ("05:30", "20:00"), ("06:00", "19:20")),
}
URBAN = dict(headway=(8, 10), weekend=12, kmh=15)


def new_line(n, today):
    kind = n["kind"]
    line = {}
    if kind == "feeder" or n.get("feeder"):
        op, color, _ = catalog.HUBS[n["hub"]]
        line.update(
            id=f"ali_{slug(n['hub'])}_{slug(n['place'])}", code=n["code"],
            name=f"Alimentador {'' if n['hub'].startswith('Terminal') else 'Estación '}{n['hub']} – {n['place']}", mode="alimentador", operator=op, color=color,
            popularName="Alimentador", badge=n.get("badge") or f"Alimentador {n['place']}",
            sign=f"{n['hub']} – {n['place'].split(' por ')[0]}")
        kmh, headway = 15, n.get("headway") or (10, 15)
    elif kind == "valley":
        line.update(
            id=n["id"], code=n["code"], name=f"Interparroquial {n['company']} {n['sign']}", mode="interparroquial",
            operator=f"Compañía {n['company']}", color="#00897B", popularName=n["company"], badge=n["badge"],
            sign=n["sign"])
        kmh, headway = n["kmh"], n.get("headway", (10, 15))
    elif kind == "announced":
        line.update(
            id=n["id"], code=n["code"], name=f"Interparroquial {n['company']} {n['sign']}", mode="interparroquial",
            operator=n["operator"], color="#00897B", popularName=n["company"], badge=n["badge"], sign=n["sign"])
        kmh, headway = n["kmh"], n.get("headway", (10, 15))
    else:
        line.update(
            id=f"bus_{slug(n['company'])}_{n['code'].lower()}", code=n["code"],
            name=f"Bus {n['company']} {n['code']} {n['sign']}", mode="bus_urbano",
            operator=f"Operadora privada {n['company']} (concesión municipal)",
            color=COLORS[zlib.crc32(slug(n["company"]).replace("_", " ").upper().encode()) % len(COLORS)], popularName=n["company"],
            badge=n["badge"], sign=n["sign"])
        kmh, headway = URBAN["kmh"], URBAN["headway"]
    line.update(oneWay=False, avgSpeedKmh=kmh, verified=False, **hours(n.get("hours") or SCHEDULE.get(kind, SCHEDULE["valley"]), headway))
    return line


def hours(days, headway):
    return {"headwayMin": {"peak": headway[0], "offPeak": headway[1]},
            "schedule": {k: d and {"start": d[0], "end": d[1]} for k, d in zip(announced.WEEK, days)}}


def main(source, write):
    today = datetime.date.today().isoformat()
    text = st.DATA.read_text(encoding="utf-8")
    data = json.loads(text)
    data["lines"] = [l for l in data["lines"] if l["id"] not in catalog.GONE]
    guessed = {s["id"] for s in data["stops"] if s.get("approx")}  # corners() puts them again
    data["stops"] = [s for s in data["stops"] if s["id"] not in guessed]
    for line in data["lines"]:
        for key in ("stopIds", "returnStopIds"):
            if key in line:
                line[key] = [s for s in line[key] if s not in guessed]
    before = {l["id"]: {k: v for k, v in l.items() if k != "sections"} for l in json.loads(text)["lines"]}
    roads = tr.Roads(source)
    stops = Stops(roads, data)
    old = {l["id"]: l for l in data["lines"]}
    new = [(new_line(n, today), n) for n in catalog.NEW + [
        dict(r, kind="announced") for r in announced.ROUTES + announced.FEEDERS] + contracts.ROUTES]
    fresh = {l["id"]: (l, n) for l, n in new}
    assert len(fresh) == len(new)
    for line in data["lines"]:
        line.pop("sections", None)  # section_fares.py writes them again
        if line["id"] in fresh:
            # The hours of a feeder come after this, from trunk_lines.py.
            known = ("headwayMin", "schedule") if line["mode"] == "alimentador" else ()
            line.update({k: v for k, v in fresh[line["id"]][0].items() if k not in known})
        elif line["id"] in catalog.FEEDER_BADGES:
            line["badge"] = f"Alimentador {catalog.FEEDER_BADGES[line['id']]}"
    data["lines"] += [l for l, _ in new if l["id"] not in old]
    for line in data["lines"]:
        line.update(announced.RENAMED.get(line["id"], {}))
        if line["id"] in announced.HOURS:
            *days, headway, _ = announced.HOURS[line["id"]]
            line.update(hours(days, headway))
        elif line["id"] in contracts.HOURS:
            line.update(contracts.hours(line["id"]))
        elif line["mode"] == "bus_urbano":
            line.update(hours(SCHEDULE["urban"], URBAN["headway"]), weekendHeadwayMin=dict.fromkeys(announced.WEEK[1:], URBAN["weekend"]))
        if line["id"] in contracts.SPEED:
            line["avgSpeedKmh"] = contracts.SPEED[line["id"]]
        elif line["mode"] == "bus_urbano":
            line["avgSpeedKmh"] = URBAN["kmh"]
    driver, ways = by_street.Driver(roads), []

    for line in data["lines"]:
        i = line["id"]
        n = fresh.get(i, (None, None))[1]
        if n and "streets" in n:
            go, ret = (driven(roads, driver, items) for items in n["streets"])
            contracts.check(n, go["path"].length + ret["path"].length)
            ways += work(roads, stops, line, go, ret, None, False, today)
            line.update(source=contracts.FOLDERS, notes=contracts.DRAWN + contracts.SAID)
            continue
        if n and n["kind"] == "announced":
            go, ret = (joined(roads, stops, n["places"], back) for back in (False, True))
            ways += work(roads, stops, line, go, ret, None, False, today)
            line.update(source=n["source"], notes=n["notes"])
            continue
        there, back = n["rel"] if n else catalog.RELATIONS.get(i, (None, None))
        if not there:
            print(f"{i}: sin relación, se queda como estaba")
            for s in line["stopIds"]:
                stops.by_id[s].setdefault("used", set()).add(line["mode"])
                stops.by_id[s]["served"] = True
            continue
        hub = catalog.HUBS[n["hub"]][2] if n and n["kind"] == "feeder" else None
        go, ret = direction(roads, stops, there), direction(roads, stops, back) if back else None
        ways += work(roads, stops, line, go, ret, hub and stops.by_id[hub], bool(n and n.get("hub") == "El Labrador"), today)
        line["source"] = f"https://www.openstreetmap.org/relation/{there}"
        if i in announced.HOURS:
            line["notes"] = line["notes"].replace(ABOUT, announced.HOURS[i][-1])
        elif i in contracts.HOURS:
            line["notes"] = line["notes"].replace(ABOUT, contracts.SAID)

    corners(roads, stops, ways)
    finish(data, stops, source)
    for line in data["lines"]:
        line["sign"] = catalog.spoken(line)
        was = before.get(line["id"], {})
        later = {"lastVerified": today, "trust": None, "verified": None}  # trust.py writes the last two
        if line["mode"] not in ("bus_urbano", "interparroquial"):
            later |= dict.fromkeys(("notes", "schedule", "headwayMin"))  # trunk_lines.py writes them
        if {**was, **later} == {**line, **later}:
            line["lastVerified"] = was["lastVerified"]
        else:
            print(f"cambia {line['id']}")
    if write:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        st.DATA.write_text(text, encoding="utf-8", newline="\n")
        print(f"{st.DATA.name}: {len(text.encode()) / 1e3:.0f} kB")


def cut(roads, path, first, last):
    """The part of [path] between two distances."""
    i = max(0, bisect.bisect_right(path.cum, first) - 1)
    j = min(len(path.nodes), bisect.bisect_left(path.cum, last) + 1)
    return Path(roads, path.nodes[i:j])


def work(roads, stops, line, go, ret, hub, moved, today):
    def say(msg):
        print(f"{line['id']}: {msg}")

    mode = line["mode"]
    known = [stops.by_id[s] for s in line.get("stopIds", ())]

    def ends(d):
        return d["path"].pts[0], d["path"].pts[-1]

    if ret:
        (a, b), (c, d) = ends(go), ends(ret)
        if st.dist(a, c) + st.dist(b, d) < st.dist(a, d) + st.dist(b, c):
            weak = min(go, ret, key=lambda x: abs(x["sure"]))
            say(f"ida y vuelta iban igual; se gira {weak['rel']} (seguridad {go['sure']:.2f} y {ret['sure']:.2f})")
            if weak is go:
                go = turned(roads, go)
            else:
                ret = turned(roads, ret)
    # Which one leaves from A.
    a, b = ends(go)
    if hub:
        swap = st.dist(a, hub["xy"]) > st.dist(b, hub["xy"])
    else:
        swap = line["id"] in catalog.SWAPPED
    alone = False
    if swap and ret:
        go, ret = ret, go
    elif swap:
        alone = True  # only the way back is mapped: turned at the end
    if line["id"] in catalog.STARTS_AT:
        p = st.xy(catalog.STARTS_AT[line["id"]])
        m = min(go["path"].passes(p, 150), key=lambda h: h[1])[0]
        go["path"] = cut(roads, go["path"], m, go["path"].length)
        go["listed"] = known
    if moved:
        q = closest(roads, hub["xy"])
        go["path"] = Path(roads, from_hub(roads, go["path"].nodes, q, alone))
        if ret:
            ret["path"] = Path(roads, from_hub(roads, ret["path"].nodes, q, True))
    further = announced.BEYOND.get(line["id"])
    if further:
        go, ret = beyond(roads, go, further[0], False), beyond(roads, ret, further[0], True)
        line.update(further[2])
    before = announced.BEFORE.get(line["id"])
    if before:
        inward, outward, *further = before
        ret, go = beyond(roads, ret, inward, False), beyond(roads, go, outward, True)
        line.update(further[1])
        further = [None, further[0]]
    if hub:
        far = st.dist(ends(go)[alone], hub["xy"])
        if far > 250:
            say(f"empieza a {far:.0f} m de {hub['id']}")

    first = place_stops(stops, go, mode, known, hub, alone, say)
    second = place_stops(stops, ret, mode, known, hub, True, say) if ret else None
    shut = announced.SKIPPED.get(line["id"], ())
    first = [(m, s) for m, s in first if s.get("id") not in shut]
    second = second and [(m, s) for m, s in second if s.get("id") not in shut]
    if mode not in STREET:
        # A trunk line is its stations: past the last one there is a depot.
        go["path"] = cut(roads, go["path"], first[0][0], first[-1][0])
        if ret:
            ret["path"] = cut(roads, ret["path"], second[0][0], second[-1][0])
    if ret:
        (a, b), (c, d) = ends(go), ends(ret)
        gaps, ratio = (st.dist(c, b), st.dist(d, a)), ret["path"].length / go["path"].length
        if max(gaps) > 1500 or not 0.5 < ratio < 2:
            say(f"la vuelta {ret['rel']} no cierra: extremos a {gaps[0]:.0f} y {gaps[1]:.0f} m, {ratio:.2f} veces la ida")
            ret = second = None
    if alone:
        go = turned(roads, go)
        first = [(go["path"].length - m, s) for m, s in reversed(first)]

    for k in ("returnStopIds", "returnShape", "shapeInferred"):
        line.pop(k, None)
    both = [d for d in (go, ret) if d]
    line["stopIds"] = [s for _, s in first]
    line["shape"] = shape(go["path"])
    if ret:
        line["returnStopIds"] = [s for _, s in second]
        line["returnShape"] = shape(ret["path"])
    for s in line["stopIds"] + line.get("returnStopIds", []):
        s["served"] = True
    guessed = max(d["added"] for d in both)
    if guessed > 0.25 or further:
        line["shapeInferred"] = True
        line["verified"] = False
    line["lengthKm"] = round(go["path"].length / 1000, 1)
    line["lastVerified"] = today
    line["notes"] = note(ret, moved, guessed, sum(d.get("added_stops", 0) for d in both),
                         sum(map(len, filter(None, (first, second)))), further and further[1])
    out = [(line, "stopIds", go["path"], first)] + ([(line, "returnStopIds", ret["path"], second)] if ret else [])
    longest = max((b - a for (a, _), (b, _) in zip(first, first[1:])), default=0)
    a, b = first[0][1]["name"], first[-1][1]["name"]
    head, tail = line["sign"].split(" – ")[0], line["sign"].split(" – ")[-1]
    score = alike(head, a) + alike(tail, b) - alike(head, b) - alike(tail, a)
    print(f"{line['id']:40} {go['path'].length/1000:5.1f} km {len(first):3} p, máx {longest:5.0f} m | "
          + (f"{ret['path'].length/1000:5.1f} km {len(second):3} p" if ret else "    =        ")
          + f" | +{guessed:4.0%} {go['sure']:5.2f} | {'AL REVÉS ' if score < 0 else ''}{line['sign']} = {a[:26]} > {b[:26]}")
    return out


def driven(roads, driver, items):
    """One direction of a route told street by street. The same as direction()."""
    nodes, out, on = driver.drive(items)
    if out:
        print(f"    no encuentra {', '.join(out)}")
    return dict(rel=None, path=Path(roads, nodes), listed=[], sure=5.0, added=1 - on)


FAST = re.compile(r"sim[oó]n bol[ií]var|autopista|ruta viva|collas|t[uú]nel|intercambiador|bypass|alpachaca|colectora", re.I)
STREETS = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street"}


def boards(roads, a, b, c):
    """Whether a bus going from a to c takes people on at b. On a highway, only
    where the street of a neighbourhood comes out."""
    def tags(x, y):
        way = next((w for n, _, _, w in roads.adj.get(x, ()) if n == y), None)
        return roads.ways[way]["tags"] if way else None

    for t in (tags(a, b), tags(b, c)):
        if not t or t["highway"].startswith("motorway") or t["highway"].endswith("_link") or t.get("junction") \
                or t.get("tunnel") or t.get("bridge") or FAST.search(t.get("name") or ""):
            return False
        if t["highway"] == "trunk" and not any(roads.ways[w]["tags"]["highway"] in STREETS for *_, w in roads.adj[b]):
            return False
    return True


def corners(roads, stops, ways):
    """Nobody has mapped the stops of whole neighbourhoods, and there the bus
    takes people on at any corner. Where a line goes [EMPTY] metres without a
    stop it gets a corner every [EVERY], marked "approx"; never on a fast road,
    where nobody can wait. Lines that share a street share the corners."""
    made = st.Segments()
    size = lambda n: len({j for j, *_ in roads.adj[n]})
    total = 0
    for line, key, path, chosen in ways:
        if line["mode"] not in STREET:
            continue
        spots = {}  # metres -> node where people can board
        for i in range(1, len(path.nodes) - 1):
            if boards(roads, *path.nodes[i - 1:i + 2]):
                spots[path.cum[i]] = path.nodes[i]
        shared = sorted((m, s) for m, n in spots.items() for d, *_, s in made.near(roads.pos[n], 1))
        rows = list(chosen)

        def offer(options, room, apart):
            nonlocal total
            for m, s in options:
                i = bisect.bisect([a for a, _ in rows], m)
                if 0 < i < len(rows) and rows[i][0] - rows[i - 1][0] > room and min(m - rows[i - 1][0], rows[i][0] - m) >= apart \
                        and all(s is not o for _, o in rows):
                    rows.insert(i, (m, s))
                    total += 1

        offer(shared, EMPTY, 250)
        wanted = []
        for (a, _), (b, _) in zip(rows, rows[1:]):
            if b - a <= EMPTY:
                continue
            parts = math.ceil((b - a) / EVERY)
            for k in range(1, parts):
                at = a + (b - a) * k / parts
                near = [(abs(m - at) - 60 * (size(n) > 2), m, n) for m, n in spots.items() if abs(m - at) < EVERY / 2]
                if near:
                    _, m, n = min(near)
                    wanted.append((m, n))
        fresh = []
        for m, n in wanted:
            s = next((h[-1] for h in made.near(roads.pos[n], 1)), None)
            if not s:
                s = dict(id=None, name="", xy=roads.pos[n], modes=[], approx=True, kept=True, used=set(), served=True)
                made.add(s["xy"], s["xy"], s)
            fresh.append((m, s))
        offer(fresh, 0, 200)
        for _, s in rows:
            if s.get("approx"):
                if not s["used"]:
                    stops.add(s)
                s["used"].add(line["mode"])
        line[key] = [s for _, s in rows]
    print(f"{total} veces una esquina donde nadie ha mapeado paradas")


def alike(a, b):
    a, b = set(words(a)) - {"la", "el", "de", "los", "san", "santa"}, set(words(b))
    return bool(a & b)


ABOUT = "Horario y frecuencia aproximados."


def note(ret, moved, guessed, added, total, further=None):
    out = ["Recorrido y paradas de OpenStreetMap."]
    if not ret:
        out.append("Nadie ha mapeado la vuelta: se muestra por las mismas calles.")
    if added > 0.3 * total:
        out.append("Parte de las paradas se dedujo de las que hay en la acera por donde pasa.")
    if moved:
        out.append("Sale de El Labrador desde el cierre de La Y; las primeras calles son una aproximación.")
    if further:
        out.append(further)
    elif guessed > 0.25:
        out.append("Parte del recorrido se completó por las calles más probables.")
    return " ".join(out + [ABOUT])


KEYS = (
    "id", "code", "name", "mode", "operator", "color", "popularName", "badge", "sign", "oneWay", "avgSpeedKmh",
    "headwayMin", "weekendHeadwayMin", "schedule", "verified", "stopIds", "shape", "returnStopIds", "returnShape", "shapeInferred",
    "lengthKm", "source", "lastVerified", "notes", "trust",
)


def finish(data, stops, source):
    """Names and ids for the new stops; leaves out the ones nobody uses."""
    used = [s for s in stops.all if s.get("served")]
    gone = [s["id"] for s in stops.all if not s.get("served") and s["id"]]
    print(f"\n{len(used)} paradas; {len(gone)} sin líneas: {' '.join(gone)}")
    fresh = [s for s in used if s["id"] is None]
    for k, s in enumerate(fresh):
        s["id"] = f"?{k}"
    for l in data["lines"]:
        for key in ("stopIds", "returnStopIds"):
            if key in l and l[key] and isinstance(l[key][0], dict):
                l[key] = [s["id"] for s in l[key]]
    for s in used:
        x, y = s["xy"]
        if s["id"].startswith("?"):
            s["lat"], s["lng"] = round(y / st.KY, 6), round(x / st.KX, 6)
            s["parish"] = parish(s["xy"])
    corners = Corners(source, data)
    taken, final = {s["id"] for s in used}, {}
    for s in fresh:
        name = tidy(s["name"]) if s["name"] else ""
        if not name or NAMELESS.match(name):
            name = corners.name(s)
        s["name"] = name
        mode = min(s["used"], key=ORDER.index)
        base = id_ = f"{PREFIX[mode]}_{slug(name)}"
        k = 2
        while id_ in taken:
            id_, k = f"{base}_{k}", k + 1
        taken.add(id_)
        final[s["id"]] = id_
        s["id"] = id_
    for l in data["lines"]:
        for key in ("stopIds", "returnStopIds"):
            if key in l:
                l[key] = [final.get(i, i) for i in l[key]]
    data["stops"] = [
        {"id": s["id"], "name": s["name"], "lat": s["lat"], "lng": s["lng"],
         "modes": sorted(s["used"], key=ORDER.index), "parish": s["parish"], **({"approx": True} if s.get("approx") else {})}
        for s in used
    ]
    data["lines"] = [{k: l[k] for k in sorted(l, key=KEYS.index)} for l in data["lines"]]
    known = {s["url"] for s in data["meta"]["sources"]}
    data["meta"]["sources"] += [{**s, "accessed": announced.READ} for s in announced.SOURCES if s["url"] not in known]
    print(f"{len(fresh)} paradas nuevas; {len(data['lines'])} líneas")


# Middle of each parish: only a label for the stop.
PARISHES = [
    ("Calderón", -0.098, -78.423), ("Carapungo (Calderón)", -0.112, -78.452), ("Carcelén", -0.095, -78.470),
    ("Ponceano", -0.117, -78.480), ("Comité del Pueblo", -0.118, -78.462), ("El Condado", -0.104, -78.498),
    ("Cotocollao", -0.112, -78.497), ("Kennedy", -0.142, -78.482), ("Concepción", -0.150, -78.490),
    ("Jipijapa", -0.163, -78.478), ("Iñaquito", -0.178, -78.482), ("Rumipamba", -0.180, -78.500),
    ("Belisario Quevedo", -0.195, -78.505), ("Mariscal Sucre", -0.203, -78.492), ("Itchimbía", -0.214, -78.500),
    ("Centro Histórico", -0.222, -78.513), ("San Juan", -0.212, -78.515), ("La Libertad", -0.232, -78.528),
    ("Puengasí", -0.238, -78.505), ("La Magdalena", -0.243, -78.525), ("Chimbacalle", -0.245, -78.513),
    ("La Mena", -0.258, -78.545), ("Solanda", -0.268, -78.535), ("La Argelia", -0.275, -78.520),
    ("San Bartolo", -0.258, -78.530), ("La Ferroviaria", -0.255, -78.510), ("Chillogallo", -0.282, -78.555),
    ("Quitumbe", -0.295, -78.545), ("La Ecuatoriana", -0.305, -78.558), ("Turubamba", -0.318, -78.548),
    ("Guamaní", -0.330, -78.553), ("Cumbayá", -0.200, -78.430), ("Tumbaco", -0.212, -78.400),
    ("Conocoto", -0.290, -78.477), ("Sangolquí (Rumiñahui)", -0.330, -78.450), ("Nayón", -0.165, -78.440),
    ("Zámbiza", -0.148, -78.440), ("Llano Chico", -0.128, -78.440), ("Pomasqui", -0.054, -78.455),
    ("Puembo", -0.180, -78.355), ("Pifo", -0.233, -78.340), ("Tababela", -0.120, -78.360),
    ("Alangasí", -0.305, -78.410), ("San Rafael (Rumiñahui)", -0.305, -78.452), ("Cochapamba", -0.150, -78.508),
    ("El Inca", -0.145, -78.470), ("San Isidro del Inca", -0.135, -78.455),
    # Beyond the city, since the interparroquial buses go there.
    ("San Antonio de Pichincha", -0.010, -78.447), ("Calacalí", 0.000, -78.513), ("Guayllabamba", -0.057, -78.342),
    ("El Quinche", -0.108, -78.297), ("Checa", -0.126, -78.306), ("Yaruquí", -0.160, -78.317),
    ("La Merced", -0.292, -78.398), ("Píntag", -0.372, -78.372), ("Amaguaña", -0.374, -78.504),
    ("Cutuglagua (Mejía)", -0.363, -78.563), ("Lloa", -0.248, -78.583),
    ("Santa Rosa de Cusubamba (Cayambe)", -0.045, -78.278),
]


def parish(p):
    return min(PARISHES, key=lambda q: st.dist(p, st.xy(q[1:])))[0]


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
