"""Жилые стены в переулках. С торца видны сени и тёплая комната."""

import numpy as np
from section import Plane, OAK, base, d


def facade(s):
    # Знак оси вдоль стены и положения окон заданы до подгонки по контуру.
    side, lower, upper = {
        "Pear": (-1, (-0.63, 1.07), (0.41, 1.44)),
        "Prune": (1, (-4.62, 0.92), (1.72, 1.68)),
        "Twig": (1, (1.59, 0.78), (-0.74, 2.23)),
        "Whorl": (1, (-1.89, 1.21), (2.57, 0.96)),
        "Apron": (1, (2.01, 0.86), (-2.79, 1.76)),
    }[s["asset"]]
    s["return_wall"] = dict(side=side, lower=lower, upper=upper)


def side_wall(p, a, b, s):
    from bays import tier

    base(p, a, b)
    p.block("plate", OAK, a, b, 0.36, 0.534, d("plate"), 0.20)
    p.block("head", OAK, a, b, s["eave"] - 0.18, s["eave"], d("plate"), 0.20)
    side = s["return_wall"]
    small = dict(
        s,
        stall_wall=True,
        frame_type="storeyed",
        trade="",
        apron=False,
        lower=[(*side["lower"], "vent", 0)],
        upper=[(*side["upper"], "wood" if s["asset"] in ("Pear", "Whorl") else "grille", 0)],
    )
    for high in (False, True):
        lo = a - (s["jetty"] if high and p.u[1] > 0 else 0)
        hi = b + (s["jetty"] if high and p.u[1] < 0 else 0)
        q = Plane(p.mesh, p.name + str(int(high)), p.point((lo + hi) / 2, 0, 0), p.u)
        tier(q, (hi - lo) / 2, small, high, False)
        z = s["datum"]
        p.block("belt", OAK, lo, hi, z if high else z - 0.286, z + 0.282 if high else z, d("plate"), 0.20)


def mend_fields(m):
    """После подгонки участка соединить почти совпавшие вершины затирки.
    У узких клиньев на сердцевине поля MikkTSpace теряет касательную.
    Работаем внутри одного куска обмазки. Линию стыка с деревом не двигаем.
    """
    from section import LIME

    weld = {}
    for part, mat, tri, _, _, phase, *rest in m.faces:
        if mat != LIME or not np.all(rest[-2] < 0):
            continue
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if np.linalg.norm(tri[i] - tri[j]) < 0.0019:
                left, right = sorted((tuple(tri[i]), tuple(tri[j])))
                if left != right:
                    weld[part, phase, right] = left
    if not weld:
        return
    faces = []
    for f in m.faces:
        part, mat, tri, _, _, phase, *_ = f
        if mat == LIME:
            for i, pt in enumerate(tri):
                tri[i] = weld.get((part, phase, tuple(pt)), pt)
            if len(set(map(tuple, tri))) < 3:
                continue
        faces.append(f)
    m.faces = faces
