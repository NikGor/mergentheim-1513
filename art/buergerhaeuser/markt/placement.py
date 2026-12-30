"""Привязка косых коллизий к порогам и проверка локальной копии сборки."""

from build import Market, PLOTS, HERE, city
from stadtaufbau.assemble import Model, GROUND, prepare
from shapely import Polygon
from pathlib import Path
import numpy as np
import sys
import json

root = HERE.parents[2]
out = Path(sys.argv[1])
game = out / "stage"
target = game / "assets/city"
target.mkdir(parents=True, exist_ok=True)
link = game / "assets/stadt.glb"
if not link.exists():
    link.symlink_to(root / "game/assets/stadt.glb")
base = Model(link)
ground = base.floor(GROUND)
rows, fixtures, lots = [], {}, []
for key in PLOTS:
    house = Market(key)
    label = house.label
    row = house.row
    at = house.origin + house.axes[:, 0] * house.entry_x
    h = float(ground.height(at))
    row.update(
        kind="complex",
        origin=[*house.origin, h],
        replaces=[row["plot"]],
        street=(house.origin - 1.6 * house.axes[:, 1]).tolist(),
    )
    print(
        label,
        base.lookup(np.array(row["plot"])),
        np.round(row["origin"], 4),
        "eave / ridge",
        round(h + row["eave"], 3),
        round(h + row["height"], 3),
    )
    rows.append(row)
    fixtures[row["source"]] = out / (label + ".blend")
    outline = house.xy @ house.axes.T + house.origin
    lot = Polygon(city[key]["outline"])
    assert Polygon(outline).symmetric_difference(lot).area < 1e-6
    lots.append(lot)
    door = row["door"]["width"]
    delta = [
        float(ground.height(at + house.axes[:, 0] * x)) - h for x in np.linspace(-door / 2, door / 2, 17)
    ]
    print("ground span", min(delta), max(delta))
lots.append(Polygon(city["house_-305_610"]["outline"]))
for a, b in zip(lots, lots[1:]):
    print("gap", a.distance(b))
    assert a.distance(b) > 0.4
(out / "plots.json").write_text(json.dumps(rows, indent=2) + "\n")
manifest = prepare(game, target, [dict(row, status="accepted") for row in rows], {"items": []}, fixtures)
for item in manifest["items"]:
    h = Market(item["id"])
    row = next(r for r in rows if r["id"] == item["id"])
    assert np.allclose(item["front"], -h.axes[:, 1]) and np.allclose(item["origin"], row["origin"])
    print("PASS pose", item["asset"])
