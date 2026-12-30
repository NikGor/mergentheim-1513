"""L73. Размещение и углы, камень или сруб на общей оси ворота."""
import math
from xml.etree import ElementTree
from frame import HERE, TOWN, House, prism, pi, sin, cos, box
import numpy as np


LIFTS=((0,0,0),(0,0,.25),(0,0,.64),(0,0,.84),(0,0,1.51),(.46,0,1.63),(-.44,-1.29,.1))
GROUPS=('Кладка или венцы','Верхняя кромка','Лежни','Стойки с подкосами',
        'Вал и барабан','Рычаг и рукоять','Лоток для пролива')

def stations():
    tree=ElementTree.parse(HERE.parents[1]/'docs/history/maps/stadtplan-1513.svg')
    layer=tree.find(".//*[@id='L73']")
    points={o.attrib['id']:[float(o.attrib[k]) for k in ('cx','cy')] for o in layer}
    assert len(points)==len(TOWN['wells'])==9
    for w in TOWN['wells']:
        assert w['at']==points[w['id']]
        (x,z)=np.subtract(w['approach']['path'][0],w['at'])
        # Открытый перед обращён к подходу. Жёлоб вдоль обратной оси.
        angle=math.degrees(math.atan2(x,z))
        yield dict(id=w['id'],asset='Windlass' if w['id'] in
                  ('well_01','well_02','well_04','well_06','well_09') else 'LogCurb',
                  angle=round(angle,4),at=w['at'],approach=math.hypot(x,z))


class Curb(House):
    def __init__(self,key):
        self.key=key
        self.members={}
        self.data={'id':key}
        self.d=1.6
        if key=='Windlass':
            for j in range(4):
                for i in range(12):
                    a=(i+.5*j)*pi/6
                    lo,hi=(.76,.86) if j==3 else (j*.76/3,(j+1)*.76/3)
                    r=.51 if j==3 else .485
                    self.add(f'Course{j}_{i}',0 if j<3 else 1,'cut',
                            prism([(k*cos(t),k*sin(t)) for k,t in
                                 ((.35,a),(r,a),(r,a+pi/6),(.35,a+pi/6))],lo,hi,2))
        else:
            for j in range(5):
                z=j*.172
                for s in (-1,1):
                    self.rect('Front%d_%d'%(j,s),0 if j<4 else 1,'oak',-.48,.48,s*.406-.074,s*.406+.074,z,z+.172)
                    self.rect('Flank%d_%d'%(j,s),0 if j<4 else 1,'oak',s*.406-.074,s*.406+.074,-.332,.332,z,z+.172)
        for i,s in enumerate((-1,1)):
            u=s*.584
            self.rect('Foot'+str(i),2,'beam',u-.085,u+.085,-.31,.31,0,.124)
            self.rect('Post'+str(i),3,'post',u-.06,u+.06,-.085,.085,.124,1.75)
            for side in (-1,1):
                self.stick(f'Brace{i}_{side}',3,'brace',(side*.27,.124),(side*.085,.44),.08,.09,u,0)
        self.add('Axle',4,'oak',prism([(.043*cos(i*pi/8),1.53+.043*sin(i*pi/8)) for i in range(16)],-.69,.735,0))
        self.add('Drum',4,'beam',prism([(.106*cos(i*pi/12),1.53+.106*sin(i*pi/12)) for i in range(24)],-.505,.505,0))
        self.rect('Arm',5,'post',.663,.733,-.04,.04,1.21,1.57)
        self.add('Grip',5,'oak',prism([(.025*cos(i*pi/6),1.25+.025*sin(i*pi/6)) for i in range(12)],.733,.842,0))
        self.rect('Drain',6,'cut',-.117,.117,.50,.886,-.026,.041)
        for j,s in enumerate((-1,1)):
            self.rect('Edge'+str(j),6,'cut',s*.10-.017,s*.10+.017,.50,.886,.041,.108)


def audit():
    import sys
    sys.path.insert(0,str(HERE.parent/'strassen'))
    from layout import LAND
    for p in stations():
        x,z=p['at']
        t=math.radians(p['angle'])
        xy=[(x-u*sin(t),z-u*cos(t)) for u in (0,.5,.886)]
        h=LAND.boden(xy)
        print(p['id'],p['asset'],p['at'],p['angle'],'approach',round(p['approach'],3),
              'mm',np.round((h-h[0])*1000,1))
    print('grip radius',math.hypot(.842,.28+.025),'drain',math.hypot(.886,.117))


if __name__=='__main__':audit()
