"""Hadertor и turm-3 в системе порога. Сборка из корня проекта, команды в README."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector as V

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CITY = HERE.parent / 'stadtmodell'
sys.path[:0] = [str(HERE), str(CITY)]
import setting as s
from land import Land
from plan import read_plan
from mesh import Batch, STONE, CUT, OAK, NEW, BOARD, IRON, BLACK, TILE, frame, material, put
from curtain import curtain, corners, DECK
from masonry import facade, watch_tower, watch_stair, passage, SPRING, RADIUS
from arches import head, DECK_GATE
from framing import landings
from joinery import keeper, road, leaf, PIVOT, PIN

SEED = 1513
LOD_MATS = [{}, {NEW: OAK, BOARD: OAK, IRON: BLACK},
            {NEW: OAK, BOARD: OAK, IRON: BLACK, CUT: STONE, 'Cobble': STONE}]


NAMES = ('CurtainTower','CurtainWest','CurtainEast')
KEYS = ('Hadertor','Tower03','Keeper',*NAMES,'Mechanism')


def site():
    """Корпуса по переданному плану. Сечения по настоящей ломаной L60, пол по Land.boden."""
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    x,z=s.plan_point(0,0)
    base=frame((x,-z,s.GRADE),-s.ANGLE)
    line=next(e['subs'][0][0] for e in plan['L60'] if e['id']=='stadtmauer')
    ls=[V(s.gate_point(*p)) for p in line]
    node=min(range(len(ls)),key=lambda i:(ls[i]-V((0,s.DEPTH-s.FIELD))).length)
    if ls[node+1].x>0:
        ls.reverse()
        node=len(ls)-1-node
    a,b,c,e=ls[node+2],ls[node+1],ls[node],ls[node-1]
    def ground(u,v):
        return float(land.boden([s.plan_point(u,v)])[0])-s.GRADE
    def across(u,v,x):
        ratio=(x-u.x)/(v.x-u.x)
        if not 0<ratio<1:
            raise ValueError('Проверить изменение соседних участков L60')
        return u.lerp(v,ratio)
    left,right=across(b,c,-s.W/2),across(c,e,s.W/2)
    outline=next(e['subs'][0][0] for e in plan['L60'] if e['id']=='turm-3')
    mid=sum((V(s.gate_point(*p)) for p in outline),V((0,0)))/len(outline)
    axis=(b-a).normalized()
    norm=V((-axis.y,axis.x))
    assert abs((a-mid).dot(norm)-2.8)<.001
    tower=frame((*mid,ground(*mid)),math.atan2(axis.y,axis.x))
    west,east=[mid+norm*2.8+axis*offset for offset in (-4.10,2.5)]
    rest=50-6.6-(b-east).length-(left-b).length
    tail=[right]
    for pt in ls[node-1::-1]:
        seg=(pt-tail[-1]).length
        if seg>=rest:
            tail.append(tail[-1].lerp(pt,rest/seg))
            break
        rest-=seg
        tail.append(pt)
    paths=[([west,east],norm,norm),([east,b,left],norm,(0,1)),(tail,(0,1),None)]
    walks={3:(s.DEPTH/2-left.y+.46, DECK+ground(*left)),
           1:(right.y-s.DEPTH/2-.46, DECK+ground(*right))}
    twin={2:(0, DECK+ground(*(mid+norm*2.8))-tower.translation.z)}
    return dict(base=base,gate=(s.W,s.DEPTH,s.WALL,s.HEIGHT-s.WALL),other=tower,
                tower=(5.,4.,10.8,3.2),paths=paths,walks=walks,twin=twin,ground=ground)


def manifest(layout):
    """Отдать сборщику точные срезы и пороги. Высота h идёт за парой X, Z."""
    def xz(v):
        return [round(v.x,6),round(-v.y,6)]
    def row(id,asset,kind,mat,**kw):
        point=mat.translation
        return dict(id=id,asset=asset,source="art/stadtbefestigung/Hadertor.blend",kind=kind,status="accepted",
                    origin=xz(point)+[round(point.z,6)],street=xz(mat@V((0,-4,0))),**kw)
    base=layout['base']
    out=[row("gate_north","Hadertor","gate",base,replaces=["SM_hadertor"]),
         row("tower_03","Tower03","complex",base@layout['other']@frame((0,-2,0)),replaces=["SM_turm-3"]),
         row("gate_north_keeper","Keeper","complex",base@frame((3.78,s.ROOM[2],0)),replaces=["SM_hadertor-keeper"])]
    for name,key,path in zip(NAMES,("curtain_tower_03","curtain_03_west","curtain_north_east"),layout["paths"]):
        line,cuts=corners(*path)
        out.append(row(key,name,"wall",base,path=[xz(base@p.to_3d()) for p in line],
                        cuts=[xz(base.to_3x3()@q.normalized().to_3d()) for q in (cuts[0],cuts[-1])],
                        width=1.6,walk_height=DECK,length_m=round(sum((a-b).length for a,b in zip(line,line[1:])),6)))
    # Соседние захватки стены из одного камня независимо от координат.
    for entry in out:
        if entry['kind'] in ('gate','wall') or entry['id']=='tower_03':
            entry['house_tone']=.899
    from hader import barrier_row
    out.append(barrier_row())
    return out


def combine(group, name):
    col = bpy.data.collections[group]
    parts = list(col.objects)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    ob = parts[0]
    ob.name = ob.data.name = name
    return ob


def move_to(ob, name):
    for col in list(ob.users_collection):
        col.objects.unlink(ob)
    put(ob, name)


def assemble(layout, lod):
    w,d,h,rise = layout['gate']
    facade('Hadertor','Hadertor',frame((0,d/2,0)), w,d,h,rise, lod, layout['walks'], True, SEED)
    passage(d, lod)
    road(d, lod)
    keeper(lod)
    for side in (-1, 1):
        leaf(side, d, lod)
    watch_tower(layout['other'],layout['twin'],lod)
    total = 0
    for i, ((path, start, end),key) in enumerate(zip(layout['paths'],NAMES)):
        total += curtain(key, path, layout['ground'], start, end, SEED+i, lod, group=key)['length_m']
    level = 'LOD'+str(lod)
    for key in KEYS:
        for ob in bpy.data.collections[key].objects:
            for slot in ob.material_slots:
                src = slot.material.name.removeprefix('MAT_')
                if key in NAMES and src==NEW:
                    src=OAK
                src=LOD_MATS[lod].get(src,src)
                if key=='Hadertor' and lod and src==BLACK:
                    src=OAK
                slot.material=material(src)
        if key == 'Mechanism':
            for ob in list(bpy.data.collections[key].objects):
                ob.name += '_' + level
                ob.data.name = ob.name
                move_to(ob, level)
        else:
            ob = combine(key, 'SM_'+key+'_Body_'+level)
            ob['seed'] = SEED
            if key in NAMES:
                pts=layout['paths'][NAMES.index(key)][0]
                ob['length_m']=sum((q-p).length for p,q in zip(pts,pts[1:]))
            if key == 'Tower03':
                # У башни собственная нулевая точка на пороге городского фасада.
                pivot = layout['other'] @ V((0,-layout['tower'][1]/2,0))
                ob.data.transform(Matrix.Translation(-pivot))
                ob.location = pivot
            move_to(ob,level)
    print(f'{level}: стена {total:.3f} м')
    for o in bpy.data.collections[level].objects:
        print(o.name,len(o.data.loop_triangles),len(set(o.data.materials)))
    if lod:
        bpy.data.collections[level].hide_render = True
        bpy.data.collections[level].hide_viewport = True


def collision(site):
    def save(b, parent=None):
        ob = b.finish()
        ob.name = ob.data.name = ob.name.replace('SM_', 'COL_')
        ob.display_type = 'WIRE'
        if parent:
            ob.parent = parent
        ob.data.materials.clear()
        ob.hide_render = True
    b = Batch('Hadertor','Collision')
    w,d,h,_ = site['gate']
    for sign,face in ((-1,3),(1,1)):
        y=3.5+site['walks'][face][0]*sign
        z=site['walks'][face][1]
        for a,c in ((0,.76),(d-.76,d)):
            b.box(sorted((sign*RADIUS,sign*w/2)),(a,c),(-1.6,h),STONE)
        b.box(sorted((sign*2.16,sign*w/2)),(.76,d-.76),(-1.6,z),STONE)
        xs=sorted((sign*2.94,sign*w/2))
        for a,c in ((.76,y-.54),(y+.54,d-.76)):
            b.box(xs,(a,c),(z,h),STONE)
        b.box(xs,(y-.54,y+.54),(z+2.06,h),STONE)
    for y,off in ((0,0),(d-.76,0)):
        head(b,RADIUS,SPRING,h,(y,y+.76),12,off)
    head(b,2.16,3.60,DECK_GATE-.23,(.76,d-.76),12)
    landings(b,site['walks'],True)
    save(b)
    b = Batch('Tower03','Collision',site['other'])
    tw,td,th,_ = site['tower']
    t=site['twin'][2][1]
    b.box((-2.5,2.5),(-2,2),(-1.6,t),STONE)
    watch_stair(b,t,0,True)
    for ends in ((-2.5,.62),(1.60,2.50)):
        b.box(ends,(-2,-1.24),(t,th),STONE)
    b.box((.62,1.6),(-2,-1.24),(t+2.06,th),STONE)
    b.box((-2.5,2.5),(2,3.6),(7.32,th),STONE)
    for sign in (-1,1):
        b.box(sorted((sign*1.74,sign*2.5)),(-1.24,2),(t,th),STONE)
        b.box(sorted((sign*.54,sign*1.74)),(1.24,2),(t,th),STONE)
    b.box((-.54,.54),(1.24,2),(t+2.06,th),STONE)
    save(b)
    b = Batch('Keeper','Collision')
    b.box((2.16,5.40),(-2.56,0),(-1.60,2.60),STONE)
    save(b)
    wall_collision(site,NAMES,save)
    for label,sign in (('Left',1),('Right',-1)):
        b = Batch('Hadertor_'+label,'Collision')
        b.box(sorted((.052*sign, (PIVOT-.012)*sign)),(-.073,.143),(.083-PIN,3.10-PIN),STONE)
        save(b,bpy.data.objects['SM_Hadertor_'+label+'_LOD0'])
    bpy.data.collections['Collision'].hide_viewport = True
    bpy.data.collections['Collision'].hide_render = True


def wall_collision(site,names,save):
    for name,(pts,start,end) in zip(names,site['paths']):
        b=Batch(name,'Collision')
        line,cuts=corners(pts,start,end)
        for k in range(len(pts)-1):
            l,r=line[k:k+2]
            length=(r-l).length
            n=max(1,round(length/2.45))
            def point(u,y,z):
                p=l.lerp(r,u/length)
                v=p+cuts[k].lerp(cuts[k+1],u/length)*y
                return V((*v,site['ground'](*p)+z))
            def strip(a,c,y0,y1,z0,z1):
                b.solid(*[[point(u,y,z) for y,z in ((y0,z0),(y1,z0),(y1,z1),(y0,z1))] for u in (a,c)],STONE)
            strip(0,length,-.8,.8,-1.60,4.49)
            passage=k in site.get("passages",{}).get(name,())
            if not (name=="ErkerGang" and k==2):
                strip(0,length,.36,.8,4.49,6.32 if (passage and name not in ("Wacht","ZehnBogen","ErkerGang","WestKnie","Ufer","PostZwolf")) or (name=="CurtainWest" and k==1) or name=="WestSued" or (name=="SchottenNord" and not site.get("passages") and k<len(pts)-2) else 6.94)
            rear=name=='CurtainTower'
            through=passage or name in ('SanzenSued','SanzenNord') and abs((l.x+r.x)*.5)<2.5
            if name=="SchottenNord" and not site.get("passages"):
                through=k==1
            for i in range(n):
                a,c=i*length/n,(i+1)*length/n
                # Для новых прясел одна полоса на всю ширину. Отдельная консоль
                # нужна старым выходам с лестниц, у башен запада их нет.
                wide=bool(site.get("passages")) and not through and not rear and 0<i<n-1
                # У щеки № 14 две системы отсчёта. Нахлёст настила на 3 мм
                # закрывает шов коллизии для вертикального луча точно в створе.
                lap=.003 if name=='Armgang' and k==len(pts)-2 and i==n-1 else 0.
                strip(a,c+lap,-1.32 if wide else -.8,.36,4.49,DECK)
                if not wide and not rear and not through:
                    strip(a,c,-1.32,-.8,4.49,DECK)
            if through:
                continue
            if rear:
                strip(0,1.6,-.89,-.79,4.72,5.73)
                continue
            if name in ('CurtainEast','WestSued','OberOst','BurgSued') and k==0:
                u=length*(n-(1.5 if name!="WestSued" else 2.5))/n
                strip(0,u-.58,-1.205,-1.058,DECK,5.76)
                strip(u+.58,length,-1.205,-1.058,DECK,5.76)
                strip(u-(.61 if name in ("OberOst","BurgSued") else .58),u+.58,-2.5,-1.31,DECK-.18,DECK-.01)
                b.solid(*[[point(x,y,z) for y,z in ((-2.46,h-.15),(-1.34,h-.15),(-1.34,h),(-2.46,h))]
                           for x,h in ((u-6.49,0),(u-.58,DECK-.01))],STONE)
            else:
                strip(0,length,-1.205,-1.058,DECK,5.76)
        save(b)


def main():
    out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    if out.exists():
        raise FileExistsError('Сборка не заменяет ручную работу. Укажите свободное имя в рабочем каталоге')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.frame_end = 150
    s.render.fps = 24
    sys.path.insert(0,str(HERE/'construction'))
    import hader
    layout = site()
    hader.barrier()
    for lod in range(3):
        assemble(layout,lod)
    collision(layout)
    for k in KEYS:
        bpy.data.collections.remove(bpy.data.collections[k])
    anchor = put(bpy.data.objects.new('ANCHOR_place__gate_north', None), 'Anchors')
    anchor.location = (2.95,-2.56-.47,.012)
    anchor.empty_display_type = 'CIRCLE'
    anchor.empty_display_size = .22
    # Экспортёр снимает только размещение секции относительно общего нуля.
    for key,local in [('Tower03',layout['other']@frame((0,-2,0))), ('Keeper',frame((3.78,-2.56,0)))]:
        root=put(bpy.data.objects.new('Origin_'+key,None),'Origins')
        root.matrix_world=local
        for ob in list(s.objects):
            if ob.name.startswith('SM_'+key+'_') or ob.name=='COL_'+key:
                ob.parent=root
                ob.matrix_parent_inverse=local.inverted()
    if '--manifest' in sys.argv:
        with Path(sys.argv[sys.argv.index('--manifest')+1]).open('x') as out_file:
            json.dump(manifest(layout),out_file,indent=2)
            out_file.write('\n')
    for f, name in ((1,'Open'), (52,'Shut'), (69,'Locked'), (95,'Released'), (139,'Open again')):
        s.timeline_markers.new(name,frame=f)
    s.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type == 'VIEW_3D':
                view = a.spaces.active
                view.shading.color_type = 'MATERIAL'
                view.shading.show_cavity = True
                view.overlay.show_overlays = False
                view.region_3d.view_location = (-10,2,6)
                view.region_3d.view_rotation = V((-11,36,-9)).to_track_quat('-Z','Y')
                view.region_3d.view_distance = 36
    print('Порог в городе', layout['base'].translation[:], 'азимут Z', math.degrees(layout['base'].to_euler().z))
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)

if __name__ == '__main__':
    main()
