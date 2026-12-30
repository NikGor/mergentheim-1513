"""Опора, перевязка, проход пальцев и сток учебной кладки. Отдельно от проверки игрового габарита."""
import sys
from pathlib import Path


import bpy
import bmesh

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import study_site, near
from skeleton import straight, sluice, towers, corner, FOOT, grille, campaign


def rows(parts):
    stones = [p for p in parts if hasattr(p,'course')]
    layers = sorted({p.course for p in stones})
    assert layers == list(range(18))
    # Все опорные поверхности здесь прямоугольны и соприкасаются без взаимных наложений.
    # Тонкая постель раствора не может самостоятельно перекрыть отверстие.
    min_bond, low, count = 99, 1, 0
    for level in layers:
        under = [p for p in parts if near(p.hi.z,.25*level) and p.kind!='temp']
        for face in (0,1):
            row = sorted([p for p in stones if p.course==level and p.skin==face],key=lambda p:p.mid.x)
            lower = [p for p in stones if p.course==level-1 and p.skin==face]
            for p in row:
                count += 1
                assert near(p.lo.z,.25*level+.012) and near(p.hi.z,.25*(level+1)), (level,'постель',p)
                coverage = 0
                for q in under:
                    dx,dy,_ = [max(0,min(a,b)-max(c,d)) for a,b,c,d in zip(p.hi,q.hi,p.lo,q.lo)]
                    coverage += dx*dy
                ratio = coverage/(p.size.x*p.size.y)
                assert .70<ratio<=1.0001, (level,'опора',ratio,p)
                low = min(low,ratio)
                if lower and p.hi.x<4.2-.001:
                    offset = min(abs(q.hi.x-p.hi.x) for q in lower if q.hi.x<4.199)
                    assert offset>.075, (level,'перевязка',offset,p)
                    min_bond=min(offset,min_bond)
            for a,b in zip(row,row[1:]):
                assert b.lo.x-a.hi.x>=.011, (level,'торцы',a,b)
    # Гнёзда измеряем по блокам рядом с проёмом, без условных накладок.
    for p in parts:
        if p.kind=='temp' and p.size.y>1.6:
            for q in parts:
                if q.kind=='temp' or q.lo.y<-.801:
                    continue
                assert any(min(p.hi[k],q.hi[k])-max(p.lo[k],q.lo[k]) < .0001 for k in range(3)), (p,q)
    print(f'{len(layers)} рядов, {count} камней двух лиц, min опора {100*low:.2f}%, '
          f'min смещение торцов {1000*min_bond:.1f} мм')
    return low,min_bond


def water(parts):
    invert, = [p for p in parts if p.kind=='flow']
    section = [v for v in invert.points if v.z>-.98]
    z = [max(p.z for p in section if near(p.y,a)) for a in [invert.lo.y,invert.hi.y]]
    slope = (z[0]-z[1])/invert.size.y
    assert .001<slope<.05, ('уклон',slope)
    grate = sorted([p for p in parts if p.kind=='iron' and p.size.z>.4 and abs(p.mid.x)<.35],
                   key=lambda p:p.mid.x)
    clear = [b.lo.x-a.hi.x for a,b in zip(grate,grate[1:])]
    assert len(grate)==7 and min(clear)>.060
    print(f'Ложе {invert.size.x:.3f} м, уклон {100*slope:.3f}%, зазоры прутьев {min(clear)*1000:.1f} мм, '
          f'остаток по ширине {100*(1-sum(p.size.x for p in grate)/invert.size.x):.1f}% без мусора')


def junctions(parts):
    """Геометрическая сплошность ступенчатого шва и угла в двух планах."""
    levels = {round(p.lo.z,3) for p in parts['Seam'] if p.kind=='key'}
    assert len(levels)==10
    last=None
    for z in sorted(levels):
        pins = sorted((p for p in parts['Seam'] if p.kind=='key' and near(p.lo.z,z)),key=lambda p:p.mid.y)
        assert len(pins)==3 and near(sum(p.size.y for p in pins),1.6)
        assert all(near(p.size.x,.018) and near(p.size.z,.25) for p in pins)
        assert all(abs(a.mid.x-b.mid.x)>.25 for a,b in zip(pins,pins[1:]))
        if last:
            assert all(abs(a.mid.x-b.mid.x)>.15 for a,b in zip(pins,last))
        last=pins
    for label, h, count, area in [('Corner',.26,7,8*1.6+3*1.6), ('Seam',.25,10,6*1.6)]:
        for i in range(count):
            row=[p for p in parts[label] if p.lo.z < (i+.5)*h < p.hi.z]
            # Точная площадь всех плит прямоугольной раскладки, без двойного счёта.
            for k,p in enumerate(row):
                for q in row[k+1:]:
                    assert any(min(p.hi[j],q.hi[j])-max(p.lo[j],q.lo[j])<.0001 for j in (0,1)), (label,p,q)
            assert near(sum(p.size.x*p.size.y for p in row),area), (label,i)
            if label=='Corner':
                ties = [p for p in row if p.kind=='corner']
                tooth=max(p.hi.y-.8 if i%2 else 2.2-p.lo.x for p in ties)
                assert near(tooth,.35)
    print('Угол, 7 полных рядов, заход 350 мм. Смена кампаний, 10 рядов, шов 18 мм.')


def crossing(models):
    """Трассы по горизонтальным участкам остова. Прямоугольник человека 62 × 185 см."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    import math
    for label in ('Tower','Gate','Wall'):
        body = [p for p in models[label] if p.kind!='temp']
        vertices,faces=[],[]
        for p in body:
            faces.extend([[len(vertices)+k for k in f] for f in p.faces])
            vertices.extend(p.points)
        tree=BVHTree.FromPolygons(vertices,faces)
        # Проёмы берём из перемычек. C двух сторон по одному целому участку хода.
        if label!='Wall':
            doors=sorted([p for p in body if p.kind=='cut' and near(p.size.y,1.36)
                          and near(p.size.x,.76)],key=lambda p:p.mid.x)
            assert len(doors)==2
            left,right=doors
        if label=='Tower':
            runs=[(left.mid.x-2,right.mid.x+2,left.mid.y,left.lo.z-1.97)]
        elif label=='Gate':
            runs=[(left.mid.x-2,-4.12,left.mid.y,left.lo.z-1.97),
                  (4.12,right.mid.x+2,right.mid.y,right.lo.z-1.97),(-3.39,3.39,2.38,7.12)]
        else:
            runs=[(-4.13,4.13,-.46,4.72)]
        for a,b,y,z in runs:
            # Створ непрерывной оболочки. Отдельно проверяем наличие пола под ногами.
            shell=[(x,y+off,z+h) for x in (a,b)
                   for off,h in ((-.31,.025),(.31,.025),(.31,1.85),(-.31,1.85))]
            sweep=BVHTree.FromPolygons(shell,[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)])
            hits=sweep.overlap(tree)
            assert not hits,(label,y,z,[(vertices[faces[i][0]],i) for _,i in hits[:6]])
            misses,drops,heights=0,[],[]
            n=math.ceil((b-a)/.059)
            up=Vector((0,0,1))
            for k in range(n+1):
                for off in (-.31,0,.31):
                    origin=Vector((a+(b-a)*k/n,y+off,z+.08))
                    ground=tree.ray_cast(origin,-up,.105)[0]
                    if ground is None:
                        # Щель до 4 мм между досок. Под подошвой нужны обе кромки.
                        nearby=[tree.ray_cast(origin+t,-up,.105)[0] for t in
                                (Vector((.004,0,0)),Vector((-.004,0,0)),Vector((0,.004,0)),Vector((0,-.004,0)))]
                        pairs=[p for i in (0,2) if all(q is not None for q in nearby[i:i+2]) for p in nearby[i:i+2]]
                        if not pairs:
                            misses+=1
                            continue
                        ground=pairs[0]
                    drops.append(abs(ground.z-z))
                    head=tree.ray_cast(origin,up,8)[0]
                    if head is not None:
                        heights.append(head.z-ground.z)
            assert drops and heights, (label, 'нет настила или кровли')
            print(f'{label} z={z:.4f}, {n+1} поперечников, разрывы {misses}, '
                  f'порог {1000*max(drops):.2f} мм, высота {min(heights):.3f} м')
            assert not misses and max(drops)<.006 and min(heights)>1.85, (label,misses)


def removal(parts):
    """Зазоры в свету и извлечение из пазов двух уличных решёток."""
    for side in ('South','North'):
        channel=parts[side]
        iron=[p for p in channel if p.kind=='iron']
        boards=[p for p in channel if p.kind in ('new','board')]
        assert sum(p.kind=='new' for p in boards)==2
        for board in boards:
            assert near(board.size.x,.96)
            for x in (-.48,.48):
                for y in (board.lo.y,board.hi.y):
                    z=sorted(v.z for v in board.points if near(v.x,x) and near(v.y,y))
                    assert len(z)==2 and near(z[1]-z[0],.10)
                    assert any(p.kind=='cut' and p.lo.y-.00001<y<p.hi.y+.00001
                               and p.lo.x-.00001<x<p.hi.x+.00001
                               and near(max(v.z for v in p.points if near(v.y,p.lo.y))
                                        +(y-p.lo.y)*(max(v.z for v in p.points if near(v.y,p.hi.y))
                                            -max(v.z for v in p.points if near(v.y,p.lo.y)))/p.size.y,z[0])
                               for p in channel), (side,x,y,z)
        for bar in iron:
            for p in channel:
                if p.kind not in ('board','cut','heart'):
                    continue
                if any(min(p.hi[j],bar.hi[j])-max(p.lo[j],bar.lo[j])<.0001 for j in (0,1)):
                    continue
                # В наклонном пазу приподнятый на 3 мм торец проверяем по
                # фактическому положению вдоль уклона, без общего AABB ската.
                y=max(bar.lo.y,p.lo.y)
                assert p.kind=='cut' and p.hi.z<=.003 and bar.lo.z>=p.hi.z-.00001, (side,p,bar,y)
        print(side,'16 досок 100 мм, две снимаются. Железо выходит вверх.')


def validate(parts):
    """Топология каждого острова, а не физическая статическая экспертиза."""
    for name,pieces in parts.items():
        mesh = bpy.data.meshes.new('Check')
        vertices,faces = [],[]
        for p in pieces:
            offset = len(vertices)
            vertices.extend(p.points)
            faces.extend([[j+offset for j in f] for f in p.faces])
        mesh.from_pydata(vertices,[],faces)
        assert not mesh.validate(), name
        bm=bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_contiguous and e.is_manifold for e in bm.edges), name
        assert all(f.calc_area()>1e-8 for f in bm.faces), name
        bm.free()
        bpy.data.meshes.remove(mesh)
        print(name,len(pieces),'тел, замкнуты')
    rows(parts['Wall'])
    junctions(parts)
    crossing(parts)
    water(parts['Sluice'])
    removal(parts)
    for side in ('South','North'):
        channel = parts[side]
        grates = [p for p in channel if p.kind=='iron' and p.size.x<.025]
        assert len(grates)==7
        boards = [p for p in channel if p.kind in ('new','board')]
        for p in channel:
            if p.kind!='flow':
                continue
            assert near(p.size.x,.60)
            a,c = [max(v.z for v in p.points if near(v.y,y)) for y in (p.lo.y,p.hi.y)]
            assert a>c
            for plank in boards:
                for v in plank.points:
                    if p.lo.y<v.y<p.hi.y:
                        h=a+(c-a)*(v.y-p.lo.y)/p.size.y
                        assert v.z-h>.2599
            print(side, 'падение на 1,60 м', round((a-c)*1000,2),'мм')


def studies(site):
    return dict(Wall=straight(), Tower=towers(site,False), Gate=towers(site,True),
                Corner=corner(), Seam=campaign(), Sluice=sluice(), South=grille(True), North=grille(False))


def observations(models):
    """Диагностика, а не критерии приёмки. Не скрываем ошибку открытого узла."""
    import math
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from skeleton import ACCESS, BOND, WATER, FRAME
    for name in ('Tower','Gate','Wall'):
        body=[p for p in models[name] if p.kind!='temp']
        vertices,faces=[],[]
        for p in body:
            faces.extend([[len(vertices)+k for k in f] for f in p.faces])
            vertices.extend(p.points)
        tree=BVHTree.FromPolygons(vertices,faces)
        # Стоящий на ступени смотрит в сторону +Y. На приставной лестнице
        # вертикаль головы на 18 см позади перекладины, на марше над проступью.
        stairs = name=='Wall'
        rungs=[p for p in body if p.group==ACCESS and p.kind=='board' and p.size.x>.45]
        heads=[]
        for rung in rungs:
            for x in (-.22,0,.22):
                pt=Vector((rung.mid.x+x,rung.mid.y-(0 if stairs else .18),rung.hi.z+.01))
                point,_,index,_=tree.ray_cast(pt,Vector((0,0,1)),2.4)
                heads.append((2.41 if point is None else point.z-rung.hi.z,tuple(pt),rung))
        print(name,len(rungs),'ступеней, до верха',round(min(heads)[0],3),'м (луч до 2,41 м),',
              'ниже 1,85 м',sum(h[0]<1.85 for h in heads),'из',len(heads))
        if min(heads)[0]<1.85:
            print('Проблемное место',min(heads)[-1])
        if stairs:
            rungs.sort(key=lambda t:t.hi.z)
            rise=rungs[1].hi.z-rungs[0].hi.z
            tread=rungs[1].mid.y-rungs[0].mid.y
            print(f'Подъём {rise:.4f}, шаг {tread:.4f}, угол {math.degrees(math.atan2(rise,tread)):.2f}°')
            gutters=[p for p in body if p.group==WATER and p.kind=='flow' and p.size.x>8 and p.size.y>.07]
            for p in gutters:
                za,zb=[min(v.z for v in p.points if (v.x-p.mid.x)*q>0) for q in (-1,1)]
                print('Падение жёлоба',round((zb-za)*1000,2),'мм за 8,40 м')
        else:
            corners=[p for p in body if p.group==BOND]
            tied=[p for p in corners if max(p.size.x,p.size.y)>.9]
            print(name,'угловых камней',len(corners),'из них с зубом',len(tied),
                  'высота последней связи',round(max(p.hi.z for p in tied),3))
            straps=[p for p in body if p.group==FRAME and p.kind=='beam' and p.size.y>4.5 and p.size.z<.26]
            print(name,'наибольшая длина затяжки',round(max(p.size.y for p in straps),3))
    # Число поясов с перевязкой и действительная площадь опоры клиньев по обеим пятам.
    m=models['Gate']
    for inner,z0 in ((1.55,2.85),(2.16,3.64)):
        for sign in (-1,1):
            foot=[v for p in m if p.kind in ('bed','cut') and near(p.lo.z,z0) for v in p.points
                  if near(v.z,z0) and sign*v.x>=inner-.001 and sign*v.x<inner+.42]
            w=max(sign*v.x for v in foot)-min(sign*v.x for v in foot)
            print('Пята',round(inner,2)*sign,'опорная ширина',round(w,3))


if __name__ == '__main__':
    data = studies(study_site())
    if '--fault' in sys.argv:
        fault = sys.argv[sys.argv.index('--fault')+1]
        if fault=='joint':
            p = next(p for p in data['Wall'] if getattr(p,'course',0)==2 and p.mid.x<0)
            for v in p.points:
                if near(v.x,p.hi.x):
                    v.x += .30
            p.__post_init__()
        elif fault=='bearing':
            data['Wall'] = [p for p in data['Wall'] if p.group!=FOOT]
        elif fault=='exit':
            data['Tower']=[p for p in data['Tower'] if p.kind!='board' or p.lo.z>5]
        elif fault=='drain':
            for p in data['Sluice']:
                if p.kind=='flow':
                    for v in p.points:
                        v.z+=v.y*.04
                    p.__post_init__()
        else:
            raise ValueError(fault)
    validate(data)
    observations(data)
