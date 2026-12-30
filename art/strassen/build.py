"""Сборка остова, разборки, водовода и отдельного игрового выреза. Запуск через tools/heavy.sh, см. README."""
import sys
import json
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
import bpy
import numpy as np
from mathutils import Vector
from layout import HERE, LAND, PALETTE, CROSS, PATCH, SOURCE
from parts import Parts, street, sills, junctions, DETAIL, LIFTS, VIEW
from water import ROUTES, profiles, datum, STEG_NEAR, STEG_FAR, DRAINS, drain_profiles, APSE
from runoff import CACHE


def linear(hexcolor):
    rgb=[int(hexcolor[i:i+2],16)/255 for i in (1,3,5)]
    return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]+[1.]


def init(scene):
    scene['source']=SOURCE
    scene.unit_settings.system='METRIC'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_x=1500
    scene.render.resolution_y=992
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='Standard'
    scene.render.threads_mode='FIXED'
    scene.render.threads=4
    scene.world=bpy.data.worlds.new(scene.name)
    scene.world.color=(.92,.9,.82)
    shading(scene.display.shading)


def shading(s):
    s.light='STUDIO'
    s.color_type='OBJECT'
    s.show_cavity=True
    s.cavity_type='BOTH'
    s.show_shadows=False
    s.show_specular_highlight=False
    s.background_type='WORLD'


def camera(scene,name,pos,target,scale=None):
    data=bpy.data.cameras.new(name)
    cam=bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)
    cam.location=pos
    cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    data.clip_end=1600
    data.clip_start=.025
    if scale:
        data.type='ORTHO'
        data.ortho_scale=scale
    else:
        data.lens=25
    scene.camera=cam
    return cam


def collections(scene,items):
    lookup={}
    for (group,role,stage,num),cells in items.items():
        name=f'SM_Road_{group}_{stage}'+(f'_{num:03}' if num else '')
        if group not in lookup:
            collection=bpy.data.collections.new(group)
            scene.collection.children.link(collection)
            lookup[group]=collection
        pts=[]
        faces=[]
        for cell in cells:
            start=len(pts)
            # У всех призм единая диагональ верхней и нижней грани.
            area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(cell[:4],cell[1:4]+cell[:1]))
            assert abs(area)>1e-8, (name,cell)
            order=(0,1,2,3) if area<0 else (0,3,2,1)
            pts.extend((cell[i+k][0],-cell[i+k][1],cell[i+k][2]) for k in (0,4) for i in order)
            shell=[(2,1,0),(3,2,0),(4,5,6),(4,6,7)]
            shell.extend((i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4))
            faces.extend(tuple(start+i for i in face) for face in shell)
        mesh=bpy.data.meshes.new(name)
        pos=np.asarray(pts)
        center=(pos.max(0)+pos.min(0))/2
        mesh.from_pydata((pos-center).tolist(),[],faces)
        assert not mesh.validate(), name
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        lookup[group].objects.link(obj)
        obj.location=center
        obj.color=linear(PALETTE[role])
        obj['role']=role
        obj['stage']=stage
        obj['cells']=len(cells)
    return lookup


def guides(scene):
    # Контрольная ось мостка, без его конструкции.
    p,q=STEG_NEAR,STEG_FAR
    h=-.89995333
    line=bpy.data.meshes.new('Axis_Steg_04')
    line.from_pydata([(x,-z,h) for x,z in (p,q)],[(0,1)],[])
    ref=bpy.data.objects.new(line.name,line)
    ref.show_in_front=True
    scene.collection.objects.link(ref)
    paths=[*ROUTES,*DRAINS,APSE]
    levels=[*profiles(LAND),*drain_profiles(LAND),LAND.boden(APSE)]
    names=['Inlet','West','East','Outlet','DirtyW','DirtyCentre','DirtyE','ApseFence']
    for name,points,bed in zip(names,paths,levels):
        mesh=bpy.data.meshes.new('Axis_'+name)
        mesh.from_pydata([(x,-z,h) for (x,z),h in zip(points,bed)],
                         [(i,i+1) for i in range(len(points)-1)],[])
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj.color=linear('#995232' if name.startswith('Dirty') else '#157e9a')
        obj.show_in_front=True
        scene.collection.objects.link(obj)


def play(scene,asset='strassen'):
    """Три сетки с общим нулём. Оболочка камня не дробит физику."""
    palette={'Earth':'Earth','Cobble':'Paving','Limestone':'Paving','Oak_Old':'Board','Oak_Fresh':'Gravel',
             'Water':'Bed'}
    if asset=="Spuren":
        palette.update(Sign="Earth",Straw="Earth")
    if asset=='wette':
        palette['Sign']='Earth'
    source={'Spuren':'Spuren','Ochsengasse':'ochsen','wette':'pond','strassen':'street','upperdeck':'upperdeck'}[asset]
    with np.load(CACHE/(source+'.npz')) as data:
        for name,keys in [('SM_strassen_ground_LOD0',[k for k in palette if k!='Water']),
                          ('SM_strassen_stream_LOD0',['Water']),('COL_strassen',['COL'])]:
            keys=[k for k in keys if k in data]
            if not keys:
                continue
            name=name.replace('strassen',asset)
            rows=np.concatenate([data[k] for k in keys])
            loop=rows.reshape(-1,rows.shape[-1])
            pts,idx=np.unique(loop[:,:3]*[1,-1,1],axis=0,return_inverse=True)
            mesh=bpy.data.meshes.new(name)
            mesh.from_pydata(pts.tolist(),[],idx.reshape(-1,3).tolist())
            assert not mesh.validate(), name
            mesh.update()
            tags=mesh.attributes.new('Part','INT','FACE')
            tags.data.foreach_set('value',np.concatenate([data['role_'+k] for k in keys]).astype(np.int32))
            obj=bpy.data.objects.new(name,mesh)
            scene.collection.objects.link(obj)
            if name.startswith('COL_'):
                obj.display_type='WIRE'
                obj.hide_render=True
                continue
            offset=0
            colors=np.empty(len(mesh.polygons),np.int32)
            for i,key in enumerate(keys):
                mat=bpy.data.materials.get('MAT_'+key) or bpy.data.materials.new('MAT_'+key)
                mat.diffuse_color=linear(PALETTE[palette[key]])
                mesh.materials.append(mat)
                size=len(data[key])
                colors[offset:offset+size]=i
                offset+=size
            mesh.polygons.foreach_set('material_index',colors)
            uv=mesh.uv_layers.new(name='UVMap')
            uv.data.foreach_set('uv',np.ascontiguousarray(loop[:,3:5],np.float32).ravel())
            if np.any(loop[:,9]):
                tone=mesh.uv_layers.new(name='Piece')
                tone.data.foreach_set('uv',np.ascontiguousarray(loop[:,9:11],np.float32).ravel())
                mesh.uv_layers.active_index=0
                mesh.uv_layers[0].active_render=True
            wear=mesh.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
            wear.data.foreach_set('color',np.ascontiguousarray(loop[:,5:9],np.float32).ravel())
            mesh.color_attributes.active_color=wear
            mesh.update()
    if asset=='wette':
        camera(scene,'Wette_Eye',(-28,-148,2.65),(-23,-148,.87))
    elif asset=='upperdeck':
        camera(scene,'UpperDeck_Eye',(-10,-193.8,4.25),(-10.55,-196.40,2.66))
    else:
        camera(scene,'Game_Eye',(-21,-70,1.94),(-15,-68,.22))


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    lane=bpy.context.scene
    lane.name='01_Street'
    init(lane)
    groups=collections(lane,street().items)
    # Отдельные межевые сечения не накладываем на условные красные линии.
    sillscene=bpy.data.scenes.new('05_Sills')
    init(sillscene)
    nodes=Parts()
    sills(nodes,json.loads((CACHE/'facades.json').read_text()))
    collections(sillscene,nodes.items)
    camera(sillscene,'Door_254',(-63,-61,1.3),(-63.9,-59.2,.43),2.6)
    # Отметка защищённого места на плане, отсутствует в рендере.
    cross=bpy.data.objects.new('Reserve_1382',None)
    cross.empty_display_type='CIRCLE'
    cross.empty_display_size=.65
    cross.location=(CROSS[0],-CROSS[1],datum(CROSS[1]))
    lane.collection.objects.link(cross)
    camera(lane,'Lane_Eye',(-49,-66,2.1),(-14,-71,.35))
    camera(lane,'West_Crossing',(-29,-79,8),(-16.5,-69,.25),12)
    cam=camera(lane,'Street_Overview',(-49,-141,88),(-42,-64,.20),117)
    detail=bpy.data.scenes.new('02_Assembly')
    init(detail)
    lifts={}
    for i,stage in enumerate(LIFTS,1):
        lifts[stage]=bpy.data.collections.new(f'{i:02}_{stage}')
        detail.collection.children.link(lifts[stage])
    for original in groups[DETAIL].objects:
        obj=original.copy()
        obj.name=original.name.replace('SM_Road_', 'SM_Assembly_')
        obj['source']=original.name
        obj.location.z+=LIFTS[obj['stage']]
        lifts[obj['stage']].objects.link(obj)
    center=Vector(((PATCH[0]+PATCH[1])/2,-(PATCH[2]+PATCH[3])/2,2.75))
    camera(detail,'Assembly',center+9*Vector(VIEW),center,8.35)
    detail.render.resolution_x=970
    detail.render.resolution_y=1440
    ref=bpy.data.scenes.new('03_Water')
    init(ref)
    sample=Parts()
    junctions(sample)
    collections(ref,sample.items)
    guides(ref)
    camera(ref,'UpperGate',(-20,-200,8),(-10,-190.5,2),18)
    camera(ref,'HaderGate',(35,222,6),(45,231.5,-1),18)
    game=bpy.data.scenes.new('04_Game')
    init(game)
    play(game)
    pool=bpy.data.scenes.new('06_Wette')
    init(pool)
    play(pool,'wette')
    upper=bpy.data.scenes.new('07_Upper')
    init(upper)
    play(upper,'upperdeck')
    from pond import workshop
    boxes=Parts()
    workshop(boxes)
    collections(ref,boxes.items)
    camera(ref,'Ducts',(-23,-145,8),(-19,-147,.8),18)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                shading(space.shading)
                space.overlay.show_overlays=False
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                space.region_3d.view_perspective='ORTHO'
                space.region_3d.view_location=(-42,-64,.20)
                space.region_3d.view_distance=62
                space.clip_start=.015
                space.clip_end=1800
    for scene in bpy.data.scenes:
        print(scene.name,len(scene.objects),'objects')
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'strassen.blend'),compress=True)


if __name__=='__main__':
    build()
