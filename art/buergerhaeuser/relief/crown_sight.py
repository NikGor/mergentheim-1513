"""Девять точек на стене в каждом ярусе. Учитываем высоту ограды по плану двора."""

from pathlib import Path
import sys, json
import numpy as np
import shapely as sh

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "art/krone/hof"))
from ground import FENCE, grade, yard_plan, plan, DECK, i


def sight():
    court = yard_plan()
    points = np.array(
        [[x, z] for x in range(28, 46, 2) for z in range(28, 52, 2) if court.contains(sh.Point(x, z))]
    )
    floor = np.c_[points, i.BASE + grade(points[:, 0]) + 1.65]
    gallery = np.array([[*plan(u, 1.30), i.BASE + DECK + 1.65] for u in np.linspace(-4.2, 4.2, 13)])
    grey = "--grey" in sys.argv
    houses = {
        b["id"]: sh.Polygon(b["outline"])
        for b in i.CITY["buildings"]
        if sh.distance(sh.Point(b["plot"]), court) < (48 if grey else 25)
    }
    fences = sh.multilinestrings(np.array(FENCE))
    keys = ("house_232_298", "house_186_533")
    if grey:
        built = {r["id"] for r in json.loads((Path(sys.argv[2]) / "manifest.json").read_text())["items"]}
        built.update(r["id"] for r in json.loads(Path(__file__).with_name("plots.json").read_text()))
        keys = [
            b["id"]
            for b in i.CITY["buildings"]
            if b["id"] in houses
            and b["id"] not in built
            and b["plot"][0] > court.centroid.x
            and not b["places"]
            and b["model"] in ("kit", "barn")
        ]
    ranked = []
    for key in keys:
        q = np.array(houses[key].exterior.coords)
        if houses[key].exterior.is_ccw:
            q = q[[1, 0, 3, 2, 1]]
        solids = sh.union_all([p for k, p in houses.items() if k != key])
        for origin, eyes in [("yard", floor), ("gallery", gallery)]:
            for j in range(4) if grey else [1, 2, 3]:
                a, b = q[j : j + 2]
                n = np.array([a[1] - b[1], b[0] - a[0]])
                n /= np.linalg.norm(n)
                targets = np.linspace(a, b, 11)[1:-1] + 0.04 * n
                rays = []
                heights = []
                for eye in eyes:
                    if (eye[:2] - a) @ n > 0:
                        rays.extend([[eye[:2], t] for t in targets])
                        heights.extend([eye[2]] * 9)
                if not rays:
                    continue
                lines = sh.linestrings(rays)
                visible = ~sh.intersects(lines, solids)
                hits, ids = sh.get_coordinates(sh.intersection(lines, fences), return_index=True)
                fraction = np.linalg.norm(hits - np.asarray(rays)[ids, 0], axis=1) / sh.length(lines)[ids]
                counts = []
                for h in [1.71, 4.87]:
                    clear = visible.copy()
                    clear[
                        ids[(np.asarray(heights)[ids] * (1 - fraction) + h * fraction) < i.BASE + 1.65]
                    ] = False
                    counts.append(int(clear.sum()))
                if not grey:
                    print(key, origin, len(eyes), j, counts)
                elif counts[1]:
                    # Угол видимой части стены с самой открытой точки.
                    v = np.asarray(rays)[::9, 0] - (a + b) / 2
                    spans = np.linalg.norm(a - b) * (v @ n) * clear.reshape(-1, 9).mean(1)
                    angle = 2 * np.arctan(spans / (2 * (v * v).sum(1)))
                    ranked.append((round(float(angle.max()), 3), key, origin, j, counts))
    for row in sorted(ranked, reverse=True):
        print(*row)


if __name__ == "__main__":
    sight()
