"""Июльские откосы, гипотеза C. Из корня: python -B art/gruen/graben.py <рабочая папка>."""
from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GATES = {"OberesBank": "oberes_tor_steg", "BurggassenBank": "burggassentor_steg"}


def axis_for(asset, bridges, lines):
    import shapely as sh
    from shapely.ops import substring
    bridge = bridges[GATES[asset]]
    a, b = np.array([bridge["origin"][:2], bridge["end"][:2]])
    direction = (b-a)/np.linalg.norm(b-a)
    line = lines["stadtgraben"]
    if asset == "BurggassenBank":
        # На стыке двух выемок линии плана перекрываются на несколько метров.
        east = lines["graben-schloss"].reverse()
        join = sh.shortest_line(substring(line, line.length-60, line.length), substring(east, 0, 60))
        line = sh.LineString([*substring(line, 0, line.project(sh.Point(join.coords[0]))).coords,
                              *substring(east, east.project(sh.Point(join.coords[-1])), east.length).coords])
    station = line.project(line.intersection(sh.LineString([a, b])))
    reach = substring(line, station-40, station+40)
    assert abs(reach.length-80) < .001
    return reach, a, direction


def grow(asset, triangles, verges, walls, reach, origin, direction, rng):
    import shapely as sh
    from geometry import weights
    # Кромки и дно берём с принимающих треугольников, без новой коллизии.
    # Пятна ила повторяют переломы уклона, на 14 мм выше земли.
    pools = []
    for t in np.arange(2, 78, .65):
        q = np.array(reach.interpolate(t).coords[0])
        radius = .72+.43*np.sin(.44*t)+.18*np.cos(1.71*t)+rng.uniform(-.24,.24)
        if radius > .24:
            shift = rng.uniform(-.35,.35,2)+.55*np.sin(.23*t)
            pools.append(sh.Point(q+shift).buffer(radius, quad_segs=3))
    silt = sh.union_all(pools).simplify(.11)
    # Узкая переходная зона. На границе влажность и грязь сходят к нулю.
    inner = silt.buffer(-.45, quad_segs=2).simplify(.09).intersection(silt)
    mud, candidates = [], []
    rim = silt-inner
    for tri in triangles:
        poly = sh.Polygon(tri[:, :2])
        wet = sh.GeometryCollection([poly.intersection(inner),poly.intersection(rim)])
        for piece in sh.get_parts(sh.constrained_delaunay_triangles(wet)):
            if piece.area < .0005:
                continue
            xy = np.array(sh.orient_polygons(piece, exterior_cw=True).exterior.coords[:3])
            heights = [weights(tri[:, [0,2,1]], q) @ tri[:,2] for q in xy]
            mud.append(np.column_stack((xy, np.array(heights)+.014)))
        n = np.cross(tri[1]-tri[0], tri[2]-tri[0])
        area = np.linalg.norm(n)*.5
        if area < .001:
            continue
        n *= np.sign(n[2])/(2*area)
        for q in rng.dirichlet([1,1,1], rng.poisson(area*12)) @ tri:
            point = sh.Point(q[:2])
            station = reach.project(point)
            if not 1e-6 < station < reach.length-1e-6:
                continue
            distance = reach.distance(point)
            offset = abs((q[:2]-origin) @ [-direction[1], direction[0]])
            if offset < 2.85:
                continue
            # Редкие низкие пучки на дне и у вытоптанного края.
            patch = .5+.24*np.sin(1.38*q[0]-.94*q[1])+.26*np.cos(1.58*q[1]+.72*q[2])
            bank = n[2] < .93 or distance > 3.32
            if rng.random() > (.58+.42*patch if bank else .025+.17*patch):
                continue
            if min(station,80-station) < rng.uniform(0,8):
                continue
            candidates.append((q, n, patch, bank, offset, station))
    # Держим плотнее ближние к мосту склоны. Низкое дно остаётся открытым.
    candidates.sort(key=lambda t: rng.random() + (.19 if t[3] and t[4] < 16 else 0), reverse=True)
    candidates = candidates[:4110]
    # Поле с внешней стороны и земля у подошвы стены. Дорогу и мост не засеваем.
    edges = []
    for tri in verges:
        n = np.cross(tri[1]-tri[0], tri[2]-tri[0])
        area = np.linalg.norm(n)*.5
        if area < .001:
            continue
        n *= np.sign(n[2])/(2*area)
        for q in rng.dirichlet([1,1,1], rng.poisson(area*8)) @ tri:
            point = sh.Point(q[:2])
            station = reach.project(point)
            margin = min(station,80-station)
            if margin < rng.uniform(.01,7.5):
                continue
            distance = reach.distance(point)
            offset = abs((q[:2]-origin) @ [-direction[1], direction[0]])
            if offset < 2.85 or distance > 14:
                continue
            outside = (q[:2]-reach.interpolate(station).coords[0]) @ direction > 0
            patch = .5+.26*np.sin(.93*q[0]+1.27*q[1])+.24*np.cos(2.28*q[1]-.42*q[0])
            if outside:
                if distance > 6+1.9+1.14*patch or rng.random() > (9-distance)*.29+.17*patch:
                    continue
            else:
                border = walls.distance(point)
                if border < .96 or rng.random() > .33+.44*patch+.22*(border<2.1):
                    continue
                foot = sh.LineString([reach.interpolate(station).coords[0],q[:2]])
                if foot.intersects(walls):
                    continue
            edges.append((q,n,patch,True,offset,station))
    edges.sort(key=lambda t: rng.random() + (.26 if t[4]<14 else 0),reverse=True)
    candidates.extend(edges[:1780])
    cards, cells, roots = [], [], []
    for i, (q, n, patch, bank, offset, station) in enumerate(candidates):
        angle = np.arctan2(n[1], n[0]) + rng.uniform(-.88, .88)
        if not bank:
            angle = rng.uniform(-np.pi, np.pi)
        h = rng.uniform(.57, 1.11)*(.71+.55*patch)*np.clip((offset-2.65)/1.28, .18, 1)
        if not bank:
            h *= .70
        if i >= 4110:
            h *= rng.uniform(.53,.91)
        h *= np.clip(.46+min(station,80-station)*.074,.46,1.)

        def tuft(cell, phi, height, radius, lean):
            out = np.array([np.cos(phi), np.sin(phi), 0])
            r = np.array([-out[1], out[0], 0])*radius
            foot = q - .064*n - [0,0,min(.16, .21*height)]
            tip = q + n*height*.16 + out*height*lean + [0,0,height]
            tip += r*rng.uniform(-.43,.43)
            cards.append([foot-r, foot+r, tip+r, tip-r])
            cells.append(cell)

        roots.append([*q, offset, station])
        cell = rng.choice([12]*4+[13]*3+[7]) if bank else 7
        tuft(cell, angle, h, h*rng.uniform(.57,1.01), rng.uniform(-.13,.45))
        # Как у замка, две перекрёстные карты крупной травы у сырого подножия.
        if q[2] < 1.1 and patch > .60 and offset > 3.6 and rng.random() < (.15 if bank else .28):
            nettle = rng.random() < .69
            for sign in (-1, 1):
                tuft(15 if nettle else 8, angle+sign*.79, h*(1.46 if nettle else .94),
                     h*(.42 if nettle else .36), .29 if nettle else .67)
    cells = np.array(cells)
    roots = np.array(roots)
    count = len(cards)*2+len(mud)
    print(asset, 'треугольники', count, 'корни', len(roots), 'крапива, лопух',
          sum(cells == 15)//2, sum(cells == 8)//2, 'ил', len(mud),
          'от оси моста', roots[:,3].min(), 'по рву', roots[:,4].min(), roots[:,4].max())
    assert roots[:,4].min() < 1 and roots[:,4].max() > 79
    mud = np.array(mud)
    fade = sh.distance(sh.points(mud[:,:,:2]), silt.boundary)
    return np.array(cards), cells, mud, roots, np.clip(fade/.49,0,1)


def build(work):
    import shapely as sh
    from export_to_game import export, run
    from geometry import Model
    from plan import read_plan
    work.mkdir(parents=True, exist_ok=True)
    lines = {e["id"]: sh.LineString(e["subs"][0][0]) for e in read_plan()["L20"]}
    bridges = {b["id"]: b for b in json.loads((HERE.parent/"bruecken/city.json").read_text())}
    base = Model(ROOT/"game/assets/stadt.glb")
    mesh = "SM_Boden_Stadt"
    index, = [i for i,p in enumerate(base.batches(mesh))
              if base.data["materials"][p["material"]]["name"] == "M_Graben"]
    v, _, f = list(base.triangles(mesh))[index]
    all_tris = v[f][:,:,[0,2,1]].astype(float)
    v, _, f = list(base.triangles(mesh))[0]
    ground = v[f][:,:,[0,2,1]].astype(float)
    walls = sh.union_all([sh.LineString(e["subs"][0][0]) for e in read_plan()["L60"]
                          if e["id"] in {"stadtmauer","schlossmauer-ost-sued"}])
    rows = []
    total = 0
    for i, asset in enumerate(GATES):
        reach, a, d = axis_for(asset, bridges, lines)
        center = np.array(reach.interpolate(40).coords[0])
        local = all_tris[np.linalg.norm(all_tris.mean(1)[:,:2]-center,axis=1)<55]
        verges = ground[np.linalg.norm(ground.mean(1)[:,:2]-center,axis=1)<54]
        cards, cells, mud, roots, fade = grow(asset,local,verges,walls,reach,a,d,np.random.default_rng(746+i))
        assert len(cards)*2+len(mud) <= 14000
        total += len(cards)*2+len(mud)
        origin = np.r_[center, 1.]
        np.savez(work/(asset+".npz"), cards=cards-origin, cells=cells, mud=mud-origin, roots=roots, fade=fade)
        rows.append(dict(id=GATES[asset]+"_bank", source="art/gruen/Graben.blend",
                         asset=asset, scene=asset, kind="prop", collision=False, status="accepted",
                         points=[origin.tolist()], distance=115))
    assert total <= 28000
    blend = work/"Graben.blend"
    run(["blender","-t","3","-b","--factory-startup","--python-exit-code","1","-P",
         Path(__file__).resolve(),"--",work])
    for row in rows:
        path = work/(row["id"]+".glb")
        export(blend,path,dict(asset=row["asset"],scene=row["scene"],kind="prop",anchors=[],freeze=True,
                               collision=False,city=True))
        model = Model(path)
        name = "SM_"+row["asset"]+"_LOD0"
        assert set(model.nodes) == {name}
        for part in model.batches(name):
            if model.data["materials"][part["material"]]["name"] == "MAT_Foliage":
                uv = model.array(part["attributes"]["TEXCOORD_0"])
                cells = np.floor(4*uv).astype(int) @ [1,4]
                ix = model.array(part["indices"]).reshape(-1,3)
                assert np.all(np.ptp(cells[ix],axis=1)==0)
                assert set(cells) == {7,8,12,13,15}
    (work/"graben.json").write_text(json.dumps(rows, indent=2)+"\n")


def blender(work):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    leaves = bpy.data.materials.new("MAT_Foliage")
    earth = bpy.data.materials.new("MAT_Earth")
    leaves.diffuse_color, earth.diffuse_color = (.14,.32,.062,1), (.15,.079,.04,1)
    for i, asset in enumerate(GATES):
        scene = bpy.context.scene if i == 0 else bpy.data.scenes.new(asset)
        scene.name = asset
        data = np.load(work/(asset+".npz"))
        cells, mud = data["cells"], data["mud"].reshape(-1,3)
        n = len(cells)*4
        vertices = np.vstack((data["cards"].reshape(-1,3),mud))*[1,-1,1]
        # Оси плана x,z,h переходят в x,-z,h. Для травы лицевая сторона вниз по откосу.
        faces = np.arange(n).reshape(-1,4)[:,::-1].tolist()+np.arange(n,len(vertices)).reshape(-1,3).tolist()
        mesh = bpy.data.meshes.new("SM_"+asset+"_LOD0")
        mesh.from_pydata(vertices.tolist(), [], faces)
        mesh.materials.append(leaves)
        mesh.materials.append(earth)
        mesh.polygons.foreach_set("material_index", (np.arange(len(faces))>=len(cells)).astype(np.int32))
        uv = mesh.uv_layers.new(name="UVMap")
        narrow = np.isin(cells,[7,12,13])
        l = np.where(narrow,16,1)
        coord = np.zeros((len(vertices),2))
        coord[:n,0] = (np.column_stack((l,64-l,64-l,l))/256+(cells%4)[:,None]*.25).ravel()
        coord[:n,1] = (np.array([1,1,63,63])/256+.75-(cells//4)[:,None]*.25).ravel()
        coord[n:] = mud[:,:2]
        ix = np.empty(len(vertices), np.int32)
        mesh.loops.foreach_get("vertex_index", ix)
        uv.data.foreach_set("uv", coord[ix].astype(np.float32).ravel())
        wear = mesh.color_attributes.new(name="Wear",type="FLOAT_COLOR",domain="CORNER")
        color = np.zeros((len(ix),4),np.float32)
        fade = data["fade"].ravel()
        color[n:,0] = .24*fade
        color[n:,2] = (.53+.18*np.sin(mud[:,0]*1.3+mud[:,1]))*fade
        color[n:,3] = .46*(1.-fade)
        # Для этой травы Piece.V = 4 + степень выгорания. Сырой низ сочнее.
        foot = data["cards"][:,:2].mean(1)
        patch = .14*np.sin(1.33*foot[:,0]+.76*foot[:,1])+.09*np.cos(2.91*foot[:,1])
        dry = np.clip(.14+.24*foot[:,2]+patch,.01,.96)
        tags = np.zeros_like(coord)
        tags[:n,0] = np.repeat(.93+patch,4)
        tags[:n,1] = np.repeat(4+dry,4)
        tags[n:] = [.69,2.]
        piece = mesh.uv_layers.new(name="Piece", do_init=False)
        piece.data.foreach_set("uv",tags[ix].astype(np.float32).ravel())
        mesh.uv_layers.active_index = 0
        wear.data.foreach_set("color",color.ravel())
        mesh.color_attributes.active_color_index = 0
        mesh.update()
        scene.collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    bpy.ops.wm.save_as_mainfile(filepath=str(work/"Graben.blend"), compress=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        blender(Path(sys.argv[-1]))
    else:
        sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/stadtaufbau")]
        build(Path(sys.argv[1]).resolve())
