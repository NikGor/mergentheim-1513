"""Проверка исходника в Blender. Вызывается из tools/export_to_game.py."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
LIMITS = {
    "house": ((15000, 3000, 450), (8, 5, 3)),
    "special": ((60000, 12000, 1200), (12, 8, 4)),
    "wall": ((500, 100, 12), (6, 4, 2)),
}
for key in ("gate", "tower", "bridge", "complex", "terrain"):
    LIMITS[key] = LIMITS["special"]
for key in ("prop", "tree"):
    LIMITS[key] = LIMITS["house"]
KNOWN = json.loads((ROOT / "art/materials/palette.json").read_text())["materials"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_surface(obj):
    m = obj.data
    wear = m.color_attributes.active_color
    require(wear and wear.name == "Wear" and wear.data_type == "FLOAT_COLOR" and wear.domain == "CORNER",
            f"{obj.name}: нужен активный Wear, FLOAT_COLOR, CORNER")
    values = np.empty(4 * len(wear.data), np.float32)
    wear.data.foreach_get("color", values)
    require(len(values) and np.all((values >= 0) & (values <= 1)), f"{obj.name}: Wear вне [0,1]")
    require(m.uv_layers.active, f"{obj.name}: нет UV")
    for mat in m.materials:
        require(mat and mat.name in KNOWN, f"{obj.name}: неизвестный материал {mat and mat.name}")


def bounds(objects):
    points = np.array([v.co[:] for obj in objects for v in obj.data.vertices])
    require(len(points) and np.all(np.isfinite(points)), "Пустая сетка или неверные координаты")
    return points.min(axis=0), points.max(axis=0)


def keep_uv(mesh):
    """Метровая развёртка идёт первой. Piece передаёт одинаковые значения на всех углах детали."""
    layers = mesh.uv_layers
    active = layers.active.name
    require(active != "Piece", f"{mesh.name}: для касательных активной нужна метровая развёртка")
    for name in list(layers.keys()):
        if name not in (active,"Piece"):
            layers.remove(layers[name])
    require(layers[0].name == active, f"{mesh.name}: Piece должен быть вторым")
    layers[0].name = "UVMap"
    layers.active_index = 0
    layers[0].active_render = True
    if "Piece" in layers:
        uv = np.empty((len(mesh.loops),2),np.float32)
        layers["Piece"].data.foreach_get("uv",uv.ravel())
        u,v = uv.T
        band = ((v>=2)&(v<3)) | ((v>=4)&(v<5))
        exposed = ((v>=6)&(v<7)) | ((v>=8)&(v<9))
        if exposed.any():
            # Только наружный дуб получает степень выветривания из Wear.A.
            oak = np.array([m.name in ("MAT_Oak_Old","MAT_Oak_Fresh") for m in mesh.materials])
            slots = np.empty(len(mesh.polygons), np.int32)
            lengths = np.empty_like(slots)
            mesh.polygons.foreach_get("material_index", slots)
            mesh.polygons.foreach_get("loop_total", lengths)
            band |= exposed & np.repeat(oak[slots], lengths)
        valid = ((u==0)&(v==0)) | ((u>=.69-1e-6)&(u<=1.23+1e-6)&band)
        require(valid.all(),f"{mesh.name}: проверь тон и сдвиг Piece")


def triangulate(mesh):
    # Blender 5.3 не запишет касательные всего меша при единственном n-угольнике.
    if any(len(p.vertices) > 4 for p in mesh.polygons):
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts)>4])
        bm.to_mesh(mesh)
        bm.free()


def collision_uv(mesh):
    # Неокрашенному COL без UV даём проекцию по граням. Визуальные UV и Wear не меняем.
    if not mesh.uv_layers:
        layer = mesh.uv_layers.new()
        for face in mesh.polygons:
            u = face.normal.orthogonal().normalized()
            v = face.normal.cross(u)
            for i in face.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                layer.data[i].uv = p.dot(u), p.dot(v)


def fill_budget(mesh, triangles, slots):
    """Только для измерения предела на копии каменной секции и ворот из run.py."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    # Деление треугольника на три не меняет ни силуэт, ни покрытие пикселей.
    while triangles - len(bm.faces) >= 2:
        faces = sorted(bm.faces, key=lambda f: -f.calc_area())
        bmesh.ops.poke(bm, faces=faces[:(triangles-len(faces))//2])
    bm.to_mesh(mesh)
    bm.free()
    unused = sorted(set(KNOWN) - {m.name for m in mesh.materials})
    for _ in range(slots - len(mesh.materials)):
        key = unused.pop()
        mesh.materials.append(bpy.data.materials.get(key) or bpy.data.materials.new(key))
        common = Counter(p.material_index for p in mesh.polygons).most_common(1)[0][0]
        faces = [p for p in mesh.polygons if p.material_index == common]
        for p in faces[::4]:
            p.material_index = len(mesh.materials)-1


def verify_collision(collision, spec):
    faces = collision.data.polygons
    edges = Counter(edge for p in faces for edge in p.edge_keys)
    open_surface = spec["kind"] == "terrain"
    allowed = {1,2} if open_surface else {2}
    require(edges and set(edges.values()) <= allowed and min(p.area for p in faces) > 1e-8,
            "Коллизия должна быть замкнутой без вырожденных граней" if not open_surface
            else "В поверхности земли вырожденная грань или неманифолдное ребро")
    triangles = len(collision.data.loop_triangles)
    require(open_surface or triangles <= 512, f"Упростить коллизию, сейчас {triangles} треугольников")
    a,b = bounds([collision])
    require(spec["kind"] not in ("house","special","tower","gate") or
            (abs(a[0]+b[0]) < .2 and abs(a[1]) < .15 and a[2] <= .05 and b[2] > 1.8
            and min(b[:2]-a[:2]) > .2), "Привязка COL: середина фасада при Y=0, пол Z=0")
    spec.update(width=float(b[0]-a[0]), depth=float(b[1]-a[1]))
    return triangles


def main():
    out, config = sys.argv[-2:]
    spec = json.loads(config)
    name = spec.pop("asset")
    if "scene" in spec:
        bpy.context.window.scene = bpy.data.scenes[spec.pop("scene")]
    scene = bpy.context.scene
    if "frame" in spec:
        scene.frame_set(spec.pop("frame"))
    visual_only = spec.pop("collision",True) is False
    require(not visual_only or spec["kind"]=="prop","Без коллизии допускаются только декоративные предметы")
    col = scene.objects.get("COL_" + name)
    if visual_only:
        require(col is None,"У предмета есть COL, нельзя молча убрать его из игры")
    else:
        require(col and col.type == "MESH", f"Нет коллизии COL_{name}")
    for collection in bpy.data.collections:
        collection.hide_viewport = False
        collection.hide_select = False
    bpy.context.view_layer.update()
    root = col.parent if col else None
    inv = root.matrix_world.inverted() if root else Matrix.Identity(4)
    if root:
        require(root.type == "EMPTY" and all(abs(a-1)<.0001 for a in root.matrix_world.to_scale()),
                "Родитель COL должен быть пустышкой без масштаба")
    require(scene.unit_settings.scale_length == 1, "Нужны метры")
    groups = [[],[],[]]
    anchors = []
    descendants = set(root.children_recursive) if root else None
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith("SM_"+name+"_"):
            m = re.search("_LOD([012])$", ob.name)
            require(m, "Не указан уровень детализации "+ob.name)
            groups[int(m[1])].append(ob)
        if ob.name.startswith("ANCHOR_") and ob.type == "EMPTY" and (not root or ob in descendants):
            anchors.append(ob)
    if spec["kind"] == "terrain":
        require(groups[0] and not any(groups[1:]), "Поверхность земли должна иметь один непрерывный LOD0")
        groups = groups[:1]
    elif visual_only:
        require(any(groups),"Нет декоративной сетки")
    else:
        require(all(groups), "Нужны три уровня LOD0, LOD1, LOD2")
    if spec["kind"] == "wall":
        length = sum(float(o.get("length_m",0)) for o in groups[0])
        require(length>0, "У стены нужен length_m вдоль ломаной LOD0")
        spec["length_m"] = length
    expected = set(spec.pop("anchors"))
    require(expected.issubset({o.name for o in anchors}), "Нет якорей "+", ".join(sorted(expected-{o.name for o in anchors})))
    if spec.pop("city",False):
        anchors = [o for o in anchors if o.name in expected]

    # Только в памяти. Снимаем размещение улицы и запекаем модификаторы. Не меняем .blend.
    bpy.ops.object.select_all(action="DESELECT")
    colliders = [col] if col else []
    items = colliders+sum(groups,[])
    hinged = {o for o in items if "swing" in o or "axis" in o or "joint" in o or o.get("kind") in ("door","shutter")}
    if spec.pop("freeze", False):
        hinged.clear()
    if "moving_part" in spec:
        for index, parts in enumerate(groups):
            segment = f"SM_{name}_{spec['moving_part']}_LOD{index}"
            require(any(o.name == segment for o in parts), "Нет " + segment)
            hinged.update(o for o in parts if o.name == segment)
    graph = bpy.context.evaluated_depsgraph_get()
    local = {o: inv @ o.matrix_world for o in items+anchors}
    evaluated = {o: bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True,
                 depsgraph=graph) for o in items}
    for obj in items+anchors:
        obj.hide_viewport = False
        obj.hide_set(False)
        obj.parent = None
        obj.animation_data_clear()
        obj.select_set(True)
        for key in list(obj.keys()):
            if obj not in hinged or key not in ("axis","rest","swing","kind","joint"):
                del obj[key]
        obj.matrix_world = local[obj]
        if obj in items:
            obj.modifiers.clear()
            obj.data = evaluated[obj]
            if obj not in hinged:
                obj.data.transform(local[obj])
                if local[obj].to_3x3().determinant() < 0:
                    obj.data.flip_normals()
                obj.matrix_world = Matrix.Identity(4)
            if obj != col:
                verify_surface(obj)
                # До объединения именуем активные слои одинаково. Иначе Blender
                # добавляет второй набор координат и заполняет первый нулями.
                if "moving_part" in spec and "Piece" in obj.data.uv_layers:
                    for loop in obj.data.uv_layers["Piece"].data:
                        if loop.uv.x != 0:
                            loop.uv.x = max(.69, min(loop.uv.x, 1.23))
                keep_uv(obj.data)
    if spec["kind"]=="terrain":
        forbidden = {i for i,m in enumerate(col.data.materials) if m and m.name in ("MAT_Water","MAT_Foliage")}
        require(not any(p.material_index in forbidden for p in col.data.polygons),
                "MAT_Water или MAT_Foliage в коллизии земли")
    collision_size = 0
    if col:
        col.data.materials.clear()
        collision_size = verify_collision(col, spec)
        triangulate(col.data)
        collision_uv(col.data)
    tri, slots = LIMITS[spec["kind"]]
    ceiling = spec.pop("ceiling", False)
    factor = length if spec["kind"] == "wall" else 1
    counts = []
    for index, parts in enumerate(groups):
        if not parts:
            counts.append([0,0])
            continue
        total = sum(len(o.data.loop_triangles) for o in parts)
        materials = {m.name for o in parts for m in o.data.materials}
        require(0 < total <= round(tri[index]*factor), f"LOD{index}: превышен бюджет треугольников {total}")
        require(0 < len(materials) <= slots[index], f"LOD{index}: превышен бюджет материалов {len(materials)}")
        static = [o for o in parts if o not in hinged]
        moving = [o for o in parts if o in hinged]
        require(static, "На уровне нужна неподвижная оболочка")
        a,b = bounds(static)
        if spec["kind"] in ("house","special","tower","gate","complex"):
            require(a[2] <= -1.499 and b[2] > 1.8, f"LOD{index}: основание должно доходить до −1,5 м")
        if spec["kind"] in ("tree","prop"):
            require(a[2] <= .05 and b[2] > .01, f"LOD{index}: основание предмета должно касаться пола")
        require(spec["kind"] not in ("house","special","tower","gate") or (abs(a[0]+b[0]) < max(2,spec["width"]*.35)
                and a[1] < .25 and b[1] > spec["depth"]-.4),
                f"LOD{index}: неверная привязка геометрии")
        # Сливаем статику внутри одного дома. У створки остаётся своя ось.
        bpy.ops.object.select_all(action="DESELECT")
        for obj in static:
            obj.select_set(True)
        obj = static[0]
        bpy.context.view_layer.objects.active = obj
        has_piece = any("Piece" in part.data.uv_layers for part in static)
        if len(static) > 1:
            bpy.ops.object.join()
        require(not has_piece or "Piece" in obj.data.uv_layers, f"{name}: Piece потерян при объединении")
        obj.name = f"SM_{name}_LOD{index}"
        if ceiling:
            require(not moving, "Для предельного замера нужна собранная статика")
            fill_budget(obj.data, round(tri[index]*factor), slots[index])
            total = len(obj.data.loop_triangles)
            materials = {m.name for m in obj.data.materials}
            require(0 <= round(tri[index]*factor)-total <= 1 and len(materials)==slots[index],
                    "Не удалось заполнить бюджет")
        groups[index] = [obj]+moving
        for part in groups[index]:
            mesh = part.data
            triangulate(mesh)
            verify_surface(part)
            if "Piece" in mesh.uv_layers:
                require(mesh.uv_layers[1].name=="Piece",f"{part.name}: Piece должен быть вторым")
                part["piece"] = True
        counts.append([total,len(materials)])
    # Передаём координаты внутри GLB. Имя временной коробки не сохраняется.
    print("Треугольники и материалы", counts, "COL", collision_size)
    if col:
        col["plot"] = json.dumps(spec, separators=(",",":"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in colliders+sum(groups,[])+anchors:
        o.select_set(True)
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True, export_materials="VIEWPORT",
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_tangents=True,
        export_yup=True, export_extras=True, export_animations=False, export_cameras=False, export_lights=False)
    require("FINISHED" in result, "GLB не записан")
    return counts


if __name__ == "__main__":
    main()
