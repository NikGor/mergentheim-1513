"""Спецификация первой очереди. Неподвижные точки входов, годы и ремёсла берём из исходного ряда."""

import json
from section import HERE


# light = (центр, ширина, заполнение, угол левой (+) или правой (-) ставни).
# loft = (смещение, ширина, высота низа, высота верха). Координаты в метрах от пола чердака.
def row(old, jet, datum, hip, entry, lower, upper, loft, braces, chimney=0):
    return dict(
        previous=old,
        jetty=jet / 1000,
        datum=datum,
        hip=hip,
        entry_type=entry,
        lower=lower,
        upper=upper,
        loft=loft,
        braces=braces,
        chimney=chimney,
    )


ORDERS = {
    "Spool": row(
        "Flax",
        124,
        3.10,
        0.81,
        "split",
        [(-0.55, 1.52, "grille", 161), (2.38, 1.04, "grille", 0)],
        [(-2.58, 1.23, "wood", -144), (0.22, 0.94, "grille", 0), (2.08, 1.01, "wood", -158)],
        (-0.38, 0.73, 0.47, 1.94),
        "lr/hrr",
    ),
    "Carter": row(
        "Store",
        145,
        3.09,
        0,
        1.91,
        [(-1.61, 0.94, "glass", -138)],
        [(-1.51, 1.13, "glass", 0), (0.74, 1.62, "glass", -166)],
        (0.14, 1.20, 0.12, 2.1),
        "r/lh",
        1,
    ),
    "Hemp": row(
        "Rope",
        132,
        3.02,
        0,
        "single",
        [(1.66, 1.26, "counter", 0)],
        [(-1.45, 1.20, "grille", 156), (0.22, 0.82, "wood", 0), (1.72, 0.77, "wood", 0)],
        (-0.27, 0.85, 0.58, 1.69),
        "hh/rll",
    ),
    "Shoe": row(
        "Last",
        90,
        2.86,
        0.68,
        "single",
        [(0.67, 1.13, "counter", 0)],
        [(-0.78, 0.78, "wood", 0), (0.79, 0.66, "grille", -150)],
        (0.31, 0.57, 0.67, 1.58),
        "h/lr",
    ),
    "Lathe": row(
        "Turn",
        112,
        3.05,
        0,
        "single",
        [(-1.54, 1.34, "grille", -116)],
        [(-1.43, 1.23, "wood", 0), (0.81, 1.48, "grille", -166)],
        (-0.09, 1.18, 0.44, 1.85),
        "hl/rh",
        -1,
    ),
    "Grain": row(
        "Corn",
        150,
        3.24,
        0,
        2.48,
        [(0.68, 1.29, "grille", 0), (3.46, 1.40, "glass", -144)],
        [
            (-3.63, 1.53, "wood", 0),
            (-1.69, 1.24, "glass", 0),
            (1.44, 1.48, "glass", 0),
            (3.24, 1.20, "wood", 0),
        ],
        (-0.31, 1.60, 0.14, 2.32),
        "rlr/llhr",
    ),
    "Cellar": row(
        "Vine",
        108,
        3.02,
        0.91,
        "single",
        [(0.85, 1.28, "grille", -143)],
        [(-1.21, 0.85, "wood", 0), (0.69, 1.18, "grille", 166)],
        (0.61, 0.69, 0.52, 1.72),
        "l/rr",
    ),
    "Joiner": row(
        "Chest",
        138,
        3.18,
        1.04,
        "single",
        [(-1.75, 2.08, "counter", 0)],
        [(-2.18, 1.20, "glass", 142), (-0.34, 1.41, "glass", 0), (1.88, 1.55, "wood", 0)],
        (0.82, 1.07, 0.15, 2.01),
        "lh/hlr",
        1,
    ),
    "Bark": row(
        "Beam",
        0,
        2.859,
        0,
        2.34,
        [(-2.85, 1.06, "vent", 0), (2.63, 1.34, "vent", 0)],
        [],
        (0.47, 1.36, 0.14, 2.09),
        "lhr/",
    ),
    "Besom": row(
        "Rod",
        118,
        2.91,
        0,
        "single",
        [(0.83, 1.81, "glass", -165)],
        [(-1.61, 1.32, "glass", 0), (0.62, 1.05, "glass", 0), (2.08, 0.94, "wood", 0)],
        (-0.14, 1.23, 0.84, 1.77),
        "rh/hhl",
    ),
    "Manger": row(
        "Stable",
        0,
        2.945,
        1.73,
        2.56,
        [(-1.33, 1.28, "grille", 0), (3.80, 1.62, "vent", 0)],
        [],
        (-0.52, 1.75, 0.15, 2.38),
        "rhhl/",
    ),
    "Valet": row(
        "Lodge",
        96,
        2.86,
        0,
        "split",
        [(-1.23, 0.87, "wood", -162)],
        [(-0.87, 0.94, "grille", 0), (1.44, 0.68, "wood", -133)],
        (-0.81, 0.52, 0.79, 1.48),
        "hr/ll",
    ),
}


def order(name):
    overrides = ORDERS[name]
    rows = [
        s
        for folder in ("konstruktor", "reihe")
        for s in json.loads((HERE.parent / folder / "plots.json").read_text())
    ]
    spec = next(s for s in rows if s["asset"] == overrides["previous"])
    from common_arch import require_access
    from quarter import ledger

    drive = name in ("Carter", "Grain")
    if drive:
        overrides = dict(overrides, passage_id="cart_drive")
    arch = require_access(ledger(), spec, overrides)
    for key in ("parts", "lime_age"):
        spec.pop(key, None)
    if "origin" not in spec:
        # Два обмера до новой нумерации ряда. Середина порога остаётся на оси фасада.
        z = 0.77381432056427 if spec["trade"] == "rope" else 0.7842947840690613
        spec.update(
            origin=[*spec["door"]["path"][0], z],
            replaces=[spec["plot"]],
            offset=0.0,
            floors=2,
            roof="tile",
            eave=5.96 if spec["trade"] == "rope" else 6.09,
            pitch=1.69 if spec["trade"] == "rope" else 1.48,
        )
    spec.update(overrides)
    spec["status"] = "accepted"
    if name == "Bark":
        spec["orientation_note"] = "конёк вдоль улицы, решение координатора 29.12.2026, F"
    spec["gable"] = GABLES.get(name, "hatch")
    spec["vent"] = name in ("Spool", "Hemp", "Shoe", "Cellar", "Valet")
    spec["apron"] = name in ("Spool", "Carter", "Hemp", "Shoe", "Joiner", "Besom")
    if spec["base"] == "stone":
        spec["masonry"] = PIERS[name]
    spec["step"] = min(0.068, (89 - APPROACH.get(name, 0)) / 1000)
    spec.update(
        asset=name,
        layout="bays",
        kind="complex",
        front="gable",
        form="half_hip" if spec["hip"] else "gable",
        finish="broad",
        smoke="chimney" if spec["chimney"] else "vent",
    )
    if name in ("Grain", "Bark", "Manger"):
        spec.update(front="eaves", form="gable", hip=0, dormers={})
        if name == "Grain":
            spec.update(
                oak_finish="natural",
                chimney=1,
                smoke="chimney",
                dormers={"GableHatch": 0.9, "Dormer": -3.2},
            )
        if name == "Bark":
            spec.update(pitch=1.04)
        if name == "Manger":
            spec.update(dormers={"GableHatch": 0.9})
    if drive:
        # Проезд держит прежнюю ось из drives. Калитка рядом с ним,
        # на стороне покоев. Координаты участка и крыши не меняются.
        spec.update(entry_type="split", stone_ground=True, apron=False)
        if name == "Carter":
            spec.update(offset=1.98, lower=[(.76, .64, "grille", 0)])
        else:
            spec.update(offset=-4.31, lower=[(1.02, 1.10, "grille", 0), spec["lower"][1]])
    width = spec["entry_type"] if isinstance(spec["entry_type"], float) else spec["door"]["width"]
    spec["entry"] = [spec["offset"] + sign * width / 2 for sign in (-1, 1)]
    if arch:
        from common_arch import survey
        from neighbours import plan
        import numpy as np

        origin = np.array(spec["origin"][:2])
        front = np.array(spec["street"]) - origin
        x, y = front / np.linalg.norm(front)
        axis = np.array([[y, -x], [-x, -y]])
        survey(spec, arch, axis, origin, plan(spec))
        sill = origin + spec["offset"] * axis[:, 0]
        spec["door"]["path"] = [sill.tolist(), (sill + front).tolist()]
    return spec


# Максимум разности отметок участка и мостовой на 17 вертикалях перед нижней ступенью, мм.
# Вычитаем из бюджета подъёма только если на порог остаётся 88 мм или больше.
APPROACH = {"Hemp": 33, "Shoe": 39, "Lathe": 28, "Bark": 23, "Besom": 22, "Manger": 49}

# Сохранившиеся простенки в порядке от левого угла к правому, м.
PIERS = {
    "Lathe": [1.98, 2.24, 1.14],
    "Grain": [2.37, 1.29, 1.58, 2.37],
    "Cellar": [1.94, 0.96, 2.16],
    "Joiner": [1.16, 1.4, 2.14],
    "Bark": [1.74, 1.63, 2.19, 1.52],
    "Besom": [1.87, 1.04, 1.41],
}

# Датировки относятся к остову, облик проёмов и створок — гипотеза.
GABLES = {
    "Lathe": "blind",
    "Grain": "double",
    "Cellar": "side",
    "Joiner": "split",
    "Bark": "boards",
    "Besom": "twin",
    "Manger": "hay",
    "Valet": "side",
}
