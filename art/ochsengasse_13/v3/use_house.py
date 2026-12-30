"""Temporary poses in a render session. Rotations use actual pivots in the source."""

import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from shoot import device, draw, view
from wood import obj


def open_pair(label, fraction=1.0):
    for suffix in ("_L", "_R"):
        leaf = obj(label + suffix)
        leaf.rotation_euler.z = leaf["closed_angle"] + leaf["travel"] * fraction
    if "SM_" + label + "_dropbar" in bpy.data.objects:
        obj(label + "_dropbar").hide_render = True


def shop_close():
    for ob in bpy.data.objects:
        if ob.name.startswith(("SM_Display_", "SM_Shutter_props")):
            ob.hide_render = True
    canopy = obj("Lifted_counter_shutter")
    canopy.rotation_euler.x = canopy["closed_angle"]
    obj("Shop_bar").location = (0.202, -2.445, 0.146)


def render():
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    size, samples = [int(a) for a in sys.argv[sys.argv.index("--") + 2 : sys.argv.index("--") + 4]]
    names = sys.argv[sys.argv.index("--") + 4 :]
    s = bpy.context.scene
    device(s, "OPTIX")
    s.cycles.samples = samples
    s.cycles.adaptive_threshold = 0.016
    s.cycles.adaptive_min_samples = min(10, samples)
    s.cycles.use_auto_tile = True
    s.cycles.tile_size = 1536
    s.cycles.max_bounces = 8
    s.cycles.diffuse_bounces = 5

    def shot(name, eye, target, w, h, lens, exposure):
        if name in names:
            s.view_settings.exposure = exposure
            draw(s, view(name, eye, target, w, h, lens=lens), name, folder, size)

    if "Nightfall" in names:
        shop_close()
        shot("Nightfall", (-3.87, -3.34, 1.65), (-1.449, -0.18, 1.30), 1900, 1320, 35, 0)
        if len(names) == 1:
            return
    open_pair("West_Gate")
    open_pair("Yard_door", 0.88)
    open_pair("Entrance", 0.861)
    open_pair("South_Light_0", 0.886)
    open_pair("South_Loft_left", 0.767)
    open_pair("South_Loft_right", 0.67)
    open_pair("North_Loft_left", 0.92)
    shot("Doorway", (4.90, -6.76, 1.65), (0.022, 0.31, 1.942), 2160, 1490, 30, 0.084)
    shot("StreetOpen", (2.16, -12.92, 1.65), (-0.04, 0, 5.324), 1680, 2220, 28.5, 0.04)
    for c in bpy.data.collections:
        if c.name.startswith("COL_09"):
            c.hide_render = True
    # Soft reflected light from open doors, the yard and the gaps at the eaves.
    from mathutils import Vector

    def bounce(name, location, direction, size, watts, color):
        data = bpy.data.lights.new(name, "AREA")
        light = bpy.data.objects.new(name, data)
        s.collection.objects.link(light)
        light.location = location
        light.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        data.color = color
        data.shape = "DISK"
        data.size = size
        data.energy = watts

    bounce("Courtyard", (1.13, 12.58, 1.54), (-0.116, -1, -0.027), 1.51, 97, (0.831, 0.903, 1))
    bounce("Stairwell", (-1.61, 12.612, 4.52), (0.068, -1, -0.21), 1.35, 136, (1, 0.87, 0.72))
    bounce("Return_from_floor", (1.78, 7.41, 0.148), (-0.31, 0.1, 1), 2.66, 28, (1, 0.782, 0.582))
    bounce("Side_gate", (3.392, 6.712, 1.618), (-1, 0.372, 0.03), 1.864, 125, (0.803, 0.866, 1))
    bounce("Loft_daylight", (-1.239, 12.552, 7.49), (0.051, -1, -0.161), 1.22, 151, (1, 0.873, 0.724))
    bounce("Loft_glow", (1.239, 0.241, 7.50), (-0.068, 1, -0.109), 1.38, 91, (0.832, 0.905, 1))
    shot("Gate", (9.37, 4.76, 1.65), (3.477, 6.53, 1.72), 2020, 1400, 30, 0.722)
    # Light from the now open service passage.
    sun = bpy.data.objects["LGT_Morning"]
    sun.rotation_euler = Vector((-0.975, 0.507, -0.386)).to_track_quat("-Z", "Y").to_euler()
    shot("Threshold", (4.937, 6.173, 1.65), (-0.916, 9.233, 1.402), 2080, 1430, 23, 1.10)
    shot("Lower", (2.871, 6.898, 1.631), (-1.449, 9.442, 1.293), 2120, 1450, 24, 1.34)
    shot("Climb", (-1.957, 12.25, 4.596), (1.087, 9.616, 4.67), 2120, 1450, 23, 1.776)
    shot("Store", (1.18, 10.975, 7.152), (-0.324, 5.128, 7.421), 1960, 1400, 20, 2.09)


if __name__ == "__main__":
    render()
