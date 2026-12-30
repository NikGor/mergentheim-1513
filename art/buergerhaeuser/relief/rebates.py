"""Деревянные щеки на косых стыках и дно у продуха. Размеры в местной системе дома."""

import numpy as np
from section import OAK, Z

# Пласти за стойкой, поперечной обвязкой и косяком. X от середины фасада.
# Прорези у окна и ворот не закрываем ближе упора створки.
FRONT = {
    "Vinetie": [(0, -.12, .43, 1.65, 2.71), (1, -.12, .43, 1.65, 2.71)],
    "Slipper": [(0, .66, 1.68, 1.41, 2.67)],
    "Doorpost": [(0, -1.65, .34, .41, 1.77)],
    "Apricot": [(0, .12, 2.19, .41, 1.77), (2, -2.13, 2.19, .41, 1.77)],
    "Drawknife": [(0, -1.79, 1.23, .41, 1.77), (2, -1.79, 1.23, .41, 1.77)],
    "Atticroom": [(2, -.99, .97, .37, 1.67)],
    "Mow": [(0, -2.81, .21, .38, 1.53)],
    "Traces": [(0, .13, 1.15, .41, 1.72), (2, -1.32, 1.15, .41, 1.72)],
    "Sole": [(2, 1.51, 3.19, .39, 2.4)],
    "Propvine": [(0, -.26, .26, 4.12, 4.99)],
    "Doorleaf": [(0, -1.95, -.26, .46, 1.68)],
    "Skepper": [(0, -1.11, .83, .4, 1.77), (2, -1.16, 1.18, .4, 1.77)],
    "Bonnet": [(2, -1.48, .24, .39, 2.4)],
    "Blanketer": [(2, .9, 3.17, .39, 2.37)],
    "Bantam": [(2, -2.95, 2.95, 5.34, 6.03)],
    "Cleatpin": [(0, -1.65, -1.04, .36, 2.64), (1, -1.65, -1.04, .36, 2.64)],
    "Spade": [(2, -2.32, 2.32, 5.51, 6.17), (2, .41, 1.77, 4.93, 5.55)],
    "Clevis": [(0, -1.32, .94, .42, 1.53)],
    "Bast": [(2, -0.55, 2.85, 0.86, 1.28)],
    "Dayman": [(0, -7.12, -6.41, 2.1, 5.63), (1, -7.12, -6.41, 2.1, 5.63)],
    "Hayrack": [(0, -1.77, -0.27, 0.44, 1.31)],
    "Herbs": [(2, 6.51, 6.76, 3.39, 3.92)],
    "Kersey": [(1, -0.15, 0.011, 0.88, 2.44)],
    "Loom": [(0, 6.58, 6.78, 2.47, 2.77), (1, 6.58, 6.78, 2.47, 2.77), (1, 0.19, 7.27, 3.09, 3.48)],
    "Posthof": [(0, -4.76, -4.48, 1.41, 3.22), (1, -4.76, -4.48, 1.41, 3.22)],
    "Rive": [(0, -2.085, -1.967, 0.28, 2.43), (1, -2.085, -1.967, 0.28, 2.43)],
    "Tallow": [(0, -2.16, -1.91, 3.69, 4.01), (1, -2.16, -1.91, 3.69, 4.01)],
    "Wick": [(0, 4.37, 4.76, 2.12, 5.25), (1, 4.37, 4.76, 2.12, 5.25)],
}


def returns(m, s):
    key, lod = s["asset"], m.lod
    m.part = "Rebate"

    def strip(a, b, low, high):
        m.face("jamb", OAK, [[*a, low], [*b, low], [*b, high], [*a, high]], Z)

    def back(q, i, lo, hi, z, t):
        # Утопить подшивку на 180 мм за наружное лицо, по косине стены.
        a, b = q[i], q[(i + 1) % 4]
        axis = (b - a) / np.linalg.norm(b - a)
        n = np.array([-axis[1], axis[0]])
        p = a + 0.18 * n
        k = 0 if i in (0, 2) else 1
        u, v = sorted(((lo - p[k]) / axis[k], (hi - p[k]) / axis[k]))
        strip(p + axis * u, p + axis * v, z, t)

    for level, a, b, z, t in FRONT.get(key, []):
        if level == lod:
            strip((a, 0.18), (b, 0.18), z, t)
    if key == "Cupbearer" and lod == 2:
        back(np.array(s["corners"]), 1, 1.36, 3.04, 5.29, 6.05)
    if key == "Spokeshave" and lod == 1:
        back(np.array(s["corners"]), 1, .06, .69, -.34, .51)
    if key == "Finecloth" and lod == 2:
        back(np.array(s["corners"]), 3, .72, 2.98, 5.57, 6.46)
    if key == "Vint" and lod == 2:
        back(np.array(s["corners"]), 3, 2.03, 3.49, 2.64, 3.21)
    if key == "Lees" and lod == 2:
        back(np.array(s["corners"]), 2, -3.51, -.18, -.25, .92)
    if key == "Winnow" and lod == 2:
        back(np.array(s["corners"]), 1, 2.16, 3.96, 5.42, 6.03)
    if key in ("BurgAcht", "BurgSechs") and lod:
        for i in [3, 1]:
            if key == "BurgSechs" and i == 1 and lod == 1:
                continue
            back(np.array(s["corners"]), i, 4.36, 8.05, s["datum"] + 0.05, s["eave"] - 0.094)
    if key == "Courtway":
        for house in s["houses"]:
            q = np.array(house["corners"], float)
            q[:, 0] += house["centre"]
            west = house["asset"] == "CourtWest"
            z = 0.49 if not west else 2.69
            for i in [1, 3]:
                back(q, i, 3.48, 7.24, z, 5.944)
            back(q, 2, 4.33 if west else -11.48, 8.45 if west else -7.52, z, 5.944)
            if west and lod:
                back(
                    q,
                    0,
                    -0.84 if lod == 1 else 2.94,
                    14.58 if lod == 1 else 10.91,
                    3.22 if lod == 1 else 2.69,
                    5.89,
                )
    if key == "Cooper" and lod == 1:
        for side in (-1, 1):
            x = side * 3.6
            strip((x, 0.137 - 0.129 * side), (x, 0.137 + 0.129 * side), 0.357, 3.09)
    if (key, lod) in (("Cradle", 0), ("Quill", 0)):
        i = 3 if key == "Cradle" else 1
        back(np.array(s["corners"]), i, 0.005, 0.32, s["eave"] - 0.29, s["eave"] - 0.005)
    if key == "Draper" and lod:
        q = np.array(s["corners"])
        back(q, 2, 10.26, 12.075, 0.209, 6.045)
        back(q, 1, 10.321, 10.543, 0.209, 6.045)
    if key == "Bantam" and lod == 2:
        strip((3.25, .043), (3.376, .043), 2.58, 3.57)
    if key == "Wickend" and not lod:
        back(np.array(s["corners"]), 1, -.08, .68, 2.66, 3.84)
    if key in ("Harrow", "Coulter") and lod == 1:
        # В косом углу забутовка за стыком двух стенок цоколя.
        back(np.array(s["corners"]), 1, .07, .42, -.37, .44)
    if key == "Flail" and lod == 2:
        back(np.array(s["corners"]), 1, 0.605, 0.908, 3.118, 3.47)
    if key == "Heddle" and lod == 2:
        back(np.array(s["corners"]), 3, 2.58, 2.86, 3.118, 3.47)
    if key == "Sliver" and lod == 1:
        # Щёки верхнего этажа следуют уступу венца, иначе торчат сквозь скат Lodger.
        from close_row import head_plan

        q = head_plan(s, np.array(s["corners"]))
        for i, x, z in ((0, q[0, 0], 3.22), (2, q[3, 0], 3.225)):
            back(q, i, x - (0.033 if not i else 0.112), x + 0.079, z, 3.74)
