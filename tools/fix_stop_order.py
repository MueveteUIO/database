"""Reorders each line's stopIds along its route.

Lines that have a `shape` get their stops sorted by the distance along
the shape where each stop projects. Lines without a shape get a
nearest-neighbour chain improved with 2-opt. A new order is kept only
when the total stop-to-stop length drops by more than 5 %.

Usage: python -I tools/fix_stop_order.py data/transit_uio.json
"""
import json
import math
import sys


def hv(a, b):
    r = 6371000.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(h))


def path_len(pts):
    return sum(hv(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def along(shape, p):
    """Distance along `shape` of the projection of p (local planar approx)."""
    k = math.cos(math.radians(p[0]))
    best, best_d = 0.0, float("inf")
    acc = 0.0
    for i in range(len(shape) - 1):
        a, b = shape[i], shape[i + 1]
        ax, ay = a[1] * k, a[0]
        bx, by = b[1] * k, b[0]
        px, py = p[1] * k, p[0]
        dx, dy = bx - ax, by - ay
        seg2 = dx * dx + dy * dy
        t = 0.0 if seg2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg2))
        q = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        d = hv(p, q)
        seg = hv(a, b)
        if d < best_d:
            best_d, best = d, acc + t * seg
        acc += seg
    return best


def two_opt(order, pts):
    improved = True
    n = len(order)
    while improved:
        improved = False
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                a, b = pts[order[i - 1]], pts[order[i]]
                c, d = pts[order[j]], pts[order[j + 1]]
                if hv(a, c) + hv(b, d) < hv(a, b) + hv(c, d) - 1:
                    order[i:j + 1] = reversed(order[i:j + 1])
                    improved = True
    return order


def nn_chain(pts):
    # Start from one end of the farthest pair.
    n = len(pts)
    start = max(range(n), key=lambda i: max(hv(pts[i], pts[j]) for j in range(n)))
    order, left = [start], set(range(n)) - {start}
    while left:
        last = pts[order[-1]]
        nxt = min(left, key=lambda j: hv(last, pts[j]))
        order.append(nxt)
        left.remove(nxt)
    return two_opt(order, pts)


def main(path):
    data = json.load(open(path, encoding="utf-8"))
    stops = {s["id"]: (s["lat"], s["lng"]) for s in data["stops"]}
    for line in data["lines"]:
        ids = line["stopIds"]
        if len(ids) < 3:
            continue
        pts = [stops[i] for i in ids]
        before = path_len(pts)
        shape = line.get("shape") or []
        if len(shape) >= 2:
            new_ids = [i for _, i in sorted((along(shape, stops[i]), i) for i in ids)]
        else:
            new_ids = [ids[k] for k in nn_chain(pts)]
        after = path_len([stops[i] for i in new_ids])
        if after < before * 0.95:
            line["stopIds"] = new_ids
            print(f"{line['id']:32} {before/1000:6.1f} km -> {after/1000:6.1f} km")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1])
