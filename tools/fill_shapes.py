"""Draws the lines whose route is missing in OpenStreetMap.

A few lines only have their stops. Joined with straight segments they cross
parks and campuses, which is a lie on the map. This script looks for the most
likely path between consecutive stops over what is already in the dataset:
the main road network and the routes of every other line.

It is the map matching of Newson & Krumm (2009) with stops as observations:
each stop has several candidate points on the network (cost: distance to the
stop) and the chosen sequence is the one whose driven distances look most like
the straight ones (Viterbi). A line is written only when every leg is
plausible; otherwise it stays without a route and the app does not draw one.
An end of the line too far from any known street is left out of the drawing.

Lines filled here carry `"shapeInferred": true`: a guess, shown as such.

Usage: python -I tools/fill_shapes.py <roads_uio.json> [--write]
"""
import heapq
import json
import math
import pathlib
import sys

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "transit_uio.json"
LAT0 = -0.2
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110540

STEP = 40  # m between graph nodes
JOIN = 14  # m: two ways this close are connected
# m from a stop to the street it is served on, and longest believable detour
# (driven / straight) for legs over 300 m: strict first, then the slack that
# terminals and one-way pairs need.
TRIES = [(220, 2.4), (460, 3.4)]
SIGMA, BETA = 45.0, 160.0  # m: stop position error, detour tolerance


def xy(p):
    return p[1] * KX, p[0] * KY


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Graph:
    def __init__(self):
        self.pos, self.adj, self.cell = [], [], {}

    def add_way(self, pts, both, cost):
        prev = None
        for a, b in zip(pts, pts[1:]):
            n = max(1, math.ceil(dist(a, b) / STEP))
            for i in range(n):
                t = i / n
                prev = self._node((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), prev, both, cost)
        self._node(pts[-1], prev, both, cost)

    def _node(self, p, prev, both, cost):
        i = len(self.pos)
        self.pos.append(p)
        self.adj.append([])
        self.cell.setdefault((int(p[0] // 50), int(p[1] // 50)), []).append(i)
        if prev is not None:
            d = dist(p, self.pos[prev])
            self.adj[prev].append((i, d * cost, d))
            # Wrong way stays possible but expensive: contraflow lanes exist.
            self.adj[i].append((prev, d * cost * (1 if both else 4), d))
        return i

    def around(self, p, r):
        k = int(r // 50) + 1
        cx, cy = int(p[0] // 50), int(p[1] // 50)
        for x in range(cx - k, cx + k + 1):
            for y in range(cy - k, cy + k + 1):
                for i in self.cell.get((x, y), ()):
                    d = dist(p, self.pos[i])
                    if d <= r:
                        yield d, i

    def join(self):
        for i, p in enumerate(self.pos):
            near = {j for _, j, _ in self.adj[i]}
            for d, j in self.around(p, JOIN):
                if j != i and j not in near:
                    self.adj[i].append((j, d + 12, d))

    def paths(self, start, goals, limit):
        """Dijkstra from [start]: {goal: (metres, node list)}."""
        best, prev, done, left = {start: 0.0}, {}, set(), set(goals)
        heap = [(0.0, start)]
        while heap and left:
            c, i = heapq.heappop(heap)
            if i in done:
                continue
            if c > limit:
                break
            done.add(i)
            left.discard(i)
            for j, w, d in self.adj[i]:
                if c + w < best.get(j, 1e18):
                    best[j], prev[j] = c + w, (i, d)
                    heapq.heappush(heap, (c + w, j))
        out = {}
        for g in goals:
            if g in done:
                nodes, metres, i = [g], 0.0, g
                while i != start:
                    i, d = prev[i]
                    metres += d
                    nodes.append(i)
                out[g] = (metres, nodes[::-1])
        return out


def candidates(g, p, near):
    found, seen = [], []
    for d, i in sorted(g.around(p, near)):
        if all(dist(g.pos[i], q) > 30 for q in seen):
            seen.append(g.pos[i])
            found.append((d, i))
            if len(found) == 8:
                break
    return found


def trace(g, stops, near, max_detour):
    layers = [candidates(g, p, near) for p in stops]
    while layers and not layers[0]:
        layers, stops = layers[1:], stops[1:]
    while layers and not layers[-1]:
        layers, stops = layers[:-1], stops[:-1]
    if len(layers) < 2 or not all(layers):
        return None, f"{sum(not c for c in layers)} paradas lejos de toda calle conocida"
    score = {i: d * d / (2 * SIGMA**2) for d, i in layers[0]}
    back = []
    for k in range(1, len(stops)):
        straight = dist(stops[k - 1], stops[k])
        goals = [i for _, i in layers[k]]
        nxt, came = {}, {}
        for a, s in score.items():
            for b, (m, nodes) in g.paths(a, goals, straight * 4 + 1500).items():
                if straight > 300 and m > straight * max_detour:
                    continue
                d = next(d for d, i in layers[k] if i == b)
                c = s + d * d / (2 * SIGMA**2) + abs(m - straight) / BETA
                if c < nxt.get(b, 1e18):
                    nxt[b], came[b] = c, (a, nodes)
        if not nxt:
            return None, f"sin camino creible en el tramo {k}"
        back.append(came)
        score = nxt
    i = min(score, key=score.get)
    out = []
    for came in reversed(back):
        i, nodes = came[i]
        out = nodes[:-1] + out if out else nodes
    return [g.pos[n] for n in out], None


def simplify(pts, tol=6.0):
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = pts[a], pts[b]
        n = math.hypot(bx - ax, by - ay) or 1e-9
        worst, at = tol, None
        for i in range(a + 1, b):
            px, py = pts[i]
            d = abs((by - ay) * px - (bx - ax) * py + bx * ay - by * ax) / n
            if d > worst:
                worst, at = d, i
        if at:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


def network(data, roads, hide=None):
    """The street graph: main roads plus every known route but [hide]'s."""
    g = Graph()
    for r in json.loads(pathlib.Path(roads).read_text(encoding="utf-8"))["roads"]:
        pts = [xy(p) for p in zip(r["p"][::2], r["p"][1::2])]
        g.add_way(pts, not r["o"], 1.0)
    for line in data["lines"]:
        known = line.get("shape") and not line.get("shapeInferred")
        if known and line["mode"] != "metro" and line["id"] != hide:
            # Where a bus already goes, a bus fits: slightly preferred.
            g.add_way([xy(p) for p in line["shape"]], True, 0.92)
    g.join()
    return g


def fill(g, stops):
    for near, max_detour in TRIES:
        pts, why = trace(g, stops, near, max_detour)
        if pts:
            break
    return pts, why


def main(roads, write):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    g = network(data, roads)
    where = {s["id"]: xy((s["lat"], s["lng"])) for s in data["stops"]}
    for line in data["lines"]:
        if line.get("shape") and not line.get("shapeInferred"):
            continue
        pts, why = fill(g, [where[s] for s in line["stopIds"]])
        if why:
            print(f"-- {line['id']}: {why}")
            continue
        length = sum(dist(a, b) for a, b in zip(pts, pts[1:]))
        pts = simplify(pts)
        print(f"ok {line['id']}: {length / 1000:.1f} km, {len(pts)} puntos")
        line["shape"] = [[round(y / KY, 5), round(x / KX, 5)] for x, y in pts]
        line["shapeInferred"] = True
    if write:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        DATA.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
