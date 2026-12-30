"""Двенадцать групп, раскладка в плоскости камеры без изменения длин и углов."""
from pathlib import Path
import sys
import bpy
import bmesh
import json
from mathutils import Vector
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
folder,dest=map(lambda a:Path(a).resolve(),sys.argv[-2:])
sys.path[:0]=[str(folder),str(HERE)]
import setting as c
from campus import transform,TEMP

scene=bpy.data.scenes[c.ID+' | 1513']
bpy.context.window.scene=scene
scene.frame_set(1)
bpy.context.view_layer.update()
objects=[o for o in scene.objects if o.type=='MESH']


def spread():
    if dest.exists():raise FileExistsError(dest)
    cam=scene.camera
    scene.timeline_markers.new('02 · Взрыв-схема',frame=61)
    families={}
    for o in objects:families.setdefault(o['part'],[]).append(o)
    assert len(families)==12
    view=cam.rotation_euler.to_matrix()
    inv=view.transposed()
    center=transform(c)@Vector(c.CENTER_VIEW)
    extents={}
    for i,group in enumerate(sorted(families)):
        pts=[inv@(o.location+o.rotation_euler.to_matrix()@v.co-center) for o in families[group] for v in o.data.vertices]
        xs,ys,_=zip(*pts)
        extents[group]=((max(xs)+min(xs))/2,(max(ys)+min(ys))/2,max(xs)-min(xs),max(ys)-min(ys))
    # Максимум по столбцам и рядам сохраняет единый масштаб.
    cols=[max(a[2] for a in list(extents.values())[k::3])+6 for k in range(3)]
    rows=[max(a[3] for a in list(extents.values())[3*k:3*k+3])+4 for k in range(4)]
    span=max(sum(cols),sum(rows)*scene.render.resolution_x/scene.render.resolution_y)*1.03
    cam.data.keyframe_insert(data_path='ortho_scale',frame=1)
    cam.data.ortho_scale=span
    cam.data.keyframe_insert(data_path='ortho_scale',frame=61)
    for i,(group,items) in enumerate(sorted(families.items())):
        j,k=i%3,i//3
        tx=sum(cols[:j])+cols[j]/2-sum(cols)/2
        ty=sum(rows)/2-sum(rows[:k])-rows[k]/2
        x,y,w,h=extents[group]
        mov=bpy.data.objects.new('MOVE_'+group,None)
        scene.collection.objects.link(mov)
        mov.keyframe_insert(data_path='location',frame=1)
        mov.location=view@Vector((tx-x,ty-y,0))
        mov.keyframe_insert(data_path='location',frame=61)
        for o in items:
            o.parent=mov
            if group==TEMP:
                for f,hidden in ((1,True),(26,False)):
                    o.hide_render=hidden
                    o.hide_viewport=hidden
                    for prop in ('hide_render','hide_viewport'):o.keyframe_insert(data_path=prop,frame=f)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


def inspect():
    mats={}
    inv=transform(c).inverted()
    result={}
    prefix='SM_'+c.ID+'_'
    for o in objects:
        assert o.name.startswith(prefix)
        assert not o.data.materials and not o.modifiers
        assert (o['part']==TEMP)==o.hide_render
        bm=bmesh.new()
        bm.from_mesh(o.data)
        assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>1e-8,o.name
        bm.free()
        o.data.calc_loop_triangles()
        current=(o.parent.matrix_world@o.matrix_basis) if o.parent else o.matrix_basis.copy()
        mats[o.name]=current
        result[o.name[len(prefix):]]=dict(group=o['part'],role=o['role'],
               pts=[list(inv@current@v.co) for v in o.data.vertices],tri=[list(t.vertices) for t in o.data.loop_triangles])
    for frame in (1,14,26,47,61,1):
        scene.frame_set(frame)
        boxes={}
        cam=scene.camera
        inv_cam=cam.matrix_world.inverted()
        for o in objects:
            current=(o.parent.matrix_world@o.matrix_basis) if o.parent else o.matrix_basis.copy()
            assert current.to_3x3()==mats[o.name].to_3x3()
            delta=(current.translation-mats[o.name].translation).length
            if frame==1:assert delta<1e-5
            if frame==61 and o.parent:
                assert not o.hide_render and not o.hide_viewport and delta>.05
                pts=boxes.setdefault(o['part'],[])
                pts.extend([inv_cam@current@v.co for v in o.data.vertices])
        if boxes:
            rect=[]
            for key,pts in boxes.items():
                x,y,_=zip(*pts)
                x1,x2,y1,y2=min(x),max(x),min(y),max(y)
                half=cam.data.ortho_scale*.5
                assert max(abs(x1),abs(x2))<half and max(abs(y1),abs(y2))<half*1310/1900
                for a,b,d,e in rect:assert x1>b or x2<a or y1>e or y2<d,key
                rect.append((x1,x2,y1,y2))
            print('Disjoint rectangles',len(rect))
    print('PASS solids',len(result),'temporary',sum(o['part']==TEMP for o in objects),
          'faces',sum(len(o['tri']) for o in result.values()),'origin',tuple(scene['origin']))
    dest.write_text(json.dumps(result,separators=(',',':')))


if dest.suffix=='.blend':spread()
else:inspect()
