"""An orthographic exploded view built from the saved meshes of Ochsengasse 13, v2."""

import argparse
import math
import sys
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from render import device

# Screen directions for moving parts clear of neighbours, in metres.
az = math.radians(42)
el = math.radians(14)
eye = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
right = Vector((math.cos(az), math.sin(az), 0))
up = eye.cross(right)
origin = Vector((0, 6.475, 0))
target = origin + right * 0.25 + up * 25.8
scale = 60.3
WIDTH, HEIGHT = 3360, 4320


def shift(du, dz):
    return right * du + Vector((0, 0, dz))


# This is an analytical separation by function, not an erection sequence.
lower, first, upper, second, loft, spar, tile = 4.5, 8.6, 13.0, 17.4, 21.9, 30.4, 42.1
offset = {
    "01_Stone": shift(0, 0),
    "02_Lower": shift(0, lower),
    "03_Centre": shift(-12.98, first - 0.28),
    "04_Joists": shift(0, first),
    "05_Upper": shift(0, upper),
    "06_Attic_joists": shift(0, second),
    "07_Stool": shift(0, loft),
    "08_Gable": shift(-10.8, loft),
    "09_Rafters": shift(0, spar),
    "10_Boards": shift(13.68, spar + 1.8),
    "11_Cover": shift(0, tile),
    "12_Ridge": shift(0, tile + 1.44),
    "13_Entry": shift(-10.8, lower),
    "14_Gate": shift(11.25, lower),
    "15_Windows": shift(-10.8, upper),
    "16_Daub": shift(11.25, upper),
    "17_Lower_floor": shift(-14.65, 34.3),
    "18_Upper_floor": shift(-14.65, 37.25),
    "19_Garret_floor": shift(-14.65, 40.5),
    "20_Screens": shift(0, 0),
}
# Opening pulls parallel to the normal of the wall, with a vertical correction.
for name in ("08_Gable", "13_Entry", "15_Windows"):
    dx = -offset[name].dot(right)
    distance = dx / math.sin(az)
    offset[name] = Vector((0, -distance, offset[name].z + distance * math.cos(az) * math.tan(el)))
for name in ("14_Gate", "16_Daub"):
    dx = offset[name].dot(right)
    distance = dx / math.cos(az)
    offset[name] = Vector((distance, 0, offset[name].z + distance * math.sin(az) * math.tan(el)))


def islands(bm):
    for v in bm.verts:
        v.tag = False
    for v in bm.verts:
        if v.tag:
            continue
        v.tag = True
        chunk = [v]
        for a in chunk:
            for e in a.link_edges:
                b = e.other_vert(a)
                if not b.tag:
                    b.tag = True
                    chunk.append(b)
        yield chunk


def group_of(name, material, lo, hi):
    x, _y, z = (hi + lo) / 2
    w, d, h = hi - lo
    if material == "MAT_Rubble":
        return "01_Stone"
    if name == "Joists":
        if h > 5:
            return "03_Centre"
        if w > 4 and d > 9:
            return "17_Lower_floor" if z < 4 else "18_Upper_floor" if z < 7 else "19_Garret_floor"
        if w > 6 and h > 0.20:
            return "02_Lower" if z < 4 else "05_Upper"
        return "04_Joists" if z < 4 else "06_Attic_joists"
    if name == "Loft_frames":
        return "20_Screens" if material == "MAT_Lime_on_clay" else "07_Stool"
    if name == "Rafter_pairs":
        if d > 9 and h < 0.42:
            return "10_Boards" if x > 0 else "11_Cover"
        return "09_Rafters"
    if name == "Crown":
        return "12_Ridge" if material == "MAT_Fired_clay" else "09_Rafters"
    if name.startswith(("West_", "East_")):
        if name == "West_Clay":
            return "14_Gate" if z < 2.96 else "16_Daub"
        return "02_Lower" if z < 2.96 else "05_Upper"
    if name in ("Street_bed", "Yard_bed", "Entrance_Jambs", "Yard_door_Jambs", "Gate_bolts"):
        return "02_Lower"
    raise ValueError(name)


def whole(name):
    if name.startswith(("Slope_", "Half_hip")):
        return "11_Cover"
    if name.startswith(("North_gable", "North_Gable", "North_Loft", "Peak")):
        return "08_Gable"
    if name.startswith(("South_gable", "South_Gable", "South_Loft")):
        return "07_Stool"
    if name.startswith(("North_1_Clay", "North_Light")):
        return "15_Windows"
    if name in (
        "North_0_Clay",
        "Lifted_counter_shutter",
        "Shutter_props",
        "Hatch",
        "Entrance_L",
        "Entrance_R",
    ):
        return "13_Entry"
    if name.startswith("West_Gate"):
        return "14_Gate"
    if name.startswith(("South_0", "Yard_door_L", "Yard_door_R", "Yard_light")):
        return "02_Lower"
    if name.startswith(("North_", "South_")):
        return "05_Upper"
    return None


def distribute(obj):
    name = obj.name[3:]
    key = whole(name)
    if key:
        yield key, obj.data
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.index_update()
    groups = defaultdict(set)
    for vs in islands(bm):
        xyz = [obj.matrix_world @ v.co for v in vs]
        lo, hi = [Vector([fn(d) for d in zip(*xyz)]) for fn in (min, max)]
        mat = obj.data.materials[vs[0].link_faces[0].material_index].name
        groups[group_of(name, mat, lo, hi)].update(v.index for v in vs)
    for group, wanted in groups.items():
        subset = bm.copy()
        discard = [v for v in subset.verts if v.index not in wanted]
        bmesh.ops.delete(subset, geom=discard, context="VERTS")
        data = bpy.data.meshes.new(name + "_" + group)
        for mat in obj.data.materials:
            data.materials.append(mat)
        subset.to_mesh(data)
        subset.free()
        data.update()
        yield group, data
    bm.free()


def separate(scene):
    # Keep every island intact. No cuts even on the two erroneous continuous posts.
    holders = {}
    for group, delta in offset.items():
        collection = bpy.data.collections.new(group)
        scene.collection.children.link(collection)
        handle = bpy.data.objects.new("MOVE_" + group, None)
        collection.objects.link(handle)
        handle.empty_display_size = 0.25
        for t, pos in ((1, Vector()), (97, delta)):
            handle.location = pos
            handle.keyframe_insert(data_path="location", frame=t)
        if group == "20_Screens":
            collection.hide_render = collection.hide_viewport = True
        holders[group] = (collection, handle)
    sources = [
        ob
        for ob in scene.objects
        if ob.type == "MESH" and ob.users_collection[0].name[:6] in {f"COL_0{i}" for i in range(1, 6)}
    ]
    parts = []
    for obj in sources:
        matrix = obj.matrix_world.copy()
        for key, data in distribute(obj):
            collection, parent = holders[key]
            part = bpy.data.objects.new(key[:2] + "_" + obj.name[3:], data)
            collection.objects.link(part)
            part.parent = parent
            part.matrix_basis = matrix
            part["source"] = obj.name
            parts.append(part)
        assert sum(len(p.data.vertices) for p in parts if p["source"] == obj.name) == len(
            obj.data.vertices
        ), obj.name
        assert sum(len(p.data.loop_triangles) for p in parts if p["source"] == obj.name) == len(
            obj.data.loop_triangles
        ), obj.name
    assert sum(len(o.data.loop_triangles) for o in parts) == 363248
    for coll in tuple(scene.collection.children):
        if coll.name.startswith("COL_"):
            bpy.data.collections.remove(coll)
    scene.camera = None
    bpy.data.orphans_purge(do_recursive=True)
    for name in holders:
        objects = [o for o in holders[name][0].objects if o.type == "MESH"]
        assert objects, name
        print(name, len(objects), sum(len(o.data.loop_triangles) for o in objects))
    print("MESHES", len(sources), len(parts))
    scene.frame_start = 1
    scene.frame_end = 97
    scene.timeline_markers.new("Assembled", frame=1)
    scene.timeline_markers.new("Exploded", frame=97)
    scene.frame_set(97)
    return parts


def ortho(scene):
    scene.world = bpy.data.worlds.new("Paper")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.80, 0.895, 1, 1)
    bg.inputs[1].default_value = 1.30
    scene.world.color = (0.91, 0.90, 0.86)
    for name, direction, energy, colour in (
        ("Key", (-4, -6, 9), 5.5, (1.0, 0.85, 0.66)),
        ("Fill", (7, 1, 6), 2.3, (0.95, 0.94, 1.0)),
    ):
        light = bpy.data.lights.new(name, "SUN")
        light.energy = energy
        light.color = colour
        light.angle = 0.25
        ob = bpy.data.objects.new(name, light)
        scene.collection.objects.link(ob)
        ob.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
    data = bpy.data.cameras.new("Study")
    ob = bpy.data.objects.new("CAM_Study", data)
    scene.collection.objects.link(ob)
    ob.rotation_euler = (-eye).to_track_quat("-Z", "Y").to_euler()
    data.type = "ORTHO"
    data.clip_end = 220
    for t, center, extent in ((1, origin + up * 5.7, 21), (97, target, scale)):
        ob.location = center + eye * 95
        data.ortho_scale = extent
        ob.keyframe_insert(data_path="location", frame=t)
        data.keyframe_insert(data_path="ortho_scale", frame=t)
    scene.camera = ob
    scene.frame_set(97)
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.filepath = "//renders/study_"
    scene.render.fps = 24
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 1152
    scene.cycles.samples = 40
    scene.cycles.adaptive_threshold = 0.025
    scene.view_settings.exposure = 0.22
    scene.view_settings.look = "AgX - Medium High Contrast"
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type == "VIEW_3D":
                sv = a.spaces.active
                sv.clip_end = 350
                sv.region_3d.view_distance = 40
                sv.region_3d.view_location = target
                sv.region_3d.view_perspective = "CAMERA"
                sv.region_3d.view_camera_zoom = 8
                sv.overlay.show_overlays = False
                sv.shading.color_type = "MATERIAL"
                sv.shading.show_cavity = True


def preview(s):
    s.render.engine = "BLENDER_WORKBENCH"
    style = s.display.shading
    style.color_type = "MATERIAL"
    style.light = "STUDIO"
    style.show_cavity = True
    style.cavity_type = "BOTH"
    style.cavity_ridge_factor = 0.72
    style.cavity_valley_factor = 1.27
    style.show_shadows = True
    style.show_specular_highlight = False
    s.display.render_aa = "8"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 1.35


def main(args):
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("--optix", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--percent", type=int, default=100)
    p.add_argument("--save", action="store_true")
    p.add_argument("--frames", type=int, nargs="+", default=[97])
    a = p.parse_args(args)
    out = a.directory.resolve()
    out.mkdir(exist_ok=True, parents=True)
    file = out / "Ochsengasse_13_exploded.blend"
    if a.save and file.exists():
        raise FileExistsError(file)
    s = bpy.context.scene
    assert bpy.data.objects["Ochsengasse_13"]["iteration"] == 2
    separate(s)
    ortho(s)
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True, relative_remap=False)
    if a.percent < 50:
        s.cycles.samples = 10
    if a.preview:
        preview(s)
    elif a.optix:
        device(s, "OPTIX")
    s.render.resolution_percentage = a.percent
    for f in a.frames:
        s.render.resolution_percentage = min(a.percent, 48) if f == 1 and not a.preview else a.percent
        s.frame_set(f)
        s.render.filepath = str(out / f"view-{f:02d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
