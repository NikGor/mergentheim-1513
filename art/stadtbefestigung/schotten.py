"""№ 8. Местный X на север вдоль L60, Y к полю. У хода отметки от оси стены."""
import sys,json,random
from math import sin,cos,pi,atan2,ceil,hypot
from pathlib import Path
import bpy
from mathutils import Vector as V
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import CITY, read_plan, Land, combine, move_to, wall_collision
from mesh import Batch,BOARD,STONE,OAK,NEW,CUT,TILE,material,frame
from curtain import curtain,corners,DECK
from sanzen import save_col,split_stone

WALL='SchottenNord'
TOWER='Tower08'
EAVE=10.46
POST=7.34
TAU=2*pi

def site():
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    by={e['id']:e['subs'][0][0] for e in plan['L60']}
    def xy(q):return V((q[0],-q[1]))
    line=list(map(xy,by['stadtmauer']))
    i=line.index(V((-232.,25.5)))
    bend=line[i]
    south,north=line[i+1],line[i-1]
    x=(bend-south).normalized()
    y=V((-x.y,x.x))
    center=sum(map(xy,by['turm-8']),V((0,0)))/len(by['turm-8'])+y
    assert abs((bend-center).dot(y)-1.8)<.001
    def local(q):
        v=q-center
        return V((v.dot(x),v.dot(y)))
    def height(p):return float(land.boden([(p.x,-p.y)])[0])
    h=height(center+y*1.8)
    def ground(u,v):return height(center+x*u+y*v)-h
    base=frame((*center,h),atan2(x.y,x.x))
    west=next(r for r in json.loads((HERE/'west.json').read_text()) if r['asset']=='WestNord')
    start=local(xy(west['path'][-1]))
    end=local(bend+(north-bend).normalized()*2.52)
    path=[start,V((-1.82,1.8)),V((1.82,1.8)),local(bend),end]
    return dict(base=base,paths=[(path,None,None)],ground=ground)

def rows(layout):
    base=layout['base']
    def coords(p):return [round(p.x,6),round(-p.y,6)]
    def row(key,name,kind,**kw):
        return dict(id=key,asset=name,kind=kind,status='accepted',source='art/stadtbefestigung/Schottenthurm.blend',
                    origin=coords(base@V((0,-2 if name==TOWER else 0,0)))+[round(base.translation.z,6)],
                    street=coords(base@V((0,-4,0))),house_tone=.899,**kw)
    line,cuts=corners(*layout['paths'][0])
    return [row('tower_08',TOWER,'complex',replaces=['SM_turm-8']),
            row('curtain_schotten_north',WALL,'wall',path=[coords(base@p.to_3d()) for p in line],
                cuts=[coords(base.to_3x3()@n.normalized().to_3d()) for n in (cuts[0],cuts[-1])],
                width=1.6,walk_height=DECK,length_m=round(sum((a-b).length for a,b in zip(line,line[1:])),6))]

def polar(a,r,z):
    return V((sin(a)*r,cos(a)*r,z))

def sector(b,a,c,lo,hi,r,R,inner,key=STONE,splay=(0.,0.)):
    b.solid(*[[polar(t,r,lo),polar(t,R,hi),polar(t+d,inner,hi),polar(t+d,inner,lo)]
              for t,d in zip((a,c),splay)],key)

def radius(z):
    return 2.-.015*min(1,max(z,0)/10)+.074*max(0,1-max(0,z)/1.28)

def shell(b,lod,join=1.):
    # Ствол врезан в стену. От уровня настила до дубового подхвата свободны оба плеча.
    n={-1:20,0:64,1:40,2:16}[lod]
    def band(lo,hi,start=0,end=TAU,windows=()):
        count=round(n*(end-start)/TAU)
        points=[start+(end-start)*i/count for i in range(count+1)]
        reveal={}
        for angle,width in windows:
            l,r=angle-width/4,angle+width/4
            points=[t for t in points if abs(t-angle)>.145]+[l,r]
            reveal[l]=-.087
            reveal[r]=.087
        points.sort()
        for u,v in zip(points,points[1:]):
            if u in reveal and reveal[u]<0:continue
            sector(b,u,v,lo,hi,radius(lo),radius(hi),1.59,STONE,(reveal.get(u,0),reveal.get(v,0)))
    if lod==-1:
        b.solid(*[[polar(i*TAU/n,2.025,z) for i in range(n)] for z in (-1.6,4.54)],STONE)
        band(4.54,10.46,1.19,TAU-1.19)
        band(7.,10.46,-1.19,1.19)
        return
    if lod==2:
        b.solid(*[[polar(i*TAU/n,radius(z),z) for i in range(n)] for z in (-1.6,EAVE)],STONE)
        return
    for lo,hi in [(-1.6,0),(0,1.28),(1.28,4.54)]:band(lo,hi)
    for lo,hi,win in [(4.54,5.51,()),(5.51,6.17,[(1.94,.115)]),(6.17,6.97,())]:
        band(lo,hi,1.19,TAU-1.19,win)
    for lo,hi,win in [(6.97,7.15,()),(7.15,7.67,[(3.32,.124)]),(7.67,8.64,()),
                      (8.64,9.42,[(.57,.14),(2.34,.185),(4.06,.14),(5.29,.127)]),(9.42,10.28,())]:
        band(lo,hi,windows=win)
    if lod:return
    # Несколько тычков, наполовину в теле стены и наполовину в кривой версте.
    rng=random.Random(813)
    for side in (-1,1):
        for k,z in enumerate([.38,.61,1.56,2.18,2.44,3.83,4.11]):
            # Лицевой излом проходит через пересечение цилиндра и стены.
            # На полевой стороне длинная постель уходит под обе версты.
            r=radius(z)
            angle=rng.uniform(1.19,1.35) if join==1. else rng.uniform(.68,.81)
            edge=(r*r-join*join)**.5
            u=rng.uniform(.016,.038)
            v=edge+rng.uniform(.26,.55)
            h=rng.uniform(.13,.21)
            rim=[(r*sin(angle),r*cos(angle)-u),(edge-u,join-u),(v-.033,join-u),
                 (v,join+.01),(v-.02,join+.26),(edge-.25,join+.31),(r*sin(angle)-.24,r*cos(angle)+.14)]
            b.tone=rng.uniform(.86,.99)
            b.solid(*[[(side*x,y,t) for x,y in rim] for t in (z,z+h)],'Limestone',age=.68)
            b.tone=None
    # Вычинка над сырым основанием. Края рядов уступами уходят в старый бут.
    for z,h,edges in [(.42,.27,[5.32,5.64,6.31,6.78]),(.69,.13,[5.16,5.86,6.16,6.97]),
                      (.82,.22,[5.43,5.76,6.46,6.84]),(1.04,.105,[5.56,6.05,6.52])]:
        for l,r in zip(edges,edges[1:]):
            # Несколько хорд держат лицо на цилиндре даже у длинного камня.
            n=ceil((r-l)/.119)
            b.tone=rng.uniform(.835,.943)
            offset=rng.uniform(.003,.008)
            def rim(t):
                arc=[(l+.007+(r-l-.014)*k/n)/2 for k in range(n+1)]
                return [polar(a,radius(t)+offset,t) for a in arc]+[polar(a,1.88,t) for a in reversed(arc)]
            b.solid(rim(z+.006),rim(z+h-.005),'Limestone',age=.37)
            b.tone=None
    for a,z,h in [(1.94,5.51,.66),(3.32,7.15,.52),(.57,8.64,.78),(2.34,8.64,.78),(4.06,8.64,.78),(5.29,8.64,.78)]:
        for t in (z-.115,z+h):
            split_stone(b,-.23,.23,t,t+.115,-.044,.18,rng,lambda p:polar(a+p[0]/2,1.99-p[1],p[2]),.96,.59)

def stair(b,lod,post=POST):
    rise=(post-DECK)/2
    count=round(rise/.19)
    landing=DECK+rise
    if lod==2:return
    # Два встречных марша с промежуточной площадкой. Низ закрыт до уровня хода.
    def floor(x,y,h):
        if lod:
            b.box(x,y,(h-.127,h),OAK)
        else:
            n=ceil((y[1]-y[0])/.216)
            for i in range(n):
                b.box(x,tuple(y[0]+(y[1]-y[0])*k/n for k in (i,i+.98)),(h-.068,h),BOARD)
            for u in (x[0]+.09,x[1]-.09):b.box((u-.078,u+.078),y,(h-.211,h-.068),OAK)
    floor((-1.83,1.83),(-.17,1.001),DECK)
    floor((-.96,.96),(-1.43,-.50),landing)
    floor((-1.02,1.02),(.96,1.53),post)
    floor((.01,1.21),(.709,.96),post)
    for x,s,e,h in [(.458,.96,-.50,DECK),(-.458,-.50,.96,landing)]:
        if lod==-1:
            b.solid(*[[(q,y,z-d) for q,d in ((x-.44,.13),(x+.44,.13),(x+.44,0),(x-.44,0))]
                      for y,z in ((s,h),(e,h+rise))],OAK)
            continue
        for i in range(count):
            z=h+rise*(i+1)/count
            b.box((x-.44,x+.44),sorted([s+(e-s)*k/count for k in (i-.08,i+1)]),(z-.065,z),BOARD)
        for u in (x-.36,x+.36):
            b.beam((u,s,h-.085),(u,e,h+rise-.09),.11,.16)
    # Защитное ограждение над лестничным колодцем.
    for u,v,y in [(.02,1.28,.709)]:
        if lod==-1:
            b.box((u,v),(y-.04,y+.04),(post,post+.94),OAK)
            continue
        for q in (u,v):b.box((q-.04,q+.04),(y-.04,y+.04),(post-.08,post+.94),OAK)
        b.box((u,v),(y-.045,y+.045),(post+.86,post+.95),OAK)
    if lod==-1:return
    for y,h,dx in [(1.18,post-.29,1.54),(1.62,post-.21,1.14),(-1.04,landing-.22,1.34)]:
        b.box((-dx,dx),(y-.10,y+.1),(h-.19,h+.03),OAK)
    for s in (-1,1):
        # Два поперечных подхвата передают вес к надкладке над бруствером.
        b.box((1.4*s-.146,1.4*s+.146),(2.16,2.54),(6.21,6.70),STONE)
        b.box((1.4*s-.098,1.4*s+.098),(.51,2.45),(6.68,6.87),OAK)
        b.beam((1.46*s,.65,6.15),(.96*s,1.18,6.9),.151,.14)
        b.box((1.4*s-.087,1.4*s+.087),(.55,.75),(4.69,6.68),OAK)

def cone(b,lod):
    # Сходящиеся ряды. Вблизи каждая нижняя кромка выступает над предыдущим рядом.
    rng=random.Random(822)
    n=(64,40,16)[lod]
    for i in range(n):
        u,v=i*TAU/n,(i+1)*TAU/n
        sector(b,u,v,10.26,10.46,2.,2.11,1.52,OAK)
        if not lod and i%4==0:
            b.beam(polar(u,2.016,10.38),polar(u,.038,13.68),.116,.13)
            b.beam(polar(u,1.36,10.27),polar(u,2.105,10.32),.122,.16)
    if lod!=2:
        for i in range(2):
            b.beam(polar(i*pi/2,1.91,10.21),polar(i*pi/2+pi,1.91,10.21),.18,.19)
    if lod:
        b.solid(*[[polar(i*TAU/n,r,h) for i in range(n)] for r,h in [(2.235,10.46),(.065,14.)]],TILE)
        return
    # Внутренняя подшивка под глиной и видимые концы стропил.
    b.solid(*[[polar(i*TAU/n,r,h) for i in range(n)] for r,h in [(2.19,10.446),(.052,13.923)]],BOARD)
    rows=25
    for j in range(rows):
        t,k=[1-(1-index/rows)**1.21 for index in (j,j+1)]
        h,H=10.46+3.38*t,10.46+3.38*k
        r,R=2.24-2.125*t,2.24-2.125*k
        count=max(8,round(TAU*r/(.189-.059*t)))
        for i in range(count):
            u,v=[TAU*(idx+.5*(j%2))/count for idx in (i,i+.989)]
            lip=rng.uniform(.012,.029)
            b.tone=rng.uniform(.83,1.12)
            b.solid(*[[polar(q,r+lip,h),polar(q,R,H+.009),
                       polar(q,R-.047,H-.01),polar(q,r-.056,h-.026)] for q in (u,v)],TILE)
    b.tone=None
    for lo,hi,r,R in [(13.76,13.84,.216,.188),(13.84,14.,.188,.042)]:
        b.solid(*[[polar(i*TAU/16,size,h) for i in range(16)] for size,h in ((r,lo),(R,hi))],TILE)

def unwrap(ob):
    # Единая вертикальная развёртка кривой версты. У шва разворачиваем угол на один оборот.
    mesh=ob.data
    uv=mesh.uv_layers['UVMap'].data
    for f in mesh.polygons:
        key=mesh.materials[f.material_index].name
        if key not in ('MAT_Rubble','MAT_Tile') or abs(f.normal.z)>.97:continue
        axis=atan2(f.center.x,f.center.y)
        for k in f.loop_indices:
            p=mesh.vertices[mesh.loops[k].vertex_index].co
            a=axis+(atan2(p.x,p.y)-axis+pi)%TAU-pi
            if key=='MAT_Rubble':uv[k].uv=(-a*(12./TAU),p.z)
            else:uv[k].uv=(-a*hypot(f.center.x,f.center.y),(p.z-10.46)*1.19)

def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    layout=site()
    data=rows(layout)
    print(data)
    for lod in range(3):
        level='LOD'+str(lod)
        path,start,end=layout['paths'][0]
        if lod==2:path=[path[0],*path[-2:]]
        curtain(WALL,path,layout['ground'],start,end,1908,lod,WALL)
        b=Batch(TOWER,TOWER)
        shell(b,lod)
        stair(b,lod)
        cone(b,lod)
        unwrap(b.finish())
        for key in (WALL,TOWER):
            remap={NEW:OAK,CUT:'Limestone',BOARD:OAK} if key==WALL else {}
            if lod:remap.update({BOARD:OAK,CUT:STONE})
            if lod==2:remap.update({OAK:STONE})
            for o in bpy.data.collections[key].objects:
                for slot in o.material_slots:
                    mat=slot.material.name[4:]
                    slot.material=material(remap.get(mat,mat))
            ob=combine(key,'SM_'+key+'_Body_'+level)
            if key==WALL:ob['length_m']=data[1]['length_m']
            move_to(ob,level)
            print(ob.name,len(ob.data.loop_triangles),len(set(ob.data.materials)))
    b=Batch(TOWER,'Collision')
    shell(b,-1)
    stair(b,-1)
    save_col(b)
    wall_collision(layout,[WALL],save_col)
    # В сцене общий ноль. Экспорт башни снимает с её пустышки положение порога.
    origin=bpy.data.objects.new('Origin_'+TOWER,None)
    bpy.context.scene.collection.objects.link(origin)
    origin.matrix_world=frame((0,-2,0))
    for ob in list(bpy.context.scene.objects):
        if ob.name=='COL_'+TOWER or ob.name.startswith('SM_'+TOWER+'_'):
            ob.parent=origin
            ob.matrix_parent_inverse=origin.matrix_world.inverted()
    for key in (WALL,TOWER):bpy.data.collections.remove(bpy.data.collections[key])
    for key in ('Collision','LOD1','LOD2'):
        col=bpy.data.collections[key]
        col.hide_viewport=col.hide_render=True
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Schottenthurm.blend'),compress=True)
    (out/'schotten.json').write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    main(out)
