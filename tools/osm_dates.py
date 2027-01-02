"""When each bus relation the dataset uses was last edited in OpenStreetMap.

    python -I tools/osm_dates.py

The extract does not say. An edit is not a visit, but a relation nobody has
touched since 2019 is a weaker witness than one of last month: trust.py counts
with it. Asks the public API, a hundred relations at a time.
"""
import json
import pathlib
import re
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "osm_dates.json"
API = "https://api.openstreetmap.org/api/0.6/relations.json?relations="


def main():
    text = (HERE / "catalog.py").read_text(encoding="utf-8") + (HERE / "announced.py").read_text(encoding="utf-8")
    ids = sorted({int(i) for i in re.findall(r"(?<![\d.])\d{5,8}(?!\d)", text)})
    out = {}
    for k in range(0, len(ids), 100):
        ask = urllib.request.Request(API + ",".join(map(str, ids[k:k + 100])), headers={"User-Agent": "transit-data-check/1.0"})
        with urllib.request.urlopen(ask, timeout=60) as r:
            out |= {str(e["id"]): e["timestamp"][:10] for e in json.load(r)["elements"]}
        time.sleep(1)
    OUT.write_text(json.dumps(dict(sorted(out.items())), indent=0) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(out)} de {len(ids)} relaciones")


if __name__ == "__main__":
    main()
