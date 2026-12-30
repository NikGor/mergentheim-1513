"""Замеры повторно открытых деталей. При регрессии не отдавать сцену."""
import math
import sys
import numpy as np

sys.dont_write_bytecode=True
from cuts import load
import scheme as s
import placement

TOL=2e-5


def bounds(item):
    return item["v"].min(0),item["v"].max(0)


def height(item,x,y):
    """Все пересечения вертикали с треугольниками. Дубликаты на стыках убираем."""
    tri=item["v"][item["t"]]
    a,b,c=tri.transpose(1,0,2)
    u,v=b-a,c-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    active=np.abs(det)>1e-10
    ix,iy=x-a[:,0],y-a[:,1]
    d=np.where(active,det,1)
    t=(ix*v[:,1]-iy*v[:,0])/d
    l=(iy*u[:,0]-ix*u[:,1])/d
    keep=active&(t>=-1e-7)&(l>=-1e-7)&(t+l<=1+1e-7)
    return np.unique(np.round((a[:,2]+t*u[:,2]+l*v[:,2])[keep],6))


def overlap(A,B):
    """Величины общего интервала по осям. Только для заведомо прямоугольных блоков."""
    lo,hi=bounds(A)
    m,M=bounds(B)
    return np.minimum(M,hi)-np.maximum(m,lo)


def rotation(angle):
    a=math.radians(angle)
    return np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])


def move_yz(points,pivot,angle):
    """Подъём вокруг X на отрицательный угол. Проекция в координатах Y,Z."""
    return (np.asarray(points)-pivot)@rotation(angle)+pivot


def axis(db,key):
    lo,hi=bounds(db[key])
    return ((lo+hi)/2)[1:]


def check(db):
    lower=lambda k:bounds(db[k])[0]
    upper=lambda k:bounds(db[k])[1]
    h=axis(db,"pivot_1")
    assert np.allclose(h,s.AXIS[1:])
    moving=np.concatenate([p["v"] for p in db.values() if p["id"]==8])
    angles=np.arange(0,90.01,.05)
    y,z=(moving[:,1:]-h).T
    yc=h[0]+y*np.cos(np.deg2rad(angles[:,None]))+z*np.sin(np.deg2rad(angles[:,None]))
    wall=-yc.max()
    edge=yc.min()-upper("plank_2_15")[1]
    gap=-upper("moving_plank_17")[1]
    assert wall>0 and edge>0 and 0<gap<.02
    print(f"01,02,21,26 · {len(angles)} поз. мин. до стены {1000*wall:.1f} мм, до настила {1000*edge:.1f}, щель у пяты {1000*gap:.1f}")
    for d in (-1,1):
        assert min(overlap(db["heel_stone_"+str(d)],db["blade_"+str(2+d*2)]))<0
        assert min(overlap(db["pivot_"+str(d)],db["bearing_"+str(d)]))>=-TOL
        assert not any(min(overlap(db["pivot_"+str(d)],db[f"blade_{k}"]))>0 for k in range(5))
        for k in (-1,1):
            assert min(overlap(db[f"sheave_axle_{d}"],db[f"sheave_arm_{d}_{k}"]))>0
    drum=axis(db,"drum")
    handle=max(np.linalg.norm(db[f"lever_{j}"]["v"][:,1:]-drum,axis=1).max() for j in (0,1))
    free=drum[1]-upper("landing")[2]-handle
    assert free>.12
    a,b=db["chain_1"]["v"].reshape((2,-1,3)).mean(axis=1)[:,1:]
    c=axis(db,"sheave_1")
    assert abs(np.linalg.norm(b-c)-.264)<TOL and abs((b-a)@(b-c))<TOL
    assert abs(upper("return_chain_1")[2]-.034-.034-upper("drum")[2])<TOL
    def chain_length(theta):
        d=move_yz(a,h,theta)-c
        t=np.arctan2(d[1],d[0])-np.arccos(.264/np.linalg.norm(d))
        return np.sqrt(d@d-.264**2)+(t+1.5*np.pi)*.264
    l=chain_length(0)-chain_length(90)
    print(f"03–05,27 · до пола {free*1000:.1f} мм. Касательная R264, выбрать по {l:.3f} м, {l/(2*np.pi*.294):.2f} об. в один слой")
    clearance=lower("door_1")[1]-upper("jamb_0_1")[1]-.02
    assert clearance>TOL and np.isclose(upper("door_1")[1]-lower("door_1")[1],1.632)
    print(f"06–07 · под заполнением {lower('fan')[2]:.3f} м, ось за косяком на {1000*(clearance+.02):.1f} мм")
    supports=[]
    for i in range(3):
        for j in range(9):
            for d in (0,1):
                dx,dy,dz=overlap(db[f"watch_beam_{i}_{j}"],db[f"ledger_{i}_{d}"])
                assert abs(dz)<TOL and dy>.21
                supports.append(dx)
    assert min(supports)>.30
    print(f"08 · {len(supports)} площадки, опирание от {min(supports)*1000:.1f} мм")
    for j in range(23):
        for k in (0,1):
            assert min(overlap(db[f"joist_{j:02}"],db[f"crosswall_{k}"]))<0
            assert abs(overlap(db[f"eave_{j:02}_{k}"],db[f"rafter_{j:02}_{k}"])[0])<TOL
    for i,x in enumerate(s.GARDEROBES):
        for j,side in enumerate((-1,1)):
            for y in (-1.54,-.84,-.01):
                u=x+side*.805
                assert abs(height(db[f"hood_top_{i}"],u,y).min()-height(db[f"hood_side_{i}_{j}"],u,y).max())<TOL
            for key,part in db.items():
                if key.startswith(("slit_socket","slit_back","beam_wall_0","slit_head")):
                    assert min(overlap(part,db[f"corbel_{i}_{j}"]))<TOL
    for j in range(5):
        for d in (-1,1):
            assert min(overlap(db[f"strut_{j}_{d}"],db[f"post_{j}"]))<TOL
    apex=[k for k,q in db.items() if q["id"]==20 and len(height(q,.01,5.81)) and
          height(q,.01,5.81).min()<25.78<height(q,.01,5.81).max()]
    assert apex==["spire_ridge"],apex
    print("09–14 · 46 боковых сопряжений, 4 гнезда, 12 вертикалей у крышек, 10 подкосов. В вершине",*apex)
    print("15–16 · зазор до щипцов и свесы прогона, м",round(lower("rafter_00_0")[0]-upper("gable_0")[0],4),
          round(lower("gable_1")[0]-upper("rafter_22_0")[0],4), round(lower("post_0")[0]-lower("summer_0")[0],4))
    for k in (-.85,.85):
        assert abs(height(db["ramp"],k,-31)[-1]-s.APPROACH)<TOL
        assert abs(height(db["ramp"],k,-17.8)[-1])<TOL
    print("17 · обе колеи на входе",s.APPROACH,"и на выходе 0. Примыкание поверхности проверяет проход в движке")
    for x,y in ((6,16),(6,35),(-5,25)):
        assert not height(db["moat"],x,y).size
    a,b=[height(db["island"],6,y)[-1] for y in (16,35)]
    print(f"18–19 · падение двора {a-b:.3f} м / 19 м, воды под ним нет")
    assert a>b
    assert np.isclose(upper("east_path")[2],s.EAST_Z)
    assert np.isclose(db["east_path"]["v"][5,2],s.FOOT_END)
    for i,key in enumerate(("schlossmauer","schlossmauer-ost-sued","schlossmauer-stadt","schlosswehrgang")):
        path=placement.wall(db,i)
        assert np.allclose(path,s.BY_ID[key],rtol=0,atol=.00002),key
    assert not any(k.startswith("enceinte_4") for k in db)
    print("20,22–25 · мосток в уровне берегов, 4 оси L60, дубликат городской стены исключён. Сезонная вода и доступ на верх — допущения.")


if __name__=="__main__":
    check(load(sys.argv[1]))
