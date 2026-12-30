"""Поперечники и точки проб из плана, высоты в метрах от рынка. Общие файлы только читаются."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TOWN = HERE.parent / "stadtmodell"
sys.dont_write_bytecode = True
sys.path.append(str(TOWN))
import land
import plan

LAYERS = plan.read_plan()
ITEM = {e["id"]: e for group in LAYERS.values() for e in group if e["id"]}
GROUND = land.Land(TOWN / "gelaende.npz", LAYERS)
YARD = np.array([-126., 8.])
BED = YARD + [4., 0.]
STEP = 1.0
STATIONS = np.arange(-10., 10.01, STEP)
SUBMERGED = .55
BED_LENGTH, BED_WIDTH, BED_HEIGHT = 2.4, 1.2, .14
SPACING = 1.1


def ring(name):
    return np.array(ITEM[name]["subs"][0][0], float)


def area(q):
    x, z = np.array(q).T
    return (x @ np.roll(z, 1) - z @ np.roll(x, 1)) * .5


def unit(d):
    return d / np.linalg.norm(d)


def vineyard():
    """Центр широкого треугольника видимой полосы. Снимаем смещение накладки 25 мм."""
    with np.load(TOWN / "umland.npz") as data:
        tris = data["Weinberge_v"][data["Weinberge_tri"]].astype(float)
    near = tris[np.linalg.norm(tris.mean(1)[:, :2] - [370., -720.], axis=1) < 25]
    patch = max(near, key=lambda tri: abs(area(tri[:, :2])))
    site = patch.mean(0)
    site[2] -= .025
    east, south, _ = np.linalg.solve(np.column_stack((patch[:, :2], np.ones(3))), patch[:, 2])
    return site, np.array([east, -south])


VINE, SLOPE = vineyard()


class Reach:
    """s=0 в середине пробы. +s по руслу, +x вправо по ходу. План X/Z, локально Blender X/Y."""
    def __init__(self, name):
        self.name = name
        self.wet = name == "wachbach"
        self.half = ITEM[name]["sw"] / 2
        q = ring(name)
        if self.wet:
            self.center = q[25]
            # Продольная отметка одна для обоих соседей. Плато проходит через
            # стык на +10 м и ещё один излом. Пикетаж по ломаной, не по хорде.
            chain = np.r_[0., np.linalg.norm(np.diff(q, axis=0), axis=1).cumsum()]
            chain -= chain[25]
            self.chain = np.r_[np.arange(-12.,4.),np.arange(23.,26.)]
            long = np.column_stack([np.interp(self.chain, chain, col) for col in q.T])
            self.heights = GROUND.hoehe(long)
            assert np.all(np.diff(self.heights)<0.)
            self.tangents = unit(q[25] - q[24]), unit(q[26] - q[25])
            self.rim = self.half + land.UFER_KLEIN
            self.toe = self.half
            self.floor = self.toe - 1.05
        else:
            self.center = q[12:14].mean(0)
            self.tangents = (unit(q[12] - q[13]),) * 2
            self.rim = self.half
            self.toe = self.half - land.GRABEN_UFER
            self.floor = self.toe
        self.x = np.unique([-8., -self.rim, -self.toe, -self.floor, 0.,
                            self.floor, self.toe, self.rim, 8.])
        self.axis = (self.level(STATIONS) if self.wet else
                     GROUND.hoehe([self.point(t) for t in STATIONS]))
        self.origin = self.axis[len(STATIONS) // 2]
        self.rows = np.array([self.profile(t) for t in STATIONS])
        self.cut = self.rows[len(STATIONS) // 2]

    def point(self, s, x=0.):
        a, b = self.tangents
        tangent = b if s > 0 else a
        normal = unit(a + b) if s == 0 else tangent
        # В вершине ломаной смещаем до пересечения параллельных берегов.
        return self.center + s * tangent + x * np.array([-normal[1], normal[0]]) / (normal @ tangent)

    def profile(self, s):
        z = GROUND.hoehe([self.point(s, x) for x in self.x])
        if self.wet:
            z[abs(self.x) <= self.floor] = self.level(s) - SUBMERGED
            z[abs(self.x) == self.toe] = self.level(s)
        return z

    def level(self, s):
        if self.wet:
            if np.min(s)<self.chain[0] or np.max(s)>self.chain[-1]:
                raise ValueError("За пределами обследованного участка")
            return np.interp(s, self.chain, self.heights)
        return np.interp(s, STATIONS, self.axis)

    def surface(self, s, x):
        return np.interp(s, STATIONS, [np.interp(x, self.x, row) for row in self.rows]) - self.origin


DITCH, STREAM = Reach("stadtgraben"), Reach("wachbach")


if __name__ == "__main__":
    for r in DITCH, STREAM:
        print(r.name, "X/Z start, cut, end", np.round([r.point(t) for t in (-10, 0, 10)], 3))
        print("x, H cut", r.x, r.cut.round(4), "H axis", r.axis.round(4))
        print("bank", r.toe, r.rim, "m")
    print("base", GROUND.null, "yard/bed heights", GROUND.hoehe([YARD, BED]))
    print("vine XYZ(plan), gradient east/north", VINE, SLOPE)
    print("block-* gross m²", sum(area(ring) for name, el in ITEM.items()
                                  if name.startswith("block-") for ring, _ in el["subs"]))


def south_edge(s):
    """Место для примыкания улицы у начала лотка на (46.171, −243.534)."""
    return -1.28-.92*min(1.,max(0.,(s-4.)/4.))


def drain():
    """Пикетаж от наружного жёлоба Hadertor до низины. Урез, полуширина и нормаль вправо."""
    q = ring("stadtgraben")[8:14]
    distances = np.linalg.norm(np.diff(q,axis=0),axis=1)
    total = distances.sum()
    tangents = np.diff(q,axis=0)/distances[:,None]
    right = np.column_stack((-tangents[:,1],tangents[:,0]))
    normals = [right[0]]
    for a,b in zip(right,right[1:]):
        normals.append((a+b)/(1+a@b))
    normals.append(right[-1])
    s = 0.
    yield -1.,q[0]-tangents[0],right[0],None,None
    for j,d in enumerate(distances):
        for t in np.arange(0,d,.50):
            u = t/d
            p = q[j]+tangents[j]*t
            n = normals[j]*(1-u)+normals[j+1]*u
            h = -4.08-.355*(s+t)/total
            w = (.4+.031*np.sin((s+t)*.63)+.037*np.sin((s+t)*.327))*min(1.,.10+(total-s-t)/3.)
            yield s+t,p,n,h,w
        s += d
    yield s,q[-1],right[-1],-4.435,.04
    yield s+1.5,q[-1]+1.5*tangents[-1],right[-1],None,None
