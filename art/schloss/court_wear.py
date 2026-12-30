"""Общий след колеса на обеих кромках соседних граней. Для экспорта из Blender."""
import numpy as np


def road(v,tag,material,t,base,scarp,pressed,edge):
    # Плановая развёртка у двора и на тропах. За мостом остаётся настройка
    # Burgstraße из finish.gd, во внутреннем дворе сохраняются прежние материалы.
    c=v.reshape(-1,3,3).mean(axis=1)
    yard=(((c[:,1]>69)&(c[:,0]>174.))|(c[:,0]>192.)).repeat(3)
    if tag!="bank":
        yard[:]=True
    scarp.extend(base+np.flatnonzero(yard))
    t[yard,7:9]=v[yard,:2]
    t[yard,10]=-1.
    # Вдоль линии схода колей в колею обе сетки имеют один тон и сырость.
    x,y,z=v.T
    wheel=np.array([tuple(pt) in pressed for pt in v])
    shoulder=np.array([tuple(pt) in edge for pt in v])
    along=(x-225.86)*.819+(y-168.435)*.574
    out=(x-225.86)*.574-(y-168.435)*.819
    dirty=np.maximum.reduce([np.exp(-((along-gate)/3.3)**2-((out-1.6)/4.3)**2)
                             for gate in (-17.65,-1.32,16.4)])
    dry=np.exp(-((x-289.)/14)**2-((y-77.)/9)**2)
    scatter=.47*np.sin(.69*x+1.54*y)+.36*np.cos(1.7*x-.62*y)+.17*np.sin(3.21*x-2.9*y)
    broad=np.cos(.41*x-.22*y)*np.sin(.54*y+.31*x)
    # На гребне и в сухих местах след прерывается. Параллельные колёса
    # давят одну и ту же землю, но глубина влаги под ними различается.
    stain=np.clip(.64+.46*np.sin(1.59*x+.31*y)+.29*np.cos(.7*x-2.55*y)+.36*broad,0.,1.)
    stain*=np.clip((x-180.)*.42,0.,1.)*np.clip((y-69.7)*.45,0.,1.)
    stain*=np.clip((310.-x)/5.3,0.,1.)
    w=wheel*(.055+.144*stain)
    damp=.113+.079*broad+.113*scatter+w+.31*dirty
    damp*=1.-.72*dry
    worn=np.clip(1.121-wheel*(.04+.095*stain)-.097*dirty+.163*scatter+.103*broad,.77,1.23)
    if material=="Grass":
        worn=np.clip(1.070+.213*broad+.139*scatter,.75,1.23)
        damp=.047+.033*scatter
    # Нет искусственных полос у соединения с наружными воротами.
    fade=np.clip((x-177.)*.5,0.,1.)*np.clip((y-67.)*.32,0.,1.)
    # Южная лужайка. Вдоль линии спуска сохраняется общий цвет узла
    # треугольников, даже где на пути сходятся земля и дернина.
    south=np.clip((x-194.)*.13,0.,1.)*np.clip((66.-y)*.14,0.,1.)
    fade=np.maximum(fade,south)
    if material=="Grass":
        worn+=south*(1.042+.098*broad+.066*scatter-worn)
    t[yard,0]=1.+fade[yard]*(worn[yard]-1.)
    t[yard,1]=2.
    t[yard,9]=np.clip(damp[yard]*fade[yard],0.,.94)
    # Выеденный край и сухая дернина дают разный оттенок на одной карте.
    dirt=(.424+.236*broad+.201*scatter+.28*shoulder if material=="Grass" else
          .19+.13*broad+.112*scatter+.045*wheel+.36*dirty)
    t[yard,6]=0.
    return np.where(yard,np.clip(dirt*fade,0.,1.),-1.)
