"""Обмер сохранённой сборки. Обнаруженные конструктивные проблемы входят в отчёт.
Если нарушена целостность файла или привязка сечений, сам тест завершается ошибкой.
"""
import sys
from pathlib import Path
from collections import Counter
from functools import lru_cache

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey import BED_WIDTH, BED_LENGTH, DITCH, STREAM, STATIONS, SPACING, SLOPE


def mesh(key):
    return bpy.data.objects["SM_"+key].data


def xyz(key):
    return np.array([v.co[:] for v in mesh(key).vertices],float)


@lru_cache(None)
def geometry(key):
    """Нумерация связанных компонентов в порядке минимального индекса вершины."""
    m = mesh(key)
    adj = [[] for _ in m.vertices]
    for e in m.edges:
        i,j = e.vertices
        adj[i].append(j)
        adj[j].append(i)
    index = np.full(len(adj),-1)
    count = 0
    for i in range(len(adj)):
        if index[i] != -1:
            continue
        index[i] = count
        todo = [i]
        while todo:
            for j in adj[todo.pop()]:
                if index[j] == -1:
                    index[j] = count
                    todo.append(j)
        count += 1
    tris = np.array([tuple(t.vertices) for t in m.loop_triangles])
    bvh = BVHTree.FromPolygons([v.co for v in m.vertices],tris.tolist(),all_triangles=True)
    return bvh,index[tris[:,0]],index,count


def contacts(first, second):
    """Пары связанных частей с общими точками треугольников. Внутри объекта — без самих себя."""
    a,ci,_,_ = geometry(first)
    b,cj,_,_ = geometry(second)
    return {(int(ci[i]),int(cj[j])) for i,j in a.overlap(b) if first!=second or ci[i]<cj[j]}


def inspect_scenes():
    for s in (bpy.data.scenes['01_Growth'],bpy.data.scenes['02_Banks']):
        bpy.context.window.scene = s
        s.frame_set(1)
        groups = {}
        closed = open_faces = 0
        objs = [o for o in s.objects if o.type=="MESH"]
        base = {o.name:o.location.copy() for o in objs}
        for o in objs:
            assert o.name.startswith("SM_") and (o.scale.x,o.scale.y,o.scale.z)==(1.,1.,1.)
            m = o.data
            bm = bmesh.new()
            bm.from_mesh(m)
            assert all(v.link_faces for v in bm.verts), o.name
            assert min(f.calc_area() for f in bm.faces)>1e-10, o.name
            assert all(len(e.link_faces)<=2 for e in bm.edges),o.name
            if any(e.is_boundary for e in bm.edges):
                open_faces += 1
                assert o.name.endswith(("_Crown","_Grasses","_Level","_Blades","_Hearts","_Leaves")),o.name
            else:
                closed += 1
                assert bm.calc_volume(signed=True)>0, o.name
            bm.free()
            groups.setdefault(o["sample"],[0]*3)[o["layer"]-1]+=len(m.loop_triangles)
        for k,v in groups.items():
            print(k,*v,"total",sum(v))
        for frame in range(1,66):
            s.frame_set(frame)
            for o in objs:
                d = o.location-base[o.name]
                assert max(abs(d.x),abs(d.y)) < 1e-5 and -.00001<=d.z<=o["lift"]+.00001, o.name
                if frame==65:
                    assert abs(d.z-o["lift"])<1e-5, o.name
        print(s.name,"closed/open",closed,open_faces,"all 65 frames checked")
        s.frame_set(1)
    assert mesh("WillowSite_Crown")==mesh("Willow_Crown")


def sections():
    for key,r in (("Ditch",DITCH),("Stream",STREAM)):
        v = xyz(key+"_Cut")
        assert np.allclose(np.ptp(v[:,:2],0),[16,20])
        err = 0.
        for s,row in zip(STATIONS,r.rows):
            test = v[(v[:,1]==s)&(v[:,2]>-1.34)]
            test = test[np.argsort(test[:,0])]
            err = max(err, np.max(abs(test[:,0]-r.x)),np.max(abs(test[:,2]+r.origin-row)))
        assert err < .00001
        print(key,"profile error mm",round(err*1000,5))
        top = xyz(key+"_Grasses")
        print(key,"excess at ends m",round(max(abs(top[:,1]))-10,4))
    water = xyz("Stream_Level")
    assert np.allclose(np.ptp(water[:,:2],0),[7,20])
    h = water[water[:,0]>0]
    h = h[np.argsort(h[:,1])]
    print("Stream fall mm",round(1000*(h[0,2]-h[-1,2]),2),"flat m",
          sum(abs(np.diff(h[:,2]))<.00001),"rise m",max(np.diff(h[:,2])))
    print("Stream water height at endpoints from datum", h[[0,-1],2]+STREAM.origin)
    for k in ("Ditch_Sod","Stream_Fill"):
        m = mesh(k)
        faces = Counter(tuple(sorted(tuple(round(a,5) for a in m.vertices[i].co) for i in f.vertices))
                        for f in m.polygons)
        print(k,"matching faces",sum(n-1 for n in faces.values()))
        assert max(faces.values())==1
    levels = STREAM.level(np.arange(-12.,26.))
    assert np.all(np.diff(levels)<0.) and np.all(np.diff(h[:,2])<0.)
    assert np.allclose(levels[2:23], h[:,2]+STREAM.origin,atol=1e-6,rtol=0.)
    print("minimum fall including neighbours (mm/m)", round(-1000*max(np.diff(levels)),4))

def surface_distance(first,second):
    """Расстояние вершин первой детали по нормали ближайшей грани второй."""
    from mathutils import Vector
    tree = geometry(second)[0]
    out = []
    for q in xyz(first):
        p = Vector(q)
        closest, normal, _, dist = tree.find_nearest(p)
        out.append(dist if (p-closest).dot(normal)>=0 else -dist)
    return np.array(out)


def close_view():
    stake = "Vine_Stickel"
    for part in ("Bow","Shoots","Bindings","Roots","Leaves"):
        key = "Vine_"+part
        delta = surface_distance(key,stake)
        components = geometry(key)[2]
        print(key,"inside count, ids, depth in mm (negative for clearance)",
              int(sum(delta<0)),np.unique(components[delta<0]),round(-delta.min()*1000,2))
    tie = geometry("Vine_Bindings")[2]==2
    for where in (stake,"Vine_Shoots"):
        print("upper loop min vertex distance (unsigned)",where,"mm",round(1000*abs(surface_distance("Vine_Bindings",where)[tie]).min(),2))
    east = []
    for part in ("Stock","Limbs","Shoots","Crown"):
        m = mesh("Apple_"+part)
        east.extend(v.co.x for v in m.vertices if v.co.z<=1.78)
        for tri in m.loop_triangles:
            for a,b in tri.edge_keys:
                p,q = m.vertices[a].co,m.vertices[b].co
                if (p.z<=1.78)!=(q.z<=1.78):
                    east.append(p.lerp(q,(1.78-p.z)/(q.z-p.z)).x)
    print("apple straight clearance to bed east below head m",round(4.-BED_WIDTH/2-max(east),3))
    # На изгибе лозы есть длинная грань. Все её вершины могут быть снаружи кола.
    stake_bvh = geometry(stake)[0]
    depth = 0.
    for tri in mesh("Vine_Bow").loop_triangles:
        a,b,c = (mesh("Vine_Bow").vertices[j].co for j in tri.vertices)
        for k in range(25):
            for j in range(25-k):
                p = a+(b-a)*(j/24)+(c-a)*(k/24)
                near,normal,_,_ = stake_bvh.find_nearest(p)
                depth = max(depth,(near-p).dot(normal))
    print("bow sampled penetration mm",round(depth*1000,1))
    assert depth < .001
    for part in ("Bow","Shoots","Roots","Leaves"):
        assert not contacts("Vine_"+part,stake),part
    assert len(contacts("Vine_Bindings",stake))==3
    assert {i for i,j in contacts("Vine_Bindings","Vine_Bow")} >= {0,1}
    assert 2 in {i for i,j in contacts("Vine_Bindings","Vine_Shoots")}
    # При забивке самое опасное место под землёй — проекция полной толщины кола.
    # Расстояние от оси до выпуклой оболочки каждого компонента корня.
    root = xyz("Vine_Roots")[:,:2]-[.1,0.]
    index = geometry("Vine_Roots")[2]
    safe = []
    for i in np.unique(index):
        v = root[index==i]
        angles = np.arange(360)*np.pi/180.
        normals = np.array([np.cos(angles),np.sin(angles)])
        safe.append((v @ normals).min(axis=0).max()-.038)
    assert min(safe)>0.
    print("driving clearance lower bound mm",round(min(safe)*1000,1))
    hits = {i for i,j in contacts("Willow_Limbs","Willow_Stock")}
    index, count = geometry("Willow_Limbs")[2:]
    assert len(hits)==count
    for i in sorted(set(range(count))-hits):
        d = surface_distance("Willow_Limbs","Willow_Stock")[index==i]
        print("willow limb",i,"other limb contacts",sorted(pair for pair in contacts("Willow_Limbs","Willow_Limbs") if i in pair),
              "nearest vertex mm",round(min(d)*1000,1))
    # При сравнении разных вилок исключаем зону общего основания ветвей.
    for tree in ("Apple","Willow"):
        key = tree+"_Limbs"
        pts = xyz(key)
        groups = geometry(key)[2]
        unit = 7 if tree=="Apple" else 6
        lines = [pts[groups==i].reshape(-1,unit,3).mean(1) for i in range(geometry(key)[-1])]
        for level in [0,1]:
            distance,i,j = min((np.linalg.norm(a[level]-b[level]),i,j)
                               for i,a in enumerate(lines) for j,b in enumerate(lines) if i<j)
            print(key,"closest axes ring",level,"mm",round(distance*1000,2),i,j)
    apple_radius = np.linalg.norm(xyz("Apple_Crown")[:,:2],axis=1).max()
    bed_radius = np.linalg.norm(xyz("Bed_Ridge")[:,:2],axis=1).max()
    print("Apple and bed enclosing radii, minimum gap m",np.round([apple_radius,bed_radius,4-apple_radius-bed_radius],4))
    # Объёмная полоса по восточной щеке в месте плетня.
    print("weave touches post pairs",sorted(contacts("Stream_Weave","Stream_Posts"))[:12])
    rows = geometry("Stream_Weave")[2]
    weave = xyz("Stream_Weave")
    for mode in ("upper","lower"):
        peaks = []
        for i in (range(15,18) if mode=="upper" else range(3)):
            v = weave[rows==i]
            peaks.extend(v[:,2]+STREAM.origin-np.interp(v[:,1],STATIONS,STREAM.axis))
        if mode=="lower":
            assert min(peaks)<0 and max(peaks)<.025
        print("weave",mode,"relative to water m",round(min(peaks),3),round(max(peaks),3))
    # Горизонтальные расстояния между проекциями листьев при посадке с заданным шагом.
    pts = xyz("Vine_Leaves")
    for k in (0,1):
        gap = SPACING-np.ptp(pts[pts[:,2]<1.78,k])
        print("vine axis",k,"clear straight strip to h1.78, m",round(gap,4))


def plants():
    for k in ("Apple","Willow"):
        leaf, limb = k+"_Crown",k+"_Limbs"
        pts = xyz(leaf)
        print(k,"crown X/Y/Z span",np.ptp(pts,0).round(3),"height",round(max(pts[:,2]),3))
        print("  attachments to stock",len(contacts(limb,k+"_Stock")),"of",geometry(limb)[-1],
              "limb pairs",len(contacts(limb,limb)))
        pairs = contacts(leaf,leaf)
        print("  leaf pairs",len(pairs),"touching",len({i for pair in pairs for i in pair}),"of",geometry(leaf)[-1])
        print("  leaf to shoot",len({i for i,j in contacts(leaf,k+"_Shoots")}))
        lengths = np.linalg.norm(pts[4::5]-pts[::5],axis=1)
        widths = np.linalg.norm(pts[3::5]-pts[1::5],axis=1)
        print("  single blade length/w, median mm",np.median(lengths*1000).round(1),np.median(widths*1000).round(1))
    v = xyz("Vine_Leaves")
    print("Vine width",np.ptp(v,0).round(4),"strip clearance", (SPACING-np.ptp(v,0)[:2]).round(4))
    print("Vine stick buried, top",np.round(np.array([min(xyz("Vine_Stickel")[:,2]),
          max(xyz("Vine_Stickel")[:,2])])-.1*SLOPE[0],4))
    for a,b in (("Bow","Stickel"),("Shoots","Stickel"),("Bindings","Stickel"),("Bindings","Bow"),
                ("Bindings","Shoots"),("Roots","Stickel"),("Leaves","Stickel"),("Leaves","Leaves")):
        hits = contacts("Vine_"+a,"Vine_"+b)
        print(a,b,len(hits),sorted(hits)[:15])
    for a in ("Bed_Blades","Bed_Hearts"):
        hits = contacts(a,a)
        n = geometry(a)[-1]//8
        across = {(i//n,j//n) for i,j in hits if i//n!=j//n}
        assert not across
        print(a, "intersections within rosette",sum(i//n==j//n for i,j in hits),
              "between rosettes",sorted(across),"attachments",len(contacts(a,"Bed_Cabbage")))
    print("Ridge edges clearance mm",((np.array([BED_WIDTH,BED_LENGTH])*.5-
          np.max(abs(xyz("Bed_Blades")[:,:2]),axis=0))*1000).round(1))


def reinforcement():
    for a,b in (("Weave","Posts"),("Weave","Weave"),("Weave","Fill"),("Posts","Fill")):
        hits=contacts("Stream_"+a,"Stream_"+b)
        print(a,b,len(hits),"components",len({i for i,j in hits}),"and",len({j for i,j in hits}))
    assert not contacts("Stream_Weave","Stream_Weave")
    assert len(contacts("Stream_Weave","Stream_Posts"))==25*6
    assert len(contacts("Stream_Weave","Stream_Cut"))==18
    depths = surface_distance("Stream_Weave","Stream_Posts")
    hits = geometry("Stream_Weave")[0].overlap(geometry("Stream_Posts")[0])
    weave_mesh = mesh("Stream_Weave")
    tree = geometry("Stream_Posts")[0]
    depth = 0.
    for i in {i for i,j in hits}:
        a,b,c = (weave_mesh.vertices[k].co for k in weave_mesh.loop_triangles[i].vertices)
        for k in range(13):
            for j in range(13-k):
                p = a+(b-a)*(j/12)+(c-a)*(k/12)
                near,normal,_,_ = tree.find_nearest(p)
                depth = max(depth,(near-p).dot(normal))
    assert depth < .003
    print("weave vertices in posts, sampled depth mm",sum(depths<0),round(1000*depth,1))
    print("Sod/pin intersections",len(contacts("Ditch_Sod","Ditch_Pins")))
    # Считаем неиспользованные элементы отдельно от пересечений с грунтом.
    for a,b in (("Ditch_Pins","Ditch_Cut"), ("Stream_Posts","Stream_Cut"), ("Stream_Weave","Stream_Cut")):
        print(a,"contacts with ground",len(contacts(a,b)), "of",geometry(a)[-1])
    weave = xyz("Stream_Weave")
    inside_water = weave[:,0] < STREAM.toe
    print("Stream sticks x into channel, max mm",round(1000*(STREAM.toe-min(weave[:,0])),1),
          "vertices in plan",int(inside_water.sum()))
    rows = geometry("Stream_Weave")[2]
    lengths = []
    for i in range(geometry("Stream_Weave")[-1]):
        line = weave[rows==i].reshape(-1,4,3).mean(1)
        lengths.append(np.linalg.norm(np.diff(line,axis=0),axis=1).sum())
    print("wattle rod length range",round(min(lengths),3),round(max(lengths),3))


if __name__ == "__main__":
    inspect_scenes()
    sections()
    plants()
    reinforcement()
    close_view()
