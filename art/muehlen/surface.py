"""Игровые сетки. Координаты в метрах. Зерно дерева и ток воды указываются явно."""
from math import tau, cos, sin
from random import Random
from pathlib import Path
import math

import bpy
import bmesh
from mathutils import Vector as V, Matrix

X,Y,Z=(V(v) for v in [(1,0,0),(0,1,0),(0,0,1)])
ZERO=V()
OAK="Oak_Old"
FRESH="Oak_Fresh"
WOOD="Board"
IRON="Iron"
STONE="Rubble"
LIME="Lime"
TILE="Tile"
DARK="Dark"
WATER="Water"
PLANK="Board"
GROUND="Earth"
PALETTE={"Rope":(.27,.22,.15),OAK:(.21,.112,.053),FRESH:(.55,.29,.12),WOOD:(.38,.22,.11),
         WATER:(.10,.28,.31),IRON:(.08,.08,.07),STONE:(.38,.35,.32),LIME:(.84,.77,.61),
         TILE:(.46,.13,.06),DARK:(.021,.016,.012),GROUND:(.21,.14,.07),
         "Clay":(.48,.31,.14),"Grass":(.18,.24,.07),"Bark":(.29,.18,.09),"Ashlar":(.61,.53,.42),"Cobble":(.35,.34,.30),"Sign":(.41,.37,.31),"Foliage":(.12,.25,.04)}


def mat(name):
    key="MAT_"+name
    if key not in bpy.data.materials:
        bpy.data.materials.new(key).diffuse_color=(*PALETTE[name],1)
    return bpy.data.materials[key]


def axis(d):
    return (X,Y,Z)[max(range(3),key=lambda j: abs(d[j]))]


def basis(d):
    u=V(d).normalized()
    v=(Y if abs(u.z)>.94 else Z).cross(u).normalized()
    return Matrix((u,v,u.cross(v))).transposed()


CUBE=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]


class Batch:
    def __init__(self,name,level,root,kind="Solid",wet=False,collision=False):
        self.name="COL_"+name if collision else f"SM_{name}_{kind}_LOD{level}"
        self.root=root
        self.fc=[]
        self.v=[]
        self.attrs=[]
        self.coords={}
        self.rng=Random(1513+sum(map(ord,self.name)))
        self.wet=wet
        self.level=level
        self.collision=collision
        self.replace={}
        self.fine=True
        self.transform=Matrix.Identity(3)
        self.offset=V()

    def add(self,vs,faces,m=OAK,grain=X,age=.53,damp=0.):
        n=len(self.v)
        self.v.extend(self.transform@V(p)+self.offset for p in vs)
        self.fc.extend(tuple(i+n for i in f) for f in faces)
        m=self.replace.get(m,m)
        timber=m in (WOOD,OAK,FRESH,"Bark")
        vary=timber or m in (TILE,"Ashlar")
        strength=self.rng.uniform(.69,1.23) if m==TILE else self.rng.uniform(.80,1.15)
        tone=(strength,self.rng.random() if m!="Ashlar" else 0) if vary else None
        if vary:
            age=min(.98,max(.04,age+self.rng.uniform(-.135,.135)))
        self.attrs.extend([(m,self.transform@V(grain),age,damp,tone)]*len(faces))

    def face(self,points,m,grain=X,top=False,age=.42,damp=0.):
        points=list(map(V,points))
        if top and (points[1]-points[0]).cross(points[2]-points[0]).z<0:
            points.reverse()
        self.add(points,[range(len(points))],m,grain,age,damp)

    def mapped(self,points,m,coords,grain=X,age=.45,damp=0.):
        self.coords[len(self.fc)]=list(coords)
        self.face(points,m,grain,age=age,damp=damp)

    def transfer(self,cell,p,across,up,m="Sign"):
        # sign.png с защитным полем, листва собственного формата.
        low=(16 if m=="Sign" else 1)/2048
        u,v=(cell%4)/4,1-(1+cell//4)/4
        pts=[V(p)+V(across)*i+V(up)*j for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
        self.mapped(pts,m,[(u+low,v+low),(u+.25-low,v+low),(u+.25-low,v+.25-low),(u+low,v+.25-low)])

    def hew(self,p,d,r,m,age,damp):
        # Продольные притуплённые рёбра. У торцов сохраняем плоскости опирания.
        j=max(range(3),key=lambda i:d[i])
        h,a,b=(d[(j+k)%3]/2 for k in range(3))
        center=V(p)
        along,u,v=(r.col[(j+k)%3] for k in range(3))
        verts=[]
        for sign in (-1,1):
            for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                t=self.rng.uniform(.055,.185)*min(a,b)
                for k in ([0,1] if x==y else [1,0]):
                    verts.append(center+sign*h*along+x*(a-t*k)*u+y*(b-t*(1-k))*v)
        faces=[tuple(range(7,-1,-1)),tuple(range(8,16))]
        faces.extend((j,(j+1)%8,(j+1)%8+8,j+8) for j in range(8))
        self.add(verts,faces,m,along,age,damp)

    def box(self,p,d,m=OAK,rot=None,grain=None,age=.53,damp=0.):
        a,b,h=V(d)*.5
        assert min(a,b,h)>0,(self.name,p,d)
        r=rot if rot is not None else Matrix.Identity(3)
        if (self.fine and not self.level and not self.collision and m in (OAK,WOOD,FRESH,"Ashlar")
                and min(d)>.067 and max(d)>.68):
            self.hew(p,d,r,m,age,damp)
            return
        vs=[V(p)+r@V((x,y,z)) for z in (-h,h) for x,y in [(-a,-b),(a,-b),(a,b),(-a,b)]]
        self.add(vs,CUBE,m,r@(axis(d) if grain is None else V(grain)),age,damp)

    def beam(self,p,q,width,depth,m=OAK,**kw):
        v=V(q)-V(p)
        self.box((V(p)+V(q))*.5,(v.length,width,depth),m,basis(v),**kw)

    def cylinder(self,p,q,r,m,n=12,damp=0.,r2=None):
        v=V(q)-V(p)
        a=basis(v)
        vs=[V(pos)+a@V((0,rad*cos(i*tau/n),rad*sin(i*tau/n))) for pos,rad in [(p,r),(q,r2 or r)] for i in range(n)]
        f=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        f.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.add(vs,f,m,v.normalized(),damp=damp)

    def prism(self,loop,d,m,grain=X):
        direct=V(d)
        pts=list(map(V,loop))
        if (pts[1]-pts[0]).cross(pts[2]-pts[0]).dot(direct)<0:
            pts.reverse()
        n=len(pts)
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.add(pts+[p+direct for p in pts],faces,m,grain)

    def copy(self,ob,m,shift=ZERO,damp=0.,axis_local=None):
        data=ob.data
        matx=ob.matrix_world
        direct=matx.to_3x3()@(axis_local if axis_local is not None else axis(ob.dimensions))
        self.add([matx@v.co+shift for v in data.vertices],[p.vertices[:] for p in data.polygons],
                 m,direct.normalized(),damp=damp)

    def finish(self):
        if not self.fc:
            return
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v,[],self.fc)
        mesh.update()
        item=bpy.data.objects.new(self.name,mesh)
        self.root.users_collection[0].objects.link(item)
        # Все координаты игровых сеток уже локальны для своего ассета.
        if not self.collision:
            item.parent=self.root
        if self.collision:
            item.hide_render=True
            item.display_type="WIRE"
            item.hide_set(True)
            return item
        names=sorted({a[0] for a in self.attrs})
        for key in names:
            mesh.materials.append(mat(key))
        mesh.uv_layers.new(name="UVMap")
        if any(a[-1] for a in self.attrs):
            mesh.uv_layers.new(name="Piece",do_init=False)
        mesh.uv_layers.active_index=0
        colors=mesh.color_attributes.new(name="Wear",type="FLOAT_COLOR",domain="CORNER")
        mesh.color_attributes.active_color_index=mesh.color_attributes.find("Wear")
        uv=mesh.uv_layers["UVMap"]
        piece=mesh.uv_layers.get("Piece")
        for f,(m,g,age,damp,tone) in zip(mesh.polygons,self.attrs):
            f.material_index=names.index(m)
            normal=f.normal
            if m in (STONE,"Ashlar",LIME) and abs(normal.z)<.80:
                g=Z.cross(normal)
            u=g-normal*normal.dot(g)
            if u.length<.0001:
                u=normal.orthogonal()
            u.normalize()
            v=normal.cross(u)
            if m==TILE and v.z<0:
                u=-u
                v=-v
            end=m in (OAK,FRESH,WOOD,"Bark") and abs(normal.dot(g.normalized()))>.97
            origin=f.center if end else ZERO
            for index,(k,idx) in enumerate(zip(f.loop_indices,f.vertices)):
                p=self.v[idx]
                uv.data[k].uv=self.coords[f.index][index] if f.index in self.coords else (u.dot(p-origin),v.dot(p-origin))
                if tone:
                    piece.data[k].uv=(tone[0],(4. if end else 2.)+tone[1])
                dirt=.37*max(0.,min(1.,(.52-p.z)/.52))
                humidity=max(damp,.9*max(0.,min(1.,(-2.0-p.z)/1.8)) if self.wet else 0.)
                if m==WATER:
                    dirt=humidity=age=0.
                colors.data[k].color=(dirt,0.,humidity,age)
        assert all(f.area>1e-10 for f in mesh.polygons),self.name
        item["triangles"]=len(mesh.loop_triangles)
        print("GAME",self.name,len(mesh.loop_triangles),len(names))
        if self.level:
            item.hide_set(True)
            item.hide_render=True
        return item


def root(scene,asset,shift=ZERO):
    c=bpy.data.collections.new("Game_"+asset)
    scene.collection.children.link(c)
    obj=bpy.data.objects.new("SITE_"+asset,None)
    c.objects.link(obj)
    obj.location=ZERO
    obj.empty_display_size=.1
    return obj
