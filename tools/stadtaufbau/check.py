"""Воспроизводимая проверка образцов без записи проб в рабочую игру."""
import re
import shutil
import os
import subprocess
import sys

import numpy as np
import shapely as geo
from export_to_game import ROOT, engine, run
from stadtaufbau.assemble import HERE, GROUND, Model, build, read, ring, dump, accepted, facade, vector


def ground_sample(ground):
    # Непрямоугольные разрезы исходных треугольников, два откоса и русло под водой.
    xs,zs = [-6,-5,-4.5,-4,-3.5,-2.5],[-14,-12,-6,-4]
    boundary = geo.box(xs[0],zs[0],xs[-1],zs[-1]).boundary
    selected = ground.tree.query(boundary,predicate="intersects")
    for x,z in geo.get_coordinates(geo.intersection(geo.boundary(ground.polygons[selected]),boundary)):
        (zs if x in (xs[0],xs[-1]) else xs).append(round(z if x in (xs[0],xs[-1]) else x,5))
    xs,zs = sorted(set(xs)),sorted(set(zs))
    parts = []
    for water in [False,True]:
        points,faces = [],[]
        for z in zs:
            for x in xs:
                h = ground.height([x,z])
                if x in (-4.5,-4) and -12<=z<=-6:
                    h -= .12 if water else .3
                points.append([x,z,h])
        n = len(xs)
        for j,z in enumerate(zs[:-1]):
            for i,x in enumerate(xs[:-1]):
                if water and not (-4.5<=x<-4 and -12<=z<-6):
                    continue
                a = j*n+i
                faces.extend([[a,a+n,a+1],[a+1,a+n,a+n+1]])
        parts.append([points,faces,"MAT_Water" if water else "MAT_Cobble"])
    return dict(parts=parts,outline=list(map(list,boundary.coords)),probes=[[-4.25,-8],[-3,-7],[-5.5,-11]])


def points(base,game):
    paths = []
    for script in ("world/route.gd","tests/walk.gd"):
        text = (game/script).read_text().split("@onready")[0]
        paths.append(geo.LineString([(float(x),float(z)) for x,z in re.findall(
            r"Vector2\(\s*([-\d.]+),\s*([-\d.]+)\)",text)]))
    boxes = [geo.Polygon(ring(base,name)) for name,data in base.nodes.items()
             if data.get("extras",{}).get("placeholder") and np.linalg.norm(base.pose(name)[0])<350]
    markers = read(game/"assets/survey.json")
    keep = geo.union_all([p.buffer(2.6) for p in paths]+[p.buffer(.65) for p in boxes]+
                         [geo.Point(x,z).buffer(3) for x,_,z in markers.values()])
    rng = np.random.default_rng(1513)
    # Сетка без наложений вокруг пути. Нагрузочный тест, исторического смысла у точек нет.
    grid = np.array([(x,z) for x in range(-95,116,3) for z in range(-208,32,3)])
    grid = grid[~geo.intersects(keep,geo.points(grid))]
    rng.shuffle(grid)
    if len(grid)<2300:
        raise ValueError(f"Мало свободных мест для пробы, всего {len(grid)}")
    return [dict(at=p.tolist(),angle=int(rng.integers(0,360)),scale=round(float(rng.uniform(.85,1.1)),2))
            for p in grid[:2300]]


def make(tmp,source=ROOT/"game"):
    game = tmp/"game"
    shutil.copytree(source,game,ignore=shutil.ignore_patterns(
        ".godot","build","buildings","materials","city"))
    base = Model(game/"assets/stadt.glb")
    name = "SM_Steg_04"
    c,b = base.pose(name)
    lo,hi = base.bounds(name)
    start,end = [[*(c[:2]+b[:,0]*v),c[2]+hi[1]] for v in (lo[0],hi[0])]
    bridge = dict(origin=start,end=end,span=hi[0]-lo[0],half=hi[2],replaces=[name])
    refs = sorted(k for k in base.nodes if re.fullmatch("SM_spital_[0-9]+",k))
    if len(refs)<2:
        raise ValueError("Для пробы комплекса нужны несколько крыльев госпиталя")
    c,b = base.pose(refs[0])
    origin = c[:2]+b[:,1]*base.bounds(refs[0])[1][2]
    hospital = dict(origin=[*origin,c[2]],street=list(origin+5*b[:,1]),replaces=refs,
                    blocks=[((ring(base,k)-origin)@b).tolist() for k in refs])
    props = points(base,game)
    book = "art/haeuser/stadt.json"
    records = read(ROOT/book)["buildings"]
    keys = set()
    for row in records:
        key = base.lookup(row["plot"])
        if key in keys:
            raise ValueError(f"{row['id']}: повтор участка в паспортах")
        keys.add(key)
        facade(base,key,vector(row["street"]),row)
    home = dict(id="corn",asset="Corn",source="art/haeuser/Ochsengasse.blend",kind="house",
                status="accepted",passport=book,passport_id="house_-1354_395")
    print("Сверены точки улицы и участка",len(keys),"паспортов. Corn",next(accepted([home]))["plot"])
    (tmp/"layout.json").write_text(dump(dict(items=[home],bridge=bridge,hospital=hospital,
        floor=ground_sample(base.floor(GROUND)),Barrel=props[:2000],Linden=props[2000:])))
    blender = ["blender","-b","--factory-startup","--disable-autoexec","-t","3","--python-exit-code","1"]
    # Контуры L60, ворота и три отрезка должны быть из одной выдачи. Авторские сцены
    # остаются на месте, всё испытание работает с отдельно собранными файлами.
    run(blender+["-P",ROOT/"art/stadtbefestigung/build.py","--",tmp/"stone.blend",
                 "--manifest",tmp/"stone.json"])
    stone = [dict(row,status="accepted",source="stone.blend") for row in read(tmp/"stone.json")]
    run(blender+["-P",HERE/"sample.py","--",tmp],"Пробы готовы")
    return game,read(tmp/"rows.json")+stone,{f:tmp/f for f in ["trial.blend","stone.blend"]}


def walk(game):
    run([engine(),"--headless","--path",game,"--fixed-fps","60","res://tests/walk.tscn"],
        "Конец. Ошибок 0")


def check_foliage(path,row,ground):
    """Метки материалов подменяем только в памяти. Листва не может подменить грунт или попасть в COL."""
    from stadtaufbau.assemble import add_ground
    for collision,reason in [(False,"Видимая земля не совпадает"),(True,"MAT_Foliage в коллизии")]:
        model = Model(path)
        name = "COL_"+row["asset"] if collision else "SM_"+row["asset"]+"_LOD0"
        materials = model.data["materials"]
        materials.append({"name":"MAT_Foliage"})
        if collision:
            model.batches(name)[0]["material"] = len(materials)-1
        else:
            # Отдать траве ровно один треугольник. Остальная земля и вода остаются на месте.
            batch = next(p for p in model.batches(name)
                         if materials[p["material"]]["name"] in ("MAT_Earth","MAT_Cobble"))
            acc = model.data["accessors"]
            original = acc[batch["indices"]]
            stride = {5121:1,5123:2,5125:4}[original["componentType"]]
            model.batches(name).append(dict(batch,material=len(materials)-1,indices=len(acc)))
            acc.append(dict(original,count=3))
            batch["indices"] = len(acc)
            acc.append(dict(original,count=original["count"]-3,byteOffset=original.get("byteOffset",0)+3*stride))
        try:
            add_ground(row,model,ground,dict(asset=row["asset"]),[])
        except ValueError as exc:
            if reason not in str(exc):
                raise
            print("Отклонено",exc)
        else:
            raise ValueError(f"{name}: ошибочно принята листва вместо земли")


def exercise(game,rows,fixtures):
    from copy import deepcopy
    from stadtaufbau.assemble import digest
    from export_to_game import check_glb
    target = game/"assets/city"
    manifest = target/"manifest.json"
    initial = read(manifest)
    sample = target/"hospital.glb"
    model = Model(sample)
    for level in range(3):
        key = "SM_Hospital_LOD"+str(level)
        if not model.nodes[key].get("extras",{}).get("piece"):
            raise ValueError(f"{key}: нет метки Piece")
        for batch in model.batches(key):
            uv2 = model.array(batch["attributes"]["TEXCOORD_1"])
            if not np.any(np.all(np.isclose(uv2,[1.0625,-1.375]),axis=1)):
                raise ValueError(f"{key}: потеряны тон и сдвиг детали")
    broken = game.parent/"lost_piece.glb"
    broken.write_bytes(sample.read_bytes().replace(b'"TEXCOORD_1"',b'"TEXCOORD_9"',1))
    try:
        check_glb(broken)
    except ValueError as exc:
        if "TEXCOORD_1" not in str(exc):
            raise
        print("Проверены три уровня Piece, отклонена утрата TEXCOORD_1")
    else:
        raise ValueError("Не обнаружена потеря Piece")
    paving = next(row for row in rows if row["kind"]=="terrain")
    check_foliage(target/(paving["id"]+".glb"),paving,Model(game/"assets/stadt.glb").floor(GROUND))
    def stamp():
        return {p.name:(digest(p),p.stat().st_mtime_ns) for p in target.iterdir()
                if p.suffix in {".glb",".json",".dat"}}
    reference = stamp()
    if build(game,list(reversed(rows)),fixtures) or reference!=stamp():
        raise ValueError("Повторная сборка изменила данные")
    print("Повторная сборка идентична, времена файлов сохранены")

    def reject(bad,reason):
        before = digest(manifest)
        try:
            build(game,bad,fixtures)
        except ValueError as exc:
            if reason not in str(exc):
                raise
            if digest(manifest)!=before:
                raise ValueError("Не восстановлена предыдущая сборка")
            print("Отклонено",reason)
        else:
            raise ValueError(f"Не обнаружена ошибка {reason}")
    reject(rows+[dict(rows[0],id="second")],"уже занят")
    segment = next(r["id"] for r in rows if r["kind"]=="wall" and len(r["path"])>2)
    for key,reason in [("paving","Разрыв"),(segment,"L60"),("hospital","постоянное имя"),
                       ("testbridge","настил")]:
        bad = deepcopy(rows)
        row = next(r for r in bad if r["id"]==key)
        if key=="paving":
            # Перепад на пороге обязан остановить сборку до замены земли.
            row["sills"] = [[-4.25,-8,3]]
            reason = "расходится с порогом"
        elif key==segment:
            row["path"][1][0] += 1
        elif key=="hospital":
            row["replaces"][0] = "SM_Haus_123"
        elif key=="testbridge":
            row["origin"][2] += .2
            row["end"][2] += .2
        reject(bad,reason)
    if any(digest(target/n)!=h for n,h in initial["files"].items()):
        raise ValueError("После отказа утрачен файл города")
    # Смена одной координаты сохраняет GLB, удаление комплекса возвращает все его объёмы.
    subset = deepcopy([r for r in rows if r["kind"]!="complex"])
    tree = next(r for r in subset if r["kind"]=="tree")
    tree["points"][0]["angle"] += 5
    build(game,subset,fixtures)
    remaining = read(manifest)
    if ((target/"hospital.glb").exists() or len(remaining["items"])!=len(rows)-1 or
            stamp()["linden.glb"]!=reference["linden.glb"] or
            next(i for i in remaining["items"] if i["kind"]=="tree")["points"][0][3]!=tree["points"][0]["angle"]):
        raise ValueError("Неверное удаление или поворот")
    build(game,rows,fixtures)
    print("Удаление комплекса, поворот дерева и повторная установка проверены")
    walk(game)


def pictures(game,folder):
    folder.mkdir(parents=True)
    args = [ROOT/"tools/gpu.sh","timeout","180",sys.executable,ROOT/"tools/spielreife/display.py",
            engine(),"--path",game,"--resolution","1920x1080","--disable-vsync","--max-fps","0","--fixed-fps","10"]
    env = dict(os.environ,__NV_PRIME_RENDER_OFFLOAD="1",__GLX_VENDOR_LIBRARY_NAME="nvidia",
               __VK_LAYER_NV_optimus="NVIDIA_only")
    for suffix in [["res://tests/measure.tscn","--","--shots",folder],
                   ["--script",HERE/"views.gd","--",folder]]:
        result = subprocess.run(args+suffix,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,text=True)
        if result.returncode or "ERROR:" in result.stdout:
            raise ValueError(result.stdout[-1200:])
    if len(list(folder.glob("*.jpg")))!=22:
        raise ValueError("Неполная серия кадров проверки")
    print("Снято 22 кадра")


def test(tmp,views=None,source=ROOT/"game"):
    game,rows,fixtures = make(tmp,source)
    build(game,rows,fixtures)
    exercise(game,rows,fixtures)
    if views:
        pictures(game,views)
    build(game,[dict(r,status="trial") for r in rows],fixtures)
    if (game/"assets/city").exists():
        raise ValueError("Пробная модель осталась в игре")
    walk(game)
    print("Проверены оба направления у пяти ворот с пробами и без них")
