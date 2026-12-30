"""Полузарытые обломки. Раздельный генератор сохраняет раскладку соседних деталей."""

import numpy as np


def flake(mesh, surface, center, size, rng):
    angle = rng.uniform(0, 2 * np.pi)
    u = np.array([np.cos(angle), np.sin(angle)])
    v = np.array([-u[1], u[0]]) * rng.uniform(0.43, 0.92)
    r = size * rng.uniform(0.52, 1.08)
    xy = center + r * np.array([-u - 0.34 * v, -0.31 * u + v, u + 0.18 * v, 0.53 * u - v]) * rng.uniform(
        0.68, 1.12, (4, 1)
    )
    top = center + r * (rng.uniform(-0.24, 0.33) * u + rng.uniform(-0.15, 0.22) * v)
    cap = [*top, surface.height(top) + r * rng.uniform(0.14, 0.37)]
    rim = np.c_[xy, [surface.height(p) - r * rng.uniform(0.12, 0.32) for p in xy]]
    tone = (rng.uniform(0.69, 0.86), rng.uniform(2, 2.95))
    wet = (rng.uniform(0.45, 0.8), rng.uniform(0.13, 0.33), rng.uniform(0.21, 0.57), 0.48)
    for k in range(4):
        mesh.add("Limestone", [rim[k - 1], rim[k], cap], "Gravel", wet, piece=tone)
