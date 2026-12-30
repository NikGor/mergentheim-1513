"""Два подъёма на камень вместо одного скачка к метке в воздухе."""
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import Model, facade, resolve
from stadtaufbau.geometry import axes


def require(ok, message):
    if not ok:
        raise ValueError(message)


def top(x,y,tri):
    a,b,c = tri.transpose(1,0,2)
    u,v = b-a,c-a
    dx,dz = x-a[:,0],-y-a[:,2]
    d = u[:,0]*v[:,2]-v[:,0]*u[:,2]
    with np.errstate(divide='ignore',invalid='ignore'):
        m = (dx*v[:,2]-dz*v[:,0])/d
        n = (dz*u[:,0]-dx*u[:,2])/d
        z = a[:,1]+m*u[:,1]+n*v[:,1]
        good = (m>=0)&(n>=0)&(m+n<=1)&(z<.3)
    require(np.any(good),f'Ступень не накрывает точку {x}, {y}')
    return np.max(z[good])


def survey(folder):
    city = Model(ROOT/'game/assets/stadt.glb')
    slope = city.floor('SM_Boden_Stadt')
    for row in json.loads((HERE/'variants.json').read_text()):
        asset = row['asset']
        path = folder/(asset+'.glb')
        house = Model(path)
        spec = json.loads(house.nodes['COL_'+asset]['extras']['plot'])
        _,names,anchors = resolve(row,city,{})
        require(set(anchors)==set(row['anchors']),'Ключевые места')
        start,front = facade(city,names[0],row['street'],spec)
        axis = axes(front)
        def plan(x,y):
            return start[:2]+axis @ [x,-y]
        require(np.linalg.norm(plan(-3.78,6.565)-[-107.752,66.955])<.025,'Ворота во двор')
        nodes = {n['name']:n for n in house.data['nodes']}
        body = house.data['meshes'][nodes['SM_'+asset+'_LOD0']['mesh']]
        materials = {house.data['materials'][p['material']]['name']:p for p in body['primitives']}
        p = materials['MAT_Iron']
        x,z,y = house.array(p['attributes']['POSITION']).T
        gate = (y<-4.75)&(y>-8.4)
        require(np.any(gate&(x<-3.83)) and not np.any(gate&(x>3.83)),'Железо на другой стене')
        p = materials['MAT_Rubble']
        tri = house.array(p['attributes']['POSITION'])[house.array(p['indices']).reshape(-1,3)]
        for anchor in anchors:
            x,z,y = nodes[anchor]['translation']
            require(abs(z-top(x,-y,tri))<.007,'Якорь над камнем')
            require(0<z+start[2]-slope.height(plan(x,-y))<=.09,'Метка у порога')
        gaps = []
        for x in np.linspace(1.09,2.14,17):
            low = top(x,-.37,tri)
            high = top(x,-.11,tri)
            gaps.append((low+start[2]-slope.height(plan(x,-.62)),high-low))
        print(asset,'ступени, мм',np.round(np.min(gaps,0)*1000,1),np.round(np.max(gaps,0)*1000,1))
        require(np.max(gaps)<=.09 and np.min(gaps)>0,'Порог выше 90 мм')


if __name__=='__main__':
    survey(Path(sys.argv[1]))
