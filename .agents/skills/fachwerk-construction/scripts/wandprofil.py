"""D37. Одна таблица для двух построителей, Blender и игрового GLB. Таблица не требует numpy и bpy."""

import json
from functools import lru_cache
from math import isfinite
from pathlib import Path


@lru_cache
def table(profile="B"):
    if profile not in ("A", "B"):
        raise ValueError("профиль D37 должен быть A или B")
    source = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
    rows = source.split("<!-- D37 -->", 1)[1].split("<!-- /D37 -->", 1)[0].strip().splitlines()
    result = {}
    for row in rows[2:]:
        key, name, a, b, tol = [s.strip() for s in row.strip("|").split("|")]
        result[key] = (int(a if profile == "A" else b), int(tol), name)
    return result


def level(role, profile="B"):
    return table(profile)[role][0] / 1000


def passport(path, asset):
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        if not all(isinstance(r, dict) for r in data):
            raise ValueError("список паспортов должен содержать объекты")
        rows = [r for r in data if asset.lower() in (str(r.get("asset", "")).lower(), str(r.get("id", "")).lower())]
        if len(rows) != 1:
            raise ValueError(f"нужен один паспорт для {asset}")
        data = rows[0]
    if not isinstance(data, dict) or type(data.get("jetty")) not in (int, float) or not 0 <= data["jetty"] < 2:
        raise ValueError("в паспорте нужен jetty в метрах, включая явный 0")
    return data


def measure(data, profile, ray):
    """ray(x, y, z_start) -> (координата Z или None, материал), всё в системе glTF."""
    rows = data.get("relief")
    if not isinstance(rows, dict) or not {"post", "upper"} <= rows.keys():
        raise ValueError("нужны точки relief.post и upper по разрезу D37")
    # Над сплошным каменным низом поле начинается на верхнем этаже.
    # Оба луча должны относиться к одной и той же исходной стойке.
    tier = ".upper" if data.get("base") == "stone" and rows.keys().isdisjoint({"edge", "core"}) else ""
    if not {"edge" + tier, "core" + tier} <= rows.keys():
        raise ValueError(f"нужны точки relief.edge{tier} и core{tier} по разрезу D37")
    depths = table(profile)
    hits = {}
    for key, pair in rows.items():
        role = key.split(".")[0]
        if role not in {*depths, "upper"} or role in ("band", "stroke"):
            raise ValueError(f"нет роли D37 {key}")
        if not isinstance(pair, list) or len(pair) not in (2, 3) or not all(isfinite(x) for x in pair):
            raise ValueError(f"{key} требует [X, Y] или [X, Y, Z старта]")
        x, y = pair[:2]
        z, mat = ray(x, y, pair[2] if len(pair) == 3 else 1.0)
        hits[key] = (x, y, z, mat.lower())
    if hits["post"][1] >= hits["upper"][1]:
        raise ValueError("верхняя опора должна находиться выше нижней")
    for key, (x, y, z, mat) in hits.items():
        role, _, tier = key.partition(".")
        if tier not in ("", "upper"):
            raise ValueError("для верхнего этажа укажи суффикс .upper")
        base = "upper" if tier else "post"
        expected, tol, label = depths.get(role, (round(data["jetty"] * 1000, 2), 10, "Вынос этажа"))
        if role == "edge":
            # Луч может попадать на затёртый участок. Глубокие места ищет scan.
            lo, hi = expected - tol, depths["core"][0] + depths["core"][1]
            expected, tol, label = (lo + hi) / 2, (hi - lo) / 2, "Край поля у дерева"
        ref = hits[base]
        mm = None if z is None or ref[2] is None else round((z - ref[2]) * 1000, 1)
        materials = ("oak",)
        if role in ("edge", "core"):
            materials = ("lime", "clay", "loam", "plaster")
        elif role in ("plinth", "foot", "threshold"):
            materials = ("stone", "rubble", "ashlar", "brick")
        elif role == "pane":
            materials = ("dark", "glass", "cloth", "linen")
        elif role in ("gate", "door", "doorstop", "stop", "shutter", "bar", "frame"):
            materials = ("oak", "board")
        if mm is None or "oak" not in ref[3] or not any(k in mat for k in materials):
            status = "проверь луч"
        elif abs(mm - expected) > tol:
            status = "вне профиля"
        else:
            status = "замер"
        yield dict(side="+Z", role=key, label=label, xyz=[x, y, round(z, 5) if z is not None else None], ref=list(ref[:3]),
                   material=mat, mm=mm, target=expected, tolerance=tol, status=status)


def scan(depth, mat, profile):
    """Сетка 25 мм. Проверяем не одиночный зазор, а подъём обмазки от дерева в поле."""
    import numpy as np

    # Одинаковые индексы для четырёх направлений, вне фасада нет материала.
    kind = np.pad(mat, 3)
    z = np.pad(depth, 3)
    y, x = np.where(kind == 1)
    pairs = []
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        good = np.logical_and.reduce([kind[y + k * dy, x + k * dx] == 2 for k in (1, 2, 3)])
        i, j = y[good], x[good]
        edge = z[i + dy, j + dx]
        pairs.append(np.column_stack((i - 3, j - 3, 1000 * (z[i, j] - edge),
                                      1000 * (z[i + 3 * dy, j + 3 * dx] - edge))))
    pairs = np.concatenate(pairs)
    # Отдельные выпуски и откосы оставляем на точечный обмер.
    pairs = pairs[(abs(pairs[:, 2]) < 120) & (abs(pairs[:, 3]) < 60)]
    if not len(pairs):
        return None
    d = table(profile)
    rise = d["core"][0] - d["edge"][0]
    # Первый луч в 0..25 мм от шва может уже выйти за затирку. Часть шва
    # выведена вровень. Ищем несколько глубоких участков, не единичный выброс.
    low, upper, high = map(float, np.percentile(pairs[:, 3], (25, 75, 95)))
    limit = d["jamb"][0] + d["jamb"][1] - d["edge"][0] + d["edge"][1]
    outlier = (pairs[:, 2] > limit) | (pairs[:, 2] < -20)
    errors = int(outlier.sum())
    reason = ""
    if len(pairs) >= 40:
        if errors > 0.1 * len(pairs):
            reason = "проверь выступ дерева и посадку полей"
        elif high < rise * 0.30:
            reason = "плоская обмазка"
        elif low > rise * 1.4:
            reason = "слишком глубокая кромка"
    pick = np.flatnonzero(outlier)[0] if errors and reason.startswith("проверь") else np.argmin(abs(pairs[:, 3] - high))
    i, j, gap, delta = pairs[pick]
    return dict(count=len(pairs), steps=errors, q75=round(upper, 1), q95=round(high, 1), rise=rise, reason=reason,
                y=int(i), x=int(j), gap=round(gap, 1), sample=round(delta, 1))
