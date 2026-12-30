"""Ядро. Метрическая проекция ограды, сырость от земли и тень под свесом."""
import numpy as np


def wear(tag, mat, v, t, seed, eaves):
    x,y,z = v.T
    f = .5+.27*np.sin(1.7*x-.86*y)+.18*np.cos(4.6*y+.88*x)
    wet = np.clip(1.-z/(.54+.53*f),0,1)
    salt = np.clip(1.-z/(1.04+.76*f),0,1)
    red = salt*(.18+.41*f)
    blue = wet*(.48+.38*f)
    soot = np.zeros(len(v))
    age = .33+.21*f
    if tag.startswith("skin/bed/"):
        _,_,kind,dx,dy = tag.split("/")
        u = float(dx)*x+float(dy)*y
        rate, tone = {"old":(.762,1.08), "new":(1.14,1.04), "fill":(1.38,1.23),
                      "lime":(1.,1.), "rim":(1.,.887), "recess":(.92,.74)}[kind]
        t[:,7:9] = np.column_stack((u,z))*rate
        t[:,10] = -2.
        t[:,:2] = [tone,2.]
    if tag.startswith("skin/drum/"):
        # Разворачиваем по треугольнику, включая последний через 2π.
        phi=(np.arctan2(y-4.5,x)+np.pi/8+np.pi)%(2*np.pi)-np.pi
        angles=phi.reshape(-1,3)
        angles[(np.ptp(angles,axis=1)>np.pi)[:,None] & (angles<0)]+=2*np.pi
        repair=tag.endswith("/repair")
        rate=4*5/(9*np.pi)
        t[:,7:9]=np.column_stack((phi*4.5,z))*rate
        t[:,10]=-2.
        t[:,:2]=[1.23 if repair else 1.079,2.]
        age=.215+.25*f if not repair else .025+f*.02
        # Починка раствора сохраняет непрерывные постели соседних камней.
        # На границе нет ни смены проекции, ни прямого обрыва камня.
        if repair:
            stain=np.clip(.55+.35*np.sin(23*z+.725*x)+.175*np.cos(x*12),0,1)
            t[:,0]=1.152+.073*stain
            age+=.068*(1.-stain)
        wet=np.clip((1.42+.72*f-z)*.78,0,1)
        blue=np.maximum(blue,(.39+.38*f)*wet)
        red=np.maximum(red,.53*np.clip(1.47+.4*f-z,0,1))
        age=np.clip(age+.25*wet,0,1)
    if tag=="skin/cone":
        angle=np.arctan2(y-4.5,x)%(2*np.pi)
        if np.ptp(angle)>np.pi:
            angle[angle<np.pi]+=2*np.pi
        t[:,7:9]=np.column_stack((angle*(18*1.6/(2*np.pi)),(z-eaves)*1.188))
        t[:,10]=-2.
    if tag.startswith("skin/vault/"):
        _,_,dx,dy,a,b=tag.split("/")
        u=float(dx)*x+float(dy)*y
        t[:,7:9]=np.column_stack((u,np.tile([float(a),float(b)],len(v)//2)))*[.56,.629]
        soot=(.07+.33*np.exp(-((u-3.9)/2.3)**2)+.18*np.exp(-((u-14)/3.1)**2))*np.clip((z-1.6)/2,0,1)
        blue+=.18*(.5+.45*np.cos(.85*u+z))
        t[:,10]=-2.
        t[:,:2]=[.92,2.]
    if tag.startswith("skin/slope/"):
        _,_,dx,dy=tag.split("/")
        t[:,7:9]=np.column_stack((float(dx)*x+float(dy)*y,(z-eaves)*1.44))
        t[:,10]=-2.
    if mat=="Lime":
        red = .015+.28*salt
        blue = .265*wet
        age = .35+.18*f+.075*np.cos(x+z*.84)
    if "/rim/" in tag:
        red+=.14
        blue+=.063
    if mat=="Limestone":
        t[:,0] = 1.005+.223*seed
        if tag=="wedge":
            t[:,0]=.697+.53*seed
        if tag=="support":
            t[:,0]=.71+.075*seed
            blue=.27*f
        if tag=="scuff":
            t[:,0] = .73+.11*seed
        if tag=="step":
            t[:,0] = .88+.12*seed
    if mat=="Tile":
        height = np.clip(1.-(z-eaves)/2.75,0,1)
        blue = (.19+.34*f)*height
        age = .19+.27*f+.18*height
    if mat=="Oak_Old":
        t[:,0]=.79+.41*seed
        blue=wet*.69
    return np.column_stack((red,soot,blue,age))
