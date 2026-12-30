"""Наружный слой верхней бани. Оси и высоты задаёт UPPER из обмера остова."""

import sys, json
from math import asin, sin, cos, tau, hypot
from pathlib import Path
from random import Random
import numpy as np
from shapely import box, Polygon, get_parts
from layout import UPPER as b, ROOT

sys.path.insert(0, str(ROOT / "art/buergerhaeuser/relief"))
from section import Plane, Frame, X, Y, Z, OAK, BOARD, IRON, TILE, STONE, Section, window
from finish import Timber, nail
from eaves import LongRoof
from hafner import flue
from approach import at, floor

R = b.width / 2
D = b.depth
H = b.floor
E = b.attic
Q = "Limestone"
CUT = "Ashlar"
BASE = "Lime_Rubble"
CORNERS = np.array([[-R, 0], [R, 0], [R, D], [-R, D]])
UP = CORNERS + np.array([[0.2, 0.2], [-0.2, 0.2], [-0.2, -0.2], [0.2, -0.2]])
PITCH = (b.peak() - 0.18 - E) / (D / 2 - 0.2)


class BathField(Section):
    """В заглублённом этаже затирка под свесом дольше остаётся в углублении."""

    def panel(self, name, shape, profile):
        start = len(self.mesh.faces)
        super().panel(name, shape, profile)
        # Общие точки щёк и скоса двигаются вместе. Границы профиля Б — 2 и 20 мм.
        for face in self.mesh.faces[start:]:
            points = face[2]
            depth = (points - self.o) @ self.depth
            t = np.clip((depth - 0.002) / 0.018, 0, 1)
            shift = np.where((depth > 0.0061) & (depth < 0.020), 0.018 * (t**0.35 - t), 0.0)
            points += shift[:, None] * self.depth


def wall(p):
    return BathField(p.mesh, p.name, p.o, p.u)


def ring(p, shape, xi, z, main):
    """Пяты, одиннадцать клиньев и нижний ряд косяков под одним кружалом."""
    head = b.main[3] if main else b.service[3]
    w = (b.main if main else b.service)[1] / 2
    a, c = xi - w, xi + w
    q = 0.24 if main else 0.14
    mat = CUT if main else OAK
    if main:
        rise = 0.29
        radius = (w * w + rise * rise) / (2 * rise)
        theta = asin(w / radius)

        def arc(i, t):
            f = theta * (2 * i / 11 - 1)
            return (xi + (radius + t) * sin(f), head + (radius + t) * cos(f) - (radius - rise))

        outer = [arc(i, q) for i in range(12)]
        inner = [arc(i, 0) for i in range(12)]
        top = Polygon([(a - q, z), (c + q, z), (c + q, head), *outer[::-1], (a - q, head)])
        for i in range(11):
            piece = Polygon([inner[i], inner[i + 1], outer[i + 1], outer[i]])
            p.solid(
                "voussoir" + str(i),
                mat,
                piece,
                -0.053 if i == 5 else -0.037 + 0.004 * sin(i * 7),
                0.41,
                bevel=0.009,
            )
        # Постель клиньев наклонна к пяте.
        for j, x in enumerate((a - q, c)):
            apex = outer[-1 if j else 0]
            wedge = Polygon([(x, head), (x + q, head), apex])
            p.solid("spring" + str(j), mat, wedge, -0.035, 0.407, bevel=0.008)
        sheet = Polygon([(a, z), (c, z), *inner[::-1]])
    else:
        top = box(a - q, z, c + q, head + 0.21)
        sheet = box(a, z, c, head)
        p.block("lintel", OAK, a - q, c + q, head, head + 0.21, -0.055, 0.38, bevel=0.01)
    for i, x in enumerate((a - q, c)):
        heights = [z, 0.48, 1.19, 1.62, head] if main and not p.lod else [z, head]
        for j, (lo, hi) in enumerate(zip(heights, heights[1:])):
            p.block(
                "jamb" + str(i) + str(j),
                mat,
                x,
                x + q,
                lo,
                hi,
                -0.04 - 0.004 * sin(j + 2 * i),
                0.414,
                grain=(0, 1),
                bevel=0.009,
            )
    p.solid("liner", BOARD, sheet, 0.181, 0.227, (0, 1), tone=0.73)
    if not p.lod:
        n = 8 if main else 6
        cuts = np.linspace(a, c, n + 1)
        if main:
            cuts[1:-1] += [0.014, -0.023, 0.008, -0.019, 0.011, 0.021, -0.016]
        for j, (u, v) in enumerate(zip(cuts, cuts[1:])):
            piece = sheet.intersection(box(u + 0.002, z + 0.008, v - 0.002, head + 0.4))
            p.solid(
                "board" + str(j),
                BOARD,
                piece,
                0.145 + 0.002 * cos(j * 4),
                0.181,
                (0, 1),
                bevel=0.003,
                tone=0.76 + (j * 13 % 9) * 0.046,
            )
            for k, ht in enumerate((z + 0.31, head - 0.24)):
                nail(p, "rivet", u + 0.046, ht, 0.139, 0.014)
                nail(p, "rivet", v - 0.046, ht + 0.006, 0.14, 0.012)
        for ht in (z + 0.31, head - 0.24):
            p.block("pin", IRON, c - 0.04, c + 0.013, ht - 0.08, ht + 0.084, 0.066, 0.136, bevel=0.005)
            if not main:
                p.block("strap", IRON, c - 0.51, c - 0.018, ht - 0.027, ht + 0.03, 0.126, 0.144)
        x = a + 0.202
        p.block("lock", IRON, x - 0.092, x + 0.049, 1.01, 1.175, 0.12, 0.143, bevel=0.008)
        p.block("latch", OAK, a - 0.045, x + 0.201, 1.102, 1.163, 0.057, 0.118, bevel=0.008)
        for k in (x - 0.087, x + 0.09):
            p.block("stop", IRON, k - 0.015, k + 0.015, 1.076, 1.188, 0.044, 0.138)
        p.block("pull", OAK, x - 0.036, x + 0.03, 0.887, 1.15, 0.011, 0.068, grain=(0, 1), bevel=0.01)
        nail(p, "bolt", x, 1.124, 0.01, 0.021)
    # Отдельная стёртая проступь. Центральная впадина глубиной 14 мм.
    z0 = z - (0.056 if main else 0.036)
    pts = [
        (a - 0.12, z0),
        (a + 0.1, z0 - 0.003),
        (xi - 0.12, z0 - 0.014),
        (xi + 0.32, z0 - 0.009),
        (c + 0.12, z0),
    ]
    p.solid(
        "step",
        Q,
        Polygon([(a - 0.12, z - 0.28), (c + 0.12, z - 0.28), *pts[::-1]]),
        -0.541,
        -0.111,
        bevel=0.014,
    )
    p.block("sill", Q, a - 0.05, c + 0.05, z - 0.21, z, -0.112, 0.244, bevel=0.009)
    return shape.difference(top)


def lower(m, index, p, half):
    m.part = "Bath"
    if m.lod == 2:
        if index:
            p.block("back", STONE, -half, half, -1.56, b.plate, 0, None)
        else:
            left = -half
            for x, width, z, head in (b.service, b.main):
                p.block("bay", STONE, left, x - width / 2, -1.56, b.plate, 0, None)
                left = x + width / 2
                p.block(
                    "door",
                    OAK,
                    x - width / 2 - 0.008,
                    left + 0.008,
                    -1.56,
                    head + 0.012,
                    -0.007,
                    0.06,
                    grain=(0, 1),
                )
                p.block("above", STONE, x - width / 2, left, head, b.plate, 0, None)
            p.block("bay", STONE, left, half, -1.56, b.plate, 0, None)
        return
    body = box(-half, -1.56, half, b.plate)
    if index == 0:
        for main, (x, width, z, head) in enumerate((b.service, b.main)):
            body = ring(p, body, x, z, bool(main))
        holes = b.windows()
    elif index == 1:
        holes = [(-1.6, 0.32, 2.1, 2.76), (2.53, 0.39, 1.97, 2.7)]
    elif index == 2:
        holes = [(x, 0.38, 2.18, 2.83) for x in (-7.92, -3.96, 2.22, 7.27)]
    else:
        holes = [(-2.31, 0.31, 2.31, 2.84)]
    seams = []
    for j, (x, w, z, t) in enumerate(holes):
        a, c = x - w / 2, x + w / 2
        body = body.difference(box(a, z, c, t))
        p.block("throat", "Dark", a, c, z, t, 0.34, 0.44)
        if w > 0.45 and not p.lod:
            # Продух раздевальни прикрыт с тыла поворотными досками.
            for k in range(5):
                ht = z + 0.083 + k * (t - z) / 5
                q = Plane(m, "baffle" + str(k), p.point(a, ht, 0.21), p.u, 0.8660254 * Z + 0.5 * p.depth)
                q.block("board", BOARD, 0, w, -0.088, 0.088, 0, 0.033, tone=0.86)
        p.block("drip", Q, a - 0.061, c + 0.055, z - 0.103, z + 0.004, -0.074, 0.133, bevel=0.013)
        p.block("head", Q, a - 0.093, c + 0.087, t - 0.003, t + 0.129, -0.018, 0.12, bevel=0.009)
        if w > 0.45:
            for u in (-w * 0.166, w * 0.166):
                p.block("bar", IRON, x + u - 0.014, x + u + 0.014, z, t, 0.146, 0.17)
        if not index:
            seams.extend((a - 0.084, a + 0.032, a + 0.17 * w, x - 0.043, x + 0.055, c - 0.05, c + 0.064))
    # Разбивка на полосы даёт общие вершины для мокрых мест и границы обмазки.
    xs = sorted(set([-half, half, *seams, *np.arange(-int(half) + 0.22, half, 1.34)]))
    if m.lod:
        xs = [-half, half]
    for i, (l, r) in enumerate(zip(xs, xs[1:])):
        for j, (lo, hi) in (
            enumerate(zip([-1.56, 0.42, 1.21, 1.83, 2.37, 2.94], [0.42, 1.21, 1.83, 2.37, 2.94, b.plate]))
            if not m.lod
            else [(0, (-1.56, b.plate))]
        ):
            for g in get_parts(body.intersection(box(l, lo, r, hi))):
                if g.area > 1e-6:
                    p.solid("bay" + str(i) + "/" + str(j), BASE, g, 0, None)
    # Щёки вырезов, включая реальные откосы продухов. Скрытых швов между полосами нет.
    for loop in [body.exterior, *body.interiors]:
        points = list(loop.coords)
        for u, v in zip(points, points[1:]):
            if abs(u[0]) == half and u[0] == v[0]:
                continue
            a, c = p.point(*u, 0), p.point(*v, 0)
            m.face("reveal", BASE, [a, c, c + p.depth * 0.54, a + p.depth * 0.54], c - a)
    if m.lod:
        return
    if index in (0, 2):
        rng = Random(index + 412)
        for side in (-1, 1):
            z = -0.21
            for j, h in enumerate((0.31, 0.26, 0.34, 0.28, 0.33, 0.32, 0.27, 0.39, 0.33, 0.26, 0.31, 0.33)):
                if z >= b.plate - 0.065:
                    break
                u, v = (0.58, 0.29) if (j + index // 2) % 2 else (0.29, 0.58)
                limit = side * (half + rng.uniform(0.023, 0.045))
                start = side * (half - u + rng.uniform(-0.046, 0.034))
                p.block(
                    "quoin" + str(side) + str(j),
                    Q,
                    *sorted((start, limit)),
                    z + 0.004,
                    min(b.plate, z + h) - 0.004,
                    -rng.uniform(0.021, 0.048),
                    v,
                    bevel=rng.uniform(0.008, 0.017),
                )
                z += h


# Откосы на высотах ригелей остова. В каждый пролёт своё окно или раскос.
LIGHTS = {
    0: {
        1: (-0.22, 0.82, False, None),
        2: (0.11, 1.08, True, (159, 167)),
        4: (0.08, 0.82, False, (0, 0)),
        5: (0.20, 0.76, True, None),
        6: (-0.03, 1.28, True, (166, 151)),
    },
    1: {0: (0.08, 0.87, True, (169, 157)), 3: (-0.16, 0.73, False, None)},
    2: {1: (0, 0.83, False, None), 4: (-0.12, 0.87, True, None), 6: (0.15, 0.84, False, None)},
    3: {0: (0.08, 0.75, False, None)},
}


def chamber(m, index, p, half):
    m.part = "Stube"
    # Две наружные рамы идут за торцами балок на 200 мм внутрь каменной стены.
    z, h = H - 0.05, H + 2.56
    side = index % 2
    length = half - (0.2 if side else 0)
    pts = b.frames[::4] if not side else [-4.65, -2.33, 0, 2.33, 4.65]
    f = Frame(p if m.lod == 2 else wall(p), box(-length, z, length, h))
    f.beam("plate_bed", -length, length, z, H + 0.20)
    f.beam("plate_tie", -length, length, H + 2.36, h)
    lo, hi = H + 0.2, H + 2.36
    for j, x in enumerate(pts):
        if not side or j not in (0, len(pts) - 1):
            f.beam("post_" + str(j), x - 0.1, x + 0.1, lo, hi, True)
    for j, (left, right) in enumerate(zip(pts, pts[1:])):
        u, v = left + 0.1, right - 0.1
        key = str(j)
        if j in LIGHTS[index]:
            shift, w, glass, angles = LIGHTS[index][j]
            mid = (u + v) * 0.5 + shift
            a, c = mid - w * 0.5, mid + w * 0.5
            l, t = H + 1.025, H + 1.94
            f.beam("rail_low" + key, u, v, l - 0.135, l)
            f.beam("rail_high" + key, u, v, t, t + 0.135)
            for k, x in enumerate((a - 0.102, c)):
                f.beam("jamb_" + key + str(k), x, x + 0.102, l, t, True)
            f.beam("window" + key, a, c, l, t, mat=None)
            window(p, key, a, c, l, t, angles if not m.lod else None, 2 if w > 0.8 else 1, glass)
        elif j in ((1, 2) if side else (0, 3, 7)):
            start, end = (v, u) if j == len(pts) - 2 or side and j == 2 else (u, v)
            f.brace("lap_" + key, box(u, lo, v, hi), (start, hi - 0.203), (end, lo + 0.18), 0.167)
        else:
            f.beam("rail_solid" + key, u, v, H + 0.89, H + 1.025)
    f.close()


def gable(m, p, half):
    """Щипцы опираются на затяжку, стойки чердака разрезаны двумя прогонами."""
    m.part = "Loft"
    apex = E + half * PITCH
    rim = 0.178 * hypot(1, PITCH)
    f = Frame(p if m.lod else wall(p), Polygon([(-half, E), (half, E), (0, apex)]))
    for sign in (-1, 1):
        f.add(
            "post_rafter" + str(sign),
            Polygon([(sign * half, E), (0, apex), (0, apex - rim), (sign * (half - rim / PITCH), E)]),
            (-sign, PITCH),
        )

    def span(h):
        return (apex - rim - h) / PITCH

    lo = E
    for j, h in enumerate((E + 2.31, E + 4.41)):
        w = span(h)
        f.add(
            "rail_rail" + str(j),
            Polygon([(-w, h), (w, h), (span(h + 0.173), h + 0.173), (-span(h + 0.173), h + 0.173)]),
        )
        for k, x in enumerate((-2.33, 0, 2.33) if j == 0 else (0,)):
            f.beam("post_" + str(j) + str(k), x - 0.087, x + 0.087, lo, h, True)
        if j == 0:
            f.beam("rail_sill", -2.243, -0.087, lo + 0.48, lo + 0.65)
            f.beam("rail_lintel", -2.243, -0.087, lo + 1.64, lo + 1.80)
            for k, x in enumerate((-1.792, -0.682)):
                f.beam("jamb_" + str(k), x, x + 0.133, lo + 0.65, lo + 1.64, True)
            f.beam("hatch", -1.659, -0.682, lo + 0.65, lo + 1.64, mat=None)
            window(p, "loft", -1.659, -0.682, lo + 0.65, lo + 1.64, None, 1, False)
            f.brace("lap_side", box(0.087, lo, 2.243, h), (0.087, lo + 0.29), (2.243, h - 0.28), 0.142)
        lo = h + 0.173
    f.close()


def upper(m, index):
    end = index % 2
    a, c = UP[[index, (index + 1) % 4]]
    half = np.linalg.norm(c - a) / 2
    p = Plane(
        m,
        "front" if not index else "side" + str(index),
        np.r_[(a + c) / 2, 0],
        np.r_[(c - a) / (2 * half), 0],
    )
    m.part = "Crossbeams"
    # В двух поясах обвязки лежат под концами и в глубине межбалочного заполнения.
    wide = half if not end else half - 0.20
    if m.lod == 2:
        p.block("bed", OAK, -half - 0.2, half + 0.2, b.plate - 0.01, H - 0.046, -0.2, 0.22)
        p.block("tie", OAK, -half, half, H + 2.55, E + 0.015, 0, 0.2)
    else:
        p.block("long", OAK, -wide, wide, b.plate, H - 0.31, -0.015, 0.255)
        p.block("bed", OAK, -wide, wide, H - 0.31, H - 0.05, 0.01, 0.25)
        p.block("tie", OAK, -wide, wide, H + 2.56, E, 0, 0.215)
        if not end:
            p.block(
                "stone", Q, -half - 0.2, half + 0.2, b.plate - 0.132, b.plate, -0.222, 0.201, bevel=0.012
            )
            for i, x in enumerate(b.frames):
                for k, z in enumerate([H - 0.31, E - 0.26]):
                    if k:
                        continue
                    p.block(
                        "end" + str(i) + "/" + str(k),
                        OAK,
                        x - 0.09,
                        x + 0.09,
                        z + 0.001,
                        z + 0.259,
                        -0.29,
                        0.013,
                        end=True,
                        bevel=0.011,
                    )
        else:
            p.block(
                "stone",
                Q,
                -half + 0.201,
                half - 0.201,
                b.plate - 0.132,
                b.plate,
                -0.222,
                0.201,
                bevel=0.012,
            )
    if m.lod == 2 and end:
        for t in (half - 0.2, -half):
            p.block("corner", OAK, t, t + 0.2, H - 0.05, E, 0, None, grain=(0, 1))
    chamber(m, index, p, half)
    if end:
        gable(m, p, half)


def roof(m):
    m.part = "Roof"
    s = dict(
        previous=b.key,
        new_plot=True,
        seed=563,
        floors=2,
        chimney=False,
        eave=E,
        roof="tile",
        jetty=-0.2,
        pitch=PITCH,
    )
    roof = LongRoof(s, UP)
    # Продлить обе плоскости крыши до капели, не передвигая линию опоры.
    roof.corners2 = UP + np.array([[-0.310, -0.38], [0.310, -0.38], [0.310, 0.38], [-0.310, 0.38]])
    roof.cover(m)
    x, y = b.stove
    t = E + PITCH * (y - 0.2) + 1.85
    if m.lod == 2:
        Plane(m, "chimney", (x, y, 0)).block(
            "shaft", STONE, -0.262, 0.262, t - 2.36, t + 0.39, -0.262, 0.262
        )
        return
    flue(m, [x, y], t)
    if m.lod:
        return
    # На каждом скате виден ряд нижних кромок черепицы. Полоса заходит под покрытие.
    for i, sgn in enumerate((1, -1)):
        direction = np.array([0, sgn, PITCH]) / hypot(1, PITCH)
        u = sgn * X
        start = np.array([0, -0.374 if sgn == 1 else D + 0.374, E - 0.574 * PITCH])
        p = Plane(m, "drip" + str(i), start, u, direction)
        for j in range(117):
            x = (j - 58) * 0.19
            w = 0.093
            t = -0.039 - 0.011 * cos(8 * j + i)
            strip = Polygon(
                [
                    (x - w, 0.118),
                    (x - w, t + 0.03),
                    (x - w * 0.72, t + 0.005),
                    (x + 0.042, t),
                    (x + w, t + 0.023),
                    (x + w, 0.118),
                ]
            )
            p.solid(str(j), TILE, strip, -0.088 - 0.004 * sin(j), -0.051)
    for j in range(64):
        x = (j - 31.5) * 0.341
        p = Plane(m, "ridge" + str(j), (x - 0.167, D / 2, 0), Y)
        p.solid(
            "cap",
            TILE,
            Polygon(
                [
                    (0.186, E + 4.75 * PITCH - 0.047),
                    (0.078, E + 4.75 * PITCH + 0.18),
                    (-0.068, E + 4.75 * PITCH + 0.18),
                    (-0.186, E + 4.75 * PITCH - 0.047),
                ]
            ),
            -0.334,
            0,
        )


def branch(m, key, a, c, r, mat, sides=8):
    a, c = np.array(a), np.array(c)
    u = c - a
    u = u / np.linalg.norm(u)
    e = np.eye(3)[np.argmin(np.abs(u))]
    e = np.cross(u, e)
    e /= np.linalg.norm(e)
    v = np.cross(u, e)
    ring = [r * (cos(i * tau / sides) * e + sin(i * tau / sides) * v) for i in range(sides)]
    for j, w in enumerate(ring):
        prev = ring[j - 1]
        m.face(key, mat, [a + prev, a + w, c + w, c + prev], u)
    m.face(key, mat, [a + w for w in ring[::-1]], u)
    m.face(key, mat, [c + w for w in ring], u)


def sign(m):
    if m.lod == 2:
        return
    m.part = "Sign"
    x = b.main[0]
    branch(m, "pole", [x, 0.19, 3.124], [x, -0.873, 3.124], 0.048, OAK, 10)
    if not m.lod:
        branch(m, "collar", [x, -0.757, 3.124], [x, -0.721, 3.124], 0.055, IRON, 10)
        for link in (
            (-0.737, 3.124, -0.792, 3.051),
            (-0.792, 3.051, -0.782, 2.968),
            (-0.782, 2.968, -0.696, 2.962),
            (-0.696, 2.962, -0.679, 2.986),
        ):
            branch(m, "hook", [x, link[0], link[1]], [x, link[2], link[3]], 0.010, IRON)
        branch(m, "brace", [x, 0.06, 2.794], [x, -0.379, 3.121], 0.038, OAK)


def build(m):
    m.clean_cut = True
    m.earth = False
    m.broad = True
    m.joinery = 1.02
    m.lime_age = 0.35
    for i in range(4):
        a, c = CORNERS[[i, (i + 1) % 4]]
        half = np.linalg.norm(c - a) / 2
        p = Plane(m, "base" + str(i), np.r_[(a + c) / 2, 0], np.r_[(c - a) / (2 * half), 0])
        lower(m, i, p, half)
        upper(m, i)
    roof(m)
    sign(m)
    # Ленточная подошва опускается ниже пола. Плоскость пола заходит в кладку.
    m.face("sole", STONE, [np.r_[pt, -1.517] for pt in CORNERS[::-1]], X)
    for i, (a, c) in enumerate(zip(CORNERS, np.roll(CORNERS, -1, axis=0))):
        length = np.linalg.norm(c - a)
        p = Plane(m, "foot" + str(i), np.r_[a, 0], np.r_[(c - a) / length, 0])
        p.block("base", STONE, 0, length, -1.56, -1.407, 0.026, 0.26)


def firewood(m, ground):
    """Берёзовые и дубовые чурки, расколотые на четверти и трети. Лежат на двух слегах."""
    if m.lod == 2:
        return
    m.part = "Fuel"
    rnd = Random(1707)
    a, c = -9.58, -6.91
    for y in (-0.494, -0.164):
        branch(m, "runner", [a, y, 0.301], [c, y, 0.263], 0.065, OAK)
    for j in range(9 if not m.lod else 6):
        w = 0.231 if not m.lod else 0.342
        start = a + w * 0.13 + (j // 2) * w * 0.71 + (j % 2) * w * 0.49
        limit = c - (j // 2) * w * 0.56
        if limit - start < 0.25:
            break
        n = round((limit - start) / w)
        cuts = [
            start,
            *[start + k * (limit - start) / n + rnd.uniform(-0.031, 0.031) for k in range(1, n)],
            limit,
        ]
        for k, (u, v) in enumerate(zip(cuts, cuts[1:])):
            # Две плоские радиальные грани, наружная кора остаётся дугой.
            angle = rnd.uniform(0.92, 1.92)
            turn = rnd.uniform(-0.56, 0.56) + (tau * 0.5 if rnd.random() < 0.54 else 0)
            arc = np.array(
                [
                    (0, 0),
                    *(
                        (sin(t + turn), cos(t + turn))
                        for t in np.linspace(-angle * 0.5, angle * 0.5, 5 if not m.lod else 3)
                    ),
                ]
            )
            arc = (arc - arc.min(0)) / np.ptp(arc, axis=0)
            z = 0.37 - 0.016 * (u - a) + j * w * 0.506
            arc = arc * [v - u - 0.003, w * rnd.uniform(0.50, 0.73)] + [u, z - 0.016]
            front = rnd.uniform(-0.75, -0.531)
            tilt = rnd.uniform(-0.18, 0.18)
            tip = np.array([[x, front + tilt * (x - u), h] for x, h in arc])
            heel = tip + np.array([rnd.uniform(-0.025, 0.025), -0.075 - front, rnd.uniform(-0.041, 0.039)])
            g = heel[0] - tip[0]
            m.face("split", BOARD, tip[::-1], g, tone=rnd.uniform(0.85, 1.23))
            if not m.lod:
                m.face("cut", BOARD, heel, g)
                for i in range(len(tip)):
                    m.face(
                        "bark",
                        BOARD if i in (0, 1) else OAK,
                        [tip[i - 1], tip[i], heel[i], heel[i - 1]],
                        g,
                        tone=rnd.uniform(0.73, 0.97),
                    )


def soaked(m, ground):
    if m.lod:
        return
    m.part = "Apron"
    for j, (x, spread) in enumerate(((6.64, 1.88), (-5.84, 1.04))):
        # Край следа уходит на 2 см под землю. Без наложения на камень и мостки.
        def point(i, f):
            a = tau * i / 28
            u = x + spread * f * (1 + 0.11 * cos(5 * a) + 0.08 * sin(7 * a)) * cos(a)
            y = -0.71 + 0.65 * f * sin(a)
            return np.array([u, y, ground(u, y) + (0.012 if f < 0.99 else -0.023)])

        for k in range(28):
            m.face("splash", "Earth", [point(0, 0), point(k, 0.34), point(k + 1, 0.34)], X)
            for u, v in ((0.34, 0.72), (0.72, 1.0)):
                m.face("wet", "Earth", [point(k, u), point(k, v), point(k + 1, v), point(k + 1, u)], X)


def surface(path, lod):
    with np.load(path) as arrays:
        data = dict(arrays)
    mat = data["mat"].astype("U20")
    data["mat"] = mat
    if lod == 0:
        mat[(mat == STONE) & (data["part"] != "Flue")] = Q
        mat[mat == "Dark"] = BOARD
    if lod == 1:
        mat[mat == STONE] = Q
        mat[mat == CUT] = Q
        mat[
            (mat == BOARD)
            & (data["part"] == "Stube")
            & np.all(np.isclose(data["xyz"][:, :, 1], 0.35), axis=1)
        ] = "Dark"
    if lod == 2:
        return
    mask = mat == BASE
    x, y, z = data["xyz"][mask].transpose(2, 0, 1)
    limit = (
        2.16
        + 0.42 * np.sin(1.717 * x - 0.65 * y)
        + 0.58 * np.cos(0.946 * x + 1.275 * y)
        + 0.25 * np.sin(3.83 * x + 0.785 * y)
    )
    coat = np.clip(0.53 + (z - limit) * 0.72, 0, 1)
    wear = data["Wear"][mask].copy()
    for i, (u, w, h, top) in enumerate(b.windows()):
        distance = h - z
        axis = u - w * 0.33 + 0.021 * np.sin(distance * 3.4 + i)
        line = np.exp(-(((x - axis) / (0.049 + 0.031 * (1 + sin(i)))) ** 2))
        flow = (line + 0.36 * np.exp(-(((x - u + 0.03) / (w * 0.47)) ** 2))) * np.clip(
            1.0 - distance / (1.57 + 0.56 * cos(i)), 0, 1
        )
        flow *= (z <= h + 0.015) & (y < 0.021)
        wear[:, :, 2] = np.maximum(wear[:, :, 2], np.minimum(1.0, flow * 1.52))
        coat *= np.clip(1.0 - flow * 0.91, 0.0, 1.0)
    data["Wear"][mask] = wear
    earth = mat == "Earth"
    a, c, _ = data["xyz"][earth].transpose(2, 0, 1)
    spread = np.where(a > 0, (a - 6.64) / 1.92, (a + 5.84) / 1.1)
    stain = np.clip(1.33 - 1.6 * np.hypot(spread, (c + 0.71) / 0.638), 0.0, 1.0)
    data["Wear"][earth, :, 2] = 0.04 + 0.83 * stain
    data["Wear"][earth, :, 0] = 0.06 + 0.66 * stain
    data["Piece"][earth, :, 0] = 1.21 - 0.11 * stain
    data["Piece"][earth, :, 1] = 2.425
    data["Piece"][mask] = np.stack([np.ones_like(coat), 2.0 + 0.98 * coat], -1)
    sandstone = mat == CUT
    data["Wear"][sandstone, :, 0] = 0.49
    data["Piece"][sandstone, :, 0] = (
        0.744 + 0.045 * np.sin(data["xyz"][sandstone, :, 0].mean(axis=1) * 26)[:, None]
    )
    data["Piece"][sandstone, :, 1] = 2.61
    # Горизонтальные швы не меняют высоту при переходе между стенами.
    a, c, e = data["xyz"][mask].transpose(1, 0, 2)
    n = np.cross(c - a, e - a)
    for i, axis in enumerate((y, x)):
        upright = (np.abs(n[:, i]) > 1.0e-7) & (np.abs(n[:, 2]) < 1.0e-7)
        data["Metres"][np.flatnonzero(mask)[upright]] = np.stack([axis[upright], z[upright]], -1)
    np.savez(path, **data)


def main(out):
    def ground(x, y):
        return at([earth], b.world(x, y)) - b.origin[2]

    earth = floor(out.parent / "road/Hafner.glb")
    samples = []
    for x, w, z, _ in [b.main, b.service]:
        lo = z - (0.056 if not z else 0.036)
        rises = [
            round(1000 * (lo - 0.014 * (1 - abs(q * 2 / w)) - ground(x + q, -0.552)), 1)
            for q in np.linspace(-w / 2, w / 2, 17)
        ]
        print("rise", min(rises), max(rises))
        assert min(rises) > 0 and max(rises) < 90
        samples.append(rises)
    spec = dict(
        asset=b.key,
        width=b.width,
        depth=D,
        eave=E,
        height=b.peak(),
        jetty=0,
        barrel=[7.8, -0.443, ground(7.8, -0.443) - 0.015],
        rises=samples,
        relief=dict(
            post=[-5.2, 4.59],
            upper=[-5.2, 6.21, -0.13],
            plate=[-5.2, 4.07],
            edge=[0.106, 4.73],
            core=[0.48, 4.71],
            rail=[-3.79, H + 0.953],
            frame=[-4.302, H + 1.41, -0.14],
            sill=[-3.8, H + 1.051],
            bar=[-3.79, H + 1.449],
            pane=[-3.634, H + 1.472],
        ),
    )
    (out / "Oberbad.json").write_text(json.dumps(spec, indent=2) + "\n")
    for lod in range(3):
        m = Timber(lod, "house_Oberbad")
        build(m)
        firewood(m, ground)
        soaked(m, ground)
        path = out / f"Oberbad{lod}.npz"
        m.save(path, m.weather)
        surface(path, lod)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
