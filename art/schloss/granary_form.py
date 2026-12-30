"""Проверка формы каменного амбара, только во временной копии двора."""
import json
from pathlib import Path
import sys


def study(folder):
    import layout as m
    import numpy as np
    import shapely as sh
    from granary_plan import WIDTH,LENGTH,EAVE,RIDGE,DOORS,SLITS,HATCHES,door

    # Юго-западная точка. Сохраняем малую косину угла исходного контура.
    nw,ne,se,sw=np.array(m.C["wirtschaft-2"]["outline"])
    u=(se-sw)/WIDTH
    v=(nw-sw)/LENGTH
    base=m.GROUND.height(sw)+.019
    def pos(x,y,z):
        return [*(sw+x*u+y*v)*[1,-1],z+base]
    assert np.linalg.norm(sw+WIDTH*u+LENGTH*v-ne)<.001
    for lod,limit in enumerate((20000,5000,600)):
        m.frame("granary","GranaryStudy","terrain",[],[0,0],[0,-1],0)
        def wall(point,span,gable,side):
            mid=span/2
            outline=[(0,-1.05),(span,-1.05),(span,EAVE)]
            if gable:
                outline.append((mid,RIDGE))
            outline.append((0,EAVE))
            face=sh.Polygon(outline)
            # У всех проёмов в ближних двух пробах есть откосы. На дальней
            # сохраняем только силуэт и тёмные плоскости.
            def solid(mat,poly,front,rear):
                coords=list(poly.exterior.coords[:-1])
                n=len(coords)
                ids={q:i for i,q in enumerate(coords)}
                tris=[[ids[tuple(q)] for q in tri] for tri in m.triangles(poly)]
                faces=tris+[[j+n for j in f] for f in tris]
                faces+=[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]
                m.add(mat,[point(x,t,z) for t in (front,rear) for x,z in coords],faces,"0")
            def hole(poly,mat,depth):
                nonlocal face
                assert face.contains(poly)
                if lod==2:
                    solid(mat,poly,-.026,.018)
                    return
                face=face-poly
                solid(mat,poly,depth,depth+.07)
            if side in ("south","west"):
                for x in ([mid] if gable else DOORS):
                    profile=door(x,3.54 if gable else 3.12)
                    if lod:
                        profile=profile[:2]+profile[2::(5 if lod==2 else 4)]
                    portal=sh.Polygon(profile)
                    hole(portal,m.OAK,.24)
                    if lod!=2:
                        for k in (-1,1):
                            a=x+k*(1.77 if gable else 1.56)
                            l,r=sorted((a,a+k*.24))
                            solid("Limestone",sh.box(l,-.09,r,2.78),-.028,.20)
                        lower=np.array(profile[2:])
                        upper=lower.copy()
                        upper[:,0]+=.24*(lower[:,0]-x)/(lower[0,0]-x)
                        upper[:,1]+=.31
                        upper[[0,-1],1]=2.78
                        solid("Limestone",sh.Polygon(np.vstack([lower,upper[::-1]])),-.028,.24)
                        # Короткий съезд к уровню естественного грунта.
                        half=1.77 if gable else 1.56
                        def ramp(y):
                            ground=m.GROUND.height(np.array(point(x,y,0)[:2])*[1,-1])-base
                            return [point(x-half,y,-.66),point(x+half,y,-.66),
                                    point(x+half,y,ground-.04 if y<0 else .008),
                                    point(x-half,y,ground-.04 if y<0 else .008)]
                        m.loft("Mortar",ramp(-2.42),ramp(.24),"0")
                    for z in (HATCHES if gable else (4.14,)):
                        w=.76 if gable else .71
                        hole(sh.box(x-w,z,x+w,z+(1.68 if gable else 1.66)),m.OAK,.16)
                        if lod==0:
                            solid("Limestone",sh.box(x-w-.09,z-.105,x+w+.09,z),-.095,.16)
            vents=SLITS[::2] if side=="east" and lod==2 else SLITS
            for x in ([2.12,span-2.12] if gable else vents):
                for z in ((1.67,4.30) if gable else (1.66,4.35)):
                    hole(sh.box(x-.13,z,x+.13,z+.81),"Dark",.31)
            # Общие вершины лицевой плоскости и торцов, включая контуры отверстий.
            coords=[]
            edges=[]
            for ring in [face.exterior,*face.interiors]:
                i=len(coords)
                coords.extend(ring.coords[:-1])
                edges.extend((j,j+1 if j+1<len(coords) else i) for j in range(i,len(coords)))
            n=len(coords)
            ids={q:i for i,q in enumerate(coords)}
            tris=[[ids[tuple(q)] for q in tri] for tri in m.triangles(face)]
            faces=tris+[[j+n for j in f] for f in tris]+[[a,b,b+n,a+n] for a,b in edges]
            m.add("Mortar",[point(x,t,z) for t in (0,.39) for x,z in coords],faces,"0")
        wall(pos,WIDTH,True,"south")
        wall(lambda x,t,z:pos(t,x,z),LENGTH,False,"west")
        wall(lambda x,t,z:pos(x,LENGTH-t,z),WIDTH,True,"north")
        wall(lambda x,t,z:pos(WIDTH-t,x,z),LENGTH,False,"east")
        for a in (-.26,WIDTH+.26):
            roof=np.array([pos(x,y,z) for x,z,y in [(a,EAVE-.12,-.29),(a,EAVE-.12,LENGTH+.29),
                   (WIDTH/2,RIDGE+.22,LENGTH+.29),(WIDTH/2,RIDGE+.22,-.29)]])
            m.loft("Tile",roof-[0,0,.19],roof,"0")
        cost=sum(len(f)-2 for _,_,ff,_,_ in m.parts for f in ff)
        assert cost<=limit,(lod,cost)
        print("Проба амбара",lod,cost,limit)
        (folder/f"grain{lod}.json").write_text(json.dumps(dict(parts=m.parts)))


if __name__=="__main__":
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    folder=Path(sys.argv[-1])
    if "--" in sys.argv:
        from wing_form import export
        for lod in range(3):
            export(folder,f"grain{lod}","GranaryStudy")
    else:
        study(folder)
