"""Проверки доставки. Для каждого уровня измеряем длины касательных и цену в самом GLB."""

from pathlib import Path
import sys, json, os
import numpy as np

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / "tools"), str(root / "art/buergerhaeuser/ochsengasse_13")]
from landing import Model, facade, axes, resolve, top
from approach import surfaces, at
from sheds import inspect
from corners import inspect_corners


def stairs(h, row):
    city = Model(root / "game/assets/stadt.glb")
    _, names, anchors = resolve(row, city, {})
    slope = city.floor("SM_Boden_Stadt")
    spec = json.loads(h.nodes["COL_Cooper"]["extras"]["plot"])
    start, front = facade(city, names[0], row["street"], spec)
    axis = axes(front)

    def plan(x, y):
        return start[:2] + axis @ [x, -y]

    body = h.data["meshes"][h.nodes["SM_Cooper_LOD0"]["mesh"]]
    stone = next(
        t
        for t in body["primitives"]
        if h.data["materials"][t["material"]]["name"] in ("MAT_Rubble", "MAT_Lime_Rubble")
    )
    tri = h.array(stone["attributes"]["POSITION"])[h.array(stone["indices"]).reshape(-1, 3)]
    nodes = {n["name"]: n for n in h.data["nodes"]}
    for key in anchors:
        x, z, y = nodes[key]["translation"]
        assert abs(z - top(x, -y, tri)) < 0.007
    gaps = []
    for x in np.linspace(1.09, 2.14, 17):
        low = top(x, -0.37, tri)
        high = top(x, -0.11, tri)
        gaps.append((low + start[2] - slope.height(plan(x, -0.62)), high - low))
    print("17 rises mm", np.round(np.min(gaps, 0) * 1000, 1), np.round(np.max(gaps, 0) * 1000, 1))
    assert np.min(gaps) > 0 and np.max(gaps) <= 0.09
    assert np.linalg.norm(plan(-3.78, 6.565) - [-107.752, 66.955]) < 0.025


def lane(h, spec):
    key = spec["asset"]
    rows = json.loads((out / "game/row.json").read_text())
    row = next(r for r in rows if r["id"] == spec["id"])
    ground = (
        Model(root / "game/assets/stadt.glb").floor("SM_Boden_Stadt")
        if spec.get("new_plot")
        else Model(out / "game/Ochsengasse.glb").floor("COL_Ochsengasse")
    )
    skins = surfaces(out.parent, spec, ground) if spec.get("new_plot") else [ground]
    body = h.data["meshes"][h.nodes[f"SM_{key}_LOD0"]["mesh"]]
    stone = next(
        t
        for t in body["primitives"]
        if h.data["materials"][t["material"]]["name"] in ("MAT_Rubble", "MAT_Lime_Rubble")
    )
    tri = h.array(stone["attributes"]["POSITION"])[h.array(stone["indices"]).reshape(-1, 3)]
    axis = axes(row["front"])
    origin = np.array(row["origin"])
    if key in ("BurgAcht", "Posthof", "Butcher", "Reiff", "Quill", "Chisel", "Bore", "Collar", "Vintner", "Brewer", "Tanner", "Weaver", "Carpenter", "Midwife", "Greta", "Kin", "Escort", "Steam", "Receiver", "Factor", "Suetzel"):
        anchor = next(node["translation"] for node in h.data["nodes"] if node["name"] == spec["anchors"][0])
        x, z, y = anchor
        assert abs(z - top(x, -y, tri)) < 0.007 and abs(x - spec["offset"]) < 0.001
    for house in spec.get("houses", [spec]):
        offset = house.get("centre", 0) + house.get("offset", 1.62)
        gaps = []
        for x in offset + np.linspace(-0.32, 0.32, 17):
            low = top(x, -0.37, tri)
            high = top(x, -0.11, tri)
            gaps.append((low + origin[2] - at(skins, origin[:2] + axis @ [x, 0.595]), high - low))
        print("17 rises mm", np.round(np.min(gaps, 0) * 1000, 1), np.round(np.max(gaps, 0) * 1000, 1))
        assert np.min(gaps) > 0 and np.max(gaps) <= 0.09
        if "sill" in house:
            assert np.allclose(origin[:2] + axis @ [offset, 0], house["sill"], atol=1.0e-6, rtol=0)
            assert np.allclose(np.array(gaps)[:, 0] * 1000, house["approach_mm"], atol=0.11)
    collision = h.data["meshes"][h.nodes["COL_" + key]["mesh"]]["primitives"][0]
    points = h.array(collision["attributes"]["POSITION"])
    if spec.get("kind") == "special" and (out/(key+".col.npy")).is_file():
        expected = np.load(out/(key+".col.npy"))[:,:,[0,2,1]]*[1,1,-1]
        assert h.array(collision["indices"]).size == expected.shape[0]*3
        for corner in expected.reshape(-1,3):
            assert np.linalg.norm(points-corner,axis=1).min()<1.e-5
        return
    if "common_arch" in spec:
        import common_arch

        common_arch.verify(h, spec, collision)
    elif spec.get("yard_work") in ("stairs","lean_to") or "wicket" in spec:
        from yardwork import collision as yard_proxy

        tris = points[h.array(collision["indices"]).reshape(-1, 3)]
        expected=yard_proxy(spec)[:,:,[0,2,1]]*[1,1,-1]
        assert len(tris)==len(expected)
        for corner in expected.reshape(-1,3):
            assert np.linalg.norm(points-corner,axis=1).min()<1e-5
    else:
        assert h.array(collision["indices"]).size == 36
    for x, y in np.load(out / (key + ".npy")):
        for z in [-1.56, 5.75]:
            assert np.linalg.norm(points - [x, z, -y], axis=1).min() < 1.0e-5


def cart_clearance(h, s, prim):
    # Непрерывная полоса по оси drives. Кроме игровой коллизии проверяем
    # выступы подпятников и подкосов на видимых треугольниках.
    a,b=s["axes"][:2]
    dx,dy=np.subtract(b,a)
    normal=np.array([dy,-dx])/np.hypot(dx,dy)
    half=s["drive"]["width"]/2
    for part in prim:
        xyz=h.array(part["attributes"]["POSITION"])[:,[0,2,1]]*[1.,-1.,1.]
        tri=xyz[h.array(part["indices"]).reshape(-1,3)]
        tri=tri[(tri[:,:,2].max(1)>.05)&(tri[:,:,2].min(1)<2.13)]
        if len(tri):
            transverse=(tri[:,:,:2]-a)@normal
            gap=np.maximum(transverse.min(1),-transverse.max(1)).min()
            assert gap>=half,(s["asset"],"drive",gap)


def measured_front(h, s, prim):
    # Лицевая рамка. Сначала оба нижних, потом оба верхних угла каждого
    # проёма. Проверяем вершины GLB и после скругления камня и дерева.
    pos = np.concatenate([h.array(q["attributes"]["POSITION"]) for q in prim])
    front = pos[(pos[:, 2] > -0.21) & (pos[:, 2] < 0.13)][:, :2]
    targets = [
        (u, z)
        for _, x, w, lo, hi, _ in sum(s["lights"], []) + s["loft"]
        for z in (lo, hi)
        for u in (x - w / 2, x + w / 2)
    ]
    targets.extend([(sign * s["width"] * 0.5, s["eave"]) for sign in (-1, 1)])
    errors = [np.linalg.norm(front - point, axis=1).min() for point in targets]
    roof = np.concatenate(
        [
            h.array(q["attributes"]["POSITION"])
            for q in prim
            if h.data["materials"][q["material"]]["name"] == "MAT_Tile"
        ]
    )
    errors.append(abs(roof[:, 1].max() - s["ridge"]))
    print("Facades", len(errors), "points, maximum error mm", max(errors) * 1000)
    assert max(errors) < 0.001, errors


def clear_openings(h, spec, lod):
    """Проверяем треугольники кладки в просвете перед стеклом и полотном двери."""
    stones, panes = [], []
    for part in h.batches(f"SM_{spec['asset']}_LOD{lod}"):
        mat = h.data["materials"][part["material"]]["name"]
        if spec.get("trade") == "barn" and mat == "MAT_Glass":
            raise ValueError(f"{spec['asset']} LOD{lod}: стекло в сарае")
        if mat not in ("MAT_Rubble", "MAT_Lime_Rubble", "MAT_Limestone", "MAT_Ashlar", "MAT_Glass"):
            continue
        tri = h.array(part["attributes"]["POSITION"])[h.array(part["indices"]).reshape(-1, 3)]
        (panes if mat == "MAT_Glass" else stones).append(tri)
    if not stones:
        return []
    # На LOD1 матовое стекло заменено доской. Размер просвета берём
    # с тех же окон первого уровня. На LOD2 зашитые окна исчезают.
    if lod == 1 and not panes:
        for part in h.batches(f"SM_{spec['asset']}_LOD0"):
            if h.data["materials"][part["material"]]["name"] == "MAT_Glass":
                panes.append(
                    h.array(part["attributes"]["POSITION"])[h.array(part["indices"]).reshape(-1, 3)]
                )
    stone = np.concatenate(stones)
    low, high = stone.min(1), stone.max(1)
    faults = []

    def probe(name, face, normal, end=None):
        # Луч в каждой точке грани. Оставляем 2 мм на стыке.
        if end is None:
            end = face + normal * 0.36
        ids = np.all(
            (high >= np.minimum(face, end).min(0)) & (low <= np.maximum(face, end).max(0)), axis=1
        )
        if not ids.any():
            return
        tris = stone[ids]
        # Отсекаем по полупространствам призмы. Видит и плоскую грань,
        # пересекающую просвет без единой вершины внутри него.
        planes = [(normal, face[0]), (-normal, end[0])]
        for a, b, c in zip(face, np.roll(face, -1, 0), end):
            v = np.cross(c - a, b - a)
            planes.append((v / np.linalg.norm(v), a))
        for v, a in planes:
            tris = tris[((tris - a) @ v).max(1) > 0.002]
            if not len(tris):
                return
        for tri in tris:
            poly = tri
            for v, a in planes:
                dist = (poly - a) @ v - 0.002
                if max(dist) <= 0:
                    break
                if min(dist) >= 0:
                    continue
                clip = []
                for i, x in enumerate(poly):
                    if (dist[i - 1] > 0) != (dist[i] > 0):
                        clip.append(x + (poly[i - 1] - x) * dist[i] / (dist[i] - dist[i - 1]))
                    if dist[i] > 0:
                        clip.append(x)
                poly = np.array(clip)
            else:
                faults.append((name, poly.astype(float).mean(0).round(4).tolist()))
                return

    for pane in panes:
        for tri in pane:
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            if np.linalg.norm(n) > 1e-8:
                probe("glass", tri, n / np.linalg.norm(n))
    for house in spec.get("houses", [spec]):
        shift = house.get("centre", 0)
        rise = house.get("rise", 0)
        a, b = np.array(house["entry"]) + shift
        z = min(0.156, house.get("step", 0.076) + 0.088) + rise

        def front(name, left, right, bottom, top, depth):
            face = np.array(
                [[left, bottom, 0.0], [right, bottom, 0.0], [right, top, 0.0], [left, top, 0.0]]
            )
            n = np.array([0.0, 0.0, 1.0])
            probe(name, face, n)
            # У мастерских плоскость полотна сдвинута вместе с откосом
            # по косине участка. Уличный вынос остаётся прямым.
            back = face.copy()
            back[:, 2] = -depth
            if spec.get("kind") == "special" and "corners" in house:
                q = np.array(house["corners"])
                fraction = 0.5 + (face[:, 0] - shift) / house["width"]
                far = q[3] + fraction[:, None] * (q[2] - q[3])
                back[:, 0] += depth * (far[:, 0] - face[:, 0] + shift) / far[:, 1]
            probe(name, back, n, face)

        # Деревянный притвор шириной 25 мм входит в проём. В каменном
        # портале проверяем заодно его лицевую кромку вне фаски в 4 мм.
        stop = 0.004 if house.get("base") == "stone" and house.get("kind") == "special" else 0.025
        front("door", a + stop, b - stop, z, 2.0 + rise, 0.11)
        if house.get("layout") == "bays":
            from bays import dims

            for x, width, kind, _ in house.get("lower", []):
                _, _, lo, hi = dims(house, False, kind)
                front(
                    kind,
                    x + shift - width / 2 + 0.067,
                    x + shift + width / 2 - 0.067,
                    lo + rise + 0.08,
                    hi + rise - 0.073,
                    0.15,
                )
    return faults


def edged_model(folder, row):
    # Ранние листы держали рядом с Blender сырой экспорт. После kanten
    # геометрия может измениться именно на стыках дерева и обмазки.
    key = row["asset"]
    name = f"SM_{key}_LOD0"
    report = json.loads((folder / f"{key}-report.json").read_text())
    _, expected = report["edges"]["models"][name]["triangles"]
    city = Path(os.environ.get(
        "VORSCHAU_CITY", Path.home() / ".cache/hohenlohe1380/vorschau/current/game/assets/city"
    ))
    for path in (folder / f"{key}.glb", city / (row["id"] + ".glb")):
        if not path.is_file():
            continue
        model = Model(path)
        count = sum(model.array(part["indices"]).size // 3 for part in model.batches(name))
        if count == expected:
            return model
    raise ValueError(f"{key}: нет GLB после kanten ({expected} треугольников), проверь VORSCHAU_CITY")


if sys.argv[1] in ("--sheds", "--corners", "--openings"):
    folder = Path(__file__).parent
    issues = []
    tested = 0
    # Первые три пробы B уже в городе, но выбираются сборщиком отдельно.
    also = {"Cooper", "Broom", "Laundry", *sys.argv[2:]}
    for row in json.loads((folder / "plots.json").read_text()):
        if sys.argv[1] == "--sheds" and row["status"] != "accepted" and row["asset"] not in also:
            continue
        key = row["asset"]
        tested += 1
        spec = json.loads((folder / (key + ".json")).read_text())
        model = edged_model(folder, row)
        for lod in range(3):
            if sys.argv[1] == "--openings":
                faults = clear_openings(model, spec, lod)
                if faults:
                    print(key, lod, "stone in opening, glTF xyz", faults)
                    issues.append((key, lod))
                continue
            if sys.argv[1] == "--corners":
                faults = inspect_corners(model, spec, lod)
                if faults:
                    print(key, lod, "edge: gap mm, height m, local xy", faults)
                    issues.append((key,lod))
                continue
            count, faults = inspect(model, spec, lod)
            if count:
                print(key, lod, count, "max mm/xyz", max(faults, default="OK"))
            if faults:
                issues.append((key, lod))
    print("Inspected", tested, "assets x 3 LOD, faults", issues)
    sys.exit(bool(issues))


out = Path(sys.argv[1])
for key in sys.argv[2:]:
    spec = json.loads((out / (key + ".json")).read_text())
    for directory in [out, out / "game"]:
        h = Model(directory / (key + ".glb"))
        assert "COL_" + key in h.nodes
        if key == "Cooper":
            stairs(h, spec)
        if (out / "game/row.json").exists():
            lane(h, spec)
        for lod in range(3):
            if directory == out / "game":
                leaks = inspect_corners(h, spec, lod)
                assert not leaks, (key, lod, leaks)
            blocked = clear_openings(h, spec, lod)
            assert not blocked, (key, lod, "stone in opening", blocked)
            _, faults = inspect(h, spec, lod)
            assert not faults, (key, lod, faults)
            prim = h.data["meshes"][h.nodes[f"SM_{key}_LOD{lod}"]["mesh"]]["primitives"]
            if key == "Carpenter":
                cart_clearance(h,spec,prim)
            if spec.get("layout") == "burg" and lod == 0:
                measured_front(h, spec, prim)
            size = 0
            for part in prim:
                tri = h.array(part["indices"]).reshape(-1, 3)
                size += len(tri)
                pos, n, t, uv, pc, wear = [
                    h.array(part["attributes"][k]).astype(float)
                    for k in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0", "TEXCOORD_1", "COLOR_0")
                ]
                assert all(np.isfinite(arr).all() for arr in [pos, n, t, uv, pc, wear])
                assert np.allclose(np.linalg.norm(t[:, :3], axis=1), 1, atol=0.002), (
                    lod,
                    h.data["materials"][part["material"]]["name"],
                    np.sum(np.linalg.norm(t[:, :3], axis=1) < 0.98),
                )
                material = h.data["materials"][part["material"]]["name"]
                if key == "Laundry" and lod < 2:
                    if material == "MAT_Glass":
                        # Три окна по одному четырёхугольнику, без оборотного стекла.
                        assert len(tri) == 6
                        lower = tri[pos[tri, 1].max(axis=1) < 2.4]
                        assert len(lower) == 2
                        assert len(np.unique(pos[lower].reshape(-1, 3), axis=0)) == 4
                        assert len(np.unique(uv[lower].reshape(-1, 2), axis=0)) == 4
                    if material == "MAT_Lime":
                        wet = pos[wear[:, 2] > 0.2]
                        dist = abs(wet[:, 0, None] - np.array([-2.845, -1.455, 4.3128]))
                        assert (dist.min(axis=1) < 0.22).all() and (dist.min(axis=0) < 0.05).all()
                        assert (wet[:, 2] > -0.035).all()
                if directory == out:
                    if material == "MAT_Lime_Rubble":
                        assert (
                            np.allclose(pc[:, 0], 1)
                            and pc[:, 1].min() >= -1.981
                            and pc[:, 1].max() <= -0.999
                        )
                    else:
                        assert (pc[tri] == pc[tri[:, 0:1]]).all()
                    if key in ("BurgAcht", "Draper", "Serge", "Weaver") and material == "MAT_Sign":
                        x, y = (uv * 2048).T
                        # Вторая пара выцветших красок сдвинута на 1/4 атласа.
                        if key == "Weaver":
                            x = x - 512
                        blue = (48 <= x) & (x <= 176)
                        red = (304 <= x) & (x <= 432)
                        assert np.all(blue | red) and np.any(blue) and np.any(red)
                        assert np.all((16 <= y) & (y <= 144))
                        assert np.all(blue[tri] == blue[tri[:, :1]])
                        continue
                    if key in ("Vintner", "Brewer","Midwife") and material == "MAT_Foliage":
                        # Карточки целиком в ячейках 4×4, без захвата чужого силуэта.
                        cells = np.floor(uv * 4).astype(int)
                        assert np.all(cells[tri] == cells[tri[:, :1]])
                        # Для второго листа лозы U сдвинут на один полный повтор атласа.
                        allowed = {(0, 2), (5, 2)} if key == "Vintner" else {(0, 0), (1, 0), (2, 1)}
                        assert set(map(tuple, np.unique(cells, axis=0))) <= allowed
                        local = (uv * 4) % 1
                        assert np.allclose(local, np.where(local < 0.5, 0.02, 0.98), atol=0.00001)
                        continue
                    x, y = tri, np.roll(tri, 1, 1)
                    # D37 проецирует весь пояс поля на одну плоскость. Длина его скоса больше UV.
                    err = abs(
                        np.linalg.norm(pos[x] - pos[y], axis=2) - np.linalg.norm(uv[x] - uv[y], axis=2)
                    )
                    assert err.max() < (
                        0.0181 if h.data["materials"][part["material"]]["name"] == "MAT_Lime" else 0.00003
                    ), (key, lod, err.max())
            special = spec.get("kind") == "special"
            limits = [60000,12000,1200] if special else [
                15000 if key == "Cooper" or directory != out else 10000, 3000, 450]
            assert size <= limits[lod], (key,lod,size)
            assert len(prim) <= ([12,8,4] if special else [8,5,3])[lod], (key,lod,len(prim))
            print(key, lod, size, len(prim))
