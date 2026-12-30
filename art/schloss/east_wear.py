"""Привязки башенки № 12, пятна воды от отливов, колеи и тёмные концы досок."""
import numpy as np
from northwest_wear import wear

EAST_RADIUS=3.33
EAST_FLOOR=2.38995
EAVE=19.33-EAST_FLOOR
HINGE=(1.92,5.31)
# Длина по развёртке от лицевой образующей, отступ от свеса вниз.
LIGHTS=[(-.60,2.31,.44,1.22,"light"),(.60,2.29,.435,1.19,"light"),
        (0.,6.25,.48,1.39,"light"),(.566,10.35,.33,1.19,"slit"),
        (np.pi*EAST_RADIUS/2,3.85,.27,1.08,"slit"),(-4.82,3.84,.268,1.04,"slit"),
        (-7.68,7.36,.346,1.12,"slit"),(8.06,2.55,.406,1.15,"light"),
        (6.53,10.08,.242,.934,"slit")]


def runoff(s,z,marks):
    # Вода выходит из неплотного стыка у карниза, немного отклоняется
    # на шероховатостях, ниже сухого края след сужается и сходит на нет.
    result=np.zeros_like(s)
    for x,head,length,w,weight in marks:
        dz=head-z
        f=np.clip(dz/length,0,1)
        centre=x+.029*np.sin(4.62*dz+x)+.037*dz*np.cos(x)
        result+=weight*np.clip(9*dz+.77,0,1)*(1-f)**.92*np.exp(-((s-centre)/(w*(1.-.6*f)))**2)
    return result


def surface(name,tag,mat,v,t,seed):
    if name=="SchlossEastTower":
        base="skin/drum/ost"
        result=wear(tag.removesuffix("/old"),mat,v,t,EAST_RADIUS,EAVE,[(s,EAVE-d) for s,d,*_ in LIGHTS])
        if tag.startswith(base):
            s,z=t[:,7:9].T
            splash=np.clip((4.12+.43*np.cos(2.42*s)-z)/2.77,0,1)
            if mat=="Lime":
                old=float(tag.endswith("/old"))
                t[:,0]=1.106-.188*old
                rain=runoff(s,z,[(-2.01,EAVE,2.4,.29,.87),(-1.48,EAVE,1.08,.14,.56),
                                 (1.19,EAVE,3.54,.236,1.),(1.71,EAVE,1.87,.15,.74),
                                 (4.34,EAVE,1.62,.39,.62),(-7.63,EAVE,3.31,.26,.88),
                                 (-.848,EAVE-2.31,1.83,.206,.74),(.79,EAVE-2.29,1.13,.14,.52),
                                 (.24,EAVE-6.25,2.23,.172,.84)])
                result[:,0]+=.16*splash+.161*rain
                result[:,2]+=.35*splash+.586*rain+.082*old
                result[:,3]+=.31*splash+.567*rain+.229*old
            else:
                result[:,2]+=.179*splash
                result[:,3]+=.112*splash
        return np.clip(result,0,1)
    x,y,z=v.T
    wave=.5+.24*np.cos(1.7*x+.37*y+.6*z)+.17*np.sin(3.21*y-.51*z+x)
    wet=np.clip(.76+.56*wave-z,0,1)
    red=.26*wet
    blue=.37*wet
    age=.21+.23*wave+.19*wet
    if name.startswith("HofRing") or name in ("FeldWest","FeldOst"):
        # Один горизонт кладки независимо от уклона верха и отдельных починок.
        drip=np.clip((z-3.89)*.91,0.,1.)
        blue+=.15*drip+.14*wet
        age+=.088*drip+.069*wet
        if tag.startswith("skin/lot/"):
            _,_,code,lot,length,lo,hi=tag.split("/")
            phase=int(code)*.719+int(lot)*4.37
            # По обе стороны перевязки свой размер и сдвиг карты. Между
            # швами меняем шаг по длине непрерывно, без вертикальной полосы.
            rate=1.008+.097*np.sin(phase)
            t[:,7]=rate*x+.46*np.sin(.316*x+phase)+.147*np.sin(.77*x+.5*z)+2.21*phase%5.
            t[:,8]=z*(1.015+.086*np.cos(phase))+.068*np.cos(.91*x-.31*z+phase)+1.78*phase%4.
            t[:,10]=-2.
            t[:,:2]=[1.012+.033*np.cos(phase),2.]
            h=z-np.interp(x,[-float(length)/2,float(length)/2],[float(lo),float(hi)])
            splash=np.clip((1.24-h+.29*np.cos(.96*x+phase)+.13*np.cos(2.57*x))/1.12,0,1)
            rain=np.clip(h-3.98,0,1)*(.5+.38*np.sin(2.18*x+z))
            red=.31*splash+.087*rain
            age=.189+.297*wave+.34*splash+.137*rain
            blue=.57*splash+.238*rain
            if name=="HofRingAue":
                # У готового AueRain низ сыр до второго метра. Градиент
                # стекает к нему по склону без изменения чужого прясла.
                f=np.clip(1.-(float(length)/2-x)/8.,0,1)
                red+=f*(np.interp(h,[.6,5.25],[.776,0.])-red)
                blue+=f*(np.interp(h,[.6,5.25],[.919,.078])-blue)
                age+=f*(.49-age)
            elif name=="HofRingOst":
                stream=np.exp(-((x+float(length)/2-32.+.15*np.sin(z)) / 2.71)**2)
                blue+=.34*stream
                red+=.148*stream
                age+=.168*stream
        elif tag=="chip":
            t[:,:2]=[.72+.273*seed,2.]
            red=.129+.087*wave+.19*wet
            age=.51+.231*wave
            blue=.294+.15*wet+.134*wave
        elif tag=="pier":
            t[:,:2]=[.86+.181*seed,2.]
            red=.085+.33*wet
            blue=.13+.33*wet
            age=.31+.23*wave+.19*wet
        elif tag.startswith("skin/bed/"):
            fill="/fill/" in tag
            t[:,7:9]=v[:,[0,2]]*(1.38 if fill else 1.)
            t[:,10]=-2.
            t[:,:2]=[1.16 if fill else 1.016,2.]
            if fill:
                blue*=.64
                age*=.72
            else:
                t[:,7]+=.089*np.sin(1.69*x+.74*y)+.119*np.sin(.61*x+.65*z)
                t[:,8]+=.036*np.sin(.97*x+.62*z)+.022*np.cos(1.78*x-.53*z)
        elif mat=="Tile":
            new=tag in ("patch","ridge_new")
            if tag in ("patch","crest"):
                t[:,7:9]=np.column_stack((x,-abs(y)*1.035+.012))
                t[:,10]=-3.
            t[:,:2]=[1.21 if new else .799+.159*seed,2.]
            age=.112+.096*wave if new else .48+.34*wave
            blue=.067+.21*wave
        elif mat=="Limestone":
            t[:,:2]=[.875+.231*seed,2.]
    elif name=="Feldbruecke":
        end=np.clip((abs(x)-1.65)/.55,0,1)
        if tag=="skin/track":
            axis=x+.018*(y-23.)**2-.031*np.sin(y*2.39)
            groove=np.exp(-((abs(axis)-.79)/.113)**2)
            red=.28+.38*groove+.17*wave
            blue=.18+.24*groove+.072*wave
            t[:,7:9]=v[:,:2]
            t[:,10]=-2.
        if mat in ("Board","Oak_Fresh"):
            t[:,0]=(.895 if mat=="Board" else 1.016)+.22*seed
            red=.075+.18*end
            blue=.075+.23*end
            age=.37+.18*wave+.18*end
        elif mat=="Oak_Old":
            foot=np.clip((-z-1.42)*.77,0,1)
            red=.06+.24*foot
            blue=.17+.47*foot
            age=.44+.26*wave+.24*foot
    elif mat=="Cobble":
        wheel=np.exp(-((abs(x)-.762-.022*np.sin(y))/.158)**2)
        red=.18+.41*wheel+.082*wave
        blue=.155+.237*wheel
    elif mat=="Lime":
        old=float("/wash/" in tag)
        t[:,:2]=[.916 if "/rim/" in tag or tag=="skin/return" else 1.113-.198*old,2.]
        damp=np.clip((2.29+.31*np.sin(x*2.08+y)-z)*.735,0,1)
        # На дворе и у моста свес протекает в разных местах.
        marks=[(-2.62,5.25,1.87,.17,.73),(-2.27,5.25,1.11,.121,.46),
               (1.91,5.23,1.43,.144,.86),(2.93,5.25,2.33,.237,.94),(-1.79,4.52,1.02,.133,.76)]
        if y.mean()<3.:
            marks=[(-3.06,5.28,2.42,.27,.87),(-2.61,5.28,1.13,.134,.64),
                   (1.61,4.52,1.24,.146,.76),(2.61,5.23,1.8,.165,.98)]
        rain=runoff(x,z,marks) if y.mean()<.12 or y.mean()>5.86 else 0.
        age=.092+.088*wave+.227*damp+.531*rain+.283*old
        red=.18*damp+.143*rain+.063*old
        blue=.344*damp+.586*rain+.08*old
    elif mat=="Rubble":
        blue+=.19*wet
        age+=.117*wet
    elif mat=="Tile":
        apron=np.clip((5.96-z)*1.17,0,1)
        blue=.091+.236*apron
        red=.046+.096*apron
        age=.31+.23*wave+.19*apron
    elif mat=="Limestone":
        t[:,0]=.996+.197*seed
    elif mat=="Board":
        t[:,0]=.78+.42*seed
        red+=.086
        blue+=.091
    return np.column_stack((red,np.zeros(len(v)),blue,age))
