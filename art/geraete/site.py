"""Чтение сохранённых проездов и сравнение с трассой SVG. Макет не изменяется."""
from pathlib import Path
import math
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1])]
from art.stadtmodell.plan import read_plan
from spec import WIDTH, RIDGE, HUB


def site():
    scene=bpy.context.scene
    graph=bpy.context.evaluated_depsgraph_get()
    plan=read_plan()
    data={e['id']:e for layer in plan.values() for e in layer if e['id']}
    probes=0
    for name in ('hadertor','oberes-tor','muehlwehrtor','burggassentor','schlosstor'):
        ob=scene.objects['SM_'+name]
        axis_x=ob['passage_axis']=='X'
        across=1 if axis_x else 0
        # До боковой грани от оси по реальной геометрии портала.
        limits=[]
        for sign in (-1,1):
            d=(0,sign,0) if axis_x else (sign,0,0)
            hit,point,_,_=ob.ray_cast((0,0,.62),d)
            assert hit
            limits.append(abs(point[across]))
        gap=min(limits)-WIDTH/2
        depth=ob.dimensions[1-across]
        hits=[]
        for side in (-WIDTH/2,-HUB,0,HUB,WIDTH/2):
            for height in (.59,.62,1.24,1.341,RIDGE):
                a,b=[ob.matrix_world@Vector((-y,side,height) if axis_x else (side,y,height))
                     for y in (-depth/2-.02,depth/2+.02)]
                yes,_,_,_,other,_=scene.ray_cast(graph,a,(b-a).normalized(),distance=(b-a).length)
                probes+=1
                if yes:
                    hits.append(other.name)
        print(name,'width',round(sum(limits),4),'depth',round(depth,4),'side',round(gap,4),'hits',hits)
        assert not hits and gap>0
        if name=='hadertor':
            # Первое звено пути за стеной не обязано проходить по оси портала.
            from art.bruecken.layout import D, CLEAR, site_to_map
            from turn import run
            local=ob.matrix_world.inverted()
            a=np.array(site_to_map('H',0,0))
            b=np.array(site_to_map('H',0,D))
            d=ob.matrix_world.to_3x3()@Vector((0,1,0))
            position=dict(gate=[ob.location.x,-ob.location.y],forward=[d.x,-d.y],depth=depth,
                          steg=list(a),along=list((b-a)/D),run=D)
            run(position)
            print('Tauber sample side', CLEAR-WIDTH/2)
            out=Path(sys.argv[sys.argv.index('--')+1])
            (out/'site.json').write_text(json.dumps(position))
            a,b=[local@Vector((x,-z,ob.location.z)) for x,z in data['weg-nord']['subs'][0][0][:2]]
            dy,dx=b.y-a.y,b.x-a.x
            slope=dx/dy
            for y in (0,depth/2):
                deviation=a.x+(y-a.y)*slope
                remain=min(limits)-abs(deviation)-WIDTH/2*math.hypot(1,slope)
                print('weg-nord, y, lateral deviation, remaining side',*[round(q,3) for q in (y,deviation,remain)])
    print('gate rays',probes)
    road=scene.objects['SM_tauberbruecke']
    pts=np.array([v.co for v in road.data.vertices])
    vwidth=np.ptp(pts[:,1])
    local=road.matrix_world.inverted()
    footprint=[local@Vector((x,-z,road.location.z)) for x,z in data['tauberbruecke']['subs'][0][0]]
    print('Tauber, deck and SVG',round(vwidth,4),round(np.ptp([p.y for p in footprint]),4),
          'side',round((vwidth-WIDTH)/2,4))
    # Ширина улицы по фасадам в пяти точках Ochsengasse и рынок.
    sys.path.insert(0,str(HERE.parent/'strassen'))
    if (HERE.parent/'strassen'/'layout.py').is_file():
        import layout
        from spec import DECKS,BANK,THICK,CHANNEL,FALL
        from water import HALF,CHEEK,BOARD,DEPTH,datum
        assert np.allclose((CHANNEL,BANK,THICK,FALL),(2*HALF,CHEEK,BOARD,datum(71)-datum(70)))
        for x,z in layout.AXIS:
            n,s=layout.at(layout.NORTH,x),layout.at(layout.SOUTH,x)
            print('Ochsengasse X,Z, northern, southern margins',x,z,round(z-n-WIDTH/2,3),round(s-z-WIDTH/2,3))
        print('market crossings',layout.CROSSINGS,'clear',round(DEPTH-THICK,4))
        for spans in layout.CROSSINGS.values():
            assert all(any(abs(b-a-width)<.001 for width in DECKS) for a,b in spans)


site()
