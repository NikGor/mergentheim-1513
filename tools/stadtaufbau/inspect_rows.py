"""Проверка координат, осей и замен всех строк списка без экспорта и правки статуса."""
import json
from pathlib import Path
import re
import numpy as np
import shapely as geo
from stadtaufbau.assemble import Model, accepted, outline, resolve, source_path, vector, wall_axes, unit


def load_rows(path: Path):
    if path.suffix==".md":
        blocks = re.findall(r"\x60{3}json\s*(.*?)\x60{3}",path.read_text(),re.S)
        if not blocks:
            raise ValueError(f"{path.name}: нет блока json")
        records = [json.loads(s) for s in blocks]
    else:
        records = [json.loads(path.read_text())]
    for data in records:
        yield from data.get("items",[data]) if isinstance(data,dict) else data


def inspect(game,paths):
    rows = [r for p in paths for r in load_rows(p)]
    # Все статусы, включая trial, должны подчиняться одному договору.
    list(accepted(rows))
    records = list(accepted([dict(r,status="accepted") for r in rows]))
    owners, errors = {}, []
    axes = wall_axes()
    base = Model(game/"assets/stadt.glb")
    for row in records:
        key,kind = row["id"],row["kind"]
        try:
            src = source_path(row["source"])
            if src.suffix!=".blend":
                raise ValueError("Исходник не .blend")
            _,names,anchors = resolve(row,base,owners)
            note = f"{len(names)} замен"
            if anchors:
                note += " "+", ".join(anchors)
            if kind=="terrain":
                area = outline(row["outline"])
                note = f"{len(row['outline'])-1} рёбер, {area.area:.3f} м²"
            elif kind in {"prop","tree"}:
                if not 0<=row.get("near",0)<row["distance"] or not row["points"]:
                    raise ValueError("Нет дальности или точек")
                for p in row["points"]:
                    q = p["at"] if isinstance(p,dict) else p
                    if len(q) not in [2,3,5]:
                        raise ValueError("Координаты точки")
                    vector(q,len(q))
                note = f'{len(row["points"])} точек'
            elif kind=="wall":
                line = geo.LineString(row["path"])
                name = [n for n,axis in axes.items() if axis.buffer(.01).covers(line)]
                if len(name)!=1:
                    raise ValueError("Ось L60 не найдена")
                a,b = [axes[name[0]].project(geo.Point(p)) for p in [line.coords[0],line.coords[-1]]]
                if (abs(b-a-line.length)>.01 or abs(line.length-row.get("length_m",line.length))>.01
                        or row["width"]<=0 or len(row["cuts"])!=2 or (row["walk_height"] or 0)<0):
                    raise ValueError("Проверь срезы, профиль и направление")
                for cut in row["cuts"]:
                    unit(vector(cut))
                note = f"{name[0]}, длина {line.length:.3f} м"
            elif kind=="bridge":
                distance = np.linalg.norm(vector(row["origin"],3)[:2]-vector(row["end"],3)[:2])
                if distance<.1:
                    raise ValueError("Малая длина настила")
                note += f", настил {distance:.3f} м"
            else:
                center = vector(row["origin"],3)[:2] if "origin" in row else vector(row["plot"])
                unit(vector(row["street"])-center)
            if not src.is_file():
                note += ", исходник ещё не передан"
            print(key,kind,note)
        except (ValueError,TypeError,KeyError) as error:
            errors.append(f"{key}: {error}")
    print(f"Строк {len(records)}, замен {len(owners)}, ошибок {len(errors)}")
    if errors:
        raise ValueError("\n".join(errors))
