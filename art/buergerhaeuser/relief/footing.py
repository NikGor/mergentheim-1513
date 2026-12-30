"""Два ряда на растворе. Ширина и откол кромок по цоколю версии III."""

from random import Random
from section import STONE, d, cut


def courses(p, a, b):
    rng = Random(f"{p.mesh.seed}/footing/{a:.3f}")
    # Ступенчатая постель уходит под брус и непрерывно закрывает швы.
    low, high = d("foot"), d("plinth")
    cut(
        p,
        "bed",
        a,
        b,
        [
            (0.20, -1.56),
            (low + 0.029, -1.56),
            (low + 0.029, 0.19),
            (high + 0.025, 0.192),
            (high + 0.025, 0.36),
            (0.20, 0.36),
        ],
        STONE,
    )
    for row, (sill, top, depth, width) in enumerate(
        [(-0.077, 0.19, low, 0.401), (0.19, 0.36, high, 0.336)]
    ):
        if p.name == "yard":
            # В заднем цоколе виноградаря более короткий камень,
            # чтобы скос кромки не вырождался при обтёске.
            width *= 2.21 if p.mesh.seed == "house_Tendril" else 3.4
        if p.mesh.broad:
            width *= 1.28 if row else 1.34
        if getattr(p.mesh, "estate", False):
            width *= 1.83
        if not row:
            start, end = a, b
        a, b = start, end
        radius = getattr(p.mesh, "quoin_radius", 0)
        if radius and abs(a + radius) < 0.001:
            a = quoin(p, a, -1, row, sill, top, depth, b - a)
        if radius and abs(b - radius) < 0.001:
            b = quoin(p, b, 1, row, sill, top, depth, b - a)
        if b - a < 0.001:
            continue
        n = max(1, round((b - a) / width))
        # Перевязка и небольшое отклонение от шнура. Торцы у порога прямые.
        seams = [a] + [a + (i + rng.uniform(-0.21, 0.21)) * (b - a) / n for i in range(1, n)] + [b]
        for j, (l, h) in enumerate(zip(seams, seams[1:])):
            key = f"stone{a}/{row}/{j}"
            joint = 0.006 if p.mesh.broad else 0.003
            left, right = l + joint, h - joint
            z0 = sill + rng.uniform(0.002, 0.006)
            z1 = top - rng.uniform(0.002, 0.006)
            chip = rng.uniform(0.014, 0.048)
            pts = [
                (left + rng.uniform(0.001, 0.013), z0),
                (right - rng.uniform(0.001, 0.012), z0 + 0.004),
                (right, z1 - rng.uniform(0.012, 0.036)),
                (right - chip, z1 - 0.005),
                (left + rng.uniform(0.003, 0.012), z1),
            ]
            if j % 2:
                pts = [(l + h - x, z) for x, z in reversed(pts)]
            # Лицо, сколы и скошенный верх замыкаются на кладке в глубине.
            face = []
            back = []
            t = depth + rng.uniform(-0.006, 0.005)
            mid = (l + h) * 0.5
            for x, z in pts:
                up = z > z0 + 0.10
                face.append(
                    p.point(
                        x + (mid - x) * rng.uniform(0.016, 0.054),
                        z - rng.uniform(0.008, 0.025) if up else z + 0.004,
                        t + rng.uniform(-0.004, 0.004),
                    )
                )
                back.append(p.point(x, z, depth + 0.029 if not row else depth + 0.025))
            p.mesh.face(key, STONE, face, p.u)
            for i in range(len(pts)):
                if not row and not i:
                    continue
                k = (i + 1) % len(pts)
                p.mesh.face(key, STONE, [face[i], back[i], back[k], face[k]], p.u)


def quoin(p, x, sign, row, sill, top, depth, span):
    # Длинная сторона нижнего камня на фасаде, верхнего — на торце.
    # Конец лежит на постели за поперечной плоскостью угла.
    long, short = 0.428, 0.216
    along, back = (short, long) if row else (long, short)
    # Угловой камень доходит до порога. Не оставляем за ним тонкий обломок.
    if along + 0.075 > span:
        along = span
    outer = x + sign * (0.01 - depth)
    inner = x - sign * along
    p.block(
        "quoin" + str(sign) + str(row),
        STONE,
        *sorted((outer, inner)),
        sill + 0.004,
        top - 0.004,
        depth - 0.008,
        back,
        grain=(1, 0),
    )
    return inner
