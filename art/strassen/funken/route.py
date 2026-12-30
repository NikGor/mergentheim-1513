"""Funckengeßlein. Переезд Hafner и северный обход двора с амбаром."""

import sys, json
from pathlib import Path
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "torweg"))
from plan_roads import Exit, BASE as BASE, WORK, TOWN, CITY, ROOT as ROOT
from platz import ost
from clearance import pose, wagon, STEER

OUT = WORK / "funken"
MARKET = json.loads((HERE.parent / "markt/city.json").read_text())
SOUTH = json.loads((HERE.parent / "torweg/city.json").read_text())
HERB = next(r for r in json.loads((ost.RELIEF / "plots.json").read_text()) if r["asset"] == "Herbs")
CARD = json.loads((ost.RELIEF / "Herbs.json").read_text())
STEP = np.array([HERB["sill"] + ost.face(HERB) @ [u, 0.595] for u in np.linspace(-0.32, 0.32, 17)])
TOP = HERB["origin"][2] + CARD["step"]
HEIGHTS = TOP - np.array(CARD["approach_mm"]) * 0.001
ADJOIN = MARKET + [SOUTH[0]]
# Косая граница с верхним рынком следует за вырезом Hafner.
AREA = geo.Polygon(
    [
        (12, 62),
        (31, 62),
        (31, 57),
        (52, 55),
        (69, 57),
        (87, 54),
        (98, 49),
        (108, 48),
        (117, 50),
        (116, 51),
        (119, 53),
        (116, 55),
        (117, 59),
        (104, 59),
        (95, 63),
        (82, 67),
        (80, 74),
        (58, 74),
        (42, 76),
        (12, 76),
    ]
)
for r in ADJOIN:
    AREA = AREA.difference(geo.Polygon(r["cut"]))
assert AREA.is_valid and AREA.geom_type == "Polygon" and not AREA.interiors
tags = {n.get("extras", {}).get("plot_id"): k for k, n in TOWN.nodes.items()}
FRONTS = []
DOORS = []
HOUSES = []
for row in CITY["buildings"]:
    if row["id"] not in tags:
        continue
    footprint = geo.Polygon(row["outline"])
    if not footprint.intersects(AREA.buffer(5)):
        continue
    HOUSES.append(footprint)
    if row["street_card"] != 25:
        continue
    p = np.asarray(row["door"]["path"][0])
    if row["id"] == HERB["id"]:
        p = np.asarray(HERB["sill"])
    elif AREA.buffer(-0.25).contains(geo.Point(p)):
        DOORS.append([*p, TOWN.pose(tags[row["id"]])[0][2]])
    FRONTS.append((np.asarray(row["outline"][:2]), p))


class Lane(Exit):
    def __init__(self):
        self.path = geo.LineString(
            [
                (5, 70.28),
                (10.6, 70.28),
                (18.2, 69.49),
                (26, 69.74),
                (33, 69.26),
                (40, 66.88),
                (50, 65.48),
                (63, 65.72),
                (71, 65.08),
                (78, 61.75),
                (82, 59.86),
                (90, 58.17),
                (99, 55.70),
                (107, 54.15),
                (116, 53.42),
            ]
        )
        self.knots = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(geo.get_coordinates(self.path), axis=0), axis=1))
        ]
        self.length = self.knots[-1]


ROAD = Lane()


def drive():
    stop = ROAD.length - wagon.BASE
    s = np.linspace(0, stop, int(np.ceil(stop * 20)) + 1)
    rear = ROAD.along(s)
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
