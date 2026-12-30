"""Игровая оболочка из проверенного кадра 1. Работает в отдельной сцене того же .blend."""
from math import atan2, cos, sin, pi
from pathlib import Path
import json
import sys
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'stadtbefestigung')]
from masonry import trim, glass, chapel_window, surround, tracery
from surface import Surface, details, eaves
from porch import surface_history, bench_envelope
from mesh import CUT, OAK, BOARD, IRON, TILE, STONE, Z
from parts import Wall, arc
from layout import SOUTH, NORTH, AXES, TOWER, APSE, ANNA, HALF, ENTRY, LEVELS, BELTS, TOWER_LIGHTS

WHITE='Lime'
OFFSET=Matrix.Translation((-ENTRY,HALF,0))



def transfer(batch,item,key,age=.64,grain=None):
    batch.add(item['pts'],item['tri'],key,grain=grain,age=age)


def envelope(batch,items,level):
    """Только кладка наружных стен, углы, цоколь и покрытие. Остов живёт в соседней сцене."""
    for name,obj in items.items():
        g=obj['group']
        kind=obj['role']
        # В игровой сцене две ступени используют один рисунок переплёта.
        if any(tag in name for tag in ('_Post','_Light','_Eye')) and g!='14_BellFrame':continue
        if level and any(tag in name for tag in ('_Foil','_Reveal','_Finial','_Carving')):continue
        if g=='14_BellFrame':
            transfer(batch,obj,OAK)
            continue
        if g=='01_Footings':
            if 'Pier' in name:continue
            key=STONE
        elif g in ('02_Tower','03_Choir','03_Buttresses','14_Raise','07_Gable','07_Aisles',
                   '08_Clerestory','16_Anna'):
            if name=='Anna_Return0':continue
            if kind in ('vault','rib') or name.endswith(('_Respond','_Key')) and g=='16_Anna':continue
            if name.startswith(('ChancelArch','S_AnnaPier','S_AnnaOpening')):continue
            key=CUT if kind=='cut' or g=='03_Buttresses' else WHITE
        elif kind=='cover':
            key=IRON if 'Drain' in name else TILE
        else:continue
        if level and ('_Wedge' in name or name.endswith(('_Arch','_Jamb'))):
            # На средней дистанции остаются только внешние постели обрамления.
            continue
        if level and name.startswith('Tower') and name.endswith(('_Haunch','_Wall1','_Wall2','_Apron','_Core')):
            # Торцы стен E/W замыкают углы на полную толщину. За звоном видна обратная грань.
            axis=0 if name.split('_')[1] in ('E','W') else 1
            verts=obj['pts']
            front={'E':38.,'S':-10.95,'W':31.10,'N':-4.05}[name.split('_')[1]]
            def visible(f):
                if all(abs(verts[i][axis]-front)<.001 for i in f):return True
                if not axis and any(all(abs(verts[i][1]-y)<.001 for i in f) for y in (-10.95,-4.05)):return True
                return name.startswith(('Tower5','Tower6')) and all(abs(abs(verts[i][axis]-front)-1.10)<.001 for i in f)
            faces=[f for f in obj['tri'] if visible(f)]
            if not faces:raise ValueError(name)
            batch.add(verts,faces,key)
            continue
        transfer(batch,obj,key,.31 if g.startswith('16') else .68)
    if level:
        for name,obj in items.items():
            if name.startswith('Boundary'):
                batch.yard=True
                transfer(batch,obj,STONE)
                batch.yard=False
    # Настил над затяжками и под шатром. Между ярусами нет сквозного вида в небо.
    for height in BELTS[-2:]:
        batch.box((32.16,36.94),(-9.89,-5.11),(height,height+.06),OAK)
    # Торцы закрытых перекрытий и непрерывные карнизы над проёмами.
    for sign in (-1,1):
        for v1,v2,h,t in [(4.80,5.2,15.66,15.98),(9.93,10.3,9.,9.207)]:
            batch.box((.95,30.70),sorted([sign*v1,sign*v2]),(h,t),CUT)
    # Между верхней частью хора и крышей. Торец щипца и плечо запада.
    for side in (-1,1):
        batch.box((38 if side<0 else 31.8,46.6),sorted([side*4.68,side*5.35]),(13.35,13.75),CUT)
    for (a,b) in zip(APSE[2:5],APSE[3:6]):
        batch.beam((*a,13.51),(*b,13.51),.19,.34,CUT)
    batch.box((22.65,31.10),(-14,-13.28),(6.74,6.98),CUT)
    for u in (22.65,31.10):
        batch.beam((u,-10.30,9.0),(u,-14.0,6.87),.18,.21,CUT)


def slab(batch,plan,lo,hi,key):
    batch.solid(*[[(x,y,h) for x,y in plan] for h in (lo,hi)],key)


def mass(batch,items,level):
    """Огибающие вдали и сплошная коллизия. Подошва стоит в земле."""
    col=level==-1
    key=STONE if col else WHITE
    batch.box((0,31.80),(-10.30,10.30),(-1.80,9.20),key)
    batch.box((0,31.80),(-5.20,5.20),(9.20,15.98),key)
    for sign in (-1,1):
        batch.solid(*[[(u,sign*v,h) for v,h in [(5.20,9.2),(10.3,9.20),(5.20,12.99)]]
                      for u in (0,31.80)],key)
    batch.solid(*[[(u,v,h) for v,h in [(-5.20,15.98),(5.20,15.98),(0,24.49)]]
                  for u in (0,31.80)],key)
    slab(batch,APSE,-1.80,13.61,key)
    for rect,h in ((TOWER,BELTS[-1]),(ANNA,6.98)):
        x,y,a,b=rect
        batch.box((x,a),(y,b),(-1.80,h),key)
    batch.solid(*[[(u,v,h) for v,h in [(-10.30,6.98),(-10.30,9.15),(-14,6.98)]]
                  for u in (22.65,31.10)],key)
    for name,obj in items.items():
        if name.startswith('Boundary'):
            batch.yard=not col
            if col:batch.fence=True
            transfer(batch,obj,STONE)
            batch.yard=False
            batch.fence=False
        if name.endswith(('_Lower','_Spur')) or (level==1 and name.endswith(('_Middle','_Upper','_Step'))):
            transfer(batch,obj,key if level!=1 or not name.endswith('_Upper') else CUT)
        if col:continue
        if obj['role']=='cover':
            transfer(batch,obj,TILE)
        if name.startswith('Course') and '_' not in name[8:] and not name.startswith('Course5_'):
            transfer(batch,obj,WHITE if level==2 else CUT)


def courtyard(batch,items,level):
    for name,item in items.items():
        if item['group']!='17_Churchyard':continue
        if name.startswith('Boundary'):
            if not level:
                transfer(batch,item,STONE)
                xy=[(u,v) for u,v,h in item['pts'] if h>0]
                # По четыре вершины верха прямого пролёта.
                c=sum((Vector(x) for x in xy),Vector((0.,0.)))/4
                pts=sorted(xy,key=lambda v:atan2(v[1]-c.y,v[0]-c.x))
                slab(batch,pts,1.42,1.54,CUT)
        elif name.startswith('Plot'):
            if level==0:transfer(batch,item,'Earth' if int(name[-2:])%4 else 'Grass',.88)
        elif name.startswith('Marker'):transfer(batch,item,CUT)
        elif name.startswith('Cross'):
            i=int(name[5:name.index('_')])
            v=Vector(item['pts'][4])-Vector(item['pts'][0])
            transfer(batch,item, OAK,.22+.12*(i%6),v)


def opening_list():
    """Центр на наружной грани, касательная вдоль фасада. Положительная глубина внутрь."""
    for side,series in ((-1,SOUTH),(1,NORTH)):
        for x,w in series:
            portal=x==ENTRY or (side==-1 and x==15.95)
            yield (x,side*HALF),(-side,0),w,*((0,2.92,w*.86) if portal else (3.17,6.36,w*.93)), 'door' if portal else 'aisle'
        for a,b in zip(AXES,AXES[1:]):
            yield ((a+b)/2,side*5.20),(-side,0),1.10,13.27,14.46,.88,'high'
    yield (0,0),(0,-1),4.66,4.05,10.48,4.52,'west'
    for x in (24.46,28.56):yield (x,-14),(1,0),1.78,1.95,4.79,1.65,'anna'
    from east import CHOIR_EDGES
    for i,(l,r) in enumerate(CHOIR_EDGES):
        wall=Wall(l,r,.84)
        w=2.40 if i==3 else 1.94 if i in (0,6,7) else 1.73
        yield wall.p(wall.n/2,0,-.42)[:2],(wall.dx,wall.dy),w,3.55,9.20,2.47,'east'
    for j,(floor,cap) in enumerate(LEVELS):
        for i,(pt,d) in enumerate([((38,-7.50),(0,1)),((34.55,-10.95),(1,0)),
                                  ((31.10,-7.50),(0,-1)),((34.55,-4.05),(-1,0))]):
            if j<4 and i>=2:continue
            if i==0 and j==0:
                yield (38,-8.25),d,1.32,0,2.,1.02,'door'
                continue
            w,base,h,a=TOWER_LIGHTS[j]
            yield pt,d,w,base,h,a,'bell' if j>=4 else 'tower'


def lancets(batch,level):
    for (x,y),(du,dv),w,h,z,rise,kind in opening_list():
        wall=Wall((x,y),(x+du,y+dv),.2)
        def p(u,v,d):return wall.p(u,v,d)
        def panel(outline,a,b,material,grain=None):
            batch.solid(*[[p(u,v,d) for u,v in outline] for d in (a,b)],material,grain)
        def rect(l,r,b,t,d,e,key,grain=None):
            panel([(l,b),(r,b),(r,t),(l,t)],d,e,key,grain)
        a=w/2
        south=kind=='door' and y<0 and du!=0
        surround(batch,wall,a,h,z,rise,kind,level,south)
        if kind!='door':
            if kind!='bell':
                # Свинцовые поля между поперечинами слегка прогибаются.
                # Глубина меняется плавно, грани соседних полей совпадают.
                phase=x*2.91+y*.64+h
                cross=[h]+[h+j*1.14 for j in range(1,1+int((z-h)/1.21))]+[z]
                if z-cross[-2]<.15:cross.pop(-2)
                depths=[.462+.048*sin(phase+j*2.3) for j in range(len(cross)+1)]
                batch.tone=1.04+.19*cos(x*2.12+y*.72+z)
                for j,(low,high) in enumerate(zip(cross,cross[1:])):
                    batch.add([p(u,v,d) for u,v,d in [(-a,low,depths[j]),(a,low,depths[j]),
                               (a,high,depths[j+1]),(-a,high,depths[j+1])]],[(0,1,2,3)],'Glass',age=.08)
                crown=arc(0,a,rise,z,1,0)+arc(0,a,rise,z,-1,0)[-2::-1]
                batch.add([p(u,v,depths[-2]+(v-z)*(depths[-1]-depths[-2])/rise) for u,v in crown],
                          [tuple(range(len(crown)))],'Glass',age=.08)
                batch.tone=None
            if kind in ('aisle','east','anna','west','bell'):
                count=4 if kind=='west' else 3 if kind=='east' and w>2 else 2
                tracery(batch,wall,a,h,z,rise,count,level)
                if not level and kind!='bell':
                    glass(batch,wall,a,h,z,rise,kind)
                    for j in range(1,1+int((z-h)/1.21)):
                        u=h+j*1.14
                        rect(-a,a,u-.016,u+.016,.27,.31,IRON)
            continue
        # Створки за косяками. Каменный тимпан над южной притолокой остаётся в обоих LOD.
        d=.34 if south else .24
        cutoff=2.61 if y<0 and du else z
        if not (y<0 and du):
            crown=arc(0,a,rise,z,-1,0)[:-1]+arc(0,a,rise,z,1,0)[::-1]
            panel(crown,d,d+.082,OAK,Z)
        rect(-a,a,-.025,cutoff,d,d+.08,OAK,Z)
        if level:
            if south:
                rect(-.021,.021,.01,cutoff-.01,d-.03,d,IRON)
                for ht in (.37,cutoff-.35):
                    for l,r in [(-a,-.20),(.20,a)]:
                        rect(l,r,ht-.04,ht+.04,d-.048,d,IRON)
            continue
        count=round(a/.19)*2
        for j in range(count):
            l=-a+j*w/count
            # Фаска на досках, узкий просвет и более широкая щель посередине.
            gap=.009 if j==count//2 else .003
            left,right=l+gap,l+w/count-.003
            b=d-.032-.004*cos(j*2.7)
            shape=[(left,d),(right,d),(right,b+.009),(right-.008,b),(left+.009,b),(left,b+.007)]
            batch.solid(*[[p(u,h,m) for u,m in shape] for h in (.025+.01*sin(j*1.7),cutoff-.014)],BOARD,Z)
        for side in (-1,1):
            for ht in (.37,cutoff-.35):
                u=side*a
                end=side*a*.22
                rect(*sorted((u,end)),ht-.036,ht+.036,d-.059,d-.034,IRON)
                for k in (.24,.65,.90):
                    m=(u-end)*k+end
                    batch.rod(p(m,ht,d-.058),p(m,ht,d-.088),.031,IRON,6,.011)
                if y<0 and du:
                    # Ломаная верхняя грань ремня даёт узкую светлую фаску.
                    batch.solid(*[[p(t,ht+v,d+k) for v,k in
                                   [(.036,-.042),(.025,-.072),(-.012,-.072),(-.031,-.059)]]
                                  for t in (u,end)],IRON)
            panel([(side*.077,.948),(side*.176,.948),(side*.191,1.156),
                   (side*.127,1.207),(side*.062,1.16)],d-.058,d-.035,IRON)
            knob=p(side*.127,1.043,d-.099)
            batch.rod(p(side*.127,1.11,d-.035),p(side*.127,1.11,d-.113),.033,IRON)
            batch.eye(Vector(knob),.079,.057,.017,Vector((dv,-du,0)),12,IRON)


def finishings(batch,level):
    # Цоколь и скошенный отлив поверх него, с разрывом у дверей.
    def course(a,b,z,side=1,plinth=True):
        w=Wall(a,b,0)
        section=[(-.11,z-.17),(-.11,z-.085),(-.025,z),(.018,z),(.018,z-.17)]
        batch.solid(*[[w.p(x,h,side*d) for d,h in section] for x in (0,w.n)],CUT)
        if plinth:
            batch.solid(*[[w.p(x,h,d*side) for x,d in [(0,-.074),(w.n,-.074),(w.n,.016),(0,.016)]]
                          for h in (-.68,z-.17)],STONE)
    for s,spans in [(-1,[(0,4.90),(8.10,14.57),(17.33,22.65)]),(1,[(0,5.08),(7.92,31.8)])]:
        for l,r in spans:course((l,s*HALF),(r,s*HALF),.81,-s)
        course((0,s*10.30),(22.65 if s<0 else 31.8,s*10.30),8.97,-s,False)
        course((0,s*5.2),(31.1 if s<0 else 31.8,s*5.2),15.67,-s,False)
    course((0,10.3),(0,-10.3),.81)
    course((22.65,-14),(31.10,-14),.84)
    course((22.65,-14),(31.10,-14),1.95,1,False)
    course((22.65,-10.3),(22.65,-14),1.95,1,False)
    chapel_window(batch,level)
    course((22.65,-10.3),(22.65,-14),.74)
    course((31.10,-10.95),(31.10,-14),.74,-1)
    course((31.1,-10.95),(38,-10.95),.85)
    course((38,-10.95),(38,-9.17),.85)
    course((38,-7.33),(38,-5.35),.85)
    for i,(l,r) in enumerate(zip(APSE,APSE[1:])):
        if not i:l=(38,-5.35)
        course(l,r,.93)
        course(l,r,3.55,1,False)
        course(l,r,13.3,1,False)
    # Вынос гребня и водоразделов. Для черепицы UV определяются по граням.
    for a,b in [((-.26,0,24.64),(32.06,0,24.64)),((32.06,0,20.30),(44.30,0,20.30))]:
        batch.rod(a,b,.137,TILE,8)
    for u,v in [(46.87,-5.74),(50.04,-2.4),(50.04,2.4),(46.87,5.74)]:
        batch.rod((44.30,0,20.30),(u,v,13.412),.106,TILE,6)
    for u,v in [(30.78,-11.27),(38.32,-11.27),(38.32,-3.73),(30.78,-3.73)]:
        batch.rod((u,v,BELTS[-1]+.11),(34.55,-7.50,BELTS[-1]+8),.105,TILE,6)
    batch.rod((34.55,-7.5,BELTS[-1]+7.92),(34.55,-7.5,BELTS[-1]+9.28),.056,IRON,6)
    batch.rod((34.11,-7.5,BELTS[-1]+8.86),(34.99,-7.5,BELTS[-1]+8.86),.052,IRON,6)
    if level:return
    # Узкие полукруглые арочки сгущены под первыми четырьмя поясами.
    for l,r in [((31.1,-10.95),(38,-10.95)),((38,-10.95),(38,-4.05)),
                ((38,-4.05),(31.1,-4.05)),((31.1,-4.05),(31.1,-10.95))]:
        wall=Wall(l,r,.1)
        for j,(floor,z) in enumerate(LEVELS[:4]):
            if j<3 and (l[1]==-4.05):continue
            for i in range(10):
                u=.39+.68*i
                def curve(radius):
                    return [(u+radius*cos(m*pi/5),z-.49+radius*sin(m*pi/5)) for m in range(6)]
                outline=curve(.34)+curve(.238)[::-1]
                # Тыл фриза вплотную к стене. В оболочку идут лицо и ребра.
                front=[wall.p(t,h,-.17) for t,h in outline]
                rear=[wall.p(t,h,0) for t,h in outline]
                n=len(front)
                faces=[tuple(range(n))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
                batch.add(front+rear,faces,CUT)
                # Тыльная плоскость и скрытая верхняя постель под малой аркой.
                lip=[(-.075,z-.49),(-.096,z-.60),(.096,z-.60),(.075,z-.49)]
                batch.add([wall.p(u-.34+q,h,d) for d in (-.178,0) for q,h in lip],
                          [(0,1,2,3),(0,4,5,1),(1,5,6,2),(2,6,7,3)],CUT)
    # Виноградный побег на раннем портале. Условное резное обрамление по H06.
    for sign in (-1,1):
        for j in (0,1):
            x=ENTRY+sign*(1.28+.145*j)
            y=-10.3-.125-.13*j
            batch.rod((x,y,.25),(x,y,2.81),.093,CUT,10)
            batch.rod((x,y,.08),(x,y,.32),.153,CUT,10,.12)
            batch.rod((x,y,2.71),(x,y,2.90),.108,CUT,10,.156)
        pts=arc(ENTRY,1.18,2.36*.86,2.92,sign,.24)
        for i,((x,h),(u,z)) in enumerate(zip(pts,pts[1:])):
            batch.rod((x,-10.573,h),(u,-10.573,z),.054,CUT,7)
            e=sign*(-1)**i
            a,b=(x+u)/2,(h+z)/2
            leaf=[(a,b),(a+.076*e,b+.07),(a+.11*e,b+.045),(a+.13*e,b+.12),
                  (a+.165*e,b+.175),(a+.093*e,b+.16),(a+.047*e,b+.198),(a+.03*e,b+.097)]
            batch.solid(*[[(t,d,k) for t,k in leaf] for d in (-10.634,-10.582)],CUT)
    # В щели у ворот не продолжаем ни порог, ни ряд ограды.


def build(path,out):
    if out.exists():raise FileExistsError(out)
    items=json.loads(path.read_text())
    frame=bpy.context.scene
    frame.use_fake_user=True
    game=bpy.data.scenes.new('Johannes')
    bpy.context.window.scene=game
    game.unit_settings.system='METRIC'
    game['source']='St. Johannes | 1513, frame 1'
    watch=frame.objects['ANCHOR_place__tower_watch']
    game.collection.objects.link(watch)
    for asset in ASSETS:
        build_part(asset,items)
    # Экспортёр считает относительно родителя COL и берёт якоря ниже него.
    # Вложенные точки отсчёта позволяют оставить единственный якорь сторожа.
    parent=None
    for asset,x,y in [('Johannes',ENTRY,-HALF),('TurmAnna',26.875,-14),('Chor',41.5,-5.35)]:
        datum=bpy.data.objects.new('Origin_'+asset,None)
        game.collection.objects.link(datum)
        datum.parent=parent
        datum.matrix_world=Matrix.Translation((x-ENTRY,y+HALF,0))
        bpy.context.view_layer.update()
        for ob in game.objects:
            if ob.name=='COL_'+asset or ob.name.startswith('SM_'+asset+'_'):
                ob.parent=datum
                ob.matrix_parent_inverse=datum.matrix_world.inverted()
        parent=datum
    watch.parent=parent
    watch.matrix_parent_inverse=parent.matrix_world.inverted()
    game.camera=frame.camera.copy()
    game.collection.objects.link(game.camera)
    game.camera.name='CAM_Johannes'
    game.camera.animation_data_clear()
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.shading.color_type='MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)



ASSETS=('Johannes','Chor','TurmAnna','Kirchhof')


class Part(Surface):
    yard=False
    fence=False

    def owns(self,pts):
        x,y,z=(sum(c)/len(c) for c in zip(*pts))
        if self.fence:part='Johannes'
        elif self.yard:part='Kirchhof'
        elif (22.5<x<31.16 and y<-10.31) or (30.9<x<38.3 and y<-3.84 and (z>20.3 or y<-5.36 or x<38)):
            part='TurmAnna'
        elif x>31.8:part='Chor'
        else:part='Johannes'
        return self.name.startswith(part+'_')

    def add(self,pts,faces,key,grain=None,age=None):
        if self.owns(pts):super().add(pts,faces,key,grain,age)

    def patch(self,points,slot,reverse=False):
        if self.owns(points):super().patch(points,slot,reverse)


def choir_turret(batch,level):
    """LABW, деталь над хором. Низкая коньковая башенка C, без кольца у креста."""
    x=41.72
    # Низ фартука заходит под оба ската на 0,1 м. Верх опирается на обвязку.
    def ring(r,z):
        pts=[]
        for i in range(8):
            a=pi*(i+.5)/4
            y=r*sin(a)
            pts.append((x+r*cos(a),y,20.20-1.20*abs(y) if z is None else z))
        return pts
    batch.solid(ring(.75,None),ring(.69,20.55),OAK,Z)
    batch.solid(ring(.636,20.51),ring(.636,21.42),OAK,Z)
    batch.solid(ring(.839,21.42),ring(.552,22.03),OAK,Z)
    batch.solid(ring(.552,22.03),ring(.046,25.39),OAK,Z)
    if level<2:
        for h,a,r,d in ((20.48,20.59,.77,.71),(21.28,21.44,.68,.863),(21.99,22.09,.594,.552)):
            batch.solid(ring(r,h),ring(d,a),OAK)
        if level==0:
            # Стойки и сдвоенные узкие прорези тёмной деревянной обшивки.
            for i,(p,q) in enumerate(zip(ring(.638,20.56),ring(.638,21.34))):
                batch.rod(p,q,.049,OAK,6)
                a=pi*i/4
                for shift in (-.089,.089):
                    def pt(t,h,r):
                        return (x+r*cos(a)-(t+shift)*sin(a),r*sin(a)+(t+shift)*cos(a),h)
                    batch.solid(*[[pt(t,h,r) for t,h in ((-.043,20.76),(.043,20.76),
                                 (.043,21.16),(0,21.218),(-.043,21.16))] for r in (.574,.596)],IRON)
    metal=IRON if level==0 else OAK
    batch.rod((x,0,25.26),(x,0,26.24),.036,metal,6)
    batch.rod((x-.29,0,25.94),(x+.29,0,25.94),.034,metal,6)


def build_part(asset,items):
    for level in range(3):
        batch=Part(asset+'_Shell_LOD'+str(level),'Game_LOD'+str(level),OFFSET)
        if level<2:envelope(batch,items,level)
        else:mass(batch,items,level)
        if level<2:
            lancets(batch,level)
            finishings(batch,level)
            batch.yard=True
            courtyard(batch,items,level)
            batch.yard=False
        trim(batch,level)
        if level==0:
            eaves(batch)
            details(batch)
            surface_history(batch)
        if asset=='Chor':choir_turret(batch,level)
        ob=batch.finish()
        print(ob.name,len(ob.data.loop_triangles),len(ob.data.materials),
              [s.name for s in ob.data.materials])
        ob.hide_set(level>0)
        ob.hide_render=level>0
    if asset=='Kirchhof':return
    batch=Part(asset+'_Collision','Game_COL',OFFSET)
    mass(batch,items,-1)
    bench_envelope(batch)
    trim(batch,-1)
    ob=batch.finish()
    ob.name='COL_'+asset
    ob.data.materials.clear()
    ob.hide_set(True)
    ob.hide_render=True
    ob.display_type='WIRE'
    print(ob.name,len(ob.data.loop_triangles))
if __name__=='__main__':
    build(*map(Path,sys.argv[sys.argv.index('--')+1:]))
