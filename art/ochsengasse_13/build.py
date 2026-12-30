"""blender -b --factory-startup --python-exit-code 1 -P build.py -- path/to/new.blend"""

import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector as V

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import house
import joinery as j
import surfaces


def camera(label, p, target, lens, w, h, shift=0):
    data = bpy.data.cameras.new(label)
    ob = bpy.data.objects.new("CAM_" + label, data)
    j.collection("Cameras").objects.link(ob)
    ob.location = p
    ob.rotation_euler = (V(target) - V(p)).to_track_quat("-Z", "Y").to_euler()
    data.lens = lens
    data.shift_y = shift
    data.clip_end = 220
    data.passepartout_alpha = 1
    ob["width"], ob["height"] = w, h
    return ob


def scene_setup(s):
    s.render.engine = "CYCLES"
    s.cycles.samples = 88
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 2
    s.cycles.sample_clamp_indirect = 4
    s.cycles.adaptive_threshold = 0.016
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = -0.024
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    surfaces.daylight(s)
    sun = bpy.data.lights.new("Morning", "SUN")
    sun.energy = 10.4
    sun.angle = radians(1.11)
    sun.color = (1, 0.832, 0.635)
    ob = bpy.data.objects.new("LGT_Morning", sun)
    j.collection("Lights").objects.link(ob)
    ob.location = (-9, -6, 16)
    ob.rotation_euler = V((0.779, 0.74, -0.571)).to_track_quat("-Z", "Y").to_euler()
    bounce = bpy.data.lights.new("Reflected from lane", "AREA")
    bounce.energy = 21
    bounce.color = (1, 0.841, 0.646)
    bounce.shape = "RECTANGLE"
    bounce.size = 1.79
    bounce.size_y = 0.8
    lamp = bpy.data.objects.new("LGT_Window_return", bounce)
    j.collection("Lights").objects.link(lamp)
    lamp.location = (-1.89, 0.16, 1.811)
    lamp.rotation_euler = V((0.22, 1, -0.43)).to_track_quat("-Z", "Y").to_euler()
    # Low, indirect skylight behind open shutters. No artificial lamp in the story.
    fill = bpy.data.lights.new("Open_shutters", "AREA")
    fill.energy = 29
    fill.color = (0.984, 0.891, 0.774)
    fill.size = 2.1
    window = bpy.data.objects.new("LGT_Loft_return", fill)
    j.collection("Lights").objects.link(window)
    window.location = (-1.651, 0.215, 4.995)
    window.rotation_euler = V((0.15, 1, -0.737)).to_track_quat("-Z", "Y").to_euler()
    # The yard and loft get less reflected light. Model one bounce at the
    # aperture instead of raising illumination in every dark corner.
    for title, at, axis, power in (
        ("Loft", (1.284, 0.162, 7.584), (0.055, 1, -0.389), 12),
        ("Yard", (-1.861, 12.717, 2.273), (0, -1, -0.525), 12),
        ("Rear_room", (-1.918, 12.624, 4.994), (0, -1, -0.626), 10),
    ):
        data = bpy.data.lights.new(title, "AREA")
        data.energy = power
        data.color = (0.846, 0.913, 1)
        data.size = 0.82
        ob = bpy.data.objects.new("LGT_" + title, data)
        j.collection("Lights").objects.link(ob)
        ob.location = at
        ob.rotation_euler = V(axis).to_track_quat("-Z", "Y").to_euler()
    s.camera = camera("Street", (2.16, -12.92, 1.65), (0, 0, 3.13), 32, 1440, 1900, 0.207)
    camera("Lane", (-3.42, -11.52, 1.65), (-0.21, 0, 3.54), 29.6, 1500, 1950, 0.168)
    camera("Front", (-0.34, -13.02, 1.65), (-0.02, 0, 3.505), 32, 1440, 1900, 0.187)
    camera("Corner", (-4.885, -6.657, 1.65), (-0.726, 0, 1.677), 31.6, 1920, 1280, 0.051)
    camera("Step", (3.21, -5.36, 1.65), (0.3, -0.08, 1.626), 26, 1920, 1280, 0.04)
    camera("Bench", (-3.87, -3.34, 1.65), (-1.449, -0.18, 1.227), 35, 1800, 1200)
    camera("Latch", (0.18, -1.7, 1.6), (1.54, 0, 1.18), 58, 1536, 1024)
    camera("Yard", (-8.81, 26.8, 5.63), (0, 9.97, 5.56), 36, 1600, 1520)
    camera("Roof", (18, 21, 17.9), (0, 6.35, 5.24), 38, 1800, 1440)
    camera("West", (21, -8, 7.76), (0, 6.41, 5.36), 39, 1728, 1440)
    camera("Joint", (-0.34, -2.985, 3.371), (0.055, 0, 4.085), 45, 1540, 1820)
    camera("Socket", (1.859, -2.103, 4.497), (0.21, 0, 3.644), 53, 1680, 1450)
    camera("Passage", (5.634, -8.685, 1.65), (0.214, 0, 3.42), 25.95, 1600, 2020, 0.157)
    camera("Tools", (-0.153, -2.656, 1.429), (-1.638, -0.508, 0.92), 43, 1920, 1280)
    camera("Courtyard", (-2.964, 18.905, 1.617), (0.161, 12.953, 1.569), 26, 1920, 1280, 0.048)
    camera("Join", (-4.375, -5.51, 2.24), (-0.98, -0.24, 4.528), 47, 1512, 1260)
    s.render.resolution_x, s.render.resolution_y = s.camera["width"], s.camera["height"]
    s.render.resolution_percentage = 100
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                sv = area.spaces.active
                sv.clip_end = 350
                sv.region_3d.view_distance = 17
                sv.region_3d.view_location = (0, 3, 5.4)
                sv.region_3d.view_perspective = "CAMERA"
                sv.region_3d.view_camera_zoom = 3
                sv.overlay.show_overlays = False
                sv.shading.color_type = "MATERIAL"
                sv.shading.show_cavity = True


def build(path):
    if path.exists():
        raise FileExistsError("Choose an unused path to preserve any manual edits: " + str(path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    j.rng.seed(15130719)
    j.materials = surfaces.palette()
    j.root = bpy.data.objects.new("Ochsengasse_13", None)
    j.root.location = (house.DOOR, 0, 0)
    j.root["iteration"] = 2
    j.root["seed"] = 15130719
    j.root["id"] = "house.ochsengasse_13"
    j.collection("01_Frame").objects.link(j.root)
    j.collection("Manual")
    j.start("Scale", "Reference")
    j.box((0, -2, 0.5), (1, 1, 1))
    j.rod((1, -2, 0.0), (1, -2, 1.52), 0.155, 1, "oak", 12)
    j.rod((1, -2, 1.52), (1, -2, 1.77), 0.1, 1, "oak", 12)
    j.start("Volume", "Blockout")
    j.box((0, 6.475, 2.845), (7.56, 12.95, 5.69))
    j.batch.solid(
        [
            (-3.78, y, 5.69) if i == 0 else (3.78, y, 5.69) if i == 1 else (0, y, 12.26)
            for y in [12.95, 0]
            for i in range(3)
        ],
        j.bridge(3, 2),
        "lime",
        1,
    )
    j.finish()
    for c in ("Reference", "Blockout"):
        j.collection(c).hide_render = True
        j.collection(c).hide_viewport = True
    house.shell()
    j.finish()
    import framing

    framing.bore()
    import roof

    roof.roof()
    import cooper

    cooper.shop()
    cooper.details()
    import lane

    lane.ground()
    lane.weeds()
    lane.context()
    lane.verge()
    j.finish()
    # Do this last, so new fittings do not randomise the set and the sun shade.
    import craft

    craft.loft()
    j.finish()
    framing.camber(j.root.children)
    scene_setup(s)
    bpy.context.view_layer.update()
    print(
        "BUILD",
        len(s.objects),
        sum(len(o.data.loop_triangles) for o in s.objects if o.type == "MESH"),
        flush=True,
    )
    bpy.ops.file.pack_all()
    for img in bpy.data.images:
        if img.packed_file:
            img.filepath_raw = "//textures/" + img.name
    s.render.filepath = "//views/v2/street.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)


if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
