"""№ 9. X к Mühlwehrtor, Y в поле, начало в центре контура L60."""
import sys,json,math,random
from pathlib import Path
import bpy
from mathutils import Vector as V
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import CITY, read_plan, Land, combine, move_to, wall_collision
from mesh import Batch, X,Y,Z,BOARD,STONE,OAK,NEW,CUT,TILE,IRON,BLACK,material,frame
from curtain import curtain,corners,DECK
from framing import roof


WALLS=('SanzenSued','SanzenNord')
TOWER='Tower09'
EAVE=11.30
POST=7.50

def site():
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    by={e['id']:e['subs'][0][0] for e in plan['L60']}
    def xy(q):return V((q[0],-q[1]))
    a,b,c,d=map(xy,by['turm-9'])
    center=(a+c)*.5
    x=(a-b).normalized()
    y=(a-d).normalized()
    assert abs((a-b).length-5)<.001 and abs((a-d).length-4)<.001
    def local(q):
        v=xy(q)-center
        return V((v.dot(x),v.dot(y)))
    def height(p):return float(land.boden([(p.x,-p.y)])[0])
    h=height(center)
    def ground(u,v):return height(center+x*u+y*v)-h
    base=frame((*center,h),math.atan2(x.y,x.x))
    line=list(map(local,reversed(by['stadtmauer'])))
    i=min(range(len(line)),key=lambda i: line[i].length)
    u,v,w=line[i-1:i+2]
    west=next(r for r in json.loads((HERE/'west.json').read_text()) if r['id']=='curtain_west_south')
    end=local(west['path'][0])
    cut=xy(west['cuts'][0])
    start=corners(line[i-2:i+1])[1][1]
    def cross(a,b,u):return a.lerp(b,(u-a.x)/(b.x-a.x))
    path=([u,cross(u,v,-2.5),v,cross(v,w,2.5),w,end],start,V((cut.dot(x),cut.dot(y))))
    points,edges=corners(*path)
    return dict(base=base,paths=[(points[:3],start,edges[2]),(points[2:],edges[2],path[2])],ground=ground)

def rows(layout):
    base=layout['base']
    def coords(p):return [round(p.x,6),round(-p.y,6)]
    def row(key,name,kind,**kw):
        return dict(id=key,asset=name,kind=kind,status='accepted',source='art/stadtbefestigung/Sanzenbachsthurm.blend',
                    origin=coords(base@V((0,-2 if name==TOWER else 0,0)))+[round(base.translation.z,6)],street=coords(base@V((0,-4,0))),house_tone=.899,**kw)
    result=[row('tower_09',TOWER,'complex',replaces=['SM_turm-9'])]
    for name,key,path in zip(WALLS,('curtain_sanzen_south','curtain_sanzen_north'),layout['paths']):
        line,cuts=corners(*path)
        result.append(row(key,name,'wall',path=[coords(base@p.to_3d()) for p in line],
                          cuts=[coords(base.to_3x3()@n.normalized().to_3d()) for n in (cuts[0],cuts[-1])],
                          width=1.6,walk_height=DECK,length_m=round(sum((a-b).length for a,b in zip(line,line[1:])),6)))
    return result

def stairs(b,lod):
    # Первые два марша сходятся на площадке в глубине. Третий выходит над стеной.
    for x,y0,y1,z0,z1,n in [(-1.1,-2.13,1.16,-.033,2.51,15),(0.,1.16,-1.04,2.51,DECK,10),
                            (1.1,-1.04,1.88,DECK,POST,15)]:
        dx=.51
        if lod in (-1,2):
            b.solid(*[[(q,y,z-h) for q,h in ((x-dx,.13),(x+dx,.13),(x+dx,0),(x-dx,0))]
                      for y,z in ((y0,z0),(y1,z1))],OAK)
            continue
        dy=(y1-y0)/n
        for i in range(n):
            h=z0+(z1-z0)*(i+1)/n
            b.box((x-dx,x+dx),sorted((y0+dy*(i-.1),y0+dy*(i+1))),(h-.065,h),BOARD)
        for u in (x-.43,x+.43):
            b.beam((u,y0,z0-.04),(u,y1,z1-.13),.125,.17,OAK)
        if lod==0:
            b.beam((x+.48,y0,z0+.89),(x+.48,y1,z1+.89),.075,.082,OAK)
            for i in range(4):
                t=i/3
                b.beam((x+.48,y0+(y1-y0)*t,z0+(z1-z0)*t-.09),
                       (x+.48,y0+(y1-y0)*t,z0+(z1-z0)*t+.9),.073,.076,OAK)
    for l,r,u,v,h in [(-1.68,.54,1.16,1.98,2.51),(-1.68,1.68,-1.92,-1.04,DECK),
                       (-1.68,-.52,-1.04,2.01,DECK),
                       (-1.75,.55,-1.9,1.88,POST),(.55,1.75,-1.92,-1.04,POST),
                       (-2.5,2.5,1.88,3.24,POST)]:
        if lod in (-1,1,2):
            b.box((l,r),(u,v),(h-.15,h),OAK)
        else:
            n=round((v-u)/.2)
            for i in range(n):
                b.box((l,r),(u+(v-u)*i/n,u+(v-u)*(i+1)/n-.005),(h-.073,h),BOARD)
            for a in (l+.08,r-.08):
                b.box((a-.08,a+.08),(u,v),(h-.21,h-.073),OAK)
    if lod==-1:
        b.box((-.57,-.52),(-1.01,1.98),(4.72,5.63),OAK)
        b.box((-.57,2.50),(1.91,2.01),(4.72,5.67),OAK)
        b.box((.49,.55),(-1.01,1.87),(7.5,8.41),OAK)
        return
    if lod==2:return
    b.box((-1.66,-.55),(-2.28,-2.),(-.23,.036),CUT)
    for x in (-1.53,.39):
        b.box((x-.08,x+.08),(1.72,1.9),(-.16,2.31),OAK)
    b.box((-1.7,.58),(1.16,1.33),(2.18,2.32),OAK)
    b.box((-1.7,.58),(1.71,1.92),(2.18,2.32),OAK)
    b.beam((.39,1.83,1.43),(.39,1.21,2.21),.12,.134,OAK)
    for x in (-1.53,-.67):
        b.box((x-.075,x+.075),(-2.16,-1.98),(.024,.135),OAK)
    # Наверху у поворота щиток отделяет ход от шахты. Дорожка к южной щеке остаётся открытой.
    for x in (-.56,.63,1.68,2.41):
        b.box((x-.05,x+.05),(1.90,2.02),(4.49,5.72),OAK)
    for h in (5.18,5.65):
        b.box((-.61,2.5),(1.908,2.012),(h-.056,h+.056),OAK)
    for x,h,end in [(-.56,DECK,2.),(.52,POST,1.88)]:
        for y in (-.98,end-.06):
            b.box((x-.05,x+.05),(y-.05,y+.05),(h-.11,h+.96),OAK)
        b.box((x-.054,x+.054),(-1.,end),(h+.84,h+.96),OAK)
    for s in (-1,1):
        b.beam((s*1.68,-1.81,3.32),(s*.62,-1.81,4.44),.17,.16,NEW if s==1 else OAK)
    b.box((-1.86,1.86),(-1.903,-1.71),(4.34,4.55),OAK)

def split_stone(b,a,c,lo,hi,front,back,rng,point,tone,age):
    # Сколы в плоскости постели, без второй фаски на ребре.
    w,h=c-a,hi-lo
    k=min(.051,h*.24,w*.19)
    u,v,j,p=[rng.uniform(.24,1)*k for _ in range(4)]
    rim=[(a+u,lo),(c-j,lo+.21*v),(c,lo+j),(c-.25*p,hi-v),
         (c-v,hi),(a+p,hi-.22*j),(a,hi-p),(a+.1*u,lo+u)]
    b.tone=tone
    b.solid(*[[point((x,d,z)) for x,z in rim] for d in (front,back)],'Limestone',age=age)
    b.tone=None

def cheeks(b,lod):
    for s in (-1,1):
        def span(a,c):return sorted((s*a,s*c))
        x=span(1.69,2.5)
        if lod<0:
            b.box(x,(-2,1.96),(-1.63,DECK),STONE)
            b.box(x,(-2,1.51),(DECK,EAVE),STONE)
            b.box(x,(1.51,2),(7.15,EAVE),STONE)
            continue
        rng=random.Random(926+s)
        # Ступень шва у левой и правой щёк приходится на разные постели.
        ys=[-2,-1.2,-.54,.12,.87,1.54,2.]
        for j,(u,v) in enumerate(zip(ys,ys[1:])):
            seam=4.12+[.13,.13,.45,.73,.73,.47][j]+(.39 if s>0 else 0)
            seam=min(seam,DECK) if j==5 else seam
            b.tone=.83
            b.box(x,(u,v),(-1.65,seam),STONE,age=.75)
            b.tone=1.05
            if j<5:b.box(x,(u,v),(seam,EAVE),STONE,age=.47)
            else:
                if seam<DECK:b.box(x,(u,v),(seam,DECK),STONE)
                b.box(x,(u,v),(7.15,EAVE),STONE)
            b.tone=None
        if lod==2:continue
        # Верста огибает угол. Длинный камень на одной стороне сокращает соседний.
        z=0.
        while z<EAVE-.001:
            low=z<4.05+(s+1)*.35
            h=rng.uniform(.25,.394) if low else rng.uniform(.14,.245)
            if z+h>EAVE-.12:h=EAVE-z
            split=rng.uniform(.24,.74) if low else rng.uniform(.25,.53)
            shade=rng.uniform(.76,.91) if low else rng.uniform(.96,1.12)
            b.wet=.22 if z<.49 else 0.
            for l,r in [(1.69,2.5-split),(2.5-split,2.5)]:
                if r-l>.055:
                    split_stone(b,l+.004,r-.005,z+.005,z+h-.007,-2-rng.uniform(.017,.051),-1.91,rng,
                           lambda p:V((s*p[0],p[1],p[2])),shade,.7 if low else .45)
            if not lod:
                y=-2
                edge=1.51 if 4.65<z+h and z<7.15 else 2.
                while y<edge-.04:
                    width=(1.-split) if y==-2 else rng.uniform(.48,.93) if low else rng.uniform(.27,.64)
                    stop=min(edge,y+width)
                    if edge-stop<.16:stop=edge
                    lower=z<3.93+.37*round((y+2.)/1.49)+s*.22
                    tone=rng.uniform(.72,.86) if lower else rng.uniform(.93,1.12)
                    split_stone(b,y+.006,stop-.007,z+.007,z+h-.007,-2.5-rng.uniform(.01,.033),-2.44,rng,
                           lambda p:V((-s*p[1],p[0],p[2])),tone,.76 if lower else .38)
                    y=stop
            b.wet=0.
            z+=h

def rear(b,lod):
    # Щит и два поля над проходом. Световая ставня открывается в город.
    rng=random.Random(609)
    for h in (4.72,7.42,8.94,11.06):
        b.tone=.76 if h<=7.42 else None
        b.box((-1.7,1.7),(-1.981,-1.785),(h,h+.19),OAK)
    b.tone=None
    if lod==2:
        b.box((-1.69,1.69),(-1.93,-1.85),(4.9,7.42),OAK)
    else:
        u=-1.69
        while u<1.68:
            r=u+rng.uniform(.14,.28)
            if r>1.55:r=1.69
            b.tone=1.17+.059*math.sin(u*19)
            b.box((u+.007,r-.007),(-1.956,-1.884),(4.91,7.42),BOARD,Z,age=.27)
            b.tone=None
            if not lod:
                for h in (5.16,7.18):
                    b.rod(((r+u)/2,-1.953,h),((r+u)/2,-1.968,h),.014,IRON,6)
            u=r
        for h in (5.16,7.18):
            b.box((-1.7,1.7),(-1.884,-1.76),(h-.07,h+.07),OAK)
    for x in (-1.61,-.58,.44,1.61):
        b.box((x-.08,x+.08),(-1.98,-1.78),(7.61,11.06),OAK)
    for l,r in [(-1.53,-.66),(-.50,.36),(.52,1.53)]:
        for h,k in [(7.61,8.94),(9.13,11.06)]:
            if l==-.5 and h>9:
                b.box((l,-.18),(-1.961,-1.8),(h,10.05),'Lime')
                b.box((l,r),(-1.961,-1.8),(10.05,k),'Lime')
                b.box((-.25,-.13),(-1.98,-1.78),(h,10.05),OAK)
                b.box((-.14,.36),(-1.98,-1.78),(9.96,10.06),OAK)
                if lod!=2:
                    b.beam((.36,-1.985,9.546),(.59,-2.425,9.546),.061,.831,BOARD)
                    for z in (9.27,9.83):
                        b.beam((.367,-2.023,z),(.575,-2.42,z),.086,.072,OAK)
            else:
                b.box((l,r),(-1.958,-1.804),(h,k),'Lime')
    for l,r,h,k in [(-1.49,-.69,8.92,7.65),(.56,1.5,11.,9.15)]:
        b.beam((l,-1.884,h),(r,-1.884,k),.18,.16,OAK)
    if lod==0:
        for x in (-1.6,-.58,.44,1.61):
            for h in (7.52,9.03,11.14):
                b.rod((x,-1.974,h),(x,-1.997,h),.021,OAK,7)
        for x in (-1.55,1.55):
            b.box((x-.076,x+.076),(-1.775,-1.625),(4.9,7.42),OAK)

def field(b,lod):
    """Мериан, x=1645. Верх опирается на прежнюю полевую щеку, без второго ската."""
    top=14.29
    def face(x):
        return 3.60+min(0.,x+.2234)*.11895

    def block(l,r,h,k):
        b.solid(*[[(x,face(x)+v,z) for v,z in ((-.4,h),(0,h),(0,k),(-.4,k))] for x in (l,r)],STONE)

    # Левая грань повторяет перелом L60. В каждом окне видна глубина стены.
    floor=6.23
    for low,high,holes in [(8.52,9.27,[(.443,.093)]),(10.47,11.06,[(-.19,.106)]),
                           (12.54,13.37,[(-.79,.215),(.74,.204)]),(top,top,[])]:
        def band(a,c,z,t):
            if a<-.2234<c:
                block(a,-.2234,z,t)
                block(-.2234,c,z,t)
            else:
                block(a,c,z,t)
        band(-2.5,2.5,floor,low)
        if holes:
            left=-2.5
            for x,r in holes:
                band(left,x-r,low,high)
                left=x+r
                if lod<2:
                    for side in (-1,1):
                        edge=x+side*r
                        b.box((edge-.012,edge+.012),(face(edge)-.39,face(edge)-.026),(low,high),BLACK)
                    for z in (low-.132,high):
                        b.solid(*[[(u,face(u)+d,v) for d,v in
                                   ((-.35,z),(.047,z),(.038,z+.126),(-.35,z+.126))]
                                  for u in (x-r-.154,x+r+.154)],CUT)
            band(left,2.5,low,high)
        floor=high
    # Внутренняя площадка со старой лестницей остаётся внизу.
    for l,r in [(-2.5,-2.16),(2.16,2.5)]:
        b.solid(*[[(x,y,h) for y,h in ((1.96,7.23),(face(x)-.35,7.23),
                                        (face(x)-.35,EAVE),(1.96,EAVE))] for x in (l,r)],STONE)
    for l,r in [(-2.5,-2.06),(2.06,2.5)]:
        b.solid(*[[(x,y,h) for y,h in ((-2,EAVE),(face(x)-.35,EAVE),
                                        (face(x)-.35,top),(-2,top))] for x in (l,r)],STONE)
    # Небольшая щель в тылу выше сохранённого фахверкового щита.
    for l,r in [(-2.06,.39),(.62,2.06)]:
        b.box((l,r),(-2.,-1.6),(11.25,top),STONE)
    for lo,hi in [(11.25,12.41),(13.14,top)]:
        b.box((.39,.62),(-2.,-1.6),(lo,hi),STONE)
    if lod!=2:
        for x in [-2.4,-1.28,-.43,.46,1.57,2.4]:
            b.box((x-.095,x+.095),(1.21,3.24),(7.11,7.29),OAK)
        for y in (-1.71,-.62,.39,1.4,2.77):
            b.box((-2.25,2.25),(y-.078,y+.078),(11.14,11.34),OAK,X)
        # Люк и приставная лестница за щитком, вне старой ходовой линии.
        b.box((-2.11,2.11),(-1.68,1.46),(11.34,11.44),BOARD)
        b.box((-1.22,2.11),(1.46,3.04),(11.34,11.44),BOARD)
        for x in (-1.94,-1.38):
            b.beam((x,1.32,POST),(x,2.19,12.06),.082,.088,OAK,X)
        for i in range(12):
            b.box((-2.,-1.33),(1.31+i*.06,1.39+i*.06),(7.75+i*.315,7.815+i*.315),OAK,X)
    first=len(b.faces)
    roof(b,frame((0,.80,0)),5,5.60,14.4,4.12,lod)
    under={k for i in range(first,len(b.faces)) if b.tags[i][0]==OAK for k in b.faces[i]}
    for k in under:b.pts[k].z-=.16


def save_col(b):
    o=b.finish()
    o.name=o.data.name='COL_'+b.name
    o.data.materials.clear()
    o.hide_render=True
    o.display_type='WIRE'

def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    layout=site()
    data=rows(layout)
    print(data)
    with bpy.data.libraries.load(str(HERE.parent/'gruen/Gruen.blend')) as (_,dst):
        dst.objects=['SM_Tuft_Plant_LOD0']
    for lod in range(3):
        level='LOD'+str(lod)
        for i,(path,start,end) in enumerate(layout['paths']):
            curtain(WALLS[i],path,layout['ground'],start,end,1909+13*i,lod,WALLS[i])
            if lod==0:
                a,c=(path[0],path[1]) if i==0 else (path[1],path[2])
                direction=(c-a).normalized()
                p=a.lerp(c,.84 if i==0 else .19)+V((direction.y,-direction.x))*1.02
                tuft=dst.objects[0].copy()
                tuft.location=(*p,layout['ground'](*p)-.023)
                tuft.scale=(.69+.14*i,)*3
                tuft.rotation_euler.z=i*1.63
                bpy.data.collections[WALLS[i]].objects.link(tuft)
        b=Batch(TOWER,TOWER)
        cheeks(b,lod)
        stairs(b,lod)
        rear(b,lod)
        field(b,lod)
        b.finish()
        for key in (*WALLS,TOWER):
            remap={NEW:OAK,BOARD:OAK,CUT:'Limestone'} if key in WALLS else {}
            if lod:
                remap.update({NEW:OAK,BOARD:OAK,CUT:STONE,IRON:OAK})
            if lod==2:remap.update({'Limestone':STONE})
            for o in bpy.data.collections[key].objects:
                for slot in o.material_slots:
                    mat=slot.material.name[4:]
                    slot.material=material(remap.get(mat,mat))
            ob=combine(key,'SM_'+key+'_Body_'+level)
            if key in WALLS:ob['length_m']=data[1+WALLS.index(key)]['length_m']
            move_to(ob,level)
            print(ob.name,len(ob.data.loop_triangles),len(set(ob.data.materials)))
    b=Batch(TOWER,'Collision')
    cheeks(b,-1)
    stairs(b,-1)
    b.box((-1.7,1.7),(-2.,-1.92),(4.72,11.3),STONE)
    b.box((-2.5,2.5),(3.08,3.52),(7.5,9.58),STONE)
    for l,r in [(-2.5,-2.16),(2.16,2.5)]:
        b.box((l,r),(1.93,3.45),(7.5,9.63),STONE)
    save_col(b)
    wall_collision(layout,WALLS,save_col)
    # В сцене общий ноль. Экспорт башни снимает с её пустышки положение порога.
    origin=bpy.data.objects.new('Origin_'+TOWER,None)
    bpy.context.scene.collection.objects.link(origin)
    origin.matrix_world=frame((0,-2,0))
    for ob in list(bpy.context.scene.objects):
        if ob.name=='COL_'+TOWER or ob.name.startswith('SM_'+TOWER+'_'):
            ob.parent=origin
            ob.matrix_parent_inverse=origin.matrix_world.inverted()
    for key in (*WALLS,TOWER):bpy.data.collections.remove(bpy.data.collections[key])
    for key in ('Collision','LOD1','LOD2'):
        col=bpy.data.collections[key]
        col.hide_viewport=col.hide_render=True
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Sanzenbachsthurm.blend'),compress=True)
    (out/'sanzen.json').write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    main(out)
