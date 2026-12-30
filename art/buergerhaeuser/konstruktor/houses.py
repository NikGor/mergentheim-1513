"""Два замкнутых контура. Фасад задаёт начало координат, углы задней стены независимы."""

import json
from pathlib import Path
import sys
import numpy as np
from frame import Frame, Mesh, Plane, Polygon, box, OAK, LIME, BOARD, TILE, STONE, X, Y, Z, unit
from joinery import door, shelf, stud, window, shutter

HERE = Path(__file__).resolve().parent
EAVE = 5.86


def post(f, name, x, lo, hi, width=0.18, bow=0.0):
    """Плавная стрела до 10 мм и небольшая разница между вершиной и пятой."""
    left, _, right, _ = f.shape.bounds
    if f.plane.lod < 2 and (abs(x - left) < 1e-6 or abs(x + width - right) < 1e-6):
        f.reserve_corner(name, box(x, lo, x + width, hi))
        return
    if not bow:
        f.beam(name, x, x + width, lo, hi, True)
        return
    t = np.linspace(0, 1, 5)
    line = x + bow * 4 * t * (1 - t)
    z = lo + (hi - lo) * t
    f.add(name, Polygon(list(zip(line, z)) + list(zip(line + width - 0.008 * t, z))[::-1]), (0, 1))


def base(p, a, b, height, stone=True):
    p.block(
        "base" + str(a),
        STONE if p.lod < 2 and stone else OAK,
        a,
        b,
        -1.56,
        height,
        0,
        0.2 if p.lod < 2 else None,
    )


class Wall(Plane):
    """Стыкуем торцы по линии от наружного угла до пересечения внутренних граней."""

    def bind(self, a, b, adjacent, thickness=0.2, other=(0.2, 0.2)):
        self.limits = a, b
        self.ends = [-np.dot(n, self.depth) / np.dot(n, self.u) for n in adjacent]
        self.slopes = [
            (width / thickness - np.dot(n, self.depth)) / np.dot(n, self.u)
            for n, width in zip(adjacent, other)
        ]
        return self

    def point(self, x, z, depth):
        if self.lod == 2:
            # Припуск дальней мозаики оставляем лишь в пределах стен.
            a, b = [v + depth * d for v, d in zip(self.limits, self.ends)]
            x = min(b, max(a, x))
        elif depth > 0:
            for limit, slope in zip(self.limits, self.slopes):
                if abs(x - limit) < 1e-7:
                    x = limit + depth * slope
                    break
        return super().point(x, z, depth)


class Joists(Plane):
    """Разбивка на выпуски в одной доле пролёта от стены до стены."""

    def __init__(self, mesh, plot):
        super().__init__(mesh, "tie")
        self.plot = plot

    def point(self, x, z, depth):
        fraction = (1 + x / self.plot.r) * 0.5
        slope = (1 - fraction) * self.plot.k[-1] + fraction * self.plot.k[1]
        return super().point(x + depth * slope, z, depth)


class Plot:
    def __init__(self, row, corners):
        self.row = row
        self.rope = row["trade"] == "rope"
        self.jet = 0.136 if self.rope else 0.229
        self.pitch = 1.77 if self.rope else 1.48
        a, b, c, d = np.array(corners)
        self.origin = (a + b) / 2
        u = unit(b - a)
        self.axes = np.column_stack([u, [u[1], -u[0]]])
        self.xy = np.round((corners - self.origin) @ self.axes, 9)
        assert np.allclose(self.xy @ self.axes.T + self.origin, corners)
        assert abs(np.linalg.norm(b - a) - row["width"]) < 0.006
        assert abs(np.linalg.norm(c - b) - row["depth"]) < 0.006
        self.r = self.xy[1, 0]
        self.k = {s: (x - s * self.r) / y for s, (x, y) in zip((1, -1), self.xy[2:])}
        self.m = sum(self.k.values()) / 2
        self.back = unit(self.xy[3] - self.xy[2])
        self.ridge_end = self.rear(self.m, 0)
        self.rear_plane = np.r_[self.ridge_end, 0.0]
        self.back_u = np.r_[self.back, 0.0]
        self.l = -np.linalg.norm(self.ridge_end - self.xy[2])
        self.h = np.linalg.norm(self.ridge_end - self.xy[3])
        self.top = self.z(*self.ridge_end, 1)

    def rear(self, k, x, over=0):
        # Прямая x = k*y+x0 пересекает наклонный дворовый торец.
        a, b = self.xy[2] + over * np.array([self.back[1], -self.back[0]])
        y = (b * self.back[0] + (x - a) * self.back[1]) / (self.back[0] - k * self.back[1])
        return np.array([x + k * y, y])

    def z(self, x, y, s):
        return EAVE + self.pitch * (self.r + s * (self.k[s] * y - x))

    def side_normal(self, s):
        return unit(np.array([-s, s * self.k[s], 0.0]))

    def face(self, mesh, rear, upper):
        if rear:
            p = Wall(mesh, "back" + str(upper), self.rear_plane, self.back_u)
            a, b = self.l, self.h
        else:
            y = -self.jet if upper else 0
            p = Wall(mesh, "jet" if upper else "shop", (0, y, 0))
            a, b = -self.r + y * self.k[-1], self.r + y * self.k[1]
        sides = (1, -1) if rear else (-1, 1)
        thickness = 0.38 if not (upper or rear or self.rope) else 0.2
        p.bind(a, b, [self.side_normal(i) for i in sides], thickness)
        return p, a, b

    def entry(self, p, lower, upper):
        door(p, "entry", lower, upper, 0.155, 2.305)
        if p.lod == 2:
            return
        p.block("step", STONE, lower - 0.135, upper + 0.135, -0.08, 0.081, -0.54, -0.208, bevel=0.014)
        p.block("tread", STONE, lower - 0.02, upper + 0.02, -0.08, 0.155, -0.208, 0, bevel=0.009)

    def recess(self, wall, key, a, b, lo, hi):
        # За линией рамы откос расходится внутрь. Ни одна грань не касается решётки.
        start = len(wall.mesh.faces)
        opening = [(a, lo), (b, lo), (b, hi), (a, hi)]
        depth = 0.63
        front = [wall.point(x, z, 0.196) for x, z in opening]
        back = [
            wall.point(x + dx, z + dz, depth)
            for (x, z), (dx, dz) in zip(
                opening, [(-0.15, -0.07), (0.15, -0.07), (0.15, 0.17), (-0.15, 0.17)]
            )
        ]
        for j in range(4):
            wall.mesh.face(
                key + "reveal", BOARD, [front[j - 1], front[j], back[j], back[j - 1]], Z, tone=0.69
            )
        wall.mesh.face(key + "shadow", BOARD, back, Z, tone=0.69)
        self.shadows.append(slice(start, len(wall.mesh.faces)))

    def shop(self, mesh):
        p, a, b = self.face(mesh, False, False)
        w = self.row["door"]["width"] / 2
        far = mesh.lod == 2
        if not self.rope:
            # Каменные откосы и сплошные простенки между проёмами.
            stone = STONE if not far else "Lime"
            lo, hi = 0.958, 2.267
            l, r = 0.90, 2.506

            def block(key, x, y, z, t):
                name = "masonryR" if far and key in ("pier", "right", "foot") else key
                if far and key == "left":
                    name = "masonryL"
                trim = far and key in ("lintel", "threshold")
                pad = 0.006 if trim else 0
                p.block(
                    name,
                    OAK if trim else stone,
                    x - pad,
                    y + pad,
                    z - pad,
                    t + pad,
                    0.0005 if trim else 0,
                    None if far else 0.38,
                )

            if far:
                # На длинном ребре кладки и у коротких простенков разная
                # разбивка. Два внутренних откоса закрывают Т-стык в растре.
                for side in (-1, 1):
                    edge = side * self.r
                    outer = edge + self.k[side] * 0.053 - side * 0.005
                    inner = edge - side * 0.053
                    pts = [
                        (inner, 0.005, -1.56),
                        (outer, 0.053, -1.56),
                        (outer, 0.053, 2.77),
                        (inner, 0.005, 2.77),
                    ]
                    mesh.face(f"return{side}", LIME, pts[::side], unit(np.subtract(pts[1], pts[0])))
            block("left", a, -w, -1.56, 2.505)
            block("threshold", -w, w, -1.56, 0.155)
            block("pier", w, l, -1.56, 2.505)
            block("foot", l, r, -1.56, lo)
            block("right", r, b, -1.56, 2.505)
            block("lintel", a, b, 2.505, 2.60)
            p.block(
                "beam",
                OAK,
                a - 0.006 if far else a,
                b + 0.006 if far else b,
                2.60,
                2.77,
                0,
                None if far else 0.38,
                bevel=0.006,
            )
            for i, (x, y, h) in enumerate([(-w, w, 2.305), (l, r, hi)]):
                pad = 0.005 if far else 0
                p.block(
                    f"lintel{i}",
                    OAK,
                    x - pad,
                    y + pad,
                    h - pad,
                    2.505,
                    0.0003 if far else -0.019,
                    None if far else 0.38,
                    bevel=0.007,
                )
                if mesh.lod == 1:
                    for side, t in enumerate((x, y)):
                        p.block(
                            f"jamb{i}{side}",
                            OAK,
                            t - 0.054,
                            t + 0.054,
                            0.155 if not i else lo,
                            h,
                            -0.052,
                            0.011,
                            grain=(0, 1),
                        )
                if not mesh.lod:
                    for side, t in enumerate((x, y)):
                        p.block(
                            f"jamb{i}{side}",
                            OAK,
                            t - 0.054,
                            t + 0.054,
                            0.155 if not i else lo,
                            h,
                            -0.052,
                            0.011,
                            bevel=0.006,
                            grain=(0, 1),
                        )
                    p.block(f"head{i}", OAK, x - 0.15, y + 0.15, h + 0.01, 2.49, -0.06, -0.019, bevel=0.007)
            window(p, "turn", l, r, lo, hi, (109, 120), glazed=False, recess=self.recess)
            if not far:
                self.bowls(p, l, r, lo)
            if not mesh.lod:
                # Угловые камни уложены с перевязкой.
                for s in (-1, 1):
                    for i in range(8):
                        edge = s * self.r
                        inner = edge - s * (0.255 + 0.125 * (i % 2))
                        p.block(
                            f"quoin{s}{i}",
                            "Ashlar",
                            *sorted([edge, inner]),
                            0.006 + i * 0.311,
                            0.31 + i * 0.311,
                            -0.028 - 0.004 * np.cos(i * 3),
                            0,
                            bevel=0.009,
                        )
        else:
            base(p, a, -w, 0.31)
            base(p, -w, w, 0.155)
            base(p, w, b, 0.31)
            f = Frame(p, box(a, 0.155, b, 2.77))
            for i, (x, y) in enumerate([(a, -w), (w, b)]):
                f.beam(f"base{i}", x, y, 0.155, 0.31, mat=None)
                f.beam(f"foot{i}", x, y, 0.31, 0.49)
            f.beam("cap", a, b, 2.565, 2.77)
            f.beam("opening", -w, w, 0.155, 2.305, mat=None)
            f.beam("lintel", -w, w, 2.305, 2.565)
            l, r = -2.16, -0.661
            for i, (x, y) in enumerate(
                ((a, a + 0.20), (l - 0.17, l), (r, -w), (w, w + 0.19), (b - 0.2, b))
            ):
                post(f, f"post{i}", x, 0.49, 2.565, y - x)
                if not mesh.lod:
                    stud(p, f"peg{i}", (x + y) * 0.5, 2.662)
            f.beam("light", l, r, 1.15, 2.33, mat=None)
            f.beam("head", l, r, 2.33, 2.565)
            f.beam("sill", l, r, 1, 1.15)
            f.beam("frieze", a + 0.2, l - 0.17, 1, 1.15)
            centre = 1.69
            post(f, "king", centre, 0.49, 2.565, 0.172)
            for i, (x, y) in enumerate(((w + 0.19, centre), (centre + 0.172, b - 0.20))):
                cell = box(x, 0.49, y, 2.565)
                side = x if not i else y
                reach = 1 if not i else -1
                f.brace(f"low{i}", cell, (side + 0.129 * reach, 0.49), (side + reach * 0.77, 1.695), 0.137)
                f.brace(
                    f"high{i}", cell, (side + 0.129 * reach, 2.565), (side + reach * 0.77, 1.395), 0.126
                )
                f.cross(f"high{i}", f"low{i}")
            f.close()
            if not far:
                for j, x in enumerate((l, r)):
                    edge = x - 0.05 if not j else x + 0.05
                    p.block(
                        f"rebate{j}",
                        BOARD,
                        *sorted([x, edge]),
                        1.15,
                        2.33,
                        -0.046,
                        0,
                        grain=(0, 1),
                        bevel=0.003,
                    )
            window(p, "work", l, r, 1.15, 2.33, (110, 77), glazed=False, recess=self.recess)
            shelf(p, l, r)
            if not far:
                self.coils(p)
        self.entry(p, -w, w)

    def rooms(self, mesh):
        p, a, b = self.face(mesh, False, True)
        f = Frame(p, box(a, 3.04, b, 5.66))
        f.beam("foot", a, b, 3.04, 3.22)
        f.beam("cap", a, b, 5.46, 5.66)
        left, right = (-1.795, -0.538) if self.rope else (-1.89, -0.82)
        other, last = (0.68, 1.75) if self.rope else (0.37, 1.826)
        for i, (x, y) in enumerate(
            (
                (a, a + 0.2),
                (left - 0.16, left),
                (right, right + 0.18),
                (other - 0.165, other),
                (last, last + 0.159),
                (b - 0.2, b),
            )
        ):
            post(f, f"post{i}", x, 3.22, 5.46, y - x)
            if not mesh.lod:
                stud(p, f"peg{i}", (x + y) / 2, 3.14)
        for i, (x, y) in enumerate(((left, right), (other, last))):
            f.beam(f"light{i}", x, y, 4.07, 5.176, mat=None)
            f.beam(f"sill{i}", x, y, 3.924, 4.07)
            f.beam(f"head{i}", x, y, 5.176, 5.46)
        for i, (x, y) in enumerate(((a + 0.20, left - 0.16), (last + 0.159, b - 0.2))):
            s = 1 if i else -1
            near = x if i else y
            f.brace(
                f"arm{i}",
                box(x, 3.22, y, 5.46),
                (near + 0.114 * s, 3.22),
                (near + ((y - x) - 0.02) * s, 4.81),
                0.14 + i * 0.01,
            )
        if self.rope:
            cell = box(left, 3.22, right, 3.924)
            f.brace("up", cell, (left + 0.115, 3.22), (right - 0.115, 3.924), 0.12)
            f.brace("down", cell, (right - 0.115, 3.22), (left + 0.115, 3.924), 0.12)
            f.cross("up", "down")
            f.brace(
                "spine",
                box(right + 0.18, 3.22, other - 0.165, 5.46),
                (right + 0.305, 3.22),
                (other - 0.29, 5.46),
                0.15,
            )
        else:
            f.beam("rail", right + 0.18, other - 0.165, 3.924, 4.07)
        f.close()
        for i, (x, y) in enumerate(((left, right), (other, last))):
            angles = ([(153, 72), (94, 139)] if self.rope else [(149, 38), (121, 159)])[i]
            window(p, f"room{i}", x, y, 4.07, 5.176, angles, 1 if y - x < 1.12 else 2, False, self.recess)

    def yard(self, mesh):
        p, a, b = self.face(mesh, True, False)
        far = mesh.lod == 2
        if not self.rope:
            base(p, a, -0.46, 2.77)
            base(p, 0.46, b, 2.77)
            base(p, -0.46, 0.46, 0.155)
            p.block("over", OAK, -0.46, 0.46, 2.305, 2.77, 0, None if far else 0.2)
        else:
            base(p, a, -0.46, 0.31)
            base(p, 0.46, b, 0.31)
            base(p, -0.46, 0.46, 0.155)
            f = Frame(p, box(a, 0.155, b, 2.77))
            f.beam("cap", a, b, 2.565, 2.77)
            f.beam("entry", -0.46, 0.46, 0.155, 2.305, mat=None)
            f.beam("over", -0.46, 0.46, 2.305, 2.565)
            for i, (l, r) in enumerate(((a, -0.46), (0.46, b))):
                f.beam(f"base{i}", l, r, 0.155, 0.31, mat=None)
                f.beam(f"foot{i}", l, r, 0.31, 0.49)
                post(f, f"post{i}", l, 0.49, 2.565, 0.19)
                post(f, f"corner{i}", r - 0.19, 0.49, 2.565, 0.19)
                f.brace(
                    f"brace{i}", box(l + 0.19, 0.49, r - 0.19, 2.565), (l + 0.37, 0.49), (r - 0.19, 2.16)
                )
            f.close()
        if far:
            p.block("gate", OAK, -0.466, 0.466, 0.15, 2.31, 0.0004, None, grain=(0, 1))
        else:
            p.block("gate", BOARD, -0.46, 0.46, 0.155, 2.305, 0.047, 0.175, grain=(0, 1), bevel=0.004)
            if not mesh.lod:
                for i in range(5):
                    x = -0.46 + i * 0.184
                    p.block(
                        f"board{i}",
                        BOARD,
                        x + 0.002,
                        x + 0.182,
                        0.155,
                        2.305,
                        0.015,
                        0.047,
                        grain=(0, 1),
                        bevel=0.004,
                    )
                for i, z in enumerate([0.38, 1.98]):
                    p.block(f"strap{i}", "Iron", -0.463, 0.11, z, z + 0.034, 0.003, 0.018)
        p.block(
            "joist",
            OAK,
            a,
            b,
            2.763 if far else 2.77,
            3.047 if far else 3.04,
            0.00065 if far else 0,
            None if far else 0.2,
        )
        p.name += "Upper"
        f = Frame(p, box(a, 3.04, b, 5.66))
        f.beam("foot", a, b, 3.04, 3.22)
        f.beam("head", a, b, 5.46, 5.66)
        for i, (l, r) in enumerate([(a, a + 0.2), (-0.725, -0.55), (0.55, 0.716), (b - 0.2, b)]):
            post(f, f"post{i}", l, 3.22, 5.46, r - l)
        f.beam("sill", -0.55, 0.55, 3.87, 4.03)
        f.beam("opening", -0.55, 0.55, 4.03, 5.46, True, OAK if far else BOARD)
        for i, (l, r) in enumerate([(a + 0.2, -0.725), (0.716, b - 0.2)]):
            f.brace(f"leg{i}", box(l, 3.22, r, 5.46), (l + 0.15, 3.22), (r, 5.18))
            if r - l > 4:
                mid = (r + l) / 2
                f.beam(f"stud{i}", mid - 0.075, mid + 0.075, 3.22, 5.46, True)
                f.cross(f"leg{i}", f"stud{i}")
        f.close()
        if not mesh.lod:
            for i in range(6):
                x = -0.55 + i * 1.1 / 6
                p.block(
                    f"shut{i}", BOARD, x + 0.002, x + 0.181, 4.04, 5.45, -0.03, 0, grain=(0, 1), bevel=0.003
                )
            for i, z in enumerate([4.29, 5.18]):
                p.block(f"bar{i}", OAK, -0.545, 0.545, z, z + 0.08, -0.061, -0.03)

    def side(self, mesh, s):
        far = mesh.lod == 2
        front = self.xy[0 if s < 0 else 1]
        rear = self.xy[3 if s < 0 else 2]
        length = np.linalg.norm(rear - front)
        u = unit(rear - front)
        p = Wall(mesh, f"side{s}", np.r_[front, 0.0], s * np.r_[u, 0.0])
        normals = [Y, np.cross(Z, self.back_u)][::s]
        bays = 5 if self.rope else 4
        for level, (bottom, top) in enumerate(((0.31, 2.77), (3.04, 5.66))):
            p.name = f"side{s}-{level}"
            start = 0 if level == 0 else -self.jet / u[1]
            a, b = sorted([start * s, length * s])
            front_width = 0.38 if not self.rope and not level else 0.20
            p.bind(a, b, normals, other=(front_width, 0.20)[::s])
            if not level:
                base(p, a, b, 0.31 if self.rope else top)
                if not self.rope:
                    continue
            f = Frame(p, box(a, bottom, b, top))
            lo, hi = bottom + 0.18, 5.46 if level else 2.565
            f.beam("foot", a, b, bottom, lo)
            f.beam("head", a, b, hi, top)
            # Торцевые 20 см — боковые лица угловых стоек фасадов.
            piers = [(a, a + 0.20)]
            for j in range(1, bays):
                t = length * j / bays
                x = s * t
                piers.append((x - 0.09, x + 0.09 + 0.006 * np.sin(3 * j)))
            piers = sorted(piers + [(b - 0.20, b)])
            for j, (x, y) in enumerate(piers):
                bow = (0.009 if j % 2 else -0.007) if (not mesh.lod and j not in (0, bays)) else 0
                post(f, f"post{j}", x, lo, hi, y - x, bow)
            for j, ((_, x), (y, _)) in enumerate(zip(piers, piers[1:])):
                # Связи заканчиваются на обвязке. Общая ось уходит от кривой стойки.
                if j in (0, bays - 1) or self.rope and not far and j == 2:
                    l, r = (x + 0.32, y - 0.78) if j == 0 else (y - 0.32, x + 0.78)
                    f.brace(f"diag{j}", box(x, lo, y, hi), (l, lo), (r, hi), 0.141)
            f.close()
        # До глубины 200 мм торец закрыт крайним выпуском и настилом.
        start = -self.jet if far else 0.20
        a, b = sorted([start / u[1] * s, length * s])
        p.bind(a, b, normals, other=(0.0, 0.20)[::s])
        p.block(
            "band",
            OAK,
            a,
            b,
            2.762 if far else 2.77,
            3.048 if far else 3.04,
            0.0006 if far else 0,
            None if far else 0.20,
            end=True,
        )
        a, b = sorted([-self.jet / u[1] * s, length * s])
        p.bind(a, b, normals)
        p.block(
            "plate", OAK, a, b, 5.653 if far else 5.66, EAVE, 0.0006 if far else 0, None if far else 0.20
        )

    def corners(self, mesh):
        # Одна стойка с косым сечением вместо двух пересекающихся призм.
        # Оба фасада резервируют место для неё в своей проекции.
        p = Plane(mesh, "junction", right=X, up=Y)
        for upper in (False, True):
            if not upper and not self.rope:
                continue
            lo, hi = (3.22, 5.46) if upper else (0.49, 2.565)
            for s in (-1, 1):
                along = unit(np.array([self.k[s], 1.0]))
                for rear in (False, True):
                    face, l, r = self.face(mesh, rear, upper)
                    sign = -s if rear else s
                    origin = face.point(l if sign < 0 else r, 0, 0)[:2]
                    width = 0.19 if rear and not upper else 0.20
                    a = -sign * face.u[:2] * width
                    b = along * (-0.20 if rear else 0.20)
                    # Грани вдоль стен доходят до их реальных внутренних углов.
                    end = origin + a + b
                    section = Polygon([origin, origin + a, end, origin + b])
                    p.solid(f"{upper}{s}{rear}", OAK, section, -hi, -lo, end=True)

    def carrier(self, bearing):
        # Внутренняя грань на 200 мм от наружной по нормали.
        # Оставляем заведение на 12 мм, одинаковое на обеих щеках.
        def end(s, y):
            return s * self.r + y * self.k[s] - s * 0.188 * np.hypot(1, self.k[s]), y

        front, back = bearing - 0.107, bearing + 0.107
        return Polygon([end(-1, front), end(1, front), end(1, back), end(-1, back)])

    def jetty(self, mesh):
        p = Plane(mesh, "tie")
        a, b = -self.r, self.r
        if mesh.lod == 2:
            Joists(mesh, self).block("band", OAK, a, b, 2.763, 3.043, 0.00063, None)
        else:
            n = 5 if self.rope else 4
            bearing = self.xy[2, 1] / n
            section = Plane(mesh, "tie", right=X, up=Y)
            section.solid("carrier", OAK, self.carrier(bearing), -2.77, -2.56)
            for x in (-1.1, 1.1):
                p.block(
                    f"support{x}",
                    OAK,
                    x - 0.104,
                    x + 0.104,
                    -0.05,
                    2.56,
                    bearing - 0.107,
                    bearing + 0.107,
                    grain=(0, 1),
                )
            p = Joists(mesh, self)
            end_width = 0.187
            start = a
            for i, x in enumerate(np.linspace(a, b - end_width, 9 if self.rope else 10)):
                if i:
                    p.block(f"seal{i}", BOARD, start, x, 2.77, 2.98, 0, 0.2)
                # Выпуски крайних осей принимают боковые обвязки.
                depth = bearing + 0.087 if i not in (0, (8 if self.rope else 9)) else 0.20
                p.block(
                    f"end{i}",
                    OAK,
                    x,
                    x + end_width,
                    2.77,
                    2.98,
                    -self.jet - 0.065 - 0.01 * np.cos(1.7 * i),
                    depth,
                    end=True,
                    bevel=0.005,
                )
                start = x + end_width
        # Низ и торец настила доходят точно до наклонных боковых плоскостей.
        front_y = -self.jet
        l, r = a + self.k[-1] * front_y, b + self.k[1] * front_y
        depth = 0.21
        z = 3.04 if mesh.lod == 2 else 2.98
        mesh.face(
            "deck",
            OAK,
            [
                (l, front_y, z),
                (a + self.k[-1] * depth, depth, z),
                (b + self.k[1] * depth, depth, z),
                (r, front_y, z),
            ],
            X,
        )
        if mesh.lod < 2:
            p.block("fascia", BOARD, a, b, 2.98, 3.04, front_y, 0)
            p.block("seal", BOARD, a, b, 2.98, 3.04, 0, 0.20)

    def gable(self, mesh, rear):
        p, a, b = self.face(mesh, rear, True)
        p.name += "Gable"
        far = mesh.lod == 2
        y = -self.jet
        x = 0 if rear else self.m * y
        peak = self.top if rear else self.z(x, y, 1)
        p.block(
            "plate",
            OAK,
            a,
            b,
            5.653 if far else 5.66,
            EAVE + 0.007 if far else EAVE,
            0.00063 if far else 0,
            None if far else 0.2,
            bevel=0.004,
        )
        # У ноги щипца нет встречной обвязки. Запил доходит до
        # наружной плоскости бока на всю глубину стропила.
        p.slopes = p.ends
        f = Frame(p, Polygon([(a, EAVE), (b, EAVE), (x, peak)]))
        inner = peak - 0.16 * np.hypot(1, self.pitch)

        def end(side, z):
            return x + ((a if side < 0 else b) - x) * (inner - z) / (peak - EAVE)

        for s, edge in ((-1, a), (1, b)):
            f.add(
                f"rafter{s}",
                Polygon([(edge, EAVE), (x, peak), (x, inner), (end(s, EAVE), EAVE)]),
                (x - edge, peak - EAVE),
            )

        def band(z, t):
            return Polygon([(end(-1, z), z), (end(1, z), z), (end(1, t), t), (end(-1, t), t)])

        h = 7.85 if self.rope else 7.735
        f.add("collar", band(h, h + 0.17))
        f.add("king", band(h + 0.17, inner).intersection(box(x - 0.08, h, x + 0.08, peak)), (0, 1))
        if not far and inner - h > 2.12:
            f.add("upper", band(h + 1.16, h + 1.29))
            f.cross("king", "upper")
        if self.rope and not rear:
            # Продух между центральной стойкой и ногой щипца над верхним ригелем.
            l, r, bottom, top = x + 0.08, x + 0.473, h + 1.29, h + 1.61
            f.beam("vent", l, r, bottom, top, mat=None)
            start = len(mesh.faces)
            pad = 0.009 if far else 0
            p.block(
                "dark",
                OAK,
                l - pad,
                r + pad,
                bottom - pad,
                top + pad,
                0.0007 if far else 0.17,
                None,
                grain=(0, 1),
                tone=0.69,
            )
            self.shadows.append(slice(start, len(mesh.faces)))
            if not far:
                p.block("lintel", OAK, l, r, top - 0.054, top, 0, 0.18, bevel=0.003)
                p.block("cheek", OAK, r - 0.046, r, bottom, top - 0.054, 0, 0.18, grain=(0, 1), bevel=0.003)
        if rear:
            f.beam("centre", -0.084, 0.084, EAVE, h, True)
            for s in (-1, 1):
                f.brace(
                    f"leg{s}",
                    box(s * 0.084, EAVE, s * 1.37, h),
                    (s * 0.084, EAVE + 0.43),
                    (s * 0.80, h),
                    0.143,
                )
        else:
            for s in (-1, 1):
                f.beam(f"jamb{s}", *sorted((s * 0.49, s * 0.655)), EAVE, h, True)
                region = band(EAVE, h).intersection(box(s * 0.655, EAVE, s * 4, h))
                f.brace(f"leg{s}", region, (s * 1.83, EAVE), (s * 0.655, h - 0.25), 0.144)
                if not far:
                    f.add(f"rail{s}", band(6.78, 6.91).intersection(region))
                    f.cross(f"leg{s}", f"rail{s}")
            f.beam("sill", -0.49, 0.49, 6.33, 6.47)
            f.beam("hatch", -0.49, 0.49, 6.47, h, mat=None)
            if self.rope:
                for s in (-1, 1):
                    if not far:
                        f.brace(
                            f"knee{s}",
                            box(0, EAVE, s * 0.49, 6.33),
                            (s * 0.423, EAVE),
                            (s * 0.066, 6.33),
                            0.10,
                        )
                door(p, "loft", -0.49, 0.49, 6.47, h, True)
            else:
                p.block(
                    "dark",
                    OAK if far else BOARD,
                    -0.49,
                    0.49,
                    6.47,
                    h,
                    0.0003 if far else 0.135,
                    None if far else 0.20,
                    tone=0.69,
                )
                if not far:
                    shutter(p, "loft", 0.49, 6.49, h - 0.02, 0.963, -1, 142)
        f.close()

    def chimney(self, mesh):
        # H110, силуэт C. Труба в верхней трети левого ската.
        y = 4.15
        x = self.m * y - 0.566
        top = self.z(x, y, -1) + 1.53
        self.chimney_top = top

        def ring(w, h, z):
            return [np.array([x + i * w, y + j * h, z]) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]

        lower = ring(0.23, 0.265, top - 2.0)
        lip = ring(0.23, 0.265, top)
        inner = ring(0.119, 0.154, top)
        throat = ring(0.119, 0.154, top - 0.72)
        for i in range(4):
            lower[i][2] = self.z(*lower[i][:2], -1)
        self.flue_start = len(mesh.faces)
        neck = ring(0.23, 0.265, top - 0.18)
        for j in range(4):
            neck[j][2] -= 0.12 * np.sin(j * 4)
        for j in range(4):
            mesh.face("flue", LIME, [lower[j - 1], lower[j], neck[j], neck[j - 1]], Z)
            mesh.face("flue", LIME, [neck[j - 1], neck[j], lip[j], lip[j - 1]], Z)
            mesh.face("rim", LIME, [lip[j - 1], lip[j], inner[j], inner[j - 1]], X)
        start = len(mesh.faces)
        for j in range(4):
            mesh.face("flueIn", LIME, [inner[j - 1], inner[j], throat[j], throat[j - 1]], Z)
        mesh.face("flueBase", LIME, throat, X)
        self.shadows.append(slice(start, len(mesh.faces)))
        self.flue_end = len(mesh.faces)

    def roof(self, mesh):
        # У обоих скатов собственная плоскость. Их высоты равны на x=m*y.
        start = -self.jet - 0.226
        peak0 = np.array([start * self.m, start])
        peak1 = self.rear(self.m, 0, 0.226)

        def world(pt, s):
            return np.r_[pt, self.z(*pt, s)]

        for s in (-1, 1):
            k = self.k[s]
            offset = s * (self.r + 0.193)
            foot0 = np.array([offset + start * k, start])
            foot1 = self.rear(k, offset, 0.226)
            vertices = [world(pt, s) for pt in (foot0, foot1, peak1, peak0)]
            u = s * unit(vertices[1] - vertices[0])
            normal = unit([s * self.pitch, -s * k * self.pitch, 1])
            v = unit(np.cross(normal, u))
            slope = Plane(mesh, f"tiles{s}", vertices[0], u, v)
            outline = Polygon(
                [(np.dot(pt - vertices[0], u), np.dot(pt - vertices[0], v)) for pt in vertices]
            )
            slope.solid("tile", TILE, outline, -0.074, 0.005)
            if mesh.lod == 2:
                continue
            for j, (p, q) in enumerate([(0, 3), (1, 2)]):
                line = vertices[q] - vertices[p]
                edge = Plane(mesh, f"verge{s}{j}", vertices[p], unit(line), normal)
                edge.block(
                    "board", BOARD, 0, np.linalg.norm(line), -0.103, 0.078, -0.043, 0.043, bevel=0.004
                )
            if mesh.lod:
                continue
            # Открытый ряд профильных носков по карнизу, остальные ряды задаёт библиотека.
            length = np.linalg.norm(vertices[1] - vertices[0])
            count = round(length / 0.186)
            for i in range(count):
                x = s * length * (i + 0.5) / count
                h = 0.007 * np.sin(i * 3.47)
                size = 0.487 * length / count
                # Видима только передняя кромка плитки, верх уходит в основание.
                points = [
                    (x - size, h + 0.073),
                    (x - size, h),
                    (x, h - 0.019),
                    (x + size, h),
                    (x + size, h + 0.073),
                ]
                face = [slope.point(a, b, -0.093) for a, b in points]
                mesh.face(f"tip{s}-{i}", TILE, face, u)
                for j in (1, 2):
                    mesh.face(
                        f"tip{s}-{i}",
                        TILE,
                        [face[j], face[j] - normal * 0.033, face[j + 1] - normal * 0.033, face[j + 1]],
                        u,
                    )
            for i in range(1, round(length / 0.74)):
                t = s * length * i / round(length / 0.74)
                slope.block(f"tail{i}", OAK, t - 0.057, t + 0.057, 0.016, 0.43, 0, 0.108, grain=(0, 1))
        if not self.rope:
            self.chimney(mesh)
        if mesh.lod == 2:
            return
        a, b = world(peak0, 1), world(peak1, 1)
        axis = unit(b - a)
        across = unit(np.cross(axis, Z))
        crown = Plane(mesh, "ridge", a, across, unit(np.cross(across, axis)))
        cap = Polygon([(-0.145, -0.079), (0.145, -0.079), (0.09, 0.109), (0, 0.148), (-0.09, 0.109)])
        n = 1 if mesh.lod else round(np.linalg.norm(b - a) / 0.36)
        step = np.linalg.norm(b - a) / n
        for i in range(n):
            crown.solid(str(i), TILE, cap, i * step, (i + 1) * step - 0.001)

    def bowls(self, p, l, r, h):
        # Точёный профиль чаши с внутренней стенкой и ободком.
        p.block("bench", BOARD, l - 0.056, r + 0.056, h - 0.085, h, -0.337, 0, bevel=0.005)
        for i, (x, scale) in enumerate(((1.19, 0.88), (1.54, 1.10), (1.96, 0.79), (2.21, 0.56))):
            profile = [
                (0.067, 0),
                (0.068, 0.023),
                (0.122, 0.061),
                (0.14, 0.11),
                (0.143, 0.126),
                (0.127, 0.126),
                (0.111, 0.073),
                (0.041, 0.032),
            ]
            if i == 0:
                profile = [
                    (0.058, 0),
                    (0.059, 0.021),
                    (0.023, 0.037),
                    (0.019, 0.125),
                    (0.097, 0.181),
                    (0.101, 0.245),
                    (0.089, 0.243),
                    (0.065, 0.19),
                    (0.03, 0.171),
                ]
            if p.lod:
                profile = [profile[0], profile[5]]
            material = BOARD if p.lod else "Oak_Fresh"
            count = 7 if p.lod else 14

            def point(j, k):
                radius, height = profile[j]
                q = k * 2 * np.pi / count
                return p.point(
                    x + radius * scale * np.cos(q), h + height * scale, -0.186 + radius * scale * np.sin(q)
                )

            for j in range(len(profile) - 1):
                for k in range(count):
                    p.mesh.face(
                        f"cup{i}",
                        material,
                        [point(j, k), point(j, k + 1), point(j + 1, k + 1), point(j + 1, k)],
                        X,
                    )
            p.mesh.face(f"cup{i}", material, [point(-1, k) for k in range(count)], X)

    def coils(self, p):
        p.block("hooks", BOARD, 0.52, 2.565, 2.075, 2.181, -0.059, 0, bevel=0.005)
        for i, (x, z) in enumerate(((0.91, 1.68), (1.51, 1.768), (2.18, 1.594))):
            p.block(f"pin{i}", OAK, x - 0.029, x + 0.029, 2.101, 2.163, -0.269, -0.056, end=True)
            rx = [0.173, 0.148, 0.196][i]

            def centre(t, spread=0):
                # Сходится к колышку, расширяется внизу под весом витков.
                return (
                    x
                    + (rx * (1 - 0.52 * np.sin(t)) + spread) * np.cos(t)
                    + 0.022 * np.sin(2 * t + i)
                    - 0.016 * (1 - np.sin(t)),
                    z + (2.20 - z + spread) * np.sin(t),
                )

            if p.lod:
                for j in range(16):
                    points = [
                        p.point(*centre(n * np.pi / 8, r), -0.154)
                        for n, r in [(j, -0.068), (j, 0.068), (j + 1, 0.068), (j + 1, -0.068)]
                    ]
                    p.mesh.face(f"coil{i}", BOARD, points, Z, tone=1.23)
                continue

            for turn, (spread, d) in enumerate([(-0.024, -0.111), (0.047, -0.141), (0.004, -0.201)]):

                def point(j, k):
                    theta = j * np.pi / 9
                    phi = k * 2 * np.pi / 5 + np.pi / 5 + 0.16 * np.sin(theta * 5 + turn)
                    cx, cz = centre(theta, spread)
                    normal = unit(np.subtract(centre(theta + 0.001, spread), centre(theta - 0.001, spread)))
                    r = 0.042 * np.cos(phi)
                    return p.point(
                        cx + normal[1] * r,
                        cz - normal[0] * r - 0.02 * (1 - np.sin(theta)) * turn,
                        d + 0.04 * np.sin(phi) + 0.008 * np.sin(3 * theta - i),
                    )

                for j in range(18):
                    for k in range(5):
                        ring = [point(j, k), point(j, k + 1), point(j + 1, k + 1), point(j + 1, k)]
                        axis = ring[3] - ring[0]
                        p.mesh.face(f"coil{i}{turn}", "Rope", ring, unit(axis))

            # Короткая перевязь поперёк трёх витков.
            def tie(j, h):
                q = j * np.pi / 3
                return p.point(
                    x + rx - 0.004 + 0.096 * np.cos(q) - 0.17 * h, z - 0.04 + h, -0.159 + 0.092 * np.sin(q)
                )

            for j in range(6):
                p.mesh.face(
                    f"tie{i}",
                    "Rope",
                    [tie(j, -0.038), tie(j + 1, -0.038), tie(j + 1, 0.038), tie(j, 0.038)],
                    Z,
                )

    def finish(self, mat, points, wear):
        x, y, z = points.transpose(2, 0, 1)
        lime = mat == LIME
        # Вся вариация побелки в Wear, без замены общего шейдера и масштаба UV.
        if self.rope:
            wear[lime, :, 3] *= 0.19
            wear[lime, :, 0] *= 0.75
            # Копоть от верхнего края продуха расходится к скату.
            rise = z - 9.43
            across = (x - 0.28 + 0.09 * rise) / (0.49 + 0.08 * np.maximum(rise, 0))
            stain = np.minimum(1, 1.36 * np.exp(-(across**2) - np.abs(rise) * 1.77))
            wear[:, :, 1] = np.where((y < 0.16) & (rise > -0.21), stain, 0)
            cord = mat == "Rope"
            wear[cord, :, 3] = 0.59
            wear[cord, :, 0] = 0.48
            wear[cord, :, 1] = 0.26
        else:
            wear[lime, :, 3] = 0.72 + wear[lime, :, 3] * 0.26
            wear[lime, :, 2] += 0.115
            wear[lime, :, 2] = np.minimum(wear[lime, :, 2], 1)
            throat = slice(self.flue_start, self.flue_end)
            wear[throat, :, 3] = 0.54
            wear[throat, :, 1] = 0.81 * np.exp(-6.8 * (self.chimney_top - z[throat]))
        for dark in self.shadows:
            wear[dark, :, 1] = 0.97

    def build(self, folder):
        label = self.row["asset"]
        np.save(folder / (label + ".npy"), self.xy)
        for lod in range(3):
            mesh = Mesh(lod, self.row["id"] + str(self.row["seed"]))
            mesh.omit_hidden = True
            self.shadows = []
            mesh.part = "Shop"
            self.shop(mesh)
            mesh.part = "Upper"
            self.rooms(mesh)
            self.jetty(mesh)
            mesh.part = "Yard"
            self.yard(mesh)
            for s in (-1, 1):
                mesh.part = "West" if s == 1 else "East"
                self.side(mesh, s)
            if lod < 2:
                self.corners(mesh)
            mesh.part = "Gable"
            for rear in (False, True):
                self.gable(mesh, rear)
            mesh.part = "Roof"
            self.roof(mesh)
            mesh.save(folder / f"{label}{lod}.npz", self.finish)


if __name__ == "__main__":
    plans = json.loads((HERE.parents[2] / "docs/history/maps/grundriss-west.json").read_text())["buildings"]
    for row in json.loads((HERE / "plots.json").read_text()):
        record = next(x for x in plans if x["id"] == row["id"])
        assert record["years"] == row["years"]
        Plot(row, record["outline"]).build(Path(sys.argv[1]))
