"""Двор 156. Сборка серой пробы. Тройки в порядке X, Z плана, высота над порогом."""

from route import *

sys.path.insert(0, str(i.ROOT / ".agents/skills/fachwerk-construction/scripts"))
from accept import load
import os, json, random
from collections import defaultdict

W = Path(sys.argv[1])
CITY = Path(sys.argv[2])
rng = random.Random(1501)
parts = defaultdict(list)
records = []
phase = 0


def group(name, gray, tri, col=True):
    parts[phase, name, gray, col].append(np.asarray(tri))


FACES = np.array(
    [
        [0, 1, 2],
        [0, 2, 3],
        [4, 6, 5],
        [4, 7, 6],
        [0, 5, 1],
        [0, 4, 5],
        [1, 6, 2],
        [1, 5, 6],
        [2, 7, 3],
        [2, 6, 7],
        [3, 4, 0],
        [3, 7, 4],
    ]
)
UP = np.array([0.0, 0.0, 1.0])


def pt(u, v, h):
    return np.r_[plan(u, v), h]


def beam(name, a, b, w, h, g=0.53, c=True, flat=False):
    a, b = map(np.asarray, (a, b))
    d = b - a
    d = d / np.linalg.norm(d)
    s = np.cross(d, UP) if abs(d[2]) < 0.99999 else np.r_[i.U, 0.0]
    s = s / np.linalg.norm(s)
    t = np.cross(s, d)
    if flat:
        t = UP
    points = np.array(
        [p + s * j * w / 2 + t * k * h / 2 for p in (a, b) for j, k in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    )
    if name == "Cover":
        # Падение доски меньше уклона ската, низ предыдущей ложится на следующую.
        points[:, 2] -= 0.121 * (points[:, :2] - (a[:2] + b[:2]) / 2) @ i.V
    group(name, g, points[FACES], c)
    if 1 <= phase <= 6 and g:
        records.append([phase, name, points.tolist()])


def bar(name, a, b, *args, **kw):
    beam(name, pt(*a), pt(*b), *args, **kw)


def post(u, v, l, h, w=0.18, name="Stud", g=0.54):
    bar(name, (u, v, l), (u, v, h), w, w, g)


def upright(x, z, h, w=0.16, g=0.52, name="Post"):
    beam(name, (x, z, GROUND), (x, z, GROUND + h), w, w, g)


def plank(name, a, b, y, h, w=0.18, t=0.042, g=0.56, c=False):
    bar(name, (a, y, h), (b, y, h), t, w, g, c)


def asset(name, l):
    return np.vstack([v for _, _, v, _, _ in load(CITY / (name + ".glb"), l)])[:, :, [0, 2, 1]]


def house():
    m = i.Inn(0, "house_" + i.LABEL)
    m.joinery = 1.113
    m.broad = m.clean_cut = m.guest_access = True
    m.paint = {}
    i.whole(m)
    i.passage(m)
    for role, material, v, *_ in m.faces:
        if role.startswith(("YardWing", "YardBolt")):
            continue
        t = v.copy()
        x, y = i.shape(t[:, 0], t[:, 1])
        t[:, :2] = i.ORIGIN + x[:, None] * i.U + y[:, None] * i.V
        group(
            "Inn",
            {
                "Oak_Old": 0.442,
                "Board": 0.52,
                "Iron": 0.26,
                "Dark": 0.2,
                "Lime": 0.83,
                "Tile": 0.59,
                "Glass": 0.33,
            }.get(material, 0.718),
            t[None],
            False,
        )
    i.collision(W)
    t = np.load(W / "Krone156_col.npy").reshape(-1, 12, 3, 3)
    t = t.reshape(-1, 3, 3)
    t[:, :, :2] = i.ORIGIN + t[:, :, 0, None] * i.U + t[:, :, 1, None] * i.V
    group("InnCollision", 0, t)
    for sign in (-1, 1):
        u = i.GATE + sign * 1.508
        for j in range(8):
            v = -0.49 - j * 0.193
            top = 2.32 + 0.676 * (1 - ((8 - j) / 8) ** 2)
            bar("Leaf", (u, v, 0.157), (u, v, top), 0.069, 0.19, 0.458 + j % 3 * 0.021)
        for h in (0.48, 1.26, 2.1):
            bar("Ledger", (u - 0.062 * sign, -0.402, h), (u - 0.062 * sign, -1.94, h), 0.062, 0.129, 0.39)
        bar("Bolt", (u - 0.107 * sign, -1.01, 1.28), (u - 0.107 * sign, -1.82, 1.28), 0.028, 0.051, 0.23)
        for v in [-1.23, -1.63]:
            bar("Hasp", (u - 0.118 * sign, v, 1.21), (u - 0.118 * sign, v, 1.36), 0.061, 0.043, 0.245)
        post(i.GATE + sign * 1.635, 0.226, 0, 0.58, 0.265, "Guard", 0.68)
    for row in json.loads((CITY / "manifest.json").read_text())["items"]:
        if row["asset"] not in ("Skillet", "Rein"):
            continue
        x, z, y = row["origin"]
        a, b = row["front"]
        t = asset(row["id"], 1)
        t[:, :, :2] = t[:, :, :2] @ np.array([[b, -a], [a, b]]) + [x, z]
        t[:, :, 2] += y - i.BASE
        group("Context", 0.675, t, False)


def gallery():
    global phase
    y = 0.97
    phase = 1
    for u in POSTS:
        post(u, y, GROUND - 0.11, 0.436, 0.326, "Foot", 0.71)
        post(u, y, 0.436, 3.239, 0.201, "Pier")
    phase = 2
    # Наружный прогон несёт свес концов лаг на 59 см.
    plank("Runner", -4.54, 4.59, y, 3.349, 0.22, 0.209, 0.486, True)
    plank("Ledger", -4.53, 4.53, 0.1, 3.349, 0.22, 0.19, 0.486, True)
    for u in [-i.R + 0.10, -0.975, 1.69, i.R - 0.10]:
        bar("Housing", (u, -0.091, 3.348), (u, 0.211, 3.348), 0.158, 0.131, 0.396)
    for j, u in enumerate(POSTS):
        for s in (-1, 1):
            if (j == 0 and s < 0) or (j == 4 and s > 0) or (j == 3 and s > 0) or (j == 4 and s < 0):
                continue
            w = 0.35 if (j, s) in [(1, 1), (2, -1)] else 0.58
            bar("Knee", (u + s * 0.082, y, 2.791), (u + s * w, y, 3.265), 0.117, 0.12, 0.476)
    for u in np.linspace(-4.46, 4.46, 15):
        bar("Joist", (u, 0, 3.541), (u, 1.614, 3.541), 0.138, 0.164, 0.53, False)
    phase = 3
    for j in range(8):
        v = 0.104 + j * 0.194
        plank("Deck", -4.571, 4.545, v, DECK - 0.0285, 0.057, 0.19, rng.uniform(0.52, 0.63), False)
    plank("Walk", -4.57, 4.545, 0.78, DECK - 0.037, 0.074, 1.56, 0, True)
    phase = 4
    pillars = [-4.418, -1.832, 0.41, 1.907, 3.47, 4.413]
    for j, u in enumerate(pillars):
        post(u, 1.45, DECK, 5.872, 0.139, "Upper", 0.474)
        for s in (-1, 1):
            if j + s < 0 or j + s >= len(pillars) or {j, j + s} == {3, 4}:
                continue
            bar("Brace", (u + s * 0.059, 1.45, 5.39), (u + s * 0.415, 1.45, 5.89), 0.103, 0.105, 0.48)
    plank("Plate", -4.575, 4.58, 1.45, 5.962, 0.18, 0.16, 0.464)
    plank("WallPlate", -4.575, 4.58, 0.082, 6.449, 0.149, 0.153, 0.464)
    phase = 5
    for j, (a, b) in enumerate(zip(pillars, pillars[1:])):
        if j == 3:
            continue
        for k in range(4):
            width = (0.191, 0.225, 0.181, 0.214)[(k + j) % 4]
            h = (
                DECK
                + 0.048
                + sum((0.191, 0.225, 0.181, 0.214)[(l + j) % 4] + 0.026 for l in range(k))
                + width / 2
            )
            mid = (a + b) / 2
            sag = rng.uniform(-0.041, -0.015)
            g = 0.723 if (j, k) == (1, 2) else rng.uniform(0.5, 0.608)
            for x1, x2, z1, z2 in [(a + 0.07, mid, h, h + sag), (mid, b - 0.07, h + sag, h + 0.006)]:
                bar("Parapet", (x1, 1.451, z1), (x2, 1.451, z2), 0.045, width, g)
        plank("Rail", a + 0.07, b - 0.07, 1.45, DECK + 1.01, 0.093, 0.132, 0.426, True)
    for u in [-4.418, 4.413]:
        for k in range(4):
            width = (0.191, 0.225, 0.181, 0.214)[(k + j) % 4]
            h = (
                DECK
                + 0.048
                + sum((0.191, 0.225, 0.181, 0.214)[(l + j) % 4] + 0.026 for l in range(k))
                + width / 2
            )
            bar("Side", (u, 0, h), (u, 1.385, h), 0.055, 0.212, 0.53)
    # Две наклонные тетивы, нижний торец на камне. Скрытый пандус только для шага.
    for u in STAIR:
        post(u, LIP + RUN - 0.046, GROUND - 0.07, GROUND + 0.164, 0.263, "Shoe", 0.71)
        bar(
            "String",
            (u, LIP, DECK - 0.132),
            (u, LIP + RUN - 0.044, GROUND + 0.16),
            0.132,
            0.241,
            0.494,
            False,
            True,
        )
        for t in (0, 0.485, 1):
            v = LIP + t * RUN
            z = DECK - t * RISE
            post(u, v, z - 0.07, z + 1, 0.116, "Newel")
        for h in (0.392, 0.95):
            bar("Handrail", (u, LIP, DECK + h), (u, LIP + RUN, GROUND + h), 0.109, 0.097, 0.481)
        bar("GuardRamp", (u, LIP, DECK + 0.424), (u, LIP + RUN, GROUND + 0.424), 0.093, 1.0, 0, True, True)
    for j in range(20):
        v = LIP + RUN * (j + 0.5) / 20
        h = DECK - (j + 1) * RISE / 21
        plank("Tread", 2.063, 3.317, v, h - 0.033, 0.066, 0.273, 0.611, False)
    bar("Ramp", (2.69, LIP, DECK - 0.074), (2.69, LIP + RUN, GROUND - 0.074), 1.29, 0.148, 0, True, True)
    phase = 6
    # От пристенного бруса до прогона 1,37 м. Под окном остаётся 12 см на отлив.
    for u in np.linspace(-4.469, 4.469, 15):
        bar("Rafter", (u, 0.035, 6.623), (u, 1.904, 5.964), 0.11, 0.144, 0.51, False)
    for j in range(10):
        v = 0.026 + j * 0.19
        bar(
            "Cover",
            (-4.629, v, 6.712 - 0.3526 * v),
            (4.629, v, 6.712 - 0.3526 * v),
            0.228,
            0.044,
            0.604 - j % 2 * 0.017,
            False,
        )
    plank("Flashing", -4.635, 4.635, 0.031, 6.779, 0.15, 0.062, 0.46, False)
    phase = 0


SLOPE = m.tan(m.radians(32))
RIDGE = 31.805
# Земля под восточной стойкой выше порога, плоскость кровли одна на пять мест.
LIFT = 0.156
EAVES = 2.945 + LIFT
PEAK = EAVES + 2.555 * SLOPE


def shed():
    for x in np.arange(30.5, 46, 3):
        for z in [29.25, 34.36]:
            upright(x, z, 2.52 + LIFT, 0.18)
            for s in (-1, 1):
                if 30 < x + s < 46:
                    beam(
                        "Prop",
                        (x + s * 0.065, z, GROUND + LIFT + 2.161),
                        (x + s * 0.449, z, GROUND + LIFT + 2.524),
                        0.112,
                        0.105,
                        0.48,
                    )
        beam("Collar", (x, 29.095, 2.799 + LIFT), (x, 34.515, 2.799 + LIFT), 0.16, 0.124, 0.476, False)
        beam("Tie", (x, 30.601, 3.717 + LIFT), (x, 33.009, 3.717 + LIFT), 0.127, 0.128, 0.522, False)
    for x in np.linspace(30.5, 45.5, 21):
        for s in (-1, 1):
            beam(
                "Pitch",
                (x, RIDGE, PEAK),
                (x, RIDGE + s * 3.108, PEAK - 3.108 * SLOPE),
                0.123,
                0.152,
                0.506,
                False,
            )
    for z in (29.25, 34.36):
        beam("Plate", (30.32, z, 2.742 + LIFT), (45.68, z, 2.742 + LIFT), 0.231, 0.192, 0.477, False)
    for s in (-1, 1):
        for j in range(16):
            z = RIDGE + s * 0.196 * (j + 0.5)
            h = PEAK + 0.122 - SLOPE * abs(z - RIDGE)
            beam("Shingle", (30.193, z, h), (45.807, z, h), 0.206, 0.056, 0.582 + 0.03 * (j % 3), False)
    beam("Ridge", (30.164, RIDGE, PEAK + 0.136), (45.836, RIDGE, PEAK + 0.136), 0.157, 0.101, 0.48, False)
    for j in range(14):
        z = 29.25 + j * 0.36
        upright(30.48, z, 1.35, 0.094, 0.502)
    for h in (0.56, 1.27):
        beam("Tether", (30.48, 29.24, h), (30.48, 34.36, h), 0.114, 0.119, 0.473)
    for x in [30.31, 30.70]:
        beam("Manger", (x, 30.13, 0.77), (x, 33.42, 0.77), 0.082, 0.406, 0.613)
    for j in range(12):
        z = 30.12 + j * 0.29
        beam("Hayrack", (30.65, z, 0.81), (30.46, z, 1.63), 0.042, 0.061, 0.476)
    beam("Hayrack", (30.46, 30.1, 1.63), (30.46, 33.39, 1.63), 0.082, 0.062, 0.5)
    for x in [37.68, 40.44]:
        beam("Trough", (x, 46.94, 0.425), (x, 47.73, 0.425), 0.12, 0.566, 0.526)
    for z in [46.992, 47.677]:
        beam("Trough", (37.74, z, 0.425), (40.38, z, 0.425), 0.106, 0.565, 0.587)
    beam("Water", (37.74, 47.34, 0.523), (40.38, 47.34, 0.523), 0.56, 0.04, 0.37, False)
    wagon = asset("gear_wagon", 0)
    for x in PARKED:
        t = wagon.copy()
        t[:, :, :2] = wagon[:, :, [1, 0]] * [1, -1] + [x, 33.79 - 1.12]
        t[:, :, 2] += GROUND
        group("Wagon", 0.463, t, False)
        beam("Box", (x, 30.97, 1.08), (x, 34.36, 1.08), 2.06, 1.91, 0)
        beam("Pole", (x, 28.17, 0.92), (x, 31.04, 0.92), 0.46, 0.44, 0)


def fence(a, b, gate=False):
    a, b = np.array(a), np.array(b)
    span = np.linalg.norm(a - b)
    n = m.ceil(span / 0.198)
    for p in np.linspace(a, b, m.ceil(span / 2) + 1):
        upright(*p, 1.56, 0.119, 0.432)
    for h in [0.446, 1.327]:
        beam("Fence", np.r_[a, h], np.r_[b, h], 0.094, 0.083, 0.46)
    for j in range(n):
        p = a + (b - a) * (j + 0.5) / n
        t = np.r_[(b - a) * 0.474 / n, 0]
        center = np.r_[p, 0.84 + rng.uniform(-0.041, 0.067)]
        beam(
            "Wicket" if gate else "Fence",
            center - t,
            center + t,
            0.042,
            1.468,
            rng.uniform(0.444, 0.527) if gate else rng.uniform(0.536, 0.659),
        )
    if gate:
        beam("Diagonal", np.r_[a, 0.44] + [0.065, 0, 0], np.r_[b, 1.32] + [0.065, 0, 0], 0.07, 0.103, 0.415)


FENCE = [
    ((30.14, 36.98), (30.14, 27.34)),
    ((30.14, 27.34), (45.8, 27.34)),
    ((45.8, 27.34), (45.8, 43.32)),
    ((45.8, 43.32), (42.7, 43.32)),
    ((42.7, 43.32), (43.32, 49.12)),
    ((43.32, 49.12), (34.18, 50.43)),
    ((34.18, 50.43), (33.72, 51.29)),
    ((33.72, 51.29), (26.53, 50.34)),
    ((30.14, 36.98), (29.72, 38.04)),
    ((29.72, 38.04), (29.55, 39.16)),
    ((29.55, 39.16), (29.51, 40.68)),
]


def yard():
    # Непрерывная отметка от крайней доски. Дворовая часть не заходит внутрь проезда.
    soil = PLOT.union(rect(i.L, i.H, -0.445, 0.061))
    cells = sh.get_parts(sh.constrained_delaunay_triangles(soil))
    xy = sh.get_coordinates(cells).reshape(-1, 4, 2)[:, :3]
    group("Earth", 0.551, np.dstack([xy, np.full(xy.shape[:2], GROUND)]))
    group(
        "Backdrop",
        0.763,
        np.array(
            [
                [[0, 18, -0.22], [60, 18, -0.22], [60, 65, -0.22]],
                [[60, 65, -0.22], [0, 65, -0.22], [0, 18, -0.22]],
            ]
        ),
        False,
    )
    for a, b in FENCE:
        fence(a, b, a[1] == 38.04)
    for j in range(3):
        for k, name in enumerate(["gruen_bean", "gruen_onion"]):
            t = asset(name, 1)
            t[:, :, :2] = t[:, :, [1, 0]] * [-1, 1] @ np.array([[0.982, 0.187], [-0.187, 0.982]]) + [
                27.25 - 2.46 * j,
                37.91 - 0.47 * j + 1.24 * k,
            ]
            t[:, :, 2] += GROUND
            group("Garden", 0.456, t, False)
    tuft = asset("gruen_tuft", 0)
    for j in range(56):
        x = rng.uniform(34.15, 41.25)
        group("Weeds", 0.429, tuft + [x, 50.2 - 0.143 * (x - 34.15) - rng.uniform(0.02, 0.21), GROUND], False)
    # Скамья для снятия сапог вдоль наружной тетивы.
    plank("Seat", 3.744, 4.211, 3.58, 0.565, 0.081, 1.766, 0.54, True)
    for v in (2.897, 4.201):
        plank("Leg", 3.793, 4.175, v, 0.33, 0.417, 0.108, 0.48, True)
    for fixture in YARD["fixtures"]:
        x, z = fixture["at"]
        match fixture["type"]:
            case "work_inn_crown":
                for a in [-0.58, 0.58]:
                    for b in [-0.24, 0.24]:
                        upright(x + a, z + b, 0.799, 0.091)
                beam("Bench", (x - 0.78, z, 0.973), (x + 0.78, z, 0.973), 0.726, 0.105, 0.55)
            case "privy":
                for a in [-0.49, 0.49]:
                    beam("Privy", (x + a, z - 0.471, 1.22), (x + a, z + 0.475, 1.22), 0.068, 2.19, 0.51)
                for j in range(6):
                    upright(x - 0.416 + j * 0.166, z - 0.458, 2.11, 0.154, 0.55)
                beam("Cap", (x, z - 0.571, 2.28), (x, z + 0.571, 2.47), 1.236, 0.091, 0.47)
            case "firewood":
                for j in range(6):
                    for k in range(6 - j // 2):
                        v = z - 0.343 + k * 0.129
                        beam(
                            "Billet",
                            (x - 0.327, v, 0.203 + 0.115 * j),
                            (x + rng.uniform(0.24, 0.38), v, 0.203 + 0.115 * j),
                            0.115,
                            0.11,
                            rng.uniform(0.441, 0.591),
                        )
            case "dung":
                for r in [0.74, 0.52, 0.33]:
                    beam(
                        "Heap",
                        (x - r * 0.72, z, 0.25 + 0.65 * (0.74 - r)),
                        (x + r * 0.72, z, 0.25 + 0.65 * (0.74 - r)),
                        r * 1.42,
                        0.29,
                        0.357,
                    )


def run():
    house()
    gallery()
    shed()
    yard()
    tracks = sample()
    # Низкие предметы на пути, включая запоры и тумбы. У поставленных
    # возов своя проверка по широкой огибающей из spec.py.
    low = []
    for (_, key, g, c), vs in parts.items():
        if not c or key in ("Earth", "Box", "Pole", "InnCollision"):
            continue
        f = np.vstack(vs)
        for t in f.reshape(-1, 12, 3, 3):
            pts = t.reshape(-1, 3)
            if pts[:, 2].min() < 2.21:
                low.append(sh.MultiPoint(pts[:, :2]).convex_hull)
    barrier = sh.union_all(low)
    for d, q in tracks.items():
        gap = min(sh.distance(t, barrier).min() for t in bodies(q))
        print("actual", d, gap)
        assert gap > 0.025
    return tracks


def study(tracks):
    # В серой пробе пока только место замятой ногами земли и край лужи.
    for j in range(3):
        radii = np.array([2.11 - 0.395 * j, 0.98 - 0.19 * j])
        rim = np.array(
            [
                [39.0, 47.02] + radii * [m.cos(a), m.sin(a)] * rng.uniform(0.83, 1.08)
                for a in np.arange(32) * m.tau / 32
            ]
        )
        for a, b in zip(rim, np.roll(rim, 1, axis=0)):
            pts = np.array([[39.0, 47.02], a, b])
            group("Mud", 0.481 - 0.041 * j, np.c_[pts, [GROUND + 0.006 + j * 0.004] * 3][None], False)
    for dest in (38, 44):
        p = tracks[dest][::9]
        for sign in (-1, 1):
            t = p[:, :2] + np.column_stack([-np.sin(p[:, 2]), np.cos(p[:, 2])]) * (sign * 0.79)
            for a, b in zip(t, t[1:]):
                if a[0] > 29.5 and np.linalg.norm(a - b) > 0.001:
                    beam(
                        "Rut",
                        np.r_[a, GROUND - 0.008],
                        np.r_[b, GROUND - 0.008],
                        rng.uniform(0.067, 0.119),
                        0.024,
                        rng.choice([0.453, 0.47, 0.488]),
                        False,
                    )
    with (W / "form.bin").open("wb") as f:
        rows = []
        for (stage, key, g, c), vs in parts.items():
            t = np.concatenate(vs)
            t[:, :, [1, 2]] = t[:, :, [2, 1]]
            rows.append([stage, key, g, c, len(t) * 3])
            t.astype("<f4").tofile(f)
    (W / "form.json").write_text(json.dumps(rows))
    (W / "members.json").write_text(json.dumps(records))
    print(
        "gallery",
        len(records),
        "yard triangles",
        sum(n for _, key, g, c, n in rows if g and key not in ("Context", "Inn", "Backdrop")) // 3,
    )
    (W / "walk.json").write_text(
        json.dumps(
            [
                pt(u, v, h).tolist()
                for u, v, h in [
                    (2.69, 7.53, GROUND),
                    (2.69, LIP, DECK),
                    (2.69, 0.706, DECK),
                    (-3.717, 0.706, DECK),
                    (-3.717, 2.31, DECK),
                    (i.GATE, -4, 0.099),
                    (i.GATE, 4, GROUND),
                ]
            ]
        )
    )


if __name__ == "__main__":
    study(run())
