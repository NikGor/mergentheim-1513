"""Приёмка фахверка по игровому GLB. Оси glTF, метры, Y вверх, улица +Z."""

import argparse
import csv
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np
import shapely as sh
if __name__ == "__main__":
    sys.dont_write_bytecode = True
import wandprofil

# Контракт экспорта проекта. Материалы и узлы читаются из активной сцены.
TYPES = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
SIDES = ("+Z", "+X", "-Z", "-X")
WOOD, FILL, OTHER = 1, 2, 0


def load(path, lod):
    b = path.read_bytes()
    magic, version, size, n, kind = struct.unpack_from("<4s4I", b)
    if (magic, version, size, kind) != (b"glTF", 2, len(b), 0x4E4F534A) or b[24 + n : 28 + n] != b"BIN\0":
        raise ValueError("ожидается GLB 2 с буфером BIN")
    doc = json.loads(b[20 : 20 + n])

    def acc(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        if "sparse" in a or v["buffer"] or "EXT_meshopt_compression" in v.get("extensions", {}):
            raise ValueError("нужен несжатый GLB проекта")
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        t = np.dtype(TYPES[a["componentType"]])
        x = np.ndarray((a["count"], k), t, b, 28 + n + o, (v.get("byteStride", k * t.itemsize), t.itemsize))
        if a.get("normalized"):
            return np.maximum(-1, x.astype(float) / np.iinfo(t).max)
        return x

    def visit(i, parent, level):
        node = doc["nodes"][i]
        mesh = doc["meshes"][node["mesh"]] if "mesh" in node else {}
        name = node.get("name", "") + " " + mesh.get("name", "")
        if re.search(r"(?:^| )COL[_ ]", name, re.IGNORECASE):
            return
        tag = re.search(r"_LOD(\d+)", name, re.IGNORECASE)
        if tag:
            level = int(tag[1])
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        m = np.eye(4)
        m[:3, :3] = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        ) * node.get("scale", 1)
        m[:3, 3] = node.get("translation", 0)
        if "matrix" in node:
            m = np.array(node["matrix"]).reshape(4, 4).T
        m = parent @ m
        if level == lod:
            for p in mesh.get("primitives", []):
                if p.get("mode", 4) != 4:
                    raise ValueError("нужны треугольники")
                a = p["attributes"]
                v = acc(a["POSITION"]) @ m[:3, :3].T + m[:3, 3]
                f = (acc(p["indices"]) if "indices" in p else np.arange(len(v))).reshape(-1, 3)
                if np.linalg.det(m[:3, :3]) < 0:
                    f = f[:, ::-1]
                mat = doc["materials"][p["material"]]["name"].lower() if "material" in p else "?"
                what = OTHER
                if "oak" in mat and "board" not in mat:
                    what = WOOD
                if re.search("lime|clay|loam|plaster", mat) and not re.search("stone|rubble|fired", mat):
                    what = FILL
                uv = acc(a["TEXCOORD_0"])[f] if what == FILL and "TEXCOORD_0" in a else None
                pc = acc(a["TEXCOORD_1"])[f] if what == WOOD and "TEXCOORD_1" in a else None
                yield what, mat, v[f], uv, pc
        for c in node.get("children", []):
            yield from visit(c, m, level)

    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        yield from visit(i, np.eye(4), 0)


def rotate(t, s):
    if s % 4 == 0:
        return t
    if s % 4 == 2:
        return t * [-1, 1, -1]
    return t[..., [2, 1, 0]] * ([-1, 1, 1] if s % 4 == 1 else [1, 1, -1])


def groups(t, pc):
    """Связные лицевые грани, включая разрывы индексов на швах UV."""
    v = np.round(t * 10000)
    if pc is not None:
        v = np.concatenate([v, np.round(pc * 1000)], axis=2)
    _, inv = np.unique(v.reshape(-1, v.shape[2]), axis=0, return_inverse=True)
    g = inv.reshape(-1, 3)
    par = np.arange(g.max() + 1)
    while True:
        old = par.copy()
        np.minimum.at(par, g, par[g].min(1)[:, None])
        par = par[par]
        if (par == old).all():
            break
    ids = par[g[:, 0]]
    yield from np.split(np.argsort(ids), np.cumsum(np.unique(ids, return_counts=True)[1])[:-1])


def runs(start, stop):
    lengths = np.maximum(stop - start, 0)
    ids = np.repeat(np.arange(len(lengths)), lengths)
    return ids, np.arange(len(ids)) + (start + lengths - np.cumsum(lengths))[ids]


def strips(t, pitch):
    """Пересечь треугольники строками. Полуоткрытые интервалы исключают двойной счёт вершин."""
    a, b, c = np.take_along_axis(t, t[:, :, 1].argsort(1)[:, :, None], axis=1).transpose(1, 0, 2)
    i, row = runs(np.ceil(a[:, 1] / pitch).astype(int), np.ceil(c[:, 1] / pitch).astype(int))
    y = (row * pitch)[:, None]

    def at(u, v):
        return u + (v - u) * ((y - u[:, 1:2]) / (v[:, 1:2] - u[:, 1:2]))

    p = at(a[i], c[i])
    q = at(b[i], np.where(y < b[i, 1:2], a[i], c[i]))
    swap = p[:, 0] > q[:, 0]
    p[swap], q[swap] = q[swap], p[swap]
    return i, row, p, q


def flush(t, kind, cosine, report, coverage, profile, side, lod):
    """Ближайшая поверхность каждого луча, с учётом заслоняющих створок и свесов."""
    step = 0.025
    i, row, p, q = strips(t, step)
    j, col = runs(np.ceil(p[:, 0] / step).astype(int), np.ceil(q[:, 0] / step).astype(int))
    if not len(j):
        return None
    z = p[j, 2] + (q[j, 2] - p[j, 2]) * (col * step - p[j, 0]) / (q[j, 0] - p[j, 0])
    x0, y0 = col.min(), row[j].min()
    x, y = col - x0, row[j] - y0
    shape = (y.max() + 1, x.max() + 1)
    depth = np.full(shape, -np.inf)
    np.maximum.at(depth, (y, x), z)
    visible = z == depth[y, x]
    coverage[:] = np.bincount(i[j[visible]], minlength=len(t)) * step**2
    mat = np.zeros(shape, int)
    mat[y[visible], x[visible]] = np.where(cosine > 0.8, kind, OTHER)[i[j[visible]]]
    result = wandprofil.scan(depth, mat, profile)
    if result:
        i, j = result.pop("y"), result.pop("x")
        point = [(j + x0) * step, (i + y0) * step, depth[i, j]]
        result["side"] = side
        if lod == 2 and not result["reason"].startswith("проверь"):
            result["reason"] = ""
        if result["reason"] and side == "+Z":
            report(result["reason"], point, result["sample"], q75=result["q75"], q95=result["q95"], rise=result["rise"])
    return result


def light(t, kind, axis, report, depths, tilt):
    """Изнутри наружу, обе стороны граней. Ищем просветы, а не перепады глубины."""
    if not len(depths):
        return
    pitch = 0.01
    t = t.copy()
    t[:, :, 1] -= tilt * t[:, :, 2]
    i, row, p, q = strips(t if axis == 0 else t[:, :, [1, 0, 2]], pitch)
    # Объединить интервалы строки, сохраняя глубину обеих кромок зазора.
    order = np.lexsort((p[:, 0], row))
    row, p, q, i = (x[order] for x in (row, p, q, i))
    if not len(row):
        return
    key = row * (np.ptp(t) + 1) + q[:, 0]
    peak = np.maximum.accumulate(key)
    end = np.maximum.accumulate(np.where(peak == key, np.arange(len(key)), 0))[:-1]
    gap = p[1:, 0] - q[end, 0]
    # Отделяем наружный силуэт (торцы черепицы, концы реек) от прорези
    # в полотне. У прорези с обеих сторон есть хотя бы 10 см оболочки.
    edges = np.flatnonzero((row[1:] != row[:-1]) | (gap > 0.0005))
    spans = np.diff(np.r_[0, edges + 1, len(row)])
    starts = np.repeat(p[np.r_[0, edges + 1], 0], spans)
    stops = np.repeat(peak[np.r_[edges, len(row) - 1]], spans) - row * (np.ptp(t) + 1)
    internal = (q[end, 0] - starts[:-1] > 0.10) & (stops[1:] - p[1:, 0] > 0.10)
    good = (
        internal & (row[1:] == row[:-1]) & (gap > 0.0005) & (gap < 0.085) & (abs(p[1:, 2] - q[end, 2]) < 0.65)
    )
    hits = {}
    candidates = np.flatnonzero(good)
    depth = (q[end[candidates], 2] + p[candidates + 1, 2]) / 2
    near = np.searchsorted(depths, depth)
    dist = np.minimum(abs(depth - depths[near - 1]), abs(depth - depths[np.minimum(near, len(depths) - 1)]))
    for k in candidates[dist < 0.45]:
        left, right = end[k], k + 1
        pt = (q[left] + p[right]) / 2
        if axis:
            pt = pt[[1, 0, 2]]
        if pt[1] < 0.2:
            continue
        hits.setdefault(row[k], []).append((pt, gap[k], kind[i[left]], kind[i[right]]))
    # Собрать связные полосы, включая наклонные у ската. Точку взять на реальном луче.
    active = []
    previous = []
    for r in sorted(hits):
        current = []
        for h in hits[r]:
            match = next(
                (
                    line
                    for line in previous
                    if line[-1][0] == r - 1 and abs(line[-1][1][axis] - h[0][axis]) < 0.025
                ),
                None,
            )
            if match is None:
                match = []
                active.append(match)
            match.append((r, *h))
            current.append(match)
        previous = current
    for line in active:
        if len(line) < 12:
            continue
        _, point, width, lhs, rhs = line[len(line) // 2]
        point[1] += tilt * point[2]
        if lhs == rhs == OTHER and len(line) < 40:
            continue
        report(
            "свет" if FILL in (lhs, rhs) or len(line) >= 40 else "проверить край",
            point,
            round(width * 1000, 1),
            pair=f"{lhs}/{rhs}",
            length=round(len(line) * pitch, 2),
            tilt=tilt,
        )


def joints(faces, lime, report):
    if not lime or not faces:
        return 0
    tree = sh.STRtree([g for g, z in faces])
    plaster = np.concatenate([q for _, q, _ in lime])
    bounds = sh.STRtree(sh.polygons(plaster[:, :, :2]))
    heights = plaster[:, :, 2].mean(1)
    count = 0
    for g, z in faces:
        if g.geom_type != "Polygon":
            continue
        r = g.minimum_rotated_rectangle
        a, b, c = np.array(r.exterior.coords)[:3]
        long, short = sorted((b - a, c - b), key=np.linalg.norm, reverse=True)
        length, width = np.linalg.norm(long), np.linalg.norm(short)
        d = long / length
        # Ригели измеряем у опор, длинные скаты и стойки не считаем раскосами.
        if not (0.30 < length < 4.5 and 0.05 < width < 0.32 and abs(d[1]) < 0.98 and g.area > 0.50 * r.area):
            continue
        rail = abs(d[1]) < 0.2
        across = np.array([-d[1], d[0]])
        center = (a + c) * 0.5
        sides = [
            center + fraction * long + sign * across * (width / 2 + 0.03)
            for fraction in (-0.26, 0, 0.26)
            for sign in (-1, 1)
        ]
        matches, neighbors = bounds.query(sh.points(sides), predicate="intersects")
        # Даже приложенная поверх стены доска толщиной в брус должна попасть в проверку.
        touch = matches[abs(heights[neighbors] - z) < 0.26]
        if not len(touch) or (rail and len(set(touch % 2)) < 2):
            continue
        pts = np.array(g.exterior.coords)[:-1]
        for direction in (d, -d):
            side = pts @ across

            def tip(edge, pts=pts, side=side, direction=direction):
                band = pts[abs(side - edge) < 0.009]
                return band[np.argmax(band @ direction)]

            p, q = tip(side.min()), tip(side.max())
            if abs((p - q) @ d) > width * 4:
                continue
            mid = (p + q) * 0.5
            aids = tree.query(sh.Point(mid), predicate="dwithin", distance=width + 0.05)
            near = [faces[j][0] for j in aids if faces[j][0] is not g and abs(faces[j][1] - z) < 0.08]
            if not near:
                continue
            # Торец должен прилегать по всей ширине. Расстояние до границы
            # даёт меру как выступания внутрь соседа, так и пустого клина.
            samples = sh.points([p, mid, q])
            distances = np.array(
                [sh.distance(h.boundary, samples) * np.where(sh.contains(h, samples), -1, 1) for h in near]
            )
            delta = distances[np.abs(distances).argmin(axis=0), np.arange(3)]
            if min(abs(delta)) > 0.08:
                continue
            count += 1
            worst = np.argmax(abs(delta))
            if abs(delta[worst]) > 0.015:
                square = abs((p - q) @ d) < 0.010
                label = "прямой" if square and not rail else ("ригель" if rail else "торец")
                if label != "прямой" and not (min(delta) < -0.008 and max(delta) > 0.008):
                    label = "проверить " + label
                report(
                    label,
                    [*(p, mid, q)[worst], z],
                    round(delta[worst] * 1000, 1),
                    profile=np.rint(delta * 1000).astype(int).tolist(),
                )
    return count


def bearings(wood, lime, solids, tags, report):
    """Свободные концы. Опору ищем и при полном отсутствии соседних брусьев.

    По двум длинным кромкам восстанавливаем косой запил. Контакт нужен
    с другой деталью остова или кладкой, заборку и стекло не учитываем.
    """
    if not lime or not wood:
        return 0
    plaster = np.concatenate([t for _, t, _ in lime])
    bounds = sh.STRtree(sh.polygons(plaster[:, :, :2]))
    heights = plaster[:, :, 2].mean(1)
    # Отдельный откос и внутренняя пласть также могут нести торец.
    # Piece.y хранит фазу детали и целый признак поперечного спила.
    tree = sh.STRtree(sh.polygons(solids[:, :, :2]))
    count = 0
    for g, plane, phase in wood:
        z = plane[2]
        rect = g.minimum_rotated_rectangle
        if rect.geom_type != "Polygon":
            continue
        a, b, c = np.array(rect.exterior.coords)[:3]
        long, short = sorted((b - a, c - b), key=np.linalg.norm, reverse=True)
        length, width = np.linalg.norm(long), np.linalg.norm(short)
        if not (.061 <= width <= .34 and length > max(.20, 1.65 * width) and g.area > .45 * rect.area):
            continue
        d = long / length
        across = np.array([-d[1], d[0]])
        center = (a + c) * .5
        sides = [center + fraction * long + sign * across * (width / 2 + .024)
                 for fraction in (-.30, -.15, 0, .15, .30) for sign in (-1, 1)]
        matches, neighbors = bounds.query(sh.points(sides), predicate="intersects")
        face_depth = np.asarray(sides) @ plane[:2] + z
        kind = "стойка" if abs(d[1]) > .99 else "ригель" if abs(d[1]) < .12 else "подкос"
        # Не принимать за ригель свес торца балки у угла, непрерывную
        # обвязку всего дома и вынесенную вперёд доску прилавка.
        if kind == "ригель" and (length > 4.5 or length < 2.15 * width):
            continue
        if np.isfinite(phase):
            # На боковом виде торец длинной обвязки похож на короткую
            # стойку. Проверяем направление детали в объёме по её граням.
            near = tree.query(g, predicate="intersects")
            own = near[np.isclose(tags[near],phase,rtol=0,atol=2e-6)]
            if len(own) and np.ptp(solids[own,:,2]) > max(.56, 1.7*length):
                continue
        reach = .079 if kind == "ригель" else .19
        if not np.any(abs(heights[neighbors] - face_depth[matches]) < reach):
            continue
        pts = np.array(g.exterior.coords)[:-1]
        side = pts @ across
        for direction in (d, -d):
            def tip(edge):
                # У тёсаной стойки самая широкая часть часто посередине.
                # Дойти до запила вдоль щеки, включая скругление кромки.
                strip = min(.024, width * .20) if kind == "стойка" else .008
                band = pts[abs(side - edge) < strip]
                return band[np.argmax(band @ direction)]
            p, q = tip(side.min()), tip(side.max())
            if abs((p - q) @ d) > width * 4:
                continue
            count += 1
            mid = (p+q)*.5
            cut = sh.LineString([p, q])
            hits = tree.query(cut, predicate="dwithin", distance=.015)
            if np.isfinite(phase):
                hits = hits[~np.isclose(tags[hits],phase,rtol=0,atol=2e-6)]
            depth = solids[hits,:,2] - solids[hits,:,:2] @ plane[:2] - z
            if not np.any((depth.min(1)<=.065)&(depth.max(1)>=-.171)):
                report("свободный конец", [*mid, mid @ plane[:2] + z], member=kind,
                       ref=[*(center - (mid - center)), center @ plane[:2] + z], width_mm=round(float(width * 1000), 1))

    return count


def pattern(fields, report):
    seen = []
    for mat, t, uv in fields:
        p = t.reshape(-1, 3)
        size = np.ptp(p[:, :2], axis=0)
        if size.prod() < 0.15:
            continue
        point = t[0].mean(0)
        if uv is None:
            report("нет UV", point)
            continue
        # Производные и фаза в метрах UV0. Сравнить в начале стены
        # и в нижнем левом углу поля (копия UV с локальным сбросом).
        period = 1.5 if "clay" in mat else 1.4
        m = np.column_stack([p[:, :2], np.ones(len(p))])
        st = uv.reshape(-1, 2)
        transform = np.linalg.lstsq(m, st, rcond=None)[0]
        if np.max(abs(m @ transform - st)) > 0.025:
            report("сложная UV", point)
            continue
        if abs(np.linalg.det(transform[:2])) < 0.01:
            report("нет UV", point)
            continue
        extent = np.ptp(st, axis=0) / period
        if extent.max() >= 3 and extent.min() >= 1.15:
            report("полотно", point, periods=round(float(extent.max()), 1))
        origin = transform[2]
        anchor = p[:, :2].min(0)
        local = anchor @ transform[:2] + origin

        def same(offset, period=period):
            return np.max(abs(offset - period * np.rint(offset / period))) < 0.002

        for other, matrix, world, base, ref, corner in seen:
            if np.linalg.norm(anchor - corner) < 0.05:
                continue
            if other != mat or np.max(abs(matrix - transform[:2])) > 0.015:
                continue
            if same(local - base) or same(origin - world):
                report("копия" if same(local - base) else "общая фаза", point, ref=ref)
                break
        seen.append((mat, transform[:2], origin, local, point, anchor))
    return len(seen)


# Проектный минимум для обычной утопленной створки. На LOD1 меряем и
# тёмный заместитель. У наружной рамы и щита возможен вынос.
MIN_MM = {"door": (70, 50), "gate": (90, 50), "window": (60, 30),
          "grid": (60, None), "frame": (None, None), "projected": (None, None)}


def inspect_depths(path, lod, parts, probes=None, passport=None, profile="B"):
    """Пары лучей по -Z. CSV хранит места в плане, глубина берётся только из GLB."""
    if lod == 2:
        return [], []
    with (probes or Path(__file__).with_name("openings.csv")).open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f)
                if path.stem.lower() in (r["asset"].lower(), r["alias"].lower())]
    if not rows:
        if probes:
            raise ValueError(f"нет контрольных точек для {path.stem}")
        if not passport:
            return [], []
    tris = np.concatenate([t for _, _, t, _, _ in parts])
    mats = np.concatenate([np.repeat(m, len(t)) for _, m, t, _, _ in parts])
    planes = {}

    def ray(x, y, start, side):
        if side not in planes:
            a, b, c = rotate(tris, side).transpose(1, 0, 2)
            u, v = b - a, c - a
            det = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
            valid = abs(det) > 1e-12
            planes[side] = tuple(item[valid] for item in (a, u, v, det, mats))
        a, u, v, det, materials = planes[side]
        i = ((x-a[:, 0])*v[:, 1] - (y-a[:, 1])*v[:, 0]) / det
        j = (u[:, 0]*(y-a[:, 1]) - u[:, 1]*(x-a[:, 0])) / det
        z = a[:, 2] + i*u[:, 2] + j*v[:, 2]
        hits = np.flatnonzero((i >= -1e-8) & (j >= -1e-8) & (i+j <= 1+1e-8)
                              & (z <= start) & (z > start-2))
        if not len(hits):
            return None, ""
        k = hits[z[hits].argmax()]
        return float(z[k]), str(materials[k])

    out = []
    for r in rows:
        role = r["role"]
        if lod and role in ("grid", "frame"):
            continue
        limit = MIN_MM[role][lod]
        post = float(r["post_x"].split("/")[0 if lod == 0 else -1])
        x, y, start = [float(r[k]) for k in ("x", "y", "z_start")]
        if not np.isfinite([post, x, y, start]).all() or abs(post-x) < .02:
            raise ValueError("проверь пару лучей в openings.csv")
        side = SIDES.index(r.get("side") or "+Z")
        ref, support = ray(post, y, start, side)
        target, mat = ray(x, y, start, side)
        mm = None if ref is None or target is None else round((ref-target)*1000, 1)
        status = "замер"
        if mm is None or not re.search("oak|board|stone|ashlar|rubble|brick|lime", support):
            status = "нет опоры или попадания"
        elif limit is not None and mm < limit:
            status = "мелкий проём"
        elif role == "window" and mm > 350:
            status = "задник"
        elif limit is None:
            status = "сверить профиль"
        def world(at, depth):
            return rotate(np.array([at, y, depth]), -side).round(5).tolist() if depth is not None else None

        out.append(dict(role=role, side=SIDES[side], ref=world(post, ref), xyz=world(x, target),
                        support=support, material=mat, mm=mm, min_mm=limit, status=status))
    section = list(wandprofil.measure(passport, profile, lambda x, y, z: ray(x, y, z, 0))) if passport else []
    return out, section


def opening_depths(path, lod, parts, probes=None):
    return inspect_depths(path, lod, parts, probes)[0]


def check(path, lod, probes=None, passport=None, profile="B"):
    parts = list(load(path, lod))
    if not parts:
        raise ValueError(f"нет LOD{lod}")
    kinds = np.concatenate([np.full(len(t), k) for k, _, t, _, _ in parts])
    tris = np.concatenate([t for _, _, t, _, _ in parts])
    if not np.isfinite(tris).all() or np.ptp(tris.reshape(-1, 3), axis=0).max() > 120:
        raise ValueError("проверь масштаб, ожидается отдельный дом в метрах")
    if FILL not in kinds:
        raise ValueError("нет заполнения")
    normal = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    points = []
    scans = []
    bad = total = ends = fields = walls = bearings_checked = 0
    stone = np.concatenate([np.full(len(t), bool(re.search("rubble|stone|ashlar|brick", mat))) for _, mat, t, _, _ in parts])
    tags = np.full(len(tris),np.nan)
    start = 0
    for kind, _, v, _, pc in parts:
        if kind == WOOD:
            if pc is not None and np.ptp(pc[:, 0, 1]) > 1e-6:
                tags[start:start+len(v)] = pc[:, 0, 1] % 1
            else:
                # На стенде без Piece различаем связные компоненты.
                for j, indices in enumerate(groups(v,None)):
                    tags[start+indices] = -1-start-j
        start += len(v)
    for s, side in enumerate(SIDES):

        def xyz(p, s=s):
            return rotate(np.asarray(p), -s).round(4).tolist()

        def report(reason, p, mm=None, *, side=side, **extra):
            if "ref" in extra:
                extra["ref"] = xyz(extra["ref"])
            if mm is not None:
                extra["mm"] = float(mm)
            points.append({"side": side, "reason": reason, "xyz": xyz(p), **extra})

        t = rotate(tris, s)
        cosine = rotate(normal, s)[:, 2]
        z = t[kinds == FILL, :, 2]
        middle = (z.min() + z.max()) / 2
        front = t[:, :, 2].max(1) >= middle - 0.001
        visible = np.zeros(len(t))
        cover = np.zeros(front.sum())
        scan = flush(t[front], kinds[front], cosine[front], report, cover, profile, side, lod)
        if scan:
            scans.append(scan)
            bad += scan["steps"]
            total += scan["count"]
        visible[front] = cover
        depths = np.unique(t[(kinds == FILL) & (cosine > 0.93) & (visible > 0.001), :, 2].mean(1).round(2))
        walls += int(bool(len(depths)))
        # У стенда глубина заполнения мала и нет противоположной стены.
        # Половинный срез мог отбросить дно проёма за щелями наружной ставни.
        shell = np.ones(len(t), dtype=bool) if np.ptp(z) < 0.5 else front
        for axis, tilt in [(0, 0), (1, 0), (1, 0.45), (1, -0.45)]:
            light(t[shell], kinds[shell], axis, report, depths, tilt)
        offset = 0
        wood = []
        members = []
        lime = []
        for kind, mat, v, uv, pc in parts:
            ids = np.arange(offset, offset + len(v))
            offset += len(v)
            if kind == OTHER:
                continue
            idx = np.flatnonzero(front[ids] & (cosine[ids] > 0.93))
            if not len(idx):
                continue
            for group in groups(t[ids[idx]], pc[idx] if pc is not None else None):
                i = idx[group]
                face = t[ids[i]]
                area = abs(np.linalg.det(face[:, 1:, :2] - face[:, :1, :2])).sum() * 0.5
                if visible[ids[i]].sum() < area * 0.15:
                    continue
                if kind == WOOD:
                    polygons = sh.polygons(face[:, :, :2])
                    if sh.area(polygons).sum() < 0.004:
                        continue
                    g = sh.union_all(polygons, grid_size=0.0001)
                    for part in sh.get_parts(g):
                        if part.area > 0.004:
                            wood.append((part, face[:, :, 2].mean()))
                            xy = face.reshape(-1,3)
                            plane = np.linalg.lstsq(np.c_[xy[:,:2], np.ones(len(xy))],xy[:,2],rcond=None)[0]
                            members.append((part, plane, tags[ids[i[0]]]))
                else:
                    lime.append((mat, face, uv[i] if uv is not None else None))
        ends += joints(wood, lime, report)
        support = (stone | (kinds == WOOD)) & shell
        bearings_checked += bearings(members, lime, t[support], tags[support], report)
        fields += pattern(lime, report)
    reasons = [p["reason"] for p in points]
    defects = sum(r in ("прямой", "торец", "ригель", "свободный конец") for r in reasons)
    failed = (
        defects > 0 or any(r in ("полотно", "копия", "нет UV", "свет") for r in reasons)
    )
    code = 1 if failed else (0 if total and ends and fields and walls else 2)
    # У отдельно стоящего пролёта тыльная сторона — плоская изнанка.
    # Глубину D37 оцениваем на уличном фасаде. Мозаика LOD2 сохраняет запилы.
    street = next((s for s in scans if s["side"] == "+Z" and s["count"] >= 40), None)
    if street and street["reason"]:
        code = 1
    elif lod < 2 and not street and not code and not passport:
        code = 2
    openings, section = inspect_depths(path, lod, parts, probes, passport, profile)
    for probe in section:
        if probe["status"] != "замер":
            points.append(dict(probe, reason=probe["status"]))
            if probe["status"] == "вне профиля":
                code = 1
            elif not code:
                code = 2
    for probe in openings:
        if probe["status"] in ("мелкий проём", "нет опоры или попадания"):
            points.append(dict(probe, reason=probe["status"]))
            if probe["status"] == "мелкий проём":
                code = 1
            elif not code:
                code = 2
    return {
        "profile": profile, "scans": scans, "section": section,
        "openings": openings,
        "file": str(path),
        "lod": lod,
        "code": code,
        "steps": bad,
        "contacts": total,
        "joints": ends,
        "bearings": bearings_checked,
        "unsupported": reasons.count("свободный конец"),
        "suspect": defects,
        "fields": fields,
        "walls": walls,
        "points": points,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*")
    parser.add_argument("--series", type=Path, help="папка игровых GLB первой серии из 16 домов")
    parser.add_argument("--lod", type=int, choices=(0, 1, 2), default=0)
    parser.add_argument("--points", action="store_true", help="напечатать все пробы с координатами")
    parser.add_argument("--json", type=Path, help="записать все точки, на экран только сводка")
    parser.add_argument("--openings", type=Path, help="CSV контрольных лучей для своего фасада")
    parser.add_argument("--passport", type=Path, help="паспорт D37 с jetty и точками relief")
    parser.add_argument("--profile", choices=["A", "B"], default="B")
    args = parser.parse_args()
    if args.series:
        houses = (
            "o13_detail corn rush flax store linen chest rope turn engineer ochsenwirt "
            "altes-rathaus markt-4 markt-8 pfaffenmuehle schloss_barn_1"
        )
        args.files.extend(args.series / (name + ".glb") for name in houses.split())
    if args.json and (
        args.json.suffix.lower() != ".json" or args.json.resolve() in {p.resolve() for p in [*args.files, args.passport] if p}
    ):
        parser.error("для отчёта нужен отдельный файл .json")
    if not args.files:
        parser.error("укажи дом.glb или --series ПАПКА")
    reports = []
    for path in args.files:
        try:
            data = wandprofil.passport(args.passport, path.stem) if args.passport and args.lod < 2 else None
            r = check(path, args.lod, args.openings, data, args.profile)
        except (OSError, ValueError, TypeError, csv.Error, KeyError, IndexError, struct.error, sh.errors.GEOSException) as e:
            print(path, e, flush=True)
            reports.append({"file": str(path), "code": 2, "error": str(e)})
            continue
        reports.append(r)
        counts = {}
        for p in r["points"]:
            k = p["reason"]
            counts[k] = counts.get(k, 0) + 1
        status = ("ПРОШЁЛ", "ВОЗВРАТ", "НЕ ИЗМЕРЕНО")[r["code"]]
        print(
            f"{path.name} LOD{args.lod} {status} · крайние замеры {r['steps']}/{r['contacts']} · стыки {r['suspect']-r['unsupported']}/{r['joints']} · свободные концы {r['unsupported']}/{r['bearings']} · сторон {r['walls']} · UV {r['fields']} · {counts}",
            flush=True,
        )
        if args.lod != 2:
            for scan in r["scans"]:
                if scan["side"] == "+Z":
                    print(f"  D37 {args.profile} +Z подъём поля за 50 мм, Q75 {scan['q75']} мм, Q95 {scan['q95']} мм, полный профиль {scan['rise']} мм")
            for p in r["section"]:
                print(f"  {p['label']} {p['xyz']} {p['mm']} мм, цель {p['target']} ± {p['tolerance']} · {p['status']}")
            if not r["section"]:
                print("  Без --passport нет точечного обмера D37 и проверки выноса")
            for p in r["openings"]:
                print(f"  {p['role']} {p['side']} {p['xyz']} {p['mm']} мм · {p['status']}")
            if not r["openings"]:
                print("  Нет дополнительных пар проёмов --openings CSV")
        if args.points:
            for p in r["points"]:
                print(" ", p)
        elif not args.json:
            printed = set()
            for p in r["points"]:
                key = p["side"], p["reason"]
                if key not in printed:
                    print(" ", p)
                    printed.add(key)
            print("  По одной точке на признак и сторону. Все точки — --points или --json ПУТЬ.")
    if args.json:
        args.json.write_text(json.dumps(reports, ensure_ascii=False, indent=2) + "\n")
    return max(r["code"] for r in reports)


if __name__ == "__main__":
    raise SystemExit(main())
