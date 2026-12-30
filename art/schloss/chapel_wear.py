"""Поправки ядра для старой побелки, новой тески, сырого желоба и кровель."""
import numpy as np


def surface(key,tag,mat,v,t,seed,wear):
    x,y,z=v.T
    f=.5+.24*np.sin(1.13*x-.71*y)+.19*np.cos(1.8*y+.92*x)
    if mat=="Lime":
        top=np.clip((z-9.45)/1.8,0,1)
        t[:,1]=2.
        wear[:,2]*=.84
        if key=="schlosskapelle":
            # Поправка общей побелки 1506 года. Гребень и полоса под
            # подоконником сохнут с разной скоростью.
            t[:,0]=.906+.021*top+.051*f
            wear[:,3]=.27+.22*f-.085*top
            if "/rim/" in tag:
                t[:,0]*=.976
            if tag.startswith("skin/bed/"):
                dx,dy=map(float,tag.split("/")[-2:])
                if dx<-.99 and y.min()>29:
                    u=dx*(x-3.82312)+dy*(y-30.55599)
                    flow=np.zeros(len(v))
                    for center,width,h,drop in [(.48,.118,9.52,4.4),(9.08,.14,9.46,3.8),
                                                 (3.95,.128,5.51,2.52),(5.29,.137,5.51,2.03),
                                                 (4.46,.21,11.38,1.87)]:
                        flow+=np.exp(-((u-center)/width)**2)*np.clip(1.-(h-z)/drop,0,1)*np.clip((h+.26-z)*5,0,1)
                    wear[:,2]+=.36*flow
                    t[:,0]-=.186*flow
        if key=="southeast":
            t[:,0]=1.005
            wear[:,3]=.53+.19*f-.324*top
            wear[:,2]+=np.maximum(0,1-abs(z-4.19)*1.3)*.116
    if mat=="Ashlar":
        fresh=tag=="newblock"
        t[:,0]=1.08+.135*seed if fresh else .861+.186*seed
        t[:,1]=2.
        if tag.startswith("carved/"):
            _,course,side,center=tag.split("/")
            t[:,0]=.883+.188*np.sin(23.67*int(course)+5*float(side)+float(center))
        if tag.startswith("skin/bed/recess/"):
            t[:,0]=.69
        wear[:,3]=.113 if fresh else .39+.147*seed
        if tag.startswith("carved/") and center=="4.85":
            depth=.01539908*(x-3.82312)-.99988143*(y-30.55599)
            # Укрытые от дождя канавки темнее выступающих валиков.
            groove=np.exp(-((depth-.099)/.025)**2)+np.exp(-((depth-.264)/.066)**2)
            t[:,0]=np.clip(t[:,0]*(1.14-.495*groove-.21*np.clip((depth-.29)/.20,0,1)),.69,1.23)
            wear[:,3]=.225+.11*seed+.573*groove
        wear[:,2]*=.39
        wear[:,0]*=.56
        if tag=="sill":
            wear[:,2]+=.08*f
    if mat=="Tile":
        eave,age={"nave":(9.54,.72),"choir":(6.85,.236),
                  "aisle":(6.04,.28),"cap":(19.81,.25)}[tag]
        wet=np.clip(1.-(z-eave)/2.65,0,1)
        wear[:,3]=age+.12*(f-.5)+.063*wet
        wear[:,2]=(.174+.21*f)*wet
        # D31 задаёт возраст дома в целом. Piece отличает две перекладки.
        t[:,:2]=[.824 if tag=="nave" else 1.177,2.]
    if tag=="gutter":
        wear[:,2]=.44+.27*f
    if tag=="bell":
        t[:,:2]=[1.16,2.]
    if tag=="plank/door":
        t[:,0]=.71+.51*seed
    if tag=="plank/back":
        t[:,0]=.69
    if key=="southeast" and mat=="Oak_Old":
        t[:,0]=1.01+.219*seed
    np.clip(wear,0,1,out=wear)
