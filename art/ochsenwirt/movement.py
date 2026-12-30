"""Проверка движения с шагом в градус, включая железо и неподвижные зацепы."""
from collections import defaultdict
import numpy as np
from exterior import pivot_transform,game_parts
from frame import frame
from measure import Solid, label


def exercise(parts):
    fixed,moving = [],defaultdict(list)
    for p in parts:
        if p.pivot:
            moving[p.pivot].append(p)
        elif p.group!='Mask':
            fixed.append(Solid(p))
    errors = {}
    assert len(moving)==4
    poses = 0
    for axis,group in moving.items():
        # Отсутствие зацепа тоже ошибка, даже когда ничто не мешает повороту.
        pins = [o for o in fixed if o.p.group=='Iron' and 'Pin' in o.p.name and
                np.allclose((o.lo[:2]+o.hi[:2])/2,axis[:2],atol=1.e-6)]
        assert len(pins)==2,axis
        for pin in pins:
            hook = next(o for o in fixed if o.p.name==pin.p.name.replace('Pin','Hook'))
            sleeves = [p for p in group if pin.p.name.replace('Pin','Eye')+'_' in p.name]
            assert len(sleeves)==8 and abs(hook.hi[2]-pin.lo[2])<1.e-6
            assert all(abs(min(v[2] for v in p.points)-hook.hi[2])<1.e-6 and
                       max(v[2] for v in p.points)<pin.hi[2] for p in sleeves)
        # Вторую створку окна проверяем как в закрытом, так и в открытом состоянии.
        others = [Solid(pivot_transform(p,t)) for hinge,items in moving.items() if hinge!=axis
                  for p in items for t in (0,p.swing)]
        # Широкая фаза сначала по всему конверту вращения.
        radius = max(np.linalg.norm(np.array(v[:2])-axis[:2]) for p in group for v in p.points)
        targets = [o for o in fixed+others if np.minimum(o.hi[:2]-axis[:2],axis[:2]-o.lo[:2]).min()>-radius]
        lo = np.array([s.lo for s in targets])
        hi = np.array([s.hi for s in targets])
        swing = int(group[0].swing)
        local = [np.asarray(p.points) for p in group]
        for j in range(abs(swing)+1):
            poses += 1
            ang = np.radians(j if swing>0 else -j)
            c,sn = np.cos(ang),np.sin(ang)
            rot = np.array([[c,sn,0],[-sn,c,0],[0,0,1]])
            for p,verts in zip(group,local):
                verts = (verts-axis)@rot+axis
                ids = np.where((np.minimum(hi,verts.max(0))-np.maximum(lo,verts.min(0))>.00001).all(axis=1))[0]
                if not len(ids):
                    continue
                ob = Solid(pivot_transform(p,j if swing>0 else -j))
                for i in ids:
                    other = targets[i]
                    d = ob.penetration(other)
                    if d>.00001:
                        key = label(p)+' / '+label(other.p)
                        errors[key] = max((round(d*1000,3),j),errors.get(key,(0,0)))
    print('Поворот: положений',poses,'пар с проникновением',len(errors))
    for k,(mm,angle) in errors.items():
        print(f'{k} {mm:g} мм при {angle}°')
    return errors


if __name__=='__main__':
    raise SystemExit(bool(exercise(game_parts(list(frame(True)),0))))
