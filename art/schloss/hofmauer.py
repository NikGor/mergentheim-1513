"""Внешний двор, лист 66. По одной прямой L60 на коллизию и три уровня."""
from pathlib import Path
import json
import sys
import numpy as np
from feldmauer import coping, gate_bed
from castle_age import COURSES, passport

IDS=tuple(COURSES)
# Точки по длине прясла. У X=71 старый подпор, у X=32 срыв покрытия.
PIER=71.
LOSS=32.
FALL=np.array([[-4.21,0],[-3.59,-.048],[-3.32,-.34],[-2.85,-.41],[-2.70,-.83],
               [-2.32,-.77],[-2.10,-1.16],[-1.40,-1.03],[-1.29,-1.28],[-.44,-1.24],
               [-.26,-1.54],[.47,-1.57],[.77,-1.56],[.85,-1.21],[1.04,-1.17],
               [1.32,-1.29],[1.95,-1.12],[2.12,-.78],[2.50,-.64],[2.84,-.63],
               [3.15,-.51],[3.55,-.49],[3.88,-.34],[4.67,-.29],[4.81,-.12],[5.41,0]])
FALL[:,0]+=LOSS


# Обе постели соседних прясел листа 65 продолжаются без ступени.
def start_height(m,west):
    row=m.C["schlossmauer" if west else "schlossmauer-ost-sued"]["path"]
    a,b=row[-2:] if west else row[:2]
    d=np.linalg.norm(np.subtract(b,a))
    return m.GROUND.height(m.C["schloss-east"]["axis"][0])+gate_bed(west,d)


def line(m,west):
    from stadtaufbau.geometry import wall_axes
    pts=np.array(wall_axes()["SM_Schlossmauer" if west else "SM_Schlossmauer_Ost_Sued"].coords)
    u=np.array([m.unit(b-a) for a,b in zip(pts,pts[1:])])
    n=np.column_stack([u[:,1],-u[:,0]])
    turns=[m.unit(a+b) for a,b in zip(n,n[1:])]
    if west:
        # Начало внутри городской кладки. Конец по усу FeldWest.
        return pts[:-1],np.array([n[0],*turns]),[4.89,5.04,4.76,4.39,3.04,start_height(m,True)]
    # Юг заканчивается ровно на уже построенном AueRain.
    rows=json.loads((m.ROOT/"art/stadtbefestigung/luecken.json").read_text())
    rain=next(r for r in rows if r["id"]=="curtain_auerain")
    pts[-2]=rain["path"][0]
    return pts[1:-1],np.array([*turns[:-1],rain["cuts"][0]]),[start_height(m,False),3.37,4.29,5.58,6.324]


def facing(m,lod,side,top,length,joints,broken,seed):
    # Перевязка на границе очередей. Ступени в плане фасада, расшивка
    # утоплена в само тело стены. Новая порция камня получает свой разворот.
    z=np.array({"0":[-1.6,-.12,.17,.48,.76,1.05,1.43,1.76,2.1,2.48,2.86,3.17,3.55,3.93,4.29,4.59,5.2],
                "1":[-1.6,.02,.66,1.64,3.19,4.46,5.2],"2":[-1.6,5.2]}[lod])
    # Верхние ряды сходят к обрыву, нижние идут сплошь.
    rng=np.random.default_rng(seed)
    offsets=[np.zeros_like(z)]
    for joint in joints:
        offsets.append(rng.uniform(-.135,.135,len(z)))
    offsets.append(np.zeros_like(z))
    cuts=[0.,*joints,length]
    for k,(a,b) in enumerate(zip(cuts,cuts[1:])):
        step={"0":.684,"1":1.48,"2":3.92}[lod]
        xs=np.linspace(a,b,1+max(2,round((b-a)/step)))
        if broken and a<FALL[0,0]<b:
            xs=np.r_[xs[xs<FALL[0,0]-.33],FALL[:,0],xs[xs>FALL[-1,0]+.33]]
        if lod=="0":
            if k: xs=np.insert(xs,1,a+.054)
            if k<len(joints): xs=np.insert(xs,-1,b-.054)
        x,h=np.meshgrid(xs,z)
        x+=np.clip(1.-(x-a-.064)/.71,0,1)*offsets[k][:,None]
        x+=np.clip(1.-(b-x-.064)/.71,0,1)*offsets[k+1][:,None]
        h+=np.clip((h-.7)/4.5,0.,1.)*(top(x)+.046-5.2)
        amp=np.clip((np.minimum(x,length-x)-.85)*1.6,0,1)
        pad=.073*np.clip((.83-h)*1.58,0,1)
        y=.626+amp*(pad+.014*np.cos(3.21*x+h)*np.sin(2.2*h)+.025*np.sin(.29*x+h*.74))
        if k: y[:,0]-=.036
        if k<len(joints): y[:,-1]-=.036
        if broken:
            y[-1]=.626
        vertices=np.stack([x,y*side,h],axis=2).reshape(-1,3)
        idx=np.arange(x.size).reshape(x.shape)
        faces=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],axis=2).reshape(-1,4)
        if side>0: faces=faces[:,::-1]
        m.add("Rubble",vertices,faces.tolist(),lod,f"skin/lot/{seed}/{k}")


def support(m,lod):
    # Контрфорс входит в старую стену. Лицевой скос, два водосброса и
    # каменный башмак. Верх наклонён от стены к носку.
    def layer(width,depth,h,drop=0.,bevel=.054):
        d=-depth
        return [[PIER+x,y,h-drop*(-y-.5)/(depth-.5)] for x,y in
                ((-width,-.5),(-width,d+bevel),(-width+bevel,d),(width-bevel,d),(width,d+bevel),(width,-.5))]
    if lod=="2":
        m.loft("Rubble",layer(.81,2.02,-.35),layer(.51,1.03,4.01,.31),lod)
        return
    # Оба яруса сложены от башмака до отлива. Угловой камень занимает
    # торец и заходит на боковую грань. Под ним нет дублирующей стены.
    def tier(lo,hi,width,upper,depth,recess,count):
        def profile(z):
            f=(z-lo)/(hi-lo)
            return width+f*(upper-width),depth+f*(recess-depth)
        if lod=="1":
            m.loft("Rubble",layer(width,depth,lo),layer(upper,recess,hi),lod)
            return
        edges=np.linspace(lo,hi,count+1)
        for i,(l,r) in enumerate(zip(edges,edges[1:])):
            split=[width-(.329 if (i+j)%2 else .21) for j in range(2)]
            def course(z):
                w,d=profile(z)
                return [[PIER+x,y,z] for x,y in
                        ((-w,-.48),(-w,-d+.299),(-split[0],-d+.299),(-split[0],-d),
                         (split[1],-d),(split[1],-d+.299),(w,-d+.299),(w,-.48))]
            m.loft("Rubble",course(l),course(r),lod,"pier")
            for side,line in zip((-1,1),split):
                def corner(z,bevel):
                    w,d=profile(z)
                    w+=.018-bevel
                    d+=.015-bevel
                    return [[PIER+side*x,y,z] for x,y in
                            ((line,-d), (w-.042,-d),(w,-d+.042),(w,-d+.336),(line,-d+.336))]
                # Между полными рядами остаётся косая полоса раствора.
                steps=[(l,.014),(l+.017,0.),(r-.021,0.),(r,.014)]
                for (z,w),(v,t) in zip(steps,steps[1:]):
                    m.loft("Limestone",corner(z,w),corner(v,t),lod,"pier")
    m.loft("Rubble",layer(.81,2.04,-.54),layer(.79,2.,.57),lod,"pier")
    m.loft("Limestone",layer(.82,2.06,.53),layer(.718,1.92,.76,.045),lod,"pier")
    tier(.695,2.14,.704,.665,1.88,1.66,5)
    m.loft("Limestone",layer(.704,1.721,2.13),layer(.588,1.45,2.46,.16),lod,"pier")
    tier(2.298,3.407,.558,.512,1.423,1.166,4)
    m.loft("Rubble",layer(.512,1.166,3.382),layer(.512,1.166,3.908,.497),lod,"pier")
    m.loft("Limestone",layer(.58,1.244,3.873,.545),layer(.556,1.212,4.095,.531),lod,"pier")


def stone(m,rng,lod,base,span,drop,tag):
    """Расколотый бут. Рваный нижний пояс под раствором, сверху сбитая грань."""
    a=np.linspace(0.,2*np.pi,8,endpoint=False)+rng.uniform(-.26,.26,8)
    xy=np.column_stack((np.cos(a),np.sin(a)))*span*rng.uniform(.78,1.21,(8,1))
    tip=xy.mean(0)+rng.uniform(-.24,.24,2)*span
    pts=[]
    for f,h in ((.93,-.117),(1.,drop*.46),(.63,drop)):
        for u,v in xy*f+tip*(1-f):
            pts.append([u,v,h+rng.uniform(-.039,.044)])
    faces=[[i+8*j,(i+1)%8+8*j,(i+1)%8+8*j+8,i+8*j+8] for j in (0,1) for i in range(8)]
    faces.extend([list(range(8)),list(range(16,24))])
    m.add("Limestone" if rng.random()<.66 else "Rubble",np.array(pts)+base,faces,lod,tag)


def debris(m,lod,top):
    # Ломаное сечение покрыто мелкими камнями без прямой поперечной постели.
    rng=np.random.default_rng(1504)
    for (a,_),(b,_) in zip(FALL,FALL[1:]):
        p=[[x,y,top(x)+z] for x in (a,b) for y,z in
           ((-.60,-.18),(.60,-.18),(.626,.046),(-.626,.046))]
        m.loft("Rubble",p[:4],p[4:],lod,"chip")
        if lod=="2" or b-a<.16: continue
        if lod=="1":
            stone(m,rng,lod,[(a+b)/2,0.,top((a+b)/2)],[(b-a)*.64,.613],.187,"chip")
            continue
        for y in np.linspace(-.492,.49,4)+rng.uniform(-.054,.054,4):
            x=rng.uniform(a+.059,b-.053)
            stone(m,rng,lod,[x,y,top(x)],[(b-a)*rng.uniform(.43,.88),rng.uniform(.164,.236)],
                  rng.uniform(.114,.287),"chip")
    if lod!="0":return
    for _ in range(75):
        x=rng.uniform(*FALL[[0,-1],0])
        y=rng.uniform(-.56,.56)
        stone(m,rng,lod,[x,y,top(x)+.043],[.137,.087],rng.uniform(.07,.178),"chip")
    for i in range(41):
        x=rng.normal(LOSS+.41,1.04)
        y=-.82-rng.exponential(.33)
        radius=rng.uniform(.052,.198)
        stone(m,rng,lod,[x,y,-.024],[radius*1.35,radius],radius,"chip")



def growth(m,index,length):
    from feldtor import verge
    rng=np.random.default_rng(1520+index)
    points=[]
    for side in (-1,1):
        for c in rng.uniform(.98,length-.98,round(length*.46)):
            for x in rng.normal(c,.74,12):
                if .86<x<length-.86 and not (index==3 and side<0 and abs(x-PIER)<.91):
                    points.append((x,side*(.713+rng.exponential(.182))))
    if index==3:
        for side in (-1,1):
            points.extend((PIER+side*(1.+rng.exponential(.231)),-rng.uniform(.77,2.19)) for _ in range(25))
    verge(m,points,1612+index,.99)
    if index!=5:return
    # Несколько отдельных куртин крапивы поперёк светлого осыпавшегося бута.
    for cx,cy,r in ((-1.42,-.95,.49),(.69,-1.23,.57),(2.07,-.88,.41),(.2,.94,.68)):
        for _ in range(24):
            x=LOSS+cx+rng.normal(0.,r*.62)
            y=np.sign(cy)*max(.78,abs(cy)+rng.normal(0.,.218))
            z=m.GROUND.height(m.origin+np.array([x,y])@m.basis)-m.ROWS[-1]["origin"][2]
            height=rng.uniform(.49,.97)*np.clip(1.21-abs(x-LOSS-cx)*.44,.44,1.)
            cell=rng.choice([15,15,15,15,8,7])
            for a in rng.random()*np.pi+np.arange(3)*np.pi/3:
                d=np.array([np.sin(a),np.cos(a),0.])*height*(.45 if cell!=7 else .24)
                base=np.array([x,y,z-.076])
                leaf=base+[.086*np.cos(a),.04,height]
                m.add("Foliage",[base-d,base+d,leaf+d,leaf-d],[[0,1,2,3]],"0",f"plant/{cell}")


def section(m,index,a,b,cuts,start,end):
    u=m.unit(b-a)
    out=np.array([u[1],-u[0]])
    length=np.linalg.norm(b-a)
    mid=(a+b)*.5
    floor=m.GROUND.height(mid)
    key=IDS[index]
    m.frame(key,"HofRing"+key.rsplit("_",1)[1].title(),"wall",[],a,out,floor,
            origin=[*mid,floor],street=(mid-4*out).tolist(),path=[a.tolist(),b.tolist()],
            cuts=cuts.tolist(),width=1.2,walk_height=None,length_m=length,house_tone=.65)
    shear=(cuts@u)/(cuts@out)
    broken=index==5
    stations=np.linspace(0,length,round(length/3)+1)
    levels=[m.GROUND.height(a+u*x)-floor for x in stations]
    def grade(x):
        return np.interp(x,stations,levels)
    def top(x):
        # Подушка остаётся близкой к горизонту на каждом пролёте.
        f=x/length
        wave=.043*np.cos(.52*x+index)+.03*np.sin(.996*x+index*2)-.08*(1.-np.cos(x*.177))
        height=(1-f)*start+f*end-floor-grade(x)+wave*np.clip(np.minimum(x,length-x)/2.,0,1)
        return height+np.interp(x,*FALL.T) if broken else height
    # Замкнутый COL с понижением по линии обвала. На стыках с соседями
    # концы срезаны по биссектрисе и имеют общие нижние точки.
    xs=[0.,length]
    if broken: xs=[0.,*FALL[:,0],length]
    poly=[(0.,-1.6),(length,-1.6),*((x,top(x)+.09) for x in xs[::-1])]
    m.prism("Rubble",poly,-.6,.6,"3",axis=1)
    if index==3:
        m.loft("Rubble",[[PIER+dx,y,-.4] for dx,y in ((-.79,-2.),(.79,-2.),(.79,-.54),(-.79,-.54))],
               [[PIER+dx,y,3.8] for dx,y in ((-.51,-1.18),(.51,-1.18),(.51,-.54),(-.51,-.54))],"3")
    joints={3:[31.48,69.36],5:[45.26,83.17],7:[27.24]}.get(index,[])
    for lod in "012":
        for side in (-1,1):
            facing(m,lod,side,top,length,joints,broken,1280+index*2+side)
        for x in (0.,length):
            endcap=[(x,-.626,-1.6),(x,.626,-1.6),(x,.626,top(x)+.046),(x,-.626,top(x)+.046)]
            m.add("Rubble",endcap,[[0,1,2,3] if x else [3,2,1,0]],lod,"skin/end")
        runs=[(0.,FALL[0,0]),(FALL[-1,0],length)] if broken else [(0.,length)]
        for l,r in runs:
            coping(m,lod,l,r,top,lambda x: index==3 and PIER-1.8<x<PIER+2.42)
        if index==3: support(m,lod)
        if broken: debris(m,lod,top)
    growth(m,index,length)
    for part in m.parts:
        mat,points,faces,lods,tag=part
        if tag.startswith("skin/lot/"):
            part[-1]+=f"/{length:.5f}/{levels[0]:.4f}/{levels[-1]:.4f}"
        v=np.asarray(points)
        x,y,z=v.T
        if mat!="Foliage":
            z+=grade(x)
        # Один наклон для всех рядов стыка, включая верх и коллизию.
        x+=y*(shear[0]*np.clip(1.-x/1.53,0,1)+shear[1]*np.clip(1.-(length-x)/1.53,0,1))
        if index==8 and mat!="Foliage" and lods!="3":
            transition=np.clip(1.-(length-x)/2.79,0,1)
            y*=1.-transition*(.121 if mat=="Tile" else .042)
            if mat=="Tile":
                z-=transition*np.clip((z+floor-end-.17)*.81,0,.216)
        x-=length*.5
        points[:]=v.round(7).tolist()


def build(m):
    known={r["id"]:r["status"] for r in json.loads((m.HERE/"city.json").read_text())["items"]}
    index=0
    for west in (True,False):
        path,cuts,heights=line(m,west)
        assert len(path)==len(cuts)==len(heights)
        for i,(a,b) in enumerate(zip(path,path[1:])):
            section(m,index,a,b,cuts[i:i+2],heights[i],heights[i+1])
            row=m.ROWS[-1]
            row["status"]=known.get(row["id"],"trial")
            passport(row)
            index+=1
    assert index==len(IDS)


if __name__=="__main__":
    import layout as m
    w=Path(sys.argv[1])
    build(m)
    data=json.loads((m.HERE/"city.json").read_text())
    rows={r["id"]:r for r in data["items"]}
    rows.update({r["id"]:r for r in m.ROWS})
    data["items"]=list(rows.values())
    (w/"city.json").write_text(json.dumps(data,indent=2)+"\n")
    (w/"geometry.json").write_text(json.dumps(m.GEOM,separators=(",",":")))
