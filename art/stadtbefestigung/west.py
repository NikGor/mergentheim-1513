"""Mühlwehrtor. Начало у городского порога, X к северному пряслу, Y на мост."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector as V

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'construction')]
from build import CITY, read_plan, Land, wall_collision
from mesh import Batch, X, Y, Z, BOARD, STONE, OAK, TILE, BLACK, frame, material, put
from mathutils import Matrix
from masonry import panel, opening, bonded_edge
from framing import roof, deck
from arches import passage, gateway, BARREL, ARCH
from joinery import keeper, leaf, road, PIN, PIVOT
from curtain import curtain
from build import move_to, combine, LOD_MATS
from arches import head, RADIUS, SPRING, THICK, DECK_GATE
from curtain import corners, DECK
import muehl

GATE=muehl.NAME
PORCH='Muehlvorbau'
HUT='WestWache'
WALLS=('WestSued','WestNord')
HALF=muehl.WIDTH/2
MID=muehl.MID
SOUTH,NORTH=MID-HALF,MID+HALF
D=muehl.DEPTH
EAVE=20.2
SOURCE='art/stadtbefestigung/Muehlwehrtor.blend'


def site():
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    by_id={r['id']:r['subs'][0][0] for r in plan['L60']}
    def xy(p):
        return V((p[0],-p[1]))
    a,b,c,d=map(xy,by_id['muehlwehrtor'])
    x=(b-c).normalized()
    y=(a-b).normalized()
    origin=(b+c)/2-MID*x
    assert abs((a-b).length-D)<.001 and abs((b-c).length-HALF*2)<.001
    assert abs(x.dot(y))<.0001 and (d-c-y*D).length<.001
    def local(q):
        v=xy(q)-origin
        return V((v.dot(x),v.dot(y)))
    def get_h(p):
        return float(land.boden([(p.x,-p.y)])[0])
    h=get_h(origin)
    def ground(u,v):
        return get_h(origin+x*u+y*v)-h
    base=frame((*origin,h),math.atan2(x.y,x.x))
    line=list(map(local,reversed(by_id['stadtmauer'])))
    def cross(u):
        k,= [i for i,(l,r) in enumerate(zip(line,line[1:]))
              if l.x<u<r.x and min(l.length,r.length)<12]
        l,r=line[k:k+2]
        return k,l.lerp(r,(u-l.x)/(r.x-l.x))
    i,left=cross(SOUTH)
    j,right=cross(NORTH)
    def run(start,pts,total):
        result=[start]
        for q in pts:
            v=q-result[-1]
            if v.length>total:
                result.append(result[-1]+v.normalized()*total)
                return result
            result.append(q)
            total-=v.length
        raise ValueError('Короткая линия L60')
    paths=[(run(left,line[i::-1],20.)[::-1],None,(0,1)),
           (run(right,line[j+1:],20.),(0,1),None)]
    # Конец обмера mauerrest-1 внутри башни. Два наружных узла должны лежать на новом прясле.
    for p in by_id['mauerrest-1'][:2]:
        pt=local(p)
        assert any(abs((r-l).length-(r-pt).length-(l-pt).length)<.0001 for l,r in zip(paths[1][0],paths[1][0][1:]))
    deck=next(r for r in json.loads((HERE.parent/'bruecken/city.json').read_text()) if r['id']=='muehlwehrtor_steg')
    near,far=[local(deck[k]) for k in ('origin','end')]
    assert max(abs(near.x),abs(far.x))<.001 and near.y>D and far.y>near.y
    print('До начала настила',round(near.y-D,4),'поперёк',near.x,far.x)
    return dict(base=base,ground=ground,paths=paths,walks={-1:(left.y-.46,DECK+ground(*left)),
                                                        1:(right.y-.46,DECK+ground(*right))})


def manifest(layout,lime=False):
    base=layout['base']
    def coords(p):
        return [round(p.x,6),round(-p.y,6)]
    def row(key,name,kind,offset=(0,0,0),**kw):
        m=base@frame(offset)
        return dict(id=key,asset=name,kind=kind,status='accepted',source=SOURCE,
                    origin=coords(m.translation)+[round(m.translation.z,6)],street=coords(m@V((0,-4,0))),**kw)
    out=[row('gate_west',GATE,'gate',(MID,0,0),replaces=['SM_muehlwehrtor']),
         row('gate_west_keeper',HUT,'tower',(-3.78,-2.56,0),replaces=[])]
    if lime:
        # Коробка L60 относится только к башне. Передний проезд начинается
        # на грани башни и имеет собственный фундамент на свободном участке.
        out=[out[0],row('gate_west_foregate',PORCH,'gate',(0,D,layout['ground'](0,D)),replaces=[])]
        for r in out:
            r.update(source='art/stadtbefestigung/MuehlwehrtorKalk.blend',house_tone=.899)
        return out
    for key,name,path in zip(('curtain_west_south','curtain_west_north'),WALLS,layout['paths']):
        pts,cuts=corners(*path)
        out.append(row(key,name,'wall',path=[coords(base@p.to_3d()) for p in pts],
                       cuts=[coords(base.to_3x3()@n.normalized().to_3d()) for n in (cuts[0],cuts[-1])],
                       width=1.6,walk_height=DECK,length_m=20.))
    # Соседние захватки стены из одного камня независимо от координат.
    for entry in out:
        if entry['kind'] in ('gate','wall') or entry['id']=='tower_03':
            entry['house_tone']=.899
    return out


def limits(sign):
    edge=NORTH if sign>0 else SOUTH
    return edge,edge-sign*(.36 if sign>0 else .69)


def gallery(b,walks,solid=False):
    """Два марша к проходу за полевой гранью. Южная площадка шире у входа со двора."""
    top=DECK_GATE
    end=D-1.64
    for sign,(u,h) in walks.items():
        edge,inner=limits(sign)
        start=u+.59
        l,r=sorted((sign*2.20,inner))
        b.box((l,r),(.76,start),(h-.12,h),BOARD)
        if solid:
            b.solid(*[[(x,start,h-.2),(x,start,h),(x,end,top),(x,end,top-.2)] for x in (l,r)],BOARD)
        else:
            for i in range(6):
                a=.85+(start-.95)*i/5
                b.box(tuple(sorted((sign*2.14,inner+.14*sign))),(a-.06,a+.06),(h-.29,h-.12),OAK,X)
            for x in (l+.08,r-.08):
                b.beam((x,start-.10,h-.18),(x,end+.06,top-.16),.10,.17,OAK,X)
            for i in range(11):
                y=start+i*(end-start)/11
                z=h+(top-h)*(i+1)/11
                b.box((l,r),(y-.019,y+(end-start)/11),(z-.068,z),BOARD,X)
            for y,z in ((start,h),(end,top)):
                b.box(tuple(sorted((sign*2.21,sign*2.29))),(y-.04,y+.04),(z-.1,z+.85),OAK)
            b.beam((sign*2.25,start,h+.85),(sign*2.25,end,top+.85),.08,.08)
    b.box((-2.20,2.20),(.74,end),(top-.23,top),BOARD)
    b.box((limits(-1)[1],limits(1)[1]),(end,D-.75),(top-.22,top),BOARD)
    if not solid:
        for y in (end+.07,end+.72):
            b.box((SOUTH+.42,NORTH-.15),(y-.072,y+.072),(top-.39,top-.22),OAK,X)


def collision(layout,lime):
    eave=muehl.EAVE if lime else EAVE
    def save(b):
        o=b.finish()
        o.name=o.data.name=o.name.replace('SM_', 'COL_')
        o.display_type='WIRE'
        o.hide_render=True
        o.data.materials.clear()
    b=Batch(GATE,'Collision')
    cap=DECK_GATE-.23
    for sign,(u,z) in layout['walks'].items():
        assert THICK<u-.54<u+.54<D-THICK
        edge,inner=limits(sign)
        def strip(x):
            return sorted((sign*x,edge))
        for y in (0,D-THICK):
            b.box(strip(RADIUS),(y,y+THICK),(-1.6,cap if y==0 else eave),STONE)
        b.box(strip(2.16),(THICK,D-THICK),(-1.6,z),STONE)
        for a,c in ((THICK,u-.54),(u+.54,D-THICK)):
            b.box(strip(abs(inner)),(a,c),(z,eave),STONE)
        b.box(strip(abs(inner)),(u-.54,u+.54),(z+2.06,eave),STONE)
    head(b,RADIUS,SPRING,cap,(0,THICK),12)
    head(b,RADIUS,SPRING,eave,(D-THICK,D),12)
    head(b,2.16,BARREL,cap,(THICK,D-THICK),12)
    gallery(b,layout['walks'],True)
    b.box((SOUTH,NORTH),(0,.22),(DECK_GATE,eave),STONE)
    save(b)
    if lime:
        b=Batch(PORCH,'Collision')
        muehl.foregate(b,0,D,collision=True)
        save(b)
    b=Batch(HUT,'Collision')
    b.box((-5.40,-2.16),(-2.56,0),(-1.60,2.60),STONE)
    save(b)
    wall_collision(layout,WALLS,save)
    for label,sign in (('Left',1),('Right',-1)):
        b=Batch(GATE+'_'+label,'Collision')
        b.box(sorted((.052*sign,(PIVOT-.012)*sign)),(-.073,.143),(.083-PIN,3.10-PIN),STONE)
        save(b)
        bpy.data.objects['COL_'+GATE+'_'+label].parent=bpy.data.objects['SM_'+GATE+'_'+label+'_LOD0']


def check_route(layout):
    from check import tree, ray, swept, check_mortar
    check_mortar(tree(bpy.data.objects["SM_Muehlwehrtor_Body_LOD0"]),D,2.64,1.58)
    body=tree(bpy.data.objects['COL_'+GATE])
    outside='COL_'+PORCH in bpy.data.objects
    for ob in bpy.data.collections['Collision'].objects:
        swept(ob,muehl.FRONT if outside else D)
        print(ob.name,len(ob.data.loop_triangles))
    for y in (.16,.64,D-.64,D-.16):
        for sign in (-1,1):
            for z in (.17,1.42,2.79):
                assert abs(ray(body,(0,y,z),sign*X)-RADIUS)<.001
    low=math.inf
    high=-math.inf
    for i in range(91):
        for x in (-1.20,0.,1.20):
            y=min(D-.001,max(.001,i*.1))
            g=layout['ground'](x,y)
            high=max(high,g)
            low=min(low,ray(body,(x,y,g),Z))
    if outside:
        assert abs(RADIUS-muehl.BORE)<.001
        shape=tree(bpy.data.objects['SM_'+PORCH+'_Body_LOD0'])
        porch=tree(bpy.data.objects['COL_'+PORCH])
        ceiling=math.inf
        for i in range(27):
            y=D+.02+.1*i
            for sign in (-1,1):
                for h in (.43,1.35,2.77):
                    assert abs(ray(porch,(0,y,h),X*sign)-muehl.RADIUS)<.001
                    assert 1.59<ray(shape,(0,y,h),X*sign)<1.76
            for x in (-1.20,0.,1.20):
                p=V((x,y,layout['ground'](x,y)))
                ceiling=min(ceiling,ray(porch,p,Z),ray(shape,p,Z))
        assert ceiling>3.4,ceiling
        print('Передние ворота, 27 сечений по видимому камню и COL. Минимум',ceiling)
    assert low>2.35
    print('24 луча по откосам 3.10 м, 273 до свода, минимум',low,'высшая точка дороги',high)


LEVELS=(6.85,10.10,13.35,16.60,20.06)
POSTS=(-4.77,-3.39,-1.66,-.41,1.49,3.14)


def rear(b,lod,levels):
    """Стойки до обвязки. Обмазка отходит на четыре миллиметра, ригель врезан между стойками."""
    first=len(b.faces)
    xs=[MID+x for x in (-2.43,-1.34,.04,1.31,2.43)]
    for i,(base,cap) in enumerate(zip(levels,levels[1:])):
        z,h=base+.22,cap-.16
        b.box((xs[0]-.09,xs[-1]+.09),(.02,.24),(base,z),OAK,X)
        b.box((xs[0]-.09,xs[-1]+.09),(.02,.21),(h,cap),OAK,X)
        for x in xs:
            # Стойки с двумя общими для штукатурки границами задаются теми же отметками.
            b.box((x-.09,x+.09),(.02,.21),(z,h),OAK,Z)
        for k,(a,c) in enumerate(zip(xs,xs[1:])):
            l,r=a+.09,c-.09
            mid=z+min(.95,h-z-.95)
            b.box((l,r),(.02,.18),(mid,mid+.14),OAK,X)
            b.box((l,r),(.024,.168),(z,mid),'Lime')
            u=mid+.14
            if k in (0,3) and not lod:
                # Верхний подкос делит поле на две обмазанные части.
                def infill(points,key):
                    if k==3:
                        points=[(l+r-x,y) for x,y in points]
                    b.profile(points,(.02 if key==OAK else .024,.168),key,
                              V((r-l if k==0 else l-r,0,h-u)) if key==OAK else None)
                infill([(l,u),(l+.16,u),(r,h),(r-.16,h)],OAK)
                infill([(l,u),(r-.16,h),(l,h)],'Lime')
                infill([(l+.16,u),(r,u),(r,h)],'Lime')
            elif k==(1,2,1,2)[i]:
                q=(l+r)/2+(.14 if i==1 else -.07)
                for x,y in ((l,q-.23),(q+.23,r)):
                    b.box((x,y),(.024,.168),(u,h),'Lime')
                b.box((q-.23,q+.23),(.024,.168),(u+.69,h),'Lime')
                b.box((q-.23,q+.23),(.02,.18),(u+.57,u+.69),OAK,X)
                if levels==muehl.STOREYS:
                    # Лицо надоконного бруса остаётся в проёме, его тыльная
                    # четверть доходит до стоек за известью.
                    b.box((l,r),(.168,.209),(u+.57,u+.69),OAK,X)
            else:
                b.box((l,r),(.024,.168),(u,h),'Lime')
    if levels==muehl.STOREYS:
        muehl.plaster_edges(b,first,-Y)


def hoarding(b,lod):
    """Вынос 1,24 м к мосту. У каждой стойки своя опорная балка и подкос."""
    z=LEVELS[-2]
    outer=D+1.24
    posts=POSTS
    b.box((SOUTH,NORTH),(D-.8,outer),(z-.10,z),BOARD)
    for x in posts:
        b.box((x-.088,x+.088),(D-1.3,outer+.04),(z-.32,z-.10),OAK,Y)
        b.box((x-.082,x+.082),(outer-.22,outer-.055),(z,EAVE-.14),OAK,Z)
        b.beam((x,D-.05,z-1.54),(x,outer-.16,z-.31),.156,.18,OAK,X)
    b.box((SOUTH,NORTH),(outer-.24,outer-.04),(EAVE-.32,EAVE-.14),OAK,X)
    for x in (SOUTH,NORTH-.08):
        b.box((x,x+.08),(D,outer),(z-.1,EAVE-.14),BOARD,Z)
    count=round(8.5/.194)
    dx=8.5/count
    holes={3:1.04,18:1.25,36:.97}
    for i in range(count):
        x=SOUTH+i*dx
        base=z+holes.get(i,0.)
        for lo,hi in ([(z,base),(base+.55,EAVE-.14)] if i in holes else [(z,EAVE-.14)]):
            b.box((x,x+dx),(outer-.06,outer),(lo,hi),BOARD,Z,.51+.035*(i%7))
        if i in holes:
            b.beam((x+dx/2,outer,base+.56),(x+dx/2,outer+.48,base+.82),dx+.05,.041,BOARD,X)
            if not lod:
                b.rod((x-.044,outer+.02,base+.56),(x+dx+.044,outer+.02,base+.56),.021)


def shell(layout,lod,lime,eave,levels):
    b=Batch(GATE+'_Masonry',GATE)
    b.lod=lod
    cap=DECK_GATE-.23
    post=muehl.BASE if lime else 16.50
    side=post if lime else eave-.14
    for field in (False,True):
        b.mat=frame((0,D if field else 0,0),math.pi if field else 0)
        left,right=(-NORTH,-SOUTH) if field else (SOUTH,NORTH)
        first=len(b.faces)
        for l,r in ((left,-RADIUS-ARCH),(RADIUS+ARCH,right)):
            holes=[(2.64,.43,1.58,2.44,'repair')] if field and l>0 and not lod else []
            panel(b,l,r,-1.68,cap,holes)
            for hole in holes:
                opening(b,hole,lod)
            if not lod:
                from stonework import rubble
                rubble(b,l,r,-.09,[.29,.17,.34,.11,.21,.18],331+int(l*5),rich=False)
        for sign in (-1,1):
            b.box(sorted((sign*RADIUS,sign*(RADIUS+ARCH))),(0,THICK),(-1.68,-.095),STONE)
        gateway(b,field,lod)
        if field:
            holes=[(-.86,.18,8.22,8.90,'guard'),(1.41,.18,8.49,9.21,'guard'),
                   (.28,.43,14.18,14.65,'guard')]
            if lime:
                holes=[(-x,w,z,t,'guard') for x,w,z,t in muehl.SLITS]
            panel(b,left,right,cap,post,[(x,w+.48,z,h,t) for x,w,z,h,t in holes])
            for hole in holes:
                opening(b,hole,lod)
        else:
            b.box((left,right),(0,THICK),(cap,DECK_GATE),STONE)
            for l,r in ((left,MID-2.52),(MID+2.52,right)):
                panel(b,l,r,DECK_GATE,eave-.14,[])
            rear(b,lod,levels)
        if not lod:
            bonded_edge(b,right,post-.05 if field else eave-.14,2 if field else 0)
    if lime:
        muehl.limewash(b,first)
    for sign,(u,h) in layout['walks'].items():
        edge,inner=limits(sign)
        b.mat=frame((edge,D/2,0),sign*math.pi/2)
        hole=((u-D/2)*sign,1.08,h,h+2.06,'walk')
        panel(b,-D/2+THICK,D/2-THICK,-1.68,side,[hole],abs(edge-inner))
        opening(b,hole,lod)
        if not lod:
            bonded_edge(b,D/2,post-.05 if sign>0 else eave-.14,1 if sign>0 else 3)
    b.mat=Matrix.Identity(4)
    if lime:
        muehl.station(b,lod,MID)
    else:
        for x in (SOUTH,NORTH-.36):
            b.box((x,x+.36),(D-THICK,D),(16.50,eave-.14),STONE)
        hoarding(b,lod)
    gallery(b,layout['walks'])
    for lower,z in zip(levels,levels[1:-1]):
        deck(b,SOUTH+.39,NORTH-.14,.54,D-.51,z,lod,True,bay=3,
             ladder_height=z-lower if lime else 3.04)
    covering(b,lod,lime)
    b.finish()
    passage(D,lod,False,GATE)
    road(D,lod,GATE)


def covering(b,lod,lime):
    if lime:
        muehl.roof(b,lod,MID)
    else:
        roof(b,frame((MID,(D+1.24)/2,0)),8.5,D+1.24,EAVE,5.4,lod,True,apron=True)


def assemble(layout,lod,lime=False):
    eave=muehl.EAVE if lime else EAVE
    levels=muehl.STOREYS if lime else LEVELS
    if lod==2:
        b=Batch(GATE+'_Masonry',GATE)
        b.lod=lod
        for field in (False,True):
            first=len(b.faces)
            b.mat=frame((0,D if field else 0,0),math.pi if field else 0)
            cap=muehl.BASE if field and lime else eave-.14
            l,r=(-NORTH,-SOUTH) if field else (SOUTH,NORTH)
            for x,y in ((l,-RADIUS),(RADIUS,r)):
                b.box((x,y),(0,.76),(-1.68,cap),STONE)
            head(b,RADIUS,SPRING,cap,(0,.76),10)
            if field and lime:muehl.limewash(b,first)
        b.mat=Matrix.Identity(4)
        side=muehl.BASE if lime else eave-.14
        for x in (SOUTH,NORTH-.36):
            b.box((x,x+.36),(.76,D-.76),(-1.68,side),STONE)
        if lime:
            muehl.station(b,lod,MID)
        else:
            b.box((SOUTH,NORTH),(D,D+1.24),(16.40,eave-.14),OAK)
        # У низких ярусов можно объединить фон пролёта. Лицо остаётся
        # на 4 мм за стойками. У варианта 17 сохраняем прежний разрез.
        for z,h in zip(levels,levels[1:]):
            b.box((MID-2.52,MID+2.52),(-.024,.02),(z,z+.25),OAK,X)
            for x in (MID-2.43,MID,MID+2.43):
                if lime:
                    b.profile([(x-.09,z+.25),(x+.09,z+.25),(x+.09,h),(x-.09,h)],(-.024,.02),OAK,Z)
                else:
                    b.box((x-.09,x+.09),(-.024,.02),(z+.25,h),OAK,Z)
            for l,r in ((MID-2.34,MID-.09),(MID+.09,MID+2.34)):
                if lime:b.box((l,r),(-.020,.01),(z+.25,h),'Lime')
                b.box((l,r),(-.024,.02),(z+1.23,z+1.37),OAK,X)
                if not lime:
                    for low,high in ((z+.25,z+1.23),(z+1.37,h)):
                        b.box((l,r),(-.020,.02),(low,high),'Lime')
        b.box((SOUTH,NORTH),(-.024,.36),(levels[-1],eave+.035),OAK,X)
        covering(b,lod,lime)
        b.finish()
    else:
        shell(layout,lod,lime,eave,levels)
    if lime:
        porch=Batch(PORCH+'_Masonry',PORCH)
        porch.lod=lod
        muehl.foregate(porch,lod,D)
        porch.finish()
    keeper(lod,HUT,True)
    for side in (-1,1):
        leaf(side,D,lod,asset=GATE)
    for name,(pts,start,end) in zip(WALLS,layout['paths']):
        curtain(name,pts,layout['ground'],start,end,912+len(name),lod,group=name)
    level='LOD'+str(lod)
    for key in (GATE,HUT,*WALLS,'Mechanism')+((PORCH,) if lime else ()):
        items=list(bpy.data.collections[key].objects)
        for ob in items:
            for slot in ob.material_slots:
                src=slot.material.name.removeprefix('MAT_')
                if key in WALLS and src=='Oak_Fresh':
                    src=OAK
                if key==GATE and lod==1 and src==BLACK:
                    src=OAK
                slot.material=material(LOD_MATS[lod].get(src,src))
        if key!='Mechanism':
            items=[combine(key,'SM_'+key+'_Body_'+level)]
            if key in WALLS:
                items[0]['length_m']=20.
        for ob in items:
            if key=='Mechanism':
                ob.name+='_'+level
                ob.data.name=ob.name
            move_to(ob,level)
    if lod:
        bpy.data.collections[level].hide_viewport=True
        bpy.data.collections[level].hide_render=True


def verify(layout):
    bpy.data.collections["Collision"].hide_viewport=False
    from check import mesh, mechanism, tree, ray, LIMITS
    from survey import walk
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    for i in range(3):
        bpy.data.collections['LOD'+str(i)].hide_viewport=False
    bpy.context.view_layer.update()
    check_route(layout)
    for ob in bpy.data.objects:
        if ob.type=='MESH':
            mesh(ob)
    for i in range(3):
        objects=list(bpy.data.collections['LOD'+str(i)].objects)
        for name in (GATE,HUT,*WALLS)+((PORCH,) if 'COL_'+PORCH in bpy.data.objects else ()):
            obs=[o for o in objects if o.name.startswith('SM_'+name+'_')]
            tri=sum(len(o.data.loop_triangles) for o in obs)
            mat=len({m.name for o in obs for m in o.data.materials})
            cap,n=LIMITS['wall' if name in WALLS else 'building'][i]
            print(name,i,tri,mat,flush=True)
            assert tri<=cap*(20 if name in WALLS else 1) and mat<=n
        mechanism(D,i,GATE)
    for name,path in zip(WALLS,layout['paths']):
        obj=bpy.data.objects['SM_'+name+'_Body_LOD0']
        walk(name,[obj],path,layout['ground'])
    # Сечение через стык, две стороны входа и 62 см на каждой из трёх дорожек.
    for prefix in ('COL_','SM_'):
        def surface(k):
            return tree(bpy.data.objects[prefix+k+('_Body_LOD0' if prefix=='SM_' else '')])
        gate=surface(GATE)
        for sign,(u,z) in layout['walks'].items():
            wall=surface(WALLS[int(sign>0)])
            edge,inner=limits(sign)
            for offset in (-.31,0.,.31):
                for i in range(-10,11):
                    x=edge+.035*i*sign
                    pos=(x,u+offset,z+.06)
                    s=wall if i>0 else gate
                    if abs(ray(s,pos,-Z)-.06)>=.018:
                        # Визуальный зазор между досками 4 мм, обе кромки обязаны нести стопу.
                        assert prefix=='SM_' and all(abs(ray(s,V(pos)+Y*t,-Z)-.06)<.018
                                                    for t in (-.005,.005)),(prefix,sign,pos)
                    assert s.ray_cast(V(pos),Z,1.79)[0] is None
    print('PASS west, оба стыка без разрыва')


def main():
    sys.path.insert(0,str(HERE/'construction'))
    out=Path(sys.argv[-1])
    lime='--lime' in sys.argv
    assert not out.exists()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout=site()
    print(manifest(layout),layout['walks'])
    scene=bpy.context.scene
    scene.frame_end=150
    scene.render.fps=24
    scene.unit_settings.system='METRIC'
    for i in range(3):
        assemble(layout,i,lime)
    collision(layout,lime)
    for key in (GATE,HUT,*WALLS,'Mechanism')+((PORCH,) if lime else ()):
        bpy.data.collections.remove(bpy.data.collections[key])
    anchor=put(bpy.data.objects.new('ANCHOR_place__gate_west',None),'Anchors')
    anchor.location=(-2.95,-3.03,.012)
    origins=[(GATE,(MID,0,0)),(HUT,(-3.78,-2.56,0))]
    if lime:origins.append((PORCH,(0,D,layout['ground'](0,D))))
    for key,loc in origins:
        root=put(bpy.data.objects.new('Origin_'+key,None),'Origins')
        root.matrix_world=frame(loc)
        for ob in list(scene.objects):
            if not ob.parent and (ob.name.startswith('SM_'+key+'_') or ob.name=='COL_'+key or
                                  (ob==anchor and key==GATE)):
                ob.parent=root
                ob.matrix_parent_inverse=root.matrix_world.inverted()
    verify(layout)
    for i in (1,2):
        bpy.data.collections['LOD'+str(i)].hide_viewport=True
    bpy.data.collections['Collision'].hide_viewport=True
    bpy.data.collections['Collision'].hide_render=True
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    if lime:assert out.name=='MuehlwehrtorKalk.blend'
    rows=manifest(layout,lime)
    out.with_name('west_lime.json' if lime else 'west.json').write_text(json.dumps(rows,indent=2)+'\n')


if __name__=='__main__':
    main()
