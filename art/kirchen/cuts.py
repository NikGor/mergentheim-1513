"""Поперечники из треугольников кадра 1 (read_mesh.py). Геометрия проёмов не дорисовывается."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
from draw import Page, INK, MARK, FAINT, PAPER, WOOD, CHOIR, STONE, MUTED
from layout import CUT_A, CUT_B

PAINT={'masonry':STONE,'cut':'#a48d70','foot':'#6a727c','oak':'#7a3a22','fir':'#cc7633',
       'rib':'#1f8580','vault':'#7dc5c1','cover':INK,'temporary':MARK,'tier':'#b2966b',
       'new':'#995669','garden':'#819286'}


def cut(o,value,axis=0):
    """Пересечение индексируем по рёбрам, чтобы не склеить соседние тела."""
    points=o['pts']
    if not min(p[axis] for p in points)<value<max(p[axis] for p in points):return []
    coords={}
    links={}
    for i,j,k in o['tri']:
        ids=[]
        for a,b in [(i,j),(j,k),(k,i)]:
            p,q=points[a],points[b]
            if (p[axis]<value)==(q[axis]<value): continue
            key=min(a,b),max(a,b)
            f=(value-p[axis])/(q[axis]-p[axis])
            coords[key]=tuple(p[d]+(q[d]-p[d])*f for d in range(3) if d!=axis)
            ids.append(key)
        if ids:
            a,b=ids
            links.setdefault(a,[]).append(b)
            links.setdefault(b,[]).append(a)
    results=[]
    while links:
        start=next(iter(links))
        loop=[coords[start]]
        cur=start
        while cur in links:
            a,b=links.pop(cur)
            cur=a if a in links else b
            if cur in links:loop.append(coords[cur])
        results.append(loop)
    return results


def draw(data,out,tag,x,height,scale,cx,lines,insets,notes):
    p=Page(1700,1480,'03  '+tag,f'{tag} — {tag}     '+('Три нефа' if tag=='А' else 'Свод хора'),
           f'U = {x:.2f} м    /    от хора к западу    /    слева юг'.replace('.',','))
    slices=[(o['role'],poly) for o in data.values() if int(o['group'][:2])<=16
            for poly in cut(o,x+.00001)]
    print(tag,len(slices),'loops; joints',len(insets))
    bottom=1280
    def pos(v,z):return cx+v*scale,bottom-z*scale
    left,right=112,1120
    for z in range(-2,height+1):
        a,b=pos(0,z)
        if z%2==0:
            p.line(left,b,right,b,FAINT if z else INK,.75 if z else 2,'4 4' if z else '')
            p.text(left-13,b+5,str(z),15,MUTED,'end')
    p.text(52,157,'H, м',16,INK)
    for v in range(-12,13,2):
        a,b=pos(v,0)
        if left<=a<=right:
            p.line(a,pos(0,height)[1],a,1375,FAINT,1,'4 6')
            p.text(a,1397,str(v),15,MUTED,'middle')
    p.text(1128,1397,'V, м',15,MUTED)
    for role,poly in slices:
        p.poly([pos(*a) for a in poly],INK,.66,fill=PAINT[role])
    for v,z,txt,side in lines:
        a,b=pos(v,z)
        end=right if side>0 else left+8
        xp=end if side>0 else end+2
        if tag=='А' and 8<z<9:
            a=pos(-7.3 if side<0 else 4.65,z)[0]
            p.poly([(a,b),(a+side*22,b+65),(end,b+65)],MARK,1.3,'5 4')
            p.text(xp,b+90,txt,16,INK,'end' if side>0 else 'start',True)
        else:
            p.line(a,b,end,b,MARK,1.3,'5 4')
            p.text(xp,b-8,txt,16,INK,'end' if side>0 else 'start',True)
    p.line(1162,159,1162,1387,FAINT)
    for i,(v,z,wide,title,detail) in enumerate(insets):
        a,b=pos(v,z)
        w=wide*scale
        p.rect(a-w/2,b-w*.31,w,w*.62,'none',MARK,2.4)
        p.rect(a+w/2,b-w*.31,29,25,MARK)
        p.text(a+w/2+14,b-w*.31+18,str(i+1),15,PAPER,'middle',True)
        y=177+i*393
        p.text(1200,y,f'0{i+1}   {title}',21,MARK,bold=True)
        p.text(1200,y+29,detail,16,MUTED)
        p.rect(1200,y+52,450,279,'#f1f0eb')
        p.rows.append(f'<defs><clipPath id="crop{i}"><rect x="1200" y="{y+52}" width="450" height="279"/></clipPath></defs><g clip-path="url(#crop{i})">')
        for role,poly in slices:
            if min(t[0] for t in poly)>v+wide/2 or max(t[0] for t in poly)<v-wide/2:continue
            if min(t[1] for t in poly)>z+wide*.31 or max(t[1] for t in poly)<z-wide*.31:continue
            p.poly([(1425+(j-v)*450/wide,y+191.5-(h-z)*450/wide) for j,h in poly],INK,1.28,fill=PAINT[role])
        p.rows.append('</g>')
        p.line(1200,y+344,1200+.5*450/wide,y+344,INK,3)
        p.text(1214+.5*450/wide,y+349,'0,5 м',14,INK)
    p.text(1200,982,'Чтение среза',23,CHOIR,bold=True)
    for i,t in enumerate(notes):p.text(1200,1019+i*27,t,17,INK)
    for i,(r,t) in enumerate([('masonry','Стена'),('cut','Тёсаный камень'),('fir','Хвойное дерево'),
                              ('cover','Скат'),('vault','Поле свода'),('rib','Ребро, замок')]):
        a,b=1200+223*(i%2),1267+(i//2)*38
        p.rect(a,b-14,21,16,PAINT[r])
        p.text(a+32,b,t,16,INK)
    p.end(out,'Пересечение тел на кадре 1   /   Пустота показывает действительный просвет. Масштаб сетки 2 м. Отметки от южного порога. Первое рассмотрение, без расчёта прочности.')


if __name__=='__main__':
    items=json.loads(Path(sys.argv[1]).read_text())
    folder=Path(sys.argv[2])
    draw(items,folder/'nave.svg','А',CUT_A,26,42.2,620,
        [(0,24.64,'+24,64   Верх ската',1),(-1.3,21.97,'+21,97   Ригель',-1),
         (4.97,15.9,'+15,90   Затяжка',1),(-5.2,13.27,'+13,27   Подоконник',-1),
         (-4.65,8.48,'+8,48   Подшивка',-1),(4.65,8.55,'Аркада',1),(-10,0,'±0,00',-1)],
        [(-4.83,16.18,2.18,'Пятка и мауэрлат','Нога опирается на конец затяжки.'),
         (9.74,9.,2.55,'Нижний скат','Уступ над стеной и полка на брусе.')],
        ['А проходит через пару № 14 с востока,','южный портал и северное окно.', 'До ближайшего столба вдоль корпуса','больше двух метров. Поэтому на срезе','арка висит над пустым пролётом.',
         'Распор пары воспринимает затяжка.', 'Боковые потолки условны по H18.'])
    draw(items,folder/'choir.svg','Б',CUT_B,22,50,620,
        [(0,20.3,'+20,30   Верх ската',1),(-4.8,13.35,'+13,35   Опора',-1),
         (0,12.66,'+12,66   У замка',1),(-4.93,9.20,'+9,20   Пята окна',-1),
         (4.93,3.55,'+3,55   Низ окна',1),(-5.2,0,'±0,00',-1)],
        [(0,12.95,2.15,'Замок и чердак','Проверить просвет над плечом замка.'),
         (-4.97,10.64,2.60,'Переплёт','Проверить место кольца под аркой.')],
        ['Б проходит через вторую пару окон', 'и замок второго свода. Нервюры идут','к углам ячейки вне секущей плоскости.',
         'Затяжки лежат на соседних осях.', 'Пустота в чердаке между ними реальна.',
         'Высота рёбер и контур заполнения C.'])
