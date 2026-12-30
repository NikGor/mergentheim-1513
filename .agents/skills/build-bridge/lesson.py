"""Соберите пролёт с двумя опорами. На выходе Wavefront OBJ, отдельная группа на деталь."""
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'art/bruecken'))
from members import Assembly,pier,barrel,surface,refuge
from layout import AXES,RING,SPANS,arc


def span():
    m=Assembly()
    for i in [2,3]:
        pier(m,i,AXES[i])
        refuge(m,i,AXES[i])
    barrel(m,2)
    surface(m,2)
    # От крайних граней двух опор до пят. Каждый видимый клин имеет ту же толщину.
    bodies=[p for p in m.items if p.name.endswith('_Body')]
    feet=[bodies[0].verts[:,1].max(),bodies[1].verts[:,1].min()]
    assert np.allclose(feet,SPANS[2])
    lower=np.array(list(arc(2)))
    upper=np.array(list(arc(2,RING)))
    assert np.allclose(np.linalg.norm(upper-lower,axis=1),RING)
    assert np.allclose(lower[[0,-1],0],feet)
    return m.items


def save(path):
    if path.resolve().is_relative_to(ROOT):
        raise ValueError('Учебный файл создаётся вне проекта')
    with path.open('x') as out:
        first=1
        for p in span():
            print('o',p.name,file=out)
            for x,y,z in p.verts:
                print('v',x,z,-y,file=out)
            q=p.verts[p.faces[0]]
            n=np.cross(q,np.roll(q,-1,axis=0)).sum(0)
            outward=n@(p.verts[len(q)]-q[0])
            assert abs(outward)>1e-10
            for index,face in enumerate(p.faces):
                if (outward>0)==(index==0):
                    face=face[::-1]
                print('f',*(first+i for i in face),file=out)
            first+=len(p.verts)
    print(len(span()),'деталей, пролёт',round(SPANS[2][1]-SPANS[2][0],3),'м')


if __name__=='__main__':
    save(Path(sys.argv[1]))
