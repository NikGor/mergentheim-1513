"""Южное прясло и башня. У сколов меняется глубина слоя, под свесом и отливами — сырость."""
import numpy as np


def surface(name,tag,mat,v,t,seed):
    tower=name=="SchlossBastei"
    x,y,z=v.T
    if tower:
        a=np.arctan2(x,5.-y)
        u=5.*a
        h=z
    else:
        u=y
        h=z+6.27-.051*y
    wave=.5+.24*np.cos(1.74*u+.63*h)+.17*np.sin(3.21*u-.68*h)
    damp=np.clip(1.15+.62*wave-h,0.,1.)
    red=.26*damp
    blue=.39*damp
    age=.24+.21*wave+.19*damp
    if tag in ("skin/drum/bastei","skin/inside"):
        theta=a.reshape(-1,3)
        theta[(np.ptp(theta,axis=1)>np.pi)[:,None] & (theta<0)]+=2*np.pi
        t[:,7:9]=np.column_stack((a*5.,z))
        t[:,10]=-2.
        if mat=="Rubble":
            t[:,7:9]*=28./(10.*np.pi)
            t[:,:2]=[.862 if tag=="skin/inside" else 1.074,2.]
    if mat=="Lime":
        t[:,:2]=[1.105,2.]
        age=.081+.084*wave+.063*damp
        red*=.33
        blue*=.36
        if tower:
            for i in range(-3,4):
                x0=5.*(i*2.*np.pi/7+.12)
                depth=8.67+.12*np.sin((i+3)*3.86)-z
                run=np.exp(-((u-x0-.063)/.148)**2)*np.clip(depth*4.,0,1)*np.exp(-np.maximum(depth,0)*1.6)
                red+=.092*run
                blue+=.312*run
            if tag=="skin/drum/bastei":
                age+=.18*np.clip((z-10.38)/.74,0,1)
            if tag=="parapet":
                age+=.092*np.clip((z-12.)/.95,0,1)
        else:
            age+=.195*np.clip(z-1.42,0,1)
        if tag=="skin/chip":
            t[:,0]=.89
            red+=.12
            blue+=.14
    if mat=="Limestone":
        t[:,0]=1.01+.19*seed
        if tag in ("drip","cap","support"):
            red+=.051
            blue+=.144
    if mat=="Shingle":
        t[:,:2]=[.933,2.]
        age=.628+.217*wave
        if tag.startswith("skin/cone/"):
            _,_,lo,hi,r=tag.split("/")
            count=round(float(r)*2.*np.pi/.157)
            t[:,7]=np.tile(np.linspace(0,count*.157,len(v)//2),2)
            t[:,8]=np.repeat([float(lo),float(hi)],len(v)//2)*6.51
            t[:,10]=-2.
            blue+=.184*np.clip(15.69-z,0,1)
        if tag=="slope":
            blue+=.139*np.clip(3.48-z,0,1)
    if mat in ("Board","Oak_Old"):
        age=.365+.155*wave+.21*damp
        if mat=="Board":
            age*=.63
    return np.column_stack((red,np.zeros(len(v)),blue,age))
