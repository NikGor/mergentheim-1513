"""Проба над Wette. X от столба над водой, Z вверх, метры."""

from pathlib import Path
from random import Random
from bank import FEET
import json, sys
from math import sin, cos, pi, tau, atan2, radians
import numpy as np
from shapely.geometry import Polygon, Point, LineString

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "art/buergerhaeuser/konstruktor"), str(ROOT / "art/strassen")]
from frame import Mesh, X, Y, Z, unit, OAK, BOARD, IRON
from water import WETTE, WETTE_H, WETTE_IN, WETTE_OUT, WEST

HEMP = "Rope"
POST = (-17.05, 149.15)
AXIS = np.array([3.43, -0.201, 3.54])
PIVOT = AXIS + X * 0.152
HUB = PIVOT - np.array([0, 0, 0.457])
CENTER = HUB * [1, 1, 0]
BOTTOM, TOP = 1.056, 2.025


def shore():
    # Следы укладываются по точкам COL_wette. Кромка уходит в грунт.
    if not lod:
        for i, patch in enumerate(site["mud"]):
            mesh.part = f"BankDirt{i}"
            center, *ring = np.array(patch)
            for j, right in enumerate(ring):
                mesh.face(
                    mesh.part,
                    "Earth",
                    [center + Z * (0.017 + i * 0.002), ring[j - 1] - Z * 0.003, right - Z * 0.003],
                    X,
                )
    rng = Random(513)
    for i, (x, y, z, h) in enumerate(site["tufts"]):
        if lod and i % 2:
            continue
        root = np.array([x, y, z - 0.063])
        for j in range(2 if lod else 3):
            a = i + j * 2.091 + rng.uniform(-0.27, 0.27)
            l = h * rng.uniform(0.8, 1.08)
            side = radial(a) * l * rng.uniform(0.24, 0.43)
            tip = root + l * Z + radial(a + 1.57) * l * rng.uniform(-0.23, 0.23)
            mesh.part = "BankLeaf" + str((7, 12, 13)[j])
            mesh.face(mesh.part, "Foliage", [root - side, root + side, tip + side, tip - side], Z)
        if not lod and h > 0.58:
            tip = root + h * (Z * 1.12 + radial(i) * 0.15)
            cord(f"BankReed{i}", [root, tip], 0.006, 3, "Grass")
            cord(f"BankHead{i}", [tip - Z * 0.085, tip + Z * 0.046], 0.013, 3, BOARD)


def atlas(path):
    data = dict(np.load(path))
    # Ячейки травы общей карты MAT_Foliage, начало V снизу.
    for cell, foot in [(7, 234), (12, 233), (13, 233)]:
        pick = data["part"] == f"BankLeaf{cell}"
        if pick.any():
            u = (cell % 4 * 256 + 9) / 1024
            v = 1 - (cell // 4 * 256 + foot + 0.75) / 1024
            quad = np.array(
                [
                    [u, v],
                    [u + 238 / 1024, v],
                    [u + 238 / 1024, v + (foot - 9) / 1024],
                    [u, v + (foot - 9) / 1024],
                ]
            )
            data["Metres"][pick] = np.tile(quad[[[0, 1, 2], [0, 2, 3]]], (pick.sum() // 2, 1, 1))
    boundary = np.char.startswith(data["part"], "Bank")
    assert np.linalg.norm(data["xyz"][boundary, :, :2], axis=2).max() < 4
    np.savez(path, **data)


def link(a, b, mat, tone=None, caps=False):
    if caps:
        g = unit(b[0] - a[0])
        mesh.face(mesh.part, mat, a[::-1], g, tone=tone)
        mesh.face(mesh.part, mat, b, g, tone=tone)
    for i in range(len(a)):
        mesh.face(mesh.part, mat, [a[i - 1], a[i], b[i], b[i - 1]], unit(b[i] - a[i]), tone=tone)


def timber(name, a, b, w, h=None, mat=OAK, c=0.01):
    mesh.part = name
    a, b = np.array(a), np.array(b)
    g = unit(b - a)
    u = unit(np.cross(Z if abs(g[2]) < 0.95 else Y, g))
    v = np.cross(g, u)
    x, y = w / 2, (h or w) / 2
    if c and not lod:
        shape = [
            (-x + c, -y),
            (x - c, -y),
            (x, -y + c),
            (x, y - c),
            (x - c, y),
            (-x + c, y),
            (-x, y - c),
            (-x, -y + c),
        ]
    else:
        shape = [(-x, -y), (x, -y), (x, y), (-x, y)]
    rings = [[p + i * u + j * v for i, j in shape] for p in (a, b)]
    link(*rings, mat, caps=True)


def cord(name, path, r, n=5, mat=HEMP, cap=False):
    mesh.part = name
    path = np.array(path)
    segments = unit(np.diff(path, axis=0))
    u = unit(np.cross(segments[0], Y if abs(segments[0, 1]) < 0.9 else X))
    rings = []
    for j, p in enumerate(path):
        g = unit(segments[max(0, j - 1)] + segments[min(j, len(segments) - 1)])
        v = unit(np.cross(g, u))
        u = np.cross(v, g)
        rings.append([p + r * (u * cos(i * tau / n) + v * sin(i * tau / n)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        link(a, b, mat, caps=cap)


def frame():
    timber("Post", (0, 0, -0.92), (0, 0, 4.27), 0.328, 0.322, c=0.017)
    timber("Arm", (-0.34, 0, 3.956), (3.778, 0, 3.956), 0.265, 0.28, c=0.014)
    timber("Knee", (0.098, 0, 2.568), (1.575, 0, 3.877), 0.178, 0.189, c=0.012)
    for i, (x, y) in enumerate(FEET):
        timber(
            f"Shoe{i}",
            (x, y, site["feet"][i] - site["h"] - 0.129),
            (0.138 * np.sign(x), 0.135 * np.sign(y), 1.207),
            0.186,
            0.202,
        )
    if lod == 2:
        cord("Return", [(-0.01, -0.15, 1.42), AXIS], 0.023, 3, OAK)
        timber("Block", (3.43, -0.137, 3.43), (3.43, -0.137, 3.85), 0.326, 0.242)
        return
    shore()
    timber("Cleat", (-0.064, -0.225, 1.21), (0.059, -0.225, 1.691), 0.062, 0.07, c=0.006)
    timber("Stem", (0, -0.14, 1.451), (0, -0.241, 1.451), 0.074, 0.095, c=0.006)
    for s in [-1, 1]:
        y = AXIS[1] + s * 0.085
        timber("Cheek" + str(s), (3.43, y, 3.481), (3.43, y, 4.051), 0.103, 0.043, OAK, 0.007)
    timber("Packing", (3.43, -0.211, 3.924), (3.43, -0.122, 3.924), 0.208, 0.216, OAK, 0.007)
    if lod:
        cord("Wheel", [AXIS - 0.061 * Y, AXIS + 0.061 * Y], 0.139, 7, BOARD, True)
    else:
        mesh.part = "Wheel"
        # Щёки шкива чуть выше середины каната. Канат касается дна ручья.
        profile = [
            (-0.061, 0.157),
            (-0.029, 0.157),
            (-0.015, 0.131),
            (0.015, 0.131),
            (0.029, 0.157),
            (0.061, 0.157),
        ]
        rings = [
            [AXIS + y * Y + r * (X * cos(t) - Z * sin(t)) for t in np.arange(16) * tau / 16]
            for y, r in profile
        ]
        for left, right in zip(rings, rings[1:]):
            link(left, right, BOARD)
        mesh.face(mesh.part, BOARD, rings[0][::-1], Y)
        mesh.face(mesh.part, BOARD, rings[-1], Y)
    cord("Axle", [AXIS - 0.126 * Y, AXIS + 0.126 * Y], 0.036, 7 if not lod else 4, IRON, True)
    # Касательная каната в плоскости шкива проходит снаружи подкоса.
    start = np.array([0.025, AXIS[1], 1.491])
    alpha = atan2(*(AXIS - start)[[2, 0]]) + pi / 2 + np.arcsin(0.152 / np.linalg.norm(AXIS - start))
    rim = [AXIS + 0.152 * (X * cos(t) + Z * sin(t)) for t in np.linspace(alpha, 0, 10 if not lod else 4)]
    cord("Return", [start, *rim], 0.022, 6 if not lod else 4)
    if lod:
        return
    for sign in (-1, 1):
        cord(
            f"PinFoot{sign}",
            [(-0.122, sign * 0.204, 1.115), (0.122, sign * 0.204, 1.115)],
            0.034,
            6,
            BOARD,
            True,
        )
        timber(
            f"ShoeSeat{sign}",
            (-0.111, sign * 0.164, 1.245),
            (0.111, sign * 0.164, 1.245),
            0.063,
            0.044,
            OAK,
            0.003,
        )
    cord("AxleCap", [AXIS - 0.131 * Y, AXIS - 0.105 * Y], 0.046, 8, IRON, True)
    for i, (x, z) in enumerate(
        [(0, 3.95), (0.14, 2.608), (1.481, 3.814), (3.43, 3.969), (-0.175, 1.113), (0, 1.25)]
    ):
        cord(
            f"Pin{i}",
            [(x, -0.334 if i == 3 else -0.174, z), (x, 0.176, z)],
            0.028,
            7,
            IRON if i == 3 else BOARD,
            True,
        )
    cord(
        "CleatTurns",
        [(0.06 * cos(t), -0.211 + 0.066 * sin(t), 1.386 + 0.009 * t) for t in np.linspace(0, 5 * pi, 26)],
        0.021,
        4,
    )
    cord(
        "Tail",
        [(-0.06, -0.216, 1.51), (-0.088, -0.242, 1.39), (-0.095, -0.212, 1.08), (-0.086, -0.19, 0.927)],
        0.022,
        6,
    )
    for i in range(3):
        cord(
            f"Whip{i}",
            [
                (-0.09 + 0.023 * cos(t), -0.201 + 0.024 * sin(t), 0.984 - i * 0.014)
                for t in np.linspace(0, tau, 8)
            ],
            0.007,
            3,
        )
    # Зелёная кромка в постоянно мокрой зоне у земли.
    for i in range(3):
        mesh.part = "Moss"
        for j in range(8):

            def mark(k, z):
                return (-0.143 + 0.036 * k, -0.163, z)

            h = lambda k: 0.087 + 0.123 * (0.5 + 0.5 * sin(k * 2.7))
            p = [mark(j, -0.03), mark(j + 1, -0.03), mark(j + 1, h(j + 1)), mark(j, h(j))]
            if i == 1:
                p = [(0.166, x, z) for x, y, z in p]
            if i == 2:
                p = [(-x, -y, z) for x, y, z in p]
            mesh.face("moss", "Grass", p, Z)


def radial(t):
    return X * cos(t) + Y * sin(t)


def wall(z):
    return 0.414 + 0.159 * (z - BOTTOM) + 0.032 * sin((z - BOTTOM) * pi)


def hoop(name, z, r, thick, count, sides, mat=BOARD, interlace=0):
    mesh.part = name
    rings = []
    for j in range(count):
        a = tau * j / count
        d = radial(a)
        # Эллиптический прут идёт поочерёдно перед основой и за ней.
        rr = r + interlace * (-1) ** j + 0.008 * cos(3 * a + z) + 0.002 * sin(6 * a + z * 27)
        mid = CENTER + rr * d + Z * (z + 0.011 * sin(3 * a + z * 3) + 0.005 * cos(5 * a + z * 13))
        rings.append(
            [
                mid
                + thick
                * (1 + 0.068 * sin(7 * a + 17 * z))
                * (cos(t) * d - sin(t) * Z * (1.16 if interlace else 1))
                for t in (np.arange(sides) + (0.5 if interlace else 0)) * tau / sides
            ]
        )
    for j in range(count):
        link(rings[j - 1], rings[j], mat)


def sling():
    n = [6, 4, 3][lod]
    cord("Drop", [PIVOT, HUB], 0.026, n, HEMP if lod < 2 else OAK)
    for j in range(3):
        d = radial(tau * j / 3 + 0.26)
        q = CENTER + d * 0.574 + TOP * Z
        cord(f"Tie{j}", [HUB, q], 0.021, n, HEMP if lod < 2 else OAK)
        if lod:
            continue
        axis = unit(HUB - q)
        v = np.cross(Z, d)
        wrap = [
            q + axis * (0.063 + 0.005 * t) + 0.024 * (cos(t) * unit(np.cross(v, axis)) + sin(t) * v)
            for t in np.linspace(0, 3 * tau, 19)
        ]
        cord(f"Bind{j}", wrap, 0.012, 3)
        cord(
            f"Eye{j}",
            [
                q + Z * 0.069 + d * 0.004,
                q + 0.054 * d,
                q - 0.042 * Z,
                q - 0.052 * d,
                q + 0.08 * Z - 0.055 * d,
            ],
            0.018,
            4,
        )
    if not lod:
        cord(
            "Seizing",
            [HUB + 0.045 * radial(t) + Z * (-0.058 + 0.005 * t) for t in np.linspace(0, 4 * tau, 21)],
            0.018,
            4,
        )


def basket():
    sling()
    n = [16, 12, 8][lod]
    if lod:
        mesh.part = "Shell"
        rings = [[CENTER + wall(z) * radial(tau * i / n) + Z * z for i in range(n)] for z in [BOTTOM, TOP]]
        link(*rings, OAK)
        mesh.face("Floor", OAK, rings[0][::-1], X)
        if lod == 2:
            return
        for j, z in enumerate(np.linspace(BOTTOM, TOP, 6)):
            hoop(f"Band{j}", z, wall(z), 0.035, n, 3)
        for j in range(n):
            d = radial(j * tau / n)
            cord(f"Stake{j}", [CENTER + d * wall(z) + Z * z for z in [BOTTOM, TOP]], 0.029, 3, BOARD)
        return
    # С изнанки глубокая тень. Наружная половина каждого прута
    # остаётся выпуклой, скрытые задние грани не нужны.
    mesh.part = "WeftShadow"
    layers = [
        [CENTER + (wall(z) - 0.034) * radial(tau * i / n) + Z * z for i in range(n)]
        for z in [BOTTOM, 1.54, TOP]
    ]
    for lower, upper in zip(layers, layers[1:]):
        link(lower, upper, OAK, 0.39)
        link(upper, lower, OAK, 0.33)
    for j in range(n):
        d = radial(j * tau / n)
        cord(
            f"Stake{j}",
            [CENTER + d * (wall(z) + 0.008) + Z * z for z in [BOTTOM, 1.547, TOP + 0.017 * sin(17 * j)]],
            0.023,
            4,
            BOARD,
        )
    rng = Random(1513)
    broken = {7: 12, 22: 14, 30: 10}
    for j, z in enumerate(np.linspace(BOTTOM + 0.04, TOP - 0.048, 37)):
        mesh.part = f"Weft{j}"
        rings = []
        for i in range(n):
            a = tau * i / n
            d = radial(a)
            mid = (
                CENTER
                + d * (wall(z) + 0.009 + 0.028 * (-1) ** (j + i) + 0.005 * sin(a * 3 + z * 13))
                + Z * (z + 0.012 * sin(3 * a + z * 4) + 0.003 * cos(a * 7 + j * 0.6))
            )
            t = rng.uniform(0.0124, 0.0158)
            rings.append([mid + Z * t, mid + d * t, mid - Z * t])
        for i in range(n):
            left, right = rings[i - 1], rings[i]
            if broken.get(j) == i:
                tip = (
                    np.array(left) * 0.39
                    + np.array(right) * 0.61
                    + radial(tau * (i - 0.5) / n) * 0.058
                    + Z * 0.053
                )
                right = tip
            for k in (0, 1):
                mesh.face(
                    mesh.part,
                    BOARD,
                    [left[k], left[k + 1], right[k + 1], right[k]],
                    unit(right[k] - left[k]),
                    tone=1.02 + 0.14 * cos(j * 22.3),
                )
    for j, z in enumerate([BOTTOM, TOP - 0.027, TOP + 0.012]):
        hoop(f"Rim{j}", z, wall(z), 0.038 if not j else 0.023, n, 4, OAK, 0.009 * (-1) ** j if j else 0)
    # Короткие перевязи охватывают оба верхних прута.
    for i in [0, 2, 4, 6, 8, 10, 12, 14]:
        a = i * tau / n
        d = radial(a)
        v = np.cross(Z, d)
        mid = (
            CENTER
            + wall(TOP) * d
            + Z * (TOP - 0.007 + 0.011 * sin(3 * a + TOP * 3) + 0.005 * cos(5 * a + TOP * 13))
        )
        cord(
            f"RimTie{i}",
            [
                mid - 0.033 * d - Z * 0.026 - 0.009 * v,
                mid - 0.026 * d + Z * 0.046,
                mid + 0.036 * d + Z * 0.043 + 0.009 * v,
                mid + 0.029 * d - Z * 0.047 + 0.018 * v,
                mid - 0.022 * d - Z * 0.038 + 0.021 * v,
            ],
            0.009,
            3,
            BOARD,
        )
    mesh.part = "Floor"
    rings = [
        [CENTER + 0.418 * radial(tau * i / n) + Z * z for i in range(n)]
        for z in (BOTTOM - 0.035, BOTTOM + 0.009)
    ]
    link(*rings, BOARD, caps=True)
    for i in range(-3, 4):
        x = i * 0.101
        half = (0.405**2 - x * x) ** 0.5
        timber(
            "Bed" + str(i),
            CENTER + [x, -half, BOTTOM + 0.008],
            CENTER + [x, half, BOTTOM + 0.008],
            0.099,
            0.028,
            BOARD,
            0,
        )


def finish(mat, p, wear):
    parts = np.array([q[0] for q in mesh.faces])
    z = p[:, :, 2]
    braid = (
        np.char.startswith(parts, "Weft")
        | np.char.startswith(parts, "Rim")
        | np.char.startswith(parts, "Stake")
        | np.isin(parts, ["Floor", "Shell"])
    )
    wet = np.clip((1.44 - z[braid]) * 2.42, 0, 1)
    wear[braid, :, 2] = 0.12 + 0.85 * wet
    wear[braid, :, 0] = 0.04 + 0.58 * wet
    wear[braid, :, 3] = 0.69
    wear[parts == "WeftShadow"] = [0.91, 0.0, 0.93, 0.8]
    wear[np.char.startswith(parts, "BankDirt")] = [0.7, 0.0, 0.86, 0.54]
    wear[np.char.startswith(parts, "Stake")] = [0.19, 0.02, 0.22, 0.53]
    hemp = mat == HEMP
    wear[hemp] = [0.376, 0.057, 0.12, 0.58]
    wear[parts == "Return", :, 3] = np.clip(0.6 - (z[parts == "Return"] - 3.23) * 0.91, 0.12, 0.65)
    wear[parts == "Moss"] = [0.54, 0.15, 0.83, 0.4]


def check():
    rim = Polygon(WETTE)
    post = Point(POST)
    centre = Point(POST[0] - CENTER[0], POST[1] + CENTER[1])
    excursion = np.linalg.norm(PIVOT - (CENTER + BOTTOM * Z)) * sin(radians(1.5)) + 0.002
    clear = rim.boundary.distance(centre) - 0.65 - excursion
    assert rim.contains(centre) and clear > 1
    assert not rim.contains(post) and post.distance(rim) > 0.52
    footprints = [
        Point(POST[0] - x, POST[1] + y).buffer(0.235 if x == y == 0 else 0.13) for x, y in [(0, 0), *FEET]
    ]
    for p in footprints:
        assert not p.intersects(rim)
        assert p.distance(LineString([(-26, 154.65), (-12, 154.65)])) > 0.47
        assert p.distance(LineString([(-28, 148.2), (-24, 148.2)])) > 1
        for axis in (WETTE_IN, WETTE_OUT, WEST):
            assert p.distance(LineString([a[:2] for a in axis])) > 0.6
    above = site["h"] + BOTTOM - 0.04 - WETTE_H
    assert 1 < above < 1.5 and 2 * (wall(BOTTOM) - 0.06) > 0.68
    print(
        "WETTE centre",
        centre,
        "post edge",
        post.distance(rim),
        "clear",
        clear,
        "height",
        above,
        "swing",
        excursion,
    )
    row = dict(
        id="gear_schandkorb",
        asset="Schandkorb",
        source="art/geraete/korb/Schandkorb.blend",
        kind="prop",
        scene="00_Game",
        status="trial",
        distance=100,
        points=[dict(at=[*POST, site["h"]], angle=180, scale=1.0, place="place.barber_surgeon")],
    )
    (out / "placement.json").write_text(json.dumps({"items": [row]}, indent=2) + "\n")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    site = json.loads((out / "site.json").read_text())
    check()
    for lod in range(3):
        mesh = Mesh(lod, "Wette")
        frame()
        fixed = len(mesh.faces)
        basket()
        print("PRICE", lod, fixed, len(mesh.faces) - fixed, len(mesh.faces))
        mesh.save(out / f"mesh{lod}.npz", finish)
        if lod < 2:
            atlas(out / f"mesh{lod}.npz")
        assert len(mesh.faces) <= (6000, 1200, 150)[lod]
