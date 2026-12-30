"""Проверка трёх GLB листа 29 в осях игры. Запуск после blender.py."""

from pathlib import Path
import sys
import json
import numpy as np
import shapely as geo
from haul import envelope, path
from form import Model, ground


def exported(folder):
    specs = json.loads((folder / "placement.json").read_text())
    assert len(specs) == len({r["asset"] for r in specs}) == 3
    assert {s for r in specs for s in r["replaces"]} == {f"SM_schoental_{i}" for i in [1, 2, 3]}
    combined = []
    total_lod = np.zeros(3, dtype=int)
    entries = json.loads((Path(__file__).with_name("city.json")).read_text())
    for row in specs:
        name = row["asset"]
        model = Model(folder / (name + ".glb"))
        item = next(it for it in entries if it["asset"] == name)
        assert row["years"] == item["house_age"]["years"]
        assert row["replaces"] == item["replaces"]
        assert np.allclose([*row["origin"], row["height"]], item["origin"])
        for lod in range(3):
            sets = model.batches(f"SM_{name}_LOD{lod}")
            total_lod[lod] += sum(len(model.array(p["indices"])) // 3 for p in sets)
            assert len(sets) <= [12, 8, 4][lod]
            assert all(
                {"TEXCOORD_0", "TEXCOORD_1", "COLOR_0", "TANGENT"} <= p["attributes"].keys() for p in sets
            )
        prims = model.batches(f"SM_{name}_LOD0")
        assert 0 < len(prims) <= 12
        shift = np.array([row["origin"][0], row["height"], row["origin"][1]])
        count = 0
        for prim in prims:
            attrs = prim["attributes"]
            for key in ["POSITION", "NORMAL", "TANGENT", "COLOR_0", "TEXCOORD_0", "TEXCOORD_1"]:
                assert np.isfinite(model.array(attrs[key])).all(), (name, key)
            idx = model.array(prim["indices"]).reshape(-1, 3)
            vertices = model.array(attrs["POSITION"])[idx] + shift
            a, b, c = vertices.transpose(1, 0, 2)
            area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
            assert area.min() > 1e-10, (name, area.min(), a[area.argmin()])
            count += len(vertices)
            if model.data["materials"][prim["material"]]["name"] != "MAT_Earth":
                combined.append(vertices)
        print(name, count, len(prims))
        assert count == len(np.load(folder / (name + ".npz"))["mat"])
    total = sum(len(np.load(folder / (r["asset"] + ".npz"))["mat"]) for r in specs)
    print("Combined LOD0", total, "reserve", round((60000 - total) / 600, 2))
    print("All LOD", total_lod)
    assert np.all(total_lod <= [45000, 12000, 1200])
    return np.concatenate(combined)


def obstacles(tri, hi):
    # Верхние части арки срезаем по высоте габарита до проекции в план.
    tri = tri[(tri[:, :, 1].min(axis=1) <= hi) & (tri[:, :, 1].max(axis=1) > 0.11)]
    over = tri[:, :, 1].max(axis=1) > hi
    shapes = geo.convex_hull(geo.multipoints(tri[~over][:, :, [0, 2]])).tolist()
    for points in tri[over]:
        poly = []
        for a, b in zip(points, np.roll(points, 1, axis=0)):
            if (a[1] <= hi) != (b[1] <= hi):
                poly.append(b + (a - b) * ((hi - b[1]) / (a[1] - b[1])))
            if a[1] <= hi:
                poly.append(a)
        shapes.append(geo.MultiPoint(np.array(poly)[:, [0, 2]]).convex_hull)
    return geo.STRtree(shapes)


def check(tri):
    h = max(ground.height((x, z)) for x in (-118.9, -117.5, -116.1) for z in range(-52, -40)) + 0.023
    tree = obstacles(tri, h + 3.65)
    for args in [(1, -53.0, 5.5), (-1, -55.975, 5.5, 40)]:
        for name, tracks in envelope(path(*args)).items():
            ids, d = tree.query_nearest(tracks, return_distance=True)
            i, j = ids[:, np.argmin(d)]
            print(args[0], name, len(tracks), round(float(d.min()), 4), i, tree.geometries[j])
            assert d.min() > 0.099
    line = geo.LineString([(-117.5, -38), (-117.5, -54.4)])
    _, gap = tree.query_nearest(line, return_distance=True)
    print("Passage", h, "half-width", gap.min())
    assert gap.min() >= 1.4
    print("Passage OK")


def section(folder):
    """Фасад с каменным первым этажом. Ноль по кладке, верх по стойке над ней."""
    from wandprofil import level

    model = Model(folder / "Durchfahrt.glb")
    pts = []
    mats = []
    for prim in model.batches("SM_Durchfahrt_LOD0"):
        key = model.data["materials"][prim["material"]]["name"]
        if key not in ("MAT_Oak_Old", "MAT_Lime", "MAT_Rubble"):
            continue
        pos = model.array(prim["attributes"]["POSITION"])[:, [0, 2, 1]] * [1, -1, 1]
        pos[:, :2] += np.array([-117.5, 41.441176]) - pos[:, 2:] * [0.002, -0.0024]
        idx = model.array(prim["indices"]).reshape(-1, 3)
        pts.append(pos[idx])
        mats.extend([key] * len(idx))
    tris = np.concatenate(pts)
    mats = np.array(mats)
    for start, delta, count in [
        ([-128.6, 42.071, 0], [18.6, -0.794], 10),
        ([-110.0, 50.51, 0], [-18.6, 0.79], 9),
    ]:
        n = np.linalg.norm(delta)
        u = np.array([*delta, 0]) / n
        x, y, z = (
            (tris - start) @ np.column_stack([u, [0.0, 0.0, 1.0], np.cross(u, [0, 0, 1])])
        ).transpose(2, 0, 1)

        def det(a, b, c, d):
            return a * d - b * c

        ax, bx, cx = x.T
        ay, by, cy = y.T
        den = det(bx - ax, by - ay, cx - ax, cy - ay)
        valid = abs(den) > 1e-10
        den[~valid] = 1.0

        def hit(a, b):
            s = det(a - ax, b - ay, cx - ax, cy - ay) / den
            t = det(bx - ax, by - ay, a - ax, b - ay) / den
            ok = valid & (s >= -1e-5) & (t >= -1e-5) & (s + t <= 1.00001)
            depths = z[:, 0] * (1 - s - t) + z[:, 1] * s + z[:, 2] * t
            k = np.argmax(np.where(ok, depths, -np.inf))
            assert ok[k]
            return depths[k], mats[k]

        width = (n - 0.187) / count
        bot = 4.97 + 0.186
        top = 6.93 - 0.194
        # Под нахлёстом ригель выбран по обеим кромкам, посередине лицо раскоса.
        samples = {
            "post": (0.09, 5.63),
            "plate": (0.64, 5.05),
            "lap": ((width + 0.187) / 2, (bot + top) / 2),
            "rail": (0.48, bot + 0.747),
            "tenon": (width + (width + 0.187) / 2, (bot + top) / 2),
            "core": (0.52, 5.47),
            "tip": (0.16, 4.84),
        }
        measured = {}
        for role, (a, b) in samples.items():
            value, material = hit(a, b)
            assert material == ("MAT_Lime" if role == "core" else "MAT_Oak_Old"), (role, material, a, b)
            mm = round(1000 * (value - 0.155), 2)
            assert abs(mm - 1000 * level(role)) < 0.2, (role, mm)
            measured[role] = mm
        on_field = (mats == "MAT_Lime")[:, None] & (z > 0.10) & (z < 0.156) & (y > 4.99)
        edge = round(1000 * (z[on_field].min() - 0.155), 2)
        assert -20.1 <= edge < -15
        print("D37 B", count, measured, "edge", edge)


if __name__ == "__main__":
    check(exported(Path(sys.argv[1])))
    section(Path(sys.argv[1]))
