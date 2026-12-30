"""Экспорт в отдельный проект по тем же строкам, которыми пользуется сборщик города."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import numpy as np
from delivery import rows
from layout import ROOT,HERE,SITES,GATE,EXIT_Z,GATE_Z,L,D,BRIDGES,ramp,site_to_map,map_to_site
from site_data import hadertor_bend
sys.path.insert(0,str(ROOT/'tools'))
from export_to_game import export,check_glb


def context(dest,items,upper):
    """Фрагменты серого макета только для пробы. Порядок треугольников Godot."""
    sys.path.insert(0,str(ROOT/'tools/stadtaufbau'))
    from geometry import Model,trim_ground
    from shapely import Polygon
    town=Model(ROOT/'game/assets/stadt.glb')
    for k,row in items.items():
        if k=='G':
            continue
        x,z,h=row['origin']
        angle=np.radians(SITES[k][2])
        c,s=np.cos(angle),np.sin(angle)
        row['ground']=[]
        row['angle']=SITES[k][2]-90
        with (dest/(k+'.dat')).open('wb') as f:
            for name in ['SM_Boden_Stadt','SM_'+('st-wolfgang' if k=='T' else BRIDGES[k].gate)]:
                pos,matrix=town.pose(name)
                for (points,n,faces),batch in zip(town.triangles(name),town.batches(name)):
                    points=points.astype(float)
                    if k=='O' and upper and name=='SM_Boden_Stadt':
                        assert np.allclose(pos,0) and np.allclose(matrix,np.eye(2))
                        points,n,faces=trim_ground(points,n,faces,Polygon(upper['cut']),{})
                        row['cover']=upper['asset']
                    xy=points[:,[0,2]]@matrix.T+pos[:2]-[x,z]
                    points[:,[0,2]]=xy@np.array([[s,-c],[c,s]])
                    points[:,1]+=pos[2]-h
                    tris=points[faces[:,::-1]]
                    # Для широкого угла оставить и дальний берег. Кадры со стены смотрят через 380 м.
                    limit=575 if k=='T' else 285
                    keep=(np.abs(tris[:,:,0]).min(1)<limit)&(np.abs(tris[:,:,2]+row['length']/2).min(1)<limit)
                    mat=town.data['materials'][batch['material']]['name']
                    tris=tris[keep].astype('<f4')
                    row['ground'].append([mat,len(tris)*3])
                    f.write(tris.tobytes())


def prepare(dest):
    if not dest.is_dir():
        dest.mkdir(parents=True)
    tag=dest/'.bridge-test'
    if any(dest.iterdir()) and not tag.is_file():
        raise FileExistsError('Нужен новый каталог для испытания мостов')
    if dest.is_relative_to(ROOT):
        raise ValueError('Рабочая папка должна находиться вне репозитория')
    tag.touch()
    light=ROOT/'art/light'
    if not (dest/'materials').is_dir():
        (dest/'project.godot').write_text((light/'preview.cfg').read_text().replace('run/main_scene="res://probe.tscn"',''))
        with (dest/'project.godot').open('a') as f:
            f.write('\n[physics]\n3d/physics_engine="GodotPhysics3D"\n')
        subprocess.run([ROOT/'art/materials/run.sh','install',dest],check=True)
    for name in ['day.tscn','summer.tres']:
        shutil.copy(light/name,dest/name)
    if (HERE/'probe.gd').is_file():
        shutil.copy(HERE/'probe.gd',dest/'probe.gd')


def main():
    src=Path(sys.argv[1]).resolve()
    dest=Path(sys.argv[2]).resolve()
    prepare(dest)
    if '--prepare' in sys.argv:
        return
    def fixture(blend,entry,key,kind):
        target=dest/(key+'.glb')
        if '--reuse' in sys.argv and target.exists() and target.stat().st_mtime>blend.stat().st_mtime:
            check_glb(target,terrain=kind=='terrain')
        else:
            export(blend,target,dict(asset=key,scene=entry,kind=kind,city=True,anchors=[],freeze=True))
    upper=None
    if '--upper' in sys.argv:
        upper=json.loads((ROOT/'art/strassen/upper.json').read_text())
        fixture(ROOT/upper['blend'],upper['scene'],upper['asset'],'terrain')
    carts=[]
    if '--wagon' in sys.argv:
        for name in ('Wagon','Leiter'):
            fixture(ROOT/'art/geraete/Geraete.blend','00_Props',name,'prop')
            carts.append(name)
    items={}
    for k,row in zip([*BRIDGES,'T','G'],rows()):
        if '--timber' in sys.argv and k in ('T','G'):
            continue
        spec=dict(asset=row['asset'],scene=row['scene'],kind=row['kind'],freeze=True,city=True,anchors=[])
        if '--reuse' not in sys.argv or not (dest/(k+'.glb')).is_file():
            export(src,dest/(k+'.glb'),spec)
        else:
            check_glb(dest/(k+'.glb'))
        items[k]=row
        if k=='G':
            continue
        a,_,z,_=ramp(k,False)
        _,b,_,h=ramp(k,True)
        d=SITES[k][5]
        if k=='T':
            b=GATE+5.44
            h=EXIT_Z
        row.update(near=[a,z],far=[b,h],length=d,rise=BRIDGES[k].rise if k!='T' else 0,
                   half=BRIDGES[k].half if k!='T' else 1.425)
    points,_=hadertor_bend()
    context(dest,items,upper)
    (dest/'sites.json').write_text(json.dumps(dict(items=items,curve=points.tolist(),carts=carts)))
    print('Проверено',len(items),'GLB')


if __name__=='__main__':
    main()
