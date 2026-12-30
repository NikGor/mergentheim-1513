"""Дорога на мельницы. От рынка до западного моста."""

import json
from pathlib import Path
import sys
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "torweg"))
from plan_roads import Exit, BRIDGES, CITY, TOWN, BASE as BASE, ROOT as ROOT, WORK as WORK
from platz import AREA as MARKET
from aprons import WEST

GATES = json.loads((ROOT / "art/stadtbefestigung/west.json").read_text())
OCHSEN = geo.Polygon(json.loads((HERE.parent / "anschluss/city.json").read_text())[3]["cut"])
K3 = json.loads((ROOT / "art/schoental/parts.json").read_text())[1]["origin"]


class Western(Exit):
    def __init__(self):
        self.asset = "Muehlwehr"
        self.gate = next(r for r in GATES if r["id"] == "gate_west")
        self.bridge = next(r for r in BRIDGES if r["id"] == "muehlwehrtor_steg")
        self.point = np.array([-229.064209, 2.818357])
        self.base = np.array(self.bridge["origin"][:2])
        self.end = np.array(self.bridge["end"][:2])
        forward = self.base - self.point
        forward /= np.linalg.norm(forward)
        side = np.array([-forward[1], forward[0]])
        lip = self.base - forward * 1.30
        self.area = (
            geo.Polygon(
                [
                    (-16, -11),
                    (-30, -14),
                    (-47, -21),
                    (-80, -25),
                    (-165, -26),
                    (-184, -12),
                    (-209, 6),
                    (-214, 14),
                    (-214, 25),
                    (-220, 25),
                    (-222.5, 27.7),
                    (-226, 18),
                    lip - side * 2.7,
                    lip + side * 2.7,
                    (-231, -12),
                    (-208, -21),
                    (-191, -31),
                    (-179, -47),
                    (-140, -48),
                    (-126, -46),
                    (-115, -46),
                    (-89, -44),
                    (-60, -40),
                    (-37, -36),
                    (-27, -34),
                    (-16, -28),
                ]
            )
            .difference(MARKET)
            .difference(OCHSEN)
        )
        path = [
            [-17.5, -17],
            [-23, -24],
            [-28, -26.8],
            [-44, -29.4],
            [-75, -33.5],
            [-97, -36.6],
            [-157, -37],
            [-171, -35.6],
            [-177, -32.2],
            [-192, -20],
            [-209, -10],
            [-222.067, -1.06],
        ]
        self.path = geo.LineString([*path, self.point, self.base, self.end])
        self.knots = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(geo.get_coordinates(self.path), axis=0), axis=1))
        ]
        self.length = self.knots[-1]
        self.stop = self.knots[-3]
        self.doors = []
        built = {row["id"]: row["origin"][2] for row in WEST}
        tags = {v.get("extras", {}).get("plot_id"): k for k, v in TOWN.nodes.items()}
        for r in CITY["buildings"]:
            if r["street_card"] != 8 or r["id"] not in tags:
                continue
            p = np.array(r["door"]["path"][0])
            if self.area.buffer(-0.28).contains(geo.Point(p)):
                self.doors.append([*p, built.get(r["id"], TOWN.pose(tags[r["id"]])[0][2])])
        self.doors.extend(
            [
                next(g["origin"] for g in GATES if g["id"] == "gate_west_keeper"),
                self.gate["origin"],
                [K3[0], -41.37, 0.23782],
            ]
        )


ROUTE = Western()
