"""Собрать и повторно открыть каждый адрес. В фоне Blender, сохранение в указанную папку."""
import json
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import BATHS
from shell import parts, GROUPS, COLORS, OFFSETS
from art.rathaus.build import color, style


def viewpoint(scene, ray, name, size):
    cam=bpy.data.objects.new('CAM_'+name, bpy.data.cameras.new(name))
    scene.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.clip_end=400
    ray=Vector(ray).normalized()
    cam.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_matrix()
    pts=[rot.transposed() @ (o.location+p.co) for o in scene.objects if o.type=='MESH' for p in o.data.vertices]
    a,b=(Vector([f(t[i] for t in pts) for i in range(3)]) for f in (min,max))
    cam.location=rot@((a+b)*.5)+ray*130
    aspect=size[0]/size[1]
    cam.data.ortho_scale=max((b.x-a.x)*max(1.,1/aspect),(b.y-a.y)*max(1.,aspect))*1.057
    scene.camera=cam
    r=scene.render
    r.resolution_x,r.resolution_y=size
    r.resolution_percentage=100
    r.engine='BLENDER_WORKBENCH'
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    r.film_transparent=True
    scene.display.render_aa='16'
    scene.view_settings.view_transform='Standard'
    scene.unit_settings.system='METRIC'
    style(scene.display.shading)


def stage(b,scene,exploded,meshes):
    cols={}
    for p in parts(b,exploded):
        idx=p.group
        if idx not in cols:
            tag='Unfold' if exploded else 'Frame'
            c=bpy.data.collections.new(f'{tag}_{idx:02}_{GROUPS[idx-1]}')
            scene.collection.children.link(c)
            cols[idx]=c
        center=Vector([(min(q[i] for q in p.vertices)+max(q[i] for q in p.vertices))/2 for i in range(3)])
        if p.key not in meshes:
            me=bpy.data.meshes.new(b.key+'_'+p.key)
            me.from_pydata([Vector(v)-center for v in p.vertices],[],p.faces)
            assert not me.validate(verbose=True),p.key
            me.update()
            meshes[p.key]=me
        ob=bpy.data.objects.new(('X_' if exploded else 'F_')+p.key,meshes[p.key])
        ob.location=center+Vector(OFFSETS[idx-1] if exploded else (0,0,0))
        ob['member']=p.key
        ob['step']=idx
        ob['job']=p.role
        ob.color=color(COLORS[p.role])
        cols[idx].objects.link(ob)
    viewpoint(scene,(.46,-1,.29) if exploded else (.57,-1,.48),b.key+scene.name,
              ((1560,2250) if b.upper else (1020,2100)) if exploded else ((1660,1120) if b.upper else (1260,1120)))
    scene['purpose']='Разборка по узлам с подмостями' if exploded else 'Остов. Начало в середине фасада. X к северному углу, +Y вглубь.'


def verify(b,folder):
    point_sets={}
    maxerr=0.
    for scene,exploded in [('01_Frame',False),('02_Unfold',True)]:
        sc=bpy.data.scenes[scene]
        bpy.context.window.scene=sc
        bpy.context.view_layer.update()
        actual={o['member']:o for o in sc.objects if o.type=='MESH'}
        expected=list(parts(b,exploded))
        assert len(actual)==len(expected)==sum(o.type=='MESH' for o in sc.objects)
        vertices={}
        for p in expected:
            ob=actual[p.key]
            assert ob['step']==p.group and ob['job']==p.role and not ob.material_slots
            assert list(map(tuple,p.faces))==[tuple(face.vertices) for face in ob.data.polygons]
            mesh=bmesh.new()
            mesh.from_mesh(ob.data)
            assert all(e.is_contiguous and e.is_manifold for e in mesh.edges),p.key
            assert mesh.calc_volume(signed=True)>1e-8,p.key
            mesh.free()
            off=Vector(OFFSETS[p.group-1] if exploded else (0,0,0))
            pts=[ob.matrix_world @ q.co - off for q in ob.data.vertices]
            maxerr=max(maxerr,max((q-Vector(ref)).length for q,ref in zip(pts,p.vertices,strict=True)))
            vertices[p.key]=[tuple(q) for q in pts]
        point_sets[scene]=vertices
    assert maxerr<1.e-5,maxerr
    print('BAD',b.key,[len(d) for d in point_sets.values()],'max mm',round(maxerr*1000,5))
    (folder/(b.key+'.json')).write_text(json.dumps(point_sets['01_Frame'],separators=(',',':')))


def main():
    mode,folder=sys.argv[sys.argv.index('--')+1:][:2]
    folder=Path(folder).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    for b in BATHS:
        path=folder/(b.key+'.blend')
        if mode=='frame':
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.context.preferences.filepaths.save_version=0
            assembly=bpy.context.scene
            assembly.name='01_Frame'
            meshes={}
            stage(b,assembly,False,meshes)
            stage(b,bpy.data.scenes.new('02_Unfold'),True,meshes)
            for a in bpy.context.screen.areas:
                if a.type=='VIEW_3D':
                    style(a.spaces.active.shading)
                    a.spaces.active.overlay.show_overlays=False
                    a.spaces.active.region_3d.view_perspective='CAMERA'
            bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(path))
        verify(b,folder)
        if mode=='show':
            for sc in [bpy.data.scenes[k] for k in ('01_Frame','02_Unfold')]:
                bpy.context.window.scene=sc
                sc.render.filepath=str(folder/(b.key+sc.name+'.png'))
                bpy.ops.render.render(write_still=True,scene=sc.name)


if __name__=='__main__':
    main()
