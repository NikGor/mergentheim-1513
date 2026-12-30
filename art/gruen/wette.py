"""Единая граница и контроль напора по отметкам дорог. Дно принадлежит strassen."""
import sys
import numpy as np
from survey import GROUND, HERE, area

sys.path.append(str(HERE.parent/"strassen"))
from water import WETTE, WETTE_IN, WETTE_OUT, WETTE_H, WETTE_FLOOR, WEST, profiles

RIM = np.array(WETTE,float)
ORIGIN = np.array([-21.,148.])
ANCHOR = [*ORIGIN,WETTE_H,0.,1.]
STREAM_DEPTH = .144


def verify():
    west = np.array(WEST)
    heights = profiles(GROUND)[1]
    def level(q):
        z = q[1]
        assert abs(np.interp(z,west[::-1,1],west[::-1,0])-q[0])<1e-5
        return float(np.interp(z,west[::-1,1],heights[::-1]))
    a,b = level(WETTE_IN[0]),level(WETTE_OUT[-1])
    # Глубина у рынка по strassen/surface.py, stream(). У бани перенос C.
    head,tail = a+STREAM_DEPTH,b+STREAM_DEPTH
    for axis in (WETTE_IN,WETTE_OUT):
        assert np.all(np.diff(np.array(axis)[:,2])<0)
    assert head>WETTE_IN[0][2]>a and WETTE_H>WETTE_IN[-1][2]
    assert WETTE_OUT[0][2]==WETTE_H and WETTE_OUT[-1][2]>tail
    assert head>WETTE_H>tail and WETTE_FLOOR<WETTE_H
    assert head<WETTE_IN[0][2]+.150  # верх съёмной крышки, strassen/pond.py, ducts()
    assert abs(abs(area(RIM))-65.29)<1e-5
    for q in (WETTE_IN[-1],WETTE_OUT[0]):
        v = np.roll(RIM,-1,axis=0)-RIM
        t = np.clip(((q[:2]-RIM)*v).sum(1)/(v*v).sum(1),0,1)
        assert np.linalg.norm(RIM+t[:,None]*v-q[:2],axis=1).min()<1.e-6
    print("Wette m²",round(abs(area(RIM)),2),"stream beds",round(a,5),round(b,5),
          "levels",np.round([head,WETTE_H,tail],5),"depth",round(WETTE_H-WETTE_FLOOR,3))
    return head,tail


if __name__=="__main__":
    verify()
