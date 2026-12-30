"""Оба торговых дома по обмеру. Прямой запуск создаёт только временный LOD0."""
import sys
from pathlib import Path

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from houses import House
from workshop import Shop, OAK, NEW, BOARD, BLOCK, STONE, LIME, DARK, axis
from infill import rect,fill
from rooms import STREET,YARD,opening
from roof import gable,cover
from finish import field
from random import Random


class Survey(House):
    # Ширина по ALKIS. Отметки верха перекрытий и оси в метрах от мостовой.
    def __init__(self,name):
        super().__init__(name)
        if self.cloth:
            self.r=5.107
            self.axes=(-4.997,-2.58,-.77,.99,2.72,4.997)
            self.floors=(3.90,7.55,10.64)
            self.offsets=(0.,0.,0.)
            self.ridge=19.12
            self.bell=(4.12,1.20)
        else:
            self.r=4.17
            # Пять полей между стойками в простенках.
            self.axes=(-4.06,-2.42,-.80,.80,2.42,4.06)
            self.floors=(4.08,7.53,11.02)
            self.offsets=(.14,.25,.32)
            self.ridge=16.59
            self.bell=None
        self.x0,self.x1=-self.r+.78,-self.r+2.13
        self.w=2*self.r
        self.brace_run=.335
        self.brace_rise=.94

    def cheek(self,x):
        return super().cheek(x) if self.cloth else (.11 if abs(x)>4 else .085)

    def supports(self,s,k):
        top=self.floors[k]
        lead=self.offsets[k]
        last=0 if k==0 else self.offsets[k-1]
        # Концы идут под порог от внутренней поперечины, по нормали к улице.
        if self.cloth:
            if k==1:
                # На 7,55 м между торцовыми рамами настил упирается
                # во внутренние щёки двухъярусного бокового остова.
                r,d,b=self.r,self.d,.22
                s.cut("rim",OAK,2,top-b,top,[
                    (-r,0),(r,0),(r,b),(r-b,b),(r-b,d-b),(r,d-b),
                    (r,d),(-r,d),(-r,d-b),(b-r,d-b),(b-r,b),(-r,b)],axis(0))
            else:
                s.box("rim",OAK,-self.r,self.r,0,self.d,top-.22,top,axis(0))
            return
        s.box("floor",OAK,-self.r,self.r,1.50,self.d,top-.22,top)
        f=s.wall(1,-lead,-1)
        spaces=[]
        for a,b in zip(self.axes,self.axes[1:]):
            spaces.extend([a,(a+b)/2] if b-a>1. else [a])
        spaces.append(self.axes[-1])
        edge=-self.r
        for x in spaces:
            f.box("joist",OAK,x-.11,x+.11,top-.22,top,-1.50-lead,0)
            if x-.11>edge+.01:
                f.box("infill",LIME,edge,x-.11,top-.22,top,-1.50-lead,-.045)
            edge=x+.11
            nose=lead-last
            s.cut("console",OAK,0,x-.088,x+.088,[
                (-last,top-.22),(-lead,top-.22),(-lead,top-.31),
                (-last-nose*.61,top-.35),(-last-nose*.32,top-.46),(-last,top-.51)])
        f.box("moulding",OAK,-self.r,self.r,top+.018,top+.069,-.01,.028)
        f.box("fillet",OAK,-self.r,self.r,top+.069,top+.098,-.01,.014)

    def face(self,f,k,back):
        z=self.floors[k]
        head=self.floors[k+1]-.40
        f.box("sill",OAK,-self.r,self.r,z,z+.18,-.22,0)
        f.box("plate",OAK,-self.r,self.r,head,head+.18,-.22,0)
        for x in self.axes:
            c=self.cheek(x)
            f.box("stud",OAK,x-c,x+c,z+.18,head,-.22,0)
        rooms=(YARD if back else STREET)[self.name][k]
        for j,(l,r) in enumerate(zip(self.axes,self.axes[1:])):
            a,b=l+self.cheek(l),r-self.cheek(r)
            light=rooms.get(j)
            if light:
                reach=(b-a-light.width)/2-.036
                shift=light.shift
                if self.cloth and not back:
                    # Оси окон с рынка, отдельно от середины неравных пролётов.
                    shift=(-3.51,-1.65,.11,1.88,3.55)[j]-(a+b)/2
                    assert abs(shift)<=reach
                light=light._replace(shift=max(-reach,min(reach,shift)))
            sill=z+(.90 if k else 1.)
            lintel=sill+(.80 if k and not back else 1.065)
            if not self.cloth and not back and light and light.room=="Stube":
                lintel=sill+light.height
            if self.cloth and not back:
                sill=z+.90
                lintel=sill+(light.height if light else (.62 if k else 1.065))
            f.box("rail",OAK,a,b,sill-.115,sill,-.22,0)
            f.box("rail",OAK,a,b,lintel,lintel+.115,-.22,0)
            cut=None
            if self.cloth and j in (0,4):
                cut=(a if not j else b,z+.18,1.15 if not j else -1.15,.49 if k or not back else .62,.12)
            if not self.cloth and j in (0,4):
                cut=(a if not j else b,z+.18,.78 if not j else -.78,.505,.11)
            fill(f,rect(a,b,z+.18,sill-.115),"panel",cut,True)
            opening(f,light,a,b,sill,lintel)
            fill(f,rect(a,b,lintel+.115,head),"panel")

    def pair(self,f,a,b,lo,hi,reverse):
        mid=(lo+hi)/2
        f.box("rail",OAK,a,b,mid-.07,mid+.07,-.22,0)
        for z,t,base,dz in ((lo,mid-.07,lo,self.brace_rise),(mid+.07,hi,hi,-self.brace_rise)):
            fill(f,rect(a,b,z,t),"panel",(b if reverse else a,base,
                 -self.brace_run if reverse else self.brace_run,dz,.105),True)

    def sides(self,s):
        for sign in (-1,1):
            f=s.wall(0,self.r*sign,sign)
            for k in ([0] if self.cloth else [0,1]):
                lo=self.floors[k]
                hi=self.floors[-1 if self.cloth else k+1]-.22
                start=.22-self.offsets[k]
                end=self.d-.22
                f.box("plate",OAK,start,end,lo,lo+.18,-.22,0)
                f.box("plate",OAK,start,end,hi-.18,hi,-.22,0)
                posts=[start+.11,*self.rows[1:-1],end-.11]
                for x in posts:
                    f.box("post",OAK,x-.11,x+.11,lo+.18,hi-.18,-.22,0)
                for x,y in zip(posts,posts[1:]):
                    a,b=x+.11,y-.11
                    if self.cloth:
                        from infill import long_bay
                        for timber in (True,False):
                            long_bay(f,a,b,timber,self.floors)
                    else:
                        self.pair(f,a,b,lo+.18,hi-.18,False)

    def structure(self):
        # Поднимаем целые узлы по отметкам опор, сечения поясов сохраняются.
        s=super().structure()
        levels=[(0.,0.)]
        for old,new in zip((3.2,6.,8.8),self.floors):
            levels.extend([(old-d,new-d) for d in (.48,.40,.22,0.,-.18)])
        def height(z):
            if z<=0:
                return z
            if z>=8.8:
                return z+self.floors[-1]-8.8
            for (a,b),(c,d) in zip(levels,levels[1:]):
                if z<=c:
                    return b+(d-b)*(z-a)/(c-a)
        for p in s.pieces:
            if p.solid.key=="rafter" or (self.cloth and p.solid.key in ("side-brace","side-belt")):
                continue
            p.solid.vertices=[(x,y,height(z)) for x,y,z in p.solid.vertices]
        return s

    def exterior(self,lod):
        if lod<0:
            s=self.collision()
            for p in s.pieces:
                p.solid.vertices=[(x,y,self.floors[2] if z==8.8 else z) for x,y,z in p.solid.vertices]
            return s
        from levels import reduce_house
        return reduce_house(self,self.facade(lod),lod)

    def facade(self,lod=0):
        s=Shop(0,self.age)
        self.masonry(s)
        s.coat_lod=lod
        self.shopfront(s.wall(1,0,-1))
        s.wall(1,self.d,1).door(.78,2.05,0,2.18)
        # Только над проёмами низа. Ни дверь, ни витрина не растягиваются.
        for p in s.pieces:
            p.solid.vertices=[(x,y,self.floors[0]-.22 if abs(z-2.98)<1e-6 else z)
                              for x,y,z in p.solid.vertices]
        for k in range(3):
            self.supports(s,k)
            if k<2:
                self.face(s.wall(1,-self.offsets[k],-1),k,False)
                self.face(s.wall(1,self.d,1),k,True)
        self.sides(s)
        attic=Shop(0,self.age)
        attic.arc_segments=(6,4,0)[lod]
        length=self.d+self.offsets[-1]
        for back in (False,True):
            gable(attic.wall(1,length if back else 0,1 if back else -1),self.r,self.floors[2],
                  self.ridge,"cloth" if self.cloth else "spice",back,hip_drop=2.92)
        cover(attic,self.r,length,self.floors[2],self.ridge,hip=self.cloth,
              overhang=.24 if self.cloth else .103,bell=self.bell,hip_drop=2.92)
        for p in attic.pieces:
            p.solid.vertices=[(x,y-self.offsets[-1],z) for x,y,z in p.solid.vertices]
            s.pieces.append(p)
        rng=Random(1513)
        for p in s.pieces:
            p.material={BLOCK:STONE,DARK:OAK if self.cloth else NEW}.get(p.material,p.material)
            if not self.cloth and p.material==OAK:
                p.material=NEW
            if p.material==LIME and p.solid.key in ("panel","cheek"):
                field(p,rng,s.drips)

        return s


if __name__=="__main__":
    import bpy
    from game_mesh import mesh
    out=Path(sys.argv[-1])
    for name in ("Tuchhaus","Gewuerz"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s=Survey(name).facade()
        m=mesh("SM_"+name+"_LOD0",s,name)
        ob=bpy.data.objects.new(m.name,m)
        bpy.context.scene.collection.objects.link(ob)
        print(name,len(m.loop_triangles),len(m.materials),min(v.co.z for v in m.vertices),
              max(v.co.z for v in m.vertices),flush=True)
        bpy.ops.export_scene.gltf(filepath=str(out/(name+".glb")),export_format="GLB",
            export_texcoords=True,export_normals=True,export_attributes=True,
            export_vertex_color="ACTIVE",export_all_vertex_colors=True)
