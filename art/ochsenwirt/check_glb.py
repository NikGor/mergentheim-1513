"""Проверка двоичных массивов GLB после объединения статики."""
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'materials'))
from check import Model,CAT,require
from exterior import OX_UV


def inspect(path):
    model = Model(path)
    data = model.data
    require(not data.get('images') and not data.get('textures'),'Вложенная текстура')
    names = {node['name'] for node in data['nodes']}
    require({'COL_Ochsenwirt','ANCHOR_place__tavern_ox'}<=names,'Нет якоря или COL')
    tris,draws = [0]*3,[0]*3
    mats = [set() for _ in range(3)]
    visual = []
    error = 0.
    cuts = tones = 0
    for node in data['nodes']:
        name = node['name']
        if 'mesh' not in node:
            if name.startswith('ANCHOR'):
                require(np.allclose(node['translation'],[1.16,.035,.1]),'Порог сместился')
            continue
        col = name=='COL_Ochsenwirt'
        require(col or name.startswith('SM_Ochsenwirt_'),'Посторонняя сетка '+name)
        for primitive in data['meshes'][node['mesh']]['primitives']:
            attrs = primitive['attributes']
            for key in ('POSITION','NORMAL','TEXCOORD_0','TANGENT','COLOR_0'):
                require(key in attrs,name+' нет '+key)
            xyz,n,uv,t,c = [model.read(attrs[k]) for k in ('POSITION','NORMAL','TEXCOORD_0','TANGENT','COLOR_0')]
            require(c.shape==(len(xyz),4) and c.min()>=0 and c.max()<=1,name+' Wear')
            require(np.all(np.abs((n*t[:,:3]).sum(1))<.002) and
                    np.allclose(np.linalg.norm(t[:,:3],axis=1),1.,atol=.002) and
                    np.allclose(np.abs(t[:,3]),1.,atol=.001),name+' TANGENT')
            ids = model.read(primitive['indices']).reshape(-1,3)
            mat = data['materials'][primitive['material']]['name'] if not col else ''
            if not col:
                require('TEXCOORD_1' in attrs,name+' нет Piece')
                piece = model.read(attrs['TEXCOORD_1'])
                paired = piece[:,1]<0
                if paired.any():
                    tag = 1-piece[paired,1]
                    require(np.logical_or((tag>=2)&(tag<3),(tag>=4)&(tag<5)).all(),name+' ось Piece')
                    require(np.logical_and(piece[paired,0]>=.69,piece[paired,0]<=1.23).all(),'Тон Piece')
                    if name.endswith('LOD0') and mat=='MAT_Oak_Old':
                        tones = len(np.unique(piece[paired,0]))
                        cuts = int((tag>=4).sum())
                        # У наружной кромки каждого уличного отлива U идёт вдоль X.
                        for h,z,count in ((.92,.132,2),(3.91,.372,3)):
                            # Верхняя плоскость с уклоном 31 мм на 212 мм.
                            top = ((xyz[:,2]>=z-.2121) & (xyz[:,2]<=z+.0001) &
                                   (xyz[:,1]>=h+.0269) & (xyz[:,1]<=h+.0581) &
                                   (n[:,1]>.98) & (n[:,2]>.14) & (n[:,2]<.15))
                            require(top[ids].all(1).sum()==2*count and
                                    np.all(np.abs(t[top,0])>.999), 'Волокно отлива')
                require(np.ptp(piece[ids],axis=1).max()<.00001,'Градиент Piece внутри треугольника')
            if mat=='MAT_Sign':
                ox = uv[:,1] < .5
                require(name.endswith('LOD0') and ox[ids].all(1).sum()==4,'Две стороны вывески')
                patches = uv[~ox]*4
                tile = np.floor(patches)
                sub = (patches-tile)*512
                require(set(tile[:,0]+4*tile[:,1])=={8,9} and sub.min()>=16 and sub.max()<=496,
                        'Ячейки износа')
                for side in (-1,1):
                    face = (n[:,0]*side>.99)&ox
                    require(face.sum()==4 and np.allclose(xyz[face,0],1.90+.0255*side),'Слой краски')
                    for (x,y,z),(u,v) in zip(xyz[face],uv[face]):
                        corner = (1 if (1.070-z)*side>0 else 0) if y<2.625 else (2 if (1.070-z)*side>0 else 3)
                        require(np.allclose([u,1-v],OX_UV[corner]),'Поворот росписи или UV за пределом ячейки')
            for i,j in ([] if mat=='MAT_Sign' else [(0,1),(1,2),(2,0)]):
                def distance(a):
                    return np.linalg.norm(a[ids[:,i]]-a[ids[:,j]],axis=1)
                error = max(error,float(abs(distance(xyz)-distance(uv)).max()))
            if col:
                require(len(ids)==12 and np.allclose(xyz.min(0),[-3.62,-1.55,-11.86]) and
                        np.allclose(xyz.max(0),[3.62,5.78,0]),'Размер коллизии')
                continue
            require(mat in CAT['materials'],'Материал '+mat)
            level = int(name[-1])
            tris[level] += len(ids)
            draws[level] += 1
            mats[level].add(mat)
            if not level:
                visual.append(c)
    require('MAT_Sign' in mats[0], 'Вол отсутствует')
    require(tones>95 and cuts>45,'Нет торцов или тона')
    print('Piece, оттенков дуба',tones,'вершин торца',cuts)
    require(error<.00003,f'UV не в метрах: отклонение {error}')
    for i,(cap,slots) in enumerate([(15000,8),(3000,5),(450,3)]):
        require(0<tris[i]<=cap and 0<len(mats[i])<=slots,'Бюджет LOD'+str(i))
        require(draws[i]==len(mats[i]),'Не объединена статика LOD'+str(i))
    require((np.ptp(np.concatenate(visual),axis=0)>.03).all(),'Потерян канал Wear')
    print(f'PASS GLB: треугольники {tris}, материалы {[len(x) for x in mats]}, поверхности {draws}, UV Δ {error:.8f} м')


if __name__=='__main__':
    inspect(Path(sys.argv[1]))
