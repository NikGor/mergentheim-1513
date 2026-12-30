"""Просвет от улицы до двора в узких стыках D40. На входе каталог пробных GLB."""

import json
from itertools import product
from pathlib import Path
import sys

import numpy as np
from shapely import Polygon

from roof_clearance import HERE, ROOT, axes, load

PAIRS = (
    (31, 30), (30, 29), (68, 67), (57, 56), (56, 55), (118, 119),
    (28, 7), (174, 175), (83, 84), (87, 88), (94, 95),
)


def wall(spec, side):
    origin = np.array(spec["origin"][:2])
    plan = np.array(spec["corners"]) * [1, -1]
    return plan[side] @ axes(np.array(spec["street"]) - origin).T + origin


def section(a, b):
    # Рёбра от улицы во двор. Средняя линия только на общей длине стен.
    first, second = min(
        product(*[[wall(s, pair) for pair in ([0, 3], [1, 2])] for s in (a, b)]),
        key=lambda pair: np.linalg.norm(pair[1] - pair[0]),
    )
    axis = np.diff(first + second, axis=0)[0]
    axis /= np.linalg.norm(axis)
    normal = np.array([-axis[1], axis[0]])
    edges = np.array([first, second])
    along = edges @ axis
    overlap = [along[:, 0].max(), along[:, 1].min()]
    assert overlap[1] > overlap[0]
    cross = np.array([np.interp(overlap, line @ axis, line @ normal) for line in edges])
    mid = cross.mean(0)
    width = np.abs(np.diff(cross, axis=0)).min()
    assert 0 < width < 0.15
    start, end = np.outer(overlap, axis) + np.outer(mid, normal)
    axis = (end - start) / np.linalg.norm(end - start)
    lo = max(s["origin"][2] for s in (a, b))
    hi = min(s["origin"][2] + s["eave"] for s in (a, b))
    offsets, heights = np.meshgrid(np.linspace(-.48, .48, 13) * width, np.arange(lo + .01, hi, .02))
    return start, axis, np.stack((offsets, heights), axis=-1).reshape(-1, 2)


def blocked(level, start, axis, samples):
    # Проекция вдоль луча. Для каждой стороны учитываем только лицевые грани.
    triangles = np.concatenate([skin.faces for skin in level])
    cross = (triangles[:, :, :2] - start) @ [-axis[1], axis[0]]
    faces = np.stack((cross, triangles[:, :, 2]), axis=-1)
    faces = faces[(faces.min(1) <= samples.max(0)).all(1) & (faces.max(1) >= samples.min(0)).all(1)]
    hits = np.zeros((2, len(samples)), dtype=bool)
    for a, b, c in faces:
        u, v = b - a, c - a
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1e-10:
            continue
        x, y = (samples - a).T
        r = (x * v[1] - y * v[0]) / det
        t = (y * u[0] - x * u[1]) / det
        hits[int(det > 0)] |= (r >= -1e-8) & (t >= -1e-8) & (r + t <= 1 + 1e-8)
    return hits


def inspect(folder):
    city = json.loads((ROOT / "art/haeuser/stadt.json").read_text())
    by = {b["label"]: b for b in city["buildings"]}
    names = {r["id"]: r["asset"] for r in json.loads((HERE / "plots.json").read_text())}
    errors = 0
    for i, j in PAIRS:
        pair = [by[f"Haus_{n:03}"] for n in (i, j)]
        gap = Polygon(pair[0]["outline"]).distance(Polygon(pair[1]["outline"]))
        if gap >= .15:
            print(f"{i:03}/{j:03} вне обмера, {gap:.3f} м")
            continue
        keys = [names[x["id"]] for x in pair]
        # В рабочей папке обмеряем копию после обработки кромок, как roof_clearance.
        paths = [folder if (folder / (k + ".json")).is_file() else HERE for k in keys]
        specs = [json.loads((d / (k + ".json")).read_text()) for k, d in zip(keys, paths)]
        models = []
        for key, path in zip(keys, paths):
            glb = path / (key + ".glb")
            prepared = path / "game" / glb.name
            models.append(prepared if path != HERE and prepared.is_file() else glb)
        start, axis, samples = section(*specs)
        hits = [
            [blocked(level, start, axis, samples) for level in load(spec, path)]
            for spec, path in zip(specs, models)
        ]
        missed = np.array([~(a | b) for a, b in product(*hits)])
        left = samples[missed.any(axis=(0, 1))]
        result = f"{i:03}/{j:03} {gap:.3f} м, просветов {missed.sum()}/{missed.size}"
        if len(left):
            result += f", высоты {left[:, 1].min():.3f}–{left[:, 1].max():.3f}, LOD {np.flatnonzero(missed.any(axis=(1, 2)))}"
            errors += 1
        print(result)
    return errors


if __name__ == "__main__":
    sys.exit(inspect(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE))
