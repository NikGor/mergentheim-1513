"""Северный ход между двумя рынками, погостом и проездом Hadertor."""

import json
from pathlib import Path
import sys
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "torweg"))
from plan_roads import Exit, BRIDGES, CITY, TOWN, BASE as BASE, ROOT as ROOT, WORK as WORK, GATES as GATES
from platz import AREA as MARKET, PLAN

PAIR = json.loads((HERE.parent / "anschluss/city.json").read_text())[:2]
BANK = geo.Polygon(PAIR[1]["cut"])
CHANNELS = {
    k: geo.LineString(next(v["subs"][0][0] for v in PLAN["L72"] if v["id"] == "stadtbach-" + k))
    for k in ["east", "west", "outlet"]
}


class Northern(Exit):
    def __init__(self):
        self.asset = "Hadergasse"
        self.gate = next(g for g in GATES if g["id"] == "gate_north")
        self.bridge = next(b for b in BRIDGES if b["id"] == "hadertor_steg")
        self.point = np.array(self.gate["origin"][:2])
        self.base = np.array(self.bridge["origin"][:2])
        self.end = np.array(self.bridge["end"][:2])
        forward = self.end - self.base
        forward /= np.linalg.norm(forward)
        side = np.array([-forward[1], forward[0]])
        lip = self.base - forward * 1.6
        shape = geo.Polygon(
            [
                (3, -28),
                (29, -28),
                (31, -55),
                (31, -71),
                (25.749, -81.6),
                (25.749, -88),
                (31, -99),
                (34, -124),
                (23, -139),
                (7, -151),
                (3, -158),
                (-4, -173),
                (3, -180),
                (22, -190),
                (40, -200),
                (54, -218),
                (54, -230),
                lip + side * 2.7,
                lip - side * 2.7,
                (32, -229),
                (21, -215),
                (12, -205),
                (-14, -194),
                (-29, -184),
                (-31, -147),
                (-31, -124),
                (-23, -119),
                (-14, -128),
                (0, -129),
                (13, -121),
                (16, -103),
                (15, -85),
                (13, -59),
                (5, -46),
            ]
        )
        self.area = shape.difference(MARKET).difference(BANK)
        assert self.area.geom_type == "Polygon" and not self.area.interiors
        path = [
            [12, -24],
            [13, -32],
            [16, -38],
            [20.75, -46],
            [21.5, -54],
            [22.87, -62],
            [23.25, -67],
            [22.13, -76],
            [22.18, -85],
            [22.54, -97],
            [22.91, -104],
            [21.67, -112],
            [19.65, -119],
            [17.32, -123.2],
            [11.3, -127.6],
            [2, -132.3],
            [-7, -136.9],
            [-12.6, -140.7],
            [-15.17, -146.5],
            [-15.54, -154],
            [-15.61, -170],
            [-14, -176],
            [-10, -181],
            [-3, -185],
            [7, -189.2],
            [20, -197.3],
            [29, -204.94],
            [36.61, -213],
            [40.65, -219],
            [42.06, -221.85],
        ]
        self.path = geo.LineString([*path, self.point, self.base, self.end])
        self.knots = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(geo.get_coordinates(self.path), axis=0), axis=1))
        ]
        self.length = self.knots[-1]
        self.stop = self.knots[-3]
        tags = {v.get("extras", {}).get("plot_id"): k for k, v in TOWN.nodes.items()}
        self.doors = []
        for row in CITY["buildings"]:
            if row["street_card"] not in [4, 5, 16] or row["id"] not in tags:
                continue
            p = row["door"]["path"][0]
            if self.area.buffer(-0.28).contains(geo.Point(p)):
                self.doors.append([*p, TOWN.pose(tags[row["id"]])[0][2]])
        self.doors.extend([self.gate["origin"], GATES[2]["origin"]])


ROUTE = Northern()
