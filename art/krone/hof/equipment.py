"""Полая дубовая колода, скобы коновязи и сено в яслях. Размеры в метрах."""

from surface import *


def loop(mesh, x, z, y, r, t):
    def p(a, b):
        return [x + t * m.sin(b), z + (r + t * m.cos(b)) * m.cos(a), y + (r + t * m.cos(b)) * m.sin(a)]

    v = []
    for a in np.arange(14) * m.tau / 14:
        for b in np.arange(5) * m.tau / 5:
            v.extend(
                strip([p(a, b), p(a + m.tau / 14, b)], [p(a, b + m.tau / 5), p(a + m.tau / 14, b + m.tau / 5)])
            )
    mesh.put("Tether", METAL, np.array(v), UP, 0.91, (0.08, 0, 0.15, 0.4))


def trough(mesh):
    # Наружная окорённая поверхность и подтёсанные торцы оставлены из одного ствола.
    y = grade(39) + 0.307
    z = 47.34
    n = 14 if not mesh.lod else 7
    sides = np.linspace(m.radians(144), m.radians(396), n)

    def rim(x, r):
        return [[x, z + r * m.cos(a), y + max(-0.304, r * m.sin(a))] for a in sides]

    a, b = 37.62, 40.5

    def shell(left, right, inside):
        tri = []
        for j in range(len(left) - 1):
            tri.extend(strip([left[j], left[j + 1]], [right[j], right[j + 1]]))
        mesh.put(
            "Trough",
            OAK,
            np.array(tri)[:, ::-1] if inside else np.array(tri),
            X,
            0.79 if inside else 0.93,
            (0.15, 0, 0.84 if inside else 0.4, 0.45),
        )

    def cap(points, rev):
        t = np.array([[points[0], points[j], points[j + 1]] for j in range(1, len(points) - 1)])
        mesh.put("Trough", OAK, t[:, ::-1] if rev else t, X, 0.935, (0.11, 0, 0.41, 0.42))

    for x, x2, rev, r in [(a, a + 0.123, True, 0.391), (b, b - 0.136, False, 0.375)]:
        outer = rim(x, r)
        inner = rim(x2, 0.269)
        cap(outer, rev)
        cap(inner, not rev)
        cap([outer[0], outer[-1], inner[-1], inner[0]], rev)
    shell(rim(a, 0.391), rim(b, 0.375), False)
    shell(rim(a + 0.123, 0.269), rim(b - 0.136, 0.269), True)
    for k in (0, -1):
        cap([rim(a, 0.391)[k], rim(a + 0.123, 0.269)[k], rim(b - 0.136, 0.269)[k], rim(b, 0.375)[k]], k == 0)
    mesh.put(
        "Trough",
        "Water",
        strip(
            [(a + 0.12, z - 0.266, y + 0.062), (b - 0.13, z - 0.266, y + 0.062)],
            [(a + 0.12, z + 0.266, y + 0.062), (b - 0.13, z + 0.266, y + 0.062)],
        ),
    )
    if mesh.lod:
        return
    for x in (37.91, 40.145):
        for s in (-1, 1):
            mesh.beam(
                "Trough",
                BOARD,
                (x - 0.106, z + 0.29 * s, y - 0.24),
                (x + 0.106, z + 0.29 * s, y - 0.24),
                0.135,
                0.145,
                0.84,
                (0.43, 0, 0.74, 0.7),
            )


def mound(mesh, name, mat, x, z, y, r, s, h):
    n = 19 if not mesh.lod else 9
    tri = []
    for j in range(4):
        row = []
        for a in np.arange(n) * m.tau / n:
            f = rand(0.835, 1.08) * (1 - 0.078 * j * j)
            row.append([x + r * f * m.cos(a), z + s * f * m.sin(a), y + h * (j / 3 + rand(-0.064, 0.047))])
        if j:
            for k in range(n):
                tri.extend(strip([prev[k - 1], prev[k]], [row[k - 1], row[k]]))
        prev = row
    for k in range(n):
        tri.append([row[k - 1], row[k], [x, z, y + h]])
    mesh.put(
        name,
        mat,
        np.array(tri),
        Z,
        0.71 if mat == EARTH else 1.12,
        (0.63, 0.18, 0.61, 0.94) if mat == EARTH else DUST,
    )


def furnishings(mesh):
    for x in PARKED:
        mesh.library("gear_wagon", x, 32.67, grade(x), -m.pi / 2)
    if mesh.lod == 2:
        return
    trough(mesh)
    mound(mesh, "Heap", EARTH, 42.261, 48.637, grade(42.26) - 0.053, 0.723, 0.662, 0.532)
    mesh.beam("Tether", OAK, (30.51, 30.13, 0.584), (30.51, 33.42, 0.584), 0.448, 0.097)
    for z in (30.16, 33.397):
        mesh.beam("Tether", BOARD, (30.332, z, 0.769), (30.692, z, 0.769), 0.054, 0.398)
    # Непрерывная охапка ниже решётки, у открытого конца сено выбрано.
    crest = []
    for j in range(29):
        z = 30.166 + 3.211 * j / 28
        height = 1.295 + 0.108 * m.sin(z * 4.5) + rand(-0.094, 0.088) - 0.237 * (j / 28) ** 3
        crest.append(
            [
                [30.342, z, 0.858],
                [30.384, z, height - 0.154],
                [30.487, z, height],
                [30.606, z, height - 0.068],
                [30.661, z, 0.863],
            ]
        )
        if mesh.lod:
            continue
        for k in range(6):
            a = rand(-0.076, 0.076)
            mesh.beam(
                "Tether",
                "Straw",
                (30.485, z, height - 0.173),
                (30.618 + rand(-0.12, 0.148), z + a, height + rand(-0.04, 0.159)),
                0.009,
                0.013,
                rand(0.72, 1.065),
            )
    for a, b in zip(crest, crest[1:]):
        for k in range(4):
            mesh.put("Tether", "Straw", strip(a[k : k + 2], b[k : k + 2]), Z, 0.846)
    if not mesh.lod:
        for z in (29.69, 30.576, 31.937, 33.89):
            mesh.beam("Tether", METAL, (30.487, z, 1.278), (30.646, z, 1.278), 0.037, 0.04, 0.84)
            loop(mesh, 30.613, z, 1.209, 0.069, 0.012)
    # Спинка и запор нужника.
    mesh.beam("Privy", BOARD, (43.304, 43.056, 1.34), (44.326, 43.056, 1.34), 0.062, 2.218, 0.795)
    mesh.beam("Privy", OAK, (43.364, 42.04, 0.58), (44.234, 42.04, 1.704), 0.083, 0.076, 0.801)
