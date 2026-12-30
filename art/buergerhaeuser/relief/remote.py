"""Дальняя мозаика сохраняет тёмные места проёмов и ступень этажа."""

from section import Plane, Frame, X, Y, OAK, box, Polygon


def far(m, r, depth, datum, eave, top, jet, hip, door, lower, upper, custom=None):
    from house import cover

    for s in (-1, 1):
        rear = s < 0
        over = 0 if rear else jet
        p = Plane(m, "back" if rear else "street", (0, depth if rear else 0, 0), s * X)
        a, b = (1, 2.31) if rear and hip else door
        c, h = (-2.35, -1.16) if rear and hip else lower
        p.block("base", OAK, -r, r, -1.56, 0.36, 0, None)
        f = Frame(p, box(-r, 0.36, r, datum - 0.19))
        f.beam("door", a, b, 0.36, datum - 0.19, True)
        f.beam("lower", c, h, 1.08, datum - 0.19, True)
        for t in [-1, 1]:
            f.beam("post" + str(t), *sorted((t * r, t * (r - 0.19))), 0.36, datum - 0.19, True)
        f.beam("sill", c, h, 0.944, 1.08)
        if custom and jet:
            f.beam("axis", -0.28, -0.06, 0.36, datum - 0.19, True)
            f.beam("right", a - 0.19, a, 0.36, datum - 0.19, True)
            f.beam("left", h, h + 0.134, 0.36, datum - 0.19, True)
            f.beam("rail", -0.06, a - 0.19, 1.346, 1.474)
            f.beam("rail_left", h + 0.134, -0.28, 1.346, 1.474)
        if hip:
            f.beam("axis", -0.07, 0.07, 0.36, datum - 0.19, True)
            f.brace("knee", box(b, 0.36, r - 0.19, datum - 0.19), (r - 0.19, 1.84), (r - 0.7, 0.36), 0.141)
        f.close()
        p.block("tie", OAK, -r, r, datum - 0.19, datum + 0.26, -over, 0.20)
        up = Plane(m, p.name + "upper", p.point(0, 0, -over), p.u)
        z = datum + 0.26
        f = Frame(up, box(-r, z, r, eave))
        f.beam("rail", -r, r, z + 0.799, z + 0.95)
        f.beam("cap", -r, r, eave - 0.19, eave)
        for j, (aa, bb) in enumerate(upper):
            f.beam(f"opening{j}", aa, bb, z + 0.95, eave - 0.19, True)
        if len(upper) > 1:
            f.beam("post", -0.08, 0.08, z, z + 0.799, True)
            if not rear:
                for t in [-1, 1]:
                    f.brace(
                        f"leg{t}",
                        box(t * 0.08, z, t * 1.1, z + 0.799),
                        (t * 0.08, z + 0.68),
                        (t * 0.54, z),
                        0.14,
                    )
        f.close()
        if custom:
            custom(up, rear)
        else:
            slope = (top - eave) / r
            q = top - hip * 1.53 if rear else top
            g = Frame(up, Polygon([(-r, eave), (r, eave), (0, top)]).intersection(box(-r, eave, r, q)))
            apex = top - 0.29
            for t in [-1, 1]:
                g.add(
                    f"rafter{t}",
                    Polygon([(t * r, eave), (0, top), (0, apex), (t * (apex - eave) / slope, eave)]),
                    (-t, slope),
                )
            v = eave + (top - eave) * 0.39
            g.add(
                "tie",
                Polygon(
                    [
                        (t * (apex - y) / slope, y)
                        for t, y in [(-1, v), (1, v), (1, v + 0.16), (-1, v + 0.16)]
                    ]
                ),
            )
            if hip and not rear:
                for t, mid in [(-1, -0.93), (1, 1.24)]:
                    g.beam(f"window{t}", mid - 0.401, mid + 0.401, 7.05, v, True)
                    g.brace(
                        f"knee{t}",
                        box(0.07 * t, eave, t * 1.45, 7.05),
                        (0.07 * t, 6.91),
                        (0.52 * t, eave),
                        0.133,
                    )
                g.beam("king", -0.07, 0.07, eave, v, True)
                g.beam("vent", -0.48, 0.48, 9.7, 10.62, True)
                g.add("smoke", Polygon([(-0.35, 11.56), (0.35, 11.56), (0, apex)]))
            else:
                g.beam("king", -0.075, 0.075, eave, v, True)
            g.close()
        side = Plane(m, "flank" + str(s), (s * r, 0, 0), s * Y)
        l, h = sorted((s * depth, 0))
        side.block("base", OAK, l, h, -1.56, 0.36, 0, None)
        for j, (z, t) in enumerate([(0.36, datum - 0.19), (datum + 0.26, eave - 0.19)]):
            a, b = sorted((s * depth, -s * jet * j))
            f = Frame(side, box(a, z, b, t))
            for i in range(1, 4):
                x = a + (b - a) * i * 0.25
                f.beam(str(i), x - 0.09, x + 0.09, z, t, True)
            f.close()
        side.block("tie", OAK, l, h, datum - 0.19, datum + 0.26, 0, None)
        side.block("cap", OAK, *sorted((s * depth, -s * jet)), eave - 0.19, eave, 0, None)
    if not custom:
        cover(m, r, depth, eave, top, jet, hip)
