"""Сборка ратуши с разнесением в отдельной сцене. Выход — новый файл, см. README."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frame


def color(code):
    def linear(v):
        return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return tuple(linear(int(code[i:i+2],16)/255) for i in [1,3,5])+(1.,)


def style(s):
    s.type = 'SOLID'
    s.light = 'STUDIO'
    s.color_type = 'OBJECT'
    s.studio_light = 'paint.sl'
    s.show_cavity = True
    s.cavity_type = 'BOTH'
    s.cavity_ridge_factor = .7
    s.cavity_valley_factor = 1.15
    s.curvature_ridge_factor = .65
    s.curvature_valley_factor = .9
    s.show_object_outline = True
    s.object_outline_color = (.02,.04,.05)
    s.show_specular_highlight = False
    s.show_shadows = False


def camera(scene, exploded):
    name = "CAM_Assembly" if exploded else "CAM_Frame"
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    data.type = 'ORTHO'
    data.clip_end = 300.
    az,el = map(math.radians, (31,13) if exploded else (32,24))
    v = Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
    cam.rotation_euler = (-v).to_track_quat('-Z','Y').to_euler()
    rot = cam.rotation_euler.to_matrix()
    verts = [rot.transposed() @ (o.location+p.co) for o in scene.objects if o.type=='MESH' for p in o.data.vertices]
    lo,hi = [Vector([f(t[i] for t in verts) for i in range(3)]) for f in (min,max)]
    cam.location = rot @ ((lo+hi)*.5) + 115*v
    r = scene.render
    r.resolution_x,r.resolution_y = (1300,2290) if exploded else (1500,1260)
    aspect = r.resolution_x/r.resolution_y
    data.ortho_scale = max((hi.x-lo.x)*max(1.,1/aspect),(hi.y-lo.y)*max(1.,aspect))*1.036
    r.resolution_percentage = 100
    r.engine = 'BLENDER_WORKBENCH'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.film_transparent = True
    r.threads_mode = 'FIXED'
    r.threads = 3
    r.use_file_extension = True
    scene.display.render_aa = '8'
    scene.view_settings.view_transform = 'Standard'
    scene.unit_settings.system = 'METRIC'
    style(scene.display.shading)
    scene["note"] = "Сборка по группам" if exploded else "Уличный порог (0,0,0), вглубь +Y. Облик C."
    return cam


def mesh(part, center, cache):
    coords = tuple(tuple(round(v[i]-center[i],7) for i in range(3)) for v in part.vertices)
    signature = (coords,tuple(part.faces))
    if signature not in cache:
        me = bpy.data.meshes.new("SM_Rathaus_"+part.key)
        me.from_pydata(coords,[],part.faces)
        if me.validate(verbose=True):
            raise ValueError(part.key)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), part.key
        assert bm.calc_volume(signed=True)>1e-8, part.key
        bm.free()
        cache[signature] = me
    return cache[signature]


def populate(scene, exploded, cache):
    collections = {}
    for part in frame.parts(exploded):
        idx = part.group
        if idx not in collections:
            stem = "EXP" if exploded else "COL"
            c = bpy.data.collections.new(f"{stem}_{idx:02}_{frame.GROUPS[idx-1]}")
            scene.collection.children.link(c)
            collections[idx] = c
        center = tuple([(min(v[i] for v in part.vertices)+max(v[i] for v in part.vertices))/2
                         for i in range(3)])
        key = ("EXP_" if exploded else "")+part.key
        obj = bpy.data.objects.new("SM_Rathaus_"+key,mesh(part,center,cache))
        collections[idx].objects.link(obj)
        obj.location = Vector(center) + Vector(frame.OFFSETS[idx-1] if exploded else (0,0,0))
        obj.color = color(frame.COLORS[part.role])
        obj["part"],obj["group"],obj["role"] = part.key,idx,part.role
    if not exploded:
        anchor = bpy.data.objects.new("Guide_TownHall",None)
        anchor.location = (frame.MARCH,0,0)
        anchor.empty_display_type = 'ARROWS'
        anchor.empty_display_size = .32
        scene.collection.objects.link(anchor)
    camera(scene,exploded)
    print("RATHAUS",scene.name,"parts",sum(o.type=='MESH' for o in scene.objects),
          "triangles",sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in scene.objects if o.type=='MESH'))


def main():
    args = sys.argv[sys.argv.index("--")+1:]
    out = Path(args[0]).resolve()
    if out.exists() or out.suffix != '.blend':
        raise ValueError("Укажи новое имя .blend, чтобы сохранить ручные изменения")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cache = {}
    scene.name = "00_Game"
    import game_mesh
    asset = args[1] if len(args)>1 else "Rathaus"
    if asset=="Rathaus":
        import hall
        populate(bpy.data.scenes.new("01_Frame"),False,cache)
        populate(bpy.data.scenes.new("02_Assembly"),True,cache)
        model = lambda lod: hall.collision() if lod<0 else hall.exterior(lod)
        game_mesh.populate(scene,asset,model,"place__town_hall",(frame.MARCH,0,0))
    else:
        import form
        house = form.Survey(asset)
        house.study(bpy.data.scenes.new("01_Frame"),cache)
        game_mesh.populate(scene,asset,house.exterior,house.anchor,(house.door,0,0))
    # Не оставляем стандартный вид пустой сетки при первом открытии файла.
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            style(view.shading)
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False
            view.region_3d.view_perspective = 'CAMERA'
            view.region_3d.view_camera_zoom = 8.
            view.region_3d.view_location = (0.,10.,7.6)
            view.region_3d.view_distance = 31.
    print("RATHAUS distinct meshes",len(cache))
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)


if __name__=="__main__":
    main()
