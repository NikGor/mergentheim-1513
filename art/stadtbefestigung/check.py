"""Проверка сохранённой сцены. Меняет только загруженную в отдельный процесс копию."""
from collections import defaultdict
import json
import math
from pathlib import Path
import re
import struct
import sys

import bmesh
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE))
from build import site, curtain, corners, frame, NAMES
from masonry import tower
from arches import locus
from outlet import confirm
from joinery import PIVOT, PIN, JOINTS, STROKE, CATCH, pivot_line, road_z
from mesh import X, Y, Z

# Пары (треугольники, разные материалы). У стены треугольники на метр. D20, 27.12.2026.
LIMITS = {
    'building': [(45000,12), (12000,8), (1200,4)],
    'wall': [(375,6), (100,4), (12,2)],
}
OB = bpy.data.objects
SCENE = bpy.context.scene
VALID = set(re.findall(r'`(MAT_\w+)`',(HERE.parent/'materials/README.md').read_text()))


def require(test, message):
    if not test:
        raise ValueError(message)


def tree(o):
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                                [p.vertices[:] for p in o.data.polygons])


def mesh(o):
    m = o.data
    bm = bmesh.new()
    bm.from_mesh(m)
    decals={i for i,k in enumerate(m.materials) if k.name=='MAT_Sign'}
    def sound(e):
        return e.is_contiguous and e.is_manifold or (len(e.link_faces)==1 and e.link_faces[0].material_index in decals)
    require(bm.calc_volume(signed=True)>0 and all(sound(e) for e in bm.edges),
            o.name + ': незамкнутая или вывернутая оболочка')
    bm.free()
    require(all(t.area>1e-9 for t in m.loop_triangles), o.name+': вырожденная грань')
    if o.name.startswith('COL_'):
        return
    require(all(mat.name in VALID for mat in m.materials), o.name+': имя материала')
    color = m.color_attributes.active_color
    require(color and (color.name,color.data_type,color.domain)==('Wear','FLOAT_COLOR','CORNER'),
            o.name+': атрибут Wear')
    require(all(0 <= v <= 1 for c in color.data for v in c.color),o.name+': диапазон Wear')
    require(m.uv_layers.active_index==0 and m.uv_layers[1].name=='Piece', o.name+': нужны UV и Piece')
    for corner in m.uv_layers[1].data:
        u,v=corner.uv
        require((u==0 and v==0) or (.68999<=u<=1.23001 and (2<=v<3 or 4<=v<5)),o.name+': тон Piece')
    uv = m.uv_layers.active.data
    for t in m.loop_triangles:
        if t.material_index in decals:
            continue
        a,b,c = [uv[k].uv for k in t.loops]
        scale = abs((b-a).cross(c-a)) / (2*t.area)
        require(.989 < scale < 1.011, f'{o.name}, грань {t.polygon_index}: UV/м² = {scale:g}')


def budget(length, lod):
    batches = defaultdict(list)
    for o in bpy.data.collections['LOD'+str(lod)].objects:
        require(o.name.startswith('SM_') and o.name.endswith('_LOD'+str(lod)),o.name)
        batches[o.name.split('_')[1]].append(o)
    require(set(batches) == {*NAMES,'Tower03','Keeper','Hadertor'}, 'Комплект уровня')
    for key, meshes in batches.items():
        count = sum(len(o.data.loop_triangles) for o in meshes)
        mats = {m.name for o in meshes for m in o.data.materials}
        surfaces = sum(len(set(o.data.materials)) for o in meshes)
        wall = key in NAMES
        triangles, names = LIMITS['wall' if wall else 'building'][lod]
        density = count / (meshes[0]['length_m'] if wall else 1)
        print(f'{key} LOD{lod}: {count} тр., {len(mats)} мат., {surfaces} пов.'
              + (f' ({density:.2f} тр./м)' if wall else ''))
        require(density <= triangles and len(mats) <= names, f'Бюджет {key} LOD{lod}')


def swept(o, depth):
    """Проверяем весь объём, включая куски, целиком оказавшиеся внутри него."""
    x = 1.549
    p = [(u,y,z) for z in (.063, 2.85) for u,y in [(-x,-1.21),(x,-1.21),(x,depth+1.12),(-x,depth+1.12)]]
    prism = BVHTree.FromPolygons(p,[(0,1,2,3),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)])
    obstructed = prism.overlap(tree(o)) or any(abs(v.x)<x and -1.21<v.y<depth+1.12 and .063<v.z<2.85
                                               for v in (o.matrix_world @ p.co for p in o.data.vertices))
    require(not obstructed, o.name+': перекрыт габарит воза 3,098 × 2,8 м')


def ray(bvh, pos, direction):
    point, _, _, distance = bvh.ray_cast(V(pos),direction,60)
    require(point is not None, f'Луч из {tuple(pos)} не встретил грань')
    return distance


def check_mortar(shape,depth,patch,sill):
    """Лучи через обе кромки закладки и суставы венцов, только в толще фасада."""
    for x in (patch-.215,patch+.215):
        for i in range(89):
            pos=(x,-.21,sill-.01+i*.01) if patch<0 else (-x,depth+.21,sill-.01+i*.01)
            require(ray(shape,pos,Y if patch<0 else -Y)<.51, 'Сквозной шов закладки')
    for i in range(1,33):
        t=2*(i+.135*math.sin(i*2.7))/33-1
        for radius in (1.575,1.675,1.785,1.80):
            x,z=locus(radius,2.85,t)
            for y,direction in ((-.21,Y),(depth+.21,-Y)):
                require(ray(shape,(x,y,z),direction)<.51,'Сквозной шов венца')
    print('Закладка 178 лучей, оба венца 256 лучей, просветов 0')


def check_site(info):
    anchor = OB.get('ANCHOR_place__gate_north')
    require(anchor and anchor.type=='EMPTY' and (anchor.location-V((2.95,-3.03,.012))).length<.05,
            'Якорь привратника')
    w,d,h,rise = info['gate']
    expected = sum((b-a).length for path,_,_ in info['paths'] for a,b in zip(path,path[1:]))
    require(abs(expected-50)<.0001, 'Изменился участок стены')
    step = tree(OB['SM_Keeper_Body_LOD0'])
    require(.01 < ray(step, (2.95,-2.86,1),-Z)<.93, 'Порог каморки')
    for x,z in [(2.95,1.3),(4.38,1.47)]:
        require(.88<ray(step,(x,-3.56,z),Y)<3.54, 'Нет откоса в проёме каморки')
    for lod in range(3):
        budget(expected,lod)
        suffix = '_Body_LOD'+str(lod)
        gate,tw = [OB['SM_'+k+suffix] for k in ('Hadertor','Tower03')]
        walls = [OB['SM_'+k+suffix] for k in NAMES]
        require(abs(sum(wall['length_m'] for wall in walls)-expected)<.001,'Длина ленты')
        for o,peak in [(gate,h+rise), (tw, sum(info['tower'][2:]))]:
            require(abs(max(v.co.z for v in o.data.vertices)-peak)<.08, o.name+': высота шатра')
            require(min(v.co.z for v in o.data.vertices) <= -1.50, o.name+': глубина цоколя')
        require((tw.location-info['other'] @ V((0,-info['tower'][1]/2,0))).length<.002, 'Порог turm-3')
        for wall,(path,_,_) in zip(walls,info['paths']):
            shell = tree(wall)
            for j,(a,b) in enumerate(zip(path,path[1:])):
                for q in (.002, .33, .77, .998):
                    p = a.lerp(b,q)
                    g = info['ground'](*p)
                    if 'CurtainTower' in wall.name:
                        if (p-a).length<1.60:
                            require(abs(ray(shell,(*p,g+10),-Z)-5.28)<.015,'Разрыв западного хода')
                        else:
                            require(ray(shell,(*p,g+10),-Z)<2.46, 'Разрыв перекрытия под верхним постом')
                    elif 'CurtainWest' in wall.name and j==1:
                        require(ray(shell,(*p,g+10),-Z)<5.42, 'Разрыв открытого настила')
                        if .01<q<.99:
                            u=(b-a).normalized()
                            edge=p+V((-u.y,u.x))*.56
                            require(ray(shell,(*edge,g+10),-Z)<3.76, 'Разрыв парапета')
                    else:
                        require(ray(shell,(*p,g+10),-Z)<2.45, 'Разрыв крыши')
                    require(ray(shell,(*p,g-2),Z)<.5, 'Разрыв основания')
    for o in (OB['COL_Hadertor'],OB['SM_Hadertor_Body_LOD0']):
        gate = tree(o)
        for y in (.369,d-.369):
            for direction in (X,-X):
                require(abs(ray(gate,(0,y,1.32),direction)-1.55)<.001,'Просвет ворот')
            top=locus(1.55,2.85,0,0)[1]
            require(abs(ray(gate,(0,y,2.1),Z)+2.1-top)<.002,'Верх арки')
    gate=tree(OB['SM_Hadertor_Body_LOD0'])
    check_mortar(gate,d,-2.26,1.52)
    # Вторая закладка под постом обращена к реке. Устье слева
    # от неё по локальной X открыто, даже в самом узком сечении.
    for x in (1.135,1.32,1.505):
        for i in range(89):
            require(ray(gate,(x,d+.21,9.56+i*.01),-Y)<.51,'Шов у полевой закладки')
    for x in (-1.31,-1.22,-1.13):
        for z in (9.67,10.01,10.35):
            require(gate.ray_cast(V((x,d+.21,z)),-Y,.98)[0] is None,'Перекрыта щель у моста')
    print('Полевая закладка 267 лучей, свободное устье 9 лучей')
    confirm()
    print(f'Стена {expected:.3f} м, устья 3,100 × 4,400 м')


def routes(info):
    """Проверить зазор над крышкой и над головой на настоящей сетке, включая кромку вымена."""
    sys.path.insert(0,str(HERE/'construction'))
    import fit
    import setting
    from arches import DECK_GATE
    samples=fit.water(fit.compare())
    gate=tree(OB['SM_Hadertor_Body_LOD0'])
    gaps=[]
    for x,y,z in samples[3:-3]:
        start=z+.36-setting.GRADE
        q=ray(gate,(x,y,start),Z)
        require(.012<q<.25,'Потерян свод над лотком или нет зазора')
        gaps.append(q)
    print(f'Низ разгрузочной арки, {len(gaps)} лучей, зазор от {1000*min(gaps):.1f} мм')
    tower=tree(OB['SM_Tower03_Body_LOD0'])
    clear=[]
    def probe(shape,p,z,open_sky=False):
        foot=ray(shape,(*p,z+.063),-Z)
        require(abs(foot-.063)<.018,f'Нарушена опора {p}, h={z}, вниз {foot}')
        head=shape.ray_cast(V((*p,z+.063)),Z,60)[3]
        require(open_sky or head is not None, "Нет перекрытия над внутренним ходом")
        head=60. if head is None else head+.063
        require(head>=1.85,f'Мало высоты {p}, {head}')
        clear.append(head)
    mat=info['other']
    for k in range(23):
        for x in (-.31,0,.31):
            q=mat@V((x,1.98-.055*k,info['twin'][2][1]))
            probe(tower,q.xy,q.z)
    # От низа марша через городскую дверь к проходу над стеной.
    t=info['twin'][2][1]
    for offset in (-.31,0.,.31):
        for i in range(24):
            q=mat@V((-5.38+5.91*(i+.5)/24,-2.60+offset,t*(i+1)/24))
            probe(tower,q.xy,q.z,True)
        for k in range(22):
            q=mat@V((1.11+offset,-2.54+k*.105,t))
            probe(tower,q.xy,q.z,k<6)
    for side,sign in ((3,-1),(1,1)):
        cx,z=info['walks'][side]
        y=3.5+cx*sign
        for offset in (-.31,0,.31):
            for i in range(15):
                probe(gate,(sign*(3.18-.045*i),y+offset),z)
        for k in range(11):
            for x in (2.264,2.574,2.884):
                probe(gate,(sign*x,2.98+(5.28-2.98)*(k+.5)/11),z+(DECK_GATE-z)*(k+1)/11)
    for k in range(53):
        for y in (5.45,5.75,6.065):
            probe(gate,(-2.6+k*.1,y),DECK_GATE)
    print(f'Перекрытия, двери и 46 ступеней, {len(clear)} точек, свободно от {min(clear):.3f} м')


def mechanism(depth,lod,asset='Hadertor'):
    def part(key):
        return OB[f'SM_{asset}_{key}_LOD{lod}']
    body = tree(part('Body'))
    leaves = [part('Left'), part('Right')]
    SCENE.frame_set(1)
    for o in list(bpy.data.collections['LOD'+str(lod)].objects) + (list(bpy.data.collections['Collision'].objects) if not lod else []):
        swept(o,depth)
    for sign, o in zip((-1,1),leaves):
        require((o.location-V((sign*PIVOT,pivot_line(depth),PIN))).length<.0005, o.name+': смещена ось петли')
        require(abs(o.rotation_euler.z-sign*math.pi/2)<.001, o.name+': не открылась')
        if not lod:
            blade = tree(o)
            for z in JOINTS:
                at = (sign*PIVOT,pivot_line(depth),z)
                for u in (X,-X,Y,-Y):
                    require(.028 < ray(body,at,u)<.0335 and .034<ray(blade,at,u)<.039,
                            'Палец не сидит в сквозной проушине')
    # Обе половины каждого хода, включая полное запирание и последующий возврат.
    for f in range(1,151):
        SCENE.frame_set(f)
        a,b = [tree(o) for o in leaves]
        require(not (a.overlap(body) or b.overlap(body) or a.overlap(b)), f'LOD{lod}, кадр {f}: створки задевают кладку или друг друга')
        if lod < 2:
            bolt = part('Bolt')
            lock = tree(bolt)
            require(not (a.overlap(lock) or b.overlap(lock)), f'Кадр {f}: засов цепляется за обвязку')
            shift = bolt.location.x-PIVOT
            if abs(leaves[0].rotation_euler.z)>.0001 or abs(leaves[1].rotation_euler.z)>.0001:
                require(abs(shift+STROKE)<.001, f'Кадр {f}: движение с неубранным засовом')
            if f in (52,69,95):
                outer = max((bolt.matrix_world @ v.co).x for v in bolt.data.vertices)
                require(outer>.24 if f==69 else outer<-.12, 'Заход засова в ответные скобы')
        if f == 69:
            require(all(abs(o.rotation_euler.z)<.001 for o in leaves), 'Ворота не закрылись')
            for sign,t in ((-1,a),(1,b)):
                require(ray(t,(sign*.37,3,1.65),Y)<5, 'Воз не встретил запертую створку')
    SCENE.frame_set(1)
    print(f'LOD{lod}: 150 кадров, закрытие, запор, открытие, свободный проход')


def exchange(out):
    """Триангулируем только копию каждого меша. Временный GLB по одному на LOD."""
    out.mkdir(parents=True, exist_ok=True)
    for lod in range(3):
        path = (out/f'hadertor_lod{lod}.glb').resolve()
        require(not path.exists(),f'Уже есть {path.name}. Укажите свободную папку')
        bpy.ops.object.select_all(action='DESELECT')
        objects = list(bpy.data.collections['LOD'+str(lod)].objects)
        objects += list(bpy.data.collections['Anchors'].objects)
        if lod==0:
            objects.extend(bpy.data.collections['Collision'].objects)
        originals = {}
        for o in objects:
            o.select_set(True)
            if o.type=='MESH':
                originals[o] = o.data
                o.data = o.data.copy()
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
                bm.to_mesh(o.data)
                bm.free()
                o.data.update()
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True,
             export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_materials='VIEWPORT',
             export_tangents=True, export_yup=True, export_animation_mode='SCENE', export_extras=True)
        for ob,m in originals.items():
            copy = ob.data
            ob.data = m
            bpy.data.meshes.remove(copy)
        data = path.read_bytes()
        n = struct.unpack_from('<I',data,12)[0]
        doc = json.loads(data[20:20+n])
        names = {node['name'] for node in doc['nodes']}
        require({o.name for o in objects}<=names and doc.get('animations'), 'Неполный GLB или нет анимации')
        primitives = 0
        for mesh in doc['meshes']:
            for p in mesh['primitives']:
                if mesh['name'].startswith('COL_'):
                    continue
                attrs = p['attributes']
                require({'TANGENT','TEXCOORD_0','TEXCOORD_1','COLOR_0','NORMAL'}<=attrs.keys(),mesh['name']+': атрибуты GLB')
                require(doc['accessors'][attrs['COLOR_0']]['type']=='VEC4', 'Потерян канал возраста')
                primitives += 1
        print(f'GLB LOD{lod}: {len(names)} узлов, {primitives} примитивов с касательными, UV и RGBA')


def variations():
    # Только в памяти. Сменить угол, уклон, длину, пятно и seed без добавления зданий в образец.
    for seed, turn, span in ((0,90,8),(42,-38,5.25),(9999,14,34)):
        angle = math.radians(turn)
        line = [(0,0),(span,0),(span+5*math.cos(angle),5*math.sin(angle))]
        _, cuts = corners(line)
        require(abs(cuts[1].y-1)<.00001 and abs(cuts[1].dot(V((-math.sin(angle),math.cos(angle))))-1)<.00001,'Угол')
        for lod in range(3):
            o = curtain(f'Probe{seed}_{lod}',line,lambda x,y: .04*x-.024*y,seed=seed,lod=lod)
            require(abs(o['length_m']-span-5)<.001,'Потеря длины на углу')
    tower('ProbeTower',frame((0,0,0)),{}, 5.2, 7.1, 10.8, 3.9, seed=42)
    print('Варианты в памяти: 3 излома × 3 уровня, уклон и башня 5,2 × 7,1 м')


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for c in bpy.data.collections:
        c.hide_viewport=False
    SCENE.frame_set(1)
    info = site()
    if '--fault' in args:
        fault = args[args.index('--fault')+1]
        if fault == 'hinge':
            OB['SM_Hadertor_Left_LOD0'].location.y += .14
        elif fault == 'passage':
            for v in OB['COL_Hadertor'].data.vertices:
                if v.co.x>0:
                    v.co.x -= .32
        else:
            raise ValueError(fault)
        bpy.context.view_layer.update()
    for o in list(SCENE.objects):
        if o.type == 'MESH':
            mesh(o)
    check_site(info)
    routes(info)
    for lod in range(3):
        mechanism(info['gate'][1],lod)
    if '--glb' in args:
        exchange(Path(args[args.index('--glb')+1]))
    variations()
    print('PASS steinbau')

if __name__ == '__main__':
    main()
