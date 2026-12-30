"""Render views to a new folder. No changes written to the source scene."""

import argparse
import sys
from pathlib import Path

import bpy


def device(scene, kind):
    if kind == "CPU":
        scene.cycles.device = kind
        return
    cycles = bpy.context.preferences.addons["cycles"].preferences
    cycles.compute_device_type = kind
    cycles.get_devices()
    for item in cycles.devices:
        item.use = item.type == kind
    used = [item.name for item in cycles.devices if item.use]
    if not used:
        raise RuntimeError(f"No {kind} device available")
    print("TARGET", kind, used, flush=True)
    scene.cycles.device = "GPU"


def review_lighting(scene, clay, overcast):
    if clay:
        material = bpy.data.materials.new("Check_shape")
        material.use_nodes = True
        bsdf = material.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.44, 0.427, 0.401, 1)
        bsdf.inputs["Roughness"].default_value = 0.72
        bpy.context.view_layer.material_override = material
    if overcast:
        # Keep the directionality of the vault of the sky but remove direct sun.
        for light in bpy.data.lights:
            light.energy = 0
        scene.world = bpy.data.worlds.new("Overcast")
        scene.world.use_nodes = True
        sky = scene.world.node_tree.nodes.get("Background")
        sky.inputs[0].default_value = (0.865, 0.91, 1.0, 1)
        sky.inputs[1].default_value = 1.81
        scene.view_settings.exposure = 0.36


def uncover(explode):
    # The inspection plates use the same physical pieces as the street render.
    for obj in bpy.context.scene.objects:
        if obj.name == "SM_North_1_Clay":
            obj.hide_render = True
        if explode and obj.name in ("SM_North_Pins", "SM_North_Light_1_L", "SM_North_Light_1_R"):
            obj.hide_render = True
    if explode:
        # A detached study. Do not copy or substitute the frame parts.
        for item in bpy.context.scene.objects:
            if item.type == "MESH" and not item.name.startswith(
                ("SM_North_Upright", "SM_North_Rail", "SM_North_Foot", "SM_North_Head", "SM_North_Sill")
            ):
                item.hide_render = True
        sun = bpy.data.objects["LGT_Morning"]
        from mathutils import Vector

        sun.rotation_euler = Vector((-0.89, 0.73, -1.301)).to_track_quat("-Z", "Y").to_euler()
        sun.data.energy = 6
        sun.data.angle = max(sun.data.angle, 0.08)
        obj = bpy.data.objects["SM_North_Foot_1_centre"]
        # Rotate around the upper tenon. Lift it clear of the sill and rail.
        anchor = Vector((0.157, 0.061, 3.81))
        obj.rotation_euler = (0, -0.468, 0.577)
        obj.location = Vector((0.812, -0.181, 3.788)) - obj.rotation_euler.to_matrix() @ anchor
        cam = bpy.data.objects["CAM_Socket"]
        cam.location = (2.306, -2.531, 4.832)
        cam.rotation_euler = (
            (Vector((0.644, -0.151, 3.719)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        )
        cam.data.lens = 51
        studio = bpy.data.worlds.new("Joint inspection")
        studio.use_nodes = True
        background = studio.node_tree.nodes.get("Background")
        background.inputs["Color"].default_value = (0.714, 0.758, 0.82, 1)
        background.inputs["Strength"].default_value = 1.179
        bpy.context.scene.world = studio


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("cameras", nargs="+")
    p.add_argument(
        "--camera-source", type=Path, help="Append a missing comparison camera from a second .blend"
    )
    p.add_argument("--samples", type=int, default=64)
    size = p.add_mutually_exclusive_group()
    size.add_argument("--scale", type=int, default=100)
    size.add_argument("--long-side", type=int)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--cuda", dest="device", action="store_const", const="CUDA")
    mode.add_argument("--optix", dest="device", action="store_const", const="OPTIX")
    mode.add_argument("--workbench", dest="device", action="store_const", const="WORKBENCH")
    p.add_argument("--bare", action="store_true")
    p.add_argument("--exploded", action="store_true")
    p.add_argument("--solo", action="store_true")
    p.add_argument("--clay", action="store_true")
    p.add_argument("--overcast", action="store_true")
    p.add_argument("--threshold", type=float, default=0.022)
    p.add_argument("--tile", type=int, default=1024)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    s = bpy.context.scene
    if args.device == "WORKBENCH":
        s.render.engine = "BLENDER_WORKBENCH"
        s.display.shading.color_type = "MATERIAL"
        s.display.shading.show_cavity = True
        s.display.render_aa = "FXAA"
    else:
        device(s, args.device or "CPU")
    review_lighting(s, args.clay, args.overcast)
    if args.bare or args.exploded:
        uncover(args.exploded)
    s.cycles.samples = args.samples
    s.cycles.adaptive_threshold = args.threshold
    s.cycles.adaptive_min_samples = min(args.samples, max(8, args.samples // 6))
    s.render.use_persistent_data = False
    s.render.resolution_percentage = args.scale
    for name in args.cameras:
        for collection in s.collection.children:
            if collection.name.startswith("COL_09"):
                collection.hide_render = args.solo or name in ("Roof", "West", "Yard", "Courtyard")
        camera_name = "CAM_" + name
        if camera_name not in bpy.data.objects and args.camera_source:
            # Load only the requested camera in memory. Keep the original .blend intact.
            with bpy.data.libraries.load(str(args.camera_source.resolve()), link=False) as (source, target):
                if camera_name not in source.objects:
                    raise ValueError(f"No {camera_name} in camera source")
                target.objects = [camera_name]
            s.collection.objects.link(target.objects[0])
            print("MATCHED", camera_name, tuple(target.objects[0].location), flush=True)
        s.camera = bpy.data.objects[camera_name]
        w, h = s.camera["width"], s.camera["height"]
        if args.long_side:
            factor = args.long_side / max(w, h)
            w, h = round(w * factor), round(h * factor)
        if max(w, h) > 2400:
            s.cycles.use_auto_tile = True
            s.cycles.tile_size = args.tile
        s.render.resolution_x = w
        s.render.resolution_y = h
        s.render.filepath = str(args.folder.resolve() / (name.lower() + ".png"))
        print(name, s.render.engine, s.cycles.device, w, h, s.render.resolution_percentage, flush=True)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
