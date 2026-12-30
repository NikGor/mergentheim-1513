"""Проверка навесов непосредственно на треугольниках GLB, оси glTF."""

import numpy as np
import shapely as sh


def inspect(model, spec, lod):
    key = spec["asset"]
    wood, planes = [], []
    # Две наружные плоскости настила. Дощатые крыши клетей проверяются
    # по тому же правилу. У основной кровли вдоль всей стены иной масштаб.
    boards = spec.get("gallery") or spec.get("yard_work") == "privy"
    for part in model.data["meshes"][model.nodes[f"SM_{key}_LOD{lod}"]["mesh"]]["primitives"]:
        material = model.data["materials"][part["material"]]["name"]
        xyz = model.array(part["attributes"]["POSITION"]).astype(float)
        if material in ("MAT_Oak_Old", "MAT_Oak_Fresh", "MAT_Board"):
            if not (boards and material == "MAT_Board"):
                wood.append((xyz, part))
        if material != "MAT_Tile" and not (material == "MAT_Board" and boards):
            continue
        triangles = xyz[model.array(part["indices"]).reshape(-1, 3)]
        n = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        area2 = np.linalg.norm(n, axis=1)
        n /= np.maximum(area2[:, None], 1e-12)
        chosen = (
            (area2 > 0.20) & (n[:, 1] < -0.805) & (n[:, 1] > -0.996) & (triangles[:, :, 1].min(1) > 0.8)
        )
        chosen &= np.ptp(triangles[:, :, 1], axis=1) > 0.25
        chosen &= triangles[:, :, 1].max(1) < spec.get("eave", 9) + 0.09
        planes.extend(triangles[chosen])
    if not planes or not wood:
        return 0, []
    # Piece сохраняет фазу отдельной заготовки. Целиком лежащие выше
    # навеса стропила основной крыши не входят в его каркас.
    beams = []
    wall = sh.Polygon(spec["corners"]).buffer(0.106) if "corners" in spec else None
    for xyz, part in wood:
        piece = model.array(part["attributes"]["TEXCOORD_1"])
        _, index = np.unique(piece, axis=0, return_inverse=True)
        index = index.reshape(-1)
        low = np.full(index.max() + 1, np.inf)
        np.minimum.at(low, index, xyz[:, 1])
        high = np.full(len(low), -np.inf)
        np.maximum.at(high, index, xyz[:, 1])
        # Стойки и обвязка стены не являются стропилами. У любой
        # заготовки, выходящей наружу, проверяем и концы в гнезде.
        active = np.ones(len(low), bool)
        if wall is not None:
            active[:] = False
            active[index[~sh.contains_xy(wall, xyz[:, 0], -xyz[:, 2])]] = True
        # Стропила большой крыши поднимаются выше карниза целого дома.
        active &= high <= spec.get("eave", 9) + 1.2
        beams.append(np.column_stack([xyz, low[index]])[active[index]])
    vertices = np.unique(np.concatenate(beams), axis=0)
    wood, bottom = vertices[:, :3], vertices[:, 3]
    faults = []
    for tri in planes:
        u, v = tri[1:] - tri[0]
        inv = np.linalg.inv(np.array([u[[0, 2]], v[[0, 2]]]))
        offset = wood - tri[0]
        uv = offset[:, [0, 2]] @ inv
        inside = (uv.min(1) >= -1e-5) & (uv.sum(1) <= 1.00001)
        distance = offset[:, 1] - uv @ [u[1], v[1]]
        # Отдельный этаж над врезкой навеса к навесу не относится.
        inside &= bottom <= tri[:, 1].max() + 0.02
        ids = np.where(inside & (distance > 0.0001))[0]
        if len(ids):
            i = ids[np.argmax(distance[ids])]
            faults.append((round(float(distance[i]) * 1000, 1), wood[i].round(3).tolist()))
    return len(planes), faults
