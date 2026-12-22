"""Turns an OpenStreetMap bus route into a drivable path.

Most routes of Quito were imported in bulk: their ways come unsorted, with
holes and with strays. [trace] joins the ways that touch, orders the pieces
so that the jumps between them are as short as possible (respecting one-way
streets), and closes every jump along the street network.
"""
import heapq
import math

import streets as st

# Cost of a metre by street class: a bus keeps to the main ones.
CLASS = {
    "residential": 1.4, "unclassified": 1.25, "living_street": 2.0, "service": 2.5, "busway": 1.0,
    "motorway": 1.0, "trunk": 1.0, "primary": 1.0, "secondary": 1.0, "tertiary": 1.1,
}
WRONG_WAY = 6.0


class Roads:
    """The streets a bus can use, as a graph of OpenStreetMap nodes."""

    def __init__(self, source):
        self.pos, ways, _ = st.load(source)
        self.raw = st.read(source)
        self.ways = {w["id"]: w for w in ways}
        self.routes = {int(i): r for i, r in self.raw["routes"].items() if r["tags"]["route"] != "subway"}
        self.stops = {int(i): (st.xy(p), p[2]) for i, p in self.raw["stops"].items()}
        used = {w for r in self.routes.values() for w in r["ways"]}
        self.adj = {}
        for w in ways:
            kind = w["tags"]["highway"].removesuffix("_link")
            if w["id"] not in used and w["tags"]["highway"] not in st.DRIVABLE:
                continue
            cost = CLASS.get(kind, 2.5) * (0.8 if w["id"] in used else 1)
            one = oneway(w)
            for a, b in zip(w["nodes"], w["nodes"][1:]):
                m = st.dist(self.pos[a], self.pos[b])
                self.adj.setdefault(a, []).append((b, m, cost * (WRONG_WAY if one < 0 else 1), w["id"]))
                self.adj.setdefault(b, []).append((a, m, cost * (WRONG_WAY if one > 0 else 1), w["id"]))

    def link(self, a, b, own=(), slack=4.0):
        """Cheapest way to drive from node [a] to node [b], or None. The
        streets in [own] (the route's) are preferred."""
        if a == b:
            return [a]
        goal = self.pos[b]
        limit = st.dist(self.pos[a], goal) * slack + 1500
        best, prev, done = {a: 0.0}, {}, set()
        heap = [(0.0, a)]
        while heap:
            _, i = heapq.heappop(heap)
            if i == b:
                path = [b]
                while path[-1] != a:
                    path.append(prev[path[-1]])
                return path[::-1]
            if i in done:
                continue
            done.add(i)
            for j, m, k, w in self.adj.get(i, ()):
                c = best[i] + m * k * (0.4 if w in own else 1)
                if c < best.get(j, 1e18):
                    h = st.dist(self.pos[j], goal) * 0.32
                    if c + h <= limit:
                        best[j], prev[j] = c, i
                        heapq.heappush(heap, (c + h, j))
        return None

    def length(self, path):
        return sum(st.dist(self.pos[a], self.pos[b]) for a, b in zip(path, path[1:]))


def oneway(way):
    v = way["tags"].get("oneway")
    if v in ("yes", "1", "true") or way["tags"].get("junction") == "roundabout":
        return 1
    return -1 if v in ("-1", "reverse") else 0


def runs(roads, route):
    """Pieces of the route: (nodes, metres, metres forbidden forwards,
    metres forbidden backwards)."""
    seen, pieces = set(), []
    for id_ in route["ways"]:
        w = roads.ways.get(id_)
        # Closed ways are roundabouts: the link through them is found later.
        if not w or id_ in seen or w["nodes"][0] == w["nodes"][-1]:
            continue
        seen.add(id_)
        m, one = roads.length(w["nodes"]), oneway(w)
        pieces.append([list(w["nodes"]), m, m if one < 0 else 0, m if one > 0 else 0])

    def flip(p):
        return [p[0][::-1], p[1], p[3], p[2]]

    # Join where exactly two pieces meet and both can be driven through.
    changed = True
    while changed:
        changed = False
        ends = {}
        for i, p in enumerate(pieces):
            for n in (p[0][0], p[0][-1]):
                ends.setdefault(n, []).append(i)
        for n, at in ends.items():
            if len(at) != 2 or at[0] == at[1]:
                continue
            p, q = pieces[at[0]], pieces[at[1]]
            if p[0][-1] != n:
                p = flip(p)
            if q[0][0] != n:
                q = flip(q)
            new = [p[0] + q[0][1:], p[1] + q[1], p[2] + q[2], p[3] + q[3]]
            if min(new[2], new[3]) > min(p[2], p[3]) + min(q[2], q[3]) + 30:
                continue  # one arrives and the other arrives too: a one-way pair
            pieces = [x for k, x in enumerate(pieces) if k not in at] + [new]
            changed = True
            break
    return pieces


def order(roads, pieces):
    """Best sequence of (piece, flipped): shortest jumps, right directions."""
    n = len(pieces)
    end = {}
    for i, p in enumerate(pieces):
        end[i, 0] = roads.pos[p[0][0]], roads.pos[p[0][-1]], p[2] * 2
        end[i, 1] = roads.pos[p[0][-1]], roads.pos[p[0][0]], p[3] * 2

    def jump(a, b):
        return st.dist(end[a][1], end[b][0])

    def cost(seq):
        return sum(end[s][2] for s in seq) + sum(jump(a, b) for a, b in zip(seq, seq[1:]))

    if n <= 10:
        states = {(1 << i, (i, f)): (end[i, f][2], None) for i in range(n) for f in (0, 1)}
        layer = dict(states)
        for _ in range(n - 1):
            nxt = {}
            for (mask, last), (c, _) in layer.items():
                for i in range(n):
                    if mask >> i & 1:
                        continue
                    for f in (0, 1):
                        k = mask | 1 << i, (i, f)
                        v = c + jump(last, (i, f)) + end[i, f][2]
                        if v < nxt.get(k, (1e18,))[0]:
                            nxt[k] = v, (mask, last)
            states.update(nxt)
            layer = nxt
        k = min(layer, key=lambda s: layer[s][0])
        seq = []
        while k:
            seq.append(k[1])
            k = states[k][1]
        return seq[::-1]

    best = None
    for start in range(n):
        for f in (0, 1):
            seq, left = [(start, f)], set(range(n)) - {start}
            while left:
                nxt = min(((i, g) for i in left for g in (0, 1)), key=lambda s: jump(seq[-1], s) + end[s][2])
                seq.append(nxt)
                left.discard(nxt[0])
            c = cost(seq)
            if best is None or c < best[0]:
                best = c, seq
    c, seq = best
    improved = True
    while improved:
        improved = False
        for i in range(n):
            for j in range(i + 1, n + 1):
                turned = seq[:i] + [(p, 1 - f) for p, f in reversed(seq[i:j])] + seq[j:]
                rest = seq[:i] + seq[j:]
                options = [turned]
                if j - i <= 3:
                    for k in range(len(rest) + 1):
                        options += [rest[:k] + seq[i:j] + rest[k:],
                                    rest[:k] + [(p, 1 - f) for p, f in reversed(seq[i:j])] + rest[k:]]
                for o in options:
                    v = cost(o)
                    if v < c - 1:
                        c, seq, improved = v, o, True
                        break
                if improved:
                    break
            if improved:
                break
    return seq


def without_strays(roads, pieces, seq):
    """Leaves out short pieces that force a detour much longer than them."""
    def ends(s):
        n = pieces[s[0]][0]
        a, b = roads.pos[n[0]], roads.pos[n[-1]]
        return (b, a) if s[1] else (a, b)

    total = sum(p[1] for p in pieces)
    while len(seq) > 1:
        worst = None
        for k, s in enumerate(seq):
            m = pieces[s[0]][1]
            a, b = ends(s)
            before = ends(seq[k - 1])[1] if k else None
            after = ends(seq[k + 1])[0] if k + 1 < len(seq) else None
            extra = (st.dist(before, a) if before else 0) + (st.dist(b, after) if after else 0)
            if before and after:
                extra -= st.dist(before, after)
            if m < 0.12 * total and extra > 2.5 * m + 250 and (worst is None or extra - m > worst[0]):
                worst = extra - m, k
        if worst is None:
            return seq
        seq = seq[:worst[1]] + seq[worst[1] + 1:]
    return seq


def no_spurs(path, twice):
    """Removes the places where the path goes into a street just to come
    back. [twice]: nodes the route really visits twice."""
    out = []
    for n in path:
        if out and out[-1] == n:
            continue
        if len(out) > 1 and out[-2] == n and out[-1] not in twice:
            out.pop()
            continue
        out.append(n)
    return out


def trace(roads, route):
    """(path as OSM nodes, facts) or (None, facts)."""
    own = {w for w in route["ways"] if w in roads.ways}
    pieces = runs(roads, route)
    if not pieces:
        return None, {"why": "sin calles"}
    seq = without_strays(roads, pieces, order(roads, pieces))
    path, jumps = [], []
    for i, f in seq:
        nodes = pieces[i][0][::-1] if f else pieces[i][0]
        if path:
            gap = st.dist(roads.pos[path[-1]], roads.pos[nodes[0]])
            link = roads.link(path[-1], nodes[0], own)
            if link is None and gap < 60:
                link = [path[-1], nodes[0]]  # two platforms of one station
            if link is None:
                return None, {"why": f"salto de {gap:.0f} m sin camino"}
            if gap > 60:
                jumps.append((round(gap), round(roads.length(link))))
            path += link[1:-1] if link[1:-1] or link[0] != link[-1] else []
        path += nodes if not path or path[-1] != nodes[0] else nodes[1:]
    listed = {}
    for w in route["ways"]:
        listed[w] = listed.get(w, 0) + 1
    twice = {n for w, k in listed.items() if k > 1 and w in roads.ways for n in roads.ways[w]["nodes"]}
    path = no_spurs(path, twice)
    return path, facts(roads, own, path, jumps, len(pieces))


def facts(roads, own, path, jumps, pieces):
    on = off = wrong = 0.0
    covered = set()
    for a, b in zip(path, path[1:]):
        edges = [(m, k, w) for j, m, k, w in roads.adj.get(a, ()) if j == b]
        if not edges:
            edges = [(st.dist(roads.pos[a], roads.pos[b]), 1, None)]
        m, k, w = min(edges, key=lambda e: (e[2] not in own, e[1]))
        if w in own:
            on += m
            covered.add((min(a, b), max(a, b)))
        else:
            off += m
        if k >= WRONG_WAY * 0.8:
            wrong += m
    every = {(min(a, b), max(a, b)) for w in own for a, b in zip(roads.ways[w]["nodes"], roads.ways[w]["nodes"][1:])}
    size = sum(st.dist(roads.pos[a], roads.pos[b]) for a, b in every) or 1
    done = sum(st.dist(roads.pos[a], roads.pos[b]) for a, b in covered)
    return {
        "km": (on + off) / 1000, "covered": done / size, "added": off / (on + off or 1),
        "wrong": wrong / (on + off or 1), "jumps": jumps, "pieces": pieces,
    }
