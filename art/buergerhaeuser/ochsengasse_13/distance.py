"""Дальняя оболочка по чертежу версии III, без редукции швов и фоновых стен."""

from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "konstruktor"))
from joinery import shutter
from frame import Frame, Mesh, Plane, Polygon, box, OAK, BOARD, TILE, STONE, X, Y, Z

R, D, PITCH, HIP, TOP = 3.78, 12.95, 1.735, 11.46, 12.33
EAVE = TOP - R * PITCH
BACK = TOP - 1.53 * (D - HIP)
# Оси и высоты по art/ochsengasse_13/house.py и v3/wood.py, v3/structure.py.


def front(mesh, rear):
    s = -1 if rear else 1
    p = Plane(mesh, "yard" if rear else "street", (0, D if rear else 0, 0), s * X)
    far = mesh.lod == 2
    p.block("base", OAK if far else STONE, -R, R, -1.56, 0.156, 0, None if far else 0.2)
    if far and rear:
        f = Frame(p, box(-R, 0.156, R, EAVE))
        f.beam("gate", 1, 2.31, 0.156, 2.59, True)
        f.beam("light", -2.35, -1.16, 1.1, 2.59, True)
        f.beam("sill", -R, 1, 0.95, 1.1)
        f.beam("beam", -R, R, 2.59, 3.1655)
        f.beam("rail", -R, R, 3.968, 4.09)
        f.beam("stool", -0.09, 0.09, 3.1655, 3.968, True)
        f.beam("cap", -R, R, 5.311, EAVE)
        for i, x in enumerate((-1.76, 1.92)):
            f.beam(f"light{i}", x - 0.61, x + 0.61, 4.09, 5.311, True)
        f.close()
        gable(mesh, rear)
        return
    a, b = (1.0, 2.31) if rear else (0.81, 2.43)
    c, e = (-2.35, -1.16) if rear else (-2.94, -0.84)
    joint = 2.59 if far else 2.7765
    f = Frame(p, box(-R, 0.156, R, joint))
    for i, (l, h) in enumerate([(-R, a), (b, R)]):
        f.beam("base" + str(i), l, h, 0.156, 0.46, mat=OAK if far else STONE)
    if not far:
        f.beam("head", -R, R, 2.59, joint)
    f.beam("gate", a, b, 0.156, 2.59 if far else 2.365, True, BOARD if not far else OAK)
    if not far:
        f.beam("lintel", a, b, 2.365, 2.59)
    for i, (l, h) in enumerate(
        [
            (-R, -3.58),
            (c - 0.14, c),
            (e, e + 0.14),
            (-0.05, 0.16),
            (a - 0.166, a),
            (b, b + 0.166),
            (3.58, R),
        ]
    ):
        if far and i in (4, 5):
            continue
        f.beam(f"post{i}", l, h, 0.46, 2.59, True)
    if not far:
        f.beam("sill", c, e, 0.95, 1.10)
    f.beam("light", c, e, 0.95 if far else 1.10, 2.59 if far else 2.36, True, "Dark" if not far else OAK)
    if not far:
        f.beam("hatch", c, e, 2.36, 2.59)
    cells = [(-3.58, c - 0.14), (e + 0.14, -0.05), (0.16, a - 0.166), (b + 0.166, 3.58)]
    if far:
        cells = [(-3.58, c - 0.14), (e + 0.14, -0.05), (0.16, a), (b, 3.58)]
    for i, (l, h) in enumerate(cells):
        if far and i != 3:
            continue
        f.beam(f"rail{i}", l, h, 1.28, 1.39)
        if i == 3 or not far:
            left = i in (0, 2)
            x = l if left else h
            step = min(0.55, (h - l) * 0.68) * (1 if left else -1)
            f.brace(f"low{i}", box(l, 0.46, h, 1.28), (x, 1.105), (x + step, 0.46), 0.116)
            f.brace(f"high{i}", box(l, 1.39, h, 2.59), (x, 1.65), (x + step, 2.59), 0.116)
    f.close()
    if not far and not rear:
        p.block("counter", BOARD, -3.15, -0.63, 1.055, 1.126, -0.72, 0)
        canopy = Plane(mesh, "canopy", (0, -0.04, 2.365), X, [0, -np.cos(0.31), -np.sin(0.31)])
        canopy.block("canopy", BOARD, -2.98, -0.8, -0.062, 1.28, -0.022, 0.022)
    p.name += "/upper"
    f = Frame(p, box(-R, joint, R, 5.501))
    f.beam("beam", -R, R, joint, 3.1655)
    f.beam("head", -R, R, 5.311, 5.501)
    for i, (l, h) in enumerate([(-R, -3.58), (-0.047, 0.157), (3.58, R)]):
        f.beam(f"post{i}", l, h, 3.1655, 5.311, True)
    for i, (l, h) in enumerate([(-3.58, -0.047), (0.157, 3.58)]):
        mid = (l + h) / 2
        half = 0.61 if rear else (0.805 if not i else 0.713)
        f.beam(f"rail{i}", l, h, 3.968, 4.09)
        f.beam(f"window{i}", mid - half, mid + half, 4.09, 5.311, True, OAK if far else "Dark")
        for j, (x, sign) in enumerate([(l, 1), (h, -1)]):
            if far and (rear or i == j):
                continue
            f.brace(f"leg{i}{j}", box(l, 3.1655, h, 3.968), (x, 3.81), (x + 0.502 * sign, 3.1655), 0.146)
            cell = box(l, 4.09, mid - half, 5.311) if j == 0 else box(mid + half, 4.09, h, 5.311)
            f.brace(f"arm{i}{j}", cell, (x, 4.282), (x + 0.575 * sign, 5.311), 0.141)
        if not far:
            angles = ((0, 0), (148, 169)) if rear else ((174, 151), (0.35, 170))
            for j, x in enumerate([mid - half, mid + half]):
                shutter(p, f"leaf{i}{j}", x, 4.115, 5.06, half - 0.006, 1 - 2 * j, angles[i][j])
            p.block(f"sill{i}", BOARD, mid - half - 0.05, mid + half + 0.05, 4.04, 4.114, -0.14, 0)
            p.block(f"cross{i}", BOARD, mid - 0.023, mid + 0.023, 4.114, 5.08, -0.021, 0, grain=(0, 1))
            p.block(f"bar{i}", BOARD, mid - half, mid + half, 4.73, 4.77, -0.022, 0)
            p.block(f"brow{i}", OAK, mid - half, mid + half, 5.08, 5.16, -0.036, 0)
    f.close()
    # Непрерывная затяжка закрывает уступ щипца снизу.
    p.block("tie", OAK, -R, R, 5.501, EAVE, 0 if rear else -0.186, 0.2 if not far else None)
    if far and not rear:
        mesh.face("under", OAK, [(-R, 0, 5.501), (R, 0, 5.501), (R, -0.186, 5.501), (-R, -0.186, 5.501)], X)
        for x in (-R, R):
            mesh.face(
                "flank",
                OAK,
                [(x, -0.186, 5.501), (x, 0, 5.501), (x, 0, EAVE), (x, -0.186, EAVE)][:: 1 if x > 0 else -1],
                Y,
            )
    if not far and not rear:
        for i, x in enumerate(np.linspace(-3.68, 3.68, 11)):
            p.block(f"end{i}", OAK, x - 0.085, x + 0.085, 2.78, 2.978, -0.15, 0, end=True)
    gable(mesh, rear)


def gable(mesh, rear):
    far = mesh.lod == 2
    p = Plane(mesh, "south" if rear else "north", (0, D if rear else -0.186, 0), -X if rear else X)
    tri = Polygon([(-R, EAVE), (R, EAVE), (0, TOP)])
    f = Frame(p, tri.intersection(box(-R, EAVE, R, BACK if rear else TOP)))
    apex = TOP - 0.16 * np.hypot(1, PITCH)

    def x(z):
        return (apex - z) / PITCH

    def band(lo, hi):
        return Polygon([(-x(lo), lo), (x(lo), lo), (x(hi), hi), (-x(hi), hi)])

    for s in (-1, 1):
        f.add(f"rafter{s}", Polygon([(s * R, EAVE), (0, TOP), (0, apex), (s * x(EAVE), EAVE)]), (-s, PITCH))
    f.add("collar", band(8.096, 8.288))
    if rear and far:
        for s in (-1, 1):
            f.brace(
                f"arm{s}", box(s * 0.07, EAVE, s * 1.1, 8.096), (s * 0.07, 7.035), (s * 0.64, 8.096), 0.13
            )
        f.beam("centre", -0.07, 0.07, EAVE, 8.096, True)
        f.beam("post", -0.07, 0.07, 8.288, BACK, True)
        f.close()
        return
    f.beam("centre", -0.07, 0.07, EAVE, 8.096, True)
    for s in (-1, 1):

        def span(a, b):
            return sorted((s * a, s * b))

        f.beam(f"window{s}", *span(0.82, 1.66), 6.81, 8.096, True, OAK if far else BOARD)
        f.add(
            f"rail{s}",
            band(6.68, 6.81)
            .intersection(box(*[min(0, s * R), 6, max(0, s * R), 7]))
            .difference(box(-0.07, 6, 0.07, 7)),
        )
        if not far or not rear:
            cell = box(*[min(span(0.07, 2)), EAVE, max(span(0.07, 2)), 6.68])
            f.brace(f"leg{s}", cell, (s * 0.07, 6.51), (s * 0.52, EAVE), 0.13)
            f.brace(
                f"arm{s}", box(s * 0.07, 6.81, s * 0.82, 8.096), (s * 0.07, 7.035), (s * 0.64, 8.096), 0.13
            )
        if not far:
            f.beam(f"post{s}", *span(1.94, 2.086), EAVE, 6.68, True)
            f.add(
                f"upper{s}", box(s * 1.94, 6.81, s * 2.086, 8.096).intersection(band(6.81, 8.096)), (0, 1)
            )
            f.brace(
                f"toe{s}", box(s * 2.086, EAVE, s * 3.48, 6.68), (s * 2.086, 6.49), (s * 3.12, EAVE), 0.134
            )
    if rear:
        f.beam("post", -0.07, 0.07, 8.288, BACK, True)
    else:
        f.beam("post", -0.07, 0.07, 8.288, 9.26, True)
        f.add("rail", band(9.26, 9.397))
        f.beam("peak", -0.43, 0.43, 9.397, 10.36, True, OAK if far else "Dark")
        if not far:
            p.block("cross", BOARD, -0.022, 0.022, 9.397, 10.36, -0.045, 0, grain=(0, 1))
            p.block("bar", BOARD, -0.43, 0.43, 10.014, 10.05, -0.046, 0)
            for s in (-1, 1):
                shutter(p, f"garret{s}", s * 0.43, 9.407, 10.34, 0.426, -s, 167)
        f.add("lintel", band(10.36, 10.49))
        f.add(
            "king",
            Polygon(
                [
                    (-0.06, 10.49),
                    (0.06, 10.49),
                    (0.06, apex - 0.06 * PITCH),
                    (0, apex),
                    (-0.06, apex - 0.06 * PITCH),
                ]
            ),
            (0, 1),
        )
    f.close()


def side(mesh, s):
    far = mesh.lod == 2
    p = Plane(mesh, f"side{s}", (s * R, 0, 0), s * Y)
    margin = 0 if far else 0.2
    a, b = sorted([s * margin, s * (D - margin)])
    p.block("base", OAK if far else STONE, a, b, -1.56, 0.46, 0, None if far else 0.2)
    f = Frame(p, box(a, 0.46, b, EAVE))
    if far:
        f.beam("beam", a, b, 2.59, 3.1655)
        f.beam("cap", a, b, 5.311, EAVE)
        # Дальняя сетка объединяет простенки до ширины не более 3,45 м.
        for i, x in enumerate((3.2, 6.53, 9.79)):
            f.beam(f"post{i}", s * x - 0.09, s * x + 0.09, 3.1655, 5.311, True)
            if s == 1:
                f.beam(f"lower{i}", x - 0.09, x + 0.09, 0.46, 2.59, True)
        if s < 0:
            f.beam("gate", -8.25, -4.88, 0.46, 2.59, True)
            f.beam("left", -10.7, -10.51, 0.46, 2.59, True)
            f.beam("right", -2.47, -2.28, 0.46, 2.59, True)
        f.close()
        return
    f.beam("beam", a, b, 2.59, 3.1655)
    f.beam("cap", a, b, 5.311, EAVE)
    axes = sorted([s * 4.78, s * 8.35])
    for i, (l, h) in enumerate([(a, axes[0] - 0.1), (axes[0] + 0.1, axes[1] - 0.1), (axes[1] + 0.1, b)]):
        if i:
            for j, (lo, hi) in enumerate([(0.46, 2.59), (3.1655, 5.311)]):
                f.beam(f"post{i}{j}", l - 0.2, l, lo, hi, True)
        for j, (lo, z, hi) in enumerate([(0.46, 1.49, 2.59), (3.1655, 4.105, 5.311)]):
            if s == -1 and i == 1 and not j:
                f.beam("gate", l, h, lo, hi, True, OAK if far else BOARD)
                continue
            f.beam(f"rail{i}{j}", l, h, z - 0.06, z + 0.06)
            for k, (bottom, top) in enumerate([(lo, z - 0.06), (z + 0.06, hi)]):
                mid = (l + h) / 2
                f.beam(f"mid{i}{j}{k}", mid - 0.06, mid + 0.06, bottom, top, True)
                for t, (x, sgn) in enumerate([(l, 1), (h, -1)]):
                    f.brace(
                        f"brace{i}{j}{k}{t}",
                        box(l, bottom, h, top),
                        (x, top - 0.2 if not k else bottom + 0.2),
                        (x + 0.61 * sgn, bottom if not k else top),
                        0.135,
                    )
    f.close()


def roof(mesh):
    # Полувальма обрезает оба ската одной и той же прямой.
    last = D + 0.26
    hip = (last - HIP) * 1.53 / PITCH
    for s in (-1, 1):

        def point(x, y):
            return np.array([s * x, y, TOP - abs(x) * PITCH])

        ring = [point(0, -0.47), point(4.08, -0.47), point(4.08, last), point(hip, last), point(0, HIP)][
            ::s
        ]
        skin = ring if mesh.lod == 2 else [v + 0.084 * Z for v in ring]
        mesh.face(f"tile{s}", TILE, skin, s * Y)
        if mesh.lod == 2:
            continue
        mesh.face(f"under{s}", OAK, ring[::-1], Y)
        for i in range(len(ring) - 1):
            mesh.face(f"edge{s}{i}", TILE, [ring[i], ring[i + 1], skin[i + 1], skin[i]], s * Y)
    ring = [point(0, HIP), point(hip, last), point(-hip, last)]
    if mesh.lod == 2:
        mesh.face("hip", TILE, ring, -X)
        return
    mesh.face("hip", TILE, [v + 0.084 * Z for v in ring], -X)
    mesh.face("under", OAK, ring[::-1], X)
    mesh.face("edge", TILE, [ring[1], ring[2], ring[2] + 0.084 * Z, ring[1] + 0.084 * Z], X)


def main(folder):
    for lod in (1, 2):
        mesh = Mesh(lod, "Ochsengasse13")
        mesh.omit_hidden = True
        for rear in (False, True):
            front(mesh, rear)
            side(mesh, 1 if rear else -1)
        roof(mesh)
        mesh.save(folder / f"Body{lod}.npz")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
