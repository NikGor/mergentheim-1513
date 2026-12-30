"""Разнести подлинные части кадра 1 без изменения масштаба. Вторая поза на кадре 61."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from parts import PREFIX, local

# Центры проекций в метрах относительно камеры. Независимы от физической очередности.
TARGET={
 'sole':(1,-55), 'base':(51,-28), 'choir':(21,-24.5), 'ribs':(22,-6.8), 'skin':(22,5.6),
 'eastframe':(23,16),'eastcover':(23,27),
 'piers':(-6,-38), 'arc':(-6,-24), 'west':(-56,-6), 'east':(-42,-6),
 'south':(-40,-28), 'north':(-18,-10), 'high':(-6,5),
 'seat':(-8,15.2),'frame':(-9,26.8),'odd':(-42,29),'lath':(-9,41.8),
 'left':(-42,15),'right':(26,37),'southroof':(-43,43),'northroof':(27,45),
 'ridgeS':(-28,58),'ridgeN':(9,58),
 'tower':(51,-6),'belfry':(38,-1),'tip':(51,17),'cap':(51,29),
 'anna':(22,-40),'lean':(36,-32),'crib':(2,-9),'scaffold':(-51,-43)
}


def part(ob):
    group=ob['part']
    name=ob.name.removeprefix(PREFIX)
    code=group[:2]
    if code=='07':
        if group.endswith('Gable'):return 'west' if name.startswith('West') else 'east'
        return 'south' if name.startswith('S_') else 'north'
    if code=='04':
        return {'04_ChoirRoof':'eastframe','04_Web':'skin','04_Vault':'ribs'}[group]
    if code=='11':return 'left' if name.startswith('S_') else 'right'
    if code=='13':
        if name.startswith(('S_WestDrain','S_RidgeReturn')):return 'ridgeS'
        return {'S_LowCover':'southroof','N_LowCover':'northroof',
                'S_HighCover':'ridgeS','N_HighCover':'ridgeN'}.get(name,'eastcover')
    if code=='15':return 'cap' if name.startswith('HelmPlane') else 'tip'
    if group=='14_BellFrame':return 'belfry'
    if group=='16_AnnaRoof':return 'lean'
    if group=='10_Trusses_Gable':return 'odd'
    return {'01':'sole','02':'base','03':'choir','05':'piers','06':'arc',
            '08':'high','09':'seat','10':'frame','12':'lath','14':'tower',
            '16':'anna','18':'crib','19':'scaffold'}[code]


def run(dest):
    if dest.exists():raise FileExistsError(dest)
    s=bpy.context.scene
    s.frame_start=1
    s.frame_end=61
    s.timeline_markers.new('01 · Остов',frame=1)
    s.timeline_markers.new('02 · Взрыв-схема',frame=61)
    collection=bpy.data.collections.new('COL_00_Assembly')
    s.collection.children.link(collection)
    cam=s.camera
    d=Vector((49,-103,42)).normalized()
    center=local((23,0,15.0))
    cam.location=center+d*220
    cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_matrix()
    inv=rot.transposed()
    s.render.resolution_x=2000
    s.render.resolution_y=2060
    for f,span in ((1,69.),(61,140.)):
        cam.data.ortho_scale=span
        cam.data.keyframe_insert(data_path='ortho_scale',frame=f)
    all_parts={k:[] for k in TARGET}
    for c in bpy.data.collections:
        if c.name.startswith(('COL_18','COL_19')):
            c.hide_viewport=False
            c.hide_render=False
    bpy.context.view_layer.update()
    for ob in s.objects:
        if ob.type!='MESH' or ob['part'].startswith('17'):continue
        label=part(ob)
        all_parts[label].append(ob)
        if label in ('crib','scaffold'):
            for f,hidden in ((1,True),(37,False)):
                ob.hide_viewport=hidden
                ob.hide_render=hidden
                for field in ('hide_viewport','hide_render'): ob.keyframe_insert(data_path=field,frame=f)
    for k,obs in all_parts.items():
        pts=[inv@(o.matrix_world@v.co-center) for o in obs for v in o.data.vertices]
        xs,ys,_=zip(*pts)
        x,y=TARGET[k]
        v=rot@Vector((x-(max(xs)+min(xs))/2,y-(max(ys)+min(ys))/2,0))
        e=bpy.data.objects.new('MOVE_'+k,None)
        e.empty_display_size=.1
        collection.objects.link(e)
        for o in obs:o.parent=e
        e.keyframe_insert(data_path='location',frame=1)
        e.location=v
        e.keyframe_insert(data_path='location',frame=61)
    s.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':run(Path(sys.argv[sys.argv.index('--')+1]).resolve())
