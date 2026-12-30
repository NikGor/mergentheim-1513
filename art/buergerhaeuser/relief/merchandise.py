"""Портной и ременщик. Товар стоит на прилавке, скамьи находятся за открытыми створками."""

from math import sin, cos, tau
from section import Polygon, Plane, BOARD, OAK, IRON, X, Y, np


def bolt(p, key, mat, a, b, z, t, front, back):
    # Скруглённый сгиб обращён на улицу. Шов уходит на глубину полки.
    side = Plane(p.mesh, key, p.point(a, 0, 0), p.depth)
    radius = (t - z) * 0.5
    contour = (
        [(back, z)]
        + [
            (front + radius * (1 - cos(angle)), z + radius * (1 + sin(angle)))
            for angle in np.linspace(-tau / 4, tau / 4, 9)
        ]
        + [(back, t)]
    )
    side.solid("hem", mat, Polygon(contour), a - b, 0, (1, 0))


def shop_goods(p, s, sill, head):
    if s["asset"] == "BurgAcht":
        # Сложенные полотна и свисающий с доски белый отрез с серым тканым краем.
        for j, x in enumerate([-3.23, -2.62, -1.47, -0.91]):
            for k in range(2 + j % 3):
                z = sill + k * 0.047
                a = x - 0.189 + 0.017 * k
                bolt(
                    p,
                    "bolt" + str(j) + str(k),
                    "Madder" if j % 2 else "Woad",
                    a,
                    a + 0.41,
                    z,
                    z + 0.047,
                    -0.36 + 0.023 * k,
                    0.28,
                )
        for j in range(24):

            def pt(k, over):
                u = k / 24
                y = -0.584 - 0.036 * sin(u * tau * 2.7)
                return p.point(-1.369 + 0.781 * u, sill + 0.181 - 0.701 * over + 0.035 * cos(u * tau), y)

            bottom = [pt(j, 1), pt(j + 1, 1)]
            top = [pt(j, 0), pt(j + 1, 0)]
            lip = [v - np.array([0., 0., .028]) for v in top]
            top = [v + .028 * Y for v in top]
            p.mesh.face("bend", "Sackcloth", [lip[0], lip[1], top[1], top[0]], X, tone=1.18)
            corners = [bottom[0], bottom[1], lip[1], lip[0]]
            p.mesh.face("white", "Sackcloth", corners, X, tone=1.18)
            rear = [v + 0.637 * Y for v in top]
            p.mesh.face("fold", "Sackcloth", [top[0], top[1], rear[1], rear[0]], X, tone=1.18)
        # Сложенные отрезы вдоль полок. Край каждого свёрнутого сгиба
        # нависает над следующим на разную величину.
        for j, (x, z) in enumerate([(-3.13, 0.307), (-2.479, 0.307), (-1.07, 0.619)]):
            for k in range(3 + j % 2):
                x0 = x - 0.246 + 0.012 * k
                lo = sill + z - 0.068 + 0.061 * k
                bolt(
                    p,
                    "fold" + str(j) + str(k),
                    "Woad" if j == 1 else "Madder",
                    x0,
                    x0 + 0.505,
                    lo,
                    lo + 0.061,
                    0.32 + 0.029 * ((k + j) % 3),
                    0.704,
                )
        # Портновская мерка, железные зарубки через равный шаг.
        p.block("measure", BOARD, -3.38, -2.11, sill, sill + 0.037, -0.457, -0.397)
        for x in np.linspace(-3.33, -2.16, 9):
            p.block("notch", IRON, x, x + 0.007, sill + 0.037, sill + 0.04, -0.453, -0.417)
    else:
        # Свешенные с жерди ремни, у трёх оставлены пробитые накладки и пряжки.
        p.block("rod", OAK, -1.42, 0.023, head - 0.138, head - 0.09, 0.154, 0.218)
        for j, x in enumerate([-1.29, -1.11, -0.94, -0.66, -0.49, -0.249]):
            h = head - 0.138
            z = sill + 0.125 + (j % 3) * 0.153
            p.block(
                "strap" + str(j), BOARD, x - 0.034, x + 0.034, z, h, 0.129, 0.15, grain=(0, 1), tone=0.72
            )
            if j in (0, 2, 4):
                for i, (l, r) in enumerate([(x - 0.051, x - 0.038), (x + 0.038, x + 0.051)]):
                    p.block("rim", IRON, l, r, z - 0.059, z + 0.075, 0.105, 0.127, grain=(0, 1))
                for y in (z - 0.059, z + 0.063):
                    p.block("clasp", IRON, x - 0.038, x + 0.038, y, y + 0.012, 0.105, 0.127)
                p.block("tongue", IRON, x - 0.005, x + 0.005, z - 0.057, z + 0.076, 0.101, 0.111)
        for j, x in enumerate([-1.156, -0.679, -0.321]):
            for k in range(12):

                def pt(i, r, z):
                    a = i * tau / 12
                    return p.point(x + r * cos(a), z, -0.18 + r * sin(a))

                h = sill + 0.07 + 0.021 * j
                for l, t, a, b in [(sill, h, 0.139, 0.139), (h, h, 0.139, 0.083), (h, sill, 0.083, 0.083)]:
                    p.mesh.face(
                        "leather" + str(j),
                        BOARD,
                        [pt(k, a, l), pt(k + 1, a, l), pt(k + 1, b, t), pt(k, b, t)],
                        X,
                        tone=0.81,
                    )


def limestone(path, lod, bare_flue=False):
    """Мастерская. Слой извести и потёртости на одной каменной поверхности."""
    if lod == 2:
        return
    with np.load(path) as arrays:
        data = dict(arrays)
    mat = data["mat"].astype("U20")
    data["mat"] = mat
    p = data["xyz"]
    wall = mat == "Rubble"
    # У трубы нет известкового покрытия. Вблизи нужен MAT_Rubble с
    # поддержкой копоти в Wear.G. Вдали снимаем известь в общем материале.
    if bare_flue and not lod:
        wall &= data["part"] != "Flue"
        recess = mat == "Dark"
        mat[recess] = "Board"
        data["Piece"][recess] = [0.69, 2.273]
    mat[wall] = "Lime_Rubble"
    # На ступенях нет покрытия. У края улицы утрата доходит до цельной
    # извести на разной высоте у прилавка и у входа.
    x, y, z = p[wall].transpose(2, 0, 1)
    limit = 0.62 + 0.171 * np.sin(x * 2.502 + 0.25) + 0.091 * np.sin(x * 3.651 - y)
    coat = np.clip(0.5 + (z - limit) * 0.996, 0, 1)
    coat[(y < -0.114) | (z < 0.193)] = 0
    # Отёсанные камни старого косяка и поздняя заделка под тонкой побелкой.
    coat[data["part"][wall] == "OldDoor"] *= 0.09
    coat[data["part"][wall] == "Patch"] *= 0.36
    if bare_flue:
        coat[data["part"][wall] == "Flue"] = 0
    data["Piece"][wall] = np.stack([np.ones_like(coat), 2.0 + 0.98 * coat], -1)
    # Ровный разворот каменного низа по уличной грани.
    u, v, w = p[wall].transpose(1, 0, 2)
    normals = np.cross(v - u, w - u)
    lateral = (abs(normals[:, 0]) < 0.0000001) & (abs(normals[:, 2]) < 0.0000001)
    data["Metres"][np.flatnonzero(wall)[lateral]] = np.stack([x, z], -1)[lateral]
    if not lod and np.any(mat == "Woad"):
        # Два образца в MAT_Sign. Для каждой грани кладём метрическую
        # развёртку внутрь лоскута без выхода через край атласа.
        for dye, start in (("Woad", 48), ("Madder", 304)):
            textile = mat == dye
            assert np.any(textile)
            uv = data["Metres"][textile]
            size = np.ptp(uv, axis=1).max(1)
            assert np.all(size > 1e-5)
            uv = (uv - uv.min(1, keepdims=True)) / np.maximum(0.69, size)[:, None, None]
            data["Metres"][textile] = (uv * 124 + [start + 2, 1906]) / 2048
            data["Wear"][textile] = [
                0.02,
                0.315 if path.stem.startswith("Draper") and dye == "Madder" else 0.0,
                0.0,
                0.11,
            ]
            mat[textile] = "Sign"
        if np.any(mat == "Sackcloth"):
            # У прилавка доски и каркас делят дуб, восемь поверхностей вместе с холстом.
            mat[mat == "Board"] = "Oak_Old"
        recess = mat == "Dark"
        mat[recess] = "Oak_Old"
        data["Piece"][recess] = [0.69, 2.273]
    np.savez(path, **data)
