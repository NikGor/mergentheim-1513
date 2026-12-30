"""Обмер сохранённой пробы. Острова исходного LOD0 без пересборки, сечения в осях башен."""
import sys
from pathlib import Path
from dataclasses import dataclass

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import site


@dataclass
class Piece:
    points: list
    faces: list
    kind: str
    group: int = 0

    def __post_init__(self):
        self.lo = Vector(list(map(min, zip(*self.points))))
        self.hi = Vector(list(map(max, zip(*self.points))))
        self.size = self.hi - self.lo
        self.mid = (self.hi + self.lo) * .5

    def __repr__(self):
        return self.kind + ' ' + ' '.join(f'{a:.4f}..{b:.4f}' for a, b in zip(self.lo, self.hi))


def islands(ob, transform=Matrix.Identity(4)):
    # Только общие рёбра сетки. Два камня в касании не превращаются в один.
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    tr = transform @ ob.matrix_world
    for v in bm.verts:
        if v.tag:
            continue
        verts, faces, queue = [], set(), [v]
        v.tag = True
        while queue:
            p = queue.pop()
            verts.append(p)
            faces.update(p.link_faces)
            for e in p.link_edges:
                u = e.other_vert(p)
                if not u.tag:
                    u.tag = True
                    queue.append(u)
        idx = {p: k for k, p in enumerate(verts)}
        polys = sorted(faces, key=lambda x: x.index)
        mats = sorted({ob.data.materials[f.material_index].name.removeprefix('MAT_') for f in polys})
        yield Piece([tr @ p.co for p in verts], [[idx[p] for p in f.verts] for f in polys],
                    '+'.join(mats))
    bm.free()


def study_site():
    """У первого образца свой порог и места. Взрыв-схему пересчитывать по его обмерам."""
    from build import CITY, read_plan, Land, frame
    from math import radians
    base=frame((43.68616867,227.18898010,-1.097344756),radians(-16.949210))
    land=Land(CITY/'gelaende.npz',read_plan())
    def ground(u,v):
        q=base@Vector((u,v,0))
        return float(land.boden([(q.x,-q.y)])[0])-base.translation.z
    arm=Vector((.9881774187,.1533150375))
    cut=Vector((-arm.y,arm.x))
    mat=Matrix(((arm.x,-arm.y,0,-33.32394409),(arm.y,arm.x,0,.3097410202),(0,0,1,.145195246),(0,0,0,1)))
    axis=[Vector(x) for x in [(-30.10586166,.76609504),(-25.22595787,1.52321196),(-5.52620459,3.85317206)]]
    return dict(base=base,other=mat,ground=ground,gate=(11.052409172,9.013551712,14.,6.),tower=(6.5,6.5,12.,4.5),
                walks={3:(1.113603792,4.719138923),1:(-.2551684,4.724143995)},twin={1:(-.502421699,4.700879805)},
                paths=[(axis,cut,(0,1))])


def read():
    bpy.context.scene.frame_set(69)
    layout = study_site()
    def get(label, m=Matrix.Identity(4)):
        return list(islands(bpy.data.objects['SM_' + label + '_LOD0'], m))
    return layout, dict(tower=get('Tower03_Body', layout['other'].inverted()),
                        gate=get('Hadertor_Body'), wall=get('Curtain_Body'),
                        leaves=get('Hadertor_Left') + get('Hadertor_Right') + get('Hadertor_Bolt'),
                        wicket=get('Hadertor_Wicket'))


def near(x, y, tol=.0001):
    return abs(x-y) < tol


def single(pieces):
    a, = pieces
    return a


def measure(site_data, data):
    """Без литературных нормативов. Читаем сечения, постели, пересечения и расстояния до опор."""
    tower, gate, wall = (data[key] for key in ('tower', 'gate', 'wall'))
    width, depth = site_data['gate'][:2]
    result = {}
    def metric(name, value):
        result[name] = round(float(value), 5)

    for name in ('tower','gate'):
        parts = data[name]
        roof = single(p for p in parts if p.kind == 'Oak_Old+Tile')
        base = [p for p in parts if p.kind == 'Rubble' and p.lo.z < -1.6]
        metric(name+'_skirt', min(p.lo.z for p in base))
        metric(name+'_mass_height', roof.size.z)
        # Пол не может исчезать по всей центральной полосе.
        center = 0 if name == 'tower' else depth/2
        spanning = [p for p in parts if p.lo.x < -.5 and p.hi.x > .5 and
                    p.lo.y < center < p.hi.y and 0 < p.lo.z < roof.lo.z-.01]
        metric(name+'_free_height', roof.lo.z-max([p.hi.z for p in spanning]+[0]))
        metric(name+'_joists', sum(p.kind in ('Oak_Old','Board') for p in spanning))
        w, d = site_data[name][:2]
        quoins = [p for p in parts if p.kind == 'Ashlar' and
                  (near(p.hi.y, center-d/2) or near(p.lo.y, center+d/2)) and
                  near(max(-p.lo.x,p.hi.x), w/2) and .30 < p.size.z < .46]
        metric(name+'_quoin_count',len(quoins))
        metric(name+'_quoin_depth',max(p.size.y for p in quoins))
        metric(name+'_quoin_seam',min(p.lo.z for p in quoins if p.lo.z>.1)-max(
            p.hi.z for p in quoins if near(p.lo.z,0)))
        exits = [p for p in parts if p.kind == 'Dark' and near(p.size.y,1)]
        for door in exits:
            side = 1 if door.mid.x > 0 else -1
            floor = max([p.hi.z for p in parts if p.lo.x < side*(w/2-.90) < p.hi.x
                         and p.lo.y < door.mid.y < p.hi.y and p.hi.z < door.lo.z+.02]+[0])
            metric(name+('_east_drop' if side>0 else '_west_drop'),door.lo.z-floor)
            metric(name+'_door_height',door.size.z)
    front = single(p for p in tower if p.kind=='Rubble' and p.lo.z < -1 and p.mid.y < -2.5)
    metric('wall_base_width',front.size.y)
    metric('wall_ground_width',single(p for p in tower if p.kind=='Rubble' and
                                      near(p.lo.z,front.hi.z) and p.mid.y < -2.5).size.y)
    ring = [p for p in gate if p.kind=='Ashlar' and len(p.points)==16 and near(p.hi.y,0)]
    metric('face_ring_count',len(ring))
    metric('face_ring_embed',max(p.hi.y for p in ring))
    metric('face_ring_spring_gap',min(p.lo.z for p in ring)-max(p.hi.z for p in gate
           if p.kind=='Ashlar' and p.hi.z<2.85 and p.lo.y<-.15 and near(p.lo.x,1.55)))
    barrel = single(p for p in gate if p.kind=='Rubble' and len(p.points)>50)
    support = single(p for p in gate if p.kind=='Rubble' and near(p.hi.z,barrel.lo.z) and p.lo.x>0)
    metric('vault_bearing',barrel.hi.x-support.lo.x)
    metric('vault_crown',barrel.hi.z-max(q.z for q in barrel.points if q.z<barrel.hi.z-.001))
    metric('vault_arch_span',barrel.size.x)
    wicket = [p for p in gate if p.kind=='Dark' and .90 < p.size.x < 1 and p.mid.y<1]
    metric('wicket_masks',len(wicket))
    metric('wicket_opening',wicket[0].size.x)
    metric('wicket_back',wicket[0].hi.x-support.hi.x)
    metric('wicket_covered',support.hi.x-wicket[0].lo.x)
    sill = single(p for p in gate if p.kind=='Ashlar' and near(p.lo.x,2.31))
    metric('wicket_sill_gap', min(p.lo.z for p in data['wicket'] if p.kind=='Oak_Old')-sill.hi.z)
    # Отвод в город. Сравнение с землёй в режущем профиле, без декоративной плоскости пробы.
    gutter = single(p for p in gate if p.kind=='Ashlar' and near(p.lo.x,1.29) and p.size.y>10)
    bottom = sorted([q for q in gutter.points if q.z>-.27 and near(q.x,gutter.hi.x)],key=lambda p:p.y)
    metric('gutter_fall',bottom[1].z-bottom[0].z)
    metric('gutter_bank',site_data['ground'](*bottom[0].xy)-bottom[0].z)
    # Горизонтальные кольца плохо работают как опорные брусья, если оказываются в толще стены.
    eaves = [p for p in tower if p.kind=='Oak_Old' and near(p.size.y,.39) and near(p.size.z,.191)]
    metric('eave_stubs',len(eaves))
    metric('eave_standoff',min(abs(p.mid.y)-p.size.y/2-3.25 for p in eaves))
    patch = [p for p in wall if p.kind=='Ashlar' and len(p.points)==16]
    # Две восьмиугольные грани ремонтного камня. Сравнить центры его наружной и тыльной граней.
    thicknesses = []
    for p in patch:
        a,b = [sum((p.points[i] for i in f),Vector())/8 for f in p.faces if len(f)==8]
        thicknesses.append((a-b).length)
    metric('patch_count',len(patch))
    metric('patch_min',min(thicknesses))
    metric('patch_max',max(thicknesses))
    boards = [p for p in wall if p.kind=='Board']
    metric('walk_boards',len(boards))
    metric('walk_drip',max(abs(a.z-b.z) for p in boards for a in p.points for b in p.points
                           if .20 < (a-b).length < .215 and abs(a.z-b.z)<.02))
    # Первая захватка. Места врезки прогонов в брус ищем на истинных координатах вершин.
    (a,b,*_),n,_ = site_data['paths'][0]
    axis = (b-a).normalized()
    def bounds(p):
        return [(min(vals),max(vals)) for vals in zip(*[((q.xy-a).dot(axis),(q.xy-a).dot(n),
                                      q.z-site_data['ground'](*a)) for q in p.points])]
    pieces = [bounds(p) for p in wall if p.kind=='Oak_Old' and 0 < (p.mid.xy-a).dot(axis) < 2.45
              and abs((p.mid.xy-a).dot(n)+1.13)<.1]
    post = single(p for p in pieces if 2 < p[2][1]-p[2][0]<2.1)
    rail = single(p for p in pieces if p[0][1]-p[0][0]>2 and near(p[1][1]-p[1][0],.12,.002))
    metric('rail_post_overlap',min(post[1][1],rail[1][1])-max(post[1][0],rail[1][0]))
    metric('deck_anvil',post[2][0]-4.72)
    return result


def measure_current():
    """Контроль второй версии в её координатах. Сравнение с наблюдениями первой лежит в паспорте."""
    from build import NAMES
    from arches import BARREL, BORE, DECK_GATE
    import outlet
    layout=site()
    bpy.context.scene.frame_set(1)
    mat=layout['other'].inverted()
    def get(label,m=Matrix.Identity(4)):
        return list(islands(bpy.data.objects['SM_'+label+'_Body_LOD0'],m))
    tower=get('Tower03',mat)
    gate=get('Hadertor')
    wall=sum((get(k) for k in NAMES),[])
    levels=[p for p in tower if p.kind=='Board' and near(p.size.z,.068,.001)]
    assert len(levels)>10
    print('Настилы башни',sorted(set(round(p.hi.z,3) for p in levels)),'досок',len(levels))
    toes=[p for p in tower if p.lo.z<-1.70 and p.kind=='Rubble']
    assert len(toes)==4
    print('Уступ подошвы башни по четырём сторонам, м',[(p.size.x,p.size.y) for p in toes])
    bond=[p for p in tower if len(p.points)==8 and p.kind=='Rubble' and
          .0099<max(abs(p.lo.x),abs(p.hi.x))-2.5<.0251 and
          .0099<max(-p.lo.y-2.,p.hi.y-3.6)<.0251]
    assert len(bond)>=88
    assert min(p.size.z for p in bond)<.31 and max(p.size.z for p in bond)>.43
    print('Перевязка на четырёх рёбрах башни',len(bond),'камней с выносом 10–25 мм')
    wedges=[p for p in gate if p.kind=='Ashlar' and len(p.points)==8 and near(p.size.y,(7-1.52)/11,.001) and p.lo.z>=BARREL-.001 and p.hi.z<BARREL+BORE+.41]
    assert len(wedges)==210
    print('Клиньев в 11 кольцах',len(wedges),'в свету до настила',DECK_GATE-BARREL-BORE)
    bases=[p for p in wedges if near(p.lo.z,BARREL)]
    assert len(bases)==22
    bearings=[min(BORE+.44,max(abs(q.x) for q in p.points))-max(BORE,min(abs(q.x) for q in p.points if near(q.z,BARREL))) for p in bases]
    assert min(bearings)>.399
    print('Постель первой пары на щеке',round(min(bearings),3))
    boards=[p for p in wall if p.kind=='Board' and .0705<p.size.z<.13 and p.size.x>1 and 4.2<p.mid.z<5.4]
    spans=[abs(a.z-b.z) for p in boards for a in p.points for b in p.points if .185<(a-b).length<.22 and abs(a.z-b.z)<.02]
    assert max(spans)>.002
    print('Досок на пролётах',len(boards),'поперечное падение, мм',round(1000*max(spans),3))
    outlet.confirm()
    print('PASS audit II')


if __name__=='__main__' and bpy.data.objects.get('COL_CurtainWest'):
    measure_current()
elif __name__ == '__main__':
    s, data = read()
    print('Островов', {k:len(v) for k,v in data.items()})
    for key,value in measure(s, data).items():
        print(key, value)
