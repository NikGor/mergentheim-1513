"""Ось за портным, у западного края двора и по восточной стороне последнего дома."""

import sys, json
from pathlib import Path
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "torweg"))
from plan_roads import Exit, BASE as BASE, WORK, TOWN, CITY, ROOT as ROOT
from road import PLAN, RELIEF
from platz import ost
from clearance import pose, wagon, STEER

OUT = WORK / "rammel"
BURG = json.loads((HERE.parent / "burg/city.json").read_text())
SOUTH = json.loads((HERE.parent / "funken/city.json").read_text())[0]
ADJOIN = [BURG[0], SOUTH]
HOMES = [
    r
    for r in json.loads((RELIEF / "plots.json").read_text())
    if r["asset"]
    in [
        "Pear",
        "Prune",
        "BurgAcht",
        "BurgSechs",
        "Courtway",
        "Vault",
        "Tenon",
        "Booth",
        "Page",
        "Stall",
        "Balance",
        "Sill",
    ]
]
AREA = geo.Polygon(
    [
        (56, 1),
        (67, 0),
        (68, 11),
        (75, 17),
        (80, 25),
        (85, 31),
        (91, 48),
        (90, 56),
        (75, 60),
        (70, 52),
        (71, 42),
        (65, 29),
        (56, 21),
    ]
)
for r in ADJOIN:
    AREA = AREA.difference(geo.Polygon(r["cut"]))
assert AREA.is_valid and AREA.geom_type == "Polygon" and not AREA.interiors
tags = {n.get("extras", {}).get("plot_id"): k for k, n in TOWN.nodes.items()}
HOUSES = [geo.Polygon(r["subs"][0][0]) for r in PLAN["L70"] if r["id"] in ("burggasse-6", "burggasse-8")]
DOORS = []
HEIGHTS = {"house_784_180": 0.510, "house_648_280": 0.575}
STEPS = {}
for home in HOMES:
    if home["id"] in HEIGHTS:
        card = json.loads((RELIEF / (home["asset"] + ".json")).read_text())
        line = np.array([home["sill"] + ost.face(home) @ [u, 0.595] for u in np.linspace(-0.32, 0.32, 17)])
        STEPS[tuple(home["sill"])] = (
            line,
            home["origin"][2] + card["step"] - 0.001 * np.array(card["approach_mm"]),
        )
assert len(STEPS) == 2
for row in CITY["buildings"]:
    if row["id"] not in tags:
        continue
    footprint = geo.Polygon(row["outline"])
    if not footprint.intersects(AREA.buffer(5)):
        continue
    HOUSES.append(footprint)
    if row["street_card"] != 23:
        continue
    p, v = np.array(row["door"]["path"][:2])
    if AREA.buffer(-0.2).contains(geo.Point(p)):
        DOORS.append((p, v, HEIGHTS.get(row["id"], BASE.height(p))))


class Lane(Exit):
    def __init__(self, cart=False):
        self.path = geo.LineString(
            [
                (60.03, -7),
                (60.48, 1),
                (61.77, 9),
                (63.2, 14.4),
                (67.19, 19.58),
                (72.85, 23.45),
                (76.6, 30.7),
                (79.5, 37.65),
                (81.4, 44.6),
                (83.15, 52.7),
                (83.2, 57.4),
                (82.9, 59.86),
            ]
        )
        if cart:
            # Переднюю ось и дышло нужно заранее вывести из створа на перекрёстках.
            angles = np.linspace(0, np.pi / 2, 10)
            into = [[53.75 + 6.9 * np.sin(a), 0.12 - 6.9 * np.cos(a)] for a in angles]
            out = [[82.2 + 6.9 * (1 - np.cos(a)), 51.6 + 6.9 * np.sin(a)] for a in angles]
            self.path = geo.LineString(
                [[46, -6.78], *into, *list(self.path.coords)[2:-3], *out, [96, 57.78]]
            )
        self.knots = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(geo.get_coordinates(self.path), axis=0), axis=1))
        ]
        self.length = self.knots[-1]


ROAD = Lane()


def drive():
    cart = Lane(cart=True)
    stop = cart.length - wagon.BASE
    s = np.linspace(0, stop, int(np.ceil(stop * 20)) + 1)
    rear = cart.along(s)
    direction = np.gradient(rear, axis=0)
    yaw = np.unwrap(np.arctan2(direction[:, 1], direction[:, 0]))
    turn = np.arctan(wagon.BASE * (np.interp(s + 0.5, s, yaw) - np.interp(s - 0.5, s, yaw)))
    print("rear m", stop, "max turn", np.degrees(abs(turn).max()))
    assert max(abs(turn)) < STEER
    trips = []
    for p, a, t in zip(rear, yaw, turn):
        boxes, wheels = pose(p, a, t)
        for box in boxes[:2]:
            d = (box[3] - box[0]) * 0.5
            e = d * (1.2 / np.linalg.norm(d) - 1)
            box[:] = np.array(box) + [-e, -e, e, e]
        trips.append([np.round(wheels, 5).tolist(), np.round(boxes, 5).tolist()])
    return trips


if __name__ == "__main__":
    print(AREA, AREA.area, DOORS)
    boxes = geo.polygons(np.array([b for _, b in drive()]).reshape(-1, 4, 2))
    for home in HOUSES:
        if np.any(geo.intersects(boxes, home)):
            print("hit", home, geo.area(geo.intersection(boxes, home)).max())
