"""Воз на оси Mühlwehrtor. Проверка новых GLB листа 51 после обмера плана."""

from pathlib import Path
import json
import sys
import numpy as np
import shapely as sh
from roof_clearance import ROOT, load

sys.path.insert(0, str(ROOT / "art/stadtmodell"))
from plan import read_plan
from routes import corridor, roads, samples, WIDTH, LENGTH


def sweep(route, half_length):
    p, d = samples(route, 0.05)
    v = d * half_length
    w = d[:, ::-1] * [1, -1] * WIDTH / 2
    corners = np.stack([p + v + w, p + v - w, p - v - w, p - v + w], axis=1)
    body = sh.convex_hull(sh.multipoints(np.concatenate((corners[:-1], corners[1:]), axis=1)))
    return sh.union_all(body), len(body)


def check(folder):
    plan = read_plan()
    by = {e["id"]: e for layer in plan.values() for e in layer if e["id"]}
    zone = corridor("muehlwehrtor", by)
    street = roads(plan)["Mühlwehrtor"]
    i = next(i for i, pt in enumerate(street) if np.allclose(pt, zone[0]))
    through, n = sweep([*street[: i + 1], zone[1]], LENGTH / 2)
    straight, k = sweep(zone, 0.001)
    for name in ("Poise", "Dray", "Bore"):
        spec = json.loads((folder / (name + ".json")).read_text())
        clearances = []
        for _, walls in load(spec, folder / "game" / (name + ".glb")):
            # Горизонтальная проекция всех стен и выступов до перекрытия.
            low = walls.faces[walls.low[:, 2] < spec["origin"][2] + 2.5, :, :2]
            outline = sh.convex_hull(sh.multipoints(low.reshape(-1, 2)))
            clearances.append([outline.distance(through), outline.distance(straight)])
        minimum = np.min(clearances, axis=0)
        assert np.all(minimum > 0), (name, minimum)
        print(name, n, k, "запас до воза, м", minimum.round(3))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
