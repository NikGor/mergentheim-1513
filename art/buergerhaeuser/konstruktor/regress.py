"""Пробы второй и третьей приёмки. GEOS разбирает внутренние контуры, тест сверяет уже треугольники."""

from pathlib import Path
import sys
import json
import numpy as np
from shapely import box, Polygon, union_all, Point
from frame import Frame, Mesh, Plane, LIME
from houses import HERE, Plot

sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / ".agents/skills/fachwerk-construction/scripts")
)
from accept import load


def wall(case, lod, folder):
    square = box(0, 0, 2, 2)
    mesh = Mesh(lod, case)
    f = Frame(Plane(mesh, case), square)
    if case == "notch":
        f.beam("stub", 0.8, 1, 0, 0.8, True)
    elif case == "hole":
        f.beam("plug", 0.5, 1.5, 0.5, 1.5)
    elif case == "fork":
        for i, s in enumerate((-1, 1)):
            f.brace(str(i), box(1, 0, 1 + s, 2), (1, 0), (1 + s * 0.75, 2), 0.15)
    else:
        first = f.brace("post", square, (0.35, 0), (1.65, 2), 0.15)
        if case in ("cross", "rail", "unassigned"):
            if case == "rail":
                f.beam("second", 0, 2, 0.97, 1.1)
            else:
                f.brace("second", square, (0.35, 2), (1.65, 0), 0.15)
            if case != "unassigned":
                f.cross("post", "second")
                assert f.pieces["post"][0].equals(first) and len(f.pieces["second"][0].geoms) == 2
    if case == "unassigned":
        try:
            f.close()
        except AssertionError:
            return
        raise AssertionError("Без названной опоры нельзя продолжать")
    f.close()
    fields = [p for p, _, mat in f.pieces.values() if mat == LIME]
    if case in ("hole", "notch"):
        assert len(fields) == 1 and len(fields[0].interiors) == int(case == "hole")
    dest = folder / "sample.npz"
    mesh.save(dest)
    data = np.load(dest)
    xyz = data["xyz"]
    cross = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    assert np.linalg.norm(cross, axis=1).min() > 1e-10
    front = (xyz[:, :, 1].max(1) < 0.01) & (cross[:, 1] < -1e-9) & (data["mat"] == LIME)
    polys = [Polygon(t[:, [0, 2]]) for t in xyz[front]]
    if lod < 2:
        assert (
            union_all(polys)
            .symmetric_difference(
                union_all([Polygon(g.exterior.coords, [h.coords for h in g.interiors]) for g in fields])
            )
            .area
            < 2e-6
        ), (case, lod, union_all(polys), fields)
        assert abs(sum(p.area for p in polys) - union_all(fields).area) < 2e-6
    if case in ("hole", "notch"):
        # Фаска развёрнута через внутреннее ребро. На внешних углах у фасок шов.
        front &= np.ptp(xyz[:, :, 1], axis=1) < 1e-6
        seen = {}
        for p, uv in zip(xyz[front].reshape(-1, 3), data["Metres"][front].reshape(-1, 2)):
            assert np.linalg.norm(seen.setdefault(tuple(p), uv) - uv) < 1e-5
    dest.unlink()


def side_distances(xy, points):
    """Расстояния внутрь от правой и левой стен и от дворовой грани."""
    for start, end in [(1, 2), (3, 0), (2, 3)]:
        dx, dy = xy[end] - xy[start]
        normal = np.array([-dy, dx]) / np.hypot(dx, dy)
        yield (points[..., :2] - xy[start]) @ normal


def skew(lod, row):
    # Параллелограмм с углами 80 и 100 градусов. Длина наклонного бока
    # остаётся паспортной, на уровне поперечины оба края уже сдвинуты.
    angle = np.deg2rad(80)
    x, y = row["depth"] * np.array([np.cos(angle), -np.sin(angle)])
    r = row["width"] / 2
    plot = Plot(row, [[-r, 0], [r, 0], [r + x, y], [-r + x, y]])
    plot.shadows = []
    members = {}

    class Probe(Mesh):
        def face(self, name, mat, points, grain, edge=None, tone=None):
            key = name.split("/")[-1]
            if (
                name.startswith(("tie/", "junction/"))
                or name.startswith(("side", "back", "jet/", "jetGable/", "shop/"))
                and key.startswith(
                    (
                        "rafter",
                        "arm",
                        "leg",
                        "diag",
                        "brace",
                        "plate",
                        "head",
                        "cap",
                        "foot",
                        "frieze",
                        "band",
                        "rail",
                        "collar",
                        "spine",
                        "high",
                        "low",
                        "up",
                        "down",
                        "beam",
                        "base",
                        "joist",
                        "left",
                        "right",
                        "masonry",
                        "post",
                        "king",
                        "sill",
                    )
                )
            ):
                members.setdefault(name, []).extend(points)
            super().face(name, mat, points, grain, edge, tone)

    mesh = Probe(lod, row["id"])
    mesh.omit_hidden = True
    plot.shop(mesh)
    plot.rooms(mesh)
    plot.jetty(mesh)
    plot.yard(mesh)
    for s in (-1, 1):
        plot.side(mesh, s)
    if lod != 2:
        plot.corners(mesh)
    for rear in (False, True):
        plot.gable(mesh, rear)
    assert ("tie/band" if lod == 2 else "tie/carrier") in members
    assert any("/diag" in name for name in members)
    for name, points in members.items():
        right, left, back = side_distances(plot.xy, np.asarray(points))
        assert min(right.min(), left.min(), back.min()) >= -1e-6, (
            row["asset"],
            lod,
            name,
            right.min(),
            left.min(),
            back.min(),
        )
        if name == "tie/carrier":
            for distance in (left, right):
                assert abs(distance.min() - 0.188) < 1e-7
    return len(members)


def plot_profiles(folder):
    for row in json.loads((HERE / "plots.json").read_text()):
        label = row["asset"]
        xy = np.load(folder / (label + ".npy"))
        for lod in range(3):
            members = skew(lod, row)
            # В уже собранном GLB измеряем торцы при обеих кромках поперечины
            # и все углы обвязок. Исключаем выступающие хвосты стропил и створки.
            triangles = np.concatenate(
                [
                    t
                    for _, mat, t, _, _ in load(folder / (label + ".glb"), lod)
                    if mat in ("mat_rubble", "mat_oak_old")
                ]
            )
            pts = triangles.reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]
            _, y, z = pts.T
            right, left, rear = side_distances(xy, pts)
            body = (y >= 0.001) & (z <= 5.46) & (rear > -0.1)
            for d in (right, left):
                assert d[body].min() >= -1e-5, (label, lod, pts[body][d[body].argmin()])
                at_corner = (abs(d) < 0.42) & (z <= 5.861)
                assert rear[at_corner].min() >= -1e-5
                top = (abs(rear) < 0.26) & (abs(z - 5.86) < 0.012)
                assert d[top].min() >= -1e-5
                if lod != 2:
                    bearing = xy[2, 1] / (5 if label == "Rope" else 4)
                    for depth in (bearing - 0.107, bearing + 0.107):
                        for h in (2.56, 2.77):
                            section = (abs(y - depth) < 1e-5) & (abs(z - h) < 1e-5)
                            assert np.any(abs(d[section] - 0.188) < 1e-5), (label, lod, depth, h)
            print("PASS skew 80/100", label, lod, members, "members and GLB profiles")


def surfaces(path, lod):
    return np.concatenate([t for _, _, t, _, _ in load(path, lod)])


def plane(tri, axis, x):
    subset = tri[(abs(tri[:, :, axis] - x) < 1e-5).all(1)]
    n = np.cross(subset[:, 1] - subset[:, 0], subset[:, 2] - subset[:, 0])
    return [Polygon(np.delete(t, axis, axis=1)) for t in subset[n[:, axis] > 0]]


def profiles(folder):
    for lod in (0, 1):
        tri = surfaces(folder / "Weber.glb", lod)
        for h, x, z in [(1.15, -2, -0.06), (4.09, -1.62, 0.165), (4.09, 1.7, 0.165)]:
            region = box(x - 0.12, z - 0.022, x + 0.12, z + 0.022)
            pieces = [g.intersection(region) for g in plane(tri, 1, h)]
            assert abs(sum(g.area for g in pieces) - region.area) < 1e-7
            assert union_all(pieces).covers(Point(x, z))
        if not lod:
            for x in (-2.556, -0.642):
                for sign in (-1, 1):
                    face = plane(tri[:, ::sign] * [sign, 1, 1], 0, x * sign + 0.042)
                    area = box(0.67, 0, 0.96, 0.20)
                    panels = [g.intersection(area) for g in face]
                    assert len(face) > 1 and sum(g.area for g in panels) - union_all(panels).area < 1e-7
                    assert not union_all(panels).intersects(box(0.65, 0, 0.689, 0.041))
    print("PASS 4 cheeks, 6 sill profiles")
    if len(sys.argv) == 2:
        return
    for label in ("Ochsengasse15", "Ochsengasse45"):
        tri = surfaces(folder / (label + ".glb"), 1)
        slope = tri[(np.abs(tri[:, :, 0] + 2.98) < 1e-5).all(1) & (tri[:, :, 2].max(1) > 0.9)]
        assert len(slope) and slope[:, :, 2].min() < 0
    print("PASS 2 canopies")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if len(sys.argv) > 2:
        profiles(folder)
        sys.exit(0)
    for case in ("single", "fork", "cross", "rail", "notch", "hole", "unassigned"):
        for level in range(3):
            wall(case, level, folder)
    print("PASS contours 7 x 3")
    plot_profiles(folder)
    profiles(folder)
