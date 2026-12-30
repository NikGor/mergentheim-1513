"""Выезд к Oberes Tor по плану. Высоты на краях от исходного рельефа, внутри от оси хода."""

import json
from pathlib import Path
import sys
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "burg"))
from road import BASE as BASE, ROOT, TOWN, WORK as WORK
from platz import RIVERS
from ochsen import CITY

WALL = ROOT / "art/stadtbefestigung"
GATES = json.loads((WALL / "placement.json").read_text())
BRIDGES = json.loads((ROOT / "art/bruecken/city.json").read_text())
WETTE = json.loads((HERE.parent / "wette.json").read_text())
UPPER = json.loads((HERE.parent / "upper.json").read_text())
MILL = geo.Polygon(UPPER["cut"])
POND = geo.Polygon(WETTE["cut"])


# Положительный поперечник направлен на запад при движении на юг.
class Exit:
    def __init__(self):
        self.asset = "Hafner"
        self.gate = next(r for r in GATES if r["id"] == ("gate_south"))
        self.bridge = next(r for r in BRIDGES if r["id"] == ("oberes_tor_steg"))
        self.point = np.array(self.gate["origin"][:2])
        self.base = np.array(self.bridge["origin"][:2])
        self.end = np.array(self.bridge["end"][:2])
        one, two = UPPER["cut"][:2]
        self.area = geo.Polygon(
            [
                (-17, 69),
                (17, 69),
                (13, 132),
                (6, 151),
                (5, 175),
                (-5, 188),
                one,
                two,
                (-18, 186),
                (-30, 178),
                (-29, 155.8),
                (-12.9, 155.8),
                (-15.9, 140),
                (-29, 140),
                (-32, 132),
                (-31, 78),
            ]
        )
        path = [
            [0.38, 62],
            [0.35, 70],
            [-1.8, 87],
            [-4.6, 108],
            [-6.85, 129],
            [-9.16, 148],
            [-9.05, 166],
            [-8.88, 177.9],
        ]
        assert self.area.intersection(POND).area < 1e-6 and self.area.intersection(MILL).area < 1e-6
        assert self.area.geom_type == "Polygon" and self.area.is_valid
        self.path = geo.LineString([*path, self.point, self.base, self.end])
        self.knots = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(geo.get_coordinates(self.path), axis=0), axis=1))
        ]
        self.length = self.knots[-1]
        self.stop = self.knots[-3]
        self.doors = []
        tags = {v.get("extras", {}).get("plot_id"): k for k, v in TOWN.nodes.items()}
        for r in CITY["buildings"]:
            if r["street_card"] != (2) or r["id"] not in tags:
                continue
            p = np.array(r["door"]["path"][0])
            if self.area.buffer(-0.28).contains(geo.Point(p)):
                self.doors.append([*p, TOWN.pose(tags[r["id"]])[0][2]])
        self.doors.append(self.gate["origin"])

    def along(self, s):
        # Скруглённые вершины ломаной. Усредняем центр задней оси на окне 6 м.
        t = np.atleast_1d(s)
        pts = geo.get_coordinates(self.path)
        q = pts[0] + np.outer(t, (pts[1] - pts[0]) / self.knots[1])
        legs = np.diff(pts, axis=0) / np.diff(self.knots)[:, None]
        for k, bend in zip(self.knots[1:-1], np.diff(legs, axis=0)):
            v = t - k
            q += np.outer(np.where(v > 3, v, np.maximum(v + 3, 0) ** 2 / 12), bend)
        return q

    def normal(self, s):
        tangent = self.along(s + 0.01) - self.along(s - 0.01)
        return np.c_[-tangent[:, 1], tangent[:, 0]] / np.linalg.norm(tangent, axis=1)[:, None]

    def locate(self, pts):
        s = geo.line_locate_point(self.path, geo.points(pts))
        return s, np.sum((pts - self.along(s)) * self.normal(s), axis=1)


ROUTE = Exit()


def river(i, z):
    x, t = RIVERS[i].T
    return np.interp(z, t, x)


def water(i, z):
    # Сход от верхних ворот в сторону рынка, единая отметка на разветвлении.
    if i == 0:
        return np.interp(
            z, [69, 80, 100, 132, 140, 156, 178, 182], [0.231, 0.304, 0.449, 0.721, 0.856, 1.12, 1.67, 1.92]
        )
    return np.interp(z, [69, 80, 102, 127, 144, 179, 182], [0.231, 0.304, 0.50, 0.807, 1.014, 1.87, 1.92])


def sway(s):
    return 0.094 * np.sin(s * 0.43) + 0.052 * np.cos(0.92 * s)
