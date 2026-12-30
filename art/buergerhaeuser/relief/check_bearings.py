"""Контрольные запилы для приёмщика. Метры, ось Y вверх, Z к улице."""

from pathlib import Path
import sys
import unittest

import numpy as np
from shapely import Polygon

sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / ".agents/skills/fachwerk-construction/scripts")
)
from accept import bearings


def rectangle(x, y, w, h, depth=0.0):
    points = np.array([[x, y, depth], [x + w, y, depth], [x + w, y + h, depth], [x, y + h, depth]])
    return points[[[0, 1, 2], [0, 2, 3]]]


class EndTests(unittest.TestCase):
    def measure(self, left, right, angle=0.0, gap=0.0, back=0.0):
        # Одна деталь на фоне обмазки. Тестовые опоры имеют фазу,
        # отличную от проверяемой детали. Совпадающая фаза не даёт опоры.
        self.member = rectangle(-0.6, -0.072, 1.2, 0.144)
        blocks = [self.member]
        tags = [0.125, 0.125]
        for x, phase in ((-0.79 - gap, left), (0.6 + gap, right)):
            if phase:
                blocks.append(rectangle(x, -0.3, 0.19, 0.6, back))
                tags.extend([phase, phase])
        c, s = np.cos(angle), np.sin(angle)
        rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        solid = np.concatenate(blocks) @ rot.T
        shape = Polygon(solid[:2].reshape(-1, 3)[[0, 1, 2, 5], :2])
        board = [(shape, np.zeros(3), 0.125)]
        lime = [("Lime", rectangle(-2, -2, 4, 4, -0.01), None)]
        errors = []
        count = bearings(
            board, lime, solid, np.array(tags), lambda reason, xyz, **meta: errors.append(meta["member"])
        )
        self.assertEqual(count, 2)
        return errors

    def test_loose_brace(self):
        self.assertEqual(self.measure(0.3, None, 0.77), ["подкос"])
        self.assertEqual(self.measure(None, None, -0.76), ["подкос", "подкос"])

    def test_actual_bearing(self):
        self.assertEqual(self.measure(0.3, 0.4, 0.77), [])
        self.assertEqual(self.measure(0.3, 0.4, np.pi / 2), [])

    def test_gap(self):
        self.assertEqual(self.measure(0.3, 0.4, gap=0.014), [])
        self.assertEqual(self.measure(0.3, 0.4, gap=0.016), ["ригель", "ригель"])

    def test_shaped_post(self):
        # Середина на 12 мм шире торца. Оба торца стоят на ригелях.
        shape = Polygon(
            [(-0.074, 0), (-0.086, 0.86), (-0.074, 2.1), (0.074, 2.1), (0.086, 0.95), (0.074, 0)]
        )
        solid = np.concatenate([rectangle(-0.3, -0.17, 0.6, 0.17), rectangle(-0.3, 2.1, 0.6, 0.17)])
        errors = []
        checked = bearings(
            [(shape, np.zeros(3), 0.2)],
            [("Lime", rectangle(-1, 0, 2, 2.1), None)],
            solid,
            np.full(4, 0.3),
            lambda *args, **kw: errors.append(kw),
        )
        self.assertEqual((checked, errors), (2, []))

    def test_depth_and_phase(self):
        self.assertEqual(self.measure(0.3, 0.4, back=-0.25), ["ригель", "ригель"])
        self.assertEqual(self.measure(0.125, 0.3, np.pi / 2), ["стойка"])


if __name__ == "__main__":
    unittest.main()
