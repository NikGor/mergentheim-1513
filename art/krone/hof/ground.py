"""Подсыпка над существующей землёй, без замены окружающего участка."""

from surface import *


def yard_plan():
    a, b = FENCE[-1][-1], FENCE[7][-1]
    outline = sh.Polygon(
        [a, plan(-i.R, 0), plan(i.R, 0), b] + [p[0] for p in FENCE[7::-1]] + [p[1] for p in FENCE[8:]]
    )
    return outline.buffer(0).union(rect(i.L, i.H, -0.444, 0.067))


def tracks_xy(tracks):
    for d in (38, 44, 35, 32, 41):
        q = tracks[d]
        q = q[np.r_[True, np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1) > 0.0005]][::9]
        for s in (-1, 1):
            yield q[:, :2] + s * 0.79 * np.stack([-np.sin(q[:, 2]), np.cos(q[:, 2])], 1)


def ground(mesh, tracks):
    poly = yard_plan()
    lod = mesh.lod
    r = np.random.default_rng(1337)
    lines = list(tracks_xy(tracks))
    if not lod:
        pts = r.uniform([27, 27], [46, 52], (1680, 2))
        for way in lines[:4]:
            n = norm(np.gradient(way, axis=0))[:, ::-1] * [1, -1]
            pts = np.concatenate([pts, way, way + n * 0.134, way - n * 0.134])
        pts = np.concatenate([pts, r.uniform([36, 45.4], [42, 48.5], (512, 2))])
    else:
        pts = r.uniform([27, 27], [46, 52], (438 if lod == 1 else 28, 2))
    pts = pts[sh.contains_xy(poly, *pts.T)]
    cells = sh.get_parts(
        sh.delaunay_triangles(sh.GeometryCollection([poly, sh.MultiPoint(pts)]), tolerance=0.022)
    )
    inside = sh.covers(poly, cells)
    edge = sh.intersection(cells[~inside], poly)
    tri = sh.get_parts(sh.constrained_delaunay_triangles(edge))
    cells = np.concatenate((cells[inside], tri))
    assert abs(sum(sh.area(cells)) - poly.area) < 1.0e-5
    xy = sh.get_coordinates(sh.orient_polygons(cells)).reshape(-1, 4, 2)[:, :3]
    x, z = xy.reshape(-1, 2).T
    # Следы обеих колёсных пар. Грязная область и влажный след до колоды.
    spots = sh.points(x, z)
    rut = sh.distance(spots, sh.MultiLineString(lines[:4]))
    track = np.exp(-((rut / 0.095) ** 2))
    foot = sh.distance(spots, sh.LineString([[32.1, 43.72], [34.6, 44.54], [36.3, 45.52], [38.5, 46.84]]))
    use = np.exp(-((foot / 0.58) ** 2))
    damp = np.exp(-(((x - 39.02) / 1.82) ** 2) - ((z - 46.91) / 1.03) ** 2)
    # Общей вершине принадлежит одна отметка и одна влажность, иначе видны щели.
    noise = (
        0.948
        + 0.13 * np.sin(5.47 * x + 2.49 * z)
        + 0.115 * np.sin(2.28 * x - 5.31 * z)
        + 0.124 * np.sin(14.03 * x - 9.16 * z)
    )
    bed = np.clip(1.0 - abs(z - 46.641) * 1.48, 0, 1) * np.clip(1.37 - abs(x - 38.944), 0, 1)
    runoff = np.clip(1 - abs(z - 35.01) * 2.8, 0, 1)
    dry = (z < 34.56) & (z > 29.04) & (x > 30.28)
    h = grade(x) + (noise - 0.96) * 0.014 - 0.011 * track - 0.008 * use - 0.006 * damp - 0.016 * bed
    h[x < 29.55] = grade(x[x < 29.55])
    wet = np.clip((0.083 + 0.29 * track + 0.28 * use + 0.756 * damp + 0.311 * runoff) * noise, 0, 1)
    wet[dry] *= 0.075
    dust = np.clip((0.144 + 0.31 * track + 0.47 * use + 0.45 * damp) * noise, 0, 1)
    wear = np.stack((dust, 0 * dust, wet, 0.14 * noise), 1).reshape(-1, 3, 4)
    t = np.dstack([xy, h.reshape(-1, 3)])
    mesh.put("Ground", EARTH, t, X, 0.93, wear, uv=xy.copy(), piece=np.broadcast_to([0.91, 2.213], xy.shape))
    # Края подсыпки уходят ниже рельефа только под оградой.
    for a, b in FENCE:
        mesh.put(
            "Ground", EARTH, strip([(*a, -0.25), (*b, -0.25)], [(*a, grade(a[0])), (*b, grade(b[0]))]), X, 0.86
        )
    if lod == 2:
        return
    # Вода над тёмным пятном, сидит в выработке, края не обрезаны квадратом.
    pts = []
    for a in np.arange(43) * m.tau / 43:
        dist = rand(0.846, 1.173)
        pts.append([38.944 + 1.068 * m.cos(a) * dist, 46.641 + 0.361 * m.sin(a) * dist, grade(38.944) + 0.003])
    mesh.put(
        "Ground",
        "Water",
        np.array([[[38.944, 46.641, pts[0][2]], p, q] for p, q in zip(pts, pts[1:] + pts[:1])]),
    )
    if lod:
        return
    for j in range(884):
        x, z = rand(30.58, 45.51), rand(29.13, 34.49)
        if j > 516:
            x, z = (
                RANDOM.choice([31.557, 34.209, 37.94, 40.939, 44.175]) + rand(-0.89, 0.919),
                rand(31.226, 33.997),
            )
        a = rand(0, m.tau)
        u = np.array([m.cos(a), m.sin(a), 0])
        b = np.r_[x, z, grade(x) + 0.006]
        pts = strip(
            [b, b + u * rand(0.12, 0.29)],
            [b + np.cross(UP, u) * 0.011, b + np.cross(UP, u) * 0.013 + u * 0.098 + UP * 0.006],
        )
        mesh.put("Ground", "Straw", pts, u, rand(0.73, 1.21), (0.13, 0, 0, 0.26))


def garden(mesh):
    if mesh.lod == 2:
        return
    area = sh.union_all([sh.Polygon(*p) for p in YARD["planting"]])
    base = Model(CITY.parent / "stadt.glb").floor("SM_Boden_Stadt")
    angle = 0.182
    along = np.array([m.cos(angle), m.sin(angle)])
    count = 0
    for j in range(4):
        for k, name in enumerate(["gruen_bean", "gruen_onion"]):
            center = (
                np.array([27.11, 37.908]) - along * j * 2.365 + np.array([-0.187, 0.982]) * (0.87 * k - 0.145)
            )
            size = 0.712
            shape = sh.Polygon(
                [
                    center + along * a + np.array([-along[1], along[0]]) * b
                    for a, b in ((-0.86, -0.43), (0.86, -0.43), (0.86, 0.43), (-0.86, 0.43))
                ]
            )
            if not area.covers(shape):
                continue
            mesh.library(name, *center, base.height(center) + 0.018, angle + m.pi / 2, size)
            count += 1
    print("garden beds", count)
    assert count >= 4
    for j in range(134 if not mesh.lod else 23):
        x = rand(31.14, 41.28)
        z = 50.43 - 0.143 * (x - 34.18) - rand(0.48, 1.14)
        if j % 5 == 1:
            x, z = rand(31.88, 44.92), rand(27.58, 28.381)
        if j % 5 == 2:
            x, z = rand(42.031, 42.423), rand(44.664, 47.375)
        if not area.covers(sh.Point(x, z)):
            continue
        mesh.library("gruen_tuft", x, z, grade(x), rand(0, m.tau), rand(0.53, 1.206))


def collision():
    col = []

    def bar(a, b, w, h):
        col.append(block(a, b, w, h, True))

    # Две плоскости с общей отметкой под проездом. Стык не делит вершины стенок.
    for a, b, c, d in (
        (28.01, 29.75, 40.64, 49.859),
        (29.749, 43.26, 27.32, 49.966),
        (43.257, 45.808, 27.34, 43.28),
        (30.18, 33.71, 49.958, 50.805),
    ):
        t = block((a, (c + d) / 2, GROUND - 0.123), (b, (c + d) / 2, GROUND - 0.123), d - c, 0.246)
        t[:, :, 2] += grade(t[:, :, 0]) - GROUND
        col.append(t)

    def prism(ring, offset):
        v = np.vstack([ring, ring + offset])
        t = v[[[0, 2, 1], [3, 4, 5], [0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [2, 0, 3], [2, 3, 5]]]
        if np.cross(ring[1] - ring[0], ring[2] - ring[0]) @ offset < 0:
            t = t[:, ::-1]
        col.append(t)

    for a, b in FENCE:
        d = np.r_[np.subtract(b, a), 0]
        u = norm(np.cross(d, UP)) * 0.067
        p = np.r_[a, 0.08]
        prism(np.array([p + u, p - u, p + UP * 1.656]), d)
    for (_, name, g, c), vs in parts.items():
        if name in ("Walk", "Ramp", "GuardRamp", "Box", "Pole", "Foot", "Bench", "Seat"):
            for t in vs:
                t = t.copy()
                if name == "Foot":
                    t[:, :, 2] = np.where(t[:, :, 2] > 0.2, 3.291, t[:, :, 2])
                if name == "Ramp" or name == "GuardRamp":
                    t[:, :, 2] += (
                        (grade(plan(2.69, LIP + RUN)[0]) - GROUND) * (t[:, :, 2].max() - t[:, :, 2]) / RISE
                    )
                col.append(t)
    for a, b in [(-4.443, 1.913), (3.445, 4.441)]:
        bar(pt(a, 1.45, 4.19), pt(b, 1.45, 4.19), 0.14, 1.069)
    for u in (-4.414, 4.414):
        bar(pt(u, 0.01, 4.172), pt(u, 1.439, 4.172), 0.132, 1.064)
    for x in np.arange(30.5, 46, 3):
        for z in (29.25, 34.36):
            # Трёхгранный столб с запасом на плечо обходящего.
            ring = np.array([[x - 0.146, z - 0.096, 0], [x + 0.146, z - 0.096, 0], [x, z + 0.171, 0]])
            prism(ring, [0, 0, 2.77])
    bar((30.49, 29.31, 0.887), (30.49, 34.32, 0.887), 0.443, 1.524)
    bar((37.626, 47.34, 0.469), (40.495, 47.34, 0.469), 0.802, 0.535)
    bar((43.31, 42.6, 1.29), (44.327, 42.6, 1.29), 0.946, 2.216)
    bar((28.93, 47.745, 0.458), (29.601, 47.745, 0.458), 0.778, 0.703)
    t = local(np.concatenate(col))
    print("COL", len(t), t.min((0, 1)), t.max((0, 1)))
    assert len(t) <= 512
    np.save(W / (LABEL + "_col.npy"), t)
