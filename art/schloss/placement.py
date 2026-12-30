"""Снять со сцены пробные строки для сборки. Печать в stdout, без изменения общей карты."""
import json
from pathlib import Path
import struct
import sys

import numpy as np

sys.dont_write_bytecode = True
import scheme as s


HOME = Path(__file__).resolve().parent
SOURCE = "art/schloss/Castle.blend"


def centres(db, name):
    """На нижнем поясе прямой секции начало и конец лежат на осях торцов."""
    a, b, c, d = db[name]["v"][:4, :2]
    return s.city([(a+d)/2, (b+c)/2])


def wall(db, i):
    pairs = [centres(db, f"enceinte_{i}_{k}") for k in range(len(s.OUTER[i])-1)]
    points = np.vstack((pairs[0][0], *[p[1] for p in pairs]))
    assert np.allclose(points, s.city(s.OUTER[i]), atol=.00002, rtol=0)
    return s.city(s.OUTER[i])


def v(point):
    return [round(float(x), 6) for x in point]


def row(key, asset, kind, **kw):
    return dict(id=key, asset=asset, source=SOURCE, kind=kind, status="trial", scene="03_Game", **kw)


def threshold(p, outward, level):
    return dict(origin=v([*p, level]), street=v(p+4*outward))


def gate(db, key, asset, name, centre, outward, depth, replaces):
    floor = db[name+"_head"]["v"][:, 2].min()-4.4+s.LEVEL
    return row(key, asset, "gate", plot=v(centre), replaces=replaces,
               **threshold(centre+outward*depth/2, outward, floor))


def specifications(parts):
    data={p.name:{"v":p.vertices} for p in parts}
    return list(rows(data))


def axes(row):
    """Начало и базис поперёк/в глубь в локальной системе обмерной сцены."""
    x,z,h=row.get("origin",[0,0,0])
    if row["kind"]=="bridge":
        d=s.unit(np.subtract(row["end"][:2],[x,z]))
    else:
        d=s.unit(np.subtract([x,z],row.get("street",[0,1])))
    forward=d@s.BASIS.T
    return np.r_[s.local((x,z)),h-s.LEVEL],np.array([forward[::-1]*[1,-1],forward])


def rows(db):
    front = -s.DY
    # Общий порог у ворот. Внутреннюю точку берём внутри жилого крыла, не в пустом дворе.
    entrance = threshold(s.ORIGIN, front, s.LEVEL)
    wings = ["SM_schloss_"+str(k) for k in range(1, 6)]+["SM_schlosskapelle_1"]
    yield row("schloss", "Schloss", "complex", plot=v(s.city((15, 5.8))),
              replaces=wings, **entrance)
    yield row("schloss_inner", "SchlossInner", "gate", plot=v(s.city((0, 5.8))),
              replaces=["SM_schloss_Turm"],shared_threshold="schloss", **entrance)
    centre = s.city(s.BERG)
    yield row("schloss_keep", "SchlossKeep", "tower", plot=v(centre), replaces=[],
              **threshold(centre+front*s.RADIUS, front, s.LEVEL+s.court((s.BERG[0],s.BERG[1]-s.RADIUS))))

    axis = s.city(s.GATE[1])-s.city(s.GATE[0])
    axis /= np.linalg.norm(axis)
    outer = gate(db, "schlosstor", "Schlosstor", "schlosstor", s.city(s.GATE.mean(0)),
                 -s.CITY_IN@s.BASIS, 9.06110, ["SM_schlosstor"])
    outer["anchors"] = ["ANCHOR_place__order_gate"]
    yield outer
    yield gate(db, "schloss_east", "SchlossEast", "east_gate", s.city(s.EAST_AT),
               -s.EAST_OUT@s.BASIS, 6, [])

    yield row("schloss_footbridge","SchlossFootbridge","bridge",replaces=[],
              origin=v([*s.city(s.EAST_AT+3*s.EAST_OUT),s.LEVEL+s.EAST_Z]),
              end=v([*s.city(s.EAST_AT+22*s.EAST_OUT),s.LEVEL+s.FOOT_END]))
    yield row("burgbruecke","Burgbruecke","bridge",
              origin=v([*s.city((0,-17.6)),s.LEVEL]), end=v([*s.ORIGIN,s.LEVEL]),
              replaces=["SM_Burgbruecke"])

    for i, poly in enumerate(s.BARNS, 1):
        a, b, d, e = s.city(poly)
        if np.linalg.norm(b-a) > np.linalg.norm(e-a):
            a, b, d, e = b, d, e, a
        centre = s.city(poly.mean(0))
        mid = min(((a+e)/2, (b+d)/2), key=lambda p: np.linalg.norm(p-s.ORIGIN))
        # Нормаль к длинной стороне, даже если исходный четырёхугольник слегка перекошен.
        normal = ((e-a)/np.linalg.norm(e-a))[::-1]*(-1, 1)
        if normal@(mid-centre) < 0:
            normal *= -1
        floor = db[f"barn_{i-1}"]["v"][:, 2].min()+2+s.LEVEL
        yield row(f"schloss_barn_{i}", f"SchlossBarn{i}", "complex", plot=v(centre),
                  replaces=[f"SM_wirtschaft-{i}"], **threshold(mid, normal, floor))

    for i, key in enumerate(("North", "South", "City", "Walk")):
        path = wall(db, i)
        lengths = np.linalg.norm(np.diff(path,axis=0), axis=1)
        cuts = [v(s.unit(t)@s.BASIS) for t in s.SEAMS[i][[0,-1]]]
        yield row("schloss_wall_"+key.lower(), "SchlossWall"+key, "wall",
                  path=[v(p) for p in path], cuts=cuts,
                  length_m=round(float(lengths.sum()), 5), width=1.20,
                  walk_height=5.23 if i==3 else None)
    ring=[v(p) for p in s.city(s.land_ring())]
    yield row("schloss_court","SchlossCourt","terrain",outline=ring+[ring[0]],
              probes=[v(s.city(p)) for p in ((0,-28),(0,15),(10,32),(-8,37))],
              sills=[v([*s.ORIGIN,s.LEVEL])])


def rectangle(centre, front, half):
    a, b = front
    corners = np.array([[-1,-1], [1,-1], [1,1], [-1,1]])
    return centre+(corners*half) @ np.array([[b,-a], [a,b]])


def deviation(a, b):
    """Максимум расстояний от вершин одного выпуклого пятна до другого."""
    origin = b.mean(0)
    edges = b[[1,3]]-b[0]
    half = np.linalg.norm(edges, axis=1)/2
    axes = edges/(2*half[:,None])
    return np.linalg.norm(np.maximum(0, abs((a-origin)@axes.T)-half), axis=1).max()


def fit(data, nodes, name, candidate):
    node = nodes[name]
    x, _, z = node["translation"]
    _, s, _, c = node["rotation"]
    prim = data["meshes"][node["mesh"]]["primitives"][0]
    box = data["accessors"][prim["attributes"]["POSITION"]]
    half = np.subtract(box["max"], box["min"])[[0,2]]/2
    original = rectangle(np.array([x,z]), (2*s*c, 1-2*s*s), half)
    dist = max(deviation(original, candidate), deviation(candidate, original))
    print(f"{name}: расхождение пятен {dist:.4f} м.", file=sys.stderr)


def check(items, db):
    assert len({r["id"] for r in items}) == len(items)
    boxes = [name for r in items for name in r.get("replaces", [])]
    assert len(set(boxes)) == len(boxes)
    assert all(r["status"] == "trial" for r in items)
    with (HOME.parents[1]/"game/assets/stadt.glb").open("rb") as f:
        assert f.read(4) == b"glTF"
        f.seek(12)
        length, tag = struct.unpack("<I4s", f.read(8))
        assert tag == b"JSON"
        data = json.loads(f.read(length))
        nodes = {node["name"]:node for node in data["nodes"] if "mesh" in node}
    missing = (set(boxes) | {"SM_Schlossmauer", "SM_Schlossmauer_Stadt"}) - nodes.keys()
    assert not missing, sorted(missing)
    assert np.allclose(items[0]["origin"], items[1]["origin"])
    for r in items:
        if "street" in r:
            assert abs(np.linalg.norm(np.subtract(r["street"], r["origin"][:2]))-4) < .00001
    print(f"Строк {len(items)}, подтверждено имён замен {len(boxes)}, "
          "обе ленты замковой стены найдены.", file=sys.stderr)
    fit(data, nodes, "SM_schloss_Turm", s.city(s.TOWER))
    left = db["schlosstor_side_0"]["v"][:4,:2]
    right = db["schlosstor_side_1"]["v"][:4,:2]
    fit(data, nodes, "SM_schlosstor", s.city([left[0],right[1],right[2],left[3]]))


if __name__ == "__main__":
    from cuts import load
    db = load(sys.argv[1])
    items = list(rows(db))
    check(items, db)
    print('{"items": [')
    print(",\n".join("  "+json.dumps(r, allow_nan=False) for r in items))
    print("]}")
