"""Временная сборка на общем экспортёре. Ничего не устанавливает в игру."""
import json
from pathlib import Path
import sys
import shutil
import os
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=Path.home()/".cache/hohenlohe1380/work/muehlen"
PREVIEW=WORK/"game"
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/"tools"))
from export_to_game import export,engine

def rows(tmp):
    site=json.loads((WORK/"site.json").read_text())
    yard=site["yard"]
    def line(key,name,kind,**props):
        return dict(id=key,asset=name,kind=kind,status="trial",source="art/muehlen/muehlen.blend",scene="08_Game",**props)
    import layout as L
    items=[
        line("pfaffenmuehle","Pfaffenmuehle","mill",plot=[102.415695,-558.872498],
             street=list(L.site(L.DOOR_X,-12.7)),origin=[*L.site(L.DOOR_X,0),L.LEVEL],
             replaces=["SM_pfaffenmuehle"],anchors=["ANCHOR_pfaffenmuehle"]),
        line("engineer","Engineer","house",plot=[-212.642883,8.244502],
             street=[-217.944306,1.383847],anchors=["ANCHOR_place__engineer"]),
        line("pipe_bench","PipeBench","prop",points=[dict(at=yard["bench"],angle=-90)],distance=76),
        line("block_winch","BlockWinch","prop",points=[dict(at=yard["lift"],angle=0)],distance=76)]
    for key,name in [("mill_reach","MillReach"),("stadt_feed","StadtFeed"),("pipe_court","PipeCourt"),
                     ("engineer_pass","EngineerPass"),("mill_yard","MillYard")]:
        data=site[name]
        # Округление только копии для сборщика. Сохраняем координаты плана, не Blender.
        items.append(line(key,name,"terrain",outline=[[round(x,6),round(z,6)] for x,z in data["outline"]],
                          probes=[r["p"] for r in data["rows"][4:-3:69]]))
        if name=="MillYard":
            items[-1]["sills"]=[[*L.site(L.DOOR_X,0),L.LEVEL]]
        elif name=="EngineerPass":
            items[-1]["sills"]=[data["sill"]]
    items.append(line("hadertor_run","HadertorRun","prop",points=[[*L.OUTFLOW[-1],L.OUT_LEVEL]],distance=165,collision=False))
    for key,name,reach in [("intake_trestles","IntakeTrestles","StadtFeed"),("outfall","Outfall","HadertorRun")]:
        end=site[reach]["rows"][-1]
        items.append(line(key,name,"prop",points=[[*end["p"],end["bed"]]],distance=165))
    (tmp/"city.json").write_text(json.dumps(dict(items=items),ensure_ascii=False,indent=None,separators=(",",":"))+"\n")
    return items


def prepare():
    if not (PREVIEW/"materials").exists():
        PREVIEW.mkdir(exist_ok=True,parents=True)
        subprocess.run(["art/materials/run.sh","install",PREVIEW],check=True)
    for name in ("summer.tres","day.tscn","afternoon.tscn","cloudy.tres","clouds.jpg"):
        shutil.copyfile(HERE.parent/"light"/name,PREVIEW/name)
    shutil.copyfile(ROOT/"game/world/buildings.gd",PREVIEW/"buildings.gd")
    for name in ("wheel.gd","preview.gd"):
        if (HERE/name).exists():
            shutil.copyfile(HERE/name,PREVIEW/name)
    (PREVIEW/"project.godot").write_text("""config_version=5
[application]
config/name="Mill review"
[display]
window/size/viewport_width=1440
window/size/viewport_height=900
window/vsync/vsync_mode=0
[rendering]
anti_aliasing/quality/msaa_3d=1
""")


def make(blend,only):
    prepare()
    for r in rows(WORK):
        if only and r["asset"] not in only:
            continue
        print("EXPORT",r["asset"],flush=True)
        spec=dict(asset=r["asset"],kind="complex" if r["kind"]=="mill" else r["kind"],
                  freeze=True,city=True,scene="08_Game",collision=r.get("collision",True),anchors=r.get("anchors",[]))
        export(blend,PREVIEW/(r["id"]+".glb"),spec)
    shutil.copyfile(WORK/"city.json",PREVIEW/"city.json")


def run(mode):
    prepare()
    cmd=[engine(),"--path",str(PREVIEW)]
    if mode=="import":
        # На чистом проекте сначала даём движку создать описания импорта.
        if any(not p.with_suffix(".glb.import").is_file() for p in PREVIEW.glob("*.glb")):
            subprocess.run([ROOT/"tools/heavy.sh",*cmd,"--headless","--import"],
                           check=True,timeout=580)
        # Временные настройки импорта не подменяют ручные уровни автоматически.
        for meta in PREVIEW.glob("*.glb.import"):
            config=meta.read_text().replace("meshes/generate_lods=true","meshes/generate_lods=false")
            config=config.replace("meshes/force_disable_compression=false","meshes/force_disable_compression=true")
            if config!=meta.read_text():
                meta.write_text(config)
        cmd=[ROOT/"tools/heavy.sh",*cmd,"--headless","--import"]
    elif mode=="verify":
        cmd=[ROOT/"tools/heavy.sh",*cmd,"--headless","--quit-after","180","--script","res://preview.gd"]
    else:
        cmd=[ROOT/"tools/gpu.sh","timeout","540",*cmd,"--max-fps","0","--quit-after","1500","--script","res://preview.gd"]
    # Отведённые на рендер девять минут отсчитываются уже после входа в очередь GPU.
    log=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                       timeout=580 if mode!="views" else None)
    (WORK/(mode+".log")).write_text(log.stdout)
    print(log.stdout[-2400:])
    if log.returncode or "ERROR:" in log.stdout or ("PASS" not in log.stdout and mode!="import"):
        raise RuntimeError(mode)


if __name__=="__main__":
    if sys.argv[1]=="export":
        make(Path(sys.argv[2]).resolve(),sys.argv[3:])
    else:
        run(sys.argv[1])
