"""Перенос оболочки в игровые меши с общими материалами. В исходнике ничего не запекается в карты."""
from math import atan2
import sys
import json
from pathlib import Path
import numpy as np
import bpy
import bmesh

from types import SimpleNamespace
# Blender запускает встроенный Python отдельно от python3 -B.
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))


def choose(mat,asset,level):
    if level==1 and (asset in ("SchlossChapel","SchlossEastTower") or asset.startswith("SchlossFieldGate")) and mat=="Board":
        return "Oak_Old"
    if level==1 and mat=="Ashlar" and asset!="SchlossChapel":
        return "Rubble"
    if level == 2:
        if mat in ("Ashlar","Limestone"):
            return "Rubble"
        if mat in ("Iron","Board","Oak_Fresh","Oak_Old"):
            return "Dark"
    if level==1 and asset=="Burgbruecke" and mat=="Oak_Fresh":
        return "Board"
    return mat


def coat(mesh,grain,seed,weathering,verge,traffic):
    # Рёбра и откосы получают собственную плоскую метрическую проекцию.
    xyz=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get("co",xyz.ravel())
    ids=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get("vertex_index",ids)
    p=xyz[ids]
    normals=np.empty((len(mesh.polygons),3),np.float32)
    mesh.polygons.foreach_get("normal",normals.ravel())
    counts=np.empty(len(normals),np.int32)
    mesh.polygons.foreach_get("loop_total",counts)
    n=normals.repeat(counts,axis=0)
    # Горизонтальные швы камня, V идёт вверх по скату. Волокно вдоль длинной оси.
    u=np.cross([0,0,1.],n)
    u[np.abs(n[:,2])>.9999]=[1,0,0]
    axis=grain[ids]
    wood=np.linalg.norm(axis,axis=1)>.6
    end=wood & (abs((axis*n).sum(1))>.96)
    u[wood&~end]=axis[wood&~end]
    u-=n*(u*n).sum(1)[:,None]
    u/=np.maximum(np.linalg.norm(u,axis=1)[:,None],1.e-12)
    v=np.cross(n,u)
    tex=seed[ids]
    # Центр торца в метрах, сдвиг отдельно для каждой доски.
    pt=p.copy()
    pt[end]-=tex[end,3:6]
    uv=np.column_stack(((pt*u).sum(1),(pt*v).sum(1)))
    # Камни цоколя и старого угла выложены поштучно.
    uv[:,0]+=np.maximum(tex[:,8]-10.,0.)
    mark=(tex[:,7]>0)&(tex[:,10]>=0)
    bank=tex[:,10]<0
    mapped=bank & ((np.abs(n[:,0])<.99999)|(tex[:,10]<-1))
    # У черепичного верха ограды единая развёртка параллельно коньку.
    # Вертикальные срезы и торцы сохраняют метрическую проекцию по нормали.
    mapped &= (tex[:,10]!=-3.) | (n[:,2]>.5)
    uv[mapped]=tex[mapped,7:9]
    tex[bank,10]=1.
    uv[mark]=tex[mark,7:9]
    uv1=mesh.uv_layers.new(name="UVMap")
    uv1.data.foreach_set("uv",np.ascontiguousarray(uv,np.float32).ravel())
    piece=tex[:,:2].copy()
    piece[end,1]+=2
    uv2=mesh.uv_layers.new(name="Piece",do_init=False)
    uv2.data.foreach_set("uv",np.ascontiguousarray(piece,np.float32).ravel())
    mesh.uv_layers.active_index=0
    uv1.active_render=True
    attr=mesh.color_attributes.new(name="Wear",type="FLOAT_COLOR",domain="CORNER")
    mesh.color_attributes.active_color_index=mesh.color_attributes.find("Wear")
    z=p[:,2]
    wet=np.clip((.65-z)/1.53,0,1)
    dirt=np.clip((1.05-z)/.9,0,1)
    shade=tex[:,2]
    wear=np.column_stack([dirt*(.6+.38*shade),tex[:,6],wet*(.50+.33*shade),.25+.53*shade])
    # От каждого участка к следующему меняется состояние поверхности, не рисунок карты.
    soil=tex[:,9]>=0
    wear[soil,0]=tex[soil,9]*.37
    wear[soil,2]=tex[soil,9]
    wear[soil,3]=.27+.54*tex[soil,9]
    wear[:,0]*=tex[:,10]
    wear[:,2]*=tex[:,10]
    plaster=tex[:,9]<-1
    wear[plaster,0]=(-2.-tex[plaster,9])*.006
    wear[plaster,2]=(-2.-tex[plaster,9])*.085
    wear[plaster,3]=tex[plaster,2]
    wear[mark]=[0,0,0,.33]
    if verge:
        # Затоптанная земля переходит на соседнюю дернину. В вершинах
        # среза обе сетки имеют одни координаты, маска сходит к траве.
        margin=np.isin(ids,verge)
        wear[margin,0]=.78+.21*np.sin(p[margin,0]*3.-p[margin,1]*1.3)
        wear[margin,2]=.04
    for start,soil_dirt in traffic:
        mask=(ids>=start)&(ids<start+len(soil_dirt))
        dirt=soil_dirt[ids[mask]-start]
        wear[mask,0]=np.where(dirt>=0,dirt,wear[mask,0])
    if weathering:
        wear=np.vstack(weathering)[ids]
    attr.data.foreach_set("color",np.ascontiguousarray(wear,np.float32).ravel())


def gate_courses():
    """Кладка городского лица. Общие с Hadertor перевязка, клинья и подбой."""
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stadtbefestigung"))
    from stonework import rubble
    class Strip:
        tone=1.
        def add(self,pts,faces,key,age):
            # Весь бут одного тона, включая углы. У основания сколы крупнее.
            p=SimpleNamespace(name="course",vertices=np.array(pts),faces=faces,
                              tone=self.tone,age=age)
            out.append((p,key,(0,)))
    b=Strip()
    out=[]
    # Граница контуров берётся из размеров ниши, щели, гнёзд и консолей.
    holes=[(-1.37,.77,5.08,8.48),(1.144,2.296,5.97,7.452),
           (1.20,1.64,10.91,11.39),(-3.25,-3.09,9.43,9.60),(-1.04,-.88,9.47,9.61),
           (3.18,3.32,9.45,9.60),(-3.03,-2.85,12.67,12.80)]
    # На каждом участке кладчик сводит постели раз в два-три ряда.
    # В соседней захватке тот же подъём набран другим числом камней.
    rng=np.random.default_rng(1284)
    z=-.025
    k=0
    while z<14.13:
        h=min(14.16-z,rng.uniform(.39,.73))
        gaps=[(-4.35,4.35)]
        keep=list(holes)
        if z<4.98:
            r=np.sqrt(max(0.,2.12**2-max(0.,z-2.86)**2))
            keep.append((-r,r,-1,4.98))
        for l,r,low,high in keep:
            if z>=high or z+h<=low:
                continue
            gaps=[(u,v) for a,c in gaps for u,v in [(a,min(l,c)),(max(a,r),c)] if v-u>.135]
        for j,(a,c) in enumerate(gaps):
            if h<.069:
                continue
            num=max(1,int((c-a)/rng.uniform(1.6,2.52)))
            cuts=np.linspace(a,c,num+1)
            cuts[1:-1]+=rng.uniform(-.45,.45,num-1)
            for idx,(left,right) in enumerate(zip(cuts,cuts[1:])):
                count=max(1,round(h/rng.uniform(.175,.335)))
                rows=rng.uniform(.60,1.49,count)
                rows*=h/rows.sum()
                def settle(p):
                    x,y,t=p
                    # Одна постель для обеих сторон стыка. У проёмов оставляем запас.
                    shift=.029*np.sin(1.74*x+1.6*t)+.014*np.cos(3.21*x-.73*t)
                    return (x,y,t+shift*min(1.,t+.03,14.18-t))
                rubble(b,left,right,z,rows,1513+97*k+11*j+idx,point=settle,
                       face=.002,back=.104,rich=False)
        z+=h
        k+=1
    print("Кладка Schloßthor",len(out),"камней",k,"рядов")
    return out


def scarp_coordinates(points):
    """Метры вдоль бровки и по высоте. Одинаковая UV на общем ребре обеих граней."""
    path=Path(__file__).with_name("plan-1513.json")
    edge=np.array(json.loads(path.read_text())["contours"]["burggraben"]["outline"])
    xy=points[:,:2]*[1,-1]
    best=np.full(len(xy),np.inf)
    arc=np.zeros(len(xy))
    run=0.
    for a,b in zip(edge,np.roll(edge,-1,axis=0)):
        length=np.linalg.norm(b-a)
        d=(b-a)/length
        t=np.clip((xy-a)@d,0.,length)
        dist=np.linalg.norm(xy-a-t[:,None]*d,axis=1)
        update=dist<best
        arc[update]=run+t[update]
        best[update]=dist[update]
        run+=length
    # Последнее ребро переходит через начало замкнутого обхода.
    tex=arc.reshape(-1,3)
    tex[(np.ptp(tex,axis=1)>run*.5)[:,None] & (tex<run*.5)]+=run
    return np.column_stack((arc,points[:,2]))


def packet(name,level,pieces):
    # Одно тело с независимыми островами на уровень. Отдельные элементы сохраняют зерно.
    verts,faces,slots,material,grain,tones=[],[],[],{},[],[]
    weathering=[]
    verge=[]
    traffic=[]
    pressed={tuple(q) for piece,_,_ in pieces if piece.name=="wheel" for q in piece.vertices}
    edge={tuple(q) for piece,mat,_ in pieces if piece.name=="bank" and mat=="Earth" for q in piece.vertices}
    track={tuple(q) for piece,_,_ in pieces if piece.name=="forecourt" for q in piece.vertices}
    rut_bottom={tuple(q) for piece,_,_ in pieces if piece.name=="rut" for q in piece.vertices}
    skin=set()
    scarp=[]
    drum=[]
    rng=np.random.default_rng(sum((j+7)*ord(a) for j,a in enumerate(name)))
    for p,m,lods in pieces:
        seed,aged,token=rng.random(3)
        if level not in lods:
            continue
        mat=choose(m,name,level)
        base=len(verts)
        v=p.vertices
        if p.name=="exposed" or p.name.startswith("skin/") or (p.name.startswith("west/") and np.ptp(v[:,1])<.021):
            skin.update(range(base,base+len(v)))
        if p.name.startswith("skin/drum/"):
            drum.extend(range(base,base+len(v)))
        if p.name=="scarp":
            scarp.extend(range(base,base+len(v)))
        verts.extend(v)
        faces.extend([[base+i for i in face] for face in p.faces])
        if level==3:
            continue
        slots.extend([material.setdefault(mat,len(material))]*len(p.faces))
        axis=np.zeros(3)
        tone=offset=0.
        if m in ("Board","Oak_Old","Oak_Fresh","Limestone"):
            if m!="Limestone":
                # У длинного бруса учитываем наклон, в полотне двери — вертикаль.
                cov=v-v.mean(0)
                axis=np.linalg.eigh(cov.T@cov)[1][:,-1]
                if p.name.startswith("plank/") or (m=="Board" and np.ptp(v[:,2])>1.3
                        and np.ptp(v[:,2])>.52*max(np.ptp(v[:,0]),np.ptp(v[:,1]))):
                    axis=np.array([0,0,1])
            tone=.71+.46*seed if m!="Limestone" else .76+.42*seed
            offset=2.+token if m!="Limestone" else 2.
        if m=="Tile" and np.linalg.norm(np.ptp(v,axis=0))<.79:
            tone,offset=.69+.54*seed,2.+token
        if m=="Limestone":
            tone=1.+.223*seed
        grain.extend([axis]*len(v))
        t=np.tile([tone,offset,aged,*v.mean(0),.74 if p.name=="hearth" else 0.,0.,0.,-1.,1.],(len(v),1))
        if m=="Lime" and np.ptp(v[:,2])>4.5:
            # Брызги приходятся на каменное основание. Глубокие вершины под землёй
            # не должны растягивать сырость до самого карниза известковой стены.
            t[:,10]=.195
            t[:,2]=.084+.122*aged
        if p.name.startswith("west/"):
            # Нахлёст извести един для обеих сторон стыка. Фаза текстуры
            # постоянна, смещается только граница между возрастами побелки.
            x,_,z=v.T
            from wing_form import YEARS,LIGHTS
            centre=LIGHTS[3][0][0]
            age=np.full_like(x,(1513-YEARS[0])/54.)
            for j,seam in enumerate([-20.56,-8.92,centre-3.7,centre+3.7,19.74]):
                over=.091*np.sin(2.36*z+j)+.051*np.cos(4.5*z-j)
                k=np.clip((x-seam-over)/.32+.5,0,1)
                age+=(YEARS[j]-YEARS[j+1])/54*k*k*(3-2*k)
            t[:,0]=1.034-.083*age
            t[:,1]=2.
            t[:,9]=-2.-np.clip((1.6-z)*.84+.24*np.sin(1.17*x),0,1)
            t[:,2]=np.clip(.11+.68*age+.062*np.cos(x+.62*z),0,1)
        if p.name=="foot":
            # От непрерывной бровки по скосу, затем отвесно вниз.
            q=v.reshape(-1,6,3)
            length=np.linalg.norm(np.diff(q[:,:,:],axis=1),axis=2)
            t[:,7]=v[:,0]
            t[:,8]=(q[:,4:5,2]+np.column_stack([np.zeros(len(q)),length.cumsum(1)])
                    -length[:,:4].sum(1)[:,None]).ravel()
            t[:,10]=-1.
            t[:,0:3]=[.92,2.,.44]
        if (p.name.startswith("west/") or p.name=="exposed") and np.ptp(v[:,1])<.021:
            # Щёки выкрашенной извести используют ту же проекцию, что и лицо.
            t[:,7:9]=v[:,[0,2]]
            t[:,10]=-1.
        if p.name in ("crack","exposed","shield"):
            t[:,0]={"crack":.69,"shield":1.22,"exposed":.94}[p.name]
            t[:,1]=2.
            t[:,2]=.34
        if name in ("SchlossNorth","SchlossNortheast","SchlossPalas","SchlossSoutheast","SchlossChapel"):
            from core_wear import wear
            from core_form import ROOFS
            key="schlosskapelle" if name=="SchlossChapel" else name[7:].lower()
            eaves=9.54 if key=="southeast" else ROOFS[key][0]
            weathering.append(wear(p.name,m,v,t,seed,eaves))
            if m=="Lime" and key=="palas":
                t[:,:2]=[.91,2.]
            if key in ("southeast","schlosskapelle"):
                from chapel_wear import surface
                surface(key,p.name,m,v,t,seed,weathering[-1])
            if m=="Lime" and key=="north":
                # После затирки стены долго остаются светлыми. Не меняем
                # даты D31 и рисунок сырости в нижней части стены.
                t[:,0]=1.23
                t[:,1]=2.
                weathering[-1][:,3]*=.36
        if name=="SchlossWest" and p.name.startswith("skin/bed/"):
            kind=p.name.split("/")[2]
            t[:,7:9]=v[:,[0,2]]*(1.4 if kind=="fill" else .85)
            t[:,10]=-2.
            t[:,:2]=[1.13 if kind=="fill" else .875,2.]
            t[:,2]=.34
        if name=="SchlossWest" and m=="Lime":
            t[:,0]=1.22 if np.ptp(v[:,1])>.10 else 1.23-.035*t[:,2]
            t[:,1]=2.
            t[:,2]*=.38
            if p.name.startswith("west/") and v[:,1].min()>12.46:
                # На стыке бывшей пристройки раствор сырел у пазов под черепицу.
                x,_,z=v.T
                gable_line=4.91-.678*abs(x+5.01)
                fade=np.clip((3.56-abs(x+5.01))*3,0,1)
                band=fade*np.exp(-((z-gable_line+.015)/.206)**2)
                t[:,0]-=.212*band
                t[:,2]+=.19*band
        if name in ("SchlossBastei","SchlossWehrsteg"):
            from ring_wear import surface
            weathering.append(surface(name,p.name,m,v,t,seed))
        if name.startswith(("SchlossFieldGate","HofRing")) or name in ("SchlossEastTower","Feldbruecke","FeldWest","FeldOst"):
            from east_wear import surface as east_surface
            weathering.append(east_surface(name,p.name,m,v,t,seed))
        if name=="SchlossNW":
            from northwest_wear import wear as northwest_wear
            weathering.append(northwest_wear(p.name,m,v,t))
        if name=="SchlossKeep":
            from core_wear import wear
            weathering.append(wear(p.name,m,v,t,seed,18.46))
        if name=="SchlossBarn2":
            from schafscheune import weather
            weathering.append(weather(p.name,m,v,t,seed))
        if p.name.startswith("plant/"):
            cell=int(p.name.split("/")[1])
            # Берём плотную сердцевину травы. Редкие наружные листья не
            # образуют отдельного круглого контура вокруг каждого пучка.
            l,r=(16,48) if cell in (7,12,13) else (1,63)
            t[:,7:9]=np.array([[l,1],[r,1],[r,63],[l,63]])/256+[cell%4*.25,.75-cell//4*.25]
            if cell in (7,8,12,13,15):
                # Один Piece на всю карточку, включая оба треугольника.
                # Влажность зависит от места корня относительно воды.
                x,y,z=v[:2].mean(0)
                patch=.14*np.sin(1.33*x+.76*y)+.09*np.cos(2.91*y)
                dry=.14+.24*(z+3.275) if name=="SchlossCourt" else .76
                t[:,:2]=[.93+patch,4.+np.clip(dry+patch,.01,.96)]
        if p.name.startswith("gravel/"):
            stone,phase,dust,soot,damp,age=map(float,p.name.split("/")[1:])
            t[:,:2]=[stone,phase]
            t[:,6]=soot
            t[:,9]=damp
            traffic.append((base,np.full(len(v),dust)))
        if p.name=="dung":
            scarp.extend(range(base,base+len(v)))
            t[:,:2]=[.81+.12*seed,2.+token]
            t[:,6]=.15+.13*seed
            t[:,9]=.44+.25*aged
            traffic.append((base,np.full(len(v),.67)))
        if p.name=="litter":
            t[:,9]=.09+.27*seed
            t[:,:2]=[.78+.36*aged,2.+token]
        if p.name.startswith("wash"):
            years=1513-int(p.name[4:])
            t[:,2]=np.clip(.02+years/54+.084*np.cos(v[:,0]+.62*v[:,2]),0,1)
            t[:,10]=.26
        if p.name in ("join","corbel"):
            t[:,1]=2.
            t[:,0]=.76+.18*seed
        if p.name=="slope":
            # Перекрывающиеся области разного возраста вместо ровного тона от щипца до щипца.
            x,y,z=p.vertices.T
            t[:,2]=np.clip(.47+.25*np.sin(.62*x-.44*y+.13*z)+.14*np.sin(1.7*x+.84*y)
                           +.23*np.cos(.92*z-.37*x+.61*y),.015,.985)
        if m=="Sign":
            cell=int(p.name)
            t[:,7:9]=np.array([(1,1),(31,1),(31,31),(1,31)])/128.+[cell%4*.25,.75-cell//4*.25]
        if p.name=="course":
            t[:,0]=p.tone
            t[:,2]=p.age
            t[:,10]=.28
        if p.name=="scarp":
            t[:,7:9]=scarp_coordinates(v)
            t[:,10]=-1.
        if p.name.startswith("algae/"):
            # Центральный мазок первой ячейки атласа, полупрозрачные края.
            x,y,a,b,dx,dy=map(float,p.name.split("/")[1:])
            t[:,7:9]=(v[:,:2]-[x,y])@np.array([[dx,-dy],[dy,dx]])*[.091/a,.063/b]+[.125,.875]
            t[:,9]=.81
        if p.name in ("bank","scarp"):
            t[:,9]=np.clip((-.7-v[:,2])*.34,0.,1.)
        if p.name=="bank" and m=="Grass":
            verge.extend(base+i for i,q in enumerate(v) if tuple(q) in track)
        if p.name in ("forecourt","rut_edge","rut") or (p.name=="bank" and m in ("Earth","Grass")):
            # Сетка двора нарезана по границам покрытия и вмятинам колёс.
            # Единая проекция в плане не поворачивает рисунок на ребре.
            center=v.reshape(-1,3,3).mean(axis=1)
            near=((center[:,0]>289)&(center[:,0]<342)&(center[:,1]>92)&(center[:,1]<162)).repeat(3)
            if p.name!="bank":
                near[:]=True
            scarp.extend(base+np.flatnonzero(near))
            t[near,7:9]=v[near,:2]
            t[near,10]=-1.
        if p.name in ("forecourt","rut_edge","rut"):
            damp=.14+.052*np.cos(v[:,0]*2.59+v[:,1])
            bottom=np.array([tuple(q) in rut_bottom for q in v])
            fade=np.clip((v[:,0]-305.2)/3.3,0.,1.)*np.clip((315.5-v[:,0]+.057*(v[:,1]-120.))/.78,0.,1.)
            t[:,9]=damp+bottom*fade*(.164+.097*np.sin(v[:,0]*2.71+v[:,1]*.83))
        if p.name in ("bank","forecourt","wheel_lip","wheel") and m in ("Earth","Grass"):
            from court_wear import road
            traffic.append((base,road(v,p.name,m,t,base,scarp,pressed,edge)))
        if p.name=="scarp" and m=="Earth":
            t[:,9]*=.43
        if name=="Burgbruecke" and m in ("Board","Oak_Fresh"):
            t[:,10]=.36
        if name=="Burgbruecke" and m=="Oak_Old":
            t[:,10]=np.where(v[:,2]<-2.95,1.,.165)
        tones.extend(t)
    key="COL_"+name if level==3 else f"SM_{name}_LOD{level}"
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata(np.array(verts).tolist(),[],faces)
    assert not mesh.validate(),key
    for m in material:
        slot="MAT_"+m
        mat=bpy.data.materials.get(slot) or bpy.data.materials.new(slot)
        mat.diffuse_color=(*dict(Rubble=(.37,.32,.26),Tile=(.42,.16,.09),Oak_Old=(.14,.093,.069),
                                Board=(.24,.17,.12),Lime=(.87,.78,.62),Glass=(.11,.16,.14),Water=(.12,.22,.21),
                                Dark=(.043,.044,.035),Earth=(.24,.19,.12),Grass=(.16,.22,.095),
                                Iron=(.07,.064,.06)).get(m,(.59,.48,.35)),1)
        mesh.materials.append(mat)
    if level!=3:
        mesh.polygons.foreach_set("material_index",np.array(slots,np.int32))
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=[face for face in bm.faces if len(face.verts)>4])
    if name!="SchlossCourt":
        # На разомкнутых карточках Blender произвольно меняет сторону рисунка.
        marks=material.get("Sign",-1)
        bmesh.ops.recalc_face_normals(bm,faces=[face for face in bm.faces if face.material_index!=marks and face.verts[0].index not in skin])
    else:
        bm.normal_update()
        bmesh.ops.reverse_faces(bm,faces=[face for face in bm.faces if face.normal.z<0])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert len(mesh.vertices)==len(verts)
    if level!=3:
        coat(mesh,np.array(grain),np.array(tones),weathering,verge,traffic)
    if drum and level<3:
        # Только поверхность цилиндра. У плит, косяков и гнёзд собственные грани.
        normals=np.zeros((len(verts),3),np.float32)
        from northwest_wear import R
        from east_wear import EAST_RADIUS
        centres={"SchlossNW":R,"SchlossBastei":5.,"SchlossEastTower":EAST_RADIUS}
        radius=np.array(verts)[drum,:2]-[0.,centres.get(name,4.5)]
        normals[drum,:2]=radius/np.linalg.norm(radius,axis=1)[:,None]
        marked=set(drum)
        for face in mesh.polygons:
            if face.vertices[0] in marked:
                face.use_smooth=True
        # Пересчитываем по петлям. Нулевые нормали по вершинам сглаживали
        # также прямые кромки клиньев, пяту тетивы и сколы камней.
        split=np.array([normals[l.vertex_index] if l.vertex_index in marked
                        else f.normal[:] for f in mesh.polygons for l in
                        mesh.loops[f.loop_start:f.loop_start+f.loop_total]])
        mesh.normals_split_custom_set(split.tolist())
        mesh.update()
    if level==0 and scarp:
        # Излом у воды и бровка остаются резкими. Между ними усредняем только
        # освещение совпадающих вершин на откосе и у амбара, без изменения коллизии.
        normals=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get("normal",normals.ravel())
        scarp=sorted(set(scarp))
        _,inv=np.unique(np.array(verts)[scarp].round(5),axis=0,return_inverse=True)
        averaged=np.zeros((inv.max()+1,3))
        np.add.at(averaged,inv,normals[scarp])
        averaged/=np.maximum(np.linalg.norm(averaged,axis=1)[:,None],1.e-9)
        normals[scarp]=averaged[inv]
        mesh.polygons.foreach_set("use_smooth",np.ones(len(mesh.polygons),bool))
        # Сохраняем плоскими стойки отдельных камней.
        marked=set(scarp)
        for face in mesh.polygons:
            if face.vertices[0] not in marked:
                face.use_smooth=False
        normals[[i for i in range(len(verts)) if i not in marked]]=0.
        mesh.normals_split_custom_set_from_vertices(normals.tolist())
        mesh.update()
    mesh.calc_loop_triangles()
    print(key,len(mesh.loop_triangles),len(mesh.materials))
    return bpy.data.objects.new(key,mesh)


def create(folder,append=False):
    if not append:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    else:
        assert bpy.context.scene.name=="03_Game"
    scene=bpy.context.scene
    scene.name="03_Game"
    scene.unit_settings.system="METRIC"
    data=json.loads((folder/"geometry.json").read_text())
    budget={}
    for row in json.loads((folder/"city.json").read_text())["items"]:
        if row["kind"]=="prop":
            continue
        key=row["asset"]
        if append and key not in data:
            assert bpy.data.objects.get("ROOT_"+key)
            continue
        if append and bpy.data.objects.get("ROOT_"+key):
            assert (key.startswith("HofRing") or key in ("SchlossNW","SchlossBastei","SchlossWehrsteg","SchlossCourt",
                           "SchlossEastTower","SchlossFieldGate","Feldbruecke","FeldWest","FeldOst")) and Path(bpy.data.filepath).parent!=folder
            old=bpy.data.collections["Export_"+key]
            for ob in list(old.objects):
                mesh=ob.data
                bpy.data.objects.remove(ob,do_unlink=True)
                if mesh and not mesh.users:
                    bpy.data.meshes.remove(mesh)
            bpy.data.collections.remove(old)
        assert not bpy.data.objects.get("ROOT_"+key)
        origin=row.get("origin",[0,0,0])
        x,z,h=origin
        if row["kind"]=="bridge":
            d,e=np.subtract(row["end"][:2],[x,z])
        else:
            d,e=np.subtract([x,z],row.get("street",[0,1]))
        group=bpy.data.collections.new("Export_"+key)
        scene.collection.children.link(group)
        root=bpy.data.objects.new("ROOT_"+key,None)
        root.location=x,-z,h
        root.rotation_euler.z=atan2(-d,-e)
        root.empty_display_size=.34
        group.objects.link(root)
        packets={"":[]}
        for m,v,faces,lods,tag in data[key]:
            section=tag if tag in ("left","right") else ""
            packets.setdefault(section,[]).append((SimpleNamespace(name=tag,vertices=np.array(v),faces=faces),
                                                    m,tuple(map(int,lods))))
        if key=="Schlosstor":
            packets[""].extend(gate_courses())
        budget[key]={}
        for part,pieces in packets.items():
            levels=(0,3) if row["kind"]=="terrain" else range(3 if part else 4)
            for level in levels:
                if key in ("SchlossBarn1","SchlossBarn3") and level<3:
                    # Frame сохраняет метрические острова, Piece и Wear на углах треугольников.
                    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"buergerhaeuser/konstruktor"))
                    from export import mesh, masonry
                    label=f"SM_{key}_LOD{level}"
                    with np.load(folder/f"{key}{level}.npz") as arrays:
                        surface=mesh(arrays,label)
                    masonry(surface)
                    obj=bpy.data.objects.new(label,surface)
                else:
                    obj=packet(key+("_"+part if part else ""),level,pieces)
                obj.parent=root
                group.objects.link(obj)
                if part:
                    pivot=np.array([1.922 if part=="right" else -1.922,1.02,0])
                    if key=="SchlossFieldGate":
                        from east_wear import HINGE
                        pivot=np.array([HINGE[0] if part=="right" else -HINGE[0],HINGE[1],0])
                    obj.location=pivot
                    for vert in obj.data.vertices:
                        vert.co=np.array(vert.co)-pivot
                    obj["kind"]="door"
                if level:
                    obj.hide_render=True
                    obj.display_type="WIRE"
                if "length_m" in row:
                    obj["length_m"]=float(row["length_m"])
                value=budget[key].setdefault(str(level),[0,set()])
                value[0]+=len(obj.data.loop_triangles)
                value[1].update(m.name for m in obj.data.materials)
        for anchor in row.get("anchors",[]):
            obj=bpy.data.objects.new(anchor,None)
            obj.parent=root
            group.objects.link(obj)
    bpy.context.view_layer.update()
    for obj in scene.objects:
        if obj.hide_render:
            obj.hide_set(True)
    totals={k:{i:[n,len(m)] for i,(n,m) in ls.items()} for k,ls in budget.items()}
    if append:
        previous=json.loads(Path(__file__).with_name("budget.json").read_text())
        assert set(totals)==set(data)
        totals=previous | totals
    (folder/"budget.json").write_text(json.dumps(totals,indent=2)+"\n")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Castle.blend"),compress=True)


if __name__=="__main__":
    create(Path(sys.argv[-1]).resolve(),"--append" in sys.argv)
