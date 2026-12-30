"""Подойти с улицы и убрать воз во двор. Прямоугольники консервативны по обеим сборкам."""
from math import cos,sin,pi,atan,tan,radians
import sys
import numpy as np
from frame import House,TOWN,HERE
sys.path.insert(0,str(HERE.parent/'geraete'))
from spec import BASE,WIDTH,FRONT_R,POLE,FRONT,EYE
from turn import corners
from audit import survey


def trace(x,begin,angle,radius,stop):
    steer=atan(BASE/radius) if angle else 0
    def pose(p,a,delta):
        n=np.array([-sin(a),cos(a)])
        d=np.array([-sin(a+delta),cos(a+delta)])
        f=p+BASE*n
        return [corners(p,n,-.671,2.911,WIDTH/2),
                corners(f,d,-FRONT_R-.006,FRONT_R+.006,WIDTH/2),
                corners(f,d,0,POLE+EYE-FRONT+.001,.48)]
    p=np.array((x,begin))
    for y in np.linspace(-4,begin,581):
        yield pose(np.array((x,y)),0,0)
    for a in np.linspace(0,steer,81):
        yield pose(p,0,a)
    for theta in np.linspace(0,angle,201):
        end=p+radius*np.array([cos(theta)-1,sin(theta)])
        yield pose(end,theta,steer)
    for a in np.linspace(steer,0,81):yield pose(end,angle,a)
    for y in np.linspace(end[1],stop,201):
        yield pose(end+(y-end[1])*np.array([-tan(angle),1]),angle,0)


def room(h,x,begin,degrees,radius,stop):
    # Пересечение всех четырёх рёбер с полосой стен, включая пересечение без вершины внутри.
    hulls=np.array(list(trace(x,begin,radians(degrees),radius,stop)))
    u=hulls[:,:,:,0]
    v=hulls[:,:,:,1]
    sel=(v>=0)&(v<=h.d)
    a,b=u[sel].min(),u[sel].max()
    for level in (0,h.d):
        s,t=np.roll(u,1,axis=-1),np.roll(v,1,axis=-1)
        m=(v<level)!=(t<level)
        c=u[m]+(s[m]-u[m])*(level-v[m])/(t[m]-v[m])
        a,b=min(a,c.min()),max(b,c.max())
    o,rot=survey(h)
    # SAT для выпуклых контуров соседних коробок. Положительная граница даёт нижнюю
    # оценку зазора, отрицательная означает пересечение хотя бы одной пары.
    gaps=[]
    for site in TOWN['buildings']:
        if site['id']==h.data['id']:continue
        vs=(np.array(site['outline'])-o)@rot.T
        if vs[:,1].min()>stop+6 or vs[:,1].max()<0 or vs[:,0].min()>3 or vs[:,0].max()<-8:continue
        poly=hulls.reshape((-1,4,2))
        good=np.max(poly[:,:,1],axis=1)>=0
        poly=poly[good]
        best=np.full(len(poly),-np.inf)
        def separating(u,v):
            np.maximum(best,np.maximum(u.min(1)-v.max(-1),v.min(-1)-u.max(1)),out=best)
        for edge in vs-np.roll(vs,1,axis=0):
            n=np.array([-edge[1],edge[0]])/np.linalg.norm(edge)
            separating(poly@n,vs@n)
        for i in (0,1):
            e=poly[:,i]-poly[:,i+1]
            n=e/np.linalg.norm(e,axis=1)[:,None]
            separating((poly*n[:,None,:]).sum(2),n@vs.T)
        gaps.append((best.min(),site['id']))
    return a-h.gate[0],h.gate[1]-b,min(gaps),len(hulls)


if __name__=='__main__':
    for name,args in [('Smithy',(0.,9.,0.,14.,11.84)),('Wright',(-1.79,9.,0.,14.,13.4)),
                      ('Wright',(-2.,10.90,9.,11.,13.40)),('Wright',(-2.10,12.,0.,14.,13.40)),('Wright',(-1.79,7.,0.,14.,9.85))]:
        l,r,(c,n),steps=room(House(name),*args)
        print(name,args,'gate left/right',round(l,4),round(r,4),'neighbor',n,round(c,4),'samples',steps)
