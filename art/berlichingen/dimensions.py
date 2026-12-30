"""Локальная ось +X от Axle к Reiff, +Y в сторону двора."""

import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
P = np.array([-43.99, 64.202, 0.415542])
U = np.array([0.97799280, 0.20863863])
V = np.array([U[1], -U[0]])
UV = np.column_stack((U, V))
R = 7.77374
D = 10.96526
SEAM = 1.47
GATE = 4.16
RADIUS = 1.69
SPRING = 2.326
EAVE = 7.03
TOP = 13.41
FLOOR = 4.59


def local(points, row):
    x, z, h = row["origin"]
    axis = np.subtract(row["street"], [x, z])
    axis = axis / np.linalg.norm(axis)
    normal = np.array([axis[1], -axis[0]])
    xy = points[:, :2] @ np.vstack([normal, -axis]) + [x, z]
    return np.column_stack(((xy - P[:2]) @ UV, points[:, 2] + h - P[2]))


def neighbour(key):
    return json.loads((ROOT / "art/buergerhaeuser/relief" / (key + ".json")).read_text())
