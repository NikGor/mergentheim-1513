"""Восток замка. Обмеры экспортированных сеток, вырез прясел и ход створки."""
from pathlib import Path
import json
import sys
import numpy as np
from layout import C,BASE,HERE,GROUND
from feldtor import IDS,PLACE,R,EAST_FLOOR,EAVE,HEIGHT,HINGE,LIGHTS,level
from bastei_check import geometry,hit
from hofmauer import IDS as RING, PIER, LOSS
from stadtaufbau.geometry import Model,axes,trim_wall,write_patch,Surface,section,wall_axes
from stadtaufbau.assemble import resolve,locate,check_threshold,outline,scatter
from export_to_game import check_glb


def swing(parts):
    # Две независимых оси. Положительные u,t направлены к откосу и во двор.
    for sign,key in ((1,"right"),(-1,"left")):
        v=np.vstack([q for mat,q,f,ls,tag in parts if tag==key and "0" in ls])
        s=sign*v[:,0]-HINGE[0]
        t=HINGE[1]-v[:,1]
        for angle in np.linspace(0,np.pi/2,361):
            x=HINGE[0]+s*np.cos(angle)-t*np.sin(angle)
            y=s*np.sin(angle)+t*np.cos(angle)
            assert x.min()>0 and x.max()<2.11
            assert y.min()>-.17 and v[:,2].max()<4.55
        assert x.min()<.013 and abs(x.max()-HINGE[0])<.09


def scan(model,row):
    name=row["asset"]
    frame=axes(row["front"])
    col=model.points("COL_"+name)
    if row["id"]==IDS[0]:
        world=col[:,[0,2]]@frame.T+row["origin"][:2]
        assert abs(np.linalg.norm(world-PLACE,axis=1)-R).max()<.001
        assert np.isclose(col[:,1].max(),EAVE)
        assert np.isclose(EAST_FLOOR+EAVE+HEIGHT,29.33)
    if row["id"]==IDS[2]:
        a,b=np.array(C[IDS[2]]["axis"])
        assert np.linalg.norm(np.array(row["origin"][:2])-a)<.001
        assert np.linalg.norm(np.array(row["end"][:2])-b)<.001
        assert np.isclose(np.ptp(col[col[:,1]>-.14,0]),4.4) and np.isclose(np.ptp(col[:,2]),23.)
        deck=model.floor("COL_"+name)
        seam=0.
        for x in np.linspace(-1.997,1.997,41):
            for y in (0.,23.):
                out=(a if y==0 else b)+x*frame[:,0]
                seam=max(seam,abs(GROUND.height(out)-row["origin"][2]-deck.height([x,-y])))
        print("Перепад с берегом, мм",round(seam*1000,2))
        assert seam<=.02
        assert np.min(np.abs(col[col[:,1]>.6,0]))>=2.
        for y in np.linspace(0.,23.,231):
            # Диагональ рампы COL соединяет противоположные углы
            # с разной поперечной высотой. Не более 8 мм от профиля оси.
            assert abs(deck.height([0.,-y])-level(y))<.008
    for lod in range(3):
        mesh=f"SM_{name}_LOD{lod}"
        for p in model.batches(mesh):
            attr=p["attributes"]
            assert {"TEXCOORD_0","TEXCOORD_1","COLOR_0","TANGENT","NORMAL"}<=attr.keys()
            tri=model.array(p["indices"]).reshape(-1,3)
            uv=model.array(attr["TEXCOORD_0"])[tri].astype(float)
            det=np.abs(np.linalg.det(uv[:,1:]-uv[:,:1]))
            assert np.min(det)>1.e-10,(mesh,model.data["materials"][p["material"]]["name"],sum(det<=1.e-10))
            tone=model.array(attr["TEXCOORD_1"])[tri,0]
            assert np.max(np.ptp(tone,axis=1))<1.e-6
            assert np.isfinite(model.array(attr["TANGENT"])).all()
            material=model.data["materials"][p["material"]]["name"]
            v=model.array(attr["POSITION"])
            edges=v[tri[:,1:]]-v[tri[:,:1]]
            assert np.min(np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1))>1.e-9
            if row["id"]==IDS[0] and material=="MAT_Shingle":
                assert np.allclose([v[:,1].min(),v[:,1].max()],[EAVE,EAVE+HEIGHT],atol=.001)
            if row["id"]==IDS[2] and material=="MAT_Oak_Old":
                above=v[:,1]>np.interp(-v[:,2],[0,6,12,17,23],[0,.22,.29,.19,-.088])+.16
                assert np.min(abs(v[above,0]))>2.
        if row["id"]==IDS[2]:
            # Меряем только доски. Для борта нельзя брать верх поручня.
            boards=[]
            for p in model.batches(mesh):
                if model.data["materials"][p["material"]]["name"] not in ("MAT_Board","MAT_Oak_Fresh","MAT_Dark"):
                    continue
                xyz=model.array(p["attributes"]["POSITION"])[model.array(p["indices"]).reshape(-1,3)]
                boards.extend(xyz[np.ptp(xyz[:,:,0],axis=1)>4.1])
            visible=Surface(np.array(boards))
            errors=[]
            for x in np.linspace(-2.154,2.154,53):
                for station,dy in ((0.,.03),(23.,-.03)):
                    p=(a if station==0 else b)+x*frame[:,0]+dy*frame[:,1]
                    surf=visible.height([x,-station-dy])
                    errors.append(abs(surf+row["origin"][2]-GROUND.height(p)))
            assert max(errors)<.020,errors
            print("Торцы досок, уровень",lod,"перепад с берегом, мм",round(1000*max(errors),2))
        xyz=geometry(model,mesh)
        if row["kind"]=="wall":
            half=row["length_m"]*.5
            for sign in (-1,1):
                for x in np.linspace(-half+.93,half-.93,38):
                    height=row["origin"][2]
                    ground=GROUND.height(frame[:,0]*x+row["origin"][:2])-height
                    if row["id"] in RING:
                        # У обвала потеряны верхние ряды. Отсчёт от местного
                        # грунта, у дальней стены перепад больше полутора метров.
                        levels=(.39,1.52,2.88 if name=="HofRingOst" and abs(x+half-LOSS)<4 else 4.23)
                    else:
                        levels=(.38,1.52,4.52)
                        ground=0.
                    for z in np.array(levels)+ground:
                        mask=(xyz[:,:,0].min(axis=1)<=x)&(xyz[:,:,0].max(axis=1)>=x)
                        assert hit(xyz[mask],np.array([x,z,sign]),[0.,0.,-sign],.68),(name,lod,x,z)
                if name=="FeldWest":
                    from feldmauer import DOOR
                    start=np.array([half-DOOR,1.03,sign])
                    assert not hit(xyz,start,[0.,0.,-sign],.45)
                    assert hit(xyz,start,[0.,0.,-sign],.52)
            if name=="HofRingNord":
                # Носок опоры выступает во двор с постепенным отступом.
                for triangles in (xyz,geometry(model,"COL_"+name)):
                    assert hit(triangles,[PIER-half,.44,2.4],[0.,0.,-1.],.79)
                    assert not hit(triangles,[PIER-half,3.54,2.4],[0.,0.,-1.],.8)
            if name=="HofRingOst":
                for triangles in (xyz,geometry(model,"COL_"+name)):
                    assert not hit(triangles,[LOSS+.56-half,4.33,1.],[0.,0.,-1.],2.)
                    assert hit(triangles,[LOSS+.56-half,2.73,1.],[0.,0.,-1.],2.)
            # Торцы тела стены и COL в согласованной плоскости среза.
            for station,cut in zip(row["path"],row["cuts"]):
                n=np.array([-cut[1],cut[0]])
                for vertices in (col,xyz.reshape(-1,3)):
                    p=vertices[:,[0,2]]@frame.T+row["origin"][:2]-station
                    seam=p[np.abs(p@n)<.001]
                    assert np.ptp(seam@cut)>1.19
        if row["id"]==IDS[1]:
            for x in np.linspace(-1.76,1.76,19):
                for h in (.18,1.65,2.61):
                    assert not hit(xyz,np.array([x,h,.2]),[0.,0.,-1.],6.5),(lod,x,h)
            for x in (-1.815,1.815):
                assert hit(xyz,np.array([x,1.65,.2]),[0.,0.,-1.],.8)
            for batch in model.batches(mesh):
                if model.data["materials"][batch["material"]]["name"]!="MAT_Lime":
                    continue
                p=model.array(batch["attributes"]["POSITION"])
                n=model.array(batch["attributes"]["NORMAL"])
                for side in (-1,1):
                    inside=(abs(p[:,0]*side-2.11)<.03)&(p[:,2]<-.59)&(p[:,2]>-5.41)
                    if lod==0:
                        assert (side*n[inside,0]<-.99).sum()>10
            assert not hit(xyz,np.array([0.,4.39,.2]),[0.,0.,-1.],6.6)
            assert hit(xyz,np.array([0.,4.48,.2]),[0.,0.,-1.],6.6)
        if row["id"]==IDS[0] and lod!=2:
            for s,d,width,height,_ in LIGHTS:
                direction=np.array([np.sin(s/R),0.,np.cos(s/R)])
                origin=np.array([0.,EAVE-d+height*.48,-R])+direction*(R+.4)
                assert not hit(xyz,origin,-direction,.435)
                assert hit(xyz,origin,-direction,.78)
    print(name,"проверены привязка, размеры и UV трёх уровней")


def existing(folder,key,layout):
    with (folder/(key+".dat")).open("rb") as stream:
        for index,count,n in layout:
            v=np.fromfile(stream,"<f4",count*3).reshape(-1,3)
            normals=np.fromfile(stream,"<f4",count*3).reshape(-1,3)
            f=np.fromfile(stream,"<i4",n).reshape(-1,3)
            yield v,normals,f[:,[0,2,1]]


def pasture(w,rows,plots,loaded):
    from court_tracks import routes
    import layout
    import shapely as sh
    a,b=np.array(C["schloss-east"]["axis"])
    road=sh.union_all([*routes(layout).values(),sh.LineString([a,a-4*(b-a)])])
    area,soil,visible,_=plots[0]
    for row in rows:
        if row["kind"]!="prop":
            continue
        key=row["id"]
        path=w/(key+".glb")
        check_glb(path,[],False)
        model=Model(path)
        rail=row["asset"]=="Rails"
        row["front"]=[0.,1.]
        scatter(row,GROUND,plots,row)
        spacing=[]
        depth=[]
        for x,y,z,angle,scale in row["points"]:
            pos=np.array([x,y])
            d=np.deg2rad(angle)
            along=np.array([np.cos(d),-np.sin(d)])
            cross=np.array([-along[1],along[0]])
            feet=(.064,2.936) if rail else (-.66,.66)
            for dx in feet:
                for dy in ((-.065,.065) if rail else (-.321,.321)):
                    foot=pos+dx*along+dy*cross
                    assert area.covers(sh.Point(foot))
                    spacing.append(road.distance(sh.Point(foot)))
                    depth.append(visible.height(foot)-z+(.233 if rail else 0))
            assert abs(z-soil.height(pos))<.055
        assert min(spacing)>5.
        assert min(depth)>=(.17 if rail else -.0001) and max(depth)<(.29 if rail else .032)
        assert all(model.batches(f"SM_{row['asset']}_LOD{lod}") for lod in range(3))
        print(row["asset"],"опор",len(depth)//2,"до оси колей",round(min(spacing),2),
              "заглубление, мм",np.round(1000*np.array([min(depth),max(depth)]),1))
        loaded[key]=row


def check(w,folder):
    rows=json.loads((w/"city.json").read_text())["items"]
    own={r["id"]:r for r in rows}
    previous=json.loads((HERE/"city.json").read_text())["items"]
    keep=lambda items:[r for r in items if r["id"] not in IDS and r["id"] not in RING and r["kind"]!="prop"]
    assert keep(previous)==keep(rows)
    manifest=json.loads((folder/"manifest.json").read_text())
    loaded={row["id"]:row for row in manifest["items"]}
    courtyard=own["burggraben"]
    soil=Model(w/"burggraben.glb")
    plots=[(outline(courtyard["outline"]),soil.floor("COL_SchlossCourt"),
            soil.floor("SM_SchlossCourt_LOD0",True),courtyard)]
    masks={"SM_Schlossmauer":[],"SM_Schlossmauer_Ost_Sued":[]}
    owners={}
    walls=[k for k in RING if k in own]
    spans=[]
    for key in (*IDS,*walls,"schloss_nw","schloss_bastei","schloss_wehrsteg"):
        row=own[key]
        path=w/(key+".glb")
        model=Model(path)
        _,names,required=resolve(row,BASE,owners)
        row["anchors"]=required
        check_glb(path,required,False)
        info=json.loads(model.nodes["COL_"+row["asset"]]["extras"]["plot"])
        locate(row,BASE,info,names,row,masks)
        if row["kind"]=="wall":
            span,cut=section(row,model,GROUND,wall_axes())
            masks[row["axis"]].extend(cut)
            spans.append((row["axis"],*span,row))
            print(row["axis"],"длина прясла, м",round(span[1]-span[0],3))
        elif key in IDS:
            check_threshold(row,row,GROUND,plots)
        loaded[key]=row
    if walls:
        assert len(walls)==len(RING)
        link=loaded["curtain_auerain"]
        axis="SM_Schlossmauer_Ost_Sued"
        import shapely as sh
        at=wall_axes()[axis].project(sh.Point(link["path"][0]))
        spans.append((axis,at,at+link["length_m"],link))
        spans.sort(key=lambda t:t[:3])
        for (axis,_,end,left),(next_axis,start,_,right) in zip(spans,spans[1:]):
            if axis!=next_axis:continue
            assert abs(end-start)<.001
            assert abs(np.dot(left["cuts"][1],right["cuts"][0]))>.99999
            assert abs(left["width"]-right["width"])<.001
            print("Срез",left["id"],right["id"],"зазор, мм",round(abs(end-start)*1000,3))
    pasture(w,rows,plots,loaded)
    patches={}
    for key,pieces in masks.items():
        src=existing(folder,key,manifest["patches"][key]) if key in manifest["patches"] else BASE.triangles(key)
        patches[key]=write_patch(w/(key+".dat"),[trim_wall(*args,pieces) for args in src])
    for key in (*IDS[3:],*walls):
        item=loaded[key]
        axis=item["axis"]
        rest=np.concatenate([np.empty((0,3,3)),*[v[f] for v,n,f in existing(w,axis,patches[axis])]])
        a,b=np.array(item["path"])
        across=np.array(item["front"])
        for t in np.linspace(.035,.965,61):
            x,y=a+(b-a)*t-across
            ray=np.array([x,item["origin"][2]+1.35,y])
            assert not hit(rest,ray,[across[0],0.,across[1]],2.),(axis,t)
        print(axis,"61 поперечный луч без остатка серого прясла")
    dest=w/"compare"
    dest.mkdir(exist_ok=True)
    for key,r in own.items():
        file=key+".glb"
        target=w/file if (w/file).exists() else folder/file
        assert target.is_file(),target
        if (dest/file).is_symlink():
            (dest/file).unlink()
        (dest/file).symlink_to(target.resolve())
        if "house_age" in r:
            loaded[key]["house_age"]=r["house_age"]
    (dest/"manifest.json").write_text(json.dumps(dict(items=[loaded[k] for k in own],patches=patches)))
    if (w/"geometry.json").exists():
        source=json.loads((w/"geometry.json").read_text())
        if "SchlossFieldGate" in source:
            swing(source["SchlossFieldGate"])
    import verify
    verify.HERE=w
    verify.check(dest)


if __name__=="__main__":
    check(Path(sys.argv[1]),Path(sys.argv[2]))
