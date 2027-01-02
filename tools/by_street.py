"""Drives a list of street names, as an operating contract gives a route.

The contract of each company says every street its bus takes, in order, both
ways ("AV. SIMÓN BOLÍVAR > DE LAS PALMERAS > AV. RÍO COCA"), and nothing else:
no points, no map. [Driver.drive] finds the cheapest drive over OpenStreetMap
that takes those streets in that order: a metre on the street whose turn it is
costs one, a metre anywhere else several, and leaving a street out costs as much
as a detour of some blocks, for a list may name a street nobody has mapped.

An item of a list is one of three things:

- "De las Palmeras": a street. Accents, "Av.", articles and order do not count.
- "Río Coca y Shyris": a corner. Lists start and end at one.
- (latitude, longitude): the route goes by here. Only where the names are not
  enough: a street with two stretches, or a place the map calls otherwise.

What it finds is checked against the length the contract gives for the round
trip: see contracts.py.
"""
import collections
import difflib
import functools
import heapq
import re
import unicodedata

import streets as st
import trace as tr

OFF = 4.0      # a metre away from the street whose turn it is
SKIP = 900     # leaving one street out
WRONG = 5      # a metre against the traffic
LAG = 9000     # how far behind the best a drive may be before it is dropped
NEAR = 130     # metres around a place
EMPTY = set("AV AVENIDA CALLE PASAJE DE DEL LA LAS LOS EL Y VIA DR GRAL GENERAL CAPITAN TNTE TENIENTE CRNEL CORONEL A AL S N".split())


def words(name):
    """What tells a street apart.

    >>> words("Av. de los Shyris"), words("Gral. Rumiñahui"), words("Oe4D"), words("La Y")
    (('SHYRIS',), ('RUMINAHUI',), ('OE4D',), ('LA', 'Y'))
    """
    s = unicodedata.normalize("NFD", name.upper())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    every = re.sub(r"[^A-Z0-9]+", " ", s).split()
    return tuple(w for w in every if w not in EMPTY) or tuple(every)


class Driver:
    def __init__(self, roads):
        self.roads = roads
        self.ways_of = collections.defaultdict(set)
        for i, w in roads.ways.items():
            if any(n in roads.adj for n in w["nodes"][:2]):
                for tag in ("name", "alt_name", "ref"):
                    for name in (w["tags"].get(tag) or "").split(";"):
                        if words(name):
                            self.ways_of[words(name)].add(i)
        self.names = collections.defaultdict(set)
        for name in self.ways_of:
            for w in name:
                self.names[w].add(name)
        self.long = [w for w in self.names if len(w) > 3]
        self.spots = st.Segments()
        for n in roads.adj:
            self.spots.add(roads.pos[n], roads.pos[n], n)

    def spelt(self, word):
        """Words of the map that may be this one: itself, or nearly."""
        if word in self.names:
            return {word}
        if len(word) < 4 or re.search(r"\d", word):
            return set()
        return set(difflib.get_close_matches(word, self.long, 4, 0.8))

    @functools.lru_cache(None)
    def streets(self, item):
        """Ways an item may mean -> what a metre on each costs."""
        if isinstance(item, tuple):
            at = self.around(item, 45)
            return {w: 1.0 for n in at for *_, w in self.roads.adj[n]}
        want = words(item)
        sets = [set().union(*(self.names[x] for x in self.spelt(w))) for w in want]
        full = set.intersection(*sets)
        if full:
            return {w: 1.0 if len(name) == len(want) else 1.1 for name in full for w in self.ways_of[name]}
        # "José Miguel Guarderas" where the map only says "Guarderas".
        votes = collections.Counter(name for s in sets for name in s)
        some = [name for name, k in votes.items()
                if k >= max(1, len(want) - 1) and max((len(w) for w in set(name) & set(want)), default=0) > 4]
        return {w: 1.35 for name in some for w in self.ways_of[name]}

    def nodes(self, item):
        if isinstance(item, tuple):
            return set(self.around(item, 45))
        return {n for w in self.streets(item) for n in self.roads.ways[w]["nodes"] if n in self.roads.adj}

    def around(self, place, reach):
        p = st.xy(place[:2])
        found = [h[-1] for h in self.spots.near(p, reach)]
        return found or [min(self.roads.adj, key=lambda n: st.dist(self.roads.pos[n], p))]

    def place(self, item):
        """Nodes of a corner or a point."""
        if isinstance(item, tuple):
            return set(self.around(item, NEAR))
        a, b = (self.nodes(x) for x in re.split(r" y (?=[A-Z0-9])", item, maxsplit=1))
        if a & b:
            return a & b
        pos = self.roads.pos
        near = {n for n in a if any(st.dist(pos[n], pos[k]) < NEAR for k in b)}
        if not near:
            raise SystemExit(f"{item}: esas calles no se encuentran")
        return near

    def drive(self, items):
        """(nodes, streets left out, share of the way on the streets named)"""
        start, *middle, end = items
        start, end = self.place(start), self.place(end)
        rows = [(x, self.streets(x), self.nodes(x)) for x in middle if self.streets(x)]
        unknown = [x for x in middle if not self.streets(x)]
        last = len(rows) - 1
        best, came, done, first, heap = {}, {}, set(), {}, []

        def push(c, n, k, before):
            if c < best.get((n, k), 1e18):
                best[n, k], came[n, k] = c, before
                heapq.heappush(heap, (c, n, k))

        for n in start:
            push(0.0, n, -1, None)
        goal = None
        while heap:
            c, n, k = heapq.heappop(heap)
            if (n, k) in done:
                continue
            first.setdefault(k, c)
            if any(c > first.get(q, c) + LAG for q in range(k + 5, k + 10)):
                continue
            done.add((n, k))
            if k == last and n in end:
                goal = n, k
                break
            for d in (1, 2, 3):
                if k + d <= last and n in rows[k + d][2]:
                    push(c + SKIP * (d - 1), n, k + d, (n, k))
            if last - 3 <= k < last and n in end:
                push(c + SKIP * (last - k), n, last, (n, k))
            own = rows[k][1] if k >= 0 else {}
            for j, m, cost, w in self.roads.adj[n]:
                against = cost >= tr.WRONG_WAY * 0.75
                rate = own.get(w) or OFF * max(0.7, min(cost / (tr.WRONG_WAY if against else 1), 2.5) / 1.2)
                push(c + m * rate * (WRONG if against else 1), j, k, (n, k))
        if not goal:
            raise SystemExit(f"sin camino: {middle}")
        path, taken, at = [], set(), goal
        while at:
            taken.add(at[1])
            if not path or path[-1] != at[0]:
                path.append(at[0])
            at = came[at]
        path.reverse()
        named = {w for _, ways, _ in rows for w in ways}
        on = sum(next((m for j, m, _, w in self.roads.adj[a] if j == b and w in named), 0) for a, b in zip(path, path[1:]))
        out = unknown + [rows[k][0] for k in range(last + 1) if k not in taken]
        return path, out, on / (self.roads.length(path) or 1)
