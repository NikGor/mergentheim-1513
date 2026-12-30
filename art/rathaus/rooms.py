"""План света F. Оси с рынка слева направо, на боку от рынка во двор."""
from typing import NamedTuple
from infill import fill,rect
from workshop import DARK,OAK


class Light(NamedTuple):
    room: str
    width: float
    height: float
    panes: int = 1
    shift: float = 0.
    lead: bool = False
    hatch: bool = False

    def bounds(self,a,b,top):
        mid=(a+b)/2+self.shift
        assert self.width/2+abs(self.shift)<(b-a)/2-.025,(self,a,b)
        return mid-self.width/2,mid+self.width/2,top-self.height,top


# Первый жилой этаж и верхний ярус. Незаписанные поля остаются глухими.
# Улица, поля слева направо. Пустоты внизу и наверху описаны в form.md.
STREET={
    "Tuchhaus": (
        {0:Light("Stube",1.58,1.065,4),1:Light("Stube",1.44,1.065,4),
         2:Light("Kammer",.82,.88,2),4:Light("Kammer",.76,.81,2)},
        {0:Light("Tuchlager",.70,.62,2),2:Light("Tuchlager",.74,.70,3),
         4:Light("Tuchlager",.68,.62,2)}),
    "Gewuerz": (
        {0:Light("Kontor",.88,.94,2),1:Light("Stube",1.32,1.285,4,lead=True),
         2:Light("Stube",1.34,1.285,4,lead=True),3:Light("Stube",1.32,1.285,4,lead=True)},
        {1:Light("Kammer",.79,.72,2),2:Light("Kammer",.85,.72,2),
         4:Light("Vorrat",.62,.60,2)})}


YARD={
    "Tuchhaus": (
        {1:Light("Küche",.85,.89,2,-.12),4:Light("Kammer",.44,.69,1,.21)},
        {0:Light("Treppe",.41,.7),3:Light("Tuchlager",.53,.61,1,-.26)}),
    "Gewuerz": (
        {0:Light("Kammer",.46,.77),3:Light("Küche",.94,.92,2,-.15)},
        {1:Light("Kammer",.76,.83,2,.18),4:Light("Vorrat",.35,.56)})}

# В ратуше лестница у левого края. Большой зал поворачивает за угол.
COUNCIL={
    (True,False):{0:Light("Treppe",.78,.93,2,.24),
                  2:Light("Saal",1.81,1.125,5,.06,True),3:Light("Saal",1.89,1.125,5,-.06,True),
                  4:Light("Saal",1.86,1.125,5,.06,True),5:Light("Saal",1.78,1.125,4,-.11,True)},
    (False,False):{0:Light("Saal",1.44,1.125,4),1:Light("Saal",1.48,1.125,4,-.14),
                   3:Light("Saal",.81,.95,2),5:Light("Schreibstube",1.23,1.04,3,.18),
                   6:Light("Schreibstube",.89,1.04,2,-.29)},
    (True,True):{4:Light("Schreibstube",.82,.94,2,.21)},
    (False,True):{2:Light("Treppe",.48,.78,1,.19)}}


def opening(f,light,a,b,base,top):
    """Рама подвешена под существующим ригелем. Низ малого света поднят."""
    if not light:
        if f.lod!=2:
            fill(f,rect(a,b,base,top),"blind")
        return
    l,r,z,t=light.bounds(a,b,top)
    assert z>=base-1e-6
    if f.lod!=2:
        for x,y in ((a,l),(r,b)):
            fill(f,rect(x,y,z,top),"cheek")
        if z>base+.001:
            fill(f,rect(a,b,base,z),"panel")
    if f.lod<2:
        f.window(l,r,z,t,e=-.023,panes=light.panes,lead=light.lead,hatch=light.hatch)
        return
    f.box("room-light",OAK,l,r,z,t,-.004,.006)


def attic(kind,back):
    """Ярус, ось, низ от ригеля, ширина, высота и число светов в сушильне."""
    if back:
        return [(0,-.52,.83,.47,.68,1),(1,.54,.56,.31,.52,1)]
    if kind=="hall":
        return [(0,-2.36,.71,.46,.81,1),(0,.86,.89,.73,.77,2),
                (0,2.52,.89,.68,.77,2),(1,-.77,.62,.56,.64,2),
                (1,2.14,.91,.32,.49,1),(2,.48,.58,.34,.50,1)]
    if kind=="cloth":
        return [(0,-1.16,.85,.32,.55,1),(1,.69,.76,.58,.64,2)]
    return [(0,-.85,.78,.62,.73,2),(1,.5,.56,.34,.61,1)]
