"""Проверка сохранённой геометрии, кинематики и размеров второй пробы."""
from collections import Counter
import json
from math import cos, sin, radians, tan, pi, sqrt
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import section
from spec import (CHANNEL, BANK, DECKS, THICK, FALL, WIDTH, BASE, LENGTH, RIDGE, BACK,
                  FRONT, FRONT_R, REAR_R, HUB, TURN, turn_radii)

OUT=Path(sys.argv[sys.argv.index('--')+1])
log={}


def note(key,*values):
    rounded=[round(float(t),5) if isinstance(t,(np.number,float)) else t for t in values]
    print(key,*rounded,flush=True)
    log[key]=rounded


def switch(sc,frame=1):
    bpy.context.window.scene=sc
    sc.frame_set(frame)
    bpy.context.view_layer.update()


def validate_explosion(master):
    original={o.name:o for o in master.objects if o.type=='MESH'}
    for name in ('02_Assembly','03_Wheel'):
        sc=bpy.data.scenes[name]
        expected={k for k,o in original.items() if name=='02_Assembly' or o['step']=='03_Wheels_NearRear'}
        copies=[o for o in sc.objects if 'source' in o]
        assert len(copies)==len(expected) and {o['source'] for o in copies}==expected
        worst=0.
        for f in (1,18,40,58,77,100):
            switch(sc,f)
            for o in copies:
                source=original[o['source']]
                assert source.data==o.data
                target=source.matrix_world.copy()
                if f==100:
                    target.translation+=Vector(o['offset'])
                if f in (1,100):
                    worst=max(worst,max(abs(a-b) for A,B in zip(target,o.matrix_world) for a,b in zip(A,B)))
                assert abs(o.matrix_world.to_3x3().determinant()-1)<1e-5
        assert worst<1e-5
        note(name,len(copies),'linked, max transform error',worst)
    switch(master)


def points(o,local=False):
    return np.array([v.co if local else o.matrix_world@v.co for v in o.data.vertices],dtype=float)


def join_tree(objects):
    vs,fs,ids=[],[],[]
    for o in objects:
        off=len(vs)
        vs.extend(o.matrix_world@v.co for v in o.data.vertices)
        for tri in o.data.loop_triangles:
            fs.append(tuple(off+i for i in tri.vertices))
            ids.append(o.name)
    return vs,fs,ids


def collision(meshes, other, offset=Vector()):
    v,f,_=join_tree(meshes)
    w,g,_=join_tree(other)
    a=BVHTree.FromPolygons([p+offset for p in v],f,all_triangles=True)
    b=BVHTree.FromPolygons(w,g,all_triangles=True)
    return bool(a.overlap(b))


def spin_bound(fixed,parts):
    """Для любой фазы колеса. Берём поперечный вынос по полосам Z до 5 мм."""
    c,s=cos(radians(TURN)),sin(radians(TURN))
    worst=(1.,'')
    vs=np.vstack([points(o) for o in parts])
    inner=np.abs(vs[:,1]).min()
    radius=np.hypot(vs[:,0]-FRONT,vs[:,2]-FRONT_R).max()
    for o in fixed:
        ps=points(o)
        lower=ps[:,2].min()
        if lower>=FRONT_R+radius:
            continue
        a,b=ps[np.asarray([e.vertices[:] for e in o.data.edges])].transpose(1,0,2)
        for z in np.arange(lower,min(FRONT_R+radius,ps[:,2].max()),.005):
            top=z+.005
            # Максимум |Y| усечённого тела достигается в вершине или на пересечении с ребром.
            inside=np.abs(ps[ps[:,2]<=top,1]).max()
            mask=(a[:,2]<top)!=(b[:,2]<top)
            if np.any(mask):
                p,q=a[mask],b[mask]
                hit=p[:,1]+(q[:,1]-p[:,1])*(top-p[:,2])/(q[:,2]-p[:,2])
                inside=max(inside,np.abs(hit).max())
            reach=sqrt(max(0,radius**2-(z-FRONT_R)**2))
            worst=min(worst,(inner*c-s*reach-inside,o.name))
    return worst


def sweep(master):
    switch(master)
    objects=[o for o in master.objects if o.type=='MESH']
    movers=[o for o in objects if o['steers'] and o.name not in
            ('SM_Wagon_WearRing','SM_Wagon_PivotBed')]
    fixed=[o for o in objects if not o['steers'] and 'King' not in o.name and
           points(o)[:,0].max()>.40 and points(o)[:,2].min()<1.19]
    mv,mf,mi=join_tree(movers)
    sv,sf,si=join_tree(fixed)
    moving=BVHTree.FromPolygons(mv,mf,all_triangles=True)
    def hits(angle):
        c,s=cos(radians(angle)),sin(radians(angle))
        rotated=[(FRONT+(x-FRONT)*c+y*s,-(x-FRONT)*s+y*c,z) for x,y,z in sv]
        hull=BVHTree.FromPolygons(rotated,sf,all_triangles=True)
        return {(mi[i],si[j]) for i,j in moving.overlap(hull)}
    root=master.objects['PIVOT_Front']
    for sign in (-1,1):
        for i in range(10*TURN+1):
            angle=sign*i/10
            contact=hits(angle)
            assert not contact,(angle,contact)
        stop=hits(sign*(TURN+.1))
        assert stop=={('SM_Wagon_Stop','SM_Wagon_FrontBolster')},stop
        note('limit_deg',sign*TURN,'first blocked sample',sign*(TURN+.1))
        root.rotation_euler.z=radians(27*sign)
        bpy.context.view_layer.update()
        assert abs(root.matrix_world.to_euler().z-radians(sign*TURN))<1e-5
        root.rotation_euler.z=0
        bpy.context.view_layer.update()
    for kind in ('Felloe','Shoe','Nail'):
        wheel=[o for o in movers if 'NearFront_'+kind in o.name]
        gap,target=spin_bound(fixed,wheel)
        note('spin_margin_mm_'+kind,gap*1000,target)
        assert gap>0,kind
    # Отдельная сменная насадка. Проверяем огибающую любого вращения, включая нижние поперечины.
    from bodies import body
    from parts import mesh
    rack=[]
    for _,key,_,geo in body('Leiter',0):
        part=bpy.data.objects.new(key,mesh(key,geo))
        rack.append(part)
    for kind in ('Felloe','Shoe','Nail'):
        wheel=[o for o in movers if 'NearFront_'+kind in o.name]
        gap,target=spin_bound(rack,wheel)
        note('rack_margin_mm_'+kind,gap*1000,target)
        assert gap>0,kind
    rack_vertices=np.vstack([points(o) for o in rack])
    note('rack_min_max',*rack_vertices.min(axis=0),*rack_vertices.max(axis=0))
    for angle in (18,TURN):
        rear=BASE/tan(radians(angle))
        root.rotation_euler.z=radians(angle)
        bpy.context.view_layer.update()
        vs=np.vstack([points(o) for o in objects])
        rs=np.hypot(vs[:,0]-BACK,vs[:,1]-rear)
        note('envelope_'+str(angle),rear,turn_radii(angle)[1],rs.min(),rs.max(),rs.max()-rs.min())
        rail=np.hypot(rack_vertices[:,0]-BACK,rack_vertices[:,1]-rear)
        assert rail.min()>rs.min() and rail.max()<rs.max()
        root.rotation_euler.z=0
        bpy.context.view_layer.update()


def wagon(master):
    switch(master)
    obs={o.name[9:]:o for o in master.objects if o.type=='MESH'}
    body={name:points(o) for name,o in obs.items()}
    v=np.vstack(list(body.values()))
    lo=v.min(axis=0)
    hi=v.max(axis=0)
    note('envelope_m',*(hi-lo),'lowest mm',lo[2]*1000)
    assert np.allclose(hi-lo,(LENGTH,WIDTH,RIDGE),atol=.00001)
    assert sum(o.get('item_id')=='item.rim' for o in master.objects)==1
    assert len([k for k in body if k.startswith('Weave')])==22
    assert len([k for k in body if k.startswith('Stake')])==28
    for label in ('NearRear','NearFront','FarRear','FarFront'):
        part_names=Counter(k[len(label)+1:].split('_')[0] for k in body if k.startswith(label+'_'))
        assert tuple(part_names[x] for x in ('Nail','Spoke','Felloe','Shoe'))==(24,12,6,6)
    for label,x,r in (('NearFront',FRONT,FRONT_R),('NearRear',BACK,REAR_R)):
        rim=np.vstack([q for k,q in body.items() if k.startswith(label) and ('Shoe' in k or 'Nail' in k)])
        distances=np.hypot(rim[:,0]-x,rim[:,2]-r)
        note('rolling_protrusion_mm_'+label,(distances.max()-r)*1000)
        assert abs(distances.max()-r)<.00001
        # Последний косяк вставляется между двумя уже сидящими. Гвозди и шины ещё не поставлены.
        o=obs[label+'_Felloe_00']
        adjacent=[obs[label+'_'+q] for q in ('Spoke_00','Spoke_01','Felloe_05','Felloe_01')]
        v=Vector((cos(pi/12),0,sin(pi/12)))
        for d in range(1,61):
            assert not collision([o],adjacent,v*(d/1000)),(label,'fit',d)
        note('felloe_motion_'+label,'free at 1..60 mm')
    def low(k,i=2): return body[k][:,i].min()
    def high(k,i=2): return body[k][:,i].max()
    opening=low('Plank_3')-high('Kingpin')
    lift=high('Reach')-low('Kingpin')
    gap=low('Plank_4',1)-high('Plank_2',1)-np.ptp(body['Kingpin'][:,1])
    note('kingpin_mm',opening*1000,lift*1000,gap*1000,(low('FrontAxle')-low('Kingpin'))*1000)
    assert gap>0 and obs['Plank_3']['removable']
    # Без средней доски и запорных деталей. Край отверстия проверен как часть бруса.
    fixed=[o for k,o in obs.items() if 'King' not in k and k!='Plank_3'
           and np.abs(body[k][:,1]).min()<.065 and high(k,0)>1.07 and low(k,0)<1.17]
    for dz in np.linspace(.001,lift+.005,54):
        assert not collision([obs['Kingpin']],fixed,Vector((0,0,dz))),dz
    assert low('KingKey')>low('Kingpin') and high('KingKey')<low('KingWasher')
    for axle in ('FrontAxle','RearAxle'):
        assert abs(np.ptp(body[axle][:,1])-WIDTH)<.00001
    note('eye_gap_mm',(low('EndBand_1',0)-high('Yoke',0))*1000)
    assert low('EndBand_1',0)>high('Yoke',0) and not collision([obs['Yoke']],[obs['Stud_1']])
    for title,span in (('yard',2.8),('passage',3.1),('bridge',5.5),('trial',2.85),('planks',DECKS[1])):
        room=(span-hi[1]+lo[1])/2
        note(title+'_margin_m',room,room-.62)
    sweep(master)


def street():
    sc=bpy.data.scenes['04_Street']
    switch(sc)
    def obj(k): return sc.objects['SM_'+k]
    def vertices(name):
        o=obj(name)
        return points(o)-np.array(o.parent.location)
    def lo(k,i=2): return vertices(k)[:,i].min()
    def hi(k,i=2): return vertices(k)[:,i].max()
    for root in sorted((o for o in sc.objects if o.name.startswith('BASE_')),key=lambda o:o.name):
        vs=np.vstack([points(o)-np.array(root.location) for o in root.children])
        note(root.name+'_bounds_m',*vs.min(axis=0),*vs.max(axis=0))
    grip=vertices('Well_Grip')
    radial=np.sqrt(grip[:,0]**2+grip[:,1]**2+(grip[:,2]-1.53)**2).max()
    note('well_mm',radial*1000,(lo('Well_Post_1')-0.031)*1000,(hi('Well_Cap')-lo('Well_Pail'))*1000)
    assert radial<=.900 and hi('Well_Foot_1')-lo('Well_Post_1')>.08
    assert not collision([obj('Well_Post_1')],[obj('Well_Foot_1')],Vector((0,0,.001)))
    assert hi('Well_Rope')>1.65 and lo('Well_Rope')<.84
    # Ведро на упрощённом вертикальном ходу. Дужка остаётся ниже нижней огибающей каната.
    lift=hi('Well_Cap')+.012-lo('Well_Pail')
    rise=1.53-.106-.018-hi('Well_Handle_1')-lift
    room=.35-.115-.125
    note('well_lift_mm',lift*1000,rise*1000,room*1000)
    assert min(rise,room)>0
    pail=[o for o in sc.objects if 'Well_Pail' in o.name or 'Well_Handle' in o.name or o.name=='SM_Well_Bottom']
    for dz in np.linspace(0,lift,50):
        assert not collision(pail,[obj('Well_Cap'),obj('Well_Drum')],Vector((0,0,dz)))
    axis_y=(hi('Stall_Pin_1',1)+lo('Stall_Pin_1',1))/2
    axis_z=(hi('Stall_Pin_1')+lo('Stall_Pin_1'))/2
    raised=axis_z+axis_y-lo('Stall_Leaf_4',1)
    gaps=(lo('Stall_Lintel')-raised,lo('Stall_Jamb_1',0)-hi('Stall_Leaf_3',0))
    note('stall_gap_mm',*(g*1000 for g in gaps))
    assert min(gaps)>0 and max(gaps)<.007
    assert not collision([obj('Stall_Pin_1')],[obj('Stall_Jamb_1'),obj('Stall_Leaf_0')])
    note('ladder_mm',(hi('Ladder_Rung_3',0)-lo('Ladder_Stile_1',0))*1000,
         (lo('Ladder_Stop',1)-hi('Ladder_Stile_1',1))*1000)
    assert not collision([obj('Ladder_Rung_3')],[obj('Ladder_Stile_1')])
    assert hi('Ladder_Rung_3',0)-lo('Ladder_Stile_1',0)>.06
    for ident,width in zip(('Walk','Cart'),DECKS):
        boards=[o for o in sc.objects if o.name.startswith('SM_'+ident+'_Board_')]
        allv=np.vstack([points(o) for o in boards])
        top=allv[:,2]+FALL*allv[:,1]
        span=np.ptp(allv[:,0])
        clearance=CHANNEL/2-hi(ident+'_Cleat_1',0)
        note('crossing_'+ident,len(boards),span,CHANNEL,(span-CHANNEL)/2,
             np.ptp(allv[:,1]),np.ptp(top),np.ptp(allv[:,1])*FALL,clearance)
        assert clearance>0 and abs(span-CHANNEL-2*BANK)<1e-5
        assert abs(np.ptp(top)-THICK)<1e-5 and abs(np.ptp(allv[:,1])-width)<.005


if __name__=='__main__':
    section.main()
    home=bpy.data.scenes['01_Wagon']
    validate_explosion(home)
    wagon(home)
    street()
    (OUT/'measures.json').write_text(json.dumps(log,indent=2))
    print('PASS gear')
