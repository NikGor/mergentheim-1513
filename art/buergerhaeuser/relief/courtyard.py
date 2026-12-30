"""Haus 125, реконструкция F. Два самостоятельных объёма с воротами на общем участке."""

from pathlib import Path
import os
import copy
import csv
from section import np, X, Y, OAK, LIME, BOARD, IRON, STONE, Plane, Polygon
from approach import entrance


class Hall(Plane):
    """С дальнего края улицы у старого дома оставляем откосы и выступ подоконника."""

    def solid(self, name, mat, shape, depth, back, grain=(1, 0), bevel=0, *args, **kw):
        if mat == LIME:
            start = len(self.mesh.faces)
            self.panel(name, shape, "B")
            self.mesh.faces[start:] = [
                face for face in self.mesh.faces[start:] if ((face[2] - self.o) @ self.depth).max() < 0.1
            ]
            return
        if name.startswith("rail_sill"):
            return super().solid(name, mat, shape, 0.006, back, grain)
        super().solid(name, mat, shape, depth, back, grain, bevel, *args, **kw)


def divide(s, xy, axis, ground):
    # +X смотрит к рынку. Западный вход стоит в метре от шва, как в плане.
    r = xy[1, 0]
    left, right = -4.44, -1.03
    z0 = 3.18
    spec = dict(s)
    east = dict(
        spec,
        asset="CourtEast",
        datum=z0,
        eave=z0 + 2.86,
        jetty=0.094,
        front="gable",
        gable="side",
        frame_type="storeyed",
        pitch=1.27,
        hip=0,
        base="timber",
        lower=[[0.09, 1.12, "grille", 0]],
        upper=[[-2.29, 1.54, "grille", 0], [1.81, 0.94, "wood", 0]],
        braces="lh/rhl",
        loft=[0.61, 1.12, 0.24, 1.91],
        years=dict(base=1440, frame=1440, roof=1440, alteration=1490),
        door=copy.deepcopy(s["door"]),
    )
    west = dict(spec, asset="CourtWest")
    for q, a, b, d, door in [(east, -r, left, 11.42, -7.54), (west, right, r, 9.79, 0.0)]:
        q["centre"] = (a + b) * 0.5
        u, v = q["centre"], (b - a) * 0.5
        q["offset"] = door
        q["rise"] = 0.068 if q is east else 0
        q["origin"] = [*s["origin"][:2], s["origin"][2] + q["rise"]]
        entrance(q, axis, Path(os.environ["HOUSE_WORK"]), ground)
        q["offset"] -= u
        q["entry"] = [q["offset"] + sign * 0.47 for sign in (-1, 1)]
        if q is west:
            for field in ("lower", "upper"):
                q[field] = [[x - u, *data] for x, *data in q[field]]
        near = -r + d * (xy[3, 0] + r) / xy[3, 1] if a == -r else a
        far = r + d * (xy[2, 0] - r) / xy[2, 1] if b == r else b
        q["corners"] = [[-v, 0], [v, 0], [far - u, d], [near - u, d]]
        q["width"], q["depth"] = 2 * v, d
        q["height"] = q["eave"] + q["pitch"] * (d * 0.5 if q is west else v) + 0.369
        q["rain"] = []
        q["entry_type"] = "single"
    s.update(
        houses=[west, east],
        gate=[left, right],
        division="F. Длинный контур в карте мог соединить два хозяйства. Служитель и второй дом около 1440 года, решение координатора 29.12.2026.",
        width=2 * r,
    )


def probes(s, out):
    import bays

    rows = []
    for q in s["houses"]:
        u = q["centre"]
        bays.probes(q, q["width"] * 0.5, out)
        path = out / (q["asset"] + "-openings.csv")
        with path.open() as f:
            data = list(csv.reader(f))
        path.unlink()
        for row in data[1:]:
            row[0] = s["asset"]
            for i in [3, 4]:
                row[i] = float(row[i]) + u
            row[5] = float(row[5]) + q["rise"]
            rows.append(row)
        if q["asset"] == "CourtWest":
            s["relief"] = {k: [a + u, *v] for k, (a, *v) in q["relief"].items()}
    with (out / (s["asset"] + "-openings.csv")).open("w") as f:
        csv.writer(f).writerows([data[0], *rows])
    s["height"] = max(q["height"] for q in s["houses"])


def plain(p, a, b, cap, stone, side=False):
    # Оштукатуренный двор с выпусками балок. Поля отделены настоящими стойками.
    foot = 2.78 if stone else 0.48
    mat = STONE if p.lod < 2 else OAK
    p.block("base", mat, a, b, -1.56, foot + 0.024, 0, None)
    p.block("band", OAK, a - 0.042, b + 0.042, foot - 0.076, foot + 0.072, -0.018, None)
    if not stone:
        p.block("tie", OAK, a - 0.045, b + 0.045, 2.75, 3.08, -0.012, None)
    p.block("plate", OAK, a - 0.04, b + 0.04, cap - 0.225, cap + 0.018, -0.012, None)
    levels = [(foot, cap - 0.2)] if stone else [(foot, 2.78), (3.05, cap - 0.2)]
    n = int(np.ceil((b - a) / 2.98))
    for j, (lo, hi) in enumerate(levels):
        left = a
        for k, x in enumerate(np.linspace(a, b, n + 1)[1:]):
            right = x if k == n - 1 else x - 0.086
            p.block("field" + str(k), LIME, left - 0.045, right + 0.045, lo, hi, 0, None)
            if k < n - 1:
                p.block("post" + str(k), OAK, right, x + 0.086, lo, hi, -0.012, None, grain=(0, 1))
            left = x + 0.086


def cottage(m, s):
    from bays import front, attic
    from house import cover
    from neighbours import fit
    from eaves import LongRoof

    r = s["width"] * 0.5
    dep = s["depth"]
    h = s["eave"]
    old = s["front"] == "eaves"
    c = np.array(s["corners"])
    v = s["jetty"]
    p = Plane(m, "front", (0, 0, 0), X)
    m.part = "Street"
    m.estate = True
    m.quoin_radius = r
    if m.lod == 2:
        if old:
            plain(p, -r, r, h, old)
        else:
            from bays import tier, mosaic

            p.block("plinth", OAK, -r, r, -1.56, 0.534, 0, None)
            p.block("door", OAK, *s["entry"], 0.53, 2.305, 0, None)
            mosaic(p, r, s, False)
            p.block("tie", OAK, -r, r, s["datum"] - 0.3, s["datum"] + 0.31, -v, 0.14)
            up = Plane(m, "up", (0, -v, 0), X)
            p.block("plate", OAK, -r, r, h - 0.224, h, -v, 0.12)
            tier(up, r, s, True, False)
    else:
        front(p, r, s, v, False)
    m.part = "Yard"
    y = Plane(m, "rear", (0, dep, 0), -X)
    plain(y, -r, r, h, old)
    for i in [-1, 1]:
        m.part = "Return" + str(i)
        wall = Plane(m, m.part, (r * i, 0, 0), i * Y)
        plain(wall, *sorted([-v * i, dep * i]), h, old, True)
    if old:
        fit(m, c, False)
        LongRoof(s, c).build(m, s)
    else:
        m.part = "Gable"
        top = h + s["pitch"] * r
        shape = Polygon([(-r, h), (r, h), (0, top)])
        y.solid("plank", BOARD, shape, 0, None, (0, 1))
        up = Plane(m, "attic", (0, -v, 0), X)
        if not m.lod:
            attic(up, r, h, top, top, s, False)
        else:
            up.solid("gable", OAK, shape, 0, None, (0, 1))
        m.part = "Roof"
        cover(m, r, dep + v, h, top, v)
        fit(m, c, False)
    m.part = "Deck"
    m.face("floor", OAK, [np.r_[pt, s["datum"]] for pt in c], X)
    m.face("earth", OAK, [np.r_[pt, -0.045] for pt in c], X)


def compound(m, s):
    from finish import Timber

    m.joinery = 1.082
    m.lime_age = 0.56
    m.rain = []
    for house in s["houses"]:
        sub = Timber(m.lod, house["asset"])
        sub.broad = True
        sub.clean_cut = True
        sub.estate = True
        sub.omit_hidden = m.lod == 1
        sub.joinery = 1.05 if house["jetty"] == 0 else 1.18
        sub.rain = house["rain"]
        cottage(sub, house)
        shift = house["centre"] * X + np.array([0, 0, house["rise"]])
        m.faces.extend(
            (house["asset"] + part, mat, t + shift, g, *rest, c + shift)
            for part, mat, t, g, *rest, c in sub.faces
        )
        m.rain.extend((x + shift[0], *rest) for x, *rest in sub.rain)
        m.nails.extend(p + shift for p in sub.nails)
        m.pulls.extend(p + shift for p in sub.pulls)
    m.part = "Passage"
    p = Plane(m, "yardgate", (0, 0.29, 0), X)
    a, b = s["gate"]
    mid = (a + b) / 2
    p.block("head", OAK, a, b, 2.79, 3.14, -0.098, 0.097)
    p.block("leaf", BOARD, a, b, -0.2, 2.81, 0, None, grain=(0, 1), tone=0.72)
    if not m.lod:
        for i in range(16):
            p.block(
                "leaf" + str(i),
                BOARD,
                a + (b - a) * i / 16 + 0.004,
                a + (b - a) * (i + 1) / 16 - 0.004,
                -0.13,
                2.806,
                -0.047,
                0,
                grain=(0, 1),
            )
        for x in [a, b - 0.17]:
            p.block("post", OAK, x, x + 0.17, -0.23, 2.81, -0.127, 0.086, grain=(0, 1))
        for u, v in [(a, mid - 0.44), (b, mid + 0.44)]:
            for z in [0.63, 2.22]:
                p.block("strap", IRON, *sorted([u, v]), z, z + 0.055, -0.065, -0.047)
    # Задняя граница двора. Неровный частокол на двух прогонах.
    a, b = np.array(s["corners"][2:])[::-1]
    length = np.linalg.norm(b - a)
    q = Plane(m, "yard", np.r_[a, 0], np.r_[(b - a) / length, 0])
    if m.lod:
        q.block("fence", BOARD, 0, length, -0.4, 1.97, 0, None, grain=(0, 1))
        return
    rng = np.random.default_rng(s["seed"])
    for z in (0.47, 1.55):
        q.block("rail", OAK, 0, length, z, z + 0.147, 0.014, 0.091)
    for x in np.linspace(0.08, length - 0.08, 12):
        q.block("post", OAK, x - 0.076, x + 0.076, -0.4, 2.07, 0.091, 0.217, grain=(0, 1))
    edges = np.linspace(0, length, round(length / 0.234))
    for k, (u, v) in enumerate(zip(edges, edges[1:])):
        q.block(
            "leaf" + str(k),
            BOARD,
            u + 0.003,
            v - 0.003,
            -0.34,
            rng.uniform(1.86, 2.03),
            0.014,
            None,
            grain=(0, 1),
        )
