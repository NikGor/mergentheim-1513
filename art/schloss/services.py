"""Деревянные службы 1 и 3. Оси вдоль двора, глубина и затирка из профиля Б."""
import csv
import json
from pathlib import Path
import sys
import numpy as np
from shapely import box, Polygon

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"art/buergerhaeuser/relief"))
from section import Plane, Frame, wall, OAK, STONE, TILE, BOARD, IRON, LIME, X, Y, Z, peg, door, base, d
from finish import Timber
from bays import opening
from merchant import winch


def place(m,i):
    key=f"wirtschaft-{i}"
    p=np.asarray(m.C[key]["outline"])[[3,2,1,0] if i==1 else [0,3,2,1]]
    a,b,c,e=p
    u=m.unit(b-a)
    origin=(a+b)/2
    floor=m.GROUND.height(origin)
    m.frame(f"schloss_barn_{i}",f"SchlossBarn{i}","complex",[key],origin,
            [u[1],-u[0]],floor,oak_finish="silver_grey" if i==1 else "natural",house_tone=.25)
    q=m.local(p)
    h=(5.06 if i==1 else 5.71)+m.GROUND.height((e+c)*.5)-floor
    m.prism("Rubble",q,-2.8,h,"3")
    return q,h


class Stock(Timber):
    """На среднем плане за частоколом остаётся затенённый объём."""
    def face(self,name,mat,points,grain,edge=None,tone=None):
        if self.lod==1 and name.endswith("shade"):
            mat="Dark"
        super().face(name,mat,points,grain,edge,tone)


def shutters(p,a,b,height,patched=False,upper=False):
    first=len(p.mesh.faces)
    door(p,a,b,height,double=True,workshop=patched,step=.059)
    if upper:
        # На щипце вместо порога обвязка. Низ дальней створки на ней же.
        p.mesh.faces[first:]=[face for face in p.mesh.faces[first:] if face[1]!=STONE]
        if p.lod==2:
            for face in p.mesh.faces[first:]:
                v=face[2]
                z=(v-p.o)@Z
                v[z<.147,2]=p.o[2]+.147
    if p.lod==1:
        # Силуэты тех же петель из узла door, без колец, шляпок и отдельных досок.
        fine=Timber(0,p.mesh.seed)
        q=Plane(fine,p.name,p.o,p.u)
        door(q,a,b,height,double=True,step=.059)
        for part,mat,v,grain,*_ in fine.faces:
            if mat==IRON and np.ptp(v@p.u)>.21 and np.ptp(v@p.depth)<.00001:
                p.mesh.face("hinge",IRON,v,grain)


def close(f):
    # Изнутри до самого стыка видна изнанка каждого бруса и поля по отдельности.
    if not f.plane.lod:
        f.plane.keep_back=("",)
        f.close("B")
    else:
        f.close()


class Shed:
    def __init__(self,m,i):
        self.i=i
        self.old=i==1
        self.q,self.h=place(m,i)
        self.origin=m.origin.copy()
        self.basis=m.basis.copy()
        self.floor=m.ROWS[-1]["origin"][2]
        self.land=m.GROUND
        self.r=self.q[1,0]
        self.depth=self.q[2:,1].mean()
        self.id=f"schloss_barn_{i}"
        self.asset=f"SchlossBarn{i}"
        self.z=.80 if self.old else .56
        self.head=self.h-.21
        self.gates=[(-17.65,3.54),(-1.32,3.78),(16.4,3.42)] if self.old else [(-3.13,3.76)]
        self.ground={x:m.GROUND.height(m.origin+x*m.basis[0])-m.ROWS[-1]["origin"][2] for x,_ in self.gates}
        self.probes={}
        self.pairs=[]

    def stock(self,lod):
        m=self.m=Stock(lod,self.id)
        m.broad=True
        m.clean_cut=True
        m.joinery=1.17 if self.old else 1.14
        m.lime_age=.73 if self.old else .57
        m.rain=[]
        m.part="Court"
        return Plane(m,"front")

    def sole(self,p,a,b):
        q=Plane(self.m,p.name,p.point(0,self.z-.36,0),p.u)
        base(q,a,b)
        if p.lod<2:
            p.block("plate",OAK,a,b,self.z,self.z+.19,d("plate"),.2,bevel=.004)
        else:
            p.block("plate",OAK,a,b,self.z,self.z+.19,0,None)

    def passage(self,p,x,width):
        self.m.part=f"Gate{x}"
        a,b=x-width/2,x+width/2
        grade=self.ground[x]
        hi=grade+(3.42 if self.old else 3.71)
        end=.20 if p.lod<2 else None
        for sign,t in [(-1,a),(1,b)]:
            l,r=sorted([t,t+sign*.225])
            p.block("stone"+str(x),STONE if p.lod<2 else OAK,l,r,-1.62,grade+.18,d("plinth") if end else 0,end)
            p.block("jamb"+str(x),OAK,l,r,grade+.18,self.head,d("jamb") if end else 0,end,grain=(0,1),bevel=.004)
            peg(p,(l+r)/2,hi+.119,d("jamb"))
        p.block("header",OAK,a,b,hi,hi+.238,d("jamb") if end else 0,end,bevel=.004)
        q=Plane(self.m,"front",p.point(0,grade,0),p.u)
        shutters(q,a,b,hi-grade,self.old and x< -5)
        f=Frame(wall(p),box(a,hi+.238,b,self.head))
        f.beam("stud_gate",x-.068,x+.068,hi+.238,self.head,True)
        close(f)
        if not p.lod:
            for sign in (-1,1):
                self.pairs.append(["gate",x+sign*(width/2+.108),x+sign*.418,grade+1.66,.35,"+Z"])
            self.probes.update(jamb=[a-.1,grade+1.32],gate=[x+.418,grade+1.66],
                               stop=[a+.012,grade+1.66],threshold=[x-.25,grade+.101],
                               stud=[x,hi+.372])
        self.m.part="Court"
        return a-.225,b+.225

    def bay(self,p,a,b,style,key):
        """Пролёт между стойками. Парные врезки по обеим кромкам, без общей подкладки."""
        low,high=self.z+.19,self.head
        f=Frame(wall(Plane(self.m,key,p.point(0,0,0),p.u)),box(a,low,b,high))
        if style=='vent':
            mid=(a+b)/2
            w=.884 if self.old else .789
            z=low+(high-low)*.44
            top=z+(.79 if self.old else .86)
            l,r=mid-w/2,mid+w/2
            f.beam("rail_bed",a,b,z-.152,z)
            f.beam("rail_head",l-.114,r+.114,top,top+.128)
            f.beam("stud_l",l-.114,l,z,top,True)
            f.beam("stud_r",r,r+.114,z,top,True)
            f.beam("air",l,r,z,top,mat=None)
            opening(p,key,(mid,w,"vent",0),z,top,"store")
            if not p.lod and p.name=="front":
                bar=l+w/round(w/.295)
                self.pairs.append(["grid",l+.033,bar,z+.29,.35,"+Z"])
                self.probes.update(bar=[bar,z+.29],frame=[l+.033,z+.34],sill=[mid,z+.031],
                                   rail=[mid,z-.077])
                self.m.rain.extend([(x,z-.14,.54,.144) for x in (l,r)])
        else:
            z=low+(high-low)*.415
            f.beam("rail_mid",a,b,z-.073,z+.073)
            if style:
                first,last=(a,b) if style==1 else (b,a)
                start=low+.195
                stop=high-.262
                kind="lap" if self.old else "tenon"
                f.brace(kind+"_knee",box(a,low,b,high),(first,start),(last,stop),.187)
                f.cross(kind+"_knee","rail_mid")
                if not p.lod and p.name=="front":
                    self.probes[kind]=[first+.69*(last-first),start+.69*(stop-start)]
        close(f)
        if not p.lod and p.name=="front" and "edge" not in self.probes:
            self.probes.update(edge=[a+.002,low+.427],core=[a+.087,low+.681],
                               plate=[a+.274,self.z+.091],foot=[a+.282,self.z-.266],
                               plinth=[a+.282,self.z-.088])

    def post(self,p,x):
        p.block("post_"+str(x),OAK,x-.1,x+.1,self.z+.19,self.head,0,.2 if p.lod<2 else None,
                grain=(0,1),bevel=.004)
        if not p.lod and p.name=="front":
            peg(p,x,self.head-.097)
            peg(p,x,self.z+.28)
            self.probes.update(post=[x,1.64],upper=[x,self.head-.55])

    def write(self,folder,lod):
        path=folder/f"{self.asset}{lod}.npz"
        m=self.m
        m.save(path,m.weather)
        with np.load(path) as src:
            data=dict(src)
        # Середина, затирка и возврат пользуются одной метрической проекцией.
        data["mat"][data["mat"]==LIME]="Clay"
        # Доски с потемневшими кромками. На каждом полотне своя фаза карты.
        wood=data["mat"]==BOARD
        t=data["Piece"][wood,0,0]
        data["Piece"][wood,:,0]=np.clip(.95+1.53*(t-.959),.69,1.23)[:,None]
        # Лицо ближайшего камня, не шов. Те же координаты обмеряет средний уровень.
        if not lod:
            self.stones={}
            for role in ("foot","plinth"):
                target=np.array(self.probes[role])
                pts=data["xyz"][data["mat"]==STONE]
                centres=pts[(np.abs(pts[:,:,1]-d(role))<.011).all(axis=1)].mean(axis=1)[:,[0,2]]
                self.stones[role]=centres[np.argsort(np.linalg.norm(centres-target,axis=1))]
        # Привязка всех четырёх углов. Между торцами глубина плавно меняется.
        v=data["xyz"]
        x,y,z=v.transpose(2,0,1)
        l=(x+self.r)/(2*self.r)
        fraction=y/self.depth
        v[:,:,0]+=fraction*((1-l)*(self.q[3,0]+self.r)+l*(self.q[2,0]-self.r))
        v[:,:,1]=fraction*((1-l)*self.q[3,1]+l*self.q[2,1])
        if self.old:
            # Нулевая осадка на обвязке. Сквозные стойки и запилы не разъезжаются,
            # в середине пролёта провисает только конёк и поле ската.
            sag=-.124*np.exp(-((x+10.11)/6.43)**2)-.078*np.exp(-((x-11.81)/5.06)**2)
            v[:,:,2]+=sag*np.clip((z-self.h)/5.68,0,1)*1.48
        if not lod:
            self.margin(data)
            # Лучи обмера не читают альфа-канал. Берём ближайшее открытое
            # лицо камня в том же ряду вне проекции любых карточек перед ним.
            cards=data["xyz"][data["mat"]=="Foliage"]
            cards=cards[cards[:,:,1].min(axis=1)<0][:,:,[0,2]]
            low,high=cards.min(axis=1)-.004,cards.max(axis=1)+.004
            for role,centres in self.stones.items():
                pt=next(c for c in centres if not ((c>=low)&(c<=high)).all(axis=1).any())
                self.probes[role]=pt.tolist()
        np.savez_compressed(path,**data)
        if not lod:
            (folder/f"{self.id}.json").write_text(json.dumps(dict(id=self.id,asset=self.asset,
                    jetty=0,relief=self.probes),indent=2)+"\n")
            with (folder/f"{self.id}.csv").open("w") as out:
                rows=csv.writer(out)
                rows.writerow("asset alias role post_x x y z_start side".split())
                rows.writerows([self.asset,self.id,*pair] for pair in self.pairs)

    def margin(self,data):
        """Редкие куртины между воротами. Корни на поверхности двора, метки июля на карточку."""
        rng=np.random.default_rng(728+self.i)
        cards=[]
        for a,b in zip(self.q,np.roll(self.q,-1,axis=0)):
            length=np.linalg.norm(b-a)
            along=(b-a)/length
            outward=along[::-1]*[1,-1]
            for t in rng.uniform(.26,length-.26,round(length*2.52)):
                base=a+t*along
                if base[1]<.01 and any(abs(base[0]-x)<w*.5+.68 for x,w in self.gates):
                    continue
                if np.sin(t*1.66)+rng.normal()<-.27:
                    continue
                for j in range(rng.integers(2,7)):
                    xy=base+along*rng.uniform(-.27,.28)+outward*rng.uniform(.25,.87)
                    z=self.land.height(self.origin+xy@self.basis)-self.floor
                    centre=np.r_[xy,z]
                    phi=rng.uniform(-.72,.72)+np.arctan2(*along[::-1])
                    size=rng.uniform(.27,.59)
                    side=np.array([np.cos(phi),np.sin(phi),0])*size*.55
                    up=centre+np.r_[outward*size*.26,size*.83]
                    root=centre-Z*.092
                    cards.append(([root-side,root+side,up+side,up-side],rng.choice([7,12,12,13,12,15])))
        v,cells=map(np.array,zip(*cards))
        x,y,z=v[:,:2].mean(1).T
        patch=.14*np.sin(1.33*x+.76*y)+.09*np.cos(2.91*y)
        uv=np.tile(np.array([[16,1],[48,1],[48,63],[16,63]],float),(len(v),1,1))
        uv[cells==15,:,0]=[1,63,63,1]
        uv=uv/256+np.column_stack([cells%4*.25,.75-cells//4*.25])[:,None]
        tag=np.column_stack([.93+patch,4+np.clip(.76+patch,.01,.96)])
        ids=np.array([[0,1,2],[0,2,3]])
        for key,source in (("xyz",v),("Metres",uv),("Piece",np.repeat(tag[:,None],4,axis=1)),
                           ("Wear",np.tile([.03,0.,.04,.42],(len(v),4,1)))):
            data[key]=np.vstack([data[key],source[:,ids].reshape(-1,3,source.shape[-1]).astype("f")])
        data["mat"]=np.concatenate([data["mat"],np.full(len(v)*2,"Foliage")])
        data["part"]=np.concatenate([data["part"],np.full(len(v)*2,"Skirt")])

    def facade(self,p,front):
        r=self.r
        self.post(p,-r+.1)
        self.post(p,r-.1)
        gaps=[]
        left=-r
        if front:
            for x,width in self.gates:
                a,b=self.passage(p,x,width)
                gaps.append((left,a))
                left=b
        gaps.append((left,r))
        for j,(a,b) in enumerate(gaps):
            self.sole(p,a,b)
            a+=.2 if a==-r else 0
            b-=.2 if b==r else 0
            count=round((b-a)/(3.04 if front else 3.17))
            axes=np.linspace(a-.1,b+.1,count+1)
            axes[1:-1]+=.14*np.sin(1.63*np.arange(1,count)+j)
            for x in axes[1:-1]:
                self.post(p,x)
            for k,(u,v) in enumerate(zip(axes,axes[1:])):
                key=f"{p.name}_{j}_{k}"
                if front:
                    style=("vent" if k%3==1 else 1 if k%3==0 else -1)
                    if j%2==1 and k==count-1 and count>3:
                        style="vent"
                else:
                    style=(1 if k%4==0 else -1 if k%4==3 else "vent" if k%5==1 else 0)
                self.bay(p,u+.10,v-.10,style,key)
        self.tie(p,-r,r)

    def tie(self,p,l,r):
        # Короткие обвязки между щеками угловых стоек.
        p.block("plate_top",OAK,l,r,self.head,self.h,d("plate"),.2,bevel=.004)
        if p.lod<2 and p.name in ("front","rear"):
            # Забирка за верхней обвязкой до испода ската закрывает просвет изнутри.
            from section import cut
            slope=11.36/self.depth
            cut(p,"packing",l,r,[(.023,self.h),(.20,self.h),(.20,self.h+.20*slope),
                                 (.023,self.h+.023*slope)],OAK)

    def endwall(self,p,loading):
        half=self.depth*.5
        a,b=-half+.2,half-.2
        # На дальнем уровне продольные стойки и цоколь теряют толщину.
        # Торец доходит до угла и сохраняет боковую пласть каждой стойки.
        if p.lod==2:
            self.sole(p,-half,half)
            for x in (a-.1,b+.1):
                self.post(p,x)
        else:
            self.sole(p,a,b)
        self.tie(p,a,b)
        # За углом продолжается боковая пласть стойки продольной рамы.
        for x in (-1.01,1.01):
            self.post(p,x)
        self.bay(p,a,-1.11,1,p.name+"L")
        self.bay(p,1.11,b,-1,p.name+"R")
        self.bay(p,-.91,.91,0 if loading else "vent",p.name+"M")
        cap=self.h+5.68
        f=Frame(wall(p),Polygon([(-half,self.h),(half,self.h),(0,cap)]))
        if loading:
            # Щёки загрузочной двери продолжают оси нижних стоек.
            lo=self.h+.19
            top=lo+2.106
            for sign in (-1,1):
                x=sign*1.01
                f.beam("jamb_s"+str(sign),x-.1,x+.1,self.h,cap,True)
                l,r=sorted([.075*sign,.91*sign])
                f.beam("plate_b"+str(sign),l,r,top+.223,top+.383)
            f.beam("plate_base",-.91,.91,self.h,lo)
            f.beam("leaf",-.91,.91,lo,top,mat=None)
            f.beam("jamb_lint",-.91,.91,top,top+.223)
            f.beam("bearing",-.075,.075,top+.223,top+.383,mat=None)
            f.beam("post_peak",-.08,.08,top+.383,cap,True)
            if p.lod==2:
                p.block("bearing",OAK,-.075,.075,top+.223,top+.383,0,None)
            else:
                full=Plane(self.m,p.name,p.o,p.u)
                full.lod=0
                winch(full,0,top+.237)
            # У ворот сенника деревянная обвязка вместо ступени.
            q=Plane(self.m,p.name+"loft",p.point(0,lo-.147,0),p.u)
            shutters(q,-.91,.91,top-lo+.147,upper=True)
            if not p.lod:
                # На косом торце проверяем обе створки со стороны щипца.
                sg=-1 if p.u[1]<0 else 1
                for sign in (-1,1):
                    self.pairs.append(["gate",sg*half+sign*1.01,sg*half+sign*.308,
                                       lo+.71,self.r+.49,"-X" if sg==-1 else "+X"])
        else:
            f.beam("post_peak",-.09,.09,self.h,cap,True)
        start=1.11 if loading else .09
        for sign in (-1,1):
            l,r=sorted([sign*start,sign*half])
            mid=self.h+1.79
            f.beam("rail_side"+str(sign),l,r,mid,mid+.153)
            end=(sign*start,mid-.095)
            f.brace("tenon_side"+str(sign),box(l,self.h,r,mid),(sign*(half-.35),self.h),end,.151)
        close(f)

    def roof(self):
        # Как у burg.roof, низ сплошной, у свесов видна пласть дерева.
        # Оба ската идут к одной линии конька, под ними полноценные щипцы.
        m=self.m
        r=self.r+.34
        depth=self.depth
        pitch=5.68/(depth*.5)
        for side in (1,-1):
            edge=0 if side==1 else depth
            def point(x,t):
                return np.array([x,edge+side*t,self.h+pitch*t])
            left,right=-r*side,r*side
            span=depth*.5
            n=round(r*2/1.26) if not m.lod else round(r*2/3.5) if m.lod==1 else 4
            cuts=np.linspace(left,right,n+1)
            for j,(x,u) in enumerate(zip(cuts,cuts[1:])):
                high=span
                low=-.394
                verts=np.array([point(x,low),point(u,low),point(u,high),point(x,high)])
                m.face("soffit",OAK,verts[::-1],X*side,tone=.77)
                skin=verts+.139*Z
                # Ремонт на старой кровле следует рядам. Перебранные плитки
                # лежат в плоскости соседних, меняется только обжиг и износ.
                if self.old and m.lod<2:
                    rows=18 if m.lod==0 else 9
                    steps=np.linspace(low,high,rows+1)
                    for k,(a,b) in enumerate(zip(steps,steps[1:])):
                        y=(a+b)*.5
                        t=(x+u)*.5
                        # Края ремонта уступами сходят на старые ряды.
                        offset=t+.52*np.cos(4*y)
                        wear=min((offset/2.63)**2+((y-1.74)/.94)**2,
                                 ((t-15.15)/1.62)**2+((y-3.13)/.54)**2)
                        patch=side==1 and wear<1.17+.28*np.sin(7*t+13*y)
                        tone=1.145+.085*np.sin(2*t-4*y) if patch else .78+.058*np.cos(.85*t+.4*y)
                        tile=np.array([point(x,a),point(u,a),point(u,b),point(x,b)])+.139*Z
                        m.face("field",TILE,tile,side*X,tone=tone)
                else:
                    m.face("field",TILE,skin,side*X,tone=.83 if self.old else 1.08)
                for k in [0]+([1] if j==n-1 else [])+([3] if j==0 else []):
                    i=(k+1)%4
                    m.face("fold",TILE,[verts[k],verts[i],skin[i],skin[k]],side*X)
                if m.lod==2:
                    continue
                # Коньковый ряд закрывает верхние кромки обоих скатов.
                if side==1:
                    q=Plane(m,"ridge",(0,depth/2,self.h+5.68),X)
                    q.block("cap",TILE,x,u,.036,.245,-.133,.133,bevel=.044)
            if m.lod<2:
                for x in (-r+.077,r-.077):
                    o=Plane(m,"verge",(x,edge,self.h),side*Y)
                    o.solid("barge",OAK,Polygon([(-.394,-.394*pitch), (span,5.68),
                        (span,5.68-.156),(-.394,-.394*pitch-.156)]),-.057,.057,(1,pitch),bevel=.004)
            if m.lod==0:
                for x in np.linspace(-self.r+.14,self.r-.14,round(2*self.r/.84)):
                    heel=Plane(m,"heel",(x,edge,self.h),side*Y)
                    heel.solid("seat",OAK,Polygon([(-.35,-.35*pitch), (0,0),(0,-.153),
                               (-.35,-.35*pitch-.153)]),-.078,.078,(1,pitch),bevel=.004)

    def level(self,folder,lod):
        front=self.stock(lod)
        self.facade(front,True)
        self.facade(Plane(self.m,"rear",(0,self.depth,0),-X),False)
        for sign in (-1,1):
            plane=Plane(self.m,"left" if sign==-1 else "right",(sign*self.r,self.depth/2,0),sign*Y)
            self.endwall(plane,self.old or sign==-1)
        self.m.part="Roof"
        self.roof()
        self.write(folder,lod)


def build(m,i,folder):
    shed=Shed(m,i)
    for lod in range(3):
        shed.level(folder,lod)


def approaches():
    """Корпус воза с запасом на выступ камня цоколя."""
    import shapely as sh
    import plan1513 as p
    from yard_form import roads
    spec=p.R["cart"]
    service=[p.G[f"wirtschaft-{i}"].buffer(.11,join_style="mitre") for i in (1,3)]
    for k,line in enumerate(roads()):
        steps=np.linspace(0,line.length,int(np.ceil(line.length/.05))+1)
        def at(offset):
            return sh.get_coordinates(sh.line_interpolate_point(line,np.clip(steps+offset,0,line.length)))
        axis=p.unit(at(.5*spec["chord"])-at(-.5*spec["chord"]))
        a=axis*spec["length"]*.5
        b=axis[:,::-1]*[-1,1]*spec["width"]*.5
        carts=sh.polygons(np.stack([-a-b,a-b,a+b,-a+b],axis=1)+at(0)[:,None,:])
        distance=min(sh.distance(carts,part).min() for part in service)
        print("У деревянных служб",["город","поле","сено"][k],len(carts),round(distance,3))
        assert distance>.1
