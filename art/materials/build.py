"""Generate three mutually exclusive states, one source .blend and lean GLBs."""
from pathlib import Path
import sys
import json
import math
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE))
import surfaces
import wall


def light(scene, spec):
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    sky = world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (*spec["sky"],1)
    sky.inputs["Strength"].default_value = spec["fill"]
    sun = bpy.data.lights.new("Morning", "SUN")
    sun.energy = spec["sun_energy"]
    sun.color = spec["sun_color"]
    sun.angle = math.radians(.65)
    obj = bpy.data.objects.new("Morning",sun)
    scene.collection.objects.link(obj)
    obj.location = Vector(spec["sun"]) * 5
    obj.rotation_euler = (-obj.location).to_track_quat("-Z","Y").to_euler()
    data = bpy.data.cameras.new("Eye")
    data.sensor_fit = "VERTICAL"
    eye = bpy.data.objects.new("Eye",data)
    scene.collection.objects.link(eye)
    scene.camera = eye
    origin, aim, angle, width, height = spec["views"]["front"]
    eye.location = origin
    eye.rotation_euler = (Vector(aim)-Vector(origin)).to_track_quat("-Z","Y").to_euler()
    data.lens = .5*data.sensor_height/math.tan(math.radians(angle)*.5)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "Standard"
    scene.cycles.samples = 24


def export(group, target):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in group.objects:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(target), use_selection=True, export_materials="VIEWPORT",
        export_vertex_color="ACTIVE", export_all_vertex_colors=False,
        export_tangents=True, export_yup=True, export_animations=False)


def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    light(scene,json.loads((HERE / "lighting.json").read_text()))
    materials = surfaces.build()
    for i, label in enumerate(wall.STATES):
        group = wall.build(i,materials)
        export(group, out / (label + ".glb"))
    bpy.ops.object.select_all(action="DESELECT")
    for name in wall.STATES:
        group = bpy.data.collections["Wall_"+name]
        group.hide_render = group.hide_viewport = name != "Used"
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
    for image in bpy.data.images:
        if image.source == "FILE" and image.filepath:
            image.filepath = "//maps/" + Path(image.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(out.parent/"Wall.blend"), compress=True, relative_remap=False)


if __name__ == "__main__":
    main(Path(sys.argv[-1]).resolve())
