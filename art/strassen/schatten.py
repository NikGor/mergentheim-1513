"""Два света в копии стенда ряда. Звать после fahrt.py и до очистки кеша."""
import json
import shutil
import subprocess
from ochsen import WORK, HERE, Model, axis, np

art = HERE.parent
row = art/'buergerhaeuser/reihe'
out = WORK/'licht'
out.mkdir(exist_ok=True)
target = WORK/'proj/assets/city'
ground = Model(target/'ochsengasse.glb').floor('COL_Ochsengasse')
objects = []
for r in json.loads((target/'manifest.json').read_text())['items']:
    if r['asset'] not in ('Ochsengasse','Spuren','Ochsengasse45'):
        continue
    shutil.copyfile(target/(r['id']+'.glb'),out/(r['asset']+'.glb'))
    if r['asset']=='Spuren':
        r['origin'] = r['points'][0][:3]
    objects.append(r)
for r in json.loads((row/'plots.json').read_text()):
    shutil.copyfile(row/(r['asset']+'.glb'),out/(r['asset']+'.glb'))
    front = np.subtract(r['street'],r['origin'][:2])
    r['front'] = (front/np.linalg.norm(front)).tolist()
    objects.append(r)
plans = json.loads((art.parent/'docs/history/maps/grundriss-west.json').read_text())['buildings']
for key,name in [('house_-1414_614','Turn'),('house_-1264_634','Rope'),('house_-1270_410','Ochsenwirt')]:
    a,b = np.array(next(r for r in plans if r['id']==key)['outline'])[:2]
    p = (a+b)*.5
    x,z = (b-a)/np.linalg.norm(b-a)
    objects.append(dict(asset=name,origin=[*p,ground.height(p)+.004],front=[-z,x]))


def pt(x,d,h):
    z = axis(x)+d
    return [x,ground.height([x,z])+h,z]


views = [['east',pt(-137,-.9,1.65),pt(-120,0,3.8),62],
         ['clay',pt(-137,.5,1.65),pt(-133,1.2,.35),55],
         ['wheel',pt(-115,1.86,1.65),pt(-110,1.05,.46),54],
         ['cross',pt(-124,-.51,1.65),pt(-121,-2.14,.28),54]]
(out/'scene.json').write_text(json.dumps(dict(batch='ground',objects=objects,cameras=views,active=[])))
subprocess.run(['bash',row/'visit.sh',out],check=True)
# Временный проект ряда. В общий материал и скрипт домов изменений не вносим.
from export_to_game import engine
game = out/'game'
shutil.copyfile(HERE/'lehm.gd',game/'lehm.gd')
source = (row/'visit.gd').read_text()
for local,sun,prefix in [(False,True,'sun-'),(True,False,'local-'),(True,True,'local-sun-')]:
    current = source
    if local:
        current = current.replace('    assert(draws>0)',
            '            if child is MeshInstance3D:\n                preload("lehm.gd").apply(child)\n    assert(draws>0)')
    if sun:
        current = current.replace('    for c in job.cameras:',
            '    light.get_node("Sun").rotation_degrees=Vector3(-66.,-78.,0.)\n    for c in job.cameras:')
    (game/'comparison.gd').write_text(current.replace('await shot(c[0],',f'await shot("{prefix}"+c[0],'))
    subprocess.run(['tools/gpu.sh','timeout','180','env','__NV_PRIME_RENDER_OFFLOAD=1','__VK_LAYER_NV_optimus=NVIDIA_only',
                    'python3','tools/spielreife/display.py',engine(),'--path',game,'--disable-vsync',
                    '--script','res://comparison.gd','--',out/'shots'],check=True)
