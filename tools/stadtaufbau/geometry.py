"""Метры плана (x,z), высота h. Временный срез делаем из исходного GLB, без правки макета."""
import json
from math import hypot
import struct
import numpy as np
import shapely as geo
from plan import read_plan


class Model:
    """Чтение несжатых сеток, которые пишет Blender. Позиции уже в осях Godot."""

    def __init__(self, path):
        raw = path.read_bytes()
        n, tag = struct.unpack_from("<I4s", raw, 12)
        if tag != b"JSON" or raw[:4] != b"glTF":
            raise ValueError(f"{path.name}: нужен GLB")
        self.data = json.loads(raw[20:20+n])
        self.binary = memoryview(raw)[28+n:]
        self.nodes = {item["name"]: item for item in self.data["nodes"] if "mesh" in item}
        self.boxes = None

    def array(self, key):
        acc = self.data["accessors"][key]
        buf = self.data["bufferViews"][acc["bufferView"]]
        dtype = np.dtype({5121:"u1",5123:"<u2",5125:"<u4",5126:"<f4"}[acc["componentType"]])
        components = {"VEC2":2,"VEC3":3,"VEC4":4,"SCALAR":1}[acc["type"]]
        return np.ndarray((acc["count"],components),dtype, self.binary,
            buf.get("byteOffset",0)+acc.get("byteOffset",0),
            (buf.get("byteStride",dtype.itemsize*components),dtype.itemsize))

    def batches(self, name):
        return self.data["meshes"][self.nodes[name]["mesh"]]["primitives"]

    def points(self,name):
        return np.concatenate([self.array(p["attributes"]["POSITION"]) for p in self.batches(name)])

    def pose(self,name):
        node = self.nodes[name]
        x,h,z = node.get("translation",[0,0,0])
        a,b,c,d = node.get("rotation",[0,0,0,1])
        if abs(a)+abs(c) > 1e-5 or node.get("scale",[1,1,1]) != [1,1,1]:
            raise ValueError(f"{name}: ожидались метры и вертикальная ось")
        return np.array([x,z,h]),axes([2*b*d,1-2*b*b])

    def lookup(self,ref):
        if isinstance(ref,str):
            if ref.startswith("SM_Haus_") or ref not in self.nodes or not ref.startswith("SM_"):
                raise ValueError(f"Нужно постоянное имя или точка плана вместо {ref}")
            return ref
        if self.boxes is None:
            keys = [name for name,node in self.nodes.items() if node.get("extras",{}).get("placeholder")]
            centers,frames = zip(*(self.pose(k) for k in keys))
            bounds = np.array([self.bounds(k) for k in keys])[:,:,[0,2]]
            self.boxes = np.array(keys),np.array(centers)[:,:2],np.array(frames),bounds
        keys,centers,frames,bounds = self.boxes
        local = np.einsum("ni,nij->nj",ref-centers,frames)
        hits = keys[np.all((local>bounds[:,0]) & (local<bounds[:,1]),axis=1)].tolist()
        if len(hits)!=1:
            raise ValueError(f"Точка {ref} должна выбрать одну коробку, найдены {hits}")
        return hits[0]

    def bounds(self,name):
        accessors = [self.data["accessors"][p["attributes"]["POSITION"]] for p in self.batches(name)]
        return np.min([a["min"] for a in accessors],axis=0), np.max([a["max"] for a in accessors],axis=0)

    def triangles(self,name,walkable_only=False):
        for part in self.batches(name):
            material = self.data["materials"][part["material"]]["name"] if "material" in part else ""
            if name.startswith("COL_") and material in {"MAT_Water","MAT_Foliage"}:
                raise ValueError(f"{name}: {material} в коллизии")
            if walkable_only and material in {"MAT_Water","MAT_Foliage"}:
                continue
            attrs = part["attributes"]
            points = self.array(attrs["POSITION"])
            normal = self.array(attrs["NORMAL"])
            faces = self.array(part["indices"]).reshape(-1,3)
            yield points,normal,faces

    def floor(self,name,walkable_only=False):
        batches = [v[f] for v,_,f in self.triangles(name,walkable_only)]
        if not batches:
            raise ValueError(f"{name}: нет ходовой поверхности")
        return Surface(np.concatenate(batches))


def unit(direction):
    direction = np.asarray(direction,float)
    length = hypot(*direction)
    if length < 1e-6 or not np.isfinite(length):
        raise ValueError("Нулевое направление оси")
    return direction/length


def axes(front):
    x,z = unit(front)
    return np.array([[z,x],[-x,z]])


def weights(tri,p):
    return np.linalg.solve(np.vstack((tri[:,[0,2]].T,np.ones(3))),[*p,1.])


class Surface:
    def __init__(self,triangles):
        projected = geo.polygons(triangles[:,:,[0,2]])
        keep = geo.area(projected)>1e-9
        self.triangles = triangles[keep]
        self.polygons = projected[keep]
        self.tree = geo.STRtree(self.polygons)

    def height(self,p,eps=.0001):
        ids = self.tree.query(geo.Point(p),predicate="dwithin",distance=eps)
        if not len(ids):
            raise ValueError(f"Нет опоры под {p}")
        result = [weights(self.triangles[i],p) @ self.triangles[i,:,1] for i in ids]
        return float(max(result))


def trim_ground(vertices,normals,faces,cut,seam):
    """Пересекаем только треугольники на границе. Интерполируем исходную высоту и сглаженные нормали."""
    points = vertices[faces][:,:,[0,2]]
    x,z,u,v = cut.bounds
    marked = np.flatnonzero((points[:,:,0].min(1)<=u)&(points[:,:,0].max(1)>=x)&
                            (points[:,:,1].min(1)<=v)&(points[:,:,1].max(1)>=z))
    keep = np.ones(len(faces),bool)
    added, extra, indices = [],[],[]
    for i in marked:
        poly = geo.Polygon(points[i])
        if not cut.intersects(poly) or poly.area<1e-10:
            continue
        remain = poly.difference(cut)
        if abs(poly.area-remain.area)<1e-12:
            continue
        keep[i] = False
        for p in geo.get_parts(remain):
            if p.area<=1e-10:
                continue
            for t in geo.get_parts(geo.constrained_delaunay_triangles(p)):
                if t.area < 1e-10:
                    continue
                new = np.array(t.exterior.coords[:3])
                if t.exterior.is_ccw!=poly.exterior.is_ccw:
                    new = new[::-1]
                start = len(vertices)+len(added)
                for q in new:
                    w = weights(vertices[faces[i]],q)
                    h = float(w @ vertices[faces[i],1])
                    added.append((q[0],h,q[1]))
                    normal = w @ normals[faces[i]]
                    extra.append(normal/np.linalg.norm(normal))
                    if cut.boundary.distance(geo.Point(q))<1e-6:
                        seam[tuple(q)] = h
                indices.append([start,start+1,start+2])
    if not added:
        return vertices,normals,faces[keep]
    return np.vstack((vertices,added)),np.vstack((normals,extra)),np.vstack((faces[keep],indices))


def side(p):
    return np.array([-p[1],p[0]])


def subtract(vertices,mask):
    """Разность треугольника и вертикальной выпуклой призмы, включая отвесные поверхности стены."""
    current = list(vertices)
    for a,b in zip(mask,np.roll(mask,-1,axis=0)):
        if len(current)<3:
            return
        n = side(b-a)
        positive,negative = [],[]
        p = current[-1]
        d = (p[[0,2]]-a) @ n
        for q in current:
            e = (q[[0,2]]-a) @ n
            if (d>=0)!=(e>=0):
                r = p+(q-p)*(d/(d-e))
                positive.append(r)
                negative.append(r)
            (positive if e>=0 else negative).append(q)
            p,d = q,e
        for i in range(1,len(negative)-1):
            yield np.array([negative[0],negative[i],negative[i+1]])
        current = positive


def trim_wall(vertices,normals,faces,masks):
    out = np.hstack((vertices,normals))[faces].astype(float)
    for mask in masks:
        xy = out[:,:,[0,2]]
        overlap = ((xy.min(1)<=mask.max(0)) & (xy.max(1)>=mask.min(0))).all(1)
        clipped = [t for tri in out[overlap] for t in subtract(tri,mask)]
        out = np.concatenate((out[~overlap],np.asarray(clipped).reshape(-1,3,6)))
        edge = out[:,1:,:3]-out[:,:1,:3]
        out = out[np.linalg.norm(np.cross(edge[:,0],edge[:,1]),axis=1)>1e-8]
    out = out.reshape(-1,6)
    return out[:,:3],out[:,3:],np.arange(len(out)).reshape(-1,3)


def wall_axes():
    plan = {o["id"]:o["subs"][0][0] for o in read_plan()["L60"]}
    names = {"SM_Stadtmauer":"stadtmauer", "SM_Schlossmauer":"schlossmauer",
             "SM_Schlossmauer_Stadt":"schlossmauer-stadt",
             "SM_Schlossmauer_Ost_Sued":"schlossmauer-ost-sued", "SM_Schlosswehrgang":"schlosswehrgang"}
    return {name:geo.LineString(plan[key][::-1] if key=="stadtmauer" else plan[key])
            for name,key in names.items() if key in plan}


def section(item,model,ground,lines):
    path = np.array(item["path"],float)
    width = float(item["width"])
    walk = float(item["walk_height"]) if item["walk_height"] is not None else 0
    line = geo.LineString(path)
    matches = [key for key,axis in lines.items() if axis.buffer(.01).covers(line)]
    if len(matches)!=1:
        raise ValueError("Участок должен соответствовать одной оси L60")
    item["axis"] = matches[0]
    axis = lines[matches[0]]
    a,b = [axis.project(geo.Point(p)) for p in path[[0,-1]]]
    if width<=0 or walk<0 or b-a<=0 or abs(line.length-(b-a))>.01:
        raise ValueError("Секция должна идти по L60 с каждым изломом, город справа")
    length = model.nodes["COL_"+item["asset"]]["extras"]["plot"]
    if abs(json.loads(length)["length_m"]-line.length)>.01 or abs(item.get("length_m",line.length)-line.length)>.01:
        raise ValueError("Длина секции не совпадает с length_m")
    tangent = [unit(d) for d in np.diff(path,axis=0)]
    for point in axis.coords:
        distance = axis.project(geo.Point(point))
        if a+.01<distance<b-.01 and np.linalg.norm(path-point,axis=1).min()>.01:
            raise ValueError("Пропущен излом L60")
    normals = [side(d) for d in tangent]
    # Срезы задают направление плоскости. Их вылет приводим к реальной ширине.
    cuts = [unit(item["cuts"][0])]
    cuts += [unit(a+b) for a,b in zip(normals,normals[1:])]
    cuts.append(unit(item["cuts"][1]))
    for i,n in enumerate(cuts):
        dot = n @ normals[min(i,len(normals)-1)]
        if abs(dot)<.2:
            raise ValueError("Продольный срез стены")
        cuts[i] = n/dot
    origin = np.array(item["origin"])
    basis = axes(item["front"])
    col = model.points("COL_"+item["asset"])
    xy = col[:,[0,2]] @ basis.T+origin[:2]
    h = col[:,1]+origin[2]
    for i,(p,n) in enumerate(zip(path,cuts)):
        for edge in (p+width*.5*n,p-width*.5*n):
            hits = h[np.linalg.norm(xy-edge,axis=1)<.01]
            if not len(hits) or min(hits)>ground.height(p)+.01 or max(hits)<ground.height(p)+walk-.01:
                raise ValueError(f"Стык {i} коллизии стены расходится с осью или рельефом")
    for level in range(3):
        v = model.points("SM_%s_LOD%d" % (item["asset"],level))
        pts = v[:,[0,2]] @ basis.T+origin[:2]
        for i in (0,-1):
            n = unit(cuts[i])
            if not (np.abs((pts-path[i]) @ side(n))<.01).any():
                raise ValueError(f"Срез {i} LOD{level} не доходит до стыка")
    item["stations"] = [[*p,ground.height(p)] for p in path]
    masks = []
    for p,q,n,m in zip(path,path[1:],cuts,cuts[1:]):
        reach = max(2.,width)
        masks.append(np.array([p-n*reach,q-m*reach,q+m*reach,p+n*reach]))
    return (a,b),masks


def write_patch(path,batches):
    layout = []
    with path.open("wb") as stream:
        for index,(vertices,normals,faces) in enumerate(batches):
            if not len(faces):
                continue
            layout.append([index,len(vertices),faces.size])
            for data in (vertices,normals):
                stream.write(np.asarray(data,"<f4").tobytes())
            # GLB и Godot имеют противоположные правила порядка обхода грани.
            stream.write(np.asarray(faces[:,[0,2,1]],"<i4").tobytes())
    return layout
