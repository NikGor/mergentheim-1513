"""Низкая южная стена D44. Основание и точки постановки готовит construction/zwinger_ground.py."""
from bisect import bisect_right
from math import ceil, cos, exp, sin, radians
from pathlib import Path
import json
import random
import sys

import bpy
from mathutils import Vector as V

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mesh import Batch, CUT, STONE, Z

COAT = 'Lime_Rubble'
# Посты в метрах вдоль оси от двора. Первый заложенный после починки, отдельный шов.
CLOSED = 10.74
POSTS = (4.39, CLOSED, 18.42, 26.35, 38.57, 48.21, 54.8, 67.71, 79.29, 90.03, 99.55,
         114.8, 127.04, 135.83, 148.01, 160.72, 179.42, 195.64, 203.82, 214.57, 228.18,
         240.57, 252.72)
SETTLED = ((7.7,.135,1.48),(24.8,.066,.95),(45.,.087,2.1),(85.31,.119,1.24),
           (138.,.084,1.67),(183.9,.12,2.82),(211.,.081,1.44),(245.2,.108,1.7))


def clip(x):
    return min(1.,max(0.,x))


def settlement(s):
    return sum(h*exp(-((s-place)/width)**2) for place,h,width in SETTLED)


class Reach:
    """Местная X вдоль стены, +Y в проход. При углах обрезаем оба лица по биссектрисе."""

    def __init__(self,row,lod):
        self.row,self.lod = row,lod
        self.length = row['L']
        self.a = -self.length*.5
        self.z = self.length*.5
        self.offset = row['s']-self.a
        self.heights = row['heights']
        self.nodes = [x for x,h in self.heights]
        self.rng = random.Random(1513+round(100*self.offset))
        name = row['name']
        key = 'Collision' if lod==3 else 'LOD'+str(lod)
        self.b = Batch(name if lod==3 else name+'_Strip_'+key,key)
        self.cards = {}

    def ground(self,x):
        j = min(len(self.nodes)-1,max(1,bisect_right(self.nodes,x)))
        (u,a),(v,b) = self.heights[j-1:j+1]
        return a+(b-a)*clip((x-u)/(v-u))

    def top(self,x):
        s = x+self.offset
        return self.ground(x)+2.835 - settlement(s)+.024*sin(1.7*s)+.018*sin(.61*s)

    def cut(self,x,d):
        if abs(x-self.a)<1.e-5:
            return x+d*self.row['cuts'][0]
        if abs(x-self.z)<1.e-5:
            return x+d*self.row['cuts'][1]
        return x

    def colour(self,p):
        s = p.x+self.offset
        h = p.z-self.ground(p.x)
        # Три очереди извести: отремонтированный конец у двора, старый середняк,
        # последняя захватка на повороте. На стыках кладка сохнет неравномерно.
        stage = .04 if s < 61.23 else (-.105 if s < 170.58 else .005)
        w = .52+.16*sin(s*1.71)+.097*cos(s*3.59)+.08*sin(s*.42)
        splash = clip(1-h/w)
        drip = clip((h-2.06)/.83)*clip((.27+.32*cos(4.5*s)+.21*sin(1.7*s)+.24*cos(7.84*s)))
        damp = (.05+.43*drip)*clip((h-1.8)/.76)
        rain = settlement(s+.21*h)*6.8*clip((h-1.42)/1.31)
        seam = max(exp(-((s-x)/.35)**2) for x in (61.23,170.58))
        repair = exp(-((s-CLOSED)/1.2)**2)
        loss = .13*sin(1.81*s+2.18*h)+.093*sin(4.5*h-.62*s)+.082*cos(3*s-1.21*h)
        # С наружного поля летит косой дождь, в проходе сырость дольше держится у земли.
        exposed = p.y < 0
        wet = damp+.63*splash+.33*rain+.17*seam*clip(h-1.7)
        coat = .21+min(.56,max(h,0)*(.54+.13*sin(.89*s)))+stage+loss
        coat -= .085*drip+.16*rain+.31*seam+.29*repair+.08*exposed
        return .72*splash+.12*seam,wet,clip(coat)

    def plane(self,points,key,paint=False):
        b = self.b
        if paint:
            b.paints[len(b.faces)] = self.colour
        b.add(points,[tuple(range(len(points)))],key)

    def body(self):
        b = self.b
        posts = [s-self.offset for s in POSTS if self.a < s-self.offset < self.z]
        if self.lod>=2:
            if self.lod==3:
                # scatter применяет ориентированную коробку. Смежные торцы заходят
                # друг в друга на 2 см, коллизия обрывается у примыкающих стен.
                b.box((self.a-.02,self.z+.02),(-.4,.4),
                      (min(h for _,h in self.heights)-.55,max(h for _,h in self.heights)+3),STONE)
            else:
                def profile(x):
                    return [(self.cut(x,d),d,h) for d,h in
                            [(-.4,self.ground(x)-.54),(.4,self.ground(x)-.54),
                             (.4,self.top(x)+.16),(-.4,self.top(x)+.16)]]
                count=ceil(self.length/4.7)
                for i in range(count):
                    b.solid(profile(self.a+self.length*i/count),profile(self.a+self.length*(i+1)/count),COAT)
            return
        prev = (self.a,self.a)
        for x in [*posts,None]:
            end = (x-.073,x-.254) if x is not None else (self.z,self.z)
            self.panel(prev,end)
            if x is None:
                break
            self.slit(x,abs(x+self.offset-CLOSED)<.01)
            prev = (x+.073,x+.254)
        for x in (self.a,self.z):
            ring = [(self.cut(x,y),y,h) for y,h in
                    [(-.4,self.ground(x)-.54),(.4,self.ground(x)-.54),
                     (.4,self.top(x)),(-.4,self.top(x))]]
            self.plane(ring if x==self.z else ring[::-1],STONE)

    def panel(self,lo,hi):
        """Сквозных поперечных швов у соседних карт извести нет."""
        count = ceil((hi[0]-lo[0])/(1.9 if self.lod else .65))
        def section(i):
            edge=[]
            for j,y in enumerate((-.4,.4)):
                x = lo[j]+(hi[j]-lo[j])*i/count
                g = self.ground(x)
                heights = [g-.54,g+.33,self.top(x)] if self.lod else [
                    g-.54,g+.04,g+.35,g+.83,g+1.50,g+2.28,g+2.58,self.top(x)]
                edge.append([V((self.cut(x,y),y,h)) for h in heights])
            return edge
        prev = section(0)
        for i in range(1,count+1):
            nxt = section(i)
            for j in (0,1):
                a,c = prev[j],nxt[j]
                for k in range(len(a)-1):
                    face=[a[k],c[k],c[k+1],a[k+1]]
                    self.plane(face[::-1] if j else face,COAT,True)
            self.plane([prev[0][-1],nxt[0][-1],nxt[1][-1],prev[1][-1]],STONE)
            self.plane([prev[1][0],nxt[1][0],nxt[0][0],prev[0][0]],STONE)
            prev=nxt

    def slit(self,x,closed):
        """Щель для обзора откоса, широкая амбразура открывается к тропе."""
        b = self.b
        sill = self.ground(x)+1.285+.052*sin(x+self.offset)
        head = sill+.665
        def across(sign,lo,hi):
            return [(x+sign*d,y,h) for d,y,h in
                    [(.073,-.4,lo),(.254,.4,lo),(.254,.4,hi),(.073,-.4,hi)]]
        for lo,hi in ((self.ground(x)-.54,sill),(head,self.top(x))):
            i = len(b.faces)
            b.solid(across(-1,lo,hi),across(1,lo,hi),STONE)
            for j in range(i,i+6):
                if all(abs(abs(b.pts[k].y)-.4)<.001 for k in b.faces[j]) and (
                        len({b.pts[k].y for k in b.faces[j]})==1):
                    b.tags[j]=(COAT,None,.56)
                    b.paints[j]=self.colour
        for sign in (-1,1):
            wall=across(sign,sill,head)
            self.plane(wall[::-1] if sign>0 else wall,STONE)
        if self.lod:
            if closed:b.box((x-.26,x+.26),(-.38,.38),(sill,head),STONE)
            return
        b.tone=.78
        b.box((x-.27,x+.27),(-.426,.434),(sill-.108,sill+.012),CUT)
        b.tone=None
        b.box((x-.34,x+.34),(-.42,.416),(head-.01,head+.149),CUT)
        if closed:
            # В бывшей нише сохранились подоконная плита и перемычка.
            b.box((x-.19,x+.19),(-.29,.336),(sill,head),STONE)
            for j in range(4):
                z=sill+.008+j*.162
                c=(-.047,.113,-.103,.035)[j]
                for a,d in ((-.255,c-.004),(c+.004,.255)):
                    b.tone=self.rng.uniform(.70,.97)
                    b.box((x+a,x+d),(.328,.382-self.rng.random()*.033),(z,z+.152),CUT)
                b.box((x-.074,x+.074),(-.393,-.266),(z,z+.151),CUT)
            b.tone=None

    def crown(self):
        if self.lod>=2:return
        b = self.b
        count = max(1,round(self.length/(3. if self.lod else .754)))
        cuts = [self.a]+[self.a+(i+self.rng.uniform(-.135,.135))*self.length/count
                        for i in range(1,count)]+[self.z]
        for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
            half = .46 if self.lod else self.rng.uniform(.447,.496)
            lift = .165 if self.lod else self.rng.uniform(.129,.197)
            b.tone = self.rng.uniform(.69,1.015)
            b.wet = .11+settlement((l+r)*.5+self.offset)*2.1
            def slab(x):
                top = self.top(x)
                shape = [(-half,-.05),(half,-.05),(half,lift),(-half,lift-.038)]
                if not self.lod:
                    shape = [(-half,-.046),(half,-.046),(half,lift-.031),
                             (half-.024,lift),(-half+.026,lift-.031),(-half,lift-.069)]
                return [(self.cut(x,y),y,top+h) for y,h in shape]
            b.solid(slab(l+(.006 if i else 0)),slab(r-(.006 if i<count-1 else 0)),CUT)
            b.tone=None
            b.wet=0

    def turf(self):
        if self.lod>=2:return
        b = self.b
        for key,material in (('soil','Grass'),('path','Earth')):
            for tri in self.row[key]:
                self.plane(tri,material)
                b.paints[len(b.faces)-1] = lambda p: (.13,.08)
        for i,(x,y,z,h,cell,a) in enumerate(self.row['weeds']):
            if self.lod and i%3:continue
            roots = isinstance(z,list)
            for j in range(1 if self.lod or cell==7 or roots else 2):
                v = V((cos(a+j*1.52),sin(a+j*1.52),0))
                r = v*h*(.41 if cell in (8,9,15) else .65)
                p = V((x,y,sum(z)*.5 if roots else z))-.052*Z
                if roots:
                    r += Z*((z[1]-z[0])*.5)
                q = p+Z*h+v.cross(Z)*h*(.27 if j else -.21)
                self.cards[len(b.faces)] = cell
                self.plane([p-r,p+r,q+r,q-r],'Foliage')

    def make(self,root):
        b = self.b
        self.body()
        self.crown()
        self.turf()
        if self.lod==1:
            b.tags=[(COAT if k in (STONE,CUT) else k,g,t) for k,g,t in b.tags]
        ob=b.finish()
        ob.parent=root
        mesh=ob.data
        if self.lod==3:
            ob.name=mesh.name='COL_'+self.row['name']
            mesh.materials.clear()
            ob.display_type='WIRE'
        else:
            uv=mesh.uv_layers[0].data
            piece=mesh.uv_layers[1].data
            for index,cell in self.cards.items():
                foot = 234 if cell in (7,8,15) else 233
                for li,(u,v) in zip(mesh.polygons[index].loop_indices,((0,0),(1,0),(1,1),(0,1))):
                    # Узкая полоса со стеблями без пустых полей по краям.
                    margin=43 if cell in (7,12,13) else 9
                    uv[li].uv=((cell%4*256+margin+(256-2*margin)*u)/1024,
                               1-(cell//4*256+foot+.75-(foot-9)*v)/1024)
                    # У земли мрачнее, выгорают только верхушки злаков.
                    tone,dry=piece[li].uv
                    piece[li].uv=(tone*(.84+.21*v),dry+(.32*v if cell in (7,12,13) else 0))
        if self.lod:
            bpy.data.collections[b.col].hide_viewport=True
            bpy.data.collections[b.col].hide_render=True
        n=len(mesh.loop_triangles)
        assert n<=min([6000,3000,450,512][self.lod],round([500,100,12,100][self.lod]*self.length)),(ob.name,n)
        assert min(f.area for f in mesh.polygons)>1.e-9,ob.name
        return n


def clear_path(out):
    """Только в собственной копии двух берегов снимаем траву с новой тропы.

    Грунт, ил и камера карты остаются исходными. Строки берегов заменяют
    одноимённые строки Graben, не устанавливаются поверх них.
    """
    import bmesh
    import numpy as np

    rows=[r for r in json.loads((out/'zwinger.json').read_text()) if r['asset'].endswith('Bank')]
    with bpy.data.libraries.load(str(HERE.parent/'gruen/Graben.blend'),link=False) as (_,library):
        library.scenes=[r['scene'] for r in rows]
    mask=json.loads((out/'clearance.json').read_text())
    for scene,row in zip(library.scenes,rows):
        scene.use_fake_user=True
        ob=scene.objects['SM_'+row['asset']+'_LOD0']
        mesh=ob.data
        for j,mat in enumerate(mesh.materials):
            mesh.materials[j]=bpy.data.materials[mat.name.split('.')[0]]
        bm=bmesh.new()
        bm.from_mesh(mesh)
        plants=[f for f in bm.faces if f.material_index==0]
        xy=np.array([(f.calc_center_median().x,-f.calc_center_median().y) for f in plants])
        xy+=np.array(row['points'][0][:2])
        remove=np.zeros(len(plants),bool)
        for corners in mask:
            points=np.asarray(corners)
            a=points[:,None,:]
            delta=np.roll(a,-1,axis=0)-a
            d=xy[None,:,:]-a
            cross=d[:,:,0]*delta[:,:,1]-d[:,:,1]*delta[:,:,0]
            remove |= (cross>=0).all(0) | (cross<=0).all(0)
        vertices=[v for f,drop in zip(plants,remove) if drop for v in f.verts]
        assert len(vertices) and all(len(v.link_faces)==1 for v in vertices)
        bmesh.ops.delete(bm,geom=vertices,context='VERTS')
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.uv_layers.active_index=0
        mesh.color_attributes.active_color_index=0
        print(row['asset'],'убрано со стен и прохода',len(vertices)//4,'из',len(plants))


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    placements={r['asset']:r['points'][0] for r in json.loads((out/'zwinger.json').read_text())}
    for row in json.loads((out/'strips.json').read_text()):
        x,z,h,angle,_=placements[row['name']]
        root=bpy.data.objects.new(row['name'],None)
        bpy.context.scene.collection.objects.link(root)
        root.location=(x,-z,h)
        root.rotation_euler.z=radians(angle)
        print(row['name'],[Reach(row,lod).make(root) for lod in range(4)],flush=True)
    clear_path(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Zwinger.blend'),compress=True)


if __name__=='__main__':
    folder=Path(sys.argv[-1]).resolve()
    assert not folder.is_relative_to(HERE.parents[1])
    build(folder)
