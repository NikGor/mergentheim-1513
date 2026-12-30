"""Манёвр в чистовой геометрии, после измерения пролёта корпуса check.py."""

from surface import *
from shapely import STRtree


def limits():
    obstacles = []
    for f in (W / "main/Krone156.npz", W / "KroneHof.npz"):
        raw = np.load(f)
        t = raw["xyz"].copy()
        if f.name == "Krone156.npz":
            t = t[raw["part"] != "Roadbed"]
            t[:, :, :2] = i.ORIGIN + t[:, :, 0, None] * i.U + t[:, :, 1, None] * i.V
        else:
            t = t[~np.isin(raw["part"], ["Gear", "Ground", "Garden"])]
            t = t[:, :, [1, 0, 2]]
            t[:, :, :2] = [OX, OZ] - t[:, :, :2]
        low = (t[:, :, 2] - grade(t[:, :, 0])).min(1)
        high = (t[:, :, 2] - grade(t[:, :, 0])).max(1)
        tri = t[(low <= 2.095) & (high > -0.015)]
        # Включаем и стоячие грани, у которых нулевая площадь проекции.
        obstacles.extend(sh.convex_hull(sh.multipoints(tri[:, :, :2])))
    # Проверим и упрощённые тела. Два поставленных воза сверяются по полной
    # огибающей ниже, иначе проверка въезда на их собственное место бессмысленна.
    t = np.load(W / "KroneHof_col.npy")[:, :, [1, 0, 2]]
    t[:, :, :2] = [OX, OZ] - t[:, :, :2]
    p = t.mean(1)
    wagons = np.logical_or.reduce([abs(p[:, 0] - place) < 1.056 for place in PARKED])
    wagons &= (p[:, 1] < 34.4) & (p[:, 1] > 28.15)
    low = (t[:, :, 2] - grade(t[:, :, 0])).min(1)
    high = (t[:, :, 2] - grade(t[:, :, 0])).max(1)
    solids = t[(low <= 2.095) & (high > 0.04) & ~wagons]
    obstacles.extend(sh.convex_hull(sh.multipoints(solids[:, :, :2])))
    tree = STRtree(obstacles)
    paths = {d: np.array(list(poses(d, *MOVES[d]))) for d in CENTRES}
    for d, q in paths.items():
        p = np.concatenate(bodies(q))
        ids, dist = tree.query_nearest(p, return_distance=True)
        other = [t[-1] for x in PARKED if x != d for t in bodies(paths[x])]
        mind = min(dist.min(), sh.distance(p, sh.union_all(other)).min())
        print(
            "final",
            d,
            round(mind, 4),
            "m",
            p[ids[0, dist.argmin()]].centroid,
            obstacles[ids[1, dist.argmin()]].centroid,
        )
        assert mind > 0.025
    assert np.isclose(m.degrees(m.atan(SLOPE)), 32)
    assert abs(GROUND - (0.034 + 0.0066 * (i.D - 0.444))) < 0.001


if __name__ == "__main__":
    limits()
