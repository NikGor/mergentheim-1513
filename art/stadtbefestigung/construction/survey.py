"""Два крайних отрезка плана и переход между башнями. Тест в памяти, карту не меняет."""
import sys
import math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build import site,NAMES
from build import CITY, read_plan, Land, corners, curtain, SEED
from land import abstand
from curtain import DECK, HALF

# Фигура для проверки в игровом масштабе. Низ объёма выше досок всего на высоту подошвы.
BODY, HEIGHT, SHOE = .62, 1.85, .025


def terrain():
    plan = read_plan()
    land = Land(CITY / 'gelaende.npz', plan)
    by = {q['id']:q for q in plan['L60']}
    xy, closed = by['stadtmauer']['subs'][0]
    assert not closed
    line = np.asarray(xy, float)
    diff = np.diff(line,axis=0)
    lengths = np.linalg.norm(diff,axis=1)
    unit = diff/lengths[:,None]
    arcs = np.degrees(np.arccos(np.clip(np.sum(unit[:-1]*unit[1:],axis=1), -1, 1)))
    grades = np.diff(land.boden(line))/lengths
    slope = int(np.argmax(abs(grades)))
    elbow = 1+int(np.argmax(arcs))
    print(f'Линия L60, {len(lengths)} звеньев, {lengths.sum():.3f} м, разомкнута')
    print(f'Макс. средний уклон {slope} → {slope+1}, {xy[slope:slope+2]}, {lengths[slope]:.2f} м, '
          f'{100*grades[slope]:+.3f}%, Δz={grades[slope]*lengths[slope]:+.3f} м')
    print(f'Поворот в узле {elbow}, {xy[elbow]}, {arcs[elbow-1]:.3f}°')
    samples = np.vstack([np.linspace(a, b, math.ceil(size/.25)+1)[:-1]
                         for a,b,size in zip(line,line[1:],lengths)]+[line[-1:]])
    z = land.boden(samples)
    local_grade = np.diff(z)/np.linalg.norm(np.diff(samples,axis=0),axis=1)
    j = int(np.argmax(abs(local_grade)))
    print('Пиковый локальный уклон за ≤25 см',samples[j].round(2),f'{100*local_grade[j]:.2f}%')
    for wet in land.wasser:
        if not wet[0].startswith('wachbach'):
            continue
        r,_ = abstand(samples,wet[1])
        j = int(np.argmin(r))
        print(wet[0],'ближе всего оси',samples[j].round(2),
          f'{r[j]:.3f} м, до воды по плану с учётом полустены {r[j]-wet[3]-.8:.3f} м')
    cuts = z-land.hoehe(samples)
    print(f'Выемки под осью, максимум {max(cuts):.3f} м у {samples[cuts.argmax()].round(2)}, '
          f'глубже юбки в {sum(cuts>1.65)} из {len(z)} точек')
    # Вдоль северного образца. В плане +y на юг. От оси к городу направо при ходе на восток.
    section = (line[12]+line[13])/2
    normal = np.array([unit[12,1],-unit[12,0]])
    distances = np.linspace(-27,25,521)
    P = (line[12]+line[13])/2 + distances[:,None]*normal
    h = land.hoehe(P)-land.boden([section])[0]
    ditch = distances[land.art(P)=='Graben']
    if len(ditch):
        print(f'Север у {section}, ров от оси {min(ditch):.1f}..{max(ditch):.1f} м, дно {min(h):.3f} м')
    # Ось направлена так, чтобы город оставался справа. Одного поворота недостаточно
    # для оценки рельефа, поэтому захватываем ещё соседнее звено с обеих сторон.
    for title, i, j in [('slope',slope-1,slope+2),('elbow',elbow-1,elbow+1)]:
        path = [V((x,-y)) for x,y in reversed(xy[max(i,0):j+1])]
        def ground(x,y):
            return float(land.boden([(x,-y)])[0])
        before = set(bpy.data.objects)
        curtain('Survey_'+title,path,ground,seed=SEED,lod=0)
        obs = set(bpy.data.objects)-before
        walk(title,obs, (path,None,None), ground)
        for o in obs:
            bpy.data.objects.remove(o,do_unlink=True)
    return dict(xy=xy,slope=slope,elbow=elbow,profile=list(zip(distances[::2],h[::2])))


def surface(obs):
    pts, faces, mats = [], [], []
    for ob in obs:
        start = len(pts)
        pts.extend([ob.matrix_world@v.co for v in ob.data.vertices])
        for tri in ob.data.loop_triangles:
            faces.append([start+i for i in tri.vertices])
            mats.append(ob.data.materials[tri.material_index].name)
    return BVHTree.FromPolygons(pts,faces,all_triangles=True), mats


def walk(label, obs, path, ground):
    """Реальная поверхность + непрерывная оболочка прямоугольного коридора между сечениями."""
    mesh, materials = surface(obs)
    axis, joints = corners(*path)
    sections, probes, total = [], [], 0
    dz, voids, wrong, high, steep = [], [], [], [], []
    up = V((0,0,1))
    for j,(a,b) in enumerate(zip(axis,axis[1:])):
        span = (b-a).length
        count = max(1, round(span/2.45))
        stations = [a.lerp(b,k/count) for k in range(count+1)]
        levels = [ground(*s)+DECK for s in stations]
        steep += [abs(u-v)*count/span for u,v in zip(levels,levels[1:])]
        for k in range(count):
            for m in range(math.ceil(span/count/.10)):
                t = m / math.ceil(span/count/.10)
                u = (k+t)/count
                pos = a.lerp(b,u)
                n = joints[j].lerp(joints[j+1],u)
                z = levels[k]+(levels[k+1]-levels[k])*t
                # В самом торце лучу мешают вертикальные грани, сдвинуться на 2 мм.
                if m==0:
                    pos += (b-a).normalized()*.002
                for off in (-.46-BODY/2,-.46,-.46+BODY/2):
                    q = V((*(pos+off*n),z+.11))
                    p,_,idx,_ = mesh.ray_cast(q,-up,.26)
                    if p is None:
                        voids.append((total+u*span,off))
                    else:
                        if materials[idx]!='MAT_Board':
                            wrong.append((total+u*span,off,materials[idx]))
                        dz.append(abs(p.z-z))
                    _,_,_,head = mesh.ray_cast(q,up,6)
                    if head is not None:
                        high.append(head+.11)
                probes.append(u)
        for k,pos in enumerate(stations):
            if k==0 and j:
                continue
            n = joints[j].lerp(joints[j+1],k/count)
            sections.append([V((*(pos+(-.46+u)*n),levels[k]+z))
                             for u,z in [(-BODY/2,SHOE),(BODY/2,SHOE),(BODY/2,HEIGHT),(-BODY/2,HEIGHT)]])
        total += span
    skin = [(k+i,k+(i+1)%4,k+4+(i+1)%4,k+4+i) for k in range(0,(len(sections)-1)*4,4) for i in range(4)]
    sweep = BVHTree.FromPolygons([v for s in sections for v in s],skin)
    clashes = mesh.overlap(sweep)
    if not high:
        high.append(6.11)  # На открытом ходе все лучи свободны на полную длину.
    print(f'{label}, {total:.3f} м, поперечников {len(probes)}, максимальный уклон {100*max(steep):.3f}%, '
          f'высота ≥{min(high):.3f}, просветов {len(voids)}, вне досок {len(wrong)}, '
          f'отклонение от отметки {1000*max(dz):.2f} мм, пересечений {len(clashes)}')
    if voids or wrong or clashes or max(dz)>.005 or min(high)<HEIGHT:
        raise ValueError((label,voids[:3],wrong[:3],set(materials[k] for k,_ in clashes),min(high),max(dz)))
    return dict(length=total, high=min(high), holes=len(voids), collisions=len(clashes), probes=len(probes))


def cart(layout):
    """Фактические 2,80 м над короной по всей оси. К воротам подходит прямая."""
    from joinery import road_z
    gate=layout['gate']
    for group in bpy.data.collections:
        group.hide_viewport=False
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    y0,y1=-1.21,gate[1]+1.12
    for width,height in ((2.40,2.35),(3.098,2.80)):
        half=width/2
        corners=[(x,y,road_z(0,y)+z+.002) for z in (0,height)
                 for x,y in ((-half,y0),(half,y0),(half,y1),(-half,y1))]
        prism=BVHTree.FromPolygons(corners,[(0,1,2,3),(4,5,6,7)]+
            [(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)])
        for label in ('LOD0','LOD1','LOD2','Collision'):
            for ob in bpy.data.collections[label].objects:
                if ob.type!='MESH':
                    continue
                vertices=[ob.matrix_world@v.co for v in ob.data.vertices]
                other=BVHTree.FromPolygons(vertices,[f.vertices[:] for f in ob.data.polygons])
                inside=any(abs(x)<half and y0<y<y1 and .002<z-road_z(0,y)<height+.002 for x,y,z in vertices)
                if inside or prism.overlap(other):
                    raise ValueError(f'Габарит {width} × {height}, {ob.name}')
        print(f'Прямой проход {width:.3f} × {height:.2f} м на трёх LOD и COL с уклоном короны')


def interfaces(layout):
    """Места передачи участков сборке. Измеряем низ тела, не концы декоративных накладок."""
    misses=[]
    for part,path in zip(NAMES,layout['paths']):
        assets=[(f'SM_{part}_Body_LOD{i}',-1.65) for i in range(3)]+[(f'COL_{part}',-1.60)]
        clouds={}
        for name,_ in assets:
            ob=bpy.data.objects[name]
            clouds[name]=np.asarray([ob.matrix_world @ v.co for v in ob.data.vertices])
        axis, cuts = corners(*path)
        for center, cut in zip(axis, cuts):
            level = layout['ground'](*center)
            point = layout['base'] @ V((*center, level))
            direction = layout['base'].to_3x3() @ cut.normalized().to_3d()
            print(f'Ось [{point.x:.5f}, {-point.y:.5f}], h {point.z:+.5f}, '
                  f'срез [{direction.x:.5f}, {-direction.y:.5f}]')
            for side in (-HALF, HALF):
                xy = center + side * cut
                for name, bottom in assets:
                    target = np.array([*xy, level + bottom])
                    error = np.linalg.norm(clouds[name] - target, axis=1).min()
                    misses.append(error)
                    if error > .005:
                        raise ValueError(f'Торец {name} у {point}, отклонение {error:.4f} м')
    print(f'{len(misses)} точек, ошибка до {max(misses)*1000:.3f} мм. '
          'Коллизия снизу короче юбки кладки на 50 мм.')


def survey(layout):
    cart(layout)
    interfaces(layout)
    for name,path in zip(NAMES,layout['paths']):
        body=bpy.data.objects[f'SM_{name}_Body_LOD0']
        walk(name,[body],path,layout['ground'])
    return terrain()


if __name__ == '__main__':
    survey(site())
