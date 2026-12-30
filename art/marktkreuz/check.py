"""Обмер моделей креста после общего экспорта. Вторым прогоном подать GLB из пробного города."""

import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / p) for p in ("tools", "art/stadtmodell", "art/strassen/markt")]
from stadtaufbau.geometry import Model, Surface
from platz import CROSS, wheel


def inspect(path):
    row = json.loads((HERE / "city.json").read_text())
    assert row["replaces"] == ["SM_marktkreuz_1", "SM_marktkreuz_2"]
    assert np.array_equal(row["origin"][:2], CROSS)
    model = Model(path)
    col = "COL_Marktkreuz"
    assert col in model.nodes
    for level, limit in enumerate((6000, 1500, 200)):
        name = f"SM_Marktkreuz_LOD{level}"
        materials = {}
        count = 0
        for batch in model.batches(name):
            attrs = batch["attributes"]
            assert {"TEXCOORD_0", "TEXCOORD_1", "TANGENT", "COLOR_0"} <= attrs.keys()
            for accessor in attrs.values():
                assert np.isfinite(model.array(accessor)).all()
            material = model.data["materials"][batch["material"]]["name"]
            points = model.array(attrs["POSITION"])
            faces = model.array(batch["indices"]).reshape(-1, 3)
            materials[material] = points[faces]
            a, b, c = materials[material].transpose(1, 0, 2)
            assert np.all(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1.0e-10)
            count += len(faces)
        assert count <= limit and len(materials) <= 2
        assert set(materials) == ({"MAT_Limestone", "MAT_Iron"} if level < 2 else {"MAT_Limestone"})
        stone = materials["MAT_Limestone"]
        p = stone.reshape(-1, 3)
        peak = p[:, 1].max()
        span = np.ptp(p[(2.29 <= p[:, 1]) & (p[:, 1] < 2.7), 0])
        assert abs(peak - 3.2) < 0.012 and 1.33 < span < 1.50
        if level < 2:
            pin = materials["MAT_Iron"]
            # Размеры в плоскости наклонённой полосы, затем глубина относительно камня.
            q = pin.reshape(-1, 3)
            x, y, z = q.T
            across = (y - 0.24 * x) / np.hypot(1.0, 0.24)
            assert 0.15 < np.ptp(x) < 0.165 and 0.01 < np.ptp(across) < 0.017
            face = Surface(stone[:, :, [0, 2, 1]] * [1.0, -1.0, 1.0])
            relief = np.array([-c - face.height([a, b]) for a, b, c in q])
            assert all(relief[x * side > 0.04].min() < -0.032 for side in (-1, 1))
            assert 0.003 < relief.max() < 0.013
            print(
                "Скоба, мм. Ширина %.2f, выступ %.2f, заглубление %.2f"
                % (np.ptp(across) * 1000, relief.max() * 1000, -relief.min() * 1000)
            )
        print(
            name,
            count,
            "треугольников,",
            len(materials),
            "мат., высота %.4f, размах %.4f м" % (peak, span),
        )
        # Вертикальная проекция ниже гнезда. Верхнюю ступень нельзя мерить через плечи.
        stairs = Surface(stone[stone[:, :, 1].max(axis=1) < 0.39])
        for x, z in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            for r, h in [(0.87, 0.165), (0.52, 0.342)]:
                height = stairs.height([r * x, r * z])
                assert abs(height - h) < 0.025, (level, r, height)
    points = model.points(col)
    z = np.linspace(59, 67, 401)
    centers = wheel(z)
    # Проекция половины поперечника и длины крытого воза на ось X при повороте.
    slope = np.gradient(centers, z)
    gap = (
        (centers - (1.03 + 3.119 * abs(slope)) / np.sqrt(1 + slope**2)).min()
        - CROSS[0]
        - points[:, 0].max()
    )
    assert gap > 1.5
    print("Запас до коллизии вдоль X не меньше %.3f м" % gap)
    ground = path.with_name("marktplatz.glb")
    if ground.exists():
        market = Model(ground)
        for obj in ["SM_Marktplatz_LOD0", "COL_Marktplatz"]:
            height = market.floor(obj, True).height(CROSS)
            print(obj, "%.6f м" % height)
            assert abs(height - row["origin"][2]) < 0.001


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
