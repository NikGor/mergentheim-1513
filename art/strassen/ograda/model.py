"""Две дворовые ограды. Локальная Y направлена от зрителя за стену."""
from pathlib import Path
import sys
from random import Random
from math import sin, cos, sqrt, asin, pi
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'geraete'))
sys.dont_write_bytecode = True
from game_mesh import Batch, BOARD, IRON, COLORS
from parts import loft, rx

BUT, LIME, TILE, MOSS = 'MAT_Rubble','MAT_Lime','MAT_Tile','MAT_Grass'
STONE = 'MAT_Limestone'
COLORS.update(MAT_Limestone='b7aca0')


def section(m, gate):
    rng = Random(109 if not gate else 111)
    rand = rng.uniform
    width,depth,top = (6.4,.60,3.85) if gate else (3.,.45,1.85)
    left,right = (-.135,width) if gate else (0,width+.145)
    near = m.lod == 0
    far = m.lod == 2

    def slab(a,b,y,d,h,z,mat=BUT,**kw):
        if mat in (STONE,BOARD) and gate and (z-h<.49 or y>.5):
            kw['grain'] = (0,0,1) if z-h>b-a else (1,0,0)
        m.box(((a+b)*.5,(y+d)*.5,(h+z)*.5),(b-a,d-y,z-h),mat,**kw)

    def extrusion(poly,y,d,mat,**kw):
        m.add(loft([[(x,v,z) for x,z in poly] for v in (y,d)]),mat,0,**kw)

    if m.lod < 0:
        if gate:
            for a,b in [(left,.70),(3.50,right)]:
                slab(a,b,0,depth,-1.51,top)
            # Настоящий свод над габаритом. Отдельные тела распахнутых створок.
            for j in range(10):
                a,b = .70+j*.28,.70+(j+1)*.28
                def arch(x):
                    return 2.8+sqrt((29/15)**2-(x-2.1)**2)-4/3
                extrusion([(a,arch(a)),(b,arch(b)),(b,top),(a,top)],0,depth,BUT)
            for x in (.61,3.59):
                slab(x-.086,x+.086,.60,2.24,.055,2.76)
            slab(4.44,5.46,-.135,.02,-.1,.09)
        else:
            slab(left,right,0,depth,-1.51,top)
    else:
        body = top-.158
        # Основание и сплошное заполнение за лицевым камнем.
        sections = [(left,.70),(3.50,4.50),(5.40,right)] if gate else [(left,right)]
        for a,b in sections:
            slab(a,b,0,depth,-1.51,body,BUT)
        if gate:
            for center,r,spring,rise,n in [(2.1,1.4,2.8,.60,15),(4.95,.45,1.72,.45,9)]:
                radius = (r*r+rise*rise)/(2*rise)
                ang = asin(r/radius)
                base = spring+rise-radius
                count = (6 if r>1 else 4) if far else n
                def arc(theta,offset=0):
                    return center+(radius+offset)*sin(theta),base+(radius+offset)*cos(theta)
                joints = [-ang+2*ang*(i+(rand(-.18,.18) if 0<i<count and not far else 0))/count
                          for i in range(count+1)]
                for k in range(count):
                    u,v = joints[k:k+2]
                    p,q = arc(u),arc(v)
                    extrusion([p,q,(q[0],body),(p[0],body)],0,depth,BUT)
                    if not far:
                        thick = (.245 if r>1 else .185)+rand(-.046,.048)
                        x,y = u+.002,v-.002
                        extrusion([arc(x),arc(y),arc(y,thick),arc(x,thick)],rand(-.083,-.063),depth+.037,STONE,
                                  wet=rand(.01,.21),age=rand(.19,.89),tone=rand(.71,1.21))
                if not far:
                    for side in (-1,1):
                        edge = center+r*side
                        for j in range(round(spring/.32)):
                            stride = spring/round(spring/.32)
                            a,b = sorted((edge,edge+side*rand(.215,.32)))
                            slab(a,b,-.077,depth+.045,j*stride+.005,(j+1)*stride-.005,STONE,wet=.29)
            # Калитка с каменным порогом и полотном в четверти.
            slab(4.43,5.47,-.137,.45,-.08,.09,BUT if far else STONE)
            if far:
                slab(4.48,5.42,.12,.19,.09,2.17,BOARD)
            else:
                for j in range(6):
                    a,b = 4.5+.15*j,4.65+.15*j
                    def sill(x):
                        return 1.72+sqrt(max(0,.45**2-(x-4.95)**2))
                    poly = [(a,.10),(b-.002,.10),(b-.002,sill(b)+.03),
                            ((a+b)/2,sill((a+b)/2)+.01),(a,sill(a)+.03)]
                    m.add(loft([[(x,y,h) for x,h in poly] for y in (.097,.164)]),BOARD,2,age=.44)
                for z in (.39,1.53):
                    slab(4.5,5.14,.074,.098,z,z+.047,IRON)
                m.ring((5.19,.049,1.03),.048,.062,.015,IRON,10,rot=rx(pi/2))
                m.bar((5.19,.03,1.091),(5.19,.13,1.091),.016,IRON)
            # Косяки вынесены во двор. Свет между распахнутыми полотнами не уже арки.
            for sign,x in [(-1,.61),(1,3.59)]:
                if near:
                    for j in range(8):
                        y = .75+j*.186
                        slab(x-.031,x+.031,y,y+.184,.058,2.74+rand(-.012,.013),BOARD,age=rand(.23,.66))
                    for z in (.33,1.45,2.49):
                        slab(x-.061,x+.061,.75,2.231,z,z+.084,BOARD)
                        slab(x-sign*.078-.006,x-sign*.078+.006,.726,1.69,z+.008,z+.064,IRON)
                        m.bar((x,.75,z-.046),(x,.75,z+.12),.043,IRON,7)
                        slab(x-.046,x+.046,.56,.763,z,z+.063,IRON)
                        for y in (.84,1.39):
                            m.bar((x-sign*.067,y,z+.035),(x-sign*.085,y,z+.035),.014,IRON,5)
                else:
                    slab(x-.044,x+.044,.75,2.236,.055,2.77,BOARD)
            for x in (.416,3.793):
                m.lathe((x,-.122,0),[(-.14,.163),(.27,.146),(.41,.101),(.46,.052)],
                        BUT if far else STONE,6 if far else 10,wet=.49)

        # Участки обнажённой кладки на непрерывном известковом основании.
        if not far:
            for a,b in sections:
                lo = a+(.30 if gate and a>0 else .015)
                hi = b-(.30 if gate and b<right else .012)
                for side in (-1,1):
                    face = depth if side==1 else 0
                    def layer(amount):
                        return face+amount*side
                    def skin(poly,amount,mat,**kw):
                        extrusion(poly,*sorted((layer(-.006),layer(amount))),mat,**kw)
                    if near and (not gate or side<0):
                        z = -.044
                        while z<min(body-.14,1.23):
                            h = rand(.27,.36) if z<.22 else rand(.14,.223)
                            x = lo
                            while x<hi-.05:
                                w = min(hi-x,rand(.44,.77) if z<.22 else rand(.27,.52))
                                if w>.112 and (z<.22 or rng.random()<.24):
                                    cut = rand(.021,.055)
                                    poly = [(x,z+cut),(x+cut,z+.004),(x+w-.036,z+.019),
                                            (x+w-.011,z+h*.63),(x+w-.06,z+h-.012),(x+.024,z+h-.045)]
                                    skin(poly,rand(.004,.012),STONE,age=rand(.36,.86),wet=.15)
                                x += w
                            z += h
            # Непрерывная отбитая кромка. Раствор закрывает торцы сколов.
            for side in (-1,1):
                y = depth if side>0 else 0
                rough = near and (side<0 or not gate)
                count = round(width/((.037 if gate else .015) if rough else .164))
                verts,faces = [],[]
                # Рваный край из широких округлых выкрашиваний и мелких выбоин.
                chips = [(rand(left,right),rand(.047,.24),rand(-.14,.18)) for _ in range(round(6*width))]
                for i in range(count+1):
                    x = left+(right-left)*(i+(rand(-.33,.33) if 0<i<count else 0))/count
                    z = (1.12 if not gate else 1.48)+.19*sin(3.3*x)+.103*cos(6.7*x)
                    z += sum(h*sqrt(max(0,1-((x-u)/r)**2)) for u,r,h in chips)+rand(-.024,.024)
                    z = min(z,body-.09)
                    if i and rough and not gate:
                        z = max(verts[-3][2]-.064,min(verts[-3][2]+.064,z))
                    if gate:
                        for c,r,h,half in [(2.1,29/15,2.8-4/3,1.4),(4.95,.45,1.72,.45)]:
                            if abs(x-c)<half+.18:
                                z = max(z,h+sqrt(max(0,(r+rand(.025,.109))**2-(x-c)**2)))
                    z = min(body-.036,z)
                    face = y+side*.019
                    base = len(verts)
                    ledge = body-(.29+.15*sin(3*x)+.08*cos(8*x))
                    verts.extend([(x,y-side*.002,z+.007),(x,face,z),
                                  (x,face,max(ledge,(z+body)*.5)),(x,face,body)])
                    if i:
                        for k in (base,base+1,base+2):
                            quad = (k-4,k,k+1,k-3)
                            faces.append(quad if side<0 else quad[::-1])
                m.add((verts,faces),LIME,0,age=.82)
                if rough:
                    # Островки у края отслоения. В глубоком сколе остаётся раствор.
                    for k in range(7,count-2,13 if gate else 22):
                        x,_,z = verts[4*k+1]
                        if gate and (.39<x<3.82 or 4.25<x<5.68):
                            continue
                        z -= rand(.066,.14)
                        w,h = rand(.018,.075),rand(.015,.048)
                        patch = [(x-w,z),(x-.53*w,z-h),(x+.82*w,z-.64*h),
                                 (x+w,z+.47*h),(x-.24*w,z+h)]
                        extrusion(patch,*sorted((y-side*.003,y+side*.015)),LIME,age=.82)
            if not gate:
                # Поздняя заплата на месте узкого светового окна.
                slab(.76,1.59,.44,.495,.64,1.43,BUT)
                for j in range(6):
                    x = .785
                    while x<1.53:
                        w = min(1.562-x,rand(.19,.317))
                        z = .655+j*.123
                        extrusion([(x,z+.014),(x+w-.023,z+.004),(x+w-.01,z+.109),(x+.012,z+.116)],
                                  .48,rand(.503,.527),'MAT_Clay' if rng.random()<.66 else BUT,
                                  wet=.52,soot=.39,tone=rand(.70,.93))
                        x += w
                slab(.70,1.64,.44,.55,1.418,1.542,STONE)

        # Односкатная крышка с перекрытием рядов и сбитой кромкой.
        count = round(width/.204) if near else (9 if not far else 3)
        rows = 2 if near else 1
        def ridge(x,y):
            return top-.096+.032*sin(2.23*x)+.013*cos(5.42*x)-.125*y
        for i in range(10 if near else 3):
            step = (right-left)/(10 if near else 3)
            x = left+i*step
            corners = [(x,0),(x+step,0),(x+step,depth),(x,depth)]
            m.add(loft([[(u,v,body-.07) for u,v in corners],
                        [(u,v,ridge(u,v)+.028) for u,v in corners]]),BUT)
        for i in range(count):
            x = left+(right-left)*i/count
            w = (right-left)/count
            for j in range(rows):
                y = -.107+j*(depth+.178)/rows
                d = y+(depth+.178)/rows+(.059 if j<rows-1 else 0)
                offset = (.038 if near else .085)+j*.021+rand(-.008,.008)
                cross = [(x,y+.03),(x+.033,y),(x+w-.023,y),(x+w,y+.031),(x+w,d),(x,d)] if near else [(x,y),(x+w,y),(x+w,d),(x,d)]
                m.add(loft([[(u,v,ridge(u,v)+offset+h) for u,v in cross] for h in (-.045,.014)]),
                      TILE,0,wet=.17,age=rand(.39,.91))
        if near:
            # Нахлёст округлых накрывок по высокой кромке ската.
            n = round(width/.406)
            for i in range(n):
                rings = []
                for j in (0,1):
                    x = left+(right-left)*(i+j)/n+.022*j
                    r = .083-.012*j
                    rings.append([(x,.016+r*cos(t*pi/5),ridge(x,.016)+.032+r*sin(t*pi/5)) for t in range(6)])
                m.add(loft(rings),TILE,0,age=.68)
            # Низкие прерывистые дернины, по одной ленте вдоль каждого мокрого шва.
            def strip(a,b,y,base):
                steps = round((b-a)/.136)
                rings = []
                for i in range(steps+1):
                    x = a+(b-a)*i/steps
                    y0 = y+.024*sin(9*x)
                    z = .004 if base else ridge(x,y0)+(.109 if gate else .071)
                    w = rand(.029,.074)*(.07 if i in (0,steps) else 1)
                    h = (rand(.014,.028) if base else rand(.015,.046))*(.2 if i in (0,steps) else 1)
                    rings.append([(x,y0-w,z-.034),(x,y0-.017,z+h),(x,y0+w,z-.034)])
                    dx = rand(.089,.146)
                    high = z+h+rand(.091,.178)
                    quad = [(x-dx,y0,z),(x+dx,y0,z),(x+dx,y0+.016,high),(x-dx,y0+.016,high)]
                    uv = [(.758,.258),(.992,.258),(.992,.492),(.758,.492)]
                    for order in (quad,quad[::-1]):
                        m.add((order,[(0,1,2,3)]),'MAT_Sign',('sign',uv if order is quad else uv[::-1]))
                m.add(loft(rings),MOSS,0,wet=.46,age=.55)
            for a,b in ([(.06,1.37),(2.43,3.54),(4.92,6.21)] if gate else [(.17,1.37),(1.71,2.92)]):
                strip(a,b,.018 if gate else depth-.046,False)
            for a,b in sections:
                strip(a+.084,b-.09,-.045,True)
                if not gate:
                    strip(a+.046,b-.18,depth+.042,True)
    return width


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Hofmauern'
for name,gate in [('GardenArch',True),('YardWall',False)]:
    root = bpy.data.objects.new('BASE_'+name,None)
    root.location.y = 0 if gate else 4
    scene.collection.objects.link(root)
    for level in (0,1,2,-1):
        m = Batch(level)
        width = section(m,gate)
        key = 'COL_'+name if level<0 else f'SM_{name}_LOD{level}'
        if level==1 and gate:
            m.settings = [(BOARD if mat==IRON else mat,*params) for mat,*params in m.settings]
        mesh = m.create(key)
        for v in mesh.vertices:
            v.co.x -= width*.5
        if level>=0:
            uv,piece = mesh.uv_layers[0].data,mesh.uv_layers[1].data
            wear = mesh.color_attributes['Wear'].data
            for f in mesh.polygons:
                mat = mesh.materials[f.material_index].name
                n = f.normal
                for l in f.loop_indices:
                    x,y,z = mesh.vertices[mesh.loops[l].vertex_index].co
                    w = wear[l].color
                    if mat in (BUT,STONE) and abs(n.z)<.001:
                        # Общие постели по обе стороны и на торцах, в метрах.
                        uv[l].uv = (x*(-n.y)+y*n.x,z+.21)
                    if mat==STONE:
                        tone = .96+.196*sin(f.center.x*18.2+f.center.z*9.38)
                        piece[l].uv = (tone,2.)
                    if mat==LIME:
                        piece[l].uv = (.77,2.)
                        eaves = 3.692 if gate else 1.692
                        drip = (.5+.5*cos(31*x+sin(7*x)*2))**5 * max(0,1-(eaves-z)*2.7)
                        w[0] = .23+drip*.28
                        w[2] = .11+drip*.33
                        w[3] = .7
                    if mat!='MAT_Sign':
                        foot = max(0,min(1,1-z/.45))
                        w[0] = min(1,w[0]+.49*foot)
                        w[2] = min(1,w[2]+.54*foot)
            print(key,len(mesh.loop_triangles),len(mesh.materials))
            assert len(mesh.loop_triangles) <= (6000,3000,450)[level]
            assert len(mesh.materials) <= (8,5,3)[level]
        obj = bpy.data.objects.new(key,mesh)
        scene.collection.objects.link(obj)
        obj.parent = root
        obj.hide_set(level!=0)
        obj.hide_render = level!=0
        if level<0:
            obj.display_type = 'WIRE'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Hofmauern.blend'),compress=True)
