"""Влажное основание, затёки от отливов и старая дранка на башне № 1."""
import numpy as np
from wing_form import EAVES

R=3.595876
EAVE=EAVES[0]+.14+.45


def wear(tag,mat,v,t,r=R,eave=EAVE,streaks=None):
    if streaks is None:
        streaks=((-.65,6.42),(.54,6.4),(-.17,3.98),(-1.07,1.334),(-4.04,5.08))
    x,y,z=v.T
    a=np.arctan2(x,r-y)
    wave=.5+.24*np.cos(5*a+.6*z)+.18*np.sin(12*a-.5*z)
    water=np.clip((-z-3.52+.37*wave)/1.66,0,1)
    damp=np.clip((.82+wave-z)*.64,0,1)
    red=.42*water+.18*damp
    blue=.42*damp+.43*water
    age=.25+.22*wave+.15*damp
    if tag in ("skin/drum/nw","skin/drum/ost"):
        theta=a.reshape(-1,3)
        theta[(np.ptp(theta,axis=1)>np.pi)[:,None] & (theta<0)]+=2*np.pi
        t[:,7:9]=np.column_stack((a*r,z))
        t[:,10]=-2.
        if mat=="Rubble":
            t[:,7:9]*=16./(2*np.pi*r)
            t[:,:2]=[1.08,2.]
        else:
            t[:,:2]=[1.11,2.]
            age=.083+.068*wave+.19*np.clip((z-eave+.68)/.65,0,1)
            red*=.23
            blue*=.25
            for u,h in streaks:
                below=np.clip((h-z)*4.,0,1)*np.exp(-np.maximum(h-z,0)*1.27)
                streak=below*np.exp(-((r*a-u-.17)/.188)**2)
                blue+=.32*streak
                red+=.076*streak
    if tag in ("jamb","drip"):
        t[:,0]*=.953
        if tag=="drip":
            blue+=.18
            red+=.092
    if tag=="skin/chip":
        t[:,:2]=[.862,2.]
        blue+=.17
        red+=.12
    if tag.startswith("skin/shingle/"):
        _,_,bottom,top,radius=tag.split("/")
        courses=round(float(radius)*2*np.pi/.145)
        # Одно UV на обеих сторонах меридиана было бы растянуто по последней грани.
        # Геометрия развёртки разомкнута у нулевого азимута.
        u=np.tile(np.linspace(0,courses*.145,len(v)//2),2)
        t[:,7:9]=np.column_stack((u,np.repeat([float(bottom),float(top)],len(v)//2)))
        t[:,10]=-2.
        t[:,:2]=[.81,2.]
        red=.06+.08*wave
        blue=.023+.22*np.clip((eave+1.23-z)/1.23,0,1)+.08*np.maximum(0.,-x/r)
        age=.77+.19*wave
    return np.column_stack((red,np.zeros(len(v)),blue,age))

