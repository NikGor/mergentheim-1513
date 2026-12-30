"""Планы обхода от 29.12. Точки шага, наклон, высота глаз и объектив из film-route."""

from math import sin, tau, cos
import numpy as np
from approach import at, floor

# Секунды, начало, конец, цель в плане, наклон (рад), вертикальный угол (°).
CUTS = {
    2: (5, 15.9, -86.85, 22.9, -86.85, 30.0, -85.0, 0.23, 0.33, 64.0),
    5: (6, -139.0, -33.5, -130.1, -34.0, -122.5, -49.0, 0.24, 0.19, 57.0),
    6: (6, -117.5, -58.0, -119.3, -64.0, -126.62, -63.9, 0.13, 0.06, 58.0),
    7: (6, 53.75, -9.41, 62.75, -10.4, 67.04, -1.86, 0.22, 0.33, 61.0),
    9: (5, 84.0, -7.5, 91.5, -7.8, 161.0, -16.0, 0.13, 0.14, 46.0),
}


# По пути от северных ворот и из дворов. Координаты в плане,
# y считаем от земли или от полотна улицы под ногами.
NORTH = {
    "Pannier": [(65, 45., -228., 62., 3., -210., 39), (66, 54., -216.5, 65., 2.45, -210., 57),
                (67, 82., -214.1, 101., 3., -201., 46)],
    "Hidework": [(68, 34.2, -192.3, 37.2, 2.25, -180., 57),
                 (69, 41., -171., 41., 2.65, -154., 53), (70, 41.1, -149., 42., 2., -162., 61)],
    "ReedComb": [(71, 66., -143.4, 79., 3., -138., 49), (72, 81., -150., 73., 3., -152., 57)],
    "Tendril": [(73, -53.7, -111.6, -67., 3.8, -112., 55),
                (74, -77., -110.8, -60., 4.7, -114., 57), (75, -74., -110., -65., 3.8, -104., 57)],
    "Haydoor": [(76, 35., 94., 48., 5.57, 91., 59), (77, 65., 81., 77., 5.84, 91., 56)],
    "Vatroom": [(78, -146., -23., -137., 3.86, -17., 57),
                (79, -145., -23., -154., 4.12, -16., 62), (80, -196., -71.6, -190., 3.66, -77., 61),
                (81, -162., -20.6, -150., 3.94, -15., 55)],
}


# Оси улиц по плану, взгляд с мостовой у входов. Те же камеры до и после замены.
EAST = {
    # Последние жилые ряды от давильни к южным садам.
    "Newroom": [(961, -79, -169.1, -101, 5.4, -162, 56), (962, -113, -171, -93, 5.9, -164, 54)],
    "Pageboy": [(963, -123, -172.8, -144, 5.6, -164, 55), (964, -161, -176, -141, 5.8, -167, 57)],
    "Herbpot": [(965, -190, -139, -179, 6, -158, 53), (966, -207.9, -99, -209, 5., -80, 57)],
    "Toolbin": [(967, -200, -77, -182, 4, -83, 54)],
    "Finecloth": [(971, -79, -111, -101, 5.2, -102, 55), (972, -138, -113.4, -117, 5.7, -106, 57)],
    "Crabapple": [(973, -144, -114, -166, 5.1, -104, 55), (974, -192, -116, -170, 5.3, -107, 58)],
    "Spokeshave": [(975, -125, -95, -139, 4.2, -87, 60)],
    "Whey": [(981, -91, -24, -84, 5, -8, 60), (982, -90, -3, -83, 5, -19, 57)],
    "Oatbag": [(983, -185, 99.1, -165, 5.2, 94, 57), (984, -139, 108.1, -158, 5.8, 96, 57)],
    "Beanpole": [(985, -120, 115, -140, 5.4, 102, 54), (986, -151, 105, -130, 5.8, 102, 56)],
    "Embroidery": [(987, -150, 104.7, -168, 5, 111, 58), (988, -158, 105., -137, 5, 117, 53)],

    # Выход из тупика и два последовательных поворота на северный ряд.
    "Skepper": [(941, -64, -204.9, -42, 5.3, -201, 60), (942, -38, -197.1, -60, 6, -209, 54)],
    "Winnow": [(943, -64, -205.2, -44, 5.8, -197, 58), (944, -38, -196, -60, 5, -205, 59),
               (945, -53.7, -202.4, -40, 6.1, -196, 60)],
    "Vint": [(946, -157, -174, -135, 5.6, -181, 56), (947, -122, -171.4, -143, 5, -180, 55)],
    "Darnneedle": [(948, -107, -170, -84, 5, -177, 52), (949, -47, -169.4, -68, 6, -177, 57)],
    "Trivet": [(951, -181, -113, -160, 5.5, -121, 55), (952, -145, -111.6, -167, 5.4, -119, 57)],
    "Hodman": [(953, -132, -110, -111, 6, -117, 56), (954, -79, -108, -102, 5.3, -117, 56),
               (955, -112, -109, -90, 5.2, -116, 55)],

    "Parcel": [(921, 146, -133, 138, 3.8, -153, 54), (922, 147, -166, 139, 3.7, -144, 52),
               (923, 150, -96, 137, 4, -125, 53)],
    "Tread": [(924, 131, -137.7, 106, 3.9, -140.5, 52), (925, 106, -141.7, 127, 3.6, -137, 54)],
    "Hencoop": [(931, 147, 130, 138, 4, 114, 50), (932, 135.6, 100, 143, 4, 119, 50),
                (938, 147, 131, 138, 6.6, 115, 58), (939, 146, 132, 139, 6.2, 112, 52)],
    "Shank": [(933, 149, 128, 165, 4.7, 109, 51), (934, 179, 102.7, 157, 4, 114, 51),
              (935, 165, 115, 176, 4, 98, 53), (936, 149, 128, 158, 7.7, 109, 55),
              (937, 179, 102.7, 157, 8.5, 107, 54)],
}


def cameras(plots, base, work):
    for first, views in (NORTH | EAST).items():
        if first not in plots:
            continue
        skins = [base.floor("SM_Boden_Stadt")]
        for asset in ("Hadergasse", "Muehlwehr", "Hafner"):
            path = work.parent / "road" / (asset + ".glb")
            if path.exists():
                skins.insert(0, floor(path))
        return [
            dict(number=i, eye=[x, at(skins, [x, z]) + 1.65, z], target=[u, h, v], fov=fov)
            for i, x, z, u, h, v, fov in views
        ]
    # Настил у Burggassentor: art/schloss/{bastei,wehrsteg}.py. Смотрим
    # в город с середины хода, высота глаз 1,65 м над досками.
    if "Currycomb" in plots or "Thread" in plots:
        u = np.array([21.02359, 25.617687])
        u /= np.linalg.norm(u)
        def walk(step, number, x, z, angle):
            a, b = [200., 18.5] + step*u + 1.38*u[::-1]*[1,-1]
            return dict(number=number, eye=[a, 8.828042, b], target=[x, 5., z], fov=angle)
        if "Currycomb" in plots:
            # Со стены торец Haus_003 скрывает лавки токаря и весовщика.
            # Второй вид с переулка под ходом.
            return [
                walk(46.4, 51, 195., 71., 29),
                dict(number=52, eye=[187.7, 4.12, 55.8], target=[181.6, 6.85, 62.6], fov=67),
            ]
        return [walk(28., 53, 178., 51., 23), walk(9., 54, 161., 19., 25)]
    # Середины проходов по COL_PostZwolf, COL_GerberRain и COL_KlosterGang
    # в пятом выпуске. Высоты с учётом роста 1,65 м.
    if "Breeching" in plots:
        return [
            dict(number=55, eye=[-107., 8.204, 185.202], target=[-84., 5., 158.], fov=52),
            dict(number=56, eye=[-59., 8.29, 192.173], target=[-54., 5., 122.], fov=24),
        ]
    if "Hayloft" in plots:
        return [
            dict(number=57, eye=[-107., 8.204, 185.202], target=[-116., 5., 162.], fov=50),
            dict(number=58, eye=[19., 9.237, 186.229], target=[41., 5., 111.], fov=24),
        ]
    if "Shoelast" in plots:
        return [
            dict(number=59, eye=[-107., 8.204, 185.202], target=[-102., 6., 132.], fov=29),
            dict(number=60, eye=[-87., 2.71, 121.3], target=[-100., 5., 124.8], fov=57),
        ]
    if "Larder" in plots:
        return [
            dict(number=61, eye=[-107., 8.204, 185.202], target=[-121., 5., 165.], fov=50),
            dict(number=62, eye=[-122.2, 3.08, 152.8], target=[-133., 4.12, 139.], fov=51),
        ]
    if "CornCrib" in plots:
        # Стоя в переулках второго ряда. С хода их закрывает первый ряд.
        return [
            dict(number=63, eye=[164.1, 4.13, 36.2], target=[150., 5.19, 38.], fov=67),
            dict(number=64, eye=[190., 4.5, 96.2], target=[179., 6.27, 87.], fov=54),
        ]
    if "LederSechs" in plots:
        return [
            dict(number=44, eye=[3.78, 1.16, -83.86], target=[4.22, 2.86, -89.01], fov=81),
            dict(number=41, eye=[5.7, 1.73, -7.5], target=[23., 3., -24.], fov=56),
            dict(number=42, eye=[14., 1.5, -37.], target=[26., 5., -52.], fov=58),
            dict(number=43, eye=[17.6, 1.43, -61.], target=[25., 4.1, -53.], fov=64),
        ]
    if "Groom" in plots:
        # Стена как в gruen/14a, внизу глаз поднят на 1,65 м над грунтом.
        return [
            dict(number=33, eye=[-170., 2.44, 26.], target=[-175., 3., 20.], fov=67),
            dict(number=34, eye=[-98., 2.48, 38.56], target=[-97.6, 3.64, 34.], fov=76),
            dict(number=31, eye=[-207, 2.55, 24], target=[-190, 3.3, 12], fov=59),
            dict(number=32, eye=[-213, 13.2, 43], target=[-167, 1, 2], fov=55),
        ]
    cuts = []
    if "Whorl" in plots:
        cuts = [(9, 149), (7, 49), (5, 0), (6, 179)]
    if "Twig" in plots:
        cuts = [(2, 0), (6, 0), (5, 0)]
    if not cuts:
        return []
    skins = [base.floor("SM_Boden_Stadt")]
    if "Whorl" in plots:
        skins.insert(0, floor(work.parent / "road/Burgstrasse.glb"))
    views = []
    for number, i in cuts:
        seconds, x, z, u, v, tx, tz, low, high, angle = CUTS[number]
        n = 30 * seconds
        path = np.linspace([x, z], [u, v], n)
        t = i / (n - 1)
        pitch = low + (high - low) * t * t * (3 - 2 * t)
        phase = i * tau * 0.93 / 30
        d = np.subtract([tx, tz], path[i])
        d = d / np.linalg.norm(d) * cos(pitch)
        normal = np.array([z - v, u - x])
        foot = path[i] + normal / np.linalg.norm(normal) * 0.014 * sin(phase)
        y = np.mean([at(skins, path[np.clip(i + j, 0, n - 1)]) for j in range(-9, 10)]) + 0.009 * sin(
            2 * phase
        )
        eye = np.array([foot[0], y + 1.65, foot[1]])
        target = eye + np.array([d[0], sin(pitch), d[1]])
        views.append(dict(number=number, frame=i, eye=eye.tolist(), target=target.tolist(), fov=angle))
        # Отдельные повороты с той же отметки глаза. Никогда не выдаём
        # дополнительный вид за кадр фильма.
        aim = (
            {5: [-142.79, 4.0, -42.69], 9: [106.8, 4.27, -4.0]}
            if "Whorl" in plots
            else {6: [-148.0, 5.0, -66.0], 2: [44.0, 4.7, -78.0]}
        )
        if number in aim:
            views.append(dict(number=number + 10, frame=i, eye=eye.tolist(), target=aim[number], fov=angle))
    return views


def fences(base, plots):
    """Только для стенда амбаров. Границы и разрывы из ведомости, высоты условные F."""
    import json
    from pathlib import Path
    import shapely as sh

    if not {"Loft", "Fodder", "Coppice", "Tithe"} <= plots.keys():
        return {}
    town = json.loads((Path(__file__).resolve().parents[2] / "haeuser/stadt.json").read_text())
    area = sh.box(38, -75, 96, -25)
    walls = sh.union_all([sh.Polygon(b["outline"]) for b in town["buildings"]
                          if area.intersects(sh.Polygon(b["outline"]))]).buffer(.015)
    ground = base.floor("SM_Boden_Stadt")
    groups = {}
    seen = []
    for yard in town["yards"]:
        outer, *holes = yard["polygon"]
        line = sh.Polygon(outer, holes).boundary.intersection(area)
        if line.is_empty:
            continue
        gaps = sh.union_all([sh.LineString(g) for g in yard["openings"]]).buffer(.003)
        edges = line - walls - gaps
        if seen:
            edges = edges - sh.union_all(seen).buffer(.015)
        seen.append(line)
        for part in sh.get_parts(edges):
            if part.geom_type != "LineString":
                continue
            for a, b in zip(part.coords, list(part.coords)[1:]):
                span = np.subtract(b, a)
                length = np.linalg.norm(span)
                if length < .1:
                    continue
                count = int(np.ceil(length / 1.65))
                run = np.linspace(a, b, count + 1)
                strip = groups.setdefault("Court_" + yard["boundary"], [])
                for u, v in zip(run, run[1:]):
                    h = ground.height((u + v) * .5)
                    strip.append([*u, *v, h])
    return groups
