"""Материалы и коллизия двора. Считаем все маски в общих локальных метрах."""

from pathlib import Path
import sys
import numpy as np
from hof import CUT, model, R, D, GATE, LEFT, RIGHT, OLD, SEAM, EAVE, HEAD
from detail import BASE, WELL, SLOPE, ROW
from frame import OAK, BOARD, TILE, STONE, Z, unit

LABEL = "Berlichingen"


def mask_lime(data, tones):
    part, mat, xyz, piece, wear, uv = (data[k] for k in ("part", "mat", "xyz", "Piece", "Wear", "Metres"))
    stone = np.isin(mat, [BASE, STONE, CUT, "Limestone"])
    n = unit(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]))
    upright = stone & (abs(n[:, 2]) < 0.02)
    axis = unit(np.cross(Z, n[upright]))
    uv[upright, :, 0] = (xyz[upright] * axis[:, None]).sum(2)
    uv[upright, :, 1] = xyz[upright, :, 2]
    x, y, z = xyz.transpose(2, 0, 1)
    wet = np.clip((0.65 + 0.21 * np.sin(2.4 * x - y) + 0.14 * np.cos(4 * x - 1.6 * y) - z) * 1.62, 0, 1)
    wear[stone, :, 2] = 0.61 * wet[stone]
    wear[stone, :, 0] = 0.08 + 0.43 * wet[stone]
    piece[stone, :, 0] = 0.91 + 0.039 * np.sin(x[stone] * 11 + z[stone] * 7)
    piece[stone, :, 1] = 2.15
    # У более мелкого камня пристройки под навесом уцелел тёплый цвет.
    east = stone & (x.mean(1) > SEAM + 0.01) & (z.mean(1) < HEAD + 0.01)
    wear[east, :, 3] = 0.11
    piece[east, :, 0] = 1.06 + 0.052 * np.cos(6 * x[east] + z[east] * 8)
    wear[stone & ~east, :, 3] = 0.405
    # Оттенок даём целому блоку по его имени, включая фаску и откос.
    cut = mat == CUT
    piece[cut, :, 0] = tones[cut, None]
    piece[cut & east, :, 0] = 0.37 + 0.68 * tones[cut & east, None]
    base = mat == BASE
    piece[base, :, 0] = 1
    # Три разных основания в общей стене. Пятна старого цоколя под торцом окна
    # выходят выше, чем на сухой широкой заплате от прежнего входа.
    line = (
        1.03
        + 0.38 * np.sin(1.7 * x - 0.65 * y)
        + 0.35 * np.cos(0.946 * x + 1.275 * y)
        + 0.21 * np.sin(4.23 * x + 0.785 * y)
    )
    line += 0.95 * np.exp(-(((x + 5.73) / 0.62) ** 2)) + 0.84 * np.exp(-(((x + 1.02) / 0.43) ** 2))
    # Слой 1503 г. наброшен вокруг бывшего входа. За границей заплаты
    # отстаёт старая известь, под подоконниками мокнут отдельные дорожки.
    dx = x - OLD
    rough = 0.068 * np.sin(9 * x + 2 * z) + 0.085 * np.sin(6 * z - 4 * x) + 0.049 * np.cos(17 * z + 13 * x)
    edge = np.hypot(dx, 1.26 * np.maximum(z - 1.84, 0)) - 1.043 + rough
    patch = np.clip(0.5 - edge * 9, 0, 1) * (y < 0.014)
    line -= patch * 0.72
    line[east] = 0.515 + 0.147 * np.sin(3.43 * x[east] - y[east]) + 0.123 * np.cos(5.22 * x[east] + y[east])
    coat = np.clip(0.53 + (z - line) * 0.73, 0, 1)
    old = (y < 0.014) & (x < SEAM + 0.001)
    # Три осыпи на разных высотах, с рваными краями. Нижняя уходит к шву.
    for u, h, w, r, tilt in [
        (-5.77, 3.42, 0.72, 0.52, -0.84),
        (-1.43, 3.43, 0.94, 0.32, -1.06),
        (-6.98, 5.91, 0.48, 0.23, 0.30),
    ]:
        dist = (
            np.hypot((x - u + tilt * (z - h)) / w, (z - h) / r) + 2.48 * rough + 0.18 * np.cos(13 * x - 6 * z)
        )
        coat = np.where(old, np.minimum(coat, np.clip(0.485 + 0.62 * (dist - 1), 0, 1)), coat)
    wet_core = 0.64 + 0.21 * np.sin(1.639 * x + 0.52 * z) + 0.15 * np.sin(2.396 * z - 0.47 * x)
    wet_core *= np.clip(0.67 + 0.41 * np.cos(0.63 * x - 0.75 * z) ** 2, 0.6, 1)
    for u, h, w, length in [
        (-5.667, 4.217, 0.15, 1.73),
        (-4.81, 4.217, 0.092, 1.11),
        (-0.082, 4.39, 0.139, 1.53),
        (-1.079, 4.39, 0.175, 1.92),
        (-6.803, 1.44, 0.153, 0.76),
    ]:
        below = h - z
        drop = (
            np.exp(-(((x - u + 0.043 * np.sin(below * 4)) / w) ** 2))
            * np.clip(1.0 - below / length, 0, 1) ** 0.6
            * (below >= 0)
            * old
        )
        coat *= 1.0 - 0.63 * drop
        wet_core += 0.98 * drop
    repair = (part == "Mended") & (mat == "Lime")
    piece[repair] = [0.98, 2.35]
    wear[repair] = [0.066, 0.0, 0.041, 0.325]
    coat[part == "Gables"] = 1.0
    wear[part == "Fault"] = [0.39, 0.77, 0.53, 0.85]
    piece[part == "Fault"] = [0.69, 2.66]
    wear[base, :, 2] = np.clip(
        wear[base, :, 2] + wet_core[base] * (1 - patch[base]) * (~east[base, None]), 0, 1
    )
    wear[base, :, 3] = 0.79 - 0.68 * patch[base]
    wear[base & east, :, 3] = 0.32
    uv[base & east] *= 1.245
    plug = (part == "Mended") & base
    uv[plug] = uv[plug] * 1.37 + [0.34, 0.73]
    smear = (
        0.275
        + 0.42 * np.exp(-(((dx - 0.37) / 0.24) ** 2) - ((z - 1.42) / 0.55) ** 2)
        + 0.37 * np.exp(-(((dx + 0.33) / 0.31) ** 2) - ((z - 0.56) / 0.44) ** 2)
        + 0.77 * rough
    )
    coat[plug] = smear[plug]
    wear[plug, :, 2] = 0.05 + 0.39 * wet[plug]
    wear[plug, :, 3] = 0.15
    piece[base, :, 1] = 2 + 0.98 * np.clip(coat[base], 0, 1)
    for role, cell in (("Fissure", 9), ("Flake", 8)):
        indices = np.flatnonzero(part == role)
        for k in range(0, len(indices), 2):
            idx = indices[k : k + 2]
            q = xyz[idx][:, :, [0, 2]]
            unit_uv = (q - q.min((0, 1))) / np.ptp(q, axis=(0, 1))
            if k:
                unit_uv[:, :, 0] = 1 - unit_uv[:, :, 0]
            uv[idx] = unit_uv * 0.234375 + [(cell % 4) / 4 + 0.0078125, 0.2578125]
            wear[idx] = [0.02, 0.16, 0, 0.66]


def weather(data, lod, tones):
    mask_lime(data, tones)
    mat, part, xyz, wear, piece, uv = (data[k] for k in ("mat", "part", "xyz", "Wear", "Piece", "Metres"))
    x, y, z = xyz.transpose(2, 0, 1)
    # Отдельное тёмное полотно выгорает ниже тени арки. Загрязнение сухое, пыль светлее.
    gate = (part == "Portal") & np.isin(mat, [OAK, BOARD])
    mat[gate] = OAK
    line = z[gate] + 0.058 * np.cos(x[gate] * 4.7) + 0.042 * np.sin(x[gate] * 9.7)
    dust = np.clip((0.494 - line) * 3.47, 0, 1)
    sun = np.clip((2.64 - line + 0.12 * np.sin(3 * x[gate])) * 0.84, 0, 1)
    piece[gate, :, 0] = 0.704 + 0.148 * sun + 0.333 * dust + 0.039 * np.sin(16 * x[gate])
    wear[gate, :, 0] = 0.057 + 0.173 * dust
    wear[gate, :, 2] = 0.027 * dust
    wear[gate, :, 3] = 0.854 - 0.241 * sun - 0.414 * dust
    wear[part == "Grip"] = [0, 0, 0, 0.021]
    piece[part == "Grip"] = [1.17, 2.38]
    # Развёртка от свеса до конька, ровно семь постелей на метр ската.
    tile = mat == TILE
    field = tile & (np.ptp(y, axis=1) > 0.0001) & (abs(y.mean(1) - D / 2) > 0.16)
    front = y.mean(1) < D / 2
    uv[field, :, 0] = np.where(front[field, None], x[field], -x[field])
    uv[field, :, 1] = (D / 2 + 0.256 - abs(y[field] - D / 2)) * SLOPE
    piece[field] = [0.929, 2.004]
    worn = (
        field
        & front
        & (y.mean(1) > ROW)
        & (y.mean(1) < ROW + 1 / 7 / SLOPE)
        & (x.mean(1) > -3.8)
        & (x.mean(1) < 1.4)
    )
    wear[tile, :, 3] = 0.78
    wear[tile, :, 2] = np.clip((0.66 - np.minimum(y[tile], D - y[tile])) * 0.53, 0, 0.55)
    wear[tile, :, 1] = np.exp(-(((x[tile] + 3.51) / 0.89) ** 2) - ((y[tile] - 4.08) / 1.44) ** 2) * 0.74
    wear[worn, :, 3] = 0.187
    piece[worn] = [1.227, 2.52]
    assert worn.any()
    if lod:
        mat[np.isin(mat, [STONE, "Limestone"])] = CUT
    if lod == 2:
        basalt = np.isin(mat, [CUT, "Dark"])
        mat[basalt] = BASE
        piece[basalt] = [1.0, 2.0]
        piece[(part == "Portal") & (mat == BASE)] = [1.0, 2.0]
        mat[mat == BOARD] = OAK
    tone = piece[:, :, 0]
    tone[tone > 0] = np.clip(tone[tone > 0], 0.69, 1.23)
    assert np.isfinite(xyz).all() and np.isfinite(uv).all()
    assert len(set(mat)) <= [12, 8, 4][lod]


def collision(folder):
    parts = []

    def prism(a, b, y0, y1, lo, hi):
        points = np.array([[x, y, z] for z in [lo, hi] for x, y in [(a, y0), (b, y0), (b, y1), (a, y1)]])
        faces = [[4, 5, 6], [4, 6, 7], [0, 2, 1], [0, 3, 2]]
        for i in range(4):
            j = (i + 1) % 4
            faces.extend([[i, j, j + 4], [i, j + 4, i + 4]])
        parts.extend(points[faces])

    # Не перекрываем улицу выпуклой оболочкой вместе с отбойниками и колодцем.
    prism(-R, LEFT, 0, D, -1.52, EAVE)
    prism(RIGHT, R, 0.069, D, -1.52, EAVE)
    prism(LEFT, RIGHT, 0.264, 0.344, -1.5, 4.373)
    prism(LEFT - 0.01, RIGHT + 0.01, 0.071, D - 0.01, 3.8, EAVE - 0.02)
    for side in (-1, 1):
        cx = GATE + side * 1.824
        prism(cx - 0.176, cx + 0.176, -0.397, -0.018, -0.146, 0.574)
    for i, (a, b) in enumerate([(1.023, 1.298), (1.304, 1.586), (1.592, 2.032)]):
        prism(a, b, -0.697, -0.057, -0.09, 0.231 + i * 0.208)
    prism(-0.822, 0.844, -0.445, -0.155, -0.065, 0.126)
    prism(-0.71, 0.732, -0.155, 0.217, -0.082, 0.247)
    x, y, z = WELL
    prism(x - 0.666, x + 0.666, y - 0.67, y + 0.67, z - 0.18, z + 0.827)
    for dx in [-0.609, 0.609]:
        prism(x + dx - 0.074, x + dx + 0.074, y - 0.077, y + 0.077, z + 0.8, z + 1.96)
    for cx in [1.57, 3.78, 5.99]:
        prism(cx - 0.087, cx + 0.087, D + 4.146, D + 4.314, -0.16, 2.537)
    prism(1.37, 6.186, D + 7.13, D + 7.24, -0.16, 3.275)
    np.save(folder / (LABEL + "_col.npy"), np.array(parts))


def build(folder):
    for lod in range(3):
        m = model(lod)
        path = folder / (LABEL + ("_" + str(lod) if lod else "") + ".npz")
        m.save(path, m.weather)
        with np.load(path) as raw:
            data = dict(raw)
        weather(data, lod, np.array([face[4] for face in m.faces]))
        np.savez(path, **data)
        if lod == 0:
            keep = ~np.isin(data["part"], ["Sight", "Well10"])
            np.savez(
                folder / "forms.npz", part=data["part"][keep], mat=data["mat"][keep], xyz=data["xyz"][keep]
            )
            np.save(folder / "Well.npy", data["xyz"][data["part"] == "Well10"])
    collision(folder)


if __name__ == "__main__":
    build(Path(sys.argv[-1]))
