"""Места 3 и 4. Исходные узлы с обмера 27 декабря, привязка по контуру города."""

import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
RELIEF = HERE.parent / "buergerhaeuser/relief"
sys.path.insert(0, str(RELIEF))
from quarter import source
from approach import entrance, roads, LANE_ROADS, surfaces, at
from finish import Timber
from section import Plane, Frame, X, Y, Z, OAK, LIME, STONE, TILE, BOARD, IRON, box, Polygon
from section import wall, door, peg
from frame_finish import upper, bounds, braces
from bench_finish import shop

FORGE_SHIFT = -1.60
SMITH = "Smithy"


def survey(key, out, city, parts):
    smith = key == SMITH
    book, base, ground = source()
    b = book["house_895_374" if smith else "house_1030_448"]
    s = {
        k: b[k]
        for k in (
            "id",
            "plot",
            "years",
            "seed",
            "trade",
            "means",
            "roof",
            "base",
            "frame_type",
            "floors",
            "form",
            "street_card",
            "front",
            "door",
            "drive",
        )
    }
    pts = np.array(b["outline"], float)
    org = pts[:2].mean(0)
    x = pts[1] - pts[0]
    x /= np.linalg.norm(x)
    axes = np.column_stack((x, [x[1], -x[0]]))
    if (pts[2] - org) @ axes[:, 1] < 0:
        axes *= -1
        pts = pts[[1, 0, 3, 2]]
    corners = (pts - org) @ axes
    r, depth = corners[1, 0], corners[2:, 1].mean()
    assert base.lookup(pts.mean(0)) == "SM_" + b["label"]
    for row, path in zip(
        json.loads((HERE.parent / "strassen" / LANE_ROADS[b["street_card"]] / "city.json").read_text()),
        roads(out.parent, b["street_card"]),
        strict=True,
    ):
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            path.symlink_to((city / (row["id"] + ".glb")).resolve(strict=True))
    drive = (np.array(b["drive"]["path"]) - org) @ axes
    assert b["drive"]["through"] == b["id"] and b["drive"]["width"] == 2.8
    gate = np.interp([0, depth], drive[:, 1], drive[:, 0])
    # До двора держим и прямую для длинного воза. У колёсника левая щека
    # раскрывается вместе с последним изломом дороги, правая остаётся прямой.
    straight = gate[0] + depth * np.diff(drive[:2, 0])[0] / np.diff(drive[:2, 1])[0]
    cuts = [[gate[0] - 1.435, gate[0] + 1.435], [gate[1] - 1.446, straight + 1.435]]
    off = gate[0] + 2.49 if smith else 0.35
    s.update(
        asset=key,
        scene=key,
        source=f"art/buergerhaeuser/relief/{key}.blend",
        kind="special",
        status="trial",
        freeze=True,
        previous=b["label"],
        new_plot=True,
        layout="workshop",
        anchors=["ANCHOR_place__" + b["trade"]],
        lane=True,
        replaces=[pts.mean(0).tolist()],
        origin=[*org, float(ground.height(org))],
        street=(org - axes[:, 1] * 1.60).tolist(),
        corners=corners.tolist(),
        width=2 * r,
        depth=depth,
        datum=3.21,
        eave=6.1,
        jetty=0.0,
        height=10.95 if smith else 11.4,
        offset=off,
        door_fraction=off / (2 * r),
        entry=[off - 0.47, off + 0.47],
        oak_finish="natural",
        house_tone=0.26 if smith else 0.38,
        passage=cuts,
        axes=drive.tolist(),
        frame_parts=len(parts),
    )
    if smith:
        # Дым из настоящего отверстия трубы. Тот же якорь, что у каменных домов.
        s["anchors"].append("ANCHOR_smoke__hearth")
        mid = np.mean([bounds(parts, f"Coping{i}").mean(0) for i in range(4)], axis=0)
        mid[0] += FORGE_SHIFT
        mid[2] = bounds(parts, "Coping0")[1, 2]
        s["flue"] = mapped(s, mid).tolist()
    entrance(s, axes, out.parent, ground)
    print(key, "portals", cuts, "step", s["step"], "rise", min(s["approach_mm"]), max(s["approach_mm"]))

    return s


def mapped(s, xyz):
    # Передняя грань остаётся неподвижна. Косина участка набирается по глубине.
    q = np.array(xyz, float)
    u = q[..., 0] / s["width"] + 0.5
    t = np.maximum(0, q[..., 1]) / s["depth"]
    a, b = np.array(s["corners"])[[3, 2]]
    q[..., :2] += t[..., None] * (
        a + u[..., None] * (b - a) - np.stack([q[..., 0], np.full_like(u, s["depth"])], axis=-1)
    )
    return q


def portal(s, rear):
    l, h = s["passage"][rear]
    if rear:
        a, b = np.array(s["corners"])[[3, 2], 0]
        l, h = (np.array([l, h]) - a) * s["width"] / (b - a) - s["width"] * 0.5
    return l, h


def member(m, name, item, move, lift=0):
    role, stage, points, faces = item
    v = move(np.asarray(points, float))
    if lift:
        v[:, 2] += lift
    mat = {"iron": IRON, "cut": "Limestone", "stone": STONE, "shaft": STONE}.get(role, OAK)
    if name in ("FireLeft", "FireRight", "FireBack"):
        mat = "Limestone"
    if name.startswith("Gate") and "Arch" in name and not m.lod:
        mat = "Ashlar"
    if name.startswith(("Gate", "Fire")) and "Arch" in name:
        outside = v[:, 1].max() if name.startswith("Gate1") else v[:, 1].min()
        v[v[:, 1] == outside, 1] += (1 if outside > 2 else -1) * (0.012 + 0.004 * (int(name[-2:]) % 3))

    # Длинная ось заготовки, в том числе у подкоса или ноги козел.
    grain = np.linalg.svd(v - v.mean(0), full_matrices=False)[2][0]
    triangles = v[np.asarray(faces)]
    # Поле сажи на дымосборнике интерполируется по вершинам.
    if name.startswith(("Hood", "Fire", "CanPlate", "CanBack")) and m.lod < 2:
        for _ in range(2 if not m.lod else 1):
            a, b, c = triangles.transpose(1, 0, 2)
            ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
            triangles = np.concatenate(
                [np.stack(q, axis=1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]
            )
    for tri in triangles:
        m.face(name, mat, tri, grain)


def smith_ground(m, s, parts):
    w, d = s["width"] / 2, s["depth"]
    lo, hi = s["entry"]
    front = Plane(m, "front")
    m.part = "Arcade"
    for rear in (0, 1):
        p = Plane(m, "court" if rear else "shop", (0, rear * d, 0), -X if rear else X)
        a, b = portal(s, rear)
        if m.lod == 2:
            p.block("crown", STONE, *((-b, -a) if rear else (a, b)), 2.48, 2.89, 0, 0.36)
            l, h = a, b
        else:

            def move(v):
                v[:, 0] = (a + b) / 2 + v[:, 0] * (b - a) / 2.8
                if rear:
                    v[:, 1] += d - bounds(parts, "StoneR")[1, 1]
                return v

            for name, item in parts.items():
                if name.startswith("Gate" + str(rear)):
                    member(m, name, item, move)
            l = move(np.array(parts[f"Gate{rear}Crown"][2]))[:, 0].min()
            h = a + b - l
        # Второй выход со двора. Неглубокая каменная перемычка для прохода пешком.
        segments = (
            [(-w, -1.06), (0.02, l), (h, w)]
            if rear
            else [(-w, FORGE_SHIFT - 2.976), (FORGE_SHIFT - 1.695, -1.06), (0.02, l), (h, lo), (hi, w)]
        )
        for i, (x, y) in enumerate(segments):
            p.block("pier" + str(i), STONE, *((-y, -x) if rear else (x, y)), -1.55, 2.89, 0, 0.36)
        p.block("head", STONE, *((-0.02, 1.06) if rear else (-1.06, 0.02)), 2.16, 2.89, 0, 0.36)
        if m.lod != 2:
            for x in (a - 0.088, b):
                p.block("foot", STONE, *((-x - 0.088, -x) if rear else (x, x + 0.088)), -1.55, 0, 0, 0.36)
    front.block("doorlintel", STONE, lo, hi, 2.04, 2.89, 0, 0.36)
    door(front, lo, hi, 2.04, step=s["step"])
    if m.lod < 2:
        # Известковый шов под камнями пяты и скобы в колее.
        for x in (s["passage"][0][0] - 0.218, s["passage"][0][1]):
            for i in range(7):
                front.block(
                    "ashlar" + str(i),
                    "Limestone",
                    x,
                    x + 0.218,
                    0.327 * i,
                    0.327 * i + 0.321,
                    -0.024,
                    0.051,
                )
            front.block("shoe", "Limestone", x - 0.007, x + 0.219, -0.225, 0.158, -0.074, 0.042)
        for x in (lo - 0.135, hi):
            front.block("oak", OAK, x, x + 0.135, 0.02, 2.075, -0.047, 0.015, grain=(0, 1))
        front.block("trim", OAK, lo - 0.135, hi + 0.135, 2.075, 2.238, -0.047, 0.012)
        for x in (-1.06, 0.02):
            for i in range(5):
                mid = x + (-0.084 if x < 0 else 0.084)
                front.block(
                    "reveal",
                    "Limestone",
                    mid - 0.084,
                    mid + 0.084,
                    i * 0.432,
                    i * 0.432 + 0.425,
                    -0.023,
                    0.018,
                )
        front.block("lintel", "Limestone", -1.29, 0.25, 2.16, 2.364, -0.037, 0.018)
    m.part = "Hearth"
    for name, item in parts.items():
        if item[1] != 2:
            continue
        if m.lod == 2 and not name.startswith(("Chimney", "ForgeBed")):
            continue
        member(m, name, item, lambda v: v + [FORGE_SHIFT, 0, 0])
    if m.lod == 2:
        front.block("hood", STONE, FORGE_SHIFT - 2.976, FORGE_SHIFT - 1.695, 0.853, 2.89, 0, 0.35)
    else:
        # Свод ведём от внутренней кромки клиньев до тыльной стенки.
        # Оставляем щель для дыма под вертикальным каналом.
        mid = FORGE_SHIFT - 2.3355
        radius = (0.4385**2 + 0.348**2) / 0.696
        theta = np.arcsin(0.4385 / radius)
        angles = np.linspace(-theta, theta, 10)
        for i, (l, h) in enumerate(zip(angles, angles[1:])):

            def arc(a):
                return mid + radius * np.sin(a), 1.807 - radius + radius * np.cos(a)

            x, z = arc(l)
            y, u = arc(h)
            poly = Polygon([(x, z), (y, u), (y, 2.24), (x, 2.24)])
            for a, b in [(0.35, 0.735), (1.07, 1.205)] if i in (3, 4, 5) else [(0.35, 1.205)]:
                front.solid("vault" + str(i), "Limestone", poly, a, b, tone=0.74)
        # Камни, замыкающие задник, слегка выступают в топку.
        if not m.lod:
            for j in range(5):
                left = mid - 0.45
                for i in range(4):
                    right = min(left + (0.19 if i == 0 and j % 2 else 0.323), mid + 0.45)
                    front.block(
                        "brick" + str(i + 4 * j),
                        "Limestone",
                        left,
                        right,
                        0.853 + 0.197 * j,
                        1.050 + 0.197 * j,
                        1.162,
                        1.215,
                        tone=0.72 + 0.053 * ((j + 2 * i) % 4),
                    )
                    if right >= mid + 0.45:
                        break
                    left = right
        front.block("belt", STONE, FORGE_SHIFT - 3.033, FORGE_SHIFT - 1.636, 0.716, 0.853, -0.104, 0)


def wright_ground(m, s, parts):
    w, d = s["width"] / 2, s["depth"]
    m.part = "Fold"
    for rear in (0, 1):
        p = Plane(m, "rear" if rear else "shop", (0, rear * d, 0), -X if rear else X)
        a, b = portal(s, rear)
        if rear:
            a, b = -b, -a
        f = Frame(wall(p), box(-w, 0, w, 2.89))
        f.beam("gate", a, b, 0, 2.48, mat=None)
        f.beam("jamb_head", a, b, 2.48, 2.665)
        for i, x in enumerate((a - 0.18, b)):
            f.beam("post_gate" + str(i), x, x + 0.18, 0, 2.89, True)
        corner = -w if rear else w - 0.2
        f.beam("post_corner", corner, corner + 0.2, 0, 2.89, True)
        sections = [(-w + 0.2, a - 0.18), (b + 0.18, w)]
        if not rear:
            lo, hi = s["entry"]
            f.beam("door", lo, hi, 0, 2.03, mat=None)
            f.beam("jamb_door", lo, hi, 2.03, 2.215)
            door(p, lo, hi, 2.03, step=s["step"])
            for i, x in enumerate((lo - 0.18, hi)):
                f.beam("post_leaf" + str(i), x, x + 0.18, 0, 2.89, True)
            sections = [(-w, a - 0.18), (b + 0.18, lo - 0.18), (hi + 0.18, w - 0.2)]
        for i, (x, y) in enumerate(sections):
            p.block("bed" + str(i), STONE, x, y, -1.56, 0, 0, 0.20)
            f.beam("plate_" + str(i), x, y, 0, 0.29)
            n = max(1, round((y - x) / 1.44))
            axes = np.linspace(x, y, n + 1)
            for j, (u, v) in enumerate(zip(axes, axes[1:])):
                if j:
                    f.beam(f"post_{i}_{j}", u, u + 0.18, 0.29, 2.89, True)
                    u += 0.18
                if not rear and i == 2:
                    # Окно для выдачи колёс. За верхом обода виден рабочий стол.
                    f.beam(f"rail_sill_{j}", u, v, 1.235, 1.365)
                    f.beam(f"rail_head_{j}", u, v, 2.52, 2.68)
                    f.beam(f"light_{j}", u, v, 1.365, 2.52, mat=None)
                    f.beam(f"rail_low_{j}", u, v, 0.635, 0.743)
                elif v - u > 0.82 and j in (0, n - 1):
                    braces(f, f"{i}_{j}", u, v, 0.29, 2.89, 1 if u < 0 else -1)
                else:
                    f.beam(f"rail_{i}_{j}", u, v, 1.22, 1.362)
        f.close()
        for x in (a - 0.18, b):
            p.block("foot", STONE, x, x + 0.18, -1.56, 0, 0, 0.20)
        # Заглублённые косяки перекрывают стык щек и рам, в том числе
        # на далёком плане. Внутренний торец встречает доски подшивки.
        for x in (a - 0.18, b):
            p.block("lining", BOARD, x, x + 0.18, -1.56, 2.891, 0.031, 0.512, grain=(0, 1))
        p.block("top", OAK, a, b, 2.671, 2.907, 0.14, 0.407)
        p.block("cap", OAK, -w, w, 2.865, 3.184, 0.157, 0.334)
        if m.lod == 2:
            # У дальней мозаики нет торца. Оставить внутреннюю щеку угловой стойки.
            p.block("corner", OAK, corner, corner + 0.20, -1.55, 2.89, 0.064, 0.20, grain=(0, 1))
            # Уличная и тыльная щека узкого простенка по левую руку от проезда.
            x = w - .162 if rear else -w
            p.block("return", OAK, x, x + .162, -.31, 2.89, .004, .207, grain=(0,1))
        for left, right in ((-w + 0.152, a - 0.126), (b + 0.126, w - 0.152)):
            if rear or right < 0:
                p.block("lining", OAK, left, right, -1.55, 2.89, 0.209, 0.281)
            else:
                p.block("lining", OAK, left, hi + 0.18, -1.55, 2.89, 0.207, 0.285)
                p.block("lining", OAK, hi + 0.18, w - 0.152, -1.55, 1.32, 0.207, 0.285)
                p.block("lining", OAK, hi + 0.18, w - 0.152, 2.51, 2.903, 0.207, 0.285)
        p.block("socket", STONE, -w, a, -1.55, 0.032, 0.141, 0.32)
        p.block("socket", STONE, b, w, -1.55, 0.032, 0.141, 0.32)
        if not rear:
            recess(p, hi + 0.18, w - 0.2)
        if not m.lod:
            for x in (a - 0.09, b + 0.09):
                for z in (0.22, 2.56):
                    peg(p, x, z)


def recess(p, a, b):
    # Ниша до первой поперечной стойки. Внутреннего помещения за ней нет.
    m = p.mesh
    m.part = "Bench"
    p.block("lining", BOARD, a - 0.13, b, 1.27, 2.65, 1.13, 1.22, grain=(0, 1), tone=0.69)
    for u in (a - 0.09, b - 0.09):
        p.block("jamb", OAK, u, u + 0.09, 1.35, 2.61, 0.12, 1.14, grain=(0, 1))
    p.block("soffit", OAK, a - 0.09, b, 2.51, 2.62, 0.12, 1.14)
    p.block("table", BOARD, a - 0.09, b, 1.30, 1.38, -0.146, 1.14)
    if m.lod == 2:
        return
    p.block("shelf", BOARD, a, b - 0.09, 1.827, 1.88, 0.73, 1.14)
    for u in (a + 0.28, b - 0.35):
        p.block("cleat", OAK, u, u + 0.09, 1.7, 1.827, 0.774, 1.137)
    for i in range(3):
        p.block(
            "stock" + str(i),
            "Oak_Fresh",
            a + 0.18 + 0.1 * i,
            a + 1.23 - 0.15 * i,
            1.38 + 0.092 * i,
            1.47 + 0.092 * i,
            0.33,
            0.74,
        )
    for j in range(4):
        mid = b - 0.24 - 0.28 * j
        p.block(
            "block" + str(j),
            "Oak_Fresh",
            mid - 0.112,
            mid + 0.112,
            1.88,
            2.17 + 0.049 * (j % 3),
            0.785,
            1.09,
            grain=(0, 1),
        )
    if m.lod:
        return
    from bench_finish import ring

    for j in range(4):
        x = a + 0.29 + 0.271 * j
        ring(p, "hub" + str(j), x, 2.01, 0.126, 0.09, 0.715, 0.39, "Oak_Fresh", 18)
    p.block("shaft", OAK, b - 1.11, b - 0.37, 1.38, 1.461, 0.069, 0.17)
    p.block("head", IRON, b - 0.54, b - 0.39, 1.384, 1.557, 0.039, 0.219)


def passage(m, s, start, end):
    # Обе щеки и открытая снизу подшивка. Под колёсами остаётся игровая земля.
    m.part = "Lane"
    d = s["depth"]
    for i, (x, y) in enumerate(zip(start, end)):
        v = np.array([y - x, d, 0])
        length = np.linalg.norm(v)
        side = 1 - 2 * i
        p = Plane(m, "lane" + str(i), (x, 0, 0) if not i else (y, d, 0), side * v / length)
        mat = STONE if s["trade"] in ("smithy", "winegrower") else BOARD
        # Заходим в толщину откоса, но не закрываем его лицевую поверхность.
        p.block("partition", mat, 0.18, length - 0.18, -1.55, 2.942, 0.001, 0.182, grain=(0, 1))
        if m.lod < 2:
            for j, x0 in enumerate(np.linspace(0.47, length - 0.47, 5)):
                p.block(
                    "post" + str(j), OAK, x0 - 0.069, x0 + 0.069, 0.11, 2.89, -0.018, 0.021, grain=(0, 1)
                )
            p.block("sill", OAK, 0.32, length - 0.32, 0.055, 0.176, -0.019, 0.031)
            p.block("rail", OAK, 0.32, length - 0.32, 2.70, 2.88, -0.02, 0.04)
            if not m.lod and mat == BOARD:
                for j, u in enumerate(np.linspace(0.84, length - 2.27, 4)):
                    p.solid(
                        "knee" + str(j),
                        OAK,
                        Polygon([(u, 0.18), (u + 0.159, 0.18), (u + 1.53, 2.70), (u + 1.371, 2.70)]),
                        -0.014,
                        0.019,
                        grain=(1.37, 2.52),
                    )
            if not m.lod and mat == STONE:
                for t in (0.46, length - 0.65):
                    p.block("guard", STONE, t, t + 0.19, -0.21, 0.55, -0.024, 0.028)
    ceiling = lambda t: np.array(
        [np.array([x, t * d, 2.893]) for x in (1 - t) * np.array(start) + t * np.array(end)]
    )
    m.face("ceiling", BOARD, [*ceiling(0)[::-1], *ceiling(1)], Y)
    m.face("deck", OAK, [v + 0.032 * Z for v in [*ceiling(0), *ceiling(1)[::-1]]], Y)
    if m.lod != 2:
        for j, t in enumerate(np.linspace(0.08, 0.92, 9)):
            a, b = ceiling(t)
            p = Plane(m, "timber" + str(j), (0, a[1], 0), X)
            p.block("cross", OAK, a[0] - 0.03, b[0] + 0.03, 2.69, 2.893, -0.083, 0.083)


def collision(s):
    # Отдельные замкнутые объёмы простенков. Грунт и дороги проходят непрерывно.
    w = s["width"] / 2
    d = s["depth"]
    result = []

    def volume(a, b, c, e, z, h):
        q = np.array([[a, 0, z], [b, 0, z], [e, d, z], [c, d, z]])
        add(q, h)

    def add(q, h):
        v = np.concatenate([q, q.copy()])
        v[4:, 2] = h
        for a, b, c, e in [
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ]:
            result.extend(v[[[a, b, c], [c, e, a]]])

    a, b = portal(s, 0)
    c, e = portal(s, 1)
    if s["trade"] == "smithy":
        volume(-w, -1.06, -w, -1.06, -1.55, 5.83)
        volume(-1.06, 0.02, -1.06, 0.02, 2.16, 5.1)
        volume(0.02, a, 0.02, c, -1.55, 5.82)
        x, y = FORGE_SHIFT - 2.29, -0.705
    else:
        volume(-w, a, -w, c, -1.55, 5.83)
        x, y = 2.40, -0.911
    volume(a, b, c, e, 2.31 if s["trade"] == "smithy" else 2.48, 5.56)
    volume(b, w, e, w, -1.55, 5.87)
    for u, v, dx, dy, height in (
        [(x, y, 0.23, 0.22, 0.85), (-4.565, -1.31, 0.078, 0.078, 2.12), (-3.135, -1.31, 0.078, 0.078, 2.12)]
        if s["trade"] == "smithy"
        else [
            (x, y, 0.72, 0.31, 1.44),
            (1.285, -1.47, 0.078, 0.078, 2.12),
            (3.435, -1.47, 0.078, 0.078, 2.12),
        ]
    ):
        add(
            np.array(
                [
                    [u - dx, v - dy, -0.26],
                    [u + dx, v - dy, -0.26],
                    [u + dx, v + dy, -0.26],
                    [u - dx, v + dy, -0.26],
                ]
            ),
            height,
        )
    return mapped(s, result)


class Craft(Timber):
    def face(self, name, mat, points, grain, edge=None, tone=None):
        if self.lod == 2 and mat not in (STONE, OAK, LIME, TILE):
            mat = STONE if mat == "Limestone" else OAK
        if self.lod == 1 and mat in ("Limestone", "Dark"):
            mat = STONE
        fresh = mat == "Oak_Fresh" and self.part in ("Spokes", "Bench") and self.lod < 2
        before = len(self.faces)
        super().face(name, mat, points, grain, edge, tone)
        if fresh:
            for i in range(before, len(self.faces)):
                part, _, *tail = self.faces[i]
                self.faces[i] = (part, "Oak_Fresh", *tail)

    def weather(self, mat, p, wear):
        super().weather(mat, p, wear)
        x, y, z = p.transpose(2, 0, 1)
        if self.seed == "house_Smithy":
            mid = FORGE_SHIFT - 2.3355
            axis = mid + 0.075 * np.sin(9 * z) + 0.09 * np.cos(5 * y)
            width = np.interp(
                z, [0.70, 0.85, 1.48, 1.87, 2.37, 2.91, 3.54], [0.01, 0.56, 0.58, 0.67, 0.53, 0.42, 0.71]
            )
            plume = np.clip((width - abs(x - axis)) / 0.31, 0, 1)
            plume *= np.interp(z, [0.68, 0.855, 1.4, 1.83, 2.9, 3.54], [0, 0.65, 0.82, 1.0, 1.0, 0])
            # Учитываем косину участка. На откосах и растворе поле
            # доходит до углов камней, включая дальний правый угол.
            interior = np.array([face[0] == "Hearth" for face in self.faces])[:, None]
            interior = interior & (y > 0.04) & (z > 0.84) & (z < 2.25)
            soot = np.maximum(plume, 0.983 * interior)
            soot *= (y < 1.46) * np.interp(y, [-1.85, -1.45, -0.48, -0.10], [0, 0.63, 0.94, 1])
            soot *= (z > 2.16) | (y > -0.17)
            stack = np.clip((z - 8.3) * 1.3, 0, 1) * (abs(x - mid) < 0.46) * (y < 1.46)
            # Копоть оседает на латах и стене под укрытием. Снаружи
            # черепица омывается дождём.
            soot[mat == TILE] = 0
            wear[:, :, 1] = np.maximum(soot, stack)
        else:
            wear[mat == "Oak_Fresh", :, :3] = 0


def shavings(m, s, ground):
    # Высота каждого завитка от действующей дороги у ноги, не от порога.
    m.part = "Spokes"
    rng = np.random.default_rng(s["seed"])
    center = np.array(s["origin"])
    normal = np.array(s["street"]) - center[:2]
    normal /= np.linalg.norm(normal)
    along = normal[::-1] * [1, -1]
    for j in range(94):
        x, y = rng.uniform(0.8, 3.4), rng.uniform(0.69, 2.18)
        z = at(ground, center[:2] + along * x + normal * y) - center[2]
        a = rng.uniform(0, 6.28)
        axis = np.array([np.cos(a), np.sin(a), 0])
        radius = rng.uniform(0.008, 0.025)
        for k in range(6):

            def tip(i):
                t = i * 1.03
                return np.array([x, -y, z + 0.002]) + radius * (
                    Z * (1 - np.cos(t)) + axis * (np.sin(t) + 0.23 * t)
                )

            u, v = tip(k), tip(k + 1)
            w = np.cross(Z, axis) * 0.014
            for q in ([u, v, v + w, u + w], [u + w, v + w, v, u]):
                m.face("chip" + str(j), "Oak_Fresh", q, v - u)


def fit(m, s):
    # Подгоняем до метрической развёртки. Текстура на косых стенах
    # получает тот же масштаб, что и на уличном фасаде.
    from contact import joint_faces

    m.faces = joint_faces(m.faces)
    xyz = np.stack([face[2] for face in m.faces])
    centers = np.stack([face[-1] for face in m.faces])
    grain = np.stack([face[3] for face in m.faces])
    positions = mapped(s, xyz)
    origins = mapped(s, centers)
    axis = mapped(s, centers + grain * 0.001) - origins
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    m.faces = [(f[0], f[1], v, g, *f[4:-1], c) for f, v, g, c in zip(m.faces, positions, axis, origins)]


def build(out, key, parts, s):
    smith = key == SMITH
    np.save(out / (key + ".npy"), s["corners"])
    np.save(out / (key + ".col.npy"), collision(s))
    for lod in range(3):
        m = Craft(lod, "house_" + key)
        m.clean_cut = True
        m.broad = True
        m.rain = (
            [(u, 4.52, 0.62, 0.107) for u in (-2.07, -0.93, 0.93, 2.07)]
            if smith
            else [(u, 4.52, 0.72, 0.125) for u in (-2.53, -1.51, 1.51, 2.53)]
        )
        m.tile_firing = 0.91 if smith else 0.77
        m.joinery = 1.08 if smith else 0.98
        m.omit_hidden = lod == 1
        posts, peak = upper(m, s, parts)
        (smith_ground if smith else wright_ground)(m, s, parts)
        passage(m, s, portal(s, 0), portal(s, 1))
        if smith:
            passage(m, s, (-1.06, 0.02), (-1.06, 0.02))
        shop(m, parts, smith, member, FORGE_SHIFT if smith else 0, -0.183 if smith else 0.107)
        if not lod and not smith:
            shavings(m, s, surfaces(out.parent, s, source()[2]))
        path = out / f"{key}{lod}.npz"
        if lod==2 and not smith:
            m.faces = [f for f in m.faces if f[2][:, 2].max() > -1.5]
        fit(m, s)
        m.save(path, m.weather)
        with np.load(path) as data:
            baked = dict(data)
        # Дуб на станке и стружка ещё не пережили погоду вместе с домом.
        fresh = baked["mat"] == "Oak_Fresh"
        baked["Piece"][fresh, :, 0] = 1.20
        baked["Piece"][fresh, :, 1] += 4.0
        if smith and lod < 2:
            white = (baked["mat"] == "Rubble") & np.isin(baked["part"], ["Arcade", "Storey"])
            baked["mat"] = baked["mat"].astype("U20")
            baked["mat"][white] = "Lime_Rubble"
            z = baked["xyz"][white, :, 2]
            baked["Piece"][white, :, 0] = 1.0
            baked["Piece"][white, :, 1] = 2.0 + np.clip((z - 0.14) * 0.72, 0, 0.91)
        np.savez(path, **baked)
    a, b = posts[3:5] if smith else posts[1:3]
    x = (a + b) / 2
    s["height"] = peak + 0.37
    s["relief"] = {
        "post": [posts[0], 3.71],
        "upper": [posts[0], 5.49],
        "edge.upper": [a + 0.092, 4.063],
        "core.upper": [x, 4.063],
        "edge": [a + 0.092, 4.063],
        "core": [x, 4.063],
        "rail.upper": [x, 4.42],
        "plate.upper": [a, 3.421],
        "tip.upper": [a, 3.21],
        "frame.upper": [a + 0.123, 4.91, 0.039],
        "sill.upper": [x, 4.519],
        "door": [s["offset"] + 0.133, 1.31, 0.2],
    }
    rays = [
        "asset,alias,role,post_x,x,y,z_start,side",
        f"{key},{s['id']},door,{4.61 if smith else -0.206},{s['offset'] + 0.133},1.31,.2,+Z",
        f"{key},{s['id']},window,{a},{x + 0.121},4.844,.039,+Z",
    ]
    (out / (key + "-openings.csv")).write_text("\n".join(rays) + "\n")
    for ext in (".pose", ".json"):
        (out / (key + ext)).write_text(json.dumps(s, indent=2) + "\n")


if __name__ == "__main__":
    out, city = map(Path, sys.argv[1:3])
    for key, parts in json.loads((out / "frame.json").read_text()).items():
        build(out, key, parts, survey(key, out, city, parts))
