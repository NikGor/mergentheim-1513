"""Средний и дальний виды по осям и контурам LOD0, общий конёк, открытый проезд."""

import numpy as np
from shapely import box, union_all
from frame import Plane, X, Y, Z, OAK, LIME, STONE, BOARD
from surface import facing


class Shell:
    def __init__(self):
        self.roofs = []
        self.tiers = []
        self.walls = []

    def wall(self, p, n, shape, openings, lime):
        self.walls.append((p, n, shape, openings, lime))

    def build(self, m, tiles, row):
        far = m.lod == 2
        for args in self.roofs:
            tiles(*args)
        for ref, n, shape, openings, lime in self.walls:
            p = Plane(m, ref.name, ref.o, ref.u)
            holes = []
            for j, g in enumerate(openings):
                x, z, b, h = g.bounds
                arch = ref.name in ("Front", "Yard", "Press") and j == len(openings) - 1
                if arch:
                    loss = 0.26 if ref.name == "Front" else 0
                    g = g.simplify(0.12 if far else 0.04)
                    if loss:
                        g = g.buffer(-loss, join_style="mitre")
                    holes.extend([g, box(x + loss, -1.69, b - loss, 0.31)])
                    continue
                if far and (
                    h - z < 0.93
                    or ref.name in ("TowerEast", "WestEnd", "CellarEast", "Store", "NorthWest")
                ):
                    continue
                cut = g.simplify(0.235 if far else 0.042)
                plug = ref.name == "Kemenate" and z > 3.7 and b - x > 0.75 or ref.name == "Press"
                m.part = p.name + ("Plug" if plug else "Recess")
                holes.append(cut)
                if far:
                    p.solid("hole", STONE if plug else OAK, cut, 0, None)
                else:
                    glass = cut.buffer(-min(0.14, (b - x) * 0.174), join_style="mitre")
                    p.solid("reveal", "Limestone", cut.difference(glass), -0.048, 0.134)
                    p.solid("hole", STONE if plug else BOARD, glass, 0.128, None)
                    if plug and b - x < 1.75 and z > 5:
                        mid = (x + b) / 2
                        p.block("slot", BOARD, mid - 0.095, mid + 0.095, h - 0.96, h - 0.39, 0.12, None)
            area = shape.difference(union_all(holes))
            m.part = p.name + "Stone"
            if lime is None:
                p.solid("wall", STONE, area, 0, None)
            else:
                facing(p, n, area, lime)
        for ref, n, lo, hi, count, lights in self.tiers:
            p = Plane(m, ref.name, ref.o, ref.u)
            m.part = p.name + "Frame"
            p.block("timber", OAK, 0, n, lo - 0.23, hi, 0.014, None)
            xx = np.linspace(0, n - 0.187, count + 1)
            for i, (l, r) in enumerate(zip(xx, xx[1:])):
                if i not in lights:
                    p.block("infill", LIME, l + 0.187, r, lo + 0.186, hi - 0.194, 0.002, None)
                    if not far and i % 4 != 2:
                        a, b = l + 0.187, r
                        u, v = (a + 0.18, b - 0.18) if i % 2 else (b - 0.18, a + 0.18)
                        from frame import Frame

                        shape = box(a, lo + 0.186, b, hi - 0.194)
                        f = Frame(p, shape)
                        g = f.brace("tenon", shape, (u, lo + 0.186), (v, hi - 0.194), 0.158)
                        p.solid("strut", OAK, g, -0.003, None)
        if row["asset"] == "Durchfahrt":
            m.part = "Passage"
            for x, s in [(-118.902, 1), (-116.098, -1)]:
                p = Plane(m, "side", [x, 50.82 if s > 0 else 41.46, 0], -s * Y)
                p.block("lining", STONE, 0, 9.36, -0.5, 4.7, 0, None)
            p = Plane(m, "floor", [-117.5, 41.46, 4.59], X, Y)
            m.face(
                "ceiling",
                OAK,
                [p.point(x, y, 0) for x, y in [(-1.6, 0), (-1.6, 9.36), (1.6, 9.36), (1.6, 0)]],
                X,
            )
        if row["asset"] == "Bernhard":
            m.part = "Bellcote"
            p = Plane(m, "cote", [-106.3, 45.95, 0])
            for i in [-0.68, 0.68]:
                for j in [-0.68, 0.68]:
                    p.block(
                        "leg", OAK, i - 0.095, i + 0.095, 11.44, 14.58, j - 0.095, j + 0.095, grain=(0, 1)
                    )
            p.block("bell", OAK, -0.29, 0.29, 13.2, 14.1, -0.28, 0.28)
            p.block("cross", OAK, -0.038, 0.038, 16.3, 16.98, -0.038, 0.038)
            p.block("arm", OAK, -0.2, 0.2, 16.72, 16.8, -0.038, 0.038)
            pts = [p.point(u, 14.58, v) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                m.face("cap", OAK, [a, b, p.o + Z * 16.41], (b - a) / 2)
            if not far:
                for x in [-109.68, -105.77, -101.48, -97.39]:
                    q = Plane(m, "pier", [x, 41.24, 0])
                    q.block("pier", STONE, -0.354, 0.354, -0.31, 6.51, -0.82, 0.16)
        elif row["asset"] == "Kelter":
            m.part = "PressFrame"
            p = Plane(m, "press", [-126.624, 63.93, 0], Y)
            for x in (-1.52, 1.01, 1.54):
                p.block("stand", OAK, x - 0.107, x + 0.107, 0.08, 3.55, -0.39, 0.39)
            p.block("bed", OAK, -1.69, 1.34, 0.27, 0.56, -0.63, 0.63)
            p.block("lever", OAK, -1.89, 2.07, 2.4, 2.85, -0.22, 0.22)
            p.block("basket", OAK, -0.69, 0.69, 0.56, 1.64, -0.69, 0.69)
            for x in (-2.67, 2.09):
                p.block("leaf", OAK, x - 0.81, x + 0.81, 0.08, 3.61, -2.36, -2.26)
