"""Входной список остаётся у инструментов. В игру попадают только принятые строки и проверенные данные."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import numpy as np
import shapely as geo
from export_to_game import ROOT, TOOLS, WORK as OTHER, anchors, check_glb, engine, export, run
from stadtaufbau.geometry import Model, axes, section, trim_ground, trim_wall, unit, wall_axes, write_patch

HERE = Path(__file__).resolve().parent
WORK = OTHER.parent / "stadtaufbau"
GROUND = "SM_Boden_Stadt"
WALL = "SM_Stadtmauer"
KINDS = {"house","complex","gate","tower","wall","bridge","terrain","prop","tree"}
ALIASES = {"church","mill","townhall","castle","special"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(data):
    return json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def digest(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()


def source_path(name):
    path = (ROOT/name).resolve()
    if Path(name).is_absolute() or not path.is_relative_to(ROOT/"art"):
        raise ValueError(f"Ожидается относительный путь в art/ для {name}")
    return path


def vector(values, size=2):
    a = np.array(values,float)
    if a.shape!=(size,) or not np.isfinite(a).all():
        raise ValueError(f"Нужно {size} конечных координаты, получено {values}")
    return a


def accepted(rows):
    ids = set()
    books = {}
    thresholds = {}
    linked = {}
    for item in rows:
        key = item["id"]
        if (not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*",key) or key.lower() in ids or
                not re.fullmatch(r"[a-zA-Z0-9_-]+",item["asset"]) or
                re.fullmatch(r"(SM_)?Haus_\d+",key) or item["kind"] not in KINDS|ALIASES|{"street"}):
            raise ValueError(f"Неверное имя, вид или повтор строки {key}")
        ids.add(key.lower())
        if item["status"]=="trial":
            continue
        if item["status"]!="accepted":
            raise ValueError(f"{key}: ожидается accepted или trial")
        row = dict(item)
        if row["kind"]=="street":
            row["kind"] = "terrain"
        for alias,field in (("blend","source"),("cut","outline")):
            if alias in row:
                row[field] = row.pop(alias)
        if "passport" in row:
            book = row["passport"]
            if book not in books:
                houses = read(source_path(book))
                if isinstance(houses,dict):
                    houses = houses.get("buildings",houses.get("houses"))
                books[book] = houses
            names = [row["passport_id"]] if "passport_id" in row else [key,row["asset"]]
            found = [h for h in books[book] if h["id"] in names]
            if len(found)!=1:
                raise ValueError(f"{key}: нужен один паспорт")
            house = found[0]
            for k,val in [("plot",house.get("plot",house.get("point"))),("street",house.get("street"))]:
                if val is not None:
                    if k in row and row[k]!=val:
                        raise ValueError(f"{key}: {k} расходится с паспортом")
                    row[k] = val
        if row["kind"] in ALIASES:
            row["kind"] = "complex"
        if row["kind"]=="complex" and "origin" in row:
            thresholds[key] = (vector(row["origin"],3),vector(row["street"]))
        if "shared_threshold" in row:
            linked[key] = row
        yield row
    for key,row in linked.items():
        target = row["shared_threshold"]
        if target not in thresholds or row["kind"] not in {"gate","tower"}:
            raise ValueError(f"{key}: нет общего порога с комплексом {target}")
        pos,street = thresholds[target]
        start = vector(row["origin"],3)
        if (np.linalg.norm(start-pos)>.01 or
                unit(street-pos[:2])@unit(vector(row["street"])-start[:2])<.99999):
            raise ValueError(f"{key}: не совпали общий порог или нормаль {target}")


def resolve(row,base,owners):
    kind = row["kind"]
    refs = row.get("replaces",[])
    if kind=="house":
        refs = [row["plot"]]
    additional = (kind in {"tower","gate","bridge"} and row.get("replaces")==[] and
                  "origin" in row and ("end" in row if kind=="bridge" else "street" in row))
    if kind in {"complex","bridge","tower","gate"} and not refs and not additional:
        raise ValueError("Нужно перечислить заменяемые коробки в replaces")
    wells = kind=="prop" and row["asset"]=="Well" and row["id"]=="gear_well"
    if wells and refs and (refs!=["SM_"+p["place"] for p in row["points"]] or
                           not all(re.fullmatch(r"SM_well_0[1-57-9]",ref) for ref in refs)):
        raise ValueError("Кольца не совпадают с расстановкой колодцев")
    if kind in {"terrain","wall","prop","tree"} and refs and not wells:
        raise ValueError("Этот вид не заменяет коробки")
    names = []
    required = set(row.get("anchors",[]))
    places = read(ROOT/"docs/design/places.json")["places"]
    for ref in refs:
        name = base.lookup(ref if isinstance(ref,str) else vector(ref))
        if name in owners:
            raise ValueError(f"{name} уже занят {owners[name]}")
        if (name in (WALL,GROUND) or name.startswith(("SM_Boden_","SM_Tauber_")) or
                not (base.nodes[name].get("extras",{}).get("placeholder") or
                     kind in {"gate","bridge","tower","complex"} or wells)):
            raise ValueError(f"Нельзя заменить {name} этой строкой")
        owners[name] = row["id"]
        names.append(name)
        if isinstance(ref,str):
            for p in places:
                plan = p.get("plan")
                if plan and (ref=="SM_"+plan or ref.startswith("SM_"+plan+"_")):
                    required.add("ANCHOR_"+p["id"].replace(".","__"))
        else:
            required.update(anchors(*ref))
    return refs,names,sorted(required)


def facade(base,name,street,info):
    center,basis = base.pose(name)
    side = (street-center[:2]) @ basis
    index = int(np.argmax(abs(side)))
    front = basis[:,index]*np.sign(side[index])
    lo,hi = base.bounds(name)
    depth,width = (hi-lo)[[2*index,2-2*index]]
    if (abs(side[index])<=depth*.5 or abs(width-info["width"])>max(.45,width*.06)
            or abs(depth-info["depth"])>max(.55,depth*.06)):
        raise ValueError(f"{name}: проверь улицу и размеры участка {width:.2f} × {depth:.2f}")
    return np.r_[center[:2]+front*info["depth"]*.5,center[2]],front


def ring(base,name):
    center,basis = base.pose(name)
    a,b = base.bounds(name)
    return np.array([[a[0],a[2]],[b[0],a[2]],[b[0],b[2]],[a[0],b[2]]]) @ basis.T+center[:2]


def outline(points):
    if len(points)<4 or points[0]!=points[-1]:
        raise ValueError("Контур должен замыкаться")
    shape = geo.Polygon(points)
    if not shape.is_valid or shape.area<1.e-4:
        raise ValueError("Неверный контур поверхности")
    return shape


def add_ground(row,model,ground,item,plots):
    area = outline(row["outline"])
    if any(area.intersection(other).area>1e-6 for other,_,_,_ in plots):
        raise ValueError("Перекрытие поверхностей")
    surface = model.floor("COL_"+item["asset"])
    # Границы обеих триангуляций проверяем по вершинам и точкам пересечения.
    coverage = geo.union_all(surface.polygons)
    if (area.difference(coverage.buffer(.001)).area>1e-5 or
            coverage.difference(area.buffer(.001)).area>1e-5 or
            abs(float(geo.area(surface.polygons).sum())-coverage.area)>.001):
        raise ValueError("Коллизия земли не покрывает вырез ровно один раз")
    visible = model.floor("SM_"+item["asset"]+"_LOD0",walkable_only=True)
    skin = geo.union_all(visible.polygons)
    if area.difference(skin.buffer(.001)).area>1e-5 or skin.difference(area.buffer(.001)).area>1e-5:
        raise ValueError("Видимая земля не совпадает с контуром выреза")
    points = set(area.exterior.coords) | set(map(tuple,geo.get_coordinates(coverage.boundary)))
    points.update(map(tuple,geo.get_coordinates(skin.boundary)))
    peak = max(abs(ground.height(p)-layer.height(p,.001)) for p in points for layer in (surface,visible))
    if peak>.01:
        raise ValueError(f"Разрыв на краю земли {peak:.4f} м")
    for p in row.get("sills",[]):
        x,z,h = vector(p,3)
        if any(abs(layer.height([x,z])-h)>.01 for layer in (surface,visible)):
            raise ValueError(f"Земля расходится с порогом {p}")
    probes = row.get("probes",[]) or [list(area.representative_point().coords[0])]
    item["probes"] = [[*p,surface.height(vector(p))] for p in probes]
    if any(abs(visible.height([x,z])-h)>.01 for x,z,h in item["probes"]):
        raise ValueError("Физика расходится с видимой землёй")
    item["edge_error"] = float(peak)
    plots.append((area,surface,visible,item))


def at_ground(p,ground,plots):
    for area,surface,_,_ in plots:
        if area.covers(geo.Point(p)):
            return surface.height(p)
    return ground.height(p)


def check_threshold(row, item, ground, plots):
    """Проверяем подъём с места шага. При отдельном экспорте улицы ещё нет."""
    x,z,h = item["origin"]
    sill = vector(row.get("sill", [x,z]))
    # У проб из временных файлов (trial.blend, stone.blend) паспорта нет.
    card = {}
    if Path(row["source"]).parts[:1] == ("art",):
        path = source_path(row["source"]).with_suffix(".json")
        if path.is_file():
            card = read(path)
    if not isinstance(card,dict) or "step" not in card or "approach_mm" not in card:
        for area,surface,visible,_ in plots:
            if area.covers(geo.Point(sill)) and any(
                    abs(h-layer.height(sill))>.01 for layer in (surface,visible)):
                raise ValueError(f'{item["id"]}: порог не совпадает с заменённой землёй')
        return
    expected = vector(card["approach_mm"],17)
    top = h + float(card["step"])
    axis = axes(item["front"])
    points = [sill + axis @ [u,.595] for u in np.linspace(-.32,.32,17)]
    # При подборе частей сборщик проверяет дом и без дороги. Смешанный
    # подход может частично лежать за вырезом, там остаётся исходная земля.
    approach = geo.LineString(points)
    if not any(area.intersects(approach) for area,_,_,_ in plots):
        return
    for i,p in enumerate(points):
        physical,skin = next(((a,b) for area,a,b,_ in plots if area.covers(geo.Point(p))),
                             (ground,ground))
        rise = (top-physical.height(p))*1000
        visible = (top-skin.height(p))*1000
        if not (15<=rise<=90 and abs(rise-expected[i])<=3 and visible>=0):
            raise ValueError(f'{item["id"]}: точка {i+1}, подъём {rise:.2f} мм, '
                             f'по паспорту {expected[i]:.2f}, видимый {visible:.2f}')


def scatter(row,ground,plots,item):
    distance = float(row["distance"])
    near = float(row.get("near",0))
    if not 0<=near<distance or not row["points"]:
        raise ValueError("Нужны положительная дальность и точки постановки")
    points = []
    for p in row["points"]:
        if isinstance(p,list):
            p = {"at":p[:3],"angle":p[3],"scale":p[4]} if len(p)==5 else {"at":p}
        pos = p["at"]
        if len(pos)==2:
            pos = [*pos,at_ground(vector(pos),ground,plots)]
        values = vector([*pos,p.get("angle",0),p.get("scale",1)],5)
        if values[4]<=0:
            raise ValueError("Масштаб должен быть положительным")
        points.append(values.tolist())
    if "moving_part" in row and (len(points)!=1 or points[0][4]!=1 or near!=0):
        raise ValueError("Для подвижной части нужна одна точка без масштаба и ближнего отсечения")
    item.update(points=points,distance=distance,near=near,collision=row.get("collision",True))


def locate(row,base,info,names,item,masks):
    kind = item["kind"]
    if kind=="bridge":
        origin,end = vector(row["origin"],3),vector(row["end"],3)
        front = unit(origin[:2]-end[:2])
        item["end"] = end.tolist()
        # При необходимости вырезаем только указанные полосы прежних подсыпок.
        for points in row.get("approaches",[]):
            polygon = outline(points)
            if not polygon.equals(polygon.convex_hull):
                raise ValueError("Вырез подхода должен быть выпуклым")
            masks["Approaches"].append(np.array(geo.orient_polygons(polygon).exterior.coords[:-1]))
    elif kind=="wall":
        origin = vector(row.get("origin",[0,0,0]),3)
        front = unit(vector(row.get("street",origin[:2]+[0,1]))-origin[:2])
        item.update({k:row[k] for k in ("path","cuts","walk_height","width")})
        if "length_m" in row:
            item["length_m"] = float(row["length_m"])
    else:
        street = vector(row["street"])
        if kind=="house" or "origin" not in row:
            name = base.lookup(vector(row["plot"])) if "plot" in row else names[0]
            if name not in names:
                raise ValueError("Опорная коробка не входит в replaces")
            origin,front = facade(base,name,street,info)
        else:
            origin = vector(row["origin"],3)
            front = unit(street-origin[:2])
        if kind in {"tower","gate"}:
            footprint = geo.Polygon(np.array([[-.5,0],[.5,0],[.5,-1],[-.5,-1]])*
                      [info["width"],info["depth"]] @ axes(front).T + origin[:2])
            if names and "shared_threshold" not in row:
                match = geo.Polygon(ring(base,names[0]))
                if match.hausdorff_distance(footprint)>.05:
                    raise ValueError("Основание башни или ворот смещено относительно плана")
            for name in masks:
                if name!="Approaches":
                    masks[name].append(np.array(geo.orient_polygons(footprint).exterior.coords[:-1]))
        item["depth"] = info["depth"]
        item["width"] = info["width"]
    item.update(origin=origin.tolist(),front=front.tolist())


def patches(base,folder,plots,masks,spans):
    spans.sort(key=lambda s:s[:3])
    for (before,_,b,left),(after,a,_,right) in zip(spans,spans[1:]):
        if before!=after:
            continue
        if b>a+.001:
            raise ValueError("Секции стены накладываются")
        if abs(a-b)<.01:
            a1,a2 = unit(left["cuts"][1]),unit(right["cuts"][0])
            if (abs(a1@a2)<.99999 or abs(left["width"]-right["width"])>.01 or
                    abs((left["walk_height"] or 0)-(right["walk_height"] or 0))>.01):
                raise ValueError("Расхождение срезов или хода стены")
    result = {}
    if plots:
        seam = {}
        cut = geo.union_all([p for p,_,_,_ in plots])
        geo.prepare(cut)
        batches = [trim_ground(*args,cut,seam) for args in base.triangles(GROUND)]
        result[GROUND] = write_patch(folder/(GROUND+".dat"),batches)
        # Отдельные ленты воды и дорог лежат поверх серой земли. Внутри выреза
        # их заменяет тот же участок. Их отметки не участвуют в проверке шва.
        for name in sorted(base.nodes):
            if not name.startswith(("SM_stadtbach-","SM_stadt-wette","SM_Tauber_","SM_Friedgraben","SM_Wege")):
                continue
            original = list(base.triangles(name))
            clipped = [trim_ground(*args,cut,{}) for args in original]
            if any(len(v)!=len(out[0]) or len(f)!=len(out[2])
                   for (v,_,f),out in zip(original,clipped)):
                result[name] = write_patch(folder/(name+".dat"),clipped)
        for area,surface,visible,item in plots:
            for p,h in seam.items():
                if area.boundary.distance(geo.Point(p))<.0001:
                    item["edge_error"] = max(item["edge_error"],abs(surface.height(p,.001)-h),
                                             abs(visible.height(p,.001)-h))
            if item["edge_error"]>.01:
                raise ValueError(f'{item["id"]}: край выреза расходится с рельефом')
    for name,pieces in masks.items():
        if name not in base.nodes:
            continue  # Линия плана без серой сетки, например новый ход.
        if pieces:
            lo,hi = base.bounds(name)
            pieces = [p for p in pieces if (p.min(0)<=hi[[0,2]]).all() and (p.max(0)>=lo[[0,2]]).all()]
        if pieces:
            batches = [trim_wall(*args,pieces) for args in base.triangles(name)]
            path = folder/(name+".dat")
            result[name] = write_patch(path,batches)
            # muenzgang.md: 13 закрытых торцов и полуторец у № 16.
            # При любом другом срезе сохраняем всю оставшуюся геометрию.
            if name==WALL and digest(path)=="07838f009b4b54cdb3663dad4f6c6039bab93c6a2618c5a33b435523e6eb35c8":
                result[name] = write_patch(path,[])
    return result


def prepare(game,folder,rows,old,fixtures):
    base = Model(game/"assets/stadt.glb")
    ground = base.floor(GROUND)
    lines = wall_axes()
    masks = {name:[] for name in [*lines,"Approaches"]}
    owners, plots, spans, output, cache = {}, [], [], [], {}
    old_items = {i["id"]:i for i in old["items"]}
    versions = [digest(TOOLS/"asset.py"),digest(ROOT/"art/materials/palette.json")]
    # Опора для ствола должна быть определена до чтения точек. Порядок строк не важен.
    for row in sorted(accepted(rows),key=lambda r:(r["kind"]!="terrain",r["id"])):
        key,kind = row["id"],row["kind"]
        refs,names,required = resolve(row,base,owners)
        src = fixtures.get(row["source"]) or source_path(row["source"])
        ready = row["source"] in fixtures and src.suffix==".glb"
        if not ready and src.suffix!=".blend":
            raise ValueError(f"{key}: нужен .blend")
        if src not in cache:
            cache[src] = digest(src)
        spec = dict(asset=row["asset"],kind=kind,freeze=True,city=True,anchors=required,
                    collision=row.get("collision",True),frame=int(row.get("frame",1)))
        if "moving_part" in row:
            spec["moving_part"] = row["moving_part"]
        if "scene" in row:
            spec["scene"] = row["scene"]
        signature = sha256(dump([cache[src],spec,versions]).encode()).hexdigest()
        filename = key+".glb"
        path = game/"assets/city"/filename
        if not (old_items.get(key,{}).get("signature")==signature and path.is_file()
                and old["files"].get(filename)==digest(path)):
            path = folder/filename
            if ready:
                shutil.copyfile(src,path)
                check_glb(path,required,kind=="terrain",not spec["collision"])
            else:
                export(src,path,spec)
        model = Model(path)
        info = json.loads(model.nodes["COL_"+row["asset"]]["extras"]["plot"]) if spec["collision"] else {}
        item = dict(kind=kind,id=key,asset=row["asset"],signature=signature,
                    anchors=required,replaces=refs)
        for field in ("oak_finish", "house_tone", "moving_part", "passage", "house_age", "landmark"):
            if field in row:
                item[field] = row[field]
        output.append(item)
        if kind=="terrain":
            add_ground(row,model,ground,item,plots)
        elif kind in {"prop","tree"}:
            scatter(row,ground,plots,item)
            item["levels"] = sorted(int(k[-1]) for k in model.nodes if k.startswith("SM_"))
        else:
            locate(row,base,info,names,item,masks)
            if kind=="wall":
                (a,b),cut = section(item,model,ground,lines)
                spans.append((item["axis"],a,b,item))
                masks[item["axis"]].extend(cut)
            if kind in {"house","gate","tower","complex"}:
                check_threshold(row,item,ground,plots)
    return dict(version=1,items=output,patches=patches(base,folder,plots,masks,spans),
                base=digest(game/"assets/stadt.glb"))


def materials(folder,old,dest):
    lib = ROOT/"art/materials"
    sources = [lib/n for n in ("stage.py","run.sh","foliage.py","library.gd","surface.gdshader","spuren/peel.gdshader","palette.json")]
    sources += sorted((lib/"maps").glob("*.png"))
    if not (lib/"maps/foliage.png").exists():
        sources.append(lib.parent/"gruen/foliage.png")
    signature = sha256(dump([(p.name,digest(p)) for p in sources]).encode()).hexdigest()
    files = {f:v for f,v in old["files"].items() if f.startswith("materials/")}
    if old.get("library")==signature and files and all(
            (dest/f).is_file() and digest(dest/f)==v for f,v in files.items()):
        return signature, files
    # Общие карты помещаются в пакет один раз. Настройки сжатия берём у задачи материалов.
    subprocess.run([lib/"run.sh","install",folder],check=True,stdout=subprocess.PIPE)
    return signature,{}


def verify(game):
    command = [engine(),"--headless","--path",game]
    run(command+["--import"])
    run(command+["--script","res://tests/city.gd"], "Сборка проверена")


def publish(game,dest,stage,new,old):
    # Производные данные принадлежат только этой сборке. Чужой и вручную исправленный файл не затираем.
    changed = {}
    for name in sorted(set(old["files"]) | set(new["files"])):
        dst = (dest/name).resolve()
        if not dst.is_relative_to(dest) or not name.endswith((".dat",".bin",".glb",".gd",".gdshader",".png",".json")):
            raise ValueError(f"Недопустимый путь {name}")
        current = digest(dst) if dst.is_file() else None
        if current==new["files"].get(name):
            continue
        if current and current!=old["files"].get(name):
            raise ValueError(f"{name} изменён вручную, сохрани правку в исходнике")
        source = stage/name if name in new["files"] else None
        changed[dst] = source
        for suffix in (".import",".uid"):
            meta = dst.with_name(dst.name+suffix)
            if source is None and meta.exists():
                changed[meta] = None
            if source and not meta.exists() and name.endswith(".png") and suffix==".import":
                changed[meta] = Path(str(source)+suffix)
    manifest = dest/"manifest.json"
    if new["items"]:
        text = dump(new)+"\n"
        if not manifest.exists() or manifest.read_text()!=text:
            source = stage/manifest.name
            source.write_text(text)
            changed[manifest] = source
    elif manifest.exists():
        changed[manifest] = None
    # При ошибке импорта восстанавливаем предыдущий набор без редактирования кеша.
    backups = {path:path.read_bytes() if path.exists() else None for path in changed}
    try:
        for path,source in changed.items():
            if source is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                shutil.move(source,path)
        verify(game)
    except BaseException:
        for path,data in backups.items():
            if data is None:
                path.unlink(missing_ok=True)
                for suffix in (".import",".uid"):
                    Path(str(path)+suffix).unlink(missing_ok=True)
            else:
                path.write_bytes(data)
        if changed:
            run([engine(),"--headless","--path",game,"--import"])
        raise
    finally:
        # Удаляем только пустые каталоги, которые сама сборка создала для этой выдачи.
        for folder in (dest/"materials/maps",dest/"materials",dest):
            if folder.is_dir() and not folder.is_symlink() and not any(folder.iterdir()):
                folder.rmdir()
    print(f'Принято {len(new["items"])}, изменено файлов {len(changed)}')
    return len(changed)


def build(game,rows,fixtures=None):
    if not (game/"tests/city.gd").is_file():
        raise ValueError("Нужен проект прогулки")
    dest = game/"assets/city"
    path = dest/"manifest.json"
    old = read(path) if path.exists() else dict(version=1,items=[],files={})
    if old.get("version")!=1 or dest.is_symlink():
        raise ValueError("Неизвестный каталог сборки")
    WORK.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        folder = Path(tmp)/"assets"
        folder.mkdir()
        new = prepare(game,folder,rows,old,fixtures or {})
        files = {}
        if new["items"]:
            new["library"],files = materials(folder,old,dest)
        for item in new["items"]:
            name = item["id"]+".glb"
            if not (folder/name).exists():
                files[name] = old["files"][name]
        for src in folder.rglob("*"):
            if src.is_file() and src.suffix!=".import":
                files[src.relative_to(folder).as_posix()] = digest(src)
        new["files"] = files
        return publish(game,dest,folder,new,old)
