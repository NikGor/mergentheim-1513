"""Два адресных дома. Каменные низы с проёмами и две самостоятельные плотницкие разбивки."""
from math import sin,cos,pi
from infill import fill,rect,through,paired,long_bay
from frame import SITES,knee
from workshop import Shop,axis,OAK,NEW,BOARD,BLOCK,STONE,LIME,TILE,DARK,GLASS,IRON


class House:
    def __init__(self,name):
        self.name=name
        self.cloth = name=="Tuchhaus"
        assert self.cloth or name=="Gewuerz"
        if self.cloth:
            self.plan,self.anchor="markt-4","place__cloth_merchant"
            self.r,self.d,self.age=5.36,16.56,.74
            self.axes=(-5.25,-3.11,-1.06,1.06,3.11,5.25)
            self.rows=(.11,3.77,7.43,11.09,14.14,16.45)
            self.left,self.right=-4.30,-2.36
            self.shop=(1.63,4.46,.93,2.25)
            self.bays=27
        else:
            self.plan,self.anchor="markt-8","place__spicer"
            self.r,self.d,self.age=4.25,18.64,.075
            self.axes=(-4.14,-2.39,-.63,1.14,2.88,4.14)
            self.rows=(.11,3.18,6.25,9.32,12.39,15.46,18.53)
            self.left,self.right=-3.59,-2.19
            self.shop=(-1.20,3.12,.92,2.24)
            self.bays=30
        self.door=(self.left+self.right)/2
        self.ridge=SITES[self.plan][6]
        self.beams=[.11+(self.d-.22)*i/self.bays for i in range(self.bays+1)]
        self.gap=(self.bays//2-3,self.bays//2+4)
        self.x0,self.x1=-self.r+.72,-self.r+2.07
        self.w=2*self.r

    def site(self):
        x,z,a,*_ = SITES[self.plan]
        d=self.d/2
        return dict(id=self.plan,asset=self.name,source="art/rathaus/"+self.name+".blend",kind="complex",replaces=["SM_"+self.plan],
                    status="trial",plot=[x,z],street=[round(x+(d+2)*cos(a),6),round(z+(d+2)*sin(a),6)])

    def pose(self):
        x,z,a,_,_,_,_,h=SITES[self.plan]
        d=(self.d+.108)/2
        return dict(id=self.plan,asset=self.name,x=x+d*cos(a),z=z+d*sin(a),
                    h=h,angle=pi/2-a,tone=.38 if self.cloth else -.81)

    def masonry(self,s):
        r,d=self.r,self.d
        a,b,u,v=self.shop
        # Непрерывная лента под кладкой, без перегородки за входной дверью.
        s.box("street-footing",STONE,-r,r,0,.49,-1.55,0.)
        s.box("north",STONE,r-.45,r,.49,d-.49,-1.55,2.98)
        s.box("south",STONE,-r,-r+.45,.49,d-.49,-1.55,2.98)
        for i,(l,h) in enumerate(((-r,self.left),(self.right,a),(b,r))):
            s.box("pier",STONE,l,h,0,.49,0,2.98)
        s.box("plinth",STONE,a,b,0,.49,0,u)
        s.box("shop-head",OAK,a,b,0,.49,v,v+.32)
        s.box("shop-top",STONE,a,b,0,.49,v+.32,2.98)
        s.box("door-head",BLOCK,self.left,self.right,0,.49,2.58 if self.cloth else 2.42,2.98)
        # Тыльная рабочая дверь смещена от внутреннего прогона.
        s.box("yard-left",STONE,-r,.78,d-.49,d,-1.55,2.98)
        s.box("yard-right",STONE,2.05,r,d-.49,d,-1.55,2.98)
        s.box("yard-beam",OAK,.78,2.05,d-.49,d,2.18,2.98)
        # Для лавки предусмотрены раздельные опоры над стойками, без чёрной дыры в кладке.
        for x in ((3.03,) if self.cloth else (.16,1.67)):
            s.box("muntin",OAK,x-.079,x+.079,.02,.49,u,v)

    def structure(self):
        s=Shop(0,self.age)
        self.masonry(s)
        r,d = self.r,self.d
        for y in self.rows[1:-1]:
            s.box("pad",BLOCK,-.25,.25,y-.25,y+.25,-1.55,.21)
            s.box("oak-post",OAK,-.148,.148,y-.148,y+.148,.21,2.69)
        s.box("girder",OAK,-.172,.172,.49,d-.49,2.69,2.98)
        for k,bottom in enumerate((3.2,6.,8.8)):
            # Нижний и второй пролёт для подъёма. Свободный чердак обслуживает щипцовый люк.
            for j,y in enumerate(self.beams):
                reach=r-.22 if k==1 and self.cloth else r
                spans = [(-reach,reach)]
                if k<2 and self.gap[0]<j<self.gap[1]:
                    spans=[(-reach,self.x0-.15),(self.x1+.15,reach)]
                for l,h in spans:
                    s.box("tie" if k==2 else "joist",OAK,l,h,y-.09,y+.09,bottom-.22,bottom)
            if k==2:
                break
            for x in (self.x0-.15,self.x1):
                s.box("trimmer",OAK,x,x+.15,self.beams[self.gap[0]]+.09,self.beams[self.gap[1]]-.09,bottom-.22,bottom)
            # Обрезанные концы и обрамление поддержаны общим брусом на четырёх стойках.
            for x in (self.x0-.12,self.x1+.12):
                a,b=(self.beams[i] for i in self.gap)
                s.box("well-girder",OAK,x-.12,x+.12,a-.09,b+.09,bottom-.44,bottom-.22)
                for y in (a,b):
                    s.box("well-post",OAK,x-.084,x+.084,y-.084,y+.084,
                          3.2 if k else 0,bottom-.44)
                    if not k:
                        s.box("well-pad",BLOCK,x-.139,x+.139,y-.139,y+.139,-1.55,0.)
            for y in self.rows[1:-1]:
                s.box("core-post",OAK,-.118,.118,y-.118,y+.118,bottom,bottom+2.32)
            s.box("summer",OAK,-.141,.141,.22,d-.22,bottom+2.32,bottom+2.58)
            self.wall_frame(s,bottom)
        # Связи на затяжках. Каждую ногу подрезаем по скату и Y короткой вальмы.
        eave=self.floors[2]
        slope=(self.ridge-eave)/r
        for y in self.beams:
            tip=max(0,(1.8-y)*2.92/(1.8+.215)/slope) if self.cloth else 0
            h=self.ridge-tip*slope
            for sign in (-1,1):
                s.cut("rafter",OAK,1,y-.073,y+.073,[(sign*r,eave),(sign*tip,h),
                       (sign*tip,h-.29),(sign*(r-.29/slope),eave)])
            for z in (11.14,12.2 if not self.cloth else 13.47):
                a=(self.ridge-.29-z-eave+8.8)/slope
                b=a-.169/slope
                s.cut("collar",OAK,1,y-.069,y+.069,[(-a,z),(a,z),(b,z+.169),(-b,z+.169)])
        for sign in (-1,1):
            x=sign*(2.18 if self.cloth else 1.65)
            s.box("purlin",OAK,x-.10,x+.10,0,d,10.92,11.14)
            for y in self.beams[::5]+([self.beams[-1]] if self.bays%5 else []):
                s.box("chair",OAK,x-.085,x+.085,y-.082,y+.082,8.8,10.92)
        return s

    def cheek(self,x):
        # У суконщика промежуточные оконные стойки легче главных.
        return .055 if self.cloth and x in (self.axes[1],self.axes[-2]) else .11

    def wall_frame(self,s,z):
        """Обвязки сходятся встык по внутренним щекам, раскосы по действительным осям."""
        d,r=self.d,self.r
        for side in (-1,1):
            x=side*(r-.11)
            wall=s.wall(0,side*r,side)
            if self.cloth:
                if z>4:
                    continue
                # Внутренний прогон несёт укороченные балки промежуточного этажа.
                wall.box("ledger",OAK,.22,d-.22,5.54,5.78,-.39,-.22)
                for y in self.rows[1:-1]:
                    wall.box("ledger-post",OAK,y-.09,y+.09,3.2,5.54,-.39,-.22)
            top=8.4 if self.cloth else z+2.40
            for h in (z,top):
                s.box("long-rail",OAK,x-.11,x+.11,0,d,h,h+.18)
            for y in self.rows:
                s.box("post",OAK,x-.11,x+.11,y-.11,y+.11,z+.18,top)
            for a,b in zip(self.rows,self.rows[1:]):
                if self.cloth:
                    long_bay(wall,a+.11,b-.11,True,self.floors)
                else:
                    paired(wall,a+.11,b-.11,z,True)
        for y in (self.rows[0],self.rows[-1]):
            for h in (z,z+2.40):
                s.box("cross-rail",OAK,-r+.22,r-.22,y-.11,y+.11,h,h+.18)
            for x in self.axes[1:-1]:
                s.box("stud",OAK,x-self.cheek(x),x+self.cheek(x),y-.11,y+.11,z+.18,z+2.40)
            for i,(l,h) in enumerate(zip(self.axes,self.axes[1:])):
                a,b=l+self.cheek(l),h-self.cheek(h)
                for height in (.91,2.09):
                    s.box("rail",OAK,a,b,y-.11,y+.11,z+height,z+height+.115)
                for end,sign in ((a,1),(b,-1)):
                    if (i==0 and sign>0) or (i==len(self.axes)-2 and sign<0):
                        # Подкосы нижнего яруса. Верхнее плечо упирается в перемычку.
                        s.add(through(knee("knee",0,1,y,end,z+.18,sign*(1.15 if self.cloth else .72),.60,.12),1,y-.11,y+.11),OAK)

    def study(self,scene,cache):
        import bpy,build
        from mathutils import Vector
        from frame import COLORS
        s=self.structure()
        groups={}
        for i,part in enumerate(s.pieces):
            p=part.solid
            pts=p.vertices
            name=p.key
            key=f"{name}_{i:04}"
            layer=next((k for k,h in enumerate(tuple(z-.22 for z in self.floors)+(20,)) if min(q[2] for q in pts)<h-1.e-6),3)
            if layer not in groups:
                group=bpy.data.collections.new(("01_Base","02_Living","03_Storage","04_Roof")[layer])
                scene.collection.children.link(group)
                groups[layer]=group
            center=tuple((min(q[k] for q in pts)+max(q[k] for q in pts))/2 for k in range(3))
            p.key=key
            obj=bpy.data.objects.new("Frame_"+key,build.mesh(p,center,cache))
            groups[layer].objects.link(obj)
            obj.location=Vector(center)
            role=("stone" if part.material in (BLOCK,STONE) else "brace" if name in ("knee","side-brace")
                  else "roof" if name in ("rafter","chair","purlin") else "timber")
            obj.color=build.color(COLORS[role])
            obj["part"]=key
        build.camera(scene,False)
        print("FRAME", self.name, len(s.pieces))

    def shopfront(self,f):
        """Откидной прилавок, две лавки с разной глубиной выдачи. Товар остаётся в проёме."""
        s=f.s
        a,b,u,v=self.shop
        f.door(self.left,self.right,0,2.58 if self.cloth else 2.42,double=self.cloth)
        # Доска прилавка заполняет глубокую нишу. За лицо кладки выходит только кромка.
        f=s.wall(1,.36,-1)
        if not self.cloth:
            street=s.wall(1,0,-1)
            # До самой коробки и проёма лавки. Отбитая кромка в зоне брызг
            # продолжается по цоколю под прилавком. Углы закрыты побелкой.
            from math import exp
            def coat(face,l,r,top):
                # Раздельные участки утраты. Между ними известь цела до земли.
                # На стыках соседних захваток значение зависит только от места.
                lod=getattr(s,"coat_lod",0)
                count=max(2,round((r-l)/(.022,.31,1.14)[lod]))
                contour=[]
                for i in range(count+1):
                    x=l+(r-l)*i/count
                    if face.i==1:
                        h=max(height*exp(-((x-mid)/span)**2) for mid,span,height in
                              ((-3.98,.49,.21),(-1.85,.29,.12),(-.38,.71,.24),
                               (1.87,.63,.17),(3.86,.68,.26)))
                    else:
                        h=.095+.062*sin(1.47*x+face.sign)+.092*sin(.88*x+1.3)
                    z=max(-.135,1.42*h-.135+.018*sin(9*x)+.011*sin(21*x+.4)
                          +.006*sin(45*x+1.7)+.003*sin(98*x))
                    contour.append((x,z))
                face.poly("whitewash",LIME,contour+[(r,top),(l,top)],0,.023)
            for l,h in ((-self.r-.023,self.left),(self.right,a),(b,self.r+.023)):
                coat(street,l,h,2.98)
            coat(street,a,b,u)
            street.box("whitewash",LIME,self.left,self.right,2.42,2.98,0,.023)
            street.box("whitewash",LIME,a,b,v+.32,2.98,0,.023)
            for side in (-1,1):
                wall=s.wall(0,side*self.r,side)
                for j in range(6):
                    coat(wall,j*self.d/6,(j+1)*self.d/6,2.98)
        else:
            street=s.wall(1,0,-1)
            for j in (0,1):
                x=-1.70+.79*j
                street.box("vent",DARK,x,x+.56,.12,.43,0,.018)
                for i in range(4):
                    street.box("bar",IRON,x+.082+.13*i,x+.1+.13*i,.12,.43,.018,.036)
                street.box("drip",STONE,x-.053,x+.613,.43,.54,0,.12)
        divs=[a]+([3.03] if self.cloth else [.16,1.67])+[b]
        for j,(l,r) in enumerate(zip(divs,divs[1:])):
            l+=.079 if j else 0
            r-=.079 if r<b else 0
            f.box("shop-shadow",DARK,l,r,u,v,-.485,-.445)
            if j==0 and not self.cloth:
                f.boards(l,r,u,v,-.095)
                for z in (u+.2,v-.2):
                    f.box("batten",OAK,l,r,z-.044,z+.044,-.086,-.035)
                continue
            f.box("apron",BOARD,l,r,u,u+.067,-.44,.468)
            f.box("raised",BOARD,l,r,v-.12,v,-.01,.50)
            for x in (l+.14,r-.14):
                f.box("hinge",IRON,x-.03,x+.03,u-.098,u+.058,0,.026)
                f.box("bracket",OAK,x-.043,x+.043,u-.41,u,.01,.085)
                s.rod("strut",OAK,f.point(x,u-.39,.069),f.point(x,u-.04,.41),.043,5)
                s.rod("stick",BOARD,f.point(x,u+.069,.05),f.point(x,v-.115,.45),.018,6)
            if self.cloth:
                for k,material in enumerate((BOARD,LIME,BOARD)):
                    z=u+.17+k*.197
                    e=.14-.18*j
                    s.rod("wool",material,f.point(l+.19,z,e),f.point(r-.19,z,e),.096,12)
                    s.rod("core",OAK,f.point(l+.16,z,e),f.point(r-.16,z,e),.025,7)
                    for x in (l+.28,r-.28):
                        s.rod("binding",OAK,f.point(x-.015,z,e),f.point(x+.015,z,e),.099,10)
                if j==0:
                    f.box("selvedge",LIME,l+.31,r-.31,u+.07,u+.12,.12,.476)
                    f.box("hang",LIME,l+.31,r-.31,u-.31,u+.12,.458,.479)
                    for h in (u-.244,u-.20):
                        f.box("border",BOARD,l+.31,r-.31,h,h+.016,.478,.483)
            else:
                for k in range(3):
                    x=l+(r-l)*(k+.5)/3
                    for i in range(2 if j==2 else 1):
                        z=u+.07+i*.295
                        f.box("chest",OAK,x-.19,x+.19,z,z+.286,-.344,.018)
                        f.box("drawer",BOARD,x-.161,x+.161,z+.03,z+.254,.018,.042)
                        f.pin(x,z+.136,.042,.027)
                    # Глиняная банка с обвязкой горлышка, крышка на каждой второй.
                    z=u+.36+(.292 if j==2 else 0)
                    for h,t,radius,m in ((0,.19,.099,LIME),(.19,.254,.067,LIME),
                                         (.218,.236,.071,BOARD),(.254,.281,.079,OAK)):
                        s.rod("jar",m,f.point(x,z+h,-.104),f.point(x,z+t,-.104),radius,9)

    def collision(self):
        s=Shop(-1,self.age)
        r,d=self.r,self.d
        s.box("house",STONE,-r,r,0,d,-1.55,8.8)
        s.cut("roof",TILE,1,0,d,[(-r,8.8),(r,8.8),(0,self.ridge)])
        a,b,u,v=self.shop
        # Выступ прилавка 108 мм. Передняя грань учитывается при расстановке города.
        s.box("counter",BOARD,a if self.cloth else .24,b,-.108,0,u,u+.067)
        return s
