"""Разнесение без масштабирования. Схема воспроизводит камеру второй сцены."""
import numpy as np
from math import cos,sin,pi

# Слева мост, в центре проезд, справа зал. Смещения только для показа.
MOVE={
    1:(0,0,-6),2:(0,0,-4),3:(0,0,-1.7),
    4:(-16,-4,-1.7),5:(-16,-4,4.0),6:(-16,-4,9.3),
    7:(-10,-6,8),8:(-14,-7,13.2),
    9:(-2,0,2.2),10:(-10.5,-1.5,2.4),11:(-2,0,8),
    12:(-10,-5,12),13:(-2,0,14.4),
    14:(5,0,2.2),15:(5,0,7.2),16:(5,0,13),17:(5,-9,14.7),
    18:(5,0,20.0),19:(5,0,25),20:(-2,0,21),
    21:(-18,0,25),22:(-29,0,24),23:(-44,0,49)
}
LOOK=np.array([54.,-112.,43.])
CENTRE=np.array([1.5,0.,15.4])
SIZE=74.
R=np.array([-LOOK[1],LOOK[0],0.])
R/=np.linalg.norm(R)
UP=np.cross(LOOK/np.linalg.norm(LOOK),R)


def project(xyz):
    p=np.asarray(xyz)-CENTRE
    return .5+np.stack((p@R,-p@UP),axis=-1)/SIZE


def temporary(f):
    """Только в разборке. Временная работа у воды и в створе портала."""
    g="21_Centering"
    for j,y in enumerate((.20,1.35)):
        for side in (-1,1):
            x=side*1.07
            f.box(g,f"false_post_{j}_{side}","temporary",x-.085,y-.08,0,x+.085,y+.08,2.31)
        f.box(g,f"false_beam_{j}","temporary",-1.56,y-.10,2.31,1.56,y+.10,2.50)
        points=[(1.48*cos(t),2.7+1.48*sin(t)) for t in np.linspace(0,pi,16)]
        f.extrude(g,f"rib_{j}","temporary",points+[(-1.48,2.5),(1.48,2.5)],y-.065,y+.065,1)
    for i,t in enumerate(np.linspace(.10,pi-.10,16)):
        x,z=1.54*cos(t),2.70+1.54*sin(t)
        f.beam(g,f"lagging_{i}",'board',(x,.05,z),(x,1.50,z),.14,.11)
    g="22_Scaffold"
    for j,y in enumerate((0,1.7)):
        for i,x in enumerate((0,2.5,5)):
            f.rod(g,f"upright_{j}_{i}","temporary",(x,y,0),(x,y,5.8),.085,8)
        f.beam(g,f"ramp_brace_{j}","temporary",(0,y-.1,.25),(5,y-.1,4.35),.11,.12)
    for i,z in enumerate((2.1,4.35)):
        for j,x in enumerate((0,2.5,5)):
            f.box(g,f"putlog_{i}_{j}","temporary",x-.065,-.25,z-.15,x+.065,1.95,z)
        for k in range(6):
            f.box(g,f"stage_{i}_{k}","board",-.15,.1+k*.25,z,5.15,.33+k*.25,z+.065)
    # Отделение мокрой стороны от траншеи. В работе продолжается за пределами фрагмента.
    g="23_Cofferdam"
    for i,x in enumerate(np.linspace(13,22,6)):
        f.rod(g,f"dam_pole_{i}","temporary",(x,-3,-12.7),(x,-3,-6.1),.115,8)
        f.beam(g,f"dam_shore_{i}","temporary",(x,-5.1,-11.6),(x,-3.1,-6.6),.14,.15)
    for i in range(13):
        f.box(g,f"dam_board_{i}","board",12.8,-2.88,-10.65+.35*i,22.2,-2.78,-10.30+.35*i)
