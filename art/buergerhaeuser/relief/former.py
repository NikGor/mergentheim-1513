"""След прежней двери F. Порог, щеки и лучковая арка остаются в старой стене."""

from math import cos, sin, pi
from section import STONE, Polygon, box, np


def sealed(p, a, b, cap, record):
    width, rise, sill, spring = (record[k] for k in ("width", "rise", "sill", "spring"))
    x = (a + b) * 0.5
    r = width * 0.5
    h = r + 0.19
    assert a < x - h < x + h < b and cap > spring + rise + 0.2, (a, b, cap, record)

    def stone(shape, depth, back=0.366):
        previous = p.mesh.part
        if depth != 0 and not record.get("whitewashed"):
            p.mesh.part = "OldDoor" if depth < 0 else "Patch"
        p.solid("old", STONE, shape, depth, back)
        p.mesh.part = previous

    if record.get("trace") == "sockets":
        # Мёртвые гнёзда в кладке, задняя грань утоплена в стену.
        level=min(cap-.42, spring+.17)
        stone(box(a,.36,b,level),0)
        stone(box(a,level+.182,b,cap),0)
        l=a
        for edge in np.linspace(a+.194,b-.377,max(2,round((b-a)/.76))):
            stone(box(l,level,edge,level+.182),0)
            l=edge+.183
            p.block("socket", "Dark" if not p.lod else STONE,edge,l,level,level+.182,.142,.366)
        stone(box(l,level,b,level+.182),0)
        return
    for l, t in ((a, x - h), (x + h, b)):
        stone(box(l, 0.36, t, cap), 0)
    stone(box(x - h, 0.36, x + h, sill), -0.051)
    n = 1 if p.lod else 6
    levels = np.linspace(sill, spring, n + 1)
    for sign in (-1, 1):
        for i, (l, t) in enumerate(zip(levels, levels[1:])):
            left, right = sorted((x + sign * h, x + sign * r))
            stone(box(left, l, right, t), -0.022 - 0.011 * (i % 2))
    if rise:
        angles = np.linspace(pi, 0, 10)

        def arch(w, z):
            return [(x + w * cos(t), spring + z * sin(t)) for t in angles]

        outer, inner = arch(h, rise + 0.19), arch(r, rise)
        for i in range(len(angles) - 1):
            stone(
                Polygon([outer[i], outer[i + 1], inner[i + 1], inner[i]]),
                -0.052 if i == 4 else -0.024 - 0.009 * (i % 3),
            )
        stone(Polygon([*outer, (x + h, cap), (x - h, cap)]), 0)
    else:
        inner = [(x - r, spring), (x + r, spring)]
        stone(box(x - h, spring, x + h, spring + 0.19), -0.038)
        stone(box(x - h, spring + 0.19, x + h, cap), 0)
    panel = Polygon([(x - r, sill), *inner, (x + r, sill)])
    stone(panel, 0.065)
    if p.lod:
        return
    # Разнокалиберный бут в глубине откоса. Оставляем между камнями раствор.
    rng = np.random.default_rng(record["year"])
    z = sill
    while z < spring + rise:
        t = z + rng.uniform(0.173, 0.295) if width > 1.5 else z + rng.uniform(0.134, 0.261)
        l = x - r
        while l < x + r:
            k = l + rng.uniform(0.29, 0.585) if width > 1.5 else l + rng.uniform(0.195, 0.452)
            if x + r - k < 0.126:
                k = x + r
            u, v = l + 0.007, k - 0.009
            patch = Polygon(
                [
                    (u + 0.019, z + 0.009),
                    (v - 0.033, z + 0.007),
                    (v, z + 0.046),
                    (v - 0.008, t - 0.025),
                    (v - 0.044, t - 0.008),
                    (u + 0.037, t - 0.012),
                    (u, t - 0.049),
                    (u + 0.005, z + 0.033),
                ]
            ).intersection(panel)
            if patch.area > 0.003:
                stone(patch, rng.uniform(0.018, 0.049), 0.084)
            l = k
        z = t


def rubble_wall(p, a, b, s, rear=False):
    """Сплошной бут вплоть до мауэрлата. Во двор или на улицу выходит продух."""
    from section import base, OAK, d
    from returns import light

    cap = s["eave"] - 0.18
    base(p, a, b)
    p.block("head", OAK, a, b, cap, s["eave"], d("plate"), 0.21)
    if p.lod == 2:
        p.block("stone", OAK, a, b, 0.36, cap, 0, None)
        return
    if not rear and p.u[1] != s["square_side"][0]:
        p.block("stone", STONE, a, b, 0.36, cap, 0, 0.366)
        return
    _, shift, w, kind, *_ = s["square_side"]
    x = (a + b) * 0.5 + (b - a) * (-0.1 if rear else shift)
    lo, hi = (1.68, 2.13) if rear or kind == "vent" else (1.22, 2.18)
    l, r = x - w * 0.5, x + w * 0.5
    for j, k, z, t in [(a, l, 0.36, cap), (r, b, 0.36, cap), (l, r, 0.36, lo), (l, r, hi + 0.173, cap)]:
        p.block("stone", STONE, j, k, z, t, 0, 0.366)
    p.block("headstone", STONE, l, r, hi, hi + 0.173, -0.032, 0.366)
    light(p, l, r, lo, hi, "vent" if rear else kind)
