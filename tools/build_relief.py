"""Builds data/relief_uio.pmtiles: the height of the ground around Quito, for
the app to shade the mountains and the ravines without a network.

It has two zooms. 10 is what is seen from afar, 150 m per pixel. 11 is twice as
fine and is there only where the network runs, which is where a rider looks
closely: further out MapLibre draws zoom 10 again. The fine heights turn into
the coarse ones before the last tile ends, so no seam shows.

Input: two folders of Terrain Tiles (terrarium PNG, named <z>_<x>_<y>.png) from
https://registry.opendata.aws/terrain-tiles/: zoom 10 around Quito and zoom 13
over the network, the one build_walk.py takes.

Output: terrarium PNG tiles too (metres are red * 256 + green - 32768), in whole
metres, which pack in a quarter of the space.

Heights: SRTM, courtesy of the U.S. Geological Survey; Mapzen Terrain Tiles.

Usage: python -I tools/build_relief.py <zoom 10 folder> <zoom 13 folder>
"""
import math
import pathlib
import struct
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tiles as pm  # noqa: E402
from build_walk import TILE, decode  # noqa: E402
from streets import DATA  # noqa: E402

OUT = DATA.parent / "relief_uio.pmtiles"
FAR, NEAR = 10, 11
STEP = {FAR: 2, NEAR: 1}  # metres: half of it is less than 1 % of slope between two pixels
FADE = 24  # pixels of NEAR, 1.8 km: from the fine heights to the coarse ones


def mosaic(folder, zoom, pool):
    """First pixel (x, y) and rows of heights of a folder of tiles."""
    files = sorted(pathlib.Path(folder).glob(f"{zoom}_*_*.png"))
    at = [tuple(map(int, f.stem.split("_")[1:])) for f in files]
    if not at:
        raise ValueError(f"{folder}: no tiles of zoom {zoom}")
    x0, y0 = min(x for x, _ in at), min(y for _, y in at)
    w, h = max(x for x, _ in at) - x0 + 1, max(y for _, y in at) - y0 + 1
    if len(files) != w * h:
        raise ValueError(f"{folder}: tiles are missing")
    rows = [[0.0] * (w * TILE) for _ in range(h * TILE)]
    for (x, y), tile in zip(at, pool.map(decode, files)):
        for i, row in enumerate(tile):
            rows[(y - y0) * TILE + i][(x - x0) * TILE:(x - x0 + 1) * TILE] = row
    return x0 * TILE, y0 * TILE, rows


def shrink(rows, k):
    """Every k by k pixels, their mean."""
    return [[sum(map(sum, zip(*[r[x:x + k] for r in rows[y:y + k]]))) / (k * k) for x in range(0, len(rows[0]), k)]
            for y in range(0, len(rows), k)]


def double(row):
    """A row twice as long: Catmull-Rom, so the slope has no steps."""
    wide = [row[0], row[0], *row, row[-1], row[-1]]
    out = []
    for i in range(2, len(wide) - 2):
        a, b, c, d, e = wide[i - 2:i + 3]
        out.append((-3 * a + 29 * b + 111 * c - 9 * d) / 128)
        out.append((-9 * b + 111 * c + 29 * d - 3 * e) / 128)
    return out


def grow(rows):
    across = [double(r) for r in rows]
    return [list(r) for r in zip(*(double(c) for c in zip(*across)))]


def blend(far, near):
    """The fine heights over the coarse ones."""
    x0, y0, rows = far
    nx, ny, fine = near
    w, h = len(fine[0]), len(fine)
    ease = [t * t * (3 - 2 * t) for t in ((i + 0.5) / FADE for i in range(FADE))]
    for y, line in enumerate(fine):
        row = rows[ny - y0 + y]
        for x, v in enumerate(line):
            edge = min(x, y, w - 1 - x, h - 1 - y)
            t = ease[edge] if edge < FADE else 1
            row[nx - x0 + x] += (v - row[nx - x0 + x]) * t


def png(job):
    """A tile of heights as a PNG."""
    step, rows = job
    stride, before, body = TILE * 3, bytes(TILE * 3), bytearray()
    for row in rows:
        line = b"".join((round((v + 32768) / step) * step * 256).to_bytes(3, "big") for v in row)
        best = None
        for how in (1, 2, 4):
            out = bytearray(stride)
            for i, v in enumerate(line):
                left, up = line[i - 3] if i > 2 else 0, before[i]
                if how == 1:
                    guess = left
                elif how == 2:
                    guess = up
                else:
                    corner = before[i - 3] if i > 2 else 0
                    a, b, c = abs(up - corner), abs(left - corner), abs(left + up - 2 * corner)
                    guess = left if a <= b and a <= c else up if b <= c else corner
                out[i] = v - guess & 255
            size = sum(v if v < 128 else 256 - v for v in out)
            if best is None or size < best[0]:
                best = size, how, out
        body.append(best[1])
        body += best[2]
        before = line

    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", TILE, TILE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(body), 9)) + chunk(b"IEND", b""))


def cut(z, level, box):
    """The tiles of a zoom that touch a box of pixels: ((z, x, y), rows)."""
    x0, y0, rows = level
    for ty in range(box[1] // TILE, -(-box[3] // TILE)):
        for tx in range(box[0] // TILE, -(-box[2] // TILE)):
            x, y = tx * TILE - x0, ty * TILE - y0
            yield (z, tx, ty), [r[x:x + TILE] for r in rows[y:y + TILE]]


def box(level):
    x0, y0, rows = level
    return x0, y0, x0 + len(rows[0]), y0 + len(rows)


def corner(z, x, y):
    """Latitude and longitude of the first corner of a tile."""
    n = 1 << z
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))), x / n * 360 - 180


def main(wide, close):
    start = time.time()
    with ProcessPoolExecutor() as pool:
        far, close = mosaic(wide, FAR, pool), mosaic(close, 13, pool)
        close = close[0] // 4, close[1] // 4, shrink(close[2], 4)
        near = far[0] * 2, far[1] * 2, grow(far[2])
        blend(near, close)
        pieces = [*cut(FAR, far, box(far)), *cut(NEAR, near, box(close))]
        done = dict(zip([at for at, _ in pieces], pool.map(png, [(STEP[at[0]], rows) for at, rows in pieces])))
    x0, y0, x1, y1 = (v // TILE for v in box(far))
    (n, w), (s, e) = corner(FAR, x0, y0), corner(FAR, x1, y1)
    size = pm.write(OUT, done, (s, w, n, e), {
        "name": "MuéveteUIO", "description": "Height of the ground around Quito", "type": "overlay", "format": "png",
        "attribution": "SRTM, courtesy of the U.S. Geological Survey; Mapzen Terrain Tiles",
    }, pictures=True)
    print(f"{len(done)} cuadros, {size / 1e6:.2f} MB, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main(*sys.argv[1:])
