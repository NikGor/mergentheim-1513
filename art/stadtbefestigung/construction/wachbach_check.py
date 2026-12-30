"""Обмер и проба Wachbach на макете ninth-1011 без записи в выпуск."""
import json
import math
from pathlib import Path
import sys

import numpy as np
from shapely import LineString, Point

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import GROUND, Model, prepare, read
from stadtaufbau.geometry import axes, unit
from plan import read_plan


def survey(game,work):
    model=Model(game/'assets/stadt.glb')
    floor=model.floor(GROUND)
    data={}
    for n,key,stream in [(3,'Oststeg','wachbach-ost'),(2,'Weststeg','wachbach')]:
        k='SM_Steg_%02d'%n
        origin,R=model.pose(k)
        points=model.points(k)[:,[0,2]]@R.T+origin[:2]
        bounds=points@R
        length=float(np.ptp(bounds[:,0]))
        assert abs(np.ptp(bounds[:,1])-8)<.001
        along=unit(R[:,0])
        if along[0]>0:along=-along
        side=axes(-along)[:,0]
        a=origin[:2]-along*(length/2+1.4)
        b=origin[:2]+along*(length/2+1.4)
        def end(p,sign):
            toe=p+sign*2.35*along
            edge=[floor.height(toe+side*x) for x in (-3.15,3.15)]
            h=max(floor.height(p+side*x) for x in (-2.28,0,2.28))+.206
            return [*p,h],edge
        start,near=end(a,-1)
        finish,far=end(b,1)
        line=next(e['subs'][0][0] for e in read_plan()['L20'] if e['id']==stream)
        channel=LineString(line)
        chain=channel.project(Point(origin[:2]))
        reverse=n==3
        water=[]
        for i in (range(-24,43) if reverse else range(-28,15)):
            x,z=channel.interpolate(chain+(-i if reverse else i)).coords[0]
            p=np.array([x,z])
            h=floor.height(p)+.42 if reverse else 1.556+(z-47.48)*.003
            if reverse:
                h-=max(0.,-.13*(i+19),.14*(i-37))
            else:
                h-=max(0.,-.19*(i+23))
            water.append([(p-a)@side,(p-a)@along,h])
        # Реальный край откоса. Лежни и камни у уреза не должны висеть
        # над старой поверхностью, даже когда русло пересекают наискось.
        rng=np.random.default_rng(127+n)
        grass,rocks,plank=[],[],[]
        for j in range(-19,20):
            def at(dist):
                return np.array(channel.interpolate(dist).coords[0])
            p=at(chain+j)
            t=unit(at(chain+j+1)-at(chain+j-1))
            perp=np.array([-t[1],t[0]])
            for sign in (-1,1):
                def locate(u,v,drop):
                    site=p+perp*sign*u+t*v
                    return [(site-a)@side,(site-a)@along,floor.height(site)-start[2]+drop]
                for k in range(8):
                    q=locate(rng.uniform(4.28,6.14) if reverse else rng.uniform(4.88,6.8),
                             rng.uniform(-.45,.45),-.072)
                    if abs(q[0])>4.18 and q[2]>-.99:
                        grass.append(q+[rng.uniform(.23,.66)])
                if j%5==1:continue
                for k in range(3):
                    q=locate((2.99 if reverse else 3.48)+rng.uniform(-.14,.42),rng.uniform(-.5,.5),0.)
                    h=floor.height(p)+.42 if reverse else 1.556+(p[1]-47.48)*.003
                    q[2]=max(q[2],h-start[2])+rng.uniform(-.10,.14)
                    rocks.append(q+[rng.uniform(.17,.48)])
                if abs(j)<11:
                    q=locate(3.26 if reverse else 3.77,0,0.)
                    if abs(q[0])>2.66:
                        plank.append(q)
        data[key]=dict(start=start,finish=finish,near=near,far=far,
                       water=water,grass=grass,rocks=rocks,plank=plank)
        print(k,start,finish,near,far)
    # От обочины на мельничный мост. Нормаль к оси вдоль дышла воза.
    line=LineString([(-307.4,28.8),(-304.4,28.8),(-302.3,29.3),(-300.4,30.9),
                     (-299.05,33.2),(-298.1,36.9),(-297.5,41.6),(-297.3,48.2)])
    road=[]
    rng=np.random.default_rng(1513)
    for d in np.linspace(0,line.length,64):
        center=np.array(line.interpolate(d).coords[0])
        t=unit(np.array(line.interpolate(min(line.length,d+1.6)).coords[0])-
               line.interpolate(max(0,d-1.6)).coords[0])
        row=[]
        for x in (-1.98,-1.62,-1.03,0.,1.03,1.62,1.98):
            edge=(1.+.11*math.sin(d*1.25)+rng.uniform(-.073,.073)) if abs(x)>=1.62 else 1.
            p=center+np.array([-t[1],t[0]])*x*edge
            h=floor.height(p)+(.016 if abs(x)<1.9 else -.041)-max(0.,d-line.length+1.4)*.044
            row.append([p[0]+317.4,28.8-p[1],h-3.8])
        road.append(row)
    data['track']=road
    # Высоты двора в местной системе Blender. Шаг 0,5 м при уклоне около 6 %.
    data['yard']=[[round(floor.height(np.array([x/2-344.,56.-y/2]))-4.755,5)
                   for x in range(-72,41)] for y in range(-52,49)]
    (work/'survey.json').write_text(json.dumps(data,indent=2))



def visibility(mill):
    """Первая видимая поверхность из центра трёх соседних мест на помосте."""
    key='SM_Ziegelmuehle_LOD0'
    tri=[]
    mask=[]
    for part,(pts,_,ix) in zip(mill.batches(key),mill.triangles(key)):
        mat=mill.data['materials'][part['material']]['name']
        group=pts[ix]
        tri.append(group)
        mask.extend([mat=='MAT_Oak_Fresh']*len(ix))
    triangles=np.concatenate(tri).astype(float)
    is_wheel=np.array(mask)
    a,u,v=triangles.transpose(1,0,2)
    u,v=u-a,v-a
    for z in (-5.1,-6.60,-8.1):
        start=np.array([7.47,-.529+1.65,z])
        s=start-a
        q=np.cross(s,u)
        qv=np.sum(v*q,axis=1)
        visible=0
        for t in np.arange(24)*math.tau/24:
            for x in (1.38,2.05,2.72):
                d=np.array([x,-1.69+1.815*math.cos(t),-6.60+1.815*math.sin(t)])-start
                h=np.cross(d,v)
                det=np.sum(h*u,axis=1)
                ok=np.abs(det)>1.e-10
                det[~ok]=1.
                l=np.sum(h*s,axis=1)/det
                r=(q@d)/det
                depth=qv/det
                ok &= (l>=0.) & (r>=0.) & (l+r<=1.) & (depth>0.)
                if ok.any() and is_wheel[np.where(ok,depth,np.inf).argmin()]:
                    visible+=1
        print('Вид на колесо',z,visible,'из 72')
        assert visible>=48


def firing_yard(model):
    """Проверить в GLB глубину каналов и воздух между полками поперёк обоих навесов."""
    def local(tri,x,y,h,angle):
        a=math.radians(angle)
        c,s=math.cos(a),math.sin(a)
        return (tri-[x,h,-y]) @ np.array([[c,-s,0.],[0.,0.,1.],[-s,-c,0.]])
    def slice_hits(tri,u,z):
        # Луч по второй оси. Координата попадания из барицентрических весов.
        a,b,c=tri.transpose(1,0,2)
        b,c=b-a,c-a
        det=b[:,0]*c[:,2]-b[:,2]*c[:,0]
        ok=np.abs(det)>1.e-10
        det[~ok]=1.
        f=((u-a[:,0])*c[:,2]-(z-a[:,2])*c[:,0])/det
        g=(b[:,0]*(z-a[:,2])-b[:,2]*(u-a[:,0]))/det
        return (a[:,1]+b[:,1]*f+c[:,1]*g)[ok&(f>=0)&(g>=0)&(f+g<=1)]
    for lod in range(3):
        tri=np.concatenate([v[ix] for v,_,ix in model.triangles('SM_Ziegelhof_LOD'+str(lod))])
        oven=local(tri,5.38,.22,-.394,35)
        for x in (-1.01,1.01):
            hits=slice_hits(oven,x,.433)
            depth=hits[hits>-2.25].min()+2.06
            assert depth>3.5,(lod,x,depth)
        hits=slice_hits(oven,0.,.433)
        assert np.any((hits> -2.25)&(hits< -2.04))
        total=0
        for x,y,h,degrees,half,length,level in [(.69,5.75,-.088,-7,3.29,13.07,3.28),
                                                  (-11.64,-11.94,.97,99,2.84,18.55,3.88)]:
            rack=local(tri,x,y,h,degrees)[:,:,[1,0,2]]
            rack=rack[(rack[:,:,1].min(1)<half)&(rack[:,:,1].max(1)>-half)]
            for j in range(round(length/3.2)):
                at=(j+.5)*length/round(length/3.2)
                for k in range(3 if lod==2 else 4):
                    shelf=level-2.44+k*(.441 if lod==2 else .366)
                    def covered(z):
                        hits=slice_hits(rack,at,z)
                        return np.any(abs(hits)<half)
                    assert covered(shelf-.031),(lod,x,j,k,'нет полки')
                    assert not covered(shelf+.194),(lod,x,j,k,'нет просвета')
                    total+=1
        print('Ziegelhof LOD',lod,'оба канала открыты, просветов',total)


def export(game,work):
    out=work/'city'
    out.mkdir(exist_ok=True)
    inputs=[dict(r,status='accepted') for key in ('pfarrstieg','wachbach')
            for r in read(work/(key+'.json'))]
    fixtures={r['source']:work/Path(r['source']).name for r in inputs}
    res=prepare(game,out,inputs,{'items':[]},fixtures)
    (out/'rows.json').write_text(json.dumps(res))
    for row in res['items']:
        model=Model(out/(row['id']+'.glb'))
        print(row['id'],row['origin'],row['front'])
        if row['asset']=='Ziegelmuehle':visibility(model)
        if row['asset']=='Ziegelhof':firing_yard(model)
        if row['asset'] in ('Ziegelmuehle','Ziegelhof'):
            from roof_rays import check
            for node in model.nodes:
                if node.startswith('SM_'):
                    base=2. if row['asset']=='Ziegelhof' else None
                    count,bad=check(model,node,.04,tile_base=base)
                    print(node,'проверка крыш',count,bad)
                    assert count>0 and not bad
            continue
        if row['asset'] not in ('Weststeg','Oststeg'):continue
        origin=np.array(row['origin'])
        axes2=axes(row['front'])
        ground=Model(game/'assets/stadt.glb').floor(GROUND)
        length=np.linalg.norm(np.array(row['end'][:2])-origin[:2])
        for node in model.nodes:
            floor=model.floor(node,True)
            dif=[]
            for y in (-2.3499,length+2.3499):
                for x in np.linspace(-3.149,3.149,85):
                    p=[x,-y]
                    dif.append(floor.height(p)+origin[2]-ground.height(origin[:2]+axes2@p))
            print(node,'край, мм',round(min(dif)*1000,2),round(max(dif)*1000,2))
            assert max(map(abs,dif))<.020


if __name__=='__main__':
    work,game=[Path(s).resolve() for s in sys.argv[1:3]]
    assert not work.is_relative_to(ROOT) and not work.is_relative_to(game)
    if '--survey' in sys.argv:survey(game,work)
    else:export(game,work)
