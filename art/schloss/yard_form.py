"""Лист хозяйственного двора. Метры плана, временный GLB без игровых узлов."""
from pathlib import Path
import json
import sys

WELL=(226,-115)
SMITH=(211,-141,225,-133)
SHED=(239,-125,255,-118)
GARDEN=(255,-163,297,-128)
HAY=(199,-153)
# Пятна, высота карниза и конька от поверхности земли, условные годы F.
HOUSES=[("Конюшня и сенник",4.25,10.64,1468),
        ("Зерновой амбар",6.24,14.18,1484),
        ("Склад бочек",4.74,10.15,1492),
        ("Кузница",3.62,8.48,1504),
        ("Возовой навес",3.28,6.42,1509)]


def plots():
    import plan1513 as p
    return [p.G[f"wirtschaft-{i}"] for i in range(1,4)]+[p.box(*SMITH),p.box(*SHED)]


def roads():
    import plan1513 as p
    import numpy as np
    # Сначала по общей оси ворот, затем под юго-западный люк сенника.
    t=np.linspace(0,1,501)[:,None]
    pts=np.array([p.R["segments"]["city"][5][1],[205,-100],[187,-136],HAY])
    branch=p.LineString(np.column_stack([(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3])@pts)
    return [p.route(["city","core"]),p.route(["east","core"]),branch]


def garden():
    import plan1513 as p
    return p.box(*GARDEN)-roads()[1].buffer(4.5)


def verify():
    import numpy as np
    import shapely as sh
    import plan1513 as p
    blocks=[*plots(),sh.Point(WELL).buffer(1.4),garden()]
    for i,b in enumerate(blocks):
        assert all(b.disjoint(other) for other in blocks[:i])
        assert all(b.disjoint(p.wall_strip(k)) for k in p.WALLS)
        assert b.disjoint(p.wall_strip("graben-schloss"))
        assert b.disjoint(p.G["burggraben"])
    spec=p.R["cart"]
    # Две прежние трассы проверяются против добавленных препятствий. Ветвь
    # разгрузки дополнительно проверяется против стен, всех служб и воды.
    for i,line in enumerate(roads()):
        obstacles=blocks[3:] if i<2 else [*blocks,p.G["burggraben"],p.G["schloss"],
                  p.G[p.OUTER],*[p.wall_strip(k) for k in p.WALLS]]
        s=np.linspace(0,line.length,int(np.ceil(line.length/.05))+1)
        def at(ds):
            return sh.get_coordinates(sh.line_interpolate_point(line,np.clip(s+ds,0,line.length)))
        u=p.unit(at(spec["chord"]/2)-at(-spec["chord"]/2))
        a=u*spec["length"]/2
        b=u[:,::-1]*[-1,1]*spec["width"]/2
        carts=sh.polygons(np.stack([-a-b,a-b,a+b,-a+b],axis=1)+at(0)[:,None,:])
        distance=min(sh.distance(carts,part).min() for part in obstacles)
        print(["Город","Поле","Сено"][i],len(s),"поз, запас до препятствий, м",round(distance,3))
        assert distance>.1


def study(folder):
    import layout as m
    import numpy as np
    verify()
    m.frame("yard","YardStudy","terrain",[],[0,0],[0,-1],0)
    # Ось u идёт вдоль фасада. Двери и люки отмечены тёмными прямоугольниками.
    for i,building in enumerate(plots()):
        p=np.array(building.exterior.coords[:4])
        j=min((k for k in range(4) if np.linalg.norm(p[k]-p[(k+1)%4])>12.1),
              key=lambda k:np.linalg.norm((p[k]+p[(k+1)%4])/2-[227,-108]))
        p=np.roll(p,-j,axis=0)
        a,b,c,d=p
        u=m.unit(b-a)
        n=m.unit((c+d)-(a+b))
        length=np.linalg.norm(b-a)
        span=np.linalg.norm(a-d)
        z=m.GROUND.height((a+b)*.5)
        _,e,h,_=HOUSES[i]
        def point(x,y,w):
            return [*(a+u*x+n*y)*[1,-1],z+w]
        def block(mat,x,y,X,Y,lo,hi):
            m.prism(mat,[point(l,v,0)[:2] for l,v in [(x,y),(X,y),(X,Y),(x,Y)]],z+lo,z+hi,"0")
        if i==4:
            for x in np.linspace(.15,length-.15,5):
                for y in (.16,span-.16):
                    block("Oak_Old",x-.13,y-.13,x+.13,y+.13,-1,e)
            block("Oak_Old",0,span-.2,length,span,.16,e)
        else:
            q=p*[1,-1]
            m.prism("Rubble",q,z-2,z+.76,"0")
            m.prism("Lime" if i in (0,2) else "Chalk",q,z+.76,z+e,"0")
            for x in ([.14,.47,.81] if i==0 else [.39,.73] if i==1 else [.57]):
                w=1.56 if i else 1.21
                block("Dark",x*length-w,-.09,x*length+w,.15,-.12,3.2)
                if i==1:
                    block("Oak_Old",x*length-.89,-.06,x*length+.89,.16,3.72,5.75)
            for x in ([.067,.26,.34,.62,.91] if not i else [.14,.27,.54,.87]):
                block("Dark",length*x-.23,-.063,length*x+.23,.15,1.58,2.38)
                if i==1:
                    block("Dark",length*x-.23,-.063,length*x+.23,.15,4.35,5.24)
            for end in (0,length):
                shift=(d-a)@u if not end else (c-b)@u
                gable=[point(end,e_y,e_z) for e_y,e_z in [(0,e),(span,e),(span/2,h)]]
                gable[1]=point(end+shift,span,e)
                gable[2]=point(end+shift*.5,span/2,h)
                m.loft("Mortar" if i in (0,2) else "Chalk",np.array(gable)-np.r_[u*[1,-1],0]*.08,
                       np.array(gable)+np.r_[u*[1,-1],0]*.08,"0")
                if i<2:
                    block("Dark",end-.24,span/2-.91,end+.24,span/2+.91,e+.35,e+2.42)
            if i==3:
                block("Rubble",2.63,span/2-.53,3.48,span/2+.41,e,h+1.12)
        for y in (-.33,span+.33):
            roof=np.array([point(x,v,w) for x,v,w in [(-.42,y,e), (length+.42,y,e),
                       (length+.42,span/2,h+.26),(-.42,span/2,h+.26)]])
            m.loft("Tile",roof-[0,0,.19],roof,"0")
    x,y=WELL
    z=m.GROUND.height(WELL)
    m.box("Limestone",x-.65,-y-.65,z-.38,x+.65,-y+.65,z+.82,"0")
    m.box("Dark",x-.49,-y-.49,z+.82,x+.49,-y+.49,z+.84,"0")
    for dx in (-.56,.56):
        for dy in (-.56,.56):
            m.box("Oak_Old",x+dx-.06,-y+dy-.06,z+.78,x+dx+.06,-y+dy+.06,z+2.13,"0")
    m.hip(np.array([[x-.83,-y-.83],[x+.83,-y-.83],[x+.83,-y+.83],[x-.83,-y+.83]]),
          z+2.16,[(x,-y)],1.02,[0]*4,.09)
    (folder/"yard.json").write_text(json.dumps(dict(parts=m.parts)))


if __name__=="__main__":
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    folder=Path(sys.argv[-1])
    if "--" in sys.argv:
        from wing_form import export
        export(folder,"yard","YardStudy")
    else:
        study(folder)
