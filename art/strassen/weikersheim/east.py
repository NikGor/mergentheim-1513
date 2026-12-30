"""Дорога на Вайкерсхайм. От южного края старой площадки до восточного моста."""

from pathlib import Path
import sys
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "torweg"))
from plan_roads import Exit, GATES, BRIDGES, CITY, TOWN, BASE as BASE, ROOT as ROOT, WORK as WORK
from road import AREA as BURG, CASTLE


class Eastern(Exit):
    def __init__(self):
        self.asset = "Kapuziner"
        self.gate = next(r for r in GATES if r["id"] == "gate_east")
        self.bridge = next(r for r in BRIDGES if r["id"] == "burggassentor_steg")
        self.point = np.array(self.gate["origin"][:2])
        self.base = np.array(self.bridge["origin"][:2])
        self.end = np.array(self.bridge["end"][:2])
        forward = self.base - self.point
        forward /= np.linalg.norm(forward)
        side = np.array([-forward[1], forward[0]])
        lip = self.base - forward * 1.90
        self.area = (
            geo.Polygon(
                [
                    (138, -24),
                    (175, -25),
                    (240, 55),
                    lip - side * 3.1,
                    lip + side * 3.1,
                    (215, 57),
                    (192, 35),
                    (176, 23),
                    (155, 13),
                    (138, 2),
                ]
            )
            .difference(BURG)
            .difference(CASTLE)
        )
        path = [[134, -10.4], [157, -10.05], [169, -4.75], [179, 4.14], [194, 19.5], [210, 36.46]]
        self.path = geo.LineString([*path, self.point, self.base, self.end])
        self.knots = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(geo.get_coordinates(self.path), axis=0), axis=1))
        ]
        self.length = self.knots[-1]
        self.stop = self.knots[-3]
        self.doors = []
        tags = {v.get("extras", {}).get("plot_id"): k for k, v in TOWN.nodes.items()}
        for r in CITY["buildings"]:
            if r["street_card"] not in [7, 28] or r["id"] not in tags:
                continue
            p = np.array(r["door"]["path"][0])
            if self.area.buffer(-0.28).contains(geo.Point(p)):
                self.doors.append([*p, TOWN.pose(tags[r["id"]])[0][2]])
        self.doors.append(self.gate["origin"])


ROUTE = Eastern()
