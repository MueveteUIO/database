"""Where two streets of Quito meet, from the names an address gives.

Businesses write "Av. Amazonas N26-179 y Orellana"; OpenStreetMap has "Avenida
Río Amazonas" and "Avenida Francisco de Orellana", two carriageways each. This
finds the corner, to tell whether a place is where its own address says.

  python -m doctest tools/corners.py
"""
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import streets  # noqa: E402

# Said or not, it is the same street.
_LOOSE = frozenset('av ave avda avenida calle c cl calles pasaje psje psj pje via de del la las los el y e gral general dr doctor crnel coronel cnel '
                   'padre fray san sn mariscal presidente pres sector barrio s n sn esq esquina lote km'.split())
_SPLIT = re.compile(r'\s+(?:y|e|&|and|entre|esq\w*\.?|con|frente a|junto a|diagonal a|cerca de)\s+|[,;/()&|]|\s-\s'
                    r'|\s+(?=(?:edificio|edif|edf|ed|piso|local|oficina|ofic|of|consultorio|centro comercial|c\.? ?c|sector|barrio|torre|planta|urb\w*)\b)', re.I)
_DOOR = re.compile(r'\b(?:n|s|e|oe|ne|no|so|se|lt|lote|of|local|piso|casa|dpto|km|mz|bloque)?\s?\d+[a-z]?(?:\s?-\s?\d+[a-z]?)+\b|#\s?\w+|\b(?:n|s|e|oe)\s?\d+[a-z]{0,2}\b|\bs\s?/\s?n\b', re.I)


def words(name):
    """
    >>> sorted(words('Av. Río Amazonas')), sorted(words('Calle 10 de Agosto'))
    (['amazonas', 'rio'], ['10', 'agosto'])
    """
    s = ''.join(c for c in unicodedata.normalize('NFKD', name.lower()) if not unicodedata.combining(c))
    return frozenset(w for w in re.findall(r'[a-z0-9]+', s) if w not in _LOOSE)


def parts(address):
    """The streets an address seems to name, in its order, each with whether it
    says that it meets the one before ("Amazonas y Colón", not "Amazonas, Colón").

    >>> [(sorted(p), met) for p, met in parts('Av. Amazonas N26-179 y Orellana, Edificio Uno')]
    [(['amazonas'], False), (['orellana'], True), (['edificio', 'uno'], False)]
    >>> [(sorted(p), met) for p, met in parts('Colón y Amazonas Edificio Uno')]
    [(['colon'], False), (['amazonas'], True), (['edificio', 'uno'], False)]
    """
    found, start, met = [], 0, False
    cuts = [(m.start(), m.end(), len(m[0].strip()) > 1 or m[0].strip().lower() in ('y', 'e', '&')) for m in _SPLIT.finditer(address)]
    for at, end, word in [*cuts, (len(address), 0, False)]:
        w = words(_DOOR.sub(' ', address[start:at]))
        # A lone number is a door: "Av. Colón 254".
        w = frozenset(x for x in w if not x.isdigit() or (len(x) < 3 and len(w) > 1))
        if any(len(x) > 2 for x in w):
            found.append((w, met))
            met = word
        else:
            met = met or word
        start = end
    return found


class Corners:
    """The corners of the streets in calles.json (osm_pbf.py)."""

    def __init__(self, path):
        self.at, ways, _ = streets.load(path)
        self.nodes, self.names, self.by_word = {}, {}, {}
        for w in ways:
            name = w['tags'].get('name')
            if not name or w['tags']['highway'] in ('footway', 'steps', 'path', 'cycleway', 'track'):
                continue
            k = words(name)
            if k:
                self.nodes.setdefault(k, set()).update(n for n in w['nodes'] if n in self.at)
        for k in self.nodes:
            for x in k:
                self.by_word.setdefault(x, set()).add(k)
        self.memo = {}

    def named(self, said):
        """The streets whose name has every word of [said]."""
        sets = [self.by_word.get(x, set()) for x in said]
        return set.intersection(*sets) if sets else set()

    def of(self, address):
        """Every corner that [address] may mean, in metres. Often two or three a
        few steps apart (an avenue has two carriageways); far apart when the city
        has several streets by that name."""
        p = parts(address)
        for (a, _), (b, met) in zip(p, p[1:]):
            if met and (found := self.meet(a, b)):
                return found
        return []

    def only(self, address, spread=300):
        """The corner that [address] means, when there is just one."""
        found = self.of(address)
        if not found:
            return None
        x, y = (sorted(c[i] for c in found)[len(found) // 2] for i in (0, 1))
        return (x, y) if all(streets.dist((x, y), c) < spread for c in found) else None

    def meet(self, a, b):
        key = frozenset((a, b))
        if key not in self.memo:
            out = []
            for s in self.named(a):
                for t in self.named(b):
                    if s != t:
                        out += [self.at[n] for n in self.nodes[s] & self.nodes[t]] or self._almost(s, t)
            self.memo[key] = out
        return self.memo[key]

    def _almost(self, s, t, reach=45):
        """Two streets that end on a roundabout or on a carriageway without a
        name do not share a point, but come close."""
        grid = {}
        for n in self.nodes[t]:
            x, y = self.at[n]
            grid.setdefault((x // reach, y // reach), []).append((x, y))
        best = None
        for n in self.nodes[s]:
            x, y = self.at[n]
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for q in grid.get((x // reach + i, y // reach + j), ()):
                        d = streets.dist((x, y), q)
                        if d < reach and (best is None or d < best[0]):
                            best = d, ((x + q[0]) / 2, (y + q[1]) / 2)
        return [best[1]] if best else []
