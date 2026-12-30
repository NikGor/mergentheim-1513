"""D37. Фасад Blender с улицей по -Y. Измеряется только выбранная видимая геометрия.

blender -b дом.blend --python flush.py -- --object LOD0 --passport дом.json
"""

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
if __name__ == "__main__":
    sys.dont_write_bytecode = True
import wandprofil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--object", default="", help="часть имени видимых мешей одного уровня")
    parser.add_argument("--profile", choices=["A", "B"], default="B")
    parser.add_argument("--passport", type=Path)
    parser.add_argument("--asset", help="имя в списке паспортов, по умолчанию имя blend")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    graph = bpy.context.evaluated_depsgraph_get()
    vertices, faces, materials = [], [], []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.visible_get() or args.object not in obj.name or obj.name.startswith("COL_"):
            continue
        model = obj.evaluated_get(graph)
        mesh = model.data
        start = len(vertices)
        vertices.extend(model.matrix_world @ v.co for v in mesh.vertices)
        for tri in mesh.loop_triangles:
            faces.append(tuple(i + start for i in tri.vertices))
            slot = tri.material_index
            mat = model.material_slots[slot].material if slot < len(model.material_slots) else None
            materials.append(mat.name.lower() if mat else "")
    if not faces:
        raise ValueError("нет видимой геометрии, проверь --object")
    bvh = BVHTree.FromPolygons(vertices, faces, all_triangles=True)

    def hit(x, y, z, distance=2):
        pt, n, index, _ = bvh.ray_cast((x, -z, y), (0, 1, 0), distance)
        if pt is None or -n.y < 0.8:
            return None, ""
        return -pt.y, materials[index]

    lo, hi = np.min(vertices, axis=0), np.max(vertices, axis=0)
    if max(hi - lo) > 120:
        raise ValueError("выдели один дом, ширина больше 120 м")
    step = 0.025
    xs = np.arange(np.ceil(lo[0]/step), np.ceil(hi[0]/step)) * step
    ys = np.arange(np.ceil(lo[2]/step), np.ceil(hi[2]/step)) * step
    kind = np.zeros((len(ys), len(xs)), dtype=int)
    depth = np.zeros_like(kind, dtype=float)
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            d, mat = hit(x, y, -lo[1] + 0.5, hi[1] - lo[1] + 1)
            if d is None:
                continue
            depth[i, j] = d
            if "oak" in mat and "board" not in mat:
                kind[i, j] = 1
            elif any(s in mat for s in ("lime", "clay", "loam", "plaster")) and not ("stone" in mat or "fired" in mat):
                kind[i, j] = 2

    code = 0
    scan = wandprofil.scan(depth, kind, args.profile)
    if scan and scan["count"] >= 40:
        i, j = scan["y"], scan["x"]
        print(f"D37 {args.profile} · переходов {scan['count']} · подъём за 50 мм Q75 {scan['q75']} мм, Q95 {scan['q95']} мм "
              f"· полный профиль {scan['rise']} мм · {scan['reason']} ({xs[j]:.3f}, {-depth[i,j]:.3f}, {ys[i]:.3f})")
        code = int(bool(scan["reason"]))
    elif not args.passport:
        print("Недостаточно переходов дерево → обмазка со стороны −Y")
        return 2
    if args.passport:
        data = wandprofil.passport(args.passport, args.asset or Path(bpy.data.filepath).stem)
        for p in wandprofil.measure(data, args.profile, hit):
            print(f"{p['label']} {p['xyz']} glTF · {p['mm']} мм, цель {p['target']} ± {p['tolerance']} · {p['status']}")
            if p["status"] == "вне профиля":
                code = 1
            elif p["status"] != "замер" and not code:
                code = 2
    else:
        print("Без --passport нет точечного обмера D37 и проверки выноса")
    return code


try:
    sys.exit(main())
except (ValueError, KeyError, TypeError, OSError) as exc:
    print("Не измерено:", exc)
    sys.exit(2)
