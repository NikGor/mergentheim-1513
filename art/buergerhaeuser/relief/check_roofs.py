"""Проверка пересечений скатов в мировой системе координат."""

import unittest
import numpy as np
from roof_clearance import Skin, crossing


def skin(*triangles):
    return Skin.from_faces(np.asarray(triangles, dtype=float))


class OverhangTests(unittest.TestCase):
    def setUp(self):
        self.plane = skin([(0, 0, 6), (4, 0, 6), (0, 4, 6)])

    def test_intersection(self):
        # Одна грань значительно шире другой. Только малый треугольник
        # даёт точки пересечения рёбер с противоположной плоскостью.
        gable = skin([(1, 1, 5), (1, 1, 7), (1, 2, 7)])
        for a, b in [(self.plane, gable), (gable, self.plane)]:
            np.testing.assert_allclose(crossing(a, b), [1, 1, 6])

    def test_vertical_clearance(self):
        above = skin([(0, 0, 6.001), (1, 0, 7), (0, 1, 6.1)])
        self.assertIsNone(crossing(above, self.plane))

    def test_common_edge(self):
        adjacent = skin([(0, 0, 6), (4, 0, 6), (1, -1, 5)])
        self.assertIsNone(crossing(adjacent, self.plane))

    def test_skew(self):
        adjacent = skin([(4, 3, 7), (2, 3, 5), (2, 4, 7)])
        self.assertIsNone(crossing(adjacent, self.plane))

    def test_small_face(self):
        # Допуск должен зависеть от площади. Малая фаска на соседнем
        # брусе не пересекается с линией за пределами самой фаски.
        sliver = skin([(1, 1, 5.9999), (1, 1, 6.0001), (1, 1.0001, 6.0001)])
        edge = skin([(0.9, 1.01, 6), (1.2, 1.01, 6), (1.2, 0.995, 6)])
        self.assertIsNone(crossing(edge, sliver))


if __name__ == "__main__":
    unittest.main()
