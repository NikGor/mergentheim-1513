"""Скруглить кромки готовой игровой модели: GLB на входе, тот же GLB с кромками на выходе.

    python3 tools/kanten.py вход.glb выход.glb [--year ГОД] [--band-only | --normals-only] [--budget N] [--report путь.json]

LOD0 фахверка получает живую кромку дерева над обмазкой (tools/kanten_joints.py), --year задаёт
год сруба: молодой дом ровнее. Затем LOD0 получает фаски на открытых выпуклых рёбрах в пределах бюджета и сглаженные нормали фасок.
--band-only: только кайма — разметка пояса обмазки, без волны, фасок, камней угла и новых нормалей.
LOD1 — только нормали. LOD2, COL и всё остальное не меняются. Повторный запуск копирует файл.
Ребро, у которого ближе радиуса есть другая деталь, не трогается: стыки и плоскость остаются.
Blender нужен только для топологии фаски и поиска соседей; атрибуты считаются здесь же из GLB.
"""

import argparse
import hashlib
import json
import math
import re
import shutil
import struct
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

VERSION = 3
# Выступающие камни угла бута ставятся не выше этого над низом угла.
QUOIN_REACH = 9.0
# Радиус (наименьший, наибольший), м; чем старше и ближе к проходу, тем круглее.
# Третье число нужно только нормалям: уже готовая узкая фаска до 1,5 радиуса сглаживается.
# Четвёртое число — вес материала, когда бюджета не хватает на все рёбра.
# Ноль в первых двух: фаска на этом материале с 8 м не видна (проверено на Pass и Vine),
# треугольники отданы живой кромке. С 4 м на дереве она ещё читалась.
# Бут уже 30–60 мм: на широкой фаске рельеф кладки рисует по углу пилу (проверено на Hadertor),
# неровность угла дают выступающие камни.
RADII = {
    "Oak_Old": (0.0, 0.0, 0.025, 0.0),
    "Oak_Fresh": (0.0, 0.0, 0.016, 0.0),
    "Silver": (0.0, 0.0, 0.025, 0.0),
    "Board": (0.0, 0.0, 0.008, 0.0),
    "Ashlar": (0.005, 0.009, 0.012, 1.0),
    "Limestone": (0.005, 0.009, 0.012, 1.0),
    "Rubble": (0.012, 0.018, 0.022, 1.2),
    "Lime": (0.0, 0.0, 0.025, 0.0),
    "Clay": (0.0, 0.0, 0.025, 0.0),
    "Tile": (0.0, 0.0, 0.005, 0.0),
    "Shingle": (0.0, 0.0, 0.005, 0.0),
    "Iron": (0.0, 0.0, 0.002, 0.0),
}


def arguments(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--normals-only", action="store_true", help="без новых треугольников")
    p.add_argument("--year", type=int, help="год сруба: насколько неровна кромка дерева")
    p.add_argument("--straight", action="store_true", help="без живой кромки дерева над обмазкой")
    p.add_argument("--band-only", action="store_true", help="только кайма обмазки: ни одного нового треугольника")
    p.add_argument("--budget", type=int, help="треугольников LOD0; иначе 15000 дому и 60000 прочим")
    p.add_argument("--report", type=Path)
    return p.parse_args(argv)


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
    except ImportError:
        a = arguments(sys.argv[1:])
        heavy = Path(__file__).resolve().parent / "heavy.sh"
        sys.exit(subprocess.call([str(heavy), "blender", "-b", "--factory-startup", "--disable-autoexec",
                                  "-t", "4", "--python-exit-code", "1", "-P", __file__, "--", *sys.argv[1:]]))

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kanten_joints
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import closest_point_on_tri

DTYPE = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


class Glb:
    def __init__(self, path):
        raw = path.read_bytes()
        n = struct.unpack_from("<I", raw, 12)[0]
        self.doc = json.loads(raw[20:20 + n])
        self.bin = raw[28 + n:]
        for key in ("images", "animations", "skins"):
            if self.doc.get(key):
                raise SystemExit(f"{path.name}: {key} не поддержаны, нужна статичная модель без вшитых карт")
        self.new = {}

    def read(self, i):
        a = self.doc["accessors"][i]
        v = self.doc["bufferViews"][a["bufferView"]]
        if "sparse" in a or v.get("extensions"):
            raise SystemExit("нужен несжатый GLB проекта")
        t = np.dtype(DTYPE[a["componentType"]])
        k = WIDTH[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.ndarray((a["count"], k), t, self.bin, o, (v.get("byteStride", k * t.itemsize), t.itemsize)).copy()

    def floats(self, i):
        a, x = self.doc["accessors"][i], self.read(i)
        if a.get("normalized"):
            return x.astype(np.float64) / np.iinfo(x.dtype).max
        return x.astype(np.float64)

    def add(self, values, like=None, bounds=False, kind=None):
        """Новый accessor того же типа, что и образец."""
        if like is None:
            component, normalized = 5125 if values.max() > 65534 else 5123, False
        else:
            component, normalized = like["componentType"], like.get("normalized", False)
        t = np.dtype(DTYPE[component])
        if normalized:
            values = np.rint(np.clip(values, 0, 1) * np.iinfo(t).max)
        data = np.ascontiguousarray(values, dtype=t)
        a = {"componentType": component, "count": len(data), "type": kind or (like["type"] if like else "SCALAR")}
        if normalized:
            a["normalized"] = True
        if bounds:
            a["min"], a["max"] = data.min(0).tolist(), data.max(0).tolist()
        index = len(self.doc["accessors"])
        self.doc["accessors"].append(a)
        self.new[index] = data.tobytes()
        return index

    def write(self, path):
        doc = self.doc
        used = []
        for mesh in doc["meshes"]:
            for p in mesh["primitives"]:
                used += list(p["attributes"].values()) + ([p["indices"]] if "indices" in p else [])
        remap = {old: new for new, old in enumerate(dict.fromkeys(used))}
        accessors, views, blob = [], [], bytearray()
        for old in remap:
            a = dict(doc["accessors"][old])
            if old in self.new:
                data = self.new[old]
            else:
                x = self.read(old)
                data = np.ascontiguousarray(x).tobytes()
            a["bufferView"], a["byteOffset"] = len(views), 0
            element = np.dtype(DTYPE[a["componentType"]]).itemsize * WIDTH[a["type"]]
            view = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}
            if element % 4:
                if a["type"] != "SCALAR":
                    raise SystemExit("невыровненный атрибут")
            views.append(view)
            accessors.append(a)
            blob += data + b"\0" * (-len(data) % 4)
        for mesh in doc["meshes"]:
            for p in mesh["primitives"]:
                p["attributes"] = {k: remap[v] for k, v in p["attributes"].items()}
                if "indices" in p:
                    p["indices"] = remap[p["indices"]]
                    views[accessors[p["indices"]]["bufferView"]]["target"] = 34963
        doc["accessors"], doc["bufferViews"] = accessors, views
        doc["buffers"] = [{"byteLength": len(blob)}]
        text = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        total = 12 + 8 + len(text) + 8 + len(blob)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(text), b"JSON") + text
                         + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob))


def matrices(doc):
    """Мировая матрица каждого узла."""
    out = {}

    def visit(i, parent):
        node = doc["nodes"][i]
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        m = np.eye(4)
        m[:3, :3] = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * node.get("scale", (1, 1, 1))
        m[:3, 3] = node.get("translation", (0, 0, 0))
        if "matrix" in node:
            m = np.array(node["matrix"]).reshape(4, 4).T
        out[i] = parent @ m
        for c in node.get("children", []):
            visit(c, out[i])

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(root, np.eye(4))
    return out


def level(node):
    """0…2 у видимой геометрии, None у коллизии. Модель без суффикса — это LOD0."""
    name = node.get("name", "")
    if "mesh" not in node or re.match(r"COL[_ ]", name, re.I):
        return None
    tag = re.search(r"_LOD(\d+)", name, re.I)
    return int(tag[1]) if tag else 0


class Soup:
    """Все треугольники одного меша: у каждого угла свои атрибуты."""

    def __init__(self, glb, mesh):
        self.glb, self.mesh = glb, mesh
        self.keys = sorted({k for p in mesh["primitives"] for k in p["attributes"]})
        data = defaultdict(list)
        prims = []
        for n, p in enumerate(mesh["primitives"]):
            assert p.get("mode", 4) == 4, "нужны треугольники"
            count = glb.doc["accessors"][p["attributes"]["POSITION"]]["count"]
            f = glb.read(p["indices"]).ravel().astype(np.int64) if "indices" in p else np.arange(count)
            for k in self.keys:
                if k in p["attributes"]:
                    x = glb.floats(p["attributes"][k])[f]
                else:
                    size = {"POSITION": 3, "NORMAL": 3, "TANGENT": 4, "COLOR_0": 4}.get(k, 2)
                    x = np.zeros((len(f), size))
                data[k].append(x.reshape(-1, 3, x.shape[1]))
            prims += [n] * (len(f) // 3)
        self.a = {k: np.concatenate(v) for k, v in data.items()}
        self.prim = np.array(prims)
        names = [glb.doc["materials"][p["material"]]["name"] if "material" in p else "" for p in mesh["primitives"]]
        self.material = [n.removeprefix("MAT_") for n in names]

    def write(self):
        """Собрать примитивы обратно, склеивая только полностью равные углы."""
        for n, p in enumerate(self.mesh["primitives"]):
            sel = self.prim == n
            columns = [k for k in self.keys if k in p["attributes"]]
            like = {k: self.glb.doc["accessors"][p["attributes"][k]] for k in columns}
            values = []
            for k in columns:
                x = self.a[k][sel].reshape(-1, self.a[k].shape[2])[:, :WIDTH[like[k]["type"]]]
                values.append(x.astype(np.float32))
            joined = np.concatenate(values, axis=1)
            _, first, inverse = np.unique(joined, axis=0, return_index=True, return_inverse=True)
            order = np.argsort(first)
            rank = np.empty_like(order)
            rank[order] = np.arange(len(order))
            for k, x in zip(columns, values):
                p["attributes"][k] = self.glb.add(x[first[order]], like[k], bounds=k == "POSITION")
            index = rank[inverse.ravel()]
            p["indices"] = self.glb.add(index.reshape(-1, 1))


class Topology:
    """Детали, рёбра и плоские грани. Деталь — связный кусок одного материала с одним Piece."""

    def __init__(self, soup):
        P = soup.a["POSITION"]
        T = len(P)
        cross = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        double = np.linalg.norm(cross, axis=1)
        self.area = double / 2
        self.normal = cross / np.maximum(double, 1e-20)[:, None]
        self.valid = double > 1e-9
        piece = soup.a.get("TEXCOORD_1")
        material = np.array(soup.prim)
        key = [np.round(P.reshape(-1, 3) * 20000), np.repeat(material, 3)[:, None]]
        if piece is not None:
            u = piece[:, :, 0].reshape(-1, 1)
            shift = np.mod(1 - piece[:, :, 1].reshape(-1, 1), 1)
            # Метки пояса обмазки (kanten_joints) не делят поле на детали.
            shift[u < -0.5] = 0
            u = np.where(u < -0.5, 0, u)
            key += [np.round(u * 1000), np.round(shift * 1000)]
        _, vid = np.unique(np.concatenate(key, axis=1), axis=0, return_inverse=True)
        self.vid = self.solids(P, vid.reshape(T, 3))
        parent = list(range(self.vid.max() + 1))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for a, b, c in self.vid.tolist():
            a = find(a)
            parent[find(b)] = a
            parent[find(c)] = a
        self.part = np.array([find(a) for a in self.vid[:, 0].tolist()])
        self.edges = defaultdict(list)
        self.points = {}
        for t, ids in enumerate(self.vid.tolist()):
            for i in range(3):
                self.points.setdefault(ids[i], P[t, i])
            if self.valid[t]:
                for i in range(3):
                    a, b = ids[i], ids[(i + 1) % 3]
                    self.edges[(a, b) if a < b else (b, a)].append(t)
        # Плоские грани: соседи в одной плоскости с непрерывными атрибутами.
        face = list(range(T))

        def root(i):
            while face[i] != i:
                face[i] = face[face[i]]
                i = face[i]
            return i

        keys = [k for k in ("TEXCOORD_0", "TEXCOORD_1", "COLOR_0") if k in soup.a]
        corner = np.concatenate([soup.a[k] for k in keys], axis=2) if keys else np.zeros((T, 3, 1))
        ids = self.vid.tolist()
        for (a, b), tris in self.edges.items():
            if len(tris) != 2:
                continue
            s, t = tris
            if self.normal[s] @ self.normal[t] < 0.9999:
                continue
            if all(np.abs(corner[s, ids[s].index(v)] - corner[t, ids[t].index(v)]).max() < 2e-4 for v in (a, b)):
                face[root(s)] = root(t)
        self.face = np.array([root(t) for t in range(T)])
        self.faces = defaultdict(list)
        for t in range(T):
            if self.valid[t]:
                self.faces[self.face[t]].append(t)

    def solids(self, P, vid):
        """Развести сложенные блоки: на ребре с четырьмя гранями пару даёт общий объём."""
        edges = defaultdict(list)
        for t, ids in enumerate(vid.tolist()):
            if self.valid[t]:
                for i in range(3):
                    edges[tuple(sorted((ids[i], ids[(i + 1) % 3])))].append((t, i))
        if all(len(users) <= 2 for users in edges.values()):
            return vid
        group = list(range(len(vid)))

        def find(i):
            while group[i] != i:
                group[i] = group[group[i]]
                i = group[i]
            return i

        for users in edges.values():
            if len(users) == 2:
                group[find(users[0][0])] = find(users[1][0])
                continue
            t, i = users[0]
            a, b = P[t, i], P[t, (i + 1) % 3]
            axis = (b - a) / max(np.linalg.norm(b - a), 1e-12)
            into = {}
            for t, i in users:
                d = P[t, (i + 2) % 3] - a
                d = d - axis * (d @ axis)
                into[t] = d / max(np.linalg.norm(d), 1e-12)
            for s, _ in users:
                start, inward = into[s], -self.normal[s]
                best = None
                for t, _ in users:
                    if t == s:
                        continue
                    angle = math.atan2(float(into[t] @ inward), float(into[t] @ start)) % (2 * math.pi)
                    onward = inward * math.cos(angle) - start * math.sin(angle)
                    if angle > 1e-3 and self.normal[t] @ onward > 0.3 and (best is None or angle < best[0]):
                        best = angle, t
                if best:
                    group[find(s)] = find(best[1])
        solid = np.repeat([find(t) for t in range(len(vid))], 3)
        _, split = np.unique(np.stack([vid.ravel(), solid], axis=1), axis=0, return_inverse=True)
        return split.reshape(-1, 3)

    def thickness(self):
        """2·площадь / периметр грани: у узкой полосы это почти её ширина."""
        out = {}
        for f, tris in self.faces.items():
            count = defaultdict(int)
            for t in tris:
                a, b, c = self.vid[t].tolist()
                for e in ((a, b), (b, c), (c, a)):
                    count[tuple(sorted(e))] += 1
            rim = sum(np.linalg.norm(self.points[a] - self.points[b]) for (a, b), n in count.items() if n == 1)
            out[f] = 2 * self.area[tris].sum() / max(rim, 1e-9)
        return out


def seeded(point):
    return hashlib.md5(np.round(point, 3).tobytes()).digest()[0] / 255


def capped(topo, v, edge, tris, radius, others, own, matrix):
    """Закрыта ли зарубка на конце фаски чужой гранью, лежащей поперёк ребра."""
    bvh, owner = others
    a = topo.points[v]
    along = a - topo.points[edge[1] if edge[0] == v else edge[0]]
    along = along / np.linalg.norm(along)
    inward = []
    for t in tris:
        far = next(x for x in topo.vid[t].tolist() if x not in edge)
        d = topo.points[far] - a
        d = d - along * (d @ along)
        inward.append(d / max(np.linalg.norm(d), 1e-12))
    axis = matrix[:3, :3] @ along
    for u, w in ((0.25, 0.25), (0.6, 0.1), (0.1, 0.6)):
        point = a + (inward[0] * u + inward[1] * w) * radius - along * 0.004
        origin = Vector((matrix @ np.append(point, 1))[:3])
        reach = 0.016
        while reach > 0:
            hit, normal, index, dist = bvh.ray_cast(origin, Vector(axis), reach)
            if hit is None:
                return False
            if owner[index] != own:
                if np.array(normal) @ axis > -0.7:
                    return False
                break
            # Соседний блок накрывает торец гранью в той же плоскости: луч её не различает.
            if any(owner[i] != own and np.array(n) @ axis < -0.7 for _, n, i, _ in bvh.find_nearest_range(hit, 2e-4)):
                break
            origin, reach = hit + Vector(axis) * 1e-5, reach - dist - 1e-5
        else:
            return False
    return True


def shallow(topo, edges, found, bvh, owner, world, matrix):
    """Наименьшая видимая ширина двух граней ребра: от ребра до чужой детали."""
    a, b = max(edges, key=lambda e: np.linalg.norm(topo.points[e[1]] - topo.points[e[0]]))
    p, q = topo.points[a], topo.points[b]
    d = (q - p) / max(np.linalg.norm(q - p), 1e-12)
    least = math.inf
    for f in found[(a, b)][:2]:
        pts = np.array([topo.points[v] for tri in topo.faces[topo.face[f]] for v in topo.vid[tri].tolist()])
        rel = pts - p
        into = (rel - np.outer(rel @ d, d)).mean(0)
        into /= max(np.linalg.norm(into), 1e-12)
        start = matrix @ np.append((p + q) / 2 + topo.normal[f] * 0.001 + into * 0.0005, 1)
        aim = matrix[:3, :3] @ into
        _, _, index, dist = bvh.ray_cast(Vector(start[:3]), Vector(aim / np.linalg.norm(aim)), 0.06)
        if index is not None and owner[index] != (world, topo.part[f]):
            least = min(least, dist)
    return least


def buried(topo, edges, found, bvh, owner, world, matrix):
    """Всё ребро внутри чужой детали: луч наружу встречает её изнанку."""
    for a, b in edges:
        s, t = found[(a, b)][:2]
        out = matrix[:3, :3] @ (topo.normal[s] + topo.normal[t])
        out = Vector(out / max(np.linalg.norm(out), 1e-12))
        for u in (0.2, 0.5, 0.8):
            start = matrix @ np.append(topo.points[a] + (topo.points[b] - topo.points[a]) * u, 1)
            here = Vector(start[:3]) + out * 0.0025
            seen = {(world, topo.part[s]), (world, topo.part[t])}
            inside = False
            for _ in range(40):
                hit, normal, index, _ = bvh.ray_cast(here, out)
                if index is None:
                    break
                if owner[index] not in seen:
                    seen.add(owner[index])
                    if normal.dot(out) > 0.05:
                        inside = True
                        break
                here = hit + out * 0.0002
            if not inside:
                return False
    return True


def candidates(soup, topo, world, others, matrix):
    """Цепочки открытых выпуклых рёбер с радиусом каждого отрезка."""
    skipped = defaultdict(float)
    open_vertex = set()
    for edge, tris in topo.edges.items():
        if len(tris) != 2:
            open_vertex.update(edge)
    found = {}
    for (a, b), tris in topo.edges.items():
        if len(tris) != 2:
            continue
        s, t = tris
        name = soup.material[soup.prim[s]]
        if name not in RADII or RADII[name][1] == 0:
            continue
        n1, n2 = topo.normal[s], topo.normal[t]
        angle = math.degrees(math.acos(max(-1, min(1, float(n1 @ n2)))))
        # Готовые фаски бруса (45°) повторно не режутся.
        if not 60 <= angle <= 135:
            continue
        far = next(v for v in topo.vid[t].tolist() if v not in (a, b))
        if (topo.points[far] - topo.points[a]) @ n1 > -1e-6:
            continue
        found[(a, b)] = (s, t, name)
    # Цепочка: отрезки одной прямой с той же парой граней.
    parent = {e: e for e in found}

    def root(e):
        while parent[e] != e:
            parent[e] = parent[parent[e]]
            e = parent[e]
        return e

    at = defaultdict(list)
    for e in found:
        for v in e:
            at[v].append(e)

    def direction(e):
        d = topo.points[e[1]] - topo.points[e[0]]
        return d / max(np.linalg.norm(d), 1e-12)

    for es in at.values():
        for i, e in enumerate(es):
            for g in es[i + 1:]:
                if abs(direction(e) @ direction(g)) > 0.999:
                    n = [topo.normal[found[e][0]], topo.normal[found[e][1]]]
                    if all(max(topo.normal[x] @ n[0], topo.normal[x] @ n[1]) > 0.99 for x in found[g][:2]):
                        parent[root(e)] = root(g)
    chains = defaultdict(list)
    for e in found:
        chains[root(e)].append(e)
    bvh, owner = others
    color = soup.a.get("COLOR_0")
    result = []
    for edges in chains.values():
        s, t, name = found[edges[0]]
        lo, hi, old, weight = RADII[name]
        length = sum(np.linalg.norm(topo.points[b] - topo.points[a]) for a, b in edges)
        if length < 0.03:
            skipped["короче 3 см"] += length
            continue
        count = defaultdict(int)
        for e in edges:
            for v in e:
                count[v] += 1
        ends = [(v, e) for e in edges for v in e if count[v] == 1]
        if any(v in open_vertex for v, n in count.items() if n > 1):
            skipped["у открытого края"] += length
            continue
        ys = [float((matrix @ np.append(topo.points[v], 1))[1]) for e in edges for v in e]
        if max(ys) < -0.05:
            skipped["под полом"] += length
            continue
        middle = sum(topo.points[v] for e in edges for v in e) / (2 * len(edges))
        age = 0.0 if color is None else float(color[s, :, 3].mean())
        near = 1.0 if min(ys) < 2.2 else 0.0
        k = min(1, max(0, 0.4 * age + 0.35 * near + 0.5 * seeded(middle) - 0.1))
        if age > 0.6 or min(ys) < 0.8:
            hi = max(hi, old)
        radius = lo + (hi - lo) * k
        # Не шире 15% самой узкой из двух граней: иначе узкий камень читается трубой.
        for f, (a, b) in ((f, e) for e in edges for f in found[e][:2]):
            d = direction((a, b))
            pts = np.array([topo.points[v] for tri in topo.faces[topo.face[f]] for v in topo.vid[tri].tolist()])
            rel = pts - topo.points[a]
            wide = np.linalg.norm(rel - np.outer(rel @ d, d), axis=1).max()
            radius = min(radius, 0.15 * wide)
        # Боковую грань меряем не целиком, а до соседней детали, в которую ребро утоплено.
        # Камню с выступом меньше 4 см фаска даёт чёрную обводку, прочему с выступом
        # меньше 15 мм светлую пунктирную нитку.
        stone = name in ("Ashlar", "Limestone")
        if shallow(topo, edges, found, bvh, owner, world, matrix) < (0.04 if stone else 0.015):
            skipped["выступ камня меньше 4 см" if stone else "выступ меньше 15 мм"] += length
            continue
        if buried(topo, edges, found, bvh, owner, world, matrix):
            skipped["внутри кладки"] += length
            continue
        # Другая деталь ближе радиуса вдоль ребра: стык, накладка или прилегание.
        clear = radius * 1.15
        for a, b in edges:
            p, q = topo.points[a], topo.points[b]
            size = np.linalg.norm(q - p)
            # Концы цепочки проверяются отдельно.
            lead = [2 * radius / size if count[v] == 1 else 0.0 for v in (a, b)]
            if lead[0] + lead[1] >= 1:
                lead = [0.5, 0.5]
            steps = max(5, int(size / 0.08) + 2)
            own = topo.part[found[(a, b)][0]]
            for u in np.linspace(lead[0], 1 - lead[1], steps):
                point = matrix @ np.append(p + (q - p) * u, 1)
                for _, _, index, dist in bvh.find_nearest_range(Vector(point[:3]), clear):
                    if owner[index] != (world, own):
                        clear = min(clear, dist)
            if clear < 0.0025:
                break
        radius = min(radius, clear - 0.001)
        if radius < 0.0018:
            skipped["стык или прилегание"] += length
            continue
        blocked = None
        for v, e in ends:
            s2, t2, _ = found[e]
            here = matrix @ np.append(topo.points[v], 1)
            if here[1] < -0.05:
                continue
            own = topo.part[s2]
            near = min((d for _, _, i, d in bvh.find_nearest_range(Vector(here[:3]), radius * 1.15)
                        if owner[i] != (world, own)), default=None)
            if near is not None and near >= 0.0028:
                radius = min(radius, near - 0.001)
                near = None
            if near is None and v not in open_vertex:
                continue
            if not capped(topo, v, e, (s2, t2), radius, others, (world, own), matrix):
                blocked = "у открытого края" if v in open_vertex else "стык или прилегание"
                break
        if blocked:
            skipped[blocked] += length
            continue
        visible = 1.0 if min(ys) < 2.5 else 0.6 if min(ys) < 4.5 else 0.3
        if min(ys) < -0.3:
            visible = 0.3
        segment = length / len(edges)
        score = weight * visible * min(segment, 1.5)
        mid = [((topo.points[a] + topo.points[b]) / 2).tolist() for a, b in edges]
        result.append(dict(edges=edges, mid=mid, radius=radius, score=score, part=topo.part[s], name=name,
                           length=length))
    return result, dict(skipped)


def polygons(soup, topo, tris):
    """Грани детали для Blender: n-угольник без внутренних вершин, иначе пары в четырёхугольники."""
    out = []
    for f in dict.fromkeys(topo.face[t] for t in tris if topo.valid[t]):
        group = topo.faces[f]
        half = {}
        for t in group:
            a, b, c = topo.vid[t].tolist()
            for e in ((a, b), (b, c), (c, a)):
                half[e] = t
        rim = [(a, b) for a, b in half if (b, a) not in half]
        verts = {v for t in group for v in topo.vid[t].tolist()}
        follow = dict(rim)
        if len(follow) == len(rim) and len(verts) == len(follow):
            loop = [rim[0][0]]
            while follow[loop[-1]] != loop[0] and len(loop) <= len(rim):
                loop.append(follow[loop[-1]])
            if len(loop) == len(rim):
                out.append(loop)
                continue
        used = set()
        pairs = sorted(((a, b) for a, b in half if a < b and (b, a) in half),
                       key=lambda e: -np.linalg.norm(topo.points[e[0]] - topo.points[e[1]]))
        for a, b in pairs:
            s, t = half[(a, b)], half[(b, a)]
            if s in used or t in used:
                continue
            c = next(v for v in topo.vid[s].tolist() if v not in (a, b))
            d = next(v for v in topo.vid[t].tolist() if v not in (a, b))
            quad = [c, a, d, b]
            n = topo.normal[s]
            pts = [topo.points[v] for v in quad]
            turn = [np.cross(pts[(i + 1) % 4] - pts[i], pts[(i + 2) % 4] - pts[(i + 1) % 4]) @ n for i in range(4)]
            if min(turn) > 1e-9:
                out.append(quad)
                used |= {s, t}
        out += [topo.vid[t].tolist() for t in group if t not in used]
    return out


def uneven(name, a, b):
    """Доля ширины у отрезка бута. Плавно по месту в пространстве: соседние куски и блоки совпадают."""
    if name != "Rubble":
        return 1.0
    x, y, z = (a + b) / 2
    return 0.85 + 0.15 * math.sin(3.1 * y + 1.7 * x + 2.3 * z)


def bevel(soup, topo, tris, chosen):
    """Срезать выбранные рёбра одной детали. Вернуть атрибуты новых треугольников."""
    faces = polygons(soup, topo, tris)
    ids = sorted({v for f in faces for v in f})
    local = {v: i for i, v in enumerate(ids)}
    points = [topo.points[v].tolist() for v in ids]
    loops = [[local[v] for v in f] for f in faces]
    widest = max(c["radius"] for c in chosen)
    weight = {}
    for c in chosen:
        for a, b in c["edges"]:
            weight[tuple(sorted((local[a], local[b])))] = c["radius"] / widest * uneven(c["name"], topo.points[a], topo.points[b])
    mesh = bpy.data.meshes.new("part")
    mesh.from_pydata(points, [], loops)
    layer = mesh.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
    values = [weight.get(tuple(sorted(e.vertices)), 0.0) for e in mesh.edges]
    layer.data.foreach_set("value", values)
    ob = bpy.data.objects.new("part", mesh)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("kanten", "BEVEL")
    mod.limit_method, mod.offset_type, mod.width, mod.segments = "WEIGHT", "OFFSET", widest, 1
    # Защита Blender от перекрытий молча обнуляет ширину всей детали из-за одной щепки.
    # Радиус уже ограничен долей ширины граней, а выход за габарит и дыры проверяет holes().
    mod.use_clamp_overlap = False
    graph = bpy.context.evaluated_depsgraph_get()
    result = ob.evaluated_get(graph).to_mesh()
    result.calc_loop_triangles()
    points = np.array([v.co for v in result.vertices], dtype=np.float64)
    P = soup.a["POSITION"]
    source = [t for t in tris if topo.valid[t]]
    bvh = BVHTree.FromPolygons([tuple(P[t, i]) for t in source for i in range(3)],
                               [(3 * n, 3 * n + 1, 3 * n + 2) for n in range(len(source))])
    out = {k: [] for k in soup.a}
    prims = []
    for lt in result.loop_triangles:
        tri = tuple(lt.vertices)
        x = points[list(tri)]
        centre = x.mean(0)
        normal = np.array(result.polygons[lt.polygon_index].normal)
        # Источник ищется у каждого треугольника: центр стены с проёмом лежит в дыре.
        near = bvh.find_nearest_range(Vector(centre), 0.08) or [bvh.find_nearest(Vector(centre))]
        flat = [(d, -topo.area[source[i]], i) for _, _, i, d in near
                if normal @ topo.normal[source[i]] > 0.9999
                and np.abs((x - P[source[i], 0]) @ topo.normal[source[i]]).max() < 5e-5]
        if not flat:
            flat = [(d, -topo.area[source[i]], i) for i, t in enumerate(source)
                    if normal @ topo.normal[t] > 0.9999
                    and np.abs((x - P[t, 0]) @ topo.normal[t]).max() < 5e-5
                    for d in [(closest_point_on_tri(Vector(centre), *map(Vector, P[t])) - Vector(centre)).length]]
        if flat:
            best = source[min(flat)[2]]
        else:
            # Новая полоса берёт атрибуты у ближней крупной соседней грани.
            options = [(round(d, 3), -topo.area[topo.faces[topo.face[source[i]]]].sum(), i)
                       for _, _, i, d in near if normal @ topo.normal[source[i]] > 0.35]
            best = source[min(options)[2]] if options else source[near[0][2]]
        group = topo.faces[topo.face[best]]
        base = topo.normal[best]
        cache = {}
        for v in tri:
            p = points[v] - base * ((points[v] - P[best, 0]) @ base)
            # Из подходящих треугольников берётся крупный: у щепки экстраполяция разбегается.
            t = min(group, key=lambda t: (round((closest_point_on_tri(Vector(p), *map(Vector, P[t]))
                                                 - Vector(p)).length, 3), -topo.area[t]))
            a, b, c = P[t]
            m = np.stack([b - a, c - a], axis=1)
            u = np.linalg.lstsq(m, p - a, rcond=None)[0]
            w = np.array([1 - u.sum(), u[0], u[1]])
            inside = np.clip(w, 0, 1)
            cache[v] = (w, inside / inside.sum(), t)
        # Треугольники нулевой площади не выбрасывать: они держат стык на прямой кромке.
        prims.append(soup.prim[best])
        for k in soup.a:
            if k == "POSITION":
                out[k].append(x)
                continue
            rows = []
            for v in tri:
                w, inside, t = cache[v]
                if k == "TEXCOORD_0":
                    rows.append(w @ soup.a[k][t])
                elif k in ("NORMAL", "TANGENT"):
                    rows.append(soup.a[k][best, 0])
                else:
                    rows.append(inside @ soup.a[k][t])
            out[k].append(np.array(rows))
    ob.evaluated_get(graph).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(mesh)
    for n in range(len(prims)):
        v = out["POSITION"][n]
        face_normal = np.cross(v[1] - v[0], v[2] - v[0])
        source_normal = out["NORMAL"][n][0]
        size = np.linalg.norm(face_normal)
        face_normal = face_normal / size if size > 1e-9 else source_normal
        if "TANGENT" in out:
            for i in range(3):
                out["TANGENT"][n][i, :3] = turn(out["TANGENT"][n][i, :3], source_normal, face_normal)
        out["NORMAL"][n] = np.repeat(face_normal[None], 3, axis=0)
    return out, prims


def holes(topo, tris, out, reach):
    """Середины открытых кромок после фаски там, где раньше деталь была закрыта."""
    if not out.get("POSITION"):
        return []
    P = np.array(out["POSITION"])
    _, vid = np.unique(np.round(P.reshape(-1, 3) * 20000), axis=0, return_inverse=True)
    count, ends = defaultdict(int), {}
    for tri, ids in enumerate(vid.reshape(-1, 3).tolist()):
        if len(set(ids)) < 3:
            continue
        for i in range(3):
            e = tuple(sorted((ids[i], ids[(i + 1) % 3])))
            count[e] += 1
            ends[e] = (P[tri, i], P[tri, (i + 1) % 3])
    before = []
    for (a, b), users in topo.edges.items():
        if len(users) == 1 and users[0] in tris:
            before.append((topo.points[a], topo.points[b]))
    bad = []
    # Скос только срезает: вершина за габаритом детали — вылет.
    own = np.array([topo.points[v] for t in tris for v in topo.vid[t].tolist()])
    out_of = ((P.reshape(-1, 3) < own.min(0) - 0.001) | (P.reshape(-1, 3) > own.max(0) + 0.001)).any(1)
    bad += [(x, x) for x in P.reshape(-1, 3)[out_of]]
    for e, n in count.items():
        a, b = ends[e]
        if n != 1 or np.linalg.norm(b - a) < 0.002:
            continue
        m = (a + b) / 2
        if not any(np.linalg.norm(m - p - (q - p) * min(1, max(0, (m - p) @ (q - p) / ((q - p) @ (q - p))))) < reach
                   for p, q in before):
            bad.append((a, b))
    return bad


def turn(vector, a, b):
    """Повернуть касательную вместе с нормалью a → b по кратчайшему пути."""
    axis, cos = np.cross(a, b), float(a @ b)
    if cos < -0.99:
        return vector
    return vector * cos + np.cross(axis, vector) + axis * (axis @ vector) / (1 + cos)


def near(chain, topo, holes_found, reach=0.08):
    for a, b in chain["edges"]:
        p, q = topo.points[a], topo.points[b]
        d = q - p
        for x, y in holes_found:
            for m in (x, y, (x + y) / 2):
                if np.linalg.norm(m - p - d * min(1, max(0, (m - p) @ d / (d @ d)))) < reach:
                    return True
    return False


def idle(chains, out):
    """Рёбра, которые после фаски остались на поверхности, то есть не срезаны."""
    P = out["POSITION"]
    bvh = BVHTree.FromPolygons([tuple(x) for t in P for x in t],
                               [(3 * n, 3 * n + 1, 3 * n + 2) for n in range(len(P))])
    lost = []
    for c in chains:
        hit = [bvh.find_nearest(Vector((c["mid"][n])))[3] < 0.25 * c["radius"] for n in range(len(c["edges"]))]
        if all(hit):
            lost.append(c)
    return lost


def apply_bevels(soup, topo, chosen):
    by_part = defaultdict(list)
    for c in chosen:
        by_part[c["part"]].append(c)
    members = defaultdict(list)
    for t, p in enumerate(topo.part.tolist()):
        members[p].append(t)
    done, dropped = {}, []
    for part, cs in by_part.items():
        tris = set(members[part])
        while cs:
            out, ids = bevel(soup, topo, members[part], cs)
            found = holes(topo, tris, out, 1.6 * max(c["radius"] for c in cs))
            if not found:
                done[part] = out, ids
                dropped += idle(cs, out)
                break
            keep = [c for c in cs if not near(c, topo, found)]
            if len(keep) == len(cs):
                keep = []
            dropped += [c for c in cs if c not in keep]
            cs = keep
    pieces = {k: [] for k in soup.a}
    prims = []
    start = 0
    part_list = topo.part.tolist()
    emitted = set()
    for t in range(len(part_list) + 1):
        if t == len(part_list) or part_list[t] in done:
            for k in pieces:
                pieces[k].append(soup.a[k][start:t])
            prims.extend(soup.prim[start:t].tolist())
            start = t + 1
            if t < len(part_list) and part_list[t] not in emitted:
                emitted.add(part_list[t])
                out, ids = done[part_list[t]]
                if ids:
                    for k in pieces:
                        pieces[k].append(np.array(out[k]))
                    prims.extend(ids)
    soup.a = {k: np.concatenate(v) for k, v in pieces.items()}
    soup.prim = np.array(prims)
    return dropped


def corners(topo, chosen, matrix):
    """Свободные вертикальные углы бута: место в плане, две наружные нормали и высоты."""
    found = {}
    for c in chosen:
        if c["name"] != "Rubble":
            continue
        for a, b in c["edges"]:
            p, q = topo.points[a], topo.points[b]
            d = matrix[:3, :3] @ (q - p)
            if abs(d[1]) < 0.97 * np.linalg.norm(d):
                continue
            s, t = topo.edges[(a, b)][:2]
            n1, n2 = topo.normal[s], topo.normal[t]
            # Только прямые углы: на скошенных камень повис бы в воздухе.
            if abs(n1 @ n2) > 0.2:
                continue
            key = (round(float(p[0]) * 20), round(float(p[2]) * 20))
            entry = found.setdefault(key, [p.copy(), n1, n2, [], s])
            entry[3].append(sorted((float(p[1]), float(q[1]))))
    out = []
    for point, n1, n2, spans, tri in found.values():
        spans.sort()
        merged = [spans[0]]
        for low, high in spans[1:]:
            if low <= merged[-1][1] + 0.02:
                merged[-1][1] = max(merged[-1][1], high)
            else:
                merged.append([low, high])
        out += [(point, n1, n2, low, high, tri) for low, high in merged if high - low > 1.0]
    return out


def sample(soup, source, tri):
    """Треугольник того же материала после фаски, ближайший к исходному."""
    position, prim = source[0]["POSITION"][tri].mean(0), source[1][tri]
    same = np.nonzero(soup.prim == prim)[0]
    distance = np.linalg.norm(soup.a["POSITION"][same].mean(1) - position, axis=1)
    return int(same[np.argmin(distance)])


def quoins(soup, lines, room):
    """Отдельные камни, выступающие из угла на 1…3 см: угол перестаёт быть линейкой."""
    added = {k: [] for k in soup.a}
    prims = []
    up = np.array((0.0, 1.0, 0.0))
    for point, n1, n2, low, high, tri in lines:
        y = low + 0.05 + 0.3 * seeded(point + 3)
        n = 0
        while y < min(high, low + QUOIN_REACH):
            at = point * (1, 0, 1) + (0, y, 0)
            r = [seeded(at + k) for k in range(12)]
            tall, out = 0.15 + 0.11 * r[0], 0.008 + 0.012 * r[1]
            # Перевязка: то длинный бок на одной стене, то на другой.
            w1, w2 = (0.30 + 0.14 * r[2], 0.17 + 0.09 * r[3])
            if n % 2:
                w1, w2 = w2, w1
            n += 1
            y_next = y + tall + 0.35 + 1.1 * r[4]
            if y + tall > high - 0.05 or len(prims) + 24 > room:
                break
            t1, t2 = -n2, -n1
            side = 0.055

            def ring(height, depth):
                """depth 0 — в толще стены, 1 — наружное лицо камня."""
                o = -out * depth + 0.008 * (1 - depth)
                inset = 0.0 if depth else -side
                plan = [(w1 - inset, o), (-out * depth + 0.02 + 0.035 * (1 - depth), o),
                        (o, -out * depth + 0.02 + 0.035 * (1 - depth)), (o, w2 - inset)]
                pts = []
                for k, (a, b) in enumerate(plan):
                    jitter = 0.012 * (seeded(at + k + height) - 0.5) * depth
                    pts.append((at + t1 * (a + jitter) + t2 * (b + jitter) + up * (height + jitter), a - b))
                return pts

            rings = [ring(0.0, 0), ring(side, 1), ring(tall - side, 1), ring(tall, 0)]
            for low_ring, high_ring in zip(rings, rings[1:]):
                for k in range(3):
                    quad = [low_ring[k], low_ring[k + 1], high_ring[k + 1], high_ring[k]]
                    for ids in ((0, 1, 2), (0, 2, 3)):
                        x = np.array([quad[i][0] for i in ids])
                        uv = np.array([(quad[i][1], quad[i][0][1]) for i in ids])
                        normal = np.cross(x[1] - x[0], x[2] - x[0])
                        # Наружу: от оси камня в толще стены.
                        if normal @ (x.mean(0) - (at + t1 * 0.08 + t2 * 0.08 + up * tall / 2)) < 0:
                            x, uv = x[::-1].copy(), uv[::-1].copy()
                            normal = -normal
                        length = np.linalg.norm(normal)
                        if length < 1e-9:
                            continue
                        normal /= length
                        along = np.cross(up, normal)
                        if np.linalg.norm(along) < 1e-3:
                            along = t1.copy()
                        along /= np.linalg.norm(along)
                        for k_ in added:
                            if k_ == "POSITION":
                                added[k_].append(x)
                            elif k_ == "NORMAL":
                                added[k_].append(np.tile(normal, (3, 1)))
                            elif k_ == "TANGENT":
                                added[k_].append(np.tile(np.append(along, 1.0), (3, 1)))
                            elif k_ == "TEXCOORD_0":
                                added[k_].append(uv)
                            else:
                                added[k_].append(soup.a[k_][tri].copy())
                        prims.append(soup.prim[tri])
            y = y_next
    if prims:
        soup.a = {k: np.concatenate([v, np.array(added[k])]) for k, v in soup.a.items()}
        soup.prim = np.concatenate([soup.prim, np.array(prims)])
    return len(prims)


def smooth(soup):
    """Крупные грани остаются плоскими, узкая фаска получает нормали соседей."""
    topo = Topology(soup)
    thick = topo.thickness()
    strip = {}
    for f in topo.faces:
        name = soup.material[soup.prim[f]]
        limit = RADII.get(name, (0, 0, 0, 0))[2] * 1.5
        if name == "Iron":
            limit = 0.02
        strip[f] = thick[f] <= limit
    soft = set()
    for edge, tris in topo.edges.items():
        if len(tris) != 2:
            continue
        s, t = tris
        fs, ft = topo.face[s], topo.face[t]
        cos = topo.normal[s] @ topo.normal[t]
        if fs == ft or (cos > 0.34 and (strip[fs] or strip[ft])):
            soft.add(edge)
    incident = defaultdict(list)
    for t, ids in enumerate(topo.vid.tolist()):
        if topo.valid[t]:
            for i, v in enumerate(ids):
                incident[v].append((t, i))
    normals = soup.a["NORMAL"].copy()
    changed = np.zeros(normals.shape[:2], bool)
    for v, corners in incident.items():
        group = {t: t for t, _ in corners}

        def root(t):
            while group[t] != t:
                group[t] = group[group[t]]
                t = group[t]
            return t

        seen = {}
        for t, _ in corners:
            for w in topo.vid[t].tolist():
                if w == v:
                    continue
                edge = (v, w) if v < w else (w, v)
                if edge not in soft:
                    continue
                if edge in seen:
                    group[root(t)] = root(seen[edge])
                else:
                    seen[edge] = t
        fans = defaultdict(list)
        for t, i in corners:
            fans[root(t)].append((t, i))
        for fan in fans.values():
            if len({topo.face[t] for t, _ in fan}) < 2:
                continue
            for t, i in fan:
                if not strip[topo.face[t]]:
                    continue
                # Только соседи, смотрящие почти туда же: иначе на углу полоса берёт нормаль чужой грани.
                close = [u for u, _ in fan if topo.normal[u] @ topo.normal[t] > 0.5]
                base = [u for u in close if not strip[topo.face[u]]] or close
                n = (topo.normal[base] * topo.area[base][:, None]).sum(0)
                length = np.linalg.norm(n)
                if length > 1e-12:
                    normals[t, i] = n / length
                    changed[t, i] = True
    tangent = soup.a.get("TANGENT")
    if tangent is not None:
        # Касательная плоской грани постоянна; поворачиваем её под новую нормаль.
        flat = np.abs((normals * tangent[:, :, :3]).sum(2)) > 1e-5
        for t, i in zip(*np.nonzero(changed | flat)):
            n = normals[t, i]
            v = tangent[t, i, :3]
            if changed[t, i]:
                v = turn(v, topo.normal[t], n)
            v = v - n * (n @ v)
            if np.linalg.norm(v) < 1e-4:
                v = np.cross(n, (0, 1, 0) if abs(n[1]) < 0.9 else (1, 0, 0))
            tangent[t, i, :3] = v / np.linalg.norm(v)
            if tangent[t, i, 3] == 0:
                tangent[t, i, 3] = 1
    soup.a["NORMAL"] = normals
    return int(changed.sum())


def main():
    args = arguments(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    glb = Glb(args.source)
    doc = glb.doc
    if doc["asset"].get("extras", {}).get("kanten"):
        if args.source.resolve() != args.target.resolve():
            shutil.copyfile(args.source, args.target)
        print(f"kanten: {args.source.name} уже обработан, файл не меняется")
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world = matrices(doc)
    nodes = [(i, n, level(n)) for i, n in enumerate(doc["nodes"]) if i in world]
    soups = {}
    for i, node, lod in nodes:
        if lod in (0, 1):
            mesh = node["mesh"]
            if mesh not in soups:
                soups[mesh] = (Soup(glb, doc["meshes"][mesh]), lod, i)
    lod0 = [(m, s, i) for m, (s, lod, i) in soups.items() if lod == 0]
    before = {m: len(s.prim) for m, (s, _, _) in soups.items()}
    plot = [json.loads(n["extras"]["plot"]) for n in doc["nodes"] if "plot" in n.get("extras", {})]
    budget = args.budget or (15000 if plot and plot[0].get("kind") == "house" else 60000)
    report = dict(source=args.source.name, lod0_before=sum(before[m] for m, _, _ in lod0), models={})
    for m, soup, i in lod0:
        if args.normals_only or args.straight:
            break
        if args.band_only:
            report["joints"] = kanten_joints.apply(soup, 0.0)
            continue
        plain = {k: v.copy() for k, v in soup.a.items()}, soup.prim.copy()
        amount = kanten_joints.overhang(args.year)
        for number, tier in enumerate(kanten_joints.TIERS, 1):
            soup.a, soup.prim = {k: v.copy() for k, v in plain[0].items()}, plain[1].copy()
            joints = kanten_joints.apply(soup, amount, tier)
            report["joints"] = dict(joints, overhang_m=round(amount, 4), tier=number)
            if sum(len(s.prim) for _, s, _ in lod0) <= budget:
                break
        else:
            # Волна не помещается ни на какой ступени: только разметка пояса, без новых треугольников.
            soup.a, soup.prim = plain
            report["joints"] = dict(kanten_joints.apply(soup, 0.0), overhang_m=0, tier=0)
    total = sum(len(s.prim) for _, s, _ in lod0)
    if not (args.normals_only or args.band_only) and lod0:
        report["budget"] = budget
        verts, faces, owner = [], [], []
        topos = {}
        for m, soup, i in lod0:
            topos[m] = Topology(soup)
            P = soup.a["POSITION"].reshape(-1, 3)
            P = P @ world[i][:3, :3].T + world[i][:3, 3]
            start = len(verts)
            verts += [tuple(p) for p in P]
            for t in range(len(soup.prim)):
                if topos[m].valid[t]:
                    faces.append((start + 3 * t, start + 3 * t + 1, start + 3 * t + 2))
                    owner.append((m, topos[m].part[t]))
        others = (BVHTree.FromPolygons(verts, faces), owner)
        pool = []
        for m, soup, i in lod0:
            found, skipped = candidates(soup, topos[m], m, others, world[i])
            pool += [(c, m) for c in found]
            report.setdefault("skipped_m", {}).update({k: round(v, 1) for k, v in skipped.items()})
        pool.sort(key=lambda x: (-x[0]["score"], x[0]["edges"][0]))
        spare = budget - total
        limit = spare / 1.0
        original = {m: (dict(s.a), s.prim.copy()) for m, s, _ in lod0}
        while True:
            chosen, cost = [], 0.0
            for c, m in pool:
                price = 2.6 * len(c["edges"]) + 1.5
                if cost + price <= limit:
                    chosen.append((c, m))
                    cost += price
            dropped = []
            for m, soup, _ in lod0:
                soup.a, soup.prim = dict(original[m][0]), original[m][1].copy()
                mine = [c for c, k in chosen if k == m]
                if mine:
                    dropped += apply_bevels(soup, topos[m], mine)
            after = sum(len(s.prim) for _, s, _ in lod0)
            print(f"kanten: выбрано {len(chosen)} из {len(pool)} цепочек, треугольников {after} из {budget}")
            if after <= budget or not chosen:
                break
            limit *= 0.97 * spare / max(after - total, 1)
        report["quoin_triangles"] = 0
        for m, soup, i in lod0:
            mine = [c for c, k in chosen if k == m]
            room = budget - sum(len(s.prim) for _, s, _ in lod0)
            lines = corners(topos[m], mine, world[i])
            # Номер треугольника-образца берётся из исходной разметки, поэтому атрибуты — по месту и материалу.
            source = original[m]
            added = quoins(soup, [(p, a, b, lo, hi, sample(soup, source, tri)) for p, a, b, lo, hi, tri in lines], room)
            report["quoin_triangles"] += added
        lengths = defaultdict(float)
        left = defaultdict(float)
        picked = {id(c) for c, _ in chosen} - {id(c) for c in dropped}
        report["dropped_after_check_m"] = round(sum(c["length"] for c in dropped), 1)
        for c, _ in pool:
            (lengths if id(c) in picked else left)[c["name"]] += c["length"]
        report["bevelled_m"] = {k: round(v, 1) for k, v in sorted(lengths.items())}
        report["not_bevelled_m"] = {k: round(v, 1) for k, v in sorted(left.items())}
    for m, (soup, lod, i) in soups.items():
        if args.band_only and lod:
            continue
        changed = 0 if args.band_only else smooth(soup)
        soup.write()
        report["models"][doc["nodes"][i]["name"]] = dict(
            triangles=[before[m], len(soup.prim)], corners_smoothed=changed,
            vertices=[0, sum(doc["accessors"][p["attributes"]["POSITION"]]["count"]
                             for p in doc["meshes"][m]["primitives"])],
            surfaces=len(doc["meshes"][m]["primitives"]))
    old = Glb(args.source)
    for i, node, lod in nodes:
        if node.get("name") in report["models"]:
            report["models"][node["name"]]["vertices"][0] = sum(
                old.doc["accessors"][p["attributes"]["POSITION"]]["count"]
                for p in old.doc["meshes"][node["mesh"]]["primitives"])
    doc["asset"].setdefault("extras", {})["kanten"] = VERSION
    glb.write(args.target)
    report["bytes"] = [args.source.stat().st_size, args.target.stat().st_size]
    print("kanten:", json.dumps(report, ensure_ascii=False))
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
