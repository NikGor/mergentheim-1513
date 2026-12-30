"""Проверка строк через сборщик без установки. В режиме bridge выдаёт соседний мост для стенда."""
import json
import os
from pathlib import Path
import sys
import shutil

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from stadtaufbau.assemble import prepare, read, export, build

west=os.environ.get('STONE_WEST')=='1'
manifest=HERE/('west.json' if west else 'placement.json')
out = Path(sys.argv[2]).resolve()
if out.is_relative_to(ROOT):
    raise ValueError('Укажите временную папку вне проекта')
out.mkdir(exist_ok=True, parents=True)
if sys.argv[1] in ('bridge','cart'):
    row = next(r for r in read(ROOT/'art/bruecken/city.json') if r['asset']==('Muehlwehrsteg' if west else 'HadertorSteg'))
if sys.argv[1]=='cart':
    project=out/'game'
    shutil.copytree(ROOT/'game',project,ignore=shutil.ignore_patterns('.godot','city'))
    rows=read(manifest)+[row]
    build(project,[dict(r,status='accepted') for r in rows])
    shutil.copy(HERE/'construction/cart.gd',project)
elif sys.argv[1]=='bridge':
    export(ROOT/row['source'],out/'bridge.glb',dict(asset=row['asset'],kind='bridge',
           scene=row['scene'],freeze=True,city=True,anchors=[]))
    (out/'bridge.json').write_text(json.dumps([row['origin'],row['end']]))
elif sys.argv[1] in ('city','both'):
    together=sys.argv[1]=='both'
    rows = read(HERE/'placement.json')+read(HERE/'west.json') if together else read(manifest)
    result = prepare(Path(os.environ.get('STONE_CITY',ROOT/'game')),out,[dict(row,status='accepted') for row in rows],{'items':[]},{})
    assert len(result['items'])==len(rows)
    for item in result['items']:
        if item['kind'] in ('gate','wall') or item['id']=='tower_03':
            assert item.get('house_tone')==.899,item['id']
    print('PASS',len(rows),'строк, замен и срезов в памяти')
else:
    raise ValueError('city, both, cart или bridge')
