"""Дубовые крышки на переходах. Пух, подстилка, помёт и парные ратицы."""

import numpy as np
import shapely as geo
from north import CHANNELS, ROUTE as r
from road import Mesh, sample
from kies import flake


def covers(skin, rng, crossings, position, across):
    mesh = Mesh()
    for a, b in crossings["east"]:
        line = CHANNELS["east"]
        t = a
        while t < b - 0.04:
            length = min(b - t, rng.uniform(0.169, 0.294))
            tip = 0.556 + rng.uniform(-0.043, 0.067)
            ends = np.array([t + 0.003, t + 0.003, t + length - 0.003, t + length - 0.003])
            xy = position(line, ends) + across(line, ends) * np.array([[-tip], [tip], [tip], [-tip]])
            top = np.c_[xy, sample(skin, xy) + rng.uniform(0.008, 0.015, 4)]
            base = top - [0, 0, 0.066]
            tone = (rng.uniform(0.79, 1.12), rng.uniform(2, 2.93))
            mesh.add(
                "Oak_Old",
                top,
                "Board",
                (0.31, 0.09, 0.43, 0.42),
                np.array([[0, 0], [1.1, 0], [1.1, length], [0, length]]) + [t, 0],
                tone,
            )
            for k in range(4):
                face = np.array([top[k - 1], top[k], base[k], base[k - 1]])
                mesh.add("Oak_Old", face, "Board", (0.5, 0.1, 0.66, 0.48), face[:, [k % 2, 2]], tone)
            t += length
    return mesh


def manure(mesh, skin, p, rng, radius, bird=False):
    a = np.linspace(0, 2 * np.pi, 8 if bird else 16, endpoint=False)
    offset = np.c_[np.sin(a), np.cos(a)] * radius * rng.uniform(0.65, 1.21, (len(a), 1))
    xy = p + offset
    ring = np.c_[xy, sample(skin, xy) - 0.001]
    xy = p + offset * 0.72
    cap = np.c_[xy, sample(skin, xy) + radius * rng.uniform(0.054, 0.172, len(a))]
    center = [*p, skin.height(p) + 0.203 * radius]
    for k in range(len(ring)):
        mat = "Lime" if bird and k < 4 else "Earth"
        tone = (rng.uniform(0.711, 0.882), 2.12)
        wear = (0.41, 0.11 if bird else 0.34, 0.58, 0.41)
        mesh.add(mat, [ring[k - 1], ring[k], cap[k], cap[k - 1]], "Earth", wear, piece=tone)
        mesh.add(mat, [cap[k - 1], cap[k], center], "Earth", wear, piece=tone)


def hoof(mesh, skin, p, n, rng):
    # Две расходящиеся половинки с узким носком, тёмное дно и приподнятый внешний край.
    a = rng.uniform(-0.27, 0.27)
    side = n * np.cos(a) + np.array([n[1], -n[0]]) * np.sin(a)
    direction = np.array([side[1], -side[0]])
    scale = rng.uniform(0.046, 0.072)
    mark = np.array(
        [
            [0.09, -0.63],
            [0.18, -0.91],
            [0.69, -0.8],
            [0.87, -0.37],
            [0.79, 0.24],
            [0.43, 0.95],
            [0.14, 0.72],
        ]
    )
    for sign in (-1, 1):
        xy = p + scale * mark @ np.array([sign * side, direction])
        h = sample(skin, xy) + 0.002
        mesh.add(
            "Earth", np.c_[xy, h], "Earth", (0.54, 0.13, 0.57, 0.38), piece=(rng.uniform(0.74, 0.97), 2.16)
        )
        rim = xy[2:6] + scale * 0.139 * side * sign
        bank = np.c_[rim, sample(skin, rim) + [0.001, 0.005, 0.006, 0.001]]
        for k in range(3):
            mesh.add(
                "Earth",
                [[*xy[k + 2], h[k + 2]], [*xy[k + 3], h[k + 3]], bank[k + 1], bank[k]],
                "Earth",
                (0.44, 0.07, 0.45, 0.27),
                piece=(0.93, 2.33),
            )


def drive(skin, rng):
    mesh = Mesh()
    count = 0
    for start in [166, 173, 179, 187, 194, 201, 208, 215, 222, 229, 236, 242]:
        for shift in [-1.56, -0.56, 0.43, 1.42]:
            if rng.random() < 0.14:
                continue
            for j in range(12):
                t = start + j * 0.697 + rng.uniform(-0.13, 0.13)
                n = r.normal(t)[0]
                p = r.along(t)[0] + n * (
                    shift + 0.19 * (-1) ** j + 0.24 * np.sin(0.4 * t + shift) + rng.uniform(-0.15, 0.15)
                )
                if geo.Point(p).distance(CHANNELS["outlet"]) < 0.82 or rng.random() < 0.14:
                    continue
                hoof(mesh, skin, p, n, rng)
                count += 1
    print("cloven pairs", count)
    for t in (173, 182, 193, 201, 211, 216.5, 219, 225, 230, 240, 248):
        p = r.along(t)[0] + r.normal(t)[0] * rng.uniform(-0.62, 1.62)
        manure(mesh, skin, p, rng, rng.uniform(0.121, 0.211))
        for _ in range(3):
            manure(mesh, skin, p + rng.normal(0, 0.17, 2), rng, rng.uniform(0.021, 0.071))
    return mesh


def flock(skin, rng, pond):
    mesh = Mesh()
    for c in [
        pond + [-0.78, -1.62],
        pond + [0.1, -1.84],
        [-20.31, -150.2],
        [-22.33, -151.7],
        [-16.44, -154.9],
        [-14, -149],
        [-15, -159],
        [-21.5, -158],
        [-24, -144],
        [-10, -144],
        [-15.1, -153.3],
    ]:
        for j in range(86):
            p = c + rng.normal(0, [0.57, 0.82])
            if abs(p[0] + 19) < 0.63 or np.hypot(*((p - pond) / [0.77, 1.47])) < 1:
                continue
            a = rng.uniform(-np.pi, np.pi)
            u = np.array([np.cos(a), np.sin(a)])
            v = np.array([-u[1], u[0]])
            if j < 9:
                manure(mesh, skin, p, rng, rng.uniform(0.023, 0.055), True)
            elif j < 23:
                length = rng.uniform(0.045, 0.126)
                d = np.array([-0.51, -0.25, 0, 0.23, 0.47])
                quill = p + length * (np.outer(d, u) + np.outer(d * d, v) * 0.41)
                ridge = np.c_[quill, sample(skin, quill) + [0.001, 0.006, 0.01, 0.011, 0.003]]
                for sign in [-1, 1]:
                    edge = quill + np.outer([0, 0.086, 0.124, 0.092, 0], v) * sign * length
                    fringe = np.c_[edge, sample(skin, edge) + 0.003]
                    for k in range(1, 5):
                        points = [ridge[k - 1], ridge[k]]
                        if k < 4:
                            points.append(fringe[k])
                        if k > 1:
                            points.append(fringe[k - 1])
                        mesh.add("Lime", points, "Gravel", (0.21, 0.02, 0.15, 0.25), piece=(0.87, 2.1))
            else:
                length = rng.uniform(0.015, 0.092)
                xy = p + np.array([-length * u, 0.004 * v + 0.012 * u, length * u, -0.004 * v + 0.009 * u])
                mesh.add(
                    "Straw",
                    np.c_[xy, sample(skin, xy) + [-0.001, 0.006, 0.002, 0.006]],
                    "Gravel",
                    (0.17, 0.05, 0.22, 0.33),
                    piece=(rng.uniform(0.88, 1.21), rng.uniform(2, 2.92)),
                )
    for i in range(480):
        t = rng.uniform(134, 165)
        pt = r.along(t)[0] + r.normal(t)[0] * rng.uniform(-2.41, 3.8)
        flake(mesh, skin, pt, rng.uniform(0.017, 0.076), rng)
    return mesh


def shore(mesh, skin, rng, crossings, position, across):
    inner = r.area.buffer(-0.215)
    for key, line in CHANNELS.items():
        t = rng.uniform(0, line.length, 420)
        if key == "east":
            t = rng.uniform(217, line.length, 600)
        for k, q, n in zip(t, position(line, t), across(line, t)):
            if not inner.contains(geo.Point(q)) or any(a - 0.14 < k < b + 0.14 for a, b in crossings[key]):
                continue
            if rng.random() > 0.48:
                continue
            sign = rng.choice([-1, 1])
            f = np.array([n[1], -n[0]])
            for _ in range(rng.integers(2, 7)):
                p = q + f * rng.normal(0, 0.27) + sign * n * rng.uniform(0.31, 0.53)
                if inner.contains(geo.Point(p)):
                    flake(mesh, skin, p, rng.uniform(0.047, 0.154), rng)
    return mesh
