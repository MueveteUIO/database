"""How good are the routes of fill_shapes.py? Hides the real route of known
lines, rebuilds it from the stops and measures how much of it is right.

Usage: python -I tools/check_fill.py <roads_uio.json> [lines=16]
"""
import json
import pathlib
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fill_shapes as f  # noqa: E402


def dense(pts, step=25):
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(f.dist(a, b) // step))
        for i in range(n):
            yield a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n


def to_path(p, pts):
    best = 1e18
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, f.dist(p, (ax + dx * t, ay + dy * t)))
    return best


def measure(args):
    roads, hidden = args
    data = json.loads(f.DATA.read_text(encoding="utf-8"))
    where = {s["id"]: f.xy((s["lat"], s["lng"])) for s in data["stops"]}
    line = next(x for x in data["lines"] if x["id"] == hidden)
    g = f.network(data, roads, hide=hidden)
    pts, why = f.fill(g, [where[s] for s in line["stopIds"]])
    if why:
        return hidden, None, why
    real = [f.xy(p) for p in line["shape"]]
    off = [to_path(p, real) for p in dense(pts)]
    return hidden, sum(d <= 40 for d in off) / len(off), statistics.median(off)


if __name__ == "__main__":
    data = json.loads(f.DATA.read_text(encoding="utf-8"))
    known = [x["id"] for x in data["lines"] if x.get("shape") and not x.get("shapeInferred") and x["mode"] != "metro"]
    random.Random(7).shuffle(known)
    known = known[: int(sys.argv[2]) if len(sys.argv) > 2 else 16]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(measure, [(sys.argv[1], k) for k in known]))
    for k, ok, extra in rows:
        print(f"{k:40} {'--' if ok is None else f'{ok:.0%}':>5}  {extra if ok is None else f'mediana {extra:.0f} m'}")
    good = [ok for _, ok, _ in rows if ok is not None]
    print(f"\n{len(good)}/{len(rows)} reconstruidas; {statistics.mean(good):.0%} del recorrido a menos de 40 m del real")
