"""Два участка одного пути. Внутри выреза замка — только камни и следы без COL."""

import json
import os
from pathlib import Path
import numpy as np
import shapely as geo
from road import AREA, CASTLE, DOORS, HERE, WORK, Mesh, Model, along, bed, normal, sample

from kies import flake

PACKAGE = Path(
    os.environ.get(
        "BURG_PACKAGE", Path.home() / ".cache/hohenlohe1380/vorschau/builds/interim-0254/game/assets/city"
    )
)
CENTER = np.array([132.0, -36.0, 0.89])
WEST = np.array([55.0, -6.0, 0.32])


def build():
    rng = np.random.default_rng(1513)
    rand = rng.uniform
    street = Mesh()
    lane = bed(street, rng)
    apron = Mesh()
    gravel = Mesh()
    court = Model(PACKAGE / "burggraben.glb").floor("COL_SchlossCourt")
    land = AREA.buffer(-0.03)
    yard = CASTLE.buffer(-0.04)
    geo.prepare(land)
    geo.prepare(yard)
    # Под прилавком на SchlossCourt трава вытоптана. Повторяем треугольники
    # старой площадки, включая переломы, не меняя высоту коллизии.
    patch = (
        geo.Polygon(
            [
                (146.81, -57.48),
                (148.14, -57.17),
                (148.85, -57.35),
                (149.23, -58.42),
                (148.91, -59.64),
                (149.68, -60.25),
                (149.39, -60.97),
                (149.64, -61.34),
                (149.18, -62.59),
                (149.41, -63.44),
                (148.89, -63.93),
                (148.77, -64.66),
                (148.26, -64.87),
                (148.14, -65.38),
                (146.78, -65.6),
            ]
        )
        .buffer(0.14, quad_segs=3)
        .intersection(CASTLE)
    )
    for index in court.tree.query(patch, predicate="intersects"):
        part = patch.intersection(court.polygons[index])
        for tri in geo.get_parts(geo.constrained_delaunay_triangles(part)):
            if tri.area < 1e-6:
                continue
            xy = geo.get_coordinates(tri)[:3]
            levels = [court.height(pt) + 0.0023 for pt in xy]
            pressed = np.clip((149.1 - xy[:, 0]) * 1.15, 0, 1) * np.clip((-xy[:, 1] - 58.7) * 1.6, 0, 1)
            tone = np.c_[1.0 + pressed * (-0.13 + 0.081 * np.cos(xy[:, 1] * 3.1)), np.full(3, 2.0)]
            wear = np.outer(pressed, [0.35, 0.04, 0.32, 0.38])
            apron.add("Earth", np.c_[xy, levels], "Earth", wear, piece=tone)

    def layer(xy):
        if geo.contains_xy(land, *xy.T).all():
            return (gravel if xy[0, 0] < 96 else apron), lane
        if geo.contains_xy(yard, *xy.T).all():
            return apron, court
        return None, None

    def stone(p, dx, dz, angle, wet):
        # Затёртый верх с косыми краями, нижнее кольцо целиком под грунтом.
        axis = np.array([np.cos(angle), np.sin(angle)])
        frame = np.array([axis, [-axis[1], axis[0]]]) * [[dx * 0.5], [dz * 0.5]]
        rim = np.array(
            [
                [-1, -0.53],
                [-0.58, -1],
                [0.55, -1],
                [1, -0.66],
                [0.94, 0.62],
                [0.57, 1],
                [-0.64, 1],
                [-1, 0.54],
            ]
        )
        top = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
        xy = p + np.vstack([rim * rand(0.88, 1.08, (8, 2)), top * rand(0.52, 0.74, (4, 2))]) @ frame
        m, f = layer(xy)
        if not m:
            return
        heights = sample(f, xy) + np.r_[rand(-0.017, -0.004, 8), rand(0.010, 0.024, 4)]
        pos = np.c_[xy, heights]
        uv = xy + rand(0, 3, 2)
        wear = np.clip(
            np.array([0.48, rand(0.13, 0.41), wet, 0.42])
            + np.outer(np.r_[np.ones(8), np.zeros(4)], [0.21, 0.13, 0.26, 0.23]),
            0,
            1,
        )
        tone = (rand(0.69, 1.06), rand(2, 2.95))
        for k in range(4):
            a, b, c = 2 * k, 2 * k + 1, (2 * k + 2) % 8
            u, w = 8 + k, 8 + (k + 1) % 4
            for ix in [[a, b, u], [b, c, w, u]]:
                m.add("Limestone", pos[ix], "Paving", wear[ix], uv[ix], tone)
        m.add("Limestone", pos[8:], "Paving", wear[8:], uv[8:], piece=tone)

    for i, (p, h, frame) in enumerate(DOORS[:2]):
        for k in range(9):
            u = -4 + rand(0, 0.35) if i == 0 else -3.2 + rand(0, 0.21)
            while u < (5 if i == 0 else 3.32):
                size = rand(0.24, 0.48)
                d = 0.31 + 0.246 * k + rand(-0.038, 0.052)
                if rand() < 1.09 - 0.13 * max(0, k - 2) and d < 1.86 + 0.46 * np.cos(u * 1.72) + rand(
                    -0.34, 0.42
                ):
                    stone(
                        p + frame @ [u, d],
                        size * 1.04,
                        rand(0.248, 0.324),
                        np.arctan2(frame[1, 0], frame[0, 0]) + rand(-0.19, 0.19),
                        rand(0.16, 0.47),
                    )
                u += size
    # Вразбежку у западного конца улицы, переезда, на взъезде к мосту.
    for low, high, span in [(11.0, 15.2, 1.74), (45.4, 49.0, 2.05), (188.0, 198.0, 1.93)]:
        s = low
        while s < high:
            size = rand(0.27, 0.44)
            p = along(s)[0]
            n = normal(s)[0]
            for d in np.arange(-span, span, 0.292):
                if rand() < min((s - low) * 0.44, 1) * (1 - 0.105 * abs(d)) and p[0] < 159.10:
                    stone(
                        p + n * (d + rand(-0.066, 0.066)),
                        size * 1.05,
                        rand(0.24, 0.35),
                        np.arctan2(-n[0], n[1]) + rand(-0.23, 0.23),
                        0.23,
                    )
            s += size

    def litter(p, chip=False):
        a = rand(0, 6.28)
        axis = np.array([np.cos(a), np.sin(a)])
        u = axis * rand(0.05, 0.23)
        v = np.array([-axis[1], axis[0]]) * rand(0.004, 0.012) * (2.4 if chip else 1)
        xy = p + np.array([-0.45 * u, 0.55 * u, 0.49 * u + 0.49 * v, -0.37 * u + v])
        m, f = layer(xy)
        if not m:
            return
        h = sample(f, xy) + rand(0.002, 0.006)
        m.add(
            "Oak_Fresh" if chip else "Straw",
            np.c_[xy, h],
            "Earth",
            (0.29, 0.09, 0.18, 0.31),
            uv=xy,
            piece=(rand(0.85, 1.22), 2.15),
        )

    chips = np.random.default_rng(1296)

    def pebble(p):
        a = rand(0, 6.28) + np.array([0.0, 1.37, 3.21, 4.52])
        r = rand(0.009, 0.049)
        xy = p + np.c_[np.sin(a), np.cos(a)] * [r, r * 0.71]
        m, f = layer(xy)
        if not m:
            return
        flake(m, f, p, r, chips)
        # Сохранить последовательность прежней раскладки соломы и подков.
        rand(size=7)

    for s in np.r_[
        np.arange(10.0, 178.0, 1.71), [12, 19, 23, 33, 40, 52, 61, 65, 112, 123, 166, 183, 181, 185]
    ]:
        p = along(s)[0]
        n = normal(s)[0]
        center = p + n * rand(-3.7, 3.8)
        for k in range(int(rand(23, 72) * (1.12 - 0.003 * s))):
            q = rng.normal(center, [0.54, 0.59])
            if rand() < 0.26:
                litter(q, k % 4 == 0)
            else:
                pebble(q)
    for center in [
        [22, -7.2],
        [31, -4.4],
        [47.6, -10.65],
        [50.3, -10.95],
        [148.61, -60.55],
        [148.43, -61.04],
        [149.23, -62.12],
    ]:
        for j in range(94):
            p = rng.normal(center, [0.48, 0.67])
            if rand() < 0.42:
                litter(p, j % 3 == 0)
            else:
                pebble(p)
    # Отпечатки в сыром суглинке у въезда и у лавки.
    for s in [14.0, 17.0, 24.0, 32.0, 38.0, 61.0, 78.0, 112.0, 132.0, 174.0, 179.0, 181.0, 184.0]:
        for k in range(6):
            at = s + 0.38 * k
            v = normal(at)[0]
            p = along(at)[0] + v * (0.14 * (-1) ** k + rand(-0.11, 0.11))
            if rand() < (0.30 if s < 48 else 0.61):
                continue
            angle = rand(-0.51, 0.51)
            v = v * np.cos(angle) + np.array([v[1], -v[0]]) * np.sin(angle)
            quad = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
            xy = p + quad @ np.array([v, [v[1], -v[0]]]) * rand(0.08, 0.106)
            m, f = layer(xy)
            if not m:
                continue
            uv = [0.7578125, 0.0078125] + 0.1171875 * (quad + 1)
            depth = rand(0.0003, 0.0021) if s < 48 else rand(-0.0006, 0.0011)
            h = sample(f, xy) + depth + rand(-0.0016, 0.0006, 4)
            m.add("Sign", np.c_[xy, h], "Earth", (0, rand(0.42, 0.82), 0, 0.66), uv)
    for m, key, limit in [
        (street, "Burgstrasse", 60000),
        (apron, "BurgSpuren", 15000),
        (gravel, "BurgKies", 15000),
    ]:
        print(key, dict(m.counts))
        assert sum(m.counts.values()) - m.counts["COL"] <= limit
        packed = {k: np.array([t for t, _ in data], float) for k, data in m.data.items()}
        if m is not street:
            for data in packed.values():
                data[:, :, :3] -= CENTER if m is apron else WEST
        np.savez(WORK / (key + ".npz"), **{k: v.astype("f") for k, v in packed.items()})
    rows = [
        dict(
            id="burgstrasse",
            asset="Burgstrasse",
            scene="Burgstrasse",
            kind="street",
            status="accepted",
            blend="art/strassen/burg/Burgstrasse.blend",
            cut=list(AREA.exterior.coords),
            sills=[[*p, h] for p, h, f in DOORS if AREA.covers(geo.Point(p))],
            probes=[[31, -6], [65, -7], [101, -8], [130, -10], [133, -27], [148.9, -57]],
        ),
        dict(
            id="burg_spuren",
            asset="BurgSpuren",
            scene="BurgSpuren",
            kind="prop",
            status="accepted",
            blend="art/strassen/burg/Burgstrasse.blend",
            collision=False,
            points=[CENTER.tolist()],
            distance=138,
        ),
        dict(
            id="burg_kies",
            asset="BurgKies",
            scene="BurgKies",
            kind="prop",
            status="accepted",
            blend="art/strassen/burg/Burgstrasse.blend",
            collision=False,
            points=[WEST.tolist()],
            distance=138,
        ),
    ]
    (HERE / "city.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    build()
