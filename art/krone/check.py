"""Проверка сквозного габарита прямо по игровым треугольникам, включая петли и ясли."""

from pathlib import Path
import math
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / ".agents/skills/fachwerk-construction/scripts"))
from accept import load


def clip(points, axis, end, sign):
    out = []
    for a, b in zip(points, points[1:] + points[:1]):
        first, second = (a[axis] - end) * sign, (b[axis] - end) * sign
        if first >= 0:
            out.append(a)
        if first * second < 0:
            out.append(a + (b - a) * first / (first - second))
    return out


def clearance(t):
    # Нормальная ширина вдоль оси проезда, с учётом сдвига второго щипца.
    x, h, z = t.transpose(2, 0, 1)
    across = (x + 2.035 + 0.01755 * z) / math.hypot(1, 0.01755)
    local = np.stack([across, h, -z], axis=2)
    limits = [(1, 0.16, 1), (1, 2.25, -1), (2, -1.0, 1), (2, 14.48, -1)]
    active = np.ones(len(t), dtype=bool)
    for axis, end, sign in limits:
        active &= np.max((local[:, :, axis] - end) * sign, axis=1) >= 0
    left, right = -np.inf, np.inf
    for face in local[active]:
        poly = list(face)
        for args in limits:
            poly = clip(poly, *args)
        if not poly:
            continue
        pos = np.asarray(poly)[:, 0]
        if pos.max() < 0:
            left = max(left, pos.max())
        elif pos.min() > 0:
            right = min(right, pos.min())
        else:
            raise ValueError(f"Габарит перекрыт: {poly}")
    assert np.isfinite([left, right]).all() and left <= -1.40 and right >= 1.40, (left, right)
    return left, right


def check(path):
    for lod, (tri, slots) in enumerate([(45000, 12), (12000, 8), (1200, 4)]):
        items = list(load(path, lod))
        mats = {mat for _, mat, *_ in items}
        t = np.concatenate([p for _, _, p, *_ in items])
        assert len(t) <= tri and len(mats) <= slots, (lod, len(t), mats)
        assert np.isfinite(t).all() and np.isclose(t[:, :, 1].min(), -1.56)
        if lod < 2:
            assert {"mat_sign", "mat_lime_rubble", "mat_glass"} <= mats
        left, right = clearance(t)
        print(
            f"LOD{lod} {len(t)}/{len(mats)} · габарит {left:.4f} … {right:.4f} · по бокам воза от {min(-left, right) - 1.03:.3f} м"
        )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
