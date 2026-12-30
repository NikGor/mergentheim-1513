"""Приёмка двух реальных GLB, включая все грани, срезы и равенство дальних уровней."""
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'materials'))
from check import Model, require, CAT


def check(path, limit):
    model = Model(path)
    body = model.data
    nodes = {n['name']:n for n in body['nodes']}
    require(not body.get('images') and not body.get('textures'),'Вложенные текстуры')
    for key,x in [('cooper',1.35),('hero_home',1.92)]:
        anchor = nodes['ANCHOR_place__'+key]
        require(np.allclose(anchor['translation'],[x,.070,.37]),key+' смещён')
    counts = [0]*3
    draws = [0]*3
    cuts = 0
    tagged = {}
    error = 0
    shared = {}
    names = {f'SM_{path.stem}_LOD{i}' for i in range(3)} | {'COL_'+path.stem}
    require({n for n,o in nodes.items() if 'mesh' in o}==names,'Пропуск либо лишний меш')
    for label in sorted(names):
        root = nodes[label]
        primitives = body['meshes'][root['mesh']]['primitives']
        if label.startswith('COL_'):
            p = primitives[0]
            xyz = model.read(p['attributes']['POSITION'])
            require(len(primitives)==1 and len(model.read(p['indices']))==36,'COL')
            require(np.allclose(xyz.min(0),[-3.78,-1.56,-12.95]) and
                    np.allclose(xyz.max(0),[3.78,5.63,0]),'Размер коллизии')
            continue
        level = int(label[-1])
        used = set()
        for p in primitives:
            keys = ('POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','TANGENT','COLOR_0')
            require(set(keys)<=set(p['attributes']),label+' потерял канал')
            arrays = [model.read(p['attributes'][k]) for k in keys]
            xyz,normal,uv,piece,tangent,wear = arrays
            require(all(np.isfinite(v).all() for v in arrays),label+' NaN')
            require(wear.shape[1]==4 and 0<=wear.min() and wear.max()<=1,label+' Wear')
            require(np.allclose((normal*tangent[:,:3]).sum(1),0,atol=.002) and
                    np.allclose(np.linalg.norm(tangent[:,:3],axis=1),1.,atol=.002),label+' TANGENT')
            ids = model.read(p['indices']).reshape(-1,3)
            mat = body['materials'][p['material']]['name']
            require(mat in CAT['materials'] and mat not in used,mat+' лишняя поверхность')
            used.add(mat)
            require((piece[ids]==piece[ids[:,0:1]]).all(),label+' интерполяция Piece внутри грани')
            u,v = piece.T
            v = 1-v
            cut = (v>=4)&(v<5)
            marked = ((v>=2)&(v<3))|cut
            valid = ((u==0)&(v==0)) | (marked & (u>=.68999)&(u<=1.23001))
            require(valid.all(),label+' диапазон Piece')
            if level==0:
                tagged[mat] = len(np.unique(u[marked]))
                cuts += int(cut[ids[:,0]].sum())
            else:
                shared[(level,mat)] = arrays+[ids]
            for i,j in [(0,1),(1,2),(2,0)]:
                def length(a):
                    return np.linalg.norm(a[ids[:,j]]-a[ids[:,i]],axis=1)
                error = max(error,float(abs(length(xyz)-length(uv)).max()))
            counts[level] += len(ids)
            draws[level] += 1
    for i,cap in enumerate((limit,3000,300)):
        require(0<counts[i]<=cap and 0<draws[i]<=[8,5,3][i],'Бюджет LOD'+str(i))
    require(tagged.get('MAT_Oak_Old',0)>100 and tagged.get('MAT_Tile',0)>100 and cuts>20,'Потеря тона')
    require(error<.00003,f'Метрическая ошибка {error}')
    print(path.stem,counts,draws,'cuts',cuts,'tones',tagged,'UV',error)
    return shared


def main(folder):
    a,b = [check(folder/f"Ochsengasse{k}.glb",k*1000) for k in (15,45)]
    require(a.keys()==b.keys(),'Дальние материалы')
    for key,values in a.items():
        require(all(np.array_equal(v,w) for v,w in zip(values,b[key])),str(key)+' разные LOD')
    cams = json.loads((folder/'cameras.json').read_text())
    require(set(cams)=={'Street','Step','Joint','Yard'},'Список камер')
    print('PASS GLB')


if __name__=='__main__':
    main(Path(sys.argv[1]))
