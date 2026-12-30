"""Прясла и башни. Blender -P westzug.py -- внешняя_папка 8 10 7 18 6 19 11 12 13 5 4 17 KreuzRain 14 15 2 1."""
import sys, json, math, random
from pathlib import Path
import bpy
from mathutils import Vector as V
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import CITY, read_plan, Land, combine, move_to, wall_collision
from mesh import Batch, X,Y,Z,BOARD,STONE,OAK,NEW,CUT,TILE,material,frame
from curtain import curtain,corners,DECK
from framing import roof
from sanzen import save_col,split_stone
import schotten

# Индекс северной вершины, ширина, глубина, карниз, подъём, старение.
DATA={8:(25,4.,4.,12.6,3.4,.61),10:(32,4.,4.,11.66,3.54,.73),
      7:(22,4.,3.3,12.,3.,.84),18:(21,4.5,3.5,7.2,1.6,.33),6:(20,4.5,3.6,13.5,5.5,.91)}

DATA.update({19:(34,6.,6.,13.,4.,.78),11:(35,4.5,2.8,7.3,1.7,.54),
             12:(36,4.5,4.,6.94,2.06,.68),13:(40,5.,5.,12.5,4.,.71)})

DATA.update({5:(17,5.,5.,10.7,3.5,.87),4:(16,4.8,3.35,10.25,2.75,.71),
             17:(15,4.5,3.2,11.54,3.46,.82),14:(42,4.5,3.3,7.83,1.62,.82),
             15:(45,4.5,3.7,10.18,2.82,.77),2:(10,4.5,2.8,8.94,2.26,.79),
             1:(5,4.5,3.8,11.73,3.27,.85)})

def site(n,wall_only=False):
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    by={e['id']:e['subs'][0][0] for e in plan['L60']}
    def xy(q):return V((q[0],-q[1]))
    line=list(map(xy,by['stadtmauer']))
    def measure(k):
        j=DATA[k][0]
        x=(line[j]-line[j+1]).normalized()
        y=V((-x.y,x.x))
        pts=by['turm-'+str(k)]
        old=sum(map(xy,pts),V((0,0)))/len(pts)
        offset=(line[j]-old).dot(y)
        return old+y*offset,x,y,offset
    foot,x,y,old=measure(n)
    j,w,d,*_=DATA[n]
    offset=old if n==10 else d/2-.8
    if n==1:foot+=x
    if n==5:
        foot+=x*1.35
        offset=2.56
    if n==17:
        foot=line[15]
        x=(x+(line[14]-line[15]).normalized()).normalized()
        y=V((-x.y,x.x))
    center=foot-y*offset
    print('LAYOUT',n,center,'shift',old-offset,'to bend',(line[j]-foot).dot(x))
    if n==7:assert abs(old-offset-1.6)<.002
    def local(q):
        v=q-center
        return V((v.dot(x),v.dot(y)))
    def height(p):return float(land.boden([(p.x,-p.y)])[0])
    h=height(foot)
    def ground(u,v):return height(center+x*u+y*v)-h
    base=frame((*center,h),math.atan2(x.y,x.x))
    def after(k,dist):
        p,t,_,_=measure(k)
        return p+t*dist
    def beyond(i,dist):return line[i]+(line[i-1]-line[i]).normalized()*dist
    a,b=foot-x*w/2,foot+x*w/2
    start=end=None
    if n in (5,4,17,14,15,2,1):
        def bisect(i):
            return corners(list(map(local,[line[i+1],line[i],line[i-1]])))[1][1]
        def tip(file,key,last=-1):
            row=next(r for r in json.loads((HERE/file).read_text()) if r['asset']==key)
            return xy(row['path'][last])
        if n==5:
            pts=[tip('tower06.json','FlussEck'),line[19],line[18],foot-x*2.28,foot+x*2.28,foot+x*8.]
            spans=[('Ried','reed',1,[]),('Ufer','bank',5,[2])]
        elif n==4:
            pts=[after(5,9.35),line[17],a,b,foot+x*8,line[16]]
            spans=[('Fischer','fisher',1,[]),('Weiden','willows',4,[1]),('Rain','verge',5,[])]
            end=bisect(16)
        elif n==17:
            pts=[line[16],line[15]+(line[16]-line[15]).normalized()*2.25,line[15],
                 beyond(15,2.25),line[14],tip('placement.json','CurtainTower',0)]
            start=bisect(16)
            spans=[('Winkel','angle',4,[1,2]),('NordSteg','north_walk',5,[])]
        elif n==14 and not wall_only:
            pts=[line[44],line[43],a,tip('kreuzrain.json','Prediger',0)]
            start=bisect(44)
            spans=[('Armrain','bow_verge',1,[]),('Armgang','bow_walk',3,[1])]
        elif n==15:
            pts=[tip('luecken.json','GrabenRain'),a,b,line[45],line[44]]
            end=bisect(44)
            spans=[('Tuerkengang','turk_walk',3,[1]),('Kelterrain','press_verge',4,[])]
        elif n==2:
            pts=[tip('placement.json','CurtainEast'),a,line[10],beyond(10,(b-line[10]).length),line[9],line[8]]
            end=bisect(8)
            spans=[('Hobach','brook_walk',4,[1,2]),('AuBogen','meadow_bend',5,[])]
        elif n==1:
            pts=[line[8],line[7],line[6],a,b,line[5],line[4]]
            start=bisect(8)
            end=bisect(4)
            spans=[('Muenze','mint',2,[]),('OstWinkel','east_bend',6,[1])]
        else:
            pts=[b,line[42],line[41]]
            end=bisect(41)
            spans=[('Prediger','friars',1,[]),('KreuzRain','cross',2,[])]
    elif n==8:
        west=next(r for r in json.loads((HERE/'west.json').read_text()) if r['asset']=='WestNord')
        pts=[xy(west['path'][-1]),a,b,line[25],beyond(25,2.52)]
        spans=[('SchottenNord','schotten_north',4,[1])]
    elif n==10:
        south=next(r for r in json.loads((HERE/'sanzen.json').read_text()) if r['asset']=='SanzenSued')
        cut=xy(south['cuts'][0])
        end=V((cut.dot(x),cut.dot(y)))
        pts=[line[33],foot-x*1.82,line[32],beyond(32,.92),line[31],xy(south['path'][0])]
        spans=[('ZehnBogen','ten_bend',4,[1,2]),('ZehnNord','ten_north',5,[])]
        start=corners(list(map(local,[line[34],*pts[:2]])))[1][1]
    elif n in (19,11,12,13):
        gates={r['asset']:r for r in json.loads((HERE/'placement.json').read_text())}
        def bisect(i):
            return corners(list(map(local,[line[i+1],line[i],line[i-1]])))[1][1]
        if n==19:
            # Внешняя щека по 34–35, проход у поворота остаётся под консолью поста.
            pts=[line[35],a,line[34],beyond(34,5.),line[33]]
            start,end=bisect(35),bisect(33)
            spans=[('SuedEcke','south_corner',2,[1]),('WestKnie','west_elbow',4,[0])]
        elif n==11:
            pts=[line[36],foot-x*1.52,foot-x*.56,foot+x*.56,foot+x*1.52,line[35]]
            start,end=bisect(36),bisect(35)
            spans=[('ErkerGang','oriel_walk',5,[1,2,3])]
        elif n==12:
            join=next(r for r in json.loads((HERE/'luecken.json').read_text()) if r['asset']=='GerberRain')
            pts=[xy(join['path'][-1]),line[37],a,b,line[36]]
            end=bisect(36)
            spans=[('KalkGang','lime_walk',1,[]),('PostZwolf','twelve',4,[1])]
        else:
            pts=[line[41],a,b,line[40],xy(gates['OberOst']['path'][0])]
            start=bisect(41)
            spans=[('KlosterGang','tauberrain',4,[1])]
    elif n==7:
        pts=[beyond(25,2.52),line[24],line[23],a,b,after(7,9)]
        spans=[('HangSued','slope_south',1,[]),('HangNord','slope_north',2,[]),('Sieben','seven',5,[1])]
    elif n==18:
        pts=[after(7,9),line[22],a,b,after(18,7)]
        spans=[('Wacht','watch',4,[2])]
    else:
        pts=[after(18,7),line[21],a,line[20],beyond(20,5)]
        spans=[('FlussEck','river_corner',4,[2])]
    points,edges=corners(list(map(local,pts)),start,end)
    paths=[]
    i=0
    for name,key,last,passes in spans:
        paths.append((points[i:last+1],edges[i],edges[last]))
        i=last
    return dict(base=base,paths=paths,ground=ground,spans=spans,offset=offset,
                passages={s[0]:s[3] for s in spans})

def rows(n,layout,wall_only=False):
    base=layout['base']
    name=f'Tower{n:02}'
    def coords(p):return [round(p.x,6),round(-p.y,6)]
    def row(key,asset,kind,**kw):
        return dict(id=key,asset=asset,kind=kind,status='accepted' if wall_only or n in (6,7,8,10,18,19,11,12,13,17) or (n in (4,5) and kind=='wall') else 'trial',source=f'art/stadtbefestigung/{name}.blend',
                    origin=coords(base@V((0,-DATA[n][2]/2 if asset==name else 0,0)))+[round(base.translation.z,6)],
                    street=coords(base@V((0,-4,0))),house_tone=.899,**kw)
    result=[row(f'tower_{n:02}',name,'complex',replaces=[f'SM_turm-{n}'])]
    for (asset,key,_,_),path in zip(layout['spans'],layout['paths']):
        line,cuts=corners(*path)
        result.append(row('curtain_'+key,asset,'wall',path=[coords(base@p.to_3d()) for p in line],
                          cuts=[coords(base.to_3x3()@q.normalized().to_3d()) for q in (cuts[0],cuts[-1])],
                          width=1.6,walk_height=DECK,length_m=round(sum((a-b).length for a,b in zip(line,line[1:])),6)))
    if wall_only:
        result=result[1:]
        for row in result:row['source']='art/stadtbefestigung/KreuzRain.blend'
    return result

def far_wall(name,path,ground,passes):
    pts,cuts=corners(*path)
    b=Batch(name,name)
    for i,(l,r) in enumerate(zip(pts,pts[1:])):
        if name=="ErkerGang" and i==2:continue
        def span(section,key):
            b.solid(*[[(* (p+cuts[k]*v),ground(*p)+z) for v,z in section]
                      for k,p in ((i,l),(i+1,r))],key)
        low=4.64 if name=="ErkerGang" and i in (1,3) else -1.6
        span([(-.8,low),(.8,low),(.8,6.32 if i in passes and name not in ("ZehnBogen","Wacht","PostZwolf","WestKnie","ErkerGang","Ufer") else 6.8),(-.8,6.8)],STONE)
        if i not in passes or name in ("WestKnie","Ufer"):span([(-1.5,6.72),(1.13,6.72),(-.22,8.)],TILE)
    b.finish()

def round_post(b,lod,offset):
    schotten.shell(b,lod,offset-.8)
    schotten.stair(b,lod)
    if lod>=0:
        first=len(b.faces)
        schotten.cone(b,lod)
        if not lod:
            for k in {v for i in range(first,len(b.faces)) if b.tags[i][0]==BOARD for v in b.faces[i]}:
                b.pts[k].z-=.084
    # Поднять только глухой пояс над бойницами, не менять шаг лестницы и уклон конуса.
    for p in b.pts:p.z+=min(1.2,max(0.,(p.z-9.42)*1.2/.86))
    if lod==2:return
    # В новом месте до настила дальше. Отвести подхваты к парапету.
    for p in b.pts:
        if p.y>2.1 and 6.2<p.z<6.9:p.y+=offset-1.8
    b.box((-1.83,1.83),(1.,offset-.73),(4.57,DECK),BOARD)
    for s in (-1,1):
        u=1.77*s
        b.box((u-.065,u+.065),(.69,offset-.8),(DECK,5.63),OAK)
        if lod==0:b.beam((u,.69,4.59),(u,offset-.7,4.58),.16,.19)

def facade(b,lod,n,half,depth,lo,eave,holes,plug=False):
    """Проёмы разрывают кладку по всей глубине. Их щёки расходятся внутрь."""
    a=-half
    for low,high,windows in holes:
        if low>lo:b.box((a,half),(depth-.44,depth),(lo,low),STONE)
        left=inner=a
        for x,r in windows:
            if plug:
                b.box((left,x-r),(depth-.44,depth),(low,high),STONE)
                b.box((x-r,x+r),(depth-.44,depth-.017),(low,high),STONE,age=.49)
                if lod==0:
                    rng=random.Random(437+int(x*100))
                    levels=[low,low+.175,low+.40,low+.51,low+.80,high]
                    for i in range(5):
                        cut=[x-r,x+(.13 if i%2 else -.14),x+r]
                        for u,v in zip(cut,cut[1:]):
                            from stonework import ashlar
                            ashlar(b,u+.006,v-.006,levels[i]+.006,levels[i+1]-.006,
                                   -depth+.004,-depth+.042,rng,lambda p:V((p[0],-p[1],p[2])),
                                   rng.uniform(.979,1.054),.44,True,STONE)
                left=inner=x+r
                continue
            def jamb(l,m,r,s):
                b.solid(*[[(l,depth,z),(r,depth,z),(s,depth-.44,z),(m,depth-.44,z)] for z in (low,high)],STONE)
            jamb(left,inner,x-r,x-r-.14)
            left,inner=x+r,x+r+.14
            if lod==0 or (lod==1 and n in (12,13,15,2,1,14)):
                for z in (low-.14,high):
                    b.box((x-r-.18,x+r+.18),(depth-.39,depth+.049),(z,z+.138),CUT)
                for side in (-1,1):
                    edge=x+side*(r+.062)
                    for i in range(3):
                        h=(high-low)/3
                        b.box((edge-.061,edge+.061),(depth-.065,depth+.023),
                              (low+i*h,low+(i+1)*h-.007),'Limestone')
        if plug:b.box((left,half),(depth-.44,depth),(low,high),STONE)
        else:jamb(left,inner,half,half)
        lo=high
        plug=False
    if eave>lo:b.box((a,half),(depth-.44,depth),(lo,eave),STONE)

def pointed(b,lod,a,c,h,rise):
    peak=V((.042,-.027,h+rise-.062))
    v=[V((x*(a+.38),y*(c+.38),h-.05)) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for i,p in enumerate(v):
        q=v[(i+1)%4]
        face=[p,q,peak]
        b.solid([t-Z*.117 for t in face],face,TILE)
        if lod==2:continue
        b.rod(p,peak,.092,TILE,8,.069)
        b.beam(p-.28*Z,q-.28*Z,.13,.17)
        b.beam(p-.39*Z,peak-.44*Z,.16,.18)
        if lod:continue
        for k in range(1,8):
            b.beam(p.lerp(q,k/8)-Z*.352,peak-Z*.43,.115,.138)
        # На северном скате заменены две полосы черепицы после срыва ребра.
        for j in range(24):
            t=j/24
            lo,hi=p.lerp(peak,t),q.lerp(peak,t)
            end=(j+1)/24
            left,right=p.lerp(peak,end),q.lerp(peak,end)
            if j==23:continue
            u,vv=(.0,.38) if i==1 and 4<=j<=11 else (0.,1.)
            poly=[lo.lerp(hi,u),lo.lerp(hi,vv),right.lerp(left,1-vv),left.lerp(right,u)]
            b.tone=1.21 if vv<1 else None
            b.solid([x-Z*.018 for x in poly],[x+Z*(.056 if k<2 else .009) for k,x in enumerate(poly)],TILE)
            b.tone=None
    if lod!=2:
        for x in (-a+.25,0,a-.25):b.box((x-.10,x+.10),(-c-.29,c+.29),(h-.34,h-.14),OAK)
        b.beam((0,0,h-.34),peak-.43*Z,.19,.19)

def rectangle(b,lod,n):
    _,w,d,h,rise,age=DATA[n]
    # D41, лист 96. Прежние DATA остаются базой для прохода и всей COL.
    if lod>=0:
        h,rise={2:(11.23,3.18),6:(13.50,7.06),7:(12.56,4.42)}.get(n,(h,rise))
    a,c=w/2,d/2
    b.age=age
    rear=c-1.6
    # В изломе № 17 входы развёрнуты к городу относительно биссектрисы.
    jamb=rear-(.24 if n==17 else 0.)
    cap=h-.17
    # Городская половина. Полевую до настила занимает прясло.
    b.box((-a,a),(-c,rear),(-1.62,DECK-.14),STONE)
    b.box((-a,a),(-c,rear),(DECK-.14,DECK),OAK)
    if lod==-1:
        b.box((-a,a),(-c,-c+.44),(DECK,5.83 if n==14 else cap),STONE)
        for x in (-a,a-.44):
            if n==19 and x>0:
                b.box((x,x+.44),(-c,rear),(7.04,cap),STONE)
            else:b.box((x,x+.44),(-c,jamb),(DECK,cap),STONE)
            if n not in (18,12):b.box((x,x+.44),(jamb,c),(7.03,cap),STONE)
        return
    if n==19:
        # Острый выпуск у врезки бокового ската. Нижний край лежит на парапете.
        b.profile([(2.95,6.27),(4.07,6.27),(4.07,6.95),(2.95,7.36)],(2.56,2.994),STONE)
    if lod==2:
        b.box((-a,a),(-c,c),(DECK,cap),STONE)
    else:
        eyes={14:[(.29,.094)],15:[(-.38,.096)],2:[(.42,.091)],1:[(-.27,.099)],4:[(0.,.133)],17:[(-.59,.122),(.59,.127)],8:[(-.83,.158),(.74,.163)],7:[(-.83,.13),(.83,.13)],
              6:[(-.89,.145),(.69,.108)],18:[],12:[],19:[(-1.32,.19),(-.07,.15),(1.19,.18)],13:[(-.97,.156),(.91,.18)]}[n]
        front=[(h-1.84,h-1.13,eyes)]
        if n==14:front=[(6.39,7.04,eyes)]
        if n==7:
            # Ниже пары оставлена одна щель, под ней старая вычинка.
            front[:0]=[(8.38,9.37,[(-.83,.411),(.83,.411)]),(9.63,10.26,[(.17,.085)])]
        if n in (6,8,19,13):front.insert(0,(h-4.39,h-3.52,[(.12 if n==8 else -.43,.087)]))
        if n in (12,18):
            # Прорези уже вырезаны в парапете прясла.
            front=[]
        if n!=12:facade(b,lod,n,a,c,6.93 if n==18 else 6.31,cap,front,n==7)
        b.mat=frame((0,0,0),math.pi)
        back=[(h-1.76,h-1.03,[(.24,.24)])] if n not in (18,12) else [(5.49,6.15,[(-.39,.18)])]
        if n==14:
            # Прежняя нижняя перекладина и более молодой поручень у города.
            for x in (-a+.13,.34,a-.13):
                b.box((x-.093,x+.093),(c-.25,c-.07),(DECK,cap),OAK)
            for z in (5.16,5.75,cap-.12):
                b.box((-a,a),(c-.24,c-.075),(z-.075,z+.075),NEW if z==5.75 and not lod else OAK,X)
        else:facade(b,lod,n,a,c,DECK,cap,back)
        for s in (-1,1):
            b.mat=frame((0,0,0),-s*math.pi/2)
            b.wet=.57 if n==6 and s==1 else .061
            if n!=19 or s<0:
                b.box(sorted((-s*jamb,s*(c-.44))),(a-.44,a),(DECK,7. if n not in (12,18) else cap),STONE)
            if n==14:
                b.box((.44-c,c-.44),(a-.44,a),(7.,cap),STONE)
            elif n not in (12,18):
                facade(b,lod,n,c-.44,a,7.,cap,[(h-1.67,h-1.01,[(s*.24,.11)])])
            b.box(sorted((s*(.44-c),-s*jamb)),(a-.44,a),(6.81,7.),OAK)
            b.wet=0.
        b.mat=frame((0,0,0))
        if n not in (12,18,14):
            # Люки выходят к тылу, приставные лестницы вне просвета хода.
            for floor in ([7.46] if n in (4,15) else [7.15] if n==2 else [7.28,h-2.67]):
                b.box((-a+.41,a-.41),(-c+1.23,c-.40),(floor-.16,floor),BOARD)
                b.box((-a+.41,a-1.29),(-c+.41,-c+1.23),(floor-.16,floor),BOARD)
                for x in (-a+.55,0,a-.56):
                    b.box((x-.076,x+.076),(-c+1.23,c-.33),(floor-.31,floor-.16),OAK)
            for x in (a-1.18,a-.59):
                b.box((x-.047,x+.047),(-c+.49,-c+.6),(DECK,h-1.8),OAK)
            for k in range(int((h-2.68-DECK)/.29)):
                z=DECK+.25+.29*k
                b.box((a-1.23,a-.54),(-c+.60,-c+.67),(z,z+.058),BOARD)
        if n==12:
            b.box((-a,a),(-c+.22,c-.22),(6.674,6.753),BOARD)
        if lod==0:repairs(b,n,a,c,cap)
    b.age=.29 if n==7 else age
    if n==8:
        from weathering import plaster
        plaster(b,lod)
    if n==19 and lod!=2:
        # Доски под ендовой отделяют черепицу от внутреннего поворота.
        b.box((1.23,3.19),(-2.87,2.51),(6.66,6.78),OAK)
        b.box((1.2,1.31),(-2.87,2.51),(6.71,7.19),OAK)
    if n in (2,4,17,19):
        # На Мериане у северных башен видны западные торцы. На южном
        # виде LABW у № 19 восточный щипец в тени, к полю длинный скат.
        b.mat=frame((0,0,0),math.pi/2)
        gable(b,lod,n,c,a,h,rise)
        b.mat=frame((0,0,0))
        if not lod and n in (2,4):
            for x in (-1.39,-.31,.84,1.56):
                b.box((x-.089,x+.089),(-c-.041,-c+.06),(7.44,7.56),OAK,Y,age=.44)
    elif n in (12,13,15):gable(b,lod,n,a,c,h,rise)
    elif n==6:pointed(b,lod,a,c,h,rise)
    else:
        first=len(b.faces)
        roof(b,frame((0,0,0)),w,d,h,rise,lod)
        # Диагональное стропило имеет ширину поперёк сразу двух скатов.
        # Опускаем его и обрешётку относительно видимого края керамики.
        lower={k for i in range(first,len(b.faces)) if b.tags[i][0]==OAK for k in b.faces[i]}
        for k in lower:b.pts[k].z-=(.16 if n==7 else .122)

def repairs(b,n,a,c,h):
    rng=random.Random(1513+n)
    # Перевязанные углы. Нижние ряды на стороне реки темнее и крупнее.
    for s in (-1,1):
        for v in (-1,1):
            z=-.21 if v==-1 else 6.38
            k=0
            while z<h-.1:
                top=min(h,z+rng.uniform(.19,.35))
                b.wet=(.78 if s==1 and n==6 else .38)*max(.12,1-z/4)
                size=rng.uniform(.33,.51)
                for side in (False,True):
                    span=size if bool(k%2)==side else size*.57
                    def point(p):
                        u,d,t=p
                        return V((s*(a+d),v*(c-u),t)) if side else V((s*(a-u),v*(c+d),t))
                    split_stone(b,0,span,z,top-.004,rng.uniform(.017,.048),-.092,rng,point,
                                rng.uniform(.86,1.08),b.age)
                k+=1
                z=top
    b.wet=0.
    # Чинки и карманы лесов различаются на каждом прямом стволе.
    if n==7:
        # Два вынутых пальца лесов под верхним ярусом.
        for x in (-1.13,.97):
            b.box((x-.13,x+.13),(-c-.046,-c+.12),(7.94,8.06),STONE,age=.8)
            b.box((x-.074,x+.074),(-c-.009,-c+.02),(7.81,7.94),OAK,Y)
    if n==2:
        for x in (-1.28,-.45,.42):
            b.box((x-.10,x+.10),(-c-.026,-c+.07),(6.92,7.07),'Limestone',age=.42)
    if n==18:
        for x in (-1.43,1.32):
            b.box((x-.081,x+.081),(-c-.18,-c+.21),(h-.34,h-.14),OAK,Y)
    for x,z,count in {6:[(-.65,.16,7),(.87,2.38,4),(.56,7.88,3)]}.get(n,[]):
        from stonework import ashlar
        for i in range(count):
            u=x-rng.uniform(.28,.91)
            end=x+rng.uniform(.26,.69)
            top=z+rng.uniform(.112,.33)
            while end-u>.107:
                r=min(end,u+rng.uniform(.24,.62))
                ashlar(b,u+.005,r-.005,z+.005,top-.004,-c-rng.uniform(.004,.012),-c+.051,
                       rng,V,rng.uniform(.956,1.062),.46,True,STONE)
                u=r
            z=top
    if n==6:
        b.wet=.73
        for i in range(13):
            for j in range(3):
                l=-c+.25+.365*j+.11*(i%2)
                split_stone(b,l,l+.358,.15+i*.179,.32+i*.179,a+.039,a-.089,rng,
                            lambda p:V((p[1],p[0],p[2])),rng.uniform(.72,.93),.87)
        b.wet=0.

def half_truss(b,side,c,a,h,peak):
    """Два пролёта щипца. Одна линия запила для бруса и соседнего поля."""
    base=h-.032
    tip=peak-.427
    edge=a-.19
    depth=sorted((side*(c-.166),side*(c+.026)))
    def cut(shape,grain=None):
        xy=[(x,z) for x,z in shape]
        if grain is not None:
            b.profile(xy,depth,OAK,grain)
            return
        mid=sum((V(p) for p in xy),V((0.,0.)))/len(xy)
        def band(shrink,y):
            return [V((p.x,y*side,p.y)) for x in xy for p in [V(x).lerp(mid,shrink)]]
        rim=band(0,c-.008)
        b.solid(band(-.009,c-.15),rim,'Lime')
        b.solid(rim,band(.13,c+.001),'Lime')
    cut([(-a,base-.17),(a,base-.17),(a,base),(-a,base)],X)
    cut([(-.085,base),(.085,base),(.085,tip),(-.085,tip)],Z)
    def reach(z):return .085+(edge-.085)*(tip-z)/(tip-base)
    lo,hi=base+1.18,base+1.34
    for sign in (-1,1):
        def piece(xz,g=None):cut([(sign*x,z) for x,z in xz],g)
        piece([(.085,tip),(edge,base),(a,base),(.085,tip+.22)],V((sign*edge,0,base-tip)))
        piece([(.085,lo),(reach(lo),lo),(reach(hi),hi),(.085,hi)],X)
        piece([(.085,hi),(reach(hi),hi),(.085,tip)])
        piece([(1.14,base),(1.32,base),(.43,lo),(.25,lo)],V((-.89*sign,0,lo-base)))
        piece([(.085,base),(1.14,base),(.25,lo),(.085,lo)])
        piece([(1.32,base),(edge,base),(reach(lo),lo),(.43,lo)])
    cut([(-.085,tip),(.085,tip),(.085,tip+.22),(-.085,tip+.22)],Z)


def gable(b,lod,n,a,c,h,rise):
    # Конёк уходит от поля к городу. Щипцы стоят в плоскости обеих стен.
    peak=h+rise-.06
    for side in (-1,1):
        y=sorted((side*(c-.38),side*c))
        if n==17:
            half_truss(b,side,c,a,h,peak)
        elif n==2 and side==1 and lod<2:
            # Щель на западном торце. Откос толщиной в камень.
            base=h-.17
            lo,hi=h+.47,h+1.07
            def span(z):
                return a*(peak-.11-z)/(peak-.11-base)
            b.profile([(-a,base),(a,base),(span(lo),lo),(-span(lo),lo)],y,STONE)
            for sign in (-1,1):
                b.profile([(sign*u,z) for u,z in
                           ((.096,lo),(span(lo),lo),(span(hi),hi),(.096,hi))],y,STONE)
            b.profile([(-span(hi),hi),(span(hi),hi),(0,peak-.11)],y,STONE)
            b.box((-.25,.25),(c-.31,c+.026),(hi,hi+.119),CUT)
            b.box((-.23,.22),(c-.33,c+.028),(lo-.097,lo),CUT)
        else:
            b.profile([(-a,h-.17),(a,h-.17),(0,peak-.11)],y,STONE,age=.42 if n==12 else .71)
        e=side*(a+.28)
        plane=[V((e,-c-.28,h-.15)),V((e,c+.28,h-.15)),
               V((0,c+.28,peak)),V((0,-c-.28,peak))]
        b.solid([p-Z*.107 for p in plane],plane,TILE)
        if lod==2:continue
        b.beam((e,-c-.26,h-.25),(e,c+.26,h-.25),.11,.16)
        # Латы лежат на стропилах. Высота сечения отложена по нормали к скату.
        if not lod:
            for j in range(13):
                t=(j+.5)/13
                x=e*(1-t)
                z=(h-.15)*(1-t)+peak*t-.144
                b.beam((x,-c-.255,z),(x,c+.255,z),.067,.064)
        for k in range(9):
            y=(c+.2)*(k/4-1)
            b.beam((e,y,h-.425),(0,y,peak-.275),.12,.17,OAK,Y)
            if side==1:b.beam((-a,y,h-.24),(a,y,h-.24),.135,.19)
        if not lod:
            for k in range(19):
                v0,v1=(c+.26)*(2*k/19-1),(c+.26)*(2*(k+1)/19-1)-.004
                p=[V((x,y,z)) for x,y,z in [(e,v0,h-.15),(e,v1,h-.15),(e*.905,v1,h-.15+rise*.095),(e*.905,v0,h-.15+rise*.095)]]
                b.tone=1.17 if side==1 and n in (13,15) and k in [3,5,6,7,9] else .98
                b.solid([v-.03*Z for v in p],[v+.015*Z for v in p],TILE)
                b.tone=None
    if lod!=2:b.rod((0,-c-.31,peak),(0,c+.31,peak),.08,TILE,8)

def oriel(b,lod):
    # Ряд за рядом консоли отрастают от лица стены до Ø2,70.
    count={-1:16,0:48,1:28,2:14}[lod]
    def p(i,r,z,center=1.81):
        t=i*2*math.pi/count
        return V((r*math.sin(t),center+r*math.cos(t),z))
    def disc(z,h,r,center=1.81):
        b.solid(*[[p(i,r,t,center) for i in range(count)] for t in (z,h)],STONE)
    # Непрерывная полоса несущей стены шириной 3,04 м под выпусками
    # принадлежит башне. Её сквозная коллизия остаётся при общем настиле.
    if lod>=0:
        b.age=.61
        b.box((-1.52,1.52),(-.20,1.40),(-1.65,.015),STONE)
        b.wet=.34
        b.box((-1.52,1.52),(-.20,1.40),(.015,.994),STONE,age=.81)
        b.wet=0.
        b.box((-1.52,1.52),(-.20,1.40),(.994,4.50 if lod==0 else 4.64),STONE)
        b.age=.54
        # Задний скат над ходом, на наружном скате врубка вокруг круглой стенки.
        def flank(x,y):
            z=8.-1.2*abs(y-.38)/(1.35 if y>.38 else 1.37)
            return V((x,y,z))
        def pitch(l,r,u,v):
            top=[flank(l,.38),flank(r,.38),flank(r,v),flank(l,u)]
            b.solid([t-Z*.12 for t in top],top,TILE)
        pitch(-1.52,1.52,-.99,-.99)
        for side in (-1,1):
            def lip(x):
                return min(1.73,1.81-math.sqrt(max(0.,1.21**2-x*x)))
            for l,r in zip((0,.56,.95,1.16,1.26),(.56,.95,1.16,1.26,1.52)):
                pitch(side*l,side*r,lip(l),lip(r))
    disc(4.49,DECK,1.35)
    if lod>=0:
        for i in range(6):
            z=3.15+.225*i
            disc(z,z+.225,.58+.145*i,1.30+.1*i)
        if lod==0:
            for i in range(5):
                x=(i-2)*.34
                b.box((x-.139,x+.139),(1.19,1.79+.14*(2-abs(i-2))),(3.09+.13*abs(i-2),3.49+.13*abs(i-2)),STONE,age=.79)
        if lod==2:
            disc(DECK,7.23,1.35)
        else:
            for x in (-1.38,1.38):
                b.box((x-.08,x+.08),(-.20,-.05),(DECK,6.85),OAK)
            b.box((-1.52,1.52),(-.2,-.08),(5.63,5.75),OAK)
            b.box((-1.52,1.52),(-.2,-.08),(6.74,6.88),OAK)
            for x in (-1.38,0.,1.38):
                b.beam((x,-.96,6.68),(x,.38,7.83),.105,.125)
            b.box((-1.52,1.52),(.32,.44),(7.7,7.88),OAK)
            b.box((-1.52,1.52),(-.59,-.44),(6.78,6.93),OAK)
    elif lod<0:
        b.box((-1.52,1.52),(-.2,-.08),(DECK,5.75),OAK)
        disc(3.21,4.49,.75,1.46)
    if lod!=2:
        for i in range(-count//2,count//2):
            angle=(i+.5)*2*math.pi/count
            doorway=abs(angle)>2.45
            slot=lod>=0 and min(abs(angle-u) for u in (-.72,0.,.72))<math.pi/count+.002
            for z,h in ([(DECK,5.63),(6.35,7.23)] if slot else [(6.74 if doorway else DECK,7.23)]):
                b.solid(*[[p(k,1.35,z),p(k,1.35,h),p(k,1.03,h),p(k,1.03,z)] for k in (i,i+1)],STONE)
    if lod<0:return
    for i in range(count):
        tri=[p(i,1.55,7.24),p(i+1,1.55,7.24),V((0,1.81,9))]
        b.solid([t-Z*.106 for t in tri],tri,TILE)
        if not lod and i%3==0:
            b.beam(p(i,1.48,7.095),V((0,1.81,8.84)),.106,.116)
            b.beam(p(i,1.4,7.075),p(i+3,1.4,7.075),.143,.124)

def water_post(b,lod):
    # Круглая верста и прямая лестница. Подъём сохраняет прежний шаг по высоте.
    schotten.shell(b,lod,(2.56-.8)/1.25)
    shell=len(b.pts)
    schotten.stair(b,lod,8.33)
    for i,p in enumerate(b.pts):
        p.x*=1.25
        p.y*=1.25
        if i<shell and p.z>7.66:p.z=7.66+(p.z-7.66)*.37
    if lod!=2:
        b.box((-2.28,2.28),(1.24,1.82),(4.55,DECK),BOARD)
    def ring(r,z):
        return [V((r*math.sin(math.pi*i/4+math.pi/8),r*math.cos(math.pi*i/4+math.pi/8),z)) for i in range(8)]
    # Сквозная обвязка над верхом второго марша, наружное плечо на кладке.
    b.age=.37
    if lod!=2:
        corners=ring(2.56,8.65)
        for p,q in zip(corners,corners[1:]+corners[:1]):
            b.beam(p,q,.50,.27)
        if lod<0:return
    else:
        b.solid(ring(2.78,8.56),ring(2.78,8.79),OAK)
    # Забирка за стойками. Низкое окно на каждой грани, кроме тыльного выхода.
    for i,p in enumerate(ring(2.68,8.72)):
        q=ring(2.68,8.72)[(i+1)%8]
        u=(q-p).normalized()
        v=V((-u.y,u.x,0))
        mid=(q+p)*.5
        if v.dot(mid)<0:v=-v
        b.beam(p,p+1.97*Z,.165,.17)
        b.beam(p+1.89*Z,q+1.89*Z,.16,.17)
        # Шиллинг, с. 414. Свет 46 см под верхней обвязкой.
        sill=1.15
        head=1.74
        half=.58 if i==3 else .324
        b.beam(p+sill*Z,q+sill*Z,.19,.12)
        b.beam(p+head*Z,q+head*Z,.162,.14)
        for left,right,z0,z1 in [(-1.,1.,.02,sill),(-1.,-half,sill,head),(half,1.,sill,head)]:
            count=1 if lod else round((right-left)*6)
            width=(right-left)/count
            for j in range(count):
                foot=mid+u*(left+(j+.5)*width)-v*(.057+.035*(j%2))
                b.beam(foot+z0*Z,foot+z1*Z,width+(.0 if lod else .022),.041,BOARD,u)
        for sign in (-1,1):
            t=mid+u*sign*(half+.051)
            b.beam(t+(sill+.06)*Z,t+(head-.07)*Z,.103,.15,OAK,u)
        if lod!=2:b.beam(p*.92+Z*.16,p+Z*.042,.159,.18)
    soffit=len(b.faces)
    b.solid(ring(2.92,10.7),ring(.048,14.2),TILE)
    if lod!=2:
        b.tags[soffit]=(OAK,X,.53)
        b.pieces[soffit]=(.91,.34,0.,0.)
        for p in ring(2.65,10.64):
            b.beam(p,V((0,0,10.64)),.13,.14)
    if not lod:
        for i,p in enumerate(ring(2.94,10.66)):
            q=ring(2.94,10.66)[(i+1)%8]
            b.beam(p,V((0,0,14.16)),.106,.094,TILE)
            for k in range(10):
                u=p.lerp(q,k/10)
                v=p.lerp(q,(k+.985)/10)
                peak=V((0,0,14.245))
                face=[u,v,v.lerp(peak,.08),u.lerp(peak,.08)]
                b.solid(face,[t+.049*Z for t in face],TILE)

def make(n,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    wall_only=n=='KreuzRain'
    if wall_only:n=14
    layout=site(n,wall_only)
    data=rows(n,layout,wall_only)
    tower=None if wall_only else data[0]['asset']
    names=[r['asset'] for r in data if r['kind']=='wall']
    def body(lod):
        if not tower:return
        b=Batch(tower,'Collision' if lod<0 else tower)
        if n==5:water_post(b,lod)
        elif n==10:round_post(b,lod,layout['offset'])
        elif n==11:oriel(b,lod)
        else:rectangle(b,lod,n)
        if n==11 and lod in (0,1):
            from weathering import splash
            splash(b,lod,layout['ground'])
        if lod<0:save_col(b)
        elif n in (5,10):schotten.unwrap(b.finish())
        else:b.finish()
    for lod in range(3):
        level='LOD'+str(lod)
        body(lod)
        for i,(name,path) in enumerate(zip(names,layout['paths'])):
            passes=layout['passages'][name]
            if lod==2:
                far_wall(name,path,layout['ground'],passes)
                continue
            length=data[i+int(bool(tower))]['length_m']
            history=(.61,[length*.27] if i==0 and n in (6,10,7) else [],length*.36,length*.67,.049)
            pts,start,end=path
            curtain(name,pts,layout['ground'],start,end,1810+n*4+i,lod,name,history,passes,bond=True)
        for r in data:
            key=r['asset']
            remap={NEW:OAK,CUT:'Limestone',BOARD:OAK} if key!=tower else {}
            if lod:remap.update({BOARD:OAK,CUT:STONE})
            if lod==2 and (key!=tower or n not in (5,17)):remap.update({OAK:STONE})
            for o in bpy.data.collections[key].objects:
                for slot in o.material_slots:
                    mat=slot.material.name[4:]
                    slot.material=material(remap.get(mat,mat))
            ob=combine(key,'SM_'+key+'_Body_'+level)
            if key!=tower:ob['length_m']=r['length_m']
            move_to(ob,level)
            print(ob.name,len(ob.data.loop_triangles),len(set(ob.data.materials)))
    body(-1)
    wall_collision(layout,names,save_col)
    if tower:
        origin=bpy.data.objects.new('Origin_'+tower,None)
        bpy.context.scene.collection.objects.link(origin)
        origin.matrix_world=frame((0,-DATA[n][2]/2,0))
        for ob in list(bpy.context.scene.objects):
            if ob.name=='COL_'+tower or ob.name.startswith('SM_'+tower+'_'):
                ob.parent=origin
                ob.matrix_parent_inverse=origin.matrix_world.inverted()
    for key in [r['asset'] for r in data]:bpy.data.collections.remove(bpy.data.collections[key])
    for key in ('Collision','LOD1','LOD2'):
        col=bpy.data.collections[key]
        col.hide_viewport=col.hide_render=True
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    tower=tower or 'KreuzRain'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(tower+'.blend')),compress=True)
    (out/(tower.lower()+'.json')).write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':
    dest,*numbers=sys.argv[sys.argv.index('--')+1:]
    out=Path(dest).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    for number in numbers:make(number if number=='KreuzRain' else int(number),out)
