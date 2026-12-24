"""Where the city is, from how close together its streets run.

OpenStreetMap has only some neighbourhoods drawn as residential land, so from
afar Quito looks like loose patches. Its streets are all there: this adds up
the metres of street around each point and follows the line where they thin out.

>>> grid = [((x, 0), (x, 40)) for x in range(0, 41, 4)] + [((0, y), (40, y)) for y in range(0, 41, 4)]
>>> road = [((40, 20), (200, 20))]
>>> (city,), = built_up(grid + road, 4)
>>> abs(mvt.area2(city)) / 2 > 1200, max(x for x, _ in city) < 60
(True, True)
"""
import collections
import math

import tiles as mvt

AROUND = 2  # cells each side that count for a cell
STREETS = 1.3  # cells of street per cell: a town, not a road through a field
SMALL = 24  # cells

# Which sides of a square of four cells the edge crosses, by the cells inside
# (north west 1, north east 2, south east 4, south west 8), leaving the city on
# the right: outer rings turn clockwise on a screen and the holes do not.
SIDES = {
    1: ("NW",), 2: ("EN",), 3: ("EW",), 4: ("SE",), 5: ("NW", "SE"), 6: ("SN",), 7: ("SW",),
    8: ("WS",), 9: ("NS",), 10: ("EN", "WS"), 11: ("ES",), 12: ("WE",), 13: ("NE",), 14: ("WN",),
}


def density(streets, cell):
    """Cells of street around each cell, on average."""
    here = collections.Counter()
    for line in streets:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            n = max(1, round(math.dist((ax, ay), (bx, by)) / cell * 4))
            step = math.dist((ax, ay), (bx, by)) / cell / n
            for i in range(n):
                t = (i + 0.5) / n
                here[int(ax + (bx - ax) * t) // cell, int(ay + (by - ay) * t) // cell] += step
    for dx, dy in (1, 0), (0, 1):
        spread = collections.Counter()
        for (x, y), n in here.items():
            for d in range(-AROUND, AROUND + 1):
                spread[x + d * dx, y + d * dy] += n / (2 * AROUND + 1)
        here = spread
    return here


def rings(field, level, cell):
    """The lines along which [field] crosses [level]."""
    after = {}
    for x, y in {(x - dx, y - dy) for (x, y), n in field.items() if n >= level for dx in (0, 1) for dy in (0, 1)}:
        corners = (x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)
        inside = sum(1 << i for i, c in enumerate(corners) if field[c] >= level)
        # Each side is named by the cells it runs between.
        nw, ne, se, sw = corners
        side = {"N": (nw, ne), "E": (ne, se), "S": (sw, se), "W": (nw, sw)}
        for start, end in SIDES.get(inside, ()):
            after[side[start]] = side[end]
    while after:
        first, at = after.popitem()
        ring = [first]
        while at != first:
            ring.append(at)
            at = after.pop(at)
        yield [crossing(field, level, cell, *s) for s in ring + ring[:1]]


def crossing(field, level, cell, a, b):
    t = (level - field[a]) / (field[b] - field[a])
    return tuple(round((p + (q - p) * t + 0.5) * cell) for p, q in zip(a, b))


def within(point, ring):
    x, y = point
    odd = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            odd = not odd
    return odd


def built_up(streets, cell):
    """The towns, each its edge and then its holes."""
    every = [r for r in rings(density(streets, cell), STREETS, cell) if abs(mvt.area2(r)) / 2 > SMALL * cell * cell]
    towns = sorted(([r] for r in every if mvt.area2(r) > 0), key=lambda t: mvt.area2(t[0]))
    for hole in every:
        if mvt.area2(hole) < 0:
            next(t for t in towns if within(hole[0], t[0])).append(hole)
    return towns
