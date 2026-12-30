"""D24. Полный веер горизонтальных лучей на срезах готового GLB."""

import numpy as np


def apertures(lines, eye):
    # Изнутри берём грани, обращённые к уличной камере. Обратная
    # сторона полого профиля в Godot отсекается и дыру не закрывает.
    a, b = (lines - eye).transpose(1, 0, 2)
    facing = a[:, 0] * b[:, 1] > a[:, 1] * b[:, 0]
    start = np.arctan2(a[facing, 1], a[facing, 0])
    stop = np.arctan2(b[facing, 1], b[facing, 0])
    if not len(start):
        return [(0.0, 2 * np.pi)]
    # Каждый отрезок перекрывает непрерывный интервал направлений.
    # Разворачиваем шов -π и берём дополнение к объединению интервалов.
    order = start.argsort()
    start, stop = start[order], stop[order]
    stop += (stop < start) * (2 * np.pi)
    ends = np.maximum.accumulate(np.r_[stop.max() - 2 * np.pi, stop])
    ends = ends[:-1]
    return zip(ends[start > ends], start[start > ends])


def sections(tri, heights):
    z = tri[:, :, 2]
    low, high = z.min(1), z.max(1)
    for h in heights:
        v = tri[(low <= h) & (high > h)]
        # Начало и конец сечения определяем по направлению ребра.
        w = v[:, [1, 2, 0]]
        above = v[:, :, 2] > h
        cross = above != above[:, [1, 2, 0]]
        ab = []
        for mask in (cross & above, cross & ~above):
            a, b = v[mask], w[mask]
            t = (h - a[:, 2]) / (b[:, 2] - a[:, 2])
            ab.append(a[:, :2] + t[:, None] * (b[:, :2] - a[:, :2]))
        yield h, np.stack(ab, axis=1)


def shells(s, h):
    r, d = s["width"] * 0.5, s["depth"]
    q = np.array(s.get("corners", [[-r, 0], [r, 0], [r, d], [-r, d]]), float)
    q[:, 0] += s.get("centre", 0.0)
    cuts = None
    if "common_arch" in s:
        arch = s["common_arch"]
        if h < arch["head"]:
            cuts = np.array(arch["cuts"])
    elif "passage" in s and h < 2.89:
        x = np.array(s["passage"])
        cuts = np.stack([q[[0, 3]], q[[1, 2]]], axis=1)
        for i, (l, b) in enumerate(cuts.copy()):
            cuts[i] = l + ((x[i] - l[0]) / (b[0] - l[0]))[:, None] * (b - l)
    if cuts is None:
        yield q
    else:
        for wing in [
            np.array([q[0], cuts[0, 0], cuts[1, 0], q[3]]),
            np.array([cuts[0, 1], q[1], q[2], cuts[1, 1]]),
        ]:
            if np.linalg.norm(wing[1] - wing[0]) < 0.30:
                continue
            if s["asset"] == "Smithy" and h < 2.16 and wing[0, 0] < -1.06:
                # Пеший выход кузницы рядом с воротами.
                for k, x in enumerate((-1.06, 0.02)):
                    q0 = wing.copy()
                    q0[1 - k] = [x, 0.0]
                    q0[2 + k] = q[3] + (q[2] - q[3]) * (x / s["width"] + 0.5)
                    yield q0
            else:
                yield wing


def inspect_corners(model, spec, lod):
    key = spec["asset"]
    body = model.data["meshes"][model.nodes[f"SM_{key}_LOD{lod}"]["mesh"]]
    triangles = []
    for part in body["primitives"]:
        material = model.data["materials"][part["material"]]["name"]
        if material in ("MAT_Foliage", "MAT_Sign"):
            continue
        xyz = model.array(part["attributes"]["POSITION"])[:, [0, 2, 1]] * [1.0, -1.0, 1.0]
        triangles.append(xyz[model.array(part["indices"]).reshape(-1, 3)])
    tri = np.concatenate(triangles)
    faults = {}
    for house in spec.get("houses", [spec]):
        heights = np.arange(0.413, house["eave"] - 0.04, 0.157)
        for h, lines in sections(tri, heights):
            for q in shells(house, h):
                centre = q.mean(0)
                # Четыре точки внутри метровой полосы у углов и одна в середине.
                eyes = [centre]
                for i, corner in enumerate(q):
                    v = q[[(i - 1) % 4, (i + 1) % 4]] - corner
                    # Остаёмся в метре от боковой стены, за плоскостью
                    # дна ниши открытой створки (1,234 м) и жалюзи (0,968 м).
                    reach = np.array([1.54, 0.83] if i in (0, 2) else [0.83, 1.54])
                    eyes.append(
                        corner + (v * np.minimum(0.39, reach / np.linalg.norm(v, axis=1))[:, None]).sum(0)
                    )
                for eye in eyes:
                    for low, high in apertures(lines, eye):
                        angle = (low + high) / 2
                        ray = np.array([np.cos(angle), np.sin(angle)])
                        tangent = np.array([-ray[1], ray[0]])
                        side = (q - eye) @ tangent
                        edge = np.where((side <= 0) & (np.roll(side, -1) > 0))[0][0]
                        j = (edge + 1) % 4
                        hit = q[edge] + (q[j] - q[edge]) * (-side[edge] / (side[j] - side[edge]))
                        mm = 1000 * (high - low) * np.linalg.norm(hit - eye)
                        if mm > 1:
                            tag = (house["asset"], int(edge))
                            value = (round(float(mm), 2), round(float(h), 3), hit.round(3).tolist())
                            faults[tag] = max(faults.get(tag, value), value)
    return faults
