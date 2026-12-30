"""Положение построек, дверей и створа. План X к востоку, Z к югу. В доме Z вверх."""
from dataclasses import dataclass
from math import hypot,atan2
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE.parent/"stadtmodell"),str(HERE.parent/"rathaus")]
from plan import read_plan


@dataclass(frozen=True)
class Wing:
    code: str
    xy: tuple
    along: tuple
    h: float
    w: float
    d: float
    deck: float
    tie: float
    peak: float
    # Координаты верхней линии обвязки равны низу стропил у внешней щеки.
    bays: int=4
    hip: float=0.

    @property
    def r(self):
        return self.w/2

    @property
    def u(self):
        x,z=self.along
        return x/hypot(x,z),z/hypot(x,z)

    @property
    def yaw(self):
        return -atan2(self.u[1],self.u[0])

    def plan(self,x,y):
        a,b=self.u
        return self.xy[0]+x*a+y*b,self.xy[1]+x*b-y*a

    def local(self,x,z):
        a,b=self.u
        x,z=x-self.xy[0],z-self.xy[1]
        return x*a+z*b,x*b-z*a

    def rect(self,x0,x1,y0,y1):
        return [self.plan(x,y) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]

    def footprint(self):
        return self.rect(-self.r,self.r,0,self.d)

    @property
    def slope(self):
        return (self.peak-self.tie)/self.r

    @property
    def frames(self):
        return [.14+(self.d-.28)*i/self.bays for i in range(self.bays+1)]


INN=Wing("Krone",(14.65,42.95),(-1.3,9.5),.248,9.36,9.95,3.68,6.97,13.21,4,1.88)
GROOM=Wing("Stall",(13.35,52.60),(-1.3,9.),.306,8.85,10.38,3.23,6.11,12.19,5)
COOK=Wing("Kueche",(17.60,28.50),(-2.2,9.2),.187,9.20,11.31,3.32,6.34,12.64)
WINGS=(INN,GROOM,COOK)
GATE=-1.895
BORE=3.08
PASSAGE=2.80
DOOR=.78
BALCONY=(.02,4.52,INN.d,INN.d+1.50)
STAIR=(3.02,4.36,BALCONY[-1],BALCONY[-1]+17*.267)
TREADS=18
STALLS=[-4.25+i*1.70 for i in range(6)]
STANDS=[32.+3*i for i in range(5)]
DRIVE=[(6.,40.),(25.,42.4),(30.,41.2),(43.,40.)]
ANCHORS={"place__inn_crown":(INN,DOOR,0,0)}
NAME="Krone"
TITLE="«Корона»"
MASTER=INN
SECTIONS=[(INN,1,.14,"А   ·   С рынка через стену ворот"),
          (INN,0,3.64,"Б   ·   Из зала к наружной лестнице"),
          (GROOM,0,-1.62,"В   ·   Конюшня под сеновалом")]
SOURCES={w.code:b for w,b in zip(WINGS,("house_196_436","house_186_533","house_232_298"))}


def page():
    return {f["id"]:f["subs"] for rows in read_plan().values() for f in rows if f["id"]}


def atlas():
    return json.loads((HERE.parent/"haeuser/stadt.json").read_text())


def pose(master,w,q):
    """Точка одного корпуса в общем файле. Горизонтальные повороты без масштабирования."""
    return (*master.local(*w.plan(*q[:2])),q[2]+w.h-master.h)
