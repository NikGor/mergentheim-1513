"""Два готовых настила для проверки на отдельном стенде."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tools'))
from stadtaufbau.assemble import export,read
out=Path(sys.argv[1]).resolve()
assert not out.is_relative_to(root)
for key,name in [('O','ObererSteg'),('B','Burggassensteg')]:
    row=next(r for r in read(root/'art/bruecken/city.json') if r['asset']==name)
    export(root/row['source'],out/(key+'bridge.glb'),dict(asset=name,kind='bridge',
           scene=row['scene'],freeze=True,city=True,anchors=[]))
    (out/(key+'.json')).write_text(json.dumps([row['origin'],row['end']]))
