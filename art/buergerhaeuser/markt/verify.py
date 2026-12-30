"""X, длинная связь, опора, бюджет, герметичность со стороны помещений."""

from build import LapFrame, Market, PLOTS, Plane, generation
from collections import Counter
import json
from pathlib import Path
import numpy as np
from shapely import box, union_all
from shapely.affinity import scale
import sys
from frame import Mesh
from stadtaufbau.assemble import Model


def laps():
    assert [generation(y).spacing for y in (1399, 1400, 1444, 1445, 1475, 1476, 1505, 1506)] == [
        2.8,
        2.45,
        2.45,
        1.95,
        1.95,
        1.15,
        1.15,
        1.02,
    ]
    for lod in range(3):
        for kind in ("x", "rail", "unassigned"):
            for width in (1.82, 2.0, 2.18):
                frame = LapFrame(Plane(Mesh(lod, "lap"), "bay"), box(0, 0, width, 4))
                a = frame.brace("a", frame.shape, (0.21, 0), (width - 0.21, 4))
                if kind == "rail":
                    b = frame.beam("b", 0, width, 1.91, 2.1)
                else:
                    b = frame.brace("b", frame.shape, (0.21, 4), (width - 0.21, 0))
                if kind == "unassigned":
                    try:
                        frame.close()
                    except AssertionError:
                        continue
                    raise AssertionError("Допущен нахлёст")
                frame.lap("a", "b")
                assert frame.rear["b"].equals(b) and frame.pieces["a"][0].equals(a)
                assert frame.rear["a"].intersection(b).area < 1e-8
                assert frame.pieces["b"][0].intersection(a).area < 1e-8
                frame.close()
    print("PASS 27 joints")


def mirror(house, rooms):
    """Проверка из method.md по световым проёмам, без теней и перспективы."""
    assert sum(r["lights"] > 1 for r in rooms) == 1
    apertures = []
    for r in rooms:
        n = r["lights"]
        assert (n > 1) == (r["room"] == "stube")
        assert 0.25 < r["clear_width"] < 0.45 and r["height"] > r["clear_width"] * 1.6
        sill = r["sill"]
        apertures.append(box(r["left"], sill, r["right"], sill + r["height"]))
    windows = union_all(apertures)
    mirrored = scale(windows, xfact=-1, origin=(0, 0))
    overlap = windows.intersection(mirrored).area / windows.area
    assert overlap < 0.65
    print("Mirror", house.label, round(overlap, 4))


def finishes(out):
    tones = {}
    for key in PLOTS:
        house = Market(key)
        name = house.label
        pose = json.loads((out / (name + ".pose")).read_text())
        mirror(house, pose["upper_rooms"])
        assert pose["house_age"]["years"] == house.years
        assert len(pose["traces"]) == int(name != "Vintner")
        for trace in pose["traces"]:
            assert trace["year"] == house.years["alteration"] and trace["reason"]
        with np.load(out / (name + "0.npz")) as data:
            street = (data["part"] == "Street") & (data["xyz"][:, :, 2].min(1) > 3.1)
            tones[name] = np.array(
                [data["Wear"][street & (data["mat"] == k), :, 3].mean() for k in ("Lime", "Oak_Old")]
            )
    print("Wear.A upper street", tones)
    assert np.all(tones["Vintner"] < tones["Spinner"]) and np.all(tones["Spinner"] < tones["Salt"])


def verify(out):
    finishes(out)
    for key in PLOTS:
        house = Market(key)
        path = out / (house.label + ".glb")
        model = Model(path)
        triangles = np.concatenate([v[f] for v, _, f in model.triangles("COL_" + house.label)])
        assert len(triangles) == 12
        edges = Counter(
            tuple(sorted((tuple(a), tuple(b))))
            for tri in triangles
            for a, b in zip(tri, np.roll(tri, 1, axis=0))
        )
        assert len(edges) == 18 and set(edges.values()) == {2}
        for x, y in house.xy:
            for z in (-1.56, 5.75):
                assert np.min(np.linalg.norm(triangles.reshape(-1, 3) - [x, z, -y], axis=1)) < 0.00001
        print("PASS COL", house.label)
    verdicts = []
    for lod in range(3):
        reports = json.loads((out / f"result{lod}.json").read_text())
        assert len(reports) == 3
        for report in reports:
            assert report["code"] == 0 and report["walls"] == 4 and report["lod"] == lod
            report["file"] = Path(report["file"]).name
            verdicts.append(report)
    (out / "accept.json").write_text(json.dumps(verdicts, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    laps()
    if len(sys.argv) > 1:
        verify(Path(sys.argv[1]))
