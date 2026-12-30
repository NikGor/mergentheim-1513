"""Лист стыков. Профиль Land, точные срезы по осям и конфликт выпуска с мостом."""
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode=True
CITY = Path(__file__).resolve().parents[2]/'stadtmodell'
sys.path.insert(0,str(CITY))
from plan import read_plan
from land import Land

INK, QUIET, RULE = '#1f3a37','#56645c','#c7c7b9'
CUT, WATER, SOIL, WOOD = '#9b4726','#2c6882','#e1d6b9','#995e39'
GATE = np.array([45.,-231.5])
MOUTH = np.array([47.,-238.])  # Прежний выпуск, только для разбора ошибки.
BRIDGE = np.array([47.23,-238.83])
END = np.array([54.45285,-252.35033])
DROP = np.array([47.9,-245.2])
# Согласованный обход у западного края моста по профилю strassen.
RESERVE = [(44.056,-239.573),(46.171,-243.534)]


def unit(axis):
    return axis/np.linalg.norm(axis)


def intersects(source,points,origin,along):
    hits=[]
    for e in source:
        for poly,closed in e['subs']:
            p=np.array(poly)-origin
            a=p@along
            depth=p@(along[::-1]*[1,-1])
            for i in range(0 if closed else 1,len(a)):
                if (a[i]<0)!=(a[i-1]<0):
                    z=depth[i]+(depth[i-1]-depth[i])*a[i]/(a[i]-a[i-1])
                    if points[0]<=z<=points[-1]:
                        hits.append(z)
    return sorted(hits)


def profile():
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    line=np.array(next(o for o in plan['L60'] if o['id']=='stadtmauer')['subs'][0][0])
    a,b=line[12:14]
    center,along=(a+b)*.5,unit(b-a)
    assert np.linalg.norm(center-[32.5,-233.75])<.001, 'Линия L60 изменилась, проверить привязку'
    across=along[::-1]*[1,-1]
    d=np.linspace(-27,25,521)
    positions=center+d[:,None]*across
    h=land.hoehe(positions)-land.boden([center])[0]
    ditch=d[land.art(positions)=='Graben']
    limits=intersects(plan['L50'],d,center,along)
    print('Сечение от оси L60, м',center,'ров',ditch[0],ditch[-1],round(min(h),4),
          'L50',np.round(limits,3))
    for label,q,invert in [('Oberes Tor',[-10,190.5],2.023926),('Hadertor',GATE,-1.579476),
                            ('прежнее устье',MOUTH,-1.590),('поворот',RESERVE[0],-2.060),
                            ('излив',RESERVE[1],-2.083),('ров',DROP,-4.08)]:
        surface=land.hoehe([q])[0]
        print(f'{label} h земли {surface:+.4f}, h низа {invert:+.3f}, Δ {1000*(surface-invert):.1f} мм')
    # Отвод под бермой, если условно продолжить уклон каменного выпуска.
    x=np.arange(0,12.001,.01)
    z=land.hoehe(center-x[:,None]*across)-land.boden([center])[0]
    channel=-.75-.020*x
    day=np.flatnonzero(z<channel)
    print(f'Местный выпуск, заглублён у обрыва на {z[107]-channel[107]:.3f} м, '
          f'выход на откос в {x[day[0]]:.2f} м от оси' if len(day) else 'Не выходит на склон')
    return list(zip(d,h)),limits


def water_section():
    """Режем обе косые кромки нового лотка плоскостью наружного портала."""
    stations=np.array([(43.,-225.),GATE,*RESERVE])
    levels=np.array([-1.569275055,-1.579476157,-2.060,-2.083])
    vectors=np.diff(stations,axis=0)
    slopes=-np.diff(levels)/np.linalg.norm(vectors,axis=1)
    print('Новые уклоны выхода, %',np.round(100*slopes,5))
    a,b,c=map(unit,vectors)
    def cut(u,v):
        return (u+v)[::-1]*[-1,1]/(1+u@v)
    angle=math.radians(16.949210)
    right=np.array([math.cos(angle),math.sin(angle)])
    normal=right[::-1]*[1,-1]
    for depth in (9.0135517/2-.76,9.0135517/2):
        points=[]
        for side in (-.48,0,.48):
            segment=stations[1:3]+side*np.array([cut(a,b),cut(b,c)])-GATE
            u,v=segment@normal
            t=(depth-u)/(v-u)
            assert 0<t<1
            points.append(((segment[0]*(1-t)+segment[1]*t)@right,levels[1]*(1-t)+levels[2]*t))
        lo,mid,hi=points
        overlap=max(0,min(-1.55,hi[0])-lo[0])
        print(f'Наружный портал, Y от центра {depth:.4f}, X {lo[0]:.4f}..{hi[0]:.4f}, '
              f'дно по центру {mid[1]:.4f}, под западной пятой {1000*overlap:.1f} мм')
    print('От конца закрытой части до уреза рва',round(levels[-1]+4.08,3),'м')


def joints():
    # Из сохранённого макета. Исходная ротация Blender и полуширина поперёк прохода.
    # Ось Schloßthor идёт по местной X, Burggassentor по Y.
    lines={e['id']:np.array(e['subs'][0][0]) for e in read_plan()['L60']}
    for gate,angle,w,d in [('schlosstor',-2.883137226,3.99049,4.53055),
                           ('burggassentor',-2.414194584,5.50252,4.496925)]:
        center=lines[gate].mean(axis=0)
        v=np.array([-math.cos(angle),math.sin(angle)])
        n=v[::-1]*[-1,1]
        if gate=='burggassentor':
            n,v=v,n
        print(gate,'направление среза',v.round(6))
        def meet(line,idx,side,half,flip=False):
            a,b=line[idx]
            t=unit(b-a)
            norm,cut,along,across=(v,n,d,w) if flip else (n,v,w,d)
            p=b+t*((side*along-(b-center)@norm)/(t@norm))
            reach=half/abs(t@norm)
            offset=(p-center)@cut
            margin=across-abs(offset)-reach
            print(p.round(5),f'остаток до угла {margin:.3f} м, до проёма',
                  f'{abs(offset)-reach-1.55:.3f}' if flip else 'боковая грань')
        if gate=='schlosstor':
            meet(lines['stadtmauer'],[1,0],-1,.8)
            print('южная щека',(center+w*n).round(5))
        else:
            meet(lines['stadtmauer'],[-2,-1],-1,.8)
            meet(lines['schlossmauer-stadt'],[-2,-1],-1,.6,True)
            # В раннем плане линия шла до оси проезда. В новом её разрезали
            # у восточного выхода замка. Сохраняем старый торец для сравнения.
            print('Прежняя линия к передней плоскости ворот')
            meet(np.array([[248.,58.5],[230.,61.5]]),[0,1],1,.6,True)
            print('Согласованный подход к боковой щеке')
            east=lines.get('schlossmauer-ost-sued',np.array([[248.,58.5],center+n*w+v*2.4]))
            meet(east,[-2,-1],1,.6)
    u=unit(END-BRIDGE)
    t=u[::-1]*[1,-1]
    print('Прежний выпуск до порога по прямой',round(math.dist(MOUTH,BRIDGE),3),
          'по осям моста',np.round([(MOUTH-BRIDGE)@u,(MOUTH-BRIDGE)@t],3))
    print('Прежнее падение до рва',round(-1.59+4.08,3),'м. Доступно под съездом',
          round(-1.52+1.59,3),'м. Недостача',round(.26-(-1.52+1.59),3),'м')
    print('На прямой при 3,10 м в свету запас воза на борт',round((3.10-2.06)*.50,3),'м')
    water_section()


def sheet(out):
    samples,house=profile()
    j=[]
    add=j.append
    add('<svg xmlns="http://www.w3.org/2000/svg" width="1540" height="1140" viewBox="0 0 1540 1140">')
    add('<title>Стена у Hadertor. Сечение с городом, вход с хода и сток</title>')
    add('<rect width="1540" height="1140" fill="#faf8ef"/><g font-family="DejaVu Sans,sans-serif">')
    def word(x,y,s,fs=17,color=INK,anchor='start',font=''):
        add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{fs}" text-anchor="{anchor}" fill="{color}" {font}>{s}</text>')
    def line(points,color=INK,width=1.5,fill='none',dash=''):
        v=' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
        tag='polygon' if fill!='none' else 'polyline'
        style=f'stroke-dasharray="{dash}"' if dash else ''
        add(f'<{tag} points="{v}" stroke="{color}" stroke-width="{width}" fill="{fill}" stroke-linejoin="round" {style}/>')
    def dot(x,y,c=INK,r=4):
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{c}"/>')
    def dimension(x,b,y,label):
        line([(x,y),(b,y)],QUIET,1)
        for k in (x,b):
            line([(k,y-6),(k,y+6)],QUIET,1)
        word((x+b)/2,y-9,label,15,QUIET,'middle')
    def block(fn,l,r,z,h,c):
        line([fn(l,z),fn(r,z),fn(r,h),fn(l,h)],INK,1,c)
    word(52,47,'MERGENTHEIM   /   ИЮЛЬ 1513     •     УЧЕБНЫЕ УЗЛЫ     /     C',15,CUT)
    word(52,97,'Между городом и рвом',44,INK,font='font-family="DejaVu Serif, serif"')
    word(1484,62,'Сечение по нормали к L60   ·   X 32,50   Z −233,75',19,INK,'end')
    word(1484,93,'По горизонтали и высоте одна мера. Слева поле, справа город.',16,QUIET,'end')
    line([(52,117),(1488,117)],RULE)
    X=lambda d: 802+27*d
    Y=lambda z: 389-27*z
    P=lambda d,z: (X(d),Y(z))
    for h in (0,4.72,8):
        line([P(-27,h),P(25,h)],RULE,1,dash='6 5')
        word(76,Y(h)-6,('+' if h else '')+str(h).replace('.',','),14,QUIET)
    line([P(*a) for a in samples]+[P(25,-3.74),P(-27,-3.74)],'none',0,SOIL)
    line([P(*a) for a in samples],INK,2)
    for l,r,lo,hi in [(-1.06,1.06,-1.68,-.92),(-.93,.93,-.92,-.42),(-.80,.80,-.42,4.5),
                      (-.8,-.36,4.5,5.76),(-.8,-.36,6.41,6.76)]:
        block(P,l,r,lo,hi,'#baa680')
    for k in range(18):
        line([P(-.80,.25*k),P(.8,.25*k)],'#84745a',.6)
    for l,r,lo,hi in [(-.68,1.39,4.5,4.66),(-.36,1.32,4.66,4.72),(1.09,1.25,4.72,6.76),
                      (-.69,1.27,6.76,6.92),(-.69,1.27,6.92,7.08)]:
        block(P,l,r,lo,hi,WOOD)
    line([P(-1.13,6.76),P(.22,7.94),P(1.57,6.76)],CUT,5)
    line([P(.75,3.65),P(1.28,4.53)],WOOD,4)
    line([P(1.34,4.62),P(4.32,.08)],WOOD,4)
    line([P(1.34,5.52),P(4.32,.98)],WOOD,2)
    for k in range(1,21):
        u=4.32-3.01*k/21
        line([P(u,4.72*k/21),P(u+.19,4.72*k/21)],INK,1.8)
    block(P,4.03,4.6,-.29,.1,'#baa680')
    for d in [5,8.6,13.2]:
        line([P(d,-.04),P(d,.21)],'#576942',2)
    # В плане задаётся лишь контур L50. Высота и двор здесь иллюстративны.
    l,r=house[:2]
    block(P,l,r,-.12,4.8,'#e5e0d1')
    line([P(l-.38,4.55),P((l+r)*.5,8.26),P(r+.38,4.55)],CUT,4)
    for i in (0,1):
        block(P,l+.07,r-.07,i*2.4,i*2.4+.12,WOOD)
        for x in np.linspace(l+.06,r-.17,5):
            block(P,x,x+.09,i*2.4+.12,(i+1)*2.4,WOOD)
    block(P,l+.6,l+1.66,0,1.99,'#8e775d')
    for x in (10.4,11.9,13.1):
        line([P(x,-.1),P(x,1.4)],WOOD,3)
    for h in (.28,.95):
        line([P(10.3,h),P(13.32,h)],WOOD,2)
    word(127,317,'Внешний край',16)
    word(315,339,'Сухое дно',18,INK,'middle')
    word(315,363,'Струя только у выпуска',15,WATER,'middle')
    word(410,450,'−2,96',16,INK,'middle')
    word(600,343,'Берма',18)
    line([P(-.77,5.99),(668,225),(601,225)],QUIET)
    word(595,220,'Проём',15,QUIET,'end')
    line([P(1.3,4.72),(914,242),(984,242)],QUIET)
    word(917,230,'Ход +4,72',17)
    word(994,346,'Проезд',16,INK,'middle')
    word(994,367,'3,60 м C',15,QUIET,'middle')
    word(1123,325,'Двор',17,INK,'middle')
    word(1309,144,'L50   ·   силуэт C',16,QUIET,'middle')
    dimension(X(-19.9),X(-8.1),521,'11,8 м по сетке Land')
    dimension(X(.8),X(l),521,f'До контура дома {l-.8:.2f} м'.replace('.',','))
    word(52,561,'Рельеф взят из макета через 0,10 м. Уступы стены и лестница показаны в одном сечении. Ограда, проезд и дом за ней — вариант, который предстоит проверить.',16)
    line([(52,591),(1488,591)],RULE)
    line([(774,612),(774,1082)],RULE)
    word(52,645,'Вход с боевого хода',29,INK,font='font-family="DejaVu Serif, serif"')
    word(52,677,'План восточного узла turm-3   ·   порог +4,701 м',17,QUIET)
    A=lambda x,y:(392+x*114,855-y*114)
    for l,r in [(-1.23,-.5),(.5,1.22)]:
        for a,b,c in [(-.76,-.53,'#dccfae'),(-.53,-.245,'#a89476'),(-.245,0,'#c7af86')]:
            block(A,a,b,l,r,c)
    block(A,-2.62,-.76,-1.23,1.22,'#eee4cb')
    block(A,-.76,0,-.5,.5,'#e9d8b8')
    block(A,0,2.25,.82,1.26,'#c5ad84')
    for k in range(8):
        block(A,0,2.25,-.86+k*.21,-.654+k*.21,'#e8cba3')
    for x in (.12,2.13):
        block(A,x-.085,x+.085,-.79,-.63,WOOD)
    block(A,.12,2.13,-.88,-.79,WOOD)
    line([A(-2.2,-.31),A(2.14,-.31),A(2.14,.31),A(-2.2,.31)],'#416453',1,'#b4cab6')
    line([A(-2.35,0),A(2.14,0)],INK,1,dash='6 4')
    word(162,842,'0,62',16)
    word(163,912,'Башня',18)
    word(513,924,'Доски',16,INK,'middle')
    word(440,740,'В поле',15,INK)
    word(424,984,'К городу',16,QUIET)
    dimension(A(-.76,0)[0],A(0,0)[0],1021,'0,76 м')
    word(52,1057,'Проём 1,00 × 1,97 м. На новой площадке нет перепада.',16)
    word(52,1080,'У исходной пробы за дверью до земли 4,701 м.',16,CUT)
    word(809,645,'Выпуск у Hadertor',29,INK,font='font-family="DejaVu Serif, serif"')
    word(809,677,'План   ·   север вверху   ·   отметки от нуля города',17,QUIET)
    F=lambda p:(989+(p[0]-47)*20,894+(p[1]+238)*20)
    angle=math.radians(16.949210)
    tangent=np.array([math.cos(angle),math.sin(angle)])
    normal=tangent[::-1]*[1,-1]
    for sign in (-1,1):
        footprint=[F(GATE+normal*y+tangent*sign*x) for x,y in
                   [(1.55,3.747),(5.526,3.747),(5.526,4.507),(1.55,4.507)]]
        line(footprint,CUT,1.3,'#e1c6a9')
    word(814,932,'Пята',15,CUT)
    direction=unit(END-BRIDGE)
    left=direction[::-1]*[1,-1]
    far=BRIDGE+direction*8.15
    line([F(p+s*2.1*left) for p,s in [(BRIDGE,1),(far,1),(far,-1),(BRIDGE,-1)]],INK,1.5,'#ded4c2')
    line([F(BRIDGE),F(far)],QUIET,1.2,dash='5 4')
    line([F(BRIDGE),F(BRIDGE-3.9*direction)],QUIET,1.2,dash='5 4')
    line([F(p) for p in RESERVE], '#9ec8c1',24)
    line([F(p) for p in RESERVE], '#24584c',1.3,dash='5 4')
    line([F(DROP),F((42,-245.2))],WATER,10)
    line([F(GATE),F(MOUTH)],CUT,1.3,dash="4 5")
    line([F(GATE),F(RESERVE[0]),F(RESERVE[1]),F(DROP)],WATER,4)
    for p,label,c,delta in [(MOUTH,'1',CUT,(12,17)),(BRIDGE,'2',INK,(13,-6)),
                             (RESERVE[0],'3',INK,(-29,0)),(DROP,'4',WATER,(-10,-19))]:
        a,b=F(p)
        dot(a,b,c,6)
        word(a+delta[0],b+delta[1],label,19,c)
    word(821,712,'Струя на запад',15,WATER)
    for k,(label,s) in enumerate([('1   Отменено −1,590','В съезде. Доступно 70 мм.'),('2   Мосток −0,900','До старого устья 0,86 м.'),
                                ('3   Поворот −2,060','Полоса 1,20 м к изливу −2,083.'),('4   Ров −4,080','Перепад от излива 1,997 м.')]):
        word(1214,728+k*72,label,17,CUT if k==0 else INK)
        word(1214,753+k*72,s,15,QUIET)
    word(810,1057,'Синим обход по оси улиц и жёлоб к струе. У старой точки не хватало 190 мм.',16)
    word(810,1080,'Новая ось заходит под западную пяту ворот. Здесь нужен проём в основании.',16,CUT)
    word(52,1123,'H15 и H16   ·   изменённые данные LGL-BW (2026)   ·   www.lgl-bw.de   ·   dl-de/by-2-0',13,QUIET)
    add('</g></svg>')
    if out.exists():
        raise FileExistsError(out)
    out.write_text('\n'.join(j)+'\n',encoding='utf-8')


if __name__=='__main__':
    joints()
    if len(sys.argv)>1:
        sheet(Path(sys.argv[1]))
    else:
        profile()
