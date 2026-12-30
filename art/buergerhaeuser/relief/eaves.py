"""Длинный скат к улице. Сохраняем уравнения двух плоскостей и узлы прежнего ряда."""

import sys
import numpy as np
from section import HERE, OAK, TILE, X, LIME
from frame import unit, Plane, Polygon, box, get_parts, BOARD

sys.path.insert(0, str(HERE.parent / "reihe"))
from row import House
import parts


class LongRoof(House):
    def __init__(self, spec, corners):
        self.xy = corners
        self.abut = spec.get("abut", spec.get("verge_limit"))
        self.rear_eave = spec.get("rear_eave_mm")
        self.label = spec["previous"]
        self.outskirts = spec.get("outskirts")
        self.new_plot = spec.get("new_plot")
        self.eaves = True
        self.i = spec["seed"]
        self.single = spec["floors"] == 1
        self.stack = bool(spec["chimney"])
        self.stack_x, self.rise = spec.get(
            "flue", (spec["chimney"] * 2.26 if spec.get("roof_mend") else None, 1.14)
        )
        self.shadows = []
        self.topwall = spec["eave"]
        self.roofmat = "Shingle" if spec["roof"] == "shingle" else TILE
        self.corners2 = corners.copy()
        self.corners2[:2, 1] = -spec["jetty"]
        self.equations = []
        for j in (0, 2):
            x, y = self.corners2[j + 1] - self.corners2[j]
            n = unit(np.array([-y, x])) * spec["pitch"]
            self.equations.append(np.r_[n, self.topwall - n @ self.corners2[j]])

        # На длинном фасаде возчика полувальма обращена к рынку.
        if spec["hip"]:
            a, b = self.corners2[1:3]
            edge = b - a
            n = unit(np.array([-edge[1], edge[0]])) * 1.36
            crown = self.topwall + spec["pitch"] * np.linalg.norm(edge) * 0.5 - spec["hip"]
            self.equations.append(np.r_[n, crown - n @ a])

    def slopes(self):
        from row import crop

        for equation, polygon in super().slopes():
            if self.abut:
                for j, distance in zip((3, 1), self.abut):
                    a, b = self.corners2[[j, (j + 1) % 4]]
                    d = b - a
                    normal = unit(np.array([-d[1], d[0]]))
                    polygon = crop(polygon, np.r_[normal, distance - normal @ a])
            if self.rear_eave is not None:
                # На задворках Holzapfelgasse торец поперечного дома
                # встречается с нижней кромкой ската. Укорачиваем ряды.
                a, b = self.corners2[2:]
                d = b - a
                normal = unit(np.array([-d[1], d[0]]))
                polygon = crop(polygon, np.r_[normal, self.rear_eave / 1000 - normal @ a])
            yield equation, polygon

    def chimney(self, m):
        from hafner import flue, CAPS, CAP_HEIGHT

        style = CAPS.get(m.seed.removeprefix("house_"), "slab")
        x = 1.53 if m.seed == "house_Loom" else self.stack_x or -1.61
        q = np.array([x, self.xy[2:, 1].mean() * 0.42])
        eq = self.equations[0]
        top = eq[:2] @ q + eq[2] + self.rise
        if m.seed.removeprefix("house_") in CAPS:
            # Прежняя отметка по исходному паспорту длинного ската.
            top = eq[:2] @ q + eq[2] + (1.52, 1.63, 1.41)[(self.i // 2) % 3] - CAP_HEIGHT[style]
        if m.lod == 2:
            p = Plane(m, "distant_flue", np.r_[q, 0], X)
            p.block("stack", LIME, -0.242, 0.242, top - 1.6, top + 0.318, -0.238, 0.238)
            p.block("slab", TILE, -0.359, 0.359, top + 0.318, top + 0.391, -0.354, 0.354)
            return
        flue(m, q, top, self.roofmat, style)

    def repair(self, m, x, start, courses):
        # Свежие бобровые хвосты внахлёст по пробоине на уличном скате.
        # Шаг карты вдоль карниза 200 мм, поперёк 1/7 м. Опускаем носики
        # поверх старого ряда, не поднимая весь фрагмент ровной заплатой.
        eq = self.equations[0]
        u = np.array([1.0, 0.0, 0.0])
        v = unit(np.array([0.0, 1.0, eq[1]]))
        origin = np.array([x, 0.0, eq[2]]) + v * start
        self.new_tiles(m, origin, u, v, courses)

    @staticmethod
    def new_tiles(m, origin, u, v, courses):
        normal = np.cross(u, v)
        m.part = "Mended"
        for i, count in enumerate(courses):
            if m.lod:
                # На расстоянии остаётся ступенчатый край каждой полосы.
                left = -0.1 * count + 0.04 * (i % 3)
                at = origin + u * left + v * (i / 7) + normal * 0.099
                width = u * count * 0.2
                m.face(f"row{i}", TILE, [at, at + width, at + width + v / 7, at + v / 7], u, tone=1.23)
                continue
            for j in range(count):
                at = origin + u * ((j - count * 0.5) * 0.2 + 0.1 + 0.04 * (i % 3)) + v * (i / 7)
                rim = [
                    (-0.099, 0.14),
                    (-0.099, 0.026),
                    (-0.06, 0.0),
                    (0.03, -0.014),
                    (0.099, 0.024),
                    (0.099, 0.14),
                ]
                m.face(
                    f"patch{i}_{j}",
                    TILE,
                    [at + u * a + v * b + normal * (0.119 - b * 0.186) for a, b in rim],
                    u,
                    tone=1.23,
                )

    def boarded(self, m, j):
        # По линии пересечения двух скатов выводим стойку в конёк. На дощатой
        # зашивке швы доборных досок видны над каждой поперечной связью.
        a, b = self.corners2[[j, (j + 1) % 4]]
        axis = unit(b - a)
        width = np.linalg.norm(b - a)
        p = Plane(m, "loft" + str(j), np.r_[a, 0], np.r_[axis, 0])
        diff = self.equations[0] - self.equations[1]
        mid = -(diff[:2] @ a + diff[2]) / (diff[:2] @ axis)
        z = self.topwall
        cap = (a + axis * mid) @ self.equations[0][:2] + self.equations[0][2]
        shape = Polygon([(0, z), (width, z), (mid, cap)])
        if len(self.equations) == 3 and j == 1:
            eq = self.equations[2]
            shape = shape.intersection(box(0, z, width, a @ eq[:2] + eq[2]))
            cap = shape.bounds[3]
        mat = BOARD if m.lod != 2 else OAK
        p.solid("boarding", mat, shape, 0.032, None, (0, 1), tone=0.70)
        p.block(
            "sole",
            OAK,
            0.045,
            width - 0.045,
            z - 0.057,
            z + 0.074,
            -0.039,
            None if self.new_plot and m.lod == 2 else 0.139,
        )
        if m.lod == 2 or (m.lod and m.seed == "house_Parcel") or (
            m.lod
            and m.seed
            in (
                "CourtWest",
                "Plane",
                "Churn",
                "Chisel",
                "Spoke",
                "Trug",
                "Runner",
                "Spline",
                "Clasp",
                "Curd",
                "Spill",
                "house_Clasp",
            )
        ):
            return
        if not m.lod:
            n = round(width / 0.211)
            # Узкая щепа в вершине даёт нулевую касательную при экспорте.
            if (
                (self.outskirts or self.label in ("Haus_055", "Haus_028", "Haus_174", "Haus_024", "Scheune_033", "Scheune_035", "Scheune_011"))
                and abs(mid - round(mid * n / width) * width / n) < 0.012
            ):
                n += 1
            for i in range(n):
                poly = shape.intersection(box(width * i / n + 0.004, z, width * (i + 1) / n - 0.004, cap))
                p.solid(
                    "plank" + str(i), BOARD, poly, 0.011, None, (0, 1), tone=0.75 + 0.049 * ((i * 7) % 6)
                )
        for i, x in enumerate((mid, mid * 0.52, (mid + width) * 0.5)):
            g = box(x - 0.085, z, x + 0.085, cap).intersection(shape)
            p.solid("post" + str(i), OAK, g, -0.032, 0.011 if not m.lod else None, (0, 1))
        for i in range(1, round((cap - z) / 2.12)):
            y = z + i * 2.12
            g = box(0, y, width, y + 0.16).intersection(shape)
            for k, span in enumerate(get_parts(g.difference(box(mid - 0.085, z, mid + 0.085, cap)))):
                p.solid("tie" + str(i) + str(k), OAK, span, -0.023, 0.011 if not m.lod else None)
        if len(self.equations) == 3 and j == 1:
            p.solid(
                "collar",
                OAK,
                shape.intersection(box(0, cap - 0.163, width, cap)),
                -0.04,
                0.011 if not m.lod else None,
            )
        for i, edge in enumerate((0, width)):
            apex = (a + axis * mid) @ self.equations[0][:2] + self.equations[0][2]
            g = Polygon([(edge, z), (mid, apex), (mid, apex - 0.218), (edge, z - 0.218)]).intersection(
                shape
            )
            p.solid("verge" + str(i), OAK, g, -0.042, 0.011 if not m.lod else None, (mid - edge, cap - z))

    def build(self, m, spec):
        for j in (1, 3):
            m.part = "SideGable" + str(j)
            if (
                m.lod < 2
                and "square_side" in spec
                and not spec.get("outskirts")
                and not (
                    m.lod
                    and spec["asset"]
                    in (
                        "Parcel",
                        "Plane",
                        "Churn",
                        "Chisel",
                        "Spoke",
                        "Trug",
                        "Runner",
                        "Spline",
                        "Clasp",
                        "Curd",
                        "Spill",
                        "house_Clasp",
                    )
                )
            ):
                from returns import loft, on_wall

                if plan := on_wall(spec, 2 - j):
                    loft(self, m, j, plan)
                    continue
            if (
                (self.abut and self.abut[int(j == 1)] < 0.1)
                or spec.get("outskirts")
                or (spec["asset"] == "Twig" and j == 3)
                or spec["trade"] in ("timber", "grain")
                or spec.get("attic_storey")
                or spec["asset"]
                in (
                    "Parcel", "Hank", "Tread", "Woodpile",
                    "Seedling",
                    "Footman",
                    "Wick",
                    "Plane",
                    "Churn",
                    "Chisel",
                    "Spoke",
                    "Spline",
                    "Trug",
                    "Runner",
                    "Girdle",
                    "Spun",
                    "Dray",
                    "Poise",
                    "Clasp",
                    "Curd",
                    "Spelt",
                    "Spill",
                    "Nail",
                    "Lath",
                    "Steelyard",
                    "Loom",
                    "CourtWest",
                    "Host",
                    "Froe",
                    "Hod",
                    "Axle",
                    "Onion",
                    "Butcher",
                    "Reiff",
                    "Pullet",
                    "Candle",
                    "Tow",
                    "Pear",
                    "Hayrack",
                    "Tithe",
                    "Fodder",
                    "Coppice",
                    "Pallet",
                    "Byre",
                    "Grist",
                    "Bran",
                )
            ):
                self.boarded(m, j)
            else:
                self.endwall(m, j)
        m.part = "Roof"
        if (m.lod == 2 and self.stack_x is None) or (
            m.lod
            and m.seed
            in (
                "CourtWest",
                "Plane",
                "Churn",
                "Chisel",
                "Spoke",
                "Trug",
                "Runner",
                "Spline",
                "Clasp",
                "Curd",
                "Spill",
                "house_Clasp",
            )
        ):
            self.stack = False
        if spec["asset"] == "Bobbin":
            # Обратный скат вплотную к Vinegar. Переносим только заднюю
            # границу кровли вдоль щипцов. Стены и обе плоскости остаются.
            for i in (2, 3):
                self.corners2[i] += 0.148 * unit(self.corners2[3 - i] - self.corners2[i])
        start = len(m.faces)
        self.cover(m)
        if spec.get("verge_limit"):
            # У Apron остаётся 35 мм до щипца. Подрезанный край уже
            # прикрыт черепицей, ветровую доску заводим целиком под скат.
            a, b = self.corners2[[3, 0]]
            axis = unit(b - a)
            inward = np.array([-axis[1], axis[0], 0.0])
            for i in range(start, len(m.faces)):
                part, mat, pts, g, *data, centre = m.faces[i]
                if mat == BOARD and np.max((pts - np.r_[a, 0.0]) @ inward) < 0.12:
                    shift = inward * 0.05
                    m.faces[i] = (part, mat, pts + shift, g, *data, centre + shift)
        if spec.get("roof_mend"):
            self.repair(m, *spec["roof_mend"])
        # Переносим обе сборные детали Corn в прежние гнёзда, без внешнего узла.
        if spec["dormers"]:
            parts.m, parts.lod = m, m.lod
            start = len(m.faces)
            parts.dormers()
            shell = m.faces[start:]
            del m.faces[start:]
            turn = np.array([-1.0, -1.0, 1.0])
            for name, mat, pts, g, *data, centre in shell:
                if name not in spec["dormers"]:
                    continue
                at = np.array([spec["dormers"][name], 0.12 - spec["jetty"], self.topwall + 0.21])
                m.faces.append(("Roof", mat, pts * turn + at, g * turn, *data, centre * turn + at))
        if self.single:
            # Дно за линией цоколя у широких одноярусных построек.
            m.part = "Ground"
            m.face("floor", OAK, [np.r_[pt, -0.10] for pt in self.xy], X)
