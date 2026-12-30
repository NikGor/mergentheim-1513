"""Дуб версии III, износ железа и набор мелких стёкол на кромках карты MAT_Glass."""

from math import cos, sin, tau
import numpy as np
from shapely import Polygon, box
from section import Mesh, OAK, IRON, BOARD, GLASS, LIME, STONE, outline, d


class Timber(Mesh):
    def __init__(self, lod, seed):
        super().__init__(lod, seed)
        self.broad = False
        self.nails = []
        self.pulls = []
        self.tile_firing = None
        self.joinery = None

    def face(self, name, mat, points, grain, edge=None, tone=None):
        # Для обмерных домов сохраняем отделку принятой пробы. В серии
        # весь створный набор отделён от крашеного остова до записи Piece.
        if self.joinery is None:
            if mat == BOARD:
                mat = OAK
        elif self.lod < 2:
            role = name.split("/")[-1]
            if mat == "Oak_Fresh" and self.part != "Bread":
                mat = BOARD
            if mat == OAK and (
                self.part == "Lane"
                or name.startswith("inward/upper")
                or "/leaf" in name
                or role.startswith(("loft", "hatch", "meeting", "board", "door"))
            ):
                mat = BOARD
            if mat == BOARD:
                tone = float(np.clip((tone or 1.0) * self.joinery, 0.70, 1.23))
            elif mat == OAK and role.startswith(("post_", "jamb", "case", "lintel", "stop", "stud_")):
                tone = self.joinery - 0.098
            elif self.lod == 1 and mat == GLASS:
                # Пять поверхностей. На среднем плане за переплётом остаётся
                # затемнённый вкладыш на глубине стекла, без блика и ромбов.
                mat, tone = BOARD, 0.69
        elif mat == BOARD:
            mat = OAK
        if self.seed == "house_Sheaf" and mat == LIME and name.startswith("front"):
            name += "/sheaf"
        if self.seed == "house_Spigot" and mat == OAK:
            # Новый дуб под суриком. Притолока дверной коробки ещё без краски.
            if self.lod < 2 and name == "front/post_header":
                mat, tone = BOARD, 1.23
            else:
                mat = "Oak_Fresh"
                if name in ("front/post_3", "front/post_4"):
                    tone = 1.23
        if name == "pull":
            self.pulls.append(np.mean(points, axis=0))
        if mat == LIME and "/relime" in name:
            tone = 1.21
        if mat == "Tile" and self.tile_firing is not None and tone is None:
            tone = self.tile_firing
        super().face(name, mat, points, grain, edge, tone)

    def weather(self, mat, p, wear):
        z = p[:, :, 2]
        # Дублёный валик шорника. В палитре нет кожи, используем
        # тонкую фактуру рога и затемнение от втирания сажи с жиром.
        if self.seed == "house_Collar":
            roll = mat == "Horn"
            wear[roll, :, 1] = .69
            wear[roll, :, 2] = .19
        stock = mat == OAK
        if hasattr(self, "soot_top"):
            chimney = np.array([face[0] == "Flue" for face in self.faces])
            wear[chimney, :, 1] = np.interp(
                z[chimney] - self.soot_top, [-1.0, -0.37, -0.19, 0, 0.071], [0.03, 0.31, 0.85, 0.77, 0.13]
            )
            if hasattr(self, "throat"):
                # Копоть в глубине канала сплошная, на наружной кладке остаётся градиент.
                delta = np.abs(p[chimney, :, :2] - self.throat)
                inside = delta.max(2) <= 0.162
                wear[chimney, :, 1] = np.where(inside, 1.0, wear[chimney, :, 1])
        wear[stock, :, 3] = np.clip(wear[stock, :, 3] + 0.045, 0, 1)
        if self.joinery is not None:
            wear[mat == BOARD, :, 3] = np.maximum(0.69, wear[mat == BOARD, :, 3])
        wear[mat == "Oak_Fresh", :, 3] = 0.085
        metal = mat == IRON
        wear[metal, :, 3] = 0.48
        if self.pulls:
            # Полировка в захвате. Только замкнутые ручки проходят тест библиотеки.
            for c in np.array(self.pulls).reshape(-1, 80, 3).mean(1):
                handle = np.linalg.norm(p - c, axis=-1) < 0.103
                wear[:, :, 3] = np.where(metal[:, None] & handle, 0.026, wear[:, :, 3])
                wear[:, :, 3] = np.where(stock[:, None] & handle, 0.36, wear[:, :, 3])
        # Насыщение у головки и короткий след дождя на той же доске.
        for nail in self.nails:
            dist = np.linalg.norm(p[:, :, :2] - nail[:2], axis=2)
            below = nail[2] - z
            k = np.exp(-((dist / 0.029) ** 2)) * np.exp(-((below / 0.108) ** 2))
            k *= (below >= -0.017) & (stock | metal)[:, None]
            wear[:, :, 0] = np.maximum(wear[:, :, 0], k * 0.98)
            wear[:, :, 2] = np.maximum(wear[:, :, 2], k * 0.69)
        if self.broad:
            # Вода у наружного угла и под концами нижнего подоконника.
            # На сухой извести B нулевой, дождь не начинается на каждом ригеле.
            plaster = mat == LIME
            x, y, zp = p[plaster].transpose(2, 0, 1)
            wet = np.zeros_like(zp)
            for u, head, length, width in getattr(
                self,
                "rain",
                [
                    (4.3128, 2.744, 0.79, 0.146),
                    (-2.845, 1.05, 0.32, 0.115),
                    (-1.455, 1.05, 0.46, 0.098),
                ],
            ):
                drop = np.exp(-(((x - u) / width) ** 2)) * np.clip(1.0 - (head - zp) / length, 0, 1)
                wet = np.maximum(wet, drop * ((zp <= head + 0.001) & (y < 0.025)))
            # Не закрашивать пролёт между концами подоконника.
            # Разрезать по шву нельзя, на середине поля нет вершины.
            wear[plaster, :, 2] = 0.31 * wet
            wear[plaster, :, 0] = 0.12 * wet
            wear[plaster, :, 3] = getattr(self, "lime_age", 0.27) + 0.14 * wet
            # В швах за наружным рядом скапливается грязь и сырость.
            bed = (mat == STONE) & (p[:, :, 1].mean(1) < 0) & (p[:, :, 2].max(1) <= 0.361)
            depth = np.where(z <= 0.19, 0.066, 0.040)
            mortar = bed[:, None] & (abs(p[:, :, 1] + depth) < 0.002)
            wear[:, :, 0] = np.where(mortar, 0.96, wear[:, :, 0])
            wear[:, :, 2] = np.where(mortar, 0.69, wear[:, :, 2])
        # В щели у каменного дома остаётся старая, забрызганная известь.
        if self.seed in ("house_Lace", "house_Taw", "house_Trug", "house_Arbour", "house_Garret"):
            side = (mat == LIME) & (abs(np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0])[:,0]) > .001)
            wear[side, :, 3] = .94
            wear[side, :, 0] += .21 * np.clip(1.7-z[side], 0, 1)
        if self.seed in ("house_Bannock", "house_Loaf"):
            # Цвет свежего среза библиотеки. Без серого налёта старой полки.
            loaves = np.array([face[0] == "Bread" for face in self.faces])
            wear[loaves, :, :3] = 0
            wear[loaves, :, 3] = .12
        if self.seed == "house_Clog":
            # На свежевыдолбленных башмаках нет старения досок прилавка.
            shoes = np.array([face[0] == "Clogs" for face in self.faces]) & (mat == BOARD)
            wear[shoes, :, :3] = 0
            wear[shoes, :, 3] = 0.035
        if self.seed == "house_Hayrack":
            dust = np.clip((1.37 - z) * 0.72, 0.0, 0.86)
            wear[:, :, 0] = np.maximum(wear[:, :, 0], dust * 0.51)
            wear[:, :, 2] = np.maximum(wear[:, :, 2], dust * 0.72)
        if self.seed == "house_Spigot":
            new = (mat == "Oak_Fresh") | (mat == BOARD)
            wear[new, :, :3] *= 0.09
            wear[new, :, 3] = 0.027
        glass = mat == GLASS
        wear[glass, :, 3] = 0.79 + 0.18 * np.sin(p[glass, :, 0] * 11.6 + z[glass] * 4.8)


def glazing(p, a, b, lo, hi):
    # У Linen один свет без второй проекции сетки на гранях отдельных ромбов.
    # Свинец и рельеф стекла находятся на одной непрерывной развёртке.
    if p.lod or p.mesh.broad:
        p.block("glass", GLASS, a, b, lo, hi, d("pane"), None)
        return
    # Шаг ромба в карте 0,5 × 1/3 м, четыре на два. Лёгкий наклон
    # каждой вставки меняет отражение. Смежные края встречаются на свинце.
    w, h = 0.125, 1 / 6
    frame = box(a, lo, b, hi)

    def depth(x, z):
        return d("pane") + 0.0054 * sin(84 * x + 33 * z) + 0.0023 * cos(24 * x - 61 * z)

    for j in range(int(lo * 12) - 2, int(hi * 12) + 3):
        v = j * h / 2 - 0.021
        for i in range(int(a * 8) - 2, int(b * 8) + 3):
            u = (i + 0.5 * (j % 2)) * w
            diamond = Polygon(
                [(u - w / 2, v), (u, v - h / 2), (u + w / 2, v), (u, v + h / 2)]
            ).intersection(frame)
            if diamond.area < 1.0e-7:
                continue
            pts = [p.point(x, z, depth(x, z)) for x, z in outline(diamond)]
            p.mesh.face(f"{p.name}/quarry{i}/{j}", GLASS, pts, p.u, tone=0.74 + 0.25 * sin(23 * i + 5 * j))
    p.block("room", "Dark", a, b, lo, hi, 0.188, None)


def nail(p, key, x, z, t, r=0.014):
    p.mesh.nails.append(p.point(x, z, t))
    # Кованая, чуть гранёная шляпка ловит свет с обеих сторон.
    for j in range(6):

        def edge(i):
            return p.point(x + r * cos(tau * i / 6), z + r * sin(tau * i / 6), t)

        p.mesh.face(key, IRON, [p.point(x, z, t - 0.009), edge(j), edge(j + 1)], p.u)


def plank(p, key, a, b, lo, hi, t, repair, tone, nails):
    mat = "Oak_Fresh" if repair else OAK
    start = len(p.mesh.faces)
    p.block(key, mat, a, b, lo, hi, t, t + 0.024, grain=(0, 1), bevel=0.004, tone=tone)
    if not nails:
        return
    # Точки следа включены в лицевую грань. Их Wear интерполируется по волокну.
    from shapely import MultiPoint, delaunay_triangles, get_parts

    pts = [(x, z) for x in (a + 0.004, b - 0.004) for z in (lo + 0.004, hi - 0.004)]
    for x, z in nails:
        if not a + 0.008 < x < b - 0.008:
            continue
        for y in (z + 0.023, z - 0.018, z - 0.158):
            for u in (max(a + 0.012, x - 0.029), x, min(b - 0.012, x + 0.029)):
                pts.append((u, y))
    if len(pts) == 4:
        return
    del p.mesh.faces[start : start + 2]
    for tri in get_parts(delaunay_triangles(MultiPoint(pts))):
        q = [p.point(x, z, t) for x, z in outline(tri)]
        p.mesh.face(p.name + "/" + key, mat, q, p.v, tone=tone)
