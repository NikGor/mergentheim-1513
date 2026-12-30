"""Капелла у ворот 5. Отметки от пола двора, в плоскости местных XY."""
import numpy as np
import shapely as sh
from core_wall import Panel
from chapel_form import unit

# Два пролёта перед оградой. Следующий, со стороны хора, за оградой.
SOUTH = [(2.67,5.48,1.04,3.00,"light"), (7.21,5.67,1.01,2.77,"closed")]
EAST = [(2.83,2.77,1.19,3.27,"light"),(7.06,2.86,1.19,3.27,"light")]


def exposed(spots):
    """Утраты идут по рядам кладки с короткими зацепами в швах."""
    bits=[]
    for x,z,rows in spots:
        for i,(l,r) in enumerate(rows):
            level=z+.171*i
            bits.append(sh.box(x+l,level-.005,x+r,level+.176))
    chip=sh.union_all(bits).buffer(.043,quad_segs=2).buffer(-.072,quad_segs=2).buffer(.028,quad_segs=2)
    def rough(v):
        x,z=v.T
        return v+.019*np.column_stack((np.sin(27*x+19*z),np.cos(21*x-13*z)))
    return sh.make_valid(sh.transform(sh.segmentize(chip,.11),rough)).simplify(.016)


WEST_LOSS=[(2.31,2.52,[(-.29,.21),(-.41,.56),(-.54,.27),(-.17,.29)]),
           (2.66,3.35,[(-.16,.19)]),
           (1.25,4.87,[(-.16,.39),(-.25,.04)]),
           (7.59,1.22,[(-.46,.28),(-.69,.55),(-.33,.68),(-.22,.19)]),
           (7.14,1.97,[(-.18,.12)]),
           (5.66,5.04,[(-.08,.19),(-.24,.33),(-.28,.01)]),
           (6.91,8.17,[(-.14,.28),(-.02,.52),(.11,.35)]),
           (3.92,10.72,[(-.16,.14),(-.22,.33)])]
SOUTH_LOSS=[(7.21,4.46,[(-.39,.12),(-.68,.37),(-.43,.57),(-.82,.81),
                        (-.65,.53),(-.48,.61),(-.43,.36)])]


class Front(Panel):
    def face(self,mat,poly,depth,kind=""):
        # Опорные вершины для следов воды под подоконником и краями ската.
        if self.lod=="0" and mat=="Lime" and kind=="lime" and not poly.is_empty:
            l,z,r,h=poly.bounds
            if h>2:
                xx=np.array([0,.31,.48,.62,1.13,2.22,3.53,3.84,3.95,4.10,4.46,
                             4.69,5.02,5.19,5.29,5.44,6.17,7.86,8.81,9.08,9.29,10.])
                zz=np.array([1.98,2.61,3.53,4.44,5.24,5.62,8.95,9.52,10.34,11.38,12.,14.])
                xx=np.r_[l,xx[(xx>l+.04)&(xx<r-.04)],r]
                zz=np.r_[z,zz[(zz>z+.04)&(zz<h-.04)],h]
                parts=sh.box(xx[:-1],zz[:-1,None],xx[1:],zz[1:,None])
                poly=sh.geometrycollections((parts&poly).ravel())
        super().face(mat,poly,depth,kind)


def opening(p,x,z,w,h,kind):
    """Два центра дуг. Вся глубина вырезается из стены, камни сидят в постели."""
    m,lod=p.m,p.lod
    portal=kind=="portal"
    blind=kind=="closed"
    if kind=="slot":
        hole=sh.box(x-w*.5,z,x+w*.5,z+h)
        if lod!="2":
            p.reveal(hole,-.024 if lod=="0" else 0,.49,"Rubble")
        p.face("Dark",hole,.49 if lod!="2" else 0)
        return hole
    radius=w*(.79**2+.25)
    spring=z+h-.79*w
    blocks=(9 if portal else 6) if lod=="0" else (7 if lod=="1" else 3)
    steps=2 if lod=="0" else 1
    count=blocks*steps
    jambs=int((spring-z)/(.365 if portal else .48))+1 if lod=="0" else 1
    rim=.584 if portal else .212
    def side(sign,r):
        # Общая ось замка для всех линий профиля.
        a=np.linspace(0,np.arccos((radius-w*.5)/(radius+r)),count+1)
        xx=x+sign*(w*.5-radius+(radius+r)*np.cos(a))
        zz=spring+(radius+r)*np.sin(a)
        vertical=np.linspace(z,spring,jambs+1)[:-1]
        return np.vstack([np.column_stack([np.full_like(vertical,x+sign*(w*.5+r)),vertical]),
                          np.column_stack([xx,zz])])
    def loop(r):
        return sh.Polygon(np.vstack([side(1,r),side(-1,r)[-2::-1]]))
    field=loop(0.)
    hole=loop(rim)
    if lod=="2":
        p.face("Rubble" if blind else "Dark",field,0)
        return field
    if portal:
        # От плоскости щипца в глубину. Выступ, валик, выкружка,
        # вторая постель на 18 см глубже и внутренний валик у створки.
        profile=[(rim,-.026),(.531,-.104),(.428,-.104),
                 (.416,-.146),(.386,-.171),(.346,-.172),(.313,-.146),
                 (.302,-.111),(.31,-.069),(.345,-.035),(.351,.026),
                 (.332,.073),(.301,.098),(.242,.098),(.206,.057),
                 (.166,.047),(.125,.068),(.109,.109),(.118,.151),
                 (.151,.182),(.15,.239),(.122,.271),(.07,.271),
                 (.07,.347),(0,.399),(0,.542)]
    else:
        profile=[(rim,-.026),(.157,-.044),(.124,-.044),(.035,.108),(0,.177),(0,.435)]
    if lod=="1":
        profile=([(rim,0),(.38,-.16),(.30,-.10),(.30,.098),(.17,.05),
                  (.11,.13),(.11,.269),(.07,.34),(0,.399),(0,.542)] if portal else
                 [(rim,0),(.68*rim,-.052),(0,.136),(0,profile[-1][1])])
    for sign in (-1,1):
        faceset=np.array([p.project(side(sign,r),depth) for r,depth in profile]+
                         [p.project(side(sign,rim),profile[-1][1])]).transpose(1,0,2)
        for i,(l,r) in enumerate(zip(faceset,faceset[1:])):
            # На стыке между клиньями небольшой скос к раствору. Внутренние
            # сечения дуги без скоса. Два камня заменены при починке входа.
            repair=portal and sign==1 and i in (0,1)
            q=l.copy()
            t=r.copy()
            if lod=="0":
                ds=(r-l)/np.linalg.norm(r-l,axis=1)[:,None]
                pad=.0055 if portal else .004
                if i<jambs or (i-jambs)%steps==0:
                    q[:-2]+=pad*ds[:-2]
                if i<jambs or (i+1-jambs)%steps==0:
                    t[:-2]-=pad*ds[:-2]
            code=i if i<jambs else jambs+(i-jambs)//steps
            m.loft("Ashlar",q,t,lod,"newblock" if repair else f"carved/{code}/{sign}/{x}")
    if lod=="0":
        # Утопленный раствор виден через швы с обеих сторон.
        p.face("Ashlar",hole-field,.441 if portal else .082,"recess")
    if portal:
        p.block("Ashlar",x-w/2-rim,z-.18,x+w/2+rim,z,-.39,.63,"newblock")
        p.face("Dark",field,.549)
        if lod=="1":
            p.slab("Board",list(field.exterior.coords)[:-1],.482,.55,"plank/door")
            return hole
        # Каждая доска отрезана по арке. Чёрная подложка за щелями.
        cuts=np.cumsum([0,.172,.181,.215,.198,.194,.16,.218,.193,.206,.183])
        cuts=x-w/2+cuts*w/cuts[-1]
        for j,(l,r) in enumerate(zip(cuts,cuts[1:])):
            l+=.008 if j==5 else .003
            r-=.008 if j==4 else .003
            board=field&sh.box(l,z+.007,r,z+h+.01)
            slab=np.array(board.exterior.coords)[:-1]
            bevel=slab.copy()
            bevel[:,0]=np.clip(bevel[:,0],l+.008,r-.008)
            m.loft("Board",p.project(bevel,.471+.007*np.cos(j)),p.project(slab,.494),lod,"plank/door")
            p.slab("Board",slab,.494,.547,"plank/back")
        for s in (-1,1):
            start=x+s*w*.493
            stop=x+s*w*.084
            for y in (z+.42,z+1.79):
                l,r=sorted([start,stop])
                p.block("Iron",l,y-.034,r,y+.034,.443,.477)
                p.block("Iron",start-.027,y-.109,start+.027,y+.109,.397,.469)
                p.block("Iron",start-.083,y-.114,start+.083,y-.052,.407,.467)
                p.slab("Iron",[(stop-s*.071,y),(stop,y+.067),(stop+s*.054,y),
                               (stop,y-.067)],.438,.471)
                for u in np.linspace(l+.071,r-.071,4):
                    p.block("Iron",u-.012,y-.012,u+.012,y+.012,.429,.444)
        p.block("Iron",x+.107,z+1.046,x+.196,z+1.16,.445,.478)
        c=np.array([x+.155,z+1.002])
        for a,b in zip(np.arange(12),np.arange(1,13)):
            pair=[c+.083*np.array([np.sin(j*np.pi/6),np.cos(j*np.pi/6)]) for j in (a,b)]
            m.beam("Iron",*p.project(pair,.396),.025,.025,lod)
        p.block("Iron",x+.14,z+1.062,x+.17,z+1.093,.381,.45)
    else:
        p.block("Ashlar",x-w/2-rim,z-.156,x+w/2+rim,z,-.111,.48,"sill")
        if blind:
            p.face("Rubble",field,.227,"fill")
        else:
            p.face("Glass",field,.421)
            for y in np.arange(z+.54,spring+.001,.61):
                p.block("Iron",x-w/2,y-.016,x+w/2,y+.016,.38,.42)
            if lod=="0":
                p.block("Iron",x-.014,z,x+.014,z+h-.02,.35,.385)
    return hole


def chapel(m,p):
    from chapel_roof import roofs
    a,b,c=p[9],p[7],p[3]
    normal=unit(p[0]-a)
    d=a+normal*((c-a)@normal)
    u,v,w,t=p[6],p[5],p[4],p[3]
    k=b+unit(c-b)*((u-b)@unit(c-b))
    def wall(l,r,height,holes=(),ridge=None,right=None):
        front=any(cut[-1]=="portal" for cut in holes)
        scars=exposed(WEST_LOSS) if front else exposed(SOUTH_LOSS) if any(cut[-1]=="closed" for cut in holes) else None
        for lod in "012":
            panel=(Front if front else Panel)(m,l,r,1,lod)
            end=height if right is None else right
            peak=[(panel.length*.5,ridge)] if ridge else []
            field=sh.Polygon([(0,-7.5),(panel.length,-7.5),(panel.length,end),*peak,(0,height)])
            # Гнездо для водостока на обоих торцах придела, включая
            # восточный выпуск. Край не упирается в старую кладку.
            if right is not None:
                low=0 if height<right else panel.length
                field-=sh.box(low-.446,5.945,low+.446,10.)
            for cut in holes:
                hole=opening(panel,*cut)
                assert field.covers(hole),(l,r,cut)
                field-=hole
            if panel.length<.51:
                panel.face("Rubble",field,0,"old")
            else:
                panel.finish(field,1.63,int(100*panel.length),scars,top=18.)
    wall(d,a,9.54,[(4.85,.075,1.84,3.48,"portal"),(4.66,5.51,1.13,3.14,"light"),
                  (4.38,11.38,.22,.93,"slot")],16.61)
    wall(a,p[8],9.54,SOUTH)
    wall(p[8],b,9.54,[(5.92,5.83,.96,2.96,"light")])
    wall(b,c,9.54,ridge=16.61)
    wall(c,d,9.54)
    wall(p[0],d,6.04,[(2.42,2.48,.21,.92,"slot")],right=9.10)
    wall(c,p[2],9.10,right=6.04)
    wall(p[2],p[1],5.945)
    # Общее ребро p[1]–p[0] закрывает стена ворот, без двойного лица.
    wall(u,v,6.85,EAST)
    wall(v,w,6.85,[(4.1,2.84,1.31,3.28,"light")],11.50)
    wall(w,t,6.85,[(5.15,3.09,.99,3.08,"light")])
    wall(k,u,6.85)
    roofs(m,p,a,b,c,d,k,v,w,t)
    m.prism("Rubble",p,-7.5,6.04,"3")
    m.prism("Rubble",[a,b,c,d],6.04,9.54,"3")


def build(m,key,q):
    m.ROWS[-1].update(oak_finish="silver_grey",house_tone=.26)
    if key=="schlosskapelle":
        chapel(m,q)
    else:
        from chapel_walk import curtain
        curtain(m,q)
