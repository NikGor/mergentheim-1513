"""Оболочка и отдельный стенд камеры. Правила отбора относятся только к версии III."""
from collections import defaultdict

import bpy
import numpy as np

from source import Batch, IDS, combine, read, simplify, unit

# На торцы консолей и ставни оставляем больше, чем на невидимый хвост балки.
# В расчёт дома не входят переносные предметы, подстилающий грунт и соседи.
BUDGET = {
    #                 15k    45k    3k
    'front':         (2270,  6600,  555),
    'back':          (1170,  3880,  450),
    'flank':         (1280,  3700,  355),
    'plates':        ( 320,   320,   35),
    'ties':          ( 450,  1270,  110),
    'joists':        ( 635,  1570,  120),
    'openings':      ( 986,  2950,  210),
    'shutters':      (1280,  4550,  190),
    'doors':         (1050,  2600,  155),
    'hardware':      ( 185,  1920,    0),
    'pins':          ( 320,  1150,    0),
    'metal':         ( 268,  1330,    0),
    'staple':        (   0,   150,    0),
    'lime':          (1310,  3400,  500),
    'eaves':         ( 615,  1550,  110),
    'tiles':         (1640,  5790,    0),
    'ridge':         ( 485,  1670,  110),
    'depth':         ( 350,  1040,    0),
}
STAGE = {'display': 19000, 'goods': 23000, 'lane': 35000, 'water': 180, 'pebbles': 13000,
         'leaves': 5400, 'row': 16000, 'trees': 12000}


def collect():
    """Видимые узлы исходной позы. Скрытый плетень и внутренние соединения не нужны."""
    groups = defaultdict(list)
    for ob in sorted(bpy.context.scene.objects, key=lambda x:x.name):
        if ob.type != 'MESH' or ob.hide_render:
            continue
        c = ob.users_collection[0].name.removeprefix('COL_')
        name = ob.name.removeprefix('SM_')
        if c == '01_Frame':
            key = ('pins' if name.endswith('_Pins') else 'flank' if name.endswith('_Posts')
                   else 'back' if name.startswith(('South','Yard')) else 'front')
        elif c == '01_Bearings' and name in ('Long_plates','End_plates'):
            key = 'plates'
        elif c=='01_Floor' or name=='Jetty':
            key = 'joists'
        elif c == '01_Ties' and name!='First_tie':
            key = 'ties'
        elif c == '02_Openings':
            key = 'openings'
        elif c=='02_Fittings' and name=='North_Light_0_R_eyes':
            key = 'staple'
        elif c == '02_Fittings' and not name.endswith(('keeps','dropbar','eyes')):
            key = 'metal'
        elif c == '03_Shutters':
            key = 'doors' if name.startswith(('West_Gate','Entrance','Yard_door')) else 'shutters'
        elif c == '04_Tiles':
            key = 'ridge' if name=='Bedded_crown' else 'tiles'
        elif c in ('04_Rafters','04_Laths'):
            key = 'eaves'
        elif c == '05_Infill':
            key = 'lime'
        elif c == '06_Cooper':
            if name in ('Room_linen','Shutter_room','Drying_stock'):
                key = 'depth'
            elif name in ('Outside_bench','Stacks','Work_linen','Kindling_basket','Yard_stock','Shavings'):
                key = 'display'
            elif name.startswith('Display_') or name in ('Workroom','Last_order'):
                key = 'goods'
            else:
                continue
        elif c == '08_Lane':
            key = {'Rutted_lane':'lane','Rainwater':'water','Eaves_herbs':'leaves'}.get(name,'pebbles')
        elif c == '09_Set':
            key = 'trees' if name.startswith('Fruit_tree') else 'row'
        else:
            continue
        part = read(ob)
        # На плане у западной стены всего 46 см. Переставляем ОБЕ боковые рамы
        # вместе с простенками и створками. Улица и двор читаются по-прежнему.
        swap = name in ('West_Posts','East_Posts','East_Clay','West_Clay','Gate_bolts') or name.startswith('West_Gate_')
        if swap:
            part.points[:,0] *= -1
            part.info[:,[3,6]] *= -1
            part.faces = part.faces[:,::-1]
        centre = part.info[:,6:9]
        x,y,z = centre.T
        kind = part.info[:,0]
        if key=='staple':
            # У Joint кольцо на открытой ставне висит на серьге. При общей
            # редукции средняя скоба и осевое колечко исчезали первыми.
            part = part.select((z>4.54)&(z<4.66))
            if not len(part.faces):
                raise ValueError('Крепление кольца не найдено')
        if name in ('Entrance_Jambs','Yard_door_Jambs'):
            # Верх и низ камня оставляют следы хождения. Понижаем обе ступени
            # у плитки с учётом земли серого участка у входа (−10…−12 мм).
            for a,b,delta in [(-.60,-.20,.010),(-.20,.05,.004)]:
                t = y if name.startswith('Entrance') else 12.95-y
                mask = (kind==IDS['Rubble'])&(t>a)&(t<b)&(abs(x-1.62)<.32)
                part.points[np.unique(part.faces[mask]),2] -= delta
                part.info[mask,8] -= delta
        if key in ('display','goods','depth'):
            stock = kind==IDS['Board']
            if name=='Stacks':
                lengths = stock & (x>2.65) & (y<0) & (abs(part.info[:,5])>.68)
                ids = np.unique(x[lengths])
                for i,axis in enumerate(ids):
                    selected = lengths & (x==axis)
                    kind[selected] = IDS[('Oak_Fresh','Board','Oak_Old','Oak_Fresh')[i%4]]
                    part.info[selected,1] = (1.34,2.14,.91,.84)[i%4]
            # Светлые гнутые обручи и красноватая клёпка.
            fresh = stock & ((abs(x)<.31) | ((x<-.29)&(part.info[:,1]>1.18)&(part.info[:,2]>.37)))
            kind[fresh] = IDS['Oak_Fresh']
        if key=='doors':
            # Светлая вторая доска правой створки, уже отмеченная в v3 значением Tint.
            new = (kind==IDS['Board']) & (abs(part.info[:,5])>.96) & (z>1.0)
            kind[new] = IDS['Oak_Fresh']
            if name.startswith('Entrance'):
                hardware = kind==IDS['Iron']
                groups['hardware'].append(part.select(hardware))
                part = part.select(~hardware)
        if key == 'tiles':
            # Центры тел из третьей пробы. На краях оставляем и смещение ряда, и сколы.
            pick = (y<-.301) | (abs(x)>3.94) | (y>13.106)
            # Убираем невидимые зацепы на тыльной стороне плитки.
            size = np.linalg.norm(part.points[part.faces]-centre[:,None,:],axis=2).max(1)
            part = part.select(pick & (size>.041))
        elif key == 'water':
            # В исходнике вода — пять тонких параллелепипедов. Движку нужны только зеркала.
            part = part.select(part.points[part.faces][:,:,2].min(1)>-.040)
        elif key == 'lane':
            # Дальний край в 320 м даёт предельно острые треугольники у перехода сетки.
            # Отдельная дальняя земля проходит ниже неровного участка.
            part = part.select(abs(part.points[part.faces][:,:,:2]).max((1,2))<36)
        elif key == 'joists' and name=='Long_joists':
            # Прикрытые настилом середины убираем. Остаются торцы, щёки, крайние балки,
            # забирка и фаски от первой балки над воротами до задней стены.
            points = part.points[part.faces]
            yy = points[:,:,1]
            edges = (yy.min(1)<.167)|(yy.max(1)>12.78)
            part = part.select(edges | (abs(points[:,:,0]).min(1)>3.54))
        elif key == 'eaves':
            mid = part.points[part.faces].mean(1)
            part = part.select((abs(mid[:,0])>3.64) | (mid[:,1]<.04) | (mid[:,1]>12.85))
        elif key == 'ties' and name=='Transverse_ties':
            mid = part.points[part.faces].mean(1)
            part = part.select(abs(mid[:,0])>3.48)
        elif key == 'goods' and name=='Workroom':
            part = part.select((y<2.32)&(x<-.12)&(z>.18)&(z<2.64))
        elif key == 'lime':
            # Только внешняя оболочка с лепной кромкой. Тёмное дно проёмов добавлено отдельно.
            v = part.points[part.faces]
            n = np.cross(v[:,1]-v[:,0], v[:,2]-v[:,0])
            axis = 0 if name.startswith(('West','East')) else 1
            sign = 1 if name.startswith(('West','South')) else -1
            part = part.select(n[:,axis]*(-sign if swap else sign)>1.e-10)
        if len(part.faces):
            groups[key].append(part)
    assert set(groups)==set(BUDGET)|set(STAGE), sorted(set(BUDGET)-set(groups))
    return {k:combine(v) for k,v in groups.items()}


class Shapes:
    """Самостоятельные плоскости тени и внешние контуры, размеры из v3/wood и tiling."""
    def __init__(self):
        self.items = []

    def face(self, mat, points, grain=(1,0,0)):
        faces = [[0,j,j+1] for j in range(1,len(points)-1)]
        data = np.tile([IDS[mat],1,0,*grain,0,0,0,0],(len(faces),1))
        self.items.append(Batch(np.array(points,dtype=float),np.array(faces),data))

    def front(self, mat, y, x1,x2,z1,z2):
        pts = [(x1,y,z1),(x2,y,z1),(x2,y,z2),(x1,y,z2)]
        self.face(mat, pts[::-1] if y>6 else pts)

    def box(self, mat, x0,x1,y0,y1,z0,z1):
        a,b,c,d,e,f,g,h = [(x,y,z) for z in (z0,z1) for x,y in
                            ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        for ring in [(d,c,b,a),(e,f,g,h),(a,b,f,e),(b,c,g,f),(c,d,h,g),(d,a,e,h)]:
            self.face(mat,ring)

    def roof(self, far):
        # Параллельная основа под лицом рядов. На посадке плитки сверху 38 мм рейка,
        # до 34 мм приподнятый носок и 15,8 мм тело. Задняя полувальма самостоятельна.
        z,tip,edge,rear = 12.394,11.46,4.083,13.201
        hip = (rear-tip)*1.53/1.735
        for sign in (-1,1):
            def slope(x,y):
                return (x*sign,y,z-1.735*x)
            ring = [slope(0,-.427),slope(edge,-.427),slope(edge,rear),slope(hip,rear),slope(0,tip)]
            ring = ring[::sign]
            self.face('Tile', ring, (0,1,0))
            if not far:
                bottom = [(x,y,t-.115) for x,y,t in ring]
                self.face('Oak_Old',bottom[::-1])
                for i in range(len(ring)):
                    j = (i+1)%len(ring)
                    self.face('Oak_Old',[bottom[i],bottom[j],ring[j],ring[i]])
        self.face('Tile',[(0,tip,z),(hip,rear,z-1.53*(rear-tip)),(-hip,rear,z-1.53*(rear-tip))])

    def shell(self, level):
        far = level>=2
        # Заглублённый короб за обрамлением. Открытое окно имеет откос и место для ткани.
        self.box('Rubble' if not far else 'Oak_Old',-3.73,3.73,.19,12.76,-1.56,.36)
        if not level:
            # Каменное основание под простенками. Разрыв у порога и ворот.
            for a,b in [(-3.74,.81),(2.43,3.74)]:
                self.front('Rubble',.073,a,b,-.16,.41)
                self.front('Rubble',12.87,a,b,-.16,.41)
        self.roof(far)
        skin = 'Lime' if level else 'Dark'
        inset = .165 if level else 1.15
        if not level:
            self.box('Dark',-3.58,3.58,2.38,12.36,.18,5.6)
            self.front('Dark',.38,-3.64,-3.023,.30,2.6)
            self.front('Dark',.38,-.771,3.64,.30,2.6)
            self.box('Dark',-3.54,3.54,.174,12.766,2.77,2.97)
            self.box('Dark',-3.62,3.62,-.23,12.94,5.49,5.66)
            self.box('Dark',-3.5,3.5,-.05,1.5,3.014,3.047)
        self.front(skin,inset,-3.64,3.64,2.52 if not level else .32,5.68)
        self.front(skin,12.95-inset,-3.64,3.64,.32,5.68)
        for s in (-1,1):
            x=s*(3.74 if far else 3.65)
            self.face(skin,[(x,0,.32),(x,12.95,.32),(x,12.95,5.7),(x,0,5.7)][::s])
        y = -.18 if level else 1.18
        self.face(skin,[(-3.78,y,5.65),(3.78,y,5.65),(0,y,12.32)])
        y = 12.87 if level else 12.34
        self.face(skin,[(-3.78,y,5.65),(-1.36,y,9.94),(1.36,y,9.94),(3.78,y,5.65)])
        if far:
            self.marks(far)
        elif level:
            # Тёмные откосы вместо белых закрытых полей в проёмах среднего плана.
            for f in (True,False):
                y = .119 if f else 12.843
                for a,b,lo,hi in [(-2.70,-.92,4.12,5.09),(1.10,2.61,4.12,5.09),
                                  (-2.96,-.84,1.12,2.32),(.86,2.38,.165,2.34)]:
                    self.front('Oak_Old',y,a,b,lo,hi)
                for x in (-1.24,1.24):
                    self.front('Oak_Old',-.211 if f else y,x-.45,x+.45,6.8,7.97)
            self.front('Oak_Old',-.215,-.48,.48,9.43,10.36)
        else:
            # Тонкие задники только у кромок заполнения. Окно остаётся сквозным до ставни.
            for f in (True,False):
                y=.137 if f else 12.754
                for a,b,lo,hi in [(-3.64,-3.04,.5,2.6),(-.74,.65,.5,2.6),(2.58,3.65,.5,2.6),
                                    (-3.64,3.64,3.09,4.07),(-.90,1.06,4.04,5.35),(-3.64,3.64,5.12,5.36),
                                    (-3.64,-2.69,4.05,5.15),(2.72,3.64,4.05,5.15)]:
                    self.front('Lime',y,a,b,lo,hi)
            for s in (-1,1):
                x=s*3.592
                self.face('Lime',[(x,.13,.43),(x,12.82,.43),(x,12.82,5.38),(x,.13,5.38)][::s])
        return combine(self.items)

    def marks(self, far):
        oak='Oak_Old'
        for f in (True,False):
            y=.082 if f else 12.89
            loft=-.216 if f else 12.91
            for x in (-1.84,1.84):
                self.front(oak,y,x-.76,x+.76,4.09,5.10)
                u=x*.68
                self.front(oak,loft,u-.45,u+.45,6.82,7.94)
            self.front(oak,y,.84,2.43,.15,2.34)
            self.front(oak,y,-2.97,-.81,1.06,2.27)
            if f:
                self.front(oak,loft,-.48,.48,9.38,10.36)
            for x in (-3.68,.04,3.68):
                self.front(oak,y,x-.09,x+.09,.30,5.59)
            for z in (.37,2.59,2.98,3.97,5.4,5.64):
                self.front(oak,y,-3.74,3.74,z,z+.146)
            self.front(oak,loft,-.047,.118,5.58,12.12 if f else 9.91)
            self.front(oak,loft,-2.93,2.93,6.61,6.76)
            for side in (-1,1):
                for a,b,h,t in [(.04,1.14,3.96,5.35),(.04,.77,4.04,3.15),
                                 (.04,1.13,6.66,5.71),(3.65,2.86,3.94,5.4),(3.64,2.95,1.63,.47)]:
                    strip = [(side*a,y-.02 if f else y+.03,h),(side*(a+.11),y-.02 if f else y+.03,h),
                             (side*(b+.11),y-.02 if f else y+.03,t),(side*b,y-.02 if f else y+.03,t)]
                    self.face(oak,strip[::(1 if (t>h)==(f==(side==1)) else -1)])
        for s in (-1,1):
            x=s*3.755
            for a,b in [(0,.18),(2.57,2.73),(4.68,4.88),(6.37,6.5),(8.2,8.4),(10.4,10.58),(12.77,12.94)]:
                self.face(oak,[(x,a,.3),(x,b,.3),(x,b,5.56),(x,a,5.56)][::s])
            for z in (.35,1.46,2.66,2.977,4,5.37):
                self.face(oak,[(x,0,z),(x,12.94,z),(x,12.94,z+.159),(x,0,z+.159)][::s])


def pin_ends(item,index):
    ends = []
    for part in np.unique(item.info[:,6:9],axis=0):
        x,y,z = part
        example = item.info[(item.info[:,6:9]==part).all(1)][0].copy()
        sign = -1 if y<6 else 1
        face_y = -.047 if y<6 else 12.997
        n = 7 if index==0 else 10
        a = np.arange(n)*np.pi*2/n+example[2]
        circle = np.column_stack((np.cos(a),np.zeros(n),-sign*np.sin(a)))
        point = np.array([x,face_y,z])+circle*.012
        faces = [[0,j,j+1] for j in range(1,n-1)]
        if (index or abs(x)<.25) and sign<0:
            point = np.vstack([point,np.array([x,face_y+.011,z])+circle*.012])
            for i in range(n):
                j=(i+1)%n
                faces.extend([[i,i+n,j+n],[j+n,j,i]])
        example[0] = IDS['Oak_Fresh']
        example[1] += .93
        example[3:6] = [0,1,0]
        example[9] = 1
        ends.append(Batch(point,np.array(faces),np.tile(example,(len(faces),1))))
    return combine(ends)


def visible(item, name, index):
    """Оставить поверхность со стороны улицы, включая торцы на углах."""
    pos = item.points[item.faces]
    normal = unit(np.cross(pos[:,1]-pos[:,0], pos[:,2]-pos[:,0]))
    x,y,z = pos.mean(1).T
    nx,ny,nz = normal.T
    facing = np.where((y<.56)|(y>12.43),np.where(y<6,-ny,ny),nx*np.sign(x))
    metal = item.info[:,0]==IDS['Iron']
    extent = np.linalg.norm(pos-item.info[:,None,6:9],axis=2).max(1)
    if index==2:
        mask = (facing>.68) & (~metal) & (extent>.085)
        if name=='eaves':
            mask = (nz<-.56) & (extent>.36)
        if name=='ridge':
            mask = (nz>.12) & (extent>.07)
    elif name=='hardware' and index==0:
        mask = (extent>.025)&(facing>-.1)
    elif name=='pins':
        # Сечение исходного нагеля. Центр совпадает с осью сверления, торец
        # выводим за аппроксимированную поверхность на 5 мм. Профиль без хвостов.
        return pin_ends(item,index)
    elif name=='metal':
        mask = ~metal | ((extent>.044) & (y<.25) & (z<2.58))
    elif name in ('shutters','doors'):
        # Кольца и жиковины оставляем, мелкие гвозди только вблизи входа.
        mask = ~metal | (extent>.031) | ((index==1)&(y<.24)&(z<2.5))
    elif name in ('flank','back') and index==0:
        # В лёгком варианте не даём редукции замкнутых раскосов свести концы в клин.
        # Оставляем наружные щёки со свесом, самые мелкие гвозди исключаем.
        mask = (facing>.23) & (extent>.115)
    elif name in ('front','back','flank','ties'):
        mask = (facing>-.7) | (abs(x)>3.58) | (z>5.5) | (y<-.18)
    elif name=='joists':
        mask = (facing>-.7) | (abs(x)>3.58) | (y<-.18)
    elif name=='tiles' and index==0:
        mask = (nz>0) | (abs(nz)<.25)
    else:
        return item
    return item.select(mask)


def house(groups,index):
    level = max(0,index-1)
    batches = [Shapes().shell(level)]
    if level<2:
        for name,caps in BUDGET.items():
            cap = caps[index]
            if cap:
                item = visible(groups[name],name,index)
                if name!='pins':
                    item = simplify(item,cap)
                print(name,len(item.faces),end=' ')
                batches.append(item)
    out = combine(batches)
    if index==2:
        out.info[out.info[:,0]==IDS['Oak_Fresh'],0] = IDS['Board']
    print('BODY', index, len(out.faces), flush=True)
    return out


def context(groups):
    scene = {k:simplify(groups[k],cap) for k,cap in STAGE.items()}
    for label,keys in [('Lane',['lane','pebbles','leaves']), ('Water',['water']),
                       ('Cooper',['display','goods']),('Neighbours',['row','trees'])]:
        parts = [scene[k] for k in keys]
        if label=='Lane':
            horizon = Shapes()
            horizon.face('Earth',[(-320,-320,-.14),(320,-320,-.14),(320,320,-.14),(-320,320,-.14)])
            parts.extend(horizon.items)
        yield label,combine(parts)
