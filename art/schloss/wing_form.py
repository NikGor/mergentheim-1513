"""Проба с площади. Отдельная временная оболочка для route.gd, без перезаписи крыла."""
from pathlib import Path
import json
import sys

# Север слева, высоты от подошвы. Все даты этапов и назначения F.
YEARS=[1498,1461,1509,1476,1487,1505]
NAMES=["служба","запасы","кладовая","старые ворота","верхний зал","переход"]
EAVES=[8.03,10.64,8.48,10.95,12.05,9.21]
RIDGES=[13.02,18.16,14.23,None,19.24,14.44]
LUCARNES=[(1,-16.13),(2,-5.66),(4,17.92)]
LIGHTS=[
    [(-28.14,5.57,.46,.88),(-26.63,5.57,.46,.88)],
    [(-18.27,3.76,.18,.72),(-15.27,7.83,.52,1.08),(-13.89,7.83,.52,1.08)],
    [(-7.04,2.41,.19,.76),(-4.42,5.53,.61,1.11)],
    [(6.036,5.52,.23,1.13),(6.036,8.77,.25,1.06)],
    [(11.83,4.62,.24,.89),(13.37,8.41,1.21,1.96),(15.14,8.41,1.21,1.96),
     (16.91,8.41,1.21,1.96)],
    [(22.28,5.87,.42,.89),(26.87,6.34,.49,.93)]]
COLORS=dict(Tile=(.31,.155,.098),Oak_Old=(.135,.098,.067),Limestone=(.55,.47,.36),
            Dark=(.043,.038,.03),Glass=(.071,.094,.093),Rubble=(.37,.32,.256),
            Lime=(.81,.76,.66),Chalk=(.65,.59,.51),Mortar=(.48,.424,.346))


def study(folder):
    import layout as m
    import numpy as np
    import shapely as sh
    p=np.array(m.C["west"]["outline"])
    d=m.unit(p[1]-p[0])
    m.frame("schloss","SchlossWest","complex",["schloss_1"],(p[0]+p[1])/2,[d[1],-d[0]],m.LEVEL)
    plan=sh.Polygon(m.local(p))
    t=m.local(m.C["blaeserturm"]["center"])[0]
    cuts=[plan.bounds[0],-20.56,-8.92,t-3.70,t+3.70,19.74,plan.bounds[2]]
    rng=np.random.default_rng(151307)
    m.prism("Rubble",plan.exterior.coords[:-1],-7.75,1.20)
    depth=[]
    def profile(x):
        return plan.intersection(sh.LineString([[x,-1],[x,14]])).bounds[3]
    def face(g,material,y,Y):
        for tri in m.triangles(g):
            m.band(material,tri,y,Y,"0")
    for i,(l,r,H,R) in enumerate(zip(cuts,cuts[1:],EAVES,RIDGES)):
        mat=["Lime","Chalk","Lime","Lime","Lime","Chalk"][i]
        body=plan.intersection(sh.box(l,.273,r,15))
        m.prism(mat,body.exterior.coords[:-1],1.2,H,"0")
        field=sh.box(l,1.20,r,H)
        # Поле сходит от цоколя по участкам. Гладкое под свесом, к югу короткие островки.
        chips=[(l,1.2),(r,1.2)]
        for x in np.linspace(r,l,int((r-l)*11)):
            height=1.27+.26*np.sin(1.37*x)+.13*np.cos(3.21*x)+rng.uniform(-.17,.23)
            for pos,width,rise in [(-27,1.07,1.12),(-18.2,2.64,3.37),(-13.1,1.09,2.05),
                                   (-8.72,.88,1.6),(-1.07,.59,.8),(11.3,.87,1.06),(23.1,2.17,2.1)]:
                height+=rise*np.exp(-((x-pos)/width)**4)*(.87+.16*np.sin(x*5.7)+rng.uniform(-.054,.054))
            chips.append((x,max(1.23,height)))
        lost=sh.Polygon(chips)
        for x,h in [(-14.59,5.91),(-17.2,6.5),(-6.47,3.62),(10.61,6.27),(24.8,4.51)]:
            if l<x<r:
                for _ in range(13):
                    spot=sh.Point(x+rng.normal(0,.27),h+rng.normal(0,.22))
                    lost=lost.union(spot.buffer(rng.uniform(.087,.37),quad_segs=2))
        # Каменное обрамление заподлицо, уступ перед переплётом, заполнение ещё глубже.
        for x,z,w,h in LIGHTS[i]:
            a,b=x-w/2,x+w/2
            outside=sh.box(a-.117,z-.117,b+.117,z+h+.117)
            field=field-outside
            face(outside-sh.box(a,z,b,z+h),"Limestone",0,.274)
            if w<=.25:
                m.box("Dark",a,.217,z,b,.274,z+h,"0")
                continue
            opening=sh.box(a,z,b,z+h)
            face(opening-sh.box(a+.032,z+.032,b-.032,z+h-.032),"Limestone",.036,.051)
            face(opening-sh.box(a+.074,z+.074,b-.074,z+h-.074),m.OAK,.055,.137)
            m.box("Glass",a+.069,.109,z+.069,b-.069,.151,z+h-.069,"0")
            if w>1:
                m.box(m.OAK,x-.047,.055,z+.071,x+.047,.121,z+h-.071,"0")
                m.box(m.OAK,a+.071,.055,z+h*.63,b-.071,.121,z+h*.63+.078,"0")
            depth.append((x,0,55,109))
        if i==2:
            field=field-sh.box(-1.29,2.23,.67,4.57)
            face(sh.box(-1.29,2.23,.67,4.57)-sh.box(-1.11,2.38,.49,4.34),"Limestone",0,.274)
            m.box("Rubble",-1.11,.05,2.38,.49,.274,4.34,"0")
        face(field-lost,mat,0,.273)
        face(field&lost,"Rubble",.023,.273)
        if i==3:
            continue
        # Каждый скат обрезан границей прежнего пятна. У крайних домов вальма.
        section=plan.intersection(sh.box(l,-1,r,15))
        if i in (0,5):
            tip=r if i==0 else l
            peak=(tip,profile(tip)*.5)
            m.hip(section.exterior.coords[:-1],H+.14,[peak],R-H-.14,[0]*4,.21)
        else:
            d=min(profile(l),profile(r))*.5
            edge=np.array(section.exterior.coords[:-1])
            m.hip(edge,H+.14,[(l,d),(r,d)],R-H-.14,[int(x>(l+r)*.5) for x,y in edge],.185)
            for x in [l,r]:
                g=profile(x)
                m.prism(mat,[(-.06,H-.04),(d,R),(g+.08,H-.04)],x-.14,x+.14,"0",axis=0)
        m.box(m.OAK,l,-.152,H-.16,r,.12,H+.015,"0")
        for idx,x in LUCARNES:
            if idx!=i:
                continue
            y=.59 if i==4 else .89
            z=H+1.12
            m.box(m.OAK,x-.56,y,z-.11,x+.56,y+1.53,z+.99,"0")
            m.box("Dark",x-.414,y-.018,z+.14,x+.414,y+.15,z+.88,"0")
            m.band(m.OAK,[(x-.56,z+.99),(x+.56,z+.99),(x,z+1.82)],y,y+1.7,"0")
            for k in (-1,1):
                m.band("Tile",[(x,z+1.88),(x+k*.74,z+.93),(x+k*.74,z+.82),(x,z+1.76)],y-.15,y+1.84,"0")
    # Старые углы остались отдельными перевязанными участками, выше закрыты известью.
    for col,direction,ranges in [(1,-1,[(1.27,3.48),(5.76,7.31)]),(2,1,[(2.24,4.62)]),
                                 (3,-1,[(1.33,2.99),(6.13,7.46)]),(4,1,[(3.63,5.78)]),
                                 (5,1,[(1.23,3.42),(5.94,8.17)])]:
        x=cuts[col]
        for lo,top in ranges:
            j=0
            while top-lo>.15:
                end=min(lo+rng.uniform(.22,.42),top)
                a,b=sorted((x-direction*rng.uniform(.15,.43),x+direction*rng.uniform(.17,.61 if j%2 else .26)))
                m.box("Mortar" if j%3 else "Rubble",a,-.006,lo,b,.028,end-.006,"0")
                lo=end
                j+=1
    m.arch_stones(t,-.028,.051,1.62,2.50,1.67,.33)
    m.band("Rubble",[*((m.arch(1.62,2.5,1.67)+[t,0]).tolist()),(t-1.62,.12),(t+1.62,.12)],-.018,.12)
    for k in (-1,1):
        m.box("Limestone",t+k*1.78-.16,-.026,.03,t+k*1.78+.16,.081,2.50,"0")
    assert len(depth)==10 and all(30<=u<=70 and 80<=v<=155 for _,_,u,v in depth)
    (folder/"wing.json").write_text(json.dumps(dict(parts=m.parts,cuts=cuts,depth=depth)))
    print("Окна с переплётом",len(depth),"слуховые",len(LUCARNES),"участки",len(cuts)-1)


def export(folder,stem="wing",name="WestStudy"):
    import bpy
    from types import SimpleNamespace
    import numpy as np
    from export_scene import packet
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data=json.loads((folder/(stem+".json")).read_text())
    pieces=[(SimpleNamespace(name=t,vertices=np.array(v),faces=f),key,(0,))
            for key,v,f,l,t in data["parts"] if "0" in l]
    obj=packet(name,0,pieces)
    bpy.context.scene.collection.objects.link(obj)
    for mat in obj.data.materials:
        mat.diffuse_color=(*COLORS[mat.name[4:]],1.)
        mat.roughness=.91
    bpy.ops.export_scene.gltf(filepath=str(folder/(stem+".glb")),export_format="GLB",
                              export_vertex_color="NONE",export_materials="VIEWPORT")


if __name__=="__main__":
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    folder=Path(sys.argv[-1])
    if "--" in sys.argv:
        export(folder)
    else:
        study(folder)
