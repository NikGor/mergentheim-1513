"""Проверка поперечного сдвига малой переправы в плане. Поворот после ворот."""
import json
from pathlib import Path
from math import atan, atan2, cos, sin, tan, degrees
import sys
import numpy as np
from spec import BASE, WIDTH, FRONT_R, REAR_R, FRONT, POLE, EYE

RADIUS=14.


def unit(a):
    return np.array([cos(a),sin(a)])


def normal(d):
    return np.array([-d[1],d[0]])


def corners(p,u,a,b,r):
    n=normal(u)
    return np.array([p+u*v+n*w for v,w in ((a,-r),(b,-r),(b,r),(a,r))])


def trajectory(site):
    g,u,a,v=[np.asarray(site[k]) for k in ('gate','forward','steg','along')]
    u=u/np.linalg.norm(u)
    v=v/np.linalg.norm(v)
    n=normal(v)
    alpha,beta=atan2(u[1],u[0]),atan2(v[1],v[0])
    bend=beta-alpha
    cross=g+u*((a-g)@v)/(u@v)
    offset=float((cross-a)@n)
    arm=RADIUS*tan(bend/2)
    start=cross-arm*u
    end=cross+arm*v
    steer=atan(BASE/RADIUS)
    poses=[]
    def add(p,heading,angle):
        d=unit(heading)
        f=unit(heading+angle)
        pivot=p+BASE*d
        # Внешние прямоугольники с округлением в большую сторону от оси задка.
        poses.append((p,corners(p,d,-.671,2.911,WIDTH/2),
                        corners(pivot,f,-FRONT_R-.006,FRONT_R+.006,WIDTH/2),
                        corners(pivot,f,0,POLE+EYE-FRONT+.001,.48)))
    for s in np.linspace(-19,0,761):
        add(start+s*u,alpha,0)
    for angle in np.linspace(0,steer,101):
        add(start,alpha,angle)
    center=start+normal(u)*RADIUS
    for theta in np.linspace(alpha,beta,161):
        add(center-RADIUS*normal(unit(theta)),theta,steer)
    for angle in np.linspace(steer,0,101):
        add(end,beta,angle)
    for s in np.linspace(0,site['run']+6,901):
        add(end+s*v,beta,0)
    hulls=np.array([p[1:] for p in poses])
    def clearance(o,d,near,far,half):
        # Обрезать прямоугольники с двух торцов. Учитывать точки пересечения рёбер.
        z=(hulls-o)@d
        x=(hulls-o)@normal(d)
        worst=float(np.max(np.abs(x)[(z>=near)&(z<=far)]))
        for edge in (near,far):
            z2=np.roll(z,-1,axis=-1)
            x2=np.roll(x,-1,axis=-1)
            mask=(z<edge)!=(z2<edge)
            section=x[mask]+(x2-x)[mask]*(edge-z[mask])/(z2-z)[mask]
            if section.size:
                worst=max(worst,float(np.max(np.abs(section))))
        return half-worst
    depth=site['depth']/2
    gate_room=clearance(g,u,-depth,depth,1.55)
    bridge_room=clearance(cross,v,-1.60,site['run']+1.50,2.10)
    result={'delta':degrees(bend),'offset':offset,'cross':list(cross),'far':list(cross+v*site['run']),
            'steering':degrees(steer),'gate_room':gate_room,'bridge_room':bridge_room,
            'probes':len(poses),'start':list(start),'end':list(end)}
    return result,poses


def run(site):
    ans,_=trajectory(site)
    print('Steg longitudinal shift 0 m, lateral shift, tolerances',json.dumps(ans),flush=True)
    assert ans['gate_room']>0 and ans['bridge_room']>0
    return ans


def diagram(site):
    from paper import Sheet,INK,MUTED,TEAL,RED,PALE,TINT,PAPER,dec
    ans,poses=trajectory(site)
    s=Sheet('05','От ворот до настила','Проверка в плане  ·  Steg_04  ·  метры X, Z',2770,1760)
    g,u,a,v=[np.array(site[k]) for k in ('gate','forward','steg','along')]
    cross=np.array(ans['cross'])
    r=site['run']
    for i,(name,origin) in enumerate((('I    Оси после переноса мостка',a),('II    Ход с радиусом 14 м',cross))):
        x=63+919*i
        s.rule(x,244,837,name)
        def project(p):
            xx,zz=p-g
            return x+277+42*xx,1366+42*zz
        def draw(pts,*args,**kwargs):
            s.line([project(p) for p in pts],*args,**kwargs)
        for side in (-1,1):
            t=site['depth']/2
            draw(corners(g+normal(u)*side*(1.55+5.52)/2,u,-t,t,(5.52-1.55)/2),INK,2,TINT)
        draw(corners(origin,v,-1.6,r+1.5,2.10),TEAL,2,PALE)
        for k in range(55):
            draw([origin+v*r*k/54+normal(v)*j for j in (-2.10,2.10)],TEAL,1)
        if i==0:
            draw([g-4.9*u,g+13*u],RED,4,dash=(13,9))
            draw([origin,origin+v*r],INK,3,dash=(15,10))
            draw([cross,origin],RED,4)
            for p in (cross,origin):
                s.circle(*project(p),7,RED,PAPER,2)
            ax,ay=project(cross)
            s.text(ax-10,ay-30,dec(abs(ans['offset'])*1000,1)+' мм',29,RED,'right',True)
            s.text(x+38,568,'Ось ворот теперь',25,MUTED)
            s.text(x+38,607,'выходит на мосток.',25,MUTED)
        else:
            draw([p[0] for p in poses[330:1840:12]],TEAL,4,dash=(13,7))
            for idx in (443,927,1230,1510):
                for part in poses[idx][1:]:
                    draw(part,INK,2,'E3BB7D')
                s.circle(*project(poses[idx][0]),5,RED,PAPER,1)
            s.text(x+48,466,'Ось задка',24,RED,bold=True)
            s.text(x+48,513,'R = 14 м',29,TEAL,bold=True)
            s.text(x+48,558,'Поворот',24,MUTED)
            s.text(x+48,593,'передка '+dec(ans['steering'],1)+'°',24,MUTED)
        s.text(x+498,1518,'Hadertor',31,INK,bold=True,serif=True)
        s.text(x+498,1560,'Проезд 3,10 м',24,MUTED)
        s.line([(x+64,1612),(x+274,1612)],INK,5)
        for j in range(6):
            s.line([(x+64+j*42,1603),(x+64+j*42,1621)],INK,3)
        s.text(x+293,1621,'5 м',22,MUTED)
    s.rule(1910,244,800,'III    Условия проверки')
    for j,(title,lines) in enumerate((
        ('Сверка осей',[
          'В первой пробе ось ворот проходила мимо',
          'середины настила на 4,932 м. После переноса',
          'по данным моста разница меньше 4 мм.']),
        ('Что проверить на месте',[
          'Сверить опоры и направление с дорогой.',
          'Точка ближнего торца на оси ворот в плане',
          'X = '+dec(cross[0])+' м, Z = '+dec(cross[1])+' м.']),
        ('Запас до края',[
          'В воротах ≥ '+dec(ans['gate_room'])+' м. На мостках ≥ '+dec(ans['bridge_room'])+' м.',
          'Три габаритных прямоугольника охватывают',
          'кузов, передние колёса и дышло.']),
        ('Что ещё не проверено',[
          'Земля у рва, сопряжение устоев и стены,',
          'продолжение дороги и проход упряжки.',
          'Правка принята для сверки на местности.'])
    )):
        y=402+j*325
        s.text(1910,y,title,36,INK,bold=True,serif=True)
        for k,item in enumerate(lines):
            s.text(1910,y+65+k*41,item,25,MUTED)
    s.save('approach','План с севером наверху. Кривая показывает один вариант проезда без упряжки. Положение мостка — C.')


if __name__=='__main__':
    diagram(json.loads((Path(sys.argv[1])/'site.json').read_text()))
