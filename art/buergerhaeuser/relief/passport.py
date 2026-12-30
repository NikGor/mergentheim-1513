"""Один вход для имеющихся обмеров и новых участков. Размеры в метрах."""

from section import HERE, np
from neighbours import plan
import json
import os
from pathlib import Path


def read(name):
    source = os.environ.get("HOUSE_PASSPORT")
    if source:
        spec = json.loads(Path(source).read_text())
        if spec["asset"] != name:
            raise ValueError(f"В паспорте нужен asset={name}")
    elif name in ("BurgAcht", "BurgSechs"):
        from burg import plan as measure

        spec = measure(name)
    elif name in ("Cooper", "Broom", "Laundry"):
        spec = json.loads((HERE / (name + ".json")).read_text())
        if name == "Cooper":
            spec.update(
                layout="survey",
                frame_type="storeyed",
                datum=3.29,
                hip=1.49,
                ridge=12.52,
                roof="tile",
                finish="small",
                trade="cooper",
                entry=[0.81, 2.43],
                light=[-2.94, -0.84],
                far_upper=[[-2.68, -0.95], [1.07, 2.67]],
            )
        else:
            early = spec["frame_type"] == "continuous"
            spec.update(
                layout="posts",
                datum=2.79 if early else 3.03,
                hip=0 if early else 1.24,
                finish="small" if early else "broad",
                radii=[0.628] if early else [0.586, 0.544, 0.69],
                entry=[round(spec["offset"] + sign * 0.47, 3) for sign in (-1, 1)],
                light=[round(spec["lower"][0] + sign * (0.609 if early else 0.695), 3) for sign in (-1, 1)],
                far_upper=[[x - 0.53, x + 0.53] for x in spec["upper"]],
            )
    else:
        from orders import order

        from orders import ORDERS

        if name in ORDERS:
            spec = order(name)
        else:
            from quarter import survey

            spec = survey(name)
    if source and "id" in spec:
        from common_arch import require_access
        from quarter import ledger

        passage = require_access(ledger(), spec, spec)
        if passage and any(spec.get("common_arch", {}).get(k) != passage[k] for k in ("path", "width")):
            raise ValueError(f"{name}: проход расходится с ведомостью")
    if spec["layout"] == "survey":
        r, depth = spec["width"] / 2, spec["depth"]
        xy = np.array([[-r, 0], [r, 0], [r, depth], [-r, depth]])
    else:
        xy = np.array(spec["corners"]) if "corners" in spec else plan(spec)
        spec["corners"] = xy.tolist()
        r = xy[1, 0]
        run = (xy[2:, 1].max() + spec["jetty"]) / 2 if spec["front"] == "eaves" else r
        spec.update(
            width=round(2 * r, 5),
            depth=round(xy[2:, 1].mean(), 5),
            height=round(spec["eave"] + spec.get("attic_storey", 0) + spec["pitch"] * run + 0.369, 4),
        )
    if spec["asset"] == "Draper":
        from draper import peak

        spec.update(
            height=round(peak(spec, xy)[2] + 0.155, 4),
            depth=round(np.linalg.norm(xy[3] - xy[0]), 5),
            form="hipped_rear",
        )
    if "peak" in spec:
        spec["height"] = spec["peak"]
    if spec["layout"] == "burg":
        spec["height"] = spec["ridge"]
    if spec["frame_type"] not in ("continuous", "storeyed", "close_stud", "storage"):
        raise ValueError("Неизвестный тип остова")
    if spec["layout"] == "burg" or spec["frame_type"] == "continuous" or spec.get("floors") == 1:
        if spec["jetty"] != 0:
            raise ValueError("Здесь нет отдельного выступающего этажа")
    elif not 0.09 <= spec["jetty"] <= 0.155:
        raise ValueError("Вынос вне задания")
    if not spec["trade"] or set(spec["years"]) - {"lime"} != {"frame", "base", "roof", "alteration"}:
        raise ValueError("Нужны занятие и четыре года")
    from returns import FACES, WORK

    if name in WORK:
        spec["yard_work"], spec["yard_light"] = WORK[name]
    if name in FACES:
        spec["square_side"] = FACES[name]
    # Левый и правый свес в миллиметрах, по фактическому положению соседа.
    ends = {
        "Crimp": (256, 150),
        "Bearer": (96, 256),
        "Shuttle": (256, 96),
        "Bowl": (90, 256),
        "Coil": (256, 90),
        "Cup": (256, 181),
        "Turnip": (183, 256),
        "Hemp": (72, 113),
        "Laundry": (256, 72),
        "Shoe": (121, 256),
        "Hide": (256, 135),
        "Pomace": (136, 256),
        "Tenant": (119, 256),
        "Valet": (256, 119),
    }
    if name in ends:
        spec["eaves_mm"] = ends[name]
    if name in ("Needle", "Press", "Spindle", "Booth", "Reed", "Balance"):
        spec["attic_header"] = True
    if not spec.get("quoins") or name in FACES or name in ends:
        spec["bonded_base"] = True
    return spec, xy
