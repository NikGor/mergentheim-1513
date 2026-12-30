"""План постановки один для сборки утвари и для следов в грунте."""
import numpy as np


def arrange(put, city):
    houses = {b['id']:b for b in city['buildings']}

    def wall(name,key,along,out,size,focus,edge=0,lift=0,angle=0):
        poly = houses['house_'+key]['outline']
        put(name,poly[edge],poly[(edge+1)%len(poly)],along,out,*size,focus,lift,angle)


    wall('BenchRope','-1264_634',4.78,.24,(1.68,.37),.25)
    wall('BenchBroom','-856_700',1.72,.24,(1.68,.37),.25)
    wall('BenchTurner','-562_736',5.78,.24,(1.68,.37),.25)
    # У принятого Cellar проём левее центра. Дрова у противоположного угла.
    wall('WoodVine','-964_467',4.567,.304,(1.725,.586),.35)
    wall('WoodGarden','-659_736',1.5,.304,(1.725,.586),.35)
    wall('FireBarrel','-626_537',5.54,.304,(.58,.58),.49,angle=32)
    wall('FireRack','-729_510',6.15,.122,(4.51,.26),.45,edge=3,lift=2.49)
    # У трактира свои лавки и задняя поленница. Оси по модели Ochsenwirt.
    ox = np.array([-128.0549613,46.82614381])
    east = np.array([.98248634,.18633464])
    rear = ox + 11.86*np.array([east[1],-east[0]])
    put('FireBarrel',ox,ox+east,3.737,.304,.58,.58,.48)
    put('Trough',ox,ox+east,-4.075,.304,1.836,.584,.3)
    put('Barrel',rear,rear-east,.224,.304,.58,.58,.45)
    # У заднего угла, на западной стороне. Встроенный бочонок на востоке оставляем свободным.
    west = rear-3.62*east
    put('Dung',west,west+np.array([-east[1],east[0]]),.91,.296,1.56,.59,.27)

    # От осей стоек 4,78 и 8,35 м наружу. Защитные камни вне светового проёма.
    front = np.array([-110.482,59.889])
    back = np.array([-.153131,.988206])
    corner = front + 3.78*np.array([back[1],-back[0]])
    for key,d in [('GuardN',4.725),('GuardS',8.405)]:
        put(key,corner,corner-back,-d,.26,.32,.32,.25)


def traces(city):
    marks = []

    def record(name,a,b,along,out,length,depth,focus,lift=0,angle=0):
        tangent = np.subtract(b,a)
        tangent /= np.linalg.norm(tangent)
        normal = np.array([-tangent[1],tangent[0]])
        p = a+tangent*along+normal*out
        marks.append((name,p,tangent,normal,length/2))

    arrange(record, city)
    return marks
