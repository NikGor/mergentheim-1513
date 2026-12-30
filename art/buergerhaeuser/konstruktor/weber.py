"""Одна проба, без адреса. Оси перемещаются, сечения и фурнитура не масштабируются."""

from pathlib import Path
import sys
import numpy as np
from frame import Frame, Mesh, Plane, Polygon, box, OAK, BOARD, TILE, STONE, X, Y, Z, unit
from joinery import door, shelf, stud, window

DEPTH = 3.18
JET = 0.235
PITCH = 1.48
EAVE = 5.86


def base(wall, a, b, h):
    wall.block(
        "base" + str(a),
        STONE if wall.lod < 2 else OAK,
        a,
        b,
        -1.55,
        h,
        -0.025 if wall.lod < 2 else 0,
        0.222 if wall.lod < 2 else None,
    )


def flank(mesh, r, low, high, start):
    for s in (-1, 1):
        p = Plane(mesh, mesh.part + str(s), (s * r, 0, 0), s * Y)
        a, b = sorted((s * (start + (0.2 if mesh.lod < 2 else 0)), s * DEPTH))
        if low < 1:
            base(p, a, b, low)
        f = Frame(p, box(a, low, b, high))
        f.beam("plate", a, b, low, low + 0.18)
        f.beam("cap", a, b, high - 0.20, high)
        f.beam("post", a, a + 0.19, low + 0.18, high - 0.2, True)
        f.beam("post2", b - 0.19, b, low + 0.18, high - 0.2, True)
        f.beam("rail", a + 0.19, b - 0.19, low + 1.05, low + 1.19)
        f.close()


def ground(mesh, r):
    mesh.part = "Ground"
    p = Plane(mesh, "front")
    a, b = 0.405 * r, 0.405 * r + 1.23
    left, right = -0.67 * r, -0.67 * r + 1.76
    base(p, -r, a, 0.32)
    base(p, a, b, 0.155)
    base(p, b, r, 0.32)
    f = Frame(p, box(-r, 0.155, r, 2.77))
    for i, (l, h) in enumerate([(-r, a), (b, r)]):
        f.beam(f"stone{i}", l, h, 0.155, 0.32, mat=None)
        f.beam(f"foot{i}", l, h, 0.32, 0.5)
    f.beam("head", -r, r, 2.57, 2.77)
    for i, (l, h) in enumerate(
        [
            (-r, -r + 0.2),
            (left - 0.18, left),
            (right, right + 0.18),
            (a - 0.2, a),
            (b, b + 0.2),
            (r - 0.2, r),
        ]
    ):
        f.beam(f"post{i}", l, h, 0.5, 2.57, True)
        if not mesh.lod:
            for z in (0.418, 2.655):
                stud(p, f"peg{i}{z}", (l + h) / 2, z)
    f.brace("left", box(-r + 0.2, 0.5, left - 0.18, 2.57), (left - 0.39, 0.5), (-r + 0.2, 2.20))
    f.brace("right", box(right + 0.18, 0.5, a - 0.2, 2.57), (right + 0.48, 0.5), (a - 0.2, 2.24), 0.162)
    f.beam("rail", b + 0.2, r - 0.2, 1.32, 1.46)
    f.beam("sill", left, right, 1, 1.15)
    f.beam("lintel", left, right, 2.33, 2.48)
    f.beam("lights", left, right, 1.15, 2.33, mat=None)
    f.beam("door", a, b, 0.155, 2.32, mat=None)
    f.beam("overdoor", a, b, 2.32, 2.57)
    f.close()
    if mesh.lod == 2:
        # В глубине Т-стыков узкие тыльные кромки, только в пределах стоек.
        for i, x in enumerate((-r + 0.2, left, right, a, b, r - 0.2)):
            p.block(f"lip{i}", OAK, x - 0.012, x + 0.012, 0.49, 2.58, 0.009, None, grain=(0, 1))
    window(p, "loom", left, right, 1.15, 2.33, (161, 129))
    shelf(p, left, right)
    if not mesh.lod:
        for i, (x, z) in enumerate(
            [
                (-r + 0.124, 2.18),
                (left - 0.39, 0.411),
                (right + 0.48, 0.411),
                (a - 0.109, 2.215),
                (a - 0.104, 2.448),
                (b + 0.094, 2.448),
            ]
        ):
            stud(p, f"joint{i}", x, z, 0.018, -0.013)
    door(p, "entry", a, b, 0.155, 2.32)
    if mesh.lod < 2:
        p.block("step", STONE, a - 0.12, b + 0.12, -0.11, 0.083, -0.53, -0.213, bevel=0.014)
        p.block("threshold", STONE, a, b, -0.11, 0.155, -0.213, -0.025, bevel=0.009)
    flank(mesh, r, 0.32, 2.77, 0)


def upper(mesh, r):
    mesh.part = "Upper"
    p = Plane(mesh, "jetty")
    if mesh.lod < 2:
        x = -r
        for i, b in enumerate(np.linspace(-r, r - 0.2, 11)):
            if i:
                p.block(f"seal{i}", BOARD, x, b, 2.77, 2.98, 0, 0.2)
            # Срезы чуть различаются по выпуску и размеру снятой фаски.
            p.block(
                f"end{i}",
                OAK,
                b,
                b + 0.2,
                2.77,
                2.98,
                -0.31 - 0.011 * np.sin(i * 7.9),
                DEPTH,
                end=True,
                bevel=0.005 + 0.002 * np.cos(i * 1.41),
                tone=0.96 + 0.20 * np.cos(i * 1.67),
            )
            x = b + 0.2
        p.block("deck", BOARD, -r, r, 2.98, 3.04, -JET, DEPTH)
    else:
        p.block("frieze", OAK, -r, r, 2.77, 3.04, 0, None)
        z = 3.04
        mesh.face("deck", OAK, [(-r, DEPTH, z), (r, DEPTH, z), (r, -JET, z), (-r, -JET, z)], X)
        for s in (-1, 1):
            Plane(mesh, f"end{s}", (s * r, 0, 0), s * Y).block(
                "beam", OAK, *sorted((-s * JET, s * DEPTH)), 2.77, 3.04, 0, None
            )
    p = Plane(mesh, "upper", (0, -JET, 0))
    f = Frame(p, box(-r, 3.04, r, 5.66))
    f.beam("foot", -r, r, 3.04, 3.22)
    f.beam("cap", -r, r, 5.46, 5.66)
    aa, bb = -0.63 * r, -0.63 * r + 1.51
    cc, dd = 0.34 * r, 0.34 * r + 1.02
    for i, (l, h) in enumerate(
        [(-r, -r + 0.2), (aa - 0.16, aa), (bb, bb + 0.16), (cc - 0.16, cc), (dd, dd + 0.16), (r - 0.2, r)]
    ):
        f.beam(f"post{i}", l, h, 3.22, 5.46, True)
        if not mesh.lod:
            stud(p, f"peg{i}", (l + h) / 2, 3.125)
    for i, (l, h) in enumerate([(aa, bb), (cc, dd)]):
        f.beam(f"sill{i}", l, h, 3.94, 4.09)
        f.beam(f"head{i}", l, h, 5.13, 5.27)
        f.beam(f"room{i}", l, h, 4.09, 5.13, mat=None)
    f.brace("legL", box(-r + 0.2, 3.22, aa - 0.16, 5.46), (aa - 0.39, 3.22), (-r + 0.2, 5.13))
    f.brace("legR", box(dd + 0.16, 3.22, r - 0.2, 5.46), (dd + 0.39, 3.22), (r - 0.2, 5.13))
    f.beam("mid", bb + 0.16, cc - 0.16, 3.94, 4.09)
    f.close()
    window(p, "roomL", aa, bb, 4.09, 5.13, (144, 166), glazed=False)
    window(p, "roomR", cc, dd, 4.09, 5.13, (33, 156), 1, glazed=False)
    flank(mesh, r, 3.04, 5.66, -JET)
    if mesh.lod == 2:
        for s in (-1, 1):
            side = Plane(mesh, f"lip{s}", (s * r, 0, 0), s * Y)
            for i, z in enumerate([2.77, 3.04]):
                side.block(
                    f"seal{i}", OAK, *sorted((s * 0.005, s * DEPTH)), z - 0.018, z + 0.018, 0.006, None
                )


def roof(mesh, r):
    rise = PITCH * r
    top = EAVE + rise
    for s in (-1, 1):
        up = unit(-s * X + PITCH * Z)
        length = np.hypot(r, rise)
        slope = Plane(mesh, f"slope{s}", (s * r, 0, EAVE), s * Y, up)
        a, b = sorted((s * (-JET - 0.245), s * DEPTH))
        slope.block("under", TILE, a, b, -0.415, length + 0.022, -0.075, 0.006)
        if mesh.lod == 2:
            continue
        edge = sorted((s * (-JET - 0.255), s * (-JET - 0.172)))
        slope.block("barge", BOARD, *edge, -0.39, length, -0.03, 0.115, grain=(0, 1), bevel=0.004)
        if mesh.lod:
            continue
        # Носки у фронтона и капели, смещённые стыки, прикрытое основание.
        for j in range(round((length + 0.415) / 0.17)):
            z = -0.415 + j * 0.17
            n = 20 if j < 2 else 1
            for i in range(n):
                y = -JET - 0.245 + i * 0.183
                t = sorted((s * y, s * (y + 0.181)))
                lip = -0.103 - 0.006 * np.sin(3 * j + 11 * i)
                slope.block(
                    f"lip{j}-{i}", TILE, *t, z - 0.008 * np.sin(5 * i + 2 * j), z + 0.162, lip, -0.074
                )
        for i in range(5):
            y = 0.2 + i * 0.69
            slope.block(f"tail{i}", OAK, *sorted((s * y, s * (y + 0.12))), -0.38, 0, 0, 0.115, grain=(0, 1))
    if mesh.lod < 2:
        crown = Plane(mesh, "ridge", (0, 0, top))
        for i in range(11 if not mesh.lod else 1):
            y = -JET - 0.28 + i * 0.34
            crown.solid(
                str(i),
                TILE,
                Polygon([(-0.145, -0.079), (0.145, -0.079), (0.094, 0.094), (0, 0.145), (-0.094, 0.094)]),
                y,
                y + 0.339 if not mesh.lod else DEPTH,
            )


def gable(mesh, r):
    mesh.part = "Gable"
    p = Plane(mesh, "gable", (0, -JET, 0))
    p.block("tie", OAK, -r, r, 5.66, EAVE, 0, 0.2 if mesh.lod < 2 else None, bevel=0.004)
    for s in (-1, 1):
        side = Plane(mesh, f"eave{s}", (s * r, 0, 0), s * Y)
        start = -JET + (0.2 if mesh.lod < 2 else 0)
        side.block(
            "eave", OAK, *sorted((s * start, s * DEPTH)), 5.66, EAVE, 0, 0.2 if mesh.lod < 2 else None
        )
        if mesh.lod < 2:
            # Примыкание ветровой доски к углу, срез по низу ската.
            p.solid(
                f"heel{s}",
                BOARD,
                Polygon(
                    [(s * r, EAVE), (s * (r + 0.18), EAVE - 0.18 * PITCH), (s * r, EAVE - 0.18 * PITCH)]
                ),
                -0.19,
                0,
            )
    top = EAVE + r * PITCH
    delta = 0.163 * np.hypot(1, PITCH)
    f = Frame(p, Polygon([(-r, EAVE), (r, EAVE), (0, top)]))
    inner = top - delta
    span = (inner - EAVE) / PITCH
    for s in (-1, 1):
        f.add(f"rafter{s}", Polygon([(s * r, EAVE), (0, top), (0, inner), (s * span, EAVE)]), (-s, PITCH))

    def half(z):
        return (inner - z) / PITCH

    def collar(name, z, h):
        f.add(name, Polygon([(-half(z), z), (half(z), z), (half(z + h), z + h), (-half(z + h), z + h)]))

    collar("collar", 7.94, 0.18)
    for s in (-1, 1):
        f.beam(f"jamb{s}", *sorted((s * 0.56, s * 0.735)), EAVE, 7.94, True)
        cell = Polygon([(s * 0.735, EAVE), (s * span, EAVE), (s * half(7.94), 7.94), (s * 0.735, 7.94)])
        f.brace(f"leg{s}", cell, (s * 1.95, EAVE), (s * 0.735, 7.57), 0.142)
    f.beam("threshold", -0.56, 0.56, 6.32, 6.47)
    f.beam("loft", -0.56, 0.56, 6.47, 7.78, mat=None)
    f.beam("head", -0.56, 0.56, 7.78, 7.94)
    f.add(
        "king",
        Polygon(
            [
                (-0.082, 8.12),
                (0.082, 8.12),
                (0.082, inner - 0.082 * PITCH),
                (0, inner),
                (-0.082, inner - 0.082 * PITCH),
            ]
        ),
        (0, 1),
    )
    if mesh.lod < 2:
        for s in (-1, 1):
            # Ригели заканчиваются у ската и подрезаются с обеих сторон раскоса.
            for j, (z, x) in enumerate(((6.84, 0.735), (9.35, 0.082))):
                name = f"rail{s}{j}"
                f.add(
                    name,
                    Polygon(
                        [(s * x, z), (s * half(z), z), (s * half(z + 0.132), z + 0.132), (s * x, z + 0.132)]
                    ),
                )
                if j == 0:
                    f.cross(f"leg{s}", name)
    f.close()
    door(p, "loft", -0.56, 0.56, 6.47, 7.78, True)
    roof(mesh, r)


def main(folder, names):
    for name in names:
        width = 7.4 * {"Weber": 1, "Narrow": 0.91, "Wide": 1.09}[name]
        np.save(folder / (name + ".npy"), [width, DEPTH])
        for lod in range(3):
            mesh = Mesh(lod, "weber")
            for part in (ground, upper, gable):
                part(mesh, width / 2)
            mesh.save(folder / f"{name}{lod}.npz")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
