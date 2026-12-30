"""Внешние стыки в масштабе плана. Читаем текущие L60, профиль strassen и список размещения."""
import json
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ART=HERE.parents[1]
sys.path[:0]=[str(HERE.parent),str(ART/'stadtmodell'),str(ART/'strassen')]
from land import Land,abstand
from plan import read_plan
from water import outlets, HALF, BOARD, CHEEK, STEG_NEAR, STEG_FAR
from setting import gate_point, DEPTH, FIELD, GRADE
from math import dist


def compare():
    plan=read_plan()
    objects={e['id']:e['subs'][0][0] for e in plan['L60']}
    dims={'SM_hadertor':(6.4,7.),'SM_turm-3':(5.,4.),'SM_hadertor-keeper':(3.24,2.56)}
    dims.update({"SM_oberes-tor":(6.6,9.),"SM_burggassentor":(6.8,9.)})
    entries=json.loads((HERE.parent/'placement.json').read_text())
    buildings=[e for e in entries if e['kind'] in ('complex','gate')]
    assert sorted(e['replaces'][0] for e in buildings)==sorted(dims)
    for v in buildings:
        name,=v['replaces']
        p=np.array(objects[name.removeprefix('SM_')])
        o=np.array(v['origin'][:2])
        facing=np.array(v['street'])-o
        facing=facing/np.linalg.norm(facing)
        q=(p-o)@facing
        xr=(p-o)@np.array([facing[1],-facing[0]])
        width,depth=dims[name]
        corners=np.array([[x,y] for x in (-width/2,width/2) for y in (-depth,0.)])
        error=np.linalg.norm(corners[:,None]-np.column_stack((xr,q)),axis=2).min(axis=1)
        assert error.max()<.001,(name,error)
        assert abs(max(q))<.001 and abs(max(xr)+min(xr))<.001
        print(name,'порог, ширина и глубина',v['origin'],round(np.ptp(xr),3),round(np.ptp(q),3))
    total=0.
    for v in (r for r in entries if r['kind']=='wall'):
        pts=np.asarray(v['path'])
        length=np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()
        assert abs(v['length_m']-length)<.001
        total+=length
        cloud=np.concatenate([np.linspace(a,b,151) for a,b in zip(pts,pts[1:])])
        axis={'BurgHof':'schlossmauer-stadt','BurgGraben':'schlossmauer-ost-sued'}.get(v['asset'],'stadtmauer')
        d,stations=abstand(cloud,np.array(objects[axis]))
        assert np.max(d)<.001 and max(np.diff(stations)*(1 if axis=="stadtmauer" else -1))<.00001
        assert np.allclose(np.linalg.norm(v['cuts'],axis=1),1)
    assert abs(total-131.422449)<.0001
    print('Длина по оси',round(total,4))
    return Land(ART/'stadtmodell/gelaende.npz',plan)


def water(land,fault=False):
    sections=[q for q in outlets(land) if q[0]=='HaderGate']
    _,a,b,l,h,u,v=sections[1]
    assert np.allclose([HALF,CHEEK,BOARD],[.30,.18,.10])
    assert abs(l+1.579476157)<.00001 and l>h
    assert min((l-h)/dist(a,b) for _,a,b,l,h,u,v in sections)>.0014
    wet=[]
    cap=[]
    for y in np.linspace(DEPTH-.76,DEPTH,77):
        for side in (-.48,0,.48):
            p,q=[np.array(gate_point(*point)) for point in (a+u*side,b+v*side)]
            t=(y-p[1])/(q[1]-p[1])
            assert 0<t<1
            x=p[0]+t*(q[0]-p[0])
            z=l*(1-t)+h*t
            wet.append([x,y,z])
            cap.append([x,y,z+.36])
    pts=np.asarray(cap)
    lo,mid,hi=pts[-3:]
    if fault:
        pts[-1,0]+=.29
    assert np.allclose(pts[-3:,0],[-2.494,-1.970,-1.446],atol=.003)
    assert np.allclose(pts[-3:,2],[-1.515,-1.5103,-1.506],atol=.001)
    assert abs(DEPTH-FIELD-2.49322415)<.0001
    bridge_x,bridge_y=gate_point(*STEG_NEAR)
    assert abs(bridge_x)<.015
    tangent=np.asarray(STEG_FAR)-STEG_NEAR
    tangent=tangent/np.linalg.norm(tangent)
    print('У пяты X по краям',np.round([lo[0],hi[0]],5),'крышка h',np.round([lo[2],hi[2]],5))
    print('Вход Steg_04 в осях ворот',round(bridge_x,4),round(bridge_y,4),'уклон русла',round((l-h)/dist(a,b),5))
    return wet


if __name__=='__main__':
    water(compare(),'--fault' in sys.argv)
    print('PASS fit')

