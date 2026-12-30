"""Render named reviews from the actual mesh. Only this in-memory copy is stripped."""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector as V

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from build import camera
from render import device


def view(label, eye, target, w, h, scale=None, lens=46):
    cam = camera(label, eye, target, lens, w, h)
    if scale:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = scale
    return cam


def studio(s):
    s.world = bpy.data.worlds.new("North light")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.735, 0.827, 0.985, 1)
    bg.inputs[1].default_value = 1.18
    s.view_settings.exposure = 0.604
    sun = bpy.data.objects["LGT_Morning"]
    for light in bpy.data.objects:
        if light.type == "LIGHT":
            light.hide_render = light != sun
    sun.data.energy = 4.72
    sun.data.color = (1, 0.856, 0.716)
    sun.data.angle = 0.21
    sun.rotation_euler = V((0.68, 0.406, -1.23)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=220, location=(0, 0, -0.441))
    stage = bpy.context.object
    stage.name = "Review_ground"
    mat = bpy.data.materials.new("Stage")
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (0.49, 0.48, 0.463, 1)
    bs.inputs["Roughness"].default_value = 0.89
    stage.data.materials.append(mat)
    return stage


def isolate(label):
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith("SM_"):
            continue
        group = ob.users_collection[0].name[4:]
        name = ob.name[3:]
        show = group.startswith(("01_", "04_Stool", "04_Rafters"))
        if label in ("Frame", "Skeleton"):
            show = show and group != "01_Decks"
            if name in ("West_Posts", "Rafters_1", "Eaves_1", "Gate_bolts", "Portal_knees", "Eaves_-1"):
                show = False
            if label == "Skeleton" and name == "East_Posts":
                show = False
        if label in ("Section", "Rise"):
            if name in ("East_Posts", "Eaves_-1", "Rafters_-1"):
                show = False
            if label == "Rise":
                show = (
                    show
                    and group not in ("01_Frame", "04_Rafters")
                    and name
                    not in ("Long_plates", "End_plates", "Garret_floor", "Bound_footings", "Crown_collars")
                )
        if label == "Landings":
            show = group in (
                "01_Stairs",
                "01_Bearings",
                "01_Decks",
                "01_Floor",
                "01_Ties",
                "01_Bases",
            ) and name not in (
                "Long_plates",
                "End_plates",
                "Garret_floor",
                "Bound_footings",
                "Portal_knees",
                "Jetty",
            )
        if label == "Timber":
            show = show and name not in ("East_Posts", "Eaves_-1", "Rafters_-1", "Garret_floor")
        if label == "Inside":
            show = (
                show
                and group != "01_Decks"
                and name not in ("West_Posts", "Eaves_1", "Rafters_1", "Eaves_-1")
            )
        if label in ("Cut", "OpenHouse"):
            show = show and name not in ("West_Posts", "Eaves_1", "Rafters_1", "Portal_knees", "Eaves_-1")
            if name in ("Tiles_-1", "Bedded_crown", "Tiles_Back", "Eaves_-1") or name.startswith(
                ("Batten_-1", "Batten_Back", "Eave_fillet_-1", "Eave_fillet_Back")
            ):
                show = True
            if name in ("Rafter_pegs", "Collar_tongues"):
                show = False
            if label == "OpenHouse":
                if group.startswith(("02_", "03_", "05_", "06_")):
                    show = True
                if name.startswith(("West", "Gate", "Shavings", "Display_Last_order.")):
                    show = False
        if label == "Exploded":
            show = group in (
                "01_Bases",
                "01_Bearings",
                "01_Ties",
                "01_Floor",
                "01_Decks",
                "01_Stairs",
                "04_Stool",
                "04_Rafters",
                "04_Tiles",
                "04_Laths",
            )
            if group == "01_Frame" and name in ("Street_bed", "Yard_bed"):
                show = True
            if group == "01_Frame" and name.startswith(("North", "South")) and "Gable" not in name:
                show = True
            if name.startswith(("Eave", "Rafters_1", "Tiles_1", "Batten_1", "Flight_")):
                show = False
            if name in ("North_Gable", "South_Gable"):
                show = True
            if name in ("Rafter_pegs", "Line_marks", "Head_pegs", "Ruddle"):
                show = False
            if show:
                dz = 0
                if name == "Spine":
                    dz = 2.42
                if name in ("Elbows", "Post_heads", "Long_plates"):
                    for v in ob.data.vertices:
                        if v.co.z > 2.91:
                            v.co.z += 2.42
                    ob.data.update()
                if group == "01_Decks" and name == "Workshop_ceiling":
                    dz = 1.08
                if group == "01_Floor":
                    dz = 1.08
                if group == "01_Frame" and name.startswith(("North", "South")):
                    dz = 2.42 if "Gable" not in name else 4.77
                if group == "01_Ties" or name == "Attic_floor":
                    dz = 3.63
                if group == "04_Stool" or name == "Garret_floor":
                    dz = 4.77
                if group == "04_Rafters":
                    dz = 5.96
                if group in ("04_Tiles", "04_Laths"):
                    dz = 7.51
                ob.location.z += dz
        if label in ("Tenon", "Fitted"):
            show = name in ("Transverse_ties", "Standing_stool", "Ruddle")
        if label == "Seat":
            show = group in ("01_Bearings", "01_Ties", "01_Floor", "01_Stairs", "01_Bases", "04_Stool")
        if label == "Hip":
            show = group in ("04_Rafters", "04_Stool", "01_Ties") or name == "South_Gable"
        if label == "Tiles":
            show = group in ("04_Rafters", "04_Laths", "04_Tiles") or name == "North_Gable"
        if label == "Bays":
            show = group in ("04_Stool", "04_Rafters", "01_Ties") and name not in ("Rafters_-1", "Eaves_-1")
        if label == "Wattle":
            show = (
                name.startswith("North_")
                and not name.endswith("_Clay")
                and group == "01_Frame"
                or name.startswith(("Wattle_rods", "Wattle_staves"))
            )
        ob.hide_render = not show


def simple_cameras():
    return {
        "Tenon": view("Tenon", (2.892, 3.376, 6.678), (1.89, 4.78, 5.826), 1720, 1350, lens=68),
        "Fitted": view("Fitted", (2.892, 3.376, 6.678), (1.89, 4.78, 5.826), 1720, 1350, lens=68),
        "OpenHouse": view("OpenHouse", (19, -9.6, 12.338), (0, 6.08, 5.58), 2320, 2110, 19.28),
        "Cut": view("Cut", (20, -7.2, 12.88), (0, 6.41, 5.55), 2350, 2210, 18.75),
        "Exploded": view("Exploded", (19, -7.07, 15.92), (0, 6.41, 9.40), 2000, 2690, 25.39),
        "Skeleton": view("Skeleton", (15.1, -13.6, 15.81), (0, 6.4, 5.46), 2000, 1980, 18.55),
        "Inside": view("Inside", (0.912, 2.4, 6.71), (0.19, 8.35, 8.08), 2000, 1400, lens=21),
        "Landings": view("Landings", (-5.41, 16.56, 6.891), (-0.95, 9.462, 3.682), 1980, 1730, lens=35),
        "Timber": view("Timber", (-6.421, 7.23, 7.715), (0.17, 6.28, 7.876), 2200, 1520, lens=29),
        "Seat": view("Seat", (-2.611, 6.251, 1.36), (0.394, 8.6, 2.36), 1900, 1500, lens=39),
        "Hip": view("Hip", (-5.76, 16.81, 12.83), (0.07, 10.278, 9.386), 1900, 1500, lens=35),
        "Tiles": view("Tiles", (1.767, -1.815, 9.929), (1.392, 0.057, 9.943), 1900, 1500, lens=48),
        "Frame": view("Frame", (23, -5, 13.4), (0, 6.40, 5.44), 2300, 2100, 18.48),
        "Section": view("Section", (-24, 17, 14.7), (0, 6.36, 5.4), 2400, 2200, 18.2),
        "Rise": view("Rise", (1.34, 18.36, 5.61), (-0.46, 9.43, 3.986), 2000, 1720, lens=32),
        "Bays": view("Bays", (-14, 15.6, 13), (0, 6.7, 8.15), 2300, 1480, 17.1),
        "Wattle": view("Wattle", (-0.696, -3.428, 4.078), (-1.681, 0.062, 3.58), 1940, 1000, lens=38),
    }


def draw(s, cam, name, folder, size):
    s.camera = cam
    f = size / max(cam["width"], cam["height"])
    s.render.resolution_x = round(cam["width"] * f)
    s.render.resolution_y = round(cam["height"] * f)
    s.render.resolution_percentage = 100
    s.render.filepath = str(folder / (name.lower() + ".png"))
    print(name, s.render.filepath, flush=True)
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("views", nargs="+")
    parser.add_argument("--size", type=int, default=1280)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--device", default="OPTIX")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    s = bpy.context.scene
    device(s, args.device)
    s.cycles.samples = args.samples
    s.cycles.adaptive_threshold = 0.016
    s.cycles.adaptive_min_samples = min(12, args.samples)
    s.cycles.use_auto_tile = True
    s.cycles.tile_size = 1300
    s.render.use_persistent_data = False
    studio(s)
    cams = simple_cameras()
    data = bpy.data.lights.new("Softbox", "AREA")
    fill = bpy.data.objects.new("Section fill", data)
    s.collection.objects.link(fill)
    data.energy = 1675
    data.shape = "RECTANGLE"
    data.size = 10.4
    data.size_y = 4.4
    data.color = (0.944, 0.933, 1)
    fill.location = (8, 5.25, 3.8)
    fill.rotation_euler = V((-1, 0.077, -0.16)).to_track_quat("-Z", "Y").to_euler()
    for name in args.views:
        locations = {o: o.location.copy() for o in bpy.data.objects if o.type == "MESH"}
        copies = {}
        for ob in locations:
            if (name == "Exploded" and ob.name in ("SM_Elbows", "SM_Post_heads", "SM_Long_plates")) or (
                name in ("Tenon", "Fitted")
                and ob.name in ("SM_Ruddle", "SM_Standing_stool", "SM_Transverse_ties")
            ):
                copies[ob] = ob.data
                ob.data = ob.data.copy()
        sun = bpy.data.objects["LGT_Morning"]
        sun.rotation_euler = (
            V(
                (-0.98, 0.626, -0.794)
                if name in ("OpenHouse", "Cut", "Frame", "Exploded", "Tenon", "Fitted")
                else (0.68, 0.406, -1.23)
            )
            .to_track_quat("-Z", "Y")
            .to_euler()
        )
        sun.data.energy = 4.66
        isolate(name)
        fill.hide_render = name not in ("OpenHouse", "Cut", "Exploded", "Frame", "Bays")
        if name in ("Tenon", "Fitted"):
            import wood
            from rebuild import islands

            for key in ("Standing_stool", "Ruddle"):

                def outside(vs, a, b, key=key):
                    return not (
                        1.784 < a.x < 1.99
                        and 4.65 < a.y < 4.881
                        and a.z < 6.12
                        and (key != "Ruddle" or a.z < 5.68)
                    )

                islands(key, outside)
            islands("Transverse_ties", lambda vs, a, b: not (a.y < 4.78 < b.y))
            if name == "Tenon":
                wood.obj("Standing_stool").location.z += 0.335
                wood.obj("Ruddle").location.y -= 0.244
        draw(s, cams[name], name, args.folder.resolve(), args.size)
        for ob, loc in locations.items():
            ob.location = loc
        for ob, mesh in copies.items():
            temp = ob.data
            ob.data = mesh
            bpy.data.meshes.remove(temp)


if __name__ == "__main__":
    main()
