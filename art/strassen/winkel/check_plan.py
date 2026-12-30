"""Сверка поперечников Winkel с кварталами L40, входами и прилавками."""

import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RELIEF = ROOT / "art/buergerhaeuser/relief"


def blocks():
    svg = ET.parse(ROOT / "docs/history/maps/stadtplan-1513.svg")
    parcels = []
    for path in svg.findall(".//*[@id='L40']/{*}path"):
        if not path.get("id", "").startswith("block-"):
            continue
        rings = [
            [tuple(map(float, pair.split(","))) for pair in re.findall(r"[-.\d]+,[-.\d]+", ring)]
            for ring in path.attrib["d"].split("M")[1:]
        ]
        parcels.append(Polygon(rings[0], rings[1:]).buffer(0))
    assert parcels
    return unary_union(parcels)


def check():
    city = json.loads((ROOT / "art/haeuser/stadt.json").read_text())
    ledger = json.loads((HERE / "plaetze.json").read_text())
    parcels = blocks()
    routes = [(b["label"], b["door"]) for b in city["buildings"] if b.get("door")]
    routes.extend((p["id"], p) for p in city["passages"])
    routes.extend(city["drives"].items())
    paths = [(name, LineString(p["path"]), p["width"] / 2) for name, p in routes if len(p["path"]) > 1]
    errors = []
    accepted = {
        p["asset"] for p in json.loads((RELIEF / "plots.json").read_text()) if p["status"] == "accepted"
    }
    for row in ledger["survey"]:
        if row["model"] and not accepted.issuperset(row["assets"]):
            errors.append(row["id"] + " (сосед не принят)")
    for row in ledger["sites"] + ledger["access"] + ledger["survey"]:
        if "at" not in row:
            assert not row["model"]
            continue
        x, z, _ = row["at"]
        a = math.radians(row["angle"])
        radius = row.get("cut", row["width"]) / 2
        cross = LineString([(x + i * math.cos(a), z - i * math.sin(a)) for i in (-radius, radius)])
        conflicts = [name for name, path, width in paths if cross.distance(path) < width + 0.09]
        street = cross.difference(parcels).length
        if street > 0.01:
            conflicts.append(f"L40 {street:.2f} м")
        for asset in row["assets"]:
            if not asset:
                continue
            file = RELIEF / (asset + ".json")
            if not row["model"] and not file.exists():
                continue
            spec = json.loads(file.read_text())
            side = spec.get("square_side")
            if not side or side[3] != "counter":
                continue
            ox, oz = spec["origin"][:2]
            sx, sz = spec["street"]
            if side[0] * ((x - ox) * (sz - oz) - (z - oz) * (sx - ox)) > 0:
                conflicts.append(asset)
        if conflicts:
            print(row["id"], *conflicts)
            if row["model"]:
                errors.append(row["id"])
    if errors:
        raise SystemExit("Перекрыты проходы " + ", ".join(errors))


if __name__ == "__main__":
    check()
