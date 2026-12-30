"""Сборка трёх уровней одного предмета. Материалы регистрируются только в общей палитре."""
from pathlib import Path
import math
import json
import bpy
import bmesh
from mathutils import Vector
from parts import moved, block, tube, cylinder, loft, circles, compound, mesh, rx, ry, rz
from bodies import rod


OAK='MAT_Oak_Old'
NEW='MAT_Oak_Fresh'
BOARD='MAT_Board'
IRON='MAT_Iron'
STONE='MAT_Ashlar'
STRAW='MAT_Straw'
CLAY='MAT_Clay'
DARK='MAT_Dark'
BRASS='MAT_Brass'
HORN='MAT_Horn'
ROPE='MAT_Rope'
CLOTH='MAT_Sackcloth'
SPLIT='MAT_SplitWood'
BARK='MAT_Bark'
WOOD=(OAK,BOARD,NEW,SPLIT)
PALETTE=json.loads((Path(__file__).resolve().parents[1]/'materials/palette.json').read_text())['materials']
COLORS={BRASS:'b7944b',HORN:'b9a489',ROPE:'8d806c',CLOTH:'b29872',SPLIT:'c59966',BARK:'63513e',OAK:'63462f',NEW:'c18b49',BOARD:'8c7355',IRON:'383531',STRAW:'ceaa66',
        STONE:'ae9d87',DARK:'2b2926',CLAY:'a3653c','MAT_Water':'65877a',
        'MAT_Grass':'56703a','MAT_Lime':'d3c6a9','MAT_Glass':'a0ab72','MAT_Sign':'9d5a25','MAT_Foliage':'456430','MAT_Rubble':'8c8573','MAT_Tile':'9f5342'}


def material(name):
    assert name in PALETTE,name
    m=bpy.data.materials.get(name)
    if m is None:
        m=bpy.data.materials.new(name)
        color=COLORS[name]
        m.diffuse_color=tuple((int(color[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1.,)
        m.roughness=.74
    return m


def unit(axis):
    if isinstance(axis,int):
        return Vector((int(axis==0),int(axis==1),int(axis==2)))
    return Vector(axis).normalized()


def hewn(size,grain,i):
    """Фаска вдоль волокна. Два неравных среза у каждого угла оставляют полную опору."""
    v=unit(grain)
    a=unit((grain+1)%3)
    b=v.cross(a)
    h,r,t=(size[(grain+j)%3]*.5 for j in (0,1,2))
    rings=[]
    for end in (-1,1):
        row=[]
        for u,w in ((-1,-1),(1,-1),(1,1),(-1,1)):
            cut=min(.009,min(r,t)*.32)*(1+.27*math.sin(38*i+7*u+3*w+end))
            p=v*(h*end)+u*r*a+w*t*b
            pair=[p-u*cut*a,p-w*cut*b]
            row.extend(pair if u*w<0 else pair[::-1])
        rings.append(row)
    return loft(rings)


class Batch:
    """У каждой заготовки своё волокно и начало UV. Одно поле на материал после экспорта."""
    def __init__(self,lod):
        self.lod=lod
        self.weather=None
        self.geos=[]
        self.settings=[]

    def add(self,geo,mat=OAK,grain=0,wet=0.,age=.6,soot=0.,tone=None):
        if self.weather and mat==BOARD:
            mat=OAK
        if self.lod==2 and mat==NEW:
            mat=BOARD
        self.geos.append(geo)
        self.settings.extend([(mat,grain,wet,age,soot,len(self.geos),tone)]*len(geo[1]))

    def split_log(self,rings,bark_edge,bark_count=1,**weather):
        """Единый продольный скол, торцы и полоса коры на внешней дуге."""
        geo=loft(rings)
        self.add(geo,SPLIT,1,**weather)
        start=len(self.settings)-len(geo[1])
        for row in range(len(rings)-1):
            for edge in range(bark_edge,bark_edge+bark_count):
                index=start+row*len(rings[0])+edge
                self.settings[index]=(BARK,*self.settings[index][1:])

    def cord(self,points,r,n=5,**weather):
        """Свитый канат, U — пройденный путь по осевой, V — длина дуги."""
        points=list(map(Vector,points))
        rings=[]
        lengths=[0.]
        tangent=(points[1]-points[0]).normalized()
        radial=tangent.orthogonal().normalized()
        for j,pt in enumerate(points):
            axis=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
            radial=tangent.rotation_difference(axis)@radial
            tangent=axis
            side=axis.cross(radial)
            rings.append([pt+r*(radial*math.cos(math.tau*k/n)+side*math.sin(math.tau*k/n)) for k in range(n)])
            if j:
                lengths.append(lengths[-1]+(pt-points[j-1]).length)
        first=sum(len(g[0]) for g in self.geos)
        self.add(loft(rings),ROPE,('cord',n,first,lengths,r),**weather)

    def box(self,p,size,mat=OAK,rot=None,grain=None,**weather):
        if grain is None:
            grain=max(range(3),key=size.__getitem__)
        axis=unit(grain)
        cut=self.lod==0 and mat in (*WOOD,STONE) and isinstance(grain,int) and min(size)>.029
        geo=hewn(size,grain,len(self.geos)) if cut else block(*size)
        self.add(moved(geo,p,rot),mat,rot@axis if rot else axis,**weather)

    def bar(self,p,q,r,mat=OAK,n=6,**weather):
        self.add(rod(p,q,r,n),mat,Vector(q)-Vector(p),**weather)

    def ring(self,p,inside,outside,height,mat=IRON,n=16,rot=None,**weather):
        axis=rot@unit(2) if rot else unit(2)
        self.add(moved(tube(inside,outside,height,n),p,rot),mat,('hoop',axis,Vector(p)),**weather)

    def lathe(self,p,profile,mat,n=12,rot=None,closed=False,**weather):
        self.add(moved(loft(circles(profile,n),closed),p,rot),mat,
                 rot@unit(2) if rot else 2,**weather)

    def create(self,name,oriented=False):
        m=mesh('G_'+name,compound(self.geos),oriented)
        assert len(m.polygons)==len(self.settings),(name,len(m.polygons),len(self.settings))
        if self.lod<0:
            return m
        mats=sorted({s[0] for s in self.settings})
        for key in mats:
            m.materials.append(material(key))
        # До триангуляции сохраняем на всех углах одной грани её собственные метрические оси.
        uv=m.uv_layers.new(name='UVMap')
        piece=m.uv_layers.new(name='Piece',do_init=False)
        m.uv_layers.active_index=0
        wear=m.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
        m.color_attributes.active_color_index=m.color_attributes.find('Wear')
        uv=m.uv_layers[0]
        piece=m.uv_layers[1]
        for f,(mat,axis,damp,age,soot,i,tone) in zip(m.polygons,self.settings):
            f.material_index=mats.index(mat)
            shade=.19*math.sin(5.43*i+1.1)+.09*math.cos(3.13*i)
            if mat in ('MAT_Sign','MAT_Foliage'):
                for loop,coord in zip(f.loop_indices,axis[1]):
                    uv.data[loop].uv=coord
                    wear.data[loop].color=(0.,soot,0.,age)
                    piece.data[loop].uv=(1.,2.)
                continue
            if name.startswith('SM_Cloth_') and mat in (CLOTH,ROPE):
                # Разделить нормали торца и навитой поверхности.
                f.use_smooth=abs(f.normal.x)<.7
            if mat==HORN and isinstance(axis,tuple):
                n=axis[1]
                cap=len(f.vertices)>4
                f.use_smooth=not cap
                wrap=max(v%n for v in f.vertices)==n-1
                for loop,idx in zip(f.loop_indices,f.vertices):
                    row,j=divmod(idx,n)
                    if wrap and j==0:
                        j=n
                    p=m.vertices[idx].co
                    uv.data[loop].uv=(.05+p.y,p.z) if cap else (axis[2][row],j/n)
                    wear.data[loop].color=(0.,soot,damp,age)
                continue
            if mat==BRASS:
                f.use_smooth=len(f.vertices)<=4
                for loop in f.loop_indices:
                    p=m.vertices[m.loops[loop].vertex_index].co
                    uv.data[loop].uv=(p.x+.41*p.y,p.z+.22*p.y)
                    wear.data[loop].color=(max(.0,.31-p.z),soot,damp,age)
                continue
            if mat==ROPE and isinstance(axis,tuple) and axis[0]=='cord':
                _,n,first,lengths,r=axis
                ids=[idx-first for idx in f.vertices]
                cap=len({v//n for v in ids})==1
                f.use_smooth=not cap
                wrap=max(v%n for v in ids)==n-1
                for loop,idx in zip(f.loop_indices,ids):
                    row,j=divmod(idx,n)
                    angle=math.tau*j/n
                    if wrap and j==0:
                        angle=math.tau
                    uv.data[loop].uv=(r*math.cos(angle),r*math.sin(angle)) if cap else (lengths[row],angle*r)
                    wear.data[loop].color=(0.,soot,damp,age)
                continue
            if mat==CLOTH and isinstance(axis,tuple):
                # Разрез по одному меридиану. Пять повторов на широком месте.
                count=axis[1]
                cap=len(f.vertices)>4
                f.use_smooth=not cap
                wrap=max(v%count for v in f.vertices)==count-1
                for loop in f.loop_indices:
                    vid=m.loops[loop].vertex_index
                    p=m.vertices[vid].co
                    j=vid%count
                    if wrap and j==0:
                        j=count
                    uv.data[loop].uv=(p.x,p.y) if cap else (1.2*j/count,p.z)
                    wear.data[loop].color=(max(0.,.68-p.z*3.1),0.,0.,age)
                continue
            if isinstance(axis,tuple) and axis[0]=='hoop':
                u=axis[1].cross(f.center-axis[2]).normalized()
            else:
                u=unit(axis)
            n=f.normal
            endgrain=mat in WOOD and abs(n.dot(u))>.92
            u-=n*u.dot(n)
            if u.length<.05:
                u=n.orthogonal()
            u.normalize()
            v=n.cross(u)
            for loop in f.loop_indices:
                p=m.vertices[m.loops[loop].vertex_index].co
                uv.data[loop].uv=(u.dot(p)+.203*(i%9),v.dot(p)+.413*(i%7))
                at_wheel=name.startswith(('SM_Wagon_','SM_Leiter_','SM_SpareWheel_'))
                grounded=name.partition('_')[2].partition('_')[0] in ('Well','Bench','Trough','Wood','SpareWheel','Barrel',
                    'FireBarrel','Ladder','Wagon','Leiter','Walk','Cart','Stall','Press','Table','Manger')
                mud=min(.93,max(0.,(.51-p.z)*(1.26+.38*math.sin(i)))) if grounded else 0.
                grease=0.
                if at_wheel:
                    hub=abs(abs(p.y)-.79)<.25 and min(math.hypot(p.x-x,p.z-r) for x,r in
                        ((1.12,.59),(-1.12,.62)))<.178
                    grease=.55 if hub else .0
                    if p.z<.26:
                        mud=min(.97,mud+.23)
                if mat in (*WOOD,BARK,STONE,IRON,CLAY):
                    piece.data[loop].uv=(tone if tone is not None else 1.+shade*.64,(4. if endgrain else 2.)+(i*.61803399)%1.)
                    if endgrain:
                        local=p-f.center
                        uv.data[loop].uv=(u.dot(local),v.dot(local))
                if self.weather and mat in (OAK,NEW):
                    exposure,grease=self.weather(p,n)
                    # Полосы Piece 6/8 в общей библиотеке сохраняют семя и торцы дуба.
                    piece.data[loop].uv.y+=4.
                    piece.data[loop].uv.x=max(.69,piece.data[loop].uv.x*(1.-.38*grease))
                    age=exposure+.64*shade
                if mat==SPLIT:
                    # В Godot V перевёрнута. Разброс по U оставляет срез в своей половине.
                    local=p-f.center
                    shift=.36+.19*math.sin(13*i)
                    uv.data[loop].uv=(u.dot(local)+shift,v.dot(local)+(.18 if endgrain else .54))
                if mat==BARK:
                    # Одна проекция на обе половины излома. У дуги нет скачка в середине.
                    uv.data[loop].uv=(p.y+.203*i, (p.x+p.z)*.74+.413*i)
                wear.data[loop].color=(mud,min(1.,soot+grease),min(1.,damp+grease*.74),
                                      min(1.,max(.0,age-shade)))
        bm=bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
        bm.to_mesh(m)
        bm.free()
        m.update()
        m.uv_layers.active_index=0
        m.uv_layers[0].active_render=True
        m.color_attributes.active_color_index=m.color_attributes.find('Wear')
        return m


def asset(name,location,draw,limit):
    scene=bpy.context.scene
    col=bpy.data.collections.new('Game_'+name)
    scene.collection.children.link(col)
    base=bpy.data.objects.new('BASE_Game_'+name,None)
    col.objects.link(base)
    base.location=location
    base.empty_display_size=.13
    base['budget']=list(limit)
    counts=[]
    slots=[]
    for level in (0,1,2,-1):
        batch=Batch(level)
        draw(batch)
        key='COL_'+name if level<0 else f'SM_{name}_LOD{level}'
        m=batch.create(key)
        if level>=0:
            assert len(m.loop_triangles)<=limit[level],(key,len(m.loop_triangles))
            assert len(m.materials)<=(8,5,3)[level],key
            assert min(v.co.z for v in m.vertices)<=.05,(key,min(v.co.z for v in m.vertices))
        o=bpy.data.objects.new(key,m)
        col.objects.link(o)
        o.parent=base
        o.hide_set(level!=0)
        o.hide_render=level!=0
        if level<0:
            o.display_type='WIRE'
        counts.append(len(m.loop_triangles))
        slots.append(len(m.materials))
    print('GAME',name,counts,slots,'budget',limit,flush=True)
    return counts
