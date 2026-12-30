"""Метрическая проверка формы. Берём реальные меши вокруг улицы до общей обработки кромок."""

import json
from pathlib import Path
import sys
import numpy as np
from dimensions import HERE, P, R, EAVE, GATE, RADIUS, SPRING, D, UV


def court(folder):
    """От задних пят арки до углов настила. Контур в плане X, Z."""
    from shapely import Polygon, contains_xy

    with np.load(folder / "Berlichingen.npz") as data:
        xyz, part, uv = data["xyz"], data["part"], data["Metres"]
        poles = (part == "Sight") & (data["mat"] == "Oak_Old") & (np.ptp(xyz[:, :, 2], axis=1) > 2)
        assert poles.any() and np.allclose(np.ptp(xyz[poles, :, 2], axis=1), np.ptp(uv[poles, :, 0], axis=1))
        shade = xyz[part == "Sight"].reshape(-1, 3)[:, :2]
        well = xyz[part == "Well10"].reshape(-1, 3)[:, :2]
    a, start = shade.min(0)
    b, end = shade.max(0)
    bounds = np.array([(GATE - RADIUS, D), (GATE + RADIUS, D), (b, start), (b, end), (a, end), (a, start)])
    plot = Polygon(bounds)
    assert contains_xy(plot.buffer(0.00001), *np.vstack([shade, well]).T).all()
    print("Контур двора, м²", round(plot.area, 3), "X,Z", np.round(bounds @ UV.T + P[:2], 5).tolist())


def inspect(folder):
    row = json.loads((HERE / "city.json").read_text())
    assert row["replaces"] == ["SM_berlichingen"] and np.allclose(row["origin"], P)
    data = np.load(folder / "forms.npz")
    tag = data["part"]
    tri = data["xyz"]
    main = tri[tag != "Sight"]
    assert len(main) <= 45000
    print("Треугольники", len(main))
    print("Фасад, стена, ворота и верх арки", 2 * R, EAVE, 2 * RADIUS, SPRING + RADIUS)
    for k, s in (("Axle", -1), ("Reiff", 1)):
        pts = np.load(folder / (k + ".npy"))
        gap = (s * pts[:, :, 0]).min() - (s * main[:, :, 0]).max()
        print(k, "зазор по X, мм", round(gap * 1000, 1))
        assert gap > 0.025

    def depth(batch, x, z):
        a, b, c = batch.transpose(1, 0, 2)
        u = b - a
        v = c - a
        denominator = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]
        denominator[np.abs(denominator) < 1.0e-10] = np.nan
        dx = x - a[:, 0]
        dz = z - a[:, 2]
        s = (dx * v[:, 2] - dz * v[:, 0]) / denominator
        t = (dz * u[:, 0] - dx * u[:, 2]) / denominator
        keep = (s >= -1.0e-6) & (t >= -1.0e-6) & (s + t <= 1.0 + 1.0e-6)
        return a[keep, 1] + s[keep] * u[keep, 1] + t[keep] * v[keep, 1]

    for key, x, z, minimum, maximum in [
        ("проезд", GATE - 0.58, 1.49, 0.258, 0.28),
        ("калитка", GATE + 0.474, 1.375, 0.36, 0.45),
        ("дверь", 0.081, 1.658, 0.21, 0.23),
        ("закладка", -4.63, 0.713, 0.003, 0.06),
        ("погреб", -2.23, 0.56, 0.52, 0.61),
        ("шов", 1.56, 2.25, 0.06, 0.073),
    ]:
        distance = depth(main, x, z).min()
        print(key, "глубина, мм", round(1000 * distance, 1))
        assert minimum < distance < maximum
    # Приоткрытая калитка. Луч проходит сквозь обе стены проезда до well_10.
    assert not len(depth(main, 4.382, 1.65))
    well = depth(np.load(folder / "Well.npy"), 4.382, 0.57)
    assert well.min() > 12
    print("Сквозной луч до колодца, м", round(well.min(), 3))
    lane = np.load(folder / "Lane.npy")[:, :, [0, 2, 1]]
    h = depth(lane, 0.0, 0.0).max() + P[2]
    print("Земля в оси порога", round(h, 6))
    assert abs(h - P[2]) < 0.01


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
    if "--court" in sys.argv:
        court(Path(sys.argv[1]))
