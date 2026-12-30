"""Публикация аналитической сцены и данных для автономной страницы разбора."""
import sys
import json
from pathlib import Path

import bpy
from mathutils import Vector as V, geometry

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import read, measure
from verify import studies, validate
from skeleton import (PALETTE, GROUPS, FRONT, REAR, DECK, ROOF, BOND, FOOT, PATCH, OPEN,
                      HEART, WATER, FRAME, ACCESS)


def displacement(label, index):
    """Одни и те же направления разборки для страницы и коллекций Blender."""
    shifts = {
        'Tower': {1:(-9,-3,1),3:(3,3,1),4:(-5,0,.8),5:(-10,-4,.8),7:(-7,-3,1.3),
                  8:(11,0,2.1),9:(11,0,2.1),10:(2,2,4.6),11:(-5,2,6)},
        'Gate': {1:(-12,-3,1),3:(2,3,1),4:(-7,0,.8),5:(-13,-4,.8),6:(-4,-6,1),
                 7:(3,-6,1.3),8:(15,0,2.1),9:(15,0,2.1),10:(2,2,4.6),11:(-7,2,6)},
        'Wall': {1:(-6,-3,0),3:(4,3,.4),5:(-6,-5,1.1),9:(5,-2,2.5),13:(-7,-4.5,1.25)},
        'Seam': {1:(-2,-1.7,0),2:(-2,0,0),3:(-2,1.7,0),4:(0,0,.25),13:(2,0,0)}
    }
    if label.startswith('Trial') and index==ACCESS:
        return (6,-3,1)
    item = label.removeprefix('Trial')
    scale = dict(South=.16,North=.16,Sluice=.36,Corner=.44,Wall=.75,Seam=.55).get(item,1)
    return shifts.get(item,{}).get(index,tuple(x*scale for x in GROUPS[index][1]))


def observed(src,layout):
    """Фрагменты как они есть. Каждое тело принадлежит ровно одному узлу."""
    result = dict(TrialWall=src['wall'],TrialTower=src['tower'],
                  TrialGate=src['gate']+src['leaves']+src['wicket'])
    colors = dict(Ashlar='cut',Rubble='face',Oak_Old='beam',Oak_Fresh='new',Iron='iron',Dark='gap',
                  Tile='roof',Board='board',Lime='inside',Cobble='base')
    for label,parts in result.items():
        wall,gate = label=='TrialWall',label=='TrialGate'
        center = V((-9.55,2.1,0) if wall else (0,layout['gate'][1]/2 if gate else 0,0))
        for idx,p in enumerate(parts):
            c=p.mid-center
            p.points=[v-center for v in p.points]
            kind=p.kind
            p.kind = 'roof' if 'Tile' in kind else 'face' if 'Rubble' in kind else colors[kind]
            if gate and idx>=len(src['gate']):
                p.group=ACCESS
            elif p.kind=='roof':
                p.group=ROOF
            elif p.kind in ('beam','new','board'):
                p.group=FRAME if c.z>(5.9 if wall else 10.8) else DECK
            elif kind in ('Iron','Dark','Ashlar'):
                if wall:
                    p.group=PATCH if len(p.points)==16 else OPEN
                    if p.group==PATCH:
                        p.kind='patch'
                elif max(p.size.x,p.size.y)<.8 and abs(c.x)>(4.83 if gate else 2.58) and abs(c.y)>(3.75 if gate else 2.58):
                    p.group=BOND
                    p.kind='corner'
                elif gate and near_channel(p):
                    p.group=WATER
                    p.kind='flow'
                else:
                    p.group=OPEN
            elif p.lo.z<-1:
                p.group=FOOT
            elif p.kind=='base':
                p.group=WATER
            elif wall:
                p.group=REAR if c.z>4.49 else HEART
            elif gate and abs(c.x)<3.1 and abs(c.y)<3.62:
                p.group=HEART
            else:
                p.group=FRONT if c.y<-.01 else REAR if c.y>.01 else HEART
    return result


def near_channel(p):
    return p.size.y>10 and p.size.x<.11


def scene(study,output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Bauprobe'
    s.unit_settings.system='METRIC'
    s.frame_end=100
    for f,word in [(1,'Together'),(100,'Exploded')]:
        s.timeline_markers.new(word,frame=f)
    mats={}
    for key,color in PALETTE.items():
        mat=bpy.data.materials.new('Study_'+key)
        mat.diffuse_color=[((c/255+.055)/1.055)**2.4 for c in bytes.fromhex(color)]+[1]
        mats[key]=mat
    places=dict(Tower=(-17,0,0),Gate=(20,0,0),Wall=(-19,-16,0),Corner=(0,-16,0),
                Seam=(13,-16,0),Sluice=(24,-16,0),South=(24,-23,0),North=(31,-23,0))
    for label,parts in study.items():
        col=bpy.data.collections.new(label)
        s.collection.children.link(col)
        for i,(name,_) in enumerate(GROUPS):
            group=[p for p in parts if p.group==i]
            if not group:
                continue
            tag=f'{label}_{i+1:02}_{name}'
            points,faces,keys=[],[],[]
            for p in group:
                n=len(points)
                points.extend(p.points)
                faces.extend([tuple(n+j for j in f) for f in p.faces])
                keys.extend([p.kind]*len(p.faces))
            mesh=bpy.data.meshes.new(tag)
            mesh.from_pydata(points,[],faces)
            slots=list(dict.fromkeys(keys))
            for key in slots:
                mesh.materials.append(mats[key])
            for f,m in zip(mesh.polygons,keys):
                f.material_index=slots.index(m)
            assert not mesh.validate(),tag
            ob=bpy.data.objects.new(tag,mesh)
            col.objects.link(ob)
            ob['parts']=len(group)
            for f,t in [(1,0),(100,1)]:
                ob.location=V(places[label])+V(displacement(label,i))*t
                ob.keyframe_insert(data_path='location',frame=f)
    s.frame_set(100)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                view=a.spaces.active
                view.shading.color_type='MATERIAL'
                view.shading.show_cavity=True
                view.shading.cavity_type='BOTH'
                view.overlay.show_overlays=False
                view.region_3d.view_perspective='ORTHO'
                view.region_3d.view_location=(0,-6,9)
                view.region_3d.view_rotation=V((-12,46,-24)).to_track_quat('-Z','Y')
                view.region_3d.view_distance=66
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)


def publish(models,stats,path):
    # Координаты в миллиметрах, индексы граней и рёбер записываются один раз для
    # каждой топологии. Для вогнутого свода веер от первой вершины был бы ошибкой.
    packed={}
    topology={}
    palette=list(PALETTE)
    for label,pieces in models.items():
        parts=[]
        for p in pieces:
            triangles,lines=[],set()
            for f in p.faces:
                if len(f)==3:
                    triangles.extend(f)
                elif len(f)==4:
                    triangles.extend((f[0],f[1],f[2],f[0],f[2],f[3]))
                else:
                    poly=[p.points[k] for k in f]
                    for tri in geometry.tessellate_polygon([poly]):
                        triangles.extend(f[j if isinstance(j,int) else poly.index(j)] for j in tri)
                for k,v in enumerate(f):
                    lines.add(tuple(sorted((f[k-1],v))))
            index=topology.setdefault((tuple(triangles),tuple(t for edge in sorted(lines) for t in edge)),len(topology))
            parts.append([p.group,palette.index(p.kind),index,[round(a*1000) for v in p.points for a in v]])
        packed[label]=parts
    shifts={label:[displacement(label,i) for i in range(len(GROUPS))] for label in models}
    values=dict(models=packed,topo=list(topology),shifts=shifts,colors=list(PALETTE.values()),stats=stats)
    path.write_text('const study = '+json.dumps(values,separators=(',',':'))+';\n',encoding='utf-8')
    print(len(topology),'сеток,',path.stat().st_size,'байт')


if __name__=='__main__':
    out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    if any((out/p).exists() for p in ('study.js','Bauprobe.blend')):
        raise FileExistsError('Нужна новая папка вне проекта, исходники не перезаписываются')
    state,orig=read()
    stats=measure(state,orig)
    probe=studies(state)
    validate(probe)
    publish({**probe,**observed(orig,state)},stats,out/'study.js')
    scene(probe,out/'Bauprobe.blend')
