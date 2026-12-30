"""Render selected eye views from the saved source. Use the GPU queue."""
from pathlib import Path
import math
import sys
import json
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
scene = bpy.context.scene
views = json.loads((HERE / "lighting.json").read_text())["views"]
out, mode, *shots = sys.argv[sys.argv.index("--")+1:]
if mode == "gpu":
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    assert any(d.use for d in prefs.devices), "No OptiX device"
    scene.cycles.device = "GPU"
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 94
scene.cycles.use_denoising = True
if mode == "draft":
    scene.cycles.samples = 4
    scene.render.resolution_percentage = 60
for shot in shots:
    label, view = shot.split("_")
    origin, aim, angle, width, height = views[view]
    for group in bpy.data.collections:
        if group.name.startswith("Wall_"):
            group.hide_render = group.hide_viewport = group.name != "Wall_"+label
    eye = scene.camera
    eye.location = origin
    eye.rotation_euler = (Vector(aim)-Vector(origin)).to_track_quat("-Z","Y").to_euler()
    eye.data.lens = .5*eye.data.sensor_height/math.tan(math.radians(angle)*.5)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = str(Path(out) / ("blender_" + shot.lower() + ".jpg"))
    bpy.ops.render.render(write_still=True)
