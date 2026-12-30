"""K5. Местный X идёт с юга на север, Y от погоста к заднему щипцу."""

import sys, json
from pathlib import Path
from math import pi, cos, sin
from random import Random
import numpy as np
from shapely import LineString, Polygon, box, union_all, segmentize

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "buergerhaeuser/konstruktor"), str(HERE.parent / "steinhaus_k4")]
import houses
from frame import Mesh, Plane, OAK, BOARD, IRON, STONE, X, Y, Z, unit
from houses import Plot, Wall, Joists
from joinery import door, shutter
from stone import cover, front

ID = "house_-438_-956"
row = next(
    r for r in json.loads((HERE.parent / "haeuser/stadt.json").read_text())["buildings"] if r["id"] == ID
)
outline = np.array(row["outline"])[[1, 0, 3, 2]]
eave, peak, thick, deck = 4.32, 8.65, 0.84, 3.18
houses.EAVE = eave
base = Plot(dict(row, depth=np.linalg.norm(outline[2] - outline[1])), outline)
base.pitch, base.jet, base.rope = 1.32, 0, True
xy = base.xy
camera = (np.array([-27.5, -103.5]) - base.origin) @ base.axes
edges = np.roll(xy, -1, axis=0) - xy
length = np.linalg.norm(edges, axis=1)
origin = np.c_[xy + edges / 2, np.zeros(4)]
axes = np.c_[unit(edges), np.zeros(4)]
normals = np.cross(Z, axes)
mesh = Mesh(0, ID)
mesh.clean_cut = True
rng = Random(row["seed"])
CUT = "Limestone"
RENDER = "Clay"
TRACES = json.loads((HERE / "traces.json").read_text())

# Старые гнёзда на уровне пола разобранного верхнего жилья.
pockets = [-2.38, -0.48, 0.33, 1.29, 2.27]
openings = [
    [
        ("A", "fill", -1.38, 0.94, 2.68, 4.52, "до 1322 → 1347", "дверь наверх"),
        ("B", "door", 0, 1.004, 0, 2.034, "1347 / 1491", "вход в сени"),
        ("C", "slit", 0.24, 0.21, 5.97, 6.65, "1469", "чердак"),
    ],
    [
        ("J", "arch", -3.58, 2.21, 0.11, 2.16, "до 1322 → 1469", "арка подклета"),
        ("K", "grille", -3.76, 0.46, 0.88, 1.43, "1469", "свет в подклете"),
        ("L", "shutter", 0.57, 0.61, 1.37, 2.06, "1389", "общая комната"),
        ("M", "shutter", 4.49, 0.46, 1.54, 2.16, "1347", "кладовая"),
    ],
    [
        ("G", "slit", 1.46, 0.22, 1.62, 2.23, "до 1322", "кладовая"),
        ("H", "slit", 0.34, 0.27, 5.04, 5.52, "1469", "чердак"),
    ],
    [
        ("D", "shutter", 4.41, 0.63, 1.13, 1.98, "1347", "свет в сенях"),
        ("E", "shutter", -0.37, 0.78, 1.02, 1.96, "1389", "общая комната"),
        ("F", "shutter", -3.42, 0.51, 1.43, 2.11, "1347", "камора"),
    ],
]


def profile(i):
    ends = [(-length[i] / 2, eave), (length[i] / 2, eave)]
    if not i % 2:
        x, y, _ = origin[i]
        dx, dy, _ = axes[i]
        ends.insert(1, ((base.m * y - x) / (dx - base.m * dy), peak))
    return ends


class Bond(Wall):
    def point(self, x, z, d):
        if d < 0:
            for a, k in zip(self.limits, self.slopes):
                if abs(a - x) < 1e-7:
                    x += d * k
        return super().point(x, z, d)


def block(p, k, shape, d=-0.014):
    if k == "Bhead":
        p.solid(k, OAK, shape, -0.041, thick, grain=(1, 0), tone=0.855)
    elif k.startswith("wedge"):
        # У каждого клина отдельная постель, затёртая почти до лица.
        prior = mesh.part
        mesh.part = "Voussoirs"
        u, h = shape.centroid.coords[0]
        p.solid(
            k,
            STONE,
            shape.buffer(-0.004, join_style=2),
            d,
            0.013,
            grain=(u + 3.58, max(0.005, h - 1.055)),
            tone=rng.uniform(0.695, 0.925),
        )
        p.solid(k + "joint", STONE, shape, 0.007, thick)
        mesh.part = prior
    elif k.startswith(("A", "B")):
        prior = mesh.part
        mesh.part = "Jamb"
        p.solid(k + "joint", STONE, shape, 0.016, thick)
        # Сколы с двух углов торца. Глубокий косяк уходит в стену.
        a, l, b, h = shape.bounds
        f = rng.uniform(0.015, 0.043)
        face = Polygon(
            [
                (a + 0.003, l + 0.005),
                (b - f, l + 0.004),
                (b - 0.002, l + f),
                (b - 0.004, h - 0.005),
                (a + f, h - 0.004),
                (a + 0.004, h - f),
            ]
        )
        p.solid(k, STONE, face, d - 0.014, 0.019, tone=rng.uniform(0.695, 0.94))
        mesh.part = prior
    else:
        p.solid(k, CUT, shape, d, thick, tone=rng.uniform(0.715, 0.895))


def patch(p, g, d, key):
    prior = mesh.part
    mesh.part = key
    core = segmentize(g.buffer(-0.03, join_style=2), 0.105)

    def edge(r):
        return [
            (x + rng.uniform(-0.015, 0.015), z + rng.uniform(-0.017, 0.017))
            for x, z in list(r.coords)[:-1]
        ]

    inner = Polygon(edge(core.exterior), [edge(r) for r in core.interiors])
    assert g.contains(inner) and inner.is_valid
    p.solid("fill", STONE, g, d, thick)
    p.solid("joint", CUT, g.difference(inner), d - 0.004, None, tone=1.06)
    mesh.part = prior


def arc(op, extra=0):
    _, _, x, w, l, h, *_ = op
    r = w / 2 + extra
    spring = h - w / 2
    pts = [(x - r, l)]
    for j in range(1, 4):
        pts.append((x - r, l + (spring - l) * j / 4))
    rub = Random(1320)
    for j, a in enumerate(np.linspace(0, pi, 30)):
        radius = r + (rub.uniform(-0.068, 0.104) if extra else rub.uniform(-0.02, 0.02))
        a += rub.uniform(-0.028, 0.028) if j not in (0, 29) else 0
        pts.append((x - radius * cos(a), spring + radius * sin(a)))
    for j in range(1, 5):
        pts.append((x + r, spring - (spring - l) * j / 4))
    return pts


def aperture(p, op):
    k, kind, x, w, l, h, *_ = op
    if kind == "arch":
        ring, wide = arc(op), arc(op, 0.208)
        for j in range(len(ring) - 1):
            block(
                p,
                "wedge" + str(j),
                Polygon([ring[j], wide[j], wide[j + 1], ring[j + 1]]),
                rng.uniform(-0.041, -0.007),
            )
        prior = mesh.part
        mesh.part = "Infill1469"
        hole = aperture(p, openings[1][1])
        mesh.part = prior
        assert Polygon(ring).contains(hole)
        patch(p, Polygon(ring).difference(hole), 0.061, "Infill1469")
        return Polygon(wide)
    a, b = x - w / 2, x + w / 2
    r = 0.18 if kind in ("door", "fill") else 0.105 if kind != "slit" else 0.082
    inset = 0.044 if k == "K" else 0
    for u in (a - r, b):
        n = max(1, round((h - l) / 0.47))
        cuts = [l] + [l + (h - l) * (j + rng.uniform(-0.17, 0.17)) / n for j in range(1, n)] + [h]
        for j, (z, z1) in enumerate(zip(cuts, cuts[1:])):
            block(p, k + str(u) + str(j), box(u, z, u + r, z1), inset - rng.uniform(0.009, 0.022))
    block(p, k + "head", box(a - r, h, b + r, h + r), inset - 0.019)
    block(
        p,
        k + "sill",
        box(a - r, l - r, b + r, l),
        -0.17 if k == "B" else 0 if k == "A" else inset - 0.046,
    )
    if kind == "fill":
        patch(p, box(a, l, b, h), 0.042, "Infill1347")
    elif kind == "door":
        q = Plane(mesh, k, p.point(0, 0, 0.064), p.u)
        door(q, k, a, b, l, h)
        for t in (a, b - 0.032):
            p.block("stop", OAK, t, t + 0.032, l, h, 0.081, 0.109, grain=(0, 1))
        p.block("lip", OAK, a + 0.032, b - 0.032, h - 0.032, h, 0.081, 0.109)
    else:
        # В первой прогулке дом закрыт. В глубине проёма остаётся тёмная доска.
        prior = mesh.part
        mesh.part = "Shadow"
        p.solid(k + "shade", BOARD, box(a, l, b, h), thick - 0.003, None, grain=(0, 1), tone=0.69)
        mesh.part = prior
        if kind == "grille":
            for j in (1, 2, 3):
                u = a + w * j / 4
                p.block(k + str(j), IRON, u - 0.014, u + 0.014, l, h, 0.143, 0.168, grain=(0, 1))
            p.block("rail", IRON, a, b, l + 0.243, l + 0.266, 0.12, 0.143)
        if kind == "shutter":
            # Коробка за щекой. На юг одна ставня раскрыта, на север обе закрыты.
            q = Plane(mesh, k, p.point(0, 0, 0.157 if k != "E" else 0.0), p.u)
            shutter(q, k, a, l + 0.008, h - 0.008, w - 0.005, 1, 122 if k == "E" else 0)
            for x1 in (a, b - 0.052):
                p.block(k + "liner", OAK, x1, x1 + 0.052, l, h, 0.168, 0.248, grain=(0, 1))
            if k == "E":
                for t in (x - 0.168, x + 0.143):
                    p.block("rod", OAK, t, t + 0.026, l, h, 0.219, 0.248, grain=(0, 1))
    return box(a - r, l - r, b + r, h + r)


def pocket(p, x):
    # Два гнезда ушли в тень, у трёх разная заделка в старом растворе.
    z = 2.416 + rng.uniform(-0.03, 0.026)
    a, b = x - rng.uniform(0.114, 0.152), x + rng.uniform(0.104, 0.128)
    h = z + rng.uniform(0.218, 0.264)
    prior = mesh.part
    empty = x in (pockets[0], pockets[3])
    mesh.part = "Socket" if empty else "Bedding"
    d = 0.173 if empty else 0.081
    p.solid("core", STONE, box(a, z, b, h), d, thick)
    if not empty:
        q = z + rng.uniform(0.064, 0.112)
        p.solid(
            "chip",
            CUT,
            Polygon([(a, z), (a + 0.01, q), (b - 0.043, q + 0.017), (b, z + 0.04), (b, z)]),
            rng.uniform(0.016, 0.052),
            d,
            tone=0.784,
        )
        top = Polygon([(a + 0.012, q + 0.021), (b - 0.014, q + 0.035), (b, h - 0.018), (a + 0.011, h)])
        p.solid("plug", STONE, top, rng.uniform(0.021, 0.046), d)
    mesh.part = prior
    return box(a, z, b, h)


def corners(p, i, half):
    # Один и тот же неправильно околотый камень заходит за угол.
    for sign in (-1, 1):
        rand = Random(871 + (i + (sign > 0)) % 4)
        l = -0.19
        prior = mesh.part
        mesh.part = "Chain"
        while l < eave - 0.001:
            h = min(eave, l + rand.uniform(0.245, 0.501))
            if eave - h < 0.11:
                h = eave
            w = rand.uniform(0.246, 0.533)
            d = rand.uniform(0.007, 0.019)
            t = rand.uniform(0.014, 0.064)
            shape = Polygon(
                [
                    (sign * (half - u), z)
                    for u, z in [
                        (0, l + 0.004),
                        (w, l + t),
                        (w - 0.035, h - 0.038),
                        (w - 0.11, h - 0.012),
                        (0, h - 0.003),
                    ]
                ]
            )
            p.solid("bond", STONE, shape, -d, 0.012)
            l = h
        mesh.part = prior


def coat(half, holes, step=1):
    values = np.array(TRACES["edge"])
    xs = np.linspace(-half + 0.026, half - 0.028, len(values))
    points = []
    for i in [*range(0, len(xs) - 1, step), len(xs) - 1]:
        u = xs[i]
        # Под подветренным концом свеса сохранилось больше затирки.
        z = 2.23 + 0.40 * cos((u + 3.7) * 0.69) + 0.15 * sin(3 * u) - (values[i] - 508) * 0.0046
        points.append((u, z))
    if step == 1:
        # Осыпающаяся тонкая кромка на крутых изломах.
        rand = Random(1422)
        jagged = []
        for a, b in zip(points, points[1:]):
            jagged.append(a)
            if abs(a[1] - b[1]) > 0.103:
                jagged.append(
                    (
                        (a[0] + b[0]) / 2 + rand.uniform(-0.021, 0.021),
                        (a[1] + b[1]) / 2 + rand.uniform(-0.075, 0.075),
                    )
                )
        points = [*jagged, points[-1]]
    g = Polygon([*points, (xs[-1], eave), (xs[0], eave)])
    return g.difference(union_all(holes).buffer(0.035, join_style=2))


def whitewash(p, g, lod):
    # Остаток извести на глине. Уцелела под свесом, ближе к земле только островки.
    prior = p.mesh.part
    p.mesh.part = "Wash"
    rand = Random(1391)
    left, bottom, right, top = g.bounds
    edge = []
    for i, t in enumerate(np.linspace(left + 0.008, right - 0.008, 126)):
        z = (
            3.478
            + 0.186 * sin(2.1 * t)
            + 0.271 * cos(0.71 * t + 0.7)
            + 0.073 * sin(5.42 * t)
            + rand.uniform(-0.193, 0.175)
        )
        edge.append((t, min(z, top - 0.014)))
    band = Polygon([*edge, (edge[-1][0], top - 0.004), (edge[0][0], top - 0.004)])
    islands = []
    for k in range(25):
        t = left + 0.41 + k * 0.526 + rand.uniform(-0.204, 0.208)
        low = 2.23 + 0.40 * cos((t + 3.7) * 0.69) + 0.15 * sin(3 * t)
        z = low + rand.uniform(-0.061, 0.273)
        w = rand.uniform(0.259, 0.737)
        h = rand.uniform(0.154, 0.413)
        pts = []
        for a in np.linspace(0, 2 * pi, 13)[:-1]:
            r = rand.uniform(0.41, 1.34)
            pts.append((t + w * r * cos(a), z + h * r * sin(a)))
        islands.append(Polygon(pts))
    shape = union_all([band, *islands]).intersection(g)
    shape = shape.simplify([0.023, 0.075, 0.207][lod])
    for part in shape.geoms:
        if part.area > [0.005, 0.046, 0.169][lod]:
            p.solid("wash", CUT if not lod else STONE, part, -0.017, None)
    p.mesh.part = prior


def plaster(p, half, holes):
    g = coat(half, holes)
    p.solid("lime", RENDER, g, -0.014, None)
    whitewash(p, g, 0)
    # Тонкие разрывы по рисунку пробы 800 × 263, от края к целому слою.
    prior = mesh.part
    mesh.part = "Fissure"
    for path in [
        [(65, 56), (77, 49), (77, 53), (83, 46), (83, 43)],
        [(84, 56), (83, 62), (88, 68)],
        [(173, 116), (186, 107), (182, 104), (189, 101), (184, 93)],
        [(300, 61), (307, 66), (312, 64), (319, 77), (326, 78), (329, 86)],
        [(332, 89), (336, 94), (340, 93), (345, 101)],
        [(302, 192), (308, 182), (306, 179), (311, 174)],
        [(595, 97), (602, 95), (602, 91), (613, 87), (614, 83), (628, 72)],
        [(615, 96), (614, 100), (623, 107), (620, 109), (628, 120)],
    ]:
        crack = (
            LineString([((u / 800 - 0.5) * 2 * half, 4.417 - v * 0.0101) for u, v in path])
            .buffer(0.0032, cap_style="flat", join_style="mitre")
            .intersection(g)
        )
        if crack.area > 1e-6:
            p.solid("split", STONE, crack, -0.019, None)
    mesh.part = prior
    # Отдельные островки в защищённых углублениях у края слоя.
    rand = Random(227)
    islands = []
    flint = Random(1322)
    for i in range(153):
        u = rand.uniform(-half + 0.2, half - 0.2)
        h = rand.uniform(1.29, 2.84)
        w = rand.uniform(0.017, 0.173)
        island = Polygon(
            [
                (u + w * a * flint.uniform(0.48, 1.42), h + w * b * flint.uniform(0.35, 1.26))
                for a, b in [
                    (-0.59, 0),
                    (-0.49, 0.28),
                    (0.066, 0.51),
                    (0.50, 0.25),
                    (0.38, -0.16),
                    (-0.23, -0.33),
                ]
            ]
        )
        if (
            g.distance(island) < 0.34
            and g.disjoint(island)
            and all(t.disjoint(island) for t in islands)
            and all(t.distance(island) > 0.049 for t in holes)
        ):
            islands.append(island)
            p.solid("fleck", RENDER, island, -0.008, None)


def threshold(target, lod):
    target.part = "Bench"
    p = Plane(target, "bench")
    wood = OAK if not lod else BOARD
    # Скамья из расколотой дубовой плахи на двух чурбаках.
    if not lod:
        seat = Polygon(
            [
                (0.871, 0.389),
                (0.9, 0.497),
                (1.43, 0.487),
                (2.14, 0.493),
                (2.597, 0.501),
                (2.62, 0.442),
                (2.593, 0.381),
                (1.44, 0.376),
            ]
        )
        p.solid("seat", wood, seat, -0.58, -0.16, tone=0.875)
        for x in (1.145, 2.32):
            q = Plane(target, "foot", right=X, up=Y)
            poly = Polygon(
                [(x + 0.138 * cos(a), -0.365 + 0.17 * sin(a)) for a in np.linspace(0, 2 * pi, 9)[:-1]]
            )
            q.solid("root", wood, poly, -0.395, 0.073, end=True, tone=0.812)
    else:
        p.block("seat", wood, 0.87, 2.62, 0.38, 0.49, -0.58, -0.16)
        for x in (1.145, 2.32):
            p.block("leg", wood, x - 0.14, x + 0.14, -0.066, 0.385, -0.53, -0.196, grain=(0, 1))
    if lod == 2:
        return
    target.part = "Path"
    # След на существующем грунте к погосту. Высоты по поверхности SM_Boden_Stadt.
    heights = [0, -0.0008, -0.0008, -0.0007, -0.0003, 0.0001, 0.0002, 0.0017, 0.0031, 0.0046, 0.0061]
    rand = Random(1491)
    prev = None
    for t in np.linspace(0.154, 10.112, 41 if not lod else 20):
        w = 0.48 + 0.071 * sin(t * 2.7) + 0.035 * cos(4.6 * t)
        u = 0.131 * sin(t * 1.12)
        z = np.interp(t, np.arange(11), heights) + 0.011
        pair = [np.array([u + sign * (w + rand.uniform(-0.065, 0.065)), -t, z]) for sign in [-1, 1]]
        if prev is not None:
            target.face("path", "Earth", [prev[0], pair[0], pair[1], prev[1]], Y)
        prev = pair


def soot_grid(p, skin, nx, nz):
    # Один и тот же след от щели до конька, вершины добавляем только в границах следа.
    xs = np.linspace(-0.94, 0.76, nx)
    zs = np.linspace(5.77, 8.52, nz)
    for a, b in zip(xs, xs[1:]):
        for l, h in zip(zs, zs[1:]):
            g = skin.intersection(box(a, l, b, h))
            if g.area > 1e-6:
                p.solid("plume", STONE, g, 0, None)
    return skin.difference(box(xs[0], zs[0], xs[-1], zs[-1]))


def masonry(i):
    mesh.part = "Wall" + str(i)
    half = length[i] / 2
    p = Bond(mesh, mesh.part, origin[i], axes[i]).bind(
        -half, half, [normals[i - 1], normals[(i + 1) % 4]], thick, (thick, thick)
    )
    face = Polygon([(-half, -1.56), (half, -1.56), *profile(i)[::-1]])
    holes = [aperture(p, op) for op in openings[i] if op[0] != "K"]
    if i == 0:
        holes.extend(pocket(p, x) for x in pockets)
    skin = face.difference(union_all(holes))
    assert abs(face.area - skin.area - sum(g.area for g in holes)) < 1e-6
    corners(p, i, half)
    if i == 1:
        plaster(p, half, holes)
    if i == 0:
        front(p, soot_grid(p, skin, 12, 15), i, half, -1.56, eave)
    else:
        front(p, skin, i, half, -1.56, eave)
    start = len(mesh.faces)
    p.solid("core", STONE, skin, 0.12, thick)
    # Не экспортируем дублирующее скрытое лицо под непрерывной наружной кладкой.
    mesh.faces[start:] = [
        f for f in mesh.faces[start:] if not np.allclose((f[2] - origin[i]) @ normals[i], 0.12)
    ]


pairs = np.linspace(0.52, 12.95, 15)


def framing():
    mesh.part = "Loft"
    deckplane = Plane(mesh, "deck", right=X, up=Y)
    room = Polygon(xy).buffer(-thick, join_style=2)
    deckplane.solid("floor", BOARD, room, 0, 0.12)
    opening = box(-1.92, 1.55, -0.77, 2.18)
    flue = box(0.21, pairs[5] + 0.15, 0.84, pairs[6] - 0.15)
    deckplane.solid("loft", BOARD, room.difference(opening).difference(flue), -deck, -deck + 0.044)
    ladder = Plane(mesh, "ladder")
    for x in (-1.71, -1.04):
        ladder.block("rail", OAK, x - 0.039, x + 0.039, 0, 3.68, 1.69, 1.78, grain=(0, 1))
    for z in np.arange(0.3, 3.18, 0.295):
        ladder.block("rung", OAK, -1.67, -1.08, z, z + 0.041, 1.705, 1.76)
    # Боковые кромки лаза опираются на два коротких обмена между соседними балками.
    rim = Plane(mesh, "rim", right=Y)
    for x in (-1.96, -0.73):
        rim.block(
            "side",
            OAK,
            pairs[1] + 0.095,
            pairs[2] - 0.095,
            deck - 0.236,
            deck - 0.044,
            -x - 0.04,
            -x + 0.04,
        )
    joist = Joists(mesh, base)
    for s in (-1, 1):
        axis = unit(np.array([base.k[s], 1.0, 0.0]))
        plane = Plane(mesh, "plate", np.array([s * (base.r - 0.41), 0.0, 0.0]), axis)
        plane.block("beam", OAK, 0.43, 13.04, 3.94, 4.14, -0.111, 0.111)
    for i, y in enumerate(pairs):
        mesh.part = "Loft"
        r = base.r
        joist.block(
            "floor" + str(i),
            OAK,
            -r + 0.31,
            r - 0.31,
            deck - 0.264,
            deck - 0.044,
            y - 0.095,
            y + 0.095,
            end=True,
        )
        mesh.part = "Truss"
        joist.block("tie" + str(i), OAK, -r + 0.08, r - 0.08, 4.14, eave, y - 0.09, y + 0.09, end=True)
        mid = y * base.m
        half = base.r + y * (base.k[1] - base.k[-1]) / 2
        q = Plane(mesh, "pair" + str(i))
        for s in [-1, 1]:
            x = mid + s * half
            slope = (peak - eave) / half
            shape = Polygon([(x, eave), (mid, peak), (mid, peak - 0.23), (x - s * 0.23 / slope, eave)])
            q.solid("rafter", OAK, shape, y - 0.068, y + 0.068, grain=(-s, slope))
        a, b = [half * (peak - 0.23 - z) / (peak - eave) for z in [6.24, 6.42]]
        q.solid(
            "collar",
            OAK,
            Polygon([(mid - a, 6.24), (mid + a, 6.24), (mid + b, 6.42), (mid - b, 6.42)]),
            y - 0.066,
            y + 0.066,
        )


def masonry_uv(data, stone):
    # Мелкий бут. Отдельные постели выгнуты, сохраняем общие UV на границах треугольников.
    use = stone & ~np.isin(data["part"], ["Infill1347", "Infill1469"])
    u, v = data["Metres"][use].transpose(2, 0, 1)
    data["Metres"][use] = np.stack(
        [
            u * 1.55 + 0.05 * np.sin(v * 4),
            v * 1.69 + 0.065 * np.sin(u * 2.3 + v * 0.93) + 0.022 * np.sin(u * 5.61 - v * 1.3),
        ],
        axis=2,
    )


def weather(data):
    x, y, z = data["xyz"].transpose(2, 0, 1)
    mat, part = data["mat"], data["part"]
    coat = mat == RENDER
    u = y[coat]
    v = z[coat]
    data["Metres"][coat] = np.stack([u * 0.899 + v * 0.214, v * 0.899 - u * 0.214], axis=2)
    data["Piece"][coat] = [1.206, 2.1]
    data["Wear"][coat, :, 0] = np.clip((3.21 - v) * 0.18, 0.024, 0.37)
    data["Wear"][coat, :, 2] = np.clip((2.87 - v) * 0.094, 0.008, 0.23)
    data["Wear"][coat, :, 3] = 0.875 + 0.121 * np.sin(1.37 * u + v * 0.45)
    wash = part == "Wash"
    data["Wear"][wash, :, 0] = np.clip(0.19 + 0.19 * np.sin(y[wash] * 2 + z[wash]), 0.06, 0.31)
    data["Wear"][wash, :, 2] = 0.102
    data["Wear"][wash, :, 3] = np.where(z[wash] > 3.48, 0.354, 0.583)
    data["Piece"][wash] = [1.065 if np.any(mat[wash] == CUT) else 1.131, 2.1]
    data["Metres"][wash] = np.stack([y[wash], z[wash]], axis=2)
    data["Wear"][part == "Fissure"] = [0.4, 0.38, 0.37, 0.75]
    data["Wear"][part == "Socket"] = [0.74, 0.942, 0.63, 0.914]
    data["Wear"][part == "Bedding"] = [0.32, 0.19, 0.28, 0.63]
    data["Wear"][part == "Shadow"] = [0.78, 0.975, 0.4, 0.92]
    data["Wear"][part == "Path"] = [0.34, 0.04, 0.12, 0.43]
    data["Wear"][part == "Bench"] = [0.19, 0.04, 0.11, 0.73]
    data["Wear"][part == "Voussoirs", :, 3] = 0.92
    # След копоти из пробы. Материал кладки непрерывен.
    stain = np.array(TRACES["soot"]) / 121.0
    mask = (y < 0.16) & (y > -0.12) & (z > 5.77) & (z < 8.52) & (x > -0.92) & (x < 0.74)
    s = x[mask]
    t = z[mask]
    rise = np.clip((t - 6.44) / 1.94, 0, 1)
    u = np.clip(np.rint((s + 0.91 - 0.403 * rise) * 11 / 1.7).astype(int), 0, 11)
    v = np.clip(np.rint((8.52 - t) * 14 / 2.38).astype(int), 0, 14)
    d = np.hypot(
        (s - 0.24 + 0.315 * rise + 0.045 * np.sin(11 * t)) * (3.92 - 0.85 * rise),
        np.maximum(0, 6.51 - t) * 2.65,
    )
    plume = (0.815 * stain[v, u] + 0.933 * np.exp(-d * d)) * (1.0 - 0.25 * rise)
    plume *= np.clip((t - 5.8) * 1.94, 0, 1) * (0.948 + 0.208 * np.sin(s * 26.0 + t * 13.9))
    data["Wear"][:, :, 1][mask] = np.clip(plume, 0, 0.996)


def distance(out, lod):
    target = Mesh(lod, ID)
    target.clean_cut = True
    far = lod == 2
    for i, ops in enumerate(openings):
        half = length[i] / 2
        p = Plane(target, "side" + str(i), origin[i], axes[i])
        face = Polygon([(-half, -1.56), (half, -1.56), *profile(i)[::-1]])
        holes = []
        for op in ops:
            k, kind, x, w, l, h, *_ = op
            if k == "K":
                continue
            a, b = x - w / 2, x + w / 2
            r = 0.15 if kind in ("door", "fill") else 0.094
            hole = box(a, l, b, h)
            frame = box(a - r, l - r, b + r, h + r)
            if kind == "arch":
                hole = Polygon(arc(op)).simplify(0.05)
                frame = Polygon(arc(op, 0.208)).simplify(0.075)
            if not far:
                target.part = "Rim"
                p.solid(k + "frame", STONE, frame.difference(hole), -0.018, 0.11)
            holes.append(hole if far else frame)
            target.part = "Wall" + str(i)
            if kind in ("arch", "fill"):
                if kind == "arch":
                    slot = box(-3.99, 0.88, -3.53, 1.43)
                    hole = hole.difference(slot)
                    target.part = "Shadow"
                    p.solid("eye", BOARD, slot, 0 if far else 0.072, None)
                target.part = "Infill1347" if k == "A" else "Infill1469"
                p.solid(k, STONE, hole, 0 if far else 0.041, None)
            else:
                if kind == "slit":
                    target.part = "Shadow"
                p.solid(k, BOARD, hole, 0 if far else 0.098, None, grain=(0, 1))
                if not far and kind == "door":
                    p.block("lintel", BOARD, a - 0.15, b + 0.15, h, h + 0.15, -0.037, -0.021)
        target.part = "Wall" + str(i)
        skin = face.difference(union_all(holes))
        if i == 1:
            g = coat(half, holes, 15 if far else 4).intersection(skin).simplify(0.089 if far else 0.027)
            target.part = "Render"
            p.solid("coat", RENDER, g, -0.014, None)
            whitewash(p, g, lod)
            target.part = "Wall1"
        if i == 0:
            skin = soot_grid(p, skin, 4 if far else 9, 6 if far else 12)
        p.solid("body", STONE, skin, 0, None)
    threshold(target, lod)
    uv = cover(target, base, eave, peak, np.eye(3), np.zeros(3))
    path = out / f"K5_{lod}.npz"
    target.save(path)
    with np.load(path) as arrays:
        data = dict(arrays)
    for i, coords in uv.items():
        data["Metres"][i] = coords
    stone = data["mat"] == STONE
    data["Piece"][stone] = [0.77, 2.1]
    masonry_uv(data, stone)
    data["Wear"][stone, :, 3] = 0.73
    h = data["xyz"][:, :, 2]
    wet = np.clip((0.65 - h) * 1.39, 0.0, 1.0)
    data["Wear"][stone, :, 0] = wet[stone] * 0.7
    data["Wear"][stone, :, 2] = wet[stone] * 0.62
    for name, gain in [("Infill1347", 1.14), ("Infill1469", 1.04), ("Rim", 0.87)]:
        use = data["part"] == name
        data["Piece"][use] = [gain, 2.1]
        data["Metres"][use] *= 1.6
    if far:
        # Три материала. Удалённые ставни и опоры затемнены в фактуре камня.
        wood = data["mat"] == BOARD
        data["mat"][wood] = STONE
        data["Piece"][wood] = [0.7, 2.1]
        data["Wear"][wood] = [0.46, 0.601, 0.11, 0.853]
    weather(data)
    np.savez(path, **data)


def build(out):
    for i in range(4):
        masonry(i)
    threshold(mesh, 0)
    framing()
    uv = cover(mesh, base, eave, peak, np.eye(3), np.zeros(3))
    path = out / "K5.npz"
    mesh.save(path)
    (out / "ages.json").write_text(
        json.dumps({key: row[key] for key in ("years", "means", "trade", "seed")})
    )
    with np.load(path) as arrays:
        data = dict(arrays)
    for i, coords in uv.items():
        data["Metres"][i] = coords
    for i, rec in enumerate(mesh.faces):
        if rec[1] == CUT:
            data["Piece"][i] = [rec[4], 2 + rec[5]]
            data["Metres"][i] += rec[7:9]
    x, y, z = data["xyz"].transpose(2, 0, 1)
    stone = data["mat"] == STONE
    data["Piece"][stone] = [0.77, 2.1]
    masonry_uv(data, stone)
    for i in np.flatnonzero(np.isin(data["part"], ["Voussoirs", "Jamb"])):
        rec = mesh.faces[i]
        data["Piece"][i] = [rec[4], 2.1]
        data["Metres"][i] = data["Metres"][i] * 0.685 + rec[7:9]
    data["Piece"][data["part"] == "Chain"] = [0.74, 2.1]
    wet = np.clip((0.56 + 0.127 * np.sin(3 * x + 4 * y) + 0.084 * np.cos(5 * y - 2 * x) - z) * 1.79, 0, 1)
    data["Wear"][stone, :, 0] = 0.71 * wet[stone]
    data["Wear"][stone, :, 2] = 0.6 * wet[stone]
    data["Wear"][stone, :, 3] = 0.73
    for part, tone, scale in [("Infill1347", 1.135, 1.59), ("Infill1469", 1.04, 1.82)]:
        k = stone & (data["part"] == part)
        data["Piece"][k] = [tone, 2.1]
        data["Metres"][k] = data["Metres"][k] * scale + [0.7, 1.34]
        data["Wear"][k, :, 3] = 0.42
    weather(data)
    np.savez(path, **data)
    np.save(out / "xy.npy", xy)
    for lod in (1, 2):
        distance(out, lod)
    print("Camera", camera, "plan", xy, "positions", pairs)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
