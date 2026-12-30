"""После пробной установки сверить именно доставленные GLB, привязку и вырез."""
import sys
import json
from pathlib import Path
import numpy as np
import shapely as sh
from layout import C, GROUND, HERE, WATER, LEVEL, unit
from stadtaufbau.geometry import Model, axes
from export_to_game import check_glb


def gate_detail(model,bridge):
    # В glTF поле на +Z. Переводим наклонные лучи в координаты XY проекции.
    # Сквозь камень луч не пройдёт, даже если его пропустила выборка по извести.
    tris=np.concatenate([v[f] for v,_,f in model.triangles("SM_Schlosstor_LOD0")])
    for lod in (0,1):
        batch=next(b for b in model.batches(f"SM_Schlosstor_LOD{lod}")
                   if model.data["materials"][b["material"]]["name"]=="MAT_Dark")
        v=model.array(batch["attributes"]["POSITION"])
        face=v[np.abs(v[:,2]+.019)<1e-5,:2]
        stroke=np.unique(face[(face[:,1]>6)&(face[:,1]<7.45)],axis=0)
        assert 12<=len(stroke)<=24
        for x in (1.626,1.814):
            ends=np.sort(stroke[np.isclose(stroke[:,0],x),1])
            assert len(ends)==4 and np.allclose(ends[1:3],[6.803,6.993])
            assert ends[0]<6.15 and ends[3]>7.32
        print(f"Крест LOD{lod}, узлы контура",len(stroke))
    for tilt in (0.,.45,-.45):
        back=tris[(tris[:,:,2].min(axis=1)>-.40)&(tris[:,:,2].max(axis=1)<-.075)]
        proj=back[:,:,:2].astype(float)
        proj[:,:,1]-=tilt*(back[:,:,2]+.044)
        closed=sh.union_all([p for p in sh.polygons(proj) if p.area>1e-8])
        assert (sh.box(1.21,6.028,2.23,7.417)-closed).area<1e-6
    # Просвет от опор до поверхности мостового настила. Четыре края и внутренние точки.
    bay=tris[(tris[:,:,1].min(axis=1)<6.10)&(tris[:,:,2].max(axis=1)>.02)]
    plan=sh.union_all([p for p in sh.polygons(bay[:,:,[0,2]]) if p.area>1e-8])
    slot=sh.box(-.98,.04,.38,.80)
    assert (slot&plan).area<1e-7
    a,b=np.array(C["burgbruecke"]["axis"])
    road=bridge.floor("COL_Burgbruecke")
    height=[road.height([x,z-np.linalg.norm(b-a)]) for x in np.linspace(-.98,.38,9)
            for z in np.linspace(.04,.80,7)]
    assert np.max(np.abs(height))<.002
    print("Тыльная сторона щита закрыта в 3 проекциях. Под выносом свободно 1,36 × 0,76 м,",
          len(height),"точки настила")


def west_detail(model):
    from wing_form import LIGHTS
    for lod in (0,1):
        mats={model.data["materials"][b["material"]]["name"]:model.array(b["attributes"]["POSITION"])
              for b in model.batches(f"SM_SchlossWest_LOD{lod}")}
        profiles=[]
        for row in LIGHTS:
            for x,z,b,h in row:
                if b<=.25:
                    continue
                def depth(key,low,high):
                    v=mats["MAT_"+key]
                    sub=v[(abs(v[:,0]-x)<b/2+.144)&(v[:,1]>low)&(v[:,1]<high)&(v[:,2]>-.27)]
                    return round(float(sub[:,2].max()*1000))
                profiles.append((depth("Limestone",z+h-.01,z+h+.12),depth("Limestone",z-.12,z+.005),
                                 depth("Oak_Old",z-.01,z+h+.01),depth("Glass",z-.01,z+h+.01)))
        print(f"Окна LOD{lod}, мм",len(profiles),set(profiles))
        assert len(profiles)==10 and all(0<=j<=15 and 30<=s<=60 and (o,g)==(-55,-109)
                                         for j,s,o,g in profiles)
        stone=mats["MAT_Rubble"]
        infill=stone[(abs(stone[:,0]+.31)<.801)&(stone[:,1]>=2.379)&(stone[:,1]<4.341)&(stone[:,2]>-.27)]
        assert len(infill)>0 and abs(infill[:,2].max()+.142)<1e-5
        upper=stone[(stone[:,1]>.11)&(stone[:,1]<.59)&(abs(stone[:,2]+.026)<.00001)]
        base=stone[(stone[:,1]>-.18)&(stone[:,1]<.5)&(stone[:,2]>.105)]
        corners=stone[(stone[:,1]>1.28)&(stone[:,1]<5.18)&((stone[:,2]>=-.01601)&(stone[:,2]<-.001))&
                      (abs(stone[:,0]+20.56)<1.2)]
        print("Низ, границы скоса и наибольший выступ, мм",
              np.round([upper[:,1].min()*1000,upper[:,1].max()*1000,base[:,2].max()*1000],1))
        assert len(upper)>50 and np.ptp(upper[:,1])>.25 and .15<base[:,2].max()<.18
        assert len(corners)>10 and np.max(corners[:,2]+.016)<.015
        print("Перевязка на северном шве, мм",np.round((np.array([corners[:,2].min(),corners[:,2].max()])+.016)*1000,1))
        # На косой стене соседние лучи с шагом 25 мм дают разность 16,57 мм
        # даже для одной плоскости. Проверяем расстояние до линии обреза.
        plan=np.array(C["west"]["outline"])
        u=unit(plan[1]-plan[0])
        q=(plan-plan[:2].mean(0))@np.array([u,[u[1],-u[0]]]).T
        slope=q[2,1]/(q[2,0]-q[1,0])
        oak=mats["MAT_Oak_Old"]
        cut=oak[(oak[:,2]<-5)&(oak[:,0]>12.16)&(oak[:,0]<19.79)&
                (oak[:,1]>7)&(oak[:,1]<12.28)]
        offset=-cut[:,2]-slope*(cut[:,0]-q[1,0])
        assert len(cut)>50 and abs(offset.max())<.001 and abs(offset.min()+.228)<.001
        print("Косой брус, выход за линию, мм",offset.max()*1000)
        # На длинном лице мало тёплого скола, под известью отдельный бут.
        batch=next(b for b in model.batches(f"SM_SchlossWest_LOD{lod}")
                   if model.data["materials"][b["material"]]["name"]=="MAT_Lime")
        p=mats["MAT_Lime"]
        colors=model.array(batch["attributes"]["COLOR_0"])
        if np.issubdtype(colors.dtype,np.integer):
            colors=colors.astype(float)/np.iinfo(colors.dtype).max
        face=abs(p[:,2])<.0001
        lower=colors[face&(p[:,1]<1.05),2]
        upper=colors[face&(p[:,1]>7),2]
        assert .015<lower.mean()<.095 and upper.max()<.01 and colors[face,0].max()<.01
        stone=next(b for b in model.batches(f"SM_SchlossWest_LOD{lod}")
                   if model.data["materials"][b["material"]]["name"]=="MAT_Rubble")
        def surface(batch,points):
            tri=points[model.array(batch["indices"]).reshape(-1,3)]
            return sh.union_all(sh.polygons(tri[np.max(abs(tri[:,:,2]),axis=1)<.01601,:,:2]))
        rubble=surface(stone,mats["MAT_Rubble"])
        lime=surface(batch,p)
        widths=[]
        for z in (.70,1.35,2.1):
            cut=sh.LineString([(-30,z),(30,z)])-sh.box(3.9,0,8.2,3)
            assert (cut-(lime|rubble)).length<.001
            widths.append(round((cut&rubble).length,2))
        print("Бут на срезах 0,70 / 1,35 / 2,10 м",widths)
        assert 8<widths[0]<39 and 1<widths[1]<widths[0] and widths[2]<1.4
        print("Сырость у земли и под свесом",round(lower.mean(),3),upper.max())


def roof_joints(folder,rows):
    """Расстояние от проектного шва до обоих рёбер черепицы в выгруженном городе."""
    from west import ENDS,seam
    a,b=np.array(C["west"]["outline"][:2])
    u=unit(b-a)
    for key,(_,x) in ENDS.items():
        e,r,t=seam(key)
        outside,inside=np.array(C[key]["outline"])[[0,-1]]
        station=(x-(outside-(a+b)/2)@u)/((inside-outside)@u)
        # За стеной высокого дома скат продолжается единолично на стороне соседа.
        peak=outside*(1-t)+inside*t
        p=np.array([*peak,r])
        hip=np.linspace([*outside,e],p,17)
        valley=np.linspace(p,[*inside,e],65)
        line=np.vstack([hip,valley[1:1+int(64*(station-t)/(1-t))]])
        worst=0.
        for item in ["schloss",key]:
            model=Model(folder/(item+".glb"))
            row=rows[item]
            for lod in range(3):
                mesh=f"SM_{row['asset']}_LOD{lod}"
                part=next(b for b in model.batches(mesh) if model.data["materials"][b["material"]]["name"]=="MAT_Tile")
                v=model.array(part["attributes"]["POSITION"])
                pts=np.column_stack([v[:,[0,2]]@axes(row["front"]).T+row["origin"][:2],v[:,1]])
                tris=pts[model.array(part["indices"]).reshape(-1,3)]
                start=tris.reshape(-1,3)
                delta=np.roll(tris,1,axis=1).reshape(-1,3)-start
                for q in line:
                    f=np.clip(((q-start)*delta).sum(1)/np.maximum((delta**2).sum(1),1e-12),0,1)
                    worst=max(worst,np.linalg.norm(q-start-delta*f[:,None],axis=1).min())
        print(key,"шов на трёх уровнях, точек на сторону",len(line),"ошибка, мм",worst*1000)
        assert worst<.001



def barn_planks(model,slot,lod):
    """Обмер досок в GLB. Ширину щели считаем по телу без фаски."""
    from schafscheune import GATES, SHUTTERS, CLEAR
    v,uv,piece,wear,norm=[model.array(slot[k]) for k in
            ("POSITION","TEXCOORD_0","TEXCOORD_1","COLOR_0","NORMAL")]
    wear=wear.astype(float)/max(1.,wear.max())
    # На лицевой грани U измеряет длину по вертикали. Верх и низ одной
    # доски, из которой выпилена калитка, имеют одну фазу.
    front=(norm[:,0]<-.999)|(norm[:,2]>.999)
    assert np.max(np.abs(uv[front,0]-v[front,1]))<.0001
    # После float32 у торца и продольной стороны разный младший бит V.
    phase=np.round((1.-piece[:,1])%1,4)
    assert len(set(phase))==76
    measurements=[]
    def measure(mask,axis,n):
        segments=[]
        for shift in set(phase[mask]):
            pts=v[mask&(phase==shift),axis]
            segments.append((pts.min(),pts.max()))
        segments=np.array(sorted(segments))
        assert len(segments)==n,(lod,n,segments)
        assert np.ptp(segments[:,1]-segments[:,0])>.012
        gaps=segments[1:,0]-segments[:-1,1]
        assert gaps.min()>.00395 and gaps.max()<.01005,(lod,gaps)
        measurements.extend(gaps)
    for t in GATES:
        gate=(abs(v[:,2]+t)<CLEAR/2)&(v[:,0]<-8)
        measure(gate&(v[:,1]>2),2,19)
        assert [len(set(phase[gate&side])) for side in (-v[:,2]<t,-v[:,2]>t)]==[10,9]
        assert wear[gate&(v[:,1]<.15),2].mean()>wear[gate&(v[:,1]>2),2].mean()+.45
    for x,z,w,h in SHUTTERS:
        measure((abs(v[:,0]-x)<w/2)&(abs(v[:,1]-z)<h/2+.001),0,9)
    for h in (5.27,8.81):
        measure((abs(v[:,0])<.7)&(v[:,1]>h-.01)&(v[:,1]<h+2.),0,10)
    print("Доски LOD",lod,"заготовок",len(set(phase)),"щели, мм",min(measurements)*1000,max(measurements)*1000)


def barn_detail(model,ground,row):
    """Физика посадки, обе колеи, углубления и разметка скатов в выданных GLB."""
    from schafscheune import GATES, HALF, LENGTH, CLEAR, RECESS, GRILLES
    assert row["replaces"]==["SM_wirtschaft-2"] and row["oak_finish"]=="silver_grey"
    base=np.array(row["origin"])
    frame=axes(row["front"])
    col=ground.floor("COL_SchlossCourt")
    surface=ground.floor("SM_SchlossCourt_LOD0",True)
    def height(layer,x,y):
        return layer.height(base[:2]+frame@np.array([x,-y]))-base[2]
    shape=model.points("COL_SchlossBarn2")
    dims=np.ptp(shape,axis=0)
    assert abs(dims[0]-HALF*2)<.0001 and abs(dims[2]-LENGTH)<.0001
    max_error=0.
    for t in GATES:
        for dy in np.linspace(-CLEAR/2,CLEAR/2,13):
            for x in np.linspace(-HALF-2,-HALF+RECESS-.41,19):
                h=height(col,x,t+dy)
                max_error=max(max_error,abs(height(surface,x,t+dy)-h))
            assert abs(h)<.002,(x,t,dy,h)
        for side in (-1,1):
            jamb=shape[(abs(shape[:,2]+t+side*CLEAR/2)<.001)&(shape[:,1]>2.)]
            assert len(jamb) and np.min(abs(jamb[:,0]+HALF-RECESS))<.0001
    assert max_error<.001
    print("Корпус",dims.round(3),"расхождение грунта у двух ворот, мм",max_error*1000)
    for lod in range(3):
        slots={model.data["materials"][b["material"]]["name"]:b["attributes"]
               for b in model.batches(f"SM_SchlossBarn2_LOD{lod}")}
        assert len(slots)<=(12,8,4)[lod]
        assert ("MAT_Straw" in slots)==(lod==0)
        if lod==0:
            leaves=next(b for b in model.batches("SM_SchlossBarn2_LOD0")
                        if model.data["materials"][b["material"]]["name"]=="MAT_Foliage")
            uv=model.array(leaves["attributes"]["TEXCOORD_0"])
            cells=np.floor(4*uv[model.array(leaves["indices"]).reshape(-1,3)])
            assert (np.ptp(cells,axis=1)==0).all()
        tile=slots["MAT_Tile"]
        coords=model.array(tile["POSITION"])
        wear=model.array(tile["COLOR_0"]).astype(float)
        wear/=max(1.,wear.max())
        assert np.isfinite(wear).all()
        eave=coords[:,1]<2.62
        crest=coords[:,1]>15.78
        assert wear[eave,2].mean()>wear[crest,2].mean()+.17
        if lod<2:
            barn_planks(model,slots["MAT_Board"],lod)
            assert np.ptp(coords[eave,1])>.05
            for key in ("MAT_Rubble","MAT_Lime","MAT_Iron","MAT_Limestone","MAT_Oak_Old"):
                assert key in slots
            # Проекция трёх заделок в плоскость щипца. Откосы решёток
            # и пояса исключены. Ни бут за клиньями, ни дыры недопустимы.
            face=sh.box(-7.49,1.96,7.64,4.62)
            for x,z,w,h in GRILLES:
                face-=sh.box(x-w/2-.23,z-h/2-.23,x+w/2+.23,z+h/2+.23)
            triangles=np.concatenate([v[f] for v,_,f in model.triangles(f"SM_SchlossBarn2_LOD{lod}")])
            mask=(triangles[:,:,2].max(axis=1)<.00001)&(triangles[:,:,2].min(axis=1)>-.013)
            tris=triangles[mask]
            parts=sh.polygons(tris[:,:,:2].astype(float))
            parts=parts[(sh.area(parts)>1e-8)&sh.intersects(parts,face)]
            clipped=sh.intersection(parts,face)
            cover=sh.union_all(clipped)
            gap=(face-cover).area
            overlap=sh.area(clipped).sum()-cover.area
            assert gap<4e-6 and abs(overlap)<4e-6,(lod,gap,overlap)
            print("Полоса арок",lod,"зазор и наложение, мм²",gap*1e6,overlap*1e6)
        print("Кровля",lod,"сырость низ / конёк",wear[eave,2].mean().round(3),wear[crest,2].mean().round(3))


def northwest(model,row):
    """Азимут угла, высоты ската и просветы проверяются в экспортированном GLB."""
    from northwest import PLACE,R,EAVE,HEIGHT,CUTS
    from wing_form import EAVES,RIDGES
    assert row["kind"]=="tower" and row["replaces"]==[]
    col=model.points("COL_SchlossNW")
    footprint=col[:,[0,2]]@axes(row["front"]).T+row["origin"][:2]
    assert np.abs(np.linalg.norm(footprint-PLACE,axis=1)-R).max()<.001
    assert col[:,1].min()+LEVEL<WATER and np.isclose(col[:,1].max(),EAVE)
    for lod in range(3):
        mesh=f"SM_SchlossNW_LOD{lod}"
        slots={model.data["materials"][p["material"]]["name"]:p for p in model.batches(mesh)}
        for p in slots.values():
            attr=p["attributes"]
            assert {"TEXCOORD_0","TEXCOORD_1","COLOR_0","TANGENT","NORMAL"}<=attr.keys()
            tri=model.array(p["indices"]).reshape(-1,3)
            uv=model.array(attr["TEXCOORD_0"])[tri]
            assert np.min(np.abs(np.linalg.det(uv[:,1:]-uv[:,:1])))>1.e-10
            assert np.isfinite(model.array(attr["TANGENT"])).all()
            assert np.max(np.ptp(model.array(attr["TEXCOORD_1"])[tri,0],axis=1))<.00001
        roof=model.array(slots["MAT_Shingle"]["attributes"]["POSITION"])
        bottom,top=roof[:,1].min(),roof[:,1].max()
        assert 0<bottom-EAVES[0]-.14<=.5 and top>RIDGES[0]
        assert abs(top-bottom-HEIGHT)<.001
        assert np.isclose(bottom,EAVE) and 11.<=HEIGHT<=12.
        # Ни одна хорда оболочки не проходит перед центром света или щели.
        stone=[]
        for mat in ("MAT_Rubble","MAT_Lime","MAT_Limestone"):
            if mat in slots:
                p=slots[mat]
                stone.append(model.array(p["attributes"]["POSITION"])[model.array(p["indices"]).reshape(-1,3)])
        xyz=np.concatenate(stone)
        for u,h,w,dy,kind in CUTS:
            tangent=xyz[:,:,0]*np.cos(u/R)-(xyz[:,:,2]+R)*np.sin(u/R)
            depth=-xyz[:,:,0]*np.sin(u/R)-(xyz[:,:,2]+R)*np.cos(u/R)
            overlap=(depth.mean(1)<-R+.16)&(xyz[:,:,1].min(1)<h+dy*.5)&(xyz[:,:,1].max(1)>h+dy*.5)
            assert not np.any((tangent.min(1)<-.001)&(tangent.max(1)>.001)&overlap),(lod,u)
        print("№ 1, LOD",lod,"карниз",round(float(bottom+LEVEL),3),"шатёр",round(float(top-bottom),3),
              "открытых светов и щелей",len(CUTS))



def check(folder):
    manifest=json.loads((folder/"manifest.json").read_text())
    budget=json.loads((HERE/"budget.json").read_text())
    rows={r["id"]:r for r in manifest["items"] if r["asset"] in budget}
    source=[r for r in json.loads((HERE/"city.json").read_text())["items"] if r["kind"]!="prop"]
    assert {r["asset"] for r in source}==set(budget)
    required={r["id"] for r in source if r["status"]=="accepted"}
    assert required<=set(rows)<={r["id"] for r in source}
    from core_check import hall,roof_passports
    roof_passports(rows)
    totals=np.zeros((4,2),int)
    for key,row in rows.items():
        name=row["asset"]
        assert budget[name]["0"][0]<=(60000 if row["kind"]=="terrain" else 45000),name
        path=folder/(key+".glb")
        check_glb(path,row["anchors"],row["kind"]=="terrain")
        model=Model(path)
        for lod,(tri,slots) in budget[name].items():
            mesh="COL_"+name if lod=="3" else "SM_"+name+"_LOD"+lod
            batches=model.batches(mesh)
            assert tri==sum(model.data["accessors"][p["indices"]]["count"]//3 for p in batches),mesh
            if lod!="3":
                assert len(batches)==slots
                for p in batches:
                    assert {"TANGENT","COLOR_0","TEXCOORD_0","TEXCOORD_1"}<=p["attributes"].keys()
            totals[int(lod)]+=[tri,slots]
        if key.startswith("schloss_ring_") or key in ("burggraben","north","schloss_barn_1","schloss_barn_2","schloss_barn_3"):
            from core_check import july
            july(model,name)
        if key=="burggraben":
            assert row["edge_error"]<.01
            print("Шов, мм",row["edge_error"]*1000)
            for batch in model.batches("SM_SchlossCourt_LOD0"):
                name_mat=model.data["materials"][batch["material"]]["name"]
                if name_mat=="MAT_Grass":
                    # Средняя часть откоса под крылом. Плоские нормали дают видимый веер.
                    p=model.array(batch["attributes"]["POSITION"])
                    f=model.array(batch["indices"]).reshape(-1,3)
                    centre=p[f].mean(axis=1)
                    sample=f[(p[f,1].min(axis=1)>WATER+.01)&(p[f,1].min(axis=1)<-1)&(p[f,1].max(axis=1)>-2.75)&
                             (centre[:,0]>170)&(centre[:,0]<189)&(centre[:,2]>-47)&(centre[:,2]<-5)]
                    normals=model.array(batch["attributes"]["NORMAL"])[sample]
                    smooth=np.ptp(normals,axis=1).max(axis=1)>.00001
                    assert len(sample)>100 and smooth.mean()>.98
                    print("Сглаживание откоса",smooth.sum(),"/",len(sample))
                if name_mat=="MAT_Foliage":
                    uv=model.array(batch["attributes"]["TEXCOORD_0"])
                    cells=np.floor(4*uv[model.array(batch["indices"]).reshape(-1,3)])
                    assert (np.ptp(cells,axis=1)==0).all()
                    assert not np.any((cells[:,0,:]==[2,3]).all(axis=1))
                    print("Треугольники внутри ячейки атласа, без ячейки 14",len(cells))
                if name_mat!="MAT_Water":
                    continue
                pts=model.array(batch["attributes"]["POSITION"])
                assert np.max(abs(pts[:,1]-WATER))<.0001
                tris=pts[model.array(batch["indices"]).reshape(-1,3)]
                water=sh.union_all(sh.polygons(tris[:,:,[0,2]]))
                assert water.intersection(sh.Polygon(C["schloss"]["outline"])).area<1e-6
                print("Урез, м²",water.area)
        if key in ("blaeserturm","schlosstor","schloss"):
            v=model.points("COL_"+name)
            footprint=sh.MultiPoint(v[:,[0,2]]@axes(row["front"]).T+row["origin"][:2]).convex_hull
            target=sh.Polygon(C["west" if key=="schloss" else key]["outline"])
            distance=footprint.hausdorff_distance(target)
            print(key,"отклонение контура, мм",1000*distance)
            assert distance<(.035 if key=="schlosstor" else .001)
        if key=="palas":
            hall(model,row)
        if key in ("schloss_bastei","schloss_wehrsteg"):
            from bastei_check import scan
            scan(model,row)
        if key.startswith("schloss_ring_") or key in ("schloss_ostturm","schloss-east","schloss-footbridge","schloss_feldwest","schloss_feldost"):
            from east_check import scan
            scan(model,row)
        if key=="schloss_nw":
            northwest(model,row)
        if key=="bergfried":
            from core_check import tower
            tower(model,row,Model(folder/"burggraben.glb"))
        if key=="northeast":
            from core_check import inner
            inner(model,row)
        if key=="north":
            from core_check import gallery
            gallery(model,row)
        if key=="schloss":
            west_detail(model)
            from core_check import west_court
            west_court(model)
        if key in ("schloss_barn_1","schloss_barn_3"):
            v=model.points("COL_"+name)
            footprint=sh.MultiPoint(v[:,[0,2]]@axes(row["front"]).T+row["origin"][:2]).convex_hull
            target=sh.Polygon(C["wirtschaft-"+key[-1]]["outline"])
            distance=footprint.hausdorff_distance(target)
            print(key,"отклонение контура, мм",1000*distance)
            assert distance<.001
        if key=="schloss_barn_2":
            barn_detail(model,Model(folder/"burggraben.glb"),row)
        if key=="schlosstor":
            gate_detail(model,Model(folder/"burgbruecke.glb"))
        if key=="burgbruecke":
            a,b=np.array(C[key]["axis"])
            along=unit(b-a)
            assert np.linalg.norm(np.array(row["origin"][:2])-a)<.001
            assert np.linalg.norm(np.array(row["end"][:2])-b)<.001
            deck=model.floor("COL_"+name)
            parts=model.batches("SM_"+name+"_LOD0")
            for part in parts:
                material=model.data["materials"][part["material"]]["name"]
                v=model.array(part["attributes"]["POSITION"])
                if material=="MAT_Board":
                    assert abs(np.ptp(v[:,0])-C[key]["width"])<.0001
                if material in ("MAT_Iron","MAT_Oak_Old"):
                    upper=v[v[:,1]>.03]
                    assert 2*np.min(abs(upper[:,0]))>C[key]["clear_width"]-.0001
            print("Полная ширина 4,80 м, свободно не менее 4,20 м")
            seam=0
            for sign in (-1,1):
                for x in np.linspace(-1.68,1.68,29):
                    outside=(b if sign>0 else a)+sign*.01*along+x*np.array([-along[1],along[0]])
                    inside=np.linalg.norm(b-a)-.01 if sign>0 else .01
                    seam=max(seam,abs(GROUND.height(outside)-row["origin"][2]-deck.height([x,-inside])))
            print("Стык с исходным макетом, мм",1000*seam)
            assert seam<=.02
    roof_joints(folder,rows)
    print("Треугольники и поверхности, LOD0…2 и COL",totals.tolist())


if __name__=="__main__":
    check(Path(sys.argv[1])/"assets/city")
