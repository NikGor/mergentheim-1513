"""Сверка городской стороны Mühlwehrtor с принятой сборкой в координатах GLB."""
from collections import Counter

import numpy as np
from shapely import polygons, union_all


def heights(lod,old):
    levels=(6.85,10.10,13.35,16.60,20.06) if old else (6.85,8.90,10.95,13.,15.36)
    marks=[]
    for base,cap in zip(levels,levels[1:]):
        if lod==2:
            marks.extend((base,base+.25,base+1.23,base+1.37))
        else:
            rail=min(base+1.17,cap-1.11)
            marks.extend((base,base+.22,rail,rail+.14,rail+.71,rail+.83,cap-.16))
    marks.append(levels[-1])
    return marks


def outline(model,lod,old):
    """Совмещаем отметки обвязок, ригелей и надоконников. Ширину не масштабируем."""
    key='SM_Muehlwehrtor_LOD'+str(lod)
    marks,target=heights(lod,old),heights(lod,False)
    faces=[]
    for part,(v,n,f) in zip(model.batches(key),model.triangles(key)):
        if model.data['materials'][part['material']]['name']!='MAT_Oak_Old':continue
        t=v[f]
        face=np.all(abs(t[:,:,2]-(.024 if lod==2 else -.02))<.0001,axis=1)
        front=np.all(n[f][:,:,2]>.999,axis=1)
        selected=t[face&front&(t[:,:,1].min(axis=1)>6.849),:,:2].copy()
        selected[:,:,1]=np.interp(selected[:,:,1],marks,target)
        faces.extend(polygons(selected))
    return union_all(faces,grid_size=.0001)


def compare(previous,current):
    key='COL_Muehlwehrtor'
    a,c=[m.points(key).copy() for m in (previous,current)]
    transition=np.isclose(a[:,1].max(),20.2) and np.isclose(c[:,1].max(),15.5)
    if transition:
        # Единственное изменение COL башни по листу 66 — высота карниза.
        a[:,1]=np.minimum(a[:,1],15.5)
    assert np.allclose(a,c),key
    for lod in range(3):
        key='SM_Muehlwehrtor_LOD'+str(lod)

        def back(model):
            v=np.concatenate([v[f] for v,_,f in model.triangles(key)])
            t=v[v[:,:,2].min(axis=1)>-1.6]
            if transition:t=t[t[:,:,1].max(axis=1)<=6.8501]
            return Counter(tuple(sorted(tuple(x) for x in tri)) for tri in np.rint(t*1000).astype(int))

        before,after=back(previous),back(current)
        assert before and before==after,key
        print(key,'rear triangles',sum(before.values()),'unchanged')
        if transition:
            left,right=outline(previous,lod,True),outline(current,lod,False)
            # У длинной стойки кромка гуляет до 3,5 мм (mesh.Batch.box).
            error=left.hausdorff_distance(right)
            print(key,'timber outline',error)
            assert left.area>8. and error<=.004,key
