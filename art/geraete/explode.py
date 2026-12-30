"""Разбор на связанных копиях деталей. Исходная геометрия на кадре 1, разнос на 100."""
from math import pi, cos, sin
from mathutils import Vector
import bpy
from parts import box, beam
from spec import BACK, FRONT, FRONT_R, REAR_R


def shift(o):
    name=o.name
    n=int(o['step'][:2])
    if n==1:
        if 'WearRing' in name:
            return (0,0,.19)
        return (0,0,0)
    if n==2:
        if 'KingWasher' in name or 'KingKey' in name:
            return (.28,-.35 if 'Key' in name else -.18,.07)
        if 'Kingpin' in name:
            return (.41,0,.73)
        return (0,0,.59 if 'Reach' in name else .32)
    if n==3:
        return (0,-.86 if 'Near' in name else .86,0)
    if n==4:
        d=1.09 if 'Washer' in name else 1.24
        return (0, -d if 'Near' in name else d, .10 if 'Key' in name else 0)
    if n==5:
        return (.36,0,0)
    if n==6:
        if 'Rail' in name:
            return (0,0,.59)
        return (0,0,1.28 if 'Plank' in name else .93)
    if n==7:
        return (0,-.32 if '_-1' in name else .32,1.56)
    if n==8:
        return (0,0,1.95)
    return (0,0,3.21)


def radial(o):
    last=o.name.split('_')
    kind=last[3]
    if kind=='Hub':
        return (0,0,0)
    if kind.startswith('Band'):
        return (0,-.34 if kind.endswith('Out') else .34,0)
    j=int(last[4])
    if kind=='Spoke':
        a,r=j*pi/6,.155
    elif kind=='Felloe':
        a,r=pi/12+j*pi/3,.425
    else:
        a,r=pi/4+j*pi/3,.765
        if kind=='Nail':
            b=a+(-23,-8,8,23)[int(last[5])]*pi/180
            return r*cos(a)+.127*cos(b),0,r*sin(a)+.127*sin(b)
    return r*cos(a),0,r*sin(a)


def copy_to(sc,original,group,delta,step):
    name=sc.name[:2]+'_'+group
    if name not in bpy.data.collections:
        c=bpy.data.collections.new(name)
        sc.collection.children.link(c)
    new=bpy.data.objects.new('SM_'+sc.name[:2]+'_'+original.name[3:],original.data)
    bpy.data.collections[name].objects.link(new)
    new.matrix_world=original.matrix_world.copy()
    new.color=original.color
    new['source']=original.name
    new['step']=step
    new['role']=original['role']
    new['offset']=list(delta)
    # Обратная сборке очередь. Переход служит осмотру, траектории условны.
    new.keyframe_insert(data_path='location',frame=1)
    new.keyframe_insert(data_path='location',frame=2+(9-step)*8)
    new.location+=Vector(delta)
    new.keyframe_insert(data_path='location',frame=30+(9-step)*8)
    new.keyframe_insert(data_path='location',frame=100)


def make(master,scene,frame):
    assembly=scene('02_Assembly')
    wheel=scene('03_Wheel')
    bpy.context.window.scene=master
    bpy.context.view_layer.update()
    for ob in master.objects:
        if ob.type!='MESH':
            continue
        copy_to(assembly,ob,ob['step'],shift(ob),int(ob['step'][:2]))
        if ob['step']=='03_Wheels_NearRear':
            kind=ob.name.split('_')[3]
            step={'Hub':1,'BandIn':2,'BandOut':2,'Spoke':3,'Felloe':5,'Shoe':7,'Nail':9}[kind]
            copy_to(wheel,ob,f'{step:02}_'+kind,radial(ob),step)
    bpy.context.window.scene=assembly
    # Временные козлы под внутренней гранью каждой оси. В сборной сцене их нет.
    group='02_00_Trestles'
    for i,(x,r,h) in enumerate(((BACK,REAR_R,.08),(FRONT,FRONT_R,.07))):
        top=r-h
        box(group,f'Trestle_{i}_Seat','stand',(x,0,top-.038),(.18,1.08,.076))
        for d in (-1,1):
            for e in (-1,1):
                beam(group,f'Trestle_{i}_Leg_{d}_{e}','stand',
                     (x+e*.164,d*.45,.014),(x+e*.051,d*.45,top-.076),.063,.068)
    for sc,eye,size in ((assembly,(.62,-1,.426),(1860,1810)),
                        (wheel,(.52,-1,.32),(1480,1460))):
        bpy.context.window.scene=sc
        sc.frame_start=1
        sc.frame_end=100
        sc.frame_set(100)
        frame(sc,eye,size)
        sc.timeline_markers.new('Assembled',frame=1)
        sc.timeline_markers.new('Exploded',frame=100)
