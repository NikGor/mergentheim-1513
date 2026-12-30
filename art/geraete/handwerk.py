"""Июльские прилавки, мастерские и перевозка товара. Blender 5.3, +Z вверх."""
import sys
from pathlib import Path
from math import cos, sin, tau, pi
from mathutils import Vector
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "materials"))
from madder import shade_wool
from game_mesh import asset, OAK, IRON, STONE, CLOTH, ROPE, BRASS, CLAY, DARK, HORN, STRAW
from parts import rx, ry, rz, loft, moved
from outskirts import weather, timber, BOTH

SIGN = 'MAT_Sign'
FRONT = rx(pi/2)


def dyed(m, shape, red, fade=.171):
    """Два лоскута атласа Sign, те же растительные красители, что у BurgAcht."""
    points, faces = shape
    start = len(m.settings)
    m.add(shape, SIGN)
    for index,face in enumerate(faces):
        p = [Vector(points[i]) for i in face]
        u = (p[1]-p[0]).normalized()
        v = (p[-1]-p[0]).cross(u).cross(u).normalized()
        coords = [(((304 if red else 48)+61+53*(a-p[0]).dot(u))/2048,
                   (1966+52*(a-p[0]).dot(v))/2048) for a in p]
        m.settings[start+index] = (SIGN,('paint',coords),0.,.96,fade,len(m.geos),None)


def counter(m, width, deep=.81, h=.917, wet=0.):
    """Съёмный настил на козлах. Нижние кромки ног уходят в землю."""
    if m.lod == 2:
        for d in BOTH:
            m.box((d*width*.36,0,.4),(.11,deep*.8,.92))
        m.box((0,0,h-.042),(width,deep,.084))
        return
    for d in BOTH:
        x = d*width*.363
        for sign in BOTH:
            timber(m,(x,sign*deep*.435,-.084),(x,sign*deep*.303,h-.081),.093)
        m.box((x,0,h-.122),(.135,deep+.039,.122))
        m.box((x,0,.341),(.102,deep*.74,.089))
        timber(m,(x,0,.406),(x-d*.363,0,h-.074),.075)
    m.box((0,0,.407),(.831*width,.099,.085))
    n = 4 if not m.lod else 1
    for j in range(n):
        m.box((0,deep*((j+.5)/n-.5),h-.035),(width+.023*sin(j),deep/n-.005,.07),wet=wet,tone=.91+.09*sin(8*j))
    if not m.lod:
        for d in BOTH:
            for j in range(n):
                y=deep*((j+.5)/n-.5)
                m.bar((d*width*.363,y,h-.018),(d*width*.363,y,h+.003),.011,OAK,7,tone=.7)


def bolts(m,x,y,h,count,red):
    """Каждая штука в три слоя. Сгибы на разных расстояниях от кромки."""
    if m.lod:
        m.box((x,y,h+.054*count),(.689,.485,.108*count),CLOTH,soot=.33 if red else .16)
        return
    for j in range(count):
        thick=.036+.005*sin(j*4+x)
        colored=j==(count-1 if red else 1)
        for layer in range(3):
            rings=[]
            for k in range(8):
                r=2*k/7-1
                u=x+r*(.318+.024*cos(j*7+x))+.022*sin(j*5)+.004*layer
                depth=.208+.026*cos(j*3+x)+.009*cos(3*r+layer)
                lip=max(0.,(r if red else -r)-.38)**2 if j==count-1 else 0
                edge=y+.023*sin(j+2*r)+.012*(layer-1)
                z=h+thick*(layer+.5)+.009*sin(3*r+1)+.007*cos(6*r+j)-.052*lip
                a=thick*.51
                rings.append([(u,edge+v,z+dz*a) for v,dz in [
                    (-depth-.133*lip,-.94),(-depth-.133*lip-a,0),(-depth-.133*lip,1),
                    (0,1.08),(depth,.94),(depth+a,0),(depth,-1),(0,-1.03)]])
            if colored:
                dyed(m,loft(rings),red)
            else:
                m.add(loft(rings),CLOTH,0,soot=.48 if j%2==0 else .058,age=.81)
        h+=3*thick-.002
    # Последнее полотнище не убрано в стопку. Его угол перевешивает сгиб.
    if not red:
        tail=[]
        for i in range(13):
            t=i/12
            u=x-.298+.535*t
            drop=.054+.165*(1-t)**2
            front=y-.259-.016*cos(8*t)
            top=h+.008*sin(6*t+1)
            path=[(u,y+.103,top),(u,front+.075,top+.011),(u,front+.015,top),
                  (u,front-.016,top-.036),(u,front-.033,top-drop)]
            tail.append(path+[(a,b+.009,c-.008) for a,b,c in reversed(path)])
        m.add(loft(tail),CLOTH,0,soot=.061,age=.69)


def draper(m):
    counter(m,2.526)
    for d in BOTH:
        m.box((d*1.168,.329,1.212),(.086,.092,2.534))
        timber(m,(d*1.168,.379,2.467),(d*1.168,-.782,2.148),.063)
        if m.lod<2:
            timber(m,(d*1.168,.33,1.767),(d*1.168,-.302,2.289),.061)
        bolts(m,d*.692,-.075,.917,4 if d<0 else 3,d>0)
    m.box((0,.337,2.473),(2.495,.062,.059))
    if m.lod==2:
        m.box((0,-.214,2.346),(2.56,1.25,.04),CLOTH,rx(.271))
        return
    # Провис у середины между боковыми выносами. Прямой подрубленный край.
    def fabric(x,y):
        return 2.421+.288*y-.136*(1-(x/1.26)**2)*(.73-.38*y)+.006*sin(x*11+y)
    edges=[-1.273]
    for j in range(17):
        edges.append(edges[-1]+(.103 if j%2==0 else .202)+.009*sin(j*4))
    for j in range(17):
        shape=[]
        for i in range(3 if not m.lod else 2):
            x=edges[j]+i*(edges[j+1]-edges[j])/(1 if m.lod else 2)
            path=[(x,y,fabric(x,y)) for y in ((.369,.16,-.32,-.7,-.85) if not m.lod else (.369,-.85))]
            path.append((x,-.857,fabric(x,-.85)-.025))
            shape.append(path+[(a,b+.006,c-.008) for a,b,c in reversed(path)])
        if j%2:
            m.add(loft(shape),CLOTH,0,age=.87,soot=.19+.056*sin(j))
        else:
            dyed(m,loft(shape),True,.364+.08*cos(j*2))
    if m.lod:
        return
    for d in BOTH:
        for i in range(3):
            m.ring((d*1.168,.329,2.38+.015*i),.059,.071,.014,ROPE,10)
    for side in BOTH:
        patch=[]
        for x in (.524,.609,.709,.795):
            patch.append([(x,y,fabric(x,y)+dz+side*.015) for y,dz in
                          [(-.794,0),(-.579,0),(-.579,.004),(-.794,.004)]])
        m.add(loft(patch),CLOTH,0,age=.8,soot=.29)


def scales(m,x,y):
    m.box((x-.46,y,1.578),(.067,.071,1.406))
    m.box((x-.192,y,2.23),(.682,.077,.07))
    timber(m,(x-.46,y,1.938),(x-.187,y,2.214),.051)
    m.bar((x,y,1.875),(x,y,2.205),.015,IRON)
    m.box((x,y,1.874),(.649,.031,.033),IRON,ry(-.055))
    for d in BOTH:
        u=x+d*.291
        low=1.419+d*.016
        m.lathe((u,y,low),[(0,.046),(.032,.132),(.066,.184),(.076,.18),(.046,.124),(.01,.04)],
                BRASS,16 if not m.lod else 8)
        for j in range(3):
            m.bar((u,y,1.87+d*.016),(u+.176*cos(j*tau/3),y+.176*sin(j*tau/3),low+.065),.005,IRON,4)
        if not m.lod:
            m.ring((u,y,1.856+d*.016),.021,.028,.011,IRON,9,FRONT)
    if not m.lod:
        m.ring((x,y,2.102),.047,.06,.021,BRASS,16,FRONT)
        m.bar((x,y-.021,1.889),(x-.024,y-.021,2.131),.006,BRASS)


def catch(m,x,y,h,angle,kind):
    # Длина, высота бока, толщина, изгиб и доля приплюснутой головы.
    length,width,thick,bow,jaw={
        'pike':(.71,.078,.049,-.061,.185), 'barbel':(.474,.072,.045,.032,.105),
        'roach':(.296,.064,.033,-.015,.082), 'carp':(.47,.121,.066,.023,.09)}[kind]
    rot=rz(angle)
    def at(t,u,v):
        return Vector((x,y,h))+rot@Vector(((t-.5)*length,u*width+bow*sin(pi*t),thick*v))
    if m.lod:
        m.bar(at(.05,0,1),at(.98,0,1),thick,HORN,5)
        return
    rows=[]
    for t,r in [(0,.18),(jaw,.51),(.28,.99),(.466,1),(.73,.59),(.853,.19),(.99,.74)]:
        row=[]
        for i in range(10):
            a=tau*i/10
            fork=.083*(1-abs(cos(a))) if t>.96 else 0
            row.append(at(t-fork,r*cos(a),1+r*sin(a)*(.18 if t>.9 else 1)))
        rows.append(row)
    m.add(loft(rows),HORN,0,wet=.43,soot=.107 if kind=='roach' else .254)
    m.bar(at(jaw,.16,1.42),at(jaw,.16,1.63),.012 if kind!='roach' else .008,DARK,7)
    for side in BOTH:
        m.add(loft([[at(.32,.68*side,z),at(.478,1.28*side,z),at(.53,.73*side,z)]
                    for z in (.98,1.09)]),IRON,0,wet=.82)
    m.bar(at(.22,.44,1.66),at(.63,.39,1.67),thick*.275,IRON,6)
    if kind=='barbel':
        for d in BOTH:
            m.bar(at(0,.1*d,1),at(-.048,.421*d,.52),.003,DARK,4)


def fish(m):
    counter(m,2.89,wet=.93)
    if m.lod==2:
        for x in (-.771,.054,.947):
            m.box((x,0,.982),(.597,.468,.133),IRON)
        return
    scales(m,-.781,.069)
    for data in [(-.831,-.189,.917,-.19,'pike'),(-.875,.063,.917,.24,'barbel'),
                 (-.58,.146,.917,-.87,'roach'),(-.756,-.068,.997,-.69,'carp'),
                 (-.82,.017,1.084,.307,'roach'),(.001,.12,.917,2.92,'carp'),
                 (.136,-.146,.917,3.54,'pike'),(.21,.105,.976,2.34,'barbel'),
                 (-.048,-.057,.968,2.32,'roach'),(.137,.042,1.034,.27,'roach')]:
        catch(m,*data)
    c=Vector((.924,.027,.917))
    m.lathe(c,[(0,.202),(.215,.31),(.216,.286),(.026,.193)],OAK,16,tone=1.19)
    if m.lod:
        return
    for i in range(9):
        r=.212+.011*i
        m.ring(c+Vector((0,0,.021+.024*i)),r-.01,r+.014,.019,ROPE,23)
    for i in range(19):
        t=i*tau/19
        m.bar(c+Vector((.208*cos(t),.208*sin(t),.017)),c+Vector((.31*cos(t),.31*sin(t),.233)),.012,OAK,5)
    for i in range(7):
        catch(m,.91,.087*(i%3-1),.946+.06*(i//3)+.008*i,-.268+.471*i,'roach')
    # Лоток придвинут вперёд, под продольной связью козел.
    m.box((-.089,-.264,.018),(1.524,.638,.071),wet=.85)
    for d in BOTH:
        m.box((-.089,-.264+d*.297,.156),(1.524,.044,.289),wet=.85)
        m.box((-.089+d*.736,-.264,.156),(.048,.55,.291),wet=.85)
    m.box((-.089,-.264,.234),(1.417,.548,.012),'MAT_Water',wet=.93)


def loaves(m):
    counter(m,2.174)
    for j in range(1 if m.lod==2 else 3):
        for i in range((5,4,3)[j]):
            x=.365*(i-2+j/2)
            y=(-.175,.161,-.016)[j]
            h=.917+(.112 if j==2 else 0)
            m.lathe((x,y,h),[(0,.13),(.056,.178),(.105,.157),(.14,.109),(.15,.024)],
                    CLAY,(14,7,5)[m.lod],age=.07+.107*i,tone=.95+.146*sin(i*8+j))
            if not m.lod:
                for d in BOTH:
                    m.bar((x-.098,y+.037*d,h+.143),(x+.095,y+.037*d,h+.143),.012,OAK,6)
    if not m.lod:
        for d in BOTH:
            m.box((d*1.012,0,.965),(.034,.785,.088))
        m.box((0,.376,.97),(2.023,.039,.096))


def mercer(m):
    counter(m,2.31)
    for d in BOTH:
        m.box((d*1.083,.326,1.157),(.109,.119,2.462))
        m.box((d*1.083,-.35,1.042),(.102,.102,2.184))
        timber(m,(d*1.083,.431,2.403),(d*1.083,-.631,2.027),.087)
    m.box((0,-.445,2.058),(2.279,.091,.092))
    n = 12 if not m.lod else 1
    for j in range(n):
        m.box((2.546*((j+.5)/n-.5),-.11,2.281), (2.546/n-.003,1.283,.072),rot=rx(.341))
    m.box((0,.371,1.645),(2.074,.042,1.554))
    if m.lod==2:
        m.box((0,.129,1.42),(1.834,.34,1.013),CLAY)
        return
    for j in range(4):
        z=.936+j*.287
        m.box((0,.172,z),(2.157,.403,.043))
        for k in range(6):
            x=(k-2.5)*.331
            h=.147+.046*sin(8*k-j)
            m.box((x,.147,z+.022+h/2),(.314,.293,h),tone=.82+.117*sin(3*k+j))
            if not m.lod:
                m.box((x,.136,z+.024+h),(.318,.309,.021),tone=1.036)
                if (k+j)%2:
                    m.box((x,-.021,z+h*.5),(.096,.048,.024),tone=1.23)
    if m.lod:
        return
    for i,scale in enumerate((.83,1.23,.69,1.02)):
        x=-.92+i*.26
        z=1.628+.131*cos(2*i)
        m.cord([(x,-.446,2.121),(x,-.504,2.045),(x,-.469,z+.112*scale)],.008,5)
        rings=[]
        for level,radius in [(-.15,.024),(-.12,.084),(-.04,.103),(.058,.067),(.115,.021),(.161,.056),(.16,.047),(.115,.012)]:
            ring=[]
            for k in range(16):
                a=k*tau/16
                r=radius*scale*(1+.183*cos(a*5+i)*(.72+level*3))
                ring.append((x+r*cos(a)+.03*(level-.11),-.469+r*sin(a),
                             z+scale*(level+.014*cos(3*a+i))))
            rings.append(ring)
        m.add(loft(rings),CLOTH,2,age=.68,soot=.064*i)
        for t in (0,.009):
            m.ring((x,-.469,z+.109*scale+t),.017*scale,.033*scale,.01,ROPE,10)
    bolts(m,-.635,-.162,.917,2,False)
    for i,x in enumerate((-.081,.328,.786)):
        h=.17+.042*cos(i*4)
        rings=[]
        for level,radius in [(0,.128),(.038,.175),(h*.77,.153),(h,.177),(h+.006,.16),(h-.062,.134)]:
            rings.append([(x+radius*cos(a),-.21+radius*sin(a),
                          .917+level*(1+.091*sin(4*a+i)+.056*cos(7*a)))
                          for a in [k*tau/18 for k in range(18)]])
        m.add(loft(rings),CLOTH,2,age=.53,soot=.12*i)
        # Верх открытого мешка с россыпью товара.
        for j in range(31):
            a=2.4*j
            r=.022*j**.5
            m.lathe((x+r*cos(a),-.21+r*sin(a),.917+h+.008-r*.504),
                    [(0,.02),(.022,.031),(.043,.011)],(CLAY,DARK,HORN)[i],6,soot=.31*i)


def butcher(m):
    for d in BOTH:
        m.box((.722*d,.145,1.017),(.13,.135,2.185))
        m.box((.722*d,0,.056),(.15,.769,.187))
        if m.lod<2:
            timber(m,(.724*d,-.315,.096),(.724*d,.143,.686),.092)
            timber(m,(.721*d,.145,1.637),(.334*d,.145,2.032),.082)
    m.box((0,.145,2.019),(1.777,.148,.154))
    m.lathe((.194,-.113,.42),[(0,.274),(.396,.288),(.416,.269)],OAK,(18,9,6)[m.lod],tone=.73,wet=.59)
    for k in range(3):
        a=k*tau/3+.61
        m.bar((.194+.235*cos(a),-.113+.235*sin(a),-.082),(.194+.152*cos(a),-.113+.152*sin(a),.455),.051,OAK,5)
    if m.lod==2:
        return
    m.bar((-.483,.043,1.821),(-.352,-.047,.973),.034,OAK,9)
    m.cord([(-.441,.062,1.719),(-.489,.036,2.102),(-.417,.221,2.109),(-.469,.257,1.94),(-.511,.046,1.74)],.013)
    # Выгнутое лезвие перед стойкой, обух выступает за рукоять.
    edge=[(-.465,1.053),(-.26,1.037),(-.139,.943),(-.093,.995),(-.07,1.113),(-.088,1.227),(-.264,1.165),(-.465,1.156)]
    m.add(loft([[(x,y,h) for x,h in edge] for y in (-.078,.009)]),IRON,0)
    for k in range(3):
        x=-.121+k*.262
        m.ring((x,.145,1.997),.117,.128,.021,IRON,9,ry(pi/2))
        path=[(x,.145,1.877),(x,.145,1.67),(x,.111,1.604),(x,.035,1.595),(x,-.018,1.673)]
        for a,b in zip(path,path[1:]):
            m.bar(a,b,.012,IRON,5)


def shoe(m,x,y,h,style,angle,shade,lying):
    # Низкая туфля с ремешком, узкий закрытый башмак и высокий со шнуровкой.
    rings=[]
    toe=(.052,.014,.042)[style]
    high=(.095,.132,.152)[style]
    for d,w,b,t in [(-.175,toe,.03,.056),(-.132,.069,.015,.075),(-.034,.066,.013,high*.71),
                    (.031,.057,.014,high),(.104,.061,.012,high),(.142,.051,.014,high*.93)]:
        rings.append([(w*a,d,b+(t-b)*v) for a,v in
                      [(-.86,0),(.86,0),(1,.33),(.76,.822),(0,1),(-.76,.822),(-1,.33)]])
    rot=rz(angle)@ry(pi/2 if lying else 0)
    origin=Vector((x,y,h+.068*lying))
    m.add(moved(loft(rings),origin,rot),CLAY,rot@Vector((0,1,0)),wet=.18,soot=shade,tone=1.21-.56*shade)
    if m.lod:
        return
    c=origin+rot@Vector((0,.072,0))
    top=(.103,.158,.264)[style]
    m.lathe(c,[(high*.66,.057),(top-.015,.067),(top,.073),(top,.061),(high*.71,.048)],
            CLAY,10,rot,soot=shade,wet=.22)
    m.bar(c+rot@Vector((0,0,top-.009)),c+rot@Vector((0,0,top-.004)),.058,DARK,9)
    m.add(moved(loft([[(a*.98,d,z) for a,d,_ in [r[0] for r in rings]+[r[1] for r in rings[::-1]]]
                      for z in (.002,.019)]),origin,rot),DARK,1)
    if style==2:
        for i in range(3):
            m.bar(c+rot@Vector((-.033,-.058,.151+.031*i)),c+rot@Vector((.033,-.057,.162+.031*i)),.005,ROPE,4)
    if not style:
        m.box(c+rot@Vector((0,-.071,.09)),(.106,.021,.012),DARK,rot)


def shoes(m):
    for d in BOTH:
        m.box((.636*d,0,.86),(.053,.452,1.882))
    m.box((0,.191,.933),(1.254,.041,1.704),tone=.726)
    m.box((0,0,1.811),(1.391,.506,.063))
    for j,row in enumerate(((2,1,0),(1,None,2),(0,2,1),(2,0,None),(1,0,2))):
        h=.121+j*.34
        m.box((0,0,h-.021),(1.261,.471,.042))
        for k,style in enumerate(row):
            if style is None:
                continue
            x=(k-1)*.39
            if m.lod==2:
                m.box((x,-.021,h+.076),(.294,.312,.149),CLAY,soot=.66)
                continue
            shade=.44+.381*cos(3*j+8*k)
            lying=(j,k) in [(0,2),(1,0),(3,1)]
            for d in BOTH:
                shoe(m,x+.088*d-(.073 if lying else 0),-.023+.017*sin(j+d),h,style,
                     .181*sin(j*6+k*2)+.087*d,shade,lying)


def anvil(m):
    # Узкая оправка с плоской лопаткой на одной колоде, малое кузнечное
    # подставное железо на соседней. Верх железа слегка сбит у углов.
    for d in BOTH:
        x=.215*d
        z=.584 if d<0 else .49
        m.lathe((x,0,0),[(-.083,.207),(.141,.196),(z-.03,.165),(z,.158)],
                OAK,(13,8,6)[m.lod],tone=.823+.14*d)
        if m.lod<2:
            m.ring((x,0,z-.088),.165,.18,.039,IRON,13)
        if d<0:
            rings=[]
            for dz,w,b in [(-.03,.047,.045),(.191,.034,.037),(.285,.081,.066),
                           (.345,.159,.094),(.389,.163,.099),(.4,.154,.09)]:
                rings.append([(x+w*u,b*v,z+dz) for u,v in
                              [(-1,-.8),(-.91,-1),(.89,-1),(1,-.84),(1,.86),(.93,1),(-.92,1),(-1,.83)]])
            m.add(loft(rings),IRON,0)
        else:
            m.box((x,0,z+.124),(.261,.24,.264),IRON)
            m.box((x+.156,0,z+.218),(.084,.091,.069),IRON)
        if not m.lod:
            for a in BOTH:
                m.bar((x+.107*a,-.128,z-.162),(x+.043*a,-.038,z+.052),.012,IRON,6)


def cask(m,p,rot,scale=1.):
    v=rot@Vector((0,0,1))
    count=(18,10,7)[m.lod]
    section=[(0,.271),(.122,.293),(.457,.334),(.785,.294),(.912,.272)]
    if not m.lod:
        for j in range(count):
            strips=[]
            for h,r in section:
                strips.append([(s*cos(a),s*sin(a),h) for a,s in
                               [(tau*j/count+.002,r-.007),(tau*(j+.5)/count,r),(tau*(j+1)/count-.002,r-.007),
                                (tau*(j+1)/count-.002,r-.029),(tau*j/count+.002,r-.029)]])
            pts,faces=loft(strips)
            m.add(moved(([Vector(a)*scale for a in pts],faces),p,rot),OAK,v,tone=.923+.116*cos(j*24))
        for h in (.014,.88):
            m.lathe(Vector(p)+h*scale*v,[(0,.261*scale),(.017*scale,.261*scale)],OAK,18,rot)
    else:
        m.lathe(p,[(h*scale,r*scale) for h,r in section],OAK,count,rot)
    if m.lod<2:
        for h,r in [(.07,.285),(.216,.309),(.697,.309),(.843,.285)]:
            m.ring(Vector(p)+h*scale*v,(r-.013)*scale,(r+.006)*scale,.041*scale,IRON,count,rot)


def cooper(m):
    cask(m,(-.456,.051,.381),ry(pi/2))
    for d in BOTH:
        m.box((d*.237,.051,.032),(.106,.673,.118))
    if m.lod<2:
        m.bar((-.351,-.364,.063),(.144,-.351,.072),.026,OAK,8)
        m.bar((.137,-.478,.077),(.15,-.246,.077),.084,OAK,10,tone=.73)
        for y in (-.429,-.284):
            m.ring((.145,y,.077),.08,.087,.021,IRON,10,FRONT)


def tailor(m):
    counter(m,1.71,.625,.821)
    bolts(m,-.394,.027,.821,4,False)
    if m.lod<2:
        m.box((0,.242,1.339),(1.639,.215,.049))
        for d in BOTH:
            m.box((d*.772,.241,1.083),(.064,.091,.533))
        bolts(m,.312,.084,1.364,2,True)
        for s in BOTH:
            z=.836+s*.006
            m.ring((.122,.087*s,z),.064,.078,.014,IRON,14)
            edge=[(.175,.088*s),(.296,.023*s),(.391,-.002*s),(.733,-.138*s),(.375,-.044*s),(.275,.008*s)]
            m.add(loft([[(x,y,h) for x,y in edge] for h in (z-.006,z+.006)]),IRON,0)
        m.bar((.325,0,.82),(.325,0,.864),.019,BRASS,8)


def carriage(m):
    # Две низкие оси и пара ручек. Жаровня и бочки опираются на общий настил.
    for d in BOTH:
        m.box((.564*d,0,.343),(.121,1.598,.148))
        m.box((0,.477*d,.453),(1.926,.124,.108))
        if m.lod<2:
            m.bar((.592,.482*d,.474),(1.956,.482*d,.839),.047,OAK,8)
        for side in BOTH:
            c=Vector((.564*d,.728*side,.348))
            if m.lod==2:
                m.bar(c+Vector((0,-.054,0)),c+Vector((0,.054,0)),.348,OAK,8)
                continue
            m.ring(c,.284,.348,.079,OAK,18 if not m.lod else 9,FRONT)
            m.bar(c+Vector((0,-.098,0)),c+Vector((0,.098,0)),.089,OAK,9,tone=.719)
            for k in range(4):
                t=pi*(k+.117*d)/4
                u=Vector((.295*cos(t),0,.295*sin(t)))
                timber(m,c-u,c+u,.042)
            if not m.lod:
                m.ring(c,.343,.355,.072,IRON,18,FRONT)
                m.bar(c+Vector((0,-.113,0)),c+Vector((0,.113,0)),.025,IRON)
    n=8 if not m.lod else 1
    for j in range(n):
        m.box((1.851*((j+.5)/n-.5),0,.541),(1.851/n-.004,1.215,.077))


def oven(m):
    # Одна ось под сводом. На стоянке две ножки поддерживают ручки.
    m.box((-.258,0,.323),(.098,1.336,.106))
    for d in BOTH:
        c=Vector((-.258,.573*d,.324))
        timber(m,(-.829,d*.339,.416),(1.513,d*.339,.517),.078)
        timber(m,(.572,d*.34,.464),(.638,d*.345,-.038),.072)
        if m.lod==2:
            m.bar(c+Vector((0,-.041,0)),c+Vector((0,.041,0)),.324,OAK,9)
            continue
        timber(m,(.359,d*.339,.428),(.622,d*.339,.121),.047)
        m.ring(c,.265,.321,.078,OAK,22 if not m.lod else 11,FRONT)
        m.bar(c+Vector((0,-.094,0)),c+Vector((0,.094,0)),.07,OAK,9)
        for k in range(4):
            t=pi*(k+.12)/4
            u=Vector((.278*cos(t),0,.278*sin(t)))
            timber(m,c-u,c+u,.035)
        if not m.lod:
            m.ring(c,.315,.327,.072,IRON,22,FRONT)
            m.bar(c+Vector((0,-.115,0)),c+Vector((0,.115,0)),.021,IRON,7)
    for i in range(6 if not m.lod else 1):
        m.box((-.031,((i-2.5)*.165 if not m.lod else 0),.493),
              (1.527,.162 if not m.lod else .985,.069),rot=ry(-.043))
    m.box((-.087,0,.582),(1.311,.946,.151),CLAY,soot=.39)
    m.box((-.093,-.126,.661),(1.255,1.197,.063),DARK if m.lod==2 else STONE,soot=.49)
    # Глиносоломенный свод, прокопчённый у самого зева. Край формуется сплошным.
    center=-.117
    def arch(t,y,r=1.):
        back=1-.32*max(0.,y)**2
        noise=.011*sin(7*t+3*y)+.007*cos(13*t-y)
        return (center+(.549*back+noise)*cos(t)*r*min(1.,.32+.74*r),y,.688+(.646*back+noise)*sin(t)*r)
    n=(32,15,8)[m.lod]
    if m.lod==2:
        m.add(loft([[arch(i*pi/n,y) for i in range(n+1)] for y in (-.453,.411)]),CLAY,0)
        m.box((center,-.46,.824),(.336,.042,.298),DARK)
        return
    # Сечение от закопчённой внутренней кромки до спинки и обратно.
    profile=[(-.462,.491),(-.49,.535),(-.459,.861),(-.388,.992),(-.231,1.023),
             (.069,1.),(.307,.949),(.402,.801),(.43,.39),(.31,.36),(.11,.47),(-.31,.47)]
    shell=loft([[arch(i*pi/n,y,r) for y,r in profile] for i in range(n+1)])
    start=len(m.settings)
    m.add(shell,CLAY,1,tone=1.11,age=.91)
    for i in range(n):
        t=(i+.5)*pi/n
        for j,carbon in enumerate((.99,.96,.78,.31,.12,.08,.08,.1,.19,.82,.97,.99)):
            k=start+i*len(profile)+j
            smoke=carbon if j>=9 else carbon*(.38+.62*sin(t)**5)
            m.settings[k]=(CLAY,1,0.,.91,smoke,len(m.geos),1.11)
    m.add(loft([[arch(i*pi/n,y,.478) for i in range(n+1)] for y in (-.087,.31)]),DARK,1)
    m.box((center,-.193,.697),(.344,.618,.024),DARK)
    if m.lod:
        return
    # Заслонка снята с устья и прислонена к боку печи.
    m.add(loft([[(.452+offset+(z-.688)*.14,y,z) for y,z in
                 [(-.333,.645),(.264,.645),(.256,.883),(.123,.993),(-.155,.993),(-.33,.881)]]
                for offset in (0,.021)]),IRON,0)
    m.box((.542,-.03,.788),(.114,.162,.048),IRON)
    for a,length in ((.66,.72),(1.72,.92),(1.95,.49),(2.74,.61)):
        line=[arch(a+u*length,-.457-.029*(.86-r)/.316-.007,r) for u,r in
              [(0,.865),(.023,.785),(-.041,.762),(-.048,.692),(-.112,.627)]]
        for p,q in zip(line,line[1:]):
            m.bar(p,q,.0031*length,DARK,4)
    # Соломенные сечки в глиняной обмазке.
    for j in range(53):
        t=.11+(j*.794)%2.88
        y=-.34+.587*((j*.618)%1)
        r=1.022-.215*abs(y+.23) if y<-.23 else 1.023-.080*(y+.23)
        m.bar(arch(t,y,r),arch(t+.035*cos(j*2),y+.033,r),.003,STRAW,4,soot=.41)


def peel(m):
    # Лопата повёрнута рабочей плоскостью на улицу и прислонена к косяку.
    m.bar((-.076,-.131,-.036),(.047,.054,1.891),.028,OAK,9)
    section=[(1.73,.039),(1.826,.138),(1.93,.185),(2.238,.187),(2.288,.162),(2.304,.136)]
    rings=[[(.046+x*w,.047+.091*(z-1.73)+d*.012,z) for x,d in
            [(-1,-1),(1,-1),(1,1),(-1,1)]] for z,w in section]
    m.add(loft(rings),OAK,2,tone=1.183)
    if not m.lod:
        for i in range(4):
            m.ring((.041,.034+i*.001,1.696+.014*i),.024,.033,.014,ROPE,9,rx(-.091))
        for d in BOTH:
            m.bar((.046+d*.049,.022,1.814),(.046+d*.049,.076,1.814),.008,IRON)


def bundle(m):
    # Выпуклые щёки между тугими витками верёвки. Профиль без острых рёбер.
    def rounded(a):
        return (1 if a>0 else -1)*abs(a)**.46
    def point(a,h,extra=0):
        u,v=rounded(cos(a)),rounded(sin(a))
        s=max(.001,1-abs(h)**4)**.233
        fold=.018*cos(12*a+2*h)*cos(3*h)
        return ((.649+extra+fold)*s*u,(.417+extra+fold)*s*v,.425+(.42+extra)*h)
    n=(36,16,9)[m.lod]
    levels=[-.999,-.972,-.85,-.54,-.14,.28,.59,.831,.972,.999]
    m.add(loft([[point(tau*i/n,h) for i in range(n)] for h in levels]),CLOTH,0,age=.48)
    if m.lod==2:
        return
    # На каждом пересечении соседние звенья сходятся в общем узле.
    strands=12 if not m.lod else 6
    for j in range(strands):
        for d in BOTH:
            line=[]
            for i in range(31 if not m.lod else 11):
                t=i/(30 if not m.lod else 10)
                h=sin((t-.5)*3.056)
                a=(j+2*d*t)*tau/strands
                line.append(point(a,h,.023))
            m.cord(line,.014,5 if not m.lod else 4)
    if not m.lod:
        for h in (-.594,.586):
            m.cord([point(tau*j/36,h,.021) for j in range(37)],.017,5)
        for j in range(6):
            a=tau*j/6
            b=a+pi
            m.cord([point(a,.999,.013),(.085*cos(a),.067*sin(a),.868),point(b,.999,.013)],.013,5)


def porter(m):
    carriage(m)
    for d in BOTH:
        cask(m,(d*.432,0,.58),rz(.08*d),1.04)
        if m.lod<2:
            for j in BOTH:
                m.box((.798*d,.553*j,.934),(.07,.075,.765))
            m.box((0,.546*d,1.089),(1.78,.057,.091))
    if m.lod<2:
        m.bar((-1.055,.525,1.116),(1.823,.463,1.754),.036,OAK,8)
    if not m.lod:
        for j in range(5):
            m.cord([(.078+.254*cos(i*tau/24),-.658-.026*j+.022*sin(i*tau/12),
                     .866+.292*sin(i*tau/24)+.013*j) for i in range(25)],.017,6)
        for j in range(3):
            m.cord([(.087+j*.032,-.79,1.142),(.092+j*.032,-.716,1.243),(.098+j*.032,-.46,1.139),
                    (.104+j*.032,-.513,1.029),(.08+j*.032,-.752,1.004)],.014,5)
        m.cord([(.299,-.733,.751),(.361,-.795,.694),(.365,-.881,.405),(.46,-.897,.373)],.016,6)


MODELS = [
    ('FleshFrame',butcher,(1.59,.763,2.17)), ('ShoeCase',shoes,(1.33,.463,1.855)),
    ('HornAnvil',anvil,(.86,.421,1.05)), ('CooperCask',cooper,(.973,.79,.769)),
    ('Shears',tailor,(1.713,.664,1.58)),
    ('OvenCart',oven,(1.63,1.34,1.39)), ('Peel',peel,(.41,.29,2.38)),
    ('NetBale',bundle,(1.28,.828,.909)), ('BarrelCart',porter,(1.94,1.58,1.67)),
    ('DyeStand',draper,(2.51,.91,2.51)), ('FishBoard',fish,(2.89,.83,2.31)),
    ('BreadBoard',loaves,(2.174,.81,1.167)), ('Kram',mercer,(2.332,.912,2.51)),
]


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name='Handwerk'
    for i,(name,model,bounds) in enumerate(MODELS):
        def draw(m):
            if m.lod<0:
                m.box((0,0,bounds[2]/2-.045),bounds)
                if name=='OvenCart':
                    for d in BOTH:
                        m.box((1.158,.339*d,.49),(.719,.083,.089),ry(-.043))
                if name=='BarrelCart':
                    for d in BOTH:
                        m.box((1.45,.482*d,.702),(1.016,.107,.194),ry(-.261))
                return
            m.weather=weather
            model(m)
            make=m.create
            def smooth(key):
                mesh=make(key)
                if name in ("Shears","DyeStand"):
                    shade_wool(mesh)
                for f in mesh.polygons:
                    mat=mesh.materials[f.material_index].name
                    if mat in (HORN,CLAY) or (mat==CLOTH and name in ('NetBale','Kram','DyeStand','Shears')):
                        f.use_smooth=True
                return mesh
            m.create=smooth
        asset(name,((i%4)*4,(i//4)*3.5,0),draw,(15000,3000,450))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)


if __name__=='__main__':
    build()
