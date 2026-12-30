"""Подсыпки серого макета, привязка запора и второй слой UV из настоящих GLB."""
from pathlib import Path
import sys
import json
import numpy as np
from shapely import LineString,Polygon,MultiPoint
from layout import ROOT,HERE,GATE,PIVOT,HEAD,map_to_site
from delivery import rows,ASSETS
from site_data import line,hadertor_bend
sys.path.insert(0,str(ROOT/'tools/stadtaufbau'))
from geometry import Model


def north_gate():
    """Проверить обновлённый контур L60, даже если в Stadt.glb ещё старая башня."""
    plan=json.loads((ROOT/'art/stadtbefestigung/construction/towers.json').read_text())
    gate=next(t for t in plan['gates'] if t['id']=='hadertor')
    outer=Polygon([map_to_site('H',p) for p in gate['outline']])
    assert outer.hausdorff_distance(Polygon(line('H','hadertor')))<.001
    a,b=[np.array(map_to_site('H',gate[n])) for n in ('city','field')]
    along=(b-a)/np.linalg.norm(b-a)
    across=np.array([along[1],-along[0]])
    sides=[LineString([a+d*across,b+d*across]) for d in (-gate['width']/2,gate['width']/2)]
    wall=[outer.intersection(s) for s in sides]
    assert min(s.length for s in wall)>6.99
    path,_=hadertor_bend()
    # До первой касательной идём вдоль ворот. Дуга начинается, когда задняя
    # кромка кузова уже снаружи. Проверяем край габарита шириной 2,06 м.
    axis=LineString([a-along,path[1]])
    clear=min(s.distance(axis) for s in wall)-1.03
    after=(path[1]-b)@along-.67
    print('Hadertor, до косяка и от задка до выезда при начале поворота, м',
          np.round([clear,after],4))
    assert clear>.51 and after>1.


def inspect(dest):
    north_gate()
    base=Model(ROOT/'game/assets/stadt.glb')
    entries=list(rows())
    assert json.loads((HERE/'city.json').read_text())==entries
    masks={key:[Polygon(q) for q in entry.get('approaches',[])] for key,entry in zip(ASSETS,entries)}
    totals=dict.fromkeys(ASSETS,0)
    for vertices,_,faces in base.triangles('Approaches'):
        # Старые въезды состоят из пар треугольников верха с тремя боковыми стенками.
        for start in range(0,len(faces),8):
            box=MultiPoint(vertices[faces[start:start+8]].reshape(-1,3)[:,[0,2]]).convex_hull
            touching=[(k,p) for k,polys in masks.items() for p in polys if p.intersects(box)]
            if touching:
                assert len(touching)==1 and touching[0][1].covers(box),box.bounds
                totals[touching[0][0]]+=1
    print('Удаляемые подсыпки, целиком',totals)
    assert list(totals.values())==[2,3,2,2,2,0]
    gate=Polygon(line('T','thorhaeuslein'))
    error=gate.hausdorff_distance(Polygon([(-2.72,GATE),(2.72,GATE),(2.72,GATE+5.44),(-2.72,GATE+5.44)]))
    assert error<.002,error
    print('Запор к пятну L70, мм',round(1000*error,3))
    for k,row in zip(ASSETS,entries):
        model=Model(dest/(k+'.glb'))
        assert len(model.nodes)==4,(k,model.nodes.keys())
        if k=='G':
            for name in ('COL_'+row['asset'],'SM_'+row['asset']+'_LOD0'):
                pts=model.points(name)
                # Ниже перемычки, только в полосе створок.
                inside=pts[(pts[:,2]<-.056)&(pts[:,2]>-1.6)&(pts[:,1]>-.03)&(pts[:,1]<3.358),0]
                gap=inside[inside>0].min()-inside[inside<0].max()
                assert abs(gap-2*(PIVOT-HEAD))<.00001
                print(name,'проезд до заклёпок, м',round(float(gap),4))
        for lod in range(3):
            name=f"SM_{row['asset']}_LOD{lod}"
            count=0
            tones=[]
            for batch in model.batches(name):
                attr=batch['attributes']
                mat=model.data['materials'][batch['material']]['name']
                if mat in ('MAT_Sign','MAT_Foliage'):
                    uv=model.array(attr['TEXCOORD_0'])
                    slots=(uv*4).astype(int)@[1,4]
                    expected={12,13} if mat=='MAT_Foliage' else {13 if k=='T' else 14}
                    assert set(slots)<=expected and lod==0
                    faces=model.array(batch['indices']).reshape(-1,3)
                    assert not np.ptp(slots[faces],axis=1).any()
                piece=model.array(attr['TEXCOORD_1'])
                u,v=piece[:,0],1-piece[:,1]
                flag=((v>=2)&(v<3))|((v>=4)&(v<5))
                assert ((flag&(u>.689)&(u<1.231))|((v==0)&(u==0))).all()
                tones.extend(u[flag])
                count+=len(model.array(batch['indices']))//3
            if lod==0:
                assert len(set(tones))>10
            print(k,lod,count,'треугольников, оттенков',len(set(tones)))


if __name__=='__main__':
    inspect(Path(sys.argv[1]))
