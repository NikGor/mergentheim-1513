"""Вырез по отметкам SM_Boden_Stadt. Кромка измеряется на треугольниках текущего GLB."""
import json
import struct
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import frame as f
import scheme as s


def edges(points):
    raw=(s.HERE.parents[1]/"game/assets/stadt.glb").read_bytes()
    size=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+size])
    def array(i):
        a=doc["accessors"][i]
        buf=doc["bufferViews"][a["bufferView"]]
        t=np.dtype({5121:"u1",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]])
        n=3 if a["type"]=="VEC3" else 1
        return np.ndarray((a["count"],n),t,raw,28+size+buf.get("byteOffset",0)+a.get("byteOffset",0),
                          (buf.get("byteStride",n*t.itemsize),t.itemsize))
    obj=next(o for o in doc["nodes"] if o["name"]=="SM_Boden_Stadt")
    assert "translation" not in obj
    tri=np.concatenate([array(pr["attributes"]["POSITION"])[array(pr["indices"]).reshape(-1,3)]
                        for pr in doc["meshes"][obj["mesh"]]["primitives"]])
    lo,hi=tri.min(1)[:,[0,2]],tri.max(1)[:,[0,2]]
    result=[]
    for p in s.city(points):
        sel=tri[((lo-.001<=p)&(hi+.001>=p)).all(1)].astype(float)
        a,b,c=sel.transpose(1,0,2)
        m=np.stack([b-a,c-a],axis=-1)[:,[0,2]]
        mask=abs(np.linalg.det(m))>1.e-10
        coords=np.einsum("nij,nj->ni",np.linalg.inv(m[mask]),p-a[mask][:,[0,2]])
        w=np.column_stack([1-coords.sum(1),coords])
        k=w.min(1).argmax()
        assert w[k].min()>-1.e-3,p
        result.append(w[k]@sel[mask][k,:,1]-s.LEVEL)
    return np.array(result)


def inside(p,q):
    a,b=q,np.roll(q,-1,axis=0)
    return (
        np.sum(((a[:,1]>p[1])!=(b[:,1]>p[1])) &
               (p[0]<a[:,0]+(p[1]-a[:,1])*(b[:,0]-a[:,0])/(1.e-20+(b[:,1]-a[:,1]))))%2)


def tiles():
    # Только верхние поверхности. У воды замкнутое отверстие над всем островом.
    outline=s.land_ring()
    inner=np.asarray(s.ISLAND,float)
    bank=s.bank(11.8)
    base=s.bank(10.85)
    rim=np.array(inner)*[1.012,1.010]-[0,.21]
    points=[]
    constraints=[]
    def line(poly,closed=True):
        k=len(points)
        points.extend(poly)
        constraints.extend((k+j,k+(j+1)%len(poly)) for j in range(len(poly)-int(not closed)))
    for q in (outline,bank,base,rim,inner,s.rect(-2.55,-31,2.55,-17.8)):
        line(q)
    line([(-27.5,11.6),(38,11.6)],False)
    line([(-2.58,0),(-2.58,16),(2.58,16),(2.58,0)],False)
    line([(5.10,11.6),(5.10,66.926)],False)
    line([(5.58,11.6),(5.58,66.825)],False)
    for x in range(-24,37,4):
        for y in range(13,66,4):
            if inside((x,y),inner):
                points.append([x,y])
    # У входа в храм и у лотка нужны свои вершины для следов сырости в Wear.
    # Они остаются в плоскости проектного уклона, включая границы накладок.
    for x in np.arange(-12.93,6.14,.42):
        for y in np.arange(37.14,43.30,.406):
            points.append([x,y])
    for y in np.arange(14.03,62.01,1.25):
        for x in (4.65,5.04,5.36,5.62,6.1):
            points.append([x,y])
    raw,_,faces,*_=delaunay_2d_cdt([Vector(v) for v in points],constraints,[],0,.0001)
    xy=np.array(raw)
    dz=np.full(len(xy),s.BED)
    k=len(outline)
    dz[:k]=edges(outline)
    dz[k:k+len(bank)]=s.WATER-.04
    a=k+len(bank)+len(base)+len(rim)
    # Индексы входных точек сохраняются в отсутствие дублей.
    assert np.allclose(xy[:a],points[:a])
    for i,(x,y) in enumerate(xy[a:],a):
        if y<-10:
            dz[i]=s.APPROACH*min(1,max(0,(-17.8-y)/13.2))
        else:
            dz[i]=s.court([x,y])
    groups={}
    for t in faces:
        p=xy[t].mean(axis=0)
        if not inside(p,outline):
            continue
        x,y=p
        mat="Earth"
        if inside(p,inner):
            if abs(x)<2.57 and y<16 or 5.1<x<5.58 and 11.6<y<67:
                mat="Cobble"
            elif y>16:
                mat="Earth"
        elif inside(p,rim):
            mat="Rubble"
        elif inside(p,bank):
            mat="Earth"
        elif abs(x)<=2.55 and -31<y<-17.79:
            mat="Cobble"
        else:
            mat="Grass"
        groups.setdefault(mat,[]).append(t)
    v=np.column_stack([xy,dz])
    for mat,faces in groups.items():
        keys,ind=np.unique(np.array(faces),return_inverse=True)
        yield f.Piece("surface","court",mat,v[keys],ind.reshape(-1,3).tolist(),np.zeros(3)),mat,(0,3)
