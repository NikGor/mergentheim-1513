"""Собрать учебную стену с листов 03 и 07 в чистой фоновой сессии Blender."""

import argparse
import sys
from math import cos, radians, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Новый файл .blend")
    parser.add_argument("--angle", type=float, default=38, help="Раскрытие двери в градусах")
    parser.add_argument("--render", type=Path, help="Дополнительный кадр .jpg")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath:
        parser.error("Нужен отдельный процесс blender -b --factory-startup без открытого файла")
    if not 0 <= args.angle <= 90:
        parser.error("Укажи угол от 0 до 90 градусов")
    for path, suffix in [(args.output, ".blend"), (args.render, ".jpg")]:
        if path and (path.suffix != suffix or path.exists() or not path.parent.is_dir()):
            parser.error(f"Укажи свободный путь к {suffix} в существующей папке. Получен {path}")
    return args


def group(name):
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    return collection


def material(name, color):
    mat = bpy.data.materials.new("MAT_" + name)
    mat.diffuse_color = (*color, 1)
    if mat.node_tree is None:
        mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = 0.78
    return mat


def mesh(part, vertices, faces, mat, collection, bevel=0.003):
    data = bpy.data.meshes.new(part)
    data.from_pydata(vertices, [], faces)
    data.update()
    assert not data.validate(), part
    obj = bpy.data.objects.new("SM_Lesson_" + part, data)
    collection.objects.link(obj)
    data.materials.append(mat)
    if collection == leaf:
        # Вершины полотна заданы относительно вертикальной оси, остальные в метрах дома.
        obj.parent = pivot
    if bevel:
        mod = obj.modifiers.new("Edge", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
    return obj


def area(points):
    return sum(a * d - b * c for (a, b), (c, d) in zip(points, points[1:] + points[:1])) / 2


def prism(part, points, front, back, mat, collection, bevel=0.003):
    """Замкнутый многоугольник в XZ, выдавленный в сторону двора."""
    assert back > front and abs(area(points)) > 1e-8, part
    if area(points) < 0:
        points = points[::-1]
    n = len(points)
    rings = [(front, points)]
    if part == "Panel":
        # Только для выпуклых полей урока. Скрытый припуск соответствует
        # пазу глубиной 5 мм. На лицах контур рамы остаётся точным.
        outer = []
        for i, vertex in enumerate(points):
            a = (Vector(vertex) - Vector(points[i - 1])).normalized()
            b = (Vector(points[(i + 1) % n]) - Vector(vertex)).normalized()
            bisector = (a + b) * (0.005 / (1 + a.dot(b)))
            outer.append((vertex[0] + bisector.y, vertex[1] - bisector.x))
        rings.extend([(0.08, points), (0.08, outer), (0.12, outer), (0.12, points)])
        bevel = 0.0006
    rings.append((back, points))
    corners = [(x, y, z) for y, contour in rings for x, z in contour]
    faces = [list(range(n)), list(reversed(range(len(corners) - n, len(corners))))]
    for offset in range(0, len(corners) - n, n):
        for k in range(n):
            i, j = offset + k, offset + (k + 1) % n
            faces.append((j, i, i + n, j + n))
    obj = mesh(part, corners, faces, mat, collection, bevel)
    if part == "Panel":
        # Здесь порядок фиксирован. В генераторе дома используй постоянный ID ячейки.
        index = len(collection.objects)
        angle = radians(index * 47)
        uv = obj.data.uv_layers.new(name="UVMap")
        for face in obj.data.polygons:
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            for loop in face.loop_indices:
                x, y, z = corners[obj.data.loops[loop].vertex_index]
                u, v = ((y, z), (x, z), (x, y))[axis]
                uv.data[loop].uv = (
                    u * cos(angle) - v * sin(angle) + 0.37 * index,
                    u * sin(angle) + v * cos(angle) + 0.19 * index,
                )
    return obj


def box(part, x0, x1, z0, z1, mat, collection, y0=0, y1=0.2, bevel=0.003):
    assert x1 > x0 and z1 > z0, part
    return prism(part, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, mat, collection, bevel)


def pin(part, x, y, z0, z1, r, collection, bore=0):
    """Сплошной палец или цилиндрическое ушко со сквозным отверстием."""
    n = 20
    vertices, faces = [], []
    for radius in [r, bore] if bore else [r]:
        for z in [z0, z1]:
            for i in range(n):
                t = i * tau / n
                vertices.append((x + radius * cos(t), y + radius * sin(t), z))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        if bore:
            faces.extend(
                [
                    (2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j),
                    (i, 2 * n + i, 2 * n + j, j),
                    (n + j, 3 * n + j, 3 * n + i, n + i),
                ]
            )
    if not bore:
        faces.extend([list(reversed(range(n))), list(range(n, 2 * n))])
    return mesh(part, vertices, faces, iron, collection, 0.0005)


def frame_and_fill():
    for lo, hi in [(-3, 0.10), (1.35, 3)]:
        box("Base", lo, hi, -0.32, 0.12, stone, base, -0.045, 0.25, 0.008)
        box("Sill", lo, hi, 0.12, 0.30, oak, frame)
    box("Threshold", 0.10, 1.35, -0.32, 0, stone, base, -0.09, 0.25, 0.008)
    for x in [-2.90, -1.45, 0, 1.45, 2.90]:
        box("Post", x - 0.1, x + 0.1, 0.30, 2.50, oak, frame)
    box("Plate", -3, 3, 2.50, 2.70, oak, frame)
    for z in [0.84, 1.98]:
        box("Rail", -1.35, -0.10, z, z + 0.14, oak, frame)
    box("Lintel", 0.10, 1.35, 2.10, 2.26, oak, frame)
    for lo, hi in [(0.30, 0.84), (2.12, 2.50)]:
        box("Panel", -1.35, -0.10, lo, hi, lime, fill, 0.004, 0.192)
    box("Panel", 0.10, 1.35, 2.26, 2.50, lime, fill, 0.004, 0.192)

    # Одни и те же ребра задают обе грани раскоса и контуры соседних полей.
    for sign in (-1, 1):
        a, b = (sign * 2.8, 2.033), (sign * 2.8, 2.327)
        c, d = (sign * 1.86, 0.30), (sign * 1.70, 0.30)
        brace = [a, b, d, c]
        low = [(sign * 2.8, 0.30), a, c]
        high = [b, (sign * 2.8, 2.50), (sign * 1.55, 2.50), (sign * 1.55, 0.30), d]
        assert abs(sum(abs(area(poly)) for poly in [brace, low, high]) - 1.25 * 2.2) < 1e-7
        prism("Brace", brace, 0, 0.20, oak, frame)
        for points in [low, high]:
            prism("Panel", points, 0.004, 0.192, lime, fill)


def openings():
    # Неподвижный оконный переплёт. Просветы оставлены пустыми для осмотра с двух сторон.
    box("Mullion", -0.76, -0.69, 0.98, 1.98, oak, frame, 0.062, 0.157)
    for lo, hi in [(-1.35, -0.76), (-0.69, -0.10)]:
        box("Transom", lo, hi, 1.62, 1.68, oak, frame, 0.062, 0.157)
    # Четверть набрана с улицы. Полотно отходит от упоров в дом (+Y).
    for x in (0.10, 1.32):
        box("Stop", x, x + 0.03, 0, 2.07, oak, frame, 0.063, 0.095, 0.001)
    box("HeadStop", 0.10, 1.35, 2.07, 2.10, oak, frame, 0.063, 0.095, 0.001)
    for j in range(7):
        x = 0.002 + j * 1.226 / 7
        box("Board", x, x + 1.226 / 7 - 0.001, 0.014, 2.086, board, leaf, -0.126, -0.076, 0.0015)
        if j:
            # Вставная рейка внутри кромок соседних досок. Движется вместе с полотном.
            box("Spline", x - 0.006, x + 0.005, 0.014, 2.086, board, leaf, -0.106, -0.096, 0.0004)
    for z in [0.38, 1.76]:
        box("Batten", 0.012, 1.216, z - 0.062, z + 0.062, oak, leaf, -0.076, -0.040)
        box("Hook", 0.040, 0.122, z - 0.048, z - 0.026, iron, frame, 0.200, 0.232, 0.001)
        pin("Pin", 0.11, 0.221, z - 0.026, z + 0.043, 0.008, frame)
        pin("Eye", 0, 0, z - 0.026, z + 0.026, 0.016, leaf, 0.009)
        box("Neck", 0.011, 0.036, z - 0.023, z + 0.023, iron, leaf, -0.032, 0.004, 0.001)
        box("Strap", 0.033, 0.82, z - 0.023, z + 0.023, iron, leaf, -0.040, -0.032, 0.001)
    box("Grip", 1.109, 1.15, 0.975, 1.116, iron, leaf, -0.176, -0.126)


def check_swing():
    """Проверка внешнего контура всех досок по отношению к коробке."""
    clearance = 1.25
    boards = [o for o in leaf.objects if o.name.startswith("SM_Lesson_Board")]
    assert len(boards) == 7
    for degree in range(91):
        pivot.rotation_euler.z = radians(degree)
        bpy.context.view_layer.update()
        for o in boards:
            for v in o.data.vertices:
                x, _y, z = o.matrix_world @ v.co
                clearance = min(clearance, x - 0.10, 1.35 - x, z, 2.1 - z)
        assert clearance > 0, f"Доска вышла за расчётные границы на угле {degree}°"
    print(f"Доски, 0…90°, запас до плоскостей коробки ≥ {1000 * clearance:.2f} мм")
    pivot.rotation_euler.z = radians(args.angle)
    bpy.context.view_layer.update()


def studio():
    rig = group("Studio")
    light = bpy.data.lights.new("Softbox", "AREA")
    lamp = bpy.data.objects.new("Light", light)
    rig.objects.link(lamp)
    lamp.location = (-3.8, -4.5, 6.4)
    lamp.rotation_euler = (Vector((0, 0, 1.25)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
    light.energy, light.shape, light.size = 780, "DISK", 4
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (0.74, 0.76, 0.76, 1)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Front"))
    rig.objects.link(cam)
    cam.location = (3.4, -12, 4.2)
    cam.rotation_euler = (Vector((0, 0, 1.17)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO", 6.9
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 18
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1500, 860
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    for area_ui in bpy.context.screen.areas:
        if area_ui.type == "VIEW_3D":
            view = area_ui.spaces.active
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False
            view.region_3d.view_perspective = "CAMERA"


args = arguments()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Sky")
scene.unit_settings.system = "METRIC"
base, frame, fill, leaf = (group(n) for n in ("01_Base", "02_Frame", "03_Infill", "04_Door"))
oak = material("Oak_Old", (0.235, 0.121, 0.064))
stone = material("Rubble", (0.29, 0.295, 0.25))
board = material("Board", (0.40, 0.222, 0.103))
lime = material("Lime", (0.77, 0.659, 0.455))
iron = material("Iron", (0.042, 0.051, 0.056))
pivot = bpy.data.objects.new("DoorAxis", None)
leaf.objects.link(pivot)
pivot.location = (0.11, 0.221, 0)
pivot.empty_display_size = 0.08
frame_and_fill()
openings()
check_swing()
studio()
bpy.context.view_layer.objects.active = pivot
pivot.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()), compress=True)
if args.render:
    scene.render.filepath = str(args.render.resolve())
    bpy.ops.render.render(write_still=True)
