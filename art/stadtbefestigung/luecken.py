"""Продолжения пяти прясел. Метры L60, город справа вдоль пути, срез у готового торца неизменен."""
import json,sys
from pathlib import Path
import bpy
from mathutils import Vector as V
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import CITY,read_plan,Land,wall_collision,combine,move_to
from mesh import Batch,STONE,TILE,OAK,BOARD,NEW,CUT,material
from curtain import curtain,corners,DECK
from sanzen import save_col
from stonework import rubble

# Сторона существующего звена, отметки ремонтов от начала новой секции.
WORK=[
    ('OberOst','TauberRain','stadtmauer',0,13, .57, (5.,27.),9.,16.,.06),
    ('OberWest','GerberRain','stadtmauer',1,12, .85, (15.,),31.,8.,.18),
    ('BurgSued','GrabenRain','stadtmauer',1,15, .69, (9.,32.),18.,28.,.095),
    ('BurgHof','HofRain','schlossmauer-stadt',0,None, .77, (14.,),0.,0.,.11),
    ('BurgGraben','AueRain','schlossmauer-ost-sued',0,None, .49, (6.,31.),0.,0.,.045),
]

def xy(p):return V((p[0],-p[1]))
def coords(p):return [round(p.x,6),round(-p.y,6)]

def path_for(points,source,side,tower):
    anchor=xy(source['path'][side])
    cut=xy(source['cuts'][side])
    line=[xy(p) for p in points]
    if not side:line.reverse()
    def nearest(pt):
        choices=[]
        for i,(l,r) in enumerate(zip(line,line[1:])):
            u=r-l
            t=max(0.,min(1.,(pt-l).dot(u)/u.length_squared))
            choices.append(((l+u*t-pt).length,-i,t))
        d,i,t=min(choices)
        return -i,t
    i,t=nearest(anchor)
    line=[anchor]+[p for p in line[i+1:] if (p-anchor).length>.001]
    if tower:
        # Довести до створа серой башни. При замене её корпус займёт место внутри стены.
        center=sum(map(xy,tower),V((0,0)))/len(tower)
        k,t=nearest(center)
        line=line[:k+1]+[line[k].lerp(line[k+1],t)]
    path=[anchor]
    left=40.
    for q in line[1:]:
        length=(q-path[-1]).length
        if length>=left:
            path.append(path[-1].lerp(q,left/length))
            break
        if length>.001:path.append(q)
        left-=length
    origin=path[0].copy()
    local=[p-origin for p in path]
    return origin, (local,cut,None) if side else (local[::-1],None,cut)

def fence(name,path,ground,age,repairs,sag,lod):
    # Замковая ограда обрывается накрывной черепицей. Настила здесь нет.
    b=Batch(name,'Collision' if lod<0 else name)
    line,cuts=corners(*path)
    station=0.
    for j,(a,c) in enumerate(zip(line,line[1:])):
        span=(c-a).length
        n=1 if lod in (-1,2) else max(1,round(span/2.5))
        def p(u,y,z):
            q=a.lerp(c,u/span)
            v=q+cuts[j].lerp(cuts[j+1],u/span)*y
            sink=sag*max(0.,1-abs(station+u-11.)/6.) if z>4 else 0.
            return V((*v,ground(*q)+z-sink))
        def strip(l,r,w,h,k,key):
            b.solid(*[[p(u,y,z) for y,z in ((-w,h),(w,h),(w,k),(-w,k))] for u in (l,r)],key)
        for i in range(n):
            l,r=span*i/n,span*(i+1)/n
            b.age=age
            if lod==0:
                b.wet=.24
                strip(l,r,.60,-1.65,.71,STONE)
                b.wet=0.
                strip(l,r,.60,.71,5.25,STONE)
            else:
                strip(l,r,.60,-1.65,5.25,STONE)
            if lod<0:continue
            fix=any(l+station<=t<r+station for t in repairs)
            b.age=.19 if fix else age
            b.tone=1.16 if fix else .96
            strip(l,r,.66,5.25,5.4,TILE)
            b.tone=None
            if lod:continue
            for k in range(10):
                strip(l+(r-l)*k/10,r if k==9 and i==n-1 else l+(r-l)*(k+.991)/10,.605,5.397,5.43,TILE)
            if fix:
                for s in (-1,1):
                    for y,h,margin in [(1.26,.235,.28),(1.495,.146,.11),(1.641,.271,.42)]:
                        rubble(b,l+margin,r-margin,y,[h],438+i+int(y*70),
                               lambda q:p(q[0],s*(.6-q[1]),q[2]),back=.14,fresh=True)
        station+=span
    if lod==-1:save_col(b)
    else:b.finish()

def mortar(rows):
    # Две постели раствора в сантиметровых швах между замковыми моделями.
    axis=V((.869103,-.494631))
    cross=V((-axis.y,axis.x))
    for name,x,z,w,top in [('FugeNord',171.55,-86.25,.585,4.7),('FugeSued',175.875,-78.675,.60,4.25)]:
        rows.append(dict(id='joint_'+name.lower(),asset=name,kind='prop',status='accepted',
                         source='art/stadtbefestigung/Luecken.blend',points=[[x,z,.76]],distance=350,collision=True))
        for lod in (-1,0,1,2):
            layer='LOD'+str(lod)
            b=Batch(name,'Collision') if lod<0 else Batch(name+'_Body_'+layer,layer)
            def plug(l,r,lo,hi):
                corners=[axis*u+cross*v for u,v in ((l,-.055),(r,-.055),(r,.055),(l,.055))]
                b.solid(*[[(p.x,-p.y,h) for p in corners] for h in (lo,hi)],STONE)
            plug(-w,w,-5.73,top)
            if name=='FugeNord':
                plug(-w,-.31,top,5.765)
                plug(.52,w,top,5.695)
                if lod in (0,1):
                    plug(-.615,-.305,5.765,5.885)
                    plug(.52,w,5.695,5.765)
            elif lod>=0:
                plug(-.68,.68,top,4.545 if lod==0 else 4.435)
            if lod<0:save_col(b)
            else:b.finish()

def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    by={e['id']:e['subs'][0][0] for e in plan['L60']}
    previous={r['asset']:r for r in json.loads((HERE/'placement.json').read_text())}
    rows=[]
    for seed,(host,name,key,side,tower,age,repairs,blocked,retile,sag) in enumerate(WORK):
        line=by[key][::-1] if tower else by[key]
        origin,path=path_for(line,previous[host],side,by.get('turm-'+str(tower)))
        def level(q):return float(land.boden([(q.x,-q.y)])[0])
        base=level(origin)
        def ground(x,y):return level(origin+V((x,y)))-base
        points,cuts=corners(*path)
        length=sum((a-c).length for a,c in zip(points,points[1:]))
        rows.append(dict(id='curtain_'+name.lower(),asset=name,kind='wall',status='accepted',
                         source='art/stadtbefestigung/Luecken.blend',origin=coords(origin)+[round(base,6)],
                         street=coords(origin+V((0,-4))),house_tone=.899,path=[coords(origin+p) for p in points],
                         cuts=[coords(v.normalized()) for v in (cuts[0],cuts[-1])],
                         width=1.6 if tower else 1.2,walk_height=DECK if tower else None,length_m=round(length,6)))
        for lod in range(3):
            if tower:
                curtain(name,points,ground,path[1],path[2],701+seed,lod,name,
                        (age,repairs,blocked,retile,sag))
            else:fence(name,path,ground,age,repairs,sag,lod)
            remap={NEW:OAK,BOARD:OAK,CUT:'Limestone'}
            if lod:remap.update({CUT:STONE,'Limestone':STONE})
            if lod==2:remap[OAK]=STONE
            for o in bpy.data.collections[name].objects:
                for slot in o.material_slots:
                    mat=slot.material.name[4:]
                    slot.material=material(remap.get(mat,mat))
            ob=combine(name,'SM_'+name+'_Body_LOD'+str(lod))
            ob['length_m']=length
            move_to(ob,'LOD'+str(lod))
            tris=len(ob.data.loop_triangles)
            print(name,lod,round(length,3),tris,len(set(ob.data.materials)),round(tris/length,1))
            assert tris<=[375,100,12][lod]*length
        if tower:
            def joined(b):
                # Раздельное округление двух GLB оставляет щель для луча. Напуск COL 2 мм.
                direction=(points[0]-points[1] if side else points[-1]-points[-2]).normalized()
                cut=cuts[0 if side else -1]
                normal=V((cut.y,-cut.x)).normalized()
                if normal.dot(direction)<0:normal.negate()
                for pt in b.pts:
                    if abs(pt.xy.dot(normal))<.00015:
                        pt.xy+=normal*.002
                save_col(b)
            wall_collision(dict(paths=[path],ground=ground),[name],joined)
        else:fence(name,path,ground,age,repairs,sag,-1)
        bpy.data.collections.remove(bpy.data.collections[name])
    mortar(rows)
    for key in ('Collision','LOD1','LOD2'):
        col=bpy.data.collections[key]
        col.hide_viewport=col.hide_render=True
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Luecken.blend'),compress=True)
    (out/'luecken.json').write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    main(out)
