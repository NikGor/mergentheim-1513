"""Версия III → две наружные сцены для игры и отдельная обстановка для сравнения."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode = True
from geometry import collect, house, context
from source import IDS, MATS, unit

SWATCH = ('544338','776c60','d2c2a8','a06144','785945','393639','221c17','997456',
          '6e5641','687034','534d3f','966443','b1aa9c')
WOOD = (IDS['Oak_Old'],IDS['Board'],IDS['Oak_Fresh'])


def material(index):
    label = 'MAT_'+MATS[index]
    m = bpy.data.materials.get(label)
    if not m:
        m = bpy.data.materials.new(label)
        m.diffuse_color = [pow(v/255,2.2) for v in bytes.fromhex(SWATCH[index])] + [1]
    return m


def tangents(tri, normal, info, mat):
    """Развёртка ортонормальна в плоскости грани. На срезе центр оси бруса — ноль."""
    wood = np.isin(mat, WOOD)
    grain = info[:,3:6]
    u = np.cross([0,0,1.],normal)
    u[np.abs(normal[:,2])>.94] = (1,0,0)
    u[wood] = grain[wood]
    # Для всех граней одного торца одинаковый выбор оси, в том числе у косого среза.
    cut = wood & (info[:,9]>.5)
    u[cut] = np.eye(3)[np.argmin(np.abs(grain[cut]),axis=1)]
    v = np.cross(normal,u)
    bad = np.linalg.norm(v,axis=1)<.01
    v[bad] = np.cross(normal[bad], np.eye(3)[np.argmin(abs(normal[bad]),axis=1)])
    v = unit(v)
    u = np.cross(v,normal)
    local = tri.copy()
    local[cut] -= info[cut,None,6:9]
    uv = np.stack(((local*u[:,None]).sum(2),(local*v[:,None]).sum(2)),axis=2)
    piece = np.zeros((len(mat),2))
    tile = mat==IDS['Tile']
    tag = (wood | tile) & (info[:,2]>0)
    # Оттенки Tint в исходнике линейные, у части затенённых волокон меньше 0,1.
    # Мягкое сжатие крайних значений сохраняет различия даже у тёмной древесины.
    tint = info[:,1]
    mid = np.where(tile,.90,np.where(mat==IDS['Board'],1.49,.99))
    tone = .96 + .269*np.tanh((tint-mid)*np.where(tile,3.8,2.0))
    piece[tag,0] = tone[tag]
    piece[tag,1] = 2 + info[tag,2] + 2*cut[tag]
    return uv, np.repeat(piece,3,axis=0)


def weather(tri, info, mat):
    x,y,z = tri.transpose(2,0,1)
    stock = info[:,2,None]
    splash = np.clip((.78-z)*1.5,0,1)
    # Верхние стойки под крышей сухие, следы воды в клиньях у капели и порога.
    wet = np.exp(-((abs(x)-4.08)**2)/.27)+.56*np.exp(-(y+.53)**2/.34)
    age = .33+stock*.36 + splash*.18
    wood = np.isin(mat,WOOD)
    age[wood] += .11
    age[mat==IDS['Oak_Fresh']] = .07+.16*stock[mat==IDS['Oak_Fresh']]
    age[mat==IDS['Iron']] *= .43
    lime = (mat==IDS['Lime']) & (info[:,2]>0)
    age[lime] = .41+.24*stock[lime]
    age[mat==IDS['Tile']] *= .65
    handle = np.exp(-((x-1.47)**2+(z-1.05)**2)/.08)*(y<.24)
    moisture = (.12+wet*.55)*splash
    soil = mat==IDS['Earth']
    # За глубину отвечают высоты исходного полотна. Рельеф внизу колеи мокрее гребня.
    moisture[soil] = np.clip(.11-20*z[soil],0,1)
    splash[soil] *= .28
    age[soil] = .34
    soilage = splash*(.4+stock*.41)
    if lime.any():
        # Расстояние от центра каждой отдельной ячейки в плоскости стены.
        # Непрерывное пятно внизу острее, чем под защищённой верхней кромкой.
        _,islands = np.unique(info[lime,6:9],axis=0,return_inverse=True)
        local = np.abs(tri[lime]-info[lime,None,6:9])
        radius = np.zeros((islands.max()+1,3))
        np.maximum.at(radius,islands,local.max(1))
        scaled = local/np.maximum(radius[islands,None],.12)
        edge = np.clip((scaled.max(2)-.45)*1.8,0,1)
        drip = .53+.39*np.sin(8.7*x[lime]+2.2*y[lime]+stock[lime]*17.)
        lower = np.clip(info[lime,8,None]-z[lime]+.5,0,1)
        soilage[lime] = np.maximum(soilage[lime],(.218+.129*drip+.051*lower)*edge)
        moisture[lime] += edge*(.046+.19*lower)*drip
    return np.clip(np.stack((soilage,np.zeros_like(x),
                             moisture,age-handle*.34),axis=2),0,1)


def mesh(label, batch):
    tri = batch.points[batch.faces]
    cross = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    # После Collapse встречаются пары совпадающих треугольников и острые клинья
    # в пазах. Угол меньше 0,03° обнуляет касательную MikkTSpace на вершине.
    area2 = np.linalg.norm(cross,axis=1)
    sides = np.sort(np.linalg.norm(tri-np.roll(tri,1,axis=1),axis=2),axis=1)
    keep = (area2>1.e-8) & (area2>.00058*sides[:,1]*sides[:,2])
    _,first = np.unique(np.sort(batch.faces,axis=1),axis=0,return_index=True)
    keep &= np.isin(np.arange(len(keep)),first)
    batch = batch.select(keep)
    tri = tri[keep]
    normal = unit(cross[keep])
    mat = batch.info[:,0].astype(int)
    uv, piece = tangents(tri,normal,batch.info,mat)
    wear = weather(tri,batch.info,mat)
    data = bpy.data.meshes.new(label)
    data.from_pydata(batch.points.tolist(),[],batch.faces.tolist())
    # Восемь материалов на дом. Цвета деталей сохраняются в Piece и Wear.
    if label.startswith("Ochsengasse") and IDS['Sackcloth'] in mat:
        mat[mat==IDS['Oak_Fresh']] = IDS['Board']
    slots,indices = np.unique(mat,return_inverse=True)
    for i in slots:
        data.materials.append(material(i))
    data.polygons.foreach_set('material_index', indices.astype(np.int32))
    for name,values in [('Metres',uv),('Piece',piece)]:
        layer = data.uv_layers.new(name=name,do_init=False)
        layer.data.foreach_set('uv',values.astype(np.float32).ravel())
    data.uv_layers.active_index = 0
    data.uv_layers[0].active_render = True
    layer = data.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
    layer.data.foreach_set('color',wear.astype(np.float32).ravel())
    data.color_attributes.active_color_index = 0
    data.update()
    if data.validate(verbose=True):
        raise ValueError('Некорректная геометрия '+label)
    print(label,len(data.polygons),[MATS[i] for i in slots],flush=True)
    return data


def collision():
    data = bpy.data.meshes.new('Footprint')
    ring = [(x,y,z) for z in (-1.56,5.63) for x,y in
            [(-3.78,0),(3.78,0),(3.78,12.95),(-3.78,12.95)]]
    data.from_pydata(ring,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    return data


def scenes(folder, groups):
    sys.path.insert(0,str(HERE.parent/"konstruktor"))
    from export import mesh as distant_mesh
    for i in range(8):  # Палитра принятого LOD0 нужна до создания общих дальних мешей.
        material(i)
    shared = [distant_mesh(np.load(folder/f"Body{i}.npz"),f"Body_LOD{i}") for i in (1,2)]
    footprint = collision()
    anchors = []
    for key,x in [('cooper',1.35),('hero_home',1.92)]:
        a = bpy.data.objects.new('ANCHOR_place__'+key,None)
        a.location = (x,-.37,.070)
        a.empty_display_size = .08
        anchors.append(a)
    for index,(variant,scene_name) in enumerate([(15,'O13_Light'),(45,'O13_Detail')]):
        scene = bpy.context.scene if index==0 else bpy.data.scenes.new(scene_name)
        scene.name = scene_name
        asset = 'Ochsengasse'+str(variant)
        near = mesh(asset+'_LOD0',house(groups,index))
        for level,data in enumerate([near,*shared]):
            ob = bpy.data.objects.new('SM_'+asset+'_External_LOD'+str(level),data)
            scene.collection.objects.link(ob)
            ob.hide_viewport = ob.hide_render = level>0
        col = bpy.data.objects.new('COL_'+asset,footprint)
        col.display_type = 'WIRE'
        col.hide_render = True
        scene.collection.objects.link(col)
        for obj in anchors:
            scene.collection.objects.link(obj)
    bpy.context.window.scene = bpy.data.scenes['O13_Detail']
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Ochsengasse13.blend'),compress=True)


def setting(folder, groups):
    """Улица и вещи живут только во временной пробе. В сценах дома их нет."""
    for name,batch in context(groups):
        ob = bpy.data.objects.new(name,mesh(name,batch))
        bpy.context.scene.collection.objects.link(ob)
    sys.path.insert(0,str(HERE.parent))
    from verge import verge
    from random import Random
    rng = Random(1455)
    spots = []
    for side in (-1,1):
        for i in range(42):
            y = rng.uniform(-.48,13.43)
            if side<0 and 4.12<y<8.67:
                continue
            spots.append((side*rng.uniform(3.88,4.14),y,-.012,rng.uniform(.48,1.03)))
    for a,b,y in [(-4.2,-3.3,-.17),(.38,.72,-.16),(2.49,2.75,-.24),(3.62,4.4,-.17),
                  (-3.82,-2.36,13.24),(-.21,.48,13.18),(2.96,3.83,13.26),(-2.96,-2.61,-.195)]:
        for i in range(round(9*(b-a))+1):
            spots.append((rng.uniform(a,b),y+rng.uniform(-.16,.06),-.02,rng.uniform(.39,.84)))
    verge(spots,1455)
    bpy.ops.export_scene.gltf(filepath=str(folder/'Context.glb'), export_format='GLB',
                              export_materials='VIEWPORT',export_vertex_color='ACTIVE',
                              export_all_vertex_colors=False,export_tangents=True,
                              export_yup=True,export_animations=False)


def export(folder, blend):
    sys.path.insert(0,str(HERE.parents[2]/'tools'/'spielreife'))
    import asset
    for row in json.loads((HERE/'variants.json').read_text()):
        bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
        x,z = row['plot']
        sx,sz = row['street']
        config = {k:row[k] for k in ('asset','scene','kind','anchors','freeze')}
        config.update(x=x,z=z,sx=sx,sz=sz)
        sys.argv[-2:] = [str(folder/(row['asset']+'.glb')),json.dumps(config)]
        asset.main()


def main():
    folder = Path(sys.argv[sys.argv.index('--')+1])
    if Path(bpy.data.filepath).name!='Ochsengasse_13_v3.blend':
        raise ValueError('Нужен исходник Ochsengasse_13_v3.blend')
    cameras = {}
    for name in ('Street','Step','Joint','Yard'):
        cam = bpy.data.objects['CAM_'+name]
        assert cam.data.sensor_fit=='AUTO' and cam.data.shift_x==0
        cameras[name] = dict(width=cam['width'],height=cam['height'],
                             matrix=np.array(cam.matrix_world).tolist(),lens=cam.data.lens,
                             shift=cam.data.shift_y, sensor=cam.data.sensor_width)
    (folder/'cameras.json').write_text(json.dumps(cameras,indent=2))
    groups = collect()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    blend = HERE/'Ochsengasse13.blend'
    if '--set-only' not in sys.argv:
        blend = folder/'Ochsengasse13.blend'
        scenes(folder,groups)
        bpy.ops.wm.read_factory_settings(use_empty=True)
    setting(folder,groups)
    export(folder,blend)


if __name__=='__main__':
    main()
