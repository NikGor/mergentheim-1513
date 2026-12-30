"""Приёмка прохода и следов старого хода по треугольникам после экспорта."""
import numpy as np
from layout import C, unit
from stadtaufbau.geometry import axes


def plan(pts,row):
    return pts[..., [0,2]]@axes(row["front"]).T+row["origin"][:2]


def inner(model,row):
    a,b=np.array(C["inneres-tor"]["axis"])
    axis=unit(b-a)
    across=np.array([axis[1],-axis[0]])
    for lod in range(4):
        name=f"SM_SchlossNortheast_LOD{lod}" if lod!=3 else "COL_SchlossNortheast"
        triangles=np.concatenate([v[f] for v,_,f in model.triangles(name)])
        x=(plan(triangles,row)-a)@across
        z=triangles[:,:,1]
        # Осекаем каждый треугольник плоскостью на высоте габарита воза.
        # Ни одна грань оставшейся части не должна пересекать ось.
        ceiling=2.90
        above=z>ceiling
        cross=above!=np.roll(above,1,axis=1)
        alpha=np.divide(ceiling-z,np.roll(z,1,axis=1)-z,where=cross,out=np.zeros_like(z))
        cuts=x+alpha*(np.roll(x,1,axis=1)-x)
        cloud=np.column_stack([np.where(above,np.nan,x),np.where(cross,cuts,np.nan)])
        cloud=cloud[~above.all(1)]
        assert (np.nanmin(cloud,axis=1)*np.nanmax(cloud,axis=1)>0).all()
        reach=np.nanmin(abs(cloud))
        assert reach>1.55,reach
        print(name,"симметричный просвет до +2,90 м",round(2*reach,3))
        if lod<2:
            boards=next(p for p in model.batches(name) if
                        model.data["materials"][p["material"]]["name"]=="MAT_Oak_Old")
            v=model.array(boards["attributes"]["POSITION"])
            pivots=plan(v,row)-a
            t=pivots@axis
            x=pivots@across
            for sign in (-1,1):
                leaf=t[(v[:,1]<2.53)&(sign*x>1.55)&(sign*x<1.8)]
                assert abs(leaf.min()-.784)<.001 and abs(leaf.max()-2.488)<.001


def gallery(model,row):
    l,r=np.array(C["north"]["outline"])[1:3]
    u=unit(r-l)
    normal=np.array([u[1],-u[0]])
    for lod in [0,1]:
        name=f"SM_SchlossNorth_LOD{lod}"
        v=model.points(name)
        xy=plan(v,row)-l
        x=xy@u
        z=v[:,1]
        d=xy@normal
        for i,t in enumerate(np.linspace(8.27,12.41,5)):
            close=(abs(x-t)<.153)&(abs(z-3.05)<.19)
            assert abs(d[close].min()+.29)<1.e-4
            if i in (0,4):
                assert abs(d[close].max()-.49)<1.e-4
        seal=(abs(x-9.87)<.50)&(abs(z-4.4)<1.02)
        assert np.any(abs(d[seal]+.067)<1.e-4)
        print(name,"5 гнёзд по 29 см, вылет 49 см, закладка 67 мм")


def tower(model,row,court):
    # Пол и пятки тетив в одних мировых координатах. У порога дерево и камень
    # встречаются на +6,02 м. Нормали берём из конечного glTF.
    floor=court.floor("COL_SchlossCourt")
    assert row["replaces"]==["SM_bergfried"]
    for lod in range(3):
        name=f"SM_SchlossKeep_LOD{lod}"
        slots={model.data["materials"][p["material"]]["name"]:p for p in model.batches(name)}
        def attr(key,field="POSITION"):
            return model.array(slots["MAT_"+key]["attributes"][field])
        timber=attr("Oak_Old" if lod<2 else "Dark")
        low=timber[(timber[:,1]<.03)&(np.linalg.norm(timber[:,[0,2]]+[0,4.5],axis=1)>7.)]
        feet=np.unique(low,axis=0)
        assert len(feet)==8,(lod,feet)
        delta=max(abs(floor.height(p)-row["origin"][2]-v[1]) for v,p in zip(feet,plan(feet,row)))
        assert delta<.001
        assert np.any(abs(timber[:,1]-6.02)<1.e-4)
        xyz=attr("Rubble")
        n=attr("Rubble","NORMAL")
        xy=xyz[:,[0,2]]+[0.,4.5]
        ring=np.isclose(xyz[:,1],18.375)
        angles=np.sort(np.unique(np.round(np.arctan2(xy[ring,1],xy[ring,0]),5)))
        assert len(angles)>=(144,96,48)[lod]
        assert abs(np.linalg.norm(xy[ring],axis=1)-4.5).max()<.0001
        radial=(xy[ring]*n[ring][:,[0,2]]).sum(1)/4.5
        assert radial.min()>.9999,(lod,radial.min())
        assert abs(attr("Tile")[:,1].max()-25.76)<.0001
        print(name,"опора тетив, мм",round(delta*1000,4),"дуг",len(angles),
              "косинус с радиусом",round(radial.min(),6))
        if lod<2:
            socle=attr("Limestone")
            assert np.any(abs(socle[:,1]-6.02)<1.e-4)
            assert np.any(abs(xyz[:,1]-2.87)<1.e-4)
            v=attr("Dark")
            sockets=v[(abs(np.linalg.norm(v[:,[0,2]]+[0.,4.5],axis=1)-4.211)<.0001)]
            assert len(sockets)>=4*33
            print("Гнёзда лесов",len(np.unique(sockets,axis=0))//4)


def roof_passports(rows):
    from castle_age import YEARS
    supplied={k for k,r in rows.items() if "house_age" in r}
    assert supplied==set(YEARS).intersection(rows)
    for k in sorted(supplied):
        target=YEARS[k]
        age=rows[k]["house_age"]
        assert tuple(age["years"][field] for field in ("frame","roof","alteration"))==target
        assert max(target)<=1513 and age["means"]==2
    print("Кровли D31, паспортов",len(supplied))


def hall(model,row):
    start,end=np.array(C["palas"]["outline"])[3:5]
    tangent=unit(end-start)
    normal=np.array([-tangent[1],tangent[0]])
    assert row["replaces"]==["SM_schloss_2"]
    for lod in range(2):
        mesh=f"SM_SchlossPalas_LOD{lod}"
        slots={model.data["materials"][p["material"]]["name"]:p for p in model.batches(mesh)}
        def panel(key):
            v=model.array(slots["MAT_"+key]["attributes"]["POSITION"])
            q=plan(v,row)-start
            return q@tangent,v[:,1],q@normal
        x,z,d=panel("Dark")
        for t in (8.29,9.23,10.22,11.09):
            near=(abs(x-t)<.1)&(abs(z-4.35+(t-8.)/3.39+.189)<.107)
            assert np.any(abs(d[near]+.289)<.0001)
        x,z,d=panel("Rubble")
        joint=(abs(x-10.)<1.014)&(z>.20)&(z<3.02)
        assert np.any(abs(d[joint]+.067)<.0001)
        for group,depth,height in [("Glass",-.212,7.06),("Limestone",.114,7.),("Oak_Old",-.105,7.06)]:
            x,z,d=panel(group)
            for t in [16.15,17.82,19.49]:
                field=(abs(x-t)<.617)&(abs(z-height)<.18)
                assert np.any(abs(d[field]-depth)<.0001),(lod,group,t)
        print(mesh,"4 гнезда, закладка на 67 мм, 3 отлива на 114 мм и 3 окна на 212 мм")


def july(model,name):
    foliage=next(b for b in model.batches(f"SM_{name}_LOD0")
                 if model.data["materials"][b["material"]]["name"]=="MAT_Foliage")
    indices=model.array(foliage["indices"]).reshape(-1,3)
    uv=model.array(foliage["attributes"]["TEXCOORD_0"])[indices]
    cells=np.floor(4*uv)
    assert (np.ptp(cells,axis=1)==0).all()
    grass=np.isin(cells[:,0,0]+4*cells[:,0,1],[7,8,12,13,15])
    tags=model.array(foliage["attributes"]["TEXCOORD_1"])[indices]
    assert np.array_equal(grass,tags[:,0,1]<-3)
    cards=tags[grass]
    assert len(cards)>0 and (np.ptp(cards,axis=1)==0).all()
    u,v=cards[:,0].T
    dry=-3-v
    assert .699<u.min() and u.max()<1.161 and .009<dry.min() and dry.max()<.961
    if name!="SchlossCourt":
        assert np.allclose(dry,np.clip(.76+u-.93,.01,.96))
    print(name,"июльская трава, треугольников",len(cards),"сухость",dry.min(),dry.max())


def west_court(model):
    """Различаем две стороны одного бывшего проезда и два входа со двора."""
    for lod in (0,1):
        mesh=f"SM_SchlossWest_LOD{lod}"
        slots={model.data["materials"][p["material"]]["name"]:p for p in model.batches(mesh)}
        def layer(mat):
            return model.array(slots["MAT_"+mat]["attributes"]["POSITION"])
        x,z,y=layer("Glass").T
        for t,h in [(-16.94,5.26),(-15.27,5.26),(-6.87,4.52),(-2.87,4.52),
                    (4.97,6.34),(7.13,6.34),(11.13,7.53)]:
            near=(abs(x-t)<.409)&(abs(z-h-.069)<.002)&(abs(y+12.401)<.001)
            assert np.count_nonzero(near)>=2 and abs(x[near].mean()-t)<.001
        x,z,y=layer("Oak_Old").T
        for door in (-11.53,-.31):
            sel=(abs(x-door)<.82)&(z>.01)&(z<2.77)&(y<-12.2)
            assert sel.any() and abs(y[sel].min()+12.329)<.006
        x,z,y=layer("Rubble").T
        portal=(abs(x-6.0362)<1.621)&(z>0)&(z<4.171)&(y<-12.27)
        assert np.any(abs(y[portal]+12.342)<.00001) and z[portal].max()>4.16
        assert np.any((abs(x+5.76)<.63)&(abs(y+12.385)<.00001))
        assert np.any((abs(x+5.01)<.15)&(z>4.8)&(abs(y+12.428)<.00001))
        u,h,d=layer("Dark").T
        for t in (-8.02,-5.01,-1.94):
            assert np.any((abs(u-t)<.12)&(abs(d+12.281)<.00001))
        side=(abs(x-6.0362)>2.02)&(y<-12.46)&(z>.64)&(z<2.66)
        assert x[side].min()<-17. and x[side].max()>10.
        assert z[side].max()>1.6
        print(mesh,"двор, две двери, закладка на 168 мм, верх бута",z[side].max())
