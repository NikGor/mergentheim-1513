"""Предложения F для предметов у 47 мест. Фасады берутся из плана, двери из паспортов домов."""
from collections import defaultdict
from math import atan2,degrees,sin,cos,radians
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(HERE.parent/'strassen')]
from layout import CROSSINGS,PLAN,LAND,datum
from inventory import ROWS

# Сторона постройки по контуру плана. У обычных домов начало у опорной точки двери.
SIDE={'ochsengasse-13':3,'burggasse-8':3,'markt-4':3,'markt-8':5,'obere-badstube':3,
      'untere-badstube':0,'spital':0,'schoental':0,'altes-rathaus':2,'johanniter':0,
      'dominikanerkloster':19,'friedhofskapelle':4,'st-johannes':5,'schlosstor':2,
      'deutschordenplatz-5':3,'berlichingen':6,'oberes-tor':3,'hadertor':1,
      'muehlwehrtor':1,'burggassentor':2}

# X вдоль фасада, отступ на улицу, высота низа над местной землёй, поворот и масштаб.
# Предметы на прилавках и столах берут отметку опоры, а не случайную высоту у своего центра.
LAYOUT={
 'hero_home':[('Lamp',1.72,.13,3.54)],
 'cooper':[('Stall',1.85,.04),('Staves',1.81,.673,.977),
     ('Barrel',.33,.42),('Barrel',3.31,.45),('Basket',.58,1.14)],
 'smithy':[('Hook',-1.6,.083,1.51),('FireBarrel',.72,.44),('Bench',-2,.35),('Ironwork',-2,.35,.47)],
 'wainwright':[('SpareWheel',1.65,.23),('SpareWheel',3.04,.23,0,0,.952),('Trestle',2.22,2.46),('Spokes',2.22,2.46,.70)],
 'swordsmith':[('Stall',-1.96,.04),('Blades',-1.96,.75,.977)],
 'tailor':[('Table',1.92,.534),('Cloth',1.92,.534,.781)],
 'cloth_merchant':[('Pulley',-1.84,.261,3.31),('Cloth',1.56,.29)],
 'spicer':[('Stall',1.85,.04),('Spice',1.85,.73,.977),('Herbs',1.13,.205,1.53),('Herbs',1.58,.205,1.57)],
 'barber_surgeon':[('Basin',0,.091,2.246),('Wood',-2,.49)],
 'lower_bath':[('Basin',0,.091,2.246),('Wood',1.99,.48,0,0,.83)],
 'midwife':[('Rail',2,.125),('Herbs',1.65,.21,1.38),('Cloth',2.45,.54)],
 'hospital':[('Bench',-2.45,.38),('Bench',2.45,.38)],
 'baker':[('Stall',1.567,.085),('Bread',1.567,.783,.977),('SackLean',.906,1.416),
          ('Sack',1.42,1.437),('Wood',-3.117,-1.68,0,-90)],
 'butcher':[('Bench',-1.94,.39),('Bench',1.94,.39),('Hook',-1.94,.071,1.75),('Hook',1.94,.071,1.75)],
 'brewer':[('Barrel',-3.38,.404),('Barrel',-2.623,.436),('Wood',3.56,.44),('Bough',-.64,.312,2.139)],
 'wine_cellar':[('Hoop',0,.02,2.16)],
 'winegrower':[('Hoop',-2.021,.02,2.16),('Press',1.828,-11.59),('Barrel',3.504,.409),('Barrel',3.417,1.139)],
 'schoental_court':[('Press',-2.13,.873,0,0,1.21),('Barrel',1.799,.49)],
 'inn_crown':[('Crown',-2.31,.00,2.52),('Manger',2.64,.42),('Hay',2.64,.46,.751),('Trough',2.64,1.274)],
 'tavern_ox':[('Ox',2.24,0,2.47),('Bench',-2.22,.397),('Bench',2.22,.397),('Lamp',-2.91,.176,1.24)],
 'tanner':[('Rail',-2.461,.355)],
 'saddler':[('Collar',-1.84,.19,1.27),('Rail',-1.96,.113),('Stall',2.18,.04)],
 'weaver':[('Rail',.518,.462),('Cloth',1.904,.442)],
 'potter':[('Stall',-1.86,.04),('Pots',-1.86,.75,.977)],
 'carpenter':[('Trestle',-2.61,.71),('Trestle',-1.26,.71),('Ladder',2.22,.326),('Spokes',-2.61,.71,.70)],
 'mason':[('Ladder',1.49,.258,0,0,.78),('Blocks',-1.57,.412)],
 'engineer':[('Pulley',-2.14,.28,2.429),('Pulley',-1.85,.28,2.429)],
 'vendor_home':[('Table',-2.12,.541),('Basket',1.34,.4),('Basket',1.97,.353,0,0,.87)],
 'carter_yard':[('FireBarrel',-2.962,.444),('Collar',.805,.158,1.283),('Trough',1.272,.764),('Rim',.937,.287)],
 'geleit':[('Shield',2.21,.042,1.30),('Collar',-1.55,.131,1.23),('Collar',-2.18,.131,1.18)],
 'post':[('Horn',1.26,.159,1.67),('Trough',-1.82,.448)],
 'town_hall':[('Notice',1.526,.032,1.27),('Stall',-2.13,.04),('Bread',-2.13,.741,.977),
              ('Stall',-4.69,.04),('Bread',-4.69,.741,.977)],
 'letter_writer':[('Table',-1.985,.591)],
 'commandery_john':[('Bell',-1.19,.224,2.693),('Hook',-1.18,.21,3.12)],
 'friary':[('Basket',1.632,.436),('Herbs',1.632,.436,.057)],
 'sexton':[('Spade',-1.46,.096),('Spade',-1.81,.091),('Lamp',1.54,.135,1.62)],
 'tower_watch':[('Lamp',.08,.17,12.5),('Horn',-.515,.177,12.49)],
 'order_gate':[],
 'suetzel_house':[('Lock',-1.55,.083,1.14)],
 'berlichingen_court':[('Shield',-1.93,.041,1.83)],
 'widow_kin':[('Cloth',1.53,.47),('Hook',-1.59,.065,1.45)],
 'hohenlohe_clerk':[('Chest',1.824,.333),('Shield',-1.35,.043,1.67)],
 'fence':[('Lock',2.14,.06,1.04)]
}
for flank in ('north','west','south','east'):
    LAYOUT['gate_'+flank]=[('Notice',-3.08,.052,1.25),('Keys',-2.371,.048,1.424)]


def generate():
    data=json.loads((HERE.parent/'haeuser/stadt.json').read_text())
    places={e['id'][6:]:e for e in data['places']}
    assert set(places)==set(ROWS)==set(LAYOUT)
    buildings={b['id']:b for b in data['buildings']}
    outlines={a['id']:a['subs'][0][0] for group in PLAN.values() for a in group if a['id'] in SIDE}
    samples=defaultdict(list)
    def put(key,xy,angle,place,scale=1.,height=None):
        at=[float(round(x,4)) for x in xy]
        if height is not None:
            at.append(round(float(height),5))
        samples[key].append(dict(at=at,angle=round(float(angle),3),scale=scale,place=place))
    for label,items in LAYOUT.items():
        p=places[label]
        house=p['building']
        if house in SIDE:
            vs=np.asarray(outlines[house])
            i=SIDE[house]
            a,b=vs[i],vs[(i+1)%len(vs)]
            origin=(a+b)/2
            edge=b-a
            normal=np.array([edge[1],-edge[0]])
            if normal@(origin-p['point'])<0:
                normal*=-1
        else:
            a,b=buildings[house]['door']['path'][:2]
            origin=np.asarray(a)
            normal=np.asarray(b)-origin
        normal/=np.linalg.norm(normal)
        along=np.array([normal[1],-normal[0]])
        angle=degrees(atan2(*normal))
        bases={}
        for key,x,y,*opt in items:
            h,turn,scale=([*opt]+[0.,0.,1.][len(opt):])
            xy=origin+along*x+normal*y
            if key in ('Stall','Table','Manger','Trestle','Bench'):
                bases[x]=xy
            height=None
            if h:
                base=bases.get(x,xy) if h<1.0 else xy
                height=LAND.boden([base])[0]+h
                if label=='wainwright' and key=='Spokes':
                    # COL_Funkengasse у козел, поверх него доска из Geraete.blend.
                    height=1.529977+.695
            put(key,xy,angle+turn,p['id'],scale,height)
    # Два воза внутри двора Haus_141, с дышлами. Проезд от Hadertor
    # остаётся открыт до начала стоянки. Положительный угол от +X к -Z.
    put('Wagon',[12.23,-207.24],99,'place.carter_yard')
    put('Leiter',[15.74,-205.88],-157,'place.carter_yard')
    for x,z in ((137.46,-70.11),(134.29,-68.63)):
        put('Leiter',[x,z],-82,'place.order_gate')
        for d in (-.90,0,.90):
            point=[x+d*cos(radians(82)),z+d*sin(radians(82))]
            put('Hay',point,-82,'place.order_gate',.9,LAND.boden([[x,z]])[0]+1.075)
    for i in range(4):
        put('Manger',[57.8+i*1.873,-27.58],-180,'place.post')
    for well in data['wells']:
        if well['id']=='well_06': continue  # Marktplatz, отдельная замена в stadtbefestigung/brunnen.json
        vector=np.subtract(well['approach']['path'][0],well['at'])
        assert np.linalg.norm(vector)>.896+.31
        put('Well',well['at'],degrees(atan2(-vector[1],vector[0])),well['id'])
    assert len(samples['Well'])==8
    from art.bruecken.layout import site_to_map
    put('Sherds',site_to_map('T',4.9,16.3),18.,'tauberbruecke')
    for axis,spans in CROSSINGS.items():
        for lo,hi in spans:
            z=(lo+hi)/2
            put('Walk' if hi-lo<2 else 'Cart',[axis,z],0,'Stadtbach',height=datum(z)+.012-.1)
    assert len(samples['Rim'])==1 and len(samples['Walk'])==3 and len(samples['Cart'])==2
    assert {q['place'][6:] for r in samples.values() for q in r if q['place'].startswith('place.')}==set(ROWS)
    # Дополнительные точки идут в хвосте, чтобы сохранить номера
    # экземпляров у других домов.
    a,b=np.asarray(buildings[places['carter_yard']['building']]['outline'])[:2]
    tangent=(b-a)/np.linalg.norm(b-a)
    out=np.array([tangent[1],-tangent[0]])
    rotation=degrees(atan2(*out))
    for u in (1.541,2.28,3.009):
        xy=(a+b)/2-u*tangent+.158*out
        put('Collar',xy,rotation,'place.carter_yard',height=LAND.boden([xy])[0]+1.283)
    xy=(a+b)/2-3.031*tangent+.44*out
    put('Manger',xy,rotation,'place.carter_yard')
    put('Hay',xy+.04*out,rotation,'place.carter_yard',height=LAND.boden([xy])[0]+.751)
    put('FireBarrel',[-27.716,-152.94],90,'place.baker')
    items=[]
    for key,points in sorted(samples.items()):
        distance=95 if key in ('Wagon','Leiter','Walk','Cart') else 68 if key in ('Ladder','Press') else 42
        # При снятии серого кольца остаётся только сама кладка Well.
        extra = {}
        if key == 'Well':
            distance = 145
            extra['replaces'] = ['SM_'+point['place'] for point in points]
        items.append(dict(id='gear_'+key.lower(),source='art/geraete/Geraete.blend',asset=key,
                          kind='prop',scene='00_Props',status='trial',distance=distance,**extra,points=points))
    return items


if __name__=='__main__':
    items=generate()
    s='{"items": [\n'+',\n'.join('  '+json.dumps(q,ensure_ascii=False) for q in items)+'\n]}\n'
    path=HERE/'placement.json'
    if '--write' in sys.argv:
        path.write_text(s)
    assert s==path.read_text(),'Сверить точки с изменениями плана или паспортов'
    print(len(items),'типов,',sum(len(q['points']) for q in items),'экземпляров')
