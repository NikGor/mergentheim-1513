"""Сечения по рёбрам замкнутых деталей, с теми же осями и именами, что в Blender."""
from pathlib import Path
import sys
import cairo
import numpy as np
from math import atan2, cos, sin, pi
from frame import House, SHIFTS, LABELS, SIGNS

HERE=Path(__file__).parent
VIEW=HERE/'views'
sys.path.insert(0,str(HERE.parent/'geraete'))
from paper import Sheet,INK,MUTED,RED,TEAL,HAIR,PALE,GOLD,PAPER
COL={'cut':'B3B7AE','stone':'D5D4C9','shaft':'9FA8AA','post':'D4A074','beam':'7BB2AE',
     'joist':'DBB082','log':'AA7249','iron':'49565A','rafter':'C58D56','brace':'579091','oak':'D9B784'}
NAMES={'Smithy':'Кузница Конрада','Wright':'Колёсник','Fleshbank':'Мясная скамья'}


class Board(Sheet):
    def __init__(self,h,k,subtitle):
        super().__init__('I',NAMES[h.key],subtitle,2440,1590)
        self.rect(1520,20,886,61,PAPER)
        self.text(2380,57,'РЕМЁСЛА   /   '+k+'    ·    '+h.data['id'],23,TEAL,'right',True)
        self.text(60,1540,'РАБОЧАЯ РЕКОНСТРУКЦИЯ    C / F     ·     РАЗМЕРЫ В МЕТРАХ',22,MUTED,bold=True)

    def save_view(self,key,label):
        self.line([(60,1490),(2380,1490)],HAIR,2)
        self.text(2380,1540,label,22,TEAL,'right')
        self.sheet.write_to_png(str(VIEW/(key+'.png')))


def shade(rgb,f):
    return ''.join(f'{max(0,min(255,round(int(rgb[i:i+2],16)*f))):02X}' for i in (0,2,4))


def ortho(s,h,origin,k,mode,spread=False):
    if mode=='front':mat=np.array([[1.,0,0],[0.,0,-1],[0.,-1.,0]])
    elif mode=='plan':mat=np.array([[1.,0.,0],[0.,-1.,0],[0,0,1.]])
    else:
        z=np.array([.419,-.811,.394])
        x=np.cross([0,0,1],z)
        x/=np.linalg.norm(x)
        mat=np.array([x,np.cross(x,z),z])
    parts=[]
    for p in h.members.values():
        points,faces=p.mesh
        if mode=='plan' and p.step not in (0,1,2,7,8):continue
        vs=np.asarray(points)
        if mode=='plan' and vs[:,2].min()>1.24:continue
        if spread:
            vs=vs+np.array(SHIFTS[p.step])
            if p.step in (0,1):vs[:,2]=np.maximum(vs[:,2],-.29)
        else:vs[:,2]=np.maximum(vs[:,2],0.)
        screen=vs@mat.T
        c=screen.mean(0)
        weight=c[2]
        if mode=='front':
            weight=-vs[:,1].min()+.01*c[2]
        for face in faces:
            pts=screen[list(face)]
            normal=np.cross(pts[1]-pts[0],pts[2]-pts[0])
            r=np.linalg.norm(normal)
            if r<1e-8 or abs(normal[2]/r)<.01:continue
            if normal[2]<0:normal=-normal
            light=.81+.18*normal[2]/r-.20*normal[1]/r-.06*normal[0]/r
            paint=shade(COL[p.role],light)
            parts.append((weight+.001*pts[:,2].mean(),(pts[:,:2]*k+origin).tolist(),paint))
    for _,xy,col in sorted(parts,key=lambda a:a[0]):
        s.line(xy,INK,.94,col)


def cut(p,axis,val):
    points,faces=p.mesh
    vs=np.array(points)
    pts=[]
    for face in faces:
        for i,j in zip(face,face[1:]+face[:1]):
            a,b=vs[i],vs[j]
            if a[axis]<val<b[axis] or a[axis]>val>b[axis]:
                pt=np.delete(a+(b-a)*((val-a[axis])/(b[axis]-a[axis])),axis)
                pts.append(tuple(np.round(pt,6)))
    if not pts:return []
    q=np.array(sorted(set(pts)))
    center=q.mean(axis=0)
    return sorted(q,key=lambda pt:atan2(*(pt-center)[::-1]))


def section(s,h,origin,k,axis,val):
    x,y=origin
    limits=(-h.w-.35,h.w+.35) if axis else (-1.87,h.d+.35)
    def xy(t,z):return (x+t*k,y-z*k)
    for z,label in ((0,'±0,00'),(3.32,'+3,32'),(6.10,'+6,10'),(h.ridge,f'+{h.ridge:.2f}')):
        start=xy(limits[0],z)
        end=xy(limits[1],z)
        s.line([start,end],HAIR,1.3,dash=(7,5))
        s.text(end[0]+5,end[1]+6,label,18,MUTED)
    for p in h.members.values():
        poly=cut(p,axis,val)
        if len(poly)>2:
            s.line([xy(*pt) for pt in poly],INK,1.25,COL[p.role])
    t=0 if not axis else -h.w
    u=h.d if not axis else h.w
    s.dim(x+t*k,x+u*k,y+1.79*k,fmt(u-t))


def fmt(n):
    return f'{n:.2f}'.replace('.',',')


def drawing(h):
    s=Board(h,'01','План и сечения остова')
    s.rule(60,237,615,'I    Порог и двор')
    s.rule(782,237,504,'II    А–А   ·   поперёк')
    s.rule(1394,237,958,'III    Б–Б   ·   вдоль')
    k=63
    x,y=373,1124
    ortho(s,h,(x,y),k,'plan')
    a=h.pairs[1] if h.smith else .10
    b=-2.335 if h.smith else (1.12 if h.meat else 1.85)
    def mark(l,r,t):
        s.line([l,r],RED,2,dash=(11,6))
        for m,n in (l,r):s.text(m,n-6,t,24,RED,'mid',True)
    mark((x-(h.w+.52)*k,y-a*k),(x+(h.w+.52)*k,y-a*k),'А')
    mark((x+b*k,y+1.95*k),(x+b*k,y-(h.d+.48)*k),'Б')
    left,right=h.stair_x
    below,above=h.stair_y
    s.rect(x+left*k,y-above*k,(right-left)*k,(above-below)*k,PALE,TEAL,1.5)
    for t in range(1,14):
        yy=y-(below+(above-below)*t/14)*k
        s.line([(x+left*k,yy),(x+right*k,yy)],TEAL,1.15)
    s.text(378,1432,'Голубым — место лестницы наверху',18,TEAL,'mid')
    if h.gate:
        for side in (-1,1):
            u=x+(np.mean(h.gate)+side*1.03)*k
            s.line([(u,y+1.38*k),(u,y-h.d*k-13)],TEAL,2.1,dash=(6,5))
        s.text(x+np.mean(h.gate)*k,y+60,'2,80',21,TEAL,'mid',True)
    s.dim(x-h.w*k,x+h.w*k,1308,fmt(2*h.w))
    s.text(378,1383,'↑    ОТ УЛИЦЫ КО ДВОРУ',21,MUTED,'mid',True)
    section(s,h,(1007,1037),62,1,a+.00021)
    section(s,h,(1519,1037),59,0,b+.00021)
    s.rule(774,1240,1580,'IV    Опоры и свободное место')
    lines={'Smithy':['Арка 2,80. От пят до замка 0,34. Пояс воза при прямом ходе 2,06.',
                      'Б–Б проходит через устье и отдельно стоящую колоду, А–А через первую полную пару.',
                      'Между ближними балками перекрытия оставлен зазор под каменную трубу.'],
           'Wright':['Проезд смещён влево к дворовой полосе. Ворота 2,80. Под балкой 2,48.',
                     'Справа оставлены место мастера и опора под сборку колеса. Выход со двора сбоку.',
                     'Верх щипца срезан. Накосные стропила передают вес в крайние пары.'],
           'Fleshbank':['Скамья под отдельным навесом справа от порога. Над столом место перекладины.',
                        'Наклон покрытия от стены. Жёлоб ведут в обход пути от двери к площади.',
                        'Сруб кровли и проход не зависят от съёмных козел.']}[h.key]
    for j,line in enumerate(lines):s.text(782,1301+j*54,line,24,INK)
    s.save_view(h.key.lower()+'-plan','Красным отмечены плоскости разреза.  Грунт на нуле условный.')


def exploded(h):
    s=Board(h,'02','Разборка и опирание')
    s.rule(60,237,892,'I    Подъём по ярусам')
    s.rule(1053,237,493,'II    Фасад без заполнения')
    s.rule(1607,237,750,'III    Порядок работ')
    ortho(s,h,(480,1395),46,'iso',True)
    ortho(s,h,(1293,1085),61,'front')
    s.text(1290,1153,'Свет в проезде 2,80 м' if h.gate else 'Стол под навесом',23,TEAL,'mid',True)
    s.text(1290,1221,'Путь веса',24,INK,'mid',True)
    for i,line in enumerate(('Кровля → стропила → затяжки','Рамы → балки → камень','Грунт ниже порога на цоколе')):
        s.text(1290,1263+i*37,line,20,MUTED,'mid')
    notes=['Осадить кладку на плотное основание.','Подвести стены под обвязку.',
           'Оставить открытым канал к устью.','Поднять балки до установки верха.',
           'Выправить рамы на временных связях.','Запереть распор поперечными балками.',
           'Поднять пары, связать их ригелями.','Собрать у стены, задать выпуск воды.',
           'Поставить колоду под наковальню.' if h.smith else 'Поставить козлы и закрепить перекладину.']
    j=0
    for i,label in enumerate(LABELS):
        count=sum(p.step==i for p in h.members.values())
        if not count:continue
        y=321+j*127
        j+=1
        s.text(1610,y,f'{j:02}',25,RED,bold=True)
        s.text(1678,y,label,32,INK,bold=True,serif=True)
        s.text(2351,y,str(count),26,TEAL,'right',True)
        s.text(1679,y+42,notes[i],22,MUTED)
    s.text(1610,1456,f'Всего деталей в разборке    {len(h.members)}',23,TEAL,bold=True)
    s.save_view(h.key.lower()+'-assembly','Blender   ·   100 → 1     /     Прямое перемещение групп служит пояснением.')


if __name__=='__main__':
    VIEW.mkdir(exist_ok=True,parents=True)
    for k in sys.argv[1:] or SIGNS:
        h=House(k)
        drawing(h)
        exploded(h)
